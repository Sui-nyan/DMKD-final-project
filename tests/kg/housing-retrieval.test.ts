import assert from "node:assert/strict";
import test from "node:test";

import {
  HousingProviderError,
  type HousingProvider,
  type HousingCandidate,
} from "@/lib/housing/port";
import {
  KgHousingProvider,
  kgCandidatesResponseSchema,
  kgListingResponseSchema,
} from "@/lib/housing/kg-provider";

const listingIri = "https://example.org/dmkd/housing/listing/L-001";

const wireCandidate = {
  option: {
    id: listingIri,
    title: { en: "Xinyi home", "zh-TW": "信義的家" },
    price: {
      amount: 32_800_000,
      currency: "TWD",
      period: "total",
      includes: [],
    },
    location: "Da'an District, Taipei City",
    attributes: { bedrooms: 3, bathrooms: 2, squareFeet: 1500 },
  },
  intent: "buy",
  availability: "available",
  features: { parking: true, elevator: false },
  provenance: {
    sourceId: "mls-2026-01",
    verifiedAt: "2026-01-15T00:00:00Z",
    factStatus: "confirmed",
  },
};

const wireCandidates = { items: [wireCandidate], total: 12 };

const wireListing = {
  candidate: wireCandidate,
  tour: {
    url: "https://tour.istaging.com/demo",
    embedUrl: "https://tour.istaging.com/demo",
    provider: "istaging",
    tourId: "demo",
  },
};

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

test("KG listing wire schema accepts the documented payload and rejects bad facts", () => {
  const parsed = kgCandidatesResponseSchema.safeParse(wireCandidates);
  assert.equal(parsed.success, true);

  const listing = kgListingResponseSchema.safeParse(wireListing);
  assert.equal(listing.success, true);
  assert.equal(
    kgListingResponseSchema.safeParse({ candidate: null, tour: null }).success,
    true,
  );

  for (const bad of [
    { ...wireCandidate, availability: "maybe" },
    { ...wireCandidate, intent: "lease" },
    { ...wireCandidate, features: { pool: true } },
    {
      ...wireCandidate,
      option: {
        ...wireCandidate.option,
        price: { ...wireCandidate.option.price, includes: ["internet"] },
      },
    },
    {
      ...wireCandidate,
      option: {
        ...wireCandidate.option,
        price: { ...wireCandidate.option.price, amount: -1 },
      },
    },
    { ...wireCandidate, extra: "not-allowed" },
  ]) {
    assert.equal(
      kgCandidatesResponseSchema.safeParse({ items: [bad], total: 1 }).success,
      false,
    );
  }
});

test("KgHousingProvider sends scoped GET requests and maps candidates, details and tours", async () => {
  const calls: Array<{ url: URL; init: RequestInit | undefined }> = [];
  const fetchImpl: typeof fetch = async (input, init) => {
    const url = input instanceof URL ? input : new URL(String(input));
    calls.push({ url, init });
    if (url.pathname === "/api/housing/candidates") {
      return jsonResponse(wireCandidates);
    }
    if (url.pathname === "/api/housing/listing") {
      return jsonResponse(wireListing);
    }
    return jsonResponse({ code: "invalid_request" }, 400);
  };

  const provider: HousingProvider = new KgHousingProvider({
    baseUrl: "http://kg:8765",
    timeoutMs: 1000,
    houseId: "HOUSE-B",
    fetchImpl,
  });

  const result = await provider.findCandidates({ intent: "buy", limit: 5 });
  assert.equal(result.total, 12);
  assert.equal(result.items.length, 1);
  const item = result.items[0] as HousingCandidate;
  assert.equal(item.option.id, listingIri);
  assert.deepEqual(item.features, { parking: true, elevator: false });
  assert.deepEqual(item.provenance, wireCandidate.provenance);
  assert.deepEqual(item.option.price?.includes, []);

  assert.equal(calls[0].url.pathname, "/api/housing/candidates");
  assert.equal(calls[0].url.searchParams.get("house"), "HOUSE-B");
  assert.equal(calls[0].url.searchParams.get("limit"), "5");
  assert.equal(calls[0].url.searchParams.get("intent"), "buy");
  assert.equal(calls[0].init?.method, "GET");
  assert.equal(calls[0].init?.cache, "no-store");

  const details = await provider.getDetails(listingIri);
  assert.equal(details?.location, "Da'an District, Taipei City");

  const tour = await provider.getTour(listingIri);
  assert.equal(tour?.tourId, "demo");

  assert.equal(calls[1].url.pathname, "/api/housing/listing");
  assert.equal(calls[1].url.searchParams.get("house"), "HOUSE-B");
  assert.equal(calls[1].url.searchParams.get("id"), listingIri);
});

test("KgHousingProvider keeps unavailable, stale, empty and contract outcomes distinct", async () => {
  const providerWith = (
    fetchImpl: typeof fetch,
    timeoutMs = 1000,
  ): HousingProvider =>
    new KgHousingProvider({
      baseUrl: "http://kg:8765",
      timeoutMs,
      fetchImpl,
    });

  async function expectCode(
    provider: HousingProvider,
    code: HousingProviderError["code"],
  ) {
    await assert.rejects(
      () => provider.findCandidates({ limit: 10 }),
      (error: unknown) =>
        error instanceof HousingProviderError && error.code === code,
    );
  }

  await expectCode(
    providerWith(async () =>
      jsonResponse({ code: "listing_unavailable", error: "not loaded" }, 503),
    ),
    "unavailable",
  );
  await expectCode(
    providerWith(async () => jsonResponse({ code: "stale", error: "stale" }, 409)),
    "stale",
  );
  await expectCode(
    providerWith(async () => jsonResponse({ code: "invalid_request" }, 400)),
    "invalid_request",
  );
  await expectCode(
    providerWith(async () => jsonResponse({ items: [{ nope: true }], total: 1 })),
    "contract_mismatch",
  );
  await expectCode(
    providerWith(async () =>
      jsonResponse({
        items: Array.from({ length: 11 }, () => wireCandidate),
        total: 11,
      }),
    ),
    "contract_mismatch",
  );
  await expectCode(
    providerWith(async () => {
      throw new TypeError("connection refused");
    }),
    "unavailable",
  );

  const empty = await providerWith(async () =>
    jsonResponse({ items: [], total: 0 }),
  ).findCandidates({ limit: 10 });
  assert.deepEqual(empty, { items: [], total: 0 });

  const missing = await providerWith(async () =>
    jsonResponse({ candidate: null, tour: null }),
  ).getDetails(listingIri);
  assert.equal(missing, null);

  const timeoutProvider = providerWith(
    (_input, init) =>
      new Promise<Response>((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () =>
          reject(new DOMException("Aborted", "AbortError")),
        );
      }),
    10,
  );
  await expectCode(timeoutProvider, "unavailable");
});

test(
  "live KG listing endpoint returns a valid payload or a structured unavailable outcome",
  { skip: process.env.KG_CONTRACT !== "1", timeout: 30_000 },
  async () => {
    const baseUrl = process.env.KG_SERVICE_URL ?? "http://localhost:8765";
    const response = await fetch(
      new URL("/api/housing/candidates?house=HOUSE-A&limit=1", baseUrl),
    );
    const body: unknown = await response.json();
    if (response.status === 503) {
      assert.equal(
        (body as { code?: unknown }).code,
        "listing_unavailable",
      );
      return;
    }
    assert.equal(response.status, 200);
    const parsed = kgCandidatesResponseSchema.safeParse(body);
    assert.equal(parsed.success, true);
    if (parsed.success) {
      assert.ok(parsed.data.items.length <= 1);
    }
  },
);
