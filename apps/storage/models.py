
from django.conf import settings
from django.db import models


class Medicine(models.Model):

    CLASSIFICATION_CHOICES = [
        ('Ordinary', 'Ordinary'),
        ('DDA', 'DDA'),
    ]

    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=100)
    unit = models.CharField(max_length=50, default='Box')

    quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=10)

    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    margin = models.DecimalField(max_digits=7, decimal_places=2, default=20)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    expiry_date = models.DateField()
    supplier = models.CharField(max_length=255, blank=True)

    classification = models.CharField(
        max_length=20,
        choices=CLASSIFICATION_CHOICES,
        default='Ordinary'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'storage_medicines'
        ordering = ['name']

    def __str__(self):
        return f'{self.code} - {self.name}'


class GoodsReceivedBatch(models.Model):

    STATUS_CHOICES = [
        ('Pending Approval', 'Pending Approval'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name='received_batches'
    )

    batch_number = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField()
    expiry_date = models.DateField()

    supplier = models.CharField(max_length=255)
    delivery_reference = models.CharField(max_length=100, blank=True)

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='storage_receipts',
    )

    received_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='Pending Approval'
    )

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_storage_receipts'
    )

    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

    class Meta:
        db_table = 'storage_goods_received_batches'
        ordering = ['-received_at']

    def __str__(self):
        return f'{self.batch_number} - {self.medicine.name}'


class StockMovement(models.Model):

    MOVEMENT_CHOICES = [
        ('Opening', 'Opening'),
        ('Received', 'Received'),
        ('Dispensed', 'Dispensed'),
        ('Adjustment', 'Adjustment'),
    ]

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name='stock_movements'
    )

    date = models.DateField()
    reference = models.CharField(max_length=100)

    type = models.CharField(
        max_length=20,
        choices=MOVEMENT_CHOICES
    )

    quantity = models.IntegerField()
    balance = models.PositiveIntegerField()

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'storage_stock_movements'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.reference} - {self.medicine.code}'


class StockTakingSession(models.Model):

    STATUS_CHOICES = [
        ('Open', 'Open'),
        ('Completed', 'Completed'),
    ]

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='storage_stock_takings'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Open'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'storage_stock_taking_sessions'
        ordering = ['-created_at']

    def __str__(self):
        return f'Stock Taking #{self.id}'


class StockTakingItem(models.Model):

    STATUS_CHOICES = [
        ('Not Counted', 'Not Counted'),
        ('Matched', 'Matched'),
        ('Shortage', 'Shortage'),
        ('Overage', 'Overage'),
        ('Adjusted', 'Adjusted'),
    ]

    session = models.ForeignKey(
        StockTakingSession,
        on_delete=models.CASCADE,
        related_name='items'
    )

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name='stock_taking_items'
    )

    system_stock = models.PositiveIntegerField(default=0)
    physical_stock = models.PositiveIntegerField(null=True, blank=True)
    variance = models.IntegerField(default=0)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Not Counted'
    )

    last_counted = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'storage_stock_taking_items'
        constraints = [
            models.UniqueConstraint(
                fields=['session', 'medicine'],
                name='unique_medicine_per_stock_taking'
            )
        ]

    def __str__(self):
        return f'{self.medicine.code} - {self.status}'
