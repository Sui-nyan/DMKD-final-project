import assert from "node:assert/strict";
import test from "node:test";

import { createAskShowroomKgTool } from "@/lib/agent/kg/ask-tool";
import { createChatTools } from "@/lib/agent/tools";
import { createChatRequestBody } from "./request-body-helper";
import { askShowroomKgInput, chatRequestBody } from "@/lib/kg/schemas";
import type { KgPresentation } from "@/lib/kg/port";
import { makePresentation } from "./helpers";

test("ask_showroom_kg input schema is empty and strict", () => {
  assert.equal(askShowroomKgInput.safeParse({}).success, true);
  assert.equal(
    askShowroomKgInput.safeParse({ houseId: "HOUSE-A" }).success,
    false,
  );
  assert.equal(
    askShowroomKgInput.safeParse({ question: "injected" }).success,
    false,
  );
  assert.equal(
    askShowroomKgInput.safeParse({
      houseId: "HOUSE-A",
      sceneId: "A-SC01",
      mode: "showroom",
    }).success,
    false,
  );
});

test("request body schema rejects model/scope injection fields", () => {
  const valid = createChatRequestBody();
  assert.equal(chatRequestBody.safeParse(valid).success, true);

  assert.equal(
    chatRequestBody.safeParse({ ...valid, objectId: "REC-F01" }).success,
    false,
  );
  assert.equal(
    chatRequestBody.safeParse({ ...valid, mode: "formal" }).success,
    false,
  );
  assert.equal(
    chatRequestBody.safeParse({ ...valid, houseId: "HOUSE-A" }).success,
    false,
  );
  assert.equal(
    chatRequestBody.safeParse({
      ...valid,
      showroomContext: { tour: "house-a", objectId: "REC-F01" },
    }).success,
    false,
  );
  assert.equal(
    chatRequestBody.safeParse({
      ...valid,
      showroomContext: {
        tour: "house-a",
        scene: "A-SC01",
        publicationMode: "formal",
      },
    }).success,
    false,
  );
  assert.equal(
    chatRequestBody.safeParse({
      ...valid,
      kgSelection: { turnId: valid.chatId, objectId: "REC-F01", scope: "x" },
    }).success,
    false,
  );
});

test("createChatTools registers ask_showroom_kg only with KG dependencies", () => {
  const noTools = createChatTools({});
  assert.deepEqual(Object.keys(noTools), []);

  const presentation = makePresentation();
  const kgOnly = createChatTools({
    kg: {
      locale: "en",
      ask: async () => presentation,
    },
  });
  assert.deepEqual(Object.keys(kgOnly), ["ask_showroom_kg"]);
  const askTool = kgOnly.ask_showroom_kg as ReturnType<
    typeof createAskShowroomKgTool
  >;
  assert.equal(typeof askTool.execute, "function");
  assert.equal(typeof askTool.toModelOutput, "function");
});

test("ask tool input has no scope/question fields and returns presentation", async () => {
  const presentation = makePresentation();
  const askTool = createAskShowroomKgTool({
    locale: "zh-TW",
    ask: async () => presentation,
  });

  // Schema-level check: no request metadata appears in the tool input schema.
  const parsed = askShowroomKgInput.safeParse({});
  assert.equal(parsed.success, true);

  const output = (await askTool.execute!(
    {},
    {
      toolCallId: "tc-1",
      messages: [],
      context: {},
    },
  )) as KgPresentation;
  assert.deepEqual(output, presentation);

  const projected = await askTool.toModelOutput!({
    toolCallId: "tc-1",
    input: {},
    output,
  });
  assert.equal(projected.type, "text");
  if (projected.type === "text") {
    assert.equal(projected.value.includes(presentation.displayMessage), false);
    const parsedProjection = JSON.parse(projected.value);
    assert.equal(parsedProjection.shown, true);
    assert.equal(typeof parsedProjection.instruction, "string");
  }
});
