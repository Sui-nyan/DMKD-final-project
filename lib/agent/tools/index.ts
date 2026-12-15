import "server-only";

import type { HousingProvider, TourSceneProvider } from "@/lib/housing/port";

import { createFindTourMarkerTool } from "./find-tour-marker";
import { createGetPropertyDetailsTool } from "./get-property-details";
import { createGetPropertyTourTool } from "./get-property-tour";
import { createGetTourMarkerTool } from "./get-tour-marker";
import { createListTourMarkersTool } from "./list-tour-markers";
import { createSearchHousingTool } from "./search-housing";

export type ChatToolDependencies = {
  housing: HousingProvider;
  /** Omitted when the backend has no tour data, which drops the scene tools. */
  tourScenes?: TourSceneProvider;
};

/**
 * Build the tool set for one chat request. Dependencies are passed in so a
 * Neo4j-backed provider can be swapped in without touching this file.
 */
export function createChatTools({
  housing,
  tourScenes,
}: ChatToolDependencies) {
  return {
    search_housing: createSearchHousingTool(housing),
    get_property_details: createGetPropertyDetailsTool(housing),
    get_property_tour: createGetPropertyTourTool(housing, tourScenes),
    ...(tourScenes
      ? {
          list_tour_markers: createListTourMarkersTool(tourScenes),
          find_tour_marker: createFindTourMarkerTool(tourScenes),
          get_tour_marker: createGetTourMarkerTool(tourScenes),
        }
      : {}),
  };
}
