from __future__ import annotations

import time

import pytest

from astrbot_plugin_game_companion.laser_chess import (
    COLS,
    DIR_E,
    DIR_N,
    DIR_S,
    DIR_W,
    MAX_RAY_STEPS,
    ROWS,
    LaserChessGame,
    LaserPiece,
)


def _empty_board() -> list[list[LaserPiece | None]]:
    return [[None for _ in range(COLS)] for _ in range(ROWS)]


def test_classic_board_symmetry_counts_and_safe_opening_lasers() -> None:
    game = LaserChessGame()
    assert len(game.board) == ROWS
    assert all(len(row) == COLS for row in game.board)
    assert game.turn == "human"
    assert game.winner == ""
    assert game.finished is False
    assert game.draw is False

    counts = {"human": {}, "bot": {}}
    for r in range(ROWS):
        for c in range(COLS):
            p = game.board[r][c]
            if p is None:
                continue
            counts[p.owner][p.type] = counts[p.owner].get(p.type, 0) + 1
            # Verify exact 180-degree rotational symmetry
            mirror = game.board[ROWS - 1 - r][COLS - 1 - c]
            assert mirror is not None
            assert mirror.type == p.type
            assert mirror.owner != p.owner
            assert mirror.ori == (p.ori + 2) % 4

    expected = {"sphinx": 1, "pharaoh": 1, "anubis": 2, "pyramid": 7, "scarab": 2}
    assert counts["human"] == expected
    assert counts["bot"] == expected

    # Opening lasers must NOT immediately kill a Pharaoh (or any piece)
    h_beam = game.preview_laser("human")
    b_beam = game.preview_laser("bot")
    assert h_beam["outcome"] == "out_of_bounds"
    assert h_beam["hit"] is None
    assert h_beam["bounce_count"] == 4
    assert b_beam["outcome"] == "out_of_bounds"
    assert b_beam["hit"] is None
    assert b_beam["bounce_count"] == 4


def test_pyramid_reflection_table_all_16_cases() -> None:
    """Verify exact 45-degree reflection for all 4 orientations x 4 incoming directions."""
    # (ori, enter_face) -> expected out_dir or None (destroyed)
    expected_map: dict[tuple[int, int], int | None] = {
        (0, DIR_N): DIR_E,
        (0, DIR_E): DIR_N,
        (0, DIR_S): None,
        (0, DIR_W): None,
        (1, DIR_E): DIR_S,
        (1, DIR_S): DIR_E,
        (1, DIR_W): None,
        (1, DIR_N): None,
        (2, DIR_S): DIR_W,
        (2, DIR_W): DIR_S,
        (2, DIR_N): None,
        (2, DIR_E): None,
        (3, DIR_W): DIR_N,
        (3, DIR_N): DIR_W,
        (3, DIR_E): None,
        (3, DIR_S): None,
    }

    # Place test pyramid at center (4, 5), shoot from each of the 4 sides
    # enter_face -> (sphinx_pos, sphinx_ori)
    shooters = {
        DIR_N: ((0, 5), DIR_S),  # enters from North (traveling South)
        DIR_E: ((4, 9), DIR_W),  # enters from East (traveling West)
        DIR_S: ((7, 5), DIR_N),  # enters from South (traveling North)
        DIR_W: ((4, 0), DIR_E),  # enters from West (traveling East)
    }

    for ori in range(4):
        for enter_face, (spos, sori) in shooters.items():
            board = _empty_board()
            board[spos[0]][spos[1]] = LaserPiece("sphinx", "human", sori)
            board[4][5] = LaserPiece("pyramid", "bot", ori)
            game = LaserChessGame(board=board)
            beam = game.trace_laser("human")
            expected_out = expected_map[(ori, enter_face)]
            if expected_out is None:
                assert beam["outcome"] == "destroyed", f"ori={ori}, enter={enter_face}"
                assert beam["hit"] == {
                    "r": 4,
                    "c": 5,
                    "piece_type": "pyramid",
                    "owner": "bot",
                }
                assert beam["bounce_count"] == 0
            else:
                assert beam["outcome"] == "out_of_bounds", f"ori={ori}, enter={enter_face}"
                assert beam["bounce_count"] == 1
                assert beam["bounces"][0]["out_dir"] == expected_out


