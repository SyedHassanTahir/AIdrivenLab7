"""Order parsing and total calculation helpers."""


def _parse_line(line):
    """Parse a single CSV order line into an order dictionary."""
    parts = line.strip().split(",")
    if len(parts) != 4:
        raise ValueError(f"Invalid order line: {line!r}")
    return {
        "id": int(parts[0]),
        "item": parts[1],
        "qty": int(parts[2]),
        "price": float(parts[3]),
    }


def parse_orders(lines):
    """Turn lines like "1,pen,10,1.50" into a list of dicts
    with keys id, item, qty, price (correct types)."""
    return [_parse_line(line) for line in lines]


def order_total(order):
    """Return qty * price rounded to 2 decimals."""
    return round(order["qty"] * order["price"], 2)
