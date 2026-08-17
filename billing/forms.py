from decimal import Decimal
from django import forms
from .models import Denomination, Product


class BillingForm(forms.Form):
    customer_email = forms.EmailField(label="Customer email")
    paid_amount = forms.DecimalField(
        label="Paid amount",
        min_value=Decimal("0"),
        max_digits=14,
        decimal_places=2,
    )

    def __init__(self, *args, **kwargs):
        self.denominations = kwargs.pop("denominations", [])
        super().__init__(*args, **kwargs)


class ProductRowForm(forms.Form):
    product_id = forms.CharField(max_length=50)
    quantity = forms.IntegerField(min_value=1)


class ProductRowFormSet(forms.BaseFormSet):
    pass


def make_product_formset(data=None):
    return forms.formset_factory(ProductRowForm, extra=1, can_delete=False)(data=data, prefix="products")


class DenominationForm(forms.Form):
    value = forms.IntegerField(min_value=1)
    available_count = forms.IntegerField(min_value=0)
