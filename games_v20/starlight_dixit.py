from __future__ import annotations

import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from .base import is_strict_int, normalize_difficulty

DixitPhase = Literal[
    "storyteller_pick",
    "decoy_pick",
    "voting",
    "round_result",
    "finished",
]
DixitOutcome = Literal["all_correct", "none_correct", "partial_correct"]

MIN_PLAYERS = 3
MAX_PLAYERS = 6
DEFAULT_PLAYERS = 4
HAND_SIZE = 6
DEFAULT_TARGET_SCORE = 20
DEFAULT_MAX_ROUNDS = 6
MIN_TARGET_SCORE = 6
MAX_TARGET_SCORE = 50
MIN_MAX_ROUNDS = 1
MAX_MAX_ROUNDS = 12
MAX_CLUE_CHARS = 60
MAX_EVENTS = 80

SKY_MOODS: tuple[str, ...] = (
    "starfall",
    "aurora",
    "eclipse",
    "twilight",
    "nebula",
    "moonmist",
    "dawn",
    "golden_hour",
    "midnight_sea",
    "violet_dream",
)

MOTIF_KINDS: tuple[str, ...] = (
    "crescent_moon",
    "hourglass",
    "paper_boat",
    "lighthouse",
    "floating_whale",
    "shattered_mirror",
    "clockwork_bird",
    "stairway_to_stars",
    "lantern_tree",
    "crystal_key",
    "cat_on_comet",
    "music_box",
    "star_compass",
    "glass_bottle",
    "floating_island",
    "origami_crane",
    "umbrella_rain",
    "pocket_watch",
    "dream_door",
    "prism_tower",
    "astral_fox",
    "celestial_harp",
    "snow_globe",
    "constellation_deer",
    "vintage_train",
    "hot_air_balloon",
    "book_wings",
    "crystal_rose",
    "tea_cup_galaxy",
    "spiral_shell",
)

_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(raw: Any, *, max_len: int = MAX_CLUE_CHARS) -> str:
    text = _CTRL_RE.sub("", str(raw or ""))
    text = " ".join(text.replace("\r", " ").replace("\n", " ").replace("\t", " ").split())
    return text[:max_len]


def _motif(
    kind: str,
    x: float,
    y: float,
    scale: float = 1.0,
    rotation: float = 0.0,
    tint: str = "#f8fafc",
) -> dict[str, Any]:
    return {
        "kind": kind,
        "x": round(x, 3),
        "y": round(y, 3),
        "scale": round(scale, 3),
        "rotation": round(rotation, 1),
        "tint": tint,
    }


@dataclass(frozen=True, slots=True)
class DixitCardSpec:
    """One richly defined procedural Starlight Observatory art card."""

    id: str
    title: str
    palette: tuple[str, str, str]
    sky_mood: str
    motifs: tuple[dict[str, Any], ...]
    tags: tuple[str, ...]
    poetic_clues: tuple[str, str, str]

    def to_visual_dict(self) -> dict[str, Any]:
        """Public visual payload for Canvas/SVG tarot card rendering (zero owner data)."""
        return {
            "id": self.id,
            "title": self.title,
            "palette": list(self.palette),
            "sky_mood": self.sky_mood,
            "motifs": [dict(m) for m in self.motifs],
            "tags": list(self.tags),
        }


# ======================================================================
# 64 Richly Defined Procedural Starlight Observatory Art Cards
# ======================================================================


