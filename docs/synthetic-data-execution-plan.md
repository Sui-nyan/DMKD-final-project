# Synthetic Apartment Data — Execution Plan

Status: **plan, not data.**

Companion to `synthetic-data-plan.md` and `synthetic-data-artifacts.md`. This file is the executable checklist: only do what is written here.

---

## Scope and locked decisions

Read `docs/synthetic-data-plan.md`, `docs/synthetic-data-artifacts.md`, and the base branch `origin/homematch-neo4j`.

The docs conflict in a few places. This plan locks these resolutions:

| Conflict | Resolution used below |
| --- | --- |
| Sun is “optional” in §3 / artifacts | **Include sun** — 6 records per unit, needed to reach the stated 45–55 synthetic rows. |
| §3.5 says community rows **2 / 4**, but lists 4 common fields plus 2 B-only fields | Honour the explicit 2 / 4 counts and the `7 / 9` terms-sheet roll-up: **A = management fee + garbage**, **B = elevator + shared area + staffing + meeting frequency**. |
| Documents: “6–8 per unit” vs “one per event lands at 8–10” | Use **one document per event**: A = 8 docs (including optional utility bill), B = 10 docs (including listing document). Hard cap 10 respected. |
| Maintenance events “in the same CSV”, but branch CSVs have fixed `IndoorRecord` columns | Keep existing expansion CSVs for records only. Add **`HomeMatch_Maintenance_Events.csv`** per unit for events. |
| Document path example omits `HomeMatch/` | Store actual repo-relative paths: `HomeMatch/neihu/documents/...` and `HomeMatch/daya/documents/...`. |
| Existing branch A has `pending_item` “補做排水口濾網清潔” | Do not modify branch-owned values. Event acceptance still expects A = 0 open `MaintenanceEvent`, B = 2. This pre-existing record remains untouched. |
| Lease covers “included items” | Lease may state the three existing branch booleans (`built_in_oven_included=true`, `refrigerator_included=false`, `countertop_included=true`). Add `source_doc` to those three existing records; do not change their values. |

**Not produced:** evidence/tour observation CSV (already present on base branch), location import (no real OSM/government input exists; never synthesize), branch-owned layout/dimensions/noise/humidity/fixtures/network/child-safety records, README/preview edits, answer key, separate consistency script.

---

## Step 1 — Prepare branch

1. Start from `origin/homematch-neo4j`; existing `HomeMatch/` files are only there.
2. Create a working branch from it, e.g. `synthetic-data`.
3. Preserve branch files; only append to:
   - `HomeMatch/neihu/HomeMatch_Indoor_Expansion.csv`
   - `HomeMatch/neihu/HomeMatch_Indoor_Import.cypher`
   - `HomeMatch/neihu/HomeMatch_Indoor_Queries.cypher`
   - `HomeMatch/daya/HomeMatch_Daya_Indoor_Expansion.csv`
   - `HomeMatch/daya/HomeMatch_Indoor_Import.cypher`
   - `HomeMatch/daya/HomeMatch_Indoor_Queries.cypher`
4. Create only these new files/directories:
   - `HomeMatch/neihu/HomeMatch_Maintenance_Events.csv`
   - `HomeMatch/neihu/HomeMatch_Documents.csv`
   - `HomeMatch/neihu/documents/*.md`
   - `HomeMatch/daya/HomeMatch_Maintenance_Events.csv`
   - `HomeMatch/daya/HomeMatch_Documents.csv`
   - `HomeMatch/daya/documents/*.md`

---

## Step 2 — New `IndoorRecord` rows

All rows: `data_origin: synthetic`, `scope` set in Cypher, non-empty `observation_conditions`. Field name is the final segment of `record_id`.

Condition codes:

- `S-H`: `模擬冬至與夏至晴天、無遮擋，累計窗面直射時數`
- `S-T`: `模擬冬至與夏至晴天，記錄窗面可直射時段`
- `T`: `模擬設備銘牌、能源標示與冬季帳單彙整`
- `T-COST`: `模擬12月至2月冬季用電帳單`
- `TERM-A`: `模擬現行租約條件，不對應實景現況`
- `TERM-B`: `模擬出售委託條件，不對應實景現況`
- `COMM`: `模擬社區規約與管委會公告，不對應實景現況`

