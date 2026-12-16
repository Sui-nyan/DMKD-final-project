# 領域本體 2.0：依優先度完成的語意升級與上層連結

本次依四項必要修正與三項建議實作。保留 A／B 原有 344 個盤點標記 ID、9 個拍攝場景、100 題問題及跨房屋查詢範圍。既有上層模組沒有被修改。

## 1. 必要：物理物件與 ObjectMarker 分開

原本 `dom:Oven`、`Chair` 等兼作標記類型，已拆成兩條階層：

- `OvenMarker → ApplianceMarker → EquipmentMarker → ObjectMarker → InformationRecord`。
- `Oven → Appliance → Equipment → PhysicalObject`。

原有 REC-E01、B-S03-E05 等 URI 仍是標記 URI，不會因升級就變成物理物件。API 的既有 kind 欄位保留相容用途，新增 markerClass 與 entityReference 明確區別。

```mermaid
flowchart TD
  M["ObjectMarker 指認紀錄"] -->|"已確證才 denotesPhysicalObject"| P["PhysicalObject 物理物件"]
  M -->|"未確證則 proposesObject"| H["PhysicalObjectHypothesis 指認假設"]
  M -->|"被觀察於"| S["Scene 拍攝場景"]
  C["KnowledgeAssertion 知識主張"] -->|"claimAboutMarker"| M
```

每個標記在正式輸出中只走確證綁定或假設其中一條，不能同時具備兩種模式。待確認標記不宣告成彼此不同的已確證實體，也不使用 owl:sameAs 自動合併。

本次只沿用使用者先前已明確辨識的三項 A 物件建立確證綁定：整合式冰箱、烤箱旁高櫃、接待區烤箱。其餘 341 筆指認保留假設，不表示現場不存在。B 的盤點與導覽仍可使用有來源的觀察紀錄，不需要先捏造確證身分才能查詢。

確證實體登錄位於 data/entity-registry.json。多個標記要綁同一實體，必須先完成有證據的 canonical 同一性決策；不能跳過去重流程。

## 2. 必要：實際空間與 SpaceRecord 分開

`SpaceRecord`、`CapturePointRecord` 是資訊紀錄；`PhysicalSpace`、`CaptureLocation` 才是實際空間區域。既有 CapturePoint 類別保留作相容的拍攝點紀錄類型。

未確認邊界的九筆區域紀錄各接 SpatialRegionHypothesis，沒有因此建立九個實體房間。只有經人工確認的空間紀錄，才可用 describesPhysicalSpace 連到確證區域。目前沒有確證房間區域，也沒有捏造位置座標。

```mermaid
flowchart TD
  S["Scene 拍攝場景"] --> P["CapturePointRecord 拍攝點紀錄"]
  P --> R["SpaceRecord 區域描述紀錄"]
  R -->|"未確認"| H["SpatialRegionHypothesis"]
  R -->|"確證後"| A["PhysicalSpace 實際區域"]
```

場景可見物件、實際所屬空間、數位切換與實體相鄰關係繼續分開。跨場景導覽沒有被提升為實體步行路線。

## 3. 必要：明確定義 House

HOUSE-A 與 HOUSE-B 的資料節點現在明確輸出為 TourCollection（導覽資料集合）。`House` 舊類別與 `inHouse`／API house 欄位保留相容；其語意是導覽範圍，不是實體建築。inHouse 也屬 belongsToTour，不能拿來當 locatedIn。

每個集合透過 depictsPlace 描述一個 ShowroomPlace（展示場所）。目前有兩個已辨識、邊界未量測的展示場所；沒有為它們捏造建築物 ID、產權、地址或樓層資訊。Building 類別獨立存在，等待實際資料後才建立個體。

因此「兩個房屋」在資料上是兩個獨立導覽範圍，不代表已掌握兩棟建築的完整資訊。A／B 的物件、觀察與確證綁定依然不可跨屋混用；共享產品型號或領域類型不等於共享實體。

## 4. 必要：獨立對齊模組與聯合驗證

