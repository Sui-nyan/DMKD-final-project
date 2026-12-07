import { tool } from "ai";

import type { HousingProvider } from "@/lib/housing/port";

import { toHousingQuery, toToolHousingOption } from "./mappers";
import { searchHousingInput } from "./schemas";

export function createSearchHousingTool(housing: HousingProvider) {
  return tool({
    description:
      "Search available housing options. Call this when the customer has given enough criteria, such as a budget or a preferred location. Only describe options returned by this tool.",
    inputSchema: searchHousingInput,
    execute: async (input) => {
      try {
        const result = await housing.search(toHousingQuery(input));

        return {
          items: result.items.map(toToolHousingOption),
          total: result.total,
        };
      } catch (error) {
        console.error("[tools] search_housing failed", error);
        return { items: [], total: 0 };
      }
    },
  });
}
