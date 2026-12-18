from __future__ import annotations

import json
import math
import random

import pytest
from astrbot_plugin_game_companion.games_v20.base import (
    V20_SPECS_BY_TYPE,
    V20DuelProtocol,
    V20MultiProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.chinese_checkers import (
    BOARD_NODE_SET,
    BOARD_NODES,
    CORNER_TRIANGLES,
    HEX_DIRS,
    NODE_LAYOUT,
    ChineseCheckersGame,
)
from astrbot_plugin_game_companion.games_v20.dots_boxes import DotsBoxesGame
from astrbot_plugin_game_companion.games_v20.mancala import (
    BOT_STORE,
    HUMAN_STORE,
    MancalaGame,
)
from astrbot_plugin_game_companion.games_v20.quoridor import QuoridorGame


def _make_players(count: int, *, all_ai: bool = False) -> list[dict[str, object]]:
    return [
        {
            "id": f"p{i}",
            "name": f"玩家{i + 1}",
            "is_ai": True if all_ai else (i > 0),
            "seat": i,
        }
        for i in range(count)
    ]


# ============================================================================
# 1. V20 Registry & Protocol Compliance
# ============================================================================


def test_v20_registry_and_protocols() -> None:
    expected = {
        "chinese_checkers": (ChineseCheckersGame, "multi", V20MultiProtocol),
        "quoridor": (QuoridorGame, "duel", V20DuelProtocol),
        "mancala": (MancalaGame, "duel", V20DuelProtocol),
        "dots_boxes": (DotsBoxesGame, "duel", V20DuelProtocol),
    }
    for game_type, (cls, kind, proto) in expected.items():
        loaded = load_v20_game_class(game_type)
        assert loaded is cls
        spec = V20_SPECS_BY_TYPE[game_type]
        assert cls.GAME_TYPE == spec.game_type == game_type
        assert cls.GAME_KIND == spec.kind == kind
        assert cls.TITLE_ZH == spec.title_zh
        assert cls.MIN_PLAYERS == spec.min_players
        assert cls.MAX_PLAYERS == spec.max_players
        assert cls.DEFAULT_PLAYERS == spec.default_players
        assert cls.SUPPORTS_SOLO is False
        assert cls.SUPPORTS_COOP is False

        if kind == "multi":
            inst = cls(players=_make_players(2), difficulty="normal", seed=42)
            snap = inst.to_dict(viewer_id="p0")
        else:
            inst = cls(difficulty="normal", mode="duel", seed=42)
            snap = inst.to_dict(viewer_id="human")

        assert isinstance(inst, proto)
        # Ensure JSON serializability of snapshot and summary
        encoded_snap = json.dumps(snap, ensure_ascii=False)
        assert game_type in encoded_snap
        summary = inst.get_result_summary()
        encoded_sum = json.dumps(summary, ensure_ascii=False)
        assert game_type in encoded_sum


# ============================================================================
# 2. Chinese Checkers (中国跳棋)
# ============================================================================


def test_chinese_checkers_121_node_star_geometry_and_layout() -> None:
    assert len(BOARD_NODES) == 121
    assert len(BOARD_NODE_SET) == 121
    assert len(CORNER_TRIANGLES) == 6

    all_corner_nodes: set[tuple[int, int]] = set()
    for c in range(6):
        tri = CORNER_TRIANGLES[c]
        assert len(tri) == 10
        assert all_corner_nodes.isdisjoint(tri)
        all_corner_nodes |= tri
    assert len(all_corner_nodes) == 60
    # Remaining 61 nodes form the exact radius-4 central hexagon
    center_nodes = BOARD_NODE_SET - all_corner_nodes
    assert len(center_nodes) == 61
    for q, r in center_nodes:
        assert max(abs(q), abs(r), abs(-q - r)) <= 4

    # Check normalized layout coordinates are in (0, 1) and all adjacent steps
    # have identical Euclidean distance (exact equilateral star!)
    dists: list[float] = []
    for q, r in BOARD_NODES:
        x, y = NODE_LAYOUT[(q, r)]
        assert 0.0 < x < 1.0
        assert 0.0 < y < 1.0
        for dq, dr in HEX_DIRS:
            nb = (q + dq, r + dr)
            if nb in BOARD_NODE_SET:
                nx, ny = NODE_LAYOUT[nb]
                dists.append(math.hypot(nx - x, ny - y))
    assert max(dists) - min(dists) < 1e-4


@pytest.mark.parametrize(
    ("player_count", "expected_corners"),
    [
        (2, (0, 3)),
        (3, (0, 2, 4)),
        (4, (0, 1, 3, 4)),
        (6, (0, 1, 2, 3, 4, 5)),
    ],
)
def test_chinese_checkers_player_counts_and_symmetric_corners(
    player_count: int, expected_corners: tuple[int, ...]
) -> None:
    game = ChineseCheckersGame(players=_make_players(player_count), seed=7)
    snap = game.to_dict(viewer_id="p0")
    assert snap["node_count"] == 121
    assert len(snap["nodes"]) == 121
    assert tuple(p["corner"] for p in snap["players"]) == expected_corners
    for p in snap["players"]:
        assert p["target_corner"] == (p["corner"] + 3) % 6
    occupied = [n for n in snap["nodes"] if n["owner"] is not None]
    assert len(occupied) == 10 * player_count


def test_chinese_checkers_validation_and_single_step() -> None:
    with pytest.raises(ValueError):
        ChineseCheckersGame(players=_make_players(1))
    with pytest.raises(ValueError):
        ChineseCheckersGame(players=_make_players(7))

    game = ChineseCheckersGame(players=_make_players(2), seed=1)
    assert game.current_turn_player_id() == "p0"
    assert game.pending_ai_ids() == []

    # Out of turn rejected
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "move", "from": [1, -5], "to": [1, -4]})

    # Single step from front row of corner 0: (-2, 5) -> (-2, 4)
    res = game.apply_action("p0", {"action": "move", "from": [-2, 5], "to": [-2, 4]})
    assert res["ok"] is True
    assert res["is_jump"] is False
    assert res["hops"] == 1
    assert res["path"] == [[-2, 5], [-2, 4]]
    assert game.current_turn_player_id() == "p1"
    assert game.pending_ai_ids() == ["p1"]


