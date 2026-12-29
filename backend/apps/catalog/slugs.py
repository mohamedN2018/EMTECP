"""Per-store unique slug generation."""

from __future__ import annotations

from apps.core.slugs import latin_slug


def unique_slug(model, *, store, name: str, instance=None) -> str:
    """Return a store-unique slug derived from ``name`` (ignores soft-deleted rows)."""
    base = latin_slug(name) or "item"
    slug = base
    suffix = 1
    qs = model.all_objects.filter(store=store, is_deleted=False)
    if instance is not None and instance.pk:
        qs = qs.exclude(pk=instance.pk)
    # One query, however many products share the name.
    taken = set(qs.filter(slug__startswith=base).values_list("slug", flat=True))
    while slug in taken:
        suffix += 1
        slug = f"{base}-{suffix}"
    return slug
