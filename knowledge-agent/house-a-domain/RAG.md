# 目前版本：bounded-react-v6

HTTP問答已預設接入受控ReAct工具循環；模型依實際工具回傳決定下一步。詳細工具、停止條件、來源驗證及真實API驗證見[REACT.md](REACT.md)。離線查詢與Open Data專用出口保持原流程。下方為歷次修訂紀錄，與此節不一致時以本節為準。

# 服務恢復修正（service-recovery-v5）

本次先檢查截圖與實際API，再修通用原因。原模型的生成逾時／503、解析器硬縮為12秒、錯誤類型混用及未保留失敗問題，共同造成反覆補充卻無法查詢。已改用實測成功的gemini-3.5-flash-lite，遵守設定的socket timeout，暫時性HTTP錯誤最多重試一次，並將服務錯誤、輸出驗證失敗與真正語意追問分開。

先前「本次未呼叫真實API」等敘述屬舊版本紀錄。本次新程式已實際完成三輪Gemini問題解析／候選追問／KG查詢／Gemini選證；詳見SERVICE-ROOT-CAUSE.md及service-root-cause.json。這不是全問句正確率或服務可用率保證。重新啟動服務並開始新對話套用v5。

# 通用 KG 問答與對話任務（generic-dialogue-v4）

目前預設使用通用解析／任務／核對／取證管線。本版本不以特定問句或物件ID建立修正分支，已移除「中間那個」的精確問句選擇器。語意位置由共用位置概念與KG描述核對；模型也可從當前候選清單指認候選，但ID必須通過同屋候選白名單驗證。

- 類型白名單由本屋KG實際kind與既有通用類型共同產生；屬性白名單由本屋知識主張的field名稱產生。新增類型與屬性無須增加專屬問句分支。
- dialogue_task.py 統一處理 new_task、refine、change_attribute、clarify。refine保留原查詢屬性；換目標不沿用舊候選；改屬性不黏住原問題。auto只保留給舊格式及明確離線規則相容。
- 缺少獨立結構化屬性時，仍檢查同屋同物件、通過發布規則的其他KG主張，包括背景文字。模型只選有支持性的原文證據；可回傳空選擇表示不支持，不把相關物件的無關文字當答案。若相關性判斷API不可用，不把未驗證的間接文字全部當答案。
- 理解失敗、定位失敗、API不可用與證據不足是不同情況，不將前面三者說成KG無資料。歧義需追問，不能保證任意自然語句零錯誤。

驗證分成schema／狀態／查詢覆蓋及自然語言驗收。validate_generic_tasks.py 覆蓋目前344個標記、33種kind、所有現行主張欄位的狀態繼承，以及各屋可發布欄位的實際查詢。此為程式與schema覆蓋，不是獨立客人問法的理解正確率，也不是Gemini線上成功率。validate_related_evidence.py 驗證未結構化來源支持、空選擇拒答與API失敗不誤用證據。新增測試只使用mock API，未把mock結果宣稱成實際模型成功。

下方文件為歷次版本紀錄；與此說明不同時以本節為準。需重啟服務並開始新對話套用v4。

# 目前預設流程：先理解問題，再檢索

自然語言提問預設先由 Gemini 輸出白名單 JSON 計畫（目標類型與原文、參照物原文、相對方向、上下位置、欲查屬性、對話續問），通過驗證後才執行 KG 候選核對與物件資料查詢。模型不產生任意物件 ID、SPARQL 或事實。明確 ID／使用者確認選項可直接定位；useLlm=false 明確使用離線規則模式。

解析失敗、API不可用、欄位不合法、生成的名稱未出現在問題中，皆停止物件規格查詢並追問，不自動猜測或沿用上個物件。目標、參照與方向由 KG 名稱、別名、定位描述及可發布的背景紀錄核對；缺少關係證據就保留未知。對話中的「下面那個」可繼承正在追問的候選範圍和原查詢屬性。

畫面與 evidenceTrace 顯示「問題理解」及queryUnderstanding.generation，與原有generation（證據選取）分開。因此Gemini可能已理解問題，但因候選仍有兩個而尚未進入選證，畫面會如實區分兩個角色。前一版文件中「Gemini僅選證」的說明屬歷史版本，以下新增段落以此流程為準。

