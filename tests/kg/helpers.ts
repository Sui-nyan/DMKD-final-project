import fs from "node:fs";
import path from "node:path";

import type { KgPresentation, Translator } from "@/lib/kg/port";
import { rawKgResponseSchema, type RawKgResponse } from "@/lib/kg/schemas";

const fixturesDir = path.join(process.cwd(), "lib", "kg", "fixtures");

export function fixtureFiles(): string[] {
  return fs
    .readdirSync(fixturesDir)
    .filter((name) => name.endsWith(".json"))
    .sort();
}

export function readFixtureRaw(name: string): unknown {
  const filename = name.endsWith(".json") ? name : `${name}.json`;
  return JSON.parse(
    fs.readFileSync(path.join(fixturesDir, filename), "utf8"),
  ) as unknown;
}

export function readFixture(name: string): RawKgResponse {
  return rawKgResponseSchema.parse(readFixtureRaw(name));
}

export function makePresentation(
  overrides: Partial<KgPresentation> = {},
): KgPresentation {
  return {
    schemaVersion: 1,
    outcome: "answer",
    status: "answered",
    displayMessage: "依本展示屋目前設定：\n外部尺寸：60×60×180 cm。[1]",
    citations: [],
    withheldFields: [],
    routes: [],
    candidates: [],
    retryable: false,
    ...overrides,
  };
}

export function fakeTranslator(
  handler: (input: {
    text: string;
    direction: "en-to-zh-TW" | "zh-TW-to-en";
  }) => string | Promise<string>,
  calls?: Array<{ text: string; direction: string }>,
): Translator {
  return async ({ text, direction }) => {
    calls?.push({ text, direction });
    return handler({ text, direction });
  };
}
