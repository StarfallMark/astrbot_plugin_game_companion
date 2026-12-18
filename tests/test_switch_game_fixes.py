from __future__ import annotations

import asyncio
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.custom_board import CustomBoardStore
from astrbot_plugin_game_companion.decision_client import NormalizedDecisionAnswer
from astrbot_plugin_game_companion.gomoku import GomokuGame
from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import PlayerStatsStore
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareStore


class _FakeXiangqiEngine:
    def __init__(self, *, available: bool = True) -> None:
        self.available = available
        self.ready = False

    async def ensure_ready(self) -> None:
        if not self.available:
            raise RuntimeError(
                "象棋引擎尚未安装，请在游戏管理台安装 Pikafish，或在插件配置中填写引擎路径"
            )
        self.ready = True

    async def legal_moves(self, _moves: list[str]) -> list[str]:
        return ["h2e2", "b0c2"]

    async def choose_move(self, _moves: list[str], _difficulty: str) -> str:
        return "b0c2"


class _FakeProvider:
    def __init__(self, reply: str = "好的，咱们聊聊天～") -> None:
        self.reply = reply
        self.calls: list[dict[str, str]] = []

    async def text_chat(self, *, prompt: str, system_prompt: str = "", **_kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        return SimpleNamespace(completion_text=self.reply)


class _FakeDecisionClient:
    def __init__(self, value: str = "chat", confidence: float = 0.9) -> None:
        self.value = value
        self.confidence = confidence
        self.calls: list[dict[str, object]] = []

    def is_configured(self) -> bool:
        return True

    async def choose(self, instructions: str, options: dict[str, str], *, state=None):
        self.calls.append(
            {"instructions": instructions, "options": dict(options), "state": state}
        )
        return NormalizedDecisionAnswer(
            kind="choice", value=self.value, confidence=self.confidence
        )


def _make_event(
    *,
    sender_id: str = "10001",
    sender_name: str = "测试玩家",
    group_id: str = "",
    message_str: str = "",
):
    session_id = (
        f"aiocqhttp:group:{group_id}" if group_id else f"aiocqhttp:private:{sender_id}"
    )
    return SimpleNamespace(
        unified_msg_origin=session_id,
        message_str=message_str,
        get_sender_id=lambda: sender_id,
        get_sender_name=lambda: sender_name,
        get_group_id=lambda: group_id,
        get_platform_id=lambda: "aiocqhttp",
        plain_result=lambda text: text,
    )


def _make_plugin(
    tmp_path: Path,
    *,
    xiangqi_available: bool = True,
    provider: _FakeProvider | None = None,
    decision_client: _FakeDecisionClient | None = None,
) -> tuple[GameCompanionPlugin, list[tuple[str, str]]]:
    sent_messages: list[tuple[str, str]] = []

    async def fake_send_message(session_id: str, chain) -> bool:
        text = "".join(str(getattr(c, "text", c)) for c in getattr(chain, "chain", []))
        sent_messages.append((session_id, text))
        return True

    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: provider,
        persona_manager=None,
        conversation_manager=None,
        send_message=fake_send_message,
    )
    plugin.config = {}
    plugin.plugin_root = Path(__file__).resolve().parents[1]
    plugin.data_dir = tmp_path
    plugin.server_enabled = True
    plugin.group_rooms_enabled = True
    plugin.private_rooms_enabled = True
    plugin.allow_non_admin_group_creation = True
    plugin.game_admin_ids = {"99999"}
    plugin.public_base_url = "https://games.example.com"
    plugin.external_base_url = ""
    plugin.access_host = ""
    plugin.server_host = "127.0.0.1"
    plugin.server_port = 6331
    plugin.auto_quick_tunnel = False
    plugin.lite_ui_mode = False
    plugin.commentary_cooldown = 45
    plugin.private_qq_game_context_enabled = True
    plugin.recent_game_result_ttl_seconds = 1800
    plugin.record_shared_experience = False
    plugin.companion_afterglow_enabled = False
    plugin.companion_invites_enabled = False
    plugin.trusted_browser_enabled = False
    plugin.trusted_identity_store = None
    plugin.decision_client = decision_client
    plugin.stats_store = PlayerStatsStore(tmp_path / "player_stats.json")
    plugin.custom_board_store = CustomBoardStore(tmp_path / "custom_boards.json")
    plugin.truth_or_dare_store = TruthOrDareStore(tmp_path / "custom_tod_decks.json")
    plugin._background_tasks = set()
    plugin._companion_round_event_tasks = {}
    plugin._recent_private_game_results = {}
    plugin._settings_lock = asyncio.Lock()
    plugin.quick_tunnel = SimpleNamespace(url="", running=False, ready=False)
    plugin.xiangqi_engine = _FakeXiangqiEngine(available=xiangqi_available)
    plugin.enabled_games = {g: True for g in SUPPORTED_GAMES}
    plugin.manager = RoomManager(
        enabled_games=plugin.enabled_games,
        xiangqi_engine=plugin.xiangqi_engine,  # type: ignore[arg-type]
        event_callback=plugin._on_room_event,
    )
    plugin.room_server = SimpleNamespace(
        running=True,
        port=6331,
        requested_port=6331,
        local_base_url="http://127.0.0.1:6331",
        start=AsyncMock(),
    )
    return plugin, sent_messages


