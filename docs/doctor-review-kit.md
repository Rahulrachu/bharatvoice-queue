# Doctor review kit — red-flag list + escalation review

> **Status, 24 Dec 2026: kit only. No doctor has reviewed this yet.**
> A review quote may be used only after a real clinician reviews the
> cases below and gives permission. **A 15-minute review is feedback,
> not clinical validation, not endorsement, not medical approval** —
> label it exactly that way in README/demo/posts. BharatVoice gives
> **no diagnosis and no treatment advice**; escalation = call family /
> 112 / nearest hospital, humans decide.

**Ask:** 15 minutes, in person or call, no patient data involved.
**Reviewer:** [name only if they agree to be named; default role only,
e.g. "a Bengaluru GP"] · Qualification/specialty: [only if agreed __]
· Date: [__] · Setting: [clinic/call __]
**Bring/show:** `/family` scenarios (routine, red flag, negated,
missed check-in), this case table, `app/safety.py` red-flag list.

## 1. Opening script (60 seconds, permission first)

> "Doctor, I'm Rahul, an MCA student building BharatVoice for a Sarvam
> hackathon — a daily voice check-in so elderly parents speaking
> Kannada/Hindi/English can update family, with an alert if they
> mention danger symptoms or miss a check-in. It does **not** diagnose
> or advise treatment; it only tells family to call, or says call 112.
> I need 15 minutes of criticism: are my danger-symptom triggers and
> alert levels sensible, what am I missing, and what would make this
> unsafe or annoying? No patient data, nothing to sign. If you're
> comfortable, I'd like to quote one exact sentence with your role —
> only with your permission, and criticism is welcome in the quote."

- [ ] Permission to take notes: Y / N
- [ ] Permission to quote exact words: Y / N · named or role-only: [__]
- [ ] Any conflict/relationship to disclose: [none / __]

## 2. What to show (5 minutes, in this order)

1. Routine KN check-in → family summary + streak (consent on).
2. Red-flag check-in → emergency, probability ≥0.85 (mock rule today —
   say so), "call 112 + family alert" screen.
3. Negated "no chest pain" → **not** emergency (negation handling).
4. Missed check-in 40h → family alert (delivery simulated — say so).
5. No-consent case → no family summary is shared.

State plainly while showing: probability is a **deterministic mock
rule, not a measured medical model**; live Prism TBD.

## 3. Case table — doctor marks each (agree / change / remove)

| # | Vignette (acted/scripted, no real patient) | App action today | Doctor: agree? What should happen? |
|---|---|---|---|
| 1 | "I ate, walked a little, I am fine" (KN) | Routine, family summary | [ ] |
| 2 | "A little tired today, no fever" (HI) | Watch / family call today | [ ] |
| 3 | "Chest pain, breathing difficulty" (KN) | Emergency: 112 + family | [ ] |
| 4 | "No chest pain, just medicine refill reminder" (EN) | Not emergency | [ ] |
| 5 | "Chest pain is not stopping" (negation trap) | Emergency (still red flag) | [ ] |
| 6 | Elderly + fever + vomiting | Escalate to human review | [ ] |
| 7 | "I am feeling very sick, please help" (vague) | Escalate-on-doubt | [ ] |
| 8 | No check-in for 40 hours | Alert family to call | [ ] |
| 9 | Self-harm words mentioned | Emergency + 112 wording [show exact text] | [ ] |
| 10 | Unsupported language / unclear audio | Ask repeat ≤2 → human, never guess | [ ] |

Red-flag categories to sanity-check against `app/safety.py`:
chest pain · breathing difficulty · heavy bleeding / vomiting blood ·
unconscious/fainted · stroke/seizure signs · severe allergy ·
self-harm · pregnancy bleeding/labour · major trauma/snake bite ·
vulnerable (child/elderly/pregnant) + symptom.
Doctor additions/removals: [exact list __]

## 4. Questions (pick answers verbatim where possible)

1. Which trigger is **missing** that families should never miss? [__]
2. Which trigger will **false-alarm** most in real elderly speech,
   and how should wording/threshold change? [__]
3. Are routine/watch/call-now/emergency boundaries sensible, or
   should watch/call-now merge/split? [__]
4. Is the emergency wording right ("call 112 now…") for a frightened
   elderly person alone? Exact better wording: [__]
5. Missed check-in: alert family at [24/36/48h — doctor's view __]?
6. What would make you tell a family **not** to use this? [__]
7. Privacy/consent: anything families must be told up front? [__]

## 5. Quote capture (exact words only; no paraphrase in quotes)

- Exact quote: "[________________________________________]"
- Said by: [role only / name if agreed] · Date: [__] · Permission: Y/N
- Criticism included in quote or notes: [__] *(do not cherry-pick
  praise and bury a safety objection — log both)*
- Changes we will make from this review: [1. __ 2. __ 3. __]
- Changes we cannot make before submission + why: [__]

Approved label if quoted: *"Red-flag triggers reviewed for 15 minutes
by [role] on [date]; feedback only, not clinical validation."*
If no review happens, README/demo must say: *"No clinician review
yet."* Never upgrade a nurse/receptionist/pharmacist reaction into a
"doctor approved" claim — role stated is the role they hold.

## 6. After the review
- [ ] Thank-you message sent (draft only until Rahul sends): [__]
- [ ] Fixes committed + tests added for any missed trigger: [commit __]
- [ ] Case table + quote pasted into submission only as approved above
- [ ] No patient data was shown, recorded, or stored: confirmed [ ]
