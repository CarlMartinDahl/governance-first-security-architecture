# Governance-First Security Architecture Project

The Governance-First Security Architecture Project is a documentation-first architecture project (paired with a bounded offline synthetic simulator and OPA Rego reference) for controlling sensitive human- and AI-assisted decisions before technical capability is allowed to act.

The project asks a different first question:

```text
Not: What can the system do?

But: What is the system allowed to do,
under whose authority,
with what evidence,
in which mode,
with what egress boundary,
with whose accountability,
and when must it stop?
```

## Watch The 60-Second Concept Film

Need the core mental model before diving into the documents? Watch this 69-second visual overview showing why a deterministic boundary outside the AI matters against coordinated swarms, slow leaks, and disguised relays — and where rules alone reach their honest limits.

**English (01:09)**

https://github.com/user-attachments/assets/a9a90dc6-4ba1-4072-9b1e-9ca8db08e49f

<details>
<summary><strong>Svensk version (01:09) — Klicka för att visa spelaren</strong></summary>

https://github.com/user-attachments/assets/e3889fbc-32a4-46d1-aac9-8ac50584966c

</details>

*Illustrative conceptual overview of GFSA's pre-action decision boundary (`SYNTHETIC_ONLY` — not a live product, security guarantee, or compliance certification).*

## About This Project

This is an independent project by Martin Dahl.

It is also a practical example of how I approach an ambiguous security and AI-governance problem: establish authority, evidence, decision boundaries, stop conditions, accountability, and review before discussing implementation.

The repository is intentionally documentation-first. It is open for critical review and further development, but it is not an implementation repository and does not claim that the model is secure, compliant, certified, production-ready, or commercially validated.

The canonical project source is `https://github.com/CarlMartinDahl/governance-first-security-architecture`. Independent forks and derivatives are welcome. They should remain distinguishable from official project revisions and must follow the applicable attribution and license terms for material they use.

## Core Message — Functionality Before Nice Words

Most security and AI-governance documents fail the same test: they sound impressive while leaving real boundaries undefended. GFSA is built around **four plain rules**:

1. **A boundary is a boundary.** Neither an uninvited actor nor an uninvited action gets through merely because it sits inside the network or holds a static key. Positive identity and explicit mandate are required *before* action.
2. **A single person's "yes" is not enough to open a boundary.** Neither an AI's recommendation, a lone operator's override, nor pressure for speed may bypass a security, egress, or integrity gate.
3. **Stopping is a feature, not a failure.** When authority, evidence, or scope is unclear, the gate halts *before* violation rather than logging the damage afterward.
4. **Functionality and human protection before nice words.** This project makes no claims it cannot prove — its value lives only in the uninvited actions actually blocked and the named humans actually held accountable.

## How It Works In Practice — The 5 Deterministic Gates

You do not need to memorize all 82 architecture documents to understand or use GFSA. In operational practice, the entire core model reduces to **one deterministic policy gate built in plain code *outside* the AI** (an AI Gateway / Policy Engine — never an LLM policing itself). Every agentic or AI-assisted action must pass **five deterministic millisecond policy checks before execution**:

