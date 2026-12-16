# v5：發布治理、實體審核、隔離、驗收與 Open Data

## 答案發布規則

`publication.py` 是統一出口。`formal` 僅允許目前有效、有證據且已確認的主張；`showroom` 另外允許展示預設值、專案政策及暫定用途分類，回傳不同 publicationCategory。待確認／未知／撤回／遭反駁／被取代／未生效／已過期均不發布。一般展示畫面可省略生成字樣，內部狀態保留。

`claims.py revise` 已支援 pending、withdrawn、refuted 及 effective-until。撤回及反駁以新版本清空現行值，保留舊版本；反駁另需證據。尚未對正式資料執行任何虛構的撤回或確認。

答案、文字／向量檢索與顧客 SPARQL 都套用發布規則。`/sparql` 預設 formal；`/api/ask` 與 `/api/retrieve` 預設 showroom，可用 `mode=formal` 明確切換。`/api/data` 是審核畫面的完整資料來源，不供正式答案或 LLM 當成發布後資料。

## 實際 RDF 儲存與更新

Oxigraph 提供磁碟持久化與 SPARQL；除了 schema／shared／A／B 原始圖，再產生 A/B 各自的 formal、showroom 發布圖。文字索引由 RDF 現行主張建立。LPG 不另建主資料。

資料、主張、同一性、文件清單或資料庫輸入改動後，快照指紋不符便停止回答，要求重建／重啟，避免撤回之後仍回答舊值。到達主張生效／失效邊界也需重建發布圖。文字索引額外比對現行主張 ID 與值；文件額外比對版本、內容 hash 與現行狀態。

原始審核圖不由顧客 SPARQL 暴露。正式圖不包含被排除主張的值。任意 SPARQL 僅本機提供，仍未實作公開部署所需的認證與硬性查詢執行逾時。

## 房屋隔離

JSON 觀測／導航與 RDF 連結均驗證範圍。跨屋物件、場景、sameAs 或觀測關係拒收；兩個導覽集合的 owl:differentFrom 是隔離約束，保留為唯一特定跨範圍例外，不作物件共用。

`validate_scoped_inference.py` 以各房屋資料加共用 schema 分別進行 OWL-RL，檢查結果沒有外屋參照。查詢及文件先限制 houseId，GRAPH、FROM、SERVICE 不能繞過隔離。公開能效型錄是共用外部參考資料，不是另一房屋的實體。

## 物件同一性

`identity_review.py export` 產生完整 JSON／CSV 佇列：344 筆標記，3 筆現有確證實體綁定、341 筆待實體確認；不是 341 個已確認獨立物件。每筆保留場景、位置、來源、候選配對與需要的證據。

`identity_review.py review PAIR-ID same|different|pending --reviewer 姓名 --source SRC-ID --evidence 截圖或文件定位` 先預覽，明確加 `--apply` 才寫入並保存審核事件。不確定維持分開；同型號不等於同一實體。確認一組標記同一性仍不自動建立物理資產；確證綁定另外使用既有 entity_registry.py。

目前沒有足夠的新現場證據，所以沒有批次建立 341 個確證資產，也沒有替人類填寫確認結論。

## 獨立驗收

新增 20 題凍結提問、獨立於原 100 題開發集，問題檔及 SHA256 位於 `data/acceptance/`。其中 12 題有代理提出的介面契約預期，其餘需人工提供答案與證據。

這份題目由代理提出，不能冒稱顧客獨立撰寫或人工驗收完成。`evaluate_holdout.py` 分開報告機器契約結果與人工驗收數；沒有人工紀錄時，獨立準確率為 null，不是 100%。

`human-review.csv` 提供填寫表；將實際人工審核整理成 JSON 後，用 `review_acceptance.py --review-file 文件.json --apply` 登錄審核者、證據位置、預期答案、狀態及 pass/fail/needsCorrection。題目本身不因實作結果而改寫。

本次凍結集的 12 題代理契約檢查有 9 題符合預期，3 題自然語言尚未被規則辨識。保留此結果，不修改題目或把它冒稱通過；後續若改善辨識器，這份集應視為已曝光回歸集，再另收實際顧客未曝光提問做獨立驗收。

## Open Data 實際整合

來源：經濟部能源署「電冰箱107年新分級基準能源效率分級標示登錄資訊」，政府資料開放平臺 dataset 16452，依政府資料開放授權條款第1版釋出。

- 保存原始 CSV、不可變 hash 快照、提供者、來源網址、授權、擷取時間、HTTP Last-Modified、頁面更新時間、原始列號、欄位及匯入拒收紀錄。
- 以 `open_data.py` 轉為 RDF 能效登錄紀錄，實際載入 Oxigraph 的 open-data graph，不只是貼連結。
- 冰箱標記連到參考資料集；依完整型號及製造商做正規化後精確匹配。沒型號時回答 needs_product_model；無匹配不表示未取得認證。
- `/api/open-data/energy?house=HOUSE-A&model=TR-B1142GD&manufacturer=大同綜合訊電股份有限公司` 可示範查型錄；此示範不代表展示屋裝的是該型號。
- `api/ask` 問冰箱能效時走此資料管線。登錄日期不等於個別設備的製造日期、當下狀況或實際耗電量。

來源：[資料集](https://data.gov.tw/dataset/16452)、[能源署下載頁](https://ea03.moeaea.gov.tw/e0410/03/gen/opendata/list.aspx)、[授權](https://data.gov.tw/license)。資料提供者不為本專案背書。

## 更新與驗證

在根目錄停止 app 後執行 VERIFY.ps1，再執行 START.ps1。完整驗證含發布負例、舊值洩漏、圖查詢隔離、逐屋推論、能效真實資料查詢、獨立驗收報告與原測試。更新 Open Data 時可先執行 open_data.py --refresh；離線重建使用既存原始快照。
