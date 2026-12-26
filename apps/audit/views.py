
from django.db.models import Q

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import HasMEDICSPermission

from .models import AuditLog
from .serializers import AuditLogSerializer


# =========================================================
# AUDIT LOGS LIST API
# =========================================================

class AuditLogListView(generics.ListAPIView):

    serializer_class = AuditLogSerializer

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    required_permission = "accounts.audit_logs_view"

    def get_queryset(self):

        queryset = AuditLog.objects.select_related(
            "user"
        ).all()

        # =================================================
        # FILTER BY ACTION
        # =================================================

        action = self.request.query_params.get("action")

        if action:
            queryset = queryset.filter(
                action=action.strip().upper()
            )

        # =================================================
        # FILTER BY MODULE
        # =================================================

        module = self.request.query_params.get("module")

        if module:
            queryset = queryset.filter(
                module__iexact=module.strip()
            )

        # =================================================
        # SEARCH
        # =================================================

        search = self.request.query_params.get("search")

        if search:
            search = search.strip()

            queryset = queryset.filter(
                Q(user__username__icontains=search)
                | Q(description__icontains=search)
                | Q(object_repr__icontains=search)
                | Q(module__icontains=search)
                | Q(action__icontains=search)
            )

        return queryset.order_by("-created_at")
