from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from . import api_views

app_name = "api"

router = DefaultRouter()
router.register("departments", api_views.DepartmentViewSet, basename="department")
router.register("doctors", api_views.DoctorViewSet, basename="doctor")

urlpatterns = [
    path("token/", obtain_auth_token, name="token"),      # POST username + password -> token
    path("", include(router.urls)),
]
