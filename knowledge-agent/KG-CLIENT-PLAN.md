# KG Client Implementation Plan

Status: implementation-ready revision. No client code has been written yet.
This document is the contract for the TypeScript work.

Scope: add a typed, server-side **KG client** integration to the existing
Next.js app. Next.js remains the main chat frontend and owns ordinary
conversation and general housing tools. The existing Python KG service remains
the authoritative **KG answer backend** and is called only for questions that
may require showroom KG access.

This revision keeps the "one delegated KG tool" architecture and closes the
contract gaps in the previous draft: exact request/response projections, stable
Python error codes, authoritative answer rendering, a server-side English
translator, a candidate-selection protocol, URL-based tour scope, and chat
persistence across `/chat` and `/tour` without a database in v1.

## Decisions

| Decision | Value |
|---|---|
| Python runtime role | Private KG answer backend on the Compose network; no published port; keeps `POST /api/rag/chat` |
| LLM ownership | Next.js owns general chat, KG routing, translation, UI, and the final displayed KG message; Python owns KG understanding, grounding, publication, retrieval, ReAct, and wording |
| When Python is called | Only with a server-validated showroom context and (a) the Next model calls `ask_showroom_kg`, or (b) the user confirms a pending candidate |
| Showroom scope | Server resolves `tour` + optional `scene` through an allowlist registry; the model never supplies scope |
| Scene meaning | An explicit **chat context / tour entry scene**, not an observed live iframe scene |
| URL contract | `/chat?chat=<id>&tour=house-a&scene=A-SC01`; same query parameters on `/tour/house-a` |
| Chat persistence in v1 | `chatId` in the URL, UI messages in `sessionStorage`, Python pointers/pending state in an in-memory Next store |
| Database | Deferred. Session code sits behind an interface so SQLite can replace the in-memory store later |
| English | Dedicated server-side Gemini translation calls; the main chat model never translates or supplies KG question text |
| Candidate selection | Typed short-circuit request; server validates a turn-scoped selection and calls Python with the stored question and conversation |
| Structured UI payload | Normal turns use the `ask_showroom_kg` tool output; short-circuit turns use a `data-kg-result` UI message part |
| Deployment | Single-host Docker Compose (`web` + `kg`), one `web` process, one `kg` worker |

Non-goals for this plan:

- Porting publication gating, candidate policy, retrieval, question
  understanding, or the ReAct controller to TypeScript.
- Adding primitive KG endpoints to Next.js or Python.
- Building the `/tour/[slug]` iStaging viewer; only the mapping, URL parameters,
  and chat handoff are in scope.
- Server-side chat transcripts, multi-device history, or SQLite persistence in
  v1.
- Sending general chat, greetings, buying advice, or housing-search questions
  to Python.
- Observing or controlling scene changes made inside the cross-origin iStaging
  iframe.

---

## 1. Terminology and scene semantics

`showroom` has two separate meanings.

1. **Showroom context (`showroomContext`)**: the staged Taya showroom space
   modeled in the KG.

   | `houseId` | Label in KG | Tour URL | Scenes |
   |---|---|---|---|
   | `HOUSE-A` | 房屋 A／Taya_Neihu 展示場域 | `https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219` | `A-SC01` 接待廳, `A-SC02` 客廳, `A-SC03` 島台, `A-SC04` 走廊, `A-SC05` 廚房 |
   | `HOUSE-B` | 房屋 B：Taya_Taichung 展示場域 | `https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9` | `B-SC01` 會客廳, `B-SC02` 大客廳, `B-SC03` 廚房, `B-SC04` 更衣間 |

   Browser-facing slug: `house-a` / `house-b`. The server derives `houseId`.
   Scenes are virtual tour areas, not confirmed physical rooms, and routes are
   virtual scene switches, not walking directions.

2. **Publication mode (`publicationMode`)**: Python's answer-publication policy,
   `showroom` or `formal`. It is selected only by server configuration
   (`KG_MODE_DEFAULT`, default `showroom`) in v1. It is unrelated to the tour or
   scene and is never accepted from the browser or model.

### Scene is explicit context, not observed iframe state

The iStaging tour is a cross-origin iframe. The parent page cannot read its
current URL or know when the user clicks to another scene inside it. Therefore:

- `sceneId` is an app-level registry ID (`A-SC01`), mapped to a stored iStaging
  URL (`...?index=1`).
- The app knows the scene only when the user enters it through a URL parameter
  or chooses it with the context selector.
- The UI calls this **"chat context scene"** / **"tour entry scene"**, never
  "current viewing scene".
- Changing the scene inside the iframe does not update chat context unless
  iStaging later provides a supported embed event API. That integration is not
  assumed or planned here.