def _build_dixit_deck() -> tuple[DixitCardSpec, ...]:
    specs: list[
        tuple[
            str,
            tuple[str, str, str],
            str,
            tuple[dict[str, Any], ...],
            tuple[str, ...],
            tuple[str, str, str],
        ]
    ] = [
        # 1-8: Voyages, Ocean & Moonlight
        (
            "星河纸船",
            ("#0f172a", "#1e3a8a", "#fde68a"),
            "midnight_sea",
            (
                _motif("paper_boat", 0.50, 0.66, 1.15, -6, "#fef3c7"),
                _motif("crescent_moon", 0.72, 0.24, 0.85, 12, "#fde68a"),
                _motif("glass_bottle", 0.26, 0.76, 0.55, 18, "#93c5fd"),
            ),
            ("航行", "童年", "星河", "孤独", "愿望", "月光"),
            ("载着未寄出的信驶向银河深处", "轻轻一折便装下了整片夜海", "纸页不怕浪涌，只怕忘了彼岸"),
        ),
        (
            "云端灯塔",
            ("#111827", "#312e81", "#fbbf24"),
            "twilight",
            (
                _motif("lighthouse", 0.50, 0.54, 1.20, 0, "#f8fafc"),
                _motif("floating_island", 0.50, 0.80, 1.05, 0, "#6366f1"),
                _motif("star_compass", 0.22, 0.26, 0.58, -15, "#fbbf24"),
            ),
            ("守望", "指引", "孤独", "光影", "归途", "勇气"),
            ("替所有迷航的梦留着一盏长明灯", "站在风口最寂寞却照得最远", "不必大声呼喊，光会穿过云雾"),
        ),
        (
            "鲸落星海",
            ("#090d24", "#1d4ed8", "#67e8f9"),
            "nebula",
            (
                _motif("floating_whale", 0.50, 0.48, 1.28, -10, "#93c5fd"),
                _motif("crescent_moon", 0.20, 0.24, 0.65, -20, "#fef08a"),
                _motif("lantern_tree", 0.66, 0.74, 0.60, 4, "#67e8f9"),
            ),
            ("深海", "辽阔", "自由", "温柔", "星辰", "治愈"),
            ("庞大的影子游过头顶却轻如叹息", "把深蓝的梦借给漫天碎星", "在无声的潮汐里听见远方呼唤"),
        ),
        (
            "碎镜月影",
            ("#1e1b4b", "#4c1d95", "#e2e8f0"),
            "eclipse",
            (
                _motif("shattered_mirror", 0.50, 0.52, 1.22, 5, "#e2e8f0"),
                _motif("crescent_moon", 0.56, 0.34, 0.75, -14, "#fef9c3"),
                _motif("crystal_rose", 0.30, 0.74, 0.58, -18, "#f472b6"),
            ),
            ("倒影", "秘密", "分裂", "记忆", "月光", "真相"),
            ("每一片裂痕里都藏着另一个自己", "拼回去也不再是从前的模样", "月光落在碎片上反而多出十个月亮"),
        ),
        (
            "发条青鸟",
            ("#172554", "#0f766e", "#fcd34d"),
            "dawn",
            (
                _motif("clockwork_bird", 0.52, 0.46, 1.20, -8, "#5eead4"),
                _motif("crystal_key", 0.28, 0.72, 0.72, 32, "#fcd34d"),
                _motif("pocket_watch", 0.76, 0.26, 0.55, 14, "#fde68a"),
            ),
            ("机械", "自由", "时间", "飞翔", "宿命", "精致"),
            ("上满发条就能飞往黎明吗", "心脏是齿轮，翅膀却向往风", "清脆的嘀嗒声是它学来的歌谣"),
        ),
        (
            "通天星梯",
            ("#0c0a2a", "#4338ca", "#fde047"),
            "starfall",
            (
                _motif("stairway_to_stars", 0.50, 0.54, 1.25, 0, "#fde047"),
                _motif("dream_door", 0.52, 0.22, 0.72, 0, "#f8fafc"),
                _motif("crescent_moon", 0.22, 0.30, 0.62, -12, "#fef08a"),
            ),
            ("追梦", "攀登", "希望", "奇迹", "未知", "旅途"),
            ("每走一步脚下就多亮起一颗微尘", "不知道门后是什么，却仍想拾级而上", "人间与银河的距离只差一阶勇气"),
        ),
        (
            "提灯古树",
            ("#14281d", "#1e463a", "#f59e0b"),
            "moonmist",
            (
                _motif("lantern_tree", 0.50, 0.56, 1.26, 0, "#fbbf24"),
                _motif("astral_fox", 0.28, 0.78, 0.66, 0, "#fdba74"),
                _motif("crescent_moon", 0.76, 0.22, 0.64, 15, "#fef3c7"),
            ),
            ("守护", "森林", "温暖", "古老", "陪伴", "微光"),
            ("枝头挂满的不是果实，是迷路者的心愿", "站在树下连夜风都变得温柔", "守了一百个秋天，只为等一次重逢"),
        ),
        (
            "水晶密匙",
            ("#1e1b4b", "#6d28d9", "#c4b5fd"),
            "violet_dream",
            (
                _motif("crystal_key", 0.50, 0.50, 1.25, -24, "#e0e7ff"),
                _motif("dream_door", 0.72, 0.64, 0.76, 4, "#c4b5fd"),
                _motif("star_compass", 0.26, 0.28, 0.54, 18, "#f5d0fe"),
            ),
            ("秘密", "开启", "宿命", "宝藏", "好奇", "守护"),
            ("有些门必须等到心静下来才会显现", "透明的齿痕只认得唯一的锁孔", "打开它之前，你先要决定放下什么"),
        ),
        # 9-16: Whimsy, Music & Time
        (
            "彗星橘猫",
            ("#17153b", "#4338ca", "#fb923c"),
            "starfall",
            (
                _motif("cat_on_comet", 0.52, 0.48, 1.24, -12, "#fb923c"),
                _motif("crescent_moon", 0.22, 0.26, 0.62, -16, "#fef08a"),
                _motif("tea_cup_galaxy", 0.74, 0.76, 0.56, 8, "#f8fafc"),
            ),
            ("顽皮", "自由", "旅途", "治愈", "星辰", "童话"),
            ("乘着拖尾的光去追一颗滚落的毛线球", "才不管轨道怎么算，舒服最重要", "路过窗台时留下一阵温暖的呼噜声"),
        ),
        (
            "八音星盒",
            ("#2e1065", "#7e22ce", "#fbcfe8"),
            "violet_dream",
            (
                _motif("music_box", 0.50, 0.56, 1.22, 0, "#fbcfe8"),
                _motif("clockwork_bird", 0.52, 0.28, 0.66, 8, "#fde68a"),
                _motif("crystal_rose", 0.24, 0.76, 0.52, -14, "#f472b6"),
            ),
            ("旋律", "回忆", "童话", "精致", "温柔", "思念"),
            ("一掀开盖子，童年就重新转了起来", "反复响起的同一段旋律从不让人厌倦", "把想念压进铜齿里，一圈一圈轻唱"),
        ),
        (
            "沙漏余晖",
            ("#291528", "#9a3412", "#fcd34d"),
            "golden_hour",
            (
                _motif("hourglass", 0.50, 0.52, 1.26, 0, "#fcd34d"),
                _motif("origami_crane", 0.74, 0.30, 0.62, -18, "#fed7aa"),
                _motif("crescent_moon", 0.24, 0.24, 0.56, 10, "#fef3c7"),
            ),
            ("时间", "流逝", "珍惜", "黄昏", "宿命", "倒影"),
            ("每一粒金沙坠落都是一次悄悄告别", "翻过来能重来一遍吗", "黄昏最动人的时刻永远只剩最后三分钟"),
        ),
        (
            "新月秋千",
            ("#0f172a", "#3730a3", "#fef08a"),
            "moonmist",
            (
                _motif("crescent_moon", 0.50, 0.44, 1.28, -8, "#fef08a"),
                _motif("astral_fox", 0.50, 0.62, 0.68, 0, "#fdba74"),
                _motif("lantern_tree", 0.20, 0.78, 0.52, 0, "#fde68a"),
            ),
            ("梦境", "童话", "温柔", "失眠", "月光", "自由"),
            ("双脚晃过云端的时候烦恼会自己掉下去", "给失眠者的午夜游乐场", "挂在弯钩上轻轻摇晃整晚的星尘"),
        ),
        (
            "星盘罗针",
            ("#0c192c", "#1e40af", "#f59e0b"),
            "aurora",
            (
                _motif("star_compass", 0.50, 0.50, 1.26, 12, "#fbbf24"),
                _motif("paper_boat", 0.26, 0.76, 0.60, -10, "#e0f2fe"),
                _motif("prism_tower", 0.76, 0.74, 0.58, 0, "#93c5fd"),
            ),
            ("指引", "冒险", "旅途", "未知", "选择", "勇气"),
            ("指针不指北方，只指向你最想去的地方", "十字路口上每一次犹豫都会偏转星轨", "带着它出发就不算真正迷路"),
        ),
        (
            "漂流星瓶",
            ("#042f2e", "#0e7490", "#a5f3fc"),
            "midnight_sea",
            (
                _motif("glass_bottle", 0.50, 0.54, 1.24, -18, "#a5f3fc"),
                _motif("spiral_shell", 0.74, 0.76, 0.62, 15, "#fde68a"),
                _motif("crescent_moon", 0.26, 0.24, 0.60, -10, "#fef9c3"),
            ),
            ("秘密", "漂泊", "思念", "深海", "愿望", "重逢"),
            ("塞紧软木塞，把心事交给不知名的洋流", "装进半勺星光和一句没说出口的话", "也许十年后会在另一片沙滩被拾起"),
        ),
        (
            "浮空绿洲",
            ("#0f2922", "#15803d", "#bbf7d0"),
            "dawn",
            (
                _motif("floating_island", 0.50, 0.56, 1.26, 0, "#86efac"),
                _motif("lantern_tree", 0.50, 0.34, 0.78, 0, "#fde047"),
                _motif("hot_air_balloon", 0.78, 0.26, 0.56, 6, "#fca5a5"),
            ),
            ("幻想", "避风港", "自由", "生机", "孤独", "治愈"),
            ("悬在半空的秘密花园不需要地图", "风从四面八方吹过，树叶却安静如初", "给疲惫灵魂预留的一小块世外桃源"),
        ),
        (
            "千纸星鹤",
            ("#1e1b4b", "#be185d", "#fbcfe8"),
            "golden_hour",
            (
                _motif("origami_crane", 0.50, 0.46, 1.24, -10, "#fdf2f8"),
                _motif("crescent_moon", 0.74, 0.24, 0.62, 16, "#fde68a"),
                _motif("book_wings", 0.26, 0.76, 0.58, -12, "#f9a8d4"),
            ),
            ("祈愿", "飞翔", "告别", "温柔", "希望", "信笺"),
            ("折到第九百九十九次时风真的来了", "轻飘飘的翅膀却背负着最沉重的祝福", "朝着日出方向飞去，把遗憾留在身后"),
        ),
        # 17-24: Rain, Timepieces, Portals & Towers
        (
            "星雨花伞",
            ("#0f172a", "#1d4ed8", "#f472b6"),
            "starfall",
            (
                _motif("umbrella_rain", 0.50, 0.52, 1.24, -8, "#f472b6"),
                _motif("cat_on_comet", 0.72, 0.74, 0.56, 0, "#fdba74"),
                _motif("crescent_moon", 0.24, 0.24, 0.58, -14, "#fef08a"),
            ),
            ("守护", "浪漫", "雨夜", "陪伴", "微光", "温柔"),
            ("挡得住倾盆流星，却挡不住心跳加速", "雨滴敲在伞面上像一首即兴钢琴曲", "把伞歪向你那边，半边肩膀淋湿也值得"),
        ),
        (
            "怀表逆时",
            ("#1c1917", "#78350f", "#fcd34d"),
            "eclipse",
            (
                _motif("pocket_watch", 0.50, 0.50, 1.26, 6, "#fcd34d"),
                _motif("shattered_mirror", 0.24, 0.28, 0.58, -18, "#e2e8f0"),
                _motif("clockwork_bird", 0.76, 0.74, 0.58, 12, "#fde68a"),
            ),
            ("时间", "宿命", "怀旧", "停驻", "秘密", "机械"),
            ("如果指针倒退三格，你会改写哪一幕", "链条扣在衣袋里，锁住一场迟到的约定", "滴答声停住的那秒，世界突然安静了"),
        ),
        (
            "梦境之门",
            ("#1e1b4b", "#5b21b6", "#f0abfc"),
            "violet_dream",
            (
                _motif("dream_door", 0.50, 0.54, 1.24, 0, "#f0abfc"),
                _motif("crystal_key", 0.24, 0.34, 0.62, -26, "#fde047"),
                _motif("stairway_to_stars", 0.76, 0.74, 0.56, 8, "#c4b5fd"),
            ),
            ("未知", "选择", "梦境", "奇迹", "边界", "冒险"),
            ("门缝里透出的光比白昼更令人着迷", "推开之前谁也无法保证还能原路返回", "站在一半清醒与一半沉睡的门槛上"),
        ),
        (
            "棱镜星塔",
            ("#0c0a3e", "#0284c7", "#38bdf8"),
            "aurora",
            (
                _motif("prism_tower", 0.50, 0.54, 1.26, 0, "#7dd3fc"),
                _motif("celestial_harp", 0.24, 0.72, 0.56, -12, "#fde68a"),
                _motif("crescent_moon", 0.76, 0.24, 0.60, 14, "#e0f2fe"),
            ),
            ("光影", "幻想", "高远", "秩序", "星辰", "孤独"),
            ("一束白光撞上去便散成七种心情", "玻璃筑成的高塔既透明又难以触碰", "在塔尖俯瞰整座城市的万家灯火"),
        ),
        (
            "星焰白狐",
            ("#1a1033", "#9d174d", "#fed7aa"),
            "aurora",
            (
                _motif("astral_fox", 0.50, 0.56, 1.24, 0, "#fed7aa"),
                _motif("crescent_moon", 0.74, 0.24, 0.66, 10, "#fef08a"),
                _motif("lantern_tree", 0.22, 0.42, 0.58, -6, "#fbbf24"),
            ),
            ("灵动", "守护", "秘密", "森林", "温暖", "童话"),
            ("尾尖扫过雪地便留下一串发光的足迹", "眨眼间消失在雾里，却总在回头时出现", "带着一点狡黠，也带着整片冬夜的暖意"),
        ),
        (
            "天穹竖琴",
            ("#172554", "#3b82f6", "#fef08a"),
            "aurora",
            (
                _motif("celestial_harp", 0.50, 0.52, 1.24, -4, "#fef08a"),
                _motif("origami_crane", 0.76, 0.28, 0.58, -16, "#e0f2fe"),
                _motif("floating_whale", 0.24, 0.76, 0.56, 10, "#93c5fd"),
            ),
            ("旋律", "优雅", "星辰", "治愈", "共鸣", "风声"),
            ("没有手指拨动，晚风自己就弹出了和弦", "每一根弦都连着一颗遥远恒星的脉搏", "听见它的时候，连暴风雨也会放慢脚步"),
        ),
        (
            "玻璃雪球",
            ("#0f172a", "#0369a1", "#e0f2fe"),
            "moonmist",
            (
                _motif("snow_globe", 0.50, 0.52, 1.26, 0, "#e0f2fe"),
                _motif("vintage_train", 0.50, 0.60, 0.52, 0, "#fde68a"),
                _motif("crescent_moon", 0.24, 0.22, 0.56, -12, "#fef9c3"),
            ),
            ("童话", "回忆", "冬日", "停驻", "孤独", "治愈"),
            ("轻轻摇晃一下，掌心里便落起永不融化的雪", "把最想留住的冬天封存进透明圆顶", "外面四季更迭，里面永远停在平安夜"),
        ),
        (
            "星鹿踏光",
            ("#09152b", "#0f766e", "#a7f3d0"),
            "aurora",
            (
                _motif("constellation_deer", 0.50, 0.54, 1.26, 0, "#a7f3d0"),
                _motif("crescent_moon", 0.24, 0.24, 0.64, -18, "#fef08a"),
                _motif("crystal_rose", 0.76, 0.78, 0.52, 10, "#6ee7b7"),
            ),
            ("奇迹", "森林", "指引", "纯净", "希望", "星辰"),
            ("鹿角枝桠间挂着整片银河的倒影", "只在最安静的午夜现身于雾霭深处", "跟着它的蹄印就能走出所有迷雾"),
        ),
        # 25-32: Journeys, Books, Flowers & Tea
        (
            "星轨列车",
            ("#111827", "#3730a3", "#fbbf24"),
            "starfall",
            (
                _motif("vintage_train", 0.50, 0.58, 1.24, -6, "#fbbf24"),
                _motif("stairway_to_stars", 0.22, 0.30, 0.58, 12, "#c7d2fe"),
                _motif("crescent_moon", 0.78, 0.24, 0.64, 10, "#fef08a"),
            ),
            ("旅途", "告别", "未知", "怀旧", "星河", "重逢"),
            ("车票没有终点站名，只有一串发光坐标", "汽笛拉响时，窗外掠过所有来不及道别的人", "穿过隧道以后，迎面就是另一段人生"),
        ),
        (
            "云海气球",
            ("#1e293b", "#c2410c", "#fde68a"),
            "golden_hour",
            (
                _motif("hot_air_balloon", 0.50, 0.44, 1.24, 4, "#fb923c"),
                _motif("floating_island", 0.26, 0.76, 0.62, 0, "#fdba74"),
                _motif("star_compass", 0.76, 0.72, 0.54, -14, "#fde68a"),
            ),
            ("冒险", "自由", "追梦", "浪漫", "旅途", "高远"),
            ("丢掉多余的沙袋才能越过地平线", "随着热风缓缓上升，世界缩成一幅绘本", "不用急着降落，云层之上刚好有夕阳"),
        ),
        (
            "羽翼诗集",
            ("#1e1b4b", "#4338ca", "#fef3c7"),
            "dawn",
            (
                _motif("book_wings", 0.50, 0.50, 1.26, -6, "#fef3c7"),
                _motif("origami_crane", 0.24, 0.26, 0.58, -14, "#e0e7ff"),
                _motif("hourglass", 0.76, 0.74, 0.56, 10, "#fde68a"),
            ),
            ("故事", "幻想", "飞翔", "智慧", "记忆", "自由"),
            ("翻到最后一页时，字句长出羽毛飞走了", "没去过的远方全藏在泛黄的纸缝里", "合上书本，现实却还留着墨水的余温"),
        ),
        (
            "琉璃星玫",
            ("#2b0b22", "#9f1239", "#fda4af"),
            "twilight",
            (
                _motif("crystal_rose", 0.50, 0.52, 1.24, 0, "#fda4af"),
                _motif("glass_bottle", 0.50, 0.54, 1.02, 0, "#ffe4e6"),
                _motif("pocket_watch", 0.24, 0.76, 0.52, -16, "#fde68a"),
            ),
            ("浪漫", "脆弱", "珍藏", "思念", "宿命", "光影"),
            ("罩在玻璃里不会枯萎，却也闻不到风", "带刺的温柔只向懂得凝视的人绽放", "一片花瓣落下就少了一分等待的余地"),
        ),
        (
            "茶盏银河",
            ("#172554", "#4f46e5", "#fde68a"),
            "nebula",
            (
                _motif("tea_cup_galaxy", 0.50, 0.56, 1.24, 0, "#fde68a"),
                _motif("crescent_moon", 0.74, 0.26, 0.60, 12, "#fef9c3"),
                _motif("cat_on_comet", 0.24, 0.30, 0.54, -10, "#fdba74"),
            ),
            ("日常", "奇迹", "宇宙", "温暖", "幻想", "治愈"),
            ("用银匙轻轻搅动，漩涡里浮出整座星系", "伟大与渺小有时只隔着一只瓷杯的边缘", "趁热喝下一口微甜的宇宙吧"),
        ),
        (
            "回声海螺",
            ("#082f49", "#0e7490", "#fed7aa"),
            "midnight_sea",
            (
                _motif("spiral_shell", 0.50, 0.54, 1.24, -8, "#fed7aa"),
                _motif("floating_whale", 0.74, 0.26, 0.58, -14, "#7dd3fc"),
                _motif("paper_boat", 0.24, 0.76, 0.56, 10, "#e0f2fe"),
            ),
            ("深海", "旋律", "回忆", "思念", "秘密", "共鸣"),
            ("贴近耳畔，千年前的潮声仍在循环播放", "明明远离海岸，却藏着一整片大海的呼吸", "对着螺旋小声许愿，回声会替你记住"),
        ),
        (
            "日蚀之瞳",
            ("#09090b", "#7c2d12", "#fb923c"),
            "eclipse",
            (
                _motif("crescent_moon", 0.50, 0.46, 1.20, 45, "#fb923c"),
                _motif("star_compass", 0.50, 0.46, 0.92, 0, "#fef08a"),
                _motif("shattered_mirror", 0.50, 0.80, 0.62, 0, "#fdba74"),
            ),
            ("宿命", "光影", "震撼", "秘密", "边界", "真相"),
            ("最耀眼的金环只在彻底黑暗时出现", "白昼闭上眼睛的三分钟里，星辰集体醒来", "光与影重叠的瞬间谁也无法移开视线"),
        ),
        (
            "雾港归舟",
            ("#0f172a", "#334155", "#fbbf24"),
            "moonmist",
            (
                _motif("paper_boat", 0.36, 0.70, 0.96, 4, "#f8fafc"),
                _motif("lighthouse", 0.74, 0.46, 0.98, 0, "#fbbf24"),
                _motif("umbrella_rain", 0.22, 0.34, 0.56, -12, "#94a3b8"),
            ),
            ("归途", "守望", "重逢", "漂泊", "雨夜", "温暖"),
            ("再漫长的航行也有靠岸熄灯的一刻", "雾气再浓，也认得港口那束熟悉的光", "风尘仆仆归来，只为听一句欢迎回家"),
        ),
        # 33-40: Symbolic Pairings & Surreal Stories
        (
            "镜中蝶梦",
            ("#1e1b4b", "#86198f", "#f5d0fe"),
            "violet_dream",
            (
                _motif("shattered_mirror", 0.44, 0.54, 1.12, -6, "#f5d0fe"),
                _motif("book_wings", 0.64, 0.36, 0.82, 14, "#fbcfe8"),
                _motif("hourglass", 0.24, 0.76, 0.52, -10, "#fde68a"),
            ),
            ("梦境", "倒影", "幻想", "真相", "时间", "自由"),
            ("分不清是我在凝望梦，还是梦在凝望我", "镜面内外各有一场醒不来的午后", "轻轻一触，水面便荡开两个世界"),
        ),
        (
            "时砂灯笼",
            ("#1c1917", "#b45309", "#fef08a"),
            "golden_hour",
            (
                _motif("hourglass", 0.38, 0.56, 1.05, -8, "#fde68a"),
                _motif("lantern_tree", 0.68, 0.48, 0.96, 0, "#fbbf24"),
                _motif("pocket_watch", 0.26, 0.26, 0.54, 16, "#fed7aa"),
            ),
            ("时间", "温暖", "守护", "怀旧", "微光", "珍惜"),
            ("把即将溜走的黄昏装进暖黄的灯罩", "岁月会老去，但亮过的光不会熄灭", "趁灯火还暖，多陪身旁的人坐一会儿"),
        ),
        (
            "云鲸渡桥",
            ("#0c1445", "#2563eb", "#bae6fd"),
            "dawn",
            (
                _motif("floating_whale", 0.48, 0.36, 1.12, 8, "#bae6fd"),
                _motif("stairway_to_stars", 0.52, 0.70, 0.94, -12, "#fef08a"),
                _motif("origami_crane", 0.78, 0.26, 0.54, -18, "#f8fafc"),
            ),
            ("奇迹", "旅途", "辽阔", "希望", "飞翔", "梦想"),
            ("沿着巨兽背脊的微光走向晨曦", "不可思议的相遇往往发生在半醒时分", "抬头看云的人总能遇见奇迹"),
        ),
        (
            "发条八音",
            ("#1f1638", "#6d28d9", "#fde047"),
            "twilight",
            (
                _motif("music_box", 0.44, 0.62, 1.08, 0, "#fde047"),
                _motif("clockwork_bird", 0.64, 0.34, 0.86, -12, "#c4b5fd"),
                _motif("crystal_key", 0.24, 0.32, 0.58, 22, "#fef08a"),
            ),
            ("旋律", "机械", "精致", "回忆", "秘密", "共鸣"),
            ("拧紧最后半圈，沉睡的歌喉便苏醒过来", "精准咬合的齿轮竟能奏出最柔软的叹息", "每个秘密都有一段专属的解锁旋律"),
        ),
        (
            "雨夜信笺",
            ("#0f172a", "#1e3a8a", "#93c5fd"),
            "midnight_sea",
            (
                _motif("umbrella_rain", 0.42, 0.48, 1.08, -10, "#93c5fd"),
                _motif("glass_bottle", 0.68, 0.70, 0.82, 14, "#bfdbfe"),
                _motif("book_wings", 0.72, 0.28, 0.56, -12, "#f8fafc"),
            ),
            ("雨夜", "思念", "信笺", "孤独", "温柔", "回忆"),
            ("字迹被潮气晕开，却比晴天更真诚", "整座城市都在下雨，只有信封里是干爽的", "写给明天的自己，也写给远方的旧友"),
        ),
        (
            "雪国列车",
            ("#0c192c", "#0284c7", "#f1f5f9"),
            "moonmist",
            (
                _motif("vintage_train", 0.48, 0.64, 1.12, 0, "#f1f5f9"),
                _motif("snow_globe", 0.72, 0.32, 0.76, 0, "#bae6fd"),
                _motif("constellation_deer", 0.24, 0.36, 0.62, 0, "#e0f2fe"),
            ),
            ("冬日", "旅途", "童话", "纯净", "告别", "治愈"),
            ("铁轨穿过茫茫白雪，车窗里却暖如壁炉", "每一片掠过的雪花都在为远行送别", "开往北境尽头的夜车从不晚点"),
        ),
        (
            "狐火迷门",
            ("#240b36", "#c31432", "#fde68a"),
            "eclipse",
            (
                _motif("astral_fox", 0.36, 0.66, 0.96, 0, "#fde68a"),
                _motif("dream_door", 0.66, 0.48, 1.02, 0, "#fda4af"),
                _motif("lantern_tree", 0.24, 0.28, 0.56, -8, "#fb923c"),
            ),
            ("秘密", "未知", "灵动", "选择", "冒险", "奇幻"),
            ("领路的生灵从不开口，只回眸一笑", "踏进门扉的代价是忘掉一个旧烦恼", "神秘与诱惑总在夜色最深处并行"),
        ),
        (
            "竖琴玫瑰",
            ("#2e1065", "#be185d", "#fde68a"),
            "golden_hour",
            (
                _motif("celestial_harp", 0.44, 0.52, 1.10, -6, "#fde68a"),
                _motif("crystal_rose", 0.68, 0.62, 0.84, 14, "#f472b6"),
                _motif("crescent_moon", 0.74, 0.24, 0.56, 12, "#fef3c7"),
            ),
            ("浪漫", "旋律", "优雅", "思念", "共鸣", "温柔"),
            ("每拨动一根弦，就有一片花瓣微微发亮", "献给不敢当面说出口的笨拙心意", "美得像一首只敢在黄昏轻哼的情诗"),
        ),
        # 41-48: Cosmic Philosophy & Wonder
        (
            "彗猫茶会",
            ("#17153b", "#6d28d9", "#fdba74"),
            "nebula",
            (
                _motif("tea_cup_galaxy", 0.52, 0.64, 1.10, 0, "#e0e7ff"),
                _motif("cat_on_comet", 0.38, 0.34, 0.88, -10, "#fdba74"),
                _motif("pocket_watch", 0.78, 0.32, 0.54, 18, "#fde68a"),
            ),
            ("顽皮", "童话", "日常", "幻想", "时间", "欢乐"),
            ("午夜三点的下午茶永远欢迎不守时的客人", "别问现在几点，杯子里的星云刚刚泡开", "一场由猫咪主持的荒诞星际派对"),
        ),
        (
            "浮岛灯塔",
            ("#0c1445", "#0f766e", "#fde047"),
            "dawn",
            (
                _motif("floating_island", 0.50, 0.74, 1.14, 0, "#5eead4"),
                _motif("lighthouse", 0.50, 0.42, 1.02, 0, "#fde047"),
                _motif("hot_air_balloon", 0.22, 0.32, 0.56, -8, "#fca5a5"),
            ),
            ("守望", "高远", "避风港", "指引", "希望", "冒险"),
            ("离开地面以后，光柱能照亮整片云海", "给所有不愿落地的梦想留一块停机坪", "高处的风很冷，但视野干净得像清晨"),
        ),
        (
            "星螺星图",
            ("#090d24", "#1e3a8a", "#fcd34d"),
            "starfall",
            (
                _motif("spiral_shell", 0.44, 0.56, 1.12, -12, "#fcd34d"),
                _motif("star_compass", 0.68, 0.36, 0.84, 16, "#93c5fd"),
                _motif("paper_boat", 0.26, 0.78, 0.54, -8, "#e0f2fe"),
            ),
            ("宇宙", "秩序", "航行", "深海", "秘密", "探索"),
            ("贝壳的螺旋与银河的旋臂遵循同一句咒语", "最小的花纹里藏着最宏大的航海图", "顺着纹路往里走，便听见星辰的潮汐"),
        ),
        (
            "鹿影棱塔",
            ("#0f172a", "#155e75", "#67e8f9"),
            "aurora",
            (
                _motif("constellation_deer", 0.38, 0.64, 1.02, 0, "#a5f3fc"),
                _motif("prism_tower", 0.68, 0.48, 1.04, 0, "#7dd3fc"),
                _motif("snow_globe", 0.24, 0.28, 0.54, 0, "#e0f2fe"),
            ),
            ("纯净", "光影", "高远", "奇迹", "冬日", "守望"),
            ("极光穿过冰塔时，连呼吸都结成碎钻", "高贵而沉默的身影守望着极北之境", "越是清冷的地方，光越显得澄澈"),
        ),
        (
            "纸鹤追气球",
            ("#1e293b", "#db2777", "#fde68a"),
            "dawn",
            (
                _motif("hot_air_balloon", 0.62, 0.38, 1.06, 6, "#f472b6"),
                _motif("origami_crane", 0.30, 0.58, 0.90, -16, "#fef3c7"),
                _motif("book_wings", 0.72, 0.76, 0.56, 10, "#fbcfe8"),
            ),
            ("追梦", "自由", "飞翔", "希望", "童话", "勇气"),
            ("再小的纸翅膀也敢和庞大的气球赛跑", "借着同一阵晨风向着蓝天最深处出发", "别怕飞得慢，只要方向一直向上"),
        ),
        (
            "密匙怀表",
            ("#1c1917", "#581c87", "#fbbf24"),
            "eclipse",
            (
                _motif("pocket_watch", 0.44, 0.52, 1.12, -8, "#fbbf24"),
                _motif("crystal_key", 0.68, 0.56, 0.94, 28, "#e9d5ff"),
                _motif("hourglass", 0.26, 0.28, 0.54, -12, "#fde68a"),
            ),
            ("时间", "秘密", "开启", "宿命", "宝藏", "珍藏"),
            ("唯有钥匙与刻痕同时对准，昨日才会重现", "把一段舍不得忘的时光锁进表盖", "掌控时间的人，往往最害怕指针走完"),
        ),
        (
            "鲸歌八音",
            ("#042f2e", "#1d4ed8", "#c4b5fd"),
            "nebula",
            (
                _motif("floating_whale", 0.50, 0.34, 1.10, -8, "#93c5fd"),
                _motif("music_box", 0.50, 0.70, 0.96, 0, "#e9d5ff"),
                _motif("spiral_shell", 0.24, 0.76, 0.52, 14, "#a5f3fc"),
            ),
            ("深海", "旋律", "孤独", "治愈", "共鸣", "辽阔"),
            ("五十二赫兹的歌声终于被星辰听见", "把浩瀚深海的低吟装进巴掌大的木盒", "即使孤身一人，也要把歌认真唱完"),
        ),
        (
            "碎镜星梯",
            ("#0f172a", "#4c1d95", "#f8fafc"),
            "starfall",
            (
                _motif("stairway_to_stars", 0.42, 0.56, 1.12, -6, "#e2e8f0"),
                _motif("shattered_mirror", 0.68, 0.38, 0.92, 12, "#c4b5fd"),
                _motif("dream_door", 0.26, 0.26, 0.56, -8, "#fde68a"),
            ),
            ("倒影", "攀登", "分裂", "未知", "选择", "真相"),
            ("越往上走，脚下折射出的过去就越清晰", "穿过满地碎镜才能看清真正的星图", "向上和向内有时其实是同一条路"),
        ),
        # 49-56: Emotional Resonance & Poetic Moods
        (
            "雨伞玫瑰",
            ("#1f102e", "#9f1239", "#fbcfe8"),
            "twilight",
            (
                _motif("umbrella_rain", 0.50, 0.42, 1.12, -6, "#fda4af"),
                _motif("crystal_rose", 0.50, 0.72, 0.88, 6, "#f43f5e"),
                _motif("glass_bottle", 0.78, 0.74, 0.52, -14, "#e2e8f0"),
            ),
            ("守护", "浪漫", "雨夜", "脆弱", "温柔", "珍藏"),
            ("暴雨来临时，先替一朵花撑起屋檐", "水珠滑过花瓣，像极了欲言又止的眼神", "细心呵护的东西总在无声处发光"),
        ),
        (
            "雪球灯树",
            ("#0f2922", "#1e3a8a", "#fef08a"),
            "moonmist",
            (
                _motif("snow_globe", 0.50, 0.52, 1.20, 0, "#bae6fd"),
                _motif("lantern_tree", 0.50, 0.54, 0.72, 0, "#fde047"),
                _motif("astral_fox", 0.26, 0.78, 0.54, 0, "#fdba74"),
            ),
            ("冬日", "温暖", "陪伴", "避风港", "童话", "治愈"),
            ("外面大雪纷飞，玻璃罩里却一直亮着暖灯", "只要心里还有一盏小灯，冬天就不算太长", "捧在手心里的微型圣诞奇迹"),
        ),
        (
            "星舟诗翼",
            ("#0c1445", "#3730a3", "#fef3c7"),
            "dawn",
            (
                _motif("paper_boat", 0.44, 0.66, 1.06, -8, "#fef3c7"),
                _motif("book_wings", 0.62, 0.36, 0.94, 10, "#e0e7ff"),
                _motif("star_compass", 0.24, 0.30, 0.54, -14, "#fde047"),
            ),
            ("航行", "故事", "梦想", "童年", "自由", "旅途"),
            ("用旧课本折成小船，字里行间都是浪花", "故事载着我们去到双脚尚未抵达的海岸", "风翻动书页，顺便推了小船一把"),
        ),
        (
            "发条火车",
            ("#1c1917", "#7c2d12", "#fcd34d"),
            "golden_hour",
            (
                _motif("vintage_train", 0.50, 0.60, 1.14, 0, "#fcd34d"),
                _motif("clockwork_bird", 0.72, 0.30, 0.78, -14, "#fed7aa"),
                _motif("hourglass", 0.24, 0.32, 0.56, 8, "#fde68a"),
            ),
            ("怀旧", "机械", "旅途", "时间", "告别", "精致"),
            ("沿着金色的轨道驶进夕阳最后一寸余晖", "铁皮蒸汽声里全是旧日夏天的味道", "准点发车，却永远不催促窗边的发呆"),
        ),
        (
            "星瓶鹿鸣",
            ("#042f2e", "#115e59", "#a7f3d0"),
            "aurora",
            (
                _motif("glass_bottle", 0.44, 0.56, 1.12, -10, "#99f6e4"),
                _motif("constellation_deer", 0.66, 0.46, 0.88, 0, "#d1fae5"),
                _motif("crescent_moon", 0.24, 0.24, 0.58, -16, "#fef08a"),
            ),
            ("纯净", "森林", "愿望", "秘密", "守护", "奇迹"),
            ("收集清晨第一滴露水与林间一声遥远回响", "透明的瓶子里栖息着一整片幽绿星林", "把最轻的秘密托付给森林的守望者"),
        ),
        (
            "塔顶竖琴",
            ("#172554", "#4338ca", "#f5d0fe"),
            "violet_dream",
            (
                _motif("prism_tower", 0.36, 0.58, 1.06, 0, "#93c5fd"),
                _motif("celestial_harp", 0.68, 0.44, 0.96, 8, "#fde68a"),
                _motif("cat_on_comet", 0.76, 0.22, 0.52, -12, "#fdba74"),
            ),
            ("高远", "旋律", "幻想", "孤独", "光影", "共鸣"),
            ("站在云层最高的阳台为流星即兴伴奏", "琴声顺着棱镜折射成看得见的彩虹", "孤单久了，连风都会坐下来听你演奏"),
        ),
        (
            "茶盏梦门",
            ("#1e1b4b", "#5b21b6", "#fde68a"),
            "nebula",
            (
                _motif("tea_cup_galaxy", 0.38, 0.64, 1.02, 0, "#fde68a"),
                _motif("dream_door", 0.68, 0.46, 1.00, 0, "#c4b5fd"),
                _motif("crystal_key", 0.26, 0.30, 0.56, -20, "#f5d0fe"),
            ),
            ("日常", "梦境", "未知", "幻想", "温暖", "开启"),
            ("茶香袅袅升起，在墙面上画出一道隐形门", "平凡午后的一瞬失神，灵魂已远游千里", "入口微苦回甘，门后全是未曾见过的风景"),
        ),
        (
            "气球浮岛",
            ("#0f2922", "#0369a1", "#fde047"),
            "golden_hour",
            (
                _motif("floating_island", 0.48, 0.68, 1.14, 0, "#86efac"),
                _motif("hot_air_balloon", 0.54, 0.30, 0.94, -6, "#fb923c"),
                _motif("spiral_shell", 0.24, 0.78, 0.52, 16, "#fed7aa"),
            ),
            ("冒险", "避风港", "自由", "生机", "追梦", "童话"),
            ("用一只热气球把整座小岛拴在晚霞旁边", "带着家一起流浪，走到哪里都不怕黑", "云朵是草地，风向就是今天的行程表"),
        ),
        # 57-64: Grand Finale Starlight Observatory Archetypes
        (
            "月下狐猫",
            ("#0f172a", "#4c1d95", "#fdba74"),
            "moonmist",
            (
                _motif("astral_fox", 0.36, 0.62, 0.96, 0, "#fdba74"),
                _motif("cat_on_comet", 0.68, 0.52, 0.90, -8, "#fb923c"),
                _motif("crescent_moon", 0.50, 0.22, 0.72, 6, "#fef08a"),
            ),
            ("陪伴", "顽皮", "灵动", "月光", "温暖", "重逢"),
            ("屋檐上的两位夜行侠不约而同抬头看月", "不必说同一种语言，也能分享同一片屋顶", "并肩坐着看星星，连沉默都很舒服"),
        ),
        (
            "海螺灯塔",
            ("#082f49", "#1d4ed8", "#fde68a"),
            "midnight_sea",
            (
                _motif("lighthouse", 0.38, 0.50, 1.12, 0, "#fde68a"),
                _motif("spiral_shell", 0.68, 0.68, 0.92, 12, "#fed7aa"),
                _motif("floating_whale", 0.72, 0.26, 0.56, -10, "#93c5fd"),
            ),
            ("深海", "守望", "归途", "共鸣", "指引", "思念"),
            ("一半是照亮远方的光，一半是留住潮声的壳", "灯火回答夜色，海螺回答思念", "无论漂得多远，耳边总有故乡的浪"),
        ),
        (
            "星梯怀表",
            ("#0c0a2a", "#78350f", "#fcd34d"),
            "starfall",
            (
                _motif("stairway_to_stars", 0.44, 0.54, 1.14, 0, "#fcd34d"),
                _motif("pocket_watch", 0.70, 0.34, 0.84, 14, "#fde68a"),
                _motif("origami_crane", 0.24, 0.28, 0.54, -14, "#fef3c7"),
            ),
            ("攀登", "时间", "追梦", "珍惜", "宿命", "希望"),
            ("和时间赛跑的人，连台阶都在脚下发光", "趁指针还没指向零点，再往上迈出一小步", "每一分钟的坚持都在悄悄拉近星辰"),
        ),
        (
            "镜湖鹤影",
            ("#172554", "#0e7490", "#f8fafc"),
            "dawn",
            (
                _motif("origami_crane", 0.50, 0.36, 1.08, -8, "#f8fafc"),
                _motif("shattered_mirror", 0.50, 0.72, 0.94, 0, "#bae6fd"),
                _motif("crescent_moon", 0.78, 0.24, 0.56, 14, "#fef9c3"),
            ),
            ("倒影", "飞翔", "纯净", "告别", "光影", "平静"),
            ("掠过水面的一瞬，天空与湖底交换了呼吸", "展翅时惊碎了倒影，却也惊醒了黎明", "轻轻来过，只留下一圈温柔的涟漪"),
        ),
        (
            "玫瑰星盘",
            ("#2b0b22", "#6d28d9", "#fda4af"),
            "nebula",
            (
                _motif("star_compass", 0.50, 0.52, 1.18, 0, "#fde68a"),
                _motif("crystal_rose", 0.50, 0.52, 0.78, -10, "#fb7185"),
                _motif("clockwork_bird", 0.76, 0.26, 0.54, 12, "#f5d0fe"),
            ),
            ("浪漫", "指引", "宿命", "选择", "勇气", "珍藏"),
            ("心之所向，比一切精密刻度都更准确", "在理性的星图正中央开出一朵偏心的花", "就算偏离航线，也是奔向热爱"),
        ),
        (
            "书翼雪境",
            ("#0f172a", "#1e40af", "#e0f2fe"),
            "moonmist",
            (
                _motif("book_wings", 0.46, 0.44, 1.10, -10, "#e0f2fe"),
                _motif("snow_globe", 0.66, 0.68, 0.86, 0, "#bae6fd"),
                _motif("umbrella_rain", 0.24, 0.74, 0.54, -12, "#93c5fd"),
            ),
            ("故事", "冬日", "回忆", "纯净", "治愈", "幻想"),
            ("下雪天最适合躲进一页永不完结的童话", "纸页翻动像雪落进森林一样寂静", "把滚烫的故事夹在冰凉的冬夜里"),
        ),
        (
            "列车鲸海",
            ("#090d24", "#312e81", "#67e8f9"),
            "nebula",
            (
                _motif("vintage_train", 0.48, 0.64, 1.12, -4, "#fde68a"),
                _motif("floating_whale", 0.54, 0.30, 0.98, 6, "#67e8f9"),
                _motif("lantern_tree", 0.20, 0.74, 0.54, 0, "#fbbf24"),
            ),
            ("旅途", "辽阔", "奇迹", "自由", "星河", "梦境"),
            ("海上铁轨的下一站，巨鲸正与车厢并行", "把窗帘拉开吧，今夜的风景绝无仅有", "所有勇敢出发的人终会抵达星辰之海"),
        ),
        (
            "星穹观测站",
            ("#0c0a2a", "#1e3a8a", "#fbbf24"),
            "starfall",
            (
                _motif("prism_tower", 0.50, 0.54, 1.16, 0, "#fde68a"),
                _motif("crescent_moon", 0.24, 0.24, 0.68, -14, "#fef08a"),
                _motif("star_compass", 0.76, 0.28, 0.64, 12, "#93c5fd"),
                _motif("hourglass", 0.76, 0.76, 0.52, -8, "#fbbf24"),
            ),
            ("星辰", "守望", "宇宙", "智慧", "奇迹", "重逢"),
            ("在群星交汇的穹顶下记录人间所有温柔", "每一次仰望都是宇宙在向我们回望", "故事尚未完结，下一颗流星正在路上"),
        ),
    ]

    deck: list[DixitCardSpec] = []
    for idx, (title, palette, mood, motifs, tags, clues) in enumerate(specs, start=1):
        deck.append(
            DixitCardSpec(
                id=f"dixit_{idx:02d}",
                title=title,
                palette=palette,
                sky_mood=mood,
                motifs=motifs,
                tags=tags,
                poetic_clues=clues,
            )
        )
    return tuple(deck)


