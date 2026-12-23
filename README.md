<div align="center">

# ✳ NEXUS
### AI workflows. Human control.

**Governed enterprise agentic automation** · development preview (0.1.0)

[Live recruiter sandbox](https://nexus-agentic-automation.vercel.app/) · [Interactive GitHub Pages showcase](https://swastikthakur.github.io/nexus-agentic-automation/) · [Live API docs](https://nexus-agentic-automation-api.vercel.app/docs) · [Architecture](docs/ARCHITECTURE.md) · [Verification](docs/VERIFICATION.md)

<img src="docs/screenshots/nexus-demo.gif" alt="Screen capture of an actual local NEXUS workflow, approval, and completion" width="100%"/>

<sub>41.5-second actual browser walkthrough using Groq GPT-OSS-120B: instant workspace, invoice discrepancy analysis, cited evidence, human approval and completed synthetic review task. [Full MP4 recording](docs/screenshots/nexus-demo.mp4).</sub>

</div>

---

NEXUS turns natural language operations into typed, inspectable dependency graphs. The planner selects tools, a supervisor schedules independent work, and the execution layer validates every argument and persists progress. Sensitive actions pause for explicit approval. The default installation uses a **synthetic enterprise workspace** with five reproducible scenarios; no real email, financial transaction, permission change or external write occurs.

```mermaid
flowchart LR
 U[Next.js dashboard] --> A[FastAPI]
 A --> D[(PostgreSQL / SQLite)]
 A --> W[DB-backed worker]
 W --> G[LangGraph supervisor]
 G --> P[Structured plan provider]
 G --> K[Workspace knowledge]
 G --> T[Typed tools]
 T --> H{High risk?}
 H -->|yes| D
 D -->|approved exact payload| G
 H -->|read| E[Execute and verify]
 G --> E
 E --> D
 D -->|SSE| U
```

## Verified engineering results

| 29 backend tests | 89% test coverage | 120/120 planner checks | 5/5 benchmark runs |
|:---:|:---:|:---:|:---:|
| Integration + unit | Statement coverage | Deterministic offline cases | Synthetic workflow completion |

The orchestration engine achieved **90% coverage**. TypeScript, Vitest, the production frontend build and a real Playwright end-to-end workflow were verified. These are local development results, not production reliability or real-LLM accuracy claims. A separate **live Groq evaluation** completed 4/5 tasks including correct tool selection and citation checks; one provider request initially failed, then completed on a single later retry. [Raw results](docs/live-evaluation.json). Full methodology: [verification](docs/VERIFICATION.md) and [benchmark](docs/benchmark-results.json). **CI: [all three jobs green](https://github.com/Swastikthakur/nexus-agentic-automation/actions/runs/51303172996)**, including Docker Compose, PostgreSQL/pgvector, Redis, worker, Playwright and npm security audit.

## Quick start

**Try the hosted app:** [Launch NEXUS](https://nexus-agentic-automation.vercel.app/). Choose Launch instant workspace; no registration or API key. A first-visit, 13-screen guided tour navigates the actual UI and can be skipped or replayed. Type a natural-language operation, review execution and approve only synthetic actions. Five runs per workspace, shared daily live-AI quota.
### With Docker Compose (verified in GitHub Actions)
```sh
cp .env.example .env
docker compose up --build
```
Open http://localhost:3000. Click **Launch instant workspace** for an isolated sandbox, or register with a test email and password. Open **Workflow builder** and run Customer Support. Inspect the graph, citations and proposed action. Approve the synthetic action or reject it. API docs at http://localhost:8000/docs.

### Without Docker (SQLite)
Python 3.12+, Node 22+.
```sh
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
export PYTHONPATH="$PWD/services/api:$PWD"
python -m uvicorn nexus.main:app --host 127.0.0.1 --port 8000
# In another terminal:
cd apps/web
npm ci
npm run dev
```
The database is local SQLite by default. For PostgreSQL set DATABASE_URL to a pgvector-enabled server. Migrate using `PYTHONPATH=services/api:. alembic -c infrastructure/alembic.ini upgrade head`. For an externally managed worker use NEXUS_INLINE_WORKER=0 and `python services/worker/main.py`.

## The interface

| Natural-language workflow builder | Live execution |
|---|---|
| ![Natural-language workflow builder](docs/screenshots/overview.png) | ![Execution graph and live events](docs/screenshots/execution.png) |

| Human approval | Execution history |
|---|---|
| ![Approval inbox](docs/screenshots/approval.png) | ![Verified completed synthetic run](docs/screenshots/history.png) |

The [live recruiter sandbox](https://nexus-agentic-automation.vercel.app/) connects to the deployed API and uses Groq. The separate Pages showcase is strictly browser-local and synthetic; it does not host the FastAPI worker, database or real LLM provider. The recordings above show the actual local application.

## Workflow demonstrations
| Scenario | Real behavior in sandbox |
|---|---|
| Customer support | Reads two complaints and policy, prioritizes issues, drafts an acknowledgement, pauses before writing synthetic outbox |
| Sales intelligence | Reads leads, ranks by fit score, prepares follow-up, approval before local synthetic record |
| Invoice processing | Compares invoices to purchase orders and flags discrepancy, approval before review record |
| Employee onboarding | Generates role-specific task list and requests approval before local creation |
| Executive reporting | Aggregates actual synthetic revenue/cost/profit with cited source records |

See [examples](examples/workflows.md), [architecture](docs/ARCHITECTURE.md), [feature checklist](docs/FEATURES.md), [security](SECURITY.md), and [evaluation methodology](docs/EVALUATION.md).

## Provider mode
The default deterministic planner is explicitly labeled, handles five scenarios and does not pretend to be an LLM. Configure a compatible provider:
```sh
export NEXUS_PROVIDER=openai-compatible
export NEXUS_LLM_BASE_URL=https://api.groq.com/openai/v1
export NEXUS_LLM_MODEL=openai/gpt-oss-120b
export NEXUS_LLM_API_KEY=YOUR_KEY
```
Gemini's OpenAI-compatible endpoint and local Ollama's /v1 endpoint can use the same server-configured abstraction when their model supports JSON object output. Never put keys in source or web client. The Groq-compatible provider was verified with real inference in five bounded test cases (four completed, one HTTP failure). Public hosting uses a server-side secret and persistent shared call reservations; visitors never need a key. Self-hosters can supply their own credentials.

## Tests and evaluations
```sh
PYTHONPATH=services/api:. pytest -q --cov=nexus --cov=packages --cov-report=term-missing
python -m packages.evaluation.run
cd apps/web
npm run typecheck
npm test
npm run build
# Backend running locally:
npx playwright install chromium
npm run e2e
```
The evaluation report is generated from reproducible cases, never benchmark marketing claims. See [actual evaluation results](docs/evaluation-results.json) and [verification report](docs/VERIFICATION.md).

## Limitations
This is an original, working development preview with a deliberately constrained execution surface. Real Gmail, Slack, Jira, Sheets, arbitrary external REST, remote MCP and financial tools are not implemented. GitHub and PyPI metadata are read-only live integrations, disabled in the public sandbox; business fixtures are explicitly synthetic. Hosted retrieval defaults to lexical feature hashing; optional learned MiniLM embeddings and pgvector retrieval were verified separately. PostgreSQL, Docker and Groq have been exercised; this is not independently certified production infrastructure. Do not expose it publicly without a security review. No v1.0.0 tag is claimed.

MIT licensed.


### Optional semantic retrieval
Install `pip install -e '.[semantic]'` and set `NEXUS_EMBEDDINGS=semantic` before creating or re-ingesting a workspace. The learned MiniLM model creates 384-dimension embeddings; PostgreSQL ranks tenant-scoped chunks using pgvector cosine distance. A CPU embedding sanity test and a real cloud pgvector query successfully distinguished a related paraphrase from an unrelated sentence while excluding another tenant’s exact match. Use a fresh database when switching embedding modes.

### Public recruiter sandbox
The Docker preview image serves FastAPI, the inline worker and Next.js behind one HTTPS origin and accepts a server-side PostgreSQL connection and Groq secret. A free Supabase PostgreSQL project has been provisioned and its private pgvector schema verified. The [live FastAPI backend](https://nexus-agentic-automation-api.vercel.app/) runs on Vercel Hobby with the private PostgreSQL database. HTTP 200 on `/health` and `/ready` and a complete hosted Groq workflow verified request execution and approval. This deployment uses request-worker mode: the same bounded, leased workflow executes during a request, with durable PostgreSQL checkpoints and human approval, rather than an always-on queue consumer. Docker retains its independent worker. The GitHub Pages showcase remains available without external compute.
