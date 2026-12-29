import json, os, subprocess, sys, unittest
ROOT = os.path.join(os.path.dirname(__file__), "..")

class TestV6(unittest.TestCase):
    def test_live_proof_mock_honest_no_key_leak(self):
        env = {k: v for k, v in os.environ.items() if k != "SARVAM_API_KEY"}
        r = subprocess.run([sys.executable, "scripts/live_proof.py", "--mock-ok"],
                           cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        rep = json.load(open(os.path.join(ROOT, "docs/live-proof.json")))
        self.assertEqual(rep["mode"], "MOCK"); self.assertFalse(rep["key_present"])
        self.assertEqual(len(rep["steps"]), 6)
        self.assertTrue(all(s["status"] == "ok" for s in rep["steps"]))

    def test_demo_scenes_150s_labelled(self):
        sys.path.insert(0, ROOT)
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "make_demo", os.path.join(ROOT, "scripts/make_demo.py"))
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        self.assertEqual(sum(s[0] for s in m.SCENES), 150)
        labels = " ".join(s[4] for s in m.SCENES)
        self.assertIn("SIMULATED VOICE", labels)  # SMS scene cut per Hark first-place prompt

    def test_readme_live_mock_banner_and_track(self):
        readme = open(os.path.join(ROOT, "README.md")).read()
        self.assertIn("LIVE vs MOCK", readme); self.assertIn("live_proof.py", readme)
        self.assertIn("TBD — lock", readme)

if __name__ == "__main__":
    unittest.main()
