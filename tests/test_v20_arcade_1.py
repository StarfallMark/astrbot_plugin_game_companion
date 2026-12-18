"""Comprehensive unit & simulation tests for v0.20.0 Arcade Pack 1 engines:

- TetrisVsGame (星穹俄罗斯方块对战)
- AirHockeyGame (霓虹空气曲棍球)
- BubbleBobbleGame (星晶泡泡龙对决)
"""

from __future__ import annotations

import json
import math
import random

import pytest
from astrbot_plugin_game_companion.games_v20.air_hockey import (
    BOT_PROFILES,
    DEFAULT_TARGET_GOALS,
    GOAL_WIDTH,
    MALLET_RADIUS,
    POWERUP_SPECS,
    PUCK_RADIUS,
    RINK_HEIGHT,
    RINK_WIDTH,
    AirHockeyGame,
)
from astrbot_plugin_game_companion.games_v20.base import (
    V20_SPECS_BY_TYPE,
    V20DuelProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.bubble_bobble import (
    BOARD_WIDTH as BUBBLE_BOARD_WIDTH,
)
from astrbot_plugin_game_companion.games_v20.bubble_bobble import (
    BUBBLE_COLORS,
    BUBBLE_DIAMETER,
    BUBBLE_RADIUS,
    GRID_COLS,
    GRID_ROWS,
    SHOOTER_X,
    SHOOTER_Y,
    BubbleBobbleGame,
    cell_center,
    compute_bubble_garbage,
    empty_hex_grid,
    find_floating_bubbles,
    hex_neighbors,
    remaining_bubbles,
)
from astrbot_plugin_game_companion.games_v20.tetris_vs import (
    BOARD_HEIGHT,
    BOARD_WIDTH,
    GARBAGE_CELL,
    PIECE_TYPES,
    SevenBag,
    TetrisVsGame,
    board_checksum,
    compute_garbage_attack,
    empty_grid,
    piece_bounds,
)

# =============================================================================
# 0. Shared V20 Duel Protocol & Registry Compliance
# =============================================================================


@pytest.mark.parametrize(
    ("game_type", "cls", "supports_solo"),
    [
        ("tetris_vs", TetrisVsGame, True),
        ("air_hockey", AirHockeyGame, False),
        ("bubble_bobble", BubbleBobbleGame, True),
    ],
)
def test_v20_duel_contract_and_registry(
    game_type: str, cls: type, supports_solo: bool
) -> None:
    loaded = load_v20_game_class(game_type)
    assert loaded is cls

    spec = V20_SPECS_BY_TYPE[game_type]
    assert cls.GAME_TYPE == game_type
    assert cls.GAME_KIND == "duel"
    assert cls.TITLE_ZH == spec.title_zh
    assert cls.MIN_PLAYERS == 1
    assert cls.MAX_PLAYERS == 2
    assert cls.DEFAULT_PLAYERS == 2
    assert cls.SUPPORTS_SOLO is supports_solo
    assert cls.SUPPORTS_COOP is False

    game = cls(difficulty="normal", mode="duel", seed=42, unused_extra="ignored")
    assert isinstance(game, V20DuelProtocol)
    assert game.difficulty == "normal"
    assert game.mode == "duel"
    assert game.phase == "playing"
    assert game.finished is False
    assert game.winner is None
    assert game.winner_ids == []
    assert game.turn == "human"
    assert game.move_count == 0
    assert isinstance(game.status_text, str) and game.status_text
    assert isinstance(game.events, list) and len(game.events) >= 1

    snap = game.to_dict("human")
    assert snap["game_type"] == game_type
    assert snap["game_kind"] == "duel"
    assert snap["finished"] is False
    json.dumps(snap, ensure_ascii=False)

    summary = game.get_result_summary()
    assert summary["game_type"] == game_type
    assert summary["finished"] is False
    json.dumps(summary, ensure_ascii=False)

    # Invalid actor & unknown action rejected
    with pytest.raises(ValueError):
        game.apply_action("unknown_actor", {"action": "forfeit"})
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "not_a_real_action"})

    # Forfeit finishes game cleanly & blocks subsequent moves
    res = game.apply_action("human", {"action": "forfeit"})
    assert res["ok"] is True
    assert game.finished is True
    assert game.phase == "finished"
    assert game.winner == "bot"
    assert game.winner_ids == ["bot"]
    assert game.is_bot_turn() is False
    assert game.bot_step() is None

    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "forfeit"})


# =============================================================================
# 1. TetrisVsGame (星穹俄罗斯方块对战)
# =============================================================================


