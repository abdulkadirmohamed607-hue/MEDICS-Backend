from rest_framework import serializers
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):

    username = serializers.CharField(
        source="user.username",
        read_only=True,
        default="System",
    )

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "username",
            "user",
            "action",
            "module",
            "description",
            "ip_address",
            "user_agent",
            "object_id",
            "object_repr",
            "created_at",
        ]

        read_only_fields = fields