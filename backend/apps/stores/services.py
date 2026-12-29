"""Application services for the stores app."""

from __future__ import annotations

from django.utils import timezone

from apps.accounts.repositories import UserRepository
from apps.core.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from apps.core.images import BANNER_SIDE, LOGO_SIDE, process_upload
from apps.core.services import BaseService, atomic
from apps.core.slugs import latin_slug
from apps.stores.models import (
    LimitRequest,
    LimitRequestKind,
    LimitRequestStatus,
    Store,
    StoreMembership,
    StoreRole,
    StoreSettings,
    StoreStatus,
)
from apps.stores.repositories import StoreMembershipRepository, StoreRepository
from apps.stores.templates_catalog import STORE_TEMPLATES

_UPDATABLE_STORE_FIELDS = (
    "name",
    "name_en",
    "description",
    "description_en",
    "email",
    "phone",
    "currency",
    "language",
    "timezone",
    "country",
    "city",
    "tagline",
    "tagline_en",
    "business_type",
    "accent_color",
    "shipping_policy",
    "return_policy",
)
_BRANDING = {"logo": LOGO_SIDE, "banner": BANNER_SIDE}
# Paths the SPA (or a likely future page) owns; a store must not shadow them.
_RESERVED_SLUGS = {"admin", "seller", "api", "auth", "store", "stores", "support", "new"}
_MANAGEABLE_ROLES = {StoreRole.MANAGER, StoreRole.EMPLOYEE}


