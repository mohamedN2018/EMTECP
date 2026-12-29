"""The demo seed: every picture exists, and running it twice changes nothing."""

from __future__ import annotations

import pytest
from django.core.management import call_command

from apps.catalog.models import Category, Product, ProductImage, ProductVariant
from apps.core.demo.catalog import STORES
from apps.core.management.commands import seed_demo
from apps.reviews.models import Review
from apps.stores.models import Store

pytestmark = pytest.mark.django_db


def _rows():
    return [row for spec in STORES for rows in spec["categories"].values() for row in rows]


def test_every_product_store_and_extra_has_a_picture():
    keys = [key for row in _rows() for key in (row[0], *row[7])]
    keys += [f"{kind}-{spec['slug']}" for spec in STORES for kind in ("logo", "banner")]
    assert [key for key in keys if not (seed_demo.IMAGES / f"{key}.webp").exists()] == []


def test_keys_are_unique_and_sale_prices_are_real():
    rows = _rows()
    assert len({row[0] for row in rows}) == len(rows)
    assert all(row[4] is None or row[4] > row[3] for row in rows)


def test_seed_is_repeatable_and_keeps_edits(settings, tmp_path, monkeypatch):
    settings.MEDIA_ROOT = tmp_path
    monkeypatch.setattr(seed_demo, "STORES", STORES[:2])
    settings.DEBUG = True
    call_command("seed_demo")

    store = Store.objects.get(slug="techzone")
    assert store.status == "active" and store.is_verified and store.logo and store.banner
    assert Category.objects.filter(store=store, image="").count() == 0

    product = Product.objects.filter(store=store).first()
    Product.objects.filter(pk=product.pk).update(name="اسم معدّل")
    models = (Store, Category, Product, ProductVariant, ProductImage, Review)
    before = [model.all_objects.count() for model in models]
    call_command("seed_demo")

    assert [model.all_objects.count() for model in models] == before
    product.refresh_from_db()
    assert product.name == "اسم معدّل"


def test_retire_old_only_touches_the_demo_owner(settings, tmp_path, monkeypatch):
    from apps.accounts.models import User

    settings.MEDIA_ROOT = tmp_path
    settings.DEBUG = True
    monkeypatch.setattr(seed_demo, "STORES", [])
    demo = User.objects.create_user(email=seed_demo.OWNER, password="x-Strong-1")
    real = User.objects.create_user(email="real@example.com", password="x-Strong-1")
    Store.objects.create(name="Old", slug="techhub", owner=demo)
    Store.objects.create(name="Real", slug="home-haven", owner=real)

    call_command("seed_demo", retire_old=True)

    assert not Store.objects.filter(slug="techhub").exists()
    assert Store.objects.filter(slug="home-haven").exists()
