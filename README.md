# HomeMatch

[Windows 展示版啟動與多跳問答範例](HomeMatch-Demo/README.md)

An AI-guided home search for the Taipei market: a chat assistant interviews a
buyer about budget, location and must-haves, matches them against a listing
database, and hands them an iStaging 360° tour of the homes that fit.

English and Traditional Chinese (Taiwan) are first-class from day one.

> Status: localized shell, chat page, locale-aware Gemini endpoint, tour tools
> and deterministic listing recommendations. Housing data comes from the KG
> listing graph through the Python listing endpoint
> (`docs/kg-listing-contract.md`); `HOUSING_PROVIDER=stub` keeps the offline
> `data/housing.json` fixture. Persistence is still tab-scoped.

## What it is

Buying a home usually starts with a 40-field filter form that nobody fills in
honestly. HomeMatch starts with a conversation instead: the assistant asks a few
focused questions, builds a structured preference profile, and only then queries
the listing database. Every recommendation carries a reason, and every match
opens in an immersive tour where the customer can keep asking questions about
that specific property.

## Architecture

The system is a single Next.js application. Locale negotiation happens at the
edge, pages render on the server, and all model access, retrieval and data
access stay server-side. There is no separate backend service and no
client-side API key.

| Layer | Responsibility | Where |
| --- | --- | --- |
| Locale edge | Read `Accept-Language` / `NEXT_LOCALE`, redirect to the right locale prefix | `proxy.ts` |
| Presentation | Server-rendered pages, localized copy, chat and property UI | `app/[locale]/`, `components/` |
| Translation | Message catalogs, typed keys, locale-aware navigation | `messages/`, `i18n/` |
| Conversation API | Streaming chat endpoint, locale-aware | `app/api/chat/route.ts` |
| Agent | Gemini prompt selected by UI locale | `lib/agent/prompts/` |
| Retrieval | Hard SQL filters, multilingual vector search, BM25, constraint relaxation | `lib/retrieval/` (M2) |
| Data | SQLite via Drizzle: listings, KB chunks, conversations | `lib/db/`, `lib/repos/` (M1) |
| External | Google Gemini for reasoning, iStaging for tours | API + iframe |

```mermaid
flowchart LR
    classDef planned fill:#ffffff,stroke:#9ca3af,stroke-dasharray:5 4,color:#6b7280
    classDef external fill:#f5f5f5,stroke:#a3a3a3

    subgraph B["Browser"]
        direction TB
        UI["Localized pages<br/>EN · 繁中"]
        LS["LocaleSwitcher<br/>client component"]
    end

    subgraph N["Next.js 16 · Node runtime"]
        direction TB
        PX["proxy.ts<br/>Accept-Language + NEXT_LOCALE<br/>locale prefix routing"]
        RT["App Router<br/>app/[locale]<br/>home · tour · 404"]
        MSG["next-intl catalogs<br/>en.json · zh-TW.json"]
        API["POST /api/chat<br/>token streaming"]
        AG["Agent<br/>prompt · tools · preference profile"]
        RET["Retrieval<br/>SQL filters · vector · FTS5"]
        REPO["Repositories<br/>Drizzle ORM"]
        DB[("SQLite<br/>properties · kb_chunks<br/>conversations · messages")]
        EMB["Local embeddings<br/>multilingual MiniLM"]
    end

    subgraph X["External"]
        direction TB
        GEM["Google Gemini"]
        IST["iStaging 360° viewer"]
    end

    LS --> PX
    UI --> PX
    PX --> RT
    RT --> MSG
    RT --> REPO
    REPO --> DB
    UI -->|"chat stream"| API
    API --> AG
    AG --> GEM
    AG --> RET
    AG --> REPO
    RET --> EMB
    RET --> REPO
    RT -. "iframe embed" .-> IST

    class RET,REPO,DB,EMB planned
    class GEM,IST external
```

`POST /api/chat` and the Gemini agent are implemented. Retrieval, repositories
and the database are still the target shape for later milestones.

### Two chat scopes, one agent

The same agent serves two contexts, distinguished by the request:

- **Discovery** (`/`) — elicits budget, districts, size and must-haves, then
  calls `search_properties` and answers general questions from the knowledge
  base.
- **Property** (`/tour/[slug]`, M4) — the listing is injected as ground truth,
  so the assistant can answer questions the tour cannot show, such as
  management fees, building age, or whether a parking space is included. The
  conversation inherits the discovery profile, so the customer is never asked
  the same questions twice.

### Locale handling

`en` is unprefixed; `zh-TW` lives under `/zh-TW/...`. The proxy negotiates from
`Accept-Language` on first visit and remembers the choice in the `NEXT_LOCALE`
cookie. UI copy comes from `messages/*.json`; canonical data stays
language-neutral (enum codes, `{ en, "zh-TW" }` JSON fields) and is translated at
render time.

