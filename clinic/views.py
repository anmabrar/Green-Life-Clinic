from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.urls import reverse_lazy
from django.views import View
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, DeleteView, FormView, ListView, UpdateView

from .dao import AppointmentRequestDAO
from .forms import (AppointmentRequestForm, DoctorForm, PatientProfileForm,
                    RegistrationForm)
from .mixins import PatientRequiredMixin, StaffRequiredMixin
from .notifications import send_activation_email
from .models import AppointmentRequest, Department, Doctor, Specialization


# =================================================================================
# Public pages (Job 01, now backed by the database)
# =================================================================================
def home(request):
    context = {
        "doctors": Doctor.objects.select_related("department")[:8],
        "doctor_count": Doctor.objects.count(),
        "available_count": Doctor.available.count(),
        "departments": Department.objects.annotate(doctor_count=Count("doctors")),
    }
    return render(request, "home.html", context)


def doctor_list(request):
    """Searchable by name and specialization using the query string."""
    name = request.GET.get("name", "").strip()
    specialization = request.GET.get("specialization", "").strip()

    doctors = Doctor.objects.select_related("department")
    if name:
        doctors = doctors.filter(name__icontains=name)
    if specialization:
        doctors = doctors.filter(specialization__iexact=specialization)

    context = {
        "doctors": doctors,
        "name": name,
        "selected_specialization": specialization,
        "specializations": Specialization.values,
        "searched": bool(name or specialization),
    }
    return render(request, "doctor_list.html", context)


def department_doctors(request, dept_slug):
    department = next((d for d in Department.objects.all() if d.slug == dept_slug), None)
    if department is None:
        raise Http404("Department not found.")
    doctors = department.doctors.all()  # related records
    return render(request, "department.html", {"department": department, "doctors": doctors})


def doctor_detail(request, doctor_id):
    doctor = get_object_or_404(Doctor.objects.select_related("department"), pk=doctor_id)
    return render(request, "doctor_detail.html", {"doctor": doctor})


def about(request):
    return render(request, "about.html")


@require_http_methods(["GET", "POST"])
def enquiry(request):
    values = {"name": "", "email": "", "phone": "", "doctor": "", "message": ""}
    errors = {}

    if request.method == "GET":
        values["doctor"] = request.GET.get("doctor", "")
    else:
        for key in values:
            values[key] = request.POST.get(key, "").strip()

        if not values["name"]:
            errors["name"] = "Please enter your name."
        try:
            validate_email(values["email"])
        except ValidationError:
            errors["email"] = "Please enter a valid email address."
        if values["phone"] and not values["phone"].replace("+", "").replace("-", "").replace(" ", "").isdigit():
            errors["phone"] = "Phone number may contain only digits, spaces, + and -."
        if values["doctor"]:
            if not values["doctor"].isdigit() or not Doctor.objects.filter(pk=int(values["doctor"])).exists():
                errors["doctor"] = "Please choose a doctor from the list."
        if len(values["message"]) < 10:
            errors["message"] = "Your message must be at least 10 characters."

        if not errors:
            messages.success(
                request,
                f"Thank you, {values['name']}! Your enquiry has been received. "
                "Our staff will contact you soon.",
            )
            return redirect("clinic:enquiry")
        messages.error(request, "Please correct the errors below and submit again.")

    context = {"values": values, "errors": errors, "doctors": Doctor.objects.all()}
    return render(request, "enquiry.html", context, status=400 if errors else 200)


# =================================================================================
# Patient registration and profile
# =================================================================================
def register(request):
    if request.user.is_authenticated:
        return redirect("clinic:home")
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        if send_activation_email(user):
            messages.success(
                request,
                "Your account has been created. We sent an activation link to "
                f"{user.email}. Click it to activate your account, then log in.",
            )
        else:
            messages.warning(
                request,
                "Your account was created, but we could not send the activation email. "
                "Please contact the clinic.",
            )
        return redirect("clinic:login")
    return render(request, "register.html", {"form": form})


def activate(request, uidb64, token):
    """Activate a new patient account from the emailed link."""
    User = get_user_model()
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if not user.is_active:
            user.is_active = True
            user.save(update_fields=["is_active"])
        messages.success(request, "Your account is now active. You can log in.")
        return redirect("clinic:login")
    return render(request, "activation_invalid.html", status=400)


