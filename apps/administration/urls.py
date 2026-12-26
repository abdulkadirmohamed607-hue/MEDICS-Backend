from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    SystemSettingViewSet,
    SettingCategoriesView,
    PharmacySettingView,
)

router = DefaultRouter()

router.register(
    "settings",
    SystemSettingViewSet,
    basename="system-settings"
)

urlpatterns = [

    path(
        "categories/",
        SettingCategoriesView.as_view(),
        name="setting-categories"
    ),

    path(
        "pharmacy/",
        PharmacySettingView.as_view(),
        name="pharmacy-settings"
    ),

    path(
        "",
        include(router.urls)
    ),
]