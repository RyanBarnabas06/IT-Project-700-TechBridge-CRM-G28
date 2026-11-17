"""Fictional regional data for the private group presentation."""
from datetime import timedelta
from decimal import Decimal


COMPANIES = [
    ('Coral Crescent Dental', 'Umhlanga', 'Dental', 'Asha', 'Naidoo'),
    ('Lagoon Lantern Logistics', 'Durban', 'Logistics', 'Sipho', 'Dlamini'),
    ('Palm Cove Guesthouse', 'Umhlanga', 'Hospitality', 'Leila', 'Peters'),
    ('Berea Birch Accountants', 'Berea', 'Professional services', 'Musa', 'Mkhize'),
    ('Ocean Grove Retail', 'La Lucia', 'Retail', 'Nadia', 'Singh'),
    ('Harbour Finch Freight', 'Durban Harbour', 'Logistics', 'Ethan', 'Jacobs'),
    ('Ridge Cedar Legal', 'Umhlanga Ridge', 'Legal services', 'Thandi', 'Zulu'),
    ('Glenwood Orchid Wellness', 'Glenwood', 'Wellness', 'Imran', 'Khan'),
    ('Coastline Amber Cafe', 'Durban North', 'Hospitality', 'Zoe', 'Meyer'),
    ('Morningside Maple Print', 'Morningside', 'Printing', 'Sanele', 'Cele'),
    ('Pearl Sand Engineering', 'Umhlanga', 'Engineering', 'Priya', 'Pillay'),
    ('Springfield Kestrel Parts', 'Springfield', 'Retail', 'Neo', 'Molefe'),
    ('Gateway Fern Travel', 'Umhlanga Ridge', 'Travel', 'Amina', 'Patel'),
    ('Bluff Horizon Repairs', 'Bluff', 'Repairs', 'Liam', 'Botha'),
    ('Sunningdale Reed Design', 'Sunningdale', 'Design', 'Chloe', 'Adams'),
    ('Pinetown Willow Packaging', 'Pinetown', 'Manufacturing', 'Ayanda', 'Ndlovu'),
    ('Coastal Quill Consulting', 'La Lucia', 'Professional services', 'Rohan', 'Govender'),
    ('Westville Acorn Training', 'Westville', 'Training', 'Lerato', 'Mokoena'),
    ('Blue Dune Optics', 'Umhlanga Rocks', 'Optometry', 'Sofia', 'Daniels'),
    ('Riverbank Moss Foods', 'Riverhorse Valley', 'Food distribution', 'Bheki', 'Buthelezi'),
]


EXTRA_NAMES = [
    'Aloe Quay', 'Banyan Coast', 'Crescent Finch', 'Dune Orchard',
    'Estuary Pine', 'Fern Harbour', 'Golden Reed', 'Harbour Laurel',
    'Indigo Palm', 'Jade Ridge', 'Kingfisher Grove', 'Lagoon Cedar',
    'Maple Shore', 'Nutmeg Bay', 'Olive Tide', 'Palm Orchard',
    'Quartz Cove', 'Reed Horizon', 'Saffron Park', 'Tamarind Coast',
]
EXTRA_PEOPLE = ['Kavya', 'Sibusiso', 'Mariam', 'Andile', 'Farah', 'Daniel', 'Nokuthula', 'Yusuf', 'Tara', 'Bongani', 'Anika', 'Karabo', 'Hannah', 'Ravi', 'Nomsa', 'Nathan', 'Meera', 'Lwazi', 'Sara', 'Joshua', 'Naledi', 'Amir', 'Olivia', 'Themba', 'Ishara', 'Caleb', 'Zinhle', 'Arjun', 'Emma', 'Sandile', 'Kiara', 'Kabelo', 'Grace', 'Vikram', 'Lindiwe', 'Adam', 'Nisha', 'Siyanda', 'Layla', 'Gabriel', 'Palesa', 'Omar', 'Ava', 'Mandla', 'Devika', 'Noah', 'Busisiwe', 'Kiran', 'Mia', 'Vusi', 'Rhea', 'Teboho', 'Isabel', 'Sanjay', 'Nandi', 'Isaac', 'Anjali', 'Nkosinathi', 'Yasmin', 'Michael']
EXTRA_SECTORS = [('Services', 'Professional services'), ('Supplies', 'Retail'), ('Hospitality', 'Hospitality')]
for group, (suffix, sector) in enumerate(EXTRA_SECTORS):
    for index, label in enumerate(EXTRA_NAMES):
        original = COMPANIES[index]
        COMPANIES.append((label + ' ' + suffix, original[1], sector, EXTRA_PEOPLE[group * 20 + index], original[4]))


