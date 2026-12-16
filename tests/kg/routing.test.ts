import assert from "node:assert/strict";
import test from "node:test";
import { convertToModelMessages, type UIMessage } from "ai";

import {
  KG_MODEL_ACK,
  createAskShowroomKgTool,
} from "@/lib/agent/kg/ask-tool";
import {
  messageHasKgResult,
  prepareMessagesForModel,
} from "@/lib/agent/kg/history";
import { kgToolPolicies } from "@/lib/agent/kg/prompt";
import { composeSystemPrompt } from "@/lib/agent/prompts";
import type { KgPresentation } from "@/lib/kg/port";
import { makePresentation } from "./helpers";

test("bilingual prompt rules cover routing and answer authority", () => {
  const en = kgToolPolicies.en;
  assert.match(en, /ask_showroom_kg/);
  assert.match(en, /dimensions, capacity, valuation/);
  assert.match(en, /Do not call it for greetings/);
  assert.match(en, /err toward calling it when unsure/);
  assert.match(en, /do not restate, summarize, or translate/);
  assert.match(en, /Never use earlier KG answers for a different house or scene/);
  assert.match(en, /takes no arguments/);

  const zh = kgToolPolicies["zh-TW"];
  assert.match(zh, /ask_showroom_kg/);
  assert.match(zh, /尺寸、容量、估價/);
  assert.match(zh, /問候/);
  assert.match(zh, /傾向呼叫/);
  assert.match(zh, /不要重述、摘要或翻譯/);
  assert.match(zh, /不同的房屋或場景/);
  assert.match(zh, /不接受任何參數/);
});

test("composeSystemPrompt appends housing and KG policies independently", () => {
  const housingOnly = composeSystemPrompt("en", { toolsEnabled: true });
  assert.match(housingOnly, /recommend_housing/);
  assert.equal(housingOnly.includes("ask_showroom_kg"), false);
  assert.equal(housingOnly.includes("search_housing"), false);

  const kgOnly = composeSystemPrompt("en", {
    toolsEnabled: false,
    kgEnabled: true,
  });
  assert.match(kgOnly, /ask_showroom_kg/);
  assert.equal(kgOnly.includes("recommend_housing"), false);

  const both = composeSystemPrompt("zh-TW", {
    toolsEnabled: true,
    kgEnabled: true,
  });
  assert.match(both, /recommend_housing/);
  assert.match(both, /ask_showroom_kg/);
});

test("composeSystemPrompt separates discovery from scene-specific tour help", () => {
  const discovery = composeSystemPrompt("en", {
    toolsEnabled: false,
    surface: "discovery",
  });
  assert.match(discovery, /requirements discovery/);
  assert.equal(discovery.includes("ask_showroom_kg"), false);

  const tour = composeSystemPrompt("en", {
    toolsEnabled: false,
    kgEnabled: true,
    surface: "tour",
    showroomLabel: "House A",
    sceneLabel: "Living room",
  });
  assert.match(tour, /showroom tour assistance/);
  assert.match(tour, /House A/);
  assert.match(tour, /Living room/);
});

test("model receives only the minimal tool projection and no KG facts or text", async () => {
  const presentation = makePresentation({
    displayMessage: "SECRET FACT 180 cm [1]",
    citations: [
      {
        id: "C1",
        kind: "claim",
        text: "SECRET CITATION",
      },
    ],
  });

  const askTool = createAskShowroomKgTool({
    locale: "en",
    ask: async () => presentation,
  });

  const toolOutput = (await askTool.execute!(
    {},
    {
      toolCallId: "tc1",
      messages: [],
      context: {},
    },
  )) as KgPresentation;
  assert.equal(toolOutput.displayMessage, "SECRET FACT 180 cm [1]");

  const projection = await askTool.toModelOutput!({
    toolCallId: "tc1",
    input: {},
    output: toolOutput,
  });
  assert.equal(projection.type, "text");
  if (projection.type === "text") {
    assert.equal(projection.value.includes("SECRET"), false);
    assert.equal(projection.value.includes("180"), false);
    assert.deepEqual(JSON.parse(projection.value), KG_MODEL_ACK);
  }

  const messages: UIMessage[] = [
    {
      id: "u1",
      role: "user",
      parts: [{ type: "text", text: "How big is it?" }],
    },
    {
      id: "a1",
      role: "assistant",
      parts: [
        { type: "text", text: "MODEL PARAPHRASE MUST BE HIDDEN" },
        {
          type: "tool-ask_showroom_kg",
          toolCallId: "tc1",
          state: "output-available",
          input: {},
          output: presentation,
        },
      ],
    },
  ];

  const prepared = prepareMessagesForModel(messages, {
    kgToolAvailable: true,
  });
  assert.equal(
    JSON.stringify(prepared.messages).includes("MODEL PARAPHRASE"),
    false,
  );
  assert.equal(
    JSON.stringify(prepared.messages).includes("SECRET FACT"),
    false,
  );

  const modelMessages = await convertToModelMessages(prepared.messages, {
    tools: { ask_showroom_kg: askTool },
  });
  const modelJson = JSON.stringify(modelMessages);
  assert.equal(modelJson.includes("SECRET"), false);
  assert.equal(modelJson.includes("180"), false);
  assert.equal(modelJson.includes("MODEL PARAPHRASE"), false);
  assert.equal(modelJson.includes("Do not restate it or add facts"), true);
});

test("selection-turn assistant text and data part never enter model history", () => {
  const selectionMessages: UIMessage[] = [
    {
      id: "u1",
      role: "user",
      parts: [{ type: "text", text: "I chose Cabinet A" }],
    },
    {
      id: "a1",
      role: "assistant",
      parts: [
        { type: "text", text: "SECRET KG ANSWER" },
        {
          type: "data-kg-result",
          data: makePresentation({ displayMessage: "SECRET KG ANSWER" }),
        },
      ],
    },
  ];

  assert.equal(messageHasKgResult(selectionMessages[1]), true);
  const prepared = prepareMessagesForModel(selectionMessages, {
    kgToolAvailable: true,
  });
  assert.equal(prepared.messages.length, 1);
  assert.equal(prepared.messages[0].role, "user");
  assert.equal(JSON.stringify(prepared.messages).includes("SECRET"), false);
});

test("without a KG tool, old KG assistant turns are dropped from model history", () => {
  const messages: UIMessage[] = [
    {
      id: "u1",
      role: "user",
      parts: [{ type: "text", text: "How big is it?" }],
    },
    {
      id: "a1",
      role: "assistant",
      parts: [
        {
          type: "tool-ask_showroom_kg",
          toolCallId: "tc1",
          state: "output-available",
          input: {},
          output: makePresentation({ displayMessage: "SECRET" }),
        },
      ],
    },
  ];

  const prepared = prepareMessagesForModel(messages, {
    kgToolAvailable: false,
  });
  assert.equal(prepared.messages.length, 1);
  assert.equal(JSON.stringify(prepared.messages).includes("SECRET"), false);
});
