# Verification
Measured directly on this local development preview. No claim of production certification, external provider quality, or commercial impact.

| Check | Observed result |
|---|---|
| Backend integration/unit suite | 29 passed, 89% statement coverage |
| Critical engine | 90% coverage |
| Plan validation/planner | 97% / 96% coverage |
| Tenant-scoped FastAPI API | 90% coverage |
| Auth | 96% coverage |
| Frontend | TypeScript check, 2 Vitest tests, Next.js production bundle passed |
| End-to-end workflow browser test | 1 Playwright test passed; account registration, execution, approval, completion |
| Local MCP | Actual stdio call returned both expected fictional complaint records |
| Offline planner evaluation | 120/120 passed; simplistic baseline 20/120 |
| Five sequential synthetic API benchmarks | 5/5 completed; median 4,135.01 ms on shared test machine |

Detailed reproducible [evaluation](evaluation-results.json), [benchmark](benchmark-results.json), [tests](../tests/test_nexus.py) and [browser test](../apps/web/e2e/workflow.spec.ts). Screenshots and the 41.5-second actual Groq-powered screen recording represent actual local browser interactions, not a design mockup. The coverage and benchmark are development measurements, not production SLAs.

## Live provider and learned embeddings
- Groq GPT-OSS-120B: 4/5 end-to-end prompts completed. Four selected the expected tools, contained grounded record citations and matched approval expectations. The fifth request returned an HTTP error before planning. The test intentionally retained that failure. One later rerun completed with grounded employee-record citation; the original 4/5 first-pass result remains unchanged. See [raw measured results](live-evaluation.json).
- GitHub metadata fetched successfully; PyPI timed out initially and succeeded on retry. Both connectors are read-only, use fixed HTTPS hosts and validated path segments, and are disabled in public sandbox mode.
- Actual CPU MiniLM model returned 384-dimensional embeddings; one paraphrase-versus-unrelated comparison gave cosine 0.4687 vs -0.0019. This is a sanity check, not a retrieval benchmark. The optional semantic mode needs its model and a freshly ingested database; lexical mode remains default.
- GitHub Actions security audit succeeded on run [51278982826](https://github.com/Swastikthakur/nexus-agentic-automation/actions/runs/51278982826) after updating Vitest and its lockfile; local npm audit found zero vulnerabilities. The updated [run 51280491037](https://github.com/Swastikthakur/nexus-agentic-automation/actions/runs/51280491037) passed all three jobs: backend, frontend including npm audit, and Docker Compose plus Playwright. PostgreSQL, pgvector, Redis, an independently running worker and the Next.js proxy were exercised by the integration job.
- The free Supabase PostgreSQL project is provisioned with 14 application tables in a private schema, owned by a restricted backend login. A query verified vector(384) and denied schema usage to anon/authenticated roles. A separate cloud pgvector query ranked the real MiniLM vectors (related 0.468712, unrelated -0.001909), excluding a deliberately closer record from another tenant. The [public FastAPI backend](https://nexus-agentic-automation-api.vercel.app/) is live on Vercel Hobby; root, health, and database readiness returned HTTP 200. A Vercel-compatible request-worker entrypoint has been added and tested locally: invoice run waits for approval, repeat calls remain idempotent, cross-tenant access is denied, approval creates exactly one synthetic effect, and a saved workflow completes. This is not an always-on worker deployment. GitHub Pages remains a browser-local showcase. No v1.0.0 release is claimed.

## Hosted release smoke test (2026-12-23)
- Production Vercel build from commit `c1ef3d3` succeeded. `/v1/demo/config` confirmed Groq provider, public sandbox and external writes disabled. Anonymous fictional workspace creation returned 201.
- An arbitrary synthetic invoice instruction selected `records.read`, `knowledge.search`, `analysis.summarize`, `email.draft`, and `records.create`, reported 2,334 provider tokens, and paused for human approval. Approval returned HTTP 200; the run completed. All actions were synthetic.
- [GitHub Actions verification run #5](https://github.com/Swastikthakur/nexus-agentic-automation/actions/runs/51297337958) succeeded after serverless request-worker changes.

- A second hosted anonymous workspace returned 201, received 404 for the first workspace’s run, and listed no executions (HTTP 200, empty list). This verified tenant isolation on the deployed PostgreSQL-backed API.

- The [public Next.js application](https://nexus-agentic-automation.vercel.app/) served the UI and successfully proxied health, readiness and provider configuration. A real browser launched a private workspace, submitted a free-form customer-support objective, observed the five-step Groq plan, approved a synthetic record and confirmed completion in History.

## Public UI and onboarding verification (2026-12-23)
- [GitHub Actions run #7](https://github.com/Swastikthakur/nexus-agentic-automation/actions/runs/51303172996) succeeded for commit `935551c`, including new graph layout/contrast and public onboarding browser checks.
- Production Vercel frontend deployed the same commit. On an anonymous workspace, the first-visit tour traversed 13/13 actual screens and the final action returned to the workflow builder. No AI call was made by the tour itself. Public registration was hidden and the one-click sandbox worked.
- An executive report through the redesigned UI completed on Groq with two validated tool steps. Browser-computed graph node backgrounds were RGB(25, 40, 48), with title text RGB(239, 249, 250); screenshot inspection confirmed legible labels and connecting arrows.
- Browser inspection verified six agent roles and six allowed public tools, preloaded policy documents and a live invoice-policy search, plus the workspace audit event. Public upload remains disabled.

- During a later post-release check, database readiness returned HTTP 500 while the provider-config endpoint remained reachable. Cloud PostgreSQL showed 15 idle backend sessions. A serverless connection-lifecycle fix uses SQLAlchemy NullPool and disables Psycopg prepared statements for request-worker mode; public UI avoids continuous polling of inactive lists. The fix is subject to a fresh deployment and readiness check.
