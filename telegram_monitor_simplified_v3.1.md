# Telegram 唯讀型訊息監控助手 需求文件 v3.1 (簡化版)

## 📐 專案架構總覽

本專案採用**階段式開發**策略，分為兩大階段：

```
階段一：基礎監控系統（必須完成）
   ↓
階段二：RAG 智能助理（可選升級）
```

---

# 🎯 階段一：基礎監控系統（核心功能）

## 1. 專案目標
建立一套 Telegram 訊息監控助手，以**唯讀模式**運作，針對指定來源自動彙整訊息，降低人工巡檢成本。

---

## 2. 監控對象範圍
- 頻道（Channels）
- 群組（Groups 同時兼容 Topics）
- 私訊（Private Messages）

> **來源選擇（`FETCH_SOURCE`）：**
> - `whitelist`（預設）：僅限白名單內的監控對象
> - `all`：從帳號所有聊天視窗抓取

---

## 3. 帳號與角色需求

### 3.1 監控端（資料讀取）
- **帳號類型：** 個人 Telegram 帳號（User 模式）
- **使用技術：** Telegram Client API（非 Bot API）
- **權限：** **唯讀（Read-Only）**，絕不執行任何寫入操作
- **職責：** 
  - 讀取白名單內的頻道/群組/私訊訊息
  - 僅處理符合條件（被 tag + 時間區間）的訊息

### 3.2 回報端（結果發送）
- **帳號類型：** Telegram Bot 帳號
- **使用技術：** Telegram Bot API
- **職責：**
  - 接收監控端整理後的結果
  - 發送訊息摘要到指定頻道

### 3.3 階段一分離原則
```
個人帳號（UserBot）──讀取──> 白名單來源
         │
         ▼
    本地資料庫 + AI 分析
         │
         ▼
Bot 帳號 ──發送──> 指定報告頻道
```

---

## 4. 核心運作原則
1. ✅ 監控端（個人帳號）必須為**唯讀模式**
2. ✅ 來源範圍可選：**白名單**（預設）或**所有聊天視窗**
3. ✅ 抓取模式可選：**mention / reply / keyword / all**，可自由組合
4. ✅ 原始訊息需**落地保存**於本地資料庫
5. ✅ 需產出**可閱讀的訊息彙整**內容，包含 tag 類型標籤
6. ✅ 每次排程時間到達並完成整理後，需**自動發送結果**

---

## 5. 時段與抓取頻率需求
| 時段 | 抓取頻率 | 時間窗 |
|------|---------|--------|
| **08:00 - 20:00** | 每 **1 小時** | 最近 1 小時 |
| **20:00 - 翌日 08:00** | 每 **4 小時** | 最近 4 小時 |

### 執行時間點範例
```
白天： 08:00, 09:00, 10:00, ..., 19:00, 20:00
夜間： 20:00, 00:00, 04:00, 08:00
```

---

## 6. 抓取條件需求

### 監控模式選擇（`MONITOR_MODE`）
可透過環境變數 `MONITOR_MODE` 選擇抓取條件，可組合（逗號分隔）：

| 模式 | 觸發條件 |
|------|----------|
| `mention` | `@username` 被提及（含 entity 和文字搜尋） |
| `reply` | 有人回覆我的訊息 |
| `keyword` | 預定義關鍵字（如 @all、@everyone） |
| `all` | 所有訊息（不過濾） |

**預設值：** `mention,reply,keyword`

### Tag 定義
- `@username` 形式的提及（mention）
- 無 username 的用戶提及（透過 user_id 比對）
- 預定義的關鍵字（keyword）
- 有人回覆我的訊息（reply）
- 自己發的訊息不觸發（避免自觸發）

### 範例
```
時間：10:00 執行（MONITOR_MODE=mention,reply,keyword）
時間窗：09:00-10:00

來源 A（群組）：09:30 有訊息包含 @myusername → ✅ mention
來源 B（群組）：09:35 有人回覆我 09:20 的訊息 → ✅ reply
來源 C（頻道）：09:45 有訊息含 @all → ✅ keyword
來源 D（頻道）：09:45 有訊息但無 tag → ❌ 本次忽略
來源 E（私訊）：08:50 有訊息但在時間窗外 → ❌ 本次忽略
```

