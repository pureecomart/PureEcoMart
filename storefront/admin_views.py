from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalog.models import Product
from orders.models import Order, OrderTimelineEvent, VendorOrder
from shipping.services import COURIER_PARTNERS, build_tracking_url
from vendors.models import VendorProfile


def _admin_guard(request):
    if not request.user.is_ecokart_admin:
        messages.error(request, "PureEcoMart Admin access is required for this page.")
        return False
    return True


@login_required
def dashboard_view(request):
    if not _admin_guard(request):
        return redirect("storefront:home")

    pending_vendors = VendorProfile.objects.filter(
        approval_status=VendorProfile.ApprovalStatus.PENDING
    )
    pending_products = Product.objects.filter(
        approval_status=Product.ApprovalStatus.PENDING
    ).select_related("vendor", "category")
    ready_shipments = VendorOrder.objects.filter(
        status__in=[
            VendorOrder.Status.PLACED,
            VendorOrder.Status.CONFIRMED,
            VendorOrder.Status.PACKED,
            VendorOrder.Status.PICKUP_SCHEDULED,
        ]
    ).select_related("vendor", "parent_order")

    valid_vo = VendorOrder.objects.exclude(
        status__in=[VendorOrder.Status.CANCELLED, VendorOrder.Status.RTO]
    )

    stats = {
        "pending_vendors": pending_vendors.count(),
        "approved_vendors": VendorProfile.objects.filter(
            approval_status=VendorProfile.ApprovalStatus.APPROVED
        ).count(),
        "pending_products": pending_products.count(),
        "live_products": Product.objects.filter(
            approval_status=Product.ApprovalStatus.APPROVED, is_active=True
        ).count(),
        "total_orders": Order.objects.count(),
        "active_shipments": ready_shipments.count(),
        "gmv": valid_vo.aggregate(t=Sum("subtotal"))["t"] or Decimal("0.00"),
        "commission_earned": valid_vo.aggregate(t=Sum("commission_amount"))["t"]
        or Decimal("0.00"),
        "pending_cod_remittance": VendorOrder.objects.filter(
            cod_remittance_status=VendorOrder.RemittanceStatus.PENDING
        )
        .exclude(status__in=[VendorOrder.Status.CANCELLED, VendorOrder.Status.RTO])
        .aggregate(t=Sum("subtotal"))["t"]
        or Decimal("0.00"),
    }

    return render(
        request,
        "admin_panel/dashboard.html",
        {
            "stats": stats,
            "pending_vendors": pending_vendors[:5],
            "pending_products": pending_products[:5],
            "ready_shipments": ready_shipments[:8],
        },
    )


@login_required
def vendors_view(request):
    if not _admin_guard(request):
        return redirect("storefront:home")
    status_filter = request.GET.get("status", "")
    vendors = VendorProfile.objects.all()
    if status_filter:
        vendors = vendors.filter(approval_status=status_filter)
    return render(
        request,
        "admin_panel/vendors.html",
        {
            "vendors": vendors,
            "status_filter": status_filter,
            "status_choices": VendorProfile.ApprovalStatus.choices,
        },
    )


@login_required
@require_POST
def vendor_action_view(request, pk):
    if not _admin_guard(request):
        return redirect("storefront:home")
    vendor = get_object_or_404(VendorProfile, pk=pk)
    action = request.POST.get("action")
    reason = request.POST.get("reason", "").strip()
    commission = request.POST.get("commission_percent", "").strip()
    free_limit = request.POST.get("free_commission_orders_limit", "").strip()

    updated_fields = []
    if commission:
        try:
            commission_value = Decimal(commission)
            if commission_value < 0 or commission_value > 100:
                raise ValueError("Commission must be between 0 and 100.")
            vendor.commission_percent = commission_value
            updated_fields.append("commission_percent")
        except (InvalidOperation, ValueError):
            messages.error(request, "Enter a valid commission percentage from 0 to 100.")
    if free_limit.isdigit():
        vendor.free_commission_orders_limit = int(free_limit)
        updated_fields.append("free_commission_orders_limit")
    if updated_fields:
        vendor.save(update_fields=updated_fields)

    if action == "approve":
        vendor.approve(admin_user=request.user)
        messages.success(
            request, f"Approved '{vendor.business_name}'. They can now submit organic products."
        )
    elif action == "reject":
        vendor.reject(reason=reason or "Incomplete organic/FSSAI verification documents.")
        messages.warning(request, f"Rejected '{vendor.business_name}'.")
    elif action == "suspend":
        vendor.approval_status = VendorProfile.ApprovalStatus.SUSPENDED
        vendor.save(update_fields=["approval_status"])
        messages.info(request, f"Suspended '{vendor.business_name}'.")
    return redirect("storefront_admin:vendors")


@login_required
def products_view(request):
    if not _admin_guard(request):
        return redirect("storefront:home")
    status_filter = request.GET.get("status", "")
    products = Product.objects.select_related("vendor", "category").prefetch_related("images")
    if status_filter:
        products = products.filter(approval_status=status_filter)
    return render(
        request,
        "admin_panel/products.html",
        {
            "products": products,
            "status_filter": status_filter,
            "status_choices": Product.ApprovalStatus.choices,
        },
    )


