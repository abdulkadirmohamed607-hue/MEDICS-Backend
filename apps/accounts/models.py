
from django.contrib.auth.models import AbstractUser, Permission
from django.db import models


class Role(models.Model):

    name = models.CharField(
        max_length=50,
        unique=True
    )

    description = models.TextField(
        blank=True,
        default=""
    )

    permissions = models.ManyToManyField(
        Permission,
        blank=True,
        related_name="medics_roles"
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_role"
        ordering = ["name"]

    def __str__(self):
        return self.name


class User(AbstractUser):

    employee_number = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True,
        default=""
    )

    job_title = models.CharField(
        max_length=150,
        blank=True,
        default=""
    )

    pf_number = models.CharField(
        max_length=50,
        blank=True,
        default=""
    )

    sub_department = models.CharField(
        max_length=150,
        blank=True,
        default=""
    )

    branch = models.CharField(
        max_length=150,
        blank=True,
        default=""
    )

    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users"
    )

    class Meta:
        db_table = "accounts_user"
        ordering = ["username"]

        permissions = [

            # DASHBOARD
            ("dashboard_view", "Can view dashboard"),

            # USER MANAGEMENT
            ("users_view", "Can view users"),
            ("users_add", "Can add users"),
            ("users_change", "Can edit users"),
            ("users_delete", "Can delete users"),
            ("users_assign_role", "Can assign user roles"),

            # ROLES AND PERMISSIONS
            ("roles_view", "Can view roles"),
            ("roles_add", "Can add roles"),
            ("roles_change", "Can edit roles"),
            ("roles_delete", "Can delete roles"),
            ("roles_assign_permissions", "Can assign permissions"),

            # ADMINISTRATION
            ("administration_view", "Can view administration"),
            ("settings_view", "Can view system settings"),
            ("settings_change", "Can change system settings"),
            ("audit_logs_view", "Can view audit logs"),

            # STORAGE
            ("storage_view", "Can view storage"),
            ("inventory_view", "Can view inventory"),
            ("inventory_manage", "Can manage inventory"),
            ("stock_levels_view", "Can view stock levels"),
            ("stock_taking_manage", "Can manage stock taking"),
            ("bin_card_view", "Can view bin cards"),
            ("pricing_manage", "Can manage medicine pricing"),

            # CUSTOMERS
            ("customers_view", "Can view customers"),
            ("customers_add", "Can add customers"),
            ("customers_change", "Can edit customers"),

            # BILLING
            ("billing_view", "Can view billing"),
            ("billing_create", "Can create bills"),
            ("billing_approve", "Can approve bills"),
            ("billing_send_cashier", "Can send bills to cashier"),
            ("billing_dispense", "Can dispense medicines"),

            # SALES AND POS
            ("sales_view", "Can view sales"),
            ("sales_create", "Can create sales"),
            ("sales_refund", "Can process sales refunds"),

            # REPORTS
            ("reports_view", "Can view reports"),
            ("reports_export", "Can export reports"),
        ]

    def __str__(self):
        return self.username
