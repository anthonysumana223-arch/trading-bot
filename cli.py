#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage examples:
  python cli.py place --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 50000
  python cli.py place --symbol BTCUSDT --side BUY  --type STOP_MARKET --quantity 0.001 --stop-price 40000
  python cli.py place --symbol BTCUSDT --side BUY  --type STOP_LIMIT  --quantity 0.001 --price 41000 --stop-price 40000
  python cli.py open-orders --symbol BTCUSDT
  python cli.py account
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Optional

from bot.client import BinanceClient
from bot.logging_config import get_logger, setup_logging
from bot.orders import OrderRequest, place_order
from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[92m"
RED    = "\033[91m"
CYAN   = "\033[96m"
YELLOW = "\033[93m"


def _banner() -> None:
    print(f"""{CYAN}{BOLD}
╔══════════════════════════════════════════════════╗
║   Binance Futures Testnet  •  Trading Bot v1.0   ║
╚══════════════════════════════════════════════════╝{RESET}
""")


def _ok(msg: str) -> None:
    print(f"{GREEN}✔  {msg}{RESET}")


def _err(msg: str) -> None:
    print(f"{RED}✘  {msg}{RESET}", file=sys.stderr)


def _info(msg: str) -> None:
    print(f"{YELLOW}ℹ  {msg}{RESET}")


def _section(title: str) -> None:
    print(f"\n{BOLD}{CYAN}── {title} {'─' * max(0, 44 - len(title))}{RESET}")


def _print_order_summary(req: OrderRequest) -> None:
    _section("Order Request Summary")
    rows = [
        ("Symbol",     req.symbol),
        ("Side",       req.side),
        ("Type",       req.order_type),
        ("Quantity",   req.quantity),
    ]
    if req.price is not None:
        rows.append(("Price", req.price))
    if req.stop_price is not None:
        rows.append(("Stop Price", req.stop_price))
    for k, v in rows:
        print(f"  {BOLD}{k:<14}{RESET}{v}")


def _print_order_result(result) -> None:
    _section("Order Response")
    if result.success:
        print(f"  {BOLD}{'Order ID':<14}{RESET}{result.order_id}")
        print(f"  {BOLD}{'Status':<14}{RESET}{result.status}")
        print(f"  {BOLD}{'Executed Qty':<14}{RESET}{result.executed_qty}")
        print(f"  {BOLD}{'Avg Price':<14}{RESET}{result.avg_price or 'N/A'}")
        print()
        _ok("Order placed successfully!")
    else:
        print()
        _err(f"Order failed: {result.error}")


# --------------------------------------------------------------------------- #
# Sub-command handlers
# --------------------------------------------------------------------------- #

def cmd_place(args: argparse.Namespace, client: BinanceClient, logger) -> int:
    """Handle the `place` sub-command."""
    # --- validate ---
    try:
        symbol     = validate_symbol(args.symbol)
        side       = validate_side(args.side)
        order_type = validate_order_type(args.type)
        quantity   = validate_quantity(str(args.quantity))
        price      = validate_price(str(args.price) if args.price else None, order_type)
        stop_price = validate_stop_price(
            str(args.stop_price) if args.stop_price else None, order_type
        )
    except ValidationError as exc:
        _err(f"Validation error: {exc}")
        logger.warning("Input validation failed: %s", exc)
        return 1

    req = OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    _print_order_summary(req)
    _info("Sending order to Binance Futures Testnet …")

    result = place_order(client, req)
    _print_order_result(result)

    if args.raw and result.raw:
        _section("Raw API Response")
        print(json.dumps(result.raw, indent=2))

    return 0 if result.success else 1


def cmd_open_orders(args: argparse.Namespace, client: BinanceClient, logger) -> int:
    """Handle the `open-orders` sub-command."""
    symbol = validate_symbol(args.symbol) if args.symbol else None
    _info(f"Fetching open orders{' for ' + symbol if symbol else ''} …")
    try:
        orders = client.get_open_orders(symbol)
    except Exception as exc:  # noqa: BLE001
        _err(f"Failed to fetch open orders: {exc}")
        logger.error("get_open_orders error: %s", exc)
        return 1

    _section("Open Orders")
    if not orders:
        _info("No open orders found.")
        return 0

    for o in orders:
        print(
            f"  ID={o.get('orderId')}  {o.get('symbol')}  "
            f"{o.get('side')} {o.get('type')}  "
            f"qty={o.get('origQty')}  price={o.get('price')}  "
            f"status={o.get('status')}"
        )
    return 0


def cmd_account(args: argparse.Namespace, client: BinanceClient, logger) -> int:
    """Handle the `account` sub-command."""
    _info("Fetching account information …")
    try:
        account = client.get_account()
    except Exception as exc:  # noqa: BLE001
        _err(f"Failed to fetch account: {exc}")
        logger.error("get_account error: %s", exc)
        return 1

    _section("Account Summary")
    print(f"  {'Total Wallet Balance':<26}{account.get('totalWalletBalance', 'N/A')} USDT")
    print(f"  {'Available Balance':<26}{account.get('availableBalance', 'N/A')} USDT")
    print(f"  {'Total Unrealized PnL':<26}{account.get('totalUnrealizedProfit', 'N/A')} USDT")
    return 0


# --------------------------------------------------------------------------- #
# Argument parser
# --------------------------------------------------------------------------- #

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet — simplified trading bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # ---- place ----
    p_place = sub.add_parser("place", help="Place a new futures order")
    p_place.add_argument("--symbol",     required=True, help="Trading pair, e.g. BTCUSDT")
    p_place.add_argument("--side",       required=True, help="BUY or SELL")
    p_place.add_argument("--type",       required=True, help="MARKET | LIMIT | STOP_MARKET | STOP_LIMIT")
    p_place.add_argument("--quantity",   required=True, type=float, help="Order quantity")
    p_place.add_argument("--price",      type=float,    default=None, help="Limit price (required for LIMIT / STOP_LIMIT)")
    p_place.add_argument("--stop-price", type=float,    default=None, dest="stop_price",
                         help="Stop trigger price (required for STOP_MARKET / STOP_LIMIT)")
    p_place.add_argument("--raw",        action="store_true", help="Print raw API JSON response")

    # ---- open-orders ----
    p_oo = sub.add_parser("open-orders", help="List open orders")
    p_oo.add_argument("--symbol", default=None, help="Filter by symbol")

    # ---- account ----
    sub.add_parser("account", help="Show account balance summary")

    return parser


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main() -> None:
    _banner()
    parser = build_parser()
    args = parser.parse_args()

    logger = setup_logging(args.log_level)
    logger.info("Trading bot started  command=%s", args.command)

    api_key    = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        _err(
            "API credentials missing.\n"
            "  Export BINANCE_API_KEY and BINANCE_API_SECRET before running."
        )
        sys.exit(1)

    try:
        client = BinanceClient(api_key, api_secret)
    except ValueError as exc:
        _err(str(exc))
        sys.exit(1)

    dispatch = {
        "place":       cmd_place,
        "open-orders": cmd_open_orders,
        "account":     cmd_account,
    }

    handler = dispatch.get(args.command)
    if handler is None:
        parser.print_help()
        sys.exit(1)

    exit_code = handler(args, client, logger)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
