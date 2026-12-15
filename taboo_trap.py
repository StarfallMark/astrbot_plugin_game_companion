"""Two-way chat-native Taboo Word Trap game (禁词地雷).

Lives directly in everyday QQ / WeChat chat:
- Both User and Bot can have secret taboo words sealed in the backend.
- Strict information isolation: Bot NEVER sees its own ``bot_word`` (only sees
  ``user_word`` so it can try to bait the user); User NEVER sees ``user_word``
  (only sees ``bot_word`` so User can try to bait Bot).
- ``inspect_message`` passively checks each user/bot message; once either side
  steps on their taboo word, the mine detonates and draws a playful reward/penalty
  card.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import random
import secrets
import threading
import time
from typing import Any, Literal, Mapping

from .chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    is_target_visible,
    normalize_private_targets,
    read_json_file,
    write_json_atomic,
)

TrapMode = Literal["mutual", "user_sets_bot", "bot_only", "user_only"]
ViewerKind = Literal["bot", "user", "admin"]

_DEFAULT_ROUND_TTL_SECONDS = 24 * 3600
_MAX_ACTIVE_ROUNDS = 120
_MAX_CUSTOM_WORDS = 160
_MAX_CUSTOM_PENALTIES = 100
_MAX_RECENT_WORDS = 24
_MAX_RECENT_PENALTIES = 12

_VALID_MODES: set[str] = {"mutual", "user_sets_bot", "bot_only", "user_only"}

_CATEGORY_LABELS: dict[str, str] = {
    "filler": "高频口癖",
    "daily": "日常起居",
    "emotion": "情绪互动",
    "custom": "自定义词库",
}


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


BUILTIN_TABOO_WORDS: tuple[dict[str, Any], ...] = (
    # 高频口癖 (12)
    {"id": "tw_haha", "word": "哈哈", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_really", "word": "真的", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_but", "word": "但是", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_actually", "word": "其实", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_alright", "word": "好吧", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_how", "word": "怎么", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_then", "word": "然后", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_feel", "word": "感觉", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_should", "word": "应该", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_seems", "word": "好像", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_indeed", "word": "确实", "category": "filler", "builtin": True, "enabled": True},
    {"id": "tw_however", "word": "不过", "category": "filler", "builtin": True, "enabled": True},
    # 日常起居 (12)
    {"id": "tw_sleep", "word": "睡觉", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_eat", "word": "吃饭", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_goodnight", "word": "晚安", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_morning", "word": "早安", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_milktea", "word": "奶茶", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_phone", "word": "手机", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_today", "word": "今天", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_tomorrow", "word": "明天", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_tired", "word": "累了", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_work", "word": "上班", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_slack", "word": "摸鱼", "category": "daily", "builtin": True, "enabled": True},
    {"id": "tw_takeout", "word": "外卖", "category": "daily", "builtin": True, "enabled": True},
    # 情绪互动 (12)
    {"id": "tw_like", "word": "喜欢", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_silly", "word": "笨蛋", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_hate", "word": "讨厌", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_happy", "word": "开心", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_bored", "word": "无聊", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_weird", "word": "奇怪", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_awesome", "word": "厉害", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_thanks", "word": "谢谢", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_sorry", "word": "抱歉", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_help", "word": "救命", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_dunno", "word": "不知道", "category": "emotion", "builtin": True, "enabled": True},
    {"id": "tw_secret", "word": "秘密", "category": "emotion", "builtin": True, "enabled": True},
)

BUILTIN_TABOO_PENALTIES: tuple[dict[str, Any], ...] = (
    {
        "id": "tp_meow_suffix",
        "text": "接下来 3 句话，每句末尾都要自然加上「喵~」或一个可爱拟声词。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_triple_praise",
        "text": "立刻用三个不重样的词真心夸对方一顿，不许敷衍！",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_third_person",
        "text": "接下来 3 轮对话里不能出现「我」字，只能用第三人称或外号自称。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_happy_moment",
        "text": "真心话小分享：说一件最近让你偷偷笑出声的小事。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_new_nickname",
        "text": "立刻给对方起一个今日限定新外号，并认真一本正经地解释来历。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_news_anchor",
        "text": "用极其严肃的新闻播报腔，向对方汇报你此刻正在做什么。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_small_wish",
        "text": "真心话时间：说出你最近最想实现的一个轻松小愿望。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_ancient_style",
        "text": "接下来 2 句话必须用古风文言或江湖侠客口吻说话。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_mental_milktea",
        "text": "欠对方一杯「精神奶茶」，现在口头定制一杯专属配方并附上祝福语。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_song_rec",
        "text": "立刻推荐一首贴合此刻心情的歌，并写一句走心的推荐理由。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_time_traveler",
        "text": "假装自己刚从 2099 年穿越回来，用两句话认真剧透今天的小确幸。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_first_impression",
        "text": "快问快答：此刻想到对方，脑海里浮现的是哪一种颜色或小动物？",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_mini_director",
        "text": "接受对方的「限时小指挥」一次（仅限轻松友善的聊天互动）。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_rainbow_line",
        "text": "立刻现编一句不超过 25 字的文艺或俏皮彩虹屁送给对方。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_reverse_shield",
        "text": "彩蛋反转卡：踩雷反而获得「免罪撒娇一次」，可以顺势向对方提一个轻松小问题！",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "tp_star_moon",
        "text": "接下来 2 句话里，每句都要自然藏进一个和「星星」或「月亮」有关的词。",
        "builtin": True,
        "enabled": True,
    },
)


class TabooTrapGame(BaseChatGame):
    """Chat-native two-way taboo word trap with strict spoiler isolation."""

    descriptor = ChatGameDescriptor(
        game_id="taboo_trap",
        name="禁词地雷",
        tagline="暗箱各自埋下高频口癖禁词，边闲聊边套话引爆趣味惩罚卡",
        description=(
            "纯聊天被动触发的双向禁词地雷玩法。双方各自拥有暗箱封存的禁词，"
            "Bot 绝看不到自己的禁词，用户也看不到自己的禁词；正常聊天中一旦踩雷立即引爆并发放趣味惩罚/彩蛋卡。"
        ),
        category="word_trap",
        icon="bomb",
        tool_name="game_companion_chat_game",
        commands=("/game 禁词", "/game 埋雷", "/game 禁词地雷"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path,
        *,
        round_ttl_seconds: int = _DEFAULT_ROUND_TTL_SECONDS,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        path = Path(storage_path)
        self.storage_path = path / "taboo_traps.json" if path.is_dir() else path
        self.round_ttl_seconds = max(300, int(round_ttl_seconds))

        self._custom_words: dict[str, dict[str, Any]] = {}
        self._custom_penalties: dict[str, dict[str, Any]] = {}
        self._rounds: dict[str, dict[str, Any]] = {}
        self._recent_words: dict[str, list[str]] = {}
        self._recent_penalties: dict[str, list[str]] = {}
        self._conv_stats: dict[str, dict[str, Any]] = {}
        self._stats: dict[str, int] = {
            "total_rounds": 0,
            "total_detonations": 0,
            "user_detonations": 0,
            "bot_detonations": 0,
            "user_sealed_traps": 0,
        }
        self._load()

    # ------------------------------------------------------------------
    # Custom word & penalty CRUD
    # ------------------------------------------------------------------

    def _validate_custom_word(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("自定义禁词定义必须是对象。")
        word = _clean(raw.get("word"), 20)
        if not word:
            raise ValueError("禁词内容不能为空（1-20 个字符）。")
        raw_id = _clean(raw.get("id") or raw.get("word_id"), 48)
        word_id = raw_id or f"cw_{secrets.token_hex(4)}"
        category = _clean(raw.get("category"), 24) or "custom"
        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        return {
            "id": word_id,
            "word": word,
            "category": category,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
        }

    def _validate_custom_penalty(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("自定义惩罚卡定义必须是对象。")
        text = _clean(raw.get("text"), 180)
        if not text:
            raise ValueError("惩罚/奖励卡内容不能为空（1-180 个字符）。")
        raw_id = _clean(raw.get("id") or raw.get("penalty_id"), 48)
        penalty_id = raw_id or f"cp_{secrets.token_hex(4)}"
        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        return {
            "id": penalty_id,
            "text": text,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
        }

    def save_custom_word(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        item = self._validate_custom_word(raw)
        wid = item["id"]
        with self._lock:
            if wid not in self._custom_words and len(self._custom_words) >= _MAX_CUSTOM_WORDS:
                raise ValueError(f"自定义禁词数量已达上限（{_MAX_CUSTOM_WORDS} 条）。")
            self._custom_words[wid] = item
            self._save_locked()
            return deepcopy(item)

    def delete_custom_word(self, word_id: str) -> bool:
        wid = str(word_id or "").strip()
        with self._lock:
            if wid not in self._custom_words:
                raise ValueError(f"找不到自定义禁词：{wid}")
            del self._custom_words[wid]
            self._save_locked()
            return True

    def save_custom_penalty(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        item = self._validate_custom_penalty(raw)
        pid = item["id"]
        with self._lock:
            if pid not in self._custom_penalties and len(self._custom_penalties) >= _MAX_CUSTOM_PENALTIES:
                raise ValueError(f"自定义惩罚卡数量已达上限（{_MAX_CUSTOM_PENALTIES} 条）。")
            self._custom_penalties[pid] = item
            self._save_locked()
            return deepcopy(item)

    def delete_custom_penalty(self, penalty_id: str) -> bool:
        pid = str(penalty_id or "").strip()
        with self._lock:
            if pid not in self._custom_penalties:
                raise ValueError(f"找不到自定义惩罚卡：{pid}")
            del self._custom_penalties[pid]
            self._save_locked()
            return True

    def _visible_words_locked(
        self, conv: ChatConversation | None, *, category: str = ""
    ) -> list[dict[str, Any]]:
        cat_query = _clean(category, 24).lower()
        items: list[dict[str, Any]] = []
        for entry in BUILTIN_TABOO_WORDS:
            if cat_query and entry["category"].lower() != cat_query:
                continue
            copied = deepcopy(entry)
            copied["private_targets"] = []
            items.append(copied)
        for entry in self._custom_words.values():
            if entry.get("enabled", True) is False:
                continue
            if not is_target_visible(entry.get("private_targets"), conv):
                continue
            if cat_query and str(entry.get("category") or "").lower() != cat_query:
                continue
            items.append(deepcopy(entry))
        return items

    def _visible_penalties_locked(
        self, conv: ChatConversation | None
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for entry in BUILTIN_TABOO_PENALTIES:
            copied = deepcopy(entry)
            copied["private_targets"] = []
            items.append(copied)
        for entry in self._custom_penalties.values():
            if entry.get("enabled", True) is False:
                continue
            if not is_target_visible(entry.get("private_targets"), conv):
                continue
            items.append(deepcopy(entry))
        return items

    def _pick_words_locked(
        self,
        conv: ChatConversation,
        *,
        count: int,
        category: str = "",
        exclude: set[str] | None = None,
    ) -> list[str]:
        candidates = self._visible_words_locked(conv, category=category)
        if not candidates and category:
            candidates = self._visible_words_locked(conv, category="")
        excluded_lower = {w.lower() for w in (exclude or set()) if w}
        recent_lower = {w.lower() for w in self._recent_words.get(conv.canonical_key, ())}

        fresh = [
            c["word"]
            for c in candidates
            if c["word"].lower() not in excluded_lower and c["word"].lower() not in recent_lower
        ]
        fallback = [
            c["word"] for c in candidates if c["word"].lower() not in excluded_lower
        ]
        pool = list(dict.fromkeys(fresh))
        if len(pool) < count:
            for w in fallback:
                if w not in pool:
                    pool.append(w)
        if len(pool) < count:
            raise ValueError("可用禁词数量不足，请在词库中启用更多禁词。")
        self._rng.shuffle(pool)
        return pool[:count]

    def _pick_penalty_locked(self, conv: ChatConversation) -> str:
        candidates = self._visible_penalties_locked(conv)
        if not candidates:
            return "向对方真诚夸奖一句作为踩雷彩蛋！"
        conv_key = conv.canonical_key
        recent = set(self._recent_penalties.get(conv_key, ()))
        fresh = [c["text"] for c in candidates if c["text"] not in recent]
        chosen = self._rng.choice(fresh or [c["text"] for c in candidates])
        hist = self._recent_penalties.setdefault(conv_key, [])
        hist.append(chosen)
        if len(hist) > _MAX_RECENT_PENALTIES:
            del hist[:-_MAX_RECENT_PENALTIES]
        return chosen

    # ------------------------------------------------------------------
    # Core game flow
    # ------------------------------------------------------------------

    def start_round(
        self,
        conv: ChatConversation,
        *,
        mode: str = "mutual",
        custom_bot_word: str = "",
        custom_user_word: str = "",
        penalty: str = "",
        creator_role: str = "bot",
        category: str = "",
        viewer: ViewerKind | None = None,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a new taboo word trap round with strict side-based visibility."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        norm_mode = str(mode or "mutual").strip().lower()
        if norm_mode not in _VALID_MODES:
            raise ValueError(
                f"不支持的禁词模式：{mode}（支持 mutual / user_sets_bot / bot_only / user_only）"
            )
        norm_creator = "user" if str(creator_role or "").strip().lower() == "user" else "bot"
        req_bot_word = _clean(custom_bot_word, 20)
        req_user_word = _clean(custom_user_word, 20)
        custom_penalty = _clean(penalty, 180)
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            bot_word = ""
            user_word = ""

            if norm_mode == "mutual":
                if req_bot_word and req_user_word:
                    if req_bot_word.lower() == req_user_word.lower():
                        raise ValueError("双方禁词不能相同，请换一个词。")
                    bot_word, user_word = req_bot_word, req_user_word
                elif req_bot_word:
                    bot_word = req_bot_word
                    user_word = self._pick_words_locked(
                        conv, count=1, category=category, exclude={bot_word}
                    )[0]
                elif req_user_word:
                    user_word = req_user_word
                    bot_word = self._pick_words_locked(
                        conv, count=1, category=category, exclude={user_word}
                    )[0]
                else:
                    bot_word, user_word = self._pick_words_locked(
                        conv, count=2, category=category
                    )
            elif norm_mode == "user_sets_bot":
                if not req_bot_word:
                    raise ValueError("请填写要给 Bot 埋下的秘密禁词（1-20 字）。")
                bot_word = req_bot_word
                if req_user_word:
                    if req_user_word.lower() == bot_word.lower():
                        raise ValueError("双方禁词不能相同，请换一个词。")
                    user_word = req_user_word
            elif norm_mode == "bot_only":
                bot_word = req_bot_word or self._pick_words_locked(
                    conv, count=1, category=category
                )[0]
            elif norm_mode == "user_only":
                user_word = req_user_word or self._pick_words_locked(
                    conv, count=1, category=category
                )[0]

            conv_key = conv.canonical_key
            hist = self._recent_words.setdefault(conv_key, [])
            for w in (bot_word, user_word):
                if w:
                    hist.append(w)
            if len(hist) > _MAX_RECENT_WORDS:
                del hist[:-_MAX_RECENT_WORDS]

            round_id = f"trap-{secrets.token_hex(4)}"
            round_data = {
                "round_id": round_id,
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "mode": norm_mode,
                "creator_role": norm_creator,
                "status": "active",
                "bot_word": bot_word,
                "user_word": user_word,
                "custom_penalty": custom_penalty,
                "resolved_penalty": "",
                "victim": "",
                "triggered_word": "",
                "trigger_excerpt": "",
                "turns_checked": 0,
                "created_at": round(ts, 3),
                "expires_at": round(ts + self.round_ttl_seconds, 3),
                "detonated_at": 0.0,
            }
            self._rounds[conv_key] = round_data
            self._stats["total_rounds"] += 1
            if norm_mode == "user_sets_bot" or norm_creator == "user":
                self._stats["user_sealed_traps"] += 1
            cstats = self._conv_stats.setdefault(
                conv_key,
                {"rounds": 0, "user_hits": 0, "bot_hits": 0, "last_detonated_at": 0.0},
            )
            cstats["rounds"] = int(cstats.get("rounds", 0)) + 1
            self._enforce_round_cap_locked()
            self._save_locked()

            eff_viewer: ViewerKind = (
                viewer
                if viewer in {"bot", "user", "admin"}
                else ("user" if norm_mode == "user_sets_bot" or norm_creator == "user" else "bot")
            )
            return self._round_view(round_data, viewer=eff_viewer)

    def has_active_round(self, conv_or_key: ChatConversation | str) -> bool:
        """O(1) check whether ``conv_or_key`` has an active (un-detonated) taboo round."""
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            round_data = self._rounds.get(conv_key)
            if round_data is None or round_data.get("status") != "active":
                return False
            return float(round_data.get("expires_at", 0.0)) > time.time()

    def inspect_message(
        self,
        conv: ChatConversation,
        speaker: str,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Passively check a chat message against active taboo words."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return []
        raw_text = str(text or "").strip()
        if not raw_text or raw_text[0] in {"/", "!", "！"}:
            return []
        norm_speaker = str(speaker or "").strip().lower()
        if norm_speaker not in {"user", "bot"}:
            return []
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            round_data = self._rounds.get(conv_key)
            if round_data is None or round_data.get("status") != "active":
                return []
            target_word = str(
                round_data.get("user_word")
                if norm_speaker == "user"
                else round_data.get("bot_word")
            ).strip()
            if not target_word:
                return []
            if target_word.lower() not in raw_text.lower():
                round_data["turns_checked"] = int(round_data.get("turns_checked", 0)) + 1
                return []

            penalty_text = (
                str(round_data.get("custom_penalty") or "").strip()
                or self._pick_penalty_locked(conv)
            )
            round_data["status"] = "detonated"
            round_data["detonated_at"] = round(ts, 3)
            round_data["victim"] = norm_speaker
            round_data["triggered_word"] = target_word
            round_data["trigger_excerpt"] = _clean(raw_text, 120)
            round_data["resolved_penalty"] = penalty_text

            self._stats["total_detonations"] += 1
            if norm_speaker == "user":
                self._stats["user_detonations"] += 1
            else:
                self._stats["bot_detonations"] += 1

            cstats = self._conv_stats.setdefault(
                conv_key,
                {"rounds": 1, "user_hits": 0, "bot_hits": 0, "last_detonated_at": 0.0},
            )
            if norm_speaker == "user":
                cstats["user_hits"] = int(cstats.get("user_hits", 0)) + 1
            else:
                cstats["bot_hits"] = int(cstats.get("bot_hits", 0)) + 1
            cstats["last_detonated_at"] = round(ts, 3)
            self._save_locked()

            victim_label = "Bot" if norm_speaker == "bot" else (conv.sender_name or "你")
            summary = (
                f"💥 禁词地雷引爆！{victim_label} 不小心说出了禁词「{target_word}」！"
                f"\n🎴 惩罚/彩蛋卡：{penalty_text}"
            )
            return [
                {
                    "game_id": self.descriptor.game_id,
                    "event": "detonated",
                    "round_id": round_data["round_id"],
                    "victim": norm_speaker,
                    "victim_label": victim_label,
                    "word": target_word,
                    "penalty": penalty_text,
                    "bot_word": str(round_data.get("bot_word") or ""),
                    "user_word": str(round_data.get("user_word") or ""),
                    "summary": summary,
                }
            ]

    def status(
        self,
        conv: ChatConversation,
        *,
        viewer: ViewerKind = "bot",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Return a spoiler-safe status view for ``viewer`` (bot/user/admin)."""
        ts = float(time.time() if now is None else now)
        norm_viewer: ViewerKind = (
            viewer if viewer in {"bot", "user", "admin"} else "bot"
        )
        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            round_data = self._rounds.get(conv_key)
            cstats = dict(
                self._conv_stats.get(
                    conv_key,
                    {"rounds": 0, "user_hits": 0, "bot_hits": 0, "last_detonated_at": 0.0},
                )
            )
            return {
                "enabled": self.enabled,
                "viewer": norm_viewer,
                "active_round": (
                    self._round_view(round_data, viewer=norm_viewer)
                    if round_data is not None
                    else None
                ),
                "conversation_stats": cstats,
            }

    def bot_view(self, conv: ChatConversation, *, now: float | None = None) -> dict[str, Any]:
        return self.status(conv, viewer="bot", now=now)

    def user_view(self, conv: ChatConversation, *, now: float | None = None) -> dict[str, Any]:
        return self.status(conv, viewer="user", now=now)

    def cancel_round(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            existing = self._rounds.pop(conv_key, None)
            if existing is None:
                return {"cancelled": False, "round_id": "", "message": "当前会话没有进行中的禁词地雷。"}
            self._save_locked()
            return {
                "cancelled": True,
                "round_id": str(existing.get("round_id") or ""),
                "message": "已取消本轮禁词地雷。",
            }

    def list_packs(self, conv: ChatConversation | None = None) -> dict[str, Any]:
        with self._lock:
            words = self._visible_words_locked(conv)
            penalties = self._visible_penalties_locked(conv)
            by_cat: dict[str, int] = {}
            for item in words:
                cat = str(item.get("category") or "custom")
                by_cat[cat] = by_cat.get(cat, 0) + 1
            categories = [
                {
                    "category": cat,
                    "label": _CATEGORY_LABELS.get(cat, cat),
                    "word_count": count,
                }
                for cat, count in by_cat.items()
            ]
            return {
                "total_words": len(words),
                "total_penalties": len(penalties),
                "categories": categories,
                "modes": ["mutual", "user_sets_bot", "bot_only", "user_only"],
            }

    def _round_view(
        self,
        round_data: Mapping[str, Any],
        *,
        viewer: ViewerKind,
    ) -> dict[str, Any]:
        status = str(round_data.get("status") or "active")
        has_bot_word = bool(round_data.get("bot_word"))
        has_user_word = bool(round_data.get("user_word"))
        base: dict[str, Any] = {
            "round_id": round_data["round_id"],
            "conversation_key": round_data["conversation_key"],
            "mode": round_data["mode"],
            "creator_role": round_data.get("creator_role", "bot"),
            "status": status,
            "has_bot_trap": has_bot_word,
            "has_user_trap": has_user_word,
            "has_custom_penalty": bool(round_data.get("custom_penalty")),
            "turns_checked": int(round_data.get("turns_checked", 0)),
            "created_at": round_data.get("created_at", 0.0),
        }
        if status == "detonated" or viewer == "admin":
            base["bot_word"] = str(round_data.get("bot_word") or "")
            base["user_word"] = str(round_data.get("user_word") or "")
            base["custom_penalty"] = str(round_data.get("custom_penalty") or "")
            if status == "detonated":
                base["victim"] = str(round_data.get("victim") or "")
                base["triggered_word"] = str(round_data.get("triggered_word") or "")
                base["resolved_penalty"] = str(round_data.get("resolved_penalty") or "")
                base["detonated_at"] = round_data.get("detonated_at", 0.0)
            return base

        if viewer == "bot":
            # STRICT ISOLATION: NEVER include bot_word in bot_view!
            base["user_word"] = str(round_data.get("user_word") or "")
            base["bot_word_sealed"] = has_bot_word
            base["bot_word_notice"] = (
                "你的禁词已暗箱封存，请小心发言" if has_bot_word else "本轮未给你设置禁词"
            )
            if has_user_word and has_bot_word:
                base["narration_hint"] = (
                    f"【仅你可见的对手禁词】对方的禁词是「{base['user_word']}」，绝对不要直接把禁词念出来！"
                    "你的禁词已暗箱封存，请小心发言；一边正常聊天自然诱导对方说出它的禁词，一边提防自己踩雷。"
                )
            elif has_user_word:
                base["narration_hint"] = (
                    f"【仅你可见的对手禁词】对方的禁词是「{base['user_word']}」，绝对不要直接说破，"
                    "用日常聊天自然套话诱对方踩雷吧！"
                )
            else:
                base["narration_hint"] = (
                    "对方给你暗箱埋了一颗禁词地雷，你的禁词已暗箱封存，请小心发言、别被套话引爆！"
                )
            return base

        # viewer == "user": STRICT ISOLATION: NEVER include user_word!
        base["bot_word"] = str(round_data.get("bot_word") or "")
        base["user_word_sealed"] = has_user_word
        base["user_word_notice"] = (
            "你的禁词已暗箱封存，小心别被 Bot 套话踩雷！" if has_user_word else "本轮未给你设置禁词"
        )
        return base

    # ------------------------------------------------------------------
    # Plain-text formatters for commands
    # ------------------------------------------------------------------

    @staticmethod
    def format_user_round_text(view: Mapping[str, Any]) -> str:
        lines = ["💣 禁词地雷已就位！"]
        if view.get("bot_word"):
            lines.append(f"• 你给 Bot 的目标禁词：【{view['bot_word']}】（试着自然套话让 Bot 说出来！）")
        if view.get("user_word_sealed"):
            lines.append("• 你的禁词：已暗箱封存，你看不到，注意提防 Bot 套话！")
        lines.append("正常聊天即可自动检测踩雷；发 /game 禁词 取消 可随时结束本轮。")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Tool & Admin dispatch
    # ------------------------------------------------------------------

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act = str(action or "status").strip().lower()
        if act == "start":
            mode = str(params.get("mode") or "mutual").strip().lower()
            return self.start_round(
                conv,
                mode=mode,
                custom_bot_word=str(params.get("custom_bot_word") or params.get("bot_word") or ""),
                custom_user_word=str(params.get("custom_user_word") or params.get("user_word") or ""),
                penalty=str(params.get("penalty") or ""),
                category=str(params.get("category") or ""),
                creator_role=str(params.get("creator_role") or "bot"),
                viewer="bot",
            )
        if act == "status":
            return self.status(conv, viewer="bot")
        if act == "cancel":
            return self.cancel_round(conv)
        if act == "list_packs":
            return self.list_packs(conv)
        raise ValueError(
            f"不支持的禁词地雷操作：{action}（支持 start / status / cancel / list_packs）"
        )

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "seal_bot_trap":
            conv = ChatConversation.from_admin_target(
                session_id=str(payload.get("session_id") or ""),
                platform=str(payload.get("platform") or ""),
                group_id=str(payload.get("group_id") or ""),
                scope=str(payload.get("scope") or ""),
                sender_name=str(payload.get("sender_name") or ""),
            )
            bot_word = str(
                payload.get("bot_word")
                or payload.get("custom_bot_word")
                or payload.get("word")
                or ""
            )
            user_word = str(payload.get("user_word") or payload.get("custom_user_word") or "")
            mode = "mutual" if bool(payload.get("mutual")) else "user_sets_bot"
            view = self.start_round(
                conv,
                mode=mode,
                custom_bot_word=bot_word,
                custom_user_word=user_word,
                penalty=str(payload.get("penalty") or ""),
                creator_role="user",
                viewer="user",
            )
            return {
                "message": f"已暗箱给目标会话的 Bot 埋下禁词地雷（{view.get('bot_word', '')}），Bot 完全看不到！",
                "round": view,
                "conversation": conv.to_meta(),
            }
        if act == "cancel_round":
            key = str(payload.get("conversation_key") or "").strip()
            if not key and payload.get("session_id"):
                conv = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                )
                key = conv.canonical_key
            return self.cancel_round(key)
        if act == "save_custom_word":
            item = self.save_custom_word(payload.get("item") or payload)
            return {"message": f"自定义禁词「{item['word']}」已保存", "word": item}
        if act == "delete_custom_word":
            wid = str(payload.get("id") or payload.get("word_id") or "").strip()
            self.delete_custom_word(wid)
            return {"message": f"已删除自定义禁词 {wid}"}
        if act == "save_custom_penalty":
            item = self.save_custom_penalty(payload.get("item") or payload)
            return {"message": "自定义惩罚卡已保存", "penalty": item}
        if act == "delete_custom_penalty":
            pid = str(payload.get("id") or payload.get("penalty_id") or "").strip()
            self.delete_custom_penalty(pid)
            return {"message": f"已删除自定义惩罚卡 {pid}"}
        raise ValueError(f"不支持的禁词地雷管理操作：{action}")

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active_count = sum(
                1 for r in self._rounds.values() if r.get("status") == "active"
            )
            return {
                **self._stats,
                "active_rounds": active_count,
                "builtin_words": len(BUILTIN_TABOO_WORDS),
                "custom_words": len(self._custom_words),
                "builtin_penalties": len(BUILTIN_TABOO_PENALTIES),
                "custom_penalties": len(self._custom_penalties),
            }

    def admin_detail(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active_rounds = [
                {
                    "round_id": r["round_id"],
                    "conversation_key": r["conversation_key"],
                    "conversation_label": r.get("conversation_label", r["conversation_key"]),
                    "mode": r["mode"],
                    "status": r["status"],
                    "bot_word": r.get("bot_word", ""),
                    "user_word": r.get("user_word", ""),
                    "custom_penalty": r.get("custom_penalty", ""),
                    "victim": r.get("victim", ""),
                    "triggered_word": r.get("triggered_word", ""),
                    "resolved_penalty": r.get("resolved_penalty", ""),
                    "turns_checked": int(r.get("turns_checked", 0)),
                    "created_at": r.get("created_at", 0.0),
                }
                for r in sorted(
                    self._rounds.values(),
                    key=lambda item: float(item.get("created_at", 0.0)),
                    reverse=True,
                )
            ]
            return {
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                },
                "stats": self.summary_stats(),
                "categories": [
                    {"id": k, "label": v} for k, v in _CATEGORY_LABELS.items()
                ],
                "builtin_words": [
                    {**deepcopy(w), "private_targets": []} for w in BUILTIN_TABOO_WORDS
                ],
                "custom_words": [deepcopy(w) for w in self._custom_words.values()],
                "builtin_penalties": [
                    {**deepcopy(p), "private_targets": []} for p in BUILTIN_TABOO_PENALTIES
                ],
                "custom_penalties": [deepcopy(p) for p in self._custom_penalties.values()],
                "active_rounds": active_rounds,
            }

    # ------------------------------------------------------------------
    # Persistence & pruning
    # ------------------------------------------------------------------

    def _prune_expired_locked(self, now: float) -> None:
        expired = [
            key
            for key, r in self._rounds.items()
            if float(r.get("expires_at", 0.0)) <= now
        ]
        for key in expired:
            del self._rounds[key]

    def _enforce_round_cap_locked(self) -> None:
        if len(self._rounds) <= _MAX_ACTIVE_ROUNDS:
            return
        ordered = sorted(
            self._rounds.items(),
            key=lambda kv: float(kv[1].get("created_at", 0.0)),
            reverse=True,
        )[:_MAX_ACTIVE_ROUNDS]
        self._rounds = dict(ordered)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_words"), dict):
            for wid, entry in raw["custom_words"].items():
                if not isinstance(entry, Mapping):
                    continue
                try:
                    norm = self._validate_custom_word({**entry, "id": wid})
                    self._custom_words[norm["id"]] = norm
                except Exception:
                    continue
        if isinstance(raw.get("custom_penalties"), dict):
            for pid, entry in raw["custom_penalties"].items():
                if not isinstance(entry, Mapping):
                    continue
                try:
                    norm = self._validate_custom_penalty({**entry, "id": pid})
                    self._custom_penalties[norm["id"]] = norm
                except Exception:
                    continue
        if isinstance(raw.get("rounds"), dict):
            now = time.time()
            for key, r in raw["rounds"].items():
                if isinstance(r, dict) and float(r.get("expires_at", 0.0)) > now:
                    self._rounds[str(key)] = r
        if isinstance(raw.get("recent_words"), dict):
            for key, vals in raw["recent_words"].items():
                if isinstance(vals, list):
                    self._recent_words[str(key)] = [
                        str(v) for v in vals[-_MAX_RECENT_WORDS:] if isinstance(v, str)
                    ]
        if isinstance(raw.get("recent_penalties"), dict):
            for key, vals in raw["recent_penalties"].items():
                if isinstance(vals, list):
                    self._recent_penalties[str(key)] = [
                        str(v) for v in vals[-_MAX_RECENT_PENALTIES:] if isinstance(v, str)
                    ]
        if isinstance(raw.get("conv_stats"), dict):
            for key, st in raw["conv_stats"].items():
                if isinstance(st, dict):
                    self._conv_stats[str(key)] = dict(st)
        if isinstance(raw.get("stats"), dict):
            for k in self._stats:
                try:
                    self._stats[k] = max(0, int(raw["stats"].get(k, self._stats[k])))
                except (TypeError, ValueError):
                    pass

    def _save_locked(self) -> None:
        try:
            write_json_atomic(
                self.storage_path,
                {
                    "schema": 1,
                    "custom_words": self._custom_words,
                    "custom_penalties": self._custom_penalties,
                    "rounds": self._rounds,
                    "recent_words": self._recent_words,
                    "recent_penalties": self._recent_penalties,
                    "conv_stats": self._conv_stats,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
