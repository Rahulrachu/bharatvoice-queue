#!/usr/bin/env python3
"""Demo v4 (Call Family More) assets from seeded MOCK family data.

Outputs:
  assets/screenshot-family-v2.png  1600x1080  seeded preview, MOCK
  assets/demo-v4-thumbnail.png     1280x720
  assets/demo-v4-poster.png        1920x1080

Honesty: every value drawn comes from app.family.family_checkin /
missed_checkin_escalation on the seeded SCENARIOS (mock red-flag rule,
simulated delivery). No live Sarvam call, no real Amma/family voice,
no real family test, no metric claim. Labels say so on the image.
The older scripts/make_demo.py is the clinic-queue cut (simulated TTS)
and is intentionally NOT rerun for v4.
Requires: Pillow (raqm for Kannada/Devanagari shaping).
"""
import os
import sys
import textwrap

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from app.family import SCENARIOS, family_checkin, missed_checkin_escalation  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
ASSETS = os.path.join(ROOT, "assets")

BG, PAPER, INK, MUT, LINE = (247, 241, 229), (255, 255, 255), (33, 49, 43), \
    (104, 118, 110), (229, 220, 200)
TEAL, SAGE, AMBER, AMBER_BG = (15, 118, 110), (231, 239, 228), (180, 83, 9), (253, 240, 221)
BAD, BAD_BG = (180, 35, 24), (255, 248, 246)
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
KN_B = "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf"
HI_B = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"


def seeded():
    """Seeded MOCK results; asserts keep the images from drifting silently."""
    out = {}
    for key in ("amma_routine_kn", "amma_redflag_kn", "amma_negated_en"):
        sc = SCENARIOS[key]
        out[key] = family_checkin(sc["text"], sc["english"], sc["language"],
                                  consent=True, streak_days=6)
    out["missed"] = missed_checkin_escalation(40)
    assert out["amma_routine_kn"]["escalation"] == "routine"
    assert out["amma_redflag_kn"]["escalation"] == "emergency"
    assert out["amma_negated_en"]["escalation"] != "emergency"
    assert out["missed"]["escalation"] == "call_now"
    for r in out.values():
        blob = str(r).lower()
        assert "mock" in blob or "simulated" in blob, r
    return out


def text(d, x, y, s, size=28, color=INK, font=SANS_R, anchor="la"):
    d.text((x, y), s, font=ImageFont.truetype(font, size), fill=color,
           anchor=anchor)


def wrap(d, x, y, s, width_chars, size=24, color=INK, font=SANS_R, leading=34):
    for line in textwrap.wrap(s, width_chars):
        text(d, x, y, line, size, color, font)
        y += leading
    return y


def chip(d, x, y, label, fill=PAPER, color=TEAL, size=20):
    f = ImageFont.truetype(SANS_B, size)
    w = d.textlength(label, font=f) + 36
    d.rounded_rectangle([x, y, x + w, y + size + 22], (size + 22) // 2,
                        fill=fill, outline=LINE, width=2)
    d.text((x + w / 2, y + (size + 22) / 2), label, font=f, fill=color,
           anchor="mm")
    return x + w + 14


def card(d, box, title, title_color, lines, fill=PAPER):
    d.rounded_rectangle(box, 24, fill=fill, outline=LINE, width=2)
    x, y = box[0] + 36, box[1] + 28
    text(d, x, y, title, 34, title_color, SANS_B)
    y += 56
    for s, size, color, font, chars in lines:
        y = wrap(d, x, y, s, chars, size, color, font, size + 12) + 8
    return y


