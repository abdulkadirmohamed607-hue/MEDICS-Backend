from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import HasMEDICSPermission
from apps.audit.models import AuditLog

from .models import SystemSetting, PharmacySetting
from .serializers import (
    SystemSettingSerializer,
    PharmacySettingSerializer,
)


def create_audit_log(request, action, description, module, obj=None):
    """
    Record administration activities in the existing audit table.
    """

    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    ip_address = (
        forwarded_for.split(",")[0].strip()
        if forwarded_for
        else request.META.get("REMOTE_ADDR")
    )

    AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        module=module,
        description=description,
        ip_address=ip_address,
        user_agent=request.META.get("HTTP_USER_AGENT", ""),
        object_id=str(obj.pk) if obj else "",
        object_repr=str(obj)[:255] if obj else ""
    )


class SystemSettingViewSet(viewsets.ModelViewSet):

    serializer_class = SystemSettingSerializer

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    queryset = SystemSetting.objects.all()

    def get_queryset(self):
        queryset = SystemSetting.objects.all()

        category = self.request.query_params.get("category")

        if category:
            queryset = queryset.filter(category=category)

        search = self.request.query_params.get("search")

        if search:
            queryset = queryset.filter(name__icontains=search.strip())

        active = self.request.query_params.get("active")

        if active is not None:
            if active.lower() in ["true", "1"]:
                queryset = queryset.filter(is_active=True)
            elif active.lower() in ["false", "0"]:
                queryset = queryset.filter(is_active=False)

        return queryset.order_by("category", "name")

    def get_permissions(self):
        self.required_permission = (
            "accounts.settings_view"
            if self.action in ["list", "retrieve"]
            else "accounts.settings_change"
        )

        return super().get_permissions()

    def perform_create(self, serializer):
        with transaction.atomic():
            instance = serializer.save(
                created_by=self.request.user,
                updated_by=self.request.user
            )

            create_audit_log(
                self.request,
                "CREATE",
                f"Created system setting: {instance.name}",
                "Administration - System Settings",
                instance
            )

    def perform_update(self, serializer):
        with transaction.atomic():
            instance = serializer.save(
                updated_by=self.request.user
            )

            create_audit_log(
                self.request,
                "UPDATE",
                f"Updated system setting: {instance.name}",
                "Administration - System Settings",
                instance
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            name = instance.name
            object_id = instance.pk

            create_audit_log(
                self.request,
                "DELETE",
                f"Deleted system setting: {name}",
                "Administration - System Settings",
                instance
            )

            instance.delete()

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()

        if "active" in request.data:
            active_value = request.data.get("active")

            if not isinstance(active_value, bool):
                return Response(
                    {"active": ["A boolean value is required."]},
                    status=status.HTTP_400_BAD_REQUEST
                )

            request_data = request.data.copy()
            request_data["is_active"] = active_value

            serializer = self.get_serializer(
                instance,
                data=request_data,
                partial=True
            )

            serializer.is_valid(raise_exception=True)

            updated = serializer.save(
                updated_by=request.user
            )

            create_audit_log(
                request,
                "UPDATE",
                (
                    f"{'Activated' if active_value else 'Deactivated'} "
                    f"system setting: {updated.name}"
                ),
                "Administration - System Settings",
                updated
            )

            return Response(
                self.get_serializer(updated).data
            )

        return super().partial_update(request, *args, **kwargs)


class SettingCategoriesView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    required_permission = "accounts.settings_view"

    def get(self, request):
        categories = [
            {
                "key": key,
                "label": label,
                "records_count": SystemSetting.objects.filter(
                    category=key
                ).count(),
                "active_count": SystemSetting.objects.filter(
                    category=key,
                    is_active=True
                ).count()
            }
            for key, label in SystemSetting.CATEGORY_CHOICES
        ]

        return Response(categories)


class PharmacySettingView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    def get_permissions(self):
        self.required_permission = (
            "accounts.settings_view"
            if self.request.method == "GET"
            else "accounts.settings_change"
        )

        return super().get_permissions()

    def get_object(self):
        instance, _ = PharmacySetting.objects.get_or_create(pk=1)
        return instance

    def get(self, request):
        instance = self.get_object()

        return Response(
            PharmacySettingSerializer(instance).data
        )

    @transaction.atomic
    def put(self, request):
        return self.save_settings(request)

    @transaction.atomic
    def patch(self, request):
        return self.save_settings(request, partial=True)

    def save_settings(self, request, partial=False):
        instance = self.get_object()

        serializer = PharmacySettingSerializer(
            instance,
            data=request.data,
            partial=partial
        )

        serializer.is_valid(raise_exception=True)

        updated = serializer.save(
            updated_by=request.user
        )

        create_audit_log(
            request,
            "UPDATE",
            "Updated pharmacy configuration settings.",
            "Administration - Pharmacy Settings",
            updated
        )

        return Response(
            PharmacySettingSerializer(updated).data,
            status=status.HTTP_200_OK
        )