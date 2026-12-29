# BharatVoice metrics

## 1. Real voice (STT WER / latency / translation) — THE headline
```json
{
  "status": "NOT MEASURED \u2014 add consenting real voices + SARVAM_API_KEY",
  "clips": 0
}
```

## 2. Rule regression tests (synthetic, 6,000 rows — NOT accuracy)
Template-generated rows only prove rules did not regress.
```json
{
  "rows": 6000,
  "dataset": "data/synthetic_requests.csv (synthetic)",
  "language_accuracy": 0.978,
  "intent_accuracy": 0.973,
  "urgency_accuracy": 0.9832,
  "critical_recall": 1.0,
  "critical_rows": 750,
  "per_language": {
    "en-IN": 0.966,
    "hi-IN": 0.9685,
    "kn-IN": 1.0
  },
  "per_intent": {
    "appointment": 1.0,
    "billing": 0.9267,
    "child_elderly_care": 1.0,
    "emergency": 1.0,
    "fever_illness": 1.0,
    "lab_report": 1.0,
    "medicine_refill": 1.0,
    "order_pickup": 0.8573
  },
  "top_confusions": [
    {
      "expected": "order_pickup",
      "predicted": "general_enquiry",
      "count": 61
    },
    {
      "expected": "billing",
      "predicted": "appointment",
      "count": 55
    },
    {
      "expected": "order_pickup",
      "predicted": "appointment",
      "count": 46
    }
  ],
  "throughput_rows_per_sec": 1217,
  "note": "Synthetic-template evaluation: measures rule coverage and regression safety, not clinical accuracy. Human doctor approves every callback in production use."
}
```

Record consenting KN/HI/EN speakers, save `voices.csv` (audio_path,transcript,language,english), run `SARVAM_API_KEY=... python3 scripts/metrics.py --manifest voices.csv`.