def test_chinese_checkers_multi_hop_chain_jump() -> None:
    game = ChineseCheckersGame(players=_make_players(2), seed=11)
    # Build a clean custom board with a 3-hop chain for p0:
    # Start at (0, 3) -> jump over (0, 2) to (0, 1)
    #                 -> jump over (1, 0) to (2, -1)
    #                 -> jump over (2, -2) to (2, -3)
    game._board.clear()
    p0_marbles = {
        (0, 3),
        (0, 2),  # own stepping stone 1
        (-4, 8),
        (-4, 7),
        (-3, 7),
        (-4, 6),
        (-3, 6),
        (-2, 6),
        (-4, 5),
        (-3, 5),
    }
    p1_marbles = {
        (1, 0),  # opponent stepping stone 2!
        (2, -2),  # opponent stepping stone 3!
        (4, -8),
        (4, -7),
        (3, -7),
        (4, -6),
        (3, -6),
        (2, -6),
        (4, -5),
        (3, -5),
    }
    game._marbles["p0"] = set(p0_marbles)
    game._marbles["p1"] = set(p1_marbles)
    for c in p0_marbles:
        game._board[c] = "p0"
    for c in p1_marbles:
        game._board[c] = "p1"

    res = game.apply_action("p0", {"action": "move", "from": [0, 3], "to": [2, -3]})
    assert res["ok"] is True
    assert res["is_jump"] is True
    assert res["hops"] == 3
    assert res["path"] == [[0, 3], [0, 1], [2, -1], [2, -3]]
    assert game.last_move is not None
    assert game.last_move["path"] == [[0, 3], [0, 1], [2, -1], [2, -3]]

    # Cannot jump over an empty node
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "move", "from": [1, 0], "to": [-1, 0]})


