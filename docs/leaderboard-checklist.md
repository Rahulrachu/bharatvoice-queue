# Leaderboard checklist — 100 pts plan, 25–29 Dec 2026

> **Status, 24 Dec 2026 (pre-kickoff): planning doc only. Nothing
> posted, nothing submitted.**
> **Honesty note:** no official 100-point rubric is in this repo. The
> only sourced points item is **product feedback (+10)** in
> `SUBMISSION.md`. The other weights below are **internal planning
> allocations** so no day is wasted — replace them with the official
> rubric at kickoff (25 Dec) and re-total before trusting any number.
> A box is ticked only when its proof artifact exists. MOCK ≠ LIVE,
> simulated ≠ sent, scripted ≠ real family/doctor test.

**Gate that overrides points:** submit target **29 Dec 18:00 IST**,
only if Hark re-scores repo + video **≥9/10** (`docs/hark-9-playbook.md`).
Feature freeze **29 Dec 12:00 IST** (bug fixes/docs/evidence only).
Event window per repo docs: kickoff 25 Dec, submissions close 30 Dec —
confirm exact close time on Discord 25 Dec: [confirmed: __ IST].

## 100-point internal allocation (replace with official rubric)

| # | Bucket | Pts | Proof artifact (no artifact = 0) |
|---|---|---:|---|
| 1 | Working product, Sarvam depth (Saaras+Mayura+105B+Bulbul in one chain; family primary, clinic secondary) | 25 | Live chain run + `/family` + `/judge` reachable |
| 2 | Real evidence (live proof, real voices, family test, doctor review) | 20 | `evidence/live-run.jsonl` MODE=LIVE; `docs/real-eval-report.md`; family/doctor logs |
| 3 | Demo video + 60-second judges path | 15 | Real-voice demo URL ≤3 min; `JUDGES.md` accurate |
| 4 | Daily commits 25–29 Dec (2/day × 5) | 10 | Public repo history, one meaningful commit/day minimum |
| 5 | Daily posts + Discord updates 25–29 Dec (2/day × 5) | 10 | Post URLs logged below, tags @SarvamAI @SarvamForDevs |
| 6 | Sarvam product feedback (+10, sourced) | 10 | `docs/feedback-draft.md` filled from live run + sent receipt [__] |
| 7 | Submission completeness + honesty (README, metrics, limits, prior-work disclosure) | 10 | `SUBMISSION.md` final; evidence pack blockers = 0 or explained |
| | **Total** | **100** | |

Scoring rule for ourselves: claim a bucket's points only at the level
the artifact proves (e.g. bucket 2 with solo pilot voices only =
partial, labelled "1-speaker pilot", never full).

## Daily plan (points are targets to earn that day, sum = 100)

### Fri 25 Dec — kickoff + track lock + live proof · target 15
- [ ] Confirm official rubric, tracks, close time, prior-work rule on
      Discord; paste rubric here: [__] (re-total table above)
- [ ] Lock track (**Call Family More** per README — confirm it exists
      as named: [Y/N, exact spelling __]); rewrite README opening in
      track words; delete unused openings in `docs/track-openings.md`
- [ ] Post prior-work disclosure (`docs/discord-prior-work-draft.md`)
      in the right channel: [URL __] — pre-kickoff prototype declared
- [ ] First MODE=LIVE run with real key (`scripts/live_run.py`);
      evidence rows: [n LIVE ok __]; failures logged honestly
- [ ] Public repo live: [URL __]; tag pre-kickoff state if rules allow
- [ ] Commit + post Day 1 (`docs/social-drafts-v2.md`): [commit __] [post __]
- [ ] Book family tester + doctor reviewer slots for 26–28 Dec: [times __]

### Sat 26 Dec — real voices + family test Day 1 · target 20
- [ ] Record/extend consenting voices toward 108 clips / 9 speakers
      (minimum honest N reported): today [n clips, n speakers]
- [ ] Run `eval/real_eval.py` live; publish WER/CER/lang/red-flag
      recall/false-escalation/latency in README, failures included
- [ ] Family test Day 1 (`docs/family-test-kit.md`), consent signed/
      noted, observer log filled: [done Y/N, unaided Y/N]
- [ ] Fix top live finding from §2–5 of `docs/feedback-draft.md`
- [ ] Commit + post Day 2 with real numbers only: [commit __] [post __]

### Sun 27 Dec — family Day 2 + doctor review + demo cut · target 20
- [ ] Family test Day 2 (incl. missed-check-in scenario, simulated
      delivery labelled): [done Y/N, confusion points __]
- [ ] Doctor red-flag review (`docs/doctor-review-kit.md`): cases
      reviewed [__/10], quote permission [Y/N], exact quote logged
- [ ] Real-voice demo cut ≤3 min (voiceover, disclaimer visible,
      simulated parts labelled): [URL __]
- [ ] Hark mid-check on repo + demo draft: score [__/10], gaps [__]
- [ ] Commit + post Day 3: [commit __] [post __]

### Mon 28 Dec — family Day 3 + feedback + polish · target 20
- [ ] Family test Day 3 + closing interview; 3-day summary table done
- [ ] Fill `docs/feedback-draft.md` from live evidence; Rahul approves;
      send via official route: [sent __:__ IST, receipt/link __]
- [ ] Clinic/pharmacy reaction only if genuinely obtained with
      permission, else state "none" (never invent): [quote/role or none]
- [ ] README/SUBMISSION numbers match reports exactly; evidence pack
      re-run: blockers remaining [__]
- [ ] Commit + post Day 4: [commit __] [post __]

### Tue 29 Dec — freeze, Hark gate, submit · target 25
- [ ] 12:00 IST feature freeze; only bug fixes/docs/evidence after
- [ ] Final tests: `python3 -m unittest discover tests` → [n pass __]
- [ ] `python3 scripts/evidence_pack.py --strict` → [pass / blockers __]
- [ ] Hark final re-check repo + video: [__/10] — **submit only if ≥9**
      (below 9: fix the named gap or get Rahul's explicit go-ahead;
      never submit silently below the gate)
- [ ] Submit by 18:00 IST: form fields = repo [__], demo [__],
      metrics [__], feedback receipt [__], daily post links [__]
- [ ] Final commit + submitted post: [commit __] [post __]
- [ ] Screenshot/save submission confirmation: [file __]

## Daily log (fill same day; empty = not done)

| Date | Commit | Post URL(s) | Discord update | Evidence added | Pts claimed (honest) |
|---|---|---|---|---|---:|
| 25 Dec | | | | | /15 |
| 26 Dec | | | | | /20 |
| 27 Dec | | | | | /20 |
| 28 Dec | | | | | /20 |
| 29 Dec | | | | | /25 |

## Anti-self-deception rules
- Synthetic 97%-style figures = rule regression only, never accuracy.
- Solo-builder voices = "1-speaker pilot", not "elderly tested".
- Family/doctor quotes only exact words + permission; criticism kept.
- If a day slips, move the item, do not backdate a post or commit.
- Points never justify posting a number we have not measured.