Sun rows attach to new `IndoorObject` nodes under existing `Space` nodes: `subject_id = <record prefix before field>`, name `日照`.

### Neihu — property `DEMO-01` — 18 records

| Cluster | record_id | Value | Unit / type | Scope / target | Cond | source_doc |
| --- | --- | --- | --- | --- | --- | --- |
| sun | `DEMO-01:LIVING:SUN:direct_sun_hours_winter` | 1.5 | h / number | subject → `DEMO-01-LIVING` | S-H | — |
| sun | `DEMO-01:LIVING:SUN:direct_sun_hours_summer` | 2.5 | h / number | subject → `DEMO-01-LIVING` | S-H | — |
| sun | `DEMO-01:LIVING:SUN:sun_window_times` | `冬10:00-12:30 / 夏09:30-13:30` | — / text | subject → `DEMO-01-LIVING` | S-T | — |
| sun | `DEMO-01:MAIN-BEDROOM:SUN:direct_sun_hours_winter` | 2.0 | h / number | subject → `DEMO-01-MAIN-BEDROOM` | S-H | — |
| sun | `DEMO-01:MAIN-BEDROOM:SUN:direct_sun_hours_summer` | 3.5 | h / number | subject → `DEMO-01-MAIN-BEDROOM` | S-H | — |
| sun | `DEMO-01:MAIN-BEDROOM:SUN:sun_window_times` | `冬09:00-12:30 / 夏08:30-13:00` | — / text | subject → `DEMO-01-MAIN-BEDROOM` | S-T | — |
| thermal | `DEMO-01:THERMAL:heating_type` | `分離式冷暖氣` | — / text | property | T | — |
| thermal | `DEMO-01:THERMAL:heating_capacity_kw` | 5.2 | kW / number | property | T | — |
| thermal | `DEMO-01:THERMAL:energy_label` | `2級` | — / text | property | T | — |
| thermal | `DEMO-01:THERMAL:season_cost_twd` | 6800 | TWD / number | property | T-COST | `DEMO-01:DOC-08` |
| thermal | `DEMO-01:THERMAL:window_glazing` | `單層玻璃` | — / text | property | T | — |
| terms | `DEMO-01:TERMS:rent_twd` | 32000 | TWD/月 / number | property | TERM-A | `DEMO-01:DOC-01` |
| terms | `DEMO-01:TERMS:deposit_months` | 2 | 個月 / number | property | TERM-A | `DEMO-01:DOC-01` |
| terms | `DEMO-01:TERMS:min_lease_months` | 12 | 個月 / number | property | TERM-A | `DEMO-01:DOC-01` |
| terms | `DEMO-01:TERMS:pets_allowed` | false | — / boolean | property | TERM-A | `DEMO-01:DOC-01` |
| terms | `DEMO-01:TERMS:utilities_included` | false | — / boolean | property | TERM-A | `DEMO-01:DOC-01` |
| community | `DEMO-01:COMMUNITY:mgmt_fee_per_ping_twd` | 85 | TWD/坪·月 / number | building | COMM | `DEMO-01:DOC-02` |
| community | `DEMO-01:COMMUNITY:garbage_collection_times` | `每日19:00-20:30` | — / text | building | COMM | `DEMO-01:DOC-02` |

### Daya — property `DY-DEMO-01` — 20 records

