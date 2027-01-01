from django import forms
from django.contrib.auth.forms import UserCreationForm

from accounts.models import User
from catalog.models import Product, ProductImage

from .models import VendorProfile


class VendorOnboardingAccountForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Login Email")
    phone = forms.CharField(max_length=16, required=True, label="Mobile Number")
    first_name = forms.CharField(max_length=80, required=True, label="Full Name")

    class Meta:
        model = User
        fields = ("first_name", "email", "phone", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered. Please log in first.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        parts = self.cleaned_data["first_name"].strip().split(" ", 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.email = self.cleaned_data["email"].lower().strip()
        user.username = user.email.split("@")[0]
        user.phone = self.cleaned_data["phone"].strip()
        user.role = User.Role.VENDOR
        if commit:
            user.save()
        return user


class VendorOnboardingForm(forms.ModelForm):
    class Meta:
        model = VendorProfile
        fields = (
            "business_name",
            "vendor_type",
            "owner_name",
            "phone",
            "email",
            "farmers_count",
            "story",
            "pickup_address",
            "district",
            "state",
            "pincode",
            "fssai_number",
            "gst_number",
            "organic_cert_type",
            "organic_cert_number",
            "cert_document",
            "fssai_document",
            "bank_account_holder",
            "bank_account_no",
            "bank_ifsc",
            "upi_id",
        )
        widgets = {
            "story": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Tell shoppers about your farm, harvest method, and why your produce is 100% chemical-free.",
                }
            ),
            "pickup_address": forms.TextInput(
                attrs={"placeholder": "Packhouse / farm pickup street address for PureEcoMart courier"}
            ),
            "pincode": forms.TextInput(attrs={"maxlength": "6", "placeholder": "e.g. 642001"}),
        }


class VendorProductForm(forms.ModelForm):
    primary_image = forms.ImageField(
        required=False,
        label="Product Photo",
        help_text="Clear square photo of your product (JPG/PNG/WebP).",
    )

    class Meta:
        model = Product
        fields = (
            "category",
            "name",
            "unit_label",
            "weight_grams",
            "mrp",
            "selling_price",
            "stock_qty",
            "short_description",
            "description",
            "benefits",
            "origin_region",
            "origin_state",
            "farmer_or_fpo_name",
            "sourcing_type",
            "cert_badge",
            "fssai_license",
            "batch_number",
            "manufactured_date",
            "expiry_date",
            "shelf_life_months",
            "storage_instructions",
            "is_fragile",
        )
        widgets = {
            "short_description": forms.TextInput(
                attrs={"placeholder": "One-line summary shown on listing cards"}
            ),
            "description": forms.Textarea(attrs={"rows": 4}),
            "benefits": forms.Textarea(
                attrs={"rows": 3, "placeholder": "One key benefit per line"}
            ),
            "manufactured_date": forms.DateInput(attrs={"type": "date"}),
            "expiry_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        mrp = cleaned.get("mrp")
        price = cleaned.get("selling_price")
        mfg = cleaned.get("manufactured_date")
        exp = cleaned.get("expiry_date")
        if mrp is not None and price is not None and price > mrp:
            self.add_error("selling_price", "Selling price cannot exceed MRP.")
        if mfg and exp and exp <= mfg:
            self.add_error("expiry_date", "Expiry / Best-before date must be after Mfg date.")
        return cleaned

    def save_with_image(self, vendor, instance=None):
        product = super().save(commit=False)
        product.vendor = vendor
        # Strict PureEcoMart Quality Gate: every new/vendor-created listing requires Admin approval
        if instance is None or not instance.pk:
            product.approval_status = Product.ApprovalStatus.PENDING
            product.is_active = True
        product.save()
        img = self.cleaned_data.get("primary_image")
        if img:
            ProductImage.objects.filter(product=product, is_primary=True).update(
                is_primary=False
            )
            ProductImage.objects.create(
                product=product,
                image=img,
                alt_text=product.name,
                is_primary=True,
                display_order=0,
            )
        return product
