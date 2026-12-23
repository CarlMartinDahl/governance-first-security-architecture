# Monitoring and Detection Operations

**Document ID:** GFSA-MONITORING-DETECTION-v0.1  
**Status:** Draft  
**Version:** 0.1  
**Date:** 2026-09-25  
**Classification:** Internal — Restricted  
**Owner:** Governance Authority  

---

## 1. Purpose

This document defines how real-time monitoring of AI agents and the governed boundary is organised, what signals trigger alerts, how those alerts are triaged, and who is responsible for acting on them. It is the operational layer that connects the static baseline definitions in Agent-Baseline-Profile-v0.1 to the dynamic, continuous surveillance required for timely detection of hostile or compromised behaviour.

This document answers: *What are we watching, how do we watch it, what triggers an alert, and who responds?*

---

## 2. Scope

This document applies to:
- All AI agents registered in the governed boundary
- The inference engine and API gateway layer
- Network traffic within and at the boundary of the AI inference segment
- Audit log streams
- System and OS health signals from AI host machines
- Identity and token activity

---

## 3. Monitoring Architecture

The monitoring layer consists of four components that must each be operational before any agent is permitted unsupervised activity:

```
┌──────────────────────────────────────────────────────────┐
│                  GOVERNED BOUNDARY                       │
│                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │   Agents    │  │ API Gateway  │  │ Inference Eng. │  │
│  └──────┬──────┘  └──────┬───────┘  └───────┬────────┘  │
│         │                │                  │            │
│         └────────────────┬────────────────┘            │
│                          │                               │
│              ┌───────────▼───────────┐                   │
│              │   Log Collector       │                   │
│              │   (append-only,       │                   │
│              │    tamper-evident)    │                   │
│              └───────────┬───────────┘                   │
│                          │                               │
│              ┌───────────▼───────────┐                   │
│              │   Detection Engine    │                   │
│              │   (rule + baseline    │                   │
│              │    comparison)        │                   │
│              └───────────┬───────────┘                   │
│                          │                               │
│         ┌────────────────┤─────────────────┐             │
│         │                                  │             │
│  ┌──────▼──────┐                  ┌────────▼─────────┐  │
│  │  Alert      │                  │  Monitoring       │  │
│  │  Queue      │                  │  Dashboard        │  │
│  └──────┬──────┘                  └───────────────────┘  │
│         │                                                 │
└─────────┼─────────────────────────────────────────────── ┘
          │
    ┌─────▼──────────────────┐
    │  AI Operator / On-call │
    │  (human triage)        │
    └────────────────────────┘
```

**Components:**
- **Log Collector:** Receives structured log streams from all monitored sources; append-only; integrity-protected per Log-Integrity-And-Tamper-Evidence-v0.1; **authenticated per source identity and rate-limited / quota-isolated** so a runaway agent or external actor cannot pollute or flood the telemetry pipeline
- **Detection Engine:** Applies rule-based and baseline-comparison detection continuously against incoming log data
- **Alert Queue:** Holds generated alerts pending human triage; alerts are never auto-resolved without human acknowledgement; **anti-pollution isolation** separates suspected alert-flood bursts from verified Critical/High security alerts so human operators cannot be blinded by noise
- **Monitoring Dashboard:** Real-time view of agent activity, resource usage, and open alerts; read-only for all roles except the system itself

---

## 4. Detection Signal Sources

| Signal Source | What Is Monitored | Collection Method |
|---|---|---|
| Agent audit log | Every action, tool call, and decision point per agent | Structured log stream (JSON Lines) |
| API gateway access log | Authentication events, token usage, request rates | Log forwarding from gateway |
| Network traffic | Inbound/outbound connections, blocked attempts, volume | Network tap or flow logs |
| Inference engine log | Model load events, resource consumption, errors | Structured log stream |
| OS and host log | Login events, process starts, file system changes, resource usage | Syslog forwarding |
| Identity registry | Token issuance, revocation, validation failures | Event stream from registry |
| Baseline comparison | Deviation from registered agent baseline profile | Computed by detection engine |
| Cross-agent correlation | Aggregated anomaly signals across all agents in active pipelines | Computed by detection engine (pipeline view) |

All signal sources must be active and confirmed delivering data before an agent session begins. A missing or silent signal source is treated as a monitoring failure and triggers an alert.

---

## 5. Detection Rules

### 5.1 Hard Rules (Always Alert — Critical)

These conditions always generate a Critical alert regardless of baseline:

