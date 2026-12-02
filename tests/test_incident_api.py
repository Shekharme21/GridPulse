
import time
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from repositories.incident_repository import IncidentRepository
from services.incident_service import IncidentService
from services.confirmation_service import ConfirmationService
from routes.incident_routes import create_incident_router


REPORT = "Feeder 3 tripped near substation B"


def mock_classifier(report):

    return {
        "success": True,
        "report": report,
        "section": "Substation B / Feeder 3",
        "confidence": "High match",
        "source": "Mock classification"
    }


@pytest.fixture
def api(tmp_path):

    repository = IncidentRepository(
        tmp_path / "test_incident_api.db"
    )

    service = IncidentService(repository)

    confirmation = ConfirmationService(
        incident_service=service,
        classifier=mock_classifier
    )

    app = FastAPI()

    app.include_router(
        create_incident_router(service, confirmation)
    )

    with TestClient(app) as client:
        yield client, confirmation


def create_proposal(client):

    response = client.post(
        "/api/incidents/propose",
        json={"report": REPORT}
    )

    assert response.status_code == 200

    return response.json()


def create_incident(client):

    proposal = create_proposal(client)

    response = client.post(
        "/api/incidents/confirm",
        json={
            "confirmation_token":
                proposal["confirmation_token"],
            "approved": True
        }
    )

    assert response.status_code == 201

    return response.json()["incident"]


def test_proposal_creation(api):

    client, _ = api
    proposal = create_proposal(client)

    assert proposal["success"] is True
    assert proposal["confirmation_required"] is True
    assert proposal["incident_created"] is False
    assert len(proposal["confirmation_token"]) > 30


def test_proposal_does_not_create_incident(api):

    client, _ = api
    create_proposal(client)

    result = client.get("/api/incidents").json()

    assert result["count"] == 0


def test_invalid_proposal_report(api):

    client, _ = api

    response = client.post(
        "/api/incidents/propose",
        json={"report": ""}
    )

    assert response.status_code == 422


def test_confirmation_required(api):

    client, _ = api
    proposal = create_proposal(client)

    response = client.post(
        "/api/incidents/confirm",
        json={
            "confirmation_token":
                proposal["confirmation_token"],
            "approved": False
        }
    )

    assert response.status_code == 403

    assert response.json()["error"] == (
        "OPERATOR_CONFIRMATION_REQUIRED"
    )


def test_confirm_incident(api):

    client, _ = api
    incident = create_incident(client)

    assert incident["id"].startswith("INC-")
    assert incident["status"] == "UNDER_REVIEW"


def test_invalid_confirmation_token(api):

    client, _ = api

    response = client.post(
        "/api/incidents/confirm",
        json={
            "confirmation_token": "invalid-token",
            "approved": True
        }
    )

    assert response.status_code == 400


def test_expired_confirmation_token(api):

    client, confirmation = api
    proposal = create_proposal(client)

    token = proposal["confirmation_token"]

    with confirmation.lock:

        confirmation.proposals[token][
            "expires_monotonic"
        ] = time.monotonic() - 1

    response = client.post(
        "/api/incidents/confirm",
        json={
            "confirmation_token": token,
            "approved": True
        }
    )

    assert response.status_code == 410

    assert response.json()["error"] == (
        "CONFIRMATION_EXPIRED"
    )


def test_duplicate_confirmation(api):

    client, _ = api
    proposal = create_proposal(client)

    payload = {
        "confirmation_token":
            proposal["confirmation_token"],
        "approved": True
    }

    first = client.post(
        "/api/incidents/confirm",
        json=payload
    )

    second = client.post(
        "/api/incidents/confirm",
        json=payload
    )

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["duplicate"] is True

    assert first.json()["incident"]["id"] == (
        second.json()["incident"]["id"]
    )

    assert client.get(
        "/api/incidents"
    ).json()["count"] == 1


def test_confirmation_payload_tampering(api):

    client, _ = api
    proposal = create_proposal(client)

    response = client.post(
        "/api/incidents/confirm",
        json={
            "confirmation_token":
                proposal["confirmation_token"],
            "approved": True,
            "section": "Unauthorized modification"
        }
    )

    assert response.status_code == 422

    assert client.get(
        "/api/incidents"
    ).json()["count"] == 0


def test_list_incidents(api):

    client, _ = api
    create_incident(client)

    response = client.get("/api/incidents")

    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_get_incident(api):

    client, _ = api
    incident = create_incident(client)

    incident_id = incident["id"]

    response = client.get(
        f"/api/incidents/{incident_id}"
    )

    assert response.status_code == 200

    assert response.json()["incident"]["id"] == (
        incident_id
    )


def test_incident_not_found(api):

    client, _ = api

    response = client.get(
        "/api/incidents/INC-NOT-FOUND"
    )

    assert response.status_code == 404


def test_current_review_step(api):

    client, _ = api
    incident = create_incident(client)

    incident_id = incident["id"]

    response = client.get(
        f"/api/incidents/{incident_id}/review"
    )

    assert response.status_code == 200
    assert response.json()["step_index"] == 0
    assert response.json()["step_number"] == 1


def test_acknowledge_review_step(api):

    client, _ = api
    incident = create_incident(client)

    incident_id = incident["id"]

    response = client.post(
        f"/api/incidents/{incident_id}/acknowledge",
        json={"expected_step": 0}
    )

    assert response.status_code == 200

    assert response.json()["incident"][
        "current_step"
    ] == 1


def test_duplicate_acknowledgment(api):

    client, _ = api
    incident = create_incident(client)

    incident_id = incident["id"]

    url = f"/api/incidents/{incident_id}/acknowledge"

    client.post(
        url,
        json={"expected_step": 0}
    )

    response = client.post(
        url,
        json={"expected_step": 0}
    )

    assert response.status_code == 409

    assert response.json()["error"] == (
        "STEP_MISMATCH"
    )


def test_escalation_and_history(api):

    client, _ = api
    incident = create_incident(client)

    incident_id = incident["id"]

    response = client.post(
        f"/api/incidents/{incident_id}/escalate",
        json={"reason": "Human review requested."}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["incident"]["status"] == (
        "ENGINEER_REVIEW_REQUIRED"
    )

    assert result["notification_sent"] is False

    history = client.get(
        f"/api/incidents/{incident_id}/history"
    ).json()

    assert history["event_count"] == 2

    assert history["events"][-1]["event_type"] == (
        "ENGINEER_REVIEW_REQUESTED"
    )
