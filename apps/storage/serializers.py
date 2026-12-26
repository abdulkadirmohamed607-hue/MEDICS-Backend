
from rest_framework import serializers

from .models import (
    Medicine,
    GoodsReceivedBatch,
    StockMovement,
    StockTakingSession,
    StockTakingItem,
)


class MedicineSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()

    class Meta:
        model = Medicine
        fields = [
            'id',
            'code',
            'name',
            'category',
            'unit',
            'quantity',
            'reorder_level',
            'cost_price',
            'margin',
            'selling_price',
            'expiry_date',
            'supplier',
            'classification',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'status']

    def get_status(self, obj):
        if obj.quantity <= 0:
            return 'Out of Stock'
        if obj.quantity <= obj.reorder_level:
            return 'Low Stock'
        return 'In Stock'


class GoodsReceivedBatchSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(
        source='medicine.name',
        read_only=True
    )
    medicine_code = serializers.CharField(
        source='medicine.code',
        read_only=True
    )
    received_by_name = serializers.CharField(
        source='received_by.username',
        read_only=True
    )
    approved_by_name = serializers.CharField(
        source='approved_by.username',
        read_only=True
    )

    class Meta:
        model = GoodsReceivedBatch
        fields = [
            'id',
            'medicine',
            'medicine_name',
            'medicine_code',
            'batch_number',
            'quantity',
            'expiry_date',
            'supplier',
            'delivery_reference',
            'received_by',
            'received_by_name',
            'received_at',
            'status',
            'approved_by',
            'approved_by_name',
            'approved_at',
            'rejection_reason',
        ]
        read_only_fields = [
            'id',
            'received_by',
            'received_at',
            'status',
            'approved_by',
            'approved_at',
        ]


class StockMovementSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(
        source='medicine.name',
        read_only=True
    )
    medicine_code = serializers.CharField(
        source='medicine.code',
        read_only=True
    )

    class Meta:
        model = StockMovement
        fields = [
            'id',
            'medicine',
            'medicine_name',
            'medicine_code',
            'date',
            'reference',
            'type',
            'quantity',
            'balance',
            'remarks',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class StockTakingItemSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(
        source='medicine.name',
        read_only=True
    )
    medicine_code = serializers.CharField(
        source='medicine.code',
        read_only=True
    )
    category = serializers.CharField(
        source='medicine.category',
        read_only=True
    )
    unit = serializers.CharField(
        source='medicine.unit',
        read_only=True
    )

    class Meta:
        model = StockTakingItem
        fields = [
            'id',
            'session',
            'medicine',
            'medicine_name',
            'medicine_code',
            'category',
            'unit',
            'system_stock',
            'physical_stock',
            'variance',
            'status',
            'last_counted',
        ]
        read_only_fields = [
            'id',
            'system_stock',
            'variance',
            'status',
            'last_counted',
        ]


class StockTakingSessionSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(
        source='created_by.username',
        read_only=True
    )
    items = StockTakingItemSerializer(many=True, read_only=True)

    class Meta:
        model = StockTakingSession
        fields = [
            'id',
            'created_by',
            'created_by_name',
            'status',
            'created_at',
            'completed_at',
            'items',
        ]
        read_only_fields = [
            'id',
            'created_by',
            'created_at',
            'completed_at',
            'status',
        ]
