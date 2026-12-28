
from rest_framework.permissions import BasePermission, SAFE_METHODS


class HasMEDICSPermission(BasePermission):

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        # Superusers have full access.
        if user.is_superuser:
            return True

        required_permission = getattr(
            view,
            "required_permission",
            None
        )

        if not required_permission:
            return False

        # Direct permission assigned to the user or through
        # the configured Django authentication backend.
        if user.has_perm(required_permission):
            return True

        # Read-only module access.
        # Module permissions must never authorize write operations.
        if request.method not in SAFE_METHODS:
            return False

        role = getattr(user, "role", None)

        if not role or not role.is_active:
            return False

        # Check permissions assigned directly to the user's role.
        def has_role_permission(permission):
            app_label, codename = permission.split(".", 1)

            return role.permissions.filter(
                codename=codename,
                content_type__app_label=app_label
            ).exists()

        # REPORTS MODULE:
        # Reports permission allows reading sales and storage
        # information required by the Reports module.
        if has_role_permission("accounts.reports_view"):

            if required_permission == "accounts.sales_view":
                return True

            if required_permission.startswith("storage.view_"):
                return True

        # STORAGE MODULE:
        # storage_view allows reading Storage endpoints.
        if (
            required_permission.startswith("storage.view_")
            and has_role_permission("accounts.storage_view")
        ):
            return True

        # BILLING MODULE:
        # billing_view allows reading billing information.
        if (
            required_permission == "accounts.billing_view"
            and has_role_permission("accounts.billing_view")
        ):
            return True

        # SALES MODULE:
        # sales_view allows reading sales information.
        if (
            required_permission == "accounts.sales_view"
            and has_role_permission("accounts.sales_view")
        ):
            return True

        return False
