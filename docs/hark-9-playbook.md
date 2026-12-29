# Hark 9/10 playbook — BharatVoice Queue (Sarvam Year-End)

**Gate: do not submit until Hark scores ≥9/10 on the actual repo + video.**
Kickoff 25 Dec 2026 · submit target **29 Dec 18:00 IST** (not 30 Dec).

## Score path (Hark, 24 Dec)
v3 plan 5/10 → v4 6.5/10 → v5 7/10. Caps: real voices (~7.5),
live-mode proof (~7.5), demo video (~8). Path: real voices + live
≈8.3, +demo ≈8.8, +track lock + daily commits/posts ≈9.0–9.2,
+clinic reaction ≈9.5.

## Done today (24 Dec, pre-kickoff)
- [x] 4 Sarvam products real code: Saaras v4 STT, Sarvam-105B intake
      (suggests only), Mayura translate, Bulbul v4 Flash TTS
- [x] Kiosk / staff / TV screens, AI-vs-human audit, simulated SMS labelled
- [x] Safety: red-flag floor, escalate-on-doubt, not-a-diagnosis disclaimer
- [x] Honest metrics: synthetic 97% = rule regression only, real = NOT MEASURED
- [x] `eval/real_eval.py` — WER/CER/lang/red-flag recall/false-escalation/
      latency median+p90/translation F1/failures, consent-gated manifest
- [x] `scripts/live_run.py` — MODE=LIVE evidence JSONL, redacted, key hidden
- [x] LIVE/MOCK badge in UI + `/api/health` `mode_badge`
- [x] Failure cases `app/failures.py`: bad key, timeout, rate limit,
      low-confidence repeat max 2 → staff, unsupported Tamil → staff
- [x] Recording kit: 12 prompts × KN/HI/EN, 108 clips / 9 speakers, consent
- [x] Demo video (simulated voices labelled) + storyboard for real-voice cut
- [x] `.env.example`, gitignore private audio/voices, key grep clean

## Pending — real voices only (cannot fake)
- [ ] Record 108 consenting clips (9 speakers × 12 prompts, KN/HI/EN, ~30% noise)
- [ ] Run `eval/real_eval.py --manifest voices.csv` with live key → publish numbers
- [ ] Run `scripts/live_run.py` with live key → MODE=LIVE evidence in repo
- [ ] 25 Dec: lock track on Discord, rewrite README opening in track words
- [ ] 25–29 Dec: daily commits + posts tagging @SarvamAI/@SarvamForDevs, update form
- [ ] Real-voice demo cut (2–3 min, voiceover), clinic/pharmacy reaction quote
- [ ] Hark re-check on repo + video → submit 29 Dec 18:00 only if ≥9/10

## Rules
Every Sarvam call in real code (repo scanned). No fake metrics/quotes.
Patient audio private, never committed. AI suggests, staff decide.
Pre-kickoff prototype tagged honestly; during-event work is the delta.
