from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("cart/", views.cart_view, name="cart"),
    path("cart/add/<int:product_id>/", views.cart_add_view, name="cart_add"),
    path("cart/update/<int:item_id>/", views.cart_update_view, name="cart_update"),
    path("cart/remove/<int:item_id>/", views.cart_remove_view, name="cart_remove"),
    path("cart/coupon/", views.apply_coupon_view, name="apply_coupon"),
    path("cart/coupon/remove/", views.remove_coupon_view, name="remove_coupon"),
    path("checkout/", views.checkout_view, name="checkout"),
    path("success/<str:order_number>/", views.order_success_view, name="order_success"),
    path("my-orders/", views.my_orders_view, name="my_orders"),
    path("track/<str:order_number>/", views.order_detail_view, name="order_detail"),
    path("sub-order/<int:pk>/cancel/", views.cancel_sub_order_view, name="cancel_sub_order"),
]
