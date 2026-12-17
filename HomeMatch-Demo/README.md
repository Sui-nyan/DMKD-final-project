# HomeMatch 本機展示

此分支包含推薦房源的 360° 入口、中英文切換、圖譜物件定位、多跳屬性查詢與環景切換。請使用 Windows、Node.js 22.16 以上或 24、Python 3.12。環景需連網。展示屋資料為專題範例，房源地址與實際展示屋地點可能不同。

## 第一次安裝

在此分支的專案根目錄開啟 PowerShell。以下指令會在專案外建立 Python 虛擬環境，並準備獨立的互動圖譜。若已有相鄰的 HomeMatch-Oxigraph 資料夾可略過第一行。

~~~powershell
git clone --single-branch -b homematch-oxigraph https://github.com/Sui-nyan/DMKD-final-project.git ../HomeMatch-Oxigraph
npm.cmd ci
py -3.12 -m venv ../homematch-venv
$env:HOMEMATCH_PYTHON = (Resolve-Path ../homematch-venv/Scripts/python.exe).Path
& $env:HOMEMATCH_PYTHON -m pip install -r knowledge-agent/requirements.txt
Push-Location knowledge-agent/house-a-domain
& $env:HOMEMATCH_PYTHON kg_store.py build
& $env:HOMEMATCH_PYTHON retrieval.py build
& $env:HOMEMATCH_PYTHON validate_graph_objects.py
Pop-Location
npm.cmd run build
~~~

## 每次啟動

開啟 Docker Desktop 供互動圖譜使用。在專案根目錄執行下列指令，保留視窗。切換模式前先按 Ctrl+C 停止原服務。

~~~powershell
$env:HOMEMATCH_PYTHON = (Resolve-Path ../homematch-venv/Scripts/python.exe).Path
.\HomeMatch-Demo\Start-Demo.cmd
~~~

| 啟動檔 | 網址 | 功能 |
| --- | --- | --- |
| Start-Demo.cmd | http://127.0.0.1:13752/ | 本機展示、房源篩選、物件查詢 |
| Start-AI.cmd | http://127.0.0.1:13753/ | 完整展示與 AI 選屋，在提示時輸入自己的 Gemini 金鑰 |
| Start-Graph-Tour.cmd | http://127.0.0.1:13002/zh-TW/tour/house-b?scene=B-SC04&chatOpen=1 | 中文環景問答，可獨立運作 |

可在同一 PowerShell 視窗將啟動檔名稱換成需要的模式。金鑰只供當次啟動使用，不要把金鑰提交到 Git。Docker Compose 是另一種部署方式，請勿與一般展示版同時占用 3000。獨立圖譜與 SPARQL 比較使用 7879 和 7878，來自 homematch-oxigraph 分支。

## 示範

- 台中大雅的更衣間問「沙發在哪裡？尺寸多大？」選黃框淺色會客沙發，核對尺寸和來源，按「切換至會客廳」。
- 內湖島台問「白色壺形花器在哪裡？會隨屋交付嗎？」核對展示設定並切換至接待廳。
- 進入選屋助理的推薦卡，點「觀看 360° 導覽」會開啟同一套 HomeMatch 環景及問答。八筆房源共用兩套展示屋。
