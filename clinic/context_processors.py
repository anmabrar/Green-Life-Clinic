from .models import Department


def clinic_globals(request):
    """Values available in every template (navbar dropdown, footer)."""
    return {
        "clinic_name": "Green Life Clinic",
        "nav_departments": Department.objects.all(),
    }
