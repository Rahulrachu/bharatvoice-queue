import unittest
from app.family import (SCENARIOS, family_checkin,
                        missed_checkin_escalation, red_flag_probability)


class FamilyReframe(unittest.TestCase):
    def test_routine_kn_family_summary(self):
        r = family_checkin(SCENARIOS["amma_routine_kn"]["text"],
                           SCENARIOS["amma_routine_kn"]["english"],
                           "kn-IN", consent=True, streak_days=6)
        self.assertEqual(r["track"], "Call Family More")
        self.assertEqual(r["escalation"], "routine")
        self.assertIn("family", r["family_summary"]["text"].lower())
        self.assertIn("simulated", r["family_summary"]["delivery"])

    def test_redflag_emergency_not_medical_advice(self):
        r = family_checkin("Nanage ede novu, usiru kashta",
                           "chest pain, breathing difficulty",
                           "kn-IN", consent=True)
        self.assertEqual(r["escalation"], "emergency")
        self.assertGreaterEqual(r["red_flag"]["probability"], 0.85)
        self.assertIn("112", r["reply_to_amma"] + r["disclaimer"])

    def test_negated_not_emergency(self):
        r = family_checkin("No chest pain, medicine refill",
                           language="en-IN", consent=True)
        self.assertNotEqual(r["escalation"], "emergency")
        self.assertLess(r["red_flag"]["probability"], 0.25)

    def test_no_consent_no_family_summary(self):
        r = family_checkin("I am fine", language="en-IN", consent=False)
        self.assertIsNone(r["family_summary"])

    def test_probability_honest_mock_label(self):
        p = red_flag_probability("I am fine")
        self.assertIn("mock", p["engine"])
        self.assertIn("not measured", p["engine"])

    def test_missed_checkin_escalates(self):
        self.assertEqual(missed_checkin_escalation(10)["escalation"],
                         "routine")
        self.assertEqual(missed_checkin_escalation(40)["escalation"],
                         "call_now")

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            family_checkin("  ")


if __name__ == "__main__":
    unittest.main()
