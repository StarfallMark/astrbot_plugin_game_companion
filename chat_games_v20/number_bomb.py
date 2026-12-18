"""Chat-native Number Bomb game (数字炸弹).

Lives directly in everyday QQ / WeChat / AstrBot conversations without WebUI rooms
or match recaps:
- Server seals a secret bomb integer strictly inside the configured inclusive range
  ``[low, high]`` (default ``1..100``, supports presets like ``1..50``, ``1..200``,
  ``1..1000``, or custom ranges).
- Each safe guess narrows the active candidate bounds ``[low, high]`` (excluding the
  guessed number so guesses can never repeat or deadlock) and advances the turn
  (User <-> Bot in private chat, or multi-member + Bot in group chat).
- Natural-language detection in ``on_user_message`` and ``on_bot_reply`` lets players
  guess seamlessly in normal chat (e.g. ``"42"`` or ``"我猜 42"``) without hijacking
  unrelated conversation.
- Hitting the exact bomb triggers BOOM!, reveals who detonated it, and automatically
  draws a lighthearted surprise/penalty card from 28 built-in cards plus Admin custom
  cards strictly scoped by ``private_targets``.
- Zero-spoiler guarantee: ``build_context_hint`` and non-admin views NEVER expose
  the secret bomb number while a round is active.
"""

from __future__ import annotations

import random
import re
import secrets
import threading
import time
from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from typing import Any, Literal

from ..chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    is_target_visible,
    normalize_private_targets,
    read_json_file,
    write_json_atomic,
)

ViewerKind = Literal["bot", "user", "admin"]
GameMode = Literal["versus", "solo"]

_DEFAULT_STORAGE_FILENAME = "number_bomb.json"
_DEFAULT_LOW = 1
_DEFAULT_HIGH = 100
_MIN_ALLOWED_NUM = 0
_MAX_ALLOWED_NUM = 10000
_MIN_RANGE_SPAN = 2

_DEFAULT_ROUND_TTL_SECONDS = 24 * 3600
_MAX_ACTIVE_ROUNDS = 120
_MAX_CUSTOM_CARDS = 120
_MAX_RECENT_CARDS = 16
_MAX_RECENT_BOOMS_PER_CONV = 20
_MAX_TRACKED_CONVERSATIONS = 200
_CARD_ID_RE = re.compile(r"^[a-z0-9_-]{2,48}$")

_BARE_NUMBER_RE = re.compile(
    r"^\s*(\d{1,5})\s*(?:号|吧|呢|呀|啊|咯|呗|嘛)?\s*[?？!！。.~～]*\s*$"
)
_USER_GUESS_PHRASE_RE = re.compile(
    r"^(?:那|嗯|好|行|来|走|哈|嘿|哎|诶|哦)?[，,、\s]*"
    r"(?:我|咱|俺)?(?:来|先|再|就|试着|随便)?"
    r"(?:猜|报|报数|选|蒙|赌|试|试试|挑|来个|猜个|猜一个|报一个|选一个|蒙一个|数字|guess)"
    r"\s*(?:个|一个|一下|数字|号)?\s*[:：]?\s*(\d{1,5})"
    r"\s*(?:号|吧|呢|呀|啊|咯|呗|嘛|好了)?\s*[?？!！。.~～]*$",
    re.IGNORECASE,
)
_BOT_GUESS_PHRASE_RE = re.compile(
    r"(?:^|[，,。！!？?\s]|哈哈|嘿嘿|嗯|好)(?:我|那我|轮到我了[，,\s]*我?)"
    r"(?:来|先|再|就|也)?(?:猜|报|报数|选|蒙|试试)(?:个|一个|一下|数字)?\s*(\d{1,5})"
    r"(?!\s*(?:点|分|秒|元|块|天|年|月|日|%|倍|次|步|轮|张|个|~|～|\.\.|-|到|至))"
    r"(?:\s*(?:号|吧|呢|呀|啊|咯|呗|，|,|！|!|。|？|\?|~|～|\s|$))"
)
_RANGE_EXPR_RE = re.compile(r"^\s*(\d{1,5})\s*(?:\.\.|~|～|-|—|到|至)\s*(\d{1,5})\s*$")
_INT_ONLY_RE = re.compile(r"^\s*(\d{1,5})\s*$")
_BOT_SKIP_MARKERS = ("💥", "数字炸弹", "危险区间", "安全区间", "当前区间", "炸弹已就位")

CARD_CATEGORIES: dict[str, str] = {
    "playful": "趣味惩罚",
    "truth": "轻松真心话",
    "roleplay": "限时戏精",
    "lucky": "反转彩蛋",
    "custom": "自定义卡片",
}

_CARD_CATEGORY_ALIASES: dict[str, str] = {
    "playful": "playful",
    "趣味": "playful",
    "惩罚": "playful",
    "趣味惩罚": "playful",
    "truth": "truth",
    "真心话": "truth",
    "轻松真心话": "truth",
    "问答": "truth",
    "roleplay": "roleplay",
    "戏精": "roleplay",
    "限时戏精": "roleplay",
    "演绎": "roleplay",
    "cos": "roleplay",
    "lucky": "lucky",
    "彩蛋": "lucky",
    "反转": "lucky",
    "反转彩蛋": "lucky",
    "奖励": "lucky",
    "custom": "custom",
    "自定义": "custom",
    "自定义卡片": "custom",
}

