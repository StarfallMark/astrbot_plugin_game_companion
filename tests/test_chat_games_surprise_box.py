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


@pytest.mark.asyncio
async def test_command_sealed_box_injects_spoiler_free_prompt_hint_and_prevents_overwrite(
    tmp_path: Path,
) -> None:
    from astrbot_plugin_game_companion.telepathy_sync import TelepathySyncGame

    plugin = _make_plugin(tmp_path)
    plugin.telepathy_sync = TelepathySyncGame(tmp_path / "telepathy_sync.json")
    plugin.chat_games.register(plugin.telepathy_sync)

    # 1. Idle conversation (no sealed box, no telepathy round): ZERO prompt injection
    idle_ev = _fake_event(message_str="今晚吃什么好呀")
    idle_req = SimpleNamespace(system_prompt="BASE_SYS", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(idle_ev, idle_req)
    assert idle_req.system_prompt == "BASE_SYS"
    assert idle_req.extra_user_content_parts == []

    # 2. User creates a sealed box via /game 塞盲盒 (bypasses LLM history)
    seal_ev = _fake_event(
        message_str="/game 塞盲盒 丝绒红盒=秘密告白小纸条 // 隐藏吻额头彩蛋 | 星空铁罐=一起看老电影"
    )
    tail = plugin._extract_command_tail(seal_ev, ("塞盲盒",))
    sealed_reply = plugin._handle_surprise_box_command(seal_ev, f"塞 {tail}")
    assert "已封好 2 个" in sealed_reply
    assert "秘密告白小纸条" not in sealed_reply

    # 3. User tells Bot in natural language to open a box -> spoiler-free temp hint injected!
    ask_ev = _fake_event(message_str="我刚做好盲盒了，你挑一个打开吧")
    ask_req = SimpleNamespace(system_prompt="BASE_SYS", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(ask_ev, ask_req)
    assert ask_req.system_prompt == "BASE_SYS"  # system prompt prefix cache untouched
    assert len(ask_req.extra_user_content_parts) == 1
    part = ask_req.extra_user_content_parts[0]
    dumped = part if isinstance(part, dict) else part.model_dump_for_context()
    assert dumped.get("_no_save") is True
    hint_text = dumped["text"]
    assert "<game_companion_active_surprise_box>" in hint_text
    assert "丝绒红盒" in hint_text
    assert "星空铁罐" in hint_text
    assert 'game_companion_surprise_box(action="open"' in hint_text
    # Strictly spoiler-free: NEVER leaks box contents or secret notes!
    assert "秘密告白小纸条" not in hint_text
    assert "隐藏吻额头彩蛋" not in hint_text
    assert "一起看老电影" not in hint_text

    # 4. Accidental prepare() with empty theme preserves the unopened user-sealed batch
    prep_raw = await plugin.surprise_box_tool(ask_ev, action="prepare", recipient="bot")
    prep_data = json.loads(prep_raw)
    assert prep_data["ok"] is True
    assert prep_data["preserved_existing"] is True
    assert prep_data["from_user"] is True
    assert "秘密告白小纸条" not in prep_raw

    # 5. Friendly Chinese/English open alias unlocks the REAL user-sealed box
    open_raw = await plugin.surprise_box_tool(ask_ev, action="拆盒", box_index=1)
    open_data = json.loads(open_raw)
    assert open_data["ok"] is True
    assert open_data["action"] == "open"
    assert open_data["slots"][0]["value"] == "秘密告白小纸条"
    assert "隐藏吻额头彩蛋" in open_data["secret_note"]

    # 6. Same-turn post-tool LLM call does NOT re-inject open prompt (prevents double-opening)
    post_tool_req = SimpleNamespace(system_prompt="BASE_SYS", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(ask_ev, post_tool_req)
    assert post_tool_req.extra_user_content_parts == []

    # 7. Next turn still sees the remaining 2nd box + peek hint; once opened, hint disappears
    next_ev = _fake_event(message_str="那再拆 2 号吧")
    next_req = SimpleNamespace(system_prompt="BASE_SYS", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(next_ev, next_req)
    assert len(next_req.extra_user_content_parts) == 1
    next_part = next_req.extra_user_content_parts[0]
    next_text = (next_part if isinstance(next_part, dict) else next_part.model_dump_for_context())["text"]
    assert "星空铁罐" in next_text
    assert 'action="peek"' in next_text
    assert "丝绒红盒" not in next_text

    await plugin.surprise_box_tool(next_ev, action="open_box", box_index=2)
    done_ev = _fake_event(message_str="好玩！")
    done_req = SimpleNamespace(system_prompt="BASE_SYS", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(done_ev, done_req)
    assert done_req.extra_user_content_parts == []

    # 8. User-locked telepathy round via command also injects spoiler-free hint
    conv = ChatConversation.from_event(done_ev)
    plugin.telepathy_sync.start_and_commit(
        conv,
        side="user",
        answer="绝密烧烤答案",
        custom_question="夜宵选哪个？",
        options=["烧烤", "奶茶"],
    )
    tp_ev = _fake_event(message_str="我锁好默契答案啦，轮到你答")
    tp_req = SimpleNamespace(system_prompt="BASE_SYS", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(tp_ev, tp_req)
    assert len(tp_req.extra_user_content_parts) == 1
    tp_part = tp_req.extra_user_content_parts[0]
    tp_text = (tp_part if isinstance(tp_part, dict) else tp_part.model_dump_for_context())["text"]
    assert "<game_companion_active_telepathy>" in tp_text
    assert "夜宵选哪个？" in tp_text
    assert "绝密烧烤答案" not in tp_text


@pytest.mark.asyncio
async def test_ai_prompt_pool_option_a_and_option_b_pregeneration_with_private_scoping(
    tmp_path: Path,
) -> None:
    from astrbot_plugin_game_companion.surprise_box import parse_ai_pregenerated_boxes

    plugin = _make_plugin(tmp_path)

    # 1. Validation: ai_prompt requires non-empty prompt
    with pytest.raises(ValueError, match="内容生成提示词"):
        plugin.surprise_box.save_custom_pool(
            {"pool_id": "bad_ai", "name": "空提示池", "mode": "ai_prompt", "ai_prompt": ""}
        )

    # 2. Option A (ai_pregenerate=False) + strict private-chat scoping
    saved_a = plugin.surprise_box.save_custom_pool(
        {
            "pool_id": "ai_trinkets",
            "name": "奇幻奇物自由盒",
            "aliases": ["奇物", "自由盒"],
            "mode": "ai_prompt",
            "ai_prompt": "随机生成一件充满想象力的掌心小奇物，写出材质、神奇效果和附带便签。",
            "ai_dimensions": "奇物名称 | 材质与效果 | 附赠便签",
            "ai_secret_prompt": "额外附带一个夜间发光的小机关",
            "ai_pregenerate": False,
            "private_targets": ["10001"],
            "followups": ["顺手演一段试用小剧场"],
        }
    )
    assert saved_a["mode"] == "ai_prompt"
    assert saved_a["ai_dimensions"] == ["奇物名称", "材质与效果", "附赠便签"]
    assert saved_a["ai_pregenerate"] is False

    # Private isolation: private 10001 sees it, private 10002 & group NEVER see it
    conv_p1 = ChatConversation.from_event(_fake_event(session_id="aiocqhttp:FriendMessage:10001", sender_id="10001"))
    conv_p2 = ChatConversation.from_event(_fake_event(session_id="aiocqhttp:FriendMessage:10002", sender_id="10002"))
    conv_grp = ChatConversation.from_event(_fake_event(session_id="aiocqhttp:GroupMessage:20001", group_id="20001", sender_id="10001"))
    assert any(p["pool_id"] == "ai_trinkets" for p in plugin.surprise_box.list_pools(conv=conv_p1))
    assert all(p["pool_id"] != "ai_trinkets" for p in plugin.surprise_box.list_pools(conv=conv_p2))
    assert all(p["pool_id"] != "ai_trinkets" for p in plugin.surprise_box.list_pools(conv=conv_grp))

    # Persistence + export/import preserve all ai_* fields
    reloaded = SurpriseBoxGame(tmp_path / "surprise_boxes.json")
    exported = reloaded.export_custom_pools()
    fresh = SurpriseBoxGame(tmp_path / "boxes_ai_fresh.json")
    assert fresh.import_custom_pools(exported)["count"] == 1
    imp_pool = [p for p in fresh.all_pools(include_disabled=True) if p["pool_id"] == "ai_trinkets"][0]
    assert imp_pool["mode"] == "ai_prompt"
    assert imp_pool["ai_prompt"].startswith("随机生成一件")
    assert imp_pool["ai_secret_prompt"] == "额外附带一个夜间发光的小机关"

    # Option A runtime: prepare -> open returns ai_dynamic=True + prompt + variation_seed; peek works too
    ev_p1 = _fake_event(session_id="aiocqhttp:FriendMessage:10001", sender_id="10001")
    prep_a = json.loads(await plugin.surprise_box_tool(ev_p1, action="prepare", theme="奇物", count=3))
    assert prep_a["ok"] is True
    assert prep_a["ai_dynamic"] is True
    assert prep_a["ai_pregenerated"] is False

    open_a = json.loads(await plugin.surprise_box_tool(ev_p1, action="open", box_index=1))
    assert open_a["ok"] is True
    assert open_a["ai_dynamic"] is True
    assert open_a["ai_generation"]["prompt"].startswith("随机生成一件")
    assert open_a["ai_generation"]["variation_seed"]
    assert open_a["ai_generation"]["dimensions"] == ["奇物名称", "材质与效果", "附赠便签"]
    assert "AI 自由生成模式" in open_a["narration_hint"]

    peek_a = json.loads(await plugin.surprise_box_tool(ev_p1, action="peek"))
    assert peek_a["ok"] is True
    assert len(peek_a["revealed_boxes"]) == 2
    assert all(b["ai_dynamic"] is True and b["ai_generation"]["variation_seed"] for b in peek_a["revealed_boxes"])

    # 3. Option B (ai_pregenerate=True): background LLM pre-generates & seals concrete boxes before open!
    plugin.surprise_box.save_custom_pool(
        {
            "pool_id": "ai_sealed_box",
            "name": "预生成真盲选盒",
            "aliases": ["预生成盒"],
            "mode": "ai_prompt",
            "ai_prompt": "生成一件有趣的桌面小物与小纸条。",
            "ai_pregenerate": True,
            "ai_provider_id": "prov_demo",
        }
    )

    fake_json_reply = json.dumps(
        [
            {
                "index": 1,
                "title": "星砂沙漏",
                "slots": [{"label": "主物品", "value": "倒置会闪微光的蓝金沙漏"}],
                "secret_note": "附赠一张许愿签",
            },
            {
                "index": 2,
                "title": "猫咪陶瓷杯垫",
                "slots": [{"label": "主物品", "value": "会随热茶变色的橘猫杯垫"}],
                "secret_note": "",
            },
        ],
        ensure_ascii=False,
    )
    assert set(parse_ai_pregenerated_boxes(f"```json\n{fake_json_reply}\n```", [1, 2])) == {1, 2}

    fake_provider = SimpleNamespace(
        text_chat=AsyncMock(return_value=SimpleNamespace(completion_text=fake_json_reply))
    )
    plugin._resolve_provider_by_id = lambda pid, **_kw: fake_provider if pid == "prov_demo" else None

    prep_b_raw = await plugin.surprise_box_tool(
        ev_p1, action="prepare", recipient="bot", theme="预生成盒", count=2
    )
    prep_b = json.loads(prep_b_raw)
    assert prep_b["ok"] is True
    assert prep_b["ai_pregenerated"] is True
    assert prep_b["ai_dynamic"] is False
    # Strictly spoiler-free BEFORE opening (even though concrete items are sealed in backend!)
    assert "星砂沙漏" not in prep_b_raw
    assert "猫咪陶瓷杯垫" not in prep_b_raw

    open_b = json.loads(await plugin.surprise_box_tool(ev_p1, action="open", box_index=1))
    assert open_b["ok"] is True
    assert open_b["ai_pregenerated"] is True
    assert open_b["ai_dynamic"] is False
    assert open_b["title"] == "星砂沙漏"
    assert open_b["slots"][0]["value"] == "倒置会闪微光的蓝金沙漏"
    assert open_b["secret_note"] == "附赠一张许愿签"

    peek_b = json.loads(await plugin.surprise_box_tool(ev_p1, action="peek"))
    assert peek_b["ok"] is True
    assert peek_b["revealed_boxes"][0]["title"] == "猫咪陶瓷杯垫"
    assert peek_b["revealed_boxes"][0]["ai_pregenerated"] is True

    # 4. Option B graceful fallback to Option A when background provider errors out
    failing_provider = SimpleNamespace(
        text_chat=AsyncMock(side_effect=RuntimeError("network down"))
    )
    plugin._resolve_provider_by_id = lambda _pid, **_kw: failing_provider
    prep_fb = json.loads(
        await plugin.surprise_box_tool(ev_p1, action="prepare", theme="预生成盒", count=2)
    )
    assert prep_fb["ok"] is True
    assert prep_fb["ai_dynamic"] is True
    assert prep_fb["ai_pregenerated"] is False
    open_fb = json.loads(await plugin.surprise_box_tool(ev_p1, action="open", box_index=1))
    assert open_fb["ok"] is True
    assert open_fb["ai_dynamic"] is True
    assert open_fb["ai_generation"]["prompt"] == "生成一件有趣的桌面小物与小纸条。"


@pytest.mark.asyncio
async def test_instant_adhoc_theme_and_bot_refusal_autonomy(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    ev_priv = _fake_event(
        session_id="aiocqhttp:FriendMessage:10001",
        sender_id="10001",
        sender_name="星旅人",
    )
    ev_grp = _fake_event(
        session_id="aiocqhttp:GroupMessage:20001",
        group_id="20001",
        sender_id="99999",
        sender_name="路人甲",
    )

    # 1. Instant free-theme works without creating any Admin pool & never pollutes _custom_pools
    prep_inst = json.loads(
        await plugin.surprise_box_tool(ev_priv, action="prepare", theme="星际微醺夜话", count=3)
    )
    assert prep_inst["ok"] is True
    assert prep_inst["theme_id"] == "instant_adhoc"
    assert prep_inst["theme_label"] == "星际微醺夜话"
    assert prep_inst["ai_dynamic"] is True
    assert plugin.surprise_box.summary_stats()["custom_pools"] == 0

    open_inst = json.loads(
        await plugin.surprise_box_tool(ev_priv, action="open", box_index=2)
    )
    assert open_inst["ok"] is True
    assert open_inst["ai_dynamic"] is True
    assert "星际微醺夜话" in open_inst["ai_generation"]["prompt"]
    assert "自主把握风格、尺度与细节" in open_inst["ai_generation"]["prompt"]
    assert "拒绝" in open_inst["narration_hint"]

    # 2. Group instant-theme toggle isolates group while private still works
    cfg_changes = plugin._validated_chat_games_config(
        {
            "surprise_box_allow_instant_theme": True,
            "surprise_box_instant_allow_group": False,
        }
    )
    assert cfg_changes["chat_games.surprise_box_allow_instant_theme"] is True
    assert cfg_changes["chat_games.surprise_box_instant_allow_group"] is False
    plugin.surprise_box.configure({"allow_instant_theme": True, "instant_allow_group": False})

    grp_blocked = json.loads(
        await plugin.surprise_box_tool(ev_grp, action="prepare", theme="陌生人临时主题")
    )
    assert grp_blocked["ok"] is False
    assert "群聊未开放" in grp_blocked["error"]

    # Built-in pool in group still works normally
    grp_builtin = json.loads(
        await plugin.surprise_box_tool(ev_grp, action="prepare", theme="投喂")
    )
    assert grp_builtin["ok"] is True
    assert grp_builtin["theme_id"] == "daily_treat"

    # Private instant theme still works when only group instant is disabled
    priv_still_ok = json.loads(
        await plugin.surprise_box_tool(ev_priv, action="open", theme="深夜心灵树洞")
    )
    assert priv_still_ok["ok"] is True
    assert priv_still_ok["pool_id"] == "instant_adhoc"

    # Disabling instant theme globally blocks unknown themes everywhere
    plugin.surprise_box.configure({"allow_instant_theme": False})
    globally_blocked = json.loads(
        await plugin.surprise_box_tool(ev_priv, action="prepare", theme="未预设主题")
    )
    assert globally_blocked["ok"] is False
    assert "找不到盲盒主题" in globally_blocked["error"]

    # 3. Stranger seals a box in group -> prompt hint shows social context & refusal right
    conv_grp = ChatConversation.from_event(ev_grp)
    plugin.surprise_box.seal_custom_boxes(
        conv_grp,
        items=[
            {"wrapper": "可疑黑盒", "content": "恶意越界内容1"},
            {"wrapper": "奇怪红盒", "content": "恶意越界内容2"},
        ],
        recipient="bot",
        sender_name="路人甲",
    )
    req_grp = SimpleNamespace(system_prompt="SYS", extra_user_content_parts=[])
    ask_grp_ev = _fake_event(
        session_id="aiocqhttp:GroupMessage:20001",
        group_id="20001",
        sender_id="99999",
        sender_name="路人甲",
        message_str="快把我塞的盲盒拆开！",
    )
    await plugin.on_chat_games_llm_request(ask_grp_ev, req_grp)
    assert len(req_grp.extra_user_content_parts) == 1
    p0 = req_grp.extra_user_content_parts[0]
    hint = (p0 if isinstance(p0, dict) else p0.model_dump_for_context())["text"]
    assert "群聊" in hint
    assert "路人甲" in hint
    assert 'action="decline"' in hint
    assert "拒绝打开" in hint
    assert "恶意越界内容1" not in hint

    # 4. Bot declines & voids the batch via Chinese alias -> batch cleared & future hints gone
    dec_res = json.loads(
        await plugin.surprise_box_tool(ask_grp_ev, action="拒开", theme="不接受陌生人的越界盲盒")
    )
    assert dec_res["ok"] is True
    assert dec_res["action"] == "decline"
    assert dec_res["declined"] is True
    assert dec_res["had_active_batch"] is True
    assert plugin.surprise_box.active_batch_view(conv_grp) is None
    assert plugin.surprise_box.summary_stats()["total_declined"] >= 1

    # Next turn in group injects ZERO box hints after decline
    after_req = SimpleNamespace(system_prompt="SYS", extra_user_content_parts=[])
    after_ev = _fake_event(
        session_id="aiocqhttp:GroupMessage:20001",
        group_id="20001",
        sender_id="99999",
        sender_name="路人甲",
        message_str="哼",
    )
    await plugin.on_chat_games_llm_request(after_ev, after_req)
    assert after_req.extra_user_content_parts == []

    # Declining when no batch exists succeeds cleanly (e.g. refusing a box creation request)
    empty_dec = json.loads(
        await plugin.surprise_box_tool(after_ev, action="decline", theme="拒绝创建")
    )
    assert empty_dec["ok"] is True
    assert empty_dec["declined"] is True
    assert empty_dec["had_active_batch"] is False
