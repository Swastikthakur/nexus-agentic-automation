# Architecture
## Execution lifecycle
```mermaid
stateDiagram-v2
 [*] --> queued
 queued --> planning
 planning --> running
 running --> awaiting_approval
 awaiting_approval --> queued: approval
 awaiting_approval --> cancelled: reject or cancel
 running --> completed
 running --> failed
 running --> cancelled
 planning --> failed
```
API persists the run before returning HTTP 202. A worker atomically claims only queued runs. LangGraph executes the planning and supervisor nodes; the authoritative persisted checkpoint is the run plan plus unique step rows. Dependencies must form a DAG; a bounded step count and token limit are validated. Ready read operations run concurrently, up to eight at a time. Writes execute only after a tenant-scoped approval matching the recomputed full payload. Synthetic effects and their step status commit together with a unique run/step key. Expired worker claims are retried; external non-idempotent operations are deliberately not present.

## Data model
```mermaid
erDiagram
 USER ||--o{ MEMBERSHIP : belongs
 WORKSPACE ||--o{ MEMBERSHIP : includes
 USER ||--o{ SESSION : authenticates
 WORKSPACE ||--o{ WORKFLOW : owns
 WORKFLOW ||--o{ WORKFLOW_VERSION : snapshots
 WORKFLOW ||--o{ RUN : executes
 RUN ||--o{ STEP : records
 RUN ||--o{ APPROVAL : gates
 RUN ||--o{ EFFECT : creates
 RUN ||--o{ AUDIT : emits
 WORKSPACE ||--o{ DOCUMENT : owns
 DOCUMENT ||--o{ CHUNK : splits
```
All API queries scope by authenticated workspace. Public provider reservations are global and unique by date and slot; they cap inference even across concurrent workers. Anonymous workspace bootstrapping generates an isolated fictional account. No user-controlled arbitrary SQL or code tool. Document content is evidence, not instruction.

## Decisions
- ADR-001: database state is the resume checkpoint. Do not rely on ephemeral request state.
- ADR-002: synthetic mutation model with strict payload match; never transmit external emails in demo.
- ADR-003: typed, bounded tool registry instead of arbitrary code execution.
- ADR-004: separate UI API proxy from provider credentials; user session token is held in memory, not localStorage.
- ADR-005: lexical feature hashing is the offline baseline; optional MiniLM creates learned 384-dimensional vectors. PostgreSQL applies tenant filtering and cosine-distance ordering. ANN indexing is future work.

## Observability and integration
The optional `NEXUS_TRACE_CONSOLE=1` enables OpenTelemetry console export of run and read-tool spans with run ID, tool name and attempt number; no payloads or credentials are attached. Redis is an optional best-effort work notification; database polling is the durable fallback. The local MCP stdio adapter exposes only fictional enterprise records and policy lookup, with fixed subprocess parameters not selected by the model.
