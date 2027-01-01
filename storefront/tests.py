from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from storefront.models import NewsletterSubscriber, ProjectShare


class PublicRouteTests(TestCase):
    def test_public_storefront_pages_return_200(self):
        for name in ("home", "shop", "offers", "farmers", "about"):
            with self.subTest(name=name):
                response = self.client.get(reverse(f"storefront:{name}"))
                self.assertEqual(response.status_code, 200)

    def test_guest_review_submission_requires_login(self):
        response = self.client.post("/product/example/review/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_invalid_pincode_returns_serviceable_result(self):
        response = self.client.get(reverse("storefront:check_pincode"), {"pincode": "12"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "valid 6-digit")

    def test_newsletter_rejects_invalid_email(self):
        response = self.client.post(
            reverse("storefront:newsletter"),
            {"email": "not-an-email"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(NewsletterSubscriber.objects.exists())

    def test_project_workspace_page_is_available(self):
        response = self.client.get(reverse("storefront:project_workspace"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Create share workspace")

    def test_project_workspace_accepts_file_upload(self):
        upload = SimpleUploadedFile(
            "package.json",
            b'{"name":"pureecomart"}',
            content_type="application/json",
        )
        response = self.client.post(
            reverse("storefront:project_workspace"),
            {
                "title": "PureEcoMart source",
                "message": "Please review this package.",
                "project_files": upload,
            },
        )
        share = ProjectShare.objects.get(title="PureEcoMart source")
        self.assertRedirects(
            response,
            reverse("storefront:project_share", args=[share.public_id]),
            fetch_redirect_response=False,
        )
