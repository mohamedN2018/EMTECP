"""Domain-signal receivers: keep the seller's balance in step with real money.

Connected in :class:`apps.payouts.apps.PayoutsConfig.ready`. The seller earns when
the order's money is received, and gives their share back when it is refunded.
"""

from __future__ import annotations

from django.dispatch import receiver

from apps.core.signals import order_refunded, order_settled
from apps.payouts.services import PayoutService


@receiver(order_settled, dispatch_uid="payouts.earn_on_settlement")
def on_order_settled(sender, order, **kwargs) -> None:
    PayoutService().record_order_earning(order=order)


@receiver(order_refunded, dispatch_uid="payouts.reverse_on_refund")
def on_order_refunded(sender, order, amount, to_wallet, **kwargs) -> None:
    # Money given back as store credit is still in the seller's hands: they owe
    # goods for it, and the order it later pays for earns them nothing.
    if not to_wallet:
        PayoutService().reverse_for_refund(order=order, amount=amount)
