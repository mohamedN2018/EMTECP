"""Payment application service.

Bridges the order lifecycle and the gateway layer: creating a payment initiates
it with the chosen gateway; capturing a payment settles it and — on success —
confirms the order, which commits the reserved stock (see ``CheckoutService``).
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from apps.core.exceptions import BusinessRuleError, ConflictError
from apps.core.services import BaseService, atomic, lock_row
from apps.core.signals import order_refunded
from apps.orders.models import OrderStatus
from apps.orders.services import CheckoutService
from apps.payments.exceptions import PaymentError
from apps.payments.gateways import get_gateway
from apps.payments.gateways.base import GatewayResult
from apps.payments.models import Payment, PaymentEvent, PaymentStatus

_CAPTURABLE = {PaymentStatus.PENDING, PaymentStatus.PROCESSING}
_CENTS = Decimal("0.01")


def _money(value) -> Decimal:
    return Decimal(value).quantize(_CENTS, rounding=ROUND_HALF_UP)


class PaymentService(BaseService):
    def __init__(self, checkout: CheckoutService | None = None) -> None:
        self.checkout = checkout or CheckoutService()

    @atomic
    def create_payment(self, *, store, user, order, gateway_code: str) -> Payment:
        if order.status != OrderStatus.PENDING:
            raise BusinessRuleError("This order is not awaiting payment.", code="order_not_payable")
        if order.payments.filter(status=PaymentStatus.CAPTURED).exists():
            raise ConflictError("This order has already been paid.", code="already_paid")

        gateway = get_gateway(gateway_code)  # validates code / availability
        payment = Payment.objects.create(
            store=store,
            order=order,
            user=user,
            gateway=gateway_code,
            amount=order.total,
            currency=order.currency,
            status=PaymentStatus.PENDING,
        )
        self._apply(payment, gateway.initiate(payment=payment), event="initiate")
        return payment

    @atomic
    def capture_payment(self, *, payment: Payment) -> Payment:
        # Always the order first, then the payment, so that two requests cannot
        # each hold one lock and wait for the other.
        order = payment.order
        lock_row(order)
        lock_row(payment)
        payment.order = order
        if payment.status == PaymentStatus.CAPTURED:
            return payment
        if order.status == OrderStatus.CANCELLED:
            raise ConflictError("This order was cancelled.", code="order_cancelled")
        if order.payments.filter(status=PaymentStatus.CAPTURED).exists():
            raise ConflictError("This order has already been paid.", code="already_paid")
        if payment.status not in _CAPTURABLE:
            raise ConflictError("This payment can no longer be captured.", code="not_capturable")
        gateway = get_gateway(payment.gateway)
        self._apply(payment, gateway.capture(payment=payment), event="capture")

        if payment.status == PaymentStatus.CAPTURED:
            if order.status == OrderStatus.PENDING:
                self.checkout.confirm_order(order=order)
            else:
                self.checkout.settle_if_due(order=order)
        return payment

    @atomic
    def refund_payment(self, *, payment: Payment, amount) -> Payment:
        """Refund a captured payment through its original gateway.

        Records a ``refund`` event and, when the full amount is refunded, marks
        the payment ``REFUNDED``. Raises ``PaymentError`` (from the gateway) when
        the gateway does not support refunds — callers may fall back to store
        credit.
        """
        order = payment.order
        lock_row(payment)
        payment.order = order
        if payment.status != PaymentStatus.CAPTURED:
            raise ConflictError("Only a captured payment can be refunded.", code="not_refundable")
        amount = _money(amount)
        if amount <= 0 or amount > payment.amount - payment.refunded_amount:
            raise BusinessRuleError("Invalid refund amount.", code="invalid_refund_amount")
        gateway = get_gateway(payment.gateway)
        result = gateway.refund(payment=payment, amount=amount)
        PaymentEvent.objects.create(
            store=payment.store,
            payment=payment,
            event_type="refund",
            message=(result.error or result.status)[:255],
            data={**(result.raw or {}), "amount": str(amount)},
        )
        payment.refunded_amount += amount
        if payment.refunded_amount >= payment.amount:
            payment.status = PaymentStatus.REFUNDED
        payment.save(update_fields=["status", "refunded_amount", "updated_at"])
        order_refunded.send(
            sender=self.__class__,
            order=order,
            amount=order.to_base(amount),
            to_wallet=gateway.refunds_to_wallet,
        )
        return payment

    @atomic
    def refund_or_credit(self, *, payment: Payment, amount) -> str:
        """Refund through the gateway, or as store credit when it cannot refund."""
        if _money(amount) <= 0:
            return ""
        try:
            self.refund_payment(payment=payment, amount=amount)
            return f"gateway:{payment.gateway}"
        except PaymentError:
            self.credit_wallet(
                order=payment.order, amount=amount, reference=f"order:{payment.order_id}"
            )
            return "wallet"

    @atomic
    def credit_wallet(self, *, order, amount, reference: str) -> None:
        """Give money back as store credit (``amount`` is in the order's currency)."""
        from apps.rewards.services import WalletService

        base = order.to_base(amount)
        WalletService().credit(
            store=order.store, user=order.user, amount=base, reason="refund", reference=reference
        )
        order_refunded.send(sender=self.__class__, order=order, amount=base, to_wallet=True)

    def _apply(self, payment: Payment, result: GatewayResult, *, event: str) -> None:
        payment.status = result.status
        if result.transaction_id:
            payment.transaction_id = result.transaction_id
        if result.redirect_url:
            payment.redirect_url = result.redirect_url
        payment.error_message = result.error or ""
        if result.status == PaymentStatus.CAPTURED and payment.paid_at is None:
            payment.paid_at = timezone.now()
        payment.save()
        PaymentEvent.objects.create(
            store=payment.store,
            payment=payment,
            event_type=event,
            message=(result.error or result.status)[:255],
            data=result.raw,
        )
