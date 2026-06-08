"""
Input validation for CLI arguments before they reach the API layer.
All validators raise ValueError with human-readable messages on failure.
"""

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}
VALID_SIDES = {"BUY", "SELL"}

# Binance Futures minimum notional / qty guards (conservative defaults)
MIN_QUANTITY = Decimal("0.001")
MAX_QUANTITY = Decimal("1_000_000")
MIN_PRICE = Decimal("0.01")
MAX_PRICE = Decimal("10_000_000")


def validate_symbol(symbol: str) -> str:
    """Normalise and validate a trading symbol (e.g. BTCUSDT)."""
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValueError(f"Symbol '{symbol}' contains invalid characters. Use alphanumeric only (e.g. BTCUSDT).")
    if len(symbol) < 3 or len(symbol) > 20:
        raise ValueError(f"Symbol '{symbol}' has an unexpected length. Expected 3–20 characters.")
    return symbol


def validate_side(side: str) -> str:
    """Validate order side (BUY / SELL)."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}.")
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type (MARKET / LIMIT / STOP_MARKET)."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str) -> Decimal:
    """Parse and validate order quantity as a positive Decimal."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0, got {qty}.")
    if qty < MIN_QUANTITY:
        raise ValueError(f"Quantity {qty} is below the minimum allowed ({MIN_QUANTITY}).")
    if qty > MAX_QUANTITY:
        raise ValueError(f"Quantity {qty} exceeds the maximum allowed ({MAX_QUANTITY}).")
    return qty


def validate_price(price: Optional[str], order_type: str) -> Optional[Decimal]:
    """
    Validate price for LIMIT / STOP_MARKET orders.
    Returns None for MARKET orders (price not required).
    """
    order_type = order_type.strip().upper()

    if order_type == "MARKET":
        if price is not None:
            # Warn but don't fail — just ignore the price
            return None
        return None

    # LIMIT and STOP_MARKET require a price
    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")

    if p <= 0:
        raise ValueError(f"Price must be greater than 0, got {p}.")
    if p < MIN_PRICE:
        raise ValueError(f"Price {p} is below the minimum allowed ({MIN_PRICE}).")
    if p > MAX_PRICE:
        raise ValueError(f"Price {p} exceeds the maximum allowed ({MAX_PRICE}).")

    return p


def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[Decimal]:
    """Validate stopPrice for STOP_MARKET orders."""
    if order_type != "STOP_MARKET":
        return None
    if stop_price is None:
        raise ValueError("--stop-price is required for STOP_MARKET orders.")
    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"Stop price must be greater than 0, got {sp}.")
    return sp