- If no scene is explicitly selected, omit `sceneId`. Python supports
  house-scoped questions without a scene.

---

## 2. Target architecture

```text
Browser
  │  POST /api/chat  (UI message stream)
  │  { locale, messages, chatId, showroomContext?, kgSelection? }
  ▼
Next.js app/api/chat/route.ts
  ├─ validate body, resolve tour/scene through registry
  ├─ load/create in-memory chat session; reset Python pointer on scope change
  ├─ if kgSelection: validate pending turn → call Python → emit data-kg-result
  ├─ otherwise: normal agent turn
  │    ├─ general chat / housing tools unchanged
  │    └─ ask_showroom_kg tool (only with valid scope + provider)
  │         ├─ translate en question → zh-TW if needed
  │         ├─ POST http://kg:8765/api/rag/chat
  │         ├─ parse/normalize response; translate answer to en if needed
  │         ├─ update session pointer/pending state
  │         └─ return authoritative KgPresentation to UI
  └─ UI message stream contains text (only for normal non-KG turns) and
     either a tool result or a data-kg-result part
```

Python still executes its existing pipeline:

```text
app.py POST /api/rag/chat
  → rag.converse / rag.chat
  → query understanding (Python Gemini)
  → candidate grounding + policy + publication gate
  → bounded ReAct / evidence selection / navigation
  → Oxigraph + SPARQL + retrieval index
  → structured response
```

Next.js does not duplicate KG reasoning. It validates scope, chooses when to
delegate, translates at the edge, persists only a pointer and pending selection,
and renders the structured result.

The main chat model sees only a minimal tool acknowledgement, not the KG facts.
This prevents it from paraphrasing or contradicting Python's answer. The KG card
is the authoritative display.

---

## 3. Tour registry, URLs, and handoff

### 3.1 Server registry

Create `lib/kg/showrooms.ts` (server-only) with:

```ts
type ShowroomTour = {
  tourSlug: "house-a" | "house-b";
  houseId: "HOUSE-A" | "HOUSE-B";
  label: string;
  tourUrl: string;
  scenes: Array<{
    sceneId: string;
    label: string;
    url: string;
  }>;
};
```

Rules:

- The registry is the only browser-facing slug/scene allowlist.
- Resolve `house-a` → `HOUSE-A`, `house-b` → `HOUSE-B`.
- Scene URLs stay as stored in KG data (`?index=N`); do not assume permanent
  iStaging scene IDs or an embed API.
- A contract test compares the registry with
  `knowledge-agent/house-a-domain/data/house-a.json` and `house-b.json`
  (`houses[].tourUrl`, labels, scenes, URLs). Drift fails the test.
- Unknown slug → 404 on `/tour/[slug]`; invalid scene for a tour is rejected
  by the resolver, not silently carried.

### 3.2 URL parameters

Canonical chat URL:

```text
/chat?chat=<opaque-id>&tour=house-a&scene=A-SC01
```

Canonical tour URL:

```text
/tour/house-a?chat=<opaque-id>&scene=A-SC01
```

Rules:

- `tour` must be a registry slug. `scene` must belong to that tour.
- An invalid scene is ignored for chat scope (with a visible notice) and does
  not get sent to Python. Do not fall back to a different scene.
- `/chat` without `tour` has no showroom context and registers no KG tool.
- The page uses query parameters to seed initial scope. Subsequent selector
  changes call `history.replaceState` so refresh, back/forward, and handoff to
  `/tour` keep the latest values.
- Every `/api/chat` request validates `showroomContext` again. Page-level
  validation is only for UI state.
- `chat` is an opaque random ID. It is carried through links, so it is
  copyable/bookmarkable. This release assumes a single-user/local deployment;
  it is not authorization for a multi-user service.

### 3.3 `/tour/[slug]` scope

Building the viewer is a separate task. This task makes only the minimal
handoff change:

- `/tour/[slug]` resolves the slug and optional validated `scene` through the
  registry; unknown slugs return 404.
- The existing placeholder keeps its "coming soon" viewer but preserves
  `chat` and `scene` in its back-to-chat link.
- A future viewer opens the registry `tourUrl` or scene `url` in the iframe,
  updates the URL on explicit selector changes, and links to
  `/chat?chat=<id>&tour=<slug>&scene=<sceneId>`.
- It never accepts an arbitrary iframe URL.

### 3.4 Chat selector

In `/chat`, show a context chip when scope exists and a selector when not
arrived from a tour. The selector chooses house and optionally scene. It does not
offer object selection; objects are selected only from Python's clarification
candidates. With no context, no KG tool is registered.

