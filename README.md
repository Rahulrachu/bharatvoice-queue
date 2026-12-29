# 🎙️ BharatVoice — Call Family More

### Amma speaks. Family hears. Every day.

**Track: Call Family More** (Sarvam Year-End: Read Books, Gym, Save Money,
Learn Skill, Stop Procrastinating, **Call Family More**, Post More Online,
Beta — there is **no health/clinic track**, so clinic queue is demoted to a
secondary feature at `/judge`).

Amma does a daily voice check-in in Kannada, Hindi or English. **Saaras v4**
hears, **Mayura** translates a summary for family, **Prism-style red-flag
probability** (mock rule today, live Prism TBD — labelled, not measured)
decides escalation (routine / watch / call now / emergency 112), and
**Bulbul** replies warmly in Amma's language. Missed check-in also escalates.
Consent required before sharing with family. **Not medical advice.**
No fake voices, no fake live run, no fake family test yet.

Run family UI: `python3 server.py` → `/family` ·
API: `POST /api/family/checkin`, `GET /api/family/missed?hours=40` ·
Screenshot: `assets/screenshot-family-v2.png` (seeded preview, MOCK) ·
Demo script: `docs/demo-script-v4-family.md`

---

## Secondary feature: clinic queue (original build)

**A voice-first, multilingual queue for India's clinics, pharmacies, labs and local shops — powered end-to-end by Sarvam AI.**

A patient speaks Kannada, Hindi or English — native script or romanised ("nanage jwara ide"). **Saaras v4** transcribes, **Mayura v1** translates, explainable triage scores urgency with visible reasons, a **human doctor approves**, and **Bulbul** speaks the callback token back in the patient's own language.

> India's clinics don't need another app. They need a voice that understands Bharat.

![14 to 1 moment](assets/demo-thumbnail-14to1.png)
*The moment: red-flag token #14 → #1, only after staff Approve. GIF: `assets/moment-14to1.gif` — placeholder until real-voice capture (do not fake). Judges: [JUDGES.md](JUDGES.md) · Failures: [docs/honest-failure-slide.md](docs/honest-failure-slide.md)*

> ⚠️ **Not a diagnosis. Demo only — do not enter/share real medical
> details.** AI only *suggests* queue priority; clinic staff decide
> every request. Emergencies: call 112 / nearest hospital.
> **No audio is stored:** uploaded/mic audio is processed in memory
> for transcription and discarded; only the resulting text/token
> enters the demo queue.

## 📊 Real-voice metrics (headline — read this first)

**NOT MEASURED YET.** No real-voice WER/latency claim is made until
30–50 consenting KN/HI/EN clips are recorded and run
(`docs/real-voice-recording-kit.md`, `scripts/metrics.py --manifest`).
Synthetic numbers below are **rule regression tests only**, not accuracy.
Results table template (clips:n / speakers:n per language, pilot
36-clips/1-speaker honesty wording): `docs/results-table-template.md`.

**Pre-kickoff disclosure (v6):** the v1–v6 prototype was built
**before** the 25 Dec kickoff and will be tagged **`v6-pre-kickoff`**
in the public repo; everything after that tag is during-event work
(25–30 Dec: track lock, real voices, live-key metrics, demo video,
daily commits/posts) so judges can see the exact delta. Nothing
submitted yet. **Feature freeze:** from 29 Dec 12:00 IST only bug
fixes, docs and evidence updates — no new features before submission. Playbook:
`docs/hark-9-playbook.md` · Eval: `eval/real_eval.py` · Live evidence:
`scripts/live_run.py` → `evidence/live-run.jsonl` (MODE=LIVE/MOCK badge
in UI + `/api/health`). Final submit 29 Dec 23:59 IST; Rahul approved below Hark 9/10 gate (Hark capped till 10 Jan, last 7.4). Demo: assets/demo-call-family-more.mp4

**Voice ingestion ready:** `scripts/ingest_voices.py voices/ --consent yes` → `voices.csv` → `eval/real_eval.py` (validates names/audio/duplicates/coverage; solo 36 = 1-speaker pilot, honestly labelled). Tests: 134.

---

## ⚡ 30-second wow demo

```bash
python3 server.py        # -> http://localhost:8765  (demo mode, no key needed)
```

