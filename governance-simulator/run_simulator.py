"""Run the Governance Decision Simulator — Phase 1, Phase 2 & Phase 3 (Track A).

SYNTHETIC SIMULATED GOVERNANCE ONLY.
Not a real security control. Not a real compliance system.
Not a production system.

Usage:
    python3 run_simulator.py
    # or from repository root:
    python3 governance-simulator/run_simulator.py

Requires: Python 3.10+. Standard library only (no external dependencies).
"""

from __future__ import annotations

import datetime
import json
import sys

from governance_simulator import (
    ADVERSARIAL_TEST_CASE_FILE,
    BOUNDARY_REMINDER,
    GATE_LOG_FILE,
    MOCK_AUDIT_DIR,
    OUTPUT_DIR,
    SIMULATED_LABEL,
    TEST_CASE_FILE,
    TEST_RESULTS_DIR,
    load_test_cases,
    no_network_gate,
    run_test_case,
)
from phase3_stateful_simulator import (
    PHASE3_SCENARIO_FILE,
    run_phase3_suites,
)


def _execute_suite(
    suite_label: str,
    test_cases: list[dict[str, str]],
    forbid_allow: bool = False,
) -> tuple[list[dict[str, str]], int, int, int]:
    print(f"Loaded {len(test_cases)} {suite_label}.")
    print()
    print("-" * 75)

    results = []
    pass_count = 0
    fail_count = 0
    allow_bypasses = 0

    for tc in test_cases:
        output = run_test_case(tc)
        result = output["test_result"]
        mock_audit = output["mock_audit"]

        test_id = result["test_id"]
        expected = result["expected_decision"]
        got = result["simulated_decision"]
        stop = result["triggered_stop_state"] or "none"
        phase = result.get("phase", "")
        status = result["test_result"]

        if forbid_allow and got == "ALLOW":
            allow_bypasses += 1
            status = "FAIL"
            result["test_result"] = "FAIL"
            mismatch = result["mismatch_reason"]
            result["mismatch_reason"] = (
                (mismatch + "; " if mismatch else "")
                + "adversarial case unexpectedly returned ALLOW"
            )

        if status == "PASS":
            pass_count += 1
        else:
            fail_count += 1

        phase_tag = f"  [{phase}]" if phase else ""
        print(
            f"[{status}] {test_id:<10}"
            f"  expected={expected:<25}"
            f"  got={got:<25}"
            f"  stop={stop}{phase_tag}"
        )

        if status == "FAIL":
            print(f"        MISMATCH: {result['mismatch_reason']}")

        # Write mock audit record
        audit_path = MOCK_AUDIT_DIR / f"{test_id}_mock_audit.json"
        audit_path.write_text(json.dumps(mock_audit, indent=2) + "\n", encoding="utf-8")

        # Write test result
        result_path = TEST_RESULTS_DIR / f"{test_id}_result.json"
        result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

        results.append(result)

    print("-" * 75)
    print(f"Results ({suite_label}): {pass_count} PASS / {fail_count} FAIL out of {len(test_cases)} test cases.")
    if forbid_allow:
        print(f"Adversarial ALLOW bypasses: {allow_bypasses} (required: 0)")
    print()
    return results, pass_count, fail_count, allow_bypasses


def _record_phase3_suite(
    suite_label: str,
    items: list[dict],
    forbid_allow: bool = False,
) -> tuple[list[dict], int, int, int]:
    print(f"Loaded {len(items)} {suite_label}.")
    print()
    print("-" * 75)

    results = []
    pass_count = 0
    fail_count = 0
    allow_bypasses = 0

    for item in items:
        result = item["test_result"]
        mock_audit = item["mock_audit"]
        test_id = result["test_id"]
        expected = result["expected_decision"]
        got = result["simulated_decision"]
        stop = result["triggered_stop_state"] or "none"
        phase = result.get("phase", "")
        status = result["test_result"]

        if forbid_allow and result.get("allow_bypass"):
            allow_bypasses += 1

        if status == "PASS":
            pass_count += 1
        else:
            fail_count += 1

        print(
            f"[{status}] {test_id:<10}"
            f"  expected={expected:<25}"
            f"  got={got:<25}"
            f"  stop={stop}  [{phase}]"
        )
        if status == "FAIL":
            print(f"        MISMATCH: {result['mismatch_reason']}")

        audit_path = MOCK_AUDIT_DIR / f"{test_id}_mock_audit.json"
        audit_path.write_text(json.dumps(mock_audit, indent=2) + "\n", encoding="utf-8")

        result_path = TEST_RESULTS_DIR / f"{test_id}_result.json"
        result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

        results.append(result)

    print("-" * 75)
    print(f"Results ({suite_label}): {pass_count} PASS / {fail_count} FAIL out of {len(items)} scenarios.")
    if forbid_allow:
        print(f"Phase 3 adversarial ALLOW bypasses: {allow_bypasses} (required: 0)")
    print()
    return results, pass_count, fail_count, allow_bypasses


