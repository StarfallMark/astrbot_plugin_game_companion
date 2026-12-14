"""Two-way chat-native Daily Fortune Slip & Duo Resonance game (每日奇遇签).

Lives directly in everyday QQ / WeChat chat:
- Date-locked daily fortune slips per ``(conversation, YYYY-MM-DD, holder)`` with
  optional once-per-day reroll.
- Duo Fortune pairs User's upper slip and Bot's lower slip to compute a
  deterministic-per-day resonance score (60-100), combined duo blessing, and shared
  daily chat mini-quest.
- Micro-quest completion tracks consecutive daily streaks per conversation/holder.
- Custom fortune slips support strict private-chat scoping via ``private_targets``.
"""

from __future__ import annotations

from copy import deepcopy
import datetime
import hashlib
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

HolderKind = Literal["user", "bot"]

_MAX_CUSTOM_SLIPS = 100
_MAX_CONVERSATIONS = 160
_MAX_DAYS_PER_CONV = 30

FORTUNE_TIERS: tuple[str, ...] = (
    "SSR隐藏金签",
    "上上签",
    "大吉",
    "中吉",
    "小吉",
    "奇遇签",
)

_TIER_WEIGHTS: dict[str, int] = {
    "SSR隐藏金签": 6,
    "上上签": 18,
    "大吉": 24,
    "中吉": 22,
    "小吉": 14,
    "奇遇签": 16,
}

_TIER_BONUS: dict[str, int] = {
    "SSR隐藏金签": 6,
    "上上签": 4,
    "大吉": 2,
    "奇遇签": 3,
    "中吉": 1,
    "小吉": 0,
}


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


