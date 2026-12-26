from django.contrib import admin

from .models import SystemSetting, PharmacySetting


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "category",
        "is_active",
        "created_by",
        "updated_at",
    )

    list_filter = (
        "category",
        "is_active",
    )

    search_fields = (
        "name",
        "description",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(PharmacySetting)
class PharmacySettingAdmin(admin.ModelAdmin):

    list_display = (
        "pharmacy_name",
        "facility_name",
        "currency",
        "tax_rate",
        "updated_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return not PharmacySetting.objects.exists()