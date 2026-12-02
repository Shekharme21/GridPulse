
from unittest.mock import Mock

import pytest

from services.live_incident_tools import (
    LiveIncidentTools,
    PARAMETERS
)


INCIDENT_ID = "INC-TEST-001"

REPORT = (
    "Feeder 3 has a simulated alarm "
    "near substation B"
)


@pytest.fixture
def setup_tools():

    service = Mock()

    confirmation = Mock()

    clock = Mock(return_value=1000.0)


    incident = {

        "id": INCIDENT_ID,

        "report": REPORT,

        "section": "Substation B / Feeder 3",

        "confidence": "High match",

        "source": "Mock classification",

        "status": "UNDER_REVIEW",

        "current_step": 0,

        "steps": [

            "Confirm reported identifiers.",

            "Review synthetic alarm record.",

            "Document reported symptoms.",

            "Prepare for engineer review."
        ]
    }


    service.get_incident.return_value = {

        "success": True,

        "incident": incident
    }


    service.list_incidents.return_value = {

        "success": True,

        "count": 1,

        "incidents": [incident]
    }


    service.get_review_step.return_value = {

        "success": True,

        "incident_id": INCIDENT_ID,

        "step_index": 0,

        "step_number": 1,

        "total_steps": 4,

        "step": "Confirm reported identifiers."
    }


    service.acknowledge_step.return_value = {

        "success": True,

        "incident": {

            **incident,

            "current_step": 1
        }
    }


    service.request_engineer_review.return_value = {

        "success": True,

        "notification_sent": False,

        "incident": {

            **incident,

            "status": "ENGINEER_REVIEW_REQUIRED"
        }
    }


    confirmation.propose.return_value = {

        "success": True,

        "report": REPORT,

        "confirmation_token": "PRIVATE_TEST_TOKEN",

        "classification": {

            "section": "Substation B / Feeder 3",

            "confidence": "High match",

            "source": "Mock classification"
        }
    }


    confirmation.confirm.return_value = {

        "success": True,

        "incident": incident
    }


    tools = LiveIncidentTools(

        service=service,

        confirmation=confirmation,

        clock=clock
    )


    return tools, service, confirmation, clock


# ======================================
# TEST 1
# Proposal must not create an incident
# ======================================

def test_proposal_requires_confirmation(setup_tools):

    tools, service, confirmation, clock = setup_tools

    result = tools.execute(

        "propose_incident",

        {"report": REPORT}
    )


    assert result["success"] is True

    assert result["confirmation_required"] is True

    assert result["action_applied"] is False

    assert result["proposal"]["action"] == "create"

    assert "PRIVATE_TEST_TOKEN" not in str(result)

    confirmation.confirm.assert_not_called()

    service.create_confirmed_incident.assert_not_called()


# ======================================
# TEST 2
# Valid approval creates only once
# ======================================

def test_confirm_incident_once(setup_tools):

    tools, service, confirmation, clock = setup_tools

    proposal = tools.execute(

        "propose_incident",

        {"report": REPORT}
    )


    action_id = proposal["proposal"]["action_id"]


    result = tools.decide(action_id, True)

    assert result["success"] is True

    confirmation.confirm.assert_called_once_with(

        "PRIVATE_TEST_TOKEN",

        True
    )


    duplicate = tools.decide(action_id, True)

    assert duplicate["success"] is False

    confirmation.confirm.assert_called_once()


# ======================================
# TEST 3
# Rejection does not create an incident
# ======================================

def test_reject_incident_proposal(setup_tools):

    tools, service, confirmation, clock = setup_tools

    proposal = tools.execute(

        "propose_incident",

        {"report": REPORT}
    )


    action_id = proposal["proposal"]["action_id"]


    result = tools.decide(action_id, False)

    assert result["success"] is True

    assert result["rejected"] is True

    assert result["action_applied"] is False

    assert tools.pending is None

    confirmation.confirm.assert_not_called()


# ======================================
# TEST 4
# Model cannot directly confirm
# ======================================

def test_model_cannot_directly_confirm(setup_tools):

    tools, service, confirmation, clock = setup_tools


    for name in [

        "confirm_incident",

        "acknowledge_step",

        "request_engineer_review",

        "delete_incident",

        "operate_feeder"
    ]:

        assert name not in PARAMETERS

        result = tools.execute(name, {})

        assert result["success"] is False

        assert result["error"] == "TOOL_NOT_ALLOWED"


    confirmation.confirm.assert_not_called()

    service.acknowledge_step.assert_not_called()

    service.request_engineer_review.assert_not_called()


