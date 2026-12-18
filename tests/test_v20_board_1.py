from __future__ import annotations

import json
import random
import time
from collections import Counter
from typing import Any

import pytest
from astrbot_plugin_game_companion.games_v20 import (
    V20_SPECS_BY_TYPE,
    V20DuelProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.dark_xiangqi import (
    MAX_QUIET_MOVES as DARK_MAX_QUIET,
)
from astrbot_plugin_game_companion.games_v20.dark_xiangqi import (
    DarkXiangqiGame,
    DarkXiangqiPiece,
)
from astrbot_plugin_game_companion.games_v20.jungle_chess import (
    BOT_DEN,
    BOT_TRAPS,
    HUMAN_DEN,
    HUMAN_TRAPS,
    RIVER_CELLS,
    JungleChessGame,
    JunglePiece,
)
from astrbot_plugin_game_companion.games_v20.jungle_chess import (
    MAX_PLIES as JUNGLE_MAX_PLIES,
)
from astrbot_plugin_game_companion.games_v20.luzhanqi import (
    ALL_CAMPS,
    ALL_HQS,
    BOT_HQS,
    EXPECTED_PIECE_COUNTS,
    HUMAN_FORMATIONS,
    HUMAN_HQS,
    LuzhanqiGame,
    LuzhanqiPiece,
)

# ===========================================================================
# 1. Shared V20 Duel Engine Contract & Registry Tests
# ===========================================================================


@pytest.mark.parametrize(
    ("game_type", "cls"),
    [
        ("jungle_chess", JungleChessGame),
        ("dark_xiangqi", DarkXiangqiGame),
        ("luzhanqi", LuzhanqiGame),
    ],
)
def test_v20_duel_contract_and_registry(game_type: str, cls: type[Any]) -> None:
    loaded = load_v20_game_class(game_type)
    assert loaded is cls

    spec = V20_SPECS_BY_TYPE[game_type]
    assert cls.GAME_TYPE == spec.game_type == game_type
    assert cls.GAME_KIND == spec.kind == "duel"
    assert cls.TITLE_ZH == spec.title_zh
    assert cls.MIN_PLAYERS == 1
    assert cls.MAX_PLAYERS == 2
    assert cls.DEFAULT_PLAYERS == 2
    assert cls.SUPPORTS_SOLO is False
    assert cls.SUPPORTS_COOP is False

    game = cls(difficulty="HARD", mode="duel", seed=42)
    assert isinstance(game, V20DuelProtocol)
    assert game.difficulty == "hard"
    assert game.phase == "playing"
    assert game.finished is False
    assert game.winner is None
    assert game.winner_ids == []
    assert game.turn == "human"
    assert game.move_count == 0
    assert isinstance(game.status_text, str) and game.status_text
    assert isinstance(game.events, list) and len(game.events) >= 1
    assert game.is_bot_turn() is False
    assert game.bot_step() is None

    # Chinese difficulty alias normalization
    g_zh = cls(difficulty="困难", seed=7)
    assert g_zh.difficulty == "hard"
    g_fb = cls(difficulty="unknown_diff", seed=7)
    assert g_fb.difficulty == "normal"

    # JSON serializability of to_dict & result summary
    for viewer in ("human", "spectator", "bot"):
        snap = game.to_dict(viewer)
        raw_json = json.dumps(snap, ensure_ascii=False)
        assert raw_json
        assert snap["game_type"] == game_type
        assert "legal_moves" in snap

    summary = game.get_result_summary()
    assert set(summary.keys()) == {"winner", "score_text", "highlights", "move_count"}

    # Wrong turn rejected
    with pytest.raises(ValueError):
        game.apply_action("bot", {"action": "move", "from": [0, 0], "to": [0, 1]})

    # Event seq remains strictly monotonic even past MAX_EVENTS = 60 cap
    for idx in range(65):
        game._push_event("probe", f"event-{idx}")
    seqs = [e["seq"] for e in game.events]
    assert len(game.events) == 60
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)
    assert seqs[-1] >= 66

    # Resign works cleanly and finishes game
    res = game.apply_action("human", {"action": "resign"})
    assert res["ok"] is True
    assert game.finished is True
    assert game.phase == "finished"
    assert game.winner == "bot"
    assert game.winner_ids == ["bot"]
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "resign"})


# ===========================================================================
# 2. Jungle Chess (斗兽棋) Authentic Rules & AI Tests
# ===========================================================================


def _clear_jungle_board(game: JungleChessGame) -> None:
    for r in range(9):
        for c in range(7):
            game.board[r][c] = None


def test_jungle_initial_setup_and_geometry() -> None:
    game = JungleChessGame(seed=101)
    assert len(RIVER_CELLS) == 12
    assert len(BOT_TRAPS) == 3 and len(HUMAN_TRAPS) == 3
    assert game._piece_count("human") == 8
    assert game._piece_count("bot") == 8

    # Verify exact symmetric pieces
    h_ranks = sorted(
        game.board[r][c].rank
        for r in range(9)
        for c in range(7)
        if game.board[r][c] is not None and game.board[r][c].owner == "human"
    )
    b_ranks = sorted(
        game.board[r][c].rank
        for r in range(9)
        for c in range(7)
        if game.board[r][c] is not None and game.board[r][c].owner == "bot"
    )
    assert h_ranks == [1, 2, 3, 4, 5, 6, 7, 8]
    assert b_ranks == [1, 2, 3, 4, 5, 6, 7, 8]
    assert game.board[BOT_DEN[0]][BOT_DEN[1]] is None
    assert game.board[HUMAN_DEN[0]][HUMAN_DEN[1]] is None

    # Coordinate aliases (from_row/from_col/to_row/to_col) & strict validation
    with pytest.raises(ValueError, match="整数"):
        game.apply_action("human", {"from": [True, 0], "to": [False, 0]})
    with pytest.raises(ValueError, match="超出棋盘"):
        game.apply_action("human", {"from_row": 8, "from_col": 0, "to_row": 9, "to_col": 0})
    with pytest.raises(ValueError, match="不能相同"):
        game.apply_action("human", {"from_row": 8, "from_col": 0, "to_row": 8, "to_col": 0})
    res_alias = game.apply_action(
        "human", {"from_row": 6, "from_col": 0, "to_row": 5, "to_col": 0}
    )
    assert res_alias["ok"] is True