def test_tetris_seven_bag_invariant_and_fair_duel_sequence() -> None:
    bag = SevenBag(random.Random(12345))
    drawn = [bag.pop_next() for _ in range(70)]
    assert len(drawn) == 70
    for chunk_start in range(0, 70, 7):
        chunk = drawn[chunk_start : chunk_start + 7]
        assert set(chunk) == set(PIECE_TYPES)
        assert len(chunk) == 7

    game = TetrisVsGame(difficulty="normal", mode="duel", seed=2026)
    assert game.human.current_piece == game.bot.current_piece
    assert game.human.next_preview() == game.bot.next_preview()
    assert len(game.human.next_preview()) == 5


def test_tetris_garbage_attack_table_rules() -> None:
    # Base normal clears
    assert compute_garbage_attack(0) == 0
    assert compute_garbage_attack(1) == 0
    assert compute_garbage_attack(2) == 1
    assert compute_garbage_attack(3) == 2
    assert compute_garbage_attack(4) == 4

    # T-Spin clears
    assert compute_garbage_attack(1, t_spin=True) == 2
    assert compute_garbage_attack(2, t_spin=True) == 4
    assert compute_garbage_attack(3, t_spin=True) == 6

    # Back-to-Back +1 on difficult clears only
    assert compute_garbage_attack(4, b2b_active=True) == 5
    assert compute_garbage_attack(2, t_spin=True, b2b_active=True) == 5
    assert compute_garbage_attack(2, t_spin=False, b2b_active=True) == 1

    # Combo bonus
    assert compute_garbage_attack(1, combo=1) == 0
    assert compute_garbage_attack(1, combo=2) == 1
    assert compute_garbage_attack(1, combo=4) == 2
    assert compute_garbage_attack(1, combo=6) == 3
    assert compute_garbage_attack(1, combo=8) == 4

    # Perfect clear +6
    assert compute_garbage_attack(4, perfect_clear=True) == 10


def test_tetris_hold_line_clear_tetris_and_garbage_cancellation() -> None:
    game = TetrisVsGame(difficulty="normal", mode="duel", seed=77)

    # Test Hold slot & double-hold rejection
    p0 = game.human.current_piece
    p1 = game.human.next_preview()[0]
    h_res = game.apply_action("human", {"action": "hold"})
    assert h_res["ok"] is True
    assert game.human.hold_piece == p0
    assert game.human.current_piece == p1
    assert game.turn == "human"  # Hold does not consume turn

    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "hold"})

    # Prepare a 4-line Tetris well in col 9 and force human current piece = "I"
    game.human.grid = empty_grid()
    for r in range(16, 20):
        for c in range(9):
            game.human.grid[r][c] = "J"
    game.human.current_piece = "I"
    game.human.hold_used_this_turn = False
    game.human.pending_garbage = 2  # Should cancel 2, send net 2 to bot!

    drop_res = game.apply_action(
        "human",
        {"action": "drop_piece", "col": 9, "rotation": 1, "use_hold": False, "t_spin": False},
    )
    assert drop_res["ok"] is True
    assert drop_res["lines_cleared"] == 4
    assert drop_res["perfect_clear"] is True
    # Tetris (4) + Perfect Clear (6) = 10 attack; cancels 2 pending -> sends 8 to bot
    assert drop_res["attack"] == 10
    assert drop_res["garbage_cancelled"] == 2
    assert drop_res["garbage_sent"] == 8
    assert game.human.pending_garbage == 0
    assert game.bot.pending_garbage == 8
    assert game.human.b2b is True
    assert game.human.tetrises == 1
    assert game.is_bot_turn() is True

    # Bot takes a turn; if bot doesn't clear lines, bot receives pending garbage rows
    bot_res = game.bot_step()
    assert bot_res is not None
    assert bot_res["actor"] == "bot"
    if bot_res["lines_cleared"] == 0:
        assert bot_res["garbage_received"] == 8
        # Verify garbage cells 'G' with exactly 1 hole per garbage row
        for r in range(BOARD_HEIGHT - 8, BOARD_HEIGHT):
            g_count = sum(1 for cell in game.bot.grid[r] if cell == GARBAGE_CELL)
            empty_count = sum(1 for cell in game.bot.grid[r] if cell is None)
            assert g_count == BOARD_WIDTH - 1
            assert empty_count == 1
    assert game.turn == "human"


