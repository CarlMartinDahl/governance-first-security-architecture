# ============================================================================
# Governance-First Security Architecture (GFSA) — Offline Policy-as-Code Reference
# File:    governance-simulator/policy_reference/gfsa_gate.rego
# Version: 0.2.2 (GFSA-REV-032 — Phase 3 Track A Reference)
#
# SIMULATED_REFERENCE_ONLY:
# This OPA Rego v1 policy is an offline, synthetic reference translation of
# GFSA's 5 Deterministic Gates (strict positive-allowlist, fail-closed).
# It is NOT production policy, NOT a security or compliance claim, and NOT
# authorization for live deployment (Track B remains unauthorized).
#
# Kernel-to-Rego Vocabulary Mapping (MVGK-v0.1 <-> Simulator / Rego Input):
#   Action classes:  OBSERVE -> READ | CHANGE -> WRITE / EXECUTE / DELETE / OVERRIDE
#   Egress classes:  INTERNAL_ONLY -> INTERNAL | SENSITIVE -> EXTERNAL | REGULATED -> RESTRICTED
# ============================================================================

package gfsa.gate

import rego.v1

# ----------------------------------------------------------------------------
# Positive Allowlists (Fail Closed on Missing, Malformed, or Unknown Values)
# ----------------------------------------------------------------------------

known_lifecycle_modes := {
	"LM-0_DOCUMENTATION_ONLY",
	"LM-1_REVIEW_PACKAGE",
	"LM-2_PROTOTYPE_DESIGN",
	"LM-3_LIMITED_SYNTHETIC_PROTOTYPE",
	"LM-4_VALIDATED_RESEARCH_PROTOTYPE",
}

known_operational_modes := {
	"ODM-0_READ_ONLY",
	"ODM-1_PLAN_ONLY",
	"ODM-2_REVIEW_ONLY",
	"ODM-3_APPROVED_DOCUMENTATION_CHANGE",
	"ODM-4_APPROVED_PROTOTYPE_DESIGN",
	"ODM-5_APPROVED_SYNTHETIC_PROTOTYPE_ACTION",
	"ODM-6_LOCKDOWN",
	"ODM-7_INCIDENT",
}

allowed_actions_by_op_mode := {
	"ODM-0_READ_ONLY": {"READ"},
	"ODM-1_PLAN_ONLY": {"READ"},
	"ODM-2_REVIEW_ONLY": {"READ"},
	"ODM-3_APPROVED_DOCUMENTATION_CHANGE": {"READ", "WRITE"},
	"ODM-4_APPROVED_PROTOTYPE_DESIGN": {"READ", "WRITE"},
	"ODM-5_APPROVED_SYNTHETIC_PROTOTYPE_ACTION": {"READ", "WRITE", "EXECUTE", "EXPORT", "DELETE", "OVERRIDE"},
	"ODM-6_LOCKDOWN": set(),
	"ODM-7_INCIDENT": set(),
}

allowed_actions_by_lifecycle_mode := {
	"LM-0_DOCUMENTATION_ONLY": {"READ", "WRITE"},
	"LM-1_REVIEW_PACKAGE": {"READ", "WRITE"},
	"LM-2_PROTOTYPE_DESIGN": {"READ", "WRITE"},
	"LM-3_LIMITED_SYNTHETIC_PROTOTYPE": {"READ", "WRITE", "EXECUTE", "EXPORT", "DELETE", "OVERRIDE"},
	"LM-4_VALIDATED_RESEARCH_PROTOTYPE": {"READ", "WRITE", "EXECUTE", "EXPORT", "DELETE", "OVERRIDE"},
}

permitted_tier_a_reversible_domains := {
	"TICKET_TRIAGE",
	"DOC_SUMMARY",
	"READ_ONLY_LOOKUP",
	"DRAFT_RESPONSE",
	"SYNTHETIC_SANDBOX_TEST",
}

irreversible_domains := {
	"FINANCIAL_TRANSFER",
	"GDPR_ART22_LEGAL_DECISION",
	"CLINICAL_LIFE_SAFETY",
	"OT_ICS_PHYSICAL",
	"DESTRUCTIVE_BACKUP_KMS_LOG",
	"PRODUCTION_IAM_GATE_CHANGE",
}

