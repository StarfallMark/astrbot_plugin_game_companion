from __future__ import annotations

import json
import time

import pytest

from astrbot_plugin_game_companion.chess_game import ChessGame
from astrbot_plugin_game_companion.da_vinci_code import DaVinciCodeGame, DaVinciTile
from astrbot_plugin_game_companion.doudizhu import (
    DoudizhuCard,
    DoudizhuGame,
    analyze_all_patterns,
)
from astrbot_plugin_game_companion.exploding_kittens import (
    EKCard,
    ExplodingKittensGame,
)
from astrbot_plugin_game_companion.game_2048 import (
    FROST_TILE,
    FROST_TTL,
    Game2048,
)
from astrbot_plugin_game_companion.go_game import BLACK, EMPTY, WHITE, GoGame
from astrbot_plugin_game_companion.hive_game import HiveGame
from astrbot_plugin_game_companion.love_letter import LoveLetterCard, LoveLetterGame
from astrbot_plugin_game_companion.mahjong import (
    CODE_TO_IDX,
    IDX_TO_LABEL,
    IDX_TO_SUIT,
    MahjongGame,
    MahjongTile,
)
from astrbot_plugin_game_companion.micro_mystery import (
    MYSTERY_CASES,
    MicroMysteryGame,
)
from astrbot_plugin_game_companion.splendor import (
    SplendorCard,
    SplendorGame,
    SplendorNoble,
)
from astrbot_plugin_game_companion.wavelength import (
    SPECTRUM_CARDS,
    WavelengthGame,
)


def _make_players(
    count: int, *, human_count: int = 1
) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for idx in range(count):
        is_human = idx < human_count
        out.append(
            {
                "seat_id": f"seat_{idx + 1}",
                "visitor_number": (idx + 1) if is_human else None,
                "name": f"玩家{idx + 1}" if is_human else f"星AI{idx + 1}",
                "is_ai": not is_human,
                "persona": "冷静",
            }
        )
    return out


def _mj_tile(code: str, copy: int = 0) -> MahjongTile:
    idx = CODE_TO_IDX[code]
    return MahjongTile(
        id=f"{code}_{copy}",
        code=code,
        label=IDX_TO_LABEL[idx],
        suit=IDX_TO_SUIT[idx],
        index=idx,
    )


def _ddz_card(rank: int, suit: str = "S") -> DoudizhuCard:
    if rank == 16:
        return DoudizhuCard("SJ", 16, "J", "小王")
    if rank == 17:
        return DoudizhuCard("BJ", 17, "J", "大王")
    rlabel = {
        11: "J",
        12: "Q",
        13: "K",
        14: "A",
        15: "2",
    }.get(rank, str(rank))
    sym = {"S": "♠", "H": "♥", "C": "♣", "D": "♦"}[suit]
    return DoudizhuCard(f"{rlabel}{suit}", rank, suit, f"{sym}{rlabel}")  # type: ignore[arg-type]


# ======================================================================
# 1. ChessGame (国际象棋)
# ======================================================================


def test_chess_opening_san_checkmate_and_fast_bot() -> None:
    game = ChessGame(side="human_white", difficulty="normal", seed=42)
    snap0 = game.snapshot()
    assert snap0["game_type"] == "chess"
    assert snap0["human_color"] == "w"
    assert snap0["active_color"] == "w"
    assert snap0["turn"] == "human"
    assert "6,4" in snap0["legal_moves"]  # e2 pawn

    # Illegal move rejected
    with pytest.raises(ValueError):
        game.apply_human_action(
            {"action": "move", "from_row": 6, "from_col": 4, "to_row": 3, "to_col": 4}
        )

    # e2 -> e4 produces SAN "e4"
    res = game.apply_human_action(
        {"action": "move", "from_row": 6, "from_col": 4, "to_row": 4, "to_col": 4}
    )
    assert res["san"] == "e4"
    assert game.turn == "bot"

    # Fast Bot response (< 250ms generous CI ceiling)
    t0 = time.perf_counter()
    bot_res = game.step_bot("hard")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert bot_res is not None and bot_res["ok"] is True
    assert elapsed_ms < 250.0
    assert game.turn == "human"
    assert len(game.history) == 2

    # Fool's Mate (1. f3 e5 2. g4 Qh4#)
    fools = ChessGame(side="human_white", difficulty="normal", seed=1)
    fools.apply_human_action(
        {"action": "move", "from_row": 6, "from_col": 5, "to_row": 5, "to_col": 5}
    )
    # Force bot e7->e5
    fools._commit_move(
        next(m for m in fools._generate_legal_moves("b") if m[0] == 12 and m[1] == 28),
        "bot",
        fools._generate_legal_moves("b"),
    )
    fools.apply_human_action(
        {"action": "move", "from_row": 6, "from_col": 6, "to_row": 4, "to_col": 6}
    )
    # Force bot Qd8->h4# (sq 3 -> sq 39)
    b_legal = fools._generate_legal_moves("b")
    qh4 = next(m for m in b_legal if m[0] == 3 and m[1] == 39)
    mate_res = fools._commit_move(qh4, "bot", b_legal)
    assert mate_res["san"] == "Qh4#"
    assert fools.finished is True
    assert fools.checkmate is True
    assert fools.in_check is True
    assert fools.winner == "bot"
    snap_mate = fools.snapshot()
    assert snap_mate["check_square"] == [7, 4]


def test_chess_castling_en_passant_promotion_and_stalemate() -> None:
    # 1. Kingside & Queenside castling + blocked through attacked square
    g = ChessGame(side="human_white", difficulty="normal", seed=7)
    g._board = [""] * 64
    g._board[60] = "wK"  # e1
    g._board[63] = "wR"  # h1
    g._board[56] = "wR"  # a1
    g._board[4] = "bK"   # e8
    g._king_sq = {"w": 60, "b": 4}
    g._castling = "KQ"
    snap = g.snapshot()
    king_moves = snap["legal_moves"]["7,4"]
    castles = {m["castle"] for m in king_moves if m["castle"]}
    assert castles == {"K", "Q"}

    # Place enemy rook attacking f1 (sq 61) -> blocks kingside castle, keeps queenside
    g._board[5] = "bR"  # f8 attacks f1
    king_moves_blocked = g.snapshot()["legal_moves"]["7,4"]
    castles_blocked = {m["castle"] for m in king_moves_blocked if m["castle"]}
    assert castles_blocked == {"Q"}

    res_castle = g.apply_human_action(
        {"action": "move", "from_row": 7, "from_col": 4, "to_row": 7, "to_col": 2}
    )
    assert res_castle["san"] == "O-O-O"
    assert g._board[58] == "wK" and g._board[59] == "wR" and g._board[56] == ""

    # 2. En passant capture
    ep = ChessGame(side="human_white", difficulty="normal", seed=8)
    ep._board = [""] * 64
    ep._board[60] = "wK"
    ep._board[4] = "bK"
    ep._board[28] = "wP"  # e5 (row 3, col 4)
    ep._board[11] = "bP"  # d7 (row 1, col 3)
    ep._king_sq = {"w": 60, "b": 4}
    ep._castling = ""
    ep.active_color = "b"
    b_legal = ep._generate_legal_moves("b")
    d5 = next(m for m in b_legal if m[0] == 11 and m[1] == 27)  # d7 -> d5
    ep._commit_move(d5, "bot", b_legal)
    assert ep._ep_square == 19  # d6 (row 2, col 3)
    snap_ep = ep.snapshot()
    ep_moves = [m for m in snap_ep["legal_moves"]["3,4"] if m["en_passant"]]
    assert len(ep_moves) == 1 and ep_moves[0]["to"] == [2, 3]
    res_ep = ep.apply_human_action(
        {"action": "move", "from_row": 3, "from_col": 4, "to_row": 2, "to_col": 3}
    )
    assert res_ep["san"] == "exd6"
    assert ep._board[27] == ""  # captured black pawn removed
    assert ep._board[19] == "wP"

    # 3. Pawn promotion (including underpromotion to Knight)
    pr = ChessGame(side="human_white", difficulty="normal", seed=9)
    pr._board = [""] * 64
    pr._board[60] = "wK"
    pr._board[7] = "bK"   # h8
    pr._board[8] = "wP"   # a7 (row 1, col 0)
    pr._king_sq = {"w": 60, "b": 7}
    pr._castling = ""
    res_promo = pr.apply_human_action(
        {
            "action": "move",
            "from_row": 1,
            "from_col": 0,
            "to_row": 0,
            "to_col": 0,
            "promotion": "N",
        }
    )
    assert res_promo["promotion"] == "N"
    assert "=N" in res_promo["san"]
    assert pr._board[0] == "wN"

    # 4. Stalemate detection
    st = ChessGame(side="human_white", difficulty="normal", seed=10)
    st._board = [""] * 64
    st._board[0] = "bK"   # a8
    st._board[18] = "wK"  # c6
    st._board[25] = "wQ"  # b5 -> move to b6 (sq 17) leaves bK not in check with 0 legal moves
    st._king_sq = {"w": 18, "b": 0}
    st._castling = ""
    st.apply_human_action(
        {"action": "move", "from_row": 3, "from_col": 1, "to_row": 2, "to_col": 1}
    )
    assert st.finished is True
    assert st.stalemate is True
    assert st.draw is True
    assert st.winner == "draw"


