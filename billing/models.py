from decimal import Decimal
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class Product(models.Model):
    product_id = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    available_stock = models.PositiveIntegerField(default=0)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    tax_percentage = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )

    class Meta:
        ordering = ["product_id"]

    def __str__(self):
        return f"{self.product_id} - {self.name}"


class Denomination(models.Model):
    value = models.PositiveIntegerField(unique=True, validators=[MinValueValidator(1)])
    available_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-value"]

    def __str__(self):
        return f"{self.value} ({self.available_count} available)"


class Purchase(models.Model):
    customer_email = models.EmailField(db_index=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    tax = models.DecimalField(max_digits=14, decimal_places=2)
    total = models.DecimalField(max_digits=14, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=14, decimal_places=2)
    change_amount = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Bill #{self.pk} - {self.customer_email}"


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    product_id_snapshot = models.CharField(max_length=50)
    product_name_snapshot = models.CharField(max_length=150)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    line_subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    line_tax = models.DecimalField(max_digits=14, decimal_places=2)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f"{self.product_id_snapshot} x {self.quantity}"


class PurchaseChange(models.Model):
    purchase = models.ForeignKey(Purchase, related_name="change_denominations", on_delete=models.CASCADE)
    denomination = models.PositiveIntegerField()
    count = models.PositiveIntegerField()

    class Meta:
        ordering = ["-denomination"]

    def __str__(self):
        return f"{self.denomination} x {self.count}"
