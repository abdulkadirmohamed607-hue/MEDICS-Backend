
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User, Role


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "description",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "description",
    )

    filter_horizontal = (
        "permissions",
    )

    ordering = ("name",)


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        "username",
        "email",
        "employee_number",
        "phone_number",
        "job_title",
        "role",
        "is_staff",
        "is_active",
    )

    list_filter = (
        "role",
        "is_staff",
        "is_superuser",
        "is_active",
    )

    search_fields = (
        "username",
        "email",
        "employee_number",
        "phone_number",
        "first_name",
        "last_name",
    )

    ordering = ("username",)

    fieldsets = UserAdmin.fieldsets + (
        (
            "MEDICS Employee Information",
            {
                "fields": (
                    "employee_number",
                    "phone_number",
                    "job_title",
                    "pf_number",
                    "sub_department",
                    "branch",
                    "role",
                )
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "MEDICS Employee Information",
            {
                "fields": (
                    "employee_number",
                    "phone_number",
                    "job_title",
                    "pf_number",
                    "sub_department",
                    "branch",
                    "role",
                )
            },
        ),
    )
