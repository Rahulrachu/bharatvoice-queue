"""Call Family More reframe: Amma daily voice check-in.

Amma speaks Kannada/Hindi/English -> Saaras transcript -> Mayura English
summary for family -> Prism-style red-flag probability -> Bulbul speaks
a warm reply back in Amma's language. Family gets a translated summary;
escalation is call-family / call-112, never medical advice.

Honesty: "Prism" live product is NOT verified in this repo. The
probability below is a deterministic mock/rule estimate labelled as
such until a live Prism (or Sarvam-105B) call is wired and measured.
No fake family test, no fake voices, no diagnosis, no treatment.
Clinic queue remains a demoted secondary feature (queue_service).
"""
from .safety import safety_check
from .triage import triage
from .language import detect_lang

FAMILY_DISCLAIMER = {
    "en-IN": "Not medical advice. This only helps family stay in touch. "
             "If Amma feels very unwell, call family / 112 / nearest hospital now.",
    "kn-IN": "ಇದು ವೈದ್ಯಕೀಯ ಸಲಹೆಯಲ್ಲ. ಕುಟುಂಬ ಸಂಪರ್ಕಕ್ಕೆ ಮಾತ್ರ. "
             "ತುಂಬಾ ಅಸ್ವಸ್ಥ ಅನಿಸಿದರೆ ಕುಟುಂಬ / 112 ಕರೆ ಮಾಡಿ.",
    "hi-IN": "यह चिकित्सा सलाह नहीं है। केवल परिवार संपर्क के लिए है। "
             "बहुत अस्वस्थ लगे तो परिवार / 112 कॉल करें।",
}

# Warm Bulbul reply templates (spoken back in Amma's language).
REPLY = {
    "routine": {
        "en-IN": "Thank you Amma, noted. Family will see your update. "
                 "We will check in again tomorrow.",
        "kn-IN": "ಧನ್ಯವಾದ ಅಮ್ಮ, ಗುರುತಿಸಿದೆ. ಕುಟುಂಬ ನಿಮ್ಮ ಸಂದೇಶ ನೋಡುತ್ತದೆ. "
                 "ನಾಳೆ ಮತ್ತೆ ಮಾತನಾಡೋಣ.",
        "hi-IN": "धन्यवाद अम्मा, नोट कर लिया। परिवार आपका संदेश देखेगा। "
                 "कल फिर बात करेंगे।"},
    "watch": {
        "en-IN": "Thank you Amma. Family has been told to call you today. "
                 "Please rest and keep your phone nearby.",
        "kn-IN": "ಧನ್ಯವಾದ ಅಮ್ಮ. ಇಂದು ಕರೆ ಮಾಡಲು ಕುಟುಂಬಕ್ಕೆ ಹೇಳಿದೆ. "
                 "ವಿಶ್ರಾಂತಿ ತೆಗೆದುಕೊಳ್ಳಿ, ಫೋನ್ ಹತ್ತಿರ ಇಡಿ.",
        "hi-IN": "धन्यवाद अम्मा। परिवार को आज कॉल करने को कहा है। "
                 "आराम करें, फोन पास रखें।"},
    "call_now": {
        "en-IN": "Amma, family is being alerted to call you right now. "
                 "Please sit down and keep your phone with you.",
        "kn-IN": "ಅಮ್ಮ, ಕುಟುಂಬಕ್ಕೆ ಈಗಲೇ ಕರೆ ಮಾಡಲು ಎಚ್ಚರಿಸಿದೆ. "
                 "ಕುಳಿತುಕೊಳ್ಳಿ, ಫೋನ್ ನಿಮ್ಮ ಹತ್ತಿರ ಇಡಿ.",
        "hi-IN": "अम्मा, परिवार को अभी कॉल करने का अलर्ट भेजा है। "
                 "बैठ जाएं, फोन पास रखें।"},
    "emergency": {
        "en-IN": "Amma, please call 112 now or ask someone nearby for help. "
                 "Family is being alerted immediately.",
        "kn-IN": "ಅಮ್ಮ, ದಯವಿಟ್ಟು ಈಗ 112 ಕರೆ ಮಾಡಿ ಅಥವಾ ಹತ್ತಿರದವರ ಸಹಾಯ ಕೇಳಿ. "
                 "ಕುಟುಂಬಕ್ಕೆ ತಕ್ಷಣ ಎಚ್ಚರಿಸಿದೆ.",
        "hi-IN": "अम्मा, कृपया अभी 112 कॉल करें या पास के किसी से मदद मांगें। "
                 "परिवार को तुरंत अलर्ट भेजा है।"},
}

