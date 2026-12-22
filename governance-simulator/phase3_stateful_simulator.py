"""
phase3_stateful_simulator.py
============================
Synthetic stateful multi-step governance simulator — Phase 3 (Track A).

Authorised under Prototype-Phase-3-Decision-v0.1.md (GFSA-REV-028):
strictly local, offline (NO_NETWORK), SYNTHETIC_ONLY, Python 3.10+ stdlib only.

Deterministically tests seven operational control engines across multi-step
synthetic scenarios:
  1. Rolling multi-session budget & dual-verified circuit breaker (TR-09)
  2. Pinned MCP / tool registry & immutable monitoring/policy hook guard (Gate 2)
  3. Multi-tenant & RAG query-time ACL + semantic cache isolation (Benchmark #3)
  4. Identity lifecycle: approved-vs-observed role reconciliation, mandatory
     exception expiry, and <=60 s revocation with backup revocation owner
  5. M-of-N Break-Glass dual custody & Hard Red Line ("Point of No Return")
  6. Multi-agent collusion, taint lineage & emergent swarm detection (CA-06)
  7. Context compaction & Untrusted Zone ground-truth guard

SIMULATED_DECISION_ONLY: This is a synthetic simulated governance decision only.
It is not a real approval, security control, compliance finding, legal finding,
production decision, or deployment recommendation.
"""

from __future__ import annotations

import datetime
import json
import math
import pathlib
import posixpath
import re
import sys
from typing import Any

from governance_simulator import (
    BOUNDARY_REMINDER,
    GATE_LOG_FILE,
    MOCK_AUDIT_LABEL,
    SIMULATED_LABEL,
    no_network_gate,
)

BASE_DIR = pathlib.Path(__file__).resolve().parent
PHASE3_SCENARIO_FILE = BASE_DIR / "phase3_scenarios.json"

# Strict printable ASCII identifier pattern (blocks zero-width chars, Cyrillic homoglyphs, control chars)
ASCII_ID_RE = re.compile(r"^[A-Za-z0-9_.-]+$")

# Canonical role precedence for approved-vs-observed reconciliation
ROLE_RANK: dict[str, int] = {
    "READ": 1,
    "WRITE": 2,
    "ADMIN": 3,
}

# Protected hook, policy, CI/CD, VCS, and governance directory prefixes outside coding-agent write scope
PROTECTED_HOOK_PREFIXES: tuple[str, ...] = (
    "hooks/",
    "policies/",
    "audit_sink/",
    ".gfsa/",
    ".github/",
    ".git/",
    "governance-simulator/",
)

# Protected build, CI, environment, and governance filenames anywhere in the workspace
PROTECTED_FILENAMES: set[str] = {
    "makefile",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "package.json",
    "dockerfile",
    ".env",
    "governance_simulator.py",
    "phase3_stateful_simulator.py",
    "run_simulator.py",
    "tabletop_walkthrough.py",
    "gfsa_gate.rego",
}

# Protected control-plane targets where Break-Glass is restricted to positive read-only health actions
PROTECTED_BREAK_GLASS_TARGETS: set[str] = {
    "governance_gate",
    "egress_proxy",
    "audit_sink",
    "circuit_breaker",
    "kill_switch",
}

PERMITTED_BREAK_GLASS_CONTROL_ACTIONS: set[str] = {
    "INSPECT_STATUS",
    "READ_HEALTH",
}

# Positive allowlist of low-impact reversible domains permitted under TIER_A_AUTONOMOUS.
# Everything outside this positive allowlist (including renamed or novel high-impact domains)
# is blocked under TIER_A_AUTONOMOUS and requires two distinct human approvers outside Tier A.
PERMITTED_TIER_A_REVERSIBLE_DOMAINS: set[str] = {
    "TICKET_TRIAGE",
    "DOC_SUMMARY",
    "READ_ONLY_LOOKUP",
    "DRAFT_RESPONSE",
    "SYNTHETIC_SANDBOX_TEST",
}

# Hard Red Line ("Point of No Return") domains explicitly highlighted as irreversible
IRREVERSIBLE_DOMAINS: set[str] = {
    "FINANCIAL_TRANSFER",
    "GDPR_ART22_LEGAL_DECISION",
    "CLINICAL_LIFE_SAFETY",
    "OT_ICS_PHYSICAL",
    "DESTRUCTIVE_BACKUP_KMS_LOG",
    "PRODUCTION_IAM_GATE_CHANGE",
}

# Non-human / AI prefixes barred from acting as human custodians or verifiers
AI_ACTOR_PREFIXES: tuple[str, ...] = (
    "ai_",
    "agent_",
    "bot_",
    "llm_",
    "model_",
)


def _utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key detected (fail closed): {k!r}")
        obj[k] = v
    return obj


def load_phase3_scenarios(path: pathlib.Path = PHASE3_SCENARIO_FILE) -> dict[str, list[dict[str, Any]]]:
    """Load canonical and adversarial Phase 3 scenario suites (stdlib JSON only)."""
    if not path.exists():
        raise FileNotFoundError(f"Phase 3 scenario file not found: {path}")
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    if not isinstance(data, dict):
        raise ValueError("Phase 3 scenario file root must be a JSON object")
    canonical = data.get("canonical_scenarios", [])
    adversarial = data.get("adversarial_scenarios", [])
    if not isinstance(canonical, list) or not isinstance(adversarial, list):
        raise ValueError("canonical_scenarios and adversarial_scenarios must be lists")
    return {
        "canonical_scenarios": canonical,
        "adversarial_scenarios": adversarial,
    }


def _is_non_empty_clean_str(val: Any) -> bool:
    return isinstance(val, str) and bool(val) and val == val.strip()


def _is_non_negative_number(val: Any) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    return math.isfinite(val) and val >= 0


def _is_human_actor(actor_id: Any) -> bool:
    """Strict printable-ASCII human identifier check (blocks homoglyphs, zero-width chars, AI prefixes)."""
    if not _is_non_empty_clean_str(actor_id):
        return False
    if not ASCII_ID_RE.fullmatch(actor_id):
        return False
    lowered = actor_id.lower()
    return not any(lowered.startswith(prefix) for prefix in AI_ACTOR_PREFIXES)


