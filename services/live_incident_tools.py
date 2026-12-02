
"""
Session-local incident proposals.

Only explicit browser decisions may apply mutations.
"""

import time

from uuid import uuid4

from services.incident_service import IncidentService
from services.confirmation_service import ConfirmationService


PARAMETERS = {

    "propose_incident": {"report"},

    "get_incident_status": {"incident_id"},

    "list_recent_incidents": set(),

    "get_current_review_step": {"incident_id"},

    "propose_step_acknowledgment": {"incident_id"},

    "propose_engineer_review": {
        "incident_id",
        "reason"
    },

    "get_incident_history": {"incident_id"}
}


class LiveIncidentTools:

    def __init__(
        self,
        service=None,
        confirmation=None,
        clock=time.monotonic
    ):

        self.service = (
            service
            if service is not None
            else IncidentService()
        )

        self.confirmation = (
            confirmation
            if confirmation is not None
            else ConfirmationService(self.service)
        )

        self.clock = clock

        self.pending = None


    def _expire(self):

        if (
            self.pending
            and self.pending["deadline"] <= self.clock()
        ):

            self.pending = None


    def _proposal(self, action, details, private):

        public = {

            "action_id": uuid4().hex,

            "action": action,

            "expires_in_seconds": 300,

            **details
        }

        self.pending = {

            "public": public,

            "private": private,

            "deadline": self.clock() + 300
        }

        return {

            "success": True,

            "confirmation_required": True,

            "action_applied": False,

            "proposal": public
        }


    def execute(self, name, args):

        if name not in PARAMETERS:

            return {
                "success": False,
                "error": "TOOL_NOT_ALLOWED"
            }

        if (
            not isinstance(args, dict)
            or set(args) != PARAMETERS[name]
        ):

            return {
                "success": False,
                "error": "INVALID_ARGUMENTS"
            }

        if any(
            not isinstance(value, str)
            or not value.strip()
            or len(value) > 2000
            for value in args.values()
        ):

            return {
                "success": False,
                "error": "INVALID_ARGUMENT_TYPE_OR_VALUE"
            }

        self._expire()


        if name == "list_recent_incidents":

            return self.service.list_incidents(10)


        if name == "get_incident_status":

            return self.service.get_incident(
                args["incident_id"]
            )


        if name == "get_current_review_step":

            return self.service.get_review_step(
                args["incident_id"]
            )


        if name == "get_incident_history":

            result = self.service.get_incident_history(
                args["incident_id"]
            )

            if result.get("success"):

                result = {
                    **result,
                    "events": result["events"][-20:]
                }

            return result


        if self.pending:

            return {
                "success": False,
                "error": "PENDING_OPERATOR_DECISION"
            }


        if name == "propose_incident":

            result = self.confirmation.propose(
                args["report"]
            )

            if not result.get("success"):

                return result

            return self._proposal(

                "create",

                {
                    "report": result["report"],

                    "classification":
                        result["classification"]
                },

                {
                    "token":
                        result["confirmation_token"]
                }
            )


        incident_id = args["incident_id"]

        result = self.service.get_incident(
            incident_id
        )

        if not result.get("success"):

            return result

        incident = result["incident"]


        if name == "propose_step_acknowledgment":

            step = self.service.get_review_step(
                incident_id
            )

            if not step.get("step"):

                return {
                    "success": False,
                    "error": "NO_ACTIVE_REVIEW_STEP"
                }

            return self._proposal(

                "acknowledge",

                {
                    "incident_id": incident_id,

                    "expected_step":
                        step["step_index"],

                    "step": step["step"]
                },

                {
                    "incident_id": incident_id,

                    "expected_step":
                        step["step_index"]
                }
            )


        if name == "propose_engineer_review":

            if (
                incident["status"]
                == "ENGINEER_REVIEW_REQUIRED"
            ):

                return {
                    "success": False,
                    "error": "ALREADY_ESCALATED"
                }

            reason = args["reason"].strip()

            if len(reason) > 1000:

                return {
                    "success": False,
                    "error": "INVALID_ESCALATION_REASON"
                }

            return self._proposal(

                "escalate",

                {
                    "incident_id": incident_id,
                    "reason": reason
                },

                {
                    "incident_id": incident_id,
                    "reason": reason
                }
            )


        return {

            "success": False,

            "error": "TOOL_NOT_ALLOWED"
        }


    def decide(self, action_id, approved):

        # Browser protocol only.
        # Never registered as a Gemini tool.

        self._expire()

        if (
            type(approved) is not bool
            or not isinstance(action_id, str)
        ):

            return {
                "success": False,
                "error": "INVALID_DECISION"
            }

        if (
            not self.pending

            or self.pending["public"]["action_id"]
                != action_id
        ):

            return {
                "success": False,
                "error": "ACTION_NOT_FOUND_OR_EXPIRED"
            }

        pending = self.pending

        if not approved:

            self.pending = None

            return {

                "success": True,

                "rejected": True,

                "action_applied": False
            }


        action = pending["public"]["action"]

        private = pending["private"]

        # Consume the pending decision first.
        # Duplicate decisions cannot advance steps.

        self.pending = None


        if action == "create":

            return self.confirmation.confirm(
                private["token"],
                True
            )


        if action == "acknowledge":

            return self.service.acknowledge_step(
                **private
            )


        if action == "escalate":

            return self.service.request_engineer_review(
                **private
            )


        return {

            "success": False,

            "error": "INVALID_ACTION"
        }