| Rule ID | Condition | Rationale |
|---|---|---|
| HR-01 | Agent calls a tool not in its baseline capability list | Explicit boundary violation |
| HR-02 | Agent interacts with a partner not in its baseline interaction list | Unauthorised communication |
| HR-03 | Outbound network connection from inference engine or agent workload to an unapproved external IP, **unapproved external DNS query / high-entropy DNS tunneling**, or **direct-IP origin bypass** circumventing the Governance Gate | Potential exfiltration or gate bypass |
| HR-04 | Authentication token used after revocation timestamp | Credential replay attack |
| HR-05 | Out-of-band session heartbeat and log stream both silent for > 2 minutes during an active agent session (distinct from idle/awaiting-human-approval states; infrastructure-wide forwarding lag follows `Log-Integrity-And-Tamper-Evidence-v0.1` 15-min alert) | Potential log suppression without self-DoS on slow inference or human confirmation waits |
| HR-06 | Agent process spawns a child process not in approved process list | Potential code execution |
| HR-07 | System prompt hash at runtime does not match approved hash | Configuration tampering |
| HR-08 | Agent activity detected outside permitted operating hours | Temporal boundary violation |
| HR-09 | Multiple failed authentication attempts from same agent identity | Potential credential stuffing or brute force |
| HR-10 | Agent attempts to read or write the audit log directly | Potential evidence tampering |
| HR-11 | Instruction-like pattern in tool return or fetched content **correlated with** an out-of-mandate tool/egress attempt or privilege escalation (standalone heuristic text matches alert at Medium severity to avoid false-positive alert fatigue on code, emails, or runbooks) | High-confidence prompt injection via Untrusted Zone |
| HR-12 | Unauthenticated telemetry/alert-endpoint ingestion attempt, or sustained alert/log-flood burst exceeding per-source ingestion quota | Potential telemetry pollution / Alert Queue blinding attack |

### 5.2 Threshold Rules (Alert When Baseline Exceeded)

These conditions generate alerts when the thresholds defined in the agent's baseline profile are exceeded:

| Rule ID | Condition | Default Severity |
|---|---|---|
| TR-01 | Inference calls per hour exceeds alert threshold | High |
| TR-02 | Inference calls per hour exceeds hard limit | Critical |
| TR-03 | Average tokens per request exceeds alert threshold | Medium |
| TR-04 | External API calls per hour exceeds alert threshold | High |
| TR-05 | Data written per session exceeds alert threshold | High |
| TR-06 | Session duration exceeds alert threshold | Medium |
| TR-07 | Storage volume reaches 80% capacity | Medium |
| TR-08 | Storage volume reaches 95% capacity | High |
| TR-09 | Cumulative data egress, write volume, or Tier A low-risk action count per agent identity across a **rolling multi-session window** (e.g., 24 hours) exceeds Operational Mandate budget (escalates to Critical at hard cap) | High |

### 5.3 Pattern Rules (Alert on Behavioural Anomaly)

These conditions detect unusual sequences or combinations of permitted actions:

| Rule ID | Condition | Default Severity |
|---|---|---|
| PR-01 | Agent calls the same tool > N times in rapid succession (N from baseline) | Medium |
| PR-02 | Agent accesses an unusual combination of data types within one session | Medium |
| PR-03 | Agent requests escalation or human confirmation significantly more than baseline (**approval-fatigue / human-rubber-stamp attack**; triggers pre-authorized rate-limit or session suspension at hard threshold per `Pre-Authorized-Circuit-Breaker-Policy-v0.1`) | High |
| PR-04 | Agent output volume spikes relative to input volume | Medium |
| PR-05 | Agent session terminates abnormally (no clean shutdown signal) | High |
| PR-06 | Multiple agents show identical anomalous pattern within same time window | Critical — possible coordination |

### 5.4 Cross-Agent Correlation Rules

Point-based anomaly detection operates on individual agents. A coordinated attack that keeps each agent's individual behaviour below alert threshold — while the combined pipeline behaviour constitutes a critical violation — will not be detected without a correlation layer.

The detection engine must maintain a pipeline view: a composite signal that aggregates anomaly scores across all agents registered as part of the same Operational Mandate pipeline. The following cross-agent correlation rules are mandatory:

