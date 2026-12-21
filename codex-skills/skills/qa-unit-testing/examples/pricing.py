def subtotal(quantity, price_cents, lookup):
    if quantity < 1 or price_cents < 0:
        raise ValueError("invalid order")
    available = lookup()
    if quantity > available:
        raise ValueError("insufficient stock")
    return quantity * price_cents
