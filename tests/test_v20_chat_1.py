"""Comprehensive unit & integration tests for v0.20 chat-native games batch 1:
- NumberBombGame (chat_games_v20/number_bomb.py)
- WouldYouRatherGame (chat_games_v20/would_you_rather.py)

Covers full gameplay loops, natural-language detection & anti-hijack guards,
strict zero-spoiler context hints & views, strict ``private_targets`` isolation
(private A vs private B vs group chat vs None), Admin CRUD, conversation reset,
and atomic JSON persistence.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from astrbot_plugin_game_companion.chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameRegistry,
)
from astrbot_plugin_game_companion.chat_games_v20.number_bomb import (
    BUILTIN_BOMB_CARDS,
    NumberBombGame,
)
from astrbot_plugin_game_companion.chat_games_v20.would_you_rather import (
    BUILTIN_DILEMMAS,
    DILEMMA_CATEGORIES,
    WouldYouRatherGame,
    parse_ad_hoc_dilemma,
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


def _conv_group_member_a() -> ChatConversation:
    # Same sender_id ("10001") inside a group chat MUST STILL NEVER see private-A items!
    return ChatConversation(
        session_id="aiocqhttp:GroupMessage:10001_90001",
        platform="aiocqhttp",
        group_id="90001",
        scope="group",
        sender_id="10001",
        sender_name="群友A",
    )


def _conv_group_member_b() -> ChatConversation:
    return ChatConversation(
        session_id="aiocqhttp:GroupMessage:20002_90001",
        platform="aiocqhttp",
        group_id="90001",
        scope="group",
        sender_id="20002",
        sender_name="群友B",
    )


# ===========================================================================
# 1. Registry & Contract Compliance (BOTH games)
# ===========================================================================


def test_both_games_subclass_base_and_register_cleanly(tmp_path: Path) -> None:
    nb = NumberBombGame(tmp_path / "number_bomb.json")
    wyr = WouldYouRatherGame(tmp_path / "would_you_rather.json")

    assert isinstance(nb, BaseChatGame)
    assert isinstance(wyr, BaseChatGame)
    assert nb.descriptor.game_id == "number_bomb"
    assert wyr.descriptor.game_id == "would_you_rather"

    reg = ChatGameRegistry(tmp_path / "meta.json")
    reg.register(nb)
    reg.register(wyr)
    assert reg.get("number_bomb") is nb
    assert reg.get("would_you_rather") is wyr
    snap = reg.catalog_snapshot()
    assert {item["game_id"] for item in snap} == {"number_bomb", "would_you_rather"}

    # Curated built-in pool sizes & uniqueness
    assert len(BUILTIN_BOMB_CARDS) >= 24
    assert len({c["id"] for c in BUILTIN_BOMB_CARDS}) == len(BUILTIN_BOMB_CARDS)

    assert len(BUILTIN_DILEMMAS) >= 45
    assert len({d["id"] for d in BUILTIN_DILEMMAS}) == len(BUILTIN_DILEMMAS)
    by_cat: dict[str, int] = {}
    for d in BUILTIN_DILEMMAS:
        assert d["category"] in DILEMMA_CATEGORIES
        assert d["option_a"] and d["option_b"]
        assert d["option_a"] != d["option_b"]
        by_cat[d["category"]] = by_cat.get(d["category"], 0) + 1
    assert set(by_cat) == {"brainhole", "daily", "heartbeat", "absurd"}
    assert all(cnt >= 10 for cnt in by_cat.values())


# ===========================================================================
# 2. NumberBombGame Tests
# ===========================================================================


def _strip_volatile_fields(obj: object) -> object:
    """Remove random round_id and timestamps before substring leak assertions."""
    if isinstance(obj, dict):
        return {
            k: _strip_volatile_fields(v)
            for k, v in obj.items()
            if k not in {"round_id", "created_at", "expires_at"}
        }
    if isinstance(obj, list):
        return [_strip_volatile_fields(x) for x in obj]
    return obj


def test_number_bomb_full_private_loop_zero_spoiler_and_persistence(tmp_path: Path) -> None:
    storage = tmp_path / "number_bomb.json"
    game = NumberBombGame(storage)
    conv = _conv_private_a()

    # Start round with deterministic bomb=57 in 1..100
    started = game.start_round(conv, low=1, high=100, secret_bomb=57)
    assert started["status"] == "active"
    assert started["low"] == 1
    assert started["high"] == 100
    assert started["next_turn"] == "user"
    assert "bomb" not in started
    assert "57" not in json.dumps(_strip_volatile_fields(started), ensure_ascii=False)

    # Zero-spoiler checks on bot/user status, anti-admin/user tool clamp, and context hint
    bot_status = game.status(conv, viewer="bot")
    user_status = game.status(conv, viewer="user")
    tool_status_admin = game.handle_tool(conv, "status", {"viewer": "admin"})
    tool_status_user = game.handle_tool(conv, "status", {"viewer": "user"})
    hint = game.build_context_hint(conv)
    assert tool_status_admin["viewer"] == "bot"
    assert tool_status_user["viewer"] == "bot"
    for payload in (bot_status, user_status, tool_status_admin, tool_status_user):
        assert "bomb" not in (payload["active_round"] or {})
        assert "57" not in json.dumps(_strip_volatile_fields(payload), ensure_ascii=False)
    assert "1 ~ 100" in hint
    assert "57" not in hint

    # Admin view CAN see bomb
    admin_status = game.status(conv, viewer="admin")
    assert admin_status["active_round"]["bomb"] == 57

    # User guesses 34 -> safe, bounds narrow to [35, 100], next_turn becomes "bot"
    g1 = game.make_guess(conv, 34, actor_role="user", actor_name="星旅人A")
    assert g1["result"] == "safe"
    assert g1["exploded"] is False
    assert g1["low"] == 35
    assert g1["high"] == 100
    assert g1["next_turn"] == "bot"
    assert "35 ~ 100" in g1["summary"]

    # Out-of-range guess rejected
    with pytest.raises(ValueError, match="35 ~ 100"):
        game.make_guess(conv, 34, actor_role="bot")

    # Reload from disk and verify bounds & secret bomb persisted cleanly
    reloaded = NumberBombGame(storage)
    assert reloaded.has_active_round(conv) is True
    hint_after = reloaded.build_context_hint(conv)
    assert "35 ~ 100" in hint_after
    assert "轮到你（Bot）" in hint_after
    assert "57" not in hint_after

    # Bot guesses 69 via handle_tool -> safe, bounds narrow to [35, 68], next_turn becomes "user"
    g2 = reloaded.handle_tool(conv, "guess", {"number": 69})
    assert g2["result"] == "safe"
    assert g2["low"] == 35
    assert g2["high"] == 68
    assert g2["next_turn"] == "user"
    assert "35 ~ 68" in g2["summary"]

    # User hits exact bomb 57 -> BOOM + drawn surprise/penalty card!
    g3 = reloaded.make_guess(conv, 57, actor_role="user", actor_name="星旅人A")
    assert g3["result"] == "boom"
    assert g3["exploded"] is True
    assert g3["bomb"] == 57
    assert g3["detonated_by"] == "星旅人A"
    assert g3["detonated_by_role"] == "user"
    assert g3["card"]["id"]
    assert g3["card"]["text"]
    assert "57" in g3["summary"]
    assert g3["card"]["title"] in g3["summary"]
    assert reloaded.has_active_round(conv) is False
    assert reloaded.build_context_hint(conv) == ""

    # Stats & history persisted across reload
    reloaded2 = NumberBombGame(storage)
    hist = reloaded2.handle_tool(conv, "history")
    assert hist["conversation_stats"]["rounds"] == 1
    assert hist["conversation_stats"]["guesses"] == 3
    assert hist["conversation_stats"]["user_booms"] == 1
    assert len(hist["recent_booms"]) == 1
    assert hist["recent_booms"][0]["bomb"] == 57


def test_number_bomb_ranges_and_boundary_extremes(tmp_path: Path) -> None:
    game = NumberBombGame(tmp_path / "nb_ranges.json")
    conv = _conv_private_a()

    # Configurable presets 1..50, 1..200, 1..1000
    for preset in (50, 200, 1000):
        res = game.handle_tool(conv, "start", {"count": preset})
        assert res["initial_low"] == 1
        assert res["initial_high"] == preset

    # Invalid ranges rejected
    with pytest.raises(ValueError):
        game.start_round(conv, low=1, high=2)
    with pytest.raises(ValueError):
        game.start_round(conv, range_expr="abc")

    # Boundary bomb == low (1) narrowed to [1, 1] then detonated cleanly
    game.start_round(conv, low=1, high=5, secret_bomb=1)
    r1 = game.make_guess(conv, 2, actor_role="user")
    assert r1["low"] == 1 and r1["high"] == 1
    assert "唯一数字 1" in r1["summary"]
    r2 = game.make_guess(conv, 1, actor_role="bot")
    assert r2["exploded"] is True
    assert r2["detonated_by_role"] == "bot"


def test_number_bomb_natural_language_and_anti_hijack(tmp_path: Path) -> None:
    game = NumberBombGame(tmp_path / "nb_nlp.json")
    conv = _conv_private_a()

    # Idle chat does nothing
    assert game.on_user_message(conv, "42") == []

    game.start_round(conv, low=1, high=100, secret_bomb=60)

    # Unrelated messages & chat slang MUST NOT be hijacked!
    for noise in (
        "今天买了2杯奶茶花了42元，好开心呀！",
        "明天下午3点见吧",
        "100%",
        "666",
        "2333",
        "/game 炸弹 42",
        "!help 42",
    ):
        assert game.on_user_message(conv, noise) == [], f"Unexpectedly hijacked: {noise}"

    # Bounds untouched
    st = game.status(conv, viewer="user")["active_round"]
    assert st["low"] == 1 and st["high"] == 100

    # Bare number "42" detected cleanly
    ev1 = game.on_user_message(conv, "42")
    assert len(ev1) == 1
    assert ev1[0]["event"] == "safe_guess"
    assert ev1[0]["low"] == 43 and ev1[0]["high"] == 100

    # Bot opening/chatter mentioning range MUST NOT trigger on_bot_reply
    assert game.on_bot_reply(conv, "数字炸弹进行中，当前危险区间 43 ~ 100，加油！") == []
    assert game.on_bot_reply(conv, "我猜今天3点下雨") == []

    # Bot explicit natural guess on Bot's turn triggers cleanly!
    ev_bot = game.on_bot_reply(conv, "哈哈那我猜 80 吧！")
    assert len(ev_bot) == 1
    assert ev_bot[0]["event"] == "safe_guess"
    assert ev_bot[0]["low"] == 43 and ev_bot[0]["high"] == 79
    # Repeating the already-guessed 80 does NOT double-trigger (now out of bounds!)
    assert game.on_bot_reply(conv, "我猜 80 安全过关！") == []

    # Explicit out-of-range user guess returns gentle notice without mutating bounds
    ev_oor = game.on_user_message(conv, "我猜 99")
    assert len(ev_oor) == 1
    assert ev_oor[0]["event"] == "out_of_range"
    assert "43 ~ 79" in ev_oor[0]["summary"]

    # Explicit natural guess phrase "我猜 60" detonates!
    ev_boom = game.inspect_message(conv, "user", "我猜 60")
    assert len(ev_boom) == 1
    assert ev_boom[0]["event"] == "boom"
    assert ev_boom[0]["bomb"] == 60


def test_number_bomb_group_isolation_and_commands(tmp_path: Path) -> None:
    game = NumberBombGame(tmp_path / "nb_group.json")
    priv_a = _conv_private_a()
    grp_a = _conv_group_member_a()
    grp_b = _conv_group_member_b()

    # Separate active rounds in private A vs group 90001
    game.start_round(priv_a, low=1, high=50, secret_bomb=25)
    game.start_round(grp_a, low=1, high=100, secret_bomb=70)

    # Group member A guesses safely, group member B sees the same narrowed bounds & detonates!
    r1 = game.on_user_message(grp_a, "50")
    assert len(r1) == 1 and r1[0]["low"] == 51 and r1[0]["high"] == 100
    r2 = game.on_user_message(grp_b, "我猜 70")
    assert len(r2) == 1 and r2[0]["event"] == "boom"
    assert r2[0]["detonated_by"] == "群友B"

    # Private A round completely unaffected
    assert game.has_active_round(priv_a) is True
    assert game.status(priv_a, viewer="user")["active_round"]["high"] == 50

    # Command flow in group
    start_txt = game.handle_command(grp_a, "1-200")
    assert "1 ~ 200" in start_txt
    status_txt = game.handle_command(grp_a, "状态")
    assert "1 ~ 200" in status_txt
    cards_txt = game.handle_command(grp_a, "卡片")
    assert "28 张" in cards_txt
    cancel_txt = game.handle_command(grp_a, "取消")
    assert "已取消" in cancel_txt

    # Scope permission enforcement
    game.configure({"allow_group": False})
    assert "群聊" in game.handle_command(grp_a, "开始")
    assert game.build_context_hint(grp_a) == ""


def test_number_bomb_private_targets_strict_isolation_and_admin_crud(tmp_path: Path) -> None:
    storage = tmp_path / "nb_priv.json"
    game = NumberBombGame(storage)
    conv_a = _conv_private_a()
    conv_b = _conv_private_b()
    conv_g = _conv_group_member_a()  # same sender_id=10001 but scope=="group"!

    # Save private-A scoped card & global custom card
    saved_priv = game.save_custom_item(
        {
            "id": "nbc_priv_a_secret",
            "title": "A私聊专属彩蛋",
            "text": "只有私聊A能看到的绝密暗号彩蛋！",
            "category": "lucky",
            "private_targets": f" {conv_a.canonical_key}, {conv_a.canonical_key} ",
        }
    )
    assert saved_priv["private_targets"] == [conv_a.canonical_key]

    saved_global = game.save_custom_item(
        {
            "id": "nbc_global_fun",
            "title": "全员趣味卡",
            "text": "所有人都能抽到的全局彩蛋卡！",
            "category": "playful",
            "private_targets": [],
        }
    )
    assert saved_global["private_targets"] == []

    # Visibility checks: A sees both; B, Group (even with sender_id=10001!), and None NEVER see priv_a
    ids_a = {c["id"] for c in game.visible_items(conv_a)}
    ids_b = {c["id"] for c in game.visible_items(conv_b)}
    ids_g = {c["id"] for c in game.visible_items(conv_g)}
    ids_none = {c["id"] for c in game.visible_items(None)}

    assert "nbc_priv_a_secret" in ids_a and "nbc_global_fun" in ids_a
    assert "nbc_priv_a_secret" not in ids_b and "nbc_global_fun" in ids_b
    assert "nbc_priv_a_secret" not in ids_g and "nbc_global_fun" in ids_g
    assert "nbc_priv_a_secret" not in ids_none and "nbc_global_fun" in ids_none

    # Even across repeated detonations in private B & group, private-A card NEVER leaks!
    for other_conv in (conv_b, conv_g):
        for _ in range(35):
            game.start_round(other_conv, low=1, high=3, secret_bomb=2)
            res = game.make_guess(other_conv, 2, actor_role="user")
            assert res["card"]["id"] != "nbc_priv_a_secret"
            assert "绝密暗号彩蛋" not in res["summary"]

    # Reload from disk and verify Admin CRUD + overview + reset_conversation
    reloaded = NumberBombGame(storage)
    overview = reloaded.get_admin_overview()
    assert overview["game_id"] == "number_bomb"
    assert overview["stats"]["custom_cards"] == 2
    assert len(overview["builtin_items"]) == len(BUILTIN_BOMB_CARDS)
    assert {c["id"] for c in overview["custom_items"]} == {"nbc_priv_a_secret", "nbc_global_fun"}
    assert overview == reloaded.admin_detail()

    # Built-in ID conflict & delete protection
    with pytest.raises(ValueError, match="内置"):
        reloaded.save_custom_item({"id": BUILTIN_BOMB_CARDS[0]["id"], "text": "覆盖内置"})
    with pytest.raises(ValueError, match="内置"):
        reloaded.delete_custom_item(BUILTIN_BOMB_CARDS[0]["id"])

    # Admin action dispatch for delete & reset
    reloaded.start_round(conv_a, low=1, high=50, secret_bomb=20)
    reloaded.start_round(conv_b, low=1, high=50, secret_bomb=30)
    del_res = reloaded.handle_admin_action("delete_custom_item", {"item_id": "nbc_priv_a_secret"})
    assert "已删除" in del_res["message"]
    assert all(c["id"] != "nbc_priv_a_secret" for c in reloaded.visible_items(conv_a))

    reset_res = reloaded.reset_conversation(conv_a.canonical_key)
    assert reset_res["reset"] is True
    assert reloaded.has_active_round(conv_a) is False
    assert reloaded.has_active_round(conv_b) is True


# ===========================================================================
# 3. WouldYouRatherGame Tests
# ===========================================================================


def test_would_you_rather_blind_lock_both_orders_zero_spoiler_and_stats(tmp_path: Path) -> None:
    storage = tmp_path / "would_you_rather.json"
    game = WouldYouRatherGame(storage)
    conv = _conv_private_a()

    # --- Round 1: User locks FIRST via natural language, Bot locks SECOND via tool -> MATCH ---
    started = game.start_round(conv, category="脑洞")
    assert started["status"] == "waiting_first"
    assert started["category"] == "brainhole"
    assert started["category_label"] == "脑洞"
    assert started["option_a"] and started["option_b"]

    # User locks "A" with secret reason via natural chat
    user_events = game.on_user_message(conv, "我选A，因为不想每天犯困")
    assert len(user_events) == 1
    assert user_events[0]["event"] == "user_locked"
    assert user_events[0]["waiting_for"] == "bot"
    # CRITICAL ZERO-LEAK: user_locked event & summary MUST NOT reveal choice A or user reason!
    ev_dump = json.dumps(
        {k: v for k, v in user_events[0].items() if k not in {"option_a", "option_b", "prompt", "narration_hint"}},
        ensure_ascii=False,
    )
    assert "不想每天犯困" not in ev_dump
    assert "user_choice" not in user_events[0]

    # Bot status, anti-admin AND anti-user tool clamp, and context hint MUST NOT leak user's choice A or reason!
    bot_st = game.status(conv, viewer="bot")
    tool_st_admin = game.handle_tool(conv, "status", {"viewer": "admin"})
    tool_st_user = game.handle_tool(conv, "status", {"viewer": "user"})
    hint = game.build_context_hint(conv)
    assert tool_st_admin["viewer"] == "bot"
    assert tool_st_user["viewer"] == "bot"
    for st_payload in (bot_st, tool_st_admin, tool_st_user):
        assert st_payload["active_round"]["user_locked"] is True
        assert st_payload["active_round"]["bot_locked"] is False
        assert "your_choice" not in st_payload["active_round"]
        assert "your_choice_text" not in st_payload["active_round"]
        assert "user_choice" not in st_payload["active_round"]
        assert "不想每天犯困" not in json.dumps(st_payload, ensure_ascii=False)
    assert "不想每天犯困" not in hint
    assert "对方已经暗锁了自己的选择" in hint
    assert "lock_bot" in hint

    # User status sees their OWN locked choice A
    user_st = game.status(conv, viewer="user")
    assert user_st["active_round"]["your_choice"] == "A"

    # Duplicate user lock rejected
    with pytest.raises(ValueError, match="已经暗锁"):
        game.lock_choice(conv, side="user", choice="B")

    # Reload from disk mid-round -> still blind-locked!
    reloaded = WouldYouRatherGame(storage)
    assert reloaded.has_active_round(conv) is True
    assert reloaded.status(conv, viewer="bot")["active_round"]["user_locked"] is True

    # Bot locks "A" via handle_tool("lock_bot") -> SIMULTANEOUS REVEAL (默契合拍)!
    reveal1 = reloaded.handle_tool(conv, "lock_bot", {"choice": "A", "reason": "多出来的时间可以探索世界"})
    assert reveal1["status"] == "revealed"
    assert reveal1["matched"] is True
    assert reveal1["verdict_tag"] == "默契合拍"
    assert reveal1["user_choice"] == "A"
    assert reveal1["user_reason"] == "因为不想每天犯困"
    assert reveal1["bot_choice"] == "A"
    assert reveal1["bot_reason"] == "多出来的时间可以探索世界"
    assert reveal1["match_rate"] == 100.0
    assert reveal1["streak"] == 1
    assert "默契合拍" in reveal1["summary"]
    assert reloaded.has_active_round(conv) is False
    assert reloaded.build_context_hint(conv) == ""

    # --- Round 2: Bot locks FIRST via start_and_lock, User locks SECOND -> MISMATCH (观点碰撞) ---
    bot_first = reloaded.handle_tool(
        conv,
        "start_and_lock",
        {"category": "心动", "choice": "B", "reason": "喜欢安静陪伴"},
    )
    assert bot_first["status"] == "locked"
    assert bot_first["waiting_for"] == "user"

    # User status MUST NOT leak Bot's locked choice B or reason!
    u_st2 = reloaded.status(conv, viewer="user")
    assert u_st2["active_round"]["bot_locked"] is True
    assert "your_choice" not in u_st2["active_round"]
    assert "bot_choice" not in u_st2["active_round"]
    assert "喜欢安静陪伴" not in json.dumps(u_st2, ensure_ascii=False)

    # Context hint reminds Bot not to spoil its locked choice
    hint2 = reloaded.build_context_hint(conv)
    assert "千万不要提前剧透" in hint2
    assert "喜欢安静陪伴" not in hint2

    # User locks "A" via natural chat -> simultaneous reveal (观点碰撞)!
    rev_events = reloaded.on_user_message(conv, "选A")
    assert len(rev_events) == 1
    assert rev_events[0]["event"] == "revealed"
    assert rev_events[0]["matched"] is False
    assert rev_events[0]["verdict_tag"] == "观点碰撞"
    assert rev_events[0]["total_rounds"] == 2
    assert rev_events[0]["matched_rounds"] == 1
    assert rev_events[0]["mismatched_rounds"] == 1
    assert rev_events[0]["match_rate"] == 50.0
    assert rev_events[0]["streak"] == 0
    assert rev_events[0]["best_streak"] == 1
    assert "观点碰撞" in rev_events[0]["summary"]

    # Round 3: verify stats persistence after reload
    reloaded2 = WouldYouRatherGame(storage)
    stats_out = reloaded2.handle_tool(conv, "stats")
    assert stats_out["stats"]["total_rounds"] == 2
    assert stats_out["stats"]["match_rate"] == 50.0
    assert len(stats_out["recent_reveals"]) == 2


def test_would_you_rather_ad_hoc_dilemmas_and_anti_hijack(tmp_path: Path) -> None:
    game = WouldYouRatherGame(tmp_path / "wyr_adhoc.json")
    conv = _conv_private_a()

    # Parser edge cases: preserves English A/B words and Chinese "B站"/"A股"
    assert parse_ad_hoc_dilemma("二选一：A永远不用睡觉 还是 B永远吃不胖") == (
        "即兴灵魂二选一，你会选？",
        "永远不用睡觉",
        "永远吃不胖",
    )
    assert parse_ad_hoc_dilemma("灵魂二选一：A：会飞 B：会隐身") == (
        "即兴灵魂二选一，你会选？",
        "会飞",
        "会隐身",
    )
    assert parse_ad_hoc_dilemma("二选一：Apple 还是 Banana") == (
        "即兴灵魂二选一，你会选？",
        "Apple",
        "Banana",
    )
    assert parse_ad_hoc_dilemma("二选一：抖音 还是 B站") == (
        "即兴灵魂二选一，你会选？",
        "抖音",
        "B站",
    )
    assert parse_ad_hoc_dilemma("今天二选一好难啊") is None

    # Instant ad-hoc dilemma directly in natural user message!
    ev_adhoc = game.on_user_message(conv, "二选一：A 拥有瞬移超能力 还是 B 听懂小动物说话")
    assert len(ev_adhoc) == 1
    assert ev_adhoc[0]["event"] == "ad_hoc_started"
    assert ev_adhoc[0]["is_ad_hoc"] is True
    assert ev_adhoc[0]["option_a"] == "拥有瞬移超能力"
    assert ev_adhoc[0]["option_b"] == "听懂小动物说话"

    # Anti-hijack: normal messages containing A/B words MUST NOT lock a choice!
    for noise in (
        "B站今天怎么这么卡",
        "A股今天涨了不少",
        "Apple新耳机挺贵的",
        "Bug修完了真开心",
        "今天天气太舒服啦",
        "/game 二选一 A",
    ):
        assert game.on_user_message(conv, noise) == [], f"Unexpectedly hijacked: {noise}"
    assert game.status(conv, viewer="user")["active_round"]["user_locked"] is False

    # Bot presenting dilemma MUST NOT trigger on_bot_reply
    assert game.on_bot_reply(conv, "灵魂二选一来啦！A：瞬移 B：听懂动物，你选哪个？") == []
    assert game.status(conv, viewer="bot")["active_round"]["bot_locked"] is False

    # Bot explicit reply "那我选B！" triggers bot lock; User "选第二个" reveals!
    bot_ev = game.on_bot_reply(conv, "那我选B！")
    assert len(bot_ev) == 1 and bot_ev[0]["event"] == "bot_locked"
    user_ev = game.on_user_message(conv, "选第二个")
    assert len(user_ev) == 1 and user_ev[0]["event"] == "revealed"
    assert user_ev[0]["matched"] is True
    assert user_ev[0]["user_choice"] == "B"

    # Command flow including ad-hoc, category draw, stats, cancel
    cmd_ad = game.handle_command(conv, "热奶茶 还是 冰美式")
    assert "热奶茶" in cmd_ad and "冰美式" in cmd_ad
    assert "已暗锁" in game.handle_command(conv, "A")
    assert "已暗锁【A】" in game.handle_command(conv, "状态")
    assert "已取消" in game.handle_command(conv, "取消")
    assert "荒诞" in game.handle_command(conv, "荒诞")
    assert "48 题" in game.handle_command(conv, "分类")
    assert "默契率" in game.handle_command(conv, "战绩")


def test_would_you_rather_private_targets_strict_isolation_and_admin_crud(tmp_path: Path) -> None:
    storage = tmp_path / "wyr_priv.json"
    game = WouldYouRatherGame(storage)
    conv_a = _conv_private_a()
    conv_b = _conv_private_b()
    conv_g = _conv_group_member_a()  # same sender_id=10001 in group -> MUST NOT see private_a!

    saved_priv = game.save_custom_item(
        {
            "id": "wyr_priv_a_secret",
            "category": "心动",
            "prompt": "只属于私聊A的秘密暗号二选一？",
            "option_a": "一起去海边看极光",
            "option_b": "一起在天台吃火锅",
            "private_targets": [conv_a.canonical_key],
        }
    )
    assert saved_priv["category"] == "heartbeat"
    assert saved_priv["private_targets"] == [conv_a.canonical_key]

    saved_global = game.save_custom_item(
        {
            "id": "wyr_global_bonus",
            "category": "absurd",
            "prompt": "全局自定义荒诞题",
            "option_a": "走路自带弹簧音效",
            "option_b": "说话自带混响回音",
            "private_targets": [],
        }
    )
    assert saved_global["private_targets"] == []

    # Strict visibility check across Private A, Private B, Group, None
    ids_a = {d["id"] for d in game.visible_items(conv_a)}
    ids_b = {d["id"] for d in game.visible_items(conv_b)}
    ids_g = {d["id"] for d in game.visible_items(conv_g)}
    ids_none = {d["id"] for d in game.visible_items(None)}

    assert "wyr_priv_a_secret" in ids_a and "wyr_global_bonus" in ids_a
    assert "wyr_priv_a_secret" not in ids_b and "wyr_global_bonus" in ids_b
    assert "wyr_priv_a_secret" not in ids_g and "wyr_global_bonus" in ids_g
    assert "wyr_priv_a_secret" not in ids_none and "wyr_global_bonus" in ids_none

    # Private A CAN start it by ID; Private B & Group CANNOT even by direct dilemma_id!
    started_a = game.start_round(conv_a, dilemma_id="wyr_priv_a_secret")
    assert started_a["dilemma_id"] == "wyr_priv_a_secret"
    for other_conv in (conv_b, conv_g):
        with pytest.raises(ValueError, match="找不到"):
            game.start_round(other_conv, dilemma_id="wyr_priv_a_secret")
        # Category count does NOT leak private A's dilemma
        cats = game.handle_tool(other_conv, "categories")
        assert cats["total_dilemmas"] == len(BUILTIN_DILEMMAS) + 1
        # Repeated random draws in heartbeat category NEVER leak private A's dilemma
        for _ in range(30):
            drawn = game.start_round(other_conv, category="心动")
            assert drawn["dilemma_id"] != "wyr_priv_a_secret"

    # Private A sees total = builtin + 2 custom
    assert game.handle_tool(conv_a, "categories")["total_dilemmas"] == len(BUILTIN_DILEMMAS) + 2

    # Reload from disk and verify Admin CRUD, overview, validation & reset_conversation
    reloaded = WouldYouRatherGame(storage)
    overview = reloaded.get_admin_overview()
    assert overview["game_id"] == "would_you_rather"
    assert overview["stats"]["custom_dilemmas"] == 2
    assert len(overview["builtin_items"]) == len(BUILTIN_DILEMMAS)
    assert {d["id"] for d in overview["custom_items"]} == {"wyr_priv_a_secret", "wyr_global_bonus"}
    assert overview == reloaded.admin_detail()

    # Validation: identical options & built-in ID protection
    with pytest.raises(ValueError, match="不能完全相同"):
        reloaded.save_custom_item({"option_a": "奶茶", "option_b": "奶茶"})
    with pytest.raises(ValueError, match="内置"):
        reloaded.delete_custom_item(BUILTIN_DILEMMAS[0]["id"])

    # Admin delete & conversation reset
    del_resp = reloaded.handle_admin_action("delete_custom_item", {"item_id": "wyr_priv_a_secret"})
    assert "已删除" in del_resp["message"]
    assert all(d["id"] != "wyr_priv_a_secret" for d in reloaded.visible_items(conv_a))

    reset_resp = reloaded.handle_admin_action(
        "reset_conversation", {"conversation_key": conv_a.canonical_key}
    )
    assert reset_resp["reset"] is True
    assert reloaded.has_active_round(conv_a) is False
    # Private B still has its active round untouched
    assert reloaded.has_active_round(conv_b) is True


def test_short_id_private_targets_disabled_items_tool_aliases_and_ttl(tmp_path: Path) -> None:
    conv_a = _conv_private_a()
    conv_b = _conv_private_b()
    conv_g = _conv_group_member_a()  # sender_id == "10001" in group scope!

    # NumberBomb: short user ID "10001" in private_targets STILL never leaks to group!
    nb = NumberBombGame(tmp_path / "nb_edge.json", round_ttl_seconds=300)
    nb.save_custom_item(
        {
            "id": "nbc_short_id",
            "title": "短ID私聊限定",
            "text": "按短ID定向给10001私聊",
            "private_targets": "10001",
        }
    )
    nb.save_custom_item(
        {
            "id": "nbc_disabled",
            "title": "停用卡片",
            "text": "停用后不可见",
            "enabled": False,
        }
    )
    assert any(c["id"] == "nbc_short_id" for c in nb.visible_items(conv_a))
    assert all(c["id"] != "nbc_short_id" for c in nb.visible_items(conv_b))
    assert all(c["id"] != "nbc_short_id" for c in nb.visible_items(conv_g))
    assert all(c["id"] != "nbc_disabled" for c in nb.visible_items(conv_a))

    # Tool start with target range & TTL expiry
    started_nb = nb.handle_tool(conv_a, "start", {"target": "1-200"})
    assert started_nb["initial_low"] == 1 and started_nb["initial_high"] == 200
    assert nb.has_active_round(conv_a, now=started_nb["expires_at"] + 10.0) is False
    assert nb.build_context_hint(conv_a, now=started_nb["expires_at"] + 10.0) == ""

    # WouldYouRather: short user ID "10001" + disabled item + action="answer" + TTL expiry
    wyr = WouldYouRatherGame(tmp_path / "wyr_edge.json", round_ttl_seconds=300)
    wyr.save_custom_item(
        {
            "id": "wyr_short_id",
            "category": "daily",
            "option_a": "早起喝豆浆",
            "option_b": "赖床吃早午饭",
            "private_targets": "10001",
        }
    )
    wyr.save_custom_item(
        {
            "id": "wyr_disabled",
            "category": "daily",
            "option_a": "禁用A",
            "option_b": "禁用B",
            "enabled": False,
        }
    )
    assert any(d["id"] == "wyr_short_id" for d in wyr.visible_items(conv_a))
    assert all(d["id"] != "wyr_short_id" for d in wyr.visible_items(conv_b))
    assert all(d["id"] != "wyr_short_id" for d in wyr.visible_items(conv_g))
    assert all(d["id"] != "wyr_disabled" for d in wyr.visible_items(conv_a))

    st_wyr = wyr.start_round(conv_a, dilemma_id="wyr_short_id")
    assert st_wyr["dilemma_id"] == "wyr_short_id"
    # Tool action="answer" with target="B" locks bot choice cleanly
    lock_b = wyr.handle_tool(conv_a, "answer", {"target": "B"})
    assert lock_b["status"] == "locked" and lock_b["bot_locked"] is True
    exp = wyr.status(conv_a, viewer="bot")["active_round"]["expires_at"]
    assert wyr.has_active_round(conv_a, now=exp + 10.0) is False
    assert wyr.build_context_hint(conv_a, now=exp + 10.0) == ""


def test_would_you_rather_start_and_lock_is_atomic_on_invalid_choice(tmp_path: Path) -> None:
    storage = tmp_path / "wyr_atomic.json"
    game = WouldYouRatherGame(storage)
    conv = _conv_private_a()

    # 1) When idle: invalid choice raises ValueError with ZERO state or disk mutation
    with pytest.raises(ValueError, match="无法识别选项"):
        game.start_and_lock(
            conv,
            side="bot",
            choice="INVALID_CHOICE",
            option_a="早起看日出",
            option_b="熬夜看星空",
        )
    assert game.has_active_round(conv) is False
    assert game.summary_stats()["total_rounds"] == 0
    assert game.summary_stats()["total_ad_hoc"] == 0
    assert not storage.exists()

    # 2) When an existing active round exists: invalid choice preserves it completely intact!
    existing = game.start_round(conv, option_a="热奶茶", option_b="冰美式")
    existing_round_id = existing["round_id"]
    rounds_before = game.summary_stats()["total_rounds"]
    disk_before = storage.read_text(encoding="utf-8")

    with pytest.raises(ValueError, match="无法识别选项"):
        game.start_and_lock(conv, side="bot", choice="NO_SUCH_OPTION", category="脑洞")

    assert game.has_active_round(conv) is True
    assert game.status(conv, viewer="bot")["active_round"]["round_id"] == existing_round_id
    assert game.summary_stats()["total_rounds"] == rounds_before
    assert storage.read_text(encoding="utf-8") == disk_before

