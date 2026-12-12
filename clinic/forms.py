from datetime import date

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from .dao import AppointmentRequestDAO
from .fields import BDPhoneField
from .models import AppointmentRequest, Doctor, PatientProfile
from .widgets import CurrencyInput


class BootstrapMixin:
    """Adds Bootstrap CSS classes to widgets, and 'is-invalid' to widgets that have errors."""

    def _style(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css = "form-check-input"
            elif isinstance(widget, forms.Select):
                css = "form-select"
            else:
                css = "form-control"
            widget.attrs["class"] = (widget.attrs.get("class", "") + " " + css).strip()

    def full_clean(self):
        super().full_clean()
        if self.is_bound and self._errors:
            for name in self._errors:
                if name in self.fields:
                    widget = self.fields[name].widget
                    widget.attrs["class"] = (widget.attrs.get("class", "") + " is-invalid").strip()


# ---------------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------------
class StyledAuthenticationForm(BootstrapMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()

    def clean(self):
        try:
            return super().clean()
        except ValidationError:
            # Inactive users fail authenticate(). If the password is right, tell the
            # patient the real reason instead of a generic "incorrect password" message.
            username = self.cleaned_data.get("username") or ""
            password = self.cleaned_data.get("password") or ""
            user = User.objects.filter(username__iexact=username, is_active=False).first()
            if user is not None and user.check_password(password):
                raise ValidationError(
                    "Your account is not activated yet. Please click the activation link we emailed you.",
                    code="inactive",
                )
            raise


# ---------------------------------------------------------------------------------
# Patient registration: a plain Form built "from scratch" (validated and saved by hand)
# ---------------------------------------------------------------------------------
class RegistrationForm(BootstrapMixin, forms.Form):
    username = forms.CharField(max_length=150)
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField()
    phone = BDPhoneField()
    address = forms.CharField(widget=forms.Textarea)
    password1 = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # labels
        self.fields["username"].label = "Username"
        self.fields["first_name"].label = "First name"
        self.fields["last_name"].label = "Last name"
        self.fields["email"].label = "Email address"
        self.fields["address"].label = "Home address"
        self.fields["password1"].label = "Password"
        self.fields["password2"].label = "Confirm password"
        # help texts
        self.fields["username"].help_text = "Letters, digits and @/./+/-/_ only. Must be unique."
        self.fields["password1"].help_text = "At least 8 characters; not too common and not only digits."
        self.fields["password2"].help_text = "Type the same password again."
        # initial values
        self.fields["phone"].initial = "01"
        # css classes / widget options
        self.fields["address"].widget.attrs.update({"rows": 3})
        self.fields["username"].widget.attrs.update({"autofocus": True, "autocomplete": "username"})
        self.fields["password1"].widget.attrs.update({"autocomplete": "new-password"})
        self.fields["password2"].widget.attrs.update({"autocomplete": "new-password"})
        self._style()

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("This username is already taken.")
        return username

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2:
            if p1 != p2:
                self.add_error("password2", "The two passwords do not match.")
            else:
                try:
                    candidate = User(username=cleaned.get("username", ""), email=cleaned.get("email", ""))
                    validate_password(p1, user=candidate)
                except ValidationError as error:
                    self.add_error("password1", error)
        return cleaned

    def save(self):
        """Create the (inactive) built-in User and the PatientProfile together."""
        data = self.cleaned_data
        with transaction.atomic():
            user = User.objects.create_user(
                username=data["username"],
                email=data["email"],
                password=data["password1"],
                first_name=data["first_name"],
                last_name=data["last_name"],
                is_active=False,   # must activate the account through the emailed link
            )
            PatientProfile.objects.create(user=user, phone=data["phone"], address=data["address"])
        return user


# ---------------------------------------------------------------------------------
# Patient profile: partial form - only phone and address can be changed
# ---------------------------------------------------------------------------------
class PatientProfileForm(BootstrapMixin, forms.ModelForm):
    phone = BDPhoneField()

    class Meta:
        model = PatientProfile
        fields = ["phone", "address"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


# ---------------------------------------------------------------------------------
# Appointment request (model form)
# ---------------------------------------------------------------------------------
class AppointmentRequestForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = AppointmentRequest
        fields = ["doctor", "appointment_date", "problem"]
        labels = {"appointment_date": "Preferred date", "problem": "Describe your problem"}
        widgets = {
            "appointment_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "problem": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, patient=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.patient = patient
        self.fields["doctor"].queryset = Doctor.available.all()  # custom manager
        self.fields["doctor"].empty_label = "-- choose a doctor --"
        self.fields["appointment_date"].widget.attrs["min"] = date.today().isoformat()
        self._style()

    def clean_appointment_date(self):
        chosen = self.cleaned_data["appointment_date"]
        if chosen < date.today():
            raise ValidationError("The appointment date cannot be in the past.")
        return chosen

    def clean(self):
        cleaned = super().clean()
        doctor, chosen = cleaned.get("doctor"), cleaned.get("appointment_date")
        if self.patient and doctor and chosen:
            if AppointmentRequestDAO.exists(self.patient, doctor, chosen):
                raise ValidationError(
                    "You have already requested an appointment with this doctor on this date."
                )
        return cleaned


# ---------------------------------------------------------------------------------
# Doctor add / edit (model form with customised built-in widgets + custom widget)
# ---------------------------------------------------------------------------------
class DoctorForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Doctor
        fields = ["name", "department", "specialization", "joining_date",
                  "consultation_fee", "is_available"]
        labels = {"consultation_fee": "Consultation fee", "is_available": "Available for appointments"}
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Dr. Rahim Uddin", "autofocus": True}),
            "department": forms.Select(),
            "specialization": forms.Select(),
            "joining_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "consultation_fee": CurrencyInput(prefix="BDT", suffix="per visit", min_value=100, step=50),
            "is_available": forms.CheckboxInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["joining_date"].widget.attrs["max"] = date.today().isoformat()
        self._style()

    def clean_joining_date(self):
        joined = self.cleaned_data["joining_date"]
        if joined > date.today():
            raise ValidationError("The joining date cannot be in the future.")
        return joined

    def clean_consultation_fee(self):
        fee = self.cleaned_data["consultation_fee"]
        if fee <= 0:
            raise ValidationError("The fee must be greater than zero.")
        return fee
