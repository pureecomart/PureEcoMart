from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import User
from catalog.models import Product
from orders.models import OrderTimelineEvent, VendorOrder

from .forms import (
    VendorOnboardingAccountForm,
    VendorOnboardingForm,
    VendorProductForm,
)
from .models import VendorProfile


def sell_landing_view(request):
    approved_vendors = VendorProfile.objects.filter(
        approval_status=VendorProfile.ApprovalStatus.APPROVED
    ).order_by("-is_featured", "-farmers_count")[:6]
    return render(
        request,
        "vendors/sell_landing.html",
        {"approved_vendors": approved_vendors},
    )


def onboarding_view(request):
    if request.user.is_authenticated and hasattr(request.user, "vendor_profile"):
        messages.info(request, "Your vendor onboarding application is already on file.")
        return redirect("vendors:dashboard")

    need_account = not request.user.is_authenticated
    account_form = (
        VendorOnboardingAccountForm(request.POST or None, prefix="acct")
        if need_account
        else None
    )
    vendor_form = VendorOnboardingForm(
        request.POST or None, request.FILES or None, prefix="vendor"
    )

    if request.method == "POST":
        acct_ok = True if not need_account else account_form.is_valid()
        vendor_ok = vendor_form.is_valid()
        if acct_ok and vendor_ok:
            if need_account:
                user = account_form.save()
                login(request, user)
            else:
                user = request.user
                if user.role == User.Role.CUSTOMER:
                    user.role = User.Role.VENDOR
                    user.save(update_fields=["role"])
            vendor = vendor_form.save(commit=False)
            vendor.user = user
            vendor.approval_status = VendorProfile.ApprovalStatus.PENDING
            vendor.save()
            messages.success(
                request,
                "Thank you for applying to PureEcoMart! Our Organic Quality Team will review your farm & compliance documents shortly.",
            )
            return redirect("vendors:dashboard")

    return render(
        request,
        "vendors/onboarding.html",
        {
            "need_account": need_account,
            "account_form": account_form,
            "vendor_form": vendor_form,
        },
    )


def _require_vendor(request):
    vendor = getattr(request.user, "vendor_profile", None)
    return vendor


@login_required
def dashboard_view(request):
    vendor = _require_vendor(request)
    if not vendor:
        messages.info(request, "Complete your farmer/FPO onboarding to access the Vendor Hub.")
        return redirect("vendors:onboarding")

    products = vendor.products.all()
    sub_orders = vendor.vendor_orders.select_related("parent_order").prefetch_related("items")

    stats = {
        "total_products": products.count(),
        "approved_products": products.filter(
            approval_status=Product.ApprovalStatus.APPROVED
        ).count(),
        "pending_products": products.filter(
            approval_status=Product.ApprovalStatus.PENDING
        ).count(),
        "total_orders": sub_orders.count(),
        "awaiting_pack": sub_orders.filter(
            status__in=[
                VendorOrder.Status.PLACED,
                VendorOrder.Status.CONFIRMED,
            ]
        ).count(),
        "delivered_orders": sub_orders.filter(
            status=VendorOrder.Status.DELIVERED
        ).count(),
        "gross_sales": sub_orders.exclude(
            status__in=[VendorOrder.Status.CANCELLED, VendorOrder.Status.RTO]
        ).aggregate(total=Sum("subtotal"))["total"]
        or Decimal("0.00"),
        "net_earnings": sub_orders.filter(
            status=VendorOrder.Status.DELIVERED
        ).aggregate(total=Sum("net_vendor_payout"))["total"]
        or Decimal("0.00"),
        "pending_payout": sub_orders.filter(
            status=VendorOrder.Status.DELIVERED,
            vendor_payout_status=VendorOrder.PayoutStatus.PENDING,
        ).aggregate(total=Sum("net_vendor_payout"))["total"]
        or Decimal("0.00"),
    }

    return render(
        request,
        "vendors/dashboard.html",
        {
            "vendor": vendor,
            "stats": stats,
            "recent_orders": sub_orders[:8],
            "recent_products": products[:6],
        },
    )


@login_required
def product_list_view(request):
    vendor = _require_vendor(request)
    if not vendor:
        return redirect("vendors:onboarding")
    products = vendor.products.select_related("category").prefetch_related("images")
    return render(
        request,
        "vendors/product_list.html",
        {"vendor": vendor, "products": products},
    )