---

## 7. 時間窗規則
1. **白天批次：**僅對應最近 **1 小時**
2. **夜間批次：**僅對應最近 **4 小時**
3. **排除規則：**未在對應時間窗內符合模式條件的來源，不納入本次處理（mode=all 時保留所有訊息）

---

## 8. 資料處理需求

### 8.1 關鍵資訊辨識
需從訊息中提取：
- ✅ **來源名稱**（頻道/群組名稱）
- ✅ **時間戳**（訊息發送時間）
- ✅ **發送者**（@ 提及或顯示名稱）
- ✅ **訊息內容**（完整文字內容）

### 8.2 雜訊排除能力
需過濾以下非實質內容：
- ❌ 純表情符號訊息
- ❌ 過短訊息（少於 5 個字元）
- ❌ 系統通知訊息

### 8.3 歷史紀錄保留
- ✅ 原始訊息完整儲存
- ✅ 訊息來源資訊（頻道/群組/私訊 ID）
- ✅ 時間戳記
- ✅ 分析結果關聯

---

## 9. 輸出與通知需求

### 9.1 輸出格式：按來源分組的清單式
**要求：**
- ✅ 採用**按來源分組**的格式
- ✅ 每則訊息一行，包含時間、發送者、內容
- ✅ 清晰呈現各來源的訊息狀態

**輸出範例：**
```
📊 訊息監控報告
⏰ 統計時間：2025-02-08 10:00 (最近1小時)

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📢 【群組：Backend 開發討論】
🕐 [09:55] @張三 📌
生產環境 API 響應時間異常，需要排查一下

🕐 [09:42] @李四 ↩️
回覆 @張三：我看一下日誌，可能是資料庫連接池的問題

🕐 [09:38] @王五 🔔
Kubernetes staging 環境配置已更新完成

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📢 【頻道：系統通知】
🕐 [09:45] @趙六 📌
SSL 證書將在 3 天後到期，請盡快更新

🕐 [09:20] @錢七 🔔
監控告警：Redis 連接數超過閾值

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💬 【私訊：周八】
🕐 [09:30] @周八 📌
請問一下測試環境的資料庫連接資訊是什麼？

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 統計摘要：
- 📢 群組：2 個
- 📣 頻道：1 個  
- 💬 私訊：1 個
- 📝 總訊息數：6 則

📌 = @提及 | 🔔 = 關鍵字 | ↩️ = 回覆我的訊息
```

### 9.2 無訊息時的輸出
**當時間窗內沒有被 tag 的訊息時：**
```
📊 訊息監控報告
⏰ 統計時間：2025-02-08 15:00 (最近1小時)

✨ 最近1小時內無新訊息

📍 監控中的來源：
- 5 個群組
- 3 個頻道
- 2 個私訊對象
- 運作正常 ✅
```

### 9.3 自動發送機制
- ✅ 每個排程週期完成整理後，**自動發送**
- ✅ 發送者：**Telegram Bot 帳號**
- ✅ 發送目標：**指定的 Telegram 頻道**
- ✅ 發送時機：每次批次處理完成後立即發送
- ✅ 無論有無訊息都發送（讓你知道系統正常運作）

### 9.4 歷史查詢支援（階段一基礎版）
- ✅ 支援查詢特定來源的歷史訊息
- ✅ 支援按時間範圍查詢
- ✅ 支援按發送者查詢

---

## 10. 安全與合規需求

### 10.1 唯讀強制執行
```
❌ 禁止操作：
- send_message()
- edit_message()
- delete_message()
- forward_message()
- 任何寫入型操作
```

### 10.2 白名單強制執行
```
✅ 允許讀取：
- 白名單內的頻道 ID
- 白名單內的群組 ID
- 白名單內的私訊對象 ID

❌ 拒絕處理：
- 任何非白名單來源
- 未授權的資料請求
```

