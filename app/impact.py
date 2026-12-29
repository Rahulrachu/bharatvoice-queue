"""Time-saved counter, replayed from the audit trail.

Method (also in README): a first-come queue makes a patient wait one
average consult (6 min) per person ahead of them. When staff approve an
AI-suggested priority move, minutes saved for that patient =
(first-come position − approved position) × 6 min. The counter is a
pure replay over audit records — no hidden state, anyone can recompute
it from /api/audit. It measures queue-order time vs first-come, NOT
clinical outcome. The seeded 14->1 demo figure (78 min) is a
SIMULATED REPLAY, not measured clinic time.
"""
CONSULT_MIN = 6
LABEL = "SIMULATED REPLAY (seeded demo queue, assumed 6-min consult — not measured clinic time)"
METHOD = ("SIMULATED REPLAY: (first-come position − approved position) × 6 min average "
          "consult, replayed from audit doctor_approve/doctor_call rows")


def replay_time_saved(audit):
    events, total = [], 0
    for rec in audit:
        if rec.get("action") not in ("doctor_approve", "doctor_call"):
            continue
        before, after = rec.get("position_before"), rec.get("position_after")
        if not before or not after or before <= after:
            continue
        saved = (before - after) * CONSULT_MIN
        total += saved
        events.append({"token": rec.get("token"), "from": before,
                       "to": after, "saved_min": saved})
    return {"total_saved_min": total, "label": LABEL,
            "simulated": True, "consult_min": CONSULT_MIN,
            "method": METHOD, "events": events}
