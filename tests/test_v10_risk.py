import pathlib, unittest
from app.impact import replay_time_saved
from app.judge import DailyQuota
ROOT = pathlib.Path(__file__).parent.parent
def read(f): return (ROOT/f).read_text()
class RiskFixes(unittest.TestCase):
    def test_quota_10_and_global_budget_alert(self):
        q = DailyQuota(global_limit=10)
        self.assertEqual(q.limit, 10)
        for i in range(8): self.assertTrue(q.check_and_consume(f"10.0.0.{i}")[0])
        self.assertTrue(q.budget_status()["budget_alert"])  # 80%
        q.check_and_consume("10.0.0.9"); q.check_and_consume("10.0.0.10")
        self.assertFalse(q.check_and_consume("10.0.0.11")[0])  # global hard stop
        q2 = DailyQuota()
        for _ in range(10): self.assertTrue(q2.check_and_consume("1.1.1.1")[0])
        self.assertFalse(q2.check_and_consume("1.1.1.1")[0])  # per-IP 10
    def test_78_simulated_label_everywhere(self):
        r = replay_time_saved([{"action":"doctor_approve","token":"T",
            "position_before":14,"position_after":1}])
        self.assertEqual(r["total_saved_min"], 78); self.assertTrue(r["simulated"])
        self.assertIn("SIMULATED REPLAY", r["label"] + r["method"])
        for f in ["README.md","judge.html","docs/demo-storyboard.md",
                  "scripts/make_demo.py","docs/evidence/README.md"]:
            self.assertIn("simulated replay", read(f).lower(), f)
    def test_disclosure_demo_only_no_audio_freeze(self):
        readme = read("README.md")
        for s in ["v6-pre-kickoff","Feature freeze","do not enter/share real medical",
                  "No audio is stored","10 live judge runs"]:
            self.assertIn(s, readme)
        for f in ["judge.html","screens.html","index.html"]:
            self.assertIn("do not share real medical", read(f), f)
            self.assertIn("No audio is stored", read(f), f)
    def test_evidence_and_lighthouse_prep(self):
        ev = read("docs/evidence/README.md")
        for s in ["p90","grep exit=1","Load spec"]: self.assertIn(s, ev)
        self.assertIn('"p90"', read("docs/load-test.json"))
        lh = read("docs/evidence/lighthouse-prep.md")
        self.assertIn("NOT RUN YET", lh); self.assertIn("lighthouse", lh.lower())
if __name__ == "__main__": unittest.main()