class StoreService(BaseService):
    def __init__(
        self,
        *,
        store_repo: StoreRepository | None = None,
        membership_repo: StoreMembershipRepository | None = None,
    ) -> None:
        self.store_repo = store_repo or StoreRepository()
        self.membership_repo = membership_repo or StoreMembershipRepository()

    @atomic
    def create_store(self, *, owner, data: dict, enforce_limit: bool = True) -> Store:
        if enforce_limit and self.store_repo.owned_count(owner) >= owner.max_stores:
            raise ValidationError(
                f"Store limit reached ({owner.max_stores}). "
                "Contact the platform admin to raise it.",
                code="store_limit_reached",
            )
        requested = latin_slug(data.get("slug", ""))
        if requested and not self.slug_available(requested):
            raise ConflictError("This store address is already taken.", code="slug_taken")
        slug = requested or self._unique_slug(data.get("name_en") or data["name"])
        business_type = data.get("business_type") or "general"
        template = STORE_TEMPLATES.get(business_type, STORE_TEMPLATES["general"])
        store = self.store_repo.create(
            name=data["name"],
            name_en=data.get("name_en", ""),
            slug=slug,
            owner=owner,
            description=data.get("description", ""),
            description_en=data.get("description_en", ""),
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            currency=data.get("currency", "EGP"),
            language=data.get("language", "en"),
            timezone=data.get("timezone", "UTC"),
            country=data.get("country", ""),
            city=data.get("city", ""),
            tagline=data.get("tagline", ""),
            tagline_en=data.get("tagline_en", ""),
            business_type=business_type,
            accent_color=data.get("accent_color") or template["accent_color"],
            shipping_policy=data.get("shipping_policy", ""),
            return_policy=data.get("return_policy", ""),
            status=StoreStatus.DRAFT,
        )
        StoreSettings.objects.create(store=store)
        self.membership_repo.create(store=store, user=owner, role=StoreRole.OWNER, is_active=True)
        if data.get("with_starter_categories"):
            self._add_starter_categories(store=store, template=template)
        if data.get("shipping_price") is not None:
            self._add_flat_shipping(
                store=store, price=data["shipping_price"], free_over=data.get("shipping_free_over")
            )
        return store

    @staticmethod
    def _add_starter_categories(*, store: Store, template: dict) -> None:
        from apps.catalog.services import CatalogService

        for position, (name, name_en) in enumerate(template["categories"]):
            CatalogService().create_category(
                store=store, data={"name": name, "name_en": name_en, "position": position}
            )

    @staticmethod
    def _add_flat_shipping(*, store: Store, price, free_over) -> None:
        from apps.shipping.services import ShippingService

        service = ShippingService()
        zone = service.create_zone(
            store=store, data={"name": "Default", "is_default": True, "countries": []}
        )
        service.add_method(
            store=store,
            zone=zone,
            data={"name": "توصيل عادي", "price": price, "free_over": free_over},
        )

    # --- Branding ---
    def set_branding(self, *, store: Store, files: dict) -> Store:
        """Store an optimised logo and/or banner, replacing the previous file."""
        images = {
            field: process_upload(files[field], max_side=side, field=field)
            for field, side in _BRANDING.items()
            if files.get(field) is not None
        }
        if not images:
            raise ValidationError("Send a logo or a banner image.", code="no_image")
        previous = [getattr(store, field).name for field in images if getattr(store, field)]
        storage = store._meta.get_field("logo").storage
        for field, content in images.items():
            getattr(store, field).save(content.name, content, save=False)
        store.save(update_fields=[*images, "updated_at"])
        for name in previous:
            storage.delete(name)
        return store

    def clear_branding(self, *, store: Store, field: str) -> Store:
        if field not in _BRANDING:
            raise ValidationError("Unknown branding field.", code="unknown_field")
        if getattr(store, field):
            getattr(store, field).delete(save=False)
            setattr(store, field, None)
            store.save(update_fields=[field, "updated_at"])
        return store

    # --- Launch ---
    def readiness(self, store: Store) -> dict:
        """What is done / missing before the store can go live. Only the
        ``required`` steps block publishing; the rest are recommendations."""
        from apps.catalog.models import Product, ProductStatus
        from apps.shipping.models import ShippingMethod

        products = Product.all_objects.filter(
            store=store, status=ProductStatus.PUBLISHED, is_deleted=False
        )
        steps = [
            ("product", True, products.exists()),
            (
                "shipping",
                True,
                ShippingMethod.all_objects.filter(store=store, is_deleted=False).exists(),
            ),
            ("logo", False, bool(store.logo)),
            ("banner", False, bool(store.banner)),
            ("description", False, bool(store.description)),
            ("contact", False, bool(store.phone or store.email)),
            ("policies", False, bool(store.return_policy and store.shipping_policy)),
        ]
        return {
            "status": store.status,
            "can_publish": all(done for _, required, done in steps if required),
            "progress": round(100 * sum(done for *_, done in steps) / len(steps)),
            "steps": [{"key": k, "required": r, "done": d} for k, r, d in steps],
        }

    def publish(self, *, store: Store) -> Store:
        if store.status in {StoreStatus.SUSPENDED, StoreStatus.CLOSED}:
            raise ValidationError(
                "Only a draft store can be published here.", code="store_not_draft"
            )
        report = self.readiness(store)
        if not report["can_publish"]:
            missing = [s["key"] for s in report["steps"] if s["required"] and not s["done"]]
            raise ValidationError(
                "Finish the required steps before publishing.",
                code="store_not_ready",
                errors={"missing": missing},
            )
        store.status = StoreStatus.ACTIVE
        store.save(update_fields=["status", "updated_at"])
        return store

    def request_verification(self, *, store: Store) -> Store:
        if store.is_verified:
            raise ConflictError("This store is already verified.", code="already_verified")
        if store.verification_requested_at is None:
            store.verification_requested_at = timezone.now()
            store.save(update_fields=["verification_requested_at", "updated_at"])
        return store

    @atomic
    def set_platform_status(self, *, store: Store, status: str) -> Store:
        """Status change by the platform team; a suspension holds until they lift it."""
        store.status = status
        store.suspended_by_platform = status == StoreStatus.SUSPENDED
        store.save(update_fields=["status", "suspended_by_platform", "updated_at"])
        return store

    def _change_status(self, *, store: Store, status: str) -> None:
        """Status change by the store itself: publish, pause and resume."""
        if status == store.status:
            return
        if store.is_locked_by_platform:
            raise PermissionDeniedError(
                "The platform team suspended this store. Contact support.",
                code="store_locked",
            )
        if status not in (StoreStatus.ACTIVE, StoreStatus.SUSPENDED):
            raise ValidationError("This status cannot be set here.", code="invalid_status")
        if store.status == StoreStatus.DRAFT:
            self.publish(store=store)  # same checklist as the publish button
        store.status = status

    @atomic
    def update_store(self, *, store: Store, data: dict) -> Store:
        data = dict(data)
        if "status" in data:
            self._change_status(store=store, status=data.pop("status"))
        for field in _UPDATABLE_STORE_FIELDS:
            if field in data:
                setattr(store, field, data[field])
        store.save()
        return store

    def delete_store(self, *, store: Store) -> None:
        store.delete()  # soft delete

    @atomic
    def update_settings(self, *, store: Store, data: dict) -> StoreSettings:
        settings_obj = store.settings
        for field, value in data.items():
            setattr(settings_obj, field, value)
        settings_obj.save()
        return settings_obj

    def slug_available(self, slug: str) -> bool:
        return slug not in _RESERVED_SLUGS and not self.store_repo.slug_exists(slug)

    def suggest_slug(self, text: str) -> str:
        """A free, readable address derived from ``text``."""
        return self._unique_slug(text)

    def _unique_slug(self, name: str) -> str:
        base = latin_slug(name) or "store"
        slug = base
        suffix = 1
        while not self.slug_available(slug):
            suffix += 1
            slug = f"{base}-{suffix}"
        return slug


