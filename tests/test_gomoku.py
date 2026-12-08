from __future__ import annotations

import pytest
from astrbot_plugin_game_companion.gomoku import BLACK, EMPTY, WHITE, GomokuGame
from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.models import GameRoom


def make_room(game: GomokuGame) -> GameRoom:
    room = GameRoom(
        room_id="room-1",
        access_token="access-token",
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )
    room.game = game
    return room


def test_freestyle_five_or_more_wins() -> None:
    game = GomokuGame(human_color=BLACK)
    for column in range(4):
        game.board[7][column] = BLACK
        game.history.append((7, column, BLACK))
    game.turn = BLACK

    game.place(7, 4, BLACK)

    assert game.winner == BLACK
    assert game.finished


def test_move_rejects_wrong_turn_and_occupied_cell() -> None:
    game = GomokuGame(human_color=BLACK)
    with pytest.raises(ValueError, match="轮到"):
        game.place(7, 7, WHITE)

    game.place(7, 7, BLACK)
    with pytest.raises(ValueError, match="有棋子"):
        game.place(7, 7, WHITE)


@pytest.mark.parametrize("difficulty", ["normal", "hard"])
def test_ai_blocks_immediate_human_win(difficulty: str) -> None:
    game = GomokuGame(human_color=BLACK, difficulty=difficulty)
    for column in range(4, 8):
        game.board[8][column] = BLACK
        game.history.append((8, column, BLACK))
    game.turn = WHITE

    row, column = game.choose_bot_move(seed=2, time_limit=0.1)

    assert row == 8
    assert column in {3, 8}


def test_ai_takes_immediate_win_before_blocking() -> None:
    game = GomokuGame(human_color=BLACK, difficulty="normal")
    for column in range(4):
        game.board[6][column] = WHITE
        game.history.append((6, column, WHITE))
        game.board[9][column] = BLACK
        game.history.append((9, column, BLACK))
    game.turn = WHITE

    assert game.choose_bot_move(seed=1) == (6, 4)


def test_undo_round_removes_player_and_following_bot_stone() -> None:
    game = GomokuGame(human_color=BLACK)
    game.place(7, 7, BLACK)
    game.place(7, 8, WHITE)
    game.place(6, 7, BLACK)
    game.place(6, 8, WHITE)

    removed = game.undo_round()

    assert removed == 2
    assert game.board[6][7] == EMPTY
    assert game.board[6][8] == EMPTY
    assert game.turn == BLACK
    assert len(game.history) == 2


def test_snapshot_does_not_expose_mutation_helpers() -> None:
    snapshot = GomokuGame().snapshot()

    assert snapshot["move_count"] == 0
    assert "history" not in snapshot


def test_last_move_threat_finds_two_immediate_winning_points() -> None:
    game = GomokuGame(human_color=BLACK)
    for column in range(4, 8):
        game.board[7][column] = BLACK

    threat = game.move_threat(7, 7, BLACK)

    assert threat.kind == "multiple"
    assert threat.winning_points == ((7, 3), (7, 8))


def test_last_move_threat_distinguishes_one_blockable_point() -> None:
    game = GomokuGame(human_color=BLACK)
    game.board[7][3] = WHITE
    for column in range(4, 8):
        game.board[7][column] = BLACK

    threat = game.move_threat(7, 7, BLACK)

    assert threat.kind == "single"
    assert threat.winning_points == ((7, 8),)


def test_last_move_threat_finds_internal_winning_gap() -> None:
    game = GomokuGame(human_color=BLACK)
    for column in (4, 5, 7, 8):
        game.board[7][column] = BLACK

    threat = game.move_threat(7, 8, BLACK)

    assert threat.kind == "single"
    assert threat.winning_points == ((7, 6),)


def test_last_move_does_not_report_an_unrelated_existing_threat() -> None:
    game = GomokuGame(human_color=BLACK)
    for column in range(4, 8):
        game.board[7][column] = BLACK
    game.board[10][10] = BLACK

    threat = game.move_threat(10, 10, BLACK)

    assert threat.kind == ""
    assert threat.winning_points == ()


def test_gomoku_commentary_names_actor_color_coordinate_and_consequence() -> None:
    game = GomokuGame(human_color=BLACK)
    for column in range(4, 8):
        game.board[7][column] = BLACK
    game.turn = WHITE

    prompt = GameCompanionPlugin._gomoku_commentary_prompt(
        make_room(game),
        {"actor": "human", "row": 7, "column": 7, "color": BLACK},
    )

    assert "触发者是玩家，执黑" in prompt
    assert "对手是Bot，执白" in prompt
    assert "第 8 行第 8 列" in prompt
    assert "玩家有 4 颗棋子" in prompt
    assert "当前轮到 Bot" in prompt
    assert "2 个下一手即可连成五子的空位" in prompt
    assert "Bot下一手无法全部封住" in prompt
    assert all(term not in prompt for term in ("活四", "冲四", "死四"))


def test_gomoku_commentary_explains_single_bot_threat_without_jargon() -> None:
    game = GomokuGame(human_color=BLACK)
    game.board[6][3] = BLACK
    for column in range(4, 8):
        game.board[6][column] = WHITE
    game.turn = BLACK

    prompt = GameCompanionPlugin._gomoku_commentary_prompt(
        make_room(game),
        {"actor": "bot", "row": 6, "column": 7, "color": WHITE},
    )

    assert "触发者是Bot，执白" in prompt
    assert "对手是玩家，执黑" in prompt
    assert "第 7 行第 8 列" in prompt
    assert "1 个下一手即可连成五子的空位" in prompt
    assert "玩家下一手仍可封住" in prompt
    assert "专业棋型名称" in prompt


