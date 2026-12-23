# Governance-First Security Architecture

## GDPR EU AI Act Alignment v0.1

## Status

This document is a preparatory GDPR and EU AI Act alignment document for the Governance-First Security Architecture concept.

It is documentation-only.

It is not legal advice.

It is not a compliance assessment.

It is not a claim of GDPR compliance.

It is not a claim of EU AI Act compliance.

It is intended to map the architecture's governance ideas to GDPR and EU AI Act alignment goals before any build phase begins.

## Source Basis

Source baseline last reviewed:

```text
2026-12-21
```

This document is based on high-level alignment with:

- GDPR personal data processing principles, including lawfulness, fairness, transparency, purpose limitation, data minimisation, storage limitation, accuracy, integrity/confidentiality, and accountability.
- EU AI Act governance concepts under **Regulation (EU) 2024/1689**, **as amended by Regulation (EU) 2026/1744 (Digital Omnibus on AI)**, including risk-based AI governance, prohibited/high-risk/limited/minimal risk framing, transparency, human oversight, documentation, cybersecurity interplay, and risk management.

This document should be reviewed by qualified legal/compliance professionals before being used for any compliance purpose.

Primary review sources and official operational guidelines:

- [Regulation (EU) 2016/679 (GDPR)](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Regulation (EU) 2024/1689 (EU AI Act)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj?locale=en)
- [Regulation (EU) 2026/1744 (Digital Omnibus on AI, OJ L 2026/1744, 24 July 2026)](https://eur-lex.europa.eu/eli/reg/2026/1744/oj/eng)
- [European Commission AI Act implementation overview](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai)
- [European Commission Guidelines on the AI System Definition](https://digital-strategy.ec.europa.eu/en/library/commission-publishes-guidelines-ai-system-definition-facilitate-first-ai-acts-rules-application)
- [European Commission Guidelines on Prohibited AI Practices (incl. Draft Addendum for Art. 5(1)(ba)/(bb))](https://digital-strategy.ec.europa.eu/en/library/commission-publishes-guidelines-prohibited-artificial-intelligence-ai-practices-defined-ai-act)
- [European Commission Guidelines on Transparency Obligations under Article 50](https://digital-strategy.ec.europa.eu/en/policies/guidelines-ai-transparency-obligations)
- [Code of Practice on Transparency of AI-generated Content](https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content)

## Current AI Act Timing Boundary

Under **Regulation (EU) 2024/1689** as amended by **Regulation (EU) 2026/1744 (Digital Omnibus on AI)** (adopted 8 July 2026, published 24 July 2026, entered into force **27 July 2026**), as reviewed on `2026-12-21`:

- **2 February 2025 (currently applicable):** Chapter I & II — **Art. 4** (AI literacy, as amended by Regulation (EU) 2026/1744 requiring providers and deployers to *take measures to support the development of AI literacy* of staff and operators) and **Art. 5(1)(a)–(h)** (original eight prohibited AI practices).
- **2 August 2025 (currently applicable):** Chapter V (**Arts. 51–56** GPAI model obligations) and Chapter VII governance and Article 99 penalty framework.
- **27 July 2026 (in force):** **Regulation (EU) 2026/1744** enters into force — inserting **Art. 4a** (extending the exceptional legal basis under strict Art. 10(5) / GDPR Art. 9(2)(g) safeguards to process special-category data for **bias detection and correction** to deployers of high-risk AI systems and to providers/deployers of other AI systems/models), explicitly reflecting **Art. 15 ↔ Cyber Resilience Act (Regulation (EU) 2024/2847, Art. 12)** cybersecurity presumption-of-conformity interplay, extending SME proportionality/simplified QMS and fine-cap protections to **small mid-cap enterprises (SMCs)**, streamlining **Art. 6(3) / Annex VIII** registration (while retaining mandatory pre-deployment documented assessments), expanding AI regulatory sandboxes (including an EU-level AI Office sandbox), and setting amended **Art. 113** & **Art. 111** application dates.
- **2 August 2026 (currently applicable):** General application date of the Act, including Commission **Art. 101** enforcement powers over GPAI model providers and **Art. 50** transparency obligations (human-AI interaction notice, synthetic-content marking, emotion/biometric notice, deepfake/public-interest text disclosure) for AI systems placed on the market on or after 2 August 2026.
- **2 December 2026 (currently applicable):**
  - Two new **Art. 5** prohibited practices apply to both providers and deployers: **Art. 5(1)(ba)** (generating or manipulating realistic non-consensual intimate material of identifiable natural persons without explicit consent) and **Art. 5(1)(bb)** (generating or manipulating child sexual abuse material under Directive 2011/93/EU, preserving lawful national "without right" defences such as authorized compliance red-teaming and evaluation per Recital 13).
  - End of the **Art. 111(4)** four-month transitional period: providers of generative AI systems placed on the market *before* 2 August 2026 must now also apply **Art. 50(2)** machine-readable marking of synthetic content.
- **2 December 2027 (upcoming — deferred by Regulation (EU) 2026/1744, Art. 113):** Stand-alone **Annex III** high-risk AI obligations (**Art. 6(2)** and Chapter III Sections 1–3, including **Art. 12/19/26(6)** 6-month minimum operational log retention, **Art. 14** human oversight, **Art. 15** accuracy/robustness/cybersecurity, **Art. 18(1)** 10-year provider compliance documentation, **Art. 25** deployer-to-provider reclassification, **Art. 26** deployer duties, **Art. 27** Fundamental Rights Impact Assessments (FRIA), and **Art. 73** serious incident reporting). Under **Art. 111(2)** (clarified at type-and-model level), legacy high-risk systems placed on the market before that date trigger full high-risk requirements upon a *significant design change*.
- **2 August 2028 (upcoming — deferred by Regulation (EU) 2026/1744, Art. 113):** High-risk AI systems embedded as safety components in **Annex I** Union harmonisation product legislation (**Art. 6(1)**).

The applicable date, role (provider vs. deployer), system category, SME/SMC status, and any subsequently enacted Official Journal acts, harmonised standards, or Commission guidelines must be re-verified against current primary legal sources for each actual use case by qualified counsel. This document does not determine legal applicability.

## Using Official EU AI Act Guidelines As A Design Tool

Rather than treating EU AI Act requirements solely as a late-stage legal hurdle, GFSA treats enacted text and official European Commission guidelines (interpretive, non-binding; authoritative interpretation rests with the CJEU) as a structured engineering checklist to clarify **what** must be controlled and **how** governance gates should be wired:

| Official EU AI Act Text / Guideline | Concrete Design Question Answered | Direct GFSA Architecture Hook |
|---|---|---|
| **AI System Definition Guidelines** (EC, Feb 2025) | Which components are regulated AI systems vs. deterministic traditional software? | Reinforces GFSA's **Tier 1 / Tier 2 split** (`Framework-Delta-And-Scope-Map-v0.1`): keep hard security/policy enforcement in deterministic code (policy-as-code / OPA / Cedar), not in non-deterministic LLMs |
| **Prohibited Practices Guidelines + Draft Addendum for Art. 5(1)(ba)/(bb)** (EC, Feb 2025 / Dec 2026) | Which use cases must be hard-blocked, and what technical safeguards are expected for generative providers vs. deployers? | `STOP_PROHIBITED_AI_USE` pre-deployment gate; runtime prompt/output guardrails, content filtering, abuse detection, and documented compliance red-teaming boundaries (Recital 13) |
| **Art. 50 Transparency Guidelines (July / OJ Nov 2026) & Code of Practice** | When and how must human-AI interaction, deepfakes, public-interest text, and machine-readable synthetic content be disclosed or marked? | Explicit external disclosure & Art. 50(2) marking check in Gate 0 (`Assessment-Worksheet-v0.1`) and Egress/Output boundary before user-facing release |
| **Art. 4 (Amended AI Literacy) & Art. 4a (Bias Testing Basis)** (`2026/1744`) | How to structure proportionate staff/operator literacy and lawful bias testing using sensitive data? | Role-based operator training hooks (`Security-Awareness-And-Training-Governance-v0.1`) and counsel-verified Art. 4a / GDPR Art. 9(2)(g) safeguards when testing models for bias |
| **Draft High-Risk Classification Guidelines (Art. 6, May/June 2026) & Art. 6(3) Exception** | Is a workflow high-risk under Annex I/III, or exempt as a narrow preparatory task (never profiling)? | Mandatory documented pre-deployment assessment before relying on Art. 6(3) (`Assessment-Worksheet-v0.1` Gate 0 + `ROLE_LEGAL_COMPLIANCE_REVIEWER`) |
| **Art. 25 Reclassification & Art. 111(2) Significant Design Changes** (`2026/1744`) | When does an engineering change (fine-tuning, repurposing, major redesign) trigger full provider or high-risk obligations? | Wired directly into `Capability-Change-Gate-v0.1`: model fine-tuning, intended-purpose drift, or major architecture redesign cannot bypass legal reclassification review |
| **Art. 15 ↔ Cyber Resilience Act (`Regulation (EU) 2024/2847`, Art. 12)** (`2026/1744`, Recital 19) | How to avoid duplicating cybersecurity compliance work across EU product/AI laws? | Aligns GFSA cybersecurity controls (patch governance, egress, secrets, tamper-evident logs) to support unified CRA + AI Act Art. 15 evidence once harmonised standards mature |
| **EN 18286:2026 (First Harmonised EU AI Act Standard, Art. 17 QMS, OJ Oct 2026)** | How to layer AI Act quality management on top of existing enterprise QMS/ISMS without duplication? | Mirrors GFSA's **overlay architecture** (`Framework-Delta-And-Scope-Map-v0.1`): lifecycle-based AI governance layered atop ISO/IEC 42001 / ISO 9001 rather than replacing baseline enterprise systems |

## Regulatory Watchlist 2027 (Draft / Upcoming — Strictly Separated From Enacted Law)

Items below are **open consultations, drafts, standardisation tracks, or pending legislative proposals** as of `2026-12-21`. They are tracked proactively for architecture readiness via `Threat-Intelligence-Intake-v0.1` and **must not** be conflated with binding enacted law until formally adopted in the Official Journal:

| Track / Deliverable | Current Status (`2026-12-21`) | Target Horizon | GFSA Readiness Impact |
|---|---|---|---|
| **Draft Addendum to Prohibited Practices Guidelines (Art. 5(1)(ba)/(bb))** | Open public consultation (closes **8 Jan 2027**) | Q1 2027 | Refines state-of-the-art technical safeguards & red-teaming boundaries for generative providers/deployers |
| **AI Office Draft FRIA Questionnaire Template (Art. 27(5))** | Open public consultation (published 16 Nov 2026; closes **15 Jan 2027**) | Adopted ahead of **2 Dec 2027** | `Assessment-Worksheet-v0.1` Gate 0 already cross-checks the six Art. 27(1) elements and DPIA linkage; verify against final adopted template before authority notification |
| **CEN-CENELEC JTC 21 Harmonised Standards Wave** (Arts. 9, 10, 12, 14, 15) | `EN 18286:2026` (Art. 17 QMS) published in OJ Oct 2026; remaining high-risk standards under JTC 21 development | **2027** (ahead of 2 Dec 2027) | Will provide presumption-of-conformity technical benchmarks for risk, logging, human oversight, and cybersecurity |
| **Final Art. 6 High-Risk Classification Guidelines, Art. 73 Incident & Art. 72 PMM Templates, Art. 57–58 Sandbox Acts** | Drafts consulted in 2025–2026; final versions pending | **2027** | Aligns `Recovery-Rollback-Incidents-v0.1` & `Capability-Change-Gate-v0.1` with finalized EU incident & classification templates |
| **EU Action Plan on Cybersecurity and AI (July 2026) & ENISA Testing Platform** | Commission + ENISA rollout | Operational **2027** | Strengthens EU third-party AI model evaluation capacity & critical-sector secure testing blueprint |
| **Cyber Resilience Act (`Regulation (EU) 2024/2847`)** | Enacted; **Art. 14** 24h/72h ENISA Single Reporting Platform duties **binding since 11 Sep 2026** (for manufacturers of digital products); open-source steward reporting (Art. 24(3)) & full product compliance ahead | **11 Dec 2027** | Converges simultaneously with Annex III high-risk AI Act deadline via Art. 15 ↔ CRA Art. 12 interplay |
| **Broader Digital Omnibus (GDPR / Data Act / NIS2 Reporting / Cybersecurity Act 2)** | Council mandate adopted Oct 2026; EP ITRE/LIBE review; trilogues expected **2027** | Pending legislation | Watch for unified incident reporting (*single entry point* across NIS2/GDPR/DORA/CRA/AI Act) and GDPR AI-training clarifications |

> **National Market Surveillance & Cyber Supervision Illustration (Sweden):** Member States designate national competent authorities under AI Act Art. 70 and NIS2. In **Sweden**, the government has designated **PTS** (*Post- och telestyrelsen*) as lead national AI Act market surveillance authority alongside **IMY** (*Integritetsskyddsmyndigheten*) for privacy-adjacent market surveillance (plus sectoral authorities such as Finansinspektionen where DORA/financial rules apply). For NIS2, Sweden enacted ***Cybersäkerhetslagen (2025:1506)*** (in force **15 Jan 2026**, incident reporting live **1 Jul 2026** with regulatory/cyber mandate transferred from MCF to **NCSC at FRA**, final regulations in force **1 Oct 2026**). Deployers must verify the competent authorities for their own jurisdiction and sector.

## Purpose

The purpose of this document is to answer:

```text
How should the architecture prepare for GDPR alignment?
How should it prepare for EU AI Act alignment?
Which governance controls support compliance-oriented review?
Which claims must not be made yet?
Where is legal/compliance expertise required?
```

## Core Position

The architecture should not claim compliance by design.

It should instead create traceable controls that can support future compliance assessment.

Core rule:

```text
Alignment is not compliance.
Documentation is not certification.
Governance support is not legal approval.
```

## GDPR Alignment Goals

### 1. Lawfulness, Fairness, And Transparency

Governance goal:

Personal data processing must not occur unless **both** a specified, explicit, legitimate purpose (**GDPR Art. 5(1)(b)**) **and** a valid statutory lawful basis (**GDPR Art. 6(1)**, plus an **Art. 9(2)** condition for special category data) have been documented and verified prior to processing, with transparent Arts. 13–14 notices to data subjects.

Architecture support:

- documented lawful-basis and purpose-limitation check (`STOP_LAWFUL_BASIS_MISSING` when absent)
- actor/role accountability and statutory DPO consultation boundary (GDPR Arts. 37–39)
- privacy-minimised audit trail
- transparency notice reference
- human review and contestability for automated decisions with legal or similarly significant effects (GDPR Art. 22)

Policy expression:

```text
No documented GDPR lawful basis and specified purpose, no personal-data processing.
```

### 2. Purpose Limitation

Governance goal:

Data should be used only for defined and legitimate purposes.

Architecture support:

- purpose field in action requests
- purpose validation before export
- block processing when purpose is missing
- audit record of purpose
- review when purpose changes

Policy expression:

```text
No purpose drift without review.
```

### 3. Data Minimisation

Governance goal:

The system should use only the data necessary for the defined purpose.

Architecture support:

- asset classification
- minimisation check
- redaction review
- restricted egress
- least-data-needed principle

Policy expression:

```text
No unnecessary data, no collection.
```

### 4. Storage Limitation

Governance goal:

Data should not be retained longer than needed for its valid purpose.

Architecture support:

- retention policy fields
- audit retention classification
- incident evidence retention review
- deletion or archival workflow in future versions

Policy expression:

```text
No retention without purpose.
```

### 5. Accuracy

Governance goal:

Data and conclusions should not be treated as valid if source quality, freshness, or correctness is unclear.

Architecture support:

- source freshness check
- staleness detection
- evidence sufficiency
- counter-evidence preservation
- correction path in future versions

Policy expression:

```text
No stale authority as current authority.
```

### 6. Integrity And Confidentiality

Governance goal:

Personal and sensitive data should be protected against unauthorized access, alteration, loss, and export.

Architecture support:

- ingress controls
- egress controls
- secret blocking
- restricted asset handling
- audit trail
- incident response

Policy expression:

```text
No unauthorized exit.
```

### 7. Accountability

Governance goal:

The system should preserve evidence of who did what, why, under which authority, and with which safeguards.

Architecture support:

- audit event classes
- approval records
- review records
- stop-state records
- evidence traceability
- accountability roles

Policy expression:

```text
No audit trail, no trusted decision.
```

## GDPR Risk Areas Requiring Legal Review

Legal/compliance review is required before defining:

- lawful bases for processing
- special category data handling
- retention periods
- data subject rights workflows
- automated decision-making implications
- DPIA requirements
- breach notification requirements
- international transfers
- controller/processor roles

This architecture must not decide those legal questions by itself.

## EU AI Act Alignment Goals

### 1. Risk-Based AI Governance

Governance goal:

AI systems and AI-assisted workflows should be classified by risk and handled according to their potential impact.

Architecture support:

- risk and action taxonomy
- mode ladder
- capability-change gate
- human review for high-risk action
- stop states

Policy expression:

```text
No high-risk AI without human accountability.
```

### 2. Human Oversight & Automated Decision-Making (EU AI Act Art. 14 & GDPR Art. 22)

Governance goal:

High-risk AI-supported action must not proceed without meaningful human oversight where required, and automated decisions producing legal or similarly significant effects on natural persons must satisfy **GDPR Art. 22** safeguards.

Architecture support:

- human review versus approval distinction (preventing *SCHUFA*-style rubber-stamping under CJEU Case C-634/21 by requiring meaningful human competence, authority, independent evidence, and time to overturn AI output)
- anti-automation-bias controls (**EU AI Act Art. 14(4)(b)**): surfacing uncertainty and counter-evidence prominently, tracking human-override rates, and prohibiting pre-filled approval defaults
- contestability and human-redress path (**GDPR Art. 22(3)** & Arts. 13(2)(f)/15(1)(h)) where deterministic or AI-assisted controls (including automated suspensions) produce legal or similarly significant effects on individuals
- accountable approver, override audit, AI refusal explanation, and shared context ledger

Policy expression:

```text
AI may propose. Meaningful, non-rubber-stamped human governance must decide where legally or risk-required.
```

### 3. Transparency And Traceability (EU AI Act Art. 50 — Currently Binding)

Governance goal:

AI involvement must be traceable internally **and** disclosed externally to affected natural persons where required under **EU AI Act Art. 50** (applicable since 2 August 2026; **Art. 111(4)** grace period for pre-2-August-2026 generative systems under **Art. 50(2)** ended **2 December 2026**): human-AI interaction notice under Art. 50(1), machine-readable marking of synthetic content under Art. 50(2), emotion/biometric notice under Art. 50(3), and deepfake/public-interest text disclosure under Art. 50(4), informed by the Commission's Art. 50 Guidelines and Code of Practice on Transparency of AI-generated Content.

Architecture support:

- internal AI assistance audit event and non-authorization labels
- external user-facing AI interaction and synthetic-content marking/disclosure check (`Art. 50`)
- source references, uncertainty marking, and decision chain record

Policy expression:

```text
AI recommendation is not authorization, and external AI interaction must be transparently disclosed where legally required.
```

### 4. Technical Documentation, AI Literacy And Record-Keeping (Arts. 4, 4a, 11, 12, 18, 19, 25, 26, 27, 73, 111(2))

Governance goal:

AI-supported systems should preserve privacy-minimised documentation and logs that support compliance review, while respecting distinct statutory retention duties (**Arts. 19(1)/26(6)**: minimum 6 months for operational logs, subject to GDPR; **Art. 18(1)**: 10 years for provider technical/QMS/conformity documentation), **Art. 4** AI literacy support (as amended by Regulation (EU) 2026/1744), **Art. 4a** strict safeguards if special-category data is processed for bias detection/correction, **Art. 27** Fundamental Rights Impact Assessments (FRIA) where applicable, and **Art. 73** serious-incident reporting (2 / 10 / 15 days).

Architecture support:

- audit and accountability policy with GDPR Art. 5(1)(e) retention ceilings and payload separation
- decision events, source/evidence records, review/approval chain, stop-state records
- capability-change records including **Art. 25 deployer-to-provider reclassification check** (fine-tuning, substantial modification, rebranding, or repurposing into high-risk) and **Art. 111(2) significant design-change check** for legacy high-risk systems
- mandatory pre-deployment documented assessment before relying on any **Art. 6(3)** non-high-risk exception
- `STOP_DPIA_OR_FRIA_REQUIRED` gate before deploying high-risk processing

Policy expression:

```text
No governance or capability change without trace, literacy readiness, and statutory impact review.
```

### 5. Accuracy, Robustness, And Security-Oriented Controls (Art. 15 & CRA Interplay)

Governance goal:

AI-supported outputs should not be treated as reliable without verified evidence sufficiency, bounded uncertainty handling, and security boundaries. Where products with digital elements are in scope, cybersecurity controls should align with **EU AI Act Art. 15** and its explicit **Cyber Resilience Act (Regulation (EU) 2024/2847, Art. 12)** interplay (as reflected in Regulation (EU) 2026/1744, Recital 19) to avoid duplicated assurance.

Architecture support:

- evidence sufficiency and source authority/staleness review
- fail-closed stop states
- ingress/egress controls
- AI tool boundary restrictions
- recovery and incident handling

Policy expression:

```text
No verified evidence sufficiency and bounded uncertainty, no execution.
```

### 6. Prohibited Or Restricted Use Gate (EU AI Act Art. 5 — Currently Binding)

Governance goal:

The architecture must block AI uses that fall within **EU AI Act Art. 5** prohibited practices — both **Art. 5(1)(a)–(h)** (binding since 2 February 2025, e.g., workplace emotion inference under Art. 5(1)(f), social scoring, manipulative exploitation) and **Art. 5(1)(ba)–(bb)** (binding since **2 December 2026** under Regulation (EU) 2026/1744: generating or manipulating realistic non-consensual intimate material of identifiable natural persons without explicit consent, or child sexual abuse material under Directive 2011/93/EU, while preserving lawful national "without right" defences for authorized compliance red-teaming and evaluation) — or that lack a verified GDPR lawful basis.

Architecture support:

- canonical `STOP_PROHIBITED_AI_USE` stop state (`BLOCK`, or `INCIDENT_RESPONSE` if already deployed)
- canonical `STOP_LAWFUL_BASIS_MISSING` and `STOP_UNAPPROVED_CROSS_BORDER_TRANSFER` stop states
- runtime prompt/output guardrails, content filtering, and abuse detection where generative capabilities are exposed
- mandatory pre-deployment legal/privacy review gate and statutory DPO consultation boundary (GDPR Arts. 37–39)

Policy expression:

```text
Prohibited AI practices and legally unsupported processing are hard-blocked before execution.
```

## EU AI Act Risk Areas Requiring Specialist Review

AI governance/legal review (with statutory DPO consultation where personal data is involved) is required before defining:

- whether a component qualifies as an AI system (EC AI System Definition Guidelines) and whether a use case is prohibited (**Art. 5(1)(a)–(h) & (ba)–(bb)**), high-risk (**Annex I** / **Annex III**, incl. Annex III(4)(b) workplace monitoring and **Art. 6(3)** documented exception), limited-risk (**Art. 50**), or minimal-risk
- provider versus deployer responsibilities, **Art. 25** reclassification triggers (fine-tuning, substantial modification, rebranding), and **Art. 111(2)** significant design changes on legacy systems
- conformity assessment, CE marking, **Art. 15 ↔ Cyber Resilience Act** interplay, SME/SMC proportionality, and **Art. 18(1)** 10-year provider documentation vs. **Arts. 19(1)/26(6)** 6-month operational log retention
- **Art. 4** AI literacy support measures (as amended by Regulation (EU) 2026/1744) and **Art. 4a** strict bias-testing legal basis where special-category data is processed
- **Art. 14** human oversight & automation-bias controls and **GDPR Art. 22** automated decision-making / contestability
- **Art. 27** Fundamental Rights Impact Assessments (FRIA) and **GDPR Art. 35/36** DPIAs / prior consultation
- **Art. 50** external transparency and **Art. 50(2)** machine-readable synthetic-content marking duties (EC Guidelines & Code of Practice)
- **Art. 73** serious-incident reporting (2 / 10 / 15 days) and post-market monitoring
- GPAI-related duties (Arts. 51–56) and AI Office exclusive supervisory scope where relevant

This architecture must not classify regulated AI use cases without expert review.

## Alignment Matrix

| Architecture Control | GDPR Alignment Goal | EU AI Act Alignment Goal |
|---|---|---|
| Lawful basis & purpose check (`STOP_LAWFUL_BASIS_MISSING`) | Art. 5(1)(b), Art. 6(1), Art. 9(2) | Use-case governance & Art. 4a strict bias-testing basis |
| Data minimisation & payload separation | Art. 5(1)(c), Art. 5(1)(e), Art. 17 | Privacy-safe logging (Arts. 12/19/26(6)) |
| Egress & transfer control (`STOP_UNAPPROVED_CROSS_BORDER_TRANSFER`) | Art. 32, Chapter V (*Schrems II* TIA) | Security, misuse prevention & CRA interplay (Art. 15) |
| Evidence sufficiency & uncertainty marking | Art. 5(1)(d) accuracy / accountability | Accuracy and robustness (Art. 15) |
| Audit trail & retention ceilings | Art. 5(2) accountability | Record-keeping (Arts. 12, 18, 19, 26(6)) |
| Human review/approval & anti-rubber-stamping | Art. 22 safeguards & contestability | Human oversight & Art. 14(4)(b) |
| External AI disclosure & synthetic marking | Arts. 13–14 transparency | Art. 50 transparency & Art. 50(2) marking |
| Capability-change gate & Art. 25 / 111(2) check | Art. 25 privacy by design | Provider reclassification, Art. 6(3) review & legacy redesign control |
| Prohibited-use & impact gates (`STOP_PROHIBITED_AI_USE`, `STOP_DPIA_OR_FRIA_REQUIRED`) | Arts. 35–36 DPIA / prior consultation | Art. 5(1)(a)–(h) & (ba)–(bb) bans & Art. 27 FRIA |
| Recovery/incident handling | Arts. 33–34 breach readiness | Art. 73 serious incident reporting |

## Article 27 FRIA Evidence Mapping (Against EC Draft Template — Sections 1–8)

*Draft-stage alignment note:* The mapping below aligns GFSA's runtime controls with the **European Commission / AI Office Draft FRIA Questionnaire Template** (published 16 November 2026 under Art. 27(5), open for public consultation until 15 January 2027). This template is a **non-binding draft** until formally adopted ahead of **2 December 2027** and must be verified against the final adopted form before authority notification.

For workflows falling within EU AI Act Art. 27 scope (bodies governed by public law, private entities providing public services deploying Annex III high-risk systems excluding critical infrastructure under Annex III(2), and private deployers under Annex III(5)(b)–(c) creditworthiness and life/health insurance), GFSA separates verifiable technical runtime evidence from organisational and legal impact analysis:

- **Section 1 — General Information & Consultation (Art. 27(1)):**
  - *GFSA Technical Evidence:* System/model digest, pinned tool manifest, `Asset-Register-v0.1` metadata, and named accountable owner plus backup/deputy owner (`Identity-And-Credential-Governance-v0.1`).
  - *Organisational/Legal Input:* EU database identifiers (`Art. 49`), cross-functional team composition, DPO sign-off, and external/affected-group consultation log.
- **Section 2 — Context, Time Frame & Frequency (Art. 27(1)(a)–(b)):**
  - *GFSA Technical Evidence:* `Mode-Model-Normalization-v0.1` runtime bounds, autonomy tier classification (advisory vs. bounded reversible vs. external write/API), session limits, and execution telemetry.
  - *Organisational/Legal Input:* Business process description, intended-purpose alignment against provider Art. 13 instructions (incl. Art. 25(1)(c) repurposing check), and operational deployment window.
- **Section 3 — Affected Persons & Vulnerable Groups (Art. 27(1)(c)):**
  - *GFSA Technical Evidence:* Tenant/user identity partitioning and ground-truth data-classification tags (`Data-Classification-And-Handling-Policy-v0.1`).
  - *Organisational/Legal Input:* Fundamental-rights vulnerability assessment (e.g., children, older people, persons with disabilities, applicants, or economically vulnerable groups).
- **Section 4 — Fundamental Rights Risks, Pre/Post Mitigation (Art. 27(1)(d)):**
  - *GFSA Technical Evidence:* Pre-action Gate 1–5 enforcement, `STOP_DPIA_OR_FRIA_REQUIRED`, `STOP_PROHIBITED_AI_USE`, Point-of-No-Return irreversibility checks (`Agentic-Operational-Boundary-v0.1` Sec. 4.1), and explicit structural residual-risk catalog (`Red-Team-Findings-v0.2` Gaps P–U, including `Gap U` semantic steering in permitted Tier A drafts).
  - *Organisational/Legal Input:* Inherent vs. residual risk scoring (`Low / Medium / High`) across data protection and Charter rights, cross-referencing an existing GDPR Art. 35 DPIA where applicable (`Art. 27(4)`).
- **Section 5 — Human Oversight Implementation (Art. 27(1)(e)):**
  - *GFSA Technical Evidence:* Gate 4 deterministic external policy gates, two-person / dual-custody override protection (`NEEDS_AUTHORITY`), anti-approval-fatigue throttling, untrusted-source UI provenance badges (`Gap U`), and tamper-evident override logs.
  - *Organisational/Legal Input:* Reviewer competence, Art. 4 AI literacy readiness, Art. 14(4)(b) anti-automation-bias safeguards, formal authority to disregard or reverse outputs, and documented rationale for any deviation from provider instructions.
- **Section 6 — Measures When Risks Materialise (Art. 27(1)(f)):**
  - *GFSA Technical Evidence:* Gate 5 fail-closed kill switch, pre-authorized circuit breakers (`Stop-State-Registry-v0.1`), verified de-isolation criteria, and `Capability-Change-Gate-v0.1` materiality triggers.
  - *Organisational/Legal Input:* Internal incident escalation SLA, external citizen complaint/redress channel, provider reporting, and national market surveillance authority notification (`Art. 27(3)`).
- **Section 7 — Overall Conclusion (Art. 27(2)):**
  - *GFSA Technical Evidence:* Immutable audit trail proving pre-deployment gate passage before production activation, paired with explicit disclosure of structural limitations that policy rules alone cannot eliminate (`Red-Team-Findings-v0.2` Gaps P–U).
  - *Organisational/Legal Input:* Formal accountable-owner sign-off and materiality trigger rules for Art. 27(2) FRIA re-assessment upon model, tool, or scope changes.
- **Section 8 — Public EU Database Summary (Art. 49(3), Where Applicable):**
  - *GFSA Technical Evidence:* Tiered disclosure & reference-only artifact hygiene (`Data-Classification-And-Handling-Policy-v0.1` Sec. 6.1) separating public citizen-facing summaries from classified security/red-team working papers.
  - *Organisational/Legal Input:* Plain-language summary of affected rights, human oversight, and complaint/redress channels for public-authority registration, keeping raw adversarial payloads, exploit details, and exact bypass/suspension thresholds inside the internal evidence package available to supervisory authorities upon request.

## Must-Not-Claim Statements

The following claims must not be made at this stage:

```text
This model is GDPR compliant.
This model is EU AI Act compliant.
This model satisfies legal obligations.
This model replaces legal review.
This model replaces security review.
This model is production-ready.
This model is certified.
This model guarantees safe AI.
```

Allowed language:

```text
This model is designed with GDPR alignment goals.
This model is designed with EU AI Act alignment goals.
This model preserves evidence for future compliance review.
This model requires legal/compliance review before compliance claims.
```

## Compliance-Oriented Evidence To Preserve

Future versions should preserve:

- purpose of processing and statutory GDPR lawful basis reference (Art. 6(1) / Art. 9(2), or EU AI Act Art. 4a strict bias-testing basis where applicable)
- DPIA (GDPR Art. 35) / FRIA (EU AI Act Art. 27), Art. 6(3) non-high-risk assessment (if relied upon), and DPO consultation reference where applicable
- operational deployment window, duration, and frequency of use (`Art. 27(1)(b)`)
- affected person categories and vulnerability / fundamental-rights impact categories (`Art. 27(1)(c)`)
- pre- and post-mitigation residual risk ratings (`Low / Medium / High`, `Art. 27(1)(d)`) plus explicit residual structural limits
- data categories, asset sensitivity, and Chapter V transfer / TIA reference
- AI involvement, Art. 50 disclosure / Art. 50(2) synthetic-marking status, and Art. 25 / Art. 111(2) provider/deployer classification
- human review/approval (including anti-automation-bias check and override record)
- risk classification and source/evidence basis
- decision outcome and canonical stop state if blocked
- egress attempt or export
- retention ceiling classification and legal-hold status
- incident handling and statutory notification assessment (GDPR Arts. 33–34, NIS2 Art. 23, AI Act Art. 73)

## Open Questions

1. Which initial use case should be mapped to GDPR first?
2. Which initial use case should be mapped to EU AI Act first?
3. What legal expertise is required before deeper mapping?
4. What compliance claims must be explicitly prohibited?
5. Which personal data categories should be out of scope for early versions?
6. Which AI use cases should be out of scope for early versions?
7. How should meaningful human oversight (preventing Art. 22 rubber-stamping and Art. 14(4)(b) automation bias) be documented?
8. How should AI-generated output and user interactions be disclosed and machine-readably marked under Art. 50 and the EC Art. 50 Guidelines / Code of Practice?
9. How should records be retained via WORM metadata + separated/erasable personal-data payloads without violating Art. 5(1)(e) or Art. 17?
10. When are a statutory **GDPR Art. 35 DPIA** (including Art. 36 prior consultation) and an **EU AI Act Art. 27 FRIA** mandatory for the target workflow?

## References For Review

- Regulation (EU) 2016/679 (GDPR), including personal-data processing and accountability principles.
- Regulation (EU) 2024/1689 (EU AI Act), as amended by **Regulation (EU) 2026/1744 (Digital Omnibus on AI, OJ L 2026/1744, 24 July 2026)**, including prohibited practices, transparency, high-risk governance, Art. 4/4a literacy & bias-testing provisions, Art. 15/CRA interplay, and amended Arts. 111 & 113 deadlines.
- Regulation (EU) 2024/2847 (Cyber Resilience Act), Art. 12 interplay with EU AI Act Art. 15.
- European Commission AI Act operational guidelines (AI System Definition, Prohibited AI Practices + Draft Addendum for Art. 5(1)(ba)/(bb), Article 50 Transparency Guidelines & Code of Practice, and Draft Article 6 High-Risk Classification Guidelines).
- European Commission / EU AI Office Draft Explanatory Notice and FRIA Questionnaire Template under Article 27(5) of the AI Act (published 16 November 2026; public consultation open until 15 January 2027 — draft only, non-binding until adopted).

These references must be scoped to the selected use case and expanded with formal legal citations during external legal/compliance review.
