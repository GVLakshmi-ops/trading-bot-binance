"""
Order placement logic for Binance USDT-M Futures Testnet.

Supported order types:
  - MARKET
  - LIMIT
  - STOP_MARKET  (bonus: stop-loss / take-profit)
"""

from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient
from bot.logging_config import get_logger

logger = get_logger("orders")

ORDER_ENDPOINT = "/fapi/v1/order"


def _build_base_params(symbol: str, side: str, order_type: str, quantity: Decimal) -> Dict[str, Any]:
    return {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": str(quantity),
    }


def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
) -> Dict[str, Any]:
    """
    Place a MARKET order.

    Args:
        client:   Authenticated BinanceFuturesClient.
        symbol:   Trading pair, e.g. 'BTCUSDT'.
        side:     'BUY' or 'SELL'.
        quantity: Order quantity.

    Returns:
        Raw Binance order response dict.
    """
    params = _build_base_params(symbol, side, "MARKET", quantity)

    logger.info(
        "Placing MARKET order → symbol=%s side=%s qty=%s",
        symbol, side, quantity,
    )
    logger.debug("Order params: %s", params)

    response = client.post(ORDER_ENDPOINT, params=params)

    logger.info(
        "MARKET order placed — orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )
    return response


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """
    Place a LIMIT order.

    Args:
        client:        Authenticated BinanceFuturesClient.
        symbol:        Trading pair, e.g. 'BTCUSDT'.
        side:          'BUY' or 'SELL'.
        quantity:      Order quantity.
        price:         Limit price.
        time_in_force: GTC | IOC | FOK (default GTC).

    Returns:
        Raw Binance order response dict.
    """
    params = _build_base_params(symbol, side, "LIMIT", quantity)
    params["price"] = str(price)
    params["timeInForce"] = time_in_force

    logger.info(
        "Placing LIMIT order → symbol=%s side=%s qty=%s price=%s tif=%s",
        symbol, side, quantity, price, time_in_force,
    )
    logger.debug("Order params: %s", params)

    response = client.post(ORDER_ENDPOINT, params=params)

    logger.info(
        "LIMIT order placed — orderId=%s status=%s executedQty=%s price=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("price"),
    )
    return response


def place_stop_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    stop_price: Decimal,
) -> Dict[str, Any]:
    """
    Place a STOP_MARKET order (bonus order type).

    Triggers a market order when the mark price crosses `stop_price`.

    Args:
        client:     Authenticated BinanceFuturesClient.
        symbol:     Trading pair.
        side:       'BUY' or 'SELL'.
        quantity:   Order quantity.
        stop_price: Trigger price.

    Returns:
        Raw Binance order response dict.
    """
    params = _build_base_params(symbol, side, "STOP_MARKET", quantity)
    params["stopPrice"] = str(stop_price)

    logger.info(
        "Placing STOP_MARKET order → symbol=%s side=%s qty=%s stopPrice=%s",
        symbol, side, quantity, stop_price,
    )
    logger.debug("Order params: %s", params)

    response = client.post(ORDER_ENDPOINT, params=params)

    logger.info(
        "STOP_MARKET order placed — orderId=%s status=%s stopPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("stopPrice"),
    )
    return response


def format_order_summary(order_type: str, symbol: str, side: str, quantity: Decimal, price: Optional[Decimal] = None, stop_price: Optional[Decimal] = None) -> str:
    """Return a human-readable summary of the order request."""
    lines = [
        "┌─────────────────────────────────────┐",
        "│         ORDER REQUEST SUMMARY        │",
        "├─────────────────────────────────────┤",
        f"│  Symbol     : {symbol:<23}│",
        f"│  Side       : {side:<23}│",
        f"│  Type       : {order_type:<23}│",
        f"│  Quantity   : {str(quantity):<23}│",
    ]
    if price is not None:
        lines.append(f"│  Price      : {str(price):<23}│")
    if stop_price is not None:
        lines.append(f"│  Stop Price : {str(stop_price):<23}│")
    lines.append("└─────────────────────────────────────┘")
    return "\n".join(lines)


def format_order_response(response: Dict[str, Any]) -> str:
    """Return a human-readable summary of the Binance order response."""
    order_id   = response.get("orderId", "N/A")
    status     = response.get("status", "N/A")
    exec_qty   = response.get("executedQty", "N/A")
    avg_price  = response.get("avgPrice") or response.get("price", "N/A")
    client_oid = response.get("clientOrderId", "N/A")
    symbol     = response.get("symbol", "N/A")
    side       = response.get("side", "N/A")
    order_type = response.get("type", "N/A")

    lines = [
        "┌─────────────────────────────────────┐",
        "│         ORDER RESPONSE DETAILS       │",
        "├─────────────────────────────────────┤",
        f"│  orderId        : {str(order_id):<19}│",
        f"│  clientOrderId  : {str(client_oid)[:19]:<19}│",
        f"│  symbol         : {symbol:<19}│",
        f"│  side           : {side:<19}│",
        f"│  type           : {order_type:<19}│",
        f"│  status         : {status:<19}│",
        f"│  executedQty    : {str(exec_qty):<19}│",
        f"│  avgPrice       : {str(avg_price):<19}│",
        "└─────────────────────────────────────┘",
    ]
    return "\n".join(lines)
