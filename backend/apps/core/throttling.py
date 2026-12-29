"""Rate limits keyed on the caller's real address.

DRF's own classes key on the whole ``X-Forwarded-For`` string when no proxy count
is set, and the caller controls its left part: sending a new made-up value with
each request gave a fresh allowance, which defeated the sign-in limit.
"""

from __future__ import annotations

from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle, UserRateThrottle

from apps.accounts.utils import get_client_ip


class _ClientIPMixin:
    def get_ident(self, request):
        return get_client_ip(request) or super().get_ident(request)


class ClientAnonThrottle(_ClientIPMixin, AnonRateThrottle):
    pass


class ClientUserThrottle(_ClientIPMixin, UserRateThrottle):
    pass


class ClientScopedThrottle(_ClientIPMixin, ScopedRateThrottle):
    pass
