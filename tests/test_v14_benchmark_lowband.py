"""v14: benchmark harness honesty + low-bandwidth mode.

No live key, no Whisper model in CI: both engines must report
NOT MEASURED with reasons and no invented metrics/winner. A labelled
test-double engine proves the harness maths only.
"""
import csv, json, os, pathlib, tempfile, threading, unittest
import urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

from app.family import family_checkin
from app.lowband import (OfflineQueue, compressed_payload, lowband_package,
                         minimal_payload, sms_segments, sms_summary)
from eval.benchmark import (SarvamEngine, WhisperSmallEngine, compare,
                            main as benchmark_main, run_benchmark,
                            summarize_engine)

ROWS = [
    # audio, transcript, lang, red_flag, consent
    ("a.wav", "I have chest pain", "en-IN", "1", "yes"),
    ("b.wav", "Naanu chennagiddini", "kn-IN", "0", "yes"),
    ("c.wav", "secret clip", "en-IN", "0", "no"),       # no consent: skip
    ("gone.wav", "missing audio", "hi-IN", "0", "yes"),  # missing: skip
]


def make_manifest(tmp):
    for name, *_ in ROWS[:3]:
        (pathlib.Path(tmp) / name).write_bytes(b"RIFFfake")
    manifest = pathlib.Path(tmp) / "voices.csv"
    with open(manifest, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["audio_path", "transcript", "language", "english",
                    "urgency", "red_flag", "speaker", "noise", "consent"])
        for audio, text, lang, rf, consent in ROWS:
            w.writerow([str(pathlib.Path(tmp) / audio), text, lang, text,
                        "normal", rf, "s1", "no", consent])
    return str(manifest)


class FakeEngine:
    """Test double: returns the reference text, labelled as fake.
    Proves WER/red-flag aggregation; never a real accuracy claim."""
    name = "fake-test-double"

    def __init__(self, transcripts):
        self.transcripts = transcripts

    def availability(self):
        return True, "test double"

    def transcribe(self, audio_path, language):
        return {"transcript": self.transcripts[pathlib.Path(audio_path).name],
                "language": language, "latency_ms": 10.0,
                "engine": "fake"}


