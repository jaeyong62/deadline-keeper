"""키 없이 돌아가는 검증.

  python tests/smoke.py

확인하는 것
  1. 도구: 만 나이, 자격 판정(부적격·지역 포함), 마감 계산, 중복 감지, 초안 저장, 승인 대기열
  2. 오프라인 엔진: inbox 5건의 판단(행동 1 · 침묵 3 · 거절 1), 실행 기록 형식
  3. 개인화: profile 선호를 바꾸면 같은 공고의 결론이 바뀐다
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TMP = pathlib.Path(tempfile.mkdtemp())
os.environ["DK_DB"] = str(TMP / "test.sqlite3")
os.environ["DEMO_TODAY"] = "2026-12-15"

from agent import planner, rules, state, tools  # noqa: E402
from agent import approve, main as cli  # noqa: E402
from agent.config import ROOT as PROJ  # noqa: E402

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(f"{'OK  ' if cond else 'FAIL'} {name}{' · ' + detail if detail else ''}")
    if not cond:
        failures.append(name)


def fresh_db(tag: str) -> None:
    os.environ["DK_DB"] = str(TMP / f"{tag}.sqlite3")
    state.init_db()


# 테스트 동안 실제 drafts/·runs/를 건드리지 않는다
DRAFTS = TMP / "drafts"
DRAFTS.mkdir()
RUNS = TMP / "runs"
RUNS.mkdir()
tools.DRAFTS_DIR = DRAFTS
cli.RUNS_DIR = RUNS

# ───────────────── 1. 도구 ─────────────────
fresh_db("tools")

res = tools.check_eligibility.invoke({"age_min": 13, "student_only": True})
check("만 13세+ 학생 → 적격", '"eligible": true' in res, res.replace("\n", " ")[:100])

res = tools.check_eligibility.invoke({"age_min": 19})
check("만 19세 이상 → 부적격", '"eligible": false' in res, res.replace("\n", " ")[:100])

res = tools.check_eligibility.invoke({"region_limit": "전국 누구나"})
check("지역 제한 없음 → 적격", '"eligible": true' in res)

res = tools.check_eligibility.invoke({"region_limit": "부산"})
check("부산 한정 → 서울 거주자 부적격", '"eligible": false' in res, res.replace("\n", " ")[:100])

res = tools.check_eligibility.invoke({"region_limit": "서울"})
check("'서울' 제한 → 서울특별시 거주자 적격", '"eligible": true' in res)

res = tools.days_left.invoke({"deadline": "2026-12-17 24:00"})
check("D-2 · 긴급", '"days_left": 2' in res and '"urgent": true' in res)

res = tools.days_left.invoke({"deadline": "2026-12-30"})
check("D-15 · 긴급 아님", '"urgent": false' in res)

res = tools.days_left.invoke({"deadline": "2026-12-01"})
check("지난 마감 표시", '"passed": true' in res)

a = state.make_source_id("inbox/a.md", "같은 원문")
b = state.make_source_id("inbox/a.md", "같은   원문")
c = state.make_source_id("inbox/a.md", "다른 원문")
check("같은 원문 → 같은 source_id", a == b, a)
check("다른 원문 → 다른 source_id", a != c, c)
check("처음 보는 공고", '"handled": false' in tools.check_history.invoke({"source_id": a}))

state.record_decision(a, "테스트 공고", "inbox/a.md", "ineligible", "만 19세 이상")
check("처리 후 중복 감지", '"handled": true' in tools.check_history.invoke({"source_id": a}))

out = tools.save_draft.invoke({"source_id": a, "kind": "application", "title": "테스트", "body": "본문"})
check("초안 파일 생성", pathlib.Path(out).is_file(), out)

# ───────────────── 2. 오프라인 엔진 ─────────────────
fresh_db("pipeline")

notice_001 = planner.parse_notice((PROJ / "inbox/2026-12-15-001-단종문화제-슬로건.md").read_text(encoding="utf-8"))
check("원문 파싱: 제목", "단종문화제" in notice_001["title"], notice_001["title"])
check("원문 파싱: 마감일", notice_001["deadline"] == "2026-12-17", notice_001["deadline"])
check("원문 파싱: 자격 없음(전국)", notice_001["age_min"] == 0 and notice_001["region_limit"] == "전국 누구나")
check("원문 파싱: 상금 100만원", notice_001["prize_krw"] == 1_000_000, str(notice_001["prize_krw"]))
check("원문 파싱: 영상 제출 아님", notice_001["video_required"] is False)

notice_002 = planner.parse_notice((PROJ / "inbox/2026-12-15-002-상주시-축제-아이디어.md").read_text(encoding="utf-8"))
check("원문 파싱: 만 19세 이상", notice_002["age_min"] == 19, str(notice_002["age_min"]))

notice_004 = planner.parse_notice((PROJ / "inbox/2026-12-15-004-다자녀-장학금-가상.md").read_text(encoding="utf-8"))
check("원문 파싱: '2027학년도 대학'을 지역 제한으로 오인하지 않음", notice_004["region_limit"] in ("", "전국 누구나"), notice_004["region_limit"])

EXPECT = {
    "2026-12-15-001-단종문화제-슬로건.md": "recommended",
    "2026-12-15-002-상주시-축제-아이디어.md": "silent",
    "2026-12-15-003-아르바이터-해커톤-이미신청.md": "silent",
    "2026-12-15-004-다자녀-장학금-가상.md": "recommended",
    "2026-12-15-005-앱테크-설문-가상.md": "silent",
}
records = {}
for path in sorted((PROJ / "inbox").glob("*.md")):
    rec = planner.run_file(path)
    records[path.name] = rec
    check(f"{path.name} → {EXPECT[path.name]}", rec["decision"] == EXPECT[path.name], rec.get("reason", "")[:60])

check("부적격 사유에 만 나이 근거", "만 19세" in records["2026-12-15-002-상주시-축제-아이디어.md"]["reason"])
check("이미 신청 건은 중복으로 침묵", "이미" in records["2026-12-15-003-아르바이터-해커톤-이미신청.md"]["reason"])
check("설문·앱테크는 제외 분류", "설문" in records["2026-12-15-005-앱테크-설문-가상.md"]["reason"])

rec = records["2026-12-15-001-단종문화제-슬로건.md"]
check("행동: 초안·체크리스트·캘린더 3종 생성",
      all(k in rec.get("artifacts", {}) for k in ("application", "checklist", "calendar")),
      json.dumps(rec.get("artifacts", {}), ensure_ascii=False)[:80])
check("행동: 초안 파일 실재", pathlib.Path(rec["artifacts"]["application"]).is_file())
check("행동: 승인 대기 id", isinstance(rec.get("pending_id"), int) and rec["pending_id"] > 0, str(rec.get("pending_id")))
check("행동: 도구 호출 순서 기록", rec["tool_calls"][:4] == ["check_history", "read_source", "check_eligibility", "days_left"], ",".join(rec["tool_calls"]))
check("행동: 승인 전 외부 행동 없음(outbox 비어 있음)", not any((PROJ / "outbox").glob("*")) if (PROJ / "outbox").exists() else True)

# 승인 게이트: 거절하면 사유가 남고 다시 권하지 않는다
pending = state.list_pending()
check("승인 대기 2건", len(pending) == 2, str(len(pending)))
target = [p for p in pending if "장학금" in (state.get_seen(p["source_id"]) or {}).get("title", "")] or pending
approve.cmd_reject(target[-1]["id"], "이번엔 안 낼래")
check("거절 반영", len(state.list_pending()) == 1, str(len(state.list_pending())))
again = planner.run_file(PROJ / "inbox/2026-12-15-004-다자녀-장학금-가상.md")
check("거절한 공고는 다시 추천하지 않음", again["decision"] == "silent" and "rejected" in again["reason"], again["reason"])

# 결정론적 침묵 규칙 (모델 호출 없이 코드가 끝내는 경로)
text_003 = (PROJ / "inbox/2026-12-15-003-아르바이터-해커톤-이미신청.md").read_text(encoding="utf-8")
text_001 = (PROJ / "inbox/2026-12-15-001-단종문화제-슬로건.md").read_text(encoding="utf-8")
check("이미 신청 메모 감지", rules.already_applied(text_003) is True)
check("일반 공고는 오탐 없음", rules.already_applied(text_001) is False)
check("상태 → 사유 문구", "거절" in rules.silence_reason_for_history("rejected"))

# 실행 기록 파일 (CLI 경로)
os.environ["DK_DB"] = str(TMP / "cli.sqlite3")
state.init_db()
code = cli.cmd_event(str(PROJ / "inbox/2026-12-15-001-단종문화제-슬로건.md"), offline=True)
runs = sorted(RUNS.glob("*.json"))
check("CLI --offline 실행", code == 0)
drafts_before = set(DRAFTS.glob("*"))
code_rules = cli.cmd_event(str(PROJ / "inbox/2026-12-15-003-아르바이터-해커톤-이미신청.md"), offline=False)
check("이미 신청 건은 모델 없이 침묵(engine=rules)", code_rules == 0 and set(DRAFTS.glob("*")) == drafts_before,
      f"drafts {len(set(DRAFTS.glob('*')) - drafts_before)}건 추가")
check("runs/*.json 생성", len(runs) >= 1, str(len(runs)))
if runs:
    saved = json.loads(runs[-1].read_text(encoding="utf-8"))
    check("실행 기록에 engine·tool_calls·output", saved.get("engine") == "offline" and saved.get("tool_calls") and saved.get("output"), saved.get("engine", ""))

# ───────────────── 3. 개인화 ─────────────────
profile = PROJ / "profile.yaml"
backup = TMP / "profile.yaml"
shutil.copy(profile, backup)
try:
    text = profile.read_text(encoding="utf-8").replace("exclude_if_video_required: false", "exclude_if_video_required: true")
    profile.write_text(text, encoding="utf-8")
    os.environ["DK_DB"] = str(TMP / "prefs.sqlite3")
    state.init_db()
    # 영상 제출이 필수인 공고를 하나 만들어 같은 파이프라인에 넣는다
    video_notice = PROJ / "data" / "tmp-smoke-video.md"
    video_notice.write_text(
        "# 영상 공모전 (테스트)\n\n- 마감: 2026-12-18\n- 자격: 누구나\n- 제출물: 3분 영상, 신청서\n- 제출 방법: 이메일\n",
        encoding="utf-8",
    )
    from agent import tools as t  # planner가 부르는 도구와 같은 모듈

    rec_v = planner.process(str(video_notice), "data/tmp-smoke-video.md", video_notice.read_text(encoding="utf-8"),
                            state.make_source_id("data/tmp-smoke-video.md", video_notice.read_text(encoding="utf-8")))
    check("선호: 영상 필수 공고는 제외", rec_v["decision"] == "silent" and "영상" in rec_v["reason"], rec_v["reason"][:60])
finally:
    shutil.copy(backup, profile)
    (PROJ / "data" / "tmp-smoke-video.md").unlink(missing_ok=True)

# 정리
shutil.rmtree(TMP, ignore_errors=True)
for leftover in (PROJ / "drafts").glob("tmp*"):
    leftover.unlink()

print()
if failures:
    print(f"실패 {len(failures)}건: {failures}")
    raise SystemExit(1)
print("전체 통과")
