# HomeMatch 看房知識圖譜

想先看資料，可下載整份專案、解壓縮後開啟 preview.html。這是離線快照，連到外部環景需要網路。修改 Neo4j 不會同步更新快照。

|資料夾|實景 ID|模擬 ID|模擬紀錄|
|---|---|---|---|
|neihu 內湖|NH01|DEMO-01|170|
|daya 台中大雅|DY01|DY-DEMO-01|200|

實景觀察與模擬數據分開存放。模擬數值只供課堂展示。每個資料夾的 Import.cypher 已包含匯入內容，Expansion.csv 供查閱，Queries.cypher 提供範例查詢。

## 第一次在 Windows 建立資料庫

1. 安裝並啟動 Docker Desktop（Linux 容器），安裝 PowerShell 7。首次下載映像需要網路，請保留本機 7474 和 7687 連接埠。
2. 在解壓後看得到 neihu 和 daya 的資料夾中，於檔案總管網址列輸入 pwsh 並按 Enter。
3. 在 PowerShell 逐行執行下列兩個指令。第一個腳本建立容器時設定至少 8 字元且不含斜線 / 的專用密碼。第二個沿用同一密碼。若已存在同名專案容器，腳本會對原資料庫執行匯入。已匯入者直接跳到日常啟動。

~~~powershell
pwsh -File .\neihu\Start_HomeMatch_Neo4j.ps1
pwsh -File .\daya\Start_HomeMatch_Neo4j.ps1
~~~

腳本使用 neo4j:2026.11.0。請勿把密碼寫入檔案或上傳 Docker 設定。保留原容器，移除容器前請備份資料。

## 日常啟動

啟動 Docker Desktop，在 PowerShell 執行以下指令。

~~~powershell
docker start homematch-indoor-neo4j
~~~

開啟 [Neo4j Browser](http://localhost:7474/browser/)，使用 bolt://localhost:7687、帳號 neo4j 和先前設定的密碼登入，選 neo4j 資料庫。每位組員的 localhost 都指向自己的電腦。

## 在 Neo4j Browser 驗證

只貼下面的 Cypher，每次一段，按 Run。若出現 Invalid input 'pwsh'，請將 pwsh 指令移到 PowerShell 執行。

~~~cypher
MATCH (p:Property)-[:HAS_SPACE]->(:Space)-[:HAS_OBJECT]->(:IndoorObject)-[:HAS_RECORD]->(r:IndoorRecord {data_origin:'synthetic'})
RETURN p.property_id AS id, count(DISTINCT r) AS records ORDER BY id;
~~~

預期 DEMO-01 有 170 筆，DY-DEMO-01 有 200 筆。接著切到 Graph 看兩間房源的實景。

~~~cypher
MATCH path = (:Property)-[:HAS_TOUR]->(:VirtualTour)-[:HAS_SCENE]->(:TourScene)
RETURN path;
~~~

用完在 PowerShell 執行 docker stop homematch-indoor-neo4j。