def test_jungle_rat_river_and_elephant_rules() -> None:
    game = JungleChessGame(seed=1)
    _clear_jungle_board(game)
    # Place human rat on bank (3, 0), bot elephant on bank (3, 3) and (2, 1), bot rat in river (4, 1)
    game.board[3][0] = JunglePiece("human", 1)  # Rat on land
    game.board[2][0] = JunglePiece("bot", 8)    # Elephant on land adjacent to human rat
    game.board[5][0] = JunglePiece("human", 8)  # Human elephant
    game.board[4][0] = JunglePiece("bot", 1)    # Bot rat on land adjacent to human elephant
    game.board[0][0] = JunglePiece("bot", 2)    # Extra bot piece so game doesn't end immediately

    # Elephant CANNOT eat Rat on land
    with pytest.raises(ValueError, match="象不能吃"):
        game.apply_action("human", {"from": [5, 0], "to": [4, 0]})

    # Non-rat (Elephant) CANNOT enter river
    with pytest.raises(ValueError, match="只有鼠可以下河"):
        game.apply_action("human", {"from": [5, 0], "to": [5, 1]})

    # Rat eats Elephant on land (land -> land)
    res = game.apply_action("human", {"from": [3, 0], "to": [2, 0]})
    assert res["ok"] is True
    assert res["captured"]["rank"] == 8
    assert game.board[2][0] is not None and game.board[2][0].rank == 1

    # Now test river-to-land restriction: put human rat inside river (3, 1), bot elephant on land (3, 0) & (2, 1), bot rat on land (3, 0)
    _clear_jungle_board(game)
    game.turn = "human"
    game.board[3][1] = JunglePiece("human", 1)  # Rat in river
    game.board[2][1] = JunglePiece("bot", 8)    # Elephant on land next to river rat
    game.board[3][0] = JunglePiece("bot", 1)    # Bot rat on land next to river rat
    game.board[4][1] = JunglePiece("bot", 1)    # Bot rat IN RIVER next to human river rat
    game.board[5][3] = JunglePiece("human", 1)  # Human rat on land next to river
    game.board[5][2] = JunglePiece("bot", 1)    # Bot rat in river next to land human rat

    # Rat in river CANNOT eat Elephant on land!
    with pytest.raises(ValueError, match="河中与陆地"):
        game.apply_action("human", {"from": [3, 1], "to": [2, 1]})

    # Rat in river CANNOT eat Rat on land!
    with pytest.raises(ValueError, match="河中与陆地"):
        game.apply_action("human", {"from": [3, 1], "to": [3, 0]})

    # Rat on land CANNOT eat Rat in river!
    with pytest.raises(ValueError, match="河中与陆地"):
        game.apply_action("human", {"from": [5, 3], "to": [5, 2]})

    # Water-to-water Rat battle IS allowed!
    res2 = game.apply_action("human", {"from": [3, 1], "to": [4, 1]})
    assert res2["ok"] is True
    assert res2["captured"]["rank"] == 1
    assert game.board[4][1].owner == "human"


def test_jungle_lion_tiger_river_jump_and_rat_blocking() -> None:
    game = JungleChessGame(seed=2)
    _clear_jungle_board(game)
    game.board[3][0] = JunglePiece("human", 7)  # Human Lion on left bank
    game.board[3][3] = JunglePiece("bot", 5)    # Bot Leopard on middle bank (catchable)
    game.board[6][4] = JunglePiece("human", 6)  # Human Tiger below right river
    game.board[2][4] = JunglePiece("bot", 4)    # Bot Wolf above right river
    game.board[3][1] = JunglePiece("bot", 1)    # Bot Rat blocking horizontal river (3,1)
    game.board[4][4] = JunglePiece("human", 1)  # OWN Rat blocking vertical river (4,4)
    game.board[0][0] = JunglePiece("bot", 2)

    # Horizontal jump blocked by enemy rat in (3,1)
    with pytest.raises(ValueError, match="河中有鼠阻挡"):
        game.apply_action("human", {"from": [3, 0], "to": [3, 3]})

    # Vertical jump blocked by OWN rat in (4,4)
    with pytest.raises(ValueError, match="河中有鼠阻挡"):
        game.apply_action("human", {"from": [6, 4], "to": [2, 4]})

    # Clear blocking rats and verify both horizontal & vertical jumps succeed!
    game.board[3][1] = None
    res_h = game.apply_action("human", {"from": [3, 0], "to": [3, 3]})
    assert res_h["ok"] is True
    assert res_h["move"]["jumped_river"] is True
    assert res_h["captured"]["rank"] == 5

    # Tiger CANNOT jump across river onto higher-rank Elephant!
    game.turn = "human"
    game.board[4][4] = None
    game.board[2][4] = JunglePiece("bot", 8)
    with pytest.raises(ValueError, match="等级不足"):
        game.apply_action("human", {"from": [6, 4], "to": [2, 4]})

    # Tiger CAN jump across river onto Wolf (rank 4)
    game.board[2][4] = JunglePiece("bot", 4)
    res_v = game.apply_action("human", {"from": [6, 4], "to": [2, 4]})
    assert res_v["ok"] is True
    assert res_v["move"]["jumped_river"] is True
    assert res_v["captured"]["rank"] == 4


