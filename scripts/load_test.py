#!/usr/bin/env python3
"""Load test: 100 patients, concurrent intake + queue reads. In-process, mock mode."""
import json, statistics, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent))
from app.queue_service import QueueService
from app.storage import Storage
TEXTS=[("ನನಗೆ ಜ್ವರ ಇದೆ","kn-IN"),("मुझे बुखार है","hi-IN"),("I have fever for two days","en-IN"),("ಎದೆ ನೋವು, ಉಸಿರಾಟ ಕಷ್ಟ","kn-IN"),("Medicine refill please","en-IN")]
def main(n=100,workers=10):
    svc=QueueService(Storage()); lat=[]; lock=threading.Lock()
    def one(i):
        t0=time.perf_counter(); txt,lang=TEXTS[i%len(TEXTS)]
        svc.create_request(f"Patient {i+1}",txt,lang,"clinic",client_id=f"load-{i}")
        with lock: lat.append((time.perf_counter()-t0)*1000)
    t0=time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as ex: list(ex.map(one,range(n)))
    # duplicate sync must dedupe
    dup=svc.create_request("Patient 1",TEXTS[0][0],TEXTS[0][1],"clinic",client_id="load-0")
    q0=time.perf_counter(); q=svc.public_queue(); qms=(time.perf_counter()-q0)*1000
    lat.sort(); p=lambda q_:round(lat[min(len(lat)-1,int(len(lat)*q_))],2)
    r={"patients":n,"workers":workers,"total_sec":round(time.perf_counter()-t0,3),
       "intake_ms":{"p50":p(.5),"p90":p(.9),"p95":p(.95),"max":round(lat[-1],2),"mean":round(statistics.mean(lat),2)},
       "queue_read_ms":round(qms,2),"queue_len":len(q),"active":svc.metrics()["active"],
       "dedupe_ok":len(q)==n,"critical":svc.metrics()["by_urgency"].get("critical",0),
       "mode":"mock in-process (no Sarvam network)"}
    Path("docs/load-test.json").write_text(json.dumps(r,indent=2))
    Path("docs/load-test.md").write_text("# Load test — 100 patients (spec in docs/evidence/README.md)\n\n```json\n"+json.dumps(r,indent=2)+"\n```\n\nMock in-process intake (triage+queue+persist), 10 workers. Live Sarvam latency measured separately in live proof; not claimed here.\n")
    print(json.dumps(r,indent=2)); return r
if __name__=="__main__": main()
