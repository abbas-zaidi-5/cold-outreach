"""
Fetches contacts from Apollo's /mixed_people/search endpoint.
All responses are cached to cache/apollo/ — re-runs never hit the API again
for the same search parameters.

Pass --fixture to use the bundled sample data (no API call at all).
Pass --offline to enforce cache-only mode and fail loudly on any miss.
"""
import json
import time
from pathlib import Path

import requests

import config
from cache_store import apollo_page_key, cached_call
from models import Company, Contact

BASE_URL = "https://api.apollo.io/v1"

DEFAULT_TITLES = [
    "CEO", "Chief Executive Officer", "Co-Founder", "Founder",
    "CTO", "Chief Technology Officer", "VP of Engineering", "VP Engineering",
    "Head of Engineering", "Director of Engineering",
    "HR Director", "Head of HR", "Head of Human Resources",
    "Chief People Officer", "CHRO", "Recruiter", "Technical Recruiter",
]


def _build_body(titles, locations, employee_ranges, industries, per_page):
    body = {
        "per_page": per_page,
        "person_titles": titles,
        "contact_email_status": ["verified"],
        "person_seniorities": ["owner", "founder", "c_suite", "vp", "director", "manager"],
    }
    if locations:
        body["person_locations"] = locations
    if employee_ranges:
        body["organization_num_employees_ranges"] = employee_ranges
    if industries:
        body["q_keywords"] = " OR ".join(industries)
    return body


def _extract(people: list[dict]) -> tuple[list[Contact], dict[str, Company]]:
    contacts: list[Contact] = []
    companies: dict[str, Company] = {}

    for p in people:
        org = p.get("organization") or {}
        company_id = org.get("id") or p.get("organization_id") or "unknown"

        if company_id not in companies and org.get("name"):
            techs = [
                t.get("name", "")
                for t in (org.get("technologies") or [])
                if t.get("name")
            ]
            companies[company_id] = Company(
                id=company_id,
                name=org.get("name", ""),
                domain=org.get("primary_domain"),
                description=org.get("short_description") or org.get("seo_description"),
                industry=org.get("industry"),
                employee_count=org.get("estimated_num_employees"),
                technologies=techs,
                linkedin_url=org.get("linkedin_url"),
            )

        emails = p.get("email_addresses") or []
        email = p.get("email") or (emails[0].get("email") if emails else None)

        contacts.append(Contact(
            apollo_id=p.get("id", ""),
            first_name=p.get("first_name", ""),
            last_name=p.get("last_name", ""),
            email=email,
            title=p.get("title"),
            linkedin_url=p.get("linkedin_url"),
            company_id=company_id,
            company_name=org.get("name") or p.get("organization_name"),
            company_domain=org.get("primary_domain"),
            city=p.get("city"),
            state=p.get("state"),
            country=p.get("country"),
        ))

    return contacts, companies


def fetch_fixture() -> tuple[list[Contact], dict[str, Company]]:
    fixture = config.FIXTURES_DIR / "apollo_sample.json"
    if not fixture.exists():
        raise FileNotFoundError(f"Fixture not found: {fixture}")
    data = json.loads(fixture.read_text())
    people = data.get("people", [])
    contacts, companies = _extract(people)
    print(f"  [fixture] Loaded {len(contacts)} contacts from {fixture.name}")
    return contacts, companies


def fetch_contacts(
    titles: list[str] | None = None,
    locations: list[str] | None = None,
    employee_ranges: list[str] | None = None,
    industries: list[str] | None = None,
    max_pages: int = 1,
    per_page: int = 100,
    rate_delay: float = 1.5,
    use_fixture: bool = False,
) -> tuple[list[Contact], dict[str, Company]]:

    if use_fixture:
        return fetch_fixture()

    headers = {
        "Content-Type": "application/json",
        "X-Api-Key": config.APOLLO_API_KEY,
    }
    body = _build_body(
        titles or DEFAULT_TITLES,
        locations,
        employee_ranges,
        industries,
        per_page,
    )

    all_contacts: list[Contact] = []
    all_companies: dict[str, Company] = {}
    seen_ids: set[str] = set()

    for page in range(1, max_pages + 1):
        cache_key = apollo_page_key(body, page)
        from_cache = (config.CACHE_DIR / "apollo" / f"{cache_key}.json").exists()

        def _fetch(p=page):
            body["page"] = p
            resp = requests.post(
                f"{BASE_URL}/mixed_people/search",
                json=body,
                headers=headers,
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json()

        label = "[cache]" if from_cache else "[API]  "
        print(f"  {label} page {page}...", end=" ", flush=True)

        data = cached_call("apollo", cache_key, _fetch)

        if not from_cache:
            pagination = data.get("pagination", {})
            print(f"total={pagination.get('total_entries', '?')}")
            time.sleep(rate_delay)
        else:
            print("ok")

        people = data.get("people") or data.get("contacts") or []
        if not people:
            print(f"  no results at page {page}, stopping")
            break

        fresh = [p for p in people if p.get("id") not in seen_ids]
        for p in fresh:
            seen_ids.add(p.get("id", ""))

        contacts, companies = _extract(fresh)
        all_contacts.extend(contacts)
        for cid, co in companies.items():
            all_companies.setdefault(cid, co)

        pagination = data.get("pagination", {})
        if page >= pagination.get("total_pages", 1):
            break

    return all_contacts, all_companies
