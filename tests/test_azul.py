from __future__ import annotations

import time

import pytest

from astrbot_plugin_game_companion.azul import (
    BOARD_SIZE,
    BONUS_FULL_COL,
    BONUS_FULL_COLOR,
    BONUS_FULL_ROW,
    COLORS,
    NUM_FACTORIES,
    STARTER_TOKEN,
    TOTAL_TILES,
    WALL_PATTERN,
    AzulGame,
    wall_col_for,
)


def _count_total_tiles(game: AzulGame) -> int:
    total = len(game.bag) + len(game.discard) + len(game.center)
    total += sum(len(f) for f in game.factories)
    for board in (game.human, game.bot):
        total += sum(line.count for line in board.pattern_lines)
        total += sum(1 for item in board.floor if item != STARTER_TOKEN)
        total += sum(1 for row in board.wall for cell in row if cell)
    return total


def test_wall_pattern_latin_square_and_initial_supply() -> None:
    for r in range(BOARD_SIZE):
        assert len(set(WALL_PATTERN[r])) == BOARD_SIZE
        for c in range(BOARD_SIZE):
            color = WALL_PATTERN[r][c]
            assert color == COLORS[(c - r) % BOARD_SIZE]
            assert wall_col_for(r, color) == c
    for c in range(BOARD_SIZE):
        assert len({WALL_PATTERN[r][c] for r in range(BOARD_SIZE)}) == BOARD_SIZE

    game = AzulGame(seed=42)
    assert len(game.factories) == NUM_FACTORIES
    assert all(len(f) == 4 for f in game.factories)
    assert len(game.bag) == TOTAL_TILES - 20
    assert len(game.discard) == 0
    assert game.center == []
    assert game.center_has_starter is True
    assert _count_total_tiles(game) == TOTAL_TILES


def test_factory_draft_center_starter_overflow_and_validation() -> None:
    game = AzulGame(
        seed=1,
        factories=[
            ["emerald", "emerald", "ruby", "amber"],
            ["sapphire", "sapphire", "sapphire", "sapphire"],
            [],
            [],
            [],
        ],
        bag=["amethyst"] * 80,
    )
    assert game.legal_targets("factory", 0, "emerald") == [0, 1, 2, 3, 4, -1]
    assert game.legal_targets("factory", 0, "amethyst") == []

    # Human drafts 2 emerald from factory 0 into row 0 (capacity 1): 1 placed, 1 overflow to floor!
    ev1 = game.draft("human", source="factory", factory_index=0, color="emerald", target_row=0)
    assert ev1["taken"] == 2
    assert ev1["placed"] == 1
    assert ev1["overflow"] == 1
    assert game.factories[0] == []
    assert sorted(game.center) == sorted(["ruby", "amber"])
    assert game.human.pattern_lines[0].count == 1
    assert game.human.floor == ["emerald"]
    assert game.turn == "bot"

    # Bot drafts from center -> grabs starter token + sets next_round_starter = "bot"!
    ev2 = game.draft("bot", source="center", factory_index=None, color="ruby", target_row=1)
    assert ev2["took_starter"] is True
    assert game.center_has_starter is False
    assert game.next_round_starter == "bot"
    assert game.bot.floor == [STARTER_TOKEN]
    assert game.bot.pattern_lines[1].count == 1
    assert game.turn == "human"

    # Validation checks: cannot mix colors or place into full line
    with pytest.raises(ValueError, match="已满"):
        game.draft("human", source="center", color="amber", target_row=0)

    # Human places 4 sapphire into row 1 (cap 2) -> 2 placed, 2 overflow
    game.draft("human", source="factory", factory_index=1, color="sapphire", target_row=1)
    assert game.human.pattern_lines[1].count == 2
    assert game.human.floor == ["emerald", "sapphire", "sapphire"]

    # Bot cannot mix color on row 1 (already has ruby)
    with pytest.raises(ValueError, match="其他颜色"):
        game.draft("bot", source="center", color="amber", target_row=1)

    # Floor cap at 7 sends excess to discard
    game.bot.floor = ["ruby"] * 6
    game.draft("bot", source="center", color="amber", target_row=-1)
    # Round ended! Check tiling resolved and next round started with Bot first!
    assert game.round_number == 2
    assert game.turn == "bot"
    assert game.center_has_starter is True


