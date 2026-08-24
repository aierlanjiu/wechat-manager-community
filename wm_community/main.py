from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Optional

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .security import require_admin, require_write_guard
from .settings import Settings
from .store import Store

LOGGER = logging.getLogger("wm_community")


class DraftInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=100_000)


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    resolved = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.store = Store(resolved.data_dir)
        app.state.store.seed_synthetic()
        LOGGER.info("Community server started on local interface")
        yield

    app = FastAPI(
        title="Wechat Manager Community Edition",
        description="Local-first content workflow reference server. Not an official WeChat product.",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = resolved
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved.allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-WM-Admin-Token", "X-WM-CSRF"],
    )

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "publish_mode": "dry-run"}

    @app.get("/api/drafts", dependencies=[Depends(require_admin)])
    def list_drafts(request: Request) -> dict:
        return {"items": request.app.state.store.list_drafts()}

    @app.post("/api/drafts", dependencies=[Depends(require_write_guard)], status_code=201)
    def create_draft(payload: DraftInput, request: Request) -> dict:
        return {"item": request.app.state.store.create_draft(payload.title, payload.content)}

    @app.post("/api/drafts/{draft_id}/publish", dependencies=[Depends(require_write_guard)])
    def publish_draft(draft_id: int, request: Request) -> dict:
        if not request.app.state.store.mark_dry_run(draft_id):
            raise HTTPException(status_code=404, detail="Draft not found")
        return {"status": "dry_run_checked", "draft_id": draft_id, "sent": False}

    @app.post("/api/session/clear", dependencies=[Depends(require_write_guard)])
    def clear_session(request: Request) -> dict:
        request.app.state.store.clear_local_state()
        return {"status": "cleared"}

    return app


def run() -> None:
    settings = Settings.from_env()
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port, log_config=None)


if __name__ == "__main__":
    run()
