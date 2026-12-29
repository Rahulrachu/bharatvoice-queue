#!/usr/bin/env python3
"""Real-voice evaluation (Hark playbook) — measured, never invented.

Manifest CSV columns:
  audio_path,transcript,language,english,urgency,red_flag,speaker,noise,consent
  red_flag: 1/0 ground truth. consent must be yes (rows without are skipped
  and reported). Audio stays private (gitignored voices/).

With SARVAM_API_KEY: Saaras STT + Mayura translate per clip.
Without key/manifest: writes NOT MEASURED report, exit 0. No fake numbers.

Metrics: WER + CER (overall & per language), language accuracy,
red-flag recall, false-escalation rate, urgency agreement,
translation token-F1, latency median/p90 (STT, translate, total),
failure cases (WER>0.4 or missed red flag) named honestly.

Usage:
  python3 eval/real_eval.py --manifest voices.csv
  python3 eval/real_eval.py            # NOT MEASURED template
Outputs: docs/real-eval-report.{json,md}
"""
import argparse, csv, json, pathlib, re, statistics, sys, time, unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def normalize(text):
    text = unicodedata.normalize("NFC", (text or "").lower())
    return re.sub(r"[^\w\s]", " ", text).split()


def _edit(ref, hyp):
    d = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        prev, d[0] = d[0], i
        for j, h in enumerate(hyp, 1):
            cur = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, prev + (r != h))
            prev = cur
    return d[-1]


def wer(ref, hyp):
    r, h = normalize(ref), normalize(hyp)
    return _edit(r, h) / max(len(r), 1)


def cer(ref, hyp):
    r = list(" ".join(normalize(ref))); h = list(" ".join(normalize(hyp)))
    return _edit(r, h) / max(len(r), 1)


def token_f1(ref, hyp):
    r, h = set(normalize(ref)), set(normalize(hyp))
    if not r or not h:
        return 0.0
    p, rec = len(r & h) / len(h), len(r & h) / len(r)
    return 2 * p * rec / (p + rec) if p + rec else 0.0


def _pct(values, q):
    if not values:
        return None
    s = sorted(values)
    return round(s[min(len(s) - 1, int(q * len(s)))], 1)


def summarize(records):
    """Pure aggregation over per-clip records (unit-testable, no network).
    Each: language, wer, cer, lang_ok, red_flag_truth, red_flag_pred,
    escalated, urgency_truth, urgency_pred, translation_f1,
    latency_ms{stt,translate,total}, audio_path, ref, hyp."""
    n = len(records)
    if not n:
        return {"status": "NOT MEASURED", "clips": 0}
    per_lang = {}
    for lang in sorted({r["language"] for r in records}):
        sub = [r for r in records if r["language"] == lang]
        per_lang[lang] = {
            "clips": len(sub),
            "wer": round(statistics.mean(r["wer"] for r in sub), 4),
            "cer": round(statistics.mean(r["cer"] for r in sub), 4),
            "language_accuracy": round(
                sum(r["lang_ok"] for r in sub) / len(sub), 4)}
    rf_truth = [r for r in records if r.get("red_flag_truth")]
    rf_calm = [r for r in records if not r.get("red_flag_truth")]
    lat = {stage: {"median_ms": _pct([r["latency_ms"][stage]
                                      for r in records], 0.5),
                   "p90_ms": _pct([r["latency_ms"][stage]
                                   for r in records], 0.9)}
           for stage in ("stt", "translate", "total")}
    failures = [{"audio": r["audio_path"], "wer": round(r["wer"], 3),
                 "ref": r["ref"], "hyp": r["hyp"],
                 "missed_red_flag": bool(r.get("red_flag_truth")
                                         and not r.get("red_flag_pred"))}
                for r in records
                if r["wer"] > 0.4 or (r.get("red_flag_truth")
                                      and not r.get("red_flag_pred"))]
    urg = [r for r in records if r.get("urgency_truth")]
    return {
        "status": "measured", "clips": n,
        "speakers": len({r.get("speaker") for r in records if r.get("speaker")}),
        "wer_overall": round(statistics.mean(r["wer"] for r in records), 4),
        "cer_overall": round(statistics.mean(r["cer"] for r in records), 4),
        "per_language": per_lang,
        "language_accuracy": round(sum(r["lang_ok"] for r in records) / n, 4),
        "red_flag_recall": (f"{sum(bool(r.get('red_flag_pred')) for r in rf_truth)}"
                            f"/{len(rf_truth)}" if rf_truth else "no red-flag clips"),
        "false_escalation_rate": (round(
            sum(bool(r.get("escalated")) for r in rf_calm) / len(rf_calm), 4)
            if rf_calm else None),
        "urgency_agreement": (f"{sum(r['urgency_pred'] == r['urgency_truth'] for r in urg)}"
                              f"/{len(urg)}" if urg else "no urgency labels"),
        "translation_token_f1": (round(statistics.mean(
            r["translation_f1"] for r in records
            if r.get("translation_f1") is not None), 4)
            if any(r.get("translation_f1") is not None for r in records) else None),
        "latency": lat, "failure_cases": failures}


