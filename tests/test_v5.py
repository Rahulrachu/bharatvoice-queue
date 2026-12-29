import os, pathlib, unittest
os.environ.pop("SARVAM_API_KEY", None)
from app.queue_service import QueueService
from app.safety import DISCLAIMER, safety_check
from app.sms import sms_token
from app.storage import Storage
from app.triage import triage

ROOT = pathlib.Path(__file__).parent.parent


class V5Tests(unittest.TestCase):
    def setUp(self):
        self.svc = QueueService(Storage(":memory:"))

    def test_red_flags_critical_all_languages(self):
        for text in ("chest pain", "ede novu, usiru kashta", "ಎದೆ ನೋವು ಇದೆ",
                     "छाती में दर्द, सांस नहीं", "unconscious, behosh",
                     "snake bite", "pregnant bleeding"):
            r = triage(text)
            self.assertEqual(r["urgency"], "critical", text)
            self.assertTrue(r["safety"]["red_flags"], text)
            self.assertFalse(r["safety"]["diagnosis"])

    def test_escalate_on_doubt_never_low(self):
        self.assertEqual(triage("I feel very sick")["urgency"], "high")
        self.assertEqual(triage("my baby has fever")["urgency"], "high")
        self.assertEqual(triage("bill payment please")["urgency"], "low")

    def test_ai_suggests_staff_decide_disclaimer(self):
        e = self.svc.create_request("Ravi", "chest pain, breathing difficulty")
        self.assertEqual(e["ai_suggestion"]["urgency"], "critical")
        self.assertIsNone(e["human_decision"])
        self.assertIn("Not a diagnosis", e["disclaimer"])
        self.assertIn("112", DISCLAIMER["en-IN"])

    def test_sms_labelled_simulated(self):
        msg = sms_token({"language": "en-IN", "name": "A", "token": "BVQ-1",
                         "position": 1, "eta_min": 5})
        self.assertTrue(msg.startswith("[SIMULATED SMS]"))
        self.assertLessEqual(len(msg), 160)
        e = self.svc.create_request("Asha", "fever")
        self.assertTrue(e["sms_simulated"])

    def test_honest_docs_and_kit(self):
        readme = (ROOT / "README.md").read_text()
        self.assertIn("NOT MEASURED YET", readme)
        self.assertIn("rule regression", readme.lower())
        self.assertIn("SIMULATED", readme)
        self.assertIn("pre-kickoff", readme.lower())
        for f in ("docs/real-voice-recording-kit.md", "docs/demo-storyboard.md",
                  "data/voices_template.csv"):
            self.assertTrue((ROOT / f).exists(), f)
        screens = (ROOT / "screens.html").read_text()
        self.assertIn("Not a diagnosis", screens)
        # v8: SMS scene cut from kiosk/demo; simulated label stays in docs+API
        self.assertNotIn("SIMULATED SMS", screens)


if __name__ == "__main__":
    unittest.main()
