#!/usr/bin/env python3
"""
cli.py — Command-line entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
    # Market BUY
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    # Limit SELL
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3500

    # Stop-Market (bonus order type)
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 60000

Environment variables (or pass directly):
    BINANCE_API_KEY     Testnet API key
    BINANCE_API_SECRET  Testnet API secret
"""

import argparse
import os
import sys

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.logging_config import setup_logging
from bot.orders import (
    format_order_response,
    format_order_summary,
    place_limit_order,
    place_market_order,
    place_stop_market_order,
)
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)


# ──────────────────────────────────────────────────────────────────────────────
# Argument parsing
# ──────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET     --quantity 0.01
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT       --quantity 0.1 --price 3500
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 60000
        """,
    )

    # Credentials (fall back to env vars)
    parser.add_argument(
        "--api-key",
        default=os.environ.get("BINANCE_API_KEY", ""),
        help="Binance Testnet API key (or set BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        default=os.environ.get("BINANCE_API_SECRET", ""),
        help="Binance Testnet API secret (or set BINANCE_API_SECRET env var)",
    )

    # Order parameters
    parser.add_argument("--symbol",     required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side",       required=True, help="BUY or SELL")
    parser.add_argument("--type",       required=True, dest="order_type", help="MARKET, LIMIT, or STOP_MARKET")
    parser.add_argument("--quantity",   required=True, help="Order quantity")
    parser.add_argument("--price",      default=None,  help="Limit price (required for LIMIT orders)")
    parser.add_argument("--stop-price", default=None,  dest="stop_price",
                        help="Stop trigger price (required for STOP_MARKET orders)")

    # Optional
    parser.add_argument("--time-in-force", default="GTC", dest="time_in_force",
                        help="Time-in-force for LIMIT orders: GTC|IOC|FOK (default: GTC)")
    parser.add_argument("--log-dir",   default="logs", help="Directory for log files (default: logs)")
    parser.add_argument("--dry-run",   action="store_true",
                        help="Validate inputs and show summary without placing the order")

    return parser


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # Set up logging early so everything is captured
    logger = setup_logging(log_dir=args.log_dir)

    # ------------------------------------------------------------------
    # 1. Validate all inputs
    # ------------------------------------------------------------------
    try:
        symbol     = validate_symbol(args.symbol)
        side       = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity   = validate_quantity(args.quantity)
        price      = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\n❌  Validation error: {exc}\n", file=sys.stderr)
        return 1

    # ------------------------------------------------------------------
    # 2. Print order request summary
    # ------------------------------------------------------------------
    summary = format_order_summary(order_type, symbol, side, quantity, price, stop_price)
    print(f"\n{summary}")
    logger.info("Order request — %s %s %s qty=%s price=%s stopPrice=%s",
                order_type, side, symbol, quantity, price, stop_price)

    # ------------------------------------------------------------------
    # 3. Dry-run exit
    # ------------------------------------------------------------------
    if args.dry_run:
        print("\n⚠️  Dry-run mode enabled — order NOT submitted.\n")
        logger.info("Dry-run mode — skipping API call.")
        return 0

    # ------------------------------------------------------------------
    # 4. Validate credentials
    # ------------------------------------------------------------------
    if not args.api_key or not args.api_secret:
        msg = (
            "API credentials missing. "
            "Set BINANCE_API_KEY / BINANCE_API_SECRET env vars or pass --api-key / --api-secret."
        )
        logger.error(msg)
        print(f"\n❌  {msg}\n", file=sys.stderr)
        return 1

    # ------------------------------------------------------------------
    # 5. Initialise client and ping
    # ------------------------------------------------------------------
    try:
        client = BinanceFuturesClient(api_key=args.api_key, api_secret=args.api_secret)
    except ValueError as exc:
        logger.error("Client initialisation failed: %s", exc)
        print(f"\n❌  {exc}\n", file=sys.stderr)
        return 1

    if not client.ping():
        print("\n⚠️  Warning: testnet ping failed — proceeding anyway.\n")

    # ------------------------------------------------------------------
    # 6. Place order
    # ------------------------------------------------------------------
    try:
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)

        elif order_type == "LIMIT":
            response = place_limit_order(
                client, symbol, side, quantity, price,
                time_in_force=args.time_in_force.upper(),
            )

        elif order_type == "STOP_MARKET":
            response = place_stop_market_order(client, symbol, side, quantity, stop_price)

        else:
            # Should never reach here due to validate_order_type
            logger.error("Unhandled order type: %s", order_type)
            print(f"\n❌  Unhandled order type: {order_type}\n", file=sys.stderr)
            return 1

    except BinanceAPIError as exc:
        logger.error("API error — code=%s message=%s http_status=%s", exc.code, exc.message, exc.http_status)
        print(f"\n❌  API Error [{exc.code}]: {exc.message}\n", file=sys.stderr)
        return 1

    except BinanceNetworkError as exc:
        logger.error("Network error: %s", exc)
        print(f"\n❌  Network Error: {exc}\n", file=sys.stderr)
        return 1

    except Exception as exc:
        logger.exception("Unexpected error while placing order: %s", exc)
        print(f"\n❌  Unexpected error: {exc}\n", file=sys.stderr)
        return 1

    # ------------------------------------------------------------------
    # 7. Print response and success message
    # ------------------------------------------------------------------
    response_str = format_order_response(response)
    print(f"\n{response_str}")
    print(f"\n✅  Order placed successfully!\n")
    logger.info("Order completed successfully — orderId=%s", response.get("orderId"))

    return 0


if __name__ == "__main__":
    sys.exit(main())
