from contextlib import asynccontextmanager
import asyncio, base64, binascii, os, json, time, secrets
from collections import defaultdict, deque
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, func, update
from sqlalchemy.exc import IntegrityError
from nexus import db
from nexus.telemetry import configure as configure_telemetry
from nexus.queue import notify, wait_for_work
from nexus.security import actor, password_hash, check, new_token
from nexus.engine import run_once, TERMINAL
from nexus.knowledge import parse, ingest, retrieve
from packages.agents.models import RunInput, Decision, Plan
from packages.agents.planner import validate_plan, provider_kind
from packages.agents.analysis import POLICIES
from packages.connectors.catalog import CATALOG, MOCK_ONLY

tasks=set()
async def worker_loop():
    while True:
        with db.Session() as s:
            # Reclaim expired process leases; read-only steps can replay safely.
            s.execute(update(db.Run).where(db.Run.status.in_(["running","planning"]),db.Run.lease_until>0,db.Run.lease_until<time.time()).values(status="queued"))
            s.commit()
            ids=list(s.scalars(select(db.Run.id).where(db.Run.status=="queued").limit(4)))
        if ids: await asyncio.gather(*(run_once(rid) for rid in ids))
        if ids: await asyncio.sleep(.25)
        else: await wait_for_work()

@asynccontextmanager
async def lifespan(app):
    db.init_db()
    telemetry=configure_telemetry()
    task=asyncio.create_task(worker_loop()) if os.getenv("NEXUS_INLINE_WORKER","1")=="1" else None
    try: yield
    finally:
        if task:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
        if telemetry: telemetry.shutdown()

