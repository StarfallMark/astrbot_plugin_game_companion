from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import PlayerStatsStore
from astrbot_plugin_game_companion.twenty_questions import (
    TwentyQuestionsConcept,
    TwentyQuestionsGame,
)


class _ScriptedProvider:
    def __init__(self, responses: list[str] | None = None) -> None:
        self.responses = list(responses or [])
        self.calls: list[dict[str, str]] = []

    async def text_chat(self, *, prompt: str, system_prompt: str = "", **_kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        text = self.responses.pop(0) if self.responses else "好的，我们在右侧轻松聊聊天吧！"
        return SimpleNamespace(completion_text=text)


def _make_plugin(
    tmp_path: Path,
    *,
    provider: _ScriptedProvider | None = None,
    context: SimpleNamespace | None = None,
) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = context or SimpleNamespace(
        get_using_provider=lambda _sid: provider,
        persona_manager=None,
        conversation_manager=None,
    )
    plugin.config = {}
    plugin.plugin_root = Path(__file__).resolve().parents[1]
    plugin.data_dir = tmp_path
    plugin.server_enabled = True
    plugin.group_rooms_enabled = True
    plugin.private_rooms_enabled = True
    plugin.allow_non_admin_group_creation = True
    plugin.game_admin_ids = set()
    plugin.public_base_url = "https://example.test"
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
    plugin._settings_lock = asyncio.Lock()
    plugin.room_server = SimpleNamespace(running=True, start=AsyncMock())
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


async def _drain_tasks(plugin: GameCompanionPlugin) -> None:
    if plugin._background_tasks:
        await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)


@pytest.mark.asyncio
async def test_20q_chat_decoupled_anticheat_and_no_duplicate_bubbles(
    tmp_path: Path,
) -> None:
    provider = _ScriptedProvider()
    plugin = _make_plugin(tmp_path, provider=provider)
    server = _make_server(plugin)

    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:60001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="60001",
        creator_name="小星玩家",
        admin_room=False,
        game_type="twenty_questions",
        difficulty="normal",
        bot_name="星璃",
    )
    player = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq="60001",
        display_name="小星玩家",
    )
    await plugin.manager.claim_and_start(room, player.token, "bot_host")
    await _drain_tasks(plugin)
    provider.calls.clear()

    assert isinstance(room.game, TwentyQuestionsGame)
    room.game.concept = TwentyQuestionsConcept(
        answer="雨伞",
        aliases=("晴雨伞", "折叠伞"),
        category="日常物品",
        hints=("出门前看天气会带它", "能撑开遮挡头顶", "有伞骨和伞面"),
        starter_clue="天气变化时最常想起它。",
    )

    async with TestClient(TestServer(server._build_app())) as client:
        # 1. Right-hand /chat asking about rules or fishing for answers/hints MUST stay pure chat!
        provider.responses = [
            "20 问很简单呀，你在左侧提问，我会回答是或否～",
            "哈哈想在聊天区套答案可不行哦，快去左侧正式提问吧！",
            "想要提示的话点左侧的提示按钮哦～",
        ]
        for msg_text in ("这个游戏是怎么玩的？", "我猜是折叠伞！", "给个提示"):
            player.last_chat_at = 0.0
            r_chat = await client.post(
                f"/api/room/{room.access_token}/chat",
                json={"visitor_token": player.token, "text": msg_text},
                headers=_headers(client),
            )
            assert r_chat.status == 200
            chat_data = (await r_chat.json())["data"]
            assert chat_data["action"] == "chat"

        # Zero 20Q turns, zero hints consumed, zero chat messages copied into game.history!
        assert room.game.question_count == 0
        assert room.game.hints_used == 0
        assert room.game.history == []
        assert room.game.finished is False

        # Strict anti-cheat verification on live state and every chat LLM call:
        live_state = "\n".join(plugin._live_game_state(room))
        for secret in ("雨伞", "晴雨伞", "折叠伞", "出门前看天气会带它"):
            assert secret not in live_state

        assert len(provider.calls) == 3
        for idx, call in enumerate(provider.calls):
            assert "雨伞" not in call["system_prompt"]
            assert "晴雨伞" not in call["system_prompt"]
            assert "折叠伞" not in call["system_prompt"]
            assert "出门前看天气会带它" not in call["system_prompt"]
            assert "雨伞" not in call["prompt"]
            assert "晴雨伞" not in call["prompt"]
            assert "出门前看天气会带它" not in call["prompt"]
            if idx == 0:
                assert "折叠伞" not in call["prompt"]
            assert "左侧" in call["system_prompt"]
            assert "绝不泄露未公开谜底或充当裁判" in call["system_prompt"]

        # 2. Left-side /hint & /ask MUST NOT mirror dry judge replies into right-hand chat!
        bot_msgs_before = [m for m in room.messages if m["role"] == "bot"]
        assert all(m["sender_name"] == "星璃" for m in bot_msgs_before)

        r_hint = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/hint",
            json={"visitor_token": player.token},
            headers=_headers(client),
        )
        assert r_hint.status == 200
        assert len([m for m in room.messages if m["role"] == "bot"]) == len(
            bot_msgs_before
        )
        assert len(room.game.revealed_hints) == 1
        assert len(room.game.history) == 1

        provider.calls.clear()
        provider.responses = [
            '{"verdict":"yes","heat":45,"tag":"日常用品","reply":"是的，下雨天常用到哦。"}',
            "哇你太聪明了，一下子就猜出雨伞啦！",
        ]
        r_ask = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/ask",
            json={"visitor_token": player.token, "text": "是日常用品吗？"},
            headers=_headers(client),
        )
        assert r_ask.status == 200
        # Still zero new Bot messages in right-hand chat!
        assert len([m for m in room.messages if m["role"] == "bot"]) == len(
            bot_msgs_before
        )
        assert room.game.question_count == 1

        # 3. Solving on left side emits EXACTLY ONE warm persona message (no duplicate dry judge bubble!)
        r_solve = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/ask",
            json={"visitor_token": player.token, "text": "我猜是折叠伞！"},
            headers=_headers(client),
        )
        assert r_solve.status == 200
        await _drain_tasks(plugin)
        bot_msgs_after = [m for m in room.messages if m["role"] == "bot"]
        assert len(bot_msgs_after) == len(bot_msgs_before) + 1
        assert bot_msgs_after[-1]["content"] == "哇你太聪明了，一下子就猜出雨伞啦！"
        assert bot_msgs_after[-1]["sender_name"] == "星璃"
        # After game finishes, live state can safely include the revealed answer
        assert "雨伞" in "\n".join(plugin._live_game_state(room))

        # 4. In player_host mode: right-hand /chat ("是" / "猜中了") MUST NOT trigger verdicts,
        # and left-side mode switch / verdict MUST NOT mirror Bot questions into right-hand chat!
        provider.calls.clear()
        provider.responses = [
            "聊天区不算判定哦，点左侧按钮告诉我是不是就行～",
            "哈哈别急着在聊天里揭晓，点左侧「猜中啦！」按钮结算！",
            '{"kind":"question","text":"它能放进口袋吗？","heat":35}',
        ]
        r_mode = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/mode",
            json={"visitor_token": player.token, "mode": "player_host"},
            headers=_headers(client),
        )
        assert r_mode.status == 200
        bot_count_mode = len([m for m in room.messages if m["role"] == "bot"])
        assert bot_count_mode == len(bot_msgs_after)  # Opening question stayed on left!

        for casual in ("是", "猜中了"):
            player.last_chat_at = 0.0
            r_c = await client.post(
                f"/api/room/{room.access_token}/chat",
                json={"visitor_token": player.token, "text": casual},
                headers=_headers(client),
            )
            assert r_c.status == 200
            assert (await r_c.json())["data"]["action"] == "chat"

        assert room.game.finished is False
        assert room.game.question_count == 1  # Still just the initial Bot question!

        bot_count_before_verdict = len([m for m in room.messages if m["role"] == "bot"])
        r_verdict = await client.post(
            f"/api/room/{room.access_token}/twenty_questions/verdict",
            json={"visitor_token": player.token, "verdict": "yes"},
            headers=_headers(client),
        )
        assert r_verdict.status == 200
        assert (await r_verdict.json())["data"]["bot_turn"]["text"] == "它能放进口袋吗？"
        assert (
            len([m for m in room.messages if m["role"] == "bot"])
            == bot_count_before_verdict
        )