async def _create_finished_gomoku_room(
    plugin: GameCompanionPlugin,
    *,
    qq: str = "10001",
    group_id: str = "",
):
    source = "group" if group_id else "private"
    session_id = f"aiocqhttp:group:{group_id}" if group_id else f"aiocqhttp:private:{qq}"
    room = await plugin.manager.create_room(
        source=source,  # type: ignore[arg-type]
        session_id=session_id,
        platform="aiocqhttp",
        group_id=group_id,
        creator_qq=qq,
        creator_name="测试玩家",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
        bot_name="星璃",
    )
    player = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq=qq,
        display_name="测试玩家",
    )
    await plugin.manager.claim_and_start(room, player.token, "human_black")
    assert isinstance(room.game, GomokuGame)
    room.game.winner = room.game.human_color
    await plugin.manager._finish_game(room)
    assert room.status == "finished"
    return room, player


@pytest.mark.asyncio
async def test_qq_create_room_tool_switches_finished_setup_and_rematch_pending_rooms(
    tmp_path: Path,
) -> None:
    plugin, sent = _make_plugin(tmp_path)
    room, player = await _create_finished_gomoku_room(plugin, qq="10001")
    orig_id, orig_token, orig_player = room.room_id, room.access_token, player.token

    # 1. Finished Gomoku -> QQ says "换成中国象棋"
    ev = _make_event(sender_id="10001", message_str="换成中国象棋")
    raw = await plugin.create_room_tool(ev, game_type="中国象棋", difficulty="hard")
    data = json.loads(raw)
    assert data["ok"] is True
    assert data["room_id"] == orig_id
    assert data["game_type"] == "xiangqi"
    assert data["reused_room"] is True
    assert data["switched_game"] is True
    assert room.access_token == orig_token
    assert room.player_token == orig_player
    assert room.status == "setup"
    assert room.game is None
    assert room.difficulty == "hard"
    assert room.scores["gomoku"].completed == 1
    assert any("已将当前房间切换为中国象棋" in text for _sid, text in sent)

    # 2. Setup Xiangqi -> switch directly to Bomb Defusal
    ev2 = _make_event(sender_id="10001", message_str="换双人拆弹")
    data2 = json.loads(
        await plugin.create_room_tool(ev2, game_type="bomb_defusal", difficulty="normal")
    )
    assert data2["ok"] is True
    assert data2["game_type"] == "bomb_defusal"
    assert data2["switched_game"] is True

    # 3. rematch_pending -> switching cancels stale rematch resolution cleanly
    room.status = "rematch_pending"
    ev3 = _make_event(sender_id="10001", message_str="换成烟花协奏")
    data3 = json.loads(await plugin.create_room_tool(ev3, game_type="hanabi"))
    assert data3["ok"] is True
    assert data3["game_type"] == "hanabi"
    assert room.status == "setup"
    applied = await plugin.manager.resolve_rematch(
        room, accepted=True, message="stale", difficulty="normal"
    )
    assert applied is False
    assert room.game_type == "hanabi"


