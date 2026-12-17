# Natural Language → Query Pipeline Plan

Status: implementation plan. Target: the DMKD/Homematch repository.

> `architecture_references/` is not present in this checkout. This plan treats the
> project brief as authoritative. If the reference folder is supplied later,
> align stage naming and response fields with it.

## 1. Current state

- **Next.js app**: `POST /api/chat` streams Gemini chat, exposes housing listing
  tools and showroom KG tools (`ask_showroom_kg`), and renders authoritative KG
  result cards.
- **Python KG sidecar (`knowledge-agent/house-a-domain/`)**:
  - Oxigraph store built from `joint-schema.ttl`, `joint-data.ttl`,
    `housing-listings.ttl`, and the energy catalog; OSM ontology/data live in
    separate named graphs.
  - Showroom RAG already has structured intent parsing
    (`query_understanding.py`), grounding, bounded ReAct, and structured-output
    repair, but it is object-centric and showroom-scoped. It does not perform
    general schema discovery or generate/execute SPARQL.
  - `kg_store.sparql()` is read-only (`SELECT`/`ASK`, blocks `FROM`/`SERVICE`) and
    house-scoped to one house graph plus OSM graphs. General domains need an
    allowlisted multi-graph runner.
  - `kg_store.build()` loads showroom, shared listings, and energy catalog; OSM
    data is optional and not built by default.

Available knowledge vs. ontology-only domains:

| Domain | Current data state |
| --- | --- |
| Showroom A/B | Statements/markers in house graphs; formal/showroom publication views |
| Housing listings | Synthetic listings in `graph/shared` (`h:` vocabulary) |
| Energy | MOEA refrigerator catalog in `graph/open-data` |
| OSM POI | Ontology available; data graph only present if OSM extract was loaded |
| Legal | Ontology concepts only; no queryable legal dataset found |
| Housing statistics | Source list in `docs/data-sources.md`; not ingested |

The pipeline must report unavailable domains rather than pretend they work.

## 2. Target architecture

Keep the existing showroom RAG path for showroom object/scene questions, and add
a general NL→Query pipeline in the Python KG service for cross-domain questions.
The Next.js app delegates to it and displays the structured result plus a
pipeline trace.

```text
User question (Next chat)
  → Next /api/chat tool: query_knowledge_graph (empty tool input)
  → Python POST /api/kg/query
      1. Relationship / Intent Identification
      2. Reasoning / Schema Discovery
      3. Query Generation → validate → execute → repair loop
  → Structured response + stage trace
  → Next authoritative result card (answer, rows, limitation, SPARQL trace)
```

The Next model may decide whether to call the tool, but never supplies SPARQL,
graph IRIs, class/property IRIs, house scope, or publication mode. As with
`ask_showroom_kg`, the server resolves the latest user question, locale, and
validated scope.

## 3. Domain registry and query safety

Server-side registry in `knowledge-agent/house-a-domain/nl_query/domains.py`:

- Domain IDs: `showroom`, `listings`, `energy`, `poi_osm`, `legal`,
  `housing_stats`.
- Per-domain graph sets, capability state (`data`, `ontology_only`,
  `unavailable`), limitations, and house-scope metadata.
- Showroom queries use `graph/HOUSE-{A,B}/{formal|showroom}` and honor
  `publicationMode`.
- Listings query `graph/shared` and must filter `h:house` to keep house
  isolation.
- OSM uses its ontology/data named graphs only when loaded.
- Legal and housing-statistics domains carry no queryable graphs and return an
  explicit limitation.

Multi-graph bounded query runner:

- `SELECT`/`ASK` only; blocks updates, `SERVICE`, `FROM`, `FROM NAMED`, and
  unknown graph IRIs.
- Only allowlisted graphs for the resolved scope; never cross house scope.
- Max query length (12,000 chars), max 500 rows, read-only execution.
- Existing `/sparql` and showroom callers keep their current behavior.
- Schema catalog and capability probes read the live store/manifest but never
  modify data.

## 4. Three pipeline stages

Implement under `knowledge-agent/house-a-domain/nl_query/` and reuse existing
Gemini structured-output transport (`gemini_client.py`,
`structured_output.validated_request`, request errors, snapshot checks).

### Stage 1 — Relationship / Intent Identification

- Input: question, locale, optional conversation context, allowed domain names.
- Gemini structured JSON output, validated by code:
  - `intent`: lookup / list / count / compare / explain / clarify
  - candidate domain(s)
  - entities/concepts mentioned in user text
  - desired relationships/join path in natural language
  - constraints/filters with values and units
  - answer shape and ambiguity flags
- No facts, IRIs, or SPARQL are produced here.
- Stop with clarification or an explicit limitation for ambiguous intents,
  advice questions, or unavailable domains.

### Stage 2 — Reasoning / Schema Discovery

- Build a schema catalog from the live store: classes, properties, labels,
  subclass hierarchy, domains/ranges, prefixes, enum-like values, and
  per-domain availability.
