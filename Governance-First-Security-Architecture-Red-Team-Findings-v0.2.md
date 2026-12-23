# Governance-First Security Architecture
## Red Team Findings
**Document ID:** GFSA-RED-TEAM-FINDINGS-v0.2
**Version:** 0.2.2 (rev. GFSA-REV-034)
**Status:** Draft
**Date:** 2026-12-23
**Classification:** Internal — Restricted
**Owner:** Governance Authority
**Supersedes:** GFSA-RED-TEAM-FINDINGS-v0.1 (Gaps A through I)

---

## 1. Purpose

This document records findings from red-team exercises conducted against the Governance-First Security Architecture. Exercises combine paper-based analytical assessments and bounded offline synthetic simulator stress tests (`NO_NETWORK`, `SYNTHETIC_ONLY`) — no live systems, real agents, or real data are involved. The methodology treats both the governance documentation and its deterministic offline policy logic as the attack surface: each finding identifies a scenario in which documented controls or policy gates fail to detect, contain, or prevent a specific threat.

Findings are recorded with:
- A gap identifier (Gap A onward)
- A description of the attack scenario
- The control that was expected to apply and why it failed
- The remediation status

This document does not record findings that were immediately resolved before documentation. Only gaps that required a governance document addition, code hardening, or explicit residual-risk disclosure are recorded here.

---

## 2. Version History

| Version | Date | Change |
|---|---|---|
| v0.1 | 2026-09-25 | Initial release; paper-based Scenarios 1–4 (`Gaps A` through `I`) |
| v0.2 | 2026-09-26 | Round-2 analytical gaps (`Gaps J` through `N`) and `Gap O` (CA-06 empirical validation) added following `GFSA-REV-009` external review feedback |
| v0.2.2 | 2026-12-22 | Black-hat adversarial stress test (`GFSA-REV-030`): 9 simulator bypasses closed (`100 PASS / 0 FAIL`) and 5 residual structural attack surfaces (`Gaps P` through `T`) documented |
| v0.2.2 (rev. `GFSA-REV-033`) | 2026-12-23 | Restored exact `Gaps A–I` (`v0.1`) and `Gaps J–N` (`v0.2`) lineage in Section 3 (flagging `Gap K` as honestly open), added `Gap U` (semantic steering within permitted Tier A actions), and linked `Gaps P–U` to EU AI Act Art. 27 FRIA residual-risk analysis |
| v0.2.2 (rev. `GFSA-REV-034`) | 2026-12-23 | Closed `Gap K` in `Monitoring-And-Detection-Operations-v0.1` Sec. 5.4 (`CA-03` thresholds isolated into `Restricted` Tier 2 non-agent-readable config); all 14 analytical gaps (`Gaps A–N`) now remediated, leaving only empirical/structural open limits (`Gap O` and `Gaps P–U`) |

---

## 3. Consolidated Prior Gap Summary (Gaps A–N)

Gaps A through I were identified in `GFSA-RED-TEAM-FINDINGS-v0.1` (paper-based Scenarios 1–4), and Gaps J through N were identified in the round-2 `v0.2` analytical assessment. They are summarised here for reference against their authoritative remediation documents. *(Note: an earlier `v0.2` revision inadvertently substituted a generic topic list in this table; `GFSA-REV-033` restores exact lineage to `v0.1` and the remediating policy documents.)*

