"""BharatVoice Queue test suite — stdlib unittest, no dependencies.

Run: python3 -m unittest discover -s tests -v
Covers language detection, explainable triage, queue ordering, doctor
workflow, SQLite persistence, security roles/rate-limit, Sarvam mock
fallback, dataset integrity and the HTTP API end to end.
"""
import csv, json, os, sys, threading, unittest, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("SARVAM_API_KEY", None)
os.environ.pop("BVQ_REQUIRE_AUTH", None)

from app import sarvam  # noqa: E402
from app.language import detect_lang  # noqa: E402
from app.queue_service import QueueService  # noqa: E402
from app.security import RateLimiter, authorize, clean_text  # noqa: E402
from app.storage import Storage  # noqa: E402
from app.triage import triage  # noqa: E402


class TestLanguage(unittest.TestCase):
    def test_kannada_script(self):
        self.assertEqual(detect_lang("ನನಗೆ ಜ್ವರ ಇದೆ")[0], "kn-IN")

    def test_devanagari_script(self):
        self.assertEqual(detect_lang("मुझे बुखार है")[0], "hi-IN")

    def test_romanised_kannada(self):
        lang, conf, _ = detect_lang("nanage jwara ide, doctor nodabeku")
        self.assertEqual(lang, "kn-IN")
        self.assertGreater(conf, 0.8)

    def test_romanised_hindi(self):
        self.assertEqual(detect_lang("mujhe bukhar hai")[0], "hi-IN")

    def test_english_default(self):
        self.assertEqual(detect_lang("I need an appointment")[0], "en-IN")

    def test_hint_wins(self):
        self.assertEqual(detect_lang("hello", "kn-IN"), ("kn-IN", 1.0, "user selected"))

    def test_invalid_hint_ignored(self):
        self.assertEqual(detect_lang("hello", "xx-XX")[0], "en-IN")


class TestTriage(unittest.TestCase):
    def test_emergency_critical(self):
        r = triage("chest pain, can't breathe")
        self.assertEqual((r["intent"], r["urgency"]), ("emergency", "critical"))
        self.assertTrue(any("Safety rule" in x for x in r["reasons"]))

    def test_kannada_emergency(self):
        self.assertEqual(triage("ಎದೆ ನೋವು ಇದೆ, ಉಸಿರಾಟ ಕಷ್ಟ")["urgency"], "critical")

    def test_hindi_fever_high(self):
        r = triage("मुझे बुखार है")
        self.assertEqual((r["intent"], r["urgency"]), ("fever_illness", "high"))

    def test_child_fever_is_child_care(self):
        self.assertEqual(triage("मेरे बच्चे को तेज बुखार है")["intent"],
                         "child_elderly_care")

    def test_refill_normal(self):
        self.assertEqual(triage("medicine refill due")["urgency"], "normal")

    def test_billing_low(self):
        self.assertEqual(triage("bill payment price")["intent"], "billing")

    def test_unknown_general_low(self):
        r = triage("hello there friend")
        self.assertEqual((r["intent"], r["urgency"]), ("general_enquiry", "low"))

    def test_reasons_always_present(self):
        for text in ["fever", "hello", "chest pain", "bill"]:
            self.assertTrue(triage(text)["reasons"])


class TestQueueService(unittest.TestCase):
    def setUp(self):
        self.svc = QueueService(Storage())

    def test_create_entry_fields(self):
        e = self.svc.create_request("Lakshmi", "ನನಗೆ ಜ್ವರ ಇದೆ, ವೈದ್ಯರನ್ನು ನೋಡಬೇಕು")
        self.assertTrue(e["token"].startswith("BVQ-"))
        self.assertEqual(e["language"], "kn-IN")
        self.assertEqual(e["status"], "waiting")
        self.assertIn("doctor", e["english"].lower())

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            self.svc.create_request("X", "   ")

    def test_critical_jumps_queue(self):
        self.svc.create_request("A", "appointment tomorrow")
        crit = self.svc.create_request("Ravi", "ಎದೆ ನೋವು ಇದೆ, ಉಸಿರಾಟ ಕಷ್ಟ")
        self.assertEqual(self.svc.public_queue()[0]["token"], crit["token"])
        self.assertEqual(crit["position"], 1)
        self.assertEqual(crit["eta_min"], 0)

    def test_approve_callback_in_patient_language(self):
        e = self.svc.create_request("Kavya", "mujhe bukhar hai, doctor ko dikhana hai")
        decided = self.svc.decide(e["id"], "approve")
        self.assertEqual(decided["status"], "approved")
        self.assertIn(e["token"], decided["callback"])
        self.assertTrue(any("\u0900" <= c <= "\u097f" for c in decided["callback"]))

    def test_reject_and_call_and_done(self):
        e = self.svc.create_request("Meera", "medicine refill")
        self.assertEqual(self.svc.decide(e["id"], "reject")["status"], "rejected")
        e2 = self.svc.create_request("Arjun", "मुझे बुखार है")
        self.svc.decide(e2["id"], "approve")
        self.assertEqual(self.svc.decide(e2["id"], "call")["status"], "called")
        self.assertEqual(self.svc.decide(e2["id"], "done")["status"], "done")
        self.assertIsNone(e2["position"])

    def test_invalid_decision_and_missing_entry(self):
        e = self.svc.create_request("A", "fever")
        with self.assertRaises(ValueError):
            self.svc.decide(e["id"], "explode")
        with self.assertRaises(KeyError):
            self.svc.decide("nope", "approve")

    def test_seed_demo_and_metrics(self):
        self.svc.seed_demo(clear=True)
        m = self.svc.metrics()
        self.assertEqual(m["total"], 8)
        self.assertEqual(m["critical_waiting"], 1)
        self.assertEqual(m["by_status"].get("approved"), 2)

    def test_simulate_and_reset(self):
        self.svc.simulate()
        self.assertEqual(self.svc.metrics()["total"], 1)
        self.svc.reset()
        self.assertEqual(self.svc.metrics()["total"], 0)

    def test_audit_trail_recorded(self):
        e = self.svc.create_request("A", "fever")
        self.svc.decide(e["id"], "approve")
        actions = [a["action"] for a in self.svc.audit_trail]
        self.assertIn("doctor_approve", actions)
        self.assertIn("request_created", actions)

    def test_venue_validation(self):
        e = self.svc.create_request("A", "fever", venue="moon")
        self.assertEqual(e["venue"], "clinic")


