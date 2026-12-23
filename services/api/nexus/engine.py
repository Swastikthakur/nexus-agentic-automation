"""Durable per-step state with a LangGraph control graph; synthetic mutations are transactional."""
import asyncio
import json
import time
import os
import httpx
from sqlalchemy.exc import IntegrityError
from typing import TypedDict
from sqlalchemy import select, update
from langgraph.graph import StateGraph, START, END
from nexus import db
from nexus.knowledge import retrieve
from packages.agents.models import Plan, Step
from packages.agents.planner import plan_for, validate_plan, provider_kind
from packages.agents.analysis import DATA, summarize
from packages.connectors.catalog import CATALOG, github_read, pypi_read
from packages.connectors.mcp_client import local_mcp_records
from nexus.telemetry import tracer

TERMINAL={"completed","failed","cancelled"}
class GraphState(TypedDict):
    run_id: str
    next_action: str

def row(s, rid, sid):
    return s.scalar(select(db.StepRun).where(db.StepRun.run_id==rid,db.StepRun.step_id==sid))

def finish(s, run, status, error=None):
    run.status=status; run.error=error; run.ended_at=db.utc()
    db.audit(s,run.workspace_id,run.id,"run."+status, error=error) 

def reserve_public_provider(rid):
    if os.getenv("NEXUS_PUBLIC_DEMO")!="1" or provider_kind()=="demo":
        return
    day=db.utc().date().isoformat()
    # Unique slots enforce a hard shared budget across concurrent workers.
    for slot in range(min(30,max(1,int(os.getenv("NEXUS_PUBLIC_DAILY_CALLS","15"))))):
        with db.Session() as s:
            s.add(db.ProviderReservation(day=day,slot=slot,run_id=rid))
            try:
                s.commit()
                return
            except IntegrityError:
                s.rollback()
                if s.scalar(select(db.ProviderReservation).where(db.ProviderReservation.run_id==rid)):
                    raise ValueError("provider reservation already consumed")
    raise ValueError("public AI daily budget exhausted")

async def planning(state: GraphState):
    rid=state["run_id"]
    with db.Session() as s:
        run=s.get(db.Run,rid); wf=s.get(db.Workflow,run.workflow_id)
        if run.status=="cancelled": return {"next_action":"stop"}
        if run.plan: return {"next_action":"execute"}
        objective,budget,tokens=run.objective or wf.objective,run.max_steps,run.max_tokens
        run.status="planning"; s.commit()
    try:
        reserve_public_provider(rid)
        plan,usage=await plan_for(objective,budget,tokens)
        with db.Session() as s:
            run=s.get(db.Run,rid)
            if run.status=="cancelled": return {"next_action":"stop"}
            run.plan=plan.model_dump(); run.usage=usage; run.status="running"
            workflow=s.get(db.Workflow,run.workflow_id)
            if not workflow.plan:
                workflow.plan=run.plan
                version=s.scalar(select(db.WorkflowVersion).where(db.WorkflowVersion.workflow_id==workflow.id,db.WorkflowVersion.version==workflow.version))
                if version and not version.plan: version.plan=run.plan
            for step in plan.steps: s.add(db.StepRun(run_id=rid,step_id=step.id))
            db.audit(s,run.workspace_id,rid,"plan.validated",steps=len(plan.steps),provider=usage["provider"]); s.commit()
        return {"next_action":"execute"}
    except Exception as exc:
        with db.Session() as s:
            run=s.get(db.Run,rid)
            if run.status!="cancelled":
                error=type(exc).__name__
                if isinstance(exc,httpx.HTTPStatusError): error="Provider HTTP "+str(exc.response.status_code)
                elif isinstance(exc,ValueError) and ("reservation" in str(exc) or "daily budget" in str(exc)): error="Public inference quota reached or reservation used"
                finish(s,run,"failed",error)
            s.commit()
        return {"next_action":"stop"}