| Gate | Question Checked (Deterministically) | On Failure |
|---|---|---|
| **1. Identity, Mode & Untrusted Context** | Does the actor hold a verified identity and valid mandate for this exact runtime mode (`action_class` permitted in both lifecycle & operational mode), with fetched data and **compaction summaries / agent memory** kept strictly in `Untrusted Zone`? | `STOP_AUTHORITY_MISSING` / `STOP_MODE_BOUNDARY` / `STOP_UNKNOWN` (`BLOCK` / `REVIEW_REQUIRED`) |
| **2. Pinned Tool, Metadata & Hooks** | Is the tool / MCP server pinned to its approved digest/commit SHA with unchanged tool metadata, and are monitoring/policy hooks immutable outside coding-agent write scope? | `STOP_CAPABILITY_CHANGE` / `STOP_CAPABILITY_OVERRIDE` (`NEEDS_CAPABILITY_REVIEW` / `INCIDENT_RESPONSE`) |
| **3. Non-Bypassable Egress & Key Proxy** | Is egress enforced via **non-bypassable origin binding** (no direct-IP origin bypass or unapproved DNS tunneling), is the target allowlisted, and does proxy secret injection match `(kit digest + exact target domain + key scope)`? | `STOP_EGRESS_UNAUTHORIZED` / `STOP_SECRET_EXPORT` (`BLOCK`) |
| **4. Risk, Rolling Budget & Two-Person Authority** | Is the action low-risk, reversible (Tier A), and within the agent's **rolling multi-session cumulative budget** (`TR-09`)? If it widens capability, opens egress, or carries high risk, has a *separate* named approver signed off (with anti-approval-fatigue throttling on `PR-03`)? | `NEEDS_AUTHORITY` / `NEEDS_CAPABILITY_REVIEW` |
| **5. Fail-Closed Kill Switch, Anti-Pollution Audit & Verified De-Isolation** | Is the control plane healthy and attested (with an **out-of-band kill switch** and **M-of-N dual-custody Break-Glass**), are circuit breakers clear (requiring **dual verification + verified patch/reboot** before lifting Critical isolation), and is a rate-limited, privacy-minimised audit record written? | **Fail closed** (`BLOCK` / `LOCKDOWN` / `INCIDENT_RESPONSE`) |

*Pre-Deployment Regulatory Gate 0:* Before any high-risk or personal-data workflow is even admitted to runtime Gates 1–5, GFSA also enforces four canonical `BLOCK` legal/privacy stop states in [Stop-State-Registry-v0.1.md](Governance-First-Security-Architecture-Stop-State-Registry-v0.1.md) and [GDPR-EU-AI-Act-Alignment-v0.1.md](Governance-First-Security-Architecture-GDPR-EU-AI-Act-Alignment-v0.1.md): `STOP_PROHIBITED_AI_USE` (EU AI Act Art. 5), `STOP_DPIA_OR_FRIA_REQUIRED` (GDPR Art. 35 / EU AI Act Art. 27), `STOP_LAWFUL_BASIS_MISSING` (GDPR Arts. 6/9), and `STOP_UNAPPROVED_CROSS_BORDER_TRANSFER` (GDPR Chapter V).

Beyond the 5 per-action gates, GFSA defines **7 high-stakes architectural benchmarks** where real-world deployments typically fail: **Control Plane & Root-of-Trust integrity** (`Trust-Boundaries` Boundary 18), **M-of-N Break-Glass dual custody** (`Privileged-Access-Management` Sec. 9), **Multi-Tenant & RAG query-time ACL isolation** (`Data-Classification` Sec. 8.1), **Shadow AI discovery & egress controls** (`Data-Egress` Sec. 6.1), **≤ 60 s Token & Active-Session Revocation** (`Identity-And-Credential-Governance`), **Ground-Truth Classification outside the agent** (`Minimal-Viable-Governance-Kernel` K-003/K-006), and a **Hard Red Line for Irreversible Domains ("Point of No Return")** (`Agentic-Operational-Boundary` Sec. 4.1).

You can run the deterministic, **positive-allowlist fail-closed** rules offline right now across **100 synthetic test cases & multi-step scenarios** — **18 canonical workflow cases (`STC-001`–`STC-018`)**, **34 stateless Red-Team regression cases (`RT-01`–`RT-34`)**, plus **Phase 3 Track A stateful multi-step simulation across 7 engines (`16` canonical `P3-01`–`P3-16` + `32` stateful Red-Team `P3-RT-01`–`P3-RT-32`, incl. black-hat Sybil rotation, Unicode homoglyph, CI/build-file hijack, low-and-slow swarm pacing, and positive-allowlist Point-of-No-Return hardening; `0` adversarial `ALLOW` bypasses)** — via `python3 governance-simulator/run_simulator.py` (Python 3.10+ stdlib only, zero network & DNS blocked in-process). For live CISO/review workshops, run `python3 governance-simulator/tabletop_walkthrough.py`; for cloud/gateway policy engineers, see [gfsa_gate.rego](governance-simulator/policy_reference/gfsa_gate.rego); and for honest documentation of the **6 structural attack surfaces that no policy gate alone can close** (`Gaps P–U`: steganography, poisoned Ground Truth, TOCTOU, AitM approval hijacking, host escape, and semantic steering within permitted Tier A actions), see [Red-Team-Findings-v0.2.md](Governance-First-Security-Architecture-Red-Team-Findings-v0.2.md).

