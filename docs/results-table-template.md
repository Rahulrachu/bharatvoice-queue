# Real-voice results table — template (fill only from eval output)

Source of truth: `docs/real-eval-report.json` from
`SARVAM_API_KEY=... python3 eval/real_eval.py --manifest voices.csv`.
Copy numbers exactly; never round up, never fill from synthetic runs.
Until that run exists, every cell stays **NOT MEASURED**.

## Headline (paste into README top + SUBMISSION)

| Metric | Value | n |
|---|---|---|
| Clips measured | NOT MEASURED | clips: — |
| Speakers | NOT MEASURED | speakers: — |
| WER overall | NOT MEASURED | clips: — |
| CER overall | NOT MEASURED | clips: — |
| Language accuracy | NOT MEASURED | clips: — |
| Red-flag recall | NOT MEASURED | red-flag clips: —/— |
| False-escalation rate | NOT MEASURED | non-red-flag clips: — |
| Urgency agreement | NOT MEASURED | labelled clips: —/— |
| Translation token-F1 | NOT MEASURED | clips: — |
| Latency total median / p90 | NOT MEASURED | clips: — |
| Skipped (no consent) | — | rows: — |

## Per language

| Language | clips:n | speakers:n | WER | CER | Language accuracy |
|---|---|---|---|---|---|
| Kannada (kn-IN) | — | — | NOT MEASURED | NOT MEASURED | NOT MEASURED |
| Hindi (hi-IN) | — | — | NOT MEASURED | NOT MEASURED | NOT MEASURED |
| English (en-IN) | — | — | NOT MEASURED | NOT MEASURED | NOT MEASURED |

## Latency by stage (ms, median / p90)

| Stage | Median | p90 | clips:n |
|---|---|---|---|
| Saaras STT | NOT MEASURED | NOT MEASURED | — |
| Mayura translate | NOT MEASURED | NOT MEASURED | — |
| Total (STT+translate) | NOT MEASURED | NOT MEASURED | — |

## Failure cases (name them, do not hide)
- NOT MEASURED yet. After eval: list each WER>0.4 or missed-red-flag
  clip (file, language, ref vs hyp, likely cause: noise/accent/romanised).

## Pilot honesty wording (use verbatim, adjust only the numbers)
- **36 clips / 1 speaker (pilot):** "Pilot only: 36 clips, speakers:1
  (the builder, 12 prompts × KN/HI/EN). This proves the pipeline runs
  on a real voice; it does **not** prove accuracy across speakers,
  ages, genders or noise. Full target remains 108 clips / 9 speakers."
- **Partial (2–8 speakers):** "Measured on <clips> clips, speakers:<n>.
  Below the 108/9 target — treat per-language numbers as indicative,
  not population accuracy."
- **Full (108/9):** "Measured on 108 clips, speakers:9 (3 per
  language, consent logged, ~30% noisy). Failure cases listed below."
- AI/synthetic voices are never counted in clips:n or speakers:n.
