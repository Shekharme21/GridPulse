
from enum import Enum


class IncidentStatus(str, Enum):

    UNDER_REVIEW = "UNDER_REVIEW"

    REVIEW_ACKNOWLEDGED = "REVIEW_ACKNOWLEDGED"

    ENGINEER_REVIEW_REQUIRED = "ENGINEER_REVIEW_REQUIRED"


ALLOWED_TRANSITIONS = {

    IncidentStatus.UNDER_REVIEW: {

        IncidentStatus.REVIEW_ACKNOWLEDGED,

        IncidentStatus.ENGINEER_REVIEW_REQUIRED
    },

    IncidentStatus.REVIEW_ACKNOWLEDGED: {

        IncidentStatus.ENGINEER_REVIEW_REQUIRED
    },

    IncidentStatus.ENGINEER_REVIEW_REQUIRED: set()
}


APPROVED_REVIEW_STEPS = [

    "Confirm the reported feeder and substation identifiers.",

    "Review the corresponding synthetic alarm record.",

    "Document the reported symptoms and any uncertainties.",

    "Prepare the incident for authorized engineer review."
]


def can_transition(current_status, next_status):

    try:

        current = IncidentStatus(current_status)

        target = IncidentStatus(next_status)

    except ValueError:

        return False

    return target in ALLOWED_TRANSITIONS[current]


def validate_report(report):

    if not isinstance(report, str):

        return False

    return 1 <= len(report.strip()) <= 2000


def get_review_steps():

    return APPROVED_REVIEW_STEPS.copy()


def validate_step_acknowledgment(
    incident,
    expected_step
):

    if incident["status"] != (
        IncidentStatus.UNDER_REVIEW.value
    ):

        return {

            "success": False,

            "error": "INCIDENT_NOT_UNDER_REVIEW"
        }

    if type(expected_step) is not int:

        return {

            "success": False,

            "error": "INVALID_STEP"
        }

    current_step = incident["current_step"]

    if expected_step != current_step:

        return {

            "success": False,

            "error": "STEP_MISMATCH",

            "current_step": current_step
        }

    if current_step >= len(incident["steps"]):

        return {

            "success": False,

            "error": "REVIEW_ALREADY_ACKNOWLEDGED"
        }

    return {"success": True}
