"use client";
import {Activity,BookOpen,CheckCircle2,FileText,LockKeyhole,Plug,ShieldCheck,Workflow} from "lucide-react";
import {pretty} from "./api";
type Agent={name:string;implementation:string};
type Tool={name:string;description:string;risk:string;mode:string;timeout:number;retries:number;input_schema:unknown;output_schema:unknown};
type Audit={id:number;kind:string;run_id:string|null;time:string;detail:unknown};
type Workspace={id:string;name:string;role:string};
type Document={id:string;name:string;version:number};
type Hit={source:string;version:number;chunk:number;text:string;score:number;untrusted:boolean};

function Raw({value}:{value:unknown}){return <pre className="data">{pretty(value)}</pre>}
function Empty({children}:{children:React.ReactNode}){return <div className="empty-state"><FileText size={22}/><p>{children}</p></div>}
function readable(value:string){return value.replaceAll("_"," ").replaceAll("."," / ")}
export function AgentCatalog({data}:{data:Agent[]}){
 return <div className="catalog-grid">{data.map(agent=><article className="insight-card" key={agent.name}><div className="insight-icon"><Workflow size={21}/></div><h3>{agent.name}</h3><p>{agent.implementation}</p><span className="catalog-label"><CheckCircle2 size={14}/> Registered role</span></article>)}</div>
}
export function IntegrationCatalog({data}:{data:{tools:Tool[];unimplemented:unknown}}){
 return <><div className="section-intro"><Plug size={22}/><div><strong>{data.tools.length} available tools</strong><p>Tool metadata is loaded from the running backend. Writes are governed by risk and approval rules.</p></div></div><div className="catalog-grid">{data.tools.map(tool=><article className="insight-card" key={tool.name}><div className="tool-card-top"><div className="insight-icon"><Plug size={18}/></div><span className={"risk-chip "+(tool.risk.toLowerCase()==="high"?"high":"low")}>{tool.risk} risk</span></div><h3 className="tool-name">{tool.name}</h3><p>{tool.description}</p><div className="tool-meta"><span>{readable(tool.mode)}</span><span>{tool.timeout}s timeout</span><span>{tool.retries} retries</span></div><details><summary>Input and output contracts</summary><Raw value={{input:tool.input_schema,output:tool.output_schema}}/></details></article>)}</div><div className="panel"><h3>Not implemented</h3><p>These integrations are explicitly unavailable; NEXUS does not pretend to execute them.</p><Raw value={data.unimplemented}/></div></>
}
export function AuditTimeline({data}:{data:Audit[]}){
 if(!data.length)return <Empty>No audit events yet. Launch a workflow to create an execution trail.</Empty>;
 return <div className="panel"><h3>Latest audit events</h3><div className="audit-list">{data.map(event=><article className="audit-event" key={event.id}><span className="audit-mark"><Activity size={16}/></span><div><strong>{readable(event.kind)}</strong><p>{event.run_id?"Run "+event.run_id.slice(0,8):"Workspace event"}</p><details><summary>Event details</summary><Raw value={event.detail}/></details></div><time>{new Date(event.time).toLocaleString()}</time></article>)}</div></div>
}
export function WorkspaceDetails({data,isPublic}:{data:Workspace;isPublic:boolean}){
 return <div className="two-col"><section className="panel"><div className="section-intro"><ShieldCheck size={25}/><div><h3>{data.name}</h3><p>Isolated workspace</p></div></div><dl className="definition-list"><dt>Workspace ID</dt><dd>{data.id}</dd><dt>Access role</dt><dd><span className="badge success">{data.role}</span></dd><dt>Environment</dt><dd>{isPublic?"Public synthetic sandbox":"Configured self-hosted workspace"}</dd></dl></section><section className="panel"><div className="section-intro"><LockKeyhole size={24}/><div><h3>Safety controls</h3><p>Scope and restrictions</p></div></div><ul className="check-list"><li><CheckCircle2/> Tenant-scoped access</li><li><CheckCircle2/> Explicit approval before synthetic writes</li><li><CheckCircle2/> Bounded execution and audit events</li>{isPublic&&<><li><CheckCircle2/> No real external side effects</li><li><CheckCircle2/> Five workflow runs per workspace</li><li><CheckCircle2/> Private document uploads disabled</li></>}</ul></section></div>
}
export function DocumentList({data}:{data:Document[]}){
 if(!data.length)return <Empty>No ingested documents are available.</Empty>;
 return <div className="document-list">{data.map(doc=><article className="document-row" key={doc.id}><div className="insight-icon"><FileText size={18}/></div><div><strong>{doc.name}</strong><span>Version {doc.version}</span></div><span className="badge success">Indexed</span></article>)}</div>
}
export function EvidenceList({data}:{data:Hit[]}){
 if(!data.length)return <Empty>No matching policy evidence. Try a different search.</Empty>;
 return <div className="document-list">{data.map(hit=><article key={hit.source+hit.chunk} className="evidence-card"><div className="evidence-title"><BookOpen size={16}/><strong>{hit.source}</strong><span className="badge">Score {hit.score.toFixed(3)}</span></div><small>Version {hit.version} · Chunk {hit.chunk}</small><p>{hit.text}</p></article>)}</div>
}
export function InfoPanel({section,data,isPublic}:{section:string;data:unknown;isPublic:boolean}){
 if(section==="Agents")return <AgentCatalog data={data as Agent[]}/>;
 if(section==="Integrations")return <IntegrationCatalog data={data as {tools:Tool[];unimplemented:unknown}}/>;
 if(section==="Audit logs")return <AuditTimeline data={data as Audit[]}/>;
 if(section==="Workspace")return <WorkspaceDetails data={data as Workspace} isPublic={isPublic}/>;
 return <Raw value={data}/>;
}
