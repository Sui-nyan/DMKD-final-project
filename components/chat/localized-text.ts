import type { AppLocale } from "@/i18n/routing";

export type LocalizedTextValue = string | Record<string, string>;

/**
 * Canonical data carries both languages, so the UI picks one at render time and
 * falls back to whatever exists.
 */
export function pickLocalizedText(
  value: LocalizedTextValue,
  locale: AppLocale,
) {
  if (typeof value === "string") {
    return value;
  }

  const order = locale === "zh-TW" ? ["zh-TW", "en"] : ["en", "zh-TW"];
  for (const key of order) {
    const text = value[key];
    if (text) {
      return text;
    }
  }

  return Object.values(value)[0] ?? "";
}