| Cluster | record_id | Value | Unit / type | Scope / target | Cond | source_doc |
| --- | --- | --- | --- | --- | --- | --- |
| sun | `DY-DEMO-01:LIVING:SUN:direct_sun_hours_winter` | 2.5 | h / number | subject → `DY-DEMO-01-LIVING` | S-H | — |
| sun | `DY-DEMO-01:LIVING:SUN:direct_sun_hours_summer` | 4.0 | h / number | subject → `DY-DEMO-01-LIVING` | S-H | — |
| sun | `DY-DEMO-01:LIVING:SUN:sun_window_times` | `冬09:30-12:00 / 夏09:00-13:00` | — / text | subject → `DY-DEMO-01-LIVING` | S-T | — |
| sun | `DY-DEMO-01:RECEPTION:SUN:direct_sun_hours_winter` | 2.0 | h / number | subject → `DY-DEMO-01-RECEPTION` | S-H | — |
| sun | `DY-DEMO-01:RECEPTION:SUN:direct_sun_hours_summer` | 3.5 | h / number | subject → `DY-DEMO-01-RECEPTION` | S-H | — |
| sun | `DY-DEMO-01:RECEPTION:SUN:sun_window_times` | `冬10:00-12:00 / 夏09:30-13:00` | — / text | subject → `DY-DEMO-01-RECEPTION` | S-T | — |
| thermal | `DY-DEMO-01:THERMAL:heating_type` | `分離式冷暖氣` | — / text | property | T | `DY-DEMO-01:DOC-03` |
| thermal | `DY-DEMO-01:THERMAL:heating_capacity_kw` | 7.4 | kW / number | property | T | `DY-DEMO-01:DOC-03` |
| thermal | `DY-DEMO-01:THERMAL:energy_label` | `1級` | — / text | property | T | `DY-DEMO-01:DOC-03` |
| thermal | `DY-DEMO-01:THERMAL:season_cost_twd` | 7600 | TWD / number | property | T-COST | — |
| thermal | `DY-DEMO-01:THERMAL:window_glazing` | `雙層玻璃` | — / text | property | T | `DY-DEMO-01:DOC-03` |
| terms | `DY-DEMO-01:TERMS:asking_price_twd` | 15800000 | TWD / number | property | TERM-B | `DY-DEMO-01:DOC-01` |
| terms | `DY-DEMO-01:TERMS:first_listed_on` | `2026-03-15` | — / date | property | TERM-B | `DY-DEMO-01:DOC-01` |
| terms | `DY-DEMO-01:TERMS:price_change_count` | 1 | 次 / number | property | TERM-B | `DY-DEMO-01:DOC-01` |
| terms | `DY-DEMO-01:TERMS:occupancy_status` | `空置` | — / text | property | TERM-B | `DY-DEMO-01:DOC-01` |
| terms | `DY-DEMO-01:TERMS:handover_date` | `2027-01-31` | — / date | property | TERM-B | `DY-DEMO-01:DOC-01` |
| community | `DY-DEMO-01:COMMUNITY:has_elevator` | true | — / boolean | building | COMM | `DY-DEMO-01:DOC-02` |
| community | `DY-DEMO-01:COMMUNITY:shared_area_condition` | `良好` | — / text | building | COMM | `DY-DEMO-01:DOC-02` |
| community | `DY-DEMO-01:COMMUNITY:community_staffing` | `日間保全` | — / text | building | COMM | `DY-DEMO-01:DOC-02` |
| community | `DY-DEMO-01:COMMUNITY:meeting_frequency` | `每季一次` | — / text | building | COMM | `DY-DEMO-01:DOC-02` |

---

## Step 3 — `MaintenanceEvent` rows

Shared event condition: `模擬物業維護與交易登錄，不對應實景即時屋況`. All `data_origin: synthetic`; `resolved_at` null for open events; listing event has no `AFFECTS` edge.

### Neihu — 5 events

| event_id | kind | date | status | resolved_at | affects | cause | outcome | cost_twd | warranty_until | performed_by | responsible | source_doc |
| --- | --- | --- | --- | --- | --- | --- | --- | ---: | --- | --- | --- | --- |
| `DEMO-01:EVT-01` | leak | 2025-04-12 | resolved | 2025-04-19 | `DEMO-01-BATH-B` | 洗手盆下方給水接頭鬆脫滲水 | 更換給水接頭，複查未見滲水 | 4500 | 2026-04-19 | 合作水電行 | owner | `DEMO-01:DOC-03` |
| `DEMO-01:EVT-02` | pest | 2025-05-03 | resolved | 2025-05-03 | `DEMO-01-ENTRY` | 例行害蟲檢查 | 門縫與鞋櫃底部未見蟲害跡象，無需追蹤 | 1500 | — | 除蟲公司 | landlord | `DEMO-01:DOC-04` |
| `DEMO-01:EVT-03` | alteration | 2025-06-09 | resolved | 2025-07-04 | `DEMO-01-MAIN-BEDROOM` | 租約前更新主臥衣櫃與地板 | 更新衣櫃門板與超耐磨地板 | 86000 | 2027-07-04 | 室內裝修承商 | landlord | `DEMO-01:DOC-05` |
| `DEMO-01:EVT-04` | inspection | 2025-07-18 | resolved | 2025-07-18 | `DEMO-01-KITCHEN` | 租約前給排水與插座回路檢查 | 廚房給排水與接地插座檢查正常 | 2800 | — | 合作水電行 | landlord | `DEMO-01:DOC-06` |
| `DEMO-01:EVT-05` | repair | 2025-09-22 | resolved | 2025-09-22 | `DEMO-01-BATH-A` | 主衛浴排風扇異音與風量下降 | 更換排風扇並試運轉正常 | 7800 | 2027-09-22 | 家電行 | landlord | `DEMO-01:DOC-07` |

