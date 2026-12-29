#!/usr/bin/env python3
"""Sarvam Saaras vs Whisper-small benchmark — measured, never invented.

Same consenting clips (voices.csv manifest, see eval/real_eval.py),
same deterministic red-flag rule layer on both transcripts, so the
only variable is the STT engine. Metrics per language + overall:
WER, CER, red-flag recall, false-escalation rate, latency median/p90.

Honesty gates (no fake numbers, ever):
- Sarvam runs only when SARVAM_API_KEY is in env. No key ->
  that engine is "NOT MEASURED" with the reason, no metrics.
- Whisper-small is a placeholder until a local model exists:
  it runs only when WHISPER_MODEL_PATH points at a real model file
  AND openai-whisper (`import whisper`) is installed. It never
  downloads a model and never fabricates a transcript.
- A winner/delta is reported only when BOTH engines measured the
  same clips. Otherwise comparison = NOT MEASURED.
- --dry validates the manifest + engine availability and prints the
  plan. It makes no network call and loads no model.

Usage:
  python3 eval/benchmark.py --dry                 # plan only
  python3 eval/benchmark.py --manifest voices.csv # measure what's available
  SARVAM_API_KEY=... WHISPER_MODEL_PATH=/path/small.pt \
      python3 eval/benchmark.py --manifest voices.csv
Outputs: docs/benchmark-report.{json,md}
"""
import argparse, csv, importlib.util, json, os, pathlib, statistics
import sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.real_eval import wer, cer, _pct  # same WER/CER as real_eval

NOT_MEASURED = "NOT MEASURED"


# ---------------------------------------------------------------- engines
class SarvamEngine:
    """Saaras v4 via the existing SarvamStack. Live key or nothing."""
    name = "sarvam-saaras-v4"

    def availability(self):
        from app import sarvam
        if sarvam.is_live():
            return True, "SARVAM_API_KEY present (value never printed)"
        return False, "no SARVAM_API_KEY in env — live run not attempted"

    def transcribe(self, audio_path, language):
        from app.sarvam_products import SarvamStack
        data = pathlib.Path(audio_path).read_bytes()
        t0 = time.perf_counter()
        out = SarvamStack().stt.transcribe(data, pathlib.Path(audio_path).name,
                                           "audio/wav", language)
        return {"transcript": out["transcript"], "language": out["language"],
                "latency_ms": (time.perf_counter() - t0) * 1000,
                "engine": out["engine"]}


class WhisperSmallEngine:
    """Whisper-small placeholder: real local model or NOT MEASURED.

    Deliberately does not pip-install or download weights (a ~500 MB
    surprise download is not a benchmark). Point WHISPER_MODEL_PATH
    at an existing small.pt and install openai-whisper to enable.
    """
    name = "whisper-small (local, placeholder)"

    def __init__(self):
        self._model = None

    def availability(self):
        path = os.environ.get("WHISPER_MODEL_PATH", "").strip()
        if not path:
            return False, ("WHISPER_MODEL_PATH not set — no local "
                           "Whisper-small model, placeholder only")
        if not pathlib.Path(path).is_file():
            return False, f"WHISPER_MODEL_PATH={path} is not a file"
        if importlib.util.find_spec("whisper") is None:
            return False, ("openai-whisper not installed "
                           "(`import whisper` unavailable)")
        return True, f"local model file present: {path}"

    def transcribe(self, audio_path, language):
        import whisper  # only reached when availability() passed
        if self._model is None:
            self._model = whisper.load_model(
                os.environ["WHISPER_MODEL_PATH"].strip())
        t0 = time.perf_counter()
        out = self._model.transcribe(
            str(audio_path),
            language=(language or "").split("-")[0] or None)
        return {"transcript": out.get("text", "").strip(),
                "language": out.get("language"),
                "latency_ms": (time.perf_counter() - t0) * 1000,
                "engine": "whisper-small local"}


def default_engines():
    return [SarvamEngine(), WhisperSmallEngine()]


