"""Exercise the deployed API, separate worker, PostgreSQL vector and Redis queue."""
import json,time,uuid,urllib.request
BASE="http://127.0.0.1:3000/backend"
def req(path,body=None,token=None):
    headers={"Content-Type":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    with urllib.request.urlopen(urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,headers=headers),timeout=20) as resp:return json.load(resp)
for _ in range(60):
    try:
        req("/ready")
        break
    except Exception:
        time.sleep(2)
else:raise RuntimeError("web -> API readiness unavailable")
token=req("/v1/auth/demo",{})["token"]
run=req("/v1/runs",{"objective":"executive report","idempotency_key":str(uuid.uuid4())},token)
for _ in range(60):
    state=req("/v1/runs/"+run["id"],token=token)
    if state["status"] in ("completed","failed","cancelled"):break
    time.sleep(1)
assert state["status"]=="completed",state
assert any(x["output"].get("analysis")=={"revenue":100000,"cost":63000,"profit":37000} for x in state["steps"])
hits=req("/v1/knowledge/search",{"query":"aggregate revenue cost profit"},token)
assert hits and hits[0]["source"]=="report.txt",hits
print("PASS: web proxy, API, separate worker, PostgreSQL persistence and vector retrieval")
