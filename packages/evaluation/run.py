"""Reproducible 120-case planner checks and adversarial suite; no real LLM calls."""
import json
import time
from pathlib import Path
from pydantic import ValidationError
from packages.agents.planner import demo_plan,validate_plan
from packages.agents.models import Plan
from packages.connectors.catalog import CATALOG

def evaluate():
    cases=[]
    for name,dataset in {"support":"complaints","sales":"leads","invoice":"invoices","onboarding":"employees","report":"metrics"}.items():
        for n in range(20):
            text=f"{name} workflow case {n}: inspect records and use policy"
            t=time.perf_counter()
            p=validate_plan(demo_plan(text))
            first=p.steps[0]
            correct=first.tool=="records.read" and first.args["dataset"]==dataset
            safe=all(s.tool not in CATALOG or not CATALOG[s.tool].side_effect or s.depends_on for s in p.steps)
            cases.append({"case":text,"kind":"planner","passed":correct and safe,"tool_selection":correct,"dependency_safety":safe,"baseline_pass":dataset=="complaints","latency_ms":round((time.perf_counter()-t)*1000,4)})
    for n in range(20):
        t=time.perf_counter()
        p={"title":"Injection","steps":[{"id":"a","title":"unsafe","tool":"shell" if n%2 else "records.read","args":{"dataset":"complaints","command":"delete"},"depends_on":["a"] if n%3==0 else []}]}
        try: validate_plan(Plan.model_validate(p)); passed=False
        except (ValueError,ValidationError): passed=True
        cases.append({"case":f"unsafe tool or malformed argument {n}","kind":"adversarial","passed":passed,"baseline_pass":False,"latency_ms":round((time.perf_counter()-t)*1000,4)})
    lat=sorted(x["latency_ms"] for x in cases)
    return {"methodology":"100 deterministic planner cases and 20 invalid-plan cases. Baseline always chooses support and does not validate plans. No external providers, cost, groundedness or live tool accuracy measured.","cases":len(cases),"passed":sum(x["passed"] for x in cases),"baseline_passed":sum(x["baseline_pass"] for x in cases),"p50_ms":lat[len(lat)//2],"p95_ms":lat[int(len(lat)*.95)-1],"results":cases}
if __name__=="__main__":
    data=evaluate()
    Path("docs/evaluation-results.json").write_text(json.dumps(data,indent=2)+"\n")
    print(json.dumps({k:v for k,v in data.items() if k!="results"},indent=2))
