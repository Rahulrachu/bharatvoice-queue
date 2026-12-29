# Evidence pack — derived, not claimed

Generated: 2026-12-25T05:30:13.609217+00:00 · Ready to submit: **NO**

Every line below is computed from repo artifacts by `scripts/evidence_pack.py`. MOCK never counts as LIVE; synthetic scores are rule regression, not accuracy; SMS is simulated.

| Check | Status | Detail |
|---|---|---|
| live_sarvam_proof | **BLOCKER** | 0 LIVE ok rows (0 steps), 264 MOCK rows (mock never counts as live) |
| real_voice_metrics | **BLOCKER** | 0 consenting clips measured (need 30-50; 0 = NOT MEASURED) |
| demo_video | PASS | assets/demo.mp4 present (synthetic voices labelled; real-voice demo still pending) |
| track_locked | **BLOCKER** | README still says Track: TBD (lock 25 Dec) |
| load_test | PASS | mock in-process: 100 patients, p90 15.45 ms, dedupe_ok=True (no Sarvam network claimed) |
| synthetic_regression_labelled | PASS | synthetic 6,000-row scores are rule regression only, not accuracy (see docs/metrics-report.md) |

## Artifact hashes (re-run `--verify` to check)

| File | Bytes | SHA-256 (first 16) |
|---|---:|---|
| `JUDGES.md` | 767 | `dd71072b0ae00b5a` |
| `README.md` | 20342 | `c9b02a4f082d2e7e` |
| `SUBMISSION.md` | 6795 | `4f90b02008db8b5d` |
| `assets/demo.mp4` | 5900274 | `62afcd68ff0a0cd6` |
| `assets/screenshot-judge-v2.png` | 142595 | `b50d11f1e946efae` |
| `assets/screenshot-kiosk-v2.png` | 58794 | `e8a5191270ef998c` |
| `docs/honest-failure-slide.md` | 587 | `dd1b7c8be3ffe73e` |
| `docs/live-proof.md` | 629 | `2db89db5aae79ad9` |
| `docs/load-test.json` | 319 | `890e265f9c5cf142` |
| `docs/metrics-report.json` | 1360 | `3ab4501c05a172b0` |
| `docs/real-eval-report.json` | 211 | `6f05dca76e4ee32b` |
| `evidence/live-run.jsonl` | 55573 | `cac6fb8ef56fa013` |

Regenerate: `python3 scripts/evidence_pack.py` · Verify hashes: `python3 scripts/evidence_pack.py --verify` · Submit gate: `python3 scripts/evidence_pack.py --strict` (exit 1 while any blocker remains).