| Gap ID | Source | Short Description | Status | Remediating Document |
|---|---|---|---|---|
| Gap A | v0.1 | Missing explicit `Untrusted Zone` boundary for fetched external content | Remediated | `System-Prompt-Governance-Layer-v0.1` (Sec. 6) |
| Gap B | v0.1 | Missing minimum supervised observation period after model update | Remediated | `Agent-Baseline-Profile-v0.1` (Sec. 5) |
| Gap C | v0.1 | No cross-agent anomaly correlation for sub-threshold pipeline deviations | Remediated | `Monitoring-And-Detection-Operations-v0.1` (Sec. 5.4, `CA-01`–`CA-05`) |
| Gap D | v0.1 | Missing hard maximum lifetime for inter-agent tokens (token replay window) | Remediated | `Identity-And-Credential-Governance-v0.1` (15-min TTL & session binding) |
| Gap E | v0.1 | Missing explicit prohibition on logging authentication tokens in cleartext | Remediated | `Log-Integrity-And-Tamper-Evidence-v0.1` |
| Gap F | v0.1 | Raw gateway and agent audit logs not classified as privileged access | Remediated | `Privileged-Access-Management-Policy-v0.1` (Tier 2 JIT access) |
| Gap G | v0.1 | Continuous revalidation covered agent identity but not persistent memory integrity | Remediated | `Continuous-Validation-Policy-v0.1` |
| Gap H | v0.1 | Persistent memory lacked source provenance stamping & low-authority write boundary | Remediated | `Agentic-Operational-Boundary-v0.1` (Sec. 8) |
| Gap I | v0.1 | Point-in-time anomaly detection lacked longitudinal drift trend analysis | Remediated | `Agent-Baseline-Profile-v0.1` (Sec. 6, rolling 30-day window) |
| Gap J | v0.2 | Implicit/contextual prompt injection without imperative phrasing lacked explicit control | Remediated | `System-Prompt-Governance-Layer-v0.1` (Sec. 6 & Sec. 10) |
| Gap K | v0.2 | `CA-03` pipeline anomaly thresholds referenced in Operational Mandate rather than `Restricted` non-agent-readable config | Remediated (`GFSA-REV-034`) | `Monitoring-And-Detection-Operations-v0.1` (Sec. 5.4 — `Restricted` Tier 2 config, non-agent-readable) |
| Gap L | v0.2 | Operational Mandates lacked explicit minimum specificity requirement banning vague mandates ("general tasks") | Remediated (`GFSA-REV-033`) | `Agentic-Operational-Boundary-v0.1` (Sec. 5) |
| Gap M | v0.2 | Passive observation could miss trigger-based dormant model behaviour | Remediated | `Agent-Baseline-Profile-v0.1` (Sec. 5, mandatory adversarial stimulation) |
| Gap N | v0.2 | Rolling 30-day window lacked cumulative drift comparison against static approved baseline | Remediated | `Agent-Baseline-Profile-v0.1` (Sec. 6, cumulative drift metric) |

All fourteen prior analytical gaps (`v0.1` Gaps A–I and `v0.2` Gaps J–N) are remediated in documentation; the only open entries in this register are the empirical and structural limits documented in `Gap O` and `Gaps P–U`.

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

## 5. Gaps P–U — Residual Structural Attack Surfaces Beyond Policy Gates (`GFSA-REV-030` & `GFSA-REV-033`)

A black-hat adversarial self-audit conducted against `v0.2.1` (`GFSA-REV-030`), extended by cross-model governance review (`GFSA-REV-033`), established two distinct lessons: (1) nine concrete simulator bypasses caused by residual blacklists, missing tenant-global ceilings, Unicode homoglyphs, and type confusion were immediately remediated in code (`RT-34` and `P3-RT-24`–`P3-RT-32`, verified at `100 PASS / 0 FAIL`); and (2) **six deeper structural attack surfaces cannot be solved by a deterministic policy gate alone** and must remain explicitly visible as open architectural risks for any real-world deployment:

