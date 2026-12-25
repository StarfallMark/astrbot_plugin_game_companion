from __future__ import annotations

import asyncio
import base64
import io
import json
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from PIL import Image, ImageDraw

from astrbot.core.star.register.star_handler import llm_tools
from astrbot_plugin_game_companion.blackjack import BlackjackCard, BlackjackGame
from astrbot_plugin_game_companion.draw_guess import DrawGuessGame, DrawWord
from astrbot_plugin_game_companion.gomoku import GomokuGame
from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.models import GameRoom, Visitor
from astrbot_plugin_game_companion.othello import OthelloGame
from astrbot_plugin_game_companion.pig_dice import PigDiceGame
from astrbot_plugin_game_companion.room_manager import RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.turtle_soup import (
    SoupEntry,
    SoupPuzzle,
    TurtleSoupGame,
    puzzle_from_mapping,
)
from astrbot_plugin_game_companion.turtle_soup_ai import (
    answer_judge_prompt,
    public_judge_history,
    question_judge_prompt,
    reverse_public_history,
    reverse_turn_prompt,
)


def make_puzzle() -> SoupPuzzle:
    return puzzle_from_mapping(
        {
            "title": "秘密温室",
            "surface": "一个人每天在同一时间打开一扇不上锁的门，却从不走进去。为什么？",
            "solution": "那是一间温室的通风门，他每天按时开门是为了给里面的植物换气，真正供人出入的入口在温室另一侧。",
            "key_facts": ["门用于通风", "房间是温室", "真正入口在另一侧"],
            "acceptable_variants": ["种植房通风口也算对"],
            "hints": ["门不只用来通行", "与室内空气有关", "里面种满植物"],
            "theme": "植物照料",
            "trick": "把通风门当成入口",
        },
        content_level="all_ages",
    )


def make_room(
    *,
    game_type: str = "gomoku",
    source: str = "private",
    room_id: str = "room-opt",
) -> GameRoom:
    return GameRoom(
        room_id=room_id,
        access_token="access-token-opt",
        source=source,  # type: ignore[arg-type]
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="小明",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
    )


def test_only_create_room_tool_is_registered_without_dead_stubs() -> None:
    registered = {
        tool.name: tool
        for tool in llm_tools.func_list
        if tool.name.startswith("game_companion_")
    }

    assert set(registered) == {
        "game_companion_create_room",
        "game_companion_join_remote",
        "game_companion_recall_match",
        "game_companion_surprise_box",
        "game_companion_chat_game",
    }
    props = registered["game_companion_create_room"].parameters.get("properties", {})
    assert set(props) == {"game_type", "difficulty", "turtle_soup_mode", "admin_room"}
    assert "confirm_abandon" not in props
    join_props = registered["game_companion_join_remote"].parameters.get(
        "properties", {}
    )
    assert set(join_props) == {"room_url", "invite_code"}
    recall_props = registered["game_companion_recall_match"].parameters.get(
        "properties", {}
    )
    assert set(recall_props) == {"query", "limit"}
    box_props = registered["game_companion_surprise_box"].parameters.get(
        "properties", {}
    )
    assert set(box_props) == {"action", "recipient", "theme", "count", "box_index"}
    cg_props = registered["game_companion_chat_game"].parameters.get(
        "properties", {}
    )
    assert set(cg_props) == {"game", "action", "target", "text", "extra", "count"}


def test_question_judge_prompt_omits_irrelevant_fields_and_keeps_positive_anchors() -> None:
    puzzle = make_puzzle()
    entries = [
        SoupEntry(kind="question", prompt="门和植物有关吗？", response="是", source="web", verdict="yes"),
        *[
            SoupEntry(kind="question", prompt=f"无关猜测{i}？", response="否", source="web", verdict="no")
            for i in range(1, 12)
        ],
        SoupEntry(kind="question", prompt="入口在另一侧吗？", response="是", source="web", verdict="yes"),
    ]
    history = public_judge_history(entries)
    sys_prompt, user_prompt = question_judge_prompt(
        puzzle, question="他在给温室通风吗？", public_history=history
    )

    assert "不可信" in sys_prompt
    assert "0:门用于通风" in user_prompt
    assert "1:房间是温室" in user_prompt
    assert "门不只用来通行" not in user_prompt
    assert "植物照料" not in user_prompt
    assert "把通风门当成入口" not in user_prompt
    assert "种植房通风口也算对" not in user_prompt
    # Early positive anchor ("门和植物有关吗？") is preserved alongside recent turns
    assert "门和植物有关吗？" in user_prompt
    assert "入口在另一侧吗？" in user_prompt
    assert len(history) <= 8


