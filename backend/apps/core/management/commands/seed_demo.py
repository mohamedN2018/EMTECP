"""Seed a demo marketplace: ten stores with real pictures, reviews and orders.

Safe to run again: anything that already exists is left exactly as it is, so
edits made in the console survive. Refuses to run with ``DEBUG=False`` unless
``--force`` is passed.

    python manage.py seed_demo
    python manage.py seed_demo --retire-old   # also archive the pre-2027 demo stores
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.core.demo.catalog import RETURNS, REVIEWS, SHIPPING, STORES

IMAGES = Path(__file__).resolve().parents[2] / "demo" / "images"
OWNER = "owner@demo.com"
BUYER = "buyer@demo.com"
REVIEWERS = [f"{name}@demo.com" for name in ("alice", "bob", "carol", "dave", "erin", "frank")]

# The first generation of demo stores (no pictures, English names).
OLD_DEMO_SLUGS = [
    "demo-store",
    "style-studio",
    "techhub",
    "home-haven",
    "fit-active",
    "glow-beauty",
    "page-turner",
    "playful-kids",
    "paws-co",
    "gourmet-market",
]


def picture(key: str) -> SimpleUploadedFile | None:
    path = IMAGES / f"{key}.webp"
    if not path.exists():
        return None
    return SimpleUploadedFile(path.name, path.read_bytes(), content_type="image/webp")


class Command(BaseCommand):
    help = "Seed demo stores with published, stocked products and pictures."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Allow running with DEBUG=False.")
        parser.add_argument(
            "--retire-old",
            action="store_true",
            help=f"Archive (soft-delete) the old demo stores owned by {OWNER}.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError("Refusing to seed with DEBUG=False (pass --force to override).")

        from apps.accounts.models import User
        from apps.catalog.models import Product
        from apps.stores.models import Store, StoreStatus

        owner = self._user(User, OWNER)
        buyer = self._user(User, BUYER)
        reviewers = [self._user(User, email) for email in REVIEWERS]
        if options["retire_old"]:
            old = Store.objects.filter(owner=owner, slug__in=OLD_DEMO_SLUGS)
            self.stdout.write(f"  Archived {old.count()} old demo stores.")
            old.delete()  # bulk soft-delete; orders keep their history
        if owner.max_stores < len(STORES) + 1:
            owner.max_stores = len(STORES) + 1  # one spare, to try the wizard
            owner.save(update_fields=["max_stores", "updated_at"])

        seeded = [self._seed_store(owner=owner, spec=spec) for spec in STORES]
        stores = [store for store in seeded if store]
        for store in stores:
            self._seed_reviews(store=store, reviewers=reviewers)
        if stores:
            self._seed_orders(store=stores[0], buyer=buyer)

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        active = Store.objects.filter(status=StoreStatus.ACTIVE).count()
        products = Product.objects.filter(store__status=StoreStatus.ACTIVE, store__is_deleted=False)
        products = products.count()
        self.stdout.write(f"  Stores:       {active} active")
        self.stdout.write(f"  Products:     {products}")
        self.stdout.write(f"  Store owner:  {OWNER} / Demo12345!")
        self.stdout.write(f"  Buyer:        {BUYER} / Demo12345!")

    # --- Stores and catalogue ---
    @transaction.atomic
    def _seed_store(self, *, owner, spec: dict):
        from apps.stores.models import Store, StoreStatus
        from apps.stores.services import StoreService

        service = StoreService()
        store = Store.all_objects.filter(slug=spec["slug"]).first()
        if store and (store.is_deleted or store.owner_id != owner.id):
            return None  # removed in the console, or a real store with this address
        if store is None:
            store = service.create_store(
                owner=owner,
                data={
                    "slug": spec["slug"],
                    "name": spec["name"],
                    "name_en": spec["name_en"],
                    "tagline": spec["tagline"],
                    "tagline_en": spec["tagline_en"],
                    "description": spec["description"],
                    "description_en": spec["description_en"],
                    "business_type": spec["type"],
                    "accent_color": spec["accent"],
                    "city": spec["city"],
                    "country": "EG",
                    "language": "ar",
                    "timezone": "Africa/Cairo",
                    "email": f"{spec['slug']}@demo.com",
                    "shipping_policy": SHIPPING,
                    "return_policy": RETURNS,
                    "shipping_price": Decimal("60"),
                    "shipping_free_over": Decimal("1500"),
                },
            )
            files = {
                "logo": picture(f"logo-{spec['slug']}"),
                "banner": picture(f"banner-{spec['slug']}"),
            }
            if any(files.values()):
                service.set_branding(store=store, files=files)
            if spec["verified"]:
                store.mark_verified()
            store.status = StoreStatus.ACTIVE
            store.save(update_fields=["status", "updated_at"])
        for position, (names, rows) in enumerate(spec["categories"].items()):
            self._seed_category(store=store, names=names, rows=rows, position=position)
        return store

    def _seed_category(self, *, store, names, rows, position) -> None:
        from apps.catalog.models import Category, ProductVariant
        from apps.catalog.services import CatalogService
        from apps.core.images import CATEGORY_SIDE, process_upload

        name, name_en = names
        category = Category.all_objects.filter(
            store=store, name_en=name_en, is_deleted=False
        ).first()
        if category is None:
            category = CatalogService().create_category(
                store=store, data={"name": name, "name_en": name_en, "position": position}
            )
            cover = picture(rows[0][0])
            if cover:
                content = process_upload(cover, max_side=CATEGORY_SIDE)
                category.image.save(content.name, content)
        for index, row in enumerate(rows):
            # Deleted ones count too: a product removed in the console stays removed.
            if not ProductVariant.all_objects.filter(store=store, sku=row[0].upper()).exists():
                self._seed_product(store=store, category=category, row=row, index=index)

    def _seed_product(self, *, store, category, row, index) -> None:
        from apps.catalog.models import Product, ProductImage, ProductStatus
        from apps.catalog.services import CatalogService
        from apps.core.images import PRODUCT_SIDE, process_upload
        from apps.inventory.models import Warehouse
        from apps.inventory.services import InventoryService

        key, name, name_en, price, was, description, description_en, extra = row
        catalog = CatalogService()
        product = catalog.create_product(
            store=store,
            data={
                "name": name,
                "name_en": name_en,
                "status": ProductStatus.PUBLISHED,
                "description": description,
                "description_en": description_en,
                "category": category,
            },
        )
        # Spread the dates so "newest" mixes stores instead of listing one of them.
        Product.all_objects.filter(pk=product.pk).update(
            created_at=timezone.now() - timedelta(days=index, minutes=category.position)
        )
        variant = catalog.create_variant(
            store=store,
            product=product,
            data={
                "sku": key.upper(),
                "price": Decimal(price),
                "compare_at_price": Decimal(was) if was else None,
            },
        )
        warehouse, _ = Warehouse.objects.get_or_create(
            store=store, code="MAIN", defaults={"name": "المخزن الرئيسي"}
        )
        InventoryService().receive(
            store=store, variant=variant, warehouse=warehouse, quantity=12 + index * 7
        )
        for position, image_key in enumerate([key, *extra]):
            source = picture(image_key)
            if source:
                ProductImage.objects.create(
                    store=store,
                    product=product,
                    image=process_upload(source, max_side=PRODUCT_SIDE),
                    alt_text=name,
                    position=position,
                )

    # --- Activity ---
    def _seed_reviews(self, *, store, reviewers) -> None:
        """A few approved sample reviews; not marked as verified purchases."""
        from apps.catalog.models import Product, ProductStatus
        from apps.reviews.models import Review, ReviewStatus

        if Review.all_objects.filter(store=store).exists():
            return
        products = Product.all_objects.filter(
            store=store, status=ProductStatus.PUBLISHED, is_deleted=False
        ).order_by("created_at")
        for i, product in enumerate(products):
            for j in range(i % 4):  # 0 to 3 reviews per product
                rating, title, body = REVIEWS[(i + j * 2) % len(REVIEWS)]
                Review.objects.create(
                    store=store,
                    product=product,
                    user=reviewers[(i + j) % len(reviewers)],
                    rating=rating,
                    title=title,
                    body=body,
                    status=ReviewStatus.APPROVED,
                )

    def _seed_orders(self, *, store, buyer) -> None:
        """Six orders in different states so the dashboard has data."""
        from apps.catalog.models import ProductVariant
        from apps.orders.models import Order
        from apps.orders.services import CartService, CheckoutService
        from apps.payments.services import PaymentService
        from apps.shipping.models import ShippingMethod

        variants = list(
            ProductVariant.objects.filter(product__store=store, is_active=True).order_by(
                "created_at"
            )
        )
        if Order.all_objects.filter(store=store).exists() or not variants:
            return

        cart, checkout, payments = CartService(), CheckoutService(), PaymentService()
        baskets = [
            [(0, 1), (1, 2)],
            [(2, 3)],
            [(3, 1), (4, 1)],
            [(1, 1)],
            [(0, 2), (4, 1)],
            [(2, 1), (3, 2)],
        ]
        method = ShippingMethod.objects.filter(store=store, is_active=True).first()
        placed = []
        for basket in baskets:
            for index, quantity in basket:
                variant = variants[index % len(variants)]
                cart.add_item(store=store, user=buyer, variant_id=variant.id, quantity=quantity)
            placed.append(checkout.checkout(store=store, user=buyer, shipping_method_id=method.id))

        # Four paid (capturing confirms the order), one cancelled, one pending.
        for order in placed[:4]:
            payment = payments.create_payment(
                store=store, user=buyer, order=order, gateway_code="manual"
            )
            payments.capture_payment(payment=payment)
        checkout.cancel_order(order=placed[4])
        payments.create_payment(store=store, user=buyer, order=placed[5], gateway_code="manual")

    @staticmethod
    def _user(model, email):
        user, created = model.objects.get_or_create(email=email)
        if created:
            user.set_password("Demo12345!")
            user.is_verified = True
            user.save()
        return user
