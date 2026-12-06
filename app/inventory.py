"""Inventory stock management helpers."""


def add_stock(stock, item, qty):
    """Add qty units of item to the stock dictionary and return it."""
    if qty < 0:
        raise ValueError("Quantity to add cannot be negative.")
    stock[item] = stock.get(item, 0) + qty
    return stock


def remove_stock(stock, item, qty):
    """Remove qty units of item from stock, raising ValueError if insufficient."""
    if qty < 0:
        raise ValueError("Quantity to remove cannot be negative.")
    available = stock.get(item, 0)
    if qty > available:
        raise ValueError(
            f"Insufficient stock for {item!r}: requested {qty}, available {available}"
        )
    stock[item] = available - qty
    return stock


def low_stock(stock, threshold):
    """Return a list of item names with stock quantity at or below threshold."""
    return [item for item, qty in stock.items() if qty <= threshold]
