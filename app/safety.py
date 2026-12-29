"""Medical-safety layer (Hark v5, hardened v11). AI suggests, staff decide,
never diagnose.

Deterministic red-flag rules run BEFORE/alongside any LLM suggestion and
always win. Escalate-on-doubt: ambiguous symptom language, vulnerable
patient + symptom, or low-confidence match is pushed UP to human review,
never down. This is queue prioritisation only — not diagnosis, not
treatment advice. If in doubt, staff see it first.

v11 adversarial hardening (tests/test_safety_adversarial.py):
- Token-sequence matching, not raw substrings: "benefits"/"outfits" no
  longer trip the seizure phrase "fits"; "border" is not an "order".
- Normalisation: case, hyphens/punctuation, extra spaces, zero-width
  characters and curly apostrophes ("CHEST-PAIN!!", "can’t breathe").
- Negation in EN / romanised KN / romanised HI / native script, scoped
  to its clause: "no chest pain, just fever", "ede novu illa",
  "seene mein dard nahi hai", "ಎದೆ ನೋವು ಇಲ್ಲ" do NOT raise critical.
  A second, non-negated red flag in another clause still does, and
  "chest pain nahi ruk raha" (pain not stopping) still does — post-
  negation only counts as "illa" / "nahi hai" / "ಇಲ್ಲ" / "नहीं है".
- Common phrasing variants patients actually use: "pain in my chest",
  "snakebite", "passed out", "want to die", "difficulty breathing".
Negated mentions are reported (negated_phrases) for staff transparency;
they never lower urgency below what other signals suggest.
"""
import re
import unicodedata

DISCLAIMER = {
    "en-IN": "Not a diagnosis. AI only suggests queue priority — clinic staff decide. "
             "For emergencies call 112 / go to the nearest hospital now.",
    "kn-IN": "ಇದು ರೋಗನಿರ್ಣಯವಲ್ಲ. AI ಸರದಿ ಆದ್ಯತೆ ಮಾತ್ರ ಸೂಚಿಸುತ್ತದೆ — ಸಿಬ್ಬಂದಿ ನಿರ್ಧರಿಸುತ್ತಾರೆ. "
             "ತುರ್ತು ಸಂದರ್ಭದಲ್ಲಿ 112 ಕರೆ ಮಾಡಿ / ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆಗೆ ಹೋಗಿ.",
    "hi-IN": "यह निदान नहीं है। AI केवल कतार प्राथमिकता सुझाता है — कर्मचारी तय करते हैं। "
             "आपात स्थिति में 112 पर कॉल करें / निकटतम अस्पताल जाएं।",
}

# category -> phrases (EN + romanised KN/HI + native script where common)
RED_FLAGS = {
    "chest_pain": ["chest pain", "pain in chest", "pain in my chest",
                   "chest tightness", "heart attack", "ede novu",
                   "ಎದೆ ನೋವು", "छाती में दर्द", "सीने में दर्द",
                   "सीने में तेज़ दर्द", "seene mein dard", "seene me dard",
                   "sine mein dard", "sine me dard"],
    "breathing": ["can't breathe", "cannot breathe", "cant breathe",
                  "breathing difficulty", "difficulty breathing",
                  "shortness of breath", "breathlessness", "gasping",
                  "saans nahi", "usiru kashta",
                  "ಉಸಿರಾಟ ಕಷ್ಟ", "सांस नहीं", "सांस लेने में"],
    "bleeding": ["bleeding heavily", "heavy bleeding", "blood vomiting",
                 "vomiting blood", "coughing blood", "blood in vomit",
                 "raktasrava", "ರಕ್ತಸ್ರಾವ", "खून बह", "khoon beh"],
    "consciousness": ["unconscious", "fainted", "passed out", "not waking",
                      "not responding", "behosh",
                      "ಪ್ರಜ್ಞೆ ಇಲ್ಲ", "बेहोश"],
    "neuro": ["stroke", "face drooping", "slurred speech", "seizure",
              "convulsion", "fits", "ಪಾರ್ಶ್ವವಾಯು", "लकवा", "दौरा"],
    "severe_allergy": ["throat swelling", "lips swelling", "anaphylaxis",
                       "allergic reaction severe", "severe allergic reaction"],
    "self_harm": ["suicide", "suicidal", "kill myself", "end my life",
                  "want to die", "ಆತ್ಮಹತ್ಯೆ", "आत्महत्या"],
    "obstetric": ["pregnant bleeding", "pregnant and bleeding",
                  "labour pain", "labor pain", "water broke",
                  "ಗರ್ಭಿಣಿ ರಕ್ತ", "प्रसव पीड़ा"],
    "trauma": ["accident", "fracture", "head injury", "snake bite",
               "snakebite", "severe burns", "ಅಪಘಾತ", "दुर्घटना", "सांप काट"],
    "high_fever_vulnerable": [],  # handled by vulnerable+symptom rule below
}
VULNERABLE = ["child", "children", "baby", "infant", "elderly", "pregnant",
              "ಮಗು", "ಶಿಶು", "ವೃದ್ಧ", "ಗರ್ಭಿಣಿ", "बच्चा", "शिशु", "बुजुर्ग",
              "गर्भवती", "magu", "baccha"]
