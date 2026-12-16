import en from "@/messages/en.json";
import zhTW from "@/messages/zh-TW.json";

import type { KgLocale } from "./port";

const catalogs = {
  en: en.Chat.kg,
  "zh-TW": zhTW.Chat.kg,
} as const;

export type KgServerMessages = {
  unavailable: string;
  contractMismatch: string;
  invalidRequest: string;
  selectionExpired: string;
  conversationExpired: string;
  conversationScopeMismatch: string;
  invalidScope: string;
  crossHouseReference: string;
  translationFailed: string;
  translationUnavailableNotice: string;
};

export function getKgServerMessages(locale: KgLocale): KgServerMessages {
  const catalog = catalogs[locale];
  return {
    unavailable: catalog.unavailable,
    contractMismatch: catalog.contractMismatch,
    invalidRequest: catalog.invalidRequest,
    selectionExpired: catalog.selectionExpired,
    conversationExpired: catalog.conversationExpired,
    conversationScopeMismatch: catalog.conversationScopeMismatch,
    invalidScope: catalog.invalidScope,
    crossHouseReference: catalog.crossHouseReference,
    translationFailed: catalog.translationFailed,
    translationUnavailableNotice: catalog.translationUnavailableNotice,
  };
}
