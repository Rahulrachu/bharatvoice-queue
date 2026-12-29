import os, unittest
os.environ.pop("SARVAM_API_KEY", None)
from app.queue_service import QueueService
from app.sarvam_products import MODELS, SarvamStack
from app.sms import sms_token
from app.storage import Storage
from scripts.metrics import token_f1, wer


class V4Tests(unittest.TestCase):
    def setUp(self):
        self.svc = QueueService(Storage(":memory:"))

    def test_four_products_current_models(self):
        self.assertEqual(MODELS["stt"], "saaras:v4")       # not deprecated Saarika
        self.assertEqual(MODELS["llm"], "sarvam-105b")     # not removed Sarvam-M
        self.assertEqual(MODELS["translate"], "mayura:v1")
        self.assertTrue(MODELS["tts"].startswith("bulbul:"))
        self.assertEqual(len(SarvamStack().describe()["products"]), 4)

    def test_mock_intake_suggestion_and_sms(self):
        e = self.svc.create_request("Lakshmi", "nanage jwara ide")
        self.assertIn(e["ai_suggestion"]["urgency"],
                      ("critical", "high", "normal", "low"))
        self.assertIn(e["token"], e["sms_token"])
        self.assertLessEqual(len(e["sms_token"]), 160)
        self.assertIsNone(e["human_decision"])  # AI never auto-decides

    def test_critical_wins_and_audit_human_decision(self):
        e = self.svc.create_request("Ravi", "chest pain, breathing difficulty")
        self.assertEqual(e["ai_suggestion"]["urgency"], "critical")
        self.svc.decide(e["id"], "approve", "staff ok")
        audit = self.svc.audit_trail[0]
        self.assertEqual(audit["human_decision"]["decision"], "approve")
        self.assertEqual(audit["ai_suggestion"]["urgency"], "critical")

    def test_sms_languages(self):
        for lang in ("kn-IN", "hi-IN", "en-IN"):
            msg = sms_token({"language": lang, "name": "A", "token": "BVQ-1",
                             "position": 1, "eta_min": 5})
            self.assertIn("BVQ-1", msg)

    def test_metrics_math(self):
        self.assertEqual(wer("a b c", "a b c"), 0)
        self.assertAlmostEqual(wer("a b c", "a x c"), 1 / 3)
        self.assertEqual(token_f1("fever today", "fever today"), 1.0)


if __name__ == "__main__":
    unittest.main()