SYMPTOM_WORDS = ["fever", "pain", "vomiting", "diarrhea", "breath",
                 "breathing", "bleed", "bleeding", "dizzy", "weak",
                 "ಜ್ವರ", "ನೋವು", "बुखार", "दर्द", "jwara",
                 "bukhar", "novu", "dard", "ulti"]
# Ambiguous words that could hide an emergency -> escalate, don't dismiss.
DOUBT_WORDS = ["very sick", "serious", "emergency", "urgent", "tumba kashta",
               "bahut takleef", "ತುಂಬಾ ಕಷ್ಟ", "बहुत तकलीफ", "not well at all"]

_ZERO_WIDTH = dict.fromkeys([0x200B, 0x200C, 0x200D, 0xFEFF], None)
_CLAUSE_SPLIT = re.compile(r"[,.;!?।\n|]+|\bbut\b|\blekin\b|\baadre\b", re.I)
_NEG_PRE = {"no", "not", "never", "without", "nahi", "nahin", "illa",
            "ಇಲ್ಲ", "नहीं"}
# Words allowed between a pre-negation and the phrase ("no sign of ...",
# "not having any ..."). Anything else ("no fever and chest pain")
# means the negation belongs to something else — do not negate.
_NEG_FILLER = {"sign", "of", "any", "having", "have", "has", "had", "is",
               "are", "was", "feeling", "feel", "experiencing", "complaint",
               "complaints", "a", "the"}
_NEG_POST = {"illa", "ಇಲ್ಲ"}                     # "ede novu illa"
_NEG_POST_HAI = {"nahi", "nahin", "नहीं"}        # "... dard nahi hai"


def normalize_tokens(text):
    """Lowercase, NFKC, drop zero-width/apostrophes, punctuation -> space.

    Native-script letters and combining marks are preserved (whitespace
    tokenisation); only punctuation/symbol categories are stripped.
    """
    t = unicodedata.normalize("NFKC", text or "").lower().translate(_ZERO_WIDTH)
    t = t.replace("'", "").replace("’", "")
    chars = [c if (c.isspace() or unicodedata.category(c)[0] in "LMN") else " "
             for c in t]
    return "".join(chars).split()


def clauses_of(text):
    """Clause token lists; negation is scoped within a clause."""
    return [normalize_tokens(part) for part in _CLAUSE_SPLIT.split(text or "")]


def _tok_eq(text_tok, phrase_tok):
    return text_tok == phrase_tok or text_tok in (phrase_tok + "s",
                                                  phrase_tok + "es")


def _is_negated(clause, start, end):
    # Pre-negation: "no chest pain", "not having any chest pain".
    for i in range(start - 1, max(-1, start - 5), -1):
        if clause[i] in _NEG_PRE:
            between = clause[i + 1:start]
            if not between or all(w in _NEG_FILLER for w in between):
                return True
            break
    # Post-negation (KN/HI word order): "ede novu illa", "dard nahi hai".
    after = clause[end:end + 3]
    if after and after[0] in _NEG_POST:
        return True
    if after and after[0] in _NEG_POST_HAI and (
            len(after) == 1 or after[1] in ("hai", "he", "hain", "है")):
        return True
    if after[:3] in (["is", "not", "there"], ["is", "not", "present"],
                      ["not", "present"]):
        return True
    return False


_PHRASE_TOKENS = {}


