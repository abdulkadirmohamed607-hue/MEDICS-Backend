
from django.contrib.auth.models import Permission
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .models import User, Role
from .serializers import (
    UserSerializer,
    RoleSerializer,
    MEDICSTokenObtainPairSerializer,
)
from .permissions import HasMEDICSPermission

from apps.audit.utils import create_audit_log


# =========================================================
# JWT LOGIN API
# =========================================================

class MEDICSLoginView(TokenObtainPairView):

    serializer_class = MEDICSTokenObtainPairSerializer

    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):

        response = super().post(request, *args, **kwargs)

        if response.status_code == status.HTTP_200_OK:

            username = request.data.get("username")

            try:
                user = User.objects.get(username=username)

                create_audit_log(
                    request=request,
                    user=user,
                    action="LOGIN",
                    module="Authentication",
                    description="User logged into MEDICS successfully.",
                    obj=user,
                )

            except User.DoesNotExist:
                pass

        return response


# =========================================================
# JWT LOGOUT API
# =========================================================

class MEDICSLogoutView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)

            # Verify token belongs to authenticated user
            if str(token.get("user_id")) != str(request.user.pk):
                return Response(
                    {"detail": "Invalid refresh token."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Blacklist refresh token
            token.blacklist()

            # Record logout activity
            create_audit_log(
                request=request,
                action="LOGOUT",
                module="Authentication",
                description="User logged out of MEDICS successfully.",
                obj=request.user,
            )

            return Response(
                {"message": "Logout successful."},
                status=status.HTTP_200_OK,
            )

        except TokenError:
            return Response(
                {"detail": "Invalid or blacklisted refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )


# =========================================================
# CURRENT USER PROFILE API
# =========================================================

class MyProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        serializer = UserSerializer(request.user)

        return Response(serializer.data)


# =========================================================
# USER LIST API
# =========================================================

class UserListCreateView(generics.ListCreateAPIView):

    serializer_class = UserSerializer

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    def get_queryset(self):

        return User.objects.select_related(
            "role"
        ).order_by("username")

    def get_permissions(self):

        self.required_permission = (
            "accounts.users_add"
            if self.request.method == "POST"
            else "accounts.users_view"
        )

        return super().get_permissions()


# =========================================================
# USER DETAIL API
# =========================================================

class UserDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = UserSerializer

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    def get_queryset(self):

        return User.objects.select_related("role")

    def get_permissions(self):

        permission_map = {
            "GET": "accounts.users_view",
            "PUT": "accounts.users_change",
            "PATCH": "accounts.users_change",
            "DELETE": "accounts.users_delete",
        }

        self.required_permission = permission_map.get(
            self.request.method
        )

        return super().get_permissions()


# =========================================================
# ROLE LIST API
# =========================================================

class RoleListCreateView(generics.ListCreateAPIView):

    serializer_class = RoleSerializer

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    queryset = Role.objects.all().order_by("name")

    def get_permissions(self):

        self.required_permission = (
            "accounts.roles_add"
            if self.request.method == "POST"
            else "accounts.roles_view"
        )

        return super().get_permissions()


# =========================================================
# ROLE DETAIL API
# =========================================================

class RoleDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = RoleSerializer

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    queryset = Role.objects.all()

    def get_permissions(self):

        permission_map = {
            "GET": "accounts.roles_view",
            "PUT": "accounts.roles_change",
            "PATCH": "accounts.roles_change",
            "DELETE": "accounts.roles_delete",
        }

        self.required_permission = permission_map.get(
            self.request.method
        )

        return super().get_permissions()


# =========================================================
# PERMISSION CATALOG API
# =========================================================

class PermissionListView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    required_permission = "accounts.roles_view"

    def get(self, request):

        permissions = Permission.objects.filter(
            content_type__app_label="accounts"
        ).select_related(
            "content_type"
        ).order_by("codename")

        data = [
            {
                "id": permission.id,
                "name": permission.name,
                "codename": permission.codename,
                "app_label": permission.content_type.app_label,
                "full_name": (
                    f"{permission.content_type.app_label}."
                    f"{permission.codename}"
                ),
            }
            for permission in permissions
        ]

        return Response(data)


# =========================================================
# ASSIGN ROLE PERMISSIONS API
# =========================================================

class AssignRolePermissionsView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    required_permission = "accounts.roles_assign_permissions"

    def post(self, request, pk):

        role = get_object_or_404(Role, pk=pk)

        permission_ids = request.data.get("permission_ids", [])

        # Validate list
        if not isinstance(permission_ids, list):
            return Response(
                {"detail": "permission_ids must be a list."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate integer IDs
        if any(
            not isinstance(permission_id, int)
            or isinstance(permission_id, bool)
            for permission_id in permission_ids
        ):
            return Response(
                {"detail": "All permission IDs must be integers."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Prevent duplicate IDs
        if len(permission_ids) != len(set(permission_ids)):
            return Response(
                {"detail": "Duplicate permission IDs are not allowed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Only allow MEDICS accounts permissions
        permissions = Permission.objects.filter(
            id__in=permission_ids,
            content_type__app_label="accounts",
        ).select_related("content_type")

        if permissions.count() != len(permission_ids):
            return Response(
                {"detail": "One or more permissions are invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Update role permissions
        role.permissions.set(permissions)

        return Response(
            {
                "message": "Role permissions updated successfully.",
                "role": role.name,
                "permissions": RoleSerializer(role).data["permissions"],
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# CHANGE USER ROLE API
# =========================================================

class AssignUserRoleView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    required_permission = "accounts.users_assign_role"

    def post(self, request, pk):

        user = get_object_or_404(User, pk=pk)

        role_id = request.data.get("role_id")

        # Validate role ID
        if role_id is None or role_id == "":
            return Response(
                {"detail": "role_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            if isinstance(role_id, bool):
                raise ValueError

            role_id = int(role_id)

            if role_id <= 0:
                raise ValueError

        except (TypeError, ValueError):
            return Response(
                {"detail": "Invalid role ID."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Get active role only
        role = get_object_or_404(
            Role,
            pk=role_id,
            is_active=True,
        )

        # Only superuser can assign Admin role
        if role.name.strip().lower() == "admin":

            if not request.user.is_superuser:
                return Response(
                    {
                        "detail": (
                            "Only a superuser can assign the Admin role."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        # Assign role
        user.role = role

        user.save(update_fields=["role"])

        return Response(
            {
                "message": "User role assigned successfully.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
