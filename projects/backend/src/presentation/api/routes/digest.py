"""HTTP adapters for digest previews and explicit snapshot saves."""
from collections.abc import Callable
from typing import ContextManager

from fastapi import APIRouter, HTTPException

from ....application.digest_service import DigestService
from ....application.digest_snapshot import save_digest_snapshot
from ....application.triage_service import TriageService
from ....domain.exceptions.llm_gateway_error import LLMGatewayError
from ....domain.ports.digest_repository import DigestRepository
from ..dtos.digest_response import DigestResponse
from ..dtos.digest_snapshot_response import DigestSnapshotResponse


def create_digest_router(
    digest: DigestService, triage: TriageService,
    repository_factory: Callable[[], DigestRepository], workflow_lock: ContextManager[object],
) -> APIRouter:
    """Expose digest use cases for one API session."""
    router = APIRouter()

    @router.post("/digest")
    def generate_digest() -> DigestResponse:
        try:
            with workflow_lock:
                result = digest.generate_digest(triage.results(), triage.coverage())
        except LLMGatewayError as error:
            raise HTTPException(status_code=502, detail=str(error)) from error
        return DigestResponse.from_digest(result)

    @router.post("/digest/snapshots", status_code=201)
    def save_digest() -> DigestSnapshotResponse:
        try:
            with workflow_lock:
                result = digest.generate_digest(triage.results(), triage.coverage())
                snapshot, _ = save_digest_snapshot(result, repository_factory())
        except LLMGatewayError as error:
            raise HTTPException(status_code=502, detail=str(error)) from error
        except OSError as error:
            raise HTTPException(status_code=500, detail="Could not save the digest snapshot") from error
        return DigestSnapshotResponse(
            id=snapshot.id,
            generated_at=snapshot.generated_at,
            digest=DigestResponse.from_digest(snapshot.digest),
        )

    return router
