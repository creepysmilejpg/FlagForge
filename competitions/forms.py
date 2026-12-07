from django import forms
from django.contrib.auth.hashers import make_password
from .models import Challenge


class FlagSubmissionForm(forms.Form):
    flag = forms.CharField(
        max_length=255,
        strip=False,
        label="Enter flag",
        widget=forms.TextInput(attrs={
            "placeholder": "flag{...}",
            "autocomplete": "off",
            "required": True,
        }),
    )


class ChallengeAdminForm(forms.ModelForm):
    flag = forms.CharField(
        label="Correct flag",
        required=False,
        strip=False,
        widget=forms.PasswordInput(render_value=False),
        help_text="Required when creating a challenge. Leave blank when editing to keep the current flag.",
    )

    class Meta:
        model = Challenge
        fields = ["title", "description", "category", "points", "is_published"]

    def clean_points(self):
        points = self.cleaned_data["points"]
        if points < 1 or points > 10000:
            raise forms.ValidationError("Points must be between 1 and 10,000.")
        return points

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("flag"):
            self.add_error("flag", "A correct flag is required for a new challenge.")
        return cleaned

    def save(self, commit=True):
        challenge = super().save(commit=False)
        submitted_flag = self.cleaned_data.get("flag")
        if submitted_flag:
            challenge.flag_hash = make_password(submitted_flag)
        if commit:
            challenge.save()
            self.save_m2m()
        return challenge
