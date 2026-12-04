from __future__ import annotations

import json
import logging
import os
import re
import secrets
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from .custom_board import sanitize_plain_text
from .gomoku import Difficulty
from .stats_store import normalize_qq

try:
    from astrbot.api import logger
except ImportError:  # pragma: no cover - standalone fallback
    logger = logging.getLogger(__name__)

TodTier = Literal["chill", "fun", "sweet", "custom"]
TodPhase = Literal["spin", "choose", "reveal", "finished"]
TodTarget = Literal["human", "bot"]
TodKind = Literal["truth", "dare"]

VALID_TIERS: tuple[TodTier, ...] = ("chill", "fun", "sweet", "custom")

TIER_ORDER: dict[TodTier, int] = {
    "chill": 0,
    "fun": 1,
    "sweet": 2,
    "custom": 3,
}

TIER_LABELS: dict[TodTier, str] = {
    "chill": "轻松破冰",
    "fun": "趣味脑洞",
    "sweet": "轻甜心动",
    "custom": "纯自定义",
}


def allowed_tiers_up_to(max_tier: TodTier) -> tuple[TodTier, ...]:
    """Return ordered tiers permitted at or below ``max_tier``."""
    ceiling = TIER_ORDER[normalize_tier(max_tier)]
    return tuple(t for t in VALID_TIERS if TIER_ORDER[t] <= ceiling)


def clamp_tier(tier: TodTier, max_tier: TodTier) -> TodTier:
    """Clamp ``tier`` down to ``max_tier`` when it exceeds the room ceiling."""
    norm_tier = normalize_tier(tier)
    norm_max = normalize_tier(max_tier)
    if TIER_ORDER[norm_tier] <= TIER_ORDER[norm_max]:
        return norm_tier
    return norm_max

MAX_DECK_NAME_LEN = 32
MAX_CARD_LEN = 160
MAX_CARDS_PER_KIND = 100
MAX_DECKS_PER_USER = 20
_DECK_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,48}$")


