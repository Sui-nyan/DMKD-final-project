import type { routing } from "./i18n/routing";
import type en from "./messages/en.json";

declare module "next-intl" {
  interface AppConfig {
    /** Locales the app is allowed to serve. */
    Locale: (typeof routing.locales)[number];
    /** The English catalog is the source of truth for message keys. */
    Messages: typeof en;
  }
}