@pytest.mark.asyncio
async def test_qq_create_room_tool_active_room_abandon_auth_and_missing_pikafish(
    tmp_path: Path,
) -> None:
    plugin, _sent = _make_plugin(tmp_path, xiangqi_available=True)
    room, _player = await _create_finished_gomoku_room(plugin, qq="10001", group_id="888")
    # Put room back into active state
    await plugin.manager.restart_finished_game(room, difficulty="normal")
    assert room.status == "active"

    # 1. Unauthorized group member cannot switch room
    ev_other = _make_event(sender_id="20002", group_id="888", message_str="换成中国象棋")
    err_auth = json.loads(await plugin.create_room_tool(ev_other, game_type="xiangqi"))
    assert err_auth["ok"] is False
    assert "权限" in err_auth["error"] or "切换游戏" in err_auth["error"]
    assert room.game_type == "gomoku"

    # 2. Authorized player on active match without abandon confirmation gets clear prompt
    ev_active = _make_event(sender_id="10001", group_id="888", message_str="想玩中国象棋")
    err_active = json.loads(
        await plugin.create_room_tool(ev_active, game_type="xiangqi")
    )
    assert err_active["ok"] is False
    assert "尚未结束" in err_active["error"]
    assert room.game_type == "gomoku"

    # 3. Explicit abandon wording allows switching active match
    ev_abandon = _make_event(
        sender_id="10001", group_id="888", message_str="不玩五子棋了，放弃换成中国象棋"
    )
    ok_abandon = json.loads(
        await plugin.create_room_tool(ev_abandon, game_type="xiangqi")
    )
    assert ok_abandon["ok"] is True
    assert ok_abandon["switched_game"] is True
    assert room.game_type == "xiangqi"

    # 4. Missing Pikafish engine surfaces clear error instead of silently returning Gomoku
    plugin_no_engine, _ = _make_plugin(tmp_path / "no_pf", xiangqi_available=False)
    room_ne, _ = await _create_finished_gomoku_room(plugin_no_engine, qq="30003")
    ev_ne = _make_event(sender_id="30003", message_str="换成中国象棋")
    res_ne = json.loads(
        await plugin_no_engine.create_room_tool(ev_ne, game_type="xiangqi")
    )
    assert res_ne["ok"] is False
    assert "Pikafish" in res_ne["error"]
    assert room_ne.game_type == "gomoku"


@pytest.mark.asyncio
async def test_qq_game_switch_command_zero_token(tmp_path: Path) -> None:
    plugin, _sent = _make_plugin(tmp_path)

    # No active room
    ev_empty = _make_event(sender_id="10001")
    out_empty = [r async for r in plugin.game_switch_command(ev_empty, "中国象棋")]
    assert "没有活动游戏房间" in out_empty[0]

    room, _player = await _create_finished_gomoku_room(plugin, qq="10001", group_id="900")
    # Unauthorized user rejected
    ev_unauth = _make_event(sender_id="20002", group_id="900")
    out_unauth = [r async for r in plugin.game_switch_command(ev_unauth, "中国象棋")]
    assert "只有当前房间" in out_unauth[0]
    assert room.game_type == "gomoku"

    # Authorized switch on finished room succeeds cleanly
    ev_ok = _make_event(sender_id="10001", group_id="900")
    out_ok = [r async for r in plugin.game_switch_command(ev_ok, "中国象棋")]
    assert "已将当前房间切换为中国象棋" in out_ok[0]
    assert room.access_token in out_ok[0]
    assert room.game_type == "xiangqi"
    assert room.status == "setup"

    # Active round protection + explicit 放弃 override
    await plugin.manager.start_game(room, room.player_token, "human_red")
    assert room.status == "active"
    out_block = [r async for r in plugin.game_switch_command(ev_ok, "烟花协奏")]
    assert "尚未结束" in out_block[0]
    assert room.game_type == "xiangqi"

    out_force = [r async for r in plugin.game_switch_command(ev_ok, "烟花协奏", "放弃")]
    assert "已将当前房间切换为烟花协奏" in out_force[0]
    assert room.game_type == "hanabi"


