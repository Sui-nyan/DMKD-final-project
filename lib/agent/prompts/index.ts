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
  return toolsEnabled ? `${base}\n\n${toolPolicies[locale]}` : base;
}
