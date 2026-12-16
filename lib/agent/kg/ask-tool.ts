import { tool } from "ai";

import { buildUnavailablePresentation } from "@/lib/kg/normalize";
import type { KgLocale, KgPresentation } from "@/lib/kg/port";
import { askShowroomKgInput } from "@/lib/kg/schemas";

export const KG_MODEL_ACK = {
  shown: true,
  instruction:
    "KG result is displayed in the UI. Do not restate it or add facts.",
} as const;

export type AskShowroomKgDeps = {
  ask: () => Promise<KgPresentation>;
  locale: KgLocale;
};

/**
 * The model only decides whether to ask the KG. The question, translation,
 * scope, session pointer, object id and publication mode are all supplied by
 * the server, so the tool input is intentionally empty.
 */
export function createAskShowroomKgTool({ ask, locale }: AskShowroomKgDeps) {
  return tool({
    description:
      "Ask the showroom knowledge service about showroom objects, facts, dimensions, capacity, valuation, material, warranty, usage, maintenance, energy, visibility, navigation or identity clarifications in the active showroom context. Takes no arguments; the server supplies the question, scope and mode.",
    inputSchema: askShowroomKgInput,
    execute: async () => {
      try {
        return await ask();
      } catch {
        return buildUnavailablePresentation(locale);
      }
    },
    toModelOutput: () => ({
      type: "text" as const,
      value: JSON.stringify(KG_MODEL_ACK),
    }),
  });
}
