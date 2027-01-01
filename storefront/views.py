from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalog.models import (
    Banner,
    Category,
    Coupon,
    Product,
    ProductReview,
    WishlistItem,
)
from orders.models import OrderItem
from shipping.services import check_pincode_serviceability
from vendors.models import VendorProfile

from django.http import FileResponse, Http404

from .models import NewsletterSubscriber, ProjectFile, ProjectShare


def _live_products_qs():
    return (
        Product.objects.filter(
            approval_status=Product.ApprovalStatus.APPROVED,
            is_active=True,
            vendor__approval_status=VendorProfile.ApprovalStatus.APPROVED,
        )
        .select_related("vendor", "category")
        .prefetch_related("images", "reviews")
    )


def home_view(request):
    banners = Banner.objects.filter(is_active=True)
    categories = Category.objects.filter(is_active=True)
    live = _live_products_qs()
    deal_products = live.filter(is_deal_of_the_day=True)[:4]
    bestsellers = live.filter(is_bestseller=True)[:8]
    featured_products = live[:12]
    featured_vendors = VendorProfile.objects.filter(
        approval_status=VendorProfile.ApprovalStatus.APPROVED
    ).order_by("-is_featured", "-farmers_count")[:4]
    active_coupons = Coupon.objects.filter(
        is_active=True, valid_until__gte=timezone.now()
    )[:3]

    return render(
        request,
        "storefront/home.html",
        {
            "banners": banners,
            "categories": categories,
            "deal_products": deal_products,
            "bestsellers": bestsellers,
            "featured_products": featured_products,
            "featured_vendors": featured_vendors,
            "active_coupons": active_coupons,
        },
    )


def shop_view(request, slug=None):
    qs = _live_products_qs()
    active_category = None
    if slug:
        active_category = get_object_or_404(Category, slug=slug, is_active=True)
        qs = qs.filter(category=active_category)

    query = request.GET.get("q", "").strip()
    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(short_description__icontains=query)
            | Q(origin_region__icontains=query)
            | Q(farmer_or_fpo_name__icontains=query)
            | Q(category__name__icontains=query)
        )

    cat_slug = request.GET.get("category", "").strip()
    if cat_slug and not active_category:
        active_category = Category.objects.filter(slug=cat_slug, is_active=True).first()
        if active_category:
            qs = qs.filter(category=active_category)

    state_filter = request.GET.get("state", "").strip()
    if state_filter:
        qs = qs.filter(origin_state=state_filter)

    cert_filter = request.GET.get("cert", "").strip()
    if cert_filter:
        qs = qs.filter(cert_badge=cert_filter)

    price_range = request.GET.get("price", "").strip()
    if price_range == "under-250":
        qs = qs.filter(selling_price__lte=250)
    elif price_range == "250-400":
        qs = qs.filter(selling_price__gte=250, selling_price__lte=400)
    elif price_range == "above-400":
        qs = qs.filter(selling_price__gte=400)

    deals_only = request.GET.get("deals") == "1"
    if deals_only:
        qs = qs.filter(Q(is_deal_of_the_day=True) | Q(mrp__gt=0))

    in_stock_only = request.GET.get("in_stock") == "1"
    if in_stock_only:
        qs = qs.filter(stock_qty__gt=0)

    sort = request.GET.get("sort", "featured")
    if sort == "price_low":
        qs = qs.order_by("selling_price")
    elif sort == "price_high":
        qs = qs.order_by("-selling_price")
    elif sort == "newest":
        qs = qs.order_by("-created_at")
    elif sort == "discount":
        qs = sorted(qs, key=lambda p: p.discount_percent, reverse=True)
    elif sort == "rating":
        qs = qs.annotate(avg_r=Avg("reviews__rating")).order_by("-avg_r", "-is_bestseller")
    else:
        qs = qs.order_by("-is_featured", "-is_bestseller", "-created_at")

    categories = Category.objects.filter(is_active=True)
    states = (
        Product.objects.filter(approval_status=Product.ApprovalStatus.APPROVED)
        .values_list("origin_state", flat=True)
        .distinct()
    )

    context = {
        "products": qs,
        "categories": categories,
        "active_category": active_category,
        "states": sorted(states),
        "cert_choices": Product.CertBadge.choices,
        "query": query,
        "state_filter": state_filter,
        "cert_filter": cert_filter,
        "price_range": price_range,
        "deals_only": deals_only,
        "in_stock_only": in_stock_only,
        "sort": sort,
        "result_count": len(qs) if isinstance(qs, list) else qs.count(),
    }

    if request.headers.get("HX-Request") and request.GET.get("partial") == "1":
        return render(request, "partials/product_grid.html", context)
    return render(request, "storefront/shop.html", context)