The chip links to the matching `/tour/<slug>?chat=<id>&scene=<sceneId>`,
preserving the conversation ID.

---

## 4. Chat persistence and scope binding (no database)

### 4.1 What must persist

Moving between `/chat` and `/tour` must preserve:

1. The conversation identity (`chatId`) and active scope (`tour`, `scene`).
2. The visible UI message history, including KG result cards and candidate
   buttons.

In v1:

- `chatId` and scope live in the URL.
- `UIMessage[]` lives in `sessionStorage` under a key derived from `chatId`
  and a storage schema version.
- The Next process stores the Python conversation pointer, pending candidate
  turn, and bound scope in memory.

`sessionStorage` is tab-scoped: navigating within the tab preserves chat;
closing the tab or opening a fresh link without its stored messages starts a
new visible conversation. This is the accepted v1 limitation.

### 4.2 In-memory session store

Define a `KgSessionStore` interface in `lib/kg/sessions.ts` and implement
`MemoryKgSessionStore`. Do not add SQLite in v1.

```ts
type PendingSelection = {
  turnId: string;              // server-generated UUID for this clarification
  question: string;            // exact question sent to Python
  objectIds: string[];         // candidates returned by Python
  sceneId?: string;
};

type KgChatSession = {
  chatId: string;
  pythonConversationId?: string;
  tourSlug: "house-a" | "house-b";
  houseId: "HOUSE-A" | "HOUSE-B";
  sceneId?: string;
  publicationMode: "showroom" | "formal";
  lastQuestion?: string;
  pending?: PendingSelection;
  updatedAt: number;
};
```

Rules:

- TTL is 30 minutes, matching Python's session TTL. Expired entries are evicted
  on read and during opportunistic cleanup.
- Bound to a maximum number of entries (for example 500); evict the oldest.
- Single `web` process only. Multiple Next workers would have separate maps and
  break candidate selection; adding a shared store is a deployment change.
- Reset `pythonConversationId`, `lastQuestion`, and `pending` whenever house,
  scene, or publication mode changes. Keep the visible transcript.
- Scope changes disable candidate buttons on older messages in the UI. A stale
  click is rejected server-side.
- A Python restart or expired Python session clears the Next pointer and pending
  turn and produces a localized "start again" KG card. Never invent context.
- Calls touching one `chatId` are serialized in-process (promise queue keyed by
  `chatId`) so a double-click or parallel turn cannot race pointer updates.

The database can later implement the same interface with the existing
`kg_client_sessions` shape. Server-side transcript storage would be a separate
feature; a pointer-only database does not restore visible messages.

---

## 5. Python backend contract

### 5.1 Request

Keep `POST /api/rag/chat`; no new endpoint.

```json
{
  "question": "接待廳的櫃子尺寸是多少？",
  "houseId": "HOUSE-A",
  "sceneId": "A-SC01",
  "objectId": null,
  "conversationId": null,
  "mode": "showroom",
  "useLlm": true
}
```

Who supplies each field:

| Field | Source |
|---|---|
| `question` | zh-TW: latest user message verbatim. en: validated server translation of latest user message. Selection turn: stored `pending.question`. |
| `houseId` | Registry resolution of server-validated context. |
| `sceneId` | Registry resolution or `null`. |
| `objectId` | Only from a validated pending selection. Never from a model or arbitrary URL parameter. |
| `conversationId` | Next session pointer, or omitted. |
| `mode` | `KG_MODE_DEFAULT` server config. |
| `useLlm` | Always `true`. |

Python keeps all validation: house/scene/object ownership, question length,
cross-house rejection, publication rules, and pending-choice membership.

### 5.2 Stable error codes (small Python change)

`app.py` currently returns only `{ "error": "<message>" }` for `400` errors.
Next needs to distinguish an expired session from invalid input without matching
message strings. Add a backward-compatible `code` field and keep `error`:

```json
{ "code": "conversation_expired", "error": "Conversation expired or unknown; start a new conversation" }
```

Implement a small `KgRequestError(ValueError)` with a `code` in the Python
domain layer, used by these checks:

| Code | Meaning |
|---|---|
| `conversation_expired` | Unknown, evicted, or TTL-expired conversation ID |
| `conversation_scope_mismatch` | Conversation belongs to another house |
| `invalid_scope` | House, scene, or object does not belong to the requested scope |
| `cross_house_reference` | Question explicitly names another house's object |
| `invalid_selection` | Chosen object is not one of the pending candidates |
| `invalid_request` | Bad JSON, unknown field, question length, invalid mode, etc. |

`503` responses map to `unavailable` regardless of text. This is the only
Python API response change; success payloads are untouched. Existing Python UI
and tests continue to read `error`.

### 5.3 Response projection

