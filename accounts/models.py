from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator
from django.db import models

indian_pincode_validator = RegexValidator(
    regex=r"^[1-9][0-9]{5}$",
    message="Enter a valid 6-digit Indian pincode.",
)

indian_phone_validator = RegexValidator(
    regex=r"^(\+91[\-\s]?)?[6-9]\d{9}$",
    message="Enter a valid 10-digit Indian mobile number.",
)


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email)
        extra_fields.setdefault("username", email.split("@")[0])
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        VENDOR = "vendor", "Vendor / Farmer"
        ADMIN = "admin", "PureEcoMart Admin"

    email = models.EmailField("email address", unique=True)
    username = models.CharField(max_length=150, blank=True)
    phone = models.CharField(
        max_length=16, blank=True, validators=[indian_phone_validator]
    )
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.CUSTOMER, db_index=True
    )
    is_email_verified = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name"]

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.get_full_name() or self.email} ({self.get_role_display()})"

    @property
    def is_vendor_user(self):
        return self.role == self.Role.VENDOR or hasattr(self, "vendor_profile")

    @property
    def is_ecokart_admin(self):
        return self.is_staff or self.is_superuser or self.role == self.Role.ADMIN

    @property
    def display_name(self):
        full = self.get_full_name().strip()
        return full if full else self.email.split("@")[0].replace(".", " ").title()


INDIAN_STATES = [
    ("Tamil Nadu", "Tamil Nadu"),
    ("Kerala", "Kerala"),
    ("Karnataka", "Karnataka"),
    ("Andhra Pradesh", "Andhra Pradesh"),
    ("Telangana", "Telangana"),
    ("Puducherry", "Puducherry"),
    ("Maharashtra", "Maharashtra"),
    ("Delhi", "Delhi"),
    ("Gujarat", "Gujarat"),
    ("West Bengal", "West Bengal"),
    ("Uttar Pradesh", "Uttar Pradesh"),
    ("Rajasthan", "Rajasthan"),
    ("Punjab", "Punjab"),
    ("Haryana", "Haryana"),
    ("Madhya Pradesh", "Madhya Pradesh"),
    ("Bihar", "Bihar"),
    ("Odisha", "Odisha"),
    ("Assam", "Assam"),
    ("Meghalaya", "Meghalaya"),
    ("Goa", "Goa"),
    ("Jharkhand", "Jharkhand"),
    ("Chhattisgarh", "Chhattisgarh"),
    ("Uttarakhand", "Uttarakhand"),
    ("Himachal Pradesh", "Himachal Pradesh"),
    ("Jammu & Kashmir", "Jammu & Kashmir"),
    ("Tripura", "Tripura"),
    ("Manipur", "Manipur"),
    ("Mizoram", "Mizoram"),
    ("Nagaland", "Nagaland"),
    ("Arunachal Pradesh", "Arunachal Pradesh"),
    ("Sikkim", "Sikkim"),
    ("Ladakh", "Ladakh"),
    ("Chandigarh", "Chandigarh"),
    ("Andaman & Nicobar Islands", "Andaman & Nicobar Islands"),
    ("Dadra & Nagar Haveli and Daman & Diu", "Dadra & Nagar Haveli and Daman & Diu"),
    ("Lakshadweep", "Lakshadweep"),
]


class Address(models.Model):
    class AddressType(models.TextChoices):
        HOME = "home", "Home"
        WORK = "work", "Work / Office"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=16, validators=[indian_phone_validator])
    line1 = models.CharField("House / Street Address", max_length=255)
    line2 = models.CharField("Area / Landmark", max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=80, choices=INDIAN_STATES, default="Tamil Nadu")
    pincode = models.CharField(max_length=6, validators=[indian_pincode_validator])
    address_type = models.CharField(
        max_length=10, choices=AddressType.choices, default=AddressType.HOME
    )
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]
        verbose_name_plural = "Addresses"

    def __str__(self):
        return f"{self.full_name} — {self.city}, {self.state} ({self.pincode})"

    def save(self, *args, **kwargs):
        if self.is_default:
            Address.objects.filter(user=self.user, is_default=True).exclude(
                pk=self.pk
            ).update(is_default=False)
        super().save(*args, **kwargs)
