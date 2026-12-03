from __future__ import annotations

import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.battleship import CELL_SHIP, BattleshipGame
from astrbot_plugin_game_companion.connect4 import RED as C4_RED
from astrbot_plugin_game_companion.connect4 import YELLOW as C4_YELLOW
from astrbot_plugin_game_companion.connect4 import Connect4Game
from astrbot_plugin_game_companion.gomoku import BLACK as G_BLACK
from astrbot_plugin_game_companion.gomoku import WHITE as G_WHITE
from astrbot_plugin_game_companion.gomoku import GomokuGame
from astrbot_plugin_game_companion.liars_dice import LiarsDiceGame
from astrbot_plugin_game_companion.main import GAME_CATALOG, GameCompanionPlugin
from astrbot_plugin_game_companion.mastermind import MastermindGame
from astrbot_plugin_game_companion.othello import (
    BLACK as O_BLACK,
    OthelloGame,
    _initial_board as othello_initial_board,
)
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import PlayerStatsStore
from astrbot_plugin_game_companion.tictactoe import NOUGHT as T_O
from astrbot_plugin_game_companion.tictactoe import X as T_X
from astrbot_plugin_game_companion.tictactoe import TicTacToeGame
from astrbot_plugin_game_companion.twenty_questions import (
    TwentyQuestionsConcept,
    TwentyQuestionsGame,
)
from astrbot_plugin_game_companion.xiangqi import INITIAL_BOARD, XiangqiGame


class _FakeProvider:
    def __init__(self, responses: list[str] | None = None) -> None:
        self.responses = list(responses or [])
        self.calls: list[dict[str, str]] = []

    async def text_chat(self, *, prompt: str, system_prompt: str = "", **_kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        text = self.responses.pop(0) if self.responses else "{}"
        return SimpleNamespace(completion_text=text)


class _MiniXiangqiEngine:
    async def ensure_ready(self) -> None:
        return None

    async def legal_moves(self, moves: list[str]) -> list[str]:
        if len(moves) == 0:
            return ["h2e2"]
        if len(moves) == 1:
            return ["h9g7"]
        return []


def _make_plugin(tmp_path: Path, provider: _FakeProvider | None = None) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: provider,
        persona_manager=None,
        conversation_manager=None,
    )
    plugin.config = {}
    plugin.plugin_root = Path(__file__).resolve().parents[1]
    plugin.data_dir = tmp_path
    plugin.public_base_url = ""
    plugin.external_base_url = ""
    plugin.lite_ui_mode = False
    plugin.commentary_cooldown = 45
    plugin.private_qq_game_context_enabled = True
    plugin.recent_game_result_ttl_seconds = 1800
    plugin.record_shared_experience = False
    plugin.companion_afterglow_enabled = False
    plugin.companion_invites_enabled = False
    plugin.trusted_browser_enabled = False
    plugin.trusted_identity_store = None
    plugin.stats_store = PlayerStatsStore(tmp_path / "player_stats.json")
    plugin._background_tasks = set()
    plugin._companion_round_event_tasks = {}
    plugin._recent_private_game_results = {}
    plugin._settings_lock = __import__("asyncio").Lock()
    plugin.quick_tunnel = SimpleNamespace(url="", running=False, ready=False)
    plugin.xiangqi_engine = SimpleNamespace(
        allow_download=True, auto_download=False, ensure_ready=AsyncMock()
    )
    plugin.enabled_games = {g: True for g in SUPPORTED_GAMES}
    plugin.manager = RoomManager(
        enabled_games=plugin.enabled_games,
        event_callback=plugin._on_room_event,
    )
    return plugin


def _make_server(plugin: GameCompanionPlugin) -> GameRoomServer:
    return GameRoomServer(
        plugin,
        plugin.manager,
        host="127.0.0.1",
        port=0,
        web_root=Path(__file__).resolve().parents[1] / "web",
    )


def _headers(client: TestClient) -> dict[str, str]:
    return {"Origin": str(client.make_url("/")).rstrip("/")}


# ---------------------------------------------------------------------------
# 1. Endgame Replay move_history across all 5 board games
# ---------------------------------------------------------------------------