def test_chinese_checkers_win_and_anti_stall_rule() -> None:
    # 1. Exact 10-marble target win
    game = ChineseCheckersGame(players=_make_players(2), seed=3)
    target0 = sorted(CORNER_TRIANGLES[3])  # p0's target is North corner 3
    home0 = sorted(CORNER_TRIANGLES[0])
    game._board.clear()
    # Place 9 marbles of p0 inside target, 10th marble at (1, -4) right outside (1, -5)
    missing_slot = (1, -5)
    assert missing_slot in CORNER_TRIANGLES[3]
    p0_set = (set(target0) - {missing_slot}) | {(1, -4)}
    p1_set = set(home0)
    game._marbles["p0"] = p0_set
    game._marbles["p1"] = p1_set
    for c in p0_set:
        game._board[c] = "p0"
    for c in p1_set:
        game._board[c] = "p1"

    res = game.apply_action("p0", {"action": "move", "from": [1, -4], "to": [1, -5]})
    assert res["finished"] is True
    assert game.finished is True
    assert game.winner == "p0"
    assert game.winner_ids == ["p0"]
    assert game.phase == "finished"

    # 2. Anti-stall rule: p1 camps 1 marble inside p0's target triangle while p0 has 9
    # inside and its 10th marble sits right outside (distance <= 2 from target).
    game2 = ChineseCheckersGame(players=_make_players(2), seed=4)
    game2._board.clear()
    camp_slot = (4, -8)  # North tip
    p0_set2 = (set(CORNER_TRIANGLES[3]) - {camp_slot}) | {(0, -3)}
    p1_set2 = (set(CORNER_TRIANGLES[0]) - {(-4, 8)}) | {camp_slot}
    game2._marbles["p0"] = p0_set2
    game2._marbles["p1"] = p1_set2
    for c in p0_set2:
        game2._board[c] = "p0"
    for c in p1_set2:
        game2._board[c] = "p1"

    # p0 steps (0, -3) -> (0, -4) right next to full target triangle -> anti-stall win!
    res2 = game2.apply_action("p0", {"action": "move", "from": [0, -3], "to": [0, -4]})
    assert res2["finished"] is True
    assert game2.winner == "p0"

    # 3. Negative regression test: 7 marbles in target + 3 stragglers still far back in
    # own home corner must NOT trigger an anti-stall win even after multiple turns!
    game3 = ChineseCheckersGame(players=_make_players(2), seed=5)
    game3._board.clear()
    north_sorted = sorted(CORNER_TRIANGLES[3])
    p0_in_target = set(north_sorted[:7])
    p1_camping = set(north_sorted[7:])  # 3 p1 marbles fill the remaining 3 target slots
    # Put p0's remaining 3 marbles far away in South home corner (distance > 3 from North)
    p0_far = {(-4, 8), (-4, 7), (-3, 7)}
    # Put p1's remaining 7 marbles in central-south nodes disjoint from p0_far & (-2, 6)
    p1_other = {(-4, 5), (-3, 5), (-2, 5), (-1, 5), (-4, 6), (-3, 6), (0, 4)}
    game3._marbles["p0"] = p0_in_target | p0_far
    game3._marbles["p1"] = p1_camping | p1_other
    for c in game3._marbles["p0"]:
        game3._board[c] = "p0"
    for c in game3._marbles["p1"]:
        game3._board[c] = "p1"

    # Make 3 consecutive moves with far stragglers -> MUST NOT win prematurely!
    game3.apply_action("p0", {"action": "move", "from": [-3, 7], "to": [-2, 6]})
    assert game3.finished is False
    game3.apply_action("p1", {"action": "move", "from": [0, 4], "to": [0, 3]})
    assert game3.finished is False
    game3.apply_action("p0", {"action": "move", "from": [-2, 6], "to": [-3, 7]})
    assert game3.finished is False
    game3.apply_action("p1", {"action": "move", "from": [0, 3], "to": [0, 2]})
    assert game3.finished is False
    game3.apply_action("p0", {"action": "move", "from": [-3, 7], "to": [-2, 6]})
    assert game3.finished is False
    assert game3.winner is None


def test_chinese_checkers_takeover_and_full_ai_simulations() -> None:
    # Takeover test
    game = ChineseCheckersGame(players=_make_players(2, all_ai=False), seed=9)
    assert game.pending_ai_ids() == []
    assert game.takeover_player_as_ai("p0") is True
    assert game.takeover_player_as_ai("nonexistent") is False
    assert game.pending_ai_ids() == ["p0"]
    ev = game.ai_step("p0")
    assert ev is not None and ev["ok"] is True

    # Full AI-vs-AI simulations across 2, 3, 4, and 6 players + difficulties
    for count, diff in ((2, "hard"), (2, "easy"), (3, "normal"), (4, "normal"), (6, "normal")):
        sim = ChineseCheckersGame(
            players=_make_players(count, all_ai=True),
            difficulty=diff,
            seed=100 + count,
        )
        steps = 0
        while not sim.finished and steps < 2000:
            pid = sim.current_turn_player_id()
            assert pid is not None
            assert sim.pending_ai_ids() == [pid]
            out = sim.ai_step(pid)
            assert out is not None and out["ok"] is True
            steps += 1
        assert sim.finished is True, f"{count}-player {diff} did not finish!"
        assert sim.winner is not None
        assert len(sim.winner_ids) >= 1
        json.dumps(sim.to_dict("p0"))
        json.dumps(sim.get_result_summary())