def test_jungle_traps_dens_and_win_draw_conditions() -> None:
    game = JungleChessGame(seed=3)
    _clear_jungle_board(game)
    # Bot Elephant inside Human's trap (7, 3) => drops to rank 0!
    game.board[7][3] = JunglePiece("bot", 8)
    game.board[7][2] = JunglePiece("human", 2)  # Human Cat can capture trapped Bot Elephant!
    # Bot Rat inside Human's trap (8, 2) => drops to rank 0, so even Human Elephant can capture it!
    game.board[8][2] = JunglePiece("bot", 1)
    game.board[8][1] = JunglePiece("human", 8)
    # Human Lion inside OWN trap (8, 4) => NOT weakened!
    game.board[8][4] = JunglePiece("human", 7)
    game.board[7][4] = JunglePiece("bot", 3)    # Bot Dog cannot capture Lion in human's own trap
    # Human Dog in Bot's trap (1, 3) => cannot capture normal Bot Cat at (1, 2), CAN enter den (0, 3)!
    game.board[1][3] = JunglePiece("human", 3)
    game.board[1][2] = JunglePiece("bot", 2)

    assert game.board[7][3].effective_rank_at(7, 3) == 0
    assert game.board[8][4].effective_rank_at(8, 4) == 7
    assert game.board[1][3].effective_rank_at(1, 3) == 0

    # Cannot enter OWN den (8, 3)
    with pytest.raises(ValueError, match="己方兽穴"):
        game.apply_action("human", {"from": [8, 4], "to": [8, 3]})

    # Piece in enemy trap cannot capture normal enemy piece
    with pytest.raises(ValueError, match="敌方陷阱"):
        game.apply_action("human", {"from": [1, 3], "to": [1, 2]})

    # Human Cat captures trapped Bot Elephant!
    res1 = game.apply_action("human", {"from": [7, 2], "to": [7, 3]})
    assert res1["ok"] is True and res1["captured"]["rank"] == 8

    # Bot Dog CANNOT capture Human Lion standing in human's OWN trap (8, 4)
    with pytest.raises(ValueError, match="等级不足"):
        game.apply_action("bot", {"from": [7, 4], "to": [8, 4]})

    # Human Elephant captures trapped Bot Rat in human trap (8, 2)
    game.turn = "human"
    res2 = game.apply_action("human", {"from": [8, 1], "to": [8, 2]})
    assert res2["ok"] is True and res2["captured"]["rank"] == 1

    # Human Dog enters Bot Den (0, 3) => immediate Human victory!
    game.turn = "human"
    res3 = game.apply_action("human", {"from": [1, 3], "to": [0, 3]})
    assert res3["ok"] is True
    assert game.finished is True
    assert game.winner == "human"

    # 120-ply draw protection
    g_draw = JungleChessGame(seed=4)
    _clear_jungle_board(g_draw)
    g_draw.board[8][0] = JunglePiece("human", 2)
    g_draw.board[0][0] = JunglePiece("bot", 2)
    g_draw.move_count = JUNGLE_MAX_PLIES - 1
    res_d = g_draw.apply_action("human", {"from": [8, 0], "to": [7, 0]})
    assert res_d["ok"] is True
    assert g_draw.finished is True
    assert g_draw.winner == "draw"

    # Elimination win (capturing opponent's last piece)
    g_elim = JungleChessGame(seed=40)
    _clear_jungle_board(g_elim)
    g_elim.board[2][0] = JunglePiece("human", 7)
    g_elim.board[1][0] = JunglePiece("bot", 2)
    res_e = g_elim.apply_action("human", {"from": [2, 0], "to": [1, 0]})
    assert res_e["ok"] is True
    assert g_elim.finished is True
    assert g_elim.winner == "human"

    # Immobilization win (Bot Cat boxed in corner (0,0) by Human Lion & Tiger)
    g_immob = JungleChessGame(seed=41)
    _clear_jungle_board(g_immob)
    g_immob.board[0][0] = JunglePiece("bot", 2)
    g_immob.board[0][1] = JunglePiece("human", 7)
    g_immob.board[2][0] = JunglePiece("human", 6)
    res_im = g_immob.apply_action("human", {"from": [2, 0], "to": [1, 0]})
    assert res_im["ok"] is True
    assert g_immob.finished is True
    assert g_immob.winner == "human"


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_jungle_full_simulated_playthroughs(difficulty: str) -> None:
    game = JungleChessGame(difficulty=difficulty, seed=200 + len(difficulty))
    rng = random.Random(99)
    t0 = time.perf_counter()
    steps = 0
    while not game.finished and steps < JUNGLE_MAX_PLIES + 5:
        if game.is_bot_turn():
            ev = game.bot_step()
            assert ev is not None and ev["ok"] is True
        else:
            legal = game.get_legal_moves("human")
            assert legal
            # Pick a den-entering or capturing move if available, else random move
            preferred = [m for m in legal if m["enters_den"] or m["capture"]]
            mv = rng.choice(preferred or legal)
            res = game.apply_action("human", {"from": mv["from"], "to": mv["to"]})
            assert res["ok"] is True
        steps += 1
    elapsed = time.perf_counter() - t0
    assert game.finished is True
    assert game.winner in ("human", "bot", "draw")
    assert game.move_count <= JUNGLE_MAX_PLIES
    assert elapsed < 12.0, f"Jungle Chess ({difficulty}) took too long: {elapsed:.2f}s"


