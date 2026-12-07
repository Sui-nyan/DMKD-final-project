import "server-only";

import type { HousingProvider } from "@/lib/housing/port";

import { createGetPropertyDetailsTool } from "./get-property-details";
import { createGetPropertyTourTool } from "./get-property-tour";
import { createSearchHousingTool } from "./search-housing";

export type ChatToolDependencies = {
  housing: HousingProvider;
};

/**
 * Build the tool set for one chat request. Dependencies are passed in so a
 * Neo4j-backed provider can be swapped in without touching this file.
 */
export function createChatTools({ housing }: ChatToolDependencies) {
  return {
    search_housing: createSearchHousingTool(housing),
    get_property_details: createGetPropertyDetailsTool(housing),
    get_property_tour: createGetPropertyTourTool(housing),
  };
}
