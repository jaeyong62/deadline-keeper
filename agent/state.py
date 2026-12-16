"""상태 저장소(SQLite). '이미 본 공고'·'승인 대기'·'초안'을 남긴다.

이 파일이 에이전트의 기억이다. 판단 정확성(중복·해결 건 침묵)은 LLM이 아니라
이 기록과 코드 비교로 보장한다.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import sqlite3
from typing import Any

from .config import db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS seen (
    source_id   TEXT PRIMARY KEY,
    title       TEXT,
    origin      TEXT,
    first_seen  TEXT NOT NULL,
    status      TEXT NOT NULL,          -- new / recommended / silent / ineligible / duplicate / approved / rejected
    reason      TEXT
);
CREATE TABLE IF NOT EXISTS drafts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id   TEXT NOT NULL,
    kind        TEXT NOT NULL,          -- application / checklist / calendar
    path        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pending (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id   TEXT,
    action      TEXT NOT NULL,
    target      TEXT,
    payload     TEXT,
    created_at  TEXT NOT NULL,
    state       TEXT NOT NULL DEFAULT 'pending',   -- pending / approved / rejected
    resolved_at TEXT,
    reason      TEXT
);
"""


def _now() -> str:
    return _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    with connect() as con:
        con.executescript(SCHEMA)


def make_source_id(origin: str, text: str) -> str:
    """공고 하나를 가리키는 짧은 id. 같은 파일/URL이면 같은 id가 나온다."""
    norm = " ".join(text.split()) if text else ""
    digest = hashlib.sha1(f"{origin.strip()}|{norm}".encode("utf-8")).hexdigest()
    return digest[:12]


def get_seen(source_id: str) -> dict[str, Any] | None:
    with connect() as con:
        row = con.execute("SELECT * FROM seen WHERE source_id = ?", (source_id,)).fetchone()
    return dict(row) if row else None


def record_decision(source_id: str, title: str, origin: str, status: str, reason: str = "") -> None:
    existing = get_seen(source_id)
    with connect() as con:
        if existing:
            con.execute(
                "UPDATE seen SET status = ?, reason = ? WHERE source_id = ?",
                (status, reason, source_id),
            )
        else:
            con.execute(
                "INSERT INTO seen (source_id, title, origin, first_seen, status, reason) VALUES (?,?,?,?,?,?)",
                (source_id, title, origin, _now(), status, reason),
            )


def was_handled(source_id: str) -> tuple[bool, str, str]:
    """이미 처리된 공고인지. (처리됨, 상태, 사유)"""
    row = get_seen(source_id)
    if not row:
        return False, "", ""
    return True, row["status"], row["reason"] or ""


def add_draft(source_id: str, kind: str, path: str) -> int:
    with connect() as con:
        cur = con.execute(
            "INSERT INTO drafts (source_id, kind, path, created_at) VALUES (?,?,?,?)",
            (source_id, kind, path, _now()),
        )
        return int(cur.lastrowid)


def add_pending(source_id: str, action: str, target: str, payload: dict) -> int:
    with connect() as con:
        cur = con.execute(
            "INSERT INTO pending (source_id, action, target, payload, created_at, state) VALUES (?,?,?,?,?,'pending')",
            (source_id, action, target, json.dumps(payload, ensure_ascii=False), _now()),
        )
        return int(cur.lastrowid)


def list_pending(state: str = "pending") -> list[dict]:
    with connect() as con:
        rows = con.execute(
            "SELECT * FROM pending WHERE state = ? ORDER BY id", (state,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_pending(pid: int) -> dict | None:
    with connect() as con:
        row = con.execute("SELECT * FROM pending WHERE id = ?", (pid,)).fetchone()
    return dict(row) if row else None


def resolve_pending(pid: int, state: str, reason: str = "") -> None:
    with connect() as con:
        con.execute(
            "UPDATE pending SET state = ?, resolved_at = ?, reason = ? WHERE id = ?",
            (state, _now(), reason, pid),
        )
