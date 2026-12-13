
import csv
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import DatabaseError, transaction
from django.db.models import Q, Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    ActivityForm,
    CompanyForm,
    ContactForm,
    DealForm,
    FollowUpForm,
    LeadForm,
)
from .models import Activity, Company, Contact, Deal, FollowUp, Lead, User


RECENT_DAYS = 7
RECENT_LIMIT = 5
PAGE_SIZE = 25

SEARCH_FIELDS = {
    "companies": ["name", "industry", "email"],
    "leads": ["contact__first_name", "contact__last_name", "source", "status"],
    "deals": ["title", "contact__first_name", "contact__last_name", "stage"],
    "followups": [
        "contact__first_name",
        "contact__last_name",
        "lead__contact__first_name",
        "lead__contact__last_name",
        "status",
        "follow_up_type",
        "notes",
    ],
}


def own_or_all(user, queryset, owner_field):
    return queryset if user.can_manage_all else queryset.filter(**{owner_field: user})


def allow_record(user, record, owner_name):
    if not user.can_manage_all and getattr(record, owner_name) != user:
        raise Http404("Record not found")


def list_context(request, queryset, search_fields):
    term = request.GET.get("q", "").strip()

    if term:
        condition = Q()
        for field in search_fields:
            condition |= Q(**{f"{field}__icontains": term})
        queryset = queryset.filter(condition)

    return queryset, term


def page_records(request, queryset):
    ordered = queryset.order_by(*queryset.model._meta.ordering, "pk")
    return Paginator(ordered, PAGE_SIZE).get_page(request.GET.get("page"))


def limit_form_choices(form, user):
    if user.can_manage_all:
        return form

    for field in ["account_manager", "assigned_to", "owner"]:
        if field in form.fields:
            form.fields[field].queryset = User.objects.filter(pk=user.pk)
            form.fields[field].initial = user

    if "company" in form.fields:
        form.fields["company"].queryset = Company.objects.filter(
            Q(account_manager=user) |
            Q(pk=form.instance.company_id)
        )

    if "contact" in form.fields:
        form.fields["contact"].queryset = Contact.objects.filter(
            assigned_to=user
        )

    if "deal" in form.fields:
        form.fields["deal"].queryset = Deal.objects.filter(owner=user)

    if "lead" in form.fields:
        form.fields["lead"].queryset = form.fields["lead"].queryset.filter(
            assigned_to=user
        )

    return form


@login_required
def dashboard(request):
    leads = own_or_all(request.user, Lead.objects.all(), "assigned_to")
    deals = own_or_all(request.user, Deal.objects.all(), "owner")
    activities = own_or_all(request.user, Activity.objects.all(), "owner")

    followups = own_or_all(
        request.user,
        FollowUp.objects.all(),
        "assigned_to"
    )

    today = timezone.localdate()

    pending_followups = followups.filter(status="Pending")

    return render(request, "crm/dashboard.html", {
        "lead_total": leads.count(),
        "deal_total": deals.count(),
        "recent_activity_count": activities.filter(
            created_at__gte=timezone.now() - timedelta(days=RECENT_DAYS)
        ).count(),
        "open_deal_total": deals.exclude(
            stage__in=["Won", "Lost"]
        ).count(),
        "pipeline_value": deals.exclude(
            stage__in=["Won", "Lost"]
        ).aggregate(total=Sum("value"))["total"] or 0,
        "recent_activities": activities.select_related(
            "owner", "contact", "deal"
        )[:RECENT_LIMIT],

        # Follow-up summary
        "followup_due_today": pending_followups.filter(
            scheduled_for__date=today
        ).count(),
        "followup_overdue": pending_followups.filter(
            scheduled_for__date__lt=today
        ).count(),
        "followup_upcoming": pending_followups.filter(
            scheduled_for__date__gt=today
        ).count(),
    })

@login_required
def company_list(request):
    companies = own_or_all(
        request.user,
        Company.objects.all(),
        "account_manager"
    )

    companies, term = list_context(
        request, companies, SEARCH_FIELDS["companies"]
    )

    page = page_records(request, companies)

    return render(request, "crm/company_list.html", {
        "companies": page,
        "page_obj": page,
        "term": term,
    })


@login_required
def company_form(request, pk=None):
    company = get_object_or_404(Company, pk=pk) if pk else None

    if company:
        allow_record(request.user, company, "account_manager")

    form = limit_form_choices(
        CompanyForm(request.POST or None, instance=company),
        request.user
    )

    if form.is_valid():
        saved = form.save(commit=False)

        if not request.user.can_manage_all:
            saved.account_manager = request.user

        saved.save()
        messages.success(request, "Company saved.")
        return redirect("company_list")

    return render(request, "crm/form.html", {
        "form": form,
        "title": "Edit company" if company else "Add company",
    })


