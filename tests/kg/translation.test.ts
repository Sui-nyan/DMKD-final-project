import assert from "node:assert/strict";
import test from "node:test";

import {
  createGeminiTranslator,
  extractTranslationTokens,
  preservesTranslationTokens,
  translateKgAnswer,
  translateQuestionForKg,
} from "@/lib/kg/translate";
import { fakeTranslator } from "./helpers";

test("token extraction sees numbers, IDs and citation markers", () => {
  const tokens = extractTranslationTokens(
    "A-SC01 的 TR-B1142GD 尺寸是 60.5×60×180 cm，價格 NT$2,500 [1] HOUSE-A。",
  );
  assert.deepEqual(tokens.numbers, ["180", "2,500", "60", "60.5"].sort());
  assert.deepEqual(tokens.ids, ["A-SC01", "HOUSE-A", "TR-B1142GD"].sort());
  assert.deepEqual(tokens.citations, ["[1]"]);
});

test("token validation preserves numbers, IDs and citations", () => {
  assert.equal(
    preservesTranslationTokens(
      "A-SC01 is 60.5 cm and costs NT$2,500 [1].",
      "A-SC01 是 60.5 cm，價格 NT$2,500 [1]。",
    ),
    true,
  );
  assert.equal(
    preservesTranslationTokens(
      "A-SC01 is 60.5 cm [1].",
      "A-SC01 是 60.6 cm [1]。",
    ),
    false,
  );
  assert.equal(
    preservesTranslationTokens("HOUSE-A width [1]", "房屋 A 寬度 [1]"),
    false,
  );
  assert.equal(
    preservesTranslationTokens("width [1]", "寬度 [2]"),
    false,
  );
  assert.equal(
    preservesTranslationTokens("width", "   "),
    false,
  );
});

test("zh-TW question is forwarded verbatim without calling the translator", async () => {
  const calls: Array<{ text: string; direction: string }> = [];
  const result = await translateQuestionForKg({
    text: "接待廳的櫃子尺寸是多少？",
    locale: "zh-TW",
    translator: fakeTranslator(() => "SHOULD NOT RUN", calls),
  });
  assert.deepEqual(result, { ok: true, text: "接待廳的櫃子尺寸是多少？" });
  assert.equal(calls.length, 0);
});

test("en question translation preserves tokens and retries once", async () => {
  const calls: Array<{ text: string; direction: string }> = [];
  const source = "How wide is A-SC01? It is 60.5 cm and costs NT$2,500.";

  const result = await translateQuestionForKg({
    text: source,
    locale: "en",
    translator: fakeTranslator(({ text }) => {
      if (calls.length === 1) {
        // First attempt alters a number -> rejected.
        return text.includes("A-SC01")
          ? "A-SC01 有多寬？是 60.6 cm，價格 NT$2,500。"
          : "";
      }
      return "A-SC01 有多寬？是 60.5 cm，價格 NT$2,500。";
    }, calls),
  });

  assert.deepEqual(result, {
    ok: true,
    text: "A-SC01 有多寬？是 60.5 cm，價格 NT$2,500。",
  });
  assert.equal(calls.length, 2);
  assert.equal(calls[0].direction, "en-to-zh-TW");
});

test("en question translation fails after one retry on call errors", async () => {
  let count = 0;
  const result = await translateQuestionForKg({
    text: "Where is REC-F01?",
    locale: "en",
    translator: fakeTranslator(() => {
      count += 1;
      throw new Error("provider down");
    }),
  });
  assert.deepEqual(result, { ok: false, code: "translation_failed" });
  assert.equal(count, 2);
});

test("en answer translation preserves tokens and stores the original", async () => {
  const source = "依本展示屋目前設定：\n外部尺寸（寬×深×高）：60×60×180 cm。[1]";
  const calls: Array<{ text: string; direction: string }> = [];
  const result = await translateKgAnswer({
    text: source,
    locale: "en",
    translator: fakeTranslator(
      () => "According to this showroom setting:\nExternal dimensions: 60×60×180 cm. [1]",
      calls,
    ),
  });
  assert.equal(result.translationFailed, false);
  assert.equal(
    result.displayMessage,
    "According to this showroom setting:\nExternal dimensions: 60×60×180 cm. [1]",
  );
  assert.equal(result.originalMessage, source);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].direction, "zh-TW-to-en");
});

test("en answer translation failure falls back to original zh-TW with notice", async () => {
  const source = "依展示屋設定：尺寸 60 cm。[1]";
  let count = 0;
  const result = await translateKgAnswer({
    text: source,
    locale: "en",
    translator: fakeTranslator(() => {
      count += 1;
      // Drops the citation marker -> invalid on both attempts.
      return "Showroom setting: dimensions 60 cm.";
    }),
  });
  assert.equal(count, 2);
  assert.equal(result.translationFailed, true);
  assert.equal(result.originalMessage, source);
  assert.equal(result.displayMessage.startsWith(source), true);
  assert.match(result.displayMessage, /translation was unavailable/i);
});

test("zh-TW answer is returned verbatim without translation", async () => {
  let count = 0;
  const source = "依目前有效且有證據的已確認資料：尺寸 60 cm。[1]";
  const result = await translateKgAnswer({
    text: source,
    locale: "zh-TW",
    translator: fakeTranslator(() => {
      count += 1;
      return "nope";
    }),
  });
  assert.equal(result.displayMessage, source);
  assert.equal(result.originalMessage, undefined);
  assert.equal(result.translationFailed, false);
  assert.equal(count, 0);
});

test("gemini translator factory is created without performing a call", () => {
  assert.equal(typeof createGeminiTranslator(), "function");
});
