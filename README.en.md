# Deadline Keeper (마감이) — English summary

> A personal agent that only surfaces deadlines **you actually qualify for**, and prepares the next
> step before you ask.

- 2026 LangChain Personal Agent Hackathon (LangChain KR · AIFactory) · deadline 2026-12-21 20:00 KST
- Built for one person: an 18-year-old high-school senior in Seoul, entering a university in 2027,
  third child in a three-child household.
- Korean README: [README.md](README.md)

## What it does

Notices arrive as files or page snapshots — contests, hackathons, scholarships, giveaways — each with
its own eligibility rules and deadline format. For every notice the agent:

1. **Checks history first.** Already recommended / applied / rejected → silence, without a model call.
2. **Reads the source** (read-only) and extracts eligibility, deadline, deliverables.
3. **Checks eligibility in code.** Age is computed from the birth date, student status and region are
   compared as fields. The model never does the arithmetic; an ineligible notice is recorded with its
   reason instead of recommended.
4. **Applies the user's preferences** — excluding categories (surveys/앱테크), video-required
   contests, minimum prize.
5. **Builds the artifacts** for the single best item this week: an application draft, a checklist,
   and an `.ics` deadline with a one-day alarm.
6. **Stops at the approval gate.** No submission or email tool exists in the repository. Approving
   produces a `outbox/` file with the text to send; the human sends it.
7. **Records everything** — `runs/*.json` (input, tool calls, output) plus LangSmith when configured.

## Structure

```
notice file ─► collect (source_id = sha1(origin + body)) ─► check_history ─► read_source / fetch_page
     ─► check_eligibility (code) ─► days_left ─► preferences filter ─► save_draft ×2 + make_calendar
     ─► request_approval (stop) ─► record_decision ─► runs/*.json + LangSmith
```

Ten tools: `read_profile`, `read_source`, `fetch_page`, `check_eligibility`, `days_left`,
`check_history`, `save_draft`, `make_calendar`, `request_approval`, `record_decision`.
All are read-only or local-write; the external actions are not implemented at all.

## Run it

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
cp .env.example .env                      # GOOGLE_API_KEY=...
python -m agent.main --init
python -m agent.main --event inbox/2026-12-15-001-단종문화제-슬로건.md   # Deep Agents run
python -m agent.approve list              # pending approvals
python -m agent.approve reject 2 --reason "not this time"
```

### Without a model key

```bash
python tests/smoke.py                                        # 44 checks, no key
DEMO_TODAY=2026-12-15 python -m agent.main --all --offline    # 5 notices, 5 run records
```

`--offline` is a deterministic engine (`agent/planner.py`) that walks the **same tools, same state DB
and same approval gate**, extracting fields with regex instead of a model. Records are tagged
`engine="offline"` and never mixed with `engine="deepagents"`. Its drafts are filled skeletons, not
model prose — it exists so the logic is reproducible without a key.

## Verification (2026-12-16)

| Check | Result |
|---|---|
| `tests/smoke.py` | **44/44** |
| Live Deep Agents runs (Gemini 3.5 Flash-Lite) | 4 runs `engine="deepagents"` + 2 deterministic silences `engine="rules"` |
| Decisions | 2 recommended (one later rejected), 1 ineligible, 1 already-applied, 1 excluded category |
| External actions before approval | none (`outbox/` empty, verified by test) |
| Re-recommend after rejection | none (`seen.status=rejected` → silence) |
| Personalization | `exclude_if_video_required: true` → video-required notice silenced |

**Not done yet:** LangSmith trace (needs `LANGCHAIN_API_KEY`), demo video, AIFactory + Luma
registration confirmation, GitHub public repo.

## Why this idea

The judged question is "whose work did it reduce", and the official topic examples include
"opportunity scout — do not recommend something whose eligibility does not fit". The user already
spends time every day filtering notices he cannot enter and rewriting application text. This agent is
that filter and that first draft, not a demo scenario.

## Honest limitations

- Free-form or table-shaped notices extract poorly; a summary input is the planned fix.
- Only 5 sample notices so far (2 of them fictional).
- Deadlines become `.ics` files; calendar API integration is next.
- No automatic submission — by design, not by omission.