@login_required
@require_POST
def product_action_view(request, pk):
    if not _admin_guard(request):
        return redirect("storefront:home")
    product = get_object_or_404(Product, pk=pk)
    action = request.POST.get("action")
    reason = request.POST.get("reason", "").strip()
    if action == "approve":
        product.approve(admin_user=request.user)
        messages.success(request, f"Approved '{product.name}' — now live on PureEcoMart!")
    elif action == "reject":
        product.reject(reason=reason or "Needs valid batch/expiry or organic verification.")
        messages.warning(request, f"Rejected '{product.name}'.")
    elif action == "toggle_deal":
        product.is_deal_of_the_day = not product.is_deal_of_the_day
        product.save(update_fields=["is_deal_of_the_day"])
        messages.info(request, f"Updated Deal of the Day flag for '{product.name}'.")
    return redirect("storefront_admin:products")


@login_required
def shipments_view(request):
    if not _admin_guard(request):
        return redirect("storefront:home")
    status_filter = request.GET.get("status", "")
    shipments = VendorOrder.objects.select_related(
        "vendor", "parent_order", "parent_order__customer"
    ).prefetch_related("items", "timeline_events")
    if status_filter:
        shipments = shipments.filter(status=status_filter)
    return render(
        request,
        "admin_panel/shipments.html",
        {
            "shipments": shipments,
            "status_filter": status_filter,
            "status_choices": VendorOrder.Status.choices,
            "courier_choices": COURIER_PARTNERS,
        },
    )


@login_required
@require_POST
def shipment_update_view(request, pk):
    if not _admin_guard(request):
        return redirect("storefront:home")
    vo = get_object_or_404(VendorOrder.objects.select_related("parent_order", "vendor"), pk=pk)

    new_status = request.POST.get("status", vo.status)
    courier = request.POST.get("courier_partner", vo.courier_partner).strip()
    awb = request.POST.get("awb_number", vo.awb_number).strip()
    shipping_deduction_raw = request.POST.get("shipping_deduction", "").strip()
    note = request.POST.get("note", "").strip()
    location = request.POST.get("location", "").strip() or vo.vendor.location_label

    vo.courier_partner = courier
    vo.awb_number = awb
    if awb and courier:
        vo.tracking_url = build_tracking_url(courier, awb)

    if shipping_deduction_raw:
        try:
            shipping_deduction = Decimal(shipping_deduction_raw)
            if shipping_deduction < 0:
                raise ValueError("Shipping deduction cannot be negative.")
            vo.shipping_deduction = shipping_deduction
        except (InvalidOperation, ValueError):
            messages.error(request, "Enter a valid, non-negative shipping deduction.")

    now = timezone.now()
    vo.status = new_status
    if new_status == VendorOrder.Status.PICKUP_SCHEDULED and not vo.pickup_scheduled_at:
        vo.pickup_scheduled_at = now
    elif new_status in (VendorOrder.Status.PICKED_UP, VendorOrder.Status.IN_TRANSIT) and not vo.shipped_at:
        vo.shipped_at = now
    elif new_status == VendorOrder.Status.DELIVERED:
        vo.delivered_at = vo.delivered_at or now
        vo.parent_order.payment_status = Order.PaymentStatus.COLLECTED_COD
        vo.parent_order.save(update_fields=["payment_status"])
    elif new_status in (VendorOrder.Status.CANCELLED, VendorOrder.Status.RTO):
        vo.cod_remittance_status = VendorOrder.RemittanceStatus.NA

    vo.recalculate_payout()
    vo.save()

    status_label = dict(VendorOrder.Status.choices).get(new_status, new_status)
    desc_parts = []
    if courier:
        courier_label = dict(COURIER_PARTNERS).get(courier, courier)
        desc_parts.append(f"Courier: {courier_label}")
    if awb:
        desc_parts.append(f"AWB: {awb}")
    if note:
        desc_parts.append(note)

    OrderTimelineEvent.objects.create(
        vendor_order=vo,
        status=new_status,
        title=status_label,
        description=" • ".join(desc_parts) or f"Shipment updated by PureEcoMart Courier Desk.",
        location=location,
        created_by=request.user,
    )
    messages.success(request, f"Updated {vo.sub_order_number} → {status_label}.")
    return redirect("storefront_admin:shipments")


@login_required
@require_POST
def shipment_settle_view(request, pk):
    if not _admin_guard(request):
        return redirect("storefront:home")
    vo = get_object_or_404(VendorOrder, pk=pk)
    action = request.POST.get("action")
    ref = request.POST.get("payout_reference", "").strip()
    if action == "remitted":
        vo.cod_remittance_status = VendorOrder.RemittanceStatus.REMITTED
        vo.save(update_fields=["cod_remittance_status", "updated_at"])
        messages.success(request, f"Marked COD remitted by courier for {vo.sub_order_number}.")
    elif action == "settle_vendor":
        vo.cod_remittance_status = VendorOrder.RemittanceStatus.REMITTED
        vo.vendor_payout_status = VendorOrder.PayoutStatus.SETTLED
        vo.payout_reference = ref or f"NEFT-{vo.sub_order_number}"
        vo.settled_at = timezone.now()
        vo.save(
            update_fields=[
                "cod_remittance_status",
                "vendor_payout_status",
                "payout_reference",
                "settled_at",
                "updated_at",
            ]
        )
        messages.success(
            request,
            f"Settled ₹{vo.net_vendor_payout} payout to {vo.vendor.business_name} (Ref: {vo.payout_reference}).",
        )
    return redirect("storefront_admin:shipments")
