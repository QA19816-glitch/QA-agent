from unittest.mock import Mock

import pytest
from pricing import subtotal


def test_exact_stock():
    lookup = Mock(return_value=2)
    assert subtotal(2, 199, lookup) == 398
    lookup.assert_called_once_with()


@pytest.mark.parametrize("quantity,price", [(0, 199), (1, -1)])
def test_invalid(quantity, price):
    lookup = Mock()
    with pytest.raises(ValueError, match="invalid order"):
        subtotal(quantity, price, lookup)
    lookup.assert_not_called()


def test_insufficient():
    with pytest.raises(ValueError, match="insufficient"):
        subtotal(3, 199, lambda: 2)