Raw Python responses are heterogeneous by status. Examples:

- `clarify_scope` is a minimal object without `pipelineVersion`, `houseId`,
  `publicationMode`, or the normal arrays.
- Energy/scenario paths can return `scenario_answer` or `scenario_list`.
- Navigation can return `navigation_clarify` or `scene_navigation`.
- Other reachable statuses include `clarify`, `clarify_question`,
  `clarify_understanding`, `not_found`, `insufficient_evidence`,
  `service_unavailable`, `processing_error`, `needs_product_model`,
  `not_applicable`, `object_not_visible`, and `house_target_unknown`.
- Candidates appear both on actionable clarifications and as informational
  lists on some `answered` responses.

Do not parse the entire Python object as one strict schema. Parse a **stable
projection** with zod; unknown fields are stripped and never forwarded. Missing
or retyped consumed fields are `contract_mismatch`. Diagnostic blocks
(`evidenceTrace`, `queryUnderstanding`, `generation`, `agent`) are discarded in
v1; they are not sent to the model, UI, or logs.

```ts
const rawKgResponseSchema = z.object({
  status: z.enum([
    "answered", "clarify", "clarify_question", "clarify_scope",
    "clarify_understanding", "not_found", "insufficient_evidence",
    "scene_navigation", "navigation_clarify", "object_not_visible",
    "needs_product_model", "not_applicable", "scenario_answer",
    "scenario_list", "aggregation_blocked", "house_target_unknown",
    "service_unavailable", "processing_error",
  ]),
  message: z.string().min(1).max(20_000),
  conversationId: z.string().uuid().nullable().optional(),
  houseId: z.enum(["HOUSE-A", "HOUSE-B"]).optional(),
  sceneId: z.string().nullable().optional(),
  publicationMode: z.enum(["showroom", "formal"]).optional(),
  candidates: z.array(candidateSchema).max(50).default([]),
  citations: z.array(citationSchema).max(200).default([]),
  routes: z.array(routeSchema).max(20).default([]),
  withheldFields: z.array(z.object({
    field: z.string().max(100),
    reason: z.string().max(100),
  })).max(100).default([]),
  retryable: z.boolean().optional(),
});
```

Consumed nested fields:

- Candidate: `id`, `label`, `anchor`, `houseId`, `sceneIds` (and only declared
  fields; never candidate evidence/values).
- Citation: `id`, `kind` (`claim` | `document` | `observation`), optional
  `sourceId`, `text`, `objectId`, `sceneId`, `locator`. Other evidence fields
  are dropped.
- Route: `sceneId`, optional `label`, `isCurrentScene`. The UI resolves the
  target through the registry and ignores any Python URL.
- `withheldFields` carries names/reasons only. Assert no `value` key is present
  before display.

Normalize into one app type and fill envelope fields from the validated request
scope where Python's minimal variants omit them. Unknown status is a
`contract_mismatch` and degrades safely.

### 5.4 Status behavior

| Python status family | Next behavior |
|---|---|
| `answered`, `scenario_answer`, `scenario_list` | Answer card; `candidates` are informational, not clickable |
| `clarify`, `navigation_clarify` with candidates | Answer card + candidate buttons + server pending turn |
| `clarify_question`, `clarify_understanding` | Answer card; user replies normally |
| `clarify_scope` | Scope reset card; no conversation pointer stored |
| `not_found`, `insufficient_evidence`, `object_not_visible`, `not_applicable`, `needs_product_model`, `house_target_unknown` | Answer card with Python's message; do not reinterpret as "not in KG" |
| `scene_navigation` | Answer card + virtual scene-switch buttons from validated routes |
| `service_unavailable`, `processing_error` | Retryable degraded card; never claim absence of data |

Candidate buttons are created only for actionable clarification statuses.
`answered` responses that include candidates do not create a pending selection.

---

## 6. Next-side contracts and module layout

```text
lib/kg/
  port.ts             # KgBackend types and KgPresentation
  schemas.ts          # request, raw response projection, presentation schemas
  errors.ts           # KgError taxonomy
  client.ts           # HttpKgBackend; health helper
  showrooms.ts        # tour/scene registry and resolvers
  sessions.ts         # KgSessionStore + MemoryKgSessionStore
  normalize.ts        # raw response → KgPresentation; status mapping
  translate.ts        # server-side en ↔ zh-TW translation and token checks
  index.ts            # provider/session/backend factories from env
  fixtures/           # recorded/trimmed /api/rag/chat responses
lib/agent/kg/
  ask-tool.ts         # ask_showroom_kg tool
  prompt.ts           # KG routing and answer-authority rules
components/chat/
  showroom-context.tsx
  kg-result-card.tsx
  chat-persistence.ts # sessionStorage load/save/versioning
```

