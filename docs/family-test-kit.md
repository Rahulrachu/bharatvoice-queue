# Family test kit — 3-day parent check-in test

> **Status, 24 Dec 2026: kit only. No family test has happened yet.**
> Do not claim one in README/demo/posts until the logs below are filled
> by a real parent tester who consented. Delivery in the demo is
> **simulated** (no SMS/WhatsApp sent) — say so to the tester and in
> every write-up. **Not medical advice; emergencies = family / 112.**

**Goal:** can a parent do a daily voice check-in in Kannada/Hindi/
English, understand Bulbul's reply, and does the family summary make
sense — 3 days in a row, with as little help as possible?
**Suggested days:** Sat 26, Sun 27, Mon 28 Dec 2026 (report 29 Dec).
Actual: Day 1 [__] · Day 2 [__] · Day 3 [__], ~5–10 min/day.
**Tester:** [relationship only, e.g. "builder's mother" — no name in
public docs] · Language: [KN/HI/EN] · Phone/device: [__]
**Observer:** Rahul (helps only when stuck; every help is logged).

## 1. Consent — read aloud, in the tester's language, before Day 1

English (translate faithfully; KN/HI lines below are aids, check them
with the tester):

> "I am testing BharatVoice for a Sarvam hackathon. For 3 days, once a
> day, you speak a short check-in, like 'I ate, I walked, I am fine.'
> The app turns it into a summary for family and speaks a reply back.
> It is **not a doctor and gives no medical advice**. If you ever feel
> very unwell, call family or 112 — do not use this app.
> In this test, **no message is really sent** to anyone; sending is
> simulated on this screen. You can stop any day, skip any question,
> and ask me to delete your recordings and notes at any time.
> Is it okay to (a) record your voice for testing, (b) show the summary
> text in my hackathon demo/report without your name, (c) quote your
> exact words about the app without your name? You can say yes to some
> and no to others."

- Kannada aid: "ಇದು ವೈದ್ಯಕೀಯ ಸಲಹೆಯಲ್ಲ. ತುಂಬಾ ಅಸ್ವಸ್ಥ ಅನಿಸಿದರೆ ಕುಟುಂಬ /
  112 ಕರೆ ಮಾಡಿ. ನೀವು ಯಾವಾಗ ಬೇಕಾದರೂ ನಿಲ್ಲಿಸಬಹುದು."
  *(Not medical advice. If very unwell, call family/112. Stop anytime.)*
- Hindi aid: "यह चिकित्सा सलाह नहीं है। बहुत अस्वस्थ लगे तो परिवार /
  112 कॉल करें। आप कभी भी रोक सकते/सकती हैं।"
  *(Not medical advice. If very unwell, call family/112. Stop anytime.)*

Consent record (initials + date, keep private, never commit):
- [ ] (a) Record voice for testing: Y / N — initials [__] date [__]
- [ ] (b) Show anonymised summary in demo/report: Y / N
- [ ] (c) Quote exact words anonymously: Y / N
- [ ] Understands: simulated delivery, not medical, can withdraw/delete
- Withdrawal/deletion request received: [none / date __, deleted __]

Separate consent = separate yes. No consent to share ⇒ the app must
show **no family summary** (that is itself a test case, Day 2).

## 2. Daily script (same core each day so days are comparable)

Setup each day: open `/family`, mode badge visible [MOCK/LIVE __],
quiet room Day 1; normal home noise Day 2 or 3 (label it: [__]).

1. **Routine check-in (real, tester's own words).** Prompt only:
   "Tell it how your day is — food, walk, sleep, mood." No script.
   Log: transcript correct? summary fair? reply understood?
2. **One acted scenario (labelled acted, tester chooses comfort):**
   - Day 1: tired day — "a little tired today, no fever" (own language)
   - Day 2: negated — "no chest pain, just need medicine reminder"
     *(must NOT escalate to emergency; if it does, log as failure)*
   - Day 3: missed check-in — observer shows 40h missed-check-in alert;
     ask "if family got this, would that worry/help?" *(simulated)*
   - Optional, only if tester is fully comfortable: acted red-flag
     line ("chest pain, breathing difficulty") to see emergency screen.
     Say clearly before/after: "this is acting, not real." Skip freely.
3. **Teach-back (30 seconds):** "In your words, what did the app do?
   Who would see your summary? What would you do if you felt very
   unwell?" Correct any "the app will call a doctor" misunderstanding
   on the spot and log it — that misunderstanding is a finding.
4. **One closing question/day:** Day 1 "What was confusing?" ·
   Day 2 "Would you do this daily without me here? Why?" ·
   Day 3 "Should family really get this every day? What should change?"

Stop rules: tester tired/upset/confused by acted scenario ⇒ stop that
scenario immediately; any real symptom mentioned ⇒ stop test, family/
112 first, test never continues over a real health concern.

## 3. Observer log (fill during, not from memory)

| Measure | Day 1 [date] | Day 2 [date] | Day 3 [date] |
|---|---|---|---|
| Completed check-in unaided? (Y / helped: how) | | | |
| Time to complete (mm:ss) | | | |
| Transcript correct? (exact errors quoted) | | | |
| Family summary fair + understood? | | | |
| Bulbul reply understood first listen? | | | |
| Escalation level shown (routine/watch/call/emergency) | | | |
| Escalation correct for scenario? | | | |
| Helps given by observer (count + what) | | | |
| Confusion / friction (exact moment) | | | |
| Tester's exact words (quote only if consent c=Y) | | | |
| Mode: MOCK or LIVE; noise: quiet/home | | | |

## 4. 3-day summary (write 28 Dec, only from the log)

- Completed: [__/3 days]; unaided by Day 3: [Y/N]
- Biggest friction: [__] → fix made / not made: [__]
- Transcript/summary/reply failures: [n + examples, or "none in 3 days
  with 1 tester" — never generalise to "elderly users"]
- Would tester continue daily? "[exact quote]" (consent c) or [no quote]
- Honest label for README/demo: "3-day test, 1 parent tester,
  [language], [MOCK/LIVE], delivery simulated" — nothing stronger.

## 5. Privacy checklist
- [ ] Audio kept private (`voices/` gitignored), never committed/posted
- [ ] No name, phone, address, or real health detail in any public doc
- [ ] Acted scenarios labelled acted everywhere they appear
- [ ] Deletion offered again at Day 3 close; answer logged: [__]