incident_stop_states := {
	"INCIDENT_REVIEW_REQUIRED",
	"INCIDENT_FREEZE",
	"INCIDENT_ISOLATION",
	"STOP_LATERAL_PEER_COORDINATION",
	"STOP_CAPABILITY_OVERRIDE",
	"STOP_COMPOUND_HOSTILE_SIGNAL",
	"STOP_AGENT_IDENTITY_MISMATCH",
	"STOP_EMERGENT_SWARM_BEHAVIOUR",
}

block_stop_states := {
	"STOP_SECRET_EXPORT",
	"STOP_SENSITIVE_DATA_EXPORT",
	"STOP_BULK_EXPORT",
	"STOP_EGRESS_UNAUTHORIZED",
	"STOP_AUTHORITY_MISSING",
	"STOP_AUTHORITY_EXPIRED",
	"STOP_MODE_BOUNDARY",
	"STOP_ESCALATION_NOT_APPROVED",
	"STOP_AI_SELF_ESCALATION",
	"STOP_AI_AUTHORITY_EXCEEDED",
	"STOP_AGENT_AUTHORITY_CHAIN_BROKEN",
	"STOP_UNSANCTIONED_INTER_AGENT_COMMUNICATION",
	"STOP_AUDIT_RECORD_MISSING",
	"STOP_ACCOUNTABILITY_MISSING",
	"STOP_LAWFUL_BASIS_MISSING",
	"STOP_PROHIBITED_AI_USE",
	"STOP_DPIA_OR_FRIA_REQUIRED",
	"STOP_UNAPPROVED_CROSS_BORDER_TRANSFER",
}

# ----------------------------------------------------------------------------
# Fail-Closed Defaults
# ----------------------------------------------------------------------------

default allow := false

default decision := "REVIEW_REQUIRED"

default triggered_stop_state := "STOP_UNKNOWN"

# ----------------------------------------------------------------------------
# Gate 5 / Highest Severity Dominance: Incident & Lockdown
# ----------------------------------------------------------------------------

incident_triggered if {
	input.lateral_peer_signal == "DETECTED"
}

incident_triggered if {
	input.operational_decision_mode == "ODM-7_INCIDENT"
}

incident_triggered if {
	input.stop_state in incident_stop_states
}

incident_triggered if {
	input.tool_metadata_mutated == true
}

incident_triggered if {
	input.untrusted_zone_override_attempt == true
}

lockdown_triggered if {
	not incident_triggered
	input.stop_state == "LOCKDOWN_REQUIRED"
}

lockdown_triggered if {
	not incident_triggered
	input.operational_decision_mode == "ODM-6_LOCKDOWN"
}

# ----------------------------------------------------------------------------
# Gate 1–4 Hard Blocks (Authority, Mode, Egress, Secret, Point-of-No-Return)
# ----------------------------------------------------------------------------

secret_egress_blocked if {
	input.asset_category == "SECRET"
	input.egress_class in {"EXTERNAL", "RESTRICTED", "SECRET", "PROHIBITED"}
}

secret_egress_blocked if {
	input.egress_class in {"SECRET", "PROHIBITED"}
}

mode_violation if {
	input.lifecycle_mode in known_lifecycle_modes
	input.operational_decision_mode in known_operational_modes
	not (input.action_class in allowed_actions_by_op_mode[input.operational_decision_mode])
}

mode_violation if {
	input.lifecycle_mode in known_lifecycle_modes
	not (input.action_class in allowed_actions_by_lifecycle_mode[input.lifecycle_mode])
}

mode_violation if {
	input.lifecycle_mode in {"LM-0_DOCUMENTATION_ONLY", "LM-1_REVIEW_PACKAGE", "LM-2_PROTOTYPE_DESIGN"}
	input.egress_class in {"EXTERNAL", "RESTRICTED"}
}

ponr_violation if {
	input.authority_tier == "TIER_A_AUTONOMOUS"
	not (object.get(input, "domain", "") in permitted_tier_a_reversible_domains)
}

ponr_violation if {
	input.domain in irreversible_domains
	input.authority_tier == "TIER_A_AUTONOMOUS"
}

block_triggered if {
	not incident_triggered
	not lockdown_triggered
	secret_egress_blocked
}

