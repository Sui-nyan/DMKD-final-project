import { tool } from "ai";

import type { TourSceneProvider } from "@/lib/housing/port";

import { toTourMarker } from "./mappers";
import { tourMarkerInput } from "./schemas";

export function createGetTourMarkerTool(tourScenes: TourSceneProvider) {
  return tool({
    description:
      "Fetch the full description of one marker in a 360-degree tour, including the panorama it sits in. Use a markerId from list_tour_markers or find_tour_marker. Returns null when the marker is unknown.",
    inputSchema: tourMarkerInput,
    execute: async ({ tourId, panoramaId, markerId }) => {
      try {
        const scene = await tourScenes.getScene(tourId);
        if (!scene) {
          return { marker: null };
        }

        const panoramas = panoramaId
          ? [
              ...scene.panoramas.filter(
                (candidate) => candidate.id === panoramaId,
              ),
              ...scene.panoramas.filter(
                (candidate) => candidate.id !== panoramaId,
              ),
            ]
          : scene.panoramas;

        for (const panorama of panoramas) {
          const marker = panorama.markers.find(
            (candidate) => candidate.id === markerId,
          );

          if (marker) {
            return { marker: toTourMarker(marker, panorama) };
          }
        }

        return { marker: null };
      } catch (error) {
        console.error("[tools] get_tour_marker failed", error);
        return { marker: null };
      }
    },
  });
}
