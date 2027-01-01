from collections import defaultdict
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.forms import AddressForm
from accounts.models import Address
from catalog.models import Coupon, Product
from shipping.services import check_pincode_serviceability, estimate_delivery_date

from .models import CartItem, Order, OrderItem, OrderTimelineEvent, VendorOrder
from .utils import compute_cart_totals, get_or_create_cart


def cart_view(request):
    cart = get_or_create_cart(request)
    summary = compute_cart_totals(cart)
    available_coupons = Coupon.objects.filter(
        is_active=True, valid_until__gte=timezone.now()
    )[:4]
    return render(
        request,
        "orders/cart.html",
        {"cart": cart, "summary": summary, "available_coupons": available_coupons},
    )


@require_POST
def cart_add_view(request, product_id):
    product = get_object_or_404(
        Product.objects.select_related("vendor"),
        pk=product_id,
        approval_status=Product.ApprovalStatus.APPROVED,
        is_active=True,
    )
    qty_raw = request.POST.get("quantity", "1")
    qty = max(1, int(qty_raw)) if qty_raw.isdigit() else 1

    cart = get_or_create_cart(request)
    item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, defaults={"quantity": 0}
    )
    new_qty = min(item.quantity + qty, max(product.stock_qty, 0))
    if product.stock_qty == 0:
        messages.error(request, f"Sorry, {product.name} is currently out of stock.")
    else:
        item.quantity = max(1, new_qty)
        item.save()
        messages.success(request, f"Added {product.name} ({product.unit_label}) to your cart.")

    # HTMX partial response for snappy header cart count + toast feedback
    if request.headers.get("HX-Request"):
        summary = compute_cart_totals(cart)
        badge_html = render_to_string(
            "partials/cart_badge.html",
            {"cart_item_count": summary["item_count"]},
            request=request,
        )
        action = request.POST.get("after_action", "")
        if action == "added_button":
            btn_html = (
                f'<span class="inline-flex items-center gap-1.5 text-sm font-semibold text-forest-800">'
                f'✓ Added ({item.quantity} in cart)</span>'
            )
            return HttpResponse(btn_html + badge_html)
        return HttpResponse(badge_html)

    if request.POST.get("buy_now") == "1":
        return redirect("orders:checkout")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "orders:cart"
    return redirect(next_url)


