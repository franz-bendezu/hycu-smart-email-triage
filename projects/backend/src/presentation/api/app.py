"""FastAPI entry point for triage, review, and digest generation."""
import os
from threading import Lock

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..composition import create_digest_repository, create_services
from .routes.digest import create_digest_router
from .routes.inbox import create_inbox_router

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

    app.include_router(create_inbox_router(inbox, triage, review, workflow_lock))
    app.include_router(create_digest_router(digest, triage, create_digest_repository, workflow_lock))
    return app