# ---------------------------------------------------------------- manifest
def load_manifest(manifest):
    """Rows + skip accounting. Consent=no and missing audio are
    skipped and counted, never silently measured."""
    rows, skipped = [], {"no_consent": 0, "missing_audio": 0}
    if not manifest or not pathlib.Path(manifest).is_file():
        return rows, skipped, f"manifest not found: {manifest}"
    with open(manifest, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if str(row.get("consent", "yes")).lower() not in (
                    "yes", "y", "1", "true"):
                skipped["no_consent"] += 1
                continue
            audio = pathlib.Path(row.get("audio_path", ""))
            if not audio.is_file() and not (ROOT / audio).is_file():
                skipped["missing_audio"] += 1
                continue
            if not audio.is_file():
                row["audio_path"] = str(ROOT / audio)
            rows.append(row)
    return rows, skipped, None


def _truth(row):
    return str(row.get("red_flag", "0")).lower() in ("1", "yes", "true")


# ---------------------------------------------------------------- metrics
def _block(records):
    """WER/CER/red-flag/latency for one record subset (pure)."""
    if not records:
        return {"clips": 0, "wer": None, "cer": None,
                "red_flag_recall": None, "false_escalation_rate": None,
                "latency_median_ms": None, "latency_p90_ms": None}
    rf = [r for r in records if r["red_flag_truth"]]
    calm = [r for r in records if not r["red_flag_truth"]]
    lat = [r["latency_ms"] for r in records]
    return {
        "clips": len(records),
        "wer": round(statistics.mean(r["wer"] for r in records), 4),
        "cer": round(statistics.mean(r["cer"] for r in records), 4),
        "red_flag_recall": (f"{sum(bool(r['red_flag_pred']) for r in rf)}"
                            f"/{len(rf)}" if rf else "no red-flag clips"),
        "false_escalation_rate": (
            round(sum(bool(r["escalated"]) for r in calm) / len(calm), 4)
            if calm else None),
        "latency_median_ms": _pct(lat, 0.5),
        "latency_p90_ms": _pct(lat, 0.9),
    }


def summarize_engine(records):
    """Per-language + overall summary for one engine (pure, testable).
    Record: language, wer, cer, red_flag_truth, red_flag_pred,
    escalated, latency_ms."""
    if not records:
        return {"status": NOT_MEASURED, "clips": 0}
    return {
        "status": "measured", "clips": len(records),
        "overall": _block(records),
        "per_language": {
            lang: _block([r for r in records if r["language"] == lang])
            for lang in sorted({r["language"] for r in records})},
    }


def compare(summaries):
    """Delta/winner only if every engine measured; else NOT MEASURED.
    Lower WER/CER/latency wins; red-flag recall compared as counts."""
    names = list(summaries)
    if len(names) < 2 or any(summaries[n].get("status") != "measured"
                             for n in names):
        return {"status": NOT_MEASURED,
                "reason": "comparison needs every engine measured on the "
                          "same clips; at least one engine has no "
                          "key/model, so no winner is claimed"}
    a, b = names[0], names[1]
    out = {"status": "measured", "engines": names, "delta": {},
           "lower_is_better": {}}
    for metric in ("wer", "cer", "latency_median_ms"):
        va = summaries[a]["overall"][metric]
        vb = summaries[b]["overall"][metric]
        out["delta"][metric] = round(va - vb, 4)
        out["lower_is_better"][metric] = (
            a if va < vb else b if vb < va else "tie")
    out["red_flag_recall"] = {n: summaries[n]["overall"]["red_flag_recall"]
                              for n in names}
    return out


# ---------------------------------------------------------------- runner
def run_benchmark(manifest=None, engines=None, dry=False):
    engines = engines if engines is not None else default_engines()
    if manifest is None and (ROOT / "voices.csv").is_file():
        manifest = str(ROOT / "voices.csv")
    rows, skipped, error = load_manifest(manifest)
    langs = {}
    for r in rows:
        langs[r.get("language", "?")] = langs.get(r.get("language", "?"), 0) + 1
    report = {
        "benchmark": "Sarvam Saaras v4 vs Whisper-small (same clips, "
                     "same red-flag rule layer; STT is the only variable)",
        "manifest": manifest, "clips_ready": len(rows),
        "clips_per_language": langs, "skipped": skipped,
        "dry_run": bool(dry), "engines": {},
    }
    if error:
        report["status"] = f"{NOT_MEASURED} — {error}"
    for engine in engines:
        ok, reason = engine.availability()
        if dry:
            report["engines"][engine.name] = {
                "status": NOT_MEASURED + " (dry run — nothing executed)",
                "available": ok, "reason": reason,
                "would_measure_clips": len(rows)}
            continue
        if error or not rows:
            report["engines"][engine.name] = {
                "status": NOT_MEASURED, "available": ok,
                "reason": error or "no consenting clips with audio"}
            continue
        if not ok:
            report["engines"][engine.name] = {
                "status": NOT_MEASURED, "available": False, "reason": reason}
            continue
        from app.safety import safety_check
        records, failures = [], []
        for row in rows:
            try:
                out = engine.transcribe(row["audio_path"],
                                        row.get("language"))
            except Exception as exc:  # named failure, not a fake zero
                failures.append({"audio": row["audio_path"],
                                 "error": f"{type(exc).__name__}: {exc}"[:200]})
                continue
            hyp = out["transcript"] or ""
            safety = safety_check(hyp)
            records.append({
                "language": row.get("language"), "wer": wer(row["transcript"], hyp),
                "cer": cer(row["transcript"], hyp),
                "red_flag_truth": _truth(row),
                "red_flag_pred": bool(safety["red_flags"]),
                "escalated": bool(safety["escalate"]),
                "latency_ms": out["latency_ms"]})
        summary = summarize_engine(records)
        summary.update({"available": True, "reason": reason,
                        "failures": failures})
        report["engines"][engine.name] = summary
    report["comparison"] = compare(report["engines"])
    measured = [n for n, s in report["engines"].items()
                if s.get("status") == "measured"]
    report.setdefault("status",
                      "measured: " + ", ".join(measured) if measured
                      else NOT_MEASURED + " — no engine has a live key/model")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", default=None,
                    help="voices.csv manifest (default: ./voices.csv)")
    ap.add_argument("--dry", action="store_true",
                    help="validate manifest + availability only; "
                         "no network, no model load, no metrics")
    ap.add_argument("--out-dir", default=str(ROOT / "docs"))
    args = ap.parse_args(argv)
    report = run_benchmark(args.manifest, dry=args.dry)
    out = pathlib.Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "benchmark-report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False))
    md = ["# Benchmark: Sarvam Saaras v4 vs Whisper-small", "",
          "Same consenting clips, same red-flag rule layer — STT is the "
          "only variable. An engine without a live key / local model is "
          "**NOT MEASURED**; no winner is claimed until both measure "
          "the same clips. Dry run: `python3 eval/benchmark.py --dry`.",
          "", f"```json\n{json.dumps(report, indent=2, ensure_ascii=False)}\n```"]
    (out / "benchmark-report.md").write_text("\n".join(md) + "\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
