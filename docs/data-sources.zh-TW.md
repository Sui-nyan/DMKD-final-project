# HomeMatch 知識圖譜 — 資料來源

> English version: [data-sources.md](./data-sources.md)

本文件是 Neo4j 房地產知識圖譜的資料來源清單。每個來源對應一個
`(:DataSource { id, nameEn, nameZh, url, license, retrievedAt })` 節點，所有
匯入的節點都以 `[:FROM_SOURCE]` 連回來源。


- **第 0 級** — 第一版搜尋必需（行政區、捷運、房源）。
- **第 1 級** — 提升第一版結果（學校、生活機能、價格歷史）。
- **第 2 級** — 後續階段（成交、災害、市場指數）。

> 連結檢查日期：2026-12-08。部分臺灣政府網站會阻擋自動化請求；若程式中連線
> 逾時，請先用瀏覽器開啟。授權說明僅為實務摘要，不構成法律意見——對外散布資料
> 前，請務必回到來源頁面確認。

---

## A. 開放資料目錄與平台

| 編號 | 英文名稱 | 中文名稱 | 營運機關 | 連結 | 提供內容 | 圖譜用途 | 取得方式 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-01 | Government Open Data Platform | 政府資料開放平臺 | 數位發展部 | <https://data.gov.tw/> | 全國政府資料集目錄：實價登錄、戶政、行政區界、學區、交通 | 資料集探索；`DataSource` 登錄 | 免費；各資料集標示其開放資料授權 |
| DS-02 | Taipei City Open Data Platform | 臺北市資料大平臺 | 臺北市政府資訊局 | <https://data.taipei/> | 臺北市資料集：捷運、公車、YouBike、學校、公園、淹水圖、建照 | `MRTStation`、`POI`、`School`、`HazardZone` | 免費；政府資料開放授權條款 |
| DS-03 | Transport Data eXchange Platform (TDX) | 運輸資料流通服務平臺 | 交通部 | <https://tdx.transportdata.tw/> | 全國捷運、鐵路、公車、自行車、停車與交通 API | `MRTLine`、`MRTStation`、`BusStop`、`POI` | 免費，需註冊 API 金鑰 |
| DS-04 | Geographic Information Cloud Service Platform (TGOS) | 地理資訊圖資雲服務平臺 | 內政部 | <https://www.tgos.tw/> | 地理編碼、地址比對、行政界線、地圖服務 | `Building.location`、地址正規化 | 免費註冊；須遵守使用條款 |

## B. 成交、價格與土地

| 編號 | 英文名稱 | 中文名稱 | 營運機關 | 連結 | 提供內容 | 圖譜用途 | 取得方式 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-05 | Actual Price Registration Query Service | 不動產交易實價查詢服務網（實價登錄） | 內政部地政司 | <https://lvr.land.moi.gov.tw/> | 可查詢成屋、租賃與預售屋實際成交價格 | `Transaction`（第 2 級）；價格合理性檢查 | 免費公開查詢；不提供批次下載 |
| DS-06 | Actual Price Registration Batch Data Supply System | 不動產成交案件實際資訊資料供應系統 | 內政部地政司 | <https://plvr.land.moi.gov.tw/> | 批次實價登錄；買賣、租賃與預售紀錄 | `Transaction`、`PriceIndex`（第 2 級） | 免費 Open Data 層級，需申請與授權；不含付費批次方案 |
| DS-07 | Real Estate Information Platform | 內政部不動產資訊平台 | 內政部 | <https://pip.moi.gov.tw/> | 房價指數、租金統計、負擔能力、社會住宅、房貸資料 | `PriceIndex`、區域市場脈絡 | 免費統計與報告 |

## C. 地理、行政界線、地址與土地使用分區

