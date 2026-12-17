import { tool } from "ai";

import type { HousingProvider, TourSceneProvider } from "@/lib/housing/port";

import { toTourPanoramaSummary } from "./mappers";
import { propertyIdInput } from "./schemas";

export function createGetPropertyTourTool(
  housing: HousingProvider,
  tourScenes?: TourSceneProvider,
) {
  return tool({
    description:
      "Resolve the 360-degree tour link for a housing option that appeared in a previous recommend_housing result, together with the panorama ids inside that tour. Pass the returned tourId and panorama ids to list_tour_markers, find_tour_marker or get_tour_marker. Returns null when no tour is available.",
    inputSchema: propertyIdInput,
    execute: async ({ propertyId }) => {
      try {
        const tour = await housing.getTour(propertyId);
        if (!tour) {
          return { tour: null, panoramas: [] };
        }

        const scene =
          tour.tourId && tourScenes
            ? await tourScenes.getScene(tour.tourId)
            : null;

        return {
          tour,
          panoramas: scene ? scene.panoramas.map(toTourPanoramaSummary) : [],
        };
      } catch (error) {
        console.error("[tools] get_property_tour failed", error);
        return { tour: null, panoramas: [] };
      }
    },
  });
}