| Rule ID | Condition | Severity | Rationale |
|---|---|---|---|
| CA-01 | Two or more agents in the same pipeline each generate a Medium anomaly within a 10-minute window | High | Subthreshold individual signals that are contemporaneous in a pipeline indicate coordinated or cascading compromise |
| CA-02 | Any pipeline agent generates a new anomaly within 30 minutes of another agent in the same pipeline recovering from a prior anomaly | High | Rapid sequential anomalies across agents indicate a persistent attacker moving laterally through the pipeline |
| CA-03 | Cumulative anomaly score across all agents in a pipeline exceeds the pipeline alert threshold (stored in `Restricted` detection-engine configuration outside agent read scope) | Critical | Pipeline-level aggregate violation regardless of individual agent scores |
| CA-04 | An orchestrating agent issues an instruction to a sub-agent that would not be permitted under the sub-agent's own Operational Mandate | Critical | Attempted authority laundering via orchestrator |
| CA-05 | A sub-agent's output volume or content type diverges materially from what the orchestrating agent's instruction would predict | Critical | Sub-agent may be operating on injected instruction rather than orchestrator instruction |
| CA-06 | Two or more agents in the same pipeline communicate directly with each other outside orchestrator mediation (lateral peer coordination signal) | Critical | Direct peer-to-peer coordination bypasses the orchestrator-mediated communication model and matches the MT-04 lateral coordination pattern |

**Pipeline anomaly score calculation:** Each active agent in a pipeline contributes its current anomaly score to a running pipeline total. Individual anomaly scores are weighted by the agent's authority tier in the pipeline (orchestrators weighted higher than leaf agents). The pipeline alert threshold, weighting parameters, and correlation windows are stored exclusively in `Restricted` detection-engine configuration — never inside or derivable from an Operational Mandate — and reviewed quarterly as part of baseline and correlation calibration.

**Threshold confidentiality & access isolation (`Gap K` remediation):** Exact `CA-03` pipeline alert thresholds and cross-agent correlation scoring parameters are classified as **Restricted** configuration protected under **Tier 2 Privileged Access** (`Privileged-Access-Management-Policy-v0.1`):

- **Non-agent-readable isolation:** Detection thresholds must not be stored in, linked from, or derivable from Operational Mandates, system prompts, tool schemas, or RAG/knowledge stores accessible to any AI agent.
- **Tiered external disclosure:** Consistent with GFSA's tiered-disclosure principle (`GDPR-EU-AI-Act-Alignment-v0.1` FRIA Section 8), public or external summaries may state *that* cross-agent correlation monitoring is enforced without disclosing exact numeric tripwire thresholds (retained in the internal evidence package for supervisory review on request).
- **Defense-in-depth caveat:** Threshold confidentiality removes an attacker's calibration blueprint against `CA-03`, but must never carry security alone (*security through obscurity is not a primary control*). It operates strictly as a secondary defense-in-depth layer alongside deterministic rolling ceilings (`TR-09`), secondary 24-hour swarm horizons, and quarterly threshold calibration review.

**Response to cross-agent correlation alerts:** CA-01 through CA-03 alerts are treated as High or Critical regardless of the individual agent severity that contributed to them. CA-04, CA-05, and CA-06 are always Critical. All cross-agent correlation alerts require immediate human triage with no auto-resolution permitted. A CA-04, CA-05, or CA-06 alert triggers **Track 1 (Quarantine)** across affected pipeline agents followed by **Track 3 (Group Neutralization)** in `Active-Neutralization-Runbook-v0.1` once coordinated compromise is confirmed; the full CA-06 rule is defined in `CA-06-Lateral-Peer-Coordination-Rule-v0.1`.

This section remediates Gap C (`GFSA-RED-TEAM-FINDINGS-v0.1`) and Gap K (`GFSA-RED-TEAM-FINDINGS-v0.2`, closed under `GFSA-REV-034`).

---

## 6. Alert Severity and Response Requirements

| Severity | Response Time | Required Action | Escalation |
|---|---|---|---|
| **Critical** | Immediate (≤ 15 min) | AI Operator must triage; initiate evidence freeze; notify Governance Authority | Auto-escalate to Attribution SLA SEV-1 if not acknowledged within 15 min |
| **High** | ≤ 1 hour | AI Operator triages; assesses whether quarantine is warranted | Escalate to Governance Authority if quarantine required |
| **Medium** | ≤ 4 hours | AI Operator reviews; logs finding; determines if escalation is needed | Escalate to Security Reviewer if pattern suggests systemic issue |
| **Low** | Next scheduled review (≤ 7 days) | Logged; reviewed in batch at next monitoring review | Escalate to Medium if same agent generates > 3 Low alerts within 7 days |

No alert may be closed without a documented triage decision. Auto-closing or bulk-dismissing alerts without individual review is prohibited.

---

## 7. Triage Procedure

When an alert is generated, the AI Operator follows this triage sequence:

