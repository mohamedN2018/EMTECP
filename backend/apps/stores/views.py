"""Stores API views.

Thin HTTP layer over services; RBAC enforced via :class:`StoreAccessMixin`.
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.mixins import BaseAPIView, BaseGenericAPIView
from apps.core.responses import APIResponse
from apps.core.slugs import latin_slug
from apps.stores.access import MANAGER_OR_OWNER, OWNER_ONLY, StoreAccessMixin
from apps.stores.models import LimitRequest, LimitRequestKind
from apps.stores.repositories import StoreRepository
from apps.stores.serializers import (
    LimitRequestCreateSerializer,
    LimitRequestSerializer,
    MembershipCreateSerializer,
    MembershipSerializer,
    MembershipUpdateSerializer,
    StoreCreateSerializer,
    StoreSerializer,
    StoreSettingsSerializer,
    StoreUpdateSerializer,
)
from apps.stores.services import LimitRequestService, MembershipService, StoreService
from apps.stores.templates_catalog import STORE_TEMPLATES


class StoreListCreateView(BaseGenericAPIView, generics.ListCreateAPIView):
    """GET: stores the caller belongs to. POST: create a store (caller = owner)."""

    permission_classes = [IsAuthenticated]
    serializer_class = StoreSerializer

    def get_queryset(self):
        return StoreRepository().for_member(self.request.user)

    @extend_schema(request=StoreCreateSerializer, responses={201: StoreSerializer}, tags=["stores"])
    def post(self, request: Request, *args, **kwargs) -> Response:
        serializer = StoreCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        store = StoreService().create_store(owner=request.user, data=serializer.validated_data)
        return APIResponse.success(
            data=StoreSerializer(store).data,
            message="Store created.",
            status_code=status.HTTP_201_CREATED,
        )


class StoreDetailView(StoreAccessMixin, BaseAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: StoreSerializer}, tags=["stores"])
    def get(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id)
        return APIResponse.success(StoreSerializer(store).data)

    @extend_schema(request=StoreUpdateSerializer, responses={200: StoreSerializer}, tags=["stores"])
    def patch(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=MANAGER_OR_OWNER)
        serializer = StoreUpdateSerializer(instance=store, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        store = StoreService().update_store(store=store, data=serializer.validated_data)
        return APIResponse.success(StoreSerializer(store).data, message="Store updated.")

    @extend_schema(responses={200: OpenApiResponse()}, tags=["stores"])
    def delete(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=OWNER_ONLY)
        StoreService().delete_store(store=store)
        return APIResponse.success(message="Store deleted.")


class StoreTemplatesView(BaseAPIView):
    """Ready-made starting points for the store-creation wizard."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiResponse()}, tags=["stores"])
    def get(self, request: Request) -> Response:
        return APIResponse.success(
            [
                {
                    "key": key,
                    "label": tpl["label"],
                    "label_en": tpl["label_en"],
                    "accent_color": tpl["accent_color"],
                    "categories": [{"name": n, "name_en": e} for n, e in tpl["categories"]],
                }
                for key, tpl in STORE_TEMPLATES.items()
            ]
        )


class StoreSlugCheckView(BaseAPIView):
    """Is a store address free? Also turns an Arabic name into a suggestion."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiResponse()}, tags=["stores"])
    def get(self, request: Request) -> Response:
        service = StoreService()
        slug = latin_slug(request.query_params.get("slug", "")[:200], max_length=80)
        name = request.query_params.get("name", "")[:200]
        return APIResponse.success(
            {
                "slug": slug,
                "available": bool(slug) and service.slug_available(slug),
                "suggestion": service.suggest_slug(slug or name),
            }
        )


class StoreBrandingView(StoreAccessMixin, BaseAPIView):
    """Upload (multipart ``logo`` / ``banner``) or remove the store's images."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(responses={200: StoreSerializer}, tags=["stores"])
    def post(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=MANAGER_OR_OWNER)
        store = StoreService().set_branding(store=store, files=request.FILES)
        return APIResponse.success(StoreSerializer(store).data, message="Branding updated.")

    @extend_schema(responses={200: StoreSerializer}, tags=["stores"])
    def delete(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=MANAGER_OR_OWNER)
        store = StoreService().clear_branding(
            store=store, field=request.query_params.get("field", "")
        )
        return APIResponse.success(StoreSerializer(store).data, message="Image removed.")


class StoreReadinessView(StoreAccessMixin, BaseAPIView):
    """Launch checklist: what is done and what still blocks publishing."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiResponse()}, tags=["stores"])
    def get(self, request: Request, store_id) -> Response:
        return APIResponse.success(StoreService().readiness(self.load_store(store_id)))


class StorePublishView(StoreAccessMixin, BaseAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: StoreSerializer}, tags=["stores"])
    def post(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=MANAGER_OR_OWNER)
        store = StoreService().publish(store=store)
        return APIResponse.success(StoreSerializer(store).data, message="Store published.")


class StoreVerificationView(StoreAccessMixin, BaseAPIView):
    """The owner asks the platform to verify the store."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: StoreSerializer}, tags=["stores"])
    def post(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=OWNER_ONLY)
        store = StoreService().request_verification(store=store)
        return APIResponse.success(StoreSerializer(store).data, message="Verification requested.")


