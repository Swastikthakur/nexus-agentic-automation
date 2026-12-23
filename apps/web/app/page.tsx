"use client";
import {useState,useEffect,useRef} from "react";
import { QueryClient,QueryClientProvider,useQuery,useMutation,useQueryClient,type UseQueryOptions } from "@tanstack/react-query";
import { Activity,LayoutDashboard,Workflow,ShieldCheck,FileText,Database,Settings,LogOut,Network,ChartNoAxesCombined,History,Plug,Terminal,Menu,ArrowRight,Plus,Sparkles,CheckCircle2 } from "lucide-react";
import { ReactFlow,Background,Controls,MarkerType,Position,type Node } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {ResponsiveContainer,BarChart,Bar,XAxis,YAxis,Tooltip} from "recharts";
import {Button} from "../components/ui/button";
import {request,pretty,statusClass,layoutWorkflow} from "./api";
import {walkthrough,TOUR_STORAGE_KEY} from "./tour";
import {InfoPanel,DocumentList,EvidenceList} from "./panels";
type Step={id:string;title:string;tool:string;depends_on:string[];args?:Record<string,unknown>;condition?:Record<string,unknown>|null};
type Plan={title:string;steps:Step[]};
type SavedWorkflow={id:string;objective:string;version:number;plan:Plan};
type Run={id:string;workflow_id:string;status:string;plan?:Plan;created_at:string;usage?:{provider:string;tokens:number};steps?:{step_id:string;status:string;output:unknown;attempts:number}[];error?:string};
type Approval={id:string;run_id:string;status:string;proposal:Record<string,unknown>};
type Analytics={total:number;completed:number;failed:number;pending:number;tokens:number;average_seconds:number;estimated_cost:number|null};
const links=[["Overview",LayoutDashboard],["Workflow builder",Sparkles],["Visual graph",Network],["Execution monitor",Activity],["Agents",Workflow],["Approvals",ShieldCheck],["Integrations",Plug],["Knowledge base",Database],["History",History],["Evaluations",CheckCircle2],["Cost & usage",ChartNoAxesCombined],["Audit logs",Terminal],["Workspace",Settings]] as const;
const examples=["Customer support: inspect unresolved complaints and policy, draft a response, request approval.","Sales intelligence: prioritize leads and draft follow-ups.","Invoice processing: compare invoices to purchase orders and request review.","Employee onboarding: retrieve policies and create onboarding tasks.","Executive report: calculate revenue, cost and profit."];
function Badge({status}:{status:string}){return <span className={"badge "+statusClass(status)}>{status.replaceAll("_"," ")}</span>}
function Data({value}:{value:unknown}){return <pre className="data">{pretty(value)}</pre>}
function App(){
 const [token,setToken]=useState(""); const [section,setSection]=useState("Overview");const [active,setActive]=useState(""); const [menu,setMenu]=useState(false);
 const [tourIndex,setTourIndex]=useState<number|null>(null);const tourChecked=useRef(false);
 const qc=useQueryClient();
 const config=useQuery({queryKey:["demo-config"],queryFn:()=>request<{provider:string;public:boolean}>("/v1/demo/config")});
 const query=<T,>(name:string,path:string,enabled:boolean=true):UseQueryOptions<T,Error,T,string[]>=>({queryKey:[token,name],queryFn:()=>request<T>(path,token),enabled:!!token&&enabled,refetchInterval:config.data?.public?(name.startsWith("run:")?((q:{state:{data:unknown}})=>["queued","planning","running"].includes((q.state.data as Run|undefined)?.status||"")?6000:false):false):2000,refetchOnWindowFocus:!config.data?.public,staleTime:config.data?.public?15000:0});
 const stats=useQuery(query<Analytics>("analytics","/v1/analytics"));
 const runs=useQuery(query<Run[]>("runs","/v1/runs"));
 const approvals=useQuery(query<Approval[]>("approvals","/v1/approvals"));
 const run=useQuery(query<Run>("run:"+active,"/v1/runs/"+active,!!active));
 const [objective,setObjective]=useState(examples[0]);const [error,setError]=useState("");const [events,setEvents]=useState<string[]>([]); const [streamState,setStreamState]=useState("Disconnected");
 const [searchText,setSearchText]=useState("");const [hits,setHits]=useState<unknown>(null);
 const [file,setFile]=useState<File|null>(null);
 const [draftPlan,setDraftPlan]=useState<Plan|null>(null);
 const [draftText,setDraftText]=useState('');
 const [editMessage,setEditMessage]=useState('');
 const savedWorkflows=useQuery(query<SavedWorkflow[]>("workflows","/v1/workflows",section==="Visual graph"));
 const [email,setEmail]=useState("");const [password,setPassword]=useState("");const [authMode,setAuthMode]=useState("register");const [launching,setLaunching]=useState(false);
 const infoPath:Record<string,string>={"Agents":"/v1/agents","Integrations":"/v1/integrations","Audit logs":"/v1/audit","Workspace":"/v1/workspace","Knowledge base":"/v1/documents"};
 const info=useQuery(query<unknown>("info:"+section,infoPath[section]||"/v1/workspace",!!infoPath[section]));
 function goTour(index:number){setTourIndex(index);setSection(walkthrough[index].section);setMenu(false);if(!active&&runs.data?.length)setActive(runs.data[0].id)}
 function finishTour(){try{localStorage.setItem(TOUR_STORAGE_KEY,"1")}catch{}setTourIndex(null);setSection("Workflow builder")}
 useEffect(()=>{if(!token||!config.data?.public||tourChecked.current)return;tourChecked.current=true;let seen=false;try{seen=localStorage.getItem(TOUR_STORAGE_KEY)==="1"}catch{}if(!seen){setTourIndex(0);setSection("Overview")}},[token,config.data?.public]);
 const submit=useMutation({mutationFn:()=>request<Run>("/v1/runs",token,{objective,idempotency_key:crypto.randomUUID()}),onMutate:()=>setError(""),onSuccess:r=>{setActive(r.id);setSection("Execution monitor");qc.invalidateQueries()},onError:e=>setError(e.message)});
 useEffect(()=>{if(!token||!active||section!=="Execution monitor")return;const abort=new AbortController();setEvents([]);setStreamState("Connecting");
  (async()=>{try{const res=await fetch("/backend/v1/runs/"+active+"/events",{headers:{Authorization:"Bearer "+token},signal:abort.signal});if(!res.ok||!res.body)throw Error("Stream unavailable");setStreamState("Connected");const reader=res.body.getReader(),decoder=new TextDecoder();let b="";while(true){const {done,value}=await reader.read();if(done)break;b+=decoder.decode(value,{stream:true});const frames=b.split("\n\n");b=frames.pop()||"";for(const f of frames) if(f.startsWith("data: "))setEvents(v=>[...v.slice(-99),f.slice(6)]);}setStreamState("Stream complete");}catch{if(!abort.signal.aborted)setStreamState("Disconnected • polling active")} })();
  return()=>abort.abort();
 },[active,token,section]);
 async function launchDemo(){setError("");setLaunching(true);try{const r=await request<{token:string}>("/v1/auth/demo",undefined,{});setToken(r.token);setSection("Workflow builder")}catch(e){setError(String(e))}finally{setLaunching(false)}}
 async function authenticate(){setError("");try{const r=await request<{token:string}>("/v1/auth/"+authMode,undefined,{email,password,workspace:"NEXUS workspace"});setToken(r.token);setPassword("")}catch(e){setError(String(e))}}
 async function decide(id:string,action:string){try{await request("/v1/approvals/"+id,token,{action});await qc.invalidateQueries()}catch(e){setError(String(e))}}
 async function upload(){if(!file)return;try{if(file.size>2*1024*1024)throw Error("Maximum file size is 2 MiB");const bytes=new Uint8Array(await file.arrayBuffer());let s="";for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.slice(i,i+8192));await request("/v1/documents",token,{name:file.name,content_base64:btoa(s)});await qc.invalidateQueries();setFile(null)}catch(e){setError(String(e))}}
 async function search(){try{setHits(await request("/v1/knowledge/search",token,{query:searchText}))}catch(e){setError(String(e))}}
 if(!token)return <main className="auth">
  <div className="auth-art"><div className="logo">✳ NEXUS<span> / operating intelligence</span></div>
   <h1>Intelligence.<br/>With control.</h1><p>Turn plain-English operations into traceable, governed AI workflows.</p>
   <div className="auth-orbit"><Network size={128}/></div><small>SYNTHETIC WORKSPACE • NO EXTERNAL WRITES</small>
  </div>
  <form className="auth-panel" onSubmit={e=>{e.preventDefault();if(config.data?.public===false)void authenticate()}}>
   <span className="eyebrow">{config.data?.public?"PUBLIC RECRUITER SANDBOX":"SECURE WORKSPACE"}</span>
   <h2>Try NEXUS instantly</h2><p>Explore a private, isolated workspace with real workflow execution, synthetic business data, and human approval.</p>
   <div className="demo-features"><span><CheckCircle2 size={16}/> No registration</span><span><CheckCircle2 size={16}/> No API key</span><span><ShieldCheck size={16}/> Human approval</span></div>
   <Button type="button" disabled={launching} onClick={launchDemo}>{launching?"Launching workspace…":"Launch instant workspace"}<Sparkles size={16}/></Button>
   <p className="provider-pill"><span className="provider-dot"/> Planner: {config.data?.provider==="demo"?"deterministic demo":config.data?.provider||"checking availability"} · External writes disabled</p>
   {config.data?.public&&<div className="sandbox-notice"><strong>Safe to explore</strong><p>Five runs per workspace and a shared daily live-AI quota. Do not enter personal information or upload private documents.</p></div>}
   {error&&<div role="alert" className="error">{error}</div>}
   {config.data?.public===false&&<><hr/><h2>{authMode==="register"?"Create your workspace":"Welcome back"}</h2><p>Use a unique password of at least 12 characters.</p>
    <label>Email<input type="email" value={email} onChange={e=>setEmail(e.target.value)} required placeholder="you@example.test"/></label>
    <label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required minLength={12}/></label>
    <Button type="submit">{authMode==="register"?"Create workspace":"Sign in"}<ArrowRight size={16}/></Button>
    <Button type="button" variant="secondary" onClick={()=>setAuthMode(authMode==="register"?"login":"register")}>{authMode==="register"?"Already have an account? Sign in":"Create an account"}</Button></>}
  </form>
 </main>;
 const statsCards=[["Executions",stats.data?.total],["Completed",stats.data?.completed],["Failed",stats.data?.failed],["Awaiting approval",stats.data?.pending],["Tokens",stats.data?.tokens],["Avg. duration",stats.data?stats.data.average_seconds+"s":undefined]];
 const planSteps=(section==="Visual graph"&&draftPlan?draftPlan.steps:run.data?.plan?.steps)||[];
 async function savePlan(){
  try{
   if(!run.data)throw Error("Select an execution");
   const workflow=savedWorkflows.data?.find(w=>w.id===run.data?.workflow_id);
   if(!workflow)throw Error("Workflow not loaded");
   const plan=JSON.parse(draftText) as Plan;
   const r=await request<{id:string;version:number}>("/v1/workflows/"+workflow.id+"/versions",token,{objective:workflow.objective,plan});
   setEditMessage("Saved validated workflow version "+r.version);
   await qc.invalidateQueries();
  }catch(e){setError(String(e))}
 }
 function updateDependency(source:string|null,target:string|null,remove=false){
  if(!draftPlan||!source||!target||source===target)return;
  const updated={...draftPlan,steps:draftPlan.steps.map(st=>st.id===target?{...st,depends_on:remove?st.depends_on.filter(x=>x!==source):[...new Set([...st.depends_on,source])]}:st)};
  setDraftPlan(updated);setDraftText(pretty(updated));
 }
 const positions=layoutWorkflow(planSteps);
 const nodes:Node[]=planSteps.map(s=>{const step=run.data?.steps?.find(x=>x.step_id===s.id);const status=step?.status||"queued";
  return {id:s.id,position:positions[s.id]||{x:0,y:0},sourcePosition:Position.Right,targetPosition:Position.Left,
   className:"workflow-node "+statusClass(status),data:{label:<div className="workflow-node-label"><span className="workflow-tool">{s.tool}</span><strong>{s.title}</strong><Badge status={status}/></div>}};
 });
 const edges=planSteps.flatMap(s=>s.depends_on.map(dep=>({id:dep+"-"+s.id,source:dep,target:s.id,type:"smoothstep",style:{stroke:"#6a9b9a",strokeWidth:2},markerEnd:{type:MarkerType.ArrowClosed,color:"#6a9b9a"}})));
 const selected=active||runs.data?.[0]?.id||"";
 const table=<div className="panel"><h3>Recent executions</h3>{runs.isLoading?<p>Loading executions…</p>:!runs.data?.length?<p>No executions yet. Create your first workflow.</p>:<div className="table-scroll"><table><thead><tr><th>Workflow</th><th>Status</th><th>Created</th><th>Details</th></tr></thead><tbody>{runs.data.map(r=><tr key={r.id}><td>{r.plan?.title||"Planning"}</td><td><Badge status={r.status}/></td><td>{new Date(r.created_at).toLocaleString()}</td><td><Button variant="secondary" onClick={()=>{setActive(r.id);setSection("Execution monitor")}}>Open</Button></td></tr>)}</tbody></table></div>}</div>;
 return <div className="shell"><aside className={menu?"sidebar show":"sidebar"}><div className="logo">✳ NEXUS<span>OPERATIONS PLATFORM</span></div><div className="workspace-label"><span className="workspace-icon">N</span><div>My workspace<small>Governed sandbox</small></div></div><nav>{links.map(([name,Icon])=><button className={section===name?"nav active":"nav"} aria-current={section===name?"page":undefined} key={name} onClick={()=>{setSection(name);setMenu(false);if(!active&&runs.data?.length)setActive(runs.data[0].id)}}><Icon size={17}/>{name}{name==="Approvals"&&!!stats.data?.pending&&<b>{stats.data.pending}</b>}</button>)}</nav><button className="tour-launch" onClick={()=>goTour(0)}><Sparkles size={16}/> Guided tour</button><button className="logout" onClick={()=>{setToken("");qc.clear();setActive("");setError("");setTourIndex(null);tourChecked.current=false}}><LogOut size={16}/> Sign out</button></aside>{menu&&<button className="mobile-scrim" aria-label="Close navigation" onClick={()=>setMenu(false)}/>}<div className="main"><header><button className="mobile-menu" onClick={()=>setMenu(!menu)} aria-label="Menu" aria-expanded={menu}><Menu/></button><span>Workspace <span className="muted">/</span> {section}</span><span className="status-dot">● Synthetic environment</span></header><main className="content"><div className="page-heading"><div><div className="eyebrow">AGENTIC OPERATIONS</div><h1>{section}</h1><p>{section==="Overview"?"Observe workflows, risks and outcomes in one place.":"Manage your workspace with explicit, traceable controls."}</p></div><Button onClick={()=>setSection("Workflow builder")}><Plus size={17}/> New workflow</Button></div>
 {error&&<div role="alert" className="error">{error}<button onClick={()=>setError("")}>Dismiss</button></div>}
 {(stats.error||runs.error)&&<div className="error">Backend unavailable. Data may be stale; retrying.</div>}
 {section==="Overview"&&<><div className="hero"><div><span className="eyebrow">MISSION CONTROL</span><h2>Build workflows that can be trusted.</h2><p>Natural language planning, deterministic controls and human approval.</p><Button onClick={()=>setSection("Workflow builder")}>Launch workflow <ArrowRight size={18}/></Button></div><div className="hero-visual"><Network size={100}/></div></div><div className="metrics">{statsCards.map(([title,value])=><div className="metric" key={title}><span>{title}</span><strong>{value??"—"}</strong></div>)}</div>{table}</>}
 {section==="Workflow builder"&&<div className="panel"><h3>Describe an operation</h3><p>Describe a task in plain English. All write actions require approval and stay inside the synthetic workspace. The planner uses the configured provider and only the available tools.</p><textarea aria-label="Workflow objective" value={objective} onChange={e=>setObjective(e.target.value)} rows={6}/><div className="examples">{examples.map(e=><button key={e} onClick={()=>setObjective(e)}>{e.split(":")[0]}</button>)}</div><Button disabled={submit.isPending||objective.length<4} onClick={()=>submit.mutate()}>{submit.isPending?"Planning and executing…":"Plan and run"}<ArrowRight size={18}/></Button>{submit.isPending&&<div role="status" className="run-progress"><span className="progress-dot"/> Real AI planning and tool execution can take up to 90 seconds. Keep this page open.</div>}</div>}
 {["Execution monitor","Visual graph"].includes(section)&&<><div className="panel"><label>Execution<select aria-label="Execution" value={selected} onChange={e=>{setActive(e.target.value);setDraftPlan(null);setDraftText("");setEditMessage("")}}><option value="">Choose an execution</option>{runs.data?.map(r=><option key={r.id} value={r.id}>{r.plan?.title||r.id} • {r.status}</option>)}</select></label>{run.data&&<><Badge status={run.data.status}/>{run.data.error&&<p role="alert" className="error">{run.data.error}. You can start a new workflow if quota remains.</p>}<span className="muted"> Provider: {run.data.usage?.provider||"planning"}</span>{run.data.status==="awaiting_approval"&&<Button onClick={()=>setSection("Approvals")}>Review proposed action <ArrowRight size={14}/></Button>}{!["completed","failed","cancelled"].includes(run.data.status)&&<Button variant="danger" onClick={async()=>{try{await request("/v1/runs/"+active+"/cancel",token,{});qc.invalidateQueries()}catch(e){setError(String(e))}}}>Cancel</Button>}</>}</div>
 <div className="panel graph"><div className="graph-heading"><div><h3>Dependency graph</h3><p>Execution order and status. Zoom or pan to inspect every step.</p></div><span className="graph-key">● Completed · ◉ Awaiting approval</span></div>{nodes.length?<div className="graph-canvas"><ReactFlow colorMode="dark" nodes={nodes} edges={edges} fitView fitViewOptions={{padding:0.12}} minZoom={0.15} maxZoom={1.6} nodesConnectable={section==="Visual graph"&&!!draftPlan} nodesDraggable={false} onConnect={c=>updateDependency(c.source,c.target)} onEdgesDelete={es=>{if(es[0])updateDependency(es[0].source,es[0].target,true)}}><Background color="#34414b" gap={22}/><Controls showInteractive={false}/></ReactFlow></div>:<p>No validated plan yet.</p>}</div>
 {section==="Visual graph"&&run.data?.plan?.steps&&<div className="panel"><h3>Validated workflow editor</h3><p>Connect steps on the graph, or edit the structured plan. The server rejects unknown tools, invalid arguments and dependency cycles. Saving creates a new immutable version; past executions are unchanged.</p><div className="actions"><Button variant="secondary" onClick={()=>{setDraftPlan(run.data!.plan!);setDraftText(pretty(run.data!.plan!));setEditMessage("")}}>Edit current plan</Button>{draftPlan&&<Button onClick={savePlan}>Validate and save version</Button>}</div>{draftPlan&&<textarea aria-label="Structured workflow plan" rows={12} value={draftText} onChange={e=>{setDraftText(e.target.value);try{const p=JSON.parse(e.target.value);if(Array.isArray(p.steps)&&p.steps.every((s:Step)=>Array.isArray(s.depends_on)))setDraftPlan(p)}catch{}}}/>}{editMessage&&<p role="status">{editMessage}</p>}</div>}
 {section==="Execution monitor"&&<div className="two-col"><div className="panel"><h3>Step outputs</h3>{run.data?.steps?.map(s=><details key={s.step_id}><summary>{s.step_id} <Badge status={s.status}/></summary><Data value={s.output}/></details>)||<p>Waiting for steps.</p>}</div><div className="panel"><h3>Live events <small>{streamState}</small></h3><div className="event-log">{events.length?events.map((e,i)=><div key={i}>{e}</div>):"Waiting for execution events…"}</div></div></div>}</>}
 {section==="Approvals"&&<div className="panel"><h3>{approvals.data?.filter(a=>a.status==="pending").length||0} pending approvals</h3>{approvals.data?.map(a=><article className="approval" key={a.id}><div><h3>{String(a.proposal.tool)}</h3><Badge status={a.status}/></div><p>{String(a.proposal.consequence)}</p><div className="approval-summary"><div><span>Target</span><strong>{String(a.proposal.target)}</strong></div><div><span>Risk classification</span><strong className="risk">{String(a.proposal.risk).toUpperCase()}</strong></div></div><h4>Proposed payload</h4><Data value={a.proposal.args}/><details><summary>Supporting evidence</summary><Data value={a.proposal.evidence}/></details>{a.status==="pending"&&<div className="actions"><Button onClick={()=>decide(a.id,"approve")}>Approve synthetic action</Button><Button variant="danger" onClick={()=>decide(a.id,"reject")}>Reject</Button><Button variant="secondary" onClick={()=>decide(a.id,"cancel")}>Cancel</Button></div>}</article>)}</div>}
 {section==="History"&&table}
 {section==="Knowledge base"&&<><div className="two-col"><div className="panel"><h3>Upload knowledge</h3>{config.data?.public?<p>Public sandbox documents are preloaded. Private uploads are disabled.</p>:<><p>PDF, TXT, MD and CSV, up to 2 MiB.</p><input aria-label="Document file" type="file" accept=".pdf,.txt,.md,.csv" onChange={e=>setFile(e.target.files?.[0]||null)}/><Button disabled={!file} onClick={upload}>Ingest</Button></>}<DocumentList data={Array.isArray(info.data)?info.data:[]}/></div><div className="panel"><h3>Retrieve evidence</h3><input aria-label="Search knowledge" value={searchText} onChange={e=>setSearchText(e.target.value)} placeholder="Search knowledge…"/><Button onClick={search} disabled={!searchText}>Search</Button>{Array.isArray(hits)&&<EvidenceList data={hits}/>}</div></div></>}
 {section==="Cost & usage"&&<><div className="metrics">{statsCards.map(([k,v])=><div className="metric" key={k}><span>{k}</span><strong>{v??"—"}</strong></div>)}</div><div className="panel"><h3>Run outcomes</h3><p>Estimated cost: {stats.data?.estimated_cost===null?"Unknown (provider pricing not configured)":stats.data?"$"+stats.data.estimated_cost:"Loading"}</p><ResponsiveContainer width="100%" height={280}><BarChart data={[{name:"Completed",count:stats.data?.completed||0},{name:"Failed",count:stats.data?.failed||0},{name:"Pending",count:stats.data?.pending||0}]}><XAxis dataKey="name"/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="count" fill="#78ddbf" radius={[8,8,0,0]}/></BarChart></ResponsiveContainer></div></>}
 {section==="Evaluations"&&<div className="panel"><h3>Reproducible evaluation suite</h3><p>Run <code>python -m packages.evaluation.run</code> to measure deterministic planner and validation cases. Results are generated, not fabricated. Live-provider results are documented separately from deterministic evaluation.</p></div>}
 {["Agents","Integrations","Audit logs","Workspace"].includes(section)&&<section aria-label={section+" details"}>{info.isLoading?<div className="panel run-progress"><span className="progress-dot"/> Loading workspace data…</div>:info.error?<p role="alert" className="error">{String(info.error)}</p>:info.data?<InfoPanel section={section} data={info.data} isPublic={!!config.data?.public}/>:null}</section>}
 </main></div>{tourIndex!==null&&<aside className="tour-card" role="region" aria-label="Guided tour" aria-live="polite">
  <div className="tour-top"><span className="eyebrow"><Sparkles size={14}/> LIVE PRODUCT TOUR</span><button type="button" className="tour-skip" onClick={finishTour}>Skip tour</button></div>
  <div className="tour-progress" aria-label={`Step ${tourIndex+1} of ${walkthrough.length}`}><span style={{width:`${(tourIndex+1)/walkthrough.length*100}%`}}/></div>
  <p className="tour-step">STEP {tourIndex+1} OF {walkthrough.length} · {walkthrough[tourIndex].section}</p>
  <h2>{walkthrough[tourIndex].title}</h2><p className="tour-description">{walkthrough[tourIndex].detail}</p>
  <div className="tour-actions"><Button variant="secondary" disabled={tourIndex===0} onClick={()=>goTour(tourIndex-1)}>Back</Button><Button onClick={()=>tourIndex===walkthrough.length-1?finishTour():goTour(tourIndex+1)}>{tourIndex===walkthrough.length-1?"Start exploring":"Next screen"} <ArrowRight size={16}/></Button></div>
 </aside>}</div>
}
export default function Home(){const [client]=useState(()=>new QueryClient());return <QueryClientProvider client={client}><App/></QueryClientProvider>}
