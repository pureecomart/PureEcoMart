from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from catalog.models import Category, Product
from orders.models import Cart
from vendors.models import VendorProfile


class CartRouteTests(TestCase):
    def setUp(self):
        self.vendor_user = User.objects.create_user(
            email="vendor@example.com",
            password="StrongPass@2027",
            role=User.Role.VENDOR,
        )
        self.vendor = VendorProfile.objects.create(
            user=self.vendor_user,
            business_name="Test Farm",
            vendor_type=VendorProfile.VendorType.FARMER,
            owner_name="Test Owner",
            phone="9840000001",
            email="vendor@example.com",
            pickup_address="Test Farm Road",
            district="Erode",
            state="Tamil Nadu",
            pincode="638001",
            approval_status=VendorProfile.ApprovalStatus.APPROVED,
        )
        self.category = Category.objects.create(name="Test Produce", slug="test-produce")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Test Turmeric",
            slug="test-turmeric",
            sku="TEST-001",
            short_description="Test organic turmeric",
            description="Test description",
            mrp=Decimal("300.00"),
            selling_price=Decimal("250.00"),
            stock_qty=5,
            unit_label="250 g",
            weight_grams=300,
            origin_region="Erode",
            origin_state="Tamil Nadu",
            farmer_or_fpo_name="Test Farm",
            approval_status=Product.ApprovalStatus.APPROVED,
            is_active=True,
        )

    def test_cart_page_is_available_to_guest(self):
        response = self.client.get(reverse("orders:cart"))
        self.assertEqual(response.status_code, 200)

    def test_guest_can_add_product_to_cart(self):
        response = self.client.post(
            reverse("orders:cart_add", args=[self.product.pk]),
            {"quantity": "2"},
        )
        self.assertEqual(response.status_code, 302)
        cart = Cart.objects.get(session_key=self.client.session.session_key)
        self.assertEqual(cart.total_items, 2)

    def test_checkout_requires_login(self):
        response = self.client.get(reverse("orders:checkout"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])