## Start Small — 5 Questions You Can Ask Tomorrow Morning

You do not need to deploy all 82 architecture documents to use GFSA today. Start with **one sensitive AI workflow**, a **2–3 hour run** of the [Assessment Worksheet](Governance-First-Security-Architecture-Assessment-Worksheet-v0.1.md) (including the 10-minute High-Stakes Red-Flag Check), and five plain diagnostic questions (detailed alongside plain answers to CISO, Legal/DPO, Engineer, and Executive objections in the [Workshop Offer](Governance-First-Security-Architecture-Governance-Decision-Assessment-Workshop-Offer-v0.1.md)):

1. If an employee or agent credential is compromised at 12:00:00, are all tokens and open streams guaranteed dead by 12:01:00?
2. Can our RAG search or shared cache technically leak Customer A's or HR's documents into another user's prompt?
3. Can a single superadmin or pressured executive silently disable our AI gates or audit logs without dual custody?
4. Do we know which unregistered AI tools or local agent frameworks staff paste sensitive data into today — and do they have a safe internal path?
5. Which irreversible actions (payments, deletions, IAM changes, binding decisions affecting people) can our AI agents technically execute right now?

## Current Status

| Area | Status |
| --- | --- |
| Repository | Documentation-first (with bounded Phase 1/2/3-Track-A offline synthetic simulator, OPA Rego reference, tabletop CLI & CI verification) |
| Documentation package | Frozen for external review (`v0.2.2`) |
| External feedback | Received and logged (`GFSA-REV-001`–`GFSA-REV-035`) |
| Targeted external review | PDG-028 boundary review completed (`GFSA-REV-012`); broader external review (legal/DPO, CISO) remains open |
| Commercial validation | Workshop and assessment discovery only |
| Prototype implementation | Phase 1, Phase 2 & Phase 3 Track A complete & black-hat hardened (7 offline stateful engines + OPA Rego reference + tabletop CLI, **`100/100 PASS`**: 18+34 stateless + 16+32 stateful, 0 bypasses; structural limits documented in `Gaps P–U`); **Phase 3 Track B (live/networked integrations) not authorized** |
| Production use | Not authorized |

## Model At A Glance

```mermaid
flowchart LR
    A["Authority"] --> D["Governed decision"]
    E["Evidence"] --> D
    M["Mode and risk"] --> D
    X["Egress boundary"] --> D
    C["Capability boundary"] --> D
    H["Human and AI roles"] --> D
    D --> AL["Allow"]
    D --> RV["Review or escalate"]
    D --> BL["Block or stop"]
    D --> IN["Incident or lockdown"]
    AL --> AU["Audit and accountability"]
    RV --> AU
    BL --> AU
    IN --> AU
```

The model treats a stop state as a valid governance outcome, not a system failure.

Its recurring control pattern is:

```text
Authority + evidence + mode + risk + egress + accountability
before governed action.
```

## How The Repository Is Organized (3 Layers)

Rather than asking teams to replace existing security programs, the package separates cleanly into three layers (detailed in [Framework Delta And Scope Map](Governance-First-Security-Architecture-Framework-Delta-And-Scope-Map-v0.1.md)):