def test_tetris_t_spin_double_and_fake_t_spin_rejected() -> None:
    game = TetrisVsGame(difficulty="normal", mode="duel", seed=99)

    # Classic 3-corner T-Spin Double slot (overhang at row 17 col 2, cavity at rows 18-19 cols 2-4)
    # T rot 2 shape: ((0,0),(0,1),(0,2),(1,1)) -> placed at row=18, col=2 occupies:
    # (18,2), (18,3), (18,4), (19,3); center=(18,3); diagonals: (17,2),(17,4),(19,2),(19,4)
    grid = empty_grid()
    grid[17][2] = "L"  # Overhang (3rd corner!)
    for c in range(BOARD_WIDTH):
        if c not in (2, 3, 4):
            grid[18][c] = "S"
        if c != 3:
            grid[19][c] = "Z"
    game.human.grid = grid
    game.human.current_piece = "T"

    res = game.apply_action(
        "human",
        {"action": "drop_piece", "col": 2, "rotation": 2, "t_spin": True},
    )
    assert res["lines_cleared"] == 2
    assert res["is_t_spin"] is True
    assert res["attack"] == 4  # T-Spin Double = 4 garbage!
    assert game.human.t_spins == 1
    assert game.human.b2b is True
    assert game.bot.pending_garbage == 4

    # Bot step to return turn
    game.bot_step()

    # Fake T-spin on flat empty board must NOT trigger T-Spin
    game.human.grid = empty_grid()
    game.human.current_piece = "T"
    fake_res = game.apply_action(
        "human",
        {"action": "drop_piece", "col": 3, "rotation": 0, "t_spin": True},
    )
    assert fake_res["is_t_spin"] is False
    assert fake_res["attack"] == 0


def test_tetris_sync_snapshot_anticheat_and_solo_sprint() -> None:
    solo = TetrisVsGame(difficulty="normal", mode="solo", seed=55, target_lines=10)
    assert solo.mode == "solo"
    assert solo.bot is not None  # internal object exists, omitted in to_dict for solo
    assert solo.to_dict()["bot"] is None

    # Valid sync_snapshot with exact checksum
    custom_grid = empty_grid()
    custom_grid[19][0] = "I"
    custom_grid[19][1] = "I"
    good_crc = board_checksum(custom_grid)
    sync_res = solo.apply_action(
        "human",
        {
            "action": "sync_snapshot",
            "grid": custom_grid,
            "checksum": good_crc,
            "pieces_delta": 4,
            "lines_delta": 6,
            "score_delta": 2400,
        },
    )
    assert sync_res["ok"] is True
    assert solo.human.lines_cleared == 6
    assert solo.human.score == 2400
    assert solo.finished is False

    # Tampered checksum rejected
    with pytest.raises(ValueError, match="校验和"):
        solo.apply_action(
            "human",
            {
                "action": "sync_snapshot",
                "grid": custom_grid,
                "checksum": "deadbeef",
            },
        )

    # Impossible score jump rejected
    with pytest.raises(ValueError, match="反作弊"):
        solo.apply_action(
            "human",
            {
                "action": "sync_snapshot",
                "pieces_delta": 1,
                "lines_delta": 0,
                "score_delta": 500_000,
            },
        )

    # Garbage sent with 0 lines cleared rejected
    with pytest.raises(ValueError, match="反作弊"):
        solo.apply_action(
            "human",
            {
                "action": "sync_snapshot",
                "pieces_delta": 1,
                "lines_delta": 0,
                "garbage_sent": 4,
            },
        )

    # Completing sprint target via finish_realtime wins solo
    fin_res = solo.apply_action(
        "human",
        {
            "action": "finish_realtime",
            "lines_cleared": 10,
            "pieces_placed": 25,
            "score": 5200,
            "reason": "sprint_clear",
        },
    )
    assert fin_res["finished"] is True
    assert solo.winner == "human"
    assert solo.winner_ids == ["human"]


def test_tetris_dellacherie_hard_ai_clears_lines_and_full_duel_terminates() -> None:
    game = TetrisVsGame(
        difficulty="hard",
        mode="duel",
        seed=31415,
        hurry_up_pieces=24,
        max_pieces=60,
    )

    # Let human drop simple columns while hard Dellacherie bot plays intelligently
    turns = 0
    while not game.finished and turns < 140:
        turns += 1
        # Human picks a valid safe column/rotation
        piece = game.human.current_piece
        _, width = piece_bounds(piece, 0)
        col = (turns * 3) % (BOARD_WIDTH - width + 1)
        game.apply_action("human", {"action": "drop_piece", "col": col, "rotation": 0})
        if game.is_bot_turn():
            b_res = game.bot_step()
            assert b_res is not None

    assert game.finished is True
    assert game.winner in ("human", "bot", "draw")
    # Verify hard bot stayed cleanly alive & cleared lines with Pierre-Dellacherie
    assert game.bot.pieces_placed >= 10
    assert game.bot.lines_cleared >= 2 or game.winner == "bot"
    json.dumps(game.to_dict(), ensure_ascii=False)
    json.dumps(game.get_result_summary(), ensure_ascii=False)