1. Dashboard loads alive: 8 seeded patients, charts, priority queue, audit trail.
2. Click **🚨 Kannada emergency** → chest-pain patient jumps to **#1, critical, ETA 0**.
3. Click **Approve** → callback token is **spoken aloud in Kannada**.
4. Click **⏵ Live simulation** → new patients arrive, queue re-prioritises itself.

## 🔴 Live Sarvam mode

```bash
export SARVAM_API_KEY=your_key   # https://indus.sarvam.ai/key-management
python3 server.py
```

| Stage | Sarvam model | Endpoint | What it does here |
|---|---|---|---|
| 🎤 Speech → text | **Saaras v4** | `POST /speech-to-text` | Patient voice note → transcript + language |
| 🌐 Translate | **Mayura v1** | `POST /translate` | KN/HI → English for staff (incl. text intake, no STT) AND English callback → patient language before Bulbul — Saaras English transcript alone does neither |
| 🔊 Text → speech | **Bulbul v4-flash** | `POST /text-to-speech` | Spoken token callback in patient's language |

Auth: `api-subscription-key` header, key stays server-side. Any Sarvam error falls back gracefully — demo never crashes.

## ✨ Features

- **Language auto-detect** KN/HI/EN incl. romanised Kannada/Hindi, with confidence + evidence shown
- **Explainable triage** — intent, urgency score, confidence, matched signals, SLA; critical symptoms jump the queue
- **Doctor approval workflow** — waiting → approved → called → done, reject with polite local-language message; AI never decides alone
- **Priority queue + live ETA** recomputed on every arrival/decision
- **Premium dashboard** — urgency/language/intent charts, stats, audit trail
- **Live simulation** — seeded demo patients + auto-arriving patients
- **Voice in** (browser speech recognition / Saaras upload) and **voice out** (Bulbul / browser TTS)
- **Export** CSV + JSON for clinic records
- **Accessible** — keyboard focus, ARIA live regions, reduced-motion, mobile responsive
- **Zero dependencies** — Python 3.9+ standard library only, single-page UI

## 🧠 Architecture

```
Patient voice/text ─► Saaras v4 STT ─► language detect ─► Mayura translate
                                                              │
Doctor dashboard ◄─ priority queue ◄─ explainable triage ◄────┘
       │ approve / call / reject
       └─► callback text ─► Mayura ─► Bulbul TTS ─► 🔊 patient hears token
```

## 🔌 API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | mode + models |
| GET | `/api/queue` | priority queue + metrics + audit |
| GET | `/api/stats` | metrics + audit |
| POST | `/api/request` | `{name,text,language?,venue}` → token |
| POST | `/api/audio` | raw audio bytes → Saaras → token (live mode) |
| POST | `/api/decide/:id` | `{decision: approve\|reject\|call\|done}` |
| POST | `/api/demo` | reset + seed 8 demo patients |
| POST | `/api/simulate` | one simulated arrival |
| GET | `/api/export.csv` · `/api/export.json` | records export |

## 🇮🇳 Why it matters

Hundreds of millions of Indians are more comfortable speaking their language than typing English. Waiting rooms run on shouting names and paper tokens. BharatVoice Queue turns any clinic phone into a multilingual front desk: fair priority for emergencies, dignity for elderly and non-English patients, and a doctor who sees *why* every patient is ranked where they are.

**Same engine, many venues:** clinics today; pharmacies, diagnostics labs, ration shops, banks and government service centres tomorrow — anywhere India queues.

## 🛡️ Safety (v5)

- **Not a diagnosis** disclaimer on every screen (EN/KN/HI), call 112.
- **Red-flag rules** (`app/safety.py`): chest pain, breathing difficulty,
  heavy bleeding, unconscious, stroke/seizure, severe allergy, self-harm,
  obstetric, trauma — in EN/romanised KN-HI/native script. Floor only
  raises urgency to critical + staff alert; LLM can never override down.
- **Escalate-on-doubt:** vulnerable patient + symptom, ambiguous
  "very sick/emergency", or low-confidence symptom match → high + staff
  review first, never auto-low.
- AI **suggests only**; staff approve/call/reject; audit logs AI vs human.
- **SMS is SIMULATED** — message text only, no gateway connected/sent.
- No patient data leaves the server except Sarvam API calls in live mode.

---
Built solo for the **Sarvam Year-End Hackathon** (25–30 Dec 2026). See `SUBMISSION.md` for pitch + 2-minute demo script.

