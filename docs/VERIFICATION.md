# Verification
Measured directly on this local development preview. No claim of production certification, external provider quality, or commercial impact.

| Check | Observed result |
|---|---|
| Backend integration/unit suite | 26 passed, 90% statement coverage |
| Critical engine | 94% coverage |
| Plan validation/planner | 97% / 98% coverage |
| Tenant-scoped FastAPI API | 90% coverage |
| Auth | 96% coverage |
| Frontend | TypeScript check, 2 Vitest tests, Next.js production bundle passed |
| End-to-end workflow browser test | 1 Playwright test passed; account registration, execution, approval, completion |
| Local MCP | Actual stdio call returned both expected fictional complaint records |
| Offline planner evaluation | 120/120 passed; simplistic baseline 20/120 |
| Five sequential synthetic API benchmarks | 5/5 completed; median 4,135.01 ms on shared test machine |

Detailed reproducible [evaluation](evaluation-results.json), [benchmark](benchmark-results.json), [tests](../tests/test_nexus.py) and [browser test](../apps/web/e2e/workflow.spec.ts). Screenshots and the condensed screen recording represent actual local browser interactions, not a design mockup. The coverage and benchmark are development measurements, not production SLAs.

Docker, PostgreSQL/pgvector, live Redis service, real provider credentials, public full-stack deployment, and real LLM evaluations were not verified. GitHub Pages is a static browser-local synthetic showcase. No v1.0.0 release is claimed.
