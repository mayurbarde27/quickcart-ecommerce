def cart_item_count(request):
    cart = request.session.get("cart", {})
    total_items = 0

    for qty in cart.values():
        try:
            qty_int = int(qty)
            if qty_int > 0:
                total_items += qty_int
        except (ValueError, TypeError):
            continue

    return {"cart_item_count": total_items}