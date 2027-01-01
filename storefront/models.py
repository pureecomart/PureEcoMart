from django.db import models
from django.conf import settings
import uuid


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email


def project_upload_path(instance, filename):
    share_id = instance.share.public_id.hex
    return f"project_shares/{share_id}/{filename}"


class ProjectShare(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="project_shares",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=160, default="Untitled project")
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class ProjectFile(models.Model):
    share = models.ForeignKey(
        ProjectShare,
        on_delete=models.CASCADE,
        related_name="files",
    )
    file = models.FileField(upload_to=project_upload_path)
    original_name = models.CharField(max_length=255)
    size_bytes = models.PositiveBigIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["original_name", "id"]

    def __str__(self):
        return self.original_name
