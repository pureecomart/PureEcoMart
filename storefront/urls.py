from django.urls import path

from . import views

app_name = "storefront"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("shop/", views.shop_view, name="shop"),
    path("category/<slug:slug>/", views.shop_view, name="category"),
    path("offers/", views.offers_view, name="offers"),
    path("product/<slug:slug>/", views.product_detail_view, name="product_detail"),
    path("product/<slug:slug>/review/", views.add_review_view, name="add_review"),
    path("wishlist/", views.wishlist_view, name="wishlist"),
    path("wishlist/toggle/<int:product_id>/", views.wishlist_toggle_view, name="wishlist_toggle"),
    path("check-pincode/", views.check_pincode_view, name="check_pincode"),
    path("farmers/", views.farmers_view, name="farmers"),
    path("our-story/", views.about_view, name="about"),
    path("newsletter/", views.newsletter_view, name="newsletter"),
    path("workspace/", views.project_workspace_view, name="project_workspace"),
    path("workspace/<uuid:public_id>/", views.project_share_view, name="project_share"),
    path(
        "workspace/<uuid:public_id>/download/<int:file_id>/",
        views.project_file_download_view,
        name="project_file_download",
    ),
]