def offers_view(request):
    coupons = Coupon.objects.filter(is_active=True, valid_until__gte=timezone.now())
    deal_products = _live_products_qs().filter(is_deal_of_the_day=True)
    all_discounted = sorted(
        [p for p in _live_products_qs() if p.discount_percent > 0],
        key=lambda p: p.discount_percent,
        reverse=True,
    )
    return render(
        request,
        "storefront/offers.html",
        {
            "coupons": coupons,
            "deal_products": deal_products,
            "discounted_products": all_discounted,
        },
    )


def product_detail_view(request, slug):
    product = get_object_or_404(_live_products_qs(), slug=slug)
    related_products = (
        _live_products_qs()
        .filter(Q(category=product.category) | Q(vendor=product.vendor))
        .exclude(pk=product.pk)[:4]
    )
    reviews = product.reviews.filter(is_approved=True).select_related("user")
    user_review = None
    has_purchased = False
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        has_purchased = OrderItem.objects.filter(
            vendor_order__parent_order__customer=request.user, product=product
        ).exists()

    # Star distribution breakdown (5 -> 1)
    total_reviews = reviews.count()
    rating_bars = []
    for star in (5, 4, 3, 2, 1):
        cnt = reviews.filter(rating=star).count()
        pct = int(round((cnt / total_reviews) * 100)) if total_reviews else 0
        rating_bars.append({"star": star, "count": cnt, "percent": pct})

    available_coupons = Coupon.objects.filter(
        is_active=True, valid_until__gte=timezone.now()
    )[:2]

    return render(
        request,
        "storefront/product_detail.html",
        {
            "product": product,
            "images": product.images.all(),
            "related_products": related_products,
            "reviews": reviews,
            "user_review": user_review,
            "has_purchased": has_purchased,
            "rating_bars": rating_bars,
            "available_coupons": available_coupons,
            "is_wishlisted": (
                request.user.is_authenticated
                and WishlistItem.objects.filter(user=request.user, product=product).exists()
            ),
        },
    )


@login_required
@require_POST
@login_required
@require_POST
def add_review_view(request, slug):
    product = get_object_or_404(_live_products_qs(), slug=slug)
    rating_raw = request.POST.get("rating", "5")
    rating = max(1, min(5, int(rating_raw))) if rating_raw.isdigit() else 5
    title = request.POST.get("title", "").strip()[:120] or "Great organic quality"
    comment = request.POST.get("comment", "").strip()
    if not comment:
        messages.warning(request, "Please write a short comment with your review.")
        return redirect("storefront:product_detail", slug=slug)

    has_purchased = OrderItem.objects.filter(
        vendor_order__parent_order__customer=request.user, product=product
    ).exists()

    ProductReview.objects.update_or_create(
        product=product,
        user=request.user,
        defaults={
            "rating": rating,
            "title": title,
            "comment": comment,
            "is_verified_purchase": has_purchased,
            "is_approved": True,
        },
    )
    messages.success(request, "Thank you! Your review helps other organic shoppers.")
    return redirect("storefront:product_detail", slug=slug)


@login_required
def wishlist_view(request):
    items = (
        request.user.wishlist_items.select_related("product", "product__vendor", "product__category")
        .prefetch_related("product__images")
        .all()
    )
    return render(request, "storefront/wishlist.html", {"wishlist_items": items})


