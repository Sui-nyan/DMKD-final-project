/**
 * The only contract the agent has with the housing data. Nothing here assumes
 * a graph shape, listing fields or a tour provider: a new backend only has to
 * implement `HousingProvider`.
 */

export type LocalizedText = string | Record<string, string>;

/**
 * What a quoted price or a customer budget covers. Keep this vocabulary small
 * and explicit: an omitted `includes` is unknown, not "nothing included".
 */
export const HOUSING_PRICE_INCLUSIONS = [
  "managementFee",
  "utilities",
  "parking",
] as const;

export type HousingPriceInclusion = (typeof HOUSING_PRICE_INCLUSIONS)[number];

export type HousingPrice = {
  amount: number;
  currency: string;
  period?: "total" | "month";
  /** Known items included in the amount; omitted when the provider does not know. */
  includes?: HousingPriceInclusion[];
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

export type HousingFactStatus = "confirmed" | "estimated" | "unknown";

/** Provenance for provider facts; missing fields mean the provider has no record. */
export type HousingProvenance = {
  sourceId?: string;
  /** ISO timestamp of the last verification, when recorded. */
  verifiedAt?: string;
  factStatus?: HousingFactStatus;
};

export type HousingCandidate = {
  option: HousingOption;
  intent?: "buy" | "rent";
  /** `undefined` and `"unknown"` are not verified; only `"available"` is eligible. */
  availability?: "available" | "unavailable" | "unknown";
  /** `undefined` means the provider does not know; `false` is a known miss. */
  features?: Partial<Record<HousingFeature, boolean>>;
  provenance?: HousingProvenance;
};

export type HousingProviderErrorCode =
  | "unavailable"
  | "stale"
  | "invalid_request"
  | "contract_mismatch";

export class HousingProviderError extends Error {
  readonly code: HousingProviderErrorCode;

  constructor(
    code: HousingProviderErrorCode,
    options?: { message?: string; cause?: unknown },
  ) {
    super(options?.message ?? code, { cause: options?.cause });
    this.name = "HousingProviderError";
    this.code = code;
  }
}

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
