"""Store wizard, branding uploads, launch checklist and verification."""

from __future__ import annotations

import io
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.catalog.models import Category, ProductStatus
from apps.catalog.services import CatalogService
from apps.shipping.models import ShippingMethod
from apps.stores.models import Store, StoreRole, StoreStatus
from apps.stores.services import MembershipService, StoreService

pytestmark = pytest.mark.django_db
URL = "/api/v1/stores/"


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def picture(size=(2400, 1200), fmt="JPEG", name="p.jpg", content_type="image/jpeg", **save):
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, fmt, **save)
    return SimpleUploadedFile(name, buf.getvalue(), content_type=content_type)


def test_wizard_creates_store_with_categories_and_shipping(make_user, client_for):
    payload = {
        "name": "متجر النور",
        "business_type": "fashion",
        "with_starter_categories": True,
        "shipping_price": "50",
        "shipping_free_over": "1000",
        "city": "القاهرة",
    }
    res = client_for(make_user()).post(URL, payload, format="json")
    assert res.status_code == 201, res.json()
    store = Store.objects.get(id=res.json()["data"]["id"])
    assert store.slug == "mtgr-alnor"
    assert store.accent_color == "#B4235A"
    assert Category.all_objects.filter(store=store).count() == 3
    method = ShippingMethod.all_objects.get(store=store)
    assert (method.price, method.free_over) == (Decimal("50"), Decimal("1000"))


def test_chosen_slug_must_be_free(make_user, make_store, client_for):
    make_store(name="Acme")
    client = client_for(make_user())
    check = client.get(f"{URL}slug-check/", {"slug": "acme"}).json()["data"]
    assert check == {"slug": "acme", "available": False, "suggestion": "acme-2"}
    res = client.post(URL, {"name": "Other", "slug": "acme"}, format="json")
    assert res.status_code == 409
    assert res.json()["error_code"] == "slug_taken"


def test_reserved_slug_is_refused(make_user, client_for):
    data = client_for(make_user()).get(f"{URL}slug-check/", {"slug": "admin"}).json()["data"]
    assert data["available"] is False


def test_branding_upload_is_resized_to_webp_without_metadata(make_store, client_for):
    store, owner = make_store()
    exif = Image.Exif()
    exif[0x010E] = "secret location"
    res = client_for(owner).post(
        f"{URL}{store.id}/branding/",
        {"logo": picture(exif=exif), "banner": picture()},
        format="multipart",
    )
    assert res.status_code == 200, res.json()
    store.refresh_from_db()
    with Image.open(store.logo) as logo:
        assert logo.format == "WEBP"
        assert max(logo.size) == 512
        assert not logo.getexif()
    with Image.open(store.banner) as banner:
        assert banner.size == (1920, 960)


def test_replacing_a_logo_removes_the_old_file(make_store, client_for, tmp_path):
    store, owner = make_store()
    client = client_for(owner)
    for _ in range(2):
        client.post(f"{URL}{store.id}/branding/", {"logo": picture()}, format="multipart")
    assert len(list(tmp_path.glob("stores/logos/*"))) == 1
    client.delete(f"{URL}{store.id}/branding/?field=logo")
    assert not list(tmp_path.glob("stores/logos/*"))


@pytest.mark.parametrize(
    "bad",
    [
        SimpleUploadedFile("x.png", b"<svg onload=alert(1)>", content_type="image/png"),
        SimpleUploadedFile("x.svg", b"<svg/>", content_type="image/svg+xml"),
    ],
)
def test_branding_rejects_non_images(make_store, client_for, bad):
    store, owner = make_store()
    res = client_for(owner).post(f"{URL}{store.id}/branding/", {"logo": bad}, format="multipart")
    assert res.status_code == 400
    assert res.json()["error_code"] == "invalid_image"


def test_branding_cannot_bypass_the_image_pipeline(make_store, client_for):
    store, owner = make_store()
    client_for(owner).patch(f"{URL}{store.id}/", {"logo": picture()}, format="multipart")
    store.refresh_from_db()
    assert not store.logo


