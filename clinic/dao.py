"""DAO (Data Access Object) class: all CRUD operations of appointment requests."""
from .models import AppointmentRequest


class AppointmentRequestDAO:
    # ---- Create ---------------------------------------------------------------
    @staticmethod
    def create(patient, doctor, appointment_date, problem):
        return AppointmentRequest.objects.create(
            patient=patient,
            doctor=doctor,
            appointment_date=appointment_date,
            problem=problem,
        )

    # ---- Read -----------------------------------------------------------------
    @staticmethod
    def get(pk):
        return (
            AppointmentRequest.objects.select_related("patient", "doctor__department")
            .filter(pk=pk)
            .first()
        )

    @staticmethod
    def list_all(status=None):
        qs = AppointmentRequest.objects.select_related("patient", "doctor__department")
        if status in AppointmentRequest.Status.values:
            qs = qs.filter(status=status)
        return qs

    @staticmethod
    def list_for_patient(patient):
        return AppointmentRequest.objects.select_related("doctor__department").filter(
            patient=patient
        )

    @staticmethod
    def exists(patient, doctor, appointment_date):
        """True if the patient already requested this doctor on this date."""
        return AppointmentRequest.objects.filter(
            patient=patient, doctor=doctor, appointment_date=appointment_date
        ).exists()

    @staticmethod
    def count_by_status():
        counts = {s: 0 for s in AppointmentRequest.Status.values}
        for status in AppointmentRequest.objects.values_list("status", flat=True):
            counts[status] += 1
        return counts

    # ---- Update ---------------------------------------------------------------
    @staticmethod
    def update(pk, **fields):
        allowed = {"appointment_date", "problem", "status"}
        obj = AppointmentRequestDAO.get(pk)
        if obj is None:
            return None
        for key, value in fields.items():
            if key in allowed:
                setattr(obj, key, value)
        obj.save()
        return obj

    @staticmethod
    def approve(pk):
        return AppointmentRequestDAO.update(pk, status=AppointmentRequest.Status.APPROVED)

    @staticmethod
    def reject(pk):
        return AppointmentRequestDAO.update(pk, status=AppointmentRequest.Status.REJECTED)

    # ---- Delete ---------------------------------------------------------------
    @staticmethod
    def delete(pk):
        obj = AppointmentRequest.objects.filter(pk=pk).first()
        if obj is None:
            return False
        obj.delete()
        return True
