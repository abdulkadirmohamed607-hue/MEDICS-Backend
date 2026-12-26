
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum, F
from django.utils import timezone

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import HasMEDICSPermission
from apps.storage.models import Medicine, StockMovement

from .models import (
    Customer,
    CustomerBilling,
    BillingItem,
    Payment,
    Receipt,
)

from .serializers import (
    CustomerSerializer,
    CustomerBillingSerializer,
    BillingItemSerializer,
    MedicinePickerSerializer,
    PaymentSerializer,
    ReceiptSerializer,
)


# =========================================================
# BASE POS VIEWSET
# =========================================================

class MEDICSPOSViewSet(viewsets.ModelViewSet):

    permission_classes = [
        IsAuthenticated,
        HasMEDICSPermission,
    ]

    permission_map = {}

    def get_permissions(self):
        self.required_permission = self.permission_map.get(
            self.action
        )
        return super().get_permissions()


# =========================================================
# CUSTOMERS
# =========================================================

class CustomerViewSet(MEDICSPOSViewSet):

    queryset = Customer.objects.select_related(
        "created_by"
    ).all()

    serializer_class = CustomerSerializer

    permission_map = {
        "list": "accounts.customers_view",
        "retrieve": "accounts.customers_view",
        "create": "accounts.customers_add",
        "update": "accounts.customers_change",
        "partial_update": "accounts.customers_change",
        "destroy": "accounts.customers_change",
    }

    def get_queryset(self):

        queryset = super().get_queryset()

        search = self.request.query_params.get(
            "search", ""
        ).strip()

        active = self.request.query_params.get("active")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(patient_number__icontains=search)
                | Q(phone__icontains=search)
            )

        if active == "true":
            queryset = queryset.filter(is_active=True)

        elif active == "false":
            queryset = queryset.filter(is_active=False)

        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def destroy(self, request, *args, **kwargs):

        customer = self.get_object()

        customer.is_active = False
        customer.save(
            update_fields=["is_active", "updated_at"]
        )

        return Response(
            {"message": "Customer deactivated successfully."},
            status=status.HTTP_200_OK
        )


# =========================================================
# MEDICINE PICKER
# =========================================================

class MedicinePickerViewSet(MEDICSPOSViewSet):

    queryset = Medicine.objects.all()

    serializer_class = MedicinePickerSerializer

    http_method_names = [
        "get",
        "head",
        "options",
    ]

    permission_map = {
        "list": "accounts.billing_view",
        "retrieve": "accounts.billing_view",
    }

    def get_queryset(self):

        queryset = super().get_queryset()

        search = self.request.query_params.get(
            "search", ""
        ).strip()

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(category__icontains=search)
            )

        return queryset.order_by("name")


# =========================================================
# CUSTOMER BILLING
# =========================================================

