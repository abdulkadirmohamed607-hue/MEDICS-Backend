
from decimal import Decimal

from rest_framework import serializers

from apps.storage.models import Medicine

from .models import (
    Customer,
    CustomerBilling,
    BillingItem,
    Payment,
    Receipt,
)


class CustomerSerializer(serializers.ModelSerializer):

    created_by_name = serializers.CharField(
        source="created_by.username",
        read_only=True
    )

    class Meta:
        model = Customer
        fields = [
            "id",
            "patient_number",
            "name",
            "age",
            "gender",
            "phone",
            "sponsor",
            "billing_type",
            "is_active",
            "created_by",
            "created_by_name",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "patient_number",
            "created_by",
            "created_at",
            "updated_at",
        ]


class MedicinePickerSerializer(serializers.ModelSerializer):

    status = serializers.SerializerMethodField()

    class Meta:
        model = Medicine
        fields = [
            "id",
            "code",
            "name",
            "category",
            "unit",
            "quantity",
            "selling_price",
            "expiry_date",
            "classification",
            "status",
        ]

    def get_status(self, obj):

        if obj.quantity <= 0:
            return "Out of Stock"

        if obj.quantity <= obj.reorder_level:
            return "Low Stock"

        return "In Stock"


class BillingItemSerializer(serializers.ModelSerializer):

    medicine_name = serializers.CharField(
        source="medicine.name",
        read_only=True
    )

    medicine_code = serializers.CharField(
        source="medicine.code",
        read_only=True
    )

    available_stock = serializers.IntegerField(
        source="medicine.quantity",
        read_only=True
    )

    class Meta:
        model = BillingItem
        fields = [
            "id",
            "billing",
            "medicine",
            "medicine_name",
            "medicine_code",
            "available_stock",
            "dosage",
            "disease_code",
            "dose_quantity",
            "dispense_quantity",
            "dispensed_quantity",
            "duration",
            "previous_qty",
            "remaining_qty",
            "price",
            "subtotal",
            "order_by",
            "status",
            "is_free",
            "date",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "dispensed_quantity",
            "previous_qty",
            "remaining_qty",
            "price",
            "subtotal",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        medicine = attrs.get(
            "medicine",
            getattr(self.instance, "medicine", None)
        )

        quantity = attrs.get(
            "dispense_quantity",
            getattr(self.instance, "dispense_quantity", 1)
        )

        if quantity <= 0:
            raise serializers.ValidationError({
                "dispense_quantity": "Quantity must be greater than zero."
            })

        if medicine and medicine.quantity <= 0:
            raise serializers.ValidationError({
                "medicine": "This medicine is currently out of stock."
            })

        if self.instance:
            if self.instance.dispensed_quantity > quantity:
                raise serializers.ValidationError({
                    "dispense_quantity": (
                        "Quantity cannot be less than the quantity already dispensed."
                    )
                })

        return attrs

    def create(self, validated_data):

        medicine = validated_data["medicine"]

        is_free = validated_data.get("is_free", False)

        validated_data["price"] = (
            Decimal("0.00")
            if is_free
            else medicine.selling_price
        )

        return super().create(validated_data)

    def update(self, instance, validated_data):

        if "medicine" in validated_data:

            medicine = validated_data["medicine"]

            if medicine.pk != instance.medicine_id:
                raise serializers.ValidationError({
                    "medicine": (
                        "Changing medicine on an existing billing item is not allowed."
                    )
                })

        return super().update(instance, validated_data)


class CustomerBillingSerializer(serializers.ModelSerializer):

    customer_name = serializers.CharField(
        source="customer.name",
        read_only=True
    )

    patient_number = serializers.CharField(
        source="customer.patient_number",
        read_only=True
    )

    items = BillingItemSerializer(
        many=True,
        read_only=True
    )

    total_amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = CustomerBilling
        fields = [
            "id",
            "customer",
            "customer_name",
            "patient_number",
            "billing_number",
            "sub_department",
            "billing_type",
            "sponsor",
            "check_in_type",
            "consultant",
            "clinic",
            "clinic_location",
            "department",
            "claim_form_number",
            "status",
            "items",
            "total_amount",
            "created_by",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "billing_number",
            "status",
            "created_by",
            "created_at",
            "updated_at",
        ]


class PaymentSerializer(serializers.ModelSerializer):

    customer_name = serializers.CharField(
        source="billing.customer.name",
        read_only=True
    )

    billing_number = serializers.CharField(
        source="billing.billing_number",
        read_only=True
    )

    class Meta:
        model = Payment
        fields = [
            "id",
            "billing",
            "billing_number",
            "customer_name",
            "payment_number",
            "amount_due",
            "amount_received",
            "balance",
            "change",
            "payment_method",
            "reference_number",
            "status",
            "paid_by",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "payment_number",
            "amount_due",
            "balance",
            "change",
            "status",
            "paid_by",
            "created_at",
        ]

    def validate_amount_received(self, value):

        if value <= Decimal("0.00"):
            raise serializers.ValidationError(
                "Amount received must be greater than zero."
            )

        return value


class ReceiptSerializer(serializers.ModelSerializer):

    payment_number = serializers.CharField(
        source="payment.payment_number",
        read_only=True
    )

    billing_number = serializers.CharField(
        source="payment.billing.billing_number",
        read_only=True
    )

    customer_name = serializers.CharField(
        source="payment.billing.customer.name",
        read_only=True
    )

    amount_received = serializers.DecimalField(
        source="payment.amount_received",
        max_digits=14,
        decimal_places=2,
        read_only=True
    )

    amount_due = serializers.DecimalField(
        source="payment.amount_due",
        max_digits=14,
        decimal_places=2,
        read_only=True
    )

    payment_method = serializers.CharField(
        source="payment.payment_method",
        read_only=True
    )

    payment_status = serializers.CharField(
        source="payment.status",
        read_only=True
    )

    payment_reference = serializers.CharField(
        source="payment.reference_number",
        read_only=True
    )

    paid_by_name = serializers.CharField(
        source="payment.paid_by.username",
        read_only=True
    )

    class Meta:
        model = Receipt

        fields = [
            "id",
            "receipt_number",
            "payment",
            "payment_number",
            "billing_number",
            "customer_name",
            "amount_due",
            "amount_received",
            "payment_method",
            "payment_status",
            "payment_reference",
            "paid_by_name",
            "issued_by",
            "issued_at",
        ]

        read_only_fields = fields
