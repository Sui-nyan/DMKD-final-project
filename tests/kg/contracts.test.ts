import assert from "node:assert/strict";
import test from "node:test";

import {
  isActionableClarification,
  normalizeKgResponse,
  presentationForKgError,
  statusToOutcome,
} from "@/lib/kg/normalize";
import { KgError } from "@/lib/kg/errors";
import {
  kgPresentationSchema,
  rawKgResponseSchema,
} from "@/lib/kg/schemas";
import { fixtureFiles, readFixtureRaw } from "./helpers";

const defaultScope = {
  tourSlug: "house-a" as const,
  houseId: "HOUSE-A" as const,
  sceneId: "A-SC01",
  publicationMode: "showroom" as const,
};

const houseBScope = {
  tourSlug: "house-b" as const,
  houseId: "HOUSE-B" as const,
  sceneId: "B-SC04",
  publicationMode: "showroom" as const,
};

test("every fixture status parses and normalizes to the presentation schema", () => {
  const files = fixtureFiles();
  assert.ok(files.length >= 19);
  const statuses = new Set<string>();

  for (const file of files) {
    const raw = readFixtureRaw(file);
    const parsed = rawKgResponseSchema.safeParse(raw);
    assert.equal(parsed.success, true, `${file} must parse`);
    if (!parsed.success) {
      continue;
    }
    statuses.add(parsed.data.status);

    const scope =
      parsed.data.houseId === "HOUSE-B" ? houseBScope : defaultScope;
    const presentation = normalizeKgResponse(parsed.data, {
      ...scope,
      selectionTurnId: "99999999-9999-4999-8999-999999999999",
    });
    const validated = kgPresentationSchema.safeParse(presentation);
    assert.equal(validated.success, true, `${file} presentation must parse`);
  }

  for (const status of [
    "answered",
    "clarify",
    "clarify_question",
    "clarify_scope",
    "clarify_understanding",
    "not_found",
    "insufficient_evidence",
    "scene_navigation",
    "navigation_clarify",
    "object_not_visible",
    "needs_product_model",
    "not_applicable",
    "scenario_answer",
    "scenario_list",
    "aggregation_blocked",
    "house_target_unknown",
    "service_unavailable",
    "processing_error",
  ]) {
    assert.equal(statuses.has(status), true, `missing fixture status ${status}`);
  }
});

test("missing, retyped or unknown consumed fields fail the schema", () => {
  const base = readFixtureRaw("answered.json") as Record<string, unknown>;

  const withoutMessage = { ...base };
  delete withoutMessage.message;
  assert.equal(rawKgResponseSchema.safeParse(withoutMessage).success, false);

  assert.equal(
    rawKgResponseSchema.safeParse({ ...base, message: 42 }).success,
    false,
  );
  assert.equal(
    rawKgResponseSchema.safeParse({ ...base, status: "mystery_status" })
      .success,
    false,
  );
  assert.equal(
    rawKgResponseSchema.safeParse({
      ...base,
      citations: [{ id: "C1", kind: "unknown-kind" }],
    }).success,
    false,
  );
  assert.equal(
    rawKgResponseSchema.safeParse({
      ...base,
      candidates: [
        {
          id: "X",
          label: "X",
          anchor: "X",
          houseId: "HOUSE-A",
          sceneIds: "not-an-array",
        },
      ],
    }).success,
    false,
  );
});

test("unknown fields and diagnostics are stripped and never forwarded", () => {
  const raw = rawKgResponseSchema.parse(readFixtureRaw("answered.json"));
  assert.equal("pipelineVersion" in raw, false);
  assert.equal("generation" in raw, false);
  assert.equal("evidenceTrace" in raw, false);
  assert.equal("queryUnderstanding" in raw, false);
  assert.equal("retrievalBackend" in raw, false);
  assert.equal("evidence" in raw.candidates[0], false);
  assert.equal("identityStatus" in raw.candidates[0], false);
  assert.equal("field" in raw.citations[0], false);
  assert.equal("recordedAt" in raw.citations[0], false);
  assert.equal("value" in raw.withheldFields[0], false);

  const presentation = normalizeKgResponse(raw, defaultScope);
  const serialized = JSON.stringify(presentation);
  assert.equal(serialized.includes("must-not-leak"), false);
  assert.equal(serialized.includes("secret"), false);

  // Cross-house candidate is dropped; candidate sceneIds are scoped.
  assert.deepEqual(
    presentation.candidates.map((candidate) => candidate.objectId),
    ["REC-FR01"],
  );
  assert.equal(
    presentation.withheldFields.some((item) => "value" in item),
    false,
  );
});

