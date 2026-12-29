# Discord prior-work disclosure — DRAFT (do not post yet)

> **Status, 24 Dec 2026: draft only, posted nowhere.**
> Post only at/after kickoff (25 Dec), in the channel organisers
> specify for disclosures/intros: [channel __]. Verify every bracket
> against the repo that morning (test count, clip count, repo URL) —
> numbers below are placeholders, not claims. Purpose: declare the
> pre-kickoff prototype before anyone has to ask, and confirm what
> counts as during-event work.

## Short version (intro channel)

> Hi, I'm Rahul S R (solo, MCA AI/ML, Bengaluru), building
> **BharatVoice — Call Family More**: Amma's daily voice check-in in
> Kannada/Hindi/English — Saaras hears, Mayura writes the family
> summary, Bulbul replies, red-flag/missed-check-in alerts family.
> Clinic queue is secondary. **Prior-work disclosure:** I built a
> prototype before kickoff (family UI, clinic queue, safety rules,
> tests, mock mode). During the event I'll do the live Sarvam run,
> real-voice metrics, 3-day family test, doctor review, demo video
> and product feedback, with daily commits/posts. Nothing submitted
> yet; mock/simulated parts are labelled in the repo. Organisers,
> please confirm this split is acceptable. Repo: [public URL]

## Long version (if organisers want detail / a disclosure thread)

> **Prior-work disclosure — BharatVoice, Rahul S R (solo)**
>
> **Existed before 25 Dec kickoff (pre-kickoff prototype):**
> - `/family` check-in flow (routine/watch/call-now/emergency),
>   consent-gated family summary, missed-check-in escalation
> - Clinic queue secondary feature (`/judge`, kiosk/staff/TV screens)
> - Sarvam client code for Saaras v4, Mayura v1, Sarvam-105B intake
>   suggestion, Bulbul v4 Flash — with **mock fallback**; red-flag
>   probability is a **deterministic mock rule** (live Prism TBD)
> - Safety rules: red-flag floor, negation handling KN/HI/EN,
>   escalate-on-doubt; not a diagnosis, humans decide
> - Tests: [verify count __] passing; synthetic-data rule-regression
>   reports (labelled **not accuracy**)
> - Solo pilot voice clips on disk: [verify n clips / n speakers __],
>   **not yet live-measured**; simulated-voice demo cut, labelled
> - SMS/family delivery: **simulated**, no gateway, nothing sent
>
> **Not done yet — this is my during-event work (25–29 Dec):**
> - [ ] Track lock + README in track words (25 Dec)
> - [ ] MODE=LIVE Sarvam chain proof (`evidence/live-run.jsonl`)
> - [ ] Real-voice metrics: WER/CER, red-flag recall, latency,
>       failures published (`docs/real-eval-report.md`)
> - [ ] 3-day parent family test with consent + observer log
> - [ ] Doctor red-flag review (feedback only, quote with permission)
> - [ ] Real-voice demo video ≤3 min; daily commits + posts
> - [ ] Sarvam product feedback from live findings
> - [ ] Submit by 29 Dec 18:00 IST if quality gate passes
>
> **Questions for organisers:**
> 1. Is a disclosed pre-kickoff prototype with during-event proof
>    work acceptable, or should any part be rebuilt/removed?
> 2. Should the pre-kickoff state be tagged in the public repo
>    (planned tag: [v6-pre-kickoff — confirm name]) so the delta is
>    auditable?
> 3. Exact submission close time + where product feedback goes: [__]
>
> Repo: [public URL] · Judges path: `JUDGES.md` in repo.
> Happy to adjust scope to the rules — please point me to the rule
> if I've missed one. Thanks @SarvamAI @SarvamForDevs

## Pre-post verification (25 Dec morning)
- [ ] Public repo URL works logged-out; no API key/private audio in it
- [ ] Test count re-run and bracket updated: [n __]
- [ ] Voice clip/speaker count re-checked in `voices.csv`: [__/__]
- [ ] Track name spelling matches official list: [__]
- [ ] Channel is the right one; no duplicate intro already posted
- [ ] Rahul approved final text; post URL logged in
      `docs/leaderboard-checklist.md`

## If organisers say prior work must be rebuilt/removed
Comply first, argue never: note the exact instruction [quote/link __],
scope the rebuild to the allowed delta, update README disclosure and
the daily plan the same day. Do not quietly keep disallowed work.