橋接檔為 alignment/domain-to-foundation.ttl，不把上層匯入 domain.ttl，也不修改上層原檔。採較保守的 subClassOf／subPropertyOf，沒有任意使用 equivalentClass。

| 領域概念 | 既有上層對應 |
|---|---|
| InformationRecord | InformationContent |
| PhysicalObject | PhysicalObject |
| SpatialRegion | SpatialRegion |
| Event | Event |
| Scene | Scene |
| KnowledgeAssertion | Claim |
| Observation（觀察紀錄） | EvidenceRecord |
| VideoContent／ImageContent | VideoContent／ImageContent |
| UsageInstruction | Document |
| SoftwareAgent | Agent |

另將實體層的 Equipment、Appliance、Oven、Refrigerator、Furniture、CabinetUnit、Drawer、Fixture、Light、Panel、Surface、Sign、DisplayObject，及安裝／維護事件連到上層既有對應類型；不將相應 Marker 類型做同樣的實體對齊。

`physicalPartOf` 才對齊上層 directPartOf；原本標記層的 partOf 不會直接提升為實體組成關係。已確證實體的操作影片可投影為上層 hasInstructionVideo；原本標記上的影片參照不會使標記被誤推論為物理物件。未核對內容的 B 資訊熱點不會變成已確認的影片內容。

每個知識主張在橋接投影中補上上層需要的 claimAbout、assertionText 與 supportedBy。來源／生成過程紀錄只證明「這項說法如何產生」，不證明生成尺寸就是現場事實；上層 Claim 也沒有被當成已驗證事實。

聯合驗證使用既有 01–05 模組及 07 的 SHACL，排除舊版接待台橋接與舊盤點個體，避免混入過期語意。保存上層快照與來源雜湊，解壓後可離線重建。驗證涵蓋完整本地資料的 OWL-RL 閉包、SHACL、物件／資訊／空間／事件混淆反例及資料修訂規則。

驗證範圍是本專案已載入的上層公理；沒有下載完整 BFO、IAO、BOT 或 LKIF 公理，也不宣稱已完成無限制 OWL-DL 一致性證明。

## 5. 建議：補齊類別階層

新增 Furniture 下的 Chair、Table、Sofa，以及 StorageFurniture → CabinetUnit → Wardrobe；Drawer、CabinetFront 等屬 PhysicalComponent。Oven、Refrigerator 等歸入 Appliance／Equipment。

同時保留另一條 Marker 階層，避免「椅子標記是家具標記」被錯解為標記本身是家具。展示用途以 RoleAssignment 記錄，不把擺設角色、物理類型、出售政策硬綁為同一概念。

## 6. 建議：使用說明、尺寸與估價結構化

原始 JSON 值仍保留，另提供可查詢的結構：

| 資料 | 正式結構 |
|---|---|
| 使用、保養與收納建議 | UsageInstruction → hasStep → InstructionStep；每步有 stepOrder、instructionText |
| 外部尺寸 | DimensionSpecification → hasWidth／hasDepth／hasHeight → QuantityValue |
| 家具估價 | ValuationSpecification → minimumEstimate／maximumEstimate → 帶 TWD 單位數值 |
| 收納空間 | StorageSpecification → 內部寬深高、包絡容積、規劃容積、可用係數 |
| 用途與出售 | RoleAssignment、PolicyApplication，連回各自原始主張 |

所有結構值都以 derivedFromAssertion 指向有來源、狀態及版本的主張。生成數值不直接掛成物理實體的實測屬性。cm、L、TWD 使用本專案單位節點，數值為 decimal；已驗證 Turtle 與 JSON-LD 輸出一致。

一般操作文件不會生成已發生的 UsageEvent／InstallationEvent。承重、型號、供電、保固等原本未知的內容維持未知；沒有改填 0 或無根據的確定值。

## 7. 建議：主張時間與修訂關係

data/claim-history.json 保存 3,297 筆初始主張版本，每筆有 ID、markerId、houseId、field、來源、狀態、revision、recordedAt、effectiveFrom、supersedes 與 changeReason。

