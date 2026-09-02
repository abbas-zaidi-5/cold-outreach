"""
Database layer. Supports PostgreSQL (Docker) and SQLite (local dev).
DATABASE_URL examples:
  postgresql://outreach:outreach@db:5432/outreach   (Docker)
  sqlite:///state/outreach.db                       (local dev)
"""
from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text, JSON, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import BACKEND_DIR, DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class RunRecord(Base):
    __tablename__ = "runs"
    id = Column(String, primary_key=True)
    config = Column(JSON)
    status = Column(String, default="running")  # running|complete|error
    email_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class EmailRecord(Base):
    __tablename__ = "emails"
    id = Column(String, primary_key=True)  # apollo_id
    run_id = Column(String, index=True)
    full_name = Column(String)
    first_name = Column(String)
    email = Column(String)
    title = Column(String)
    linkedin_url = Column(String, nullable=True)
    company_name = Column(String)
    company_domain = Column(String, nullable=True)
    company_industry = Column(String, nullable=True)
    company_employee_count = Column(Integer, nullable=True)
    city = Column(String, nullable=True)
    state_loc = Column(String, nullable=True)
    country = Column(String, nullable=True)
    role_type = Column(String)
    research_hook = Column(Text)
    subject = Column(String)
    body = Column(Text)
    status = Column(String, default="pending")  # pending|approved|skipped|sent
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    (BACKEND_DIR / "state").mkdir(exist_ok=True)
    Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def email_record_to_dict(e: EmailRecord) -> dict:
    return {
        "id": e.id,
        "run_id": e.run_id,
        "full_name": e.full_name,
        "first_name": e.first_name,
        "email": e.email,
        "title": e.title,
        "linkedin_url": e.linkedin_url,
        "company_name": e.company_name,
        "company_domain": e.company_domain,
        "company_industry": e.company_industry,
        "company_employee_count": e.company_employee_count,
        "city": e.city,
        "state_loc": e.state_loc,
        "country": e.country,
        "role_type": e.role_type,
        "research_hook": e.research_hook,
        "subject": e.subject,
        "body": e.body,
        "status": e.status,
        "sent_at": e.sent_at.isoformat() if e.sent_at else None,
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }
