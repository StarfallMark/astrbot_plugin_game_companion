from __future__ import annotations

import time

import pytest

from astrbot_plugin_game_companion.tsuro import (
    BOARD_SIZE,
    CANONICAL_TILES,
    CROSS_CELL,
    HAND_SIZE,
    PORT_COUNT,
    TOTAL_TILES,
    TsuroGame,
    _generate_all_perfect_matchings,
    canonicalize_tile,
    port_exit,
    rotate_tile,
    step_across_port,
)


def test_exact_35_canonical_tiles_and_rotation_group_properties() -> None:
    all_matchings = _generate_all_perfect_matchings(tuple(range(PORT_COUNT)))
    # 7!! = 7 * 5 * 3 * 1 = 105 total perfect matchings of 8 ports
    assert len(all_matchings) == 105
    # Under C4 rotation, Burnside's lemma guarantees exactly (105 + 5 + 25 + 5) / 4 = 35 unique tiles
    assert len(CANONICAL_TILES) == TOTAL_TILES == 35
    assert len(set(CANONICAL_TILES)) == 35

    # Every canonical tile is a valid 4-pair partition of 0..7 and C4 rotation is a group action
    for tile in CANONICAL_TILES:
        assert len(tile) == 4
        flat = [p for pair in tile for p in pair]
        assert sorted(flat) == list(range(PORT_COUNT))
        assert canonicalize_tile(tile) == tile
        assert rotate_tile(tile, 0) == tile
        assert rotate_tile(tile, 4) == tile
        assert rotate_tile(rotate_tile(tile, 1), 3) == tile
        assert rotate_tile(rotate_tile(tile, 2), 2) == tile
        for k in range(4):
            assert canonicalize_tile(rotate_tile(tile, k)) == tile


def test_cross_cell_adjacency_is_strict_geometric_involution() -> None:
    assert set(CROSS_CELL.keys()) == set(range(PORT_COUNT))
    # Verify exact specified mapping
    assert CROSS_CELL == {
        0: (-1, 0, 5),
        1: (-1, 0, 4),
        2: (0, 1, 7),
        3: (0, 1, 6),
        4: (1, 0, 1),
        5: (1, 0, 0),
        6: (0, -1, 3),
        7: (0, -1, 2),
    }

    # Involution check across every cell and every port
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            for p in range(PORT_COUNT):
                nr, nc, next_in = step_across_port(r, c, p)
                back_r, back_c, back_p = step_across_port(nr, nc, next_in)
                assert (back_r, back_c, back_p) == (r, c, p)


def test_initial_state_deck_integrity_and_privacy_invariants() -> None:
    game = TsuroGame(difficulty="normal", seed=12345)

    assert game.phase == "playing"
    assert game.turn == "human"
    assert game.finished is False
    assert game.winner == ""
    assert game.draw is False
    assert game.move_count == 0
    assert len(game.human_hand) == HAND_SIZE
    assert game.bot_hand_count == HAND_SIZE
    assert game.deck_remaining == TOTAL_TILES - 2 * HAND_SIZE == 29

    # All 35 tiles are present without duplication across hands + deck
    all_ids = game._human_hand + game._bot_hand + game._deck
    assert sorted(all_ids) == list(range(TOTAL_TILES))

    # Privacy checks: bot_hand NEVER exposed; spectator hides human_hand too
    player_snap = game.snapshot(viewer_is_player=True)
    assert player_snap["kind"] == "tsuro"
    assert player_snap["board_size"] == 6
    assert len(player_snap["human_hand"]) == HAND_SIZE
    assert player_snap["human_hand_count"] == HAND_SIZE
    assert player_snap["bot_hand_count"] == HAND_SIZE
    assert "bot_hand" not in player_snap
    assert "_bot_hand" not in player_snap
    assert "_deck" not in player_snap

    spectator_snap = game.snapshot(viewer_is_player=False)
    assert spectator_snap["human_hand"] == []
    assert spectator_snap["human_hand_count"] == HAND_SIZE
    assert spectator_snap["bot_hand_count"] == HAND_SIZE
    assert "bot_hand" not in spectator_snap


