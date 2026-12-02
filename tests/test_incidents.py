
import pytest

from repositories.incident_repository import (
    IncidentRepository
)

from services.incident_service import (
    IncidentService
)

from services.policy_service import (
    can_transition
)


REPORT = (
    "Feeder 3 tripped, humming sound "
    "near substation B"
)


CLASSIFICATION = {

    "success": True,

    "section": "Substation B / Feeder 3",

    "confidence": "High match",

    "source": "Mock classification"
}


@pytest.fixture
def service(tmp_path):

    db_path = tmp_path / "test_gridpulse.db"

    repository = IncidentRepository(
        db_path
    )

    return IncidentService(repository)


def create_incident(service):

    result = service.create_confirmed_incident(

        REPORT,

        CLASSIFICATION,

        "test-request-001"
    )

    assert result["success"] is True

    return result["incident"]


def test_database_initialization(service):

    result = service.list_incidents()

    assert result["success"] is True

    assert result["count"] == 0


def test_create_incident(service):

    incident = create_incident(service)

    assert incident["id"].startswith(
        "INC-"
    )

    assert incident["status"] == (
        "UNDER_REVIEW"
    )

    assert incident["current_step"] == 0

    assert len(incident["steps"]) == 4


def test_duplicate_incident_prevention(service):

    first = create_incident(service)

    second = (
        service.create_confirmed_incident(

            REPORT,

            CLASSIFICATION,

            "test-request-001"
        )
    )

    assert second["success"] is True

    assert second["duplicate"] is True

    assert second["incident"]["id"] == (
        first["id"]
    )

    assert service.list_incidents()[
        "count"
    ] == 1


def test_request_id_conflict(service):

    create_incident(service)

    result = (
        service.create_confirmed_incident(

            "Different report",

            CLASSIFICATION,

            "test-request-001"
        )
    )

    assert result["success"] is False

    assert result["error"] == (
        "REQUEST_ID_CONFLICT"
    )


def test_invalid_report(service):

    result = (
        service.create_confirmed_incident(

            "",

            CLASSIFICATION,

            "test-request-002"
        )
    )

    assert result["success"] is False

    assert result["error"] == (
        "INVALID_REPORT"
    )


def test_missing_classification(service):

    result = (
        service.create_confirmed_incident(

            REPORT,

            {},

            "test-request-003"
        )
    )

    assert result["success"] is False

    assert result["error"] == (
        "CLASSIFICATION_REQUIRED"
    )


def test_get_incident(service):

    incident = create_incident(service)

    result = service.get_incident(
        incident["id"]
    )

    assert result["success"] is True

    assert result["incident"]["report"] == REPORT


def test_invalid_incident(service):

    result = service.get_incident(
        "INC-NOT-FOUND"
    )

    assert result["success"] is False

    assert result["error"] == (
        "INCIDENT_NOT_FOUND"
    )


def test_get_current_review_step(service):

    incident = create_incident(service)

    result = service.get_review_step(
        incident["id"]
    )

    assert result["success"] is True

    assert result["step_index"] == 0

    assert result["step_number"] == 1

    assert result["total_steps"] == 4


def test_acknowledge_review_step(service):

    incident = create_incident(service)

    result = service.acknowledge_step(

        incident["id"],

        0
    )

    assert result["success"] is True

    assert result["incident"][
        "current_step"
    ] == 1


def test_duplicate_step_acknowledgment(service):

    incident = create_incident(service)

    service.acknowledge_step(
        incident["id"],
        0
    )

    duplicate = service.acknowledge_step(
        incident["id"],
        0
    )

    assert duplicate["success"] is False

    assert duplicate["error"] == (
        "STEP_MISMATCH"
    )

    updated = service.get_incident(
        incident["id"]
    )

    assert updated["incident"][
        "current_step"
    ] == 1


def test_cannot_skip_review_steps(service):

    incident = create_incident(service)

    result = service.acknowledge_step(
        incident["id"],
        3
    )

    assert result["success"] is False

    assert result["error"] == (
        "STEP_MISMATCH"
    )


def test_complete_review(service):

    incident = create_incident(service)

    for index in range(4):

        result = service.acknowledge_step(

            incident["id"],

            index
        )

        assert result["success"] is True

    assert result["incident"]["status"] == (
        "REVIEW_ACKNOWLEDGED"
    )

    assert result[
        "engineer_review_required"
    ] is True


def test_request_engineer_review(service):

    incident = create_incident(service)

    result = (
        service.request_engineer_review(

            incident["id"],

            "Operator requested human review."
        )
    )

    assert result["success"] is True

    assert result["incident"]["status"] == (
        "ENGINEER_REVIEW_REQUIRED"
    )

    assert result[
        "notification_sent"
    ] is False


def test_duplicate_engineer_review(service):

    incident = create_incident(service)

    service.request_engineer_review(

        incident["id"],

        "Human review requested."
    )

    result = service.request_engineer_review(

        incident["id"],

        "Repeated request."
    )

    assert result["success"] is True

    assert result["duplicate"] is True

    history = service.get_incident_history(
        incident["id"]
    )

    escalation_events = [

        event

        for event in history["events"]

        if event["event_type"] == (
            "ENGINEER_REVIEW_REQUESTED"
        )
    ]

    assert len(escalation_events) == 1


def test_review_step_after_escalation(service):

    incident = create_incident(service)

    service.request_engineer_review(

        incident["id"],

        "Human review required."
    )

    result = service.acknowledge_step(

        incident["id"],

        0
    )

    assert result["success"] is False

    assert result["error"] == (
        "INCIDENT_NOT_UNDER_REVIEW"
    )


def test_audit_history(service):

    incident = create_incident(service)

    service.acknowledge_step(

        incident["id"],

        0
    )

    service.request_engineer_review(

        incident["id"],

        "Human review required."
    )

    result = service.get_incident_history(
        incident["id"]
    )

    types = [

        event["event_type"]

        for event in result["events"]
    ]

    assert types == [

        "INCIDENT_CREATED",

        "STEP_ACKNOWLEDGED",

        "ENGINEER_REVIEW_REQUESTED"
    ]


def test_incident_persistence(service):

    incident = create_incident(service)

    reopened_repository = IncidentRepository(

        service.repository.db_path
    )

    reopened_service = IncidentService(

        reopened_repository
    )

    result = reopened_service.get_incident(

        incident["id"]
    )

    assert result["success"] is True

    assert result["incident"]["report"] == REPORT


def test_invalid_state_transition():

    assert can_transition(

        "ENGINEER_REVIEW_REQUIRED",

        "UNDER_REVIEW"

    ) is False

    assert can_transition(

        "UNDER_REVIEW",

        "EQUIPMENT_SAFE"

    ) is False


def test_sql_input_stored_as_data(service):

    report = (

        "Test report'; DROP TABLE incidents; --"
    )

    result = (
        service.create_confirmed_incident(

            report,

            CLASSIFICATION,

            "sql-test"
        )
    )

    assert result["success"] is True

    assert result["incident"]["report"] == report

    assert service.list_incidents()[
        "count"
    ] == 1