- **Layer 1 — Core AI Decision-Governance Overlay (~15 documents — Start Here):** Pre-action decision kernel, typed fail-closed stop states, agentic authority tiers, machine-time circuit breakers, capability-change gates, human/AI accountability, and the runnable 2-hour [Assessment Worksheet](Governance-First-Security-Architecture-Assessment-Worksheet-v0.1.md).
- **Layer 2 — European Regulatory Value Floor:** Grounded hooks aligned to **GDPR**, **EU AI Act** (`Regulation (EU) 2024/1689` as amended by `Regulation (EU) 2026/1744` & `EN 18286:2026`), **NIS2** (incl. Swedish *Cybersäkerhetslagen (2025:1506)*), **DORA**, and **Cyber Resilience Act (CRA)** — used as a design checklist, never as a compliance claim.
- **Layer 3 — Optional Enterprise Baseline Templates & Exploratory Research:** Standard InfoSec policy templates (retain your own audited ISO 27001 / NIST CSF policies where present) plus clearly labeled non-operational exploratory hypotheses. See [DOCUMENT-INDEX.md](DOCUMENT-INDEX.md) for the complete index.

## Practical Use Boundary

This repository is review and thinking material, not deployable software.

| Appropriate use | Current boundary |
| --- | --- |
| Challenge an AI, security, or governance design | Supported as a critical review lens |
| Run a decision assessment for one sensitive AI-assisted workflow | Intended commercial-discovery use through the bounded workshop offer |
| Reuse concepts such as stop states, role boundaries, decision matrices, or egress classes | Permitted under CC BY-SA 4.0 with attribution and share-alike obligations where applicable |
| Deploy the documentation as a live control plane | Not supported or authorized |
| Claim security, GDPR compliance, EU AI Act compliance, certification, or production readiness | Prohibited by the project claim boundary |
| Build a prototype or operational system from the package | Requires a new documented owner decision; Phase 1, Phase 2, and Phase 3 Track A (offline synthetic) are accepted, while Phase 3 Track B (live/networked integrations) is not authorized |

The primary review audience includes CISOs, AI-governance leads, legal and risk functions, security reviewers, and enterprise architects who need to explain decision authority, required evidence, stop conditions, egress limits, and accountability.

## Reading Paths

### Executive Path

1. [Executive Overview](Governance-First-Security-Architecture-Executive-Overview-v0.1.md)
2. [Framework Delta And Scope Map](Governance-First-Security-Architecture-Framework-Delta-And-Scope-Map-v0.1.md)
3. [Technical Review Brief](Governance-First-Security-Architecture-Technical-Review-Brief-v0.1.md)
4. [External Review Checklist](Governance-First-Security-Architecture-External-Review-Checklist-v0.1.md)

### Security Practitioner Path

1. [Threat Model](Governance-First-Security-Architecture-Threat-Model-v0.1.md)
2. [Risk And Action Taxonomy](Governance-First-Security-Architecture-Risk-And-Action-Taxonomy-v0.1.md)
3. [Trust Boundaries](Governance-First-Security-Architecture-Trust-Boundaries-v0.1.md)
4. [Abuse Case Library](Governance-First-Security-Architecture-Abuse-Case-Library-v0.1.md)
5. [Lateral Movement Containment Policy](Governance-First-Security-Architecture-Lateral-Movement-Containment-v0.1.md)
6. [Data Egress And Exfiltration Prevention](Governance-First-Security-Architecture-Data-Egress-And-Exfiltration-Prevention-v0.1.md)
7. [Network Segmentation Architecture](Governance-First-Security-Architecture-Network-Segmentation-Architecture-v0.1.md)
8. [Log Integrity And Tamper-Evidence Policy](Governance-First-Security-Architecture-Log-Integrity-And-Tamper-Evidence-v0.1.md)
9. [Security Reviewer Bundle](Security-Reviewer-Bundle-v0.1.md)

### Technical Path

1. [Minimal Viable Governance Kernel](Governance-First-Security-Architecture-Minimal-Viable-Governance-Kernel-v0.1.md)
2. [Mode Model Normalization](Governance-First-Security-Architecture-Mode-Model-Normalization-v0.1.md)
3. [Stop-State Registry](Governance-First-Security-Architecture-Stop-State-Registry-v0.1.md)
4. [Decision-State Matrix](Governance-First-Security-Architecture-Decision-State-Matrix-v0.1.md)
5. [Threat Model](Governance-First-Security-Architecture-Threat-Model-v0.1.md)

### AI Governance Path