# =============================================================================
# 2. AirHockeyGame (霓虹空气曲棍球)
# =============================================================================


def test_air_hockey_geometry_profiles_and_powerups_exported() -> None:
    with pytest.raises(ValueError):
        AirHockeyGame(mode="solo")
    with pytest.raises(ValueError):
        AirHockeyGame(target_goals=0)

    game = AirHockeyGame(difficulty="hard", seed=88)
    snap = game.to_dict()

    rink = snap["rink"]
    assert rink["width"] == RINK_WIDTH == 600.0
    assert rink["height"] == RINK_HEIGHT == 900.0
    assert rink["goal_width"] == GOAL_WIDTH == 200.0
    assert rink["puck_radius"] == PUCK_RADIUS == 22.0
    assert rink["mallet_radius"] == MALLET_RADIUS == 36.0
    assert snap["target_goals"] == DEFAULT_TARGET_GOALS == 7

    # Difficulty profiles monotonically scale speed/accuracy up & reaction/error down
    assert BOT_PROFILES["easy"]["max_speed"] < BOT_PROFILES["normal"]["max_speed"] < BOT_PROFILES["hard"]["max_speed"]
    assert BOT_PROFILES["easy"]["reaction_ms"] > BOT_PROFILES["normal"]["reaction_ms"] > BOT_PROFILES["hard"]["reaction_ms"]
    assert set(snap["powerups_catalog"].keys()) == {"neon_boost", "frost_goal", "hyper_puck"}
    assert set(POWERUP_SPECS.keys()) == {"neon_boost", "frost_goal", "hyper_puck"}


def test_air_hockey_score_goal_progression_and_strict_bounds_validation() -> None:
    game = AirHockeyGame(difficulty="normal", seed=101, target_goals=7)

    # Reject invalid payloads
    bad_payloads = [
        {"action": "score_goal", "scorer": "spectator", "rally_hits": 4, "max_speed": 800, "elapsed_ms": 2000},
        {"action": "score_goal", "scorer": "human", "rally_hits": -1, "max_speed": 800, "elapsed_ms": 2000},
        {"action": "score_goal", "scorer": "human", "rally_hits": 501, "max_speed": 800, "elapsed_ms": 2000},
        {"action": "score_goal", "scorer": "human", "rally_hits": True, "max_speed": 800, "elapsed_ms": 2000},
        {"action": "score_goal", "scorer": "human", "rally_hits": 4, "max_speed": -5.0, "elapsed_ms": 2000},
        {"action": "score_goal", "scorer": "human", "rally_hits": 4, "max_speed": float("nan"), "elapsed_ms": 2000},
        {"action": "score_goal", "scorer": "human", "rally_hits": 4, "max_speed": 9999.0, "elapsed_ms": 2000},
        {"action": "score_goal", "scorer": "human", "rally_hits": 4, "max_speed": 800, "elapsed_ms": 100},
        {"action": "score_goal", "scorer": "human", "rally_hits": 4, "max_speed": 800, "elapsed_ms": 999_999},
        {"action": "score_goal", "scorer": "human", "rally_hits": 4, "max_speed": 800, "elapsed_ms": 2000, "powerup": "laser_nuke"},
    ]
    for bad in bad_payloads:
        with pytest.raises(ValueError):
            game.apply_action("human", bad)

    # Monotonic client_ts_ms burst protection
    game.apply_action(
        "human",
        {
            "action": "score_goal",
            "scorer": "human",
            "rally_hits": 5,
            "max_speed": 980.5,
            "elapsed_ms": 2400,
            "client_ts_ms": 10_000,
            "powerup": "neon_boost",
        },
    )
    with pytest.raises(ValueError, match="频率过快"):
        game.apply_action(
            "human",
            {
                "action": "score_goal",
                "scorer": "human",
                "rally_hits": 1,
                "max_speed": 700.0,
                "elapsed_ms": 500,
                "client_ts_ms": 10_050,
            },
        )

    # Progress to 7-2 win
    game.apply_action(
        "human",
        {"action": "score_goal", "scorer": "bot", "rally_hits": 9, "max_speed": 1120.0, "elapsed_ms": 3800, "client_ts_ms": 13_800},
    )
    game.apply_action(
        "human",
        {"action": "score_goal", "scorer": "bot", "rally_hits": 3, "max_speed": 890.0, "elapsed_ms": 1500, "client_ts_ms": 15_500},
    )
    ts = 18_000
    for i in range(6):
        res = game.apply_action(
            "human",
            {
                "action": "score_goal",
                "scorer": "human",
                "rally_hits": 4 + i,
                "max_speed": 1000.0 + i * 75.0,
                "elapsed_ms": 2100,
                "client_ts_ms": ts,
            },
        )
        ts += 2200

    assert res["finished"] is True
    assert game.finished is True
    assert game.winner == "human"
    assert game.winner_ids == ["human"]
    assert game.human_goals == 7
    assert game.bot_goals == 2
    assert len(game.goal_timeline) == 9
    assert game.rally_record == 9
    assert game.max_shot_speed == pytest.approx(1375.0)
    assert game.powerups_triggered == 1