| 編號 | 英文名稱 | 中文名稱 | 營運機關 | 連結 | 提供內容 | 圖譜用途 | 取得方式 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-08 | National Land Surveying and Mapping Center (NLSC) | 內政部國土測繪中心 | 內政部 | <https://www.nlsc.gov.tw/> | 行政與村里界線、門牌位置、地形圖與地籍圖 | `District`、`Village`、`boundaryWkt`、地理編碼 | 免費開放資料集；不含付費圖資產品 |
| DS-09 | National Land Use Zoning Query System | 全國土地使用分區資料查詢系統 | 內政部國土管理署城鄉發展分署 | <https://luz.nlma.gov.tw/WEB/> | 都市與非都市土地使用分區、國土功能分區 | `Building.zoningCode` | 免費，僅供參考；不具法律證明效力 |
| DS-10 | Department of Household Registration | 內政部戶政司 | 內政部 | <https://www.ris.gov.tw/> | 各村（里）人口、戶籍統計、村里街路門牌查詢 | 人口脈絡、地址驗證 | 免費開放資料與線上查詢 |
| DS-11 | National Land Management Agency | 內政部國土管理署 | 內政部 | <https://www.nlma.gov.tw/> | 都市計畫、建築執照、社會住宅、耐震補強計畫 | `Building` 脈絡、區域開發案 | 免費公開資訊 |

## D. 交通、生活機能與學校

| 編號 | 英文名稱 | 中文名稱 | 營運機關 | 連結 | 提供內容 | 圖譜用途 | 取得方式 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-12 | Taipei Rapid Transit Corporation | 臺北捷運公司 | 臺北市政府 | <https://www.metro.taipei/> | 捷運路線、車站代碼、時刻表、運量統計 | `MRTLine`、`MRTStation`、`NEAREST_STATION` | 透過 DS-02 免費開放資料 |
| DS-13 | OpenStreetMap | 開放街圖 | OSM 貢獻者／OSM 基金會 | <https://www.openstreetmap.org/> | 全球 POI、道路、土地使用、公共設施 | `POI`、`NEAR`、步行便利性 | ODbL 1.0；需標示來源 |
| DS-14 | Overpass API / overpass turbo | Overpass API／Overpass Turbo | OSM 社群 | <https://overpass-turbo.eu/> | 依邊界框與標籤查詢 OSM（例如 `shop=supermarket`） | POI 匯入流程 | ODbL 1.0；請遵守速率限制 |
| DS-15 | Taipei City Department of Education | 臺北市政府教育局 | 臺北市政府 | <https://www.doe.gov.taipei/> | 學校名單、招生、國小／國中學區 | `School`、`IN_SCHOOL_ZONE` | 透過 DS-02 免費開放資料；學區多邊形可能需要申請 |
| DS-22 | Taipei City Park Basic Information | 臺北市公園基本資料 | 臺北市政府工務局公園路燈工程管理處 | <https://data.gov.tw/dataset/128366> | 公園、綠地與廣場基本資料：名稱、類型、行政區、經緯度、面積、開放時間、設施、遊具、生態與交通說明 | `POI {kind:'park'}`、`NEAR`、步行便利性 | 免費；政府資料開放授權條款第 1 版。批次 JSON：<https://parks.gov.taipei/parks/api/>；不定期更新 |

## E. 風險與環境（第 2 級）

| 編號 | 英文名稱 | 中文名稱 | 營運機關 | 連結 | 提供內容 | 圖譜用途 | 取得方式 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-16 | Soil Liquefaction Potential Query System | 土壤液化潛勢查詢系統 | 經濟部地質調查及礦業管理中心 | <https://www.liquid.net.tw/> | 依地址或地圖查詢土壤液化潛勢 | `HazardZone {kind:'liquefaction'}` | 免費參考；非基地專案調查 |
| DS-17 | Geological Survey and Mining Management Agency | 經濟部地質調查及礦業管理中心 | 經濟部 | <https://www.gsmma.gov.tw/> | 地質、活動斷層、土壤液化、地下水 | `HazardZone {kind:'fault'}` | 免費開放資料集；不含付費圖資 |
| DS-18 | Water Resources Agency Disaster Prevention Information Service | 經濟部水利署防災資訊服務網 | 經濟部水利署 | <https://fhy.wra.gov.tw/> | 淹水潛勢圖、雨量、河川與警報資料 | `HazardZone {kind:'flood'}` | 免費；僅供參考 |
| DS-19 | Air Quality Monitoring Network | 環境部空氣品質監測網 | 環境部 | <https://airtw.moenv.gov.tw/> | AQI、PM2.5、PM10 與測站資料 | 區域環境品質 | 免費開放資料 |
| DS-20 | Central Weather Administration | 交通部中央氣象署 | 交通部 | <https://www.cwa.gov.tw/> | 氣候、雨量、地震、警報 | 環境脈絡 | 免費開放資料；不含付費產品 |
| DS-23 | Taipei City Theft Cases by Month | 臺北市竊盜案件按月別 | 臺北市政府主計處 | <https://data.gov.tw/dataset/131025> | 全市按月竊盜時間數列：發生件數（總計、普通、汽機車、其他）、發生率（件/十萬人）、嫌疑犯、犯罪人口率、破獲件數與破獲率 | `SafetyStat {kind:'theft'}`、全市治安脈絡 | 免費；政府資料開放授權條款第 1 版。[CSV](https://tsis.dbas.gov.taipei/statis/webMain.aspx?sys=220&ymf=8701&kind=21&type=0&funid=a04003201&cycle=1&outmode=12&compmode=0&outkind=1&deflst=2&nzo=1)（TSIS 統計資料庫）；每月更新。僅有全市層級，無行政區或地址粒度 |

