import { z } from "zod";

/**
 * Server-side environment. Never import this from a Client Component: the
 * Gemini key must stay on the server.
 */
const envSchema = z.object({
  NODE_ENV: z
    .enum(["development", "test", "production"])
    .default("development"),
  /** SQLite file shared by the app and the ingest scripts. */
  DATABASE_PATH: z.string().min(1).default("./data/dmkd.db"),
  /** Required at request time for the chat endpoint. */
  GOOGLE_GENERATIVE_AI_API_KEY: z.string().min(1).optional(),
  /** Gemini model used by the chat endpoint. */
  AGENT_MODEL: z.string().min(1).default("gemini-flash-lite-latest"),
  /** {id} is replaced with the stored iStaging tour id. */
  ISTAGING_EMBED_URL_TEMPLATE: z
    .string()
    .min(1)
    .default("https://tour.istaging.com/{id}"),
  /**
   * Housing data backend exposed to the agent. `stub` serves fixture data for
   * development; `neo4j` is reserved for the real knowledge graph. Tools are
   * disabled entirely when this is `none`.
   */
  HOUSING_PROVIDER: z.enum(["none", "stub", "neo4j"]).default("none"),
});

const parsed = envSchema.safeParse({
  NODE_ENV: process.env.NODE_ENV,
  DATABASE_PATH: process.env.DATABASE_PATH,
  GOOGLE_GENERATIVE_AI_API_KEY: process.env.GOOGLE_GENERATIVE_AI_API_KEY,
  AGENT_MODEL: process.env.AGENT_MODEL,
  ISTAGING_EMBED_URL_TEMPLATE: process.env.ISTAGING_EMBED_URL_TEMPLATE,
  HOUSING_PROVIDER: process.env.HOUSING_PROVIDER,
});

if (!parsed.success) {
  const details = parsed.error.issues
    .map((issue) => `  - ${issue.path.join(".") || "(root)"}: ${issue.message}`)
    .join("\n");
  throw new Error(`Invalid environment variables:\n${details}`);
}

export const env = parsed.data;