def _phrase_tokens(phrase):
    if phrase not in _PHRASE_TOKENS:
        _PHRASE_TOKENS[phrase] = normalize_tokens(phrase)
    return _PHRASE_TOKENS[phrase]


def phrase_occurrences(text, phrase, clauses=None, token_set=None):
    """All occurrences of phrase in text: [{negated: bool}].

    ASCII/romanised phrases match as token sequences (no substring
    false positives). Native-script phrases match as token sequences,
    with a substring fallback for suffixed forms (e.g. ವೈದ್ಯರನ್ನು).
    """
    ptoks = _phrase_tokens(phrase)
    if not ptoks:
        return []
    if token_set is not None and not any(ord(c) > 127 for c in phrase):
        # Prefilter: first token (or its plural) must appear at all.
        if not ({ptoks[0], ptoks[0] + "s", ptoks[0] + "es"} & token_set):
            return []
    out = []
    for clause in (clauses if clauses is not None else clauses_of(text)):
        for i in range(len(clause) - len(ptoks) + 1):
            if all(_tok_eq(clause[i + j], ptoks[j]) for j in range(len(ptoks))):
                out.append({"negated": _is_negated(clause, i, i + len(ptoks))})
    if not out and any(ord(c) > 127 for c in phrase):
        # Native fallback for suffixed forms (ವೈದ್ಯರನ್ನು ~ ವೈದ್ಯ): a
        # single-token phrase may be a substring of a text token; a
        # multi-token phrase must appear whole ("खून जांच" blood test
        # must NOT trip bleeding phrase "खून बह").
        toks = token_set if token_set is not None else set(normalize_tokens(text))
        if len(ptoks) == 1:
            hit = any(ptoks[0] in t for t in toks)
        else:
            hit = " ".join(ptoks) in " ".join(
                t for clause in (clauses or clauses_of(text)) for t in clause)
        if hit:
            out.append({"negated": False})
    return out


def _present(text, phrases, clauses=None, token_set=None):
    return any(o for p in phrases
               for o in phrase_occurrences(text, p, clauses, token_set)
               if not o["negated"])


def safety_check(text, triage_result=None, clauses=None, token_set=None):
    """Return {red_flags, matched_phrases, negated_phrases, escalate,
    urgency_floor, disclaimer, action}. Floor only ever raises urgency;
    staff make the final call."""
    if clauses is None:
        clauses = clauses_of(text)
    if token_set is None:
        token_set = {t for clause in clauses for t in clause}
    flags, matched, negated = [], [], []
    for cat, phrases in RED_FLAGS.items():
        for phrase in phrases:
            occ = phrase_occurrences(text, phrase, clauses, token_set)
            if any(not o["negated"] for o in occ):
                if cat not in flags:
                    flags.append(cat)
                matched.append(phrase)
            elif occ:
                negated.append(phrase)
    vulnerable = _present(text, VULNERABLE, clauses, token_set)
    symptom = _present(text, SYMPTOM_WORDS, clauses, token_set)
    doubt = _present(text, DOUBT_WORDS, clauses, token_set)
    low_conf = bool(triage_result and triage_result.get("confidence", 1) < 0.65)
    if flags:
        floor, escalate = "critical", True
        action = ("RED FLAG (" + ", ".join(flags) + "): alert staff now, "
                  "suggest critical priority, advise 112/nearest hospital. "
                  "AI does not diagnose.")
    elif vulnerable and symptom:
        floor, escalate = "high", True
        action = "Vulnerable patient + symptom: escalate to staff, suggest high priority."
    elif doubt or (low_conf and symptom):
        floor, escalate = "high", True
        action = "Escalate-on-doubt: ambiguous/low-confidence symptom — staff review first, never auto-low."
    else:
        floor, escalate = None, False
        action = "No red flag detected. AI suggestion only; staff decide."
        if negated:
            action += (" Negated mention noted for staff: "
                       + ", ".join(sorted(set(negated))) + ".")
    return {"red_flags": flags, "matched_phrases": matched,
            "negated_phrases": sorted(set(negated)),
            "escalate": escalate, "urgency_floor": floor,
            "vulnerable": vulnerable, "symptom": symptom, "action": action,
            "disclaimer": DISCLAIMER["en-IN"],
            "ai_role": "suggests_only", "diagnosis": False}
