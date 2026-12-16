# 大雅 AR360 看屋知識圖譜 — 目前整合版本 v6

這是持續開發的同一專案，包含上層、中層、領域、房屋 A/B、RDF 儲存及文件檢索。最新程式位於 `house-a-domain/`。

## 執行

```powershell
python -m pip install -r requirements.txt
.\START.ps1
```

開啟 http://127.0.0.1:8765/ 。修改資料後先停止服務，再執行 `.\VERIFY.ps1`，完成匯出、驗證、圖儲存與索引重建後重新啟動。首次下載若無 runtime 資料庫，也須先 VERIFY。

VS Code「終端機 → 執行工作」提供啟動及驗證工作；`Taya-KG.code-workspace` 可開啟完整專案。

## 最新檔案位置

| 區域 | 檔案 | 用途 |
|---|---|---|
| 基礎模組 | 根目錄 `01-core.ttl` 至 `05-alignments.ttl`、`07-shapes.ttl` | 既有物件、資訊、空間、事件、術語及法規框架 |
| 中層 | `house-a-domain/middle/middle.ttl` | 52 個類別、30 個屬性 |
| 映射 | `house-a-domain/middle/domain-to-middle.ttl` | 49 個類別、25 個屬性映射 |
| 領域 | `house-a-domain/domain.ttl` | 場景、物件標記、實體與主張 |
| 資料 | `house-a-domain/data/`、`house-a-domain/claims.py` | A/B 資料、同一性、版本化修訂 |
| 三層聯合全圖 | `house-a-domain/alignment/joint-schema.ttl`、`joint-data.ttl` | 目前完整 schema 與資料 |
| 推論前驗證 | `house-a-domain/raw_validation.py`、`raw-shapes.ttl` | 原始資料先 SHACL，再由 validate_alignment 執行 OWL-RL 及聯合驗證 |
| 圖儲存 | `house-a-domain/kg_store.py` | Oxigraph 持久化及房屋範圍的 SPARQL |
| 檢索 | `house-a-domain/retrieval.py` | 文字／TF-IDF 向量結合 KG |
| 顧客呈現 | `house-a-domain/presentation.py`、`data/answer-policy.json` | 展示設定，內部保留來源與未知狀態 |
| HTTP 與畫面 | `house-a-domain/app.py`、`multi-house-review.html` | 問答、追問、跨場景導航與檢視 |

## 目前狀態

- RDF／OWL 主模型，Oxigraph＋SPARQL 查詢；LPG 依需求再產生。
- 一般展示回答省略生成標籤；內部來源與版本保留，不宣稱未實測值已查證。
- A/B 查詢隔離，同名及同型號不直接合併。344 筆標記不等於 344 個確證實體。
- 已有文字／TF-IDF 向量檢索；尚未接 LLM 或語意 embedding，沒有新增虛構手冊。
- 詳見 [RDF-SERVICE.md](house-a-domain/RDF-SERVICE.md) 與 [MIDDLE-ONTOLOGY.md](house-a-domain/MIDDLE-ONTOLOGY.md)。

## 舊版與最新版的區別

根目錄 ontology-all.ttl/jsonld、validated-inferred.ttl、validation.json、validate.py 是上層基礎版的匯出及驗證，保留供參考；它們不是目前三層聯合全圖。06-reception-bridge.ttl 是歷史橋接，不加入目前整合。

舊版說明與入口已保留為 FOUNDATION-README.zh-TW.md、foundation-index.html。目前根 index.html 改為整合入口；README 最上方提供新版連結，以下保留原基礎說明。


## v5 發布與審核

詳見 [RELEASE-V5.md](house-a-domain/RELEASE-V5.md)。新增正式／展示發布圖、快照失效防護、341 筆待實體確認佇列、逐屋 OWL-RL 驗證、20 題凍結驗收與能源署真實能效資料。人工驗收仍待實際核對，不能將代理測試當成人工通過。


## v6 看屋 RAG（Gemini）

根網址改為 RAG 對話頁，審核頁改至 /review。三條流程：櫃體追問與續答、已發布 RDF 資料回答、同屋場景導航。詳見 [RAG.md](house-a-domain/RAG.md)。執行 `.\house-a-domain\SETUP-GEMINI.ps1` 在本機設定金鑰與模型。尚未提供金鑰時使用檢索式回答，不能宣稱 Gemini 真實 API 已驗證。