# ============================================================================
# 3. Quoridor (步步为营)
# ============================================================================


def test_quoridor_wall_overlap_crossing_and_bfs_lock() -> None:
    game = QuoridorGame(difficulty="normal", seed=1)
    snap = game.to_dict()
    assert snap["pawns"] == {"human": [8, 4], "bot": [0, 4]}
    assert snap["walls_left"] == {"human": 10, "bot": 10}
    assert snap["shortest_paths"] == {"human": 8, "bot": 8}

    # Place H wall at (3, 3)
    res = game.apply_action("human", {"action": "wall", "orientation": "H", "row": 3, "col": 3})
    assert res["ok"] is True
    assert game.walls_left["human"] == 9
    assert game.turn == "bot"

    # Bot tries duplicate, crossing V at (3,3), and half-overlapping H at (3,2)/(3,4)
    for bad in (
        {"action": "wall", "orientation": "H", "row": 3, "col": 3},
        {"action": "wall", "orientation": "V", "row": 3, "col": 3},
        {"action": "wall", "orientation": "H", "row": 3, "col": 2},
        {"action": "wall", "orientation": "H", "row": 3, "col": 4},
        {"action": "wall", "orientation": "H", "row": 8, "col": 0},
        {"action": "wall", "orientation": "V", "row": -1, "col": 0},
    ):
        with pytest.raises(ValueError):
            game.apply_action("bot", bad)

    # Now build a full horizontal barrier across row 4 leaving ONLY column 8 open:
    # H walls at (4, 0), (4, 2), (4, 4), (4, 6) cover cols 0..7!
    game2 = QuoridorGame(difficulty="normal", seed=2)
    game2.h_walls = {(4, 0), (4, 2), (4, 4), (4, 6)}
    # A vertical wall at (4, 7) doesn't seal row 4 yet because col 8 can go straight through;
    # let's seal the last remaining passage at col 8 using H wall at (3, 7) + V wall at (3, 7) wait:
    # Even simpler: place V(4, 7) blocking (4,7)-(4,8) & (5,7)-(5,8), then H(3, 7) blocks
    # (3,7)-(4,7) and (3,8)-(4,8) -> COMPLETELY SEALS human (8,4) from row 0!
    game2.v_walls = {(4, 7)}
    ok_before, _ = game2.is_valid_wall("H", 3, 7, "human")
    assert ok_before is False
    with pytest.raises(ValueError, match="封死"):
        game2.apply_action("human", {"action": "wall", "orientation": "H", "row": 3, "col": 7})

    # Verify wall completely trapping bot in a 1x1 corner (0, 0) is also rejected
    game3 = QuoridorGame(difficulty="normal", seed=3)
    game3.pawns["bot"] = (0, 0)
    game3.h_walls = {(0, 0)}  # blocks (0,0)-(1,0)
    ok_trap, _ = game3.is_valid_wall("V", 0, 0, "human")
    assert ok_trap is False
    with pytest.raises(ValueError):
        game3.apply_action("human", {"action": "wall", "orientation": "V", "row": 0, "col": 0})