# ======================================================================
# 2. GoGame (迷你围棋)
# ======================================================================


def test_go_9x9_13x13_capture_suicide_ko_scoring_and_bot() -> None:
    g9 = GoGame(board_size=9, side="human_black", difficulty="normal", seed=42)
    g13 = GoGame(board_size=13, side="human_white", difficulty="hard", seed=42)
    assert g9.size == 9 and g9.komi == 5.5
    assert g13.size == 13 and g13.komi == 6.5

    # Fast Bot move on 13x13 when human plays white (bot is black, moves first)
    t0 = time.perf_counter()
    bot13 = g13.step_bot("hard")
    assert bot13 is not None and bot13["ok"] is True
    assert (time.perf_counter() - t0) * 1000.0 < 250.0

    # Capture + Suicide prevention on 9x9
    g = GoGame(board_size=9, side="human_black", difficulty="normal", seed=3)
    # Surround (0,0) with white stones at (0,1) and (1,0): black at (0,0) is suicide!
    g.board[0][1] = WHITE
    g.board[1][0] = WHITE
    with pytest.raises(ValueError, match="自杀"):
        g.apply_human_action({"action": "place", "row": 0, "col": 0})

    # Setup capture: white stone at (0,0), black at (0,1), black plays (1,0) -> captures (0,0)
    g2 = GoGame(board_size=9, side="human_black", difficulty="normal", seed=4)
    g2.board[0][0] = WHITE
    g2.board[0][1] = BLACK
    cap_res = g2.apply_human_action({"action": "place", "row": 1, "col": 0})
    assert cap_res["captured"] == [[0, 0]]
    assert g2.board[0][0] == EMPTY
    assert g2.captures["black"] == 1

    # Simple Ko rule:
    # Classic Ko shape:
    #   . B W .
    #   B W . W   <- Black plays (1,2) capturing White at (1,1) -> Ko point at (1,1)
    #   . B W .
    ko = GoGame(board_size=9, side="human_black", difficulty="normal", seed=5)
    ko.board[0][1] = BLACK
    ko.board[2][1] = BLACK
    ko.board[1][0] = BLACK
    ko.board[1][2] = BLACK
    ko.board[1][1] = WHITE  # single stone in atari? wait let's put white around (1,2):
    # Clean standard Ko:
    # row 0: (0,1)=B, (0,2)=W
    # row 1: (1,0)=B, (1,1)=W, (1,2)=EMPTY, (1,3)=W
    # row 2: (2,1)=B, (2,2)=W
    ko.board = [[EMPTY] * 9 for _ in range(9)]
    for r, c in ((0, 1), (1, 0), (2, 1)):
        ko.board[r][c] = BLACK
    for r, c in ((0, 2), (1, 1), (1, 3), (2, 2)):
        ko.board[r][c] = WHITE
    # Black plays (1,2) -> captures single White stone at (1,1), leaving Black (1,2) with 1 liberty (1,1)
    res_ko = ko.apply_human_action({"action": "place", "row": 1, "col": 2})
    assert res_ko["captured"] == [[1, 1]]
    assert ko.ko_point == [1, 1]
    assert ko._is_legal_point(1, 1, WHITE) is False

    # Make human white to test apply_human_action Ko rejection directly
    ko.human_color = WHITE
    ko.bot_color = BLACK
    with pytest.raises(ValueError, match="打劫"):
        ko.apply_human_action({"action": "place", "row": 1, "col": 1})

    # Double-pass Chinese area scoring
    sc = GoGame(board_size=9, side="human_black", difficulty="normal", seed=6)
    # Give black enclosed corner territory (3x3 = 9 empty + 7 boundary stones = 16.0)
    # and place one white stone outside at (8,8) so outer empty space is neutral dame
    for r in range(4):
        sc.board[r][3] = BLACK
    for c in range(4):
        sc.board[3][c] = BLACK
    sc.board[8][8] = WHITE
    sc.apply_human_action({"action": "pass"})
    assert sc.consecutive_passes == 1
    assert not sc.finished
    sc._commit_pass("bot")
    assert sc.finished is True
    assert sc.winner == "human"
    terr = sc.compute_territory()
    assert terr["black_score"] == 16.0  # 7 stones + 9 enclosed empty
    assert terr["white_score"] == 6.5   # 1 stone + 5.5 komi


# ======================================================================
# 3. HiveGame (昆虫棋)
# ======================================================================


