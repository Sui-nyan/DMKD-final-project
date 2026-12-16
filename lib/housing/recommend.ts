import type {
  HousingCandidate,
  HousingFeature,
  HousingOption,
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
  };
  locations?: string[];
  minBedrooms?: number;
  minBathrooms?: number;
  minAreaSquareFeet?: number;
  mustHave?: HousingFeature[];
  prefer?: HousingFeature[];
};

export type RecommendationReasonCode =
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
};

export type RecommendationResult = {
  items: RecommendedHousing[];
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
      hard({ code: "budget", status: "unmet" });
    } else {
      hard({ code: "budget", status: "matched" });
    }
  }

  if (criteria.locations && criteria.locations.length > 0) {
    const location = candidate.option.location?.toLocaleLowerCase();
    if (!location) {
      hard({ code: "location", status: "unverified" });
    } else if (
      criteria.locations.some((wanted) =>
        location.includes(wanted.toLocaleLowerCase()),
      )
    ) {
      hard({ code: "location", status: "matched" });
    } else {
      hard({ code: "location", status: "unmet" });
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
    preferenceScore += value === true ? 1 : value === undefined ? -0.5 : 0;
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
  const mustHave = uniqueFeatures(criteria.mustHave);
  const preferred = uniqueFeatures(criteria.prefer).filter(
    (feature) => !mustHave.includes(feature),
  );

  const evaluated = candidates
    .filter((candidate) => candidate.availability !== "unavailable")
    .map((candidate) => evaluate(candidate, criteria, preferred));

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
    })),
    ...nearShown.map((item, index) => ({
      tier: "near" as const,
      rank: index + 1,
      option: item.candidate.option,
      reasons: sortReasons(item.reasons),
    })),
  ];

  return {
    items,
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
  const candidates = await housing.findCandidates({
    intent: criteria.intent,
    limit: CANDIDATE_LIMIT,
  });
  return rankHousing(criteria, candidates.items, limit);
}
