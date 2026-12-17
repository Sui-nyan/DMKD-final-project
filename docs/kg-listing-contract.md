# KG listing contract

This document maps the read-only Python listing endpoint
(`knowledge-agent/house-a-domain/housing.py`, `app.py`) to the housing provider
contract in `lib/housing/port.ts`.

## Listing data status

Listings live in `knowledge-agent/house-a-domain/data/housing-listings.ttl`,
a synthetic prototype feed for development. `kg_store.py build` loads it into
the shared graph alongside the showroom data; each listing carries `h:house`
so HOUSE-A and HOUSE-B queries stay scoped to their own listings, and
`h:showroom` links it to the showroom tour collection resource. The showroom is
a model venue, so its address and coordinates are its own facts in the house
graph, not derived from listing records. If no `h:Listing` triples are loaded, the endpoint returns
`503 { "code": "listing_unavailable", ... }`.

Listings are read from two named graphs for the requested house scope:

- `https://example.org/taya/graph/shared`
- `https://example.org/taya/graph/{HOUSE-A|HOUSE-B}/formal`

The store snapshot is checked on every read. A stale snapshot or passed
publication boundary returns `409 { "code": "stale", ... }`, so the agent can
report a stale lookup instead of claiming there are no listings.

## RDF vocabulary

Namespace: `https://example.org/dmkd/housing#` (`h:` in the SPARQL queries).
Listing subject IRIs use `https://example.org/dmkd/housing/listing/{id}`, where
`{id}` matches `[A-Za-z0-9_-]{1,80}`.

| RDF fact | Provider field | Notes |
| --- | --- | --- |
| `?listing a h:Listing` | — | Required; a graph with no such triples is unavailable. |
| `h:house` | scope | `"HOUSE-A"` or `"HOUSE-B"`. The endpoint only returns listings for the requested house; untagged listings appear in every scope. |
| `h:showroom` | — | IRI of the showroom `d:TourCollection` resource (`.../taya/house-a/HOUSE-A` or `.../house-b/HOUSE-B`). Links the listing to the showroom venue and its address/coordinates; the endpoint does not use it for listing ranking. |
| `rdfs:label` (`en`, `zh-TW`, or plain) | `option.title` | Required; listings without a label are not returned. Language-tagged labels become a localized record. |
| `h:intent` | `intent` | `"buy"` or `"rent"`. Unknown/omitted stays unknown. |
| `h:priceAmount`, `h:currency` | `option.price.amount`, `.currency` | TWD amounts are numbers in New Taiwan dollars. Both are needed for a price object. |
| `h:period` | `option.price.period` | `"month"` for monthly rent or `"total"` for total purchase price. Omitted means the price basis is unknown. |
| `h:priceIncludes` | `option.price.includes` | One of `managementFee`, `utilities`, `parking`. Omitted predicate means inclusions are unknown; the sentinel literal `"none"` means known to include none (`[]`). |
| `h:location` | `option.location` | Display string; the ranker only does case-insensitive substring matching. |
| `h:summary` | `option.summary` | Display-only text. |
| `h:bedrooms`, `h:bathrooms`, `h:squareFeet` | `option.attributes.*` | Numeric. Missing values are unknown, never zero. |
| `h:availability` | `availability` | `"available"`, `"unavailable"` or `"unknown"`. Omitted/unknown makes a listing a near match, not unavailable. |
| `h:feature` -> `h:code`, `h:present` | `features[code]` | Supported codes: `parking`, `elevator`, `balcony`, `renovated`, `furnished`, `petFriendly`, `nearMrt`. `h:present` is a boolean literal. Omitted feature means unknown, not false. |
| `h:sourceId`, `h:lastVerified`, `h:factStatus` | `provenance.sourceId`, `.verifiedAt`, `.factStatus` | `factStatus` is `"confirmed"`, `"estimated"` or `"unknown"`. Missing provenance stays missing. |
| `h:tourId`, `h:tourUrl` | `tour` / `option.tourUrl` | Optional. The listing lookup also returns a tour object for `get_property_tour`; marker panoramas are not part of this contract. |

Example listing:

```turtle
@prefix h: <https://example.org/dmkd/housing#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<https://example.org/dmkd/housing/listing/L-001>
  a h:Listing ;
  rdfs:label "123 Xinyi Rd Sec 4"@en ;
  rdfs:label "信義路四段 123 號"@zh-TW ;
  h:intent "buy" ;
  h:priceAmount 32800000 ;
  h:currency "TWD" ;
  h:period "total" ;
  h:priceIncludes "none" ;
  h:location "Da'an District, Taipei City" ;
  h:availability "available" ;
  h:bedrooms 3 ;
  h:bathrooms 2 ;
  h:squareFeet 1500 ;
  h:feature [ h:code "parking" ; h:present true ] ;
  h:sourceId "mls-2026-01" ;
  h:lastVerified "2026-01-15T00:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> ;
  h:factStatus "confirmed" .
```

## Endpoints

The Python service serves both endpoints read-only and scoped by `house`
(`HOUSE-A` or `HOUSE-B`, default `HOUSE-A`):

- `GET /api/housing/candidates?house=HOUSE-A&limit=200&intent=buy`
  - `limit` is an integer from 1 to 200 (default 200).
  - `intent` is optional; omitted returns both intents. Listings with unknown
    intent are returned so they can be reported as unverified.
  - Response: `{ "items": HousingCandidate[], "total": number }`. `total` is
    the number of labelled listings matching the intent filter before `limit`.
- `GET /api/housing/listing?house=HOUSE-A&id=<listing IRI>`
  - Response: `{ "candidate": HousingCandidate | null, "tour": TourRef | null }`.
  - Unknown or malformed ids return `400 invalid_request`; a valid id with no
    listing returns `200` with `{ "candidate": null, "tour": null }`.

Errors:

- `400 { "code": "invalid_request", "error": "..." }`
- `409 { "code": "stale", "error": "..." }`
- `503 { "code": "listing_unavailable", "error": "..." }`

## Provider mapping and ranking rules

`lib/housing/kg-provider.ts` validates the wire payload with strict Zod
schemas, maps it to `HousingCandidate`, applies `HOUSING_TIMEOUT_MS`, and turns
HTTP failures into `HousingProviderError` codes (`stale`, `unavailable`,
`invalid_request`, `contract_mismatch`). The tool returns `error: "stale"` or
`"unavailable"` with `available: false` for those failures; a successful empty
`items` list with `available: true` means the listing graph was reachable and
nothing matched.

The deterministic ranker in `lib/housing/recommend.ts` owns all evaluation:

- Supported criteria: `intent`, `budget` (`min`, `max`, `period`, `includes`),
  `locations`, `minBedrooms`, `minBathrooms`, `minAreaSquareFeet`, `mustHave`,
  `prefer`.
- A strict match requires availability `"available"` and every hard criterion
  confirmed. Missing price, missing/other price period, missing inclusions when
  the customer required them, and missing facts are `"unverified"`, never
  `"matched"` or `"unmet"`.
- An explicit hard miss is `"unmet"`. Unavailable listings are excluded.
- Near matches (any unmet or unverified hard criterion) appear only when strict
  matches are fewer than three, capped at three, in a separate `near` tier.
- Preferences only order strict matches; unknown preferences get no positive
  credit and lose ties to a complete listing. Ties use natural id order.
- Unsupported criteria are not part of the tool schema (strict objects) and are
  reported as unevaluable by the bilingual prompt policy rather than silently
  ignored.

`HOUSING_PROVIDER=kg` serves this listing graph through the Python service;
`HOUSING_PROVIDER=stub` keeps the offline `data/housing.json` fixture.
