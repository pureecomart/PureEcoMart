from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm

from .models import Address, User


class CustomerSignupForm(UserCreationForm):
    first_name = forms.CharField(max_length=80, required=True, label="Full Name")
    phone = forms.CharField(max_length=16, required=True, label="Mobile Number (+91)")
    email = forms.EmailField(required=True, label="Email Address")

    class Meta:
        model = User
        fields = ("first_name", "email", "phone", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        full_name = self.cleaned_data["first_name"].strip()
        parts = full_name.split(" ", 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.email = self.cleaned_data["email"].lower().strip()
        user.username = user.email.split("@")[0]
        user.phone = self.cleaned_data["phone"].strip()
        user.role = User.Role.CUSTOMER
        if commit:
            user.save()
        return user


class EmailLoginForm(forms.Form):
    email = forms.EmailField(label="Email Address")
    password = forms.CharField(widget=forms.PasswordInput, label="Password")

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email", "").lower().strip()
        password = cleaned.get("password")
        if email and password:
            user = authenticate(self.request, email=email, password=password)
            if user is None:
                raise forms.ValidationError("Invalid email or password. Please try again.")
            if not user.is_active:
                raise forms.ValidationError("This account has been deactivated.")
            self.user_cache = user
        return cleaned

    def get_user(self):
        return self.user_cache


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = (
            "full_name",
            "phone",
            "line1",
            "line2",
            "city",
            "state",
            "pincode",
            "address_type",
            "is_default",
        )
        widgets = {
            "line1": forms.TextInput(attrs={"placeholder": "Door no., street, building"}),
            "line2": forms.TextInput(attrs={"placeholder": "Area, colony, landmark (optional)"}),
            "pincode": forms.TextInput(attrs={"placeholder": "e.g. 600001", "maxlength": "6"}),
            "phone": forms.TextInput(attrs={"placeholder": "10-digit mobile number"}),
        }


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "phone")