# ===========================================================================
# 3. Dark Xiangqi (象棋翻翻棋) Rules, Zero-Leak & AI Tests
# ===========================================================================


def _clear_dark_board(game: DarkXiangqiGame) -> None:
    for r in range(4):
        for c in range(8):
            game.board[r][c] = None


def test_dark_xiangqi_roster_and_strict_zero_leak() -> None:
    g1 = DarkXiangqiGame(seed=10)
    g2 = DarkXiangqiGame(seed=99999)

    # Verify authentic 32-piece deck composition internally
    counts = Counter(
        (g1.board[r][c].color, g1.board[r][c].piece_type, g1.board[r][c].rank)
        for r in range(4)
        for c in range(8)
        if g1.board[r][c] is not None
    )
    assert sum(counts.values()) == 32
    for color in ("red", "black"):
        assert counts[(color, "general", 7)] == 1
        assert counts[(color, "advisor", 6)] == 2
        assert counts[(color, "elephant", 5)] == 2
        assert counts[(color, "chariot", 4)] == 2
        assert counts[(color, "horse", 3)] == 2
        assert counts[(color, "cannon", 2)] == 2
        assert counts[(color, "soldier", 1)] == 5

    # STRICT ZERO-LEAK: two different random seeds produce IDENTICAL to_dict before move 1!
    for viewer in ("human", "spectator", "bot"):
        d1 = g1.to_dict(viewer)
        d2 = g2.to_dict(viewer)
        assert d1 == d2
        for r in range(4):
            for c in range(8):
                cell = d1["board"][r][c]
                assert cell == {"revealed": False, "hidden": True}
                for forbidden in ("color", "piece_type", "rank", "name_zh", "owner"):
                    assert forbidden not in cell

    # First flip assigns Red vs Black colors, other 31 cells still leak ZERO info!
    res = g1.apply_action("human", {"action": "flip", "pos": [0, 0]})
    assert res["ok"] is True
    assert g1.human_color in ("red", "black")
    assert g1.bot_color == ("black" if g1.human_color == "red" else "red")
    assert g1.turn == "bot"

    snap_mid = g1.to_dict("human")
    assert snap_mid["unrevealed_count"] == 31
    assert snap_mid["board"][0][0]["revealed"] is True
    for r in range(4):
        for c in range(8):
            if (r, c) == (0, 0):
                continue
            assert snap_mid["board"][r][c] == {"revealed": False, "hidden": True}

    # On game finish, all remaining hidden pieces are revealed for review
    g1.apply_action("human", {"action": "resign"})
    snap_end = g1.to_dict("human")
    assert snap_end["finished"] is True
    for r in range(4):
        for c in range(8):
            assert "piece_type" in snap_end["board"][r][c]
            assert "color" in snap_end["board"][r][c]


def test_dark_xiangqi_captures_and_cannon_jump_rules() -> None:
    game = DarkXiangqiGame(seed=5)
    _clear_dark_board(game)
    game.human_color = "red"
    game.bot_color = "black"
    game.turn = "human"

    # Place pieces for testing rank hierarchy, soldier-vs-general, and cannon jump over face-up & face-down screens
    game.board[0][0] = DarkXiangqiPiece("red", "general", 7, "帅", revealed=True)
    game.board[0][1] = DarkXiangqiPiece("black", "soldier", 1, "卒", revealed=True)
    game.board[1][0] = DarkXiangqiPiece("red", "soldier", 1, "兵", revealed=True)
    game.board[1][1] = DarkXiangqiPiece("black", "general", 7, "将", revealed=True)
    # Cannon row 2: Red Cannon at (2,0), adjacent Black Soldier at (2,1), face-down screen at (2,2)?
    # Better: Red Cannon at (2,0), screen at (2,2) [face-down], Black Advisor at (2,5) [face-up], Black Horse at (2,7) [face-up]
    game.board[2][0] = DarkXiangqiPiece("red", "cannon", 2, "炮", revealed=True)
    game.board[2][1] = DarkXiangqiPiece("black", "soldier", 1, "卒", revealed=True)
    game.board[2][3] = DarkXiangqiPiece("black", "advisor", 6, "士", revealed=True)
    game.board[2][5] = DarkXiangqiPiece("black", "horse", 3, "马", revealed=True)
    # Row 3: Red Cannon at (3,0), FACE-DOWN screen at (3,2), Black General? (put Black Chariot at (3,6)), face-down target at (3,4)?
    game.board[3][0] = DarkXiangqiPiece("red", "cannon", 2, "炮", revealed=True)
    game.board[3][2] = DarkXiangqiPiece("red", "horse", 3, "马", revealed=False)  # Face-down screen!
    game.board[3][6] = DarkXiangqiPiece("black", "chariot", 4, "车", revealed=True)
    game.board[3][7] = DarkXiangqiPiece("black", "soldier", 1, "卒", revealed=False)

    # 帅(7) CANNOT capture 卒(1)
    with pytest.raises(ValueError, match="帅/将不能吃兵/卒"):
        game.apply_action("human", {"action": "move", "from": [0, 0], "to": [0, 1]})

    # Cannon CANNOT directly capture adjacent enemy (2,1)
    with pytest.raises(ValueError, match="炮不能直接吃相邻"):
        game.apply_action("human", {"action": "move", "from": [2, 0], "to": [2, 1]})

    # Cannon CANNOT jump over 2 screens ((2,1) and (2,3)) to hit (2,5)
    with pytest.raises(ValueError, match="恰好隔着一枚棋子"):
        game.apply_action("human", {"action": "move", "from": [2, 0], "to": [2, 5]})

    # Cannon CAN jump over 1 face-up screen (2,1) to capture higher-rank Black Advisor (2,3)!
    res_c1 = game.apply_action("human", {"action": "move", "from": [2, 0], "to": [2, 3]})
    assert res_c1["ok"] is True
    assert res_c1["move"]["cannon_jump"] is True
    assert res_c1["captured"]["piece_type"] == "advisor"

    # Cannon CANNOT jump onto a face-down piece (3,7) or empty cell (3,4)
    game.turn = "human"
    with pytest.raises(ValueError, match="敌方明子"):
        game.apply_action("human", {"action": "move", "from": [3, 0], "to": [3, 4]})
    with pytest.raises(ValueError, match="未翻开的暗棋"):
        game.apply_action("human", {"action": "move", "from": [3, 0], "to": [3, 7]})

    # Cannon CAN jump over 1 FACE-DOWN screen (3,2) to capture Black Chariot (3,6)!
    res_c2 = game.apply_action("human", {"action": "move", "from": [3, 0], "to": [3, 6]})
    assert res_c2["ok"] is True
    assert res_c2["move"]["cannon_jump"] is True
    assert res_c2["captured"]["piece_type"] == "chariot"

    # Cannon CAN move 1 step orthogonally to empty square (3,6) -> (3,5)
    game.turn = "human"
    res_cm = game.apply_action("human", {"action": "move", "from": [3, 6], "to": [3, 5]})
    assert res_cm["ok"] is True
    assert res_cm["captured"] is None

    # 兵(1) CAN capture 将(7)!
    game.turn = "human"
    res_sg = game.apply_action("human", {"action": "move", "from": [1, 0], "to": [1, 1]})
    assert res_sg["ok"] is True
    assert res_sg["captured"]["piece_type"] == "general"