BUILTIN_FORTUNE_SLIPS: tuple[dict[str, Any], ...] = (
    # SSR隐藏金签 (2)
    {
        "id": "df_ssr_starlight",
        "tier": "SSR隐藏金签",
        "title": "星河偏爱金签",
        "poem": "万千星轨忽同频，抬眼便是偏爱云。",
        "lucky_item": "一枚闪闪发亮的星芒书签",
        "lucky_color": "流光香槟金",
        "micro_quest": "今天在聊天里互相送出一句最走心的专属夸奖，夸到对方忍不住嘴角上扬。",
        "advice": "今日气场满格，想做的事别犹豫，连小插曲都会替你铺路。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_ssr_koi",
        "tier": "SSR隐藏金签",
        "title": "锦鲤跃门金签",
        "poem": "清波一跃惊云影，好运连环不请来。",
        "lucky_item": "加了双份小料的限定特调饮品",
        "lucky_color": "朝霞鎏金红",
        "micro_quest": "在聊天里立下一个今天一定能顺手完成的小愿望，等完成时回来报喜。",
        "advice": "罕见隐藏金签降临！今天适合开启新计划、顺手抽盲盒或尝试新鲜事物。",
        "builtin": True,
        "enabled": True,
    },
    # 上上签 (4)
    {
        "id": "df_ss_moonwind",
        "tier": "上上签",
        "title": "清风见月签",
        "poem": "晚风拂过旧长街，心事轻如纸鸢飞。",
        "lucky_item": "一本随手翻到好句子的旧书",
        "lucky_color": "月白银蓝",
        "micro_quest": "和对方分享一个你最近觉得特别治愈或放松的瞬间。",
        "advice": "心情通透、沟通顺畅，放轻松按自己的节奏推进就会收获惊喜。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_ss_aurora",
        "tier": "上上签",
        "title": "极光降临签",
        "poem": "夜色尽头浮翠带，恰逢奇景照心怀。",
        "lucky_item": "一副能隔绝喧嚣的耳机",
        "lucky_color": "极光薄荷绿",
        "micro_quest": "给对方推荐一首今天特别想单曲循环的歌，并说说为什么。",
        "advice": "灵感值拉满的一天，脑海里冒出的奇思妙想值得马上记下来。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_ss_blossom",
        "tier": "上上签",
        "title": "花开满路签",
        "poem": "行到水穷花自绽，不必催春春自来。",
        "lucky_item": "便利店偶遇的新口味小甜点",
        "lucky_color": "樱雾浅粉",
        "micro_quest": "在聊天里给对方起一个仅限今天生效的俏皮外号。",
        "advice": "人缘与好感双双在线，主动发出善意信号会得到加倍回响。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_ss_resonance",
        "tier": "上上签",
        "title": "心有灵犀签",
        "poem": "未曾开口意先通，一笑相逢万事融。",
        "lucky_item": "两张成对的小贴纸或徽章",
        "lucky_color": "暮色薰衣草紫",
        "micro_quest": "和对方玩一轮默契快问快答或心灵感应，看看今天有多合拍。",
        "advice": "极适合结伴聊天或合作办事，搭档的直觉会给你带来关键助攻。",
        "builtin": True,
        "enabled": True,
    },
    # 大吉 (4)
    {
        "id": "df_dj_latte",
        "tier": "大吉",
        "title": "热拿铁满格签",
        "poem": "奶泡温柔香气暖，一杯落肚百事欢。",
        "lucky_item": "温热顺口的一杯拿铁或奶茶",
        "lucky_color": "焦糖燕麦棕",
        "micro_quest": "聊聊今天最想吃或最想喝的一样东西，互相云投喂一口。",
        "advice": "精力稳步回升，先把自己喂饱哄开心，效率自然水涨船高。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_dj_sail",
        "tier": "大吉",
        "title": "顺风扬帆签",
        "poem": "帆借轻风千里顺，波平浪静正启航。",
        "lucky_item": "一支写起来超顺滑的中性笔",
        "lucky_color": "晴空海盐蓝",
        "micro_quest": "把今天最想搞定的一件小事说出来，让对方帮你加油鼓劲。",
        "advice": "卡壳许久的小问题今天有破局苗头，趁着顺风直接推进吧。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_dj_sunbeam",
        "tier": "大吉",
        "title": "午后晴光签",
        "poem": "斜阳落满窗台暖，懒猫翻身梦亦甜。",
        "lucky_item": "靠窗的一缕阳光和一杯温水",
        "lucky_color": "奶油鹅蛋黄",
        "micro_quest": "拍一张或用文字描述你此刻眼前看到的一个小风景发给对方。",
        "advice": "适合慢下来感受生活细节，午后时段容易迎来好消息。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_dj_treasure",
        "tier": "大吉",
        "title": "意外拾宝签",
        "poem": "无心插柳逢青翠，转角偶得小确幸。",
        "lucky_item": "口袋里翻出的小零钱或旧票根",
        "lucky_color": "翡翠青竹绿",
        "micro_quest": "和对方交换一个你最近新发现的宝藏梗、冷知识或好玩小东西。",
        "advice": "别只盯着直线目标，稍微绕个弯也许能撞见更有趣的小彩蛋。",
        "builtin": True,
        "enabled": True,
    },
    # 中吉 (4)
    {
        "id": "df_zj_teahouse",
        "tier": "中吉",
        "title": "浮生偷闲签",
        "poem": "忙里偷闲斟浅茗，片刻松弛胜千金。",
        "lucky_item": "软乎乎的抱枕或解压小挂件",
        "lucky_color": "抹茶雾灰绿",
        "micro_quest": "向对方坦白今天有没有打算正大光明地摸五分钟鱼。",
        "advice": "今天不必勉强冲刺，保持张弛有度反而走得更远。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_zj_steady",
        "tier": "中吉",
        "title": "稳步升温签",
        "poem": "文火慢熬终成味，细水长流见真心。",
        "lucky_item": "温热的保温杯",
        "lucky_color": "暖陶杏橘色",
        "micro_quest": "用三个词总结一下你这周到目前为止的整体心情。",
        "advice": "平淡里藏着踏实感，把眼前手边的小事理顺就很棒。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_zj_cloud",
        "tier": "中吉",
        "title": "云卷云舒签",
        "poem": "天边云影随风散，不与微尘较短长。",
        "lucky_item": "一片形状奇特的云朵",
        "lucky_color": "天青云朵白",
        "micro_quest": "把一件轻微烦心的小事丢给对方帮忙吐槽两句，吐完立刻翻篇。",
        "advice": "遇到小分歧别较真，换个轻松角度看就会云开雾散。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_zj_melody",
        "tier": "中吉",
        "title": "轻快副歌签",
        "poem": "脚步合着轻旋律，寻常巷陌亦生风。",
        "lucky_item": "手机里私藏的宝藏歌单",
        "lucky_color": "苏打汽水蓝",
        "micro_quest": "在聊天里哼一句歌词或发一句你很喜欢的台词考考对方。",
        "advice": "用一点仪式感点缀日常，普通的一天也能过出电影 BGM 的味道。",
        "builtin": True,
        "enabled": True,
    },
    # 小吉 (3)
    {
        "id": "df_xj_spark",
        "tier": "小吉",
        "title": "微光蓄力签",
        "poem": "星火虽微犹待势，静待明朝照满途。",
        "lucky_item": "一盏暖黄小夜灯",
        "lucky_color": "暖橘琥珀色",
        "micro_quest": "在聊天里夸自己一件今天已经做得不错的小事，不准谦虚！",
        "advice": "处于悄悄充电的蓄力期，允许自己慢半拍，不必苛责完美。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_xj_rain",
        "tier": "小吉",
        "title": "细雨润心签",
        "poem": "檐角轻滴声细碎，刚好躲雨听心声。",
        "lucky_item": "一把透明晴雨伞",
        "lucky_color": "雾雨青蓝色",
        "micro_quest": "和对方聊聊：如果现在外面突然下起小雨，你最想待在哪儿干嘛？",
        "advice": "适合做减法、整理桌面或收心独处，减少无效内耗就是大赚。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_xj_rest",
        "tier": "小吉",
        "title": "宜早睡早歇签",
        "poem": "今宵好梦先留座，万事明朝再从容。",
        "lucky_item": "刚晒过太阳的软被子",
        "lucky_color": "晚星深靛蓝",
        "micro_quest": "和对方约定今晚的睡觉时间，睡前互道一句认真版晚安。",
        "advice": "今日最大幸运密码是「好好休息」，多喝温水别硬撑熬夜。",
        "builtin": True,
        "enabled": True,
    },
    # 奇遇签 (3)
    {
        "id": "df_qy_cat",
        "tier": "奇遇签",
        "title": "巷口橘猫带路签",
        "poem": "忽逢胖橘回头望，尾尖一摆指奇缘。",
        "lucky_item": "一只偶遇或刷到的小猫咪表情包",
        "lucky_color": "橘猫奶黄橘",
        "micro_quest": "现在立刻给对方讲一个脑洞大开的假设题，看看对方会怎么选。",
        "advice": "今天容易撞见可爱又无厘头的小插曲，保持好奇心会收获双倍快乐。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_qy_ticket",
        "tier": "奇遇签",
        "title": "旧电影票根签",
        "poem": "折角票根藏旧梦，重逢光影叙新篇。",
        "lucky_item": "一张舍不得丢的纪念卡片",
        "lucky_color": "胶片复古红",
        "micro_quest": "和对方即兴演 2 轮「偶然重逢的神秘老友」迷你小剧场。",
        "advice": "怀旧与新奇并存的一天，重温老歌、老电影或旧话题会有新感动。",
        "builtin": True,
        "enabled": True,
    },
    {
        "id": "df_qy_comet",
        "tier": "奇遇签",
        "title": "流星灵感突袭签",
        "poem": "长空忽掠一道白，奇念撞怀笑颜开。",
        "lucky_item": "一张写满涂鸦的便利贴",
        "lucky_color": "电光紫罗兰",
        "micro_quest": "用一句话共创一个荒诞但浪漫的今日冒险开头，让对方接下一句。",
        "advice": "别按剧本出牌！今天最棒的时刻往往藏在临时起意里。",
        "builtin": True,
        "enabled": True,
    },
)

