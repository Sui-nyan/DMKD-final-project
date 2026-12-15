import "server-only";

import type { AppLocale } from "@/i18n/routing";

import { enSystemPrompt } from "./en";
import { toolPolicies } from "./tools";
import { zhTWSystemPrompt } from "./zh-TW";

export const systemPrompts = {
  en: enSystemPrompt,
  "zh-TW": zhTWSystemPrompt,
} satisfies Record<AppLocale, string>;

export function composeSystemPrompt(
  locale: AppLocale,
  { toolsEnabled }: { toolsEnabled: boolean },
) {
  const base = systemPrompts[locale];
  return (toolsEnabled ? `${base}\n\n${toolPolicies[locale]}` : base) + "\nOpen-data tools: only use verified user-provided or provider-returned locations, dates and IDs. Never invent coordinates, village or neighbor numbers. Ask for missing information. Distinguish not_loaded, invalid_data and unavailable from no_match. Include source URL, dataset year and publication time when present. Do not describe unavailable evidence as a negative finding.";
}
