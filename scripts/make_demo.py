#!/usr/bin/env python3
"""Demo video 2:30, voiceover, SIMULATED patient voices labelled.

Patient/Bulbul lines are synthetic TTS (ffmpeg flite), NOT real voices
and NOT Sarvam Bulbul — every such scene is labelled on screen.
Real-voice version replaces them per docs/demo-storyboard.md.
Output: assets/demo.mp4 (1920x1080) + assets/demo-poster.png
Requires: ffmpeg (flite), Pillow.
"""
import os, subprocess, sys, tempfile, textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), "..")
W, H = 1920, 1080
BG, FG, ACC, WARN = (13, 27, 42), (240, 244, 248), (45, 212, 191), (251, 191, 36)
FONT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

# (seconds, title, body, [(voice, spoken)], label)
SCENES = [
 (15, "BharatVoice Queue", "Speak. Triage. Token. In your language.\nNot a diagnosis — staff always decide. Emergencies: 112.",
  [("kal", "India's clinics don't need another app. They need a voice that understands Bharat. Bharat Voice Queue. Not a diagnosis. Staff always decide.")], ""),
 (20, "Patient speaks Kannada", "SIMULATED patient voice (synthetic TTS)\nReal voices: recording 25-26 Dec, NOT MEASURED yet\nSaaras v4 transcribes · Mayura gives staff English",
  [("slt", "Nanage jwara ide, eradu dinadinda."), ("kal", "Simulated patient voice. She speaks Kannada: fever since two days. Saaras transcribes, Mayura gives staff English, AI suggests priority with reasons.")], "SIMULATED VOICE"),
 (15, "Judge Mode: try it yourself", "Public /judge link · 3 scenarios + your mic\n20 live runs/IP/day, key stays server-side\nQuota over = recorded-live, never silent mock",
  [("kal", "Judges do not just watch. Judge Mode: three scenarios, or your own mic. Twenty live runs per I P per day. Quota over shows recorded live evidence, never silent mock.")], ""),
 (20, "Red flag jumps the queue", "SIMULATED patient voice: chest pain + breathing difficulty\nRed-flag rule -> CRITICAL + staff alert first\nAI suggests, never diagnoses, LLM cannot override down",
  [("rms", "Chest pain. I cannot breathe properly."), ("kal", "Red flag words. Chest pain, breathing difficulty. Critical, staff alerted first. A I suggests, never diagnoses.")], "SIMULATED VOICE"),
 (10, "Staff decide", "Staff console: AI suggestion vs human decision\nApprove / call / reject — logged separately in audit",
  [("kal", "Staff see the suggestion, the reasons, the audit trail. They approve, or reject. The human decision is logged separately from the A I suggestion.")], ""),
 (20, "Close the loop, digit-checked", "Doctor: 1 tablet, 5 days, back in 15\nMayura + Bulbul in her language, bilingual slip\nDigits must survive or slip is BLOCKED",
  [("kal", "Close the loop. Doctor writes one tablet, five days, back in fifteen. Mayura and Bulbul return it in her language as a bilingual slip. If any digit changes, the slip is blocked.")], ""),
 (20, "Bulbul calls the token", "SIMULATED token voice (synthetic TTS, not Bulbul yet)\nLive: Mayura back-translates EN->KN, Bulbul speaks it\nSaaras alone cannot do that",
  [("awb", "Token B V Q one zero one, please come to counter one."), ("kal", "Simulated token voice. Live, Mayura back translates and Bulbul speaks the callback in her own language.")], "SIMULATED VOICE"),
 (15, "14 \u2192 1, only after approve", "Red flag arrives #14 first-come\nAI suggests SEE NOW \u2014 token does not move\nStaff approve \u2192 animates 14 \u2192 1 · 78 min saved* (simulated replay)",
  [("kal", "She arrives number fourteen. A I suggests see now, but nothing moves until staff approve. Then fourteen to one. Seventy eight minutes in a simulated replay versus first come, six minutes a consult assumed, not measured clinic time.")], ""),
 (10, "Honest metrics", "Real-voice WER / latency: NOT MEASURED YET\nSynthetic 97% = rule regression tests only\nLive proof: scripts/live_proof.py (LIVE vs MOCK labelled)",
  [("kal", "Honest metrics. Real voice accuracy is not measured yet. Synthetic numbers are regression tests only. Live proof is one script, labelled live or mock.")], ""),
 (5, "Saaras hears. Staff decide. Bulbul speaks.", "Sarvam-105B suggests · Mayura translates\nTrack: TBD — lock 25 Dec · BharatVoice Queue",
  [("kal", "Saaras hears. Staff decide. Bulbul speaks. Bharat Voice Queue.")], ""),
]
assert sum(s[0] for s in SCENES) == 150, sum(s[0] for s in SCENES)


