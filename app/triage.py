"""Explainable rule-based triage. Every decision carries reasons.

v11: keyword hits use the same token-sequence + clause-scoped negation
matching as app.safety, so "no chest pain, medicine refill" is a refill
(not critical) and "benefits"/"border" do not trip substring rules.
Native-script keywords keep a substring fallback for suffixed forms.
"""
from .constants import RULES, URGENCY_META
from .safety import clauses_of, phrase_occurrences, safety_check


def triage(text):
    """Pick by (urgency, specificity): a child-with-fever request is
    child_elderly_care at high urgency, not generic fever; a billing
    request mentioning 'doctor' stays billing. Specificity = matched
    keyword count, then total matched length."""
    clauses = clauses_of(text)
    token_set = {t for clause in clauses for t in clause}
    pre_safety = safety_check(text, clauses=clauses, token_set=token_set)
    negated = pre_safety["negated_phrases"]
    best = None
    best_key = None
    for intent, urg, conf, kws in RULES:
        hits = []
        for k in kws:
            if any(k in neg for neg in negated):
                continue  # negated mention only, e.g. "ede novu illa"
            if any(not o["negated"]
                   for o in phrase_occurrences(text, k, clauses, token_set)):
                hits.append(k)
        if not hits:
            continue
        # Vulnerable-population boost: child/elderly/pregnancy context
        # outranks the symptom alone at equal urgency.
        boost = 10 if intent == "child_elderly_care" else 0
        key = (URGENCY_META[urg]["score"], len(hits) + boost,
               sum(len(h) for h in hits))
        if best_key is None or key > best_key:
            best, best_key = (intent, urg, conf, hits), key
    if not best:
        base = {"intent": "general_enquiry", "urgency": "low", "score": 20, "confidence": 0.55,
                "reasons": ["No urgent keyword matched — general enquiry, human review"]}
        if negated:
            base["reasons"].append(
                "Negated symptom noted for staff: " + ", ".join(negated))
        return _with_safety(text, base, pre_safety)
    intent, urg, conf, hits = best
    reasons = [f"Matched {intent.replace('_', ' ')} signal: “{h}”" for h in hits[:3]]
    reasons.append(f"Urgency {urg}: {URGENCY_META[urg]['label']}, SLA {URGENCY_META[urg]['sla_min']} min")
    if urg == "critical":
        reasons.append("Safety rule: critical symptoms jump the queue, doctor alerted first")
    if negated:
        reasons.append("Negated symptom noted for staff: " + ", ".join(negated))
    return _with_safety(text, {"intent": intent, "urgency": urg,
                               "score": URGENCY_META[urg]["score"],
                               "confidence": round(min(conf + 0.02 * (len(hits) - 1), 0.99), 2),
                               "reasons": reasons}, pre_safety)


_ORDER = ["low", "normal", "high", "critical"]


def _with_safety(text, result, safety=None):
    """Red-flag / escalate-on-doubt floor only ever RAISES urgency.

    Reuses the pre-computed safety check; the only triage-dependent
    rule (low-confidence + symptom -> high) is applied here exactly as
    safety_check applies it."""
    s = safety if safety is not None else safety_check(text, result)
    if (s["urgency_floor"] is None and result.get("confidence", 1) < 0.65
            and s.get("symptom")):
        s = {**s, "urgency_floor": "high", "escalate": True,
             "action": "Escalate-on-doubt: ambiguous/low-confidence "
                       "symptom — staff review first, never auto-low."}
    if s["urgency_floor"] and _ORDER.index(s["urgency_floor"]) > _ORDER.index(result["urgency"]):
        result = {**result, "urgency": s["urgency_floor"],
                  "score": URGENCY_META[s["urgency_floor"]]["score"]}
        result["reasons"] = result["reasons"] + ["Safety escalation: " + s["action"]]
    result["safety"] = s
    result["disclaimer"] = s["disclaimer"]
    return result
