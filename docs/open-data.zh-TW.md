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
