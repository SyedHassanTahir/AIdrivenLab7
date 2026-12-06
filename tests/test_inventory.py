"""Tests for app.inventory."""

import pytest

from app.inventory import add_stock, low_stock, remove_stock


@pytest.mark.core
def test_add_new_stock():
    """Adding a new item creates it with the given quantity."""
    stock = {}
    add_stock(stock, "pen", 10)
    assert stock["pen"] == 10


@pytest.mark.core
def test_add_existing_stock():
    """Adding to an existing item increases its quantity."""
    stock = {"pen": 10}
    add_stock(stock, "pen", 5)
    assert stock["pen"] == 15


@pytest.mark.core
def test_remove_stock():
    """Removing part of an item's stock reduces its quantity."""
    stock = {"book": 8}
    remove_stock(stock, "book", 3)
    assert stock["book"] == 5


def test_remove_all_stock():
    """Removing the exact available quantity leaves zero stock."""
    stock = {"book": 4}
    remove_stock(stock, "book", 4)
    assert stock["book"] == 0


def test_remove_insufficient_stock_raises():
    """Requesting more stock than available raises ValueError."""
    stock = {"notebook": 2}
    with pytest.raises(ValueError):
        remove_stock(stock, "notebook", 5)


def test_low_stock_detection():
    """Items at or below the threshold are returned as low stock."""
    stock = {"pen": 2, "book": 10, "eraser": 5, "ruler": 12}
    assert low_stock(stock, 5) == ["pen", "eraser"]
