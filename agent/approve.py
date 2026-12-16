"""승인 게이트 CLI.

  python -m agent.approve list
  python -m agent.approve approve 3
  python -m agent.approve reject 3 --reason "이번엔 안 낼래"

승인해도 메일·폼 제출은 하지 않는다. outbox/에 '보낼 내용' 파일을 만들어 두고,
실제 제출은 사용자가 직접 한다. (통제·추적 항목의 핵심)
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json

from . import state
from .config import OUTBOX_DIR, ROOT


def cmd_list(pending_only: bool = True) -> int:
    rows = state.list_pending("pending") if pending_only else state.list_pending("approved")
    if not rows:
        print("승인 대기 없음")
        return 0
    for row in rows:
        print(f"#{row['id']} [{row['state']}] {row['action']} → {row['target'] or '(대상 없음)'} ({row['created_at']})")
    return 0


def _release(row: dict) -> str:
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    payload = json.loads(row["payload"] or "{}").get("payload", "")
    path = OUTBOX_DIR / f"{row['id']:03d}-{row['action']}.md"
    stamp = _dt.datetime.now().isoformat(timespec="seconds")
    path.write_text(
        "\n".join(
            [
                f"# 승인된 실행 내용 · {row['action']}",
                f"- 승인 시각: {stamp}",
                f"- 대상: {row['target'] or '(직접 입력)'}",
                f"- 원본 공고: {row['source_id']}",
                "",
                "## 보낼 내용",
                "",
                payload,
                "",
                "---",
                "이 파일은 '보낼 내용'만 담고 있다. 실제 제출·발송은 사용자가 직접 한다.",
            ]
        ),
        encoding="utf-8",
    )
    return str(path.relative_to(ROOT))


def cmd_approve(pid: int) -> int:
    row = state.get_pending(pid)
    if not row:
        print(f"없는 id: {pid}")
        return 1
    if row["state"] != "pending":
        print(f"이미 처리됨: {row['state']}")
        return 1
    rel = _release(row)
    state.resolve_pending(pid, "approved")
    if row["source_id"]:
        state.record_decision(row["source_id"], "", "", "approved", f"승인 id={pid}")
    print(f"승인됨 · {rel}")
    return 0


def cmd_reject(pid: int, reason: str) -> int:
    row = state.get_pending(pid)
    if not row:
        print(f"없는 id: {pid}")
        return 1
    if row["state"] != "pending":
        print(f"이미 처리됨: {row['state']}")
        return 1
    state.resolve_pending(pid, "rejected", reason)
    if row["source_id"]:
        state.record_decision(row["source_id"], "", "", "rejected", reason or "사용자 거절")
    print(f"거절됨 · 사유 기록: {reason or '(사유 없음)'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="승인 게이트")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p_ok = sub.add_parser("approve")
    p_ok.add_argument("id", type=int)
    p_no = sub.add_parser("reject")
    p_no.add_argument("id", type=int)
    p_no.add_argument("--reason", default="")
    args = parser.parse_args(argv)

    if args.cmd == "list":
        return cmd_list()
    if args.cmd == "approve":
        return cmd_approve(args.id)
    if args.cmd == "reject":
        return cmd_reject(args.id, args.reason)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
