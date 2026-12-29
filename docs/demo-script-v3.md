# Demo script v3 — matches UI v2 (light clinic editorial)

Supersedes timing in `docs/demo-storyboard.md` (which had duplicate
timestamps + stale 20-runs quota). UI v2: ivory background, serif
headlines, teal/amber, compact queue chips, struck-through 14 → 1,
SIMULATED REPLAY chip. Screenshots: `assets/screenshot-judge-v2.png`,
`assets/screenshot-kiosk-v2.png` (seeded-data previews, labelled MOCK).

Rules: voiceover narration (not captions-only), disclaimer visible,
real voices only for patient clips (consent kit; AI voices labelled
SIMULATED and never counted as real), SMS scene cut, no fake
clinic/metrics, ≤3:00, 1080p, captions burned + voiceover.

| Time | Screen (UI v2) | Voiceover / action |
|---|---|---|
| 0:00 | Kiosk `/kiosk`: language tiles, giant mic, privacy line | "India's clinics don't need another app. They need a voice that understands Bharat. Not a diagnosis — staff always decide. No audio stored." |
| 0:15 | Real KN clip plays → token card | "He speaks Kannada. Saaras transcribes, Mayura gives staff English, AI suggests priority with reasons." |
| 0:40 | Judge Mode `/judge`: 3 scenario cards | "Try it yourself: three scenarios plus your mic. 10 live runs per IP per day, key server-side, quota falls back to recorded-live — never silent mock." |
| 0:55 | Queue chips, hero row awaiting staff → Approve click → 14 → 1 | "Arrives number fourteen first-come. AI suggests see now — nothing moves until staff approve. Then fourteen to one. Seventy-eight minutes, simulated replay, assumed six-minute consult — not measured clinic time." |
| 1:20 | Staff `/staff`: suggestion vs Approve/Reject, audit | "Staff see the suggestion, the reasons, the audit. Human decision logged separately from AI." |
| 1:40 | Close-loop bilingual slip | "Doctor instruction, Mayura translates, Bulbul speaks it. Digits checked — a mismatch blocks the slip." |
| 2:00 | TV `/tv` now-serving token | "Waiting-room TV updates in big type. No shouting names." |
| 2:10 | Results table (`docs/results-table-template.md`, filled) | "Measured on <clips> real clips, speakers:<n>. WER <x>, red-flag recall <y>. This clip failed — here is the honest limit." Pilot 36/1 wording if only builder voice. |
| 2:35 | Judge URL + track name + close | "Saaras hears, Sarvam-105B suggests, Mayura translates, staff decide, Bulbul speaks. BharatVoice Queue." |

Shot list: kiosk close-up, Approve click (hold 1s on 14→1), TV wide,
phone playing real clip, results table full-screen 5s.
Upload per Discord rules 25 Dec; link in SUBMISSION.md. Demo account:
rahulsr8742 (not SRQHD).
