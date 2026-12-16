"""Deep Agents 하네스로 '마감이'를 만든다."""
from __future__ import annotations

import os

from deepagents import create_deep_agent

from .config import DEFAULT_MODEL
from .prompts import SYSTEM_PROMPT
from .tools import TOOLS


def build_agent():
    """모델·도구·시스템 프롬프트로 에이전트 그래프를 만든다.

    모델은 AGENT_MODEL 환경변수로 교체한다(무료 티어 모델 우선).
    LangSmith 키가 있으면 LANGCHAIN_TRACING_V2=true 만으로 자동 추적된다.
    """
    model = os.getenv("AGENT_MODEL", DEFAULT_MODEL)
    return create_deep_agent(
        model=model,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
    )
