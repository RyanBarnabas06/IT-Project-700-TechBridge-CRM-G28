import csv
from io import StringIO

from django.test import TestCase
from django.urls import reverse

from .models import Activity, Company, Contact, Deal, Lead, User


class PaginationChecks(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.rep = User.objects.create_user(username="page_rep", role=User.REPRESENTATIVE)
        cls.other = User.objects.create_user(username="other_rep", role=User.REPRESENTATIVE)
        for user, prefix in [(cls.rep, "Owned"), (cls.other, "Foreign")]:
            for number in range(30):
                company = Company.objects.create(
                    name=f"{prefix} Needle Company {number:02d}", account_manager=user,
                )
                contact = Contact.objects.create(
                    company=company, first_name=f"{prefix} Needle", last_name=f"Contact {number:02d}",
                    email=f"person{number}@example.test", assigned_to=user,
                )
                Lead.objects.create(contact=contact, source=f"{prefix} Needle enquiry {number:02d}", assigned_to=user)
                Deal.objects.create(contact=contact, title=f"{prefix} Needle proposal {number:02d}", owner=user)
                Activity.objects.create(contact=contact, activity_type="Call", detail=f"{prefix} call {number:02d}", owner=user)

    def setUp(self):
        self.client.force_login(self.rep)

    def test_all_lists_paginate_owned_rows_without_leaking_the_other_rep(self):
        for key, route, owner_field in [
            ("companies", "company_list", "account_manager_id"),
            ("contacts", "contact_list", "assigned_to_id"),
            ("leads", "lead_list", "assigned_to_id"),
            ("deals", "deal_list", "owner_id"),
            ("activities", "activity_list", "owner_id"),
        ]:
            with self.subTest(route=route):
                first = self.client.get(reverse(route))
                second = self.client.get(reverse(route), {"page": "2"})
                first_page = first.context["page_obj"]
                second_page = second.context["page_obj"]
                self.assertIs(first.context[key], first_page)
                self.assertEqual(len(first_page), 25)
                self.assertEqual(len(second_page), 5)
                self.assertEqual(second_page.paginator.count, 30)
                self.assertEqual(second_page.number, 2)
                self.assertTrue(all(getattr(item, owner_field) == self.rep.pk for item in second_page))
                self.assertFalse({item.pk for item in first_page} & {item.pk for item in second_page})

    def test_search_filters_before_pagination_and_keeps_the_term(self):
        for key, route in [
            ("companies", "company_list"), ("contacts", "contact_list"),
            ("leads", "lead_list"), ("deals", "deal_list"),
        ]:
            with self.subTest(route=route):
                response = self.client.get(reverse(route), {"q": "  Owned Needle  ", "page": "2"})
                self.assertEqual(response.context["term"], "Owned Needle")
                self.assertEqual(response.context["page_obj"].paginator.count, 30)
                self.assertEqual(len(response.context[key]), 5)
                self.assertContains(response, 'href="?q=Owned%20Needle&amp;page=1"')
                empty = self.client.get(reverse(route), {"q": "No matching customer", "page": "2"})
                self.assertEqual(empty.context["page_obj"].paginator.count, 0)
                self.assertEqual(len(empty.context[key]), 0)

    def test_export_includes_all_matching_owned_rows_across_pages(self):
        for kind in ["companies", "leads", "deals"]:
            with self.subTest(kind=kind):
                response = self.client.get(reverse("export_csv", args=[kind]), {"q": "Needle", "page": "2"})
                self.assertEqual(response.status_code, 200)
                rows = list(csv.reader(StringIO(response.content.decode("utf-8"))))
                self.assertEqual(len(rows), 31)
                self.assertTrue(all("Owned" in " ".join(row) for row in rows[1:]))
                self.assertNotIn("Foreign", response.content.decode("utf-8"))

    def test_invalid_or_missing_page_falls_back_to_a_valid_page(self):
        for requested, expected in [("not-a-number", 1), ("9999", 2), ("0", 2)]:
            with self.subTest(page=requested):
                response = self.client.get(reverse("lead_list"), {"page": requested})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["page_obj"].number, expected)
