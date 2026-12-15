# Synthetic Apartment Data — Build Plan

Status: **plan, not data.** Nothing here is written yet.

Scope: the two iStaging tours already on `origin/homematch-neo4j` —
A = Neihu (`NH01` tour, `DEMO-01` records), B = Daya (`DY01`, `DY-DEMO-01`).
Two **fictional** units; tenure is assigned for demo contrast (A monthly
rental, B sale), not a claim about the real listings. Extends the graph idiom
already on the branch (`Property → Space → IndoorObject → IndoorRecord`)
rather than inventing a second schema.

Non-goal: answering all 60 questions in `ref/`. Target is 47 answerable,
6 partial, 7 deliberately refused.

Branch status: the branch data is **not final**, so this plan only builds
categories the branch has no version of. Branch-owned clusters are marked
"on hold" in §3 and are not re-valued here.

Why this shape: the branch already contains 170–200 synthetic records per
property across 106–108 distinct fields, and they are already deliberately
non-uniform (one set leans furniture and circulation, the other storage and
appliances). The room/inventory layer is therefore a **template**, not a thing
to design. What is missing is time — history — plus a few categories the
template never touched; those are the only ones built here (§3).

---

## 1. Ground truth available before writing anything

| Source | What it gives | Artifact type |
| --- | --- | --- |
| Two iStaging tours | Scene list, visible features, room count, layout | **Observation sheet** (transcribed, real) |
| `origin/homematch-neo4j` | Node/relationship idiom, 106 field names, `data_origin` + `observation_conditions` convention, working Cypher queries | **Reference**, not data |
| `ref/qa60.html` | 60 questions in 10 clusters + the ontology framing (space, object, event, observation, assertion, sale terms, source) | **Coverage matrix** (doc) |
| `ref/Questions.txt` | 16 environment/comfort questions — the sharp test set | subset of the matrix |
| OSM import (other machine, all Taipei) | POI, MRT, bus, YouBike | **Location sheet** (generated, never authored) |
| Government open data (DS-16/18) | Liquefaction, flood | **Location sheet** |

No POI, transit or hazard fact is ever synthesized. If the import is late, the
questions that depend on it are marked unavailable, not filled in.

---

## 2. The two schema additions

### `(:MaintenanceEvent)`

Needed because every existing record is a *state of a thing*. Fields such as
`defect_type`, `repair_action`, `rechecked_on` hold exactly one defect. The
questions ask for several, with causes and outcomes.

| Element | Value |
| --- | --- |
| Label | `MaintenanceEvent` |
| Relationships | `(:Property)-[:HAS_EVENT]->(:MaintenanceEvent)`, `(:MaintenanceEvent)-[:AFFECTS]->(:Space)` |
| Keys | `event_id` (`<property_id>:EVT-01`) |
| Fields | `kind` (`leak` / `repair` / `alteration` / `pest` / `inspection` / `listing`), `date`, `status` (`open` / `resolved`), `resolved_at` (null while open), `cause`, `outcome`, `cost_twd`, `warranty_until`, `performed_by`, `responsible_party` |
| Provenance | `data_origin: 'synthetic'`, `observation_conditions` one line |
| Artifact | one `UNWIND` block appended to the property's `Import.cypher` |

Deliberately not modeled: `Vendor` (a string), `Complaint` (a record on
`Space`), `Building` (use `scope:'building'`).

```cypher
// shape only
UNWIND [{event_id:'DEMO-01:EVT-01', kind:'leak', date:'2024-03-18',
         status:'resolved', cause:'failed shower tray seal',
         outcome:'floor and tray resealed', cost_twd:42000,
         warranty_until:'2026-03-18', performed_by:'plumber A',
         responsible_party:'owner', data_origin:'synthetic'}] AS row
MERGE (p:Property {property_id:'DEMO-01'})
MERGE (e:MaintenanceEvent {event_id: row.event_id})
SET e += row
MERGE (p)-[:HAS_EVENT]->(e);
```

### `(:Document)`

Same reason as events: real questions are answered *from a piece of paper*,
and the demo should be able to say which one. A markdown file is the original;
the row is what was read off it.