BUILTIN_BOMB_CARDS: tuple[dict[str, Any], ...] = (
    # playful (8)
    {
        "id": "nb_triple_praise",
        "category": "playful",
        "title": "彩虹屁三连击",
        "text": "立刻用三个完全不重样的夸奖词，认真走心地夸赢家一顿，不许敷衍！",
    },
    {
        "id": "nb_meow_ending",
        "category": "playful",
        "title": "软萌尾音挑战",
        "text": "接下来 3 句话，每句结尾都要自然带上「喵~」或一个可爱拟声词。",
    },
    {
        "id": "nb_no_first_person",
        "category": "playful",
        "title": "禁用「我」字令",
        "text": "接下来 3 轮对话里不能出现「我」字，只能用外号或第三人称自称！",
    },
    {
        "id": "nb_mental_milktea",
        "category": "playful",
        "title": "精神奶茶欠条",
        "text": "欠赢家一杯「精神奶茶」，立刻口头定制一款专属配方（甜度/冰度/小料）并附上祝福语。",
    },
    {
        "id": "nb_nickname_maker",
        "category": "playful",
        "title": "今日限定外号",
        "text": "现场给赢家起一个超好听的「今日限定外号」，并一本正经编出它的来历。",
    },
    {
        "id": "nb_haiku_apology",
        "category": "playful",
        "title": "三行打油诗",
        "text": "以刚才引爆的数字为灵感，即兴写一首三行搞笑小诗来纪念这场爆炸！",
    },
    {
        "id": "nb_star_moon_code",
        "category": "playful",
        "title": "星月暗号任务",
        "text": "接下来 2 句话里，每句都要自然藏进一个和「星星」「月亮」或「晚风」有关的词。",
    },
    {
        "id": "nb_emoji_story",
        "category": "playful",
        "title": "纯 Emoji 表达",
        "text": "下一句回复只能用 3 到 6 个 Emoji 表达你现在引爆炸弹的心情，让对方来翻译！",
    },
    # truth (7)
    {
        "id": "nb_recent_smile",
        "category": "truth",
        "title": "偷偷笑出声的小事",
        "text": "轻松真心话：分享一件最近让你嘴角不自觉上扬的小确幸。",
    },
    {
        "id": "nb_comfort_food",
        "category": "truth",
        "title": "深夜治愈美食",
        "text": "快问快答：如果现在凭空变出一份最治愈你的宵夜或零食，它会是什么？",
    },
    {
        "id": "nb_small_wish",
        "category": "truth",
        "title": "本周微小心愿",
        "text": "真心话小窗口：说出你这周最想悄悄实现的一个轻松小愿望。",
    },
    {
        "id": "nb_song_recommend",
        "category": "truth",
        "title": "此刻私藏歌单",
        "text": "推荐一首特别贴合你现在心情的歌，并写一句走心的推荐理由。",
    },
    {
        "id": "nb_animal_vibe",
        "category": "truth",
        "title": "直觉小动物印象",
        "text": "凭第一直觉说说，今天对方的状态最像哪一种可爱小动物，为什么？",
    },
    {
        "id": "nb_dream_trip",
        "category": "truth",
        "title": "说走就走的目的地",
        "text": "如果明天突然多出三天带薪假期且机票全免，你第一秒最想去哪儿发呆？",
    },
    {
        "id": "nb_weird_skill",
        "category": "truth",
        "title": "冷门小技能坦白局",
        "text": "分享一个你拥有、或者你特别想拥有的「没啥大用但挺好玩」的冷门技能！",
    },
    # roleplay (7)
    {
        "id": "nb_news_anchor",
        "category": "roleplay",
        "title": "突发新闻播报员",
        "text": "立刻用极其严肃的晚间新闻播报腔，向大家播报你刚刚踩爆数字炸弹的现场快讯！",
    },
    {
        "id": "nb_wuxia_hero",
        "category": "roleplay",
        "title": "江湖大侠抱拳礼",
        "text": "接下来 2 句话必须全程使用古风江湖侠客口吻，先抱拳承认技不如人！",
    },
    {
        "id": "nb_time_traveler",
        "category": "roleplay",
        "title": "2099 时空来信",
        "text": "假装自己刚从 2099 年穿越回来，用两句话认真剧透对方今天即将遇到的好运。",
    },
    {
        "id": "nb_detective_alibi",
        "category": "roleplay",
        "title": "名侦探甩锅推理",
        "text": "化身柯南式名侦探，用一本正经的推理口吻证明「刚才那个炸弹其实是巧合」！",
    },
    {
        "id": "nb_royal_butler",
        "category": "roleplay",
        "title": "优雅管家致意",
        "text": "用英伦贵族管家的超礼貌腔调，向本局胜出者献上一句华丽的赞美。",
    },
    {
        "id": "nb_sports_caster",
        "category": "roleplay",
        "title": "热血解说员附体",
        "text": "像电竞总决赛解说一样，激情复盘刚才最后一步惊天踩雷的「绝杀瞬间」！",
    },
    {
        "id": "nb_cat_review",
        "category": "roleplay",
        "title": "傲娇猫猫日记",
        "text": "用一只高冷傲娇小猫的口吻，点评一下刚才这局数字炸弹玩得怎么样。",
    },
    # lucky (6)
    {
        "id": "nb_reverse_shield",
        "category": "lucky",
        "title": "彩蛋反转 · 免罪护盾",
        "text": "幸运彩蛋！虽然踩中了炸弹，但你触发了「免罪护盾」，不仅免受惩罚，还能反过来问对方一个轻松小问题！",
    },
    {
        "id": "nb_lucky_number",
        "category": "lucky",
        "title": "幸运数字祝福卡",
        "text": "彩蛋掉落！刚才引爆的数字变身今日幸运码，由对方为你送上一句今日份好运祝福！",
    },
    {
        "id": "nb_co_op_cheer",
        "category": "lucky",
        "title": "双人击掌彩蛋",
        "text": "和平彩蛋卡：本局没有输家！双方互相说一句「今天也辛苦啦」然后决定要不要开下一局！",
    },
    {
        "id": "nb_plot_armor",
        "category": "lucky",
        "title": "主角光环加身",
        "text": "触发主角彩蛋：引爆者获得「下一局指定区间权」，可以任选下一局的数字范围（如 1~50 或 1~1000）！",
    },
    {
        "id": "nb_sweet_pass",
        "category": "lucky",
        "title": "撒娇豁免券",
        "text": "彩蛋掉落：获得一次「卖萌豁免权」，只要发一个可爱表情或一句软话，本轮惩罚自动抵消！",
    },
    {
        "id": "nb_director_token",
        "category": "lucky",
        "title": "主题点播彩蛋",
        "text": "隐藏彩蛋！引爆者可免于惩罚，改为指定下一轮闲聊的一个有趣话题，大家一起聊三分钟！",
    },
)


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _normalize_card_category(raw: Any) -> str:
    text = _clean(raw, 24).lower()
    if not text:
        return "custom"
    mapped = _CARD_CATEGORY_ALIASES.get(text)
    if mapped:
        return mapped
    for alias, cat in _CARD_CATEGORY_ALIASES.items():
        if alias in text:
            return cat
    return "custom"


def _parse_range_args(
    *,
    low: Any = None,
    high: Any = None,
    range_expr: str = "",
) -> tuple[int, int]:
    """Parse optional range arguments into a validated ``(low, high)`` pair."""
    expr = _clean(range_expr, 40)
    parsed_low: int | None = None
    parsed_high: int | None = None

    if expr:
        m_range = _RANGE_EXPR_RE.fullmatch(expr)
        if m_range:
            parsed_low = int(m_range.group(1))
            parsed_high = int(m_range.group(2))
        else:
            m_int = _INT_ONLY_RE.fullmatch(expr)
            if m_int:
                parsed_low = _DEFAULT_LOW
                parsed_high = int(m_int.group(1))
            else:
                raise ValueError(
                    f"无法识别区间「{expr}」，请使用如 1..100、1-200、1~1000 或直接填上限（如 50 / 200）。"
                )

    if low not in (None, ""):
        try:
            parsed_low = int(low)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"下限必须是整数：{low}") from exc
    if high not in (None, ""):
        try:
            parsed_high = int(high)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"上限必须是整数：{high}") from exc

    eff_low = _DEFAULT_LOW if parsed_low is None else parsed_low
    eff_high = _DEFAULT_HIGH if parsed_high is None else parsed_high
    if eff_low > eff_high:
        eff_low, eff_high = eff_high, eff_low
    if eff_low < _MIN_ALLOWED_NUM or eff_high > _MAX_ALLOWED_NUM:
        raise ValueError(
            f"数字区间需在 {_MIN_ALLOWED_NUM} ~ {_MAX_ALLOWED_NUM} 之间。"
        )
    if eff_high - eff_low < _MIN_RANGE_SPAN:
        raise ValueError(f"区间跨度至少需要 {_MIN_RANGE_SPAN}（例如 1 ~ 3 以上）。")
    return eff_low, eff_high


def _extract_user_guess(text: str) -> tuple[int | None, bool]:
    """Extract a natural-language user guess.

    Returns ``(number, is_explicit)`` where ``is_explicit=True`` indicates an explicit
    guess phrase like ``"我猜 42"`` (as opposed to a bare integer ``"42"``).
    Unrelated long messages return ``(None, False)``.
    """
    raw = str(text or "").strip()
    if not raw or raw[0] in {"/", "／", "!", "！"}:
        return None, False
    if len(raw) > 36:
        return None, False

    m_bare = _BARE_NUMBER_RE.fullmatch(raw)
    if m_bare:
        return int(m_bare.group(1)), False

    m_explicit = _USER_GUESS_PHRASE_RE.fullmatch(raw)
    if m_explicit:
        return int(m_explicit.group(1)), True

    return None, False


