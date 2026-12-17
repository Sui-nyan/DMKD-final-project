import type { AppLocale } from "@/i18n/routing";

import type { HouseId, PublicationMode, TourSlug } from "./showrooms";
import type { RawKgResponse } from "./schemas";

export type KgLocale = AppLocale;

export type KgOutcome = "answer" | "clarify" | "navigation" | "degraded" | "reset";

export type KgCitation = {
  id: string;
  kind: "claim" | "document" | "observation";
  sourceId?: string;
  text?: string;
  objectId?: string;
  sceneId?: string;
  locator?: string;
};

export type KgRoute = {
  sceneId: string;
  isCurrentScene: boolean;
};

export type KgCandidate = {
  objectId: string;
  label: string;
  anchor: string;
  sceneIds: string[];
};

export type KgWithheldField = {
  field: string;
  reason: string;
};

/**
 * Authoritative UI payload. Either a tool output (normal turn) or the data of
 * a `data-kg-result` UI message part (selection short-circuit).
 */
export type KgPresentation = {
  schemaVersion: 1;
  outcome: KgOutcome;
  status: string;
  /** Localized authoritative UI message. Never produced by the chat model. */
  displayMessage: string;
  /** Python's original zh-TW message when a translation was attempted. */
  originalMessage?: string;
  citations: KgCitation[];
  withheldFields: KgWithheldField[];
  routes: KgRoute[];
  candidates: KgCandidate[];
  /** Present only on actionable clarifications. */
  selectionTurnId?: string;
  retryable: boolean;
};

export type KgChatRequest = {
  question: string;
  houseId: HouseId;
  sceneId: string | null;
  objectId: string | null;
  conversationId: string | null;
  mode: PublicationMode;
  useLlm: boolean;
};

export type KgScope = {
  tourSlug: TourSlug;
  houseId: HouseId;
  sceneId?: string;
  publicationMode: PublicationMode;
};

export type KgBackend = {
  chat(
    request: KgChatRequest,
    options?: { requestId?: string; signal?: AbortSignal },
  ): Promise<RawKgResponse>;
};

export type TranslationDirection = "en-to-zh-TW" | "zh-TW-to-en";

export type Translator = (input: {
  text: string;
  direction: TranslationDirection;
  signal?: AbortSignal;
}) => Promise<string>;