def populate():
    from django.db import transaction
    from django.utils import timezone
    from crm.models import Activity, Company, Contact, Deal, Lead, User

    rep = User.objects.get(username='rep')
    north, created = User.objects.get_or_create(
        username='rep_north', defaults={'first_name': 'North Coast', 'role': User.REPRESENTATIVE},
    )
    if created:
        north.password = rep.password
        north.save(update_fields=['password'])
    stages = ['Prospecting', 'Proposal', 'Negotiation', 'Won', 'Lost']
    statuses = ['Qualified', 'New', 'Contacted', 'Converted', 'Lost']
    sources = ['Website - support enquiry', 'Telephone - equipment enquiry', 'Referral - service enquiry']
    now = timezone.now()
    with transaction.atomic():
        for index, (name, area, industry, first, last) in enumerate(COMPANIES):
            owner = rep if index % 2 == 0 else north
            company, _ = Company.objects.get_or_create(
                name=name, defaults={'industry': industry + ' - ' + area,
                                     'email': f'office{index + 1:02}@example.test',
                                     'account_manager': owner},
            )
            contact, _ = Contact.objects.get_or_create(
                company=company, email=f'contact{index + 1:02}@example.test',
                defaults={'first_name': first, 'last_name': last, 'assigned_to': owner},
            )
            accounts, _ = Contact.objects.get_or_create(
                company=company, email=f'accounts{index + 1:02}@example.test',
                defaults={'first_name': 'Accounts', 'last_name': area, 'assigned_to': owner},
            )
            leads = []
            for enquiry in range(3):
                # Asha has one identifiable enquiry. The other two belong to Accounts.
                linked_contact = contact if enquiry == 0 else accounts
                status = statuses[(index + enquiry) % 5]
                if status == 'Converted' and (enquiry == 2 or (enquiry == 1 and index >= 40)):
                    status = 'Contacted'
                lead, _ = Lead.objects.get_or_create(
                    contact=linked_contact, source=sources[enquiry],
                    defaults={'status': status, 'assigned_to': owner,
                              'notes': f'Fictional {area} enquiry about IT services.'},
                )
                leads.append(lead)
            deal, _ = Deal.objects.get_or_create(
                contact=contact, title=f'{area} service renewal {index + 1:02}',
                defaults={'owner': owner, 'stage': stages[index % 5],
                          'value': Decimal(2500 + index * 250),
                          'expected_close_date': now.date() + timedelta(days=14 + index),
                          'source_lead': leads[0] if leads[0].status == 'Converted' else None},
            )
            if index < 40:
                second = leads[1]
                Deal.objects.get_or_create(
                    contact=accounts, title=f'{area} equipment proposal {index + 1:02}',
                    defaults={'owner': owner, 'stage': stages[(index + 2) % 5],
                              'value': Decimal(1500 + index * 100),
                              'expected_close_date': now.date() + timedelta(days=7 + index),
                              'source_lead': second if second.status == 'Converted' else None},
                )
            entries = [
                (contact, None, 'Call', f'Fictional discovery call for {name}.', index % 6),
                (None, deal, 'Email', f'Fictional renewal email recorded for {name}.', 10 + index % 5),
                (accounts, None, 'Note', f'Fictional account follow-up for {name}.', 1 + index % 6),
            ]
            for linked_contact, linked_deal, activity_type, detail, days in entries:
                activity, was_created = Activity.objects.get_or_create(
                    contact=linked_contact, deal=linked_deal, detail=detail,
                    defaults={'owner': owner, 'activity_type': activity_type},
                )
                if was_created:
                    Activity.objects.filter(pk=activity.pk).update(created_at=now - timedelta(days=days))


def summary():
    from django.db.models import Sum
    from crm.models import Activity, Company, Contact, Deal, Lead, User
    users = {}
    for name in ['rep', 'rep_north', 'manager', 'admin']:
        user = User.objects.get(username=name)
        deals = Deal.objects.all() if user.can_manage_all else Deal.objects.filter(owner=user)
        companies = Company.objects.all() if user.can_manage_all else Company.objects.filter(account_manager=user)
        leads = Lead.objects.all() if user.can_manage_all else Lead.objects.filter(assigned_to=user)
        users[name] = {'companies': companies.count(), 'leads': leads.count(), 'deals': deals.count(),
                       'pipeline': str(deals.exclude(stage__in=['Won', 'Lost']).aggregate(total=Sum('value'))['total'] or 0)}
    return {'counts': {'companies': Company.objects.count(), 'contacts': Contact.objects.count(),
                       'leads': Lead.objects.count(), 'deals': Deal.objects.count(),
                       'activities': Activity.objects.count()}, 'roles': users,
            'story': {'company': COMPANIES[0][0], 'contact': 'Asha Naidoo',
                      'source': 'Website - support enquiry', 'owner': 'rep',
                      'live_deal_title': 'Coral support proposal', 'live_value': '1500.00'}}