@login_required
@require_POST
def wishlist_toggle_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    item = WishlistItem.objects.filter(user=request.user, product=product).first()
    if item:
        item.delete()
        saved = False
        msg = f"Removed {product.name} from wishlist."
    else:
        WishlistItem.objects.create(user=request.user, product=product)
        saved = True
        msg = f"Saved {product.name} to your wishlist."

    if request.headers.get("HX-Request"):
        icon = "♥" if saved else "♡"
        cls = "text-rose-600 border-rose-200 bg-rose-50" if saved else "text-stone-600 border-stone-200 bg-white"
        label = "Saved" if saved else "Save"
        return HttpResponse(
            f'<button type="submit" class="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border text-sm font-medium transition {cls}">{icon} {label}</button>'
        )

    messages.info(request, msg)
    return redirect(request.META.get("HTTP_REFERER") or "storefront:wishlist")


def check_pincode_view(request):
    pincode = request.GET.get("pincode", "").strip()
    result = check_pincode_serviceability(pincode)
    return render(request, "partials/pincode_result.html", {"result": result})


def farmers_view(request):
    vendors = VendorProfile.objects.filter(
        approval_status=VendorProfile.ApprovalStatus.APPROVED
    ).order_by("-is_featured", "-farmers_count")
    return render(request, "storefront/farmers.html", {"vendors": vendors})


def about_view(request):
    return render(request, "storefront/about.html")


@require_POST
def newsletter_view(request):
    email = request.POST.get("email", "").lower().strip()
    if email and "@" in email:
        NewsletterSubscriber.objects.get_or_create(email=email)
        messages.success(
            request, "Subscribed! You'll get fresh harvest alerts & organic launch offers."
        )
    else:
        messages.warning(request, "Please enter a valid email address.")
    return redirect(request.META.get("HTTP_REFERER") or "storefront:home")


def project_workspace_view(request):
    if request.method == "POST":
        return _project_workspace_upload(request)
    shares = []
    if request.user.is_authenticated:
        shares = ProjectShare.objects.filter(owner=request.user).prefetch_related("files")[:8]
    return render(
        request,
        "storefront/project_workspace.html",
        {"recent_shares": shares},
    )


def _project_workspace_upload(request):
    title = request.POST.get("title", "").strip()[:160] or "Untitled project"
    message = request.POST.get("message", "").strip()
    uploaded_files = request.FILES.getlist("project_files")
    if not uploaded_files:
        messages.warning(request, "Add at least one file or project folder to create a workspace.")
        return redirect("storefront:project_workspace")

    if len(uploaded_files) > 25:
        messages.error(request, "A workspace can include up to 25 files.")
        return redirect("storefront:project_workspace")

    share = ProjectShare.objects.create(
        owner=request.user if request.user.is_authenticated else None,
        title=title,
        message=message,
    )
    accepted = 0
    for uploaded in uploaded_files:
        if uploaded.size > 25 * 1024 * 1024:
            continue
        ProjectFile.objects.create(
            share=share,
            file=uploaded,
            original_name=uploaded.name,
            size_bytes=uploaded.size,
        )
        accepted += 1

    if accepted == 0:
        share.delete()
        messages.error(request, "No files were uploaded. Each file must be smaller than 25 MB.")
        return redirect("storefront:project_workspace")

    messages.success(request, f"Workspace created with {accepted} file(s).")
    return redirect("storefront:project_share", public_id=share.public_id)


def project_share_view(request, public_id):
    share = get_object_or_404(
        ProjectShare.objects.prefetch_related("files"),
        public_id=public_id,
    )
    return render(
        request,
        "storefront/project_share.html",
        {"share": share},
    )


def project_file_download_view(request, public_id, file_id):
    share = get_object_or_404(ProjectShare, public_id=public_id)
    project_file = get_object_or_404(ProjectFile, pk=file_id, share=share)
    if not project_file.file:
        raise Http404
    return FileResponse(
        project_file.file.open("rb"),
        as_attachment=True,
        filename=project_file.original_name,
    )