@login_required
def product_create_view(request):
    vendor = _require_vendor(request)
    if not vendor:
        return redirect("vendors:onboarding")
    if not vendor.is_approved:
        messages.warning(
            request,
            "Your vendor profile is awaiting Admin verification. You can submit products once approved.",
        )
        return redirect("vendors:dashboard")

    initial = {
        "origin_region": vendor.location_label,
        "origin_state": vendor.state,
        "farmer_or_fpo_name": vendor.business_name,
        "fssai_license": vendor.fssai_number,
    }
    form = VendorProductForm(
        request.POST or None, request.FILES or None, initial=initial
    )
    if request.method == "POST" and form.is_valid():
        product = form.save_with_image(vendor=vendor)
        messages.success(
            request,
            f"'{product.name}' submitted for PureEcoMart Organic Quality verification! It will go live once approved by Admin.",
        )
        return redirect("vendors:products")

    return render(
        request,
        "vendors/product_form.html",
        {"vendor": vendor, "form": form, "is_edit": False},
    )


@login_required
def product_edit_view(request, pk):
    vendor = _require_vendor(request)
    if not vendor:
        return redirect("vendors:onboarding")
    product = get_object_or_404(Product, pk=pk, vendor=vendor)
    form = VendorProductForm(
        request.POST or None, request.FILES or None, instance=product
    )
    if request.method == "POST" and form.is_valid():
        updated = form.save_with_image(vendor=vendor, instance=product)
        messages.success(request, f"'{updated.name}' updated successfully.")
        return redirect("vendors:products")

    return render(
        request,
        "vendors/product_form.html",
        {"vendor": vendor, "form": form, "is_edit": True, "product": product},
    )


@login_required
def order_list_view(request):
    vendor = _require_vendor(request)
    if not vendor:
        return redirect("vendors:onboarding")
    status_filter = request.GET.get("status", "")
    sub_orders = vendor.vendor_orders.select_related("parent_order").prefetch_related(
        "items", "timeline_events"
    )
    if status_filter:
        sub_orders = sub_orders.filter(status=status_filter)
    return render(
        request,
        "vendors/order_list.html",
        {
            "vendor": vendor,
            "orders": sub_orders,
            "status_filter": status_filter,
            "status_choices": VendorOrder.Status.choices,
        },
    )


@login_required
def order_confirm_view(request, pk):
    vendor = _require_vendor(request)
    if not vendor:
        return redirect("vendors:onboarding")
    vo = get_object_or_404(VendorOrder, pk=pk, vendor=vendor)
    if request.method == "POST" and vo.status == VendorOrder.Status.PLACED:
        vo.status = VendorOrder.Status.CONFIRMED
        vo.save(update_fields=["status", "updated_at"])
        OrderTimelineEvent.objects.create(
            vendor_order=vo,
            status=VendorOrder.Status.CONFIRMED,
            title="Confirmed by Farmer / FPO",
            description=f"{vendor.business_name} confirmed stock availability and batch freshness.",
            location=vendor.location_label,
            created_by=request.user,
        )
        messages.success(request, f"Sub-order {vo.sub_order_number} confirmed.")
    return redirect("vendors:orders")


@login_required
def order_mark_ready_view(request, pk):
    vendor = _require_vendor(request)
    if not vendor:
        return redirect("vendors:onboarding")
    vo = get_object_or_404(VendorOrder, pk=pk, vendor=vendor)
    if request.method == "POST" and vo.status in (
        VendorOrder.Status.PLACED,
        VendorOrder.Status.CONFIRMED,
    ):
        weight = request.POST.get("package_weight_grams", "").strip()
        dims = request.POST.get("package_dims_cm", "").strip()
        if weight.isdigit():
            vo.package_weight_grams = int(weight)
        if dims:
            vo.package_dims_cm = dims
        vo.status = VendorOrder.Status.PACKED
        vo.save(
            update_fields=["status", "package_weight_grams", "package_dims_cm", "updated_at"]
        )
        OrderTimelineEvent.objects.create(
            vendor_order=vo,
            status=VendorOrder.Status.PACKED,
            title="Packed & Ready for PureEcoMart Courier Pickup",
            description=(
                f"Tamper-proof sealed at {vendor.location_label} "
                f"({vo.package_weight_grams} g). Awaiting Shiprocket/Delhivery AWB assignment."
            ),
            location=vendor.location_label,
            created_by=request.user,
        )
        messages.success(
            request,
            f"Sub-order {vo.sub_order_number} marked Ready for Pickup! PureEcoMart Admin will now assign a courier.",
        )
    return redirect("vendors:orders")


def public_store_view(request, slug):
    vendor = get_object_or_404(
        VendorProfile,
        slug=slug,
        approval_status=VendorProfile.ApprovalStatus.APPROVED,
    )
    products = (
        vendor.products.filter(
            approval_status=Product.ApprovalStatus.APPROVED, is_active=True
        )
        .select_related("category")
        .prefetch_related("images", "reviews")
    )
    return render(
        request,
        "vendors/public_store.html",
        {"vendor": vendor, "products": products},
    )
