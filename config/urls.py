from django.contrib import admin
from django.urls import path, include

urlpatterns = [

    # Django Admin
    path("admin/", admin.site.urls),

    # MEDICS Accounts API
    path("api/accounts/", include("apps.accounts.urls")),

    # MEDICS Audit Logs API
    path("api/audit/", include("apps.audit.urls")),

]