def slide(i, title, body, label, path):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    shot = os.path.join(ROOT, "assets", "screenshot-v5.png")
    if os.path.exists(shot):
        s = Image.open(shot).convert("RGB"); s.thumbnail((980, 760))
        img.paste(s, (880, 190)); d.rectangle([878, 188, 878 + s.width + 2, 188 + s.height + 2], outline=ACC, width=3)
    d.rectangle([0, 0, W, 90], fill=(8, 18, 30))
    d.text((60, 28), f"BharatVoice Queue  ·  demo (simulated voices labelled)", font=ImageFont.truetype(FONT_R, 34), fill=ACC)
    y = 170
    for line in textwrap.wrap(title, 20):
        d.text((60, y), line, font=ImageFont.truetype(FONT, 64), fill=FG); y += 78
    y += 20
    for para in body.split("\n"):
        for line in textwrap.wrap(para, 34):
            d.text((60, y), line, font=ImageFont.truetype(FONT_R, 38), fill=(200, 214, 226)); y += 50
        y += 14
    if label:
        d.rectangle([60, H - 150, 60 + 28 * len(label), H - 80], fill=WARN)
        d.text((80, H - 132), label, font=ImageFont.truetype(FONT, 40), fill=(20, 20, 20))
    d.text((W - 220, H - 70), f"{i+1} / {len(SCENES)}", font=ImageFont.truetype(FONT_R, 34), fill=ACC)
    img.save(path)


def voice(text, v, path):
    tf = path + ".txt"; open(tf, "w").write(text)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", f"flite=textfile={tf}:voice={v}",
                    "-ar", "44100", path], check=True)


def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                   "format=duration", "-of", "csv=p=0", path]))


def main():
    tmp = tempfile.mkdtemp(prefix="bvq-demo-"); clips = []
    for i, (secs, title, body, lines, label) in enumerate(SCENES):
        png = f"{tmp}/s{i}.png"; slide(i, title, body, label, png)
        wavs = []
        for j, (v, text) in enumerate(lines):
            w = f"{tmp}/s{i}_{j}.wav"; voice(text, v, w); wavs.append(w)
        lst = f"{tmp}/s{i}.txt"
        open(lst, "w").write("".join(f"file '{w}'\n" for w in wavs))
        aud = f"{tmp}/s{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", aud], check=True)
        # pad/trim audio to exact scene length with silence
        clip = f"{tmp}/c{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", png,
                        "-i", aud, "-filter_complex",
                        f"[1:a]apad,atrim=0:{secs}[a]", "-map", "0:v", "-map", "[a]",
                        "-t", str(secs), "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt",
                        "yuv420p", "-c:a", "aac", clip], check=True)
        clips.append(clip); print(i + 1, title, f"voice {dur(aud):.1f}s / {secs}s")
    lst = f"{tmp}/all.txt"; open(lst, "w").write("".join(f"file '{c}'\n" for c in clips))
    out = os.path.join(ROOT, "assets", "demo.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", lst, "-c", "copy", out], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "65", "-i", out,
                    "-frames:v", "1", os.path.join(ROOT, "assets", "demo-poster.png")], check=True)
    print(f"{out}: {dur(out):.1f}s, {os.path.getsize(out)} bytes")


if __name__ == "__main__":
    main()
