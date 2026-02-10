# 📋 TeleDigest — 功能版本紀錄

> 完整功能清單，按版本分類條列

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
