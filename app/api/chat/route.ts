import { randomUUID } from "node:crypto";
import { google } from "@ai-sdk/google";
import {
  convertToModelMessages,
  createUIMessageStreamResponse,
  safeValidateUIMessages,
  stepCountIs,
  streamText,
  toUIMessageStream,
  type TextUIPart,
  type UIMessage,
} from "ai";

import { composeSystemPrompt } from "@/lib/agent/prompts";
import { prepareMessagesForModel } from "@/lib/agent/kg/history";
import { createChatTools } from "@/lib/agent/tools";
import { env } from "@/lib/env";
import { getHousingProvider, getTourSceneProvider } from "@/lib/housing";
import {
  createSelectionUiStream,
  handleAskKgTurn,
  isGraphQuestion,
  handleKgSelectionTurn,
  scopeFromContext,
} from "@/lib/kg/flow";
import { createKgFlowDeps } from "@/lib/kg/index";
import { buildSelectionExpiredPresentation } from "@/lib/kg/normalize";
import {
  chatRequestBody,
  kgPresentationSchema,
} from "@/lib/kg/schemas";
import {
  getShowroomScene,
  resolveRequestContext,
} from "@/lib/kg/showrooms";
import { ensureSessionForScope } from "@/lib/kg/sessions";

const MAX_TOTAL_CHARACTERS = 24_000;

function badRequest() {
  return Response.json({ error: "invalid_request" }, { status: 400 });
}

function errorDetails(error: unknown) {
  return error instanceof Error
    ? { name: error.name, message: error.message.slice(0, 500) }
    : { name: "unknown" };
}

function getLatestUserText(messages: UIMessage[]): string {
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    const message = messages[index];
    if (message.role !== "user") {
      continue;
    }
    return message.parts
      .filter((part): part is TextUIPart => part.type === "text")
      .map((part) => part.text)
      .join("\n")
      .trim();
  }
  return "";
}

function countTextCharacters(messages: UIMessage[]): number {
  let total = 0;
  for (const message of messages) {
    if (message.role !== "user" && message.role !== "assistant") {
      continue;
    }
    for (const part of message.parts) {
      if (part.type === "text") {
        total += part.text.length;
      }
    }
  }
  return total;
}

