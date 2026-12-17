import { z } from "zod";

import {
  HOUSING_FEATURES,
  HOUSING_PRICE_INCLUSIONS,
} from "@/lib/housing/port";

/** Model-facing input contracts. Criteria are explicit facts from the dialogue. */
export const housingFeatureSchema = z.enum(HOUSING_FEATURES);
export const housingPriceInclusionSchema = z.enum(HOUSING_PRICE_INCLUSIONS);

export const recommendationBudgetSchema = z
  .strictObject({
    min: z
      .number()
      .nonnegative()
      .optional()
      .describe("Minimum budget in New Taiwan dollars."),
    max: z
      .number()
      .positive()
      .optional()
      .describe("Maximum budget in New Taiwan dollars."),
    period: z
      .enum(["month", "total"])
      .describe(
        "What the budget covers: monthly rent or the total purchase price. Ask the customer instead of guessing.",
      ),
    includes: z
      .array(housingPriceInclusionSchema)
      .max(HOUSING_PRICE_INCLUSIONS.length)
      .optional()
      .describe(
        "Items the customer's budget must cover, only when the customer stated them (for example management fee, utilities or parking). Omit if unclear.",
      ),
  })
  .refine(
    (budget) => budget.min !== undefined || budget.max !== undefined,
    { message: "budget needs a minimum or maximum" },
  )
  .refine(
    (budget) =>
      budget.min === undefined ||
      budget.max === undefined ||
      budget.min <= budget.max,
    { message: "budget.min must not exceed budget.max" },
  );

export const recommendationCriteriaSchema = z.strictObject({
  intent: z
    .enum(["buy", "rent"])
    .optional()
    .describe("Whether the customer wants to buy or rent, when stated."),
  budget: recommendationBudgetSchema
    .optional()
    .describe("Only a budget the customer actually stated."),
  locations: z
    .array(z.string().trim().min(1).max(80))
    .max(5)
    .optional()
    .describe("Districts, neighbourhoods or MRT areas the customer stated."),
  minBedrooms: z
    .number()
    .int()
    .nonnegative()
    .max(20)
    .optional()
    .describe("Minimum bedrooms the customer requires."),
  minBathrooms: z
    .number()
    .int()
    .nonnegative()
    .max(20)
    .optional()
    .describe("Minimum bathrooms the customer requires."),
  minAreaSquareFeet: z
    .number()
    .positive()
    .max(100_000)
    .optional()
    .describe("Minimum floor area in square feet, when stated."),
  mustHave: z
    .array(housingFeatureSchema)
    .max(HOUSING_FEATURES.length)
    .optional()
    .describe(
      "Features the customer treats as mandatory. Never put guesses here.",
    ),
  prefer: z
    .array(housingFeatureSchema)
    .max(HOUSING_FEATURES.length)
    .optional()
    .describe("Nice-to-have features the customer mentioned."),
});

export type RecommendationCriteriaSnapshot = z.infer<
  typeof recommendationCriteriaSchema
>;

export const recommendHousingInput = recommendationCriteriaSchema.extend({
  limit: z
    .number()
    .int()
    .min(1)
    .max(10)
    .default(10)
    .describe("Maximum number of exact matches to show."),
});

export const propertyIdInput = z.object({
  propertyId: z
    .string()
    .min(1)
    .max(128)
    .describe("Opaque id from a previous recommend_housing result."),
});

export const tourSceneInput = z.object({
  tourId: z
    .string()
    .min(1)
    .max(128)
    .describe("Tour id from a previous get_property_tour result."),
  panoramaId: z
    .string()
    .min(1)
    .max(128)
    .optional()
    .describe(
      "Panorama id from the same tour. Defaults to the first panorama.",
    ),
});

export const findTourMarkerInput = z.object({
  tourId: z
    .string()
    .min(1)
    .max(128)
    .describe("Tour id from a previous get_property_tour result."),
  query: z
    .string()
    .trim()
    .min(1)
    .max(80)
    .describe(
      "Room, feature or category to look for, such as 'kitchen island', 'balcony' or 'storage'.",
    ),
});

export const tourMarkerInput = tourSceneInput.extend({
  markerId: z
    .string()
    .min(1)
    .max(128)
    .describe("Marker id from a previous list_tour_markers or find_tour_marker result."),
});

