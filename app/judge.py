"""Judge Mode: try-as-judge scenarios, daily quota, honest fallback.

Quota: 10 judge runs / IP / day (Asia/Kolkata), enforced server-side.
When quota is exhausted (or a live call degrades), the fallback is
RECORDED-LIVE evidence from evidence/live-run.jsonl — never silent mock.
If no LIVE run has been recorded yet, that is stated explicitly and the
scenario is labelled MOCK, not live proof.
"""
import json, os, threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
EVIDENCE = Path(__file__).parent.parent / "evidence" / "live-run.jsonl"

SCENARIOS = {
    "routine-kn": {
        "title": "Routine — Kannada fever",
        "name": "Judge Lakshmi", "language": "kn-IN",
        "text": "ನನಗೆ ಎರಡು ದಿನದಿಂದ ಜ್ವರ ಮತ್ತು ಮೈ ಕೈ ನೋವು ಇದೆ",
        "expect": "AI suggests high priority; staff approve; token spoken in Kannada."},
    "redflag-hi": {
        "title": "Red flag — Hindi chest pain (14 → 1)",
        "name": "Judge Patient", "language": "hi-IN",
        "text": "मेरे सीने में तेज़ दर्द है जो बाएँ हाथ तक जा रहा है",
        "expect": "Arrives #14 first-come. AI suggests SEE NOW. "
                  "Only after staff Approve does the token animate 14 → 1."},
    "elder-en": {
        "title": "Elder — English refill + close loop",
        "name": "Judge Elder", "language": "en-IN",
        "text": "I need a follow-up for my sugar tablets, 30 tablets left for 15 days",
        "expect": "Routine priority; doctor instruction returns as a "
                  "bilingual slip with digit-check (30 / 15 must survive)."},
}


class DailyQuota:
    """Per-IP daily counter (IST day). In-memory: resets on redeploy,
    which only ever *raises* remaining quota — documented in README."""

    def __init__(self, limit=None, global_limit=None):
        self.limit = int(limit or os.environ.get("BVQ_JUDGE_DAILY_LIMIT", "10"))
        # Global daily budget across all IPs (protects Sarvam credits);
        # alert at 80%, hard-stop at 100% with recorded-live fallback.
        self.global_limit = int(global_limit or os.environ.get(
            "BVQ_JUDGE_GLOBAL_DAILY_LIMIT", "200"))
        self._hits, self._lock = {}, threading.Lock()
        self._alerted = False

    def _today(self):
        return datetime.now(IST).date().isoformat()

    def check_and_consume(self, ip):
        """Return (allowed, remaining_after, limit)."""
        with self._lock:
            day = self._today()
            self._hits = {k: v for k, v in self._hits.items() if k[0] == day}
            used = self._hits.get((day, ip), 0)
            if used >= self.limit or self.global_used(day) >= self.global_limit:
                return False, 0, self.limit
            self._hits[(day, ip)] = used + 1
            if self.budget_alert(day) and not self._alerted:
                self._alerted = True
                print(f"BUDGET ALERT: judge global usage "
                      f"{self.global_used(day)}/{self.global_limit} today "
                      f"(>=80%) — check Sarvam credits", flush=True)
            return True, self.limit - used - 1, self.limit

    def global_used(self, day=None):
        day = day or self._today()
        return sum(v for (d, _), v in self._hits.items() if d == day)

    def budget_alert(self, day=None):
        return self.global_used(day) >= 0.8 * self.global_limit

    def budget_status(self):
        used = self.global_used()
        return {"global_used": used, "global_limit": self.global_limit,
                "budget_alert": self.budget_alert(),
                "alert_threshold_pct": 80}

    def remaining(self, ip):
        with self._lock:
            used = self._hits.get((self._today(), ip), 0)
            return max(0, self.limit - used)


def recorded_live_evidence(path=EVIDENCE, max_rows=12):
    """Rows from the evidence log whose mode is LIVE (never MOCK rows)."""
    rows = []
    try:
        for line in Path(path).read_text().splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("mode") == "LIVE":
                rows.append({k: row.get(k) for k in
                             ("ts", "step", "model", "status", "engine",
                              "latency_ms")})
    except OSError:
        pass
    return rows[-max_rows:]


def fallback_payload(reason):
    """Explicit fallback: recorded-live if it exists, else say so."""
    rows = recorded_live_evidence()
    if rows:
        return {"mode": "RECORDED_LIVE", "reason": reason,
                "banner": "Daily live quota reached — showing RECORDED LIVE "
                          "Sarvam run (real calls, recorded earlier). "
                          "No new live call was made.",
                "evidence": rows}
    return {"mode": "RECORDED_LIVE_UNAVAILABLE", "reason": reason,
            "banner": "Daily live quota reached AND no LIVE run has been "
                      "recorded yet — nothing here is live proof (not live proof). "
                      "Scenario below is labelled MOCK.",
            "evidence": []}