class CustomerBillingViewSet(MEDICSPOSViewSet):

    queryset = CustomerBilling.objects.select_related(
        "customer",
        "created_by"
    ).prefetch_related(
        "items__medicine",
        "payments"
    )

    serializer_class = CustomerBillingSerializer

    permission_map = {
        "list": "accounts.billing_view",
        "retrieve": "accounts.billing_view",
        "create": "accounts.billing_create",
        "update": "accounts.billing_create",
        "partial_update": "accounts.billing_create",
        "approve": "accounts.billing_approve",
        "send_to_cashier": "accounts.billing_send_cashier",
    }

    def get_queryset(self):

        queryset = super().get_queryset()

        search = self.request.query_params.get(
            "search", ""
        ).strip()

        billing_status = self.request.query_params.get("status")

        customer_id = self.request.query_params.get("customer")

        if search:
            queryset = queryset.filter(
                Q(billing_number__icontains=search)
                | Q(customer__name__icontains=search)
                | Q(customer__patient_number__icontains=search)
            )

        if billing_status:
            queryset = queryset.filter(status=billing_status)

        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)

        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    # -----------------------------------------------------
    # APPROVE BILLING AND ALL ITS ITEMS
    # -----------------------------------------------------

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):

        with transaction.atomic():

            billing = CustomerBilling.objects.select_for_update().get(
                pk=pk
            )

            if billing.status != "Not Approved":
                return Response(
                    {
                        "error": (
                            "Only unapproved billing can be approved."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            items = BillingItem.objects.select_for_update().filter(
                billing=billing
            ).exclude(status="Cancelled")

            if not items.exists():
                return Response(
                    {
                        "error": (
                            "Add at least one medicine before approval."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            items.update(status="Approved")

            billing.status = "Approved"

            billing.save(
                update_fields=["status", "updated_at"]
            )

            approved_items = items.count()

        return Response({
            "message": (
                "Billing and all billing items approved successfully."
            ),
            "billing_number": billing.billing_number,
            "status": billing.status,
            "approved_items": approved_items,
        })

    # -----------------------------------------------------
    # SEND BILLING TO CASHIER
    # -----------------------------------------------------

    @action(detail=True, methods=["post"])
    def send_to_cashier(self, request, pk=None):

        with transaction.atomic():

            billing = CustomerBilling.objects.select_for_update().get(
                pk=pk
            )

            if billing.status not in [
                "Approved",
                "Not Dispensed",
                "Partially Dispensed",
            ]:
                return Response(
                    {
                        "error": (
                            "This billing cannot be sent to cashier."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            items = billing.items.exclude(
                status="Cancelled"
            )

            if not items.exists():
                return Response(
                    {"error": "Billing has no active items."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            not_dispensed = items.filter(
                dispensed_quantity__lt=F("dispense_quantity")
            ).exists()

            if not_dispensed:
                return Response(
                    {
                        "error": (
                            "All active billing items must be fully "
                            "dispensed before sending to cashier."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            billing.status = "Sent to Cashier"

            billing.save(
                update_fields=["status", "updated_at"]
            )

        return Response({
            "message": "Billing sent to cashier successfully.",
            "billing_number": billing.billing_number,
            "status": billing.status,
        })


# =========================================================
# BILLING ITEMS
# =========================================================

class BillingItemViewSet(MEDICSPOSViewSet):

    queryset = BillingItem.objects.select_related(
        "billing",
        "medicine"
    ).all()

    serializer_class = BillingItemSerializer

    permission_map = {
        "list": "accounts.billing_view",
        "retrieve": "accounts.billing_view",
        "create": "accounts.billing_create",
        "update": "accounts.billing_create",
        "partial_update": "accounts.billing_create",
        "destroy": "accounts.billing_create",
        "dispense": "accounts.billing_dispense",
    }

    def get_queryset(self):

        queryset = super().get_queryset()

        billing_id = self.request.query_params.get("billing")

        if billing_id:
            queryset = queryset.filter(
                billing_id=billing_id
            )

        return queryset

    def perform_create(self, serializer):

        billing = serializer.validated_data["billing"]

        if billing.status != "Not Approved":
            from rest_framework.exceptions import ValidationError

            raise ValidationError(
                "Items can only be added to billing that is not yet approved."
            )

        serializer.save()

    # -----------------------------------------------------
    # REMOVE BILLING ITEM
    # -----------------------------------------------------

    def destroy(self, request, *args, **kwargs):

        item = self.get_object()

        if item.dispensed_quantity > 0:
            return Response(
                {
                    "error": (
                        "This item cannot be removed because "
                        "some quantity has already been dispensed."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if item.billing.status != "Not Approved":
            return Response(
                {
                    "error": (
                        "Only unapproved billing items can be removed."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        item.delete()

        return Response(
            {"message": "Billing item removed successfully."},
            status=status.HTTP_200_OK
        )

    # -----------------------------------------------------
    # DISPENSE MEDICINE
    # -----------------------------------------------------

    @action(detail=True, methods=["post"])
    def dispense(self, request, pk=None):

        with transaction.atomic():

            item = BillingItem.objects.select_for_update().select_related(
                "billing",
                "billing__customer",
            ).get(pk=pk)

            medicine = Medicine.objects.select_for_update().get(
                pk=item.medicine_id
            )

            if item.billing.status != "Approved":
                return Response(
                    {
                        "error": (
                            "Billing must be approved before dispensing."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if item.status not in [
                "Approved",
                "Partially Dispensed",
            ]:
                return Response(
                    {
                        "error": (
                            "This billing item cannot be dispensed. "
                            "Approve the billing item first."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            remaining = (
                item.dispense_quantity - item.dispensed_quantity
            )

            if remaining <= 0:
                return Response(
                    {
                        "error": (
                            "This item has already been fully dispensed."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            quantity = request.data.get(
                "quantity",
                remaining
            )

            try:
                quantity = int(quantity)
            except (TypeError, ValueError):
                return Response(
                    {
                        "error": "Enter a valid dispensing quantity."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if quantity <= 0:
                return Response(
                    {
                        "error": (
                            "Dispensing quantity must be greater than zero."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if quantity > remaining:
                return Response(
                    {
                        "error": (
                            "Quantity exceeds the remaining "
                            "prescribed quantity."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if medicine.quantity < quantity:
                return Response(
                    {
                        "error": "Insufficient stock.",
                        "available_stock": medicine.quantity,
                        "requested_quantity": quantity,
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Deduct medicine stock.
            medicine.quantity -= quantity

            medicine.save(
                update_fields=[
                    "quantity",
                    "updated_at",
                ]
            )

            # Update billing item.
            item.dispensed_quantity += quantity

            item.remaining_qty = (
                item.dispense_quantity - item.dispensed_quantity
            )

            if item.remaining_qty == 0:
                item.status = "Dispensed"
            else:
                item.status = "Partially Dispensed"

            item.save(
                update_fields=[
                    "dispensed_quantity",
                    "remaining_qty",
                    "status",
                    "updated_at",
                ]
            )

            # Record stock movement.
            StockMovement.objects.create(
                medicine=medicine,
                date=timezone.localdate(),
                reference=item.billing.billing_number,
                type="Dispensed",
                quantity=-quantity,
                balance=medicine.quantity,
                remarks=(
                    f"POS dispensing. "
                    f"Customer: {item.billing.customer.name}. "
                    f"Billing item: {item.id}. "
                    f"Dispensed by: {request.user.username}."
                ),
            )

            # Update billing status.
            active_items = item.billing.items.exclude(
                status="Cancelled"
            )

            all_dispensed = not active_items.filter(
                dispensed_quantity__lt=F("dispense_quantity")
            ).exists()

            if all_dispensed:
                item.billing.status = "Approved"
            else:
                item.billing.status = "Partially Dispensed"

            item.billing.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

        return Response({
            "message": "Medicine dispensed successfully.",
            "billing_number": item.billing.billing_number,
            "medicine": medicine.name,
            "dispensed_quantity": quantity,
            "total_dispensed": item.dispensed_quantity,
            "remaining_quantity": item.remaining_qty,
            "available_stock": medicine.quantity,
            "item_status": item.status,
        })


# =========================================================
# PAYMENTS
# =========================================================

class PaymentViewSet(MEDICSPOSViewSet):

    queryset = Payment.objects.select_related(
        "billing",
        "billing__customer",
        "paid_by"
    ).all()

    serializer_class = PaymentSerializer

    permission_map = {
        "list": "accounts.sales_view",
        "retrieve": "accounts.sales_view",
        "create": "accounts.sales_create",
    }

    def get_queryset(self):

        queryset = super().get_queryset()

        billing_id = self.request.query_params.get("billing")

        if billing_id:
            queryset = queryset.filter(
                billing_id=billing_id
            )

        return queryset

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        billing = serializer.validated_data["billing"]

        with transaction.atomic():

            billing = CustomerBilling.objects.select_for_update().get(
                pk=billing.pk
            )

            if billing.status != "Sent to Cashier":
                return Response(
                    {
                        "error": (
                            "Billing must be sent to cashier "
                            "before payment."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            total_amount = billing.total_amount

            paid_amount = billing.payments.filter(
                status__in=[
                    "Paid",
                    "Partially Paid",
                ]
            ).aggregate(
                total=Sum("amount_received")
            )["total"] or Decimal("0.00")

            outstanding = max(
                total_amount - paid_amount,
                Decimal("0.00")
            )

            if outstanding <= 0:
                return Response(
                    {
                        "error": (
                            "This billing has already been fully paid."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            payment = serializer.save(
                amount_due=outstanding,
                paid_by=request.user
            )

            Receipt.objects.create(
                payment=payment,
                issued_by=request.user
            )

            if payment.balance == Decimal("0.00"):
                billing.status = "Completed"

                billing.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

        response_serializer = self.get_serializer(payment)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )


# =========================================================
# RECEIPTS
# =========================================================

class ReceiptViewSet(MEDICSPOSViewSet):

    queryset = Receipt.objects.select_related(
        "payment",
        "payment__billing",
        "payment__billing__customer",
        "issued_by"
    ).all()

    serializer_class = ReceiptSerializer

    http_method_names = [
        "get",
        "head",
        "options",
    ]

    permission_map = {
        "list": "accounts.sales_view",
        "retrieve": "accounts.sales_view",
    }

    def get_queryset(self):

        queryset = super().get_queryset()

        payment_id = self.request.query_params.get("payment")

        billing_id = self.request.query_params.get("billing")

        if payment_id:
            queryset = queryset.filter(
                payment_id=payment_id
            )

        if billing_id:
            queryset = queryset.filter(
                payment__billing_id=billing_id
            )

        return queryset
