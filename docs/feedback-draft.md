# Sarvam product feedback — DRAFT (do not submit yet)

> **Status, 24 Dec 2026 (pre-kickoff): DRAFT ONLY — nothing sent.**
> Live Sarvam run is **NOT MEASURED yet** (`docs/live-proof.md` = MOCK,
> `docs/real-eval-report.md` = NOT MEASURED). Every finding below is a
> **placeholder to fill from a real live run on 25–29 Dec**. Delete any
> section that did not actually happen. **No invented bugs, no invented
> praise, no guessed latencies.**
> Purpose: the product-feedback item noted as **+10** in `SUBMISSION.md`.
> Specific + quantified + reproducible beats long + generic.

**Project:** BharatVoice — Call Family More (Amma daily voice check-in,
KN/HI/EN; clinic queue secondary at `/judge`)
**Builder:** Rahul S R, solo, MCA AI/ML, Bengaluru
**Models in code:** Saaras v4 STT · Mayura v1 translate · Sarvam-105B
intake suggestion · Bulbul v4 Flash TTS · Prism-style red-flag
probability = **mock rule today, live Prism TBD (not verified)**
**Feedback date / form:** [YYYY-MM-DD] / [form or channel name]
**Run evidence:** `evidence/live-run.jsonl` MODE=LIVE rows [n=__],
redacted; key never included.

---

## 0. Fill-first summary (paste into the form only when true)

- What we built: [1–2 lines, final track wording]
- Live calls made: Saaras [n] · Mayura [n] · Sarvam-105B [n] · Bulbul [n]
- Real voices measured: [n clips / n speakers / KN __ HI __ EN __]
- Headline result: WER KN [__] HI [__] EN [__]; latency median [__ ms],
  p90 [__ ms]; red-flag recall [__/ __]; false escalations [__/ __]
- Top 3 feedback items (ranked): 1. [__] 2. [__] 3. [__]
- One thing that worked better than expected: [only if observed: __]
- One thing that blocked us: [only if observed: __, or "nothing blocked"]

## 1. Finding template (copy per finding; one finding = one block)

```text
Product / model:        [Saaras v4 | Mayura v1 | Bulbul v4-flash | Sarvam-105B | docs/dashboard]
Severity:               [blocker | major | minor | praise | feature request]
Date/time (IST):        [YYYY-MM-DD HH:MM]
Input (no private data):[clip id e.g. kn_s2_02, language, noise yes/no,
                         duration s, scripted prompt text]
Expected:               [exact transcript / translation / behaviour]
Actual:                 [exact returned text / error, quoted]
Latency:                [__ ms, measured how: live-run JSONL row __]
Request/response id:    [if API returned one; never the API key]
Reproduced:             [__ / __ attempts; same input every time? Y/N]
Workaround we used:     [__ or "none"]
Ask:                    [specific fix / doc line / parameter, one sentence]
```

Severity guide: *blocker* = live chain cannot complete; *major* = wrong
meaning/escalation risk or repeated failure; *minor* = friction, unclear
docs, awkward default; *praise* = measured behaviour worth keeping.

## 2. Saaras v4 (speech-to-text) — test, then fill

Run: every consenting clip in `voices.csv` through `eval/real_eval.py`
live; keep failures (WER > 0.4) named, not hidden.

- [ ] Romanised KN/HI speech ("nanage jwara ide", "mujhe bukhar hai"):
  transcript returned in [native script / romanised / English / mixed]?
  Finding: [template block, or "no issue observed on n=__ clips"]
- [ ] Code-mixed speech (KN/HI + English words like "refill", "doctor"):
  words preserved? [__/__ clips correct; worst example: __]
- [ ] Negation ("ede novu illa", "seene mein dard nahi hai",
  "no chest pain"): negation word present in transcript? [__/ __]
  *(This matters: our red-flag rule reads the transcript; a dropped
  "illa/nahi/no" flips escalation. Report only what transcripts show.)*
- [ ] Elderly / soft / noisy voice (~30% noisy clips): WER clean [__]
  vs noisy [__]; failure clip ids: [__]
- [ ] Language identification on short clips (<3 s): correct [__/ __];
  confusion pairs observed: [e.g. KN→__ , or "none"]
- [ ] Confidence score, if returned: does low confidence predict high
  WER in our clips? [correlation / examples, or "not returned / not used"]
