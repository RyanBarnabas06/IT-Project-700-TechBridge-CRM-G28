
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
    from crm.models import Activity, Company, Contact, Deal, FollowUp, Lead, User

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
                    Activity.objects.filter(pk=activity.pk).update(
                        created_at=now - timedelta(days=days)
                    )

        # -------------------------------------------------
        # SAMPLE FOLLOW-UPS FOR THE DASHBOARD DEMONSTRATION
        # -------------------------------------------------

        # Collect existing contacts and their open leads.
        available_contacts = []
        available_lead_pairs = []

        for company_index in range(len(COMPANIES)):
            for prefix in ['contact', 'accounts']:
                sample_contact = Contact.objects.get(
                    email=f'{prefix}{company_index + 1:02}@example.test'
                )
                available_contacts.append(sample_contact)

                open_lead = Lead.objects.filter(
                    contact=sample_contact
                ).exclude(
                    status__in=['Converted', 'Lost']
                ).order_by('pk').first()

                if open_lead:
                    available_lead_pairs.append((sample_contact, open_lead))

        # Seven due today, six overdue and seven upcoming.
        sample_followups = [
            # Due today: 7
            (0, 'Call', 'Call the customer to discuss the outstanding service enquiry.', True),
            (0, 'Email', 'Send the customer the requested service information.', True),
            (0, 'Meeting', 'Arrange a meeting to discuss the proposed solution.', True),
            (0, 'Call', 'Follow up on the customer latest enquiry.', True),
            (0, 'Email', 'Confirm that the customer received the quotation.', True),
            (0, 'Meeting', 'Discuss the next steps with the customer.', True),
            (0, 'Call', 'Check whether the customer needs any further assistance.', False),

            # Overdue: 6
            (-1, 'Email', 'Send a reminder about the outstanding proposal.', True),
            (-2, 'Call', 'Contact the customer regarding the delayed response.', True),
            (-3, 'Meeting', 'Follow up on the meeting that still needs to be arranged.', True),
            (-4, 'Email', 'Request feedback on the previously sent quotation.', True),
            (-5, 'Call', 'Check the status of the customer service requirements.', True),
            (-6, 'Email', 'Send a follow-up message regarding the open enquiry.', False),

            # Upcoming: 7
            (1, 'Call', 'Call the customer to confirm their requirements.', True),
            (2, 'Email', 'Send additional information about the proposed service.', True),
            (3, 'Meeting', 'Schedule a discussion about the renewal proposal.', True),
            (4, 'Call', 'Check whether the customer is ready to proceed.', True),
            (5, 'Email', 'Send the customer an update on the enquiry.', True),
            (6, 'Meeting', 'Arrange a follow-up discussion with the customer.', True),
            (7, 'Call', 'Contact the customer to review the next steps.', False),
        ]

        # Use 17 different contacts with open leads.
        lead_contacts_used = set()
        lead_pair_index = 0

        # Keep contact-only follow-ups on separate contacts.
        contact_only_contacts = [
            contact for contact in available_contacts
            if contact.pk not in {
                pair[0].pk for pair in available_lead_pairs[:17]
            }
        ]

        contact_only_index = 0

        for days, followup_type, notes, link_lead in sample_followups:
            if link_lead:
                # Select a different contact and its matching open lead.
                while (
                    lead_pair_index < len(available_lead_pairs)
                    and available_lead_pairs[lead_pair_index][0].pk in lead_contacts_used
                ):
                    lead_pair_index += 1

                if lead_pair_index >= len(available_lead_pairs):
                    raise ValueError('Not enough existing contacts with open leads for sample follow-ups.')

                contact, lead = available_lead_pairs[lead_pair_index]
                lead_pair_index += 1
                lead_contacts_used.add(contact.pk)

            else:
                # Contact-only follow-up: no lead is attached.
                while (
                    contact_only_index < len(contact_only_contacts)
                    and contact_only_contacts[contact_only_index].pk in lead_contacts_used
                ):
                    contact_only_index += 1

                if contact_only_index >= len(contact_only_contacts):
                    raise ValueError('Not enough unused contacts for contact-only sample follow-ups.')

                contact = contact_only_contacts[contact_only_index]
                contact_only_index += 1
                lead = None

            FollowUp.objects.get_or_create(
                contact=contact,
                status='Pending',
                defaults={
                    'lead': lead,
                    'follow_up_type': followup_type,
                    'scheduled_for': now + timedelta(days=days),
                    'notes': notes,
                    'assigned_to': contact.assigned_to,
                },
            )


def summary():
    from django.db.models import Sum
    from crm.models import Activity, Company, Contact, Deal, Lead, User

    users = {}
    for name in ['rep', 'rep_north', 'manager', 'admin']:
        user = User.objects.get(username=name)
        deals = Deal.objects.all() if user.can_manage_all else Deal.objects.filter(owner=user)
        companies = Company.objects.all() if user.can_manage_all else Company.objects.filter(account_manager=user)
        leads = Lead.objects.all() if user.can_manage_all else Lead.objects.filter(assigned_to=user)

        users[name] = {
            'companies': companies.count(),
            'leads': leads.count(),
            'deals': deals.count(),
            'pipeline': str(deals.exclude(stage__in=['Won', 'Lost']).aggregate(total=Sum('value'))['total'] or 0)
        }

    return {
        'counts': {
            'companies': Company.objects.count(),
            'contacts': Contact.objects.count(),
            'leads': Lead.objects.count(),
            'deals': Deal.objects.count(),
            'activities': Activity.objects.count()
        },
        'roles': users,
        'story': {
            'company': COMPANIES[0][0],
            'contact': 'Asha Naidoo',
            'source': 'Website - support enquiry',
            'owner': 'rep',
            'live_deal_title': 'Coral support proposal',
            'live_value': '1500.00'
        }
    }
