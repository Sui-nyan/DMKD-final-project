> 目前規則以 [RELEASE-V5.md](RELEASE-V5.md) 為準：formal 與 showroom 發布圖、資料修改失效防護與 Open Data 已加入。下方保留原服務架構說明。

# RDF 儲存、展示問答與檢索更新

已實作 RDF/OWL 主模型、Oxigraph 持久化 RDF dataset 與 SPARQL 查詢。LPG 只作未來依需求產生的投影，未建立第二份主資料。

## 啟動

先安裝 requirements.txt，再依序執行：

```powershell
python build_alignment.py
python raw_validation.py
python validate_alignment.py
python kg_store.py build
python retrieval.py
python validate_services.py
python app.py --port 8765
```

此工作區另有根目錄 .kg-deps 套件目錄，啟動前可將其加入 PYTHONPATH；start-service.ps1 已處理該情況。一般環境直接 pip install -r requirements.txt 即可。

## 實際 API

- GET /api/ask?q=尺寸&house=HOUSE-A&object=REC-F01：保留原辨識、追問與導航流程；物件知識值改由目前 RDF 主張經 SPARQL 讀取。
- GET /api/kg/object?house=HOUSE-A&object=REC-F01：RDF 物件事實。
- GET /sparql?house=HOUSE-A&query=SELECT...：只讀 SELECT/ASK，SPARQL JSON 結果；拒絕 UPDATE、FROM、SERVICE；最多回傳 500 列。預設圖限制在所選房屋；具名圖僅開放所選房屋與兩個共用 OSM 圖（需以 GRAPH 明確指名）。
- GET /api/retrieve?q=尺寸&house=HOUSE-A&object=REC-F01：文字重疊、TF-IDF 向量餘弦與 SPARQL 物件上下文。

服務僅綁定 localhost；尚未提供公開部署的認證、查詢成本控制與硬性查詢執行逾時。不要直接公開任意 SPARQL 端點。

## 驗證順序

raw_validation 使用明示類別及宣告的 subclass 階層，不加入 domain/range 或 OWL 推論型別。SHACL targets 包含關係主詞／受詞，可抓漏 Observation 型別、反向觀測邊、媒體誤作物件、錯誤實體綁定。assertionSource 同時允許主張與出售政策，避免對共用來源關係錯加狹窄 domain。

validate_alignment 在 OWL-RL 之前強制 raw SHACL，之後仍做既有聯合語意驗證。既有跨房屋應用層驗證繼續保留。這不是對所有未來新關係的完整 raw 約束；新增關係須同步補 shape。

## 展示資料政策

data/answer-policy.json 將既有非空內容作為展示問答預設值。一般物件回答與檢視文字省略生成標籤；內部仍保留 generatedExample、來源及版本，不改成實測或已查證。

估價仍稱參考估價，未知仍為未知；來源／實測／真實性問題保留原始證據說明。完整紀錄可檢視出處。這不會創造量測、廠商報價或保證。

## 文件與向量

目前索引的是 RDF 的非空知識紀錄，沒有假造手冊。data/documents.json 可加入 UTF-8 文字文件：

```json
[
  {"id":"DOC-A-001","houseId":"HOUSE-A","objectId":"REC-FR01","sourceId":"SRC-A-MANUAL","version":"1","path":"data/documents/manual.txt"}
]
```

文件分段保留版本與字元位置。新增真實手冊後須自行提供來源資訊，不把這份範例 manifest 當成已存在的文件。TF-IDF 為本地詞彙向量，不是語意 embedding；目前輸出檢索上下文，尚未呼叫 LLM 生成答案。

## 更新及保存

JSON／主張 CLI 仍是編輯輸入；build_alignment.py 編譯成 RDF，經驗證後才發布至 runtime/rdf-store。RDF 是服務查詢的主資料。改資料後必須停止 app、重新編譯／驗證／發布、重建文件索引、重新啟動，避免舊快照。單改 JSON 不代表線上 RDF 已更新。

kg_store.py 先載入 staging graphs，再透過單次 SPARQL 更新切換正式圖；載入失敗不先清空舊正式圖。既有 source graph、schema、共用主張事件與兩房屋圖分開；查詢介面僅提供選定房屋。所有 RDF 主張保留，推論閉包仍為離線驗證產物，尚未把全部推論直接暴露給顧客。

validate_services.py 包含原始資料負例、重新開啟的持久儲存查詢、查詢操作限制、房屋隔離、展示標籤／來源保存及檢索上下文測試。這些是工程驗證，不代表已完成真實房屋內容驗收。
