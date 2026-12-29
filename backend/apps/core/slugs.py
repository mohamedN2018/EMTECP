"""Readable latin slugs for Arabic (and mixed) names.

Django's ``slugify`` drops Arabic letters entirely, so an Arabic store name used
to become the generic ``store-2``. We transliterate first: "متجر النور" →
"mtgr-alnor".
"""

from __future__ import annotations

from django.utils.text import slugify

_ARABIC = {
    "ا": "a", "أ": "a", "إ": "e", "آ": "aa", "ٱ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "g", "ح": "h", "خ": "kh", "د": "d", "ذ": "z", "ر": "r", "ز": "z", "س": "s",
    "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a", "غ": "gh", "ف": "f",
    "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "و": "o", "ي": "y",
    "ى": "a", "ة": "a", "ئ": "e", "ؤ": "o", "ء": "", "گ": "g", "پ": "p", "چ": "ch", "ڤ": "v",
    **{str(d): str(i) for i, d in enumerate("٠١٢٣٤٥٦٧٨٩")},
}  # fmt: skip
_TABLE = str.maketrans(_ARABIC)


def latin_slug(text: str, *, max_length: int = 240) -> str:
    """Slugify ``text``, transliterating Arabic letters. May be empty."""
    return slugify((text or "").translate(_TABLE))[:max_length].strip("-")
