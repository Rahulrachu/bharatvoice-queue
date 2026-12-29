#!/usr/bin/env python3
"""Judge Mode + kiosk previews rendered from real seeded service data (Pillow).
Light warm clinic design (v2). Labelled previews — run server.py and open
/judge or /kiosk for the live pages."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image, ImageDraw, ImageFont
from app.queue_service import QueueService
from app.storage import Storage
from app.judge import SCENARIOS

s = QueueService(Storage(":memory:"))
s.seed_judge_queue(ahead=13)
sc = SCENARIOS["redflag-hi"]
e = s.create_request(sc["name"], sc["text"], sc["language"], source="judge")
s.decide(e["id"], "approve")
saved = s.time_saved()["total_saved_min"]

BG, PAPER, INK, MUT, LINE = (250,246,239),(255,253,248),(29,38,33),(85,99,90),(228,218,200)
TEAL, SAGE, AMBER, AMBER_BG, BAD, BAD_BG = (11,93,78),(231,239,228),(180,83,9),(253,240,221),(180,35,46),(253,236,235)
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
KN_B = "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf"
HI_B = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"

def canvas(w, h):
    img = Image.new("RGB", (w, h), BG); return img, ImageDraw.Draw(img)
def text(d, x, y, t, size=28, color=INK, font=SANS_R):
    d.text((x, y), t, font=ImageFont.truetype(font, size), fill=color)
def brand(d, x, y):
    d.rounded_rectangle([x, y, x+52, y+52], 15, fill=TEAL)
    for i, h in enumerate((14, 26, 19, 11)):
        bx = x + 13 + i * 8
        d.rounded_rectangle([bx, y+26-h//2, bx+4, y+26+h//2], 2,
                            fill=(245,177,92) if i == 1 else (255,255,255))
    text(d, x+68, y+2, "BharatVoice Queue", 27, INK, SANS_B)
    text(d, x+68, y+34, "VOICE-FIRST CLINIC QUEUE · SARVAM AI", 15, MUT, SANS_B)

# ---- Judge Mode v2 ----
W, H = 1600, 1080
img, d = canvas(W, H)
d.ellipse([1150, -260, 1850, 240], fill=(243,229,205))
d.ellipse([-260, 620, 300, 1150], fill=(226,236,221))
brand(d, 70, 46)
text(d, 70, 130, "Judge Mode —", 64, INK, SERIF_B)
text(d, 70, 204, "try it yourself.", 64, TEAL, SERIF_I)
text(d, 70, 296, "AI suggests who is seen first. Nothing moves until a human approves.", 27, MUT)
for i, label in enumerate(("MODE: MOCK — labelled, not live proof", "judge runs left today: 9 / 10")):
    x = 70 + i * 560
    d.rounded_rectangle([x, 348, x+530, 396], 24, fill=PAPER, outline=LINE, width=2)
    text(d, x+24, 359, label, 23, INK, SANS_B)
d.rounded_rectangle([70, 428, 1530, 1030], 24, fill=PAPER, outline=LINE, width=2)
text(d, 110, 458, "2", 30, AMBER, SERIF_I)
text(d, 148, 458, "The queue — first-come order", 34, INK, SERIF_B)
text(d, 110, 508, "Red-flag patient arrived #14. Staff approved — token moved to #1.", 24, MUT)
chips = [(231,239,228),(253,240,221),(232,230,245),(253,236,235)]
for i in range(1, 15):
    y = 556 + (i - 1) * 32
    hero = i == 1
    d.rounded_rectangle([110, y, 980, y+27], 14,
                        fill=SAGE if hero else (255,255,255),
                        outline=(169,200,164) if hero else LINE, width=2)
    d.ellipse([116, y+3, 137, y+24], fill=TEAL if hero else chips[i % 4])
    tw = d.textlength(str(i), font=ImageFont.truetype(SANS_B, 14))
    text(d, 126.5-tw/2, y+6, str(i), 14, (255,255,255) if hero else (51,65,58), SANS_B)
    label = f"{e['token']}  approved by staff" if hero else ["Routine check-in","Follow-up visit","Report pickup","Medicine refill"][i % 4]
    text(d, 152, y+3, label, 19, INK if hero else MUT, SANS_B if hero else SANS_R)
    tag = "NOW SERVING" if hero else "WAITING"
    tw = d.textlength(tag, font=ImageFont.truetype(SANS_B, 14))
    text(d, 962-tw, y+6, tag, 14, TEAL if hero else MUT, SANS_B)
d.line([1030, 470, 1030, 990], fill=LINE, width=2)
text(d, 1070, 486, "14", 84, (185,168,136), SERIF_B)
d.line([1072, 540, 1180, 512], fill=(185,168,136), width=5)
text(d, 1196, 522, "→", 44, AMBER, SERIF_B)
text(d, 1262, 486, "1", 84, TEAL, SERIF_B)
text(d, 1070, 592, "Only after staff approve.", 26, INK, SANS_B)
text(d, 1070, 628, "AI suggests. A human decides.", 23, MUT)
d.rounded_rectangle([1070, 686, 1306, 724], 19, fill=AMBER_BG)
text(d, 1090, 694, "SIMULATED REPLAY", 17, AMBER, SANS_B)
text(d, 1070, 738, f"{saved}", 62, AMBER, SERIF_B)
text(d, 1196, 772, "min saved", 26, INK, SANS_B)
text(d, 1070, 826, "Seeded demo queue, assumed", 22, MUT)
text(d, 1070, 856, "6-min consult — not measured", 22, MUT)
text(d, 1070, 886, "clinic time.", 22, MUT)
out = os.path.join(os.path.dirname(__file__), "..", "assets", "screenshot-judge-v2.png")
img.save(out); print(out, img.size, "saved_min", saved)

# ---- Elder kiosk v2 ----
W, H = 1200, 1080
img, d = canvas(W, H)
d.ellipse([820, -240, 1400, 220], fill=(243,229,205))
brand(d, 70, 46)
d.rounded_rectangle([70, 140, 1130, 1000], 24, fill=PAPER, outline=LINE, width=2)
text(d, 120, 186, "Speak. Token.", 66, INK, SERIF_B)
text(d, 120, 262, "Your language.", 66, TEAL, SERIF_I)
tiles = [("ಕನ್ನಡ", "Kannada", KN_B, True), ("हिन्दी", "Hindi", HI_B, False),
         ("English", "", SANS_B, False)]
for i, (native, sub, font, on) in enumerate(tiles):
    x = 120 + i * 332
    d.rounded_rectangle([x, 372, x+308, 492], 20,
                        fill=TEAL if on else (255,255,255),
                        outline=TEAL if on else LINE, width=3)
    col = (255,255,255) if on else INK
    tw = d.textlength(native, font=ImageFont.truetype(font, 44))
    text(d, x+154-tw/2, 398, native, 44, col, font)
    if sub:
        tw = d.textlength(sub, font=ImageFont.truetype(SANS_B, 24))
        text(d, x+154-tw/2, 452, sub, 24, col, SANS_B)
d.ellipse([465, 540, 735, 810], fill=SAGE)
d.ellipse([485, 560, 715, 790], fill=TEAL)
for i, h in enumerate((34, 64, 46, 26)):
    bx = 556 + i * 26
    d.rounded_rectangle([bx, 675-h//2, bx+13, 675+h//2], 6,
                        fill=(245,177,92) if i == 1 else (255,255,255))
msg = "Tap the mic and speak. Staff approve every request."
tw = d.textlength(msg, font=ImageFont.truetype(SANS_R, 27))
text(d, 600-tw/2, 848, msg, 27, MUT)
msg = "Demo only — no real medical details. No audio is stored."
tw = d.textlength(msg, font=ImageFont.truetype(SANS_B, 23))
text(d, 600-tw/2, 910, msg, 23, BAD, SANS_B)
out = os.path.join(os.path.dirname(__file__), "..", "assets", "screenshot-kiosk-v2.png")
img.save(out); print(out, img.size)