@login_required
def profile(request):
    patient_profile = getattr(request.user, "patient_profile", None)
    if patient_profile is None:
        messages.info(request, "Only patient accounts have a profile page.")
        return redirect("clinic:home")
    # partial form: only phone and address are editable
    form = PatientProfileForm(request.POST if request.method == "POST" else None,
                              instance=patient_profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your phone number and address were updated.")
        return redirect("clinic:profile")
    return render(request, "profile.html", {"form": form})


# =================================================================================
# Patient: appointment requests (uses the DAO class)
# =================================================================================
class AppointmentCreateView(PatientRequiredMixin, FormView):
    form_class = AppointmentRequestForm
    template_name = "appointment_form.html"
    success_url = reverse_lazy("clinic:my_appointments")

    def get_initial(self):
        initial = super().get_initial()
        doctor_id = self.request.GET.get("doctor", "")
        if doctor_id.isdigit():
            initial["doctor"] = int(doctor_id)
        return initial

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["patient"] = self.request.user
        return kwargs

    def form_valid(self, form):
        AppointmentRequestDAO.create(
            patient=self.request.user,
            doctor=form.cleaned_data["doctor"],
            appointment_date=form.cleaned_data["appointment_date"],
            problem=form.cleaned_data["problem"],
        )
        messages.success(self.request, "Your appointment request was sent. Please wait for approval.")
        return super().form_valid(form)


class MyAppointmentsView(PatientRequiredMixin, ListView):
    template_name = "my_appointments.html"
    context_object_name = "appointment_requests"

    def get_queryset(self):
        return AppointmentRequestDAO.list_for_patient(self.request.user)


class AppointmentCancelView(PatientRequiredMixin, View):
    """Patient deletes one of his/her own requests, only while it is still pending."""

    def post(self, request, pk):
        obj = AppointmentRequestDAO.get(pk)
        if obj is None or obj.patient_id != request.user.id:
            raise Http404("Appointment request not found.")
        if obj.status != AppointmentRequest.Status.PENDING:
            messages.error(request, "Only pending requests can be cancelled.")
        else:
            AppointmentRequestDAO.delete(pk)
            messages.success(request, "Your appointment request was cancelled.")
        return redirect("clinic:my_appointments")


# =================================================================================
# Staff: manage doctors (class-based views, staff only)
# =================================================================================
class DoctorManageListView(StaffRequiredMixin, ListView):
    model = Doctor
    template_name = "manage/doctor_list.html"
    context_object_name = "doctors"

    def get_queryset(self):
        return Doctor.objects.select_related("department")


class DoctorCreateView(StaffRequiredMixin, CreateView):
    model = Doctor
    form_class = DoctorForm
    template_name = "manage/doctor_form.html"
    success_url = reverse_lazy("clinic:manage_doctors")

    def form_valid(self, form):
        messages.success(self.request, f"Doctor “{form.instance.name}” was added.")
        return super().form_valid(form)


class DoctorUpdateView(StaffRequiredMixin, UpdateView):
    model = Doctor
    form_class = DoctorForm
    template_name = "manage/doctor_form.html"
    success_url = reverse_lazy("clinic:manage_doctors")

    def form_valid(self, form):
        messages.success(self.request, f"Doctor “{form.instance.name}” was updated.")
        return super().form_valid(form)


class DoctorDeleteView(StaffRequiredMixin, DeleteView):
    model = Doctor
    template_name = "manage/doctor_confirm_delete.html"
    success_url = reverse_lazy("clinic:manage_doctors")

    def form_valid(self, form):
        messages.success(self.request, f"Doctor “{self.object.name}” was deleted.")
        return super().form_valid(form)


# =================================================================================
# Staff: approve / reject appointment requests (uses the DAO class)
# =================================================================================
class AppointmentManageListView(StaffRequiredMixin, ListView):
    template_name = "manage/appointment_list.html"
    context_object_name = "appointment_requests"

    def get_queryset(self):
        return AppointmentRequestDAO.list_all(self.request.GET.get("status"))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["counts"] = AppointmentRequestDAO.count_by_status()
        context["current_status"] = self.request.GET.get("status", "")
        context["statuses"] = AppointmentRequest.Status.values
        return context


class AppointmentActionView(StaffRequiredMixin, View):
    def post(self, request, pk, action):
        if action not in ("approve", "reject", "delete"):
            raise Http404("Unknown action.")
        if AppointmentRequestDAO.get(pk) is None:
            raise Http404("Appointment request not found.")
        if action == "approve":
            AppointmentRequestDAO.approve(pk)
            messages.success(request, "The request was approved.")
        elif action == "reject":
            AppointmentRequestDAO.reject(pk)
            messages.warning(request, "The request was rejected.")
        else:
            AppointmentRequestDAO.delete(pk)
            messages.success(request, "The request was deleted.")
        return redirect("clinic:manage_appointments")
