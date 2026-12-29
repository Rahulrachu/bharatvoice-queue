#!/usr/bin/env python3
"""Validate real-voice clip names: {kn|hi|en}_s{1-9}_{01-12}[_noise].{wav,m4a,mp3}
Usage: python3 scripts/check_voice_names.py voices/  (or file names)"""
import pathlib, re, sys
PAT = re.compile(r"^(kn|hi|en)_s[1-9]_(0[1-9]|1[0-2])(_noise)?\.(wav|m4a|mp3)$", re.I)
def check(names):
    return [n for n in names if not PAT.match(pathlib.Path(n).name)]
if __name__ == "__main__":
    names = []
    for a in sys.argv[1:] or ["voices"]:
        p = pathlib.Path(a)
        names += [str(x) for x in p.iterdir()] if p.is_dir() else [a]
    bad = check(names)
    print(f"{len(names)-len(bad)}/{len(names)} ok" + (f"; bad: {bad}" if bad else ""))
    sys.exit(1 if bad else 0)
