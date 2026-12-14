"""Tests for the extensible chat-native game registry and two-way Surprise Mystery Box."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from astrbot_plugin_game_companion.chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    ChatGameRegistry,
)
from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.match_recap import MatchRecapStore
from astrbot_plugin_game_companion.room_manager import RoomManager
from astrbot_plugin_game_companion.surprise_box import (
    BUILTIN_BOX_POOLS,
    SurpriseBoxGame,
    parse_chat_seal_spec,
)


def _fake_event(
    *,
    session_id: str = "aiocqhttp:FriendMessage:10001",
    platform_id: str = "aiocqhttp",
    group_id: str = "",
    sender_id: str = "10001",
    sender_name: str = "星旅人",
    message_str: str = "",
) -> SimpleNamespace:
    return SimpleNamespace(
        unified_msg_origin=session_id,
        get_platform_id=lambda: platform_id,
        get_group_id=lambda: group_id,
        get_sender_id=lambda: sender_id,
        get_sender_name=lambda: sender_name,
        message_str=message_str,
        plain_result=lambda text: text,
    )


def _make_plugin(tmp_path: Path) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.config = {}
    plugin.data_dir = tmp_path
    plugin.manager = RoomManager()
    plugin.recap_store = MatchRecapStore(tmp_path / "match_recaps.json")
    plugin.chat_games = ChatGameRegistry(tmp_path / "chat_games_meta.json")
    plugin.surprise_box = SurpriseBoxGame(tmp_path / "surprise_boxes.json")
    plugin.chat_games.register(plugin.surprise_box)
    plugin._persist_game_settings = AsyncMock()
    return plugin


def test_chat_conversation_canonical_key_supports_unique_session_groups() -> None:
    member_a = ChatConversation.from_event(
        _fake_event(
            session_id="aiocqhttp:GroupMessage:10001_20001",
            platform_id="aiocqhttp",
            group_id="20001",
            sender_id="10001",
        )
    )
    member_b = ChatConversation.from_event(
        _fake_event(
            session_id="aiocqhttp:GroupMessage:10002_20001",
            platform_id="aiocqhttp",
            group_id="20001",
            sender_id="10002",
        )
    )
    other_group = ChatConversation.from_event(
        _fake_event(
            session_id="aiocqhttp:GroupMessage:10002_20002",
            platform_id="aiocqhttp",
            group_id="20002",
            sender_id="10002",
        )
    )
    private_user = ChatConversation.from_event(
        _fake_event(session_id="aiocqhttp:FriendMessage:10001", group_id="")
    )
    assert member_a.canonical_key == member_b.canonical_key == "group:aiocqhttp:20001"
    assert other_group.canonical_key != member_a.canonical_key
    assert private_user.canonical_key == "session:aiocqhttp:FriendMessage:10001"


def test_chat_game_registry_supports_future_chat_games(tmp_path: Path) -> None:
    class _DummyFortuneGame(BaseChatGame):
        descriptor = ChatGameDescriptor(
            game_id="daily_fortune",
            name="今日星象签",
            tagline="每日一签",
            description="轻量运势测试玩法",
            tool_name="game_companion_daily_fortune",
            commands=("/星签",),
        )

    reg = ChatGameRegistry(tmp_path / "meta.json")
    box = SurpriseBoxGame(tmp_path / "boxes.json")
    fortune = _DummyFortuneGame()
    reg.register(box)
    reg.register(fortune)
    assert reg.enabled_count() == (2, 2)
    ids = [entry["game_id"] for entry in reg.catalog_snapshot()]
    assert ids == ["surprise_box", "daily_fortune"]


def test_bot_to_user_prepare_open_and_peek_no_spoilers(tmp_path: Path) -> None:
    game = SurpriseBoxGame(tmp_path / "boxes.json")
    conv = ChatConversation.from_event(_fake_event())

    assert len(BUILTIN_BOX_POOLS) == 5
    prepared = game.prepare_boxes(conv, recipient="user", theme="穿搭", count=3)
    assert prepared["count"] == 3
    assert prepared["unopened_count"] == 3
    assert prepared["can_peek"] is False
    for b in prepared["boxes"]:
        assert "payload" not in b
        assert "slots" not in b
        assert "secret_note" not in b
        assert b["wrapper"]

    # Strictly block peeking before any box is opened
    with pytest.raises(ValueError, match="先选一个拆开"):
        game.peek_remaining(conv)

    opened = game.open_box(conv, box_index=2, actor_name="星旅人")
    assert opened["box_index"] == 2
    assert opened["pool_id"] == "outfit"
    assert opened["remaining_count"] == 2
    assert opened["can_peek"] is True
    assert opened["slots"]
    assert opened["visual_hint"]

    # Double-opening the same box is rejected
    with pytest.raises(ValueError, match="已经拆过"):
        game.open_box(conv, box_index=2)

    # Peeking after opening reveals the remaining 2 boxes
    peeked = game.peek_remaining(conv)
    assert [b["index"] for b in peeked["revealed_boxes"]] == [1, 3]


def test_user_to_bot_custom_sealed_boxes_spoiler_free(tmp_path: Path) -> None:
    game = SurpriseBoxGame(tmp_path / "boxes.json")
    conv_a = ChatConversation.from_event(
        _fake_event(
            session_id="aiocqhttp:GroupMessage:10001_20001",
            platform_id="aiocqhttp",
            group_id="20001",
            sender_id="10001",
            sender_name="阿星",
        )
    )
    conv_b = ChatConversation.from_event(
        _fake_event(
            session_id="aiocqhttp:GroupMessage:10002_20001",
            platform_id="aiocqhttp",
            group_id="20001",
            sender_id="10002",
            sender_name="阿月",
        )
    )
    items = parse_chat_seal_spec(
        "蓝盒=今天夸我三句不重样 | 红盒=帮我想一个新外号 // 附加彩蛋：必须带星星 | 铁罐=开一段侦探小剧场"
    )
    assert len(items) == 3
    sealed = game.seal_custom_boxes(
        conv_a, items=items, recipient="bot", sender_name="阿星"
    )
    assert sealed["recipient"] == "bot"
    assert sealed["from_user"] is True
    # Sealed view leaks ZERO user-authored contents before Bot picks
    dumped = json.dumps(sealed, ensure_ascii=False)
    assert "夸我三句" not in dumped
    assert "新外号" not in dumped
    assert "侦探小剧场" not in dumped

    # Another isolated group member / Bot turn in the same group sees the exact same sealed batch
    state = game.list_state(conv_b)
    assert state["active_batch"] is not None
    assert state["active_batch"]["batch_id"] == sealed["batch_id"]

    opened = game.open_box(conv_b, box_index=2)
    assert opened["recipient"] == "bot"
    assert opened["from_user"] is True
    assert opened["sender_name"] == "阿星"
    assert opened["slots"][0]["value"] == "帮我想一个新外号"
    assert "必须带星星" in opened["secret_note"]
    assert "亲手封进暗箱" in opened["narration_hint"]


def test_custom_pools_crud_persistence_and_import_export(tmp_path: Path) -> None:
    storage = tmp_path / "boxes.json"
    game = SurpriseBoxGame(storage)

    # Cannot overwrite built-in pool id
    with pytest.raises(ValueError, match="内置主题冲突"):
        game.save_custom_pool(
            {"pool_id": "outfit", "name": "覆盖", "mode": "simple", "entries": ["a"]}
        )

    saved_simple = game.save_custom_pool(
        {
            "pool_id": "midnight_snack",
            "name": "深夜宵夜盲盒",
            "aliases": ["宵夜", "夜宵"],
            "mode": "simple",
            "entries": [
                {"title": "蒜蓉小龙虾", "detail": "再来一杯冰酸梅汤", "rarity": "rare"},
                {"title": "主厨免单隐藏券", "secret_note": "今晚想吃啥随便点", "rarity": "secret"},
            ],
            "followups": ["现在就点外卖？"],
        }
    )
    assert saved_simple["pool_id"] == "midnight_snack"

    saved_slots = game.save_custom_pool(
        {
            "pool_id": "weekend_vibe",
            "name": "周末宅家盲盒",
            "mode": "slots",
            "slots": [
                {"label": "活动", "options": ["看老电影", "拼乐高"]},
                {"label": "饮品", "options": ["热可可", "冰美式"]},
            ],
            "secrets": ["附带抱枕抢夺战一次"],
        }
    )
    assert saved_slots["mode"] == "slots"

    exported = game.export_custom_pools()
    assert len(exported["pools"]) == 2

    # Reload from disk and verify custom pools + disabled builtins persist
    game.toggle_builtin_pool("party_dare", False)
    reloaded = SurpriseBoxGame(storage)
    pool_map = {p["pool_id"]: p for p in reloaded.all_pools(include_disabled=True)}
    assert "midnight_snack" in pool_map
    assert "weekend_vibe" in pool_map
    assert pool_map["party_dare"]["enabled"] is False

    # Prepare from custom pool by Chinese alias
    conv = ChatConversation.from_event(_fake_event())
    batch = reloaded.prepare_boxes(conv, theme="宵夜", count=2)
    assert batch["theme_id"] == "midnight_snack"

    # Import into a fresh store
    fresh = SurpriseBoxGame(tmp_path / "boxes_fresh.json")
    imp = fresh.import_custom_pools(exported, overwrite=False)
    assert imp["count"] == 2
    imp_dup = fresh.import_custom_pools(exported, overwrite=False)
    assert imp_dup["count"] == 0
    assert len(imp_dup["skipped"]) == 2

    reloaded.delete_custom_pool("weekend_vibe")
    assert all(p["pool_id"] != "weekend_vibe" for p in reloaded.all_pools(include_disabled=True))


@pytest.mark.asyncio
async def test_plugin_tool_commands_never_touch_rooms_or_recaps(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    ev = _fake_event(message_str="/game 塞盲盒 蓝盒=给我想昵称 | 红盒=讲个冷笑话 // 隐藏奖品")

    # Command seals boxes with full internal spaces preserved
    sealed_text = plugin._handle_surprise_box_command(
        ev, plugin._extract_command_tail(ev, ("塞盲盒", "装盲盒", "封盲盒")) and f"塞 {plugin._extract_command_tail(ev, ('塞盲盒',))}"
    )
    assert "已封好 2 个" in sealed_text
    assert "蓝盒" in sealed_text
    assert "给我想昵称" not in sealed_text

    # Bot uses LLM tool to inspect & blind-pick
    list_raw = await plugin.surprise_box_tool(ev, action="list")
    list_data = json.loads(list_raw)
    assert list_data["ok"] is True
    assert list_data["active_batch"]["recipient"] == "bot"
    assert "给我想昵称" not in list_raw

    open_raw = await plugin.surprise_box_tool(ev, action="open", box_index=1)
    open_data = json.loads(open_raw)
    assert open_data["ok"] is True
    assert open_data["slots"][0]["value"] == "给我想昵称"

    # Quick-open when no sealed batch remains
    peek_raw = await plugin.surprise_box_tool(ev, action="peek")
    peek_data = json.loads(peek_raw)
    assert peek_data["ok"] is True
    assert peek_data["revealed_boxes"][0]["slots"][0]["value"] == "讲个冷笑话"

    quick_raw = await plugin.surprise_box_tool(ev, action="open", theme="投喂")
    quick_data = json.loads(quick_raw)
    assert quick_data["ok"] is True
    assert quick_data["quick_open"] is True
    assert quick_data["pool_id"] == "daily_treat"

    # Zero rooms created, zero match recaps written
    assert plugin.manager.rooms == {}
    assert plugin.recap_store.total_count == 0


@pytest.mark.asyncio
async def test_admin_chat_games_snapshot_and_actions(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    snap = plugin._chat_games_snapshot()
    assert len(snap["catalog"]) == 1
    assert snap["catalog"][0]["game_id"] == "surprise_box"
    assert "surprise_box" in snap["games"]
    assert len(snap["surprise_box"]["pools"]) == 5

    # Seal via Admin UI action (private channel, never touches chat)
    res = plugin.surprise_box.handle_admin_action(
        "seal_custom",
        {
            "scope": "private",
            "session_id": "aiocqhttp:FriendMessage:88888",
            "sender_name": "主人",
            "title": "今晚神秘暗箱",
            "recipient": "bot",
            "items": [
                {"wrapper": "金边盒", "content": "发一段晚安语音文案"},
                {"wrapper": "银边盒", "content": "给明天定一个小计划", "secret_note": "隐藏款：附赠彩虹屁"},
            ],
        },
    )
    assert res["batch"]["count"] == 2
    after = plugin._chat_games_snapshot()
    assert len(after["surprise_box"]["active_batches"]) == 1
    # Admin active_batches list is also spoiler-free
    assert "晚安语音文案" not in json.dumps(after["surprise_box"]["active_batches"], ensure_ascii=False)

    # Config validation
    changes = plugin._validated_chat_games_config(
        {"enabled": True, "default_box_count": 4, "secret_rate": 25, "allow_peek": False}
    )
    assert changes["chat_games.surprise_box_default_count"] == 4
    assert changes["chat_games.surprise_box_secret_rate"] == 25
    assert changes["chat_games.surprise_box_allow_peek"] is False
    with pytest.raises(ValueError, match="2-6"):
        plugin._validated_chat_games_config({"default_box_count": 9})


def test_admin_chat_games_frontend_is_csp_safe() -> None:
    root = Path(__file__).resolve().parents[1]
    html = (root / "pages" / "游戏管理台" / "index.html").read_text(encoding="utf-8")
    js = (root / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")
    css = (root / "pages" / "游戏管理台" / "manager.css").read_text(encoding="utf-8")

    assert 'data-panel="chat_games"' in html
    assert 'id="chatGamesPanel"' in html
    assert 'id="boxPoolDialog"' in html
    cg_js = js.split("// CHAT-NATIVE GAMES TAB")[1].split("function showPanel")[0]
    assert "innerHTML" not in cg_js
    assert "outerHTML" not in cg_js
    assert "insertAdjacentHTML" not in cg_js
    assert ".style." not in cg_js
    cg_css = css.split("CHAT-NATIVE GAMES TAB")[1]
    assert "backdrop-filter" not in cg_css
