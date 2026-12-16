# HomeMatch Knowledge Graph — Data Sources

> 繁體中文版：[data-sources.zh-TW.md](./data-sources.zh-TW.md)

Reference list for the Neo4j housing knowledge graph. Each source maps to a
`(:DataSource { id, nameEn, nameZh, url, license, retrievedAt })` node, and every
imported node links back with `[:FROM_SOURCE]`.

Only **free and openly licensed** sources

- **Tier 0** — required for the v1 search (districts, MRT, listings).
- **Tier 1** — improves v1 results (schools, POIs, price history).
- **Tier 2** — later phases (transactions, hazards, market indices).

> Links checked on 2026-12-08. Several Taiwanese government sites block
> automated requests; if a link times out in a script, open it in a browser
> first. License notes are a practical summary, not legal advice — always
> confirm on the source page before redistributing data.

---

## A. Open data catalogs and platforms

| ID | English name | 中文名稱 | Operator | Link | What it provides | Graph use | Access |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-01 | Government Open Data Platform | 政府資料開放平臺 | 數位發展部 | <https://data.gov.tw/> | National catalog of government datasets: 實價登錄, 戶政, 行政區界, 學區, 交通 | Dataset discovery; `DataSource` registry | Free; each dataset lists its own open-data license |
| DS-02 | Taipei City Open Data Platform | 臺北市資料大平臺 | 臺北市政府資訊局 | <https://data.taipei/> | Taipei datasets: MRT, bus, YouBike, schools, parks, flood maps, construction permits | `MRTStation`, `POI`, `School`, `HazardZone` | Free; 政府資料開放授權條款 |
| DS-03 | Transport Data eXchange Platform (TDX) | 運輸資料流通服務平臺 | 交通部 | <https://tdx.transportdata.tw/> | National APIs for metro, rail, bus, bike, parking and traffic | `MRTLine`, `MRTStation`, `BusStop`, `POI` | Free with registered API key |
| DS-04 | Geographic Information Cloud Service Platform (TGOS) | 地理資訊圖資雲服務平臺 | 內政部 | <https://www.tgos.tw/> | Geocoding, address matching, administrative boundaries, map services | `Building.location`, address normalization | Free with registration; usage terms apply |

## B. Transactions, prices and land

| ID | English name | 中文名稱 | Operator | Link | What it provides | Graph use | Access |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-05 | Actual Price Registration Query Service | 不動產交易實價查詢服務網（實價登錄） | 內政部地政司 | <https://lvr.land.moi.gov.tw/> | Searchable actual transaction prices for sale, rent and presale | `Transaction` (Tier 2); price sanity checks | Free public query; no bulk download |
| DS-06 | Actual Price Registration Batch Data Supply System | 不動產成交案件實際資訊資料供應系統 | 內政部地政司 | <https://plvr.land.moi.gov.tw/> | Bulk 實價登錄; sale, rent and presale records | `Transaction`, `PriceIndex` (Tier 2) | Free Open Data tier with application and license; paid batch options excluded |
| DS-07 | Real Estate Information Platform | 內政部不動產資訊平台 | 內政部 | <https://pip.moi.gov.tw/> | House price index, rent statistics, affordability, social housing, mortgage data | `PriceIndex`, district market context | Free statistics and reports |

## C. Geography, boundaries, addressing and zoning

| ID | English name | 中文名稱 | Operator | Link | What it provides | Graph use | Access |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-08 | National Land Surveying and Mapping Center (NLSC) | 內政部國土測繪中心 | 內政部 | <https://www.nlsc.gov.tw/> | Administrative and village boundaries, doorplate positions, topographic and cadastral maps | `District`, `Village`, `boundaryWkt`, geocoding | Free open datasets; paid map products excluded |
| DS-09 | National Land Use Zoning Query System | 全國土地使用分區資料查詢系統 | 內政部國土管理署城鄉發展分署 | <https://luz.nlma.gov.tw/WEB/> | Urban and non-urban land-use zoning, 國土功能分區 | `Building.zoningCode` | Free reference only; not legal proof |
| DS-10 | Department of Household Registration | 內政部戶政司 | 內政部 | <https://www.ris.gov.tw/> | Population by village/li, household statistics, village/street/doorplate lookup | Population context, address validation | Free open data and online lookup |
| DS-11 | National Land Management Agency | 內政部國土管理署 | 內政部 | <https://www.nlma.gov.tw/> | Urban planning, building permits, social housing, seismic retrofit programs | `Building` context, district pipeline | Free public information |

## D. Transit, POIs and schools

| ID | English name | 中文名稱 | Operator | Link | What it provides | Graph use | Access |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-12 | Taipei Rapid Transit Corporation | 臺北捷運公司 | 臺北市政府 | <https://www.metro.taipei/> | MRT routes, station codes, timetables, ridership statistics | `MRTLine`, `MRTStation`, `NEAREST_STATION` | Free open data via DS-02 |
| DS-13 | OpenStreetMap | 開放街圖 | OSM contributors / OSM Foundation | <https://www.openstreetmap.org/> | POIs, roads, land use, public facilities worldwide | `POI`, `NEAR`, walkability | ODbL 1.0; attribution required |
| DS-14 | Overpass API / overpass turbo | Overpass API／Overpass Turbo | OSM community | <https://overpass-turbo.eu/> | Query OSM by bounding box and tag (e.g. `shop=supermarket`) | POI ingest pipeline | ODbL 1.0; respect rate limits |
| DS-15 | Taipei City Department of Education | 臺北市政府教育局 | 臺北市政府 | <https://www.doe.gov.taipei/> | School lists, enrollment, elementary/junior-high school districts (學區) | `School`, `IN_SCHOOL_ZONE` | Free open data via DS-02; zone polygons may need a request |
| DS-22 | Taipei City Park Basic Information | 臺北市公園基本資料 | 臺北市政府工務局公園路燈工程管理處 | <https://data.gov.tw/dataset/128366> | Park, green space and plaza records: name, type, region, coordinates, area, opening hours, facilities, play equipment, ecology and transit notes | `POI {kind:'park'}`, `NEAR` walkability | Free; 政府資料開放授權條款第 1 版. Bulk JSON at <https://parks.gov.taipei/parks/api/>; updated irregularly |

