
from django import forms
from django.db.models.functions import Lower, Trim

from .models import (
    Activity,
    Company,
    Contact,
    Deal,
    Lead,
    FollowUp,
)


class BootstrapForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class CompanyForm(BootstrapForm):
    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        existing = Company.objects.annotate(
            normal_name=Lower(Trim("name"))
        ).filter(normal_name=name.lower())

        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)

        if existing.exists():
            raise forms.ValidationError(
                "A company with this name already exists."
            )

        return name

    class Meta:
        model = Company
        fields = [
            "name",
            "industry",
            "phone",
            "email",
            "account_manager",
        ]


class ContactForm(BootstrapForm):
    class Meta:
        model = Contact
        fields = [
            "company",
            "first_name",
            "last_name",
            "email",
            "phone",
            "assigned_to",
        ]


class LeadForm(BootstrapForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # A converted lead must not be changed through normal editing.
        if self.instance.pk and self.instance.status == "Converted":
            self.fields["status"].disabled = True
        else:
            self.fields["status"].choices = [
                choice
                for choice in Lead.STATUS_CHOICES
                if choice[0] != "Converted"
            ]

    class Meta:
        model = Lead
        fields = [
            "contact",
            "source",
            "status",
            "assigned_to",
            "notes",
        ]

        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class DealForm(BootstrapForm):
    class Meta:
        model = Deal
        fields = [
            "contact",
            "title",
            "stage",
            "value",
            "expected_close_date",
            "owner",
        ]

        widgets = {
            "expected_close_date": forms.DateInput(
                attrs={"type": "date"}
            ),
        }


class ActivityForm(BootstrapForm):
    class Meta:
        model = Activity
        fields = [
            "contact",
            "deal",
            "activity_type",
            "detail",
            "owner",
        ]

        widgets = {
            "detail": forms.Textarea(attrs={"rows": 3}),
        }




class FollowUpForm(BootstrapForm):
    class Meta:
        model = FollowUp
        fields = [
            "contact",
            "lead",
            "follow_up_type",
            "scheduled_for",
            "notes",
            "status",
            "assigned_to",
        ]

        widgets = {
            "scheduled_for": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["scheduled_for"].input_formats = [
            "%Y-%m-%dT%H:%M"
        ]

        self.fields["lead"].required = False

        contact_id = (
            self.data.get("contact")
            or self.initial.get("contact")
            or getattr(self.instance, "contact_id", None)
        )

        if hasattr(contact_id, "pk"):
            contact_id = contact_id.pk

        if contact_id:
            self.fields["lead"].queryset = Lead.objects.filter(
                contact_id=contact_id
            ).exclude(
                status__in=["Converted", "Lost"]
            )
        else:
            self.fields["lead"].queryset = Lead.objects.none()

        # Display the lead source and status in the dropdown.
        self.fields["lead"].label_from_instance = (
            lambda lead: f"{lead.contact} - {lead.source} ({lead.status})"
        )
