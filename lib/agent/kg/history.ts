import { getToolName, isToolUIPart, type UIMessage } from "ai";

import { KG_MODEL_ACK } from "./ask-tool";

function isKgToolPart(part: UIMessage["parts"][number]): boolean {
  return isToolUIPart(part) && getToolName(part) === "ask_showroom_kg";
}

function isKgDataPart(part: UIMessage["parts"][number]): boolean {
  return part.type === "data-kg-result";
}

export function messageHasKgResult(message: UIMessage): boolean {
  return message.parts.some(
    (part) => isKgDataPart(part) || isKgToolPart(part),
  );
}

/**
 * Convert UI history into model-safe UI messages:
 * - Only user/assistant text is kept on ordinary turns (same as before).
 * - Assistant text is dropped from turns containing a KG result; only a
 *   minimal ask_showroom_kg projection is kept when that tool is currently
 *   available. Selection turns (data-kg-result only) leave no assistant text.
 * - KG facts, citations, numbers, routes and raw Python messages never enter
 *   the model conversation.
 */
export function prepareMessagesForModel(
  messages: UIMessage[],
  options: { kgToolAvailable: boolean },
): { messages: UIMessage[]; totalCharacters: number } {
  const prepared: UIMessage[] = [];
  let totalCharacters = 0;

  for (const message of messages) {
    if (message.role !== "user" && message.role !== "assistant") {
      continue;
    }

    const hasKg = message.role === "assistant" && messageHasKgResult(message);

    if (hasKg) {
      const parts = options.kgToolAvailable
        ? message.parts.flatMap((part) => {
            if (!isKgToolPart(part)) {
              return [];
            }
            const toolPart = part as typeof part & {
              state?: string;
              output?: unknown;
            };
            if (toolPart.state !== "output-available") {
              return [];
            }
            return [
              {
                ...toolPart,
                // The model only ever receives this short acknowledgement; the
                // full KgPresentation stays on the UI tool part.
                output: KG_MODEL_ACK,
              } as UIMessage["parts"][number],
            ];
          })
        : [];

      if (parts.length === 0) {
        continue;
      }
      prepared.push({ ...message, role: message.role, parts });
      continue;
    }

    const parts = message.parts.filter(
      (part): part is Extract<UIMessage["parts"][number], { type: "text" }> =>
        part.type === "text" && part.text.trim().length > 0,
    );

    if (parts.length === 0) {
      continue;
    }

    totalCharacters += parts.reduce((sum, part) => sum + part.text.length, 0);
    prepared.push({ ...message, role: message.role, parts });
  }

  return { messages: prepared, totalCharacters };
}
