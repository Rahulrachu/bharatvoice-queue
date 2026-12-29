"""Queue domain service: intake, priority ordering, doctor decisions, metrics.

Human-in-the-loop invariant: triage only *prioritises*; a doctor must
approve/reject/call. Critical symptoms jump the queue and get ETA 0.
"""
import threading, time, uuid

from . import sarvam
from .sarvam_products import SarvamStack
from .sms import sms_token
from .failures import language_gate, repeat_policy
from .close_loop import check_digits
from .impact import replay_time_saved
from .latency import assess_latency
from .constants import CALLED, CALLBACK, LANGS, REJECT, URGENCY_META, VENUES
from .language import detect_lang
from .logging_config import get_logger
from .security import clean_name, clean_text
from .storage import Storage
from .triage import triage
from .waittime import estimate as wait_estimate

log = get_logger("bharatvoice.queue")
STACK = SarvamStack()

SEED = [("Lakshmi", "ನನಗೆ ಜ್ವರ ಇದೆ, ವೈದ್ಯರನ್ನು ನೋಡಬೇಕು", "kn-IN", "clinic"),
        ("Arjun", "मुझे बुखार है, डॉक्टर को दिखाना है", "hi-IN", "clinic"),
        ("Meera", "My medicine refill is due, prescription attached", "en-IN", "pharmacy"),
        ("Ravi", "ಎದೆ ನೋವು ಇದೆ, ಉಸಿರಾಟ ಕಷ್ಟ", "kn-IN", "clinic"),
        ("Priya", "मेरे बच्चे को तेज बुखार है", "hi-IN", "clinic"),
        ("Anita", "Need blood test report, please share result", "en-IN", "lab"),
        ("Suresh", "nanage jwara ide, doctor nodabeku", None, "clinic"),
        ("Kavya", "mujhe bukhar hai, doctor ko dikhana hai", None, "clinic")]
SIM_POOL = [("Deepa", "ನನ್ನ ಔಷಧ ಮುಗಿದಿದೆ, refill ಬೇಕು", None, "pharmacy"),
            ("Mohan", "मेरी दवाई खत्म हो गई है", None, "pharmacy"),
            ("Farhan", "Appointment for checkup tomorrow morning", "en-IN", "clinic"),
            ("Geeta", "ಬಿಲ್ ಎಷ್ಟು? payment ಮಾಡಬೇಕು", None, "clinic"),
            ("Imran", "Parcel pickup order ready hai kya", None, "shop")]