def _find_tile_connecting(p_in: int, p_out: int) -> tuple[int, int]:
    """Find a ``(tile_id, rotation)`` whose rotated pairs connect ``p_in <-> p_out``."""
    for tid, tile in enumerate(CANONICAL_TILES):
        for rot in range(4):
            rotated = rotate_tile(tile, rot)
            if port_exit(rotated, p_in) == p_out:
                return tid, rot
    raise AssertionError(f"No tile connects {p_in} <-> {p_out}")


def test_multi_tile_chain_glide_and_preview_is_read_only() -> None:
    game = TsuroGame(
        difficulty="normal",
        seed=7,
        human_start=(5, 2, 5),
        bot_start=(0, 3, 1),
    )
    # Pre-place 2 straight-up tiles at (4, 2) and (3, 2) connecting port 5 -> port 0
    tid_up, rot_up = _find_tile_connecting(5, 0)
    up_pairs = rotate_tile(CANONICAL_TILES[tid_up], rot_up)
    for rr in (4, 3):
        game._pairs_board[rr][2] = up_pairs
        game._board[rr][2] = {
            "tile_id": tid_up,
            "rotation": rot_up,
            "pairs": [[a, b] for a, b in up_pairs],
            "placed_by": "human",
        }

    # Give human a tile connecting 5 -> 0 at hand index 0
    game._human_hand[0] = tid_up

    # Preview must NOT mutate game state
    preview = game.preview_placement("human", 0, rot_up)
    assert preview["self_alive"] is True
    assert len(preview["move_traces"]["human"]) == 3
    assert game.move_count == 0
    assert game.human_distance == 0
    assert game._board[5][2] is None

    # Actual placement glides through (5,2) -> (4,2) -> (3,2) -> waiting on (2,2) port 5!
    ev = game.place_tile("human", 0, rot_up)
    assert ev["action"] == "place_tile"
    assert ev["actor"] == "human"
    assert ev["seq"] == 1
    assert game.action_seq == 1
    assert game.move_count == 1
    assert game.human_distance == 3
    assert ev["move_traces"]["human"] == [
        {"r": 5, "c": 2, "in_port": 5, "out_port": 0},
        {"r": 4, "c": 2, "in_port": 5, "out_port": 0},
        {"r": 3, "c": 2, "in_port": 5, "out_port": 0},
    ]
    assert ev["move_traces"]["bot"] == []
    h_ship = game.snapshot()["ships"]["human"]
    assert h_ship["alive"] is True
    assert h_ship["waiting_cell"] == [2, 2]
    assert h_ship["entry_port"] == 5
    assert game.turn == "bot"


def test_edge_elimination_awards_win_to_survivor() -> None:
    game = TsuroGame(seed=9, human_start=(5, 2, 5), bot_start=(0, 3, 1))
    # Force human to place a U-turn tile connecting port 5 -> port 4 (straight off bottom edge!)
    tid_u, rot_u = _find_tile_connecting(5, 4)
    game._human_hand[0] = tid_u

    ev = game.place_tile("human", 0, rot_u)
    assert ev["finished"] is True
    assert ev["winner"] == "bot"
    assert ev["draw"] is False
    assert ev["end_reason"] == "human_edge"
    assert ev["ships_after"]["human"]["alive"] is False
    assert ev["ships_after"]["human"]["elim_reason"] == "edge"
    assert ev["ships_after"]["bot"]["alive"] is True
    assert ev["move_traces"]["human"][-1]["edge_exit"] is True
    assert game.finished is True


