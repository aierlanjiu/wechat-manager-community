from __future__ import annotations

import logging
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from wm_community.main import create_app
from wm_community.settings import Settings


ADMIN = "admin-test-secret-value"
CSRF = "csrf-test-secret-value"
ORIGIN = "http://127.0.0.1:8088"


def make_settings(tmp_path: Path, **overrides) -> Settings:
    values = dict(
        admin_token=ADMIN,
        csrf_token=CSRF,
        host="127.0.0.1",
        port=8088,
        allowed_origins=(ORIGIN,),
        data_dir=tmp_path / "data",
        publish_mode="dry-run",
    )
    values.update(overrides)
    return Settings(**values)


def headers(*, csrf: bool = False, origin: str = ORIGIN) -> dict[str, str]:
    result = {"X-WM-Admin-Token": ADMIN, "Origin": origin}
    if csrf:
        result["X-WM-CSRF"] = CSRF
    return result


def test_defaults_bind_locally_and_reject_wildcard_cors(tmp_path, monkeypatch):
    monkeypatch.setenv("WM_ADMIN_TOKEN", ADMIN)
    monkeypatch.setenv("WM_CSRF_TOKEN", CSRF)
    monkeypatch.setenv("WM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("WM_HOST", raising=False)
    monkeypatch.delenv("WM_ALLOWED_ORIGINS", raising=False)
    settings = Settings.from_env()
    assert settings.host == "127.0.0.1"
    assert "*" not in settings.allowed_origins
    monkeypatch.setenv("WM_ALLOWED_ORIGINS", "*")
    with pytest.raises(RuntimeError, match="Wildcard"):
        Settings.from_env()


def test_remote_bind_requires_explicit_acknowledgement(tmp_path, monkeypatch):
    monkeypatch.setenv("WM_ADMIN_TOKEN", ADMIN)
    monkeypatch.setenv("WM_CSRF_TOKEN", CSRF)
    monkeypatch.setenv("WM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("WM_HOST", "0.0.0.0")
    monkeypatch.delenv("WM_ALLOW_REMOTE", raising=False)
    with pytest.raises(RuntimeError, match="explicit"):
        Settings.from_env()


def test_auth_csrf_and_origin_guards(tmp_path):
    app = create_app(make_settings(tmp_path))
    with TestClient(app) as client:
        assert client.get("/api/drafts").status_code == 401
        assert client.get("/api/drafts", headers=headers()).status_code == 200
        payload = {"title": "合成选题", "content": "只用于本地测试"}
        assert client.post("/api/drafts", headers=headers(), json=payload).status_code == 403
        no_origin = headers(csrf=True)
        no_origin.pop("Origin")
        assert client.post("/api/drafts", headers=no_origin, json=payload).status_code == 403
        assert client.post(
            "/api/drafts", headers=headers(csrf=True, origin="https://evil.example"), json=payload
        ).status_code == 403
        assert client.post("/api/drafts", headers=headers(csrf=True), json=payload).status_code == 201


def test_secrets_never_echo_in_responses_or_logs(tmp_path, caplog):
    app = create_app(make_settings(tmp_path))
    with caplog.at_level(logging.DEBUG), TestClient(app) as client:
        response = client.get("/api/drafts", headers=headers())
        denied = client.get("/api/drafts", headers={"X-WM-Admin-Token": "wrong-secret"})
    combined = response.text + denied.text + caplog.text
    assert ADMIN not in combined
    assert CSRF not in combined
    assert "wrong-secret" not in combined


def test_publish_is_always_dry_run_and_data_permissions_are_private(tmp_path):
    settings = make_settings(tmp_path)
    app = create_app(settings)
    with TestClient(app) as client:
        draft_id = client.get("/api/drafts", headers=headers()).json()["items"][0]["id"]
        response = client.post(f"/api/drafts/{draft_id}/publish", headers=headers(csrf=True))
        assert response.json() == {"status": "dry_run_checked", "draft_id": draft_id, "sent": False}
    assert os.stat(settings.data_dir).st_mode & 0o777 == 0o700
    assert os.stat(settings.data_dir / "community.db").st_mode & 0o777 == 0o600


def test_clear_local_session_state(tmp_path):
    app = create_app(make_settings(tmp_path))
    with TestClient(app) as client:
        response = client.post("/api/session/clear", headers=headers(csrf=True))
        assert response.json() == {"status": "cleared"}
