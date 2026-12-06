"""Tests for app.orders."""

import pytest

from app.orders import order_total, parse_orders

SAMPLE = ["1,pen,10,1.50", "2,book,2,12.00"]


@pytest.mark.core
def test_parse_orders():
    """Verify that two orders are parsed from the sample lines."""
    orders = parse_orders(SAMPLE)
    assert len(orders) == 2
    assert orders[0] == {"id": 1, "item": "pen", "qty": 10, "price": 1.50}


@pytest.mark.core
def test_order_total():
    """Verify that the first order total equals 15.0."""
    orders = parse_orders(SAMPLE)
    assert order_total(orders[0]) == 15.0


def test_bad_line_raises():
    """Verify that a malformed order line raises ValueError."""
    with pytest.raises(ValueError):
        parse_orders(["not,enough"])
# small note
