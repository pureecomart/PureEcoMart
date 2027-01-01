from django.conf import settings

from catalog.models import Category, Product
from orders.utils import get_or_create_cart
from vendors.models import VendorProfile


def marketplace_context(request):
    cart_item_count = 0
    wishlist_ids = set()

    if request.user.is_authenticated:
        if hasattr(request.user, "cart"):
            cart_item_count = request.user.cart.total_items
        wishlist_ids = set(
            request.user.wishlist_items.values_list("product_id", flat=True)
        )
    elif request.session.session_key:
        from orders.models import Cart

        cart = Cart.objects.filter(
            session_key=request.session.session_key, user=None
        ).first()
        if cart:
            cart_item_count = cart.total_items

    pending_vendor_count = 0
    pending_product_count = 0
    if request.user.is_authenticated and request.user.is_ecokart_admin:
        pending_vendor_count = VendorProfile.objects.filter(
            approval_status=VendorProfile.ApprovalStatus.PENDING
        ).count()
        pending_product_count = Product.objects.filter(
            approval_status=Product.ApprovalStatus.PENDING
        ).count()

    return {
        "site_name": settings.ECOKART_SITE_NAME,
        "site_tagline": settings.ECOKART_TAGLINE,
        "support_email": settings.ECOKART_SUPPORT_EMAIL,
        "support_phone": settings.ECOKART_SUPPORT_PHONE,
        "free_shipping_threshold": int(settings.ECOKART_FREE_SHIPPING_THRESHOLD),
        "flat_shipping_fee": int(settings.ECOKART_FLAT_SHIPPING_FEE),
        "nav_categories": Category.objects.filter(is_active=True)[:8],
        "cart_item_count": cart_item_count,
        "wishlist_ids": wishlist_ids,
        "pending_vendor_count": pending_vendor_count,
        "pending_product_count": pending_product_count,
    }
