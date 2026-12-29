"""Uploaded files cannot run in the site's origin, and paid files are private."""

from __future__ import annotations

import pytest
from django.http import Http404
from django.test import RequestFactory

from apps.core.media import serve_media


@pytest.fixture
def media(tmp_path):
    for name in ("page.html", "photo.webp", "catalog/digital/book.pdf"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"<script>1</script>")
    return lambda path: serve_media(RequestFactory().get("/"), path, document_root=tmp_path)


def test_html_is_a_download_not_a_page(media):
    response = media("page.html")
    assert response["Content-Type"] == "application/octet-stream"
    assert response["Content-Disposition"] == "attachment"


def test_images_are_shown_and_cached(media):
    response = media("photo.webp")
    assert response["Content-Type"] == "image/webp"
    assert "immutable" in response["Cache-Control"]
    assert not response.get("Content-Disposition", "").startswith("attachment")


@pytest.mark.parametrize(
    "path",
    ["catalog/digital/book.pdf", "x/../catalog/digital/book.pdf", "Catalog/Digital/book.pdf"],
)
def test_paid_files_are_not_public(media, path):
    with pytest.raises(Http404):
        media(path)
