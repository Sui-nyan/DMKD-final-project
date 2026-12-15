# Synthetic Apartment Data — Artifact Summary

Companion to `synthetic-data-plan.md`, collapsed to the seven document types
that plan produces. Read this one for the shape of the deliverable; read the
plan for fields and rules.

---

## The seven types

| # | Type | What it is | Granularity | Format | Origin | Volume |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **Evidence sheet** | What the 360° tour actually shows: scenes, visible features, sightlines | per tour | CSV + Cypher observations | transcribed, real | 5–10 scenes, 15–25 observations each |
| 2 | **Measurement sheet** | Room dimensions, clearances, noise, sun, thermal, humidity, fixtures, network, child safety | per unit | CSV, one row per record | synthetic | ~37 (Neihu) / ~46 (Daya) |
| 3 | **History register** | Leaks, repairs, alterations, pest treatments, inspections, listing events | per unit | CSV rows + `MaintenanceEvent` Cypher | synthetic | 5 (Neihu) / 7 (Daya) |
| 4 | **Terms sheet** | Lease or sale terms plus building/community facts (fee, elevator, garbage, handover) | per unit | CSV rows, `scope:'property'\|'building'` | synthetic | 7 (Neihu) / 9 (Daya) |
| 5 | **Source documents** | The papers the rows were read off: lease/sale disclosure, community rules, maintenance record, warranty | per unit | zh-TW Markdown, ≤½ page each, plus `HomeMatch_Documents.csv` index | synthetic, but document-shaped | 6–8, hard cap 10 |
| 6 | **Location import** | POIs, MRT, bus, YouBike, liquefaction, flood | per unit | generated Cypher | imported, real | whatever 1.2 km returns |
| 7 | **Coverage & verification pack** | 60-question matrix, refusal list, assertion queries | per project | Markdown + `.cypher` | authored | 1 matrix, 5 queries |

## Roll-up

- **5 authored artifact types** (1–5), **1 generated** (6), **1 meta** (7).
- **~92 synthetic records** across the two units; ~40 tour observations.
- **~14 markdown documents** (6–8 per unit), each row pointing back via `source_doc`.
- **2 new node labels** in the whole design: `MaintenanceEvent`, `Document`.
- **0 new services, 0 new dependencies, 0 new Docker projects.**

Branch not final: only events, heating, community/terms, source documents and
optional sun-by-season are new work (~45–55 records). Layout, dimensions,
noise, humidity, fixtures, network and child safety stay with the branch and
are not re-valued here.

## How they connect

```
Tour ──▶ Evidence sheet ──┐
                          ├──▶ Property ──▶ Measurement sheet
Measurement sheet ────────┤            ├──▶ History register
Terms sheet ──────────────┤            ├──▶ Terms sheet
Source documents ─────────┘            └──▶ Location import
```

The evidence sheet is the only artifact the user can see in the panorama, so
it is the one that must not disagree with the rest. The source documents are
the only artifacts that look like real home-buying papers, so they are the
ones where a wrong number is most visible — every number in a document must
come from a record.

## Deliberately not a document type

| Not produced | Replaced by |
| --- | --- |
| Full document archive (monthly statements, one invoice per event, receipts, manuals) | 6–8 markdown documents per unit; each row cites one via `source_doc` |
| Vendor / contractor registry | `performed_by` string on an event |
| Building / district entity | `scope:'building'`, `District` from the real import |
| Complaint log | a record on `Space` |
| Per-question answer key | the coverage matrix marks available / partial / refused |
| Separate consistency script | assertion queries in the verification pack |
