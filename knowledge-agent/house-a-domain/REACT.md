# 受控ReAct第一版（bounded-react-v6）

問答API預設在既有問題理解與KG初始候選核對後，進入ReAct工具循環：模型輸出一個工具動作、程式驗證並執行、工具結果作為下一次決策的觀察。模型不能輸出自由規格答案、任意SQL/SPARQL或工具清單外動作。不要求或顯示模型內部思考鏈。

## 工具與限制

| 工具 | 用途 |
|---|---|
| find_objects | 以原問題中的描述與位置，縮小既有同屋候選；不擴大或憑空選ID |
| get_object_facts | 從RDF讀取指定物件屬性，套用發布規則；缺欄位回傳notRecorded |
| search_related_evidence | 讀取同物件可發布主張、文件片段與使用者確認的媒體參照 |
| get_scene_routes | 用同屋RDF觀察紀錄查場景；僅為虛擬導覽，不捏造實體路線 |
| ask_clarification | 候選不唯一或問題缺屬性時追問 |
| answer_with_sources | 只能引用工具已取得的證據ID，由伺服器組成答案 |
| abstain | 檢查相關證據後仍不足時停止 |

最多4次工具呼叫、最多5次模型決策；重複動作會停止，連續2次無效動作會停止。工具只讀，不修改KG、同一性或原始資料。每次工具讀取與輸出答案前重新檢查資料快照。參數型別、候選、房屋、屬性與證據ID由程式驗證；模型無法透過參數切換房屋。

候選未唯一時不能對任意一個物件輸出答案。不能在未查相關證據前宣稱不足；所問結構化證據已取得時不得直接abstain。超限、工具參數錯誤或控制器失敗是processing_error/service_unavailable，不冒稱KG沒有資訊。工具與控制器錯誤會保留目前任務，供重試。

Open Data能效查詢沿用既有專用出口；useLlm=false仍用原離線管線。內部converse的use_react參數預設False供既有測試與整合相容，HTTP問答入口以use_react=True啟用新流程。

## 證據鏈

回應新增agent：架構名稱、工具預算、決策服務狀態與真實工具觀察；evidenceTrace加入react_decision、react_observation。介面顯示ReAct工具次數，原本問題理解、候選追問、來源及場景導引介面繼續使用。

## 驗證

validate_react.py驗證A/B正向回答、跨屋參數拒絕、非法欄位、位置限制、發布過濾、依觀察改查相關證據、導航觀察來源、虛構引用拒絕、歧義追問與重複動作停止。其他既有測試維持通過。

真實Gemini API兩個案例：

1. 接待檯尺寸：模型選get_object_facts → 取得尺寸證據 → answer_with_sources；回答160×65×105cm並引用現行主張。
2. 接待檯保固：模型選get_object_facts → 發現無可發布保固 → search_related_evidence → 仍無支持證據 → abstain；沒有生成保固年限。

這是當次實際執行成功，不代表所有自然語句或雲端可用率保證。後續仍需未參與建模的客人問法驗收、延遲與工具選擇正確率評估。

重啟專案根目錄RESTART-BACKGROUND.ps1、重新整理並開始新對話後套用v6。
