"""Tests of account activation and appointment notification emails (Job 03)."""
import re
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .dao import AppointmentRequestDAO
from .models import Department, Doctor, PatientProfile


class ActivationTests(TestCase):
    data = {"username": "newpat", "first_name": "New", "last_name": "Pat", "email": "new@example.com",
            "phone": "01912345678", "address": "Somewhere", "password1": "Strong#Pass91", "password2": "Strong#Pass91"}

    def test_activation_flow(self):
        self.client.post(reverse("clinic:register"), self.data)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["new@example.com"])
        link = re.search(r"http://\S+/activate/\S+/\S+/", mail.outbox[0].body).group(0)

        # cannot log in before activation
        self.assertFalse(self.client.login(username="newpat", password="Strong#Pass91"))
        r = self.client.post(reverse("clinic:login"), {"username": "newpat", "password": "Strong#Pass91"})
        self.assertContains(r, "not activated yet")
        r = self.client.post(reverse("clinic:login"), {"username": "newpat", "password": "wrong-password"})
        self.assertNotContains(r, "not activated yet")

        # the link activates the account
        r = self.client.get(link.replace("http://127.0.0.1:8000", ""))
        self.assertRedirects(r, reverse("clinic:login"))
        self.assertTrue(User.objects.get(username="newpat").is_active)
        self.assertTrue(self.client.login(username="newpat", password="Strong#Pass91"))

    def test_bad_link_fails(self):
        r = self.client.get(reverse("clinic:activate", args=["MQ", "bad-token"]))
        self.assertEqual(r.status_code, 400)


class StatusEmailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        dept = Department.objects.create(name="Medicine Department", floor=2)
        cls.doc = Doctor.objects.create(name="Dr. A", department=dept, specialization="Medicine",
                                        joining_date=date(2016, 5, 1), consultation_fee=800)
        cls.patient = User.objects.create_user("pat", email="pat@example.com", password="Patient@12345", first_name="Rahim")
        PatientProfile.objects.create(user=cls.patient, phone="01712345678", address="Dhaka")

    def make(self, days):
        return AppointmentRequestDAO.create(self.patient, self.doc, date.today() + timedelta(days=days), "Fever")

    def test_no_email_when_request_is_created(self):
        self.make(1)
        self.assertEqual(len(mail.outbox), 0)

    def test_email_on_approve_and_reject(self):
        approved, rejected = self.make(1), self.make(2)
        AppointmentRequestDAO.approve(approved.pk)
        AppointmentRequestDAO.reject(rejected.pk)
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn("approved", mail.outbox[0].subject)
        self.assertIn("rejected", mail.outbox[1].subject)
        self.assertEqual(mail.outbox[0].to, ["pat@example.com"])

    def test_email_sent_only_once_per_decision(self):
        req = self.make(1)
        AppointmentRequestDAO.approve(req.pk)
        AppointmentRequestDAO.approve(req.pk)       # same status again
        AppointmentRequestDAO.update(req.pk, problem="changed")
        self.assertEqual(len(mail.outbox), 1)

    def test_staff_page_sends_email(self):
        User.objects.create_user("staff", password="Staff@12345", is_staff=True)
        self.client.login(username="staff", password="Staff@12345")
        req = self.make(1)
        self.client.post(reverse("clinic:appointment_action", args=[req.pk, "approve"]))
        self.assertEqual(len(mail.outbox), 1)