1. [AI-Human Governance](Governance-First-Security-Architecture-AI-Human-Governance-v0.1.md)
2. [Agentic Operational Boundary](Governance-First-Security-Architecture-Agentic-Operational-Boundary-v0.1.md)
3. [AI Model And Supply Chain Integrity](Governance-First-Security-Architecture-AI-Model-And-Supply-Chain-Integrity-v0.1.md)
4. [Evidence And Source Policy](Governance-First-Security-Architecture-Evidence-And-Source-Policy-v0.1.md)
5. [Audit And Accountability](Governance-First-Security-Architecture-Audit-And-Accountability-v0.1.md)
6. [GDPR And EU AI Act Alignment](Governance-First-Security-Architecture-GDPR-EU-AI-Act-Alignment-v0.1.md)

### Prototype Review Path

1. [Prototype Boundary Definition](Governance-First-Security-Architecture-Prototype-Boundary-Definition-v0.1.md)
2. [Prototype Design Readiness Checklist](Governance-First-Security-Architecture-Prototype-Design-Readiness-Checklist-v0.1.md)
3. [Prototype Design Sketch](Governance-First-Security-Architecture-Prototype-Design-Sketch-v0.1.md)
4. [PDG-028 Review Package](Governance-First-Security-Architecture-PDG-028-Review-Package-v0.1.md)

### Commercial Discovery Path

1. [Governance Decision Assessment Workshop Offer](Governance-First-Security-Architecture-Governance-Decision-Assessment-Workshop-Offer-v0.1.md)
2. [Governance Decision Assessment Worksheet](Governance-First-Security-Architecture-Assessment-Worksheet-v0.1.md)
3. [Post-Review Revision Log](Governance-First-Security-Architecture-Post-Review-Revision-Log-v0.1.md)

The complete package is organized in [DOCUMENT-INDEX.md](DOCUMENT-INDEX.md).

## Current Safe Path

```text
1. Keep major model expansion frozen.
2. Invite critical external review.
3. Record feedback and blockers.
4. Test 2-3 tightly scoped paid assessments.
5. Do not build software unless review and evidence justify reopening the gate.
```

## Known Review Questions

- Does the model add enough value beyond existing security and governance frameworks?
- Is the governance kernel actually minimal?
- Are the stop-state names and older blocked-outcome names mapped clearly enough?
- Are the decision matrix and role model practical, or still too broad?
- What should be removed before any prototype discussion?
- Can the workshop create useful paid outcomes without software?

Open questions are review inputs. They are not implementation instructions.

## Contributing

Critical review, scope reduction, terminology corrections, missing risks, stronger claim boundaries, and source improvements are welcome.

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before opening an issue or pull request. Do not submit secrets, personal data, private reviewer material, real incidents, or implementation code.

Repository authority, derivative-work attribution, and official-project identity are defined in [GOVERNANCE.md](GOVERNANCE.md), [ATTRIBUTION.md](ATTRIBUTION.md), and [PROJECT-IDENTITY.md](PROJECT-IDENTITY.md).

## License

Except where otherwise noted, this documentation is licensed under [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/).

Requested attribution: `Governance-First Security Architecture Project by Martin Dahl`.

The complete standard legal code is in [LICENSE](LICENSE). Project attribution, scope notes, third-party exclusions, and claim boundaries are in [NOTICE.md](NOTICE.md) and [ATTRIBUTION.md](ATTRIBUTION.md).

The repository includes the owner-approved, synthetic-only Governance Decision Simulator under [governance-simulator/](governance-simulator/), accepted through the PDG-028, Phase 1/2, and Phase 3 Track A governance decisions (Phase 3 Track B live/networked integrations remain unauthorized). No further code is accepted without a new review-gate decision. If additional software is later authorized, original project code is intended to use [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/); that license is not active and does not authorize implementation now.

## Originator And Canonical Maintainer

Martin Dahl

This repository is part concept package, part working portfolio: it shows the questions I ask, the boundaries I set, and how I turn uncertain ideas into material that can be challenged. Contributions are welcome, while official project revisions remain traceable to the canonical repository and its governance process.
