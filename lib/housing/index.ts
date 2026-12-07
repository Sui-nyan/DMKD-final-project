import "server-only";

import { env } from "@/lib/env";

import type { HousingProvider } from "./port";
import { StubHousingProvider } from "./stub-provider";

/**
 * Provider selection lives here so tools never import a data backend directly.
 * Add a Neo4j implementation later without changing the tool layer.
 */
export function getHousingProvider(): HousingProvider | null {
  switch (env.HOUSING_PROVIDER) {
    case "stub":
      return new StubHousingProvider();
    case "neo4j":
      console.warn(
        "[housing] HOUSING_PROVIDER=neo4j is not implemented yet; tools are disabled",
      );
      return null;
    case "none":
    default:
      return null;
  }
}
