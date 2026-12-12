from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .dao import AppointmentRequestDAO
from .fields import BDPhoneField
from .forms import RegistrationForm
from .models import AppointmentRequest, Department, Doctor, PatientProfile


class BaseData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.dept = Department.objects.create(name="Medicine Department", floor=2)
        cls.doc = Doctor.objects.create(name="Dr. A", department=cls.dept, specialization="Medicine",
                                        joining_date=date(2016, 5, 1), consultation_fee=800)
        cls.busy = Doctor.objects.create(name="Dr. B", department=cls.dept, specialization="Skin",
                                         joining_date=date(2019, 8, 15), consultation_fee=1000, is_available=False)
        cls.staff = User.objects.create_user("staff", password="Staff@12345", is_staff=True)
        cls.patient = User.objects.create_user("pat", password="Patient@12345")
        PatientProfile.objects.create(user=cls.patient, phone="01712345678", address="Dhaka")
        cls.other = User.objects.create_user("other", password="Patient@12345")
        PatientProfile.objects.create(user=cls.other, phone="01812345678", address="Gazipur")


class ModelAndManagerTests(BaseData):
    def test_custom_manager_only_available(self):
        self.assertEqual(list(Doctor.available.all()), [self.doc])
        self.assertEqual(Doctor.objects.count(), 2)

    def test_related_records(self):
        self.assertEqual(self.dept.doctors.count(), 2)


class PhoneFieldTests(TestCase):
    def test_valid_and_normalised(self):
        f = BDPhoneField()
        self.assertEqual(f.clean("+880 1712-345678"), "01712345678")

    def test_invalid(self):
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            BDPhoneField().clean("12345")


class RegistrationTests(BaseData):
    data = {"username": "newpat", "first_name": "New", "last_name": "Pat", "email": "n@x.com",
            "phone": "01912345678", "address": "Somewhere", "password1": "Strong#Pass91", "password2": "Strong#Pass91"}

    def test_register_creates_inactive_user_and_profile(self):
        r = self.client.post(reverse("clinic:register"), self.data)
        self.assertRedirects(r, reverse("clinic:login"))
        self.assertTrue(PatientProfile.objects.filter(user__username="newpat", phone="01912345678").exists())
        self.assertFalse(User.objects.get(username="newpat").is_active)

    def test_password_mismatch(self):
        form = RegistrationForm({**self.data, "password2": "different"})
        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)

    def test_unique_username(self):
        form = RegistrationForm({**self.data, "username": "PAT"})
        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)


class ProfileTests(BaseData):
    def test_only_phone_and_address_editable(self):
        self.client.login(username="pat", password="Patient@12345")
        self.client.post(reverse("clinic:profile"), {"phone": "01512345678", "address": "New", "user": self.other.pk})
        p = PatientProfile.objects.get(user=self.patient)
        self.assertEqual((p.phone, p.address, p.user_id), ("01512345678", "New", self.patient.pk))


class AppointmentTests(BaseData):
    def setUp(self):
        self.client.login(username="pat", password="Patient@12345")
        self.day = date.today() + timedelta(days=3)

    def post(self, doctor=None, day=None):
        return self.client.post(reverse("clinic:appointment_new"), {
            "doctor": (doctor or self.doc).pk, "appointment_date": (day or self.day).isoformat(), "problem": "Fever"})

    def test_anonymous_redirected_to_login(self):
        self.client.logout()
        r = self.client.get(reverse("clinic:appointment_new"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("clinic:login"), r.url)

    def test_staff_cannot_request(self):
        self.client.login(username="staff", password="Staff@12345")
        self.assertEqual(self.client.get(reverse("clinic:appointment_new")).status_code, 403)

    def test_create_and_duplicate_blocked(self):
        self.assertEqual(self.post().status_code, 302)
        self.assertEqual(AppointmentRequest.objects.count(), 1)
        r = self.post()
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "already requested")
        self.assertEqual(AppointmentRequest.objects.count(), 1)

    def test_same_doctor_other_date_ok(self):
        self.post()
        self.post(day=self.day + timedelta(days=1))
        self.assertEqual(AppointmentRequest.objects.count(), 2)

    def test_past_date_and_unavailable_doctor_rejected(self):
        self.post(day=date.today() - timedelta(days=1))
        self.post(doctor=self.busy)
        self.assertEqual(AppointmentRequest.objects.count(), 0)

    def test_patient_cannot_cancel_others_request(self):
        req = AppointmentRequestDAO.create(self.other, self.doc, self.day, "x")
        r = self.client.post(reverse("clinic:appointment_cancel", args=[req.pk]))
        self.assertEqual(r.status_code, 404)