def test_place_pair_atomic_validates_both_coordinates_before_mutation() -> None:
    game = GomokuGame(human_color=BLACK)

    # Same cell collision -> zero mutation
    with pytest.raises(ValueError, match="不同|同一个|已有"):
        game.place_pair_atomic(7, 7, 7, 7)
    assert game.board[7][7] == EMPTY
    assert game.history == []
    assert game.turn == BLACK

    # Out-of-bounds second stone -> zero mutation
    with pytest.raises(ValueError, match="范围|棋盘"):
        game.place_pair_atomic(7, 7, 15, 7)
    assert game.board[7][7] == EMPTY
    assert game.history == []
    assert game.turn == BLACK

    # Occupied second stone -> zero mutation
    game.board[7][8] = WHITE
    game.history.append((7, 8, WHITE))
    with pytest.raises(ValueError, match="有棋子"):
        game.place_pair_atomic(7, 7, 7, 8)
    assert game.board[7][7] == EMPTY
    assert len(game.history) == 1
    assert game.turn == BLACK

    # Valid dual-stone placement strictly places human_color then bot_color
    clean = GomokuGame(human_color=BLACK)
    placed_second = clean.place_pair_atomic(7, 7, 7, 8)
    assert placed_second is True
    assert clean.board[7][7] == BLACK
    assert clean.board[7][8] == WHITE
    assert clean.history == [(7, 7, BLACK), (7, 8, WHITE)]
    assert clean.turn == BLACK

    # If human's first stone immediately wins, second stone is NOT placed
    win_game = GomokuGame(human_color=BLACK)
    for col in range(4):
        win_game.board[5][col] = BLACK
        win_game.history.append((5, col, BLACK))
    win_game.turn = BLACK
    placed_after_win = win_game.place_pair_atomic(5, 4, 6, 4)
    assert placed_after_win is False
    assert win_game.winner == BLACK
    assert win_game.board[6][4] == EMPTY


def test_assist_bot_move_only_runs_on_bot_turn_with_bot_color() -> None:
    game = GomokuGame(human_color=BLACK)
    with pytest.raises(ValueError, match="轮到"):
        game.assist_bot_move(7, 7)
    assert game.board[7][7] == EMPTY

    game.place(7, 7, BLACK)
    assert game.turn == WHITE
    game.assist_bot_move(7, 8)
    assert game.board[7][8] == WHITE
    assert game.turn == BLACK


@pytest.mark.asyncio
async def test_player_move_gates_playful_drag_and_prevents_turn_spoofing() -> None:
    from astrbot_plugin_game_companion.models import Visitor
    from astrbot_plugin_game_companion.room_manager import RoomManager

    # Default (gomoku_allow_playful_drag=False): rejects drag_pair & drag_assist, allows own drag
    manager = RoomManager()
    assert manager.gomoku_allow_playful_drag is False
    room = await manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="easy",
    )
    visitor = await manager.join(room)
    await manager.claim_and_start(room, visitor.token, "human_black")

    with pytest.raises(PermissionError, match="未开启"):
        await manager.player_move(
            room, visitor.token, row=7, column=7, interaction="drag_pair", pair_row=7, pair_column=8
        )
    assert room.game.board[7][7] == EMPTY

    with pytest.raises(PermissionError, match="未开启"):
        await manager.player_move(
            room, visitor.token, row=7, column=7, interaction="drag_assist"
        )

    # Standard own-stone drag always works and strictly enforces human turn/color
    await manager.player_move(room, visitor.token, row=7, column=7, interaction="drag")
    assert room.game.board[7][7] == BLACK
    assert room.game.history[0] == (7, 7, BLACK)

    # Playful drag enabled: allows atomic pair & bot assist on bot turn, blocks when guest bot seated
    playful_mgr = RoomManager(gomoku_allow_playful_drag=True)
    proom = await playful_mgr.create_room(
        source="private",
        session_id="aiocqhttp:private:10002",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10002",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="easy",
    )
    pvisitor = await playful_mgr.join(proom)
    await playful_mgr.claim_and_start(proom, pvisitor.token, "human_black")

    # Rejects drag_assist during human turn (no turn spoofing!)
    with pytest.raises(ValueError, match="轮到"):
        await playful_mgr.player_move(
            proom, pvisitor.token, row=7, column=7, interaction="drag_assist"
        )
    assert proom.game.board[7][7] == EMPTY

    # Atomic dual-stone pair places strictly (human_color, bot_color) without triggering extra Bot move
    await playful_mgr.player_move(
        proom,
        pvisitor.token,
        row=7,
        column=7,
        interaction="drag_pair",
        pair_row=7,
        pair_column=8,
    )
    assert proom.game.board[7][7] == BLACK
    assert proom.game.board[7][8] == WHITE
    assert len(proom.game.history) == 2

    # Guest bot seated -> playful drag blocked immediately
    proom.visitors["guest-bot-1"] = Visitor(
        token="guest-bot-1", number=2, is_bot_guest=True, display_name="客座"
    )
    with pytest.raises(PermissionError, match="未开启"):
        await playful_mgr.player_move(
            proom,
            pvisitor.token,
            row=6,
            column=6,
            interaction="drag_pair",
            pair_row=6,
            pair_column=7,
        )
    assert proom.game.board[6][6] == EMPTY

    # Commentary interaction cue mentions drag when a threat node occurs
    for col in range(4, 8):
        proom.game.board[10][col] = BLACK
    prompt = GameCompanionPlugin._gomoku_commentary_prompt(
        proom,
        {"actor": "human", "row": 10, "column": 7, "color": BLACK, "interaction": "drag_pair"},
    )
    assert "趣味双子拖入" in prompt
