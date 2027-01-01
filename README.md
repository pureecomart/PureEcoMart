# PureEcoMart — Pan-India Direct-from-Farmer Organic Marketplace

A lean, production-minded **multi-vendor e-commerce MVP** built with **Python/Django + Tailwind CSS + HTMX**, dedicated **100% to natural & organic products** sourced directly from farmers and FPOs without dealers.

## Key Features Built
- **Marketplace storefront** (`/`): Hero carousel, category browsing, seasonal offers, community favourites, coupons, farmer highlights, and the PureEcoMart quality comparison.
- **Smart Search & Filters** (`/shop/`): Keyword search, category rail, Origin State filter, Organic Verification badge filter, Price Range, In-Stock toggle, and sorting.
- **Traceability Product Detail Pages** (`/product/<slug>/`): Gallery, MRP vs PureEcoMart price & discount %, **Farmer Origin & Batch Validity Card** (FPO name, District, Batch No., Mfg. Date, Expiry Date, FSSAI), **HTMX Pan-India Pincode & COD Checker**, wishlist, star ratings, and verified buyer reviews.
- **Guest & Logged-in Cart + COD Checkout** (`/orders/cart/`, `/orders/checkout/`): Free shipping meter (₹699+), coupon engine (`PUREFIRST`, `PURETN`, `FREESHIP`), multi-vendor shipment splitting per FPO, **Cash on Delivery (COD) active**, and future-ready payment schema for UPI / Cards / Razorpay.
- **Role-Based Auth** (`/accounts/`): Separate experiences for **Customer**, **Vendor / Farmer**, and **PureEcoMart Admin**.
- **Farmer / FPO Onboarding & Seller Hub** (`/vendor/sell/`, `/vendor/onboarding/`, `/vendor/dashboard/`): Business info, pickup pincode, FSSAI & organic certificate uploads, bank/UPI payout details, product submission (enters pending queue), stock confirmation, and **Mark Ready for Courier Pickup**.
- **PureEcoMart Admin Operations Hub** (`/admin-hub/` + full Django Admin `/admin/`):
  - **Strict Organic Quality Gate:** Approve/reject vendors and products before anything goes live.
  - **Courier & COD Remittance Desk:** Assign **Shiprocket / Delhivery / Blue Dart / DTDC / Xpressbees / Ecom Express / India Post**, enter AWB tracking numbers, advance statuses, mark COD remitted, and settle net farmer payouts after commission & shipping deduction.

## Initial Seeded Farm-Direct Catalog (Internal Reference)
1. Pollachi Marachekku Virgin Coconut Oil (500 ml)
2. Tiruvannamalai Marachekku Groundnut Oil (1 L)
3. Kangeyam Marachekku Sesame Oil / Nallennai (500 ml)
4. Erode GI Organic Turmeric Powder / Manjal (250 g)
5. Kolli Hills Organic Whole Black Pepper (200 g)
6. Organic Sugarcane Jaggery Powder / Naatu Sakkarai (1 kg)
7. Udangudi GI Pure Palm Jaggery / Karupatti (500 g)
8. Nilgiris Organic Tulsi Green Tea (100 g)
9. Sirumalai Wild Forest Hill Honey (500 g)
10. Thanjavur Organic Karuppu Kavuni Black Rice (1 kg)

*(Plus 1 pending FPO & 1 pending Millet product seeded so you can test the Admin Approval Gate immediately.)*

## How to Run Locally (Windows PowerShell)
```powershell
.\.venv\Scripts\python.exe manage.py runserver
```
Then open **http://127.0.0.1:8000/** in your browser!

To re-seed demo data or initialize a fresh DB:
```powershell
.\.venv\Scripts\python.exe manage.py makemigrations
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_ecokart
```

## Demo Accounts (Local Testing Only)
| Role | Email | Password |
| :--- | :--- | :--- |
| **PureEcoMart Admin** | `admin@pureecomart.com` | `PureEco@Admin2026` |
| **Approved Vendor (Pollachi FPO)** | `pollachi@pureecomart.com` | `Vendor@2026` |
| **Pending Vendor (Madurai FPO)** | `madurai.fpo@pureecomart.com` | `Vendor@2026` |
| **Customer** | `priya@example.com` | `Customer@2026` |

## Launch Coupons
- `PUREFIRST` — 10% OFF up to ₹150 (min. ₹399)
- `PURETN` — Flat ₹75 OFF (min. ₹699)
- `FREESHIP` — Free Pan-India courier shipping (min. ₹299)

## Upgrading to Production (Phase 2)
1. **PostgreSQL:** Copy `.env.example` → `.env`, install `psycopg[binary]`, and set `DB_ENGINE=postgresql`.
2. **Online Payments (UPI / Cards / Razorpay):** Fill `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` and wire checkout payment creation into `orders.Order` (`payment_method`, `payment_status`, `payment_gateway_ref`).
3. **Live Courier API (Shiprocket / Delhivery):** Replace the rule-based estimator in `shipping/services.py` with live Shiprocket REST API calls for pincode serviceability, live rates, one-click AWB generation, and webhook tracking updates.

## Media Attribution
Six studio product photos were AI-generated exclusively for PureEcoMart; additional CC/public-domain sample photos are credited in `media/ATTRIBUTION.md`. Replace them with real farmer/packhouse photography before public commercial launch.