class DAOTests(BaseData):
    def test_crud(self):
        day = date.today() + timedelta(days=1)
        req = AppointmentRequestDAO.create(self.patient, self.doc, day, "pain")
        self.assertTrue(AppointmentRequestDAO.exists(self.patient, self.doc, day))
        AppointmentRequestDAO.reject(req.pk)
        self.assertEqual(AppointmentRequestDAO.get(req.pk).status, "Rejected")
        AppointmentRequestDAO.update(req.pk, problem="changed")
        self.assertEqual(AppointmentRequestDAO.get(req.pk).problem, "changed")
        self.assertTrue(AppointmentRequestDAO.delete(req.pk))
        self.assertIsNone(AppointmentRequestDAO.get(req.pk))


class StaffViewsTests(BaseData):
    def test_manage_doctors_permissions(self):
        url = reverse("clinic:manage_doctors")
        self.assertEqual(self.client.get(url).status_code, 302)          # anonymous -> login
        self.client.login(username="pat", password="Patient@12345")
        self.assertEqual(self.client.get(url).status_code, 403)          # patient -> forbidden
        self.client.login(username="staff", password="Staff@12345")
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_staff_doctor_crud(self):
        self.client.login(username="staff", password="Staff@12345")
        r = self.client.post(reverse("clinic:doctor_add"), {
            "name": "Dr. New", "department": self.dept.pk, "specialization": "Eye",
            "joining_date": "2020-01-01", "consultation_fee": "500", "is_available": "on"})
        self.assertRedirects(r, reverse("clinic:manage_doctors"))
        doc = Doctor.objects.get(name="Dr. New")
        self.client.post(reverse("clinic:doctor_edit", args=[doc.pk]), {
            "name": "Dr. New", "department": self.dept.pk, "specialization": "Eye",
            "joining_date": "2020-01-01", "consultation_fee": "550"})
        doc.refresh_from_db()
        self.assertEqual((int(doc.consultation_fee), doc.is_available), (550, False))
        self.client.post(reverse("clinic:doctor_delete", args=[doc.pk]))
        self.assertFalse(Doctor.objects.filter(pk=doc.pk).exists())

    def test_doctor_form_rejects_future_joining_date(self):
        self.client.login(username="staff", password="Staff@12345")
        future = (date.today() + timedelta(days=5)).isoformat()
        r = self.client.post(reverse("clinic:doctor_add"), {
            "name": "Dr. X", "department": self.dept.pk, "specialization": "Eye",
            "joining_date": future, "consultation_fee": "500"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "cannot be in the future")

    def test_approve_and_reject(self):
        req = AppointmentRequestDAO.create(self.patient, self.doc, date.today() + timedelta(days=1), "x")
        self.client.login(username="staff", password="Staff@12345")
        self.client.post(reverse("clinic:appointment_action", args=[req.pk, "approve"]))
        req.refresh_from_db(); self.assertEqual(req.status, "Approved")
        self.client.post(reverse("clinic:appointment_action", args=[req.pk, "reject"]))
        req.refresh_from_db(); self.assertEqual(req.status, "Rejected")


class PublicPagesTests(BaseData):
    def test_pages(self):
        for name in ("home", "doctor_list", "about", "enquiry", "register", "login"):
            self.assertEqual(self.client.get(reverse(f"clinic:{name}")).status_code, 200, name)
        self.assertEqual(self.client.get(reverse("clinic:doctor_detail", args=[self.doc.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("clinic:doctor_detail", args=[999])).status_code, 404)
        self.assertEqual(self.client.get(reverse("clinic:department", args=["medicine-department"])).status_code, 200)

    def test_search(self):
        r = self.client.get(reverse("clinic:doctor_list"), {"specialization": "Skin"})
        self.assertContains(r, "Dr. B")
        self.assertNotContains(r, "Dr. A<")

    def test_enquiry_methods(self):
        self.assertEqual(self.client.put(reverse("clinic:enquiry")).status_code, 405)

    def test_login_logout(self):
        self.assertTrue(self.client.login(username="pat", password="Patient@12345"))
        r = self.client.post(reverse("clinic:logout"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse("clinic:my_appointments")).status_code, 302)