| Element | Value |
| --- | --- |
| Label | `Document` |
| Relationships | `(:Property)-[:HAS_DOCUMENT]->(:Document)`, `(:Document)-[:ASSERTS]->(:IndoorRecord)` |
| Keys | `doc_id` (`<property_id>:DOC-01`) |
| Fields | `doc_type` (`lease` / `disclosure` / `community_rules` / `maintenance` / `warranty` / `utility_bill` / `listing`), `date`, `status`, `path`, `title` |
| Provenance | file lives in the repo; `path` is repo-relative so the app can link to it |
| Artifact | one optional `UNWIND` block, and a `source_doc` string on every record the document supports |

```cypher
// shape only
UNWIND [{doc_id:'DEMO-01:DOC-03', doc_type:'maintenance', date:'2025-02-11',
         status:'current', title:'修繕紀錄', path:'neihu/documents/DEMO-01_DOC-03_maintenance.md'}] AS row
MERGE (p:Property {property_id:'DEMO-01'})
MERGE (d:Document {doc_id: row.doc_id})
SET d += row
MERGE (p)-[:HAS_DOCUMENT]->(d);
```

Until the branch schema settles, the only hard requirement is the
`source_doc` string on rows plus the markdown file. The node and edges are a
one-block import later.

---

## 3. Record clusters

Per-cluster: what the artifact is, how many rows, which questions it closes,
and who produces it. Counts are per unit unless stated.

**New vs on hold.** Since the branch is not final, only these are built here:
events (§3.3), heating & insulation (thermal rows in §3.2), community & terms
(§3.4–3.5), source documents (§3.7), and optionally sun by season. Layout
counts, dimensions, the noise matrix, humidity, fixtures, network and child
safety are branch-owned — on hold, not re-valued.

### 3.1 Tour observation sheet — *real evidence*

| | |
| --- | --- |
| Artifact | CSV (`scene_id, scene_name, scene_type, feature, visual_evidence, source_url`) + Cypher block |
| Rows | every scene the tour exposes (expect 5–10), plus 15–25 observations per tour |
| Produced by | a person walking the tour, not a model |
| Questions | 5, 8, 9, 15, 17, 19, 24, 32 (partial) |
| Rule | describe only what is visible; `data_origin:'tour_observation'`. The tour shows the kitchen and its adjacent area, so unseen rooms are unconstrained — just don't contradict a visible scene. |

### 3.2 Indoor record expansion — *synthetic measurements*

One row per record, existing field names, time-of-day encoded in
`observation_conditions` rather than in new field names.

| Sub-cluster | Rows (A / B) | Fields | Questions |
| --- | --- | --- | --- |
| Layout & room count | 4 / 5 | `bedrooms_count`, `living_rooms_count`, `bathrooms_count`, `kitchens_count` | 1, 5, 28 |
| Dimension & fit | 6 / 8 | reuse `room_width_cm`, `room_length_cm`, `desk_width_cm`, clearances | 2, 6, 7 |
| Noise matrix | 8 / 8 | `sound_level_dba` × (weekday peak / night / weekend × window open/closed) at property level; `sound_level_dba` per room closed | 26, 27 |
| Sun | 6 / 6 | `direct_sun_hours_winter`, `direct_sun_hours_summer`, `sun_window_times` | 15, 17 |
| Thermal | 5 / 5 | `heating_type`, `heating_capacity_kw`, `energy_label`, `season_cost_twd`, `window_glazing` | 20, 21, 23, 43 |
| Humidity | 2 / 2 | `relative_humidity_pct` per season, existing name | 25 |
| Fixtures | 4 / 4 | `dynamic_pressure_kpa`, `drain_duration_s` for the fixtures not yet covered | 39, 42 |
| Network | 2 / 2 | `download_mbps`, `has_wired_ethernet` per workspace | 40 |
| Child safety | 0 / 6 | `stair_step_count`, `stair_riser_cm`, `stair_gate_possible`, `balcony_guard_height_cm`, `guard_gap_cm`, `furniture_anchored` | 32 |
| **Subtotal** | **37 / 46** | | |

### 3.3 Event register — *history*

| | |
| --- | --- |
| Artifact | rows in the same CSV (kind = `event`) + one Cypher block with `HAS_EVENT` / `AFFECTS` |
| Rows | 5 (A) / 7 (B) |
| Composition | A: one resolved leak, one renovation, one inspection, one pest check, one appliance replacement. B: one rewire, one recurring leak (open), one pest treatment, one alteration, one inspection, one unresolved defect, one listing event. |
| Questions | 37, 42, 44, 45 (partial), 46, 47, 58 (partial), 59 |
| Rule | dates must be causally ordered; A has no open event, B has two (that is the comparison); an event may not cite a `Space` that does not exist. |

