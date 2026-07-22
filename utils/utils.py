def adjust_price(val):
    return f'${val:.2f}'.replace('.', ',')


def cart_total_qty(cart):
    return sum([item['quantity'] for item in cart.values()])


def cart_totals(cart):
    return sum(
        [
            item.get('discounted_line_total')
            if item.get('discounted_line_total')
            else item.get('line_total')
            for item
            in cart.values()
        ]
    )