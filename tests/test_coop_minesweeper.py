from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.coop_minesweeper import (
    INITIAL_SONAR_CHARGES,
    JAMMED_COUNTS,
    MAX_RESONANCE,
    MAX_SHIELDS,
    MAX_SONAR_CHARGES,
    CoopMinesweeperGame,
)


def test_board_sizes_jammed_placement_and_guaranteed_safe_3x3_first_click() -> None:
    easy = CoopMinesweeperGame(difficulty="easy")
    hard = CoopMinesweeperGame(difficulty="hard")

    assert (easy.rows, easy.cols, easy.total_mines) == (9, 9, 10)
    assert (hard.rows, hard.cols, hard.total_mines) == (10, 10, 16)
    assert easy.shields == MAX_SHIELDS == 3
    assert easy.sonar_charges == INITIAL_SONAR_CHARGES == 3
    assert easy.max_sonar_charges == MAX_SONAR_CHARGES == 4
    assert easy.resonance == 0
    assert easy.max_resonance == MAX_RESONANCE == 100
    assert easy.finished is False
    assert easy.coop_won is False
    assert easy.winner == ""
    assert easy.draw is False

    # First click at (4, 4) MUST be safe, 3x3 around (4, 4) has zero mines, and jammed cells are placed outside 3x3!
    ev = easy.reveal(4, 4)
    assert ev["hit_mine"] is False
    assert ev["revealed_count"] >= 9
    assert easy.jammed_remaining == JAMMED_COUNTS["easy"]
    for r in range(3, 6):
        for c in range(3, 6):
            assert (r, c) not in easy._mines
            assert (r, c) not in easy._jammed
    for jr, jc in easy._jammed:
        assert (jr, jc) not in easy._mines
        assert easy._adjacent_mines(jr, jc) >= 1


def test_privacy_unrevealed_mines_and_hidden_jams_never_exposed_while_active() -> None:
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0), (3, 3)},
        _jammed={(2, 2)},
    )
    game.reveal(1, 1)
    assert game.finished is False

    snap = game.snapshot(viewer_is_player=True)
    spec_snap = game.snapshot(viewer_is_player=False)
    assert snap == spec_snap
    assert game.public_snapshot() == snap
    assert "mines" not in snap
    assert snap["cells"][0][0] == {
        "state": "hidden",
        "adjacent": None,
        "by": "",
        "jammed": False,
        "decoded": False,
        "scanned": False,
    }
    assert snap["cells"][3][3]["state"] == "hidden"
    # Hidden jammed cell MUST NOT leak jammed=True before being revealed!
    assert snap["cells"][2][2]["state"] == "hidden"
    assert snap["cells"][2][2]["jammed"] is False


def test_jammed_cell_reveal_chord_guard_and_sonar_scan_decode_and_zero_autoclear() -> None:
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0)},
        _jammed={(1, 1)},
    )
    # Reveal jammed numbered cell (1, 1): opens safely as jammed with adjacent=None!
    ev = game.reveal(1, 1)
    assert ev["hit_mine"] is False
    assert ev["jammed_hit"] is True
    snap = game.snapshot()
    assert snap["cells"][1][1]["state"] == "revealed"
    assert snap["cells"][1][1]["jammed"] is True
    assert snap["cells"][1][1]["adjacent"] is None
    assert snap["jammed_exposed"] == 1

    # Chord on a jammed cell is rejected until decoded by Bot's Sonar
    with pytest.raises(ValueError, match="干扰"):
        game.chord(1, 1)

    # Bot runs 3x3 Sonar Scan centered at (1, 1) -> reports aggregate 1 mine, decodes (1, 1)!
    scan_ev = game.sonar_scan(1, 1)
    assert scan_ev["action"] == "sonar_scan"
    assert scan_ev["mines_in_3x3"] == 1
    assert scan_ev["cells_decoded"] == [[1, 1]]
    assert scan_ev["sonar_charges"] == INITIAL_SONAR_CHARGES - 1
    assert "mines" not in game.snapshot()
    after_snap = game.snapshot()
    assert after_snap["cells"][1][1]["jammed"] is False
    assert after_snap["cells"][1][1]["decoded"] is True
    assert after_snap["cells"][1][1]["adjacent"] == 1
    assert after_snap["cells"][0][0]["scanned"] is True

    # Scanning the exact same sector again with no jammed cells left is rejected
    with pytest.raises(ValueError, match="已完成声呐扫描"):
        game.sonar_scan(1, 1)

    # Scanning a 0-mine 3x3 sector around (3, 3) auto-clears all hidden cells in that 3x3!
    zero_scan = game.sonar_scan(3, 3)
    assert zero_scan["mines_in_3x3"] == 0
    assert zero_scan["auto_cleared"] >= 4
    assert game.shields == MAX_SHIELDS