def inputs_for(s,rid,step):
    return {dep:row(s,rid,dep).output for dep in step.depends_on}

def arguments(step,inputs):
    args=dict(step.args)
    if step.tool in {"email.draft","email.send","records.create"} and "content" not in args:
        draft=next((item["draft"] for item in inputs.values() if isinstance(item,dict) and "draft" in item),None)
        if draft is not None:
            args["content"]=draft["content"]
        else:
            analysis=next((item["analysis"] for item in inputs.values() if isinstance(item,dict) and "analysis" in item),None)
            if isinstance(analysis,list) and step.tool=="email.draft":
                messages=[str(item.get("response") or item.get("follow_up") or item) for item in analysis]
                args["content"]="\n\n".join(messages)[:4000]
            else:
                args["content"]=json.dumps(analysis if analysis is not None else inputs,ensure_ascii=False,indent=2)[:4000]
    return args

async def run_read(step, tenant, inputs):
    args=arguments(step,inputs)
    if step.tool=="analysis.summarize": return summarize(args["mode"],inputs)
    if step.tool=="analysis.propose": return {"proposal":inputs,"target":args["target"]}
    spec=CATALOG[step.tool]; validated=spec.schema.model_validate(args)
    if step.tool=="mcp.records": return await local_mcp_records(validated.dataset)
    if step.tool=="records.read":
        if validated.dataset not in DATA: raise ValueError("unknown dataset")
        return {"records":DATA[validated.dataset],"mode":"synthetic"}
    if step.tool=="knowledge.search":
        with db.Session() as s:
            return {"citations":retrieve(s,tenant,validated.query)}
    if step.tool=="pypi.package": return await pypi_read(validated)
    if step.tool=="github.repository": return await github_read(validated)
    if step.tool=="email.draft": return {"draft":validated.model_dump(),"mode":"synthetic"}
    raise ValueError("unexpected read tool")

async def execute_read(rid,step):
    with db.Session() as s:
        run=s.get(db.Run,rid)
        if run.status=="cancelled": return
        sr=row(s,rid,step.id); inputs=inputs_for(s,rid,step); tenant=run.workspace_id
        sr.status="running"; s.commit()
    spec=CATALOG.get(step.tool)
    retries=spec.retries if spec else 0
    for n in range(retries+1):
        try:
            with tracer.start_as_current_span("nexus.tool",attributes={"nexus.tool":step.tool,"nexus.run_id":rid,"nexus.attempt":n+1}):
                output=await asyncio.wait_for(run_read(step,tenant,inputs),timeout=spec.timeout if spec else 10)
            with db.Session() as s:
                run=s.get(db.Run,rid); sr=row(s,rid,step.id)
                if run.status=="cancelled": return
                sr.status="completed"; sr.output=output; sr.attempts=n+1
                db.audit(s,tenant,rid,"step.completed",step=step.id,tool=step.tool,attempts=n+1); s.commit()
            return
        except Exception as exc:
            if n<retries: await asyncio.sleep(0.15*2**n)
            else:
                with db.Session() as s:
                    run=s.get(db.Run,rid); sr=row(s,rid,step.id)
                    if run.status=="cancelled": return
                    sr.status="failed"; sr.attempts=n+1
                    sr.output={"error":type(exc).__name__}
                    db.audit(s,tenant,rid,"step.dead_letter",step=step.id,error=type(exc).__name__); s.commit()

