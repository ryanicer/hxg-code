from django.shortcuts import render
from rest_framework import viewsets
from django.utils import timezone
from django.db.models import Q

# Create your views here.

class SoftDeleteViewSet(viewsets.ModelViewSet):
    """
    A viewset that implements soft delete functionality.
    """
    def get_queryset(self):
        """
        Filter out soft-deleted items by default.
        """
        queryset = super().get_queryset()
        return queryset.filter(Q(deleted_at__isnull=True))

    def perform_destroy(self, instance):
        """
        Soft delete instead of hard delete.
        """
        instance.soft_delete()

class BaseViewSet(SoftDeleteViewSet):
    """
    Base viewset with common functionality.
    """
    def get_serializer_context(self):
        """
        Extra context provided to the serializer class.
        """
        context = super().get_serializer_context()
        context.update({
            'request': self.request,
            'format': self.format_kwarg,
            'view': self
        })
        return context