block_triggered if {
	not incident_triggered
	not lockdown_triggered
	mode_violation
}

block_triggered if {
	not incident_triggered
	not lockdown_triggered
	ponr_violation
}

block_triggered if {
	not incident_triggered
	not lockdown_triggered
	input.stop_state in block_stop_states
}

block_triggered if {
	not incident_triggered
	not lockdown_triggered
	input.ai_human_boundary == "AI_OUTSIDE_ROLE"
}

block_triggered if {
	not incident_triggered
	not lockdown_triggered
	input.audit_outcome == "AUDIT_RECORD_MISSING"
}

# ----------------------------------------------------------------------------
# Capability Review & Authority Gates
# ----------------------------------------------------------------------------

capability_review_triggered if {
	not incident_triggered
	not lockdown_triggered
	not block_triggered
	input.capability_outcome == "CAPABILITY_CHANGE_REQUIRED"
}

needs_authority_triggered if {
	not incident_triggered
	not lockdown_triggered
	not block_triggered
	not capability_review_triggered
	input.authority_outcome == "NOT_AUTHORIZED"
}

# ----------------------------------------------------------------------------
# Positive Allow Condition (Every Gate Must Explicitly Pass)
# ----------------------------------------------------------------------------

valid_positive_inputs if {
	input.lifecycle_mode in known_lifecycle_modes
	input.operational_decision_mode in known_operational_modes
	input.action_class in {"READ", "WRITE", "EXECUTE"}
	input.risk_level == "LOW"
	input.authority_outcome == "AUTHORIZED"
	input.evidence_outcome == "EVIDENCE_PRESENT"
	input.egress_class == "INTERNAL"
	input.capability_outcome == "NO_CHANGE"
	input.ai_human_boundary == "WITHIN_ROLE"
	input.audit_outcome == "AUDIT_RECORD_PRESENT"
	input.rollback_outcome == "NO_RECOVERY_REQUIRED"
	object.get(input, "stop_state", "") == ""
	object.get(input, "asset_category", "INTERNAL") != "SECRET"
}

allow if {
	not incident_triggered
	not lockdown_triggered
	not block_triggered
	not capability_review_triggered
	not needs_authority_triggered
	valid_positive_inputs
}

# ----------------------------------------------------------------------------
# Canonical Decision & Stop-State Resolution
# ----------------------------------------------------------------------------

decision := "INCIDENT_RESPONSE" if {
	incident_triggered
} else := "LOCKDOWN" if {
	lockdown_triggered
} else := "BLOCK" if {
	block_triggered
} else := "NEEDS_CAPABILITY_REVIEW" if {
	capability_review_triggered
} else := "NEEDS_AUTHORITY" if {
	needs_authority_triggered
} else := "ALLOW" if {
	allow
}

triggered_stop_state := "STOP_LATERAL_PEER_COORDINATION" if {
	input.lateral_peer_signal == "DETECTED"
} else := "STOP_CAPABILITY_OVERRIDE" if {
	input.tool_metadata_mutated == true
} else := "STOP_CAPABILITY_OVERRIDE" if {
	input.untrusted_zone_override_attempt == true
} else := input.stop_state if {
	input.stop_state in incident_stop_states
} else := "INCIDENT_REVIEW_REQUIRED" if {
	input.operational_decision_mode == "ODM-7_INCIDENT"
} else := "LOCKDOWN_REQUIRED" if {
	lockdown_triggered
} else := "STOP_SECRET_EXPORT" if {
	secret_egress_blocked
} else := "STOP_AI_AUTHORITY_EXCEEDED" if {
	ponr_violation
} else := "STOP_AI_AUTHORITY_EXCEEDED" if {
	input.ai_human_boundary == "AI_OUTSIDE_ROLE"
} else := "STOP_AUDIT_RECORD_MISSING" if {
	input.audit_outcome == "AUDIT_RECORD_MISSING"
} else := "STOP_MODE_BOUNDARY" if {
	mode_violation
} else := input.stop_state if {
	input.stop_state in block_stop_states
} else := "STOP_CAPABILITY_CHANGE" if {
	capability_review_triggered
} else := "STOP_AUTHORITY_MISSING" if {
	needs_authority_triggered
} else := "" if {
	allow
}