@require_POST
def cart_update_view(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    action = request.POST.get("action", "")
    if action == "inc":
        if item.quantity < item.product.stock_qty:
            item.quantity += 1
            item.save()
        else:
            messages.warning(request, f"Only {item.product.stock_qty} pack(s) available in stock.")
    elif action == "dec":
        if item.quantity > 1:
            item.quantity -= 1
            item.save()
        else:
            item.delete()
    else:
        raw_qty = request.POST.get("quantity", "1")
        if raw_qty.isdigit():
            q = int(raw_qty)
            if q <= 0:
                item.delete()
            else:
                item.quantity = min(q, max(item.product.stock_qty, 1))
                item.save()
    return redirect("orders:cart")


@require_POST
def cart_remove_view(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    name = item.product.name
    item.delete()
    messages.info(request, f"Removed {name} from your cart.")
    return redirect("orders:cart")


@require_POST
def apply_coupon_view(request):
    cart = get_or_create_cart(request)
    code = request.POST.get("code", "").upper().strip()
    if not code:
        messages.warning(request, "Please enter a coupon code.")
        return redirect("orders:cart")
    coupon = Coupon.objects.filter(code=code).first()
    if not coupon:
        messages.error(request, f"Offer code '{code}' is invalid.")
        return redirect("orders:cart")
    ok, msg = coupon.is_valid_for(cart.subtotal)
    if ok:
        cart.coupon_code = coupon.code
        cart.save(update_fields=["coupon_code"])
        messages.success(request, f"Offer '{coupon.code}' applied! {coupon.description}")
    else:
        messages.error(request, msg)
    next_url = request.POST.get("next") or "orders:cart"
    return redirect(next_url)


@require_POST
def remove_coupon_view(request):
    cart = get_or_create_cart(request)
    cart.coupon_code = ""
    cart.save(update_fields=["coupon_code"])
    messages.info(request, "Coupon removed.")
    return redirect("orders:cart")


@login_required
def checkout_view(request):
    cart = get_or_create_cart(request)
    summary = compute_cart_totals(cart)
    if not summary["items"]:
        messages.info(request, "Your cart is empty. Add organic farm products to checkout.")
        return redirect("storefront:shop")

    addresses = request.user.addresses.all()
    default_addr = addresses.filter(is_default=True).first() or addresses.first()
    address_form = AddressForm(prefix="addr")

    # Group cart items by vendor so customers clearly see farm-direct origins
    vendor_groups = defaultdict(list)
    for item in summary["items"]:
        vendor_groups[item.product.vendor].append(item)

    if request.method == "POST":
        selected_addr_id = request.POST.get("address_id", "")
        use_new = selected_addr_id == "new" or not addresses.exists()
        shipping_addr = None

        if use_new:
            address_form = AddressForm(request.POST, prefix="addr")
            if address_form.is_valid():
                shipping_addr = address_form.save(commit=False)
                shipping_addr.user = request.user
                if not addresses.exists():
                    shipping_addr.is_default = True
                shipping_addr.save()
        else:
            shipping_addr = get_object_or_404(Address, pk=selected_addr_id, user=request.user)

        if shipping_addr:
            pin_check = check_pincode_serviceability(shipping_addr.pincode)
            if not pin_check["serviceable"]:
                messages.error(request, pin_check["message"])
            else:
                payment_method = request.POST.get("payment_method", Order.PaymentMethod.COD)
                if payment_method != Order.PaymentMethod.COD:
                    messages.warning(
                        request,
                        "Online payments (UPI/Razorpay) launch in Phase 2. Your order has been switched to Cash on Delivery (COD).",
                    )
                    payment_method = Order.PaymentMethod.COD

                customer_notes = request.POST.get("customer_notes", "").strip()
                try:
                    order = _place_cod_order(
                        user=request.user,
                        cart=cart,
                        summary=summary,
                        address=shipping_addr,
                        payment_method=payment_method,
                        customer_notes=customer_notes,
                    )
                except ValueError as exc:
                    messages.error(request, str(exc))
                    return redirect("orders:cart")
                messages.success(
                    request,
                    f"Order {order.order_number} confirmed with Cash on Delivery! Direct farmers have been notified.",
                )
                return redirect("orders:order_success", order_number=order.order_number)

    return render(
        request,
        "orders/checkout.html",
        {
            "summary": summary,
            "addresses": addresses,
            "default_addr": default_addr,
            "address_form": address_form,
            "vendor_groups": list(vendor_groups.items()),
        },
    )


@transaction.atomic
def _place_cod_order(user, cart, summary, address, payment_method, customer_notes):
    # Lock products and revalidate stock while the order and sub-orders are created.
    for ci in summary["items"]:
        locked_product = Product.objects.select_for_update().get(pk=ci.product_id)
        if locked_product.stock_qty < ci.quantity:
            raise ValueError(
                f"Only {locked_product.stock_qty} pack(s) of {locked_product.name} are available."
            )

    count = Order.objects.count() + 1
    year = timezone.localdate().year
    order_number = f"PEM-{year}-{count:04d}"
    while Order.objects.filter(order_number=order_number).exists():
        count += 1
        order_number = f"PEM-{year}-{count:04d}"

    applied_coupon = summary["applied_coupon"]
    order = Order.objects.create(
        order_number=order_number,
        customer=user,
        ship_name=address.full_name,
        ship_phone=address.phone,
        ship_line1=address.line1,
        ship_line2=address.line2,
        ship_city=address.city,
        ship_state=address.state,
        ship_pincode=address.pincode,
        subtotal=summary["subtotal"],
        discount_amount=summary["discount_amount"],
        coupon_code=applied_coupon.code if applied_coupon else "",
        shipping_fee=summary["shipping_fee"],
        cod_fee=summary["cod_fee"],
        grand_total=summary["grand_total"],
        payment_method=payment_method,
        payment_status=Order.PaymentStatus.PENDING_COD,
        customer_notes=customer_notes,
    )

    if applied_coupon:
        applied_coupon.used_count += 1
        applied_coupon.save(update_fields=["used_count"])

    # Split into VendorOrders (one per FPO/farmer) for PureEcoMart courier pickup & payout tracking
    grouped = defaultdict(list)
    for item in summary["items"]:
        grouped[item.product.vendor].append(item)

    eta = estimate_delivery_date(address.pincode)
    for idx, (vendor, items) in enumerate(grouped.items(), start=1):
        sub_total = sum((i.line_total for i in items), Decimal("0.00"))
        total_weight = sum(i.product.weight_grams * i.quantity for i in items)
        sub_num = f"{order_number}-V{idx}"
        # Apply 0% commission promo on first 100 valid orders per vendor, then standard %
        applied_rate = vendor.effective_commission_rate
        vo = VendorOrder.objects.create(
            parent_order=order,
            vendor=vendor,
            sub_order_number=sub_num,
            subtotal=sub_total,
            commission_rate=applied_rate,
            shipping_deduction=Decimal("0.00"),
            status=VendorOrder.Status.PLACED,
            package_weight_grams=max(total_weight, 250),
            estimated_delivery_date=eta,
        )
        vo.recalculate_payout()
        vo.save(update_fields=["commission_amount", "net_vendor_payout"])

        for ci in items:
            p = ci.product
            img = p.primary_image
            OrderItem.objects.create(
                vendor_order=vo,
                product=p,
                product_name=p.name,
                unit_label=p.unit_label,
                sku=p.sku,
                origin_region=p.origin_region,
                image_url=img.image.url if img and img.image else "",
                unit_price=p.selling_price,
                mrp=p.mrp,
                quantity=ci.quantity,
                line_total=ci.line_total,
            )
            if p.stock_qty >= ci.quantity:
                p.stock_qty -= ci.quantity
            else:
                p.stock_qty = 0
            p.save(update_fields=["stock_qty"])

        OrderTimelineEvent.objects.create(
            vendor_order=vo,
            status=VendorOrder.Status.PLACED,
            title="Order Placed (Cash on Delivery)",
            description=(
                f"Received by PureEcoMart and routed to {vendor.business_name} "
                f"({vendor.location_label}) for organic batch packing."
            ),
            location=vendor.location_label,
            created_by=user,
        )

    cart.items.all().delete()
    cart.coupon_code = ""
    cart.save(update_fields=["coupon_code"])
    return order


@login_required
def order_success_view(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related("vendor_orders__items", "vendor_orders__vendor"),
        order_number=order_number,
        customer=request.user,
    )
    return render(request, "orders/order_success.html", {"order": order})


@login_required
def my_orders_view(request):
    orders = (
        request.user.orders.prefetch_related(
            "vendor_orders__items", "vendor_orders__vendor", "vendor_orders__timeline_events"
        )
        .all()
    )
    return render(request, "orders/my_orders.html", {"orders": orders})


@login_required
def order_detail_view(request, order_number):
    qs = Order.objects.prefetch_related(
        "vendor_orders__items",
        "vendor_orders__vendor",
        "vendor_orders__timeline_events",
    )
    if request.user.is_ecokart_admin:
        order = get_object_or_404(qs, order_number=order_number)
    else:
        order = get_object_or_404(qs, order_number=order_number, customer=request.user)
    return render(request, "orders/order_detail.html", {"order": order})


@login_required
@require_POST
def cancel_sub_order_view(request, pk):
    vo = get_object_or_404(
        VendorOrder.objects.select_related("parent_order"),
        pk=pk,
        parent_order__customer=request.user,
    )
    if not vo.can_cancel:
        messages.error(
            request,
            "This shipment has already been picked up by the courier and cannot be cancelled online.",
        )
    else:
        vo.status = VendorOrder.Status.CANCELLED
        vo.cod_remittance_status = VendorOrder.RemittanceStatus.NA
        vo.vendor_payout_status = VendorOrder.PayoutStatus.ON_HOLD
        vo.save(update_fields=["status", "cod_remittance_status", "vendor_payout_status", "updated_at"])
        for item in vo.items.select_related("product"):
            if item.product:
                item.product.stock_qty += item.quantity
                item.product.save(update_fields=["stock_qty"])
        OrderTimelineEvent.objects.create(
            vendor_order=vo,
            status=VendorOrder.Status.CANCELLED,
            title="Cancelled by Customer",
            description="Cancelled before courier pickup. Product stock restored.",
            location="PureEcoMart Online",
            created_by=request.user,
        )
        messages.info(request, f"Sub-order {vo.sub_order_number} cancelled.")
    return redirect("orders:order_detail", order_number=vo.parent_order.order_number)