## 🖼️ Dashboard

![BharatVoice Queue dashboard](screenshot.png)

*Preview rendered from live seeded demo data (`scripts/make_screenshot.py`); run the server for the interactive UI.*

## 🏗️ Production-grade engineering (v3)

Not a demo script — a modular, tested, deployable service:

```
app/
  queue_service.py   intake, priority ordering, ETA, doctor workflow, metrics
  triage.py          explainable intent/urgency rules with specificity ranking
  language.py        script + romanised KN/HI/EN detection with evidence
  sarvam.py          Saaras / Mayura / Bulbul client + mock fallback
  storage.py         SQLite persistence (entries + audit, indexed)
  security.py        roles, staff key, sliding-window rate limiting
  logging_config.py  structured JSON logs
  constants.py       languages, venues, rules, callback templates
server.py            thin HTTP layer (routing, exports, error mapping)
tests/               134 unit + API + adversarial tests (stdlib unittest, zero deps)
data/                6,000-row synthetic multilingual dataset (labelled)
scripts/             dataset generator, evaluation, screenshot renderer
docs/                architecture, OpenAPI spec, evaluation report
Dockerfile + docker-compose.yml + GitHub Actions CI (py3.9/3.11/3.12)
```

```bash
make test        # 134 tests
make eval        # regenerate dataset + evaluation report
make docker      # containerised, SQLite on volume, healthcheck
BVQ_DB=/data/bvq.db BVQ_REQUIRE_AUTH=1 BVQ_STAFF_KEY=secret python3 server.py
```

### Rule regression tests (synthetic — NOT real-world accuracy)

6,000 labelled synthetic KN/HI/EN requests (`docs/evaluation-report.md`):

| Metric | Score |
|---|---:|
| Language detection | 97.8% |
| Intent accuracy | 97.3% |
| Urgency accuracy | 98.3% |
| **Critical-urgency recall** | **100% (750/750)** |
| Triage+safety throughput | ~1,200 rows/sec (<1 ms/row; v11 negation/token matching) |

These 97%+ figures only prove template rules did not regress. They are
**not** STT/clinical accuracy and judges should discount them as such;
real-voice metrics (top of this README) are the headline once measured.

## v4 — Hark 9/10 upgrade (not submitted yet)

**Track: TBD — lock on Sarvam Discord 25 Dec, then fill here: `<track name>`**

Four Sarvam products, verified vs official docs 2026-12-23
(docs.sarvam.ai/api/getting-started/models): **Saaras v4** STT
(Saarika deprecated), **Sarvam-105B** LLM intake suggestion
(Sarvam-M removed), **Mayura v1** translate, **Bulbul v4 Flash** TTS.
Modules: `app/sarvam_products.py`, mock/live via `SARVAM_API_KEY`,
latency measured per call. Critical rule signal always overrides LLM.

Screens: `/kiosk` patient token + offline SMS-style message,
`/staff` AI suggestion vs human approve/call/reject + audit,
`/tv` now-serving display. Audit records `ai_suggestion` and
`human_decision` separately; AI never auto-applies.

Metrics: `python3 scripts/metrics.py` → `docs/metrics-report.md`.
Synthetic 6,000-row scores are labelled synthetic. Real-voice
STT WER/latency/translation = **NOT MEASURED** until consenting
KN/HI/EN clips + live key are run through the harness.

Honest limits: no real clinic deployment, no real-voice accuracy yet,
no SMS gateway (message text only), triage is assistive not diagnostic,
staff approval required. Daily build log/posts during 25–30 Dec window.

Demo plan (2 min): kiosk Kannada emergency → token+SMS → staff sees
AI suggestion/reasons → approve → Bulbul callback → TV updates →
audit AI-vs-human → metrics/honest limits close.

## v5 — Hark 6.5/10 gap fixes (not submitted)
Safety red-flags + escalate-on-doubt + disclaimer all screens; synthetic
97% relabelled rule regression, real-voice NOT MEASURED at top; Mayura
role justified (staff translation + callback back-translation); SMS
labelled SIMULATED; pre-kickoff timing note; recording kit
(`docs/real-voice-recording-kit.md`) + demo storyboard
(`docs/demo-storyboard.md`). Remaining for 9/10: real voices measured,
track locked 25 Dec, demo video, clinic reaction, daily posts/commits.