SCENARIOS = {
    "amma_routine_kn": {
        "title": "Amma routine (Kannada)",
        "name": "Amma", "language": "kn-IN",
        "text": "Naanu chennagiddini, oota aaytu, swalpa nadedini",
        "english": "I am fine, I ate, I walked a little"},
    "amma_tired_hi": {
        "title": "Amma tired (Hindi)",
        "name": "Amma", "language": "hi-IN",
        "text": "Aaj thoda thakaan hai, bukhar nahi hai",
        "english": "A little tired today, no fever"},
    "amma_redflag_kn": {
        "title": "Amma red flag (Kannada)",
        "name": "Amma", "language": "kn-IN",
        "text": "Nanage ede novu, usiru kashta",
        "english": "I have chest pain, breathing difficulty"},
    "amma_negated_en": {
        "title": "Amma negated (English)",
        "name": "Amma", "language": "en-IN",
        "text": "No chest pain, just need medicine refill reminder",
        "english": "No chest pain, just need medicine refill reminder"},
}


def red_flag_probability(text, safety=None, triage_result=None):
    """Deterministic mock probability 0..1, labelled, never a diagnosis.

    Live Prism/Sarvam-105B probability is future work; this rule version
    exists so UI/escalation/tests are real today without faking a model.
    """
    s = safety or safety_check(text)
    t = triage_result or triage(text)
    p = 0.02
    reasons = []
    if s.get("red_flags"):
        p = 0.92
        reasons.append("red-flag phrase: " + ", ".join(s["red_flags"]))
    elif s.get("escalate"):
        p = 0.55
        reasons.append("escalate-on-doubt: " + str(s.get("action", ""))[:80])
    elif t.get("urgency") == "high":
        p = 0.35
        reasons.append("high-urgency signal")
    elif t.get("urgency") == "normal":
        p = 0.12
        reasons.append("normal signal")
    else:
        reasons.append("no red-flag signal")
    if s.get("negated_phrases"):
        reasons.append("negated, not counted: " +
                       ", ".join(s["negated_phrases"]))
        if not s.get("red_flags"):
            p = min(p, 0.08)
    return {"probability": round(p, 2),
            "engine": "mock rule (Prism live TBD, not measured)",
            "reasons": reasons}


def escalation_for(probability, safety):
    if safety.get("red_flags") or probability >= 0.85:
        return "emergency"
    if probability >= 0.5:
        return "call_now"
    if probability >= 0.25:
        return "watch"
    return "routine"


def family_checkin(text, english="", language=None, name="Amma",
                   consent=False, streak_days=0):
    """One daily check-in. Consent required to share summary with family."""
    text = (text or "").strip()
    if not text:
        raise ValueError("text required")
    lang = language or detect_lang(text)[0]
    if lang not in FAMILY_DISCLAIMER:
        lang = "en-IN"
    t = triage(text + " " + english)
    s = safety_check(text + " " + english)
    prob = red_flag_probability(text + " " + english, s, t)
    level = escalation_for(prob["probability"], s)
    summary_en = (english or text).strip()
    family_summary = None
    if consent:
        family_summary = {
            "to": "family", "language": "en-IN",
            "text": f"Family update: {name} checked in ({lang}): {summary_en}. "
                    f"Level: {level}. Red-flag probability "
                    f"{prob['probability']:.2f} (mock rule, not medical).",
            "original": text, "original_language": lang,
            "delivery": "simulated — no SMS/WhatsApp sent in demo",
        }
    return {
        "track": "Call Family More",
        "name": name, "language": lang, "original": text,
        "english": summary_en,
        "pipeline": ["Saaras v4 STT", "Mayura translate",
                     "Prism red-flag probability (mock rule, live TBD)",
                     "Bulbul reply"],
        "red_flag": prob, "escalation": level,
        "family_summary": family_summary,
        "consent_to_share": bool(consent),
        "reply_to_amma": REPLY[level][lang],
        "reply_language": lang,
        "streak_days": int(streak_days or 0),
        "next_checkin": "tomorrow (daily habit)",
        "disclaimer": FAMILY_DISCLAIMER[lang],
        "safety": {"red_flags": s.get("red_flags", []),
                   "negated_phrases": s.get("negated_phrases", []),
                   "escalate": bool(s.get("escalate"))},
        "clinic_queue": "demoted secondary feature — see /judge",
    }


def missed_checkin_escalation(hours_since_last, consent=True):
    """No check-in is also a signal: nudge Amma, then alert family."""
    h = float(hours_since_last)
    if h < 24:
        level, action = "routine", "wait for today's check-in"
    elif h < 36:
        level, action = "watch", "Bulbul reminder call to Amma"
    elif h < 48:
        level, action = "call_now", "alert family to call Amma today"
    else:
        level, action = "call_now", "alert family + neighbour check"
    return {"hours_since_last": h, "escalation": level, "action": action,
            "consent_to_share": bool(consent),
            "delivery": "simulated — nothing sent in demo"}
