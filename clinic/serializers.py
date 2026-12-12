from datetime import date

from rest_framework import serializers

from .models import Department, Doctor


class DepartmentSerializer(serializers.ModelSerializer):
    doctor_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ["id", "name", "floor", "doctor_count"]

    def get_doctor_count(self, obj):
        return obj.doctors.count()


class DoctorSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    specialization_display = serializers.CharField(source="get_specialization_display", read_only=True)

    class Meta:
        model = Doctor
        fields = [
            "id", "name", "department", "department_name",
            "specialization", "specialization_display",
            "joining_date", "consultation_fee", "is_available",
        ]

    def validate_consultation_fee(self, value):
        if value <= 0:
            raise serializers.ValidationError("The fee must be greater than zero.")
        return value

    def validate_joining_date(self, value):
        if value > date.today():
            raise serializers.ValidationError("The joining date cannot be in the future.")
        return value