def test_hive_queen_by_turn4_one_hive_gate_beetle_stack_and_win() -> None:
    g = HiveGame(side="human_white", difficulty="normal", seed=42)
    # Turn 1 human places ant at (0,0)
    g.apply_human_action({"action": "place", "piece_type": "ant", "q": 0, "r": 0})
    # Cannot move before placing Queen (test after bot moves)
    bot1 = g.step_bot("normal")
    assert bot1 is not None

    with pytest.raises(ValueError, match="蜂后"):
        g.apply_human_action(
            {"action": "move", "from_q": 0, "from_r": 0, "to_q": 0, "to_r": -1}
        )

    # Play 2 more non-Queen placements so human_turn_count reaches 3 (4th turn)
    for pt in ("spider", "grasshopper"):
        snap = g.snapshot()
        coord = snap["legal_placements"]["coords"][0]
        g.apply_human_action(
            {"action": "place", "piece_type": pt, "q": coord[0], "r": coord[1]}
        )
        g.step_bot("easy")

    snap4 = g.snapshot()
    assert snap4["human_turn_count"] == 3
    assert snap4["must_place_queen"] is True
    assert snap4["legal_placements"]["piece_types"] == ["queen"]
    c4 = snap4["legal_placements"]["coords"][0]
    with pytest.raises(ValueError, match="蜂后"):
        g.apply_human_action(
            {"action": "place", "piece_type": "ant", "q": c4[0], "r": c4[1]}
        )
    g.apply_human_action(
        {"action": "place", "piece_type": "queen", "q": c4[0], "r": c4[1]}
    )
    assert g.human_reserve["queen"] == 0

    # One-Hive connectivity rule + Sliding Gate + Beetle stacking + 6-surround win
    h = HiveGame(side="human_white", difficulty="normal", seed=99)
    h.human_reserve["queen"] = 0
    h.bot_reserve["queen"] = 0
    # Linear chain: (-1,0) human ant — (0,0) human queen — (1,0) bot queen
    h._stacks = {
        (-1, 0): [{"owner": "human", "type": "ant", "id": "h_a1"}],
        (0, 0): [{"owner": "human", "type": "queen", "id": "h_q1"}],
        (1, 0): [{"owner": "bot", "type": "queen", "id": "b_q1"}],
    }
    h._queen_pos = {"human": (0, 0), "bot": (1, 0)}
    # Middle piece (0,0) is an articulation point -> 0 legal moves (One-Hive rule!)
    assert h._legal_moves_from((0, 0), "human") == []
    # End ant (-1,0) CAN move around perimeter
    assert len(h._legal_moves_from((-1, 0), "human")) > 0

    # Freedom-to-Move sliding gate: surround (0,0) with 5 pieces leaving only (1,0) empty,
    # flanked by (1,-1) and (0,1) -> gate closed, Queen at (0,0) CANNOT slide to (1,0)!
    gate = HiveGame(side="human_white", difficulty="normal", seed=100)
    gate.human_reserve["queen"] = 0
    gate.bot_reserve["queen"] = 0
    gate._stacks = {
        (0, 0): [{"owner": "human", "type": "queen", "id": "hq"}],
        (1, -1): [{"owner": "bot", "type": "ant", "id": "ba1"}],
        (0, -1): [{"owner": "bot", "type": "ant", "id": "ba2"}],
        (-1, 0): [{"owner": "bot", "type": "queen", "id": "bq"}],
        (-1, 1): [{"owner": "bot", "type": "spider", "id": "bs1"}],
        (0, 1): [{"owner": "bot", "type": "spider", "id": "bs2"}],
    }
    gate._queen_pos = {"human": (0, 0), "bot": (-1, 0)}
    assert gate._legal_moves_from((0, 0), "human") == []  # locked behind closed gate!

    # Beetle stacking onto opponent Queen + 6-surround win!
    win_g = HiveGame(side="human_white", difficulty="normal", seed=101)
    win_g.human_reserve["queen"] = 0
    win_g.bot_reserve["queen"] = 0
    win_g._stacks = {
        (0, 0): [{"owner": "bot", "type": "queen", "id": "bq"}],
        (1, 0): [{"owner": "human", "type": "beetle", "id": "hb1"}],
        (1, -1): [{"owner": "human", "type": "ant", "id": "ha1"}],
        (0, -1): [{"owner": "human", "type": "ant", "id": "ha2"}],
        (-1, 0): [{"owner": "human", "type": "spider", "id": "hs1"}],
        (-1, 1): [{"owner": "human", "type": "queen", "id": "hq"}],
        # Ant at (2,-1) connects to (1,-1) so moving Beetle from (1,0) preserves One-Hive!
        (2, -1): [{"owner": "human", "type": "ant", "id": "ha3"}],
    }
    win_g._queen_pos = {"human": (-1, 1), "bot": (0, 0)}
    # Beetle at (1,0) climbs onto bot Queen at (0,0)
    assert (0, 0) in win_g._legal_moves_from((1, 0), "human")
    win_g.apply_human_action(
        {"action": "move", "from_q": 1, "from_r": 0, "to_q": 0, "to_r": 0}
    )
    assert len(win_g._stacks[(0, 0)]) == 2
    assert win_g._stacks[(0, 0)][-1]["type"] == "beetle"

    # Now surround bot Queen on all 6 sides with one final move -> human wins!
    win_g.turn = "human"
    win_g._stacks[(1, 0)] = [{"owner": "human", "type": "spider", "id": "hs2"}]
    # Move ant from (2,-1) to (0,1) to complete 6th neighbor around (0,0)
    win_g.apply_human_action(
        {"action": "move", "from_q": 2, "from_r": -1, "to_q": 0, "to_r": 1}
    )
    assert win_g.finished is True
    assert win_g.winner == "human"
    assert win_g.snapshot()["queen_surrounded"]["bot"] == 6

    # Fast Bot move timing
    t0 = time.perf_counter()
    bg = HiveGame(side="human_black", difficulty="hard", seed=55)
    assert bg.step_bot("hard") is not None
    assert (time.perf_counter() - t0) * 1000.0 < 250.0


# ======================================================================
# 4. Game2048 (星穹2048)
# ======================================================================