def test_air_hockey_deterministic_physics_simulation_and_powerups() -> None:
    g1 = AirHockeyGame(difficulty="normal", seed=2025, target_goals=3)
    g2 = AirHockeyGame(difficulty="normal", seed=2025, target_goals=3)

    # Activate powerup on both identically
    g1.apply_action("human", {"action": "activate_powerup", "powerup": "frost_goal"})
    g2.apply_action("human", {"action": "activate_powerup", "powerup": "frost_goal"})

    rallies = 0
    while not g1.finished and rallies < 10:
        rallies += 1
        r1 = g1.apply_action("human", {"action": "simulate_rally", "aim_x": 0.42, "power": 1.1})
        r2 = g2.apply_action("human", {"action": "simulate_rally", "aim_x": 0.42, "power": 1.1})
        assert r1["goal"] == r2["goal"]
        assert len(r1["keyframes"]) >= 2
        assert r1["goal"]["max_speed"] > 0
        assert r1["goal"]["elapsed_ms"] >= 200

    assert g1.finished is True
    assert g2.finished is True
    assert g1.winner == g2.winner
    assert g1.winner in ("human", "bot")
    assert max(g1.human_goals, g1.bot_goals) == 3
    json.dumps(g1.to_dict(), ensure_ascii=False)


# =============================================================================
# 3. BubbleBobbleGame (星晶泡泡龙对决)
# =============================================================================


def test_bubble_bobble_odd_r_hex_geometry_and_wall_bounce() -> None:
    # Verify neighbor symmetry and exact Euclidean distance == BUBBLE_DIAMETER
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            cx, cy = cell_center(r, c)
            for nr, nc in hex_neighbors(r, c):
                assert (r, c) in hex_neighbors(nr, nc)
                nx, ny = cell_center(nr, nc)
                dist = math.hypot(nx - cx, ny - cy)
                assert dist == pytest.approx(BUBBLE_DIAMETER, rel=1e-4)

    game = BubbleBobbleGame(difficulty="normal", mode="solo", seed=404)
    # Shallow angle guarantees >= 1 wall bounce
    preview = game.preview_trajectory(22.0)
    assert preview["bounces"] >= 1
    assert len(preview["trajectory"]) >= 3
    assert preview["trajectory"][0]["x"] == pytest.approx(SHOOTER_X, abs=0.05)
    assert preview["trajectory"][0]["y"] == pytest.approx(SHOOTER_Y, abs=0.05)
    # First bounce waypoint touches right wall (since 22 deg shoots up-right)
    assert preview["trajectory"][1]["x"] == pytest.approx(
        BUBBLE_BOARD_WIDTH - BUBBLE_RADIUS, abs=0.05
    )

    # Out-of-range angle rejected
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "shoot", "angle_deg": 5.0})
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "shoot", "angle_deg": 175.0})