## Customer interaction flow

### Current behaviour (milestone 0)

Everything below is implemented and can be verified today.

```mermaid
flowchart TD
    A([Customer opens the site]) --> B{"Accept-Language<br/>or NEXT_LOCALE cookie"}
    B -->|"Traditional Chinese"| C["proxy.ts: 307 → /zh-TW"]
    B -->|"English or unsupported"| D["serve / directly"]
    C --> E["Homepage renders<br/>localized hero + static assistant preview"]
    D --> E
    E --> F{Customer action}
    F -->|"Switch language"| G["LocaleSwitcher navigates to the<br/>same path under the other locale"]
    G --> E
    F -->|"Open a /tour/[slug] URL directly"| H["Tour placeholder page<br/>slug shown, viewer reserved for M4"]
    F -->|"Try the chat"| J["/chat renders the live conversation<br/>streamed from POST /api/chat"]
    F -->|"Any unknown path"| I["Catch-all → localized 404"]
    H --> K([No application data stored yet<br/>only the NEXT_LOCALE cookie])
    I --> K
    J --> K
```

In short: the customer can land on a localized marketing page, switch languages
without losing their place, hold a streaming conversation with the assistant,
get ranked listing recommendations with reasons, and open a tour. With
`HOUSING_PROVIDER=kg` listings come from the KG listing graph via the read-only
Python listing endpoint (`knowledge-agent/house-a-domain/data/housing-listings.ttl`);
`HOUSING_PROVIDER=stub` uses the `data/housing.json` fixture. The conversation is
stored in tab-scoped `sessionStorage`.

### Target end-to-end flow (milestones 3–4)

```mermaid
sequenceDiagram
    autonumber
    actor C as Customer
    participant UI as Chat UI
    participant API as POST /api/chat
    participant A as Agent · Gemini
    participant R as Retrieval
    participant DB as SQLite
    participant T as /tour/[slug]

    C->>UI: Opens homepage in preferred locale
    C->>UI: "Buying, around 25M, near an MRT"
    UI->>API: messages + locale + conversationId
    API->>DB: load conversation and preference profile
    API->>A: system prompt + history + tools
    A-->>UI: streamed follow-up questions
    A->>DB: update_criteria(budget, districts, needs)
    A->>R: search_properties(criteria)
    R->>DB: SQL filters, then vector + BM25 ranking
    R-->>A: ranked listings, match reasons, relaxed constraints
    A-->>UI: recommendation cards in chat
    C->>T: Opens a matched home
    T->>DB: load listing + iStaging tour id
    T-->>C: 360° viewer + property-scoped chat
    C->>T: "Is parking included?"
    T->>API: scope=property, slug
    API->>DB: listing record + district knowledge
    API-->>T: grounded answer with citation
```

The matching step is an iterative loop, not a single query: when nothing fits
the exact criteria, the agent relaxes constraints in a fixed order (price ±15%,
then parking, then adjacent districts) and tells the customer what it relaxed.

## Stack

- Next.js 16 (App Router, TypeScript, Turbopack)
- React 19, Tailwind CSS 4, shadcn/ui (Base UI)
- next-intl 4 with `/[locale]` routing
- SQLite via better-sqlite3 + Drizzle ORM
- AI SDK 7 + Google Gemini (`@ai-sdk/google`, `@ai-sdk/react`)
- `@huggingface/transformers` multilingual embeddings, computed locally

## Status

| Milestone | Scope | State |
| --- | --- | --- |
| 0 | Next.js + TypeScript, Tailwind/shadcn, locale routing, env validation | done |
| 1 | SQLite schema, bilingual seed listings, repositories | next |
| 2 | Local multilingual embeddings, chunking, hybrid retrieval, relaxation | planned |
| 3 | Gemini agent, tool calling, streaming `/api/chat`, persistence | partial — streaming chat, localized prompts and tool skeleton done; real data backend/persistence pending |
| 4 | Chat UI, property cards, criteria chips, tour page + property chat | partial — `/chat` done; property UI pending |
| 5 | Eval scenarios, rate limiting, polish | planned |

## Getting started

```bash
npm install
cp .env.example .env.local   # add GOOGLE_GENERATIVE_AI_API_KEY
# set HOUSING_PROVIDER=kg (KG listing endpoint) or stub (data/housing.json fixture)
npm run dev
```

Open http://localhost:3000 for English or http://localhost:3000/zh-TW for
Traditional Chinese. A browser that prefers `zh-TW` is redirected on first
visit; the header switcher preserves the current page.

```bash
npm run typecheck
npm run lint
npm run build
```

## Environment