Keep existing housing tools and provider split unchanged, except
`createChatTools` receives optional KG dependencies and scope.

### 6.1 Request body

```ts
const chatRequestBody = z.object({
  locale: z.enum(["en", "zh-TW"]),
  messages: z.array(z.unknown()).min(1).max(40),
  chatId: z.uuid(), // or a bounded opaque ID format; one canonical format
  showroomContext: z.object({
    tour: z.enum(["house-a", "house-b"]),
    scene: z.string().max(32).optional(),
  }).strict().optional(),
  kgSelection: z.object({
    turnId: z.uuid(),
    objectId: z.string().min(1).max(100),
  }).strict().optional(),
}).strict();
```

- There is no `objectId` in `showroomContext` and no duplicate selection field.
- If `kgSelection` is present, the route takes the selection path and ignores
  the model; the accompanying user message is only the visible "I chose X" text.
- Request body metadata is never placed in the tool input schema.

### 6.2 Tool input and output

`ask_showroom_kg` input is empty:

```ts
const askShowroomKgInput = z.object({}).strict();
```

The model only decides *whether* to ask KG. It does not supply the question,
translation, house, scene, object, or mode. The server resolves the latest user
text, scope, session, and translation. This prevents unvalidated model text
from reaching Python.

The tool output is a `KgPresentation` (see below) for the UI. Define a
`toModelOutput` projection containing only a short instruction such as
`{ shown: true, instruction: "KG result is displayed in the UI. Do not restate it or add facts." }`.
The model never receives citations, claim text, numbers, or raw Python output.

Prompt rules (both locales):

- Call `ask_showroom_kg` for showroom object facts, dimensions, capacity,
  valuation, material, warranty, usage, maintenance, energy, visibility,
  navigation, identity clarifications, and follow-ups to a showroom topic.
- Do not call it for greetings, general conversation, buying advice, housing
  search, or unrelated questions.
- With showroom context active, err toward calling it when unsure.
- After a KG result, do not restate, summarize, or translate it. It is shown
  directly by the UI. Do not invent numbers, routes, or sources.
- Never use earlier KG answers for a different house or scene.

When converting UI messages back to model messages, drop assistant text from
turns containing a KG result and keep only the minimal tool projection. This
also prevents stale facts from another scope entering the next model turn.

### 6.3 Presentation model

```ts
type KgPresentation = {
  schemaVersion: 1;
  outcome: "answer" | "clarify" | "navigation" | "degraded" | "reset";
  status: string;
  displayMessage: string;           // localized, authoritative UI message
  originalMessage?: string;         // Python zh-TW text when translated
  citations: Citation[];
  withheldFields: Array<{ field: string; reason: string }>;
  routes: Array<{ sceneId: string; isCurrentScene: boolean }>;
  candidates: Array<{
    objectId: string;
    label: string;
    anchor: string;
    sceneIds: string[];
  }>;
  selectionTurnId?: string;         // present only on actionable clarifications
  retryable: boolean;
};
```

For de/selection flows the UI validates the presentation with zod before
rendering. `displayMessage` is never produced by the main chat model.

---

## 7. Answer authority and translation

### 7.1 Authority

- Python's `message` and structured fields are authoritative.
- Next displays a KG card. For normal tool turns, the model's text is hidden
  when the assistant message contains a KG result; the prompt also tells it not
  to produce one.
- For selection turns, the server bypasses the model and streams the KG result
  directly.
- The UI never computes facts, eligibility, or routes from citations. It only
  renders the normalized payload.

### 7.2 English input

For `en`, before calling Python:

1. Take the latest user message from the validated UI messages.
2. Call a dedicated server-side Gemini translation (`generateObject` or
   equivalent) with low temperature, no tools, and a bounded output. Translate
   into zh-TW without adding/removing constraints.
3. Validate that every numeric token and explicit ASCII object/model ID from
   the source appears unchanged in the translation. Retry once on validation or
   call failure.
4. If it still fails, do not send a questionable translation. Return a
   retryable `translation_failed` KG card in English.

For `zh-TW`, forward the latest user message verbatim (trimmed exactly as the
existing chat route trims text).

### 7.3 English output

For `en`, after a successful Python response:

1. Translate Python's `message` with a dedicated server-side call. Preserve all
   numeric tokens, citation markers such as `[1]`, explicit IDs, and
   qualifiers. Units must remain semantically exact but may be localized
   (`公分` → `cm`).
2. Validate numeric tokens, citation markers, and IDs against the original.
   Retry once.
3. On failure, show the original zh-TW message with an English notice that
   automatic translation was unavailable. Never show a potentially altered
   translation.