def test_dark_xiangqi_50_move_draw_and_no_legal_moves_loss() -> None:
    # 1. 50-move draw
    g = DarkXiangqiGame(seed=6)
    _clear_dark_board(g)
    g.human_color = "red"
    g.bot_color = "black"
    g.turn = "human"
    g.board[0][0] = DarkXiangqiPiece("red", "chariot", 4, "车", revealed=True)
    g.board[3][7] = DarkXiangqiPiece("black", "chariot", 4, "车", revealed=True)
    g.quiet_moves = DARK_MAX_QUIET - 1
    res = g.apply_action("human", {"action": "move", "from": [0, 0], "to": [0, 1]})
    assert res["ok"] is True
    assert g.finished is True
    assert g.winner == "draw"

    # 2. No-legal-moves loss (Black Soldier boxed in by Red Advisors, 0 flips left)
    g2 = DarkXiangqiGame(seed=7)
    _clear_dark_board(g2)
    g2.human_color = "red"
    g2.bot_color = "black"
    g2.turn = "human"
    g2.board[0][0] = DarkXiangqiPiece("black", "soldier", 1, "卒", revealed=True)
    g2.board[0][1] = DarkXiangqiPiece("red", "advisor", 6, "仕", revealed=True)
    g2.board[2][0] = DarkXiangqiPiece("red", "advisor", 6, "仕", revealed=True)
    # Human moves (2,0) -> (1,0), trapping Black Soldier at (0,0) with ZERO legal moves!
    res2 = g2.apply_action("human", {"action": "move", "from": [2, 0], "to": [1, 0]})
    assert res2["ok"] is True
    assert g2.finished is True
    assert g2.winner == "human"

    # 3. Flip resets quiet_moves counter
    g3 = DarkXiangqiGame(seed=8)
    _clear_dark_board(g3)
    g3.human_color = "red"
    g3.bot_color = "black"
    g3.turn = "human"
    g3.board[0][0] = DarkXiangqiPiece("red", "chariot", 4, "车", revealed=True)
    g3.board[0][1] = DarkXiangqiPiece("black", "horse", 3, "马", revealed=False)
    g3.quiet_moves = DARK_MAX_QUIET - 1
    res3 = g3.apply_action("human", {"action": "flip", "pos": [0, 1]})
    assert res3["ok"] is True
    assert g3.quiet_moves == 0
    assert g3.finished is False


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_dark_xiangqi_full_simulated_playthroughs(difficulty: str) -> None:
    game = DarkXiangqiGame(difficulty=difficulty, seed=300 + len(difficulty))
    rng = random.Random(77)
    steps = 0
    while not game.finished and steps < 500:
        if game.is_bot_turn():
            ev = game.bot_step()
            assert ev is not None and ev["ok"] is True
        else:
            legal = game.get_legal_moves("human")
            assert legal
            captures = [m for m in legal if m["action"] == "move" and m.get("capture")]
            flips = [m for m in legal if m["action"] == "flip"]
            if captures:
                mv = rng.choice(captures)
            elif flips:
                mv = rng.choice(flips)
            else:
                mv = rng.choice(legal)
            if mv["action"] == "flip":
                res = game.apply_action("human", {"action": "flip", "pos": mv["pos"]})
            else:
                res = game.apply_action(
                    "human", {"action": "move", "from": mv["from"], "to": mv["to"]}
                )
            assert res["ok"] is True
        steps += 1
    assert game.finished is True
    assert game.winner in ("human", "bot", "draw")


# ===========================================================================
# 4. Luzhanqi (军棋 / 陆战棋) Authentic Rules, Zero-Leak & AI Tests
# ===========================================================================


def _clear_luzhanqi_board(game: LuzhanqiGame) -> None:
    for r in range(12):
        for c in range(5):
            game.board[r][c] = None