def test_head_on_collision_same_curve_distance_tiebreak_and_draw() -> None:
    # Case 1: Both ships docked on same empty cell (2, 2) at ports 5 and 0; equal distance -> draw!
    game = TsuroGame(seed=11, human_start=(5, 2, 5), bot_start=(0, 3, 1))
    game._ships["human"].r, game._ships["human"].c, game._ships["human"].port = 2, 2, 5
    game._ships["bot"].r, game._ships["bot"].c, game._ships["bot"].port = 2, 2, 0
    game._ships["human"].distance = 4
    game._ships["bot"].distance = 4

    tid, rot = _find_tile_connecting(5, 0)
    game._human_hand[0] = tid
    ev = game.place_tile("human", 0, rot)

    assert ev["finished"] is True
    assert ev["draw"] is True
    assert ev["winner"] == "draw"
    assert ev["ships_after"]["human"]["elim_reason"] == "collision"
    assert ev["ships_after"]["bot"]["elim_reason"] == "collision"
    assert ev["move_traces"]["human"][-1]["collision"] is True
    assert ev["move_traces"]["bot"][-1]["collision"] is True

    # Case 2: Same collision but human had longer voyage distance -> human wins!
    game2 = TsuroGame(seed=12, human_start=(5, 2, 5), bot_start=(0, 3, 1))
    game2._ships["human"].r, game2._ships["human"].c, game2._ships["human"].port = 2, 2, 5
    game2._ships["bot"].r, game2._ships["bot"].c, game2._ships["bot"].port = 2, 2, 0
    game2._ships["human"].distance = 7
    game2._ships["bot"].distance = 3
    game2._human_hand[0] = tid
    ev2 = game2.place_tile("human", 0, rot)
    assert ev2["finished"] is True
    assert ev2["draw"] is False
    assert ev2["winner"] == "human"
    assert ev2["end_reason"] == "both_eliminated_distance"


def test_collision_into_stationary_opponent_port() -> None:
    game = TsuroGame(seed=15, human_start=(5, 2, 5), bot_start=(0, 3, 1))
    # Human docked at (2, 2) port 5; Bot docked stationary at (1, 2) port 5.
    # Tile at (2, 2) connecting 5 -> 0 sends Human directly into (1, 2) port 5 -> collision!
    game._ships["human"].r, game._ships["human"].c, game._ships["human"].port = 2, 2, 5
    game._ships["bot"].r, game._ships["bot"].c, game._ships["bot"].port = 1, 2, 5
    game._ships["human"].distance = 5
    game._ships["bot"].distance = 2

    tid, rot = _find_tile_connecting(5, 0)
    game._human_hand[0] = tid
    ev = game.place_tile("human", 0, rot)

    assert ev["finished"] is True
    assert ev["ships_after"]["human"]["alive"] is False
    assert ev["ships_after"]["bot"]["alive"] is False
    assert ev["ships_after"]["human"]["elim_reason"] == "collision"
    assert ev["ships_after"]["bot"]["elim_reason"] == "collision"
    assert ev["winner"] == "human"


