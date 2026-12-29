# Load test — 100 patients (spec in docs/evidence/README.md)

```json
{
  "patients": 100,
  "workers": 10,
  "total_sec": 0.069,
  "intake_ms": {
    "p50": 0.6,
    "p90": 15.45,
    "p95": 54.97,
    "max": 60.03,
    "mean": 5.88
  },
  "queue_read_ms": 0.81,
  "queue_len": 100,
  "active": 100,
  "dedupe_ok": true,
  "critical": 20,
  "mode": "mock in-process (no Sarvam network)"
}
```

Mock in-process intake (triage+queue+persist), 10 workers. Live Sarvam latency measured separately in live proof; not claimed here.
