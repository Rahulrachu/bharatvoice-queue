"""Evidence pack generator — one judge-facing page, derived, not claimed.

Reads the artifacts already in the repo and derives the submission
readiness checklist from them. It cannot upgrade evidence:

- LIVE rows in evidence/live-run.jsonl are counted; MOCK rows are
  reported as mock and never count as live proof.
- Real-voice clips come from docs/real-eval-report.json; 0 clips means
  NOT MEASURED, however good the synthetic regression numbers look.
- Track is "locked" only if README no longer says TBD.
- Every artifact is SHA-256 hashed into the pack, so a judge (or we,
  before submitting) can re-run --verify and detect any file that
  changed after the pack was generated.

Usage:
    python3 scripts/evidence_pack.py            # write docs/evidence-pack.{md,json}
    python3 scripts/evidence_pack.py --verify   # check hashes vs pack
    python3 scripts/evidence_pack.py --strict   # exit 1 while blockers remain
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ARTIFACTS = [
    "README.md", "JUDGES.md", "SUBMISSION.md",
    "docs/metrics-report.json", "docs/real-eval-report.json",
    "docs/live-proof.md", "docs/load-test.json",
    "docs/honest-failure-slide.md", "evidence/live-run.jsonl",
    "assets/demo.mp4", "assets/screenshot-judge-v2.png",
    "assets/screenshot-kiosk-v2.png",
]


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_json(path):
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def build_pack(root=ROOT):
    root = Path(root)
    artifacts, missing = {}, []
    for rel in ARTIFACTS:
        path = root / rel
        if path.exists():
            artifacts[rel] = {"sha256": _sha256(path),
                              "bytes": path.stat().st_size}
        else:
            missing.append(rel)

    live_rows = mock_rows = 0
    live_steps = set()
    jsonl = root / "evidence/live-run.jsonl"
    if jsonl.exists():
        for line in jsonl.read_text().splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("mode") == "LIVE" and row.get("status") == "ok":
                live_rows += 1
                live_steps.add(row.get("step", ""))
            elif row.get("mode") == "MOCK":
                mock_rows += 1

    real = _read_json(root / "docs/real-eval-report.json")
    clips = int(real.get("clips") or 0)
    metrics = _read_json(root / "docs/metrics-report.json")
    load = _read_json(root / "docs/load-test.json")
    readme = ""
    if (root / "README.md").exists():
        readme = (root / "README.md").read_text(errors="ignore")
    track_locked = "Track: TBD" not in readme and "track" in readme.lower()

    checks = [
        {"id": "live_sarvam_proof", "ok": live_rows > 0,
         "detail": f"{live_rows} LIVE ok rows ({len(live_steps)} steps), "
                   f"{mock_rows} MOCK rows (mock never counts as live)"},
        {"id": "real_voice_metrics", "ok": clips >= 30,
         "detail": f"{clips} consenting clips measured "
                   f"(need 30-50; 0 = NOT MEASURED)"},
        {"id": "demo_video", "ok": "assets/demo.mp4" in artifacts,
         "detail": "assets/demo.mp4 present (synthetic voices labelled; "
                   "real-voice demo still pending)"},
        {"id": "track_locked", "ok": track_locked,
         "detail": "README track line filled" if track_locked
                   else "README still says Track: TBD (lock 25 Dec)"},
        {"id": "load_test", "ok": bool(load.get("dedupe_ok")),
         "detail": f"mock in-process: {load.get('patients', '?')} patients, "
                   f"p90 {load.get('intake_ms', {}).get('p90', '?')} ms, "
                   f"dedupe_ok={load.get('dedupe_ok')} "
                   f"(no Sarvam network claimed)"},
        {"id": "synthetic_regression_labelled", "ok": "docs/metrics-report.json" in artifacts,
         "detail": "synthetic 6,000-row scores are rule regression only, "
                   "not accuracy (see docs/metrics-report.md)"},
    ]
    blockers = [c["id"] for c in checks if not c["ok"]]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ready_to_submit": not blockers,
        "blockers": blockers,
        "checks": checks,
        "live_rows": live_rows, "mock_rows": mock_rows,
        "real_voice_clips": clips,
        "artifacts": artifacts, "missing_artifacts": missing,
        "honesty": "Derived from repo artifacts only. MOCK != LIVE, "
                   "synthetic != accuracy, simulated SMS != sent.",
    }


def render_md(pack):
    lines = [
        "# Evidence pack — derived, not claimed",
        "",
        f"Generated: {pack['generated_at']} · "
        f"Ready to submit: **{'YES' if pack['ready_to_submit'] else 'NO'}**",
        "",
        "Every line below is computed from repo artifacts by "
        "`scripts/evidence_pack.py`. MOCK never counts as LIVE; "
        "synthetic scores are rule regression, not accuracy; "
        "SMS is simulated.",
        "",
        "| Check | Status | Detail |",
        "|---|---|---|",
    ]
    for c in pack["checks"]:
        lines.append(f"| {c['id']} | {'PASS' if c['ok'] else '**BLOCKER**'} "
                     f"| {c['detail']} |")
    lines += ["", "## Artifact hashes (re-run `--verify` to check)", "",
              "| File | Bytes | SHA-256 (first 16) |", "|---|---:|---|"]
    for rel, meta in sorted(pack["artifacts"].items()):
        lines.append(f"| `{rel}` | {meta['bytes']} | `{meta['sha256'][:16]}` |")
    if pack["missing_artifacts"]:
        lines += ["", "Missing: " + ", ".join(
            f"`{m}`" for m in pack["missing_artifacts"])]
    lines += ["", "Regenerate: `python3 scripts/evidence_pack.py` · "
              "Verify hashes: `python3 scripts/evidence_pack.py --verify` · "
              "Submit gate: `python3 scripts/evidence_pack.py --strict` "
              "(exit 1 while any blocker remains).", ""]
    return "\n".join(lines)


def verify_pack(root=ROOT):
    """Return list of artifacts whose hash changed since pack generation."""
    root = Path(root)
    pack = _read_json(root / "docs/evidence-pack.json")
    changed = []
    for rel, meta in (pack.get("artifacts") or {}).items():
        path = root / rel
        if not path.exists() or _sha256(path) != meta.get("sha256"):
            changed.append(rel)
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 while submission blockers remain")
    args = ap.parse_args(argv)
    if args.verify:
        changed = verify_pack()
        print("changed since pack:", changed or "none")
        return 1 if changed else 0
    pack = build_pack()
    (ROOT / "docs/evidence-pack.json").write_text(json.dumps(pack, indent=2))
    (ROOT / "docs/evidence-pack.md").write_text(render_md(pack))
    print(f"evidence pack written; ready={pack['ready_to_submit']} "
          f"blockers={pack['blockers']}")
    return 1 if (args.strict and pack["blockers"]) else 0


if __name__ == "__main__":
    sys.exit(main())