def test_answer_judge_prompt_keeps_variants_and_omits_hints() -> None:
    puzzle = make_puzzle()
    _sys, user_prompt = answer_judge_prompt(
        puzzle, answer="那是种植房通风口，入口在另一边。", discovered_facts={0}
    )

    assert "种植房通风口也算对" in user_prompt
    assert "0:门用于通风" in user_prompt
    assert "门不只用来通行" not in user_prompt
    assert "把通风门当成入口" not in user_prompt


def test_reverse_history_pins_opening_premise_beyond_window() -> None:
    entries = [
        SoupEntry(
            kind="reverse",
            prompt="开局汤面：一扇每天打开但不进入的门。",
            response="这扇门通往房间里面吗？",
            source="web",
            bot_action="question",
        ),
        *[
            SoupEntry(
                kind="reverse",
                prompt=f"第{i}轮回答：不是。",
                response=f"第{i}轮问题？",
                source="web",
                bot_action="question",
            )
            for i in range(1, 28)
        ],
    ]
    history = reverse_public_history(entries)
    _sys, prompt = reverse_turn_prompt(player_text="有点接近了。", public_history=history)

    assert len(history) == 20
    assert history[0]["player"] == "开局汤面：一扇每天打开但不进入的门。"
    assert "开局汤面：一扇每天打开但不进入的门。" in prompt
    assert "第27轮回答：不是。" in prompt
    assert "隐藏汤底" not in prompt


@pytest.mark.asyncio
async def test_turtle_soup_room_chat_never_invokes_intent_classifier_or_game_actions() -> None:
    provider = SimpleNamespace(
        text_chat=AsyncMock(return_value=SimpleNamespace(completion_text="陪你随便聊～"))
    )
    manager = RoomManager()
    room = await manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="玩家",
        admin_room=False,
        game_type="turtle_soup",
        difficulty="normal",
    )
    player = await manager.join(room)
    await manager.claim_and_start(room, player.token, "")
    assert isinstance(room.game, TurtleSoupGame)
    await manager.complete_turtle_soup_generation(room, room.game, make_puzzle())

    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = manager
    plugin.context = SimpleNamespace(
        persona_manager=None,
        get_using_provider=lambda _s: provider,
    )

    for text in (
        "我猜答案：这是温室通风门。",
        "给个提示",
        "放弃这题",
        "这是温室吗？",
    ):
        player.last_chat_at = 0.0
        res = await plugin.submit_room_chat(room, text, visitor_token=player.token)
        assert res["action"] == "chat"

    # Exactly 1 room-chat LLM call per message, 0 intent-classifier calls, 0 game mutations!
    assert provider.text_chat.await_count == 4
    assert room.game.question_count == 0
    assert room.game.hints_used == 0
    assert room.game.answer_attempts == 0
    assert not room.game.finished


