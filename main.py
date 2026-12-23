"""Vercel ASGI entrypoint; Docker uses nexus.main directly."""
import os
import sys
from pathlib import Path

os.environ.setdefault("NEXUS_REQUEST_WORKER","1")
os.environ.setdefault("NEXUS_INLINE_WORKER","0")
sys.path.insert(0,str(Path(__file__).parent/"services"/"api"))
if os.getenv("VERCEL") and not os.getenv("DATABASE_URL"):
    raise RuntimeError("Configure the private PostgreSQL connection before deployment.")
from nexus.main import app

@app.get("/")
def api_index():
    return {"service":"NEXUS API","mode":"request-worker","health":"/health","documentation":"/docs"}