- [ ] Latency per clip: median [__ ms], p90 [__ ms], slowest [__ ms, id __]
- Feature ask (only if the above shows the need): [e.g. "return
  per-word confidence" / "romanised transcript option" — keep or delete]

## 3. Mayura v1 (translation) — test, then fill

Run: KN/HI check-in → English family summary; English reply → KN/HI
before Bulbul. Check meaning, negation, numbers/digits, tone.

- [ ] Family summary faithfulness: meaning preserved [__/ __];
  worst mistranslation quoted: input [__] → output [__]
- [ ] Negation preserved in translation ("no fever" stays "no fever"):
  [__/ __]; any flip: [quote or "none observed"]
- [ ] Digits/dates/times preserved (token, ETA, "tomorrow 9am"):
  [__/ __]; mismatch example: [__ or "none"]
- [ ] Colloquial / modern-colloquial mode on elderly speech: natural or
  formal? Example: [__]; mode used: [__]
- [ ] Romanised input to translate (typed KN/HI): accepted / garbled /
  error? [result + example]
- [ ] Latency: median [__ ms], p90 [__ ms]
- Feature ask (only if evidenced): [__]

## 4. Bulbul v4 Flash (text-to-speech) — test, then fill

Run: routine / watch / call-now / emergency replies in KN, HI, EN;
play to the family tester (see `docs/family-test-kit.md`).

- [ ] Speaker/voice chosen per language: KN [speaker __], HI [__],
  EN [__]; how chosen: [docs / trial]; any language with no suitable
  warm elderly-friendly voice: [__ or "none"]
- [ ] Intelligibility to parent tester: understood first listen
  [__/ __ replies]; words misheard: [__]
- [ ] Numbers spoken correctly (112, token, time): [__/ __]; example [__]
- [ ] Emergency reply tone: urgent but not frightening? Tester words:
  "[exact quote, with permission]" or [not tested]
- [ ] Latency to first audio / full clip: median [__ ms], p90 [__ ms];
  audio format/size returned: [__]
- [ ] Romanised KN/HI text input to TTS: pronounced correctly or needs
  native script? [result + example]
- Feature ask (only if evidenced): [e.g. slower pace option for elderly
  listeners — keep only if tester asked/struggled: __]

## 5. Sarvam-105B (intake suggestion) — test, then fill

Our design: LLM **suggests only**; deterministic red-flag rules + human
decide. Feedback must reflect that boundary.

- [ ] Structured output reliability: valid JSON/schema [__/ __ calls];
  malformed examples: [__ or "none"]
- [ ] Suggestion vs rule agreement: agree [__/ __]; disagreements where
  LLM was lower than red-flag floor: [n, examples] *(floor must win —
  did anything in the API make that hard? __)*
- [ ] Negated / ambiguous inputs ("no chest pain, just refill",
  "very sick"): suggestion sensible? [__/ __, worst example __]
- [ ] Latency: median [__ ms], p90 [__ ms]; timeouts: [n, handling __]
- [ ] Prompting notes that actually helped: [system prompt / temperature
  / examples — only what we really changed and measured: __]
- Feature ask (only if evidenced): [__]

## 6. Prism / red-flag probability — honest placeholder

Current state: **mock rule, live Prism TBD and not verified in this
repo** (`app/family.py`). Do not write feedback about a product we have
not called.

- [ ] 25 Dec: confirm from organisers/docs whether Prism is available
  to hackathon builders, exact model/endpoint name: [__]
- If used live: probability on routine [__], negated [__], red-flag
  [__], ambiguous [__] cases; calibration surprises: [__]
- If not available: feedback = "We needed a calibrated escalation
  probability for [use case]; we shipped a labelled mock rule instead.
  Access/docs for [__] would have helped." [keep only if true]

## 7. Docs, dashboard, API ergonomics — fill from real friction

- [ ] Time from signup/key to first successful live call: [__ min];
  where we got stuck: [exact step, or "no stuck point"]
- [ ] Error messages seen live: [quote each + whether it told us the fix]
- [ ] Rate limits / quota hit: [n times, limit shown?, retry guidance?]
- [ ] Credits: started [__], used [__] for [n calls]; cost visibility
  in dashboard: [clear / unclear because __]
- [ ] Model naming/version clarity (Saaras v4 vs Saarika, Bulbul v4
  Flash): confusion encountered: [__ or "none"]
- [ ] One doc page that saved us: [URL + why]; one missing example:
  [exact snippet we wished existed]

## 8. Prioritised asks (rank after live run; max 5)

1. [Ask] — evidence: [finding §__] — impact on builders like us: [__]
2. [Ask] — evidence: [__] — impact: [__]
3. [Ask] — evidence: [__] — impact: [__]
4. [Ask or delete] 5. [Ask or delete]

## 9. Pre-submit checklist (feedback itself)

- [ ] Every number traces to `evidence/live-run.jsonl` /
      `docs/real-eval-report.md` (MODE=LIVE only; MOCK never counted)
- [ ] No API key, no private audio, no family names/health details
- [ ] Each bug has input, expected, actual, reproduction count
- [ ] Praise is measured, not flattery; unused sections deleted
- [ ] Rahul has read and approved the final text before sending
