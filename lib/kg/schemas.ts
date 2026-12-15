import { z } from "zod";

import type { KgPresentation } from "./port";

export const localeSchema = z.enum(["en", "zh-TW"]);

export const chatIdSchema = z.uuid();

export const houseIdSchema = z.enum(["HOUSE-A", "HOUSE-B"]);
export const publicationModeSchema = z.enum(["showroom", "formal"]);
export const tourSlugSchema = z.enum(["house-a", "house-b"]);

/** The only body contract accepted by POST /api/chat. */
export const chatRequestBody = z
  .object({
    locale: localeSchema,
    messages: z.array(z.unknown()).min(1).max(40),
    chatId: chatIdSchema,
    showroomContext: z
      .object({
        tour: tourSlugSchema,
        scene: z.string().max(32).optional(),
      })
      .strict()
      .optional(),
    kgSelection: z
      .object({
        turnId: z.uuid(),
        objectId: z.string().min(1).max(100),
      })
      .strict()
      .optional(),
  })
  .strict();

export type ChatRequestBody = z.infer<typeof chatRequestBody>;

/** ask_showroom_kg accepts no model-supplied scope/question/translation. */
export const askShowroomKgInput = z.object({}).strict();

const candidateSchema = z.object({
  id: z.string().min(1).max(100),
  label: z.string().min(1).max(500),
  anchor: z.string().max(500).default(""),
  houseId: houseIdSchema,
  // Navigation clarification candidates carry destinations instead of
  // sceneIds in the Python service; an absent list is represented as [].
  sceneIds: z.array(z.string().min(1).max(64)).max(50).default([]),
});

const citationSchema = z.object({
  id: z.string().min(1).max(200),
  kind: z.enum(["claim", "document", "observation"]),
  sourceId: z.string().max(200).nullish(),
  text: z.string().max(20_000).nullish(),
  objectId: z.string().max(100).nullish(),
  sceneId: z.string().max(64).nullish(),
  locator: z.string().max(500).nullish(),
});

const routeSchema = z.object({
  sceneId: z.string().min(1).max(64),
  label: z.string().max(200).optional(),
  isCurrentScene: z.boolean(),
});

const withheldFieldSchema = z.object({
  field: z.string().min(1).max(100),
  reason: z.string().min(1).max(100),
});

const kgStatusSchema = z.enum([
  "answered",
  "clarify",
  "clarify_question",
  "clarify_scope",
  "clarify_understanding",
  "not_found",
  "insufficient_evidence",
  "scene_navigation",
  "navigation_clarify",
  "object_not_visible",
  "needs_product_model",
  "not_applicable",
  "scenario_answer",
  "scenario_list",
  "aggregation_blocked",
  "house_target_unknown",
  "service_unavailable",
  "processing_error",
]);

export type KgStatus = z.infer<typeof kgStatusSchema>;

/**
 * Stable projection of a raw Python `/api/rag/chat` response. Unknown keys
 * (diagnostics, evidence values, raw URLs, etc.) are stripped by zod.
 */
export const rawKgResponseSchema = z.object({
  status: kgStatusSchema,
  message: z.string().min(1).max(20_000),
  conversationId: z.uuid().nullable().optional(),
  houseId: houseIdSchema.optional(),
  sceneId: z.string().nullable().optional(),
  publicationMode: publicationModeSchema.optional(),
  candidates: z.array(candidateSchema).max(50).default([]),
  citations: z.array(citationSchema).max(200).default([]),
  routes: z.array(routeSchema).max(20).default([]),
  withheldFields: z.array(withheldFieldSchema).max(100).default([]),
  retryable: z.boolean().optional(),
});

export type RawKgResponse = z.infer<typeof rawKgResponseSchema>;

export const kgPresentationSchema: z.ZodType<KgPresentation> = z.object({
  schemaVersion: z.literal(1),
  outcome: z.enum(["answer", "clarify", "navigation", "degraded", "reset"]),
  status: z.string(),
  displayMessage: z.string().min(1),
  originalMessage: z.string().optional(),
  citations: z.array(
    z.object({
      id: z.string(),
      kind: z.enum(["claim", "document", "observation"]),
      sourceId: z.string().optional(),
      text: z.string().optional(),
      objectId: z.string().optional(),
      sceneId: z.string().optional(),
      locator: z.string().optional(),
    }),
  ),
  withheldFields: z.array(
    z.object({
      field: z.string(),
      reason: z.string(),
    }),
  ),
  routes: z.array(
    z.object({
      sceneId: z.string(),
      isCurrentScene: z.boolean(),
    }),
  ),
  candidates: z.array(
    z.object({
      objectId: z.string(),
      label: z.string(),
      anchor: z.string(),
      sceneIds: z.array(z.string()),
    }),
  ),
  selectionTurnId: z.uuid().optional(),
  retryable: z.boolean(),
});
