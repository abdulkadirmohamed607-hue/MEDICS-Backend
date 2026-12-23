from rest_framework.permissions import BasePermission


class HasMEDICSPermission(BasePermission):
    """
    Checks whether the authenticated user has
    the required MEDICS role permission.
    """

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        required_permission = getattr(
            view,
            "required_permission",
            None
        )

        if not required_permission:
            return False

        return user.has_perm(required_permission)