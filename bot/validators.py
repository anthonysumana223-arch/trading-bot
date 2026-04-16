"""Input validation for trading bot CLI parameters."""

from __future__ import annotations

import re
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT"}


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def validate_symbol(symbol: str) -> str:
    """Ensure symbol is a non-empty uppercase alphanumeric string."""
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValidationError("Symbol cannot be empty.")
    if not re.fullmatch(r"[A-Z0-9]{3,20}", symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Must be 3-20 uppercase letters/digits (e.g. BTCUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    """Ensure side is BUY or SELL."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}.")
    return side


def validate_order_type(order_type: str) -> str:
    """Ensure order type is one of the supported types."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(VALID_ORDER_TYPES)}."
        )
    return order_type


def validate_quantity(quantity: str) -> float:
    """Ensure quantity is a positive number."""
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be > 0, got {qty}.")
    return qty


def validate_price(price: Optional[str], order_type: str) -> Optional[float]:
    """Validate price field; required for LIMIT and STOP_LIMIT orders."""
    requires_price = {"LIMIT", "STOP_LIMIT"}
    if order_type in requires_price:
        if price is None:
            raise ValidationError(f"Price is required for {order_type} orders.")
        try:
            p = float(price)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid price '{price}'. Must be a positive number.")
        if p <= 0:
            raise ValidationError(f"Price must be > 0, got {p}.")
        return p
    return None  # price not needed for MARKET / STOP_MARKET


def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[float]:
    """Validate stop_price; required for STOP_MARKET and STOP_LIMIT orders."""
    requires_stop = {"STOP_MARKET", "STOP_LIMIT"}
    if order_type in requires_stop:
        if stop_price is None:
            raise ValidationError(f"Stop price is required for {order_type} orders.")
        try:
            sp = float(stop_price)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid stop price '{stop_price}'. Must be a positive number.")
        if sp <= 0:
            raise ValidationError(f"Stop price must be > 0, got {sp}.")
        return sp
    return None
