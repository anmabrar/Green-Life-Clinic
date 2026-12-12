"""Create the sample departments and doctors (safe to run many times).

    python manage.py seed_demo
"""
from datetime import date

from django.core.management.base import BaseCommand

from clinic.models import Department, Doctor

DEPARTMENTS = [
    ("Medicine Department", 2),
    ("Child Care Department", 3),
    ("Skin Care Department", 1),
    ("Eye Care Department", 1),
]

DOCTORS = [
    # name, department, specialization, joining date, fee, available
    ("Dr. Rafiq Ahmed", "Medicine Department", "Medicine", date(2016, 5, 1), 800, True),
    ("Dr. Salma Begum", "Medicine Department", "Skin", date(2019, 8, 15), 1000, False),
    ("Dr. Tanvir Hasan", "Child Care Department", "Child", date(2014, 1, 10), 900, True),
    ("Dr. Nusrat Jahan", "Child Care Department", "Eye", date(2021, 3, 20), 700, True),
    ("Dr. Imran Hossain", "Medicine Department", "Medicine", date(2018, 6, 12), 850, True),
    ("Dr. Sharmin Sultana", "Child Care Department", "Child", date(2020, 9, 1), 950, False),
    ("Dr. Kamrul Hasan", "Skin Care Department", "Skin", date(2017, 2, 25), 1100, True),
    ("Dr. Farzana Akter", "Eye Care Department", "Eye", date(2022, 4, 5), 750, True),
    ("Dr. Anwar Karim", "Eye Care Department", "Eye", date(2015, 11, 30), 1200, True),
]


class Command(BaseCommand):
    help = "Create sample departments and doctors if they do not exist."

    def handle(self, *args, **options):
        depts = {}
        for name, floor in DEPARTMENTS:
            depts[name], _ = Department.objects.get_or_create(name=name, defaults={"floor": floor})
        created = 0
        for name, dept, spec, joined, fee, available in DOCTORS:
            _, was_created = Doctor.objects.get_or_create(
                name=name,
                defaults=dict(department=depts[dept], specialization=spec, joining_date=joined,
                              consultation_fee=fee, is_available=available),
            )
            created += was_created
        self.stdout.write(self.style.SUCCESS(
            f"Departments: {Department.objects.count()}, doctors: {Doctor.objects.count()} ({created} new)."))
