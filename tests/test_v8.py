"""v8 first-place addons: Judge Mode, 14->1, close loop, elder kiosk."""
import json, pathlib, threading, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer

from app.close_loop import check_digits, digit_sequences
from app.impact import replay_time_saved
from app.judge import SCENARIOS, DailyQuota, fallback_payload, recorded_live_evidence
from app.queue_service import QueueService
from app.storage import Storage
import server as server_mod

ROOT = pathlib.Path(__file__).parent.parent


def fresh():
    return QueueService(Storage(":memory:"))


class TestJudgeQuota(unittest.TestCase):
    def test_20_per_ip_per_day(self):
        q = DailyQuota(limit=20)
        for i in range(20):
            ok, remaining, limit = q.check_and_consume("1.2.3.4")
            self.assertTrue(ok); self.assertEqual(remaining, 19 - i)
        ok, remaining, _ = q.check_and_consume("1.2.3.4")
        self.assertFalse(ok); self.assertEqual(remaining, 0)
        ok, _, _ = q.check_and_consume("5.6.7.8")  # other IP unaffected
        self.assertTrue(ok)

    def test_three_scenarios(self):
        self.assertEqual(len(SCENARIOS), 3)
        self.assertIn("redflag-hi", SCENARIOS)

    def test_fallback_never_silent_mock(self):
        payload = fallback_payload("quota")
        self.assertIn(payload["mode"],
                      ("RECORDED_LIVE", "RECORDED_LIVE_UNAVAILABLE"))
        self.assertTrue(payload["banner"])
        if not recorded_live_evidence():
            self.assertEqual(payload["mode"], "RECORDED_LIVE_UNAVAILABLE")
            self.assertIn("not live proof", payload["banner"])


class TestFourteenToOne(unittest.TestCase):
    def test_redflag_arrives_14_moves_only_on_approve(self):
        s = fresh(); s.seed_judge_queue(ahead=13)
        sc = SCENARIOS["redflag-hi"]
        e = s.create_request(sc["name"], sc["text"], sc["language"],
                             source="judge")
        self.assertEqual(e["fifo_position"], 14)
        self.assertEqual(e["urgency"], "critical")
        # Before approval: no time saved credited yet.
        self.assertEqual(s.time_saved()["total_saved_min"], 0)
        s.decide(e["id"], "approve")
        self.assertEqual(e["position"], 1)
        saved = s.time_saved()
        self.assertEqual(saved["total_saved_min"], 13 * 6)  # 78 min
        self.assertEqual(saved["events"][0]["from"], 14)
        self.assertEqual(saved["events"][0]["to"], 1)

    def test_replay_is_pure_audit(self):
        audit = [{"action": "doctor_approve", "token": "BVQ-1",
                  "position_before": 14, "position_after": 1},
                 {"action": "request_created", "token": "BVQ-2",
                  "position_before": 9, "position_after": 1}]
        self.assertEqual(replay_time_saved(audit)["total_saved_min"], 78)


class TestCloseLoop(unittest.TestCase):
    def test_digit_check_indic_digits(self):
        self.assertEqual(digit_sequences("५ दिन, ೧೫"), ["5", "15"])
        self.assertTrue(check_digits("5 days", "५ दिन")["ok"])
        self.assertFalse(check_digits("5 days", "3 दिन")["ok"])

    def test_slip_issued_when_digits_survive(self):
        s = fresh()
        e = s.create_request("Elder", "sugar tablets refill", "en-IN")
        out = s.close_loop(e["id"], "Take 1 tablet twice daily for 5 days")
        self.assertFalse(out["blocked"])
        self.assertEqual(out["slip"]["digit_check"]["source_digits"], ["1", "5"])
        self.assertIn("english", out["slip"]); self.assertIn("patient_text", out["slip"])

    def test_mismatch_blocks_and_audits(self):
        s = fresh()
        e = s.create_request("Elder", "sugar tablets refill", "hi-IN")
        bad = lambda t, src, dst: {"text": "3 गोली 2 दिन", "engine": "test"}
        out = s.close_loop(e["id"], "Take 1 tablet for 5 days", translator=bad)
        self.assertTrue(out["blocked"]); self.assertIsNone(out["slip"])
        self.assertTrue(any(a["action"] == "close_loop_blocked_digit_mismatch"
                            for a in s.audit_trail))


class TestJudgeAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = fresh()
        cls.quota = DailyQuota(limit=2)
        handler = server_mod.make_handler(cls.service, judge_quota=cls.quota)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def call(self, path, payload=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_judge_run_quota_and_fallback(self):
        code, d = self.call("/api/judge/run", {"scenario": "redflag-hi"})
        self.assertEqual(code, 201)
        self.assertEqual(d["entry"]["fifo_position"], 14)
        self.assertIn(d["mode"], ("LIVE", "MOCK"))
        if d["mode"] == "MOCK":
            self.assertIn("not live proof", d["banner"])  # never silent
        self.call("/api/judge/run", {"scenario": "routine-kn"})
        code, d = self.call("/api/judge/run", {"scenario": "elder-en"})
        self.assertEqual(code, 429)  # quota=2 in this test server
        self.assertIn(d["mode"], ("RECORDED_LIVE", "RECORDED_LIVE_UNAVAILABLE"))
        self.assertTrue(d["banner"])

    def test_health_quota_and_time_saved(self):
        code, h = self.call("/api/health")
        self.assertEqual(h["judge_quota_limit"], 2)
        self.assertEqual(len(h["judge_scenarios"]), 3)
        code, ts = self.call("/api/time-saved")
        self.assertEqual(ts["consult_min"], 6)


class TestPagesAndDeploy(unittest.TestCase):
    def test_judge_page(self):
        html = (ROOT / "judge.html").read_text()
        for needle in ("Judge Mode", "14 → 1", "Approve as staff",
                       "digit-check", "🎙️"):
            self.assertIn(needle, html)

    def test_elder_kiosk(self):
        html = (ROOT / "screens.html").read_text()
        for needle in ("body.elder{font-size:24px}", "font-size:28px",
                       "ಕನ್ನಡ", "हिन्दी", "micBtn", "190px"):
            self.assertIn(needle, html)
        self.assertNotIn("SIMULATED SMS", html)  # SMS cut from kiosk/demo

    def test_render_config_key_server_side(self):
        yaml = (ROOT / "render.yaml").read_text()
        self.assertIn("SARVAM_API_KEY", yaml)
        self.assertIn("sync: false", yaml)
        self.assertIn("BVQ_JUDGE_DAILY_LIMIT", yaml)
        self.assertNotIn("sk_", yaml)


if __name__ == "__main__":
    unittest.main()
