#!/usr/bin/env python3
"""Measured metrics harness — synthetic labelled + real-voice (later).

Synthetic: reuses docs/evaluation-report.json (labelled synthetic, not
clinical/real-voice accuracy). Real voice: supply a manifest CSV with
columns audio_path,transcript,language[,english] recorded by consenting
speakers; with SARVAM_API_KEY set this calls Saaras + Mayura and reports
WER, language match, translation token-F1 vs reference, and latency.
Without key/manifest it writes a template with real-voice = NOT MEASURED.
No numbers are invented.
Usage: python3 scripts/metrics.py [--manifest voices.csv]
"""
import argparse, csv, json, pathlib, statistics, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def wer(ref, hyp):
    r, h = ref.lower().split(), hyp.lower().split()
    d = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        prev, d[0] = d[0], i
        for j, hw in enumerate(h, 1):
            cur = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, prev + (rw != hw))
            prev = cur
    return d[-1] / max(len(r), 1)


def token_f1(ref, hyp):
    r, h = set(ref.lower().split()), set(hyp.lower().split())
    if not r or not h:
        return 0.0
    p, rec = len(r & h) / len(h), len(r & h) / len(r)
    return 2 * p * rec / (p + rec) if p + rec else 0.0


def real_voice(manifest):
    from app import sarvam
    from app.sarvam_products import SarvamStack
    if not manifest or not sarvam.is_live():
        return {"status": "NOT MEASURED — add consenting real voices + SARVAM_API_KEY",
                "clips": 0}
    stack, rows = SarvamStack(), list(csv.DictReader(open(manifest, encoding="utf-8")))
    wers, f1s, lat, lang_ok = [], [], [], 0
    per_lang, failures, urg_ok, urg_n = {}, [], 0, 0
    from app.triage import triage
    for row in rows:
        data = pathlib.Path(row["audio_path"]).read_bytes()
        t0 = time.perf_counter()
        out = stack.stt.transcribe(data, pathlib.Path(row["audio_path"]).name,
                                   "audio/wav", row.get("language"))
        lat.append((time.perf_counter() - t0) * 1000)
        w = wer(row["transcript"], out["transcript"]); wers.append(w)
        per_lang.setdefault(row.get("language"), []).append(w)
        if w > 0.4: failures.append({"audio": row["audio_path"], "wer": round(w,3),
                                      "ref": row["transcript"], "hyp": out["transcript"]})
        if row.get("urgency"):
            urg_n += 1; urg_ok += triage(out["transcript"])["urgency"] == row["urgency"]
        lang_ok += out["language"] == row.get("language")
        if row.get("english"):
            tr = stack.translate.translate(out["transcript"], out["language"], "en-IN")
            f1s.append(token_f1(row["english"], tr["text"]))
    return {"status": "measured", "clips": len(rows),
            "stt_wer_mean": round(statistics.mean(wers), 4) if wers else None,
            "language_match": f"{lang_ok}/{len(rows)}",
            "translation_token_f1_mean": round(statistics.mean(f1s), 4) if f1s else None,
            "wer_per_language": {k: round(statistics.mean(v),4) for k,v in per_lang.items()},
            "urgency_agreement": f"{urg_ok}/{urg_n}" if urg_n else "no urgency labels",
            "failure_cases_wer_gt_0.4": failures,
            "stt_latency_ms_median": round(statistics.median(lat), 1) if lat else None,
            "stt_latency_ms_p90": round(sorted(lat)[int(0.9*len(lat))-1],1) if lat else None}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest")
    args = ap.parse_args()
    synth = json.loads((ROOT / "docs/evaluation-report.json").read_text())
    report = {"real_voice": real_voice(args.manifest), "rule_regression_synthetic": synth,
              "honest_limits": "Synthetic != real voices/clinic. Staff approve all."}
    (ROOT / "docs/metrics-report.json").write_text(json.dumps(report, indent=2))
    md = ["# BharatVoice metrics", "",
          "## 1. Real voice (STT WER / latency / translation) — THE headline",
          f"```json\n{json.dumps(report['real_voice'], indent=2)}\n```", "",
          "## 2. Rule regression tests (synthetic, 6,000 rows — NOT accuracy)",
          "Template-generated rows only prove rules did not regress.",
          f"```json\n{json.dumps(synth, indent=2)}\n```", "",
          "Record consenting KN/HI/EN speakers, save `voices.csv` "
          "(audio_path,transcript,language,english), run "
          "`SARVAM_API_KEY=... python3 scripts/metrics.py --manifest voices.csv`."]
    (ROOT / "docs/metrics-report.md").write_text("\n".join(md) + "\n")
    print(json.dumps(report["real_voice"], indent=2))


if __name__ == "__main__":
    main()