# ---------------------------------------------------------------------------
# Built-in 144 Wholesome Cards (3 tiers x [24 Truths + 24 Dares])
# STRICT SAFETY CEILING: `sweet` is strictly PG-sweet warm affection ONLY.
# Zero explicit, sexual, or NSFW content anywhere in built-in tiers.
# ---------------------------------------------------------------------------
BUILTIN_CARDS: dict[str, dict[str, tuple[str, ...]]] = {
    "chill": {
        "truth": (
            "最近一周让你最开心的一件小事是什么？",
            "如果你明天突然多出一天完全自由的假期，你最想怎么度过？",
            "小时候你最沉迷的一部动画片或一本漫画是什么？",
            "你心里永远不会吃腻的一道“本命美食”是什么？",
            "手机相册里最近保存的一张舍不得删的照片拍的是什么？",
            "熬夜或者很累的时候，什么小习惯最能让你瞬间放松？",
            "你更喜欢雨天窝在室内听雨，还是晴天出门晒太阳？",
            "有没有一首歌，前奏一响就会立刻把你拉回某段回忆？",
            "如果养一只小宠物，你会选什么，准备给它起什么名字？",
            "你做过最让自己骄傲的一件小成就（哪怕很小）是什么？",
            "点奶茶或咖啡时，你的固定“安全牌”配方是什么？",
            "春夏秋冬四个季节里，你最偏爱哪一个，为什么？",
            "小时候曾经深信不疑、长大才发现很搞笑的误会是什么？",
            "最近有没有学会一个意外很实用的生活小技巧？",
            "如果能瞬移去一座城市吃一顿晚饭，你会飞去哪里？",
            "你觉得自己性格里最可爱的一个小特点是什么？",
            "周末睡到自然醒后，第一件想做的事通常是什么？",
            "有没有一部看了很多遍依然很喜欢的电影或剧？",
            "你平时更偏向提前做完计划，还是随性即兴发挥？",
            "如果给今天的心情配一种颜色和一种天气，会是什么？",
            "你最喜欢的夜宵搭子是哪两样食物的组合？",
            "书桌或床头目前摆着哪一样你最喜欢的小物件？",
            "最近有没有被哪句台词或哪段文字狠狠戳中过？",
            "如果可以瞬间精通一门乐器或手艺，你最想点亮哪一项？",
        ),
        "dare": (
            "用三个不重复的形容词，夸一夸今天的自己！",
            "发出一句你平时最爱用的可爱语气词，并造一个元气句子。",
            "用播音主持人的庄重口吻，播报一下你此刻的心情天气预报。",
            "分享一个你珍藏的冷笑话或谐音梗，尽量把对方逗笑！",
            "给对方起一个今天专属的有趣临时外号，并说明灵感来源。",
            "用最多 15 个字，安利一样你最近超喜欢的东西。",
            "闭眼深呼吸三秒，然后说出脑海里蹦出的第一个幸运词。",
            "用动物来比喻自己和对方，并解释为什么选这两种动物。",
            "即兴给此刻的房间或窗外风景起一个文艺电影片名。",
            "连续说出三样你此刻最想吃的零食或水果，不许犹豫！",
            "用“喵”或“汪”结尾，认真说一句日常问候语。",
            "模仿一位热心美食博主，用两句话夸一道你最爱的菜。",
            "列举三件明天醒来后值得期待的小事情。",
            "给对方画一个纯文字版颜文字表情包并配上一句台词。",
            "用古风侠客的口吻，向对方抱拳问好并点评今天的江湖天气。",
            "分享一句你手机里常用但外人可能听不懂的口头禅。",
            "以“如果我是云朵”开头，即兴接一句轻松治愈的话。",
            "用倒序的方式读出或写出一个四个字的祝福成语。",
            "向对方郑重推荐一个适合摸鱼或放松的宝藏小方法。",
            "选一个表情符号代表今晚的自己，并用一句话解读它。",
            "用幼儿园老师表扬小朋友的温柔语气，夸对方今天表现真棒。",
            "立刻想一个适合两个人的组合队名，并配上响亮的口号！",
            "把“今天也要开心哦”改编成一句带有季节画面感的句子。",
            "用简短的三行小诗，记录下今天发生的一件平凡小事。",
        ),
    },
    "fun": {
        "truth": (
            "如果醒来发现自己拥有一个只能用来偷懒的小超能力，你希望是什么？",
            "如果你不小心穿越进了一款游戏世界，你觉得自己最可能是哪种 NPC？",
            "如果全世界的猫突然会说人话了，你觉得它们第一句会吐槽人类什么？",
            "假设你要建一座主题奇葩的博物馆，馆里最核心的展品会是什么？",
            "如果能和历史上一位名人共进下午茶，你会请谁、聊什么八卦？",
            "你脑海里冒出过最离谱但又觉得“好像有点道理”的奇思妙想是什么？",
            "如果外星人降落地球并找你当人类文明代表，你会先请他们吃什么？",
            "如果必须把自己的生活拍成一部喜剧，你觉得最爆笑的名场面会是哪一段？",
            "假如你可以把一周里的某一天彻底改造成“法定玩乐日”，你会定什么规矩？",
            "如果能和动物互换身体体验 24 小时，你最想变成哪一种去干嘛？",
            "你觉得自己如果当侦探，最大的破案优势和最致命的破绽分别是什么？",
            "如果有一台能重播任意记忆的放映机，你最想先回看哪一幕？",
            "假如全世界只剩下三种食物可以吃，你的终极保命三人组是谁？",
            "如果要给你的人生写一句游戏加载界面的小提示，你会写什么？",
            "你曾经为了拖延一件事，做过最有创意的“迂回操作”是什么？",
            "如果魔法学院来发录取通知书，你觉得自己会被分到哪个奇特专业？",
            "假如房间里的家具半夜会开吐槽大会，哪件家具对你的意见最大？",
            "如果你可以发明一项荒诞却超受欢迎的新奥运项目，规则是什么？",
            "在“永远不用睡觉”和“永远不会吃胖”之间二选一，你会选哪边？",
            "如果给你一笔只能用来制造快乐的小预算，你会策划什么奇妙活动？",
            "你有没有一个听起来很冷门、但其实超有趣的小众爱好或知识？",
            "假如未来机器人帮你处理一切琐事，你最不想交出去、想亲手做的事是什么？",
            "如果把自己的拖延症拟人化，它大概长什么样子、爱说什么台词？",
            "如果你现在要创立一个只有两人的秘密社团，社团宗旨是什么？",
        ),
        "dare": (
            "切换成“中二热血动漫主角”语气，宣读一段即将赢得下一局的霸气宣言！",
            "用宫廷剧娘娘或大臣的口吻，认真汇报一下今天喝了几杯水。",
            "把对方夸成一位拯救宇宙的传奇英雄，至少用上两个浮夸比喻！",
            "用武侠小说旁白的腔调，描写刚才掷骰子或抽卡的惊险瞬间。",
            "假装自己是一名严谨的科学家，一本正经分析“奶茶为什么能提升幸福感”。",
            "用带货主播的热情语气，在三句话内把“此刻的空气”推销给对方！",
            "即兴编一个 50 字以内的三句话微型童话，必须包含“企鹅”和“星星”。",
            "用侦探破案的推理口吻，说出你对对方今天心情的“神级推理”。",
            "切换成“温柔霸总”或“傲娇猫系”人设，说两句反差萌台词！",
            "把今天吃的最近一顿饭，写成一道米其林三星法餐的华丽菜单介绍。",
            "给对方颁一个脑洞大开的年度奇葩奖项，并念出颁奖词！",
            "用机器人刚学会人类情感的呆萌语气，向对方请教“什么是快乐”。",
            "即兴给两人编一段 2 句押韵的嘻哈 Freestyle 打招呼！",
            "假装自己是时间旅行者，告诉对方“来自三年后的一个好消息”。",
            "用体育解说员的激动语速，解说“喝一口水”这件日常小事。",
            "在接下来的一轮对话里，每句话开头都加上“据本星探观察，”。",
            "用童话里神秘魔法师的口吻，给对方施展一个“好运加倍”咒语。",
            "模仿客服小助手的礼貌话术，回复“请问今天怎么这么开心？”",
            "用悬疑小说的第一句话格式，写一个超级反差的温馨日常开头。",
            "用三个完全不搭界的词（如：菠萝、太空、雨伞）造一个丝滑的句子！",
            "用翻译腔（“哦我的老伙计！”风格）赞美对方刚才的表现。",
            "假装在开新闻发布会，严肃回答“为什么今天状态如此出色”。",
            "用诗歌朗诵的深情节奏，赞美床或者沙发的伟大发明。",
            "立刻为对方设计一张“专属冒险者角色卡”（职业 + 必杀技 + 弱点）。",
        ),
    },
    "sweet": {
        "truth": (
            "最近一次让你瞬间觉得“好安心、好被治愈”的小瞬间是什么时候？",
            "说出对方身上最让你欣赏的三个闪光点吧！",
            "和你聊天或一起玩游戏时，哪一个瞬间最容易让你嘴角偷偷上扬？",
            "你心里觉得最浪漫、最理想的周末两个人相处方式是什么样的？",
            "在别人夸你的所有方式里，哪一种夸奖最能直接甜到你心里？",
            "如果一起去海边看日落，吹着晚风时你最想和对方聊什么话题？",
            "你有没有一个特别想和在意的人一起去打卡的浪漫旅行地？",
            "平时遇到小委屈或心情低落时，你最希望对方怎么陪着你、哄你？",
            "有什么很小却很戳人的细节，会让你瞬间觉得自己被认真在意着？",
            "如果把我们此刻的陪伴时光装进一个玻璃漂流瓶，你会给它贴什么标签？",
            "你更喜欢轰轰烈烈的惊喜，还是细水长流的日常惦记与早晚问候？",
            "如果要挑一首温柔的歌当咱俩的专属背景音乐，你会选哪一首？",
            "哪一句温柔的话，哪怕听很多遍依然会让你觉得心里暖暖的？",
            "在晴朗的夏夜一起看星星时，你最想悄悄许下一个什么样的心愿？",
            "如果能为你定制一个专属的“开心充电站”，里面一定要有哪些元素？",
            "你觉得两个人之间最有默契、最让人心动的小习惯是什么？",
            "回忆一下，对方曾说过或做过哪件小事，让你到现在想起来还觉得很暖？",
            "下雨天共撑一把伞慢慢散步，还是冬天一起捧着热烤红薯压马路，你选哪个？",
            "如果要用一种甜点来形容和你在一起聊天的感觉，你觉得像什么？",
            "你最期待和搭档一起完成的“待办愿望清单”第一条是什么？",
            "睡前互道晚安的时候，听见什么样的话会让你睡得格外香甜？",
            "如果可以给未来的彼此写一张一年后才拆开的明信片，你会写什么开头？",
            "在你眼里，“心有灵犀”最美好的样子是什么？",
            "此刻如果有一个可以立刻实现的小小温暖心愿，你最想许什么？",
        ),
        "dare": (
            "送给对方一个超真诚的“虚拟抱抱”，再附上一句暖心加油的话！",
            "用最温柔的语气，给对方起并呼唤一个专属的可爱昵称。",
            "认真写出三句不重样的走心彩虹屁，把对方夸到忍不住笑出来！",
            "给对方送上一次温柔的“虚拟摸头杀”，并说一句超安心的鼓励。",
            "为对方写一句专属的温柔晚安情话，今晚睡前也能拿出来回味。",
            "用文艺又浪漫的句子，把今天的天气和此刻陪对方的心情连在一起。",
            "发出一句充满偏爱与守护感的温柔承诺，让对方感受到满满安全感。",
            "模仿电台深夜温柔主播的语气，为对方播报一段专属“好梦祝福”。",
            "用“星光”“晚风”和“你”三个词，即兴写两句甜甜的小情诗。",
            "给对方发一个超暖心的“虚拟举高高”或“贴贴”文字互动并配台词！",
            "认真夸奖对方今天的一处优点，并且承诺下次还要一起玩喜欢的游戏。",
            "用甜甜的撒娇语气，向对方讨一句专属夸奖！",
            "写下“今天也要好好照顾自己”的升级温柔版，叮嘱对方多喝水早点休息。",
            "分享两句最能表达你此刻温暖心情的温柔歌词送给对方。",
            "给对方颁一张“今日份最让我心动搭档”荣誉证书并宣读评语。",
            "用像写给珍贵好友/恋人信件的开头，写三句真挚的暖心小短笺。",
            "和对方拉钩约定一个下周要一起完成的小小开心计划！",
            "用“满分 100 分”来给今天的默契打分，并认真说出为什么给这么高分。",
            "把一句普通的“辛苦啦”改成一段让人听了瞬间被治愈的温柔安慰。",
            "假装此刻递给对方一杯温热的蜂蜜柚子茶，配上一句贴心叮嘱。",
            "用温柔坚定的语气告诉对方：“不管今天顺不顺利，我都站在你这边。”",
            "为对方点播一首虚构的“专属治愈单曲”，报出歌名和暖心简介。",
            "挑三个最温暖的 Emoji 拼成一串暗号，并深情翻译它的含义。",
            "闭眼想一秒钟，然后对对方说出此刻脑海里浮现的第一句真心暖话。",
        ),
    },
}


