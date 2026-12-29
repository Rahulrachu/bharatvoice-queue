"""Four Sarvam products, verified against official docs 2026-12-23.

Source: https://docs.sarvam.ai/api/getting-started/models
- STT: Saaras v4 (`saaras:v4`, current/default). Saarika v2.5 is
  DEPRECATED there ("Use saaras:v4"), so Hark's "Saarika" name is not used.
- LLM intake: Sarvam-105B (`sarvam-105b`, Chat Completions). Sarvam-M
  (`sarvam-m`) is REMOVED there ("The API rejects it. Use sarvam-105b").
- Translate: Mayura (`mayura:v1`, current/default).
- TTS: Bulbul v4 Flash (`bulbul:v4-flash`, current/recommended).

Live only when SARVAM_API_KEY is set; deterministic mock otherwise.
Every call returns engine + latency_ms so metrics are measured, not claimed.
AI output is a suggestion only: staff approve/reject/call (queue_service).
"""
import json, os, time

from . import sarvam
from .triage import triage

MODELS = {"stt": "saaras:v4", "llm": os.environ.get("SARVAM_LLM_MODEL", "sarvam-105b"),
          "translate": "mayura:v1",
          "tts": os.environ.get("SARVAM_TTS_MODEL", "bulbul:v4-flash")}


def _timed(fn):
    t0 = time.perf_counter(); out = fn()
    return out, round((time.perf_counter() - t0) * 1000, 1)


class SaarasSTT:
    """Product 1: speech -> transcript + language (Saaras v4)."""
    def transcribe(self, data, filename, ctype, lang=None):
        if not sarvam.is_live():
            return {"transcript": "", "language": lang, "engine": "mock (no key)",
                    "latency_ms": 0.0}
        (text, lang2, engine), ms = _timed(
            lambda: sarvam.stt(data, filename, ctype, lang))
        return {"transcript": text, "language": lang2, "engine": engine,
                "latency_ms": ms}


class SarvamLLMIntake:
    """Product 2: structured intake suggestion via Sarvam-105B chat.

    Returns {intent, urgency, summary, questions, engine, latency_ms}.
    Never a diagnosis, never auto-applied: staff decide. Mock = rule triage.
    """
    PROMPT = ("You are a clinic queue intake assistant, NOT a doctor. "
              "Reply ONLY JSON {\"intent\":str,\"urgency\":\"critical|high|normal|low\","
              "\"summary\":str,\"questions\":[str]}. No diagnosis, no treatment. " 
              "You only SUGGEST queue priority; staff decide. Request: ")

    def intake(self, text, english=""):
        fallback = triage(text + " " + english)
        mock = {"intent": fallback["intent"], "urgency": fallback["urgency"],
                "summary": english or text, "questions": [],
                "engine": "mock rule triage", "latency_ms": 0.0}
        if not sarvam.is_live():
            return mock
        try:
            def call():
                return sarvam.sarvam("/v1/chat/completions", {
                    "model": MODELS["llm"], "temperature": 0.1,
                    "messages": [{"role": "user",
                                  "content": self.PROMPT + (english or text)}]})
            resp, ms = _timed(call)
            content = resp["choices"][0]["message"]["content"]
            parsed = json.loads(content[content.index("{"):content.rindex("}") + 1])
            if parsed.get("urgency") not in ("critical", "high", "normal", "low"):
                raise ValueError("bad urgency")
            return {"intent": str(parsed.get("intent", fallback["intent"]))[:40],
                    "urgency": parsed["urgency"],
                    "summary": str(parsed.get("summary", ""))[:300],
                    "questions": [str(q)[:120] for q in parsed.get("questions", [])][:3],
                    "engine": f"Sarvam {MODELS['llm']}", "latency_ms": ms}
        except Exception as e:  # graceful: demo/clinic never blocks on LLM
            mock["engine"] = f"mock fallback ({type(e).__name__})"
            return mock


class MayuraTranslate:
    """Product 3: translation (Mayura v1) — NOT padding.

    Saaras STT can return an English transcript, but that alone is not
    enough: (1) text/kiosk intake has no STT at all, so KN/HI->EN for
    staff is Mayura; (2) the callback must go EN->patient language
    (back-translation) before Bulbul speaks it — STT never does that;
    (3) romanised KN/HI needs normalising translation for staff.
    Remove Mayura and non-English patients get no readable staff view
    and no callback in their language."""
    def translate(self, text, src, dst):
        (out, engine), ms = _timed(lambda: sarvam.translate(text, src, dst))
        return {"text": out, "engine": engine, "latency_ms": ms}


class BulbulTTS:
    """Product 4: spoken callback (Bulbul v4 Flash)."""
    def speak(self, text, lang):
        (audio, engine), ms = _timed(lambda: sarvam.tts(text, lang))
        return {"audio_b64": audio, "engine": engine, "latency_ms": ms}


class SarvamStack:
    def __init__(self):
        self.stt, self.llm = SaarasSTT(), SarvamLLMIntake()
        self.translate, self.tts = MayuraTranslate(), BulbulTTS()

    def describe(self):
        return {"models": MODELS, "live": sarvam.is_live(),
                "products": ["Saaras v4 STT", "Sarvam-105B LLM intake",
                             "Mayura translate", "Bulbul v4 Flash TTS"]}