def test_luzhanqi_formations_roster_and_pre_move_setup() -> None:
    # Verify all 3 preset formations have exact 25 authentic pieces and obey placement rules
    for form_name, layout in HUMAN_FORMATIONS.items():
        assert len(layout) == 25
        counts = Counter(layout.values())
        assert dict(counts) == EXPECTED_PIECE_COUNTS, f"Mismatch in {form_name}"
        for (r, c), ptype in layout.items():
            assert 6 <= r <= 11 and 0 <= c < 5
            assert (r, c) not in ALL_CAMPS
            if ptype == "flag":
                assert (r, c) in HUMAN_HQS
            if ptype == "mine":
                assert r in (10, 11)
            if ptype == "bomb":
                assert r != 6

    game = LuzhanqiGame(mode="dark", formation="balanced", seed=11)
    assert game.mode == "dark"
    assert game._piece_count("human") == 25
    assert game._piece_count("bot") == 25
    # All 10 camps empty at start
    for cr, cc in ALL_CAMPS:
        assert game.board[cr][cc] is None

    # Switch formation before move 1
    res_f = game.apply_action("human", {"action": "select_formation", "formation": "rush"})
    assert res_f["ok"] is True
    assert game.human_formation == "rush"
    assert game.board[11][3].piece_type == "flag"  # rush places flag in right HQ (11,3)

    # Legal swap before move 1: swap two frontline pieces (6,0) and (6,2)
    p_a = game.board[6][0].piece_type
    p_b = game.board[6][2].piece_type
    res_sw = game.apply_action("human", {"action": "swap", "pos1": [6, 0], "pos2": [6, 2]})
    assert res_sw["ok"] is True
    assert game.board[6][0].piece_type == p_b
    assert game.board[6][2].piece_type == p_a

    # Illegal swap: moving Flag out of HQ (11,3) -> (11,2)
    with pytest.raises(ValueError, match="军旗"):
        game.apply_action("human", {"action": "swap", "pos1": [11, 3], "pos2": [11, 2]})

    # Illegal swap: moving Bomb (7,0) onto front row (6,1)
    with pytest.raises(ValueError, match="炸弹"):
        game.apply_action("human", {"action": "swap", "pos1": [7, 0], "pos2": [6, 1]})

    # Illegal swap: moving Mine (10,2) onto row 9 (9,2)
    with pytest.raises(ValueError, match="地雷"):
        game.apply_action("human", {"action": "swap", "pos1": [10, 2], "pos2": [9, 2]})

    # Make move 1 => formation editing locked!
    mv = game.get_legal_moves("human")[0]
    game.apply_action("human", {"from": mv["from"], "to": mv["to"]})
    with pytest.raises(ValueError, match="开局走子后"):
        game.apply_action("human", {"action": "select_formation", "formation": "fortress"})


def test_luzhanqi_strict_zero_leak_dark_vs_open() -> None:
    game = LuzhanqiGame(mode="dark", formation="balanced", seed=12)

    # Human view on human turn: sees own pieces, ZERO leak of bot pieces or bot formation!
    h_snap = game.to_dict("human")
    assert "bot_formation" not in h_snap
    assert h_snap["human_formation"] == "balanced"
    for r in range(6):
        for c in range(5):
            cell = h_snap["board"][r][c]
            if cell is not None:
                assert cell == {
                    "owner": "bot",
                    "revealed": False,
                    "hidden": True,
                    "name_zh": "?",
                }
                for forbidden in ("piece_type", "rank", "immobile"):
                    assert forbidden not in cell

    # Spectator view: ZERO leak of EITHER side, NO legal_moves, NO human_formation!
    s_snap = game.to_dict("spectator")
    assert s_snap["legal_moves"] == []
    assert s_snap["human_formation"] is None
    assert "bot_formation" not in s_snap
    for r in range(12):
        for c in range(5):
            cell = s_snap["board"][r][c]
            if cell is not None:
                assert cell["hidden"] is True
                assert "piece_type" not in cell and "rank" not in cell

    # After Human moves, it's Bot's turn: Human MUST NOT see Bot's legal_moves (prevents mine/sapper leak!)
    mv = next(m for m in game.get_legal_moves("human") if not m["attack"])
    game.apply_action("human", {"from": mv["from"], "to": mv["to"]})
    assert game.turn == "bot"
    h_on_bot_turn = game.to_dict("human")
    assert h_on_bot_turn["legal_moves"] == []
    assert h_on_bot_turn["legal_moves_by_from"] == {}

    # Verify exact HQ & camp sets
    assert len(ALL_CAMPS) == 10
    assert len(ALL_HQS) == 4
    assert len(BOT_HQS) == 2 and len(HUMAN_HQS) == 2

    # Open mode exposes all pieces cleanly
    g_open = LuzhanqiGame(mode="open", seed=12)
    o_snap = g_open.to_dict("human")
    assert o_snap["board"][0][1]["piece_type"] in EXPECTED_PIECE_COUNTS
    assert o_snap["board"][0][1]["hidden"] is False

    # Bot non-combat move in dark mode MUST NOT leak piece rank/type in last_move or events
    bot_ev = game.bot_step()
    assert bot_ev is not None and bot_ev["ok"] is True
    if bot_ev.get("combat") is None:
        after_bot = game.to_dict("human")
        assert "piece" not in after_bot["last_move"]


