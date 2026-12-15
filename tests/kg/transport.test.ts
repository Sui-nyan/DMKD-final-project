import assert from "node:assert/strict";
import test from "node:test";

import { HttpKgBackend, checkKgHealth } from "@/lib/kg/client";
import { KgError } from "@/lib/kg/errors";
import type { KgChatRequest } from "@/lib/kg/port";
import { readFixture } from "./helpers";

const baseRequest: KgChatRequest = {
  question: "接待廳的櫃子尺寸是多少？",
  houseId: "HOUSE-A",
  sceneId: "A-SC01",
  objectId: null,
  conversationId: null,
  mode: "showroom",
  useLlm: true,
};

test("HttpKgBackend sends the contract POST with no Origin and no retry", async () => {
  const calls: Array<{ url: string; init: RequestInit | undefined }> = [];
  const logs: Array<Record<string, unknown>> = [];
  const fetchImpl: typeof fetch = async (input, init) => {
    calls.push({ url: String(input), init });
    return new Response(JSON.stringify(readFixture("answered")), {
      status: 200,
      headers: { "content-type": "application/json" },
    });
  };

  const backend = new HttpKgBackend({
    baseUrl: "http://kg:8765",
    timeoutMs: 1000,
    fetchImpl,
    logger: (entry) => logs.push(entry),
  });

  const result = await backend.chat(baseRequest, { requestId: "req-1" });
  assert.equal(result.status, "answered");
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, "http://kg:8765/api/rag/chat");

  const init = calls[0].init!;
  assert.equal(init.method, "POST");
  assert.equal(init.cache, "no-store");
  const headers = new Headers(init.headers);
  assert.equal(headers.get("content-type"), "application/json");
  assert.equal(headers.get("x-request-id"), "req-1");
  assert.equal(headers.get("origin"), null);

  assert.deepEqual(JSON.parse(String(init.body)), baseRequest);
  assert.equal(logs.length, 1);
  assert.equal(logs[0].requestId, "req-1");
  assert.equal(logs[0].status, 200);
  assert.equal("question" in logs[0], false);
  assert.equal(JSON.stringify(logs).includes(baseRequest.question), false);
});

test("timeout maps to unavailable without retrying", async () => {
  let fetchCount = 0;
  const fetchImpl: typeof fetch = (_input, init) => {
    fetchCount += 1;
    return new Promise((_resolve, reject) => {
      init?.signal?.addEventListener("abort", () =>
        reject(new DOMException("Aborted", "AbortError")),
      );
    });
  };
  const logs: Array<Record<string, unknown>> = [];
  const backend = new HttpKgBackend({
    baseUrl: "http://kg:8765",
    timeoutMs: 15,
    fetchImpl,
    logger: (entry) => logs.push(entry),
  });

  await assert.rejects(
    () => backend.chat(baseRequest),
    (error: unknown) =>
      error instanceof KgError &&
      error.code === "unavailable" &&
      error.retryable,
  );
  assert.equal(fetchCount, 1);
  assert.equal(logs[0].errorCode, "timeout");
});

test("stable Python error codes and 503 map to KgError", async () => {
  async function run(status: number, body: unknown) {
    const backend = new HttpKgBackend({
      baseUrl: "http://kg:8765",
      timeoutMs: 1000,
      logger: () => {},
      fetchImpl: async () =>
        new Response(JSON.stringify(body), {
          status,
          headers: { "content-type": "application/json" },
        }),
    });
    return backend.chat(baseRequest);
  }

  await assert.rejects(
    () => run(400, { code: "conversation_expired", error: "expired" }),
    (error: unknown) =>
      error instanceof KgError && error.code === "conversation_expired",
  );
  await assert.rejects(
    () => run(400, { code: "conversation_scope_mismatch", error: "scope" }),
    (error: unknown) =>
      error instanceof KgError && error.code === "conversation_scope_mismatch",
  );
  await assert.rejects(
    () => run(400, { code: "invalid_scope", error: "scope" }),
    (error: unknown) =>
      error instanceof KgError && error.code === "invalid_scope",
  );
  await assert.rejects(
    () => run(400, { code: "cross_house_reference", error: "cross" }),
    (error: unknown) =>
      error instanceof KgError && error.code === "cross_house_reference",
  );
  await assert.rejects(
    () => run(400, { code: "invalid_selection", error: "selection" }),
    (error: unknown) =>
      error instanceof KgError && error.code === "invalid_selection",
  );
  await assert.rejects(
    () => run(400, { error: "unstructured legacy message" }),
    (error: unknown) =>
      error instanceof KgError && error.code === "invalid_request",
  );
  await assert.rejects(
    () => run(503, { error: "RAG unavailable" }),
    (error: unknown) =>
      error instanceof KgError &&
      error.code === "unavailable" &&
      error.retryable,
  );
});

test("success schema failure or invalid JSON is contract_mismatch", async () => {
  const backendBadJson = new HttpKgBackend({
    baseUrl: "http://kg:8765",
    timeoutMs: 1000,
    logger: () => {},
    fetchImpl: async () => new Response("not-json", { status: 200 }),
  });
  await assert.rejects(
    () => backendBadJson.chat(baseRequest),
    (error: unknown) =>
      error instanceof KgError && error.code === "contract_mismatch",
  );

  const backendBadStatus = new HttpKgBackend({
    baseUrl: "http://kg:8765",
    timeoutMs: 1000,
    logger: () => {},
    fetchImpl: async () =>
      new Response(JSON.stringify({ status: "unknown_status", message: "x" }), {
        status: 200,
      }),
  });
  await assert.rejects(
    () => backendBadStatus.chat(baseRequest),
    (error: unknown) =>
      error instanceof KgError && error.code === "contract_mismatch",
  );
});

test("checkKgHealth uses GET /api/health", async () => {
  let requested = "";
  const result = await checkKgHealth("http://kg:8765", {
    fetchImpl: async (input, init) => {
      requested = String(input);
      assert.equal(init?.method, "GET");
      return new Response("{}", { status: 200 });
    },
  });
  assert.equal(requested, "http://kg:8765/api/health");
  assert.equal(result.ok, true);
  assert.equal(result.status, 200);
});
