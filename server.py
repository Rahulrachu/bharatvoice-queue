#!/usr/bin/env python3
"""BharatVoice Queue — HTTP entrypoint (thin layer over app.queue_service).

Voice-first multilingual queue for clinics, pharmacies and local shops.
Patients speak Kannada / Hindi / English (native or romanised); Sarvam
Saaras transcribes, Mayura translates, explainable triage prioritises,
a human doctor approves, Bulbul speaks the callback token back.

Run:  python3 server.py            -> http://localhost:8765 (mock demo)
Live: SARVAM_API_KEY=... python3 server.py
Prod: BVQ_DB=/data/bvq.db BVQ_REQUIRE_AUTH=1 BVQ_STAFF_KEY=... python3 server.py
Zero dependencies: Python 3.9+ standard library only.
"""
import csv, gzip, hashlib, io, json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from app import __version__, sarvam
from app.sarvam_products import MODELS, SarvamStack
from app.constants import LANGS, VENUES
from app.logging_config import get_logger
from app.queue_service import QueueService
from app.security import RateLimiter, authorize
from app.judge import SCENARIOS, DailyQuota, fallback_payload
from app.family import SCENARIOS as FAMILY_SCENARIOS, family_checkin, missed_checkin_escalation
from app.lowband import LOWBAND_NOTE, SMS_LIMIT, lowband_package
from app.storage import Storage

ROOT = Path(__file__).parent
PORT = int(os.environ.get("PORT", "8765"))
log = get_logger("bharatvoice.http")
SERVICE = QueueService(Storage(os.environ.get("BVQ_DB", ":memory:")))
LIMITER = RateLimiter(limit=int(os.environ.get("BVQ_RATE_LIMIT", "120")))
JUDGE_QUOTA = DailyQuota()  # 10 judge runs / IP / day + global budget (IST)


