"""Comprehensive tests for all 7 chat-native games, private-target scoping,
unified LLM tool, AstrBot 4.28.2+ passive hooks, admin APIs, and chat commands.
"""

from __future__ import annotations

import asyncio
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from astrbot.core.message.message_event_result import (
    MessageEventResult,
    ResultContentType,
)
from astrbot_plugin_game_companion.chat_games import (
    ChatConversation,
    ChatGameRegistry,
    is_target_visible,
    normalize_private_targets,
)
from astrbot_plugin_game_companion.chat_games_v20 import create_v20_chat_games
from astrbot_plugin_game_companion.coupon_pouch import CouponPouchGame
from astrbot_plugin_game_companion.daily_fortune import DailyFortuneGame
from astrbot_plugin_game_companion.fate_dice import FateDiceGame
from astrbot_plugin_game_companion.main import (
    CHAT_GAME_IDS,
    GameCompanionPlugin,
    _PASSIVE_CHAT_GAME_PLUGINS,
    _PassiveChatGameWatcherFilter,
)
from astrbot_plugin_game_companion.match_recap import MatchRecapStore
from astrbot_plugin_game_companion.room_manager import RoomManager
from astrbot_plugin_game_companion.secret_capsule import SecretCapsuleGame
from astrbot_plugin_game_companion.surprise_box import SurpriseBoxGame
from astrbot_plugin_game_companion.taboo_trap import TabooTrapGame
from astrbot_plugin_game_companion.telepathy_sync import TelepathySyncGame


class _FakeEvent:
    def __init__(
        self,
        *,
        session_id: str = "aiocqhttp:FriendMessage:10001",
        platform_id: str = "aiocqhttp",
        group_id: str = "",
        sender_id: str = "10001",
        sender_name: str = "星旅人",
        message_str: str = "",
        is_at_or_wake_command: bool = True,
        result: MessageEventResult | None = None,
    ) -> None:
        self.unified_msg_origin = session_id
        self._platform_id = platform_id
        self._group_id = group_id
        self._sender_id = sender_id
        self._sender_name = sender_name
        self.message_str = message_str
        self.is_at_or_wake_command = is_at_or_wake_command
        self._extras: dict[str, object] = {}
        self._result = result
        self.sent_messages: list[object] = []

    def get_platform_id(self) -> str:
        return self._platform_id

    def get_group_id(self) -> str:
        return self._group_id

    def get_sender_id(self) -> str:
        return self._sender_id

    def get_sender_name(self) -> str:
        return self._sender_name

    def plain_result(self, text: str) -> str:
        return text

    def get_extra(self, key: str, default: object = None) -> object:
        return self._extras.get(key, default)

    def set_extra(self, key: str, value: object) -> None:
        self._extras[key] = value

    def get_result(self) -> MessageEventResult | None:
        return self._result

    async def send(self, msg: object) -> None:
        self.sent_messages.append(msg)


def _make_full_plugin(tmp_path: Path) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.config = {}
    plugin.data_dir = tmp_path
    plugin.manager = RoomManager()
    plugin.recap_store = MatchRecapStore(tmp_path / "match_recaps.json")
    plugin._settings_lock = asyncio.Lock()
    plugin.chat_games = ChatGameRegistry(tmp_path / "chat_games_meta.json")
    plugin.surprise_box = SurpriseBoxGame(tmp_path / "surprise_boxes.json")
    plugin.taboo_trap = TabooTrapGame(tmp_path / "taboo_traps.json")
    plugin.coupon_pouch = CouponPouchGame(tmp_path / "coupon_pouch.json")
    plugin.daily_fortune = DailyFortuneGame(tmp_path / "daily_fortune.json")
    plugin.telepathy_sync = TelepathySyncGame(tmp_path / "telepathy_sync.json")
    plugin.fate_dice = FateDiceGame(tmp_path / "fate_dice.json")
    plugin.secret_capsule = SecretCapsuleGame(tmp_path / "secret_capsules.json")
    for game in (
        plugin.surprise_box,
        plugin.taboo_trap,
        plugin.coupon_pouch,
        plugin.daily_fortune,
        plugin.telepathy_sync,
        plugin.fate_dice,
        plugin.secret_capsule,
        *create_v20_chat_games(tmp_path, strict=True),
    ):
        setattr(plugin, game.descriptor.game_id, game)
        plugin.chat_games.register(game)
    plugin._apply_chat_games_settings_runtime()
    return plugin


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
# 1. Core mechanics, spoiler isolation & persistence across all 6 new games
# ---------------------------------------------------------------------------


def test_taboo_trap_core_spoiler_isolation_and_persistence(tmp_path: Path) -> None:
    storage = tmp_path / "taboo_traps.json"
    game = TabooTrapGame(storage)
    conv = _conv_private_a()

    view = game.start_round(
        conv,
        mode="mutual",
        custom_bot_word="奶茶",
        custom_user_word="晚安",
        penalty="夸夸三连",
        viewer="bot",
    )
    assert game.has_active_round(conv) is True
    assert view["user_word"] == "晚安"
    assert "bot_word" not in view
    assert "奶茶" not in json.dumps(view, ensure_ascii=False)

    u_view = game.user_view(conv)["active_round"]
    assert u_view is not None
    assert u_view["bot_word"] == "奶茶"
    assert "user_word" not in u_view
    assert "晚安" not in json.dumps(u_view, ensure_ascii=False)

    # Command text is ignored
    assert game.inspect_message(conv, speaker="user", text="/game 晚安") == []
    # Non-matching text increments turns_checked without detonating
    assert game.inspect_message(conv, speaker="bot", text="今天天气真好") == []

    # Reload from disk and verify active round persisted
    reloaded = TabooTrapGame(storage)
    assert reloaded.has_active_round(conv) is True
    hits = reloaded.inspect_message(conv, speaker="bot", text="好想喝一杯奶茶呀")
    assert len(hits) == 1
    assert hits[0]["victim"] == "bot"
    assert hits[0]["word"] == "奶茶"
    assert hits[0]["penalty"] == "夸夸三连"
    assert reloaded.has_active_round(conv) is False

    # Cancel active round
    reloaded.start_round(conv, mode="user_sets_bot", custom_bot_word="摸鱼", viewer="user")
    assert reloaded.has_active_round(conv) is True
    cancelled = reloaded.cancel_round(conv)
    assert cancelled["cancelled"] is True
    assert reloaded.has_active_round(conv) is False