- recordedAt 是本次遷移或之後編輯的 UTC 時間，不是現場觀察、拍攝、量測或原始報價日期。
- 未提供的 effectiveFrom 保持空值，不用處理日期冒充資料生效日期。
- 修訂會新增版本，以 supersedes 連前版；舊值、舊來源與舊狀態保留。
- 每個標記／欄位只有一個現行版本，API 與重新輸出的圖譜使用現行值。
- 生成或推定來源不能把主張改成 confirmed；確證需要證據及已登錄來源。
- 撤回可新增 unknown／null 版本，附撤回原因，並保留舊版。
- 本次僅在隔離測試夾具驗證「生成示例被確證資料取代」，沒有把測試量測值寫進正式知識。

升級後，scenario-knowledge*.json 是保留的生成基線；要變更現行知識，使用主張修訂流程，而不是只改基線檔。重跑舊生成器不會取代已有版本的主張。

## 維護指令

### 登錄物件與空間

entity_registry.py 支援 bind-object 與 bind-space。需指定房屋、既有標記／空間紀錄 ID、實體 ID、來源、標籤及證據；預設只檢查預覽，附 --apply 才存檔。多標記綁同一實體前，先用原有 identity review 完成同一性決策。

以下只是命令格式，尖括號須換成真實核對資料，並非要套用測試內容：

```text
python entity_registry.py bind-object --house HOUSE-B --id <實體ID> --markers <標記ID> --kind <物理類型> --label <名稱> --source SRC-B-TOUR --evidence <核對證據>
python entity_registry.py bind-space --house HOUSE-B --id <區域ID> --records <空間紀錄ID> --label <區域名稱> --source SRC-B-TOUR --evidence <邊界核對證據>
```

### 修訂主張

將新值放進 JSON 檔，使用 claims.py revise；新增來源時可提供含 id、note 的 --source-file。確證修訂需 --evidence；--note 可更新說明，避免沿用過期的生成示例註記。預設只預覽，--apply 才追加到主張歷史。

```text
python claims.py revise --marker <標記ID> --field dimensions --value-file <尺寸JSON> --status confirmed --source <來源ID> --evidence <量測或文件證據> --reason <修訂原因>
```

### 重新輸出與驗收

```powershell
$env:KG_SCOPE = 'HOUSE-A'
python export_graph.py
$env:KG_SCOPE = 'HOUSE-B'
python export_graph.py
$env:KG_SCOPE = 'all'
python export_graph.py
python build_alignment.py
python validate_alignment.py
python validate.py
python validate_navigation.py
python validate_enrichment.py
python validate_house_b.py
```

圖譜工具需安裝 requirements.txt。app.py 的盤點與問答介面仍使用標準 Python 執行，不要求先啟動 RDF 資料庫。執行 `python app.py --port 8765` 後即可在既有檢視頁查看新的語意層次摘要。

## 輸出檔

- domain.ttl：獨立領域 schema。
- house-a.*、house-b.*、house-all.*：保留標記 ID 的新版資料。
- alignment/domain-to-foundation.ttl：獨立對齊模組。
- alignment/joint-schema.ttl、joint-data.ttl、joint-inferred.ttl：聯合模型與推論結果。
- alignment/validation.json：本次聯合驗證。
- alignment/semantic-shapes.ttl：標準結構與語意界線 SHACL；另存帶 SPARQL 的進階版本供後續使用。正式驗收同時以程式檢查歷史鏈、步驟順序與現行版本唯一性。

本次完成的是可維護、可驗證的領域與上層連結，不代表現場全部物件、空間、尺寸、價格或交屋條件都已確認。

## 本次驗收結果

44 項聯合語意檢查通過；包含完整本地 OWL-RL 閉包、SHACL、混淆型別反例、版本修訂與來源限制。另 3 組結構化查詢通過。A／B 共 100 題顧客問答、18 題既有規則問答，以及既有導覽與完整性檢查維持通過。

目前維持 344 個標記、3 筆確證實體綁定、341 筆未確證指認、2 個導覽集合、2 個展示場所、0 筆確證房間區域與 3,297 筆初始版本主張；這些數字不是對現場全部物件的完成認證。
