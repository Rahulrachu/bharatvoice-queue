import json, os, subprocess, sys, unittest
ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)


class TestEval(unittest.TestCase):
    def test_wer_cer(self):
        from eval.real_eval import wer, cer, token_f1
        self.assertEqual(wer("i have fever", "i have fever"), 0)
        self.assertAlmostEqual(wer("i have fever", "i have"), 1 / 3)
        self.assertEqual(cer("abc", "abc"), 0)
        self.assertGreater(token_f1("fever doctor", "fever"), 0)

    def test_summarize_redflag_latency(self):
        from eval.real_eval import summarize
        rec = lambda **kw: {**{"language": "kn-IN", "wer": 0.1, "cer": 0.05,
            "lang_ok": True, "red_flag_truth": False, "red_flag_pred": False,
            "escalated": False, "urgency_truth": "high",
            "urgency_pred": "high", "translation_f1": 0.8, "speaker": "s1",
            "audio_path": "a.wav", "ref": "x", "hyp": "x",
            "latency_ms": {"stt": 100, "translate": 50, "total": 150}}, **kw}
        r = summarize([rec(), rec(red_flag_truth=True, red_flag_pred=True,
                                   escalated=True, urgency_truth="critical",
                                   urgency_pred="critical"),
                       rec(wer=0.9, escalated=True)])
        self.assertEqual(r["red_flag_recall"], "1/1")
        self.assertEqual(r["false_escalation_rate"], 0.5)
        self.assertEqual(r["latency"]["total"]["median_ms"], 150)
        self.assertEqual(len(r["failure_cases"]), 1)

    def test_eval_not_measured_without_key(self):
        env = {k: v for k, v in os.environ.items() if k != "SARVAM_API_KEY"}
        r = subprocess.run([sys.executable, "eval/real_eval.py"], cwd=ROOT,
                           env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("NOT MEASURED", r.stdout)


class TestFailures(unittest.TestCase):
    def test_bad_key_timeout(self):
        from app.failures import classify_error
        class E(Exception):
            code = 401
        self.assertEqual(classify_error(E("unauthorized"))["kind"], "bad_key")
        self.assertEqual(classify_error(TimeoutError("timed out"))["kind"],
                         "timeout")

    def test_repeat_max2_then_staff(self):
        from app.failures import repeat_policy
        self.assertEqual(repeat_policy(0.3, 0)["action"], "repeat")
        self.assertEqual(repeat_policy(0.3, 1)["action"], "repeat")
        self.assertEqual(repeat_policy(0.3, 2)["action"], "staff_handoff")
        self.assertEqual(repeat_policy(0.9, 0)["action"], "continue")

    def test_tamil_staff_handoff(self):
        from app.failures import language_gate
        self.assertFalse(language_gate("ta-IN")["supported"])
        self.assertEqual(language_gate("ta-IN")["action"], "staff_handoff")
        self.assertTrue(language_gate("kn-IN")["supported"])


class TestLiveRunBadge(unittest.TestCase):
    def test_live_run_mock_jsonl_redacted(self):
        env = {k: v for k, v in os.environ.items() if k != "SARVAM_API_KEY"}
        r = subprocess.run([sys.executable, "scripts/live_run.py", "--mock-ok"],
                           cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = open(os.path.join(ROOT, "evidence/live-run.jsonl")).readlines()
        last = [json.loads(x) for x in lines[-6:]]
        self.assertTrue(all(l["mode"] == "MOCK" for l in last))
        self.assertTrue(all("latency_ms" in l for l in last))

    def test_badge_and_playbook_present(self):
        self.assertIn("modeBadge", open(os.path.join(ROOT, "screens.html")).read())
        self.assertIn("MODE: MOCK", open(os.path.join(ROOT, "index.html")).read())
        self.assertIn("mode_badge", open(os.path.join(ROOT, "server.py")).read())
        self.assertTrue(os.path.exists(os.path.join(
            ROOT, "docs/hark-9-playbook.md")))
        kit = open(os.path.join(ROOT, "docs/real-voice-recording-kit.md")).read()
        self.assertIn("108 clips", kit); self.assertIn("12 prompts", kit)


if __name__ == "__main__":
    unittest.main()