def test_coupon_pouch_gacha_pity_redeem_grant_and_persistence(tmp_path: Path) -> None:
    storage = tmp_path / "coupon_pouch.json"
    game = CouponPouchGame(storage)
    conv = _conv_private_a()

    # Draw 10 times (2 x 5): guarantees at least 1 SSR within 10 pulls
    r1 = game.draw(conv, holder="user", count=5)
    r2 = game.draw(conv, holder="user", count=5)
    all_drawn = r1["drawn"] + r2["drawn"]
    assert len(all_drawn) == 10
    assert any(item["rarity"] in {"rare", "ssr"} for item in r1["drawn"])
    assert any(item["rarity"] == "ssr" for item in all_drawn)

    # Grant a custom coupon to bot & verify reload
    granted = game.grant(
        conv,
        "限定摸头金券",
        holder="bot",
        custom_desc="允许 Bot 得意讨一次夸奖",
        rarity="ssr",
    )
    uid = granted["granted"]["coupon_uid"]

    reloaded = CouponPouchGame(storage)
    pouch_bot = reloaded.list_pouch(conv, holder="bot")
    assert pouch_bot["total_count"] == 1
    assert pouch_bot["items"][0]["coupon_uid"] == uid

    # Redeem by partial name
    redeemed = reloaded.redeem(conv, "摸头", holder="bot", note="现在就要")
    assert redeemed["redeemed"]["coupon_uid"] == uid
    assert redeemed["remaining_count"] == 0

    # Remove a user coupon item directly
    first_user_uid = reloaded.list_pouch(conv, holder="user")["items"][0]["coupon_uid"]
    assert reloaded.remove_pouch_item(conv.canonical_key, first_user_uid) is True
    assert reloaded.list_pouch(conv, holder="user")["total_count"] == 9


def test_daily_fortune_date_lock_reroll_duo_and_streak(tmp_path: Path) -> None:
    storage = tmp_path / "daily_fortune.json"
    game = DailyFortuneGame(storage, allow_reroll=True)
    conv = _conv_private_a()

    d1 = game.draw_daily(conv, holder="user", today="2026-12-10")
    assert d1["already_drawn"] is False
    d1_repeat = game.draw_daily(conv, holder="user", today="2026-12-10")
    assert d1_repeat["already_drawn"] is True
    assert d1_repeat["record"]["slip"]["id"] == d1["record"]["slip"]["id"]

    # Reroll once allowed, second reroll blocked
    d1_reroll = game.draw_daily(conv, holder="user", reroll=True, today="2026-12-10")
    assert d1_reroll["rerolled"] is True
    assert d1_reroll["record"]["slip"]["id"] != d1["record"]["slip"]["id"]
    with pytest.raises(ValueError, match="唯一一次重抽"):
        game.draw_daily(conv, holder="user", reroll=True, today="2026-12-10")

    # Duo fortune is deterministic for the same day
    duo_a = game.duo_fortune(conv, today="2026-12-10")
    duo_b = game.duo_fortune(conv, today="2026-12-10")
    assert 60 <= duo_a["resonance_score"] <= 100
    assert duo_a["resonance_score"] == duo_b["resonance_score"]
    assert duo_a["duo_blessing"] == duo_b["duo_blessing"]
    assert duo_a["shared_quest"] == duo_b["shared_quest"]

    # Consecutive streak tracking across reload
    q1 = game.complete_quest(conv, holder="user", today="2026-12-10")
    assert q1["streak"] == 1
    reloaded = DailyFortuneGame(storage, allow_reroll=False)
    reloaded.draw_daily(conv, holder="user", today="2026-12-11")
    with pytest.raises(PermissionError, match="已关闭"):
        reloaded.draw_daily(conv, holder="user", reroll=True, today="2026-12-11")
    q2 = reloaded.complete_quest(conv, holder="user", today="2026-12-11")
    assert q2["streak"] == 2
    assert q2["best_streak"] == 2

    # Gap resets streak to 1 while keeping best_streak
    reloaded.draw_daily(conv, holder="user", today="2026-12-15")
    q3 = reloaded.complete_quest(conv, holder="user", today="2026-12-15")
    assert q3["streak"] == 1
    assert q3["best_streak"] == 2


def test_telepathy_sync_commit_reveal_spoiler_isolation(tmp_path: Path) -> None:
    storage = tmp_path / "telepathy_sync.json"
    game = TelepathySyncGame(storage)
    conv = _conv_private_a()

    # Bot starts and commits secretly
    committed = game.start_and_commit(
        conv,
        side="bot",
        answer="A",
        reason="直觉选热奶茶",
        custom_question="下雪天喝什么？",
        options=["热奶茶", "冰美式"],
    )
    assert committed["status"] == "committed"
    assert committed["waiting_for"] == "user"

    # User status view NEVER sees bot's secret answer
    user_status = game.status(conv, viewer="user")
    assert user_status["has_active_round"] is True
    assert "热奶茶" not in json.dumps(
        {k: v for k, v in user_status["active_round"].items() if k != "options"},
        ensure_ascii=False,
    )
    assert "your_answer" not in user_status["active_round"]

    # Reload and reveal with user's matching answer -> streak 1, score 100
    reloaded = TelepathySyncGame(storage)
    reveal = reloaded.reveal_with_user(conv, answer="热奶茶", reason="暖呼呼")
    assert reveal["status"] == "revealed"
    assert reveal["matched"] is True
    assert reveal["score"] == 100
    assert reveal["streak"] == 1

    # Reverse flow: user commits first via admin seal_user_commit, bot status NEVER leaks user answer
    res = reloaded.handle_admin_action(
        "seal_user_commit",
        {
            "scope": "private",
            "session_id": conv.session_id,
            "custom_question": "周末去哪玩？",
            "options": ["海边", "山顶"],
            "answer": "海边",
            "force_new": True,
        },
    )
    assert res["result"]["status"] == "committed"
    bot_status = reloaded.status(conv, viewer="bot")
    assert bot_status["active_round"]["user_committed"] is True
    assert "your_answer" not in bot_status["active_round"]
    assert "海边" not in json.dumps(
        {k: v for k, v in bot_status["active_round"].items() if k != "options"},
        ensure_ascii=False,
    )


