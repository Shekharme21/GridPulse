
from uuid import uuid4

from repositories.incident_repository import (
    IncidentRepository,
    utc_now
)

from services.policy_service import (

    IncidentStatus,

    can_transition,

    validate_report,

    get_review_steps,

    validate_step_acknowledgment
)


class IncidentService:

    def __init__(self, repository=None):

        self.repository = (
            repository
            if repository is not None
            else IncidentRepository()
        )


    def create_confirmed_incident(
        self,
        report,
        classification,
        request_id
    ):

        # Internal trusted application method.
        # Never expose directly as a Gemini tool.
        # Future UI confirmation handler calls this.

        if not validate_report(report):

            return {

                "success": False,

                "error": "INVALID_REPORT"
            }

        report = report.strip()

        if (
            not isinstance(request_id, str)

            or not request_id.strip()

            or len(request_id) > 128
        ):

            return {

                "success": False,

                "error": "INVALID_REQUEST_ID"
            }

        if (
            not isinstance(classification, dict)

            or classification.get("success") is not True
        ):

            return {

                "success": False,

                "error": "CLASSIFICATION_REQUIRED"
            }

        for field in (
            "section",
            "confidence",
            "source"
        ):

            value = classification.get(field)

            if (
                not isinstance(value, str)

                or not value.strip()

                or len(value) > 500
            ):

                return {

                    "success": False,

                    "error": "INVALID_CLASSIFICATION",

                    "field": field
                }


        with self.repository.connection() as conn:

            conn.execute("BEGIN IMMEDIATE")

            existing = (
                self.repository.get_by_request_id(
                    request_id,
                    conn
                )
            )

            if existing:

                if (
                    existing["report"] != report

                    or any(

                        existing[field]
                        != classification[field].strip()

                        for field in (
                            "section",
                            "confidence",
                            "source"
                        )
                    )
                ):

                    return {

                        "success": False,

                        "error": "REQUEST_ID_CONFLICT"
                    }

                return {

                    "success": True,

                    "duplicate": True,

                    "incident": existing
                }


            now = utc_now()

            incident = {

                "id": (
                    "INC-" + uuid4().hex.upper()
                ),

                "request_id": request_id,

                "report": report,

                "section": classification[
                    "section"
                ].strip(),

                "confidence": classification[
                    "confidence"
                ].strip(),

                "source": classification[
                    "source"
                ].strip(),

                "status": (
                    IncidentStatus.UNDER_REVIEW.value
                ),

                "steps": get_review_steps(),

                "current_step": 0,

                "created_at": now,

                "updated_at": now
            }


            self.repository.insert(
                incident,
                conn
            )


            self.repository.add_event(

                incident["id"],

                "INCIDENT_CREATED",

                "operator",

                {

                    "section": incident["section"],

                    "request_id": request_id,

                    "environment": "simulation"
                },

                conn
            )


            return {

                "success": True,

                "duplicate": False,

                "incident": incident
            }


    def get_incident(self, incident_id):

        incident = self.repository.get(
            incident_id
        )

        if incident is None:

            return {

                "success": False,

                "error": "INCIDENT_NOT_FOUND"
            }

        return {

            "success": True,

            "incident": incident
        }


    def get_review_step(self, incident_id):

        result = self.get_incident(
            incident_id
        )

        if not result["success"]:

            return result

        incident = result["incident"]

        index = incident["current_step"]

        steps = incident["steps"]

        active = (

            incident["status"]

            == IncidentStatus.UNDER_REVIEW.value

            and index < len(steps)
        )

        return {

            "success": True,

            "incident_id": incident_id,

            "status": incident["status"],

            "step_index": index,

            "step_number": index + 1 if active else None,

            "total_steps": len(steps),

            "step": steps[index] if active else None,

            "review_acknowledged": (
                index >= len(steps)
            ),

            "engineer_review_required": True
        }


    def acknowledge_step(
        self,
        incident_id,
        expected_step
    ):

        with self.repository.connection() as conn:

            conn.execute("BEGIN IMMEDIATE")

            incident = self.repository.get(
                incident_id,
                conn
            )

            if incident is None:

                return {

                    "success": False,

                    "error": "INCIDENT_NOT_FOUND"
                }

            validation = (
                validate_step_acknowledgment(

                    incident,

                    expected_step
                )
            )

            if not validation["success"]:

                return validation


            next_step = (
                incident["current_step"] + 1
            )

            status = incident["status"]

            completed = (

                next_step == len(
                    incident["steps"]
                )
            )


            if completed:

                target = (
                    IncidentStatus
                    .REVIEW_ACKNOWLEDGED.value
                )

                if not can_transition(
                    status,
                    target
                ):

                    return {

                        "success": False,

                        "error": "INVALID_TRANSITION"
                    }

                status = target


            self.repository.update_state(

                incident_id,

                status,

                next_step,

                conn
            )


            self.repository.add_event(

                incident_id,

                "STEP_ACKNOWLEDGED",

                "operator",

                {

                    "step_index": expected_step,

                    "step_number": expected_step + 1,

                    "step": incident["steps"][
                        expected_step
                    ]
                },

                conn
            )


            if completed:

                self.repository.add_event(

                    incident_id,

                    "REVIEW_ACKNOWLEDGED",

                    "system",

                    {

                        "engineer_review_required": True,

                        "equipment_safety_verified": False
                    },

                    conn
                )


            updated = self.repository.get(
                incident_id,
                conn
            )


            return {

                "success": True,

                "incident": updated,

                "review_acknowledged": completed,

                "engineer_review_required": True
            }


    def request_engineer_review(
        self,
        incident_id,
        reason
    ):

        if (
            not isinstance(reason, str)

            or not reason.strip()

            or len(reason.strip()) > 1000
        ):

            return {

                "success": False,

                "error": "INVALID_ESCALATION_REASON"
            }


        with self.repository.connection() as conn:

            conn.execute("BEGIN IMMEDIATE")

            incident = self.repository.get(
                incident_id,
                conn
            )

            if incident is None:

                return {

                    "success": False,

                    "error": "INCIDENT_NOT_FOUND"
                }

            target = (
                IncidentStatus
                .ENGINEER_REVIEW_REQUIRED.value
            )


            if incident["status"] == target:

                return {

                    "success": True,

                    "duplicate": True,

                    "incident": incident,

                    "notification_sent": False
                }


            if not can_transition(
                incident["status"],
                target
            ):

                return {

                    "success": False,

                    "error": "INVALID_TRANSITION"
                }


            self.repository.update_state(

                incident_id,

                target,

                incident["current_step"],

                conn
            )


            self.repository.add_event(

                incident_id,

                "ENGINEER_REVIEW_REQUESTED",

                "operator",

                {

                    "reason": reason.strip(),

                    "notification_sent": False,

                    "environment": "simulation"
                },

                conn
            )


            updated = self.repository.get(

                incident_id,

                conn
            )


            return {

                "success": True,

                "duplicate": False,

                "incident": updated,

                "notification_sent": False,

                "message": (

                    "Engineer review request recorded. "

                    "No external notification has been sent."
                )
            }


    def list_incidents(self, limit=50):

        incidents = (
            self.repository.list_incidents(
                limit
            )
        )

        return {

            "success": True,

            "count": len(incidents),

            "incidents": incidents
        }


    def get_incident_history(
        self,
        incident_id
    ):

        result = self.get_incident(
            incident_id
        )

        if not result["success"]:

            return result

        events = self.repository.get_events(
            incident_id
        )

        return {

            "success": True,

            "incident_id": incident_id,

            "event_count": len(events),

            "events": events
        }
