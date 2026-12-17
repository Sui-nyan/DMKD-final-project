import assert from "node:assert/strict";
import test from "node:test";

import { KgError } from "@/lib/kg/errors";
import {
  handleAskKgTurn,
  handleKgSelectionTurn,
  type KgFlowDeps,
  type KgScope,
} from "@/lib/kg/flow";
import type { KgBackend, KgChatRequest } from "@/lib/kg/port";
import type { RawKgResponse } from "@/lib/kg/schemas";
import {
  ChatLocker,
  MemoryKgSessionStore,
  ensureSessionForScope,
  saveSession,
  type KgChatSession,
} from "@/lib/kg/sessions";
import { fakeTranslator, readFixture } from "./helpers";

const now = () => 1_000_000;
const chatId = "aaaaaaaa-1111-4111-8111-aaaaaaaaaaaa";
const turnOne = "11111111-1111-4111-8111-111111111111";
const turnTwo = "22222222-2222-4222-8222-222222222222";
const generatedTurnOne = "44444444-4444-4444-8444-444444444444";
const generatedTurnTwo = "55555555-5555-4555-8555-555555555555";
const scopeA: KgScope = {
  tourSlug: "house-a",
  houseId: "HOUSE-A",
  sceneId: "A-SC01",
  publicationMode: "showroom",
};

function makeSession(overrides: Partial<KgChatSession> = {}): KgChatSession {
  return {
    chatId,
    pythonConversationId: "33333333-3333-4333-8333-333333333333",
    tourSlug: "house-a",
    houseId: "HOUSE-A",
    sceneId: "A-SC01",
    publicationMode: "showroom",
    lastQuestion: "上櫃尺寸？",
    pending: {
      turnId: turnOne,
      question: "上櫃的尺寸是多少？",
      objectIds: ["REC-C01", "REC-C02", "REC-C03"],
      sceneId: "A-SC01",
    },
    updatedAt: now(),
    ...overrides,
  };
}

function createBackend(
  handler: (
    request: KgChatRequest,
    requestId?: string,
  ) => Promise<RawKgResponse> | RawKgResponse,
) {
  const requests: Array<{ request: KgChatRequest; requestId?: string }> = [];
  const backend: KgBackend = {
    async chat(request, options) {
      requests.push({ request, requestId: options?.requestId });
      return handler(request, options?.requestId);
    },
  };
  return { backend, requests };
}

function createDeps(
  backend: KgBackend,
  store = new MemoryKgSessionStore(),
  overrides: Partial<KgFlowDeps> = {},
): KgFlowDeps {
  let counter = 0;
  return {
    backend,
    translator: fakeTranslator(({ text }) => text),
    store,
    locker: new ChatLocker(),
    publicationMode: "showroom",
    now,
    newRequestId: () => "req-test",
    newTurnId: () => {
      counter += 1;
      return counter === 1 ? generatedTurnOne : generatedTurnTwo;
    },
    ...overrides,
  };
}

test("MemoryKgSessionStore evicts expired entries on read and cleanup", async () => {
  let clock = 1000;
  const store = new MemoryKgSessionStore({
    ttlMs: 100,
    maxEntries: 10,
    now: () => clock,
  });
  const session = makeSession({ chatId: "chat-1", updatedAt: 1000 });
  await store.set(session);

  clock = 1050;
  assert.ok(await store.get("chat-1"));

  clock = 1200;
  assert.equal(await store.get("chat-1"), undefined);
  assert.equal(store.size(), 0);
});

test("MemoryKgSessionStore caps entries and evicts the oldest", async () => {
  const store = new MemoryKgSessionStore({
    ttlMs: 100_000,
    maxEntries: 2,
    now: () => 0,
  });
  await store.set(makeSession({ chatId: "one", updatedAt: 1 }));
  await store.set(makeSession({ chatId: "two", updatedAt: 2 }));
  await store.set(makeSession({ chatId: "three", updatedAt: 3 }));

  assert.equal(store.size(), 2);
  assert.equal(await store.get("one"), undefined);
  assert.ok(await store.get("two"));
  assert.ok(await store.get("three"));
});

test("scope change resets Python pointer, lastQuestion and pending", async () => {
  let clock = 500;
  const store = new MemoryKgSessionStore({ now: () => clock });
  const scope = {
    tourSlug: "house-a" as const,
    houseId: "HOUSE-A" as const,
    sceneId: "A-SC01",
    publicationMode: "showroom" as const,
  };

  const created = await ensureSessionForScope(
    store,
    chatId,
    scope,
    () => clock,
  );
  assert.equal(created.pythonConversationId, undefined);

  await saveSession(
    store,
    {
      ...created,
      pythonConversationId: "33333333-3333-4333-8333-333333333333",
      lastQuestion: "q",
      pending: {
        turnId: turnOne,
        question: "q",
        objectIds: ["REC-C01"],
        sceneId: "A-SC01",
      },
    },
    () => clock,
  );

  const same = await ensureSessionForScope(
    store,
    chatId,
    scope,
    () => clock,
  );
  assert.equal(same.pythonConversationId, "33333333-3333-4333-8333-333333333333");
  assert.ok(same.pending);

  clock = 600;
  const changed = await ensureSessionForScope(
    store,
    chatId,
    { ...scope, sceneId: "A-SC02" },
    () => clock,
  );
  assert.equal(changed.pythonConversationId, undefined);
  assert.equal(changed.pending, undefined);
  assert.equal(changed.lastQuestion, undefined);
  assert.equal(changed.sceneId, "A-SC02");
  assert.equal(changed.updatedAt, 600);
});

