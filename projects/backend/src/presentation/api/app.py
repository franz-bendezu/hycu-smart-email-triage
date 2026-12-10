"""FastAPI entry point for triage, review, and digest generation."""
import os
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from ...domain.exceptions.email_not_found_error import EmailNotFoundError
from ...domain.exceptions.invalid_classification_error import InvalidClassificationError
from ...domain.exceptions.invalid_review_error import InvalidReviewError
from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ..composition import create_services
from .dtos.digest_response import DigestResponse
from .dtos.review_request import ReviewRequest
from .dtos.triage_response import TriageResponse

_LOCAL_ORIGINS = ("http://localhost:8080", "http://127.0.0.1:8080")


def create_app() -> FastAPI:
    """Create an API instance with its own inbox and triage session."""
    inbox, triage, review, digest = create_services()
    app = FastAPI(title="Smart Email Triage & Morning Digest")
    workflow_lock = Lock()
    origins = os.environ.get("CORS_ORIGINS", "").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[*_LOCAL_ORIGINS, *(origin.strip() for origin in origins if origin.strip())],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/triage")
    def run_triage() -> list[TriageResponse]:
        try:
            with workflow_lock:
                results = triage.triage_unread(inbox)
        except (LLMGatewayError, InvalidClassificationError) as error:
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

    @app.post("/emails/{email_id}/review")
    def review_email(email_id: str, payload: ReviewRequest) -> dict[str, str | None]:
        try:
            with workflow_lock:
                email = review.review(email_id, payload.status, payload.edited_reply)
        except EmailNotFoundError as error:
            raise HTTPException(status_code=404, detail="Email not found") from error
        except InvalidReviewError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return {"email_id": email.id, "status": email.status.value, "edited_reply": email.edited_reply}

    @app.post("/digest")
    def generate_digest() -> DigestResponse:
        try:
            with workflow_lock:
                result = digest.generate_digest(triage.results())
        except LLMGatewayError as error:
            raise HTTPException(status_code=502, detail=str(error)) from error
        return DigestResponse.from_digest(result)

    return app
