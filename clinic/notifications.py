"""Emails: account activation and appointment status notifications."""
import logging

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

logger = logging.getLogger(__name__)
CLINIC = "Green Life Clinic"


def _absolute(path):
    return settings.SITE_URL.rstrip("/") + path


def _send(subject, body, to_email):
    """Send one email; never raise (a mail problem must not break the website)."""
    if not to_email:
        return False
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [to_email], fail_silently=False)
        return True
    except Exception:  # noqa: BLE001 - SMTP / network errors
        logger.exception("Could not send email to %s", to_email)
        return False


def build_activation_link(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return _absolute(reverse("clinic:activate", args=[uid, token]))


def send_activation_email(user):
    name = user.first_name or user.username
    body = (
        f"Hello {name},\n\n"
        f"Thank you for registering at {CLINIC}.\n"
        "Please click the link below to activate your account:\n\n"
        f"{build_activation_link(user)}\n\n"
        "If you did not register, you can ignore this email.\n\n"
        f"{CLINIC}"
    )
    return _send(f"Activate your {CLINIC} account", body, user.email)


def send_appointment_status_email(appointment):
    patient = appointment.patient
    name = patient.first_name or patient.username
    approved = appointment.status == "Approved"
    result = "approved" if approved else "rejected"
    lines = [
        f"Hello {name},",
        "",
        f"Your appointment request with {appointment.doctor.name} "
        f"({appointment.doctor.department.name}) for {appointment.appointment_date:%d %B %Y} "
        f"has been {result}.",
    ]
    if approved:
        lines += ["", f"Consultation fee: {appointment.doctor.consultation_fee:.0f} BDT.",
                  "Please arrive 15 minutes early."]
    else:
        lines += ["", "You may request another date or another doctor from our website."]
    lines += ["", CLINIC]
    return _send(f"Your appointment request was {result}", "\n".join(lines), patient.email)