def test_quoridor_straight_and_diagonal_jump_rules() -> None:
    # 1. Straight jump open -> diagonal NOT allowed
    game = QuoridorGame(seed=10)
    game.pawns["human"] = (5, 4)
    game.pawns["bot"] = (4, 4)
    moves = set(game.get_legal_pawn_moves("human"))
    assert (3, 4) in moves  # straight jump!
    assert (4, 3) not in moves  # diagonal FORBIDDEN when straight jump open
    assert (4, 5) not in moves

    res = game.apply_action("human", {"action": "move", "row": 3, "col": 4})
    assert res["jump_kind"] == "straight"

    # 2. Straight jump blocked by wall behind opponent -> diagonal side-steps allowed!
    game2 = QuoridorGame(seed=11)
    game2.pawns["human"] = (5, 4)
    game2.pawns["bot"] = (4, 4)
    game2.h_walls = {(3, 4)}  # wall directly behind bot between row 3 and row 4
    moves2 = set(game2.get_legal_pawn_moves("human"))
    assert (3, 4) not in moves2
    assert (4, 3) in moves2
    assert (4, 5) in moves2

    # Add side wall blocking right diagonal (4, 4) <-> (4, 5)
    game2.v_walls = {(4, 4)}
    moves2_side = set(game2.get_legal_pawn_moves("human"))
    assert (4, 3) in moves2_side
    assert (4, 5) not in moves2_side

    res2 = game2.apply_action("human", {"action": "move", "row": 4, "col": 3})
    assert res2["jump_kind"] == "diagonal"

    # 3. Straight jump blocked by board edge -> diagonal side-step wins on row 0!
    game3 = QuoridorGame(seed=12)
    game3.pawns["human"] = (1, 4)
    game3.pawns["bot"] = (0, 4)
    moves3 = set(game3.get_legal_pawn_moves("human"))
    assert (0, 3) in moves3
    assert (0, 5) in moves3
    res3 = game3.apply_action("human", {"action": "move", "row": 0, "col": 5})
    assert res3["jump_kind"] == "diagonal"
    assert res3["finished"] is True
    assert game3.winner == "human"


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_quoridor_full_simulated_matches(difficulty: str) -> None:
    game = QuoridorGame(difficulty=difficulty, seed=2025)
    rng = random.Random(77)
    steps = 0
    while not game.finished and steps < 260:
        if game.is_bot_turn():
            ev = game.bot_step()
            assert ev is not None and ev["ok"] is True
        else:
            # Simple greedy human policy advancing toward row 0
            legal = game.get_legal_pawn_moves("human")
            legal.sort(key=lambda pos: (pos[0], abs(pos[1] - 4)))
            chosen = legal[0] if rng.random() < 0.85 else rng.choice(legal)
            ev = game.apply_action("human", {"action": "move", "row": chosen[0], "col": chosen[1]})
            assert ev["ok"] is True
        steps += 1

    assert game.finished is True
    assert game.winner in ("human", "bot", "draw")
    snap = game.to_dict()
    assert snap["legal_moves"] == []
    assert snap["legal_walls"] == []
    json.dumps(snap)
    json.dumps(game.get_result_summary())


# ============================================================================
# 4. Mancala (播棋 / Kalah)
# ============================================================================


def test_mancala_extra_turn_capture_skip_and_sweep() -> None:
    game = MancalaGame(difficulty="normal", seeds_per_pit=4, seed=1)
    assert sum(game.board) == 48

    # 1. Extra turn: opening pit 2 (4 seeds) drops into 3, 4, 5, 6 (HUMAN_STORE)
    res = game.apply_action("human", {"action": "sow", "pit": 2})
    assert res["extra_turn"] is True
    assert res["sow_path"] == [3, 4, 5, 6]
    assert game.last_sow_path == [3, 4, 5, 6]
    assert game.turn == "human"
    assert game.board[HUMAN_STORE] == 1
    assert sum(game.board) == 48

    # 2. Capture: landing in empty own pit while opposite pit has seeds
    cap_game = MancalaGame(seed=2)
    cap_game.board = [1, 0, 0, 0, 0, 2, 10, 4, 4, 4, 4, 5, 4, 10]
    # Human sows pit 0 (1 seed) -> lands in pit 1 (empty!), opposite pit 11 has 5 seeds -> captures 6!
    res_cap = cap_game.apply_action("human", {"pit": 0})
    assert res_cap["captured"] == 6
    assert res_cap["extra_turn"] is False
    assert cap_game.board[1] == 0
    assert cap_game.board[11] == 0
    assert cap_game.board[HUMAN_STORE] == 16
    assert cap_game.turn == "bot"

    # 3. NO capture when opposite pit is empty
    nocap = MancalaGame(seed=3)
    nocap.board = [1, 0, 0, 0, 0, 2, 10, 4, 4, 4, 4, 0, 4, 15]
    res_nc = nocap.apply_action("human", {"pit": 0})
    assert res_nc["captured"] == 0
    assert nocap.board[1] == 1
    assert nocap.board[HUMAN_STORE] == 10

    # 4. Skip opponent's store on wrap-around
    wrap = MancalaGame(seed=4)
    wrap.board = [0, 0, 0, 0, 0, 14, 0, 1, 1, 1, 1, 1, 1, 28]
    res_wrap = wrap.apply_action("human", {"pit": 5})
    assert BOT_STORE not in res_wrap["sow_path"]
    assert HUMAN_STORE in res_wrap["sow_path"]
    assert wrap.board[BOT_STORE] == 28  # unchanged!
    assert sum(wrap.board) == 48

    # 5. Endgame sweep when one side becomes empty
    end_game = MancalaGame(seed=5)
    end_game.board = [0, 0, 0, 0, 0, 1, 20, 3, 2, 1, 0, 0, 1, 20]
    res_end = end_game.apply_action("human", {"pit": 5})
    assert res_end["finished"] is True
    assert end_game.finished is True
    assert end_game.board[0:6] == [0] * 6
    assert end_game.board[7:13] == [0] * 6
    assert end_game.board[HUMAN_STORE] == 21
    assert end_game.board[BOT_STORE] == 27
    assert end_game.winner == "bot"
    assert sum(end_game.board) == 48