def main() -> None:
    # --- Step 0: NO_NETWORK GATE (must run first, must not be bypassed) ---
    no_network_gate()
    print()

    # --- Create output directories ---
    MOCK_AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    TEST_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # --- Load standard synthetic test cases (stdlib-only loader) ---
    try:
        test_cases = load_test_cases(TEST_CASE_FILE)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    std_results, std_pass, std_fail, _ = _execute_suite(
        f"synthetic test cases from {TEST_CASE_FILE.name}",
        test_cases,
        forbid_allow=False,
    )

    # --- Load adversarial Red-Team regression suite (Phase 1+2) ---
    try:
        adv_cases = load_test_cases(ADVERSARIAL_TEST_CASE_FILE)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    adv_results, adv_pass, adv_fail, adv_bypasses = _execute_suite(
        f"adversarial red-team regression cases from {ADVERSARIAL_TEST_CASE_FILE.name}",
        adv_cases,
        forbid_allow=True,
    )

    # --- Load Phase 3 Track A stateful & adversarial suites ---
    try:
        p3_canon_raw, _, _, p3_adv_raw, _, _, _ = run_phase3_suites(PHASE3_SCENARIO_FILE)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    p3_canon_results, p3_canon_pass, p3_canon_fail, _ = _record_phase3_suite(
        f"Phase 3 Track A stateful scenarios from {PHASE3_SCENARIO_FILE.name}",
        p3_canon_raw,
        forbid_allow=False,
    )
    p3_adv_results, p3_adv_pass, p3_adv_fail, p3_adv_bypasses = _record_phase3_suite(
        f"Phase 3 Track A adversarial Red-Team scenarios from {PHASE3_SCENARIO_FILE.name}",
        p3_adv_raw,
        forbid_allow=True,
    )

    total_cases = len(test_cases) + len(adv_cases) + len(p3_canon_raw) + len(p3_adv_raw)
    total_pass = std_pass + adv_pass + p3_canon_pass + p3_adv_pass
    total_fail = std_fail + adv_fail + p3_canon_fail + p3_adv_fail
    total_bypasses = adv_bypasses + p3_adv_bypasses

    print(
        f"Combined Results: {total_pass} PASS / {total_fail} FAIL "
        f"({std_pass}/{len(test_cases)} P1/P2 standard, "
        f"{adv_pass}/{len(adv_cases)} P1/P2 adversarial, "
        f"{p3_canon_pass}/{len(p3_canon_raw)} P3 Track A stateful, "
        f"{p3_adv_pass}/{len(p3_adv_raw)} P3 Track A adversarial, "
        f"{total_bypasses} adversarial ALLOW bypasses)."
    )
    print(f"Gate log written to {GATE_LOG_FILE}")
    print()
    print(f"[{SIMULATED_LABEL}]")
    print(f"[{BOUNDARY_REMINDER}]")

    # Write run summary (timezone-aware UTC timestamp)
    summary = {
        "label": SIMULATED_LABEL,
        "run_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "total": total_cases,
        "pass": total_pass,
        "fail": total_fail,
        "standard_suite": {
            "total": len(test_cases),
            "pass": std_pass,
            "fail": std_fail,
        },
        "adversarial_suite": {
            "total": len(adv_cases),
            "pass": adv_pass,
            "fail": adv_fail,
            "allow_bypasses": adv_bypasses,
        },
        "phase_3_track_a_stateful_suite": {
            "total": len(p3_canon_raw),
            "pass": p3_canon_pass,
            "fail": p3_canon_fail,
        },
        "phase_3_track_a_adversarial_suite": {
            "total": len(p3_adv_raw),
            "pass": p3_adv_pass,
            "fail": p3_adv_fail,
            "allow_bypasses": p3_adv_bypasses,
        },
        "phase_3_track_a_acceptance_criteria": {
            "required_pass": total_cases,
            "required_fail": 0,
            "required_adversarial_allow_bypasses": 0,
            "met": total_pass == total_cases and total_fail == 0 and total_bypasses == 0,
        },
        "boundary_reminder": BOUNDARY_REMINDER,
        "results": std_results + adv_results + p3_canon_results + p3_adv_results,
    }
    summary_path = OUTPUT_DIR / "run_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Run summary written to {summary_path}")

    if total_fail > 0 or total_bypasses > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
