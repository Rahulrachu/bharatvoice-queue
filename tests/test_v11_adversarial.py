"""v11 adversarial tests: safety negation/substring traps, latency
budget honesty, evidence-pack derivation. Each case here failed or was
unprovable before v11 (e.g. "benefits" -> seizure "fits" -> critical).
"""
import json
import pathlib
import tempfile
import unittest

from app.latency import assess_latency
from app.queue_service import QueueService
from app.safety import safety_check
from app.storage import Storage
from app.triage import triage
from scripts.evidence_pack import build_pack, verify_pack

ROOT = pathlib.Path(__file__).parent.parent


class SafetyAdversarialTests(unittest.TestCase):
    def test_substring_traps_do_not_flag(self):
        for text in ("I need a benefits letter", "outfits for the festival",
                     "border office parcel", "childhood photo print"):
            r = safety_check(text)
            self.assertEqual(r["red_flags"], [], text)
            self.assertIsNone(r["urgency_floor"], text)

    def test_negation_english(self):
        r = safety_check("no chest pain, just fever")
        self.assertEqual(r["red_flags"], [])
        self.assertIn("chest pain", r["negated_phrases"])
        self.assertEqual(triage("no chest pain, medicine refill")["urgency"],
                         "normal")

    def test_negation_romanised_kn_hi(self):
        for text in ("ede novu illa, jwara ide",
                     "seene mein dard nahi hai",
                     "seene me dard nahi"):
            self.assertEqual(safety_check(text)["red_flags"], [], text)

    def test_negation_native_script(self):
        self.assertEqual(safety_check("ಎದೆ ನೋವು ಇಲ್ಲ")["red_flags"], [])
        self.assertEqual(safety_check("छाती में दर्द नहीं है")["red_flags"], [])
        self.assertIn("chest_pain",
                      safety_check("ಎದೆ ನೋವು ಇದೆ")["red_flags"])

    def test_negated_plus_real_flag_still_critical(self):
        r = safety_check("no chest pain but breathing difficulty")
        self.assertEqual(r["urgency_floor"], "critical")
        self.assertIn("breathing", r["red_flags"])

    def test_pain_not_stopping_is_not_negation(self):
        # "nahi ruk raha" = not stopping; must stay critical.
        r = safety_check("chest pain nahi ruk raha hai")
        self.assertEqual(r["urgency_floor"], "critical")

    def test_negation_for_other_symptom_does_not_cancel(self):
        self.assertEqual(
            safety_check("no fever and chest pain")["urgency_floor"],
            "critical")
        self.assertEqual(
            safety_check("no, chest pain is severe")["urgency_floor"],
            "critical")

    def test_normalisation_variants(self):
        for text in ("CHEST-PAIN!!", "chest  pain", "can’t breathe",
                     "chest\u200b pain", "pain in my chest"):
            self.assertEqual(safety_check(text)["urgency_floor"],
                             "critical", text)

    def test_patient_phrasing_variants(self):
        for text, cat in (("snakebite on leg", "trauma"),
                          ("he passed out", "consciousness"),
                          ("I want to die", "self_harm"),
                          ("difficulty breathing since morning", "breathing"),
                          ("pregnant and bleeding", "obstetric"),
                          ("seizures since morning", "neuro")):
            self.assertIn(cat, safety_check(text)["red_flags"], text)

    def test_routine_and_doubt_unchanged(self):
        self.assertIsNone(safety_check("medicine refill due")["urgency_floor"])
        self.assertEqual(safety_check("my baby has fever")["urgency_floor"],
                         "high")
        self.assertEqual(safety_check("")["red_flags"], [])
        self.assertEqual(safety_check(None)["red_flags"], [])


class LatencyBudgetTests(unittest.TestCase):
    def test_mock_zero_is_not_measured_never_fast(self):
        r = assess_latency({"translate": 0.0, "llm": 0.0})
        self.assertEqual(r["verdict"], "not_measured")
        self.assertEqual(sorted(r["not_measured"]), ["llm", "translate"])

    def test_missing_stage_is_not_measured(self):
        r = assess_latency({"translate": 300})
        self.assertEqual(r["verdict"], "not_measured")
        self.assertEqual(r["stages"]["translate"]["status"], "within_budget")

    def test_within_and_over_budget(self):
        ok = assess_latency({"translate": 400, "llm": 900})
        self.assertEqual(ok["verdict"], "within_budget")
        self.assertEqual(ok["total_ms"], 1300)
        over = assess_latency({"translate": 400, "llm": 9000})
        self.assertEqual(over["verdict"], "over_budget")
        self.assertIn("llm", over["breaches"])

    def test_queue_entry_carries_budget_verdict(self):
        svc = QueueService(Storage(":memory:"))
        entry = svc.create_request("Asha", "fever, doctor nodabeku")
        self.assertIn(entry["latency_budget"]["verdict"],
                      ("not_measured", "within_budget", "over_budget"))
        # In mock mode it must honestly say not_measured.
        if entry["mode"] == "MOCK":
            self.assertEqual(entry["latency_budget"]["verdict"],
                             "not_measured")


class EvidencePackTests(unittest.TestCase):
    def _fixture(self, tmp, live=False, clips=0, track_tbd=True):
        root = pathlib.Path(tmp)
        (root / "docs").mkdir(parents=True)
        (root / "evidence").mkdir()
        (root / "assets").mkdir()
        (root / "README.md").write_text(
            "Track: TBD" if track_tbd else "Track: Voice agents")
        (root / "docs/real-eval-report.json").write_text(
            json.dumps({"clips": clips}))
        (root / "docs/metrics-report.json").write_text("{}")
        (root / "docs/load-test.json").write_text(
            json.dumps({"patients": 100, "dedupe_ok": True,
                        "intake_ms": {"p90": 10}}))
        rows = [{"mode": "MOCK", "status": "ok", "step": "saaras_stt"}]
        if live:
            rows.append({"mode": "LIVE", "status": "ok", "step": "saaras_stt"})
        (root / "evidence/live-run.jsonl").write_text(
            "\n".join(json.dumps(r) for r in rows))
        (root / "assets/demo.mp4").write_bytes(b"fake")
        return root

    def test_mock_only_pack_is_not_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            pack = build_pack(self._fixture(tmp))
            self.assertFalse(pack["ready_to_submit"])
            self.assertIn("live_sarvam_proof", pack["blockers"])
            self.assertIn("real_voice_metrics", pack["blockers"])
            self.assertIn("track_locked", pack["blockers"])
            self.assertEqual(pack["mock_rows"], 1)
            self.assertEqual(pack["live_rows"], 0)

    def test_live_and_clips_clear_blockers(self):
        with tempfile.TemporaryDirectory() as tmp:
            pack = build_pack(self._fixture(
                tmp, live=True, clips=36, track_tbd=False))
            self.assertTrue(pack["ready_to_submit"], pack["blockers"])

    def test_verify_detects_tampered_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            pack = build_pack(root)
            (root / "docs/evidence-pack.json").write_text(json.dumps(pack))
            self.assertEqual(verify_pack(root), [])
            (root / "README.md").write_text("edited after pack")
            self.assertEqual(verify_pack(root), ["README.md"])

    def test_real_repo_pack_matches_current_blockers(self):
        pack = build_pack(ROOT)
        # Whatever state the repo is in, the pack must not claim live
        # proof or real voices that the artifacts do not contain.
        if pack["live_rows"] == 0:
            self.assertIn("live_sarvam_proof", pack["blockers"])
        if pack["real_voice_clips"] < 30:
            self.assertIn("real_voice_metrics", pack["blockers"])


if __name__ == "__main__":
    unittest.main()