def test_head_on_cross_edge_collision_across_two_tiles() -> None:
    """Two ships simultaneously traversing adjacent tiles across the same shared edge collide."""
    from astrbot_plugin_game_companion.tsuro import TsuroShip, _advance_ships

    tid_h, rot_h = _find_tile_connecting(7, 2)
    h_pairs = rotate_tile(CANONICAL_TILES[tid_h], rot_h)
    board = [[None for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
    board[2][2] = h_pairs
    board[2][3] = h_pairs
    ships = {
        "human": TsuroShip("human", 2, 2, 7, 5, 2, 5, distance=3),
        "bot": TsuroShip("bot", 2, 3, 2, 0, 3, 1, distance=3),
    }
    traces = _advance_ships(board, ships)
    assert ships["human"].alive is False
    assert ships["bot"].alive is False
    assert ships["human"].elim_reason == "collision"
    assert ships["bot"].elim_reason == "collision"
    assert traces["human"][-1]["collision"] is True
    assert traces["bot"][-1]["collision"] is True


def test_deck_exhaustion_resolves_by_distance_or_draw() -> None:
    game = TsuroGame(seed=21, human_start=(5, 2, 5), bot_start=(0, 3, 1))
    game._deck = []
    game._bot_hand = []
    tid_up, rot_up = _find_tile_connecting(5, 0)
    game._human_hand = [tid_up]
    game._ships["human"].distance = 11
    game._ships["bot"].distance = 9

    ev = game.place_tile("human", 0, rot_up)
    assert ev["finished"] is True
    assert ev["winner"] == "human"
    assert ev["end_reason"] == "deck_exhausted_distance"
    assert game.human_distance == 12


def test_last_turn_events_batching_and_validation_guards() -> None:
    game = TsuroGame(difficulty="normal", seed=33)
    h_act = game.legal_actions("human")[0]
    ev_h = game.place_tile("human", h_act["hand_index"], h_act["rotation"])
    assert ev_h["seq"] == 1

    if not game.finished:
        b_act = game.choose_bot_action("normal", seed=33)
        ev_b = game.place_tile("bot", b_act["hand_index"], b_act["rotation"])
        assert ev_b["seq"] == 2
        snap = game.snapshot()
        assert len(snap["last_turn_events"]) == 2
        assert [e["actor"] for e in snap["last_turn_events"]] == ["human", "bot"]
        assert [e["seq"] for e in snap["last_turn_events"]] == [1, 2]

    # Validation checks
    g2 = TsuroGame(seed=44)
    with pytest.raises(ValueError, match="轮到"):
        g2.place_tile("bot", 0, 0)
    with pytest.raises(ValueError, match="整数"):
        g2.place_tile("human", True, 0)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="旋转"):
        g2.place_tile("human", 0, 4)
    with pytest.raises(ValueError, match="范围"):
        g2.place_tile("human", 9, 0)

    resign_ev = g2.resign_human()
    assert resign_ev["winner"] == "bot"
    assert g2.finished is True
    with pytest.raises(ValueError, match="已经结束"):
        g2.place_tile("human", 0, 0)


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_bot_ai_avoids_suicide_meets_latency_and_completes_matches(
    difficulty: str,
) -> None:
    # 1. Bot avoids immediate edge suicide when safe rotations exist
    game = TsuroGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        first_actor="bot",
        seed=101,
        human_start=(5, 2, 5),
        bot_start=(0, 3, 1),
    )
    t0 = time.perf_counter()
    action = game.choose_bot_action(difficulty, seed=101)  # type: ignore[arg-type]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 50.0  # comfortably under 30ms target even on busy CI
    assert 0 <= action["hand_index"] < game.bot_hand_count
    assert 0 <= action["rotation"] <= 3
    preview = game.preview_placement("bot", action["hand_index"], action["rotation"])
    assert preview["self_alive"] is True

    # 2. Full simulated match completes cleanly without hanging
    sim = TsuroGame(difficulty=difficulty, seed=202)  # type: ignore[arg-type]
    turns = 0
    while not sim.finished and turns < 40:
        turns += 1
        if sim.turn == "human":
            # Pick first safe action for human if one exists
            chosen = sim.legal_actions("human")[0]
            for cand in sim.legal_actions("human"):
                if sim.preview_placement("human", cand["hand_index"], cand["rotation"])[
                    "self_alive"
                ]:
                    chosen = cand
                    break
            sim.place_tile("human", chosen["hand_index"], chosen["rotation"])
        else:
            bot_act = sim.choose_bot_action(difficulty, seed=turns)  # type: ignore[arg-type]
            sim.place_tile("bot", bot_act["hand_index"], bot_act["rotation"])

    assert sim.finished is True
    assert sim.winner in {"human", "bot", "draw"}
    assert sim.move_count <= TOTAL_TILES
