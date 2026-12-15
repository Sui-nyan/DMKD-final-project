# 三層本體串接：領域 → 中層 → 上層

本次在 2.0 的語意分層基礎上，新增可獨立維護的中層本體。領域本體維持 2.0，中層版本 1.0，整合交付版本 3.0。A／B 的盤點資料、標記 ID、實體綁定、主張版本、生成示例及未知狀態維持原樣。

## 三層的責任

| 層次 | 命名空間 | 責任 |
|---|---|---|
| 上層 | `https://example.org/taya/ontology/` | 既有物理物件、資訊、空間、事件、證據等基本概念 |
| 中層 | `https://example.org/taya/middle/` | 可重用的場所脈絡、導覽資料集合、指認、觀察、有版本主張、帶單位數值與操作文件 |
| 領域 | `https://example.org/taya/domain/` | 目前看屋應用的標記類型、欄位、資料限制與工具契約 |
| 個體資料 | 原有 house-a、house-b 命名空間 | 兩個導覽範圍的實際盤點與知識主張，分別管理 |

中層不包含 A／B 房屋 ID、任何場景個體、物件價格或生成尺寸。它可被其他展示場所或房屋的領域資料重用；目前沒有為其他場所建立個體。

```mermaid
flowchart TD
  D["領域：dom:Oven"] --> M["中層：mid:PhysicalOven"]
  M --> U["上層：taya:Oven"]
  R["領域：dom:ObjectMarker"] --> MR["中層：mid:ReferentialMarker"]
  MR --> I["上層：taya:InformationContent"]
```

## 具體連結

| 領域概念 | 中層概念 | 上層方向 |
|---|---|---|
| PhysicalObject | SituatedPhysicalEntity | PhysicalObject |
| Oven | PhysicalOven | Oven → Appliance → PhysicalObject |
| Furniture | PhysicalFurniture | Furniture → PhysicalObject |
| ObjectMarker | ReferentialMarker → DescriptionRecord | InformationContent |
| PhysicalObjectHypothesis | ReferentHypothesis | InformationContent |
| SpaceRecord | AreaDescription | InformationContent |
| PhysicalSpace | ConfirmedArea → SpatialExtent | SpatialRegion |
| TourCollection | TourDataset | InformationContent |
| ShowroomPlace | IdentifiedVenue | SpatialRegion |
| Scene | ViewingScene | Scene → InformationContent |
| Observation | ObservationRecord | EvidenceRecord |
| KnowledgeAssertion | VersionedAssertion | Claim |
| UsageInstruction | InstructionDocument | Document |
| QuantityValue | UnitBearingValue | InformationContent |

中層另有設備、家電、櫃體、抽屜、照明、構件、用途指派、政策套用及實際活動等概念。物件指認假設與已確證實體仍然分開；中層對齊不會自動把 341 筆未確證指認變成 341 個獨立實體。

## 關係也經過中層

- `dom:denotesPhysicalObject → mid:denotesSituatedEntity`：指認紀錄連到已確證實體。
- `dom:proposesObject → mid:hasHypothesizedReferent`：未確證的物件指認。
- `dom:belongsToTour → mid:belongsToDataset`：資料範圍，不是實體所在地。
- `dom:visibleInScene → mid:markerVisibleInScene`：標記可見於場景；不連到上層物理物件的 visibleIn，避免錯誤推論。
- `dom:physicalPartOf → mid:directPhysicalPartOf → taya:directPartOf`：僅實體層的部件關係對齊。
- `dom:hasPhysicalInstructionVideo → mid:hasOperationVideo → taya:hasInstructionVideo`。
- `dom:hasStep → mid:hasOrderedStep`，另有中層 numericValue、unit、stepOrder、recordedAt、supersedesAssertion 等。

來源、主張文字、媒體場景等橋接投影也改用中層屬性，再由 subPropertyOf 推導上層所需關係。現有 3,297 筆主張的值、來源與日期未被修改；來源紀錄仍不等於現場事實已確認。

## 實際載入的模組

| 檔案 | 用途 |
|---|---|
| middle/middle.ttl | 中層類別與關係；向上對齊既有上層 |
| middle/domain-to-middle.ttl | 領域至中層的映射 |
| alignment/joint-schema.ttl | 既有上層快照＋中層＋領域＋領域映射 |
| alignment/joint-data.ttl | A／B 個體資料及中層投影 |
| alignment/joint-inferred.ttl | 完成 OWL-RL 推論的聯合結果 |
| middle/validation.json | 中層獨立性與三層路徑驗證 |
| alignment/validation.json | 既有 44 項聯合語意驗證 |

正式 schema 不再載入上一版的直接 dom → taya 類別／屬性橋接；相容路徑 alignment/domain-to-foundation.ttl 現在存放中層與領域映射的合併副本。舊直接橋接函式僅保留程式相容用途，不參與正式聯合 schema。不要手動把舊 v2 直接橋接再合併進本版。

上層與領域原始 schema 均保有獨立性。build_alignment.py 明確載入本地模組與快照，不透過網路自動抓取完整 BFO、IAO、BOT、LKIF 公理。本次驗證範圍是專案已載入的上層公理與 OWL-RL／SHACL，不是完整 OWL-DL 相容性認證。

## 驗收範圍

1. 中層不依賴 dom 詞彙，也不含 A／B 個體。
2. 正式聯合 schema 沒有直接 dom → taya 的類別／屬性映射，領域映射指向 mid。
3. 已確證烤箱能推論到中層 PhysicalOven 及上層 Oven／PhysicalObject。
4. 標記、物件假設、區域描述與導覽集合保持資訊類型，不被推成物理物件或實際房間。
5. 主張來源與中層屬性能推論出上層需要的 Claim 關係。
6. 只用中層關係可查到 A 的 170 筆可見標記鏈；A／B 資料範圍保持分離。

既有 44 項聯合檢查與新增中層驗證均通過後才交付。A／B 原有 100 題問答的領域工具沒有改動；這次沒有串接 LLM 或增加實體房屋資訊。

## 重建方式

圖譜套件依 requirements.txt 安裝後，在資料夾執行：

```text
python build_alignment.py
python validate_alignment.py
python validate_middle.py
```

若原始領域資料也有修改，先執行既有 export_graph.py 流程；verify.ps1 可重建分屋圖譜並執行完整驗收。推論結果已隨程式包附上，可直接載入 RDF 工具查詢。

例：在聯合推論圖中用中層範圍與可見性查詢，不把標記當成實體：

```sparql
PREFIX mid: <https://example.org/taya/middle/>
PREFIX a: <https://example.org/taya/house-a/>
SELECT ?marker ?scene WHERE {
  ?marker mid:belongsToDataset a:HOUSE-A ;
          mid:markerVisibleInScene ?scene .
  ?scene mid:belongsToDataset a:HOUSE-A .
}
```

## 本次結果

中層含 52 個類別、30 個物件／資料屬性；領域至中層有 49 條類別映射、25 條屬性映射。16 項中層檢查與 44 項既有聯合檢查全部通過。HTTP 驗證確認 A／B 仍保留 344 筆標記與 3 筆確證綁定，導覽範圍與資料狀態維持。
