import assert from "node:assert/strict";
import test from "node:test";
import type { UIMessage } from "ai";

import {
  extractKgPresentations,
  messageHasKgResult,
} from "@/components/chat/kg-result-card";
import { createSelectionUiStream } from "@/lib/kg/flow";
import { makePresentation } from "./helpers";

test("selection short-circuit emits text and data-kg-result parts", async () => {
  const presentation = makePresentation({
    displayMessage: "這是權威答案。",
    outcome: "answer",
  });
  const stream = createSelectionUiStream(presentation);
  const reader = stream.getReader();
  const chunks: Array<Record<string, unknown>> = [];

  for (;;) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    chunks.push(value as unknown as Record<string, unknown>);
  }

  const types = chunks.map((chunk) => chunk.type);
  assert.ok(types.includes("start"));
  assert.ok(types.includes("text-start"));
  assert.ok(types.includes("text-delta"));
  assert.ok(types.includes("text-end"));
  assert.ok(types.includes("data-kg-result"));
  assert.ok(types.includes("finish"));

  const textDelta = chunks.find((chunk) => chunk.type === "text-delta");
  assert.equal(textDelta?.delta, "這是權威答案。");

  const dataPart = chunks.find((chunk) => chunk.type === "data-kg-result");
  assert.deepEqual(dataPart?.data, presentation);
});

test("UI extracts KG results from tool output and data parts, hiding model text", () => {
  const presentation = makePresentation({
    outcome: "clarify",
    selectionTurnId: "11111111-1111-4111-8111-111111111111",
    candidates: [
      {
        objectId: "REC-C01",
        label: "櫃子 A",
        anchor: "左側",
        sceneIds: ["A-SC01"],
      },
    ],
  });

  const normalTurn: UIMessage = {
    id: "a1",
    role: "assistant",
    parts: [
      { type: "text", text: "model paraphrase" },
      {
        type: "tool-ask_showroom_kg",
        toolCallId: "tc1",
        state: "output-available",
        input: {},
        output: presentation,
      },
    ],
  };

  const selectionTurn: UIMessage = {
    id: "a2",
    role: "assistant",
    parts: [
      { type: "text", text: presentation.displayMessage },
      { type: "data-kg-result", data: presentation },
    ],
  };

  const housingTurn: UIMessage = {
    id: "a3",
    role: "assistant",
    parts: [
      { type: "text", text: "housing reply" },
      {
        type: "tool-search_housing",
        toolCallId: "tc2",
        state: "output-available",
        input: {},
        output: { items: [], total: 0 },
      },
    ],
  };

  assert.equal(messageHasKgResult(normalTurn), true);
  assert.equal(messageHasKgResult(selectionTurn), true);
  assert.equal(messageHasKgResult(housingTurn), false);

  const fromTool = extractKgPresentations(normalTurn);
  assert.equal(fromTool.length, 1);
  assert.deepEqual(fromTool[0].presentation, presentation);

  const fromData = extractKgPresentations(selectionTurn);
  assert.equal(fromData.length, 1);
  assert.deepEqual(fromData[0].presentation, presentation);

  assert.equal(extractKgPresentations(housingTurn).length, 0);
});

test("malformed KG output is ignored instead of crashing the UI", () => {
  const malformed: UIMessage = {
    id: "a1",
    role: "assistant",
    parts: [
      {
        type: "tool-ask_showroom_kg",
        toolCallId: "tc1",
        state: "output-available",
        input: {},
        output: { schemaVersion: 999, displayMessage: "bad" },
      },
    ],
  };
  assert.equal(extractKgPresentations(malformed).length, 0);
});
