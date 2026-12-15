import type { AppLocale } from "@/i18n/routing";
import { kgToolPolicies } from "@/lib/agent/kg/prompt";

import { enSystemPrompt } from "./en";
import { toolPolicies } from "./tools";
import { zhTWSystemPrompt } from "./zh-TW";

export const systemPrompts = {
  en: enSystemPrompt,
  "zh-TW": zhTWSystemPrompt,
} satisfies Record<AppLocale, string>;

export type PromptSurface = "discovery" | "tour";

const discoveryPolicies: Record<AppLocale, string> = {
  en: `Conversation mode: requirements discovery.
- You are on the chat page and have no current showroom or scene. Do not claim to see a room or use showroom facts as your own knowledge.
- Focus on understanding the customer's needs through natural conversation. You may suggest browsing a showroom once you understand enough, but do not ask the customer to choose a room here.
- If the transcript contains earlier showroom answers, do not extend them or pretend that showroom is still active. Ask the customer to open that tour again for more scene-specific detail.`,
  "zh-TW": `對話模式：需求了解。
- 你目前在對話頁，沒有正在檢視的展示場域或場景。不要聲稱看得到某個房間，也不要把展示場域知識當成自己的知識。
- 聚焦以自然對話了解客戶需求。了解足夠後可以建議前往展示場域，但不要在這裡要求客戶選擇房間。
- 若對話紀錄包含先前的展示場域回答，不要延伸那些內容或假裝該場域仍在使用中。若要進一步詢問特定場景，請客戶重新開啟該導覽。`,
};

function tourPolicy(
  locale: AppLocale,
  showroomLabel?: string,
  sceneLabel?: string,
) {
  if (locale === "zh-TW") {
    const place = sceneLabel
      ? `展示場域「${showroomLabel ?? "目前展示場域"}」，目前詢問的場景是「${sceneLabel}」`
      : `展示場域「${showroomLabel ?? "目前展示場域"}」，目前沒有指定場景（以整個展示場域為範圍）`;
    return `對話模式：展示場域導覽。
- 你目前正在協助客戶檢視${place}。
- 關於目前展示場域物件事實、尺寸、材質、使用方式或場景導覽的問題，使用 ask_showroom_kg，由伺服器綁定已驗證的範圍。
- 將回答連結到客戶在對話中表達的需求，但不要重複詢問已知資訊。不要假設自己看得到場景；事實以知識工具為準。
- 不要將目前場景的物件或回答延伸到其他場景；若要討論別的場景，請客戶在對話面板中切換「詢問場景」。`;
  }

  const place = sceneLabel
    ? `the showroom "${showroomLabel ?? "current showroom"}" and the customer is asking about the scene "${sceneLabel}"`
    : `the showroom "${showroomLabel ?? "current showroom"}" with the whole showroom in scope (no specific scene selected)`;
  return `Conversation mode: showroom tour assistance.
- You are helping the customer explore ${place}.
- Use ask_showroom_kg for questions about facts, dimensions, materials, usage, or navigation in this showroom. The server binds the validated scope.
- Relate answers to the requirements the customer has already shared, without re-asking for known information. Do not assume you can see the scene; rely on the knowledge tool for facts.
- Do not carry objects or answers from this scene over to another scene. To discuss another room, ask the customer to change the "Asking about" scene in the chat panel.`;
}

export function composeSystemPrompt(
  locale: AppLocale,
  {
    toolsEnabled,
    kgEnabled = false,
    surface = kgEnabled ? "tour" : "discovery",
    showroomLabel,
    sceneLabel,
  }: {
    toolsEnabled: boolean;
    kgEnabled?: boolean;
    surface?: PromptSurface;
    showroomLabel?: string;
    sceneLabel?: string;
  },
) {
  let prompt = systemPrompts[locale];
  if (toolsEnabled) {
    prompt = `${prompt}\n\n${toolPolicies[locale]}`;
  }
  if (kgEnabled) {
    prompt = `${prompt}\n\n${kgToolPolicies[locale]}`;
  }
  prompt = `${prompt}\n\n${
    surface === "tour"
      ? tourPolicy(locale, showroomLabel, sceneLabel)
      : discoveryPolicies[locale]
  }`;
  return prompt;
}
