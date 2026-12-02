from __future__ import annotations

import time

import pytest

from astrbot_plugin_game_companion.connect4 import (
    COLS,
    EMPTY,
    RED,
    ROWS,
    YELLOW,
    Connect4Game,
)


def test_gravity_drop_and_column_overflow_validation() -> None:
    game = Connect4Game(human_color=RED)

    assert game.legal_columns() == [0, 1, 2, 3, 4, 5, 6]
    assert game.drop_disc(3, RED) == (5, 3)
    assert game.drop_disc(3, YELLOW) == (4, 3)
    assert game.drop_disc(3, RED) == (3, 3)
    assert game.drop_disc(3, YELLOW) == (2, 3)
    assert game.drop_disc(3, RED) == (1, 3)
    assert game.drop_disc(3, YELLOW) == (0, 3)

    assert 3 not in game.legal_columns()
    with pytest.raises(ValueError, match="放满"):
        game.drop_disc(3, RED)
    with pytest.raises(ValueError, match="范围"):
        game.drop_disc(7, RED)
    with pytest.raises(ValueError, match="范围"):
        game.drop_disc(-1, RED)
    with pytest.raises(ValueError, match="轮到"):
        game.drop_disc(0, YELLOW)


def test_horizontal_vertical_and_diagonal_wins_with_exact_win_line_and_replay() -> None:
    # Horizontal win
    horiz = Connect4Game(human_color=RED)
    for col in range(3):
        horiz.drop_disc(col, RED)
        horiz.drop_disc(col, YELLOW)
    landing = horiz.drop_disc(3, RED)
    assert landing == (5, 3)
    assert horiz.finished is True
    assert horiz.winner == RED
    assert horiz.win_line == [[5, 0], [5, 1], [5, 2], [5, 3]]

    snap = horiz.snapshot()
    assert snap["kind"] == "connect4"
    assert snap["replay_supported"] is True
    assert len(snap["move_history"]) == 7
    assert snap["move_history"][0] == {
        "step": 1,
        "row": 5,
        "col": 0,
        "color": RED,
        "actor": "human",
        "label": "红方 第1列",
    }
    assert snap["move_history"][-1]["label"] == "红方 第4列"

    # Ascending diagonal win: (5,0), (4,1), (3,2), (2,3) for RED
    diag = Connect4Game(human_color=RED)
    sequence = [
        (0, RED),     # (5,0) R
        (1, YELLOW),  # (5,1) Y
        (1, RED),     # (4,1) R
        (2, YELLOW),  # (5,2) Y
        (3, RED),     # (5,3) R
        (2, YELLOW),  # (4,2) Y
        (2, RED),     # (3,2) R
        (3, YELLOW),  # (4,3) Y
        (6, RED),     # filler
        (3, YELLOW),  # (3,3) Y
        (3, RED),     # (2,3) R -> diagonal win!
    ]
    for col, color in sequence:
        diag.drop_disc(col, color)
    assert diag.finished is True
    assert diag.winner == RED
    assert len(diag.win_line) == 4
    assert sorted(diag.win_line) == [[2, 3], [3, 2], [4, 1], [5, 0]]

    # Vertical win
    vert = Connect4Game(human_color=RED)
    for _ in range(3):
        vert.drop_disc(4, RED)
        vert.drop_disc(5, YELLOW)
    vert.drop_disc(4, RED)
    assert vert.finished is True
    assert vert.winner == RED
    assert vert.win_line == [[2, 4], [3, 4], [4, 4], [5, 4]]

    # 5-in-a-row bridge still returns exact 4 contiguous coords containing winning move
    bridge = Connect4Game(human_color=RED)
    for c in (0, 1, 3, 4):
        bridge.drop_disc(c, RED)
        bridge.drop_disc(c, YELLOW)
    bridge.drop_disc(2, RED)
    assert bridge.finished is True
    assert bridge.winner == RED
    assert len(bridge.win_line) == 4
    assert [5, 2] in bridge.win_line


def test_snapshot_omits_move_history_while_playing() -> None:
    game = Connect4Game(human_color=RED)
    game.drop_disc(3, RED)
    game.drop_disc(2, YELLOW)

    snap = game.snapshot()
    assert snap["finished"] is False
    assert snap["replay_supported"] is True
    assert snap["move_history"] == []