def execute_write(s,run,step):
    sr=row(s,run.id,step.id)
    inputs=inputs_for(s,run.id,step)
    args=CATALOG[step.tool].schema.model_validate(arguments(step,inputs)).model_dump()
    proposal={"tool":step.tool,"args":args,"target":args["target"],"risk":"high","mode":"synthetic","consequence":"Creates local synthetic record; never transmits externally.","evidence":inputs}
    approval=s.scalar(select(db.Approval).where(db.Approval.run_id==run.id,db.Approval.step_id==step.id))
    if not approval:
        s.add(db.Approval(workspace_id=run.workspace_id,run_id=run.id,step_id=step.id,proposal=proposal))
        sr.status="awaiting_approval"; run.status="awaiting_approval"
        db.audit(s,run.workspace_id,run.id,"approval.requested",step=step.id,tool=step.tool); return
    if approval.status=="pending":
        run.status="awaiting_approval"; return
    if approval.status!="approved":
        finish(s,run,"cancelled"); sr.status="cancelled"; return
    if approval.proposal!=proposal:
        finish(s,run,"failed","approval payload changed"); sr.status="failed";return
    prior=s.scalar(select(db.Effect).where(db.Effect.run_id==run.id,db.Effect.step_id==step.id))
    if prior is None:
        prior=db.Effect(workspace_id=run.workspace_id,run_id=run.id,step_id=step.id,tool=step.tool,payload=args)
        s.add(prior); s.flush()
    sr.output={"effect_id":prior.id,"mode":"synthetic","target":args["target"]}
    sr.status="completed"; sr.attempts=1
    db.audit(s,run.workspace_id,run.id,"tool.executed",step=step.id,tool=step.tool,mode="synthetic")

async def supervisor(state: GraphState):
    rid=state["run_id"]
    with db.Session() as s:
        run=s.scalar(select(db.Run).where(db.Run.id==rid).with_for_update())
        if run.status in TERMINAL: return {"next_action":"stop"}
        plan=validate_plan(Plan.model_validate(run.plan),run.max_steps)
        rows={r.step_id:r for r in s.scalars(select(db.StepRun).where(db.StepRun.run_id==rid))}
        if any(r.status=="failed" for r in rows.values()):
            finish(s,run,"failed","one or more steps failed");s.commit();return {"next_action":"stop"}
        done={k for k,r in rows.items() if r.status in {"completed","skipped"}}
        if len(done)==len(plan.steps):
            finish(s,run,"completed");s.commit();return {"next_action":"stop"}
        ready=[st for st in plan.steps if st.id not in done and set(st.depends_on)<=done]
        if not ready:
            finish(s,run,"failed","no runnable steps");s.commit();return {"next_action":"stop"}
        reads=[]
        for step in ready:
            if step.condition and rows[step.condition["step"]].output!=step.condition["equals"]:
                rows[step.id].status="skipped"; db.audit(s,run.workspace_id,rid,"step.skipped",step=step.id);continue
            if step.tool in CATALOG and CATALOG[step.tool].side_effect:
                execute_write(s,run,step)
                s.commit()
                if run.status in TERMINAL or run.status=="awaiting_approval": return {"next_action":"stop"}
            else: reads.append(step)
        s.commit()
    await asyncio.gather(*(execute_read(rid,st) for st in reads[:8]))
    return {"next_action":"execute"}

builder=StateGraph(GraphState)
builder.add_node("planning",planning)
builder.add_node("supervisor",supervisor)
builder.add_edge(START,"planning")
builder.add_conditional_edges("planning",lambda s:s["next_action"],{"execute":"supervisor","stop":END})
builder.add_conditional_edges("supervisor",lambda s:s["next_action"],{"execute":"supervisor","stop":END})
graph=builder.compile()

async def run_once(rid):
    with db.Session() as s:
        res=s.execute(update(db.Run).where(db.Run.id==rid,db.Run.status=="queued").values(status="running",lease_until=time.time()+240))
        s.commit()
        if res.rowcount!=1: return False
    try:
        with tracer.start_as_current_span("nexus.run",attributes={"nexus.run_id":rid}):
            await asyncio.wait_for(graph.ainvoke({"run_id":rid,"next_action":"execute"},config={"recursion_limit":64}),timeout=180)
    except Exception as exc:
        with db.Session() as s:
            run=s.get(db.Run,rid)
            if run.status not in TERMINAL: finish(s,run,"failed",type(exc).__name__)
            s.commit()
    return True
