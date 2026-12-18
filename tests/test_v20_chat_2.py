"""Comprehensive pytest suite for v0.20.0 chat-native games:
- IdiomRelayGame (chat_games_v20/idiom_relay.py): 成语接龙 & 飞花令擂台
- StoryRelayGame (chat_games_v20/story_relay.py): 一句故事接龙

Covers:
1. BaseChatGame contract & chat_games_v20 lazy factory integration
2. Built-in 300+ idiom bank & pinyin accuracy + 24 Feihualing themes integrity
3. Idiom exact mode vs homophone (谐音放水) mode, toggle, repeat & mismatch rejection
4. Feihualing keyword validation, punctuation-insensitive duplicate rejection, natural chat hooks
5. 3-HP hearts, stalling/rescue, surrender streak summary, Bot auto-tracking & anti-double-count
6. StoryRelayGame 6 genres, 36 openers, full arc, final-2-turns climax hint, archive & replay
7. Strict per-private-chat ``private_targets`` isolation (zero leak to groups / other private chats)
8. Full Admin CRUD API, conversation isolation, permissions, and atomic JSON persistence
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from astrbot_plugin_game_companion.chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameRegistry,
)
from astrbot_plugin_game_companion.chat_games_v20 import (
    create_v20_chat_game,
    load_v20_chat_game_class,
)
from astrbot_plugin_game_companion.chat_games_v20.idiom_relay import (
    BUILTIN_FEIHUALING_THEMES,
    BUILTIN_IDIOMS,
    IdiomRelayGame,
)
from astrbot_plugin_game_companion.chat_games_v20.story_relay import (
    BUILTIN_GENRES,
    BUILTIN_STORY_OPENERS,
    StoryRelayGame,
)


def _conv_private_a() -> ChatConversation:
    return ChatConversation(
        session_id="aiocqhttp:FriendMessage:10001",
        platform="aiocqhttp",
        group_id="",
        scope="private",
        sender_id="10001",
        sender_name="星旅人A",
    )


def _conv_private_b() -> ChatConversation:
    return ChatConversation(
        session_id="aiocqhttp:FriendMessage:20002",
        platform="aiocqhttp",
        group_id="",
        scope="private",
        sender_id="20002",
        sender_name="星旅人B",
    )


def _conv_group() -> ChatConversation:
    return ChatConversation(
        session_id="aiocqhttp:GroupMessage:10001_90001",
        platform="aiocqhttp",
        group_id="90001",
        scope="group",
        sender_id="10001",
        sender_name="星旅人A",
    )


# ---------------------------------------------------------------------------
# 1. Factory, registry & built-in data integrity
# ---------------------------------------------------------------------------


def test_v20_factory_and_base_chat_game_contract(tmp_path: Path) -> None:
    assert load_v20_chat_game_class("idiom_relay") is IdiomRelayGame
    assert load_v20_chat_game_class("story_relay") is StoryRelayGame

    idiom_game = create_v20_chat_game("idiom_relay", tmp_path)
    story_game = create_v20_chat_game("story_relay", tmp_path)
    assert isinstance(idiom_game, BaseChatGame)
    assert isinstance(story_game, BaseChatGame)
    assert idiom_game.descriptor.game_id == "idiom_relay"
    assert story_game.descriptor.game_id == "story_relay"

    registry = ChatGameRegistry(tmp_path / "chat_games_meta.json")
    registry.register(idiom_game)
    registry.register(story_game)
    assert registry.get("idiom_relay") is idiom_game
    assert registry.get("story_relay") is story_game


def test_idiom_and_feihualing_builtin_data_quality(tmp_path: Path) -> None:
    assert len(BUILTIN_IDIOMS) >= 300
    seen: set[str] = set()
    for text, fp, lp in BUILTIN_IDIOMS:
        assert re.match(r"^[\u4e00-\u9fff]{4}$", text), f"Non-4-CJK idiom: {text}"
        assert text not in seen, f"Duplicate built-in idiom: {text}"
        seen.add(text)
        assert re.match(r"^[a-z]{1,7}$", fp), f"Bad first pinyin: {text} -> {fp}"
        assert re.match(r"^[a-z]{1,7}$", lp), f"Bad last pinyin: {text} -> {lp}"

    # Spot-check polyphones and high-frequency idioms
    game = IdiomRelayGame(tmp_path / "idiom_relay.json")
    spot_checks = {
        "一马当先": (("yi",), ("xian",)),
        "先声夺人": (("xian",), ("ren",)),
        "教学相长": (("jiao",), ("zhang",)),
        "源远流长": (("yuan",), ("chang",)),
        "发人深省": (("fa",), ("xing",)),
        "金蝉脱壳": (("jin",), ("qiao",)),
        "朝气蓬勃": (("zhao",), ("bo",)),
        "刚正不阿": (("gang",), ("e",)),
        "迎刃而解": (("ying",), ("jie",)),
        "绿水青山": (("lv",), ("shan",)),
        "深思熟虑": (("shen",), ("lv",)),
        "风调雨顺": (("feng",), ("shun",)),
        "合浦珠还": (("he",), ("huan",)),
        "心照不宣": (("xin",), ("xuan",)),
        "海阔天空": (("hai",), ("kong",)),
        "言简意赅": (("yan",), ("gai",)),
    }
    for idiom, expected in spot_checks.items():
        assert game.get_idiom_pinyins(idiom) == expected

    # Verify all 24 built-in Feihualing themes and sample lines
    assert len(BUILTIN_FEIHUALING_THEMES) == 24
    theme_ids = [t["id"] for t in BUILTIN_FEIHUALING_THEMES]
    theme_kws = [t["keyword"] for t in BUILTIN_FEIHUALING_THEMES]
    assert len(set(theme_ids)) == 24
    assert len(set(theme_kws)) == 24
    for required_kw in ("月", "花", "星", "风", "雪", "夜", "梦", "心", "光", "海", "春", "酒"):
        assert required_kw in theme_kws
    for theme in BUILTIN_FEIHUALING_THEMES:
        kw = theme["keyword"]
        assert theme["sample_lines"]
        for line in theme["sample_lines"]:
            assert kw in line, f"Sample line missing keyword '{kw}': {line}"


# ---------------------------------------------------------------------------
# 2. IdiomRelayGame: Exact & Homophone Modes, Repeat Rejection & HP
# ---------------------------------------------------------------------------


def test_idiom_exact_and_homophone_modes_plus_repeat_rejection(tmp_path: Path) -> None:
    game = IdiomRelayGame(tmp_path / "idiom_relay.json")
    conv = _conv_private_a()

    # Exact mode by default
    started = game.start_round(conv, mode="idiom", homophone=False, starter="一马当先")
    assert started["ok"] is True
    assert started["round"]["current_idiom"] == "一马当先"
    assert started["round"]["required_char"] == "先"
    assert started["round"]["required_pinyin"] == "xian"
    assert started["round"]["hp"] == {"user": 3, "bot": 3}

    # Homophone rejected in exact mode (鲜 shares xian, not 先)
    rej_homo = game.submit_entry(conv, "鲜为人知", actor="user")
    assert rej_homo["ok"] is False
    assert rej_homo["accepted"] is False
    assert rej_homo["error_code"] == "mismatch"

    # Invalid idiom rejected
    rej_short = game.submit_entry(conv, "先声", actor="user")
    assert rej_short["ok"] is False
    assert rej_short["error_code"] == "invalid_idiom"
    rej_same = game.submit_entry(conv, "哈哈哈哈", actor="user")
    assert rej_same["ok"] is False
    assert rej_same["error_code"] == "invalid_idiom"

    # Exact match accepted
    ok1 = game.submit_entry(conv, "先声夺人", actor="user")
    assert ok1["ok"] is True
    assert ok1["accepted"] is True
    assert ok1["matched_by"] == "exact"
    assert ok1["round"]["required_char"] == "人"
    assert ok1["round"]["streak"] == 1
    assert ok1["round"]["turn"] == "bot"

    # Repeat rejected (neither seed nor previously played idiom allowed)
    dup_seed = game.submit_entry(conv, "一马当先", actor="bot")
    assert dup_seed["ok"] is False
    assert dup_seed["error_code"] == "repeat"

    # Bot plays exact next
    ok2 = game.submit_entry(conv, "人山人海", actor="bot")
    assert ok2["ok"] is True
    assert ok2["round"]["required_char"] == "海"
    assert ok2["round"]["streak"] == 2

    # Repeat of already played idiom rejected
    dup_prev = game.submit_entry(conv, "人山人海", actor="user")
    assert dup_prev["ok"] is False
    assert dup_prev["error_code"] == "repeat"

    # Toggle homophone mode ON (谐音放水)
    toggled = game.set_homophone(conv, True)
    assert toggled["homophone"] is True

    # Start fresh with homophone ON: 一马当先 (xian) -> 鲜为人知 (xian, homophone!) -> 志同道合 (zhi, homophone!)
    game.start_round(conv, mode="idiom", homophone=True, starter="一马当先")
    h1 = game.submit_entry(conv, "鲜为人知", actor="user")
    assert h1["ok"] is True
    assert h1["matched_by"] == "homophone"
    assert h1["round"]["required_char"] == "知"
    assert h1["round"]["required_pinyin"] == "zhi"

    # Non-built-in 4-char idiom works via CHAR_PINYIN_MAP homophone check (织布纺纱 starts with 织=zhi)
    h2 = game.submit_entry(conv, "织梦成真", actor="bot")
    assert h2["ok"] is True
    assert h2["matched_by"] == "homophone"
    assert h2["round"]["required_char"] == "真"
    assert h2["round"]["required_pinyin"] == "zhen"

    # Toggle back to exact mode -> homophone rejected again
    game.set_homophone(conv, False)
    h3 = game.submit_entry(conv, "振奋人心", actor="user")
    assert h3["ok"] is False
    assert h3["error_code"] == "mismatch"

    # Suggestions helper returns valid non-repeated next idioms
    suggestions = game.suggest_next_idioms(conv, limit=5)
    assert suggestions
    assert all(s.startswith("真") for s in suggestions)


def test_idiom_hp_stalling_surrender_and_bot_auto_tracking(tmp_path: Path) -> None:
    storage = tmp_path / "idiom_relay.json"
    game = IdiomRelayGame(storage)
    conv = _conv_private_a()

    game.start_round(conv, mode="idiom", homophone=False, starter="一心一意")

    # Natural user message advances chain
    u_ev = game.on_user_message(conv, "我接「意气风发」！")
    assert u_ev is not None and u_ev["ok"] is True
    assert u_ev["round"]["current_idiom"] == "意气风发"
    assert u_ev["round"]["turn"] == "bot"

    # Context hint includes required char, used items, HP hearts, and playful struggle guidance
    hint = game.build_context_hint(conv)
    assert "<game_companion_active_idiom_relay>" in hint
    assert "发" in hint
    assert "意气风发" in hint
    assert "❤️❤️❤️" in hint
    assert "接不上了" in hint

    # Bot replies naturally without tool -> auto-tracked!
    b_ev = game.on_bot_reply(conv, "哈哈这题难不倒我，我接「发愤图强」！")
    assert b_ev is not None and b_ev["ok"] is True
    assert b_ev["round"]["current_idiom"] == "发愤图强"
    assert b_ev["round"]["turn"] == "user"

    # Calling on_bot_reply again while it is user's turn does NOT double-track!
    assert game.on_bot_reply(conv, "再补一句「强人所难」") is None

    # User stalls twice via natural chat ("接不上了") -> HP drops 3 -> 2 -> 1 with rescue seed each time
    s1 = game.on_user_message(conv, "接不上了")
    assert s1 is not None and s1["event"] == "stalled"
    assert s1["remaining_hp"] == 2
    assert s1["finished"] is False
    assert s1["rescue_idiom"]

    # Reload from disk mid-match and verify HP and used items persisted atomically
    reloaded = IdiomRelayGame(storage)
    assert reloaded.has_active_round(conv) is True
    st = reloaded.status(conv)
    assert st["active_round"]["hp"]["user"] == 2
    assert st["active_round"]["hp"]["bot"] == 3

    s2 = reloaded.stall_turn(conv, actor="user")
    assert s2["remaining_hp"] == 1
    assert s2["finished"] is False

    # 3rd stall drops user HP to 0 -> finishes match cleanly with Bot win + summary
    s3 = reloaded.stall_turn(conv, actor="user")
    assert s3["finished"] is True
    assert s3["winner"] == "bot"
    assert s3["finish_reason"] == "hp_depleted"
    assert "最高连击" in s3["summary"]
    assert reloaded.has_active_round(conv) is False
    assert reloaded.build_context_hint(conv) == ""

    # Test surrender flow + Bot pretending to struggle via on_bot_reply
    reloaded.start_round(conv, mode="idiom", starter="一马当先")
    reloaded.submit_entry(conv, "先声夺人", actor="user")
    bot_stall = reloaded.on_bot_reply(conv, "呜呜我卡壳了，接不上了啦！")
    assert bot_stall is not None and bot_stall["event"] == "stalled"
    assert bot_stall["actor"] == "bot"
    assert bot_stall["remaining_hp"] == 2

    surr = reloaded.on_user_message(conv, "认输")
    assert surr is not None and surr["finished"] is True
    assert surr["finish_reason"] == "surrender"
    assert surr["winner"] == "bot"


def test_feihualing_flow_duplicate_rejection_and_tool_no_double_track(tmp_path: Path) -> None:
    game = IdiomRelayGame(tmp_path / "idiom_relay.json")
    conv = _conv_private_a()

    started = game.start_round(conv, mode="feihualing", theme="月")
    assert started["ok"] is True
    assert started["round"]["theme_keyword"] == "月"
    assert started["round"]["theme_title"] == "明月清辉"

    # Missing keyword rejected
    miss = game.submit_entry(conv, "春眠不觉晓，处处闻啼鸟。", actor="user")
    assert miss["ok"] is False
    assert miss["error_code"] == "missing_keyword"

    # Too short rejected
    short = game.submit_entry(conv, "月", actor="user")
    assert short["ok"] is False
    assert short["error_code"] == "too_short"

    # Valid user line via inspect_message
    hits = game.inspect_message(conv, speaker="user", text="床前明月光，疑是地上霜。")
    assert len(hits) == 1
    assert hits[0]["ok"] is True
    assert hits[0]["data"]["round"]["streak"] == 1

    # Duplicate ignoring punctuation rejected
    dup = game.submit_entry(conv, "床前明月光疑是地上霜！", actor="bot")
    assert dup["ok"] is False
    assert dup["error_code"] == "repeat"

    # Bot plays via tool -> turn switches to user -> on_bot_reply does NOT double-count
    tool_res = game.handle_tool(
        conv, "submit", {"actor": "bot", "text": "海上生明月，天涯共此时。"}
    )
    assert tool_res["ok"] is True
    assert tool_res["round"]["streak"] == 2
    assert game.on_bot_reply(conv, "我对一句「举头望明月，低头思故乡。」") is None

    # Context hint reflects feihualing keyword and used poems
    hint = game.build_context_hint(conv)
    assert "飞花令进行中" in hint
    assert "「月」" in hint
    assert "海上生明月" in hint

    # Command shortcut works
    cmd_out = game.handle_command(conv, "状态")
    assert "飞花令擂台" in cmd_out
    assert "月" in cmd_out


# ---------------------------------------------------------------------------
# 3. IdiomRelayGame: Strict private_targets isolation & Admin CRUD
# ---------------------------------------------------------------------------


def test_idiom_relay_private_targets_isolation_and_admin_crud(tmp_path: Path) -> None:
    storage = tmp_path / "idiom_relay.json"
    game = IdiomRelayGame(storage)
    conv_a = _conv_private_a()
    conv_b = _conv_private_b()
    conv_g = _conv_group()

    # Save private-scoped custom starter idiom for conv_a ONLY
    priv_idiom = game.save_custom_item(
        {
            "id": "ci_priv_a",
            "kind": "idiom",
            "idiom": "星光闪耀",
            "first_pinyin": "xing",
            "last_pinyin": "yao",
            "private_targets": [conv_a.session_id],
        }
    )
    assert priv_idiom["private_targets"] == [conv_a.session_id]

    # Save private-scoped custom feihualing theme for conv_a ONLY (by sender_id)
    priv_theme = game.save_custom_item(
        {
            "id": "ct_priv_a",
            "kind": "theme",
            "keyword": "星糖",
            "title": "私聊专属星糖令",
            "sample_lines": ["夜空落满甜滋滋的星糖。"],
            "private_targets": [conv_a.sender_id],
        }
    )
    assert priv_theme["private_targets"] == [conv_a.sender_id]

    # Save a global custom theme (empty private_targets)
    global_theme = game.save_custom_item(
        {
            "id": "ct_global",
            "kind": "theme",
            "keyword": "梅",
            "title": "踏雪寻梅",
            "sample_lines": ["墙角数枝梅，凌寒独自开。"],
            "private_targets": [],
        }
    )
    assert global_theme["private_targets"] == []

    # Verify strict visibility for idioms
    ids_a = {item["id"] for item in game.visible_idioms(conv_a)}
    ids_b = {item["id"] for item in game.visible_idioms(conv_b)}
    ids_g = {item["id"] for item in game.visible_idioms(conv_g)}
    ids_none = {item["id"] for item in game.visible_idioms(None)}
    assert "ci_priv_a" in ids_a
    assert "ci_priv_a" not in ids_b
    assert "ci_priv_a" not in ids_g
    assert "ci_priv_a" not in ids_none

    # Verify strict visibility for themes
    t_a = {t["id"] for t in game.visible_themes(conv_a)}
    t_b = {t["id"] for t in game.visible_themes(conv_b)}
    t_g = {t["id"] for t in game.visible_themes(conv_g)}
    assert "ct_priv_a" in t_a and "ct_global" in t_a
    assert "ct_priv_a" not in t_b and "ct_global" in t_b
    assert "ct_priv_a" not in t_g and "ct_global" in t_g

    # Explicit ID / keyword probing in other private or group chat MUST fail!
    with pytest.raises(ValueError):
        game.start_round(conv_b, mode="idiom", starter="ci_priv_a")
    with pytest.raises(ValueError):
        game.start_round(conv_g, mode="idiom", starter="ci_priv_a")
    with pytest.raises(ValueError):
        game.start_round(conv_b, mode="feihualing", theme="ct_priv_a")
    with pytest.raises(ValueError):
        game.start_round(conv_g, mode="feihualing", theme="星糖")

    # Target private chat CAN start with its private idiom & private theme
    res_a1 = game.start_round(conv_a, mode="idiom", starter="ci_priv_a")
    assert res_a1["round"]["current_idiom"] == "星光闪耀"
    res_a2 = game.start_round(conv_a, mode="feihualing", theme="星糖")
    assert res_a2["round"]["theme_id"] == "ct_priv_a"

    # Admin overview + reload persistence + reset_conversation + delete_custom_item
    overview = game.get_admin_overview()
    assert overview["game_id"] == "idiom_relay"
    assert overview["stats"]["custom_items"] == 3
    assert len(overview["active_rounds"]) == 1
    assert game.admin_detail()["stats"] == overview["stats"]

    reloaded = IdiomRelayGame(storage)
    assert len(reloaded.get_admin_overview()["custom_items"]) == 3
    assert "ct_priv_a" in {t["id"] for t in reloaded.visible_themes(conv_a)}
    assert "ct_priv_a" not in {t["id"] for t in reloaded.visible_themes(conv_g)}

    reset_res = reloaded.reset_conversation(conv_a.canonical_key)
    assert reset_res["reset"] is True
    assert reloaded.has_active_round(conv_a) is False

    assert reloaded.delete_custom_item("ci_priv_a") is True
    assert "ci_priv_a" not in {i["id"] for i in reloaded.visible_idioms(conv_a)}
    with pytest.raises(ValueError):
        reloaded.delete_custom_item("ci_priv_a")

    # handle_admin_action round-trip
    saved_via_action = reloaded.handle_admin_action(
        "save_custom_theme",
        {"keyword": "竹", "title": "翠竹清风", "private_targets": [conv_b.session_id]},
    )
    new_tid = saved_via_action["item"]["id"]
    assert new_tid in {t["id"] for t in reloaded.visible_themes(conv_b)}
    assert new_tid not in {t["id"] for t in reloaded.visible_themes(conv_a)}
    reloaded.handle_admin_action("delete_custom_item", {"id": new_tid})
    assert new_tid not in {t["id"] for t in reloaded.visible_themes(conv_b)}


# ---------------------------------------------------------------------------
# 4. StoryRelayGame: Genres, Full Arc, Climax Hints, Archive & Replay
# ---------------------------------------------------------------------------


def test_story_relay_builtin_genres_and_openers() -> None:
    expected_genres = {
        "悬疑探案",
        "甜宠日常",
        "沙雕离谱",
        "克苏鲁低语",
        "星际漫游",
        "古风奇谈",
    }
    assert {g["name"] for g in BUILTIN_GENRES} == expected_genres
    assert len(BUILTIN_STORY_OPENERS) >= 30
    counts: dict[str, int] = {}
    ids: set[str] = set()
    for op in BUILTIN_STORY_OPENERS:
        assert op["id"] not in ids
        ids.add(op["id"])
        assert op["genre"] in expected_genres
        assert len(op["opening"]) >= 12
        counts[op["genre"]] = counts.get(op["genre"], 0) + 1
    for g in expected_genres:
        assert counts.get(g, 0) >= 5


def test_story_relay_full_arc_climax_hints_archive_and_replay(tmp_path: Path) -> None:
    storage = tmp_path / "story_relay.json"
    game = StoryRelayGame(storage)
    conv_a = _conv_private_a()
    conv_b = _conv_private_b()

    # Start a 6-sentence story in 悬疑探案
    started = game.start_story(conv_a, genre="悬疑探案", target_length=6)
    assert started["ok"] is True
    assert started["story"]["genre"] == "悬疑探案"
    assert started["turn_count"] == 1
    assert started["remaining"] == 5
    assert started["is_climax_phase"] is False

    # Turn 2 (user via natural chat)
    r2 = game.on_user_message(conv_a, "我推开书房门，发现地毯上竟然留着一串还冒着寒气的湿脚印")
    assert r2 is not None and r2["ok"] is True and r2["completed"] is False
    assert r2["turn_count"] == 2
    assert r2["remaining"] == 4
    assert "星旅人A" in r2["story"]["contributors"]

    # Turn 3 (Bot via natural chat on_bot_reply)
    r3 = game.on_bot_reply(conv_a, "我接：脚印径直延伸到落地镜前戛然而止，镜面却隐约映出书房里多了一把古董怀表。")
    assert r3 is not None and r3["ok"] is True
    assert r3["turn_count"] == 3
    assert r3["remaining"] == 3
    assert "Bot" in r3["story"]["contributors"]
    # Calling on_bot_reply again while expected_speaker is "user" does NOT double-append
    assert game.on_bot_reply(conv_a, "重复触发测试句") is None

    # Turn 4 (user) -> remaining == 2 => CLIMAX PHASE BEGINS!
    r4 = game.add_sentence(conv_a, "我伸手触碰怀表表盘，镜子里的倒影居然先一步朝我竖起了食指示意噤声", speaker="user")
    assert r4["ok"] is True
    assert r4["turn_count"] == 4
    assert r4["remaining"] == 2
    assert r4["is_climax_phase"] is True

    hint_2 = game.build_context_hint(conv_a)
    assert "<game_companion_active_story_relay>" in hint_2
    assert "倒数第 2 句" in hint_2
    assert "反转" in hint_2

    # Turn 5 (Bot via tool) -> remaining == 1 => FINAL TURN CLIMAX NUDGE!
    r5 = game.handle_tool(
        conv_a,
        "add",
        {
            "speaker": "bot",
            "text": "就在这一瞬间，墙上的老挂钟突然倒转回零点，失踪的馆长竟然从镜框背面笑着走了出来。",
        },
    )
    assert r5["ok"] is True
    assert r5["turn_count"] == 5
    assert r5["remaining"] == 1
    assert r5["is_climax_phase"] is True

    hint_1 = game.build_context_hint(conv_a)
    assert "最后 1 句" in hint_1
    assert "大结局" in hint_1

    # Turn 6 (user) -> COMPLETES & ARCHIVES!
    r6 = game.on_user_message(conv_a, "原来整座钟楼本就是一台时间放映机，而我们自己才是被困在第七声钟响里的上一任馆长")
    assert r6 is not None and r6["ok"] is True
    assert r6["completed"] is True
    assert r6["event"] == "completed"
    formatted = r6["formatted_story"]
    assert "怪诞小故事全文" in formatted
    assert "🔍 悬疑探案" in formatted
    assert "星旅人A" in formatted and "Bot" in formatted
    assert "时间放映机" in formatted
    assert game.has_active_round(conv_a) is False
    assert game.build_context_hint(conv_a) == ""

    # Archive persistence & strict conversation isolation
    reloaded = StoryRelayGame(storage)
    archives_a = reloaded.list_archives(conv_a)
    assert len(archives_a) == 1
    story_id = archives_a[0]["story_id"]
    assert archives_a[0]["turn_count"] == 6
    assert reloaded.list_archives(conv_b) == []

    # Replay by index and by story_id
    by_idx = reloaded.get_archive(conv_a, 1)
    by_id = reloaded.get_archive(conv_a, story_id)
    assert by_idx["story_id"] == story_id
    assert by_id["formatted_story"] == formatted
    assert "怪诞小故事全文" in reloaded.handle_command(conv_a, "回顾 1")
    assert story_id in reloaded.handle_command(conv_a, "归档")

    # conv_b cannot read conv_a's archive even by exact story_id!
    with pytest.raises(ValueError):
        reloaded.get_archive(conv_b, story_id)

    # Early finish & cancel preserve archive
    reloaded.start_story(conv_a, genre="沙雕离谱", target_length=10)
    reloaded.add_sentence(conv_a, "大鹅立刻掏出一张房产证宣布池塘归它管了", speaker="user")
    early = reloaded.on_user_message(conv_a, "结束故事")
    assert early is not None and early["completed"] is True
    assert len(reloaded.list_archives(conv_a)) == 2

    reloaded.start_story(conv_a, genre="古风奇谈", target_length=8)
    cancelled = reloaded.on_user_message(conv_a, "取消故事")
    assert cancelled is not None and cancelled["event"] == "cancelled"
    assert reloaded.has_active_round(conv_a) is False
    assert len(reloaded.list_archives(conv_a)) == 2


# ---------------------------------------------------------------------------
# 5. StoryRelayGame: Strict private_targets isolation, Admin CRUD & Permissions
# ---------------------------------------------------------------------------


def test_story_relay_private_targets_isolation_admin_crud_and_permissions(tmp_path: Path) -> None:
    storage = tmp_path / "story_relay.json"
    game = StoryRelayGame(storage)
    conv_a = _conv_private_a()
    conv_b = _conv_private_b()
    conv_g = _conv_group()

    # Save private-scoped custom genre & opener strictly for conv_a
    priv_opener = game.save_custom_item(
        {
            "id": "sr_priv_catcafe",
            "genre": "赛博猫咖",
            "title_seed": "霓虹猫尾咖啡机",
            "opening": "2099 年雨夜，全息猫咖里的机械橘猫突然用加密频道给我们发来了一张隐藏菜单。",
            "description": "私聊专属赛博猫咖轻科幻日常。",
            "private_targets": [conv_a.session_id],
        }
    )
    assert priv_opener["private_targets"] == [conv_a.session_id]

    # Save a global custom opener
    glob_opener = game.save_custom_item(
        {
            "id": "sr_global_tea",
            "genre": "甜宠日常",
            "title_seed": "午后抹茶千层",
            "opening": "午后阳光洒满靠窗木桌，店员端来两份抹茶千层，盘边还悄悄画了一只笑眯眯的小猫。",
            "private_targets": [],
        }
    )
    assert glob_opener["private_targets"] == []

    # Check strict visibility across private A, private B, group, and None
    genres_a = {g["name"] for g in game.visible_genres(conv_a)}
    genres_b = {g["name"] for g in game.visible_genres(conv_b)}
    genres_g = {g["name"] for g in game.visible_genres(conv_g)}
    genres_none = {g["name"] for g in game.visible_genres(None)}
    assert "赛博猫咖" in genres_a
    assert "赛博猫咖" not in genres_b
    assert "赛博猫咖" not in genres_g
    assert "赛博猫咖" not in genres_none

    openers_a = {o["id"] for o in game.visible_openers(conv_a)}
    openers_b = {o["id"] for o in game.visible_openers(conv_b)}
    openers_g = {o["id"] for o in game.visible_openers(conv_g)}
    assert "sr_priv_catcafe" in openers_a and "sr_global_tea" in openers_a
    assert "sr_priv_catcafe" not in openers_b and "sr_global_tea" in openers_b
    assert "sr_priv_catcafe" not in openers_g and "sr_global_tea" in openers_g

    # Probing private custom genre or opener_id from conv_b / group MUST fail
    with pytest.raises(ValueError):
        game.start_story(conv_b, genre="赛博猫咖")
    with pytest.raises(ValueError):
        game.start_story(conv_g, opener_id="sr_priv_catcafe")
    with pytest.raises(ValueError):
        game.start_story(conv_g, genre="赛博猫咖", custom_opening="偷偷试探一句开头。")

    # Target private chat CAN start with its custom genre/opener
    started_a = game.start_story(conv_a, genre="赛博猫咖", target_length=4)
    assert started_a["story"]["opener_id"] == "sr_priv_catcafe"
    assert started_a["story"]["genre"] == "赛博猫咖"

    # Admin overview + reload persistence + reset_conversation + delete_custom_item
    overview = game.get_admin_overview()
    assert overview["game_id"] == "story_relay"
    assert overview["stats"]["custom_items"] == 2
    assert len(overview["active_stories"]) == 1
    assert game.admin_detail()["stats"] == overview["stats"]

    reloaded = StoryRelayGame(storage)
    assert "赛博猫咖" in {g["name"] for g in reloaded.visible_genres(conv_a)}
    assert "赛博猫咖" not in {g["name"] for g in reloaded.visible_genres(conv_g)}
    assert reloaded.has_active_round(conv_a) is True

    reset_res = reloaded.reset_conversation(conv_a.canonical_key)
    assert reset_res["reset"] is True
    assert reloaded.has_active_round(conv_a) is False

    assert reloaded.delete_custom_item("sr_priv_catcafe") is True
    assert "赛博猫咖" not in {g["name"] for g in reloaded.visible_genres(conv_a)}

    # Admin action dispatch
    created = reloaded.handle_admin_action(
        "save_custom_opener",
        {
            "genre": "星际漫游",
            "opening": "跃迁警报响起时，舰桥里的咖啡杯悬浮在半空组成了一个星座。",
            "private_targets": [conv_b.sender_id],
        },
    )
    cid = created["item"]["id"]
    assert cid in {o["id"] for o in reloaded.visible_openers(conv_b)}
    assert cid not in {o["id"] for o in reloaded.visible_openers(conv_a)}
    reloaded.handle_admin_action("delete_custom_item", {"id": cid})
    assert cid not in {o["id"] for o in reloaded.visible_openers(conv_b)}

    # Permission enforcement (allow_group=False / enabled=False)
    reloaded.configure({"allow_group": False})
    with pytest.raises(PermissionError):
        reloaded.start_story(conv_g)
    assert reloaded.handle_command(conv_g, "悬疑探案").startswith("⚠️")
    reloaded.configure({"enabled": False})
    with pytest.raises(PermissionError):
        reloaded.start_story(conv_a)
    assert reloaded.build_context_hint(conv_a) == ""


def test_slash_commands_handle_idle_and_invalid_inputs_gracefully(tmp_path: Path) -> None:
    conv = _conv_private_a()
    idiom_game = IdiomRelayGame(tmp_path / "idiom_relay.json")
    story_game = StoryRelayGame(tmp_path / "story_relay.json")

    # Idle/invalid commands return friendly warning strings instead of uncaught exceptions
    assert idiom_game.handle_command(conv, "认输").startswith("⚠️")
    assert idiom_game.handle_command(conv, "接不上了").startswith("⚠️")
    assert idiom_game.handle_command(conv, "飞花令 不存在的秘密主题").startswith("⚠️")
    assert idiom_game.handle_command(conv, "不是四个字").startswith("⚠️")

    assert story_game.handle_command(conv, "完结").startswith("⚠️")
    assert story_game.handle_command(conv, "回顾 99").startswith("⚠️")
    assert story_game.handle_command(conv, "续写 还没有开局").startswith("⚠️")

    idiom_game.configure({"enabled": False})
    assert idiom_game.handle_command(conv, "").startswith("⚠️")


def test_audit_regressions_feihualing_quotes_group_admin_and_story_backchannel(
    tmp_path: Path,
) -> None:
    conv_a = _conv_private_a()
    conv_g = _conv_group()

    # 1. Feihualing on_user_message ignores short quoted keyword and accepts full poem line
    idiom_game = IdiomRelayGame(tmp_path / "idiom_relay.json")
    idiom_game.start_round(conv_a, mode="feihualing", theme="月")

    ev1 = idiom_game.on_user_message(conv_a, "关于「明月」我接：举头望明月，低头思故乡")
    assert ev1 is not None and ev1["ok"] is True and ev1["accepted"] is True
    assert ev1["round"]["streak"] == 1

    ev2 = idiom_game.on_user_message(conv_a, "「明月」令我接「海上生明月，天涯共此时」")
    assert ev2 is not None and ev2["ok"] is True and ev2["accepted"] is True
    assert ev2["entry"]["text"] == "海上生明月，天涯共此时"
    assert ev2["round"]["streak"] == 2

    # 2. Group-only Admin payloads (platform + group_id, no session_id) work for cancel & reset
    idiom_game.start_round(conv_g, mode="idiom", starter="一马当先")
    assert idiom_game.has_active_round(conv_g) is True
    cancel_ir = idiom_game.handle_admin_action(
        "cancel_round", {"platform": "aiocqhttp", "group_id": "90001", "scope": "group"}
    )
    assert cancel_ir["cancelled"] is True
    assert idiom_game.has_active_round(conv_g) is False

    idiom_game.start_round(conv_g, mode="idiom", starter="一马当先")
    reset_ir = idiom_game.handle_admin_action(
        "reset_conversation", {"platform": "aiocqhttp", "group_id": "90001", "scope": "group"}
    )
    assert reset_ir["reset"] is True
    assert reset_ir["cleared_round"] is True
    assert idiom_game.has_active_round(conv_g) is False

    story_game = StoryRelayGame(tmp_path / "story_relay.json")
    story_game.start_story(conv_g, genre="悬疑探案", target_length=4)
    assert story_game.has_active_round(conv_g) is True
    cancel_sr = story_game.handle_admin_action(
        "cancel_story", {"platform": "aiocqhttp", "group_id": "90001", "scope": "group"}
    )
    assert cancel_sr["cancelled"] is True
    assert story_game.has_active_round(conv_g) is False

    story_game.start_story(conv_g, genre="悬疑探案", target_length=4)
    reset_sr = story_game.handle_admin_action(
        "reset_conversation", {"platform": "aiocqhttp", "group_id": "90001", "scope": "group"}
    )
    assert reset_sr["reset"] is True
    assert reset_sr["cleared_active"] is True
    assert story_game.has_active_round(conv_g) is False

    # 3. StoryRelayGame passive on_user_message ignores trivial backchannel chatter
    story_game.start_story(conv_a, genre="沙雕离谱", target_length=4)
    for chatter in ("哈哈哈", "哈哈哈哈", "好的", "ok", "666", "嗯嗯", "？？", "23333", "笑死我了"):
        assert story_game.on_user_message(conv_a, chatter) is None
    st = story_game.status(conv_a)
    assert st["active_story"]["turn_count"] == 1
    assert story_game.list_archives(conv_a) == []

    # Explicit prefix allows concise continuation, and explicit add_sentence stays permissive
    prefixed = story_game.on_user_message(conv_a, "续写：门开了")
    assert prefixed is not None and prefixed["ok"] is True
    assert prefixed["entry"]["text"] == "门开了。"
    assert prefixed["turn_count"] == 2

    direct = story_game.add_sentence(conv_a, "猫跑了", speaker="user")
    assert direct["ok"] is True and direct["turn_count"] == 3
