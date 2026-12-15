# 問題解析失敗：原因與通用修正

檢查日期：2026-12-14。截圖顯示planner_api_unavailable，代表解析呼叫失敗，尚未進入KG查詢；當時執行版本已是v4，並非舊版v2。

## 原因證據

1. 認證模型清單HTTP200，耗時7.86秒，原模型也列在清單。這只能證明憑證可取得清單，不證明生成可用。
2. 原gemini-4-hydrogen生成曾20.1秒後HTTP503；另一呼叫設定socket timeout30秒，總耗時38.85秒後TimeoutError。代理／握手等階段可能使牆鐘時間大於單次socket timeout。
3. 問題解析器另外硬設min(configuredTimeout,12)，把原本30秒縮短為12秒。所有OSError又被合併為planner_api_unavailable，導致介面把服務錯誤當作使用者描述不清楚。
4. 服務失敗前尚未建立候選任務時，原問題沒有被保留，下一輪補充失去上下文。另有通用狀態問題：模型把同類目標的純位置補充標成new_task、fields留空時，會丟失原屬性。

## 修正

使用API回覆建議且已實測成功的gemini-3.5-flash-lite，保留既有金鑰。已更新本機模型設定及公開範例檔，不將金鑰寫入報告。

解析與選證共用model_transport.py：對暫時性HTTP錯誤最多重試一次，後續嘗試使用剩餘設定預算；不重試憑證／型號404等永久錯誤，不承諾底層urllib的牆鐘時間必然等於socket timeout。

service_errors.py區分HTTP、逾時、DNS、TLS及連線錯誤，只回傳代碼、類型與耗時，不回傳原始例外文字、標頭或金鑰。服務錯誤用service_unavailable，輸出驗證錯誤用processing_error，真正語意需要補充才用clarify_understanding。

失敗時保留最多4輪原問題，成功後清除或轉入待確認任務；同屋／場景隔離規則繼續生效。介面提供重試已保留問題，不再要求使用者以改寫描述修復服務連線。

任務模組新增結構性一致性限制：同一目標類型、仍在待確認候選中、只有新增辨識限制且沒有新屬性時，保留原任務。這個限制不包含特定問句或物件ID；模型提出的操作與實際套用操作都進入證據鏈。

## 真實驗證

替代模型以真實API約8.23秒產生合法計畫。新程式的真實三輪對話依序為clarify、clarify、answered，保留dimensions任務，最後引用REC-C02尺寸60×35×78cm；第二輪一次暫時性失敗經有限重試後成功，最後的證據選取也有實際使用Gemini。

這證明此次新程式的當次端到端測試成功，不代表所有問句都正確或外部模型服務永遠可用。詳細安全測試位於validate_service_recovery.py、validate_generic_tasks.py及現有回歸套件。

套用目前服務需執行專案根目錄RESTART-BACKGROUND.ps1並重新整理；狀態端點應顯示service-recovery-v5。