def _extract_bot_guess(text: str) -> int | None:
    """Extract a single explicit Bot guess from a natural Bot reply."""
    raw = str(text or "").strip()
    if not raw or raw[0] in {"/", "／", "!", "！"}:
        return None
    for marker in _BOT_SKIP_MARKERS:
        if marker in raw:
            return None
    matches = list(_BOT_GUESS_PHRASE_RE.finditer(raw))
    if len(matches) != 1:
        return None
    return int(matches[0].group(1))


class NumberBombGame(BaseChatGame):
    """Chat-native Number Bomb game with spoiler-free hints & private-scoped cards."""

    descriptor = ChatGameDescriptor(
        game_id="number_bomb",
        name="数字炸弹",
        tagline="暗藏神秘引爆数字，步步逼近惊险区间，踩雷抽取趣味惩罚/彩蛋卡",
        description=(
            "纯聊天即时互动的数字炸弹玩法：系统在设定区间内暗箱藏入一颗炸弹数字，"
            "用户与 Bot 或群友轮流报数，每次安全报数都会收紧危险区间；"
            "精准踩中炸弹立刻引爆并自动抽取轻松趣味彩蛋/惩罚卡，支持按私聊定向定制专属卡片。"
        ),
        category="party_game",
        icon="flame",
        tool_name="game_companion_chat_game",
        commands=("/game 炸弹", "/game 数字炸弹"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path | str,
        *,
        round_ttl_seconds: int = _DEFAULT_ROUND_TTL_SECONDS,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)
        self.round_ttl_seconds = max(300, int(round_ttl_seconds))

        self._builtin_cards: list[dict[str, Any]] = [
            {
                **deepcopy(item),
                "category_label": CARD_CATEGORIES.get(item["category"], item["category"]),
                "builtin": True,
                "enabled": True,
                "private_targets": [],
            }
            for item in BUILTIN_BOMB_CARDS
        ]
        self._builtin_by_id: dict[str, dict[str, Any]] = {
            item["id"]: item for item in self._builtin_cards
        }
        self._custom_cards: dict[str, dict[str, Any]] = {}
        self._rounds: dict[str, dict[str, Any]] = {}
        self._recent_cards: dict[str, list[str]] = {}
        self._recent_booms: dict[str, list[dict[str, Any]]] = {}
        self._conv_stats: dict[str, dict[str, Any]] = {}
        self._stats: dict[str, int] = {
            "total_rounds": 0,
            "total_guesses": 0,
            "total_booms": 0,
            "user_booms": 0,
            "bot_booms": 0,
            "total_cancelled": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "round_ttl_seconds" in settings:
                try:
                    self.round_ttl_seconds = max(300, int(settings["round_ttl_seconds"]))
                except (TypeError, ValueError):
                    pass

    # ------------------------------------------------------------------
    # Custom surprise/penalty card CRUD & private_targets scoping
    # ------------------------------------------------------------------

    def _validate_custom_card(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise TypeError("自定义彩蛋/惩罚卡必须是 JSON 对象。")
        raw_id = _clean(
            payload.get("id") or payload.get("card_id") or payload.get("item_id") or payload.get("penalty_id"),
            48,
        ).lower()
        if raw_id:
            if not _CARD_ID_RE.fullmatch(raw_id):
                raise ValueError("卡片 ID 仅支持 2-48 位小写字母、数字、下划线或短横线。")
            cid = raw_id
        else:
            cid = f"nbc_{secrets.token_hex(4)}"

        text = _clean(
            payload.get("text")
            or payload.get("content")
            or payload.get("penalty")
            or payload.get("card"),
            200,
        )
        if len(text) < 2:
            raise ValueError("彩蛋/惩罚卡内容至少需要 2 个字。")
        title = _clean(payload.get("title") or payload.get("name"), 40) or text[:14]
        category = _normalize_card_category(payload.get("category") or "custom")
        private_targets = normalize_private_targets(payload.get("private_targets"))
        enabled = payload.get("enabled", True) is not False
        return {
            "id": cid,
            "title": title,
            "text": text,
            "category": category,
            "category_label": CARD_CATEGORIES.get(category, category),
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
        }

    def save_custom_item(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Create or update a custom surprise/penalty card with private_targets scoping."""
        item = self._validate_custom_card(payload)
        cid = item["id"]
        with self._lock:
            if cid in self._builtin_by_id:
                raise ValueError(f"卡片 ID「{cid}」与内置卡片冲突，请更换。")
            if cid not in self._custom_cards and len(self._custom_cards) >= _MAX_CUSTOM_CARDS:
                raise ValueError(f"自定义彩蛋/惩罚卡数量已达上限（{_MAX_CUSTOM_CARDS} 张）。")
            self._custom_cards[cid] = item
            self._save_locked()
            return deepcopy(item)

    def save_custom_card(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return self.save_custom_item(payload)

    def delete_custom_item(self, item_id: str) -> bool:
        """Delete a custom surprise/penalty card by ID."""
        cid = str(item_id or "").strip()
        with self._lock:
            if cid in self._builtin_by_id:
                raise ValueError(f"内置卡片「{cid}」不支持删除。")
            if cid not in self._custom_cards:
                raise ValueError(f"找不到自定义彩蛋/惩罚卡：{cid}")
            del self._custom_cards[cid]
            self._save_locked()
            return True

    def delete_custom_card(self, card_id: str) -> bool:
        return self.delete_custom_item(card_id)

    def visible_items(
        self,
        conv: ChatConversation | None,
        *,
        category: str = "",
        include_disabled: bool = False,
    ) -> list[dict[str, Any]]:
        """Return all cards visible to ``conv`` respecting strict ``private_targets`` scoping."""
        cat_query = _normalize_card_category(category) if _clean(category, 24) else ""
        with self._lock:
            items: list[dict[str, Any]] = []
            for card in self._builtin_cards:
                if cat_query and card["category"] != cat_query:
                    continue
                items.append(deepcopy(card))
            for card in self._custom_cards.values():
                if not include_disabled and card.get("enabled", True) is False:
                    continue
                if not is_target_visible(card.get("private_targets"), conv):
                    continue
                if cat_query and card.get("category") != cat_query:
                    continue
                items.append(deepcopy(card))
            return items

    def visible_cards(
        self,
        conv: ChatConversation | None,
        *,
        category: str = "",
        include_disabled: bool = False,
    ) -> list[dict[str, Any]]:
        return self.visible_items(conv, category=category, include_disabled=include_disabled)

    def _pick_card_locked(self, conv: ChatConversation) -> dict[str, Any]:
        candidates = self.visible_items(conv, include_disabled=False)
        if not candidates:
            return {
                "id": "nb_fallback",
                "title": "暖心夸夸卡",
                "text": "立刻真诚地夸奖对方一句，作为本轮引爆数字炸弹的趣味彩蛋！",
                "category": "playful",
                "category_label": CARD_CATEGORIES["playful"],
                "builtin": True,
            }
        conv_key = conv.canonical_key
        recent = set(self._recent_cards.get(conv_key, ()))
        fresh = [c for c in candidates if c["id"] not in recent]
        chosen = self._rng.choice(fresh or candidates)
        hist = self._recent_cards.setdefault(conv_key, [])
        hist.append(chosen["id"])
        if len(hist) > _MAX_RECENT_CARDS:
            del hist[:-_MAX_RECENT_CARDS]
        return deepcopy(chosen)

    # ------------------------------------------------------------------
    # Core game flow
    # ------------------------------------------------------------------

    def has_active_round(
        self, conv_or_key: ChatConversation | str, *, now: float | None = None
    ) -> bool:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        ts = float(time.time() if now is None else now)
        with self._lock:
            round_data = self._rounds.get(conv_key)
            if round_data is None or round_data.get("status") != "active":
                return False
            return float(round_data.get("expires_at", 0.0)) > ts

    def start_round(
        self,
        conv: ChatConversation,
        *,
        low: int | None = None,
        high: int | None = None,
        range_expr: str = "",
        mode: str = "versus",
        first_turn: str = "user",
        custom_penalty: str = "",
        secret_bomb: int | None = None,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Start a fresh Number Bomb round; NEVER reveals the secret bomb."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)

        eff_low, eff_high = _parse_range_args(low=low, high=high, range_expr=range_expr)
        norm_mode: GameMode = "solo" if str(mode or "").strip().lower() == "solo" else "versus"
        if conv.scope == "group":
            norm_first = "any"
        elif norm_mode == "solo":
            norm_first = "user"
        else:
            norm_first = "bot" if str(first_turn or "").strip().lower() == "bot" else "user"

        if secret_bomb is not None:
            bomb_val = int(secret_bomb)
            if not (eff_low <= bomb_val <= eff_high):
                raise ValueError(f"秘密炸弹必须在区间 {eff_low} ~ {eff_high} 内。")
        else:
            bomb_val = self._rng.randint(eff_low, eff_high)

        cleaned_penalty = _clean(custom_penalty, 180)
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            round_data: dict[str, Any] = {
                "round_id": f"bomb-{secrets.token_hex(4)}",
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "scope": conv.scope,
                "mode": norm_mode,
                "status": "active",
                "initial_low": eff_low,
                "initial_high": eff_high,
                "low": eff_low,
                "high": eff_high,
                "bomb": bomb_val,
                "next_turn": norm_first,
                "custom_penalty": cleaned_penalty,
                "guesses": [],
                "detonated_by": "",
                "detonated_by_role": "",
                "detonated_by_id": "",
                "drawn_card": None,
                "created_at": round(ts, 3),
                "expires_at": round(ts + self.round_ttl_seconds, 3),
                "exploded_at": 0.0,
            }
            self._rounds[conv_key] = round_data
            self._stats["total_rounds"] += 1
            cstats = self._conv_stats.setdefault(
                conv_key,
                {"rounds": 0, "guesses": 0, "user_booms": 0, "bot_booms": 0, "last_boom_at": 0.0},
            )
            cstats["rounds"] = int(cstats.get("rounds", 0)) + 1
            self._enforce_caps_locked()
            self._save_locked()

            view = self._round_view(round_data, viewer="bot")
            turn_note = (
                "现在由你（Bot）先报第一个数字，直接调用 guess 报数吧！"
                if norm_first == "bot"
                else ("群里任意成员或 Bot 都可以报数！" if conv.scope == "group" else "请先邀请对方报第一个数字！")
            )
            view["narration_hint"] = (
                f"数字炸弹已开局！当前安全区间 {eff_low} ~ {eff_high}，炸弹数字对你完全保密。"
                f"{turn_note}"
            )
            return view

    def make_guess(
        self,
        conv: ChatConversation,
        guess: int | str,
        *,
        actor_role: str = "user",
        actor_name: str = "",
        actor_id: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Submit a guess for the active round and update bounds or trigger BOOM!"""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        try:
            num = int(str(guess).strip())
        except (TypeError, ValueError) as exc:
            raise ValueError(f"请提供一个有效的整数猜测：{guess}") from exc

        norm_role = "bot" if str(actor_role or "").strip().lower() == "bot" else "user"
        eff_name = _clean(actor_name, 40) or ("Bot" if norm_role == "bot" else (conv.sender_name or "你"))
        eff_id = _clean(actor_id, 64) or ("bot" if norm_role == "bot" else conv.sender_id)
        ts = float(time.time() if now is None else now)

        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            round_data = self._rounds.get(conv_key)
            if round_data is None or round_data.get("status") != "active":
                raise ValueError("当前会话没有进行中的数字炸弹，发 /game 炸弹 即可开一局！")

            cur_low = int(round_data["low"])
            cur_high = int(round_data["high"])
            if num < cur_low or num > cur_high:
                raise ValueError(
                    f"数字 {num} 不在当前危险区间 {cur_low} ~ {cur_high} 内哦，请换一个区间内的数字！"
                )

            secret_bomb = int(round_data["bomb"])
            guesses: list[dict[str, Any]] = round_data["guesses"]
            self._stats["total_guesses"] += 1
            cstats = self._conv_stats.setdefault(
                conv_key,
                {"rounds": 1, "guesses": 0, "user_booms": 0, "bot_booms": 0, "last_boom_at": 0.0},
            )
            cstats["guesses"] = int(cstats.get("guesses", 0)) + 1

            # BOOM!
            if num == secret_bomb:
                custom_pen = str(round_data.get("custom_penalty") or "").strip()
                if custom_pen:
                    card: dict[str, Any] = {
                        "id": "nb_round_custom",
                        "title": "本局自定义赌注",
                        "text": custom_pen,
                        "category": "custom",
                        "category_label": CARD_CATEGORIES["custom"],
                        "builtin": False,
                    }
                else:
                    card = self._pick_card_locked(conv)

                guesses.append(
                    {
                        "guess": num,
                        "actor_role": norm_role,
                        "actor_name": eff_name,
                        "actor_id": eff_id,
                        "result": "boom",
                        "bounds_after": [num, num],
                        "ts": round(ts, 3),
                    }
                )
                round_data["status"] = "exploded"
                round_data["detonated_by"] = eff_name
                round_data["detonated_by_role"] = norm_role
                round_data["detonated_by_id"] = eff_id
                round_data["drawn_card"] = card
                round_data["exploded_at"] = round(ts, 3)
                round_data["next_turn"] = ""

                self._stats["total_booms"] += 1
                if norm_role == "bot":
                    self._stats["bot_booms"] += 1
                    cstats["bot_booms"] = int(cstats.get("bot_booms", 0)) + 1
                else:
                    self._stats["user_booms"] += 1
                    cstats["user_booms"] = int(cstats.get("user_booms", 0)) + 1
                cstats["last_boom_at"] = round(ts, 3)

                boom_record = {
                    "round_id": round_data["round_id"],
                    "conversation_key": conv_key,
                    "conversation_label": round_data.get("conversation_label", conv_key),
                    "bomb": secret_bomb,
                    "initial_range": [round_data["initial_low"], round_data["initial_high"]],
                    "guess_count": len(guesses),
                    "detonated_by": eff_name,
                    "detonated_by_role": norm_role,
                    "card_id": card["id"],
                    "card_title": card["title"],
                    "card_text": card["text"],
                    "exploded_at": round(ts, 3),
                }
                hist = self._recent_booms.setdefault(conv_key, [])
                hist.append(boom_record)
                if len(hist) > _MAX_RECENT_BOOMS_PER_CONV:
                    del hist[:-_MAX_RECENT_BOOMS_PER_CONV]
                self._enforce_caps_locked()
                self._save_locked()

                summary = (
                    f"💥 BOOM！数字炸弹引爆！{eff_name} 精准踩中了炸弹数字【{secret_bomb}】"
                    f"（本局共猜 {len(guesses)} 步）！\n"
                    f"🎴 彩蛋/惩罚卡【{card['title']}】：{card['text']}"
                )
                return {
                    "result": "boom",
                    "exploded": True,
                    "round_id": round_data["round_id"],
                    "guess": num,
                    "bomb": secret_bomb,
                    "guess_count": len(guesses),
                    "detonated_by": eff_name,
                    "detonated_by_role": norm_role,
                    "card": deepcopy(card),
                    "conversation_stats": dict(cstats),
                    "summary": summary,
                    "narration_hint": (
                        f"数字炸弹刚刚引爆！{eff_name} 踩中了 {secret_bomb}，抽到彩蛋/惩罚卡「{card['title']}」：{card['text']}。"
                        "请用欢快自然的口吻接话互动并配合执行或调侃卡片内容，也可以顺势问要不要再来一局！"
                    ),
                }

            # SAFE guess -> shrink inclusive bounds strictly past `num`
            if num < secret_bomb:
                new_low = num + 1
                new_high = cur_high
                direction = "too_low"
            else:
                new_low = cur_low
                new_high = num - 1
                direction = "too_high"

            round_data["low"] = new_low
            round_data["high"] = new_high
            if conv.scope == "group":
                next_turn = "any"
            elif round_data.get("mode") == "solo":
                next_turn = "user"
            else:
                next_turn = "user" if norm_role == "bot" else "bot"
            round_data["next_turn"] = next_turn

            guesses.append(
                {
                    "guess": num,
                    "actor_role": norm_role,
                    "actor_name": eff_name,
                    "actor_id": eff_id,
                    "result": "safe",
                    "direction": direction,
                    "bounds_after": [new_low, new_high],
                    "ts": round(ts, 3),
                }
            )
            self._save_locked()

            remaining = new_high - new_low + 1
            if remaining == 1:
                bound_line = f"😱 惊险存活！当前危险区间已被逼到唯一数字 {new_low}，下一位必爆！"
            else:
                bound_line = f"✅ 安全！{eff_name} 报了 {num}，当前危险区间缩小到 {new_low} ~ {new_high}（剩余 {remaining} 个数字）。"

            if next_turn == "bot":
                turn_line = "轮到 Bot 报数啦！"
                hint = (
                    f"{eff_name} 报了 {num} 安全过关！现在危险区间缩小到 {new_low} ~ {new_high}，轮到你（Bot）报数。"
                    f"炸弹数字对你严格保密，请从 {new_low} ~ {new_high} 中选一个数字并调用 "
                    'game_companion_chat_game(game="number_bomb", action="guess", count=你的数字) 报数！'
                )
            elif next_turn == "any":
                turn_line = "欢迎下一位群友或 Bot 继续报数！"
                hint = (
                    f"群聊数字炸弹进行中：{eff_name} 报了 {num} 安全，当前危险区间 {new_low} ~ {new_high}。"
                    "若轮到你出数请调用 guess 工具，或热闹起哄邀请下一位群友接力！"
                )
            else:
                turn_line = "轮到你继续报数啦（直接发数字即可）！"
                hint = (
                    f"你报的 {num} 安全过关！当前危险区间缩小到 {new_low} ~ {new_high}，现在轮到对方报数。"
                    "请用轻松调侃的口吻把新区间抛给对方继续猜！"
                )

            summary = f"{bound_line}\n👉 {turn_line}"
            return {
                "result": "safe",
                "exploded": False,
                "round_id": round_data["round_id"],
                "guess": num,
                "actor_name": eff_name,
                "actor_role": norm_role,
                "low": new_low,
                "high": new_high,
                "remaining_count": remaining,
                "guess_count": len(guesses),
                "next_turn": next_turn,
                "summary": summary,
                "narration_hint": hint,
            }

    def status(
        self,
        conv: ChatConversation,
        *,
        viewer: ViewerKind = "bot",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Return spoiler-free status for bot/user (bomb is ONLY visible after boom or to admin)."""
        norm_viewer: ViewerKind = viewer if viewer in {"bot", "user", "admin"} else "bot"
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            conv_key = conv.canonical_key
            round_data = self._rounds.get(conv_key)
            cstats = dict(
                self._conv_stats.get(
                    conv_key,
                    {"rounds": 0, "guesses": 0, "user_booms": 0, "bot_booms": 0, "last_boom_at": 0.0},
                )
            )
            active = round_data is not None and round_data.get("status") == "active"
            return {
                "enabled": self.enabled,
                "viewer": norm_viewer,
                "has_active_round": active,
                "active_round": (
                    self._round_view(round_data, viewer=norm_viewer) if active and round_data else None
                ),
                "last_round": (
                    self._round_view(round_data, viewer=norm_viewer)
                    if round_data is not None and not active
                    else None
                ),
                "conversation_stats": cstats,
                "visible_card_count": len(self.visible_items(conv, include_disabled=False)),
            }

    def cancel_round(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            existing = self._rounds.pop(conv_key, None)
            if existing is None or existing.get("status") != "active":
                return {
                    "cancelled": False,
                    "conversation_key": conv_key,
                    "round_id": "",
                    "message": "当前会话没有进行中的数字炸弹。",
                }
            self._stats["total_cancelled"] += 1
            self._save_locked()
            return {
                "cancelled": True,
                "conversation_key": conv_key,
                "round_id": str(existing.get("round_id") or ""),
                "message": "已取消本局数字炸弹，随时可以重新开局！",
            }

    def reset_conversation(self, conv_or_key: ChatConversation | str) -> dict[str, Any]:
        """Reset all active rounds, recent memory, and stats for one conversation."""
        conv_key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            had_round = self._rounds.pop(conv_key, None) is not None
            had_stats = self._conv_stats.pop(conv_key, None) is not None
            had_recent = self._recent_cards.pop(conv_key, None) is not None
            had_booms = self._recent_booms.pop(conv_key, None) is not None
            cleared = had_round or had_stats or had_recent or had_booms
            if cleared:
                self._save_locked()
            return {
                "reset": cleared,
                "conversation_key": conv_key,
                "had_active_round": had_round,
                "had_history": had_stats or had_booms,
                "message": (
                    f"已重置会话 {conv_key} 的数字炸弹状态与记录。"
                    if cleared
                    else f"会话 {conv_key} 当前没有可重置的数字炸弹记录。"
                ),
            }

    def _round_view(
        self,
        round_data: Mapping[str, Any],
        *,
        viewer: ViewerKind,
    ) -> dict[str, Any]:
        status = str(round_data.get("status") or "active")
        low = int(round_data["low"])
        high = int(round_data["high"])
        guesses = list(round_data.get("guesses") or ())
        recent_guesses = [
            {
                "guess": g["guess"],
                "actor_name": g.get("actor_name", ""),
                "actor_role": g.get("actor_role", ""),
                "result": g.get("result", "safe"),
            }
            for g in guesses[-12:]
        ]
        view: dict[str, Any] = {
            "round_id": round_data["round_id"],
            "conversation_key": round_data["conversation_key"],
            "scope": round_data.get("scope", "private"),
            "mode": round_data.get("mode", "versus"),
            "status": status,
            "initial_low": int(round_data["initial_low"]),
            "initial_high": int(round_data["initial_high"]),
            "low": low,
            "high": high,
            "remaining_count": max(0, high - low + 1),
            "next_turn": str(round_data.get("next_turn") or ""),
            "guess_count": len(guesses),
            "recent_guesses": recent_guesses,
            "has_custom_penalty": bool(round_data.get("custom_penalty")),
            "created_at": round_data.get("created_at", 0.0),
            "expires_at": round_data.get("expires_at", 0.0),
        }
        # STRICT ZERO-LEAK: never expose `bomb` to bot or user while active!
        if status == "exploded" or viewer == "admin":
            view["bomb"] = int(round_data["bomb"])
            view["custom_penalty"] = str(round_data.get("custom_penalty") or "")
        if status == "exploded":
            view["detonated_by"] = str(round_data.get("detonated_by") or "")
            view["detonated_by_role"] = str(round_data.get("detonated_by_role") or "")
            view["drawn_card"] = deepcopy(round_data.get("drawn_card"))
            view["exploded_at"] = round_data.get("exploded_at", 0.0)
        return view

    # ------------------------------------------------------------------
    # Seamless natural-language hooks & spoiler-free LLM context hint
    # ------------------------------------------------------------------

    def on_user_message(
        self,
        conv: ChatConversation,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Detect natural-language number guesses during an active round."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return []
        ts = float(time.time() if now is None else now)
        if not self.has_active_round(conv, now=ts):
            return []

        guessed_num, is_explicit = _extract_user_guess(text)
        if guessed_num is None:
            return []

        with self._lock:
            round_data = self._rounds.get(conv.canonical_key)
            if round_data is None or round_data.get("status") != "active":
                return []
            cur_low = int(round_data["low"])
            cur_high = int(round_data["high"])
            if guessed_num < cur_low or guessed_num > cur_high:
                if not is_explicit:
                    # Bare numbers outside current bounds (e.g. "666", "233") are ignored
                    return []
                return [
                    {
                        "game_id": self.descriptor.game_id,
                        "event": "out_of_range",
                        "round_id": round_data["round_id"],
                        "guess": guessed_num,
                        "low": cur_low,
                        "high": cur_high,
                        "summary": f"⚠️ {guessed_num} 不在当前危险区间 {cur_low} ~ {cur_high} 内哦，请猜这个范围内的数字！",
                    }
                ]

        res = self.make_guess(
            conv,
            guessed_num,
            actor_role="user",
            actor_name=conv.sender_name or "你",
            actor_id=conv.sender_id,
            now=ts,
        )
        event_kind = "boom" if res["exploded"] else "safe_guess"
        return [
            {
                "game_id": self.descriptor.game_id,
                "event": event_kind,
                **res,
            }
        ]

    def on_bot_reply(
        self,
        conv: ChatConversation,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Optionally track an explicit natural-language guess made by Bot in chat."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return []
        ts = float(time.time() if now is None else now)
        if not self.has_active_round(conv, now=ts):
            return []

        guessed_num = _extract_bot_guess(text)
        if guessed_num is None:
            return []

        with self._lock:
            round_data = self._rounds.get(conv.canonical_key)
            if round_data is None or round_data.get("status") != "active":
                return []
            # Only passively capture Bot reply when Bot can legitimately act now
            # and the number is strictly within the active candidate interval.
            if round_data.get("next_turn") not in {"bot", "any"}:
                return []
            cur_low = int(round_data["low"])
            cur_high = int(round_data["high"])
            if not (cur_low <= guessed_num <= cur_high):
                return []

        res = self.make_guess(
            conv,
            guessed_num,
            actor_role="bot",
            actor_name="Bot",
            actor_id="bot",
            now=ts,
        )
        event_kind = "boom" if res["exploded"] else "safe_guess"
        return [
            {
                "game_id": self.descriptor.game_id,
                "event": event_kind,
                **res,
            }
        ]

    def inspect_message(
        self,
        conv: ChatConversation,
        speaker: str,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        norm_speaker = str(speaker or "").strip().lower()
        if norm_speaker == "user":
            return self.on_user_message(conv, text, now=now)
        if norm_speaker == "bot":
            return self.on_bot_reply(conv, text, now=now)
        return []

    def build_context_hint(
        self,
        conv: ChatConversation,
        *,
        now: float | None = None,
    ) -> str:
        """Build a strictly spoiler-free LLM context hint (NEVER reveals secret bomb!)."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return ""
        ts = float(time.time() if now is None else now)
        with self._lock:
            self._prune_expired_locked(ts)
            round_data = self._rounds.get(conv.canonical_key)
            if round_data is None or round_data.get("status") != "active":
                return ""
            low = int(round_data["low"])
            high = int(round_data["high"])
            init_low = int(round_data["initial_low"])
            init_high = int(round_data["initial_high"])
            guesses = round_data.get("guesses") or []
            next_turn = str(round_data.get("next_turn") or "user")
            recent_nums = "、".join(str(g["guess"]) for g in guesses[-6:])

        if next_turn == "bot":
            turn_desc = (
                f"当前轮到你（Bot）报数！请从 {low} ~ {high} 中选一个数字并调用 "
                'game_companion_chat_game(game="number_bomb", action="guess", count=你的数字) 真实报数，'
                "严禁自己编造是否引爆。"
            )
        elif next_turn == "any":
            turn_desc = (
                f"群聊多人轮流模式：任何群友或你都可以报 {low} ~ {high} 之间的数字；"
                '若轮到你出数请调用 game_companion_chat_game(game="number_bomb", action="guess", count=你的数字)。'
            )
        else:
            turn_desc = (
                f"当前等待对方从 {low} ~ {high} 中报数（对方直接发数字即可触发系统判定）。"
                "若本轮在聊别的，正常闲聊即可不必强行打断。"
            )

        lines = [
            "<game_companion_active_number_bomb>",
            f"【系统状态·数字炸弹进行中】初始区间 {init_low} ~ {init_high}，当前安全待猜区间：{low} ~ {high}（已猜 {len(guesses)} 步）。",
            "安全保密规则：隐藏炸弹数字保存在服务端，你完全看不到也无法预知结果。",
        ]
        if recent_nums:
            lines.append(f"最近安全报数：{recent_nums}")
        lines.append(turn_desc)
        lines.append("</game_companion_active_number_bomb>")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Command, LLM Tool & Admin dispatch
    # ------------------------------------------------------------------

    def handle_command(
        self,
        conv: ChatConversation,
        args: str = "",
        *,
        now: float | None = None,
    ) -> str:
        """Handle chat slash commands such as ``/game 炸弹 [范围|数字|状态|取消|卡片]``."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            return reason

        raw = _clean(args, 180)
        ts = float(time.time() if now is None else now)
        tokens = raw.split() if raw else []
        head = tokens[0].lower() if tokens else ""

        if head in {"help", "帮助", "?"}:
            return (
                "💣 数字炸弹玩法指令：\n"
                "• /game 炸弹 — 开启 1~100 数字炸弹（进行中则查看区间）\n"
                "• /game 炸弹 200 或 1-500 — 指定范围开局（支持 50/100/200/1000 或任意区间）\n"
                "• /game 炸弹 42（或直接发数字 42 / 我猜 42）— 报数猜数字\n"
                "• /game 炸弹 状态 / 取消 / 卡片 — 查看当前状态、取消本局或查看彩蛋卡数量"
            )

        if head in {"status", "状态"}:
            st = self.status(conv, viewer="user", now=ts)
            ar = st.get("active_round")
            if not ar:
                cs = st["conversation_stats"]
                return (
                    f"💣 当前没有进行中的数字炸弹（本会话累计已玩 {cs['rounds']} 局，"
                    f"用户引爆 {cs['user_booms']} 次 / Bot 引爆 {cs['bot_booms']} 次）。"
                    "\n发 /game 炸弹 即可开启 1~100 新局！"
                )
            return (
                f"💣 数字炸弹进行中！当前危险区间：{ar['low']} ~ {ar['high']}"
                f"（初始 {ar['initial_low']} ~ {ar['initial_high']}，已猜 {ar['guess_count']} 步）。\n"
                "直接发数字或「我猜 数字」即可报数！"
            )

        if head in {"cancel", "取消", "结束", "stop"}:
            res = self.cancel_round(conv)
            return str(res["message"])

        if head in {"cards", "卡片", "惩罚", "彩蛋"}:
            cards = self.visible_items(conv, include_disabled=False)
            by_cat: dict[str, int] = {}
            for c in cards:
                lbl = CARD_CATEGORIES.get(c["category"], c["category"])
                by_cat[lbl] = by_cat.get(lbl, 0) + 1
            cat_str = " / ".join(f"{k} {v}张" for k, v in by_cat.items())
            return f"🎴 当前会话可用数字炸弹彩蛋/惩罚卡共 {len(cards)} 张（{cat_str}）。"

        if head in {"start", "new", "restart", "开始", "开局", "新开", "重开"}:
            tail = " ".join(tokens[1:]).strip()
            custom_penalty = ""
            range_part = tail
            if "//" in tail:
                range_part, custom_penalty = [s.strip() for s in tail.split("//", 1)]
            try:
                view = self.start_round(
                    conv,
                    range_expr=range_part,
                    custom_penalty=custom_penalty,
                    now=ts,
                )
            except ValueError as exc:
                return f"❌ {exc}"
            return (
                f"💣 数字炸弹已就位！秘密炸弹已藏入 {view['low']} ~ {view['high']} 之间。\n"
                "直接发数字（如 42）或「我猜 42」开始轮流排雷，踩中炸弹立刻抽取趣味彩蛋/惩罚卡！"
            )

        # Bare command: show status if active, otherwise start default 1..100
        if not raw:
            if self.has_active_round(conv, now=ts):
                return self.handle_command(conv, "状态", now=ts)
            view = self.start_round(conv, now=ts)
            return (
                f"💣 数字炸弹已就位！秘密炸弹已藏入 {view['low']} ~ {view['high']} 之间。\n"
                "直接发数字（如 42）或「我猜 42」开始轮流排雷，踩中炸弹立刻抽取趣味彩蛋/惩罚卡！"
            )

        # Explicit guess subcommand ("猜 42" / "guess 42")
        if head in {"guess", "猜", "报", "报数"} and len(tokens) >= 2:
            try:
                res = self.make_guess(
                    conv,
                    tokens[1],
                    actor_role="user",
                    actor_name=conv.sender_name or "你",
                    actor_id=conv.sender_id,
                    now=ts,
                )
                return str(res["summary"])
            except ValueError as exc:
                return f"❌ {exc}"

        # Range expression (e.g. "1-200", "1..50", "1~1000") -> start new round
        if _RANGE_EXPR_RE.fullmatch(raw):
            try:
                view = self.start_round(conv, range_expr=raw, now=ts)
                return (
                    f"💣 数字炸弹已就位！秘密炸弹已藏入 {view['low']} ~ {view['high']} 之间。\n"
                    "直接发数字（如 42）开始轮流排雷吧！"
                )
            except ValueError as exc:
                return f"❌ {exc}"

        # Single integer: guess if round is active, else treat as upper bound 1..N to start!
        if _INT_ONLY_RE.fullmatch(raw):
            if self.has_active_round(conv, now=ts):
                try:
                    res = self.make_guess(
                        conv,
                        raw,
                        actor_role="user",
                        actor_name=conv.sender_name or "你",
                        actor_id=conv.sender_id,
                        now=ts,
                    )
                    return str(res["summary"])
                except ValueError as exc:
                    return f"❌ {exc}"
            try:
                view = self.start_round(conv, range_expr=raw, now=ts)
                return (
                    f"💣 数字炸弹已就位！秘密炸弹已藏入 {view['low']} ~ {view['high']} 之间。\n"
                    "直接发数字（如 42）开始轮流排雷吧！"
                )
            except ValueError as exc:
                return f"❌ {exc}"

        return (
            "未识别的数字炸弹参数。发 /game 炸弹 开始 1~100，/game 炸弹 200 开启 1~200，"
            "进行中直接发 /game 炸弹 <数字> 报数，或 /game 炸弹 帮助 查看说明。"
        )

    def handle_tool(
        self,
        conv: ChatConversation,
        action: str = "status",
        params: Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Ergonomic tool dispatcher delegating to :meth:`handle_tool_action`."""
        merged: dict[str, Any] = dict(params or {})
        if kwargs:
            merged.update(kwargs)
        return self.handle_tool_action(conv, action, merged)

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act_raw = str(action or "status").strip().lower()
        act = {
            "start": "start",
            "new": "start",
            "restart": "start",
            "开始": "start",
            "开局": "start",
            "新开": "start",
            "guess": "guess",
            "play": "guess",
            "猜": "guess",
            "报数": "guess",
            "status": "status",
            "info": "status",
            "状态": "status",
            "cancel": "cancel",
            "stop": "cancel",
            "取消": "cancel",
            "结束": "cancel",
            "cards": "cards",
            "list_cards": "cards",
            "卡片": "cards",
            "惩罚": "cards",
            "history": "history",
            "stats": "history",
            "战绩": "history",
            "记录": "history",
        }.get(act_raw, act_raw)

        if act == "start":
            low = params.get("low") if params.get("low") is not None else params.get("min_num")
            high = params.get("high") if params.get("high") is not None else params.get("max_num")
            if high is None and params.get("count") not in (None, "", 0):
                high = params.get("count")
            range_expr = str(params.get("range") or params.get("range_expr") or "").strip()
            if not range_expr and low is None and high is None:
                for cand_key in ("target", "text"):
                    cand = str(params.get(cand_key) or "").strip()
                    if cand and (_RANGE_EXPR_RE.fullmatch(cand) or _INT_ONLY_RE.fullmatch(cand)):
                        range_expr = cand
                        break
            return self.start_round(
                conv,
                low=low,
                high=high,
                range_expr=range_expr,
                mode=str(params.get("mode") or "versus"),
                first_turn=str(params.get("first_turn") or "user"),
                custom_penalty=str(params.get("custom_penalty") or params.get("penalty") or ""),
            )

        if act == "guess":
            raw_num = (
                params.get("number")
                if params.get("number") is not None
                else params.get("guess")
                if params.get("guess") is not None
                else params.get("count")
                if params.get("count") not in (None, "")
                else params.get("text")
            )
            if raw_num in (None, ""):
                raise ValueError("请提供要猜的数字（number / guess）。")
            actor_role = str(params.get("actor_role") or params.get("side") or "bot").strip().lower()
            if actor_role not in {"bot", "user"}:
                actor_role = "bot"
            actor_name = str(params.get("actor_name") or "").strip()
            return self.make_guess(
                conv,
                raw_num,
                actor_role=actor_role,
                actor_name=actor_name or ("Bot" if actor_role == "bot" else conv.sender_name),
            )

        if act == "status":
            # Strictly clamp LLM tool status to viewer="bot" (never leaks admin bomb)
            return self.status(conv, viewer="bot")

        if act == "cancel":
            return self.cancel_round(conv)

        if act == "cards":
            cards = self.visible_items(conv, include_disabled=False)
            counts = {k: 0 for k in CARD_CATEGORIES}
            for c in cards:
                cat = str(c.get("category") or "custom")
                counts[cat] = counts.get(cat, 0) + 1
            return {
                "total_cards": len(cards),
                "categories": [
                    {"id": k, "label": v, "count": counts.get(k, 0)}
                    for k, v in CARD_CATEGORIES.items()
                    if counts.get(k, 0) > 0
                ],
            }

        if act == "history":
            with self._lock:
                conv_key = conv.canonical_key
                cstats = dict(
                    self._conv_stats.get(
                        conv_key,
                        {"rounds": 0, "guesses": 0, "user_booms": 0, "bot_booms": 0, "last_boom_at": 0.0},
                    )
                )
                recent = deepcopy(self._recent_booms.get(conv_key, [])[-10:])
            return {"conversation_stats": cstats, "recent_booms": list(reversed(recent))}

        raise ValueError(
            f"不支持的数字炸弹操作：{action}（支持 start / guess / status / cancel / cards / history）"
        )

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act in {"save_custom_item", "save_custom_card", "save_custom_penalty"}:
            raw = (
                payload.get("item")
                if isinstance(payload.get("item"), Mapping)
                else payload.get("card")
                if isinstance(payload.get("card"), Mapping)
                else payload
            )
            saved = self.save_custom_item(raw)
            return {"message": f"自定义数字炸弹彩蛋卡「{saved['title']}」已保存", "item": saved, "card": saved}
        if act in {"delete_custom_item", "delete_custom_card", "delete_custom_penalty"}:
            cid = str(
                payload.get("item_id")
                or payload.get("card_id")
                or payload.get("penalty_id")
                or payload.get("id")
                or ""
            ).strip()
            self.delete_custom_item(cid)
            return {"message": f"已删除自定义彩蛋卡 {cid}"}
        if act == "cancel_round":
            key = str(payload.get("conversation_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                key = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                ).canonical_key
            return self.cancel_round(key)
        if act == "reset_conversation":
            key = str(payload.get("conversation_key") or payload.get("conv_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                key = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                ).canonical_key
            return self.reset_conversation(key)
        raise ValueError(f"不支持的数字炸弹管理操作：{action}")

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_locked(time.time())
            active = sum(1 for r in self._rounds.values() if r.get("status") == "active")
            return {
                **self._stats,
                "active_rounds": active,
                "builtin_cards": len(self._builtin_cards),
                "custom_cards": len(self._custom_cards),
                "total_cards": len(self._builtin_cards) + len(self._custom_cards),
            }

    def get_admin_overview(self) -> dict[str, Any]:
        """Return full Admin overview including config, stats, cards, and active rounds."""
        with self._lock:
            self._prune_expired_locked(time.time())
            active_rounds = [
                self._round_view(r, viewer="admin")
                for r in sorted(
                    self._rounds.values(),
                    key=lambda item: float(item.get("created_at", 0.0)),
                    reverse=True,
                )
            ]
            all_booms: list[dict[str, Any]] = []
            for items in self._recent_booms.values():
                all_booms.extend(items)
            all_booms.sort(key=lambda item: float(item.get("exploded_at", 0.0)), reverse=True)
            builtin_copy = deepcopy(self._builtin_cards)
            custom_copy = [deepcopy(c) for c in self._custom_cards.values()]
            return {
                **self.admin_snapshot(),
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "round_ttl_seconds": self.round_ttl_seconds,
                },
                "stats": self.summary_stats(),
                "categories": [{"id": k, "label": v} for k, v in CARD_CATEGORIES.items()],
                "builtin_items": builtin_copy,
                "custom_items": custom_copy,
                "builtin_cards": deepcopy(builtin_copy),
                "custom_cards": deepcopy(custom_copy),
                "active_rounds": active_rounds,
                "recent_booms": deepcopy(all_booms[:30]),
            }

    def admin_detail(self) -> dict[str, Any]:
        return self.get_admin_overview()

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

    def _enforce_caps_locked(self) -> None:
        if len(self._rounds) > _MAX_ACTIVE_ROUNDS:
            ordered = sorted(
                self._rounds.items(),
                key=lambda kv: float(kv[1].get("created_at", 0.0)),
                reverse=True,
            )[:_MAX_ACTIVE_ROUNDS]
            self._rounds = dict(ordered)
        if len(self._conv_stats) > _MAX_TRACKED_CONVERSATIONS:
            ordered_s = sorted(
                self._conv_stats.items(),
                key=lambda kv: int(kv[1].get("rounds", 0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._conv_stats = dict(ordered_s)
        if len(self._recent_booms) > _MAX_TRACKED_CONVERSATIONS:
            ordered_b = sorted(
                self._recent_booms.items(),
                key=lambda kv: float((kv[1][-1] if kv[1] else {}).get("exploded_at", 0.0)),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._recent_booms = dict(ordered_b)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_cards"), dict):
            for cid, entry in raw["custom_cards"].items():
                if not isinstance(entry, Mapping):
                    continue
                try:
                    norm = self._validate_custom_card({**entry, "id": cid})
                except (ValueError, TypeError, KeyError):
                    norm = None
                if norm is not None and norm["id"] not in self._builtin_by_id:
                    self._custom_cards[norm["id"]] = norm
        if isinstance(raw.get("rounds"), dict):
            now = time.time()
            for key, r in raw["rounds"].items():
                if (
                    isinstance(r, dict)
                    and "bomb" in r
                    and "low" in r
                    and "high" in r
                    and float(r.get("expires_at", 0.0)) > now
                ):
                    self._rounds[str(key)] = r
        if isinstance(raw.get("recent_cards"), dict):
            for key, vals in raw["recent_cards"].items():
                if isinstance(vals, list):
                    self._recent_cards[str(key)] = [
                        str(v) for v in vals[-_MAX_RECENT_CARDS:] if isinstance(v, str)
                    ]
        if isinstance(raw.get("recent_booms"), dict):
            for key, vals in raw["recent_booms"].items():
                if isinstance(vals, list):
                    self._recent_booms[str(key)] = [
                        dict(v) for v in vals[-_MAX_RECENT_BOOMS_PER_CONV:] if isinstance(v, dict)
                    ]
        if isinstance(raw.get("conv_stats"), dict):
            for key, st in raw["conv_stats"].items():
                if isinstance(st, dict):
                    self._conv_stats[str(key)] = {
                        "rounds": max(0, int(st.get("rounds", 0) or 0)),
                        "guesses": max(0, int(st.get("guesses", 0) or 0)),
                        "user_booms": max(0, int(st.get("user_booms", 0) or 0)),
                        "bot_booms": max(0, int(st.get("bot_booms", 0) or 0)),
                        "last_boom_at": float(st.get("last_boom_at", 0.0) or 0.0),
                    }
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
                    "custom_cards": self._custom_cards,
                    "rounds": self._rounds,
                    "recent_cards": self._recent_cards,
                    "recent_booms": self._recent_booms,
                    "conv_stats": self._conv_stats,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
