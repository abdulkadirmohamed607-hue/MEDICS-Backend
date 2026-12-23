
from django.contrib.auth.backends import BaseBackend


class RolePermissionBackend(BaseBackend):

    def has_perm(self, user_obj, perm, obj=None):

        if not user_obj.is_active:
            return False

        if user_obj.is_superuser:
            return True

        if obj is not None:
            return False

        if not getattr(user_obj, "role_id", None):
            return False

        role = user_obj.role

        if not role.is_active:
            return False

        try:
            app_label, codename = perm.split(".", 1)
        except ValueError:
            return False

        return role.permissions.filter(
            content_type__app_label=app_label,
            codename=codename
        ).exists()
