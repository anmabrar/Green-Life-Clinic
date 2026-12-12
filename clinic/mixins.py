from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Only logged-in staff users. Anonymous -> login page, other users -> 403."""

    def test_func(self):
        return self.request.user.is_staff


class PatientRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Only logged-in patients (users that have a patient profile)."""

    def test_func(self):
        return hasattr(self.request.user, "patient_profile")
