/**
 * The only contract the agent has with the housing data. Nothing here assumes
 * a graph shape, listing fields or a tour provider: a new backend only has to
 * implement `HousingProvider`.
 */

export type LocalizedText = string | Record<string, string>;

export type HousingPrice = {
  amount: number;
  currency: string;
  period?: "total" | "month";
};

export type HousingOption = {
  /** Opaque identifier. Never assume it is a slug, a graph key or a tour id. */
  id: string;
  title: LocalizedText;
  price?: HousingPrice;
  location?: string;
  summary?: string;
  /** Resolved by the provider so the tool layer does not know how tours work. */
  tourUrl?: string;
  /** Escape hatch for fields that are not known yet. */
  attributes?: Record<string, string | number | boolean>;
};

export type HousingQuery = {
  intent?: "buy" | "rent";
  budgetMin?: number;
  budgetMax?: number;
  locations?: string[];
  limit: number;
};

export type HousingSearchResult = {
  items: HousingOption[];
  total?: number;
};

export type TourRef = {
  url: string;
  embedUrl?: string;
  provider?: string;
};

export interface HousingProvider {
  search(query: HousingQuery): Promise<HousingSearchResult>;
  getDetails(id: string): Promise<HousingOption | null>;
  getTour(id: string): Promise<TourRef | null>;
}
