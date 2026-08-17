# Billing System

A production-oriented Django implementation of the supplied Python mini task.

## Features

- Product master with product ID, name, stock, unit price and tax percentage.
- Django admin for managing products and shop denominations.
- Billing page with:
  - customer email
  - dynamically added product rows
  - quantity validation against stock
  - configurable shop denominations
  - paid amount
- Bill generation with subtotal, tax, total, paid amount and balance.
- Exact change calculation using the available denomination counts.
- Atomic stock/denomination updates.
- Previous purchases lookup by customer email.
- Purchase detail page showing purchased items.
- Invoice email sent asynchronously with Celery.
- SQLite is used by default so the project can run immediately; PostgreSQL can be configured through environment variables.

## Assumptions

1. Product ID is a unique human-readable identifier.
2. Tax is calculated per line item as `line subtotal * tax_percentage / 100`.
3. Paid amount is assumed to be the total cash value received; the UI does not ask which denominations the customer used.
4. The denomination counts entered on the billing page represent the shop's current change inventory. After a successful bill, the denominations used as change are deducted.
5. Product stock is deducted when the bill is successfully generated.
6. Change must be exact. If the configured denomination inventory cannot make the required change, bill generation is rejected.
7. To keep the task self-contained, the default email backend prints email content to the console. Configure SMTP in production.
8. Redis is used as the Celery broker. For local functional testing without Redis, set `CELERY_TASK_ALWAYS_EAGER=True`.
9. No authentication requirement was specified, so Django admin is available for product/denomination management.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py createsuperuser
python manage.py runserver
```

Open:

- Billing: http://127.0.0.1:8000/
- Previous purchases: http://127.0.0.1:8000/purchases/
- Admin: http://127.0.0.1:8000/admin/

## Async email

Start Redis and a Celery worker:

```bash
celery -A billing_system worker -l info
```

Then generate a bill. The invoice email is queued in the background.

For a simple local run where Redis is not available:

```bash
CELERY_TASK_ALWAYS_EAGER=True python manage.py runserver
```

This executes the task synchronously and is intended only for local testing.

## SMTP configuration

Set:

```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=billing@example.com
```

## PostgreSQL

Set:

```bash
DB_ENGINE=postgresql
DB_NAME=billing
DB_USER=postgres
DB_PASSWORD=secret
DB_HOST=localhost
DB_PORT=5432
```

and install a PostgreSQL driver appropriate for the deployment environment.

## Test

```bash
python manage.py test
```