def test_2048_duel_solo_frost_meteor_melt_and_fast_bot() -> None:
    # 1. Duel twin opening + >=256 Frost Meteor + melting after 3 moves
    g = Game2048(mode="duel", max_moves=20, difficulty="normal", seed=123)
    assert g.human_board == g.bot_board

    # Craft human board with 128 + 128 in row 0 -> sliding left merges to 256 & drops Frost on bot!
    g.human_board = [
        [128, 128, 0, 0],
        [2, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
    ]
    g.bot_board = [
        [2, 2, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
    ]
    res = g.apply_human_action({"action": "slide", "direction": "left"})
    assert res["score_gain"] == 256
    assert len(res["frost_sent"]) == 1
    assert g.pending_frost_sent == 1
    assert len(g.bot_frost) == 1
    assert g.bot_frost[0]["ttl"] == FROST_TTL == 3
    fr, fc = g.bot_frost[0]["r"], g.bot_frost[0]["c"]
    assert g.bot_board[fr][fc] == FROST_TILE

    # Verify frost blocks merges on a board and melts after exactly 3 human moves!
    g_melt = Game2048(mode="solo", max_moves=0, difficulty="normal", seed=77)
    g_melt.human_board = [
        [4, FROST_TILE, 4, 0],
        [2, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
    ]
    g_melt.human_frost = [{"r": 0, "c": 1, "ttl": 3}]
    # Slide left: the two 4s CANNOT merge across the frost wall at (0,1)!
    r1 = g_melt.apply_human_action({"action": "slide", "direction": "right"})
    assert r1["score_gain"] == 0
    assert g_melt.human_board[0][1] == FROST_TILE
    assert g_melt.human_frost[0]["ttl"] == 2

    # 2nd move -> ttl = 1
    d2 = g_melt.snapshot()["legal_dirs"][0]
    g_melt.apply_human_action({"action": "slide", "direction": d2})
    assert g_melt.human_frost[0]["ttl"] == 1

    # 3rd move -> ttl hits 0 and melts!
    d3 = g_melt.snapshot()["legal_dirs"][0]
    g_melt.apply_human_action({"action": "slide", "direction": d3})
    assert g_melt.human_frost == []
    assert g_melt.human_board[0][1] != FROST_TILE

    # Solo early finish
    g_melt.apply_human_action({"action": "finish"})
    assert g_melt.finished is True

    # Fast Bot AI in Duel mode
    duel = Game2048(mode="duel", max_moves=40, difficulty="hard", seed=99)
    d = duel.snapshot()["legal_dirs"][0]
    duel.apply_human_action({"action": "slide", "direction": d})
    t0 = time.perf_counter()
    bot_res = duel.step_bot("hard")
    assert bot_res is not None and bot_res["ok"] is True
    assert (time.perf_counter() - t0) * 1000.0 < 250.0


# ======================================================================
# 5. DoudizhuGame (斗地主)
# ======================================================================


def test_doudizhu_patterns_bidding_privacy_spring_and_ai_finish() -> None:
    # 1. Verify all major hand patterns
    assert analyze_all_patterns([_ddz_card(5)])[0].hand_type == "single"
    assert analyze_all_patterns([_ddz_card(6, "S"), _ddz_card(6, "H")])[0].hand_type == "pair"
    assert (
        analyze_all_patterns([_ddz_card(7, "S"), _ddz_card(7, "H"), _ddz_card(7, "C")])[0].hand_type
        == "triple"
    )
    assert (
        analyze_all_patterns(
            [_ddz_card(7, "S"), _ddz_card(7, "H"), _ddz_card(7, "C"), _ddz_card(3, "D")]
        )[0].hand_type
        == "triple_one"
    )
    assert (
        analyze_all_patterns(
            [
                _ddz_card(8, "S"),
                _ddz_card(8, "H"),
                _ddz_card(8, "C"),
                _ddz_card(4, "S"),
                _ddz_card(4, "H"),
            ]
        )[0].hand_type
        == "triple_pair"
    )
    assert (
        analyze_all_patterns([_ddz_card(r) for r in (3, 4, 5, 6, 7)])[0].hand_type
        == "straight"
    )
    assert (
        analyze_all_patterns(
            [_ddz_card(r, s) for r in (5, 6, 7) for s in ("S", "H")]
        )[0].hand_type
        == "pair_straight"
    )
    assert (
        analyze_all_patterns(
            [_ddz_card(r, s) for r in (6, 7) for s in ("S", "H", "C")]
        )[0].hand_type
        == "airplane"
    )
    assert (
        analyze_all_patterns(
            [_ddz_card(r, s) for r in (6, 7) for s in ("S", "H", "C")]
            + [_ddz_card(3, "D"), _ddz_card(4, "D")]
        )[0].hand_type
        == "airplane_singles"
    )
    assert (
        analyze_all_patterns(
            [_ddz_card(r, s) for r in (6, 7) for s in ("S", "H", "C")]
            + [_ddz_card(3, "S"), _ddz_card(3, "H"), _ddz_card(4, "S"), _ddz_card(4, "H")]
        )[0].hand_type
        == "airplane_pairs"
    )
    assert (
        analyze_all_patterns(
            [_ddz_card(9, s) for s in ("S", "H", "C", "D")]
            + [_ddz_card(3, "S"), _ddz_card(4, "S")]
        )[0].hand_type
        == "four_two_singles"
    )
    assert (
        analyze_all_patterns(
            [_ddz_card(9, s) for s in ("S", "H", "C", "D")]
            + [_ddz_card(3, "S"), _ddz_card(3, "H"), _ddz_card(4, "S"), _ddz_card(4, "H")]
        )[0].hand_type
        == "four_two_pairs"
    )
    assert (
        analyze_all_patterns([_ddz_card(10, s) for s in ("S", "H", "C", "D")])[0].hand_type
        == "bomb"
    )
    assert analyze_all_patterns([_ddz_card(16), _ddz_card(17)])[0].hand_type == "rocket"

    # 2. Bidding, hidden bottom cards during bidding, strict hand isolation
    g = DoudizhuGame(_make_players(3, human_count=2), seed=42)
    assert g.phase == "bidding"
    s1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    s2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    spec = g.snapshot(viewer_number=None, viewer_is_player=False)

    assert s1["bottom_cards"] == []
    assert s2["bottom_cards"] == []
    assert spec["bottom_cards"] == []
    assert len(s1["my_hand"]) == 17 and len(s2["my_hand"]) == 17
    assert spec["my_hand"] == [] and spec["hint_cards"] == []

    p1_ids = {c["id"] for c in s1["my_hand"]}
    p2_ids = {c["id"] for c in s2["my_hand"]}
    assert p1_ids.isdisjoint(p2_ids)
    s2_json = json.dumps(s2)
    for cid in list(p1_ids)[:5]:
        assert f'"{cid}"' not in s2_json

    # Bid 3 immediately locks landlord & reveals bottom cards!
    first_bidder = g.current_seat_id
    assert first_bidder is not None
    g.apply_seat_action(first_bidder, {"action": "bid", "score": 3})
    assert g.phase == "playing"
    assert g.landlord_seat_id == first_bidder
    s_after = g.snapshot(viewer_number=1, viewer_is_player=True)
    assert len(s_after["bottom_cards"]) == 3
    landlord_seat = next(s for s in g.seats if s.seat_id == first_bidder)
    assert len(landlord_seat.hand) == 20
    assert g.multiplier == 3

    # Hint cards & Spring + Bomb/Rocket multiplier
    spr = DoudizhuGame(_make_players(3, human_count=3), seed=9)
    spr.current_index = 0
    spr.apply_seat_action("seat_1", {"action": "bid", "score": 3})
    # Give seat_1 a bomb + rocket -> plays bomb, farmers pass, plays rocket -> wins with spring!
    spr.seats[0].hand = [
        _ddz_card(17),
        _ddz_card(16),
        _ddz_card(9, "S"),
        _ddz_card(9, "H"),
        _ddz_card(9, "C"),
        _ddz_card(9, "D"),
    ]
    snap_lead = spr.snapshot(viewer_number=1, viewer_is_player=True)
    assert snap_lead["can_pass"] is False
    assert len(snap_lead["hint_cards"]) > 0
    spr.apply_seat_action(
        "seat_1", {"action": "play", "card_ids": ["9S", "9H", "9C", "9D"]}
    )
    assert spr.bomb_count == 1 and spr.multiplier == 6
    spr.apply_seat_action("seat_2", {"action": "pass"})
    spr.apply_seat_action("seat_3", {"action": "pass"})
    spr.apply_seat_action("seat_1", {"action": "play", "card_ids": ["BJ", "SJ"]})
    assert spr.finished is True
    assert spr.spring is True
    assert spr.bomb_count == 2
    assert spr.multiplier == 24  # 3 * 2 (bomb) * 2 (rocket) * 2 (spring)
    assert spr.did_seat_win("seat_1") is True
    assert spr.did_seat_win("seat_2") is False

    # 3. All-AI full match finishes cleanly
    ai_g = DoudizhuGame(_make_players(3, human_count=0), seed=108)
    for _ in range(300):
        if ai_g.finished:
            break
        assert ai_g.step_ai_turn() is not None
    assert ai_g.finished is True


# ======================================================================
# 6. MahjongGame (星穹麻将)
# ======================================================================


def test_mahjong_2p_4p_melds_riichi_tsumo_ron_fans_and_isolation() -> None:
    # 1. 2p 100-tile pool (no souzu) vs 4p 136-tile pool
    m2 = MahjongGame(_make_players(2, human_count=2), seed=42)
    m4 = MahjongGame(_make_players(4, human_count=1), seed=42)
    # 2p: 100 total - 13*2 - 1 drawn - 1 dora indicator = 72
    assert len(m2.wall) + sum(len(s.hand) for s in m2.seats) + 1 == 100
    assert all(t.suit != "s" for t in m2.wall)
    assert len(m4.wall) + sum(len(s.hand) for s in m4.seats) + 1 == 136
    assert [s.wind for s in m4.seats] == ["东", "南", "西", "北"]

    # Strict hand isolation
    s1 = m2.snapshot(viewer_number=1, viewer_is_player=True)
    s2 = m2.snapshot(viewer_number=2, viewer_is_player=True)
    spec = m2.snapshot(viewer_number=None, viewer_is_player=False)
    assert len(s1["my_hand"]) == 14 and len(s2["my_hand"]) == 13
    assert spec["my_hand"] == [] and spec["my_tenpai_waits"] == []
    s1_ids = {t["id"] for t in s1["my_hand"]}
    s2_json = json.dumps(s2)
    for tid in list(s1_ids)[:4]:
        assert f'"{tid}"' not in s2_json

    # 2. Tenpai waits + Riichi + Tsumo + Fan scoring
    rt = MahjongGame(_make_players(2, human_count=2), seed=7)
    # Closed 14-tile hand for seat_1: 2m3m4m 5m6m7m 2p3p4p 6p7p8p 5p + 9m (discard 9m -> tenpai on 5p)
    rt.seats[0].hand = [
        _mj_tile("2m", 0), _mj_tile("3m", 0), _mj_tile("4m", 0),
        _mj_tile("5m", 0), _mj_tile("6m", 0), _mj_tile("7m", 0),
        _mj_tile("2p", 0), _mj_tile("3p", 0), _mj_tile("4p", 0),
        _mj_tile("6p", 0), _mj_tile("7p", 0), _mj_tile("8p", 0),
        _mj_tile("5p", 0), _mj_tile("9m", 0),
    ]
    rt.current_index = 0
    rt.phase = "playing"
    rt.seats[0].riichi = False
    snap_r = rt.snapshot(viewer_number=1, viewer_is_player=True)
    assert any(a["type"] == "riichi" and "9m_0" in a["tiles"] for a in snap_r["available_actions"])

    rt.apply_seat_action("seat_1", {"action": "riichi", "tile_id": "9m_0"})
    assert rt.seats[0].riichi is True
    assert rt.seats[0].score == 24000
    # 2p3p4p5p6p7p8p is a classic 3-sided sanmenchan wait on 2p, 5p, 8p!
    assert rt.snapshot(viewer_number=1, viewer_is_player=True)["my_tenpai_waits"] == [
        "2p",
        "5p",
        "8p",
    ]

    # Seat 2 discards a safe tile (1m), put 5p on top of wall so seat_1 draws 5p & Tsumo wins!
    if rt.phase == "claim":
        rt.apply_seat_action("seat_2", {"action": "pass"})
    rt.wall.append(_mj_tile("5p", 1))
    rt.seats[1].hand.append(_mj_tile("1m", 3))
    rt.apply_seat_action("seat_2", {"action": "discard", "tile_id": "1m_3"})
    if rt.phase == "claim":
        rt.apply_seat_action("seat_1", {"action": "pass"})
    snap_win = rt.snapshot(viewer_number=1, viewer_is_player=True)
    assert any(a["type"] == "tsumo" for a in snap_win["available_actions"])
    rt.apply_seat_action("seat_1", {"action": "tsumo"})
    assert rt.finished is True
    assert rt.did_seat_win("seat_1") is True
    assert rt.winning_hand is not None
    assert rt.winning_hand["total_han"] >= 3  # Riichi + Menzen Tsumo + Tanyao (+ possible Pinfu/Dora)
    assert rt.winning_hand["points"] >= 4000

    # 3. Pon / Chi / Kan & Ron
    pc = MahjongGame(_make_players(2, human_count=2), seed=11)
    pc.phase = "playing"
    pc.current_index = 0
    pc.seats[0].hand = [
        _mj_tile("Z", 0), _mj_tile("1m", 0), _mj_tile("2m", 0), _mj_tile("3m", 0),
        _mj_tile("4m", 0), _mj_tile("5m", 0), _mj_tile("6m", 0), _mj_tile("7m", 0),
        _mj_tile("8m", 0), _mj_tile("9m", 0), _mj_tile("1p", 0), _mj_tile("2p", 0),
        _mj_tile("3p", 0), _mj_tile("5p", 0),
    ]
    pc.seats[1].hand = [
        _mj_tile("Z", 1), _mj_tile("Z", 2), _mj_tile("2m", 1), _mj_tile("3m", 1),
        _mj_tile("4m", 1), _mj_tile("6m", 1), _mj_tile("7m", 1), _mj_tile("8m", 1),
        _mj_tile("2p", 1), _mj_tile("3p", 1), _mj_tile("4p", 1), _mj_tile("7p", 1),
        _mj_tile("8p", 1),
    ]
    # Seat 1 discards Z_0 -> Seat 2 can Pon!
    pc.apply_seat_action("seat_1", {"action": "discard", "tile_id": "Z_0"})
    assert pc.phase == "claim"
    pc_s2 = pc.snapshot(viewer_number=2, viewer_is_player=True)
    assert any(a["type"] == "pon" for a in pc_s2["available_actions"])
    pc.apply_seat_action("seat_2", {"action": "pon"})
    assert len(pc.seats[1].melds) == 1 and pc.seats[1].melds[0].meld_type == "pon"

    # Self-Ankan test
    kan_g = MahjongGame(_make_players(2, human_count=2), seed=12)
    kan_g.phase = "playing"
    kan_g.current_index = 0
    kan_g.seats[0].hand = [
        _mj_tile("E", 0), _mj_tile("E", 1), _mj_tile("E", 2), _mj_tile("E", 3),
        _mj_tile("2m", 0), _mj_tile("3m", 0), _mj_tile("4m", 0), _mj_tile("5m", 0),
        _mj_tile("6m", 0), _mj_tile("7m", 0), _mj_tile("2p", 0), _mj_tile("3p", 0),
        _mj_tile("4p", 0), _mj_tile("5p", 0),
    ]
    kan_g.apply_seat_action("seat_1", {"action": "kan", "code": "E"})
    assert any(m.meld_type == "kan" for m in kan_g.seats[0].melds)

    # Chi & Ron test
    ron_g = MahjongGame(_make_players(2, human_count=2), seed=13)
    ron_g.phase = "playing"
    ron_g.current_index = 0
    ron_g.seats[0].hand = [
        _mj_tile("5p", 0), _mj_tile("1m", 0), _mj_tile("1m", 1), _mj_tile("2m", 0),
        _mj_tile("3m", 0), _mj_tile("4m", 0), _mj_tile("5m", 0), _mj_tile("6m", 0),
        _mj_tile("7m", 0), _mj_tile("8m", 0), _mj_tile("9m", 0), _mj_tile("1p", 0),
        _mj_tile("2p", 0), _mj_tile("3p", 0),
    ]
    # Seat 2 is tenpai on 5p (and holds 4p,6p so can also Chi!)
    ron_g.seats[1].hand = [
        _mj_tile("2m", 1), _mj_tile("3m", 1), _mj_tile("4m", 1),
        _mj_tile("5m", 1), _mj_tile("6m", 1), _mj_tile("7m", 1),
        _mj_tile("2p", 1), _mj_tile("3p", 1), _mj_tile("4p", 1),
        _mj_tile("6p", 1), _mj_tile("7p", 1), _mj_tile("8p", 1),
        _mj_tile("5p", 1),
    ]
    ron_g.apply_seat_action("seat_1", {"action": "discard", "tile_id": "5p_0"})
    assert ron_g.phase == "claim"
    ron_actions = ron_g.snapshot(viewer_number=2, viewer_is_player=True)["available_actions"]
    assert any(a["type"] == "ron" for a in ron_actions)
    assert any(a["type"] == "chi" for a in ron_actions)
    ron_g.apply_seat_action("seat_2", {"action": "ron"})
    assert ron_g.finished is True and ron_g.did_seat_win("seat_2") is True

    # 4. All-AI 2p and 4p matches finish cleanly
    for pcount in (2, 4):
        ai_m = MahjongGame(_make_players(pcount, human_count=0), seed=50 + pcount)
        for _ in range(500):
            if ai_m.finished:
                break
            assert ai_m.step_ai_turn() is not None
        assert ai_m.finished is True


# ======================================================================
# 7. SplendorGame (璀璨宝石)
# ======================================================================


def test_splendor_gems_reserve_discount_discard_noble_final_round_and_privacy() -> None:
    g = SplendorGame(_make_players(2, human_count=2), seed=42)
    # 2p bank starts at 4 per gem color, 5 gold
    assert g.bank["white"] == 4 and g.bank["gold"] == 5

    # Take 3 different gems
    g.apply_seat_action(
        "seat_1", {"action": "take_gems", "gems": {"white": 1, "blue": 1, "green": 1}}
    )
    assert g.seats[0].tokens["white"] == 1 and g.bank["white"] == 3

    # Take 2 of same color rejected when bank < 4!
    with pytest.raises(ValueError, match="不足 4 枚"):
        g.apply_seat_action("seat_2", {"action": "take_gems", "gems": {"white": 2}})
    # Take 2 of same color succeeds when bank == 4
    g.apply_seat_action("seat_2", {"action": "take_gems", "gems": {"red": 2}})
    assert g.seats[1].tokens["red"] == 2 and g.bank["red"] == 2

    # Blind reserve_deck (+1 gold) + strict blind-reserve privacy isolation!
    top_t1_id = g._decks[1][-1].id
    g.apply_seat_action("seat_1", {"action": "reserve_deck", "tier": 1})
    assert g.seats[0].tokens["gold"] == 1
    assert len(g.seats[0].reserved) == 1
    s1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    s2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    spec = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert any(c["id"] == top_t1_id for c in s1["my_reserved"])
    assert top_t1_id not in json.dumps(s2)
    assert top_t1_id not in json.dumps(spec)

    # Max 3 reserved enforced
    g.seats[0].reserved.extend(
        [g.seats[0].reserved[0], g.seats[0].reserved[0]]
    )
    g.current_index = 0
    with pytest.raises(ValueError, match="3"):
        g.apply_seat_action("seat_1", {"action": "reserve_deck", "tier": 2})
    g.seats[0].reserved = g.seats[0].reserved[:1]

    # >10 token discard flow
    g.seats[0].tokens = {"white": 3, "blue": 3, "green": 3, "red": 0, "black": 0, "gold": 0}
    g.bank["red"] = 3
    g.bank["black"] = 3
    g.bank["white"] = 2
    g.apply_seat_action(
        "seat_1", {"action": "take_gems", "gems": {"red": 1, "black": 1, "white": 1}}
    )
    assert g.phase == "discard"
    assert g.snapshot(viewer_number=1, viewer_is_player=True)["must_discard_count"] == 2
    with pytest.raises(ValueError, match="弃置"):
        g.apply_seat_action("seat_1", {"action": "reserve_deck", "tier": 1})
    g.apply_seat_action("seat_1", {"action": "discard_gems", "gems": {"white": 2}})
    assert g.phase == "playing"
    assert g.seats[0].token_total == 10

    # Buy with discount + Noble visit + 15pt final round!
    fin = SplendorGame(_make_players(2, human_count=2), seed=99)
    fin.nobles = [SplendorNoble("n_test", "星辰测试公爵", 3, {"white": 2, "blue": 2})]
    fin.seats[0].bonuses = {"white": 1, "blue": 2, "green": 0, "red": 0, "black": 0}
    fin.seats[0].tokens = {"white": 0, "blue": 1, "green": 0, "red": 0, "black": 0, "gold": 1}
    fin.seats[0].points = 10
    card_win = SplendorCard("t3_win", 3, "white", 3, {"white": 2, "blue": 3})
    # Effective cost after bonuses: white 2-1=1 (paid by 1 gold), blue 3-2=1 (paid by 1 blue)
    fin.tiers[3][0] = card_win
    fin.apply_seat_action("seat_1", {"action": "buy", "card_id": "t3_win"})
    # 10 + 3 (card) + 3 (noble auto-visit!) = 16 >= 15 -> triggers final_round, seat_2 gets equal turn!
    assert fin.seats[0].points == 16
    assert len(fin.seats[0].nobles) == 1
    assert fin.final_round is True
    assert fin.finished is False
    assert fin.current_seat_id == "seat_2"
    fin.apply_seat_action(
        "seat_2", {"action": "take_gems", "gems": {"white": 1, "blue": 1, "green": 1}}
    )
    assert fin.finished is True
    assert fin.did_seat_win("seat_1") is True

    # All-AI match finishes cleanly
    ai_s = SplendorGame(_make_players(3, human_count=0), seed=33)
    for _ in range(300):
        if ai_s.finished:
            break
        assert ai_s.step_ai_turn() is not None
    assert ai_s.finished is True


# ======================================================================
# 8. LoveLetterGame (星穹密信)
# ======================================================================


def test_love_letter_countess_handmaid_priest_isolation_baron_and_match() -> None:
    g = LoveLetterGame(_make_players(3, human_count=3), seed=42, target_tokens=2)

    # 1. Countess (7) mandatory rule with King (6) or Prince (5)
    g.seats[0].hand = [
        LoveLetterCard("c_k", 6, "国王", ""),
        LoveLetterCard("c_cnt", 7, "女伯爵", ""),
    ]
    s1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    assert s1["must_play_countess"] is True
    with pytest.raises(ValueError, match="女伯爵"):
        g.apply_seat_action(
            "seat_1", {"action": "play", "card_value": 6, "target_seat_id": "seat_2"}
        )

    # 2. Priest (2) strict per-viewer my_peek isolation!
    g.seats[0].hand = [
        LoveLetterCard("c_p1", 2, "牧师", ""),
        LoveLetterCard("c_g1", 1, "守卫", ""),
    ]
    g.seats[1].hand = [LoveLetterCard("c_secret_princess", 8, "公主", "")]
    g.seats[2].hand = [LoveLetterCard("c_s3_guard", 1, "守卫", "")]
    g.apply_seat_action(
        "seat_1", {"action": "play", "card_value": 2, "target_seat_id": "seat_2"}
    )
    v1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    v2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    v3 = g.snapshot(viewer_number=3, viewer_is_player=True)
    vspec = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert v1["my_peek"] is not None
    assert v1["my_peek"]["seat_id"] == "seat_2"
    assert v1["my_peek"]["card"]["value"] == 8
    assert v2["my_peek"] is None
    assert v3["my_peek"] is None
    assert vspec["my_peek"] is None
    assert "c_secret_princess" not in json.dumps(v3)
    assert "c_secret_princess" not in json.dumps(vspec)

    # 3. Handmaid (4) protection blocks targeting
    g.seats[1].hand = [
        LoveLetterCard("c_hm", 4, "侍女", ""),
        LoveLetterCard("c_pr", 8, "公主", ""),
    ]
    g.apply_seat_action("seat_2", {"action": "play", "card_value": 4})
    assert g.seats[1].protected is True

    g.seats[2].hand = [
        LoveLetterCard("c_g3", 1, "守卫", ""),
        LoveLetterCard("c_b3", 3, "男爵", ""),
    ]
    with pytest.raises(ValueError, match="侍女保护"):
        g.apply_seat_action(
            "seat_3",
            {
                "action": "play",
                "card_value": 1,
                "target_seat_id": "seat_2",
                "guess_value": 8,
            },
        )

    # 4. Baron (3) comparison eliminates smaller card holder
    g.seats[0].hand = [LoveLetterCard("c_s1_small", 1, "守卫", "")]
    g.seats[2].hand = [
        LoveLetterCard("c_baron", 3, "男爵", ""),
        LoveLetterCard("c_big_king", 6, "国王", ""),
    ]
    g.apply_seat_action(
        "seat_3", {"action": "play", "card_value": 3, "target_seat_id": "seat_1"}
    )
    assert g.seats[0].alive is False
    assert g.seats[2].alive is True

    # 5. Multi-round tokens & match finish via all-AI
    ai_ll = LoveLetterGame(_make_players(3, human_count=0), seed=77, target_tokens=2)
    rounds_seen: set[int] = set()
    for _ in range(300):
        rounds_seen.add(ai_ll.round)
        if ai_ll.finished:
            break
        assert ai_ll.step_ai_turn() is not None
    assert ai_ll.finished is True
    assert len(rounds_seen) >= 2
    assert any(ai_ll.did_seat_win(s.seat_id) for s in ai_ll.seats)


# ======================================================================
# 9. DaVinciCodeGame (达芬奇密码)
# ======================================================================


def test_da_vinci_code_sorting_chain_wrong_reveal_and_privacy() -> None:
    g = DaVinciCodeGame(_make_players(2, human_count=2), seed=42)

    # 1. Verify black < white sorting on equal numbers & ascending order
    g.seats[0].tiles = [
        DaVinciTile("w_05", "white", 5),
        DaVinciTile("b_05", "black", 5),
        DaVinciTile("b_02", "black", 2),
        DaVinciTile("w_09", "white", 9),
    ]
    g.seats[0].sort_tiles()
    assert [(t.color, t.number) for t in g.seats[0].tiles] == [
        ("black", 2),
        ("black", 5),
        ("white", 5),
        ("white", 9),
    ]

    # 2. Strict privacy: opponent hidden numbers ALWAYS None in seats[*].tiles & spectator my_tiles == []
    s1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    s2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    spec = g.snapshot(viewer_number=None, viewer_is_player=False)
    for snap in (s1, s2, spec):
        for seat_v in snap["seats"]:
            for tile_v in seat_v["tiles"]:
                if not tile_v["revealed"]:
                    assert tile_v["number"] is None
    assert len(s1["my_tiles"]) == 4 and all(t["number"] is not None for t in s1["my_tiles"])
    assert spec["my_tiles"] == []

    # 3. Draw -> Guess correct -> continue_or_pass -> pass
    assert g.phase == "draw"
    g.apply_seat_action("seat_1", {"action": "draw", "color": "black"})
    assert g.phase == "guess"
    target_num = g.seats[1].tiles[0].number
    g.apply_seat_action(
        "seat_1",
        {
            "action": "guess",
            "target_seat_id": "seat_2",
            "tile_index": 0,
            "number": target_num,
        },
    )
    assert g.seats[1].tiles[0].revealed is True
    assert g.phase == "continue_or_pass"
    assert g.chain_count == 1
    g.apply_seat_action("seat_1", {"action": "pass"})
    assert g.current_seat_id == "seat_2"

    # 4. Wrong guess reveals newly drawn tile & passes turn
    g.apply_seat_action("seat_2", {"action": "draw", "color": "white"})
    drawn_id = g._drawn_tile_id
    assert drawn_id is not None
    wrong_num = (g.seats[0].tiles[0].number + 1) % 12
    g.apply_seat_action(
        "seat_2",
        {
            "action": "guess",
            "target_seat_id": "seat_1",
            "tile_index": 0,
            "number": wrong_num,
        },
    )
    revealed_drawn = next(t for t in g.seats[1].tiles if t.id == drawn_id)
    assert revealed_drawn.revealed is True
    assert g.current_seat_id == "seat_1"

    # 5. All-AI match finishes cleanly
    ai_dvc = DaVinciCodeGame(_make_players(3, human_count=0), seed=55)
    for _ in range(300):
        if ai_dvc.finished:
            break
        assert ai_dvc.step_ai_turn() is not None
    assert ai_dvc.finished is True


# ======================================================================
# 10. ExplodingKittensGame (超新星炸弹猫)
# ======================================================================


def test_exploding_kittens_bomb_defuse_peek_actions_and_privacy() -> None:
    g = ExplodingKittensGame(_make_players(3, human_count=3), seed=42)
    # Verify live bomb_probability formula
    bombs = sum(1 for c in g.deck if c.card_type == "bomb")
    assert bombs == 2
    assert g.bomb_probability == round(bombs / len(g.deck) * 100.0, 1)

    # 1. See Future top-3 strict caster isolation & clearing on shuffle
    g.seats[0].hand = [
        EKCard("c_sf", "see_future"),
        EKCard("c_shuf", "shuffle"),
        EKCard("c_def", "defuse"),
        EKCard("c_skip", "skip"),
        EKCard("c_atk", "attack"),
        EKCard("c_fav", "favor"),
        EKCard("c_cat1", "cat_nebula"),
        EKCard("c_cat2", "cat_nebula"),
    ]
    g.seats[1].hand = [
        EKCard("s2_nope", "nope"),
        EKCard("s2_cat", "cat_lunar"),
        EKCard("s2_keep", "skip"),
    ]
    g.deck = [
        EKCard("top_bomb", "bomb"),
        EKCard("top_2", "skip"),
        EKCard("top_3", "shuffle"),
        EKCard("top_4", "cat_solar"),
    ]
    g.apply_seat_action("seat_1", {"action": "play", "card_id": "c_sf"})
    v1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    v2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    vspec = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert v1["my_future_peek"] is not None
    assert [c["id"] for c in v1["my_future_peek"]] == ["top_bomb", "top_2", "top_3"]
    assert v2["my_future_peek"] is None
    assert vspec["my_future_peek"] is None
    assert "top_bomb" not in json.dumps(v2)

    # Shuffle clears peek!
    g.apply_seat_action("seat_1", {"action": "play", "card_id": "c_shuf"})
    assert g.snapshot(viewer_number=1, viewer_is_player=True)["my_future_peek"] is None

    # 2. Cat-pair steal
    prev_s2_len = len(g.seats[1].hand)
    g.apply_seat_action(
        "seat_1",
        {
            "action": "play_pair",
            "card_ids": ["c_cat1", "c_cat2"],
            "target_seat_id": "seat_2",
        },
    )
    assert len(g.seats[1].hand) == prev_s2_len - 1

    # 3. Favor + reactive Nope cancellation!
    g.seats[1].hand.append(EKCard("s2_nope2", "nope"))
    g.apply_seat_action(
        "seat_1", {"action": "play", "card_id": "c_fav", "target_seat_id": "seat_2"}
    )
    assert g.phase == "favor_give"
    assert g.pending_favor_from == "seat_2"
    g.apply_seat_action("seat_2", {"action": "play", "card_id": "s2_nope2"})
    assert g.phase == "playing"
    assert g.pending_favor_from is None

    # 4. Bomb + Defuse secret insert position (never leaked in events/summary)
    g.deck.insert(0, EKCard("secret_bomb_x", "bomb"))
    g.apply_seat_action("seat_1", {"action": "draw"})
    assert g.phase == "defuse_insert"
    assert g.seats[0].defuse_used == 1
    g.apply_seat_action("seat_1", {"action": "insert_bomb", "position": 2})
    assert g.phase == "playing"
    assert g.deck[2].id == "secret_bomb_x"
    pub_dump = json.dumps(g.snapshot(viewer_number=2, viewer_is_player=True), ensure_ascii=False)
    assert "secret_bomb_x" not in pub_dump

    # 5. Attack (+2 turns) & Skip
    g.current_index = 0
    g.turns_remaining = 1
    g.apply_seat_action("seat_1", {"action": "play", "card_id": "c_atk"})
    assert g.current_seat_id == "seat_2"
    assert g.turns_remaining == 2
    g.seats[1].hand.append(EKCard("s2_skip_x", "skip"))
    g.apply_seat_action("seat_2", {"action": "play", "card_id": "s2_skip_x"})
    assert g.current_seat_id == "seat_2"
    assert g.turns_remaining == 1

    # 6. All-AI match finishes cleanly
    ai_ek = ExplodingKittensGame(_make_players(4, human_count=0), seed=66)
    for _ in range(400):
        if ai_ek.finished:
            break
        assert ai_ek.step_ai_turn() is not None
    assert ai_ek.finished is True


# ======================================================================
# 11. WavelengthGame (星盘波长)
# ======================================================================


def test_wavelength_64_spectrums_psychic_isolation_scoring_and_inject_clue() -> None:
    assert len(SPECTRUM_CARDS) == 64
    assert len({c.id for c in SPECTRUM_CARDS}) == 64
    for card in SPECTRUM_CARDS:
        assert len(card.bands) == 5 and all(len(b) >= 2 for b in card.bands)

    # Exact 4 / 3 / 2 / 0 scoring thresholds
    assert WavelengthGame.score_distance(0)[0] == 4
    assert WavelengthGame.score_distance(3)[0] == 4
    assert WavelengthGame.score_distance(4)[0] == 3
    assert WavelengthGame.score_distance(7)[0] == 3
    assert WavelengthGame.score_distance(8)[0] == 2
    assert WavelengthGame.score_distance(12)[0] == 2
    assert WavelengthGame.score_distance(13)[0] == 0

    # Strict target_center isolation during clue & dial; revealed on reveal
    g = WavelengthGame(
        _make_players(3, human_count=3), seed=42, target_score=8, max_rounds=4
    )
    assert g.phase == "clue"
    assert g.psychic_seat_id == "seat_1"
    s1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    s2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    spec = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert isinstance(s1["target_center"], int) and 12 <= s1["target_center"] <= 88
    assert s2["target_center"] is None
    assert spec["target_center"] is None

    # build_llm_clue_prompt & inject_clue hook
    prompt = g.build_llm_clue_prompt()
    assert g._current_card.left in prompt["user"]
    assert str(g._target_center) in prompt["user"]
    g.inject_clue("星穹测试词")
    assert g.phase == "dial"
    assert g.clue == "星穹测试词"
    # Non-psychic STILL sees target_center == None during dial!
    assert g.snapshot(viewer_number=2, viewer_is_player=True)["target_center"] is None

    # Psychic cannot dial; guesser locks exact center -> +4 pts & target revealed to everyone!
    with pytest.raises(ValueError, match="灵媒"):
        g.apply_seat_action("seat_1", {"action": "set_dial", "position": 50, "lock": True})
    center = g._target_center
    g.apply_seat_action("seat_2", {"action": "set_dial", "position": center, "lock": True})
    assert g.phase == "reveal"
    assert g.last_round_points == 4
    assert g.total_coop_score == 4
    assert g.snapshot(viewer_number=2, viewer_is_player=True)["target_center"] == center
    assert g.snapshot(viewer_number=None, viewer_is_player=False)["target_center"] == center

    # Next round rotates psychic to seat_2!
    g.apply_seat_action("seat_1", {"action": "next_round"})
    assert g.round == 2
    assert g.psychic_seat_id == "seat_2"
    assert g.snapshot(viewer_number=1, viewer_is_player=True)["target_center"] is None
    assert isinstance(
        g.snapshot(viewer_number=2, viewer_is_player=True)["target_center"], int
    )

    # All-AI match runs to finish cleanly
    ai_wl = WavelengthGame(_make_players(3, human_count=0), seed=19)
    for _ in range(100):
        if ai_wl.finished:
            break
        assert ai_wl.step_ai_turn() is not None
    assert ai_wl.finished is True


# ======================================================================
# 12. MicroMysteryGame (迷你搜证推理)
# ======================================================================


def test_micro_mystery_6_cases_ap_inspect_llm_interrogation_and_spoiler_isolation() -> None:
    assert len(MYSTERY_CASES) == 6
    assert len({c.id for c in MYSTERY_CASES}) == 6
    for case in MYSTERY_CASES:
        assert len(case.suspects) == 4
        assert len(case.evidences) == 6
        assert any(s.id == case.culprit_id for s in case.suspects)

    g = MicroMysteryGame(
        _make_players(2, human_count=2),
        seed=42,
        case_id=MYSTERY_CASES[0].id,
        ap_max=4,
    )
    snap0 = g.snapshot(viewer_number=1, viewer_is_player=True)
    assert snap0["phase"] == "investigate"
    assert snap0["ap_left"] == 4
    # Strict spoiler isolation before inspect / finish
    assert snap0["truth"] is None
    assert all("is_culprit" not in s for s in snap0["suspects"])
    assert all(ev["detail"] is None and ev["inspected"] is False for ev in snap0["evidences"])
    assert all(seat["vote_suspect_id"] is None for seat in snap0["seats"])

    # LLM prompt before inspecting MUST NOT leak uninspected evidence details
    ev0 = g._case.evidences[0]
    ev1 = g._case.evidences[1]
    prompt_before = g.build_llm_interrogation_prompt(g._case.suspects[0].id, "案发时你在哪？")
    assert ev0.detail not in prompt_before["user"]

    # Inspect evidence #1 -> consumes 1 AP, reveals detail, unlocks timeline
    g.apply_seat_action("seat_1", {"action": "inspect", "evidence_id": ev0.id})
    snap1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    assert snap1["ap_left"] == 3
    ev0_view = next(e for e in snap1["evidences"] if e["id"] == ev0.id)
    ev1_view = next(e for e in snap1["evidences"] if e["id"] == ev1.id)
    assert ev0_view["inspected"] is True and ev0_view["detail"] == ev0.detail
    assert ev1_view["inspected"] is False and ev1_view["detail"] is None

    # Deterministic Q&A (preset + keyword) + LLM record helper consume remaining AP -> auto-vote!
    s0 = g._case.suspects[0]
    g.apply_seat_action(
        "seat_1", {"action": "ask", "suspect_id": s0.id, "question": s0.questions[0]}
    )
    assert g.ap_left == 2 and g.phase == "investigate"
    g.apply_seat_action(
        "seat_2", {"action": "ask", "suspect_id": s0.id, "question": s0.questions[1]}
    )
    assert g.ap_left == 1 and g.phase == "investigate"

    g.record_interrogation_answer(
        "seat_2", s0.id, "自由追问：座钟为什么慢了？", "我发誓我没碰过座钟！"
    )
    assert g.ap_left == 0
    assert g.phase == "vote"  # AP exhaustion auto-transitions to vote!

    # Vote isolation: after seat_1 votes, seat_2 & spectator MUST NOT see seat_1's vote!
    culprit_id = g._case.culprit_id
    g.apply_seat_action("seat_1", {"action": "vote", "suspect_id": culprit_id})
    s1_mid = g.snapshot(viewer_number=1, viewer_is_player=True)
    s2_mid = g.snapshot(viewer_number=2, viewer_is_player=True)
    spec_mid = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert s1_mid["my_vote"] == culprit_id
    assert s2_mid["my_vote"] is None
    assert all(seat["vote_suspect_id"] is None for seat in s2_mid["seats"])
    assert all(seat["vote_suspect_id"] is None for seat in spec_mid["seats"])
    assert s2_mid["truth"] is None

    # Seat 2 votes culprit -> finished, truth & votes revealed, detectives win!
    g.apply_seat_action("seat_2", {"action": "vote", "suspect_id": culprit_id})
    assert g.finished is True
    assert g.winner == "detectives"
    assert g.did_seat_win("seat_1") is True
    assert g.did_seat_win("seat_2") is True
    final_snap = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert final_snap["truth"] is not None
    assert final_snap["truth"]["culprit_id"] == culprit_id
    assert any(s.get("is_culprit") is True for s in final_snap["suspects"])
    assert all(seat["vote_suspect_id"] == culprit_id for seat in final_snap["seats"])

    # All-AI matches across ALL 6 cases finish cleanly
    for case in MYSTERY_CASES:
        ai_mm = MicroMysteryGame(
            _make_players(3, human_count=0), seed=10, case_id=case.id
        )
        for _ in range(40):
            if ai_mm.finished:
                break
            assert ai_mm.step_ai_turn() is not None
        assert ai_mm.finished is True


def test_v13_additional_edge_cases_seven_pairs_explosion_favor_and_losses() -> None:
    # 1. Mahjong Seven Pairs (七对子) tenpai & Tsumo fan scoring
    m7 = MahjongGame(_make_players(2, human_count=2), seed=88)
    m7.phase = "playing"
    m7.current_index = 0
    m7.seats[0].hand = [
        _mj_tile("1m", 0), _mj_tile("1m", 1),
        _mj_tile("3m", 0), _mj_tile("3m", 1),
        _mj_tile("5m", 0), _mj_tile("5m", 1),
        _mj_tile("2p", 0), _mj_tile("2p", 1),
        _mj_tile("4p", 0), _mj_tile("4p", 1),
        _mj_tile("7p", 0), _mj_tile("7p", 1),
        _mj_tile("E", 0), _mj_tile("E", 1),
    ]
    m7_snap = m7.snapshot(viewer_number=1, viewer_is_player=True)
    assert any(a["type"] == "tsumo" for a in m7_snap["available_actions"])
    m7.apply_seat_action("seat_1", {"action": "tsumo"})
    assert m7.finished is True and m7.winning_hand is not None
    assert any("七对" in f["name"] for f in m7.winning_hand["fans"])

    # 2. Exploding Kittens: Favor give_favor transfer + Explosion without Defuse -> sole survivor wins!
    ek = ExplodingKittensGame(_make_players(2, human_count=2), seed=77)
    ek.seats[0].hand = [EKCard("f1", "favor")]
    ek.seats[1].hand = [EKCard("s2_gift", "cat_solar"), EKCard("s2_keep", "skip")]
    ek.apply_seat_action(
        "seat_1", {"action": "play", "card_id": "f1", "target_seat_id": "seat_2"}
    )
    assert ek.phase == "favor_give"
    ek.apply_seat_action("seat_2", {"action": "give_favor", "card_id": "s2_gift"})
    assert ek.phase == "playing"
    assert any(c.id == "s2_gift" for c in ek.seats[0].hand)
    assert all(c.id != "s2_gift" for c in ek.seats[1].hand)

    # Seat 1 has no defuse and draws a bomb -> explodes -> Seat 2 sole survivor wins!
    ek.deck.insert(0, EKCard("boom_card", "bomb"))
    ek.apply_seat_action("seat_1", {"action": "draw"})
    assert ek.seats[0].alive is False
    assert ek.finished is True
    assert ek.did_seat_win("seat_2") is True
    assert ek.did_seat_win("seat_1") is False

    # 3. Wavelength: hitting max_rounds without reaching target_score finishes as miss (loss)
    wl = WavelengthGame(
        _make_players(2, human_count=2), seed=21, target_score=15, max_rounds=2
    )
    for _ in range(2):
        p_id = wl.psychic_seat_id
        g_id = "seat_2" if p_id == "seat_1" else "seat_1"
        wl.apply_seat_action(p_id, {"action": "give_clue", "clue": "极端错位"})
        # Guarantee 0 points by dialing far away from target_center
        far_pos = 0 if wl._target_center >= 50 else 100
        wl.apply_seat_action(
            g_id, {"action": "set_dial", "position": far_pos, "lock": True}
        )
        assert wl.last_round_points == 0
        wl.apply_seat_action(p_id, {"action": "next_round"})
    assert wl.finished is True
    assert wl.winner == "miss"
    assert wl.did_seat_win("seat_1") is False

    # 4. Micro Mystery: early start_vote + wrong votes -> culprit escapes!
    mm = MicroMysteryGame(
        _make_players(2, human_count=2), seed=5, case_id=MYSTERY_CASES[1].id
    )
    mm.apply_seat_action("seat_1", {"action": "start_vote"})
    assert mm.phase == "vote"
    innocent_id = next(
        s.id for s in mm._case.suspects if s.id != mm._case.culprit_id
    )
    mm.apply_seat_action("seat_1", {"action": "vote", "suspect_id": innocent_id})
    mm.apply_seat_action("seat_2", {"action": "vote", "suspect_id": innocent_id})
    assert mm.finished is True
    assert mm.winner == "culprit"
    assert mm.did_seat_win("seat_1") is False