- Give the reasoning call a compact relevant schema slice selected by
  lexical/label matching over the intent's entities and relationships. Allow a
  bounded second schema-expansion pass (max 2 rounds).
- Gemini produces a validated `SchemaPlan` using only IRIs from the catalog:
  selected domains/graphs, classes, properties, relation joins, filters,
  projection, ordering/limit, and supported/unsupported assessment.
- Code verifies every IRI exists in the catalog and selected graphs are allowed
  for the scope. If concepts exist only in ontology with no data, return a
  limitation before query generation.
- Give this stage a generous configurable timeout (e.g.,
  `NLQ_REASONING_TIMEOUT_SECONDS`, default 45s); record stage timings.

### Stage 3 — Query Generation, Execution, and Intentional Retry

- Gemini receives the validated `IntentPlan`, `SchemaPlan`, and compact schema
  slice, and must return structured JSON with `sparql`, `explanation`, and
  expected columns.
- Validate the query for safety and scope, then execute against allowlisted
  graphs.
- Repair loop (max 3 total attempts, initial + 2 repairs):
  1. **Validation failure** (syntax/safety/unknown graph): feed the exact
     validator/parser error and allowed schema terms back; require a changed
     query.
  2. **Execution failure/timeout**: simplify the query (remove optional/order,
     narrow patterns, split into smaller probe) rather than resubmitting it.
  3. **Empty result**: return to reasoning with a concrete check — expand via
     `rdfs:subClassOf*`, verify language tags/casing/datatypes, inspect
     alternate labels/properties, or issue an intermediate count/probe query.
     If still empty, answer “no matching data” with what was checked.
- Track normalized query hashes and reject identical retries. Record every
  attempt, failure class, repair action, timing, and final query in the trace.
- On exhaustion return a retryable `query_failed` response; never fabricate an
  answer.

Answer formatting:

- Render results deterministically (table/list/boolean/count) from returned
  bindings using schema labels and localized wording.
- Do not let the pipeline model invent values outside the result set.
- Bilingual output uses a fixed renderer plus optional constrained summarization
  over returned rows only.

## 5. HTTP contract and Next.js integration

Python (`app.py`):

- Add `POST /api/kg/query` with request `question`, `locale`, optional
  `houseId`, `mode`, `conversationId`.
- Response: `status` (`answered`, `clarify`, `unsupported_domain`, `no_data`,
  `query_failed`), `message`, structured result, `limitations`, `stages`
  (relationship, schema, SPARQL, attempts/retries, timings), `retryable`.
- Keep `/api/rag/chat` and showroom behavior intact.

Next.js:

- Add server-side client + zod response schema under `lib/kg/`.
- Add empty-input tool `query_knowledge_graph` in `lib/agent/tools/`; server
  resolves question and scope.
- Update bilingual routing prompts (`lib/agent/prompts/en.ts`, `zh-TW.ts`,
  `tools.ts`) so general questions use the new tool and showroom context
  questions keep `ask_showroom_kg`.
- Add result card with answer, rows, limitation notice, and collapsible pipeline
  trace; add copy keys to `messages/en.json` and `messages/zh-TW.json`.
- Add a CLI runner for deterministic demos without the UI.

## 6. Testing and acceptance

Python (mock Gemini transport, no paid calls):

- Stage 1 intent validation and clarification/limitation paths.
- Stage 2 schema catalog extraction, IRI validation, capability probes.
- Stage 3 query validation, graph allowlist/house isolation, and repair-loop
  behavior (invalid SPARQL, execution timeout, empty result, duplicate rejection).
- End-to-end against a local test Oxigraph store: listing, showroom, energy,
  OSM-absent limitation, legal/stats limitation.
- Opt-in live Gemini check only when keys are configured.

Next.js:

- Contract/routing/degradation tests for the new tool and card.
- `npm run test:kg`, `npm run test:housing`, `npx next typegen` →
  `npm run typecheck` → `npm run lint`; `npm run build` for route changes.
- Existing Python validation scripts stay green.

## 7. Delivery order

1. Domain registry, multi-graph bounded query runner, schema catalog, capability
   probes.
2. Stage 1 + Stage 2 structured calls, validation, and CLI trace.
3. Stage 3 SPARQL generation, safety validation, execution, and retry loop.
4. `/api/kg/query` endpoint and response contract.
5. Next.js client, tool, prompts, bilingual card/UI trace.
6. Tests, documentation of limitations and demo queries.

## 8. Explicit limitations

- Legal and housing-statistics knowledge exist only as ontology/source
  references; report limitation unless data is ingested.
- OSM POI queries require loading the OSM data graph; absence is reported, not
  simulated.
- Listings are synthetic and have boolean features (`nearMrt`, `parking`, etc.),
  not coordinates or real distances; “near MRT” is not a geographic radius.
- Showroom answers honor formal/showroom publication rules and house isolation.
- `architecture_references/` should be reviewed when available before
  finalizing prompt/output naming.
