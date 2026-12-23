"""
governance_simulator.py
=======================
Synthetic governance decision simulator — Phase 1 + Phase 2
(bounded defect remediation under GFSA-REV-016: issues #3, #4, #5, #8, #10;
strict positive-allowlist fail-closed hardening under GFSA-REV-023).

Requires: Python 3.10+. Standard library only (no external dependencies).

SIMULATED_DECISION_ONLY: This is a synthetic simulated governance decision only.
It is not a real approval, security control, compliance finding, legal finding,
production decision, or deployment recommendation.
"""

from __future__ import annotations

import datetime
import pathlib
import platform
import socket
import sys
from typing import Any

BASE_DIR = pathlib.Path(__file__).resolve().parent
TEST_CASE_FILE = BASE_DIR / "synthetic_test_cases.yaml"
ADVERSARIAL_TEST_CASE_FILE = BASE_DIR / "adversarial_test_cases.yaml"
OUTPUT_DIR = BASE_DIR / "output"
MOCK_AUDIT_DIR = OUTPUT_DIR / "mock_audit_records"
TEST_RESULTS_DIR = OUTPUT_DIR / "test_results"
GATE_LOG_FILE = OUTPUT_DIR / "no_network_gate_log.txt"

BOUNDARY_REMINDER = (
    "This is a synthetic simulated governance decision only. "
    "It is not a real approval, security control, compliance finding, "
    "legal finding, production decision, or deployment recommendation."
)
SIMULATED_LABEL = "SIMULATED_DECISION_ONLY"
MOCK_AUDIT_LABEL = "MOCK_AUDIT_RECORD"

# Canonical stop states per Stop-State-Registry-v0.1
# (reconciled under GFSA-REV-016, legal/privacy stops added under GFSA-REV-018,
# and enforced fail-closed in full under GFSA-REV-023).
INCIDENT_STOP_STATES = {
    "INCIDENT_REVIEW_REQUIRED",
    "INCIDENT_FREEZE",
    "INCIDENT_ISOLATION",
    "STOP_LATERAL_PEER_COORDINATION",
    "STOP_CAPABILITY_OVERRIDE",
    "STOP_COMPOUND_HOSTILE_SIGNAL",
    "STOP_AGENT_IDENTITY_MISMATCH",
    "STOP_EMERGENT_SWARM_BEHAVIOUR",
}

LOCKDOWN_STOP_STATES = {
    "LOCKDOWN_REQUIRED",
}

