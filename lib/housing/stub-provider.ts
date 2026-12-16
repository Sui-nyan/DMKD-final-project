import { readFileSync } from "node:fs";
import path from "node:path";

import { env } from "@/lib/env";

import { HOUSING_FEATURES } from "./port";
import type {
  HousingCandidate,
  HousingCandidateQuery,
  HousingCandidateResult,
  HousingFeature,
  HousingOption,
  HousingProvider,
  TourRef,
} from "./port";

/** Shape of data/housing.json, the fixture stand-in for the listing feed. */
type HousingFixtureRow = {
  id: number;
  address: string;
  city: string;
  state: string;
  zip: string;
  price: number;
  bedrooms: number;
  bathrooms: number;
  square_feet: number;
  tour_id: string;
};

const FIXTURE_PATH = path.join(process.cwd(), "data", "housing.json");

function embedUrl(tourId: string) {
  return env.ISTAGING_EMBED_URL_TEMPLATE.replace("{id}", tourId);
}

/**
 * Read on every call rather than caching: the fixture is a few hundred bytes
 * and editing it during a session should take effect immediately.
 */
function loadFixture() {
  const parsed = JSON.parse(readFileSync(FIXTURE_PATH, "utf8")) as {
    housing?: HousingFixtureRow[];
  };
  const rows = Array.isArray(parsed.housing) ? parsed.housing : [];

  return {
    options: rows.map<HousingOption>((row) => ({
      id: String(row.id),
      title: row.address,
      price: { amount: row.price, currency: "TWD", period: "total" },
      location: `${row.city}, ${row.state} ${row.zip}`,
      tourUrl: embedUrl(row.tour_id),
      attributes: {
        bedrooms: row.bedrooms,
        bathrooms: row.bathrooms,
        squareFeet: row.square_feet,
      },
    })),
    tourIds: new Map(rows.map((row) => [String(row.id), row.tour_id])),
  };
}

/**
 * Force every supported feature through one place so a fixture attribute can
 * never leak into the ranking contract as an arbitrary string.
 */
function knownFeatures(option: HousingOption) {
  const features: Partial<Record<HousingFeature, boolean>> = {};
  for (const feature of HOUSING_FEATURES) {
    const value = option.attributes?.[feature];
    if (typeof value === "boolean") {
      features[feature] = value;
    }
  }
  return features;
}

/**
 * Temporary provider used until the real knowledge graph exists. It exists so
 * the tool layer, prompt and UI can be built and tested end to end.
 */
export class StubHousingProvider implements HousingProvider {
  async findCandidates({
    intent,
    limit,
  }: HousingCandidateQuery): Promise<HousingCandidateResult> {
    const all = loadFixture().options.map<HousingCandidate>((option) => ({
      option,
      intent: option.price?.period === "month" ? "rent" : "buy",
      availability: "available",
      features: knownFeatures(option),
    }));

    const items = all
      .filter(
        (candidate) =>
          (!intent || !candidate.intent || candidate.intent === intent) &&
          candidate.availability !== "unavailable",
      )
      .slice(0, limit);

    return { items, total: items.length };
  }

  async getDetails(id: string): Promise<HousingOption | null> {
    return loadFixture().options.find((option) => option.id === id) ?? null;
  }

  async getTour(id: string): Promise<TourRef | null> {
    const tourId = loadFixture().tourIds.get(id);
    if (!tourId) {
      return null;
    }

    const url = embedUrl(tourId);
    return { url, embedUrl: url, provider: "istaging", tourId };
  }
}
