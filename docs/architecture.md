# Architecture — BharatVoice Queue

## System diagram

```mermaid
flowchart LR
    P[Patient voice / text<br/>KN · HI · EN, romanised OK] --> API[HTTP API<br/>server.py]
    API --> RL[Rate limit + roles<br/>app/security.py]
    RL --> SVC[Queue service<br/>app/queue_service.py]
    SVC --> LANG[Language detect<br/>app/language.py]
    SVC --> TRI[Explainable triage<br/>app/triage.py]
    SVC --> SAR[Sarvam client<br/>app/sarvam.py]
    SAR -->|live| SAARAS[Saaras v4 STT]
    SAR -->|live| MAYURA[Mayura v1 translate]
    SAR -->|live| BULBUL[Bulbul TTS]
    SAR -->|no key| MOCK[Mock dictionary +<br/>browser speech]
    SVC --> DB[(SQLite<br/>app/storage.py)]
    SVC --> DASH[Doctor dashboard<br/>index.html]
    DASH -->|approve / reject / call| SVC
    SVC --> CB[Callback in patient language<br/>text + spoken audio]
```

## Design decisions

| Decision | Why |
|---|---|
| Zero dependencies (Python stdlib only) | Judges run it anywhere in 10 seconds; no pip install, no supply-chain risk. Docker image stays tiny. |
| Mock mode without API key | Demo never dies because of credits/network. Live mode is one env var (`SARVAM_API_KEY`). |
| Rule-based explainable triage | Every priority decision shows matched signals + SLA. A doctor can audit *why*. Critical recall is measured (100% on synthetic eval). |
| Human-in-the-loop invariant | AI prioritises; only a doctor approves/rejects/calls. No autonomous medical decision. |
| SQLite with JSON payload + indexed columns | Real persistence for clinics (Docker volume), schema-flexible during iteration, zero setup. |
| Romanised language detection | Real India types "nanage jwara ide" and "mujhe bukhar hai" — script-only detection would fail them. |
| Structured JSON logs | Machine-readable audit/ops trail from day one. |
| Roles + rate limiting behind env flags | Open for judging, lockable for production (`BVQ_REQUIRE_AUTH=1`). |

## Module map

| Module | Responsibility |
|---|---|
| `server.py` | Thin HTTP layer, routing, exports, error mapping |
| `app/queue_service.py` | Intake, priority ordering, ETA, doctor workflow, metrics, seed/simulation |
| `app/triage.py` | Intent + urgency rules, specificity tie-breaking, reasons |
| `app/language.py` | Script + romanised KN/HI/EN detection with evidence |
| `app/sarvam.py` | Saaras STT / Mayura translate / Bulbul TTS client + mock fallback |
| `app/storage.py` | SQLite entries + audit persistence |
| `app/security.py` | Roles, staff key, sliding-window rate limiter, input hygiene |
| `app/logging_config.py` | JSON structured logging |
| `app/constants.py` | Languages, venues, triage rules, callback templates |

## Request lifecycle

1. Patient speaks/types → `POST /api/request` (or `/api/audio` for Saaras STT).
2. Language auto-detected with confidence + evidence.
3. Mayura translates to English for the doctor (mock dictionary offline).
4. Triage assigns intent, urgency, score, SLA and human-readable reasons.
5. Entry joins priority queue; critical jumps to #1 with ETA 0.
6. Doctor approves/rejects/calls from dashboard.
7. Callback generated in the patient's language; Bulbul audio when live,
   browser speechSynthesis in mock mode.
8. Every step written to audit trail + SQLite.

## Scaling path (post-hackathon)

- Swap stdlib HTTP for FastAPI + Postgres when multi-clinic tenancy lands;
  service layer (`app/queue_service.py`) is framework-free by design.
- Add Sarvam realtime streaming STT for phone-call intake (IVR-style).
- Replace rule triage with a fine-tuned classifier trained on consented,
  anonymised clinic data — keeping the reasons/audit interface.
- WhatsApp/SMS callback delivery alongside voice.

## Testing & evaluation

- `python3 -m unittest discover -s tests -v` — 107 tests: language, triage,
  queue ordering, doctor workflow, persistence, security, mock fallback,
  dataset integrity, HTTP API end to end.
- `python3 scripts/evaluate.py` — 6,000-row synthetic multilingual dataset;
  language/intent/urgency accuracy + critical recall. See
  `docs/evaluation-report.md`. Synthetic scope is stated honestly there.
- CI (`.github/workflows/ci.yml`) runs tests + eval regression gate +
  Docker build on Python 3.9/3.11/3.12.
