from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.bomb_defusal import (
    MAX_STRIKES,
    BombDefusalGame,
    _solve_wires,
)


@pytest.mark.parametrize(
    ("difficulty", "expected_modules"),
    [("easy", 3), ("normal", 4), ("hard", 5)],
)
def test_module_counts_and_time_clamping(
    difficulty: str, expected_modules: int
) -> None:
    game = BombDefusalGame(difficulty=difficulty, time_limit_seconds=300)  # type: ignore[arg-type]

    assert game.total_modules == expected_modules
    assert game.disarmed_count == 0
    assert game.strikes == 0
    assert game.finished is False
    assert game.coop_won is False
    assert game.winner == ""
    assert game.draw is False
    assert 1 <= game.batteries <= 4
    assert "-" in game.serial_number

    assert BombDefusalGame(time_limit_seconds=10).time_limit_seconds == 120
    assert BombDefusalGame(time_limit_seconds=9999).time_limit_seconds == 600


def test_privacy_snapshot_never_exposes_module_solutions_while_armed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "astrbot_plugin_game_companion.bomb_defusal.time.time",
        lambda: 1_700_000_000.0,
    )
    game = BombDefusalGame(difficulty="normal")
    snap = game.snapshot(viewer_is_player=True)
    spec_snap = game.snapshot(viewer_is_player=False)

    assert snap == spec_snap
    assert game.public_snapshot() == snap
    for mod in snap["modules"]:
        assert "solution" not in mod
        assert "manual_brief" not in mod
        assert "solution" not in mod["state"]


def test_all_four_module_kinds_solve_cleanly_and_brief_matches_solution() -> None:
    game = BombDefusalGame(difficulty="normal")
    assert {m.kind for m in game._modules} == {
        "wires",
        "keypad",
        "frequency",
        "led_sequence",
    }

    for mod in game._modules:
        brief_resp = game.request_brief(mod.index)
        brief_text = brief_resp["brief"]
        assert brief_text == game.get_bot_manual_brief(mod.index)
        assert len(brief_text) > 15

        if mod.kind == "wires":
            assert f"第 {mod.solution + 1} 根" in brief_text
            ev = game.act_module(mod.index, {"wire_index": mod.solution})
            assert ev["correct"] is True
            assert ev["module_disarmed"] is True
        elif mod.kind == "keypad":
            for sym in mod.solution:
                assert sym in brief_text
                ev = game.act_module(mod.index, {"symbol": sym})
                assert ev["correct"] is True
            assert mod.disarmed is True
        elif mod.kind == "frequency":
            assert f"{mod.solution:.3f}" in brief_text
            ev = game.act_module(mod.index, {"frequency": mod.solution})
            assert ev["correct"] is True
            assert ev["module_disarmed"] is True
        else:
            ev = game.act_module(mod.index, {"switches": list(mod.solution)})
            assert ev["correct"] is True
            assert ev["module_disarmed"] is True

    assert game.finished is True
    assert game.coop_won is True
    assert game.winner == "team"
    assert game.disarmed_count == 4


def test_three_strikes_and_timeout_cause_failure() -> None:
    game = BombDefusalGame(difficulty="normal")
    led_mod = next(m for m in game._modules if m.kind == "led_sequence")
    wrong_switches = [not flag for flag in led_mod.solution]

    for expected_strike in range(1, MAX_STRIKES + 1):
        ev = game.act_module(led_mod.index, {"switches": wrong_switches})
        assert ev["correct"] is False
        assert game.strikes == expected_strike
        assert ev["finished"] is (expected_strike == MAX_STRIKES)

    assert game.finished is True
    assert game.coop_won is False
    assert game.winner == "failed"

    # Timeout failure
    timed = BombDefusalGame(difficulty="easy", time_limit_seconds=120)
    assert timed.check_timeout(now=timed.started_at + 121.0) is True
    assert timed.finished is True
    assert timed.coop_won is False
    assert timed.winner == "failed"
    assert timed.remaining_seconds == 0


def test_wires_solver_deterministic_branches_and_resign() -> None:
    # 4 wires: >1 red & odd serial -> last red
    idx, txt = _solve_wires(["red", "blue", "red", "white"], "AB1-2C7")
    assert idx == 2 and "红线" in txt

    # 5 wires: last white & odd serial -> 4th wire (index 3)
    idx5, _ = _solve_wires(["red", "blue", "emerald", "amber", "white"], "AB1-2C9")
    assert idx5 == 3

    # 6 wires: 0 amber & odd serial -> 3rd wire (index 2)
    idx6, _ = _solve_wires(["red", "blue", "emerald", "white", "red", "white"], "AB1-2C5")
    assert idx6 == 2

    g = BombDefusalGame(difficulty="easy")
    g.resign_human()
    assert g.finished is True
    assert g.coop_won is False
    assert g.winner == "failed"