@login_required
def contact_list(request):
    contacts = own_or_all(
        request.user,
        Contact.objects.select_related("company", "assigned_to"),
        "assigned_to"
    )

    contacts, term = list_context(
        request,
        contacts,
        ["first_name", "last_name", "company__name", "email"]
    )

    page = page_records(request, contacts)

    return render(request, "crm/contact_list.html", {
        "contacts": page,
        "page_obj": page,
        "term": term,
    })


@login_required
def contact_form(request, pk=None):
    contact = get_object_or_404(Contact, pk=pk) if pk else None

    if contact:
        allow_record(request.user, contact, "assigned_to")

    form = limit_form_choices(
        ContactForm(request.POST or None, instance=contact),
        request.user
    )

    if form.is_valid():
        saved = form.save(commit=False)

        if not request.user.can_manage_all:
            saved.assigned_to = request.user

        saved.save()
        messages.success(request, "Contact saved.")
        return redirect("contact_list")

    return render(request, "crm/form.html", {
        "form": form,
        "title": "Edit contact" if contact else "Add contact",
    })


@login_required
def lead_list(request):
    leads = own_or_all(
        request.user,
        Lead.objects.select_related("contact", "assigned_to"),
        "assigned_to"
    )

    leads, term = list_context(
        request, leads, SEARCH_FIELDS["leads"]
    )

    page = page_records(request, leads)

    return render(request, "crm/lead_list.html", {
        "leads": page,
        "page_obj": page,
        "term": term,
    })


@login_required
def lead_form(request, pk=None):
    lead = get_object_or_404(Lead, pk=pk) if pk else None

    if lead:
        allow_record(request.user, lead, "assigned_to")

    form = limit_form_choices(
        LeadForm(request.POST or None, instance=lead),
        request.user
    )

    if form.is_valid():
        saved = form.save(commit=False)

        if not request.user.can_manage_all:
            saved.assigned_to = request.user

        saved.save()
        messages.success(request, "Lead saved.")
        return redirect("lead_list")

    return render(request, "crm/form.html", {
        "form": form,
        "title": "Edit lead" if lead else "Add lead",
    })