def test_fate_dice_expressions_events_and_persistence(tmp_path: Path) -> None:
    storage = tmp_path / "fate_dice.json"
    game = FateDiceGame(storage)
    conv = _conv_private_a()

    coin = game.roll(conv, expr="硬币", reason="今晚点不点奶茶")
    assert coin["kind"] == "coin"
    assert coin["outcome"] in {"正面", "反面"}

    fate = game.roll(conv, expr="fate", reason="奇遇走向")
    assert fate["kind"] == "fate"
    assert fate["outcome"]

    dnd = game.roll(conv, expr="2d6+3", reason="检定", with_event=True, genre="sweet")
    assert dnd["kind"] == "dice"
    assert len(dnd["rolls"]) == 2
    assert dnd["total"] == sum(dnd["rolls"]) + 3
    assert dnd["event"] is not None
    assert dnd["event"]["genre"] == "sweet"

    # Persistence of history
    reloaded = FateDiceGame(storage)
    hist = reloaded.get_history(conv, limit=10)
    assert len(hist) == 3


def test_secret_capsule_keyword_timer_spoiler_and_persistence(tmp_path: Path) -> None:
    storage = tmp_path / "secret_capsules.json"
    game = SecretCapsuleGame(storage)
    conv = _conv_private_a()

    # Seal a user-authored keyword capsule (default trigger_on="bot")
    rec_kw = game.seal_capsule(
        conv,
        content="秘密表扬：你今天特别靠谱！",
        author_role="user",
        title="晚安彩蛋",
        trigger_keywords=["晚安", "好梦"],
        now=1000.0,
    )
    assert rec_kw["trigger_on"] == "bot"
    assert "秘密表扬" not in json.dumps(rec_kw, ensure_ascii=False)
    assert "晚安" not in json.dumps(rec_kw.get("trigger_keywords", ""), ensure_ascii=False)
    assert game.has_active_capsules(conv) is True

    # Spoiler-free listing for bot & user
    bot_list = game.list_capsules(conv, viewer="bot")
    assert bot_list["sealed_count"] == 1
    dumped = json.dumps(bot_list, ensure_ascii=False)
    assert "秘密表扬" not in dumped
    assert "好梦" not in dumped

    # User saying keyword does NOT trigger trigger_on="bot" capsule
    assert game.inspect_message(conv, speaker="user", text="晚安啦", now=1010.0) == []

    # Reload and trigger when Bot says the keyword
    reloaded = SecretCapsuleGame(storage)
    hits = reloaded.inspect_message(conv, speaker="bot", text="祝你好梦呀", now=1020.0)
    assert len(hits) == 1
    assert "秘密表扬" in hits[0]["content"]
    assert "好梦" in hits[0]["trigger_reason"]
    assert reloaded.has_active_capsules(conv) is False

    # Timer capsule unlocks when due
    rec_timer = reloaded.seal_capsule(
        conv,
        content="30分钟后的喝水提醒！",
        author_role="bot",
        title="定时胶囊",
        delay_minutes=30,
        now=2000.0,
    )
    assert reloaded.open_due(conv, now=2500.0) == []
    due = reloaded.open_due(conv, now=3805.0)
    assert len(due) == 1
    assert due[0]["capsule_id"] == rec_timer["capsule_id"]
    assert "喝水提醒" in due[0]["content"]


# ---------------------------------------------------------------------------
# 2. Strict private_targets isolation across ALL 6 customizable games
# ---------------------------------------------------------------------------