export async function POST(request: Request) {
  const requestId = randomUUID();

  let payload: unknown;
  try {
    payload = await request.json();
  } catch {
    return badRequest();
  }

  const parsed = chatRequestBody.safeParse(payload);
  if (!parsed.success) {
    return badRequest();
  }

  const validated = await safeValidateUIMessages({
    messages: parsed.data.messages,
    dataSchemas: { "kg-result": kgPresentationSchema },
  });
  if (!validated.success) {
    return badRequest();
  }

  const validatedMessages = validated.data as UIMessage[];
  const { locale, chatId } = parsed.data;

  if (countTextCharacters(validatedMessages) > MAX_TOTAL_CHARACTERS) {
    return badRequest();
  }

  const flowDeps = createKgFlowDeps();
  const resolvedContext = resolveRequestContext(parsed.data.showroomContext);
  const scope = resolvedContext
    ? scopeFromContext(resolvedContext, flowDeps.publicationMode)
    : undefined;

  // Candidate selection short-circuits the model entirely: validate the
  // pending selection, call Python with the stored question/scope, and stream
  // the authoritative text plus data-kg-result UI part.
  if (parsed.data.kgSelection) {
    const presentation = scope
      ? await handleKgSelectionTurn(flowDeps, {
          chatId,
          scope,
          turnId: parsed.data.kgSelection.turnId,
          objectId: parsed.data.kgSelection.objectId,
          locale,
          requestId,
        })
      : buildSelectionExpiredPresentation(locale);

    console.info("[chat] selection", {
      requestId,
      outcome: presentation.outcome,
      status: presentation.status,
      retryable: presentation.retryable,
    });

    return createUIMessageStreamResponse({
      stream: createSelectionUiStream(presentation),
    });
  }

  // Bind/reset the in-memory session before the agent turn even if the model
  // decides not to call the KG tool. No showroom context clears KG state.
  await flowDeps.locker.run(chatId, async () => {
    if (scope) {
      await ensureSessionForScope(flowDeps.store, chatId, scope, flowDeps.now);
    } else {
      await flowDeps.store.delete(chatId);
    }
  });

  const kgAvailable = Boolean(scope && flowDeps.backend);
  const prepared = prepareMessagesForModel(validatedMessages, {
    kgToolAvailable: kgAvailable,
  });

  if (
    prepared.messages.length === 0 ||
    prepared.totalCharacters > MAX_TOTAL_CHARACTERS
  ) {
    return badRequest();
  }

  const latestQuestion = getLatestUserText(validatedMessages);
  if (kgAvailable && scope && !latestQuestion) {
    return badRequest();
  }

  if (kgAvailable && scope && locale === "zh-TW") {
    const question = latestQuestion.trim();
    const pending = /^\d{1,2}$/.test(question)
      ? (await flowDeps.store.get(chatId))?.pending
      : undefined;
    const objectId = pending?.objectIds[Number(question) - 1];
    if (pending && objectId) {
      const presentation = await handleKgSelectionTurn(flowDeps, {
        chatId, scope, turnId: pending.turnId, objectId, locale, requestId,
      });
      return createUIMessageStreamResponse({ stream: createSelectionUiStream(presentation) });
    }
    if (isGraphQuestion(question) || !env.GOOGLE_GENERATIVE_AI_API_KEY) {
      const presentation = await handleAskKgTurn(flowDeps, {
        chatId, scope, question, locale, requestId, useLlm: false,
      });
      return createUIMessageStreamResponse({ stream: createSelectionUiStream(presentation) });
    }
  }

  if (!env.GOOGLE_GENERATIVE_AI_API_KEY) {
    return Response.json({ error: "chat_unavailable" }, { status: 503 });
  }

  const contextScene = resolvedContext
    ? getShowroomScene(resolvedContext.tourSlug, resolvedContext.sceneId)
    : undefined;
  const housingProvider = getHousingProvider();
  const tourSceneProvider = housingProvider ? getTourSceneProvider() : null;
  const kgDeps =
    kgAvailable && scope
      ? {
          locale,
          ask: () =>
            handleAskKgTurn(flowDeps, {
              chatId,
              scope,
              question: latestQuestion,
              locale,
              requestId,
            }),
        }
      : undefined;

  const tools =
    housingProvider || kgDeps
      ? createChatTools({
          ...(housingProvider
            ? {
                housing: housingProvider,
                ...(tourSceneProvider ? { tourScenes: tourSceneProvider } : {}),
              }
            : {}),
          ...(kgDeps ? { kg: kgDeps } : {}),
        })
      : undefined;

  console.info("[chat] request", {
    requestId,
    surface: resolvedContext ? "tour" : "discovery",
    locale,
    ...(resolvedContext
      ? { houseId: resolvedContext.houseId, sceneId: resolvedContext.sceneId }
      : {}),
    messages: validatedMessages.length,
    tools: tools ? Object.keys(tools) : [],
  });

  let modelMessages;
  try {
    // Pass the same tool set so ask_showroom_kg uses its minimal toModelOutput
    // projection instead of exposing the UI presentation to the model.
    modelMessages = await convertToModelMessages(
      prepared.messages,
      tools ? { tools } : undefined,
    );
  } catch (error) {
    console.error("[chat] failed to convert messages", {
      requestId,
      ...errorDetails(error),
    });
    return badRequest();
  }

  try {
    const result = streamText({
      model: google(env.AGENT_MODEL),
      instructions: composeSystemPrompt(locale, {
        toolsEnabled: Boolean(housingProvider),
        kgEnabled: kgAvailable,
        surface: resolvedContext ? "tour" : "discovery",
        showroomLabel: resolvedContext?.label,
        sceneLabel: contextScene?.label,
      }),
      messages: modelMessages,
      ...(tools ? { tools, stopWhen: stepCountIs(5) } : {}),
      temperature: 0.2,
      maxOutputTokens: 800,
      onStepEnd: (step) => {
        console.info("[chat] step", {
          requestId,
          step: step.stepNumber,
          finishReason: step.finishReason,
          toolCalls: step.toolCalls.map((call) => call.toolName),
          textLength: step.text.length,
        });
      },
      onStepError: ({ stepNumber, error }) => {
        console.error("[chat] step error", {
          requestId,
          step: stepNumber,
          ...errorDetails(error),
        });
      },
      onEnd: ({ finishReason, steps }) => {
        console.info("[chat] end", {
          requestId,
          finishReason,
          steps: steps.length,
          toolCalls: steps.flatMap((step) =>
            step.toolCalls.map((call) => call.toolName),
          ),
        });
      },
      onAbort: ({ steps }) => {
        console.warn("[chat] aborted", { requestId, steps: steps.length });
      },
      onError: ({ error }) => {
        console.error("[chat] stream error", {
          requestId,
          ...errorDetails(error),
        });
      },
    });

    return createUIMessageStreamResponse({
      stream: toUIMessageStream({ stream: result.stream }),
    });
  } catch (error) {
    console.error("[chat] failed to start response", {
      requestId,
      ...errorDetails(error),
    });
    return Response.json({ error: "chat_failed" }, { status: 500 });
  }
}
