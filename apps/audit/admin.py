from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "action",
        "module",
        "description",
        "ip_address",
        "created_at",
    )

    list_filter = (
        "action",
        "module",
        "created_at",
    )

    search_fields = (
        "user__username",
        "description",
        "module",
        "ip_address",
        "object_repr",
    )

    readonly_fields = (
        "user",
        "action",
        "module",
        "description",
        "ip_address",
        "user_agent",
        "object_id",
        "object_repr",
        "created_at",
    )

    ordering = ("-created_at",)

    list_per_page = 25

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False