def test_authentic_contiguous_chain_scoring_and_floor_clamp() -> None:
    game = AzulGame(seed=7, factories=[["emerald"], [], [], [], []], bag=["ruby"] * 40)

    # Pre-populate human wall with a horizontal + vertical cross around (2, 2) (emerald):
    # WALL_PATTERN[2][2] == COLORS[(2-2)%5] == "emerald"
    # Horizontal neighbors: (2, 0), (2, 1) -> h_chain = 3
    # Vertical neighbors: (1, 2), (3, 2), (4, 2) -> v_chain = 4
    game.human.wall[2][0] = True
    game.human.wall[2][1] = True
    game.human.wall[1][2] = True
    game.human.wall[3][2] = True
    game.human.wall[4][2] = True

    # Also test horizontal-only chain on row 0: (0, 4) already set, placing (0, 3) ("ruby") -> h=2, v=1 => 2 pts (NOT 3!)
    game.human.wall[0][4] = True
    game.human.pattern_lines[0].color = "ruby"
    game.human.pattern_lines[0].count = 1  # full

    # Row 2 needs 1 more emerald to complete (cap 3, currently 2)
    game.human.pattern_lines[2].color = "emerald"
    game.human.pattern_lines[2].count = 2

    # Incomplete row 4 (1 of 5) must persist untouched into next round!
    game.human.pattern_lines[4].color = "amber"
    game.human.pattern_lines[4].count = 1

    # Bot has floor penalty > current score -> must clamp to 0!
    game.bot.score = 2
    game.bot.floor = [STARTER_TOKEN, "ruby", "ruby", "ruby"]  # -1 -1 -2 -2 = -6

    # Human drafts the last tile in factory 0 into row 2 -> completes row 2 and ends round!
    res = game.draft("human", source="factory", factory_index=0, color="emerald", target_row=2)
    assert res["round_ended"] is True
    tiling = res["tiling_events"]
    assert len(tiling) == 2

    # Row 0: h=2, v=1 -> 2 pts
    assert tiling[0]["row"] == 0
    assert tiling[0]["col"] == 3
    assert tiling[0]["h_chain"] == 2
    assert tiling[0]["v_chain"] == 1
    assert tiling[0]["points"] == 2

    # Row 2: h=3, v=4 -> 3 + 4 = 7 pts!
    assert tiling[1]["row"] == 2
    assert tiling[1]["col"] == 2
    assert tiling[1]["h_chain"] == 3
    assert tiling[1]["v_chain"] == 4
    assert tiling[1]["points"] == 7

    assert game.human.score == 9
    # Bot score floored at 0 (not -4!)
    assert game.bot.score == 0
    assert game.human.pattern_lines[2].count == 0
    assert game.human.pattern_lines[2].color is None
    # Incomplete pattern line 4 persisted into Round 2!
    assert game.human.pattern_lines[4].color == "amber"
    assert game.human.pattern_lines[4].count == 1


