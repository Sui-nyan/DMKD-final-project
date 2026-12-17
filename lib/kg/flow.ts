import { randomUUID } from "node:crypto";

import { createUIMessageStream } from "ai";

import {
  buildCrossHousePresentation,
  buildInvalidRequestPresentation,
  buildInvalidScopePresentation,
  buildSelectionExpiredPresentation,
  buildTranslationFailedPresentation,
  buildUnavailablePresentation,
  isActionableClarification,
  normalizeKgResponse,
  presentationForKgError,
} from "./normalize";
import { KgError } from "./errors";
import type {
  KgBackend,
  KgChatRequest,
  KgLocale,
  KgPresentation,
  Translator,
} from "./port";
import type { KgStatus, RawKgResponse } from "./schemas";
import {
  ChatLocker,
  ensureSessionForScope,
  sameScopeBinding,
  saveSession,
  type KgChatSession,
  type KgSessionStore,
} from "./sessions";
import type { PublicationMode } from "./showrooms";
import { translateKgAnswer, translateQuestionForKg } from "./translate";
import type { ResolvedShowroomContext } from "./showrooms";

export type KgScope = {
  tourSlug: ResolvedShowroomContext["tourSlug"];
  houseId: ResolvedShowroomContext["houseId"];
  sceneId?: string;
  publicationMode: PublicationMode;
};

export type KgFlowDeps = {
  backend: KgBackend | null;
  translator: Translator;
  store: KgSessionStore;
  locker: ChatLocker;
  publicationMode: PublicationMode;
  translatorTimeoutMs?: number;
  now?: () => number;
  newTurnId?: () => string;
  newRequestId?: () => string;
  logger?: (entry: {
    requestId: string;
    errorCode?: string;
    outcome?: string;
  }) => void;
};

function logMetadata(
  deps: KgFlowDeps,
  entry: { requestId: string; errorCode?: string; outcome?: string },
) {
  if (deps.logger) {
    deps.logger(entry);
    return;
  }
  if (entry.errorCode) {
    console.warn("[kg] turn", entry);
  }
}

export function scopeFromContext(
  context: ResolvedShowroomContext,
  publicationMode: PublicationMode,
): KgScope {
  return {
    tourSlug: context.tourSlug,
    houseId: context.houseId,
    ...(context.sceneId ? { sceneId: context.sceneId } : {}),
    publicationMode,
  };
}

async function clearSessionAfterError(
  deps: KgFlowDeps,
  session: KgChatSession,
  mode: "reset" | "pending" | "unchanged",
): Promise<void> {
  if (mode === "unchanged") {
    return;
  }
  if (mode === "reset") {
    await saveSession(
      deps.store,
      {
        ...session,
        pythonConversationId: undefined,
        lastQuestion: undefined,
        pending: undefined,
      },
      deps.now,
    );
    return;
  }
  await saveSession(deps.store, { ...session, pending: undefined }, deps.now);
}

async function presentationFromBackendError(
  deps: KgFlowDeps,
  session: KgChatSession | undefined,
  error: unknown,
  locale: KgLocale,
  requestId: string,
): Promise<KgPresentation> {
  if (error instanceof KgError) {
    logMetadata(deps, { requestId, errorCode: error.code });

    if (session) {
      if (
        error.code === "conversation_expired" ||
        error.code === "conversation_scope_mismatch"
      ) {
        await clearSessionAfterError(deps, session, "reset");
      } else if (
        error.code === "invalid_selection" ||
        error.code === "invalid_scope"
      ) {
        await clearSessionAfterError(deps, session, "pending");
      }
    }
  } else {
    logMetadata(deps, { requestId, errorCode: "unavailable" });
  }

  return presentationForKgError(error, locale);
}

