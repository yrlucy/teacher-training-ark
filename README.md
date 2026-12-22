# 教師研習方舟情報站

## 1. 本機預覽
解壓縮後直接雙擊 index.html，不需要安裝程式。初始資料是 2026-12-22 查詢公開公告所得，含已結束及日期待確認項目；不是全量搜尋結果。網頁「重新載入」只重讀已發布資料，不會觸發背景搜尋。

## 2. GitHub 建立與發布（Windows）
1. 登入 GitHub，按 New repository，名稱建議 teacher-training-ark，選 Public，建立空白 repo（不要先加 README）。
2. 安裝 Git for Windows（若已安裝可跳過）。將本資料夾解壓縮，確認根目錄包含 index.html 並且有隱藏的 .github 資料夾。在該資料夾開啟 Git Bash，依序執行：
   ```bash
   git init -b main
   git add .
   git commit -m "Initial Teacher Training Ark"
   git remote add origin https://github.com/【你的GitHub帳號】/teacher-training-ark.git
   git push -u origin main
   ```
   若 Git 要求設定姓名、Email，依提示設定 git config user.name 和 git config user.email；登入由 Git Credential Manager 或 GitHub 完成。不要公開密碼或 Token。
   也可使用 GitHub Desktop 將完整資料夾加入並發布，須保留 .github。
3. Repository → Settings → Pages → Build and deployment → Source 選 GitHub Actions。
4. Repository → Settings → Actions → General：確認允許 Actions 與 GITHUB_TOKEN 寫入內容（Workflow permissions；組織限制時由管理員處理）。
5. Actions →「研習方舟｜搜尋與部署」→ Run workflow → main → Run workflow。第一輪若 push 已觸發但尚未設定 Pages，設定後重跑。
6. 確認 build、deploy 均為綠色，Settings → Pages 點 Visit site。實際網址以 GitHub 顯示為準，通常為 https://【帳號】.github.io/teacher-training-ark/。
7. 每日臺灣時間 08:00、17:00（UTC 00:00、09:00）自動執行。GitHub 排程可能延遲；公開 repo 長期無活動可能被停用，請看 Actions 並重新啟用。

## 3. 搜尋來源與擴大範圍
預設無需 API key，直接讀取 data/sources.json 內 mode=links 的公開 HTML 列表，搜尋符合主題且含研習/工作坊等活動詞的標題連結，再擷取公告。尊重 robots.txt，不登入、不繞過 CAPTCHA。若來源需 JavaScript、互動表單、PDF 或跳轉，目前可能無法取得；監控頁會區分來源連線失敗、手動查詢、搜尋成功等狀態。

全國教師在職進修資訊網目前只有官網入口及選配公開索引查找，尚無已驗證的課程 API 或互動表單自動化。教育局掃描清單初始聚焦少數確認過的公開入口，並非22縣市均已接通。

全網搜尋：選配 Brave Search API（需有效方案，可能收費，請檢查額度及公開展示/保存搜尋資料條款）。API 每次排程每主題最多1次查詢；9主題 × 2次/日約18次搜尋/日，不含重跑。
1. https://api-dashboard.search.brave.com/ 申請可用的 Search API key。
2. GitHub Settings → Secrets and variables → Actions → New repository secret。
3. Name = BRAVE_SEARCH_API_KEY；Secret = 自己的 key。勿將 key 寫入任何前端檔案。
4. 手動 Run workflow，監控頁應顯示各主題的全網索引搜尋結果。搜尋限教育/政府網域，查詢近一月索引，不保證完整或即時；最多處理60筆候選詳情/次。

## 4. 如何調整
- data/topics.json：修改九個既有主題的 keywords 陣列；增設主題使用唯一 id、name、keywords。
- data/sources.json：新增可公開讀取的 edu.tw 或 gov.tw 公告列表，模式 links；須人工查核入口可用。
- data/courses.json：人工校訂日期、各場次、研習代碼、承辦者、原始來源；人工整理記錄 confidence 不使用「自動」開頭。每場次唯一 id；不可捏造日期。closed=true 僅在確認已截止時使用。
- index.html / style.css：改名稱、版面及配色。
- .github/workflows/update-and-publish.yml：改排程，使用 UTC，臺灣時間減8小時。
修改後 commit/push；Actions 會重新產生 data/bundle.js 並發布。不要直接編輯 bundle.js。

## 5. 本版限制與查核規則
- 目前採規則式判讀，沒有使用生成式 AI，不會把未知名額標為可報名。
- 公告日期、課程日期、報名截止分欄，只有明確標籤且單一完整日期才自動擷取。多場次及 PDF 仍需人工核對；未標示時顯示待確認。
- 相同原始網址可更新；不同來源僅在日期加同研習代碼或完全一致標題時合併。不同日期不合併。自動發現項目仍可能重複或漏抓。
- 保留既有資料及原始來源。收藏使用本機瀏覽器 localStorage；不跨裝置同步。CSV 匯出目前篩選結果。未加入 Email 通知、PDF解析、全臺所有縣市專用爬蟲或自動報名。
- 此專案尚未在你的 GitHub 帳號部署；需依上述步驟設定並執行一次以驗證外部連線。

## 6. 本機技術測試
```bash
pip install -r requirements.txt
python -m unittest discover -s tests
python scripts/update.py
python scripts/build.py
```
開啟 index.html 檢視結果。對外連線須在網路可用環境測試；更新失敗不刪除過往資料，應查看監控。
