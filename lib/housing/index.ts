import "server-only";

import { env } from "@/lib/env";

import { KgHousingProvider } from "./kg-provider";
import type { HousingProvider, TourSceneProvider } from "./port";
import { StubHousingProvider } from "./stub-provider";
import { StubTourSceneProvider } from "./stub-tour-scenes";

/**
 * Provider selection lives here so tools never import a data backend directly.
 * `kg` reads the private Python service's read-only listing endpoint; `neo4j`
 * remains reserved and disabled until a driver-backed provider exists.
 */
export function getHousingProvider(): HousingProvider | null {
  switch (env.HOUSING_PROVIDER) {
    case "stub":
      return new StubHousingProvider();
    case "kg":
      if (!env.KG_SERVICE_URL) {
        console.warn(
          "[housing] HOUSING_PROVIDER=kg requires KG_SERVICE_URL; tools are disabled",
        );
        return null;
      }
      return new KgHousingProvider({
        baseUrl: env.KG_SERVICE_URL,
        timeoutMs: env.HOUSING_TIMEOUT_MS,
        houseId: env.HOUSING_KG_HOUSE,
      });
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

/** Tour scenes sit behind their own seam: not every housing backend has a tour. */
export function getTourSceneProvider(): TourSceneProvider | null {
  switch (env.HOUSING_PROVIDER) {
    case "stub":
      return new StubTourSceneProvider();
    case "kg":
    case "neo4j":
    case "none":
    default:
      return null;
  }
}
