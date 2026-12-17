import { randomUUID } from "node:crypto";

import { KgError, isPythonErrorCode } from "./errors";
import type { KgBackend, KgChatRequest } from "./port";
import { rawKgResponseSchema, type RawKgResponse } from "./schemas";

export type KgLogEntry = {
  requestId: string;
  status: number;
  latencyMs: number;
  houseId?: string;
  sceneId?: string | null;
  kgStatus?: string;
  errorCode?: string;
};

export type KgLogger = (entry: KgLogEntry) => void;

const defaultLogger: KgLogger = (entry) => {
  const degraded =
    entry.kgStatus === "service_unavailable" ||
    entry.kgStatus === "processing_error";
  const level = entry.errorCode || degraded ? "warn" : "info";
  // Metadata only: never log question text, answers, claim values or keys.
  console[level]("[kg] request", entry);
};

export type HttpKgBackendOptions = {
  baseUrl: string;
  timeoutMs: number;
  fetchImpl?: typeof fetch;
  logger?: KgLogger;
};

async function readErrorBody(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return undefined;
  }
}

function mapHttpError(status: number, body: unknown): KgError {
  if (status === 503) {
    return new KgError("unavailable", { retryable: true });
  }

  if (body && typeof body === "object" && "code" in body) {
    const code = (body as { code?: unknown }).code;
    if (isPythonErrorCode(code)) {
      return new KgError(code, { retryable: false });
    }
  }

  if (status >= 500) {
    return new KgError("unavailable", { retryable: true });
  }

  return new KgError("invalid_request", { retryable: false });
}

/**
 * Server-side HTTP client for the private Python KG answer backend. Stateful
 * and model-costing, so it never retries POST /api/rag/chat automatically.
 */
export class HttpKgBackend implements KgBackend {
  private readonly baseUrl: string;
  private readonly timeoutMs: number;
  private readonly fetchImpl: typeof fetch;
  private readonly logger: KgLogger;

  constructor(options: HttpKgBackendOptions) {
    this.baseUrl = options.baseUrl;
    this.timeoutMs = options.timeoutMs;
    this.fetchImpl = options.fetchImpl ?? fetch;
    this.logger = options.logger ?? defaultLogger;
  }

  async chat(
    request: KgChatRequest,
    options?: { requestId?: string; signal?: AbortSignal },
  ): Promise<RawKgResponse> {
    const requestId = options?.requestId ?? randomUUID();
    const startedAt = Date.now();
    const url = new URL("/api/rag/chat", this.baseUrl);
    const controller = new AbortController();
    let timedOut = false;

    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, this.timeoutMs);

    const onExternalAbort = () => controller.abort();
    if (options?.signal) {
      if (options.signal.aborted) {
        controller.abort();
      } else {
        options.signal.addEventListener("abort", onExternalAbort, { once: true });
      }
    }

    const log = (status: number, errorCode?: string, kgStatus?: string) => {
      this.logger({
        requestId,
        status,
        latencyMs: Date.now() - startedAt,
        houseId: request.houseId,
        sceneId: request.sceneId,
        ...(kgStatus ? { kgStatus } : {}),
        ...(errorCode ? { errorCode } : {}),
      });
    };

    try {
      let response: Response;
      try {
        response = await this.fetchImpl(url, {
          method: "POST",
          headers: {
            "content-type": "application/json",
            "x-request-id": requestId,
          },
          body: JSON.stringify({
            question: request.question,
            houseId: request.houseId,
            sceneId: request.sceneId,
            objectId: request.objectId,
            conversationId: request.conversationId,
            mode: request.mode,
            useLlm: request.useLlm,
          }),
          cache: "no-store",
          signal: controller.signal,
        });
      } catch (error) {
        const code = "unavailable";
        log(0, timedOut ? "timeout" : code);
        throw new KgError(code, {
          retryable: true,
          message: timedOut ? "kg_timeout" : "kg_network_error",
          cause: error,
        });
      }

      if (!response.ok) {
        const body = await readErrorBody(response);
        const mapped = mapHttpError(response.status, body);
        log(response.status, mapped.code);
        throw mapped;
      }

      let payload: unknown;
      try {
        payload = await response.json();
      } catch (error) {
        log(response.status, "contract_mismatch");
        throw new KgError("contract_mismatch", {
          retryable: false,
          cause: error,
        });
      }

      const parsed = rawKgResponseSchema.safeParse(payload);
      if (!parsed.success) {
        log(response.status, "contract_mismatch");
        throw new KgError("contract_mismatch", {
          retryable: false,
          cause: parsed.error,
        });
      }

      log(response.status, undefined, parsed.data.status);
      return parsed.data;
    } finally {
      clearTimeout(timer);
      options?.signal?.removeEventListener("abort", onExternalAbort);
    }
  }
}

export async function checkKgHealth(
  baseUrl: string,
  options?: { fetchImpl?: typeof fetch; timeoutMs?: number; signal?: AbortSignal },
): Promise<{ ok: boolean; status?: number }> {
  const fetchImpl = options?.fetchImpl ?? fetch;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), options?.timeoutMs ?? 5_000);
  const onExternalAbort = () => controller.abort();
  if (options?.signal) {
    if (options.signal.aborted) {
      controller.abort();
    } else {
      options.signal.addEventListener("abort", onExternalAbort, { once: true });
    }
  }

  try {
    const response = await fetchImpl(new URL("/api/health", baseUrl), {
      method: "GET",
      cache: "no-store",
      signal: controller.signal,
    });
    return { ok: response.ok, status: response.status };
  } catch {
    return { ok: false };
  } finally {
    clearTimeout(timer);
    options?.signal?.removeEventListener("abort", onExternalAbort);
  }
}
