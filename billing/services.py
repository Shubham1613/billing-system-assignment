from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Denomination, Product, Purchase, PurchaseChange, PurchaseItem


TWOPLACES = Decimal("0.01")


def money(value):
    return Decimal(value).quantize(TWOPLACES, rounding=ROUND_HALF_UP)


def calculate_change(amount, denominations):
    """
    Bounded exact-change algorithm.
    denominations: iterable of (value, available_count)
    Returns {value: count}; raises ValidationError if exact change is impossible.
    """
    amount = int(money(amount))
    if amount < 0:
        raise ValidationError("Change cannot be negative.")
    if amount == 0:
        return {}

    # DP by amount. Each state stores the minimum number of notes used.
    dp = {0: (0, {})}
    for value, available in sorted(denominations, reverse=True):
        value = int(value)
        available = int(available)
        if value <= 0 or available <= 0:
            continue

        current = dict(dp)
        for base_amount, (base_notes, base_used) in dp.items():
            max_count = min(available, (amount - base_amount) // value)
            for count in range(1, max_count + 1):
                new_amount = base_amount + value * count
                new_notes = base_notes + count
                old = current.get(new_amount)
                if old is None or new_notes < old[0]:
                    used = dict(base_used)
                    used[value] = count
                    current[new_amount] = (new_notes, used)
        dp = current

    result = dp.get(amount)
    if result is None:
        raise ValidationError(
            f"Exact change of {amount} cannot be made with the available denominations."
        )
    return result[1]


@transaction.atomic
def create_purchase(customer_email, rows, paid_amount, denomination_counts):
    """
    Creates the bill and atomically updates product and denomination inventory.
    rows is [(product_id, quantity), ...].
    denomination_counts is [(value, count), ...] representing current shop inventory.
    """
    paid_amount = money(paid_amount)
    if paid_amount < 0:
        raise ValidationError("Paid amount cannot be negative.")

    merged_rows = defaultdict(int)
    for product_id, quantity in rows:
        merged_rows[product_id.strip()] += int(quantity)

    if not merged_rows:
        raise ValidationError("At least one product is required.")

    product_ids = list(merged_rows.keys())
    products = {
        p.product_id: p
        for p in Product.objects.select_for_update().filter(product_id__in=product_ids)
    }

    missing = [pid for pid in product_ids if pid not in products]
    if missing:
        raise ValidationError(f"Unknown product ID(s): {', '.join(missing)}.")

    subtotal = Decimal("0")
    tax = Decimal("0")
    prepared_items = []

    for product_id, quantity in merged_rows.items():
        product = products[product_id]
        if quantity > product.available_stock:
            raise ValidationError(
                f"Insufficient stock for {product.product_id}. "
                f"Available: {product.available_stock}, requested: {quantity}."
            )

        line_subtotal = money(product.unit_price * quantity)
        line_tax = money(line_subtotal * product.tax_percentage / Decimal("100"))
        line_total = money(line_subtotal + line_tax)

        subtotal += line_subtotal
        tax += line_tax
        prepared_items.append((product, quantity, line_subtotal, line_tax, line_total))

    subtotal = money(subtotal)
    tax = money(tax)
    total = money(subtotal + tax)

    if paid_amount < total:
        raise ValidationError(f"Paid amount must be at least {total}.")

    change_amount = money(paid_amount - total)

    # Lock denomination rows and validate the form's submitted snapshot against DB.
    db_denoms = {
        d.value: d
        for d in Denomination.objects.select_for_update().all()
    }
    supplied = {int(value): int(count) for value, count in denomination_counts}
    if set(supplied) != set(db_denoms):
        raise ValidationError("Denomination list changed. Refresh the billing page and try again.")

    for value, count in supplied.items():
        if count < 0:
            raise ValidationError("Denomination count cannot be negative.")
        if count != db_denoms[value].available_count:
            raise ValidationError(
                f"Denomination inventory changed for {value}. Refresh the billing page and try again."
            )

    change = calculate_change(change_amount, supplied.items())

    for value, count in change.items():
        db_denoms[value].available_count -= count
        db_denoms[value].save(update_fields=["available_count"])

    for product, quantity, *_ in prepared_items:
        product.available_stock -= quantity
        product.save(update_fields=["available_stock"])

    purchase = Purchase.objects.create(
        customer_email=customer_email,
        subtotal=subtotal,
        tax=tax,
        total=total,
        paid_amount=paid_amount,
        change_amount=change_amount,
    )

    for product, quantity, line_subtotal, line_tax, line_total in prepared_items:
        PurchaseItem.objects.create(
            purchase=purchase,
            product=product,
            product_id_snapshot=product.product_id,
            product_name_snapshot=product.name,
            quantity=quantity,
            unit_price=product.unit_price,
            tax_percentage=product.tax_percentage,
            line_subtotal=line_subtotal,
            line_tax=line_tax,
            line_total=line_total,
        )

    for value, count in change.items():
        PurchaseChange.objects.create(
            purchase=purchase,
            denomination=value,
            count=count,
        )

    return purchase, change