### 3.4 Terms sheet — *lease or sale terms*

Uniform `IndoorRecord`s on `Property` with `scope:'property'`.

| | |
| --- | --- |
| Artifact | CSV rows, no new label |
| Rows | 5 / 5 |
| A fields | `rent_twd`, `deposit_months`, `min_lease_months`, `pets_allowed`, `utilities_included` |
| B fields | `asking_price_twd`, `first_listed_on`, `price_change_count`, `occupancy_status`, `handover_date` |
| Questions | 14 (partial), 58 (partial), 59, 60 (partial) |

### 3.5 Building & community sheet — *shared facts*

`scope:'building'` records on `Property`. B only; A gets two.

| | |
| --- | --- |
| Artifact | CSV rows |
| Rows | 2 / 4 |
| Fields | `mgmt_fee_per_ping_twd`, `garbage_collection_times`, `has_elevator`, `shared_area_condition` (B adds `community_staffing`, `meeting_frequency`) |
| Questions | 48, 50, 51 |

### 3.6 Location sheet — *generated, never authored*

| | |
| --- | --- |
| Artifact | generated CSV from OSM/gov import: `poi_id, category, name, distance_m` and `hazard_id, kind, level` |
| Rows | whatever the 1.2 km radius returns; never curated by hand |
| Rule | store distance, not walk minutes. Straight-line distance is honest; a fabricated walk time is not. |
| Questions | 53, 54, 57 |

### 3.7 Source documents — *authored markdown*

The rows are what a graph can query; the documents are what a buyer would
actually be handed. Keep the originals, but only the common ones.

| | |
| --- | --- |
| Artifact | one zh-TW `.md` per document under `<unit>/documents/`, plus an index `HomeMatch_Documents.csv` (`doc_id, property_id, doc_type, date, path, covers`) |
| Format | ≤½ page; front matter `doc_id / property_id / doc_type / date / status`; body is prose plus one table of the numbers it states |
| Rows | **6–8 per unit**, hard cap 10 |
| Neihu documents | lease, community rules, maintenance record (all 5 events), optional one utility bill |
| Daya documents | sale price/disclosure sheet, community rules, maintenance record (all 7 events), warranty/appliance sheet |
| Questions | the same ones the rows they narrate close: 14, 20–23, 43–51, 58–60 |
| Rule | a document may only state a number that also exists as a record; each such record carries `source_doc` = that `doc_id` |

Why 6–8 and not 20: three structural papers plus one per event already lands
at 8–10. Twenty would mean one invoice per event *and* monthly statements
*and* manuals — more files, no new answers. **10 is the ceiling.** The
document node/edges are optional until the branch schema settles (§2); the
markdown and the `source_doc` string are not.

| Doc type | Used by | Covers |
| --- | --- | --- |
| lease | A | rent, deposit, term, pets, utilities, included items |
| disclosure / price sheet | B | asking price, listing dates, occupancy, handover, area |
| community rules | A, B | fee, garbage, elevator, shared space, meetings, staffing |
| maintenance record | A, B | every event: date, cause, outcome, cost, warranty, who |
| warranty / appliance sheet | B | heating type and capacity, efficiency, appliance age |
| utility bill (optional) | A | one seasonal cost figure behind `season_cost_twd` |

---

## 4. Coverage target

| Group | Qs | Answerable | Partial | Refused |
| --- | --- | --- | --- | --- |
| 1 Space & circulation | 1–9 | 9 | 0 | 0 |
| 2 Storage | 10–14 | 4 | 1 | 0 |
| 3 Environment | 15–27 | 12 | 1 | 0 |
| 4 Future | 28–32 | 4 | 1 | 0 |
| 5 Renovation | 33–37 | 2 | 3 | 0 |
| 6 Utilities | 38–43 | 6 | 0 | 0 |
| 7 Condition | 44–47 | 3 | 0 | 1 |
| 8 Community | 48–51 | 3 | 0 | 1 |
| 9 Surroundings | 52–57 | 3 | 0 | 3 |
| 10 Sale & handover | 58–60 | 1 | 0 | 2 |
| **Total** | **60** | **47** | **6** | **7** |

