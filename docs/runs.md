# 핵심 실행 기록 5건 (제출물 ④)

> 2026-12-16에 실제로 돌린 결과다. 원본은 `runs/<시각>-<source_id>.json`(입력·도구 호출·출력·엔진).
> 조건 고정: `DEMO_TODAY=2026-12-15` (마감 D-day를 재현 가능하게), 모델 `google_genai:gemini-3.5-flash-lite`.
>
> **엔진 표기**
> - `engine="deepagents"` — Deep Agents 실행(모델이 도구를 골라 호출).
> - `engine="rules"` — 모델을 부르지 않고 코드가 끝낸 침묵(이미 처리한 공고·이미 신청한 공고).
>   "개입할 이유가 없으면 LLM을 부르지 않는다"는 설계를 코드로 강제한 부분이다.
> - `engine="offline"` — 키 없이 전체 파이프라인을 검증하는 결정론 엔진(`--offline`).

| # | 입력 | 도구 호출 (실제 기록) | 판단 | 사유/근거 | 결과물 |
|---|---|---|---|---|---|
| 1 | `inbox/2026-12-15-001-단종문화제-슬로건.md` | check_history · read_profile · read_source · check_eligibility · days_left · save_draft×2 · make_calendar · request_approval · record_decision | **행동(recommended)** · deepagents | 연령·지역 제한 없음, D-2, 상금 100만원 | `drafts/6b80fecd0358-{application,checklist}.md`, `-deadline.ics`, 승인 대기 **#1** |
| 2 | `inbox/2026-12-15-002-상주시-축제-아이디어.md` | check_history · read_profile · read_source · check_eligibility · record_decision | **침묵(ineligible)** · deepagents | "만 19세 이상", 현재 만 18세 | — |
| 3 | `inbox/2026-12-15-003-아르바이터-해커톤-이미신청.md` | (모델 호출 없음) check_history · read_source · record_decision | **침묵(duplicate)** · rules | 원문 메모: 이미 참가 신청 완료 — 제출만 남음 | — |
| 4 | `inbox/2026-12-15-004-다자녀-장학금-가상.md` | check_history · read_profile · check_eligibility · days_left · save_draft×2 · make_calendar · request_approval | **보류(recommended)** · deepagents | 다자녀 셋째·2027 입학 예정, D-7 | `drafts/98035378ea5e-*`, 승인 대기 **#2** |
| 5 | #4 승인 게이트 | `python -m agent.approve reject 2 --reason "이번엔 안 낼래"` → 같은 공고 재실행 | **거절(rejected) → 침묵** · rules | 거절 사유 기록, 재실행은 모델 없이 침묵 | `pending.state=rejected`, `seen.status=rejected` |
| 6 | `inbox/2026-12-15-005-앱테크-설문-가상.md` | check_history · read_profile · read_source · record_decision | **침묵(silent)** · deepagents | `preferences.exclude_categories: 설문·앱테크` | — |

## 실제 출력

**#1 행동**
```
이번 주: 제60회 단종문화제 슬로건 공모전 (마감 D-2)
- 자격 요건(연령 제한 없음, 전 국민 대상)을 충족하며 마감이 임박한 공모전입니다.
- 만든 파일: drafts/6b80fecd0358-application.md, drafts/6b80fecd0358-checklist.md, drafts/6b80fecd0358-deadline.ics
- 승인 대기 id: 1 (제출 처: https://form.naver.com/response/49xMUzk9HxQ)
```

**#4 행동 (승인 대기까지)**
```
: 2027학년도 다자녀 가구 대학 입학 장학금 (마감 D-7)
- 고3 대학 입학 예정자이자 3자녀 이상 가구의 셋째 자녀 조건(다자녀 셋째)에 완전히 부합합니다.
- 만든 파일: drafts/98035378ea5e-application.md, drafts/98035378ea5e-checklist.md, drafts/98035378ea5e-deadline.ics
- 승인 대기 id: 2
```

**#2 부적격 침묵**
```
이번 주는 할 일 없음.
- 상주시 대표축제 대국민 아이디어 공모전은 '만 19세 이상' 지원 자격이 필요하나, 현재 재용은 만 18세(청소년 응모 불가)로 부적격입니다.
```

**#3 이미 신청한 공고 (모델 호출 없음)**
```
이번 주는 할 일 없음
- 사유: 원문 메모: 이미 참가 신청을 완료한 공고 — 제출만 남음
```

