import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).parent.parent
CUES = [(0, 20), (20, 55), (55, 80), (80, 105), (105, 125), (125, 145),
        (145, 165), (165, 180)]


def parse_srt(path):
    blocks = path.read_text(encoding="utf-8").strip().split("\n\n")
    cues = []
    for i, block in enumerate(blocks, 1):
        lines = block.splitlines()
        assert int(lines[0]) == i, (path, lines[0])
        m = re.fullmatch(
            r"(\d\d):(\d\d):(\d\d),000 --> (\d\d):(\d\d):(\d\d),000",
            lines[1])
        assert m, (path, lines[1])
        g = [int(x) for x in m.groups()]
        cues.append((g[0] * 3600 + g[1] * 60 + g[2],
                     g[3] * 3600 + g[4] * 60 + g[5],
                     "\n".join(lines[2:])))
    return cues


class DemoV4Assets(unittest.TestCase):
    def test_srt_draft_trilingual_timing(self):
        for lang in ("en", "kn", "hi"):
            cues = parse_srt(ROOT / f"assets/demo-v4-{lang}.srt")
            self.assertEqual([(s, e) for s, e, _ in cues], CUES, lang)
            self.assertTrue(all(t.strip() for _, _, t in cues), lang)
        en = (ROOT / "assets/demo-v4-en.srt").read_text(encoding="utf-8")
        self.assertIn("DRAFT", en)
        self.assertIn("real family voices pending", en)
        self.assertIn("simulated", en.lower())
        self.assertIn("Not medical advice", en)
        kn = (ROOT / "assets/demo-v4-kn.srt").read_text(encoding="utf-8")
        hi = (ROOT / "assets/demo-v4-hi.srt").read_text(encoding="utf-8")
        self.assertRegex(kn, r"[\u0c80-\u0cff]")   # Kannada script
        self.assertRegex(hi, r"[\u0900-\u097f]")   # Devanagari script

    def test_storyboard_v4_timing_and_honesty(self):
        doc = (ROOT / "docs/demo-storyboard.md").read_text(encoding="utf-8")
        for stamp in ("0:00–0:20", "0:20–0:55", "0:55–1:20", "1:20–1:45",
                      "1:45–2:05", "2:05–2:25", "2:25–2:45", "2:45–3:00"):
            self.assertIn(stamp, doc)
        for s in ("DRAFT", "simulated replay", "NOT MEASURED",
                  "demo-v4-en.srt", "screenshot-family-v2.png",
                  "make_demo_v4_assets.py"):
            self.assertIn(s, doc)

    def test_v4_images_exist_with_sizes(self):
        from PIL import Image
        expect = {"assets/screenshot-family-v2.png": (1600, 1080),
                  "assets/demo-v4-thumbnail.png": (1280, 720),
                  "assets/demo-v4-poster.png": (1920, 1080)}
        for rel, size in expect.items():
            p = ROOT / rel
            self.assertTrue(p.exists(), rel)
            with Image.open(p) as im:
                self.assertEqual(im.size, size, rel)
            self.assertGreater(p.stat().st_size, 10_000, rel)
        self.assertTrue((ROOT / "scripts/make_demo_v4_assets.py").exists())


if __name__ == "__main__":
    unittest.main()
