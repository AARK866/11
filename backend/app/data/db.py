from __future__ import annotations
import json, sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable
from app.core.config import settings


@contextmanager
def connection():
    conn = sqlite3.connect(settings.sqlite_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def execute(sql: str, params: Iterable[Any] = ()) -> None:
    with connection() as conn:
        conn.execute(sql, tuple(params))


def fetch_all(sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
    with connection() as conn:
        rows = conn.execute(sql, tuple(params)).fetchall()
        return [dict(r) for r in rows]


def fetch_one(sql: str, params: Iterable[Any] = ()) -> dict[str, Any] | None:
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def insert_event(task_id: str, event_type: str, payload: dict[str, Any]) -> int:
    now = datetime.utcnow().isoformat()
    with connection() as conn:
        cur = conn.execute(
            "INSERT INTO task_events(task_id,event_type,payload,created_at) VALUES(?,?,?,?)",
            (task_id, event_type, json.dumps(payload, ensure_ascii=False), now),
        )
        return int(cur.lastrowid)
