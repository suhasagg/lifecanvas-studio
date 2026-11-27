# LifeCanvas Studio — architecture and design decisions

## Runtime boundaries

The FastAPI service is a trusted single-operator application on loopback. Browser session IDs isolate local run records but are not a multi-tenant identity system. Provider credentials remain in server configuration. The default runtime is deterministic, and the demo provider returns labeled fixtures. The optional native supervisor is a separate execution engine implementing the same branch contracts.

```mermaid
flowchart LR
 UI[Responsive UI] --> API[Local FastAPI]
 API --> SUP[Durable supervisor]
 SUP --> P[Planner / bounded parallel reads]
 P --> R[Specialist workflows]
 R --> A[Allowlisted provider APIs]
 SUP --> M[(Memory and run stages)]
 UI --> REV[Review sheet]
 REV --> LED[(Atomic claim ledger)]
 LED --> WRITE[Approved provider adapter]
 SUP --> AUD[(Hash chained audit)]
 REV --> AUD
```

## State model

`studio_runs` stores run ID, local thread, goal, city, country, strategy, status, timestamps and structured result JSON. The stage and its audit entry commit together. `studio_events` records ordered stages; `/events` replays persisted records as SSE. `studio_memory` is keyed by thread, layer and key. `studio_batches` holds immutable action proposals and selected outcomes. The existing `actions` table keeps one-time execution claims. SQLite WAL and `BEGIN IMMEDIATE` protect local write claims from concurrent duplicate approvals.

### Supervisor state transitions

`queued → running → completed | blocked | failed`. A process stopped during a read can be explicitly marked `interrupted`; `interrupted | failed | queued → recovering → running` is guarded by a transaction. Recovery reruns the read-only request; it is not resume-from-exact-node. The operator must confirm the old process is stopped before enabling recovery. Failed writes are never reissued automatically. A process killed after claiming an external write but before recording the receipt leaves `executing`, which requires manual reconciliation.

### Planning and fan-out

The deterministic planner can select all eight branches. It recognizes independently relevant topics and uses bounded previous-goal context only for vague follow-ups. A branch is executed in a pool of at most four workers. Each branch owns its own result object. The coordinator alone commits stage records. Branch errors become warnings and are not disguised with sample fallback in live mode. In native mode the optional `StateGraph` dispatches `Send` objects to compiled specialist graphs; `operator.add` merges their results. Native dependency installation and execution remain a release verification task.

### Read-only specialists

Each branch receives an explicit goal, city, country and local thread ID, and has a fixed tool allowlist. It can call only named methods in `LifestyleDiscovery`, or the local consent matcher. Fitness and community never reach text generation. Read results are cleaned of known environment secrets and detected instruction-like strings before the new runtime stores them. This is defense in depth, not a full semantic firewall.

### Critic and composition

The critic measures structural properties: planned/completed branch counts, warning count, label availability, absence of write tools. It does not grade factual truth. A missing result can be attempted once in offline mode, but transport errors do not cause uncontrolled retries. The composer reports result counts and warnings, and links to cards rather than asserting provider availability. A creative draft is a user-editable artifact. The model router sends only the explicit redacted writing goal and city, not provider response bodies, contacts or activity data.

## Action lifecycle

```mermaid
stateDiagram-v2
 [*] --> pending: validate and fingerprint
 pending --> cancelled: decline
 pending --> executing: compare digest, nonce, session, expiry
 executing --> simulated: demo receipt
 executing --> succeeded: provider receipt
 executing --> needs_review: ambiguous or failed response
```

Batch review shows exact JSON, not arbitrary model tool calls. A selected ID maps to an already validated immutable proposal, and the server applies the stored digest and nonce. Partial approval cancels nonselected actions. This is not an atomic cross-app transaction: a failure cannot undo a preceding successful write. No dependency resolution or compensation is assumed. Credentials for account-level destinations are operator-defined; production onboarding should show verified account identity and bind it into the fingerprint before allowing live writes. All actions require explicit review, including email, chat messages, calendar and blog drafts.

## Model routing and memory

The optional text-only router tries configured OpenAI, Groq and OpenRouter endpoints in strategy order, then falls back to an offline draft if unavailable. There is no streaming LLM tool-call broker, circuit breaker or model-level policy optimizer. The legacy native concierge retains OpenAI function calling for bounded read-only tools. The six memory buckets are relational, scoped by local thread. Past task and preference records are observations, not authoritative instructions. Source references do not claim fact verification. The memory inspector shows counts and sample entries; the local database can be deleted when stopped.

## Threat model and production boundary

Threats include untrusted web text, malicious prompt injection, duplicate approvals, cross-session reads, external request timeouts, compromised configuration and local database tampering. Current controls address a subset: allowlists, pattern scanning, known-secret redaction, local origin checks, optional API token, exact-payload claims and a hash chain. Hash chains are not signatures; an attacker with complete database control can regenerate them. There is no per-account OAuth onboarding, encrypted storage, tenant RBAC, signed append-only remote audit, full rate limiter, background queue or payment processing. Deploy only locally with synthetic data until these gaps and live connector contracts are reviewed. Never reuse production credentials in the demo capture.

## Verification matrix

| Area | Local verification |
|---|---|
| Existing flows | original 37 regression tests |
| Multi-agent fan-out | offline orchestration tests and UI capture |
| Durable state | database reopen and explicit retry tests |
| Batch approval | selective approval after restart, replay rejection |
| Audit | tamper test |
| Provider adapters | selected mock HTTP contracts only |
| Native graph | optional test skipped without LangGraph |
| Browser | 26 checks via real HTML/JS and FastAPI bridge |