4. Store both `displayMessage` and `originalMessage`; the card offers the
   original under details.

Structured citations and labels come from Python and remain in their source
language in v1; they are evidence data, not rewritten UI facts. Route buttons
use labels from the showroom registry in the active locale. The main chat model
does not translate or rewrite any KG text.

Translation timeouts are separate from `KG_TIMEOUT_MS` (15 seconds per call).
An English turn can therefore take longer than a zh-TW turn; show the existing
loading state.

---

## 8. Transport and errors

Server-side fetch only:

- URL `new URL("/api/rag/chat", KG_SERVICE_URL)`.
- `POST`, JSON, `cache: "no-store"`, no `Origin` header, request ID header.
- No automatic retries for `/api/rag/chat` (stateful and model-costing).
- Timeout `KG_TIMEOUT_MS`, default 60,000 ms, via `AbortController`.
- `response.ok` false → parse `{ code?, error? }` and map to `KgError`.
- Success → parse with the projection schema; failure is `contract_mismatch`.
- Never log question text, answers, claim values, or API keys at info level.
  Log request ID, status, latency, and error code only.

| Condition | Next behavior |
|---|---|
| Timeout / network / `503` | `unavailable`: localized retryable card; no 5xx |
| `contract_mismatch` | Log request ID; quiet degraded card |
| `conversation_expired` or `conversation_scope_mismatch` | Clear pointer/pending; reset card asking user to re-ask |
| `invalid_scope` | Localized out-of-scope answer; never relax house isolation |
| `invalid_selection` or stale turn ID | Clear pending; localized "selection expired, ask again"; no Python call for stale turn ID |
| `cross_house_reference` | Localized answer that one turn cannot mix houses; keep current scope |
| `invalid_request` | Log as internal contract problem; quiet degraded card |
| Python `service_unavailable` / `processing_error` status | Retryable card; never claim KG has no data |
| `translation_failed` | Retryable localized card |

Tool failures return degraded `KgPresentation` values rather than throwing
through the chat stream.

Health:

- `GET /api/health` is used by Compose and optional diagnostics only.
- It proves the Python process/store is ready, not that Gemini is configured or
  snapshot validity is good. Answer calls remain the source of truth and degrade
  normally.

---

## 9. Request flows

### 9.1 Normal chat turn

1. Validate body, `chatId`, messages, locale, and query-derived scope.
2. Resolve `showroomContext.tour`/`scene` through the registry; invalid scene
   drops context.
3. Load session for `chatId`. If scope changed, clear Python pointer/pending.
4. Build tools. Register `ask_showroom_kg` only if `KG_PROVIDER=service` and a
   valid scope exists.
5. Run existing `streamText` with housing tools plus optional KG tool.
6. If the model calls `ask_showroom_kg`:
   - Serialize on the chat session.
   - Translate the question for en.
   - Call Python with server scope and session pointer.
   - Normalize; translate answer for en; validate candidate/route scope.
   - Update session pointer. On actionable clarification, store a pending turn
     with a new UUID and save the exact zh-TW question; include the turn ID in
     the presentation.
   - Return the presentation as tool output. Model sees only the minimal
     acknowledgement.
7. UI renders the KG card from the tool part. If no KG tool was called, behavior
   is unchanged.

### 9.2 Candidate selection turn

1. UI candidate button calls `sendMessage` with the candidate label as visible
   user text and body metadata:
   `kgSelection: { turnId, objectId }`, same `chatId` and current scope.
2. Route validates the body and reads the session under the per-chat lock.
3. Reject the selection before calling Python if:
   - session is missing/expired,
   - scope differs from the session's bound scope,
   - `turnId` does not match the current pending turn,
   - `objectId` is not in that pending turn's `objectIds`.
4. Call Python with the stored `pending.question`, stored
   `pythonConversationId`, stored scope, and `objectId`. Do not use the
   candidate label as the question.
5. Normalize/translate the response, clear the pending turn, update the pointer,
   and emit an assistant UI message stream containing:
   - a text part with the authoritative `displayMessage`, and
   - a `data-kg-result` part with the full `KgPresentation`.
6. UI renders the same card component from the data part. No main model call
   occurs. A second click finds no matching pending turn and gets a stale
   selection card without touching Python.

This protocol gives selection turns the same structured card, citations, and
routes as normal turns.

---

## 10. UI

Keep `ChatWorkspace` and the current message stream. Add:

- URL/session initialization: read `chat`, `tour`, `scene`; create a random
  `chatId` when absent; restore UI messages from `sessionStorage`; persist after
  each change; rotate ID on "New conversation".
