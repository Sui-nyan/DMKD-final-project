import type { AppLocale } from "@/i18n/routing";
import { buildTourUrl, SHOWROOM_TOURS, withLocalePath } from "@/lib/kg/showrooms";

/** Resolve current and saved listing URLs against the same registry as the viewer. */
export function listingTourUrl(url: string, locale: AppLocale): string {
  const live = url.replace(/^https:\/\/tour\.istaging\.com\//i, "https://livetour.istaging.com/");
  const base = live.split(/[?#]/, 1)[0].replace(/\/$/, "");
  const tour = SHOWROOM_TOURS.find((item) => item.tourUrl === base);
  if (!tour) return live;
  return withLocalePath(locale, buildTourUrl({ tour: tour.tourSlug, chatOpen: true }));
}
