import type {
  HousingCandidate,
  HousingFeature,
  HousingOption,
  HousingPriceInclusion,
  HousingProvenance,
  HousingProvider,
} from "./port";

/**
 * The ranker is intentionally backend-agnostic: a provider supplies facts and
 * this file decides eligibility, order and the reasons shown to the customer.
 */
export type RecommendationCriteria = {
  intent?: "buy" | "rent";
  budget?: {
    min?: number;
    max?: number;
    period: "month" | "total";
    /** Items the customer's budget must cover; omitted means not stated. */
    includes?: HousingPriceInclusion[];
  };
  locations?: string[];
  minBedrooms?: number;
  minBathrooms?: number;
  minAreaSquareFeet?: number;
  mustHave?: HousingFeature[];
  prefer?: HousingFeature[];
};

export type RecommendationReasonCode =
  | "availability"
  | "intent"
  | "budget"
  | "location"
  | "bedrooms"
  | "bathrooms"
  | "area"
  | "feature";

export type RecommendationReasonStatus = "matched" | "unmet" | "unverified";

export type RecommendationReason = {
  code: RecommendationReasonCode;
  status: RecommendationReasonStatus;
  feature?: HousingFeature;
  value?: string | number;
};

export type RecommendedHousing = {
  tier: "match" | "near";
  rank: number;
  option: HousingOption;
  reasons: RecommendationReason[];
  provenance?: HousingProvenance;
};

export type RecommendationResult = {
  items: RecommendedHousing[];
  /** Echoes the normalized criteria this shortlist evaluated. */
  criteria: RecommendationCriteria;
  /** Matches before display truncation, so the agent knows when to narrow. */
  totalEligible: number;
  totalNear: number;
  limited: boolean;
};

/** A broad result is when the agent may ask up to five follow-up questions. */
const FEW_STRICT_MATCHES = 3;
const MAX_NEAR_MATCHES = 3;
/** Bound one retrieval call; a real backend should push this limit into the query. */
const CANDIDATE_LIMIT = 200;
/** A known preference match is worth more than a known miss or an unknown. */
const PREFERENCE_MATCH_SCORE = 1;
/** Unknown receives no positive credit and loses ties to a complete listing. */
const PREFERENCE_UNKNOWN_SCORE = -0.5;

type Evaluated = {
  candidate: HousingCandidate;
  reasons: RecommendationReason[];
  unmet: number;
  unverified: number;
  preferenceScore: number;
};

function compareIds(left: HousingCandidate, right: HousingCandidate) {
  return left.option.id.localeCompare(right.option.id, undefined, {
    numeric: true,
  });
}

function uniqueFeatures(features: HousingFeature[] | undefined) {
  return [...new Set(features ?? [])];
}

function uniqueInclusions(inclusions: HousingPriceInclusion[] | undefined) {
  return [...new Set(inclusions ?? [])];
}

function numericAttribute(option: HousingOption, keys: string[]) {
  for (const key of keys) {
    const value = option.attributes?.[key];
    if (typeof value === "number" && Number.isFinite(value)) {
      return value;
    }
  }
  return undefined;
}

function knownFeature(
  candidate: HousingCandidate,
  feature: HousingFeature,
): boolean | undefined {
  const explicit = candidate.features?.[feature];
  if (typeof explicit === "boolean") {
    return explicit;
  }

  const fallback = candidate.option.attributes?.[feature];
  return typeof fallback === "boolean" ? fallback : undefined;
}

/**
 * Normalize once so the result's criteria snapshot matches what was actually
 * evaluated (trimmed locations, deduplicated features, prefer minus must-have).
 */
