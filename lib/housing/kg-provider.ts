import { z } from "zod";

import { HOUSING_FEATURES, HOUSING_PRICE_INCLUSIONS } from "./port";
import {
  HousingProviderError,
  type HousingCandidate,
  type HousingCandidateQuery,
  type HousingCandidateResult,
  type HousingOption,
  type HousingProvider,
  type TourRef,
} from "./port";

/** Wire contract served by the Python KG service; see docs/kg-listing-contract.md. */
export const kgLocalizedTextSchema = z.union([
  z.string().min(1).max(500),
  z.record(z.string(), z.string().min(1).max(500)),
]);

const kgPriceSchema = z
  .object({
    amount: z.number().finite().nonnegative(),
    currency: z.string().min(1).max(8),
    period: z.enum(["total", "month"]).optional(),
    includes: z.array(z.enum(HOUSING_PRICE_INCLUSIONS)).optional(),
  })
  .strict();

const kgAttributesSchema = z.record(
  z.string(),
  z.union([z.string(), z.number().finite(), z.boolean()]),
);

export const kgHousingOptionSchema = z
  .object({
    id: z.string().min(1).max(128),
    title: kgLocalizedTextSchema,
    price: kgPriceSchema.optional(),
    location: z.string().max(500).optional(),
    summary: z.string().max(4000).optional(),
    tourUrl: z.string().max(2000).optional(),
    attributes: kgAttributesSchema.optional(),
  })
  .strict();

const kgFeaturesSchema = z
  .object(
    Object.fromEntries(
      HOUSING_FEATURES.map((feature) => [feature, z.boolean().optional()]),
    ) as Record<(typeof HOUSING_FEATURES)[number], z.ZodOptional<z.ZodBoolean>>,
  )
  .strict();

export const kgHousingCandidateSchema = z
  .object({
    option: kgHousingOptionSchema,
    intent: z.enum(["buy", "rent"]).optional(),
    availability: z.enum(["available", "unavailable", "unknown"]).optional(),
    features: kgFeaturesSchema.optional(),
    provenance: z
      .object({
        sourceId: z.string().max(256).optional(),
        verifiedAt: z.string().max(64).optional(),
        factStatus: z.enum(["confirmed", "estimated", "unknown"]).optional(),
      })
      .strict()
      .optional(),
  })
  .strict();

export const kgCandidatesResponseSchema = z
  .object({
    items: z.array(kgHousingCandidateSchema),
    total: z.number().int().nonnegative(),
  })
  .strict();

export const kgTourRefSchema = z
  .object({
    url: z.string().min(1).max(2000),
    embedUrl: z.string().min(1).max(2000).optional(),
    provider: z.string().min(1).max(100).optional(),
    tourId: z.string().min(1).max(128).optional(),
  })
  .strict();

export const kgListingResponseSchema = z
  .object({
    candidate: kgHousingCandidateSchema.nullable(),
    tour: kgTourRefSchema.nullable(),
  })
  .strict();

export type KgHousingProviderOptions = {
  baseUrl: string;
  timeoutMs: number;
  /** The Python service scopes every graph query to one house. */
  houseId?: "HOUSE-A" | "HOUSE-B";
  fetchImpl?: typeof fetch;
};

function errorCode(body: unknown): string | undefined {
  if (!body || typeof body !== "object" || !("code" in body)) {
    return undefined;
  }
  const code = (body as { code?: unknown }).code;
  return typeof code === "string" ? code : undefined;
}

function mapHttpError(status: number, body: unknown): HousingProviderError {
  const code = errorCode(body);
  if (status === 409 || code === "stale") {
    return new HousingProviderError("stale", { message: "listing_stale" });
  }
  if (code === "listing_unavailable" || status === 503 || status >= 500) {
    return new HousingProviderError("unavailable", {
      message: "listing_unavailable",
    });
  }
  if (status === 400 || code === "invalid_request") {
    return new HousingProviderError("invalid_request", {
      message: "listing_invalid_request",
    });
  }
  return new HousingProviderError("contract_mismatch", {
    message: `listing_http_${status}`,
  });
}

