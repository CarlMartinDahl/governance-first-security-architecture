# Governance-First Security Architecture
## Red Team Findings
**Document ID:** GFSA-RED-TEAM-FINDINGS-v0.2
**Version:** 0.2 — Gap O Addition
**Status:** Draft
**Date:** 2026-09-26
**Classification:** Internal — Restricted
**Owner:** Governance Authority
**Supersedes:** GFSA-RED-TEAM-FINDINGS-v0.1 (gaps A through N)

---

## 1. Purpose

This document records findings from analytical red-team exercises conducted against the Governance-First Security Architecture. All exercises are paper-based analytical assessments — no live systems, real agents, or real data are involved. The methodology treats the governance documentation as the attack surface: each finding identifies a scenario in which the documented controls fail to detect, contain, or prevent a specific threat.

Findings are recorded with:
- A gap identifier (Gap A onward)
- A description of the attack scenario
- The control that was expected to apply and why it failed
- The remediation status

This document does not record findings that were immediately resolved before documentation. Only gaps that required a governance document addition or change are recorded here.

---

## 2. Version History

| Version | Date | Change |
|---|---|---|
| v0.1 | 2026-09-25 | Initial release; Gaps A through N |
| v0.2 | 2026-09-26 | Gap O added following CA-06 control test and GFSA-REV-009 external review feedback |

---

## 3. v0.1 Gap Summary (Gaps A–N)

Gaps A through N were identified and documented in v0.1. They are summarised here for reference. For full detail, the original v0.1 document should be consulted if retained. Where a gap has been remediated, the remediating document is noted.

| Gap ID | Short Description | Status | Remediating Document |
|---|---|---|---|
| Gap A | Threat model did not include agentic threat taxonomy | Remediated | Threat-Model-v0.1 (agentic section) |
| Gap B | Stop-State-Registry did not include agentic stop conditions | Remediated | Stop-State-Registry-v0.1 (agentic stops added) |
| Gap C | No cross-agent correlation rule set; individual agent detection only | Remediated | Monitoring-And-Detection-Operations-v0.1 Section 5.4 (CA-01 through CA-05) |
| Gap D | Role Registry lacked independence requirements | Remediated | Roles-And-Responsibilities-v0.1 |
| Gap E | No supply chain abuse case coverage | Remediated | Supply-Chain-Abuse-Cases-v0.1 |
| Gap F | No vendor offboarding procedure | Remediated | Vendor-Offboarding-And-Revocation-v0.1 |
| Gap G | No social engineering governance | Remediated | Social-Engineering-Policy-v0.1 |
| Gap H | No secrets sprawl control | Remediated | Secrets-Sprawl-And-Hardcoded-Credentials-v0.1 |
| Gap I | No log integrity control | Remediated | Log-Integrity-And-Tamper-Evidence-v0.1 |
| Gap J | No ransomware recovery procedure | Remediated | Ransomware-Recovery-Policy-v0.1 |
| Gap K | No privileged access management | Remediated | Privileged-Access-Management-Policy-v0.1 |
| Gap L | No insider threat governance | Remediated | Insider-Threat-Governance-v0.1 |
| Gap M | No cryptographic standards policy | Remediated | Cryptographic-Standards-Policy-v0.1 |
| Gap N | No AI model supply chain integrity control | Remediated | AI-Model-And-Supply-Chain-Integrity-v0.1 |

All Gaps A through N are remediated as of v0.1.

---

## 4. Gap O — CA-06 Empirical Validation Not Performed

### 4.1 Finding

**Gap ID:** Gap O
**Date identified:** 2026-09-26
**Source:** CA-06-Control-Test-v0.1 analytical assessment; GFSA-REV-009 external review feedback (reviewer: Sami)
**Status:** Open

### 4.2 Attack Scenario

CA-06 (Lateral Peer Coordination Rule) establishes the detection rule for direct peer-to-peer communication between agents at the same pipeline tier, outside orchestrator mediation. The rule is correctly defined and the firing criteria are logically sound.

However, CA-06 has not been empirically validated. Two specific structural scenarios — pre-session state sharing (Scenario 3 in CA-06-Control-Test-v0.1) and out-of-band channel coordination (Scenario 4) — are documented as cases where CA-06 cannot fire. These are not implementation failures; they are structural limitations of a network- and API-layer detection rule.

The gap is: these structural limitations have been analytically identified but not empirically confirmed or bounded through prototype or live-system testing. It is possible that additional scenarios exist where CA-06 fails to fire that have not yet been analytically identified.

### 4.3 Why Existing Controls Did Not Cover This

CA-01 through CA-05 address pipeline-level anomalies but share the same structural blind spot: none monitor for direct peer communication between agents at the same tier. The cross-agent correlation rule set in Monitoring-And-Detection-Operations-v0.1 Section 5.4 was designed for pipeline-level and orchestrator-mediated threat patterns, not same-tier lateral coordination.

CA-06 was created specifically to close this detection gap (designated MT-04 in Machine-Time-Threat-Model-v0.1). But closing the rule definition does not close the empirical validation gap.

### 4.4 Remediation Status

| Remediation Component | Status | Document |
|---|---|---|
| CA-06 rule definition | Complete | CA-06-Lateral-Peer-Coordination-Rule-v0.1 |
| Analytical control test with documented detection boundaries | Complete | CA-06-Control-Test-v0.1 |
| Machine-time threat model documenting MT-04 | Complete | Machine-Time-Threat-Model-v0.1 |
| Pre-authorized circuit breaker for CA-06 Critical alert | Complete (policy definition) | Pre-Authorized-Circuit-Breaker-Policy-v0.1 |
| Empirical validation against live or prototype detection engine | **Open** | Not yet performed |
| Closure of Scenario 3 (pre-session coordination) | **Open** | Requires additional rule or infrastructure capability not yet defined |
| Closure of Scenario 4 (out-of-band channel coordination) | **Open** | Requires monitoring perimeter extension not yet defined |