## E. Risk and environment (Tier 2)

| ID | English name | 中文名稱 | Operator | Link | What it provides | Graph use | Access |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-16 | Soil Liquefaction Potential Query System | 土壤液化潛勢查詢系統 | 經濟部地質調查及礦業管理中心 | <https://www.liquid.net.tw/> | Liquefaction potential by address or map | `HazardZone {kind:'liquefaction'}` | Free reference; not a site-specific survey |
| DS-17 | Geological Survey and Mining Management Agency | 經濟部地質調查及礦業管理中心 | 經濟部 | <https://www.gsmma.gov.tw/> | Geology, active faults, liquefaction, groundwater | `HazardZone {kind:'fault'}` | Free open datasets; paid maps excluded |
| DS-18 | Water Resources Agency Disaster Prevention Information Service | 經濟部水利署防災資訊服務網 | 經濟部水利署 | <https://fhy.wra.gov.tw/> | Flood potential maps, rainfall, river and alert data | `HazardZone {kind:'flood'}` | Free; reference only |
| DS-19 | Air Quality Monitoring Network | 環境部空氣品質監測網 | 環境部 | <https://airtw.moenv.gov.tw/> | AQI, PM2.5, PM10 and station data | District environmental quality | Free open data |
| DS-20 | Central Weather Administration | 交通部中央氣象署 | 交通部 | <https://www.cwa.gov.tw/> | Climate, rainfall, earthquakes, warnings | Environmental context | Free open data; paid products excluded |
| DS-23 | Taipei City Theft Cases by Month | 臺北市竊盜案件按月別 | 臺北市政府主計處 | <https://data.gov.tw/dataset/131025> | City-wide monthly theft time series: reported cases (total, general, motor vehicle, other), cases per 100k, suspects, crime population rate, cleared cases and clearance rate | `SafetyStat {kind:'theft'}`; city safety context | Free; 政府資料開放授權條款第 1 版. [CSV](https://tsis.dbas.gov.taipei/statis/webMain.aspx?sys=220&ymf=8701&kind=21&type=0&funid=a04003201&cycle=1&outmode=12&compmode=0&outkind=1&deflst=2&nzo=1) from the TSIS statistics database; updated monthly. City-wide only — no district or address granularity |

## F. Urban renewal (Tier 2)

| ID | English name | 中文名稱 | Operator | Link | What it provides | Graph use | Access |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-21 | Taipei City Urban Redevelopment Office | 臺北市都市更新處 | 臺北市政府 | <https://uro.gov.taipei/> | Approved urban renewal cases, renewal areas, reconstruction and maintenance projects | District pipeline, future supply | Free open data and public documents |

---

## V1 ingest order (Tier 0–1)

1. **Districts and boundaries** — DS-08 for geometry, DS-04/DS-08 for geocoding.
   Compute `ADJACENT_TO` offline from shared borders.
2. **MRT network** — DS-12 for station codes and routes, DS-03 for API access.
3. **POIs** — DS-22 for Taipei parks; DS-13/DS-14 for supermarkets, hospitals,
   markets and malls; DS-02/DS-03 for bus stops and YouBike.
4. **Schools and 學區** — DS-15 and DS-02. If zone polygons are not published,
   request them from the Education Department or digitize from official maps.
5. **Seed listings** — your own curated set, geocoded with DS-08 or DS-04.
   Use DS-05 only to sanity-check prices, not as a listing source.
6. **Source registry** — create one `DataSource` node per import with license,
   URL and retrieval date.

## Licensing and storage rules

| Source type | Rule |
| --- | --- |
| Government open data (DS-01, DS-02, DS-05–DS-12, DS-15, DS-18–DS-23) | 政府資料開放授權條款; free reuse with attribution. Check each dataset page — the license can differ. |
| Open API platforms (DS-03, DS-04) | Free with registration/API key; follow usage quotas and terms. |
| OpenStreetMap (DS-13, DS-14) | ODbL 1.0: attribute “© OpenStreetMap contributors”; share-alike applies if you distribute a derived database. |
| Transaction and hazard reference data (DS-05, DS-06, DS-16–DS-18) | Reference only, not legal proof. Store `source`, `asOf` and `confidence`. |
| Personal data (any source) | Minimize, hash identifiers, and never expose owner details to the model. |

## Known gaps before the first ingest

- **No free, license-clean feed of active listings.** Government open data does
  not publish live listings; use a hand-curated seed or an owned/partner feed.
- **School-zone polygons** are not always published as open geodata. Budget time
  for a data request or manual digitization.
- **Geocoding** at doorplate level may require a TGOS/NLSC registration or an
  application; store `geocodePrecision` and refuse to materialize `NEAR` edges
  below street level.
- **Transaction matching** is fuzzy: 實價登錄 addresses are coarser than listing
  addresses, so building-level matching needs normalization and manual review.
- **Crime statistics are city-wide only.** DS-23 has no district or address
  breakdown, so it can describe Taipei-wide trends but must not be used to rank
  or label individual districts or neighbourhoods as safe/unsafe.
- **Tier 0–1 cannot answer “is this a good price?”** — that needs DS-05/DS-06 and
  a comparable-sales model. Keep the agent's boundary honest until Tier 2.