export type RecommendHousingInput = z.infer<typeof recommendHousingInput>;

/** Output shape shared by the tools and the chat UI. */
export const localizedTextSchema = z.union([
  z.string(),
  z.record(z.string(), z.string()),
]);

export const housingPriceSchema = z.object({
  amount: z.number().nonnegative(),
  currency: z.string(),
  period: z.enum(["total", "month"]).optional(),
  includes: z.array(housingPriceInclusionSchema).optional(),
});

export const toolHousingOptionSchema = z.object({
  id: z.string(),
  title: localizedTextSchema,
  price: housingPriceSchema.optional(),
  location: z.string().optional(),
  summary: z.string().optional(),
  tourUrl: z.string().optional(),
  attributes: z
    .record(z.string(), z.union([z.string(), z.number(), z.boolean()]))
    .optional(),
});

export type ToolHousingOption = z.infer<typeof toolHousingOptionSchema>;

export const housingProvenanceSchema = z.object({
  sourceId: z.string().optional(),
  verifiedAt: z.string().optional(),
  factStatus: z.enum(["confirmed", "estimated", "unknown"]).optional(),
});

export const recommendationReasonSchema = z.object({
  code: z.enum([
    "availability",
    "intent",
    "budget",
    "location",
    "bedrooms",
    "bathrooms",
    "area",
    "feature",
  ]),
  status: z.enum(["matched", "unmet", "unverified"]),
  feature: housingFeatureSchema.optional(),
  value: z.union([z.string(), z.number()]).optional(),
});

export type RecommendationReason = z.infer<
  typeof recommendationReasonSchema
>;

export const recommendedHousingSchema = z.object({
  tier: z.enum(["match", "near"]),
  rank: z.number().int().positive(),
  option: toolHousingOptionSchema,
  reasons: z.array(recommendationReasonSchema).max(30),
  provenance: housingProvenanceSchema.optional(),
});

export const recommendHousingOutputSchema = z.object({
  available: z.boolean(),
  /** `unavailable` means the lookup failed; an empty available result means no match. */
  error: z.enum(["unavailable", "stale"]).optional(),
  criteria: recommendationCriteriaSchema.optional(),
  items: z.array(recommendedHousingSchema),
  totalEligible: z.number().int().nonnegative(),
  totalNear: z.number().int().nonnegative(),
  limited: z.boolean(),
});

export type RecommendHousingOutput = z.infer<
  typeof recommendHousingOutputSchema
>;
export type RecommendedHousingOutput = z.infer<typeof recommendedHousingSchema>;

/** Kept only so old tab-scoped transcripts can still render their cards. */
export const searchHousingOutputSchema = z.object({
  items: z.array(toolHousingOptionSchema),
  total: z.number().optional(),
});

export const getPropertyDetailsOutputSchema = z.object({
  item: toolHousingOptionSchema.nullable(),
});

export const tourRefSchema = z.object({
  url: z.string(),
  embedUrl: z.string().optional(),
  provider: z.string().optional(),
  tourId: z.string().optional(),
});

/** Panorama-level summary: enough to pick a room, no marker payload. */
export const tourPanoramaSummarySchema = z.object({
  id: z.string(),
  name: localizedTextSchema,
  markerCount: z.number(),
});

export const tourMarkerSchema = z.object({
  id: z.string(),
  name: localizedTextSchema,
  panoramaId: z.string(),
  panoramaName: localizedTextSchema,
  category: z.array(z.string()).optional(),
  description: localizedTextSchema.optional(),
});

export type ToolTourPanoramaSummary = z.infer<
  typeof tourPanoramaSummarySchema
>;
export type ToolTourMarker = z.infer<typeof tourMarkerSchema>;

export const getPropertyTourOutputSchema = z.object({
  tour: tourRefSchema.nullable(),
  panoramas: z.array(tourPanoramaSummarySchema),
});

export const tourMarkersOutputSchema = z.object({
  markers: z.array(tourMarkerSchema),
});

export const findTourMarkerOutputSchema = z.object({
  matches: z.array(tourMarkerSchema),
});

export const getTourMarkerOutputSchema = z.object({
  marker: tourMarkerSchema.nullable(),
});
