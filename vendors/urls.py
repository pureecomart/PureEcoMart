from django.urls import path

from . import views

app_name = "vendors"

urlpatterns = [
    path("sell/", views.sell_landing_view, name="sell_landing"),
    path("onboarding/", views.onboarding_view, name="onboarding"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("products/", views.product_list_view, name="products"),
    path("products/new/", views.product_create_view, name="product_create"),
    path("products/<int:pk>/edit/", views.product_edit_view, name="product_edit"),
    path("orders/", views.order_list_view, name="orders"),
    path("orders/<int:pk>/ready/", views.order_mark_ready_view, name="order_ready"),
    path("orders/<int:pk>/confirm/", views.order_confirm_view, name="order_confirm"),
    path("store/<slug:slug>/", views.public_store_view, name="public_store"),
]
