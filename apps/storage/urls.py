
from rest_framework.routers import DefaultRouter

from .views import (
    MedicineViewSet,
    GoodsReceivedBatchViewSet,
    StockMovementViewSet,
    StockTakingSessionViewSet,
    StockTakingItemViewSet,
)

router = DefaultRouter()

router.register(
    r'medicines',
    MedicineViewSet,
    basename='storage-medicines'
)

router.register(
    r'goods-received',
    GoodsReceivedBatchViewSet,
    basename='storage-goods-received'
)

router.register(
    r'stock-movements',
    StockMovementViewSet,
    basename='storage-stock-movements'
)

router.register(
    r'stock-taking-sessions',
    StockTakingSessionViewSet,
    basename='storage-stock-taking-sessions'
)

router.register(
    r'stock-taking-items',
    StockTakingItemViewSet,
    basename='storage-stock-taking-items'
)

urlpatterns = router.urls