問題理解請求最多等待12秒，不把失敗偽裝成模型成功。本次驗證以mock transport檢驗安全失敗、序列、候選約束及續問；本次真實API測試回傳HTTP503，尚未確認線上解析成功；沒有把mock通過宣稱為Gemini實際理解成功。

# 第一版看屋 RAG（Gemini）

目前實作三條流程：不明確的櫃體先追問、依發布後的 RDF 知識回答、依同屋觀測指引場景。原始知識圖譜仍在同一個 VS Code 專案。

## 開啟

執行根目錄 START.ps1，開啟 http://127.0.0.1:8765/ 。原資料審核頁移至 `/review`；三層本體與資料沒有被替換。

## 啟用 Gemini

在 VS Code 終端機執行：

```powershell
.\house-a-domain\SETUP-GEMINI.ps1
```

依提示在本機輸入 API key（隱藏輸入）與帳號可用的模型 ID。或設定環境變數 GEMINI_API_KEY、GEMINI_MODEL；也可將 .env.local.example 複製為 .env.local 並在本機填寫。

金鑰只由後端讀取，不傳到前端、不放在 URL、不寫進回應或驗證結果。`.env.local` 已列入 gitignore，備份也必須排除此檔。

模型狀態「configured」只代表本機設定齊全；真正成功呼叫才會在該次回答標示 `generation.used=true`。未設定、逾時、API 失敗或輸出不合格時，以檢索證據組裝回答，明確標記本次未使用 Gemini，不冒稱模型已接通。

## 第一版採受控抽取式 RAG

1. 由後端接收 houseId、sceneId、objectId。
2. 候選同名物件不自動合併；多個候選時回傳選項，記住原問題。使用者選擇 ID 或回覆數字後續答原問題。
3. 欄位知識透過 SPARQL 讀取，套用既有 formal／showroom 發布規則；文字與 TF-IDF 檢索也先限制同屋與物件。
4. Gemini 只接收已發布的證據與問題，輸出選取／排序的證據 ID。後端檢查 ID 屬於此次檢索，必要欄位未遺漏，才使用其選擇。
5. 回答的數值與操作內容仍取自原始證據，不直接顯示模型自由寫出的事實。來源、未知欄位、展示設定及正式資料範圍均保留。

這是刻意限制輸出的第一版，不是自由改寫任意長文的聊天機器人。未接語意 embedding；尚未加入真實手冊的物件，也不會聲稱檢索過手冊。

## API 與 AR 串接

POST `/api/rag/chat`，Content-Type: application/json：

```json
{"question":"這個櫃子的尺寸是多少？","houseId":"HOUSE-A","sceneId":"A-SC01","objectId":null,"conversationId":null,"mode":"showroom"}
```

回應含 conversationId、status、message、candidates、citations、routes、generation 與 latencyMs。若 status=clarify，選擇候選後再以相同 conversationId、原 question 與 objectId 呼叫。也可用 question="2" 選擇第二個候選。

切換房屋或場景時應開始新對話；後端拒絕跨屋 conversationId／objectId／sceneId。場景導航回傳 sceneId 與既有 iStaging URL，並以 SPARQL 再核對觀測依據；不會生成 URL，也不宣稱實體步行路線。

目前頁面用左側選單模擬 AR 上下文；尚未修改 iStaging 或讓 iStaging 自動傳入位置。本機服務只綁 localhost，跨來源呼叫預設拒絕。後續部署時再設定正式站台與 AR 的串接方式。

GET `/api/rag/status` 回傳不含金鑰的 Gemini 設定狀態。useLlm=false 可對照純檢索輸出。對話暫存在記憶體，30 分鐘失效，重啟服務後不保留。

## 驗證與限制

`validate_rag.py` 測試櫃體追問與續答、RDF 已知數值、同屋導航、正式模式拒答、跨屋隔離，以及 Gemini REST 請求與非法輸出處理。Gemini 呼叫測試使用替身傳輸，不能當成真實 API 已驗證；沒有金鑰時不做真實外部呼叫。

既有 20 題凍結驗收集已在前一版曝光，仍須另收實際顧客的未曝光問法，並由人工確認答案與場景。資料同一性仍有待核對項目，不能因接了 RAG 就當作全部確證。

Gemini 官方參考：https://ai.google.dev/api/generate-content 、https://ai.google.dev/gemini-api/docs/structured-output 。模型 ID 請依 Google AI Studio 帳號可用清單設定。


## 頁面顯示 Failed to fetch

