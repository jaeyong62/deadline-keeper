# 마감이 (Deadline Keeper)

> 내가 묻지 않아도, **내 자격에 맞는 마감만** 골라서, **다음 단계까지 준비해 두는** 개인 에이전트.

- 대회: 2026 LangChain Personal Agent Hackathon (주최 LangChain KR · 주관 AIFactory)
- 공식 페이지: https://aifactory.space/ko/competitions/9326 · Luma: https://luma.com/qh5j0yhv
- **제출 마감: 2026-12-21(월) 20:00 KST** · 참가 신청은 AIFactory + Luma **둘 다**
- English summary for judges: [README.en.md](README.en.md)
- ⚠️ 규칙: 타 기관 대회에 우선 선정된 작품은 평가 제외될 수 있다 → **이 작품은 Arbiter/GenHacks에 내지 않는다.**

## 1. 무엇을 하는가

재용(만 18세·고3·서울특별시·다자녀 셋째) 한 사람을 위해 만들었다. 공고가 하루 수십 건씩 오고,
자격·마감·제출물이 제각각인 상황에서 다음을 대신한다.

1. **자격을 코드로 대조한다** — 만 나이·학생 여부·지역. 부적격은 추천하지 않고 사유만 남긴다.
2. **이미 신청했거나 처리한 건은 침묵한다** — 모델 호출 없이 상태 DB에서 걸러낸다.
3. **이번 주 할 일 1개**를 고르고, 신청 문구 초안·체크리스트·캘린더(.ics)를 만들어 둔다.
4. **외부 행동은 승인 뒤에도 하지 않는다** — 승인하면 `outbox/`에 '보낼 내용' 파일만 생긴다.
5. **모든 판단을 기록한다** — `runs/*.json`(입력·도구 호출·출력) + LangSmith trace.

## 2. 실행

```bash
cd projects/langchain-agent
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # GOOGLE_API_KEY=... (없으면 --offline 사용)

python -m agent.main --init
python -m agent.main --event inbox/2026-12-15-001-단종문화제-슬로건.md       # Deep Agents 실행
python -m agent.approve list
python -m agent.approve reject 2 --reason "이번엔 안 낼래"
```

### 침묵은 모델을 부르지 않는다

이미 처리한 공고, 원문에 "이미 신청 완료"로 적힌 공고는 `agent/rules.py`의 침묵 규칙이 **모델 호출 전에**
끝낸다. 실행 기록에는 `engine="rules"`로 남는다(비용 0, 재판단 오류 0, 재현 가능).

### 키 없이 검증하기 (`--offline`)

```bash
python tests/smoke.py                                # 44개 검사, 키 불필요
DEMO_TODAY=2026-12-15 python -m agent.main --all --offline   # inbox 5건 판단 + 기록 5건
```

`--offline`은 **같은 도구·같은 상태 DB·같은 승인 게이트**를 지나는 결정론적 엔진(`agent/planner.py`)이다.
실행 기록에 `engine="offline"`으로 남아 Deep Agents 실행(`engine="deepagents"`)과 섞이지 않는다.
초안 문장은 '채워 넣은 골격'이라 모델 실행보다 거칠다 — 이 경로는 검증·재현용이다.

## 3. 구조

```
inbox/*.md ──► [수집] source_id = sha1(origin+본문) ──► [이력] check_history
                                                        │ 이미 처리 → 침묵
                                                        ▼
                                    [원문] read_source / fetch_page (읽기 전용)
                                                        ▼
                                    [자격] check_eligibility (코드가 만 나이 계산)
                                                        ▼
                                    [마감] days_left → 7일 이내만 이번 주 후보
                                                        ▼
                          [선호] exclude 카테고리·영상·최소 상금 (profile.yaml)
                                                        ▼
                     [결과물] save_draft×2 · make_calendar ──► [통제] request_approval → 멈춤
                                                        ▼
                                    [기록] record_decision · runs/*.json · LangSmith
```

### 도구 10개

| 도구 | 역할 |
|---|---|
| `read_profile` | profile.yaml(생년월일·학생·지역·관심·선호) |
| `read_source` | inbox/·data/ 원문 읽기(경로 이탈 차단) |
| `fetch_page` | 공고 URL 읽기(http/https만, 사설 IP 차단, 4,000자) |
| `check_eligibility` | 만 나이·학생·지역을 **코드로** 대조 |
| `days_left` | 마감까지 남은 일수(Asia/Seoul) |
| `check_history` | 이미 처리·신청·거절한 공고인지 |
| `save_draft` | 초안·체크리스트 저장 |
| `make_calendar` | 마감 .ics(하루 전 알람) |
| `request_approval` | 외부 행동을 승인 대기열에 넣고 멈춤 |
| `record_decision` | 행동/침묵/보류와 사유 기록 |

## 4. 검증 (2026-12-16)

| 항목 | 결과 |
|---|---|
| `tests/smoke.py` | **44/44 통과** (도구·자격·마감·중복·초안·승인 게이트·침묵 규칙·오프라인 파이프라인·개인화·실행기록) |
| 실제 Deep Agents 실행 | **5건 완료** — `engine="deepagents"` 4건 + 침묵 규칙 2건(`engine="rules"`), 모델 `google_genai:gemini-3.5-flash-lite` |
| inbox 5건 판단 | 행동 2(하나는 사용자가 거절) · 침묵 3 (`docs/runs.md`) |
| 승인 전 외부 행동 | `outbox/` 비어 있음(테스트로 확인) |
| 거절 후 재추천 | 없음(`seen.status=rejected` → 침묵) |
| 개인화 | `exclude_if_video_required: true` → 영상 필수 공고 침묵 |

**아직 안 된 것**: LangSmith trace(`LANGCHAIN_API_KEY` 미발급)·영상 촬영·GitHub 공개 저장소 업로드. `docs/submission-checklist.md`에 순서대로 정리해 두었다.

## 5. 왜 이 작품인가

심사 기준이 "화려함"이 아니라 "한 사람의 어떤 수고를 줄였는가"이고, 주제 예시에 **"기회 탐색 비서 —
관심 분야·지원 자격: 마감이 임박해도 자격이 맞지 않으면 추천하지 않음"**이 그대로 있다. 재용은 이미
공모전 후보를 손으로 추려 내고 만 18세라 참가 불가인 공고를 걸러내는 데 시간을 썼다. 이 에이전트는
그 필터링과 초안 작성이 곧 일이다 — 데모용 가짜 시나리오가 아니라 실제로 하던 일의 자동화다.

## 6. 폴더

```
agent/          config · state(SQLite) · tools(10) · prompts · agent(Deep Agents) · planner(offline)
                main(CLI) · approve(승인 게이트)
profile.yaml    사용자 프로필·선호(개인화 입력)
inbox/          예제 공고 5건(적격·부적격·이미신청·관심밖·마감임박)
tests/smoke.py  키 없이 도는 44개 검사
docs/           10쪽 설명서 · 실행 기록 5건 · 영상 콘티 · 제출 체크리스트
```

## 7. 한계

- 자유 서술형 공고문은 조건 추출이 약하다. 요약을 함께 넣는 보완이 필요하다.
- 실사용 데이터가 아직 없다(예제 5건, 그중 2건은 가상).
- 알림은 파일(.ics)로만 만든다 — 캘린더 API 연동은 다음 단계다.
- 자동 제출은 만들지 않는다. 이건 한계가 아니라 설계다.
