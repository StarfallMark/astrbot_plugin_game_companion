from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.coop_minesweeper import (
    MAX_SHIELDS,
    CoopMinesweeperGame,
)


def test_board_sizes_and_guaranteed_safe_3x3_first_click() -> None:
    easy = CoopMinesweeperGame(difficulty="easy")
    hard = CoopMinesweeperGame(difficulty="hard")

    assert (easy.rows, easy.cols, easy.total_mines) == (9, 9, 10)
    assert (hard.rows, hard.cols, hard.total_mines) == (10, 10, 16)
    assert easy.shields == MAX_SHIELDS == 3
    assert easy.finished is False
    assert easy.coop_won is False
    assert easy.winner == ""
    assert easy.draw is False

    # First click at (4, 4) MUST be safe AND entire 3x3 around (4, 4) has zero mines!
    ev = easy.reveal(4, 4)
    assert ev["hit_mine"] is False
    assert ev["revealed_count"] >= 9
    for r in range(3, 6):
        for c in range(3, 6):
            assert (r, c) not in easy._mines


def test_privacy_unrevealed_mines_never_exposed_while_active() -> None:
    # Click numbered cell (1, 1) adjacent to mine (0, 0) so game stays active
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0), (3, 3)},
    )
    game.reveal(1, 1)
    assert game.finished is False

    snap = game.snapshot(viewer_is_player=True)
    spec_snap = game.snapshot(viewer_is_player=False)
    assert snap == spec_snap
    assert game.public_snapshot() == snap
    assert "mines" not in snap
    assert snap["cells"][0][0] == {"state": "hidden", "adjacent": None, "by": ""}
    assert snap["cells"][3][3] == {"state": "hidden", "adjacent": None, "by": ""}


def test_shared_shield_defuses_mine_and_three_hits_cause_defeat() -> None:
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0), (0, 1), (0, 2)},
    )

    ev1 = game.reveal(0, 0)
    assert ev1["hit_mine"] is True
    assert ev1["defused"] is True
    assert game.shields == 2
    assert game.finished is False
    assert game.snapshot()["cells"][0][0]["state"] == "defused"

    game.reveal(0, 1)
    assert game.shields == 1
    assert game.finished is False

    ev3 = game.reveal(0, 2)
    assert ev3["finished"] is True
    assert game.shields == 0
    assert game.coop_won is False
    assert game.winner == "failed"


def test_flag_chord_and_full_safe_reveal_coop_victory() -> None:
    # 3x3 with mine at (0,0) and (2,2); click (1,1) [adj=2] -> single cell opens!
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=3,
        cols=3,
        _mines={(0, 0), (2, 2)},
    )
    game.reveal(1, 1)
    assert game.finished is False
    assert game.safe_revealed == 1

    # Chord fails before flags match adjacent count (2)
    with pytest.raises(ValueError, match="不匹配"):
        game.chord(1, 1)

    f1 = game.toggle_flag(0, 0)
    assert f1["flagged"] is True
    game.toggle_flag(2, 2)
    assert game.flags_placed == 2

    # Chord on (1, 1) reveals all 6 remaining safe cells -> CO-OP VICTORY!
    c_ev = game.chord(1, 1)
    assert c_ev["mines_hit"] == 0
    assert c_ev["finished"] is True
    assert c_ev["coop_won"] is True
    assert c_ev["winner"] == "team"
    assert game.safe_revealed == game.safe_total == 7


def test_bot_assist_solves_single_cell_and_subset_constraints_and_never_risks_shield_on_guess() -> None:
    # 1. Single-cell proven mine flag & proven safe reveal:
    # 4x4 with mines wall on row 0: (0,0), (0,1), (0,2), (0,3) -> reveal (3,3) opens rows 1..3,
    # wait: mines on (0,0), (0,1) + (2,2) leaves (0,2) hidden behind numbered frontier!
    # Cleanest setup: 3x3 with mine at (0,0); reveal (0,1), (1,0), (1,1), (0,2), (1,2), (2,0), (2,1) ->
    # actually let's test direct frontier on 4x4 with mines at (0,0), (0,1), (1,0):
    g = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0), (0, 1), (1, 0), (0, 3)},
    )
    # Reveal (1, 1) [adj=3] & (2, 1) [adj=1] & (1, 2) [adj=2] -> wait: let's reveal (3, 3) which flood-fills bottom!
    # Check adj of (3,3)=0 -> opens row 2,3 and cols 1..3 except (0,2),(0,3),(0,0),(0,1),(1,0)!
    g.reveal(3, 3)
    assert g.finished is False
    # (1, 2) has adj=2 (mines (0,1) and (0,3)) and hidden neighbors {(0,1), (0,2), (0,3)};
    # (2, 0) has adj=1 (mine (1,0)) and ONLY 1 hidden neighbor {(1,0)} -> 100% proven MINE!
    a1 = g.bot_assist()
    assert a1["action"] == "flag"
    assert (a1["row"], a1["col"]) in {(0, 0), (0, 1), (1, 0), (0, 3)}

    # Keep letting Bot solve logically until either win or pure-guess recommend
    for _ in range(10):
        if g.finished:
            break
        step = g.bot_assist()
        assert step["action"] in {"flag", "reveal", "recommend"}
        if step["action"] == "recommend":
            break
    # Zero shields ever lost by Bot's logical solver!
    assert g.shields == MAX_SHIELDS

    # 2. Coupled subset-difference rule (H1 < H2):
    # 2x4 board: mines at (0, 0) and (0, 2); reveal (1, 0)[adj=1], (1, 1)[adj=2], (1, 2)[adj=1], (1, 3)[adj=1]
    # Wait: H(1,0) = {(0,0),(0,1)} rem=1; H(1,1) = {(0,0),(0,1),(0,2)} rem=2!
    # Subset difference: H(1,1) - H(1,0) = {(0,2)} with rem_diff = 2 - 1 = 1 -> (0,2) 100% PROVEN MINE!
    sub = CoopMinesweeperGame(
        difficulty="normal",
        rows=2,
        cols=4,
        _mines={(0, 0), (0, 2)},
    )
    for col in range(4):
        sub._states[1][col] = "revealed"
    # Verify NO single-cell rule applies:
    # (1,0): adj=1, 2 hidden; (1,1): adj=2, 3 hidden; (1,2): adj=1, 3 hidden; (1,3): adj=1, 2 hidden.
    res = sub.bot_assist()
    assert res["action"] == "flag"
    assert (res["row"], res["col"]) == (0, 2)

    # 3. Pure ambiguity -> Bot returns "recommend" WITHOUT risking a shield!
    ambig = CoopMinesweeperGame(
        difficulty="normal",
        rows=2,
        cols=2,
        _mines={(0, 0)},
    )
    ambig._states[1][1] = "revealed"
    rec = ambig.bot_assist()
    assert rec["action"] == "recommend"
    assert ambig.shields == MAX_SHIELDS
    assert ambig.safe_revealed == 1


def test_auto_assist_toggle_and_resign() -> None:
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0), (0, 1), (1, 0), (0, 3)},
    )
    t = game.set_auto_assist(True)
    assert t["auto_assist"] is True

    # Safe reveal opens frontier -> automatic logical Bot assist flags a proven mine!
    ev = game.reveal(3, 3)
    assert "auto_assist_event" in ev
    assert ev["auto_assist_event"]["action"] in {"flag", "reveal"}
    assert game.shields == MAX_SHIELDS

    game.resign_human()
    assert game.finished is True
    assert game.coop_won is False
    assert game.winner == "failed"
