from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from .forms import make_product_formset
from .models import Denomination, Product, Purchase
from .services import create_purchase
from .tasks import send_invoice_email


def billing_page(request):
    denominations = list(Denomination.objects.all())
    formset = make_product_formset(request.POST or None)

    if request.method == "POST":
        customer_email = request.POST.get("customer_email", "").strip()
        paid_amount = request.POST.get("paid_amount", "").strip()

        from django import forms
        email_form = forms.EmailField()
        paid_form = forms.DecimalField(min_value=0, max_digits=14, decimal_places=2)

        try:
            customer_email = email_form.clean(customer_email)
            paid_amount = paid_form.clean(paid_amount)
        except forms.ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
            return render(request, "billing/billing.html", {
                "formset": formset,
                "denominations": denominations,
            })

        if not formset.is_valid():
            messages.error(request, "Please correct the product rows.")
            return render(request, "billing/billing.html", {
                "formset": formset,
                "denominations": denominations,
            })

        rows = [
            (form.cleaned_data["product_id"], form.cleaned_data["quantity"])
            for form in formset
            if form.cleaned_data
        ]

        denomination_counts = [
            (d.value, int(request.POST.get(f"denomination_{d.value}", "0")))
            for d in denominations
        ]

        try:
            with transaction.atomic():
                purchase, _ = create_purchase(
                    customer_email=customer_email,
                    rows=rows,
                    paid_amount=paid_amount,
                    denomination_counts=denomination_counts,
                )
                transaction.on_commit(lambda: send_invoice_email.delay(purchase.pk))
        except (ValidationError, ValueError) as exc:
            message = "; ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
            messages.error(request, message)
            return render(request, "billing/billing.html", {
                "formset": formset,
                "denominations": denominations,
            })

        return redirect("billing:purchase_detail", pk=purchase.pk)

    return render(request, "billing/billing.html", {
        "formset": formset,
        "denominations": denominations,
    })


def purchase_list(request):
    email = request.GET.get("email", "").strip()
    purchases = Purchase.objects.all()
    if email:
        purchases = purchases.filter(customer_email__iexact=email)
    return render(request, "billing/purchase_list.html", {
        "purchases": purchases,
        "email": email,
    })


def purchase_detail(request, pk):
    purchase = get_object_or_404(
        Purchase.objects.prefetch_related("items", "change_denominations"),
        pk=pk,
    )
    return render(request, "billing/purchase_detail.html", {"purchase": purchase})
