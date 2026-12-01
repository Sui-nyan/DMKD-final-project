import type { HousingOption, HousingQuery } from "@/lib/housing/port";

import type { SearchHousingInput, ToolHousingOption } from "./schemas";

/**
 * The only place where the model-facing schema meets the provider contract.
 * A richer query type can be built here later without changing the tool.
 */
export function toHousingQuery(input: SearchHousingInput): HousingQuery {
  return {
    intent: input.intent,
    budgetMin: input.budgetMin,
    budgetMax: input.budgetMax,
    locations: input.locations,
    limit: input.limit,
  };
}

/**
 * Keep the model/UI payload deliberately narrower than the provider entity so
 * the data backend can evolve without breaking the chat contract.
 */
export function toToolHousingOption(option: HousingOption): ToolHousingOption {
  return {
    id: option.id,
    title: option.title,
    price: option.price,
    location: option.location,
    summary: option.summary,
    tourUrl: option.tourUrl,
    attributes: option.attributes,
  };
}
