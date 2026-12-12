from django.contrib import admin

from .models import AppointmentRequest, Department, Doctor, PatientProfile


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "floor")
    search_fields = ("name",)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "specialization", "joining_date", "consultation_fee", "is_available")
    list_filter = ("department", "specialization", "is_available")
    search_fields = ("name",)


@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "address")
    search_fields = ("user__username", "phone")


@admin.register(AppointmentRequest)
class AppointmentRequestAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "appointment_date", "status", "created_at")
    list_filter = ("status", "doctor")
    actions = ["approve_selected", "reject_selected"]

    @staticmethod
    def _set_status(queryset, status):
        # save() one by one (not queryset.update) so the notification email is sent
        for appointment in queryset:
            appointment.status = status
            appointment.save()

    @admin.action(description="Approve selected requests")
    def approve_selected(self, request, queryset):
        self._set_status(queryset, AppointmentRequest.Status.APPROVED)

    @admin.action(description="Reject selected requests")
    def reject_selected(self, request, queryset):
        self._set_status(queryset, AppointmentRequest.Status.REJECTED)
