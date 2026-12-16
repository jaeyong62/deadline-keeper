"""침묵 규칙 — 모델 판단 없이 코드가 정하는 부분.

설계 원칙: "개입할 이유가 없으면 LLM을 부르지 않는다." 이미 처리한 공고, 원문에 '이미 신청 완료'로
적힌 공고는 모델에게 물을 것도 없이 침묵한다(비용 0, 재현 가능, 오판 0). 판단이 필요한 건(자격·마감·
선호)만 모델과 도구가 다룬다.

planner(오프라인 엔진)와 main(Deep Agents 경로)이 같은 함수를 쓴다.
"""
from __future__ import annotations

import re

# 원문에 "이미 참가 신청을 완료했다" 같은 메모가 있는지
_ALREADY_APPLIED = re.compile(r"이미\s*.{0,10}신청.{0,8}(완료|마쳤|했다|했음)")


def already_applied(text: str) -> bool:
    return bool(_ALREADY_APPLIED.search(text))


def silence_reason_for_history(status: str) -> str:
    """이미 처리한 공고의 상태를 사람이 읽을 사유로 바꾼다."""
    return {
        "recommended": "이미 추천한 공고 — 같은 건을 다시 권하지 않음",
        "approved": "이미 승인·제출 단계로 넘어간 공고",
        "rejected": "사용자가 거절한 공고 — 다시 권하지 않음",
        "ineligible": "이미 자격 미달로 판정한 공고",
        "silent": "이미 침묵 처리한 공고(관심 밖·중복)",
        "duplicate": "이미 참가 신청을 완료한 공고",
        "passed": "마감이 지난 공고",
    }.get(status, f"이미 처리한 공고({status})")