def run_manifest(manifest):
    from app import sarvam
    from app.sarvam_products import SarvamStack
    from app.safety import safety_check
    from app.triage import triage
    if not manifest or not sarvam.is_live():
        return {"status": "NOT MEASURED — need consenting real voices "
                          "(voices.csv) + SARVAM_API_KEY in env",
                "clips": 0,
                "how": "docs/real-voice-recording-kit.md then "
                       "python3 eval/real_eval.py --manifest voices.csv"}
    stack, records, skipped = SarvamStack(), [], 0
    rows = list(csv.DictReader(open(manifest, encoding="utf-8")))
    for row in rows:
        if str(row.get("consent", "yes")).lower() not in ("yes", "y", "1", "true"):
            skipped += 1
            continue
        path = pathlib.Path(row["audio_path"])
        data = path.read_bytes()
        t0 = time.perf_counter()
        out = stack.stt.transcribe(data, path.name, "audio/wav",
                                   row.get("language"))
        stt_ms = (time.perf_counter() - t0) * 1000
        hyp, lang_pred = out["transcript"], out["language"]
        tr_ms, f1 = 0.0, None
        if row.get("english"):
            t1 = time.perf_counter()
            tr = stack.translate.translate(hyp, lang_pred or row["language"],
                                           "en-IN")
            tr_ms = (time.perf_counter() - t1) * 1000
            f1 = token_f1(row["english"], tr["text"])
        tr_result = triage(hyp)
        safety = safety_check(hyp, tr_result)
        records.append({
            "audio_path": row["audio_path"], "ref": row["transcript"],
            "hyp": hyp, "language": row["language"],
            "wer": wer(row["transcript"], hyp),
            "cer": cer(row["transcript"], hyp),
            "lang_ok": lang_pred == row["language"],
            "red_flag_truth": str(row.get("red_flag", "0")) in ("1", "yes", "true"),
            "red_flag_pred": bool(safety["red_flags"]),
            "escalated": bool(safety["escalate"]),
            "urgency_truth": row.get("urgency"),
            "urgency_pred": tr_result["urgency"],
            "translation_f1": f1, "speaker": row.get("speaker"),
            "latency_ms": {"stt": stt_ms, "translate": tr_ms,
                           "total": stt_ms + tr_ms}})
    report = summarize(records)
    report["skipped_no_consent"] = skipped
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest")
    ap.add_argument("--out-dir", default=str(ROOT / "docs"))
    args = ap.parse_args()
    report = run_manifest(args.manifest)
    out = pathlib.Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "real-eval-report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False))
    md = ["# Real-voice evaluation — BharatVoice Queue", "",
          "Headline metrics come only from consenting real voices. "
          "Synthetic 97% figures elsewhere are rule regression tests, "
          "not accuracy.", "",
          f"```json\n{json.dumps(report, indent=2, ensure_ascii=False)}\n```"]
    (out / "real-eval-report.md").write_text("\n".join(md) + "\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