def test_replay_move_history_gomoku_tictactoe_othello_connect4() -> None:
    # Gomoku: hidden during play, populated on win
    g = GomokuGame(human_color=G_BLACK, difficulty="easy")
    for col in range(4):
        g.place(7, col, G_BLACK)
        g.place(8, col, G_WHITE)
    active_snap = g.snapshot()
    assert active_snap["replay_supported"] is True
    assert active_snap["move_history"] == []
    g.place(7, 4, G_BLACK)
    assert g.finished is True
    done_snap = g.snapshot()
    assert len(done_snap["move_history"]) == 9
    assert done_snap["move_history"][0]["step"] == 1
    assert done_snap["move_history"][0]["actor"] == "human"
    assert done_snap["move_history"][0]["label"] == "黑方 A8"

    # TicTacToe
    t = TicTacToeGame(human_mark=T_X, difficulty="easy")
    t.place(0, 0, T_X)
    t.place(1, 0, T_O)
    assert t.snapshot()["move_history"] == []
    t.place(0, 1, T_X)
    t.place(1, 1, T_O)
    t.place(0, 2, T_X)
    t_snap = t.snapshot()
    assert t_snap["replay_supported"] is True
    assert len(t_snap["move_history"]) == 5
    assert t_snap["move_history"][-1]["label"] == "X方 (1,3)"

    # Othello: replay reconstructs exact final board using recorded flips
    o = OthelloGame(human_color=O_BLACK, difficulty="easy")
    assert o.snapshot()["move_history"] == []
    while not o.finished:
        moves = o.legal_moves()
        r, c = moves[0]
        o.place(r, c, o.turn)
    o_snap = o.snapshot()
    assert o_snap["replay_supported"] is True
    assert len(o_snap["move_history"]) == len(o.history)
    rebuilt = othello_initial_board()
    for step in o_snap["move_history"]:
        rebuilt[step["row"]][step["col"]] = step["color"]
        for fr, fc in step["flips"]:
            rebuilt[fr][fc] = step["color"]
    assert rebuilt == o.board

    # Connect4
    c4 = Connect4Game(human_color=C4_RED, difficulty="easy")
    for col in range(3):
        c4.drop_disc(col, C4_RED)
        c4.drop_disc(col, C4_YELLOW)
    assert c4.snapshot()["move_history"] == []
    c4.drop_disc(3, C4_RED)
    c4_snap = c4.snapshot()
    assert c4_snap["replay_supported"] is True
    assert len(c4_snap["move_history"]) == 7
    assert len(c4_snap["win_line"]) == 4


@pytest.mark.asyncio
async def test_replay_move_history_xiangqi_reconstructs_final_board() -> None:
    engine = _MiniXiangqiEngine()
    xq = await XiangqiGame.create(engine, human_side="red", difficulty="easy")
    await xq.place_human(engine, 7, 7, 7, 4)
    assert xq.snapshot()["move_history"] == []
    await xq._apply(engine, "h9g7")
    assert xq.finished is True
    snap = xq.snapshot()
    assert snap["replay_supported"] is True
    assert len(snap["move_history"]) == 2
    assert snap["move_history"][0]["piece"] == "C"
    assert "炮" in snap["move_history"][0]["label"]
    rebuilt = [list(row) for row in INITIAL_BOARD]
    for step in snap["move_history"]:
        rebuilt[step["to_row"]][step["to_col"]] = rebuilt[step["from_row"]][step["from_col"]]
        rebuilt[step["from_row"]][step["from_col"]] = "."
    assert rebuilt == xq.board()


# ---------------------------------------------------------------------------
# 2. All 5 new games HTTP + privacy + admin_snapshot integration
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_liars_dice_http_flow_and_privacy(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="小明",
        admin_room=False,
        game_type="liars_dice",
        difficulty="normal",
    )
    player = await plugin.manager.join(room)
    spectator = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq="10001",
        display_name="小明",
    )
    # Force deterministic human-first start
    room.player_token = player.token
    room.player_qq = "10001"
    room.player_identity_confirmed = True
    room.game = LiarsDiceGame(difficulty="normal", starting_dice=3, first_actor="human")
    room.status = "active"

    # Privacy during active bidding
    p_snap = room.public_snapshot(player.token)["game"]
    s_snap = room.public_snapshot(spectator.token)["game"]
    assert len(p_snap["human_dice"]) == 3
    assert p_snap["bot_dice"] == []
    assert s_snap["human_dice"] == []
    assert s_snap["bot_dice"] == []
    admin_snap = room.admin_snapshot()
    assert "bot_dice" not in admin_snap["liars_dice_progress"]
    assert "human_dice" not in admin_snap["liars_dice_progress"]
    assert admin_snap["liars_dice_progress"]["human_dice_count"] == 3

    async with TestClient(TestServer(server._build_app())) as client:
        resp = await client.post(
            f"/api/room/{room.access_token}/liars_dice/action",
            json={"visitor_token": player.token, "action": "bid", "quantity": 2, "face": 3},
            headers=_headers(client),
        )
        assert resp.status == 200
        data = (await resp.json())["data"]
        # Bot replied (bid or challenged)
        assert "bot_action" in data
        if data["room"]["game"]["phase"] == "bidding":
            assert data["room"]["game"]["bot_dice"] == []
            resp2 = await client.post(
                f"/api/room/{room.access_token}/liars_dice/action",
                json={"visitor_token": player.token, "action": "challenge"},
                headers=_headers(client),
            )
            assert resp2.status == 200
            d2 = (await resp2.json())["data"]
            assert d2["room"]["game"]["phase"] in {"reveal", "finished"}
            assert len(d2["room"]["game"]["bot_dice"]) > 0


