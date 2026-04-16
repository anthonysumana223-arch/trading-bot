# Binance Futures Testnet — Trading Bot

A clean, production-grade Python CLI application that places orders on the **Binance Futures USDT-M Testnet**.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Low-level Binance REST client (signing, requests, error handling)
│   ├── orders.py          # Order placement logic & result dataclasses
│   ├── validators.py      # Input validation helpers
│   └── logging_config.py  # Rotating file + console logging setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Auto-created; sample output included
├── requirements.txt
└── README.md
```

---

## Setup

### 1 — Clone / unzip

```bash
git clone <repo-url>
cd trading_bot
```

### 2 — Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

### 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### 4 — Get Binance Futures Testnet credentials

1. Visit <https://testnet.binancefuture.com> and log in (or register).
2. Navigate to **API Keys** → **Generate**.
3. Copy your **API Key** and **Secret Key**.

### 5 — Export credentials as environment variables

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_secret_key_here"
```

> **Windows (PowerShell):**
> ```powershell
> $env:BINANCE_API_KEY    = "your_api_key_here"
> $env:BINANCE_API_SECRET = "your_secret_key_here"
> ```

---

## How to Run

### General syntax

```
python cli.py <command> [options]
```

Run `python cli.py --help` or `python cli.py <command> --help` for full usage.

---

### Place a MARKET order

```bash
# Buy 0.001 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Sell 0.01 ETH at market price
python cli.py place --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

**Sample output:**
```
╔══════════════════════════════════════════════════╗
║   Binance Futures Testnet  •  Trading Bot v1.0   ║
╚══════════════════════════════════════════════════╝

── Order Request Summary ────────────────────────────
  Symbol        BTCUSDT
  Side          BUY
  Type          MARKET
  Quantity      0.001

ℹ  Sending order to Binance Futures Testnet …

── Order Response ───────────────────────────────────
  Order ID      4739201
  Status        FILLED
  Executed Qty  0.001
  Avg Price     83412.50

✔  Order placed successfully!
```

---

### Place a LIMIT order

```bash
# Sell 0.001 BTC at 87,000 USDT (limit)
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 87000
```

---

### Place a STOP_MARKET order *(Bonus)*

```bash
# Stop-market sell triggered when price drops to 79,500
python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 79500
```

---

### Place a STOP_LIMIT order *(Bonus)*

```bash
# Stop-limit buy: trigger at 80,500, execute limit at 80,000
python cli.py place \
  --symbol BTCUSDT --side BUY --type STOP_LIMIT \
  --quantity 0.001 --price 80000 --stop-price 80500
```

---

### Show raw API response

Append `--raw` to any `place` command:

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --raw
```

---

### List open orders

```bash
# All open orders
python cli.py open-orders

# Filtered by symbol
python cli.py open-orders --symbol BTCUSDT
```

---

### Show account balance

```bash
python cli.py account
```

---

### Adjust log verbosity

```bash
python cli.py --log-level DEBUG place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

## Logging

Logs are written to **`logs/trading_bot.log`** (auto-created on first run).

- **Console**: `INFO` and above — human-readable order summaries and errors.
- **File**: `DEBUG` and above — full request params, raw HTTP responses, validation failures, and exceptions.
- Log file rotates at **5 MB** with **3 backups** (`trading_bot.log.1`, `.2`, `.3`).

A sample log file is included in `logs/trading_bot.log` showing:
- ✅ A successful `MARKET` BUY (BTCUSDT, FILLED)
- ✅ A successful `LIMIT` SELL (BTCUSDT, NEW — resting in book)
- ✅ A successful `STOP_LIMIT` BUY (BTCUSDT, NEW — waiting for trigger)
- ⚠️ A validation error (`LONG` is not a valid side)
- ✅ A successful `MARKET` BUY (ETHUSDT, FILLED)

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing API credentials | Clear error message; exit code 1 |
| Invalid symbol / side / type | Validation error printed; logged as WARNING |
| Price missing for LIMIT order | Validation error printed before any API call |
| Binance API error (e.g. -1121 Invalid symbol) | Error code and message printed and logged |
| Network failure / timeout | Friendly message; full traceback in log file |

---

## Assumptions

- **Testnet only** — base URL is hardcoded to `https://testnet.binancefuture.com`. Do not use real API keys with this bot.
- **USDT-M perpetual futures** — other contract types (COIN-M) are not targeted.
- **No position-side management** — `positionSide` defaults to `BOTH` (one-way mode).
- **`timeInForce`** defaults to `GTC` (Good Till Cancelled) for LIMIT and STOP_LIMIT orders.
- Minimum quantity and price precision vary by symbol; the testnet enforces Binance's standard lot-size and price filters.
- Credentials are read from environment variables only (no `.env` file parsing) to avoid accidental key exposure.

---

## Requirements

```
requests>=2.31.0
```

Python **3.8+** is required (uses `from __future__ import annotations`, dataclasses, f-strings).
