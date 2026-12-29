"""Public storefront API (AllowAny): browse stores and their published catalog.

Cross-store and unauthenticated, so it uses the unscoped ``all_objects`` manager
with explicit ``is_deleted=False`` filters instead of the tenant-scoped default.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.cache import cache
from django.db.models import (
    Avg,
    Count,
    Exists,
    F,
    IntegerField,
    Max,
    OuterRef,
    Prefetch,
    Q,
    Subquery,
)
from django.db.models.functions import Coalesce
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from apps.catalog.models import Category, Product, ProductImage, ProductStatus, ProductVariant
from apps.core.exceptions import NotFoundError
from apps.core.i18n import request_locale
from apps.core.mixins import BaseAPIView, BaseGenericAPIView
from apps.core.responses import APIResponse
from apps.inventory.models import StockItem
from apps.stores.models import Store, StoreStatus

from .serializers import (
    StorefrontProductDetailSerializer,
    StorefrontProductSerializer,
    StorefrontReviewSerializer,
    StorefrontStoreDetailSerializer,
    StorefrontStoreSerializer,
)

# Products that are visible in the public storefront.
_PUBLIC_PRODUCTS = Q(
    status=ProductStatus.PUBLISHED,
    is_active=True,
    is_deleted=False,
    store__status=StoreStatus.ACTIVE,
    store__is_deleted=False,
)

# Attach real warehouse stock to each variant so availability is computed without
# a per-variant query. The storefront is cross-store and unauthenticated, so it
# must use the unscoped ``all_objects`` manager.
# The default managers hide rows of every store but the "current" one, which any
# visitor can set with a header. The marketplace shows all stores, so it reads
# related rows through the unscoped manager.
_VARIANTS_PREFETCH = Prefetch(
    "variants", queryset=ProductVariant.all_objects.filter(is_deleted=False)
)
_IMAGES_PREFETCH = Prefetch("images", queryset=ProductImage.all_objects.filter(is_deleted=False))
_STOCK_PREFETCH = Prefetch(
    "variants__stock_items",
    queryset=StockItem.all_objects.filter(
        is_deleted=False, warehouse__is_active=True, warehouse__is_deleted=False
    ),
)


def _in_stock_filter() -> Q:
    """Keep only products with a sellable active variant: an untracked one (always
    available, e.g. digital) or a tracked one holding net stock in some warehouse."""
    untracked = ProductVariant.all_objects.filter(
        product=OuterRef("pk"), is_active=True, is_deleted=False, track_inventory=False
    )
    tracked = StockItem.all_objects.filter(
        variant__product=OuterRef("pk"),
        variant__is_active=True,
        variant__track_inventory=True,
        is_deleted=False,
        warehouse__is_active=True,
        warehouse__is_deleted=False,
        quantity__gt=F("reserved_quantity"),
    )
    return Q(Exists(untracked)) | Q(Exists(tracked))


def _annotate_rating(qs):
    """Attach approved-review average + count so cards can show star ratings."""
    from apps.reviews.models import ReviewStatus

    approved = Q(reviews__status=ReviewStatus.APPROVED, reviews__is_deleted=False)
    return qs.annotate(
        rating_avg=Avg("reviews__rating", filter=approved),
        rating_count=Count("reviews", filter=approved),
    )


def _public_stores():
    """Active stores with their live product count and approved-review rating."""
    from apps.reviews.models import Review, ReviewStatus

    # Subqueries (not joins): products x reviews would multiply the counts.
    products = (
        Product.all_objects.filter(
            store=OuterRef("pk"), status=ProductStatus.PUBLISHED, is_deleted=False
        )
        .order_by()
        .values("store")
        .annotate(n=Count("pk"))
    )
    reviews = (
        Review.all_objects.filter(
            store=OuterRef("pk"), status=ReviewStatus.APPROVED, is_deleted=False
        )
        .order_by()
        .values("store")
        .annotate(n=Count("pk"), avg=Avg("rating"))
    )
    return Store.all_objects.filter(status=StoreStatus.ACTIVE, is_deleted=False).annotate(
        product_count=Coalesce(Subquery(products.values("n"), output_field=IntegerField()), 0),
        review_count=Coalesce(Subquery(reviews.values("n"), output_field=IntegerField()), 0),
        rating_avg=Subquery(reviews.values("avg")),
    )


_PRODUCT_ORDER = {
    "newest": ("-created_at",),
    "price_asc": ("sort_price", "-created_at"),
    "price_desc": ("-sort_price", "-created_at"),
    "rating": (F("rating_avg").desc(nulls_last=True), "-rating_count", "-created_at"),
}


def _price_param(params, name: str) -> Decimal | None:
    """A non-negative price from the query string; junk is ignored."""
    try:
        value = Decimal(params.get(name, ""))
    except InvalidOperation:
        return None
    return value if value.is_finite() and value >= 0 else None


def _filter_and_sort(qs, params):
    """Shared price range / verified / sort handling for product listings."""
    # The price shoppers see: the default active variant, else the first one.
    shown = ProductVariant.all_objects.filter(
        product=OuterRef("pk"), is_active=True, is_deleted=False
    ).order_by("-is_default", "position", "created_at")
    qs = qs.annotate(sort_price=Subquery(shown.values("price")[:1]))
    low, high = _price_param(params, "min_price"), _price_param(params, "max_price")
    if low is not None:
        qs = qs.filter(sort_price__gte=low)
    if high is not None:
        qs = qs.filter(sort_price__lte=high)
    if params.get("verified"):
        qs = qs.filter(store__is_verified=True)
    return qs.order_by(*_PRODUCT_ORDER.get(params.get("sort"), _PRODUCT_ORDER["newest"]))


def _active_store_or_404(slug: str) -> Store:
    store = _public_stores().filter(slug=slug).first()
    if store is None:
        raise NotFoundError("Store not found.")
    return store


@extend_schema(tags=["Storefront"])
class StorefrontStoreListView(BaseGenericAPIView, generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = StorefrontStoreSerializer

    def get_queryset(self):
        params = self.request.query_params
        qs = _public_stores()
        if params.get("search"):
            term = params["search"]
            qs = qs.filter(
                Q(name__icontains=term) | Q(name_en__icontains=term) | Q(tagline__icontains=term)
            )
        if params.get("type"):
            qs = qs.filter(business_type=params["type"])
        if params.get("verified"):
            qs = qs.filter(is_verified=True)
        # Verified and fuller stores first, so visitors never land on an empty one.
        return qs.order_by("-is_verified", "-product_count", "name")


@extend_schema(tags=["Storefront"])
class StorefrontStoreDetailView(BaseAPIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=StorefrontStoreDetailSerializer)
    def get(self, request: Request, slug: str) -> Response:
        store = _active_store_or_404(slug)
        data = StorefrontStoreDetailSerializer(store, context={"request": request}).data
        data["categories"] = _category_rows(Q(store=store))
        return APIResponse.success(data)


def _category_rows(scope: Q) -> list[dict]:
    """Categories with published products, deduplicated by name."""
    rows = (
        Category.all_objects.filter(
            scope,
            is_deleted=False,
            is_active=True,
            store__status=StoreStatus.ACTIVE,
            store__is_deleted=False,
        )
        # Dedup by the canonical `name` ONLY (the filter key), so the same
        # category never splits into two rows across stores. Max picks a single
        # representative label/picture: a non-empty value wins over an empty one.
        .values("name")
        .annotate(
            en_label=Max("name_en"),
            picture=Max("image"),
            product_count=Count(
                "products",
                filter=Q(products__status=ProductStatus.PUBLISHED, products__is_deleted=False),
            ),
        )
        .filter(product_count__gt=0)
        .order_by("name")
    )
    storage = Category._meta.get_field("image").storage
    return [
        {
            "name": r["name"],
            "name_en": r["en_label"] or "",
            "image": storage.url(r["picture"]) if r["picture"] else None,
            "product_count": r["product_count"],
        }
        for r in rows
    ]


@extend_schema(tags=["Storefront"])
class StorefrontCategoryListView(BaseAPIView):
    """Marketplace categories deduplicated by NAME across active stores, each with
    the total number of published products carrying that category name."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        return APIResponse.success(_category_rows(Q()))


