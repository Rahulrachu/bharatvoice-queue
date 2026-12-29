"""Failure handling (Hark playbook): never crash, never silently guess.

Bad key / timeout -> staff-visible fallback, queue keeps working in MOCK.
Low STT confidence -> ask patient to repeat, max 2 repeats, then staff.
Unsupported language (e.g. Tamil ta-IN) -> staff handoff, no fake triage.
"""
SUPPORTED = {"kn-IN", "hi-IN", "en-IN"}
MAX_REPEATS = 2
LOW_CONFIDENCE = 0.65


def classify_error(exc):
    """Map an exception/HTTP status to a safe, staff-readable failure."""
    code = getattr(exc, "code", None) or getattr(exc, "status", None)
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    if code in (401, 403) or "unauthorized" in msg or "api key" in msg:
        return {"kind": "bad_key", "retry": False, "mode_fallback": "MOCK",
                "staff_message": "Sarvam key rejected — check SARVAM_API_KEY. "
                                 "Queue continues in MOCK; no live claim.",
                "patient_message": "Please wait, staff will help you."}
    if "timeout" in name or "timed out" in msg or code in (408, 504):
        return {"kind": "timeout", "retry": True, "max_retries": 1,
                "mode_fallback": "MOCK",
                "staff_message": "Sarvam timed out — retried once, then MOCK "
                                 "fallback. Token still issued.",
                "patient_message": "Network is slow. Your token is ready; "
                                   "please wait for staff."}
    if code == 429 or "rate" in msg:
        return {"kind": "rate_limited", "retry": True, "max_retries": 1,
                "mode_fallback": "MOCK",
                "staff_message": "Sarvam rate limit — MOCK fallback, retry later.",
                "patient_message": "Please wait, staff will help you."}
    return {"kind": "upstream_error", "retry": False, "mode_fallback": "MOCK",
            "staff_message": f"Sarvam error ({type(exc).__name__}) — MOCK fallback.",
            "patient_message": "Please wait, staff will help you."}


def language_gate(language):
    """Unsupported language -> staff handoff, never pretend to understand."""
    if language in SUPPORTED or not language:
        return {"supported": True, "action": "continue"}
    return {"supported": False, "action": "staff_handoff",
            "language": language,
            "staff_message": f"Unsupported language {language} (e.g. Tamil): "
                             "staff to assist directly; no AI triage claimed.",
            "patient_message": "Please wait — staff will help you in your language."}


def repeat_policy(confidence, attempts=0):
    """Low confidence: repeat max 2 times, then staff. Never loop forever."""
    if confidence is None or confidence >= LOW_CONFIDENCE:
        return {"action": "continue", "attempts": attempts}
    if attempts < MAX_REPEATS:
        return {"action": "repeat", "attempts": attempts + 1,
                "max_repeats": MAX_REPEATS,
                "patient_message": "Sorry, I did not hear clearly. "
                                   "Please say it again slowly."}
    return {"action": "staff_handoff", "attempts": attempts,
            "max_repeats": MAX_REPEATS,
            "staff_message": "Low STT confidence after 2 repeats — staff assist.",
            "patient_message": "Please wait — staff will help you."}