### 10.3 資料安全
- ✅ 原始內容**不得外流**至未授權環境
- ✅ 敏感資訊需加密儲存
- ✅ API 憑證需安全管理（環境變數）

### 10.4 帳號風險控制
- ✅ 避免頻繁操作觸發 Telegram 限制
- ✅ 錯誤重試機制（指數退避）
- ✅ Session 檔案管理（避免重複登入）

---

## 11. 日誌輸出需求

### 11.1 日誌格式規範
所有模組的日誌需遵循統一格式：

```
[時間] [等級] [模組名稱] [功能] - 訊息內容
```

**範例：**
```
[2025-02-08 10:00:15] [INFO] [UserBot.MessageFetcher] [抓取訊息] - 開始抓取時間窗：09:00-10:00
[2025-02-08 10:00:16] [INFO] [UserBot.MessageFetcher] [白名單過濾] - 檢查來源：Backend群組 (-987654321)
[2025-02-08 10:00:17] [INFO] [UserBot.MessageFetcher] [Tag檢測] - 發現 tag：@myusername (訊息ID: 12345)
[2025-02-08 10:00:18] [INFO] [Database.Repository] [儲存] - 已儲存訊息：ID=12345, 來源=Backend群組
[2025-02-08 10:00:20] [INFO] [Analyzer.Claude] [分析] - 開始分析 3 則訊息
[2025-02-08 10:00:25] [INFO] [Formatter.MessageGrouper] [格式化] - 按來源分組完成
[2025-02-08 10:00:26] [INFO] [Bot.Reporter] [發送] - 報告已發送至頻道：@my_report_channel
[2025-02-08 10:00:27] [INFO] [Scheduler] [完成] - 本次批次處理完成
```

### 11.2 日誌等級定義
- **DEBUG**：詳細的除錯資訊
- **INFO**：一般操作資訊
- **WARNING**：警告訊息（不影響運作）
- **ERROR**：錯誤訊息（功能失敗）
- **CRITICAL**：嚴重錯誤（系統中斷）

### 11.3 模組化日誌要求
每個模組需包含：
1. ✅ **啟動日誌**：模組初始化訊息
2. ✅ **操作日誌**：每個主要操作的進出點
3. ✅ **結果日誌**：操作結果摘要
4. ✅ **錯誤日誌**：異常處理與堆疊資訊

---

## 12. 階段一資料庫設計

### 12.1 核心資料表

```sql
-- 原始訊息表
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id BIGINT NOT NULL,
    source_type TEXT NOT NULL,  -- 'channel', 'group', 'user'
    source_id BIGINT NOT NULL,
    source_name TEXT,
    content TEXT NOT NULL,
    sender_id BIGINT,
    sender_name TEXT,
    timestamp DATETIME NOT NULL,
    has_tag BOOLEAN DEFAULT 0,
    tag_type TEXT,  -- 'mention', 'keyword', 'reply'
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_timestamp (timestamp),
    INDEX idx_source (source_type, source_id),
    INDEX idx_has_tag (has_tag)
);

-- 白名單表
CREATE TABLE whitelist_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,
    source_id BIGINT NOT NULL,
    source_name TEXT,
    is_active BOOLEAN DEFAULT 1,
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_type, source_id)
);

-- 批次執行記錄
CREATE TABLE batch_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_time DATETIME NOT NULL,
    end_time DATETIME,
    time_window_start DATETIME NOT NULL,
    time_window_end DATETIME NOT NULL,
    messages_fetched INTEGER DEFAULT 0,
    sources_with_tags INTEGER DEFAULT 0,
    status TEXT DEFAULT 'running',  -- 'running', 'completed', 'failed'
    error_message TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 13. 階段一系統架構

```
┌─────────────────────────────────────────────────────────────┐
│                    階段一：基礎監控系統                        │
└─────────────────────────────────────────────────────────────┘

┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│ 白名單頻道    │      │ 白名單群組    │      │ 白名單私訊    │
└──────────────┘      └──────────────┘      └──────────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              ▼
                    ┌──────────────────┐
                    │  UserBot Client  │
                    │  (Telethon)      │
                    │  ✅ 唯讀模式      │
                    └──────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │  訊息過濾器       │
                    │  - 模式選擇      │
                    │    (mention/     │
                    │     reply/       │
                    │     keyword/all) │
                    │  - 時間窗過濾     │
                    │  - 來源選擇      │
                    │    (whitelist/   │
                    │     all)         │
                    └──────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │  SQLite 資料庫   │
                    │  - messages      │
                    │  - whitelist     │
                    │  - batch_runs    │
                    └──────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │ 訊息格式化器      │
                    │  - 按來源分組     │
                    │  - 時間排序       │
                    │  - 統計摘要       │
                    └──────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │  Bot Reporter    │
                    │  (自動發送)       │
                    └──────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │  📊 報告頻道      │
                    └──────────────────┘
```

---

## 14. 階段一開發時程

### Phase 1-1：環境準備與基礎架構（1 週）
- [ ] Telegram API 憑證申請
- [ ] Bot 帳號建立
- [ ] 開發環境設定
- [ ] SQLite 資料庫初始化
- [ ] 白名單配置檔設計

### Phase 1-2：監控端開發（2 週）
- [ ] Telethon UserBot 整合
- [ ] 訊息抓取邏輯
- [ ] Tag 檢測功能
- [ ] 時間窗過濾
- [ ] 白名單驗證機制
- [ ] 唯讀模式強制執行

### Phase 1-3：資料處理層（1 週）
- [ ] 訊息儲存模組
- [ ] 雜訊過濾邏輯
- [ ] 訊息去重機制

### Phase 1-4：輸出與通知（1 週）
- [ ] 訊息格式化器（按來源分組）
- [ ] Bot 發送模組
- [ ] 報告頻道整合
- [ ] 統計摘要生成

### Phase 1-5：排程與自動化（1 週）
- [ ] APScheduler 整合
- [ ] 白天/夜間排程邏輯
- [ ] 批次執行記錄
- [ ] 錯誤處理與重試

### Phase 1-6：測試與優化（1 週）
- [ ] 單元測試
- [ ] 整合測試
- [ ] 效能測試
- [ ] 日誌完整性檢查
- [ ] Docker 容器化

**階段一預估總時間：6-7 週**

---

## 15. 階段一風險與注意事項

### 15.1 技術風險
| 風險 | 影響 | 緩解措施 |
|------|------|----------|
| Telegram API 限流 | 無法及時抓取訊息 | 實作指數退避重試機制 |
| 訊息量過大 | 資料庫效能下降 | 定期清理舊資料，索引優化 |
| 網路不穩定 | 抓取失敗 | 實作健康檢查與告警機制 |

### 15.2 運維風險
| 風險 | 影響 | 緩解措施 |
|------|------|----------|
| 帳號被限制 | 監控中斷 | 遵守 API 限制，避免頻繁操作 |
| 資料遺失 | 歷史追蹤中斷 | 定期備份資料庫 |
| 憑證洩漏 | 安全風險 | 使用環境變數，定期輪換 |

### 15.3 合規風險
⚠️ **重要：唯讀監控需符合團隊政策**
- 確認監控行為已獲得團隊同意
- 敏感資訊需加密存儲
- 遵守公司資料保護政策

---

## 16. 部署架構建議

### 16.1 推薦部署環境
```
選項 1：Docker Compose（推薦）
- 容器化部署，易於管理
- 支援自動重啟
- 資料持久化

選項 2：systemd 服務
- 直接在 Linux 主機上運行
- 使用 systemd 管理生命週期

選項 3：Kubernetes（進階）
- 適合大規模部署
- 高可用性配置
```

### 16.2 Docker Compose 範例
```yaml
version: '3.8'