def test_scarab_reflection_all_16_cases_indestructible() -> None:
    expected_slash = {DIR_N: DIR_W, DIR_W: DIR_N, DIR_S: DIR_E, DIR_E: DIR_S}
    expected_backslash = {DIR_N: DIR_E, DIR_E: DIR_N, DIR_S: DIR_W, DIR_W: DIR_S}
    shooters = {
        DIR_N: ((0, 5), DIR_S),
        DIR_E: ((4, 9), DIR_W),
        DIR_S: ((7, 5), DIR_N),
        DIR_W: ((4, 0), DIR_E),
    }

    for ori in range(4):
        table = expected_slash if ori % 2 == 0 else expected_backslash
        for enter_face, (spos, sori) in shooters.items():
            board = _empty_board()
            board[spos[0]][spos[1]] = LaserPiece("sphinx", "human", sori)
            board[4][5] = LaserPiece("scarab", "bot", ori)
            game = LaserChessGame(board=board)
            beam = game.trace_laser("human")
            assert beam["outcome"] == "out_of_bounds"
            assert beam["hit"] is None
            assert beam["bounce_count"] == 1
            assert beam["bounces"][0]["out_dir"] == table[enter_face]


def test_anubis_shield_and_vulnerability_all_16_cases() -> None:
    shooters = {
        DIR_N: ((0, 5), DIR_S),
        DIR_E: ((4, 9), DIR_W),
        DIR_S: ((7, 5), DIR_N),
        DIR_W: ((4, 0), DIR_E),
    }
    for ori in range(4):
        for enter_face, (spos, sori) in shooters.items():
            board = _empty_board()
            board[spos[0]][spos[1]] = LaserPiece("sphinx", "human", sori)
            board[4][5] = LaserPiece("anubis", "bot", ori)
            game = LaserChessGame(board=board)
            beam = game.trace_laser("human")
            if enter_face == ori:
                assert beam["outcome"] == "absorbed"
            else:
                assert beam["outcome"] == "destroyed"
            assert beam["hit"]["piece_type"] == "anubis"


def test_sphinx_movement_rotation_and_immunity() -> None:
    board = _empty_board()
    board[7][9] = LaserPiece("sphinx", "human", DIR_N)
    board[0][0] = LaserPiece("sphinx", "bot", DIR_S)
    board[7][0] = LaserPiece("pyramid", "human", 0)  # N & E mirror -> directs bot S beam East to (7,9)!
    board[0][5] = LaserPiece("pharaoh", "bot", DIR_S)
    board[7][4] = LaserPiece("pharaoh", "human", DIR_N)
    game = LaserChessGame(board=board, first_actor="human")

    # Sphinx cannot move
    with pytest.raises(ValueError, match="激光塔"):
        game.apply_move("human", from_r=7, from_c=9, action="move", to_r=6, to_c=9)

    # Human Sphinx at DIR_N (0) cannot rotate CW to DIR_E (1 = out of bounds)
    with pytest.raises(ValueError, match="激光塔"):
        game.apply_move("human", from_r=7, from_c=9, action="rotate_cw")

    # Human Sphinx legal_actions_for reflects only CCW from DIR_N
    info = game.legal_actions_for("human", 7, 9)
    assert info["moves"] == []
    assert info["can_rotate_cw"] is False
    assert info["can_rotate_ccw"] is True

    # Rotate human Sphinx CCW -> DIR_W (3); beam hits human Pharaoh at (7,4)? Wait: move pharaoh first!
    board[7][4] = None
    board[5][4] = LaserPiece("pharaoh", "human", DIR_N)
    ev = game.apply_move("human", from_r=7, from_c=9, action="rotate_ccw")
    assert game.board[7][9].ori == DIR_W
    assert ev["finished"] is False

    # Now trace bot laser: (0,0) S -> (7,0) pyramid ori=0 reflects E -> hits human Sphinx at (7,9) -> absorbed!
    bot_beam = game.trace_laser("bot")
    assert bot_beam["outcome"] == "absorbed"
    assert bot_beam["hit"]["piece_type"] == "sphinx"
    assert bot_beam["hit"]["owner"] == "human"


def test_scarab_swap_rules_and_corner_restrictions() -> None:
    board = _empty_board()
    board[7][9] = LaserPiece("sphinx", "human", DIR_N)
    board[0][0] = LaserPiece("sphinx", "bot", DIR_S)
    board[0][5] = LaserPiece("pharaoh", "bot", DIR_S)
    board[7][4] = LaserPiece("pharaoh", "human", DIR_N)

    board[4][4] = LaserPiece("scarab", "human", 0)
    board[4][5] = LaserPiece("pyramid", "bot", 2)
    board[3][4] = LaserPiece("anubis", "human", 1)
    board[5][4] = LaserPiece("scarab", "bot", 1)
    board[6][8] = LaserPiece("scarab", "human", 0)
    game = LaserChessGame(board=board, first_actor="human")

    # Cannot swap with another scarab
    with pytest.raises(ValueError):
        game.apply_move("human", from_r=4, from_c=4, action="move", to_r=5, to_c=4)

    # Cannot enter reserved Sphinx corner (7, 9)
    with pytest.raises(ValueError, match="角落"):
        game.apply_move("human", from_r=6, from_c=8, action="move", to_r=7, to_c=9)

    # CAN swap with adjacent enemy pyramid — keeps both pieces' ori and owner!
    ev = game.apply_move("human", from_r=4, from_c=4, action="move", to_r=4, to_c=5)
    assert ev["move"]["swapped"] is True
    assert game.board[4][5].type == "scarab"
    assert game.board[4][5].owner == "human"
    assert game.board[4][5].ori == 0
    assert game.board[4][4].type == "pyramid"
    assert game.board[4][4].owner == "bot"
    assert game.board[4][4].ori == 2


