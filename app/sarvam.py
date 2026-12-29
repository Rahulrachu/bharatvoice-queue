"""Sarvam AI client: Saaras STT, Mayura translate, Bulbul TTS.
Live when SARVAM_API_KEY is set; deterministic mock fallback otherwise.
Key stays server-side, sent only as api-subscription-key to api.sarvam.ai."""
import json, os, urllib.request, uuid
from .constants import MOCK_TRANSLATE

def API_KEY():
    return os.environ.get("SARVAM_API_KEY", "").strip()

def is_live():
    return bool(API_KEY())

def sarvam(path, payload=None, multipart=None):
    headers = {"api-subscription-key": API_KEY()}
    if multipart:
        boundary = "----bvq" + uuid.uuid4().hex; body = b""
        for name, val in multipart["fields"].items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode()
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
                 f"filename=\"{multipart['filename']}\"\r\nContent-Type: {multipart['ctype']}\r\n\r\n").encode()
        body += multipart["data"] + f"\r\n--{boundary}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    else:
        body = json.dumps(payload).encode(); headers["Content-Type"] = "application/json"
    req = urllib.request.Request("https://api.sarvam.ai" + path, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())

def translate(text, src, dst):
    if src == dst: return text, "none (same language)"
    if API_KEY():
        try:
            r = sarvam("/translate", {"input": text, "source_language_code": src,
                "target_language_code": dst, "model": "mayura:v1", "mode": "modern-colloquial"})
            return r.get("translated_text", text), "Sarvam Mayura v1"
        except Exception as e:
            return MOCK_TRANSLATE.get(text, text), f"mock fallback ({type(e).__name__})"
    return MOCK_TRANSLATE.get(text, text), "mock dictionary"

def tts(text, lang):
    if not API_KEY(): return None, "browser speechSynthesis (mock)"
    try:
        r = sarvam("/text-to-speech", {"text": text, "target_language_code": lang,
            "model": os.environ.get("SARVAM_TTS_MODEL", "bulbul:v4-flash"),
            "speaker": os.environ.get("SARVAM_SPEAKER", "shubh_enhi_ads"), "speech_sample_rate": 24000})
        audios = r.get("audios") or []
        return (audios[0] if audios else None), "Sarvam Bulbul"
    except Exception as e:
        return None, f"browser fallback ({type(e).__name__})"

def stt(data, filename, ctype, lang):
    r = sarvam("/speech-to-text", multipart={
        "fields": {"model": "saaras:v4", "mode": "transcribe", "language_code": lang or "unknown"},
        "filename": filename, "ctype": ctype, "data": data})
    return r.get("transcript", ""), r.get("language_code", lang), "Sarvam Saaras v4"
