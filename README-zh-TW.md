# 📡 TeleDigest — Telegram 唯讀型訊息監控助手

> 以唯讀模式監控指定 Telegram 來源，自動彙整訊息並發送報告，降低人工巡檢成本。

---

## 📋 目錄

- [功能特色](#-功能特色)
- [系統架構](#-系統架構)
- [快速開始](#-快速開始)
- [Telegram API 憑證取得教學](#-telegram-api-憑證取得教學)
- [取得 Channel ID 教學](#-取得-channel-id-教學)
- [一鍵列出所有頻道 ID 與名稱](#-一鍵列出所有頻道-id-與名稱)
- [設定說明](#-設定說明)
- [使用方式](#-使用方式)
- [工具指令](#-工具指令)
- [Docker 部署](#-docker-部署)
- [專案結構](#-專案結構)

---

## ✨ 功能特色

| 功能 | 說明 |
|------|------|
| 🔒 **唯讀模式** | 個人帳號僅讀取，絕不執行任何寫入操作 |
| 📋 **白名單管理** | 僅處理白名單內的頻道/群組/私訊，或選擇監控所有聊天 |
| 🏷️ **Tag 偵測** | 偵測 @mention、自訂關鍵字、回覆偵測 |
| ↩️ **回覆偵測** | 有人回覆你的訊息時自動納入報告 |
| 🎯 **模式選擇** | 可選 mention / reply / keyword / all，自由組合 |
| 🌐 **來源選擇** | whitelist（僅白名單）或 all（所有聊天視窗） |
| ⏰ **智能排程** | 白天每小時 / 夜間每 4 小時自動執行 |
| 📊 **格式化報告** | 按來源分組，顯示 tag 類型標籤（📌/🔔/↩️） |
| 🤖 **Bot 自動發送** | 報告自動發送至指定 Telegram 頻道 |
| 🗄️ **歷史查詢** | 支援按來源/發送者/時間範圍查詢 |
| 🐳 **Docker 部署** | 一鍵容器化部署 |

---

## 🏗️ 系統架構

```
白名單頻道/群組/私訊
        │
        ▼
  UserBot Client (Telethon, 唯讀)
        │
        ▼
  訊息過濾器 (Tag檢測 + 時間窗 + 雜訊排除)
        │
        ▼
  SQLite 資料庫
        │
        ▼
  訊息格式化器 (按來源分組)
        │
        ▼
  Bot Reporter (自動發送) → 📊 報告頻道
```

---

## 🚀 快速開始

### 前置需求

- Python 3.12+
- Telegram 個人帳號（用於讀取訊息）
- Telegram Bot 帳號（用於發送報告）

### Step 0：安裝

```bash
git clone https://github.com/your-username/TeleDigest.git
cd TeleDigest
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 1：建立 `.env`

```bash
cp .env.example .env
```

編輯 `.env`，填入以下 **必填** 項目：

| 變數 | 從哪裡取得 | 說明 |
|------|-----------|------|
| `TELEGRAM_API_ID` | [my.telegram.org](https://my.telegram.org) | 個人帳號 API ID |
| `TELEGRAM_API_HASH` | [my.telegram.org](https://my.telegram.org) | 個人帳號 API Hash |
| `TELEGRAM_PHONE` | 你的手機號 | 含國碼，如 `+86912345678` |
| `TELEGRAM_BOT_TOKEN` | [@BotFather](https://t.me/BotFather) | 建一個 Bot 拿 Token |
| `REPORT_CHANNEL_ID` | Step 2 取得 | 報告要發到哪個頻道/群組 |
| `MONITOR_USERNAME` | 你的 TG username | 不含 `@`，用於偵測被 tag |

> 詳細取得教學見下方「🔑 Telegram API 憑證取得教學」

### Step 2：取得頻道/群組 ID

```bash
python -m tools.list_channels
```

第一次執行會要求**登入 Telegram**（輸入驗證碼），之後列出你所有的頻道、群組、私訊和對應 ID。

### Step 3：填白名單 + 報告目標

拿到 ID 後，回去編輯 `.env`：

```bash
# 把你想監控的頻道/群組 ID 用逗號隔開填入
WHITELIST_SOURCE_IDS=-1001234567890,-1001234567891,123456789

# 報告發送到哪裡（從 list_channels 的輸出中選一個）
REPORT_CHANNEL_ID=-1001234567890
```

**如果報告目標是 Group Topic（論壇群組）**，需要多填一個 Topic ID：

```bash
# 先查有哪些 Topic
python -m tools.list_topics --all

# 然後填入
REPORT_CHANNEL_ID=-1001234567890
REPORT_THREAD_ID=646
```

### Step 4：啟動

```bash
# 手動跑一次（測試用）
python main.py --once

# 排程模式（白天每小時、夜間每 3 小時自動執行）
python main.py
```

### 總結：你只需要動 `.env` 這一個檔案

| 你要做的事 | 填什麼 |
|-----------|--------|
| 登入 Telegram | `API_ID` + `API_HASH` + `PHONE` |
| 建 Bot 發報告 | `BOT_TOKEN` + `REPORT_CHANNEL_ID` |
| 選擇監控來源 | `WHITELIST_SOURCE_IDS`（逗號分隔 ID） |
| Tag 偵測 | `MONITOR_USERNAME` |
| 監控模式 | `MONITOR_MODE`（預設 mention,reply,keyword） |
| 來源範圍 | `FETCH_SOURCE`（預設 whitelist） |

`config.yaml` 不需要改，除非你想調整 tag 關鍵字或雜訊過濾參數。

---

## 🔑 Telegram API 憑證取得教學

### 步驟一：取得個人帳號 API ID 與 API Hash

這是讓程式以你的帳號身份讀取訊息（唯讀）。

1. 前往 [https://my.telegram.org](https://my.telegram.org)
2. 輸入手機號碼（含國碼，例如 `+886912345678`），點擊 **Next**
3. 輸入驗證碼（Telegram App 會收到驗證碼訊息）
4. 登入後點擊 **「API development tools」**
5. 填寫應用資訊：
   - **App title**：`TeleDigest`
   - **Short name**：`teledigest`
   - **Platform**：`Desktop`
6. 點擊 **「Create application」**
7. 頁面會顯示 **API ID**（純數字）和 **API Hash**（英數混合字串）

```
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_PHONE=+886912345678
```

> ⚠️ API ID 和 API Hash 是帳號敏感憑證，請勿洩漏或提交到 Git！

### 步驟二：建立 Telegram Bot

Bot 用來發送監控報告到指定頻道。

1. 在 Telegram 搜尋 **@BotFather**
2. 發送 `/newbot`
3. 依照提示輸入 Bot 名稱與 username（必須以 `bot` 結尾）
4. BotFather 會回傳 **Bot Token**：

```
TELEGRAM_BOT_TOKEN=1234567890:ABCDefGhIjKlMnOpQrStUvWxYz
```

5. 建立一個頻道或群組作為報告接收端
6. 將 Bot 加入該頻道並設為管理員

---

## 📺 取得 Channel ID 教學

### 方法一：使用本專案工具（推薦）

詳見下一節「一鍵列出所有頻道 ID 與名稱」。

### 方法二：透過 @userinfobot

1. 在目標頻道轉發一則訊息給 **@userinfobot**
2. Bot 會回傳該頻道的 ID

### 方法三：透過 Telegram Web

1. 打開 [https://web.telegram.org](https://web.telegram.org)
2. 進入目標頻道，查看網址列：`https://web.telegram.org/k/#-1001234567890`
3. `#` 後面的數字就是 Channel ID

### 方法四：透過 @raw_data_bot

1. 轉發目標頻道的任意訊息給 **@raw_data_bot**
2. JSON 中的 `chat.id` 就是 Channel ID

> 💡 頻道/超級群組 ID 通常以 `-100` 開頭，普通群組以 `-` 開頭，個人帳號為正數。

---

## 📋 一鍵列出所有頻道 ID 與名稱

TeleDigest 內建工具，一次拉取帳號中所有對話的 ID 與名稱。

### 基本使用

```bash
python -m tools.list_channels
```

**輸出範例：**

```
==============================
📋 Telegram 對話列表
==============================

── 📢 頻道 ──
  ID                  名稱                      Username
  -1001234567890      系統通知頻道               @system_notify
  -1001234567891      技術分享                   @tech_share

── 👥 群組 ──
  -1001234567892      Backend 開發討論           -
  -1001234567893      DevOps 團隊                @devops_team

── 💬 私訊 ──
  123456789           張三                       @zhangsan

📊 統計：2 頻道 | 2 群組 | 1 私訊 | 共 5 個
```

### 匯出

```bash
# 匯出為 CSV
python -m tools.list_channels --export csv

# 匯出為白名單 YAML（可直接貼入 config.yaml）
python -m tools.list_channels --export yaml
```

> 💡 首次執行需輸入手機驗證碼完成登入，之後自動使用 Session 檔案。

---

## ⚙️ 設定說明

### .env 環境變數

| 變數 | 說明 | 範例 |
|------|------|------|
| `TELEGRAM_API_ID` | 個人帳號 API ID | `12345678` |
| `TELEGRAM_API_HASH` | 個人帳號 API Hash | `abcdef1234...` |
| `TELEGRAM_PHONE` | 手機號碼（含國碼） | `+886912345678` |
| `TELEGRAM_BOT_TOKEN` | Bot Token | `123456:ABC...` |
| `REPORT_CHANNEL_ID` | 報告目標頻道/群組 ID | `-1001234567890` |
| `REPORT_THREAD_ID` | Forum 群組的 Topic ID（選填） | `646` |
| `WHITELIST_SOURCE_IDS` | 白名單來源 ID（逗號分隔） | `-100123,-100456,789` |
| `MONITOR_USERNAME` | 你的 username（不含 @） | `your_username` |
| `MONITOR_MODE` | 監控模式（可組合，逗號分隔） | `mention,reply,keyword` |
| `FETCH_SOURCE` | 來源範圍：whitelist 或 all | `whitelist` |
| `TIMEZONE` | 時區 | `Asia/Taipei` |
| `LOG_LEVEL` | 日誌等級 | `INFO` |

### 報告目標設定範例

```bash
# 📌 範例一：發送到「一般頻道」或「一般群組」（沒有開啟 Topic）
#    只需填 REPORT_CHANNEL_ID
REPORT_CHANNEL_ID=-1001234567890

# 📌 範例二：發送到「Group Topic（論壇群組）」的指定 Topic
#    需同時填 REPORT_CHANNEL_ID 和 REPORT_THREAD_ID
#    用 python -m tools.list_topics --all 查看所有 Topic ID
REPORT_CHANNEL_ID=-1001234567890
REPORT_THREAD_ID=646
```

### 白名單設定

**推薦方式：在 `.env` 設定**（不會被 Git 追蹤）：

```bash
# 用 python -m tools.list_channels 取得所有 ID
# 啟動時自動解析名稱、類型、Forum 狀態
WHITELIST_SOURCE_IDS=-1001234567890,-1001234567891,123456789
```

**備用方式：在 `config.yaml` 設定**（會被 Git 追蹤，注意脫敏）：

```yaml
whitelist:
  # 📢 頻道
  - source_type: channel
    source_id: -1001234567890
    source_name: "My-Channel"

  # 👥 一般群組
  - source_type: group
    source_id: -1001234567891
    source_name: "My-Group"

  # 👥 論壇群組 / Group Topic
  - source_type: group
    source_id: -1001234567892
    source_name: "My-Forum-Group"
    is_forum: true

  # 💬 私訊
  - source_type: user
    source_id: 123456789
    source_name: "John"
```

> 💡 優先順序：`.env WHITELIST_SOURCE_IDS` > `config.yaml whitelist`

### 監控模式設定

```bash
# 模式選擇（可組合，逗號分隔）
# mention  = 有人 @你
# reply    = 有人回覆你的訊息
# keyword  = @all / @everyone 等關鍵字
# all      = 所有訊息（不過濾）
MONITOR_MODE=mention,reply,keyword

# 來源範圍
# whitelist = 只從白名單來源抓取（預設）
# all       = 從所有聊天視窗抓取
FETCH_SOURCE=whitelist
```

| 組合範例 | 效果 |
|---------|------|
| `mention,reply,keyword` + `whitelist` | 預設行為：白名單來源中被 @、被回覆、關鍵字 |
| `mention,reply` + `whitelist` | 只抓被 @和被回覆，忽略 @all |
| `all` + `whitelist` | 白名單來源的所有訊息 |
| `mention,reply` + `all` | 所有聊天中被 @或被回覆 |
| `all` + `all` | 所有聊天的所有訊息（資料量最大） |

### config.yaml（其他設定）

```yaml
tag_keywords:
  - "@all"
  - "@everyone"

noise_filter:
  min_message_length: 5
  filter_emoji_only: true
  filter_system_messages: true

data_retention:
  max_days: 90
```

---

## 🎮 使用方式

```bash
# 排程模式（持續運行，白天每小時/夜間每4小時）
python main.py

# 手動模式（立即執行一次）
python main.py --once
```

### 排程時間

| 時段 | 頻率 | 時間窗 |
|------|------|--------|
| 08:00 - 20:00 | 每 1 小時 | 最近 1 小時 |
| 20:00 - 翌日 08:00 | 每 4 小時 | 最近 4 小時 |

---

## 🛠️ 工具指令

```bash
# 列出所有頻道/群組/私訊 ID
python -m tools.list_channels
python -m tools.list_channels --export csv
python -m tools.list_channels --export yaml

# 列出 Forum 群組的所有 Topic ID
python -m tools.list_topics --all
python -m tools.list_topics -1001234567890

# 查詢歷史訊息
python -m tools.query_history --source -1001234567890
python -m tools.query_history --sender "張三"
python -m tools.query_history --from 2025-02-01 --to 2025-02-08
python -m tools.query_history --tagged-only
```

---

## 🐳 Docker 部署

```bash
# 建置與啟動
docker compose up -d

# 查看日誌
docker compose logs -f

# 手動執行一次
docker compose run --rm telegram-monitor python main.py --once

# 停止
docker compose down
```

---

## 📁 專案結構

```
TeleDigest/
├── main.py                 # 主程式入口
├── src/
│   ├── __init__.py         # 版本號
│   ├── config.py           # 配置管理
│   ├── database.py         # SQLite 資料庫
│   ├── logger.py           # 統一日誌系統
│   ├── userbot.py          # Telegram UserBot 連線
│   ├── fetcher.py          # 訊息抓取 + Tag 偵測
│   ├── filter.py           # 雜訊過濾 + 去重
│   ├── formatter.py        # 訊息格式化
│   ├── bot_reporter.py     # Bot 報告發送
│   ├── scheduler.py        # APScheduler 排程
│   └── security.py         # 安全強化模組
├── tools/
│   ├── list_channels.py    # 頻道列表工具
│   ├── list_topics.py      # Forum Topic 列表工具
│   └── query_history.py    # 歷史查詢工具
├── tests/                  # 測試套件
├── config.yaml             # 白名單與過濾設定
├── .env.example            # 環境變數範本
├── Dockerfile              # Docker 映像
├── docker-compose.yml      # Docker Compose
├── requirements.txt        # Python 依賴
└── CHANGELOG.md            # 版本紀錄
```

---

## 📜 授權

MIT License