def test_self_pharaoh_kill_loses_and_multibounce_sniper_kill_tracks_bounces() -> None:
    # Test 1: Self-Pharaoh kill
    board1 = _empty_board()
    board1[7][9] = LaserPiece("sphinx", "human", DIR_N)
    board1[0][0] = LaserPiece("sphinx", "bot", DIR_S)
    board1[0][5] = LaserPiece("pharaoh", "bot", DIR_S)
    board1[7][5] = LaserPiece("pharaoh", "human", DIR_N)
    g1 = LaserChessGame(board=board1, first_actor="human")

    # Rotating human Sphinx to W fires directly into own Pharaoh at (7,5)!
    ev1 = g1.apply_move("human", from_r=7, from_c=9, action="rotate_ccw")
    assert g1.finished is True
    assert g1.winner == "bot"
    assert g1.win_reason == "self_pharaoh_destroyed"
    assert ev1["destroyed"]["piece_type"] == "pharaoh"
    assert ev1["destroyed"]["owner"] == "human"

    # Test 2: 3-bounce sniper kill of Bot Pharaoh updates max_kill_bounces == 3
    board2 = _empty_board()
    board2[7][9] = LaserPiece("sphinx", "human", DIR_N)
    board2[0][0] = LaserPiece("sphinx", "bot", DIR_S)
    board2[7][4] = LaserPiece("pharaoh", "human", DIR_N)
    board2[0][5] = LaserPiece("pharaoh", "bot", DIR_S)
    # Path: (7,9) N -> (4,9) pyramid ori=2 (S->W) -> (4,2) pyramid ori=0 (E->N)
    # -> (0,2) pyramid ori=1 (S->E) -> (0,5) Bot Pharaoh!
    # Start (0,2) at ori=0, human rotates it CW to ori=1!
    board2[4][9] = LaserPiece("pyramid", "human", 2)
    board2[4][2] = LaserPiece("pyramid", "human", 0)
    board2[0][2] = LaserPiece("pyramid", "human", 0)
    g2 = LaserChessGame(board=board2, first_actor="human")

    ev2 = g2.apply_move("human", from_r=0, from_c=2, action="rotate_cw")
    assert g2.finished is True
    assert g2.winner == "human"
    assert g2.win_reason == "pharaoh_destroyed"
    assert ev2["laser"]["bounce_count"] == 3
    assert g2.max_kill_bounces == 3
    assert g2.snapshot()["max_kill_bounces"] == 3


def test_laser_loop_guard_prevents_infinite_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    import astrbot_plugin_game_companion.laser_chess as lc

    board = _empty_board()
    board[7][9] = LaserPiece("sphinx", "human", DIR_N)
    board[0][0] = LaserPiece("sphinx", "bot", DIR_S)
    # Multi-bounce optical zig-zag across Scarabs:
    # (7,9) N -> (4,9) \ (S->W) -> (4,2) / (E->S) -> (6,2) \ (N->E) -> (6,7) / (W->N) -> (1,7) \ (S->W) -> OOB
    board[4][9] = LaserPiece("scarab", "human", 1)
    board[4][2] = LaserPiece("scarab", "human", 0)
    board[6][2] = LaserPiece("scarab", "human", 1)
    board[6][7] = LaserPiece("scarab", "human", 0)
    board[1][7] = LaserPiece("scarab", "human", 1)
    game = LaserChessGame(board=board)

    full_beam = game.trace_laser("human")
    assert full_beam["loop_guard_triggered"] is False
    assert full_beam["bounce_count"] == 5
    assert full_beam["steps"] > 10

    # Verify hard step cap (MAX_RAY_STEPS) terminates safely without hanging
    monkeypatch.setattr(lc, "MAX_RAY_STEPS", 8)
    capped = game.trace_laser("human")
    assert capped["loop_guard_triggered"] is True
    assert capped["outcome"] == "absorbed"
    assert capped["steps"] == 8
    assert capped["hit"] is None
    assert MAX_RAY_STEPS == 160


