# Evidence pack

## UI v2 screenshots (2026-12-24, seeded-data previews, labelled MOCK)
- `screenshot-judge-v2.png` — Judge Mode, light clinic editorial UI,
  14 → 1 + SIMULATED REPLAY chip (copy of `assets/screenshot-judge-v2.png`)
- `screenshot-kiosk-v2.png` — elder kiosk, language tiles + giant mic
  (copy of `assets/screenshot-kiosk-v2.png`)
- Previews rendered from seeded demo data, not live captures; live
  recording still pending Dec 25–27. Demo script matching this UI:
  `docs/demo-script-v3.md`.

## Lighthouse status
Prep only (`lighthouse-prep.md`): **NOT RUN YET**, no score claimed
until run on deployed URL after Dec 25 deploy.

## Load spec + result (mock, in-process — no Sarvam network)
- Spec: 100 patients, 10 concurrent workers, mixed KN/HI/EN intake
  (triage + queue + persist), then queue read + duplicate-sync dedupe.
  Reproduce: `python3 scripts/load_test.py` → `docs/load-test.json`.
- Pass bar: queue_len=100, dedupe_ok=true, intake p90 < 250 ms,
  queue read < 50 ms. Live Sarvam latency is measured separately
  (live proof) and is **not** claimed here.
- Latest run (2026-12-24): p50 0.6 ms ·
  **p90 15.45 ms** · p95 54.97 ms ·
  max 60.03 ms · queue read 0.81 ms ·
  dedupe_ok=true · critical=20

## Key grep (no secrets in repo) — run 2026-12-24
```
$ grep -RInE "sk_[A-Za-z0-9]|api[-_]?key[[:space:]]*=[[:space:]]*['\"][A-Za-z0-9]" \
    --exclude-dir=__pycache__ --exclude-dir=tests \
    --exclude='*.mp4' --exclude='*.png' .
(no output)  grep exit=1   # clean: zero matches
```
Key lives only in `SARVAM_API_KEY` env (`.env` gitignored,
`.env.example` placeholder). Re-run before every push.

## Honesty labels
- 78 min (14→1) = **SIMULATED REPLAY** (seeded queue, assumed
  6-min consult), not measured clinic time — labelled in README,
  Judge UI, demo script/storyboard and `/api/time-saved` (`label`,
  `simulated: true`).
- Real-voice metrics: NOT MEASURED YET (see README top).
- Demo only: do not share real medical details; **no audio stored**
  (in-memory transcription, then discarded).
- Feature freeze from 29 Dec 12:00 IST (bug fixes/docs/evidence only).
