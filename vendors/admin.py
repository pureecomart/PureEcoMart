from django.contrib import admin
from django.utils import timezone

from .models import VendorProfile


@admin.register(VendorProfile)
class VendorProfileAdmin(admin.ModelAdmin):
    list_display = (
        "business_name",
        "vendor_type",
        "district",
        "state",
        "pincode",
        "organic_cert_type",
        "free_commission_orders_limit",
        "commission_percent",
        "approval_status",
        "is_featured",
        "created_at",
    )
    list_filter = ("approval_status", "vendor_type", "state", "organic_cert_type", "is_featured")
    search_fields = ("business_name", "owner_name", "district", "pincode", "fssai_number", "email")
    actions = ["approve_vendors", "mark_pending", "suspend_vendors"]
    readonly_fields = ("slug", "approved_at", "approved_by", "created_at", "updated_at")

    @admin.action(description="Approve selected vendors / FPOs")
    def approve_vendors(self, request, queryset):
        updated = queryset.update(
            approval_status=VendorProfile.ApprovalStatus.APPROVED,
            approved_at=timezone.now(),
            approved_by=request.user,
            rejection_reason="",
        )
        self.message_user(request, f"{updated} vendor(s) approved and activated.")

    @admin.action(description="Move selected vendors back to Pending")
    def mark_pending(self, request, queryset):
        updated = queryset.update(approval_status=VendorProfile.ApprovalStatus.PENDING)
        self.message_user(request, f"{updated} vendor(s) set to Pending verification.")

    @admin.action(description="Suspend selected vendors")
    def suspend_vendors(self, request, queryset):
        updated = queryset.update(approval_status=VendorProfile.ApprovalStatus.SUSPENDED)
        self.message_user(request, f"{updated} vendor(s) suspended.")
