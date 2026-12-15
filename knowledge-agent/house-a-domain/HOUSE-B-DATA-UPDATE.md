# 房屋 B 確認資料更新

2026-12-15：174 個物件標記，668 項使用者確認主張，570 項舊生成欄位清除；未合併實體，房屋 A 主張未改動。

已重新匯出 A／B／合併 RDF，重建上中下層對齊資料、Oxigraph 具名圖與正式／展示發布視圖、檢索索引。

- 聯合驗證：45 項通過，含推論前 SHACL、OWL-RL 與推論後 SHACL。
- 中層對齊：16 項通過。
- RDF／檢索服務：18 項通過。
- 房屋 B 完整匯入：15 項通過，逐一核對 668 項主張與來源進入 RDF 和索引，並檢查房屋隔離。
- ReAct：24 項回歸檢查通過。這些是工具流程測試，不代表所有自然語言問法均已驗收。

Oxigraph：288307 quads；檢索索引：2609 chunks（主張資料，沒有新增外部文件或語意 embedding）。線上查詢使用已斷言圖；OWL-RL 為離線聯合驗證。

Agent 讀取器已改為依 store-manifest 版本更新，避免長時間服務保留舊讀取器。已運行的舊 Python 程序仍需重啟一次才能載入此修正。當前工作環境無法使用 CIM 查詢使用者服務程序，未強制終止原服務。

驗證輸出：alignment/validation.json、middle/validation.json、service-validation.json、house-b-import-validation.json。真實 Gemini HTTP 問答結果另存 house-b-agent-live-validation.json；不是隱藏思考鏈。

在使用者自己的 PowerShell 執行專案根目錄 RESTART-BACKGROUND.ps1，然後重新整理網頁並開始新對話。
