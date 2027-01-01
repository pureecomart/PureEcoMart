from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import INDIAN_STATES
from vendors.models import VendorProfile


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon_name = models.CharField(
        max_length=40,
        default="leaf",
        help_text="Simple icon key used in storefront UI (droplet, flame, sparkles, cup, honey, wheat, leaf).",
    )
    image = models.ImageField(upload_to="categories/", blank=True, null=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Banner(models.Model):
    title = models.CharField(max_length=140)
    subtitle = models.CharField(max_length=240, blank=True)
    badge_text = models.CharField(max_length=60, default="100% Natural & Organic")
    cta_text = models.CharField(max_length=40, default="Shop Now")
    cta_url = models.CharField(max_length=200, default="/shop/")
    image = models.ImageField(upload_to="banners/", blank=True, null=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self):
        return self.title


class Product(models.Model):
    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Pending Organic Check"
        APPROVED = "approved", "Approved & Live"
        REJECTED = "rejected", "Rejected"

    class SourcingType(models.TextChoices):
        DIRECT_FARMER = "direct_farmer", "Direct Farmer"
        FPO_DIRECT = "fpo_direct", "Direct FPO / FPC"
        TRIBAL_COOP = "tribal_coop", "Tribal / Hill Cooperative"
        CERTIFIED_FARM = "certified_farm", "Certified Organic Farm"

    class CertBadge(models.TextChoices):
        NPOP = "npop", "NPOP / India Organic"
        JAIVIK_BHARAT = "jaivik_bharat", "Jaivik Bharat"
        PGS_INDIA = "pgs_india", "PGS-India Organic"
        LAB_TESTED = "lab_tested", "Lab-Tested Residue-Free"
        NATURAL_DIRECT = "natural_direct", "Chemical-Free Farm Direct"

    vendor = models.ForeignKey(
        VendorProfile, on_delete=models.CASCADE, related_name="products"
    )
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=210, unique=True, blank=True)
    sku = models.CharField(max_length=48, unique=True, blank=True)
    short_description = models.CharField(max_length=260)
    description = models.TextField()
    benefits = models.TextField(
        blank=True, help_text="Enter one key health or purity benefit per line."
    )

    # Pricing & inventory
    mrp = models.DecimalField(
        "MRP (₹)", max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("1.00"))]
    )
    selling_price = models.DecimalField(
        "PureEcoMart Selling Price (₹)",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("1.00"))],
    )
    stock_qty = models.PositiveIntegerField("Stock Quantity", default=25)
    unit_label = models.CharField(
        "Pack Size", max_length=40, default="500 g", help_text="e.g. 500 ml, 1 L, 250 g, 1 kg"
    )
    weight_grams = models.PositiveIntegerField(
        "Packed Weight (grams)", default=550, help_text="Used for courier rate calculation."
    )

    # Direct-farmer origin & batch validity (PureEcoMart differentiators!)
    origin_region = models.CharField(
        "Origin District / Hills", max_length=140, help_text="e.g. Pollachi, Tamil Nadu"
    )
    origin_state = models.CharField(
        max_length=80, choices=INDIAN_STATES, default="Tamil Nadu"
    )
    farmer_or_fpo_name = models.CharField("Source Farmer / FPO", max_length=160)
    sourcing_type = models.CharField(
        max_length=24, choices=SourcingType.choices, default=SourcingType.FPO_DIRECT
    )
    cert_badge = models.CharField(
        "Trust / Organic Badge",
        max_length=24,
        choices=CertBadge.choices,
        default=CertBadge.NATURAL_DIRECT,
    )
    fssai_license = models.CharField("FSSAI License No.", max_length=32, blank=True)
    batch_number = models.CharField(max_length=40, blank=True)
    manufactured_date = models.DateField("Harvest / Mfg. Date", null=True, blank=True)
    expiry_date = models.DateField("Best-Before / Expiry Date", null=True, blank=True)
    shelf_life_months = models.PositiveIntegerField(default=12)
    storage_instructions = models.CharField(
        max_length=220,
        default="Store in a cool, dry place away from direct sunlight. Use a dry spoon.",
    )
    is_fragile = models.BooleanField(
        default=False, help_text="Alert PureEcoMart courier desk to apply fragile glass handling."
    )

    # Admin organic quality gate & merchandising flags
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        db_index=True,
    )
    rejection_reason = models.TextField(blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_products",
    )
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_deal_of_the_day = models.BooleanField(default=False)
    is_bestseller = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "-is_bestseller", "-created_at"]

    def __str__(self):
        return f"{self.name} ({self.unit_label})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.name}-{self.unit_label}")[:190] or "organic-product"
            slug = base
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        if not self.sku:
            prefix = slugify(self.category.name)[:3].upper() or "ECO"
            self.sku = f"PEM-{prefix}-{str(timezone.now().timestamp()).replace('.', '')[-6:]}"
        super().save(*args, **kwargs)

    @property
    def discount_percent(self):
        if self.mrp and self.mrp > self.selling_price:
            return int(round((self.mrp - self.selling_price) * 100 / self.mrp))
        return 0

    @property
    def savings_amount(self):
        if self.mrp and self.mrp > self.selling_price:
            return self.mrp - self.selling_price
        return Decimal("0.00")

    @property
    def primary_image(self):
        img = self.images.filter(is_primary=True).first()
        if not img:
            img = self.images.first()
        return img

    @property
    def benefits_list(self):
        return [b.strip(" •-") for b in self.benefits.splitlines() if b.strip()]

    @property
    def avg_rating(self):
        val = self.reviews.filter(is_approved=True).aggregate(avg=Avg("rating"))["avg"]
        return round(val, 1) if val else 0.0

    @property
    def review_count(self):
        return self.reviews.filter(is_approved=True).count()

    @property
    def is_fresh_batch(self):
        if not self.manufactured_date:
            return False
        days = (timezone.localdate() - self.manufactured_date).days
        return 0 <= days <= 120

    @property
    def days_until_expiry(self):
        if not self.expiry_date:
            return None
        return (self.expiry_date - timezone.localdate()).days

    @property
    def in_stock(self):
        return self.stock_qty > 0

    @property
    def is_live(self):
        return (
            self.is_active
            and self.approval_status == self.ApprovalStatus.APPROVED
            and self.vendor.approval_status == VendorProfile.ApprovalStatus.APPROVED
        )

    def approve(self, admin_user=None):
        self.approval_status = self.ApprovalStatus.APPROVED
        self.rejection_reason = ""
        self.approved_at = timezone.now()
        self.approved_by = admin_user
        self.save()

    def reject(self, reason=""):
        self.approval_status = self.ApprovalStatus.REJECTED
        self.rejection_reason = reason
        self.save()


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="products/")
    alt_text = models.CharField(max_length=180, blank=True)
    is_primary = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-is_primary", "display_order", "id"]

    def __str__(self):
        return f"Image for {self.product.name}"


