"""Close the loop: doctor instruction -> patient language, digit-checked.

The doctor writes an instruction in English (e.g. "Take 1 tablet twice
daily for 5 days"). Mayura translates it to the patient's language and
Bulbul speaks it; the patient also gets a bilingual slip (EN + own
language). Safety gate: every digit sequence in the English source must
survive translation exactly (Indic digits normalised). Any mismatch
BLOCKS speaking/issuing the slip and alerts staff — a wrong dose number
must never reach the patient silently.
"""
import re

# Devanagari + Kannada digits -> ASCII, so ५ / ೫ compare equal to 5.
_DIGITS = {chr(0x966 + i): str(i) for i in range(10)}
_DIGITS.update({chr(0xCE6 + i): str(i) for i in range(10)})


def digit_sequences(text):
    norm = "".join(_DIGITS.get(c, c) for c in str(text or ""))
    return re.findall(r"\d+(?:\.\d+)?", norm)


def check_digits(source, translated):
    src, dst = digit_sequences(source), digit_sequences(translated)
    return {"ok": src == dst, "source_digits": src,
            "translated_digits": dst}
