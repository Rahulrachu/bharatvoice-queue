# Demo storyboard v4 — Call Family More (3:00, DRAFT timing)

Supersedes the clinic-queue storyboard timing (duplicate/out-of-order
timestamps) and matches `docs/demo-script-v4-family.md` cue-for-cue.
Clinic queue is now a secondary feature (`/judge`); its 14 → 1 moment
stays labelled **simulated replay** (seeded demo queue, assumed 6-min
consult — not measured clinic time) wherever it is shown.

**Status: DRAFT.** Real Amma/family voice clips (with consent) are
pending, so timings below are the edit plan, not a recorded cut.
Re-time every cue to the actual voiceover/clips before burning in
captions. Draft subtitles: `assets/demo-v4-en.srt`,
`assets/demo-v4-kn.srt`, `assets/demo-v4-hi.srt` (cue 1 in each file is
labelled draft / real family voices pending).
Assets: `assets/screenshot-family-v2.png` (seeded MOCK preview),
`assets/demo-v4-thumbnail.png` (1280×720),
`assets/demo-v4-poster.png` (1920×1080) — regenerate all three with
`python3 scripts/make_demo_v4_assets.py`. The older
`scripts/make_demo.py` / `assets/demo.mp4` / `assets/demo-poster.png` /
`assets/demo-thumbnail-14to1.png` are the clinic-queue cut with
simulated TTS voices; do not present them as the v4 family demo.

Rules: voiceover narration (not captions-only), disclaimer visible in
every scene, real voices only for Amma clips (consent kit), any AI/
synthetic voice labelled SIMULATED on screen and never counted as real,
delivery labelled simulated (no SMS/WhatsApp is sent), red-flag
probability labelled mock rule until a live run is measured, no fake
family/clinic/metrics, ≤3:00, 1080p, captions burned + voiceover.

| Start–end | Dur | Screen | Voiceover / action | On-screen label |
|---|---|---|---|---|
| 0:00–0:20 | 20s | `/family` hero: "Amma speaks. Family hears." | "New Year resolution: call family more. But Amma speaks Kannada, family reads English, and busy days win." | Track: Call Family More · Not medical advice |
| 0:20–0:55 | 35s | Amma routine KN clip → transcript → family summary → Bulbul reply; streak day 6 | "Amma's routine check-in in Kannada. Saaras hears, Mayura makes the summary for family, Bulbul replies in Kannada." | Real voice (consented) once recorded; until then DRAFT / seeded demo |
| 0:55–1:20 | 25s | Family summary card: English summary + original, consent checkbox | "Family sees the English summary plus the original. Consent first. Delivery is simulated in this demo." | Delivery: simulated — nothing sent |
| 1:20–1:45 | 25s | Red-flag scenario: probability jumps, EMERGENCY card | "Red-flag scenario: the probability jumps, escalation is emergency — call 112, family alerted. Not medical advice." | Acted scenario · mock rule, not measured · 112 |
| 1:45–2:05 | 20s | Negated scenario: "No chest pain…" stays routine | "'No chest pain' is not an emergency — negation is handled in Kannada, Hindi and English." | Negated, not counted |
| 2:05–2:25 | 20s | Missed check-in: 40h → CALL NOW | "No check-in for 40 hours also alerts the family." | Simulated — nothing sent in demo |
| 2:25–2:45 | 20s | Results table (`docs/results-table-template.md`, filled) + 1 honest failure clip | "Measured on real clips, speakers: n — fill only after the live run. The honest failure is shown too." | NOT MEASURED until live run; never invent n/WER/latency |
| 2:45–3:00 | 15s | Close: poster frame + track name | "Amma speaks. Family hears. Every day. BharatVoice — Call Family More." | BharatVoice · Sarvam AI |

Total: 180s (3:00). Cue boundaries are identical in the three draft
SRT files; keep them in sync when re-timing.

Shot list: `/family` hero, phone playing the real KN clip beside the
family summary card, consent toggle, EMERGENCY card hold (2s), negated
card, missed-check-in card, results table full-screen (5s), poster
close. Export 1080p; thumbnail `assets/demo-v4-thumbnail.png`.
Upload unlisted/public per Discord submission rules; link in
SUBMISSION.md. Demo account: rahulsr8742 (not SRQHD).

Before the final cut (gates, in order):
1. Record consented real Amma/family clips; replace seeded scenario
   audio — never label synthetic/TTS audio as a real voice.
2. Run the live Sarvam pipeline on those clips; fill speakers:n and
   WER/latency from that run only, or keep "NOT MEASURED" on screen.
3. Re-time voiceover, storyboard and all three SRTs together; remove
   the DRAFT label only from the final, re-timed subtitle files.
4. Regenerate screenshot/thumbnail/poster if the UI or wording changed
   (`python3 scripts/make_demo_v4_assets.py`) and re-check every label.
