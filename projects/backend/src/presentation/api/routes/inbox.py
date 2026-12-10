"""HTTP adapters for inbox triage and review."""
from typing import ContextManager
from uuid import UUID

from fastapi import APIRouter, HTTPException

from ....application.review_service import ReviewService
from ....application.triage_service import TriageService
from ....domain.exceptions.email_not_found_error import EmailNotFoundError
from ....domain.exceptions.inbox_provider_error import InboxProviderError
from ....domain.exceptions.invalid_classification_error import InvalidClassificationError
from ....domain.exceptions.invalid_review_error import InvalidReviewError
from ....domain.exceptions.llm_gateway_error import LLMGatewayError
from ....domain.ports.inbox_repository import InboxRepository
from ..dtos.review_request import ReviewRequest
from ..dtos.triage_response import TriageResponse


def create_inbox_router(
    inbox: InboxRepository, triage: TriageService, review: ReviewService,
    workflow_lock: ContextManager[object],
) -> APIRouter:
    """Expose inbox use cases for one API session."""
    router = APIRouter()

    @router.post("/triage")
    def run_triage() -> list[TriageResponse]:
        try:
            with workflow_lock:
                results = triage.triage_unread(inbox)
        except (LLMGatewayError, InvalidClassificationError, InboxProviderError) as error:
            raise HTTPException(status_code=502, detail=str(error)) from error
        return [
            TriageResponse(
                email_id=result.email.id, sender=result.email.sender, subject=result.email.subject,
                status=result.email.status, priority=result.classification.priority,
                sentiment=result.classification.sentiment, drafting_status=result.drafting.status,
                draft=result.drafting.draft,
            )
            for result in results
        ]

    @router.post("/emails/{email_id}/review")
    def review_email(email_id: UUID, payload: ReviewRequest) -> dict[str, str | None]:
        try:
            with workflow_lock:
                email = review.review(email_id, payload.status, payload.edited_reply)
        except EmailNotFoundError as error:
            raise HTTPException(status_code=404, detail="Email not found") from error
        except InvalidReviewError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return {"email_id": str(email.id), "status": email.status.value, "edited_reply": email.edited_reply}

    return router
