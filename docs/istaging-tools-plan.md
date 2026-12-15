# iStaging tour tools — implementation plan

Port the useful half of the Da'an Park VR-tour agent (`route.ts` from another
project) into HomeMatch: the scene data seam, three read-only marker tools, and
tour results in the chat UI.

## Status

Implemented. `npx next typegen`, `npm run typecheck`, `npm run lint` and
`npm run build` all pass.

Remaining before it is visible in the app:

1. `HOUSING_PROVIDER=stub` in `.env` — the default is `none`, which disables
   every tool.
2. `GOOGLE_GENERATIVE_AI_API_KEY` for `/api/chat`.
3. A manual chat check: search → tour → marker, in both locales.

Not built, on purpose: camera control, the `/[locale]/tour/[slug]` viewer, RAG
and species photos. See *Scope* and *Shortcuts*.

## Scope

| In | Out |
| --- | --- |
| `TourSceneProvider` seam + fixture backend | Camera control (`navigate` / `rotate`) |
| `get_property_tour` returns panorama ids | `retrieve_rag_knowledge` (Neo4j GraphRAG) |
| `list_tour_markers`, `find_tour_marker`, `get_tour_marker` | `get_species_photo` (iNaturalist) |
| Tour rendering in `components/chat/tool-results.tsx` | An iframe viewer on `/[locale]/tour/[slug]` |
| Bilingual tool policy in `lib/agent/prompts/tools.ts` | Persistence / SQLite / Neo4j |

## Decisions

1. **The viewer is an opaque iframe.** iStaging's embed cannot be commanded from
   the page, so there is nothing to navigate to and nothing to rotate. The
   source file's `navigate_to_scene` and `rotate_to_marker` collapse into reads:
   panorama discovery moves into `get_property_tour`, and the scene tools only
   answer "what is in this tour / room / marker". Three tools, not four — two
   overlapping scene-listing tools would have been redundant.
2. **No server-side viewer state.** The source file kept
   `getCurrentPanoramaId` in module state; that is not request-isolated under
   concurrency or streaming. Every tool is a pure read keyed by explicit
   `tourId` / `panoramaId` / `markerId` values the model got from a previous
   tool result.
3. **Fixture data now, provider later.** `data/housing.json` is the listing
   source (`HOUSING_PROVIDER=stub`); tour scenes are an in-code fixture keyed by
   `tour_id`. A Neo4j or iStaging API backend only has to implement
   `TourSceneProvider`.
4. **The model-facing output is narrow.** Tool results expose ids, localized
   names, categories and a short description — never raw scene JSON or
   coordinates.

## Data

`data/housing.json` → `HousingOption`:

| JSON | Port field |
| --- | --- |
| `id` | `id` (stringified) |
| `address` | `title` |
| `city` / `state` / `zip` | `location` (`"Anytown, CA 12345"`) |
| `price` | `price.amount`, `currency: "USD"`, `period: "total"` |
| `bedrooms` / `bathrooms` / `square_feet` | `attributes` |
| `tour_id` | `TourRef.tourId` + `HousingOption.tourUrl` via `ISTAGING_EMBED_URL_TEMPLATE` |

Scene fixtures (`lib/housing/stub-tour-scenes.ts`) keyed by `tour_id`, three
panoramas each (living room, kitchen, bedroom) with 2–3 bilingual markers.
Marker `category` stays a language-neutral English code.

## Contract

```ts
// lib/housing/port.ts
export type TourMarker = {
  id: string;
  name: LocalizedText;
  category?: string[];
  description?: LocalizedText;
};
export type TourPanorama = { id: string; name: LocalizedText; markers: TourMarker[] };
export type TourScene = { tourId: string; panoramas: TourPanorama[]; embedUrl?: string };
export interface TourSceneProvider {
  getScene(tourId: string): Promise<TourScene | null>;
}
```

`TourRef` gains `tourId?: string`; `getTour` is the only bridge between the
listing id and the tour id.

## Tools

| Tool | Input | Output | Source equivalent |
| --- | --- | --- | --- |
| `get_property_tour` (changed) | `propertyId` | `{ tour, panoramas: [{ id, name, markerCount }] }` | — |
| `list_tour_markers` | `tourId`, `panoramaId?` | `{ markers }` for one panorama | `list_objects_in_scene` |
| `find_tour_marker` | `tourId`, `query` | `{ matches }` across all panoramas (cap 12) | `find_object` |
| `get_tour_marker` | `tourId`, `panoramaId?`, `markerId` | `{ marker }` | `rotate_to_marker` |

Each factory mirrors the existing ones: `tool()` + zod `inputSchema`, `try`
around the provider call, degrade to `[]`/`null` with a `console.error`.

## UI

- `components/chat/localized-text.ts` — `pickLocalizedText`, extracted from
  `property-card.tsx` so tour cards and property cards share it.
- `components/chat/tour-results.tsx` — renders `output-available` parts of the
  four tour tools: a tour link with panorama chips, marker cards for a room, a
  match list, and one marker card. Every payload is re-validated with the
  exported zod output schema, like `search_housing` already is.
- `components/chat/tool-results.tsx` — renders property groups and tour results
  in one stack; returns `null` only when neither has anything.
- New `Chat.tools` keys in both message catalogs: `tourLabel`, `scenesLabel`,
  `markersLabel`.

## Prompt

`lib/agent/prompts/tools.ts` gains, in both locales:

- the four tour tools with one line each;
- ids must come from a tool result, never be guessed;
- the tour opens in the customer's browser — never claim to have navigated,
  moved or rotated their view;
- describe only markers that were returned.

## Step budget

`stepCountIs(4)` is enough: `search_housing` → `get_property_tour` (which now
already carries panorama ids) → marker tool → answer. No change needed.

## Files touched

- `docs/istaging-tools-plan.md` (this file)
- `lib/housing/port.ts`, `index.ts`, `stub-provider.ts`, `stub-tour-scenes.ts` (*new*)
- `lib/agent/tools/{schemas,mappers,index,get-property-tour}.ts`
- `lib/agent/tools/{list-tour-markers,find-tour-marker,get-tour-marker}.ts` (*new*)
- `lib/agent/prompts/tools.ts`
- `app/api/chat/route.ts`
- `components/chat/{tool-results,property-card}.tsx`, `components/chat/localized-text.ts` (*new*), `components/chat/tour-results.tsx` (*new*)
- `messages/en.json`, `messages/zh-TW.json`

## Verification

`npx next typegen` → `npm run typecheck` → `npm run lint` → `npm run build`
(the API route and server config change).

## Shortcuts

- `shortcut: fixture currency is USD straight from data/housing.json and the
  search filters compare raw amounts, replace both with the real listing feed's
  currency` — the UI, prompt and schema descriptions still say NT$.
- `shortcut: scene fixtures are hand-written in lib/housing/stub-tour-scenes.ts,
  replace with an iStaging API or Neo4j scene backend behind TourSceneProvider`.
- `shortcut: tour ids are only reachable through get_property_tour, add a tourId
  field to the housing fixture if the real provider can list tours directly`.
