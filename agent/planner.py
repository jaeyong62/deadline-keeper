"""결정론적 오프라인 엔진 (키 없이 파이프라인 전체를 돌리는 경로).

왜 필요한가
- 제출물의 핵심은 Deep Agents 실행이지만, 그 실행에는 모델 키가 필요하다. 키가 없는 환경(CI,
  심사위원의 로컬 재현, 키 발급 전 개발)에서도 **같은 도구·같은 상태 DB·같은 승인 게이트**를
  지나는 경로가 있어야 로직을 검증할 수 있다.
- 그래서 이 모듈은 LLM 대신 정규식으로 원문에서 조건을 뽑고, 도구 호출 순서와 판단 규칙은
  프롬프트(prompts.SYSTEM_PROMPT)와 동일하게 만든다. 도구를 하나도 건너뛰지 않는다.
- 실행 기록에는 engine="offline"으로 남는다. Deep Agents 실행(engine="deepagents")과 섞이지 않는다.

한계
- 초안 문구는 '채워 넣은 골격'이다. 창의적 문장(슬로건 후보 등)은 모델 실행에서 나온다.
- 원문이 표 형식이거나 자유 서술이면 필드 추출이 실패할 수 있다. 그때는 '확인 필요'로 남긴다.
"""
from __future__ import annotations

import datetime as _dt
import pathlib
import re
from typing import Any

from . import rules, state, tools
from .config import ROOT, age_on, load_profile, today

FIELD_KEYS = ("주최", "주최/플랫폼", "마감", "자격", "시상", "상금", "혜택", "지원", "제출물", "제출 방법", "참가비", "참여 방법")
CALLS: list[str] = []


def _call(tool, **kwargs) -> str:
    """도구를 실제로 호출하고 이름을 기록한다(실행 기록의 tool_calls)."""
    CALLS.append(tool.name)
    return tool.invoke(kwargs)


def _reset_calls() -> None:
    CALLS.clear()


# ────────────────────────── 원문 파싱 ──────────────────────────

def parse_notice(text: str) -> dict[str, Any]:
    title = ""
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break
    fields: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*[-*]\s*([^:：]{1,20})[:：]\s*(.+)$", line)
        if not m:
            continue
        key, value = m.group(1).strip().strip("*"), m.group(2).strip().replace("**", "")
        if key in FIELD_KEYS and key not in fields:
            fields[key] = value

    deadline_raw = fields.get("마감", "")
    dm = re.search(r"(\d{4})-(\d{2})-(\d{2})", deadline_raw)
    deadline = f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}" if dm else ""

    eligibility = fields.get("자격", "")
    age_min = 0
    age_max = 0
    m = re.search(r"만\s*(\d{1,2})\s*세\s*이상", eligibility)
    if m:
        age_min = int(m.group(1))
    m = re.search(r"만\s*(\d{1,2})\s*세\s*이하", eligibility)
    if m:
        age_max = int(m.group(1))
    student_only = bool(re.search(r"(학생만|학생\s*대상|청소년만|청소년\s*대상|고등학생)", eligibility))
    region_limit = ""
    if re.search(r"(전국|누구나|제한\s*없|국내\s*거주|국민)", eligibility):
        region_limit = "전국 누구나"
    elif re.search(r"(거주|지역\s*제한|한정)", eligibility):
        rm = re.search(r"(서울|부산|인천|광주|대전|울산|세종|경기|강원|충북|충남|전북|전남|경북|경남|제주)", eligibility)
        region_limit = rm.group(1) if rm else ""

    deliverables = fields.get("제출물", "")
    submission = fields.get("제출 방법", "") or fields.get("참여 방법", "")
    prize_text = fields.get("시상", "") or fields.get("상금", "") or fields.get("혜택", "") or fields.get("지원", "")
    prize_krw = 0
    for amount in re.findall(r"([\d,]{3,})\s*만원", prize_text):
        prize_krw = max(prize_krw, int(amount.replace(",", "")) * 10_000)
    for amount in re.findall(r"([\d,]{4,})\s*원", prize_text):
        prize_krw = max(prize_krw, int(amount.replace(",", "")))

    limits = list(dict.fromkeys(re.findall(r"(\d{1,4})\s*자\s*이내", text)))
    category = "설문·앱테크" if re.search(r"(설문|앱테크|패널|리서치)", title + eligibility) else "공모전"

    return {
        "title": title or "(제목 없음)",
        "fields": fields,
        "deadline": deadline,
        "age_min": age_min,
        "age_max": age_max,
        "student_only": student_only,
        "region_limit": region_limit,
        "video_required": "영상" in deliverables,
        "prize_krw": prize_krw,
        "prize_text": prize_text,
        "deliverables": deliverables,
        "submission": submission,
        "limits": limits,
        "category": category,
    }