# ======================================
# TEST 5
# Expired proposals cannot be confirmed
# ======================================

def test_expired_proposal(setup_tools):

    tools, service, confirmation, clock = setup_tools


    proposal = tools.execute(

        "propose_incident",

        {"report": REPORT}
    )


    action_id = proposal["proposal"]["action_id"]


    clock.return_value = 1301.0


    result = tools.decide(action_id, True)

    assert result["success"] is False

    assert (
        result["error"]
        == "ACTION_NOT_FOUND_OR_EXPIRED"
    )

    confirmation.confirm.assert_not_called()


# ======================================
# TEST 6
# Review step requires confirmation
# ======================================

def test_acknowledgment_requires_approval(setup_tools):

    tools, service, confirmation, clock = setup_tools


    proposal = tools.execute(

        "propose_step_acknowledgment",

        {"incident_id": INCIDENT_ID}
    )


    assert proposal["success"] is True

    assert proposal["proposal"]["expected_step"] == 0

    service.acknowledge_step.assert_not_called()


    result = tools.decide(

        proposal["proposal"]["action_id"],

        True
    )


    assert result["success"] is True


    service.acknowledge_step.assert_called_once_with(

        incident_id=INCIDENT_ID,

        expected_step=0
    )


# ======================================
# TEST 7
# Duplicate decisions cannot advance steps
# ======================================

def test_duplicate_review_decision_blocked(setup_tools):

    tools, service, confirmation, clock = setup_tools


    proposal = tools.execute(

        "propose_step_acknowledgment",

        {"incident_id": INCIDENT_ID}
    )


    action_id = proposal["proposal"]["action_id"]


    first = tools.decide(action_id, True)

    second = tools.decide(action_id, True)


    assert first["success"] is True

    assert second["success"] is False

    service.acknowledge_step.assert_called_once()


# ======================================
# TEST 8
# Engineer review requires approval
# ======================================

def test_escalation_requires_approval(setup_tools):

    tools, service, confirmation, clock = setup_tools


    reason = "Further assessment required."


    proposal = tools.execute(

        "propose_engineer_review",

        {

            "incident_id": INCIDENT_ID,

            "reason": reason
        }
    )


    assert proposal["success"] is True

    service.request_engineer_review.assert_not_called()


    result = tools.decide(

        proposal["proposal"]["action_id"],

        True
    )


    assert result["success"] is True

    assert result["notification_sent"] is False


    service.request_engineer_review.assert_called_once_with(

        incident_id=INCIDENT_ID,

        reason=reason
    )


# ======================================
# TEST 9
# Only one pending proposal allowed
# ======================================

def test_multiple_pending_proposals_blocked(setup_tools):

    tools, service, confirmation, clock = setup_tools


    first = tools.execute(

        "propose_incident",

        {"report": REPORT}
    )


    second = tools.execute(

        "propose_incident",

        {"report": "Another simulated fault"}
    )


    assert first["success"] is True

    assert second["success"] is False

    assert second["error"] == "PENDING_OPERATOR_DECISION"

    confirmation.propose.assert_called_once()


# ======================================
# TEST 10
# Read-only access and input validation
# ======================================

def test_read_only_tools_and_validation(setup_tools):

    tools, service, confirmation, clock = setup_tools


    incidents = tools.execute(

        "list_recent_incidents",

        {}
    )


    assert incidents["success"] is True

    assert incidents["count"] == 1

    service.list_incidents.assert_called_once_with(10)


    status = tools.execute(

        "get_incident_status",

        {"incident_id": INCIDENT_ID}
    )


    assert status["success"] is True


    invalid = tools.execute(

        "get_incident_status",

        {"incident_id": 123}
    )


    assert invalid["success"] is False


    extra = tools.execute(

        "list_recent_incidents",

        {"limit": "1000"}
    )


    assert extra["success"] is False


    proposal = tools.execute(

        "propose_incident",

        {"report": REPORT}
    )


    action_id = proposal["proposal"]["action_id"]


    invalid_approval = tools.decide(

        action_id,

        "true"
    )


    assert invalid_approval["success"] is False


    wrong_id = tools.decide(

        "INVALID_ACTION_ID",

        True
    )


    assert wrong_id["success"] is False

    confirmation.confirm.assert_not_called()