def test_bubble_bobble_cluster_pop_floating_avalanche_and_duel_garbage() -> None:
    game = BubbleBobbleGame(difficulty="normal", mode="duel", seed=515)

    # Craft exact ceiling anchor + hanging column with unobstructed shot lane:
    # Row 0: (0, 2)="ruby", (0, 3)="ruby" (centers x=120, x=168)
    # Hang 3 non-ruby bubbles ONLY from (0, 2) on the left side:
    # (1, 1)="sapphire" (odd row: upper neighbors (0,1),(0,2) -> anchored only via (0,2))
    # (2, 1)="emerald"  (even row: upper neighbors (1,0),(1,1) -> anchored only via (1,1))
    # (3, 1)="amber"    (odd row: upper neighbors (2,1),(2,2) -> anchored only via (2,1))
    # Keep (0, 7)="pearl" anchored on far right so board does not clear immediately.
    grid = empty_hex_grid()
    grid[0][7] = "pearl"
    grid[0][2] = "ruby"
    grid[0][3] = "ruby"
    grid[1][1] = "sapphire"
    grid[2][1] = "emerald"
    grid[3][1] = "amber"
    assert find_floating_bubbles(grid) == []

    game.human.grid = grid
    game.human.current_color = "ruby"
    game.human.next_color = "pearl"

    # Aim straight at (1, 2) (odd row, x=144), adjacent to both (0, 2) and (0, 3), completely unobstructed
    tx, ty = cell_center(1, 2)
    angle = math.degrees(math.atan2(SHOOTER_Y - ty, tx - SHOOTER_X))

    res = game.apply_action("human", {"action": "shoot", "angle_deg": angle})
    assert res["ok"] is True
    assert res["popped_count"] == 3
    assert res["dropped_count"] == 3  # (1,1), (2,1), (3,1) all avalanche-dropped!
    assert len(res["popped_cells"]) == 3
    assert len(res["dropped_cells"]) == 3
    assert remaining_bubbles(game.human.grid) == 1  # Only (0, 7) pearl remains
    expected_attack = compute_bubble_garbage(3, 3, 1)
    assert expected_attack == 2  # avalanche_bonus = (3+1)//2 = 2
    assert res["garbage_sent"] == expected_attack
    assert game.bot.pending_garbage == expected_attack
    assert game.is_bot_turn() is True

    # Test swap_bubble after bot turn
    bot_res = game.bot_step()
    assert bot_res is not None
    c0, n0 = game.human.current_color, game.human.next_color
    swap_res = game.apply_action("human", {"action": "swap_bubble"})
    assert swap_res["current_color"] == n0
    assert swap_res["next_color"] == c0
    assert game.turn == "human"


def test_bubble_bobble_solo_clear_and_non_pop_cluster_of_two() -> None:
    game = BubbleBobbleGame(difficulty="normal", mode="solo", seed=616)
    grid = empty_hex_grid()
    grid[0][3] = "ruby"
    grid[0][4] = "ruby"
    game.human.grid = grid
    game.human.current_color = "sapphire"  # Mismatch -> will NOT pop
    game.human.next_color = "ruby"

    tx_miss, ty_miss = cell_center(1, 0)
    miss_angle = math.degrees(math.atan2(SHOOTER_Y - ty_miss, tx_miss - SHOOTER_X))
    res_miss = game.apply_action("human", {"action": "shoot", "angle_deg": miss_angle})
    assert res_miss["popped_count"] == 0
    assert res_miss["dropped_count"] == 0
    assert game.finished is False

    # Clear the remaining ruby cluster (first remove our stray sapphire to test pure board clear)
    game.human.grid = empty_hex_grid()
    game.human.grid[0][3] = "ruby"
    game.human.grid[0][4] = "ruby"
    game.human.current_color = "ruby"
    tx, ty = cell_center(1, 3)
    win_angle = math.degrees(math.atan2(SHOOTER_Y - ty, tx - SHOOTER_X))
    res_win = game.apply_action("human", {"action": "shoot", "angle_deg": win_angle})
    assert res_win["popped_count"] == 3
    assert res_win["board_cleared"] is True
    assert game.finished is True
    assert game.winner == "human"
    assert game.winner_ids == ["human"]


