"""Serve uploaded files without letting them run or leak.

Uploads share the site's origin, so an HTML or SVG file opened inline could read
the visitor's session. Only raster images are shown inline; anything else is
offered as a plain download. Paid files are never served from here at all.
"""

from __future__ import annotations

import posixpath

from django.http import Http404
from django.views.static import serve

from apps.core.validators import ALLOWED_IMAGE_EXTENSIONS

# Paid digital goods: only through a buyer's signed link (see catalog.DownloadFileView).
PRIVATE_PREFIX = "catalog/digital/"


def serve_media(request, path: str, document_root):
    clean = posixpath.normpath(path.replace("\\", "/")).lstrip("/")
    if clean.lower().startswith(PRIVATE_PREFIX):
        raise Http404
    response = serve(request, clean, document_root=document_root)
    extension = clean.rsplit(".", 1)[-1].lower()
    if extension in ALLOWED_IMAGE_EXTENSIONS:
        # Named here because the system's own list may not know webp.
        response["Content-Type"] = f"image/{'jpeg' if extension == 'jpg' else extension}"
        # Every upload gets a new random name, so a picture never changes.
        response["Cache-Control"] = "public, max-age=2592000, immutable"
    else:
        response["Content-Type"] = "application/octet-stream"
        response["Content-Disposition"] = "attachment"
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response["X-Content-Type-Options"] = "nosniff"
    return response
