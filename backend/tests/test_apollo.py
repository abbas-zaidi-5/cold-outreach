"""Tests for Apollo client — fixture loading and contact extraction."""
import pytest
from app.services.apollo import fetch_fixture, _extract


class TestFetchFixture:
    def test_loads_contacts(self):
        contacts, companies = fetch_fixture()
        assert len(contacts) == 10
        assert len(companies) == 4

    def test_contact_fields(self):
        contacts, _ = fetch_fixture()
        for c in contacts:
            assert c.apollo_id
            assert c.first_name
            assert c.company_id

    def test_companies_have_names(self):
        _, companies = fetch_fixture()
        for co in companies.values():
            assert co.name
            assert co.id

    def test_contacts_with_email(self):
        contacts, _ = fetch_fixture()
        with_email = [c for c in contacts if c.email]
        assert len(with_email) == 10  # all fixture contacts have emails

    def test_extract_deduplicates_companies(self):
        people = [
            {"id": "p1", "first_name": "A", "last_name": "B",
             "organization": {"id": "org1", "name": "Acme"}, "email": "a@b.com"},
            {"id": "p2", "first_name": "C", "last_name": "D",
             "organization": {"id": "org1", "name": "Acme"}, "email": "c@d.com"},
        ]
        contacts, companies = _extract(people)
        assert len(contacts) == 2
        assert len(companies) == 1
