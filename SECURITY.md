# Security policy
This is a local development preview. Report vulnerabilities privately to the repository owner using GitHub security advisories; do not publish personal data or credentials.
- Passwords are scrypt-hashed with random salts; sessions are random bearer tokens stored as digests with eight-hour expiry.
- Tenant access is checked from membership on each authenticated request. Only owner/approver roles may decide approvals. The current UI creates an owner workspace and does not expose role administration.
- Synthetic side effects require explicit approval of exact arguments and target. Reject/cancel does not execute. Real irreversible write connectors are not implemented.
- Tool registry excludes arbitrary execution. The only live tool constructs a fixed GitHub API URL from constrained path components, with redirects disabled. Provider base URL is trusted deployment configuration, never chosen by the model.
- Document size/type limits and provenance are enforced; retrieval text is labeled untrusted. The offline planner does not execute retrieved instructions.
- CORS is restricted by configured origins. In-process rate limiting is best-effort, not a distributed gateway. Logs/audits avoid storing provider credentials (but may contain synthetic user inputs); use privacy controls before production.
- Current gaps: TLS/reverse proxy, external identity provider, MFA, centralized throttling, encrypted live integration secrets, persistent distributed tracing, document sandboxing, malware scanning, retention and deletion policy, database RLS defense-in-depth, thorough concurrency and penetration tests. Do not deploy public multi-tenant production workloads until addressed.
