
from django.db import transaction
from django.utils import timezone
from django.db.models import Q

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import HasMEDICSPermission

from .models import (
    Medicine,
    GoodsReceivedBatch,
    StockMovement,
    StockTakingSession,
    StockTakingItem,
)

from .serializers import (
    MedicineSerializer,
    GoodsReceivedBatchSerializer,
    StockMovementSerializer,
    StockTakingSessionSerializer,
    StockTakingItemSerializer,
)


class MEDICSStorageViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, HasMEDICSPermission]

    permission_map = {
        # Standard CRUD actions
        'list': 'view',
        'retrieve': 'view',
        'create': 'add',
        'update': 'change',
        'partial_update': 'change',
        'destroy': 'delete',

        # Custom actions
        'approve': 'change',
        'reject': 'change',
        'complete': 'change',
        'adjust': 'change',
    }

    def get_permissions(self):
        permission_action = self.permission_map.get(self.action)

        if permission_action:
            model = self.queryset.model

            self.required_permission = (
                f'{model._meta.app_label}.'
                f'{permission_action}_{model._meta.model_name}'
            )
        else:
            self.required_permission = None

        return super().get_permissions()


# =========================================================
# MEDICINE
# =========================================================

class MedicineViewSet(MEDICSStorageViewSet):
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer

    def get_queryset(self):
        queryset = Medicine.objects.all()

        search = self.request.query_params.get('search')
        classification = self.request.query_params.get('classification')

        if search:
            queryset = queryset.filter(
                Q(code__icontains=search) |
                Q(name__icontains=search) |
                Q(category__icontains=search) |
                Q(supplier__icontains=search)
            )

        if classification:
            queryset = queryset.filter(
                classification=classification
            )

        return queryset


# =========================================================
# GOODS RECEIVED
# =========================================================

