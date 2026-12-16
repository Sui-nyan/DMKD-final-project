import { readFileSync } from "node:fs";
import path from "node:path";

import { env } from "@/lib/env";

import type {
  HousingOption,
  HousingProvider,
  HousingQuery,
  HousingSearchResult,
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

function matchesLocation(option: HousingOption, locations: string[]) {
  if (locations.length === 0) {
    return true;
  }

  const haystack = option.location?.toLowerCase() ?? "";
  return locations.some((location) =>
    haystack.includes(location.toLowerCase()),
  );
}

/**
 * Temporary provider used until the real knowledge graph exists. It exists so
 * the tool layer, prompt and UI can be built and tested end to end.
 */
export class StubHousingProvider implements HousingProvider {
  async search(query: HousingQuery): Promise<HousingSearchResult> {
    const locations = query.locations ?? [];

    const items = loadFixture()
      .options.filter((option) => {
        if (!matchesLocation(option, locations)) {
          return false;
        }

        const amount = option.price?.amount;
        if (amount === undefined) {
          return true;
        }

        if (query.budgetMin !== undefined && amount < query.budgetMin) {
          return false;
        }

        if (query.budgetMax !== undefined && amount > query.budgetMax) {
          return false;
        }

        return true;
      })
      .slice(0, query.limit);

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
