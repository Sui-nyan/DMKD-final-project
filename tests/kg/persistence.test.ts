import assert from "node:assert/strict";
import test from "node:test";
import type { UIMessage } from "ai";

import {
  CHAT_STORAGE_VERSION,
  chatMessagesStorageKey,
  clearChatMessages,
  createChatId,
  getActiveChatId,
  isValidChatId,
  loadChatMessages,
  readInitialChatMessages,
  saveChatMessages,
  setActiveChatId,
} from "@/components/chat/chat-persistence";
import { makePresentation } from "./helpers";

class MemoryStorage implements Storage {
  private readonly map = new Map<string, string>();

  get length() {
    return this.map.size;
  }

  clear() {
    this.map.clear();
  }

  getItem(key: string) {
    return this.map.get(key) ?? null;
  }

  key(index: number) {
    return [...this.map.keys()][index] ?? null;
  }

  removeItem(key: string) {
    this.map.delete(key);
  }

  setItem(key: string, value: string) {
    this.map.set(key, value);
  }
}

test("sessionStorage persistence is keyed by version + chatId and restores UI messages", () => {
  const storage = new MemoryStorage();
  const chatId = "11111111-1111-4111-8111-111111111111";
  const presentation = makePresentation({
    selectionTurnId: "22222222-2222-4222-8222-222222222222",
    candidates: [
      {
        objectId: "REC-C01",
        label: "櫃子 A",
        anchor: "左側",
        sceneIds: ["A-SC01"],
      },
    ],
  });
  const messages: UIMessage[] = [
    {
      id: "u1",
      role: "user",
      parts: [{ type: "text", text: "上櫃尺寸？" }],
    },
    {
      id: "a1",
      role: "assistant",
      parts: [{ type: "data-kg-result", data: presentation }],
    },
  ];

  saveChatMessages(chatId, messages, storage);
  assert.equal(
    chatMessagesStorageKey(chatId),
    `homematch:chat-messages:v${CHAT_STORAGE_VERSION}:${chatId}`,
  );
  const stored = JSON.parse(
    storage.getItem(chatMessagesStorageKey(chatId))!,
  );
  assert.equal(stored.version, CHAT_STORAGE_VERSION);

  const restored = loadChatMessages(chatId, storage);
  assert.deepEqual(restored, messages);
});

test("invalid or outdated storage payloads are ignored", () => {
  const cache = new MemoryStorage();
  const chatId = "11111111-1111-4111-8111-111111111111";
  cache.setItem(chatMessagesStorageKey(chatId), "not-json");
  assert.deepEqual(loadChatMessages(chatId, cache), []);

  cache.setItem(
    chatMessagesStorageKey(chatId),
    JSON.stringify({ version: 99, messages: [{ id: "x" }] }),
  );
  assert.deepEqual(loadChatMessages(chatId, cache), []);

  cache.setItem(
    chatMessagesStorageKey(chatId),
    JSON.stringify({
      version: CHAT_STORAGE_VERSION,
      messages: [
        { id: "bad" },
        { id: "ok", role: "user", parts: [{ type: "text", text: "hi" }] },
      ],
    }),
  );
  assert.equal(loadChatMessages(chatId, cache).length, 1);
});

test("readInitialChatMessages caps replay at 40 messages and clear removes storage", () => {
  const cache = new MemoryStorage();
  const chatId = "11111111-1111-4111-8111-111111111111";
  const messages: UIMessage[] = Array.from({ length: 45 }, (_, index) => ({
    id: `m-${index}`,
    role: "user",
    parts: [{ type: "text", text: `message ${index}` }],
  }));
  saveChatMessages(chatId, messages, cache);
  const initial = readInitialChatMessages(chatId, cache);
  assert.equal(initial.length, 40);
  assert.equal(initial[0].id, "m-5");

  clearChatMessages(chatId, cache);
  assert.equal(cache.getItem(chatMessagesStorageKey(chatId)), null);
});

test("new conversation rotates to a distinct valid opaque chat id", () => {
  const first = createChatId();
  const second = createChatId();
  assert.notEqual(first, second);
  assert.equal(isValidChatId(first), true);
  assert.equal(isValidChatId(second), true);
  assert.equal(isValidChatId("not-a-uuid"), false);
  assert.equal(isValidChatId(null), false);
});

test("active conversation id survives navigation and rejects invalid ids", () => {
  const cache = new MemoryStorage();
  const chatId = createChatId();
  assert.equal(getActiveChatId(cache), null);

  setActiveChatId(chatId, cache);
  assert.equal(getActiveChatId(cache), chatId);

  setActiveChatId("not-a-uuid", cache);
  assert.equal(getActiveChatId(cache), chatId);
});

test("tour links can request an open chat drawer", async () => {
  const { buildTourUrl } = await import("@/lib/kg/showrooms");
  const chatId = createChatId();
  const url = new URL(
    buildTourUrl({ tour: "house-b", chatId, chatOpen: true }),
    "http://localhost",
  );
  assert.equal(url.searchParams.get("chat"), chatId);
  assert.equal(url.searchParams.get("chatOpen"), "1");
});

test("chatId and scope survive /chat <-> /tour links", async () => {
  const { buildChatUrl, buildTourUrl } = await import("@/lib/kg/showrooms");
  const chatId = createChatId();
  const tourUrl = buildTourUrl({
    tour: "house-a",
    chatId,
    scene: "A-SC01",
  });
  const tour = new URL(tourUrl, "http://localhost");
  assert.equal(tour.pathname, "/tour/house-a");
  assert.equal(tour.searchParams.get("chat"), chatId);
  assert.equal(tour.searchParams.get("scene"), "A-SC01");

  const chatUrl = buildChatUrl({
    chatId: tour.searchParams.get("chat") ?? undefined,
    tour: "house-a",
    scene: tour.searchParams.get("scene") ?? undefined,
  });
  const chat = new URL(chatUrl, "http://localhost");
  assert.equal(chat.pathname, "/chat");
  assert.equal(chat.searchParams.get("chat"), chatId);
  assert.equal(chat.searchParams.get("tour"), "house-a");
  assert.equal(chat.searchParams.get("scene"), "A-SC01");
});
