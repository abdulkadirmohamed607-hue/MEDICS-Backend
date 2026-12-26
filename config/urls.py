
from django.contrib import admin
from django.urls import path, include

urlpatterns = [

    # Django Admin
    path("admin/", admin.site.urls),

    # MEDICS Accounts API
    path("api/accounts/", include("apps.accounts.urls")),

    # MEDICS Audit Logs API
    path("api/audit/", include("apps.audit.urls")),

    # MEDICS Storage API
    path("api/storage/", include("apps.storage.urls")),

    # MEDICS Administration API
    path(
        "api/administration/",
        include("apps.administration.urls")
    ),

    # MEDICS POS API
    path("api/pos/", include("apps.pos.urls")),
]
