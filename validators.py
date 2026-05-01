"""
Input validation for trading bot CLI parameters.

All public functions raise ValueError with a descriptive message on failure
so that the CLI layer can present clean error messages to the user.
"""

from decimal import Decimal, InvalidOperation
from typing import Optional


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """
    Normalise and basic-validate a trading symbol.

    Args:
        symbol: Raw symbol string, e.g. 'btcusdt'.

    Returns:
        Upper-cased symbol string.

    Raises:
        ValueError: If the symbol is empty or contains invalid characters.
    """
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol must not be empty.")
    if not symbol.isalpha():
        raise ValueError(
            f"Symbol '{symbol}' contains invalid characters. "
            "Use letters only, e.g. BTCUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    """
    Validate order side.

    Args:
        side: 'BUY' or 'SELL' (case-insensitive).

    Returns:
        Upper-cased side string.

    Raises:
        ValueError: If side is not BUY or SELL.
    """
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """
    Validate order type.

    Args:
        order_type: 'MARKET', 'LIMIT', or 'STOP_MARKET' (case-insensitive).

    Returns:
        Upper-cased order type string.

    Raises:
        ValueError: If order type is not recognised.
    """
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str) -> Decimal:
    """
    Parse and validate order quantity.

    Args:
        quantity: Numeric string representing the order quantity.

    Returns:
        Positive Decimal quantity.

    Raises:
        ValueError: If quantity cannot be parsed or is not positive.
    """
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero, got {qty}.")
    return qty


def validate_price(price: Optional[str], order_type: str) -> Optional[Decimal]:
    """
    Parse and validate the limit price.

    Args:
        price: Numeric string (may be None for MARKET orders).
        order_type: The order type; LIMIT and STOP_MARKET require a price.

    Returns:
        Positive Decimal price, or None for MARKET orders without a price.

    Raises:
        ValueError: If price is required but missing, or is not a positive number.
    """
    requires_price = order_type in {"LIMIT", "STOP_MARKET"}

    if price is None or str(price).strip() == "":
        if requires_price:
            raise ValueError(
                f"A price is required for {order_type} orders."
            )
        return None

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be greater than zero, got {p}.")
    return p


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
) -> dict:
    """
    Run all validations and return a clean parameter dictionary.

    Args:
        symbol:     Trading pair symbol.
        side:       BUY or SELL.
        order_type: MARKET, LIMIT, or STOP_MARKET.
        quantity:   Order quantity.
        price:      Limit/stop price (optional for MARKET).

    Returns:
        Dict with keys: symbol, side, order_type, quantity, price.

    Raises:
        ValueError: On the first validation failure encountered.
    """
    validated_symbol = validate_symbol(symbol)
    validated_side = validate_side(side)
    validated_type = validate_order_type(order_type)
    validated_qty = validate_quantity(quantity)
    validated_price = validate_price(price, validated_type)

    return {
        "symbol": validated_symbol,
        "side": validated_side,
        "order_type": validated_type,
        "quantity": validated_qty,
        "price": validated_price,
    }
