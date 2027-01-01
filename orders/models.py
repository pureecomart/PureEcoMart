from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from catalog.models import Product
from shipping.services import COURIER_PARTNERS
from vendors.models import VendorProfile


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="cart",
    )
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    coupon_code = models.CharField(max_length=32, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart #{self.pk} ({self.user or self.session_key})"

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self) -> Decimal:
        return sum((item.line_total for item in self.items.select_related("product")), Decimal("0.00"))

    @property
    def mrp_total(self) -> Decimal:
        return sum((item.mrp_total for item in self.items.select_related("product")), Decimal("0.00"))

    @property
    def product_savings(self) -> Decimal:
        return max(self.mrp_total - self.subtotal, Decimal("0.00"))


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("cart", "product")

    def __str__(self):
        return f"{self.quantity}× {self.product.name}"

    @property
    def line_total(self) -> Decimal:
        return self.product.selling_price * self.quantity

    @property
    def mrp_total(self) -> Decimal:
        return self.product.mrp * self.quantity


class Order(models.Model):
    class PaymentMethod(models.TextChoices):
        COD = "cod", "Cash on Delivery (COD)"
        UPI = "upi", "UPI (Coming Soon)"
        CARD = "card", "Debit / Credit Card (Coming Soon)"
        NETBANKING = "netbanking", "Net Banking (Coming Soon)"
        RAZORPAY = "razorpay", "Razorpay Online (Phase 2)"

    class PaymentStatus(models.TextChoices):
        PENDING_COD = "pending_cod", "COD — Pay on Delivery"
        COLLECTED_COD = "collected_cod", "COD Collected by Courier"
        PAID_ONLINE = "paid_online", "Paid Online"
        FAILED = "failed", "Payment Failed"
        REFUNDED = "refunded", "Refunded"

    order_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders"
    )

    # Delivery address snapshot (immutable record for historical accuracy)
    ship_name = models.CharField(max_length=120)
    ship_phone = models.CharField(max_length=16)
    ship_line1 = models.CharField(max_length=255)
    ship_line2 = models.CharField(max_length=255, blank=True)
    ship_city = models.CharField(max_length=100)
    ship_state = models.CharField(max_length=80)
    ship_pincode = models.CharField(max_length=6)

    # Totals (INR)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    coupon_code = models.CharField(max_length=32, blank=True)
    shipping_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    cod_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=10, decimal_places=2)

    # Payment (Phase 1 COD, Phase 2 Online-ready)
    payment_method = models.CharField(
        max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.COD
    )
    payment_status = models.CharField(
        max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PENDING_COD
    )
    payment_gateway_ref = models.CharField(max_length=100, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    customer_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order_number} — ₹{self.grand_total}"

    @property
    def overall_status_label(self):
        statuses = list(self.vendor_orders.values_list("status", flat=True))
        if not statuses:
            return "Placed"
        if all(s == VendorOrder.Status.DELIVERED for s in statuses):
            return "Delivered"
        if all(s == VendorOrder.Status.CANCELLED for s in statuses):
            return "Cancelled"
        if any(s in (VendorOrder.Status.IN_TRANSIT, VendorOrder.Status.OUT_FOR_DELIVERY, VendorOrder.Status.PICKED_UP) for s in statuses):
            return "Shipped / In Transit"
        if any(s == VendorOrder.Status.PACKED for s in statuses):
            return "Packed & Ready"
        if any(s == VendorOrder.Status.CONFIRMED for s in statuses):
            return "Confirmed"
        return "Order Placed"

    @property
    def total_items(self):
        return sum(
            item.quantity
            for vo in self.vendor_orders.prefetch_related("items")
            for item in vo.items.all()
        )