services:
  telegram-monitor:
    build: .
    container_name: telegram-monitor
    restart: unless-stopped
    environment:
      - TELEGRAM_API_ID=${TELEGRAM_API_ID}
      - TELEGRAM_API_HASH=${TELEGRAM_API_HASH}
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - REPORT_CHANNEL_ID=${REPORT_CHANNEL_ID}
      - MONITOR_MODE=${MONITOR_MODE:-mention,reply,keyword}
      - FETCH_SOURCE=${FETCH_SOURCE:-whitelist}
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
      - ./session:/app/session
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

### 16.3 監控建議
```yaml
監控指標：
  - 訊息抓取成功率
  - 批次執行延遲
  - 資料庫查詢效能
  - Bot 發送成功率
  - 系統資源使用率

告警配置：
  - 連續抓取失敗 > 3 次
  - 資料庫磁碟使用 > 80%
  - 批次執行超時 > 5 分鐘
```

---

## 17. 使用情境範例

### 情境 1：群組訊息監控
```
時間：10:00 執行（白天批次）
時間窗：09:00-10:00

來源：Backend 開發群組
訊息：
- 09:30 @張三："@我的帳號 請幫忙看一下 Redis 連接池的問題"
- 09:45 @李四："回覆 @張三：已經排查完成，是配置問題"

結果：✅ 納入報告
```

### 情境 2：頻道通知監控
```
時間：10:00 執行（白天批次）
時間窗：09:00-10:00

來源：系統通知頻道
訊息：
- 09:20 系統訊息："@channel SSL 證書即將到期"

結果：✅ 納入報告
```

### 情境 3：回覆偵測
```
時間：10:00 執行（白天批次，MONITOR_MODE=mention,reply,keyword）
時間窗：09:00-10:00

來源：Backend 開發群組
訊息：
- 08:50 我發了一則訊息：“此次 deploy 後請注意效能”
- 09:35 @王五：回覆我 08:50 的訊息：“好的，我會監控”

結果：✅ 納入報告（reply — 有人回覆我的訊息）
```

### 情境 4：無 tag 訊息
```
時間：10:00 執行（白天批次）
時間窗：09:00-10:00

來源：測試群組
訊息：
- 09:35 @王五：“今天天氣不錯”
- 09:50 @趙六：“是啊，適合出去走走”

結果：❌ 不納入報告（無 tag）
```

### 情境 5：mode=all 加 whitelist
```
時間：10:00 執行（MONITOR_MODE=all, FETCH_SOURCE=whitelist）
時間窗：09:00-10:00

來源：白名單內的所有來源
訊息：白名單來源在時間窗內的所有訊息

結果：✅ 全部納入報告（不過濾 tag）
```

---
## 18. 成功指標定義

### 18.1 功能性指標
- ✅ 訊息抓取準確率 > 99%
- ✅ Tag 檢測準確率 > 99%
- ✅ 報告準時發送率 > 99%

### 18.2 效能指標
- ✅ 單次批次處理時間 < 2 分鐘
- ✅ 資料庫查詢響應時間 < 100ms

### 18.3 業務價值指標
- ✅ 減少手動巡檢時間 > 80%
- ✅ 訊息遺漏率 < 1%

---

# 🚀 階段二：RAG 智能助理（可選升級）

## 19. 階段二目標

在階段一基礎上，增加智能問答協助功能：

### 核心能力
1. **自動偵測問題**：監聽白名單群組中的問題
2. **智能查找答案**：從歷史對話中找相似問答
3. **生成回覆草稿**：基於歷史資料生成建議回覆
4. **人工審核機制**：所有回覆需經你核准才發送
5. **持續學習**：每次核准的回覆自動成為新的知識

### 典型場景
```
群組中有人問："Redis 怎麼清除所有 key？"
         ↓
系統搜尋歷史 → 找到你之前的回答
         ↓
生成草稿發給你審核 → 你核准 → 自動回覆
         ↓
這組問答被記錄，下次可以更快回答
```

---

## 20. 階段二系統架構

