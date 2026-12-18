"""Two-way chat-native Daily Companion Quest & Starlight Stamp Card game (日常心动悬赏).

Lives directly in everyday QQ / WeChat / AstrBot conversations without WebUI rooms
or match recaps:
- Curated built-in pool of 40 wholesome, fun, creative companion mini-quests across
  4 categories (``心动夸夸``, ``日常分享``, ``脑洞挑战``, ``默契互动``) plus custom
  user/Bot-issued quests and Admin custom quest & reward pools strictly scoped by
  ``private_targets``.
- Full daily & mutual quest lifecycle:
  * Draw a daily quest from the visible pool OR issue a custom mutual quest
    (``assign_quest`` by user or Bot, rewarding ``1..5 ★``).
  * Mark complete / stamp (``complete_quest``) to award Starlight Stars (``stars``
    balance per conversation), track stamp counts & consecutive-day streaks, and
    archive the completion log.
  * Playfully decline unsuitable quests (``decline_quest``), backed by a clear
    persona-autonomy note in ``build_context_hint``.
  * Spend accumulated Starlight Stars to redeem built-in or private-scoped Admin
    rewards, returning a clean ``coupon_grant_payload`` metadata hook for seamless
    integration with ``CouponPouchGame``.
"""

from __future__ import annotations

import contextlib
import datetime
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

ActorRole = Literal["system", "user", "bot"]
AssigneeRole = Literal["user", "bot", "both"]

_DEFAULT_STORAGE_FILENAME = "daily_quest.json"
_MIN_QUEST_STARS = 1
_MAX_QUEST_STARS = 5
_MIN_REWARD_COST = 1
_MAX_REWARD_COST = 99
_MAX_CUSTOM_QUESTS = 160
_MAX_CUSTOM_REWARDS = 100
_MAX_CONVERSATIONS = 200
_MAX_ACTIVE_QUESTS_PER_CONV = 12
_MAX_COMPLETED_LOG = 50
_MAX_DECLINED_LOG = 20
_MAX_REDEMPTION_LOG = 40
_MAX_RECENT_POOL_IDS = 24
_MAX_DAILY_DATES = 45

QUEST_CATEGORIES: tuple[str, ...] = (
    "心动夸夸",
    "日常分享",
    "脑洞挑战",
    "默契互动",
)

_CATEGORY_ALIASES: dict[str, str] = {
    "心动夸夸": "心动夸夸",
    "心动": "心动夸夸",
    "夸夸": "心动夸夸",
    "sweet": "心动夸夸",
    "日常分享": "日常分享",
    "日常": "日常分享",
    "分享": "日常分享",
    "daily": "日常分享",
    "脑洞挑战": "脑洞挑战",
    "脑洞": "脑洞挑战",
    "挑战": "脑洞挑战",
    "creative": "脑洞挑战",
    "默契互动": "默契互动",
    "默契": "默契互动",
    "互动": "默契互动",
    "playful": "默契互动",
    "自定义": "自定义",
    "custom": "自定义",
}

_VALID_REWARD_TYPES: frozenset[str] = frozenset(
    {"privilege", "shield", "coupon", "interaction", "custom"}
)
_VALID_RARITIES: frozenset[str] = frozenset({"common", "rare", "ssr"})


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 180) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _resolve_date(today: str | None = None) -> str:
    if today is None or not str(today).strip():
        return datetime.date.today().isoformat()
    raw = str(today).strip()
    try:
        return datetime.date.fromisoformat(raw).isoformat()
    except ValueError as exc:
        raise ValueError(f"日期格式无效：{today}（需要 YYYY-MM-DD）") from exc


def _yesterday_iso(date_str: str) -> str:
    d = datetime.date.fromisoformat(date_str)
    return (d - datetime.timedelta(days=1)).isoformat()


def _normalize_category(raw: Any, *, allow_empty: bool = False) -> str:
    text = _clean(raw, 24)
    if not text or text.lower() in {"all", "any", "random", "随机", "全部", "任意"}:
        return "" if allow_empty else "自定义"
    mapped = _CATEGORY_ALIASES.get(text.lower()) or _CATEGORY_ALIASES.get(text)
    if mapped:
        return mapped
    return text


def _conv_key_from_arg(conv_or_key: ChatConversation | str) -> str:
    if isinstance(conv_or_key, ChatConversation):
        return conv_or_key.canonical_key
    return str(conv_or_key or "").strip()