test("ChatLocker serializes work per chatId", async () => {
  const locker = new ChatLocker();
  const order: string[] = [];

  const first = locker.run("chat-a", async () => {
    order.push("a1-start");
    await new Promise((resolve) => setTimeout(resolve, 20));
    order.push("a1-end");
  });
  const second = locker.run("chat-a", async () => {
    order.push("a2-start");
  });
  const other = locker.run("chat-b", async () => {
    order.push("b-start");
  });

  await Promise.all([first, second, other]);
  assert.deepEqual(
    order.filter((event) => event.startsWith("a")),
    ["a1-start", "a1-end", "a2-start"],
  );
  assert.ok(order.includes("b-start"));
});

test("normal KG turn stores pointer and pending clarification, then clears pending", async () => {
  const store = new MemoryKgSessionStore({ now });
  const clarify = readFixture("clarify");
  const answered = readFixture("answered");
  const { backend, requests } = createBackend((request) =>
    request.question === "上櫃的尺寸是多少？" ? clarify : answered,
  );
  const deps = createDeps(backend, store, {
    translator: fakeTranslator(() => {
      throw new Error("zh-TW must not call translator");
    }),
  });

  const first = await handleAskKgTurn(deps, {
    chatId,
    scope: scopeA,
    question: "上櫃的尺寸是多少？",
    locale: "zh-TW",
    requestId: "req-1",
  });

  assert.equal(first.outcome, "clarify");
  assert.equal(first.selectionTurnId, generatedTurnOne);
  assert.equal(requests[0].request.question, "上櫃的尺寸是多少？");
  assert.equal(requests[0].request.houseId, "HOUSE-A");
  assert.equal(requests[0].request.sceneId, "A-SC01");
  assert.equal(requests[0].request.objectId, null);
  assert.equal(requests[0].request.mode, "showroom");
  assert.equal(requests[0].request.useLlm, true);

  const storedAfterClarify = await store.get(chatId);
  assert.equal(
    storedAfterClarify?.pythonConversationId,
    clarify.conversationId,
  );
  assert.equal(storedAfterClarify?.lastQuestion, "上櫃的尺寸是多少？");
  assert.equal(storedAfterClarify?.pending?.turnId, generatedTurnOne);
  assert.deepEqual(storedAfterClarify?.pending?.objectIds, [
    "REC-C01",
    "REC-C02",
    "REC-C03",
  ]);
  assert.equal(storedAfterClarify?.pending?.question, "上櫃的尺寸是多少？");

  const second = await handleAskKgTurn(deps, {
    chatId,
    scope: scopeA,
    question: "那收納呢？",
    locale: "zh-TW",
    requestId: "req-2",
  });

  assert.equal(second.outcome, "answer");
  assert.equal(second.selectionTurnId, undefined);
  assert.equal(
    requests[1].request.conversationId,
    clarify.conversationId,
  );

  const storedAfterAnswer = await store.get(chatId);
  assert.equal(
    storedAfterAnswer?.pythonConversationId,
    answered.conversationId,
  );
  assert.equal(storedAfterAnswer?.pending, undefined);
  assert.equal(storedAfterAnswer?.lastQuestion, "那收納呢？");
});

test("expired Python conversation clears pointer/pending and returns reset card", async () => {
  const store = new MemoryKgSessionStore({ now });
  await store.set(makeSession());
  const { backend } = createBackend(() => {
    throw new KgError("conversation_expired");
  });
  const deps = createDeps(backend, store);

  const presentation = await handleAskKgTurn(deps, {
    chatId,
    scope: scopeA,
    question: "再問一次",
    locale: "zh-TW",
  });

  assert.equal(presentation.outcome, "reset");
  assert.equal(presentation.status, "conversation_expired");
  const session = await store.get(chatId);
  assert.equal(session?.pythonConversationId, undefined);
  assert.equal(session?.pending, undefined);
  assert.equal(session?.lastQuestion, undefined);
  assert.equal(session?.sceneId, "A-SC01");
});