### Daya — 7 events

| event_id | kind | date | status | resolved_at | affects | cause | outcome | cost_twd | warranty_until | performed_by | responsible | source_doc |
| --- | --- | --- | --- | --- | --- | --- | --- | ---: | --- | --- | --- | --- |
| `DY-DEMO-01:EVT-01` | repair | 2024-10-14 | resolved | 2024-11-08 | `DY-DEMO-01-KITCHEN` | 廚房專用回路與配電箱老舊 | 更新廚房專用回路與配電箱 | 62000 | 2029-11-08 | 甲級電匠 | owner | `DY-DEMO-01:DOC-04` |
| `DY-DEMO-01:EVT-02` | pest | 2025-09-06 | resolved | 2025-09-06 | `DY-DEMO-01-KITCHEN` | 廚房排水孔出現蟑螂活動痕跡 | 噴藥與餌劑處理，複查未見活動 | 2200 | 2026-03-06 | 除蟲公司 | owner | `DY-DEMO-01:DOC-05` |
| `DY-DEMO-01:EVT-03` | alteration | 2025-11-03 | resolved | 2025-12-12 | `DY-DEMO-01-DRESS` | 出售前整理更衣間收納 | 更換更衣間層板與掛桿，維持開放式收納 | 48000 | 2027-12-12 | 室內裝修承商 | owner | `DY-DEMO-01:DOC-06` |
| `DY-DEMO-01:EVT-04` | inspection | 2026-01-20 | resolved | 2026-01-20 | `DY-DEMO-01-LIVING` | 出售前屋況檢查 | 地坪與牆面正常，發現客廳窗框膠條老化 | 3500 | — | 驗屋公司 | owner | `DY-DEMO-01:DOC-07` |
| `DY-DEMO-01:EVT-05` | repair | 2026-01-20 | open | null | `DY-DEMO-01-LIVING` | 客廳窗框膠條老化造成雨天窗台滲水 | 已列待修，尚未發包 | 0 | — | 未發包 | owner | `DY-DEMO-01:DOC-08` |
| `DY-DEMO-01:EVT-06` | listing | 2026-03-15 | resolved | 2026-03-15 | null | 委託出售並刊登 | 首次刊登，後續調整開價一次 | 0 | — | 房仲 | owner | `DY-DEMO-01:DOC-09` |
| `DY-DEMO-01:EVT-07` | leak | 2026-09-02 | open | null | `DY-DEMO-01-KITCHEN` | 廚房水槽排水管接頭重複滲漏 | 2026-08-10 首次修補後再次滲漏，待更換整段排水管 | 3500 | — | 合作水電行 | owner | `DY-DEMO-01:DOC-10` |

Expected open events: Neihu 0, Daya 2 (`EVT-05`, `EVT-07`).

---

## Step 4 — Documents

All files: zh-TW Markdown, ≤ half page, front matter `doc_id / property_id / doc_type / date / status`, H1 title, short prose, and one table containing only values already stored on records. `status: current` for all. Index CSV columns exactly: `doc_id,property_id,doc_type,date,path,covers`.

### Neihu — 8 documents