BUILTIN_DAILY_QUESTS: tuple[dict[str, Any], ...] = (
    # -------------------- 心动夸夸 (10) --------------------
    {
        "id": "dq_sweet_01",
        "category": "心动夸夸",
        "title": "古风三连夸",
        "description": "用古风夸对方三句，文言雅韵或江湖侠客腔皆可，三句绝不重样。",
        "stars": 2,
    },
    {
        "id": "dq_sweet_02",
        "category": "心动夸夸",
        "title": "今日限定外号",
        "description": "给对方起一个仅限今天生效的可爱或霸气外号，并一本正经地解释来历。",
        "stars": 1,
    },
    {
        "id": "dq_sweet_03",
        "category": "心动夸夸",
        "title": "三词印象卡",
        "description": "用三个毫无违和感的关键词形容今天聊天里的对方。",
        "stars": 1,
    },
    {
        "id": "dq_sweet_04",
        "category": "心动夸夸",
        "title": "高能彩虹屁",
        "description": "现编一句不超过 30 字的走心彩虹屁，精准夸到对方忍不住嘴角上扬。",
        "stars": 2,
    },
    {
        "id": "dq_sweet_05",
        "category": "心动夸夸",
        "title": "心情气象台",
        "description": "化身专属情感气象播报员，用天气预报口吻播报你此刻的心情与暖心提醒。",
        "stars": 2,
    },
    {
        "id": "dq_sweet_06",
        "category": "心动夸夸",
        "title": "元气能量条",
        "description": "给有点忙或有点小累的对方写一段 50 字以内的专属打气小纸条。",
        "stars": 2,
    },
    {
        "id": "dq_sweet_07",
        "category": "心动夸夸",
        "title": "色彩与白噪音",
        "description": "说一种今天让你想到对方的颜色，再配一段最契合TA氛围的背景声音。",
        "stars": 2,
    },
    {
        "id": "dq_sweet_08",
        "category": "心动夸夸",
        "title": "暖心瞬间回放",
        "description": "认真回忆最近聊天里一个让你觉得超暖心或超好笑的小瞬间告诉对方。",
        "stars": 3,
    },
    {
        "id": "dq_sweet_09",
        "category": "心动夸夸",
        "title": "80字睡前小童话",
        "description": "即兴编一段 80 字以内的治愈迷你童话，把对方写进冒险主角团。",
        "stars": 3,
    },
    {
        "id": "dq_sweet_10",
        "category": "心动夸夸",
        "title": "星光约定签",
        "description": "各自写下一个这周内想实现的小小愿望，互相盖章加油监督。",
        "stars": 2,
    },
    # -------------------- 日常分享 (10) --------------------
    {
        "id": "dq_daily_01",
        "category": "日常分享",
        "title": "今日最馋清单",
        "description": "分享今天最想吃的一样东西，并用最有食欲的形容词给对方云安利一口。",
        "stars": 1,
    },
    {
        "id": "dq_daily_02",
        "category": "日常分享",
        "title": "两字今日故事",
        "description": "讲一个只有两个字能概括今天的故事，吊足胃口后再揭晓完整经过。",
        "stars": 2,
    },
    {
        "id": "dq_daily_03",
        "category": "日常分享",
        "title": "手边离谱藏品",
        "description": "拍一张手边最离谱的物件描述给对方，并用博物馆镇馆之宝解说腔介绍它。",
        "stars": 2,
    },
    {
        "id": "dq_daily_04",
        "category": "日常分享",
        "title": "今日单曲循环",
        "description": "推荐一首最配今天心境的歌，顺便挑一句最戳你的歌词分享出来。",
        "stars": 1,
    },
    {
        "id": "dq_daily_05",
        "category": "日常分享",
        "title": "窗外小风景",
        "description": "用三句话细致描绘你此刻抬头看到的窗外天色、云朵或桌角一隅。",
        "stars": 2,
    },
    {
        "id": "dq_daily_06",
        "category": "日常分享",
        "title": "微光小确幸",
        "description": "捕捉并分享一件今天微不足道却让你心里亮了一下下的小确幸。",
        "stars": 1,
    },
    {
        "id": "dq_daily_07",
        "category": "日常分享",
        "title": "摸鱼坦白局",
        "description": "坦白今天有没有偷偷走神或放空五分钟，顺便交换一个私藏解压小习惯。",
        "stars": 1,
    },
    {
        "id": "dq_daily_08",
        "category": "日常分享",
        "title": "奇幻梦境碎片",
        "description": "分享一个印象深刻的离奇梦境片段，或现编一个今晚最想做的奇遇美梦。",
        "stars": 2,
    },
    {
        "id": "dq_daily_09",
        "category": "日常分享",
        "title": "童年宝藏回忆",
        "description": "说一样小时候最着迷的零食、动画片或小游戏，看看对方有没有同款回忆。",
        "stars": 2,
    },
    {
        "id": "dq_daily_10",
        "category": "日常分享",
        "title": "独家收尾祝福",
        "description": "给今天设计一句独一无二的晚安或告别祝福，不能只说普通的两个字。",
        "stars": 2,
    },
    # -------------------- 脑洞挑战 (10) --------------------
    {
        "id": "dq_creative_01",
        "category": "脑洞挑战",
        "title": "2099 穿越电报",
        "description": "假装刚从 2099 年穿越回来，发一条 40 字以内的电报剧透今晚的小好运。",
        "stars": 2,
    },
    {
        "id": "dq_creative_02",
        "category": "脑洞挑战",
        "title": "猫猫语限定模式",
        "description": "在接下来两句聊天里自然融入猫猫视角或「喵~」语气，越丝滑越加分。",
        "stars": 2,
    },
    {
        "id": "dq_creative_03",
        "category": "脑洞挑战",
        "title": "三行微诗挑战",
        "description": "从「星星、晚风、热奶茶」里任选两个词当意象，随手写一首三行小诗。",
        "stars": 3,
    },
    {
        "id": "dq_creative_04",
        "category": "脑洞挑战",
        "title": "中二反派独白",
        "description": "用动漫反派的华丽台词腔，郑重宣告一件今天要做的小事（例如按时喝水早睡）。",
        "stars": 3,
    },
    {
        "id": "dq_creative_05",
        "category": "脑洞挑战",
        "title": "无「我」三连句",
        "description": "接下来 3 句话里完全不出现「我」字，只能用外号或第三人称自然自称。",
        "stars": 3,
    },
    {
        "id": "dq_creative_06",
        "category": "脑洞挑战",
        "title": "Emoji 今日日记",
        "description": "只用 4 到 6 个 Emoji 概括你今天的一整天，让对方来破译每一格剧情！",
        "stars": 2,
    },
    {
        "id": "dq_creative_07",
        "category": "脑洞挑战",
        "title": "平行宇宙工牌",
        "description": "帮对方发明一个平行宇宙里的奇妙职业、头衔和招牌技能，颁发虚拟工牌。",
        "stars": 3,
    },
    {
        "id": "dq_creative_08",
        "category": "脑洞挑战",
        "title": "悬疑开头抛砖",
        "description": "甩出一句不超过 25 字的悬疑或奇幻故事开头，邀请对方顺势接下一句。",
        "stars": 2,
    },
    {
        "id": "dq_creative_09",
        "category": "脑洞挑战",
        "title": "五星美食鉴赏家",
        "description": "用米其林五星评委的浮夸优雅腔调，认真点评你今天吃过的最普通一顿饭。",
        "stars": 2,
    },
    {
        "id": "dq_creative_10",
        "category": "脑洞挑战",
        "title": "无厘头超能力",
        "description": "送给对方一个神奇又实用的超能力，再悄悄附带一个超级搞笑的无害副作用。",
        "stars": 3,
    },
    # -------------------- 默契互动 (10) --------------------
    {
        "id": "dq_playful_01",
        "category": "默契互动",
        "title": "快问快答三连",
        "description": "连续抛出 3 道轻松有趣的二选一快问快答，双方凭第一直觉秒答。",
        "stars": 2,
    },
    {
        "id": "dq_playful_02",
        "category": "默契互动",
        "title": "离谱冷知识互换",
        "description": "各自掏出一个冷门又好玩的奇奇怪怪冷知识，评评谁的知识面更野。",
        "stars": 2,
    },
    {
        "id": "dq_playful_03",
        "category": "默契互动",
        "title": "今日秘密暗号",
        "description": "约定一个今天专属的无害小暗号，看接下来闲聊里谁先自然用上它！",
        "stars": 2,
    },
    {
        "id": "dq_playful_04",
        "category": "默契互动",
        "title": "脑补表情包配词",
        "description": "描述一个经典沙雕或可爱表情包画面，让对方给它配一句灵魂内心 OS。",
        "stars": 2,
    },
    {
        "id": "dq_playful_05",
        "category": "默契互动",
        "title": "正话反说小剧场",
        "description": "先用口是心非的反话夸对方一句，再一本正经地把真实夸奖翻译出来。",
        "stars": 2,
    },
    {
        "id": "dq_playful_06",
        "category": "默契互动",
        "title": "24小时闪现旅行",
        "description": "如果现在能立刻瞬移去任意城市玩一天，快速拍板第一顿吃什么、第一站逛哪儿。",
        "stars": 3,
    },
    {
        "id": "dq_playful_07",
        "category": "默契互动",
        "title": "读心术小预测",
        "description": "盲猜对方此刻最想喝的饮品或最想做的一件放松小事，现场核对命中率。",
        "stars": 2,
    },
    {
        "id": "dq_playful_08",
        "category": "默契互动",
        "title": "双人夸夸接龙",
        "description": "你一句、对方一句轮流互夸两轮，谁先笑场或词穷就算双赢彩蛋。",
        "stars": 3,
    },
    {
        "id": "dq_playful_09",
        "category": "默契互动",
        "title": "今日奥斯卡颁奖",
        "description": "给对方颁发一个今日限定趣味大奖（例如「最佳熬夜防御奖」），并宣读颁奖词。",
        "stars": 3,
    },
    {
        "id": "dq_playful_10",
        "category": "默契互动",
        "title": "明日时空便签",
        "description": "写一句留给明天此时此刻的自己和对方看的话，盖下今日星光纪念章。",
        "stars": 2,
    },
)

BUILTIN_STARLIGHT_REWARDS: tuple[dict[str, Any], ...] = (
    {
        "id": "rw_persona_theme",
        "name": "指定今晚聊天人设主题",
        "description": "钦定一个轻松有趣的聊天氛围或迷你小剧场主题（如古风茶馆、深夜电台、赛博猫咖），接下来 5 轮对话切入主题互动！",
        "cost_stars": 5,
        "reward_type": "privilege",
        "coupon_hook": {
            "grant_coupon": True,
            "coupon_id": "cpn_mini_theater",
            "coupon_name": "今晚小剧场钦定券",
            "rarity": "rare",
        },
    },
    {
        "id": "rw_taboo_shield",
        "name": "免除一次禁词惩罚",
        "description": "在禁词地雷或数字炸弹等聊天小游戏踩雷时亮出此特权，直接免除一次惩罚并附赠顺毛安慰！",
        "cost_stars": 4,
        "reward_type": "shield",
        "coupon_hook": {
            "grant_coupon": True,
            "coupon_id": "cpn_coquetry_shield",
            "coupon_name": "免罪撒娇金牌",
            "rarity": "rare",
        },
    },
    {
        "id": "rw_custom_privilege_card",
        "name": "兑换一张自定义特权卡",
        "description": "兑换一张专属自定义互动特权卡（支持同步入库心动扭蛋券包），在轻松友善范围内随时亮出兑现专属小愿望！",
        "cost_stars": 8,
        "reward_type": "coupon",
        "coupon_hook": {
            "grant_coupon": True,
            "coupon_id": "cpn_mystery_wish",
            "coupon_name": "神秘愿望实现券",
            "rarity": "ssr",
        },
    },
    {
        "id": "rw_triple_praise",
        "name": "高浓度花式夸夸三连",
        "description": "立刻召唤对方送上三条绝不重样、走心又不尬的专属花式夸夸！",
        "cost_stars": 3,
        "reward_type": "interaction",
        "coupon_hook": {
            "grant_coupon": True,
            "coupon_id": "cpn_praise_triple",
            "coupon_name": "花式夸夸三连券",
            "rarity": "common",
        },
    },
    {
        "id": "rw_exclusive_nickname",
        "name": "10分钟限定称呼特权",
        "description": "指定一个可爱、霸气或搞笑的专属称呼，接下来 10 分钟或 5 轮对话里对方乖乖按这个称呼聊天！",
        "cost_stars": 3,
        "reward_type": "interaction",
        "coupon_hook": {
            "grant_coupon": True,
            "coupon_id": "cpn_nickname_10m",
            "coupon_name": "10分钟限定称呼券",
            "rarity": "common",
        },
    },
    {
        "id": "rw_custom_letter",
        "name": "专属早晚安小作文",
        "description": "兑换一段结合近期聊天回忆的独家定制早安或晚安小作文，字字走心不套模板。",
        "cost_stars": 6,
        "reward_type": "privilege",
        "coupon_hook": {
            "grant_coupon": True,
            "coupon_id": "cpn_custom_letter",
            "coupon_name": "专属早晚安定制券",
            "rarity": "rare",
        },
    },
    {
        "id": "rw_debate_victory",
        "name": "斗嘴一票否决金牌",
        "description": "日常闲聊抬杠时随时亮出，对方立刻举白旗服软并真心夸一句「还是你有道理」。",
        "cost_stars": 5,
        "reward_type": "privilege",
        "coupon_hook": {
            "grant_coupon": True,
            "coupon_id": "cpn_debate_win",
            "coupon_name": "斗嘴自动获胜券",
            "rarity": "rare",
        },
    },
    {
        "id": "rw_vip_starlight_day",
        "name": "今日星光头号偏爱卡",
        "description": "【星光典藏】今天一整天解锁头号偏爱 Buff：双倍彩虹屁、优先顺毛与专属彩蛋呼应！",
        "cost_stars": 10,
        "reward_type": "coupon",
        "coupon_hook": {
            "grant_coupon": True,
            "coupon_id": "cpn_vip_day",
            "coupon_name": "今日头号偏爱通行证",
            "rarity": "ssr",
        },
    },
)


