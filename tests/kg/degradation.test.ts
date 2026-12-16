import assert from "node:assert/strict";
import test from "node:test";

import { HttpKgBackend } from "@/lib/kg/client";
import { KgError } from "@/lib/kg/errors";
import {
  handleAskKgTurn,
  handleKgSelectionTurn,
  type KgFlowDeps,
  type KgScope,
} from "@/lib/kg/flow";
import type { KgBackend } from "@/lib/kg/port";
import { kgPresentationSchema } from "@/lib/kg/schemas";
import {
  ChatLocker,
  MemoryKgSessionStore,
  saveSession,
} from "@/lib/kg/sessions";
import { fakeTranslator, readFixture } from "./helpers";

const chatId = "aaaaaaaa-1111-4111-8111-aaaaaaaaaaaa";
const scope: KgScope = {
  tourSlug: "house-a",
  houseId: "HOUSE-A",
  sceneId: "A-SC01",
  publicationMode: "showroom",
};

function depsWith(backend: KgBackend | null): KgFlowDeps {
  return {
    backend,
    translator: fakeTranslator(({ text }) => text),
    store: new MemoryKgSessionStore(),
    locker: new ChatLocker(),
    publicationMode: "showroom",
    now: () => 1000,
    newRequestId: () => "req-degrade",
  };
}

function assertValidCard(presentation: ReturnType<typeof kgPresentationSchema.parse>) {
  assert.equal(kgPresentationSchema.safeParse(presentation).success, true);
  assert.ok(presentation.displayMessage.length > 0);
}

test("backend errors degrade to cards and never throw", async () => {
  const cases: Array<{
    error: KgError;
    outcome: string;
    status: string;
    retryable: boolean;
  }> = [
    {
      error: new KgError("unavailable"),
      outcome: "degraded",
      status: "unavailable",
      retryable: true,
    },
    {
      error: new KgError("contract_mismatch"),
      outcome: "degraded",
      status: "contract_mismatch",
      retryable: false,
    },
    {
      error: new KgError("invalid_request"),
      outcome: "degraded",
      status: "invalid_request",
      retryable: false,
    },
    {
      error: new KgError("invalid_scope"),
      outcome: "answer",
      status: "invalid_scope",
      retryable: false,
    },
    {
      error: new KgError("cross_house_reference"),
      outcome: "answer",
      status: "cross_house_reference",
      retryable: false,
    },
    {
      error: new KgError("conversation_expired"),
      outcome: "reset",
      status: "conversation_expired",
      retryable: false,
    },
    {
      error: new KgError("conversation_scope_mismatch"),
      outcome: "reset",
      status: "conversation_scope_mismatch",
      retryable: false,
    },
  ];

  for (const item of cases) {
    const backend: KgBackend = {
      async chat() {
        throw item.error;
      },
    };
    const presentation = await handleAskKgTurn(depsWith(backend), {
      chatId,
      scope,
      question: "問題",
      locale: "zh-TW",
    });
    assert.equal(presentation.outcome, item.outcome, item.status);
    assert.equal(presentation.status, item.status);
    assert.equal(presentation.retryable, item.retryable);
    assertValidCard(presentation);
  }
});

test("dead URL, 503 and timeout produce retryable unavailable cards", async () => {
  const deadBackend = new HttpKgBackend({
    baseUrl: "http://127.0.0.1:1",
    timeoutMs: 100,
    logger: () => {},
    fetchImpl: async () => {
      throw new TypeError("fetch failed");
    },
  });
  const dead = await handleAskKgTurn(depsWith(deadBackend), {
    chatId,
    scope,
    question: "問題",
    locale: "zh-TW",
  });
  assert.equal(dead.outcome, "degraded");
  assert.equal(dead.status, "unavailable");
  assert.equal(dead.retryable, true);
  assertValidCard(dead);

  const unavailableBackend = new HttpKgBackend({
    baseUrl: "http://kg:8765",
    timeoutMs: 100,
    logger: () => {},
    fetchImpl: async () =>
      new Response(JSON.stringify({ error: "RAG unavailable" }), {
        status: 503,
      }),
  });
  const unavailable = await handleAskKgTurn(depsWith(unavailableBackend), {
    chatId,
    scope,
    question: "問題",
    locale: "zh-TW",
  });
  assert.equal(unavailable.outcome, "degraded");
  assert.equal(unavailable.status, "unavailable");
  assert.equal(unavailable.retryable, true);

  const timeoutBackend = new HttpKgBackend({
    baseUrl: "http://kg:8765",
    timeoutMs: 10,
    logger: () => {},
    fetchImpl: (_input, init) =>
      new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () =>
          reject(new DOMException("Aborted", "AbortError")),
        );
      }),
  });
  const timeout = await handleAskKgTurn(depsWith(timeoutBackend), {
    chatId,
    scope,
    question: "問題",
    locale: "zh-TW",
  });
  assert.equal(timeout.outcome, "degraded");
  assert.equal(timeout.status, "unavailable");
  assert.equal(timeout.retryable, true);
});

