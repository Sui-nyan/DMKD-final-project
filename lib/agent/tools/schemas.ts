import { z } from "zod";

/**
 * Model-facing input contracts. Keep these deliberately small: the real KG
 * fields are not defined yet, so only a few stable filters are exposed here.
 * When the search shape changes, this file and `mappers.ts` are the only
 * pieces that need to move with it.
 */
export const searchHousingInput = z.object({
  intent: z
    .enum(["buy", "rent"])
    .optional()
    .describe("Whether the customer wants to buy or rent."),
  budgetMin: z
    .number()
    .nonnegative()
    .optional()
    .describe("Minimum budget in New Taiwan dollars."),
  budgetMax: z
    .number()
    .positive()
    .optional()
    .describe("Maximum budget in New Taiwan dollars."),
  locations: z
    .array(z.string().min(1))
    .max(5)
    .optional()
    .describe("Preferred districts, neighbourhoods or MRT areas."),
  limit: z
    .number()
    .int()
    .min(1)
    .max(8)
    .default(5)
    .describe("Maximum number of options to return."),
});

export const propertyIdInput = z.object({
  propertyId: z
    .string()
    .min(1)
    .max(128)
    .describe("Opaque id from a previous search_housing result."),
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

export type SearchHousingInput = z.infer<typeof searchHousingInput>;

/** Output shape shared by the tools and the chat UI. */
export const localizedTextSchema = z.union([
  z.string(),
  z.record(z.string(), z.string()),
]);

export const housingPriceSchema = z.object({
  amount: z.number().nonnegative(),
  currency: z.string(),
  period: z.enum(["total", "month"]).optional(),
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
