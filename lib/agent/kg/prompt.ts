import type { AppLocale } from "@/i18n/routing";

/**
 * Rules appended only when ask_showroom_kg is registered (valid server-resolved
 * showroom context + KG service provider). Both locales share the same policy.
 */
export const kgToolPolicies = {
  en: `Showroom knowledge tool (ask_showroom_kg):
- Call ask_showroom_kg for showroom object facts, dimensions, capacity, valuation, material, warranty, usage, maintenance, energy, visibility, navigation, identity clarifications, and follow-ups to a showroom topic.
- Do not call it for greetings, general conversation, buying advice, housing search, or unrelated questions.
- With showroom context active, err toward calling it when unsure.
- The tool takes no arguments. Never supply a question, house, scene, object id, or mode; the server supplies the validated context.
- After a KG result, do not restate, summarize, or translate it. It is shown directly by the UI. Do not invent numbers, routes, or sources.
- Never use earlier KG answers for a different house or scene.`,
  "zh-TW": `展示場域知識工具（ask_showroom_kg）：
- 當問題涉及展示場域物件事實、尺寸、容量、估價、材質、保固、使用方式、保養、能源、可見性、導覽、身分釐清，或展示場域主題的追問時，呼叫 ask_showroom_kg。
- 問候、一般對話、買房建議、找房搜尋或無關問題不要呼叫。
- 展示場域情境啟用時，不確定是否相關就傾向呼叫。
- 工具不接受任何參數。不要提供問題、房屋、場景、物件代號或模式；伺服器會提供已驗證的情境。
- 取得 KG 結果後，不要重述、摘要或翻譯，介面會直接顯示。不要捏造數字、路線或來源。
- 不要將先前的 KG 回答用於不同的房屋或場景。`,
} satisfies Record<AppLocale, string>;
