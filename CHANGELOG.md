# 📋 TeleDigest — 功能版本紀錄

> 完整功能清單，按版本分類條列

---

## v1.0.5 — 模式選擇 + 來源選擇

> 📅 2025-02-13

### 監控模式選擇（MONITOR_MODE）

- **mention**：有人 @你（預設啟用）
- **reply**：有人回覆你的訊息（預設啟用）
- **keyword**：@all / @everyone 等關鍵字（預設啟用）
- **all**：所有訊息，不過濾
- **可組合**：逗號分隔，例如 `mention,reply`
- **預設值**：`mention,reply,keyword`

### 來源範圍選擇（FETCH_SOURCE）

- **whitelist**：只從白名單來源抓取（預設）
- **all**：從帳號所有聊天視窗抓取
- **全域抓取**：自動列舉所有對話（頻道/群組/私訊），逐一抓取

### 配置

- **.env.example**：新增 `MONITOR_MODE` 和 `FETCH_SOURCE` 說明
- **config.py**：新增 `get_monitor_modes()` 和 `is_fetch_all()` 方法
- **fetcher.py**：`_detect_tag()` 根據啟用模式過濾，新增 `fetch_from_all_dialogs()`
- **main.py**：`run_batch()` 根據 `FETCH_SOURCE` 選擇抓取策略

---

## v1.0.4 — 回覆偵測 + Tag 類型標籤

> 📅 2025-02-13

### 回覆偵測（Reply Detection）

- **新 tag 類型 `reply`**：有人回覆你的訊息時自動偵測並納入報告
- **自我排除**：自己發的訊息不會觸發 tag（避免自觸發）
- **MentionName 支援**：無 username 的用戶提及（透過 user_id 比對）也能偵測
- **懶載入 user_id**：首次偵測時自動取得當前帳號 ID，不影響初始化速度

### 報告格式強化

- **Tag 類型標籤**：報告中每則訊息顯示觸發類型
  - 📌 mention（@提及）
  - 🔔 keyword（關鍵字如 @all）
  - ↩️ reply（回覆我的訊息）

---

## v1.0.3 — 白名單從 .env 讀取 + 文件強化

> 📅 2025-02-10

### 白名單改從 .env 讀取

- **WHITELIST_SOURCE_IDS**：新增環境變數，逗號分隔來源 ID，避免敏感資訊被 Git 追蹤
- **自動解析**：啟動時透過 Telegram API 自動解析每個 ID 的名稱、類型、Forum 狀態
- **優先順序**：`.env WHITELIST_SOURCE_IDS` > `config.yaml whitelist`
- **config.py**：新增 `get_whitelist_source_ids()` 解析方法
- **userbot.py**：新增 `resolve_sources()` 自動解析來源資訊
- **main.py**：白名單初始化流程重構，支援 .env 優先

### .env.example 改善

- **報告目標**：兩個清楚的範例（一般頻道 vs Group Topic）
- **REPORT_THREAD_ID**：詳細說明何時需要、如何取得
- **WHITELIST_SOURCE_IDS**：完整使用說明

### config.yaml 改善

- **移除真實資料**：白名單區段全部改為脫敏範例
- **list_channels 輸出範例**：完整的工具輸出範例，幫助理解 ID 格式
- **四種白名單類型範例**：channel / group / group topic / user
- **兩步驟教學**：第一步取得 ID → 第二步設定白名單

### README 同步更新

- **README.md**：英文版同步更新設定說明、.env 變數表、config.yaml 範例
- **README-zh-TW.md**：中文版同步更新

---

## v1.0.2 — Bug 修正 + Group Topic 支援

> 📅 2025-02-10

### Bug 修正

- **--once 時間窗修正**：手動模式改用「現在」作為 window_end，確保能抓到最近的訊息
- **timedelta import 修正**：補上 `main.py` 遺漏的 `timedelta` import

### Group Topic 支援

- **bot_reporter**：發送報告時支援 `message_thread_id`，可發送到指定 Topic
- **REPORT_THREAD_ID**：新增環境變數，指定 Forum 群組的 Topic ID
- **Forum 偵測**：`userbot.py` 自動偵測群組是否為 Forum（Topic 群組）
- **list_channels**：顯示 `[Topic]` 標記，方便辨識 Forum 群組
- **list_topics**：新增工具，列出 Forum 群組中所有 Topic 的 ID 與名稱

---

## v1.0.1 — README 文件 + TG API 教學

> 📅 2025-02-10

### 文件

- **README.md**：英文版完整文件，含功能介紹、架構、快速開始、設定說明
- **README-zh-TW.md**：繁體中文版完整文件

### Telegram API 憑證取得教學

- **API ID / API Hash**：圖文步驟教學（my.telegram.org）
- **Bot Token**：@BotFather 建立流程
- **Channel ID 取得**：四種方法（工具 / @userinfobot / Web / @raw_data_bot）

### 一鍵列出所有頻道 ID

- 說明 `python -m tools.list_channels` 用法
- 完整輸出範例（按類型分組：頻道/群組/私訊）
- CSV 與 YAML 匯出說明

