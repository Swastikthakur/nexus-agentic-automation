"use strict";
const scenarios={
 support:{objective:"Inspect unresolved complaints, retrieve applicable policy, draft an acknowledgement and ask approval before sending.",records:[{id:"C-101",severity:"high",issue:"Payment duplicated"},{id:"C-102",severity:"normal",issue:"Delivery status"}],policy:"Acknowledge and review payment issues; do not promise a refund.",action:"email.send (synthetic outbox)"},
 sales:{objective:"Prioritize leads by fit score and prepare outreach.",records:[{id:"L-101",fit:90},{id:"L-102",fit:42}],policy:"Prioritize fit score ≥70; approval before contacting leads.",action:"email.send (synthetic outbox)"},
 invoice:{objective:"Compare invoices against purchase orders and flag differences.",records:[{id:"I-101",amount:1250,order:1000},{id:"I-102",amount:800,order:800}],policy:"Flag mismatches; never execute payments.",action:"records.create (synthetic review)"},
 onboarding:{objective:"Prepare role onboarding tasks and request approval.",records:[{id:"E-101",role:"Engineer"}],policy:"Equipment, access request, training, manager check-in.",action:"records.create (synthetic tasks)"},
 report:{objective:"Aggregate revenue, cost and profit and cite source records.",records:[{id:"M-101",revenue:40000,cost:25000},{id:"M-102",revenue:60000,cost:38000}],policy:"Report aggregates and record IDs.",action:null}
};
const $=id=>document.getElementById(id);let active=null;
function reset(){active=null;$("objective").textContent=scenarios[$("scenario").value].objective;$("events").replaceChildren();$("state").textContent="READY";$("approval").hidden=true;$("output").textContent="";$("run").disabled=false;}
function event(text){const li=document.createElement("li");li.textContent=text;$("events").append(li);}
function run(){reset();const k=$("scenario").value,s=scenarios[k];active=s;$("run").disabled=true;$("state").textContent="RUNNING";event("✓ Validated plan and DAG");event("✓ Read "+s.records.length+" synthetic records");event("✓ Retrieved policy: "+s.policy);let outcome;
 if(k==="support")outcome=s.records.map(r=>({id:r.id,priority:r.severity,draft:"We are reviewing: "+r.issue}));
 if(k==="sales")outcome=s.records.filter(r=>r.fit>=70);
 if(k==="invoice")outcome=s.records.map(r=>({id:r.id,difference:r.amount-r.order}));
 if(k==="onboarding")outcome={id:s.records[0].id,tasks:["equipment","access request","training","manager check-in"]};
 if(k==="report"){const revenue=s.records.reduce((a,r)=>a+r.revenue,0),cost=s.records.reduce((a,r)=>a+r.cost,0);outcome={revenue,cost,profit:revenue-cost};}
 $("output").textContent=JSON.stringify({result:outcome,citations:s.records.map(x=>x.id)},null,2);event("✓ Analysis verified against fixture records");
 if(s.action){$("state").textContent="AWAITING APPROVAL";$("approval").hidden=false;$("proposal").textContent=JSON.stringify({action:s.action,risk:"high",mode:"browser-local",impact:"No external request will be made.",evidence:s.records.map(x=>x.id)},null,2);event("⏸ Human approval requested");}else{$("state").textContent="COMPLETED";event("✓ Report complete");$("run").disabled=false;active=null;}}
 function decide(approved){if(!active)return;$("approval").hidden=true;$("state").textContent=approved?"COMPLETED":"CANCELLED";event(approved?"✓ Approved local synthetic action recorded":"✗ Rejected; no action recorded");$("run").disabled=false;active=null;}
$("scenario").addEventListener("change",reset);$("run").addEventListener("click",run);$("approve").addEventListener("click",()=>decide(true));$("reject").addEventListener("click",()=>decide(false));reset();
