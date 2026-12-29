"""Stores API routes (mounted under /api/v1/stores/)."""

from django.urls import path

from apps.stores import views

app_name = "stores"

urlpatterns = [
    path("", views.StoreListCreateView.as_view(), name="store-list"),
    path("limit-requests/", views.UserLimitRequestView.as_view(), name="user-limit-requests"),
    path("templates/", views.StoreTemplatesView.as_view(), name="store-templates"),
    path("slug-check/", views.StoreSlugCheckView.as_view(), name="slug-check"),
    path("<uuid:store_id>/", views.StoreDetailView.as_view(), name="store-detail"),
    path("<uuid:store_id>/settings/", views.StoreSettingsView.as_view(), name="store-settings"),
    path("<uuid:store_id>/branding/", views.StoreBrandingView.as_view(), name="store-branding"),
    path("<uuid:store_id>/readiness/", views.StoreReadinessView.as_view(), name="store-readiness"),
    path("<uuid:store_id>/publish/", views.StorePublishView.as_view(), name="store-publish"),
    path(
        "<uuid:store_id>/verification/",
        views.StoreVerificationView.as_view(),
        name="store-verification",
    ),
    path("<uuid:store_id>/membership/", views.MyMembershipView.as_view(), name="my-membership"),
    path("<uuid:store_id>/members/", views.MemberListCreateView.as_view(), name="member-list"),
    path(
        "<uuid:store_id>/members/<uuid:member_id>/",
        views.MemberDetailView.as_view(),
        name="member-detail",
    ),
    path(
        "<uuid:store_id>/limit-requests/",
        views.StoreLimitRequestView.as_view(),
        name="limit-requests",
    ),
]