---

## v1.0.0 — Docker 容器化 + 測試 + 完整版發布

> 📅 2025-02-10

### Docker 容器化

- **Dockerfile**：基於 Python 3.12-slim，非 root 使用者運行
- **docker-compose.yml**：一鍵部署，含資料持久化、日誌管理、健康檢查
- **.dockerignore**：排除敏感檔案與不必要檔案，減少映像大小

### 測試套件（`tests/`）

- **test_config.py**：設定驗證、YAML 載入、目錄建立測試
- **test_database.py**：訊息 CRUD、白名單管理、批次記錄、去重、清理測試
- **test_filter.py**：過短訊息、純表情、系統通知過濾、去重測試
- **test_formatter.py**：完整報告、空報告、訊息截斷、時間格式化測試
- **test_scheduler.py**：白天/夜間時間窗計算、邊界條件測試

### 完整功能總覽（階段一）

- ✅ Telegram Client API 連線（唯讀模式）
- ✅ 頻道/群組/私訊列表工具
- ✅ 白名單管理與強制執行
- ✅ 訊息抓取 + Tag 偵測（@mention + 關鍵字）
- ✅ 時間窗過濾（白天 1 小時 / 夜間 4 小時）
- ✅ 雜訊過濾 + 訊息去重
- ✅ 按來源分組的格式化報告
- ✅ Bot 自動發送報告到指定頻道
- ✅ APScheduler 排程自動化
- ✅ 歷史訊息查詢工具
- ✅ 安全強化（速率限制、憑證檢查、資料清理）
- ✅ Docker 一鍵部署

---

## v0.7.0 — 歷史查詢 + 安全強化

> 📅 2025-02-10

### 歷史查詢工具（`tools/query_history.py`）

- **按來源查詢**：`--source <ID>` 查詢特定頻道/群組/私訊的歷史訊息
- **按發送者查詢**：`--sender "名稱"` 模糊搜尋發送者
- **按時間範圍查詢**：`--from YYYY-MM-DD --to YYYY-MM-DD`
- **組合查詢**：可同時指定來源 + 時間範圍
- **Tag 篩選**：`--tagged-only` 只顯示有 tag 的訊息
- **格式化輸出**：按來源分組、emoji 標籤、tag 標記

### 安全強化模組（`src/security.py`）

- **速率限制器**：`RateLimiter` 控制 API 呼叫頻率，避免觸發 Telegram 限制
- **白名單強制執行器**：`WhitelistEnforcer` 攔截非白名單來源存取
- **憑證安全檢查**：`CredentialChecker` 檢查 .env 檔案權限、session 目錄權限、預設值偵測
- **資料清理器**：`DataCleaner` 定期清理過期訊息（預設保留 90 天）

---

## v0.6.0 — 排程自動化 + 完整批次處理流程

> 📅 2025-02-10

### 排程器（`src/scheduler.py`）

- **APScheduler 整合**：基於 AsyncIOScheduler 的非同步排程
- **白天排程**：08:00-20:00 每小時執行，時間窗 1 小時
- **夜間排程**：00:00、04:00 執行，時間窗 4 小時
- **時區支援**：根據 `TIMEZONE` 環境變數設定排程時區
- **手動觸發**：`run_once()` 立即執行一次批次

### 主控制器（`main.py` 重寫）

- **TeleDigest 類別**：串接所有模組的主控制器
- **完整批次流程**：白名單 → 抓取 → 過濾 → 儲存 → 格式化 → 發送 → 記錄
- **排程模式**：`python main.py` 啟動排程，等待觸發
- **手動模式**：`python main.py --once` 立即執行一次
- **優雅關閉**：SIGINT/SIGTERM 信號處理，安全關閉所有連線
- **批次記錄**：每次批次的成功/失敗狀態記錄到 batch_runs 表

---

## v0.5.0 — 訊息格式化 + Bot 報告發送

> 📅 2025-02-10

### 訊息格式化器（`src/formatter.py`）

- **按來源分組**：訊息依頻道/群組/私訊分組顯示
- **時間排序**：每個來源內的訊息按時間升序排列
- **統計摘要**：報告末尾附上來源數量與總訊息數
- **空報告**：無訊息時顯示監控狀態與白名單統計
- **訊息截斷**：過長訊息自動截斷至 500 字元
- **Emoji 標籤**：📢 頻道 / 👥 群組 / 💬 私訊 清晰分類

### Bot 報告發送器（`src/bot_reporter.py`）

- **自動發送**：透過 Telegram Bot API 發送報告到指定頻道
- **長訊息分割**：超過 4096 字元自動分割為多則（優先在分隔線處切割）
- **重試機制**：發送失敗自動重試，最多 3 次
- **限流處理**：收到 RetryAfter 時自動等待指定秒數
- **連線測試**：`test_connection()` 驗證 Bot Token 有效性

---

## v0.4.0 — 資料處理層（雜訊過濾 + 去重）

> 📅 2025-02-10

### 雜訊過濾器（`src/filter.py`）