async function finalizeKgResponse(input: {
  deps: KgFlowDeps;
  session: KgChatSession;
  raw: RawKgResponse;
  scope: KgScope;
  question: string;
  useLlm: boolean;
  locale: KgLocale;
  requestId: string;
}): Promise<KgPresentation> {
  const { deps, session, raw, scope, question, locale, requestId } = input;
  const turnId = (deps.newTurnId ?? randomUUID)();

  let presentation: KgPresentation;
  try {
    presentation = normalizeKgResponse(raw, {
      ...scope,
      selectionTurnId: turnId,
    });
  } catch (error) {
    if (error instanceof KgError) {
      logMetadata(deps, { requestId, errorCode: error.code });
      return presentationForKgError(error, locale);
    }
    logMetadata(deps, { requestId, errorCode: "contract_mismatch" });
    return presentationForKgError(
      new KgError("contract_mismatch", { retryable: false }),
      locale,
    );
  }

  if (presentation.outcome === "degraded") {
    logMetadata(deps, {
      requestId,
      errorCode: presentation.status,
      outcome: presentation.outcome,
    });
  }

  const translation = await translateKgAnswer({
    text: presentation.displayMessage,
    locale,
    translator: deps.translator,
    timeoutMs: deps.translatorTimeoutMs,
  });

  if (translation.translationFailed) {
    logMetadata(deps, {
      requestId,
      errorCode: "translation_failed",
      outcome: presentation.outcome,
    });
  }

  presentation = {
    ...presentation,
    displayMessage: translation.displayMessage,
    ...(translation.originalMessage
      ? { originalMessage: translation.originalMessage }
      : {}),
  };

  const actionable =
    presentation.selectionTurnId !== undefined &&
    isActionableClarification(raw.status as KgStatus);

  if (raw.status === "clarify_scope") {
    await saveSession(
      deps.store,
      {
        ...session,
        pythonConversationId: undefined,
        pending: undefined,
        lastQuestion: undefined,
      },
      deps.now,
    );
  } else {
    const pending =
      actionable && presentation.selectionTurnId
        ? {
            turnId: presentation.selectionTurnId,
            question,
            ...(input.useLlm ? {} : { useLlm: false }),
            objectIds: presentation.candidates.map((item) => item.objectId),
            ...(scope.sceneId ? { sceneId: scope.sceneId } : {}),
          }
        : undefined;

    await saveSession(
      deps.store,
      {
        ...session,
        pythonConversationId: raw.conversationId ?? undefined,
        lastQuestion: question,
        pending,
      },
      deps.now,
    );
  }

  return presentation;
}

/**
 * Normal model-delegated KG turn. Serialized per chatId, translates the input
 * question at the edge for English, calls Python with server-resolved scope,
 * normalizes/translates the authoritative answer and updates the session
 * pointer/pending selection. Never throws: failures degrade into KG cards.
 */
export async function handleAskKgTurn(
  deps: KgFlowDeps,
  input: {
    chatId: string;
    scope: KgScope;
    question: string;
    useLlm?: boolean;
    locale: KgLocale;
    requestId?: string;
  },
): Promise<KgPresentation> {
  const requestId = input.requestId ?? (deps.newRequestId ?? randomUUID)();
  const backend = deps.backend;

  if (!backend) {
    return buildUnavailablePresentation(input.locale);
  }

  return deps.locker.run(input.chatId, async () => {
    try {
      const session = await ensureSessionForScope(
        deps.store,
        input.chatId,
        input.scope,
        deps.now,
      );

      const sourceQuestion = input.question.trim();
      if (!sourceQuestion) {
        return buildInvalidRequestPresentation(input.locale);
      }

      const translatedQuestion = await translateQuestionForKg({
        text: sourceQuestion,
        locale: input.locale,
        translator: deps.translator,
        timeoutMs: deps.translatorTimeoutMs,
      });

      if (!translatedQuestion.ok) {
        logMetadata(deps, { requestId, errorCode: "translation_failed" });
        return buildTranslationFailedPresentation(input.locale);
      }

      const kgQuestion = translatedQuestion.text;
      const request: KgChatRequest = {
        question: kgQuestion,
        houseId: input.scope.houseId,
        sceneId: input.scope.sceneId ?? null,
        objectId: null,
        conversationId: session.pythonConversationId ?? null,
        mode: input.scope.publicationMode,
        useLlm: input.useLlm ?? true,
      };

      let raw: RawKgResponse;
      try {
        raw = await backend.chat(request, { requestId });
      } catch (error) {
        return presentationFromBackendError(
          deps,
          session,
          error,
          input.locale,
          requestId,
        );
      }

      try {
        return await finalizeKgResponse({
          deps,
          session,
          raw,
          scope: input.scope,
          question: kgQuestion,
          locale: input.locale,
          useLlm: request.useLlm,
          requestId,
        });
      } catch (error) {
        logMetadata(deps, { requestId, errorCode: "contract_mismatch" });
        return presentationForKgError(error, input.locale);
      }
    } catch (error) {
      logMetadata(deps, {
        requestId,
        errorCode: error instanceof KgError ? error.code : "unavailable",
      });
      return presentationForKgError(error, input.locale);
    }
  });
}

