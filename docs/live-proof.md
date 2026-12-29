# Live proof — MOCK

**Mode: MOCK** · key present: False (key never shown) · all steps ok: True

MOCK dry run — NOT live proof; rerun with SARVAM_API_KEY.

| Step | Status | Latency | Engine |
|---|---|---:|---|
| 1_bulbul_sample_audio | ok | 0.0 ms | browser speechSynthesis (mock) |
| 2_saaras_stt | ok | 0.0 ms | mock (no key) |
| 3_mayura_kn_en | ok | 0.0 ms | mock dictionary |
| 4_sarvam105b_intake | ok | 0.0 ms | mock rule triage |
| 5_mayura_en_kn_callback | ok | 0.0 ms | mock dictionary |
| 6_bulbul_token | ok | 0.0 ms | browser speechSynthesis (mock) |

Run: `SARVAM_API_KEY=... python3 scripts/live_proof.py`