class VendorOrder(models.Model):
    """Sub-order per farmer/FPO so multi-vendor pickup, courier AWB, and COD payout track cleanly."""

    class Status(models.TextChoices):
        PLACED = "placed", "Order Placed"
        CONFIRMED = "confirmed", "Confirmed by Farmer"
        PACKED = "packed", "Packed — Ready for Pickup"
        PICKUP_SCHEDULED = "pickup_scheduled", "Courier Pickup Scheduled"
        PICKED_UP = "picked_up", "Picked Up by Courier"
        IN_TRANSIT = "in_transit", "In Transit"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"
        RTO = "rto", "Returned to Origin (RTO)"

    class RemittanceStatus(models.TextChoices):
        PENDING = "pending", "Pending Courier Remittance"
        REMITTED = "remitted_by_courier", "COD Remitted to PureEcoMart"
        NA = "not_applicable", "N/A (Cancelled / Prepaid)"

    class PayoutStatus(models.TextChoices):
        PENDING = "pending", "Pending Farmer Payout"
        SETTLED = "settled", "Settled to Farmer / FPO"
        ON_HOLD = "on_hold", "On Hold"

    parent_order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="vendor_orders"
    )
    vendor = models.ForeignKey(
        VendorProfile, on_delete=models.PROTECT, related_name="vendor_orders"
    )
    sub_order_number = models.CharField(max_length=40, unique=True, db_index=True)

    # Financials
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("12.00"))
    commission_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    shipping_deduction = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    net_vendor_payout = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))

    # PureEcoMart-managed courier fields
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.PLACED, db_index=True
    )
    package_weight_grams = models.PositiveIntegerField(default=550)
    package_dims_cm = models.CharField(max_length=40, default="18x12x12", blank=True)
    courier_partner = models.CharField(
        max_length=32, choices=COURIER_PARTNERS, blank=True
    )
    awb_number = models.CharField("AWB / Tracking No.", max_length=64, blank=True)
    tracking_url = models.URLField(blank=True)
    pickup_scheduled_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    estimated_delivery_date = models.DateField(null=True, blank=True)

    # COD remittance & farmer payout tracking
    cod_remittance_status = models.CharField(
        max_length=24, choices=RemittanceStatus.choices, default=RemittanceStatus.PENDING
    )
    vendor_payout_status = models.CharField(
        max_length=20, choices=PayoutStatus.choices, default=PayoutStatus.PENDING
    )
    payout_reference = models.CharField(max_length=80, blank=True)
    settled_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.sub_order_number} ({self.vendor.business_name})"

    def recalculate_payout(self):
        self.commission_amount = (
            self.subtotal * self.commission_rate / Decimal("100")
        ).quantize(Decimal("0.01"))
        self.net_vendor_payout = max(
            self.subtotal - self.commission_amount - self.shipping_deduction,
            Decimal("0.00"),
        )

    @property
    def progress_step(self):
        mapping = {
            self.Status.PLACED: 1,
            self.Status.CONFIRMED: 2,
            self.Status.PACKED: 3,
            self.Status.PICKUP_SCHEDULED: 3,
            self.Status.PICKED_UP: 4,
            self.Status.IN_TRANSIT: 4,
            self.Status.OUT_FOR_DELIVERY: 5,
            self.Status.DELIVERED: 6,
            self.Status.CANCELLED: 0,
            self.Status.RTO: 0,
        }
        return mapping.get(self.status, 1)

    @property
    def can_cancel(self):
        return self.status in (
            self.Status.PLACED,
            self.Status.CONFIRMED,
            self.Status.PACKED,
        )


class OrderItem(models.Model):
    vendor_order = models.ForeignKey(
        VendorOrder, on_delete=models.CASCADE, related_name="items"
    )
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True
    )
    product_name = models.CharField(max_length=180)
    unit_label = models.CharField(max_length=40, blank=True)
    sku = models.CharField(max_length=48, blank=True)
    origin_region = models.CharField(max_length=140, blank=True)
    image_url = models.CharField(max_length=255, blank=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    mrp = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity}× {self.product_name}"


class OrderTimelineEvent(models.Model):
    vendor_order = models.ForeignKey(
        VendorOrder, on_delete=models.CASCADE, related_name="timeline_events"
    )
    status = models.CharField(max_length=24, choices=VendorOrder.Status.choices)
    title = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=120, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.vendor_order.sub_order_number}: {self.title}"
