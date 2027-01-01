"""
Idempotent seed command for PureEcoMart — loads authentic Tamil Nadu farm-direct
categories, FPO vendors, 10 live organic products (+ 1 pending for Quality Gate demo),
2 hero banners, 3 launch coupons, verified reviews, and 2 sample COD multi-vendor orders.
"""
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Address, User
from catalog.models import Banner, Category, Coupon, Product, ProductImage, ProductReview
from orders.models import Order, OrderItem, OrderTimelineEvent, VendorOrder
from shipping.services import build_tracking_url
from vendors.models import VendorProfile


class Command(BaseCommand):
    help = "Seed PureEcoMart with Tamil Nadu direct-farmer organic catalog, FPOs, offers & sample orders."

    def handle(self, *args, **options):
        today = timezone.localdate()
        now = timezone.now()

        # 1. Users
        admin, _ = User.objects.get_or_create(
            email="admin@pureecomart.com",
            defaults={
                "first_name": "PureEcoMart",
                "last_name": "Admin",
                "username": "pureecomartadmin",
                "phone": "9840000108",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "is_email_verified": True,
            },
        )
        admin.set_password("PureEco@Admin2026")
        admin.save()

        customer, _ = User.objects.get_or_create(
            email="priya@example.com",
            defaults={
                "first_name": "Priya",
                "last_name": "Sundaram",
                "username": "priya",
                "phone": "9840112233",
                "role": User.Role.CUSTOMER,
                "is_email_verified": True,
            },
        )
        customer.set_password("Customer@2026")
        customer.save()

        customer2, _ = User.objects.get_or_create(
            email="arjun@example.com",
            defaults={
                "first_name": "Arjun",
                "last_name": "Nair",
                "username": "arjun",
                "phone": "9840223344",
                "role": User.Role.CUSTOMER,
                "is_email_verified": True,
            },
        )
        customer2.set_password("Customer@2026")
        customer2.save()

        Address.objects.get_or_create(
            user=customer,
            pincode="600040",
            defaults={
                "full_name": "Priya Sundaram",
                "phone": "9840112233",
                "line1": "24, 6th Cross Street, Anna Nagar",
                "line2": "Near Tower Park",
                "city": "Chennai",
                "state": "Tamil Nadu",
                "address_type": Address.AddressType.HOME,
                "is_default": True,
            },
        )

        # 2. Vendors / Tamil Nadu FPO Collectives (4 Approved + 1 Pending for Quality Gate test)
        vendor_specs = [
            {
                "email": "pollachi@pureecomart.com",
                "first_name": "Karthikeyan",
                "last_name": "M",
                "business_name": "Pollachi Harvest Producers FPC",
                "vendor_type": VendorProfile.VendorType.FPC,
                "owner_name": "Karthikeyan Murugan",
                "phone": "9842201122",
                "farmers_count": 145,
                "story": (
                    "Farmer-owned producer company in the Western Ghats foothills of Pollachi. "
                    "We cold-press sun-dried native coconuts, Tiruvannamalai groundnuts, and "
                    "Kangeyam sesame seeds slowly in traditional Vagai wood chekkus with zero heat or chemicals."
                ),
                "pickup_address": "18/4 Anaimalai Road, Oil Press Cluster",
                "district": "Pollachi, Coimbatore",
                "state": "Tamil Nadu",
                "pincode": "642001",
                "fssai_number": "12424008001245",
                "organic_cert_type": VendorProfile.OrganicCertType.JAIVIK_BHARAT,
                "organic_cert_number": "JB-TN-2026-4410",
                "approval_status": VendorProfile.ApprovalStatus.APPROVED,
                "is_featured": True,
                "commission_percent": Decimal("12.00"),
            },
            {
                "email": "erode@pureecomart.com",
                "first_name": "Senthil",
                "last_name": "Kumar",
                "business_name": "Erode Manjal & Heritage Grain FPO",
                "vendor_type": VendorProfile.VendorType.FPO,
                "owner_name": "Senthil Kumar R",
                "phone": "9842703344",
                "farmers_count": 210,
                "story": (
                    "Direct collective of Cauvery-belt smallholders growing GI-tagged Erode turmeric, "
                    "chemical-free sugarcane jaggery powder, and Thanjavur heirloom Karuppu Kavuni black rice "
                    "without synthetic fertilizers or polishers."
                ),
                "pickup_address": "72 Bhavani Main Road, Turmeric Yard",
                "district": "Erode",
                "state": "Tamil Nadu",
                "pincode": "638001",
                "fssai_number": "12424012005589",
                "organic_cert_type": VendorProfile.OrganicCertType.NPOP,
                "organic_cert_number": "NPOP-TN-8821",
                "approval_status": VendorProfile.ApprovalStatus.APPROVED,
                "is_featured": True,
                "commission_percent": Decimal("12.00"),
            },
            {
                "email": "udangudi@pureecomart.com",
                "first_name": "Muthammal",
                "last_name": "S",
                "business_name": "Thoothukudi Palmyra Climbers Collective",
                "vendor_type": VendorProfile.VendorType.COOP,
                "owner_name": "Muthammal Selvam",
                "phone": "9443105566",
                "farmers_count": 95,
                "story": (
                    "Traditional palmyra tree climbers across Udangudi in Thoothukudi district. "
                    "Fresh morning palm neera (pathaneer) is boiled in iron pans over palm-leaf embers "
                    "to make pure GI-tagged Udangudi Karupatti — zero white sugar, zero lime excess."
                ),
                "pickup_address": "5 Tiruchendur Road, Palmyra Society",
                "district": "Udangudi, Thoothukudi",
                "state": "Tamil Nadu",
                "pincode": "628203",
                "fssai_number": "12424022003190",
                "organic_cert_type": VendorProfile.OrganicCertType.PGS_INDIA,
                "organic_cert_number": "PGS-TN-TUT-119",
                "approval_status": VendorProfile.ApprovalStatus.APPROVED,
                "is_featured": True,
                "commission_percent": Decimal("10.00"),
            },
            {
                "email": "nilgiris@pureecomart.com",
                "first_name": "Meenakshi",
                "last_name": "G",
                "business_name": "Nilgiris & Hills Forest Collective",
                "vendor_type": VendorProfile.VendorType.COOP,
                "owner_name": "Meenakshi Govindan",
                "phone": "9442307788",
                "farmers_count": 120,
                "story": (
                    "High-altitude organic growers and tribal forest-produce gatherers spanning Coonoor, "
                    "Kolli Hills, and Sirumalai. Every jar of wild honey, peppercorn, and whole-leaf "
                    "tulsi green tea is hand-harvested in small seasonal batches."
                ),
                "pickup_address": "14 Kotagiri Ghat Road, Coonoor",
                "district": "Nilgiris",
                "state": "Tamil Nadu",
                "pincode": "643101",
                "fssai_number": "12424019008941",
                "organic_cert_type": VendorProfile.OrganicCertType.LAB_TESTED,
                "organic_cert_number": "LAB-SGS-NLG-2026-07",
                "approval_status": VendorProfile.ApprovalStatus.APPROVED,
                "is_featured": True,
                "commission_percent": Decimal("12.00"),
            },
            # Pending vendor so Admin Quality Gate can be demoed right away!
            {
                "email": "madurai.fpo@pureecomart.com",
                "first_name": "Vignesh",
                "last_name": "P",
                "business_name": "Madurai Dryland Millet Farmers FPO",
                "vendor_type": VendorProfile.VendorType.FPO,
                "owner_name": "Vignesh Pandian",
                "phone": "9443509988",
                "farmers_count": 64,
                "story": "Rain-fed unpolished thinai, kodo, and ragi millet growers from Usilampatti seeking organic verification on PureEcoMart.",
                "pickup_address": "29 Theni Highway, Usilampatti",
                "district": "Madurai",
                "state": "Tamil Nadu",
                "pincode": "625532",
                "fssai_number": "22425015004422",
                "organic_cert_type": VendorProfile.OrganicCertType.PENDING_DOCS,
                "organic_cert_number": "",
                "approval_status": VendorProfile.ApprovalStatus.PENDING,
                "is_featured": False,
                "commission_percent": Decimal("12.00"),
            },
        ]

        vendors = {}
        for spec in vendor_specs:
            u, _ = User.objects.get_or_create(
                email=spec["email"],
                defaults={
                    "first_name": spec["first_name"],
                    "last_name": spec["last_name"],
                    "username": spec["email"].split("@")[0],
                    "phone": spec["phone"],
                    "role": User.Role.VENDOR,
                    "is_email_verified": True,
                },
            )
            u.set_password("Vendor@2026")
            u.save()

            vp, _ = VendorProfile.objects.update_or_create(
                user=u,
                defaults={
                    "business_name": spec["business_name"],
                    "vendor_type": spec["vendor_type"],
                    "owner_name": spec["owner_name"],
                    "phone": spec["phone"],
                    "email": spec["email"],
                    "farmers_count": spec["farmers_count"],
                    "story": spec["story"],
                    "pickup_address": spec["pickup_address"],
                    "district": spec["district"],
                    "state": spec["state"],
                    "pincode": spec["pincode"],
                    "fssai_number": spec["fssai_number"],
                    "organic_cert_type": spec["organic_cert_type"],
                    "organic_cert_number": spec["organic_cert_number"],
                    "approval_status": spec["approval_status"],
                    "approved_at": now if spec["approval_status"] == VendorProfile.ApprovalStatus.APPROVED else None,
                    "approved_by": admin if spec["approval_status"] == VendorProfile.ApprovalStatus.APPROVED else None,
                    "is_featured": spec["is_featured"],
                    "commission_percent": spec["commission_percent"],
                    "upi_id": f"{spec['email'].split('@')[0]}@upi",
                },
            )
            vendors[spec["email"]] = vp

        # 3. Categories
        cat_specs = [
            ("Wood-Pressed Oils", "wood-pressed-oils", "droplet", "Traditional Marachekku cold-pressed coconut, groundnut & sesame oils.", 1),
            ("Spices & Herbs", "spices-herbs", "flame", "Sun-dried GI Erode turmeric and aromatic hill-grown black peppercorns.", 2),
            ("Natural Sweeteners", "natural-sweeteners", "sparkles", "Pure Udangudi Karupatti palm jaggery and chemical-free sugarcane naatu sakkarai.", 3),
            ("Beverages & Teas", "beverages-teas", "cup", "Single-estate Nilgiris whole-leaf green tea blended with fresh organic tulsi.", 4),
            ("Honey & Superfoods", "honey-superfoods", "honey", "Unheated wild forest hill honey collected sustainably by tribal cooperatives.", 5),
            ("Heritage Grains", "heritage-grains", "wheat", "Unpolished traditional Tamil Nadu rice varieties rich in natural anthocyanins.", 6),
        ]
        cats = {}
        for name, slug, icon, desc, order in cat_specs:
            c, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "icon_name": icon,
                    "description": desc,
                    "display_order": order,
                    "is_active": True,
                },
            )
            cats[slug] = c

        # 4. Hero Banners
        banner_specs = [
            {
                "title": "Pure Organic Harvests, Direct from Farmers.",
                "subtitle": "Skip commercial adulteration. Shop wood-pressed Marachekku oils, GI Udangudi Karupatti, Erode turmeric, hill honey & black rice — zero dealers, Cash on Delivery Pan-India.",
                "badge_text": "100% Natural & Organic Only",
                "cta_text": "Shop Farm-Direct",
                "cta_url": "/shop/",
                "image": "banners/hero_organic.jpg",
                "display_order": 1,
            },
            {
                "title": "From Tamil Nadu's Hills & Plains to Your Kitchen.",
                "subtitle": "Every batch carries its harvest date, expiry validity, and verified FPO origin. PureEcoMart handles safe Pan-India courier delivery straight from the farm gate.",
                "badge_text": "Nilgiris • Pollachi • Erode • Udangudi",
                "cta_text": "Meet Our Farmers",
                "cta_url": "/farmers/",
                "image": "banners/hero_farmers.jpg",
                "display_order": 2,
            },
        ]
        for b in banner_specs:
            img_path = b["image"] if (Path(settings.MEDIA_ROOT) / b["image"]).exists() else None
            Banner.objects.update_or_create(
                title=b["title"],
                defaults={
                    "subtitle": b["subtitle"],
                    "badge_text": b["badge_text"],
                    "cta_text": b["cta_text"],
                    "cta_url": b["cta_url"],
                    "image": img_path,
                    "display_order": b["display_order"],
                    "is_active": True,
                },
            )

        # 5. The 10 Live Tamil Nadu Farm-Direct Organic Products (+ 1 Pending Product)
        product_specs = [
            {
                "sku": "PEM-OIL-001",
                "vendor": vendors["pollachi@pureecomart.com"],
                "category": cats["wood-pressed-oils"],
                "name": "Pollachi Marachekku Virgin Coconut Oil",
                "unit_label": "500 ml",
                "weight_grams": 560,
                "mrp": Decimal("520.00"),
                "selling_price": Decimal("429.00"),
                "stock_qty": 48,
                "short_description": "Cold wood-pressed from fresh Pollachi coconuts with zero heat, bleaching, or preservatives.",
                "description": "Pressed slowly in traditional Vagai wood chekkus (Marachekku) within 24 hours of splitting sun-matured Pollachi coconuts. Retains rich natural aroma, lauric acid, and antioxidants ideal for everyday South Indian cooking, baking, oil pulling, and gentle baby/skin care.",
                "benefits": "Zero refining, bleaching, or mineral oil\nNaturally rich in MCTs & lauric acid\nSingle-origin Pollachi coconut groves\nDouble-sealed food-grade packaging for leak-free courier transit",
                "origin_region": "Pollachi, Tamil Nadu",
                "farmer_or_fpo_name": "Pollachi Harvest Producers FPC",
                "sourcing_type": Product.SourcingType.FPO_DIRECT,
                "cert_badge": Product.CertBadge.JAIVIK_BHARAT,
                "batch_number": "POL-VCO-2611A",
                "mfg_days_ago": 24,
                "shelf_life_months": 12,
                "is_fragile": True,
                "is_featured": True,
                "is_bestseller": True,
                "is_deal_of_the_day": True,
                "image": "products/coconut_oil.jpg",
            },
            {
                "sku": "PEM-OIL-002",
                "vendor": vendors["pollachi@pureecomart.com"],
                "category": cats["wood-pressed-oils"],
                "name": "Tiruvannamalai Marachekku Groundnut Oil",
                "unit_label": "1 L",
                "weight_grams": 1080,
                "mrp": Decimal("540.00"),
                "selling_price": Decimal("439.00"),
                "stock_qty": 40,
                "short_description": "Unrefined wood-pressed peanut oil with a sweet nutty aroma and high natural smoke point.",
                "description": "Sourced directly from rain-fed groundnut farms in Tiruvannamalai and cold-pressed in wood chekkus without hexane or chemical solvents. Naturally filtered by sunlight settling — perfect for deep frying, tadka, and wholesome daily family meals.",
                "benefits": "100% hexane-free unrefined cooking oil\nHigh smoke point suited to Indian cooking\nNaturally settled — zero chemical filtration\nRich in MUFA & natural vitamin E",
                "origin_region": "Tiruvannamalai, Tamil Nadu",
                "farmer_or_fpo_name": "Pollachi Harvest Producers FPC",
                "sourcing_type": Product.SourcingType.FPO_DIRECT,
                "cert_badge": Product.CertBadge.JAIVIK_BHARAT,
                "batch_number": "TVM-GNO-2611B",
                "mfg_days_ago": 18,
                "shelf_life_months": 10,
                "is_fragile": True,
                "is_featured": True,
                "is_bestseller": False,
                "is_deal_of_the_day": False,
                "image": "products/groundnut_oil.jpg",
            },
            {
                "sku": "PEM-OIL-003",
                "vendor": vendors["pollachi@pureecomart.com"],
                "category": cats["wood-pressed-oils"],
                "name": "Kangeyam Marachekku Sesame Oil (Nallennai)",
                "unit_label": "500 ml",
                "weight_grams": 560,
                "mrp": Decimal("425.00"),
                "selling_price": Decimal("349.00"),
                "stock_qty": 36,
                "short_description": "Traditional gingelly oil pressed with a touch of pure palm jaggery in Vagai wood chekku.",
                "description": "Crafted from sun-dried Kangeyam & Karur native sesame seeds blended traditionally with organic palm jaggery during wood pressing to absorb excess heat and lock in earthy aroma. Essential for idli milagai podi, pickles, vatha kuzhambu, and weekly oil baths.",
                "benefits": "Pressed traditionally with pure palm jaggery\nNo added paraffin, argemone, or refined oils\nNaturally rich in sesamol antioxidants\nAuthentic Tamil Nadu Nallennai flavor",
                "origin_region": "Kangeyam & Karur, Tamil Nadu",
                "farmer_or_fpo_name": "Pollachi Harvest Producers FPC",
                "sourcing_type": Product.SourcingType.FPO_DIRECT,
                "cert_badge": Product.CertBadge.LAB_TESTED,
                "batch_number": "KGM-SES-2612A",
                "mfg_days_ago": 14,
                "shelf_life_months": 12,
                "is_fragile": True,
                "is_featured": True,
                "is_bestseller": True,
                "is_deal_of_the_day": False,
                "image": "products/sesame_oil.jpg",
            },
            {
                "sku": "PEM-SPC-004",
                "vendor": vendors["erode@pureecomart.com"],
                "category": cats["spices-herbs"],
                "name": "Erode GI Organic Turmeric Powder (Manjal)",
                "unit_label": "250 g",
                "weight_grams": 290,
                "mrp": Decimal("299.00"),
                "selling_price": Decimal("229.00"),
                "stock_qty": 85,
                "short_description": "Vibrant, high-aroma GI-tagged Erode finger turmeric ground fresh in cool-mill stone grinders.",
                "description": "Harvested directly by Erode smallholder farmers in the fertile Cauvery basin. Steam-cured naturally, sun-dried on clean yards, and milled slowly without artificial yellow dye or starch fillers. Warm earthy fragrance with strong natural curcumin content.",
                "benefits": "Authentic GI-tagged Erode Manjal origin\nZero artificial lead chromate or fillers\nNaturally sun-dried & fresh-ground small batch\nIdeal for cooking, immunity golden milk & skincare",
                "origin_region": "Erode, Tamil Nadu",
                "farmer_or_fpo_name": "Erode Manjal & Heritage Grain FPO",
                "sourcing_type": Product.SourcingType.FPO_DIRECT,
                "cert_badge": Product.CertBadge.NPOP,
                "batch_number": "ERD-TRM-2611C",
                "mfg_days_ago": 28,
                "shelf_life_months": 18,
                "is_fragile": False,
                "is_featured": True,
                "is_bestseller": True,
                "is_deal_of_the_day": True,
                "image": "products/turmeric_powder.jpg",
            },
            {
                "sku": "PEM-SPC-005",
                "vendor": vendors["nilgiris@pureecomart.com"],
                "category": cats["spices-herbs"],
                "name": "Kolli Hills Organic Whole Black Pepper",
                "unit_label": "200 g",
                "weight_grams": 240,
                "mrp": Decimal("450.00"),
                "selling_price": Decimal("369.00"),
                "stock_qty": 54,
                "short_description": "Bold, high-piperine shade-grown black peppercorns hand-picked from Kolli Hills.",
                "description": "Grown naturally alongside coffee and silver oak shade trees in the mineral-rich slopes of Kolli Hills (Eastern Ghats). Sun-dried intact without chemical polish — intensely pungent aroma perfect for rasam, milagu pongal, soups, and fresh pepper mills.",
                "benefits": "Bold TGSEB-grade natural whole berries\nZero mineral oil coating or papaya-seed mixing\nHigh natural piperine & warm citrusy aroma\nLong 24-month pantry shelf life",
                "origin_region": "Kolli Hills, Namakkal, TN",
                "farmer_or_fpo_name": "Nilgiris & Hills Forest Collective",
                "sourcing_type": Product.SourcingType.TRIBAL_COOP,
                "cert_badge": Product.CertBadge.LAB_TESTED,
                "batch_number": "KLH-PEP-2610A",
                "mfg_days_ago": 42,
                "shelf_life_months": 24,
                "is_fragile": False,
                "is_featured": True,
                "is_bestseller": False,
                "is_deal_of_the_day": False,
                "image": "products/black_pepper.jpg",
            },
            {
                "sku": "PEM-SWT-006",
                "vendor": vendors["erode@pureecomart.com"],
                "category": cats["natural-sweeteners"],
                "name": "Organic Sugarcane Jaggery Powder (Naatu Sakkarai)",
                "unit_label": "1 kg",
                "weight_grams": 1060,
                "mrp": Decimal("260.00"),
                "selling_price": Decimal("199.00"),
                "stock_qty": 90,
                "short_description": "Free-flowing, chemical-free golden sugarcane jaggery powder clarified with natural okra sap.",
                "description": "Made by boiling fresh chemical-free sugarcane juice from Erode & Salem farms in shallow open pans — clarified naturally with vendakkai (okra) stem instead of synthetic hydros bleaching powder. Dissolves smoothly in filter coffee, tea, payasam, and kids' milk.",
                "benefits": "Zero sulphur, hydros, or artificial brown color\nFree-flowing texture replaces refined white sugar\nRetains natural iron, potassium & molasses aroma\nMoisture-sealed zip pouch for clumping protection",
                "origin_region": "Erode & Salem, Tamil Nadu",
                "farmer_or_fpo_name": "Erode Manjal & Heritage Grain FPO",
                "sourcing_type": Product.SourcingType.FPO_DIRECT,
                "cert_badge": Product.CertBadge.NPOP,
                "batch_number": "ERD-JGP-2612A",
                "mfg_days_ago": 15,
                "shelf_life_months": 12,
                "is_fragile": False,
                "is_featured": True,
                "is_bestseller": True,
                "is_deal_of_the_day": False,
                "image": "products/jaggery_powder.jpg",
            },
            {
                "sku": "PEM-SWT-007",
                "vendor": vendors["udangudi@pureecomart.com"],
                "category": cats["natural-sweeteners"],
                "name": "Udangudi GI Pure Palm Jaggery (Karupatti)",
                "unit_label": "500 g",
                "weight_grams": 540,
                "mrp": Decimal("475.00"),
                "selling_price": Decimal("379.00"),
                "stock_qty": 44,
                "short_description": "Authentic GI-tagged dark Udangudi palm jaggery crafted from pure morning palmyra neera.",
                "description": "Sourced directly from traditional palmyra climber families in Udangudi (Thoothukudi) with zero middlemen. Rich smoky sweetness from pure boiled pathaneer with zero white cane sugar adulteration — beloved for Sukku Kaapi, Karupatti halwa, and postpartum nutrition.",
                "benefits": "100% pure palmyra sap — zero sugar adulteration\nGI-tagged Udangudi heritage craftsmanship\nNaturally low glycemic index compared to sugar\nVacuum-packed to stay firm across humid regions",
                "origin_region": "Udangudi, Thoothukudi, TN",
                "farmer_or_fpo_name": "Thoothukudi Palmyra Climbers Collective",
                "sourcing_type": Product.SourcingType.TRIBAL_COOP,
                "cert_badge": Product.CertBadge.PGS_INDIA,
                "batch_number": "UDG-KRP-2611A",
                "mfg_days_ago": 21,
                "shelf_life_months": 12,
                "is_fragile": False,
                "is_featured": True,
                "is_bestseller": True,
                "is_deal_of_the_day": True,
                "image": "products/karupatti.jpg",
            },
            {
                "sku": "PEM-TEA-008",
                "vendor": vendors["nilgiris@pureecomart.com"],
                "category": cats["beverages-teas"],
                "name": "Nilgiris Organic Tulsi Green Tea (Whole Leaf)",
                "unit_label": "100 g",
                "weight_grams": 140,
                "mrp": Decimal("380.00"),
                "selling_price": Decimal("299.00"),
                "stock_qty": 65,
                "short_description": "Fragrant high-altitude Coonoor whole green tea leaves blended with shade-dried Rama & Krishna tulsi.",
                "description": "Picked from misty 6,000-foot small-grower organic estates in the Nilgiris and gently blended with aromatic organic holy basil (tulsi). Yields a soothing pale-gold cup packed with delicate floral notes and natural catechins — zero tea dust, zero artificial flavoring.",
                "benefits": "Whole loose leaves — brews up to 2–3 infusions\nNaturally caffeine-balanced with calming tulsi\nZero tea bags, microplastics, or dust fannings\nFresh airtight pouch with 24-month validity",
                "origin_region": "Coonoor, Nilgiris, TN",
                "farmer_or_fpo_name": "Nilgiris & Hills Forest Collective",
                "sourcing_type": Product.SourcingType.TRIBAL_COOP,
                "cert_badge": Product.CertBadge.LAB_TESTED,
                "batch_number": "NLG-TGT-2611D",
                "mfg_days_ago": 30,
                "shelf_life_months": 24,
                "is_fragile": False,
                "is_featured": True,
                "is_bestseller": False,
                "is_deal_of_the_day": False,
                "image": "products/tulsi_green_tea.jpg",
            },
            {
                "sku": "PEM-HNY-009",
                "vendor": vendors["nilgiris@pureecomart.com"],
                "category": cats["honey-superfoods"],
                "name": "Sirumalai Wild Forest Hill Honey",
                "unit_label": "500 g",
                "weight_grams": 720,
                "mrp": Decimal("599.00"),
                "selling_price": Decimal("489.00"),
                "stock_qty": 32,
                "short_description": "Raw, unheated multifloral rock-bee honey gathered sustainably from Sirumalai & Kolli forests.",
                "description": "Harvested cleanly by experienced tribal honey gatherers without harming colonies or overheating the honey. Raw, unfiltered, and NMR/antibiotic-free lab checked — rich dark amber color with wildflower pollen and natural enzymes intact.",
                "benefits": "Raw, unheated & unpasteurized multifloral honey\nZero rice/corn syrup blending — lab checked\nRetains natural enzymes, pollen & forest aroma\nHeavy cushioned glass jar shipping",
                "origin_region": "Sirumalai & Kolli Hills, TN",
                "farmer_or_fpo_name": "Nilgiris & Hills Forest Collective",
                "sourcing_type": Product.SourcingType.TRIBAL_COOP,
                "cert_badge": Product.CertBadge.LAB_TESTED,
                "batch_number": "SRM-HNY-2611A",
                "mfg_days_ago": 35,
                "shelf_life_months": 24,
                "is_fragile": True,
                "is_featured": True,
                "is_bestseller": True,
                "is_deal_of_the_day": True,
                "image": "products/forest_honey.jpg",
            },
            {
                "sku": "PEM-GRN-010",
                "vendor": vendors["erode@pureecomart.com"],
                "category": cats["heritage-grains"],
                "name": "Thanjavur Organic Karuppu Kavuni (Black Rice)",
                "unit_label": "1 kg",
                "weight_grams": 1050,
                "mrp": Decimal("390.00"),
                "selling_price": Decimal("299.00"),
                "stock_qty": 55,
                "short_description": "Ancient unpolished Tamil Nadu purple-black heirloom rice packed with natural anthocyanins.",
                "description": "Grown organically in the Cauvery delta belts of Thanjavur and Sivagangai. Once treasured as royal grain, Karuppu Kavuni cooks into a fragrant deep-violet rice prized for high fiber, slow-release energy, and rich antioxidants — ideal for idli, kanji, payasam, and bowls.",
                "benefits": "Unpolished whole heirloom grain — bran intact\nRich in anthocyanins, fiber & plant protein\nZero artificial coloring or machine glazing\nDirect from Cauvery delta farmer families",
                "origin_region": "Thanjavur Delta, Tamil Nadu",
                "farmer_or_fpo_name": "Erode Manjal & Heritage Grain FPO",
                "sourcing_type": Product.SourcingType.FPO_DIRECT,
                "cert_badge": Product.CertBadge.NATURAL_DIRECT,
                "batch_number": "TNJ-KKR-2610B",
                "mfg_days_ago": 45,
                "shelf_life_months": 12,
                "is_fragile": False,
                "is_featured": True,
                "is_bestseller": False,
                "is_deal_of_the_day": False,
                "image": "products/karuppu_kavuni_rice.jpg",
            },
        ]

        products = {}
        for ps in product_specs:
            mfg = today - timedelta(days=ps["mfg_days_ago"])
            exp = mfg + timedelta(days=ps["shelf_life_months"] * 30)
            p, _ = Product.objects.update_or_create(
                sku=ps["sku"],
                defaults={
                    "vendor": ps["vendor"],
                    "category": ps["category"],
                    "name": ps["name"],
                    "unit_label": ps["unit_label"],
                    "weight_grams": ps["weight_grams"],
                    "mrp": ps["mrp"],
                    "selling_price": ps["selling_price"],
                    "stock_qty": ps["stock_qty"],
                    "short_description": ps["short_description"],
                    "description": ps["description"],
                    "benefits": ps["benefits"],
                    "origin_region": ps["origin_region"],
                    "origin_state": "Tamil Nadu",
                    "farmer_or_fpo_name": ps["farmer_or_fpo_name"],
                    "sourcing_type": ps["sourcing_type"],
                    "cert_badge": ps["cert_badge"],
                    "fssai_license": ps["vendor"].fssai_number,
                    "batch_number": ps["batch_number"],
                    "manufactured_date": mfg,
                    "expiry_date": exp,
                    "shelf_life_months": ps["shelf_life_months"],
                    "is_fragile": ps["is_fragile"],
                    "approval_status": Product.ApprovalStatus.APPROVED,
                    "approved_at": now,
                    "approved_by": admin,
                    "is_active": True,
                    "is_featured": ps["is_featured"],
                    "is_deal_of_the_day": ps["is_deal_of_the_day"],
                    "is_bestseller": ps["is_bestseller"],
                },
            )
            img_rel = ps["image"]
            if (Path(settings.MEDIA_ROOT) / img_rel).exists():
                ProductImage.objects.get_or_create(
                    product=p,
                    image=img_rel,
                    defaults={"alt_text": p.name, "is_primary": True, "display_order": 0},
                )
            products[ps["sku"]] = p

        # Bonus Pending Product so Admin Quality Gate queue is immediately populated!
        Product.objects.get_or_create(
            sku="PEM-GRN-PEND1",
            defaults={
                "vendor": vendors["madurai.fpo@pureecomart.com"],
                "category": cats["heritage-grains"],
                "name": "Unpolished Foxtail Millet (Thinai) — Pending Check",
                "unit_label": "1 kg",
                "weight_grams": 1050,
                "mrp": Decimal("220.00"),
                "selling_price": Decimal("169.00"),
                "stock_qty": 30,
                "short_description": "Dryland rain-fed unpolished Thinai submitted by Madurai FPO awaiting Admin verification.",
                "description": "Grown naturally without chemical pesticides in Usilampatti drylands.",
                "origin_region": "Madurai, Tamil Nadu",
                "origin_state": "Tamil Nadu",
                "farmer_or_fpo_name": "Madurai Dryland Millet Farmers FPO",
                "sourcing_type": Product.SourcingType.FPO_DIRECT,
                "cert_badge": Product.CertBadge.NATURAL_DIRECT,
                "batch_number": "MDU-THN-2612P",
                "manufactured_date": today - timedelta(days=10),
                "expiry_date": today + timedelta(days=270),
                "shelf_life_months": 9,
                "approval_status": Product.ApprovalStatus.PENDING,
                "is_active": True,
            },
        )

        # 6. Coupons & Offers
        coupon_specs = [
            {
                "code": "PUREFIRST",
                "description": "10% OFF up to ₹150 on your first pure organic order",
                "discount_type": Coupon.DiscountType.PERCENT,
                "discount_value": Decimal("10.00"),
                "min_order_amount": Decimal("399.00"),
                "max_discount_amount": Decimal("150.00"),
                "free_shipping": False,
            },
            {
                "code": "PURETN",
                "description": "Flat ₹75 OFF on Tamil Nadu farm-direct combos above ₹699",
                "discount_type": Coupon.DiscountType.FLAT,
                "discount_value": Decimal("75.00"),
                "min_order_amount": Decimal("699.00"),
                "max_discount_amount": None,
                "free_shipping": False,
            },
            {
                "code": "FREESHIP",
                "description": "Free Pan-India PureEcoMart courier shipping on any order above ₹299",
                "discount_type": Coupon.DiscountType.FLAT,
                "discount_value": Decimal("0.00"),
                "min_order_amount": Decimal("299.00"),
                "max_discount_amount": None,
                "free_shipping": True,
            },
        ]
        for cs in coupon_specs:
            Coupon.objects.update_or_create(
                code=cs["code"],
                defaults={
                    **cs,
                    "valid_from": now - timedelta(days=1),
                    "valid_until": now + timedelta(days=180),
                    "usage_limit": 1000,
                    "is_active": True,
                },
            )

        # 7. Seed Realistic Verified Customer Reviews
        review_specs = [
            ("PEM-OIL-001", customer, 5, "Real fresh coconut aroma!", "Just like homemade oil from Pollachi! Zero heavy chemical smell and packed securely with zero leakage to Chennai."),
            ("PEM-OIL-001", customer2, 5, "Pure Marachekku quality", "We use it for daily cooking and hair care. Truly unrefined and fresh batch date printed clearly."),
            ("PEM-SPC-004", customer, 5, "Deep golden color & fragrance", "You only need a tiny pinch for sambar! Huge difference compared to supermarket turmeric packets."),
            ("PEM-SWT-007", customer, 5, "Authentic Udangudi Karupatti", "Melts smoothly in sukku kaapi with genuine smoky palm taste — not mixed with white sugar."),
            ("PEM-HNY-009", customer2, 5, "Best forest honey I've ordered", "Thick wildflower texture and rich aroma. Love seeing the harvest date and hill collective name right on the listing."),
            ("PEM-OIL-003", customer, 4, "Lovely traditional Nallennai", "Works amazingly for idli podi and pickles. Glass bottle arrived very well cushioned."),
            ("PEM-SPC-005", customer2, 5, "Strong Kolli Hills punch", "Freshly crushed peppercorns smell incredible in rasam. Definitely reordering!"),
        ]
        for sku, reviewer, rating, title, comment in review_specs:
            ProductReview.objects.update_or_create(
                product=products[sku],
                user=reviewer,
                defaults={
                    "rating": rating,
                    "title": title,
                    "comment": comment,
                    "is_verified_purchase": True,
                    "is_approved": True,
                },
            )

        # 8. Two Realistic Sample Multi-Vendor COD Orders (Delivered + In Transit)
        if not Order.objects.filter(order_number="PEM-2026-0001").exists():
            o1 = Order.objects.create(
                order_number="PEM-2026-0001",
                customer=customer,
                ship_name="Priya Sundaram",
                ship_phone="9840112233",
                ship_line1="24, 6th Cross Street, Anna Nagar",
                ship_line2="Near Tower Park",
                ship_city="Chennai",
                ship_state="Tamil Nadu",
                ship_pincode="600040",
                subtotal=Decimal("808.00"),
                discount_amount=Decimal("75.00"),
                coupon_code="PURETN",
                shipping_fee=Decimal("0.00"),
                cod_fee=Decimal("0.00"),
                grand_total=Decimal("733.00"),
                payment_method=Order.PaymentMethod.COD,
                payment_status=Order.PaymentStatus.COLLECTED_COD,
                paid_at=now - timedelta(days=5),
            )
            p_oil = products["PEM-OIL-001"]
            vo1 = VendorOrder.objects.create(
                parent_order=o1,
                vendor=p_oil.vendor,
                sub_order_number="PEM-2026-0001-V1",
                subtotal=Decimal("429.00"),
                commission_rate=Decimal("0.00"),  # 0% commission on first 100 orders launch promo
                shipping_deduction=Decimal("42.00"),
                status=VendorOrder.Status.DELIVERED,
                package_weight_grams=560,
                courier_partner="delhivery",
                awb_number="DLV78451209IN",
                tracking_url=build_tracking_url("delhivery", "DLV78451209IN"),
                shipped_at=now - timedelta(days=8),
                delivered_at=now - timedelta(days=5),
                estimated_delivery_date=today - timedelta(days=5),
                cod_remittance_status=VendorOrder.RemittanceStatus.REMITTED,
                vendor_payout_status=VendorOrder.PayoutStatus.SETTLED,
                payout_reference="NEFT-PEM-261201",
                settled_at=now - timedelta(days=2),
            )
            vo1.recalculate_payout()
            vo1.save()
            OrderItem.objects.create(
                vendor_order=vo1, product=p_oil, product_name=p_oil.name, unit_label=p_oil.unit_label,
                sku=p_oil.sku, origin_region=p_oil.origin_region,
                image_url="/media/products/coconut_oil.jpg",
                unit_price=p_oil.selling_price, mrp=p_oil.mrp, quantity=1, line_total=Decimal("429.00"),
            )
            OrderTimelineEvent.objects.create(vendor_order=vo1, status=VendorOrder.Status.PLACED, title="Order Placed (COD)", description="Routed to Pollachi Harvest Producers FPC.", location="Pollachi, TN", created_at=now - timedelta(days=9))
            OrderTimelineEvent.objects.create(vendor_order=vo1, status=VendorOrder.Status.PICKED_UP, title="Picked Up by Delhivery", description="AWB: DLV78451209IN", location="Coimbatore Hub", created_at=now - timedelta(days=8))
            OrderTimelineEvent.objects.create(vendor_order=vo1, status=VendorOrder.Status.DELIVERED, title="Delivered & COD Collected", description="Handed over at Anna Nagar, Chennai.", location="Chennai, TN", created_at=now - timedelta(days=5))

            p_krp = products["PEM-SWT-007"]
            vo2 = VendorOrder.objects.create(
                parent_order=o1,
                vendor=p_krp.vendor,
                sub_order_number="PEM-2026-0001-V2",
                subtotal=Decimal("379.00"),
                commission_rate=Decimal("0.00"),  # 0% commission on first 100 orders launch promo
                shipping_deduction=Decimal("38.00"),
                status=VendorOrder.Status.IN_TRANSIT,
                package_weight_grams=540,
                courier_partner="shiprocket_auto",
                awb_number="SR99204118TN",
                tracking_url=build_tracking_url("shiprocket_auto", "SR99204118TN"),
                shipped_at=now - timedelta(days=2),
                estimated_delivery_date=today + timedelta(days=2),
                cod_remittance_status=VendorOrder.RemittanceStatus.PENDING,
                vendor_payout_status=VendorOrder.PayoutStatus.PENDING,
            )
            vo2.recalculate_payout()
            vo2.save()
            OrderItem.objects.create(
                vendor_order=vo2, product=p_krp, product_name=p_krp.name, unit_label=p_krp.unit_label,
                sku=p_krp.sku, origin_region=p_krp.origin_region,
                image_url="/media/products/karupatti.jpg",
                unit_price=p_krp.selling_price, mrp=p_krp.mrp, quantity=1, line_total=Decimal("379.00"),
            )
            OrderTimelineEvent.objects.create(vendor_order=vo2, status=VendorOrder.Status.PLACED, title="Order Placed (COD)", description="Routed to Thoothukudi Palmyra Climbers Collective.", location="Udangudi, TN", created_at=now - timedelta(days=3))
            OrderTimelineEvent.objects.create(vendor_order=vo2, status=VendorOrder.Status.IN_TRANSIT, title="In Transit to Chennai", description="Via Shiprocket Express • AWB: SR99204118TN", location="Madurai Sort Hub", created_at=now - timedelta(days=1))

        self.stdout.write(
            self.style.SUCCESS(
                "PureEcoMart (www.pureecomart.com) seeded successfully! Seeded Tamil Nadu organic catalog (+1 pending), 4 approved FPOs (+1 pending), 3 coupons, reviews, and sample COD orders ready."
            )
        )
