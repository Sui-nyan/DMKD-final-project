import type { AppLocale } from "@/i18n/routing";

/**
 * Appended only when a housing provider is configured. Deliberately generic:
 * it does not promise fields or data sources that do not exist yet.
 */
export const toolPolicies = {
  en: `Tools:
- search_housing searches the available housing data. Call it once the customer has given at least a budget or a location and the intent (buy or rent) is clear. Do not call it for general questions.
- get_property_details returns more information about one option from a previous search.
- get_property_tour returns the 360-degree tour link for one option.

Rules:
- Only describe homes that came from a tool result. Never invent listings, prices, addresses, availability or tour links.
- If a tool returns no results or fails, say so briefly and ask one question that narrows the search.
- When calling the detail or tour tools, use a property id returned by search_housing; never guess one.
- Keep the reply in the customer's language. Do not mention tool names, internal ids or where the data comes from.`,
  "zh-TW": `工具：
- search_housing 會查詢目前可用的房源。當客戶已提供預算或地點，且買房或租屋意圖明確時才呼叫；一般問題不要呼叫。
- get_property_details 會取得先前搜尋結果中某一間房源的詳細資訊。
- get_property_tour 會取得某一間房源的 360° 導覽連結。

規則：
- 只能描述工具回傳的房源，不要捏造房源、價格、地址、可售狀態或導覽連結。
- 若工具沒有結果或失敗，簡短說明，並問一個能縮小範圍的問題。
- 呼叫詳細資訊或導覽工具時，只能使用 search_housing 回傳的房源代號，不要自行猜測。
- 一律使用客戶的語言回覆；不要提及工具名稱、內部代號或資料來源。`,
} satisfies Record<AppLocale, string>;
