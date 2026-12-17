import type { HouseId, PublicationMode, TourSlug } from "./showrooms";

export type PendingSelection = {
  /** Server-generated UUID for this clarification. */
  turnId: string;
  /** Exact zh-TW question sent to Python. */
  question: string;
  /** Candidate object ids returned by Python. */
  objectIds: string[];
  useLlm?: boolean;
  sceneId?: string;
};

export type KgChatSession = {
  chatId: string;
  pythonConversationId?: string;
  tourSlug: TourSlug;
  houseId: HouseId;
  sceneId?: string;
  publicationMode: PublicationMode;
  lastQuestion?: string;
  pending?: PendingSelection;
  updatedAt: number;
};

export type KgScopeBinding = {
  tourSlug: TourSlug;
  houseId: HouseId;
  sceneId?: string;
  publicationMode: PublicationMode;
};

export interface KgSessionStore {
  get(chatId: string): Promise<KgChatSession | undefined>;
  set(session: KgChatSession): Promise<void>;
  delete(chatId: string): Promise<void>;
}

export const KG_SESSION_TTL_MS = 30 * 60 * 1000;
export const KG_SESSION_MAX_ENTRIES = 500;

function cloneSession(session: KgChatSession): KgChatSession {
  return {
    ...session,
    pending: session.pending
      ? { ...session.pending, objectIds: [...session.pending.objectIds] }
      : undefined,
  };
}

/**
 * In-memory, single-process session store for v1. It keeps only Python
 * pointers and pending candidate state; visible UI messages live in
 * sessionStorage. SQLite can later implement the same KgSessionStore interface.
 */
export class MemoryKgSessionStore implements KgSessionStore {
  private readonly entries = new Map<string, KgChatSession>();
  private readonly ttlMs: number;
  private readonly maxEntries: number;
  private readonly now: () => number;

  constructor(options?: {
    ttlMs?: number;
    maxEntries?: number;
    now?: () => number;
  }) {
    this.ttlMs = options?.ttlMs ?? KG_SESSION_TTL_MS;
    this.maxEntries = options?.maxEntries ?? KG_SESSION_MAX_ENTRIES;
    this.now = options?.now ?? Date.now;
  }

  private evictExpired(stamp: number) {
    for (const [chatId, session] of this.entries) {
      if (stamp - session.updatedAt > this.ttlMs) {
        this.entries.delete(chatId);
      }
    }
  }

  private evictOldest() {
    let oldestKey: string | undefined;
    let oldestUpdatedAt = Number.POSITIVE_INFINITY;
    for (const [chatId, session] of this.entries) {
      if (session.updatedAt < oldestUpdatedAt) {
        oldestKey = chatId;
        oldestUpdatedAt = session.updatedAt;
      }
    }
    if (oldestKey !== undefined) {
      this.entries.delete(oldestKey);
    }
  }

  async get(chatId: string): Promise<KgChatSession | undefined> {
    const stamp = this.now();
    this.evictExpired(stamp);
    const session = this.entries.get(chatId);
    if (!session) {
      return undefined;
    }
    if (stamp - session.updatedAt > this.ttlMs) {
      this.entries.delete(chatId);
      return undefined;
    }
    return cloneSession(session);
  }

  async set(session: KgChatSession): Promise<void> {
    const stamp = this.now();
    this.evictExpired(stamp);
    if (!this.entries.has(session.chatId) && this.entries.size >= this.maxEntries) {
      this.evictOldest();
    }
    this.entries.set(session.chatId, cloneSession(session));
  }

  async delete(chatId: string): Promise<void> {
    this.entries.delete(chatId);
  }

  size(): number {
    this.evictExpired(this.now());
    return this.entries.size;
  }
}

/**
 * Promise queue keyed by chatId so parallel turns or double-clicks cannot race
 * Python pointer and pending-selection updates for the same conversation.
 */
export class ChatLocker {
  private readonly queues = new Map<string, Promise<void>>();

  run<T>(chatId: string, task: () => Promise<T>): Promise<T> {
    const previous = this.queues.get(chatId) ?? Promise.resolve();
    let release!: () => void;
    const current = new Promise<void>((resolve) => {
      release = resolve;
    });
    const tail = previous.then(() => current);
    this.queues.set(chatId, tail);

    return previous
      .then(task)
      .finally(() => {
        release();
        if (this.queues.get(chatId) === tail) {
          this.queues.delete(chatId);
        }
      });
  }
}

export function sameScopeBinding(
  session: Pick<KgChatSession, "tourSlug" | "houseId" | "sceneId" | "publicationMode">,
  scope: KgScopeBinding,
): boolean {
  return (
    session.tourSlug === scope.tourSlug &&
    session.houseId === scope.houseId &&
    (session.sceneId ?? undefined) === (scope.sceneId ?? undefined) &&
    session.publicationMode === scope.publicationMode
  );
}

/**
 * Load or create a session and bind it to the resolved scope. Any house, scene
 * or publication-mode change clears the Python pointer, last question and
 * pending selection while leaving the visible transcript to the browser.
 */
export async function ensureSessionForScope(
  store: KgSessionStore,
  chatId: string,
  scope: KgScopeBinding,
  now: () => number = Date.now,
): Promise<KgChatSession> {
  const existing = await store.get(chatId);
  const stamp = now();

  if (!existing) {
    const session: KgChatSession = {
      chatId,
      tourSlug: scope.tourSlug,
      houseId: scope.houseId,
      sceneId: scope.sceneId,
      publicationMode: scope.publicationMode,
      updatedAt: stamp,
    };
    await store.set(session);
    return cloneSession(session);
  }

  const next: KgChatSession = sameScopeBinding(existing, scope)
    ? { ...existing, updatedAt: stamp }
    : {
        chatId,
        tourSlug: scope.tourSlug,
        houseId: scope.houseId,
        sceneId: scope.sceneId,
        publicationMode: scope.publicationMode,
        updatedAt: stamp,
      };

  await store.set(next);
  return cloneSession(next);
}

export async function saveSession(
  store: KgSessionStore,
  session: KgChatSession,
  now: () => number = Date.now,
): Promise<void> {
  await store.set({ ...session, updatedAt: now() });
}
