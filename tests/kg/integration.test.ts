import assert from "node:assert/strict";
import test from "node:test";

import { checkKgHealth, HttpKgBackend } from "@/lib/kg/client";
import {
  handleAskKgTurn,
  handleKgSelectionTurn,
  scopeFromContext,
  type KgFlowDeps,
} from "@/lib/kg/flow";
import { resolveRequestContext } from "@/lib/kg/showrooms";
import { ChatLocker, MemoryKgSessionStore } from "@/lib/kg/sessions";
import { createGeminiTranslator } from "@/lib/kg/translate";

const enabled = process.env.KG_CONTRACT === "1";
const baseUrl = process.env.KG_SERVICE_URL ?? "http://localhost:8765";
const timeoutMs = Number(process.env.KG_CONTRACT_TIMEOUT_MS ?? 120_000);

test(
  "live KG contract: health, clarification -> selection, navigation, energy, en round-trip",
  { skip: !enabled, timeout: timeoutMs * 3 },
  async () => {
    const health = await checkKgHealth(baseUrl);
    assert.equal(health.ok, true, "KG service health must be ready");

    const backend = new HttpKgBackend({ baseUrl, timeoutMs });
    const deps: KgFlowDeps = {
      backend,
      translator: createGeminiTranslator(),
      store: new MemoryKgSessionStore(),
      locker: new ChatLocker(),
      publicationMode: "showroom",
      translatorTimeoutMs: 15_000,
    };
    const scope = (tour: string, scene?: string) => {
      const context = resolveRequestContext({ tour, scene });
      assert.ok(context);
      return scopeFromContext(context, "showroom");
    };
    const houseA = scope("house-a", "A-SC01");
    const chatId = "cccccccc-1111-4111-8111-cccccccccccc";

    // Clarification -> selection flow.
    const clarify = await handleAskKgTurn(deps, {
      chatId,
      scope: houseA,
      question: "上櫃的尺寸是多少？",
      locale: "zh-TW",
    });
    assert.ok(clarify.displayMessage.length > 0);
    if (clarify.selectionTurnId && clarify.candidates.length > 0) {
      const selected = await handleKgSelectionTurn(deps, {
        chatId,
        scope: houseA,
        turnId: clarify.selectionTurnId,
        objectId: clarify.candidates[0].objectId,
        locale: "zh-TW",
      });
      assert.ok(selected.displayMessage.length > 0);
    }

    // Navigation question.
    const navigation = await handleAskKgTurn(deps, {
      chatId: "dddddddd-1111-4111-8111-dddddddddddd",
      scope: scope("house-a", "A-SC05"),
      question: "冰箱在哪裡？",
      locale: "zh-TW",
    });
    assert.ok(navigation.displayMessage.length > 0);

    // Energy / product model question.
    const energy = await handleAskKgTurn(deps, {
      chatId: "eeeeeeee-1111-4111-8111-eeeeeeeeeeee",
      scope: scope("house-a", "A-SC03"),
      question: "REC-FR01 的能源效率是多少？",
      locale: "zh-TW",
    });
    assert.ok(energy.displayMessage.length > 0);

    // English input/output round-trip.
    const english = await handleAskKgTurn(deps, {
      chatId: "ffffffff-1111-4111-8111-ffffffffffff",
      scope: houseA,
      question: "What are the dimensions of REC-FR01?",
      locale: "en",
    });
    assert.ok(english.displayMessage.length > 0);
    assert.notEqual(english.status, "translation_failed");
  },
);