_DUO_BLESSINGS: dict[str, tuple[str, ...]] = {
    "天作合拍": (
        "双签气场几乎完美同频！今天无论闲聊、吐槽还是即兴整活，你们都能精准接住彼此抛出的每一个梗。",
        "星轨严丝合缝的一天！上下两签互相加持，哪怕随便聊两句日常都能聊出满满情绪价值。",
        "满格默契降临！今天适合大胆开启新小剧场或盲盒挑战，越玩越上头。",
    ),
    "默契满格": (
        "一唱一和刚刚好！一方负责抛奇思妙想，一方负责稳稳托住，今日聊天舒适度拉满。",
        "温暖又合拍的双签组合，彼此的小确幸加在一起直接翻倍！",
        "今日频率高度契合，随口一句问候都能点亮一整天的好心情。",
    ),
    "暖意同频": (
        "节奏舒缓而融洽，像午后共享一杯热茶般自在，不用刻意找话题也能聊得很开心。",
        "稳中带甜的双人签象，适合互相分享今天遇到的小风景与小烦恼。",
        "一静一动恰成呼应，今天记得多给彼此一点耐心和小小的夸夸。",
    ),
    "奇妙互补": (
        "反差感满满的趣味组合！思维方向看似不同，碰撞在一起反而最容易诞生神展开。",
        "奇妙的化学反应日，越是意想不到的聊天分支，越可能擦出让人笑出声的火花！",
        "一冷一热正好互补，今天互相给对方当一次「反方向参谋」会很有意思。",
    ),
}

_DUO_SHARED_QUESTS: tuple[str, ...] = (
    "共创今日一句话日记：由你起前半句，Bot 接后半句，合成今天的专属纪念句。",
    "双向云投喂任务：各自给对方挑一杯今天最配心情的虚拟饮品并写一句杯套寄语。",
    "限时互夸挑战：各自说出一个最近才注意到的对方闪光点。",
    "三分钟脑洞接龙：围绕「今天路上突然捡到一个会说话的盒子」一人接两句。",
    "今日 BGM 交换：各自选一首最配今天天气的歌送给对方。",
    "暗号约定任务：一起定一个仅限今天有效的可爱暗号，等晚些时候谁先对上谁赢。",
    "微剧场开演：用 3 轮对话演完「在 24 小时便利店刚好同时伸手拿最后一个饭团」。",
    "烦恼回收站：把今天最想吐槽的一件小事交出来，一起用离谱乐观法重新改写它。",
    "今日外号盲盒：各自给对方起一个仅限今天生效的奇遇称号并认真叫一次。",
    "星空许愿池：各自说一个这周内就能轻松实现的小目标，互相监督打卡。",
)


