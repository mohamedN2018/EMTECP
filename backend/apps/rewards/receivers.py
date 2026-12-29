"""Domain-signal receivers: loyalty points and referral rewards.

Connected in :class:`apps.rewards.apps.RewardsConfig.ready`. Both turn into store
credit, so they are granted when the order's money is received, not before. Each
is a no-op until its rate is configured.
"""

from __future__ import annotations

from django.dispatch import receiver

from apps.core.signals import order_refunded, order_settled
from apps.rewards.services import LoyaltyService, ReferralService


@receiver(order_settled, dispatch_uid="rewards.grant_on_settlement")
def on_order_settled(sender, order, **kwargs) -> None:
    LoyaltyService().earn_for_order(order=order)
    ReferralService().reward_for_order(order=order)


@receiver(order_refunded, dispatch_uid="rewards.take_back_on_refund")
def on_order_refunded(sender, order, amount, **kwargs) -> None:
    LoyaltyService().take_back_for_refund(order=order, amount=amount)