def test_bot_ai_takes_immediate_kill_avoids_suicide_and_blocks_threat_under_80ms() -> None:
    # 1. Bot immediately takes 1-move Pharaoh kill
    board1 = _empty_board()
    board1[0][0] = LaserPiece("sphinx", "bot", DIR_S)
    board1[7][9] = LaserPiece("sphinx", "human", DIR_N)
    board1[0][5] = LaserPiece("pharaoh", "bot", DIR_S)
    board1[5][6] = LaserPiece("pharaoh", "human", DIR_N)
    # Bot pyramid at (5,0) with ori=3; rotating CW to ori=0 (N&E) fires straight into Human Pharaoh (5,6)!
    board1[5][0] = LaserPiece("pyramid", "bot", 3)
    g1 = LaserChessGame(board=board1, first_actor="bot", difficulty="normal")
    act1 = g1.choose_bot_action(seed=42)
    ev1 = g1.apply_move("bot", **act1)
    assert g1.winner == "bot"
    assert ev1["destroyed"]["piece_type"] == "pharaoh"

    # 2. Bot strictly avoids self-Pharaoh suicide even on easy
    board2 = _empty_board()
    board2[0][0] = LaserPiece("sphinx", "bot", DIR_S)
    board2[7][9] = LaserPiece("sphinx", "human", DIR_N)
    board2[0][4] = LaserPiece("pharaoh", "bot", DIR_S)  # rotating sphinx to E kills own pharaoh!
    board2[7][4] = LaserPiece("pharaoh", "human", DIR_N)
    board2[3][3] = LaserPiece("pyramid", "bot", 0)
    g2 = LaserChessGame(board=board2, first_actor="bot", difficulty="easy")
    for s in range(5):
        act2 = g2.choose_bot_action(seed=s)
        assert not (act2["from_r"] == 0 and act2["from_c"] == 0)

    # 3. Hard AI detects 1-move Human Pharaoh mate and defends/blocks it!
    board3 = _empty_board()
    board3[0][0] = LaserPiece("sphinx", "bot", DIR_S)
    board3[7][9] = LaserPiece("sphinx", "human", DIR_N)
    board3[0][5] = LaserPiece("pharaoh", "bot", DIR_S)
    board3[7][4] = LaserPiece("pharaoh", "human", DIR_N)
    # Human pyramid at (0,9) currently ori=1 (S->E = harmless),
    # but rotating it CW to ori=2 (S->W) will shoot straight West into Bot Pharaoh at (0,5)!
    board3[0][9] = LaserPiece("pyramid", "human", 1)
    g3 = LaserChessGame(board=board3, first_actor="bot", difficulty="hard")
    act3 = g3.choose_bot_action(seed=7)
    g3.apply_move("bot", **act3)
    # Bot must have moved its Pharaoh off row 0 so Human cannot kill it by rotating (0,9)!
    assert g3.board[0][5] is None

    # 4. Performance benchmark on full classic board (< 80ms for hard!)
    g_perf = LaserChessGame(difficulty="hard", first_actor="bot")
    t0 = time.perf_counter()
    act_perf = g_perf.choose_bot_action(seed=1)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 80.0, f"Hard AI took {elapsed_ms:.1f}ms (budget 80ms)"
    ev_perf = g_perf.apply_move("bot", **act_perf)
    assert ev_perf["seq"] == 1


def test_turn_events_resign_and_snapshot_contract() -> None:
    game = LaserChessGame(difficulty="normal", first_actor="human")
    # Human moves a pyramid, then Bot replies
    ev_h = game.apply_move("human", from_r=6, from_c=7, action="rotate_cw")
    assert ev_h["seq"] == 1
    assert len(game.turn_events) == 1

    bot_act = game.choose_bot_action(seed=9)
    ev_b = game.apply_move("bot", **bot_act)
    assert ev_b["seq"] == 2
    assert game.action_seq == 2
    assert game.event_seq == 2
    assert len(game.turn_events) == 2
    assert [e["actor"] for e in game.turn_events] == ["human", "bot"]
    assert all("state_after" in e and "laser" in e for e in game.turn_events)

    snap = game.snapshot()
    assert snap["kind"] == "laser_chess"
    assert snap["action_seq"] == 2
    assert snap["last_laser"] is not None
    assert len(snap["turn_events"]) == 2
    assert isinstance(snap["legal_actions"], dict) and len(snap["legal_actions"]) > 0

    res = game.resign("human")
    assert res["winner"] == "bot"
    assert game.finished is True
    assert game.winner == "bot"
    assert game.snapshot()["legal_actions"] == {}
