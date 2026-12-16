import { tool } from "ai";

import type { HousingProvider } from "@/lib/housing/port";
import { recommendHousing } from "@/lib/housing/recommend";

import { toRecommendationCriteria, toToolRecommendations } from "./mappers";
import { recommendHousingInput, type RecommendHousingOutput } from "./schemas";

function unavailable(): RecommendHousingOutput {
  return {
    available: false,
    items: [],
    totalEligible: 0,
    totalNear: 0,
    limited: false,
  };
}

export function createRecommendHousingTool(housing: HousingProvider) {
  return tool({
    description:
      "Evaluate the available listings against the customer's stated criteria and return them in a fixed order of fit. Call this after at least two useful questions and once the budget period is clear. Preserve the returned order and explain the returned reasons. If totalEligible is greater than 10, ask up to five focused questions to narrow the list. Never reorder the results.",
    inputSchema: recommendHousingInput,
    execute: async (input) => {
      try {
        const result = await recommendHousing(
          housing,
          toRecommendationCriteria(input),
          input.limit,
        );
        return toToolRecommendations(result);
      } catch (error) {
        console.error("[tools] recommend_housing failed", error);
        return unavailable();
      }
    },
  });
}
