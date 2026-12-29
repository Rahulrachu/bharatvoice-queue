import json, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"scripts"))
from ingest_voices import ingest, sniff
def clip(d, name, seed=b"x"):
    p = pathlib.Path(d)/name; p.write_bytes(b"RIFF"+seed*3000); return p
class Ingest(unittest.TestCase):
    def test_catalog_36(self):
        c = json.loads((ROOT/"data/prompt_catalog.json").read_text())
        self.assertEqual([len(v) for v in c.values()], [12,12,12])
        self.assertEqual(sum(p[3] for v in c.values() for p in v), 6)
    def test_solo36_ready_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            for lang in ("kn","hi","en"):
                for i in range(1,13): clip(d, f"{lang}_s1_{i:02d}.wav", f"{lang}{i}".encode())
            r, rows = ingest(d, "yes")
            self.assertEqual((r["clips"], r["red_flag_clips"], r["missing_solo36"]), (36, 6, []))
            self.assertTrue(r["ready_for_eval"]); self.assertEqual(len(rows), 36)
    def test_rejects_fake_dup_badname_noconsent(self):
        with tempfile.TemporaryDirectory() as d:
            clip(d,"kn_s1_01.wav"); clip(d,"kn_s1_02.wav")  # duplicate content
            pathlib.Path(d,"hello.wav").write_bytes(b"RIFF"+b"y"*3000)
            pathlib.Path(d,"hi_s1_01.wav").write_bytes(b"not audio at all"*300)
            r,_ = ingest(d, "no")
            self.assertEqual(r["clips"],1); self.assertFalse(r["ready_for_eval"])
            self.assertGreaterEqual(len(r["problems"]),3)
    def test_sniff(self): self.assertEqual(sniff(b"RIFFxxxx"),"wav"); self.assertIsNone(sniff(b"junk"))
if __name__=="__main__": unittest.main()
