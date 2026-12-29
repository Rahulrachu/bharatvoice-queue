import gzip, json, threading, unittest, urllib.request
from http.server import ThreadingHTTPServer
from app.queue_service import QueueService
from app.storage import Storage
from app.waittime import estimate
import server as srv

class TestRobust(unittest.TestCase):
    def setUp(self): self.svc=QueueService(Storage())
    def test_wait_estimator(self):
        self.assertEqual(estimate(1,"critical")["eta_min"],0)
        e=estimate(5,"normal",["normal"]*4); self.assertEqual(e["eta_min"],24)
        self.assertLess(e["eta_low_min"],e["eta_high_min"])
        self.assertEqual(estimate(5,"normal",["normal"]*4,doctors=2)["eta_min"],12)
    def test_offline_sync_dedupe(self):
        req=[{"name":"A","text":"I have fever","language":"en-IN","client_id":"c1","queued_offline_at":1}]
        r1=self.svc.sync_offline(req); r2=self.svc.sync_offline(req)
        self.assertEqual(r1["synced"],1); self.assertEqual(r2["deduped"],1)
        self.assertEqual(len(self.svc.queue),1)
    def test_override_reason_required(self):
        e=self.svc.create_request("Ravi","ಎದೆ ನೋವು ಇದೆ, ಉಸಿರಾಟ ಕಷ್ಟ","kn-IN","clinic")
        with self.assertRaises(ValueError): self.svc.decide(e["id"],"reject")
        d=self.svc.decide(e["id"],"reject",override_reason="Doctor examined, stable, referred")
        self.assertTrue(d["human_decision"]["is_override"])
        self.assertIn("OVERRIDE",self.svc.audit_trail[0]["detail"])
    def test_100_patients(self):
        for i in range(100):
            self.svc.create_request(f"P{i}","I have fever","en-IN","clinic",client_id=f"x{i}")
        self.assertEqual(self.svc.metrics()["active"],100)
        q=self.svc.public_queue(); self.assertEqual(q[0]["position"],1)
        self.assertIn("eta_high_min",q[-1])
    def test_http_headers_gzip_audit_csv(self):
        svc=QueueService(Storage()); svc.seed_demo()
        httpd=ThreadingHTTPServer(("127.0.0.1",0),srv.make_handler(svc))
        t=threading.Thread(target=httpd.serve_forever,daemon=True); t.start()
        base=f"http://127.0.0.1:{httpd.server_address[1]}"
        try:
            req=urllib.request.Request(base+"/",headers={"Accept-Encoding":"gzip"})
            with urllib.request.urlopen(req) as r:
                self.assertEqual(r.headers["X-Frame-Options"],"DENY")
                self.assertIn("frame-ancestors 'none'",r.headers["Content-Security-Policy"])
                self.assertEqual(r.headers["Content-Encoding"],"gzip")
                body=gzip.decompress(r.read()).decode()
                self.assertIn("Skip to main content",body); self.assertIn("offline",body.lower())
                etag=r.headers["ETag"]
            req2=urllib.request.Request(base+"/",headers={"If-None-Match":etag})
            try: urllib.request.urlopen(req2); self.fail("expected 304")
            except urllib.error.HTTPError as e: self.assertEqual(e.code,304)
            with urllib.request.urlopen(base+"/api/audit.csv") as r:
                csv=r.read().decode("utf-8-sig")
                self.assertIn("override_reason",csv); self.assertIn("request_created",csv)
            # offline sync via API
            data=json.dumps({"requests":[{"name":"Off","text":"fever","language":"en-IN","client_id":"api1"}]}).encode()
            req3=urllib.request.Request(base+"/api/sync",data=data,headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req3) as r: self.assertEqual(json.load(r)["synced"],1)
        finally: httpd.shutdown()
if __name__=="__main__": unittest.main()