@pytest.mark.asyncio
async def test_spectator_casual_question_in_turtle_soup_is_not_denied() -> None:
    manager = RoomManager()
    room = await manager.create_room(
        source="group",
        session_id="aiocqhttp:group:20001",
        platform="aiocqhttp",
        group_id="20001",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="turtle_soup",
        difficulty="normal",
    )
    player = await manager.join(room)
    spectator = await manager.join(room)
    await manager.claim_and_start(room, player.token, "")
    assert isinstance(room.game, TurtleSoupGame)
    await manager.complete_turtle_soup_generation(room, room.game, make_puzzle())

    provider = SimpleNamespace(
        text_chat=AsyncMock(
            return_value=SimpleNamespace(completion_text="我在陪大家玩海龟汤呢。")
        )
    )
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = manager
    plugin.context = SimpleNamespace(
        persona_manager=None,
        get_using_provider=lambda _s: provider,
    )

    # 2 humans in room -> default mention-only mode keeps casual unaddressed chat silent (0 LLM calls!)
    quiet = await plugin.submit_room_chat(
        room, "你在做什么？", visitor_token=spectator.token
    )
    assert quiet["action"] == "chat"
    assert quiet["bot_triggered"] is False
    assert provider.text_chat.await_count == 0

    # Addressing @Bot as spectator gets a normal chat reply (1 LLM call, 0 classifier calls, NOT denied)
    spectator.last_chat_at = 0.0
    result = await plugin.submit_room_chat(
        room, "@Bot 你在做什么？", visitor_token=spectator.token
    )
    assert result == {"action": "chat", "reply": "我在陪大家玩海龟汤呢。"}
    assert provider.text_chat.await_count == 1
    assert room.messages[-1]["message_type"] == "chat"
    assert room.messages[-1]["reply_to"]["show"] is True

    # Hint phrase in Turtle Soup chat stays pure chat too (Answer Bar only!)
    spectator.last_chat_at = 0.0
    hint_chat = await plugin.submit_room_chat(
        room, "@Bot 给个提示", visitor_token=spectator.token
    )
    assert hint_chat["action"] == "chat"
    assert room.game.hints_used == 0
    assert provider.text_chat.await_count == 2

    # Explicit room-level command from spectator is still denied!
    spectator.last_chat_at = 0.0
    denied = await plugin.submit_room_chat(
        room, "关闭房间", visitor_token=spectator.token
    )
    assert denied["action"] == "denied"
    assert provider.text_chat.await_count == 2


@pytest.mark.asyncio
async def test_room_chat_deduplicates_current_message_and_scopes_game_rules() -> None:
    manager = RoomManager()
    room = await manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="小明",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )
    player = await manager.join(room)
    room.player_token = player.token
    room.status = "active"
    room.game = GomokuGame()
    room.messages.append(
        {"role": "bot", "content": "旧游戏的历史消息", "at": 0, "game_type": "othello"}
    )
    room.add_message("bot", "上一句五子棋回复")

    provider = SimpleNamespace(
        text_chat=AsyncMock(return_value=SimpleNamespace(completion_text="我先守一手。"))
    )
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = manager
    plugin.context = SimpleNamespace(
        persona_manager=None,
        get_using_provider=lambda _s: provider,
    )

    await plugin.submit_room_chat(
        room, "这步怎么看？", visitor_token=player.token
    )

    kwargs = provider.text_chat.await_args.kwargs
    assert "海龟汤" not in kwargs["system_prompt"]
    assert "旧游戏的历史消息" not in kwargs["prompt"]
    assert "上一句五子棋回复" in kwargs["prompt"]
    assert kwargs["prompt"].count("这步怎么看？") == 1


@pytest.mark.asyncio
async def test_micro_events_skip_memory_and_rematch_parses_braced_json() -> None:
    memory_mock = AsyncMock(return_value="长期记忆内容")
    provider = SimpleNamespace(
        text_chat=AsyncMock(
            side_effect=[
                SimpleNamespace(completion_text="给你一点小提示。"),
                SimpleNamespace(
                    completion_text='{"accept":true,"difficulty":"hard","reply":"好呀 {认真模式}"}'
                ),
            ]
        )
    )
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = RoomManager()
    plugin.context = SimpleNamespace(
        persona_manager=None,
        get_using_provider=lambda _s: provider,
    )
    plugin._persona_prompt = AsyncMock(return_value="温柔陪玩人格")
    plugin._memory_context = memory_mock
    plugin._companion_scene_prompt = lambda _room: ""

    soup_room = make_room(game_type="turtle_soup")
    soup_room.status = "active"
    await plugin._announce_turtle_soup_hint(soup_room, "与植物有关。")
    memory_mock.assert_not_awaited()
    assert "温柔陪玩人格" in provider.text_chat.await_args_list[0].kwargs["system_prompt"]

    gomoku_room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="小明",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )
    visitor = await plugin.manager.join(gomoku_room)
    await plugin.manager.claim_and_start(gomoku_room, visitor.token, "human_black")
    gomoku_room.status = "rematch_pending"

    await plugin._decide_rematch(gomoku_room, visitor=visitor)
    memory_mock.assert_awaited_once()
    rematch_prompt = provider.text_chat.await_args_list[1].kwargs["prompt"]
    assert "贪心骰子" not in rematch_prompt
    assert "软17" not in rematch_prompt
    assert gomoku_room.difficulty == "hard"
    assert gomoku_room.status == "active"
    assert any("{认真模式}" in str(m.get("content")) for m in gomoku_room.messages)