DIXIT_DECK: tuple[DixitCardSpec, ...] = _build_dixit_deck()
DIXIT_CARDS_BY_ID: dict[str, DixitCardSpec] = {c.id: c for c in DIXIT_DECK}

# Semantic concept clusters for smart 0-token AI clue <-> card matching
_CONCEPT_CLUSTERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("月星光夜银穹流星", ("星辰", "星河", "月光", "微光", "光影", "宇宙")),
    ("船海浪潮岸鲸鱼航漂", ("航行", "深海", "漂泊", "归途", "辽阔")),
    ("时沙表针秒钟旧年岁", ("时间", "流逝", "怀旧", "停驻", "珍惜", "回忆")),
    ("梦镜门雾睡醒幻真裂", ("梦境", "倒影", "幻想", "真相", "未知", "分裂")),
    ("鸟鹤翼飞风天空云气球", ("飞翔", "自由", "高远", "追梦", "冒险")),
    ("花玫灯暖树林狐鹿雪冬", ("浪漫", "温暖", "森林", "守护", "冬日", "治愈", "纯净")),
    ("歌琴曲声响唱音韵听", ("旋律", "共鸣", "优雅", "精致", "回忆")),
    ("信书字页诗纸密匙锁盒", ("秘密", "信笺", "故事", "开启", "珍藏", "思念")),
    ("车轨站走别离回重逢家", ("旅途", "告别", "重逢", "守望", "归途", "陪伴")),
    ("猫顽派对茶糖童话游乐", ("童话", "顽皮", "日常", "温暖", "治愈", "童年")),
)


