# Binance Futures Testnet Trading Bot

A lightweight Python CLI application for placing orders on **Binance USDT-M Futures Testnet**. Built with a clean, layered architecture — separate client, order logic, validation, and CLI layers — plus structured logging and comprehensive error handling.

---

## Features

| Feature | Details |
|---|---|
| Order types | MARKET, LIMIT, **STOP_MARKET** (bonus) |
| Sides | BUY / SELL |
| CLI | `argparse` with full validation and helpful error messages |
| Logging | Dual output — rotating daily file (DEBUG) + console (INFO) |
| Error handling | API errors, network failures, invalid inputs — all caught and reported clearly |
| Architecture | `client.py` → `orders.py` → `cli.py` separation of concerns |
| Dry-run mode | `--dry-run` flag to validate inputs without hitting the API |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, retries, error parsing)
│   ├── orders.py          # Order placement logic + output formatters
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Dual file+console logging setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot_YYYYMMDD.log   # Auto-created on first run
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Prerequisites

- Python 3.8 or higher
- A Binance Futures Testnet account

### 2. Get Testnet API Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub OAuth or email)
3. Go to **API Key** tab → generate a key pair
4. Copy your **API Key** and **Secret Key**

### 3. Install Dependencies

```bash
# Clone or unzip the project
cd trading_bot

# (Optional but recommended) create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
.venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt
```

### 4. Set Credentials

**Option A — Environment variables (recommended):**

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

**Option B — Pass directly on the command line:**

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET ...
```

---

## Usage

### General syntax

```
python cli.py --symbol SYMBOL --side BUY|SELL --type ORDER_TYPE --quantity QTY [options]
```

### Examples

#### Market BUY

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.01
```

#### Limit SELL

```bash
python cli.py \
  --symbol ETHUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.1 \
  --price 3500
```

#### Stop-Market SELL (bonus order type)

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_MARKET \
  --quantity 0.01 \
  --stop-price 60000
```

#### Dry-run (validate without placing)

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type LIMIT \
  --quantity 0.01 \
  --price 65000 \
  --dry-run
```

### All CLI options

| Flag | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair (e.g. `BTCUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` | ✅ | Order quantity |
| `--price` | LIMIT only | Limit price |
| `--stop-price` | STOP_MARKET only | Trigger price |
| `--time-in-force` | ❌ | `GTC`\|`IOC`\|`FOK` (default: `GTC`) |
| `--api-key` | ❌* | Testnet API key |
| `--api-secret` | ❌* | Testnet API secret |
| `--log-dir` | ❌ | Log directory (default: `logs/`) |
| `--dry-run` | ❌ | Validate & preview without placing |

*Not required if env vars are set.

---

## Sample Output

```
┌─────────────────────────────────────┐
│         ORDER REQUEST SUMMARY        │
├─────────────────────────────────────┤
│  Symbol     : BTCUSDT               │
│  Side       : BUY                   │
│  Type       : MARKET                │
│  Quantity   : 0.01                  │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│         ORDER RESPONSE DETAILS       │
├─────────────────────────────────────┤
│  orderId        : 3851920481        │
│  clientOrderId  : web_FHn7rBvKXxi   │
│  symbol         : BTCUSDT           │
│  side           : BUY               │
│  type           : MARKET            │
│  status         : FILLED            │
│  executedQty    : 0.01              │
│  avgPrice       : 69412.50          │
└─────────────────────────────────────┘

✅  Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`. Each run appends to today's file.

- **File handler**: DEBUG level — full request params, raw response bodies, timestamps
- **Console handler**: INFO level — concise status messages only

Log entries look like:

```
2025-06-08 10:14:02 | INFO     | trading_bot.client | BinanceFuturesClient initialised
2025-06-08 10:14:03 | INFO     | trading_bot.orders | MARKET order placed — orderId=3851920481 status=FILLED executedQty=0.01 avgPrice=69412.50
```

---

## Architecture Notes

| Layer | File | Responsibility |
|---|---|---|
| HTTP Client | `bot/client.py` | HMAC signing, session management, retries, error parsing |
| Order Logic | `bot/orders.py` | Constructs API params, calls client, formats output |
| Validation | `bot/validators.py` | Pure functions, raise `ValueError` on bad input |
| Logging | `bot/logging_config.py` | One-time setup, dual handler, child loggers |
| CLI | `cli.py` | Argument parsing, orchestration, exit codes |

---

## Assumptions

1. **Testnet only** — the base URL is hardcoded to `https://testnet.binancefuture.com`. For production use, change `TESTNET_BASE_URL` in `client.py`.
2. **USDT-M Futures** — only `fapi` (USDT-margined) endpoints are used.
3. **No position management** — the bot places orders only; it does not track open positions or balances.
4. **Quantity precision** — the bot passes quantities as provided. If Binance rejects with a precision error (`-1111`), round your quantity to match the symbol's `stepSize` from exchange info.
5. **Standard library + `requests` only** — no `python-binance` SDK, keeping dependencies minimal.

---

## Error Handling

| Error type | Behaviour |
|---|---|
| Invalid CLI input | Validation message printed + exit code 1 |
| Missing credentials | Clear message + exit code 1 |
| Binance API error (`-XXXX`) | Error code and message printed + logged + exit code 1 |
| Network timeout / connection | Human-readable message + logged + exit code 1 |
| Unexpected exception | Full traceback in log file, summary on console + exit code 1 |