class StoreSettingsView(StoreAccessMixin, BaseAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: StoreSettingsSerializer}, tags=["stores"])
    def get(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id)
        return APIResponse.success(StoreSettingsSerializer(store.settings).data)

    @extend_schema(
        request=StoreSettingsSerializer, responses={200: StoreSettingsSerializer}, tags=["stores"]
    )
    def patch(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=MANAGER_OR_OWNER)
        serializer = StoreSettingsSerializer(
            instance=store.settings, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        settings_obj = StoreService().update_settings(store=store, data=serializer.validated_data)
        return APIResponse.success(
            StoreSettingsSerializer(settings_obj).data, message="Settings updated."
        )


class MyMembershipView(StoreAccessMixin, BaseAPIView):
    """The caller's own membership (role + granted permissions) for a store.
    Any active member may read it — used by the console to gate the UI."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: MembershipSerializer}, tags=["stores"])
    def get(self, request: Request, store_id) -> Response:
        self.load_store(store_id)  # any active member (superusers bypass)
        return APIResponse.success(MembershipSerializer(self.membership).data)


class MemberListCreateView(StoreAccessMixin, BaseAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: MembershipSerializer(many=True)}, tags=["stores"])
    def get(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=MANAGER_OR_OWNER)
        members = MembershipService().list_members(store)
        return APIResponse.success(MembershipSerializer(members, many=True).data)

    @extend_schema(
        request=MembershipCreateSerializer, responses={201: MembershipSerializer}, tags=["stores"]
    )
    def post(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=MANAGER_OR_OWNER)
        serializer = MembershipCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = MembershipService().add_member(
            store=store,
            email=serializer.validated_data["email"],
            role=serializer.validated_data["role"],
            permissions=serializer.validated_data.get("permissions", []),
            invited_by=request.user,
        )
        return APIResponse.success(
            MembershipSerializer(membership).data,
            message="Member added.",
            status_code=status.HTTP_201_CREATED,
        )


class MemberDetailView(StoreAccessMixin, BaseAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=MembershipUpdateSerializer, responses={200: MembershipSerializer}, tags=["stores"]
    )
    def patch(self, request: Request, store_id, member_id) -> Response:
        store = self.load_store(store_id, roles=OWNER_ONLY)
        service = MembershipService()
        membership = service.get_member(store=store, member_id=member_id)
        serializer = MembershipUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership = service.change_role(
            store=store,
            membership=membership,
            role=serializer.validated_data["role"],
            permissions=serializer.validated_data.get("permissions", []),
        )
        return APIResponse.success(MembershipSerializer(membership).data, message="Role updated.")

    @extend_schema(responses={200: OpenApiResponse()}, tags=["stores"])
    def delete(self, request: Request, store_id, member_id) -> Response:
        store = self.load_store(store_id, roles=OWNER_ONLY)
        service = MembershipService()
        membership = service.get_member(store=store, member_id=member_id)
        service.remove_member(store=store, membership=membership)
        return APIResponse.success(message="Member removed.")


class StoreLimitRequestView(StoreAccessMixin, BaseAPIView):
    """A store owner views/raises requests to lift their employee cap."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: LimitRequestSerializer(many=True)}, tags=["stores"])
    def get(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=OWNER_ONLY)
        requests = LimitRequest.objects.filter(store=store).order_by("-created_at")
        return APIResponse.success(LimitRequestSerializer(requests, many=True).data)

    @extend_schema(
        request=LimitRequestCreateSerializer,
        responses={201: LimitRequestSerializer},
        tags=["stores"],
    )
    def post(self, request: Request, store_id) -> Response:
        store = self.load_store(store_id, roles=OWNER_ONLY)
        serializer = LimitRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        req = LimitRequestService().create(
            requested_by=request.user,
            store=store,
            kind=LimitRequestKind.EMPLOYEES,
            requested_limit=serializer.validated_data["requested_limit"],
            note=serializer.validated_data.get("note", ""),
        )
        return APIResponse.success(
            LimitRequestSerializer(req).data,
            message="Request submitted.",
            status_code=status.HTTP_201_CREATED,
        )


class UserLimitRequestView(BaseAPIView):
    """A seller views/raises requests to own more stores (account-level)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: LimitRequestSerializer(many=True)}, tags=["stores"])
    def get(self, request: Request) -> Response:
        requests = LimitRequest.objects.filter(
            requested_by=request.user, kind=LimitRequestKind.STORES
        ).order_by("-created_at")
        return APIResponse.success(LimitRequestSerializer(requests, many=True).data)

    @extend_schema(
        request=LimitRequestCreateSerializer,
        responses={201: LimitRequestSerializer},
        tags=["stores"],
    )
    def post(self, request: Request) -> Response:
        serializer = LimitRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        req = LimitRequestService().create(
            requested_by=request.user,
            store=None,
            kind=LimitRequestKind.STORES,
            requested_limit=serializer.validated_data["requested_limit"],
            note=serializer.validated_data.get("note", ""),
        )
        return APIResponse.success(
            LimitRequestSerializer(req).data,
            message="Request submitted.",
            status_code=status.HTTP_201_CREATED,
        )