def test_private_targets_strict_isolation_across_all_six_customizable_games(
    tmp_path: Path,
) -> None:
    conv_a = _conv_private_a()
    conv_b = _conv_private_b()
    conv_g = _conv_group()
    target_a = [conv_a.canonical_key]

    # Helper contract sanity
    assert normalize_private_targets("10001, 10001\n20002") == ["10001", "20002"]
    assert is_target_visible(target_a, conv_a) is True
    assert is_target_visible(target_a, conv_b) is False
    assert is_target_visible(target_a, conv_g) is False
    assert is_target_visible(target_a, None) is False

    # (1) SurpriseBoxGame: private pool AND private entry inside global pool
    box = SurpriseBoxGame(tmp_path / "boxes.json")
    box.save_custom_pool(
        {
            "pool_id": "secret_pool_a",
            "name": "A专属暗盒",
            "mode": "simple",
            "private_targets": target_a,
            "entries": [{"title": "只给A看的秘密礼物"}],
        }
    )
    box.save_custom_pool(
        {
            "pool_id": "mixed_pool",
            "name": "混合词条池",
            "mode": "simple",
            "entries": [
                {"title": "所有人都可见的词条"},
                {"title": "仅A可见的私密词条", "private_targets": target_a},
            ],
        }
    )
    pools_a = {p["pool_id"] for p in box.list_pools(conv=conv_a)}
    pools_b = {p["pool_id"] for p in box.list_pools(conv=conv_b)}
    pools_g = {p["pool_id"] for p in box.list_pools(conv=conv_g)}
    assert "secret_pool_a" in pools_a
    assert "secret_pool_a" not in pools_b
    assert "secret_pool_a" not in pools_g
    # Drawing from mixed_pool in group/private_b NEVER picks private-A entry
    for other_conv in (conv_b, conv_g):
        for _ in range(15):
            opened = box.quick_open(other_conv, theme="mixed_pool")
            assert opened["title"] == "所有人都可见的词条"

    # (2) TabooTrapGame: private custom word + private custom penalty
    taboo = TabooTrapGame(tmp_path / "taboo.json")
    taboo.save_custom_word(
        {"id": "cw_priv_a", "word": "仅A口头禅", "category": "private_only_cat", "private_targets": target_a}
    )
    taboo.save_custom_penalty(
        {"id": "cp_priv_a", "text": "仅A专属惩罚", "private_targets": target_a}
    )
    assert any(w["id"] == "cw_priv_a" for w in taboo._visible_words_locked(conv_a))
    assert all(w["id"] != "cw_priv_a" for w in taboo._visible_words_locked(conv_b))
    assert all(w["id"] != "cw_priv_a" for w in taboo._visible_words_locked(conv_g))
    assert any(p["id"] == "cp_priv_a" for p in taboo._visible_penalties_locked(conv_a))
    assert all(p["id"] != "cp_priv_a" for p in taboo._visible_penalties_locked(conv_b))
    assert all(p["id"] != "cp_priv_a" for p in taboo._visible_penalties_locked(conv_g))

    # (3) CouponPouchGame: private custom coupon
    coupon = CouponPouchGame(tmp_path / "coupon.json")
    coupon.save_custom_coupon(
        {
            "id": "cc_priv_a",
            "name": "仅A专属免单券",
            "description": "私聊A限定",
            "rarity": "ssr",
            "private_targets": target_a,
        }
    )
    assert any(c["id"] == "cc_priv_a" for c in coupon.catalog(conv_a))
    assert all(c["id"] != "cc_priv_a" for c in coupon.catalog(conv_b))
    assert all(c["id"] != "cc_priv_a" for c in coupon.catalog(conv_g))
    assert all(c["id"] != "cc_priv_a" for c in coupon.catalog(None))

    # (4) DailyFortuneGame: private custom slip
    fortune = DailyFortuneGame(tmp_path / "fortune.json")
    fortune.save_custom_slip(
        {
            "id": "cs_priv_a",
            "tier": "SSR隐藏金签",
            "title": "A专属星辰签",
            "private_targets": target_a,
        }
    )
    assert any(s["id"] == "cs_priv_a" for s in fortune.visible_slips(conv_a))
    assert all(s["id"] != "cs_priv_a" for s in fortune.visible_slips(conv_b))
    assert all(s["id"] != "cs_priv_a" for s in fortune.visible_slips(conv_g))
    assert all(s["id"] != "cs_priv_a" for s in fortune.visible_slips(None))

    # (5) TelepathySyncGame: private custom prompt
    telepathy = TelepathySyncGame(tmp_path / "telepathy.json")
    telepathy.save_custom_prompt(
        {
            "id": "tp_priv_a",
            "category": "companion",
            "question": "只有A知道的暗号问题？",
            "private_targets": target_a,
        }
    )
    assert any(p["id"] == "tp_priv_a" for p in telepathy.visible_prompts(conv_a))
    assert all(p["id"] != "tp_priv_a" for p in telepathy.visible_prompts(conv_b))
    assert all(p["id"] != "tp_priv_a" for p in telepathy.visible_prompts(conv_g))
    assert all(p["id"] != "tp_priv_a" for p in telepathy.visible_prompts(None))

    # (6) FateDiceGame: private custom event
    dice = FateDiceGame(tmp_path / "dice.json")
    dice.save_custom_event(
        {
            "id": "fe_priv_a",
            "genre": "sweet",
            "title": "A专属彩蛋剧情",
            "scene": "只有私聊A才会触发的剧情转折。",
            "private_targets": target_a,
        }
    )
    assert any(e["id"] == "fe_priv_a" for e in dice.visible_events(conv_a))
    assert all(e["id"] != "fe_priv_a" for e in dice.visible_events(conv_b))
    assert all(e["id"] != "fe_priv_a" for e in dice.visible_events(conv_g))
    assert all(e["id"] != "fe_priv_a" for e in dice.visible_events(None))


# ---------------------------------------------------------------------------
# 3. Unified LLM tool dispatch, alias resolution, scope checks & schema
# ---------------------------------------------------------------------------


def test_conf_schema_defines_all_seven_chat_games_without_select() -> None:
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "_conf_schema.json").read_text(encoding="utf-8"))
    cg = schema["chat_games"]["items"]
    for gid in CHAT_GAME_IDS:
        assert cg[f"{gid}_enabled"]["type"] == "bool"
        assert cg[f"{gid}_enabled"]["default"] is True
        assert cg[f"{gid}_allow_group"]["type"] == "bool"
        assert cg[f"{gid}_allow_group"]["default"] is True
        assert cg[f"{gid}_allow_private"]["type"] == "bool"
        assert cg[f"{gid}_allow_private"]["default"] is True
    assert cg["daily_fortune_allow_reroll"]["type"] == "bool"
    assert cg["daily_fortune_allow_reroll"]["default"] is True
    assert cg["surprise_box_default_count"]["default"] == 3
    for field in cg.values():
        assert field.get("type") != "select"


