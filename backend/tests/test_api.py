"""Integration tests for FastAPI endpoints using TestClient."""
import os
import pytest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
import app.state as state
from app.main import app
from app.database import Base, get_db

# Single shared in-memory connection so all TestClient requests see the same DB
_test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
Base.metadata.create_all(_test_engine)
_TestSession = sessionmaker(bind=_test_engine)


def _override_get_db():
    db = _TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_state():
    state.emails = {}
    state.current_run_id = None
    state.run_status.clear()
    state.sse_queues.clear()
    yield
    state.emails = {}
    state.current_run_id = None


class TestStateEndpoints:
    def test_get_state_empty(self):
        resp = client.get("/api/state")
        assert resp.status_code == 200
        assert resp.json() is None

    def test_get_state_with_run(self):
        state.current_run_id = "run1"
        state.emails = {"e1": {"id": "e1", "full_name": "Alice"}}
        resp = client.get("/api/state")
        assert resp.status_code == 200
        data = resp.json()
        assert data["run_id"] == "run1"
        assert len(data["emails"]) == 1

    def test_clear_state(self):
        state.current_run_id = "run1"
        state.emails = {"e1": {}}
        resp = client.post("/api/state/clear")
        assert resp.status_code == 200
        assert state.current_run_id is None
        assert state.emails == {}


class TestEmailEndpoints:
    def setup_method(self):
        state.emails = {
            "e1": {
                "id": "e1", "full_name": "Alice", "subject": "Hello", "body": "World",
                "status": "pending", "email": "alice@example.com",
            }
        }

    def test_get_emails(self):
        resp = client.get("/api/emails")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["id"] == "e1"

    def test_update_email(self):
        resp = client.put("/api/emails/e1", json={"subject": "New Subject"})
        assert resp.status_code == 200
        assert resp.json()["subject"] == "New Subject"
        assert state.emails["e1"]["subject"] == "New Subject"

    def test_update_email_not_found(self):
        resp = client.put("/api/emails/missing", json={"subject": "X"})
        assert resp.status_code == 404

    def test_approve_email(self):
        resp = client.post("/api/emails/e1/approve")
        assert resp.status_code == 200
        assert resp.json()["status"] == "approved"
        assert state.emails["e1"]["status"] == "approved"

    def test_skip_email(self):
        resp = client.post("/api/emails/e1/skip")
        assert resp.status_code == 200
        assert resp.json()["status"] == "skipped"

    def test_unskip_email(self):
        state.emails["e1"]["status"] = "skipped"
        resp = client.post("/api/emails/e1/unskip")
        assert resp.status_code == 200
        assert resp.json()["status"] == "pending"

    def test_send_no_approved(self):
        resp = client.post("/api/send", json={})
        assert resp.status_code == 400

    def test_export_no_emails(self):
        resp = client.get("/api/export")
        assert resp.status_code == 400


class TestHistoryEndpoint:
    def test_history_returns_list(self):
        resp = client.get("/api/history")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
