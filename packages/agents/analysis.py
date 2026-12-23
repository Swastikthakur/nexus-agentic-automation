"""Deterministic analysis of synthetic enterprise records, with evidence references."""
from typing import Any

DATA = {
    "complaints": [{"id":"C-101","severity":"high","issue":"Payment duplicated","customer":"Asha"},{"id":"C-102","severity":"normal","issue":"Delivery status","customer":"Noah"}],
    "leads":[{"id":"L-101","fit":90,"name":"Northstar"},{"id":"L-102","fit":42,"name":"Elm"}],
    "invoices":[{"id":"I-101","amount":1250,"purchase_order":1000},{"id":"I-102","amount":800,"purchase_order":800}],
    "employees":[{"id":"E-101","role":"Engineer","name":"Mira"}],
    "metrics":[{"id":"M-101","revenue":40000,"cost":25000},{"id":"M-102","revenue":60000,"cost":38000}],
}
POLICIES = [
    ("support", "Customer support policy", "High severity payment complaints require human review before any customer response. Acknowledge the issue; do not promise a refund."),
    ("sales", "Sales qualification policy", "Prioritize leads with fit score at least 70. Draft personalized outreach; obtain approval before sending."),
    ("invoice", "Procurement invoice policy", "Flag any mismatch between invoice amount and purchase order. Never approve payment without human review."),
    ("onboarding", "Employee onboarding policy", "Create onboarding tasks for equipment, access request, security training, and manager check-in. Do not grant access automatically."),
    ("report", "Reporting policy", "Report aggregate revenue, cost, and profit from recorded metrics. Cite source record identifiers."),
]

def summarize(mode: str, inputs: dict[str, Any]):
    records = next((v["records"] for v in inputs.values() if isinstance(v, dict) and "records" in v), [])
    citations = [c for v in inputs.values() if isinstance(v,dict) for c in v.get("citations", [])]
    if mode == "support":
        result = [{"id":r["id"],"priority":r["severity"],"response":f"Hi {r['customer']}, we are reviewing your {r['issue'].lower()} issue."} for r in records]
    elif mode == "sales":
        result = [{"id":r["id"],"name":r["name"],"follow_up":f"Hello {r['name']}, could we discuss your requirements?"} for r in records if r["fit"]>=70]
    elif mode == "invoice":
        result = [{"id":r["id"],"difference":r["amount"]-r["purchase_order"],"status":"review" if r["amount"]!=r["purchase_order"] else "matched"} for r in records]
    elif mode == "onboarding":
        result = [{"id":r["id"],"tasks":["equipment","access request","security training","manager check-in"]} for r in records]
    elif mode == "report":
        revenue=sum(r["revenue"] for r in records); cost=sum(r["cost"] for r in records)
        result={"revenue":revenue,"cost":cost,"profit":revenue-cost}
    else:
        raise ValueError("unknown analysis mode")
    return {"analysis":result,"citations":citations+[{"source":r["id"],"kind":"synthetic-record"} for r in records]}