def test_mancala_validation_and_6_seed_variant() -> None:
    with pytest.raises(ValueError):
        MancalaGame(seeds_per_pit=5)

    g6 = MancalaGame(seeds_per_pit=6, difficulty="hard", seed=12)
    assert g6.total_seeds == 72
    assert sum(g6.board) == 72

    # Human cannot play store or bot pits
    for bad_pit in (-1, 6, 7, 13):
        with pytest.raises(ValueError):
            g6.apply_action("human", {"pit": bad_pit})


@pytest.mark.parametrize(
    ("difficulty", "seeds"),
    [("easy", 4), ("normal", 4), ("hard", 4), ("hard", 6)],
)
def test_mancala_full_simulations_and_seed_conservation(
    difficulty: str, seeds: int
) -> None:
    game = MancalaGame(difficulty=difficulty, seeds_per_pit=seeds, seed=42)
    rng = random.Random(99)
    total = 12 * seeds
    steps = 0
    while not game.finished and steps < 300:
        assert sum(game.board) == total
        if game.is_bot_turn():
            ev = game.bot_step()
            assert ev is not None and ev["ok"] is True
        else:
            legal = game.get_legal_pits("human")
            assert len(legal) > 0
            pit = rng.choice(legal)
            ev = game.apply_action("human", {"pit": pit})
            assert ev["ok"] is True
        assert sum(game.board) == total
        steps += 1

    assert game.finished is True
    assert game.winner in ("human", "bot", "draw")
    assert game.board[HUMAN_STORE] + game.board[BOT_STORE] == total
    json.dumps(game.to_dict())
    json.dumps(game.get_result_summary())


# ============================================================================
# 5. Dots & Boxes (点格棋)
# ============================================================================


def test_dots_boxes_single_and_double_box_extra_turn() -> None:
    game = DotsBoxesGame(size=4, difficulty="normal", seed=1)
    assert game.size == 4
    assert game.dot_size == 5
    assert game.total_boxes == 16
    assert game.total_edges == 40

    # Set up two adjacent boxes (0, 0) and (0, 1) sharing vertical edge ("v", 0, 1),
    # each with 3 outer sides already drawn!
    game.h[0][0] = "human"
    game.h[1][0] = "bot"
    game.v[0][0] = "human"
    game.h[0][1] = "bot"
    game.h[1][1] = "human"
    game.v[0][2] = "bot"
    game.edges_drawn = 6

    # Single edge ("v", 0, 1) completes BOTH boxes at once AND grants extra turn!
    res = game.apply_action("human", {"action": "draw", "kind": "v", "row": 0, "col": 1})
    assert res["ok"] is True
    assert sorted(res["completed_boxes"]) == [[0, 0], [0, 1]]
    assert res["extra_turn"] is True
    assert game.scores["human"] == 2
    assert game.turn == "human"

    # Duplicate edge rejected
    with pytest.raises(ValueError):
        game.apply_action("human", {"kind": "v", "row": 0, "col": 1})

    # Drawing non-completing edge passes turn to bot
    res2 = game.apply_action("human", {"kind": "h", "row": 4, "col": 3})
    assert res2["completed_boxes"] == []
    assert res2["extra_turn"] is False
    assert game.turn == "bot"


