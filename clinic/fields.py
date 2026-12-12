"""Custom form field: Bangladeshi mobile phone number."""
import re

from django import forms
from django.core.exceptions import ValidationError


class BDPhoneField(forms.CharField):
    """Accepts 01712345678, 017-1234-5678, +8801712345678 ... and cleans it to 01712345678."""

    pattern = re.compile(r"^(?:\+?88)?(01[3-9]\d{8})$")
    default_error_messages = {
        "invalid": "Enter a valid Bangladeshi mobile number, e.g. 01712345678 or +8801712345678.",
    }

    def __init__(self, **kwargs):
        kwargs.setdefault("label", "Phone number")
        kwargs.setdefault("help_text", "11-digit mobile number, e.g. 01712345678.")
        super().__init__(**kwargs)
        self.widget.attrs.setdefault("placeholder", "01XXXXXXXXX")
        self.widget.attrs.setdefault("inputmode", "tel")

    def to_python(self, value):
        value = super().to_python(value)
        if value in self.empty_values:
            return ""
        cleaned = re.sub(r"[\s\-]", "", value)
        match = self.pattern.match(cleaned)
        if not match:
            raise ValidationError(self.error_messages["invalid"], code="invalid")
        return match.group(1)