class MembershipService(BaseService):
    def __init__(
        self,
        *,
        membership_repo: StoreMembershipRepository | None = None,
        user_repo: UserRepository | None = None,
    ) -> None:
        self.repo = membership_repo or StoreMembershipRepository()
        self.user_repo = user_repo or UserRepository()

    def list_members(self, store: Store):
        return self.repo.members(store)

    def get_member(self, *, store: Store, member_id) -> StoreMembership:
        membership = self.repo.get_or_none(id=member_id, store=store)
        if membership is None:
            raise NotFoundError("Membership not found.")
        return membership

    @atomic
    def add_member(
        self, *, store: Store, email: str, role: str, invited_by, permissions=None
    ) -> StoreMembership:
        self._assert_manageable_role(role)
        perms = self._perms_for(role, permissions)
        user = self.user_repo.get_by_email(email)
        if user is None:
            raise ValidationError(
                "No user found with this email address.",
                code="user_not_found",
                errors={"email": ["No user found with this email address."]},
            )
        existing = self.repo.get_membership(store=store, user=user)
        if existing is not None:
            if existing.is_deleted:
                # Re-activating a former member counts as adding an employee again.
                if role == StoreRole.EMPLOYEE:
                    self._assert_employee_capacity(store)
                existing.restore()
                existing.role = role
                existing.permissions = perms
                existing.is_active = True
                existing.invited_by = invited_by
                existing.save(
                    update_fields=["role", "permissions", "is_active", "invited_by", "updated_at"]
                )
                return existing
            raise ConflictError(
                "This user is already a member of the store.", code="already_member"
            )
        if role == StoreRole.EMPLOYEE:
            self._assert_employee_capacity(store)
        return self.repo.create(
            store=store,
            user=user,
            role=role,
            permissions=perms,
            is_active=True,
            invited_by=invited_by,
        )

    @staticmethod
    def _perms_for(role: str, permissions) -> list:
        # Only employees carry a permission set; managers/owners write everything.
        return list(permissions or []) if role == StoreRole.EMPLOYEE else []

    def _assert_employee_capacity(self, store: Store) -> None:
        cap = store.settings.max_employees
        if self.repo.employee_count(store) >= cap:
            raise ValidationError(
                f"Employee limit reached ({cap}). Ask the platform admin to raise it.",
                code="employee_limit_reached",
                errors={"role": [f"Employee limit reached ({cap})."]},
            )

    @atomic
    def change_role(
        self, *, store: Store, membership: StoreMembership, role: str, permissions=None
    ) -> StoreMembership:
        if membership.user_id == store.owner_id:
            raise ValidationError(
                "The store owner's role cannot be changed.", code="owner_immutable"
            )
        self._assert_manageable_role(role)
        if role == StoreRole.EMPLOYEE and membership.role != StoreRole.EMPLOYEE:
            self._assert_employee_capacity(store)
        membership.role = role
        membership.permissions = self._perms_for(role, permissions)
        membership.save(update_fields=["role", "permissions", "updated_at"])
        return membership

    @atomic
    def remove_member(self, *, store: Store, membership: StoreMembership) -> None:
        if membership.user_id == store.owner_id:
            raise ValidationError("The store owner cannot be removed.", code="owner_immutable")
        membership.delete()  # soft delete

    @staticmethod
    def _assert_manageable_role(role: str) -> None:
        if role not in _MANAGEABLE_ROLES:
            raise ValidationError(
                "Role must be 'manager' or 'employee'.",
                code="invalid_role",
                errors={"role": ["Role must be 'manager' or 'employee'."]},
            )


