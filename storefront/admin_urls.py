from django.urls import path

from . import admin_views

app_name = "storefront_admin"

urlpatterns = [
    path("", admin_views.dashboard_view, name="dashboard"),
    path("vendors/", admin_views.vendors_view, name="vendors"),
    path("vendors/<int:pk>/action/", admin_views.vendor_action_view, name="vendor_action"),
    path("products/", admin_views.products_view, name="products"),
    path("products/<int:pk>/action/", admin_views.product_action_view, name="product_action"),
    path("shipments/", admin_views.shipments_view, name="shipments"),
    path("shipments/<int:pk>/update/", admin_views.shipment_update_view, name="shipment_update"),
    path("shipments/<int:pk>/settle/", admin_views.shipment_settle_view, name="shipment_settle"),
]
