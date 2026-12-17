# HomeMatch 互動式看房知識圖譜

本分支獨立提供台北內湖、台中大雅兩個 iStaging 導覽的 RDF 資料與互動式圖譜。下載時請選 homematch-oxigraph 分支。GitHub 保存程式與資料，每位組員在自己的電腦上執行。

| 資料夾 | 開啟網址 | 功能 |
| --- | --- | --- |
| [oxigraph-7878](oxigraph-7878/) | [Oxigraph](http://localhost:7878/) | Turtle 資料、SPARQL 查詢範例與資料庫網頁 |
| [graph-7879](graph-7879/) | [互動圖譜](http://localhost:7879/) | 房源篩選、中文搜尋、場景跳轉、媒體與模擬資料 |

## 一次啟動兩個服務

安裝 Docker Desktop（Linux 容器）和 Node.js 22 或 24，先啟動 Docker Desktop。第一次需要連網下載官方 Oxigraph 映像。無須 npm install。僅在本機開放連接埠。

下載此分支的 ZIP 並解壓，在看得到 start.cjs 的資料夾開啟 PowerShell，執行下列指令。Windows 也可以雙擊 Start-HomeMatch.cmd。

~~~powershell
node start.cjs
~~~

保留終端機視窗，開啟上方兩個網址。若要以 Git 下載，可直接執行以下三行。

~~~powershell
git clone --single-branch --branch homematch-oxigraph https://github.com/Sui-nyan/DMKD-final-project.git HomeMatch-Oxigraph
cd HomeMatch-Oxigraph
node start.cjs
~~~

第一次啟動會建立 homematch-oxigraph 容器與 homematch-oxigraph-data 資料卷。只有預設圖為空時才匯入兩份 TTL。既有資料庫會保留，若原本已有其他資料或連接埠被占用，可在 PowerShell 另開一組獨立環境。

~~~powershell
$env:OXI_PORT='17878'
$env:GRAPH_PORT='17879'
node start.cjs
~~~

自訂連接埠時，請使用終端機顯示的網址。此例的容器為 homematch-oxigraph-17878。

## 分開執行與停止

- 只啟動資料庫及匯入資料可執行 `node start.cjs --db-only`。
- 資料庫就緒後，單獨啟動圖譜可執行 `node graph-7879/server.cjs`。請保留兩個資料夾的相對位置。
- Ctrl+C 可停止此視窗啟動的網頁。要停止預設資料庫可執行 `docker stop homematch-oxigraph`。若啟動前已有服務，請先確認其他人沒有使用它。

## 展示與核對

1. 在 7879 選「全部標記」。內湖有 50 個、大雅有 35 個，包含 50 個資訊標籤、20 個跳轉熱點、15 個媒體標記。雙擊場景即可聚焦，點媒體後可從右側開啟原站連結。
2. 切換「專題標籤」可查看另行整理的 44 筆觀察標籤。370 筆模擬紀錄僅供示範。廚房剩餘備料長度的模擬結果為內湖 125 cm、大雅 145 cm。
3. 在 7878 貼上 oxigraph-7878 內任一 .rq 的內容執行。下列查詢對這份全新匯入的預設圖應回傳 7,783。

~~~sparql
SELECT (COUNT(*) AS ?triples) WHERE { ?s ?p ?o }
~~~

HomeMatch.ttl 包含原始觀察和模擬紀錄，iStaging.ttl 補充標籤、對象、熱點和媒體網址。這是本機展示版的資料快照，與主分支 knowledge-agent 的整合圖譜分開。外部圖片、影片、文件與網站需要網路，內容由原站提供。

來源為 [台北內湖](https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219) 和 [台中大雅](https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9)。
