"""Order placement logic — sits between the CLI and the raw API client."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import get_logger

logger = get_logger("orders")


@dataclass
class OrderRequest:
    symbol: str
    side: str          # BUY | SELL
    order_type: str    # MARKET | LIMIT | STOP_MARKET | STOP_LIMIT
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: str = "GTC"


@dataclass
class OrderResult:
    success: bool
    order_id: Optional[int] = None
    status: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


def _build_params(req: OrderRequest) -> Dict[str, Any]:
    """Translate an OrderRequest into Binance API parameter dict."""
    params: Dict[str, Any] = {
        "symbol": req.symbol,
        "side": req.side,
        "type": req.order_type,
        "quantity": req.quantity,
    }

    if req.order_type == "LIMIT":
        params["price"] = req.price
        params["timeInForce"] = req.time_in_force

    elif req.order_type == "STOP_MARKET":
        params["stopPrice"] = req.stop_price

    elif req.order_type == "STOP_LIMIT":
        params["price"] = req.price
        params["stopPrice"] = req.stop_price
        params["timeInForce"] = req.time_in_force

    return params


def place_order(client: BinanceClient, req: OrderRequest) -> OrderResult:
    """Place an order and return a structured OrderResult."""
    params = _build_params(req)

    try:
        response = client.place_order(**params)
    except BinanceAPIError as exc:
        logger.error("Order failed — Binance error %s: %s", exc.code, exc.message)
        return OrderResult(success=False, error=str(exc))
    except (ConnectionError, TimeoutError) as exc:
        logger.error("Order failed — network error: %s", exc)
        return OrderResult(success=False, error=str(exc))
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error placing order")
        return OrderResult(success=False, error=f"Unexpected error: {exc}")

    logger.info(
        "Order placed  orderId=%s  status=%s  execQty=%s  avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )

    return OrderResult(
        success=True,
        order_id=response.get("orderId"),
        status=response.get("status"),
        executed_qty=response.get("executedQty"),
        avg_price=response.get("avgPrice"),
        raw=response,
    )