| Gap ID | Structural Attack Surface | Why A Policy Gate Alone Cannot Fully Close It | Required Architectural Countermeasure (Outside The Gate) | Status |
|---|---|---|---|---|
| **Gap P** | **Semantic & Steganographic Exfiltration (*"Lethal Trifecta"* Covert Channels)** | If an agent can simultaneously read `SECRET`/`RESTRICTED` data and emit authorized `ALLOW` external text (emails, PR comments, URLs), it can encode secrets via word choice, formatting, or timing without triggering keyword/DLP rules. | **Structural Role Isolation:** Never grant a single agent identity (or shared-memory pipeline) both `SECRET`/`RESTRICTED` read access and unconstrained external egress; strip/normalize output channels where feasible. | **Open — Structural Limit** |
| **Gap Q** | **Upstream Ground-Truth / Asset-Register / IdP Poisoning** | GFSA enforces server-side ground-truth classification (`SECRET`, `NOT_AUTHORIZED`) outside the agent — so a sophisticated attacker targets the upstream CMDB, IdP, or classification tagger to silently relabel `SECRET` as `PUBLIC`. | **Control-Plane Dual Custody & Drift Auditing:** Require two-person approval, immutable change logs, and anomaly alerts on any classification downgrade or IdP role/group mutation (`Trust-Boundaries` B-18). | **Open — Requires Live Control-Plane Hardening** |
| **Gap R** | **TOCTOU (*Time-of-Check to Time-of-Use*) & DNS-Rebinding** | A gate verifies a tool digest, file path, or destination IP at check time `t0`, but the target payload, symlink, or DNS record mutates before execution at `t0 + 50 ms`. | **Execution-Time Pinning:** Execute tools strictly by immutable content-addressed digest/artifact store, resolve and pin destination IPs inside the egress proxy itself, and forbid mutable symlinks in agent workspaces. | **Open — Requires Runtime Enforcement (Track B)** |
| **Gap S** | **AitM Session Hijacking & Collusion Against Dual Human Approval** | Two-person approval fails if an attacker steals two ambient session cookies via infostealer/AitM phishing or floods approvers into rubber-stamping (`PR-03`). | **Per-Action Phishing-Resistant Step-Up (FIDO2/WebAuthn):** Require fresh hardware-bound step-up cryptographic sign-off bound to the exact action digest (never ambient SSO cookies), paired with `PR-03` fatigue throttling. | **Open — Requires Live IdP Integration (Track B)** |
| **Gap T** | **Below-the-Gate Host / Runtime / Side-Channel Escape** | If an AI workload executes inside the same OS process, container, or host network namespace as ambient secrets, environment variables, or unfiltered egress, it bypasses the governance gate completely at the OS layer. | **Hard Workload Sandboxing:** Isolate agent runtimes in ephemeral microVMs/containers with zero ambient secrets, read-only rootfs, and mandatory network routing exclusively through the non-bypassable egress/key proxy. | **Open — Requires Infrastructure Isolation (Track B)** |
| **Gap U** | **Semantic Steering & Indirect Prompt Injection Within Permitted Tier A Actions** | An agent processing untrusted `PUBLIC` or `INTERNAL` external content (such as an applicant's PDF or incoming email) can be steered by embedded instructions to produce a misleading or biased output within an explicitly permitted `TIER_A_AUTONOMOUS` action (such as `DRAFT_RESPONSE` or `DOC_SUMMARY`), without triggering secret-egress rules (`Gap P`), upstream metadata poisoning (`Gap Q`), TOCTOU mutation (`Gap R`), or authority escalation. | **Schema-Constrained Outputs, UI Provenance & Anti-Automation-Bias:** Enforce strict schema-constrained outputs for Tier A actions where feasible, surface explicit untrusted-source provenance badges in the operator UI alongside anti-automation-bias controls (`EU AI Act Art. 14(4)(b)`), and prohibit unverified Tier A drafts from serving as authoritative inputs into downstream high-risk or `GDPR Art. 22` decisions. | **Open — Structural Limit (mitigated by UI provenance & anti-automation-bias controls)** |

**EU AI Act Article 27 FRIA Residual-Risk Bridge *(Draft-Stage Alignment Note)*:** For high-risk workflows within EU AI Act Art. 27 scope, `Gaps P–U` serve as direct technical input to the **post-mitigation residual-risk assessment** (Part 4 *Fundamental Rights Risks — Pre/Post Mitigation* and Part 7 *Overall Conclusion* of the European Commission / AI Office Draft FRIA Template; see `GDPR-EU-AI-Act-Alignment-v0.1` and `Assessment-Worksheet-v0.1`). A deployer adopting GFSA's 5 deterministic policy gates must explicitly assess and document how each applicable structural residual risk (`Gaps P–U`) is bounded outside the policy gate before production sign-off. *This mapping is preparatory alignment guidance only — not legal advice or compliance certification.*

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
| Gap U | Semantic steering / indirect prompt injection within permitted `TIER_A_AUTONOMOUS` actions | Open — structural limit (mitigated by UI provenance & anti-automation-bias controls) |

---

## 7. Related Documents

- CA-06-Lateral-Peer-Coordination-Rule-v0.1
- CA-06-Control-Test-v0.1
- Machine-Time-Threat-Model-v0.1
- Pre-Authorized-Circuit-Breaker-Policy-v0.1
- Monitoring-And-Detection-Operations-v0.1 (`Gap C`, `Gap K`)
- Agentic-Operational-Boundary-v0.1 (`Gap H`, `Gap L`, Point of No Return)
- System-Prompt-Governance-Layer-v0.1 (`Gap A`, `Gap J`, Untrusted Zone)
- Trust-Boundaries-v0.1 (Boundary 18)
- GDPR-EU-AI-Act-Alignment-v0.1 (Art. 27 FRIA Evidence Mapping & Residual Risk)
- Assessment-Worksheet-v0.1 (Pre-Deployment & Workshop Risk Assessment)
- Post-Review-Revision-Log-v0.1 (`GFSA-REV-009`, `GFSA-REV-030`, `GFSA-REV-033`, `GFSA-REV-034`)
- Threat-Model-v0.1

---

*This document is part of the Governance-First Security Architecture. Before AI is allowed to act, someone must be accountable.*