@pytest.mark.asyncio
async def test_web_chat_switch_parser_phrasings_negation_and_all_25_games(
    tmp_path: Path,
) -> None:
    plugin, _ = _make_plugin(tmp_path)
    room, _ = await _create_finished_gomoku_room(plugin, qq="10001")

    # Everyday natural Chinese + English switch phrases from Gomoku -> Xiangqi
    should_switch_xiangqi = (
        "换成中国象棋",
        "换中国象棋",
        "换象棋",
        "换个中国象棋",
        "换一下中国象棋",
        "换玩象棋",
        "切到中国象棋",
        "切换象棋",
        "改下中国象棋",
        "改玩中国象棋",
        "我想下中国象棋",
        "那我们玩中国象棋吧",
        "接下来下中国象棋",
        "一起玩象棋",
        "试试中国象棋",
        "开一局象棋",
        "来把象棋",
        "下一局玩中国象棋",
        "下一局中国象棋",
        "要不换中国象棋",
        "不如换成中国象棋",
        "换个游戏，中国象棋",
        "中国象棋来一局",
        "换xiangqi",
        "五子棋玩完了，换成中国象棋",
        "不想玩五子棋了，换成中国象棋",
        "不想玩五子棋了换成中国象棋",
        "想玩五子棋，算了换成中国象棋",
    )
    for phrase in should_switch_xiangqi:
        act, opts = plugin._room_chat_action(room, phrase)
        assert (act, opts.get("game_type")) == ("switch_game", "xiangqi"), phrase

    # Reverse multi-game mention when current game appears earlier in alias list!
    room.game_type = "xiangqi"
    assert plugin._room_chat_action(room, "中国象棋玩完了，换成五子棋") == (
        "switch_game",
        {"game_type": "gomoku"},
    )
    room.game_type = "othello"
    assert plugin._room_chat_action(room, "黑白棋玩完了，换成中国象棋") == (
        "switch_game",
        {"game_type": "xiangqi"},
    )

    # Rematch vs Switch disambiguation
    room.game_type = "gomoku"
    assert plugin._room_chat_action(room, "再来一局五子棋") == ("rematch", {})
    assert plugin._room_chat_action(room, "下一局玩中国象棋") == (
        "switch_game",
        {"game_type": "xiangqi"},
    )

    # Negations & casual discussion MUST remain normal chat ("", {})
    must_stay_chat = (
        "不想玩中国象棋",
        "不要换成中国象棋",
        "别换象棋",
        "怎么玩中国象棋？",
        "你喜欢玩五子棋吗？",
        "我不会下中国象棋",
        "刚刚玩五子棋太刺激了",
        "象棋真难啊",
        "换个游戏，玩不存在的奇幻棋",
        "today 玩得很开心",
    )
    for phrase in must_stay_chat:
        assert plugin._room_chat_action(room, phrase) == ("", {}), phrase

    # v0.13.0: 国际象棋 / 国象 now route cleanly to chess (NOT xiangqi!)
    for phrase in ("换个游戏，玩国际象棋", "我想玩国象"):
        assert plugin._room_chat_action(room, phrase) == (
            "switch_game",
            {"game_type": "chess"},
        ), phrase

    # Every single one of all 25 games switches cleanly by Chinese label or key!
    room.game_type = "gomoku"
    for gtype in SUPPORTED_GAMES:
        label = plugin._game_label(gtype)
        act, opts = plugin._room_chat_action(room, f"换成{label}")
        assert act == "switch_game" and opts["game_type"] == gtype, gtype
        act_en, opts_en = plugin._room_chat_action(room, f"换 {gtype}")
        assert act_en == "switch_game" and opts_en["game_type"] == gtype, gtype

    # Homophones & colloquial aliases across all 25 games (incl. 珠玑秒算, 毛冒险棋, 贪婪骰子, 行动代号, 协作扫雷)
    homophone_cases = (
        ("换成珠玑秒算", "mastermind"),
        ("换到珠玑秒算", "mastermind"),
        ("来个珠玑", "mastermind"),
        ("玩毛冒险棋", "custom_board"),
        ("开个diy棋盘", "custom_board"),
        ("换成贪婪骰子", "pig_dice"),
        ("换小猪骰子", "pig_dice"),
        ("转到行动代号", "codenames_duet"),
        ("玩协作扫雷", "coop_minesweeper"),
        ("来一局打boss", "boss_raid"),
        ("换打古龙", "boss_raid"),
        ("换大话筛", "liars_dice"),
        ("换俄罗斯轮盘", "fate_roulette"),
        ("换飞棋", "ludo"),
        ("换说谎酒馆", "liars_bar"),
        ("换抽王八", "old_maid"),
        ("换拆炸弹", "bomb_defusal"),
        ("换心有灵犀", "the_mind"),
        ("换龟汤", "turtle_soup"),
        ("换二十个问题", "twenty_questions"),
        ("换翻转棋", "othello"),
        ("换三子棋", "tictactoe"),
        ("换五子连珠", "gomoku"),
        ("换中象", "xiangqi"),
        ("换我画你猜", "draw_guess"),
        ("换21 点", "blackjack"),
    )
    room.game_type = "hanabi"
    for phrase, expected in homophone_cases:
        act, opts = plugin._room_chat_action(room, phrase)
        assert (act, opts.get("game_type")) == ("switch_game", expected), phrase

    # _game_type() stays 100% synchronized with every alias in _ROOM_CHAT_GAME_ALIASES
    for expected_game, names in GameCompanionPlugin._ROOM_CHAT_GAME_ALIASES:
        for alias in names:
            assert GameCompanionPlugin._game_type(alias) == expected_game, alias
    assert GameCompanionPlugin._game_type("珠玑秒算") == "mastermind"
    assert GameCompanionPlugin._game_type("珠玑 秒算") == "mastermind"
    assert GameCompanionPlugin._game_type("毛冒险棋") == "custom_board"
    assert GameCompanionPlugin._game_type("贪婪骰子") == "pig_dice"
    assert GameCompanionPlugin._game_type("行动代号") == "codenames_duet"
    assert GameCompanionPlugin._game_type("协作扫雷") == "coop_minesweeper"


