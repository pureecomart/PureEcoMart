from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from orders.utils import merge_guest_cart_into_user

from .forms import AddressForm, CustomerSignupForm, EmailLoginForm, ProfileUpdateForm
from .models import Address


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user, request.GET.get("next"))

    form = EmailLoginForm(request=request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        old_session_key = request.session.session_key
        user = form.get_user()
        login(request, user)
        if old_session_key:
            merge_guest_cart_into_user(old_session_key, user)
        messages.success(request, f"Welcome back, {user.display_name}!")
        next_url = request.POST.get("next") or request.GET.get("next")
        return _redirect_by_role(user, next_url)

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": request.GET.get("next", "")},
    )


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("storefront:home")

    form = CustomerSignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        old_session_key = request.session.session_key
        user = form.save()
        login(request, user)
        if old_session_key:
            merge_guest_cart_into_user(old_session_key, user)
        messages.success(
            request,
            "Welcome to PureEcoMart! Your account is ready — enjoy pure, direct-from-farmer organics.",
        )
        return redirect(request.POST.get("next") or "storefront:home")

    return render(
        request,
        "accounts/signup.html",
        {"form": form, "next": request.GET.get("next", "")},
    )


def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out safely.")
    return redirect("storefront:home")


@login_required
def profile_view(request):
    form = ProfileUpdateForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated successfully.")
        return redirect("accounts:profile")

    recent_orders = request.user.orders.prefetch_related("vendor_orders").all()[:5]
    wishlist_count = request.user.wishlist_items.count()
    address_count = request.user.addresses.count()
    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "recent_orders": recent_orders,
            "wishlist_count": wishlist_count,
            "address_count": address_count,
        },
    )


@login_required
def address_list_view(request):
    form = AddressForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        addr = form.save(commit=False)
        addr.user = request.user
        if not request.user.addresses.exists():
            addr.is_default = True
        addr.save()
        messages.success(request, "Delivery address saved.")
        next_url = request.POST.get("next")
        return redirect(next_url or "accounts:addresses")

    addresses = request.user.addresses.all()
    return render(
        request,
        "accounts/addresses.html",
        {"addresses": addresses, "form": form, "next": request.GET.get("next", "")},
    )


@login_required
def address_delete_view(request, pk):
    addr = get_object_or_404(Address, pk=pk, user=request.user)
    if request.method == "POST":
        addr.delete()
        messages.info(request, "Address removed.")
    return redirect("accounts:addresses")


@login_required
def address_set_default_view(request, pk):
    addr = get_object_or_404(Address, pk=pk, user=request.user)
    if request.method == "POST":
        addr.is_default = True
        addr.save()
        messages.success(request, "Default delivery address updated.")
    return redirect("accounts:addresses")


def _redirect_by_role(user, next_url=None):
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={},
        require_https=False,
    ):
        return redirect(next_url)
    if user.is_ecokart_admin:
        return redirect("storefront_admin:dashboard")
    if hasattr(user, "vendor_profile"):
        return redirect("vendors:dashboard")
    return redirect("storefront:home")
