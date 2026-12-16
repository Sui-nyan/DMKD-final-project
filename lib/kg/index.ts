import { env } from "@/lib/env";

import { HttpKgBackend } from "./client";
import type { KgFlowDeps } from "./flow";
import type { KgBackend, Translator } from "./port";
import { ChatLocker, MemoryKgSessionStore, type KgSessionStore } from "./sessions";
import type { PublicationMode } from "./showrooms";
import { createGeminiTranslator } from "./translate";

let sessionStore: KgSessionStore | undefined;
let chatLocker: ChatLocker | undefined;
let backend: KgBackend | undefined;
let translator: Translator | undefined;

export function getKgSessionStore(): KgSessionStore {
  if (!sessionStore) {
    sessionStore = new MemoryKgSessionStore();
  }
  return sessionStore;
}

export function getChatLocker(): ChatLocker {
  if (!chatLocker) {
    chatLocker = new ChatLocker();
  }
  return chatLocker;
}

export function getKgBackend(): KgBackend | null {
  if (env.KG_PROVIDER !== "service" || !env.KG_SERVICE_URL) {
    return null;
  }
  if (!backend) {
    backend = new HttpKgBackend({
      baseUrl: env.KG_SERVICE_URL,
      timeoutMs: env.KG_TIMEOUT_MS,
    });
  }
  return backend;
}

export function getKgTranslator(): Translator {
  if (!translator) {
    translator = createGeminiTranslator();
  }
  return translator;
}

export function getKgPublicationMode(): PublicationMode {
  return env.KG_MODE_DEFAULT;
}

export function createKgFlowDeps(): KgFlowDeps {
  return {
    backend: getKgBackend(),
    translator: getKgTranslator(),
    store: getKgSessionStore(),
    locker: getChatLocker(),
    publicationMode: getKgPublicationMode(),
  };
}