@pytest.mark.asyncio
async def test_web_chat_decision_fallback_and_http_live_switch_to_xiangqi(
    tmp_path: Path,
) -> None:
    provider = _FakeProvider(reply="嗯嗯，象棋确实很有意思！")
    decision = _FakeDecisionClient(value="switch", confidence=0.88)
    plugin, _ = _make_plugin(tmp_path, provider=provider, decision_client=decision)
    room, player = await _create_finished_gomoku_room(plugin, qq="10001")

    # 1. DecisionClient fallback switches bare suggestion "要不中国象棋？" with 0 Main LLM calls
    res_dc = await plugin.submit_room_chat(
        room, "要不中国象棋？", visitor_token=player.token
    )
    assert res_dc["action"] == "switch_game"
    assert room.game_type == "xiangqi"
    assert room.status == "setup"
    assert len(decision.calls) == 1
    assert len(provider.calls) == 0

    # 2. When DecisionClient says "chat" (or low confidence), stays normal chat
    player.last_chat_at = 0.0
    decision.value = "chat"
    decision.confidence = 0.92
    res_chat = await plugin.submit_room_chat(
        room, "五子棋好像更轻松一点", visitor_token=player.token
    )
    assert res_chat["action"] == "chat"
    assert room.game_type == "xiangqi"

    # 3. Full HTTP E2E: finished Gomoku -> POST /chat "换成中国象棋" -> POST /start -> active Xiangqi
    await plugin.manager.destroy(room.room_id, "test_done")
    room2, player2 = await _create_finished_gomoku_room(plugin, qq="10002")
    server = GameRoomServer(
        plugin,
        plugin.manager,
        host="127.0.0.1",
        port=0,
        web_root=Path(__file__).resolve().parents[1] / "web",
    )
    async with TestClient(TestServer(server._build_app())) as client:
        origin = {"Origin": str(client.make_url("/")).rstrip("/")}
        r_chat = await client.post(
            f"/api/room/{room2.access_token}/chat",
            json={"visitor_token": player2.token, "text": "换成中国象棋"},
            headers=origin,
        )
        assert r_chat.status == 200
        payload = (await r_chat.json())["data"]
        assert payload["action"] == "switch_game"
        assert "开始新一局" in payload["reply"]
        assert payload["room"]["game_type"] == "xiangqi"
        assert payload["room"]["status"] == "setup"
        assert payload["room"]["game"] is None

        r_start = await client.post(
            f"/api/room/{room2.access_token}/start",
            json={"visitor_token": player2.token, "side": "human_red"},
            headers=origin,
        )
        assert r_start.status == 200
        started_room = (await r_start.json())["data"]["room"]
        assert started_room["game_type"] == "xiangqi"
        assert started_room["status"] == "active"
        assert started_room["game"]["kind"] == "xiangqi"


def test_tool_docstring_and_private_context_preserve_contracts_and_lean_budget(
    tmp_path: Path,
) -> None:
    doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(doc) < 860
    assert "全部由用户进入 WebUI 后完成" in doc
    assert "切换游戏" in doc
