"""Low-bandwidth mode: rural 2G / patchy-data check-ins.

Three pieces, all honest about what they are:
1. sms_summary(): a text-only family summary strictly <160 chars
   (one GSM-7 SMS segment), escalation action always preserved —
   an emergency summary keeps "call 112" even when the spoken text
   is truncated. Delivery is still simulated in demo; this only
   formats the message a real SMS gateway would send.
2. compressed_payload(): canonical-JSON + gzip size estimate with
   transfer-time estimates at stated assumed rates (labelled
   estimates, not measured network numbers).
3. OfflineQueue: queue check-ins on-device when offline, dedupe by
   client_id, flush through an injected send function (server
   /api/sync shape), retry with a cap, dead-letter after that.
   Optional JSON-file persistence so a killed app keeps the queue.
"""
import base64, gzip, json, pathlib, time, uuid

SMS_LIMIT = 160  # chars; summary is kept strictly below this
LOWBAND_NOTE = ("Low-bandwidth mode: text-only SMS summary <160 chars, "
                "gzip payload estimate, offline queue with sync on "
                "reconnect. SMS delivery simulated in demo — nothing sent.")
# Assumed effective throughput for estimates only (not measured).
ASSUMED_RATES_KBPS = {"2g_edge": 40, "3g": 400, "4g_poor": 1000}

_ACTION = {
    "routine": "Family will see update.",
    "watch": "Please call Amma today.",
    "call_now": "CALL AMMA NOW.",
    "emergency": "CALL 112 + family NOW.",
}


def sms_summary(name="Amma", english="", language="en-IN",
                escalation="routine", limit=SMS_LIMIT):
    """One-segment family SMS, len < limit, action never truncated.

    Format: BV Amma[kn] ROUTINE: <english>. Family will see update.
    Not medical advice.
    The english body is what gets truncated (with ASCII "..." so a
    GSM-7 message stays one segment); name, level,
    action and disclaimer tail survive. Name is capped too, so a
    huge name/body can never push the result to/over the limit.
    """
    level = (escalation or "routine").lower()
    action = _ACTION.get(level, _ACTION["routine"])
    lang = (language or "en-IN").split("-")[0]
    safe_name = " ".join(str(name or "Amma").split())[:20] or "Amma"
    prefix = f"BV {safe_name}[{lang}] {level.upper()}: "
    suffix = f" {action} Not medical advice."
    body = " ".join(str(english or "").split())
    budget = limit - 1 - len(prefix) - len(suffix)  # strictly < limit
    if budget < 1:  # pathological limit: action-only message
        text = f"BV {level.upper()}: {action}"
        return text[:limit - 1]
    if len(body) > budget:
        body = body[:max(0, budget - 3)].rstrip() + "..."
    return prefix + body + suffix


