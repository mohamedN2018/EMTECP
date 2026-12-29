"""Normalise uploaded images before they are stored.

Every upload endpoint goes through :func:`process_upload`, so size limits, the
type whitelist and the output format are the same everywhere. Output is WebP,
capped to a sensible size, rotated per EXIF, with all metadata (GPS included)
dropped.
"""

from __future__ import annotations

import io
import uuid

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

from apps.core.exceptions import ValidationError
from apps.core.validators import validate_image_upload

# Reject absurd dimensions before decoding pixels (decompression bombs).
MAX_PIXELS = 30_000_000

# Longest side, per use.
PRODUCT_SIDE = 1600
LOGO_SIDE = 512
BANNER_SIDE = 1920
CATEGORY_SIDE = 1000


def _invalid(message: str, field: str) -> ValidationError:
    return ValidationError(message, code="invalid_image", errors={field: [message]})


def process_upload(file, *, max_side: int, field: str = "image", quality: int = 82) -> ContentFile:
    """Validate ``file`` and return it as an optimised WebP ``ContentFile``."""
    validate_image_upload(file)
    file.seek(0)
    return process_image(file, max_side=max_side, field=field, quality=quality)


def process_image(file, *, max_side: int, field: str = "image", quality: int = 82) -> ContentFile:
    """The decoding half of :func:`process_upload`, for bytes we fetched ourselves."""
    try:
        img = Image.open(file, formats=("JPEG", "PNG", "WEBP", "GIF"))
        if img.format == "JPEG":
            # Decode big photos at reduced scale: a fraction of the memory.
            img.draft("RGB", (max_side, max_side))
        if img.width * img.height > MAX_PIXELS:
            raise _invalid("Image dimensions are too large.", field)
        img = ImageOps.exif_transpose(img)
        has_alpha = img.mode in ("RGBA", "LA") or "transparency" in img.info
        img = img.convert("RGBA" if has_alpha else "RGB")
        img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        # A fresh save carries no EXIF/ICC/XMP from the original.
        img.save(out, "WEBP", quality=quality, method=4)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise _invalid("The uploaded file is not a valid image.", field) from exc
    return ContentFile(out.getvalue(), name=f"{uuid.uuid4().hex}.webp")