# ────────────────────────── 결과물 작성 ──────────────────────────

def _person_lines() -> str:
    profile = load_profile()
    return "\n".join(
        [
            f"- 이름: {profile.get('name', '')}",
            "- 연락처: (전화번호 기입)",
            "- 이메일: (메일 주소 기입)",
            f"- 거주지: {profile.get('region', '')}",
        ]
    )


PERSONAL_FIELDS = ("이름", "성명", "연락처", "휴대폰", "전화", "주소", "이메일", "메일")


def _content_items(notice: dict) -> list[str]:
    """제출물에서 '작성할 내용'만 남긴다(이름·연락처 같은 개인정보 항목은 위에서 이미 채운다)."""
    items = [i.strip() for i in re.split(r"[,+·]", notice["deliverables"]) if i.strip()]
    return [i for i in items if not any(p in i.split("(")[0] for p in PERSONAL_FIELDS)]


def build_application(notice: dict, days: int) -> str:
    limits = notice["limits"]
    limit_line = f"- 글자 수 제한: {', '.join(l + '자 이내' for l in limits)}\n" if limits else ""
    return "\n".join(
        [
            "## 신청 문구 초안",
            "",
            f"- 마감: {notice['deadline']} (D-{days})",
            f"- 제출 방법: {notice['submission'] or '공고 확인 필요'}",
            f"- 제출물: {notice['deliverables'] or '공고 확인 필요'}",
            limit_line.rstrip(),
            "",
            "## 폼에 넣을 내용",
            _person_lines(),
            "",
            "## 작성할 항목",
            *[f"- {item}: (내용 작성)" for item in _content_items(notice)],
            "",
            "## 제출 전 확인",
            "- [ ] 글자 수 제한 확인",
            "- [ ] 개인정보(이름·연락처·주소) 최신 여부 확인",
            "- [ ] 1인 1작품 조건 확인",
            "",
            "> 이 초안은 공고 원문에서 뽑은 항목을 채운 골격이다. 문장은 지원자가 다듬어 완성한다.",
        ]
    )


def build_checklist(notice: dict, days: int, reasons: list[str]) -> str:
    items = _content_items(notice)
    return "\n".join(
        [
            "## 준비 체크리스트",
            "",
            f"- [ ] 마감: {notice['deadline']} (D-{days})",
            f"- [ ] 자격: {notice['fields'].get('자격', '공고 확인 필요')}",
            *[f"- [ ] 준비: {i}" for i in items],
            f"- [ ] 제출 경로: {notice['submission'] or '공고 확인 필요'}",
            *[f"- [ ] 확인: {r}" for r in reasons],
            "- [ ] 제출 후 접수 확인(메일·화면 캡처)",
        ]
    )


# ────────────────────────── 판단 파이프라인 ──────────────────────────

