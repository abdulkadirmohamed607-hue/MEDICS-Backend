
from rest_framework import serializers

from .models import SystemSetting, PharmacySetting


class SystemSettingSerializer(serializers.ModelSerializer):

    category_label = serializers.CharField(
        source="get_category_display",
        read_only=True
    )

    active = serializers.BooleanField(
        source="is_active",
        read_only=True
    )

    createdAt = serializers.DateTimeField(
        source="created_at",
        read_only=True
    )

    class Meta:
        model = SystemSetting
        fields = [
            "id",
            "category",
            "category_label",
            "name",
            "description",
            "is_active",
            "active",
            "createdAt",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "category_label",
            "active",
            "createdAt",
            "created_at",
            "updated_at",
        ]

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Setting name is required."
            )

        return value

    def validate_category(self, value):
        if value not in dict(SystemSetting.CATEGORY_CHOICES):
            raise serializers.ValidationError(
                "Invalid setting category."
            )

        return value

    def validate(self, attrs):
        category = attrs.get(
            "category",
            getattr(self.instance, "category", None)
        )

        if category == "reorderLevel":
            existing = SystemSetting.objects.filter(
                category="reorderLevel"
            )

            if self.instance:
                existing = existing.exclude(
                    pk=self.instance.pk
                )

            if existing.exists():
                raise serializers.ValidationError({
                    "category": (
                        "Only one Reorder Level configuration is allowed."
                    )
                })

        return attrs


class PharmacySettingSerializer(serializers.ModelSerializer):

    class Meta:
        model = PharmacySetting
        fields = [
            "id",
            "pharmacy_name",
            "facility_name",
            "registration_number",
            "address",
            "phone",
            "email",
            "currency",
            "tax_rate",
            "low_stock_threshold",
            "allow_negative_stock",
            "require_prescription",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "updated_at",
        ]

    def validate_pharmacy_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Pharmacy name is required."
            )

        return value

    def validate_tax_rate(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError(
                "Tax rate must be between 0 and 100."
            )

        return value
