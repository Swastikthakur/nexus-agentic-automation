"""Typed, explicitly permissioned tools. No arbitrary code or URL execution."""
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Literal
from pydantic import BaseModel, Field
import httpx

class Empty(BaseModel):
    model_config = {"extra": "forbid"}
class Query(Empty):
    query: str = Field(min_length=1, max_length=500)
class Dataset(Empty):
    dataset: Literal["complaints","leads","invoices","employees","metrics"]
class Create(Empty):
    target: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=4000)
class PyPI(Empty):
    package: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
class Github(Empty):
    owner: str = Field(pattern=r"^[A-Za-z0-9_.-]+$", max_length=100)
    repo: str = Field(pattern=r"^[A-Za-z0-9_.-]+$", max_length=100)

@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    schema: type[BaseModel]
    risk: str
    mode: str
    side_effect: bool = False
    retries: int = 2
    timeout: int = 15
    @property
    def output_schema(self):
        return {"type": "object", "additionalProperties": True}

CATALOG = {
    "mcp.records": Tool("mcp.records", "Read seeded dataset via local MCP server", Dataset, "low", "synthetic-mcp"),
    "records.read": Tool("records.read", "Read seeded enterprise dataset", Dataset, "low", "synthetic"),
    "knowledge.search": Tool("knowledge.search", "Search tenant knowledge with citations", Query, "low", "local"),
    "records.create": Tool("records.create", "Create a synthetic enterprise task or approval record", Create, "high", "synthetic", True, 0),
    "email.draft": Tool("email.draft", "Save an email draft in the synthetic outbox (never sends)", Create, "low", "synthetic"),
    "email.send": Tool("email.send", "Record a message in the synthetic sent outbox; no external transmission", Create, "high", "synthetic", True, 0),
    "pypi.package": Tool("pypi.package", "Read public PyPI package release metadata", PyPI, "low", "live-read-only"),
    "github.repository": Tool("github.repository", "Read public GitHub repository metadata", Github, "low", "live-read-only"),
}
MOCK_ONLY = ["Gmail OAuth", "Slack", "Jira", "Google Sheets", "REST write", "Webhooks", "MCP remote", "PostgreSQL arbitrary SQL"]

async def github_read(args: Github):
    # URL is constructed from fixed HTTPS host plus validated path segments. Redirects off.
    if args.owner in (".", "..") or args.repo in (".", ".."):
        raise ValueError("invalid GitHub path")
    async with httpx.AsyncClient(timeout=10, follow_redirects=False) as client:
        response = await client.get(f"https://api.github.com/repos/{args.owner}/{args.repo}", headers={"Accept": "application/vnd.github+json"})
        response.raise_for_status()
        obj = response.json()
        return {k: obj.get(k) for k in ("full_name", "description", "html_url", "default_branch", "open_issues_count")}


async def pypi_read(args: PyPI):
    async with httpx.AsyncClient(timeout=20,follow_redirects=False) as client:
        response=await client.get(f"https://pypi.org/pypi/{args.package}/json")
        response.raise_for_status()
        obj=response.json()["info"]
        return {k:obj.get(k) for k in ("name","version","summary","requires_python","package_url")}
