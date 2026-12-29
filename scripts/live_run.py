#!/usr/bin/env python3
"""MODE=LIVE evidence run (Hark playbook): one JSONL line per Sarvam call.

Usage:
  SARVAM_API_KEY=... python3 scripts/live_run.py          # LIVE evidence
  python3 scripts/live_run.py --mock-ok                   # MOCK, labelled

Writes evidence/live-run.jsonl (append) + docs/live-run-summary.md.
Every line: ts, mode (LIVE|MOCK), step, model, engine, status,
latency_ms, input_chars/output_chars (never patient text, never the key).
A MOCK run is never live proof. Bad key/timeout are recorded honestly
via app.failures.classify_error and exit code is non-zero in LIVE mode
if any step fails.
"""
import argparse, base64, datetime, io, json, os, sys, time, wave

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from app import sarvam  # noqa: E402
from app.failures import classify_error  # noqa: E402
from app.sarvam_products import SarvamStack, MODELS  # noqa: E402

SAMPLE_KN = "ನನಗೆ ಜ್ವರ ಇದೆ, ಎರಡು ದಿನದಿಂದ"
CALLBACK_EN = "Your token is B V Q 101. Please wait, we will call you."


def redact(text):
    key = sarvam.API_KEY()
    return str(text).replace(key, "<redacted>") if key else str(text)


def tone_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 16000)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock-ok", action="store_true")
    ap.add_argument("--evidence", default=os.path.join(
        ROOT, "evidence", "live-run.jsonl"))
    args = ap.parse_args()
    live = sarvam.is_live()
    mode = "LIVE" if live else "MOCK"
    if not live and not args.mock_ok:
        print("MODE=MOCK (no SARVAM_API_KEY): refusing to claim LIVE. "
              "Set key or pass --mock-ok.")
        return 2
    stack, lines, audio = SarvamStack(), [], {}

    def record(step, model, fn, in_chars=0):
        t0 = time.perf_counter()
        line = {"ts": datetime.datetime.now(datetime.timezone.utc)
                .isoformat(timespec="seconds"),
                "mode": mode, "step": step, "model": model,
                "input_chars": in_chars}
        try:
            out = fn()
            line.update(status="ok", engine=out.get("engine"),
                        output_chars=len(str(out.get("text")
                                             or out.get("transcript")
                                             or out.get("summary") or "")))
            result = out
        except Exception as exc:  # honest evidence, redacted
            failure = classify_error(exc)
            line.update(status="failed", failure=failure["kind"],
                        error=redact(f"{type(exc).__name__}: {exc}")[:200])
            result = {}
        line["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        lines.append(line)
        print(f"MODE={mode} {step}: {line['status']} "
              f"{line['latency_ms']}ms {line.get('engine') or line.get('failure')}")
        return result

    def bulbul_sample():
        r = stack.tts.speak(SAMPLE_KN, "kn-IN")
        if r["audio_b64"]:
            audio["data"] = base64.b64decode(r["audio_b64"])
        return r
    record("bulbul_sample_audio", MODELS["tts"], bulbul_sample, len(SAMPLE_KN))
    audio.setdefault("data", tone_wav())
    stt = record("saaras_stt", MODELS["stt"],
                 lambda: stack.stt.transcribe(audio["data"], "sample.wav",
                                              "audio/wav", "kn-IN"))
    transcript = stt.get("transcript") or SAMPLE_KN
    tr = record("mayura_kn_en", MODELS["translate"],
                lambda: stack.translate.translate(transcript, "kn-IN", "en-IN"),
                len(transcript))
    record("sarvam105b_intake", MODELS["llm"],
           lambda: stack.llm.intake(transcript, tr.get("text", "")),
           len(transcript))
    cb = record("mayura_en_kn_callback", MODELS["translate"],
                lambda: stack.translate.translate(CALLBACK_EN, "en-IN", "kn-IN"),
                len(CALLBACK_EN))
    record("bulbul_token", MODELS["tts"],
           lambda: stack.tts.speak(cb.get("text") or CALLBACK_EN, "kn-IN"))

    os.makedirs(os.path.dirname(args.evidence), exist_ok=True)
    with open(args.evidence, "a", encoding="utf-8") as f:
        for line in lines:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    all_ok = all(l["status"] == "ok" for l in lines)
    summary = os.path.join(ROOT, "docs", "live-run-summary.md")
    with open(summary, "w", encoding="utf-8") as f:
        f.write(f"# Live run evidence — MODE={mode}\n\n"
                f"Key present: {live} (never shown). All steps ok: {all_ok}. "
                f"Evidence: `evidence/live-run.jsonl` (one redacted JSON "
                f"line per call: mode/model/engine/status/latency).\n\n"
                + ("LIVE Sarvam calls.\n" if live else
                   "MOCK dry run — NOT live proof. Rerun with "
                   "SARVAM_API_KEY set for MODE=LIVE evidence.\n"))
    print(f"Wrote {args.evidence} + docs/live-run-summary.md MODE={mode}")
    return 0 if (all_ok or not live) else 2


if __name__ == "__main__":
    raise SystemExit(main())
