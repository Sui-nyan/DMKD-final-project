export const messageLoaders = {
  en: () => import("../messages/en.json"),
  "zh-TW": () => import("../messages/zh-TW.json"),
} as const;
