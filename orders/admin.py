from django.contrib import admin

from .models import Cart, CartItem, Order, OrderItem, OrderTimelineEvent, VendorOrder


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product_name", "unit_label", "unit_price", "quantity", "line_total")


class OrderTimelineInline(admin.TabularInline):
    model = OrderTimelineEvent
    extra = 0


class VendorOrderInline(admin.TabularInline):
    model = VendorOrder
    extra = 0
    readonly_fields = (
        "sub_order_number",
        "vendor",
        "subtotal",
        "commission_amount",
        "net_vendor_payout",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "customer",
        "ship_city",
        "ship_state",
        "ship_pincode",
        "grand_total",
        "payment_method",
        "payment_status",
        "created_at",
    )
    list_filter = ("payment_method", "payment_status", "ship_state", "created_at")
    search_fields = ("order_number", "customer__email", "ship_name", "ship_phone", "ship_pincode")
    inlines = [VendorOrderInline]


@admin.register(VendorOrder)
class VendorOrderAdmin(admin.ModelAdmin):
    list_display = (
        "sub_order_number",
        "vendor",
        "status",
        "courier_partner",
        "awb_number",
        "subtotal",
        "commission_amount",
        "net_vendor_payout",
        "cod_remittance_status",
        "vendor_payout_status",
    )
    list_filter = (
        "status",
        "courier_partner",
        "cod_remittance_status",
        "vendor_payout_status",
    )
    search_fields = ("sub_order_number", "awb_number", "vendor__business_name")
    inlines = [OrderItemInline, OrderTimelineInline]


admin.site.register(Cart)
admin.site.register(CartItem)
