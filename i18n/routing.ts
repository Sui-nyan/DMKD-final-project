import { hasLocale } from "next-intl";
import { defineRouting } from "next-intl/routing";

export const locales = ["en", "zh-TW"] as const;

export type AppLocale = (typeof locales)[number];

export const routing = defineRouting({
  locales,
  defaultLocale: "en",
  // English stays at "/", Traditional Chinese lives under "/zh-TW/...".
  localePrefix: "as-needed",
});

/**
 * Narrows a route param to a supported locale. Route params are typed as
 * `string`, while next-intl's helpers expect the literal locale union.
 */
export function resolveLocale(locale: string): AppLocale {
  return hasLocale(routing.locales, locale) ? locale : routing.defaultLocale;
}
