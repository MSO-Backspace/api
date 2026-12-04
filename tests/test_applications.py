from sqlalchemy import select

from app.db import Session, get_engine
from app.models import Application, Outbox
from tests.conftest import application_payload


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz(client):
    response = client.get("/readyz")
    assert response.status_code == 200


def test_create_application_returns_201_and_enqueues_outbox(client):
    response = client.post("/api/applications", json=application_payload())
    assert response.status_code == 201, response.text
    application_id = response.json()["id"]

    with Session(get_engine()) as session:
        application = session.get(Application, application_id)
        assert application is not None
        assert application.email_lower == "ivan@example.com"
        assert application.is_dry_run is False

        events = session.scalars(select(Outbox).where(Outbox.topic == "application_created")).all()
        assert len(events) == 1
        assert events[0].payload["email"] == "ivan@example.com"


def test_duplicate_same_day_is_conflict(client):
    assert client.post("/api/applications", json=application_payload()).status_code == 201
    second = client.post("/api/applications", json=application_payload())
    assert second.status_code == 409
    assert second.headers["content-type"].startswith("application/problem+json")


def test_without_consent_is_422_problem_json(client):
    response = client.post("/api/applications", json=application_payload(consent=False))
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["errors"][0]["field"] == "body"


def test_honeypot_rejects_bot(client):
    response = client.post("/api/applications", json=application_payload(honeypot="bot"))
    assert response.status_code == 422


def test_bad_email_is_422(client):
    response = client.post("/api/applications", json=application_payload(email="not-an-email"))
    assert response.status_code == 422
    fields = {error["field"] for error in response.json()["errors"]}
    assert "email" in fields


def test_dry_run_skips_outbox(client):
    response = client.post(
        "/api/applications",
        json=application_payload(email="dry@example.com"),
        headers={"X-Dry-Run": "1"},
    )
    assert response.status_code == 201
    application_id = response.json()["id"]
    with Session(get_engine()) as session:
        assert session.get(Application, application_id).is_dry_run is True
        assert session.scalars(select(Outbox)).all() == []


def test_rate_limit_returns_429(client):
    first = client.post("/api/applications", json=application_payload(email="a@example.com"))
    second = client.post("/api/applications", json=application_payload(email="b@example.com"))
    third = client.post("/api/applications", json=application_payload(email="c@example.com"))
    assert first.status_code == 201
    assert second.status_code == 201
    assert third.status_code == 429


def test_oversized_body_is_413(client):
    payload = application_payload(motivation="x" * 33000)
    response = client.post("/api/applications", json=payload)
    assert response.status_code == 413
