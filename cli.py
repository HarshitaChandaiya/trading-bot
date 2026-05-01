#!/usr/bin/env python3
"""
Trading Bot CLI — Binance Futures Testnet (USDT-M)

Usage examples:
  # Market buy
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit sell
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000

  # Stop-Market sell (bonus order type)
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 90000

  # Pass credentials inline (not recommended for production)
  python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET --symbol ETHUSDT ...

Environment variables (preferred over inline flags):
  BINANCE_API_KEY
  BINANCE_API_SECRET
"""

import argparse
import os
import sys

from bot.client import BinanceClient
from bot.logging_config import setup_logging
from bot.orders import place_order, print_order_result, print_order_summary
from bot.validators import validate_all


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
Examples:
  Market buy   : python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
  Limit sell   : python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 95000
  Stop-Market  : python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 90000

Credentials (use environment variables in production):
  export BINANCE_API_KEY=<your_key>
  export BINANCE_API_SECRET=<your_secret>
        """,
    )

    # ── Credentials ───────────────────────────────────────────────────
    creds = parser.add_argument_group("Credentials (or set env vars)")
    creds.add_argument(
        "--api-key",
        default=os.environ.get("BINANCE_API_KEY", ""),
        help="Binance Futures Testnet API key (default: $BINANCE_API_KEY)",
    )
    creds.add_argument(
        "--api-secret",
        default=os.environ.get("BINANCE_API_SECRET", ""),
        help="Binance Futures Testnet API secret (default: $BINANCE_API_SECRET)",
    )

    # ── Order parameters ──────────────────────────────────────────────
    order = parser.add_argument_group("Order parameters")
    order.add_argument(
        "--symbol",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    order.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    order.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper,
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    order.add_argument(
        "--quantity",
        required=True,
        metavar="QTY",
        help="Order quantity (e.g. 0.001 for BTC)",
    )
    order.add_argument(
        "--price",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders)",
    )
    order.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP_MARKET orders)",
    )

    # ── Optional flags ────────────────────────────────────────────────
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (file always captures DEBUG)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inputs and print the request summary without sending",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # ── Logging ───────────────────────────────────────────────────────
    logger = setup_logging(args.log_level)
    logger.debug("CLI arguments: %s", vars(args))

    # ── Credential check ──────────────────────────────────────────────
    if not args.api_key or not args.api_secret:
        parser.error(
            "API credentials missing.\n"
            "Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables,\n"
            "or pass --api-key and --api-secret flags."
        )

    # ── Input validation ──────────────────────────────────────────────
    try:
        # For STOP_MARKET, treat stop_price as the "price" for validation purposes
        price_for_validation = (
            args.stop_price if args.order_type == "STOP_MARKET" else args.price
        )
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=price_for_validation,
        )
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n❌  Validation error: {exc}\n", file=sys.stderr)
        return 1

    # ── Print request summary ─────────────────────────────────────────
    stop_price = params["price"] if args.order_type == "STOP_MARKET" else None
    limit_price = params["price"] if args.order_type != "STOP_MARKET" else None

    print_order_summary(
        symbol=params["symbol"],
        side=params["side"],
        order_type=params["order_type"],
        quantity=params["quantity"],
        price=limit_price,
        stop_price=stop_price,
    )

    if args.dry_run:
        print("ℹ️   Dry-run mode — request NOT sent to Binance.\n")
        return 0

    # ── Build client and place order ──────────────────────────────────
    try:
        client = BinanceClient(api_key=args.api_key, api_secret=args.api_secret)
    except ValueError as exc:
        logger.error("Client init error: %s", exc)
        print(f"\n❌  {exc}\n", file=sys.stderr)
        return 1

    result = place_order(
        client=client,
        symbol=params["symbol"],
        side=params["side"],
        order_type=params["order_type"],
        quantity=params["quantity"],
        price=limit_price,
        stop_price=stop_price,
    )

    print_order_result(result)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
