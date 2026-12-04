from __future__ import annotations

import time

import pytest

from astrbot_plugin_game_companion.chain_reaction import (
    COLS,
    MAX_RECORDED_WAVES,
    ROWS,
    ChainReactionGame,
    critical_mass,
)


def test_critical_mass_geometry_and_placement_validation() -> None:
    for r in range(ROWS):
        for c in range(COLS):
            is_corner = r in (0, ROWS - 1) and c in (0, COLS - 1)
            is_edge = r in (0, ROWS - 1) or c in (0, COLS - 1)
            expected = 2 if is_corner else (3 if is_edge else 4)
            assert critical_mass(r, c) == expected

    game = ChainReactionGame(first_actor="human")
    assert len(game.legal_moves("human")) == ROWS * COLS

    # Move 1: Human places at corner (0,0) -> must NOT prematurely win when bot has 0 orbs on move 1!
    ev1 = game.place("human", 0, 0)
    assert ev1["finished"] is False
    assert game.winner == ""
    assert game.turn == "bot"
    assert game.cell_at(0, 0) == {"owner": "human", "count": 1}

    # Bot cannot place on human's cell
    with pytest.raises(ValueError, match="对手"):
        game.place("bot", 0, 0)

    # Human cannot move out of turn
    with pytest.raises(ValueError, match="轮到"):
        game.place("human", 0, 1)

    # Out of bounds rejected
    with pytest.raises(ValueError, match="范围"):
        game.place("bot", 6, 0)


def test_simultaneous_cascade_assimilation_and_max_cascade_tracking() -> None:
    game = ChainReactionGame(first_actor="human")
    game.move_count = 10
    # Build a 6-cell primed domino chain along row 0..1 with enemy cells to assimilate
    game.set_cell(0, 0, "human", 1)  # crit 2 -> explodes wave 1
    game.set_cell(0, 1, "bot", 2)    # crit 3 -> assimilated + explodes wave 2
    game.set_cell(0, 2, "bot", 2)    # crit 3 -> assimilated + explodes wave 3
    game.set_cell(0, 3, "bot", 2)    # crit 3 -> assimilated + explodes wave 4
    game.set_cell(0, 4, "bot", 2)    # crit 3 -> assimilated + explodes wave 5
    game.set_cell(0, 5, "bot", 2)    # crit 3 -> assimilated + explodes wave 6
    # Keep 1 distant bot orb alive so cascade runs all 6 explosions without stopping early,
    # OR let this cascade eliminate bot completely! Let's keep 1 distant bot orb first, then test elimination!
    game.set_cell(5, 8, "bot", 1)

    ev = game.place("human", 0, 0)
    assert ev["total_explosions"] >= 6
    assert ev["cascade_waves"] >= 6
    assert ev["assimilated_count"] >= 5
    assert game.human_max_cascade >= 6
    assert ev["finished"] is False
    assert len(ev["waves"]) == ev["cascade_waves"]
    assert ev["waves"][0]["wave_index"] == 1
    assert ev["waves"][0]["explosions"][0]["r"] == 0
    assert ev["waves"][0]["explosions"][0]["c"] == 0
    assert sorted(ev["waves"][0]["explosions"][0]["targets"]) == [[0, 1], [1, 0]]
    # Verify wave board_after matches snapshot schema
    assert len(ev["waves"][0]["board_after"]) == ROWS
    assert len(ev["waves"][0]["board_after"][0]) == COLS


def test_infinite_loop_victory_guard_stops_immediately_on_elimination() -> None:
    """CRITICAL: An all-primed board would oscillate forever without per-wave victory stop!"""
    game = ChainReactionGame(first_actor="human")
    game.move_count = 40
    # Fill ENTIRE 6x9 board to (critical_mass - 1) owned by human, except 1 bot orb at (0, 1)!
    for r in range(ROWS):
        for c in range(COLS):
            game.set_cell(r, c, "human", critical_mass(r, c) - 1)
    game.set_cell(0, 1, "bot", 2)

    t0 = time.perf_counter()
    ev = game.place("human", 0, 0)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    # Wave 1 explodes (0,0) into (0,1) -> immediately assimilates Bot's ONLY cell -> bot_orbs == 0!
    # Loop MUST terminate on Wave 1 in < 5ms instead of oscillating forever!
    assert elapsed_ms < 50.0
    assert game.finished is True
    assert game.winner == "human"
    assert game.win_reason == "elimination"
    assert game.bot_orbs == 0
    assert ev["cascade_waves"] == 1
    assert ev["wave_cap_hit"] is False