這表示頁面未收到本機後端回應，不一定是 Gemini 錯誤。可在本機 PowerShell 執行根目錄 `START-BACKGROUND.ps1`，它會在背景啟動並檢查服務是否就緒；不需要一直保留前景終端機。切勿把已開著的 HTML 頁面當成後端仍在運行的證明。


## 提問後辨識目標

左側「你正在詢問」是唯讀結果，不是查詢前置條件。可直接問「烤箱的尺寸是多少？」；API 依名稱、別名、ID、場景及對話上下文解析物件，回傳 `selection`（房屋、觀察場景、物件、解析狀態）。多個候選時先追問，未確認前清除前一物件。只有真正回覆追問選項時，前端才傳 `objectId`。

「目前導覽位置」獨立表示 AR 觀看上下文，預設未提供場景；辨識出的場景是物件的觀察紀錄，不等同已確認的實際房間。辨識結果不自動移動 AR 相機。明確提及另一房屋時重開房屋隔離的對話；同時提及 A、B 時先追問。正式與展示資料發布規則保持生效。

辨識目前使用 KG 名稱／別名與規則；未建模的新稱呼可能需要追問或補充別名，尚非任意自然語言辨識皆已通過驗收。Gemini 的證據整理功能沿用原有設定。

驗證：`python validate_question_target.py`（15 項）、`node validate_rag_ui.cjs`（5 項前端契約）；原有 `validate_rag.py`（35 項）及 `validate_http.py`（10 項）。測試不呼叫付費模型。

修改後須重新啟動正在執行的 Python 服務，並重新整理瀏覽器；既有程序不會自動載入修改的 Python 模組。


## 接待廳背景知識匯入（2026-12-14）

使用者提供39個既有物件標記的資料，並確認除明確推測外皆已由現場量測／產品文件核對。來源 `SRC-A-USER-RECEPTION-20261214` 記為使用者佐證；尚未取得原始文件副本，不標成系統獨立驗證。

匯入156筆現行主張（137筆使用者確認、19筆待確認），透過 claim-history 版本關係取代舊尺寸／估價；未合併身份，也未變更隨屋交付政策。保留內徑、直徑、範圍、面積、每坪／每盞單位、父模組包價與單獨五金價，避免把不同量測基準或計價基準混用。容量保持使用者提供值，不由外尺寸假算內徑。

使用者提供內容整理在 `data/intake/reception-user-specs-20261214.txt`；匯入器 `import_reception_knowledge.py` 可重跑且不重複建立同內容版本。檢核與待確認項見 `data/intake/reception-import-report.json`。烤箱推測型號與配套功能、IH餘熱安全、立牌授權、出口燈法規合規、石材替代材質等混合主張先保留待確認，不經正式或展示問答出口發布。吊燈是否同組保留待查，不宣告 owl:sameAs。

資料更新流程：依 HOUSE-A、HOUSE-B、all 三個 KG_SCOPE 執行 export_graph.py，再執行 build_alignment.py、kg_store.py build、retrieval.py，最後重啟服務。新增 `validate_reception_import.py` 驗證39個ID、主張來源、舊尺寸取代、內外徑基準、估價單位、待確認資訊不外洩及房屋隔離。


## 房屋A其餘場景確認（2026-12-14）

使用者後續明確確認附件中其餘131筆資料，要求移除「模擬補充、待確認、推估」字樣。此批491筆已確認主張以 `SRC-A-USER-REMAINING-CONFIRMED-20261214` 記為使用者確認，保留來源與版本歷史；價格仍為參考估價而非正式報價。整理後原文見 `data/intake/house-a-remaining-user-confirmed-20261214.md`。

來源確認不等於合併身份。7筆跨場景候選關係保存在 `data/intake/remaining-identity-candidates.json`，同一物件與同系列仍有語意差異，不宣告 owl:sameAs。不以候選身份複製實際成交價，只有估價參照；尺寸範圍、條件式用途與替代型態描述保留原意。

匯入器 `import_remaining_knowledge.py` 可重跑且同內容不新增版本。`validate_remaining_import.py` 驗證來源確認、四場景查詢、新值生效、指定字樣移除、估價參照及房屋隔離。接待廳前一批另有待確認主張，並未套用本次其餘131筆的確認去覆寫。

另將兩筆不適用於新尺寸的舊生成層架內徑／容量示例清空，保留版本歷史；未提供的資料不由使用者確認推導成新的數值。


