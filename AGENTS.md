<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

# DMKD / HomeMatch

AI home-search assistant: one Next.js 16.4.6 App Router app (React 19, MUI 9,
next-intl 4, AI SDK 7 + Gemini) plus a private Python KG sidecar under
`knowledge-agent/`. No CI.

## Commands

- `npm run dev` — Turbopack dev server; also regenerates the block above and
  `.next/types`. Keep that block in diffs.
- `npx next typegen` — generate route types before `npm run typecheck` on a fresh
  clone. `next-env.d.ts` imports gitignored `.next/types/routes.d.ts`, so typecheck
  fails until dev/build/typegen has run once.
- `npm run lint` (bare ESLint 9 flat config) · `npm run typecheck` (`tsc --noEmit`)
  · `npm run build`.
- `npm run test:kg` — KG contract/flow tests (`tsx --test`); `KG_CONTRACT=1` opts
  into live sidecar tests. `npm run test:housing` covers the deterministic
  recommendation ranker and tool. Don't claim a generic `npm test`.
- `GOOGLE_GENERATIVE_AI_API_KEY` is read only at request time (`/api/chat` returns
  503 without it), so builds don't need it.

## Locale routing (easy to break)

- `en` is unprefixed, `zh-TW` lives under `/zh-TW/...`; `proxy.ts` (Next 16's
  rename of middleware) negotiates `Accept-Language` / `NEXT_LOCALE`.
- Use `Link`/`useRouter`/`redirect`/`usePathname` from `@/i18n/navigation`, not
  `next/link`, for localized routes.
- Every page under `app/[locale]` must `await params`, call
  `setRequestLocale(resolveLocale(locale))`, and type props with
  `PageProps<"/[locale]/...">` (`LayoutProps` for layouts). `params` is a Promise.
- `app/[locale]/[...rest]/page.tsx` calls `notFound()`; new routes must live inside
  `app/[locale]/` or they hit the catch-all and 404.

## Copy and data

- UI strings live in `messages/en.json` + `messages/zh-TW.json`. `global.d.ts` types
  messages from `en.json`, so keys added only to `zh-TW.json` break typecheck.
- Canonical values stay language-neutral (enum codes, `{ en, "zh-TW" }` objects) and
  are translated at render time. HTML `lang` for `zh-TW` is `zh-Hant-TW`
  (`app/[locale]/layout.tsx`).

## UI

- The real UI is MUI (`@mui/material`, `sx` props, theme in
  `components/app-theme-provider.tsx`), wired via `AppRouterCacheProvider` from
  `@mui/material-nextjs/v16-appRouter`.
- `components.json`, Tailwind tokens in `app/globals.css` and `lib/utils.ts` (`cn`)
  are shadcn scaffold leftovers; there is no `components/ui/`. Follow the existing
  MUI code instead of inventing shadcn primitives (the README still says shadcn).

## Chat / agent

- `app/api/chat/route.ts` validates the request body (≤40 messages, ≤24k chars) and
  streams Gemini (`AGENT_MODEL`, default `gemini-flash-lite-latest`,
  `stepCountIs(5)`). The KG path short-circuits candidate selections before the
  model and binds showroom scope server-side.
- Housing tools exist only when a housing provider is configured
  (`HOUSING_PROVIDER=stub`). `lib/housing/index.ts` selects the housing and
  tour-scene providers; implement new backends in `lib/housing/` behind `port.ts`,
  never in the tool layer. `HOUSING_PROVIDER=neo4j` only logs a warning and disables
  tools — it is not implemented. Tour marker tools exist only when a tour-scene
  provider is present.
- Adding a tool touches `lib/agent/tools/schemas.ts`, `mappers.ts`, a new factory,
  `tools/index.ts`, and the bilingual policy in `lib/agent/prompts/tools.ts`.
- System prompts are hand-duplicated in `lib/agent/prompts/en.ts` and `zh-TW.ts`;
  prompt changes must land in both.
- `lib/env.ts`, `lib/housing`, `lib/agent/prompts`, `lib/agent/tools` are
  server-only — never import them from a `"use client"` component.
- Chat messages persist in tab-scoped `sessionStorage`; KG session pointers live
  in the in-process map in `lib/kg/sessions.ts` (run one `web` process). The
  Next app does not use SQLite yet; `knowledge-agent/` is the separate Python KG
  sidecar, not part of the Next build.

## Change style

Smallest complete diff; a one-liner that needs decoding is not small.

- Check every caller of the function you touch (grep), then fix the root cause once
  in the shared code.
- Reuse what exists: `LinkButton`, `SiteHeader`, `resolveLocale`, `cn`, and the
  `lib/housing/port.ts` seam. No new dependency or abstraction for a few lines; no
  "for later" options or config.
- Comment only the non-obvious why, in one line. A deliberate shortcut gets
  `shortcut: <limit>, <when to upgrade>`.
- Without a test runner, verification is `npx next typegen` → `npm run typecheck` →
  `npm run lint`; run `npm run build` for routing or server-component changes.
- Never cut input validation, error handling that prevents data loss, or
  accessibility.

## osm/ (separate subproject)

OpenStreetMap extract pipeline: `osm/scripts/extract_osm.py` (pyosmium) turns
`osm/data/taiwan-261207.osm.pbf` into typed N-Quads in a dedicated named graph,
using the generated ontology in `osm/ontology/osm.ttl`. Each feature has one
representative point and its raw tags as JSON; no geometry or relations (osm groupings). Not
part of the Next build or Docker context; the PBF and extracted N-Quads are
gitignored. `osm/scripts/check_osm.py` loads both into a temporary Oxigraph
store and runs integrity, subclass and cross-graph distance checks. Run with
`uv run --with osmium --with pyoxigraph` from `osm/`; details in
`osm/data/OSM.md`. Don't wire it into the app or run it as part of normal dev.
