#!/usr/bin/env python3
"""Render screenshot.png of the BharatVoice Queue dashboard.

No browser binary exists on the build VM, so this draws a faithful
preview with PIL from *real seeded queue data* (same service, same
entries, same metrics as index.html shows) and labels it as a preview.
With a browser available, replace by a true capture of
http://localhost:8765 — layout and data are identical.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from app.queue_service import QueueService  # noqa: E402
from app.storage import Storage  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H = 1600, 1080
BG, PANEL, PANEL2, LINE = (7, 11, 22), (14, 22, 40), (18, 30, 54), (34, 52, 92)
TXT, MUT, ACC, ACC2 = (238, 243, 255), (157, 177, 214), (255, 153, 51), (45, 212, 191)
BAD, WARN, OK = (251, 113, 133), (251, 191, 36), (52, 211, 153)
FONTS = "/usr/share/fonts/truetype/noto/"
def font(size, bold=False):
    name = "NotoSans-Bold.ttf" if bold else "NotoSans-Regular.ttf"
    try:
        return ImageFont.truetype(FONTS + name, size)
    except OSError:
        return ImageFont.load_default()

def rounded(d, box, radius, fill, outline=None, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def text(d, xy, s, size=20, color=TXT, bold=False, anchor="la"):
    d.text(xy, s, font=font(size, bold), fill=color, anchor=anchor)

def badge(d, x, y, label, fill, color=(10, 15, 30)):
    f = font(15, True)
    w = d.textlength(label, font=f) + 22
    rounded(d, [x, y, x + w, y + 28], 14, fill)
    d.text((x + w / 2, y + 14), label, font=f, fill=color, anchor="mm")
    return x + w + 8

def main():
    svc = QueueService(Storage())
    svc.seed_demo(clear=True)
    queue, m = svc.public_queue(), svc.metrics()
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # header
    rounded(d, [40, 34, 104, 98], 16, (225, 29, 120))
    text(d, (72, 66), "BV", 30, (255, 255, 255), True, "mm")
    text(d, (122, 36), "BharatVoice Queue", 42, TXT, True)
    text(d, (124, 84), "Speak. Triage. Token. In your language.", 20, MUT)
    rounded(d, [1170, 44, 1560, 88], 22, PANEL, LINE)
    text(d, (1365, 66), "MODE: MOCK · Saaras · Mayura · Bulbul", 18, ACC2, True, "mm")
    # hero
    rounded(d, [40, 122, 1560, 300], 24, PANEL2, LINE)
    text(d, (70, 142), "India's clinics don't need another app.", 34, TXT, True)
    text(d, (70, 186), "They need a voice that understands Bharat.", 34, ACC, True)
    steps = ["Saaras v4\nSpeech to text", "Mayura v1\nTranslate",
             "Triage\nExplainable", "Doctor\nHuman approves",
             "Bulbul\nCallback voice"]
    x = 70
    for i, step in enumerate(steps):
        rounded(d, [x, 238, x + 168, 284], 12, PANEL, LINE)
        for j, line in enumerate(step.split("\n")):
            text(d, (x + 14, 246 + j * 20), line, 16, TXT if j == 0 else MUT, j == 0)
        x += 184
        if i < len(steps) - 1:
            text(d, (x - 14, 254), "›", 24, ACC, True, "mm")
    stats = [(str(m["active"]), "in queue now"),
             (str(m["critical_waiting"]), "critical waiting"),
             (f"{m['avg_eta_min']} min", "avg ETA"),
             (str(m["total"]), "requests handled")]
    for i, (num, label) in enumerate(stats):
        bx = 1030 + (i % 2) * 255
        by = 142 + (i // 2) * 82
        rounded(d, [bx, by, bx + 240, by + 72], 16, PANEL, LINE)
        text(d, (bx + 18, by + 8), num, 34, TXT, True)
        text(d, (bx + 18, by + 46), label, 16, MUT)
    # patient card
    rounded(d, [40, 324, 500, 1010], 20, PANEL, LINE)
    text(d, (66, 344), "Patient: just speak", 26, TXT, True)
    text(d, (66, 382), "Kannada / Hindi / English, romanised OK.", 17, MUT)
    text(d, (66, 420), "Name", 16, MUT)
    rounded(d, [66, 444, 474, 492], 12, BG, LINE)
    text(d, (82, 456), "Lakshmi", 20)
    text(d, (66, 510), "Your request", 16, MUT)
    rounded(d, [66, 534, 474, 640], 12, BG, LINE)
    text(d, (82, 552), "Nanage jwara ide,", 21)
    text(d, (82, 584), "doctor nodabeku", 21)
    text(d, (82, 616), "(romanised Kannada, auto-detected)", 15, MUT)
    rounded(d, [66, 658, 474, 712], 12, (15, 118, 110))
    text(d, (270, 685), "Tap & speak", 21, (255, 255, 255), True, "mm")
    rounded(d, [66, 726, 474, 786], 12, ACC)
    text(d, (270, 756), "Get my token", 23, (255, 255, 255), True, "mm")
    presets = ["Kannada emergency", "Hindi child fever", "Roman Kannada",
               "Roman Hindi", "Medicine refill"]
    y = 812
    for preset in presets:
        rounded(d, [66, y, 300, y + 34], 17, PANEL2, LINE)
        text(d, (84, y + 7), preset, 16, MUT)
        y += 42
    # dashboard
    rounded(d, [524, 324, 1560, 1010], 20, PANEL, LINE)
    text(d, (550, 344), "Doctor dashboard — priority queue", 26, TXT, True)
    text(d, (550, 382), "Critical jumps first. Every decision shows its reasons.", 17, MUT)
    y = 424
    urg_color = {"critical": BAD, "high": WARN, "normal": (56, 189, 248),
                 "low": (100, 116, 139)}
    for entry in queue[:4]:
        box_h = 132
        outline = BAD if entry["urgency"] == "critical" else LINE
        rounded(d, [550, y, 1534, y + box_h], 16, BG, outline, 2)
        text(d, (574, y + 14),
             f"{entry['token']} · {entry['name']}", 24, TXT, True)
        if entry["position"]:
            text(d, (1510, y + 16),
                 f"#{entry['position']} · ETA {entry['eta_min']} min",
                 19, ACC2, True, "ra")
        bx = 574
        bx = badge(d, bx, y + 50,
                   f"{entry['urgency']} · score {entry['score']}",
                   urg_color[entry["urgency"]])
        bx = badge(d, bx, y + 50,
                   f"{entry['language_name']} "
                   f"{round(entry['language_confidence'] * 100)}%", PANEL2, MUT)
        bx = badge(d, bx, y + 50, entry["intent"].replace("_", " "),
                   PANEL2, MUT)
        badge(d, bx, y + 50, entry["status"],
              OK if entry["status"] == "approved" else PANEL2,
              (5, 46, 34) if entry["status"] == "approved" else MUT)
        orig = entry["original"]
        # PIL + Noto Sans lacks full Indic shaping here; show English gloss
        # for native-script rows, original for romanised/English rows.
        shown = orig if all(ord(c) < 0x900 for c in orig) else entry["english"]
        text(d, (574, y + 90), shown[:72], 19, TXT)
        y += box_h + 16
    text(d, (550, y + 2),
         "Why this priority? Matched signals + SLA shown per patient · "
         "callback spoken in patient's language", 16, MUT)
    text(d, (40, 1036),
         "UI preview rendered from live seeded demo data (build VM has no "
         "browser binary) · run python3 server.py for the real UI at "
         "localhost:8765", 15, MUT)
    out = ROOT / "screenshot.png"
    img.save(out, optimize=True)
    print(f"wrote {out} ({out.stat().st_size:,} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