class DailyFortuneGame(BaseChatGame):
    """Chat-native daily fortune slip, duo resonance & streak engine."""

    descriptor = ChatGameDescriptor(
        game_id="daily_fortune",
        name="每日奇遇签",
        tagline="每日锁定一签、双人合签测默契，打卡今日聊天微任务攒连击",
        description=(
            "按日期锁定的纯聊天每日奇遇签玩法。支持个人抽签、每日限一次重抽、"
            "与 Bot 配对双人合签（稳定共振分 + 共享微任务），以及微任务连续打卡连击与私聊专属自定义签文。"
        ),
        category="daily_fortune",
        icon="sparkles",
        tool_name="game_companion_chat_game",
        commands=("/运势", "/game 运势", "/game 合签"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path,
        *,
        allow_reroll: bool = True,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self._rng = random.SystemRandom()
        path = Path(storage_path)
        self.storage_path = path / "daily_fortune.json" if path.is_dir() else path
        self.allow_reroll = bool(allow_reroll)

        self._builtin_by_id: dict[str, dict[str, Any]] = {
            item["id"]: deepcopy(item) for item in BUILTIN_FORTUNE_SLIPS
        }
        self._custom_slips: dict[str, dict[str, Any]] = {}
        # conv_key -> {"conversation_label": ..., "days": {date: {"user": rec, "bot": rec, "duo_counted": bool}}, "streaks": {"user": {...}, "bot": {...}}}
        self._records: dict[str, dict[str, Any]] = {}
        self._stats: dict[str, int] = {
            "total_draws": 0,
            "total_rerolls": 0,
            "total_duo_draws": 0,
            "total_quests_completed": 0,
            "ssr_draws": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "allow_reroll" in settings:
                self.allow_reroll = bool(settings["allow_reroll"])

    # ------------------------------------------------------------------
    # Custom slip CRUD & visibility
    # ------------------------------------------------------------------

    def _validate_custom_slip(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, Mapping):
            raise ValueError("自定义签文定义必须是对象。")
        title = _clean(raw.get("title"), 40)
        if not title:
            raise ValueError("签文标题不能为空（1-40 字）。")
        tier = _clean(raw.get("tier"), 20) or "奇遇签"
        if tier not in _TIER_WEIGHTS:
            raise ValueError(
                f"签位等级无效：{tier}（支持：{' / '.join(FORTUNE_TIERS)}）"
            )
        poem = _clean(raw.get("poem"), 120) or "清风徐来逢喜事，顺遂安然度今朝。"
        lucky_item = _clean(raw.get("lucky_item"), 60) or "一杯合心意的热饮"
        lucky_color = _clean(raw.get("lucky_color"), 32) or "星光暖白"
        micro_quest = _clean(raw.get("micro_quest"), 160) or "今天和对方分享一件让你开心的小事。"
        advice = _clean(raw.get("advice"), 160) or "保持好心情，幸运就在转角处。"
        raw_id = _clean(raw.get("id") or raw.get("slip_id"), 48)
        slip_id = raw_id or f"cs_{secrets.token_hex(4)}"
        if slip_id in self._builtin_by_id:
            raise ValueError(f"自定义签文 ID「{slip_id}」与内置签文冲突，请更换 ID。")
        enabled = raw.get("enabled", True) is not False
        private_targets = normalize_private_targets(raw.get("private_targets"))
        return {
            "id": slip_id,
            "tier": tier,
            "title": title,
            "poem": poem,
            "lucky_item": lucky_item,
            "lucky_color": lucky_color,
            "micro_quest": micro_quest,
            "advice": advice,
            "private_targets": private_targets,
            "enabled": enabled,
            "builtin": False,
        }

    def save_custom_slip(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        item = self._validate_custom_slip(raw)
        sid = item["id"]
        with self._lock:
            if sid not in self._custom_slips and len(self._custom_slips) >= _MAX_CUSTOM_SLIPS:
                raise ValueError(f"自定义签文数量已达上限（{_MAX_CUSTOM_SLIPS} 条）。")
            self._custom_slips[sid] = item
            self._save_locked()
            return deepcopy(item)

    def delete_custom_slip(self, slip_id: str) -> bool:
        sid = str(slip_id or "").strip()
        with self._lock:
            if sid not in self._custom_slips:
                raise ValueError(f"找不到自定义签文：{sid}")
            del self._custom_slips[sid]
            self._save_locked()
            return True

    def visible_slips(self, conv: ChatConversation | None = None) -> list[dict[str, Any]]:
        with self._lock:
            out: list[dict[str, Any]] = []
            for item in BUILTIN_FORTUNE_SLIPS:
                copied = deepcopy(item)
                copied["private_targets"] = []
                out.append(copied)
            for item in self._custom_slips.values():
                if item.get("enabled", True) is False:
                    continue
                if not is_target_visible(item.get("private_targets"), conv):
                    continue
                out.append(deepcopy(item))
            return out

    # ------------------------------------------------------------------
    # Daily draw, reroll, duo fortune & quest completion
    # ------------------------------------------------------------------

    def _get_or_create_conv_record_locked(self, conv: ChatConversation) -> dict[str, Any]:
        conv_key = conv.canonical_key
        rec = self._records.get(conv_key)
        if rec is None:
            rec = {
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "days": {},
                "streaks": {
                    "user": {"streak": 0, "best_streak": 0, "total_completed": 0, "last_completed_date": ""},
                    "bot": {"streak": 0, "best_streak": 0, "total_completed": 0, "last_completed_date": ""},
                },
                "updated_at": round(time.time(), 3),
            }
            self._records[conv_key] = rec
        else:
            rec["conversation_label"] = conv.display_label
            rec.setdefault("days", {})
            streaks = rec.setdefault("streaks", {})
            for side in ("user", "bot"):
                streaks.setdefault(
                    side,
                    {"streak": 0, "best_streak": 0, "total_completed": 0, "last_completed_date": ""},
                )
        return rec

    def _pick_slip_locked(
        self,
        conv: ChatConversation,
        *,
        exclude_ids: set[str] | None = None,
    ) -> dict[str, Any]:
        slips = self.visible_slips(conv)
        if not slips:
            raise ValueError("当前会话没有可用的奇遇签池。")
        excluded = exclude_ids or set()
        pool = [s for s in slips if s["id"] not in excluded] or slips
        by_tier: dict[str, list[dict[str, Any]]] = {}
        for s in pool:
            by_tier.setdefault(str(s["tier"]), []).append(s)

        weighted_tiers = [
            (tier, _TIER_WEIGHTS.get(tier, 10))
            for tier in by_tier
            if by_tier[tier]
        ]
        total_w = sum(w for _, w in weighted_tiers)
        roll = self._rng.randint(1, max(1, total_w))
        acc = 0
        chosen_tier = weighted_tiers[0][0]
        for tier, w in weighted_tiers:
            acc += w
            if roll <= acc:
                chosen_tier = tier
                break
        return deepcopy(self._rng.choice(by_tier[chosen_tier]))

    def _prune_conv_days_locked(self, rec: dict[str, Any]) -> None:
        days = rec.get("days")
        if not isinstance(days, dict) or len(days) <= _MAX_DAYS_PER_CONV:
            return
        keep_keys = sorted(days.keys(), reverse=True)[:_MAX_DAYS_PER_CONV]
        rec["days"] = {k: days[k] for k in keep_keys}

    def draw_daily(
        self,
        conv: ChatConversation,
        *,
        holder: str = "user",
        reroll: bool = False,
        today: str | None = None,
    ) -> dict[str, Any]:
        """Draw today's date-locked fortune slip (or reroll once if allowed)."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        date_str = _resolve_date(today)
        norm_holder: HolderKind = "bot" if str(holder or "").strip().lower() == "bot" else "user"

        with self._lock:
            conv_rec = self._get_or_create_conv_record_locked(conv)
            day_bucket = conv_rec["days"].setdefault(date_str, {})
            existing = day_bucket.get(norm_holder)
            streak_info = deepcopy(conv_rec["streaks"][norm_holder])

            if existing is not None and not reroll:
                return {
                    "already_drawn": True,
                    "rerolled": False,
                    "date": date_str,
                    "holder": norm_holder,
                    "record": deepcopy(existing),
                    "can_reroll": bool(self.allow_reroll and not existing.get("rerolled")),
                    "streak": streak_info,
                    "narration_hint": (
                        f"今天（{date_str}）已经抽过每日奇遇签啦，请温柔重温今天这支「{existing['slip']['title']}」与今日微任务"
                        + ("（如果还没重抽过且对方想换运，也可以提醒还有 1 次重抽机会）。" if self.allow_reroll and not existing.get("rerolled") else "。")
                    ),
                }

            if reroll:
                if not self.allow_reroll:
                    raise PermissionError("管理员已关闭每日奇遇签重抽功能，今天就接住这一签的好运吧。")
                if existing is None:
                    raise ValueError("今天还没抽过签呢，请先抽今日第一签再决定是否重抽。")
                if existing.get("rerolled"):
                    raise ValueError("今天已经用过唯一一次重抽机会啦，明天再抽新签吧！")
                prev_id = str(existing.get("slip", {}).get("id") or "")
                prev_title = str(existing.get("slip", {}).get("title") or "")
                new_slip = self._pick_slip_locked(conv, exclude_ids={prev_id})
                new_rec = {
                    "date": date_str,
                    "holder": norm_holder,
                    "slip": new_slip,
                    "rerolled": True,
                    "previous_slip_title": prev_title,
                    "quest_completed": False,
                    "completed_at": 0.0,
                    "drawn_at": round(time.time(), 3),
                }
                day_bucket[norm_holder] = new_rec
                conv_rec["updated_at"] = round(time.time(), 3)
                self._stats["total_rerolls"] += 1
                if new_slip["tier"] == "SSR隐藏金签":
                    self._stats["ssr_draws"] += 1
                self._save_locked()
                return {
                    "already_drawn": False,
                    "rerolled": True,
                    "date": date_str,
                    "holder": norm_holder,
                    "record": deepcopy(new_rec),
                    "can_reroll": False,
                    "streak": streak_info,
                    "narration_hint": (
                        f"重抽换运成功！原本的「{prev_title}」换成了【{new_slip['tier']}】「{new_slip['title']}」。"
                        "请用你的日常人设解签，并自然带出今天的聊天微任务！"
                    ),
                }

            # First draw today
            slip = self._pick_slip_locked(conv)
            new_rec = {
                "date": date_str,
                "holder": norm_holder,
                "slip": slip,
                "rerolled": False,
                "previous_slip_title": "",
                "quest_completed": False,
                "completed_at": 0.0,
                "drawn_at": round(time.time(), 3),
            }
            day_bucket[norm_holder] = new_rec
            conv_rec["updated_at"] = round(time.time(), 3)
            self._stats["total_draws"] += 1
            if slip["tier"] == "SSR隐藏金签":
                self._stats["ssr_draws"] += 1
            self._prune_conv_days_locked(conv_rec)
            self._enforce_conv_cap_locked()
            self._save_locked()
            return {
                "already_drawn": False,
                "rerolled": False,
                "date": date_str,
                "holder": norm_holder,
                "record": deepcopy(new_rec),
                "can_reroll": bool(self.allow_reroll),
                "streak": streak_info,
                "narration_hint": (
                    f"抽到了今天的【{slip['tier']}】「{slip['title']}」！请用日常聊天的温柔/俏皮口吻解签，"
                    "把签诗、幸运物/色和今日聊天微任务自然聊出来，别生硬照念 JSON 字段。"
                ),
            }

    def duo_fortune(
        self,
        conv: ChatConversation,
        *,
        today: str | None = None,
    ) -> dict[str, Any]:
        """Pair User's upper slip and Bot's lower slip into a deterministic daily duo fortune."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        date_str = _resolve_date(today)

        with self._lock:
            user_res = self.draw_daily(conv, holder="user", reroll=False, today=date_str)
            bot_res = self.draw_daily(conv, holder="bot", reroll=False, today=date_str)
            user_slip = user_res["record"]["slip"]
            bot_slip = bot_res["record"]["slip"]

            seed_str = f"{conv.canonical_key}|{date_str}|{user_slip['id']}|{bot_slip['id']}"
            digest = hashlib.sha256(seed_str.encode("utf-8")).digest()
            raw_val = int.from_bytes(digest[:4], "big")
            tier_boost = (
                _TIER_BONUS.get(str(user_slip["tier"]), 0)
                + _TIER_BONUS.get(str(bot_slip["tier"]), 0)
            )
            # Base range 60..94 + tier_boost (0..12) clamped to 60..100
            score = min(100, 60 + (raw_val % 35) + tier_boost)
            if score >= 90:
                resonance_tier = "天作合拍"
            elif score >= 80:
                resonance_tier = "默契满格"
            elif score >= 70:
                resonance_tier = "暖意同频"
            else:
                resonance_tier = "奇妙互补"

            blessings = _DUO_BLESSINGS[resonance_tier]
            blessing_idx = int.from_bytes(digest[4:8], "big") % len(blessings)
            quest_idx = int.from_bytes(digest[8:12], "big") % len(_DUO_SHARED_QUESTS)
            duo_blessing = blessings[blessing_idx]
            shared_quest = _DUO_SHARED_QUESTS[quest_idx]

            conv_rec = self._get_or_create_conv_record_locked(conv)
            day_bucket = conv_rec["days"].setdefault(date_str, {})
            if not day_bucket.get("duo_counted"):
                day_bucket["duo_counted"] = True
                self._stats["total_duo_draws"] += 1
                self._save_locked()

            return {
                "date": date_str,
                "user_slip": user_slip,
                "bot_slip": bot_slip,
                "user_record": user_res["record"],
                "bot_record": bot_res["record"],
                "resonance_score": score,
                "resonance_tier": resonance_tier,
                "duo_blessing": duo_blessing,
                "shared_quest": shared_quest,
                "narration_hint": (
                    f"今日双人合签默契度 {score} 分（{resonance_tier}）！上签是用户的「{user_slip['title']}」，"
                    f"下签是你的「{bot_slip['title']}」。请用生动人设解读这份双人合签，并顺势邀请对方一起完成今天的共享小任务。"
                ),
            }

    def complete_quest(
        self,
        conv: ChatConversation,
        *,
        holder: str = "user",
        today: str | None = None,
    ) -> dict[str, Any]:
        """Mark today's daily fortune micro-quest as completed and update consecutive streak."""
        allowed, reason = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(reason)
        date_str = _resolve_date(today)
        norm_holder: HolderKind = "bot" if str(holder or "").strip().lower() == "bot" else "user"

        with self._lock:
            conv_rec = self._get_or_create_conv_record_locked(conv)
            day_bucket = conv_rec["days"].get(date_str) or {}
            entry = day_bucket.get(norm_holder)
            if entry is None:
                raise ValueError("今天还没抽每日奇遇签呢，先抽一签再完成微任务打卡吧！")
            streak_box = conv_rec["streaks"][norm_holder]
            slip = entry["slip"]

            if entry.get("quest_completed"):
                return {
                    "already_completed": True,
                    "date": date_str,
                    "holder": norm_holder,
                    "streak": int(streak_box.get("streak", 0)),
                    "best_streak": int(streak_box.get("best_streak", 0)),
                    "total_completed": int(streak_box.get("total_completed", 0)),
                    "slip_title": slip["title"],
                    "micro_quest": slip["micro_quest"],
                    "narration_hint": "今天的奇遇微任务已经打过卡啦，笑着夸夸这份好习惯就行！",
                }

            entry["quest_completed"] = True
            entry["completed_at"] = round(time.time(), 3)
            last_date = str(streak_box.get("last_completed_date") or "")
            if last_date == _yesterday_iso(date_str):
                streak_box["streak"] = int(streak_box.get("streak", 0)) + 1
            else:
                streak_box["streak"] = 1
            streak_box["best_streak"] = max(
                int(streak_box.get("best_streak", 0)),
                int(streak_box["streak"]),
            )
            streak_box["total_completed"] = int(streak_box.get("total_completed", 0)) + 1
            streak_box["last_completed_date"] = date_str
            conv_rec["updated_at"] = round(time.time(), 3)
            self._stats["total_quests_completed"] += 1
            self._save_locked()

            cur_streak = int(streak_box["streak"])
            return {
                "already_completed": False,
                "date": date_str,
                "holder": norm_holder,
                "streak": cur_streak,
                "best_streak": int(streak_box["best_streak"]),
                "total_completed": int(streak_box["total_completed"]),
                "slip_title": slip["title"],
                "micro_quest": slip["micro_quest"],
                "narration_hint": (
                    f"今日奇遇微任务打卡成功！当前连续打卡 {cur_streak} 天。请用你的人设热情表扬一下今天的完成度！"
                ),
            }

    def status(
        self,
        conv: ChatConversation,
        *,
        today: str | None = None,
    ) -> dict[str, Any]:
        date_str = _resolve_date(today)
        with self._lock:
            conv_rec = self._records.get(conv.canonical_key)
            day_bucket = (conv_rec.get("days") or {}).get(date_str, {}) if conv_rec else {}
            user_rec = deepcopy(day_bucket.get("user")) if day_bucket.get("user") else None
            bot_rec = deepcopy(day_bucket.get("bot")) if day_bucket.get("bot") else None
            default_streak = {
                "streak": 0,
                "best_streak": 0,
                "total_completed": 0,
                "last_completed_date": "",
            }
            streaks = (
                deepcopy(conv_rec.get("streaks"))
                if conv_rec and isinstance(conv_rec.get("streaks"), dict)
                else {"user": dict(default_streak), "bot": dict(default_streak)}
            )
            return {
                "enabled": self.enabled,
                "date": date_str,
                "allow_reroll": self.allow_reroll,
                "user_record": user_rec,
                "bot_record": bot_rec,
                "streaks": streaks,
                "visible_slip_count": len(self.visible_slips(conv)),
            }

    # ------------------------------------------------------------------
    # Plain-text formatters for commands
    # ------------------------------------------------------------------

    @staticmethod
    def format_slip_text(result: Mapping[str, Any]) -> str:
        rec = result["record"]
        slip = rec["slip"]
        prefix = "✨ 今日奇遇签（重抽换运）" if result.get("rerolled") else (
            "✨ 今日奇遇签（今日已签）" if result.get("already_drawn") else "✨ 今日奇遇签"
        )
        lines = [
            f"{prefix} · {result['date']}",
            f"【{slip['tier']}】{slip['title']}",
            f"签诗：{slip['poem']}",
            f"幸运物：{slip['lucky_item']} ｜ 幸运色：{slip['lucky_color']}",
            f"🎯 今日微任务：{slip['micro_quest']}",
            f"💡 寄语：{slip['advice']}",
        ]
        if result.get("can_reroll"):
            lines.append("（今日还剩 1 次重抽换运机会；完成微任务可打卡攒连击！）")
        return "\n".join(lines)

    @staticmethod
    def format_duo_text(result: Mapping[str, Any]) -> str:
        u = result["user_slip"]
        b = result["bot_slip"]
        return "\n".join(
            [
                f"💞 每日双人合签 · {result['date']}",
                f"• 上签（你）：【{u['tier']}】{u['title']} — {u['poem']}",
                f"• 下签（Bot）：【{b['tier']}】{b['title']} — {b['poem']}",
                f"✨ 今日共振指数：{result['resonance_score']} / 100（{result['resonance_tier']}）",
                f"📜 合签评语：{result['duo_blessing']}",
                f"🎯 共享微任务：{result['shared_quest']}",
            ]
        )

    # ------------------------------------------------------------------
    # Tool & Admin dispatch
    # ------------------------------------------------------------------

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        act = str(action or "draw").strip().lower()
        today = str(params.get("today") or "").strip() or None
        holder = str(params.get("holder") or "user")
        if act == "draw":
            return self.draw_daily(conv, holder=holder, reroll=False, today=today)
        if act == "reroll":
            return self.draw_daily(conv, holder=holder, reroll=True, today=today)
        if act == "duo":
            return self.duo_fortune(conv, today=today)
        if act == "complete_quest":
            return self.complete_quest(conv, holder=holder, today=today)
        if act == "status":
            return self.status(conv, today=today)
        raise ValueError(
            f"不支持的每日奇遇签操作：{action}（支持 draw / reroll / duo / complete_quest / status）"
        )

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "save_custom_slip":
            item = self.save_custom_slip(payload.get("slip") or payload.get("item") or payload)
            return {"message": f"自定义奇遇签「{item['title']}」已保存", "slip": item}
        if act == "delete_custom_slip":
            sid = str(payload.get("id") or payload.get("slip_id") or "").strip()
            self.delete_custom_slip(sid)
            return {"message": f"已删除自定义奇遇签 {sid}"}
        raise ValueError(f"不支持的每日奇遇签管理操作：{action}")

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                **self._stats,
                "active_conversations": len(self._records),
                "builtin_slips": len(BUILTIN_FORTUNE_SLIPS),
                "custom_slips": len(self._custom_slips),
            }

    def admin_detail(self) -> dict[str, Any]:
        with self._lock:
            recent_records: list[dict[str, Any]] = []
            for rec in sorted(
                self._records.values(),
                key=lambda item: float(item.get("updated_at", 0.0)),
                reverse=True,
            )[:40]:
                days = rec.get("days") or {}
                latest_date = max(days.keys()) if days else ""
                latest_day = days.get(latest_date, {}) if latest_date else {}
                user_day = latest_day.get("user") or {}
                bot_day = latest_day.get("bot") or {}
                streaks = rec.get("streaks") or {}
                recent_records.append(
                    {
                        "conversation_key": rec["conversation_key"],
                        "conversation_label": rec.get("conversation_label", rec["conversation_key"]),
                        "latest_date": latest_date,
                        "latest_user_title": str((user_day.get("slip") or {}).get("title") or ""),
                        "latest_bot_title": str((bot_day.get("slip") or {}).get("title") or ""),
                        "user_quest_completed": bool(user_day.get("quest_completed")),
                        "user_streak": int((streaks.get("user") or {}).get("streak", 0)),
                        "bot_streak": int((streaks.get("bot") or {}).get("streak", 0)),
                        "updated_at": rec.get("updated_at", 0.0),
                    }
                )
            return {
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "allow_reroll": self.allow_reroll,
                },
                "stats": self.summary_stats(),
                "tiers": list(FORTUNE_TIERS),
                "builtin_slips": [
                    {**deepcopy(s), "private_targets": []} for s in BUILTIN_FORTUNE_SLIPS
                ],
                "custom_slips": [deepcopy(s) for s in self._custom_slips.values()],
                "recent_records": recent_records,
            }

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _enforce_conv_cap_locked(self) -> None:
        if len(self._records) <= _MAX_CONVERSATIONS:
            return
        ordered = sorted(
            self._records.items(),
            key=lambda kv: float(kv[1].get("updated_at", 0.0)),
            reverse=True,
        )[:_MAX_CONVERSATIONS]
        self._records = dict(ordered)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("custom_slips"), dict):
            for sid, entry in raw["custom_slips"].items():
                if not isinstance(entry, Mapping):
                    continue
                try:
                    norm = self._validate_custom_slip({**entry, "id": sid})
                    self._custom_slips[norm["id"]] = norm
                except Exception:
                    continue
        if isinstance(raw.get("records"), dict):
            for key, rec in raw["records"].items():
                if isinstance(rec, dict) and isinstance(rec.get("days"), dict):
                    self._records[str(key)] = rec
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
                    "custom_slips": self._custom_slips,
                    "records": self._records,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
