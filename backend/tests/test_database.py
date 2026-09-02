"""Tests for database layer — uses in-memory SQLite."""
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Override DATABASE_URL before importing database module
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from app.database import Base, RunRecord, EmailRecord, email_record_to_dict


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestRunRecord:
    def test_create_run(self, db):
        run = RunRecord(id="abc123", config={"use_fixture": True}, status="running")
        db.add(run)
        db.commit()
        fetched = db.query(RunRecord).filter(RunRecord.id == "abc123").first()
        assert fetched is not None
        assert fetched.status == "running"
        assert fetched.config["use_fixture"] is True

    def test_update_status(self, db):
        run = RunRecord(id="run2", config={}, status="running")
        db.add(run)
        db.commit()
        run.status = "complete"
        run.email_count = 5
        db.commit()
        fetched = db.query(RunRecord).filter(RunRecord.id == "run2").first()
        assert fetched.status == "complete"
        assert fetched.email_count == 5


class TestEmailRecord:
    def test_create_email(self, db):
        record = EmailRecord(
            id="contact1",
            run_id="run1",
            full_name="Jane Doe",
            first_name="Jane",
            email="jane@example.com",
            title="CEO",
            company_name="Acme Inc",
            role_type="CEO",
            research_hook="Impressive work",
            subject="Hello",
            body="Body text",
            status="pending",
        )
        db.add(record)
        db.commit()
        fetched = db.query(EmailRecord).filter(EmailRecord.id == "contact1").first()
        assert fetched.full_name == "Jane Doe"
        assert fetched.status == "pending"

    def test_email_record_to_dict(self, db):
        record = EmailRecord(
            id="contact2",
            run_id="run1",
            full_name="John Smith",
            first_name="John",
            email="john@example.com",
            title="CTO",
            company_name="Tech Co",
            role_type="CTO",
            research_hook="",
            subject="Subject",
            body="Body",
            status="approved",
        )
        db.add(record)
        db.commit()
        d = email_record_to_dict(record)
        assert d["id"] == "contact2"
        assert d["status"] == "approved"
        assert d["full_name"] == "John Smith"
        assert "created_at" in d
