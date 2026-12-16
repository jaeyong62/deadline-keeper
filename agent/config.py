"""경로·프로필·날짜 같은 공통 설정."""
from __future__ import annotations

import datetime as _dt
import json
import os
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent

# 기본 모델. 2026-12-16 확인: gemini-2.5-flash는 신규 키에 404, 3.5-flash-lite/3.5-flash가 동작.
DEFAULT_MODEL = "google_genai:gemini-3.5-flash-lite"
PROFILE_PATH = ROOT / "profile.yaml"
INBOX_DIR = ROOT / "inbox"
DATA_DIR = ROOT / "data"
DRAFTS_DIR = ROOT / "drafts"
OUTBOX_DIR = ROOT / "outbox"
RUNS_DIR = ROOT / "runs"


def db_path() -> pathlib.Path:
    """상태 DB 경로. 테스트는 DK_DB로 임시 경로를 준다."""
    override = os.getenv("DK_DB", "").strip()
    return pathlib.Path(override) if override else ROOT / "state.sqlite3"


def load_profile() -> dict:
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def today() -> _dt.date:
    """데모 재현을 위해 DEMO_TODAY(YYYY-MM-DD)로 날짜를 고정할 수 있다."""
    demo = os.getenv("DEMO_TODAY", "").strip()
    return _dt.date.fromisoformat(demo) if demo else _dt.date.today()


def age_on(birth: _dt.date, on: _dt.date) -> int:
    """만 나이."""
    return on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))


def ensure_dirs() -> None:
    for d in (INBOX_DIR, DATA_DIR, DRAFTS_DIR, OUTBOX_DIR, RUNS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def j(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)