## 可驗證的證據鏈

每次 POST /api/rag/chat 的回應新增 `evidenceTrace`，包含追蹤編號、累計時間、實際執行階段，以及問題／物件／主張／來源／場景／答案的節點與關係。介面回答下方可展開「查看證據鏈與處理流程」。

目前顯示範圍是物件辨識結果、同屋KG現行主張查詢、發布規則允許的主張ID、被保留欄位與理由、文字檢索片段ID、Gemini實際可選與選用的證據ID、模型是否使用與後端組成答案的引用對應。來源卡片保留使用者佐證類型與來源定位。追問或無證據時不建立假的支持鏈；同屋導航以觀察紀錄對應物件及場景。

這是完成請求後的可觀察執行紀錄，不是逐token即時串流，也不是模型隱藏思考鏈。不回傳API金鑰、原始提示、被拒絕主張的值或未發布文件內容。線上仍為 asserted graph lookup，沒有因為加上追蹤而啟用OWL推論。本次沒有修改上層／中層本體或發布政策。

驗證：validate_evidence_trace.py，包含被保留的推測內容不洩漏、追問、導航、範圍不明時不宣稱已查詢、Gemini模擬選證與HTTP回應。前端DOM測試包含證據面板和以純文字呈現HTML內容。


## 相對位置辨識與模型備援

修正「冰箱旁的櫃子有多大」：先分離參照物、位置詞與目標名稱，再依同屋名稱、別名、位置紀錄及已確認背景縮小候選。「有多大／多大」對應尺寸意圖。接待廳目前同時有靠冰箱上櫃REC-C01與下櫃REC-C04，因此應只追問這兩者；補充上方或下方可直接回答。這是根據現有文字位置資料的候選約束，並不是新增經實測的幾何鄰接，也尚未加入LLM問題解析器。

畫面區分物件追問、問題範圍追問、場景導引、Gemini選證成功及API失敗備援。此次一次真實Gemini呼叫回傳HTTP503；沒有修改金鑰或模型設定，也沒有把這次失敗當成模型永久不可用。現有Gemini角色仍為證據ID選取，並非任意問題解析或自由生成答案。


## 明確空間限制與服務版本檢查

新增從房屋既有名稱／別名辨識原句的明確空間限制，並核對LLM計畫不得遺漏或反轉此限制。「檯面上方的收納櫃多大」在接待廳只列REC-C01、REC-C02、REC-C03，不能把檯面當作查詢目標，也不能列下櫃、高櫃。此保護同時適用離線規則及模型解析；修正內容記在 queryUnderstanding.explicitSpatialConstraint、constraintAdjustments。解析API失敗時仍停止規格查詢，不偽裝為LLM理解成功。

有明確參照物且指定當前場景時，不因該場景缺少位置證據而擴大到其他場景。缺少關係資料應追問，不當成不存在。

此次查驗127.0.0.1:8765現有程序仍回傳舊版六櫃候選，且沒有queryUnderstanding或evidenceTrace。因此新增 pipelineVersion=question-plan-spatial-v2（chat回應與status）。前端偵測到舊版回應會提示重啟，而不繼續呈現舊候選。需執行根目錄RESTART-BACKGROUND.ps1載入新程序，再重新整理頁面。


## 多輪位置補充與原任務保留

pipelineVersion 更新為 question-plan-dialogue-v3。待確認任務獨立保存 rootQuestion、fields、intent、候選ID與最新位置描述。第二輪新增參照物／位置，不再只限於「上面／下面」單一方向才能繼承原任務。例：櫃子有多大 → 檯面上方的收納櫃 → 中間那個，應從6櫃縮至3上櫃，最後回覆REC-C02的尺寸；第二輪不把名稱中的「收納」誤當新容量問題。

有明確新屬性時可改查容量或估價；目標類型改成烤箱等其他物件時不延用舊候選。模型解析暫時失敗時保留尚未完成的追問任務，但不查規格；恢復後可接續補充。房屋或觀看場景變更仍依原隔離規則重置任務。

回應 queryUnderstanding.dialogueContext 記錄原問題、前一輪屬性、實際屬性及縮小後候選，畫面顯示延續任務。規則模式與mock Gemini皆有三輪測試；本次未呼叫真實API。重啟服務並開新對話後套用此版本，既有程序不會自動重載Python模組。
