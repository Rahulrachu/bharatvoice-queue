"""Roles, rate limiting and input hygiene.

Demo default is open (judges click approve with no login). Set
BVQ_REQUIRE_AUTH=1 in production: doctor actions then need header
X-Role: doctor|admin, optionally X-Api-Key matching BVQ_STAFF_KEY.
Rate limiting is a per-IP sliding window, stdlib only.
"""
import os, time
from collections import defaultdict, deque

ROLES = {"patient", "doctor", "admin"}
DOCTOR_ACTIONS = {"approve", "reject", "call", "done"}


def require_auth():
    return os.environ.get("BVQ_REQUIRE_AUTH", "") == "1"


def authorize(headers, action):
    """Return (ok, reason). Patients may create requests; doctor actions gated."""
    if not require_auth():
        return True, "demo mode (BVQ_REQUIRE_AUTH unset)"
    role = (headers.get("X-Role") or "patient").lower()
    if role not in ROLES:
        return False, f"unknown role: {role}"
    staff_key = os.environ.get("BVQ_STAFF_KEY", "")
    if action in DOCTOR_ACTIONS or action in ("demo", "reset"):
        if role not in ("doctor", "admin"):
            return False, "doctor role required"
        if staff_key and headers.get("X-Api-Key") != staff_key:
            return False, "valid X-Api-Key required"
    return True, f"role={role}"


class RateLimiter:
    def __init__(self, limit=120, window_sec=60):
        self.limit, self.window = limit, window_sec
        self.hits = defaultdict(deque)

    def allow(self, key, now=None):
        now = now if now is not None else time.time()
        q = self.hits[key]
        while q and q[0] <= now - self.window:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True


def clean_text(text, max_len=500):
    return " ".join(str(text or "").split())[:max_len].strip()


def clean_name(name, max_len=40):
    return clean_text(name, max_len) or "Guest"
