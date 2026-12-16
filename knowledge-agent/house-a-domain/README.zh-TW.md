> 最新服務架構：RDF/OWL 主模型 + Oxigraph 持久儲存 + SPARQL；文字／TF-IDF 向量檢索結合 KG。啟動與更新步驟請看 [RDF-SERVICE.md](RDF-SERVICE.md)。一般展示回答省略生成標籤，內部保留來源；原始資料 SHACL 先於 OWL-RL 執行。

# 三層本體整合交付 3.0

已新增 middle/middle.ttl（中層 1.0）與 middle/domain-to-middle.ttl。正式串接路徑為領域 → 中層 → 上層；領域 2.0 與 A／B 個體資料維持不變。詳見 [三層串接說明](MIDDLE-ONTOLOGY.md)。

build_alignment.py 使用中層模組建構正式聯合 schema，不再混入舊版直接領域／上層映射。validate_middle.py 檢查模組獨立性與實際推論鏈；validate_alignment.py 繼續執行既有 44 項聯合檢查。verify.ps1 已納入新增驗收。

下方保留先前版本紀錄。

---

# 領域本體與上層連結 2.0

已完成七項優先修正，詳見 [語意升級報告](SEMANTIC-UPGRADE.md)。保留 344 個 A／B 標記 ID，拆開標記、指認假設、確證物理物件、空間描述紀錄、實際區域、展示場所與導覽集合；目前確證實體綁定 3 筆，其他 341 筆指認仍待核對。

新增獨立 alignment/domain-to-foundation.ttl，與既有上層 01–05、07 進行本地 OWL-RL／SHACL 聯合驗證，不修改上層原檔，不混入舊接待台橋接資料。現行主張、歷史版本、具單位數值與有順序步驟均可查詢。data/claim-history.json 初始含 3,297 筆版本；時間是資料記錄時間，不是量測日期。

原本 scenario-knowledge*.json 現在是生成基線；更改現行主張請用 claims.py 的追加版本流程。新增確證實體或區域請用 entity_registry.py。預設均只預覽，--apply 才存檔；不會刪除舊標記或歷史。兩屋盤點缺口、待去重、生成示例及未知規格仍保留。

完整重建與驗收可執行 verify.ps1（需 requirements.txt 的圖譜套件）。只查看盤點與問答可直接 python app.py --port 8765，再開啟 http://127.0.0.1:8765/ 。介面新增確證綁定與版本數量，切換房屋仍隔離查詢。

以下為先前階段的歷史說明，關於上層尚未連結的敘述已由本版取代。

---

# A／B 多房屋知識圖譜 1.3

已加入房屋 B 四個場景、174 筆物件／部件標記、50 題問題與同屋導覽；A 的 170 筆標記與 ID 保留。整合圖譜共有 344 筆標記、9 個拍攝場景、100 題顧客問題；不代表 9 個獨立房間或 344 個已確認獨立實體。

目前入口為 `multi-house-review.html`，執行 `python app.py --port 8765` 後開啟 http://127.0.0.1:8765/?house=HOUSE-B 。有房屋選擇器，所有問答均依 house 與 scene 範圍執行。

B 有 5 組同一性待核對、16 項盤點缺口；7 個畫面資訊熱點的內容與物件對應尚未確認。B 的 50 題與 30 項檢查通過，A 既有驗收維持通過。用途、政策與生成示例的標記規則延續原設計，沒有將未知的品牌、承重、能源或實測規格補造。

詳見 [房屋 B 建構報告](HOUSE-B-REPORT.md) 與 [B 的 50 題](HOUSE-B-QUESTIONS-50.md)。`house-all.ttl` 與 `house-all.jsonld` 是整合圖譜；`house-a.*` 及 `house-b.*` 為分屋輸出。PowerShell 執行 `$env:KG_SCOPE = 'all'` 後再執行 `python export_graph.py` 可重新輸出整合圖譜。原來 A 專用頁面保留為歷史原始碼，伺服器舊路徑改指向新版整合頁。

下方保留 A 的先前版本說明，數量與範圍以其版本為準。