class BenchmarkHonesty(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.manifest = make_manifest(self.tmp.name)
        env = mock.patch.dict(os.environ, {}, clear=False)
        env.start()
        os.environ.pop("SARVAM_API_KEY", None)
        os.environ.pop("WHISPER_MODEL_PATH", None)
        self.addCleanup(env.stop)
        self.addCleanup(self.tmp.cleanup)

    def test_dry_run_plan_no_metrics(self):
        r = run_benchmark(self.manifest, dry=True)
        self.assertTrue(r["dry_run"])
        self.assertEqual(r["clips_ready"], 2)
        self.assertEqual(r["skipped"], {"no_consent": 1, "missing_audio": 1})
        self.assertEqual(r["clips_per_language"], {"en-IN": 1, "kn-IN": 1})
        for eng in r["engines"].values():
            self.assertIn("NOT MEASURED", eng["status"])
            self.assertFalse(eng["available"])
            self.assertNotIn("overall", eng)  # no invented numbers
        self.assertEqual(r["comparison"]["status"], "NOT MEASURED")

    def test_no_key_no_model_both_not_measured(self):
        r = run_benchmark(self.manifest)
        self.assertIn("NOT MEASURED", r["status"])
        sarvam = r["engines"][SarvamEngine.name]
        whisper = r["engines"][WhisperSmallEngine.name]
        self.assertIn("SARVAM_API_KEY", sarvam["reason"])
        self.assertIn("WHISPER_MODEL_PATH", whisper["reason"])
        self.assertEqual(r["comparison"]["status"], "NOT MEASURED")
        self.assertNotIn("lower_is_better", r["comparison"])

    def test_whisper_bad_model_path_not_measured(self):
        with mock.patch.dict(os.environ,
                             {"WHISPER_MODEL_PATH": "/nope/small.pt"}):
            ok, reason = WhisperSmallEngine().availability()
        self.assertFalse(ok)
        self.assertIn("not a file", reason)

    def test_fake_engine_measures_wer_cer_redflag_per_lang(self):
        fake = FakeEngine({"a.wav": "I have chest pain",
                           "b.wav": "Naanu chennagiddini"})
        r = run_benchmark(self.manifest, engines=[fake])
        s = r["engines"]["fake-test-double"]
        self.assertEqual(s["status"], "measured")
        self.assertEqual(s["overall"]["wer"], 0.0)
        self.assertEqual(s["overall"]["cer"], 0.0)
        self.assertEqual(s["overall"]["red_flag_recall"], "1/1")
        self.assertEqual(s["overall"]["false_escalation_rate"], 0.0)
        self.assertEqual(s["overall"]["latency_median_ms"], 10.0)
        self.assertEqual(set(s["per_language"]), {"en-IN", "kn-IN"})
        # One engine only: still no comparison winner.
        self.assertEqual(r["comparison"]["status"], "NOT MEASURED")

    def test_summarize_and_compare_pure(self):
        rec = lambda lang, wer_, rf_t, rf_p, lat: {
            "language": lang, "wer": wer_, "cer": wer_ / 2,
            "red_flag_truth": rf_t, "red_flag_pred": rf_p,
            "escalated": rf_p, "latency_ms": lat}
        a = summarize_engine([rec("kn-IN", 0.1, True, True, 100),
                              rec("kn-IN", 0.3, False, False, 300)])
        b = summarize_engine([rec("kn-IN", 0.2, True, False, 50),
                              rec("kn-IN", 0.2, False, False, 50)])
        self.assertEqual(a["per_language"]["kn-IN"]["wer"], 0.2)
        self.assertEqual(a["overall"]["red_flag_recall"], "1/1")
        c = compare({"A": a, "B": b})
        self.assertEqual(c["status"], "measured")
        self.assertEqual(c["lower_is_better"]["latency_median_ms"], "B")
        self.assertEqual(c["red_flag_recall"], {"A": "1/1", "B": "0/1"})
        self.assertEqual(compare({"A": a, "B": {"status": "NOT MEASURED"}})
                         ["status"], "NOT MEASURED")
        self.assertEqual(summarize_engine([])["status"], "NOT MEASURED")

    def test_cli_dry_writes_report_exit_0(self):
        out = pathlib.Path(self.tmp.name) / "docs"
        rc = benchmark_main(["--manifest", self.manifest, "--dry",
                             "--out-dir", str(out)])
        self.assertEqual(rc, 0)
        report = json.loads((out / "benchmark-report.json").read_text())
        self.assertTrue(report["dry_run"])
        self.assertIn("NOT MEASURED",
                      (out / "benchmark-report.md").read_text())


class LowBand(unittest.TestCase):
    def test_sms_under_160_and_emergency_keeps_112(self):
        routine = sms_summary("Amma", "I am fine, I ate, walked a little",
                              "kn-IN", "routine")
        self.assertLess(len(routine), 160)
        self.assertIn("ROUTINE", routine)
        emergency = sms_summary("Amma", "chest pain " * 60, "kn-IN",
                                "emergency")
        self.assertLess(len(emergency), 160)
        self.assertIn("112", emergency)
        self.assertIn("...", emergency)
        huge_name = sms_summary("X" * 500, "y" * 500, "en-IN", "call_now")
        self.assertLess(len(huge_name), 160)
        self.assertIn("CALL AMMA NOW", huge_name)

    def test_sms_segments_gsm_vs_ucs2(self):
        self.assertEqual(sms_segments("hello")["segments"], 1)
        self.assertEqual(sms_segments("hello")["encoding"], "GSM-7")
        kn = sms_segments("ಧನ್ಯವಾದ ಅಮ್ಮ " * 10)
        self.assertEqual(kn["encoding"], "UCS-2")
        self.assertGreater(kn["segments"], 1)

    def test_compressed_payload_estimate(self):
        payload = {"t": "family update " * 40, "e": "routine"}
        size = compressed_payload(payload)
        self.assertLess(size["gzip_bytes"], size["raw_bytes"])
        self.assertLess(size["ratio"], 1)
        self.assertIn("2g_edge", size["est_seconds"])
        self.assertIn("not measured", size["estimate_note"])

    def test_lowband_package_from_checkin(self):
        checkin = family_checkin("Nanage ede novu, usiru kashta",
                                 "chest pain, breathing difficulty",
                                 "kn-IN", consent=True)
        pkg = lowband_package(checkin, online=False)
        self.assertTrue(pkg["sms_under_160"])
        self.assertIn("112", pkg["sms_summary"])
        self.assertTrue(pkg["queued_offline"])
        self.assertIn("simulated", pkg["delivery"])
        self.assertEqual(set(minimal_payload(checkin)),
                         {"n", "l", "e", "p", "t", "s", "c"})

    def test_offline_queue_dedupe_flush_retry_dead(self):
        q = OfflineQueue(max_attempts=2)
        cid, deduped = q.enqueue({"name": "Amma", "text": "fine",
                                  "client_id": "c1"})
        self.assertEqual((cid, deduped), ("c1", False))
        self.assertEqual(q.enqueue({"text": "fine", "client_id": "c1"}),
                         ("c1", True))
        q.enqueue({"text": "tired", "client_id": "c2"})
        # c1 syncs, c2 fails twice -> dead letter, never dropped silently
        send = lambda item: item["client_id"] == "c1"
        r1 = q.flush(send)
        self.assertEqual((r1["synced"], r1["still_pending"]), (1, 1))
        r2 = q.flush(send)
        self.assertEqual(r2["still_pending"], 0)
        self.assertEqual([d["client_id"] for d in q.dead_letters()], ["c2"])
        self.assertIn("queued_offline_at", q.dead_letters()[0])

    def test_offline_queue_persistence_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(pathlib.Path(tmp) / "queue.json")
            OfflineQueue(path).enqueue({"text": "fine", "client_id": "c9"})
            reopened = OfflineQueue(path)
            self.assertEqual([i["client_id"] for i in reopened.pending()],
                             ["c9"])
            reopened.flush(lambda item: True)
            self.assertEqual(OfflineQueue(path).pending(), [])


class LowBandAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import server as server_mod
        from app.queue_service import QueueService
        from app.security import RateLimiter
        cls.httpd = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            server_mod.make_handler(QueueService(), RateLimiter(1000)))
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def _json(self, path, body=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read())

    def test_checkin_lowband_flag_and_health_note(self):
        r = self._json("/api/family/checkin",
                       {"scenario": "amma_redflag_kn", "consent": True,
                        "lowband": True, "online": False})
        self.assertLess(len(r["lowband"]["sms_summary"]), 160)
        self.assertIn("112", r["lowband"]["sms_summary"])
        self.assertTrue(r["lowband"]["queued_offline"])
        self.assertGreater(r["lowband"]["payload_size"]["gzip_bytes"], 0)
        plain = self._json("/api/family/checkin",
                           {"scenario": "amma_routine_kn", "consent": True})
        self.assertNotIn("lowband", plain)
        health = self._json("/api/health")
        self.assertEqual(health["lowband"]["sms_limit_chars"], 160)
        self.assertIn("NOT MEASURED", health["benchmark"])


if __name__ == "__main__":
    unittest.main()