- Context chip showing current tour + optional scene, with a link to the
  corresponding `/tour/<slug>` preserving `chat`.
- Context selector for house and optional scene; changes update the URL,
  disable old pending candidate buttons, and are sent with the next request.
- KG result card:
  - authoritative `displayMessage` (or locked degraded/reset message),
  - candidate buttons only when `selectionTurnId` exists and scope is current,
  - citation/source IDs and withheld-field notices ("not confirmed"),
  - virtual scene-switch buttons from validated routes, labelled as scene
    switches, never walking directions,
  - original zh-TW message under details when locale is `en`.
- Normal assistant text hidden for messages containing a KG result; normal
  non-KG messages render as today.
- All UI strings in `messages/en.json` and `messages/zh-TW.json`; KG data is
  exempt from the no-inline-Chinese rule.
- Loading state uses the existing typing indicator. Candidate clicks are
  disabled while a request is busy.

No server-side transcript is displayed after `sessionStorage` is gone; this is
documented behavior for v1.

---

## 11. Configuration and deployment

```bash
# Next web
KG_PROVIDER=none              # none | service
KG_SERVICE_URL=http://kg:8765
KG_MODE_DEFAULT=showroom      # showroom | formal
KG_TIMEOUT_MS=60000

# Python kg runtime
GEMINI_API_KEY=...
GEMINI_MODEL=...
GEMINI_TIMEOUT_SECONDS=30
RAG_USE_LLM=true
```

- Add the four Next variables to `lib/env.ts` with zod; require a valid URL
  only when `KG_PROVIDER=service`. Do not default to localhost in production.
- Compose passes Gemini env only to `kg` and the Next Gemini env only to `web`.
  No secret is baked into an image or sent to the browser.
- Keep `kg` network-private: `expose`, no published port, read-only filesystem,
  tmpfs `/tmp`, healthcheck on `/api/health`.
- Run exactly one `web` process and one `kg` worker. In-memory sessions and
  Python `_sessions` do not share across replicas. Document this in Compose.
- Update the `knowledge-agent/Dockerfile` comments: the image still builds the
  Oxigraph store and retrieval index, but the runtime calls Gemini and needs
  outbound access. No Python API success contract changes are required.
- Snapshot validity remains fixed at image build. A stale snapshot returns
  `503` and becomes a retryable `unavailable` card.
- Docker build is not verified in this environment; run it before client work.

---

## 12. Tests

| Layer | Test | Runs |
|---|---|---|
| Registry | Matches KG house JSON tour URLs, labels, scenes, URLs; rejects unknown/cross-house values | unit |
| Contracts | Every fixture status parses; missing/retyped consumed field fails; unknown status fails; unknown fields are stripped, not forwarded | unit |
| Transport | Fake fetch: URL/body, timeout, stable error-code mapping, no retry, schema failure | unit |
| Scope safety | No scope/question fields in tool input; no Python call without scope/provider; no arbitrary URLs/SPARQL | unit |
| Translation | zh-TW forwards verbatim; en input/output calls preserve numeric/ID/citation tokens; failure falls back to original zh-TW; retry once | unit |
| Sessions | Scope change resets pointer/pending; TTL eviction; per-chat serialization; stale turn/object rejected before Python; expired Python session clears pointer | unit |
| Routing | Bilingual prompt rules; model tool output contains no facts; model sees no KG text | unit |
| UI transport | Selection short-circuit emits text + `data-kg-result`; normal turn renders from tool output; model text hidden | unit/component |
| Persistence | `chatId`/scope survive `/chat` ↔ `/tour` links; `sessionStorage` restores messages; New conversation rotates ID | component |
| Degradation | Dead URL/timeout/503/contract mismatch produce a card and never a 5xx | unit |
| Integration | Opt-in `KG_CONTRACT=1` against Compose + both Gemini credentials: held-out questions, clarification → selection, navigation, energy, en round-trip | opt-in |

Add `"test:kg": "tsx --test tests/kg/*.test.ts"` to `package.json` (`tsx` is
already installed).

Fixtures are trimmed contract projections captured from real `/api/rag/chat`
responses, one per status family, including a minimal `clarify_scope`, a
clarification, an `answered` response with informational candidates, a
navigation result, an energy/scenario result, and a `service_unavailable`
result. A fixture refresh script or documented capture procedure keeps them
current.

---

## 13. Delivery order