def test_luzhanqi_mountains_camps_hqs_and_railway_bfs() -> None:
    game = LuzhanqiGame(mode="open", seed=13)
    _clear_luzhanqi_board(game)
    # Place flags so game stays valid
    game.board[0][1] = LuzhanqiPiece("bot", "flag", revealed=True)
    game.board[11][1] = LuzhanqiPiece("human", "flag", revealed=True)
    # Non-flag piece in HQ (11,3) => CANNOT move!
    game.board[11][3] = LuzhanqiPiece("human", "commander", revealed=True)
    # Mountain test: human piece at (6, 1) trying to cross to (5, 1), and (6, 3) to (5, 3)
    game.board[6][1] = LuzhanqiPiece("human", "division", revealed=True)
    game.board[6][3] = LuzhanqiPiece("human", "brigade", revealed=True)
    # Camp safety test: bot piece inside camp (4, 1), human piece at (5, 0) diagonal neighbor of (4, 1)
    game.board[4][1] = LuzhanqiPiece("bot", "platoon", revealed=True)
    game.board[5][0] = LuzhanqiPiece("human", "corps", revealed=True)
    # Railway test: human corps on (6,0) and human sapper on (10,4)
    game.board[10][4] = LuzhanqiPiece("human", "sapper", revealed=True)
    game.board[1][0] = LuzhanqiPiece("bot", "company", revealed=True)
    # Put blocker at (5, 0)? Wait (5,0) has human corps; let's keep right rail col 4 clear + row 5/6 clear for Sapper!

    # HQ piece cannot move
    with pytest.raises(ValueError, match="大本营"):
        game.apply_action("human", {"from": [11, 3], "to": [10, 3]})
    # Flag cannot move
    with pytest.raises(ValueError, match="军旗"):
        game.apply_action("human", {"from": [11, 1], "to": [10, 1]})

    # Mountain blockers at cols 1 & 3
    with pytest.raises(ValueError, match="山界"):
        game.apply_action("human", {"from": [6, 1], "to": [5, 1]})
    with pytest.raises(ValueError, match="山界"):
        game.apply_action("human", {"from": [6, 3], "to": [5, 3]})

    # Camp safety: cannot attack bot piece inside safe camp (4, 1)!
    with pytest.raises(ValueError, match="行营"):
        game.apply_action("human", {"from": [5, 0], "to": [4, 1]})

    # Camp diagonal movement: empty camp (7,1) reachable diagonally from (6, 2)? Put platoon at (6, 2) -> (7, 1) -> (8, 2)
    game.board[6][2] = LuzhanqiPiece("human", "platoon", revealed=True)
    res_camp_in = game.apply_action("human", {"from": [6, 2], "to": [7, 1]})
    assert res_camp_in["ok"] is True
    game.turn = "human"
    res_camp_diag = game.apply_action("human", {"from": [7, 1], "to": [8, 2]})
    assert res_camp_diag["ok"] is True
    game.turn = "human"

    # Normal piece (Corps at (5, 0)) rides STRAIGHT vertical rail to (1, 0) attacking bot company,
    # CANNOT turn corner from (5,0) to (1,1)!
    with pytest.raises(ValueError, match="移动路线不合法"):
        game.apply_action("human", {"from": [5, 0], "to": [1, 1]})

    # Sapper at (10, 4) rides multi-corner railway BFS:
    # (10,4) -> up col 4 to (1,4) -> left along row 1 to (1,0) attacking Bot Company!
    res_sap = game.apply_action("human", {"from": [10, 4], "to": [1, 0]})
    assert res_sap["ok"] is True
    assert res_sap["move"]["via_rail"] is True
    assert res_sap["combat"] == "defender_wins"  # Sapper(1) loses to Company(3), proving rail reach!

    # Verify Sapper blocked when an intermediate rail cell is occupied
    game.turn = "human"
    game.board[10][4] = LuzhanqiPiece("human", "sapper", revealed=True)
    # Block BOTH paths to row 1: put blockers at (3, 4) and (6, 2) and (5, 0)
    game.board[3][4] = LuzhanqiPiece("human", "platoon", revealed=True)
    game.board[6][2] = LuzhanqiPiece("human", "platoon", revealed=True)
    # (5,0) already has human corps => col 0, col 2, col 4 all blocked!
    with pytest.raises(ValueError, match="移动路线不合法"):
        game.apply_action("human", {"from": [10, 4], "to": [1, 4]})

    # Clear (6, 2) center bridge! Now Sapper can turn (10,4)->(6,4)->(6,2)->(5,2)->(5,4)->(4,4) wait (3,4) blocks col 4,
    # so test crossing center bridge (6,2)->(5,2)->(5,1)!
    game.board[6][2] = None
    res_bridge = game.apply_action("human", {"from": [10, 4], "to": [5, 1]})
    assert res_bridge["ok"] is True
    assert res_bridge["move"]["via_rail"] is True
    assert game.board[5][1].piece_type == "sapper"
    # Sapper deduction recorded on turning rail move AND persists across subsequent linear moves!
    assert (5, 1) in game._deduced_human_sappers
    game.turn = "human"
    res_lin = game.apply_action("human", {"from": [5, 1], "to": [5, 2]})
    assert res_lin["ok"] is True
    assert (5, 2) in game._deduced_human_sappers
    assert (5, 1) not in game._deduced_human_sappers