@pytest.mark.asyncio
async def test_bot_display_name_resolution_priority_and_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1. Priority 1: private_companion active Bot identity wins over persona & config
    fake_pm = SimpleNamespace(
        resolve_selected_persona=AsyncMock(
            return_value=("凌霜", {"name": "凌霜", "prompt": "高冷剑修"}, None, False)
        )
    )
    ctx = SimpleNamespace(
        get_using_provider=lambda _sid: None,
        persona_manager=fake_pm,
        conversation_manager=None,
        get_config=lambda **_kw: {"nickname": "配置昵称"},
        get_platform_inst=lambda _pid: SimpleNamespace(self_nickname="平台昵称"),
    )
    plugin = _make_plugin(tmp_path, context=ctx)
    monkeypatch.setattr(
        plugin,
        "_private_companion_api",
        lambda: SimpleNamespace(
            get_bot_identity=lambda: {"available": True, "name": "星璃"}
        ),
    )

    event = SimpleNamespace(
        unified_msg_origin="aiocqhttp:private:70001",
        get_group_id=lambda: "",
        get_sender_id=lambda: "70001",
        get_sender_name=lambda: "测试玩家",
        get_platform_id=lambda: "aiocqhttp",
    )
    room = await plugin._create_room_from_event(event, "normal", "gomoku")
    assert room.bot_name == "星璃"
    snap = room.public_snapshot()
    assert snap["bot_name"] == "星璃"
    room.add_message("bot", "来下五子棋吧！")
    assert room.messages[-1]["sender_name"] == "星璃"

    # 2. Priority 2: Active AstrBot persona name when private_companion is absent
    monkeypatch.setattr(plugin, "_private_companion_api", lambda: None)
    assert await plugin._resolve_bot_display_name("aiocqhttp:private:70001") == "凌霜"

    # 3. Default / generic / UUID persona IDs are ignored -> falls through to AstrBot config nickname
    for ignored in (
        "default",
        "_chatui_default_",
        "[%None]",
        "550e8400-e29b-41d4-a716-446655440000",
        "Bot",
    ):
        fake_pm.resolve_selected_persona = AsyncMock(
            return_value=(ignored, {"name": ignored, "prompt": ""}, None, False)
        )
        assert (
            await plugin._resolve_bot_display_name("aiocqhttp:private:70001")
            == "配置昵称"
        )

    # 4. Priority 3b: Platform self_nickname when config has no nickname
    ctx.get_config = lambda **_kw: {}
    assert (
        await plugin._resolve_bot_display_name(
            "aiocqhttp:private:70001", platform_id="aiocqhttp"
        )
        == "平台昵称"
    )

    # 5. Priority 4: Clean fallback "Bot" when all sources are empty/absent
    ctx.get_platform_inst = lambda _pid: None
    assert (
        await plugin._resolve_bot_display_name(
            "aiocqhttp:private:70001", platform_id="aiocqhttp"
        )
        == "Bot"
    )