def make_handler(service=SERVICE, limiter=LIMITER, judge_quota=JUDGE_QUOTA):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"  # keep-alive
        def log_message(self, *args):
            pass

        SECURITY_HEADERS = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "microphone=(self), camera=(), geolocation=()",
            "Cross-Origin-Opener-Policy": "same-origin",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'",
        }
        _static_cache = {}
        def send_bytes(self, body, ctype, code=200, extra=None):
            extra = dict(extra or {})
            etag = '"' + hashlib.sha256(body).hexdigest()[:16] + '"'
            if self.headers.get("If-None-Match") == etag and code == 200:
                self.send_response(304); self.send_header("ETag", etag)
                for k, v in self.SECURITY_HEADERS.items(): self.send_header(k, v)
                self.send_header("Content-Length", "0"); self.end_headers(); return
            if len(body) > 1024 and "gzip" in self.headers.get("Accept-Encoding", ""):
                body = gzip.compress(body, 6); extra["Content-Encoding"] = "gzip"
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("ETag", etag); self.send_header("Vary", "Accept-Encoding")
            for k, v in self.SECURITY_HEADERS.items(): self.send_header(k, v)
            if ctype.startswith("application/json") or "csv" in ctype:
                self.send_header("Cache-Control", "no-store")
            for key, val in extra.items():
                self.send_header(key, val)
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, obj, code=200):
            self.send_bytes(json.dumps(obj, ensure_ascii=False).encode(),
                            "application/json; charset=utf-8", code)

        def body_json(self):
            n = int(self.headers.get("Content-Length", 0))
            if n > 1_000_000:
                raise ValueError("body too large")
            return json.loads(self.rfile.read(n) or b"{}")

        def client_ip(self):
            # Render/most PaaS put the real IP first in X-Forwarded-For;
            # only trust it when explicitly deployed behind a proxy.
            if os.environ.get("BVQ_TRUST_PROXY") == "1":
                fwd = self.headers.get("X-Forwarded-For", "")
                if fwd:
                    return fwd.split(",")[0].strip()
            return self.client_address[0]

        def guard(self, action):
            if not limiter.allow(self.client_address[0]):
                self.send_json({"error": "rate limit exceeded"}, 429)
                return False
            ok, reason = authorize(self.headers, action)
            if not ok:
                self.send_json({"error": reason}, 403)
                return False
            return True

        def do_GET(self):
            path = urlparse(self.path).path
            log.info("GET", extra={"path": path})
            if path in ("/", "/index.html"):
                self.send_bytes((ROOT / "index.html").read_bytes(),
                                "text/html; charset=utf-8")
            elif path in ("/family", "/call-family"):
                self.send_bytes((ROOT / "family.html").read_bytes(),
                                "text/html; charset=utf-8")
            elif path == "/judge":
                self.send_bytes((ROOT / "judge.html").read_bytes(),
                                "text/html; charset=utf-8")
            elif path in ("/kiosk", "/staff", "/tv"):
                self.send_bytes((ROOT / "screens.html").read_bytes(),
                                "text/html; charset=utf-8")
            elif path == "/screenshot.png":
                shot = ROOT / "screenshot.png"
                if shot.exists():
                    self.send_bytes(shot.read_bytes(), "image/png")
                else:
                    self.send_json({"error": "not found"}, 404)
            elif path == "/api/health":
                self.send_json({
                    "ok": True, "mode": service.metrics()["mode"],
                    "mode_badge": "LIVE" if sarvam.is_live() else "MOCK",
                    "version": __version__,
                    "models": MODELS, "sarvam_stack": SarvamStack().describe(),
                    "languages": LANGS, "venues": VENUES,
                    "judge_scenarios": SCENARIOS, "family_scenarios": FAMILY_SCENARIOS, "track": "Call Family More",
                    "judge_quota_limit": judge_quota.limit,
                    "judge_quota_remaining": judge_quota.remaining(
                        self.client_ip()),
                    "judge_budget": judge_quota.budget_status(),
                    "lowband": {"sms_limit_chars": SMS_LIMIT,
                                "note": LOWBAND_NOTE,
                                "usage": "POST /api/family/checkin "
                                         "{\"lowband\": true}; offline "
                                         "items sync via POST /api/sync"},
                    "benchmark": "eval/benchmark.py --dry (Sarvam vs "
                                 "Whisper-small; NOT MEASURED without "
                                 "key/model)",
                    "demo_only": True, "audio_stored": False})
            elif path == "/api/family/missed":
                from urllib.parse import parse_qs
                q=parse_qs(urlparse(self.path).query)
                self.send_json(missed_checkin_escalation(float(q.get("hours",["40"])[0])))
            elif path == "/api/queue":
                self.send_json({"queue": service.public_queue(),
                                "metrics": service.metrics(),
                                "audit": service.audit_trail[:30]})
            elif path == "/api/tv":
                q = service.public_queue()
                self.send_json({"now_serving": next((e for e in q if e["status"] in ("called", "approved")), None),
                                "next": [e for e in q if e["position"]][:6]})
            elif path == "/api/time-saved":
                self.send_json(service.time_saved())
            elif path == "/api/audit":
                self.send_json({"audit": service.audit_trail[:50]})
            elif path == "/api/stats":
                self.send_json({"metrics": service.metrics(),
                                "audit": service.audit_trail[:50]})
            elif path == "/api/audit.csv":
                buf = io.StringIO(); w = csv.writer(buf)
                w.writerow(["ts","action","token","name","detail","is_override","override_reason","ai_urgency","human_decision"])
                for a in service.audit_trail:
                    hd = a.get("human_decision") or {}
                    w.writerow([a.get("ts"),a.get("action"),a.get("token"),a.get("name"),a.get("detail"),
                                a.get("is_override", hd.get("is_override","")), a.get("override_reason", hd.get("override_reason","")),
                                (a.get("ai_suggestion") or {}).get("urgency",""), hd.get("decision","")])
                self.send_bytes(buf.getvalue().encode("utf-8-sig"), "text/csv; charset=utf-8",
                                extra={"Content-Disposition": "attachment; filename=bharatvoice-audit.csv"})
            elif path == "/api/export.json":
                import time
                self.send_bytes(json.dumps(
                    {"exported_at": int(time.time()),
                     "metrics": service.metrics(),
                     "queue": service.public_queue(),
                     "audit": service.audit_trail},
                    ensure_ascii=False, indent=2).encode(), "application/json",
                    extra={"Content-Disposition":
                           "attachment; filename=bharatvoice-queue.json"})
            elif path == "/api/export.csv":
                buf = io.StringIO()
                writer = csv.writer(buf)
                writer.writerow(["token", "name", "venue", "language", "intent",
                                 "urgency", "score", "status", "eta_min",
                                 "position", "original", "english", "callback",
                                 "created"])
                for q in service.public_queue():
                    writer.writerow([q["token"], q["name"], q["venue"],
                                     q["language"], q["intent"], q["urgency"],
                                     q["score"], q["status"], q["eta_min"],
                                     q["position"], q["original"], q["english"],
                                     q["callback"] or "", q["created"]])
                self.send_bytes(buf.getvalue().encode("utf-8-sig"),
                                "text/csv; charset=utf-8",
                                extra={"Content-Disposition":
                                       "attachment; filename=bharatvoice-queue.csv"})
            else:
                self.send_json({"error": "not found"}, 404)

        def do_POST(self):
            path = urlparse(self.path).path
            try:
                if path == "/api/family/checkin":
                    data = self.body_json()
                    sc = FAMILY_SCENARIOS.get(data.get("scenario") or "")
                    try:
                        result = family_checkin(
                            (sc or {}).get("text") or data.get("text") or "",
                            (sc or {}).get("english") or data.get("english") or "",
                            (sc or {}).get("language") or data.get("language"),
                            data.get("name") or "Amma",
                            bool(data.get("consent")),
                            int(data.get("streak_days") or 0))
                    except ValueError as e:
                        return self.send_json({"error": str(e)}, 400)
                    result["mode"] = "LIVE" if sarvam.is_live() else "MOCK"
                    if data.get("lowband"):
                        # Text-only SMS summary <160 chars + gzip
                        # payload estimate; queued_offline echoes the
                        # client's connectivity claim, delivery simulated.
                        result["lowband"] = lowband_package(
                            result, online=bool(data.get("online", True)))
                    return self.send_json(result, 201)
                if path == "/api/judge/run":
                    data = self.body_json()
                    allowed, remaining, limit = judge_quota.check_and_consume(
                        self.client_ip())
                    if not allowed:
                        # Quota over: recorded-live fallback, never silent mock.
                        payload = fallback_payload("judge daily quota exhausted")
                        payload.update({"entry": None, "quota_remaining": 0,
                                        "quota_limit": limit})
                        return self.send_json(payload, 429)
                    scenario = SCENARIOS.get(data.get("scenario") or "")
                    if scenario:
                        service.reset()  # judge demo queue: clean 14->1 stage
                        service.seed_judge_queue(ahead=13)
                        entry = service.create_request(
                            scenario["name"], scenario["text"],
                            scenario["language"], "clinic", source="judge")
                    elif (data.get("text") or "").strip():
                        service.reset()
                        service.seed_judge_queue(ahead=13)
                        entry = service.create_request(
                            "Judge (mic)", data["text"], None, "clinic",
                            source="judge-mic")
                    else:
                        return self.send_json(
                            {"error": "scenario or text required"}, 400)
                    engines = " ".join(str(x) for x in (
                        entry.get("translate_engine"),
                        (entry.get("ai_suggestion") or {}).get("engine")))
                    degraded = sarvam.is_live() and "fallback" in engines
                    payload = {"entry": entry, "quota_remaining": remaining,
                               "quota_limit": limit,
                               "mode": "LIVE" if sarvam.is_live() else "MOCK"}
                    if degraded:
                        payload.update(fallback_payload(
                            "live Sarvam call degraded to fallback"))
                        payload["entry"] = entry
                    elif not sarvam.is_live():
                        payload["banner"] = ("MOCK mode — no SARVAM_API_KEY on "
                            "server. This run is labelled mock, not live proof.")
                    return self.send_json(payload, 201)
                if path.startswith("/api/close-loop/"):
                    data = self.body_json()
                    if not self.guard("approve"):
                        return
                    try:
                        result = service.close_loop(
                            path.split("/")[-1], data.get("instruction", ""))
                    except KeyError:
                        return self.send_json({"error": "not found"}, 404)
                    return self.send_json(result, 422 if result["blocked"] else 200)
                if path == "/api/request":
                    if not self.guard("request"):
                        return
                    data = self.body_json()
                    entry = service.create_request(
                        data.get("name"), data.get("text") or "",
                        data.get("language"), data.get("venue"),
                        data.get("phone", ""), client_id=data.get("client_id"),
                        queued_offline_at=data.get("queued_offline_at"))
                    return self.send_json({"entry": entry,
                                           "metrics": service.metrics()}, 201)
                if path == "/api/audio":
                    if not self.guard("request"):
                        return
                    n = int(self.headers.get("Content-Length", 0))
                    data = self.rfile.read(n)
                    if not sarvam.is_live():
                        return self.send_json({
                            "error": "mock mode: no SARVAM_API_KEY — use text / "
                                     "browser speech recognition",
                            "mode": "mock"})
                    entry = service.create_from_audio(
                        data, self.headers.get("X-Filename", "audio.webm"),
                        self.headers.get("Content-Type", "audio/webm"),
                        self.headers.get("X-Language") or None,
                        self.headers.get("X-Name"), self.headers.get("X-Venue"))
                    return self.send_json({"entry": entry,
                                           "metrics": service.metrics()}, 201)
                if path.startswith("/api/decide/"):
                    data = self.body_json()
                    if not self.guard(data.get("decision", "")):
                        return
                    try:
                        entry = service.decide(path.split("/")[-1],
                                               data.get("decision"),
                                               data.get("note", ""),
                                               data.get("override_reason", ""))
                    except KeyError:
                        return self.send_json({"error": "not found"}, 404)
                    return self.send_json({"entry": entry,
                                           "metrics": service.metrics()})
                if path == "/api/sync":
                    if not self.guard("request"):
                        return
                    data = self.body_json()
                    return self.send_json(service.sync_offline(data.get("requests")))
                if path == "/api/demo":
                    if not self.guard("demo"):
                        return
                    made = service.seed_demo(clear=True)
                    return self.send_json({"ok": True, "seeded": len(made),
                                           "queue": service.public_queue(),
                                           "metrics": service.metrics()})
                if path == "/api/simulate":
                    if not self.guard("request"):
                        return
                    entry = service.simulate()
                    return self.send_json({"entry": entry,
                                           "metrics": service.metrics()}, 201)
                if path == "/api/reset":
                    if not self.guard("reset"):
                        return
                    service.reset()
                    return self.send_json({"ok": True,
                                           "metrics": service.metrics()})
                self.send_json({"error": "not found"}, 404)
            except ValueError as exc:
                self.send_json({"error": str(exc)}, 400)
            except Exception as exc:  # never leak stack traces to clients
                log.exception("request failed")
                self.send_json({"error": str(exc)}, 500)

    return Handler


def main():
    if not SERVICE.queue:
        SERVICE.seed_demo()
    print(f"BharatVoice Queue v{__version__} http://localhost:{PORT} "
          f"mode={SERVICE.metrics()['mode']} seeded={len(SERVICE.queue)}")
    ThreadingHTTPServer(("0.0.0.0", PORT), make_handler()).serve_forever()


if __name__ == "__main__":
    main()
