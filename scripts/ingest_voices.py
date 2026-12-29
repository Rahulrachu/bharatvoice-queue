#!/usr/bin/env python3
"""Ingest Rahul's real voice clips -> voices.csv manifest, ready for eval.

Drop clips in voices/ named {kn|hi|en}_s{1-9}_{01-12}[_noise].{wav,m4a,mp3,ogg}
Solo pilot = 36 clips: kn/hi/en x prompts 01-12, speaker s1 (one person,
labelled pilot, never 9-speaker proof). Validates: name, non-empty, audio
magic bytes, duplicate content hashes, missing prompts. Consent is NOT
assumed: pass --consent yes only after spoken consent (prompt 01 or separate).
AI/synthetic voices must never be ingested as real.
Usage: python3 scripts/ingest_voices.py voices/ --consent yes
       python3 scripts/ingest_voices.py voices/ --check   (report only)
Then:  SARVAM_API_KEY=... python3 eval/real_eval.py --manifest voices.csv
"""
import argparse, csv, hashlib, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG = json.loads((ROOT/"data/prompt_catalog.json").read_text(encoding="utf-8"))
PAT = re.compile(r"^(kn|hi|en)_s([1-9])_(0[1-9]|1[0-2])(_noise)?\.(wav|m4a|mp3|ogg)$", re.I)
MAGIC = [(b"RIFF", "wav"), (b"ID3", "mp3"), (b"\xff\xfb", "mp3"), (b"OggS", "ogg")]
def sniff(data):
    if len(data) > 12 and data[4:8] == b"ftyp": return "m4a"
    for m, k in MAGIC:
        if data.startswith(m): return k
    return None
def ingest(folder, consent="no"):
    folder = pathlib.Path(folder); rows, problems, seen = [], [], {}
    files = sorted(p for p in folder.iterdir() if p.is_file()) if folder.is_dir() else []
    for p in files:
        m = PAT.match(p.name)
        if not m: problems.append(f"bad name: {p.name}"); continue
        data = p.read_bytes()
        if len(data) < 2000: problems.append(f"too small/silent?: {p.name} ({len(data)}B)"); continue
        kind = sniff(data)
        if not kind: problems.append(f"not audio (magic): {p.name}"); continue
        h = hashlib.sha256(data).hexdigest()
        if h in seen: problems.append(f"duplicate of {seen[h]}: {p.name}"); continue
        seen[h] = p.name
        lang, spk, num, noise = m.group(1).lower(), m.group(2), int(m.group(3)), bool(m.group(4))
        code = {"kn":"kn-IN","hi":"hi-IN","en":"en-IN"}[lang]
        transcript, english, urgency, red = CATALOG[code][num-1]
        rows.append({"audio_path": str(p), "transcript": transcript, "language": code,
                     "english": english, "urgency": urgency, "red_flag": red,
                     "speaker": f"{lang}_s{spk}", "noise": "yes" if noise else "no",
                     "consent": consent, "sha256": h[:16], "bytes": len(data)})
    have = {(r["language"], r["speaker"], r["transcript"]) for r in rows}
    missing = []
    for code, prompts in CATALOG.items():
        lang = code[:2]
        for i, pr in enumerate(prompts, 1):
            if not any(r["language"]==code and r["transcript"]==pr[0] for r in rows):
                missing.append(f"{lang}_s1_{i:02d}")
    speakers = sorted({r["speaker"] for r in rows})
    return {"clips": len(rows), "speakers": speakers,
            "per_language": {c: sum(r["language"]==c for r in rows) for c in CATALOG},
            "red_flag_clips": sum(r["red_flag"] for r in rows),
            "noise_clips": sum(r["noise"]=="yes" for r in rows),
            "missing_solo36": missing, "problems": problems,
            "pilot_label": "1 speaker/language pilot" if len(speakers)<=3 else f"{len(speakers)} speakers",
            "ready_for_eval": bool(rows) and consent=="yes" and not problems}, rows
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("folder", nargs="?", default="voices")
    ap.add_argument("--consent", choices=["yes","no"], default="no")
    ap.add_argument("--check", action="store_true"); ap.add_argument("--out", default="voices.csv")
    a = ap.parse_args(); report, rows = ingest(a.folder, a.consent)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if rows and not a.check:
        fields = ["audio_path","transcript","language","english","urgency","red_flag","speaker","noise","consent"]
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
            for r in rows: w.writerow({k: r[k] for k in fields})
        print(f"wrote {a.out} ({len(rows)} rows) -> eval/real_eval.py --manifest {a.out}")
    if a.consent != "yes": print("CONSENT NOT SET: eval will skip all rows. Re-run --consent yes only after spoken consent.")
    return 0 if not report["problems"] else 1
if __name__ == "__main__": raise SystemExit(main())