def sms_segments(text):
    """Segment estimate: GSM-7 160/153, UCS-2 (any non-GSM char,
    e.g. Kannada/Hindi script) 70/67 chars per segment."""
    try:
        text.encode("ascii")
        gsm = True
    except UnicodeEncodeError:
        gsm = False
    single, multi = (160, 153) if gsm else (70, 67)
    n = len(text)
    segments = 1 if n <= single else -(-n // multi)
    return {"chars": n, "encoding": "GSM-7" if gsm else "UCS-2",
            "segments": segments}


def minimal_payload(checkin):
    """Strip a family_checkin result to short-key essentials for sync."""
    summary = (checkin.get("family_summary") or {}).get("text", "")
    return {
        "n": checkin.get("name", "Amma"),
        "l": checkin.get("language", "en-IN"),
        "e": checkin.get("escalation", "routine"),
        "p": (checkin.get("red_flag") or {}).get("probability"),
        "t": checkin.get("english", ""),
        "s": summary,
        "c": bool(checkin.get("consent_to_share")),
    }


def compressed_payload(payload):
    """Canonical JSON -> gzip size + transfer estimate (labelled).

    Returns raw/gzip bytes, ratio, base64 length (if a text channel
    must carry it), and seconds at ASSUMED_RATES_KBPS. Estimates use
    gzip bytes; real networks vary — that is stated, not hidden.
    """
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    gz = gzip.compress(raw, 9)
    return {
        "raw_bytes": len(raw), "gzip_bytes": len(gz),
        "ratio": round(len(gz) / len(raw), 3) if raw else None,
        "base64_chars": len(base64.b64encode(gz)),
        "est_seconds": {k: round(len(gz) * 8 / (kbps * 1000), 3)
                        for k, kbps in ASSUMED_RATES_KBPS.items()},
        "estimate_note": "assumed effective rates "
                         f"{ASSUMED_RATES_KBPS} kbps; not measured",
    }


def lowband_package(checkin, online=True):
    """Attach to a family_checkin result when lowband is requested."""
    sms = sms_summary(checkin.get("name", "Amma"),
                      checkin.get("english", ""),
                      checkin.get("language", "en-IN"),
                      checkin.get("escalation", "routine"))
    payload = minimal_payload(checkin)
    return {
        "mode": "low-bandwidth",
        "sms_summary": sms, "sms": sms_segments(sms),
        "sms_under_160": len(sms) < SMS_LIMIT,
        "payload": payload, "payload_size": compressed_payload(payload),
        "queued_offline": not online,
        "delivery": "simulated — no SMS sent in demo",
        "note": LOWBAND_NOTE,
    }


class OfflineQueue:
    """On-device offline queue for check-in/request dicts.

    Items keep the /api/sync shape (name/text/language/venue/
    client_id/queued_offline_at) so flush() can post them as-is.
    Dedupe by client_id; flush(send_fn) sends pending items one by
    one, send_fn(item)->bool; failures retry until max_attempts,
    then move to dead letters (visible, never silently dropped).
    """

    def __init__(self, path=None, max_attempts=3):
        self.path = pathlib.Path(path) if path else None
        self.max_attempts = max(1, int(max_attempts))
        self._items = []   # {item, attempts, queued_at}
        self._dead = []
        if self.path and self.path.is_file():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._items = data.get("pending", [])
            self._dead = data.get("dead", [])

    def _save(self):
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"pending": self._items,
                                   "dead": self._dead},
                                  ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)  # atomic: crash mid-write keeps old queue

    def enqueue(self, item):
        """Add item; returns (client_id, deduped)."""
        item = dict(item)
        client_id = str(item.get("client_id") or uuid.uuid4().hex[:16])
        item["client_id"] = client_id
        item.setdefault("queued_offline_at", int(time.time()))
        for rec in self._items + self._dead:
            if rec["item"].get("client_id") == client_id:
                return client_id, True
        self._items.append({"item": item, "attempts": 0,
                            "queued_at": int(time.time())})
        self._save()
        return client_id, False

    def pending(self):
        return [dict(r["item"]) for r in self._items]

    def dead_letters(self):
        return [dict(r["item"]) for r in self._dead]

    def flush(self, send_fn):
        """Try each pending item once. Returns per-item results."""
        results, keep = [], []
        for rec in self._items:
            item = rec["item"]
            try:
                ok = bool(send_fn(dict(item)))
                error = None
            except Exception as exc:  # offline again: retry later
                ok, error = False, f"{type(exc).__name__}: {exc}"[:200]
            if ok:
                results.append({"client_id": item["client_id"],
                                "ok": True, "attempts": rec["attempts"] + 1})
                continue
            rec["attempts"] += 1
            dead = rec["attempts"] >= self.max_attempts
            (self._dead if dead else keep).append(rec)
            results.append({"client_id": item["client_id"], "ok": False,
                            "attempts": rec["attempts"],
                            "dead_letter": dead, "error": error})
        self._items = keep
        self._save()
        return {"results": results,
                "synced": sum(1 for r in results if r["ok"]),
                "still_pending": len(self._items),
                "dead_letters": len(self._dead)}