class QueueService:
    def __init__(self, storage=None):
        self.storage = storage or Storage()
        self.queue = self.storage.load_entries()
        self.audit_trail = self.storage.load_audit(50)
        self.seq = 100 + len(self.queue)
        self.sim_idx = 0
        self.started = int(time.time())
        self._lock = threading.RLock()
        self.doctors = 1

    # -- internals ---------------------------------------------------------
    def _audit(self, action, entry, detail="", extra=None):
        rec = {"ts": int(time.time()), "action": action,
               "token": entry.get("token"), "name": entry.get("name"),
               "detail": detail, **(extra or {}),
               "ai_suggestion": entry.get("ai_suggestion"),
               "human_decision": entry.get("human_decision")}
        self.audit_trail.insert(0, rec)
        self.storage.audit(rec["ts"], action, rec["token"], rec["name"], detail)
        log.info(action, extra={"token": rec["token"], "action": action})

    def _persist(self, entry):
        self.storage.save_entry(entry)

    def recompute_etas(self):
        active = sorted((q for q in self.queue
                         if q["status"] in ("waiting", "approved")),
                        key=lambda q: (-q["score"], q["created"]))
        for i, q in enumerate(active):
            q["position"] = i + 1
            est = wait_estimate(i + 1, q["urgency"],
                                [a["urgency"] for a in active[:i]], self.doctors)
            q.update(est)
        for q in self.queue:
            if q["status"] not in ("waiting", "approved"):
                q["position"] = None

    # -- intake ------------------------------------------------------------
    def create_request(self, name, text, lang_hint=None, venue="clinic",
                       phone="", source="text", client_id=None, queued_offline_at=None):
        with self._lock:
            return self._create_request(name, text, lang_hint, venue, phone, source, client_id, queued_offline_at)

    def _create_request(self, name, text, lang_hint=None, venue="clinic",
                       phone="", source="text", client_id=None, queued_offline_at=None):
        if client_id:
            existing = next((q for q in self.queue if q.get("client_id") == str(client_id)[:64]), None)
            if existing:
                return {**existing, "deduped": True}
        text = clean_text(text)
        if not text:
            raise ValueError("text required")
        lang, lconf, lev = detect_lang(text, lang_hint)
        gate = language_gate(lang_hint or lang)  # e.g. ta-IN -> staff
        repeat = repeat_policy(lconf)
        tr_result = STACK.translate.translate(text, lang, "en-IN")
        english, engine = tr_result["text"], tr_result["engine"]
        tr = triage(text + " " + english)
        suggestion = STACK.llm.intake(text, english)
        # Safety: red-flag/escalation floor always wins over LLM suggestion.
        floor = tr.get("safety", {}).get("urgency_floor")
        _o = ["low", "normal", "high", "critical"]
        if floor and _o.index(floor) > _o.index(suggestion["urgency"]):
            suggestion = {**suggestion, "urgency": floor}
        self.seq += 1
        fifo = 1 + sum(1 for q in self.queue
                       if q["status"] in ("waiting", "approved"))
        entry = {"fifo_position": fifo,
            "id": uuid.uuid4().hex[:8], "token": f"BVQ-{self.seq}",
            "name": clean_name(name), "phone": clean_text(phone, 20),
            "venue": venue if venue in VENUES else "clinic", "source": source,
            "language": lang, "language_name": LANGS[lang],
            "language_confidence": lconf, "language_evidence": lev,
            "original": text, "english": english, "intent": tr["intent"],
            "urgency": tr["urgency"], "score": tr["score"],
            "triage_confidence": tr["confidence"],
            "triage_reasons": tr["reasons"],
            "sla_min": URGENCY_META[tr["urgency"]]["sla_min"],
            "status": "waiting", "eta_min": URGENCY_META[tr["urgency"]]["eta"],
            "position": None, "created": int(time.time()), "decided_at": None,
            "translate_engine": engine, "stt_engine": None, "callback": None,
            "callback_engine": None, "audio_b64": None, "tts_engine": None,
            "doctor_note": "", "ai_suggestion": suggestion, "client_id": str(client_id)[:64] if client_id else None,
            "queued_offline_at": queued_offline_at, "synced_at": int(time.time()) if queued_offline_at else None,
            "human_decision": None, "sms_token": None, "sms_simulated": True,
            "safety": tr.get("safety"), "language_gate": gate,
            "repeat_policy": repeat, "mode": "LIVE" if sarvam.is_live() else "MOCK", "disclaimer": tr.get("disclaimer"),
            "latency_ms": {"translate": tr_result["latency_ms"],
                           "llm": suggestion.get("latency_ms", 0)}}
        # Budget guard: mock 0 ms grades not_measured, never "fast".
        entry["latency_budget"] = assess_latency(entry["latency_ms"])
        self.queue.insert(0, entry)
        self.recompute_etas()
        entry["sms_token"] = sms_token(entry)
        self._persist(entry)
        self._audit("request_created", entry, f"{tr['intent']} / {tr['urgency']}")
        return entry

    def create_from_audio(self, data, filename, ctype, lang_hint=None,
                          name=None, venue="clinic"):
        transcript, lang2, engine = sarvam.stt(data, filename, ctype, lang_hint)
        entry = self.create_request(name, transcript, lang2, venue, source="voice")
        entry["stt_engine"] = engine
        self._persist(entry)
        return entry

    # -- doctor workflow ---------------------------------------------------
    def decide(self, entry_id, decision, note="", override_reason=""):
        if decision not in ("approve", "reject", "call", "done"):
            raise ValueError("decision must be approve|reject|call|done")
        entry = next((q for q in self.queue if q["id"] == entry_id), None)
        if entry is None:
            raise KeyError(entry_id)
        ai_urg = (entry.get("ai_suggestion") or {}).get("urgency") or entry["urgency"]
        is_override = (decision == "reject" and ai_urg in ("high", "critical")) or \
            (decision in ("approve", "call") and ai_urg == "low" and entry["urgency"] in ("high", "critical"))
        reason = clean_text(override_reason or note, 300)
        if is_override and not reason:
            raise ValueError("override_reason required when doctor overrides AI urgency")
        position_before = entry.get("fifo_position") or entry.get("position")
        entry["decided_at"] = int(time.time())
        entry["human_decision"] = {"decision": decision, "note": clean_text(note, 200),
                                   "override_reason": reason if is_override else clean_text(override_reason, 300),
                                   "is_override": is_override,
                                   "ai_urgency": ai_urg}
        entry["doctor_note"] = clean_text(note, 200)
        entry["status"] = {"approve": "approved", "reject": "rejected",
                           "call": "called", "done": "done"}[decision]
        if decision != "done":
            tpl = {"approve": CALLBACK, "reject": REJECT, "call": CALLED}[decision]
            if sarvam.is_live():
                msg_en = tpl["en-IN"].format(name=entry["name"],
                                             token=entry["token"],
                                             eta=entry["eta_min"])
                msg, engine = sarvam.translate(msg_en, "en-IN", entry["language"])
            else:
                msg = tpl[entry["language"]].format(
                    name=entry["name"], token=entry["token"], eta=entry["eta_min"])
                engine = "mock template"
            entry["callback"], entry["callback_engine"] = msg, engine
            spoken = STACK.tts.speak(msg, entry["language"])
            entry["audio_b64"], entry["tts_engine"] = spoken["audio_b64"], spoken["engine"]
            entry.setdefault("latency_ms", {})["tts"] = spoken["latency_ms"]
            entry["latency_budget"] = assess_latency(
                entry["latency_ms"], expected=("translate", "llm", "tts"))
        self.recompute_etas()
        entry["sms_token"] = sms_token(entry)
        self._persist(entry)
        self._audit(f"doctor_{decision}", entry, (f"OVERRIDE: {reason}" if is_override else note), extra={"override_reason": reason if is_override else "", "is_override": is_override,
            "position_before": position_before,
            "position_after": entry.get("position")})
        return entry

    # -- close loop: doctor instruction -> patient, digit-checked -------
    def close_loop(self, entry_id, instruction_en, translator=None):
        entry = next((q for q in self.queue if q["id"] == entry_id), None)
        if entry is None:
            raise KeyError(entry_id)
        instruction_en = clean_text(instruction_en, 300)
        if not instruction_en:
            raise ValueError("instruction required")
        translate = translator or (
            lambda t, src, dst: STACK.translate.translate(t, src, dst))
        out = translate(instruction_en, "en-IN", entry["language"])
        translated, engine = out["text"], out["engine"]
        check = check_digits(instruction_en, translated)
        if not check["ok"]:
            self._audit("close_loop_blocked_digit_mismatch", entry,
                        f"{check['source_digits']} != {check['translated_digits']}")
            return {"blocked": True, "reason": "digit mismatch — staff must "
                    "re-check the instruction; nothing was spoken or issued",
                    "digit_check": check, "slip": None}
        spoken = STACK.tts.speak(translated, entry["language"])
        slip = {"token": entry["token"], "language": entry["language"],
                "english": instruction_en, "patient_text": translated,
                "translate_engine": engine,
                "tts_engine": spoken["engine"],
                "audio_b64": spoken["audio_b64"], "digit_check": check,
                "mode": "LIVE" if sarvam.is_live() else "MOCK"}
        entry["close_loop"] = {k: v for k, v in slip.items()
                               if k != "audio_b64"}
        self._persist(entry)
        self._audit("close_loop_issued", entry, instruction_en[:80])
        return {"blocked": False, "slip": slip}

    def sync_offline(self, requests):
        """Offline queue sync: idempotent by client_id, per-item result."""
        results = []
        for r in (requests or [])[:100]:
            try:
                e = self.create_request(r.get("name"), r.get("text") or "", r.get("language"),
                                        r.get("venue"), r.get("phone", ""), source="offline-sync",
                                        client_id=r.get("client_id"),
                                        queued_offline_at=r.get("queued_offline_at"))
                results.append({"client_id": r.get("client_id"), "ok": True,
                                "token": e["token"], "deduped": bool(e.get("deduped"))})
            except Exception as exc:
                results.append({"client_id": r.get("client_id"), "ok": False, "error": str(exc)})
        return {"results": results, "synced": sum(1 for x in results if x["ok"]),
                "deduped": sum(1 for x in results if x.get("deduped"))}

    def seed_judge_queue(self, ahead=13):
        """Routine patients ahead, so a judge scenario arrives at #14
        first-come. Only tops up; never clears a real queue."""
        active = sum(1 for q in self.queue
                     if q["status"] in ("waiting", "approved"))
        made = []
        for i in range(active, ahead):
            made.append(self.create_request(
                f"Waiting patient {i + 1}",
                "Medicine refill, prescription attached", "en-IN",
                "clinic", source="judge-filler"))
        return made

    def time_saved(self):
        return replay_time_saved(self.audit_trail)

    # -- demo / simulation ---------------------------------------------------
    def seed_demo(self, clear=False):
        if clear:
            self.reset()
        made = [self.create_request(n, t, l, v, source="demo-seed")
                for n, t, l, v in SEED]
        for entry in made[:2]:
            self.decide(entry["id"], "approve", "Demo: doctor approved")
        return made

    def simulate(self):
        name, text, lang, venue = SIM_POOL[self.sim_idx % len(SIM_POOL)]
        self.sim_idx += 1
        return self.create_request(name, text, lang, venue, source="simulation")

    def reset(self):
        self.queue.clear()
        self.audit_trail.clear()
        self.seq = 100
        self.storage.clear()

    # -- reads ---------------------------------------------------------------
    def public_queue(self):
        self.recompute_etas()
        return sorted(self.queue,
                      key=lambda q: (q["position"] is None,
                                     q["position"] or 999, -q["created"]))

    def metrics(self):
        def by(key):
            return {v: sum(1 for q in self.queue if q[key] == v)
                    for v in sorted({q[key] for q in self.queue})}
        active = [q for q in self.queue if q["status"] in ("waiting", "approved")]
        decided = [q for q in self.queue if q["decided_at"]]
        return {
            "total": len(self.queue), "active": len(active),
            "by_status": by("status"), "by_urgency": by("urgency"),
            "by_language": by("language"), "by_intent": by("intent"),
            "by_venue": by("venue"),
            "critical_waiting": sum(1 for q in active if q["urgency"] == "critical"),
            "avg_eta_min": round(sum(q["eta_min"] for q in active) / len(active), 1) if active else 0,
            "avg_decision_sec": round(sum(q["decided_at"] - q["created"] for q in decided) / len(decided)) if decided else 0,
            "mode": "sarvam-live" if sarvam.is_live() else "mock",
            "uptime_sec": int(time.time()) - self.started}