class ProductReview(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="reviews"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=120)
    comment = models.TextField()
    is_verified_purchase = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("product", "user")

    def __str__(self):
        return f"{self.rating}★ — {self.product.name} by {self.user.display_name}"


class WishlistItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items"
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="wishlisted_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("user", "product")

    def __str__(self):
        return f"{self.user.display_name} ♥ {self.product.name}"


class Coupon(models.Model):
    class DiscountType(models.TextChoices):
        PERCENT = "percent", "Percentage Off (%)"
        FLAT = "flat", "Flat Amount Off (₹)"

    code = models.CharField(max_length=32, unique=True)
    description = models.CharField(max_length=180)
    discount_type = models.CharField(
        max_length=12, choices=DiscountType.choices, default=DiscountType.PERCENT
    )
    discount_value = models.DecimalField(max_digits=8, decimal_places=2)
    min_order_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    max_discount_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    free_shipping = models.BooleanField(default=False)
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField()
    usage_limit = models.PositiveIntegerField(default=500)
    used_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-is_active", "valid_until"]

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        self.code = self.code.upper().strip()
        super().save(*args, **kwargs)

    def is_valid_for(self, subtotal: Decimal):
        now = timezone.now()
        if not self.is_active:
            return False, "This offer code is no longer active."
        if now < self.valid_from or now > self.valid_until:
            return False, "This offer code has expired."
        if self.used_count >= self.usage_limit:
            return False, "This offer code usage limit has been reached."
        if subtotal < self.min_order_amount:
            return (
                False,
                f"Add ₹{int(self.min_order_amount - subtotal)} more to use {self.code}.",
            )
        return True, "Coupon applied!"

    def compute_discount(self, subtotal: Decimal) -> Decimal:
        if self.discount_type == self.DiscountType.FLAT:
            return min(self.discount_value, subtotal)
        amt = (subtotal * self.discount_value / Decimal("100")).quantize(Decimal("0.01"))
        if self.max_discount_amount:
            amt = min(amt, self.max_discount_amount)
        return min(amt, subtotal)
