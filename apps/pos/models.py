
import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.storage.models import Medicine


def generate_number(prefix):
    """Generate unique MEDICS transaction numbers."""
    return f"{prefix}-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"


class Customer(models.Model):

    GENDER_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    ]

    BILLING_TYPE_CHOICES = [
        ("Cash", "Cash"),
        ("Credit", "Credit"),
        ("Insurance", "Insurance"),
    ]

    patient_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )

    name = models.CharField(max_length=255)

    age = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    gender = models.CharField(
        max_length=20,
        choices=GENDER_CHOICES,
        blank=True
    )

    phone = models.CharField(
        max_length=30,
        blank=True
    )

    sponsor = models.CharField(
        max_length=150,
        blank=True
    )

    billing_type = models.CharField(
        max_length=30,
        choices=BILLING_TYPE_CHOICES,
        default="Cash"
    )

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pos_customers_created"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pos_customers"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.patient_number:
            self.patient_number = generate_number("MED-CUS")

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patient_number} - {self.name}"


class CustomerBilling(models.Model):

    STATUS_CHOICES = [
        ("Not Approved", "Not Approved"),
        ("Approved", "Approved"),
        ("Not Dispensed", "Not Dispensed"),
        ("Partially Dispensed", "Partially Dispensed"),
        ("Sent to Cashier", "Sent to Cashier"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="billings"
    )

    billing_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )

    sub_department = models.CharField(
        max_length=150,
        blank=True
    )

    billing_type = models.CharField(
        max_length=50,
        blank=True
    )

    sponsor = models.CharField(
        max_length=150,
        blank=True
    )

    check_in_type = models.CharField(
        max_length=100,
        blank=True
    )

    consultant = models.CharField(
        max_length=150,
        blank=True
    )

    clinic = models.CharField(
        max_length=150,
        blank=True
    )

    clinic_location = models.CharField(
        max_length=150,
        blank=True
    )

    department = models.CharField(
        max_length=150,
        blank=True
    )

    claim_form_number = models.CharField(
        max_length=100,
        blank=True
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="Not Approved"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pos_billings_created"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pos_customer_billings"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.billing_number:
            self.billing_number = generate_number("MED-BILL")

        super().save(*args, **kwargs)

    @property
    def total_amount(self):
        return sum(
            (item.subtotal for item in self.items.all()),
            Decimal("0.00")
        )

    def __str__(self):
        return self.billing_number


class BillingItem(models.Model):

    STATUS_CHOICES = [
        ("Not Approved", "Not Approved"),
        ("Approved", "Approved"),
        ("Not Dispensed", "Not Dispensed"),
        ("Partially Dispensed", "Partially Dispensed"),
        ("Dispensed", "Dispensed"),
        ("Free Item", "Free Item"),
        ("Cancelled", "Cancelled"),
    ]

    billing = models.ForeignKey(
        CustomerBilling,
        on_delete=models.CASCADE,
        related_name="items"
    )

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name="pos_billing_items"
    )

    dosage = models.CharField(
        max_length=150,
        blank=True
    )

    disease_code = models.CharField(
        max_length=100,
        blank=True
    )

    dose_quantity = models.PositiveIntegerField(default=1)

    # Quantity prescribed/requested for dispensing.
    dispense_quantity = models.PositiveIntegerField(default=1)

    # Quantity already dispensed from stock.
    dispensed_quantity = models.PositiveIntegerField(default=0)

    duration = models.CharField(
        max_length=100,
        blank=True
    )

    previous_qty = models.PositiveIntegerField(default=0)

    remaining_qty = models.PositiveIntegerField(default=0)

    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    order_by = models.CharField(
        max_length=150,
        blank=True
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="Not Approved"
    )

    is_free = models.BooleanField(default=False)

    date = models.DateField(default=timezone.localdate)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pos_billing_items"
        ordering = ["id"]

    def save(self, *args, **kwargs):
        if self.is_free:
            self.price = Decimal("0.00")

        self.subtotal = self.price * self.dispense_quantity

        self.remaining_qty = max(
            self.dispense_quantity - self.dispensed_quantity,
            0
        )

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.billing.billing_number} - {self.medicine.name}"


class Payment(models.Model):

    PAYMENT_METHOD_CHOICES = [
        ("Cash", "Cash"),
        ("Mobile Money", "Mobile Money"),
        ("Bank", "Bank"),
        ("Insurance", "Insurance"),
        ("Other", "Other"),
    ]

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Partially Paid", "Partially Paid"),
        ("Paid", "Paid"),
        ("Refunded", "Refunded"),
    ]

    billing = models.ForeignKey(
        CustomerBilling,
        on_delete=models.PROTECT,
        related_name="payments"
    )

    payment_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )

    amount_due = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    amount_received = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    change = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PAYMENT_METHOD_CHOICES,
        default="Cash"
    )

    reference_number = models.CharField(
        max_length=150,
        blank=True
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pos_payments"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pos_payments"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.payment_number:
            self.payment_number = generate_number("MED-PAY")

        self.balance = max(
            self.amount_due - self.amount_received,
            Decimal("0.00")
        )

        self.change = max(
            self.amount_received - self.amount_due,
            Decimal("0.00")
        )

        if self.amount_received <= 0:
            self.status = "Pending"
        elif self.balance > 0:
            self.status = "Partially Paid"
        else:
            self.status = "Paid"

        super().save(*args, **kwargs)

    def __str__(self):
        return self.payment_number


class Receipt(models.Model):

    payment = models.OneToOneField(
        Payment,
        on_delete=models.PROTECT,
        related_name="receipt"
    )

    receipt_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )

    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pos_receipts_issued"
    )

    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pos_receipts"
        ordering = ["-issued_at"]

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = generate_number("MED-REC")

        super().save(*args, **kwargs)

    def __str__(self):
        return self.receipt_number