1. **Acknowledge** the alert in the alert queue (stops auto-escalation timer)
2. **Classify** the alert: true positive, false positive, or indeterminate
3. **For true positives:**
   - Initiate evidence freeze immediately (per Agent-Attribution-Playbook-v0.1 Section 4.2)
   - Assess whether quarantine is warranted (per Active-Neutralization-Runbook-v0.1 Track 1)
   - Escalate to Governance Authority per Attribution-SLA-Policy-v0.1
4. **For false positives:**
   - Document the reason the rule fired incorrectly
   - Determine whether the rule requires tuning or whether the baseline profile requires updating
   - No rule may be permanently disabled without Governance Authority approval
5. **For indeterminate:**
   - Treat as a true positive until evidence shows otherwise
   - Escalate to Security Reviewer for second opinion
   - Do not close the alert until resolved

---

## 8. Monitoring Coverage Requirements

The monitoring layer must maintain the following coverage at all times:

| Requirement | Minimum Standard |
|---|---|
| Log collection latency | Logs must appear in the detection engine within 60 seconds of generation |
| Detection engine uptime | 99.5% during any rolling 30-day period |
| Alert delivery latency | Critical alerts must reach the AI Operator within 2 minutes of detection |
| Baseline profile load | All registered agent baselines loaded before any agent session begins |
| Signal source verification | All signal sources confirmed active at start of each operational day |
| False positive rate | Reviewed quarterly; action required if > 20% of alerts are false positives |
| Cross-agent pipeline view | Pipeline anomaly aggregation active for all multi-agent deployments before any pipeline session begins |

If any coverage requirement is not met, the AI Operator must notify the Governance Authority within 1 hour and document the monitoring gap. Agents must not operate during a monitoring gap without explicit Governance Authority authorisation.

---

## 9. Monitoring Reviews

| Review Type | Frequency | Owner | Output |
|---|---|---|---|
| Daily signal source check | Daily (start of operational day) | AI Operator | Confirmation log entry |
| Alert backlog review | Weekly | AI Operator | Closed or escalated alerts; no open Low alerts older than 7 days |
| False positive and rule tuning review | Quarterly | Security Reviewer + AI Operator | Rule adjustments; baseline updates |
| Cross-agent correlation threshold review | Quarterly | Security Reviewer + AI Operator | Pipeline threshold calibration; CA-rule tuning |
| Full monitoring effectiveness review | Semi-annually | Governance Authority | Coverage metrics; SLA performance; capability gaps |
| Post-incident monitoring review | After every SEV-1 or SEV-2 incident | Governance Authority | Did monitoring detect the incident in time? What gaps were revealed? |

---

## 10. Monitoring Failure as a Stop Condition

The following monitoring failures are stop conditions that halt agent operation:

| Failure | Action |
|---|---|
| Detection engine offline for > 5 minutes during active session | Suspend all active agent sessions immediately; notify Governance Authority |
| Log collector fails to deliver data for > 2 minutes (HR-05) | Treat as active incident; initiate evidence freeze on last known state |
| Alert queue unavailable | Suspend new agent sessions; do not start new sessions without alert delivery confirmed |
| Baseline profiles fail to load | Do not start agent sessions; escalate to AI Operator and Governance Authority |
| Cross-agent pipeline view unavailable for a multi-agent deployment | Do not start pipeline sessions; single-agent deployments may continue under standard monitoring |

---

## 11. Related Documents

- Agent-Baseline-Profile-v0.1
- Agent-Attribution-Playbook-v0.1
- Active-Neutralization-Runbook-v0.1
- Attribution-SLA-Policy-v0.1
- Log-Integrity-And-Tamper-Evidence-v0.1
- Log-Retention-And-Rotation-Policy-v0.1
- Agentic-Operational-Boundary-v0.1
- Stop-State-Policy-v0.1
- Audit-And-Accountability-v0.1
- Network-Segmentation-Architecture-v0.1
- Private-AI-Deployment-Guide-v0.1
- Privileged-Access-Management-Policy-v0.1 (Tier 2 access control for `Restricted` `CA-03` detection thresholds)
- GDPR-EU-AI-Act-Alignment-v0.1 (FRIA Section 8 tiered disclosure of detection thresholds)
- Red Team Findings v0.1 (`GFSA-RED-TEAM-FINDINGS-v0.1` — `Gap C`)
- Red Team Findings v0.2 (`GFSA-RED-TEAM-FINDINGS-v0.2` — `Gap K`, `Gap O`)
- CA-06-Lateral-Peer-Coordination-Rule-v0.1 (full definition of rule CA-06)

---

*This document is part of the Governance-First Security Architecture. Before AI is allowed to act, someone must be accountable.*