def normalize_tier(value: Any) -> TodTier:
    raw = str(value or "chill").strip().lower()
    aliases: dict[str, TodTier] = {
        "chill": "chill",
        "轻松破冰": "chill",
        "轻松": "chill",
        "破冰": "chill",
        "fun": "fun",
        "趣味脑洞": "fun",
        "趣味": "fun",
        "脑洞": "fun",
        "sweet": "sweet",
        "轻甜心动": "sweet",
        "轻甜": "sweet",
        "心动": "sweet",
        "custom": "custom",
        "纯自定义": "custom",
        "自定义": "custom",
    }
    tier = aliases.get(raw)
    if tier is None:
        raise ValueError("不支持的档位，可选：chill / fun / sweet / custom")
    return tier


def normalize_target(value: Any) -> TodTarget:
    raw = str(value or "").strip().lower()
    if raw in {"human", "player", "玩家", "我"}:
        return "human"
    if raw in {"bot", "ai", "搭档"}:
        return "bot"
    raise ValueError("挑战对象必须是 human 或 bot")


def normalize_kind(value: Any) -> TodKind:
    raw = str(value or "").strip().lower()
    if raw in {"truth", "真心话"}:
        return "truth"
    if raw in {"dare", "大冒险"}:
        return "dare"
    raise ValueError("题目类型必须是 truth（真心话）或 dare（大冒险）")