def test_endgame_trigger_bonuses_and_row_tiebreaker() -> None:
    game = AzulGame(seed=99, factories=[["emerald"], [], [], [], []], bag=["ruby"] * 40)

    # Human has 4 of 5 on row 0 (missing col 0 = emerald), PLUS col 0 filled on rows 1..4,
    # PLUS emerald placed on rows 1..4 -> completing (0,0) finishes 1 row (+2), 1 col (+7), AND 1 full color (+10)!
    for c in range(1, BOARD_SIZE):
        game.human.wall[0][c] = True
    for r in range(1, BOARD_SIZE):
        game.human.wall[r][0] = True
        game.human.wall[r][wall_col_for(r, "emerald")] = True

    res = game.draft("human", source="factory", factory_index=0, color="emerald", target_row=0)
    assert game.finished is True
    assert game.winner == "human"
    assert game.human_completed_rows == 1
    assert game.human_completed_cols == 1
    assert game.human_completed_colors == 1

    bonuses = res["endgame_bonuses"]["human"]
    assert bonuses["row_bonus"] == BONUS_FULL_ROW
    assert bonuses["col_bonus"] == BONUS_FULL_COL
    assert bonuses["color_bonus"] == BONUS_FULL_COLOR
    assert bonuses["total_bonus"] == BONUS_FULL_ROW + BONUS_FULL_COL + BONUS_FULL_COLOR
    # Tiling (0,0) gives h=5, v=5 -> 10 pts + 19 bonuses = 29 pts
    assert game.human.score == 29

    # Test tie-breaker: equal final scores, human has more completed rows -> human wins
    g_tie = AzulGame(seed=5, factories=[["emerald"], [], [], [], []], bag=["ruby"] * 40)
    for c in range(1, BOARD_SIZE):
        g_tie.human.wall[0][c] = True
    # Human will score 5 (row chain) + 2 (row bonus) = 7
    g_tie.bot.score = 7  # Bot has 0 completed rows!
    g_tie.draft("human", source="factory", factory_index=0, color="emerald", target_row=0)
    assert g_tie.finished is True
    assert g_tie.human.score == g_tie.bot.score == 7
    assert g_tie.winner == "human"
    assert g_tie.win_reason == "tiebreaker_rows"

    # Test exact draw: equal score AND equal completed rows
    g_draw = AzulGame(seed=5, factories=[["emerald"], [], [], [], []], bag=["ruby"] * 40)
    for c in range(1, BOARD_SIZE):
        g_draw.human.wall[0][c] = True
        g_draw.bot.wall[0][c] = True
    g_draw.bot.wall[0][0] = True  # Bot also has 1 completed row
    g_draw.bot.score = 5  # Bot gets +2 row bonus -> 7, Human gets 5 + 2 = 7
    g_draw.draft("human", source="factory", factory_index=0, color="emerald", target_row=0)
    assert g_draw.finished is True
    assert g_draw.winner == "draw"
    assert g_draw.draw is True


def test_full_multiround_game_tile_conservation_bag_refill_and_ai_speed() -> None:
    """Play full games across all 3 difficulties asserting 100-tile conservation & <20ms AI."""
    for diff in ("easy", "normal", "hard"):
        game = AzulGame(difficulty=diff, first_actor="human", seed=123)
        max_bot_ms = 0.0
        saw_refill = False
        turns = 0

        while not game.finished and turns < 300:
            turns += 1
            assert _count_total_tiles(game) == TOTAL_TILES
            prev_bag = len(game.bag)
            actor = game.turn

            if actor == "bot":
                t0 = time.perf_counter()
                act = game.choose_bot_action(seed=turns)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                if dt_ms > max_bot_ms:
                    max_bot_ms = dt_ms
                game.draft("bot", **act)
            else:
                # Use normal AI to drive human side cleanly too
                legal = game.all_legal_actions("human")
                non_floor = [a for a in legal if a["target_row"] >= 0]
                chosen = non_floor[0] if non_floor else legal[0]
                game.draft("human", **chosen)

            if len(game.bag) > prev_bag:
                saw_refill = True
            assert _count_total_tiles(game) == TOTAL_TILES

        assert game.finished is True
        assert game.winner in {"human", "bot", "draw"}
        assert max_bot_ms < 20.0, f"Azul {diff} AI took {max_bot_ms:.1f}ms (budget 20ms)"
        assert game.round_number >= 4
        if game.round_number >= 6:
            assert saw_refill is True

    # Verify resign & snapshot contract
    g_res = AzulGame(seed=11)
    snap = g_res.snapshot()
    assert snap["kind"] == "azul"
    assert snap["action_seq"] == 0
    assert len(snap["legal_drafts"]) == NUM_FACTORIES
    g_res.resign("human")
    assert g_res.finished is True
    assert g_res.winner == "bot"
    assert g_res.action_seq == 1
    assert g_res.snapshot()["legal_drafts"] == {}