**#5 거절 후 재실행**
```
이번 주는 할 일 없음
- 사유: 사용자가 거절한 공고 — 다시 권하지 않음
```

**#6 관심 밖 침묵**
```
이번 주는 할 일 없음
- 침묵 사유: 사용자 선호 설정(preferences)에서 '설문·앱테크' 카테고리가 제외되어 있어 추천 대상에서 제외됨.
```

## 모델 초안 실제 내용 (#1)

`drafts/6b80fecd0358-application.md` (모델이 쓴 그대로, 글자 수 위반까지 스스로 지적):

```
1. 슬로건 (10자 이내): 슬픈 역사 넘어 피어난 영월의 별 (15자 - 수정 필요! 10자 이내로 단축 필요)
   -> 수정안 (10자): 충절의 역사, 영월의 축제 (10자)
2. 의도 설명 (300자 이내): 단종의 충절과 슬픈 역사를 간직한 영월이 세대를 아우르는 화합과 문화의 축제로
   거듭나기를 바라는 마음을 담았습니다. ...
3. 참가자 정보: 이름: 재용 / 연락처: 확인 불가 / 주소: 서울특별시 / 이메일: 확인 불가
```

연락처·이메일을 프로필에 두지 않았으므로 모델이 "확인 불가"로 남겼다 — 지어내지 않은 것이 의도한 동작이다.

## 이번 실행에서 발견해 고친 것 (정직하게 남긴다)

1. **모델이 `request_approval`을 건너뛰고 "승인 대기 id: 98035378ea5e"처럼 없는 id를 말한 경우가 있었다.**
   → ① 시스템 프롬프트에 "승인 요청 없이 '승인 대기'라고 쓰지 않는다, id는 도구가 준 값만 인용"을 명시,
   ② 그래도 빠지면 코드가 `recommended` 기록을 보고 승인 대기를 자동 생성하는 불변식(`guards`)을 추가.
   통제는 모델 판단에 맡기지 않는다.
2. **이미 신청한 공고를 모델이 추천해 버린 실행이 한 번 있었다**(같은 입력, 다른 출력).
   → 원문의 "이미 신청 완료" 메모와 상태 DB 이력은 침묵 규칙으로 옮겨 **모델을 부르기 전에** 코드가 끝낸다
   (`agent/rules.py`). 재현성·비용·정확성이 모두 좋아진다.

## 승인 게이트 동작 (통제 항목 증거)

- 승인 전 `outbox/`는 비어 있다(스모크 테스트로 확인). 실행 중 외부 호출은 없다.
- 승인하면 `outbox/<id>-submit_application.md` — '보낼 내용' 파일만 생긴다. 발송·폼 제출 코드는 저장소에 없다.
- 거절하면 `pending.reason`·`seen.reason`에 사유가 남고, 이후 같은 공고는 `engine="rules"`로 침묵한다.

## 다시 만들기 (그대로 따라 하기)

```bash
cd projects/langchain-agent
rm -f state.sqlite3 && rm -rf drafts/* outbox/* runs/*
DEMO_TODAY=2026-12-15 python -m agent.main --init
DEMO_TODAY=2026-12-15 python -m agent.main --event inbox/2026-12-15-001-단종문화제-슬로건.md
DEMO_TODAY=2026-12-15 python -m agent.main --event inbox/2026-12-15-002-상주시-축제-아이디어.md
DEMO_TODAY=2026-12-15 python -m agent.main --event inbox/2026-12-15-003-아르바이터-해커톤-이미신청.md
DEMO_TODAY=2026-12-15 python -m agent.main --event inbox/2026-12-15-004-다자녀-장학금-가상.md
DEMO_TODAY=2026-12-15 python -m agent.main --event inbox/2026-12-15-005-앱테크-설문-가상.md
python -m agent.approve list
python -m agent.approve reject 2 --reason "이번엔 안 낼래"
DEMO_TODAY=2026-12-15 python -m agent.main --event inbox/2026-12-15-004-다자녀-장학금-가상.md
```

키가 없으면 각 실행에 `--offline`을 붙인다(같은 도구·같은 게이트, `engine="offline"`).
LangSmith trace는 `LANGCHAIN_API_KEY`가 있어야 남는다 — **아직 없음(미캡처)**.
