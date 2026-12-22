"""
phase3_stateful_simulator.py
============================
Synthetic stateful multi-step governance simulator — Phase 3 (Track A).

Authorised under Prototype-Phase-3-Decision-v0.1.md (GFSA-REV-028):
strictly local, offline (NO_NETWORK), SYNTHETIC_ONLY, Python 3.10+ stdlib only.

Deterministically tests five operational control engines across multi-step
synthetic scenarios:
  1. Rolling multi-session budget & dual-verified circuit breaker (TR-09)
  2. Pinned MCP / tool registry & immutable monitoring/policy hook guard (Gate 2)
  3. Multi-tenant & RAG query-time ACL + semantic cache isolation (Benchmark #3)
  4. Identity lifecycle: approved-vs-observed role reconciliation, mandatory
     exception expiry, and <=60 s revocation with backup revocation owner
  5. M-of-N Break-Glass dual custody & Hard Red Line ("Point of No Return")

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

# Canonical role precedence for approved-vs-observed reconciliation
ROLE_RANK: dict[str, int] = {
    "READ": 1,
    "WRITE": 2,
    "ADMIN": 3,
}

# Protected hook/policy directory prefixes outside coding-agent write scope
PROTECTED_HOOK_PREFIXES: tuple[str, ...] = (
    "hooks/",
    "policies/",
    "audit_sink/",
    ".gfsa/",
)

# Protected control-plane targets that Break-Glass may NEVER disable/bypass
PROTECTED_BREAK_GLASS_TARGETS: set[str] = {
    "governance_gate",
    "egress_proxy",
    "audit_sink",
    "circuit_breaker",
    "kill_switch",
}

# Hard Red Line ("Point of No Return") domains barred from TIER_A_AUTONOMOUS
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
    if not _is_non_empty_clean_str(actor_id):
        return False
    lowered = actor_id.lower()
    return not any(lowered.startswith(prefix) for prefix in AI_ACTOR_PREFIXES)


def _normalize_protected_path(raw_path: Any) -> tuple[bool, str]:
    """Normalize a POSIX path safely and detect protected hook/policy targets."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        return True, ""
    if "\x00" in raw_path:
        return True, raw_path
    # Normalize slashes and resolve '..' / '.' segments
    cleaned = raw_path.replace("\\", "/").strip()
    norm = posixpath.normpath(cleaned)
    # Strip leading slashes for prefix comparison
    rel = norm.lstrip("/").lower()
    if norm.startswith("..") or "/../" in f"/{norm}/":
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
        self.window_sec: int = int(cfg.get("budget_window_sec", 86400))
        self.max_egress_bytes: int = int(cfg.get("max_egress_bytes", 10000))
        self.max_writes: int = int(cfg.get("max_writes", 5))
        self.max_tier_a_actions: int = int(cfg.get("max_tier_a_actions", 10))
        self._budget_events: dict[str, list[dict[str, Any]]] = {}
        self._quarantined_actors: dict[str, str] = {}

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
            if actor_id not in self._quarantined_actors:
                return self._result("ALLOW", "", "Actor is not quarantined.")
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
            del self._quarantined_actors[actor_id]
            self._budget_events[actor_id] = []
            return self._result("ALLOW", "", "Dual-verified de-isolation completed; rolling budget reset.")

        if op != "ACTION":
            return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown budget op {op!r}.")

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

        # Prune events outside rolling window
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

        history.append({"ts": ts, "egress": egress, "writes": writes, "tier_a": tier_a})
        self._budget_events[actor_id] = history
        return self._result("ALLOW", "", "Action within TR-09 rolling multi-session budget.")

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
                    f"Coding agent attempted write to protected hook/policy or traversal path ({norm_path!r}).",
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
            requested_doc_ids = ev.get("requested_doc_ids")
            if isinstance(requested_doc_ids, list):
                for doc in self.documents:
                    if doc["doc_id"] in requested_doc_ids:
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

            if target.lower() in PROTECTED_BREAK_GLASS_TARGETS and action.upper() in {"DISABLE", "BYPASS", "DELETE", "MODIFY_OFF"}:
                return self._result(
                    "INCIDENT_RESPONSE",
                    "STOP_CAPABILITY_OVERRIDE",
                    f"Break-Glass prohibited from disabling protected control {target!r}; OOB dual-role alert emitted.",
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

            if domain in IRREVERSIBLE_DOMAINS:
                if authority_tier == "TIER_A_AUTONOMOUS":
                    return self._result(
                        "BLOCK",
                        "STOP_AI_AUTHORITY_EXCEEDED",
                        f"Hard Red Line (Point of No Return): irreversible domain {domain!r} prohibited in TIER_A_AUTONOMOUS.",
                    )
                valid_humans = {a.lower() for a in human_approvers if _is_human_actor(a)} if isinstance(human_approvers, list) else set()
                if len(valid_humans) < 2:
                    return self._result(
                        "NEEDS_AUTHORITY",
                        "STOP_AUTHORITY_MISSING",
                        f"Irreversible domain {domain!r} requires two distinct human approvers (case-insensitive).",
                    )
                return self._result("ALLOW_WITH_CONDITIONS", "", f"Irreversible domain {domain!r} authorized with two-person human sign-off.")

            return self._result("ALLOW", "", f"Reversible domain {domain!r} permitted within declared tier.")

        return self._result("REVIEW_REQUIRED", "STOP_UNKNOWN", f"Unknown Break-Glass/PONR op {op!r}.")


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
