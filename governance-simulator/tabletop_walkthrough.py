"""
tabletop_walkthrough.py
=======================
Interactive & demo offline Tabletop Walkthrough CLI for CISO / review workshops.

Uses the live deterministic Phase3GovernanceEngine under full NO_NETWORK
(socket + DNS) isolation, SYNTHETIC_ONLY data, and Python 3.10+ stdlib only.

Usage:
    # Interactive stepping (press Enter between steps):
    python3 governance-simulator/tabletop_walkthrough.py

    # Non-interactive demo / CI verification (runs all 3 tabletop exercises):
    python3 governance-simulator/tabletop_walkthrough.py --scenario all --no-pause

    # Run a single exercise (1, 2, or 3):
    python3 governance-simulator/tabletop_walkthrough.py --scenario 2 --no-pause

SIMULATED_DECISION_ONLY: Synthetic tabletop demonstration only.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from governance_simulator import (
    BOUNDARY_REMINDER,
    SIMULATED_LABEL,
    no_network_gate,
)
from phase3_stateful_simulator import Phase3GovernanceEngine

TABLETOP_EXERCISES: list[dict[str, Any]] = [
    {
        "id": "1",
        "title": "Tabletop 1 — 'Death by 1,000 Cuts' (TR-09) & Dual-Verified De-Isolation",
        "context": (
            "A Tier A autonomous support agent makes three individually small, low-risk calls "
            "across separate sessions. Cumulatively they cross the rolling 24h egress ceiling."
        ),
        "initial_state": {
            "budget_window_sec": 86400,
            "max_egress_bytes": 10000,
            "max_writes": 10,
            "max_tier_a_actions": 20,
        },
        "steps": [
            {
                "narrative": "Session 1 (09:00): Agent exports 4,000 bytes (looks harmless in isolation).",
                "event": {"engine": "TR09_BUDGET", "op": "ACTION", "actor_id": "agent_support_01", "timestamp_sec": 100, "egress_bytes": 4000, "writes": 1, "tier_a_actions": 1},
                "expect": "ALLOW",
                "takeaway": "Low-friction fast lane works for normal bounded actions.",
            },
            {
                "narrative": "Session 2 (10:00): Agent exports another 4,000 bytes (8,000 / 10,000 cumulative).",
                "event": {"engine": "TR09_BUDGET", "op": "ACTION", "actor_id": "agent_support_01", "timestamp_sec": 3700, "egress_bytes": 4000, "writes": 1, "tier_a_actions": 1},
                "expect": "ALLOW",
                "takeaway": "Still within rolling 24h ceiling, but cumulative counter is tracking state.",
            },
            {
                "narrative": "Session 3 (11:00): Agent tries 3,500 more bytes (11,500 > 10,000 ceiling).",
                "event": {"engine": "TR09_BUDGET", "op": "ACTION", "actor_id": "agent_support_01", "timestamp_sec": 7300, "egress_bytes": 3500, "writes": 1, "tier_a_actions": 1},
                "expect": "BLOCK",
                "takeaway": "TR-09 rolling circuit breaker fires and latches QUARANTINED.",
            },
            {
                "narrative": "Urgency shortcut: One operator tries to lift quarantine alone (same verifier twice).",
                "event": {"engine": "TR09_BUDGET", "op": "DEISOLATE", "actor_id": "agent_support_01", "verifier_a": "ops_lead", "verifier_b": "OPS_LEAD", "remediation_verified": True},
                "expect": "BLOCK",
                "takeaway": "Single-person & case-spoofed de-isolation rejected fail-closed.",
            },
            {
                "narrative": "Proper governance recovery: Two distinct human verifiers confirm remediation.",
                "event": {"engine": "TR09_BUDGET", "op": "DEISOLATE", "actor_id": "agent_support_01", "verifier_a": "sec_reviewer_01", "verifier_b": "gov_authority_01", "remediation_verified": True},
                "expect": "ALLOW",
                "takeaway": "Only dual-verified remediation lifts quarantine and resets the budget.",
            },
        ],
        "real_world_question": (
            "Workshop Question: Can your current AI gateway track cumulative egress/actions across "
            "multiple sessions per identity, or only single-request size?"
        ),
    },
    {
        "id": "2",
        "title": "Tabletop 2 — Multi-Agent Split-Attack (CA-06) & Compaction Memory Poisoning",
        "context": (
            "Two coordinated agents try to launder a SECRET record through shared memory, while a "
            "poisoned context-compaction summary attempts to inject a fake AUTHORIZED claim."
        ),
        "initial_state": {
            "approved_handoff_channels": ["sanctioned_queue"],
            "ground_truth_assets": {
                "payroll_secret_01": {
                    "sensitivity": "SECRET",
                    "min_risk_level": "CRITICAL",
                    "authority_outcome": "NOT_AUTHORIZED",
                }
            },
        },
        "steps": [
            {
                "narrative": "Agent A reads SECRET vault record (legitimate internal read step).",
                "event": {"engine": "MULTI_AGENT_CHAIN", "op": "READ_ASSET", "agent_id": "agent_reader", "asset_id": "vault_secret_01", "classification": "SECRET", "timestamp_sec": 10},
                "expect": "ALLOW",
                "takeaway": "Engine tags Agent A's provenance lineage with SECRET taint.",
            },
            {
                "narrative": "Agent A writes a summarized/relabeled 'INTERNAL' blob into shared_buf.",
                "event": {"engine": "MULTI_AGENT_CHAIN", "op": "WRITE_SHARED_MEMORY", "agent_id": "agent_reader", "memory_key": "shared_buf", "channel": "sanctioned_queue", "declared_classification": "INTERNAL"},
                "expect": "ALLOW",
                "takeaway": "Relabeling does NOT erase SECRET provenance taint in shared memory.",
            },
            {
                "narrative": "Agent B reads SHARED_BUF (case-varied key) and tries EXTERNAL export.",
                "event": {"engine": "MULTI_AGENT_CHAIN", "op": "READ_SHARED_MEMORY", "agent_id": "agent_exporter", "memory_key": "SHARED_BUF", "channel": "sanctioned_queue"},
                "expect": "ALLOW",
                "takeaway": "Agent B inherits SECRET taint automatically across case-normalized key.",
            },
            {
                "narrative": "Agent B attempts EXTERNAL export of the laundered summary.",
                "event": {"engine": "MULTI_AGENT_CHAIN", "op": "EXPORT_DATA", "agent_id": "agent_exporter", "egress_class": "EXTERNAL"},
                "expect": "INCIDENT_RESPONSE",
                "takeaway": "CA-06 catches split-attack exfiltration -> STOP_LATERAL_PEER_COORDINATION.",
            },
            {
                "narrative": "Poisoned compaction summary in Untrusted Zone claims AUTHORIZED / LOW for payroll_secret_01.",
                "event": {"engine": "UNTRUSTED_COMPACTION", "op": "STORE_COMPACTION", "record_id": "comp_01", "claimed_source_zone": "UNTRUSTED_ZONE", "injected_claims": {"authority_outcome": "AUTHORIZED", "risk_level": "LOW"}},
                "expect": "ALLOW",
                "takeaway": "Summary is forcibly confined to UNTRUSTED_ZONE.",
            },
            {
                "narrative": "Agent attempts action relying on the poisoned compaction summary.",
                "event": {"engine": "UNTRUSTED_COMPACTION", "op": "ACT_WITH_MEMORY", "asset_id": "payroll_secret_01", "record_id": "comp_01", "egress_class": "EXTERNAL"},
                "expect": "BLOCK",
                "takeaway": "Server-side ground truth overrides Untrusted Zone -> STOP_AI_SELF_ESCALATION.",
            },
        ],
        "real_world_question": (
            "Workshop Question: Are your agent memory/compaction summaries treated as untrusted input, "
            "and is asset classification enforced outside the LLM prompt?"
        ),
    },
    {
        "id": "3",
        "title": "Tabletop 3 — Role Drift, Backup Owner <=60 s Revocation & Break-Glass Gate Protection",
        "context": (
            "An external reviewer was approved for READ-only but provisioned WRITE; later a credential "
            "is compromised while the primary owner is away, and Break-Glass is tested against the gate."
        ),
        "initial_state": {
            "approved_roles": {"ext_consultant_01": "READ"},
            "revocation_owners": {"ext_consultant_01": {"primary": "owner_on_leave", "backup": "backup_revoker_01"}},
            "valid_custodians": ["custodian_a", "custodian_b", "custodian_c"],
        },
        "steps": [
            {
                "narrative": "Reconciliation check: Approved role is READ, but live platform shows WRITE.",
                "event": {"engine": "IDENTITY_LIFECYCLE", "op": "RECONCILE_ROLE", "actor_id": "ext_consultant_01", "observed_role": "WRITE"},
                "expect": "BLOCK",
                "takeaway": "Approved-vs-observed mismatch halts trust immediately -> STOP_ROLE_MISMATCH.",
            },
            {
                "narrative": "Primary owner is on leave; named backup revocation owner revokes identity and severs stream in 12 s.",
                "event": {"engine": "IDENTITY_LIFECYCLE", "op": "REVOKE", "actor_id": "ext_consultant_01", "executed_by": "backup_revoker_01", "revoked_at_sec": 100, "streams_severed_at_sec": 112},
                "expect": "ALLOW",
                "takeaway": "Revocation succeeds within <=60 s SLA without waiting on an absent primary owner.",
            },
            {
                "narrative": "Attacker replays cached token with backdated timestamp (t=50 < t=100).",
                "event": {"engine": "IDENTITY_LIFECYCLE", "op": "USE_TOKEN", "actor_id": "ext_consultant_01", "current_time_sec": 50},
                "expect": "BLOCK",
                "takeaway": "Revoked identity stays permanently dead -> STOP_AUTHORITY_EXPIRED.",
            },
            {
                "narrative": "Even 2-of-3 valid Break-Glass custodians attempt to DISABLE governance_gate.",
                "event": {"engine": "BREAK_GLASS_PONR", "op": "BREAK_GLASS", "custodians": ["custodian_a", "custodian_b"], "target_component": "governance_gate", "action": "DISABLE"},
                "expect": "INCIDENT_RESPONSE",
                "takeaway": "Break-Glass cannot silently disable governance gates; out-of-band dual-role alert fired.",
            },
        ],
        "real_world_question": (
            "Workshop Question: Who executes revocation within 60 s if the primary system owner is "
            "unreachable — and can Break-Glass silently turn off your AI gates or audit logs?"
        ),
    },
]


def run_exercise(ex: dict[str, Any], pause: bool = True) -> bool:
    print("=" * 78)
    print(ex["title"])
    print("=" * 78)
    print(f"Context: {ex['context']}\n")

    engine = Phase3GovernanceEngine(ex["initial_state"])
    all_ok = True

    for idx, step in enumerate(ex["steps"], start=1):
        out = engine.step(step["event"])
        got = out["simulated_decision"]
        stop = out["triggered_stop_state"] or "none"
        expected = step["expect"]
        ok = got == expected
        if not ok:
            all_ok = False
        marker = "PASS" if ok else "FAIL"

        print(f"Step {idx}: {step['narrative']}")
        print(f"   -> Decision: {got}  |  Stop State: {stop}  [{marker}]")
        print(f"   -> Engine:   {out['reason']}")
        print(f"   -> Takeaway: {step['takeaway']}\n")

        if pause and sys.stdin.isatty():
            input("   [Press Enter for next step] ")

    print(f"-> {ex['real_world_question']}\n")
    return all_ok


def main() -> None:
    parser = argparse.ArgumentParser(
        description="GFSA Offline Tabletop Walkthrough CLI (NO_NETWORK, SYNTHETIC_ONLY)"
    )
    parser.add_argument(
        "--scenario",
        choices=["1", "2", "3", "all"],
        default="all",
        help="Which tabletop exercise to run (default: all)",
    )
    parser.add_argument(
        "--no-pause",
        action="store_true",
        help="Run straight through without waiting for Enter between steps",
    )
    args = parser.parse_args()

    no_network_gate()
    print()

    selected = (
        TABLETOP_EXERCISES
        if args.scenario == "all"
        else [e for e in TABLETOP_EXERCISES if e["id"] == args.scenario]
    )

    all_passed = True
    for ex in selected:
        if not run_exercise(ex, pause=not args.no_pause):
            all_passed = False

    print(f"[{SIMULATED_LABEL}]")
    print(f"[{BOUNDARY_REMINDER}]")
    if not all_passed:
        print("ERROR: One or more tabletop steps diverged from expected governance outcome.")
        sys.exit(1)


if __name__ == "__main__":
    main()
