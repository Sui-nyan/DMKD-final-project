import { z } from "zod";

/**
 * Server-side environment. Never import this from a Client Component: the
 * Gemini key and KG service URL must stay on the server.
 */
const envSchema = z.object({
  NODE_ENV: z
    .enum(["development", "test", "production"])
    .default("development"),
  /** SQLite file shared by the app and the ingest scripts. */
  DATABASE_PATH: z.string().min(1).default("./data/dmkd.db"),
  /** Required at request time for the chat endpoint. */
  GOOGLE_GENERATIVE_AI_API_KEY: z.string().min(1).optional(),
  /** Gemini model used by the chat endpoint and server-side translation. */
  AGENT_MODEL: z.string().min(1).default("gemini-flash-lite-latest"),
  /** {id} is replaced with the stored iStaging tour id. */
  ISTAGING_EMBED_URL_TEMPLATE: z
    .string()
    .min(1)
    .default("https://livetour.istaging.com/{id}"),
  /**
   * Housing data backend exposed to the agent. `stub` serves fixture data for
   * development; `kg` calls the private Python listing endpoint; `neo4j` is
   * reserved. Tools are disabled entirely when this is `none`.
   */
  HOUSING_PROVIDER: z.enum(["none", "stub", "kg", "neo4j"]).default("none"),
  /** Which house graph the read-only listing endpoint queries when `kg`. */
  HOUSING_KG_HOUSE: z.enum(["HOUSE-A", "HOUSE-B"]).default("HOUSE-A"),
  /** Timeout for one listing retrieval call, in milliseconds. */
  HOUSING_TIMEOUT_MS: z.coerce
    .number()
    .int()
    .positive()
    .max(60_000)
    .default(10_000),
  /** Showroom KG backend. `service` calls the private Python KG sidecar. */
  KG_PROVIDER: z.enum(["none", "service"]).default("none"),
  /** Base URL of the Python KG service. Required for KG_PROVIDER=service or HOUSING_PROVIDER=kg. */
  KG_SERVICE_URL: z.string().url().optional(),
  /** Publication policy sent to Python. Never accepted from browser/model. */
  KG_MODE_DEFAULT: z.enum(["showroom", "formal"]).default("showroom"),
  /** Timeout for one call to POST /api/rag/chat. */
  KG_TIMEOUT_MS: z.coerce.number().int().positive().max(300_000).default(60_000),
});

const parsed = envSchema.safeParse({
  NODE_ENV: process.env.NODE_ENV,
  DATABASE_PATH: process.env.DATABASE_PATH,
  GOOGLE_GENERATIVE_AI_API_KEY: process.env.GOOGLE_GENERATIVE_AI_API_KEY,
  AGENT_MODEL: process.env.AGENT_MODEL,
  ISTAGING_EMBED_URL_TEMPLATE: process.env.ISTAGING_EMBED_URL_TEMPLATE,
  HOUSING_PROVIDER: process.env.HOUSING_PROVIDER,
  HOUSING_KG_HOUSE: process.env.HOUSING_KG_HOUSE,
  HOUSING_TIMEOUT_MS: process.env.HOUSING_TIMEOUT_MS,
  KG_PROVIDER: process.env.KG_PROVIDER,
  KG_SERVICE_URL: process.env.KG_SERVICE_URL,
  KG_MODE_DEFAULT: process.env.KG_MODE_DEFAULT,
  KG_TIMEOUT_MS: process.env.KG_TIMEOUT_MS,
});

if (!parsed.success) {
  const details = parsed.error.issues
    .map((issue) => `  - ${issue.path.join(".") || "(root)"}: ${issue.message}`)
    .join("\n");
  throw new Error(`Invalid environment variables:\n${details}`);
}

export const env = parsed.data;

// Require a valid KG URL whenever the service provider is enabled. Local
// development may fall back to localhost, but production must configure it.
if (
  (env.KG_PROVIDER === "service" || env.HOUSING_PROVIDER === "kg") &&
  !env.KG_SERVICE_URL
) {
  if (env.NODE_ENV === "production") {
    throw new Error(
      "Invalid environment variables:\n  - KG_SERVICE_URL: required when KG_PROVIDER=service or HOUSING_PROVIDER=kg in production",
    );
  }
  env.KG_SERVICE_URL = "http://localhost:8765";
}
