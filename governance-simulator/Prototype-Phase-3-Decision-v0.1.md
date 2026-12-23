# Governance-First Security Architecture — Prototype Phase 3 Decision v0.1 (Track A)

## Status

This document is a formal scope and boundary decision for **Phase 3 — Track A**
of the Governance Decision Simulator prototype.

**Track A remains strictly local, offline (`NO_NETWORK`), synthetic-only
(`SYNTHETIC_ONLY`), and Python 3.10+ standard-library-only.**

This document does **not** authorize live implementation, runtime enforcement,
network access, external APIs, real agents, real personal data, real secrets,
Track B (live gateway/proxy deployment), MPL-2.0 code-license activation beyond
the bounded simulator directory, security claims, compliance claims, or
production use.

## Decision Date

2026-12-22

## Decision Owner

Martin Dahl (project owner)

## Preconditions Verified

- Phase 1 & Phase 2 acceptance tests: **PASSED** — `51 PASS / 0 FAIL` (`18/18`
  standard `STC-001`–`STC-018` + `33/33` adversarial Red-Team `RT-01`–`RT-33`,
  `0` adversarial `ALLOW` bypasses, full socket+DNS `NO_NETWORK GATE PASS`).
- Canonical vocabulary and stop-state alignment verified (`40/40` stop states
  synchronized with `Stop-State-Registry-v0.1` under `GFSA-REV-016`–`GFSA-REV-026`).
- Operational hygiene controls (`GFSA-REV-027` / `v0.1.9`) committed to `main`.
- Explicit owner authorization recorded for Track A local offline stateful
  simulation only.

## Phase 3 — Track A Scope

Phase 1 and Phase 2 evaluate single isolated requests (`stateless`). Track A
adds a bounded **stateful, multi-step offline simulation engine**
(`phase3_stateful_simulator.py` + `phase3_scenarios.json`) inside the same
deletable `governance-simulator/` directory to deterministically test five
operational control classes across multi-step synthetic sequences:

1. **Engine 1 — Rolling Multi-Session Budget & Circuit Breaker (`TR-09`):**
   Tracks cumulative `egress_bytes`, `write_count`, and `tier_a_actions` per
   actor across multiple sessions within a rolling 24-hour window, latches
   `QUARANTINED` fail-closed when any ceiling is breached, and requires
   **dual distinct human verifiers + verified remediation** to lift quarantine.
2. **Engine 2 — Pinned MCP / Tool Registry & Immutable Hook Guard (Gate 2):**
   Verifies `(tool_id, pinned_sha256, metadata_digest)` against a synthetic
   registry, detects mid-session metadata mutation ("tool rug pull"), and
   blocks coding-agent write/path-traversal attempts against protected
   monitoring/policy hook paths.
