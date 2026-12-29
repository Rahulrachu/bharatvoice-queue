"""Language detection: native script + romanised KN/HI markers."""
import re
from .constants import LANGS, ROMAN_KN, ROMAN_HI

def detect_lang(text, hint=None):
    if hint in LANGS: return hint, 1.0, "user selected"
    if re.search(r"[\u0C80-\u0CFF]", text): return "kn-IN", 0.99, "Kannada script detected"
    if re.search(r"[\u0900-\u097F]", text): return "hi-IN", 0.99, "Devanagari script detected"
    t = text.lower(); kn = sum(w in t for w in ROMAN_KN); hi = sum(w in t for w in ROMAN_HI)
    if kn > hi and kn: return "kn-IN", min(0.6 + 0.12 * kn, 0.95), f"{kn} romanised Kannada word(s)"
    if hi > kn and hi: return "hi-IN", min(0.6 + 0.12 * hi, 0.95), f"{hi} romanised Hindi word(s)"
    return "en-IN", 0.8, "Latin script, no KN/HI markers"
