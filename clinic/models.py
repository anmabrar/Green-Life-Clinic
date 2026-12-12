from django.contrib.auth.models import User
from django.db import models
from django.utils.text import slugify


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    floor = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def slug(self):
        """Used in the department URL, e.g. 'medicine-department'."""
        return slugify(self.name)


class Specialization(models.TextChoices):
    MEDICINE = "Medicine", "Medicine"
    CHILD = "Child", "Child"
    SKIN = "Skin", "Skin"
    EYE = "Eye", "Eye"


class DoctorQuerySet(models.QuerySet):
    """Reusable query helpers: Doctor.objects.available().cheapest_first()"""

    def available(self):
        return self.filter(is_available=True)

    def in_department(self, name):
        return self.filter(department__name=name)

    def cheapest_first(self):
        return self.order_by("consultation_fee", "name")


class AvailableDoctorManager(models.Manager):
    """Custom manager: Doctor.available.all() returns only available doctors."""

    def get_queryset(self):
        return (
            DoctorQuerySet(self.model, using=self._db)
            .filter(is_available=True)
            .select_related("department")
        )


class Doctor(models.Model):
    name = models.CharField(max_length=120)
    department = models.ForeignKey(
        Department, on_delete=models.CASCADE, related_name="doctors"
    )
    specialization = models.CharField(max_length=20, choices=Specialization.choices)
    joining_date = models.DateField()
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2)
    is_available = models.BooleanField(default=True)

    objects = DoctorQuerySet.as_manager()  # default manager (first one declared)
    available = AvailableDoctorManager()   # custom manager for available doctors

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_specialization_display()})"


class PatientProfile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="patient_profile"
    )
    phone = models.CharField(max_length=15)
    address = models.TextField()

    def __str__(self):
        return f"Patient: {self.user.get_username()}"


class AppointmentRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    patient = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="appointment_requests"
    )
    doctor = models.ForeignKey(
        Doctor, on_delete=models.CASCADE, related_name="appointment_requests"
    )
    appointment_date = models.DateField()
    problem = models.TextField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["patient", "doctor", "appointment_date"],
                name="one_request_per_doctor_per_day",
            )
        ]

    def __str__(self):
        return f"{self.patient.get_username()} -> {self.doctor.name} on {self.appointment_date} [{self.status}]"
