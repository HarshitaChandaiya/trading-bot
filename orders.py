"""
Order placement logic.

This module sits between the CLI layer and the raw Binance client,
providing high-level helpers that print formatted summaries and
return structured result objects.
"""

import logging
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceClient, BinanceAPIError, NetworkError

logger = logging.getLogger("trading_bot.orders")


@dataclass
class OrderResult:
    """Structured representation of a placed order."""

    success: bool
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    price: Optional[str] = None
    orig_qty: Optional[str] = None
    error_code: Optional[int] = None
    error_message: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "OrderResult":
        return cls(
            success=True,
            order_id=data.get("orderId"),
            client_order_id=data.get("clientOrderId"),
            symbol=data.get("symbol"),
            side=data.get("side"),
            order_type=data.get("type"),
            status=data.get("status"),
            executed_qty=data.get("executedQty"),
            avg_price=data.get("avgPrice"),
            price=data.get("price"),
            orig_qty=data.get("origQty"),
            raw=data,
        )

    @classmethod
    def from_error(cls, code: int, message: str) -> "OrderResult":
        return cls(success=False, error_code=code, error_message=message)


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
) -> OrderResult:
    """
    Place an order via the Binance client and return an OrderResult.

    Args:
        client:     Initialised BinanceClient.
        symbol:     Trading pair, e.g. 'BTCUSDT'.
        side:       'BUY' or 'SELL'.
        order_type: 'MARKET', 'LIMIT', or 'STOP_MARKET'.
        quantity:   Order quantity.
        price:      Limit price (LIMIT orders).
        stop_price: Stop trigger (STOP_MARKET orders).

    Returns:
        OrderResult dataclass instance.
    """
    try:
        response = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
        return OrderResult.from_api_response(response)
    except BinanceAPIError as exc:
        logger.error("Order failed — API error %s: %s", exc.code, exc.message)
        return OrderResult.from_error(exc.code, exc.message)
    except NetworkError as exc:
        logger.error("Order failed — network error: %s", exc)
        return OrderResult.from_error(-1, str(exc))


def print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal],
    stop_price: Optional[Decimal] = None,
) -> None:
    """Print a formatted summary of the order request before sending."""
    sep = "─" * 50
    print(f"\n{sep}")
    print("  ORDER REQUEST SUMMARY")
    print(sep)
    print(f"  Symbol      : {symbol}")
    print(f"  Side        : {side}")
    print(f"  Type        : {order_type}")
    print(f"  Quantity    : {quantity}")
    if price is not None:
        print(f"  Limit Price : {price}")
    if stop_price is not None:
        print(f"  Stop Price  : {stop_price}")
    print(f"{sep}\n")


def print_order_result(result: OrderResult) -> None:
    """Print a formatted summary of the order response."""
    sep = "─" * 50
    print(f"\n{sep}")
    if result.success:
        print("  ✅  ORDER PLACED SUCCESSFULLY")
        print(sep)
        print(f"  Order ID        : {result.order_id}")
        print(f"  Client Order ID : {result.client_order_id}")
        print(f"  Symbol          : {result.symbol}")
        print(f"  Side            : {result.side}")
        print(f"  Type            : {result.order_type}")
        print(f"  Status          : {result.status}")
        print(f"  Orig Qty        : {result.orig_qty}")
        print(f"  Executed Qty    : {result.executed_qty}")
        avg = result.avg_price or "N/A"
        print(f"  Avg Price       : {avg}")
        if result.price and result.price != "0":
            print(f"  Limit Price     : {result.price}")
    else:
        print("  ❌  ORDER FAILED")
        print(sep)
        print(f"  Error Code    : {result.error_code}")
        print(f"  Error Message : {result.error_message}")
    print(f"{sep}\n")