```
┌─────────────────────────────────────────────────────────────────┐
│                階段二：RAG 智能助理（基於階段一）                    │
└─────────────────────────────────────────────────────────────────┘
        ┌──────────────────┐         ┌──────────────────┐
        │  白名單群組來源   │         │  歷史對話資料庫   │
        └──────────────────┘         └──────────────────┘
                │                           │
                ▼                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                        監聽與偵測層                                │
└─────────────────────────────────────────────────────────────────┘
        ┌──────────────────┐         ┌──────────────────┐
        │  UserBot Listener │         │  問題偵測器       │
        │  (即時監聽)       │ ───────>│  - 問題識別       │
        └──────────────────┘         │  - 智能過濾       │
                                      └──────────────────┘
                                              │
                                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        RAG 檢索層                                 │
└─────────────────────────────────────────────────────────────────┘
        ┌──────────────────┐         ┌──────────────────┐
        │  ChromaDB        │         │  相似度搜尋引擎   │
        │  - 向量儲存      │<────────│  - Embedding 比對 │
        │  - 語義搜尋      │         │  - Top-K 檢索    │
        └──────────────────┘         └──────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────────────────────┐
│                        生成與審核層                               │
└─────────────────────────────────────────────────────────────────┘
        ┌──────────────────┐         ┌──────────────────┐
        │  Claude RAG      │         │  信心度評分系統   │
        │  - 回覆生成      │<────────│  - 相似度 40%     │
        │  - 參考來源標註  │         │  - 新鮮度 20%     │
        └──────────────────┘         │  - 可信度 20%     │
                │                     │  - 核准率 20%     │
                │                     └──────────────────┘
                ▼
        ┌──────────────────┐
        │  草稿資料庫       │
        │  - reply_drafts  │
        └──────────────────┘
                │
                ▼
        ┌──────────────────┐         ┌──────────────────┐
        │  Bot Approver    │         │  📋 審核頻道      │
        │  (發送草稿)       │ ───────>│  (等待你核准)     │
        └──────────────────┘         └──────────────────┘
                                              │
                                    你按下「✅ 核准」
                                              │
                                              ▼
                                    ┌──────────────────┐
                                    │  Bot 回覆到原群組 │
                                    └──────────────────┘
                                              │
                                              ▼
                                    ┌──────────────────┐
                                    │  自動學習與儲存   │
                                    └──────────────────┘
```

---

## 21. 階段二資料庫擴充

### 21.1 新增資料表
```sql
-- 問答對資料表
CREATE TABLE qa_pairs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    source_type TEXT,  -- 'manual', 'approved_draft', 'historical'
    source_message_id INTEGER,
    confidence_score REAL,
    approval_count INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_message_id) REFERENCES messages(id)
);

-- 回覆草稿表
CREATE TABLE reply_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_message_id BIGINT NOT NULL,
    question_text TEXT NOT NULL,
    suggested_reply TEXT NOT NULL,
    source_chat_id BIGINT NOT NULL,
    source_chat_name TEXT,
    asker_id BIGINT,
    asker_name TEXT,
    confidence_score REAL,
    reference_qa_ids TEXT,  -- JSON array of qa_pair IDs
    status TEXT DEFAULT 'pending',  -- 'pending', 'approved', 'rejected', 'modified'
    approved_reply TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at DATETIME,
    reviewed_by TEXT
);

-- 向量索引表（metadata for ChromaDB）
CREATE TABLE vector_metadata (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    qa_pair_id INTEGER NOT NULL,
    vector_id TEXT NOT NULL,
    embedding_model TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (qa_pair_id) REFERENCES qa_pairs(id)
);
```

---

## 22. 階段二審核介面設計

### 22.1 審核頻道訊息格式

