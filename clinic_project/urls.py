from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("clinic.api_urls")),                       # REST API
    path("api-auth/", include("rest_framework.urls")),              # login for the browsable API
    path("", include("clinic.urls")),  # app URLs live under the "clinic" namespace
]