@pytest.mark.asyncio
async def test_endgame_events_emit_single_commentary_for_othello_and_pig_dice() -> None:
    for game_type in ("othello", "pig_dice"):
        calls: list[str] = []

        async def fake_comment(_room, prompt: str, *, include_memory: bool = True) -> None:
            _ = include_memory
            calls.append(prompt)

        plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
        plugin.commentary_cooldown = 0
        plugin.companion_afterglow_enabled = False
        plugin.private_qq_game_context_enabled = False
        plugin._recent_private_game_results = {}
        plugin._background_tasks = set()
        plugin._companion_round_event_tasks = {}
        plugin._comment = fake_comment  # type: ignore[method-assign]
        plugin._private_companion_api = lambda: None

        room = make_room(game_type=game_type)
        if game_type == "othello":
            game = OthelloGame()
            game.winner = 1
            room.game = game
            await plugin._on_room_event("board_changed", room, {"actor": "human"})
        else:
            game = PigDiceGame(turn="human", human_score=55)
            game.winner = "human"
            room.game = game
            await plugin._on_room_event(
                "dice_changed", room, {"actor": "human", "action": "win", "banked": 20}
            )
        await plugin._on_room_event("game_finished", room, {"result": "human_win"})
        await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)

        assert len(calls) == 1


@pytest.mark.asyncio
async def test_private_qq_context_deduplicates_active_room_and_supports_blackjack() -> None:
    room = make_room(game_type="blackjack")
    room.status = "active"
    room.player_token = "tok"
    room.player_qq = "10001"
    room.player_identity_confirmed = True
    room.completed_games = 1
    room.human_wins = 1
    room.game = BlackjackGame.deal(
        difficulty="normal",
        player_numbers=[1],
        shoe=[
            BlackjackCard("5", "♣"),  # dealer hole (must stay hidden!)
            BlackjackCard("9", "♦"),  # dealer upcard
            BlackjackCard("7", "♥"),  # player card 2
            BlackjackCard("10", "♠"),  # player card 1
        ],
    )
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = SimpleNamespace(for_session=lambda _s: [room])
    plugin.private_qq_game_context_enabled = True
    plugin._recent_private_game_results = {}
    plugin._remember_private_game_result(room, {"result": "human_win"})

    event = SimpleNamespace(
        unified_msg_origin=room.session_id, get_sender_id=lambda: "10001"
    )
    request = SimpleNamespace(system_prompt="", extra_user_content_parts=[])
    await plugin.inject_game_context(event, request)

    assert request.system_prompt == ""
    injected = "\n\n".join(
        p["text"] if isinstance(p, dict) else p.model_dump_for_context()["text"]
        for p in request.extra_user_content_parts
    )
    assert all(
        (p if isinstance(p, dict) else p.model_dump_for_context()).get("_no_save") is True
        for p in request.extra_user_content_parts
    )
    assert "游戏=二十一点" in injected
    assert "庄家明牌9♦" in injected
    assert "5♣" not in injected
    assert "上局结果：二十一点，玩家获胜" in injected
    # Cumulative score appears only once (not duplicated by recent summary)
    assert injected.count("共1局") == 1


