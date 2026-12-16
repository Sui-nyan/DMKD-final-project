import assert from "node:assert/strict";
import test from "node:test";

import type { HousingCandidate } from "@/lib/housing/port";
import { rankHousing } from "@/lib/housing/recommend";

function candidate(
  id: string,
  overrides: Partial<HousingCandidate> = {},
): HousingCandidate {
  return {
    option: {
      id,
      title: `Home ${id}`,
      price: { amount: 10_000_000, currency: "TWD", period: "total" },
      location: "Da'an District, Taipei City",
      attributes: {
        bedrooms: 3,
        bathrooms: 2,
        squareFeet: 1200,
        elevator: true,
        parking: true,
      },
    },
    intent: "buy",
    availability: "available",
    ...overrides,
  };
}

test("ranks exact matches by stated preferences and separates near matches", () => {
  const result = rankHousing(
    {
      intent: "buy",
      budget: { max: 15_000_000, period: "total" },
      locations: ["Da'an"],
      minBedrooms: 2,
      mustHave: ["elevator"],
      prefer: ["parking"],
    },
    [
      candidate("2", { features: { elevator: true, parking: true } }),
      candidate("1", { features: { elevator: true, parking: false } }),
      candidate("3", {
        option: {
          ...candidate("3").option,
          price: { amount: 20_000_000, currency: "TWD", period: "total" },
        },
        features: { elevator: true, parking: true },
      }),
      candidate("4", { features: { elevator: false, parking: true } }),
    ],
    10,
  );

  assert.equal(result.totalEligible, 2);
  assert.equal(result.totalNear, 2);
  assert.deepEqual(
    result.items.map((item) => item.option.id),
    ["2", "1", "3", "4"],
  );
  assert.deepEqual(
    result.items.map((item) => item.tier),
    ["match", "match", "near", "near"],
  );
  assert.equal(result.items[0]?.rank, 1);
  assert.ok(
    result.items[0]?.reasons.some(
      (reason) => reason.code === "feature" && reason.status === "matched",
    ),
  );
});

test("treats a budget period mismatch as unverified, not a match", () => {
  const result = rankHousing(
    {
      budget: { max: 30_000, period: "month" },
    },
    [candidate("1")],
    10,
  );

  assert.equal(result.totalEligible, 0);
  assert.equal(result.totalNear, 1);
  assert.equal(
    result.items[0]?.reasons.find((reason) => reason.code === "budget")
      ?.status,
    "unverified",
  );
});

test("missing required facts make a candidate a near match", () => {
  const result = rankHousing(
    {
      minBedrooms: 2,
      mustHave: ["parking"],
    },
    [
      candidate("1", {
        option: {
          ...candidate("1").option,
          attributes: { bathrooms: 1 },
        },
        features: {},
      }),
    ],
    10,
  );

  assert.equal(result.totalEligible, 0);
  assert.equal(result.totalNear, 1);
  assert.deepEqual(
    result.items[0]?.reasons.map((reason) => reason.status),
    ["unverified", "unverified"],
  );
});

test("shows near matches only when there are fewer than three exact matches", () => {
  const nearOnly = rankHousing(
    { budget: { max: 1, period: "total" } },
    [candidate("1"), candidate("2"), candidate("3"), candidate("4")],
    10,
  );
  assert.equal(nearOnly.totalEligible, 0);
  assert.equal(nearOnly.items.length, 3);
  assert.equal(nearOnly.limited, true);

  const enoughMatches = rankHousing(
    { budget: { max: 15_000_000, period: "total" } },
    [
      candidate("1"),
      candidate("2"),
      candidate("3"),
      candidate("4", {
        option: {
          ...candidate("4").option,
          price: { amount: 20_000_000, currency: "TWD", period: "total" },
        },
      }),
    ],
    10,
  );
  assert.equal(enoughMatches.totalEligible, 3);
  assert.equal(
    enoughMatches.items.every((item) => item.tier === "match"),
    true,
  );
});

test("reports the eligible total when the display list is truncated", () => {
  const result = rankHousing(
    {},
    ["1", "2", "3"].map((id) => candidate(id)),
    2,
  );

  assert.equal(result.totalEligible, 3);
  assert.equal(result.items.length, 2);
  assert.equal(result.limited, true);
});

test("excludes unavailable listings and keeps a stable id order for ties", () => {
  const result = rankHousing(
    {},
    [
      candidate("10"),
      candidate("2"),
      candidate("3", { availability: "unavailable" }),
    ],
    10,
  );

  assert.deepEqual(
    result.items.map((item) => item.option.id),
    ["2", "10"],
  );
  assert.equal(result.totalEligible, 2);
});