Refused by design, not by omission: structural safety (45), neighbour
patterns (49), development plans (52), second-vehicle parking (55), area
safety (56), sale reason (58), handover certainty (60). For these the agent
answers "not documented — verify with X". That is a feature of the demo and it
costs zero records.

---

## 5. Rules that keep the data believable

1. **Reuse field names verbatim** (`sound_level_dba`, not `noise_db`). New
   names are a last resort; a repeated record with different
   `observation_conditions` is the established pattern.
2. **No free text** except `cause` / `outcome` on events. Everything else is a
   code, number or unit.
3. **Every synthetic record carries** `data_origin:'synthetic'` and a one-line
   `observation_conditions` describing the fictional test conditions.
4. **Do not contradict a visible scene.** The tour shows the kitchen and the
   area next to it; bedrooms, bathrooms and storage are unseen and free. Room
   count does not have to equal the scene count.
5. **Only one unit has open issues.** A resolved history with nothing
   outstanding; B two open items. Otherwise comparison questions have no
   polarity.
6. **Dates are causal.** Repairs after the leak, inspection after the repair,
   listing after the last renovation.
7. **No claim about a real business.** Both units are fictional; only the tour
   URL and visible layout are real.
8. **One source of truth per number.** A markdown document may only state a
   value that also exists as a record; that record carries `source_doc`. A
   document citing a fact with no record, or a record citing a missing
   document, is a bug.

---

## 6. File layout

Follow the branch convention rather than inventing one:

```
HomeMatch/
  neihu/                              # A — tour NH01, records DEMO-01
    HomeMatch_Indoor_Expansion.csv    # 3.2–3.5 records, one row each
    HomeMatch_Indoor_Import.cypher    # UNWIND blocks, idempotent MERGE
    HomeMatch_Indoor_Queries.cypher   # demo + verification queries
    HomeMatch_Tour_Observations.csv   # 3.1
    HomeMatch_Documents.csv           # 3.7 index
    documents/DEMO-01_DOC-01_lease.md # one markdown file per document
  daya/                               # B — tour DY01, records DY-DEMO-01
    (same six files)
  location/HomeMatch_Location_Import.cypher  # 3.6, generated
```

One Neo4j container, four `Property` nodes. No new Docker project.

---

## 7. Acceptance checks

These go in `Queries.cypher`, not in a script:

```cypher
// every event points at a real space
MATCH (e:MaintenanceEvent)-[:AFFECTS]->(s:Space) WHERE NOT (s)<-[:HAS_SPACE]-(:Property)
RETURN e.event_id;                       // expect 0 rows
// no repair before its leak
MATCH (e:MaintenanceEvent) WHERE e.resolved_at IS NOT NULL AND e.resolved_at < e.date
RETURN e.event_id;                       // expect 0 rows
// open events are the intended difference between the units
MATCH (p:Property)-[:HAS_EVENT]->(e:MaintenanceEvent {status:'open'})
RETURN p.property_id, count(e);          // expect A 0, B 2
// every synthetic record declares its conditions
MATCH (r:IndoorRecord {data_origin:'synthetic'})
WHERE r.observation_conditions IS NULL OR r.observation_conditions = ''
RETURN r.record_id;                      // expect 0 rows
// every record that cites a document points at one that exists
MATCH (r:IndoorRecord)
WHERE r.source_doc IS NOT NULL
  AND NOT EXISTS { MATCH (:Document {doc_id: r.source_doc}) }
RETURN r.record_id;                      // expect 0 rows
```

A demo is judged on three counts, leaks, noise and "can I work from here".
If those three answers are coherent, the rest is decoration.

---

## 8. Out of scope

- Answering the 7 refused questions with invented data.
- `Vendor`, `Building`, `District`, `Room`, `Complaint`, `HazardZone` nodes.
  Strings, scopes, or real imports instead. (`Document` is the one addition;
  §2 and §3.7.)
- A full document archive: monthly statements, one invoice per event,
  receipts, manuals. 6–8 markdown documents per unit is the ceiling.
- Per-fixture × per-hour measurement matrices beyond the noise cluster.
- Neighbour demographics, area-safety scores, structural verdicts.
- Live listings, comparable-sales modelling, price indices.
- A zh-TW twin of this document (write one only if the team asks).
