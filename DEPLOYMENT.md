# 部署方式（Bindu Yoga）

兩個網站都用 **GitHub Free for Organizations** 和 GitHub Pages 免費發布，不需要任何付費方案。

| 網站 | 公開網址 | Organization | 公開 repo | 私有來源 repo |
|---|---|---|---|---|
| 瑜伽體式解剖圖譜 | https://binduyoga.github.io/yoga-anatomy/ | `BinduYoga` | `yoga-anatomy` | `yoga-anatomy-src` |
| 梵文測驗（Yoga Chikitsa） | https://binduyoga-chikitsa.github.io/ | `BinduYoga-Chikitsa` | `binduyoga-chikitsa.github.io` | `yoga-chikitsa-src` |

## 為什麼用兩個 Organization
瀏覽器的 localStorage 是以網域（Origin）區分，不以路徑區分。
- yoga-anatomy 將來開放 Google 登入後，登入憑證會存在 `binduyoga.github.io` 的 localStorage。
- 把 Chikitsa 放到另一個 Organization，它的網址就是另一個 Origin，讀不到 Anatomy 的資料。
- Organization 免費，也不算個人帳號，不違反 GitHub 服務條款。

規則：**`BinduYoga` 這個 Organization 只放 yoga-anatomy 一個 Pages 網站。** 以後的新工具，請放到新的 Organization，或其他不開 Pages 的 repo。

## 架構（兩個 Organization 各自一套）
```
私有來源 repo（*-src）  ── 日常開發、提交都在這裡，不公開
        │  GitHub Actions「發布到公開網站」（手動執行＋勾選確認，只限 main）
        │  使用該 Organization 自己的 GitHub App 短效 token
        ▼
公開 repo ── 只有 bot 的 commit，GitHub Pages 從這裡發布
```
- 公開 repo 的 commit 作者、提交者、推送者和 Pages 部署紀錄，都是 `<app 名稱>[bot]`。commit 訊息固定為「Bindu Yoga 網站更新 日期」。
- 每個 App 只安裝在自己 Organization 的那一個公開 repo，權限只有 **Contents: Read and write**。
- App 私鑰只存在私有 repo 的 **repo 層級** Actions Secret，不會出現在任何檔案裡。
- 免費方案的限制：私有 repo 不能使用 Environment 的 Required reviewers 和 Environment secrets，所以本設計改用以下三道防護：
  1. 只能手動執行。
  2. 執行時必須勾選「確認發布」（預設不勾）。
  3. 只能從 `main` 分支發布。

## 一次性設定（Organization Owner 操作）
以下步驟兩個 Organization 各做一次，名稱對照：

| 項目 | BinduYoga（Anatomy） | BinduYoga-Chikitsa（Chikitsa） |
|---|---|---|
| 公開 repo | `yoga-anatomy` | `binduyoga-chikitsa.github.io`（名稱必須完全相同，網址才會是根目錄） |
| 私有 repo | `yoga-anatomy-src` | `yoga-chikitsa-src` |
| App 名稱 | `Bindu Yoga Publisher` | `Bindu Yoga Chikitsa Publisher` |
| App Homepage URL | `https://binduyoga.github.io/yoga-anatomy/` | `https://binduyoga-chikitsa.github.io/` |
| Pages 資料夾 | `/docs` | `/ (root)` |

### 1. Organization
1. 建立 Organization：右上角 **+ → New organization → Free**。聯絡 email 用品牌 Gmail。
2. **Settings → Member privileges**：Base permissions 設為 **No permission**。
3. **People**：把自己的成員身分設為 **Private**。
4. **Settings → Profile**：名稱「Bindu Yoga」，email 用品牌 Gmail，或留空。
5. 建立上表的公開 repo（**不要**勾選自動建立 README，保持空的）和私有 repo。

### 2. GitHub App
1. Organization **Settings → Developer settings → GitHub Apps → New GitHub App**：
   - App name、Homepage URL：見上表
   - Webhook：取消勾選 **Active**
   - Repository permissions：**Contents → Read and write**，其他全部 No access
   - Where can this GitHub App be installed：**Only on this account**
2. 建立後，記下頁面上的 **Client ID**。按 **Generate a private key**，會下載一個 `.pem` 檔。
3. 左側 **Install App** → 安裝到該 Organization → **Only select repositories**：只選上表的公開 repo。

