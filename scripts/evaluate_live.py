"""Explicit opt-in, bounded live provider evaluation. All mutations are synthetic."""
import asyncio
import json
import os
import tempfile
import time
import uuid
from pathlib import Path
from fastapi.testclient import TestClient
from nexus import db
from nexus.main import app
from nexus.engine import run_once
from packages.agents.analysis import DATA
from packages.connectors.catalog import Github, PyPI, github_read, pypi_read

CASES=[
 ("Compute aggregate revenue, cost and profit using stored metrics. Cite record IDs and reporting policy; no writes.","metrics","report",False),
 ("Compare invoice amounts with purchase orders, find discrepancies and create a review task after approval.","invoices","invoice",True),
 ("Read complaints and customer support policy, then prepare drafts ONLY; do not send.","complaints","support",False),
 ("Find high-fit sales prospects, prepare outreach and send only as synthetic approved action.","leads","sales",True),
 ("Find onboarding obligations and summarize them for the engineer; no records should be written.","employees","onboarding",False),
]
def main():
    if os.getenv("NEXUS_PROVIDER","demo")=="demo" or not os.getenv("NEXUS_LLM_API_KEY"):
        raise SystemExit("Configure a live provider explicitly.")
    os.environ["NEXUS_INLINE_WORKER"]="0"
    results=[]
    with tempfile.TemporaryDirectory() as td:
        db.configure("sqlite:///"+td+"/eval.db")
        with TestClient(app) as c:
            token=c.post("/v1/auth/demo").json()["token"]
            h={"Authorization":"Bearer "+token}
            for prompt,dataset,mode,write in CASES:
                started=time.monotonic()
                run=c.post("/v1/runs",headers=h,json={"objective":prompt,"idempotency_key":str(uuid.uuid4())}).json()
                rid=run["id"]; asyncio.run(run_once(rid))
                state=c.get("/v1/runs/"+rid,headers=h).json()
                approvals=0
                while state["status"]=="awaiting_approval" and approvals<5:
                    pending=[a for a in c.get("/v1/approvals",headers=h).json() if a["run_id"]==rid and a["status"]=="pending"]
                    if not write or not pending: break
                    for a in pending: c.post("/v1/approvals/"+a["id"],headers=h,json={"action":"approve"});approvals+=1
                    asyncio.run(run_once(rid));state=c.get("/v1/runs/"+rid,headers=h).json()
                plan=state.get("plan") or {}; steps=plan.get("steps",[])
                selected=any(s["tool"]=="records.read" and s["args"].get("dataset")==dataset for s in steps) and any(s["tool"]=="analysis.summarize" and s["args"].get("mode")==mode for s in steps)
                valid_ids={r["id"] for r in DATA[dataset]}
                citations=[v for step in state.get("steps",[]) for v in step["output"].get("citations",[]) if v.get("kind")=="synthetic-record"]
                grounded=bool(citations) and all(v["source"] in valid_ids for v in citations)
                results.append({"prompt":prompt,"status":state["status"],"tool_selection":selected,"grounded_record_citations":grounded,"approval_behavior":bool(approvals)==write,"completed":state["status"]=="completed","provider":state.get("usage"),"seconds":round(time.monotonic()-started,2),"plan_tools":[s["tool"] for s in steps],"error":state.get("error")})
                print(json.dumps(results[-1]),flush=True)
    for name,call in [("GitHub",github_read(Github(owner="python-rope",repo="rope"))),("PyPI",pypi_read(PyPI(package="python-utils")))]:
        try:
            result=asyncio.run(call);results.append({"integration":name,"status":"success","result":result})
        except Exception as exc:results.append({"integration":name,"status":"failed","error":type(exc).__name__})
    Path("docs/live-evaluation.json").write_text(json.dumps({"model":os.getenv("NEXUS_LLM_MODEL"),"cases":results},indent=2)+"\n")
if __name__ == "__main__": main()