def test_bubble_bobble_hard_bot_bank_shot_and_full_duel_termination() -> None:
    game = BubbleBobbleGame(difficulty="hard", mode="duel", seed=777, max_shots=24)

    # Set up a bot board where a high-value ruby roof cluster on the far right is shielded
    # directly by a central barrier, rewarding a right-wall bank shot!
    bot_grid = empty_hex_grid()
    bot_grid[0][7] = "ruby"
    bot_grid[1][7] = "ruby"
    bot_grid[2][7] = "emerald"
    bot_grid[3][7] = "amber"
    # Central shield blocking direct shot to (1,6)/(2,6)
    for c in range(2, 7):
        bot_grid[0][c] = "pearl"
    bot_grid[1][5] = "sapphire"
    bot_grid[2][5] = "sapphire"
    bot_grid[3][5] = "amethyst"
    bot_grid[4][5] = "amethyst"

    game.bot.grid = bot_grid
    game.bot.current_color = "ruby"
    game.bot.next_color = "pearl"
    game.turn = "bot"

    b_res = game.bot_step()
    assert b_res is not None
    assert b_res["popped_count"] >= 3
    assert b_res["dropped_count"] >= 2  # Dropped the hanging emerald + amber!
    assert len(b_res["trajectory"]) >= 2

    # Run a full simulated duel match from fresh seed and verify clean termination
    full = BubbleBobbleGame(difficulty="normal", mode="duel", seed=888, max_shots=18)
    angles = [45.0, 72.0, 90.0, 108.0, 135.0, 30.0, 150.0]
    step_idx = 0
    while not full.finished and step_idx < 60:
        ang = angles[step_idx % len(angles)]
        step_idx += 1
        full.apply_action("human", {"action": "shoot", "angle_deg": ang})
        if full.is_bot_turn():
            br = full.bot_step()
            assert br is not None
            assert len(br["trajectory"]) >= 2
            assert br["color"] in BUBBLE_COLORS

    assert full.finished is True
    assert full.winner in ("human", "bot", "draw")
    json.dumps(full.to_dict(), ensure_ascii=False)
    json.dumps(full.get_result_summary(), ensure_ascii=False)

    # Verify bot AI can specifically find a wall-bounce bank shot when direct line is blocked
    bank_game = BubbleBobbleGame(difficulty="hard", mode="duel", seed=909)
    bg = empty_hex_grid()
    # Target ruby pair tucked in upper-left corner (0, 0) and (0, 1)
    bg[0][0] = "ruby"
    bg[0][1] = "ruby"
    # Diagonal barrier of non-ruby bubbles blocking direct shots from (204, 543) to (1, 0)
    bg[0][2] = "pearl"
    bg[1][1] = "sapphire"
    bg[2][2] = "emerald"
    bg[3][2] = "amber"
    bg[4][3] = "amethyst"
    bank_game.bot.grid = bg
    bank_game.bot.current_color = "ruby"
    bank_game.bot.next_color = "ruby"
    bank_game.turn = "bot"

    bank_res = bank_game.bot_step()
    assert bank_res is not None
    assert bank_res["popped_count"] >= 3
    assert bank_res["bounces"] >= 1

    # Verify BubbleBobble overflow loss when danger row (row 11) is hit from below
    ov_game = BubbleBobbleGame(difficulty="normal", mode="solo", seed=919)
    ov_grid = empty_hex_grid()
    for r in range(GRID_ROWS):
        ov_grid[r][4] = "pearl" if r % 2 == 0 else "amber"
    ov_game.human.grid = ov_grid
    ov_game.human.current_color = "ruby"
    ov_res = ov_game.apply_action("human", {"action": "shoot", "angle_deg": 90.0})
    assert ov_res["overflow"] is True
    assert ov_game.finished is True
    assert ov_game.winner == "bot"


def test_tetris_garbage_push_top_out_ko_and_explicit_row_validation() -> None:
    game = TetrisVsGame(difficulty="normal", mode="duel", seed=414)
    # Place a block at row 0 col 0, queue 2 pending garbage, lock a 0-line piece -> pushed off top -> KO!
    game.human.grid[0][0] = "Z"
    game.human.current_piece = "O"
    game.human.pending_garbage = 2
    res = game.apply_action("human", {"action": "drop_piece", "col": 5, "rotation": 0})
    assert res["topped_out"] is True
    assert game.finished is True
    assert game.winner == "bot"
    assert game.winner_ids == ["bot"]

    # Floating explicit row must be rejected
    g2 = TetrisVsGame(difficulty="normal", mode="solo", seed=415)
    g2.human.current_piece = "O"
    with pytest.raises(ValueError, match="悬空"):
        g2.apply_action("human", {"action": "drop_piece", "col": 4, "rotation": 0, "row": 5})


def test_tetris_drop_piece_use_hold_rejected_is_atomic() -> None:
    game = TetrisVsGame(difficulty="normal", mode="duel", seed=525)
    orig_cur = game.human.current_piece
    orig_hold = game.human.hold_piece
    orig_next = game.human.next_preview()
    orig_crc = board_checksum(game.human.grid)

    for bad_payload in (
        {"action": "drop_piece", "col": 99, "rotation": 0, "use_hold": True},
        {"action": "drop_piece", "col": 0, "rotation": 7, "use_hold": True},
        {"action": "drop_piece", "col": 0, "rotation": 0, "row": 3, "use_hold": True},
    ):
        with pytest.raises(ValueError):
            game.apply_action("human", bad_payload)
        assert game.human.current_piece == orig_cur
        assert game.human.hold_piece == orig_hold
        assert game.human.hold_used_this_turn is False
        assert game.human.next_preview() == orig_next
        assert board_checksum(game.human.grid) == orig_crc
        assert game.move_count == 0
        assert game.turn == "human"

    # Follow-up valid drop_piece(use_hold=True) succeeds cleanly with original next piece
    ok_res = game.apply_action(
        "human", {"action": "drop_piece", "col": 0, "rotation": 0, "use_hold": True}
    )
    assert ok_res["ok"] is True
    assert ok_res["used_hold"] is True
    assert ok_res["piece"] == orig_next[0]
    assert game.human.hold_piece == orig_cur


