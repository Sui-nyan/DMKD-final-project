# 目前整合版本 v6

最新專案入口：[PROJECT.md](PROJECT.md)。上層、中層、領域與 RDF/SPARQL 服務均在同一資料夾；最新程式位於 house-a-domain/。執行 `.\START.ps1` 啟動，修改資料後執行 `.\VERIFY.ps1` 重建驗證。

以下保留原上層基礎 v1 說明，不代表目前整體專案狀態。

---

# 大雅看屋專案本體基礎 v1

## 交付內容與範圍
這是一套模組化 OWL/RDFS 本體與接待廳資料橋接。核心是本專案選用的輕量上層核心；建築與法律是領域模組、SKOS 與 PROV 是術語與來源模組，不把所有內容都稱為上層本體論。沒有匯入大雅官方設計理念、價格、型號或台灣法條，也未部署至 iStaging、Neo4j 或 GitHub。

原始外部本體沒有整包複製：本版引用外部 IRI 並提供選定對應，不能宣稱已與 BFO/IAO/BOT/LKIF 全量公理一致。sources-and-reuse.json 記錄來源、授權與引用範圍。沿用外部 IRI 的語意；新增定義均置於本專案 taya 命名空間。example.org 是暫定命名空間，不是已發佈網址。

## 檔案
- 01-core.ttl：物件、資訊、空間、事件、同一性管理與部分關係。
- 02-building-equipment.ttl：房屋、設備、櫃體、設計理念等領域類別。
- 03-terminology.ttl：SKOS 術語概念與三個本專案示例詞條，非官方中文詞典。
- 04-legal.ttl：法域、法規版本、條文、契約、規範與評估框架。
- 05-alignments.ttl：BFO/IAO/BOT/PROV 選定對應。LKIF 僅參考，不宣告強等價。
- 06-reception-bridge.ttl：保留接待廳 v1 ID 與資料，提供新類別／關係對應。
- 07-shapes.ttl：SHACL 資料檢查；不作為 OWL 推論公理匯入。
- ontology-all.ttl/jsonld：01至06合併版本，供直接閱讀或匯入。
- foundation.ttl、catalog-v001.xml：模組入口與 Protégé 本地 IRI 解析目錄。
- reception-v1.ttl：原始接待廳資料副本；原檔未修改。
- index.html：類別、關係及定義瀏覽，不需要外部套件。
- validate.py、validation.json：推論與資料檢查程式及結果。
- queries/：八個 SPARQL 驗收查詢。

## 使用
最簡單：在 Protégé 開啟 ontology-all.ttl，另匯入 reception-v1.ttl。它們保留不同命名空間。
模組編輯：把所有檔案保留在同一資料夾，使用 catalog-v001.xml 解析 foundation.ttl 的本地模組 import；若工具不支援 catalog，使用合併版。外部本體沒有自動遠端載入。
程式驗證：pip install -r requirements.txt，然後 python validate.py。會輸出 validation.json 與 validated-inferred.ttl。推論僅為本套本地公理的 OWL RL/RDFS 閉包，不是完整 OWL DL 或上游全量相容性證明。

## 五點概念的落實
1. 通用核心：PhysicalObject、InformationContent、SpatialRegion、Event。物理物件、資訊、空間與事件互斥；類別與實例分開。
2. 建築空間：RoomSpace 對應 BOT Space；Scene 是資訊表示。全景可見 visibleIn 不推出實際 locatedIn；當前尚未確認 REC-SCENE01 對應何種實際房間，查詢回傳未知。
3. 術語：skos:prefLabel、altLabel 與 definition。TERM-CABINET 對應櫃體概念，六個實體櫃體共享該概念；不因此合併實體。這些詞條是本專案暫定，不宣稱「冷藏設備」與冰箱在所有語境完全同義。
4. 法律：法規版本需法域與來源；條文需條號及所屬版本；法律適用評估需對象、說法、證據、依據條文與審核狀態。提供權利、義務、許可、禁止的「規範內容」類別，並非宣告個案權利已成立。未寫任何「看到牆就能判定可拆」的規則，也未自動啟用法律推論；不能宣稱已涵蓋完整台灣房屋法律。
5. 同一性：使用穩定 IRI；舊編號用修訂紀錄轉向正式物件，保留舊號，不建立第二台烤箱。沒有自動 sameAs 合併；OWL 不採不同名稱必為不同個體的假設。sameAs 是強同一性，僅在明確證據與審核後使用。

## 規則與限制
directPartOf 是直接部件關係，為 partOf 子關係；partOf 可遞移且與 hasPart 互反，不把直接部件宣告可遞移。對本版固定資產快照適用；未來更換抽屜或搬動設備時需加入時間範圍，不把歷史關係無限沿用。
hasInstructionVideo 的目標是 VideoContent，影片屬於 InformationContent；不會推論成現場設備。價格、尺寸、型號、材質與使用步驟仍未知。
REC-C06 只保留為舊盤點紀錄指向 REC-E01，不用 owl:sameAs 宣稱櫃箱等同烤箱。REC-S02 舊號指向 REC-S01。同一檯面兩端以資訊性辨識分區表示，不與實體檯面重複計數。
未對上櫃辨識單元與房間空間套用不確定的強等價，也未把 BOT Building 直接等同 BFO 物理建築物。
這一版把 v1 的 Source 說明對應為證據紀錄；原始版本的來源仍是節點層級。新建 Claim 可連逐項證據，但尚未把所有舊屬性拆成逐條 Claim。
SHACL 用於資料品質與反例檢查，OWL RL 用於衍生類別與關係。SHACL 通過不代表現場事實正確；本體沒有實作對話管理器。模糊提問候選需由應用程式查詢，再請使用者選擇。
只採用開放本體架構不等於已使用真實 Open Data。台灣法律資料連結只是後續接入點；需實際下載、版本化、保存來源並驗證後，才能計入資料成果。
