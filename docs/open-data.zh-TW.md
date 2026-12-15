# 公開資料整合

本分支不含虛構房源或假裝已下載的官方資料。與地圖的接點是房屋 ID、已確認里鄰、座標；不使用距離推定學區。

## 學區
來源：https://data.taipei/dataset/detail?id=678c5215-f14a-47e3-92bd-da43f9d7c7a9
下載 115 學年度國小與國中 CSV，分別匯入。授權：政府資料開放授權條款第 1 版。

```powershell
node scripts/import-open-data.mjs school ./downloads/schools.csv 115
```

CSV 必須是 UTF-8，保留官方標頭。一次匯入一份合併後的國小／國中 CSV（合併時只保留一次標頭），目前匯入會原子替換整份快照，不會累加。無法解析的鄰規則會拒絕匯入，請人工核對，不可刪除規則後假裝匹配。共享學區保留多筆，並不等於保證入學。

快照 data/open-data/school.json 含來源、擷取時間、原始檔 SHA-256、學年度；未匯入回傳 not_loaded，檔案損毀回傳 invalid_data，查無符合回傳 no_match。

學區工具不依賴 HOUSING_PROVIDER；Gemini API Key 仍依現有聊天服務設定。此版本尚未自動把房屋地址轉成里鄰，必須由確認的房屋資料或使用者提供，不得讓模型猜測。

## 實價登錄（買賣）
官方來源：https://plvr.land.moi.gov.tw/DownloadOpenData 。依官方下載規範取得特定縣市「買賣」CSV，非租賃、預售；請先確認原始檔種類。保留原始中文表頭，可處理第二列英文欄名。BIG5 檔請先轉 UTF-8。

```powershell
node scripts/import-open-data.mjs transaction ./downloads/taipei-sale.csv 臺北市
```

每份快照對應一個縣市買賣檔；不混合租賃與預售。回傳行政區範圍、日期、建物類型、面積（平方公尺）、樣本數、中位數（元/平方公尺、元/坪），排除所有備註非空、含車位、無效價格及非建物交易；此保守規則可能排除正常案件。樣本少於 5 筆明示 smallSample。沒有資料不可回報價格為 0，亦不可當成即時房源、估價、步行周邊或同棟成交。未實作特殊交易備註語意分類，也不暴露原始地址或完整備註給模型。

## 空氣品質
來源：https://data.moenv.gov.tw/dataset/detail/AQX_P_432 。環境部每小時發布 AQI、PM2.5、測站座標和發布時間。設定伺服器環境變數 MOENV_API_KEY，不得放進 NEXT_PUBLIC_* 或 Git。

Agent 工具 lookup_air_quality 接收已確認的房屋經緯度，在 30 公里內選最近測站，標示球面直線距離、時間、快取狀態與測量範圍。空白/非數值欄位為 null，不是 0；超過兩小時或異常未來時間回傳 stale，不得稱為即時值。上游 10 秒逾時，記憶體快取 10 分鐘；服務錯誤回 unavailable，非查無測站。測站讀值不代表室內品質或全年狀況。

## 驗證與串接
```powershell
npm run test:open-data
npm run typecheck
npm run lint
```

測試使用標記為 fixture 的合成資料，未冒充官方下載資料。匯入前先自行從官方下載頁取得 CSV 並確認授權；本環境沒有成功下載官方原始檔，也沒有呼叫真實 Gemini/空品 API。尚未自動地理編碼、建圖或把資料寫入 Neo4j；來源快照與查詢結果可供後續 KG 匯入。現有聊天工具已接上這三種查詢，地圖尚需傳入已確認位置。資料未載入時會明確回報，不生成假學區或假成交數字。

本次驗證：Node 24 原生測試通過；目前無 node_modules，npm ci --offline 因 zod-validation-error 快取缺失失敗，因此尚未執行完整 TypeScript、lint、Next.js build 或實際聊天驗收。請在有網路的開發環境 npm ci 後執行上述檢查。