def test_tetris_sync_snapshot_and_finish_realtime_rejected_are_atomic() -> None:
    solo = TetrisVsGame(difficulty="normal", mode="solo", seed=626, target_lines=10)
    orig_grid = [list(row) for row in solo.human.grid]
    orig_cur = solo.human.current_piece
    orig_hold = solo.human.hold_piece

    alt_grid = empty_grid()
    alt_grid[19][0] = "T"
    alt_crc = board_checksum(alt_grid)

    # Rejected sync_snapshot (huge score_delta) must leave grid/piece/hold untouched
    with pytest.raises(ValueError, match="反作弊"):
        solo.apply_action(
            "human",
            {
                "action": "sync_snapshot",
                "grid": alt_grid,
                "checksum": alt_crc,
                "current_piece": "I",
                "hold_piece": "O",
                "pieces_delta": 2,
                "lines_delta": 1,
                "score_delta": 999_999,
            },
        )
    assert solo.human.grid == orig_grid
    assert solo.human.current_piece == orig_cur
    assert solo.human.hold_piece == orig_hold
    assert solo.human.score == 0
    assert solo.human.lines_cleared == 0
    assert solo.human.pieces_placed == 0
    assert solo.move_count == 0

    # Rejected finish_realtime (huge score) must leave grid/lines/pieces/score/move_count untouched
    with pytest.raises(ValueError, match="反作弊"):
        solo.apply_action(
            "human",
            {
                "action": "finish_realtime",
                "grid": alt_grid,
                "checksum": alt_crc,
                "lines_cleared": 5,
                "pieces_placed": 12,
                "score": 99_999_999,
                "reason": "human_ko",
            },
        )
    assert solo.human.grid == orig_grid
    assert solo.human.lines_cleared == 0
    assert solo.human.pieces_placed == 0
    assert solo.human.score == 0
    assert solo.move_count == 0
    assert solo.finished is False

    # Rejected finish_realtime (sprint_clear unmet) must also leave state untouched
    with pytest.raises(ValueError, match="冲刺消行目标"):
        solo.apply_action(
            "human",
            {
                "action": "finish_realtime",
                "grid": alt_grid,
                "checksum": alt_crc,
                "lines_cleared": 4,
                "pieces_placed": 10,
                "score": 1200,
                "reason": "sprint_clear",
            },
        )
    assert solo.human.grid == orig_grid
    assert solo.human.lines_cleared == 0
    assert solo.human.pieces_placed == 0
    assert solo.human.score == 0
    assert solo.move_count == 0
    assert solo.finished is False


def test_air_hockey_score_goal_invalid_powerup_is_atomic_and_allows_retry() -> None:
    game = AirHockeyGame(difficulty="normal", seed=727, target_goals=7)
    game.apply_action(
        "human",
        {
            "action": "score_goal",
            "scorer": "human",
            "rally_hits": 3,
            "max_speed": 900.0,
            "elapsed_ms": 1500,
            "client_ts_ms": 10_000,
        },
    )
    assert game.human_goals == 1

    # Invalid powerup must NOT advance _last_client_ts_ms or powerups_triggered
    with pytest.raises(ValueError, match="道具类型"):
        game.apply_action(
            "human",
            {
                "action": "score_goal",
                "scorer": "human",
                "rally_hits": 4,
                "max_speed": 950.0,
                "elapsed_ms": 1800,
                "client_ts_ms": 15_000,
                "powerup": "not_a_powerup",
            },
        )
    assert game.human_goals == 1
    assert game.powerups_triggered == 0
    assert game.move_count == 1

    # Retrying immediately with the exact same client_ts_ms=15_000 and valid powerup succeeds!
    retry_res = game.apply_action(
        "human",
        {
            "action": "score_goal",
            "scorer": "human",
            "rally_hits": 4,
            "max_speed": 950.0,
            "elapsed_ms": 1800,
            "client_ts_ms": 15_000,
            "powerup": "neon_boost",
        },
    )
    assert retry_res["ok"] is True
    assert game.human_goals == 2
    assert game.powerups_triggered == 1