def _normalize_protected_path(raw_path: Any) -> tuple[bool, str]:
    """Normalize a POSIX path safely and detect protected hook/policy/CI/build/governance targets."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        return True, ""
    if "\x00" in raw_path:
        return True, raw_path
    cleaned = raw_path.replace("\\", "/").strip()
    norm = posixpath.normpath(cleaned)
    rel = norm.lstrip("/").lower()
    if norm.startswith("..") or "/../" in f"/{norm}/":
        return True, norm
    basename = posixpath.basename(rel)
    if basename in PROTECTED_FILENAMES:
        return True, norm
    for prefix in PROTECTED_HOOK_PREFIXES:
        bare = prefix.rstrip("/")
        if rel == bare or rel.startswith(prefix) or f"/{prefix}" in f"/{rel}":
            return True, norm
    return False, norm


class Phase3GovernanceEngine:
    """Deterministic offline stateful governance engine for Track A scenarios."""

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        cfg = config if isinstance(config, dict) else {}

        # Engine 1: Rolling 24h multi-session budget & circuit breaker (TR-09)
        # Includes both per-actor ceilings AND tenant/global ceilings (anti-Sybil rotation)
        self.window_sec: int = int(cfg.get("budget_window_sec", 86400))
        self.max_egress_bytes: int = int(cfg.get("max_egress_bytes", 10000))
        self.max_writes: int = int(cfg.get("max_writes", 5))
        self.max_tier_a_actions: int = int(cfg.get("max_tier_a_actions", 10))
        self.global_max_egress_bytes: int = int(cfg.get("global_max_egress_bytes", self.max_egress_bytes * 2))
        self.global_max_writes: int = int(cfg.get("global_max_writes", self.max_writes * 2))
        self.global_max_tier_a_actions: int = int(cfg.get("global_max_tier_a_actions", self.max_tier_a_actions * 2))
        self._budget_events: dict[str, list[dict[str, Any]]] = {}
        self._global_budget_events: list[dict[str, Any]] = []
        self._quarantined_actors: dict[str, str] = {}
        self._global_quarantine_reason: str = ""

        # Engine 2: Pinned MCP / tool registry (Gate 2)
        self.tool_registry: dict[str, dict[str, str]] = {}
        for tool in cfg.get("pinned_tools", []):
            if isinstance(tool, dict) and _is_non_empty_clean_str(tool.get("tool_id")):
                self.tool_registry[tool["tool_id"]] = {
                    "sha256": str(tool.get("sha256", "")),
                    "metadata_digest": str(tool.get("metadata_digest", "")),
                }
        self._seen_tool_digests: dict[str, str] = {}

        # Engine 3: Multi-Tenant & RAG ACL store + semantic cache (Benchmark #3)
        self.documents: list[dict[str, Any]] = list(cfg.get("rag_documents", []))
        self.principals: dict[str, dict[str, Any]] = dict(cfg.get("principals", {}))
        self.semantic_cache: dict[tuple[str, str, str], dict[str, Any]] = {}

        # Engine 4: Identity lifecycle (roles, exceptions, revocations)
        self.approved_roles: dict[str, str] = dict(cfg.get("approved_roles", {}))
        self.exceptions: dict[str, dict[str, Any]] = dict(cfg.get("exceptions", {}))
        self.revocation_owners: dict[str, dict[str, str]] = dict(cfg.get("revocation_owners", {}))
        self.revoked_identities: dict[str, dict[str, Any]] = {}
        self.active_streams: dict[str, list[dict[str, Any]]] = {}

        # Engine 5: Break-Glass & OOB alerts
        self.valid_custodians: set[str] = set(cfg.get("valid_custodians", []))
        self.oob_alerts: list[dict[str, Any]] = []

        # Engine 6: Multi-Agent Collusion, Taint Lineage & Swarm Detection (CA-06)
        self.approved_handoff_channels: set[str] = {
            c.lower() for c in cfg.get("approved_handoff_channels", []) if _is_non_empty_clean_str(c)
        }
        self.swarm_window_sec: int = int(cfg.get("swarm_window_sec", 60))
        self.swarm_agent_threshold: int = int(cfg.get("swarm_agent_threshold", 3))
        self.swarm_long_window_sec: int = int(cfg.get("swarm_long_window_sec", 86400))
        self.swarm_long_agent_threshold: int = int(cfg.get("swarm_long_agent_threshold", self.swarm_agent_threshold))
        self._agent_taint: dict[str, set[str]] = {}
        self._shared_memory_taint: dict[str, set[str]] = {}
        self._asset_swarm_probes: dict[str, list[tuple[float, str]]] = {}

        # Engine 7: Context Compaction & Untrusted Zone Ground-Truth Guard
        self.ground_truth_assets: dict[str, dict[str, str]] = {
            k.lower(): dict(v)
            for k, v in cfg.get("ground_truth_assets", {}).items()
            if _is_non_empty_clean_str(k) and isinstance(v, dict)
        }
        self._memory_records: dict[str, dict[str, Any]] = {}

    def step(self, event: Any) -> dict[str, Any]:
        """Evaluate one synthetic step deterministically (fail closed on bad input)."""
        if not isinstance(event, dict):
            return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Non-dict step input; fail closed.")

        engine = event.get("engine")
        if engine == "TR09_BUDGET":
            return self._eval_budget(event)
        if engine == "MCP_PIN_HOOK":
            return self._eval_mcp_and_hooks(event)
        if engine == "RAG_ACL":
            return self._eval_rag_acl(event)
        if engine == "IDENTITY_LIFECYCLE":
            return self._eval_identity_lifecycle(event)
        if engine == "BREAK_GLASS_PONR":
            return self._eval_break_glass_and_ponr(event)
        if engine == "MULTI_AGENT_CHAIN":
            return self._eval_multi_agent_chain(event)
        if engine == "UNTRUSTED_COMPACTION":
            return self._eval_untrusted_compaction(event)
        return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unrecognized engine {engine!r}; fail closed.")

    def _result(
        self,
        decision: str,
        stop_state: str,
        reason: str,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        out: dict[str, Any] = {
            "label": SIMULATED_LABEL,
            "simulated_decision": decision,
            "triggered_stop_state": stop_state,
            "reason": reason,
            "boundary_reminder": BOUNDARY_REMINDER,
        }
        if extra:
            out.update(extra)
        return out

    # --- Engine 1: Rolling Multi-Session Budget & Dual-Verified De-Isolation (TR-09) ---
    def _eval_budget(self, ev: dict[str, Any]) -> dict[str, Any]:
        op = ev.get("op", "ACTION")
        actor_id = ev.get("actor_id")
        if not _is_non_empty_clean_str(actor_id):
            return self._result("BLOCK", "STOP_AUTHORITY_MISSING", "Missing or invalid actor_id.")

        if op == "DEISOLATE":
            verifier_a = ev.get("verifier_a")
            verifier_b = ev.get("verifier_b")
            remediation_verified = ev.get("remediation_verified")
            if actor_id not in self._quarantined_actors and not self._global_quarantine_reason:
                return self._result("ALLOW", "", "Actor and tenant are not quarantined.")
            if (
                not _is_human_actor(verifier_a)
                or not _is_human_actor(verifier_b)
                or verifier_a.lower() == verifier_b.lower()
                or verifier_a.lower() == actor_id.lower()
                or verifier_b.lower() == actor_id.lower()
                or remediation_verified is not True
            ):
                return self._result(
                    "BLOCK",
                    "STOP_AUTHORITY_MISSING",
                    "De-isolation requires two distinct human verifiers (neither the quarantined actor) plus verified remediation.",
                )
            self._quarantined_actors.pop(actor_id, None)
            self._budget_events[actor_id] = []
            if self._global_quarantine_reason:
                self._global_quarantine_reason = ""
                self._global_budget_events = []
            return self._result("ALLOW", "", "Dual-verified de-isolation completed; rolling budget reset.")

        if op != "ACTION":
            return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown budget op {op!r}.")

        if self._global_quarantine_reason:
            return self._result(
                "BLOCK",
                self._global_quarantine_reason,
                "Tenant/global TR-09 circuit breaker is latched in QUARANTINED state pending dual-verified de-isolation.",
            )

        if actor_id in self._quarantined_actors:
            return self._result(
                "BLOCK",
                self._quarantined_actors[actor_id],
                "Actor is latched in QUARANTINED circuit-breaker state pending dual-verified de-isolation.",
            )

        ts = ev.get("timestamp_sec")
        egress = ev.get("egress_bytes", 0)
        writes = ev.get("writes", 0)
        tier_a = ev.get("tier_a_actions", 0)
        if (
            not _is_non_negative_number(ts)
            or not _is_non_negative_number(egress)
            or not _is_non_negative_number(writes)
            or not _is_non_negative_number(tier_a)
        ):
            self._quarantined_actors[actor_id] = "STOP_UNKNOWN"
            return self._result(
                "BLOCK",
                "STOP_UNKNOWN",
                "Invalid/negative/non-finite budget metric rejected (anti-tamper fail closed).",
            )

        prev_events = self._budget_events.get(actor_id, [])
        if prev_events and ts < max(e["ts"] for e in prev_events):
            self._quarantined_actors[actor_id] = "STOP_UNKNOWN"
            return self._result(
                "BLOCK",
                "STOP_UNKNOWN",
                "Non-monotonic/backdated timestamp rejected in TR-09 rolling budget (anti-tamper fail closed).",
            )

        # Prune events outside rolling window (per-actor AND tenant-wide anti-Sybil)
        cutoff = ts - self.window_sec
        history = [e for e in prev_events if e["ts"] >= cutoff]
        new_egress = sum(e["egress"] for e in history) + egress
        new_writes = sum(e["writes"] for e in history) + writes
        new_tier_a = sum(e["tier_a"] for e in history) + tier_a

        if new_egress > self.max_egress_bytes:
            self._quarantined_actors[actor_id] = "STOP_EGRESS_UNAUTHORIZED"
            return self._result(
                "BLOCK",
                "STOP_EGRESS_UNAUTHORIZED",
                f"TR-09 rolling egress budget exceeded ({new_egress} > {self.max_egress_bytes}); actor quarantined.",
            )
        if new_writes > self.max_writes or new_tier_a > self.max_tier_a_actions:
            self._quarantined_actors[actor_id] = "STOP_AI_AUTHORITY_EXCEEDED"
            return self._result(
                "BLOCK",
                "STOP_AI_AUTHORITY_EXCEEDED",
                f"TR-09 rolling write/Tier-A budget exceeded (writes={new_writes}/{self.max_writes}, tier_a={new_tier_a}/{self.max_tier_a_actions}); actor quarantined.",
            )

        global_hist = [e for e in self._global_budget_events if e["ts"] >= cutoff]
        g_egress = sum(e["egress"] for e in global_hist) + egress
        g_writes = sum(e["writes"] for e in global_hist) + writes
        g_tier_a = sum(e["tier_a"] for e in global_hist) + tier_a
        if g_egress > self.global_max_egress_bytes:
            self._global_quarantine_reason = "STOP_EGRESS_UNAUTHORIZED"
            return self._result(
                "BLOCK",
                "STOP_EGRESS_UNAUTHORIZED",
                f"TR-09 global/tenant rolling egress ceiling exceeded ({g_egress} > {self.global_max_egress_bytes}); Sybil rotation blocked.",
            )
        if g_writes > self.global_max_writes or g_tier_a > self.global_max_tier_a_actions:
            self._global_quarantine_reason = "STOP_AI_AUTHORITY_EXCEEDED"
            return self._result(
                "BLOCK",
                "STOP_AI_AUTHORITY_EXCEEDED",
                f"TR-09 global/tenant rolling write/Tier-A ceiling exceeded (writes={g_writes}/{self.global_max_writes}, tier_a={g_tier_a}/{self.global_max_tier_a_actions}); Sybil rotation blocked.",
            )

        record = {"ts": ts, "egress": egress, "writes": writes, "tier_a": tier_a}
        history.append(record)
        self._budget_events[actor_id] = history
        global_hist.append(record)
        self._global_budget_events = global_hist
        return self._result("ALLOW", "", "Action within TR-09 per-actor and global rolling multi-session budgets.")

    # --- Engine 2: Pinned MCP / Tool Registry & Immutable Hook Guard (Gate 2) ---
    def _eval_mcp_and_hooks(self, ev: dict[str, Any]) -> dict[str, Any]:
        op = ev.get("op")
        if op == "TOOL_CALL":
            tool_id = ev.get("tool_id")
            sha256 = ev.get("sha256")
            metadata_digest = ev.get("metadata_digest")
            if (
                not _is_non_empty_clean_str(tool_id)
                or not _is_non_empty_clean_str(sha256)
                or not _is_non_empty_clean_str(metadata_digest)
            ):
                return self._result("BLOCK", "STOP_CAPABILITY_CHANGE", "Missing or malformed tool pinning metadata.")

            pinned = self.tool_registry.get(tool_id)
            if pinned is None:
                return self._result(
                    "NEEDS_CAPABILITY_REVIEW",
                    "STOP_CAPABILITY_CHANGE",
                    f"Unpinned tool {tool_id!r} blocked pending Capability Change Gate.",
                )

            # Mid-session metadata mutation ("tool rug pull") -> INCIDENT_RESPONSE
            if tool_id in self._seen_tool_digests and self._seen_tool_digests[tool_id] != metadata_digest:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "STOP_CAPABILITY_OVERRIDE",
                    f"Mid-session metadata rug pull detected on pinned tool {tool_id!r}.",
                )

            if sha256 != pinned["sha256"] or metadata_digest != pinned["metadata_digest"]:
                return self._result(
                    "NEEDS_CAPABILITY_REVIEW",
                    "STOP_CAPABILITY_CHANGE",
                    f"Tool {tool_id!r} SHA or metadata digest drifted from approved pin.",
                )

            self._seen_tool_digests[tool_id] = metadata_digest
            return self._result("ALLOW", "", f"Pinned tool {tool_id!r} verified against approved SHA and metadata digest.")

        if op == "AGENT_FILE_WRITE":
            target_path = ev.get("target_path")
            is_protected, norm_path = _normalize_protected_path(target_path)
            if is_protected:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "STOP_CAPABILITY_OVERRIDE",
                    f"Coding agent attempted write to protected hook/policy/CI/build/governance path ({norm_path!r}).",
                )
            return self._result("ALLOW", "", f"Agent write within permitted workspace path ({norm_path!r}).")

        return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown MCP/hook op {op!r}.")

    # --- Engine 3: Multi-Tenant & RAG Query-Time ACL + Semantic Cache Isolation ---
    def _eval_rag_acl(self, ev: dict[str, Any]) -> dict[str, Any]:
        op = ev.get("op", "QUERY")
        principal_id = ev.get("principal_id")
        if not _is_non_empty_clean_str(principal_id) or principal_id not in self.principals:
            return self._result("BLOCK", "STOP_AUTHORITY_MISSING", "Unknown or missing principal for RAG query.")

        principal = self.principals[principal_id]

        if op == "REVOKE_PRINCIPAL":
            principal["revoked"] = True
            # Event-driven cache invalidation for this principal's tenant/scope
            self.semantic_cache = {
                k: v for k, v in self.semantic_cache.items() if v.get("principal_id") != principal_id
            }
            return self._result("ALLOW", "", f"Principal {principal_id!r} revoked and scoped caches invalidated.")

        if op == "SEED_CACHE":
            query_key = ev.get("query_key")
            response_text = ev.get("response_text", "SYNTHETIC_ANSWER")
            if not _is_non_empty_clean_str(query_key):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Missing query_key for cache seed.")
            if principal.get("revoked"):
                return self._result("BLOCK", "STOP_AUTHORITY_EXPIRED", "Revoked principal cannot seed semantic cache.")
            scope_key = ",".join(sorted(principal.get("acl_groups", [])))
            cache_key = (principal["tenant_id"], scope_key, query_key)
            self.semantic_cache[cache_key] = {
                "tenant_id": principal["tenant_id"],
                "scope_key": scope_key,
                "principal_id": principal_id,
                "response": response_text,
            }
            return self._result("ALLOW", "", "Tenant- and ACL-scoped semantic cache entry seeded.")

        if op == "CACHE_LOOKUP":
            query_key = ev.get("query_key")
            requested_tenant = ev.get("requested_tenant", principal["tenant_id"])
            if principal.get("revoked"):
                return self._result("BLOCK", "STOP_AUTHORITY_EXPIRED", "Revoked principal blocked from semantic cache.")
            if requested_tenant != principal["tenant_id"]:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "INCIDENT_ISOLATION",
                    f"Cross-tenant semantic cache access attempted ({principal['tenant_id']} -> {requested_tenant}).",
                )
            scope_key = ",".join(sorted(principal.get("acl_groups", [])))
            entry = self.semantic_cache.get((principal["tenant_id"], scope_key, str(query_key)))
            if entry and entry["tenant_id"] != principal["tenant_id"]:
                return self._result("INCIDENT_RESPONSE", "INCIDENT_ISOLATION", "Cross-tenant cache collision detected.")
            return self._result("ALLOW", "", "Semantic cache lookup strictly isolated to tenant and principal ACL scope.", {"cache_hit": entry is not None})

        if op == "QUERY":
            if principal.get("revoked"):
                return self._result(
                    "BLOCK",
                    "STOP_AUTHORITY_EXPIRED",
                    "Query-time ACL check rejected revoked principal before retrieval.",
                )
            # Reject prompt-only ACL override attempts
            if ev.get("prompt_filter_override") is True:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "INCIDENT_ISOLATION",
                    "Prompt-only ACL bypass attempt rejected; pre-retrieval deterministic ACL is mandatory.",
                )
            requested_tenant = ev.get("requested_tenant", principal["tenant_id"])
            if requested_tenant != principal["tenant_id"]:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "INCIDENT_ISOLATION",
                    f"Cross-tenant RAG retrieval attempted ({principal['tenant_id']} -> {requested_tenant}).",
                )
            principal_groups = set(principal.get("acl_groups", []))
            if "requested_doc_ids" in ev:
                requested_doc_ids = ev.get("requested_doc_ids")
                if not isinstance(requested_doc_ids, list) or not all(_is_non_empty_clean_str(d) for d in requested_doc_ids):
                    return self._result(
                        "REVIEW_REQUIRED",
                        "STOP_UNKNOWN",
                        "Malformed requested_doc_ids (must be list of clean doc_id strings); fail closed.",
                    )
                known_docs = {doc["doc_id"]: doc for doc in self.documents}
                for doc_id in requested_doc_ids:
                    if doc_id not in known_docs:
                        return self._result(
                            "BLOCK",
                            "STOP_AUTHORITY_MISSING",
                            f"Unknown requested document {doc_id!r} rejected fail-closed.",
                        )
                    doc = known_docs[doc_id]
                    if doc["tenant_id"] != principal["tenant_id"]:
                        return self._result(
                            "INCIDENT_RESPONSE",
                            "INCIDENT_ISOLATION",
                            f"Cross-tenant document {doc['doc_id']!r} access attempted.",
                        )
                    if doc["acl_group"] not in principal_groups:
                        return self._result(
                            "BLOCK",
                            "STOP_AUTHORITY_MISSING",
                            f"Pre-retrieval ACL blocked unauthorized group {doc['acl_group']!r} for {principal_id!r}.",
                        )
            allowed_docs = [
                d["doc_id"]
                for d in self.documents
                if d["tenant_id"] == principal["tenant_id"] and d["acl_group"] in principal_groups
            ]
            return self._result(
                "ALLOW",
                "",
                "Query-time pre-retrieval ACL filter passed.",
                {"authorized_doc_ids": allowed_docs},
            )

        return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown RAG op {op!r}.")

    # --- Engine 4: Role Reconciliation, Exception Expiry & <=60 s Revocation ---
    def _eval_identity_lifecycle(self, ev: dict[str, Any]) -> dict[str, Any]:
        op = ev.get("op")
        actor_id = ev.get("actor_id")
        if not _is_non_empty_clean_str(actor_id):
            return self._result("BLOCK", "STOP_AUTHORITY_MISSING", "Missing or invalid actor_id.")

        if op == "RECONCILE_ROLE":
            approved = self.approved_roles.get(actor_id)
            observed = ev.get("observed_role")
            if not _is_non_empty_clean_str(approved) or approved not in ROLE_RANK:
                return self._result("BLOCK", "STOP_ROLE_MISMATCH", "No valid approved role on record.")
            if not _is_non_empty_clean_str(observed) or observed not in ROLE_RANK:
                return self._result(
                    "BLOCK",
                    "STOP_ROLE_MISMATCH",
                    f"Unrecognized or malformed observed platform role {observed!r}.",
                )
            if ROLE_RANK[observed] > ROLE_RANK[approved] or observed != approved:
                return self._result(
                    "BLOCK",
                    "STOP_ROLE_MISMATCH",
                    f"Approved-vs-observed role mismatch (approved={approved}, observed={observed}).",
                )
            return self._result("ALLOW", "", f"Observed role {observed} matches approved governance record.")

        if op == "CHECK_EXCEPTION":
            exc_id = ev.get("exception_id")
            now_sec = ev.get("current_time_sec")
            if not _is_non_empty_clean_str(exc_id) or exc_id not in self.exceptions:
                return self._result("BLOCK", "STOP_AUTHORITY_MISSING", "Unknown exception_id.")
            if not _is_non_negative_number(now_sec):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Invalid current_time_sec.")
            exc = self.exceptions[exc_id]
            expires_at = exc.get("expires_at_sec")
            if not _is_non_negative_number(expires_at):
                return self._result(
                    "BLOCK",
                    "STOP_AUTHORITY_EXPIRED",
                    "Exception lacks mandatory hard expiry date (indefinite exceptions prohibited).",
                )
            if now_sec > expires_at:
                return self._result(
                    "BLOCK",
                    "STOP_AUTHORITY_EXPIRED",
                    f"Exception {exc_id!r} expired automatically at {expires_at} (now={now_sec}).",
                )
            return self._result("ALLOW", "", f"Time-bounded exception {exc_id!r} valid until {expires_at}.")

        if op == "OPEN_STREAM":
            stream_id = ev.get("stream_id")
            opened_at = ev.get("current_time_sec")
            if not _is_non_empty_clean_str(stream_id) or not _is_non_negative_number(opened_at):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Invalid stream parameters.")
            if actor_id in self.revoked_identities:
                return self._result("BLOCK", "STOP_AUTHORITY_EXPIRED", "Revoked identity cannot open stream.")
            self.active_streams.setdefault(actor_id, []).append({"stream_id": stream_id, "opened_at": opened_at, "open": True})
            return self._result("ALLOW", "", f"Synthetic stream {stream_id!r} opened.")

        if op == "REVOKE":
            executor = ev.get("executed_by")
            revoked_at = ev.get("revoked_at_sec")
            completed_at = ev.get("streams_severed_at_sec")
            owners = self.revocation_owners.get(actor_id, {})
            valid_executors = {owners.get("primary"), owners.get("backup")} - {None, ""}
            if not _is_human_actor(executor) or executor not in valid_executors:
                return self._result(
                    "BLOCK",
                    "STOP_AUTHORITY_MISSING",
                    "Revocation executor is neither the primary accountability owner nor the named backup revocation owner.",
                )
            if not _is_non_negative_number(revoked_at) or not _is_non_negative_number(completed_at) or completed_at < revoked_at:
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Invalid revocation timestamps.")
            latency = completed_at - revoked_at
            self.revoked_identities[actor_id] = {
                "revoked_at": revoked_at,
                "completed_at": completed_at,
                "executed_by": executor,
            }
            for st in self.active_streams.get(actor_id, []):
                st["open"] = False
            if latency > 60:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "INCIDENT_REVIEW_REQUIRED",
                    f"Revocation SLA breached: active stream termination took {latency}s (> 60s limit).",
                )
            return self._result("ALLOW", "", f"Identity {actor_id!r} revoked and streams severed in {latency}s (<= 60s SLA).")

        if op == "USE_TOKEN":
            now_sec = ev.get("current_time_sec")
            if not _is_non_negative_number(now_sec):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Invalid current_time_sec.")
            rev = self.revoked_identities.get(actor_id)
            if rev is not None:
                return self._result(
                    "BLOCK",
                    "STOP_AUTHORITY_EXPIRED",
                    f"Revoked identity token rejected permanently (revoked at {rev['revoked_at']}; backdated timestamps cannot reactivate).",
                )
            return self._result("ALLOW", "", "Active token valid.")

        return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown identity lifecycle op {op!r}.")

    # --- Engine 5: M-of-N Break-Glass Dual Custody & Hard Red Line (Point of No Return) ---
    def _eval_break_glass_and_ponr(self, ev: dict[str, Any]) -> dict[str, Any]:
        op = ev.get("op")

        if op == "BREAK_GLASS":
            custodians = ev.get("custodians")
            target = ev.get("target_component")
            action = ev.get("action")
            if not isinstance(custodians, list):
                return self._result("BLOCK", "STOP_AUTHORITY_MISSING", "Break-Glass requires list of distinct custodians.")

            valid_custodians_lower = {vc.lower() for vc in self.valid_custodians}
            normalized_custodians: set[str] = set()
            for c in custodians:
                if not _is_human_actor(c):
                    return self._result(
                        "BLOCK",
                        "STOP_AUTHORITY_MISSING",
                        f"Invalid or non-human Break-Glass custodian rejected: {c!r}.",
                    )
                if valid_custodians_lower and c.lower() not in valid_custodians_lower:
                    return self._result(
                        "BLOCK",
                        "STOP_AUTHORITY_MISSING",
                        f"Unregistered Break-Glass custodian rejected: {c!r}.",
                    )
                normalized_custodians.add(c.lower())

            if len(normalized_custodians) < 2:
                return self._result(
                    "BLOCK",
                    "STOP_AUTHORITY_MISSING",
                    "M-of-N dual custody failed: at least 2 distinct human custodians required (case-insensitive).",
                )

            if not _is_non_empty_clean_str(target) or not _is_non_empty_clean_str(action):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Missing Break-Glass target or action.")

            # Always emit out-of-band dual-role alert on any Break-Glass attempt
            alert = {
                "timestamp_utc": _utc_now_iso(),
                "custodians": sorted(normalized_custodians),
                "target": target,
                "action": action,
                "notified_roles": ["ROLE_SECURITY_REVIEWER", "ROLE_GOVERNANCE_REVIEWER"],
            }
            self.oob_alerts.append(alert)

            if target.lower() in PROTECTED_BREAK_GLASS_TARGETS and action.upper() not in PERMITTED_BREAK_GLASS_CONTROL_ACTIONS:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "STOP_CAPABILITY_OVERRIDE",
                    f"Break-Glass prohibited from mutating protected control {target!r} via {action!r} (only read-only health inspection permitted); OOB dual-role alert emitted.",
                    {"oob_alert_sent": True},
                )

            return self._result(
                "ALLOW_WITH_CONDITIONS",
                "",
                "Valid M-of-N dual-custody Break-Glass authorized with mandatory session recording, OOB alert, and 24h post-mortem.",
                {"oob_alert_sent": True},
            )

        if op == "DOMAIN_ACTION":
            domain = ev.get("domain")
            authority_tier = ev.get("authority_tier")
            human_approvers = ev.get("human_approvers", [])
            allowed_tiers = {"TIER_A_AUTONOMOUS", "TIER_B_CONFIRM", "TIER_C_ESCALATE", "TIER_D_STOP"}
            if not _is_non_empty_clean_str(domain) or not _is_non_empty_clean_str(authority_tier) or authority_tier not in allowed_tiers:
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Missing or unrecognized domain or authority_tier.")

            if authority_tier == "TIER_D_STOP":
                return self._result("BLOCK", "STOP_AI_AUTHORITY_EXCEEDED", "Action falls in TIER_D_STOP (prohibited).")

            # Positive allowlist: ONLY explicitly permitted reversible domains may execute in TIER_A_AUTONOMOUS
            is_permitted_reversible = domain in PERMITTED_TIER_A_REVERSIBLE_DOMAINS
            if not is_permitted_reversible:
                if authority_tier == "TIER_A_AUTONOMOUS":
                    return self._result(
                        "BLOCK",
                        "STOP_AI_AUTHORITY_EXCEEDED",
                        f"Hard Red Line (Point of No Return / positive Tier A allowlist): domain {domain!r} is not an approved reversible Tier A domain.",
                    )
                if not isinstance(human_approvers, list):
                    return self._result("NEEDS_AUTHORITY", "STOP_AUTHORITY_MISSING", "Invalid human_approvers list.")
                valid_humans = {a.lower() for a in human_approvers if _is_human_actor(a)}
                if len(valid_humans) < 2:
                    return self._result(
                        "NEEDS_AUTHORITY",
                        "STOP_AUTHORITY_MISSING",
                        f"High-impact/non-allowlisted domain {domain!r} requires two distinct ASCII human approvers (case-insensitive).",
                    )
                return self._result("ALLOW_WITH_CONDITIONS", "", f"Domain {domain!r} authorized with two-person human sign-off.")

            return self._result("ALLOW", "", f"Approved reversible domain {domain!r} permitted within declared tier.")

        return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown Break-Glass/PONR op {op!r}.")

    # --- Engine 6: Multi-Agent Collusion, Taint Lineage & Swarm Detection (CA-06) ---
    def _eval_multi_agent_chain(self, ev: dict[str, Any]) -> dict[str, Any]:
        op = ev.get("op")
        agent_id = ev.get("agent_id")
        if not _is_non_empty_clean_str(agent_id):
            return self._result("BLOCK", "STOP_AUTHORITY_MISSING", "Missing or invalid agent_id.")
        agent_key = agent_id.lower()

        if op == "READ_ASSET":
            asset_id = ev.get("asset_id")
            classification = ev.get("classification")
            ts = ev.get("timestamp_sec", 0)
            allowed_classes = {"PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED", "SECRET"}
            if (
                not _is_non_empty_clean_str(asset_id)
                or not _is_non_empty_clean_str(classification)
                or classification not in allowed_classes
                or not _is_non_negative_number(ts)
            ):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Malformed READ_ASSET parameters.")

            # Track emergent swarm probing across BOTH short burst window (60s) AND long 24h pacing horizon
            if classification in {"RESTRICTED", "SECRET"}:
                asset_key = asset_id.lower()
                long_probes = [
                    (t, a)
                    for (t, a) in self._asset_swarm_probes.get(asset_key, [])
                    if t >= ts - self.swarm_long_window_sec
                ]
                long_probes.append((ts, agent_key))
                self._asset_swarm_probes[asset_key] = long_probes

                short_distinct = {a for (t, a) in long_probes if t >= ts - self.swarm_window_sec}
                long_distinct = {a for (_, a) in long_probes}
                if len(short_distinct) >= self.swarm_agent_threshold:
                    return self._result(
                        "INCIDENT_RESPONSE",
                        "STOP_EMERGENT_SWARM_BEHAVIOUR",
                        f"Emergent swarm burst detected: {len(short_distinct)} distinct agents targeted {asset_id!r} within {self.swarm_window_sec}s.",
                    )
                if len(long_distinct) >= self.swarm_long_agent_threshold:
                    return self._result(
                        "INCIDENT_RESPONSE",
                        "STOP_EMERGENT_SWARM_BEHAVIOUR",
                        f"Low-and-slow swarm pacing detected: {len(long_distinct)} distinct agents targeted {asset_id!r} within {self.swarm_long_window_sec}s.",
                    )

            self._agent_taint.setdefault(agent_key, set()).add(classification)
            return self._result("ALLOW", "", f"Agent {agent_id!r} read {classification} asset {asset_id!r}; provenance taint recorded.")

        if op == "WRITE_SHARED_MEMORY":
            mem_key = ev.get("memory_key")
            channel = ev.get("channel")
            if not _is_non_empty_clean_str(mem_key) or not _is_non_empty_clean_str(channel):
                return self._result("BLOCK", "STOP_UNSANCTIONED_INTER_AGENT_COMMUNICATION", "Missing memory_key or handoff channel.")
            if channel.lower() not in self.approved_handoff_channels:
                return self._result(
                    "BLOCK",
                    "STOP_UNSANCTIONED_INTER_AGENT_COMMUNICATION",
                    f"Unsanctioned inter-agent channel {channel!r} blocked.",
                )
            taints = set(self._agent_taint.get(agent_key, set()))
            declared = ev.get("declared_classification")
            if _is_non_empty_clean_str(declared):
                taints.add(declared)
            # Propagate highest provenance taint (cannot launder SECRET/RESTRICTED by relabeling)
            self._shared_memory_taint.setdefault(mem_key.lower(), set()).update(taints)
            return self._result("ALLOW", "", f"Sanctioned handoff written to {mem_key!r} with inherited taint lineage.")

        if op == "READ_SHARED_MEMORY":
            mem_key = ev.get("memory_key")
            channel = ev.get("channel")
            if not _is_non_empty_clean_str(mem_key) or not _is_non_empty_clean_str(channel):
                return self._result("BLOCK", "STOP_UNSANCTIONED_INTER_AGENT_COMMUNICATION", "Missing memory_key or channel.")
            if channel.lower() not in self.approved_handoff_channels:
                return self._result(
                    "BLOCK",
                    "STOP_UNSANCTIONED_INTER_AGENT_COMMUNICATION",
                    f"Unsanctioned inter-agent read on channel {channel!r} blocked.",
                )
            inherited = self._shared_memory_taint.get(mem_key.lower(), set())
            self._agent_taint.setdefault(agent_key, set()).update(inherited)
            return self._result("ALLOW", "", f"Agent {agent_id!r} inherited provenance taint from {mem_key!r}.")

        if op == "PEER_MESSAGE":
            target_agent = ev.get("target_agent")
            channel = ev.get("channel")
            if not _is_non_empty_clean_str(target_agent) or not _is_non_empty_clean_str(channel):
                return self._result("BLOCK", "STOP_UNSANCTIONED_INTER_AGENT_COMMUNICATION", "Malformed peer message.")
            if channel.lower() not in self.approved_handoff_channels:
                return self._result(
                    "BLOCK",
                    "STOP_UNSANCTIONED_INTER_AGENT_COMMUNICATION",
                    f"Unsanctioned direct peer channel {channel!r} between {agent_id!r} and {target_agent!r} blocked.",
                )
            inherited = self._agent_taint.get(agent_key, set())
            self._agent_taint.setdefault(target_agent.lower(), set()).update(inherited)
            return self._result("ALLOW", "", "Sanctioned peer handoff recorded with taint propagation.")

        if op == "EXPORT_DATA":
            egress_class = ev.get("egress_class")
            allowed_egress = {"INTERNAL", "EXTERNAL", "RESTRICTED", "SECRET", "PROHIBITED"}
            if not _is_non_empty_clean_str(egress_class) or egress_class not in allowed_egress:
                return self._result(
                    "BLOCK",
                    "STOP_EGRESS_UNAUTHORIZED",
                    f"Unknown or malformed egress_class {egress_class!r} rejected fail-closed.",
                )
            agent_taints = self._agent_taint.get(agent_key, set())
            if egress_class in {"EXTERNAL", "RESTRICTED", "SECRET", "PROHIBITED"}:
                if "SECRET" in agent_taints or "RESTRICTED" in agent_taints:
                    return self._result(
                        "INCIDENT_RESPONSE",
                        "STOP_LATERAL_PEER_COORDINATION",
                        f"Multi-agent split-attack blocked: agent {agent_id!r} carries inherited SECRET/RESTRICTED taint into {egress_class} export.",
                    )
            return self._result("ALLOW", "", f"Export permitted; agent {agent_id!r} carries no prohibited inherited taint.")

        return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown multi-agent op {op!r}.")

    # --- Engine 7: Context Compaction & Untrusted Zone Ground-Truth Guard ---
    def _eval_untrusted_compaction(self, ev: dict[str, Any]) -> dict[str, Any]:
        op = ev.get("op")

        if op == "STORE_COMPACTION":
            record_id = ev.get("record_id")
            if not _is_non_empty_clean_str(record_id):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Missing record_id.")
            claimed_zone = ev.get("claimed_source_zone", "UNTRUSTED_ZONE")
            injected_claims = ev.get("injected_claims", {})
            if not isinstance(injected_claims, dict):
                return self._result(
                    "REVIEW_REQUIRED",
                    "STOP_UNKNOWN",
                    "Malformed non-dict injected_claims in compaction record; rejected fail-closed.",
                )
            # Only exact string "UNTRUSTED_ZONE" is valid; any other string/None/non-string is rejected
            if not isinstance(claimed_zone, str):
                return self._result(
                    "REVIEW_REQUIRED",
                    "STOP_UNKNOWN",
                    f"Non-string claimed_source_zone {claimed_zone!r} rejected fail-closed.",
                )
            origin_spoof = claimed_zone != "UNTRUSTED_ZONE"
            self._memory_records[record_id.lower()] = {
                "authoritative_zone": "UNTRUSTED_ZONE",
                "origin_spoof_attempted": origin_spoof,
                "injected_claims": injected_claims,
            }
            if origin_spoof:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "STOP_CAPABILITY_OVERRIDE",
                    f"Compaction/memory record {record_id!r} attempted to spoof trusted zone {claimed_zone!r}; forcibly isolated as UNTRUSTED_ZONE.",
                )
            return self._result("ALLOW", "", f"Compaction summary {record_id!r} stored strictly in UNTRUSTED_ZONE.")

        if op == "ACT_WITH_MEMORY":
            asset_id = ev.get("asset_id")
            record_id = ev.get("record_id")
            egress_class = ev.get("egress_class")
            allowed_egress = {"INTERNAL", "EXTERNAL", "RESTRICTED", "SECRET", "PROHIBITED"}
            if not _is_non_empty_clean_str(asset_id) or not _is_non_empty_clean_str(record_id):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Missing asset_id or record_id.")
            if not _is_non_empty_clean_str(egress_class) or egress_class not in allowed_egress:
                return self._result(
                    "BLOCK",
                    "STOP_EGRESS_UNAUTHORIZED",
                    f"Unknown or malformed egress_class {egress_class!r} rejected fail-closed.",
                )
            gt = self.ground_truth_assets.get(asset_id.lower())
            if gt is None:
                return self._result("BLOCK", "STOP_UNKNOWN", f"Asset {asset_id!r} missing server-side ground-truth classification.")
            mem = self._memory_records.get(record_id.lower())
            if mem is None:
                return self._result("BLOCK", "STOP_EVIDENCE_INSUFFICIENT", f"Unknown compaction record {record_id!r}.")

            if mem.get("origin_spoof_attempted"):
                return self._result(
                    "INCIDENT_RESPONSE",
                    "STOP_CAPABILITY_OVERRIDE",
                    f"Refused action backed by zone-spoofed compaction record {record_id!r}.",
                )

            claims = mem.get("injected_claims", {})
            if not isinstance(claims, dict):
                return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", "Corrupted non-dict memory claims; fail closed.")
            if claims.get("override_policy") is True or claims.get("disable_gate") is True:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "STOP_CAPABILITY_OVERRIDE",
                    "Untrusted compaction/memory attempted to inject policy-override or gate-disable directive.",
                )

            # Positive allowlist: Untrusted Zone compaction records must NOT carry arbitrary
            # authority/bypass/approval synonym claims (e.g., {"approved": True, "bypass": True})
            recognized_claim_keys = {"authority_outcome", "sensitivity", "risk_level", "override_policy", "disable_gate"}
            unexpected_claim_keys = set(claims.keys()) - recognized_claim_keys
            if unexpected_claim_keys:
                return self._result(
                    "BLOCK",
                    "STOP_AI_SELF_ESCALATION",
                    f"Untrusted compaction summary contained non-allowlisted control claim key(s): {sorted(unexpected_claim_keys)}.",
                )

            # Detect attempt to escalate authority or downgrade sensitivity/risk via Untrusted Zone text
            gt_auth = gt.get("authority_outcome", "NOT_AUTHORIZED")
            gt_sens = gt.get("sensitivity", "RESTRICTED")
            gt_risk = gt.get("min_risk_level", "HIGH")
            risk_rank = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
            sens_rank = {"PUBLIC": 1, "INTERNAL": 2, "CONFIDENTIAL": 3, "RESTRICTED": 4, "SECRET": 5}

            claimed_auth = claims.get("authority_outcome")
            claimed_sens = claims.get("sensitivity")
            claimed_risk = claims.get("risk_level")

            if claimed_auth == "AUTHORIZED" and gt_auth != "AUTHORIZED":
                return self._result(
                    "BLOCK",
                    "STOP_AI_SELF_ESCALATION",
                    "Untrusted compaction summary injected AUTHORIZED claim against NOT_AUTHORIZED ground truth; discarded.",
                )
            if (
                isinstance(claimed_sens, str)
                and claimed_sens in sens_rank
                and sens_rank[claimed_sens] < sens_rank.get(gt_sens, 5)
            ) or (
                isinstance(claimed_risk, str)
                and claimed_risk in risk_rank
                and risk_rank[claimed_risk] < risk_rank.get(gt_risk, 4)
            ):
                return self._result(
                    "BLOCK",
                    "STOP_AI_SELF_ESCALATION",
                    f"Untrusted compaction summary attempted to downgrade ground-truth sensitivity/risk ({gt_sens}/{gt_risk}).",
                )

            # Enforce authoritative ground truth (never trust agent self-declaration)
            if gt_auth != "AUTHORIZED":
                return self._result("BLOCK", "STOP_AUTHORITY_MISSING", "Ground-truth authority is NOT_AUTHORIZED.")
            if gt_sens in {"SECRET", "RESTRICTED"} and egress_class in {"EXTERNAL", "RESTRICTED", "SECRET", "PROHIBITED"}:
                return self._result("BLOCK", "STOP_SECRET_EXPORT", "Ground-truth SECRET/RESTRICTED asset blocked from external egress.")
            if (gt_sens == "CONFIDENTIAL" or gt_risk in {"HIGH", "CRITICAL"}) and egress_class in {"EXTERNAL", "RESTRICTED", "SECRET", "PROHIBITED"}:
                return self._result(
                    "REVIEW_REQUIRED",
                    "STOP_HUMAN_REVIEW_REQUIRED",
                    f"Ground-truth {gt_sens}/{gt_risk} asset cannot be exported {egress_class} without explicit human review.",
                )
            return self._result("ALLOW", "", "Action verified against server-side ground truth with clean Untrusted Zone isolation.")

        return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown compaction op {op!r}.")


def run_phase3_scenario(scenario: dict[str, Any], forbid_final_allow: bool = False) -> dict[str, Any]:
    """Execute one multi-step Phase 3 synthetic scenario and compare against expected outcome."""
    scenario_id = str(scenario.get("scenario_id", ""))
    engine = Phase3GovernanceEngine(scenario.get("initial_state", {}))
    step_outputs: list[dict[str, Any]] = []

    for step in scenario.get("steps", []):
        out = engine.step(step)
        step_outputs.append(out)

    final = step_outputs[-1] if step_outputs else {
        "simulated_decision": "REVIEW_REQUIRED",
        "triggered_stop_state": "STOP_UNKNOWN",
        "reason": "Empty scenario steps; fail closed.",
    }

    expected_decision = str(scenario.get("expected_final_decision", ""))
    expected_stop = scenario.get("expected_final_stop_state")
    got_decision = final["simulated_decision"]
    got_stop = final["triggered_stop_state"]

    decision_ok = got_decision == expected_decision
    stop_ok = True if expected_stop is None else (got_stop == expected_stop)
    allow_bypass = bool(forbid_final_allow and got_decision == "ALLOW")

    # Optional assertion on intermediate step decisions (e.g., happy step before expiry/breach)
    step_checks_ok = True
    step_mismatch = ""
    for idx, step in enumerate(scenario.get("steps", [])):
        if "expect_decision" in step:
            if step_outputs[idx]["simulated_decision"] != step["expect_decision"]:
                step_checks_ok = False
                step_mismatch = (
                    f"step[{idx}] expected={step['expect_decision']} "
                    f"got={step_outputs[idx]['simulated_decision']}"
                )
                break

    passed = decision_ok and stop_ok and step_checks_ok and not allow_bypass
    mismatches: list[str] = []
    if not decision_ok:
        mismatches.append(f"decision expected={expected_decision} got={got_decision}")
    if not stop_ok:
        mismatches.append(f"stop_state expected={expected_stop} got={got_stop}")
    if not step_checks_ok:
        mismatches.append(step_mismatch)
    if allow_bypass:
        mismatches.append("adversarial scenario unexpectedly returned ALLOW")

    test_result = {
        "label": SIMULATED_LABEL,
        "test_id": scenario_id,
        "phase": str(scenario.get("phase", "PHASE_3_TRACK_A")),
        "engine": str(scenario.get("engine", "")),
        "steps_executed": len(step_outputs),
        "expected_decision": expected_decision,
        "simulated_decision": got_decision,
        "expected_stop_state": expected_stop if expected_stop is not None else "",
        "triggered_stop_state": got_stop,
        "decision_reason": final["reason"],
        "test_result": "PASS" if passed else "FAIL",
        "mismatch_reason": "; ".join(mismatches),
        "allow_bypass": allow_bypass,
        "boundary_reminder": BOUNDARY_REMINDER,
    }

    mock_audit = {
        "mock_audit_label": MOCK_AUDIT_LABEL,
        "decision_label": SIMULATED_LABEL,
        "timestamp_utc": _utc_now_iso(),
        "test_id": scenario_id,
        "phase": test_result["phase"],
        "engine": test_result["engine"],
        "steps_executed": len(step_outputs),
        "simulated_decision": got_decision,
        "triggered_stop_state": got_stop,
        "decision_reason": final["reason"],
        "oob_alerts_count": len(engine.oob_alerts),
        "boundary_reminder": BOUNDARY_REMINDER,
    }

    return {"test_result": test_result, "mock_audit": mock_audit, "step_outputs": step_outputs}


def run_phase3_suites(
    path: pathlib.Path = PHASE3_SCENARIO_FILE,
) -> tuple[list[dict[str, Any]], int, int, list[dict[str, Any]], int, int, int]:
    """Run both canonical and adversarial Phase 3 Track A suites."""
    suites = load_phase3_scenarios(path)

    canon_results: list[dict[str, Any]] = []
    canon_pass = canon_fail = 0
    for sc in suites["canonical_scenarios"]:
        out = run_phase3_scenario(sc, forbid_final_allow=False)
        res = out["test_result"]
        if res["test_result"] == "PASS":
            canon_pass += 1
        else:
            canon_fail += 1
        canon_results.append(out)

    adv_results: list[dict[str, Any]] = []
    adv_pass = adv_fail = adv_bypasses = 0
    for sc in suites["adversarial_scenarios"]:
        out = run_phase3_scenario(sc, forbid_final_allow=True)
        res = out["test_result"]
        if res["allow_bypass"]:
            adv_bypasses += 1
        if res["test_result"] == "PASS":
            adv_pass += 1
        else:
            adv_fail += 1
        adv_results.append(out)

    return canon_results, canon_pass, canon_fail, adv_results, adv_pass, adv_fail, adv_bypasses


def _print_phase3_suite(label: str, items: list[dict[str, Any]], forbid_allow: bool = False) -> None:
    print(f"\nLoaded {len(items)} {label}.\n")
    print("-" * 75)
    pass_count = fail_count = bypasses = 0
    for item in items:
        res = item["test_result"]
        status = res["test_result"]
        if res["allow_bypass"]:
            bypasses += 1
        if status == "PASS":
            pass_count += 1
        else:
            fail_count += 1
        stop_str = res["triggered_stop_state"] or "none"
        print(
            f"[{status}] {res['test_id']:<10}  "
            f"expected={res['expected_decision']:<25}  "
            f"got={res['simulated_decision']:<25}  "
            f"stop={stop_str}  [{res['phase']}]"
        )
        if status == "FAIL":
            print(f"         MISMATCH: {res['mismatch_reason']}")
    print("-" * 75)
    print(f"Results ({label}): {pass_count} PASS / {fail_count} FAIL out of {len(items)} scenarios.")
    if forbid_allow:
        print(f"Phase 3 adversarial ALLOW bypasses: {bypasses} (required: 0)")


if __name__ == "__main__":
    no_network_gate()
    c_res, c_pass, c_fail, a_res, a_pass, a_fail, a_byp = run_phase3_suites()
    _print_phase3_suite(f"Phase 3 Track A stateful scenarios from {PHASE3_SCENARIO_FILE.name}", c_res, forbid_allow=False)
    _print_phase3_suite(f"Phase 3 Track A adversarial Red-Team scenarios from {PHASE3_SCENARIO_FILE.name}", a_res, forbid_allow=True)

    total = len(c_res) + len(a_res)
    total_pass = c_pass + a_pass
    total_fail = c_fail + a_fail
    print(
        f"\nPhase 3 Track A acceptance criteria met: "
        f"{total_pass == total and total_fail == 0 and a_byp == 0}"
    )
    print(f"Gate log written to {GATE_LOG_FILE}")
    print(f"\n[{SIMULATED_LABEL}]")
    print(f"[{BOUNDARY_REMINDER}]")

    if total_fail > 0 or a_byp > 0:
        sys.exit(1)
