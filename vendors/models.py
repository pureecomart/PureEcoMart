from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import (
    INDIAN_STATES,
    indian_phone_validator,
    indian_pincode_validator,
)


class VendorProfile(models.Model):
    class VendorType(models.TextChoices):
        FARMER = "farmer", "Individual Farmer"
        FPO = "fpo", "Farmer Producer Organization (FPO)"
        FPC = "fpc", "Farmer Producer Company (FPC)"
        COOP = "cooperative", "Tribal / Grower Cooperative"
        ORGANIC_BRAND = "organic_brand", "Verified Organic Maker"

    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Pending Verification"
        APPROVED = "approved", "Approved & Active"
        REJECTED = "rejected", "Rejected"
        SUSPENDED = "suspended", "Suspended"

    class OrganicCertType(models.TextChoices):
        NPOP = "npop", "NPOP / India Organic"
        JAIVIK_BHARAT = "jaivik_bharat", "Jaivik Bharat Certified"
        PGS_INDIA = "pgs_india", "PGS-India Organic"
        LAB_TESTED = "lab_tested", "Lab-Tested Residue-Free"
        PENDING_DOCS = "pending_docs", "Verification In Progress"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vendor_profile",
    )
    business_name = models.CharField("Farm / FPO / Brand Name", max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    vendor_type = models.CharField(
        max_length=24, choices=VendorType.choices, default=VendorType.FPO
    )
    owner_name = models.CharField("Primary Contact / Farmer Leader", max_length=120)
    phone = models.CharField(max_length=16, validators=[indian_phone_validator])
    email = models.EmailField()
    story = models.TextField(
        "Farm / Collective Story",
        blank=True,
        help_text="Share your growing practices, harvest methods, and farmer community.",
    )
    farmers_count = models.PositiveIntegerField(
        "Associated Farmers", default=1, help_text="Number of direct farmers supplying."
    )

    # Origin & PureEcoMart courier pickup address
    pickup_address = models.CharField("Farm / Packhouse Pickup Address", max_length=255)
    district = models.CharField(max_length=100)
    state = models.CharField(max_length=80, choices=INDIAN_STATES, default="Tamil Nadu")
    pincode = models.CharField(
        "Pickup Pincode (for Courier)",
        max_length=6,
        validators=[indian_pincode_validator],
    )

    # Organic trust & compliance (Admin Quality Gate)
    fssai_number = models.CharField("FSSAI License No.", max_length=32, blank=True)
    gst_number = models.CharField(
        "GSTIN (Optional for small farms)", max_length=20, blank=True
    )
    organic_cert_type = models.CharField(
        max_length=24,
        choices=OrganicCertType.choices,
        default=OrganicCertType.PENDING_DOCS,
    )
    organic_cert_number = models.CharField(
        "Organic / Lab Report Reference", max_length=80, blank=True
    )
    cert_document = models.FileField(
        "Organic Certificate / Lab Report",
        upload_to="vendor_docs/organic/",
        blank=True,
        null=True,
    )
    fssai_document = models.FileField(
        "FSSAI / FPO Registration Proof",
        upload_to="vendor_docs/fssai/",
        blank=True,
        null=True,
    )

    # Payout account (for COD remittance settlements)
    bank_account_holder = models.CharField(max_length=120, blank=True)
    bank_account_no = models.CharField(max_length=40, blank=True)
    bank_ifsc = models.CharField(max_length=20, blank=True)
    upi_id = models.CharField(max_length=80, blank=True)

    # Admin controls for commission and the launch promotion
    free_commission_orders_limit = models.PositiveIntegerField(
        "0% Commission Promo Orders",
        default=100,
        help_text="First N valid orders per vendor pay 0% platform commission. Standard % applies after.",
    )
    commission_percent = models.DecimalField(
        "Standard Commission % (After Promo)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("12.00"),
        help_text="PureEcoMart platform fee % deducted after free-commission launch orders.",
    )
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
        related_name="approved_vendors",
    )
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Vendor / FPO Profile"
        verbose_name_plural = "Vendors & FPO Profiles"

    def __str__(self):
        return f"{self.business_name} ({self.district}, {self.state})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.business_name)[:160] or "pureecomart-farmer"
            slug = base
            counter = 1
            while VendorProfile.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def is_approved(self):
        return self.approval_status == self.ApprovalStatus.APPROVED

    @property
    def location_label(self):
        return f"{self.district}, {self.state}"

    @property
    def valid_orders_count(self):
        return self.vendor_orders.exclude(status__in=["cancelled", "rto"]).count()

    @property
    def free_orders_remaining(self):
        return max(self.free_commission_orders_limit - self.valid_orders_count, 0)

    @property
    def is_in_zero_commission_promo(self):
        return self.valid_orders_count < self.free_commission_orders_limit

    @property
    def effective_commission_rate(self):
        """0% for the first N valid orders (default 100), then standard commission_percent."""
        if self.is_in_zero_commission_promo:
            return Decimal("0.00")
        return self.commission_percent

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