test("contract mismatch from a bad projection becomes a quiet degraded card", async () => {
  const backend = new HttpKgBackend({
    baseUrl: "http://kg:8765",
    timeoutMs: 100,
    logger: () => {},
    fetchImpl: async () =>
      new Response(JSON.stringify({ status: "mystery", message: "x" }), {
        status: 200,
      }),
  });
  const presentation = await handleAskKgTurn(depsWith(backend), {
    chatId,
    scope,
    question: "問題",
    locale: "zh-TW",
  });
  assert.equal(presentation.outcome, "degraded");
  assert.equal(presentation.status, "contract_mismatch");
  assert.equal(presentation.retryable, false);
  assertValidCard(presentation);
});

test("Python service_unavailable and processing_error statuses are retryable cards", async () => {
  for (const fixture of ["service-unavailable", "processing-error"] as const) {
    const backend: KgBackend = {
      async chat() {
        return readFixture(fixture);
      },
    };
    const presentation = await handleAskKgTurn(depsWith(backend), {
      chatId,
      scope,
      question: "問題",
      locale: "zh-TW",
    });
    assert.equal(presentation.outcome, "degraded");
    assert.equal(presentation.retryable, true);
    assert.ok(presentation.displayMessage.length > 0);
    assertValidCard(presentation);
  }
});

test("English translation failure produces a retryable card without calling Python", async () => {
  let backendCalls = 0;
  const backend: KgBackend = {
    async chat() {
      backendCalls += 1;
      return readFixture("answered");
    },
  };
  const deps = depsWith(backend);
  deps.translator = fakeTranslator(() => "尺寸 999 cm。");

  const presentation = await handleAskKgTurn(deps, {
    chatId,
    scope,
    question: "How wide is the cabinet? It is 60 cm.",
    locale: "en",
  });

  assert.equal(backendCalls, 0);
  assert.equal(presentation.outcome, "degraded");
  assert.equal(presentation.status, "translation_failed");
  assert.equal(presentation.retryable, true);
  assertValidCard(presentation);
});

test("English output translation failure shows original zh-TW with notice", async () => {
  const backend: KgBackend = {
    async chat() {
      return readFixture("answered");
    },
  };
  const deps = depsWith(backend);
  deps.translator = fakeTranslator(({ direction, text }) => {
    if (direction === "en-to-zh-TW") {
      return "A-SC01 的冰箱尺寸是多少？";
    }
    // Corrupt the numeric token -> both output attempts fail validation.
    return text.replaceAll("60", "99");
  });

  const presentation = await handleAskKgTurn(deps, {
    chatId,
    scope,
    question: "What are the fridge dimensions in A-SC01?",
    locale: "en",
  });

  assert.equal(presentation.outcome, "answer");
  assert.equal(presentation.status, "answered");
  assert.equal(
    presentation.originalMessage,
    readFixture("answered").message,
  );
  assert.equal(
    presentation.displayMessage.startsWith(readFixture("answered").message),
    true,
  );
  assert.match(presentation.displayMessage, /translation was unavailable/i);
  assertValidCard(presentation);
});

test("stale selection degrades to reset without throwing or calling Python", async () => {
  let backendCalls = 0;
  const backend: KgBackend = {
    async chat() {
      backendCalls += 1;
      return readFixture("answered");
    },
  };
  const deps = depsWith(backend);
  await deps.store.set({
    chatId,
    pythonConversationId: "33333333-3333-4333-8333-333333333333",
    tourSlug: "house-a",
    houseId: "HOUSE-A",
    sceneId: "A-SC01",
    publicationMode: "showroom",
    pending: {
      turnId: "11111111-1111-4111-8111-111111111111",
      question: "上櫃尺寸？",
      objectIds: ["REC-C01"],
      sceneId: "A-SC01",
    },
    updatedAt: 1000,
  });

  const presentation = await handleKgSelectionTurn(deps, {
    chatId,
    scope,
    turnId: "22222222-2222-4222-8222-222222222222",
    objectId: "REC-C01",
    locale: "zh-TW",
  });
  assert.equal(backendCalls, 0);
  assert.equal(presentation.outcome, "reset");
  assert.equal(presentation.status, "invalid_selection");
  assertValidCard(presentation);

  // Also ensure a missing session yields a card, not an exception.
  const missing = await handleKgSelectionTurn(depsWith(backend), {
    chatId: "bbbbbbbb-1111-4111-8111-bbbbbbbbbbbb",
    scope,
    turnId: "11111111-1111-4111-8111-111111111111",
    objectId: "REC-C01",
    locale: "zh-TW",
  });
  assert.equal(missing.outcome, "reset");
  assertValidCard(missing);
});

test("missing backend degrades without throwing", async () => {
  const presentation = await handleAskKgTurn(depsWith(null), {
    chatId,
    scope,
    question: "問題",
    locale: "zh-TW",
  });
  assert.equal(presentation.outcome, "degraded");
  assert.equal(presentation.status, "unavailable");
  assertValidCard(presentation);
});

// Keep saveSession import exercised for session write failures in future stores.
void saveSession;