| # | Work | Size | Done when |
|---|---|---|---|
| 1 | Add stable Python error codes; Compose/env for Gemini; document single-replica constraints | S | Existing Python tests pass; Next can distinguish expired/scope/invalid selection; health green |
| 2 | Registry + drift test; URL/handoff helpers; minimal `/tour` link preservation | S | Slug/scene resolution and handoff tests pass |
| 3 | Types, request/response projection schemas, error taxonomy, normalizer; fixtures | M | Fixtures parse; malformed/missing fields fail as specified |
| 4 | HTTP client, server translation with token checks, env wiring | M | Transport and translation tests pass |
| 5 | In-memory session store with TTL/serialization; scope reset logic | M | Session tests pass |
| 6 | Route integration: scope parsing, tool registration, tool output projection, selection short-circuit and UI stream | L | Normal/selection/degraded flows work without DB |
| 7 | UI: URL/sessionStorage persistence, context chip/selector, result card, candidate and route actions | L | `/chat` ↔ `/tour` continuity, clarification follow-up, both locales |
| 8 | Contract fixtures, component tests, live integration, verify `rag.html`/`rag-ui.js` off production path | M | §14 passes |

Steps 1 and 2 can run in parallel. Database work is explicitly not part of this
sequence.

---

## 14. Definition of done

- Python `/api/rag/chat` is called only with valid server-resolved scope and
  either an explicit model tool decision or a validated candidate selection.
- No model supplies or overrides `houseId`, `sceneId`, `tourSlug`, `mode`,
  `conversationId`, `objectId`, or KG question text.
- Python remains sole owner of understanding, grounding, publication, retrieval,
  ReAct, and evidence selection.
- Raw Python responses never pass through unvalidated; only the projected fields
  reach UI or tests, and diagnostics are discarded.
- Python's message is displayed authoritatively. The main model cannot rewrite
  facts, and English translation is server-side with token-preservation checks.
- Candidate clicks validate a turn-scoped pending selection; stale, double, or
  cross-scope clicks never reach Python; selection responses render structured
  cards without a model call.
- `formal` mode never displays generated examples, project policy, or inferred
  roles; Next relies on Python for this and fixtures verify rendering.
- Cross-house input returns a normal scope answer; expired Python sessions clear
  state and show a reset card; Python/Next failures degrade without 5xx or leaks.
- Active scope and chat identity survive navigation between `/chat` and
  `/tour`; visible messages survive within the tab via `sessionStorage`; New
  conversation starts a clean session.
- Scene is presented as explicit chat context, not a live view of the iframe.
- All tests in §12 pass, including live integration when credentials are
  supplied.

---

## 15. Risks and accepted limits

1. **Cross-origin iframe scene state.** The app cannot observe in-iframe
   navigation, so chat context can diverge from the user's view. Mitigation:
   label it explicitly as chat context; omit scene unless chosen; integrate an
   iStaging event API later if one exists.
2. **Single-process in-memory state.** A Next restart loses pointers and pending
   selections; a Python restart loses conversations. Mitigation: clear and
   reset cards, single replica in Compose, session interface ready for SQLite.
3. **Tab-scoped browser history.** Closing the tab loses visible messages.
   Accepted for v1; server transcripts are a separate feature.
4. **Routing mistakes.** The model may miss or over-call KG. Mitigation:
   bilingual prompt and tests; a deterministic keyword pre-check can be added
   later.
5. **Latency and model cost.** English turns can require three Gemini calls
   (main, translation, Python). Mitigation: zh-TW fast path, no retries for
   Python, hide model output, bounded translation calls.
6. **Translation safety.** Translation can alter facts. Mitigation: dedicated
   calls, numeric/ID/citation checks, retry once, original-text fallback.
7. **Copyable chat ID.** URL-carried IDs are not authorization. Accepted under
   the single-user deployment assumption; solve with server-issued session
   ownership before multi-user deployment.
8. **Snapshot staleness.** Rebuild the KG image when claims change; stale stores
   degrade instead of serving expired data.
9. **Two data vocabularies.** Housing search and showroom KG both answer housing
   questions. Mitigation: KG is registered only with explicit showroom context
   and scope changes reset KG state.

## 16. Resolved questions

- `/tour/[slug]` viewer remains a separate task; mapping, URL parameters, and
  chat handoff are fixed here.
- Scene IDs are app-level explicit context mapped to stored iStaging URLs; they
  are not read from the iframe.
- Chat identity and scope travel in URLs; visible messages use `sessionStorage`;
  server pointers use an in-memory store; SQLite is deferred.
- `objectId` comes only from validated candidate selection, never from the tour
  URL or model.
- English input and output both use dedicated server translation; the main
  model and tool input carry no translated KG text.
- Candidate selection uses a typed short-circuit request and a
  `data-kg-result` UI part, giving it the same structured rendering as normal
  turns.
- Stable Python error codes are added with backward-compatible error messages so
  Next can handle session expiry, invalid scope, and stale selections reliably.
