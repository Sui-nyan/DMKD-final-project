import type { UIMessage } from "ai";

import { chatIdSchema } from "@/lib/kg/schemas";

export const CHAT_STORAGE_VERSION = 1;
export const ACTIVE_CHAT_STORAGE_KEY = "homematch:active-chat:v1";
export const ACTIVE_CHAT_EVENT = "homematch:active-chat-change";

export function chatMessagesStorageKey(chatId: string): string {
  return `homematch:chat-messages:v${CHAT_STORAGE_VERSION}:${chatId}`;
}

export function getActiveChatId(
  storage: Storage | undefined = getSessionStorage(),
): string | null {
  if (!storage) {
    return null;
  }
  try {
    const value = storage.getItem(ACTIVE_CHAT_STORAGE_KEY);
    return isValidChatId(value) ? value : null;
  } catch {
    return null;
  }
}

export function setActiveChatId(
  chatId: string,
  storage: Storage | undefined = getSessionStorage(),
): void {
  if (!isValidChatId(chatId)) {
    return;
  }
  try {
    storage?.setItem(ACTIVE_CHAT_STORAGE_KEY, chatId);
  } catch {
    // Storage may be unavailable; in-memory callers still receive the new id.
  }
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(ACTIVE_CHAT_EVENT));
  }
}

export function createChatId(): string {
  return globalThis.crypto.randomUUID();
}

export function isValidChatId(value: string | null | undefined): value is string {
  return Boolean(value && chatIdSchema.safeParse(value).success);
}

export function getSessionStorage(): Storage | undefined {
  if (typeof window === "undefined") {
    return undefined;
  }
  try {
    return window.sessionStorage;
  } catch {
    return undefined;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isMessageLike(value: unknown): value is UIMessage {
  if (!isRecord(value)) {
    return false;
  }
  if (typeof value.id !== "string") {
    return false;
  }
  if (value.role !== "user" && value.role !== "assistant") {
    return false;
  }
  return Array.isArray(value.parts);
}

export function loadChatMessages(
  chatId: string,
  storage: Storage | undefined = getSessionStorage(),
): UIMessage[] {
  if (!storage) {
    return [];
  }
  try {
    const raw = storage.getItem(chatMessagesStorageKey(chatId));
    if (!raw) {
      return [];
    }
    const parsed: unknown = JSON.parse(raw);
    if (!isRecord(parsed)) {
      return [];
    }
    if (parsed.version !== CHAT_STORAGE_VERSION) {
      return [];
    }
    if (!Array.isArray(parsed.messages)) {
      return [];
    }
    return parsed.messages.filter(isMessageLike);
  } catch {
    return [];
  }
}

export function saveChatMessages(
  chatId: string,
  messages: UIMessage[],
  storage: Storage | undefined = getSessionStorage(),
): void {
  if (!storage) {
    return;
  }
  try {
    storage.setItem(
      chatMessagesStorageKey(chatId),
      JSON.stringify({
        version: CHAT_STORAGE_VERSION,
        messages,
      }),
    );
  } catch {
    // Storage may be unavailable or full; chat still works in memory.
  }
}

export function clearChatMessages(
  chatId: string,
  storage: Storage | undefined = getSessionStorage(),
): void {
  if (!storage) {
    return;
  }
  try {
    storage.removeItem(chatMessagesStorageKey(chatId));
  } catch {
    // Ignore storage access failures.
  }
}

export function readInitialChatMessages(
  chatId: string,
  storage?: Storage,
): UIMessage[] {
  const messages = loadChatMessages(chatId, storage);
  if (messages.length === 0) {
    return [];
  }
  // Only the tail of the transcript is replayed to the API (max 40 messages).
  return messages.slice(-40);
}
