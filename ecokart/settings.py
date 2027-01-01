"""
Django settings for EcoKart — Pan-India 100% Natural & Organic Multi-Vendor Marketplace.

Uses SQLite locally for zero-friction development and supports switching cleanly
to PostgreSQL in production via environment variables (.env).
"""
import os
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "django-insecure-ecokart-local-dev-key-change-before-production-2026",
)
DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() in ("1", "true", "yes", "on")

ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv(
        "DJANGO_ALLOWED_HOSTS", "pureecomart.com,www.pureecomart.com,127.0.0.1,localhost"
    ).split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # EcoKart local apps
    "accounts",
    "vendors",
    "catalog",
    "orders",
    "shipping",
    "storefront",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "ecokart.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "storefront.context_processors.marketplace_context",
            ],
        },
    },
]

WSGI_APPLICATION = "ecokart.wsgi.application"
ASGI_APPLICATION = "ecokart.asgi.application"

# Database: SQLite for local dev, PostgreSQL ready via DB_ENGINE=postgresql
DB_ENGINE = os.getenv("DB_ENGINE", "sqlite").lower()
if DB_ENGINE == "postgresql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "ecokart"),
            "USER": os.getenv("DB_USER", "ecokart_user"),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "127.0.0.1"),
            "PORT": os.getenv("DB_PORT", "5432"),
            "CONN_MAX_AGE": 60,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 6}},
]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "storefront:home"
LOGOUT_REDIRECT_URL = "storefront:home"

LANGUAGE_CODE = "en-in"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Email backend (console for local dev; switch to SMTP in production)
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)

# PureEcoMart Marketplace Rules (www.pureecomart.com)
ECOKART_SITE_NAME = "PureEcoMart"
ECOKART_DOMAIN = "www.pureecomart.com"
ECOKART_TAGLINE = "Pure Organic. Direct from Farmers."
ECOKART_SUPPORT_EMAIL = "support@pureecomart.com"
ECOKART_SUPPORT_PHONE = "+91 98400 00108"
ECOKART_CURRENCY_SYMBOL = "₹"
ECOKART_FREE_COMMISSION_ORDERS_LIMIT = int(
    os.getenv("PUREECOMART_FREE_COMMISSION_ORDERS_LIMIT", "100")
)
ECOKART_DEFAULT_COMMISSION_PERCENT = Decimal(
    os.getenv("ECOKART_DEFAULT_COMMISSION_PERCENT", "12.0")
)
ECOKART_FREE_SHIPPING_THRESHOLD = Decimal(
    os.getenv("ECOKART_FREE_SHIPPING_THRESHOLD", "699")
)
ECOKART_FLAT_SHIPPING_FEE = Decimal(os.getenv("ECOKART_FLAT_SHIPPING_FEE", "49"))
ECOKART_COD_FEE = Decimal("0")  # Free COD during startup launch

# Phase 2 placeholders (kept cleanly configurable)
RAZORPAY_ENABLED = os.getenv("RAZORPAY_ENABLED", "False").lower() == "true"
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")

SHIPROCKET_ENABLED = os.getenv("SHIPROCKET_ENABLED", "False").lower() == "true"
SHIPROCKET_EMAIL = os.getenv("SHIPROCKET_EMAIL", "")
SHIPROCKET_PASSWORD = os.getenv("SHIPROCKET_PASSWORD", "")

# Security headers when running in production (DEBUG=False)
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

# Friendly Django message tags
from django.contrib.messages import constants as messages

MESSAGE_TAGS = {
    messages.DEBUG: "info",
    messages.INFO: "info",
    messages.SUCCESS: "success",
    messages.WARNING: "warning",
    messages.ERROR: "error",
}