function cloneCandidate(candidate: z.infer<typeof kgHousingCandidateSchema>) {
  // Zod strips the optional holes into a clean provider object.
  return {
    option: candidate.option as HousingOption,
    ...(candidate.intent ? { intent: candidate.intent } : {}),
    ...(candidate.availability ? { availability: candidate.availability } : {}),
    ...(candidate.features ? { features: candidate.features } : {}),
    ...(candidate.provenance ? { provenance: candidate.provenance } : {}),
  } satisfies HousingCandidate;
}

/**
 * Read-only adapter for the private Python KG listing endpoint. It only maps
 * wire facts into the provider contract; eligibility and ranking stay in
 * `recommend.ts`.
 */
export class KgHousingProvider implements HousingProvider {
  private readonly baseUrl: string;
  private readonly timeoutMs: number;
  private readonly houseId: "HOUSE-A" | "HOUSE-B";
  private readonly fetchImpl: typeof fetch;

  constructor(options: KgHousingProviderOptions) {
    this.baseUrl = options.baseUrl;
    this.timeoutMs = options.timeoutMs;
    this.houseId = options.houseId ?? "HOUSE-A";
    this.fetchImpl = options.fetchImpl ?? fetch;
  }

  private async getJson(
    path: string,
    params: Record<string, string | undefined>,
  ): Promise<{ status: number; body: unknown }> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);
    try {
      let url: URL;
      try {
        url = new URL(path, this.baseUrl);
        url.searchParams.set("house", this.houseId);
        for (const [key, value] of Object.entries(params)) {
          if (value !== undefined) {
            url.searchParams.set(key, value);
          }
        }
      } catch (error) {
        throw new HousingProviderError("invalid_request", {
          message: "listing_invalid_base_url",
          cause: error,
        });
      }

      let response: Response;
      try {
        response = await this.fetchImpl(url, {
          method: "GET",
          cache: "no-store",
          signal: controller.signal,
        });
      } catch (error) {
        throw new HousingProviderError("unavailable", {
          message: "listing_network_error",
          cause: error,
        });
      }

      let body: unknown;
      try {
        body = await response.json();
      } catch (error) {
        if (!response.ok) {
          throw mapHttpError(response.status, undefined);
        }
        throw new HousingProviderError("contract_mismatch", {
          message: "listing_invalid_json",
          cause: error,
        });
      }

      if (!response.ok) {
        throw mapHttpError(response.status, body);
      }

      return { status: response.status, body };
    } finally {
      clearTimeout(timer);
    }
  }

  async findCandidates(
    query: HousingCandidateQuery,
  ): Promise<HousingCandidateResult> {
    if (
      !Number.isInteger(query.limit) ||
      query.limit < 1 ||
      query.limit > 200
    ) {
      throw new HousingProviderError("invalid_request", {
        message: "listing_invalid_limit",
      });
    }
    if (
      query.intent !== undefined &&
      query.intent !== "buy" &&
      query.intent !== "rent"
    ) {
      throw new HousingProviderError("invalid_request", {
        message: "listing_invalid_intent",
      });
    }

    const { body } = await this.getJson("/api/housing/candidates", {
      limit: String(query.limit),
      intent: query.intent,
    });
    const parsed = kgCandidatesResponseSchema.safeParse(body);
    if (!parsed.success || parsed.data.items.length > query.limit) {
      throw new HousingProviderError("contract_mismatch", {
        message: "listing_candidates_schema",
        cause: parsed.success ? undefined : parsed.error,
      });
    }

    return {
      items: parsed.data.items.map(cloneCandidate),
      total: parsed.data.total,
    };
  }

  private async lookup(id: string): Promise<z.infer<typeof kgListingResponseSchema>> {
    if (!id || id.length > 128) {
      throw new HousingProviderError("invalid_request", {
        message: "listing_invalid_id",
      });
    }
    const { body } = await this.getJson("/api/housing/listing", { id });
    const parsed = kgListingResponseSchema.safeParse(body);
    if (!parsed.success) {
      throw new HousingProviderError("contract_mismatch", {
        message: "listing_lookup_schema",
        cause: parsed.error,
      });
    }
    return parsed.data;
  }

  async getDetails(id: string): Promise<HousingOption | null> {
    const listing = await this.lookup(id);
    return listing.candidate ? (listing.candidate.option as HousingOption) : null;
  }

  async getTour(id: string): Promise<TourRef | null> {
    const listing = await this.lookup(id);
    return listing.tour;
  }
}