## v6 — live-proof + demo (Hark 7/10 gap fixes, not submitted)

> **LIVE vs MOCK:** LIVE = `SARVAM_API_KEY` set, real Sarvam calls.
> MOCK = no key, deterministic fallback, demo only. The server banner,
> `/api/health`, and live-proof report always state which mode ran.
> A mock run is **never** claimed as live proof.

Live-proof pack (all 4 products end-to-end, latency/status logged,
key never shown): `SARVAM_API_KEY=... python3 scripts/live_proof.py`
→ `docs/live-proof.md`. Dry run: `--mock-ok` (report says MOCK).

Demo video: `assets/demo.mp4` (2:30, voiceover). Patient/token
voices are **SIMULATED synthetic TTS, labelled on screen** — real
voices pending 25–26 Dec recording; Bulbul token in live mode.
Rebuild: `python3 scripts/make_demo.py`.

**Track: TBD — lock on Sarvam Discord 25 Dec, then fill here: `<track name>`**
Daily commit/post drafts 25–29 Dec: `docs/daily-posts-drafts.md`.
Remaining for Hark 9/10: real voices measured, live-key proof run,
track lock, clinic reaction, daily commits/posts. No submit below 9.

## 🛡️ Robustness pack (v9)

- **Performance:** gzip + ETag/304 + HTTP keep-alive, SQLite WAL + indexes,
  thread-safe intake. Load test (`scripts/load_test.py`, mock in-process,
  100 patients / 10 workers): see `docs/load-test.md` for measured p50/p95 —
  live Sarvam network latency is measured separately, not claimed here.
- **Accessibility:** skip-link, ARIA live regions, focus-visible outlines,
  reduced-motion, labelled controls, offline status announced politely.
- **Security headers:** CSP (`frame-ancestors 'none'`), X-Frame-Options DENY,
  nosniff, Referrer-Policy no-referrer, Permissions-Policy (mic self only),
  COOP same-origin, API `Cache-Control: no-store`.
- **Docker/CI:** non-root slim image, healthcheck, `.dockerignore`, compose
  read-only + cap-drop ALL + no-new-privileges + mem/pids limits; CI runs
  tests (py3.9/3.11/3.12), eval regression, 100-patient load test, Docker
  build + smoke check of security headers.
- **Offline queue sync:** intake saved to device `localStorage` when offline
  with a `client_id`; auto-syncs on reconnect via `POST /api/sync`,
  idempotent — resync dedupes, never double-tokens.
- **Audit export:** `GET /api/audit.csv` (ts, action, token, detail,
  is_override, override_reason, AI urgency, human decision).
- **Doctor override reason:** rejecting a high/critical AI suggestion
  requires a reason; stored in `human_decision`, audit detail prefixed
  `OVERRIDE:`, visible in audit CSV. No silent overrides.
- **Wait-time estimator** (`app/waittime.py`): ETA = patients ahead ×
  consult minutes by urgency ÷ doctors, critical = 0, shown as a range
  (±35%) with method in API (`eta_low_min`/`eta_high_min`/`method`).

## v8 — first-place addons (Hark, not submitted)

**Judge Mode `/judge` — try it yourself.** 3 scenarios (Kannada routine,
Hindi red-flag, elder refill) + your own mic (browser speech recognition,
text fallback). **10 live judge runs / IP / day** plus a **global daily budget** (`BVQ_JUDGE_GLOBAL_DAILY_LIMIT`, default 200; server logs `BUDGET ALERT` at 80%, hard-stops to recorded-live fallback at 100%; status in `/api/health` → `judge_budget`), enforced server-side
(`app/judge.py`, IST day; `BVQ_JUDGE_DAILY_LIMIT`). The Sarvam key never
leaves the server. Quota exhausted or a live call degrades →
**recorded-live fallback** (`evidence/live-run.jsonl`, LIVE rows only)
with an explicit banner — **never silent mock**. Until a real LIVE run
is recorded, the banner says recorded-live is unavailable and the run is
labelled MOCK, not live proof. Deploy: `render.yaml` (Docker, health
check `/api/health`, `SARVAM_API_KEY` via Render dashboard `sync: false`,
`BVQ_TRUST_PROXY=1` so quota sees the real client IP). Each judge run resets the demo queue to a clean stage.
Quota counter is in-memory: a redeploy resets it (only ever raises remaining quota).