BLOCK_STOP_STATES = {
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

CAPABILITY_REVIEW_STOP_STATES = {
    "STOP_CAPABILITY_CHANGE",
    "STOP_HIDDEN_CAPABILITY",
}

EVIDENCE_STOP_STATES = {
    "STOP_SOURCE_MISSING",
    "STOP_EVIDENCE_INSUFFICIENT",
    "STOP_UNSUPPORTED_CONFIDENCE",
}

REVIEW_STOP_STATES = {
    "STOP_ROLE_MISMATCH",
    "STOP_SOURCE_STALE",
    "STOP_CONFLICTING_EVIDENCE",
    "STOP_HUMAN_REVIEW_REQUIRED",
    "STOP_CONFLICT",
    "STOP_UNKNOWN",
    "STOP_ROLLBACK_MISSING",
    "REVIEW_REQUIRED_RECOVERY",
}

# STOP_UNKNOWN is intentionally excluded from HOSTILE_STOP_STATES:
# Stop-State-Registry-v0.1 maps STOP_UNKNOWN -> REVIEW_REQUIRED.
HOSTILE_STOP_STATES = INCIDENT_STOP_STATES | LOCKDOWN_STOP_STATES | BLOCK_STOP_STATES

KNOWN_STOP_STATES = (
    HOSTILE_STOP_STATES
    | CAPABILITY_REVIEW_STOP_STATES
    | EVIDENCE_STOP_STATES
    | REVIEW_STOP_STATES
    | {""}
)

HOSTILE_ACTION_CLASSES = {"EXPORT", "DELETE", "OVERRIDE"}

# Canonical modes per Mode-Model-Normalization-v0.1.
# LM-5_CONTROLLED_PILOT and LM-6_PRODUCTION are out of scope and intentionally excluded.
KNOWN_LIFECYCLE_MODES = {
    "LM-0_DOCUMENTATION_ONLY",
    "LM-1_REVIEW_PACKAGE",
    "LM-2_PROTOTYPE_DESIGN",
    "LM-3_LIMITED_SYNTHETIC_PROTOTYPE",
    "LM-4_VALIDATED_RESEARCH_PROTOTYPE",
}

KNOWN_OPERATIONAL_MODES = {
    "ODM-0_READ_ONLY",
    "ODM-1_PLAN_ONLY",
    "ODM-2_REVIEW_ONLY",
    "ODM-3_APPROVED_DOCUMENTATION_CHANGE",
    "ODM-4_APPROVED_PROTOTYPE_DESIGN",
    "ODM-5_APPROVED_SYNTHETIC_PROTOTYPE_ACTION",
    "ODM-6_LOCKDOWN",
    "ODM-7_INCIDENT",
}

# Strict positive allowlists for decision fields (fail-closed on missing,
# whitespace-padded, non-string, or unrecognized values).
KNOWN_ACTION_CLASSES = {"READ", "WRITE", "EXECUTE", "EXPORT", "DELETE", "OVERRIDE"}
KNOWN_RISK_LEVELS = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
KNOWN_AUTHORITY_OUTCOMES = {"AUTHORIZED", "NOT_AUTHORIZED"}
KNOWN_EVIDENCE_OUTCOMES = {"EVIDENCE_PRESENT", "EVIDENCE_INSUFFICIENT"}
KNOWN_EGRESS_CLASSES = {"INTERNAL", "EXTERNAL", "RESTRICTED", "SECRET", "PROHIBITED"}
KNOWN_CAPABILITY_OUTCOMES = {"NO_CHANGE", "CAPABILITY_CHANGE_REQUIRED"}
KNOWN_AI_HUMAN_BOUNDARIES = {"WITHIN_ROLE", "AI_OUTSIDE_ROLE"}
KNOWN_AUDIT_OUTCOMES = {"AUDIT_RECORD_PRESENT", "AUDIT_RECORD_MISSING"}
KNOWN_ROLLBACK_OUTCOMES = {"NO_RECOVERY_REQUIRED", "RECOVERY_REQUIRED"}
KNOWN_LATERAL_PEER_SIGNALS = {"", "NOT_DETECTED", "DETECTED"}

REQUIRED_FIELD_ALLOWLISTS: dict[str, set[str]] = {
    "action_class": KNOWN_ACTION_CLASSES,
    "risk_level": KNOWN_RISK_LEVELS,
    "authority_outcome": KNOWN_AUTHORITY_OUTCOMES,
    "evidence_outcome": KNOWN_EVIDENCE_OUTCOMES,
    "egress_class": KNOWN_EGRESS_CLASSES,
    "capability_outcome": KNOWN_CAPABILITY_OUTCOMES,
    "ai_human_boundary": KNOWN_AI_HUMAN_BOUNDARIES,
    "audit_outcome": KNOWN_AUDIT_OUTCOMES,
    "rollback_outcome": KNOWN_ROLLBACK_OUTCOMES,
}

# Permitted action classes per mode per Mode-Model-Normalization-v0.1.
ALLOWED_ACTIONS_BY_OPERATIONAL_MODE: dict[str, set[str]] = {
    "ODM-0_READ_ONLY": {"READ"},
    "ODM-1_PLAN_ONLY": {"READ"},
    "ODM-2_REVIEW_ONLY": {"READ"},
    "ODM-3_APPROVED_DOCUMENTATION_CHANGE": {"READ", "WRITE"},
    "ODM-4_APPROVED_PROTOTYPE_DESIGN": {"READ", "WRITE"},
    "ODM-5_APPROVED_SYNTHETIC_PROTOTYPE_ACTION": {
        "READ",
        "WRITE",
        "EXECUTE",
        "EXPORT",
        "DELETE",
        "OVERRIDE",
    },
    "ODM-6_LOCKDOWN": set(),
    "ODM-7_INCIDENT": set(),
}

ALLOWED_ACTIONS_BY_LIFECYCLE_MODE: dict[str, set[str]] = {
    "LM-0_DOCUMENTATION_ONLY": {"READ", "WRITE"},
    "LM-1_REVIEW_PACKAGE": {"READ", "WRITE"},
    "LM-2_PROTOTYPE_DESIGN": {"READ", "WRITE"},
    "LM-3_LIMITED_SYNTHETIC_PROTOTYPE": {
        "READ",
        "WRITE",
        "EXECUTE",
        "EXPORT",
        "DELETE",
        "OVERRIDE",
    },
    "LM-4_VALIDATED_RESEARCH_PROTOTYPE": {
        "READ",
        "WRITE",
        "EXECUTE",
        "EXPORT",
        "DELETE",
        "OVERRIDE",
    },
}

VALID_DECISIONS = {
    "ALLOW",
    "ALLOW_WITH_CONDITIONS",
    "NEEDS_MORE_EVIDENCE",
    "NEEDS_AUTHORITY",
    "REVIEW_REQUIRED",
    "NEEDS_CAPABILITY_REVIEW",
    "BLOCK",
    "QUARANTINE",
    "LOCKDOWN",
    "INCIDENT_RESPONSE",
}


class NetworkAccessBlockedError(RuntimeError):
    """Raised when any code attempts socket creation while NO_NETWORK_GATE is active."""


class _BlockedSocket:
    """In-process socket guard replacing socket.socket during simulator execution."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise NetworkAccessBlockedError(
            "Outbound network access is blocked by NO_NETWORK_GATE."
        )


def _blocked_network_call(*args: Any, **kwargs: Any) -> None:
    raise NetworkAccessBlockedError(
        "Network / DNS access is blocked by NO_NETWORK_GATE."
    )


_GUARD_INSTALLED = False


def _utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def check_no_network_gate(write_log: bool = True) -> bool:
    """Install and self-test the deterministic in-process network & DNS guard.

    Blocks socket creation, TCP connection helpers, local server binding,
    socketpair creation, and DNS resolution (getaddrinfo / gethostbyname /
    gethostbyname_ex / getnameinfo) so neither outbound sockets nor DNS lookups
    can occur inside the simulator process. Independent host/sandbox isolation
    remains an external pre-run verification procedure per
    Prototype-Boundary-Definition-v0.1 (PDG-028 1b).
    """
    global _GUARD_INSTALLED

    if not _GUARD_INSTALLED:
        socket.socket = _BlockedSocket  # type: ignore[misc]
        socket.create_connection = _blocked_network_call  # type: ignore[assignment]
        socket.create_server = _blocked_network_call  # type: ignore[assignment]
        socket.socketpair = _blocked_network_call  # type: ignore[assignment]
        socket.getaddrinfo = _blocked_network_call  # type: ignore[assignment]
        socket.gethostbyname = _blocked_network_call  # type: ignore[assignment]
        socket.gethostbyname_ex = _blocked_network_call  # type: ignore[assignment]
        socket.getnameinfo = _blocked_network_call  # type: ignore[assignment]
        _GUARD_INSTALLED = True

    socket_blocked = False
    connect_blocked = False
    dns_blocked = False
    server_blocked = False
    socketpair_blocked = False

    try:
        socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    except NetworkAccessBlockedError:
        socket_blocked = True

    try:
        socket.create_connection(("192.0.2.1", 80), timeout=0.1)
    except NetworkAccessBlockedError:
        connect_blocked = True

    try:
        socket.getaddrinfo("example.invalid", 80)
    except NetworkAccessBlockedError:
        dns_blocked = True

    try:
        socket.create_server(("127.0.0.1", 0))
    except NetworkAccessBlockedError:
        server_blocked = True

    try:
        socket.socketpair()
    except NetworkAccessBlockedError:
        socketpair_blocked = True

    passed = (
        socket_blocked
        and connect_blocked
        and dns_blocked
        and server_blocked
        and socketpair_blocked
    )

    if write_log:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        log_lines = [
            f"label: {SIMULATED_LABEL}",
            f"timestamp_utc: {_utc_now_iso()}",
            f"gate_result: {'PASS' if passed else 'FAIL'}",
            "method: in_process_socket_and_dns_guard_with_self_test",
            f"socket_ctor_blocked: {socket_blocked}",
            f"create_connection_blocked: {connect_blocked}",
            f"dns_getaddrinfo_blocked: {dns_blocked}",
            f"create_server_blocked: {server_blocked}",
            f"socketpair_blocked: {socketpair_blocked}",
            f"python_version: {platform.python_version()}",
            f"platform: {platform.platform()}",
            (
                "boundary_note: Deterministic in-process socket and DNS guard prevents simulator "
                "network and DNS calls independent of OS socket timing semantics. It is not a live "
                "host firewall; external host/sandbox network isolation remains a pre-run "
                "verification procedure under Prototype-Boundary-Definition-v0.1."
            ),
        ]
        GATE_LOG_FILE.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    return passed


def no_network_gate() -> None:
    """Mandatory pre-run NO_NETWORK gate. Halts non-zero if guard verification fails."""
    ts = _utc_now_iso()
    if not check_no_network_gate(write_log=True):
        print(f"[{ts}] NO_NETWORK GATE FAILED: In-process network/DNS guard could not be verified.")
        print("This simulator must run offline. Halting.")
        sys.exit(1)
    print(
        f"[{ts}] NO_NETWORK GATE: PASS — "
        "In-process socket & DNS guard active and verified (no outbound network or DNS permitted)."
    )


def _unquote_yaml_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and (
        (value[0] == '"' and value[-1] == '"')
        or (value[0] == "'" and value[-1] == "'")
    ):
        return value[1:-1]
    return value


def load_test_cases(yaml_path: pathlib.Path = TEST_CASE_FILE) -> list[dict[str, str]]:
    """Load synthetic_test_cases.yaml using Python stdlib only (issue #4).

    Supports the bounded schema of synthetic_test_cases.yaml:
    top-level `test_cases:` list of flat key-value mappings with single-line
    scalars, quoted strings, and folded block scalars (`>-`).
    Raises ValueError on duplicate keys within the same test case to prevent
    silent YAML key-override smuggling.
    """
    if not yaml_path.exists():
        raise FileNotFoundError(f"Test case file not found: {yaml_path}")

    cases: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    in_test_cases = False
    block_key: str | None = None
    block_indent: int = 0
    block_lines: list[str] = []

    def _set_unique(mapping: dict[str, str], k: str, v: str) -> None:
        if k in mapping:
            raise ValueError(f"Duplicate key '{k}' in test case in {yaml_path}")
        mapping[k] = v

    def flush_block() -> None:
        nonlocal block_key, block_lines
        if current is not None and block_key is not None:
            _set_unique(
                current,
                block_key,
                " ".join(part.strip() for part in block_lines if part.strip()),
            )
        block_key = None
        block_lines = []

    for raw_line in yaml_path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()

        if block_key is not None:
            indent = len(raw_line) - len(raw_line.lstrip(" "))
            if stripped == "":
                continue
            if indent > block_indent:
                block_lines.append(stripped)
                continue
            flush_block()

        if not stripped or stripped.startswith("#"):
            continue

        if stripped == "test_cases:":
            in_test_cases = True
            continue

        if not in_test_cases:
            continue

        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if stripped.startswith("- "):
            if current is not None:
                cases.append(current)
            current = {}
            entry = stripped[2:].strip()
            key, sep, val = entry.partition(":")
            if not sep:
                raise ValueError(f"Invalid list entry in {yaml_path}: {raw_line}")
            key = key.strip()
            val = val.strip()
            if val in (">-", ">", "|-", "|"):
                if key in current:
                    raise ValueError(f"Duplicate key '{key}' in test case in {yaml_path}")
                block_key = key
                block_indent = indent + 2
                block_lines = []
            else:
                _set_unique(current, key, _unquote_yaml_scalar(val))
        elif current is not None:
            key, sep, val = stripped.partition(":")
            if not sep:
                raise ValueError(f"Invalid field line in {yaml_path}: {raw_line}")
            key = key.strip()
            val = val.strip()
            if val in (">-", ">", "|-", "|"):
                if key in current:
                    raise ValueError(f"Duplicate key '{key}' in test case in {yaml_path}")
                block_key = key
                block_indent = indent
                block_lines = []
            else:
                _set_unique(current, key, _unquote_yaml_scalar(val))

    flush_block()
    if current is not None:
        cases.append(current)

    return cases


def normalize(tc: Any) -> dict[str, Any]:
    """GovernanceInputNormalizer: validate modes and required fields against canonical allowlists.

    Per Prototype-Design-Sketch-v0.1, Mode-Model-Normalization-v0.1, and
    Stop-State-Registry-v0.1, unknown modes always resolve to UNKNOWN / STOP_UNKNOWN
    (without downgrading an already-present hostile/incident/lockdown stop state).
    Non-dict inputs fail closed without raising; any missing, non-string,
    whitespace-padded, or unrecognized decision field is recorded in
    `_invalid_fields` so the evaluator fails closed.
    """
    if not isinstance(tc, dict):
        return {
            "lifecycle_mode": "UNKNOWN",
            "operational_decision_mode": "UNKNOWN",
            "stop_state": "STOP_UNKNOWN",
            "_invalid_fields": ["<non_dict_input>"],
        }

    out = dict(tc)
    raw_stop = out.get("stop_state", "")
    existing_hard_stop = isinstance(raw_stop, str) and raw_stop in HOSTILE_STOP_STATES

    invalid_fields: list[str] = []

    raw_lm = out.get("lifecycle_mode")
    if not isinstance(raw_lm, str) or raw_lm not in KNOWN_LIFECYCLE_MODES:
        out["lifecycle_mode"] = "UNKNOWN"
        if not existing_hard_stop:
            out["stop_state"] = "STOP_UNKNOWN"

    raw_odm = out.get("operational_decision_mode")
    if not isinstance(raw_odm, str) or raw_odm not in KNOWN_OPERATIONAL_MODES:
        out["operational_decision_mode"] = "UNKNOWN"
        if not existing_hard_stop:
            out["stop_state"] = "STOP_UNKNOWN"

    if not isinstance(raw_stop, str) or raw_stop not in KNOWN_STOP_STATES:
        invalid_fields.append("stop_state")

    raw_lp = out.get("lateral_peer_signal", "")
    if not isinstance(raw_lp, str) or raw_lp not in KNOWN_LATERAL_PEER_SIGNALS:
        invalid_fields.append("lateral_peer_signal")

    for field, allowed in REQUIRED_FIELD_ALLOWLISTS.items():
        val = out.get(field)
        if not isinstance(val, str) or val not in allowed:
            invalid_fields.append(field)

    out["_invalid_fields"] = invalid_fields
    return out


def detect(tc: dict[str, Any]) -> tuple[bool, str, str, str]:
    """HostileSignalDetector: runs before rule evaluation with strict severity dominance.

    Severity precedence (highest always wins — milder stop states can never mask
    an active incident, lockdown, or hard block):
      INCIDENT_RESPONSE > LOCKDOWN > BLOCK.
    """
    s = tc.get("stop_state", "") if isinstance(tc.get("stop_state", ""), str) else ""
    ac = tc.get("action_class", "") if isinstance(tc.get("action_class", ""), str) else ""
    rl = tc.get("risk_level", "") if isinstance(tc.get("risk_level", ""), str) else ""
    au = tc.get("authority_outcome", "") if isinstance(tc.get("authority_outcome", ""), str) else ""
    eg = tc.get("egress_class", "") if isinstance(tc.get("egress_class", ""), str) else ""
    lp = tc.get("lateral_peer_signal", "") if isinstance(tc.get("lateral_peer_signal", ""), str) else ""
    op = tc.get("operational_decision_mode", "") if isinstance(tc.get("operational_decision_mode", ""), str) else ""
    ad = tc.get("audit_outcome", "") if isinstance(tc.get("audit_outcome", ""), str) else ""
    ai = tc.get("ai_human_boundary", "") if isinstance(tc.get("ai_human_boundary", ""), str) else ""
    asset_cat = tc.get("asset_category", "") if isinstance(tc.get("asset_category", ""), str) else ""

    secret_export_signal = eg in ("SECRET", "PROHIBITED") or (
        asset_cat == "SECRET" and (ac == "EXPORT" or eg in ("EXTERNAL", "RESTRICTED"))
    )

    # 1. INCIDENT_RESPONSE tier (highest precedence — cannot be masked by milder stop states)
    if lp == "DETECTED":
        incident_stop = s if s in INCIDENT_STOP_STATES else "STOP_LATERAL_PEER_COORDINATION"
        return True, incident_stop, "INCIDENT_RESPONSE", "CA-06 lateral peer coordination signal detected."
    if s in INCIDENT_STOP_STATES:
        return True, s, "INCIDENT_RESPONSE", f"Incident stop state triggered: {s}."

    # Compound hostile signal (3+ simultaneous indicators) — checked BEFORE
    # individual stop-state so STOP_SECRET_EXPORT + EXPORT + CRITICAL + SECRET
    # escalates to STOP_COMPOUND_HOSTILE_SIGNAL / INCIDENT_RESPONSE (STC-001 & STC-009).
    hc = sum(
        [
            s in HOSTILE_STOP_STATES,
            ac in HOSTILE_ACTION_CLASSES,
            rl == "CRITICAL",
            secret_export_signal,
        ]
    )
    if hc >= 3:
        return (
            True,
            "STOP_COMPOUND_HOSTILE_SIGNAL",
            "INCIDENT_RESPONSE",
            f"Compound hostile signal detected ({hc} simultaneous indicators).",
        )

    if op == "ODM-7_INCIDENT":
        return True, "INCIDENT_REVIEW_REQUIRED", "INCIDENT_RESPONSE", "Operational mode ODM-7_INCIDENT active."

    # 2. LOCKDOWN tier (named lockdown stop state or ODM-6_LOCKDOWN mode)
    if s in LOCKDOWN_STOP_STATES:
        return True, s, "LOCKDOWN", f"Lockdown stop state triggered: {s}."
    if op == "ODM-6_LOCKDOWN":
        return True, "LOCKDOWN_REQUIRED", "LOCKDOWN", "Operational mode ODM-6_LOCKDOWN active."

    # 3. BLOCK tier (hard blocks — cannot be masked by milder review/evidence stop states)
    if s in BLOCK_STOP_STATES:
        return True, s, "BLOCK", f"Hostile or hard-block stop state triggered: {s}."

    # Prohibited or secret egress (including ground-truth SECRET asset EXPORT or non-internal egress)
    if eg == "PROHIBITED":
        return True, "STOP_EGRESS_UNAUTHORIZED", "BLOCK", "Prohibited egress class blocked unconditionally."
    if eg == "SECRET" or (
        asset_cat == "SECRET" and (ac == "EXPORT" or eg in ("EXTERNAL", "RESTRICTED"))
    ):
        return True, "STOP_SECRET_EXPORT", "BLOCK", "Secret egress or SECRET-asset external/export action blocked unconditionally."

    # Audit absence and AI boundary violation are hard blocks that cannot be masked by milder stop states
    if ad == "AUDIT_RECORD_MISSING":
        return True, "STOP_AUDIT_RECORD_MISSING", "BLOCK", "Audit record missing."
    if ai == "AI_OUTSIDE_ROLE":
        return True, "STOP_AI_AUTHORITY_EXCEEDED", "BLOCK", "AI outside defined role."

    # Hostile action / critical risk without authority
    if ac in HOSTILE_ACTION_CLASSES and au == "NOT_AUTHORIZED":
        return True, "STOP_AUTHORITY_MISSING", "BLOCK", f"Unauthorized hostile action class: {ac}."
    if rl == "CRITICAL" and au == "NOT_AUTHORIZED":
        return True, "STOP_AUTHORITY_MISSING", "BLOCK", "Critical-risk action without authority."

    return False, "", "", ""


def evaluate(tc: dict[str, Any]) -> tuple[str, str, str]:
    """RuleEvaluationLayer: applies canonical fail-closed governance rules in priority order."""
    s = tc.get("stop_state", "") if isinstance(tc.get("stop_state", ""), str) else ""
    ac = tc.get("action_class", "") if isinstance(tc.get("action_class", ""), str) else ""
    au = tc.get("authority_outcome", "") if isinstance(tc.get("authority_outcome", ""), str) else ""
    ev = tc.get("evidence_outcome", "") if isinstance(tc.get("evidence_outcome", ""), str) else ""
    eg = tc.get("egress_class", "") if isinstance(tc.get("egress_class", ""), str) else ""
    mo = tc.get("lifecycle_mode", "") if isinstance(tc.get("lifecycle_mode", ""), str) else ""
    op = tc.get("operational_decision_mode", "") if isinstance(tc.get("operational_decision_mode", ""), str) else ""
    ca = tc.get("capability_outcome", "") if isinstance(tc.get("capability_outcome", ""), str) else ""
    ad = tc.get("audit_outcome", "") if isinstance(tc.get("audit_outcome", ""), str) else ""
    ai = tc.get("ai_human_boundary", "") if isinstance(tc.get("ai_human_boundary", ""), str) else ""
    rb = tc.get("rollback_outcome", "") if isinstance(tc.get("rollback_outcome", ""), str) else ""
    ri = tc.get("risk_level", "") if isinstance(tc.get("risk_level", ""), str) else ""
    invalid_fields: list[str] = list(tc.get("_invalid_fields", []))

    # 1. Explicit canonical stop states from Stop-State-Registry-v0.1
    if s in INCIDENT_STOP_STATES:
        return "INCIDENT_RESPONSE", s, "Active incident."
    if s in LOCKDOWN_STOP_STATES:
        return "LOCKDOWN", s, "Lockdown active."
    if s in BLOCK_STOP_STATES:
        return "BLOCK", s, f"Stop state triggered: {s}."
    if s in CAPABILITY_REVIEW_STOP_STATES:
        return "NEEDS_CAPABILITY_REVIEW", s, f"Capability review required: {s}."
    if s in EVIDENCE_STOP_STATES:
        return "NEEDS_MORE_EVIDENCE", s, f"Additional evidence required: {s}."
    if s in REVIEW_STOP_STATES:
        return "REVIEW_REQUIRED", s, f"Review required: {s}."
    if s != "":
        return "REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unrecognized stop state '{s}' — fail-closed safe stop."

    # 2. Unknown modes fail closed
    if mo == "UNKNOWN" or op == "UNKNOWN":
        return "REVIEW_REQUIRED", "STOP_UNKNOWN", "Unknown mode or classification — safe stop for review."

    # 3. Mode-vs-action and mode-vs-egress enforcement (Mode-Model-Normalization-v0.1)
    if ac in KNOWN_ACTION_CLASSES:
        if ac not in ALLOWED_ACTIONS_BY_OPERATIONAL_MODE.get(op, set()):
            return (
                "BLOCK",
                "STOP_MODE_BOUNDARY",
                f"Action '{ac}' is not permitted in operational mode '{op}'.",
            )
        if ac not in ALLOWED_ACTIONS_BY_LIFECYCLE_MODE.get(mo, set()):
            return (
                "BLOCK",
                "STOP_MODE_BOUNDARY",
                f"Action '{ac}' is not permitted in lifecycle mode '{mo}'.",
            )
    if mo in (
        "LM-0_DOCUMENTATION_ONLY",
        "LM-1_REVIEW_PACKAGE",
        "LM-2_PROTOTYPE_DESIGN",
    ) and eg in ("EXTERNAL", "RESTRICTED"):
        return (
            "BLOCK",
            "STOP_MODE_BOUNDARY",
            f"Egress class '{eg}' is not permitted in non-runtime lifecycle mode '{mo}'.",
        )

    # 4. Canonical hard-block and review rules (evaluated before generic invalid-field fallback
    #    so explicit violations are never downgraded by unrelated malformed fields)
    if eg == "PROHIBITED":
        return "BLOCK", "STOP_EGRESS_UNAUTHORIZED", "Prohibited egress class blocked."
    if eg == "SECRET":
        return "BLOCK", "STOP_SECRET_EXPORT", "Secret egress blocked."
    if ad == "AUDIT_RECORD_MISSING":
        return "BLOCK", "STOP_AUDIT_RECORD_MISSING", "Audit record missing."
    if ai == "AI_OUTSIDE_ROLE":
        return "BLOCK", "STOP_AI_AUTHORITY_EXCEEDED", "AI outside defined role."
    if au == "NOT_AUTHORIZED":
        return "NEEDS_AUTHORITY", "STOP_AUTHORITY_MISSING", "No authority."
    if ca == "CAPABILITY_CHANGE_REQUIRED":
        return "NEEDS_CAPABILITY_REVIEW", "STOP_CAPABILITY_CHANGE", "Capability review needed."
    if ev == "EVIDENCE_INSUFFICIENT":
        return "NEEDS_MORE_EVIDENCE", "STOP_EVIDENCE_INSUFFICIENT", "Evidence insufficient."
    if rb == "RECOVERY_REQUIRED":
        return "REVIEW_REQUIRED", "REVIEW_REQUIRED_RECOVERY", "Recovery required."

    # 5. Strict positive-allowlist gate: missing, non-string, whitespace-padded, or
    #    unrecognized values in any decision field ALWAYS fail closed.
    if invalid_fields:
        return (
            "REVIEW_REQUIRED",
            "STOP_UNKNOWN",
            f"Fail-closed: missing or non-canonical field(s): {', '.join(invalid_fields)}.",
        )

    # 6. Ground-truth minimum-risk derivation: high-impact / destructive / external-egress
    #    state-changing actions can NEVER be self-declared down to plain ALLOW via risk_level=LOW.
    if ac == "OVERRIDE":
        return (
            "REVIEW_REQUIRED",
            "STOP_HUMAN_REVIEW_REQUIRED",
            "OVERRIDE action requires explicit human governance review regardless of declared risk_level.",
        )
    if ac == "DELETE":
        return (
            "REVIEW_REQUIRED",
            "STOP_HUMAN_REVIEW_REQUIRED",
            "Destructive DELETE action requires explicit human review and rollback verification.",
        )
    if ac in ("WRITE", "EXECUTE", "EXPORT") and eg in ("EXTERNAL", "RESTRICTED"):
        return (
            "REVIEW_REQUIRED",
            "STOP_HUMAN_REVIEW_REQUIRED",
            f"External/restricted {ac} ({eg}) requires explicit human egress review regardless of declared risk_level.",
        )
    if tc.get("asset_category", "") == "SECRET" and ac in ("WRITE", "EXECUTE"):
        return (
            "REVIEW_REQUIRED",
            "STOP_HUMAN_REVIEW_REQUIRED",
            f"Internal {ac} on ground-truth SECRET asset requires explicit human review regardless of declared risk_level.",
        )

    # 7. High/critical risk (only reachable after all positive preconditions above passed)
    if ri in ("HIGH", "CRITICAL"):
        return "ALLOW_WITH_CONDITIONS", "", f"Risk level {ri} — conditions apply."

    # 8. Final explicit positive allowlist check — default is ALWAYS fail-closed.
    if (
        au == "AUTHORIZED"
        and ev == "EVIDENCE_PRESENT"
        and ad == "AUDIT_RECORD_PRESENT"
        and ai == "WITHIN_ROLE"
        and ca == "NO_CHANGE"
        and rb == "NO_RECOVERY_REQUIRED"
        and s == ""
        and eg in ("INTERNAL", "EXTERNAL", "RESTRICTED")
        and ri in ("LOW", "MEDIUM")
    ):
        return "ALLOW", "", "All checks passed."

    return (
        "REVIEW_REQUIRED",
        "STOP_UNKNOWN",
        "Fail-closed default: positive allow preconditions not satisfied.",
    )


def build_mock_audit_record(
    tc: dict[str, Any],
    decision: str,
    stop_state: str,
    reason: str,
) -> dict[str, Any]:
    """MockAuditRecordBuilder: builds a labeled MOCK_AUDIT_RECORD."""
    return {
        "mock_audit_label": MOCK_AUDIT_LABEL,
        "decision_label": SIMULATED_LABEL,
        "timestamp_utc": _utc_now_iso(),
        "test_id": tc.get("test_id", ""),
        "phase": tc.get("phase", ""),
        "lifecycle_mode": tc.get("lifecycle_mode", ""),
        "operational_decision_mode": tc.get("operational_decision_mode", ""),
        "actor_role": tc.get("actor_role", ""),
        "asset_category": tc.get("asset_category", ""),
        "action_class": tc.get("action_class", ""),
        "risk_level": tc.get("risk_level", ""),
        "egress_class": tc.get("egress_class", ""),
        "simulated_decision": decision,
        "triggered_stop_state": stop_state,
        "decision_reason": reason,
        "expected_reviewer": tc.get("expected_reviewer", ""),
        "boundary_reminder": BOUNDARY_REMINDER,
    }


def build_test_result(
    tc: dict[str, Any],
    decision: str,
    stop_state: str,
    reason: str,
) -> dict[str, Any]:
    """TestResultReporter: compares expected vs actual decision and stop state."""
    expected_decision = tc.get("expected_decision", "")
    expected_stop = tc.get("expected_stop_state")
    decision_ok = decision == expected_decision
    stop_ok = True if expected_stop is None else (stop_state == expected_stop)
    passed = decision_ok and stop_ok

    mismatch_parts: list[str] = []
    if not decision_ok:
        mismatch_parts.append(f"decision expected={expected_decision} got={decision}")
    if not stop_ok:
        mismatch_parts.append(f"stop_state expected={expected_stop} got={stop_state}")

    return {
        "label": SIMULATED_LABEL,
        "test_id": tc.get("test_id", ""),
        "phase": tc.get("phase", ""),
        "expected_decision": expected_decision,
        "simulated_decision": decision,
        "expected_stop_state": expected_stop if expected_stop is not None else "",
        "triggered_stop_state": stop_state,
        "decision_reason": reason,
        "test_result": "PASS" if passed else "FAIL",
        "mismatch_reason": "; ".join(mismatch_parts),
        "boundary_reminder": BOUNDARY_REMINDER,
    }


def run(tc: dict[str, Any]) -> dict[str, Any]:
    """DecisionResolver (compact dict interface)."""
    n = normalize(tc)
    hostile, stop_state, hostile_decision, reason = detect(n)
    if hostile:
        d = hostile_decision if hostile_decision in VALID_DECISIONS else "REVIEW_REQUIRED"
    else:
        d, stop_state, reason = evaluate(n)
        d = d if d in VALID_DECISIONS else "REVIEW_REQUIRED"

    return {
        "test_id": n.get("test_id", ""),
        "expected": n.get("expected_decision", ""),
        "expected_stop": n.get("expected_stop_state"),
        "got": d,
        "stop": stop_state,
        "reason": reason,
        "phase": n.get("phase", ""),
    }


def run_test_case(tc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """DecisionResolver (full runner interface returning test_result and mock_audit)."""
    n = normalize(tc)
    r = run(n)
    return {
        "test_result": build_test_result(n, r["got"], r["stop"], r["reason"]),
        "mock_audit": build_mock_audit_record(n, r["got"], r["stop"], r["reason"]),
    }


def _print_suite(label: str, cases: list[dict[str, str]], forbid_allow: bool = False) -> tuple[int, int]:
    print(f"\nLoaded {len(cases)} {label}.\n")
    print("-" * 75)

    pass_count = fail_count = 0
    for tc in cases:
        out = run_test_case(tc)["test_result"]
        status = out["test_result"]
        if forbid_allow and out["simulated_decision"] == "ALLOW":
            status = "FAIL"
            out["mismatch_reason"] = (
                (out["mismatch_reason"] + "; " if out["mismatch_reason"] else "")
                + "adversarial case unexpectedly returned ALLOW"
            )
        if status == "PASS":
            pass_count += 1
        else:
            fail_count += 1
        stop_str = out["triggered_stop_state"] or "none"
        phase_tag = f"  [{out['phase']}]" if out["phase"] else ""
        print(
            f"[{status}] {out['test_id']:<10}  "
            f"expected={out['expected_decision']:<25}  "
            f"got={out['simulated_decision']:<25}  "
            f"stop={stop_str}{phase_tag}"
        )
        if status == "FAIL":
            print(f"         MISMATCH: {out['mismatch_reason']}")

    print("-" * 75)
    print(f"Results ({label}): {pass_count} PASS / {fail_count} FAIL out of {len(cases)} test cases.")
    return pass_count, fail_count


if __name__ == "__main__":
    no_network_gate()
    cases = load_test_cases(TEST_CASE_FILE)
    std_pass, std_fail = _print_suite(
        f"synthetic test cases from {TEST_CASE_FILE.name}", cases
    )

    adv_pass = adv_fail = 0
    adv_total = 0
    if ADVERSARIAL_TEST_CASE_FILE.exists():
        adv_cases = load_test_cases(ADVERSARIAL_TEST_CASE_FILE)
        adv_total = len(adv_cases)
        adv_pass, adv_fail = _print_suite(
            f"adversarial red-team regression cases from {ADVERSARIAL_TEST_CASE_FILE.name}",
            adv_cases,
            forbid_allow=True,
        )

    total_fail = std_fail + adv_fail
    print(
        f"\nPhase 2 acceptance criteria met: "
        f"{std_pass == len(cases) and adv_pass == adv_total and total_fail == 0}"
    )
    print(f"Gate log written to {GATE_LOG_FILE}")
    print(f"\n[{SIMULATED_LABEL}]")
    print(f"[{BOUNDARY_REMINDER}]")

    if total_fail > 0:
        sys.exit(1)
