from django.test import TestCase
from django.urls import reverse

from accounts.models import User


class AuthenticationRouteTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="tester@example.com",
            password="StrongPass@2027",
            first_name="Test",
            role=User.Role.CUSTOMER,
        )

    def test_login_rejects_external_next_redirect(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "email": "tester@example.com",
                "password": "StrongPass@2027",
                "next": "//evil.example/phishing",
            },
        )
        self.assertRedirects(response, reverse("storefront:home"), fetch_redirect_response=False)

    def test_login_accepts_internal_next_redirect(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "email": "tester@example.com",
                "password": "StrongPass@2027",
                "next": "/orders/cart/",
            },
        )
        self.assertRedirects(response, "/orders/cart/", fetch_redirect_response=False)
