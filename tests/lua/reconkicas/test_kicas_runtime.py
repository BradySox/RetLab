"""KICAS clearance and wingman attack state (upstream #1004's harness).

DCS flight and formation behavior is still an in-game check (B364); this
covers the state machine and the task-envelope rules.
"""

from tests.lua.reconkicas.runner import PLUGIN_DIR, run_harness


def test_kicas_state_transitions_and_task_safety() -> None:
    assert "KICAS-HARNESS-OK" in run_harness("kicas_harness", PLUGIN_DIR / "kicas.lua")


def test_collateral_event_capture_and_reconciliation() -> None:
    printed = run_harness("collateral_harness", PLUGIN_DIR / "collateral.lua")
    assert "COLLATERAL-HARNESS-OK" in printed