| doc_id | doc_type | date | title | file path | covers |
| --- | --- | --- | --- | --- | --- |
| `DEMO-01:DOC-01` | lease | 2025-08-01 | 租賃契約摘要 | `HomeMatch/neihu/documents/DEMO-01_DOC-01_lease.md` | 5 terms records + existing `built_in_oven_included`, `refrigerator_included`, `countertop_included` |
| `DEMO-01:DOC-02` | community_rules | 2025-08-01 | 社區規約摘要 | `HomeMatch/neihu/documents/DEMO-01_DOC-02_community_rules.md` | 2 community records |
| `DEMO-01:DOC-03` | maintenance | 2025-04-19 | 修繕紀錄：客用衛浴滲水 | `HomeMatch/neihu/documents/DEMO-01_DOC-03_maintenance.md` | `DEMO-01:EVT-01` |
| `DEMO-01:DOC-04` | maintenance | 2025-05-03 | 害蟲檢查紀錄：玄關 | `HomeMatch/neihu/documents/DEMO-01_DOC-04_maintenance.md` | `DEMO-01:EVT-02` |
| `DEMO-01:DOC-05` | maintenance | 2025-07-04 | 修繕紀錄：主臥衣櫃與地板 | `HomeMatch/neihu/documents/DEMO-01_DOC-05_maintenance.md` | `DEMO-01:EVT-03` |
| `DEMO-01:DOC-06` | maintenance | 2025-07-18 | 檢查紀錄：廚房給排水與插座 | `HomeMatch/neihu/documents/DEMO-01_DOC-06_maintenance.md` | `DEMO-01:EVT-04` |
| `DEMO-01:DOC-07` | maintenance | 2025-09-22 | 設備更換紀錄：主衛浴排風扇 | `HomeMatch/neihu/documents/DEMO-01_DOC-07_maintenance.md` | `DEMO-01:EVT-05` |
| `DEMO-01:DOC-08` | utility_bill | 2026-03-10 | 冬季電費帳單 | `HomeMatch/neihu/documents/DEMO-01_DOC-08_utility_bill.md` | `DEMO-01:THERMAL:season_cost_twd` |

### Daya — 10 documents

