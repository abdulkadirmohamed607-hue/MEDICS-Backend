
from django.urls import path

from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    MEDICSLoginView,
    MEDICSLogoutView,
    MyProfileView,
    UserListCreateView,
    UserDetailView,
    RoleListCreateView,
    RoleDetailView,
    PermissionListView,
    AssignRolePermissionsView,
    AssignUserRoleView,
)

urlpatterns = [

    # =====================================================
    # AUTHENTICATION
    # =====================================================

    path(
        "login/",
        MEDICSLoginView.as_view(),
        name="medics-login",
    ),

    path(
        "logout/",
        MEDICSLogoutView.as_view(),
        name="medics-logout",
    ),

    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh",
    ),

    # =====================================================
    # USER PROFILE
    # =====================================================

    path(
        "profile/",
        MyProfileView.as_view(),
        name="my-profile",
    ),

    # =====================================================
    # USER MANAGEMENT
    # =====================================================

    path(
        "users/",
        UserListCreateView.as_view(),
        name="user-list-create",
    ),

    path(
        "users/<int:pk>/",
        UserDetailView.as_view(),
        name="user-detail",
    ),

    path(
        "users/<int:pk>/assign-role/",
        AssignUserRoleView.as_view(),
        name="assign-user-role",
    ),

    # =====================================================
    # ROLE MANAGEMENT
    # =====================================================

    path(
        "roles/",
        RoleListCreateView.as_view(),
        name="role-list-create",
    ),

    path(
        "roles/<int:pk>/",
        RoleDetailView.as_view(),
        name="role-detail",
    ),

    path(
        "roles/<int:pk>/permissions/",
        AssignRolePermissionsView.as_view(),
        name="assign-role-permissions",
    ),

    # =====================================================
    # PERMISSIONS
    # =====================================================

    path(
        "permissions/",
        PermissionListView.as_view(),
        name="permission-list",
    ),
]
