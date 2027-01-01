"""
PureEcoMart Courier & Pan-India Pincode Serviceability Engine.

Phase 1 (Launch): Rule-based Indian pincode estimator + manual Shiprocket/Delhivery AWB entry.
Phase 2 (Scale):  Swap the estimator & booking stubs with live Shiprocket / Delhivery REST APIs
                  using SHIPROCKET_EMAIL / SHIPROCKET_PASSWORD from .env.
"""
import re
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

COURIER_PARTNERS = [
    ("shiprocket_auto", "Shiprocket (Best Courier Auto-Select)"),
    ("delhivery", "Delhivery Surface / Air"),
    ("bluedart", "Blue Dart Express"),
    ("dtdc", "DTDC Courier"),
    ("xpressbees", "Xpressbees"),
    ("ecom_express", "Ecom Express"),
    ("india_post", "India Post Speed Parcel"),
]

# First-digit Indian postal zone mapping for realistic ETA estimates from Tamil Nadu hubs
ZONE_ETA_MAP = {
    "6": ("Tamil Nadu / Kerala / Puducherry", 2, 4, "Blue Dart / Delhivery / DTDC"),
    "5": ("Karnataka / AP / Telangana", 3, 5, "Delhivery / Xpressbees"),
    "4": ("Maharashtra / Goa / MP / Chhattisgarh", 4, 6, "Delhivery / Shiprocket Air"),
    "3": ("Gujarat / Rajasthan", 4, 7, "Delhivery / Blue Dart"),
    "1": ("Delhi NCR / Punjab / Haryana / HP / J&K", 4, 7, "Blue Dart / Delhivery Air"),
    "2": ("Uttar Pradesh / Uttarakhand", 5, 7, "Delhivery / Ecom Express"),
    "7": ("West Bengal / Odisha / North-East", 5, 8, "Delhivery / India Post"),
    "8": ("Bihar / Jharkhand", 5, 8, "Delhivery / Ecom Express"),
    "9": ("Army Postal Service (APS)", 6, 10, "India Post Speed Parcel"),
}


def check_pincode_serviceability(pincode: str) -> dict:
    """Validate an Indian 6-digit pincode and return COD + ETA estimates."""
    pin = (pincode or "").strip()
    if not re.match(r"^[1-9][0-9]{5}$", pin):
        return {
            "serviceable": False,
            "pincode": pin,
            "message": "Please enter a valid 6-digit Indian pincode (e.g. 600001, 560001, 110001).",
        }

    region, min_days, max_days, partners = ZONE_ETA_MAP.get(
        pin[0], ("Pan-India Zone", 4, 7, "Shiprocket Multi-Courier")
    )
    today = timezone.localdate()
    eta_start = today + timedelta(days=min_days)
    eta_end = today + timedelta(days=max_days)

    return {
        "serviceable": True,
        "pincode": pin,
        "zone": region,
        "cod_available": True,
        "min_days": min_days,
        "max_days": max_days,
        "eta_label": f"{eta_start.strftime('%d %b')} – {eta_end.strftime('%d %b')}",
        "recommended_couriers": partners,
        "free_shipping_above": int(settings.ECOKART_FREE_SHIPPING_THRESHOLD),
        "flat_fee": int(settings.ECOKART_FLAT_SHIPPING_FEE),
        "message": (
            f"COD available to {pin} ({region}). "
            f"Est. PureEcoMart delivery: {eta_start.strftime('%d %b')} – {eta_end.strftime('%d %b')} "
            f"via {partners}."
        ),
    }


def estimate_delivery_date(pincode: str):
    info = check_pincode_serviceability(pincode)
    days = info.get("max_days", 6)
    return timezone.localdate() + timedelta(days=days)


def build_tracking_url(courier_partner: str, awb_number: str) -> str:
    awb = (awb_number or "").strip()
    if not awb:
        return ""
    urls = {
        "shiprocket_auto": f"https://shiprocket.co/tracking/{awb}",
        "delhivery": f"https://www.delhivery.com/track/package/{awb}",
        "bluedart": f"https://www.bluedart.com/tracking?trackFor=0&trackNo={awb}",
        "dtdc": f"https://www.dtdc.in/tracking.asp?strCnno={awb}",
        "xpressbees": f"https://www.xpressbees.com/shipment/tracking?awbNo={awb}",
        "ecom_express": f"https://ecomexpress.in/tracking/?awb_field={awb}",
        "india_post": "https://www.indiapost.gov.in/_layouts/15/dop.portal.tracking/trackconsignment.aspx",
    }
    return urls.get(courier_partner, f"https://shiprocket.co/tracking/{awb}")
