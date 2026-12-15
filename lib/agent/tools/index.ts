import type { ToolSet } from "ai";

import type { HousingProvider } from "@/lib/housing/port";
import type { KgLocale, KgPresentation } from "@/lib/kg/port";

import { createAskShowroomKgTool } from "../kg/ask-tool";
import { createGetPropertyDetailsTool } from "./get-property-details";
import { createGetPropertyTourTool } from "./get-property-tour";
import { createSearchHousingTool } from "./search-housing";

export type ChatToolDependencies = {
  housing?: HousingProvider;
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
export function createChatTools({ housing, kg }: ChatToolDependencies): ToolSet {
  const tools: ToolSet = {};

  if (housing) {
    tools.search_housing = createSearchHousingTool(housing);
    tools.get_property_details = createGetPropertyDetailsTool(housing);
    tools.get_property_tour = createGetPropertyTourTool(housing);
  }

  if (kg) {
    tools.ask_showroom_kg = createAskShowroomKgTool(kg);
  }

  return tools;
}
