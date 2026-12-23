"""Measure end-to-end synthetic API + workflow processing on a temporary SQLite database."""
import asyncio,json,os,tempfile,time,uuid,statistics
from pathlib import Path
from fastapi.testclient import TestClient
from nexus import db
from nexus.engine import run_once
from nexus.main import app

def main():
    os.environ["NEXUS_INLINE_WORKER"]="0"
    os.environ["NEXUS_PROVIDER"]="demo"
    samples=[]
    with tempfile.TemporaryDirectory() as tmp:
        db.configure("sqlite:///"+tmp+"/benchmark.db")
        with TestClient(app) as c:
            a=c.post("/v1/auth/register",json={"email":"bench@example.test","password":"fictional-benchmark-pass"}).json()
            h={"Authorization":"Bearer "+a["token"]}
            for objective in ["support complaints","sales intelligence","invoice review","employee onboarding","executive report"]:
                t=time.perf_counter()
                r=c.post("/v1/runs",headers=h,json={"objective":objective,"idempotency_key":str(uuid.uuid4())})
                r.raise_for_status(); rid=r.json()["id"];asyncio.run(run_once(rid))
                run=c.get("/v1/runs/"+rid,headers=h).json()
                if run["status"]=="awaiting_approval":
                    approval=next(i for i in c.get("/v1/approvals",headers=h).json() if i["run_id"]==rid)
                    c.post("/v1/approvals/"+approval["id"],headers=h,json={"action":"approve"}).raise_for_status()
                    asyncio.run(run_once(rid));run=c.get("/v1/runs/"+rid,headers=h).json()
                samples.append({"objective":objective,"status":run["status"],"ms":round((time.perf_counter()-t)*1000,2),"tokens":run["usage"]["tokens"]})
    assert all(s["status"]=="completed" for s in samples)
    report={"methodology":"Five sequential synthetic end-to-end API + database runs using TestClient, temporary SQLite, automatic test approval and zero paid LLM calls. No network, load or real-provider latency included.","samples":samples,"median_ms":statistics.median(s["ms"] for s in samples)}
    Path("docs/benchmark-results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