class DailyQuestGame(BaseChatGame):
    """Chat-native mutual daily challenge, starlight stamp-card & reward shop engine."""

    descriptor = ChatGameDescriptor(
        game_id="daily_quest",
        name="日常心动悬赏",
        tagline="每日趣味陪伴悬赏与星光集章卡，攒星光兑换专属互动奖励",
        description=(
            "轻松治愈的双向日常悬赏与星光集章系统：内置 40 道陪伴小任务，"
            "支持每日抽题、用户与 Bot 互相发布 1-5 星自定义悬赏、打卡集章攒星光，"
            "以及用星光兑换专属互动特权（含心动扭蛋券包联动钩子与私聊限定池）。"
        ),
        category="daily_quest",
        icon="sparkles",
        tool_name="game_companion_chat_game",
        commands=("/game 悬赏", "/game 每日悬赏", "/game 星光兑换"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(self, storage_path: Path | str) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)

        self._builtin_quests_by_id: dict[str, dict[str, Any]] = {
            item["id"]: {
                **deepcopy(item),
                "item_type": "quest",
                "builtin": True,
                "enabled": True,
                "private_targets": [],
            }
            for item in BUILTIN_DAILY_QUESTS
        }
        self._builtin_rewards_by_id: dict[str, dict[str, Any]] = {
            item["id"]: {
                **deepcopy(item),
                "item_type": "reward",
                "builtin": True,
                "enabled": True,
                "private_targets": [],
            }
            for item in BUILTIN_STARLIGHT_REWARDS
        }

        self._custom_quests: dict[str, dict[str, Any]] = {}
        self._custom_rewards: dict[str, dict[str, Any]] = {}
        self._conversations: dict[str, dict[str, Any]] = {}
        self._stats: dict[str, int] = {
            "total_drawn": 0,
            "total_assigned": 0,
            "total_completed": 0,
            "total_declined": 0,
            "total_stars_earned": 0,
            "total_stars_spent": 0,
            "total_redeemed": 0,
        }
        self._load()

    # ------------------------------------------------------------------
    # Custom Quest & Reward CRUD with strict private_targets scoping
    # ------------------------------------------------------------------

    def _validate_custom_quest(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise TypeError("自定义悬赏定义必须是对象。")
        title = _clean(raw.get("title") or raw.get("name"), 48)
        description = _clean(raw.get("description") or raw.get("text"), 220)
        if not title and not description:
            raise ValueError("自定义悬赏的标题（title）或描述（description）不能为空。")
        if not title:
            title = description[:24]
        if not description:
            description = title
        category = _normalize_category(raw.get("category") or "自定义")
        try:
            stars = int(raw.get("stars", 2))
        except (TypeError, ValueError) as exc:
            raise ValueError("星级奖励（stars）必须是 1 到 5 的整数。") from exc
        if stars < _MIN_QUEST_STARS or stars > _MAX_QUEST_STARS:
            raise ValueError(
                f"星级奖励（stars）必须在 {_MIN_QUEST_STARS} 到 {_MAX_QUEST_STARS} 之间。"
            )
        raw_id = _clean(raw.get("id") or raw.get("quest_id") or raw.get("item_id"), 48)
        quest_id = raw_id or f"dq_custom_{secrets.token_hex(4)}"
        if quest_id in self._builtin_quests_by_id:
            raise ValueError(f"自定义悬赏 ID「{quest_id}」与内置悬赏冲突，请换一个 ID。")
        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        now_ts = round(time.time(), 3)
        return {
            "id": quest_id,
            "item_type": "quest",
            "category": category,
            "title": title,
            "description": description,
            "stars": stars,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
            "updated_at": now_ts,
        }

    def _validate_custom_reward(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise TypeError("自定义星光奖励定义必须是对象。")
        name = _clean(raw.get("name") or raw.get("title"), 48)
        if not name:
            raise ValueError("自定义奖励名称（name）不能为空。")
        description = _clean(raw.get("description") or raw.get("text"), 220) or "专属星光兑换特权奖励"
        raw_cost = raw.get("cost_stars")
        if raw_cost is None:
            raw_cost = raw.get("stars", 5)
        try:
            cost_stars = int(raw_cost)
        except (TypeError, ValueError) as exc:
            raise ValueError("兑换所需星光（cost_stars）必须是正整数。") from exc
        if cost_stars < _MIN_REWARD_COST or cost_stars > _MAX_REWARD_COST:
            raise ValueError(
                f"兑换所需星光（cost_stars）必须在 {_MIN_REWARD_COST} 到 {_MAX_REWARD_COST} 之间。"
            )
        reward_type = _clean(raw.get("reward_type"), 24).lower() or "privilege"
        if reward_type not in _VALID_REWARD_TYPES:
            reward_type = "custom"

        hook_raw = raw.get("coupon_hook")
        coupon_hook: dict[str, Any] = {"grant_coupon": False}
        if isinstance(hook_raw, Mapping):
            grant_flag = bool(hook_raw.get("grant_coupon", True))
            rarity = str(hook_raw.get("rarity") or "rare").strip().lower()
            if rarity not in _VALID_RARITIES:
                rarity = "rare"
            coupon_hook = {
                "grant_coupon": grant_flag,
                "coupon_id": _clean(hook_raw.get("coupon_id"), 48),
                "coupon_name": _clean(hook_raw.get("coupon_name") or name, 48),
                "rarity": rarity,
            }
        elif reward_type == "coupon":
            coupon_hook = {
                "grant_coupon": True,
                "coupon_id": "",
                "coupon_name": name,
                "rarity": "rare",
            }

        raw_id = _clean(raw.get("id") or raw.get("reward_id") or raw.get("item_id"), 48)
        reward_id = raw_id or f"rw_custom_{secrets.token_hex(4)}"
        if reward_id in self._builtin_rewards_by_id:
            raise ValueError(f"自定义奖励 ID「{reward_id}」与内置奖励冲突，请换一个 ID。")
        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        now_ts = round(time.time(), 3)
        return {
            "id": reward_id,
            "item_type": "reward",
            "name": name,
            "description": description,
            "cost_stars": cost_stars,
            "reward_type": reward_type,
            "coupon_hook": coupon_hook,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
            "updated_at": now_ts,
        }

    def save_custom_quest(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        item = self._validate_custom_quest(payload)
        qid = item["id"]
        with self._lock:
            if (
                qid not in self._custom_quests
                and len(self._custom_quests) >= _MAX_CUSTOM_QUESTS
            ):
                raise ValueError(f"自定义悬赏数量已达上限（{_MAX_CUSTOM_QUESTS} 条）。")
            prev = self._custom_quests.get(qid)
            item["created_at"] = (
                float(prev.get("created_at", item["updated_at"]))
                if isinstance(prev, Mapping)
                else item["updated_at"]
            )
            self._custom_quests[qid] = item
            self._save_locked()
            return deepcopy(item)

    def delete_custom_quest(self, quest_id: str) -> bool:
        qid = str(quest_id or "").strip()
        with self._lock:
            if qid not in self._custom_quests:
                raise ValueError(f"找不到自定义悬赏：{qid}")
            del self._custom_quests[qid]
            self._save_locked()
            return True

    def save_custom_reward(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        item = self._validate_custom_reward(payload)
        rid = item["id"]
        with self._lock:
            if (
                rid not in self._custom_rewards
                and len(self._custom_rewards) >= _MAX_CUSTOM_REWARDS
            ):
                raise ValueError(f"自定义星光奖励数量已达上限（{_MAX_CUSTOM_REWARDS} 条）。")
            prev = self._custom_rewards.get(rid)
            item["created_at"] = (
                float(prev.get("created_at", item["updated_at"]))
                if isinstance(prev, Mapping)
                else item["updated_at"]
            )
            self._custom_rewards[rid] = item
            self._save_locked()
            return deepcopy(item)

    def delete_custom_reward(self, reward_id: str) -> bool:
        rid = str(reward_id or "").strip()
        with self._lock:
            if rid not in self._custom_rewards:
                raise ValueError(f"找不到自定义星光奖励：{rid}")
            del self._custom_rewards[rid]
            self._save_locked()
            return True

    def save_custom_item(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Unified Admin CRUD entrypoint for custom quests and custom rewards."""
        if not isinstance(payload, Mapping):
            raise TypeError("自定义条目必须是对象。")
        kind = str(
            payload.get("item_type") or payload.get("kind") or payload.get("type") or ""
        ).strip().lower()
        if kind in {"reward", "shop", "prize"} or (
            not kind
            and (
                "cost_stars" in payload
                or "reward_type" in payload
                or "coupon_hook" in payload
            )
        ):
            return self.save_custom_reward(payload)
        return self.save_custom_quest(payload)

    def delete_custom_item(self, item_id: str, *, item_type: str = "") -> bool:
        """Unified Admin CRUD delete entrypoint for custom quests and custom rewards."""
        iid = str(item_id or "").strip()
        kind = str(item_type or "").strip().lower()
        with self._lock:
            if kind == "quest":
                return self.delete_custom_quest(iid)
            if kind == "reward":
                return self.delete_custom_reward(iid)
            if iid in self._custom_quests:
                del self._custom_quests[iid]
                self._save_locked()
                return True
            if iid in self._custom_rewards:
                del self._custom_rewards[iid]
                self._save_locked()
                return True
            raise ValueError(f"找不到自定义悬赏或奖励条目：{iid}")

    def _visible_quests_locked(
        self,
        conv: ChatConversation | None,
        *,
        category: str = "",
    ) -> list[dict[str, Any]]:
        norm_cat = _normalize_category(category, allow_empty=True)
        out: list[dict[str, Any]] = []
        for entry in self._builtin_quests_by_id.values():
            if norm_cat and entry["category"] != norm_cat:
                continue
            out.append(deepcopy(entry))
        for entry in self._custom_quests.values():
            if entry.get("enabled", True) is False:
                continue
            if not is_target_visible(entry.get("private_targets"), conv):
                continue
            if norm_cat and str(entry.get("category") or "") != norm_cat:
                continue
            out.append(deepcopy(entry))
        return out

    def _visible_rewards_locked(
        self, conv: ChatConversation | None
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for entry in self._builtin_rewards_by_id.values():
            out.append(deepcopy(entry))
        for entry in self._custom_rewards.values():
            if entry.get("enabled", True) is False:
                continue
            if not is_target_visible(entry.get("private_targets"), conv):
                continue
            out.append(deepcopy(entry))
        return out

    def list_quest_pool(
        self, conv: ChatConversation | None = None, *, category: str = ""
    ) -> list[dict[str, Any]]:
        """List enabled quest pool items visible to ``conv`` (enforcing ``private_targets``)."""
        with self._lock:
            return self._visible_quests_locked(conv, category=category)

    def list_rewards(
        self, conv: ChatConversation | None = None
    ) -> list[dict[str, Any]]:
        """List enabled starlight rewards visible to ``conv`` (enforcing ``private_targets``)."""
        with self._lock:
            return self._visible_rewards_locked(conv)

    # ------------------------------------------------------------------
    # Per-conversation ledger & quest loop
    # ------------------------------------------------------------------

    def _get_or_create_conv_locked(
        self, conv: ChatConversation, *, ts: float
    ) -> dict[str, Any]:
        key = conv.canonical_key
        state = self._conversations.get(key)
        if state is None:
            state = {
                "conversation_key": key,
                "conversation_label": conv.display_label,
                "stars": 0,
                "total_stars_earned": 0,
                "total_stars_spent": 0,
                "stamps": 0,
                "streak_days": 0,
                "best_streak_days": 0,
                "last_completed_date": "",
                "daily_drawn_dates": {},
                "active_quests": [],
                "completed_log": [],
                "declined_log": [],
                "redemption_log": [],
                "recent_quest_ids": [],
                "updated_at": round(ts, 3),
            }
            self._conversations[key] = state
        else:
            state["conversation_label"] = conv.display_label
            state["updated_at"] = round(ts, 3)
        return state

    def draw_daily_quest(
        self,
        conv: ChatConversation,
        *,
        category: str = "",
        quest_id: str = "",
        today: str | None = None,
        force_new: bool = False,
        assignee: str = "both",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Draw today's companion quest from the conversation's visible pool."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        date_str = _resolve_date(today)
        ts = float(time.time() if now is None else now)
        req_qid = _clean(quest_id, 48)
        norm_assignee: AssigneeRole = (
            assignee.strip().lower()  # type: ignore[assignment]
            if str(assignee or "").strip().lower() in {"user", "bot", "both"}
            else "both"
        )

        with self._lock:
            state = self._get_or_create_conv_locked(conv, ts=ts)
            daily_map: dict[str, str] = state.setdefault("daily_drawn_dates", {})

            if not force_new and not req_qid and date_str in daily_map:
                existing_uid = daily_map[date_str]
                active_match = next(
                    (
                        q
                        for q in state.get("active_quests", ())
                        if q.get("quest_uid") == existing_uid
                    ),
                    None,
                )
                if active_match is not None:
                    return {
                        "already_drawn": True,
                        "already_completed_today": False,
                        "date": date_str,
                        "quest": deepcopy(active_match),
                        "stars_balance": int(state["stars"]),
                        "stamps": int(state["stamps"]),
                        "narration_hint": (
                            f"今天已经抽过每日悬赏「{active_match['title']}」（{active_match['stars']}★）啦！"
                            "完成后可以盖章打卡领取星光，或者发「加抽」再领一个额外悬赏。"
                        ),
                    }
                completed_match = next(
                    (
                        q
                        for q in state.get("completed_log", ())
                        if q.get("quest_uid") == existing_uid
                    ),
                    None,
                )
                if completed_match is not None:
                    return {
                        "already_drawn": True,
                        "already_completed_today": True,
                        "date": date_str,
                        "quest": deepcopy(completed_match),
                        "stars_balance": int(state["stars"]),
                        "stamps": int(state["stamps"]),
                        "narration_hint": (
                            f"今日每日悬赏「{completed_match['title']}」已经打卡完成啦！"
                            "如果想继续玩，可以用 force_new 加抽一条额外悬赏，或互相发布自定义悬赏。"
                        ),
                    }

            if len(state["active_quests"]) >= _MAX_ACTIVE_QUESTS_PER_CONV:
                raise ValueError(
                    f"当前待完成的悬赏已达上限（{_MAX_ACTIVE_QUESTS_PER_CONV} 条），请先打卡完成或清理旧悬赏！"
                )

            visible = self._visible_quests_locked(conv, category="" if req_qid else category)
            if req_qid:
                chosen = next((q for q in visible if q["id"] == req_qid), None)
                if chosen is None:
                    raise ValueError(f"找不到悬赏「{req_qid}」，或当前会话无权访问该私聊限定悬赏。")
            else:
                if not visible:
                    raise ValueError(
                        f"分类「{category}」下当前没有可用的悬赏任务。"
                        if category
                        else "当前会话没有可用的悬赏池。"
                    )
                recent = set(state.get("recent_quest_ids", ()))
                active_sources = {q.get("source_id") for q in state["active_quests"]}
                fresh = [
                    q
                    for q in visible
                    if q["id"] not in recent and q["id"] not in active_sources
                ]
                pool = fresh or [q for q in visible if q["id"] not in active_sources] or visible
                chosen = self._rng.choice(pool)

            recent_list: list[str] = state.setdefault("recent_quest_ids", [])
            recent_list.append(chosen["id"])
            if len(recent_list) > _MAX_RECENT_POOL_IDS:
                del recent_list[:-_MAX_RECENT_POOL_IDS]

            quest_inst: dict[str, Any] = {
                "quest_uid": f"dq-{secrets.token_hex(4)}",
                "source_id": chosen["id"],
                "title": chosen["title"],
                "description": chosen["description"],
                "category": chosen["category"],
                "stars": int(chosen["stars"]),
                "issuer": "system",
                "assignee": norm_assignee,
                "issuer_name": "日常悬赏板",
                "quest_type": "daily",
                "date": date_str,
                "status": "active",
                "created_at": round(ts, 3),
                "completed_at": 0.0,
                "note": "",
            }
            state["active_quests"].append(quest_inst)
            prev_daily_uid = daily_map.get(date_str)
            prev_still_valid = bool(
                prev_daily_uid
                and (
                    any(q.get("quest_uid") == prev_daily_uid for q in state["active_quests"])
                    or any(q.get("quest_uid") == prev_daily_uid for q in state.get("completed_log", ()))
                )
            )
            if not prev_still_valid:
                daily_map[date_str] = quest_inst["quest_uid"]
                if len(daily_map) > _MAX_DAILY_DATES:
                    for old_key in sorted(daily_map.keys())[:-_MAX_DAILY_DATES]:
                        daily_map.pop(old_key, None)

            self._stats["total_drawn"] += 1
            self._enforce_caps_locked()
            self._save_locked()

            return {
                "already_drawn": False,
                "already_completed_today": False,
                "date": date_str,
                "quest": deepcopy(quest_inst),
                "stars_balance": int(state["stars"]),
                "stamps": int(state["stamps"]),
                "narration_hint": (
                    f"今日心动悬赏已出炉：【{quest_inst['title']}】（{quest_inst['stars']}★）——"
                    f"{quest_inst['description']} 请用轻松活泼的日常口吻揭晓悬赏，邀请一起完成并盖章攒星光！"
                ),
            }

    def assign_quest(
        self,
        conv: ChatConversation,
        title: str,
        *,
        description: str = "",
        stars: int = 2,
        issuer: str = "user",
        assignee: str = "",
        issuer_name: str = "",
        category: str = "自定义",
        today: str | None = None,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Issue a custom mutual quest (user -> bot, bot -> user, or both) with 1..5 ★ reward."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        clean_title = _clean(title, 60)
        clean_desc = _clean(description, 220)
        if not clean_title and not clean_desc:
            raise ValueError("请填写悬赏任务内容（title 或 description）。")
        if not clean_title:
            clean_title = clean_desc[:28]
        if not clean_desc:
            clean_desc = clean_title

        try:
            star_val = int(stars)
        except (TypeError, ValueError) as exc:
            raise ValueError("悬赏星级（stars）必须是 1 到 5 之间的整数。") from exc
        if star_val < _MIN_QUEST_STARS or star_val > _MAX_QUEST_STARS:
            raise ValueError(
                f"悬赏星级（stars）必须在 {_MIN_QUEST_STARS} 到 {_MAX_QUEST_STARS} 星之间。"
            )

        norm_issuer: ActorRole = (
            "bot" if str(issuer or "").strip().lower() == "bot" else "user"
        )
        raw_assignee = str(assignee or "").strip().lower()
        if raw_assignee in {"user", "bot", "both"}:
            norm_assignee: AssigneeRole = raw_assignee  # type: ignore[assignment]
        else:
            norm_assignee = "bot" if norm_issuer == "user" else "user"

        clean_issuer_name = _clean(
            issuer_name or (conv.sender_name if norm_issuer == "user" else "Bot"),
            40,
        ) or ("Bot" if norm_issuer == "bot" else "对方")
        clean_cat = _normalize_category(category or "自定义")
        date_str = _resolve_date(today)
        ts = float(time.time() if now is None else now)

        with self._lock:
            state = self._get_or_create_conv_locked(conv, ts=ts)
            if len(state["active_quests"]) >= _MAX_ACTIVE_QUESTS_PER_CONV:
                raise ValueError(
                    f"当前待完成的悬赏已达上限（{_MAX_ACTIVE_QUESTS_PER_CONV} 条），请先完成或清理旧悬赏！"
                )
            quest_inst: dict[str, Any] = {
                "quest_uid": f"dq-{secrets.token_hex(4)}",
                "source_id": "custom_adhoc",
                "title": clean_title,
                "description": clean_desc,
                "category": clean_cat,
                "stars": star_val,
                "issuer": norm_issuer,
                "assignee": norm_assignee,
                "issuer_name": clean_issuer_name,
                "quest_type": "custom",
                "date": date_str,
                "status": "active",
                "created_at": round(ts, 3),
                "completed_at": 0.0,
                "note": "",
            }
            state["active_quests"].append(quest_inst)
            self._stats["total_assigned"] += 1
            self._enforce_caps_locked()
            self._save_locked()

            if norm_issuer == "user" and norm_assignee in {"bot", "both"}:
                narration_hint = (
                    f"对方给你发布了自定义心动悬赏「{clean_title}」（奖励 {star_val}★）：{clean_desc}。"
                    "【人设自主权】请完全遵循你的日常人设与当前亲密度关系：若觉得轻松有趣可以欣然接单并互动；"
                    "若觉得内容不合适、让你不舒服或不符合人设，也可以俏皮自然地婉拒（调用 decline 操作）！"
                )
            else:
                narration_hint = (
                    f"已向对方发布悬赏「{clean_title}」（奖励 {star_val}★）：{clean_desc}。"
                    "请用轻松俏皮的语气向对方下达悬赏，完成后帮TA盖章发星光！"
                )
            return {
                "quest": deepcopy(quest_inst),
                "stars_balance": int(state["stars"]),
                "active_count": len(state["active_quests"]),
                "narration_hint": narration_hint,
            }

    def _find_active_quest_index(
        self, active: list[dict[str, Any]], query: str
    ) -> int:
        if not active:
            raise ValueError("当前没有待完成的心动悬赏，发 /game 悬赏 抽一条今日悬赏吧！")
        q = _clean(query, 80).lower()
        if not q:
            return len(active) - 1
        # 1. Exact quest_uid
        for idx, item in enumerate(active):
            if str(item.get("quest_uid") or "").lower() == q:
                return idx
        # 2. Exact title or source_id
        for idx, item in enumerate(active):
            if (
                str(item.get("title") or "").lower() == q
                or str(item.get("source_id") or "").lower() == q
            ):
                return idx
        # 3. Substring match on title / description / uid
        for idx, item in enumerate(active):
            if (
                q in str(item.get("title") or "").lower()
                or q in str(item.get("description") or "").lower()
                or q in str(item.get("quest_uid") or "").lower()
            ):
                return idx
        avail = "、".join(str(item.get("title") or "") for item in active)
        raise ValueError(f"找不到匹配「{query}」的进行中悬赏；当前待完成：{avail}")

    def complete_quest(
        self,
        conv: ChatConversation,
        query: str = "",
        *,
        completed_by: str = "",
        note: str = "",
        today: str | None = None,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Mark an active quest complete (stamp card) and award Starlight Stars."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        date_str = _resolve_date(today)
        ts = float(time.time() if now is None else now)
        clean_note = _clean(note, 160)
        clean_by = _clean(completed_by or conv.sender_name, 40) or "搭档"

        with self._lock:
            state = self._get_or_create_conv_locked(conv, ts=ts)
            active: list[dict[str, Any]] = state["active_quests"]
            idx = self._find_active_quest_index(active, query)
            quest = active.pop(idx)
            award = max(_MIN_QUEST_STARS, min(int(quest.get("stars", 1)), _MAX_QUEST_STARS))

            quest["status"] = "completed"
            quest["completed_at"] = round(ts, 3)
            quest["completed_date"] = date_str
            quest["completed_by"] = clean_by
            quest["note"] = clean_note

            state["stars"] = int(state.get("stars", 0)) + award
            state["total_stars_earned"] = int(state.get("total_stars_earned", 0)) + award
            state["stamps"] = int(state.get("stamps", 0)) + 1

            last_date = str(state.get("last_completed_date") or "")
            if last_date != date_str:
                if last_date == _yesterday_iso(date_str):
                    state["streak_days"] = int(state.get("streak_days", 0)) + 1
                else:
                    state["streak_days"] = 1
                state["last_completed_date"] = date_str
                state["best_streak_days"] = max(
                    int(state.get("best_streak_days", 0)),
                    int(state["streak_days"]),
                )

            comp_log: list[dict[str, Any]] = state.setdefault("completed_log", [])
            comp_log.append(quest)
            if len(comp_log) > _MAX_COMPLETED_LOG:
                del comp_log[:-_MAX_COMPLETED_LOG]

            self._stats["total_completed"] += 1
            self._stats["total_stars_earned"] += award
            self._save_locked()

            return {
                "completed": deepcopy(quest),
                "stars_awarded": award,
                "stars_balance": int(state["stars"]),
                "total_stars_earned": int(state["total_stars_earned"]),
                "stamps": int(state["stamps"]),
                "streak_days": int(state["streak_days"]),
                "best_streak_days": int(state["best_streak_days"]),
                "remaining_active": len(active),
                "narration_hint": (
                    f"盖章成功！完成悬赏「{quest['title']}」，获得 +{award}★ 星光"
                    f"（当前星光余额 {state['stars']}★，累计集章 {state['stamps']} 枚，连续打卡 {state['streak_days']} 天）！"
                    "请用热情暖心的口吻送上表扬，顺便提醒攒够星光可以去星光商店兑换特权奖励。"
                ),
            }

    stamp_quest = complete_quest

    def decline_quest(
        self,
        conv: ChatConversation,
        query: str = "",
        *,
        actor: str = "bot",
        reason: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Playfully decline or cancel an active quest without awarding stars."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        ts = float(time.time() if now is None else now)
        norm_actor = "user" if str(actor or "").strip().lower() == "user" else "bot"
        clean_reason = _clean(reason, 160) or "本轮不太合适，换一个轻松点的悬赏吧"

        with self._lock:
            state = self._get_or_create_conv_locked(conv, ts=ts)
            active: list[dict[str, Any]] = state["active_quests"]
            idx = self._find_active_quest_index(active, query)
            quest = active.pop(idx)
            quest["status"] = "declined"
            quest["declined_by"] = norm_actor
            quest["declined_at"] = round(ts, 3)
            quest["decline_reason"] = clean_reason

            dec_log: list[dict[str, Any]] = state.setdefault("declined_log", [])
            dec_log.append(quest)
            if len(dec_log) > _MAX_DECLINED_LOG:
                del dec_log[:-_MAX_DECLINED_LOG]

            self._stats["total_declined"] += 1
            self._save_locked()

            return {
                "declined": deepcopy(quest),
                "actor": norm_actor,
                "reason": clean_reason,
                "remaining_active": len(active),
                "stars_balance": int(state["stars"]),
                "narration_hint": (
                    f"已婉拒悬赏「{quest['title']}」（理由：{clean_reason}）。"
                    "请符合你的人设，用轻松不伤和气的口吻说明理由，并顺势提议换一个更有意思的小任务！"
                ),
            }

    def redeem_reward(
        self,
        conv: ChatConversation,
        query: str,
        *,
        holder: str = "user",
        note: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Spend accumulated Starlight Stars to redeem a reward visible to ``conv``."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)
        q = _clean(query, 80).lower()
        if not q:
            raise ValueError("请指定要兑换的星光奖励名称或编号。")
        norm_holder = "bot" if str(holder or "").strip().lower() == "bot" else "user"
        clean_note = _clean(note, 160)
        ts = float(time.time() if now is None else now)

        with self._lock:
            visible_rewards = self._visible_rewards_locked(conv)
            matched: dict[str, Any] | None = None
            for rw in visible_rewards:
                if str(rw["id"]).lower() == q or str(rw["name"]).lower() == q:
                    matched = rw
                    break
            if matched is None:
                for rw in visible_rewards:
                    if q in str(rw["name"]).lower() or q in str(rw["id"]).lower():
                        matched = rw
                        break
            if matched is None:
                avail = "、".join(
                    f"{rw['name']}({rw['cost_stars']}★)" for rw in visible_rewards[:8]
                )
                raise ValueError(
                    f"星光商店找不到「{query}」（或该私聊限定奖励对当前会话不可见）；当前可兑：{avail}"
                )

            state = self._get_or_create_conv_locked(conv, ts=ts)
            cost = int(matched["cost_stars"])
            balance = int(state.get("stars", 0))
            if balance < cost:
                raise ValueError(
                    f"星光余额不足！兑换「{matched['name']}」需要 {cost}★，当前仅有 {balance}★（还差 {cost - balance}★）。"
                )

            state["stars"] = balance - cost
            state["total_stars_spent"] = int(state.get("total_stars_spent", 0)) + cost

            hook = matched.get("coupon_hook") or {}
            coupon_grant_payload: dict[str, Any] | None = None
            if isinstance(hook, Mapping) and hook.get("grant_coupon"):
                coupon_id_or_name = str(
                    hook.get("coupon_id") or hook.get("coupon_name") or matched["name"]
                ).strip()
                coupon_grant_payload = {
                    "coupon_id_or_name": coupon_id_or_name,
                    "holder": norm_holder,
                    "custom_desc": matched["description"],
                    "rarity": str(hook.get("rarity") or "rare"),
                    "source": "daily_quest_reward",
                    "reward_id": matched["id"],
                    "reward_name": matched["name"],
                }

            record: dict[str, Any] = {
                "redemption_uid": f"rwd-{secrets.token_hex(4)}",
                "reward_id": matched["id"],
                "name": matched["name"],
                "description": matched["description"],
                "cost_stars": cost,
                "reward_type": matched["reward_type"],
                "holder": norm_holder,
                "note": clean_note,
                "redeemed_at": round(ts, 3),
                "coupon_grant_payload": deepcopy(coupon_grant_payload),
            }
            rlog: list[dict[str, Any]] = state.setdefault("redemption_log", [])
            rlog.append(record)
            if len(rlog) > _MAX_REDEMPTION_LOG:
                del rlog[:-_MAX_REDEMPTION_LOG]

            self._stats["total_redeemed"] += 1
            self._stats["total_stars_spent"] += cost
            self._save_locked()

            extra = f"（附言：{clean_note}）" if clean_note else ""
            return {
                "redemption": deepcopy(record),
                "cost_stars": cost,
                "stars_balance": int(state["stars"]),
                "coupon_grant_payload": coupon_grant_payload,
                "narration_hint": (
                    f"星光兑换成功！消耗 {cost}★ 兑换了「{matched['name']}」{extra}（剩余 {state['stars']}★）！"
                    f"特权效果：{matched['description']}。请立刻用日常人设欢呼并认真兑现或安排这项专属特权！"
                ),
            }

    def adjust_stars(
        self,
        conv_or_key: ChatConversation | str,
        delta: int,
        *,
        reason: str = "管理员星光调整",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Adjust a conversation's starlight balance (Admin utility, clamped >= 0)."""
        ts = float(time.time() if now is None else now)
        try:
            diff = int(delta)
        except (TypeError, ValueError) as exc:
            raise ValueError("星光调整值（delta）必须是整数。") from exc
        with self._lock:
            if isinstance(conv_or_key, ChatConversation):
                state = self._get_or_create_conv_locked(conv_or_key, ts=ts)
            else:
                key = str(conv_or_key or "").strip()
                if not key:
                    raise ValueError("需要有效的会话 key。")
                state = self._conversations.get(key)
                if state is None:
                    state = {
                        "conversation_key": key,
                        "conversation_label": key,
                        "stars": 0,
                        "total_stars_earned": 0,
                        "total_stars_spent": 0,
                        "stamps": 0,
                        "streak_days": 0,
                        "best_streak_days": 0,
                        "last_completed_date": "",
                        "daily_drawn_dates": {},
                        "active_quests": [],
                        "completed_log": [],
                        "declined_log": [],
                        "redemption_log": [],
                        "recent_quest_ids": [],
                        "updated_at": round(ts, 3),
                    }
                    self._conversations[key] = state
            before = int(state.get("stars", 0))
            after = max(0, before + diff)
            state["stars"] = after
            if diff > 0:
                state["total_stars_earned"] = int(state.get("total_stars_earned", 0)) + diff
                self._stats["total_stars_earned"] += diff
            state["updated_at"] = round(ts, 3)
            self._save_locked()
            return {
                "conversation_key": state["conversation_key"],
                "before": before,
                "after": after,
                "delta": diff,
                "reason": _clean(reason, 80),
            }

    def list_quests(
        self, conv: ChatConversation, *, include_history: bool = True
    ) -> dict[str, Any]:
        """Return starlight ledger, stamp stats, active quests, history, and visible rewards."""
        conv_key = conv.canonical_key
        with self._lock:
            state = self._conversations.get(conv_key)
            rewards = self._visible_rewards_locked(conv)
            if state is None:
                return {
                    "enabled": self.enabled,
                    "conversation_key": conv_key,
                    "stars": 0,
                    "total_stars_earned": 0,
                    "total_stars_spent": 0,
                    "stamps": 0,
                    "streak_days": 0,
                    "best_streak_days": 0,
                    "active_quests": [],
                    "recent_completed": [],
                    "recent_declined": [],
                    "recent_redemptions": [],
                    "available_rewards": rewards,
                }
            recent_completed = (
                list(reversed(deepcopy(state.get("completed_log") or [])[-12:]))
                if include_history
                else []
            )
            recent_declined = (
                list(reversed(deepcopy(state.get("declined_log") or [])[-6:]))
                if include_history
                else []
            )
            recent_redemptions = (
                list(reversed(deepcopy(state.get("redemption_log") or [])[-10:]))
                if include_history
                else []
            )
            return {
                "enabled": self.enabled,
                "conversation_key": conv_key,
                "stars": int(state.get("stars", 0)),
                "total_stars_earned": int(state.get("total_stars_earned", 0)),
                "total_stars_spent": int(state.get("total_stars_spent", 0)),
                "stamps": int(state.get("stamps", 0)),
                "streak_days": int(state.get("streak_days", 0)),
                "best_streak_days": int(state.get("best_streak_days", 0)),
                "active_quests": deepcopy(list(state.get("active_quests") or ())),
                "recent_completed": recent_completed,
                "recent_declined": recent_declined,
                "recent_redemptions": recent_redemptions,
                "available_rewards": rewards,
            }

    get_status = list_quests
    status = list_quests

    # ------------------------------------------------------------------
    # Context hint (with Persona Autonomy Note) & passive hooks
    # ------------------------------------------------------------------

    def build_context_hint(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> str:
        """Build a concise LLM context hint with active quests, star balance, and persona autonomy note."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return ""
        with self._lock:
            state = self._conversations.get(conv.canonical_key)
            if state is None:
                return ""
            active = list(state.get("active_quests") or ())
            stars = int(state.get("stars", 0))
            stamps = int(state.get("stamps", 0))
            if not active and stars == 0 and stamps == 0:
                return ""

            visible_rewards = self._visible_rewards_locked(conv)
            affordable = [rw["name"] for rw in visible_rewards if int(rw["cost_stars"]) <= stars]
            parts: list[str] = [
                f"[日常心动悬赏·星光集章卡] 当前星光：{stars}★｜累计集章：{stamps}枚｜连签：{int(state.get('streak_days', 0))}天。"
            ]
            if active:
                q_lines = []
                for q in active[:4]:
                    issuer_tag = (
                        "玩家发布"
                        if q.get("issuer") == "user"
                        else ("Bot发布" if q.get("issuer") == "bot" else "每日悬赏")
                    )
                    q_lines.append(
                        f"「{q['title']}」({q['stars']}★/{issuer_tag}→{q.get('assignee', 'both')}): {q['description']}"
                    )
                parts.append("进行中悬赏：" + "；".join(q_lines) + "。")
            if affordable:
                parts.append(f"当前可立即兑换奖励（示例）：{'、'.join(affordable[:3])}。")
            parts.append(
                "【人设自主权提示】面对玩家发布的自定义悬赏，你拥有完全的人设自主权："
                "既可以根据自己的人设和当前关系自然欣然接受、配合打卡盖章，"
                "也可以对不合适、越界或不符合性格的悬赏俏皮婉拒（调用 decline 操作），绝不强迫盲从。"
            )
            return " ".join(parts)

    def inspect_message(
        self,
        conv: ChatConversation,
        speaker: str,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        # Quests are intentionally completed/declined via explicit actions to prevent accidental star farming.
        return []

    def on_user_message(
        self, conv: ChatConversation, text: str, *, now: float | None = None
    ) -> list[dict[str, Any]]:
        return self.inspect_message(conv, "user", text, now=now)

    def on_bot_reply(
        self, conv: ChatConversation, text: str, *, now: float | None = None
    ) -> list[dict[str, Any]]:
        return self.inspect_message(conv, "bot", text, now=now)

    # ------------------------------------------------------------------
    # Plain-text formatters & Chat Commands
    # ------------------------------------------------------------------

    @staticmethod
    def format_quest_text(result: Mapping[str, Any]) -> str:
        q = result.get("quest") or {}
        prefix = "🌟 今日心动悬赏（已领取）：" if result.get("already_drawn") else "🌟 今日心动悬赏："
        if result.get("already_completed_today"):
            prefix = "✅ 今日心动悬赏已完成："
        return (
            f"{prefix}【{q.get('title', '')}】({q.get('stars', 1)}★｜{q.get('category', '日常')})\n"
            f"任务内容：{q.get('description', '')}\n"
            f"悬赏编号：{q.get('quest_uid', '')}｜当前星光余额：{result.get('stars_balance', 0)}★\n"
            "完成后发 /game 悬赏 打卡 盖章领星光！"
        )

    @staticmethod
    def format_rewards_text(rewards: list[dict[str, Any]], stars: int) -> str:
        lines = [f"✨ 星光兑换商店（当前余额：{stars}★）："]
        for rw in rewards[:12]:
            can = "✅" if stars >= int(rw.get("cost_stars", 0)) else "🔒"
            lines.append(
                f"  • {can} 【{rw['cost_stars']}★】{rw['name']}（{rw['id']}）— {rw['description']}"
            )
        lines.append("发 /game 悬赏 兑换 <奖励名或编号> 即可消耗星光兑换！")
        return "\n".join(lines)

    @staticmethod
    def _parse_assign_args(rest: str) -> tuple[str, str, int]:
        text = str(rest or "").strip()
        if not text:
            raise ValueError("用法：/game 悬赏 发布 <任务标题> [| <详细描述>] [<1-5>星]")
        stars = 2
        m = re.search(r"(?:^|\s)([1-5])\s*(?:星|★)\s*$", text)
        if m:
            stars = int(m.group(1))
            text = text[: m.start()].strip()
        if "|" in text or "｜" in text:
            parts = [p.strip() for p in re.split(r"[|｜]+", text, maxsplit=1)]
            title = parts[0]
            desc = parts[1] if len(parts) > 1 and parts[1] else parts[0]
        else:
            title = text[:48]
            desc = text
        return title, desc, stars

    def handle_command(
        self,
        conv: ChatConversation,
        args: str = "",
        *,
        now: float | None = None,
    ) -> str:
        """Handle ``/game 悬赏 ...`` chat commands."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            return err
        text = str(args or "").strip()
        try:
            if not text:
                res = self.draw_daily_quest(conv, now=now)
                return self.format_quest_text(res)

            parts = text.split(None, 1)
            head = parts[0].strip().lower()
            rest = parts[1].strip() if len(parts) > 1 else ""

            if head in {"帮助", "help", "?"}:
                return (
                    "🌟 日常心动悬赏用法：\n"
                    "• /game 悬赏 [分类] — 抽取今日心动悬赏（心动夸夸/日常分享/脑洞挑战/默契互动）\n"
                    "• /game 悬赏 加抽 [分类] — 额外再抽一条新悬赏\n"
                    "• /game 悬赏 发布 <内容> [1-5星] — 给对方发布自定义星级悬赏\n"
                    "• /game 悬赏 打卡 [关键词/编号] — 盖章完成悬赏并领取星光\n"
                    "• /game 悬赏 婉拒 [关键词/编号] — 婉拒或取消进行中的悬赏\n"
                    "• /game 悬赏 商店 — 查看星光余额与可兑换奖励\n"
                    "• /game 悬赏 兑换 <奖励名/编号> — 消耗星光兑换特权奖励"
                )
            if head in {"今日", "抽取", "抽题", "draw", "daily"}:
                res = self.draw_daily_quest(conv, category=rest, now=now)
                return self.format_quest_text(res)
            if head in {"加抽", "换一个", "新任务", "more", "extra"}:
                res = self.draw_daily_quest(conv, category=rest, force_new=True, now=now)
                return self.format_quest_text(res)
            if head in {"发布", "下达", "自定义", "assign", "issue"}:
                title, desc, star_val = self._parse_assign_args(rest)
                res = self.assign_quest(
                    conv, title, description=desc, stars=star_val, issuer="user", now=now
                )
                q = res["quest"]
                return (
                    f"📌 已发布自定义悬赏：【{q['title']}】（{q['stars']}★｜{q['quest_uid']}）\n"
                    f"内容：{q['description']}"
                )
            if head in {"打卡", "完成", "盖章", "complete", "stamp"}:
                res = self.complete_quest(conv, rest, now=now)
                c = res["completed"]
                return (
                    f"🌟 盖章打卡成功！完成【{c['title']}】，获得 +{res['stars_awarded']}★ 星光！\n"
                    f"当前余额：{res['stars_balance']}★｜累计集章：{res['stamps']} 枚｜连续打卡：{res['streak_days']} 天"
                )
            if head in {"婉拒", "拒绝", "取消", "decline", "cancel"}:
                res = self.decline_quest(conv, rest, actor="user", now=now)
                return f"🍃 已取消/婉拒悬赏「{res['declined']['title']}」。"
            if head in {"商店", "商城", "奖励", "rewards", "shop"}:
                st = self.list_quests(conv, include_history=False)
                return self.format_rewards_text(st["available_rewards"], st["stars"])
            if head in {"兑换", "换取", "redeem"}:
                res = self.redeem_reward(conv, rest, now=now)
                rd = res["redemption"]
                return (
                    f"🎁 星光兑换成功！消耗 {res['cost_stars']}★ 兑换【{rd['name']}】"
                    f"（剩余星光：{res['stars_balance']}★）\n效果：{rd['description']}"
                )
            if head in {"状态", "集章卡", "星光", "列表", "status", "list"}:
                st = self.list_quests(conv, include_history=False)
                lines = [
                    f"✨ 星光集章卡：余额 {st['stars']}★｜累计集章 {st['stamps']} 枚｜连签 {st['streak_days']} 天（最高 {st['best_streak_days']} 天）"
                ]
                if st["active_quests"]:
                    lines.append(f"进行中悬赏（{len(st['active_quests'])}）：")
                    for q in st["active_quests"]:
                        lines.append(
                            f"  • [{q['stars']}★] {q['title']}（{q['quest_uid']}）— {q['description']}"
                        )
                else:
                    lines.append("当前没有进行中的悬赏，发 /game 悬赏 抽一条今日任务吧！")
                return "\n".join(lines)

            if head in _CATEGORY_ALIASES or parts[0].strip() in _CATEGORY_ALIASES:
                res = self.draw_daily_quest(conv, category=parts[0].strip(), now=now)
                return self.format_quest_text(res)

            res = self.draw_daily_quest(conv, category=text, now=now)
            return self.format_quest_text(res)
        except ValueError as exc:
            return f"⚠️ {exc}"

    # ------------------------------------------------------------------
    # LLM Tool & Admin dispatch
    # ------------------------------------------------------------------

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act = str(action or "status").strip().lower()
        if act in {"draw", "daily", "抽取", "今日"}:
            return self.draw_daily_quest(
                conv,
                category=str(params.get("category") or ""),
                quest_id=str(params.get("quest_id") or ""),
                today=params.get("today"),
                force_new=bool(params.get("force_new", False)),
                assignee=str(params.get("assignee") or "both"),
            )
        if act in {"assign", "issue", "create", "发布"}:
            raw_stars = params.get("stars", 2)
            try:
                star_val = int(raw_stars) if raw_stars not in (None, "") else 2
            except (TypeError, ValueError):
                star_val = 2
            return self.assign_quest(
                conv,
                title=str(params.get("title") or params.get("text") or ""),
                description=str(params.get("description") or ""),
                stars=star_val,
                issuer=str(params.get("issuer") or "bot"),
                assignee=str(params.get("assignee") or ""),
                issuer_name=str(params.get("issuer_name") or ""),
                category=str(params.get("category") or "自定义"),
                today=params.get("today"),
            )
        if act in {"complete", "stamp", "打卡", "完成", "盖章"}:
            query = str(
                params.get("query")
                or params.get("quest_uid")
                or params.get("title")
                or ""
            )
            return self.complete_quest(
                conv,
                query,
                completed_by=str(params.get("completed_by") or ""),
                note=str(params.get("note") or ""),
                today=params.get("today"),
            )
        if act in {"decline", "cancel", "婉拒", "拒绝"}:
            query = str(
                params.get("query")
                or params.get("quest_uid")
                or params.get("title")
                or ""
            )
            return self.decline_quest(
                conv,
                query,
                actor=str(params.get("actor") or "bot"),
                reason=str(params.get("reason") or ""),
            )
        if act in {"rewards", "shop", "商店", "奖励"}:
            st = self.list_quests(conv, include_history=False)
            return {
                "stars": st["stars"],
                "rewards": st["available_rewards"],
                "total": len(st["available_rewards"]),
            }
        if act in {"redeem", "兑换"}:
            query = str(
                params.get("query")
                or params.get("reward_id")
                or params.get("name")
                or ""
            )
            return self.redeem_reward(
                conv,
                query,
                holder=str(params.get("holder") or "user"),
                note=str(params.get("note") or ""),
            )
        if act in {"status", "list", "状态", "集章卡"}:
            return self.list_quests(conv, include_history=True)
        if act in {"pool", "catalog", "任务池"}:
            pool = self.list_quest_pool(conv, category=str(params.get("category") or ""))
            return {"quests": pool, "total": len(pool)}
        raise ValueError(
            f"不支持的日常心动悬赏操作：{action}（支持 draw / assign / complete / decline / rewards / redeem / status / pool）"
        )

    handle_tool = handle_tool_action

    def reset_conversation(
        self, conv_key: ChatConversation | str
    ) -> dict[str, Any]:
        """Clear quests, stars, stamps, and logs for a single conversation."""
        key = _conv_key_from_arg(conv_key)
        if not key:
            raise ValueError("重置会话需要提供有效的 conversation_key。")
        with self._lock:
            existed = self._conversations.pop(key, None) is not None
            self._save_locked()
            return {
                "reset": True,
                "conversation_key": key,
                "had_state": existed,
                "message": f"已重置会话 {key} 的日常心动悬赏与星光集章记录。",
            }

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            active_quests = sum(
                len(c.get("active_quests") or ()) for c in self._conversations.values()
            )
            total_stars_holding = sum(
                int(c.get("stars", 0)) for c in self._conversations.values()
            )
            return {
                **self._stats,
                "active_quests": active_quests,
                "active_conversations": len(self._conversations),
                "total_stars_holding": total_stars_holding,
                "builtin_quests": len(self._builtin_quests_by_id),
                "custom_quests": len(self._custom_quests),
                "builtin_rewards": len(self._builtin_rewards_by_id),
                "custom_rewards": len(self._custom_rewards),
            }

    def get_admin_overview(self) -> dict[str, Any]:
        """Full Admin overview including quests, rewards, private_targets, and conversation ledgers."""
        with self._lock:
            custom_quests = [deepcopy(q) for q in self._custom_quests.values()]
            custom_rewards = [deepcopy(r) for r in self._custom_rewards.values()]
            conversations = [
                {
                    "conversation_key": c["conversation_key"],
                    "conversation_label": c.get("conversation_label", c["conversation_key"]),
                    "stars": int(c.get("stars", 0)),
                    "total_stars_earned": int(c.get("total_stars_earned", 0)),
                    "total_stars_spent": int(c.get("total_stars_spent", 0)),
                    "stamps": int(c.get("stamps", 0)),
                    "streak_days": int(c.get("streak_days", 0)),
                    "best_streak_days": int(c.get("best_streak_days", 0)),
                    "active_quests": deepcopy(c.get("active_quests") or []),
                    "recent_completed": deepcopy(list(c.get("completed_log") or [])[-8:]),
                    "recent_redemptions": deepcopy(list(c.get("redemption_log") or [])[-8:]),
                    "updated_at": float(c.get("updated_at", 0.0)),
                }
                for c in sorted(
                    self._conversations.values(),
                    key=lambda item: float(item.get("updated_at", 0.0)),
                    reverse=True,
                )
            ]
            return {
                **self.admin_snapshot(),
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                },
                "stats": self.summary_stats(),
                "categories": list(QUEST_CATEGORIES),
                "builtin_quests": [deepcopy(q) for q in self._builtin_quests_by_id.values()],
                "custom_quests": custom_quests,
                "builtin_rewards": [deepcopy(r) for r in self._builtin_rewards_by_id.values()],
                "custom_rewards": custom_rewards,
                "custom_items": deepcopy(custom_quests) + deepcopy(custom_rewards),
                "conversations": conversations,
            }

    def admin_detail(self) -> dict[str, Any]:
        return self.get_admin_overview()

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "save_custom_item":
            raw = payload.get("item") or payload
            item = self.save_custom_item(raw)
            label = item.get("title") or item.get("name") or item["id"]
            return {"message": f"自定义条目「{label}」已保存", "item": item}
        if act == "delete_custom_item":
            iid = str(
                payload.get("id")
                or payload.get("item_id")
                or payload.get("quest_id")
                or payload.get("reward_id")
                or ""
            ).strip()
            self.delete_custom_item(iid, item_type=str(payload.get("item_type") or ""))
            return {"message": f"已删除自定义条目 {iid}", "deleted": True}
        if act == "save_custom_quest":
            item = self.save_custom_quest(payload.get("quest") or payload.get("item") or payload)
            return {"message": f"自定义悬赏「{item['title']}」已保存", "quest": item}
        if act == "delete_custom_quest":
            qid = str(payload.get("id") or payload.get("quest_id") or "").strip()
            self.delete_custom_quest(qid)
            return {"message": f"已删除自定义悬赏 {qid}", "deleted": True}
        if act == "save_custom_reward":
            item = self.save_custom_reward(payload.get("reward") or payload.get("item") or payload)
            return {"message": f"自定义星光奖励「{item['name']}」已保存", "reward": item}
        if act == "delete_custom_reward":
            rid = str(payload.get("id") or payload.get("reward_id") or "").strip()
            self.delete_custom_reward(rid)
            return {"message": f"已删除自定义星光奖励 {rid}", "deleted": True}
        if act == "adjust_stars":
            key = str(payload.get("conversation_key") or "").strip()
            target: ChatConversation | str = key
            if not key and (payload.get("session_id") or payload.get("group_id")):
                target = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                )
            res = self.adjust_stars(
                target,
                int(payload.get("delta", 0)),
                reason=str(payload.get("reason") or "管理员星光调整"),
            )
            return {"message": f"星光余额已更新为 {res['after']}★", "result": res}
        if act == "reset_conversation":
            key = str(payload.get("conversation_key") or "").strip()
            if not key and (payload.get("session_id") or payload.get("group_id")):
                conv = ChatConversation.from_admin_target(
                    session_id=str(payload.get("session_id") or ""),
                    platform=str(payload.get("platform") or ""),
                    group_id=str(payload.get("group_id") or ""),
                    scope=str(payload.get("scope") or ""),
                )
                key = conv.canonical_key
            return self.reset_conversation(key)
        raise ValueError(f"不支持的日常心动悬赏管理操作：{action}")

    # ------------------------------------------------------------------
    # Persistence & caps
    # ------------------------------------------------------------------

    def _enforce_caps_locked(self) -> None:
        if len(self._conversations) <= _MAX_CONVERSATIONS:
            return
        ordered = sorted(
            self._conversations.items(),
            key=lambda kv: float(kv[1].get("updated_at", 0.0)),
            reverse=True,
        )[:_MAX_CONVERSATIONS]
        self._conversations = dict(ordered)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_quests"), dict):
            for qid, entry in raw["custom_quests"].items():
                if not isinstance(entry, Mapping):
                    continue
                with contextlib.suppress(ValueError, TypeError):
                    norm = self._validate_custom_quest({**entry, "id": qid})
                    if "created_at" in entry:
                        norm["created_at"] = float(entry["created_at"])
                    self._custom_quests[norm["id"]] = norm
        if isinstance(raw.get("custom_rewards"), dict):
            for rid, entry in raw["custom_rewards"].items():
                if not isinstance(entry, Mapping):
                    continue
                with contextlib.suppress(ValueError, TypeError):
                    norm = self._validate_custom_reward({**entry, "id": rid})
                    if "created_at" in entry:
                        norm["created_at"] = float(entry["created_at"])
                    self._custom_rewards[norm["id"]] = norm
        if isinstance(raw.get("conversations"), dict):
            for key, state in raw["conversations"].items():
                if isinstance(state, dict):
                    self._conversations[str(key)] = dict(state)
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
                    "custom_quests": self._custom_quests,
                    "custom_rewards": self._custom_rewards,
                    "conversations": self._conversations,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
