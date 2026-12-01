import { tool } from "ai";

import type { HousingProvider } from "@/lib/housing/port";

import { propertyIdInput } from "./schemas";

export function createGetPropertyTourTool(housing: HousingProvider) {
  return tool({
    description:
      "Resolve the 360-degree tour link for a housing option that appeared in a previous search_housing result. Returns null when no tour is available.",
    inputSchema: propertyIdInput,
    execute: async ({ propertyId }) => {
      try {
        return { tour: await housing.getTour(propertyId) };
      } catch (error) {
        console.error("[tools] get_property_tour failed", error);
        return { tour: null };
      }
    },
  });
}