def score_clue_card_affinity(card: DixitCardSpec, clue: str) -> float:
    """0-token semantic affinity between a Chinese clue and a Starlight Art Card."""
    clean = _sanitize_text(clue, max_len=MAX_CLUE_CHARS)
    if not clean:
        return 0.0

    score = 0.0
    # 1. Direct tag matches
    for tag in card.tags:
        if tag in clean:
            score += 3.2
        elif any(ch in clean for ch in tag):
            score += 0.55

    # 2. Card title character overlap (capped so literal titles don't overflow)
    title_hits = sum(1 for ch in card.title if ch in clean)
    score += min(title_hits, 3) * 1.4

    # 3. Poetic clue bigram / character similarity (captures subtle thematic nuance)
    clue_chars = {ch for ch in clean if "\u4e00" <= ch <= "\u9fff"}
    clue_bigrams = {
        clean[i : i + 2]
        for i in range(len(clean) - 1)
        if all("\u4e00" <= c <= "\u9fff" for c in clean[i : i + 2])
    }
    best_poetic = 0.0
    for hint in card.poetic_clues:
        if clean == hint:
            best_poetic = max(best_poetic, 5.0)
            continue
        hint_chars = {ch for ch in hint if "\u4e00" <= ch <= "\u9fff"}
        hint_bigrams = {
            hint[i : i + 2]
            for i in range(len(hint) - 1)
            if all("\u4e00" <= c <= "\u9fff" for c in hint[i : i + 2])
        }
        overlap_c = len(clue_chars & hint_chars)
        overlap_b = len(clue_bigrams & hint_bigrams)
        best_poetic = max(best_poetic, overlap_c * 0.45 + overlap_b * 1.35)
    score += best_poetic

    # 4. Concept cluster overlap (lets free-text human clues match symbolic tags!)
    tag_set = set(card.tags)
    for trigger_chars, cluster_tags in _CONCEPT_CLUSTERS:
        char_hits = sum(1 for ch in trigger_chars if ch in clean)
        if char_hits > 0:
            tag_hits = len(tag_set & set(cluster_tags))
            if tag_hits > 0:
                score += min(char_hits, 3) * tag_hits * 0.65

    return round(score, 4)