## F. 都市更新（第 2 級）

| 編號 | 英文名稱 | 中文名稱 | 營運機關 | 連結 | 提供內容 | 圖譜用途 | 取得方式 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DS-21 | Taipei City Urban Redevelopment Office | 臺北市都市更新處 | 臺北市政府 | <https://uro.gov.taipei/> | 核定都市更新案、更新地區、整建維護案 | 區域開發案、未來供給 | 免費開放資料與公開文件 |

---

## 第一版匯入順序（第 0–1 級）

1. **行政區與界線** — 以 DS-08 取得幾何，DS-04／DS-08 進行地理編碼。
   以共用邊界離線計算 `ADJACENT_TO`。
2. **捷運路網** — 以 DS-12 取得車站代碼與路線，DS-03 取得 API。
3. **生活機能（POI）** — 以 DS-22 取得臺北市公園；以 DS-13／DS-14 取得超市、
   醫院、市場與商場；DS-02／DS-03 取得公車站與 YouBike。
4. **學校與學區** — DS-15 與 DS-02。若學區多邊形未公開，向教育局申請或依
   官方地圖數化。
5. **種子房源** — 自建精選資料集，以 DS-08 或 DS-04 地理編碼。DS-05 僅用於
   價格合理性檢查，不作為房源來源。
6. **來源登錄** — 每次匯入建立一個 `DataSource` 節點，記錄授權、URL 與擷取日期。

## 授權與儲存規則

| 來源類型 | 規則 |
| --- | --- |
| 政府開放資料（DS-01、DS-02、DS-05–DS-12、DS-15、DS-18–DS-23） | 政府資料開放授權條款；可免費再利用，須標示出處。各資料集頁面可能載明不同授權，請逐一確認。 |
| 開放 API 平台（DS-03、DS-04） | 免費註冊／API 金鑰；請遵守使用額度與條款。 |
| OpenStreetMap（DS-13、DS-14） | ODbL 1.0：標示「© OpenStreetMap contributors」；若對外散布衍生資料庫，須以相同授權分享。 |
| 成交與災害參考資料（DS-05、DS-06、DS-16–DS-18） | 僅供參考，不具法律證明效力。儲存 `source`、`asOf` 與 `confidence`。 |
| 個人資料（任何來源） | 最小化蒐集、雜湊識別碼，切勿將所有權人細節暴露給模型。 |

## 首次匯入前的已知缺口

- **沒有免費且授權乾淨的待售／待租房源資料來源。** 政府開放資料不發布即時房源；
  請使用人工整理的種子資料，或自有／合作夥伴的資料來源。
- **學區多邊形**未必以開放地理資料形式公開。需預留向教育局申請或人工數化的
  時間。
- **門牌級地理編碼**可能需要 TGOS／NLSC 註冊或申請；請儲存
  `geocodePrecision`，且不得為街廓以下的精度建立 `NEAR` 關聯。
- **成交資料比對困難**：實價登錄地址比房源地址粗略，建物層級比對需要地址
  正規化與人工複核。
- **竊盜統計僅有全市層級**：DS-23 沒有行政區或地址細分，可描述臺北市整體趨勢，
  但不得用來替個別行政區或街廓貼上安全／不安全標籤。
- **第 0–1 級無法回答「這個價格好不好？」**——這需要 DS-05／DS-06 與可比成交
  模型。在第 2 級之前，請讓 AI 助理誠實說明此限制。
