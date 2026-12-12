"""Custom widget with configuration options."""
from django import forms
from django.utils.html import format_html
from django.utils.safestring import mark_safe


class CurrencyInput(forms.NumberInput):
    """A number input wrapped in a Bootstrap input-group.

    Options:
        prefix     - text shown before the number (default 'BDT')
        suffix     - text shown after the number (default '')
        min_value  - minimum allowed value
        step       - step of the number input
    Example: CurrencyInput(prefix="BDT", suffix="/ visit", min_value=100, step=50)
    """

    def __init__(self, prefix="BDT", suffix="", min_value=0, step=50, attrs=None):
        self.prefix = prefix
        self.suffix = suffix
        base = {"min": min_value, "step": step}
        base.update(attrs or {})
        super().__init__(attrs=base)

    def render(self, name, value, attrs=None, renderer=None):
        input_html = super().render(name, value, attrs, renderer)
        before = (
            format_html('<span class="input-group-text">{}</span>', self.prefix)
            if self.prefix else mark_safe("")
        )
        after = (
            format_html('<span class="input-group-text">{}</span>', self.suffix)
            if self.suffix else mark_safe("")
        )
        return format_html('<div class="input-group">{}{}{}</div>', before, input_html, after)
