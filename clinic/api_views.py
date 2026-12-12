from rest_framework import viewsets

from .models import Department, Doctor
from .permissions import ReadAnyWriteTokenDeleteAdmin
from .serializers import DepartmentSerializer, DoctorSerializer


class DepartmentViewSet(viewsets.ModelViewSet):
    """List, create, retrieve, update and delete departments."""
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [ReadAnyWriteTokenDeleteAdmin]


class DoctorViewSet(viewsets.ModelViewSet):
    """List, create, retrieve, update and delete doctors."""
    queryset = Doctor.objects.select_related("department")
    serializer_class = DoctorSerializer
    permission_classes = [ReadAnyWriteTokenDeleteAdmin]
