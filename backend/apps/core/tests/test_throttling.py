"""A made-up X-Forwarded-For value must not buy a fresh sign-in allowance."""

from __future__ import annotations

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.core.throttling import ClientScopedThrottle

pytestmark = pytest.mark.django_db


def test_forged_forwarded_header_does_not_reset_the_limit(settings, monkeypatch):
    settings.TRUSTED_PROXY_COUNT = 1
    monkeypatch.setitem(ClientScopedThrottle.THROTTLE_RATES, "auth_login", "3/min")
    cache.clear()
    codes = [
        APIClient()
        .post(
            "/api/v1/auth/login/",
            {"email": "nobody@example.com", "password": "wrong"},
            format="json",
            HTTP_X_FORWARDED_FOR=f"10.9.8.{n}, 203.0.113.7",
        )
        .status_code
        for n in range(4)
    ]
    cache.clear()
    assert codes[:3] != [429] * 3 and codes[3] == 429
