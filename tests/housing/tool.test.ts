import assert from "node:assert/strict";
import test from "node:test";

import {
  recommendHousingInput,
  recommendHousingOutputSchema,
} from "@/lib/agent/tools/schemas";
import { createChatTools } from "@/lib/agent/tools";
import {
  HousingProviderError,
  type HousingProvider,
} from "@/lib/housing/port";
import { StubHousingProvider } from "@/lib/housing/stub-provider";

const callOptions = {
  toolCallId: "tc1",
  messages: [],
  context: {},
};

test("registers recommendation instead of search and returns a valid payload", async () => {
  const tools = createChatTools({ housing: new StubHousingProvider() });

  assert.ok(tools.recommend_housing);
  assert.equal(tools.search_housing, undefined);

  const output = await tools.recommend_housing.execute!(
    {
      intent: "buy",
      budget: { max: 35_000_000, period: "total" },
      minBedrooms: 2,
      limit: 10,
    },
    callOptions,
  );

  const parsed = recommendHousingOutputSchema.safeParse(output);
  assert.equal(parsed.success, true);
  if (!parsed.success) {
    return;
  }

  assert.equal(parsed.data.available, true);
  assert.equal(parsed.data.totalEligible, 2);
  assert.equal(parsed.data.items.length, 2);
  assert.equal(parsed.data.criteria?.intent, "buy");
  assert.deepEqual(
    parsed.data.items.map((item) => item.rank),
    [1, 2],
  );
});

test("rejects unsupported criteria and invalid budget shapes instead of ignoring them", () => {
  assert.equal(
    recommendHousingInput.safeParse({ minBedrooms: 2, buildingAge: 5 }).success,
    false,
  );
  assert.equal(
    recommendHousingInput.safeParse({ mustHave: ["pool"] }).success,
    false,
  );
  assert.equal(
    recommendHousingInput.safeParse({
      budget: { max: 30_000, period: "month", includes: ["internet"] },
    }).success,
    false,
  );
  assert.equal(
    recommendHousingInput.safeParse({
      budget: { min: 40_000, max: 30_000, period: "month" },
    }).success,
    false,
  );
  assert.equal(
    recommendHousingInput.safeParse({
      budget: {
        max: 30_000,
        period: "month",
        includes: ["managementFee", "parking"],
      },
      mustHave: ["elevator"],
      prefer: ["nearMrt"],
      limit: 5,
    }).success,
    true,
  );
});

test("echoes criteria and provenance on unavailable and successful payloads", async () => {
  const provider: HousingProvider = {
    async findCandidates() {
      return {
        items: [
          {
            option: {
              id: "L-1",
              title: "Home",
              price: {
                amount: 25_000,
                currency: "TWD",
                period: "month",
                includes: ["managementFee"],
              },
            },
            intent: "rent",
            availability: "available",
            provenance: {
              sourceId: "mls-1",
              verifiedAt: "2026-01-15T00:00:00Z",
              factStatus: "confirmed",
            },
          },
        ],
        total: 1,
      };
    },
    async getDetails() {
      return null;
    },
    async getTour() {
      return null;
    },
  };
  const tools = createChatTools({ housing: provider });
  const output = await tools.recommend_housing.execute!(
    {
      intent: "rent",
      budget: {
        max: 30_000,
        period: "month",
        includes: ["managementFee"],
      },
      limit: 10,
    },
    callOptions,
  );
  const parsed = recommendHousingOutputSchema.parse(output);
  assert.equal(parsed.available, true);
  assert.deepEqual(parsed.criteria?.budget, {
    max: 30_000,
    period: "month",
    includes: ["managementFee"],
  });
  assert.deepEqual(parsed.items[0]?.provenance, {
    sourceId: "mls-1",
    verifiedAt: "2026-01-15T00:00:00Z",
    factStatus: "confirmed",
  });
});

test("omits recommendation tools when no housing provider is available", () => {
  const tools = createChatTools({});

  assert.equal(tools.recommend_housing, undefined);
  assert.equal(tools.search_housing, undefined);
  assert.equal(tools.get_property_details, undefined);
});

test("distinguishes a failed lookup from an empty result", async () => {
  const emptyProvider: HousingProvider = {
    async findCandidates() {
      return { items: [], total: 0 };
    },
    async getDetails() {
      return null;
    },
    async getTour() {
      return null;
    },
  };
  const emptyTools = createChatTools({ housing: emptyProvider });
  const empty = await emptyTools.recommend_housing.execute!(
    { minBedrooms: 5, limit: 10 },
    callOptions,
  );
  const emptyParsed = recommendHousingOutputSchema.parse(empty);
  assert.equal(emptyParsed.available, true);
  assert.equal(emptyParsed.error, undefined);
  assert.deepEqual(emptyParsed.items, []);
  assert.equal(emptyParsed.totalEligible, 0);
  assert.deepEqual(emptyParsed.criteria, { minBedrooms: 5 });

  const failingTools = createChatTools({
    housing: {
      ...emptyProvider,
      async findCandidates() {
        throw new HousingProviderError("unavailable");
      },
    },
  });
  const failed = await failingTools.recommend_housing.execute!(
    { minBedrooms: 5, limit: 10 },
    callOptions,
  );
  const failedParsed = recommendHousingOutputSchema.parse(failed);
  assert.equal(failedParsed.available, false);
  assert.equal(failedParsed.error, "unavailable");
  assert.deepEqual(failedParsed.items, []);

  const staleTools = createChatTools({
    housing: {
      ...emptyProvider,
      async findCandidates() {
        throw new HousingProviderError("stale");
      },
    },
  });
  const stale = await staleTools.recommend_housing.execute!(
    { minBedrooms: 5, limit: 10 },
    callOptions,
  );
  assert.equal(recommendHousingOutputSchema.parse(stale).error, "stale");
});
