import "server-only";

import type { AppLocale } from "@/i18n/routing";

import { enSystemPrompt } from "./en";
import { zhTWSystemPrompt } from "./zh-TW";

export const systemPrompts = {
  en: enSystemPrompt,
  "zh-TW": zhTWSystemPrompt,
} satisfies Record<AppLocale, string>;