@login_required
def convert_lead(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    allow_record(request.user, lead, "assigned_to")

    if request.method != "POST":
        return redirect("lead_list")

    try:
        with transaction.atomic():
            lead = get_object_or_404(
                Lead.objects.select_for_update(),
                pk=pk
            )

            allow_record(request.user, lead, "assigned_to")

            if lead.status == "Converted" or Deal.objects.filter(
                source_lead=lead
            ).exists():
                messages.info(
                    request,
                    "This lead has already been converted."
                )
                return redirect("lead_list")

            if lead.status == "Lost":
                messages.info(
                    request,
                    "Lost leads cannot be converted."
                )
                return redirect("lead_list")

            deal = Deal.objects.create(
                contact=lead.contact,
                source_lead=lead,
                title=f"{lead.contact.company.name} ({lead.source})"[:120],
                owner=lead.assigned_to,
            )

            lead.status = "Converted"
            lead.save(update_fields=["status"])

    except DatabaseError:
        messages.error(
            request,
            "This lead could not be converted; no changes were saved. "
            "Please try again."
        )
        return redirect("lead_list")

    messages.success(request, "Lead converted to a deal.")
    return redirect("deal_edit", pk=deal.pk)


@login_required
def deal_list(request):
    deals = own_or_all(
        request.user,
        Deal.objects.select_related("contact", "owner"),
        "owner"
    )

    deals, term = list_context(
        request, deals, SEARCH_FIELDS["deals"]
    )

    page = page_records(request, deals)

    return render(request, "crm/deal_list.html", {
        "deals": page,
        "page_obj": page,
        "term": term,
    })


@login_required
def deal_form(request, pk=None):
    deal = get_object_or_404(Deal, pk=pk) if pk else None

    if deal:
        allow_record(request.user, deal, "owner")

    form = limit_form_choices(
        DealForm(request.POST or None, instance=deal),
        request.user
    )

    if form.is_valid():
        saved = form.save(commit=False)

        if not request.user.can_manage_all:
            saved.owner = request.user

        saved.save()
        messages.success(request, "Deal saved.")
        return redirect("deal_list")

    return render(request, "crm/form.html", {
        "form": form,
        "title": "Edit deal" if deal else "Add deal",
    })


@login_required
def activity_list(request):
    activities = own_or_all(
        request.user,
        Activity.objects.select_related("owner", "contact", "deal"),
        "owner"
    )

    page = page_records(request, activities)

    return render(request, "crm/activity_list.html", {
        "activities": page,
        "page_obj": page,
    })


@login_required
def activity_form(request):
    form = limit_form_choices(
        ActivityForm(request.POST or None),
        request.user
    )

    if form.is_valid():
        saved = form.save(commit=False)

        if not request.user.can_manage_all:
            saved.owner = request.user

        saved.save()
        messages.success(request, "Activity logged.")
        return redirect("activity_list")

    return render(request, "crm/form.html", {
        "form": form,
        "title": "Log activity",
    })


@login_required
def followup_list(request):
    followups = own_or_all(
        request.user,
        FollowUp.objects.select_related(
            "contact", "lead", "assigned_to"
        ),
        "assigned_to"
    )

    followups, term = list_context(
        request, followups, SEARCH_FIELDS["followups"]
    )

    page = page_records(request, followups)

    return render(request, "crm/followup_list.html", {
        "followups": page,
        "page_obj": page,
        "term": term,
    })


@login_required
def followup_leads_for_contact(request):
    contact_id = request.GET.get("contact_id")

    if not contact_id:
        return JsonResponse({"leads": []})

    contact = get_object_or_404(Contact, pk=contact_id)
    allow_record(request.user, contact, "assigned_to")

    leads = Lead.objects.filter(
        contact=contact
    ).exclude(
        status__in=["Converted", "Lost"]
    )

    if not request.user.can_manage_all:
        leads = leads.filter(assigned_to=request.user)

    return JsonResponse({
        "leads": [
            {
                "id": lead.pk,
                "label": f"{lead.contact} - {lead.source} ({lead.status})",
            }
            for lead in leads.order_by("pk")
        ]
    })



@login_required
def followup_form(request, pk=None):
    followup = get_object_or_404(
        FollowUp, pk=pk
    ) if pk else None

    if followup:
        allow_record(request.user, followup, "assigned_to")

    initial = {}

    if not followup and request.method == "GET":
        contact_id = request.GET.get("contact")
        lead_id = request.GET.get("lead")

        if contact_id:
            contact = get_object_or_404(Contact, pk=contact_id)
            allow_record(request.user, contact, "assigned_to")
            initial["contact"] = contact

            if lead_id:
                lead = get_object_or_404(
                    Lead.objects.exclude(
                        status__in=["Converted", "Lost"]
                    ),
                    pk=lead_id,
                    contact=contact,
                )
                allow_record(request.user, lead, "assigned_to")
                initial["lead"] = lead

    form = limit_form_choices(
        FollowUpForm(
            request.POST or None,
            instance=followup,
            initial=initial,
        ),
        request.user
    )

    if form.is_valid():
        saved = form.save(commit=False)

        if not request.user.can_manage_all:
            saved.assigned_to = request.user

        if saved.status == "Completed":
            if not saved.completed_at:
                saved.completed_at = timezone.now()
        else:
            saved.completed_at = None

        saved.save()
        messages.success(request, "Follow-up saved.")
        return redirect("followup_list")

    return render(request, "crm/form.html", {
        "form": form,
        "title": "Edit follow-up" if followup else "Add follow-up",
    })



@login_required
def export_csv(request, record_type):
    config = {
        "companies": (
            Company,
            "account_manager",
            ["Name", "Industry", "Phone", "Email", "Account manager", "Created"],
        ),
        "leads": (
            Lead,
            "assigned_to",
            ["Contact", "Company", "Source", "Status", "Assigned to", "Created"],
        ),
        "deals": (
            Deal,
            "owner",
            ["Title", "Contact", "Company", "Stage", "Value (R)", "Expected close date", "Owner"],
        ),
        "followups": (
            FollowUp,
            "assigned_to",
            ["Contact", "Related lead", "Type", "Scheduled for", "Notes", "Status", "Assigned to"],
        ),
    }

    if record_type not in config:
        raise Http404("Unknown export")

    model, owner_field, headers = config[record_type]

    rows = own_or_all(
        request.user,
        model.objects.all(),
        owner_field
    )

    rows, term = list_context(
        request,
        rows,
        SEARCH_FIELDS[record_type]
    )

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="techbridge_{record_type}_'
        f'{timezone.localdate().isoformat()}.csv"'
    )

    writer = csv.writer(response)
    writer.writerow(headers)

    for item in rows:
        if record_type == "companies":
            values = [
                item.name,
                item.industry,
                item.phone,
                item.email,
                item.account_manager.username,
                timezone.localtime(item.created_at).strftime("%d/%m/%Y"),
            ]

        elif record_type == "leads":
            values = [
                str(item.contact),
                item.contact.company.name,
                item.source,
                item.status,
                item.assigned_to.username,
                timezone.localtime(item.created_at).strftime("%d/%m/%Y"),
            ]

        elif record_type == "deals":
            values = [
                item.title,
                str(item.contact),
                item.contact.company.name,
                item.stage,
                f"{item.value:.2f}",
                item.expected_close_date.strftime("%d/%m/%Y")
                if item.expected_close_date else "",
                item.owner.username,
            ]

        else:
            values = [
                str(item.contact),
                str(item.lead) if item.lead else "",
                item.follow_up_type,
                timezone.localtime(item.scheduled_for).strftime("%d/%m/%Y %H:%M"),
                item.notes,
                item.status,
                item.assigned_to.username,
            ]

        writer.writerow([csv_cell(value) for value in values])

    return response