export function normalizeCriteria(
  criteria: RecommendationCriteria,
): RecommendationCriteria {
  const mustHave = uniqueFeatures(criteria.mustHave);
  const prefer = uniqueFeatures(criteria.prefer).filter(
    (feature) => !mustHave.includes(feature),
  );
  const locations = (criteria.locations ?? [])
    .map((location) => location.trim())
    .filter(Boolean);
  const budget = criteria.budget;
  const includes = uniqueInclusions(budget?.includes);
  const normalizedBudget =
    budget && (budget.min !== undefined || budget.max !== undefined)
      ? {
          ...(budget.min !== undefined ? { min: budget.min } : {}),
          ...(budget.max !== undefined ? { max: budget.max } : {}),
          period: budget.period,
          ...(includes.length > 0 ? { includes } : {}),
        }
      : undefined;

  return {
    ...(criteria.intent ? { intent: criteria.intent } : {}),
    ...(normalizedBudget ? { budget: normalizedBudget } : {}),
    ...(locations.length > 0 ? { locations } : {}),
    ...(criteria.minBedrooms !== undefined
      ? { minBedrooms: criteria.minBedrooms }
      : {}),
    ...(criteria.minBathrooms !== undefined
      ? { minBathrooms: criteria.minBathrooms }
      : {}),
    ...(criteria.minAreaSquareFeet !== undefined
      ? { minAreaSquareFeet: criteria.minAreaSquareFeet }
      : {}),
    ...(mustHave.length > 0 ? { mustHave } : {}),
    ...(prefer.length > 0 ? { prefer } : {}),
  };
}

function evaluate(
  candidate: HousingCandidate,
  criteria: RecommendationCriteria,
  preferred: HousingFeature[],
): Evaluated {
  const reasons: RecommendationReason[] = [];
  let unmet = 0;
  let unverified = 0;
  let preferenceScore = 0;

  const hard = (reason: RecommendationReason) => {
    reasons.push(reason);
    if (reason.status === "unmet") {
      unmet += 1;
    } else if (reason.status === "unverified") {
      unverified += 1;
    }
  };

  // Unknown availability is not a "no", but it also cannot be presented as verified.
  if (candidate.availability !== "available") {
    hard({
      code: "availability",
      status:
        candidate.availability === "unavailable" ? "unmet" : "unverified",
    });
  }

  if (criteria.intent) {
    if (!candidate.intent) {
      hard({ code: "intent", status: "unverified" });
    } else if (candidate.intent !== criteria.intent) {
      hard({ code: "intent", status: "unmet" });
    } else {
      hard({ code: "intent", status: "matched" });
    }
  }

  const budget = criteria.budget;
  if (budget && (budget.min !== undefined || budget.max !== undefined)) {
    const price = candidate.option.price;
    if (!price || price.period !== budget.period) {
      hard({ code: "budget", status: "unverified" });
    } else if (
      (budget.min !== undefined && price.amount < budget.min) ||
      (budget.max !== undefined && price.amount > budget.max)
    ) {
      hard({ code: "budget", status: "unmet", value: price.amount });
    } else {
      const wantedIncludes = uniqueInclusions(budget.includes);
      const verifiedIncludes =
        wantedIncludes.length === 0 ||
        (price.includes !== undefined &&
          wantedIncludes.every((item) => price.includes?.includes(item)));
      hard({
        code: "budget",
        status: verifiedIncludes ? "matched" : "unverified",
        value: price.amount,
      });
    }
  }

  if (criteria.locations && criteria.locations.length > 0) {
    const location = candidate.option.location;
    if (!location) {
      hard({ code: "location", status: "unverified" });
    } else if (
      criteria.locations.some((wanted) =>
        location.toLocaleLowerCase().includes(wanted.toLocaleLowerCase()),
      )
    ) {
      hard({ code: "location", status: "matched", value: location });
    } else {
      hard({ code: "location", status: "unmet", value: location });
    }
  }

  if (criteria.minBedrooms !== undefined) {
    const value = numericAttribute(candidate.option, ["bedrooms", "rooms"]);
    hard({
      code: "bedrooms",
      status:
        value === undefined
          ? "unverified"
          : value >= criteria.minBedrooms
            ? "matched"
            : "unmet",
      ...(value === undefined ? {} : { value }),
    });
  }

  if (criteria.minBathrooms !== undefined) {
    const value = numericAttribute(candidate.option, ["bathrooms"]);
    hard({
      code: "bathrooms",
      status:
        value === undefined
          ? "unverified"
          : value >= criteria.minBathrooms
            ? "matched"
            : "unmet",
      ...(value === undefined ? {} : { value }),
    });
  }

  if (criteria.minAreaSquareFeet !== undefined) {
    const value = numericAttribute(candidate.option, [
      "squareFeet",
      "areaSquareFeet",
      "sizeSquareFeet",
    ]);
    hard({
      code: "area",
      status:
        value === undefined
          ? "unverified"
          : value >= criteria.minAreaSquareFeet
            ? "matched"
            : "unmet",
      ...(value === undefined ? {} : { value }),
    });
  }

  for (const feature of uniqueFeatures(criteria.mustHave)) {
    const value = knownFeature(candidate, feature);
    hard({
      code: "feature",
      status:
        value === true ? "matched" : value === false ? "unmet" : "unverified",
      feature,
    });
  }

  for (const feature of preferred) {
    const value = knownFeature(candidate, feature);
    preferenceScore +=
      value === true
        ? PREFERENCE_MATCH_SCORE
        : value === undefined
          ? PREFERENCE_UNKNOWN_SCORE
          : 0;
    reasons.push({
      code: "feature",
      status:
        value === true ? "matched" : value === false ? "unmet" : "unverified",
      feature,
    });
  }

  return { candidate, reasons, unmet, unverified, preferenceScore };
}