def test_full_board_draw_detection() -> None:
    # Construct a 41-disc board with no 4-in-a-row and drop the 42nd disc cleanly.
    # Safe draw pattern (rows 0..5, cols 0..6):
    # Groups of 3 alternating per column-pair with no 4-in-a-row horizontally/vertically/diagonally:
    pattern = [
        [EMPTY, YELLOW, RED, YELLOW, RED, YELLOW, RED],
        [RED, YELLOW, RED, YELLOW, RED, YELLOW, RED],
        [YELLOW, RED, YELLOW, RED, YELLOW, RED, YELLOW],
        [YELLOW, RED, YELLOW, RED, YELLOW, RED, YELLOW],
        [RED, YELLOW, RED, YELLOW, RED, YELLOW, RED],
        [RED, YELLOW, RED, YELLOW, RED, YELLOW, RED],
    ]
    # Verify pattern has 21 RED and 20 YELLOW (so YELLOW drops the 42nd disc at (0,0) for draw!)
    red_count = sum(cell == RED for row in pattern for cell in row)
    yellow_count = sum(cell == YELLOW for row in pattern for cell in row)
    assert red_count == 21 and yellow_count == 20
    game = Connect4Game(
        human_color=RED,
        board=[row[:] for row in pattern],
        turn=YELLOW,
        history=[(5, 0, RED)] * 41,
    )
    game.drop_disc(0, YELLOW)
    assert game.finished is True
    assert game.draw is True
    assert game.winner == EMPTY
    assert game.legal_columns() == []


def test_tactical_state_reports_threat_fork_and_win() -> None:
    game = Connect4Game(human_color=RED)
    assert game.tactical_state(RED) == ""
    # Build open 3-in-a-row on bottom row cols 2, 3, 4 -> double threat (fork) at cols 1 & 5
    game.drop_disc(2, RED)
    game.drop_disc(0, YELLOW)
    game.drop_disc(3, RED)
    game.drop_disc(0, YELLOW)
    game.drop_disc(4, RED)
    assert game.tactical_state(RED) == "fork"
    game.drop_disc(1, YELLOW)
    assert game.tactical_state(RED) == "threat"
    game.drop_disc(5, RED)
    assert game.tactical_state(RED) == "win"


def test_undo_round_and_alias_restore_board_and_clear_win_state() -> None:
    game = Connect4Game(human_color=RED)
    game.drop_disc(3, RED)
    game.drop_disc(2, YELLOW)
    game.drop_disc(3, RED)
    game.drop_disc(2, YELLOW)

    removed = game.undo()
    assert removed == 2
    assert game.turn == RED
    assert game.board[4][3] == EMPTY
    assert game.board[4][2] == EMPTY
    assert len(game.history) == 2

    # Undo also works after finishing a game
    for col in (0, 1, 2):
        if game.turn == RED:
            game.drop_disc(col, RED)
        if not game.finished and game.turn == YELLOW:
            game.drop_disc(6, YELLOW)
    # Force quick win for RED on column 3
    g2 = Connect4Game(human_color=RED)
    for _ in range(3):
        g2.drop_disc(3, RED)
        g2.drop_disc(4, YELLOW)
    g2.drop_disc(3, RED)
    assert g2.finished is True and g2.winner == RED

    assert g2.undo_round() == 1
    assert g2.finished is False
    assert g2.winner == EMPTY
    assert g2.win_line == []
    assert g2.turn == RED


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_bot_ai_returns_legal_column_and_blocks_or_wins_tactically(
    difficulty: str,
) -> None:
    # Immediate Bot winning column
    win_game = Connect4Game(human_color=RED, difficulty=difficulty)  # type: ignore[arg-type]
    win_game.drop_disc(0, RED)
    win_game.drop_disc(3, YELLOW)
    win_game.drop_disc(0, RED)
    win_game.drop_disc(3, YELLOW)
    win_game.drop_disc(1, RED)
    win_game.drop_disc(3, YELLOW)
    win_game.drop_disc(6, RED)

    bot_col = win_game.choose_bot_move(seed=7)
    assert bot_col in win_game.legal_columns()
    if difficulty != "easy":
        assert bot_col == 3

    # Immediate Human threat -> normal/hard MUST block!
    block_game = Connect4Game(human_color=RED, difficulty=difficulty)  # type: ignore[arg-type]
    block_game.drop_disc(2, RED)
    block_game.drop_disc(6, YELLOW)
    block_game.drop_disc(3, RED)
    block_game.drop_disc(6, YELLOW)
    block_game.drop_disc(4, RED)
    # Human threatens horizontal win at col 1 or col 5
    col = block_game.choose_bot_move(seed=13)
    assert col in block_game.legal_columns()
    if difficulty != "easy":
        assert col in {1, 5}


def test_hard_bot_is_fast_and_plays_center_opening() -> None:
    game = Connect4Game(human_color=YELLOW, difficulty="hard")
    t0 = time.perf_counter()
    col = game.choose_bot_move(seed=1)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    assert col == 3  # Classic optimal center opening
    assert elapsed_ms < 250.0

    # Mid-game speed check
    game.drop_disc(col, RED)
    game.drop_disc(2, YELLOW)
    game.drop_disc(3, RED)
    game.drop_disc(4, YELLOW)
    t1 = time.perf_counter()
    next_col = game.choose_bot_move(seed=2)
    mid_ms = (time.perf_counter() - t1) * 1000
    assert 0 <= next_col < COLS
    assert mid_ms < 250.0
    assert ROWS == 6
