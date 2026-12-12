from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.pagination import PageNumberPagination

from .models import Department, Doctor
from .permissions import ReadAnyWriteTokenDeleteAdmin
from .serializers import DepartmentSerializer, DoctorSerializer


class DoctorPagination(PageNumberPagination):
    page_size = 5                 # 05 doctors per page
    page_size_query_param = None  # the page size is fixed


class DepartmentViewSet(viewsets.ModelViewSet):
    """List, create, retrieve, update and delete departments."""
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [ReadAnyWriteTokenDeleteAdmin]


class DoctorViewSet(viewsets.ModelViewSet):
    """
    Doctors API.

    * search   : ?search=rafiq            (doctor name or department name)
    * filter   : ?specialization=Skin     ?is_available=true     ?department=1
    * ordering : ?ordering=consultation_fee  (or -consultation_fee, name, joining_date)
    * page     : ?page=2                  (5 doctors per page)
    """
    queryset = Doctor.objects.select_related("department")
    serializer_class = DoctorSerializer
    permission_classes = [ReadAnyWriteTokenDeleteAdmin]
    pagination_class = DoctorPagination

    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["specialization", "is_available", "department"]
    search_fields = ["name", "department__name"]
    ordering_fields = ["name", "consultation_fee", "joining_date"]
