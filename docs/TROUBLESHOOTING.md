# Troubleshooting
- API 401: create an account or sign in; tokens expire in eight hours. Refreshing loses the in-memory session.
- Failed provider plan: check server-configured base URL, model, JSON support and credentials; never paste keys into the UI.
- Approval pending: open Approvals and inspect all arguments. Reject if any discrepancy.
- No database migration: verify DATABASE_URL and pgvector extension permissions.
- UI disconnected: check /ready and NEXUS_API_URL. SSE reconnect can be triggered by revisiting the execution page; data polling still runs.
- Repeated identical request: use the same idempotency key to retrieve the existing run.
- Docker unavailable: use local SQLite instructions in README.