/**
 * Typed short-circuit for candidate selection. Validates the turn-scoped
 * pending selection under the per-chat lock; stale/double/cross-scope clicks
 * never reach Python.
 */
export async function handleKgSelectionTurn(
  deps: KgFlowDeps,
  input: {
    chatId: string;
    scope: KgScope;
    turnId: string;
    objectId: string;
    locale: KgLocale;
    requestId?: string;
  },
): Promise<KgPresentation> {
  const requestId = input.requestId ?? (deps.newRequestId ?? randomUUID)();
  const backend = deps.backend;

  if (!backend) {
    return buildUnavailablePresentation(input.locale);
  }

  return deps.locker.run(input.chatId, async () => {
    try {
      const session = await deps.store.get(input.chatId);
      if (!session) {
        return buildSelectionExpiredPresentation(input.locale);
      }

      if (!sameScopeBinding(session, input.scope)) {
        return buildSelectionExpiredPresentation(input.locale);
      }

      const pending = session.pending;
      if (!pending || pending.turnId !== input.turnId) {
        if (pending) {
          await clearSessionAfterError(deps, session, "pending");
        }
        return buildSelectionExpiredPresentation(input.locale);
      }

      if (!pending.objectIds.includes(input.objectId)) {
        await clearSessionAfterError(deps, session, "pending");
        return buildSelectionExpiredPresentation(input.locale);
      }

      const request: KgChatRequest = {
        question: pending.question,
        houseId: session.houseId,
        sceneId: session.sceneId ?? null,
        objectId: input.objectId,
        conversationId: session.pythonConversationId ?? null,
        mode: session.publicationMode,
        useLlm: pending.useLlm ?? true,
      };

      let raw: RawKgResponse;
      try {
        raw = await backend.chat(request, { requestId });
      } catch (error) {
        return presentationFromBackendError(
          deps,
          session,
          error,
          input.locale,
          requestId,
        );
      }

      const scope: KgScope = {
        tourSlug: session.tourSlug,
        houseId: session.houseId,
        ...(session.sceneId ? { sceneId: session.sceneId } : {}),
        publicationMode: session.publicationMode,
      };

      try {
        return await finalizeKgResponse({
          deps,
          session,
          raw,
          scope,
          question: pending.question,
          locale: input.locale,
          useLlm: request.useLlm,
          requestId,
        });
      } catch (error) {
        logMetadata(deps, { requestId, errorCode: "contract_mismatch" });
        return presentationForKgError(error, input.locale);
      }
    } catch (error) {
      logMetadata(deps, {
        requestId,
        errorCode: error instanceof KgError ? error.code : "unavailable",
      });
      return presentationForKgError(error, input.locale);
    }
  });
}

/**
 * Selection turns bypass the model and stream the authoritative text part plus
 * a `data-kg-result` part carrying the full structured presentation.
 */
export function createSelectionUiStream(presentation: KgPresentation) {
  return createUIMessageStream({
    execute({ writer }) {
      writer.write({ type: "start" });
      const textId = randomUUID();
      writer.write({ type: "text-start", id: textId });
      writer.write({
        type: "text-delta",
        id: textId,
        delta: presentation.displayMessage,
      });
      writer.write({ type: "text-end", id: textId });
      writer.write({
        type: "data-kg-result",
        id: randomUUID(),
        data: presentation,
      });
      writer.write({ type: "finish" });
    },
  });
}

export { buildCrossHousePresentation, buildInvalidScopePresentation };

/** Recognize the question, leaving object identification to the scoped graph. */
export function isGraphQuestion(text: string): boolean {
  if (/租房|買房|房源|房價|預算|捷運|通勤/.test(text)) return false;
  return /在哪|哪裡|哪邊|哪一個場景|哪個房間|哪一間|哪個空間|何處|找不到|沒(?:有)?看(?:到|見)|看不[到見]|哪個場景|哪些場景|帶我|前往|位置|怎麼去|切換到|尺寸|多大|多高|大小|容量|估價|價格|多少錢|保養|清潔|材質|交付|一起賣|隨屋|用途|做什麼|怎麼用|操作|規格|承重|保固|介紹|是什麼|有什麼用|怎麼使用|使用方式|怎麼開|電壓|功率|能效|耗電|多寬|多深|容納|多少公升|能帶走|可以帶走|擺設嗎|[A-Z]+-(?:S\d+-)?[A-Z]+\d+/i.test(text);
}
