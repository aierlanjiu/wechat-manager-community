from __future__ import annotations

import os
import sqlite3
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS local_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class Store:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(self.data_dir, 0o700)
        self.db_path = self.data_dir / "community.db"
        with self.connect() as connection:
            connection.executescript(SCHEMA)
        os.chmod(self.db_path, 0o600)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def seed_synthetic(self) -> None:
        with self.connect() as connection:
            count = connection.execute("SELECT COUNT(*) FROM drafts").fetchone()[0]
            if count == 0:
                connection.execute(
                    "INSERT INTO drafts(title, content) VALUES (?, ?)",
                    ("示例：一篇内容如何从问题走向结论", "这是合成演示数据，不对应任何真实账号或经营记录。"),
                )

    def list_drafts(self) -> list[dict]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id, title, content, status, created_at FROM drafts ORDER BY id DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def create_draft(self, title: str, content: str) -> dict:
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO drafts(title, content) VALUES (?, ?)", (title, content)
            )
            row = connection.execute(
                "SELECT id, title, content, status, created_at FROM drafts WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
        return dict(row)

    def mark_dry_run(self, draft_id: int) -> bool:
        with self.connect() as connection:
            cursor = connection.execute(
                "UPDATE drafts SET status = 'dry_run_checked' WHERE id = ?", (draft_id,)
            )
        return cursor.rowcount == 1

    def clear_local_state(self) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM local_state")
