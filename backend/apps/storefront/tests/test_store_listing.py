"""Store cards/pages and the product price, sort and store filters."""

from __future__ import annotations

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalog.models import ProductVariant

pytestmark = pytest.mark.django_db
BASE = "/api/v1/storefront/"


@pytest.fixture
def priced(make_product):
    def _make(store, slug, price):
        product = make_product(
            store, name=slug, name_en=slug, description="", description_en="", slug=slug
        )
        ProductVariant.all_objects.filter(product=product).delete()
        ProductVariant.objects.create(
            store=store, product=product, sku=slug, price=Decimal(price), is_default=True
        )
        return product

    return _make


def names(params):
    return [p["name"] for p in APIClient().get(f"{BASE}products/", params).json()["data"]]


def test_price_range_and_sorting(active_store, priced):
    store = active_store(name="a", name_en="a")
    for slug, price in (("mid", "50"), ("low", "9"), ("high", "100")):
        priced(store, slug, price)
    assert names({"sort": "price_asc"}) == ["low", "mid", "high"]
    assert names({"sort": "price_desc"}) == ["high", "mid", "low"]
    assert names({"min_price": "10", "max_price": "60"}) == ["mid"]
    assert len(names({"min_price": "junk", "sort": "junk"})) == 3


def test_verified_badge_and_count_reflect_real_data(active_store, priced):
    plain = active_store(name="plain", name_en="plain")
    trusted = active_store(name="trusted", name_en="trusted")
    trusted.is_verified = True
    trusted.save()
    priced(plain, "p1", "1")
    priced(plain, "p2", "1")
    rows = APIClient().get(f"{BASE}stores/").json()["data"]
    got = [(r["name"], r["is_verified"], r["product_count"]) for r in rows]
    assert got == [("trusted", True, 0), ("plain", False, 2)]
    detail = APIClient().get(f"{BASE}stores/{plain.slug}/").json()["data"]
    assert detail["product_count"] == 2
    assert detail["categories"] == []


def test_product_of_a_suspended_store_is_not_reachable(active_store, priced):
    store = active_store(name="gone", name_en="gone")
    product = priced(store, "hidden", "10")
    url = f"{BASE}products/{product.id}/"
    assert APIClient().get(url).status_code == 200
    store.status = "suspended"
    store.save()
    assert APIClient().get(url).status_code == 404
