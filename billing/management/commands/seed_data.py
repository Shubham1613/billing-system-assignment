from django.core.management.base import BaseCommand
from billing.models import Denomination, Product


class Command(BaseCommand):
    help = "Seed sample products and denominations."

    def handle(self, *args, **options):
        products = [
            ("P1001", "Notebook", 50, "80.00", "5.00"),
            ("P1002", "Pen", 100, "20.00", "5.00"),
            ("P1003", "Water Bottle", 30, "250.00", "12.00"),
            ("P1004", "Backpack", 20, "1200.00", "18.00"),
        ]
        for pid, name, stock, price, tax in products:
            Product.objects.update_or_create(
                product_id=pid,
                defaults={
                    "name": name,
                    "available_stock": stock,
                    "unit_price": price,
                    "tax_percentage": tax,
                },
            )

        denominations = [
            (2000, 10), (500, 20), (200, 20), (100, 30),
            (50, 30), (20, 30), (10, 50), (5, 50), (2, 50), (1, 50),
        ]
        for value, count in denominations:
            Denomination.objects.update_or_create(
                value=value,
                defaults={"available_count": count},
            )

        self.stdout.write(self.style.SUCCESS("Sample data seeded."))
