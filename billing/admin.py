from django.contrib import admin
from .models import Denomination, Product, Purchase, PurchaseChange, PurchaseItem


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("product_id", "name", "available_stock", "unit_price", "tax_percentage")
    search_fields = ("product_id", "name")
    list_filter = ("tax_percentage",)


@admin.register(Denomination)
class DenominationAdmin(admin.ModelAdmin):
    list_display = ("value", "available_count")
    ordering = ("-value",)


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0
    readonly_fields = [f.name for f in PurchaseItem._meta.fields if f.name != "id"]


class PurchaseChangeInline(admin.TabularInline):
    model = PurchaseChange
    extra = 0
    readonly_fields = ("denomination", "count")


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ("id", "customer_email", "total", "paid_amount", "change_amount", "created_at")
    search_fields = ("customer_email",)
    list_filter = ("created_at",)
    inlines = [PurchaseItemInline, PurchaseChangeInline]
    readonly_fields = ("created_at", "subtotal", "tax", "total", "paid_amount", "change_amount", "customer_email")
