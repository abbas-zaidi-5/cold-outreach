from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Contact:
    apollo_id: str
    first_name: str
    last_name: str
    email: Optional[str]
    title: Optional[str]
    linkedin_url: Optional[str]
    company_id: str
    company_name: Optional[str]
    company_domain: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


@dataclass
class Company:
    id: str
    name: str
    domain: Optional[str]
    description: Optional[str]
    industry: Optional[str]
    employee_count: Optional[int]
    technologies: list = field(default_factory=list)
    linkedin_url: Optional[str] = None


@dataclass
class CompanyResearch:
    company_id: str
    company_name: str
    summary: str
    hook: str
    tech_notes: str


@dataclass
class EmailDraft:
    contact: Contact
    company: Company
    research: CompanyResearch
    role_type: str      # CEO | CTO | HR | General
    subject: str
    body: str
    status: str = "pending"  # pending | approved | edited | skipped
