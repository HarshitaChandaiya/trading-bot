# Binance Futures Testnet Trading Bot

A clean, production-style Python CLI application for placing orders on the **Binance Futures Testnet (USDT-M)**.

---

## Features

| Feature | Details |
|---|---|
| Order types | MARKET, LIMIT, **STOP_MARKET** (bonus) |
| Sides | BUY and SELL |
| CLI | `argparse` with full validation and `--dry-run` support |
| Logging | Structured timestamped log files in `logs/` (DEBUG to file, configurable to console) |
| Error handling | API errors, network failures, and invalid input are all caught and reported cleanly |
| Architecture | Separated `client` / `orders` / `validators` / `cli` layers |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic + formatted output
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # File + console logging setup
├── cli.py                 # CLI entry point (argparse)
├── logs/                  # Auto-created; one log file per session
│   ├── trading_bot_market_order_sample.log
│   └── trading_bot_limit_order_sample.log
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Prerequisites

- Python 3.8 or higher
- A Binance Futures Testnet account

### 2. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub account works)
3. Navigate to **API Management** → generate a new API Key + Secret
4. Copy both values — the secret is shown only once

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Credentials (recommended)

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

Or pass them inline with `--api-key` / `--api-secret` flags (see examples below).

---

## How to Run

All commands are run from the `trading_bot/` directory.

### Market BUY

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

**Output:**
```
──────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Quantity    : 0.001
──────────────────────────────────────────────────

──────────────────────────────────────────────────
  ✅  ORDER PLACED SUCCESSFULLY
──────────────────────────────────────────────────
  Order ID        : 4751830293
  Client Order ID : x-testnet-abc123
  Symbol          : BTCUSDT
  Side            : BUY
  Type            : MARKET
  Status          : FILLED
  Orig Qty        : 0.001
  Executed Qty    : 0.001
  Avg Price       : 65432.10
──────────────────────────────────────────────────
```

---

### Limit SELL

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 68000
```

---

### Stop-Market SELL (bonus order type)

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 62000
```

---

### Dry-run (validate without sending)

```bash
python cli.py \
  --symbol ETHUSDT \
  --side BUY \
  --type LIMIT \
  --quantity 0.05 \
  --price 3200 \
  --dry-run
```

---

### Verbose (debug) console output

```bash
python cli.py --log-level DEBUG --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

### Pass credentials inline

```bash
python cli.py \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

---

## CLI Reference

```
usage: trading_bot [-h] [--api-key KEY] [--api-secret SECRET]
                   --symbol SYMBOL --side {BUY,SELL}
                   --type {MARKET,LIMIT,STOP_MARKET}
                   --quantity QTY
                   [--price PRICE] [--stop-price STOP_PRICE]
                   [--log-level {DEBUG,INFO,WARNING,ERROR}]
                   [--dry-run]

Arguments:
  --symbol        Trading pair, e.g. BTCUSDT (required)
  --side          BUY or SELL (required)
  --type          MARKET | LIMIT | STOP_MARKET (required)
  --quantity      Order quantity, e.g. 0.001 (required)
  --price         Limit price — required for LIMIT orders
  --stop-price    Stop trigger — required for STOP_MARKET orders
  --log-level     Console verbosity: DEBUG | INFO | WARNING | ERROR (default: INFO)
  --dry-run       Print request summary without sending to Binance
  --api-key       Override $BINANCE_API_KEY
  --api-secret    Override $BINANCE_API_SECRET
```

---

## Logging

Each run creates a new timestamped log file in `logs/`:

```
logs/trading_bot_20250714_091203.log
```

Log format:

```
2025-07-14T09:12:03Z | INFO     | trading_bot.orders | Placing BUY MARKET order | symbol=BTCUSDT quantity=0.001 price=N/A
2025-07-14T09:12:04Z | INFO     | trading_bot.client | Order placed successfully | orderId=4751830293 status=FILLED
```

- **File handler**: always captures DEBUG and above (full request params, raw responses)
- **Console handler**: respects `--log-level` (default INFO)

---

## Error Handling

| Error type | Handling |
|---|---|
| Invalid CLI input | Caught by `validators.py`, printed to stderr with a clear message, exit code 1 |
| Missing credentials | Detected before connecting, prints setup instructions |
| Binance API error | `BinanceAPIError` raised with code + message from JSON response |
| Network / timeout | `NetworkError` raised with descriptive message |
| Non-JSON response | Logged and wrapped in `BinanceAPIError` |

---

## Assumptions

- Testnet base URL: `https://testnet.binancefuture.com`
- All orders use **USDT-M perpetual futures** (not coin-margined)
- LIMIT orders default to `timeInForce=GTC`
- Quantity precision is the caller's responsibility (Binance enforces step-size per symbol via exchange info)
- Credentials are read from environment variables by default; inline flags are supported but not recommended for production use

---

## Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client for REST API calls |

No additional third-party packages required. The bot intentionally avoids the `python-binance` wrapper so the client layer is fully transparent and auditable.