class TestStorage(unittest.TestCase):
    def test_persistence_round_trip(self):
        storage = Storage()
        svc = QueueService(storage)
        e = svc.create_request("Lakshmi", "ನನಗೆ ಜ್ವರ ಇದೆ")
        svc2 = QueueService(storage)
        self.assertEqual(len(svc2.queue), 1)
        self.assertEqual(svc2.queue[0]["token"], e["token"])
        self.assertTrue(svc2.audit_trail)

    def test_counts_and_clear(self):
        storage = Storage()
        svc = QueueService(storage)
        svc.seed_demo(clear=True)
        self.assertEqual(sum(storage.counts().values()), 8)
        storage.clear()
        self.assertEqual(storage.counts(), {})


class TestSecurity(unittest.TestCase):
    def test_demo_mode_open(self):
        self.assertTrue(authorize({}, "approve")[0])

    def test_auth_mode_requires_doctor(self):
        os.environ["BVQ_REQUIRE_AUTH"] = "1"
        try:
            self.assertFalse(authorize({"X-Role": "patient"}, "approve")[0])
            self.assertTrue(authorize({"X-Role": "doctor"}, "approve")[0])
            self.assertTrue(authorize({"X-Role": "patient"}, "request")[0])
            self.assertFalse(authorize({"X-Role": "hacker"}, "request")[0])
        finally:
            os.environ.pop("BVQ_REQUIRE_AUTH", None)

    def test_rate_limiter(self):
        limiter = RateLimiter(limit=3, window_sec=60)
        self.assertTrue(all(limiter.allow("1.2.3.4", now=1000 + i)
                            for i in range(3)))
        self.assertFalse(limiter.allow("1.2.3.4", now=1003))
        self.assertTrue(limiter.allow("5.6.7.8", now=1003))
        self.assertTrue(limiter.allow("1.2.3.4", now=2000))

    def test_clean_text(self):
        self.assertEqual(clean_text("  a   b\n c "), "a b c")
        self.assertEqual(len(clean_text("x" * 900)), 500)


class TestSarvamMock(unittest.TestCase):
    def test_mock_mode_without_key(self):
        self.assertFalse(sarvam.is_live())

    def test_mock_translate_known_phrase(self):
        text, engine = sarvam.translate("मुझे बुखार है, डॉक्टर को दिखाना है",
                                        "hi-IN", "en-IN")
        self.assertIn("fever", text.lower())
        self.assertIn("mock", engine)

    def test_same_language_noop(self):
        self.assertEqual(sarvam.translate("hello", "en-IN", "en-IN")[0], "hello")

    def test_tts_mock_fallback(self):
        audio, engine = sarvam.tts("hello", "en-IN")
        self.assertIsNone(audio)
        self.assertIn("mock", engine)


class TestDataset(unittest.TestCase):
    def test_dataset_size_and_labels(self):
        path = ROOT / "data" / "synthetic_requests.csv"
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        self.assertGreaterEqual(len(rows), 5000)
        self.assertEqual({r["language"] for r in rows},
                         {"kn-IN", "hi-IN", "en-IN"})
        self.assertEqual(len({r["intent"] for r in rows}), 8)

    def test_evaluation_report_exists(self):
        report = json.loads((ROOT / "docs" / "evaluation-report.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual(report["critical_recall"], 1.0)
        self.assertGreater(report["intent_accuracy"], 0.9)


class TestHttpApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import server as server_module
        cls.service = QueueService(Storage())
        cls.service.seed_demo(clear=True)
        cls.httpd = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            server_module.make_handler(cls.service, RateLimiter(1000)))
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def call(self, path, payload=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())

    def test_health(self):
        status, body = self.call("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        self.assertEqual(body["models"]["stt"], "saaras:v4")

    def test_request_decide_flow(self):
        status, body = self.call("/api/request", {
            "name": "Test", "text": "nanage jwara ide, doctor nodabeku"})
        self.assertEqual(status, 201)
        entry = body["entry"]
        self.assertEqual(entry["language"], "kn-IN")
        status, body = self.call(f"/api/decide/{entry['id']}",
                                 {"decision": "approve"})
        self.assertEqual(body["entry"]["status"], "approved")
        self.assertIn(entry["token"], body["entry"]["callback"])

    def test_queue_and_stats(self):
        _, body = self.call("/api/queue")
        self.assertGreaterEqual(len(body["queue"]), 8)
        _, stats = self.call("/api/stats")
        self.assertIn("by_urgency", stats["metrics"])

    def test_empty_request_400(self):
        try:
            self.call("/api/request", {"name": "X", "text": ""})
            self.fail("expected HTTP 400")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 400)


if __name__ == "__main__":
    unittest.main()
