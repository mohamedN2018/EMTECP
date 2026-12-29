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


def test_home_returns_only_public_content(active_store, priced):
    from django.core.cache import cache

    cache.clear()
    open_store = active_store(name="open", name_en="open")
    closed = active_store(name="closed", name_en="closed")
    priced(open_store, "shown", "10")
    priced(closed, "secret", "10")
    closed.status = "draft"
    closed.save()
    ProductVariant.all_objects.update(track_inventory=False)
    data = APIClient().get(f"{BASE}home/").json()["data"]
    assert [p["name"] for p in data["newest"]] == ["shown"]
    assert [s["name"] for s in data["stores"]] == ["open"]
    assert data["deals"] == [] and data["top_rated"] == []
    cache.clear()


def test_products_filter_by_store_type(active_store, priced):
    toys = active_store(name="toys", name_en="toys")
    toys.business_type = "kids"
    toys.save()
    priced(toys, "ball", "5")
    priced(active_store(name="misc", name_en="misc"), "thing", "5")
    assert names({"type": "kids"}) == ["ball"]


def test_visitor_store_header_does_not_hide_other_stores(active_store, priced):
    """The home page is cached for everybody, so one odd request must not break it."""
    from django.core.cache import cache

    cache.clear()
    priced(active_store(name="one", name_en="one"), "visible", "10")
    other = active_store(name="two", name_en="two")
    ProductVariant.all_objects.update(track_inventory=False)
    APIClient().get(f"{BASE}home/", HTTP_X_STORE_ID=str(other.id))
    data = APIClient().get(f"{BASE}home/").json()["data"]
    assert data["newest"][0]["price"] == "10.00"
    listed = APIClient().get(f"{BASE}products/", HTTP_X_STORE_ID=str(other.id)).json()["data"]
    assert listed[0]["price"] == "10.00"
    cache.clear()
