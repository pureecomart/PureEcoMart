from django.contrib import admin
from django.utils import timezone

from .models import Banner, Category, Coupon, Product, ProductImage, ProductReview, WishlistItem


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon_name", "display_order", "is_active")
    list_editable = ("display_order", "is_active")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("title", "badge_text", "cta_url", "display_order", "is_active")
    list_editable = ("display_order", "is_active")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "vendor",
        "category",
        "unit_label",
        "mrp",
        "selling_price",
        "stock_qty",
        "origin_region",
        "cert_badge",
        "expiry_date",
        "approval_status",
        "is_featured",
        "is_deal_of_the_day",
        "is_active",
    )
    list_filter = (
        "approval_status",
        "category",
        "origin_state",
        "cert_badge",
        "sourcing_type",
        "is_featured",
        "is_deal_of_the_day",
        "is_bestseller",
        "is_active",
    )
    search_fields = ("name", "sku", "origin_region", "farmer_or_fpo_name", "batch_number")
    list_editable = ("is_featured", "is_deal_of_the_day", "is_active")
    readonly_fields = ("slug", "sku", "approved_at", "approved_by", "created_at", "updated_at")
    inlines = [ProductImageInline]
    actions = ["approve_products", "reject_products"]

    @admin.action(description="Approve selected products (Organic check passed)")
    def approve_products(self, request, queryset):
        updated = queryset.update(
            approval_status=Product.ApprovalStatus.APPROVED,
            approved_at=timezone.now(),
            approved_by=request.user,
            rejection_reason="",
        )
        self.message_user(request, f"{updated} product(s) approved and now live!")

    @admin.action(description="Reject selected products")
    def reject_products(self, request, queryset):
        updated = queryset.update(approval_status=Product.ApprovalStatus.REJECTED)
        self.message_user(request, f"{updated} product(s) rejected.")


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "title", "is_verified_purchase", "is_approved", "created_at")
    list_filter = ("rating", "is_verified_purchase", "is_approved")
    list_editable = ("is_approved",)


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "discount_type",
        "discount_value",
        "min_order_amount",
        "free_shipping",
        "used_count",
        "usage_limit",
        "valid_until",
        "is_active",
    )
    list_filter = ("discount_type", "is_active", "free_shipping")
    search_fields = ("code", "description")


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "created_at")