app=FastAPI(title="NEXUS",version="0.1.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("NEXUS_CORS_ORIGINS","http://localhost:3000").split(","),allow_methods=["GET","POST","DELETE"],allow_headers=["Authorization","Content-Type"],allow_credentials=False)
limits:dict[str,deque]=defaultdict(deque)
@app.middleware("http")
async def limit(request:Request,call_next):
    auth_path=request.url.path.endswith(("/register","/login","/demo"))
    key=(request.client.host if request.client else "unknown")+(":auth" if auth_path else ":api")
    now=time.monotonic()
    if len(limits)>10000: limits.clear()
    bucket=limits[key]
    while bucket and now-bucket[0]>60: bucket.popleft()
    cap=30 if auth_path else 300
    if len(bucket)>=cap: return Response(status_code=429,content="rate limit exceeded")
    bucket.append(now)
    return await call_next(request)

class Auth(BaseModel):
    email:str=Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",max_length=254)
    password:str=Field(min_length=12,max_length=128)
    workspace:str=Field(default="My workspace",min_length=1,max_length=120)
class Upload(BaseModel):
    name:str=Field(min_length=1,max_length=200)
    content_base64:str=Field(max_length=3000000)
class WorkflowInput(BaseModel):
    objective:str=Field(min_length=4,max_length=4000)
    plan:Plan|None=None
class WorkflowRun(BaseModel):
    idempotency_key:str=Field(min_length=8,max_length=100)

class Search(BaseModel):
    query:str=Field(min_length=1,max_length=500)
    document:str|None=None

@app.get("/health")
def health(): return {"status":"ok"}
@app.get("/ready")
def ready():
    with db.Session() as s: s.execute(select(1))
    return {"status":"ready"}

@app.post("/v1/auth/register",status_code=201)
def register(body:Auth):
    if os.getenv("NEXUS_PUBLIC_DEMO")=="1" and not body.email.lower().endswith("@example.test"):
        raise HTTPException(422,"Hosted demo: use a fictional @example.test email, never real personal data")
    with db.Session() as s:
        if os.getenv("NEXUS_PUBLIC_DEMO")=="1" and s.scalar(select(func.count(func.distinct(db.SessionToken.workspace_id))).where(db.SessionToken.expires>time.time()))>=100:
            raise HTTPException(429,"Demo workspace quota reached")
        user=db.User(email=body.email.lower(),password_hash=password_hash(body.password)); ws=db.Workspace(name=body.workspace)
        s.add_all([user,ws])
        try:
            s.flush()
            s.add(db.Membership(user_id=user.id,workspace_id=ws.id,role="owner"))
            token=new_token(s,user.id,ws.id)
            for key,name,policy in POLICIES: ingest(s,ws.id,key+".txt",name+"\n"+policy)
            s.commit()
        except IntegrityError:
            s.rollback(); raise HTTPException(409,"Account already exists")
        return {"token":token,"workspace_id":ws.id,"role":"owner"}

@app.get("/v1/demo/config")
def demo_config():
    return {"provider":provider_kind(),"public":os.getenv("NEXUS_PUBLIC_DEMO")=="1","external_writes":False}

@app.post("/v1/auth/demo",status_code=201)
def launch_demo():
    return register(Auth(email=secrets.token_hex(16)+"@example.test",password=secrets.token_urlsafe(32),workspace="Recruiter sandbox"))

@app.post("/v1/auth/login")
def login(body:Auth):
    with db.Session() as s:
        u=s.scalar(select(db.User).where(db.User.email==body.email.lower()))
        if not u or not check(body.password,u.password_hash): raise HTTPException(401,"Invalid login")
        m=s.scalar(select(db.Membership).where(db.Membership.user_id==u.id))
        if not m: raise HTTPException(403,"No workspace")
        token=new_token(s,u.id,m.workspace_id);s.commit()
        return {"token":token,"workspace_id":m.workspace_id,"role":m.role}

def scoped(s,rid,a):
    run=s.scalar(select(db.Run).where(db.Run.id==rid,db.Run.workspace_id==a["tenant"]))
    if not run: raise HTTPException(404,"Execution not found")
    return run

def iso(d): return d.isoformat() if d else None
def serialize_run(r):
    return {"id":r.id,"workflow_id":r.workflow_id,"status":r.status,"plan":r.plan,"usage":r.usage,"created_at":iso(r.created_at),"ended_at":iso(r.ended_at),"error":r.error}

def dispatch_run(rid):
    """Use the same leased worker in the request for serverless deployments.

    The default Docker/worker mode still queues work for the background worker.
    No provider call runs outside the durable reservation and lease controls.
    """
    if os.getenv("NEXUS_REQUEST_WORKER")=="1":
        with db.Session() as s:
            s.execute(update(db.Run).where(db.Run.id==rid,db.Run.status.in_(["running","planning"]),db.Run.lease_until>0,db.Run.lease_until<time.time()).values(status="queued"))
            s.commit()
        asyncio.run(run_once(rid))
    else:
        notify(rid)

def current_run(rid):
    with db.Session() as s: return serialize_run(s.get(db.Run,rid))

@app.post("/v1/runs",status_code=202)
def create_run(body:RunInput,a=Depends(actor)):
    with db.Session() as s:
        if os.getenv("NEXUS_PUBLIC_DEMO")=="1" and s.scalar(select(func.count()).select_from(db.Run).where(db.Run.workspace_id==a["tenant"]))>=5:
            raise HTTPException(429,"Demo execution quota reached")
        existing=s.scalar(select(db.Run).where(db.Run.workspace_id==a["tenant"],db.Run.idempotency_key==body.idempotency_key))
        if existing:
            if existing.objective!=body.objective: raise HTTPException(409,"Idempotency key reused for different objective")
            rid=existing.id
            if os.getenv("NEXUS_REQUEST_WORKER")=="1":
                s.close();dispatch_run(rid);return current_run(rid)
            return serialize_run(existing)
        wf=db.Workflow(workspace_id=a["tenant"],objective=body.objective);s.add(wf);s.flush()
        s.add(db.WorkflowVersion(workflow_id=wf.id,version=1,objective=wf.objective,plan={}))
        r=db.Run(workspace_id=a["tenant"],workflow_id=wf.id,idempotency_key=body.idempotency_key,objective=body.objective,max_steps=min(body.max_steps,12) if os.getenv("NEXUS_PUBLIC_DEMO")=="1" else body.max_steps,max_tokens=min(body.max_tokens,6000) if os.getenv("NEXUS_PUBLIC_DEMO")=="1" else body.max_tokens)
        s.add(r)
        try:
            s.flush();db.audit(s,a["tenant"],r.id,"run.queued");s.commit()
        except IntegrityError:
            s.rollback()
            r=s.scalar(select(db.Run).where(db.Run.workspace_id==a["tenant"],db.Run.idempotency_key==body.idempotency_key))
            if not r or r.objective!=body.objective: raise HTTPException(409,"Idempotency conflict")
        rid=r.id
        s.close();dispatch_run(rid)
        return current_run(rid)

@app.get("/v1/runs")
def runs(offset:int=0,limit:int=30,a=Depends(actor)):
    with db.Session() as s:
        return [serialize_run(r) for r in s.scalars(select(db.Run).where(db.Run.workspace_id==a["tenant"]).order_by(db.Run.created_at.desc()).offset(max(0,offset)).limit(max(1,min(limit,100))))]

@app.get("/v1/runs/{rid}")
def run_detail(rid:str,a=Depends(actor)):
    with db.Session() as s:
        r=scoped(s,rid,a)
        return serialize_run(r)|{"steps":[{"step_id":st.step_id,"status":st.status,"output":st.output,"attempts":st.attempts} for st in s.scalars(select(db.StepRun).where(db.StepRun.run_id==rid))]}

@app.post("/v1/runs/{rid}/cancel")
def cancel(rid:str,a=Depends(actor)):
    with db.Session() as s:
        r=scoped(s,rid,a)
        if r.status in TERMINAL: raise HTTPException(409,"Run already terminal")
        r.status="cancelled";r.ended_at=db.utc()
        s.execute(update(db.Approval).where(db.Approval.run_id==rid,db.Approval.status=="pending").values(status="cancelled"))
        db.audit(s,a["tenant"],rid,"run.cancelled");s.commit()
        return {"status":"cancelled"}

@app.get("/v1/approvals")
def approvals(a=Depends(actor)):
    with db.Session() as s:
        return [{"id":v.id,"run_id":v.run_id,"step_id":v.step_id,"status":v.status,"proposal":v.proposal} for v in s.scalars(select(db.Approval).where(db.Approval.workspace_id==a["tenant"]).limit(100))]

@app.post("/v1/approvals/{aid}")
def decide(aid:str,body:Decision,a=Depends(actor)):
    if a["role"] not in ("owner","approver"): raise HTTPException(403,"Approver role required")
    with db.Session() as s:
        v=s.scalar(select(db.Approval).where(db.Approval.id==aid,db.Approval.workspace_id==a["tenant"]).with_for_update())
        if not v: raise HTTPException(404,"Approval not found")
        r=scoped(s,v.run_id,a)
        if v.status!="pending" or r.status!="awaiting_approval": raise HTTPException(409,"Approval unavailable")
        status={"approve":"approved","reject":"rejected","cancel":"cancelled"}[body.action]
        res=s.execute(update(db.Approval).where(db.Approval.id==aid,db.Approval.status=="pending").values(status=status,decided_by=a["user"]))
        if res.rowcount!=1: raise HTTPException(409,"Approval already decided")
        r.status="queued" if body.action=="approve" else "cancelled"
        if r.status=="cancelled": r.ended_at=db.utc()
        db.audit(s,a["tenant"],r.id,"approval."+status,step=v.step_id);s.commit()
        rid,run_status=r.id,r.status
        s.close()
        if run_status=="queued":
            dispatch_run(rid)
            run_status=current_run(rid)["status"]
        return {"status":status,"run_status":run_status}

@app.get("/v1/runs/{rid}/events")
async def events(rid:str,a=Depends(actor)):
    with db.Session() as s: scoped(s,rid,a)
    async def stream():
        last=0
        for _ in range(300):
            with db.Session() as s:
                run=scoped(s,rid,a)
                records=list(s.scalars(select(db.Audit).where(db.Audit.run_id==rid,db.Audit.workspace_id==a["tenant"],db.Audit.id>last).order_by(db.Audit.id)))
                for e in records:
                    last=e.id
                    yield "data: "+json.dumps({"id":e.id,"kind":e.kind,"detail":e.detail})+"\n\n"
                if run.status in TERMINAL or (os.getenv("NEXUS_REQUEST_WORKER")=="1" and run.status=="awaiting_approval"): return
            yield ": heartbeat\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

@app.get("/v1/documents")
def docs(a=Depends(actor)):
    with db.Session() as s:
        return [{"id":d.id,"name":d.name,"version":d.version} for d in s.scalars(select(db.Document).where(db.Document.workspace_id==a["tenant"]).limit(200))]
@app.post("/v1/documents",status_code=201)
def upload(body:Upload,a=Depends(actor)):
    if os.getenv("NEXUS_PUBLIC_DEMO")=="1": raise HTTPException(403,"Document upload is disabled on the public synthetic demo")
    try: content=parse(body.name,base64.b64decode(body.content_base64,validate=True))
    except (ValueError,binascii.Error,UnicodeError): raise HTTPException(422,"Invalid or unsupported document")
    with db.Session() as s:
        try: d=ingest(s,a["tenant"],body.name,content)
        except ValueError as e: raise HTTPException(422,str(e))
        db.audit(s,a["tenant"],None,"document.ingested",name=d.name,version=d.version);s.commit()
        return {"id":d.id,"version":d.version}

@app.post("/v1/knowledge/search")
def search(body:Search,a=Depends(actor)):
    with db.Session() as s:return retrieve(s,a["tenant"],body.query,document=body.document)

@app.get("/v1/integrations")
def integrations(a=Depends(actor)):
    return {"tools":[{"name":k,"description":t.description,"risk":t.risk,"mode":t.mode,"input_schema":t.schema.model_json_schema(),"output_schema":t.output_schema,"timeout":t.timeout,"retries":t.retries} for k,t in CATALOG.items() if not (os.getenv("NEXUS_PUBLIC_DEMO")=="1" and t.mode=="live-read-only")],"unimplemented":MOCK_ONLY}
@app.get("/v1/workspace")
def workspace(a=Depends(actor)):
    with db.Session() as s: return {"id":a["tenant"],"role":a["role"],"name":s.get(db.Workspace,a["tenant"]).name}
@app.get("/v1/agents")
def agents(a=Depends(actor)):
    return [{"name":n,"implementation":i} for n,i in [("Supervisor","DAG scheduler"),("Planning","structured provider or deterministic demo"),("Research","tenant document retrieval"),("Execution","typed connector tools"),("Verification","schema and dependency validation"),("Recovery","bounded retry and dead-letter")]]
@app.get("/v1/audit")
def audit(a=Depends(actor)):
    with db.Session() as s: return [{"id":e.id,"run_id":e.run_id,"kind":e.kind,"detail":e.detail,"time":iso(e.created_at)} for e in s.scalars(select(db.Audit).where(db.Audit.workspace_id==a["tenant"]).order_by(db.Audit.id.desc()).limit(100))]
@app.get("/v1/analytics")
def analytics(a=Depends(actor)):
    with db.Session() as s:
        rs=list(s.scalars(select(db.Run).where(db.Run.workspace_id==a["tenant"])))
        count=lambda status:sum(r.status==status for r in rs)
        durations=[(r.ended_at-r.created_at).total_seconds() for r in rs if r.ended_at]
        return {"total":len(rs),"completed":count("completed"),"failed":count("failed"),"pending":count("awaiting_approval"),"tokens":sum(r.usage.get("tokens",0) for r in rs),"average_seconds":round(sum(durations)/len(durations),3) if durations else 0,"estimated_cost":None if any(r.usage.get("estimated_cost") is None for r in rs if r.usage) else 0}

@app.get("/v1/workflows")
def workflows(a=Depends(actor)):
    with db.Session() as s:
        return [{"id":w.id,"objective":w.objective,"plan":w.plan,"version":w.version}
                for w in s.scalars(select(db.Workflow).where(db.Workflow.workspace_id==a["tenant"]).limit(100))]

@app.post("/v1/workflows",status_code=201)
def save_workflow(body:WorkflowInput,a=Depends(actor)):
    try: plan=validate_plan(body.plan).model_dump() if body.plan else {}
    except ValueError as e: raise HTTPException(422,str(e))
    with db.Session() as s:
        if os.getenv("NEXUS_PUBLIC_DEMO")=="1" and s.scalar(select(func.count()).select_from(db.Workflow).where(db.Workflow.workspace_id==a["tenant"]))>=15:
            raise HTTPException(429,"Workflow quota reached")
        w=db.Workflow(workspace_id=a["tenant"],objective=body.objective,plan=plan)
        s.add(w);s.flush()
        s.add(db.WorkflowVersion(workflow_id=w.id,version=1,objective=w.objective,plan=plan))
        db.audit(s,a["tenant"],None,"workflow.created",workflow_id=w.id)
        s.commit()
        return {"id":w.id,"version":w.version,"plan":w.plan}

@app.post("/v1/workflows/{wid}/versions",status_code=201)
def revise_workflow(wid:str,body:WorkflowInput,a=Depends(actor)):
    try: plan=validate_plan(body.plan).model_dump() if body.plan else {}
    except ValueError as e: raise HTTPException(422,str(e))
    with db.Session() as s:
        w=s.scalar(select(db.Workflow).where(db.Workflow.id==wid,db.Workflow.workspace_id==a["tenant"]).with_for_update())
        if not w: raise HTTPException(404,"Workflow not found")
        if os.getenv("NEXUS_PUBLIC_DEMO")=="1" and w.version>=10:
            raise HTTPException(429,"Version quota reached")
        w.version+=1;w.objective=body.objective;w.plan=plan
        s.add(db.WorkflowVersion(workflow_id=w.id,version=w.version,objective=w.objective,plan=plan))
        db.audit(s,a["tenant"],None,"workflow.versioned",workflow_id=w.id,version=w.version)
        s.commit()
        return {"id":w.id,"version":w.version,"plan":w.plan}

@app.post("/v1/workflows/{wid}/runs",status_code=202)
def execute_workflow(wid:str,body:WorkflowRun,a=Depends(actor)):
    with db.Session() as s:
        if os.getenv("NEXUS_PUBLIC_DEMO")=="1" and s.scalar(select(func.count()).select_from(db.Run).where(db.Run.workspace_id==a["tenant"]))>=5:
            raise HTTPException(429,"Demo execution quota reached")
        w=s.scalar(select(db.Workflow).where(db.Workflow.id==wid,db.Workflow.workspace_id==a["tenant"]))
        if not w: raise HTTPException(404,"Workflow not found")
        existing=s.scalar(select(db.Run).where(db.Run.workspace_id==a["tenant"],db.Run.idempotency_key==body.idempotency_key))
        if existing:
            if existing.workflow_id!=wid or existing.objective!=w.objective: raise HTTPException(409,"Idempotency conflict")
            rid=existing.id
            if os.getenv("NEXUS_REQUEST_WORKER")=="1":
                s.close();dispatch_run(rid);return current_run(rid)
            return serialize_run(existing)
        r=db.Run(workspace_id=a["tenant"],workflow_id=wid,objective=w.objective,idempotency_key=body.idempotency_key,plan=w.plan)
        s.add(r);s.flush()
        if r.plan:
            for step in validate_plan(Plan.model_validate(r.plan)).steps: s.add(db.StepRun(run_id=r.id,step_id=step.id))
        db.audit(s,a["tenant"],r.id,"run.queued",workflow_version=w.version)
        s.commit();rid=r.id
        s.close();dispatch_run(rid);return current_run(rid)
