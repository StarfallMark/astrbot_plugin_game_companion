"""Comprehensive tests for V20 Chat-Native Games batch 3:
- EmojiCharadesGame (Emoji 猜词大作战)
- DailyQuestGame (日常心动悬赏)

Covers built-in content banks, bidirectional play, zero-leak invariants,
daily quest lifecycle, starlight ledger, reward redemption + CouponPouchGame
hook integration, strict ``private_targets`` isolation, conversation isolation,
chat commands/tool hooks, Admin CRUD, and atomic JSON persistence.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from astrbot_plugin_game_companion.chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameRegistry,
)
from astrbot_plugin_game_companion.chat_games_v20.daily_quest import (
    BUILTIN_DAILY_QUESTS,
    BUILTIN_STARLIGHT_REWARDS,
    QUEST_CATEGORIES,
    DailyQuestGame,
)
from astrbot_plugin_game_companion.chat_games_v20.emoji_charades import (
    BUILTIN_EMOJI_PUZZLES,
    PUZZLE_CATEGORIES,
    EmojiCharadesGame,
)
from astrbot_plugin_game_companion.coupon_pouch import CouponPouchGame


def _priv(uid: str, name: str = "星旅人") -> ChatConversation:
    return ChatConversation(
        session_id=f"aiocqhttp:FriendMessage:{uid}",
        platform="aiocqhttp",
        scope="private",
        sender_id=uid,
        sender_name=name,
    )


def _group(gid: str, sender_id: str = "10001", name: str = "群友A") -> ChatConversation:
    return ChatConversation(
        session_id=f"aiocqhttp:GroupMessage:{gid}",
        platform="aiocqhttp",
        group_id=gid,
        scope="group",
        sender_id=sender_id,
        sender_name=name,
    )


# ======================================================================
# EmojiCharadesGame Tests
# ======================================================================


class TestEmojiCharadesGame:
    def test_contract_and_builtin_bank_quality(self, tmp_path: Path) -> None:
        game = EmojiCharadesGame(tmp_path / "emoji_charades.json")
        assert isinstance(game, BaseChatGame)
        assert game.descriptor.game_id == "emoji_charades"
        assert game.descriptor.supports_two_way is True

        registry = ChatGameRegistry(tmp_path / "meta.json")
        registry.register(game)
        assert registry.get("emoji_charades") is game

        # 60+ curated puzzles across all 6 required categories
        assert len(BUILTIN_EMOJI_PUZZLES) >= 60
        ids = [p["id"] for p in BUILTIN_EMOJI_PUZZLES]
        assert len(ids) == len(set(ids))
        cats_present = {p["category"] for p in BUILTIN_EMOJI_PUZZLES}
        assert set(PUZZLE_CATEGORIES).issubset(cats_present)
        for cat in ("电影", "动漫", "成语", "美食", "日常梗", "歌曲"):
            assert sum(1 for p in BUILTIN_EMOJI_PUZZLES if p["category"] == cat) >= 10

        # Every puzzle has required fields and hint does NOT contain its own answer
        for p in BUILTIN_EMOJI_PUZZLES:
            assert p["emojis"].strip()
            assert p["answer"].strip()
            assert isinstance(p["aliases"], list)
            assert p["hint"].strip()
            assert p["answer"] not in p["hint"], f"Hint leaks answer in {p['id']}"

    def test_bot_hosts_full_play_aliases_hints_and_streaks(self, tmp_path: Path) -> None:
        game = EmojiCharadesGame(tmp_path)
        conv = _priv("10001")

        # Draw known puzzle ec_movie_01 (泰坦尼克号 / aliases: Titanic, 铁达尼号)
        view = game.start_round(conv, puzzle_id="ec_movie_01")
        assert view["mode"] == "bot_hosts"
        assert view["category"] == "电影"
        assert view["emojis"] == "🚢🧊💑🎻💔"
        assert view["tries_left"] == 5
        assert "answer" not in view
        assert "aliases" not in view
        assert "hint" not in view

        # Context hint while active must never leak answer or aliases
        ctx_before_hint = game.build_context_hint(conv)
        assert "🚢🧊💑🎻💔" in ctx_before_hint
        assert "泰坦尼克号" not in ctx_before_hint
        assert "Titanic" not in ctx_before_hint
        assert "铁达尼号" not in ctx_before_hint

        # Wrong guess decrements tries and never leaks answer
        w1 = game.submit_guess(conv, "阿凡达")
        assert w1["correct"] is False
        assert w1["finished"] is False
        assert w1["tries_left"] == 4
        assert "answer" not in w1["round"]

        # One-click hint unlocks hint cleanly without leaking answer
        h = game.request_hint(conv)
        assert "邮轮" in h["hint"] or "冰山" in h["hint"]
        assert "泰坦尼克号" not in h["hint"]
        ctx_after_hint = game.build_context_hint(conv)
        assert h["hint"] in ctx_after_hint
        assert "泰坦尼克号" not in ctx_after_hint

        # Case & punctuation insensitive alias win
        win = game.submit_guess(conv, "  tItAnIc!!! ")
        assert win["correct"] is True
        assert win["finished"] is True
        assert win["round"]["answer"] == "泰坦尼克号"
        assert win["points_earned"] > 0
        assert win["streak"] == 1
        assert game.build_context_hint(conv) == ""

        # Second consecutive win increments streak & best streak (no-hint bonus)
        game.start_round(conv, puzzle_id="ec_movie_08")  # 哈利波特
        win2 = game.submit_guess(conv, "哈利·波特！")
        assert win2["correct"] is True
        assert win2["streak"] == 2
        assert win2["scoreboard"]["best_user_streak"] == 2
        assert win2["scoreboard"]["user_wins"] == 2
        assert win2["points_earned"] > win["points_earned"]

        # Exhausting all 5 tries ends round as lost and resets streak
        game.start_round(conv, puzzle_id="ec_idiom_01")  # 画蛇添足
        for i in range(4):
            r = game.submit_guess(conv, f"乱猜{i}")
            assert r["finished"] is False
        last = game.submit_guess(conv, "最后一次乱猜")
        assert last["correct"] is False
        assert last["finished"] is True
        assert last["round"]["status"] == "lost"
        assert last["round"]["answer"] == "画蛇添足"
        assert last["streak"] == 0
        assert last["scoreboard"]["user_streak"] == 0
        assert last["scoreboard"]["best_user_streak"] == 2

    def test_user_hosts_strict_zero_leak_and_bot_guessing(self, tmp_path: Path) -> None:
        game = EmojiCharadesGame(tmp_path / "ec.json")
        conv = _priv("20001", "小明")

        # User creates puzzle via command format from spec
        reply = game.handle_command(
            conv,
            "出题 🐱🐟💤 答案 猫吃鱼睡觉 提示 吃饱了犯困 别名 小猫吃鱼睡觉",
        )
        assert "🐱🐟💤" in reply
        assert "猫吃鱼睡觉" not in reply
        assert "小猫吃鱼睡觉" not in reply

        # Bot view & context hint MUST strictly never leak answer, aliases, or unrevealed hint
        bot_status = game.get_status(conv, viewer="bot")
        active = bot_status["active_round"]
        assert active is not None
        assert active["mode"] == "user_hosts"
        assert active["answer_sealed"] is True
        assert "answer" not in active
        assert "aliases" not in active
        assert "hint" not in active

        ctx = game.build_context_hint(conv)
        assert "🐱🐟💤" in ctx
        assert "猫吃鱼睡觉" not in ctx
        assert "小猫吃鱼睡觉" not in ctx
        assert "吃饱了犯困" not in ctx

        # Admin view CAN inspect the answer
        admin_status = game.get_status(conv, viewer="admin")
        assert admin_status["active_round"]["answer"] == "猫吃鱼睡觉"

        # User chatting casually does NOT burn Bot's tries
        assert game.on_user_message(conv, "哈哈哈快猜猜看") == []
        assert game.get_status(conv)["active_round"]["tries_left"] == 5

        # Bot makes a wrong guess via natural reply
        ev_wrong = game.on_bot_reply(conv, "我猜是小猫钓鱼")
        assert len(ev_wrong) == 1
        assert ev_wrong[0]["event"] == "wrong_guess"
        assert ev_wrong[0]["tries_left"] == 4
        assert "answer" not in ev_wrong[0]["round"]
        assert "猫吃鱼睡觉" not in game.build_context_hint(conv)

        # Bot guesses right via natural reply mentioning alias
        ev_win = game.on_bot_reply(conv, "灵光一闪！难道是「小猫吃鱼睡觉」吗？")
        assert len(ev_win) == 1
        assert ev_win[0]["event"] == "won"
        assert ev_win[0]["correct"] is True
        assert ev_win[0]["round"]["answer"] == "猫吃鱼睡觉"
        assert ev_win[0]["scoreboard"]["bot_wins"] == 1
        assert ev_win[0]["scoreboard"]["bot_streak"] == 1

    def test_natural_language_and_conversation_isolation(self, tmp_path: Path) -> None:
        game = EmojiCharadesGame(tmp_path / "ec.json")
        priv_a = _priv("10001")
        priv_b = _priv("10002")
        grp_a = _group("999001", sender_id="10001", name="甲")
        grp_b = _group("999001", sender_id="10002", name="乙")

        game.start_round(priv_a, puzzle_id="ec_food_02")  # 珍珠奶茶
        game.start_round(grp_a, puzzle_id="ec_song_01")  # 晴天

        # Unrelated long chat & slash commands must NOT burn tries
        assert (
            game.on_user_message(
                priv_a,
                "今天天气真不错，我打算先去楼下散个步然后回家看看电影放松一下心情",
            )
            == []
        )
        assert game.on_user_message(priv_a, "/game emoji 状态") == []
        assert game.on_user_message(priv_a, "哈哈哈") == []
        assert game.get_status(priv_a)["active_round"]["tries_left"] == 5

        # Hint & natural guess in priv_a do not affect priv_b or group
        ev_hint = game.on_user_message(priv_a, "提示")
        assert len(ev_hint) == 1 and ev_hint[0]["event"] == "hint"
        assert game.get_status(priv_b)["active_round"] is None

        ev_win = game.on_user_message(priv_a, "我猜是珍珠奶茶！")
        assert len(ev_win) == 1 and ev_win[0]["event"] == "won"

        # Group members share canonical_key: grp_b solves round started by grp_a
        ev_grp_win = game.on_user_message(grp_b, "晴天")
        assert len(ev_grp_win) == 1 and ev_grp_win[0]["event"] == "won"
        assert game.get_status(grp_a)["active_round"] is None

        # Give up via natural message
        game.start_round(priv_b, puzzle_id="ec_meme_01")
        ev_giveup = game.on_user_message(priv_b, "放弃")
        assert len(ev_giveup) == 1 and ev_giveup[0]["answer"] == "上班摸鱼"

        # ASCII word-boundary guard: "super" must NOT falsely match alias "Up" (ec_movie_06)
        game.start_round(priv_b, puzzle_id="ec_movie_06")
        ev_super = game.on_user_message(priv_b, "super difficult puzzle")
        assert ev_super == []
        ev_up = game.on_user_message(priv_b, "Is it Up?")
        assert len(ev_up) == 1 and ev_up[0]["event"] == "won"

    def test_private_targets_strict_isolation(self, tmp_path: Path) -> None:
        game = EmojiCharadesGame(tmp_path / "ec.json")
        priv_target = _priv("10001")
        priv_other = _priv("20002")
        grp_same_sender = _group("888001", sender_id="10001")

        secret = game.save_custom_item(
            {
                "id": "inside_joke_01",
                "category": "日常梗",
                "emojis": "🌌🦊🍜✨",
                "answer": "星狐深夜拉面",
                "aliases": ["深夜拉面"],
                "hint": "只有咱俩懂的深夜暗号",
                "private_targets": ["10001"],
            }
        )
        global_custom = game.save_custom_item(
            {
                "id": "public_custom_01",
                "category": "美食",
                "emojis": "🍓🎂🕯️",
                "answer": "草莓蛋糕",
                "hint": "香甜水果奶油甜点",
                "private_targets": [],
            }
        )
        assert secret["private_targets"] == ["10001"]
        assert global_custom["private_targets"] == []

        # Visible to matching private chat
        ids_target = {p["id"] for p in game.list_puzzles(priv_target)}
        assert "inside_joke_01" in ids_target
        assert "public_custom_01" in ids_target
        rd = game.start_round(priv_target, puzzle_id="inside_joke_01")
        assert rd["emojis"] == "🌌🦊🍜✨"

        # Strictly invisible to other private chat, group chat (even same sender!), and None
        for forbidden_conv in (priv_other, grp_same_sender, None):
            ids = {p["id"] for p in game.list_puzzles(forbidden_conv)}
            assert "inside_joke_01" not in ids
            assert "public_custom_01" in ids

        for forbidden_conv in (priv_other, grp_same_sender):
            with pytest.raises(ValueError):
                game.start_round(forbidden_conv, puzzle_id="inside_joke_01")

        # Category counts do not leak private-scoped items to groups/other privates
        cnt_target = next(
            c["count"] for c in game.list_categories(priv_target) if c["category"] == "日常梗"
        )
        cnt_other = next(
            c["count"] for c in game.list_categories(priv_other) if c["category"] == "日常梗"
        )
        cnt_group = next(
            c["count"] for c in game.list_categories(grp_same_sender) if c["category"] == "日常梗"
        )
        assert cnt_target == cnt_other + 1
        assert cnt_group == cnt_other

    def test_admin_crud_tool_dispatch_and_persistence(self, tmp_path: Path) -> None:
        storage = tmp_path / "emoji_persist.json"
        game = EmojiCharadesGame(storage)
        conv = _priv("30001")

        # Save, update, verify overview
        saved = game.handle_admin_action(
            "save_custom_item",
            {
                "id": "adm_puz_1",
                "category": "电影",
                "emojis": "🧪🦖🌃",
                "answer": "哥斯拉",
                "aliases": "Godzilla,怪兽之王",
                "hint": "喷吐原子吐息的怪兽",
                "private_targets": "30001",
            },
        )["item"]
        assert saved["id"] == "adm_puz_1"
        assert saved["private_targets"] == ["30001"]

        # Play via tool dispatch
        started = game.handle_tool_action(conv, "start", {"puzzle_id": "adm_puz_1"})
        assert started["puzzle_id"] == "adm_puz_1"
        won = game.handle_tool_action(conv, "guess", {"guess": "godzilla"})
        assert won["correct"] is True

        overview = game.get_admin_overview()
        assert overview["game_id"] == "emoji_charades"
        assert overview["stats"]["custom_puzzles"] == 1
        assert overview["stats"]["user_wins"] == 1
        assert len(overview["custom_puzzles"]) == 1
        assert len(overview["conversations"]) == 1
        assert game.admin_detail()["stats"] == overview["stats"]

        # Reload from disk into a fresh instance
        reloaded = EmojiCharadesGame(storage)
        assert "adm_puz_1" in {p["id"] for p in reloaded.list_puzzles(conv)}
        assert reloaded.get_scoreboard(conv)["user_wins"] == 1
        assert reloaded.get_scoreboard(conv)["user_streak"] == 1

        # Reset conversation & delete custom item
        reset_res = reloaded.reset_conversation(conv.canonical_key)
        assert reset_res["reset"] is True
        assert reloaded.get_scoreboard(conv)["rounds_played"] == 0

        assert reloaded.delete_custom_item("adm_puz_1") is True
        assert "adm_puz_1" not in {p["id"] for p in reloaded.list_puzzles(conv)}

        # Disabled game blocks play via check_allowed
        reloaded.configure({"allow_group": False})
        with pytest.raises(PermissionError):
            reloaded.start_round(_group("777"))

        # Invalid/idle slash commands return friendly warning text instead of raw ValueError
        idle_conv = _priv("39999")
        assert reloaded.handle_command(idle_conv, "猜").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "提示").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "放弃").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "开始 不存在的分类").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "未知不存在分类").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "出题 只有谜面").startswith("⚠️")


# ======================================================================
# DailyQuestGame Tests
# ======================================================================


class TestDailyQuestGame:
    def test_contract_and_builtin_pools(self, tmp_path: Path) -> None:
        game = DailyQuestGame(tmp_path / "daily_quest.json")
        assert isinstance(game, BaseChatGame)
        assert game.descriptor.game_id == "daily_quest"
        assert game.descriptor.supports_two_way is True

        registry = ChatGameRegistry(tmp_path / "meta.json")
        registry.register(game)
        assert registry.get("daily_quest") is game

        # 36+ wholesome built-in quests across all 4 categories
        assert len(BUILTIN_DAILY_QUESTS) >= 36
        q_ids = [q["id"] for q in BUILTIN_DAILY_QUESTS]
        assert len(q_ids) == len(set(q_ids))
        assert set(QUEST_CATEGORIES).issubset({q["category"] for q in BUILTIN_DAILY_QUESTS})
        for q in BUILTIN_DAILY_QUESTS:
            assert q["title"].strip()
            assert q["description"].strip()
            assert 1 <= int(q["stars"]) <= 5

        # Built-in rewards include expected core rewards + coupon_hook metadata
        r_ids = [r["id"] for r in BUILTIN_STARLIGHT_REWARDS]
        assert len(r_ids) == len(set(r_ids))
        r_names = {r["name"] for r in BUILTIN_STARLIGHT_REWARDS}
        assert "指定今晚聊天人设主题" in r_names
        assert "免除一次禁词惩罚" in r_names
        assert "兑换一张自定义特权卡" in r_names
        for rw in BUILTIN_STARLIGHT_REWARDS:
            assert rw["cost_stars"] >= 1
            assert isinstance(rw["coupon_hook"], dict)

    def test_daily_draw_streaks_mutual_assign_decline_and_persona_autonomy(
        self, tmp_path: Path
    ) -> None:
        game = DailyQuestGame(tmp_path)
        conv = _priv("50001", "阿星")

        # Idle conversation produces empty context hint
        assert game.build_context_hint(conv) == ""

        # Draw daily quest on Day 1 (date-locked)
        d1 = game.draw_daily_quest(conv, today="2026-05-01")
        assert d1["already_drawn"] is False
        q1 = d1["quest"]
        assert q1["quest_type"] == "daily"

        d1_again = game.draw_daily_quest(conv, today="2026-05-01")
        assert d1_again["already_drawn"] is True
        assert d1_again["quest"]["quest_uid"] == q1["quest_uid"]

        # Complete Day 1 quest -> stars awarded, stamp=1, streak=1
        c1 = game.complete_quest(conv, q1["quest_uid"], today="2026-05-01", note="完成超棒")
        assert c1["stars_awarded"] == q1["stars"]
        assert c1["stars_balance"] == q1["stars"]
        assert c1["stamps"] == 1
        assert c1["streak_days"] == 1
        assert c1["best_streak_days"] == 1

        # Drawing again on same day reports already completed today; force_new draws extra
        d1_post = game.draw_daily_quest(conv, today="2026-05-01")
        assert d1_post["already_completed_today"] is True
        extra = game.draw_daily_quest(conv, today="2026-05-01", force_new=True)
        assert extra["already_drawn"] is False
        assert extra["quest"]["quest_uid"] != q1["quest_uid"]

        # Complete extra quest on Day 2 -> consecutive streak becomes 2
        c2 = game.complete_quest(conv, extra["quest"]["quest_uid"], today="2026-05-02")
        assert c2["stamps"] == 2
        assert c2["streak_days"] == 2
        assert c2["best_streak_days"] == 2

        # User assigns custom quest to Bot (validates stars 1..5)
        with pytest.raises(ValueError):
            game.assign_quest(conv, "无效星级", stars=6)
        with pytest.raises(ValueError):
            game.assign_quest(conv, "零星任务", stars=0)

        assigned = game.assign_quest(
            conv,
            "深夜讲一个冷笑话",
            description="讲一个越冷越好的冷笑话把我冻醒",
            stars=4,
            issuer="user",
            today="2026-05-05",
        )
        aq = assigned["quest"]
        assert aq["issuer"] == "user"
        assert aq["assignee"] == "bot"
        assert aq["stars"] == 4
        assert "人设自主权" in assigned["narration_hint"]

        # Context hint MUST include active quest, star balance, AND persona autonomy note
        ctx = game.build_context_hint(conv)
        assert "深夜讲一个冷笑话" in ctx
        assert f"{c2['stars_balance']}★" in ctx
        assert "人设自主权" in ctx
        assert "婉拒" in ctx

        # Bot playfully declines an inappropriate quest -> zero stars awarded, logged
        bad_q = game.assign_quest(
            conv,
            "离谱过界要求",
            stars=5,
            issuer="user",
            today="2026-05-05",
        )["quest"]
        dec = game.decline_quest(
            conv,
            bad_q["quest_uid"],
            actor="bot",
            reason="这个有点超出我的傲娇人设底线啦，换个轻松点的吧！",
        )
        assert dec["declined"]["status"] == "declined"
        assert dec["stars_balance"] == c2["stars_balance"]

        # Complete the good user quest on Day 5 (after a gap -> streak resets to 1, best stays 2)
        c3 = game.complete_quest(conv, "冷笑话", today="2026-05-05")
        assert c3["stars_awarded"] == 4
        assert c3["stars_balance"] == c2["stars_balance"] + 4
        assert c3["streak_days"] == 1
        assert c3["best_streak_days"] == 2

        st = game.list_quests(conv)
        assert len(st["active_quests"]) == 0
        assert len(st["recent_completed"]) == 3
        assert len(st["recent_declined"]) == 1

    def test_star_ledger_reward_redemption_and_coupon_pouch_integration(
        self, tmp_path: Path
    ) -> None:
        game = DailyQuestGame(tmp_path / "dq.json")
        pouch = CouponPouchGame(tmp_path / "pouch.json")
        conv = _priv("60001")

        # Insufficient stars fails cleanly without mutating ledger
        with pytest.raises(ValueError, match="星光余额不足"):
            game.redeem_reward(conv, "免除一次禁词惩罚")
        assert game.list_quests(conv)["stars"] == 0

        # Earn 9 stars via two quests (5★ + 4★)
        q1 = game.assign_quest(conv, "写一段古风赞美", stars=5, issuer="bot")["quest"]
        game.complete_quest(conv, q1["quest_uid"])
        q2 = game.assign_quest(conv, "分享今日歌单", stars=4, issuer="bot")["quest"]
        game.complete_quest(conv, q2["quest_uid"])
        assert game.list_quests(conv)["stars"] == 9

        # Redeem rw_taboo_shield (4★) -> 5★ left, clean coupon_grant_payload hook
        res = game.redeem_reward(conv, "免除一次禁词惩罚", holder="user", note="留着防踩雷")
        assert res["cost_stars"] == 4
        assert res["stars_balance"] == 5
        payload = res["coupon_grant_payload"]
        assert payload is not None
        assert payload["coupon_id_or_name"] == "cpn_coquetry_shield"
        assert payload["source"] == "daily_quest_reward"
        assert payload["reward_id"] == "rw_taboo_shield"

        # Seamless integration with CouponPouchGame.grant()
        granted = pouch.grant(
            conv,
            payload["coupon_id_or_name"],
            holder=payload["holder"],
            custom_desc=payload["custom_desc"],
            rarity=payload["rarity"],
        )
        assert granted["granted"]["coupon_id"] == "cpn_coquetry_shield"
        assert pouch.list_pouch(conv)["user_count"] == 1

        # Ledger records total earned, spent, and redemption history
        st = game.list_quests(conv)
        assert st["stars"] == 5
        assert st["total_stars_earned"] == 9
        assert st["total_stars_spent"] == 4
        assert len(st["recent_redemptions"]) == 1
        assert st["recent_redemptions"][0]["reward_id"] == "rw_taboo_shield"

    def test_private_targets_strict_isolation_for_quests_and_rewards(
        self, tmp_path: Path
    ) -> None:
        game = DailyQuestGame(tmp_path / "dq.json")
        priv_a = _priv("10001")
        priv_b = _priv("20002")
        grp_same_sender = _group("555001", sender_id="10001")

        secret_q = game.save_custom_item(
            {
                "id": "priv_quest_only",
                "item_type": "quest",
                "category": "心动夸夸",
                "title": "专属星空语音暗语",
                "description": "只有我们私聊才有的秘密星光任务",
                "stars": 5,
                "private_targets": ["10001"],
            }
        )
        secret_rw = game.save_custom_item(
            {
                "id": "priv_reward_only",
                "item_type": "reward",
                "name": "私聊限定专属星愿券",
                "description": "仅对 10001 私聊开放的隐藏奖励",
                "cost_stars": 3,
                "reward_type": "coupon",
                "private_targets": ["10001"],
            }
        )
        public_rw = game.save_custom_item(
            {
                "id": "pub_reward_all",
                "item_type": "reward",
                "name": "全服通用下午茶推荐",
                "description": "所有会话可见",
                "cost_stars": 2,
                "private_targets": [],
            }
        )
        assert secret_q["private_targets"] == ["10001"]
        assert secret_rw["private_targets"] == ["10001"]
        assert public_rw["private_targets"] == []

        # Visible to priv_a
        assert "priv_quest_only" in {q["id"] for q in game.list_quest_pool(priv_a)}
        assert "priv_reward_only" in {r["id"] for r in game.list_rewards(priv_a)}
        drawn_a = game.draw_daily_quest(priv_a, quest_id="priv_quest_only")
        assert drawn_a["quest"]["source_id"] == "priv_quest_only"
        game.complete_quest(priv_a, drawn_a["quest"]["quest_uid"])
        red_a = game.redeem_reward(priv_a, "priv_reward_only")
        assert red_a["redemption"]["reward_id"] == "priv_reward_only"
        assert red_a["stars_balance"] == 2

        # Strictly invisible & unredeemable in priv_b, group chat (even same sender!), and None
        for forbidden in (priv_b, grp_same_sender, None):
            assert "priv_quest_only" not in {q["id"] for q in game.list_quest_pool(forbidden)}
            assert "priv_reward_only" not in {r["id"] for r in game.list_rewards(forbidden)}
            assert "pub_reward_all" in {r["id"] for r in game.list_rewards(forbidden)}

        for forbidden in (priv_b, grp_same_sender):
            game.adjust_stars(forbidden, 20)
            with pytest.raises(ValueError):
                game.draw_daily_quest(forbidden, quest_id="priv_quest_only")
            with pytest.raises(ValueError):
                game.redeem_reward(forbidden, "priv_reward_only")
            with pytest.raises(ValueError):
                game.redeem_reward(forbidden, "私聊限定专属星愿券")
        # Context hint in unauthorized conv MUST NEVER mention private reward
        for forbidden in (priv_b, grp_same_sender):
            assert "私聊限定专属星愿券" not in game.build_context_hint(forbidden)

        # Multi-target string & full session key private_targets
        priv_c = _priv("30003")
        game.save_custom_item(
            {
                "id": "multi_priv_rw",
                "item_type": "reward",
                "name": "双人私聊秘密茶会",
                "cost_stars": 1,
                "private_targets": f"{priv_a.canonical_key}, 30003",
            }
        )
        assert "multi_priv_rw" in {r["id"] for r in game.list_rewards(priv_a)}
        assert "multi_priv_rw" in {r["id"] for r in game.list_rewards(priv_c)}
        assert "multi_priv_rw" not in {r["id"] for r in game.list_rewards(priv_b)}
        assert "multi_priv_rw" not in {r["id"] for r in game.list_rewards(grp_same_sender)}

        # Declining a daily quest allows drawing a replacement that stays date-locked
        d_first = game.draw_daily_quest(priv_c, today="2026-06-01")
        game.decline_quest(priv_c, d_first["quest"]["quest_uid"], actor="user")
        d_repl = game.draw_daily_quest(priv_c, today="2026-06-01")
        assert d_repl["already_drawn"] is False
        d_repl_again = game.draw_daily_quest(priv_c, today="2026-06-01")
        assert d_repl_again["already_drawn"] is True
        assert d_repl_again["quest"]["quest_uid"] == d_repl["quest"]["quest_uid"]

    def test_commands_tool_admin_crud_and_persistence(self, tmp_path: Path) -> None:
        storage = tmp_path / "dq_persist.json"
        game = DailyQuestGame(storage)
        conv = _priv("70001")
        other_conv = _priv("70002")

        # Chat command flow
        help_txt = game.handle_command(conv, "帮助")
        assert "日常心动悬赏" in help_txt
        pub_txt = game.handle_command(conv, "发布 夸我三句 | 用古风认真夸三句 5星")
        assert "夸我三句" in pub_txt
        stamp_txt = game.handle_command(conv, "打卡 夸我三句")
        assert "+5★" in stamp_txt
        shop_txt = game.handle_command(conv, "商店")
        assert "5★" in shop_txt
        redeem_txt = game.handle_command(conv, "兑换 花式夸夸")
        assert "消耗 3★" in redeem_txt

        # Conversation isolation: other_conv has 0 stars
        assert game.list_quests(conv)["stars"] == 2
        assert game.list_quests(other_conv)["stars"] == 0

        # Admin CRUD (unified save_custom_item auto-detects quest vs reward)
        q_saved = game.handle_admin_action(
            "save_custom_item",
            {"id": "adm_q1", "title": "管理台自定义悬赏", "description": "测试任务", "stars": 3},
        )["item"]
        r_saved = game.handle_admin_action(
            "save_custom_item",
            {"id": "adm_r1", "name": "管理台自定义奖励", "cost_stars": 4},
        )["item"]
        assert q_saved["item_type"] == "quest"
        assert r_saved["item_type"] == "reward"

        adj = game.handle_admin_action(
            "adjust_stars", {"conversation_key": conv.canonical_key, "delta": 6}
        )
        assert adj["result"]["after"] == 8

        overview = game.get_admin_overview()
        assert overview["game_id"] == "daily_quest"
        assert overview["stats"]["custom_quests"] == 1
        assert overview["stats"]["custom_rewards"] == 1
        assert len(overview["custom_items"]) == 2
        assert game.admin_detail()["stats"] == overview["stats"]

        # Reload from disk into a fresh instance
        reloaded = DailyQuestGame(storage)
        assert reloaded.list_quests(conv)["stars"] == 8
        assert "adm_q1" in {q["id"] for q in reloaded.list_quest_pool(conv)}
        assert "adm_r1" in {r["id"] for r in reloaded.list_rewards(conv)}

        # Tool dispatch
        t_shop = reloaded.handle_tool_action(conv, "rewards", {})
        assert t_shop["stars"] == 8
        t_red = reloaded.handle_tool_action(conv, "redeem", {"query": "adm_r1"})
        assert t_red["stars_balance"] == 4

        # Delete items & reset conversation
        assert reloaded.delete_custom_item("adm_q1") is True
        assert reloaded.delete_custom_item("adm_r1") is True
        assert "adm_q1" not in {q["id"] for q in reloaded.list_quest_pool(conv)}
        assert "adm_r1" not in {r["id"] for r in reloaded.list_rewards(conv)}

        reset_res = reloaded.reset_conversation(conv)
        assert reset_res["reset"] is True
        assert reloaded.list_quests(conv)["stars"] == 0
        assert reloaded.list_quests(conv)["stamps"] == 0

        # Invalid/idle slash commands return friendly warning text instead of raw ValueError
        idle_conv = _priv("79999")
        assert reloaded.handle_command(idle_conv, "打卡").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "婉拒").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "兑换 不存在的奖励").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "发布 ").startswith("⚠️")
        assert reloaded.handle_command(idle_conv, "不存在的分类").startswith("⚠️")

        # Disabled private scope rejects tool call
        reloaded.configure({"allow_private": False})
        with pytest.raises(PermissionError):
            reloaded.draw_daily_quest(conv)
