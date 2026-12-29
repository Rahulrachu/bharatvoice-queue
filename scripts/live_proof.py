#!/usr/bin/env python3
"""Live-proof pack: run all 4 Sarvam products end-to-end, honestly.

Usage:
  SARVAM_API_KEY=... python3 scripts/live_proof.py          # LIVE
  python3 scripts/live_proof.py --mock-ok                    # MOCK dry run

Chain: Bulbul speaks a sample patient line -> Saaras transcribes that
audio -> Mayura translates KN->EN and EN->KN callback -> Sarvam-105B
intake suggestion -> Bulbul speaks the token. Each step logs status +
latency_ms + engine. The API key is NEVER printed/logged (only
key_present: true/false); errors are redacted. Writes
docs/live-proof.json + docs/live-proof.md. Exit 0 only if every step
succeeded in the mode claimed; a mock run never claims LIVE.
"""
import argparse, base64, io, json, os, sys, time, wave
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import sarvam  # noqa: E402
from app.sarvam_products import SarvamStack, MODELS  # noqa: E402

SAMPLE_KN = "ನನಗೆ ಜ್ವರ ಇದೆ, ಎರಡು ದಿನದಿಂದ"  # "I have fever since 2 days"
CALLBACK_EN = "Your token is B V Q 101. Please wait, we will call you."


def redact(s):
    key = sarvam.API_KEY()
    return str(s).replace(key, "<redacted>") if key else str(s)


def tone_wav(seconds=1.0, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))
    return buf.getvalue()


def step(name, fn, steps):
    t0 = time.perf_counter()
    try:
        out = fn()
        ok = bool(out.pop("_ok", True)) if isinstance(out, dict) else True
        steps.append({"step": name, "status": "ok" if ok else "failed",
                      "latency_ms": round((time.perf_counter() - t0) * 1000, 1), **out})
        return out
    except Exception as e:  # honest failure, never crash the pack
        steps.append({"step": name, "status": "failed",
                      "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                      "error": redact(f"{type(e).__name__}: {e}")[:300]})
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock-ok", action="store_true",
                    help="allow MOCK mode (no key); report still says MOCK")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "docs"))
    a = ap.parse_args()
    live = sarvam.is_live()
    mode = "LIVE" if live else "MOCK"
    print(f"=== BharatVoice live-proof: {mode} mode "
          f"(key_present={live}, key hidden) ===")
    if not live and not a.mock_ok:
        print("No SARVAM_API_KEY: this would be MOCK, not live proof. "
              "Set the key, or pass --mock-ok for a dry run.")
    stack, steps = SarvamStack(), []

    # 1 Bulbul sample patient audio (input for STT; tone wav in mock)
    audio = {}
    def bulbul_sample():
        r = stack.tts.speak(SAMPLE_KN, "kn-IN")
        if r["audio_b64"]:
            audio["data"] = base64.b64decode(r["audio_b64"])
        return {"engine": r["engine"], "model": MODELS["tts"],
                "audio_bytes": len(audio.get("data", b"")),
                "_ok": bool(r["audio_b64"]) if live else True}
    step("1_bulbul_sample_audio", bulbul_sample, steps)
    audio.setdefault("data", tone_wav())

    # 2 Saaras STT on that audio
    stt = step("2_saaras_stt", lambda: {
        **stack.stt.transcribe(audio["data"], "sample.wav", "audio/wav", "kn-IN"),
        "model": MODELS["stt"]}, steps)
    transcript = stt.get("transcript") or SAMPLE_KN

    # 3 Mayura KN->EN (staff view)
    tr = step("3_mayura_kn_en", lambda: {
        **stack.translate.translate(transcript, "kn-IN", "en-IN"),
        "model": MODELS["translate"]}, steps)
    english = tr.get("text") or transcript

    # 4 Sarvam-105B intake suggestion (suggests only, staff decide)
    step("4_sarvam105b_intake", lambda: {
        **stack.llm.intake(transcript, english), "model": MODELS["llm"]}, steps)

    # 5 Mayura EN->KN callback back-translation
    cb = step("5_mayura_en_kn_callback", lambda: {
        **stack.translate.translate(CALLBACK_EN, "en-IN", "kn-IN"),
        "model": MODELS["translate"]}, steps)

    # 6 Bulbul speaks token in patient language
    def bulbul_token():
        r = stack.tts.speak(cb.get("text") or CALLBACK_EN, "kn-IN")
        return {"engine": r["engine"], "model": MODELS["tts"],
                "audio_bytes": len(base64.b64decode(r["audio_b64"])) if r["audio_b64"] else 0,
                "_ok": bool(r["audio_b64"]) if live else True}
    step("6_bulbul_token", bulbul_token, steps)

    for s in steps:
        print(f"  {s['step']}: {s['status']} {s['latency_ms']}ms "
              f"{s.get('engine', s.get('error', ''))}")
    all_ok = all(s["status"] == "ok" for s in steps)
    report = {"mode": mode, "key_present": live, "key_shown": False,
              "models": MODELS, "all_steps_ok": all_ok, "steps": steps,
              "note": ("LIVE Sarvam calls" if live else
                       "MOCK dry run — NOT live proof; rerun with SARVAM_API_KEY")}
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "live-proof.json"), "w") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    lines = [f"# Live proof — {mode}", "",
             f"**Mode: {mode}** · key present: {live} (key never shown) · "
             f"all steps ok: {all_ok}", "", report["note"] + ".", "",
             "| Step | Status | Latency | Engine |", "|---|---|---:|---|"]
    lines += [f"| {s['step']} | {s['status']} | {s['latency_ms']} ms | "
              f"{s.get('engine', s.get('error', ''))} |" for s in steps]
    lines += ["", "Run: `SARVAM_API_KEY=... python3 scripts/live_proof.py`"]
    with open(os.path.join(a.out, "live-proof.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {a.out}/live-proof.{{json,md}} — {mode}, all_ok={all_ok}")
    return 0 if (all_ok and (live or a.mock_ok)) else 2


if __name__ == "__main__":
    raise SystemExit(main())
