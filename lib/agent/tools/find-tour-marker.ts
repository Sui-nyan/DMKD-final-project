import { tool } from "ai";

import type { LocalizedText, TourSceneProvider } from "@/lib/housing/port";

import { toTourMarker } from "./mappers";
import { findTourMarkerInput } from "./schemas";

/** Marker lists in a tour are short, but a broad query must not flood the model. */
const MAX_MATCHES = 12;

function contains(text: string, query: string) {
  return text.toLowerCase().includes(query);
}

function matchesText(value: LocalizedText, query: string) {
  return typeof value === "string"
    ? contains(value, query)
    : Object.values(value).some((text) => contains(text, query));
}

export function createFindTourMarkerTool(tourScenes: TourSceneProvider) {
  return tool({
    description:
      "Search every panorama of a 360-degree tour for markers whose name, category or description matches the query, for example 'kitchen island', 'balcony' or 'storage'. Use a tourId from get_property_tour. Returns up to 12 matches; the customer opens the tour themselves, so this only locates what is there.",
    inputSchema: findTourMarkerInput,
    execute: async ({ tourId, query }) => {
      try {
        const term = query.toLowerCase();
        const scene = await tourScenes.getScene(tourId);
        if (!scene) {
          return { matches: [] };
        }

        const matches = [];
        panoramaLoop: for (const panorama of scene.panoramas) {
          for (const marker of panorama.markers) {
            if (matches.length >= MAX_MATCHES) {
              break panoramaLoop;
            }

            const hit =
              matchesText(marker.name, term) ||
              (marker.category ?? []).some((category) =>
                contains(category, term),
              ) ||
              (marker.description
                ? matchesText(marker.description, term)
                : false);

            if (hit) {
              matches.push(toTourMarker(marker, panorama));
            }
          }
        }

        return { matches };
      } catch (error) {
        console.error("[tools] find_tour_marker failed", error);
        return { matches: [] };
      }
    },
  });
}