class GoodsReceivedBatchViewSet(MEDICSStorageViewSet):
    queryset = GoodsReceivedBatch.objects.select_related(
        'medicine',
        'received_by',
        'approved_by'
    )

    serializer_class = GoodsReceivedBatchSerializer

    def perform_create(self, serializer):
        serializer.save(
            received_by=self.request.user,
            status='Pending Approval'
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def approve(self, request, pk=None):
        batch = self.get_object()

        if batch.status != 'Pending Approval':
            return Response(
                {
                    'detail': 'This receipt has already been processed.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        medicine = Medicine.objects.select_for_update().get(
            pk=batch.medicine_id
        )

        medicine.quantity += batch.quantity

        medicine.save(
            update_fields=['quantity', 'updated_at']
        )

        StockMovement.objects.create(
            medicine=medicine,
            date=timezone.localdate(),
            reference=batch.delivery_reference or f'GRN-{batch.id}',
            type='Received',
            quantity=batch.quantity,
            balance=medicine.quantity,
            remarks=f'Goods received. Batch: {batch.batch_number}'
        )

        batch.status = 'Approved'
        batch.approved_by = request.user
        batch.approved_at = timezone.now()

        batch.save(
            update_fields=[
                'status',
                'approved_by',
                'approved_at'
            ]
        )

        return Response(
            GoodsReceivedBatchSerializer(batch).data,
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def reject(self, request, pk=None):
        batch = self.get_object()

        if batch.status != 'Pending Approval':
            return Response(
                {
                    'detail': 'This receipt has already been processed.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Support both frontend and backend field names.
        reason = (
            request.data.get('reason') or
            request.data.get('rejection_reason') or ''
        ).strip()

        if not reason:
            return Response(
                {
                    'rejection_reason': 'A rejection reason is required.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        batch.status = 'Rejected'
        batch.approved_by = request.user
        batch.approved_at = timezone.now()
        batch.rejection_reason = reason

        batch.save(
            update_fields=[
                'status',
                'approved_by',
                'approved_at',
                'rejection_reason'
            ]
        )

        return Response(
            GoodsReceivedBatchSerializer(batch).data,
            status=status.HTTP_200_OK
        )


# =========================================================
# STOCK MOVEMENTS
# =========================================================

class StockMovementViewSet(MEDICSStorageViewSet):
    queryset = StockMovement.objects.select_related('medicine')

    serializer_class = StockMovementSerializer

    http_method_names = ['get', 'head', 'options']


# =========================================================
# STOCK TAKING SESSION
# =========================================================

class StockTakingSessionViewSet(MEDICSStorageViewSet):
    queryset = StockTakingSession.objects.select_related(
        'created_by'
    ).prefetch_related(
        'items__medicine'
    )

    serializer_class = StockTakingSessionSerializer

    def list(self, request, *args, **kwargs):
        """
        Synchronize every open stock-taking session with
        all medicines currently registered in inventory.

        Existing stock-taking records are preserved.
        Only missing medicine records are added.
        """

        with transaction.atomic():

            sessions = self.filter_queryset(
                self.get_queryset()
            )

            open_sessions = sessions.filter(
                status='Open'
            ).select_for_update()

            for session in open_sessions:

                existing_medicine_ids = (
                    StockTakingItem.objects.filter(
                        session=session
                    ).values_list(
                        'medicine_id',
                        flat=True
                    )
                )

                missing_medicines = Medicine.objects.exclude(
                    id__in=existing_medicine_ids
                )

                new_items = [
                    StockTakingItem(
                        session=session,
                        medicine=medicine,
                        system_stock=medicine.quantity
                    )
                    for medicine in missing_medicines
                ]

                if new_items:
                    StockTakingItem.objects.bulk_create(
                        new_items,
                        ignore_conflicts=True
                    )

        # Return the updated session data.
        queryset = self.filter_queryset(
            self.get_queryset()
        )

        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = self.get_serializer(
                page,
                many=True
            )

            return self.get_paginated_response(
                serializer.data
            )

        serializer = self.get_serializer(
            queryset,
            many=True
        )

        return Response(serializer.data)

    def perform_create(self, serializer):
        """
        Create a new stock-taking session and include
        all medicines available in inventory.
        """

        with transaction.atomic():

            session = serializer.save(
                created_by=self.request.user
            )

            medicines = Medicine.objects.all()

            StockTakingItem.objects.bulk_create([
                StockTakingItem(
                    session=session,
                    medicine=medicine,
                    system_stock=medicine.quantity
                )
                for medicine in medicines
            ])

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def complete(self, request, pk=None):

        session = self.get_object()

        if session.status == 'Completed':
            return Response(
                {
                    'detail': 'This stock taking session is already completed.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        session.status = 'Completed'
        session.completed_at = timezone.now()

        session.save(
            update_fields=[
                'status',
                'completed_at'
            ]
        )

        return Response(
            StockTakingSessionSerializer(session).data,
            status=status.HTTP_200_OK
        )


# =========================================================
# STOCK TAKING ITEMS
# =========================================================

class StockTakingItemViewSet(MEDICSStorageViewSet):
    queryset = StockTakingItem.objects.select_related(
        'session',
        'medicine'
    )

    serializer_class = StockTakingItemSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        session_id = self.request.query_params.get('session')

        if session_id:
            queryset = queryset.filter(
                session_id=session_id
            )

        return queryset

    def update(self, request, *args, **kwargs):
        return Response(
            {
                'detail': 'Use PATCH to update physical stock.'
            },
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):

        item = self.get_object()

        if item.session.status == 'Completed':
            return Response(
                {
                    'detail': 'This stock taking session is completed.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if item.status == 'Adjusted':
            return Response(
                {
                    'detail': 'This item has already been adjusted.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        physical_stock = request.data.get('physical_stock')

        if physical_stock is None:
            return Response(
                {
                    'physical_stock': 'This field is required.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            physical_stock = int(physical_stock)

            if physical_stock < 0:
                raise ValueError

        except (TypeError, ValueError):
            return Response(
                {
                    'physical_stock': 'Enter a valid non-negative number.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        medicine = Medicine.objects.select_for_update().get(
            pk=item.medicine_id
        )

        # Refresh system stock using latest inventory quantity.
        item.system_stock = medicine.quantity

        item.physical_stock = physical_stock
        item.variance = physical_stock - item.system_stock
        item.last_counted = timezone.localdate()

        if item.variance == 0:
            item.status = 'Matched'
        elif item.variance < 0:
            item.status = 'Shortage'
        else:
            item.status = 'Overage'

        item.save(
            update_fields=[
                'system_stock',
                'physical_stock',
                'variance',
                'last_counted',
                'status'
            ]
        )

        return Response(
            StockTakingItemSerializer(item).data,
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def adjust(self, request, pk=None):

        item = self.get_object()

        if item.session.status == 'Completed':
            return Response(
                {
                    'detail': 'This stock taking session is completed.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if item.physical_stock is None:
            return Response(
                {
                    'detail': 'Enter physical stock before adjustment.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if item.status == 'Adjusted':
            return Response(
                {
                    'detail': 'This item has already been adjusted.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        medicine = Medicine.objects.select_for_update().get(
            pk=item.medicine_id
        )

        # Recalculate variance using latest inventory quantity.
        item.system_stock = medicine.quantity

        difference = item.physical_stock - medicine.quantity
        item.variance = difference

        if difference == 0:
            item.status = 'Adjusted'

            item.save(
                update_fields=[
                    'system_stock',
                    'variance',
                    'status'
                ]
            )

            return Response(
                StockTakingItemSerializer(item).data,
                status=status.HTTP_200_OK
            )

        medicine.quantity = item.physical_stock

        medicine.save(
            update_fields=['quantity', 'updated_at']
        )

        StockMovement.objects.create(
            medicine=medicine,
            date=timezone.localdate(),
            reference=f'ST-{item.session_id}-{item.id}',
            type='Adjustment',
            quantity=difference,
            balance=medicine.quantity,
            remarks='Stock taking adjustment'
        )

        item.status = 'Adjusted'

        item.save(
            update_fields=[
                'system_stock',
                'variance',
                'status'
            ]
        )

        return Response(
            StockTakingItemSerializer(item).data,
            status=status.HTTP_200_OK
        )
