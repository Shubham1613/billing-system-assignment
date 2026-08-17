from django.urls import path
from . import views

app_name = "billing"

urlpatterns = [
    path("", views.billing_page, name="billing"),
    path("purchases/", views.purchase_list, name="purchase_list"),
    path("purchases/<int:pk>/", views.purchase_detail, name="purchase_detail"),
]