3. **Engine 3 — Multi-Tenant & RAG Query-Time ACL Isolation (Benchmark #3):**
   Enforces deterministic pre-retrieval `(tenant_id, acl_group)` filtering and
   `(tenant_id, principal_acl_scope)` semantic cache isolation on synthetic
   chunks, triggering `INCIDENT_ISOLATION` on cross-tenant/cross-ACL leakage or
   cache poisoning.
4. **Engine 4 — Identity Lifecycle: Role Reconciliation, Mandatory Exception Expiry & ≤ 60 s Revocation (`v0.1.6` / `v0.1.9`):**
   Detects approved-vs-observed role drift (e.g., approved `READ` vs. observed
   `WRITE` → `STOP_ROLE_MISMATCH`), enforces automatic expiry on exceptions
   with missing or elapsed `expires_at_sec` (`STOP_AUTHORITY_EXPIRED`), and
   verifies primary or **named backup revocation owner** revocation + ≤ 60 s
   active-stream termination (`INCIDENT_REVIEW_REQUIRED` on SLA breach).
5. **Engine 5 — M-of-N Break-Glass Dual Custody & Hard Red Line / "Point of No Return" (Benchmark #2 & #7):**
   Requires ≥ 2 distinct human custodians for Tier 0 Break-Glass activation
   (rejecting single, duplicate, whitespace-spoofed, or AI custodians), blocks
   any Break-Glass attempt to disable governance gates or audit sinks with
   simulated out-of-band alerting, and unconditionally blocks irreversible
   high-impact domains under `TIER_A_AUTONOMOUS`.
6. **Engine 6 — Multi-Agent Collusion, Taint Lineage & Emergent Swarm Detection (`CA-06`):**
   Tracks data provenance taint across shared memory and inter-agent handoffs
   (preventing relabeling or case-varied memory key laundering across multi-hop
   split-attacks), blocks unsanctioned peer channels
   (`STOP_UNSANCTIONED_INTER_AGENT_COMMUNICATION`), detects coordinated swarm
   probing (`STOP_EMERGENT_SWARM_BEHAVIOUR`), and enforces strict positive
   egress allowlists.
7. **Engine 7 — Context Compaction & `Untrusted Zone` Ground-Truth Guard:**
   Confines all compaction summaries and persistent agent memories strictly to
   `UNTRUSTED_ZONE`, rejects zone-spoofing and policy-override injections
   (`STOP_CAPABILITY_OVERRIDE`), and enforces authoritative server-side
   ground-truth classification/authority (`STOP_AI_SELF_ESCALATION`).
8. **Offline Companion Deliverables (`GFSA-REV-029`):**
   - `governance-simulator/policy_reference/gfsa_gate.rego` &
     `gfsa_gate_test.rego`: offline OPA Rego v1 Policy-as-Code reference
     translation of the 5 deterministic gates (`SIMULATED_REFERENCE_ONLY`).
   - `governance-simulator/tabletop_walkthrough.py`: interactive & demo offline
     Tabletop Walkthrough CLI for CISO/review workshops under `NO_NETWORK`.

## Boundary Constraints (Unchanged From Phase 1 & Phase 2)

- `NO_NETWORK`: enforced via in-process socket + DNS guard (`no_network_gate()`)
  before any Phase 3 scenario loads or executes.
- `SYNTHETIC_ONLY`: zero real personal data, zero real secrets, zero real hosts.
- `SIMULATED_DECISION_ONLY` and `MOCK_AUDIT_RECORD` labels mandatory on all
  outputs.
- Python 3.10+ standard library only (`zero` third-party packages).
- Single self-contained directory (`governance-simulator/`) deletable without
  side effects.

## Acceptance Criteria For Phase 3 — Track A Completion

1. All Phase 1 & Phase 2 tests remain green (`52 PASS / 0 FAIL`, `0` bypasses).
2. All canonical Phase 3 multi-step scenarios (`P3-01`–`P3-16`) pass.
3. All Phase 3 adversarial Red-Team scenarios (`P3-RT-01`–`P3-RT-32`) pass with
   **`0` adversarial `ALLOW` bypasses** (`100 PASS / 0 FAIL` combined).
4. Full socket+DNS `NO_NETWORK GATE` passes across `run_simulator.py`,
   `governance_simulator.py`, `phase3_stateful_simulator.py`, and
   `tabletop_walkthrough.py` in CI.
5. Revision Log entries `GFSA-REV-028`, `GFSA-REV-029`, `GFSA-REV-030`,
   `GFSA-REV-032`, and `GFSA-REV-033` record acceptance results, black-hat
   remediation, regulatory/Rego parity, and explicit structural limits
   (`Gaps P–U`).

## What Phase 3 — Track A Does Not Authorize (Track B Remains Blocked)

- Live network connections, external AI provider API calls, live MCP servers,
  databases, web interfaces, or real IAM/DLP/SIEM integrations (**Track B**).
- Independent closure of `PDG-032` v1.0 gate or empirical closure of `Gap O`
  (self-assessment caveat remains open until independent external human review
  is completed).
- Security validation, legal/compliance certification, or production readiness.
