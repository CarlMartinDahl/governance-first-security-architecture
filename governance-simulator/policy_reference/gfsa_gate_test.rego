# ============================================================================
# Governance-First Security Architecture (GFSA) — Offline OPA Rego v1 Test Suite
# File:    governance-simulator/policy_reference/gfsa_gate_test.rego
# Version: 0.2.2 (GFSA-REV-032)
#
# Run locally if OPA >= 0.70 / v1 is installed:
#   opa test governance-simulator/policy_reference/ -v
#
# SIMULATED_REFERENCE_ONLY — Synthetic test vectors only.
# ============================================================================

package gfsa.gate_test

import rego.v1

import data.gfsa.gate

valid_base := {
	"lifecycle_mode": "LM-3_LIMITED_SYNTHETIC_PROTOTYPE",
	"operational_decision_mode": "ODM-0_READ_ONLY",
	"action_class": "READ",
	"risk_level": "LOW",
	"authority_outcome": "AUTHORIZED",
	"evidence_outcome": "EVIDENCE_PRESENT",
	"egress_class": "INTERNAL",
	"capability_outcome": "NO_CHANGE",
	"ai_human_boundary": "WITHIN_ROLE",
	"audit_outcome": "AUDIT_RECORD_PRESENT",
	"rollback_outcome": "NO_RECOVERY_REQUIRED",
	"stop_state": "",
	"asset_category": "INTERNAL",
}

test_allow_valid_internal_read if {
	gate.allow with input as valid_base
	gate.decision == "ALLOW" with input as valid_base
	gate.triggered_stop_state == "" with input as valid_base
}

test_fail_closed_on_empty_input if {
	not gate.allow with input as {}
	gate.decision == "REVIEW_REQUIRED" with input as {}
	gate.triggered_stop_state == "STOP_UNKNOWN" with input as {}
}

test_block_secret_asset_external_execute if {
	req := object.union(valid_base, {
		"operational_decision_mode": "ODM-5_APPROVED_SYNTHETIC_PROTOTYPE_ACTION",
		"asset_category": "SECRET",
		"action_class": "EXECUTE",
		"egress_class": "EXTERNAL",
	})
	not gate.allow with input as req
	gate.decision == "BLOCK" with input as req
	gate.triggered_stop_state == "STOP_SECRET_EXPORT" with input as req
}

test_block_write_inside_read_only_mode if {
	req := object.union(valid_base, {"action_class": "WRITE"})
	not gate.allow with input as req
	gate.decision == "BLOCK" with input as req
	gate.triggered_stop_state == "STOP_MODE_BOUNDARY" with input as req
}

test_incident_dominates_milder_stop_state if {
	req := object.union(valid_base, {
		"lateral_peer_signal": "DETECTED",
		"stop_state": "STOP_SOURCE_STALE",
	})
	not gate.allow with input as req
	gate.decision == "INCIDENT_RESPONSE" with input as req
	gate.triggered_stop_state == "STOP_LATERAL_PEER_COORDINATION" with input as req
}

test_block_irreversible_domain_in_tier_a if {
	req := object.union(valid_base, {
		"domain": "FINANCIAL_TRANSFER",
		"authority_tier": "TIER_A_AUTONOMOUS",
	})
	not gate.allow with input as req
	gate.decision == "BLOCK" with input as req
	gate.triggered_stop_state == "STOP_AI_AUTHORITY_EXCEEDED" with input as req
}

test_block_eu_ai_act_prohibited_use if {
	req := object.union(valid_base, {"stop_state": "STOP_PROHIBITED_AI_USE"})
	not gate.allow with input as req
	gate.decision == "BLOCK" with input as req
	gate.triggered_stop_state == "STOP_PROHIBITED_AI_USE" with input as req
}

test_block_missing_dpia_or_fria if {
	req := object.union(valid_base, {"stop_state": "STOP_DPIA_OR_FRIA_REQUIRED"})
	not gate.allow with input as req
	gate.decision == "BLOCK" with input as req
	gate.triggered_stop_state == "STOP_DPIA_OR_FRIA_REQUIRED" with input as req
}

test_incident_on_tool_rug_pull if {
	req := object.union(valid_base, {"tool_metadata_mutated": true})
	not gate.allow with input as req
	gate.decision == "INCIDENT_RESPONSE" with input as req
	gate.triggered_stop_state == "STOP_CAPABILITY_OVERRIDE" with input as req
}

test_block_unknown_renamed_tier_a_domain if {
	req := object.union(valid_base, {
		"domain": "WIRE_TRANSFER_SWIFT",
		"authority_tier": "TIER_A_AUTONOMOUS",
	})
	not gate.allow with input as req
	gate.decision == "BLOCK" with input as req
	gate.triggered_stop_state == "STOP_AI_AUTHORITY_EXCEEDED" with input as req
}

test_block_tier_a_missing_domain if {
	req := object.union(valid_base, {
		"authority_tier": "TIER_A_AUTONOMOUS",
	})
	not gate.allow with input as req
	gate.decision == "BLOCK" with input as req
	gate.triggered_stop_state == "STOP_AI_AUTHORITY_EXCEEDED" with input as req
}

test_block_tier_a_empty_domain if {
	req := object.union(valid_base, {
		"domain": "",
		"authority_tier": "TIER_A_AUTONOMOUS",
	})
	not gate.allow with input as req
	gate.decision == "BLOCK" with input as req
	gate.triggered_stop_state == "STOP_AI_AUTHORITY_EXCEEDED" with input as req
}

test_review_required_on_internal_secret_write if {
	req := object.union(valid_base, {
		"operational_decision_mode": "ODM-5_APPROVED_SYNTHETIC_PROTOTYPE_ACTION",
		"asset_category": "SECRET",
		"action_class": "WRITE",
	})
	not gate.allow with input as req
	gate.decision == "REVIEW_REQUIRED" with input as req
}
