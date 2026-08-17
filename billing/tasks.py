from celery import shared_task
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from .models import Purchase


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_invoice_email(self, purchase_id):
    purchase = Purchase.objects.prefetch_related("items", "change_denominations").get(pk=purchase_id)
    body = render_to_string("billing/email_invoice.txt", {"purchase": purchase})
    email = EmailMessage(
        subject=f"Invoice #{purchase.pk}",
        body=body,
        to=[purchase.customer_email],
    )
    email.send(fail_silently=False)
