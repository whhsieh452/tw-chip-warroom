# 台股籌碼戰情室（TW Chip Warroom）

全自動每日盤後更新的台股籌碼分析與全方位選股儀表板，透過 **GitHub Pages** 發布為固定網址，並由 **GitHub Actions** 於每個台灣股市交易日 **21:00（UTC+8）** 自動抓取最新盤後數據並更新網頁。

## 專案檔案結構

```text
tw-chip-warroom/
├── index.html                      # 主畫面（內建基準快照秒開，開啟時自動 fetch 最新 data.json）
├── data.json                       # 每日盤後完整數據（由 GitHub Actions 自動更新）
├── data/
│   ├── cache_20d.json              # 上市普通股近 20 日收盤滾動快取（計算 MA20 與創 20 日新高）
│   └── resonance_history.json      # 近 5 日共振名單快照（計算次日勝率與等權報酬）
├── scripts/
│   └── update_warroom.py           # 純 Python 3 標準函式庫自動更新引擎（免安裝任何套件）
└── .github/
    └── workflows/
        └── update.yml              # 平日 UTC 13:00 (台灣 21:00) 自動排程＋手動觸發按鈕
```

## 快速上架步驟

1. 在 GitHub 建立新的公開 Repo，建議命名為 **`tw-chip-warroom`**（不要勾選 Add a README）。
2. 將解壓縮後的全部檔案（含 `.github/` 隱藏資料夾）上傳並推到 `main` 分支。
3. 進入 Repo 的 **Settings → Pages**：
   - Source 選擇 **Deploy from a branch**
   - Branch 選擇 **`main`**、資料夾選 **`/ (root)`**，按下 **Save**。
4. 進入 Repo 的 **Settings → Actions → General → Workflow permissions**：
   - 確認勾選 **Read and write permissions**，按下 **Save**。
5. 等待約 1–2 分鐘，即可透過固定網址開啟儀表板：
   `https://<你的GitHub帳號>.github.io/tw-chip-warroom/`
6. 若想立即測試自動更新，進入 **Actions → Update TW Chip Warroom Daily → Run workflow** 即可手動觸發。

## 進階功能（v2 升級）

### 1. 籌碼分析深度
- **🔄 ETF 換股干擾濾網**：全域風控濾網列新增「過濾 ETF 換股干擾」開關，並在土洋對作／投本比等榜單自動標記高息 ETF 換股期干擾標的。
- **🔍 融資「減錢增張」假減肥偵測**：大盤融資維持率卡片同步對比融資金額與融資張數變動。
- **🐋 集保千張大戶 3 模式＋週趨勢圖**：支援「大戶週增吸籌」、「大戶吃貨＋散戶撤退（雙向鎖碼）」、「千張大戶高集中」三模式切換，個股詳情頁內建大戶 vs. 散戶週趨勢圖。

### 2. 自選股跨裝置同步 & PWA 手機 App
- 在「自選股盤後健診」點擊 **「🔗 複製同步連結」**，將網址貼到手機瀏覽器打開即可無痛同步自選清單。
- iPhone (Safari) 點分享 →「加入主畫面」；Android (Chrome) 點選單 →「安裝應用程式」，即可全螢幕離線快取開啟。

### 3. 每日 21:00 盤後主動推播（選配）
於 GitHub Repo 的 **Settings → Secrets and variables → Actions** 新增以下任一組 Secrets（未設定會自動略過，不影響排程）：
- **Telegram**：`TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`
- **Discord**：`DISCORD_WEBHOOK_URL`
- **Email (Gmail)**：`SMTP_USER`、`SMTP_PASS`（Gmail 應用程式密碼）、`NOTIFY_EMAIL`
- **自選股異常雷達**（於 **Variables** 分頁新增）：`WATCHLIST_CODES`（例：`2330,2451,3036,6446`）

---

## 自動爬蟲穩定度與資料來源健康機制 (v2.2)

- **休市日 `0 rows` 防呆閘門**：除了檢查證交所 `MI_INDEX` 回傳 `stat == "OK"`，還會驗證「每日收盤行情」列數是否 `>= 500`，避免國定假日（如行憲紀念日）或颱風假覆寫既有 `data.json`。
- **上櫃 (TPEX) 逾時降級與狀態燈**：若晚間櫃買中心 OpenAPI 維護逾時，腳本會自動切換為「上市全量模式」且不混入過期上櫃報價，並在儀表板頂部顯示 `🟢 上市 / 🟡 上櫃維護略過 / 🟢 期權 / 🟢 匯率` 狀態燈。
- **期權／匯率雙來源容錯 + 集保 8 週歷史**：優先直抓期交所 OpenAPI（`DailyForeignExchangeRates`、`PutCallRatio`、`MarketDataOfMajorInstitutionalTradersDetailsOfFuturesContractsBytheDate`）並保留 CSV / Yahoo Finance 備援；每週自動更新 `data/tdcc_history.json`（保留近 8 週）供個股頁「千張大戶 vs 散戶」趨勢圖與連續增持榜使用。