| doc_id | doc_type | date | title | file path | covers |
| --- | --- | --- | --- | --- | --- |
| `DY-DEMO-01:DOC-01` | disclosure | 2026-11-01 | 出售價格與屋況揭露表 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-01_disclosure.md` | 5 sale-terms records |
| `DY-DEMO-01:DOC-02` | community_rules | 2026-03-01 | 社區規約摘要 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-02_community_rules.md` | 4 community records |
| `DY-DEMO-01:DOC-03` | warranty | 2026-03-10 | 設備與保溫保證摘要 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-03_warranty.md` | B thermal records except `season_cost_twd` |
| `DY-DEMO-01:DOC-04` | maintenance | 2024-11-08 | 修繕紀錄：廚房專用回路與配電箱 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-04_maintenance.md` | `DY-DEMO-01:EVT-01` |
| `DY-DEMO-01:DOC-05` | maintenance | 2025-09-06 | 害蟲處理紀錄：廚房 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-05_maintenance.md` | `DY-DEMO-01:EVT-02` |
| `DY-DEMO-01:DOC-06` | maintenance | 2025-12-12 | 修繕紀錄：更衣間層板與掛桿 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-06_maintenance.md` | `DY-DEMO-01:EVT-03` |
| `DY-DEMO-01:DOC-07` | maintenance | 2026-01-20 | 檢查紀錄：出售前屋況 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-07_maintenance.md` | `DY-DEMO-01:EVT-04` |
| `DY-DEMO-01:DOC-08` | maintenance | 2026-01-20 | 待修紀錄：客廳窗框膠條 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-08_maintenance.md` | `DY-DEMO-01:EVT-05` |
| `DY-DEMO-01:DOC-09` | listing | 2026-03-15 | 出售委託刊登紀錄 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-09_listing.md` | `DY-DEMO-01:EVT-06` |
| `DY-DEMO-01:DOC-10` | maintenance | 2026-09-02 | 滲漏紀錄：廚房水槽排水管 | `HomeMatch/daya/documents/DY-DEMO-01_DOC-10_maintenance.md` | `DY-DEMO-01:EVT-07` |

Do not mention area, appliance age, original listing price, or any other number that has no record. Maintenance/event docs state only that event’s fields.

---

## Step 5 — CSV changes

1. Append the 18 Neihu records / 20 Daya records to existing expansion CSVs using their existing column headers only.
   - Neihu: keep `property_id`, `space_id`, `space_name`, `subject_id`, `subject_name`, `record_id`, `field`, `value`, `unit`, `value_type`, `observation_conditions`, `data_origin`.
   - Daya: keep its existing header including `conditions`; no new columns.
   - For property/building records leave `space_id`/`space_name` empty; use `subject_id` `<property>:THERMAL|TERMS|COMMUNITY`, `subject_name` as cluster label.
   - For sun rows fill existing space and create the new `SUN` object in Cypher.
   - `scope` and `source_doc` live in the Cypher rows, not the legacy CSVs.
2. Add `HomeMatch_Maintenance_Events.csv` per unit with columns:
   `property_id,event_id,kind,date,status,resolved_at,affects_space_id,cause,outcome,cost_twd,warranty_until,performed_by,responsible_party,data_origin,observation_conditions,source_doc`.
3. Add `HomeMatch_Documents.csv` per unit with the document table rows above.

---

## Step 6 — Append Cypher to existing `HomeMatch_Indoor_Import.cypher`

Per unit, append in this order:

1. **Sun block** — `UNWIND` 6 rows, `MERGE` Property and existing Space, `MERGE (o:IndoorObject {subject_id: row.subject_id}) SET o.name='日照'`, `MERGE (o)-[:HAS_RECORD]->(r)`, set `field/value/unit/value_type/observation_conditions/data_origin='synthetic'/scope='subject'`.
2. **Property/building records block** — `UNWIND` thermal + terms + community rows, `MERGE` Property, `MERGE (r:IndoorRecord {record_id})`, set fields plus `scope`, `source_doc`, then `MERGE (p)-[:HAS_RECORD]->(r)`.
3. **Neihu only** — set `source_doc='DEMO-01:DOC-01'` on existing records:
   - `DEMO-01:DEMO-KITCHEN:built_in_oven_included`
   - `DEMO-01:DEMO-KITCHEN:refrigerator_included`
   - `DEMO-01:DEMO-KITCHEN:countertop_included`
4. **MaintenanceEvent block** — one `UNWIND` per unit with all event fields; `MERGE (p:Property {property_id})`, `MERGE (e:MaintenanceEvent {event_id})`, set explicit event properties only, `MERGE (p)-[:HAS_EVENT]->(e)`; only where `affects_space_id` is non-null, `MATCH` the space under that property and `MERGE (e)-[:AFFECTS]->(s)`.
5. **Document block** — `UNWIND` document rows; `MERGE (p:Property)`, `MERGE (d:Document {doc_id})`, set `doc_type/date/status/title/path`, `MERGE (p)-[:HAS_DOCUMENT]->(d)`.
6. **Assertion edges** — for each `Document`, `MATCH (r:IndoorRecord {source_doc: d.doc_id})`, `MERGE (d)-[:ASSERTS]->(r)`. Do not create ASSERTS edges to events; schema only defines Document → IndoorRecord.

All blocks idempotent (`MERGE`), no changes to existing event/record values except the three `source_doc` additions.

---

## Step 7 — Append verification queries to `HomeMatch_Indoor_Queries.cypher`

Append the five acceptance queries from `docs/synthetic-data-plan.md` §7 verbatim:

1. event AFFECTS points at a real property space → expect 0 rows.
2. resolved event before event date → expect 0 rows.
3. open events per property → expect `DEMO-01: 0`, `DY-DEMO-01: 2`.
4. synthetic `IndoorRecord` missing `observation_conditions` → expect 0 rows.
5. `IndoorRecord.source_doc` with no matching `Document` → expect 0 rows.

No new script file.

---

## Step 8 — Verification

1. Counts:
   - Neihu: +18 IndoorRecords, +5 MaintenanceEvents, 8 docs.
   - Daya: +20 IndoorRecords, +7 MaintenanceEvents, 10 docs.
   - Totals: 38 new IndoorRecords + 12 events = 50 synthetic rows; 18 documents.
2. Static checks without adding a script:
   - Every `HomeMatch_Documents.csv` path exists.
   - Every `source_doc` value in CSVs/Cypher matches a `Document` row.
   - Every numeric/text claim in each Markdown table matches its named record/event field.
   - Event dates: resolved_at ≥ date; B listing 2026-03-15 after last renovation 2025-12-12 and inspection 2026-01-20; A all resolved; B open = `EVT-05`, `EVT-07`.
   - AFFECTS spaces exist under the same property.
3. If Neo4j is available, import via the existing branch scripts/container and run the appended queries; otherwise report Neo4j checks as not run. Do not modify Docker scripts.