def test_sonar_equation_unlocks_bot_constraint_solver_without_cheating() -> None:
    # 3x3 board with single mine at (0, 0).
    # Reveal (2, 1) [adj=0? No, keep (0, 2) mine too? Let's craft a clean 2x3 board!]
    # 2x3 board, mines at (0, 0) and (0, 2).
    # Reveal (1, 0) [adj=1: {(0,0),(0,1)}] and (1, 2) [adj=1: {(0,1),(0,2)}], plus (1, 1) [adj=2].
    # Better: 3x3 board, mines at (0, 0).
    # Suppose ONLY (0, 2) is revealed [adj=0? no], let's do 2x4 board:
    # Mines at (0, 0). Reveal (1, 0)[adj=1 over {(0,0),(0,1)}].
    # Ambiguous alone! Now Sonar Scan at (1, 1) covers 2x3 = {(0,0),(0,1),(0,2),(1,0),(1,1),(1,2)} with mines_in_3x3 = 1!
    # Wait: H1 = {(0,0),(0,1)} rem=1; Sonar H2 = {(0,0),(0,1),(0,2),(1,1),(1,2)} rem=1 ->
    # Subset diff H2 - H1 = {(0,2),(1,1),(1,2)} rem_diff = 0 -> ALL 3 ARE 100% PROVEN SAFE!
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=2,
        cols=4,
        _mines={(0, 0)},
    )
    game._states[1][0] = "revealed"
    # Before sonar: (1,0) has adj=1 over {(0,0),(0,1),(1,1)} -> purely ambiguous!
    pre = game.bot_assist()
    assert pre["action"] == "recommend"

    # Bot scans (1, 1) -> 3x3 covers cols 0..2, rows 0..1 with 1 mine total!
    # H1((1,0)) = {(0,0),(0,1),(1,1)} rem=1; H2(sonar(1,1)) = {(0,0),(0,1),(0,2),(1,1),(1,2)} rem=1!
    # H1 < H2 and r2 - r1 == 0 -> (0, 2) and (1, 2) are 100% PROVEN SAFE!
    game.sonar_scan(1, 1)
    post = game.bot_assist()
    assert post["action"] == "reveal"
    assert (post["row"], post["col"]) in {(0, 2), (1, 2)}
    assert game.shields == MAX_SHIELDS


def test_resonance_recharges_sonar_and_restores_shield_without_flag_farming() -> None:
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0), (3, 3)},
    )
    # Lose 1 shield and spend 1 sonar charge
    game.reveal(0, 0)
    assert game.shields == 2
    game.sonar_scan(2, 2)
    assert game.sonar_charges == 2

    # Flag toggling MUST NOT grant resonance (no infinite farming!)
    res_before = game.resonance
    game.toggle_flag(0, 1)
    game.toggle_flag(0, 1)
    assert game.resonance == res_before

    # Push resonance over 100 via safe reveal -> restores +1 sonar AND +1 shield!
    game.resonance = 95
    ev = game.reveal(1, 1)
    assert ev["resonance_triggered"]["triggered"] is True
    assert ev["resonance_triggered"]["sonar_gained"] == 1
    assert ev["resonance_triggered"]["shield_gained"] == 1
    assert game.shields == 3
    assert game.sonar_charges == 3
    assert game.resonance < MAX_RESONANCE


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
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=3,
        cols=3,
        _mines={(0, 0), (2, 2)},
    )
    game.reveal(1, 1)
    assert game.finished is False
    assert game.safe_revealed == 1

    with pytest.raises(ValueError, match="不匹配"):
        game.chord(1, 1)

    f1 = game.toggle_flag(0, 0)
    assert f1["flagged"] is True
    game.toggle_flag(2, 2)
    assert game.flags_placed == 2

    c_ev = game.chord(1, 1)
    assert c_ev["mines_hit"] == 0
    assert c_ev["finished"] is True
    assert c_ev["coop_won"] is True
    assert c_ev["winner"] == "team"
    assert game.safe_revealed == game.safe_total == 7


def test_bot_assist_solves_single_cell_and_subset_constraints_and_never_risks_shield_on_guess() -> None:
    g = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0), (0, 1), (1, 0), (0, 3)},
    )
    g.reveal(3, 3)
    assert g.finished is False
    a1 = g.bot_assist()
    assert a1["action"] == "flag"
    assert (a1["row"], a1["col"]) in {(0, 0), (0, 1), (1, 0), (0, 3)}

    for _ in range(10):
        if g.finished:
            break
        step = g.bot_assist()
        assert step["action"] in {"flag", "reveal", "recommend"}
        if step["action"] == "recommend":
            break
    assert g.shields == MAX_SHIELDS

    # Coupled subset-difference rule (H1 < H2)
    sub = CoopMinesweeperGame(
        difficulty="normal",
        rows=2,
        cols=4,
        _mines={(0, 0), (0, 2)},
    )
    for col in range(4):
        sub._states[1][col] = "revealed"
    res = sub.bot_assist()
    assert res["action"] == "flag"
    assert (res["row"], res["col"]) == (0, 2)

    # Pure ambiguity -> Bot returns "recommend" WITHOUT risking a shield!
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


def test_auto_assist_partner_steps_toggle_and_resign() -> None:
    game = CoopMinesweeperGame(
        difficulty="normal",
        rows=4,
        cols=4,
        _mines={(0, 0), (0, 1), (1, 0), (0, 3)},
    )
    t = game.set_auto_assist(True)
    assert t["auto_assist"] is True

    ev = game.reveal(3, 3)
    assert "auto_assist_event" in ev
    assert ev["auto_assist_event"]["action"] in {"flag", "reveal"}
    assert len(ev["bot_steps"]) >= 1
    assert game.bot_moves >= 1
    assert game.human_moves == 1
    assert len(game.snapshot()["last_bot_steps"]) >= 1
    assert game.shields == MAX_SHIELDS

    game.resign_human()
    assert game.finished is True
    assert game.coop_won is False
    assert game.winner == "failed"