@pytest.mark.asyncio
async def test_battleship_http_flow_and_privacy(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10002",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10002",
        creator_name="船长",
        admin_room=False,
        game_type="battleship",
        difficulty="normal",
    )
    player = await plugin.manager.join(room)
    spectator = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq="10002",
        display_name="船长",
    )
    await plugin.manager.claim_and_start(room, player.token, "")

    assert isinstance(room.game, BattleshipGame)
    assert room.game.phase == "setup"

    async with TestClient(TestServer(server._build_app())) as client:
        r_rand = await client.post(
            f"/api/room/{room.access_token}/battleship/setup",
            json={"visitor_token": player.token, "action": "randomize"},
            headers=_headers(client),
        )
        assert r_rand.status == 200

        r_confirm = await client.post(
            f"/api/room/{room.access_token}/battleship/setup",
            json={"visitor_token": player.token, "action": "confirm"},
            headers=_headers(client),
        )
        assert r_confirm.status == 200
        g_player = (await r_confirm.json())["data"]["room"]["game"]
        assert g_player["phase"] == "playing"
        assert all(
            cell != CELL_SHIP for row in g_player["enemy_board"] for cell in row
        )

        # Spectator never sees human ships either
        g_spec = room.public_snapshot(spectator.token)["game"]
        assert g_spec["human_ships"] == []
        assert all(cell != CELL_SHIP for row in g_spec["human_board"] for cell in row)

        r_fire = await client.post(
            f"/api/room/{room.access_token}/battleship/fire",
            json={"visitor_token": player.token, "row": 0, "col": 0},
            headers=_headers(client),
        )
        assert r_fire.status == 200
        fire_data = (await r_fire.json())["data"]
        assert fire_data["human_shot"]["row"] == 0
        assert fire_data["bot_shot"] is not None
        assert room.admin_snapshot()["battleship_progress"]["shots_fired_human"] == 1


@pytest.mark.asyncio
async def test_connect4_http_stats_and_anonymous_isolation(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:20001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="20001",
        creator_name="阿强",
        admin_room=False,
        game_type="connect4",
        difficulty="easy",
    )
    player = await plugin.manager.join(room)
    anon = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq="20001",
        display_name="阿强",
    )
    await plugin.manager.claim_and_start(room, player.token, "human_red")

    assert isinstance(room.game, Connect4Game)
    # Set up winning 4th disc on column 3
    room.game.drop_disc(0, C4_RED)
    room.game.drop_disc(0, C4_YELLOW)
    room.game.drop_disc(1, C4_RED)
    room.game.drop_disc(1, C4_YELLOW)
    room.game.drop_disc(2, C4_RED)
    room.game.drop_disc(2, C4_YELLOW)

    async with TestClient(TestServer(server._build_app())) as client:
        resp = await client.post(
            f"/api/room/{room.access_token}/connect4/move",
            json={"visitor_token": player.token, "column": 3},
            headers=_headers(client),
        )
        assert resp.status == 200
        body = (await resp.json())["data"]["room"]
        assert body["status"] == "finished"
        assert body["game"]["winner"] == C4_RED
        assert len(body["game"]["move_history"]) == 7
        badge_ids = {b["id"] for b in body["newly_unlocked_badges"]}
        assert {"first_win", "connect4_drop"}.issubset(badge_ids)

        # Anonymous visitor MUST NOT see bound player's badges or profile!
        assert room.public_snapshot(anon.token)["newly_unlocked_badges"] == []
        prof_anon = await client.get(
            f"/api/room/{room.access_token}/profile?visitor_token={anon.token}"
        )
        assert prof_anon.status == 200
        p_anon_data = (await prof_anon.json())["data"]
        assert p_anon_data["bound"] is False
        assert p_anon_data["profile"] is None

        # Bound visitor sees their own career profile WITHOUT raw QQ
        prof_bound = await client.get(
            f"/api/room/{room.access_token}/profile?visitor_token={player.token}"
        )
        assert prof_bound.status == 200
        p_bound_data = (await prof_bound.json())["data"]
        assert p_bound_data["bound"] is True
        assert p_bound_data["profile"]["total_wins"] == 1
        assert "qq" not in p_bound_data["profile"]
        assert "20001" not in json.dumps(p_bound_data)