def test_dots_boxes_ai_chain_sacrifice_and_hard_double_cross() -> None:
    # 1. Smallest-chain sacrifice: on 3x3 board, isolate (0,0) as a 1-box sacrifice
    # and leave row 2 ((2,0)-(2,1)-(2,2)) as an unopened 3-box chain.
    # Hard/normal AI must open the 1-box sacrifice rather than the 3-box chain!
    sac3 = DotsBoxesGame(size=3, difficulty="hard", seed=5, first_player="bot")
    # Fill every edge EXCEPT:
    # - 1-box chain at (0,0): leave h[0][0] and v[0][0] open (2 sides drawn -> h[1][0], v[0][1] drawn)
    # - 3-box chain along row 2: (2,0)-(2,1)-(2,2): leave v[2][0], v[2][1], v[2][2], v[2][3] open
    #   (so h[2][0..2] and h[3][0..2] are drawn -> each box in row 2 has 2 sides!)
    for r in range(4):
        for c in range(3):
            sac3.h[r][c] = "human"
    for r in range(3):
        for c in range(4):
            sac3.v[r][c] = "human"
    # Open 1-box sacrifice at (0, 0)
    sac3.h[0][0] = None
    sac3.v[0][0] = None
    # Open 3-box chain on row 2
    for c in range(4):
        sac3.v[2][c] = None
    # Sync box owners/scores for already-4-sided boxes
    for br in range(3):
        for bc in range(3):
            if (
                sac3.h[br][bc]
                and sac3.h[br + 1][bc]
                and sac3.v[br][bc]
                and sac3.v[br][bc + 1]
            ):
                sac3.boxes[br][bc] = "human"
                sac3.scores["human"] += 1
    sac3.edges_drawn = sac3.total_edges - 6

    ev_sac = sac3.bot_step()
    assert ev_sac is not None
    # Bot MUST sacrifice the 1-box corner (0,0) via h[0][0] or v[0][0], NOT the 3-box row 2!
    assert (ev_sac["kind"], ev_sac["row"], ev_sac["col"]) in {("h", 0, 0), ("v", 0, 0)}

    # 2. Hard-mode Double-Cross test!
    # Size 3x3 (9 boxes):
    # - Open 2-box chain at (0,0)-(0,1):
    #   (0,0) has 3 sides drawn (missing only v[0][1] shared with (0,1))
    #   (0,1) has 2 sides drawn (missing v[0][1] and v[0][2], while (0,2) is completed!)
    # - Unopened 3-box chain along row 2: (2,0)-(2,1)-(2,2) (missing v[2][0..3])
    # - Remaining 4 boxes completed (2 human, 2 bot -> bot has 2, taking 2 gives 4 <= 4,
    #   so bot needs the 3-box chain to win 5-4!).
    dc = DotsBoxesGame(size=3, difficulty="hard", seed=9, first_player="bot")
    for r in range(4):
        for c in range(3):
            dc.h[r][c] = "human"
    for r in range(3):
        for c in range(4):
            dc.v[r][c] = "human"
    # Open 2-box active chain (0,0) [3 sides] <-> (0,1) [2 sides]
    dc.v[0][1] = None  # shared between (0,0) and (0,1)
    dc.h[0][1] = None  # far outside edge of (0,1) -> playing h[0][1] is the DOUBLE-CROSS!
    # Open 3-box unopened chain on row 2
    for c in range(4):
        dc.v[2][c] = None
    # Assign completed 4 boxes evenly: 2 human, 2 bot
    completed_list = [(0, 2), (1, 0), (1, 1), (1, 2)]
    for idx, (br, bc) in enumerate(completed_list):
        owner = "bot" if idx < 2 else "human"
        dc.boxes[br][bc] = owner
        dc.scores[owner] += 1
    dc.edges_drawn = dc.total_edges - 6

    ev_dc = dc.bot_step()
    assert ev_dc is not None
    # Hard AI executes the textbook double-cross by playing ("h", 0, 1)!
    assert (ev_dc["kind"], ev_dc["row"], ev_dc["col"]) == ("h", 0, 1)
    assert ev_dc["completed_boxes"] == []
    assert ev_dc["extra_turn"] is False
    assert dc.turn == "human"