---

# 房屋 A 1.2：同屋跨場景導覽

新增房屋→場景、房屋→物件、物件→可見場景，以及同屋數位切換關係。可在島台問「為什麼沒有看到烤箱？」，導向接待廳的烤箱觀察紀錄。跨屋場景、物件及觀察引用會被拒絕；同款產品不共用實體 ID。五個場景的 20 條切換連結不代表實體相鄰或行走路線。詳見 [跨場景設計](CROSS-SCENE.md)。

已將 A-S03-E07、A-S05-E05 的「烤箱」別名移至待確認別名，避免把未知嵌入式設備誤判為烤箱。26 項原有檢查、18 題既有問答、8 組原有 SPARQL、16 項情境檢查、50 題顧客問答及 25 項導覽驗證全部通過；導覽驗證包含一組新增 SPARQL。第二房屋僅以測試夾具驗證隔離，沒有完成其真實盤點。仍未串接 LLM 或 iStaging 自動傳送 API。

---

# 房屋 A 領域本體 1.1：用途、出售政策與生成情境

本次新增 170 份帶來源狀態的情境知識檔案，以及 50 題顧客問題。請先閱讀 [本次設計](SCENARIO-DESIGN.md) 與 [50 題對照](CUSTOMER-QUESTIONS-50.md)。

擺設不隨屋出售；家具按使用者指定隨屋交付。尺寸、估價及收納容積是標記為 generatedExample 的合理示例，沒有冒充實測、正式報價或官方手冊。其他出售範圍與承重、電力、保固等仍待確認。原始觀察 JSON 的未知欄位維持空值，新增資料位於 data/scenario-knowledge.json。所有生成資料可在 data/scenario-object-summary.csv 檢查。

執行：`python app.py --port 8765`，開啟 http://127.0.0.1:8765/ 。頁面可依用途篩選，並按 50 題按鈕逐題檢查。更改情境資料後執行 `python export_graph.py`，再跑 `python validate.py` 與 `python validate_enrichment.py`。

下方保留 1.0 的原始盤點與同一性說明。舊文所述「沒有尺寸／價格／使用說明」是指沒有已確認的真實規格；1.1 另提供帶狀態的生成示例。原版 18 題驗收中，查詢生成資料的案例已更新為 scenario_answer，原本的辨識與同一性限制繼續驗證。

---

# 房屋 A 獨立領域模型與盤點 v1

本資料夾在 VS Code 現有 taya-foundation-v1 專案底下。這次只設計領域模型與房屋 A 資料，不修改既有上層本體、不匯入其公理、不新增房屋 B。沒有對 iStaging 發佈或寫入任何熱點。

## 先看哪些檔案
- STATUS.md：五步驟目前完成範圍與剩餘缺口。
- data/house-a.json：可編輯的主資料，物件、觀察、場景、媒體與核對清單各自管理。
- data/A-SC01-objects.csv 至 A-SC05-objects.csv：每場景物件清單，可用 Excel 檢查。
- domain.ttl：獨立領域本體（沒有上層對應）。
- house-a.ttl / house-a.jsonld：資料的 RDF 匯出。
- domain.py：物件查詢、模糊提問與可逆身分決策。
- app.py / house-a-review.html：本地只讀檢視與問答頁。
- export_graph.py：從主資料與身分決策匯出 RDF、SHACL 和查詢。
- validate.py / validation.json：結構、資料、身分與規則式問答驗收。

## 本地開啟
在本資料夾執行：

```powershell
python app.py
```

用瀏覽器開啟 http://127.0.0.1:8765 。程式只綁定本機，不對外公開。頁面可選場景、選物件、看缺口、看重複候選及查詢。這是規則式驗收，不是已完成的 LLM Agent；沒有把已知資料全塞進 prompt。直接用 file:// 開 HTML 不會啟動 API。

命令列查詢：
```powershell
python domain.py ask "這個置物櫃多少錢？" --scene A-SC01
python domain.py ask "怎麼使用？" --scene A-SC01 --object REC-FR01
```

