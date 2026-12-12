"""Tests of the REST API (Job 03)."""
from datetime import date

from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Department, Doctor


class ApiBase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.medicine = Department.objects.create(name="Medicine Department", floor=2)
        cls.child = Department.objects.create(name="Child Care Department", floor=3)
        specs = ["Medicine", "Skin", "Child", "Eye", "Medicine", "Child", "Skin"]
        for i, spec in enumerate(specs, start=1):
            Doctor.objects.create(
                name=f"Dr. Doctor{i}", specialization=spec, joining_date=date(2020, 1, i),
                consultation_fee=500 + i * 100, is_available=(i % 2 == 1),
                department=cls.medicine if i <= 4 else cls.child)
        cls.user = User.objects.create_user("patient", password="Patient@12345")
        cls.admin = User.objects.create_user("boss", password="Admin@12345", is_staff=True)
        cls.user_token = Token.objects.create(user=cls.user)
        cls.admin_token = Token.objects.create(user=cls.admin)

    def auth(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    payload = {"name": "Dr. New", "department": None, "specialization": "Eye",
               "joining_date": "2021-05-05", "consultation_fee": "700.00", "is_available": True}

    def new_payload(self, **extra):
        return {**self.payload, "department": self.medicine.pk, **extra}


class ReadApiTests(ApiBase):
    def test_anyone_can_read_departments_and_doctors(self):
        self.assertEqual(self.client.get("/api/departments/").status_code, 200)
        r = self.client.get("/api/doctors/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("department_name", r.data["results"][0])

    def test_doctor_detail_and_404(self):
        doc = Doctor.objects.first()
        self.assertEqual(self.client.get(f"/api/doctors/{doc.pk}/").data["name"], doc.name)
        self.assertEqual(self.client.get("/api/doctors/9999/").status_code, 404)

    def test_pagination_five_per_page(self):
        first = self.client.get("/api/doctors/").data
        self.assertEqual(first["count"], 7)
        self.assertEqual(len(first["results"]), 5)
        self.assertIsNotNone(first["next"])
        second = self.client.get("/api/doctors/?page=2").data
        self.assertEqual(len(second["results"]), 2)

    def test_search_by_name_and_department(self):
        by_name = self.client.get("/api/doctors/?search=Doctor3").data
        self.assertEqual([d["name"] for d in by_name["results"]], ["Dr. Doctor3"])
        by_dept = self.client.get("/api/doctors/?search=Child Care").data
        self.assertEqual(by_dept["count"], 3)

    def test_filter_by_specialization_and_availability(self):
        r = self.client.get("/api/doctors/?specialization=Skin").data
        self.assertEqual(r["count"], 2)
        r = self.client.get("/api/doctors/?is_available=true").data
        self.assertEqual(r["count"], 4)
        r = self.client.get("/api/doctors/?specialization=Medicine&is_available=false").data
        self.assertEqual(r["count"], 0)

    def test_ordering(self):
        r = self.client.get("/api/doctors/?ordering=-consultation_fee").data
        self.assertEqual(r["results"][0]["name"], "Dr. Doctor7")


class TokenAndPermissionTests(ApiBase):
    def test_token_is_issued_for_valid_login(self):
        r = self.client.post("/api/token/", {"username": "patient", "password": "Patient@12345"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["token"], self.user_token.key)

    def test_inactive_account_gets_no_token(self):
        User.objects.create_user("sleepy", password="Patient@12345", is_active=False)
        r = self.client.post("/api/token/", {"username": "sleepy", "password": "Patient@12345"})
        self.assertEqual(r.status_code, 400)

    def test_anonymous_cannot_write(self):
        self.assertEqual(self.client.post("/api/doctors/", self.new_payload(), format="json").status_code, 401)
        doc = Doctor.objects.first()
        self.assertEqual(self.client.patch(f"/api/doctors/{doc.pk}/", {"is_available": False}, format="json").status_code, 401)
        self.assertEqual(self.client.delete(f"/api/doctors/{doc.pk}/").status_code, 401)

    def test_invalid_token_is_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token wrong")
        self.assertEqual(self.client.post("/api/doctors/", self.new_payload(), format="json").status_code, 401)

    def test_token_user_can_add_and_update(self):
        self.auth(self.user_token)
        r = self.client.post("/api/doctors/", self.new_payload(), format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["department_name"], "Medicine Department")
        pk = r.data["id"]
        r = self.client.patch(f"/api/doctors/{pk}/", {"consultation_fee": "750.00"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Doctor.objects.get(pk=pk).consultation_fee, 750)
        r = self.client.put(f"/api/doctors/{pk}/", self.new_payload(name="Dr. Renamed"), format="json")
        self.assertEqual(r.status_code, 200)

    def test_normal_user_cannot_delete_but_admin_can(self):
        doc = Doctor.objects.first()
        self.auth(self.user_token)
        self.assertEqual(self.client.delete(f"/api/doctors/{doc.pk}/").status_code, 403)
        self.assertTrue(Doctor.objects.filter(pk=doc.pk).exists())
        self.auth(self.admin_token)
        self.assertEqual(self.client.delete(f"/api/doctors/{doc.pk}/").status_code, 204)
        self.assertFalse(Doctor.objects.filter(pk=doc.pk).exists())

    def test_validation_errors(self):
        self.auth(self.user_token)
        r = self.client.post("/api/doctors/", self.new_payload(consultation_fee="0"), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("consultation_fee", r.data)
        r = self.client.post("/api/doctors/", self.new_payload(specialization="Dentist"), format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/api/doctors/", self.new_payload(joining_date="2999-01-01"), format="json")
        self.assertEqual(r.status_code, 400)

    def test_department_permissions(self):
        self.assertEqual(self.client.post("/api/departments/", {"name": "X", "floor": 1}).status_code, 401)
        self.auth(self.user_token)
        r = self.client.post("/api/departments/", {"name": "Eye Care Department", "floor": 1}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.delete(f"/api/departments/{r.data['id']}/").status_code, 403)