def test_draw_guess_image_optimization_downscales_and_compresses_real_sketch() -> None:
    img = Image.new("RGBA", (512, 512), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((120, 120, 390, 390), outline=(32, 37, 34, 255), width=8)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    raw_png = buf.getvalue()
    png_data_url = "data:image/png;base64," + base64.b64encode(raw_png).decode("ascii")

    optimized = GameCompanionPlugin._optimize_drawing_image(png_data_url)

    assert optimized.startswith("data:image/webp;base64,")
    out_raw = base64.b64decode(optimized.split(",", 1)[1])
    out_img = Image.open(io.BytesIO(out_raw))
    assert out_img.size == (384, 384)
    assert len(out_raw) < len(raw_png)
    # Transparent corner was composited onto white, not black
    assert out_img.getpixel((0, 0))[:3] == (255, 255, 255)


@pytest.mark.asyncio
async def test_pig_dice_start_message_uses_configured_target_score() -> None:
    manager = RoomManager(pig_dice_target_score=80)
    room = await manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="小明",
        admin_room=False,
        game_type="pig_dice",
        difficulty="normal",
    )
    visitor = await manager.join(room)
    await manager.claim_and_start(room, visitor.token, "")

    assert any("目标 80 分" in str(m.get("content")) for m in room.messages)


@pytest.mark.asyncio
async def test_draw_guess_chat_includes_role_constraint_and_blackjack_live_state_tracks_reveal() -> None:
    room = make_room(game_type="draw_guess")
    visitor = Visitor(number=1, qq="10001", display_name="小明", identity_confirmed=True)
    room.visitors[visitor.token] = visitor
    room.player_token = visitor.token
    room.game = DrawGuessGame(target=DrawWord("苹果"))
    provider = SimpleNamespace(
        text_chat=AsyncMock(return_value=SimpleNamespace(completion_text="你画得真形象！"))
    )
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        persona_manager=None, get_using_provider=lambda _s: provider
    )
    plugin._memory_bridge = lambda: None
    plugin._private_companion_api = lambda: None

    await plugin._generate_room_chat_reply(
        room, visitor, "你看得出我画的是什么吗？", is_player=True, is_current_player=True
    )

    system_prompt = provider.text_chat.await_args.kwargs["system_prompt"]
    assert "用户作画、Bot 猜图" in system_prompt
    assert "苹果" not in system_prompt
    assert "苹果" not in provider.text_chat.await_args.kwargs["prompt"]

    bj_room = make_room(game_type="blackjack")
    bj = BlackjackGame.deal(
        difficulty="normal",
        player_numbers=[1],
        shoe=[
            BlackjackCard("8", "♣"),
            BlackjackCard("9", "♦"),
            BlackjackCard("10", "♥"),
            BlackjackCard("10", "♠"),
        ],
    )
    bj_room.game = bj
    hidden_state = "\n".join(GameCompanionPlugin._live_game_state(bj_room))
    assert "暗牌未翻" in hidden_state
    assert "8♣" not in hidden_state

    bj.settle()
    settled_state = "\n".join(GameCompanionPlugin._live_game_state(bj_room))
    assert "暗牌未翻" not in settled_state
    assert "庄家17点" in settled_state


def test_conf_schema_defines_server_lite_ui_mode_default_false() -> None:
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "_conf_schema.json").read_text(encoding="utf-8"))
    field = schema["server"]["items"]["lite_ui_mode"]

    assert field["type"] == "bool"
    assert field["default"] is False
    assert field["description"]
    assert field["hint"]


@pytest.mark.asyncio
async def test_server_exposes_lite_ui_default_on_room_snapshots() -> None:
    web_root = Path(__file__).resolve().parents[1] / "web"
    for configured, expected in ((None, False), (False, False), (True, True)):
        plugin_attrs = {
            "public_base_url": "",
            "quick_tunnel": SimpleNamespace(url="", running=False),
        }
        if configured is not None:
            plugin_attrs["lite_ui_mode"] = configured
        server = GameRoomServer(
            SimpleNamespace(**plugin_attrs),
            RoomManager(),
            host="127.0.0.1",
            port=0,
            web_root=web_root,
        )
        room = await server.manager.create_room(
            source="private",
            session_id="aiocqhttp:private:10001",
            platform="aiocqhttp",
            group_id="",
            creator_qq="10001",
            creator_name="小明",
            admin_room=False,
            difficulty="normal",
        )
        async with TestClient(TestServer(server._build_app())) as client:
            origin = str(client.make_url("/")).rstrip("/")
            join_resp = await client.post(
                f"/api/room/{room.access_token}/join",
                json={"visitor_token": ""},
                headers={"Origin": origin},
            )
            join_data = await join_resp.json()
            token = join_data["data"]["visitor_token"]
            state_resp = await client.get(
                f"/api/room/{room.access_token}/state",
                params={"visitor_token": token},
            )
            state_data = await state_resp.json()

        assert join_data["data"]["room"]["lite_ui_default"] is expected
        assert state_data["data"]["room"]["lite_ui_default"] is expected