```
🤖 智能助理 - 待審核回覆 #123

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 來源資訊
群組：Backend 開發群
提問者：@新同事小明
時間：2025-02-08 14:35

━━━━━━━━━━━━━━━━━━━━━━━━━━━
❓ 原始問題
「Redis 怎麼清除所有 key？」

━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 相似歷史對話（信心度：92%）

參考 1（2025-02-01 - Backend群組）：
Q：「怎麼清空 Redis？」
A：「使用 FLUSHALL 指令可以清除所有資料庫的 key」

參考 2（2025-01-28 - 技術討論）：
Q：「Redis 清空命令是什麼？」
A：「FLUSHALL 清空所有，FLUSHDB 只清空當前資料庫」

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💬 建議回覆

清除 Redis 的方式有兩種：

1. FLUSHALL - 清空所有資料庫的 key
2. FLUSHDB - 只清空當前資料庫的 key

注意：這兩個指令都是危險操作，生產環境請謹慎使用。

（參考：2025-02-01 & 2025-01-28 討論記錄）

━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚙️ 操作選項

✅ /approve_123  - 核准並發送
✏️ /modify_123   - 修改後發送
❌ /reject_123   - 拒絕回覆
📚 /learn_123    - 僅學習，不回覆
```

### 22.2 互動指令處理

```python
@bot.command_handler('/approve_{draft_id}')
def approve_draft(draft_id):
    """核准並發送回覆"""
    draft = get_draft(draft_id)
    
    # 發送回覆到原始群組
    bot.send_message(
        chat_id=draft.source_chat_id,
        text=draft.suggested_reply,
        reply_to_message_id=draft.question_message_id
    )
    
    # 更新草稿狀態
    update_draft_status(draft_id, 'approved')
    
    # 儲存到 QA 資料庫（學習）
    store_qa_pair(
        question=draft.question_text,
        answer=draft.suggested_reply,
        source_type='approved_draft'
    )
    
    # 向量化並存入 ChromaDB
    vectorize_and_store(draft.question_text, draft.suggested_reply)
    
    # 確認訊息
    bot.send_message(
        approval_channel,
        f"✅ 已發送回覆到 {draft.source_chat_name}\n"
        f"📚 問答已加入知識庫"
    )
```

---

## 23. 階段二開發規劃

### Phase 2-1：向量系統建置（2 週）
- [ ] ChromaDB 整合
- [ ] Sentence Transformers 模型選擇
- [ ] 歷史訊息向量化
- [ ] 相似度搜尋 API

### Phase 2-2：問題偵測（2 週）
- [ ] 即時訊息監聽
- [ ] 問題識別邏輯
- [ ] 智能過濾規則
- [ ] 重複問題去重

### Phase 2-3：RAG 回覆生成（2 週）
- [ ] Claude RAG Prompt 設計
- [ ] 參考來源檢索
- [ ] 回覆草稿生成
- [ ] 信心度評分系統

### Phase 2-4：審核介面（1 週）
- [ ] 審核頻道訊息格式
- [ ] Bot 互動指令
- [ ] 草稿狀態管理

### Phase 2-5：學習機制（2 週）
- [ ] 核准後自動學習
- [ ] 向量資料庫更新
- [ ] 修改偏好學習
- [ ] 效能優化

**階段二預估總時間：9-10 週**

---

## 24. 總結與建議

### 🎯 推薦執行路徑

```
第1步：完成階段一開發（6-7週）
  ↓
第2步：穩定運作並累積資料（2-4週）
  - 收集至少 500+ 則對話
  - 觀察哪些問題重複出現
  ↓
第3步：評估是否需要智能助理
  - 每天重複問題 > 10 個？ → 建議升級
  - 每天問題 < 5 個？ → 暫不升級
  ↓
第4步：若決定升級，進入階段二（9-10週）
```

### ✅ 階段一立即價值
- 自動化訊息追蹤
- 減少手動巡檢工作
- 統一訊息彙整介面
- 建立知識庫基礎

### 🚀 階段二長期價值
- 智能問答協助
- 持續學習優化
- 新人 onboarding 加速
- 團隊知識沉澱

---

**文件版本：** v3.2（簡化版）  
**最後更新：** 2025-02-13  
**核心原則：** 簡單、直接、只做訊息整理  
**對應程式版本：** v1.0.5