@pytest.mark.asyncio
async def test_mastermind_http_crack_and_duel_privacy(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:20002",
        platform="aiocqhttp",
        group_id="",
        creator_qq="20002",
        creator_name="密码手",
        admin_room=False,
        game_type="mastermind",
        difficulty="normal",
    )
    player = await plugin.manager.join(room)
    spectator = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq="20002",
        display_name="密码手",
    )
    await plugin.manager.claim_and_start(room, player.token, "crack")
    assert isinstance(room.game, MastermindGame)

    async with TestClient(TestServer(server._build_app())) as client:
        # Switch to duel before guessing
        r_mode = await client.post(
            f"/api/room/{room.access_token}/mastermind/action",
            json={"visitor_token": player.token, "action": "set_mode", "mode": "duel"},
            headers=_headers(client),
        )
        assert r_mode.status == 200
        assert (await r_mode.json())["data"]["room"]["game"]["phase"] == "setup"

        r_sec = await client.post(
            f"/api/room/{room.access_token}/mastermind/action",
            json={
                "visitor_token": player.token,
                "action": "set_secret",
                "code": [0, 1, 2, 3],
            },
            headers=_headers(client),
        )
        assert r_sec.status == 200
        p_game = (await r_sec.json())["data"]["room"]["game"]
        assert p_game["bot_secret"] == []
        assert p_game["human_secret"] == [0, 1, 2, 3]
        assert room.public_snapshot(spectator.token)["game"]["human_secret"] == []

        r_guess = await client.post(
            f"/api/room/{room.access_token}/mastermind/action",
            json={"visitor_token": player.token, "action": "guess", "guess": [5, 5, 4, 4]},
            headers=_headers(client),
        )
        assert r_guess.status == 200
        g_data = (await r_guess.json())["data"]
        assert len(g_data["room"]["game"]["human_guesses"]) == 1
        if not g_data["room"]["game"]["finished"]:
            assert len(g_data["room"]["game"]["bot_guesses"]) == 1
            assert g_data["room"]["game"]["bot_secret"] == []


