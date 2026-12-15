import { tool } from "ai";

import type { TourSceneProvider } from "@/lib/housing/port";

import { toTourMarker } from "./mappers";
import { tourSceneInput } from "./schemas";

export function createListTourMarkersTool(tourScenes: TourSceneProvider) {
  return tool({
    description:
      "List the markers (notable features such as the kitchen island, a window wall or the wardrobe) inside one panorama of a 360-degree tour. Use a tourId and panoramaId from get_property_tour; the first panorama is used when panoramaId is omitted. The customer opens the tour themselves, so this only describes what is there.",
    inputSchema: tourSceneInput,
    execute: async ({ tourId, panoramaId }) => {
      try {
        const scene = await tourScenes.getScene(tourId);
        if (!scene) {
          return { markers: [] };
        }

        const panorama = panoramaId
          ? scene.panoramas.find((candidate) => candidate.id === panoramaId)
          : scene.panoramas[0];

        if (!panorama) {
          return { markers: [] };
        }

        return {
          markers: panorama.markers.map((marker) =>
            toTourMarker(marker, panorama),
          ),
        };
      } catch (error) {
        console.error("[tools] list_tour_markers failed", error);
        return { markers: [] };
      }
    },
  });
}
