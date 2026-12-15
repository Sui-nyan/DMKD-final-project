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
import { z } from "zod";

import { routing } from "@/i18n/routing";
import { composeSystemPrompt } from "@/lib/agent/prompts";
import { createChatTools } from "@/lib/agent/tools";
import { getHousingProvider, getTourSceneProvider } from "@/lib/housing";
import { env } from "@/lib/env";

const MAX_MESSAGES = 40;
const MAX_TOTAL_CHARACTERS = 24_000;

const requestSchema = z.object({
  locale: z.enum(routing.locales),
  messages: z.array(z.unknown()).min(1).max(MAX_MESSAGES),
});

function badRequest() {
  return Response.json({ error: "invalid_request" }, { status: 400 });
}

export async function POST(request: Request) {
  if (!env.GOOGLE_GENERATIVE_AI_API_KEY) {
    return Response.json({ error: "chat_unavailable" }, { status: 503 });
  }

  let payload: unknown;
  try {
    payload = await request.json();
  } catch {
    return badRequest();
  }

  const parsed = requestSchema.safeParse(payload);
  if (!parsed.success) {
    return badRequest();
  }

  const validated = await safeValidateUIMessages({
    messages: parsed.data.messages,
  });
  if (!validated.success) {
    return badRequest();
  }

  // Only text from user and assistant messages is sent to the model. This keeps
  // file parts and system messages out of the request entirely.
  const messages: UIMessage[] = [];
  let totalCharacters = 0;

  for (const message of validated.data) {
    if (message.role !== "user" && message.role !== "assistant") {
      continue;
    }

    const parts = message.parts.filter(
      (part): part is TextUIPart =>
        part.type === "text" && part.text.trim().length > 0,
    );

    if (parts.length === 0) {
      continue;
    }

    totalCharacters += parts.reduce((sum, part) => sum + part.text.length, 0);
    messages.push({ ...message, role: message.role, parts });
  }

  if (messages.length === 0 || totalCharacters > MAX_TOTAL_CHARACTERS) {
    return badRequest();
  }

  let modelMessages;
  try {
    modelMessages = await convertToModelMessages(messages);
  } catch (error) {
    console.error("[chat] failed to convert messages", error);
    return badRequest();
  }

  const housingProvider = getHousingProvider();
  const tourSceneProvider = getTourSceneProvider();
  const tools = housingProvider
    ? createChatTools({
        housing: housingProvider,
        tourScenes: tourSceneProvider ?? undefined,
      })
    : undefined;

  try {
    const result = streamText({
      model: google(env.AGENT_MODEL),
      instructions: composeSystemPrompt(parsed.data.locale, {
        toolsEnabled: Boolean(tools),
      }),
      messages: modelMessages,
      ...(tools ? { tools, stopWhen: stepCountIs(5) } : {}),
      temperature: 0.2,
      maxOutputTokens: 800,
      onStepEnd: (step) => {
        if (step.toolCalls.length > 0) {
          console.info(
            "[chat] step",
            step.stepNumber,
            step.toolCalls.map((call) => call.toolName),
          );
        }
      },
      onError: ({ error }) => {
        console.error("[chat] stream error", error);
      },
    });

    return createUIMessageStreamResponse({
      stream: toUIMessageStream({ stream: result.stream }),
    });
  } catch (error) {
    console.error("[chat] failed to start response", error);
    return Response.json({ error: "chat_failed" }, { status: 500 });
  }
}
