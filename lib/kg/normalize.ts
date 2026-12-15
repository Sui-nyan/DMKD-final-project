import { getKgServerMessages } from "./catalog";
import { KgError } from "./errors";
import type { KgLocale, KgOutcome, KgPresentation } from "./port";
import type { RawKgResponse, KgStatus } from "./schemas";
import { isSceneInTour, type HouseId, type PublicationMode, type TourSlug } from "./showrooms";

export type NormalizeScope = {
  tourSlug: TourSlug;
  houseId: HouseId;
  sceneId?: string;
  publicationMode: PublicationMode;
};

const ANSWER_STATUSES: ReadonlySet<KgStatus> = new Set([
  "answered",
  "scenario_answer",
  "scenario_list",
  "not_found",
  "insufficient_evidence",
  "object_not_visible",
  "not_applicable",
  "needs_product_model",
  "house_target_unknown",
  "aggregation_blocked",
]);

const CLARIFY_STATUSES: ReadonlySet<KgStatus> = new Set([
  "clarify",
  "navigation_clarify",
  "clarify_question",
  "clarify_understanding",
]);

export const ACTIONABLE_CLARIFICATION_STATUSES: readonly KgStatus[] = [
  "clarify",
  "navigation_clarify",
];

export function isActionableClarification(status: KgStatus): boolean {
  return ACTIONABLE_CLARIFICATION_STATUSES.includes(status);
}

export function statusToOutcome(status: KgStatus): KgOutcome {
  if (ANSWER_STATUSES.has(status)) {
    return "answer";
  }
  if (CLARIFY_STATUSES.has(status)) {
    return "clarify";
  }
  if (status === "scene_navigation") {
    return "navigation";
  }
  if (status === "clarify_scope") {
    return "reset";
  }
  if (status === "service_unavailable" || status === "processing_error") {
    return "degraded";
  }
  // Exhaustive guard for future additions to the schema enum.
  return "degraded";
}

function emptyPresentation(
  outcome: KgOutcome,
  status: string,
  displayMessage: string,
  retryable: boolean,
): KgPresentation {
  return {
    schemaVersion: 1,
    outcome,
    status,
    displayMessage,
    citations: [],
    withheldFields: [],
    routes: [],
    candidates: [],
    retryable,
  };
}

/**
 * Parse and project a raw Python response into the single app presentation
 * type. Unknown fields are already stripped by rawKgResponseSchema; this also
 * enforces request scope on candidates/routes and discards diagnostics.
 */
export function normalizeKgResponse(
  raw: RawKgResponse,
  options: NormalizeScope & { selectionTurnId?: string },
): KgPresentation {
  const scope = options;
  if (raw.houseId && raw.houseId !== scope.houseId) {
    throw new KgError("cross_house_reference", { retryable: false });
  }

  const candidates = raw.candidates
    .filter((candidate) => candidate.houseId === scope.houseId)
    .map((candidate) => ({
      objectId: candidate.id,
      label: candidate.label,
      anchor: candidate.anchor,
      sceneIds: candidate.sceneIds.filter((sceneId) =>
        isSceneInTour(scope.tourSlug, sceneId),
      ),
    }));

  const routes = raw.routes
    .filter((route) => isSceneInTour(scope.tourSlug, route.sceneId))
    .map((route) => ({
      sceneId: route.sceneId,
      isCurrentScene: route.isCurrentScene,
    }));

  const citations = raw.citations.map((citation) => ({
    id: citation.id,
    kind: citation.kind,
    ...(citation.sourceId ? { sourceId: citation.sourceId } : {}),
    ...(citation.text ? { text: citation.text } : {}),
    ...(citation.objectId ? { objectId: citation.objectId } : {}),
    ...(citation.sceneId ? { sceneId: citation.sceneId } : {}),
    ...(citation.locator ? { locator: citation.locator } : {}),
  }));

  const withheldFields = raw.withheldFields.map((item) => {
    // Names and reasons only; a value key can never survive projection.
    const projected = { field: item.field, reason: item.reason };
    if ("value" in projected) {
      throw new KgError("contract_mismatch", { retryable: false });
    }
    return projected;
  });

  const outcome = statusToOutcome(raw.status);
  const retryable =
    raw.status === "service_unavailable" || raw.status === "processing_error"
      ? true
      : (raw.retryable ?? outcome === "degraded");

  const actionable =
    isActionableClarification(raw.status) && candidates.length > 0;
  const selectionTurnId =
    actionable && options.selectionTurnId ? options.selectionTurnId : undefined;

  return {
    schemaVersion: 1,
    outcome,
    status: raw.status,
    displayMessage: raw.message,
    citations,
    withheldFields,
    routes,
    candidates,
    ...(selectionTurnId ? { selectionTurnId } : {}),
    retryable,
  };
}

export function buildUnavailablePresentation(locale: KgLocale): KgPresentation {
  return emptyPresentation(
    "degraded",
    "unavailable",
    getKgServerMessages(locale).unavailable,
    true,
  );
}

export function buildTranslationFailedPresentation(
  locale: KgLocale,
): KgPresentation {
  return emptyPresentation(
    "degraded",
    "translation_failed",
    getKgServerMessages(locale).translationFailed,
    true,
  );
}

export function buildContractMismatchPresentation(
  locale: KgLocale,
): KgPresentation {
  return emptyPresentation(
    "degraded",
    "contract_mismatch",
    getKgServerMessages(locale).contractMismatch,
    false,
  );
}

export function buildInvalidRequestPresentation(locale: KgLocale): KgPresentation {
  return emptyPresentation(
    "degraded",
    "invalid_request",
    getKgServerMessages(locale).invalidRequest,
    false,
  );
}

export function buildSelectionExpiredPresentation(
  locale: KgLocale,
): KgPresentation {
  return emptyPresentation(
    "reset",
    "invalid_selection",
    getKgServerMessages(locale).selectionExpired,
    false,
  );
}

export function buildConversationResetPresentation(
  locale: KgLocale,
  status: "conversation_expired" | "conversation_scope_mismatch",
): KgPresentation {
  const messages = getKgServerMessages(locale);
  return emptyPresentation(
    "reset",
    status,
    status === "conversation_expired"
      ? messages.conversationExpired
      : messages.conversationScopeMismatch,
    false,
  );
}

export function buildInvalidScopePresentation(locale: KgLocale): KgPresentation {
  return emptyPresentation(
    "answer",
    "invalid_scope",
    getKgServerMessages(locale).invalidScope,
    false,
  );
}

export function buildCrossHousePresentation(locale: KgLocale): KgPresentation {
  return emptyPresentation(
    "answer",
    "cross_house_reference",
    getKgServerMessages(locale).crossHouseReference,
    false,
  );
}

export function presentationForKgError(
  error: unknown,
  locale: KgLocale,
): KgPresentation {
  if (error instanceof KgError) {
    switch (error.code) {
      case "unavailable":
        return buildUnavailablePresentation(locale);
      case "contract_mismatch":
        return buildContractMismatchPresentation(locale);
      case "translation_failed":
        return buildTranslationFailedPresentation(locale);
      case "conversation_expired":
      case "conversation_scope_mismatch":
        return buildConversationResetPresentation(locale, error.code);
      case "invalid_selection":
        return buildSelectionExpiredPresentation(locale);
      case "invalid_scope":
        return buildInvalidScopePresentation(locale);
      case "cross_house_reference":
        return buildCrossHousePresentation(locale);
      case "invalid_request":
      default:
        return buildInvalidRequestPresentation(locale);
    }
  }
  return buildUnavailablePresentation(locale);
}