| Variable | Default | Notes |
| --- | --- | --- |
| `DATABASE_PATH` | `./data/dmkd.db` | Shared by the app and ingest scripts |
| `GOOGLE_GENERATIVE_AI_API_KEY` | — | Required at request time for `/api/chat` |
| `AGENT_MODEL` | `gemini-flash-lite-latest` | Gemini model used by the chat endpoint (stable alias) |
| `ISTAGING_EMBED_URL_TEMPLATE` | `https://livetour.istaging.com/{id}` | Placeholder until a real tour URL is confirmed |
| `HOUSING_PROVIDER` | `none` | Housing backend for agent tools: `none`, `stub` (fixture-backed recommendations), `kg` (read-only Python listing endpoints) or `neo4j` (reserved, disabled) |
| `HOUSING_KG_HOUSE` | `HOUSE-A` | House graph queried when `HOUSING_PROVIDER=kg` (`HOUSE-A` or `HOUSE-B`) |
| `HOUSING_TIMEOUT_MS` | `10000` | Timeout for one listing retrieval call |
| `KG_PROVIDER` | `none` | Showroom KG backend: `none` or `service` (private Python KG answer service) |
| `KG_SERVICE_URL` | — | Required when `KG_PROVIDER=service` or `HOUSING_PROVIDER=kg` in production (`http://kg:8765` in Compose; dev may use `http://localhost:8765`) |
| `KG_MODE_DEFAULT` | `showroom` | Publication mode sent to Python: `showroom` or `formal` (server-only) |
| `KG_TIMEOUT_MS` | `60000` | Timeout for one `POST /api/rag/chat` call |

Parsing lives in `lib/env.ts` (zod, server-only). Never import it from a Client
Component.

## Showroom KG client and deployment

`docker-compose.yml` runs the Next `web` service plus the private Python `kg`
service. `kg` uses `expose` only (no published port), a read-only filesystem,
tmpfs `/tmp`, and a `/api/health` healthcheck. Gemini credentials for Python
(`GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, `RAG_USE_LLM`) are
passed only to `kg`; the Next Gemini settings stay on `web`. Supply those
Python values in the Compose environment or the root `.env` file used for
Compose variable substitution.

Run **exactly one** `web` process and **one** `kg` worker. The Next session store
(`lib/kg/sessions.ts`) is an in-process map of Python conversation pointers and
pending candidate turns, and Python keeps its own in-memory sessions. Multiple
replicas would break clarification and candidate selection until a shared store
(or SQLite implementation of `KgSessionStore`) is added.

Chat identity and scope travel in the URL (`/chat?chat=…&tour=house-a&scene=A-SC01`);
visible UI messages persist in tab-scoped `sessionStorage`, so closing the tab
or opening a fresh link starts a new visible conversation. The app does not
observe scene changes inside the cross-origin iStaging iframe; `scene` is an
explicit chat context / tour entry scene only.

```bash
npm run test:kg                    # unit/contract tests
KG_CONTRACT=1 npm run test:kg      # opt-in live KG integration (Compose + keys)
```

## Project structure

```
app/[locale]/            locale-scoped App Router tree
  layout.tsx             root layout: html lang, NextIntlClientProvider, metadata
  page.tsx               homepage + assistant preview
  chat/                  full-height chat page and layout
  tour/[slug]/page.tsx   tour page (viewer + side chat in milestone 4)
  not-found.tsx          localized 404
app/api/chat/route.ts    locale-aware streaming Gemini endpoint
app/globals.css          Tailwind 4 theme tokens
components/chat/         chat workspace, messages, header, composer
components/              site header, locale switcher, shadcn primitives
i18n/                    routing, request config, typed navigation helpers
messages/                en.json, zh-TW.json (English is the source of truth)
lib/agent/prompts/       English and Traditional Chinese system prompts
lib/agent/tools/         model-facing tool definitions (recommendation, details, tour)
lib/housing/             HousingProvider port, ranker, stub and KG listing adapter
lib/env.ts               validated server environment
proxy.ts                 locale negotiation (Next 16 name for middleware)
data/                    SQLite file location and, later, seed fixtures
```

## Conventions

- **Copy** lives in `messages/*.json`; components never hardcode UI strings.
- **Canonical data stays language-neutral.** Enums, districts and match reasons
  are stored as codes (`'apartment'`, `'daan'`, `'within_budget'`) and translated
  at render time. Human-readable listing fields will be `{ en, "zh-TW" }` JSON.
- **Tool payloads are language-neutral**; only one free-text rationale per reply
  is generated in the user's language.
- Server-only modules (`lib/env.ts`, DB, agent) must never be imported into a
  Client Component.

## Notes on Next.js 16

- `middleware.ts` is now `proxy.ts`; this repo uses `proxy.ts`.
- Route props are typed with the generated `PageProps<'…'>` / `LayoutProps<'…'>`
  helpers, so `params` is a Promise.
- Cache Components are disabled in `next.config.ts` because pages will read
  request-time SQLite data.
