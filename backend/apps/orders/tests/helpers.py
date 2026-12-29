"""Shared steps for tests that need an order in a given state."""

from __future__ import annotations

from apps.orders.models import Order, OrderStatus
from apps.orders.services import CheckoutService
from apps.payments.services import PaymentService


def deliver(order_id) -> Order:
    """Confirm (if needed) and walk the order to "delivered": cash is collected."""
    order = Order.objects.get(id=order_id)
    service = CheckoutService()
    if order.status == OrderStatus.PENDING:
        service.confirm_order(order=order)
    for status in (OrderStatus.PROCESSING, OrderStatus.SHIPPED, OrderStatus.DELIVERED):
        service.advance_status(order=order, status=status)
    return order


def pay(order_id, gateway="manual"):
    """Record and collect a payment, which also confirms a pending order."""
    order = Order.objects.get(id=order_id)
    service = PaymentService()
    payment = service.create_payment(
        store=order.store, user=order.user, order=order, gateway_code=gateway
    )
    return service.capture_payment(payment=payment)