def test_wave_recording_cap_keeps_payload_compact() -> None:
    game = ChainReactionGame(first_actor="human")
    game.move_count = 20
    # Make a very long board-wide cascade while keeping a distant bot cell isolated
    for r in range(ROWS):
        for c in range(COLS):
            if r < 4:
                game.set_cell(r, c, "human", critical_mass(r, c) - 1)
    game.set_cell(5, 8, "bot", 1)

    ev = game.place("human", 0, 0)
    assert len(ev["waves"]) <= MAX_RECORDED_WAVES
    if ev["cascade_waves"] > MAX_RECORDED_WAVES:
        assert ev["waves_truncated"] is True


def test_bot_ai_immediate_win_danger_avoidance_and_40ms_budget() -> None:
    # 1. Immediate 1-ply winning explosion
    g1 = ChainReactionGame(difficulty="normal", first_actor="bot")
    g1.move_count = 6
    g1.set_cell(0, 0, "bot", 1)
    g1.set_cell(0, 1, "human", 2)  # Only human orb on board!
    act1 = g1.choose_bot_action(seed=1)
    assert act1 == {"r": 0, "c": 0}
    ev1 = g1.place("bot", act1["r"], act1["c"])
    assert g1.finished is True
    assert g1.winner == "bot"
    assert ev1["assimilated_count"] == 1

    # 2. Hard AI avoids placing right next to a primed enemy corner bomb when safe corners exist
    g2 = ChainReactionGame(difficulty="hard", first_actor="bot")
    g2.move_count = 2
    g2.set_cell(0, 0, "human", 1)  # Primed human corner bomb!
    g2.set_cell(5, 8, "bot", 1)
    act2 = g2.choose_bot_action(seed=3)
    assert (act2["r"], act2["c"]) not in {(0, 1), (1, 0)}

    # 3. Performance test on crowded mid-game board (< 40ms for hard!)
    g3 = ChainReactionGame(difficulty="hard", first_actor="bot")
    g3.move_count = 24
    for r in range(ROWS):
        for c in range(COLS):
            if (r + c) % 3 == 0:
                g3.set_cell(r, c, "human", critical_mass(r, c) - 1)
            elif (r + c) % 3 == 1:
                g3.set_cell(r, c, "bot", critical_mass(r, c) - 1)
    t0 = time.perf_counter()
    act3 = g3.choose_bot_action(seed=42)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert dt_ms < 40.0, f"Chain Reaction hard AI took {dt_ms:.1f}ms (budget 40ms)"
    ev3 = g3.place("bot", act3["r"], act3["c"])
    assert ev3["seq"] == 1


def test_turn_events_resign_snapshot_and_full_match() -> None:
    game = ChainReactionGame(difficulty="normal", first_actor="human")
    ev_h = game.place("human", 0, 0)
    assert ev_h["seq"] == 1
    assert len(game.last_turn_events) == 1

    bot_act = game.choose_bot_action(seed=5)
    ev_b = game.place("bot", bot_act["r"], bot_act["c"])
    assert ev_b["seq"] == 2
    assert game.action_seq == 2
    assert game.event_seq == 2
    assert [e["actor"] for e in game.last_turn_events] == ["human", "bot"]

    snap = game.snapshot()
    assert snap["kind"] == "chain_reaction"
    assert snap["rows"] == ROWS
    assert snap["cols"] == COLS
    assert snap["action_seq"] == 2
    assert len(snap["last_turn_events"]) == 2
    assert len(snap["critical_mass_grid"]) == ROWS

    # Play out a compact match to elimination
    g_match = ChainReactionGame(difficulty="hard", first_actor="human")
    g_match.set_cell(0, 0, "human", 1)
    g_match.set_cell(0, 2, "human", 2)
    g_match.set_cell(0, 1, "bot", 2)
    g_match.move_count = 4
    g_match.place("human", 0, 0)
    assert g_match.finished is True
    assert g_match.winner == "human"

    # Resign check
    game.resign("human")
    assert game.finished is True
    assert game.winner == "bot"
    assert game.snapshot()["legal_moves"] == []