@extend_schema(tags=["Storefront"])
class StorefrontHomeView(BaseAPIView):
    """Everything the home page shows, in one cached response.

    One call instead of a dozen: faster on mobile, and a visitor behind a shared
    address does not eat the anonymous rate limit just by opening the site.
    """

    permission_classes = [AllowAny]
    CACHE_SECONDS = 60
    ROW = 12

    def get(self, request: Request) -> Response:
        key = f"storefront:home:{request_locale({'request': request})}"
        data = cache.get(key)
        if data is None:
            data = self._build({"request": request})
            cache.set(key, data, self.CACHE_SECONDS)
        return APIResponse.success(data)

    def _build(self, context: dict) -> dict:
        products = (
            _annotate_rating(Product.all_objects.filter(_PUBLIC_PRODUCTS))
            .filter(_in_stock_filter())
            .select_related("store")
            .prefetch_related(_VARIANTS_PREFETCH, _IMAGES_PREFETCH, _STOCK_PREFETCH)
        )

        def rows(qs, limit=self.ROW):
            return StorefrontProductSerializer(qs[:limit], many=True, context=context).data

        on_sale = Exists(
            ProductVariant.all_objects.filter(
                product=OuterRef("pk"),
                is_active=True,
                is_deleted=False,
                compare_at_price__gt=F("price"),
            )
        )
        pictured = Exists(ProductImage.all_objects.filter(product=OuterRef("pk"), is_deleted=False))
        types = _public_stores().filter(product_count__gt=0).order_by()
        types = types.values_list("business_type", flat=True).distinct()
        groups = [
            {
                "type": kind,
                "products": rows(
                    products.filter(pictured, store__business_type=kind).order_by("-created_at"), 4
                ),
            }
            for kind in sorted(set(types))
        ]
        stores = _public_stores().filter(product_count__gt=0)
        stores = stores.order_by("-is_verified", "-product_count", "name")[:9]
        deals = rows(products.filter(on_sale).order_by("-created_at"))
        shown = [row["id"] for row in deals]  # do not repeat them as "new"
        return {
            "categories": _category_rows(Q()),
            "groups": [group for group in groups if len(group["products"]) == 4],
            "deals": deals,
            "newest": rows(products.exclude(id__in=shown).order_by("-created_at")),
            "top_rated": rows(
                products.filter(rating_count__gt=0).order_by(*_PRODUCT_ORDER["rating"])
            ),
            "stores": StorefrontStoreSerializer(stores, many=True, context=context).data,
        }