@pytest.mark.parametrize(
    ("size", "difficulty"),
    [(4, "easy"), (4, "hard"), (5, "normal"), (5, "hard")],
)
def test_dots_boxes_full_simulations(size: int, difficulty: str) -> None:
    game = DotsBoxesGame(size=size, difficulty=difficulty, seed=314)
    rng = random.Random(271)
    steps = 0
    while not game.finished and steps < game.total_edges + 5:
        if game.is_bot_turn():
            ev = game.bot_step()
            assert ev is not None and ev["ok"] is True
        else:
            edges = game.get_legal_edges()
            assert len(edges) > 0
            kind, r, c = rng.choice(edges)
            ev = game.apply_action("human", {"kind": kind, "row": r, "col": c})
            assert ev["ok"] is True
        steps += 1

    assert game.finished is True
    assert steps == game.total_edges
    assert game.scores["human"] + game.scores["bot"] == game.total_boxes
    assert game.winner in ("human", "bot", "draw")
    json.dumps(game.to_dict())
    json.dumps(game.get_result_summary())


def test_edge_cases_resign_wall_exhaustion_and_tactical_ai() -> None:
    # 1. Chinese Checkers positional constructor + resign in 2P and 3P
    cc2 = ChineseCheckersGame(_make_players(2), seed=1)
    r2 = cc2.apply_action("p0", {"action": "resign"})
    assert r2["finished"] is True and cc2.winner == "p1"

    cc3 = ChineseCheckersGame(_make_players(3), seed=2)
    r3 = cc3.apply_action("p0", {"action": "resign"})
    assert r3["finished"] is False
    assert cc3.current_turn_player_id() == "p1"
    # Resigned player's 10 marbles must be cleared so opposite target triangle is never blocked
    assert len(cc3._marbles["p0"]) == 0
    assert all(owner != "p0" for owner in cc3._board.values())
    assert all(node not in cc3._board for node in CORNER_TRIANGLES[0])

    # Verify in 4P too: p0 (corner 0) resigns -> p2 (corner 3, targeting corner 0) has open target
    cc4 = ChineseCheckersGame(_make_players(4), seed=6)
    r4 = cc4.apply_action("p0", {"action": "resign"})
    assert r4["finished"] is False
    assert all(node not in cc4._board for node in CORNER_TRIANGLES[0])
    snap4 = cc4.to_dict("p1")
    p0_view = next(p for p in snap4["players"] if p["id"] == "p0")
    assert p0_view["resigned"] is True
    assert p0_view["total_marbles"] == 0

    # 2. Quoridor wall exhaustion + strategic blocking when human is 1 step from goal
    q = QuoridorGame(difficulty="hard", seed=1, first_player="bot")
    q.pawns["human"] = (1, 4)
    q.pawns["bot"] = (5, 4)
    ev = q.bot_step()
    assert ev is not None and ev["action"] == "wall"

    q.walls_left["human"] = 0
    assert q.get_legal_walls("human") == []
    with pytest.raises(ValueError, match="用完"):
        q.apply_action("human", {"action": "wall", "orientation": "H", "row": 5, "col": 4})

    r_q = q.apply_action("human", {"action": "resign"})
    assert r_q["finished"] is True and q.winner == "bot"

    # 3. Mancala 13-seed wrap-around capture & resign
    m = MancalaGame(difficulty="hard", seed=3)
    m.board = [0, 0, 13, 0, 0, 0, 10, 4, 4, 4, 4, 4, 5, 0]
    res_m = m.apply_action("human", {"pit": 2})
    # Sows 13 seeds skipping BOT_STORE (13), landing back on pit 2 (was emptied -> count 1),
    # capturing pit 2 (1) + opposite pit 10 (was 4, +1 during lap = 5) => 6 seeds!
    assert res_m["captured"] == 6
    assert m.board[2] == 0
    assert m.board[10] == 0
    assert m.board[HUMAN_STORE] == 10 + 1 + 6
    assert sum(m.board) == 48

    m2 = MancalaGame(seed=4)
    r_m = m2.apply_action("human", {"action": "resign"})
    assert r_m["finished"] is True and m2.winner == "bot"

    # 4. Dots & Boxes resign + invalid size rejection
    with pytest.raises(ValueError):
        DotsBoxesGame(size=1)
    with pytest.raises(ValueError):
        DotsBoxesGame(size=9)
    db = DotsBoxesGame(size=4, seed=5)
    r_db = db.apply_action("human", {"action": "resign"})
    assert r_db["finished"] is True and db.winner == "bot"

