# Verification
Measured directly on this local development preview. No claim of production certification, external provider quality, or commercial impact.

| Check | Observed result |
|---|---|
| Backend integration/unit suite | 29 passed, 89% statement coverage |
| Critical engine | 83% coverage |
| Plan validation/planner | 97% / 96% coverage |
| Tenant-scoped FastAPI API | 88% coverage |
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
- The free Supabase PostgreSQL project is provisioned with 14 application tables in a private schema, owned by a restricted backend login. A query verified vector(384) and denied schema usage to anon/authenticated roles. A separate cloud pgvector query ranked the real MiniLM vectors (related 0.468712, unrelated -0.001909), excluding a deliberately closer record from another tenant. The public FastAPI/worker deployment remains pending because Render and Northflank require card verification even on their $0 plans. A Vercel-compatible request-worker entrypoint has been added and tested locally: invoice run waits for approval, repeat calls remain idempotent, cross-tenant access is denied, approval creates exactly one synthetic effect, and a saved workflow completes. This is not an always-on worker deployment. GitHub Pages remains a browser-local showcase. No v1.0.0 release is claimed.