def test_luzhanqi_combat_bomb_mine_commander_flag_reveal_and_win() -> None:
    game = LuzhanqiGame(mode="dark", seed=14)
    _clear_luzhanqi_board(game)

    # Flags hidden in dark mode
    game.board[0][1] = LuzhanqiPiece("bot", "flag", revealed=False)
    game.board[11][1] = LuzhanqiPiece("human", "flag", revealed=False)
    game.flag_revealed = {"human": False, "bot": False}

    # Test Mine vs Non-Sapper, Mine vs Sapper, Bomb vs Mine, Commander death => Flag reveal, Flag capture!
    game.board[1][0] = LuzhanqiPiece("bot", "mine", revealed=False)
    game.board[2][0] = LuzhanqiPiece("human", "corps", revealed=False)
    game.board[1][2] = LuzhanqiPiece("bot", "mine", revealed=False)
    game.board[2][2] = LuzhanqiPiece("human", "sapper", revealed=False)
    game.board[1][4] = LuzhanqiPiece("bot", "mine", revealed=False)
    game.board[2][4] = LuzhanqiPiece("human", "bomb", revealed=False)
    game.board[5][2] = LuzhanqiPiece("bot", "commander", revealed=False)
    game.board[6][2] = LuzhanqiPiece("human", "commander", revealed=False)
    game.board[0][2] = LuzhanqiPiece("human", "platoon", revealed=False)  # Next to bot flag (0,1)!
    game.board[3][0] = LuzhanqiPiece("bot", "platoon", revealed=False)    # Keeps bot mobile after commander KO!

    # 1. Non-sapper (Corps) hits Mine => Corps dies, Mine survives!
    res1 = game.apply_action("human", {"from": [2, 0], "to": [1, 0]})
    assert res1["combat"] == "defender_wins"
    assert game.board[2][0] is None
    assert game.board[1][0] is not None and game.board[1][0].piece_type == "mine"

    # 2. Sapper clears Mine safely and occupies square!
    game.turn = "human"
    res2 = game.apply_action("human", {"from": [2, 2], "to": [1, 2]})
    assert res2["combat"] == "mine_cleared"
    assert game.board[1][2] is not None and game.board[1][2].piece_type == "sapper"

    # 3. Bomb mutually destroys Mine!
    game.turn = "human"
    res3 = game.apply_action("human", {"from": [2, 4], "to": [1, 4]})
    assert res3["combat"] == "mutual_destroy"
    assert game.board[2][4] is None and game.board[1][4] is None

    # 4. Commander vs Commander mutual KO => BOTH flags immediately revealed in dark mode!
    assert game.board[0][1].revealed is False
    assert game.to_dict("human")["board"][0][1]["hidden"] is True
    game.turn = "human"
    res4 = game.apply_action("human", {"from": [6, 2], "to": [5, 2]})
    assert res4["combat"] == "mutual_destroy"
    assert game.flag_revealed["bot"] is True
    assert game.flag_revealed["human"] is True
    assert game.board[0][1].revealed is True
    assert game.to_dict("human")["board"][0][1]["piece_type"] == "flag"

    # Non-flag unrevealed HQ should NOT get inflated Commander/Corps score once true flag is revealed!
    dummy_hq_def = LuzhanqiPiece("human", "platoon", revealed=False)
    bot_cmd = LuzhanqiPiece("bot", "commander", revealed=False)
    assert game._estimate_unknown_human_combat(bot_cmd, 11, 3, dummy_hq_def) < 0.0

    # 5. Capturing Bot's Flag wins immediately!
    game.turn = "human"
    res5 = game.apply_action("human", {"from": [0, 2], "to": [0, 1]})
    assert res5["combat"] == "capture_flag"
    assert game.finished is True
    assert game.winner == "human"


def test_luzhanqi_straight_rail_and_immobilization_win() -> None:
    game = LuzhanqiGame(mode="open", seed=15)
    _clear_luzhanqi_board(game)
    game.board[0][1] = LuzhanqiPiece("bot", "flag", revealed=True)
    game.board[11][1] = LuzhanqiPiece("human", "flag", revealed=True)
    game.board[10][0] = LuzhanqiPiece("human", "division", revealed=True)
    game.board[1][0] = LuzhanqiPiece("bot", "platoon", revealed=True)

    # Blocked straight rail: place friendly piece at (5, 0) => cannot jump over (5, 0) to (1, 0)
    game.board[5][0] = LuzhanqiPiece("human", "company", revealed=True)
    with pytest.raises(ValueError, match="移动路线不合法"):
        game.apply_action("human", {"from": [10, 0], "to": [1, 0]})

    # Remove blocker => Division rides straight vertical rail all the way (10,0)->(1,0) across frontline,
    # eliminates Bot's only movable piece => Human wins by immobilization!
    game.board[5][0] = None
    res = game.apply_action("human", {"from": [10, 0], "to": [1, 0]})
    assert res["ok"] is True
    assert res["move"]["via_rail"] is True
    assert res["combat"] == "attacker_wins"
    assert game.finished is True
    assert game.winner == "human"


@pytest.mark.parametrize(
    ("mode", "difficulty"),
    [
        ("dark", "easy"),
        ("dark", "normal"),
        ("dark", "hard"),
        ("open", "hard"),
    ],
)
def test_luzhanqi_full_simulated_playthroughs(mode: str, difficulty: str) -> None:
    game = LuzhanqiGame(mode=mode, difficulty=difficulty, seed=400 + len(difficulty))
    rng = random.Random(55)
    steps = 0
    while not game.finished and steps < 260:
        if game.is_bot_turn():
            ev = game.bot_step()
            assert ev is not None and ev["ok"] is True
        else:
            legal = game.get_legal_moves("human")
            assert legal
            attacks = [m for m in legal if m["attack"]]
            mv = rng.choice(attacks) if attacks and rng.random() < 0.7 else rng.choice(legal)
            res = game.apply_action("human", {"from": mv["from"], "to": mv["to"]})
            assert res["ok"] is True
        steps += 1
    assert game.finished is True
    assert game.winner in ("human", "bot", "draw")