def _clean_card_list(raw: Any, *, field_name: str) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"{field_name} 必须是字符串数组")
    if len(raw) > MAX_CARDS_PER_KIND:
        raise ValueError(f"{field_name} 最多包含 {MAX_CARDS_PER_KIND} 条题目")
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        cleaned = sanitize_plain_text(item, limit=MAX_CARD_LEN, field_name=field_name)
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        result.append(cleaned)
    return result


def validate_deck(
    payload: Mapping[str, Any],
    *,
    default_id: str = "",
    require_non_empty: bool = True,
) -> dict[str, Any]:
    """Strictly validate and sanitize a custom Truth or Dare deck dict."""
    if not isinstance(payload, Mapping):
        raise ValueError("卡组必须是 JSON 对象")

    name = sanitize_plain_text(
        payload.get("name") or "我的自定义卡组",
        limit=MAX_DECK_NAME_LEN,
        field_name="卡组名称",
    )
    if not name:
        name = "我的自定义卡组"

    raw_id = str(payload.get("id") or default_id).strip()
    if raw_id and _DECK_ID_PATTERN.fullmatch(raw_id):
        deck_id = raw_id
    elif default_id and _DECK_ID_PATTERN.fullmatch(default_id):
        deck_id = default_id
    else:
        deck_id = f"deck_{secrets.token_hex(4)}"

    truths = _clean_card_list(
        payload.get("truths") if "truths" in payload else payload.get("truth"),
        field_name="真心话题目",
    )
    dares = _clean_card_list(
        payload.get("dares") if "dares" in payload else payload.get("dare"),
        field_name="大冒险题目",
    )
    if require_non_empty and not truths and not dares:
        raise ValueError("自定义卡组至少需要包含 1 条真心话或大冒险题目")

    return {
        "version": 1,
        "id": deck_id,
        "name": name,
        "truths": truths,
        "dares": dares,
    }


