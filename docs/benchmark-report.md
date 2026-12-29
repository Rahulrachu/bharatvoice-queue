# Benchmark: Sarvam Saaras v4 vs Whisper-small

Same consenting clips, same red-flag rule layer — STT is the only variable. An engine without a live key / local model is **NOT MEASURED**; no winner is claimed until both measure the same clips. Dry run: `python3 eval/benchmark.py --dry`.

```json
{
  "benchmark": "Sarvam Saaras v4 vs Whisper-small (same clips, same red-flag rule layer; STT is the only variable)",
  "manifest": "/home/hatch/workspace/goals/sarvam-year-end-hackathon/files/bharatvoice-queue/voices.csv",
  "clips_ready": 36,
  "clips_per_language": {
    "en-IN": 12,
    "hi-IN": 12,
    "kn-IN": 12
  },
  "skipped": {
    "no_consent": 0,
    "missing_audio": 0
  },
  "dry_run": false,
  "engines": {
    "sarvam-saaras-v4": {
      "status": "NOT MEASURED",
      "available": false,
      "reason": "no SARVAM_API_KEY in env — live run not attempted"
    },
    "whisper-small (local, placeholder)": {
      "status": "NOT MEASURED",
      "available": false,
      "reason": "WHISPER_MODEL_PATH not set — no local Whisper-small model, placeholder only"
    }
  },
  "comparison": {
    "status": "NOT MEASURED",
    "reason": "comparison needs every engine measured on the same clips; at least one engine has no key/model, so no winner is claimed"
  },
  "status": "NOT MEASURED — no engine has a live key/model"
}
```