def process(path: str, origin: str, text: str, source_id: str, profile: dict | None = None) -> dict:
    """한 공고를 처리하고 실행 기록(dict)을 돌려준다. 도구 호출 순서는 프롬프트와 같다."""
    _reset_calls()
    profile = profile or load_profile()
    prefs = profile.get("preferences", {}) or {}
    notice = parse_notice(text)
    record: dict[str, Any] = {
        "engine": "offline",
        "source_id": source_id,
        "origin": origin,
        "notice": {k: notice[k] for k in ("title", "deadline", "category", "prize_krw", "video_required")},
    }

    # 1) 이력
    history = _call(tools.check_history, source_id=source_id)
    if '"handled": true' in history:
        prev = state.get_seen(source_id) or {}
        record.update(
            decision="silent",
            reason=f"이미 처리한 공고({prev.get('status', '')}) — 다시 권하지 않음",
            answer=f"이번 주는 할 일 없음\n- 사유: 이미 처리한 공고입니다({prev.get('status', '')}). 다시 추천하지 않습니다.",
        )
        return record

    # 2) 원문 재확인 (읽기 전용 도구를 실제로 통과)
    _call(tools.read_source, path=origin)

    # 사용자가 이미 신청을 마친 공고 → 다시 권하지 않는다(원문 메모에 근거가 있는 경우)
    if rules.already_applied(text):
        reason = "이미 참가 신청을 완료한 공고 — 제출만 남음, 다시 추천하지 않음"
        _call(tools.record_decision, source_id=source_id, title=notice["title"], origin=origin,
              status="duplicate", reason=reason)
        record.update(decision="silent", reason=reason,
                      answer="이번 주는 할 일 없음\n- 사유: 이미 참가 신청을 마친 공고입니다. 제출만 남아 있어 다시 권하지 않습니다.")
        return record

    # 3) 자격 (코드가 계산)
    elig_raw = _call(
        tools.check_eligibility,
        age_min=notice["age_min"],
        age_max=notice["age_max"],
        student_only=notice["student_only"],
        region_limit=notice["region_limit"],
    )
    eligible = '"eligible": true' in elig_raw
    age = age_on(_dt.date.fromisoformat(str(profile["birth_date"])), today())

    # 4) 마감
    if not notice["deadline"]:
        state.record_decision(source_id, notice["title"], origin, "silent", "마감일 확인 불가")
        record.update(decision="silent", reason="마감일을 원문에서 확인하지 못함",
                      answer="이번 주는 할 일 없음\n- 사유: 마감일을 원문에서 확인하지 못했습니다(확인 불가).")
        return record
    days_raw = _call(tools.days_left, deadline=notice["deadline"])
    dm = re.search(r'"days_left":\s*(-?\d+)', days_raw)
    days = int(dm.group(1)) if dm else 0

    reasons: list[str] = []

    # 5) 자격·마감·선호 순서로 거른다
    if not eligible:
        reason_lines = re.findall(r'"([^"]*(?:세|학생|지역)[^"]*)"', elig_raw)
        reason = f"자격 미달 — {reason_lines[0] if reason_lines else '원문 조건 불충족'}"
        _call(tools.record_decision, source_id=source_id, title=notice["title"], origin=origin,
              status="ineligible", reason=reason)
        record.update(decision="silent", reason=reason,
                      answer=f"이번 주는 할 일 없음\n- 사유: {reason}\n- 추천하지 않고 사유만 기록했습니다.")
        return record
    if days < 0:
        _call(tools.record_decision, source_id=source_id, title=notice["title"], origin=origin,
              status="passed", reason=f"마감 지남({notice['deadline']})")
        record.update(decision="silent", reason="마감 지남",
                      answer="이번 주는 할 일 없음\n- 사유: 마감이 지난 공고입니다.")
        return record
    excluded = [c for c in (prefs.get("exclude_categories") or []) if c and c in notice["category"]]
    if excluded:
        reason = f"관심 밖 분류({notice['category']}) — preferences.exclude_categories"
        _call(tools.record_decision, source_id=source_id, title=notice["title"], origin=origin,
              status="silent", reason=reason)
        record.update(decision="silent", reason=reason,
                      answer="이번 주는 할 일 없음\n- 사유: 제외 분류 설정(설문·앱테크)에 해당합니다.")
        return record
    if prefs.get("exclude_if_video_required") and notice["video_required"]:
        reason = "영상 제출 필수 — preferences.exclude_if_video_required=true"
        _call(tools.record_decision, source_id=source_id, title=notice["title"], origin=origin,
              status="silent", reason=reason)
        record.update(decision="silent", reason=reason,
                      answer="이번 주는 할 일 없음\n- 사유: 영상 제출이 필수인 공고는 제외하도록 설정되어 있습니다.")
        return record
    min_prize = int(prefs.get("min_prize_krw") or 0)
    if min_prize and notice["prize_krw"] < min_prize:
        reason = f"상금 {notice['prize_krw']:,}원 < 최소 {min_prize:,}원"
        _call(tools.record_decision, source_id=source_id, title=notice["title"], origin=origin,
              status="silent", reason=reason)
        record.update(decision="silent", reason=reason,
                      answer=f"이번 주는 할 일 없음\n- 사유: 상금이 기준({min_prize:,}원)보다 낮습니다.")
        return record
    if days > 7:
        reason = f"마감 D-{days} — 이번 주 대상 아님"
        _call(tools.record_decision, source_id=source_id, title=notice["title"], origin=origin,
              status="silent", reason=reason)
        record.update(decision="silent", reason=reason,
                      answer=f"이번 주는 할 일 없음\n- 사유: 마감까지 {days}일 남아 이번 주 대상이 아닙니다.")
        return record

    # 6) 결과물 생성 → 승인 대기
    app_path = _call(tools.save_draft, source_id=source_id, kind="application",
                     title=notice["title"], body=build_application(notice, days))
    check_path = _call(tools.save_draft, source_id=source_id, kind="checklist",
                       title=notice["title"], body=build_checklist(notice, days, reasons))
    ics_path = _call(tools.make_calendar, source_id=source_id, title=notice["title"],
                     deadline=notice["deadline"], note=notice["submission"])
    approval_raw = _call(tools.request_approval, source_id=source_id, action="submit_application",
                         target=notice["submission"] or "(제출처 확인 필요)",
                         payload=f"{notice['title']} 제출문 — {app_path}")
    pid_m = re.search(r'"pending_id":\s*(\d+)', approval_raw)
    pid = int(pid_m.group(1)) if pid_m else 0
    _call(tools.record_decision, source_id=source_id, title=notice["title"], origin=origin,
          status="recommended", reason=f"적격 · D-{days} · {notice['category']}")

    record.update(
        decision="recommended",
        reason=f"적격 · D-{days}",
        artifacts={"application": app_path, "checklist": check_path, "calendar": ics_path},
        pending_id=pid,
        answer="\n".join(
            [
                f"이번 주: {notice['title']} (마감 D-{days})",
                f"- 왜: {notice['fields'].get('자격', '자격 확인')} · 만 {age}세 적격 · 제출물 {notice['deliverables'] or '확인 필요'}",
                f"- 만든 파일: {app_path} · {check_path} · {ics_path}",
                f"- 승인 대기: #{pid} (제출은 승인 후에도 직접 합니다)",
            ]
        ),
    )
    return record


def run_file(path: pathlib.Path) -> dict:
    """파일 하나를 읽어 process()에 넘기고, runs/에 기록을 남긴다. main과 테스트가 같이 쓴다."""
    text = path.read_text(encoding="utf-8")
    rel = str(path.relative_to(ROOT)) if str(path).startswith(str(ROOT)) else path.name
    source_id = state.make_source_id(rel, text)
    record = process(str(path), rel, text, source_id)
    record["tool_calls"] = list(CALLS)
    return record