### 3. 私有來源 repo 的 Secret 與 Variable
**Settings → Secrets and variables → Actions**（用 repo 層級，不需要 Environment）：
- **Secrets** 分頁 → **New repository secret**：名稱 `PUBLISHER_PRIVATE_KEY`，內容貼上該 Organization 的 App `.pem` 檔的全部文字。
- **Variables** 分頁 → **New repository variable**：名稱 `PUBLISHER_CLIENT_ID`，內容填該 App 的 Client ID。
- 設定完成後，**刪除電腦上的 `.pem` 檔**，或存進密碼管理器。不要放進任何資料夾或 repo。
- 建議：**Settings → Actions → General → Workflow permissions** 選 **Read repository contents and packages permissions**。

### 4. 第一次發布
公開 repo 是空的，所以還沒有 `main` 分支，Pages 設定裡也就選不到 `main`。**這是正常的**，第一次發布會建立它。
1. 把本機的來源推送到私有 repo 的 `main`。
2. 到私有 repo → **Actions → 發布到公開網站 → Run workflow**：
   - Branch 選 `main`
   - 勾選「確認發布到公開網站」
   - 按 **Run workflow**
3. 完成後，公開 repo 就會有 `main` 分支和第一個 bot commit。

### 5. GitHub Pages（第一次發布之後）
- 公開 repo **Settings → Pages** → Source 選 **Deploy from a branch** → Branch `main`，資料夾見上表 → Save。
- 等 1–2 分鐘出現網址後，勾選 **Enforce HTTPS**。

### 6. 個人帳號隱私
- 個人 GitHub **Settings → Public profile**：關閉 **Include private contributions on my profile**，私有 repo 的活動才不會出現在個人頁面。
- **Settings → Emails**：開啟 **Keep my email addresses private** 和 **Block command line pushes that expose my email**。
- 不要用個人帳號在公開 repo 留言、開 issue 或按星號，這些都會公開顯示帳號。

## 日常更新流程
1. 在本機修改來源。
2. 執行建置：
   - yoga-anatomy：`bash build.sh`
   - yoga-chikitsa：`python tools/build.py`（也會依 `SHARE_URL` 重新產生網址 QR code）
3. 建置會自動掃描機密和非品牌網址，並重新計算 CSP 雜湊與 Service Worker 版本。把建置結果一起 commit。
4. 推送到私有 repo 的 `main`。推送**不會**自動公開。
5. 到私有 repo → **Actions → 發布到公開網站 → Run workflow**，勾選確認後執行。
6. 約 1–2 分鐘後，GitHub Pages 更新完成。使用者下次開啟網站就會拿到新版，序列和學習紀錄不受影響。

## 清除以個人帳號觸發的 Pages 部署紀錄
在公開 repo 的 **Settings → Pages** 開啟或修改設定時，GitHub 會用操作者的個人帳號立即部署一次。公開 repo 的 Actions 和部署紀錄任何人都看得到。清除方式：
1. 到私有 repo → **Actions → 發布到公開網站 → Run workflow**，勾選「確認發布」和「內容沒有變更也重新部署」。bot 會推送一個不改任何檔案的空 commit，觸發由 bot 執行的新部署。
2. 等新部署完成（公開 repo → **Actions** 裡新的「pages build and deployment」，觸發者是 bot）。
3. 公開 repo → **Actions** → 觸發者是個人帳號的每一筆 run → 右上「⋯」→ **Delete workflow run**。
4. 公開 repo 首頁右側 **Deployments → github-pages**：如果還看得到個人帳號的舊部署，可以忽略（已不是使用中的版本），或請我用 API 協助刪除。
- 以後盡量不要再改 Pages 設定；如果改了，就再做一次以上步驟。

## 發布 workflow 會自動檢查
- 沒勾選確認，或不是 `main`：停止，不發布。
- 建置發現機密、或出現品牌以外的 `*.github.io` 網址：停止。
- 建置結果和已提交的不一致：停止。
- 公開內容含有 GitHub noreply email：停止。
- 新 commit 的作者、提交者不是 bot：停止。

## 發布前檢查
- 本機測試通過：
  - yoga-anatomy：`test/run-security-tests.js`、`test/run-sync-tests.js`
  - yoga-chikitsa：梵文測驗手動檢查
- 建置沒有出現 `BUILD BLOCKED`。
- `git diff` 沒有出現個人姓名、私人 email、本機路徑或任何金鑰。
