from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "PureEcoMart Marketplace Administration"
admin.site.site_title = "PureEcoMart Admin"
admin.site.index_title = "Organic Quality Gate, Vendors, Orders & Pan-India Couriers"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("vendor/", include("vendors.urls")),
    path("orders/", include("orders.urls")),
    path("admin-hub/", include("storefront.admin_urls")),
    path("", include("storefront.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
