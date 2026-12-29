"""Bulk product import (CSV / XLSX)."""

from __future__ import annotations

import io
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook

from apps.catalog.models import Category, Product, ProductStatus, ProductVariant
from apps.stores.models import StoreRole

pytestmark = pytest.mark.django_db
URL = "/api/v1/catalog/products/import/"


def send(client, content, *, name="p.csv", dry_run=False):
    if isinstance(content, str):
        content = content.encode()
    data = {"file": SimpleUploadedFile(name, content), "dry_run": "1" if dry_run else "0"}
    return client.post(URL, data, format="multipart")


def test_import_creates_stocked_products_and_missing_category(store_client, make_store):
    store, owner = make_store()
    text = (
        "الاسم,الكود,السعر,السعر قبل الخصم,الكمية,القسم,الحالة\nقميص,S1,٢٥٠٫٥,300,12,ملابس,منشور\n"
    )
    res = send(store_client(owner, store), text)
    assert res.status_code == 200, res.json()
    assert res.json()["data"]["summary"] == {"create": 1, "update": 0, "error": 0}
    variant = ProductVariant.all_objects.get(store=store, sku="S1")
    assert (variant.price, variant.compare_at_price) == (Decimal("250.50"), Decimal("300"))
    assert variant.stock_items.first().quantity == 12
    assert variant.product.status == ProductStatus.PUBLISHED
    assert variant.product.category == Category.all_objects.get(store=store, name="ملابس")


def test_dry_run_writes_nothing(store_client, make_store):
    store, owner = make_store()
    res = send(store_client(owner, store), "name,sku,price\nMug,M1,10\n", dry_run=True)
    assert res.json()["data"]["rows"][0]["action"] == "create"
    assert not Product.all_objects.filter(store=store).exists()


def test_bad_rows_are_reported_and_good_rows_still_import(store_client, make_store):
    store, owner = make_store()
    text = "name,sku,price,stock\nMug,M1,10,5\n,M2,abc,-1\nCup,M1,9,1\nBig,M4,NaN,1\n"
    data = send(store_client(owner, store), text).json()["data"]
    errors = {r["row"]: r["errors"] for r in data["rows"]}
    assert errors == {
        2: [],
        3: ["name_required", "price_invalid", "stock_invalid"],
        4: ["sku_repeated"],
        5: ["price_invalid"],
    }
    assert Product.all_objects.filter(store=store).count() == 1


def test_known_sku_updates_only_given_fields(store_client, make_store):
    store, owner = make_store()
    client = store_client(owner, store)
    send(client, "name,sku,price,stock,status\nMug,M1,10,5,published\n")
    data = send(client, "name,sku,price\nBlue mug,M1,12\n").json()["data"]
    assert data["summary"]["update"] == 1
    variant = ProductVariant.all_objects.get(store=store, sku="M1")
    assert variant.price == Decimal("12")
    assert variant.stock_items.first().quantity == 5
    assert variant.product.name == "Blue mug"
    assert variant.product.status == ProductStatus.PUBLISHED


def test_xlsx_is_supported(store_client, make_store):
    store, owner = make_store()
    book = Workbook()
    book.active.append(["name", "sku", "price"])
    book.active.append(["Lamp", 1001, 99.9])
    buf = io.BytesIO()
    book.save(buf)
    assert send(store_client(owner, store), buf.getvalue(), name="p.xlsx").status_code == 200
    assert ProductVariant.all_objects.get(store=store, sku="1001").price == Decimal("99.90")


@pytest.mark.parametrize(
    ("name", "content", "code"),
    [
        ("p.txt", b"x", "unsupported_file"),
        ("p.csv", b"name,sku\na,b\n", "missing_columns"),
        ("p.csv", b"name,sku,price\n", "empty_file"),
        ("p.xlsx", b"not a zip", "unreadable_file"),
        ("p.csv", b"name,sku,price\n" + b"a" * (2 * 1024 * 1024), "file_too_large"),
    ],
    ids=["txt", "no-price", "header-only", "fake-xlsx", "too-large"],
)
def test_unusable_files_are_refused(store_client, make_store, name, content, code):
    store, owner = make_store()
    res = send(store_client(owner, store), content, name=name)
    assert res.status_code == 400
    assert res.json()["error_code"] == code


def test_same_sku_in_another_store_is_untouched(store_client, make_store):
    store_a, owner_a = make_store()
    send(store_client(owner_a, store_a), "name,sku,price\nMug,M1,10\n")
    store_b, owner_b = make_store()
    send(store_client(owner_b, store_b), "name,sku,price\nCup,M1,99\n")
    assert ProductVariant.all_objects.get(store=store_a, sku="M1").price == Decimal("10")


def test_employee_without_catalog_permission_is_blocked(store_client, make_store, make_user):
    from apps.stores.services import MembershipService

    store, owner = make_store()
    user = make_user()
    MembershipService().add_member(
        store=store, email=user.email, role=StoreRole.EMPLOYEE, invited_by=owner
    )
    assert send(store_client(user, store), "name,sku,price\nMug,M1,10\n").status_code == 403


def test_xlsx_with_a_huge_row_number_is_refused_quickly(store_client, make_store):
    store, owner = make_store()
    book = Workbook()
    book.active.append(["name", "sku", "price"])
    book.active.cell(row=1_000_000, column=1, value="x")
    buf = io.BytesIO()
    book.save(buf)
    res = send(store_client(owner, store), buf.getvalue(), name="p.xlsx")
    assert res.status_code == 400
    assert res.json()["error_code"] == "too_many_rows"


def test_decimal_comma_and_reused_sku(store_client, make_store):
    store, owner = make_store()
    client = store_client(owner, store)
    content = "name;sku;price\nقلم;P-1;12,50\nدفتر;P-2;1,250".encode()
    assert send(client, content).status_code == 200
    variant = ProductVariant.all_objects.get(sku="P-1")
    assert variant.price == Decimal("12.50")
    assert ProductVariant.all_objects.get(sku="P-2").price == Decimal("1250")

    assert client.delete(f"/api/v1/catalog/products/{variant.product_id}/").status_code < 300
    assert send(client, content).status_code == 200
    assert ProductVariant.all_objects.filter(sku="P-1", is_deleted=False).count() == 1