## 空間模型
House → SpaceRecord → CapturePoint → Scene。五個 SpaceRecord 是與拍攝點對應的辨識區域，不是五個獨立房間；獨立房間數為未知，邊界允許待確認或重疊。每個區域保留一個拍攝點，符合使用者目前規則。

ObjectMarker 與 Observation 分開：標記提供穩定指認；觀察記錄它在哪一個場景看得到。actualSpaceId 只填已確認實際空間，本版全部保留未知；suggestedSpaceId 僅是暫定建議，不能直接拿來回答實際歸屬。

多個場景看到同一實體時，保留多筆 Observation 連到同一個正式 ID。尚未確認相同時，先保留兩個標記，透過 IdentityReview 排入核對，不用 owl:sameAs 或名稱相同自動合併。

## 身分核對
使用者已確認規則：同一個才合併；確認不同則保留不同 ID；不知道時先分開。相同型號跨房屋是不同實體，不能合併；將來可共用 productModelId。

data/identity-decisions.json 目前為空。下列是指令格式，只有使用者取得證據並決定後才應套用：
```powershell
python domain.py review IDR-A-001 same --evidence "填入可查核的確認依據"
python domain.py review IDR-A-001 same --evidence "填入可查核的確認依據" --apply
```
第一行只預覽。第二行明確加 --apply 才保存決策；原物件與原觀察不會刪除。same 使用左側標記作正式 ID，右側保留為可追溯的原標記；different 保留兩者。修改或移除決策前應保留紀錄，執行匯出與驗證後更新產物。程式會擋下跨房屋合併、整體與部件合併、無證據決策及包含遞移情況的矛盾決策。

舊有接待廳 REC-* ID 沿用。REC-C06→REC-E01、REC-S02→REC-S01 是前次已確認的修訂轉向，不是本次推測的新合併。

## 物件盤點的粒度
CabinetFront 是依門面／把手分界建立的暫定辨識單元，不等同已確認的獨立櫃箱。可辨識者分開列 ID；看不清楚者留 InventoryGap，不把整排多個櫃子壓成一個置物櫃。完整櫃門總數、門片順序和部分嵌入設備功能仍待人確認。

DisplayAssembly 是確實可見的一組展示配件，尚未逐個拆分，不會把它當成一個櫃子。杯架與杯子、花器與插花各自標記。固定配備、家具、擺設和物理表面分開；仍有書籍、遠端座椅、罐子、燈具與窗格待細分。

兩段接待廳使用影片分別介紹 REC-FR01、REC-C07；聯繫照片為資訊媒體。其他場景的疊加開門展示，只標媒體及待確認對象，不把畫面裡瓶罐、家電當成新實體。原始媒體 URL、字幕、平台熱點 ID 與球面座標尚未取得。

## 問答規則與限制
先限定 house + scene，再用名稱／別名找候選。多個候選一律追問，選 ID 後才查詢。已選物件可接續查價格或使用資料；要改問別的物件，頁面先清除選擇或改選 ID。
沒有報價回覆未知，不回 0、不以類似產品推估；沒有手冊與字幕不編造操作步驟。接待廳兩段影片只回覆已確認的導覽位置與媒體關係，無法直接播放。沒有實際位置時只回覆可見場景與待確認狀態。

productModels、quotes、manuals 先保留獨立資料集合，未填入虛構項目。產品型號與實體分開；報價需要對象、金額、幣別、日期與來源，不能當成永久屬性。後續 RAG 文本需 entityId、sourceId、版本與段落／時間碼。

## 重建與驗證
```powershell
pip install -r requirements.txt
python export_graph.py
python validate.py
```
主資料可直接修改。build_inventory.py 是本次手動盤點的初版生成程式，重跑會覆寫主資料與 CSV，不應在人工修改後直接重跑；它不覆寫 identity-decisions.json。編輯 JSON 後執行 export_graph.py，保留生成程式作初版來源。

驗證通過不代表現場事實完整或正確；也不代表 iStaging 熱點已建立、LLM 已串接、上層本體已對應，或真實 Open Data 已匯入。
