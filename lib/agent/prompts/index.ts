import type { AppLocale } from "@/i18n/routing";
import { kgToolPolicies } from "@/lib/agent/kg/prompt";

import { enSystemPrompt } from "./en";
import { toolPolicies } from "./tools";
import { zhTWSystemPrompt } from "./zh-TW";

export const systemPrompts = {
  en: enSystemPrompt,
  "zh-TW": zhTWSystemPrompt,
} satisfies Record<AppLocale, string>;

export function composeSystemPrompt(
  locale: AppLocale,
  { toolsEnabled, kgEnabled = false }: { toolsEnabled: boolean; kgEnabled?: boolean },
) {
  let prompt = systemPrompts[locale];
  if (toolsEnabled) {
    prompt = `${prompt}\n\n${toolPolicies[locale]}`;
  }
  if (kgEnabled) {
    prompt = `${prompt}\n\n${kgToolPolicies[locale]}`;
  }
  return prompt;
}
