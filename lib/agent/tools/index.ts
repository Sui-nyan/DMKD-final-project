import type { ToolSet } from "ai";

import type { HousingProvider, TourSceneProvider } from "@/lib/housing/port";
import type { KgLocale, KgPresentation } from "@/lib/kg/port";

import { createAskShowroomKgTool } from "../kg/ask-tool";
import { createFindTourMarkerTool } from "./find-tour-marker";
import { createGetPropertyDetailsTool } from "./get-property-details";
import { createGetPropertyTourTool } from "./get-property-tour";
import { createGetTourMarkerTool } from "./get-tour-marker";
import { createListTourMarkersTool } from "./list-tour-markers";
import { createRecommendHousingTool } from "./recommend-housing";

export type ChatToolDependencies = {
  housing?: HousingProvider;
  /** Omitted when the backend has no tour data, which drops the scene tools. */
  tourScenes?: TourSceneProvider;
  kg?: {
    ask: () => Promise<KgPresentation>;
    locale: KgLocale;
  };
};

/**
 * Build the tool set for one chat request. Dependencies are passed in so a
 * Neo4j-backed provider or the KG client can be swapped without touching this
 * file. `ask_showroom_kg` is present only when a valid scope + provider exist.
 */
export function createChatTools({
  housing,
  tourScenes,
  kg,
}: ChatToolDependencies): ToolSet {
  const tools: ToolSet = {};

  if (housing) {
    tools.recommend_housing = createRecommendHousingTool(housing);
    tools.get_property_details = createGetPropertyDetailsTool(housing);
    tools.get_property_tour = createGetPropertyTourTool(housing, tourScenes);

    if (tourScenes) {
      tools.list_tour_markers = createListTourMarkersTool(tourScenes);
      tools.find_tour_marker = createFindTourMarkerTool(tourScenes);
      tools.get_tour_marker = createGetTourMarkerTool(tourScenes);
    }
  }

  if (kg) {
    tools.ask_showroom_kg = createAskShowroomKgTool(kg);
  }

  return tools;
}