@pytest.mark.asyncio
async def test_unified_chat_game_tool_aliases_scope_and_anti_admin_guard(
    tmp_path: Path,
) -> None:
    plugin = _make_full_plugin(tmp_path)
    ev_priv = _FakeEvent()
    ev_group = _FakeEvent(
        session_id="aiocqhttp:GroupMessage:10001_90001",
        group_id="90001",
    )

    # Alias dispatch across all 7 games
    r_taboo = json.loads(
        await plugin.chat_game_tool(ev_priv, game="禁词", action="start", target="mutual")
    )
    assert r_taboo["ok"] is True
    assert r_taboo["game"] == "taboo_trap"
    assert "bot_word" not in r_taboo

    r_coupon = json.loads(
        await plugin.chat_game_tool(ev_priv, game="扭蛋", action="draw", target="user", count=2)
    )
    assert r_coupon["ok"] is True
    assert r_coupon["game"] == "coupon_pouch"
    assert r_coupon["count"] == 2

    r_fortune = json.loads(
        await plugin.chat_game_tool(ev_priv, game="运势", action="duo", extra='{"today":"2026-12-14"}')
    )
    assert r_fortune["ok"] is True
    assert r_fortune["game"] == "daily_fortune"
    assert 60 <= r_fortune["resonance_score"] <= 100

    r_tele = json.loads(
        await plugin.chat_game_tool(
            ev_priv,
            game="默契",
            action="start_and_commit",
            target="bot",
            text="A",
            extra='{"custom_question":"猫还是狗？","options":["猫","狗"]}',
        )
    )
    assert r_tele["ok"] is True
    assert r_tele["status"] == "committed"

    r_dice = json.loads(
        await plugin.chat_game_tool(ev_priv, game="命运骰", action="roll", target="2d6+1", text="试试手气")
    )
    assert r_dice["ok"] is True
    assert r_dice["expr"] == "2d6+1"

    r_cap = json.loads(
        await plugin.chat_game_tool(
            ev_priv,
            game="胶囊",
            action="seal",
            target="睡前惊喜",
            text="偷偷送你一颗星星",
            extra="晚安,好梦",
        )
    )
    assert r_cap["ok"] is True
    assert r_cap["game"] == "secret_capsule"

    # Anti-admin escalation guard: LLM trying viewer="admin" MUST stay spoiler-free!
    r_cap_list = json.loads(
        await plugin.chat_game_tool(
            ev_priv, game="secret_capsule", action="list", extra='{"viewer":"admin"}'
        )
    )
    assert r_cap_list["ok"] is True
    assert r_cap_list["viewer"] == "bot"
    assert "偷偷送你一颗星星" not in json.dumps(r_cap_list, ensure_ascii=False)

    r_box = json.loads(
        await plugin.chat_game_tool(ev_priv, game="盲盒", action="quick_open", text="穿搭")
    )
    assert r_box["ok"] is True
    assert r_box["pool_id"] == "outfit"

    # Disabled game & group scope rejection
    plugin.fate_dice.configure({"allow_group": False})
    r_denied_group = json.loads(
        await plugin.chat_game_tool(ev_group, game="fate_dice", action="roll")
    )
    assert r_denied_group["ok"] is False
    assert "群聊" in r_denied_group["error"]

    plugin.daily_fortune.configure({"enabled": False})
    r_disabled = json.loads(
        await plugin.chat_game_tool(ev_priv, game="daily_fortune", action="status")
    )
    assert r_disabled["ok"] is False
    assert "关闭" in r_disabled["error"]

    # Zero rooms created, zero recaps touched
    assert plugin.manager.rooms == {}
    assert plugin.recap_store.total_count == 0