test("normalization filters routes to the registry and drops raw URLs", () => {
  const raw = rawKgResponseSchema.parse(readFixtureRaw("navigation.json"));
  const presentation = normalizeKgResponse(raw, defaultScope);
  assert.equal(presentation.outcome, "navigation");
  assert.deepEqual(presentation.routes, [
    { sceneId: "A-SC01", isCurrentScene: false },
  ]);
  assert.equal(JSON.stringify(presentation).includes("evil.example"), false);
  assert.equal(JSON.stringify(presentation).includes("label"), false);
});

test("status mapping and actionable selection rules", () => {
  assert.equal(statusToOutcome("answered"), "answer");
  assert.equal(statusToOutcome("scenario_answer"), "answer");
  assert.equal(statusToOutcome("scenario_list"), "answer");
  assert.equal(statusToOutcome("not_found"), "answer");
  assert.equal(statusToOutcome("clarify"), "clarify");
  assert.equal(statusToOutcome("clarify_question"), "clarify");
  assert.equal(statusToOutcome("scene_navigation"), "navigation");
  assert.equal(statusToOutcome("clarify_scope"), "reset");
  assert.equal(statusToOutcome("service_unavailable"), "degraded");
  assert.equal(isActionableClarification("clarify"), true);
  assert.equal(isActionableClarification("navigation_clarify"), true);
  assert.equal(isActionableClarification("clarify_question"), false);

  const clarify = rawKgResponseSchema.parse(readFixtureRaw("clarify.json"));
  const withTurn = normalizeKgResponse(clarify, {
    ...defaultScope,
    selectionTurnId: "99999999-9999-4999-8999-999999999999",
  });
  assert.equal(withTurn.selectionTurnId, "99999999-9999-4999-8999-999999999999");
  assert.equal(withTurn.candidates.length, 3);

  const answered = rawKgResponseSchema.parse(readFixtureRaw("answered.json"));
  const informational = normalizeKgResponse(answered, {
    ...defaultScope,
    selectionTurnId: "99999999-9999-4999-8999-999999999999",
  });
  assert.equal(informational.outcome, "answer");
  assert.equal(informational.selectionTurnId, undefined);
  assert.equal(informational.candidates.length, 1);

  const scopeReset = rawKgResponseSchema.parse(
    readFixtureRaw("clarify-scope.json"),
  );
  const reset = normalizeKgResponse(scopeReset, defaultScope);
  assert.equal(reset.outcome, "reset");
  assert.equal(reset.status, "clarify_scope");
  assert.equal(reset.selectionTurnId, undefined);

  const navClarify = rawKgResponseSchema.parse(
    readFixtureRaw("navigation-clarify.json"),
  );
  const navPresentation = normalizeKgResponse(navClarify, {
    ...houseBScope,
    selectionTurnId: "99999999-9999-4999-8999-999999999999",
  });
  assert.equal(navPresentation.outcome, "clarify");
  assert.equal(navPresentation.selectionTurnId, "99999999-9999-4999-8999-999999999999");
  assert.deepEqual(navPresentation.candidates[0].sceneIds, []);
});

test("degraded, formal and reset presentations stay bounded and quiet", () => {
  const unavailable = rawKgResponseSchema.parse(
    readFixtureRaw("service-unavailable.json"),
  );
  const degraded = normalizeKgResponse(unavailable, defaultScope);
  assert.equal(degraded.outcome, "degraded");
  assert.equal(degraded.retryable, true);

  const processing = rawKgResponseSchema.parse(
    readFixtureRaw("processing-error.json"),
  );
  const processingPresentation = normalizeKgResponse(processing, defaultScope);
  assert.equal(processingPresentation.outcome, "degraded");
  assert.equal(processingPresentation.retryable, true);

  const formal = rawKgResponseSchema.parse(
    readFixtureRaw("answered-formal.json"),
  );
  const formalPresentation = normalizeKgResponse(formal, {
    ...defaultScope,
    publicationMode: "formal",
  });
  assert.equal(formalPresentation.outcome, "answer");
  assert.equal(
    formalPresentation.withheldFields[0].reason,
    "generatedExample",
  );
  assert.equal(
    JSON.stringify(formalPresentation).includes("provisional-example"),
    false,
  );

  assert.equal(
    presentationForKgError(
      new KgError("conversation_expired"),
      "en",
    ).outcome,
    "reset",
  );
  assert.equal(
    presentationForKgError(new KgError("unavailable"), "en").retryable,
    true,
  );
  assert.equal(
    presentationForKgError(new KgError("invalid_request"), "en").outcome,
    "degraded",
  );
});

test("a raw houseId outside the request scope becomes cross_house_reference", () => {
  const raw = rawKgResponseSchema.parse(readFixtureRaw("answered.json"));
  assert.throws(
    () =>
      normalizeKgResponse(raw, {
        ...defaultScope,
        houseId: "HOUSE-B",
        tourSlug: "house-b",
      }),
    (error: unknown) =>
      error instanceof KgError && error.code === "cross_house_reference",
  );
});
