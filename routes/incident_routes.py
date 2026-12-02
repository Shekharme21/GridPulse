
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from pydantic import (
    BaseModel,
    Field,
    StrictBool,
    ConfigDict
)

from services.incident_service import IncidentService

from services.confirmation_service import (
    ConfirmationService
)


class ProposalRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    report: str = Field(
        min_length=1,
        max_length=2000
    )


class ConfirmationRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    confirmation_token: str = Field(
        min_length=1,
        max_length=256
    )

    approved: StrictBool


class AcknowledgeRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    expected_step: int = Field(
        ge=0,
        strict=True
    )


class EscalationRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(
        min_length=1,
        max_length=1000
    )


ERROR_STATUS_CODES = {

    "INVALID_REPORT": 400,

    "INVALID_CONFIRMATION_TOKEN": 400,

    "CONFIRMATION_EXPIRED": 410,

    "OPERATOR_CONFIRMATION_REQUIRED": 403,

    "CLASSIFICATION_FAILED": 502,

    "INVALID_CLASSIFICATION": 502,

    "CLASSIFICATION_REQUIRED": 400,

    "INVALID_REQUEST_ID": 400,

    "REQUEST_ID_CONFLICT": 409,

    "PROPOSAL_LIMIT_REACHED": 429,

    "INCIDENT_NOT_FOUND": 404,

    "INCIDENT_NOT_UNDER_REVIEW": 409,

    "INVALID_STEP": 400,

    "STEP_MISMATCH": 409,

    "REVIEW_ALREADY_ACKNOWLEDGED": 409,

    "INVALID_TRANSITION": 409,

    "INVALID_ESCALATION_REASON": 400
}


def api_response(result, success_status=200):

    if result.get("success") is True:

        return JSONResponse(

            status_code=success_status,

            content=result,

            headers={"Cache-Control": "no-store"}
        )

    error = result.get(
        "error",
        "UNKNOWN_ERROR"
    )

    return JSONResponse(

        status_code=ERROR_STATUS_CODES.get(
            error,
            400
        ),

        content=result,

        headers={"Cache-Control": "no-store"}
    )


def create_incident_router(

    incident_service=None,

    confirmation_service=None

):

    service = (

        incident_service

        if incident_service is not None

        else IncidentService()
    )

    confirmation = (

        confirmation_service

        if confirmation_service is not None

        else ConfirmationService(service)
    )


    router = APIRouter(

        prefix="/api/incidents",

        tags=["Incident Management"]
    )


    @router.post("/propose")
    def propose_incident(request: ProposalRequest):

        result = confirmation.propose(
            request.report
        )

        return api_response(result)


    @router.post("/confirm")
    def confirm_incident(request: ConfirmationRequest):

        result = confirmation.confirm(

            request.confirmation_token,

            request.approved
        )

        status = (

            200

            if result.get("duplicate")

            else 201
        )

        return api_response(
            result,
            status
        )


    @router.get("")
    def list_incidents(

        limit: int = Query(
            default=50,
            ge=1,
            le=100
        )

    ):

        result = service.list_incidents(
            limit
        )

        return api_response(result)


    @router.get("/{incident_id}")
    def get_incident(incident_id: str):

        result = service.get_incident(
            incident_id
        )

        return api_response(result)


    @router.get("/{incident_id}/review")
    def get_review_step(incident_id: str):

        result = service.get_review_step(
            incident_id
        )

        return api_response(result)


    @router.post("/{incident_id}/acknowledge")
    def acknowledge_step(

        incident_id: str,

        request: AcknowledgeRequest

    ):

        result = service.acknowledge_step(

            incident_id,

            request.expected_step
        )

        return api_response(result)


    @router.post("/{incident_id}/escalate")
    def escalate_incident(

        incident_id: str,

        request: EscalationRequest

    ):

        result = service.request_engineer_review(

            incident_id,

            request.reason
        )

        return api_response(result)


    @router.get("/{incident_id}/history")
    def get_incident_history(incident_id: str):

        result = service.get_incident_history(
            incident_id
        )

        return api_response(result)


    return router
