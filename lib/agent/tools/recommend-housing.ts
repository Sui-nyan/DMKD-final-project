import { tool } from "ai";

import {
  HousingProviderError,
  type HousingProvider,
} from "@/lib/housing/port";
import {
  normalizeCriteria,
  recommendHousing,
  type RecommendationCriteria,
} from "@/lib/housing/recommend";

import { toRecommendationCriteria, toToolRecommendations } from "./mappers";
import { recommendHousingInput, type RecommendHousingOutput } from "./schemas";

function unavailable(
  criteria: RecommendationCriteria,
  error: "unavailable" | "stale" = "unavailable",
): RecommendHousingOutput {
  return {
    available: false,
    error,
    criteria,
    items: [],
    totalEligible: 0,
    totalNear: 0,
    limited: false,
  };
}

export function createRecommendHousingTool(housing: HousingProvider) {
  return tool({
    description:
      "Evaluate the available listings against the customer's stated criteria and return them in a fixed order of fit. Call this only after at least two useful questions and once the budget period (and, for rent, what the budget includes) is clear. Pass only criteria the customer stated. Preserve the returned order and explain the returned reasons. Exact matches have tier 'match'; near matches have tier 'near' and must be presented as trade-offs. If totalEligible is greater than 10, ask up to five focused questions to narrow the list. Never reorder the results. If available is false, the lookup failed; if available is true with no items, no current listing satisfies every requirement.",
    inputSchema: recommendHousingInput,
    execute: async (input) => {
      const criteria = normalizeCriteria(toRecommendationCriteria(input));
      try {
        const result = await recommendHousing(housing, criteria, input.limit);
        return toToolRecommendations(result);
      } catch (error) {
        console.error("[tools] recommend_housing failed", error);
        const stale =
          error instanceof HousingProviderError && error.code === "stale";
        return unavailable(criteria, stale ? "stale" : "unavailable");
      }
    },
  });
}
