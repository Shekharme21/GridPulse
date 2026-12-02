
import secrets
import time

from threading import RLock
from copy import deepcopy
from uuid import uuid4
from datetime import datetime, timezone, timedelta

from services.grid_service import analyze_fault_report
from services.incident_service import IncidentService
from services.policy_service import validate_report


class ConfirmationService:

    def __init__(
        self,
        incident_service=None,
        classifier=None,
        ttl_seconds=300,
        max_proposals=100
    ):

        self.incident_service = (
            incident_service
            if incident_service is not None
            else IncidentService()
        )

        self.classifier = (
            classifier
            if classifier is not None
            else analyze_fault_report
        )

        self.ttl_seconds = ttl_seconds

        self.max_proposals = max_proposals

        self.proposals = {}

        self.lock = RLock()


    def _remove_expired(self):

        now = time.monotonic()

        expired_tokens = [

            token

            for token, proposal in self.proposals.items()

            if proposal["expires_monotonic"] <= now
        ]

        for token in expired_tokens:

            del self.proposals[token]


    def propose(self, report):

        if not validate_report(report):

            return {
                "success": False,
                "error": "INVALID_REPORT"
            }

        report = report.strip()

        try:

            classification = self.classifier(report)

        except Exception:

            return {
                "success": False,
                "error": "CLASSIFICATION_FAILED"
            }

        if (
            not isinstance(classification, dict)

            or classification.get("success") is not True
        ):

            return {
                "success": False,
                "error": "CLASSIFICATION_FAILED"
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
                    "error": "INVALID_CLASSIFICATION"
                }


        token = secrets.token_urlsafe(32)

        proposal_id = "PROP-" + uuid4().hex.upper()

        expires_at = (

            datetime.now(timezone.utc)

            + timedelta(seconds=self.ttl_seconds)

        ).isoformat()


        with self.lock:

            self._remove_expired()

            if len(self.proposals) >= self.max_proposals:

                return {
                    "success": False,
                    "error": "PROPOSAL_LIMIT_REACHED"
                }

            self.proposals[token] = {

                "proposal_id": proposal_id,

                "report": report,

                "classification": deepcopy(
                    classification
                ),

                "expires_at": expires_at,

                "expires_monotonic": (
                    time.monotonic()
                    + self.ttl_seconds
                ),

                "confirmed_incident": None
            }


        return {

            "success": True,

            "environment": "simulation",

            "proposal_id": proposal_id,

            "confirmation_token": token,

            "expires_at": expires_at,

            "expires_in_seconds": self.ttl_seconds,

            "report": report,

            "classification": {

                "section": classification["section"],

                "confidence": classification["confidence"],

                "source": classification["source"]
            },

            "confirmation_required": True,

            "incident_created": False,

            "engineer_review_required": True
        }


    def confirm(self, token, approved):

        if approved is not True:

            return {

                "success": False,

                "error": "OPERATOR_CONFIRMATION_REQUIRED"
            }

        if (
            not isinstance(token, str)

            or not token.strip()

            or len(token) > 256
        ):

            return {
                "success": False,
                "error": "INVALID_CONFIRMATION_TOKEN"
            }


        with self.lock:

            proposal = self.proposals.get(token)

            if proposal is None:

                return {

                    "success": False,

                    "error": "INVALID_CONFIRMATION_TOKEN"
                }


            if (
                proposal["expires_monotonic"]
                <= time.monotonic()
            ):

                del self.proposals[token]

                return {

                    "success": False,

                    "error": "CONFIRMATION_EXPIRED"
                }


            if proposal["confirmed_incident"] is not None:

                incident_id = proposal[
                    "confirmed_incident"
                ]

                result = (
                    self.incident_service.get_incident(
                        incident_id
                    )
                )

                return {
                    **result,
                    "duplicate": True
                }


            result = (
                self.incident_service
                .create_confirmed_incident(

                    proposal["report"],

                    proposal["classification"],

                    proposal["proposal_id"]
                )
            )


            if result["success"]:

                proposal["confirmed_incident"] = (
                    result["incident"]["id"]
                )


            return result
