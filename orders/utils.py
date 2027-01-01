from decimal import Decimal

from django.conf import settings

from catalog.models import Coupon

from .models import Cart, CartItem


def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user=None)
    return cart


def merge_guest_cart_into_user(old_session_key: str, user):
    if not old_session_key:
        return
    guest_cart = Cart.objects.filter(session_key=old_session_key, user=None).first()
    if not guest_cart:
        return
    user_cart, _ = Cart.objects.get_or_create(user=user)
    for g_item in guest_cart.items.select_related("product"):
        existing = CartItem.objects.filter(cart=user_cart, product=g_item.product).first()
        if existing:
            new_qty = min(existing.quantity + g_item.quantity, max(g_item.product.stock_qty, 1))
            existing.quantity = new_qty
            existing.save(update_fields=["quantity"])
        else:
            CartItem.objects.create(
                cart=user_cart, product=g_item.product, quantity=g_item.quantity
            )
    if guest_cart.coupon_code and not user_cart.coupon_code:
        user_cart.coupon_code = guest_cart.coupon_code
        user_cart.save(update_fields=["coupon_code"])
    guest_cart.delete()


def compute_cart_totals(cart: Cart) -> dict:
    items = list(
        cart.items.select_related("product", "product__vendor", "product__category").prefetch_related(
            "product__images"
        )
    )
    subtotal = sum((i.line_total for i in items), Decimal("0.00"))
    mrp_total = sum((i.mrp_total for i in items), Decimal("0.00"))
    product_savings = max(mrp_total - subtotal, Decimal("0.00"))

    discount_amount = Decimal("0.00")
    applied_coupon = None
    coupon_error = ""
    free_shipping_coupon = False

    if cart.coupon_code and subtotal > 0:
        coupon = Coupon.objects.filter(code=cart.coupon_code.upper().strip()).first()
        if coupon:
            ok, msg = coupon.is_valid_for(subtotal)
            if ok:
                discount_amount = coupon.compute_discount(subtotal)
                applied_coupon = coupon
                free_shipping_coupon = coupon.free_shipping
            else:
                coupon_error = msg
        else:
            coupon_error = f"Coupon '{cart.coupon_code}' was not found."

    taxable_after_discount = max(subtotal - discount_amount, Decimal("0.00"))
    free_threshold = settings.ECOKART_FREE_SHIPPING_THRESHOLD
    if subtotal == 0:
        shipping_fee = Decimal("0.00")
    elif free_shipping_coupon or taxable_after_discount >= free_threshold:
        shipping_fee = Decimal("0.00")
    else:
        shipping_fee = settings.ECOKART_FLAT_SHIPPING_FEE

    cod_fee = settings.ECOKART_COD_FEE if subtotal > 0 else Decimal("0.00")
    grand_total = taxable_after_discount + shipping_fee + cod_fee
    remaining_for_free_ship = max(free_threshold - taxable_after_discount, Decimal("0.00"))

    return {
        "items": items,
        "item_count": sum(i.quantity for i in items),
        "subtotal": subtotal,
        "mrp_total": mrp_total,
        "product_savings": product_savings,
        "applied_coupon": applied_coupon,
        "coupon_error": coupon_error,
        "discount_amount": discount_amount,
        "shipping_fee": shipping_fee,
        "cod_fee": cod_fee,
        "grand_total": grand_total,
        "free_shipping_threshold": free_threshold,
        "remaining_for_free_ship": remaining_for_free_ship,
        "total_savings": product_savings + discount_amount,
    }
