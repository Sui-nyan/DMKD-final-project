import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

import { toolPolicies } from "@/lib/agent/prompts/tools";
import { composeSystemPrompt } from "@/lib/agent/prompts";

test("bilingual housing policy covers questions, budget basis, near matches and failures", () => {
  const en = toolPolicies.en;
  assert.match(en, /recommend_housing/);
  assert.match(en, /at least two useful questions/);
  assert.match(en, /monthly rent or total purchase price/);
  assert.match(en, /what the budget should cover/);
  assert.match(en, /greater than 10/);
  assert.match(en, /up to five focused follow-up questions/);
  assert.match(en, /unknown availability|unverified/i);
  assert.match(en, /cannot evaluate|listing data cannot evaluate/);
  assert.match(en, /lookup failed/);
  assert.match(en, /order returned by recommend_housing as final/);
  assert.equal(en.includes("search_housing"), false);

  const zh = toolPolicies["zh-TW"];
  assert.match(zh, /recommend_housing/);
  assert.match(zh, /至少詢問兩個有助於了解需求的重點問題/);
  assert.match(zh, /每月租金或購屋總價/);
  assert.match(zh, /預算應包含哪些費用/);
  assert.match(zh, /totalEligible 大於 10/);
  assert.match(zh, /最多可再問五個聚焦的追問/);
  assert.match(zh, /無法評估/);
  assert.match(zh, /查詢失敗/);
  assert.match(zh, /視為最終順序/);
  assert.equal(zh.includes("search_housing"), false);
});

test("both locales compose the housing policy without the removed search tool", () => {
  const en = composeSystemPrompt("en", { toolsEnabled: true });
  assert.match(en, /recommend_housing/);
  assert.match(en, /at least two useful questions/);
  assert.equal(en.includes("search_housing"), false);

  const zh = composeSystemPrompt("zh-TW", { toolsEnabled: true });
  assert.match(zh, /recommend_housing/);
  assert.match(zh, /至少詢問兩個/);
  assert.equal(zh.includes("search_housing"), false);
});

function readMessages(locale: "en" | "zh-TW") {
  return JSON.parse(
    fs.readFileSync(
      path.join(process.cwd(), "messages", `${locale}.json`),
      "utf8",
    ),
  ) as Record<string, unknown>;
}

function at(root: Record<string, unknown>, dotted: string): unknown {
  return dotted.split(".").reduce<unknown>((value, key) => {
    if (!value || typeof value !== "object") {
      return undefined;
    }
    return (value as Record<string, unknown>)[key];
  }, root);
}

test("recommendation UI keys exist in both locales", () => {
  const en = readMessages("en");
  const zh = readMessages("zh-TW");
  for (const key of [
    "Chat.tools.nearMatchesLabel",
    "Chat.tools.nearRank",
    "Chat.tools.recommendationUnavailable",
    "Chat.tools.recommendationEmpty",
    "Chat.tools.criteria.label",
    "Chat.tools.criteria.empty",
    "Chat.tools.criteria.intent.buy",
    "Chat.tools.criteria.intent.rent",
    "Chat.tools.criteria.period.month",
    "Chat.tools.criteria.period.total",
    "Chat.tools.criteria.includesItem.managementFee",
    "Chat.tools.criteria.includesItem.utilities",
    "Chat.tools.criteria.includesItem.parking",
    "Chat.tools.reason.availability.matched",
    "Chat.tools.reason.availability.unmet",
    "Chat.tools.reason.availability.unverified",
  ]) {
    assert.equal(typeof at(en, key), "string", `en missing ${key}`);
    assert.equal(typeof at(zh, key), "string", `zh-TW missing ${key}`);
    assert.ok(String(at(en, key)).length > 0, `en empty ${key}`);
    assert.ok(String(at(zh, key)).length > 0, `zh-TW empty ${key}`);
  }
});
