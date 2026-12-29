"""Money and stock invariants: nothing is granted, refunded or restocked twice,
and nothing of value leaves the store before it was paid for."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import ProductStatus, ProductType
from apps.catalog.services import CatalogService
from apps.core.exceptions import BusinessRuleError, ConflictError
from apps.finance.models import ExchangeRate
from apps.inventory.models import StockItem
from apps.orders.models import Order, OrderStatus
from apps.orders.services import CheckoutService
from apps.orders.tests.helpers import deliver, pay
from apps.payments.services import PaymentService
from apps.payouts.services import PayoutService
from apps.promotions.models import Coupon
from apps.returns.services import ReturnService
from apps.rewards.services import WalletService

pytestmark = pytest.mark.django_db

ADD = reverse("v1:cart:item-add")
CHECKOUT = reverse("v1:cart:checkout")
QUOTE = reverse("v1:cart:quote")


@pytest.fixture
def shop(make_store, make_user, make_variant, seed_stock, store_client):
    """A store with one 100.00 product (10 in stock) and a buyer."""

    class Shop:
        owner = make_user()
        store = make_store(owner=owner)
        buyer = make_user()
        variant = make_variant(store, price="100.00")
        client = store_client(buyer, store)
        staff = store_client(owner, store)

        def order(self, qty=1, coupon=None, **checkout) -> Order:
            self.add(qty)
            if coupon:
                self.client.post(reverse("v1:cart:coupon"), {"code": coupon}, format="json")
            resp = self.client.post(CHECKOUT, checkout, format="json")
            assert resp.status_code == 201, resp.json()
            return Order.objects.get(id=resp.json()["data"]["id"])

        def add(self, qty=1):
            self.client.post(
                ADD, {"variant_id": str(self.variant.id), "quantity": qty}, format="json"
            )

        def stock(self):
            item = StockItem.objects.get(variant=self.variant)
            return item.quantity, item.reserved_quantity

        def wallet(self):
            return WalletService().balance(store=self.store, user=self.buyer)

        def balance(self):
            return PayoutService().balance(store=self.store)

        def give_back(self, order, qty):
            item = order.items.get()
            service = ReturnService()
            rma = service.create_return(
                store=self.store,
                user=self.buyer,
                order_id=order.id,
                items=[{"order_item_id": str(item.id), "quantity": qty}],
            )
            service.approve(rma=rma)
            return service.refund(rma=rma)

    result = Shop()
    seed_stock(result.store, result.variant, 10)
    return result


def _coupon(store, **extra):
    data = {"code": "HALF", "discount_type": "percentage", "value": Decimal("50"), **extra}
    return Coupon.objects.create(store=store, **data)


# --- When the money counts --------------------------------------------------
def test_unpaid_confirmation_earns_nothing_until_delivery(shop):
    order = shop.order()
    CheckoutService().confirm_order(order=order)
    assert shop.balance() == 0
    service = CheckoutService()
    for status in ("processing", "shipped", "delivered"):
        service.advance_status(order=order, status=status)
    assert shop.balance() == Decimal("100.00")


def test_store_credit_cannot_be_withdrawn_as_cash(shop):
    WalletService().credit(store=shop.store, user=shop.buyer, amount=Decimal("500"))
    order = shop.order()
    pay(order.id, "store_credit")
    assert shop.wallet() == Decimal("400.00")
    assert shop.balance() == 0


def test_stale_second_request_is_refused(shop):
    """Two requests that both loaded the order before either changed it."""
    first = shop.order(qty=4)
    second = Order.objects.get(pk=first.pk)
    CheckoutService().confirm_order(order=first)
    with pytest.raises(ConflictError):
        CheckoutService().confirm_order(order=second)
    assert shop.stock() == (6, 0)


def test_order_is_charged_once(shop):
    WalletService().credit(store=shop.store, user=shop.buyer, amount=Decimal("500"))
    order = shop.order()
    service = PaymentService()
    payments = [
        service.create_payment(
            store=shop.store, user=shop.buyer, order=order, gateway_code="store_credit"
        )
        for _ in range(2)
    ]
    service.capture_payment(payment=payments[0])
    with pytest.raises(ConflictError):
        service.capture_payment(payment=payments[1])
    assert shop.wallet() == Decimal("400.00")


def test_cancelled_order_cannot_be_charged(shop):
    order = shop.order()
    payment = PaymentService().create_payment(
        store=shop.store, user=shop.buyer, order=order, gateway_code="manual"
    )
    CheckoutService().cancel_order(order=order)
    with pytest.raises(ConflictError):
        PaymentService().capture_payment(payment=payment)
    payment.refresh_from_db()
    assert payment.status == "cancelled"


def test_digital_order_needs_payment_before_buyer_confirms(shop):
    product = CatalogService().create_product(
        store=shop.store,
        data={
            "name": "Game key",
            "status": ProductStatus.PUBLISHED,
            "product_type": ProductType.DIGITAL,
        },
    )
    shop.variant = CatalogService().create_variant(
        store=shop.store, product=product, data={"sku": "KEY", "price": Decimal("900")}
    )
    order = shop.order()
    resp = shop.client.post(reverse("v1:orders:confirm", kwargs={"order_id": order.id}))
    assert resp.status_code == 422
    assert resp.json()["error_code"] == "payment_required"


# --- Cancelling -------------------------------------------------------------
def test_buyer_cannot_cancel_after_confirmation(shop):
    order = shop.order()
    CheckoutService().confirm_order(order=order)
    CheckoutService().advance_status(order=order, status="processing")
    resp = shop.client.post(reverse("v1:orders:cancel", kwargs={"order_id": order.id}))
    assert resp.status_code == 409


def test_store_cancels_a_shipped_order(shop):
    """The customer refused the parcel: stock, money and coupon all come back."""
    coupon = _coupon(shop.store, usage_limit=1)
    order = shop.order(qty=2, coupon="HALF")
    payment = pay(order.id)
    order.refresh_from_db()
    CheckoutService().advance_status(order=order, status="processing")
    CheckoutService().advance_status(order=order, status="shipped")
    assert shop.stock() == (8, 0)
    assert shop.balance() == Decimal("100.00")

    url = reverse("v1:orders:manage-cancel", kwargs={"order_id": order.id})
    assert shop.staff.post(url).status_code == 200
    payment.refresh_from_db()
    coupon.refresh_from_db()
    assert shop.stock() == (10, 0)
    assert payment.status == "refunded"
    assert shop.balance() == 0
    assert coupon.used_count == 0
    # A second click changes nothing.
    assert shop.staff.post(url).status_code == 200
    assert shop.stock() == (10, 0)


def test_delivered_order_cannot_be_cancelled(shop):
    order = deliver(shop.order().id)
    with pytest.raises(ConflictError):
        CheckoutService().cancel_order(order=order, by_staff=True)


@pytest.mark.parametrize(
    ("status", "expected"), [("cancelled", (10, 0)), ("delivered", (7, 0)), ("shipped", (7, 0))]
)
def test_cashier_status_moves_stock(shop, status, expected):
    order = shop.order(qty=3)
    assert shop.stock() == (10, 3)
    CheckoutService().apply_pos_status(order=order, status=status)
    assert shop.stock() == expected


def test_abandoned_pending_order_frees_its_stock(shop):
    from apps.orders.tasks import cancel_abandoned_orders

    old, fresh = shop.order(qty=3), shop.order(qty=2)
    Order.objects.filter(pk=old.pk).update(placed_at=timezone.now() - timedelta(days=30))
    assert cancel_abandoned_orders() == 1
    fresh.refresh_from_db()
    assert fresh.status == OrderStatus.PENDING
    assert shop.stock() == (10, 2)


# --- Refunds ----------------------------------------------------------------
def test_refund_follows_the_discounted_price(shop):
    _coupon(shop.store)
    order = shop.order(qty=2, coupon="HALF")  # 200 of goods, 100 paid
    payment = pay(order.id)
    assert shop.give_back(order, 1).refund_amount == Decimal("50.00")
    assert shop.give_back(order, 1).refund_amount == Decimal("50.00")
    payment.refresh_from_db()
    assert payment.refunded_amount == Decimal("100.00")
    assert payment.status == "refunded"
    assert shop.wallet() == 0
    assert shop.balance() == 0  # the seller gives back what was refunded


def test_refund_includes_tax(shop):
    shop.store.settings.default_tax_rate = Decimal("14")
    shop.store.settings.save()
    order = shop.order()
    pay(order.id)
    assert shop.give_back(order, 1).refund_amount == Decimal("114.00")


def test_payment_cannot_be_refunded_beyond_its_amount(shop):
    payment = pay(shop.order().id)
    PaymentService().refund_payment(payment=payment, amount=Decimal("99"))
    with pytest.raises(BusinessRuleError):
        PaymentService().refund_payment(payment=payment, amount=Decimal("2"))


def test_foreign_currency_order_uses_store_currency_for_balances(shop):
    ExchangeRate.objects.create(
        store=shop.store, base_code=shop.store.currency, target_code="USD", rate=Decimal("0.02")
    )
    WalletService().credit(store=shop.store, user=shop.buyer, amount=Decimal("100"))
    order = shop.order(currency="USD")
    assert (order.total, order.base_total) == (Decimal("2.00"), Decimal("100.00"))
    pay(order.id, "store_credit")
    assert shop.wallet() == 0
    shop.give_back(order, 1)
    assert shop.wallet() == Decimal("100.00")


# --- Checkout checks --------------------------------------------------------
def test_price_change_is_shown_before_it_is_charged(shop):
    shop.add()
    shop.variant.price = Decimal("250")
    shop.variant.save()
    resp = shop.client.post(CHECKOUT, {}, format="json")
    assert resp.status_code == 409
    assert resp.json()["error_code"] == "cart_changed"
    assert shop.client.post(QUOTE, {}, format="json").json()["data"]["total"] == "250.00"
    assert shop.client.post(CHECKOUT, {}, format="json").status_code == 201


def test_unpublished_product_cannot_be_ordered(shop):
    shop.add()
    shop.variant.product.status = ProductStatus.DRAFT
    shop.variant.product.save()
    assert shop.client.post(CHECKOUT, {}, format="json").json()["error_code"] == "out_of_stock"


def test_shipping_method_cannot_be_skipped(shop):
    from apps.shipping.models import ShippingMethod, ShippingZone

    zone = ShippingZone.objects.create(
        store=shop.store, name="Egypt", code="eg", is_default=True, countries=["EG"]
    )
    method = ShippingMethod.objects.create(
        store=shop.store, zone=zone, name="Courier", price=Decimal("60")
    )
    shop.add()
    resp = shop.client.post(CHECKOUT, {"country": "eg"}, format="json")
    assert resp.json()["error_code"] == "shipping_method_required"
    resp = shop.client.post(
        CHECKOUT, {"country": "eg", "shipping_method_id": str(method.id)}, format="json"
    )
    assert resp.json()["data"]["total"] == "160.00"


def test_order_numbers_survive_gaps(shop):
    first = shop.order()
    Order.objects.filter(pk=first.pk).update(number="ORD-000002")
    assert shop.order().number == "ORD-000003"