class LimitRequestService(BaseService):
    """Seller-raised requests to lift a cap; a platform admin approves/rejects."""

    @atomic
    def create(self, *, requested_by, store, kind, requested_limit, note=""):
        if kind == LimitRequestKind.EMPLOYEES:
            current = store.settings.max_employees
            pending_qs = LimitRequest.objects.filter(
                store=store, kind=kind, status=LimitRequestStatus.PENDING
            )
        else:
            current = requested_by.max_stores
            pending_qs = LimitRequest.objects.filter(
                requested_by=requested_by, kind=kind, status=LimitRequestStatus.PENDING
            )
        if requested_limit <= current:
            raise ValidationError(
                "The requested limit must be higher than the current one.",
                code="invalid_limit",
                errors={"requested_limit": ["Must be higher than the current limit."]},
            )
        if pending_qs.exists():
            raise ConflictError("A pending request already exists.", code="request_pending")
        return LimitRequest.objects.create(
            requested_by=requested_by,
            store=store,
            kind=kind,
            current_limit=current,
            requested_limit=requested_limit,
            note=note,
        )

    @atomic
    def approve(self, *, request_obj, resolver):
        self._assert_pending(request_obj)
        if request_obj.kind == LimitRequestKind.EMPLOYEES:
            settings_obj = request_obj.store.settings
            settings_obj.max_employees = request_obj.requested_limit
            settings_obj.save(update_fields=["max_employees", "updated_at"])
        else:
            owner = request_obj.requested_by
            owner.max_stores = request_obj.requested_limit
            owner.save(update_fields=["max_stores", "updated_at"])
        return self._resolve(request_obj, LimitRequestStatus.APPROVED, resolver)

    @atomic
    def reject(self, *, request_obj, resolver):
        self._assert_pending(request_obj)
        return self._resolve(request_obj, LimitRequestStatus.REJECTED, resolver)

    @staticmethod
    def _assert_pending(request_obj) -> None:
        if request_obj.status != LimitRequestStatus.PENDING:
            raise ValidationError(
                "This request has already been resolved.", code="already_resolved"
            )

    @staticmethod
    def _resolve(request_obj, status, resolver):
        request_obj.status = status
        request_obj.resolved_by = resolver
        request_obj.resolved_at = timezone.now()
        request_obj.save(update_fields=["status", "resolved_by", "resolved_at", "updated_at"])
        return request_obj
