# API
Interactive OpenAPI: /docs, schema /openapi.json. Requests use Bearer session token obtained from POST /v1/auth/register or /v1/auth/login. All application endpoints require a token.
- GET /health, /ready: service status.
- POST /v1/runs: objective, idempotency_key, optional budgets.
- GET /v1/runs, /v1/runs/{id}: tenant-scoped history and steps.
- POST /v1/runs/{id}/cancel; GET /v1/runs/{id}/events (SSE).
- GET /v1/approvals; POST /v1/approvals/{id} with action approve, reject, cancel.
- GET/POST /v1/workflows; POST /v1/workflows/{id}/versions and /runs.
- GET/POST /v1/documents; JSON upload name + base64 (maximum 2 MiB, supported PDF, TXT, MD, CSV).
- POST /v1/knowledge/search: query and optional document name.
- GET /v1/integrations, /v1/agents, /v1/workspace, /v1/audit, /v1/analytics.
