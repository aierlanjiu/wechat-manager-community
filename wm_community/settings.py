from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


@dataclass(frozen=True)
class Settings:
    admin_token: str
    csrf_token: str
    host: str
    port: int
    allowed_origins: tuple[str, ...]
    data_dir: Path
    publish_mode: str

    @classmethod
    def from_env(cls) -> "Settings":
        host = os.getenv("WM_HOST", "127.0.0.1").strip()
        if host not in {"127.0.0.1", "localhost"} and os.getenv("WM_ALLOW_REMOTE") != "1":
            raise RuntimeError("Remote binding requires an explicit WM_ALLOW_REMOTE=1 acknowledgement")
        port = int(os.getenv("WM_PORT", "8088"))
        origins_raw = os.getenv(
            "WM_ALLOWED_ORIGINS",
            f"http://127.0.0.1:{port},http://localhost:{port}",
        )
        origins = tuple(item.strip() for item in origins_raw.split(",") if item.strip())
        if "*" in origins:
            raise RuntimeError("Wildcard CORS origins are not allowed")
        publish_mode = os.getenv("WM_PUBLISH_MODE", "dry-run").strip().lower()
        if publish_mode != "dry-run":
            raise RuntimeError("Community Edition supports dry-run publishing only")
        return cls(
            admin_token=_required("WM_ADMIN_TOKEN"),
            csrf_token=_required("WM_CSRF_TOKEN"),
            host=host,
            port=port,
            allowed_origins=origins,
            data_dir=Path(os.getenv("WM_DATA_DIR", "~/.local/share/wechat-manager-community")).expanduser(),
            publish_mode=publish_mode,
        )
