# 제출 체크리스트 (LangChain Personal Agent Hackathon)

마감: **2026-12-21 20:00 KST** · 제출은 AIFactory 대회 페이지에서(참가 후)

## 등록
- [x] AIFactory 참가 신청 (https://aifactory.space/ko/competitions/9326)
- [x] Luma 등록 (https://luma.com/qh5j0yhv)
- [x] 팀 형태: 개인 참가

## 산출물
- [x] 10쪽 설명서 PDF — `docs/10p.pdf` (A4 7쪽, `python docs/build_pdf.py`로 재생성)
- [ ] 3분 이내 영상(YouTube 링크) — `docs/video.md` 콘티대로, 2:40 목표
- [ ] 소스 저장소 **고정 커밋 해시** 기록 (`git rev-parse HEAD`) — 로컬 커밋은 완료, GitHub 업로드 대기
- [x] README(국/영) + 예제 데이터(inbox 5건) + 실행 방법(requirements, .env.example)
- [x] 핵심 실행 기록 5건 (`docs/runs.md`) — 2026-12-16 실제 실행(engine=deepagents 4 · rules 2)
- [ ] LangSmith trace 캡처 — `LANGCHAIN_API_KEY` 필요
- [x] "Deep Agents가 수행한 단계 / 기존 자산과 새로 구현한 범위 / 알려진 한계" 문단 (10쪽 §10)

## 실행 기록 5건 (2026-12-16 실행 완료 — 재실행용)
1. `--event inbox/2026-12-15-001-단종문화제-슬로건.md` → **행동**(초안+승인 대기)
2. `--event inbox/2026-12-15-002-상주시-축제-아이디어.md` → **침묵**(부적격)
3. `--event inbox/2026-12-15-003-아르바이터-해커톤-이미신청.md` → **침묵**(중복)
4. `--event inbox/2026-12-15-005-앱테크-설문-가상.md` → **침묵**(관심 밖)
5. `--event inbox/2026-12-15-004-다자녀-장학금-가상.md` → **행동**(장학금 체크리스트) + 승인 → `approve reject` 또는 `approve approve`로 **거절/승인** 장면 기록

각 실행 후 `runs/*.json`을 `docs/runs.md`에 요약(입력·핵심 도구 호출·최종 판단·사유)으로 옮긴다.

## 제출 직전
- [x] `drafts/`·`outbox/`·`runs/`·`state.sqlite3`·`.env`는 .gitignore로 제외(커밋 전 확인 완료)
- [ ] `.env`가 저장소에 없는지 다시 확인 (`git check-ignore -v .env`)
- [ ] 저장소 public 확인
- [ ] 영상 임베드 가능 여부 확인
- [ ] 제출 후 제출 완료 화면 캡처

## 금지
- 같은 작품을 Arbiter/GenHacks에 중복 제출하지 않는다(규칙: 타 대회 우선 선정 시 평가 제외).
