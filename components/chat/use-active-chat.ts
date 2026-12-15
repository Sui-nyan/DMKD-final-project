"use client";

import { useSyncExternalStore } from "react";

import {
  ACTIVE_CHAT_EVENT,
  getActiveChatId,
  setActiveChatId,
} from "./chat-persistence";

function subscribe(onChange: () => void) {
  if (typeof window === "undefined") {
    return () => {};
  }
  window.addEventListener(ACTIVE_CHAT_EVENT, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(ACTIVE_CHAT_EVENT, onChange);
    window.removeEventListener("storage", onChange);
  };
}

function getClientSnapshot() {
  return getActiveChatId();
}

function getServerSnapshot() {
  return null;
}

/** Tab-scoped conversation id shared by chat, homepage tour links, and tours. */
export function useActiveChatId(): string | null {
  return useSyncExternalStore(subscribe, getClientSnapshot, getServerSnapshot);
}

export function rememberActiveChat(chatId: string) {
  setActiveChatId(chatId);
}
