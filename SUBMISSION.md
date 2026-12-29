# Sarvam Year-End Hackathon — Submission

## Title
**BharatVoice — Call Family More**

> Track: **Call Family More**. There is no health/clinic track; the clinic
> queue built earlier is a secondary feature at `/judge`, not the entry.

## Tagline
**Amma speaks. Family hears. Every day.**

## One-liner
A daily voice check-in for parents in Kannada, Hindi or English: Sarvam
hears the parent, translates a consent-gated summary for family, escalates
a red flag or a missed check-in, and replies warmly in the parent's own
language.

## Problem
Parents speak Kannada or Hindi at home, but family updates and reminder
apps are English-first, so daily check-ins get missed. When something is
wrong, family often hears about it late. A missed day should itself be a
signal, not silence.

## Solution
1. **Parent speaks** (or types) a daily check-in in Kannada / Hindi /
   English, native or romanised.
2. **Saaras v4** transcribes the voice.
3. **Mayura v1** translates it into a short English summary for family —
   shared only with the parent's consent. No consent, no summary.
4. **Red-flag check** (explainable rules today, labelled mock; negation
   handled — "no chest pain" is not an emergency) sets the level:
   routine / watch / call now / emergency 112. A missed check-in also
   escalates to family.
5. **Bulbul** replies to the parent in their own language.

Family UI at `/family`, API `POST /api/family/checkin` and
`GET /api/family/missed`. Zero-dependency Python + single-page UI; demo
mode works with no key, live mode uses real Sarvam APIs. **Not medical
advice** — family and 112 decide, the app only surfaces the signal early.

## Sarvam models used
| Model | Role |
|---|---|
| **Saaras v4** (`saaras:v4`) | Speech-to-text for the parent's check-in |
| **Mayura v1** (`mayura:v1`) | Translation KN/HI → EN family summary, modern-colloquial mode |
| **Bulbul v4-flash** (`bulbul:v4-flash`) | Spoken reply in the parent's language |
| **Sarvam-105B** | Intake suggestion only; red-flag rules override it |

Chained in one visible pipeline: **voice in → understanding → family
decision → voice out.** Mayura EN→HI/KN and Bulbul Hindi TTS were
live-tested on 25 Dec; Saaras STT is wired but not yet live-tested.

## Why it fits the track
- **Built for Call Family More, not relabelled:** consent gate, missed-day
  escalation and a reply in Amma's language are the product, not extras.
- **Real Sarvam chain, not a wrapper:** STT + translate + TTS each do
  essential work; remove Sarvam and the check-in breaks.
- **Trustworthy AI:** explainable escalation reasons, consent before
  sharing, honest simulated labels, graceful mock fallback.
- **Ships anywhere:** zero dependencies, runs on a family laptop or phone
  browser, demo never crashes.

## 2-minute demo script
- **0:00** — "Amma speaks Kannada. The family app speaks English. BharatVoice
  closes that gap every day." Open `/family`.
- **0:20** — Amma routine check-in (Kannada): routine level, English family
  summary, streak shown.
- **0:45** — Amma red flag: emergency level, call 112 + family alert.
- **1:05** — Negated English, "no chest pain": correctly NOT an emergency.
- **1:20** — Missed check-in (40h): family alert fires. Consent off: no
  family summary is shared.
- **1:40** — Bulbul reply spoken back in the parent's language.
- **1:55** — Close: "Saaras hears, Mayura translates, consent protects,
  family decides, Bulbul replies. Amma speaks. Family hears. Every day."

## Run it
```bash
python3 server.py                          # demo mode -> http://localhost:8765/family
export SARVAM_API_KEY=...; python3 server.py   # live Sarvam mode
```

## Built by
Rahul S R — MCA AI/ML, Jain University, Bengaluru. Solo entry.

## Engineering proof
- **Modular backend** (`app/` package): family check-in service, red-flag
  rules, language detection, Sarvam client, SQLite storage, security roles
  + rate limiting, structured JSON logging. Thin HTTP layer in `server.py`.
- **134 automated tests** (unit + HTTP API end-to-end + adversarial
  safety: negation in EN/KN/HI, substring traps like "benefits"→"fits",
  latency-budget honesty, evidence-pack derivation), zero dependencies.
  Re-verified 27 Dec 2026: 134 ran, OK.
- **Evidence pack** (`docs/evidence-pack.md`): readiness derived from
  artifacts with hashes; blockers computed, not asserted.
- **Real-voice metrics: NOT MEASURED YET.** 36 clips / 1 speaker (builder's
  own voice, consented) recorded and split; live eval not run. Synthetic
  rows are rule regression tests only, **not** accuracy — discount
  accordingly. No fake voices, no fake family test claimed.
- **Docker + compose + CI** (Python 3.9/3.11/3.12, eval regression gate),
  OpenAPI spec, architecture doc with scaling path.
- **Screenshot:** `assets/screenshot-family-v2.png` (seeded preview, MOCK).

## Safety / honesty
Not medical advice and not a diagnosis; the app surfaces a signal, family
and 112 decide. Family delivery is SIMULATED (no gateway). Red-flag
probability is a labelled mock rule today, not a measured model. The
prototype was built before the 25 Dec kickoff and is disclosed as such in
the README; during-event work is the track reframe, live Sarvam tests,
real-voice clips and this submission pack.

## Submission status (29 Dec 2026 — final, approved below Hark gate)
- **Checkpoint 2 (due 26 Dec 11:59pm IST): not sent** — answers and a 15s
  labelled clip were ready, but no send was recorded before the deadline.
- **Final:** submit by 29 Dec 23:59 IST (organiser email 29 Dec). Repo: https://github.com/Rahulrachu/bharatvoice-queue
  Demo: `assets/demo-call-family-more.mp4` (2:25, voiceover, demo-mode labelled).
- **Gate:** Hark last scored quality 7.4/10, win chance about 1.3/10 now
  with a realistic ceiling near 6.5/10 solo; Hark is at its monthly limit
  until 10 Jan, so the 9/10 gate cannot be rechecked before the deadline.
  Rahul explicitly approved below-bar submission on 29 Dec 2026.
- **Honest limits remain:** real-voice eval not measured, Saaras not live-tested.