@pytest.mark.asyncio
async def test_static_assets_support_etag_and_304_not_modified(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<!doctype html><html><body>hi</body></html>", encoding="utf-8")
    (tmp_path / "app.css").write_text("body { color: #111; }\n", encoding="utf-8")
    (tmp_path / "app.js").write_text("console.log('ok');\n", encoding="utf-8")
    (tmp_path / "lucide.min.js").write_text("window.lucide={};\n", encoding="utf-8")
    server = GameRoomServer(
        SimpleNamespace(public_base_url="", quick_tunnel=SimpleNamespace(url="", running=False)),
        RoomManager(),
        host="127.0.0.1",
        port=0,
        web_root=tmp_path,
    )

    async with TestClient(TestServer(server._build_app())) as client:
        first_css = await client.get("/assets/app.css")
        etag = first_css.headers.get("ETag", "")
        assert first_css.status == 200
        assert first_css.headers.get("Cache-Control") == "no-cache"
        assert etag.startswith('"') and etag.endswith('"')

        cached_css = await client.get(
            "/assets/app.css", headers={"If-None-Match": etag}
        )
        assert cached_css.status == 304
        assert await cached_css.read() == b""
        assert cached_css.headers.get("ETag") == etag

        weak_cached = await client.get(
            "/assets/app.css", headers={"If-None-Match": f'"other", W/{etag}'}
        )
        assert weak_cached.status == 304

        # Modifying asset invalidates ETag immediately
        (tmp_path / "app.css").write_text("body { color: #222; font-size: 16px; }\n", encoding="utf-8")
        refreshed = await client.get(
            "/assets/app.css", headers={"If-None-Match": etag}
        )
        assert refreshed.status == 200
        assert refreshed.headers.get("ETag") != etag

        # Index HTML also supports 304 while preserving CSP
        index_first = await client.get("/")
        index_etag = index_first.headers.get("ETag", "")
        assert index_first.status == 200
        assert "script-src 'self'" in index_first.headers.get("Content-Security-Policy", "")
        index_304 = await client.get("/", headers={"If-None-Match": index_etag})
        assert index_304.status == 304

        # API JSON endpoint keeps Cache-Control: no-store
        health = await client.get("/health")
        assert health.status == 200
        assert health.headers.get("Cache-Control") == "no-store"


@pytest.mark.asyncio
async def test_draw_guess_image_optimization_runs_off_event_loop() -> None:
    img = Image.new("RGB", (512, 512), "white")
    draw = ImageDraw.Draw(img)
    draw.ellipse((140, 140, 370, 370), outline="#202522", width=6)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    main_thread_id = threading.get_ident()
    observed_threads: list[int] = []
    original_optimize = GameCompanionPlugin._optimize_drawing_image

    def tracking_optimize(data_url: str, *, max_side: int = 384) -> str:
        observed_threads.append(threading.get_ident())
        return original_optimize(data_url, max_side=max_side)

    provider = SimpleNamespace(
        text_chat=AsyncMock(return_value=SimpleNamespace(completion_text="苹果"))
    )
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.draw_guess_vision_provider_id = ""
    plugin.context = SimpleNamespace(get_using_provider=lambda _s: provider)
    plugin._optimize_drawing_image = tracking_optimize  # type: ignore[method-assign]

    room = make_room(game_type="draw_guess")
    game = DrawGuessGame(target=DrawWord("苹果"))
    room.game = game

    guess = await plugin._guess_drawing(room, game, png_url)

    assert guess == "苹果"
    assert len(observed_threads) == 1
    assert observed_threads[0] != main_thread_id
    sent_url = provider.text_chat.await_args.kwargs["image_urls"][0]
    assert sent_url.startswith("data:image/webp;base64,")
