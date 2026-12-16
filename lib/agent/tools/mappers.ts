import type {
  HousingOption,
  HousingQuery,
  TourMarker,
  TourPanorama,
} from "@/lib/housing/port";

import type {
  SearchHousingInput,
  ToolHousingOption,
  ToolTourMarker,
  ToolTourPanoramaSummary,
} from "./schemas";

/**
 * The only place where the model-facing schema meets the provider contract.
 * A richer query type can be built here later without changing the tool.
 */
export function toHousingQuery(input: SearchHousingInput): HousingQuery {
  return {
    intent: input.intent,
    budgetMin: input.budgetMin,
    budgetMax: input.budgetMax,
    locations: input.locations,
    limit: input.limit,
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
