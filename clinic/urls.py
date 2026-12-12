from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import StyledAuthenticationForm

app_name = "clinic"  # namespace -> {% url 'clinic:home' %}

urlpatterns = [
    # public pages (Job 01)
    path("", views.home, name="home"),
    path("doctors/", views.doctor_list, name="doctor_list"),
    path("doctors/<int:doctor_id>/", views.doctor_detail, name="doctor_detail"),
    path("departments/<slug:dept_slug>/", views.department_doctors, name="department"),
    path("enquiry/", views.enquiry, name="enquiry"),
    path("about/", views.about, name="about"),

    # built-in user management
    path("register/", views.register, name="register"),
    path("activate/<uidb64>/<token>/", views.activate, name="activate"),
    path("login/", auth_views.LoginView.as_view(
        template_name="login.html", authentication_form=StyledAuthenticationForm), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),

    # patient: appointment requests
    path("appointments/", views.MyAppointmentsView.as_view(), name="my_appointments"),
    path("appointments/new/", views.AppointmentCreateView.as_view(), name="appointment_new"),
    path("appointments/<int:pk>/cancel/", views.AppointmentCancelView.as_view(), name="appointment_cancel"),

    # staff: manage doctors (class-based views)
    path("manage/doctors/", views.DoctorManageListView.as_view(), name="manage_doctors"),
    path("manage/doctors/add/", views.DoctorCreateView.as_view(), name="doctor_add"),
    path("manage/doctors/<int:pk>/edit/", views.DoctorUpdateView.as_view(), name="doctor_edit"),
    path("manage/doctors/<int:pk>/delete/", views.DoctorDeleteView.as_view(), name="doctor_delete"),

    # staff: approve / reject appointment requests
    path("manage/appointments/", views.AppointmentManageListView.as_view(), name="manage_appointments"),
    path("manage/appointments/<int:pk>/<slug:action>/", views.AppointmentActionView.as_view(), name="appointment_action"),
]
