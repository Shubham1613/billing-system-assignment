from decimal import Decimal
from django.core.exceptions import ValidationError
from django.test import TestCase
from .models import Denomination, Product, Purchase
from .services import calculate_change, create_purchase


class BillingServiceTests(TestCase):
    def setUp(self):
        Product.objects.create(
            product_id="P1",
            name="Test Product",
            available_stock=10,
            unit_price=Decimal("100.00"),
            tax_percentage=Decimal("10.00"),
        )
        for value, count in [(100, 5), (50, 5), (20, 5), (10, 10), (5, 10), (1, 10)]:
            Denomination.objects.create(value=value, available_count=count)

    def test_exact_change(self):
        change = calculate_change(Decimal("86"), [(100, 5), (50, 5), (20, 5), (10, 10), (5, 10), (1, 10)])
        self.assertEqual(change, {50: 1, 20: 1, 10: 1, 5: 1, 1: 1})

    def test_impossible_change(self):
        with self.assertRaises(ValidationError):
            calculate_change(Decimal("3"), [(10, 1), (5, 1)])

    def test_create_purchase_updates_stock_and_denominations(self):
        purchase, change = create_purchase(
            "customer@example.com",
            [("P1", 2)],
            Decimal("250.00"),
            [(100, 5), (50, 5), (20, 5), (10, 10), (5, 10), (1, 10)],
        )
        self.assertEqual(purchase.total, Decimal("220.00"))
        self.assertEqual(purchase.change_amount, Decimal("30.00"))
        self.assertEqual(change, {20: 1, 10: 1})
        self.assertEqual(Product.objects.get(product_id="P1").available_stock, 8)
        self.assertEqual(Denomination.objects.get(value=20).available_count, 4)
        self.assertEqual(Purchase.objects.count(), 1)