test("stale/wrong selection is rejected before Python", async () => {
  const store = new MemoryKgSessionStore({ now });
  await store.set(makeSession());
  const { backend, requests } = createBackend(() => readFixture("answered"));
  const deps = createDeps(backend, store);

  const wrongTurn = await handleKgSelectionTurn(deps, {
    chatId,
    scope: scopeA,
    turnId: turnTwo,
    objectId: "REC-C01",
    locale: "zh-TW",
  });
  assert.equal(wrongTurn.outcome, "reset");
  assert.equal(wrongTurn.status, "invalid_selection");
  assert.equal(requests.length, 0);
  assert.equal((await store.get(chatId))?.pending, undefined);

  await store.set(makeSession());
  const wrongObject = await handleKgSelectionTurn(deps, {
    chatId,
    scope: scopeA,
    turnId: turnOne,
    objectId: "B-S03-E05",
    locale: "zh-TW",
  });
  assert.equal(wrongObject.outcome, "reset");
  assert.equal(requests.length, 0);
  assert.equal((await store.get(chatId))?.pending, undefined);

  await store.set(makeSession());
  const wrongScope = await handleKgSelectionTurn(deps, {
    chatId,
    scope: {
      tourSlug: "house-b",
      houseId: "HOUSE-B",
      sceneId: "B-SC01",
      publicationMode: "showroom",
    },
    turnId: turnOne,
    objectId: "REC-C01",
    locale: "zh-TW",
  });
  assert.equal(wrongScope.outcome, "reset");
  assert.equal(requests.length, 0);
  assert.ok((await store.get(chatId))?.pending);
});

test("selection turn sends stored question/scope/object and double click never calls Python again", async () => {
  const store = new MemoryKgSessionStore({ now });
  await store.set(makeSession());
  const answered = readFixture("answered");
  const { backend, requests } = createBackend(() => answered);
  const deps = createDeps(backend, store);

  const result = await handleKgSelectionTurn(deps, {
    chatId,
    scope: scopeA,
    turnId: turnOne,
    objectId: "REC-C02",
    locale: "zh-TW",
    requestId: "req-sel",
  });

  assert.equal(result.outcome, "answer");
  assert.equal(requests.length, 1);
  assert.equal(requests[0].request.question, "上櫃的尺寸是多少？");
  assert.equal(requests[0].request.objectId, "REC-C02");
  assert.equal(requests[0].request.conversationId, "33333333-3333-4333-8333-333333333333");
  assert.equal(requests[0].request.houseId, "HOUSE-A");
  assert.equal(requests[0].request.sceneId, "A-SC01");
  assert.equal(requests[0].request.mode, "showroom");
  assert.equal(requests[0].request.useLlm, true);

  const session = await store.get(chatId);
  assert.equal(session?.pending, undefined);
  assert.equal(session?.pythonConversationId, answered.conversationId);

  const second = await handleKgSelectionTurn(deps, {
    chatId,
    scope: scopeA,
    turnId: turnOne,
    objectId: "REC-C02",
    locale: "zh-TW",
  });
  assert.equal(second.outcome, "reset");
  assert.equal(requests.length, 1);
});

test("selection that yields another clarification stores a new pending turn", async () => {
  const store = new MemoryKgSessionStore({ now });
  await store.set(makeSession());
  const clarify = readFixture("clarify");
  const { backend } = createBackend(() => clarify);
  const deps = createDeps(backend, store);

  const result = await handleKgSelectionTurn(deps, {
    chatId,
    scope: scopeA,
    turnId: turnOne,
    objectId: "REC-C01",
    locale: "zh-TW",
  });
  assert.equal(result.selectionTurnId, generatedTurnOne);
  assert.notEqual(result.selectionTurnId, turnOne);
  const session = await store.get(chatId);
  assert.equal(session?.pending?.turnId, result.selectionTurnId);
  assert.equal(session?.pending?.question, "上櫃的尺寸是多少？");
});

test("scope change resets the pointer before calling Python", async () => {
  const store = new MemoryKgSessionStore({ now });
  await store.set(makeSession());
  const { backend, requests } = createBackend(() => readFixture("answered"));
  const deps = createDeps(backend, store);

  await handleAskKgTurn(deps, {
    chatId,
    scope: { ...scopeA, sceneId: "A-SC02" },
    question: "客廳的沙發尺寸？",
    locale: "zh-TW",
  });

  assert.equal(requests[0].request.conversationId, null);
  assert.equal(requests[0].request.sceneId, "A-SC02");
  const session = await store.get(chatId);
  assert.equal(session?.sceneId, "A-SC02");
  assert.equal(session?.lastQuestion, "客廳的沙發尺寸？");
});

test("graph-only object selection retains the retrieval mode", async () => {
  const store = new MemoryKgSessionStore({ now });
  const { backend, requests } = createBackend((req) =>
    readFixture(req.objectId ? "answered" : "clarify"),
  );
  const deps = createDeps(backend, store);
  const first = await handleAskKgTurn(deps, {
    chatId, scope: scopeA, question: "上櫃在哪裡？尺寸多大？", locale: "zh-TW", useLlm: false,
  });
  assert.ok(first.selectionTurnId);
  await handleKgSelectionTurn(deps, {
    chatId, scope: scopeA, turnId: first.selectionTurnId,
    objectId: first.candidates[0].objectId, locale: "zh-TW",
  });
  assert.deepEqual(requests.map(({request}) => request.useLlm), [false, false]);
});