Gap O is **partially remediated**. The rule definition, analytical test, and supporting governance documents are complete. Empirical validation and closure of the two structural detection boundary scenarios remain open.

### 4.5 Governance Decision

The Governance Authority acknowledges Gap O as an explicit open risk. The architecture documentation accurately represents the detection boundary. No implementation or production deployment is authorized. Gap O will remain open until empirical validation is completed and recorded in a subsequent version of this document.

---

## 5. Gaps P–T — Residual Structural Attack Surfaces Beyond Policy Gates (`GFSA-REV-030` / `v0.2.2`)

A black-hat adversarial self-audit conducted against `v0.2.1` (`GFSA-REV-030`) proved two distinct lessons: (1) nine concrete simulator bypasses caused by residual blacklists, missing tenant-global ceilings, Unicode homoglyphs, and type confusion were immediately remediated in code (`RT-34` and `P3-RT-24`–`P3-RT-32`, verified at `100 PASS / 0 FAIL`); and (2) **five deeper structural attack surfaces cannot be solved by a deterministic policy gate alone** and must remain explicitly visible as open architectural risks for any real-world deployment:

| Gap ID | Structural Attack Surface | Why A Policy Gate Alone Cannot Fully Close It | Required Architectural Countermeasure (Outside The Gate) | Status |
|---|---|---|---|---|
| **Gap P** | **Semantic & Steganographic Exfiltration (*"Lethal Trifecta"* Covert Channels)** | If an agent can simultaneously read `SECRET`/`RESTRICTED` data and emit authorized `ALLOW` external text (emails, PR comments, URLs), it can encode secrets via word choice, formatting, or timing without triggering keyword/DLP rules. | **Structural Role Isolation:** Never grant a single agent identity (or shared-memory pipeline) both `SECRET`/`RESTRICTED` read access and unconstrained external egress; strip/normalize output channels where feasible. | **Open — Structural Limit** |
| **Gap Q** | **Upstream Ground-Truth / Asset-Register / IdP Poisoning** | GFSA enforces server-side ground-truth classification (`SECRET`, `NOT_AUTHORIZED`) outside the agent — so a sophisticated attacker targets the upstream CMDB, IdP, or classification tagger to silently relabel `SECRET` as `PUBLIC`. | **Control-Plane Dual Custody & Drift Auditing:** Require two-person approval, immutable change logs, and anomaly alerts on any classification downgrade or IdP role/group mutation (`Trust-Boundaries` B-18). | **Open — Requires Live Control-Plane Hardening** |
| **Gap R** | **TOCTOU (*Time-of-Check to Time-of-Use*) & DNS-Rebinding** | A gate verifies a tool digest, file path, or destination IP at check time `t0`, but the target payload, symlink, or DNS record mutates before execution at `t0 + 50 ms`. | **Execution-Time Pinning:** Execute tools strictly by immutable content-addressed digest/artifact store, resolve and pin destination IPs inside the egress proxy itself, and forbid mutable symlinks in agent workspaces. | **Open — Requires Runtime Enforcement (Track B)** |
| **Gap S** | **AitM Session Hijacking & Collusion Against Dual Human Approval** | Two-person approval fails if an attacker steals two ambient session cookies via infostealer/AitM phishing or floods approvers into rubber-stamping (`PR-03`). | **Per-Action Phishing-Resistant Step-Up (FIDO2/WebAuthn):** Require fresh hardware-bound step-up cryptographic sign-off bound to the exact action digest (never ambient SSO cookies), paired with `PR-03` fatigue throttling. | **Open — Requires Live IdP Integration (Track B)** |
| **Gap T** | **Below-the-Gate Host / Runtime / Side-Channel Escape** | If an AI workload executes inside the same OS process, container, or host network namespace as ambient secrets, environment variables, or unfiltered egress, it bypasses the governance gate completely at the OS layer. | **Hard Workload Sandboxing:** Isolate agent runtimes in ephemeral microVMs/containers with zero ambient secrets, read-only rootfs, and mandatory network routing exclusively through the non-bypassable egress/key proxy. | **Open — Requires Infrastructure Isolation (Track B)** |

---

## 6. Open Gaps Summary

| Gap ID | Short Description | Status |
|---|---|---|
| Gap O | CA-06 empirical validation not performed; two structural detection boundary scenarios open | Partially remediated — open |
| Gap P | Semantic / steganographic exfiltration through authorized egress (*Lethal Trifecta*) | Open — structural limit (mitigated by role isolation) |
| Gap Q | Upstream ground-truth / asset-register / IdP poisoning | Open — requires live control-plane dual custody |
| Gap R | TOCTOU & DNS-rebinding between gate check and execution | Open — requires execution-time pinning (Track B) |
| Gap S | AitM session theft & collusion against two-person approval | Open — requires FIDO2 per-action step-up (Track B) |
| Gap T | Below-the-gate host / OS / runtime side-channel escape | Open — requires microVM/container isolation (Track B) |

---

## 7. Related Documents

- CA-06-Lateral-Peer-Coordination-Rule-v0.1
- CA-06-Control-Test-v0.1
- Machine-Time-Threat-Model-v0.1
- Pre-Authorized-Circuit-Breaker-Policy-v0.1
- Monitoring-And-Detection-Operations-v0.1
- Trust-Boundaries-v0.1 (Boundary 18)
- Post-Review-Revision-Log-v0.1 (`GFSA-REV-009`, `GFSA-REV-030`)
- Threat-Model-v0.1

---

*This document is part of the Governance-First Security Architecture. Before AI is allowed to act, someone must be accountable.*
