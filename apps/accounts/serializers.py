
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User, Role


# =========================================================
# ROLE SERIALIZER
# =========================================================

class RoleSerializer(serializers.ModelSerializer):

    permissions = serializers.SerializerMethodField()

    class Meta:
        model = Role

        fields = [
            "id",
            "name",
            "description",
            "permissions",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def get_permissions(self, obj):

        return [
            f"{permission.content_type.app_label}.{permission.codename}"
            for permission in obj.permissions.select_related(
                "content_type"
            ).all()
        ]


# =========================================================
# USER SERIALIZER
# =========================================================

class UserSerializer(serializers.ModelSerializer):

    # Role ID is now READ ONLY
    role_id = serializers.PrimaryKeyRelatedField(
        source="role",
        read_only=True,
    )

    role_name = serializers.CharField(
        source="role.name",
        read_only=True,
        default=None,
    )

    permissions = serializers.SerializerMethodField()

    password = serializers.CharField(
        write_only=True,
        required=False,
        min_length=8,
    )

    class Meta:
        model = User

        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "employee_number",
            "phone_number",
            "job_title",
            "pf_number",
            "sub_department",
            "branch",
            "role_id",
            "role_name",
            "permissions",
            "is_active",
            "password",
            "date_joined",
        ]

        read_only_fields = [
            "id",
            "date_joined",
        ]

    def get_permissions(self, obj):

        if not obj.role or not obj.role.is_active:
            return []

        return [
            f"{permission.content_type.app_label}.{permission.codename}"
            for permission in obj.role.permissions.select_related(
                "content_type"
            ).all()
        ]

    # -----------------------------------------------------
    # CREATE USER
    # -----------------------------------------------------

    def create(self, validated_data):

        password = validated_data.pop("password", None)

        if not password:
            raise serializers.ValidationError({
                "password": "Password is required when creating a user."
            })

        # User is created without assigning a role here.
        user = User.objects.create_user(
            password=password,
            **validated_data
        )

        return user

    # -----------------------------------------------------
    # UPDATE USER
    # -----------------------------------------------------

    def update(self, instance, validated_data):

        password = validated_data.pop("password", None)

        for attribute, value in validated_data.items():
            setattr(instance, attribute, value)

        if password:
            instance.set_password(password)

        instance.save()

        return instance


# =========================================================
# MEDICS JWT TOKEN SERIALIZER
# =========================================================

class MEDICSTokenObtainPairSerializer(TokenObtainPairSerializer):

    @classmethod
    def get_token(cls, user):

        token = super().get_token(user)

        token["username"] = user.username
        token["role"] = user.role.name if user.role else None

        return token

    def validate(self, attrs):

        data = super().validate(attrs)

        data["user"] = UserSerializer(self.user).data

        return data
