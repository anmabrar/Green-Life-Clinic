"""Send an email to the patient when a request is approved or rejected.

Using signals means the email is sent whatever changes the status:
the staff page, the DAO class, the Django admin or the API.
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import AppointmentRequest
from .notifications import send_appointment_status_email


@receiver(pre_save, sender=AppointmentRequest)
def remember_old_status(sender, instance, **kwargs):
    instance._old_status = (
        AppointmentRequest.objects.filter(pk=instance.pk)
        .values_list("status", flat=True).first()
        if instance.pk else None
    )


@receiver(post_save, sender=AppointmentRequest)
def notify_patient(sender, instance, **kwargs):
    decided = instance.status in (AppointmentRequest.Status.APPROVED, AppointmentRequest.Status.REJECTED)
    if decided and getattr(instance, "_old_status", None) != instance.status:
        send_appointment_status_email(instance)
