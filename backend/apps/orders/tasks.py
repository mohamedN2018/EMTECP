"""Celery tasks for orders (scheduled background jobs)."""

from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from apps.orders.models import Order, OrderStatus
from apps.orders.services import CheckoutService


@shared_task(name="orders.cancel_abandoned_orders")
def cancel_abandoned_orders() -> int:
    """Cancel orders nobody confirmed or paid, so their reserved stock is freed."""
    limit = timezone.now() - timedelta(hours=settings.ORDER_PENDING_EXPIRY_HOURS)
    cancelled = 0
    for order in Order.all_objects.filter(
        status=OrderStatus.PENDING, is_deleted=False, placed_at__lt=limit
    ):
        CheckoutService().cancel_order(order=order, note="Not confirmed in time")
        cancelled += 1
    return cancelled