def screenshot_family_v2(r):
    W, H = 1600, 1080
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.ellipse([1180, -300, 1880, 260], fill=(243, 229, 205))
    d.ellipse([-300, 700, 320, 1240], fill=(226, 236, 221))
    x = chip(d, 64, 44, "Track: Call Family More")
    chip(d, x, 44, "MODE: MOCK — seeded preview, not live", AMBER_BG, AMBER)
    text(d, 64, 112, "Amma speaks.", 76, INK, SERIF_B)
    text(d, 64, 196, "Family hears.", 76, TEAL, SERIF_I)
    wrap(d, 66, 292, "Daily Kannada / Hindi / English voice check-in. "
         "Saaras hears · Mayura summary · red-flag probability "
         "(mock rule) · Bulbul replies in Amma's language.",
         96, 25, MUT, SANS_R, 36)

    routine, red, neg, missed = (r["amma_routine_kn"], r["amma_redflag_kn"],
                                 r["amma_negated_en"], r["missed"])
    card(d, [64, 392, 776, 716], "ROUTINE — streak day 6", TEAL, [
        (f"Amma (kn-IN): {routine['original']}", 24, INK, SANS_R, 46),
        (f"Family sees: {routine['english']}", 24, INK, SANS_R, 46),
        (f"Red-flag probability {routine['red_flag']['probability']:.2f} "
         f"(mock rule, not measured)", 20, MUT, SANS_R, 54),
        ("Delivery: simulated — nothing sent in demo", 20, MUT,
         SANS_R, 54),
    ])
    card(d, [824, 392, 1536, 716], "EMERGENCY — call 112", BAD, [
        (f"Amma (kn-IN): {red['original']}", 24, INK, SANS_R, 46),
        (f"Family sees: {red['english']}", 24, INK, SANS_R, 46),
        (f"Red-flag probability {red['red_flag']['probability']:.2f} "
         f"(mock rule, not measured) · family alerted (simulated)",
         20, MUT, SANS_R, 54),
        ("Not medical advice.", 20, BAD, SANS_B, 54),
    ], fill=BAD_BG)
    card(d, [64, 744, 776, 952], "NEGATED — not an emergency", TEAL, [
        (f"“{neg['original']}” : {neg['escalation']}, probability "
         f"{neg['red_flag']['probability']:.2f}. Negation handled KN/HI/EN.",
         23, INK, SANS_R, 48),
    ])
    card(d, [824, 744, 1536, 952], "MISSED CHECK-IN — 40h", AMBER, [
        (f"No check-in for {missed['hours_since_last']:.0f}h : "
         f"{missed['escalation'].replace('_', ' ').upper()}: "
         f"{missed['action']}. {missed['delivery']}.",
         23, INK, SANS_R, 48),
    ], fill=AMBER_BG)
    text(d, 64, 988, "Seeded MOCK preview — no real Amma/family voice or "
         "family test yet · consent required · clinic queue secondary at "
         "/judge", 21, MUT, SANS_B)
    out = os.path.join(ASSETS, "screenshot-family-v2.png")
    img.save(out)
    return out, img.size


def thumbnail():
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.ellipse([880, -260, 1500, 300], fill=(243, 229, 205))
    d.ellipse([-240, 460, 360, 940], fill=(226, 236, 221))
    chip(d, 64, 52, "Call Family More", PAPER, TEAL, 24)
    chip(d, 64, 116, "MOCK preview", AMBER_BG, AMBER, 20)
    text(d, 64, 196, "Amma speaks.", 96, INK, SERIF_B)
    text(d, 64, 304, "Family hears.", 96, TEAL, SERIF_I)
    text(d, 66, 448, "Daily check-in · Kannada / Hindi / English", 34, INK,
         SANS_B)
    # Native-script language tiles (shaped with raqm).
    x = 64
    for native, font in (("ಕನ್ನಡ", KN_B), ("हिन्दी", HI_B), ("English", SANS_B)):
        f = ImageFont.truetype(font, 36)
        w = d.textlength(native, font=f) + 52
        d.rounded_rectangle([x, 516, x + w, 592], 20, fill=TEAL)
        d.text((x + w / 2, 554), native, font=f, fill=(255, 255, 255),
               anchor="mm")
        x += w + 20
    text(d, 66, 632, "BharatVoice · Sarvam AI — no fake metric, "
         "not medical advice", 24, MUT, SANS_B)
    out = os.path.join(ASSETS, "demo-v4-thumbnail.png")
    img.save(out)
    return out, img.size


def poster():
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.ellipse([1400, -380, 2260, 360], fill=(243, 229, 205))
    d.ellipse([-360, 720, 420, 1320], fill=(226, 236, 221))
    x = chip(d, 96, 72, "Track: Call Family More", PAPER, TEAL, 26)
    chip(d, x, 72, "MOCK preview — seeded, not live", AMBER_BG, AMBER, 26)
    text(d, 96, 168, "Amma speaks.", 128, INK, SERIF_B)
    text(d, 96, 310, "Family hears. Every day.", 104, TEAL, SERIF_I)
    wrap(d, 100, 462, "A daily voice check-in in Kannada, Hindi or English — "
         "translated for family, with red-flag escalation and a warm reply "
         "in Amma's language.", 58, 34, MUT, SANS_R, 48)
    steps = [("Saaras v4", "hears Amma"), ("Mayura", "summary for family"),
             ("Red-flag", "probability (mock rule)"),
             ("Bulbul", "replies in her language")]
    x = 96
    for title, sub in steps:
        d.rounded_rectangle([x, 640, x + 396, 792], 24, fill=PAPER,
                            outline=LINE, width=2)
        text(d, x + 32, 668, title, 40, TEAL, SANS_B)
        wrap(d, x + 32, 722, sub, 24, 26, MUT, SANS_R, 36)
        x += 424
    text(d, 96, 856, "Consent first · delivery simulated in demo · "
         "missed check-in also alerts family", 30, INK, SANS_B)
    text(d, 96, 916, "Not medical advice. Emergencies: 112. "
         "No real family test yet.", 30, BAD, SANS_B)
    text(d, 96, 990, "BharatVoice · Sarvam Year-End Hackathon · "
         "demo v4 draft assets", 26, MUT, SANS_R)
    out = os.path.join(ASSETS, "demo-v4-poster.png")
    img.save(out)
    return out, img.size


def main():
    os.makedirs(ASSETS, exist_ok=True)
    r = seeded()
    for path, size in (screenshot_family_v2(r), thumbnail(), poster()):
        print(path, size, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
