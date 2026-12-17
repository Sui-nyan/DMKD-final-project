import type {
  HousingOption,
  TourMarker,
  TourPanorama,
} from "@/lib/housing/port";
import type {
  RecommendationCriteria,
  RecommendationResult,
} from "@/lib/housing/recommend";

import type {
  RecommendHousingInput,
  RecommendHousingOutput,
  ToolHousingOption,
  ToolTourMarker,
  ToolTourPanoramaSummary,
} from "./schemas";

/**
 * The only place where the model-facing schema meets the housing contract.
 * A richer query type can be built here later without changing the tool.
 */
export function toRecommendationCriteria(
  input: RecommendHousingInput,
): RecommendationCriteria {
  return {
    intent: input.intent,
    budget: input.budget,
    locations: input.locations,
    minBedrooms: input.minBedrooms,
    minBathrooms: input.minBathrooms,
    minAreaSquareFeet: input.minAreaSquareFeet,
    mustHave: input.mustHave,
    prefer: input.prefer,
  };
}

/**
 * Keep the model/UI payload deliberately narrower than the provider entity so
 * the data backend can evolve without breaking the chat contract.
 */
export function toToolHousingOption(option: HousingOption): ToolHousingOption {
  return {
    id: option.id,
    title: option.title,
    price: option.price,
    location: option.location,
    summary: option.summary,
    tourUrl: option.tourUrl,
    attributes: option.attributes,
  };
}

export function toToolRecommendations(
  result: RecommendationResult,
): RecommendHousingOutput {
  return {
    available: true,
    criteria: result.criteria,
    items: result.items.map((item) => ({
      tier: item.tier,
      rank: item.rank,
      option: toToolHousingOption(item.option),
      reasons: item.reasons,
      ...(item.provenance ? { provenance: item.provenance } : {}),
    })),
    totalEligible: result.totalEligible,
    totalNear: result.totalNear,
    limited: result.limited,
  };
}

/** Panorama ids are the only way into the scene tools, so keep them short. */
export function toTourPanoramaSummary(
  panorama: TourPanorama,
): ToolTourPanoramaSummary {
  return {
    id: panorama.id,
    name: panorama.name,
    markerCount: panorama.markers.length,
  };
}

/** Flatten a marker together with its panorama so a result stands on its own. */
export function toTourMarker(
  marker: TourMarker,
  panorama: TourPanorama,
): ToolTourMarker {
  return {
    id: marker.id,
    name: marker.name,
    panoramaId: panorama.id,
    panoramaName: panorama.name,
    category: marker.category,
    description: marker.description,
  };
}