@dataclass(slots=True)
class TruthOrDareGame:
    """1v1 Truth or Dare with 3 wholesome built-in tiers + local DIY custom deck."""

    difficulty: Difficulty = "normal"
    tier: TodTier = "chill"
    max_tier: TodTier = "custom"
    custom_cards: Mapping[str, Any] | None = None
    phase: TodPhase = "spin"
    round_number: int = 0
    current_target: Literal["", "human", "bot"] = ""
    current_kind: Literal["", "truth", "dare"] = ""
    current_card: str = ""
    prompt_id: int = 0
    human_replied: bool = False
    bot_replied: bool = False
    awaiting_bot_reply: bool = False
    bot_reply_error: str = ""
    spin_result: dict[str, Any] | None = None
    completed_human: int = 0
    completed_bot: int = 0
    skipped: int = 0
    winner: str = ""
    draw: bool = False
    custom_deck_id: str = ""
    custom_deck_name: str = ""
    custom_truths: list[str] = field(default_factory=list)
    custom_dares: list[str] = field(default_factory=list)
    used_cards: dict[str, set[str]] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.max_tier = normalize_tier(self.max_tier)
        self.tier = clamp_tier(self.tier, self.max_tier)
        if self.custom_cards is not None and self.allow_custom_deck:
            self._load_custom_cards(self.custom_cards)

    @property
    def allowed_tiers(self) -> tuple[TodTier, ...]:
        return allowed_tiers_up_to(self.max_tier)

    @property
    def allow_custom_deck(self) -> bool:
        return self.max_tier == "custom"

    @property
    def finished(self) -> bool:
        return self.phase == "finished"

    @property
    def can_complete(self) -> bool:
        if self.finished or self.phase != "reveal" or not self.current_card:
            return False
        if self.current_target == "human":
            return self.human_replied
        if self.current_target == "bot":
            return self.bot_replied
        return False

    @property
    def complete_block_reason(self) -> str:
        if self.finished:
            return "本局真心话大冒险已经结束"
        if self.phase != "reveal" or not self.current_card:
            return "当前没有进行中的题目"
        if self.current_target == "human" and not self.human_replied:
            return "请先在右侧聊天室发送你的回答或打卡内容，再点击「完成打卡」（也可选择换一题或跳过）"
        if self.current_target == "bot" and not self.bot_replied:
            if self.awaiting_bot_reply:
                return "请等待搭档在右侧聊天室回应本轮题目后再打卡（也可先换一题或跳过）"
            return "搭档尚未回应本轮题目，可在右侧聊天室提醒一下，或选择换一题 / 跳过"
        return ""

    def _reset_prompt_gate(self, *, awaiting_bot: bool = False) -> None:
        self.human_replied = False
        self.bot_replied = False
        self.awaiting_bot_reply = bool(awaiting_bot)
        self.bot_reply_error = ""

    def mark_human_replied(self, prompt_id: int | None = None) -> bool:
        """Record that the seated player sent a chat response for the active prompt."""
        if self.finished or self.phase != "reveal" or self.current_target != "human":
            return False
        if prompt_id is not None and int(prompt_id) != self.prompt_id:
            return False
        self.human_replied = True
        return True

    def mark_bot_replied(self, prompt_id: int | None = None) -> bool:
        """Record that Bot posted a response (accept or decline) for the active prompt."""
        if self.finished or self.phase != "reveal" or self.current_target != "bot":
            return False
        if prompt_id is not None and int(prompt_id) != self.prompt_id:
            return False
        self.bot_replied = True
        self.awaiting_bot_reply = False
        self.bot_reply_error = ""
        return True

    def mark_bot_reply_failed(
        self, prompt_id: int | None = None, reason: str = ""
    ) -> bool:
        """Clear waiting state when Bot's auto-reply fails or times out."""
        if self.finished or self.phase != "reveal" or self.current_target != "bot":
            return False
        if prompt_id is not None and int(prompt_id) != self.prompt_id:
            return False
        self.awaiting_bot_reply = False
        if not self.bot_replied:
            self.bot_reply_error = str(reason or "搭档暂时没能发出回应")[:120]
        return True

    def set_tier(
        self,
        tier: str,
        *,
        custom_cards: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Switch active intensity tier (and optionally load a local custom deck)."""
        if self.finished:
            raise ValueError("本局真心话大冒险已经结束")
        norm_tier = normalize_tier(tier)
        if TIER_ORDER[norm_tier] > TIER_ORDER[self.max_tier]:
            raise PermissionError(
                f"当前房间已将真心话大冒险最高档位限制为「{TIER_LABELS[self.max_tier]}」，"
                f"不可切换至「{TIER_LABELS[norm_tier]}」"
            )
        if custom_cards is not None:
            if not self.allow_custom_deck:
                raise PermissionError(
                    f"当前房间最高档位为「{TIER_LABELS[self.max_tier]}」，暂不支持加载自定义卡组"
                )
            self._load_custom_cards(custom_cards)
        self.tier = norm_tier
        if self.phase == "reveal":
            self.prompt_id += 1
            self.phase = "choose"
            self.current_kind = ""
            self.current_card = ""
            self._reset_prompt_gate(awaiting_bot=False)
        return self.snapshot()

    def spin(
        self,
        actor: str = "human",
        *,
        human_roll: int | None = None,
        bot_roll: int | None = None,
    ) -> dict[str, Any]:
        """Run a fair dice showdown to pick who takes the next Truth or Dare."""
        if self.finished:
            raise ValueError("本局真心话大冒险已经结束")
        if self.phase == "reveal":
            raise ValueError("请先完成或跳过当前这一题")

        h_roll = (secrets.randbelow(6) + 1) if human_roll is None else int(human_roll)
        b_roll = (secrets.randbelow(6) + 1) if bot_roll is None else int(bot_roll)
        if not (1 <= h_roll <= 6 and 1 <= b_roll <= 6):
            raise ValueError("骰子点数必须在 1 到 6 之间")
        while h_roll == b_roll:
            if human_roll is not None and bot_roll is not None:
                raise ValueError("测试骰子点数不能相等")
            h_roll = secrets.randbelow(6) + 1
            b_roll = secrets.randbelow(6) + 1

        target: TodTarget = "human" if h_roll < b_roll else "bot"
        self.current_target = target
        self.current_kind = ""
        self.current_card = ""
        self._reset_prompt_gate(awaiting_bot=False)
        self.phase = "choose"
        self.spin_result = {
            "actor": str(actor or "human"),
            "mode": "spin",
            "human_roll": h_roll,
            "bot_roll": b_roll,
            "target": target,
        }
        return dict(self.spin_result)

    def pick_target(self, target: str) -> dict[str, Any]:
        """Directly choose whether human or Bot takes the next Truth or Dare."""
        if self.finished:
            raise ValueError("本局真心话大冒险已经结束")
        if self.phase == "reveal":
            raise ValueError("请先完成或跳过当前这一题")
        norm_target = normalize_target(target)
        self.current_target = norm_target
        self.current_kind = ""
        self.current_card = ""
        self._reset_prompt_gate(awaiting_bot=False)
        self.phase = "choose"
        self.spin_result = {
            "actor": "human",
            "mode": "pick",
            "human_roll": 0,
            "bot_roll": 0,
            "target": norm_target,
        }
        return dict(self.spin_result)

    def choose_kind(self, kind: str) -> dict[str, Any]:
        """Draw a non-repeating Truth or Dare card for the active target."""
        if self.finished:
            raise ValueError("本局真心话大冒险已经结束")
        if not self.current_target:
            raise ValueError("请先通过转盘或直接选择本轮挑战对象")
        if self.phase == "reveal":
            raise ValueError("当前已经抽好题目，可以换一题或完成打卡")
        norm_kind = normalize_kind(kind)
        card = self._draw_card(norm_kind)
        self.round_number += 1
        self.prompt_id += 1
        self.current_kind = norm_kind
        self.current_card = card
        self._reset_prompt_gate(awaiting_bot=(self.current_target == "bot"))
        self.phase = "reveal"
        return {
            "round_number": self.round_number,
            "prompt_id": self.prompt_id,
            "tier": self.tier,
            "target": self.current_target,
            "kind": norm_kind,
            "card": card,
            "awaiting_bot_reply": self.awaiting_bot_reply,
        }

    def reroll(self) -> dict[str, Any]:
        """Draw a fresh replacement card from the current tier and kind."""
        if self.finished:
            raise ValueError("本局真心话大冒险已经结束")
        if self.phase != "reveal" or not self.current_kind:
            raise ValueError("当前没有可以更换的题目")
        new_card = self._draw_card(self.current_kind, exclude=self.current_card)
        self.prompt_id += 1
        self.current_card = new_card
        self._reset_prompt_gate(awaiting_bot=(self.current_target == "bot"))
        return {
            "round_number": self.round_number,
            "prompt_id": self.prompt_id,
            "tier": self.tier,
            "target": self.current_target,
            "kind": self.current_kind,
            "card": new_card,
            "rerolled": True,
            "awaiting_bot_reply": self.awaiting_bot_reply,
        }

    def complete_round(self, *, skipped: bool = False) -> dict[str, Any]:
        """Complete or skip the revealed card and return to the spin phase."""
        if self.finished:
            raise ValueError("本局真心话大冒险已经结束")
        if self.phase != "reveal" or not self.current_card:
            raise ValueError("当前没有进行中的题目")
        if not skipped and not self.can_complete:
            raise ValueError(self.complete_block_reason)

        if skipped:
            self.skipped += 1
        elif self.current_target == "human":
            self.completed_human += 1
        else:
            self.completed_bot += 1

        entry: dict[str, Any] = {
            "round_number": self.round_number,
            "prompt_id": self.prompt_id,
            "tier": self.tier,
            "target": self.current_target,
            "kind": self.current_kind,
            "card": self.current_card,
            "skipped": bool(skipped),
            "at": time.time(),
        }
        self.history.append(entry)
        del self.history[:-80]

        self.prompt_id += 1
        self.phase = "spin"
        self.current_target = ""
        self.current_kind = ""
        self.current_card = ""
        self._reset_prompt_gate(awaiting_bot=False)
        self.spin_result = None
        return dict(entry)

    def finish_session(self) -> dict[str, Any]:
        """Conclude the Truth or Dare session and compute final scoreboard result."""
        if self.finished:
            return self.snapshot()
        self.prompt_id += 1
        self.phase = "finished"
        self.current_target = ""
        self.current_kind = ""
        self.current_card = ""
        self._reset_prompt_gate(awaiting_bot=False)
        self.spin_result = None
        if self.completed_human > self.completed_bot:
            self.winner = "human"
            self.draw = False
        elif self.completed_bot > self.completed_human:
            self.winner = "bot"
            self.draw = False
        else:
            self.winner = ""
            self.draw = True
        return self.snapshot()

    def resign_human(self) -> None:
        if self.finished:
            raise ValueError("本局真心话大冒险已经结束")
        self.prompt_id += 1
        self.phase = "finished"
        self.winner = "bot"
        self.draw = False
        self.current_target = ""
        self.current_kind = ""
        self.current_card = ""
        self._reset_prompt_gate(awaiting_bot=False)
        self.spin_result = None

    def snapshot(self) -> dict[str, Any]:
        return {
            "kind": "truth_or_dare",
            "phase": self.phase,
            "tier": self.tier,
            "tier_label": TIER_LABELS[self.tier],
            "max_tier": self.max_tier,
            "max_tier_label": TIER_LABELS[self.max_tier],
            "allowed_tiers": list(self.allowed_tiers),
            "allow_custom_deck": self.allow_custom_deck,
            "round_number": self.round_number,
            "prompt_id": self.prompt_id,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "difficulty": self.difficulty,
            "current_target": self.current_target,
            "current_kind": self.current_kind,
            "current_card": self.current_card,
            "human_replied": self.human_replied,
            "bot_replied": self.bot_replied,
            "awaiting_bot_reply": self.awaiting_bot_reply,
            "bot_reply_error": self.bot_reply_error,
            "can_complete": self.can_complete,
            "complete_block_reason": self.complete_block_reason,
            "spin_result": dict(self.spin_result) if self.spin_result else None,
            "completed_human": self.completed_human,
            "completed_bot": self.completed_bot,
            "skipped": self.skipped,
            "custom_deck_id": self.custom_deck_id,
            "custom_deck_name": self.custom_deck_name,
            "custom_card_counts": {
                "truths": len(self.custom_truths),
                "dares": len(self.custom_dares),
            },
            "history": [dict(item) for item in self.history[-60:]],
        }

    public_snapshot = snapshot

    def _load_custom_cards(self, payload: Mapping[str, Any]) -> None:
        validated = validate_deck(payload, require_non_empty=False)
        self.custom_deck_id = str(validated["id"])
        self.custom_deck_name = str(validated["name"])
        self.custom_truths = list(validated["truths"])
        self.custom_dares = list(validated["dares"])
        # Reset used set for custom tier when loading a fresh deck.
        self.used_cards.pop("custom:truth", None)
        self.used_cards.pop("custom:dare", None)

    def _pool_for(self, kind: TodKind) -> list[str]:
        if self.tier == "custom":
            return list(self.custom_truths if kind == "truth" else self.custom_dares)
        return list(BUILTIN_CARDS[self.tier][kind])

    def _draw_card(self, kind: TodKind, *, exclude: str = "") -> str:
        pool = self._pool_for(kind)
        if not pool:
            label = "真心话" if kind == "truth" else "大冒险"
            raise ValueError(
                f"当前「{TIER_LABELS[self.tier]}」卡组还没有{label}题目，请先在自定义编辑器中添加题目"
            )
        bucket = f"{self.tier}:{kind}"
        used = self.used_cards.setdefault(bucket, set())
        fresh = [card for card in pool if card not in used and card != exclude]
        if not fresh:
            used.clear()
            fresh = [card for card in pool if card != exclude] or list(pool)
        picked = secrets.choice(fresh)
        used.add(picked)
        return picked


class TruthOrDareStore:
    """Atomic, bound-QQ-scoped local JSON storage for DIY Truth or Dare decks."""

    VERSION = 1
    DEFAULT_FILENAME = "custom_tod_decks.json"

    def __init__(
        self,
        path: Path | str,
        *,
        max_decks_per_user: int = MAX_DECKS_PER_USER,
        max_users: int = 1000,
    ) -> None:
        raw_path = Path(path)
        self.path = (
            raw_path
            if raw_path.suffix.lower() == ".json"
            else raw_path / self.DEFAULT_FILENAME
        )
        self.max_decks_per_user = max(1, int(max_decks_per_user))
        self.max_users = max(20, int(max_users))
        self._lock = threading.RLock()
        self._by_owner: dict[str, dict[str, dict[str, Any]]] = self._load()

    def list_decks(self, owner_qq: Any) -> list[dict[str, Any]]:
        """Return saved custom decks for a bound QQ; anonymous always gets []."""
        qq = normalize_qq(owner_qq)
        if not qq:
            return []
        with self._lock:
            decks = list(self._by_owner.get(qq, {}).values())
            decks.sort(
                key=lambda item: float(item.get("updated_at") or 0.0),
                reverse=True,
            )
            return [self._clone_deck(item) for item in decks]

    def get_deck(self, owner_qq: Any, deck_id: str) -> dict[str, Any] | None:
        qq = normalize_qq(owner_qq)
        did = str(deck_id or "").strip()
        if not qq or not did:
            return None
        with self._lock:
            item = self._by_owner.get(qq, {}).get(did)
            return self._clone_deck(item) if item else None

    def save_deck(
        self,
        owner_qq: Any,
        deck: Mapping[str, Any],
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Validate and persist a local custom deck for a bound QQ."""
        qq = normalize_qq(owner_qq)
        if not qq:
            raise PermissionError("只有已绑定 QQ 的玩家可以保存自定义卡组")

        validated = validate_deck(deck, require_non_empty=True)
        current = time.time() if now is None else float(now)
        did = str(validated["id"])

        with self._lock:
            user_map = self._by_owner.setdefault(qq, {})
            if did not in user_map and len(user_map) >= self.max_decks_per_user:
                raise ValueError(
                    f"每位玩家最多保存 {self.max_decks_per_user} 套自定义卡组，请先删除旧卡组"
                )
            record = {
                **validated,
                "updated_at": current,
            }
            user_map[did] = record
            self._evict_overflow_users()
            self._save()
            return self._clone_deck(record)

    def delete_deck(self, owner_qq: Any, deck_id: str) -> bool:
        """Delete one saved custom deck belonging to a bound QQ."""
        qq = normalize_qq(owner_qq)
        if not qq:
            raise PermissionError("只有已绑定 QQ 的玩家可以删除自定义卡组")
        did = str(deck_id or "").strip()
        if not did:
            return False
        with self._lock:
            user_map = self._by_owner.get(qq)
            if not user_map or did not in user_map:
                return False
            user_map.pop(did, None)
            if not user_map:
                self._by_owner.pop(qq, None)
            self._save()
            return True

    def import_deck(
        self,
        owner_qq: Any,
        payload: Any,
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Parse and save an imported custom deck JSON string or dict."""
        if isinstance(payload, str):
            try:
                parsed = json.loads(payload)
            except json.JSONDecodeError as exc:
                raise ValueError("导入内容不是合法的 JSON 格式") from exc
        elif isinstance(payload, Mapping):
            parsed = dict(payload)
        else:
            raise ValueError("导入内容必须是 JSON 对象或 JSON 字符串")
        return self.save_deck(owner_qq, parsed, now=now)

    def export_deck(self, owner_qq: Any, deck_id: str) -> dict[str, Any] | None:
        deck = self.get_deck(owner_qq, deck_id)
        if deck is None:
            return None
        return {
            "version": 1,
            "id": deck["id"],
            "name": deck["name"],
            "truths": list(deck["truths"]),
            "dares": list(deck["dares"]),
        }

    @staticmethod
    def _clone_deck(record: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "version": int(record.get("version") or 1),
            "id": str(record.get("id") or ""),
            "name": str(record.get("name") or ""),
            "truths": list(record.get("truths") or []),
            "dares": list(record.get("dares") or []),
            "updated_at": float(record.get("updated_at") or 0.0),
        }

    def _evict_overflow_users(self) -> None:
        if len(self._by_owner) <= self.max_users:
            return
        ranked = sorted(
            self._by_owner.items(),
            key=lambda item: max(
                (float(deck.get("updated_at") or 0.0) for deck in item[1].values()),
                default=0.0,
            ),
            reverse=True,
        )
        for key, _val in ranked[self.max_users :]:
            self._by_owner.pop(key, None)

    def _load(self) -> dict[str, dict[str, dict[str, Any]]]:
        if not self.path.is_file():
            return {}
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            raw_owners = (
                payload.get("owners", {}) if isinstance(payload, dict) else {}
            )
            if not isinstance(raw_owners, dict):
                raise ValueError("owners 字段不是对象")
            result: dict[str, dict[str, dict[str, Any]]] = {}
            for raw_qq, raw_decks in raw_owners.items():
                qq = normalize_qq(raw_qq)
                if not qq or not isinstance(raw_decks, dict):
                    continue
                clean_map: dict[str, dict[str, Any]] = {}
                for did, raw_deck in raw_decks.items():
                    if not isinstance(raw_deck, Mapping):
                        continue
                    try:
                        validated = validate_deck(
                            raw_deck, default_id=str(did), require_non_empty=True
                        )
                    except ValueError:
                        continue
                    clean_map[str(validated["id"])] = {
                        **validated,
                        "updated_at": float(raw_deck.get("updated_at") or 0.0),
                    }
                    if len(clean_map) >= self.max_decks_per_user:
                        break
                if clean_map:
                    result[qq] = clean_map
            return result
        except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("[GameCompanion] 读取自定义真心话卡组失败，已回退空仓库: %s", exc)
            return {}

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(
            f".{self.path.name}.{secrets.token_hex(4)}.tmp"
        )
        payload = {
            "version": self.VERSION,
            "owners": self._by_owner,
        }
        try:
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            try:
                os.chmod(temporary, 0o600)
            except OSError:
                pass
            os.replace(temporary, self.path)
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
