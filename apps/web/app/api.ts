export async function request<T>(path:string,token?:string,body?:unknown):Promise<T>{
 const r=await fetch("/backend"+path,{method:body===undefined?"GET":"POST",headers:{...(token?{Authorization:"Bearer "+token}:{}),...(body===undefined?{}:{"Content-Type":"application/json"})},body:body===undefined?undefined:JSON.stringify(body)});
 if(!r.ok){const detail=await r.text();let message=detail.slice(0,200);try{const parsed=JSON.parse(detail);if(typeof parsed.detail==="string")message=parsed.detail;}catch{}throw new Error(message||("Request failed ("+r.status+")"));}
 return r.json() as Promise<T>;
}
export function pretty(value:unknown){return JSON.stringify(value,null,2)}
export function statusClass(status:string){return ["completed","approved"].includes(status)?"success":["failed","cancelled","rejected"].includes(status)?"failure":status==="awaiting_approval"||status==="pending"?"warning":"active"}


export function layoutWorkflow(steps:{id:string;depends_on:string[]}[]){
 const known=new Map(steps.map(step=>[step.id,step]));
 const depths=new Map<string,number>();
 function depth(id:string,visiting=new Set<string>()):number{
  if(depths.has(id))return depths.get(id)!;
  if(visiting.has(id))return 0;
  const step=known.get(id);if(!step)return 0;
  const next=new Set(visiting);next.add(id);
  const level=step.depends_on.length?Math.max(...step.depends_on.map(dep=>depth(dep,next)))+1:0;
  depths.set(id,level);return level;
 }
 const rows=new Map<number,number>();
 const positions:Record<string,{x:number;y:number}>={};
 for(const step of steps){const level=depth(step.id);const row=rows.get(level)||0;rows.set(level,row+1);positions[step.id]={x:level*286,y:row*146};}
 return positions;
}