# ---------------------------------------------------------------------------
# 4. Passive hooks (AstrBot 4.28.2+ coroutines, non-streaming, streaming, custom filter)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_passive_hooks_are_plain_coroutines_and_handle_non_streaming(
    tmp_path: Path,
) -> None:
    # AstrBot 4.28.2+ strictly requires hook handlers to be coroutines, NEVER async generators
    for fn in (
        GameCompanionPlugin.on_chat_games_llm_request,
        GameCompanionPlugin.on_chat_games_llm_response,
        GameCompanionPlugin.on_chat_games_decorating_result,
    ):
        assert inspect.iscoroutinefunction(fn)
        assert not inspect.isasyncgenfunction(fn)

    plugin = _make_full_plugin(tmp_path)
    conv = _conv_private_a()
    plugin.taboo_trap.start_round(
        conv,
        mode="mutual",
        custom_bot_word="星辰",
        custom_user_word="哈哈",
        penalty="立刻卖萌一句",
    )
    plugin.secret_capsule.seal_capsule(
        conv,
        content="命中彩蛋啦！",
        author_role="user",
        title="Bot暗号彩蛋",
        trigger_keywords=["月亮"],
    )

    # Command text skipped in on_llm_request
    cmd_ev = _FakeEvent(message_str="/game 哈哈")
    cmd_req = SimpleNamespace(system_prompt="BASE", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(cmd_ev, cmd_req)
    assert cmd_req.extra_user_content_parts == []
    assert plugin.taboo_trap.has_active_round(conv) is True

    # Normal user message detonates user_word -> temp TextPart injected, system_prompt untouched
    ev = _FakeEvent(message_str="哈哈太好玩了")
    req = SimpleNamespace(system_prompt="IMMUTABLE_SYS", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(ev, req)
    assert req.system_prompt == "IMMUTABLE_SYS"
    assert len(req.extra_user_content_parts) == 1
    part = req.extra_user_content_parts[0]
    dumped_part = part if isinstance(part, dict) else part.model_dump_for_context()
    assert dumped_part.get("_no_save") is True
    assert "哈哈" in dumped_part["text"]
    assert ev.get_extra("_cg_user_notices")

    # Bot reply triggers secret_capsule (trigger_on="bot") via on_llm_response
    llm_result = MessageEventResult().message("今晚的月亮真圆呀。")
    llm_result.result_content_type = ResultContentType.LLM_RESULT
    ev._result = llm_result
    await plugin.on_chat_games_llm_response(
        ev, SimpleNamespace(completion_text="今晚的月亮真圆呀。", tools_call_name=[])
    )
    assert ev.get_extra("_cg_bot_inspected") is True
    assert ev.get_extra("_cg_bot_notices")
    assert ev.sent_messages == []  # non-streaming waits for on_decorating_result

    # on_decorating_result appends BOTH user + bot banners once onto LLM result chain
    await plugin.on_chat_games_decorating_result(ev)
    full_text = llm_result.get_plain_text()
    assert "哈哈" in full_text
    assert "命中彩蛋啦！" in full_text
    assert ev.get_extra("_cg_notices_delivered") is True

    # Calling on_decorating_result again does NOT duplicate banners
    chain_len = len(llm_result.chain)
    await plugin.on_chat_games_decorating_result(ev)
    assert len(llm_result.chain) == chain_len

    # Non-LLM command result (GENERAL_RESULT) is NEVER touched by on_decorating_result
    gen_res = MessageEventResult().message("普通指令回复")
    gen_res.result_content_type = ResultContentType.GENERAL_RESULT
    gen_ev = _FakeEvent(result=gen_res)
    gen_ev.set_extra("_cg_user_notices", ["不应该附加到指令回复"])
    await plugin.on_chat_games_decorating_result(gen_ev)
    assert len(gen_res.chain) == 1
    assert "不应该附加" not in gen_res.get_plain_text()

    # Direct on_decorating_result fallback inspects bot text when on_llm_response was skipped
    plugin.taboo_trap.start_round(
        conv, mode="user_sets_bot", custom_bot_word="星辰", penalty="讲个笑话"
    )
    fb_res = MessageEventResult().message("抬头看漫天星辰吧")
    fb_res.result_content_type = ResultContentType.LLM_RESULT
    fb_ev = _FakeEvent(result=fb_res)
    await plugin.on_chat_games_decorating_result(fb_ev)
    assert "星辰" in fb_res.get_plain_text()
    assert "讲个笑话" in fb_res.get_plain_text()


@pytest.mark.asyncio
async def test_passive_hooks_streaming_sends_once_and_custom_filter_never_wakes_idle_groups(
    tmp_path: Path,
) -> None:
    plugin = _make_full_plugin(tmp_path)
    _PASSIVE_CHAT_GAME_PLUGINS.add(plugin)
    try:
        conv_g = _conv_group()
        custom_filter = _PassiveChatGameWatcherFilter(raise_error=False)

        # Idle group NEVER wakes
        idle_ev = _FakeEvent(
            session_id=conv_g.session_id,
            group_id=conv_g.group_id,
            message_str="随便聊聊日常",
            is_at_or_wake_command=False,
        )
        assert custom_filter.filter(idle_ev, {}) is False

        # Activate a taboo trap in the group
        plugin.taboo_trap.start_round(
            conv_g,
            mode="mutual",
            custom_bot_word="咖啡",
            custom_user_word="摸鱼",
            penalty="唱两句歌",
        )
        # @Bot messages and commands still return False in un-@ watcher filter
        at_ev = _FakeEvent(
            session_id=conv_g.session_id,
            group_id=conv_g.group_id,
            message_str="摸鱼真开心",
            is_at_or_wake_command=True,
        )
        cmd_ev = _FakeEvent(
            session_id=conv_g.session_id,
            group_id=conv_g.group_id,
            message_str="/game 摸鱼",
            is_at_or_wake_command=False,
        )
        assert custom_filter.filter(at_ev, {}) is False
        assert custom_filter.filter(cmd_ev, {}) is False

        # Un-@ casual group message passes filter when trap is active
        assert custom_filter.filter(idle_ev, {}) is True
        # Miss yields nothing
        missed_out = [x async for x in plugin.watch_unwoken_group_chat_games(idle_ev)]
        assert missed_out == []

        # Hit yields deterministic detonation banner
        hit_ev = _FakeEvent(
            session_id=conv_g.session_id,
            group_id=conv_g.group_id,
            message_str="今天上班好想摸鱼",
            is_at_or_wake_command=False,
        )
        hit_out = [x async for x in plugin.watch_unwoken_group_chat_games(hit_ev)]
        assert len(hit_out) == 1
        assert "摸鱼" in hit_out[0]
        assert "唱两句歌" in hit_out[0]

        # Streaming mode test: Bot says taboo word in STREAMING_RESULT -> sent via event.send ONCE
        conv_p = _conv_private_a()
        plugin.taboo_trap.start_round(
            conv_p, mode="user_sets_bot", custom_bot_word="咖啡", penalty="夸我一句"
        )
        stream_res = MessageEventResult().message("我喜欢喝咖啡")
        stream_res.result_content_type = ResultContentType.STREAMING_RESULT
        stream_ev = _FakeEvent(result=stream_res)
        await plugin.on_chat_games_llm_response(
            stream_ev, SimpleNamespace(completion_text="我喜欢喝咖啡", tools_call_name=[])
        )
        assert len(stream_ev.sent_messages) == 1
        assert stream_ev.get_extra("_cg_notices_delivered") is True
        # Subsequent STREAMING_FINISH decorating hook does NOT double-send
        stream_res.result_content_type = ResultContentType.STREAMING_FINISH
        await plugin.on_chat_games_decorating_result(stream_ev)
        assert len(stream_ev.sent_messages) == 1
    finally:
        _PASSIVE_CHAT_GAME_PLUGINS.discard(plugin)


# ---------------------------------------------------------------------------
# 5. Admin APIs (snapshot, config formats, action dispatch) & chat commands
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_admin_api_snapshot_config_and_actions_for_all_seven_games(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plugin = _make_full_plugin(tmp_path)
    plugin.chat_games.remember_conversation(_conv_private_a())
    plugin.chat_games.remember_conversation(_conv_group())

    # GET page/chat-games
    get_resp = await plugin.page_chat_games()
    assert get_resp["status"] == "ok"
    snap = get_resp["data"]
    assert snap["ok"] is True
    assert snap["enabled_count"] == 13
    assert snap["total_count"] == 13
    assert len(snap["catalog"]) == 13
    assert set(snap["games"]) == set(CHAT_GAME_IDS)
    assert len(snap["recent_conversations"]) == 2
    assert len(snap["private_conversations"]) == 1
    assert snap["private_conversations"][0]["scope"] == "private"
    assert snap["surprise_box"]["config"]["default_box_count"] == 3

    # POST page/chat-games/config — flat keys, per-game {game_id, config}, and nested {games: ...}
    from astrbot_plugin_game_companion import main as main_mod

    # 1) Flat prefixed keys
    monkeypatch.setattr(
        main_mod.request,
        "json",
        AsyncMock(
            return_value={
                "daily_fortune_allow_reroll": False,
                "taboo_trap_allow_group": False,
            }
        ),
    )
    cfg_resp_1 = await plugin.page_chat_games_config_update()
    assert cfg_resp_1["ok"] is True
    assert plugin.daily_fortune.allow_reroll is False
    assert plugin.taboo_trap.allow_group is False
    assert cfg_resp_1["snapshot"]["games"]["daily_fortune"]["config"]["allow_reroll"] is False

    # 2) {game_id, config} format
    monkeypatch.setattr(
        main_mod.request,
        "json",
        AsyncMock(
            return_value={
                "game_id": "secret_capsule",
                "config": {"enabled": False, "allow_private": True},
            }
        ),
    )
    cfg_resp_2 = await plugin.page_chat_games_config_update()
    assert cfg_resp_2["ok"] is True
    assert plugin.secret_capsule.enabled is False
    assert cfg_resp_2["snapshot"]["enabled_count"] == 12

    # 3) Nested {games: {...}} format
    monkeypatch.setattr(
        main_mod.request,
        "json",
        AsyncMock(
            return_value={
                "games": {
                    "secret_capsule": {"enabled": True},
                    "surprise_box": {"default_box_count": 4, "secret_rate": 22},
                }
            }
        ),
    )
    cfg_resp_3 = await plugin.page_chat_games_config_update()
    assert cfg_resp_3["ok"] is True
    assert plugin.secret_capsule.enabled is True
    assert plugin.surprise_box.default_box_count == 4
    assert plugin.surprise_box.secret_rate == 22

    # POST page/chat-games/action with nested {game_id, action, payload}
    monkeypatch.setattr(
        main_mod.request,
        "json",
        AsyncMock(
            return_value={
                "game_id": "taboo_trap",
                "action": "seal_bot_trap",
                "payload": {
                    "scope": "private",
                    "session_id": "aiocqhttp:FriendMessage:77777",
                    "sender_name": "新朋友",
                    "bot_word": "真的",
                    "penalty": "发一段彩虹屁",
                },
            }
        ),
    )
    act_resp = await plugin.page_chat_games_action()
    assert act_resp["ok"] is True
    assert act_resp["result"]["round"]["bot_word"] == "真的"
    # General remember_conversation recorded the new private chat
    priv_sids = {c["session_id"] for c in act_resp["snapshot"]["private_conversations"]}
    assert "aiocqhttp:FriendMessage:77777" in priv_sids


def test_chat_commands_for_all_six_new_games(tmp_path: Path) -> None:
    plugin = _make_full_plugin(tmp_path)
    ev = _FakeEvent()

    # /game 埋雷 & /game 禁词
    seal_reply = plugin._handle_taboo_seal_command(ev, "真的 // 立刻夸我三句")
    assert "禁词地雷已就位" in seal_reply
    assert "真的" in seal_reply
    status_reply = plugin._handle_taboo_trap_command(ev, "状态")
    assert "真的" in status_reply
    cancel_reply = plugin._handle_taboo_trap_command(ev, "取消")
    assert "已取消" in cancel_reply

    # /game 扭蛋, /game 券包, /game 用券
    draw_reply = plugin._handle_coupon_pouch_command(ev, "draw", "2")
    assert "扭出 2 张" in draw_reply
    pouch_reply = plugin._handle_coupon_pouch_command(ev, "pouch", "")
    assert "共有 2 张" in pouch_reply
    first_uid = plugin.coupon_pouch.list_pouch(_conv_private_a())["items"][0]["coupon_uid"]
    redeem_reply = plugin._handle_coupon_pouch_command(ev, "redeem", first_uid)
    assert "已兑现" in redeem_reply

    # /运势, /game 运势 重抽, /game 合签, 打卡
    f_reply = plugin._handle_daily_fortune_command(ev, "")
    assert "今日奇遇签" in f_reply
    r_reply = plugin._handle_daily_fortune_command(ev, "重抽")
    assert "重抽换运" in r_reply
    duo_reply = plugin._handle_daily_fortune_command(ev, "合签")
    assert "每日双人合签" in duo_reply
    q_reply = plugin._handle_daily_fortune_command(ev, "打卡")
    assert "打卡成功" in q_reply

    # /game 默契 & 锁答
    t_start = plugin._handle_telepathy_command(ev, "daily")
    assert "心灵感应盲答已开题" in t_start
    t_commit = plugin._handle_telepathy_command(ev, "锁答 选第一个")
    assert "已暗锁" in t_commit

    # /game 命运骰 & /game 剧情卡
    d_reply = plugin._handle_fate_dice_command(ev, "2d6+2 看运气")
    assert "2d6+2" in d_reply
    assert "看运气" in d_reply
    e_reply = plugin._handle_fate_event_command(ev, "adventure")
    assert "突发剧情卡" in e_reply

    # /game 胶囊 封存 & 列表 (spoiler-free!)
    c_seal = plugin._handle_secret_capsule_command(ev, "星星,月亮 = 这是绝密惊喜文案")
    assert "已暗箱封存" in c_seal
    assert "这是绝密惊喜文案" not in c_seal
    c_list = plugin._handle_secret_capsule_command(ev, "列表")
    assert "待解锁 1 枚" in c_list
    assert "这是绝密惊喜文案" not in c_list
    assert "星星" not in c_list


@pytest.mark.asyncio
async def test_game_menu_ui_card_and_text_include_dedicated_chat_games_box(
    tmp_path: Path,
) -> None:
    import io
    from PIL import Image
    from astrbot_plugin_game_companion.card_renderer import (
        CHAT_GAME_MENU_SECTION,
        MENU_SECTIONS,
        render_game_menu_card,
    )

    plugin = _make_full_plugin(tmp_path)
    plugin.group_rooms_enabled = True
    plugin.private_rooms_enabled = True
    logo_path = Path(__file__).resolve().parents[1] / "logo.png"
    # Dedicated chat-games menu box covers all 13 registered chat games with no gaps/duplicates
    listed_chat = [gid for gid, _name, _desc in CHAT_GAME_MENU_SECTION["games"]]
    assert len(listed_chat) == len(set(listed_chat)) == 13
    assert set(listed_chat) == {g.descriptor.game_id for g in plugin.chat_games.all()}

    all_room = {gk: True for sec in MENU_SECTIONS for gk, _, _ in sec["games"]}
    png_all = render_game_menu_card(
        enabled_games=all_room,
        enabled_chat_games={gid: True for gid in listed_chat},
        group_count=1,
        group_limit=5,
        group_enabled=True,
        private_count=0,
        private_limit=3,
        private_enabled=True,
        version="0.18.0",
        logo_path=logo_path,
    )
    png_partial = render_game_menu_card(
        enabled_games=all_room,
        enabled_chat_games={gid: (gid != "taboo_trap") for gid in listed_chat},
        group_count=1,
        group_limit=5,
        group_enabled=True,
        private_count=0,
        private_limit=3,
        private_enabled=True,
        version="0.18.0",
        logo_path=logo_path,
    )
    assert png_all is not None and png_all[:8] == b"\x89PNG\r\n\x1a\n"
    assert png_partial is not None and png_partial != png_all
    with Image.open(io.BytesIO(png_all)) as img:
        assert img.width == 1560
        assert img.height >= 1500

    # Plain-text /game 菜单 文字 includes dedicated chat-games section and reflects disabled flags
    plugin.taboo_trap.enabled = False
    ev = _FakeEvent()
    chunks = [item async for item in plugin.game_menu(ev, mode="文字")]
    assert len(chunks) == 1
    text = chunks[0]
    assert "纯对话日常互动" in text
    assert "双向惊喜盲盒" in text
    assert "暗号惊喜胶囊" in text
    assert "纯对话已关闭：禁词地雷" in text


@pytest.mark.asyncio
async def test_taboo_start_turn_never_self_detonates_and_shows_user_bot_word_card(
    tmp_path: Path,
) -> None:
    from astrbot_plugin_game_companion.taboo_trap import BUILTIN_TABOO_WORDS

    plugin = _make_full_plugin(tmp_path)
    # Verify hair-trigger substring traps ("不是" / "就是") are no longer in built-in words
    builtin_words = {item["word"] for item in BUILTIN_TABOO_WORDS}
    assert "不是" not in builtin_words
    assert "就是" not in builtin_words

    ev = _FakeEvent(message_str="要不试试禁词？")
    start_raw = await plugin.chat_game_tool(ev, game="taboo_trap", action="start")
    start_data = json.loads(start_raw)
    assert start_data["ok"] is True
    assert start_data["bot_word_sealed"] is True
    assert "bot_word" not in start_data

    # Extract actual bot_word from user_view (invisible to Bot!)
    conv = _conv_private_a()
    u_round = plugin.taboo_trap.user_view(conv)["active_round"]
    bot_word = u_round["bot_word"]
    user_word = start_data["user_word"]
    assert bot_word and user_word and bot_word != user_word

    # Turn 0 opening announcement contains bot_word -> MUST NOT self-detonate!
    llm_res = MessageEventResult().message(f"好呀，禁词地雷开起来啦，今天{bot_word}聊聊吧！")
    llm_res.result_content_type = ResultContentType.LLM_RESULT
    ev._result = llm_res
    await plugin.on_chat_games_llm_response(
        ev,
        SimpleNamespace(
            completion_text=f"好呀，禁词地雷开起来啦，今天{bot_word}聊聊吧！",
            tools_call_name=[],
        ),
    )
    await plugin.on_chat_games_decorating_result(ev)
    assert plugin.taboo_trap.has_active_round(conv) is True  # still active, NOT detonated!
    final_text = llm_res.get_plain_text()
    assert "禁词地雷引爆" not in final_text
    # Post-history user-only card shows Bot's taboo word to the user (and NEVER user_word!)
    assert f"【{bot_word}】" in final_text
    assert user_word not in final_text

    # Turn 1 (next real turn): Bot saying bot_word DOES detonate normally!
    ev2 = _FakeEvent(message_str="嗯嗯走起，聊聊周末安排")
    req2 = SimpleNamespace(system_prompt="SYS", extra_user_content_parts=[])
    await plugin.on_chat_games_llm_request(ev2, req2)
    # Turn 1 prompt hint reminds Bot of user_word ONLY, never bot_word
    assert req2.extra_user_content_parts
    p0 = req2.extra_user_content_parts[0]
    hint_text = (p0 if isinstance(p0, dict) else p0.model_dump_for_context())["text"]
    assert user_word in hint_text
    assert bot_word not in hint_text

    res2 = MessageEventResult().message(f"那我顺嘴说个{bot_word}试试")
    res2.result_content_type = ResultContentType.LLM_RESULT
    ev2._result = res2
    await plugin.on_chat_games_llm_response(
        ev2,
        SimpleNamespace(
            completion_text=f"那我顺嘴说个{bot_word}试试",
            tools_call_name=[],
        ),
    )
    await plugin.on_chat_games_decorating_result(ev2)
    assert plugin.taboo_trap.has_active_round(conv) is False
    assert "禁词地雷引爆" in res2.get_plain_text()
    assert bot_word in res2.get_plain_text()