@extend_schema(tags=["Storefront"])
class StorefrontAllProductsView(BaseGenericAPIView, generics.ListAPIView):
    """All published products across the marketplace.

    Optional filters: ``?category=<name>``, ``?store=<slug>``, ``?type=<business
    type>``, ``?search=<q>``, ``?on_sale``, ``?in_stock``, ``?verified``,
    ``?min_price``, ``?max_price`` and ``?sort``.
    """

    permission_classes = [AllowAny]
    serializer_class = StorefrontProductSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Product.all_objects.none()
        qs = _annotate_rating(
            Product.all_objects.filter(_PUBLIC_PRODUCTS)
            .select_related("store")
            .prefetch_related(_VARIANTS_PREFETCH, _IMAGES_PREFETCH, _STOCK_PREFETCH)
        )
        params = self.request.query_params
        if params.get("category"):
            qs = qs.filter(category__name=params["category"])
        if params.get("store"):
            qs = qs.filter(store__slug=params["store"])
        if params.get("type"):
            qs = qs.filter(store__business_type=params["type"])
        if params.get("search"):
            term = params["search"]
            qs = qs.filter(
                Q(name__icontains=term)
                | Q(name_en__icontains=term)
                | Q(description__icontains=term)
            )
        if params.get("on_sale"):
            qs = qs.filter(
                variants__is_active=True,
                variants__compare_at_price__gt=F("variants__price"),
            ).distinct()
        # Hide sold-out products (used by the home page so they don't take space).
        if params.get("in_stock"):
            qs = qs.filter(_in_stock_filter())
        return _filter_and_sort(qs, params)


@extend_schema(tags=["Storefront"])
class StorefrontProductListView(BaseGenericAPIView, generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = StorefrontProductSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Product.all_objects.none()
        store = _active_store_or_404(self.kwargs["slug"])
        qs = _annotate_rating(
            Product.all_objects.filter(
                store=store, status=ProductStatus.PUBLISHED, is_deleted=False
            )
            .select_related("store")
            .prefetch_related(_VARIANTS_PREFETCH, _IMAGES_PREFETCH, _STOCK_PREFETCH)
        )
        params = self.request.query_params
        if params.get("category"):
            qs = qs.filter(category__name=params["category"])
        if params.get("in_stock"):
            qs = qs.filter(_in_stock_filter())
        return _filter_and_sort(qs, params)


@extend_schema(tags=["Storefront"])
class StorefrontProductReviewsView(BaseAPIView):
    """Public approved reviews + rating summary for a product (no auth)."""

    permission_classes = [AllowAny]

    def get(self, request: Request, product_id) -> Response:
        from apps.reviews.models import Review, ReviewStatus

        if not Product.all_objects.filter(_PUBLIC_PRODUCTS, id=product_id).exists():
            raise NotFoundError("Product not found.")
        qs = Review.all_objects.filter(
            product_id=product_id, status=ReviewStatus.APPROVED, is_deleted=False
        ).order_by("-created_at")
        agg = qs.aggregate(average=Avg("rating"), count=Count("id"))
        distribution = {str(i): 0 for i in range(1, 6)}
        for row in qs.values("rating").annotate(c=Count("id")):
            distribution[str(row["rating"])] = row["c"]
        summary = {
            "average_rating": round(float(agg["average"] or 0), 2),
            "count": agg["count"] or 0,
            "distribution": distribution,
        }
        return APIResponse.success(
            {"summary": summary, "results": StorefrontReviewSerializer(qs[:50], many=True).data}
        )


@extend_schema(tags=["Storefront"])
class StorefrontProductDetailView(BaseAPIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=StorefrontProductDetailSerializer)
    def get(self, request: Request, product_id) -> Response:
        product = (
            Product.all_objects.filter(_PUBLIC_PRODUCTS, id=product_id)
            .select_related("store")
            .prefetch_related(_VARIANTS_PREFETCH, _IMAGES_PREFETCH, _STOCK_PREFETCH)
            .first()
        )
        if product is None:
            raise NotFoundError("Product not found.")
        return APIResponse.success(
            StorefrontProductDetailSerializer(product, context={"request": request}).data
        )