def test_employee_and_stranger_cannot_change_branding_or_publish(make_store, make_user, client_for):
    store, owner = make_store()
    employee = make_user()
    MembershipService().add_member(
        store=store, email=employee.email, role=StoreRole.EMPLOYEE, invited_by=owner
    )
    for user in (employee, make_user()):
        client = client_for(user)
        files = {"logo": picture()}
        assert (
            client.post(f"{URL}{store.id}/branding/", files, format="multipart").status_code == 403
        )
        assert client.post(f"{URL}{store.id}/publish/").status_code == 403


def test_publish_needs_a_product_and_shipping(make_user, client_for):
    owner = make_user()
    client = client_for(owner)
    store_id = client.post(URL, {"name": "Shop"}, format="json").json()["data"]["id"]
    res = client.post(f"{URL}{store_id}/publish/")
    assert res.status_code == 400
    assert res.json()["errors"]["missing"] == ["product", "shipping"]

    from apps.stores.services import StoreService

    store = Store.objects.get(id=store_id)
    StoreService._add_flat_shipping(store=store, price=Decimal("10"), free_over=None)
    CatalogService().create_product(
        store=store, data={"name": "Mug", "status": ProductStatus.PUBLISHED}
    )
    assert client.get(f"{URL}{store_id}/readiness/").json()["data"]["can_publish"] is True
    assert client.post(f"{URL}{store_id}/publish/").status_code == 200
    store.refresh_from_db()
    assert store.status == StoreStatus.ACTIVE


def test_suspended_store_cannot_republish_itself(make_store, client_for):
    store, owner = make_store()
    Store.objects.filter(id=store.id).update(status=StoreStatus.SUSPENDED)
    res = client_for(owner).post(f"{URL}{store.id}/publish/")
    assert res.json()["error_code"] == "store_not_draft"


def test_verification_is_requested_by_owner_and_granted_by_admin(make_store, make_user, client_for):
    store, owner = make_store()
    client = client_for(owner)
    assert client.post(f"{URL}{store.id}/verification/").status_code == 200
    client.patch(f"{URL}{store.id}/", {"is_verified": True}, format="json")
    store.refresh_from_db()
    assert store.verification_requested_at is not None
    assert store.is_verified is False  # sellers cannot verify themselves

    admin = make_user(is_superuser=True, is_staff=True)
    client_for(admin).patch(
        f"/api/v1/platform/stores/{store.id}/", {"is_verified": True}, format="json"
    )
    store.refresh_from_db()
    assert store.is_verified is True
    assert store.verified_at is not None
    assert store.verification_requested_at is None


def test_seller_can_pause_but_not_lift_a_platform_suspension(make_store, make_user, client_for):
    store, owner = make_store()
    Store.objects.filter(id=store.id).update(status=StoreStatus.ACTIVE)
    url = f"{URL}{store.id}/"
    seller = client_for(owner)
    assert seller.patch(url, {"status": "suspended"}, format="json").status_code == 200
    assert seller.patch(url, {"status": "active"}, format="json").status_code == 200

    store.refresh_from_db()
    StoreService().set_platform_status(store=store, status=StoreStatus.SUSPENDED)
    refused = seller.patch(url, {"status": "active"}, format="json")
    assert refused.status_code == 403
    assert refused.json()["error_code"] == "store_locked"


def test_draft_store_opens_only_through_the_checklist(make_store, client_for):
    store, owner = make_store()
    res = client_for(owner).patch(f"{URL}{store.id}/", {"status": "active"}, format="json")
    assert res.status_code == 400
    store.refresh_from_db()
    assert store.status == StoreStatus.DRAFT


def test_removed_member_can_be_added_again(make_store, make_user):
    store, owner = make_store()
    service, user = MembershipService(), make_user()
    invite = {
        "store": store,
        "email": user.email,
        "role": StoreRole.EMPLOYEE,
        "invited_by": owner,
    }
    service.add_member(**invite).delete()
    service.add_member(**invite)
    assert store.memberships.filter(user=user, is_active=True).count() == 1