function compareMatches(left: Evaluated, right: Evaluated) {
  return (
    right.preferenceScore - left.preferenceScore ||
    left.unverified - right.unverified ||
    compareIds(left.candidate, right.candidate)
  );
}

function compareNearMatches(left: Evaluated, right: Evaluated) {
  return (
    left.unmet - right.unmet ||
    left.unverified - right.unverified ||
    right.preferenceScore - left.preferenceScore ||
    compareIds(left.candidate, right.candidate)
  );
}

function sortReasons(reasons: RecommendationReason[]) {
  const weight: Record<RecommendationReasonStatus, number> = {
    matched: 0,
    unmet: 1,
    unverified: 2,
  };
  return [...reasons].sort((left, right) => weight[left.status] - weight[right.status]);
}

export function rankHousing(
  criteria: RecommendationCriteria,
  candidates: HousingCandidate[],
  limit: number,
): RecommendationResult {
  const normalized = normalizeCriteria(criteria);
  const mustHave = uniqueFeatures(normalized.mustHave);
  const preferred = uniqueFeatures(normalized.prefer).filter(
    (feature) => !mustHave.includes(feature),
  );

  const evaluated = candidates
    .filter((candidate) => candidate.availability !== "unavailable")
    .map((candidate) => evaluate(candidate, normalized, preferred));

  const strict = evaluated
    .filter((item) => item.unmet === 0 && item.unverified === 0)
    .sort(compareMatches);
  const near = evaluated
    .filter((item) => item.unmet > 0 || item.unverified > 0)
    .sort(compareNearMatches);

  const strictShown = strict.slice(0, limit);
  const nearShown =
    strict.length < FEW_STRICT_MATCHES
      ? near.slice(0, Math.min(MAX_NEAR_MATCHES, limit - strictShown.length))
      : [];

  const items: RecommendedHousing[] = [
    ...strictShown.map((item, index) => ({
      tier: "match" as const,
      rank: index + 1,
      option: item.candidate.option,
      reasons: sortReasons(item.reasons),
      ...(item.candidate.provenance
        ? { provenance: item.candidate.provenance }
        : {}),
    })),
    ...nearShown.map((item, index) => ({
      tier: "near" as const,
      rank: index + 1,
      option: item.candidate.option,
      reasons: sortReasons(item.reasons),
      ...(item.candidate.provenance
        ? { provenance: item.candidate.provenance }
        : {}),
    })),
  ];

  return {
    items,
    criteria: normalized,
    totalEligible: strict.length,
    totalNear: near.length,
    limited: strict.length > strictShown.length || near.length > nearShown.length,
  };
}

export async function recommendHousing(
  housing: HousingProvider,
  criteria: RecommendationCriteria,
  limit: number,
): Promise<RecommendationResult> {
  const normalized = normalizeCriteria(criteria);
  const candidates = await housing.findCandidates({
    intent: normalized.intent,
    limit: CANDIDATE_LIMIT,
  });
  return rankHousing(normalized, candidates.items, limit);
}
