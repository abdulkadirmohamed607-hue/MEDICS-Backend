
from django.conf import settings
from django.db import models


class SystemSetting(models.Model):

    CATEGORY_CHOICES = [
        ("transactionTypes", "Transaction Types"),
        ("sponsors", "Sponsors"),
        ("medicineCategories", "Medicine Categories"),
        ("units", "Medicine Units"),
        ("dispensingLocations", "Dispensing Locations"),
        ("subDepartments", "Sub Departments"),
        ("billingTypes", "Billing Types"),
        ("checkInTypes", "Check-in Types"),
        ("consultants", "Consultants"),
        ("clinics", "Clinics"),
        ("reorderLevel", "Reorder Level"),
    ]

    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        db_index=True
    )

    name = models.CharField(max_length=150)

    description = models.TextField(
        blank=True,
        default=""
    )

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_system_settings"
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_system_settings"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "administration_system_settings"
        ordering = ["category", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["category", "name"],
                name="unique_system_setting_category_name"
            )
        ]

    def __str__(self):
        return f"{self.get_category_display()} - {self.name}"


class PharmacySetting(models.Model):

    pharmacy_name = models.CharField(
        max_length=150,
        default="MEDICS Pharmacy"
    )

    facility_name = models.CharField(
        max_length=200,
        blank=True,
        default=""
    )

    registration_number = models.CharField(
        max_length=100,
        blank=True,
        default=""
    )

    address = models.TextField(
        blank=True,
        default=""
    )

    phone = models.CharField(
        max_length=30,
        blank=True,
        default=""
    )

    email = models.EmailField(
        blank=True,
        default=""
    )

    currency = models.CharField(
        max_length=10,
        default="TZS"
    )

    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    low_stock_threshold = models.PositiveIntegerField(default=10)

    allow_negative_stock = models.BooleanField(default=False)

    require_prescription = models.BooleanField(default=True)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_pharmacy_settings"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "administration_pharmacy_settings"
        verbose_name = "Pharmacy Setting"
        verbose_name_plural = "Pharmacy Settings"

    def __str__(self):
        return self.pharmacy_name
