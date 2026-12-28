
from rest_framework.routers import DefaultRouter

from .views import (
    CustomerViewSet,
    CustomerBillingViewSet,
    BillingItemViewSet,
    MedicinePickerViewSet,
    PaymentViewSet,
    ReceiptViewSet,
    SalesReportViewSet,
)

router = DefaultRouter()

router.register(
    "customers",
    CustomerViewSet,
    basename="pos-customers"
)

router.register(
    "medicines",
    MedicinePickerViewSet,
    basename="pos-medicines"
)

router.register(
    "billings",
    CustomerBillingViewSet,
    basename="pos-billings"
)

router.register(
    "billing-items",
    BillingItemViewSet,
    basename="pos-billing-items"
)

router.register(
    "payments",
    PaymentViewSet,
    basename="pos-payments"
)

router.register(
    "receipts",
    ReceiptViewSet,
    basename="pos-receipts"
)

router.register(
    "reports/sales",
    SalesReportViewSet,
    basename="pos-reports-sales"
)

urlpatterns = router.urls
