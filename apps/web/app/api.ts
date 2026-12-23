export async function request<T>(path:string,token?:string,body?:unknown):Promise<T>{
 const r=await fetch("/backend"+path,{method:body===undefined?"GET":"POST",headers:{...(token?{Authorization:"Bearer "+token}:{}),...(body===undefined?{}:{"Content-Type":"application/json"})},body:body===undefined?undefined:JSON.stringify(body)});
 if(!r.ok){const detail=await r.text();throw new Error("Request failed ("+r.status+"): "+detail.slice(0,200));}
 return r.json() as Promise<T>;
}
export function pretty(value:unknown){return JSON.stringify(value,null,2)}
export function statusClass(status:string){return ["completed","approved"].includes(status)?"success":["failed","cancelled","rejected"].includes(status)?"failure":status==="awaiting_approval"||status==="pending"?"warning":"active"}
