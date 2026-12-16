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

/** Criteria the recommendation contract can evaluate. Keep it small and explicit. */
export const HOUSING_FEATURES = [
  "parking",
  "elevator",
  "balcony",
  "renovated",
  "furnished",
  "petFriendly",
  "nearMrt",
] as const;

export type HousingFeature = (typeof HOUSING_FEATURES)[number];

export type HousingCandidate = {
  option: HousingOption;
  intent?: "buy" | "rent";
  availability?: "available" | "unavailable" | "unknown";
  /** `undefined` means the provider does not know; `false` is a known miss. */
  features?: Partial<Record<HousingFeature, boolean>>;
};

export type HousingCandidateQuery = {
  intent?: "buy" | "rent";
  /** Hard cap for one retrieval call. Ranking happens in application code. */
  limit: number;
};

export type HousingCandidateResult = {
  items: HousingCandidate[];
  total: number;
};

export type TourRef = {
  url: string;
  embedUrl?: string;
  provider?: string;
  /** Provider id for the tour. Every tour-scene lookup takes this value. */
  tourId?: string;
};

export interface HousingProvider {
  /**
   * Return a bounded candidate set. The provider may filter by intent and
   * explicit availability, but not by the customer's soft criteria: the ranker
   * needs near matches too.
   */
  findCandidates(query: HousingCandidateQuery): Promise<HousingCandidateResult>;
  getDetails(id: string): Promise<HousingOption | null>;
  getTour(id: string): Promise<TourRef | null>;
}

export type TourMarker = {
  id: string;
  /** Translated at render time; the graph stores both languages. */
  name: LocalizedText;
  /** Language-neutral codes such as "Kitchen" or "Storage". */
  category?: string[];
  description?: LocalizedText;
};

export type TourPanorama = {
  id: string;
  name: LocalizedText;
  markers: TourMarker[];
};

export type TourScene = {
  tourId: string;
  panoramas: TourPanorama[];
};

/**
 * The tour viewer is an opaque iframe, so this stays read-only: a backend
 * cannot move the camera, it can only describe what is in the tour.
 */
export interface TourSceneProvider {
  getScene(tourId: string): Promise<TourScene | null>;
}