@pytest.mark.asyncio
async def test_twenty_questions_zero_token_fast_path_and_player_host_verdicts(
    tmp_path: Path,
) -> None:
    provider = _FakeProvider(
        [
            '{"verdict":"yes","heat":45,"tag":"日常用品","reply":"是的，下雨天常用到哦。"}',
            '{"kind":"question","text":"它能在厨房里找到吗？","heat":30}',
        ]
    )
    plugin = _make_plugin(tmp_path, provider=provider)
    server = _make_server(plugin)
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:20003",
        platform="aiocqhttp",
        group_id="",
        creator_qq="20003",
        creator_name="灵犀",
        admin_room=False,
        game_type="twenty_questions",
        difficulty="normal",
    )
    player = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq="20003",
        display_name="灵犀",
    )
    await plugin.manager.claim_and_start(room, player.token, "bot_host")
    # Drain any background opening commentary task before measuring gameplay LLM calls
    if plugin._background_tasks:
        await __import__("asyncio").gather(
            *list(plugin._background_tasks), return_exceptions=True
        )
    provider.calls.clear()
    provider.responses = [
        '{"verdict":"yes","heat":45,"tag":"日常用品","reply":"是的，下雨天常用到哦。"}',
        '{"kind":"question","text":"它能在厨房里找到吗？","heat":30}',
    ]
    assert isinstance(room.game, TwentyQuestionsGame)
    room.game.concept = TwentyQuestionsConcept(
        answer="雨伞",
        aliases=("晴雨伞", "折叠伞"),
        category="日常物品",
        hints=("出门前看天气会带它", "能撑开遮挡头顶", "有伞骨和伞面"),
        starter_clue="天气变化时最常想起它。",
    )
    assert room.public_snapshot(player.token)["game"]["answer"] == ""

    async with TestClient(TestServer(server._build_app())) as client:
        # 1) Progressive hint = 0 LLM tokens
        r_hint = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/hint",
            json={"visitor_token": player.token},
            headers=_headers(client),
        )
        assert r_hint.status == 200
        assert len(provider.calls) == 0

        # 2) Regular question = 1 compact LLM judge call (0 intent-refiner calls!)
        r_ask = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/ask",
            json={"visitor_token": player.token, "text": "是日常用品吗？"},
            headers=_headers(client),
        )
        assert r_ask.status == 200
        assert len(provider.calls) == 1
        assert (await r_ask.json())["data"]["room"]["game"]["answer"] == ""

        # 3) Exact answer fast-path = 0 additional LLM tokens!
        r_solve = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/ask",
            json={"visitor_token": player.token, "text": "我猜是折叠伞！"},
            headers=_headers(client),
        )
        assert r_solve.status == 200
        s_data = (await r_solve.json())["data"]
        assert s_data["fast_path"] is True
        assert s_data["solved"] is True
        assert s_data["room"]["game"]["answer"] == "雨伞"
        # Drain endgame commentary and verify judge calls stayed at exactly 1
        if plugin._background_tasks:
            await __import__("asyncio").gather(
                *list(plugin._background_tasks), return_exceptions=True
            )
        judge_calls = [c for c in provider.calls if "隐藏裁判" in c["system_prompt"]]
        assert len(judge_calls) == 1
        assert any(
            b["id"] == "telepathy_20q"
            for b in s_data["room"]["newly_unlocked_badges"]
        )

        # 4) Switch to player_host: opens with 0-token question; verdict triggers 1 reverse call
        provider.calls.clear()
        provider.responses = [
            '{"kind":"question","text":"它能在厨房里找到吗？","heat":30}',
        ]
        r_mode = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/mode",
            json={"visitor_token": player.token, "mode": "player_host"},
            headers=_headers(client),
        )
        assert r_mode.status == 200
        m_game = (await r_mode.json())["data"]["room"]["game"]
        assert m_game["mode"] == "player_host"
        assert m_game["question_count"] == 1
        assert len(provider.calls) == 0  # 0 LLM tokens to open player_host!

        r_verdict = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/verdict",
            json={"visitor_token": player.token, "verdict": "yes"},
            headers=_headers(client),
        )
        assert r_verdict.status == 200
        v_data = (await r_verdict.json())["data"]
        assert v_data["bot_turn"]["text"] == "它能在厨房里找到吗？"
        assert len(provider.calls) == 1

        # 5) Tap "correct" -> finishes immediately with 0 reverse/judge calls!
        r_done = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/verdict",
            json={"visitor_token": player.token, "verdict": "correct"},
            headers=_headers(client),
        )
        assert r_done.status == 200
        assert (await r_done.json())["data"]["finished"] is True
        reverse_calls = [c for c in provider.calls if "玩家想词" in c["system_prompt"]]
        assert len(reverse_calls) == 1


# ---------------------------------------------------------------------------
# 3. Tool schema compactness, aliases, CSP, and /game 战绩
# ---------------------------------------------------------------------------


def test_v4_registry_aliases_tool_compactness_and_csp(tmp_path: Path) -> None:
    assert len(SUPPORTED_GAMES) >= 13
    assert len(GAME_CATALOG) >= 13
    assert GameCompanionPlugin._game_type("大话骰") == "liars_dice"
    assert GameCompanionPlugin._game_type("海战棋") == "battleship"
    assert GameCompanionPlugin._game_type("四子棋") == "connect4"
    assert GameCompanionPlugin._game_type("珠玑妙算") == "mastermind"
    assert GameCompanionPlugin._game_type("20问") == "twenty_questions"

    # Room chat action must not misroute "大话骰" into pig_dice ("骰子")
    plugin = _make_plugin(tmp_path)
    room = SimpleNamespace(game_type="gomoku", game=None, status="active")
    action, opts = plugin._room_chat_action(room, "想玩大话骰")
    assert action == "switch_game"
    assert opts["game_type"] == "liars_dice"

    # QQ tool docstring remains ultra-compact despite 25 games
    doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(doc) < 720
    assert "twenty_questions" in doc and "liars_dice" in doc

    # Server assets & CSP
    assert {"games_v4.js", "features_v4.js", "v4.css"}.issubset(
        GameRoomServer.ASSETS
    )
    csp = GameRoomServer._headers("text/html; charset=utf-8")[
        "Content-Security-Policy"
    ]
    assert "script-src 'self'" in csp
    assert "style-src 'self'" in csp
    assert "img-src 'self' data: blob:" in csp

    # /game 战绩 formatter works cleanly
    plugin.stats_store.record_match("30001", "星河", "gomoku", "win")
    summary = plugin.stats_store.format_qq_summary("30001", display_name="星河")
    assert "星河" in summary and "五子棋" in summary and "30001" not in summary
