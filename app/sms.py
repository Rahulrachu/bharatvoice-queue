"""SIMULATED SMS token message — no SMS gateway is connected/sent.

Labelled simulated everywhere it is shown. A clinic would paste this

Plain text a clinic can paste into any SMS/WhatsApp sender, or print.
Works with no smartphone app and no data connection for the patient.
"""
TEMPLATES = {
    "kn-IN": "BharatVoice: {name}, nimma token {token}. Sthana #{pos}, sumaaru {eta} nimisha. Dayavittu kaayiri.",
    "hi-IN": "BharatVoice: {name}, aapka token {token}. Number #{pos}, lagbhag {eta} minute. Kripya pratiksha karein.",
    "en-IN": "BharatVoice: {name}, your token is {token}. Position #{pos}, about {eta} min. Please wait.",
}


def sms_token(entry):
    tpl = TEMPLATES.get(entry.get("language"), TEMPLATES["en-IN"])
    return ("[SIMULATED SMS] " + tpl.format(name=entry.get("name", "Patient"),
                      token=entry.get("token", "-"),
                      pos=entry.get("position") or "-",
                      eta=entry.get("eta_min", "-")))[:160]