- **過短訊息過濾**：少於 5 字元的訊息自動排除（可設定）
- **純表情符號過濾**：偵測並排除只含 emoji 的訊息
- **系統通知過濾**：識別並排除加入/離開群組等系統訊息
- **Unicode emoji 完整覆蓋**：支援所有 Unicode emoji 區段偵測
- **中英文系統訊息**：支援中文與英文的系統通知模式匹配

### 訊息去重

- **唯一鍵去重**：以 `(message_id, source_id)` 為鍵避免重複處理
- **批次重置**：每次批次開始時重置去重記錄，避免記憶體膨脹

### 設定整合

- **config.yaml 驅動**：過濾規則從 `noise_filter` 設定區段讀取
- **可開關**：每種過濾規則皆可獨立啟停

---

## v0.3.0 — 訊息抓取核心 + Tag 偵測 + 唯讀模式

> 📅 2025-02-10

### 訊息抓取器（`src/fetcher.py`）

- **時間窗抓取**：根據時間窗從指定來源讀取訊息
- **批次抓取**：`fetch_from_whitelist()` 遍歷所有白名單來源
- **指數退避重試**：失敗自動重試，最多 3 次，延遲倍增
- **API 限流保護**：來源間自動延遲 0.5 秒，避免觸發限制

### Tag 偵測

- **Entity 提及偵測**：解析 Telegram MessageEntity 中的 @mention
- **文字搜尋偵測**：備用方案，直接搜尋 `@username` 字串
- **關鍵字偵測**：支援 `config.yaml` 中自訂的 tag 關鍵字（如 `@all`）
- **Tag 分類**：區分 `mention`（提及）與 `keyword`（關鍵字）

### 唯讀模式強制執行

- **方法攔截**：禁止呼叫 `send_message`、`edit_message`、`delete_messages` 等寫入方法
- **ReadOnlyViolationError**：違規時拋出專用例外
- **系統訊息過濾**：自動跳過 `MessageService` 類型訊息

### 訊息解析

- **發送者辨識**：提取 first_name + last_name 或頻道名稱
- **來源類型判斷**：透過 PeerChannel / PeerChat / PeerUser 自動分類
- **完整欄位提取**：message_id、content、sender、timestamp、tag 狀態

---

## v0.2.0 — Telegram 連線 + 頻道列表工具

> 📅 2025-02-10

### UserBot 連線模組（`src/userbot.py`）

- **Telethon Client**：使用個人帳號連線 Telegram Client API
- **Session 管理**：Session 檔案存於 `session/` 目錄，避免重複登入
- **自動登入**：首次需輸入手機驗證碼，後續自動連線
- **對話列表**：`list_all_dialogs()` 取得所有頻道/群組/私訊
- **類型辨識**：自動區分 Channel、Megagroup、Chat、User

### 頻道列表工具（`tools/list_channels.py`）

- **一鍵拉取**：`python -m tools.list_channels` 列出帳號所有對話
- **表格輸出**：按類型分組顯示 ID、名稱、Username、成員數
- **CSV 匯出**：`--export csv` 匯出為 CSV 檔案
- **YAML 匯出**：`--export yaml` 產生白名單設定檔，可直接貼入 `config.yaml`
- **統計摘要**：顯示頻道/群組/私訊數量統計

---

## v0.1.0 — 專案初始化與基礎架構

> 📅 2025-02-10

### 專案結構

- **專案骨架**：建立 `src/` 模組化目錄結構
- **入口點**：`main.py` 系統初始化流程

### 配置管理（`src/config.py`）

- **環境變數載入**：透過 `python-dotenv` 載入 `.env`
- **YAML 設定載入**：支援 `config.yaml` 白名單與過濾設定
- **設定驗證**：啟動時自動檢查必要設定是否齊全
- **目錄自動建立**：`data/`、`logs/`、`session/` 自動建立

### 資料庫（`src/database.py`）

- **SQLite 初始化**：WAL 模式，支援並行讀取
- **messages 表**：原始訊息儲存，含唯一索引防重複
- **whitelist_sources 表**：白名單來源管理
- **batch_runs 表**：批次執行記錄追蹤
- **CRUD 操作**：完整的訊息、白名單、批次記錄增刪查改
- **YAML 同步**：從 `config.yaml` 自動同步白名單到資料庫

### 日誌系統（`src/logger.py`）

- **統一格式**：`[時間] [等級] [模組名稱] [功能] - 訊息內容`
- **模組標籤**：每個模組獨立命名空間
- **功能標籤**：支援 `.tag("功能名")` 鏈式呼叫
- **雙輸出**：同時輸出到 console 與 `logs/teledigest.log`
- **五級日誌**：DEBUG / INFO / WARNING / ERROR / CRITICAL

### 設定檔

- **`.env.example`**：環境變數範本（API 憑證、Bot Token 等）
- **`config.yaml`**：白名單、tag 關鍵字、雜訊過濾、資料保留設定
- **`.gitignore`**：排除敏感檔案（`.env`、`data/`、`session/`、`logs/`）
- **`requirements.txt`**：Python 依賴套件清單

---