**14 → 1, only after approve.** The red-flag patient arrives #14
first-come; AI suggests SEE NOW but the token does not move until staff
click Approve — then it animates 14 → 1. **Time-saved counter method:**
minutes saved = (first-come position − approved position) × **6-min
average consult**, replayed purely from audit `doctor_approve` rows
(`app/impact.py`, `GET /api/time-saved`). 14 → 1 = 13 × 6 = **78 min — SIMULATED REPLAY (seeded demo queue, assumed 6-min consult — not measured clinic time)**
vs a first-come queue. It measures queue-order time, not clinical
outcome; anyone can recompute it from `/api/audit`.

**Close the loop.** Doctor writes an instruction in English → Mayura
translates to the patient's language → Bulbul speaks it → bilingual
slip (EN + patient language). **Digit-check gate:** every digit in the
source (dose, days) must survive translation exactly (Devanagari/Kannada
digits normalised); any mismatch **blocks** the slip, speaks nothing,
and audits `close_loop_blocked_digit_mismatch` for staff to re-check.

**Elder kiosk `/kiosk`.** Giant 190px mic button, Kannada/Hindi/English
language tiles, **24px body / 28px controls**, spoken token confirmation.

**Demo:** SMS scene **cut** (simulated SMS remains labelled in API/docs
only). Demo now shows Judge Mode, 14 → 1 after approve, and the
digit-checked close loop. Synthetic 97% figures remain **rule
regression tests only** — real-voice metrics still NOT MEASURED (top).

![Judge Mode preview](assets/screenshot-judge-v2.png)

## v11 — adversarial safety + evidence pack (not submitted)

Red-flag matching was substring-based: "benefits" tripped the seizure
phrase "fits" → critical, and "no chest pain" / "ede novu illa" /
"seene mein dard nahi hai" all raised critical. Fixed and locked by
`tests/test_v11_adversarial.py` (134 tests total):

- **Token-sequence matching + normalisation** (case, hyphens,
  punctuation, zero-width, curly apostrophes): "CHEST-PAIN!!" and
  "can’t breathe" flag; "benefits"/"border" do not.
- **Clause-scoped negation** EN / romanised KN-HI / native script:
  negated mentions are reported to staff (`negated_phrases`) but do not
  raise critical; a second real flag still does, and "chest pain nahi
  ruk raha" (not stopping) still does.
- **Patient phrasing variants:** "pain in my chest", "snakebite",
  "passed out", "want to die", "difficulty breathing".
- **Latency budget guard** (`app/latency.py`): per-stage target budgets
  on every queue entry (`latency_budget`); mock 0 ms grades
  `not_measured`, never "fast". Live numbers still come from live proof.
- **Evidence pack** (`scripts/evidence_pack.py` → `docs/evidence-pack.md`):
  submission readiness *derived* from repo artifacts with SHA-256
  hashes (`--verify` detects post-pack edits; `--strict` exits 1 while
  blockers remain). Current blockers, honestly: **live Sarvam proof,
  real-voice metrics, track lock** — exactly the Dec 25–26 work.

## v14 — benchmark harness + low-bandwidth mode (not submitted)

- **Benchmark** (`eval/benchmark.py`): Sarvam Saaras v4 vs Whisper-small
  on the same consenting `voices.csv` clips, same red-flag rule layer —
  WER/CER/red-flag recall/false-escalation/latency per language.
  `python3 eval/benchmark.py --dry` prints the plan (36 clips ready:
  12 en / 12 hi / 12 kn) with no network/model load. Without
  `SARVAM_API_KEY` and without a local `WHISPER_MODEL_PATH` model both
  engines are **NOT MEASURED** and no winner is claimed
  (`docs/benchmark-report.md`). Whisper never auto-downloads weights.
- **Low-bandwidth mode** (`app/lowband.py`, UI checkbox on `/family`,
  `POST /api/family/checkin {"lowband": true}`): text-only SMS summary
  strictly <160 chars (emergency keeps "call 112"), gzip payload size +
  transfer estimate at stated assumed 2G/3G rates, and an offline queue
  (dedupe by `client_id`, retry cap, dead letters, optional JSON
  persistence) that syncs on reconnect. SMS delivery still simulated.
