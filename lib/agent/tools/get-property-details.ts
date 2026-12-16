import { tool } from "ai";

import type { HousingProvider } from "@/lib/housing/port";

import { toToolHousingOption } from "./mappers";
import { propertyIdInput } from "./schemas";

export function createGetPropertyDetailsTool(housing: HousingProvider) {
  return tool({
    description:
      "Fetch more detail about one housing option that appeared in a previous recommend_housing result. Returns null when the id is unknown.",
    inputSchema: propertyIdInput,
    execute: async ({ propertyId }) => {
      try {
        const item = await housing.getDetails(propertyId);
        return { item: item ? toToolHousingOption(item) : null };
      } catch (error) {
        console.error("[tools] get_property_details failed", error);
        return { item: null };
      }
    },
  });
}