# ======================================================================
# Player Model & Parsing
# ======================================================================


@dataclass(slots=True)
class DixitPlayer:
    id: str
    name: str
    is_ai: bool
    seat: int
    persona: str = ""
    score: int = 0
    hand: list[str] = field(default_factory=list)


def _parse_players(players: Sequence[Mapping[str, Any]]) -> list[DixitPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")  # noqa: TRY004
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星穹画语需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")

    parsed: list[DixitPlayer] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家数据格式无效")  # noqa: TRY004

        is_ai = bool(raw.get("is_ai", False))
        explicit_id = str(
            raw.get("id") or raw.get("player_id") or raw.get("seat_id") or ""
        ).strip()
        if explicit_id:
            pid = explicit_id
        else:
            visitor_num = raw.get("visitor_number")
            if not is_ai and is_strict_int(visitor_num):
                pid = f"h_{int(visitor_num)}"
            else:
                pid = f"ai_{idx + 1}" if is_ai else f"p_{idx + 1}"

        if pid in seen_ids:
            raise ValueError(f"玩家 ID 重复：{pid}")
        seen_ids.add(pid)

        raw_seat = raw.get("seat")
        seat_idx = int(raw_seat) if is_strict_int(raw_seat) else idx
        name = _sanitize_text(raw.get("name") or pid, max_len=24) or pid
        persona = _sanitize_text(raw.get("persona") or "", max_len=40)
        parsed.append(
            DixitPlayer(
                id=pid,
                name=name,
                is_ai=is_ai,
                seat=seat_idx,
                persona=persona,
            )
        )
    return parsed


# ======================================================================
# StarlightDixitGame (V20 Multi Contract)
# ======================================================================


class StarlightDixitGame:
    """Server-authoritative 3-6 player *Starlight Dixit* (星穹画语) engine.

    Official Dixit scoring rules:
    - If ALL or NONE of the non-storytellers guess the Storyteller's card:
      Storyteller scores ``0``, every non-storyteller scores ``+2`` base points.
    - Otherwise (at least one, not all guess right):
      Storyteller scores ``+3``, every correct voter scores ``+3``, wrong voters ``0``.
    - In ALL cases, every non-storyteller receives ``+1`` bonus point for each vote
      their decoy card lured from other players.

    Strict privacy invariants:
    - Other players' hand card IDs are NEVER exposed in ``to_dict(viewer_id)``.
    - During ``"decoy_pick"``, submitted cards are completely hidden from other players.
    - During ``"voting"``, table cards are shuffled anonymously with ``owner_id=None``,
      ``owner_name=None``, ``is_storyteller_card=None``, and ``voters=None``; only
      ``is_mine`` is True for the viewer's own submitted card so self-voting is blocked
      without leaking any other card's owner.
    """

    GAME_TYPE: str = "starlight_dixit"
    GAME_KIND: str = "multi"
    TITLE_ZH: str = "星穹画语"
    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_PLAYERS: int = DEFAULT_PLAYERS
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        difficulty: str = "normal",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.difficulty: str = normalize_difficulty(difficulty)
        self.mode: str = str(kwargs.get("mode") or "multi").strip() or "multi"
        self._rng: random.Random = random.Random(seed)

        target_raw = kwargs.get("target_score", DEFAULT_TARGET_SCORE)
        if not is_strict_int(target_raw) or not (
            MIN_TARGET_SCORE <= int(target_raw) <= MAX_TARGET_SCORE
        ):
            raise ValueError(
                f"target_score 必须在 {MIN_TARGET_SCORE} 到 {MAX_TARGET_SCORE} 之间"
            )
        self.target_score: int = int(target_raw)

        rounds_raw = kwargs.get("max_rounds", DEFAULT_MAX_ROUNDS)
        if not is_strict_int(rounds_raw) or not (
            MIN_MAX_ROUNDS <= int(rounds_raw) <= MAX_MAX_ROUNDS
        ):
            raise ValueError(
                f"max_rounds 必须在 {MIN_MAX_ROUNDS} 到 {MAX_MAX_ROUNDS} 之间"
            )
        self.max_rounds: int = int(rounds_raw)

        self._players: list[DixitPlayer] = _parse_players(players)
        self._player_map: dict[str, DixitPlayer] = {p.id: p for p in self._players}

        # Build deck (optional deterministic front-of-deck card_ids for testing)
        custom_deck = kwargs.get("deck_ids")
        if custom_deck is not None:
            front: list[str] = []
            seen_c: set[str] = set()
            for cid in custom_deck:
                key = str(cid).strip()
                if key not in DIXIT_CARDS_BY_ID:
                    raise ValueError(f"未知的星穹卡牌编号：{cid}")
                if key in seen_c:
                    raise ValueError(f"卡牌编号重复：{cid}")
                seen_c.add(key)
                front.append(key)
            rest = [c.id for c in DIXIT_DECK if c.id not in seen_c]
            self._rng.shuffle(rest)
            self._draw_pile: list[str] = front + rest
        else:
            self._draw_pile = [c.id for c in DIXIT_DECK]
            self._rng.shuffle(self._draw_pile)
        self._discard_pile: list[str] = []

        # Deal 6 cards to each player
        for p in self._players:
            p.hand = [self._draw_one_card() for _ in range(HAND_SIZE)]

        st_idx_raw = kwargs.get("storyteller_index", 0)
        if not is_strict_int(st_idx_raw):
            raise ValueError("storyteller_index 必须是整数")
        self._storyteller_index: int = int(st_idx_raw) % len(self._players)

        self.round: int = 1
        self.phase: DixitPhase = "storyteller_pick"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.events: list[dict[str, Any]] = []
        self._seq: int = 0

        # Current round mutable state
        self._current_clue: str = ""
        self._storyteller_card_id: str | None = None
        self._submissions: dict[str, str] = {}  # player_id -> card_id
        self._card_owner: dict[str, str] = {}  # card_id -> player_id
        self._table_card_ids: list[str] = []  # shuffled card_ids on table
        self._votes: dict[str, str] = {}  # voter_id -> card_id
        self._last_round_summary: dict[str, Any] | None = None
        self._round_history: list[dict[str, Any]] = []
        self._used_clues: set[str] = set()

        st = self._storyteller()
        self.status_text: str = (
            f"第 1/{self.max_rounds} 轮星穹画语开启（目标 {self.target_score} 分）！"
            f"请讲述者 {st.name} 挑选一张星象牌并写下一句诗意线索。"
        )
        self._push_event(
            kind="round_start",
            text=self.status_text,
            round=self.round,
            storyteller_id=st.id,
        )

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _draw_one_card(self) -> str:
        if not self._draw_pile:
            if not self._discard_pile:
                # Safety fallback: should never happen with 64 cards & <=6 players
                in_hands = {cid for p in self._players for cid in p.hand}
                in_table = set(self._card_owner.keys())
                pool = [c.id for c in DIXIT_DECK if c.id not in in_hands and c.id not in in_table]
                self._draw_pile = pool
                self._rng.shuffle(self._draw_pile)
            else:
                self._draw_pile = list(self._discard_pile)
                self._discard_pile.clear()
                self._rng.shuffle(self._draw_pile)
        return self._draw_pile.pop(0)

    def _push_event(self, *, kind: str, text: str, **extra: Any) -> dict[str, Any]:
        self._seq += 1
        ev: dict[str, Any] = {
            "seq": self._seq,
            "round": self.round,
            "phase": self.phase,
            "kind": kind,
            "text": text,
            **extra,
        }
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]
        return dict(ev)

    def _get_player(self, pid: str) -> DixitPlayer:
        key = str(pid or "").strip()
        player = self._player_map.get(key)
        if player is None:
            raise ValueError(f"未知的玩家：{pid}")
        return player

    def _storyteller(self) -> DixitPlayer:
        return self._players[self._storyteller_index]

    def _non_storytellers(self) -> list[DixitPlayer]:
        st_id = self._storyteller().id
        return [p for p in self._players if p.id != st_id]

    # ------------------------------------------------------------------
    # Mandatory V20 Multi Contract Methods
    # ------------------------------------------------------------------

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        if self.phase == "storyteller_pick":
            return self._storyteller().id
        if self.phase == "decoy_pick":
            pending = [p for p in self._non_storytellers() if p.id not in self._submissions]
            human = next((p for p in pending if not p.is_ai), None)
            if human is not None:
                return human.id
            return pending[0].id if pending else None
        if self.phase == "voting":
            pending = [p for p in self._non_storytellers() if p.id not in self._votes]
            human = next((p for p in pending if not p.is_ai), None)
            if human is not None:
                return human.id
            return pending[0].id if pending else None
        if self.phase == "round_result":
            human = next((p for p in self._players if not p.is_ai), None)
            if human is not None:
                return human.id
            return self._players[0].id
        return None

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        if self.phase == "storyteller_pick":
            st = self._storyteller()
            return [st.id] if st.is_ai else []
        if self.phase == "decoy_pick":
            return [
                p.id
                for p in self._non_storytellers()
                if p.is_ai and p.id not in self._submissions
            ]
        if self.phase == "voting":
            return [
                p.id
                for p in self._non_storytellers()
                if p.is_ai and p.id not in self._votes
            ]
        if self.phase == "round_result":
            # Auto-advance only when all players are AI so humans can read the round reveal!
            if all(p.is_ai for p in self._players):
                return [self._players[0].id]
            return []
        return []

    def takeover_player_as_ai(self, player_id: str) -> bool:
        key = str(player_id or "").strip()
        player = self._player_map.get(key)
        if player is None:
            return False
        if not player.is_ai:
            player.is_ai = True
            self._push_event(
                kind="ai_takeover",
                text=f"{player.name} 已由星灵 AI 接管继续星穹画语。",
                player_id=player.id,
            )
        return True

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("本局星穹画语已经结束")
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004

        player = self._get_player(actor_id)
        action = str(payload.get("action") or "").strip().lower()

        if action == "submit_story":
            return self._action_submit_story(player, payload)
        if action == "submit_decoy":
            return self._action_submit_decoy(player, payload)
        if action == "vote_card":
            return self._action_vote_card(player, payload)
        if action == "next_round":
            return self._action_next_round(player)

        raise ValueError(f"不支持的操作类型：{action}")

    def _action_submit_story(
        self, player: DixitPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "storyteller_pick":
            raise ValueError("当前不在讲述者出牌给线索阶段")
        st = self._storyteller()
        if player.id != st.id:
            raise ValueError(f"本轮讲述者是 {st.name}，请等待讲述者给出线索")

        card_id = str(payload.get("card_id") or "").strip()
        if not card_id or card_id not in player.hand:
            raise ValueError("所选星象牌不在你的手牌中")

        raw_clue = str(payload.get("clue") or "")
        clue = _CTRL_RE.sub("", raw_clue)
        clue = " ".join(clue.replace("\r", " ").replace("\n", " ").replace("\t", " ").split())
        if not clue:
            raise ValueError("线索不能为空，请写下一句诗意提示")
        if len(clue) > MAX_CLUE_CHARS:
            raise ValueError(f"线索长度不能超过 {MAX_CLUE_CHARS} 个字")

        player.hand.remove(card_id)
        self._storyteller_card_id = card_id
        self._current_clue = clue
        self._used_clues.add(clue)
        self._submissions[player.id] = card_id
        self._card_owner[card_id] = player.id
        self.move_count += 1

        self.phase = "decoy_pick"
        self.status_text = (
            f"讲述者 {player.name} 给出线索：「{clue}」！"
            "请其余玩家从手牌中暗选一张最贴合线索的迷惑牌。"
        )
        # STRICT PRIVACY: never include card_id in public event!
        ev = self._push_event(
            kind="story_submitted",
            text=self.status_text,
            storyteller_id=player.id,
            clue=clue,
        )
        return {
            "ok": True,
            "action": "submit_story",
            "phase": self.phase,
            "clue": clue,
            "event": ev,
        }

    def _action_submit_decoy(
        self, player: DixitPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "decoy_pick":
            raise ValueError("当前不在挑选迷惑牌阶段")
        if player.id == self._storyteller().id:
            raise ValueError("讲述者无需重复挑选迷惑牌")
        if player.id in self._submissions:
            raise ValueError("你本轮已经提交过迷惑牌，请等待其他玩家")

        card_id = str(payload.get("card_id") or "").strip()
        if not card_id or card_id not in player.hand:
            raise ValueError("所选迷惑牌不在你的手牌中")

        player.hand.remove(card_id)
        self._submissions[player.id] = card_id
        self._card_owner[card_id] = player.id
        self.move_count += 1

        remaining = len(self._players) - len(self._submissions)
        if remaining > 0:
            self.status_text = f"{player.name} 已暗置一张迷惑牌（还差 {remaining} 人）。"
            ev = self._push_event(
                kind="decoy_submitted",
                text=self.status_text,
                player_id=player.id,
                remaining=remaining,
            )
            return {
                "ok": True,
                "action": "submit_decoy",
                "phase": self.phase,
                "remaining": remaining,
                "event": ev,
            }

        # All decoys in -> shuffle table cards anonymously and open voting!
        self._table_card_ids = list(self._submissions.values())
        self._rng.shuffle(self._table_card_ids)
        self.phase = "voting"
        self.status_text = (
            f"全部 {len(self._table_card_ids)} 张星象牌已匿名洗混展台！"
            f"线索：「{self._current_clue}」——请非讲述者投票找出讲述者的真牌（不可自投）！"
        )
        ev = self._push_event(
            kind="voting_open",
            text=self.status_text,
            card_count=len(self._table_card_ids),
        )
        return {
            "ok": True,
            "action": "submit_decoy",
            "phase": self.phase,
            "event": ev,
        }

    def _action_vote_card(
        self, player: DixitPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "voting":
            raise ValueError("当前不在投票猜测阶段")
        if player.id == self._storyteller().id:
            raise ValueError("讲述者本轮不参与投票")
        if player.id in self._votes:
            raise ValueError("你本轮已经完成投票，无法重复投票")

        card_id = str(payload.get("card_id") or "").strip()
        if not card_id or card_id not in self._table_card_ids:
            raise ValueError("所投票的星象牌不在当前展台上")
        if self._card_owner.get(card_id) == player.id:
            raise ValueError("不能投票给自己提交的星象牌")

        self._votes[player.id] = card_id
        self.move_count += 1

        remaining = len(self._non_storytellers()) - len(self._votes)
        if remaining > 0:
            # STRICT PRIVACY: never expose voted card_id in event!
            self.status_text = f"{player.name} 已投出秘密星徽（还差 {remaining} 人）。"
            ev = self._push_event(
                kind="vote_cast",
                text=self.status_text,
                player_id=player.id,
                remaining=remaining,
            )
            return {
                "ok": True,
                "action": "vote_card",
                "phase": self.phase,
                "remaining": remaining,
                "event": ev,
            }

        return self._resolve_round_scoring()

    def _resolve_round_scoring(self) -> dict[str, Any]:
        st = self._storyteller()
        st_card_id = self._storyteller_card_id
        assert st_card_id is not None

        non_st = self._non_storytellers()
        correct_voters = [
            voter_id for voter_id, cid in self._votes.items() if cid == st_card_id
        ]

        votes_by_card: dict[str, list[str]] = {cid: [] for cid in self._table_card_ids}
        for voter_id, cid in self._votes.items():
            votes_by_card[cid].append(voter_id)

        all_guessed = len(correct_voters) == len(non_st)
        none_guessed = len(correct_voters) == 0

        if all_guessed:
            outcome: DixitOutcome = "all_correct"
        elif none_guessed:
            outcome = "none_correct"
        else:
            outcome = "partial_correct"

        breakdown: dict[str, dict[str, Any]] = {}
        for p in self._players:
            sub_cid = self._submissions[p.id]
            lured_voters = list(votes_by_card.get(sub_cid, []))

            if p.id == st.id:
                base_pts = 0 if (all_guessed or none_guessed) else 3
                decoy_bonus = 0
                guessed_right = None
            else:
                if all_guessed or none_guessed:
                    base_pts = 2
                else:
                    base_pts = 3 if p.id in correct_voters else 0
                decoy_bonus = len(lured_voters)
                guessed_right = p.id in correct_voters

            total_gain = base_pts + decoy_bonus
            p.score += total_gain
            breakdown[p.id] = {
                "player_id": p.id,
                "player_name": p.name,
                "is_storyteller": p.id == st.id,
                "submitted_card_id": sub_cid,
                "voted_card_id": self._votes.get(p.id),
                "guessed_correctly": guessed_right,
                "base_points": base_pts,
                "decoy_bonus": decoy_bonus,
                "round_points": total_gain,
                "total_score": p.score,
                "lured_voters": lured_voters,
            }

        # Move played cards to discard & replenish hands back to HAND_SIZE
        self._discard_pile.extend(self._table_card_ids)
        for p in self._players:
            while len(p.hand) < HAND_SIZE:
                p.hand.append(self._draw_one_card())

        st_card = DIXIT_CARDS_BY_ID[st_card_id]
        if outcome == "all_correct":
            outcome_text = (
                f"线索太直白，全员识破《{st_card.title}》！"
                f"讲述者 {st.name} 得 0 分，其余玩家各得 +2 分。"
            )
        elif outcome == "none_correct":
            outcome_text = (
                f"线索过于隐晦，无人猜中《{st_card.title}》！"
                f"讲述者 {st.name} 得 0 分，其余玩家各得 +2 分（另计迷惑牌加分）。"
            )
        else:
            hit_names = "、".join(self._player_map[pid].name for pid in correct_voters)
            outcome_text = (
                f"恰到好处的共鸣！{hit_names} 猜中讲述者 {st.name} 的《{st_card.title}》，"
                "双方各得 +3 分（其余迷惑牌按诱票数 +1/票）！"
            )

        summary = {
            "round": self.round,
            "storyteller_id": st.id,
            "storyteller_name": st.name,
            "clue": self._current_clue,
            "storyteller_card_id": st_card_id,
            "storyteller_card_title": st_card.title,
            "outcome": outcome,
            "outcome_text": outcome_text,
            "correct_voter_ids": list(correct_voters),
            "votes": dict(self._votes),
            "breakdown": breakdown,
        }
        self._last_round_summary = summary
        self._round_history.append(summary)

        # Check end condition (target_score reached OR max_rounds completed)
        reached_target = any(p.score >= self.target_score for p in self._players)
        reached_max_rounds = self.round >= self.max_rounds

        if reached_target or reached_max_rounds:
            best_score = max(p.score for p in self._players)
            winners = [p for p in self._players if p.score == best_score]
            self.winner_ids = [w.id for w in winners]
            self.winner = winners[0].id if len(winners) == 1 else "draw"
            self.finished = True
            self.phase = "finished"

            win_names = "、".join(w.name for w in winners)
            if len(winners) == 1:
                finish_banner = (
                    f"{outcome_text} 终局结算：{win_names} 以 {best_score} 分荣膺「星穹织梦师」！"
                )
            else:
                finish_banner = (
                    f"{outcome_text} 终局结算：{win_names} 同以 {best_score} 分并列「星穹双星」！"
                )
            self.status_text = finish_banner
            ev = self._push_event(
                kind="game_finished",
                text=finish_banner,
                outcome=outcome,
                storyteller_card_id=st_card_id,
                winner=self.winner,
                winner_ids=list(self.winner_ids),
                best_score=best_score,
            )
            return {
                "ok": True,
                "action": "vote_card",
                "phase": self.phase,
                "finished": True,
                "outcome": outcome,
                "winner": self.winner,
                "winner_ids": list(self.winner_ids),
                "round_summary": summary,
                "event": ev,
            }

        self.phase = "round_result"
        self.status_text = outcome_text
        ev = self._push_event(
            kind="round_scored",
            text=outcome_text,
            outcome=outcome,
            storyteller_card_id=st_card_id,
        )
        return {
            "ok": True,
            "action": "vote_card",
            "phase": self.phase,
            "outcome": outcome,
            "round_summary": summary,
            "event": ev,
        }

    def _action_next_round(self, player: DixitPlayer) -> dict[str, Any]:
        if self.phase != "round_result":
            raise ValueError("当前不在回合结算阶段，无法开启下一轮")

        self.round += 1
        self._storyteller_index = (self._storyteller_index + 1) % len(self._players)
        self._current_clue = ""
        self._storyteller_card_id = None
        self._submissions = {}
        self._card_owner = {}
        self._table_card_ids = []
        self._votes = {}
        self.phase = "storyteller_pick"
        self.move_count += 1

        st = self._storyteller()
        self.status_text = (
            f"第 {self.round}/{self.max_rounds} 轮开始（由 {player.name} 翻开新篇）！"
            f"请新讲述者 {st.name} 挑选一张星象牌并给出诗意线索。"
        )
        ev = self._push_event(
            kind="round_start",
            text=self.status_text,
            round=self.round,
            storyteller_id=st.id,
        )
        return {
            "ok": True,
            "action": "next_round",
            "round": self.round,
            "phase": self.phase,
            "storyteller_id": st.id,
            "event": ev,
        }

    # ------------------------------------------------------------------
    # Smart 0-Token AI Storyteller, Decoy Picker & Voter
    # ------------------------------------------------------------------

    def _ai_pick_story(self, ai_player: DixitPlayer) -> tuple[str, str]:
        hand_cards = [DIXIT_CARDS_BY_ID[cid] for cid in ai_player.hand]
        # Prefer cards with vivid motifs & unused poetic clues
        chosen_card = self._rng.choice(hand_cards)
        unused_clues = [c for c in chosen_card.poetic_clues if c not in self._used_clues]
        pool = unused_clues if unused_clues else list(chosen_card.poetic_clues)
        if self.difficulty == "hard":
            # Subtle poetic clues (index 1 or 2 are slightly more metaphorical)
            chosen_clue = pool[-1] if len(pool) > 1 and self._rng.random() < 0.65 else self._rng.choice(pool)
        else:
            chosen_clue = self._rng.choice(pool)
        return chosen_card.id, chosen_clue

    def _ai_pick_decoy(self, ai_player: DixitPlayer) -> str:
        noise = {"easy": 3.0, "normal": 1.4, "hard": 0.45}[self.difficulty]
        return max(
            ai_player.hand,
            key=lambda cid: (
                score_clue_card_affinity(DIXIT_CARDS_BY_ID[cid], self._current_clue)
                + self._rng.uniform(0.0, noise)
            ),
        )

    def _ai_pick_vote(self, ai_player: DixitPlayer) -> str:
        # Strictly evaluate ONLY public table card attributes (never peek at owner!)
        candidates = [
            cid for cid in self._table_card_ids if self._card_owner.get(cid) != ai_player.id
        ]
        noise = {"easy": 3.2, "normal": 1.5, "hard": 0.5}[self.difficulty]
        return max(
            candidates,
            key=lambda cid: (
                score_clue_card_affinity(DIXIT_CARDS_BY_ID[cid], self._current_clue)
                + self._rng.uniform(0.0, noise)
            ),
        )

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None:
        if self.finished:
            return None
        pending = self.pending_ai_ids()
        if not pending:
            return None

        if ai_id is not None:
            target_id = str(ai_id).strip()
            if target_id not in pending:
                return None
        else:
            target_id = pending[0]

        ai_player = self._player_map[target_id]

        if self.phase == "storyteller_pick":
            card_id, clue = self._ai_pick_story(ai_player)
            return self.apply_action(
                target_id, {"action": "submit_story", "card_id": card_id, "clue": clue}
            )

        if self.phase == "decoy_pick":
            card_id = self._ai_pick_decoy(ai_player)
            return self.apply_action(
                target_id, {"action": "submit_decoy", "card_id": card_id}
            )

        if self.phase == "voting":
            card_id = self._ai_pick_vote(ai_player)
            return self.apply_action(
                target_id, {"action": "vote_card", "card_id": card_id}
            )

        if self.phase == "round_result":
            return self.apply_action(target_id, {"action": "next_round"})

        return None

    # ------------------------------------------------------------------
    # Zero-Leak Per-Viewer Snapshot & Result Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        vid = str(viewer_id or "").strip()
        viewer = self._player_map.get(vid)
        st = self._storyteller()
        round_revealed = self.phase in ("round_result", "finished")
        table_visible = self.phase in ("voting", "round_result", "finished")

        current_pid = self.current_turn_player_id()
        if viewer is None or self.finished:
            can_act = False
        elif self.phase == "storyteller_pick":
            can_act = viewer.id == st.id
        elif self.phase == "decoy_pick":
            can_act = viewer.id != st.id and viewer.id not in self._submissions
        elif self.phase == "voting":
            can_act = viewer.id != st.id and viewer.id not in self._votes
        elif self.phase == "round_result":
            can_act = True
        else:
            can_act = False

        legal_actions: list[str] = []
        if can_act:
            if self.phase == "storyteller_pick":
                legal_actions = ["submit_story"]
            elif self.phase == "decoy_pick":
                legal_actions = ["submit_decoy"]
            elif self.phase == "voting":
                legal_actions = ["vote_card"]
            elif self.phase == "round_result":
                legal_actions = ["next_round"]

        # Build voters lookup ONLY when round is revealed
        voters_by_card: dict[str, list[dict[str, str]]] = {
            cid: [] for cid in self._table_card_ids
        }
        if round_revealed:
            for voter_id, cid in self._votes.items():
                vp = self._player_map.get(voter_id)
                if vp is not None and cid in voters_by_card:
                    voters_by_card[cid].append({"id": vp.id, "name": vp.name})

        # STRICT ZERO-LEAK: table_cards NEVER expose owner_id / is_storyteller_card / voters during voting!
        table_cards_view: list[dict[str, Any]] = []
        if table_visible:
            for idx, cid in enumerate(self._table_card_ids):
                spec = DIXIT_CARDS_BY_ID[cid]
                owner_id = self._card_owner.get(cid)
                is_mine = bool(viewer is not None and owner_id == viewer.id)
                card_entry = spec.to_visual_dict()
                card_entry.update(
                    {
                        "slot_index": idx,
                        "slot_label": f"星牌 {chr(65 + idx)}",
                        "is_mine": is_mine,
                        "can_vote": bool(
                            self.phase == "voting"
                            and can_act
                            and not is_mine
                        ),
                        "owner_id": owner_id if round_revealed else None,
                        "owner_name": (
                            self._player_map[owner_id].name
                            if round_revealed and owner_id in self._player_map
                            else None
                        ),
                        "is_storyteller_card": (
                            (cid == self._storyteller_card_id)
                            if round_revealed
                            else None
                        ),
                        "voters": (
                            list(voters_by_card.get(cid, [])) if round_revealed else None
                        ),
                        "vote_count": (
                            len(voters_by_card.get(cid, [])) if round_revealed else None
                        ),
                    }
                )
                table_cards_view.append(card_entry)

        # STRICT ZERO-LEAK: only viewer's own hand is ever serialized!
        my_hand_view: list[dict[str, Any]] = []
        if viewer is not None:
            my_hand_view = [
                DIXIT_CARDS_BY_ID[cid].to_visual_dict() for cid in viewer.hand
            ]

        last_breakdown = (
            self._last_round_summary["breakdown"]
            if round_revealed and self._last_round_summary is not None
            else {}
        )

        players_view: list[dict[str, Any]] = []
        for p in self._players:
            rb = last_breakdown.get(p.id)
            players_view.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "seat": p.seat,
                    "persona": p.persona,
                    "score": p.score,
                    "hand_count": len(p.hand),
                    "is_storyteller": p.id == st.id,
                    "has_submitted": p.id in self._submissions,
                    "has_voted": p.id in self._votes,
                    "round_points": rb["round_points"] if rb is not None else None,
                    "decoy_bonus": rb["decoy_bonus"] if rb is not None else None,
                    "is_current_turn": (not self.finished and p.id == current_pid),
                    "is_winner": (self.finished and p.id in self.winner_ids),
                }
            )

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "viewer_id": vid,
            "can_act": can_act,
            "legal_actions": legal_actions,
            "current_turn_player_id": current_pid,
            "pending_ai_ids": self.pending_ai_ids(),
            "round": self.round,
            "max_rounds": self.max_rounds,
            "target_score": self.target_score,
            "storyteller_id": st.id,
            "storyteller_name": st.name,
            "is_viewer_storyteller": bool(viewer is not None and viewer.id == st.id),
            "clue": self._current_clue or None,
            "storyteller_card_id": self._storyteller_card_id if round_revealed else None,
            "my_hand": my_hand_view,
            "my_submitted_card_id": (
                self._submissions.get(vid) if viewer is not None else None
            ),
            "my_vote_card_id": (
                self._votes.get(vid) if viewer is not None else None
            ),
            "table_cards": table_cards_view,
            "players": players_view,
            "deck_remaining": len(self._draw_pile),
            "discard_count": len(self._discard_pile),
            "decoy_progress": {
                "submitted": max(0, len(self._submissions) - (1 if st.id in self._submissions else 0)),
                "total": len(self._players) - 1,
            },
            "vote_progress": {
                "voted": len(self._votes),
                "total": len(self._players) - 1,
            },
            "round_summary": dict(self._last_round_summary) if round_revealed and self._last_round_summary else None,
            "round_history": [dict(item) for item in self._round_history],
            "max_clue_chars": MAX_CLUE_CHARS,
            "events": [dict(ev) for ev in self.events[-20:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        ranked = sorted(self._players, key=lambda p: (-p.score, p.seat))
        ranking_str = " / ".join(f"{p.name} {p.score}分" for p in ranked)

        if not self.finished:
            return {
                "winner": None,
                "winner_ids": [],
                "score_text": f"第 {self.round}/{self.max_rounds} 轮进行中（{ranking_str}）",
                "highlights": [f"目标分数：{self.target_score} 分"],
                "move_count": self.move_count,
            }

        winner_names = [self._player_map[pid].name for pid in self.winner_ids if pid in self._player_map]
        best_score = ranked[0].score if ranked else 0
        if len(winner_names) == 1:
            score_text = f"{winner_names[0]} 以 {best_score} 分夺得星穹画语冠军！（{ranking_str}）"
        else:
            score_text = f"{'、'.join(winner_names)} 同以 {best_score} 分并列冠军！（{ranking_str}）"

        highlights = [
            f"共历经 {self.round} 轮诗意联想（目标 {self.target_score} 分）",
            f"终局积分榜：{ranking_str}",
        ]
        if self._round_history:
            highlights.append(f"最后一轮线索：「{self._round_history[-1]['clue']}」")

        return {
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "score_text": score_text,
            "highlights": highlights,
            "move_count": self.move_count,
            "scores": {p.id: p.score for p in self._players},
            "rounds_played": self.round,
        }
