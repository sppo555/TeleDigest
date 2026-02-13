# 📡 TeleDigest — Telegram Read-Only Message Monitor

> Monitor specified Telegram sources in read-only mode, automatically aggregate messages, and send reports to reduce manual inspection costs.

**[繁體中文版 README](README-zh-TW.md)**

---

## 📋 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Quick Start](#-quick-start)
- [Telegram API Credentials Guide](#-telegram-api-credentials-guide)
- [Getting Channel IDs](#-getting-channel-ids)
- [List All Channels at Once](#-list-all-channels-at-once)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [Tools](#-tools)
- [Docker Deployment](#-docker-deployment)
- [Project Structure](#-project-structure)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔒 **Read-Only Mode** | Personal account only reads — never performs any write operations |
| 📋 **Whitelist** | Only processes whitelisted channels/groups/DMs, or monitor all chats |
| 🏷️ **Tag Detection** | Detects @mentions, custom keywords, and replies |
| ↩️ **Reply Detection** | Auto-captures when someone replies to your messages |
| 🎯 **Mode Selection** | Choose mention / reply / keyword / all — freely combinable |
| 🌐 **Source Selection** | whitelist (default) or all (every chat in your account) |
| ⏰ **Smart Scheduling** | Daytime: every hour / Nighttime: every 4 hours |
| 📊 **Formatted Reports** | Messages grouped by source with tag type labels (📌/🔔/↩️) |
| 🤖 **Auto Bot Send** | Reports auto-sent to a designated Telegram channel |
| 🗄️ **History Query** | Query by source, sender, or time range |
| 🐳 **Docker Deploy** | One-click containerized deployment |

---

## 🏗️ Architecture

```
Whitelisted Channels / Groups / DMs
        │
        ▼
  UserBot Client (Telethon, Read-Only)
        │
        ▼
  Message Filter (Tag detection + Time window + Noise removal)
        │
        ▼
  SQLite Database
        │
        ▼
  Message Formatter (Grouped by source)
        │
        ▼
  Bot Reporter (Auto send) → 📊 Report Channel
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- A personal Telegram account (for reading messages)
- A Telegram Bot account (for sending reports)

### Step 0: Install

```bash
git clone https://github.com/your-username/TeleDigest.git
cd TeleDigest
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 1: Create `.env`

```bash
cp .env.example .env
```

Edit `.env` and fill in the **required** fields:

| Variable | Where to get it | Description |
|----------|----------------|-------------|
| `TELEGRAM_API_ID` | [my.telegram.org](https://my.telegram.org) | Personal API ID |
| `TELEGRAM_API_HASH` | [my.telegram.org](https://my.telegram.org) | Personal API Hash |
| `TELEGRAM_PHONE` | Your phone number | With country code, e.g. `+86912345678` |
| `TELEGRAM_BOT_TOKEN` | [@BotFather](https://t.me/BotFather) | Create a Bot and get the token |
| `REPORT_CHANNEL_ID` | Get from Step 2 | Where to send reports |
| `MONITOR_USERNAME` | Your TG username | Without `@`, used for tag detection |

> See "🔑 Telegram API Credentials Guide" below for detailed instructions.

### Step 2: Get Channel/Group IDs

```bash
python -m tools.list_channels
```

On first run, you'll need to **log in to Telegram** (enter verification code). It will then list all your channels, groups, DMs and their IDs.

### Step 3: Set Whitelist + Report Target

After getting the IDs, go back and edit `.env`:

```bash
# Comma-separated IDs of channels/groups you want to monitor
WHITELIST_SOURCE_IDS=-1001234567890,-1001234567891,123456789

# Where to send reports (pick one ID from list_channels output)
REPORT_CHANNEL_ID=-1001234567890
```

**If your report target is a Group Topic (forum group)**, also set a Topic ID:

```bash
# Find available Topic IDs
python -m tools.list_topics --all

# Then set both
REPORT_CHANNEL_ID=-1001234567890
REPORT_THREAD_ID=646
```

### Step 4: Run

```bash
# Manual one-time run (for testing)
python main.py --once

# Scheduled mode (hourly during day, every 3h at night)
python main.py
```

### Summary: You only need to edit `.env`

| What you need to do | What to fill |
|---------------------|-------------|
| Log in to Telegram | `API_ID` + `API_HASH` + `PHONE` |
| Set up Bot reporting | `BOT_TOKEN` + `REPORT_CHANNEL_ID` |
| Choose sources to monitor | `WHITELIST_SOURCE_IDS` (comma-separated IDs) |
| Tag detection | `MONITOR_USERNAME` |
| Monitor mode | `MONITOR_MODE` (default: mention,reply,keyword) |
| Source scope | `FETCH_SOURCE` (default: whitelist) |

`config.yaml` doesn't need changes unless you want to customize tag keywords or noise filter settings.

---

## 🔑 Telegram API Credentials Guide

### Step 1: Get Personal API ID & API Hash

This allows the program to read messages as your account (read-only).

1. Go to [https://my.telegram.org](https://my.telegram.org)
2. Enter your phone number (with country code, e.g., `+886912345678`), click **Next**
3. Enter the verification code (sent to your Telegram app)
4. Click **"API development tools"**
5. Fill in:
   - **App title**: `TeleDigest`
   - **Short name**: `teledigest`
   - **Platform**: `Desktop`
6. Click **"Create application"**
7. You'll see your **API ID** (numbers) and **API Hash** (alphanumeric string)

```
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_PHONE=+886912345678
```

> ⚠️ API ID and API Hash are sensitive credentials. Never leak them or commit to Git!

### Step 2: Create a Telegram Bot

The bot sends monitoring reports to your designated channel.

1. Search for **@BotFather** in Telegram
2. Send `/newbot`
3. Follow prompts to set bot name and username (must end with `bot`)
4. BotFather returns a **Bot Token**:

```
TELEGRAM_BOT_TOKEN=1234567890:ABCDefGhIjKlMnOpQrStUvWxYz
```

5. Create a channel/group for receiving reports
6. Add your bot to that channel as an admin

---

## 📺 Getting Channel IDs

### Method 1: Use TeleDigest Tool (Recommended)

See the next section — [List All Channels at Once](#-list-all-channels-at-once).

### Method 2: Via @userinfobot

1. Forward a message from the target channel to **@userinfobot**
2. The bot replies with the channel ID

### Method 3: Via Telegram Web

1. Open [https://web.telegram.org](https://web.telegram.org)
2. Navigate to the target channel, check the URL: `https://web.telegram.org/k/#-1001234567890`
3. The number after `#` is the Channel ID

### Method 4: Via @raw_data_bot

1. Forward any message from the target channel to **@raw_data_bot**
2. The `chat.id` in the JSON response is the Channel ID

> 💡 Channel/supergroup IDs start with `-100`, regular groups with `-`, personal accounts are positive numbers.

---

## 📋 List All Channels at Once

TeleDigest includes a built-in tool to fetch **all dialogs** (channels, groups, DMs) from your Telegram account at once, showing each dialog's ID and name.

### Basic Usage

```bash
python -m tools.list_channels
```

**Sample Output:**

```
📋 Telegram Dialog List

── 📢 Channels ──
  ID                  Name                      Username
  -1001234567890      System Notifications       @system_notify
  -1001234567891      Tech Sharing               @tech_share

── 👥 Groups ──
  -1001234567892      Backend Dev Discussion     -
  -1001234567893      DevOps Team                @devops_team

── 💬 DMs ──
  123456789           Alice                      @alice

📊 Stats: 2 channels | 2 groups | 1 DMs | Total: 5
```

### Export Options

```bash
# Export to CSV
python -m tools.list_channels --export csv

# Export as whitelist YAML (paste into config.yaml)
python -m tools.list_channels --export yaml
```

> 💡 First run requires phone verification code. Subsequent runs use the saved session file.

---

## ⚙️ Configuration

### .env Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `TELEGRAM_API_ID` | Personal API ID | `12345678` |
| `TELEGRAM_API_HASH` | Personal API Hash | `abcdef1234...` |
| `TELEGRAM_PHONE` | Phone (with country code) | `+886912345678` |
| `TELEGRAM_BOT_TOKEN` | Bot Token | `123456:ABC...` |
| `REPORT_CHANNEL_ID` | Report target channel/group ID | `-1001234567890` |
| `REPORT_THREAD_ID` | Topic ID for forum groups (optional) | `646` |
| `WHITELIST_SOURCE_IDS` | Whitelist source IDs (comma-separated) | `-100123,-100456,789` |
| `MONITOR_USERNAME` | Your username (no @) | `your_username` |
| `MONITOR_MODE` | Monitor mode (combinable, comma-separated) | `mention,reply,keyword` |
| `FETCH_SOURCE` | Source scope: whitelist or all | `whitelist` |
| `TIMEZONE` | Timezone | `Asia/Taipei` |
| `LOG_LEVEL` | Log level | `INFO` |

### Report Target Examples

```bash
# Example 1: Send to a regular channel/group (no Topics)
REPORT_CHANNEL_ID=-1001234567890

# Example 2: Send to a specific Topic in a forum group
# Use: python -m tools.list_topics --all  to find Topic IDs
REPORT_CHANNEL_ID=-1001234567890
REPORT_THREAD_ID=646
```

### Whitelist Configuration

**Recommended: Set in `.env`** (not tracked by Git):

```bash
# Get IDs: python -m tools.list_channels
# Auto-resolves name, type, and forum status on startup
WHITELIST_SOURCE_IDS=-1001234567890,-1001234567891,123456789
```

**Alternative: Set in `config.yaml`** (tracked by Git, sanitize before committing):

```yaml
whitelist:
  # Channel
  - source_type: channel
    source_id: -1001234567890
    source_name: "My-Channel"

  # Regular group
  - source_type: group
    source_id: -1001234567891
    source_name: "My-Group"

  # Forum group (Group Topic)
  - source_type: group
    source_id: -1001234567892
    source_name: "My-Forum-Group"
    is_forum: true

  # DM
  - source_type: user
    source_id: 123456789
    source_name: "John"
```

> 💡 Priority: `.env WHITELIST_SOURCE_IDS` > `config.yaml whitelist`

### Monitor Mode Configuration

```bash
# Mode selection (combinable, comma-separated)
# mention  = someone @mentions you
# reply    = someone replies to your message
# keyword  = @all / @everyone keywords
# all      = all messages (no filter)
MONITOR_MODE=mention,reply,keyword

# Source scope
# whitelist = only fetch from whitelist sources (default)
# all       = fetch from all chats
FETCH_SOURCE=whitelist
```

| Combination | Effect |
|-------------|--------|
| `mention,reply,keyword` + `whitelist` | Default: @mentions, replies, keywords from whitelist |
| `mention,reply` + `whitelist` | Only @mentions and replies, ignore @all |
| `all` + `whitelist` | All messages from whitelist sources |
| `mention,reply` + `all` | @mentions or replies from all chats |
| `all` + `all` | All messages from all chats (highest volume) |

### config.yaml (Other Settings)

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

## 🎮 Usage

```bash
# Schedule mode (continuous, auto-trigger by schedule)
python main.py

# Manual mode (run once immediately)
python main.py --once
```

### Schedule

| Period | Frequency | Time Window |
|--------|-----------|-------------|
| 08:00 - 20:00 | Every 1 hour | Last 1 hour |
| 20:00 - Next 08:00 | Every 4 hours | Last 4 hours |

---

## 🛠️ Tools

```bash
# List all channels/groups/DMs with IDs
python -m tools.list_channels
python -m tools.list_channels --export csv
python -m tools.list_channels --export yaml

# List all Topics in forum groups
python -m tools.list_topics --all
python -m tools.list_topics -1001234567890

# Query historical messages
python -m tools.query_history --source -1001234567890
python -m tools.query_history --sender "Alice"
python -m tools.query_history --from 2025-02-01 --to 2025-02-08
python -m tools.query_history --tagged-only
```

---

## 🐳 Docker Deployment

```bash
# Build and start
docker compose up -d

# View logs
docker compose logs -f

# Run once manually
docker compose run --rm telegram-monitor python main.py --once

# Stop
docker compose down
```

---

## 📁 Project Structure

```
TeleDigest/
├── main.py                 # Entry point
├── src/
│   ├── config.py           # Configuration management
│   ├── database.py         # SQLite database
│   ├── logger.py           # Unified logging
│   ├── userbot.py          # Telegram UserBot client
│   ├── fetcher.py          # Message fetching + Tag detection
│   ├── filter.py           # Noise filtering + Dedup
│   ├── formatter.py        # Message formatting
│   ├── bot_reporter.py     # Bot report sender
│   ├── scheduler.py        # APScheduler
│   └── security.py         # Security module
├── tools/
│   ├── list_channels.py    # Channel listing tool
│   ├── list_topics.py      # Forum topic listing tool
│   └── query_history.py    # History query tool
├── tests/                  # Test suite
├── config.yaml             # Whitelist & filter settings
├── .env.example            # Environment template
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── CHANGELOG.md
```

---

## 📜 License

MIT License