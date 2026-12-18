"""星穹双城对决（Starlight Duel — 灵感源自《七大奇迹：对决》）双人对决引擎。

核心机制与真实规则：
- **三纪元金字塔选牌（Age I / II / III，每纪元 20 张）**：
  - 第一纪元正金字塔（2-3-4-5-6），第二纪元倒金字塔（6-5-4-3-2），第三纪元双城星堡（2-3-4-2-4-3-2）。
  - 明暗交错叠放：仅未被下层卡牌压住的卡牌可选（``available=True``）；拿走压牌后，被完全揭开的暗牌立即自动翻面。
  - **严格零泄露**：未翻开的暗牌在 ``to_dict()`` 中绝不暴露卡牌 ID、名称、颜色或效果；未来纪元牌堆与未登场标记亦严格隐藏。
- **六色卡牌体系**：
  - 棕/灰（``brown`` / ``grey``）：基础/精炼资源产出（星铁 ``star_iron``、晶核 ``crystal``、以太 ``aether``、月砂 ``moonsand``）。
  - 蓝（``blue``）：市政奇观高额胜利点（VP）。
  - 红（``red``）：军事护盾，推动 ``-9..+9`` 军事拔河轨（跨越 ``±3``/``±6`` 掠夺对手金币，抵达 ``±9`` 立即**军事绝杀**！）。
  - 绿（``green``）：6 种科技符号（每纪元分布保证每种各 2 张），集齐 **5 种不同符号**立即**科技绝杀**；集齐**成对相同符号**立即挑选一枚**星穹发展标记**（Progress Token）！
  - 黄（``yellow``）：商业贸易折扣（将特定资源采购单价锁定为 1 金币）、即时金币、第三纪元公会加成，同时提升弃牌收益（``2 + 黄色牌数`` 金币）。
- **三大行动（对任意未遮挡金字塔牌）**：
  - ``build``：支付缺口资源金币（无折扣时每单位 ``2 + 对手对应产能`` 金币）建造该牌。
  - ``discard``：弃置该牌并获得 ``2 + 己方黄色卡牌数`` 金币。
  - ``build_wonder``：将该牌垫在己方 3 座星光奇观之一底部完成建造，触发额外回合 / 军事推进 / 金币 / 高额 VP！
- 三纪元终局若未触发军事/科技绝杀，按总胜利点（蓝+绿+黄+奇观+发展标记+军事轨+国库每 3 金币 1 分）决胜（同分比蓝色市政分）。
"""

from __future__ import annotations

import random
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

Actor = Literal["human", "bot"]
Difficulty = Literal["easy", "normal", "hard"]
CardColor = Literal["brown", "grey", "blue", "red", "green", "yellow"]
ResourceKey = Literal["star_iron", "crystal", "aether", "moonsand"]

VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

RESOURCES: tuple[ResourceKey, ...] = ("star_iron", "crystal", "aether", "moonsand")
RESOURCE_META: dict[str, dict[str, str]] = {
    "star_iron": {"key": "star_iron", "name": "星铁", "tier": "raw", "icon": "⚒️", "color": "#b45309"},
    "crystal": {"key": "crystal", "name": "晶核", "tier": "raw", "icon": "💎", "color": "#d97706"},
    "aether": {"key": "aether", "name": "以太", "tier": "refined", "icon": "🌀", "color": "#64748b"},
    "moonsand": {"key": "moonsand", "name": "月砂", "tier": "refined", "icon": "🌙", "color": "#94a3b8"},
}

SCIENCE_SYMBOLS: tuple[str, ...] = (
    "astrolabe",
    "quill",
    "prism",
    "chronometer",
    "compass",
    "codex",
)
SCIENCE_META: dict[str, dict[str, str]] = {
    "astrolabe": {"key": "astrolabe", "name": "星盘", "icon": "🧭"},
    "quill": {"key": "quill", "name": "羽笔", "icon": "🪶"},
    "prism": {"key": "prism", "name": "棱镜", "icon": "🔮"},
    "chronometer": {"key": "chronometer", "name": "星钟", "icon": "⏱️"},
    "compass": {"key": "compass", "name": "圆规", "icon": "📐"},
    "codex": {"key": "codex", "name": "星典", "icon": "📜"},
    "law": {"key": "law", "name": "星律", "icon": "⚖️"},
}

COLOR_LABELS: dict[str, str] = {
    "brown": "基础原料",
    "grey": "精炼资源",
    "blue": "市政殿堂",
    "red": "军事要塞",
    "green": "科技圣所",
    "yellow": "商贸公会",
}

STARTING_COINS = 7
MILITARY_WIN_POS = 9
SCIENCE_WIN_SYMBOLS = 5
MAX_AGES = 3
PROGRESS_BOARD_COUNT = 5
WONDERS_PER_PLAYER = 3
MAX_EVENTS = 120


def _opponent_of(actor: Actor) -> Actor:
    return "bot" if actor == "human" else "human"


def _actor_label(actor: Actor) -> str:
    return "玩家" if actor == "human" else "星灵"


def _normalize_difficulty(value: Any) -> Difficulty:
    text = str(value or "normal").strip().lower()
    if text not in VALID_DIFFICULTIES:
        raise ValueError(f"无效的难度：{value!r}（仅支持 easy / normal / hard）")
    return text  # type: ignore[return-value]


@dataclass(frozen=True, slots=True)
class DuelCard:
    card_id: str
    age: int
    name: str
    color: CardColor
    cost_coins: int = 0
    cost_resources: tuple[tuple[ResourceKey, int], ...] = ()
    produces: tuple[tuple[ResourceKey, int], ...] = ()
    vp: int = 0
    shields: int = 0
    science: str | None = None
    coins_gain: int = 0
    trade_discounts: tuple[ResourceKey, ...] = ()
    guild_target: str | None = None  # "brown_grey" | "blue" | "red" | "yellow" | "wonder"
    guild_vp_per: int = 0
    guild_coins_per: int = 0

    def cost_dict(self) -> dict[str, int]:
        return {r: amt for r, amt in self.cost_resources}

    def produces_dict(self) -> dict[str, int]:
        return {r: amt for r, amt in self.produces}

    def as_dict(self) -> dict[str, Any]:
        return {
            "card_id": self.card_id,
            "age": self.age,
            "name": self.name,
            "color": self.color,
            "color_label": COLOR_LABELS[self.color],
            "cost_coins": self.cost_coins,
            "cost_resources": self.cost_dict(),
            "produces": self.produces_dict(),
            "vp": self.vp,
            "shields": self.shields,
            "science": self.science,
            "science_meta": SCIENCE_META[self.science] if self.science else None,
            "coins_gain": self.coins_gain,
            "trade_discounts": list(self.trade_discounts),
            "guild_target": self.guild_target,
            "guild_vp_per": self.guild_vp_per,
            "guild_coins_per": self.guild_coins_per,
        }


@dataclass(frozen=True, slots=True)
class WonderSpec:
    wonder_id: str
    name: str
    cost_resources: tuple[tuple[ResourceKey, int], ...]
    vp: int = 0
    coins_gain: int = 0
    shields: int = 0
    opp_lose_coins: int = 0
    extra_turn: bool = False
    desc: str = ""

    def cost_dict(self) -> dict[str, int]:
        return {r: amt for r, amt in self.cost_resources}

    def as_dict(self) -> dict[str, Any]:
        return {
            "wonder_id": self.wonder_id,
            "name": self.name,
            "cost_resources": self.cost_dict(),
            "vp": self.vp,
            "coins_gain": self.coins_gain,
            "shields": self.shields,
            "opp_lose_coins": self.opp_lose_coins,
            "extra_turn": self.extra_turn,
            "desc": self.desc,
        }


@dataclass(frozen=True, slots=True)
class ProgressTokenSpec:
    token_id: str
    name: str
    icon: str
    desc: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "token_id": self.token_id,
            "name": self.name,
            "icon": self.icon,
            "desc": self.desc,
        }


# ------------------------------------------------------------------
# Authentic 60-Card Pool (20 per Age), 8 Wonders, 8 Progress Tokens
# ------------------------------------------------------------------

AGE_1_CARDS: tuple[DuelCard, ...] = (
    # 4 Brown (Raw Resources)
    DuelCard("a1_iron_1", 1, "星铁矿脉", "brown", cost_coins=0, produces=(("star_iron", 1),)),
    DuelCard("a1_iron_2", 1, "陨铁熔炉", "brown", cost_coins=1, produces=(("star_iron", 1),)),
    DuelCard("a1_crys_1", 1, "晶核采掘场", "brown", cost_coins=0, produces=(("crystal", 1),)),
    DuelCard("a1_crys_2", 1, "棱晶矿洞", "brown", cost_coins=1, produces=(("crystal", 1),)),
    # 2 Grey (Refined Resources)
    DuelCard("a1_aeth_1", 1, "以太凝集塔", "grey", cost_coins=1, produces=(("aether", 1),)),
    DuelCard("a1_moon_1", 1, "月砂精炼坊", "grey", cost_coins=1, produces=(("moonsand", 1),)),
    # 3 Blue (Civic VP)
    DuelCard("a1_blue_1", 1, "星光广场", "blue", cost_coins=0, vp=3),
    DuelCard("a1_blue_2", 1, "星芒剧场", "blue", cost_resources=(("crystal", 1),), vp=3),
    DuelCard("a1_blue_3", 1, "辉月浴场", "blue", cost_resources=(("star_iron", 1),), vp=2),
    # 4 Red (Military — 4 shields total)
    DuelCard("a1_red_1", 1, "星门哨所", "red", cost_coins=0, shields=1),
    DuelCard("a1_red_2", 1, "陨铁兵营", "red", cost_resources=(("star_iron", 1),), shields=1),
    DuelCard("a1_red_3", 1, "晶能箭塔", "red", cost_resources=(("crystal", 1),), shields=1),
    DuelCard("a1_red_4", 1, "前哨要塞", "red", cost_coins=2, shields=1),
    # 4 Green (Science — 4 distinct symbols)
    DuelCard("a1_sci_1", 1, "星盘工坊", "green", cost_coins=1, science="astrolabe", vp=1),
    DuelCard("a1_sci_2", 1, "羽笔书院", "green", cost_coins=2, science="quill"),
    DuelCard("a1_sci_3", 1, "棱镜温室", "green", cost_resources=(("aether", 1),), science="prism", vp=1),
    DuelCard("a1_sci_4", 1, "星钟实验室", "green", cost_resources=(("moonsand", 1),), science="chronometer", vp=1),
    # 3 Yellow (Trade Discounts & Coins)
    DuelCard("a1_yel_1", 1, "星铁商栈", "yellow", cost_coins=2, trade_discounts=("star_iron",)),
    DuelCard("a1_yel_2", 1, "晶核商会", "yellow", cost_coins=2, trade_discounts=("crystal",)),
    DuelCard("a1_yel_3", 1, "星港酒馆", "yellow", cost_coins=0, coins_gain=4),
)

AGE_2_CARDS: tuple[DuelCard, ...] = (
    # 2 Brown (+2 production)
    DuelCard("a2_iron_2", 2, "重型星铁厂", "brown", cost_coins=2, produces=(("star_iron", 2),)),
    DuelCard("a2_crys_2", 2, "深脉晶核炉", "brown", cost_coins=2, produces=(("crystal", 2),)),
    # 2 Grey (+1 refined production)
    DuelCard("a2_aeth_2", 2, "高纯以太炉", "grey", cost_coins=1, cost_resources=(("star_iron", 1),), produces=(("aether", 1),)),
    DuelCard("a2_moon_2", 2, "星尘月砂窑", "grey", cost_coins=1, cost_resources=(("crystal", 1),), produces=(("moonsand", 1),)),
    # 4 Blue (Civic VP)
    DuelCard("a2_blue_1", 2, "星穹议会厅", "blue", cost_resources=(("star_iron", 2),), vp=4),
    DuelCard("a2_blue_2", 2, "光耀神殿", "blue", cost_resources=(("crystal", 1), ("aether", 1)), vp=4),
    DuelCard("a2_blue_3", 2, "月辉水渠", "blue", cost_resources=(("star_iron", 1), ("moonsand", 1)), vp=5),
    DuelCard("a2_blue_4", 2, "万象大剧场", "blue", cost_resources=(("crystal", 2), ("moonsand", 1)), vp=5),
    # 4 Red (Military — 7 shields total)
    DuelCard("a2_red_1", 2, "星轨城墙", "red", cost_resources=(("star_iron", 2),), shields=2),
    DuelCard("a2_red_2", 2, "星骑士团", "red", cost_resources=(("star_iron", 1), ("crystal", 1)), shields=2),
    DuelCard("a2_red_3", 2, "以太炮垒", "red", cost_resources=(("aether", 1), ("crystal", 1)), shields=2),
    DuelCard("a2_red_4", 2, "轻骑哨营", "red", cost_coins=2, shields=1),
    # 4 Green (Science — pairs for astrolabe/quill + new compass/codex)
    DuelCard("a2_sci_1", 2, "天象观星台", "green", cost_resources=(("crystal", 1), ("aether", 1)), science="astrolabe", vp=2),
    DuelCard("a2_sci_2", 2, "星海图书馆", "green", cost_resources=(("star_iron", 1), ("moonsand", 1)), science="quill", vp=2),
    DuelCard("a2_sci_3", 2, "几何圆规院", "green", cost_resources=(("star_iron", 1), ("aether", 1)), science="compass", vp=1),
    DuelCard("a2_sci_4", 2, "秘典档案馆", "green", cost_resources=(("crystal", 1), ("moonsand", 1)), science="codex", vp=1),
    # 4 Yellow (Refined Trade Discounts + Coins + VP)
    DuelCard("a2_yel_1", 2, "以太海运所", "yellow", cost_coins=2, trade_discounts=("aether",), coins_gain=2),
    DuelCard("a2_yel_2", 2, "月砂贸易港", "yellow", cost_coins=2, trade_discounts=("moonsand",), coins_gain=2),
    DuelCard("a2_yel_3", 2, "星币钱庄", "yellow", cost_coins=0, cost_resources=(("star_iron", 1),), coins_gain=6),
    DuelCard("a2_yel_4", 2, "繁星集市", "yellow", cost_resources=(("crystal", 1),), coins_gain=3, vp=2),
)

AGE_3_CARDS: tuple[DuelCard, ...] = (
    # 6 Blue (High Civic VP)
    DuelCard("a3_blue_1", 3, "星穹万神殿", "blue", cost_resources=(("star_iron", 1), ("aether", 2)), vp=7),
    DuelCard("a3_blue_2", 3, "天极花园", "blue", cost_resources=(("crystal", 2), ("moonsand", 1)), vp=6),
    DuelCard("a3_blue_3", 3, "双城总督府", "blue", cost_resources=(("star_iron", 2), ("crystal", 1), ("aether", 1)), vp=7),
    DuelCard("a3_blue_4", 3, "星辰方尖碑", "blue", cost_resources=(("crystal", 2), ("aether", 1)), vp=6),
    DuelCard("a3_blue_5", 3, "元老星殿", "blue", cost_resources=(("star_iron", 2), ("moonsand", 1)), vp=5),
    DuelCard("a3_blue_6", 3, "星辉皇宫", "blue", cost_resources=(("star_iron", 1), ("crystal", 1), ("aether", 1), ("moonsand", 1)), vp=8),
    # 5 Red (Heavy Military — 12 shields total)
    DuelCard("a3_red_1", 3, "星舰兵工厂", "red", cost_resources=(("star_iron", 2), ("crystal", 1)), shields=3),
    DuelCard("a3_red_2", 3, "天穹堡垒", "red", cost_resources=(("star_iron", 2), ("aether", 1)), shields=2),
    DuelCard("a3_red_3", 3, "辉光攻城营", "red", cost_resources=(("crystal", 2), ("moonsand", 1)), shields=2),
    DuelCard("a3_red_4", 3, "星海近卫军", "red", cost_coins=4, shields=2),
    DuelCard("a3_red_5", 3, "终焉星炮阵", "red", cost_resources=(("star_iron", 1), ("crystal", 1), ("aether", 1)), shields=3),
    # 4 Green (Completes exact 2 copies of ALL 6 symbols!)
    DuelCard("a3_sci_1", 3, "大棱镜圣院", "green", cost_resources=(("aether", 1), ("moonsand", 1)), science="prism", vp=3),
    DuelCard("a3_sci_2", 3, "时空天文台", "green", cost_resources=(("star_iron", 1), ("moonsand", 2)), science="chronometer", vp=3),
    DuelCard("a3_sci_3", 3, "真理学院", "green", cost_resources=(("crystal", 1), ("aether", 2)), science="compass", vp=3),
    DuelCard("a3_sci_4", 3, "星穹大典阁", "green", cost_resources=(("star_iron", 1), ("crystal", 1), ("moonsand", 1)), science="codex", vp=2),
    # 5 Yellow (Age III Guilds & Grand Markets)
    DuelCard("a3_gld_1", 3, "工匠联合会", "yellow", cost_resources=(("star_iron", 1), ("crystal", 1)), guild_target="brown_grey", guild_vp_per=2, guild_coins_per=2),
    DuelCard("a3_gld_2", 3, "市政赞助团", "yellow", cost_resources=(("aether", 1), ("moonsand", 1)), guild_target="blue", guild_vp_per=2, guild_coins_per=1),
    DuelCard("a3_gld_3", 3, "战略军需行", "yellow", cost_resources=(("star_iron", 2),), guild_target="red", guild_vp_per=2, guild_coins_per=1),
    DuelCard("a3_gld_4", 3, "星商总商会", "yellow", cost_resources=(("crystal", 1), ("moonsand", 1)), guild_target="yellow", guild_vp_per=2, guild_coins_per=2),
    DuelCard("a3_gld_5", 3, "奇观建筑师行会", "yellow", cost_resources=(("star_iron", 1), ("aether", 1)), guild_target="wonder", guild_vp_per=3, guild_coins_per=2),
)

WONDER_POOL: tuple[WonderSpec, ...] = (
    WonderSpec(
        "astral_observatory",
        "星穹观象台",
        (("star_iron", 1), ("aether", 1)),
        vp=3,
        coins_gain=3,
        extra_turn=True,
        desc="+3 分、+3 金币、立即获得额外回合",
    ),
    WonderSpec(
        "celestial_spire",
        "天穹尖塔",
        (("crystal", 1), ("moonsand", 1)),
        vp=4,
        shields=1,
        extra_turn=True,
        desc="+4 分、+1 军事护盾、立即获得额外回合",
    ),
    WonderSpec(
        "lunar_colossus",
        "月影巨像",
        (("star_iron", 2), ("crystal", 1)),
        vp=3,
        shields=2,
        desc="+3 分、+2 军事护盾",
    ),
    WonderSpec(
        "solar_citadel",
        "辉光要塞",
        (("star_iron", 1), ("crystal", 1), ("aether", 1)),
        vp=2,
        shields=2,
        opp_lose_coins=3,
        desc="+2 分、+2 军事护盾、对手损失 3 金币",
    ),
    WonderSpec(
        "starport_market",
        "星港大市",
        (("crystal", 1), ("aether", 1)),
        vp=3,
        coins_gain=6,
        extra_turn=True,
        desc="+3 分、+6 金币、立即获得额外回合",
    ),
    WonderSpec(
        "nebula_gardens",
        "星云空中花园",
        (("star_iron", 1), ("moonsand", 2)),
        vp=6,
        coins_gain=4,
        desc="+6 分、+4 金币",
    ),
    WonderSpec(
        "eternal_archive",
        "永恒星典馆",
        (("aether", 1), ("moonsand", 1)),
        vp=5,
        extra_turn=True,
        desc="+5 分、立即获得额外回合",
    ),
    WonderSpec(
        "radiant_lighthouse",
        "流光灯塔",
        (("star_iron", 2), ("moonsand", 1)),
        vp=4,
        shields=1,
        coins_gain=3,
        desc="+4 分、+1 军事护盾、+3 金币",
    ),
)

PROGRESS_TOKEN_POOL: tuple[ProgressTokenSpec, ...] = (
    ProgressTokenSpec("architecture", "星穹建筑", "🏛️", "建造奇观时自动减免 1 单位最昂贵的缺口资源"),
    ProgressTokenSpec("economy", "星港关税", "💰", "对手因资源缺口支付的贸易金币直接归你所有"),
    ProgressTokenSpec("law", "星律法典", "⚖️", "立即获得 1 个额外独立科技符号【星律】"),
    ProgressTokenSpec("strategy", "星海兵法", "⚔️", "此后建造每张红色军事牌额外 +1 军事护盾"),
    ProgressTokenSpec("theology", "星灵神谕", "✨", "此后建造的所有奇观均额外获得一次行动回合"),
    ProgressTokenSpec("urbanism", "双城兴盛", "🏙️", "立即获得 +6 金币，终局额外 +4 分"),
    ProgressTokenSpec("mathematics", "星数奥义", "📐", "终局时你拥有的每枚发展标记（含本枚）+3 分"),
    ProgressTokenSpec("philosophy", "星哲圣殿", "🌟", "终局直接获得 +7 分"),
)
PROGRESS_TOKEN_MAP: dict[str, ProgressTokenSpec] = {
    t.token_id: t for t in PROGRESS_TOKEN_POOL
}

# Geometric pyramid layouts: tuple of (row_index, x_positions, initially_face_up)
# Blocking relation: slot (r, c) is covered by every slot in row (r + 1) with |x_top - x_bot| == 1.
PYRAMID_LAYOUTS: dict[int, tuple[tuple[int, tuple[int, ...], bool], ...]] = {
    1: (
        (0, (4, 6), True),
        (1, (3, 5, 7), False),
        (2, (2, 4, 6, 8), True),
        (3, (1, 3, 5, 7, 9), False),
        (4, (0, 2, 4, 6, 8, 10), True),
    ),
    2: (
        (0, (0, 2, 4, 6, 8, 10), True),
        (1, (1, 3, 5, 7, 9), False),
        (2, (2, 4, 6, 8), True),
        (3, (3, 5, 7), False),
        (4, (4, 6), True),
    ),
    3: (
        (0, (4, 6), True),
        (1, (3, 5, 7), False),
        (2, (2, 4, 6, 8), True),
        (3, (3, 7), False),
        (4, (2, 4, 6, 8), True),
        (5, (3, 5, 7), False),
        (6, (4, 6), True),
    ),
}


@dataclass(slots=True)
class PyramidSlot:
    slot_id: str
    age: int
    row: int
    col: int
    x: int
    card: DuelCard
    face_up: bool
    blockers: tuple[str, ...]
    taken: bool = False


@dataclass(slots=True)
class PlayerWonder:
    spec: WonderSpec
    built: bool = False
    built_age: int | None = None


@dataclass(slots=True)
class CityState:
    coins: int = STARTING_COINS
    cards: list[DuelCard] = field(default_factory=list)
    production: dict[str, int] = field(
        default_factory=lambda: {r: 0 for r in RESOURCES}
    )
    trade_discounts: set[str] = field(default_factory=set)
    science_counts: dict[str, int] = field(default_factory=dict)
    wonders: list[PlayerWonder] = field(default_factory=list)
    progress_tokens: list[ProgressTokenSpec] = field(default_factory=list)

    def has_token(self, token_id: str) -> bool:
        return any(t.token_id == token_id for t in self.progress_tokens)

    def color_count(self, color: str) -> int:
        return sum(1 for c in self.cards if c.color == color)

    @property
    def yellow_count(self) -> int:
        return self.color_count("yellow")

    @property
    def built_wonders_count(self) -> int:
        return sum(1 for w in self.wonders if w.built)

    @property
    def distinct_science_count(self) -> int:
        return sum(1 for cnt in self.science_counts.values() if cnt > 0)

    def guild_target_count(self, target: str) -> int:
        if target == "brown_grey":
            return self.color_count("brown") + self.color_count("grey")
        if target == "wonder":
            return self.built_wonders_count
        return self.color_count(target)


class StarlightDuelGame:
    """星穹双城对决（7 Wonders Duel 风格三纪元金字塔双人策略引擎）。"""

    GAME_TYPE: str = "starlight_duel"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "星穹双城对决"
    MIN_PLAYERS: int = 1
    MAX_PLAYERS: int = 2
    DEFAULT_PLAYERS: int = 2
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.difficulty: Difficulty = _normalize_difficulty(difficulty)
        mode_norm = str(mode or "duel").strip().lower()
        if mode_norm != "duel":
            raise ValueError(f"星穹双城对决仅支持 duel 模式，收到：{mode!r}")
        self.mode: str = "duel"
        self.seed: int | None = seed
        self._rng: random.Random = (
            random.Random(seed) if seed is not None else random.Random(secrets.randbits(64))
        )

        first_raw = str(
            kwargs.get("first_actor") or kwargs.get("first_player") or "human"
        ).strip().lower()
        if first_raw == "random":
            starter: Actor = self._rng.choice(("human", "bot"))
        elif first_raw in VALID_ACTORS:
            starter = first_raw  # type: ignore[assignment]
        else:
            raise ValueError(f"无效的先手方：{first_raw!r}")

        self.age: int = 1
        self.turn: Actor = starter
        self.phase: str = "drafting"  # "drafting" | "choose_progress" | "finished"
        self.finished: bool = False
        self.winner: Literal["human", "bot", "draw"] | None = None
        self.winner_ids: list[str] = []
        self.win_reason: str = ""
        self.win_type: str = ""  # "military_supremacy" | "science_supremacy" | "civilian_vp" | "resign"
        self.move_count: int = 0
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []
        self._event_seq: int = 0

        # Military track: -9 (Bot victory) .. 0 .. +9 (Human victory)
        self.military_pos: int = 0
        self.military_raids_triggered: dict[str, bool] = {
            "human_3": False,
            "human_6": False,
            "bot_3": False,
            "bot_6": False,
        }

        self.cities: dict[Actor, CityState] = {
            "human": CityState(),
            "bot": CityState(),
        }

        # Deal 3 balanced distinct Starlight Wonders to each player
        wonder_list = list(WONDER_POOL)
        self._rng.shuffle(wonder_list)
        self.cities["human"].wonders = [
            PlayerWonder(spec=w) for w in wonder_list[:WONDERS_PER_PLAYER]
        ]
        self.cities["bot"].wonders = [
            PlayerWonder(spec=w)
            for w in wonder_list[WONDERS_PER_PLAYER : WONDERS_PER_PLAYER * 2]
        ]
        self._unused_wonders: list[WonderSpec] = wonder_list[WONDERS_PER_PLAYER * 2 :]

        # Place 5 face-up Progress Tokens on the board
        token_list = list(PROGRESS_TOKEN_POOL)
        self._rng.shuffle(token_list)
        self.available_progress_tokens: list[ProgressTokenSpec] = token_list[:PROGRESS_BOARD_COUNT]
        self._unused_progress_tokens: list[ProgressTokenSpec] = token_list[PROGRESS_BOARD_COUNT:]

        # Pre-shuffle all 3 Age decks (Ages II & III remain hidden until reached!)
        self._age_decks: dict[int, list[DuelCard]] = {}
        for age_num, pool in ((1, AGE_1_CARDS), (2, AGE_2_CARDS), (3, AGE_3_CARDS)):
            deck = list(pool)
            self._rng.shuffle(deck)
            self._age_decks[age_num] = deck

        self.pyramid: list[PyramidSlot] = []
        self._slot_map: dict[str, PyramidSlot] = {}
        self.discard_pile: list[DuelCard] = []

        self._setup_age_pyramid(1)
        self._push_event(
            "system",
            "game_start",
            f"星穹双城对决第一纪元开启！{_actor_label(starter)}先手从金字塔底层选牌。",
            age=1,
            starter=starter,
        )
        self._refresh_status_text()

    # ------------------------------------------------------------------
    # Pyramid setup & uncovering
    # ------------------------------------------------------------------

    def _setup_age_pyramid(self, age_num: int) -> None:
        self.age = age_num
        layout = PYRAMID_LAYOUTS[age_num]
        deck = list(self._age_decks[age_num])
        row_coords: dict[int, list[tuple[int, int, str]]] = {}

        idx = 0
        raw_slots: list[tuple[str, int, int, int, DuelCard, bool]] = []
        for row_idx, xs, face_up in layout:
            entries: list[tuple[int, int, str]] = []
            for col_idx, x_pos in enumerate(xs):
                slot_id = f"a{age_num}_r{row_idx}_c{col_idx}"
                raw_slots.append((slot_id, row_idx, col_idx, x_pos, deck[idx], face_up))
                entries.append((col_idx, x_pos, slot_id))
                idx += 1
            row_coords[row_idx] = entries

        slots: list[PyramidSlot] = []
        for slot_id, row_idx, col_idx, x_pos, card, face_up in raw_slots:
            below = row_coords.get(row_idx + 1, [])
            blockers = tuple(
                b_sid for _, bx, b_sid in below if abs(bx - x_pos) == 1
            )
            slots.append(
                PyramidSlot(
                    slot_id=slot_id,
                    age=age_num,
                    row=row_idx,
                    col=col_idx,
                    x=x_pos,
                    card=card,
                    face_up=face_up,
                    blockers=blockers,
                    taken=False,
                )
            )

        self.pyramid = slots
        self._slot_map = {s.slot_id: s for s in slots}

    def _is_slot_available(self, slot: PyramidSlot) -> bool:
        if slot.taken:
            return False
        return all(self._slot_map[b_id].taken for b_id in slot.blockers)

    def _available_slots(self) -> list[PyramidSlot]:
        return [s for s in self.pyramid if self._is_slot_available(s)]

    def _uncover_newly_available(self) -> list[PyramidSlot]:
        """Flip face-up any remaining face-down pyramid cards whose blockers are all taken."""
        flipped: list[PyramidSlot] = []
        for slot in self.pyramid:
            if not slot.taken and not slot.face_up and self._is_slot_available(slot):
                slot.face_up = True
                flipped.append(slot)
        return flipped

    def _remaining_cards_in_age(self) -> int:
        return sum(1 for s in self.pyramid if not s.taken)

    # ------------------------------------------------------------------
    # Cost & VP calculations
    # ------------------------------------------------------------------

    def compute_build_cost(
        self,
        actor: Actor,
        cost_coins: int,
        cost_resources: tuple[tuple[ResourceKey, int], ...],
        *,
        is_wonder: bool = False,
    ) -> tuple[int, int]:
        """Return ``(total_coins_needed, trade_coins_portion)``.

        Missing resources cost ``1`` coin if actor has a Yellow trade discount for that resource,
        otherwise ``2 + enemy_production[r]``. If ``is_wonder`` and actor owns ``architecture``,
        1 unit of the most expensive missing resource is waived!
        """
        my_city = self.cities[actor]
        opp_city = self.cities[_opponent_of(actor)]

        missing_unit_prices: list[int] = []
        for res, need in cost_resources:
            shortage = max(0, need - my_city.production[res])
            if shortage > 0:
                unit_price = (
                    1 if res in my_city.trade_discounts else (2 + opp_city.production[res])
                )
                missing_unit_prices.extend([unit_price] * shortage)

        if is_wonder and missing_unit_prices and my_city.has_token("architecture"):
            missing_unit_prices.sort(reverse=True)
            missing_unit_prices.pop(0)  # waive 1 most expensive missing resource unit

        trade_cost = sum(missing_unit_prices)
        return cost_coins + trade_cost, trade_cost

    def compute_military_vp(self, actor: Actor) -> int:
        pos = self.military_pos if actor == "human" else -self.military_pos
        if pos <= 0:
            return 0
        if pos <= 2:
            return 2
        if pos <= 5:
            return 5
        return 10

    def compute_vp_breakdown(self, actor: Actor) -> dict[str, int]:
        city = self.cities[actor]
        blue_vp = sum(c.vp for c in city.cards if c.color == "blue")
        green_vp = sum(c.vp for c in city.cards if c.color == "green")
        yellow_vp = 0
        for c in city.cards:
            if c.color == "yellow":
                yellow_vp += c.vp
                if c.guild_target and c.guild_vp_per > 0:
                    yellow_vp += city.guild_target_count(c.guild_target) * c.guild_vp_per

        wonder_vp = sum(w.spec.vp for w in city.wonders if w.built)
        progress_vp = 0
        if city.has_token("philosophy"):
            progress_vp += 7
        if city.has_token("urbanism"):
            progress_vp += 4
        if city.has_token("mathematics"):
            progress_vp += 3 * len(city.progress_tokens)

        military_vp = self.compute_military_vp(actor)
        treasury_vp = city.coins // 3
        total = blue_vp + green_vp + yellow_vp + wonder_vp + progress_vp + military_vp + treasury_vp
        return {
            "blue": blue_vp,
            "green": green_vp,
            "yellow": yellow_vp,
            "wonders": wonder_vp,
            "progress": progress_vp,
            "military": military_vp,
            "treasury": treasury_vp,
            "total": total,
        }

    # ------------------------------------------------------------------
    # Events & transitions
    # ------------------------------------------------------------------

    def _push_event(
        self, actor: str, kind: str, text: str, **extra: Any
    ) -> dict[str, Any]:
        self._event_seq += 1
        ev: dict[str, Any] = {
            "seq": self._event_seq,
            "age": self.age,
            "actor": actor,
            "kind": kind,
            "type": kind,
            "text": text,
        }
        ev.update(extra)
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            del self.events[:-MAX_EVENTS]
        return ev

    def _refresh_status_text(self) -> None:
        if self.finished:
            if self.winner == "human":
                self.status_text = f"玩家获胜！{self.win_reason}"
            elif self.winner == "bot":
                self.status_text = f"星灵获胜！{self.win_reason}"
            else:
                self.status_text = f"平局收官！{self.win_reason}"
            return
        if self.phase == "choose_progress":
            self.status_text = (
                f"第 {self.age} 纪元 · {_actor_label(self.turn)}达成科技对子！请选择 1 枚星穹发展标记。"
            )
            return
        self.status_text = (
            f"第 {self.age}/{MAX_AGES} 纪元 · 轮到{_actor_label(self.turn)}行动"
            f"（剩余 {self._remaining_cards_in_age()} 张牌，军事轨 {self.military_pos:+d}）。"
        )

    def _finish(
        self,
        winner: Literal["human", "bot", "draw"],
        win_type: str,
        reason: str,
    ) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [] if winner == "draw" else [winner]
        self.win_type = win_type
        self.win_reason = reason
        self._push_event("system", "game_over", reason, winner=winner, win_type=win_type)
        self._refresh_status_text()

    def _apply_military_push(self, actor: Actor, shields: int) -> list[str]:
        """Push tug-of-war marker by ``shields`` for ``actor``; return raid notes."""
        if shields <= 0:
            return []
        notes: list[str] = []
        opp = _opponent_of(actor)
        opp_city = self.cities[opp]

        if actor == "human":
            self.military_pos = min(MILITARY_WIN_POS, self.military_pos + shields)
            if self.military_pos >= 3 and not self.military_raids_triggered["human_3"]:
                self.military_raids_triggered["human_3"] = True
                lost = min(2, opp_city.coins)
                opp_city.coins -= lost
                notes.append(f"突破 +3 掠夺星灵 {lost} 金币")
            if self.military_pos >= 6 and not self.military_raids_triggered["human_6"]:
                self.military_raids_triggered["human_6"] = True
                lost = min(5, opp_city.coins)
                opp_city.coins -= lost
                notes.append(f"突破 +6 掠夺星灵 {lost} 金币")
            if self.military_pos >= MILITARY_WIN_POS:
                self._finish(
                    "human",
                    "military_supremacy",
                    "玩家军锋直抵星灵主城（军事轨 +9），达成【军事绝杀】！",
                )
        else:
            self.military_pos = max(-MILITARY_WIN_POS, self.military_pos - shields)
            if self.military_pos <= -3 and not self.military_raids_triggered["bot_3"]:
                self.military_raids_triggered["bot_3"] = True
                lost = min(2, opp_city.coins)
                opp_city.coins -= lost
                notes.append(f"突破 -3 掠夺玩家 {lost} 金币")
            if self.military_pos <= -6 and not self.military_raids_triggered["bot_6"]:
                self.military_raids_triggered["bot_6"] = True
                lost = min(5, opp_city.coins)
                opp_city.coins -= lost
                notes.append(f"突破 -6 掠夺玩家 {lost} 金币")
            if self.military_pos <= -MILITARY_WIN_POS:
                self._finish(
                    "bot",
                    "military_supremacy",
                    "星灵大军压境直捣玩家主城（军事轨 -9），达成【军事绝杀】！",
                )
        return notes

    def _finish_turn_or_age(self, actor: Actor, *, extra_turn: bool = False) -> None:
        if self.finished:
            return

        if self._remaining_cards_in_age() == 0:
            if self.age < MAX_AGES:
                next_age = self.age + 1
                # Authentic rule: military underdog starts next Age (tie -> opponent of last actor)
                if self.military_pos > 0:
                    next_starter: Actor = "bot"
                elif self.military_pos < 0:
                    next_starter = "human"
                else:
                    next_starter = _opponent_of(actor)
                self._setup_age_pyramid(next_age)
                self.turn = next_starter
                self.phase = "drafting"
                self._push_event(
                    "system",
                    "age_start",
                    f"进入第 {next_age} 纪元！由{_actor_label(next_starter)}先手。",
                    age=next_age,
                    starter=next_starter,
                )
                self._refresh_status_text()
                return

            # End of Age III -> Civilian Victory Point Tally!
            h_vp = self.compute_vp_breakdown("human")
            b_vp = self.compute_vp_breakdown("bot")
            if h_vp["total"] > b_vp["total"]:
                self._finish(
                    "human",
                    "civilian_vp",
                    f"三纪元落幕，玩家以 {h_vp['total']} : {b_vp['total']} 总胜利点称霸双城！",
                )
            elif b_vp["total"] > h_vp["total"]:
                self._finish(
                    "bot",
                    "civilian_vp",
                    f"三纪元落幕，星灵以 {b_vp['total']} : {h_vp['total']} 总胜利点称霸双城！",
                )
            elif h_vp["blue"] > b_vp["blue"]:
                self._finish(
                    "human",
                    "civilian_vp",
                    f"总分 {h_vp['total']} 持平，玩家以更高蓝色市政分（{h_vp['blue']} : {b_vp['blue']}）胜出！",
                )
            elif b_vp["blue"] > h_vp["blue"]:
                self._finish(
                    "bot",
                    "civilian_vp",
                    f"总分 {b_vp['total']} 持平，星灵以更高蓝色市政分（{b_vp['blue']} : {h_vp['blue']}）胜出！",
                )
            else:
                self._finish(
                    "draw",
                    "civilian_vp",
                    f"三纪元战罢，双方同获 {h_vp['total']} 胜利点与 {h_vp['blue']} 市政分，旗鼓相当！",
                )
            return

        self.phase = "drafting"
        if extra_turn:
            self.turn = actor
            self._push_event(
                actor,
                "extra_turn",
                f"✨ {_actor_label(actor)}触发奇观【额外回合】，继续行动！",
            )
        else:
            self.turn = _opponent_of(actor)
        self._refresh_status_text()

    # ------------------------------------------------------------------
    # Public contract methods
    # ------------------------------------------------------------------

    def is_bot_turn(self) -> bool:
        return not self.finished and self.turn == "bot"

    def _require_available_slot(self, payload: Mapping[str, Any]) -> PyramidSlot:
        slot_id = payload.get("slot_id")
        if not isinstance(slot_id, str) or slot_id not in self._slot_map:
            raise ValueError(f"无效的金字塔槽位：{slot_id!r}")
        slot = self._slot_map[slot_id]
        if slot.taken:
            raise ValueError(f"卡牌槽位 {slot_id} 已被取走")
        if not self._is_slot_available(slot):
            raise ValueError(f"卡牌槽位 {slot_id} 仍被下层卡牌遮挡，暂不可选")
        return slot

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if actor_id not in VALID_ACTORS:
            raise ValueError(f"无效的行动方：{actor_id!r}")
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是字典对象")  # noqa: TRY004
        if self.finished:
            raise ValueError("对局已结束，无法继续操作")

        actor: Actor = actor_id  # type: ignore[assignment]
        action = str(payload.get("action") or payload.get("type") or "").strip().lower()

        if action == "resign":
            opp = _opponent_of(actor)
            self.move_count += 1
            self._finish(opp, "resign", f"{_actor_label(actor)}主动认输，{_actor_label(opp)}获胜。")
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": True,
                "winner": self.winner,
            }

        if actor != self.turn:
            raise ValueError(f"当前轮到{_actor_label(self.turn)}行动，不能由{_actor_label(actor)}操作")

        if self.phase == "choose_progress":
            if action != "choose_progress":
                raise ValueError("当前必须先执行 choose_progress 选择 1 枚星穹发展标记")
            return self._apply_choose_progress(actor, payload)

        if action == "build":
            return self._apply_build(actor, payload)
        if action == "discard":
            return self._apply_discard(actor, payload)
        if action == "build_wonder":
            return self._apply_build_wonder(actor, payload)

        raise ValueError(
            f"无效行动：{action!r}（可选 build / discard / build_wonder / choose_progress / resign）"
        )

    def _apply_build(self, actor: Actor, payload: Mapping[str, Any]) -> dict[str, Any]:
        slot = self._require_available_slot(payload)
        card = slot.card
        city = self.cities[actor]
        opp_city = self.cities[_opponent_of(actor)]

        total_cost, trade_cost = self.compute_build_cost(
            actor, card.cost_coins, card.cost_resources, is_wonder=False
        )
        if city.coins < total_cost:
            raise ValueError(
                f"金币不足：建造【{card.name}】需要 {total_cost} 金币（当前 {city.coins} 金币）"
            )

        city.coins -= total_cost
        if trade_cost > 0 and opp_city.has_token("economy"):
            opp_city.coins += trade_cost

        slot.taken = True
        flipped = self._uncover_newly_available()
        city.cards.append(card)
        self.move_count += 1

        # Apply card effects
        for res, amt in card.produces:
            city.production[res] += amt
        for disc in card.trade_discounts:
            city.trade_discounts.add(disc)

        coins_gained = card.coins_gain
        if card.guild_target and card.guild_coins_per > 0:
            coins_gained += city.guild_target_count(card.guild_target) * card.guild_coins_per
        if coins_gained > 0:
            city.coins += coins_gained

        shields_added = card.shields
        if card.color == "red" and shields_added > 0 and city.has_token("strategy"):
            shields_added += 1

        raid_notes = self._apply_military_push(actor, shields_added)

        pair_triggered = False
        if card.science and not self.finished:
            prev_cnt = city.science_counts.get(card.science, 0)
            city.science_counts[card.science] = prev_cnt + 1
            if city.distinct_science_count >= SCIENCE_WIN_SYMBOLS:
                self._finish(
                    actor,
                    "science_supremacy",
                    f"{_actor_label(actor)}集齐 {city.distinct_science_count} 种不同科技符号，达成【科技绝杀】！",
                )
            elif prev_cnt == 1 and self.available_progress_tokens:
                pair_triggered = True

        notes_str = f"（{'；'.join(raid_notes)}）" if raid_notes else ""
        ev = self._push_event(
            actor,
            "build",
            f"{_actor_label(actor)}花费 {total_cost} 金币建造了【{card.name}】{notes_str}。",
            slot_id=slot.slot_id,
            card=card.as_dict(),
            cost=total_cost,
            trade_cost=trade_cost,
            coins_gained=coins_gained,
            shields_added=shields_added,
            flipped_slots=[s.slot_id for s in flipped],
        )

        if not self.finished:
            if pair_triggered:
                self.phase = "choose_progress"
                self.turn = actor
                self._push_event(
                    actor,
                    "science_pair",
                    f"🔬 {_actor_label(actor)}集齐一对【{SCIENCE_META[card.science or '']['name']}】，可挑选 1 枚星穹发展标记！",
                    symbol=card.science,
                )
                self._refresh_status_text()
            else:
                self._finish_turn_or_age(actor, extra_turn=False)

        return {
            "ok": True,
            "action": "build",
            "actor": actor,
            "card": card.as_dict(),
            "cost": total_cost,
            "pair_triggered": pair_triggered,
            "event": ev,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_discard(self, actor: Actor, payload: Mapping[str, Any]) -> dict[str, Any]:
        slot = self._require_available_slot(payload)
        card = slot.card
        city = self.cities[actor]

        gain = 2 + city.yellow_count
        city.coins += gain
        slot.taken = True
        self.discard_pile.append(card)
        flipped = self._uncover_newly_available()
        self.move_count += 1

        ev = self._push_event(
            actor,
            "discard",
            f"{_actor_label(actor)}弃置【{card.name}】，换取 {gain} 金币（2 + {city.yellow_count} 张黄牌）。",
            slot_id=slot.slot_id,
            card=card.as_dict(),
            coins_gained=gain,
            flipped_slots=[s.slot_id for s in flipped],
        )
        self._finish_turn_or_age(actor, extra_turn=False)
        return {
            "ok": True,
            "action": "discard",
            "actor": actor,
            "card": card.as_dict(),
            "coins_gained": gain,
            "event": ev,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_build_wonder(
        self, actor: Actor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        slot = self._require_available_slot(payload)
        wonder_id = payload.get("wonder_id")
        if not isinstance(wonder_id, str) or not wonder_id:
            raise ValueError("build_wonder 需要提供目标奇观的 wonder_id")

        city = self.cities[actor]
        opp_city = self.cities[_opponent_of(actor)]
        target_wonder: PlayerWonder | None = None
        for pw in city.wonders:
            if pw.spec.wonder_id == wonder_id:
                target_wonder = pw
                break
        if target_wonder is None:
            raise ValueError(f"己方没有该奇观：{wonder_id!r}")
        if target_wonder.built:
            raise ValueError(f"奇观【{target_wonder.spec.name}】已建成")

        spec = target_wonder.spec
        total_cost, trade_cost = self.compute_build_cost(
            actor, 0, spec.cost_resources, is_wonder=True
        )
        if city.coins < total_cost:
            raise ValueError(
                f"金币不足：建造奇观【{spec.name}】需要 {total_cost} 金币（当前 {city.coins} 金币）"
            )

        city.coins -= total_cost
        if trade_cost > 0 and opp_city.has_token("economy"):
            opp_city.coins += trade_cost

        slot.taken = True
        target_wonder.built = True
        target_wonder.built_age = self.age
        flipped = self._uncover_newly_available()
        self.move_count += 1

        if spec.coins_gain > 0:
            city.coins += spec.coins_gain
        opp_lost = 0
        if spec.opp_lose_coins > 0:
            opp_lost = min(spec.opp_lose_coins, opp_city.coins)
            opp_city.coins -= opp_lost

        raid_notes = self._apply_military_push(actor, spec.shields)
        grants_extra = spec.extra_turn or city.has_token("theology")

        extra_parts: list[str] = []
        if spec.coins_gain:
            extra_parts.append(f"+{spec.coins_gain}金币")
        if opp_lost:
            extra_parts.append(f"对手-{opp_lost}金币")
        if spec.shields:
            extra_parts.append(f"+{spec.shields}盾")
        if grants_extra:
            extra_parts.append("额外回合")
        extra_parts.extend(raid_notes)
        detail = f"（{'，'.join(extra_parts)}）" if extra_parts else ""

        ev = self._push_event(
            actor,
            "build_wonder",
            f"{_actor_label(actor)}消耗【{slot.card.name}】与 {total_cost} 金币建成奇观【{spec.name}】{detail}！",
            slot_id=slot.slot_id,
            wonder=spec.as_dict(),
            cost=total_cost,
            trade_cost=trade_cost,
            extra_turn=grants_extra,
            flipped_slots=[s.slot_id for s in flipped],
        )

        if not self.finished:
            self._finish_turn_or_age(actor, extra_turn=grants_extra)

        return {
            "ok": True,
            "action": "build_wonder",
            "actor": actor,
            "wonder": spec.as_dict(),
            "cost": total_cost,
            "extra_turn": grants_extra,
            "event": ev,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_choose_progress(
        self, actor: Actor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        token_id = payload.get("token_id")
        if not isinstance(token_id, str) or not token_id:
            raise ValueError("choose_progress 需要提供 token_id")

        picked: ProgressTokenSpec | None = None
        for idx, tok in enumerate(self.available_progress_tokens):
            if tok.token_id == token_id:
                picked = self.available_progress_tokens.pop(idx)
                break
        if picked is None:
            raise ValueError(f"当前场面上没有该发展标记：{token_id!r}")

        city = self.cities[actor]
        city.progress_tokens.append(picked)
        self.move_count += 1

        if picked.token_id == "urbanism":
            city.coins += 6
        elif picked.token_id == "law":
            city.science_counts["law"] = city.science_counts.get("law", 0) + 1
            if city.distinct_science_count >= SCIENCE_WIN_SYMBOLS:
                self._finish(
                    actor,
                    "science_supremacy",
                    f"{_actor_label(actor)}凭借【星律法典】集齐 {city.distinct_science_count} 种不同科技符号，达成【科技绝杀】！",
                )

        ev = self._push_event(
            actor,
            "choose_progress",
            f"{_actor_label(actor)}选取了星穹发展标记【{picked.name}】。",
            token=picked.as_dict(),
        )

        if not self.finished:
            self._finish_turn_or_age(actor, extra_turn=False)

        return {
            "ok": True,
            "action": "choose_progress",
            "actor": actor,
            "token": picked.as_dict(),
            "event": ev,
            "finished": self.finished,
            "winner": self.winner,
        }

    # ------------------------------------------------------------------
    # Multi-Path Strategic AI (Zero-Cheat — face-up cards only!)
    # ------------------------------------------------------------------

    def _exposed_face_up_cards_if_taken(self, slot: PyramidSlot) -> list[DuelCard]:
        """Return ONLY already-face-up parent cards that taking ``slot`` would unblock."""
        exposed: list[DuelCard] = []
        for parent in self.pyramid:
            if parent.taken or not parent.face_up or slot.slot_id not in parent.blockers:
                continue
            if all(
                b_id == slot.slot_id or self._slot_map[b_id].taken
                for b_id in parent.blockers
            ):
                exposed.append(parent.card)
        return exposed

    def _human_threat_value(self, card: DuelCard) -> float:
        """How dangerous is it to let Human acquire ``card``?"""
        hum = self.cities["human"]
        threat = 0.0
        # Science Supremacy emergency!
        if card.science:
            has_sym = hum.science_counts.get(card.science, 0) > 0
            if not has_sym:
                distinct = hum.distinct_science_count
                if distinct >= SCIENCE_WIN_SYMBOLS - 1:
                    threat += 90.0  # Immediate Science Supremacy block!
                elif distinct == SCIENCE_WIN_SYMBOLS - 2:
                    threat += 18.0
                else:
                    threat += 5.0
            else:
                # Pair grants a Progress Token!
                if self.available_progress_tokens:
                    threat += 10.0
        # Military Supremacy emergency!
        if card.shields > 0:
            eff_shields = card.shields + (1 if hum.has_token("strategy") else 0)
            new_pos = self.military_pos + eff_shields
            if new_pos >= MILITARY_WIN_POS:
                threat += 95.0  # Immediate Military Supremacy block!
            elif new_pos >= 6:
                threat += 18.0 + eff_shields * 4.0
            else:
                threat += eff_shields * 3.2
        # High VP civic card
        if card.vp >= 6:
            threat += card.vp * 1.15
        return threat

    def _eval_bot_build_card(self, slot: PyramidSlot) -> float:
        card = slot.card
        bot = self.cities["bot"]
        hum = self.cities["human"]
        total_cost, trade_cost = self.compute_build_cost(
            "bot", card.cost_coins, card.cost_resources, is_wonder=False
        )
        score = 0.0

        # 1. Immediate Victory checks!
        if card.shields > 0:
            eff_shields = card.shields + (1 if bot.has_token("strategy") else 0)
            new_pos = self.military_pos - eff_shields
            if new_pos <= -MILITARY_WIN_POS:
                return 1000.0
            # Value pushing military track & crossing raid/VP thresholds
            score += eff_shields * (4.2 if self.military_pos >= 3 else 3.2)
            if self.military_pos > -3 and new_pos <= -3:
                score += 4.5
            if self.military_pos > -6 and new_pos <= -6:
                score += 8.5
            # Defend against human military push!
            if self.military_pos >= 5:
                score += eff_shields * 5.0

        if card.science:
            prev_cnt = bot.science_counts.get(card.science, 0)
            if prev_cnt == 0:
                new_distinct = bot.distinct_science_count + 1
                if new_distinct >= SCIENCE_WIN_SYMBOLS:
                    return 1000.0
                score += 6.5 + new_distinct * 3.5
            elif prev_cnt == 1 and self.available_progress_tokens:
                score += 13.0  # Progress token pair!

        # 2. Resource production (highest value in Age I & early Age II)
        if card.produces:
            age_mult = 5.5 if self.age == 1 else (3.0 if self.age == 2 else 0.5)
            for res, amt in card.produces:
                # Extra value if we currently have 0 of this resource
                scarcity = 1.4 if bot.production[res] == 0 else 0.9
                score += amt * age_mult * scarcity

        # 3. Civic & card VP
        score += card.vp * (1.35 if self.age == 1 else (1.55 if self.age == 2 else 1.85))

        # 4. Yellow cards: coins, discounts, guilds
        score += card.coins_gain * 0.75
        for disc in card.trade_discounts:
            if disc not in bot.trade_discounts:
                enemy_prod = hum.production[disc]
                score += (3.5 + enemy_prod * 1.4) * (1.2 if self.age <= 2 else 0.4)
        if card.guild_target:
            cnt = bot.guild_target_count(card.guild_target)
            score += cnt * (card.guild_vp_per * 1.8 + card.guild_coins_per * 0.6)

        # 5. Denial bonus (taking a card human desperately wants)
        score += self._human_threat_value(card) * 0.48

        # 6. Cost penalty (coins worth ~0.65-0.85, extra penalty if enemy owns Economy)
        coin_weight = 0.85 if bot.coins - total_cost <= 2 else 0.65
        score -= total_cost * coin_weight
        if trade_cost > 0 and hum.has_token("economy"):
            score -= trade_cost * 0.55

        # 7. Penalty for exposing a dangerous face-up card above to Human
        for exp in self._exposed_face_up_cards_if_taken(slot):
            score -= self._human_threat_value(exp) * 0.42

        return score

    def _eval_bot_wonder(self, slot: PyramidSlot, pw: PlayerWonder) -> float:
        spec = pw.spec
        bot = self.cities["bot"]
        hum = self.cities["human"]
        total_cost, trade_cost = self.compute_build_cost(
            "bot", 0, spec.cost_resources, is_wonder=True
        )
        score = spec.vp * 1.65 + spec.coins_gain * 0.75 + spec.opp_lose_coins * 0.6

        if spec.shields > 0:
            new_pos = self.military_pos - spec.shields
            if new_pos <= -MILITARY_WIN_POS:
                return 1000.0
            score += spec.shields * (4.5 if self.military_pos >= 4 else 3.4)

        grants_extra = spec.extra_turn or bot.has_token("theology")
        if grants_extra:
            score += 9.5  # Extra turn is huge tempo & avoids exposing cards to human!

        # Tucking a card that human wants is great denial
        score += self._human_threat_value(slot.card) * 0.55

        coin_weight = 0.85 if bot.coins - total_cost <= 2 else 0.62
        score -= total_cost * coin_weight
        if trade_cost > 0 and hum.has_token("economy"):
            score -= trade_cost * 0.55

        if not grants_extra:
            for exp in self._exposed_face_up_cards_if_taken(slot):
                score -= self._human_threat_value(exp) * 0.42

        return score

    def _eval_bot_discard(self, slot: PyramidSlot) -> float:
        bot = self.cities["bot"]
        gain = 2 + bot.yellow_count
        coin_need = 1.15 if bot.coins <= 3 else 0.65
        score = gain * coin_need
        # Hate-drafting / burying a lethal card for Human is smart!
        score += self._human_threat_value(slot.card) * 0.62
        for exp in self._exposed_face_up_cards_if_taken(slot):
            score -= self._human_threat_value(exp) * 0.42
        return score

    def _bot_choose_progress(self) -> dict[str, Any]:
        bot = self.cities["bot"]
        scored: list[tuple[float, ProgressTokenSpec]] = []
        for tok in self.available_progress_tokens:
            val = 0.0
            if tok.token_id == "law":
                if bot.distinct_science_count >= SCIENCE_WIN_SYMBOLS - 1:
                    val = 1000.0
                else:
                    val = 15.0 + bot.distinct_science_count * 3.0
            elif tok.token_id == "philosophy":
                val = 14.0
            elif tok.token_id == "urbanism":
                val = 12.5 + (3.0 if bot.coins <= 4 else 0.0)
            elif tok.token_id == "mathematics":
                val = 8.0 + (len(bot.progress_tokens) + 1) * 5.0
            elif tok.token_id == "strategy":
                val = 13.0 if self.age <= 2 else 8.0
            elif tok.token_id == "theology":
                unbuilt = sum(1 for w in bot.wonders if not w.built and not w.spec.extra_turn)
                val = 6.0 + unbuilt * 5.0
            elif tok.token_id == "economy":
                val = 11.5 if self.age <= 2 else 5.0
            elif tok.token_id == "architecture":
                unbuilt = sum(1 for w in bot.wonders if not w.built)
                val = 4.0 + unbuilt * 3.5

            if self.difficulty == "easy":
                val += self._rng.uniform(-6.0, 6.0)
            elif self.difficulty == "normal":
                val += self._rng.uniform(-1.5, 1.5)
            scored.append((val, tok))

        scored.sort(key=lambda x: x[0], reverse=True)
        return self.apply_action(
            "bot", {"action": "choose_progress", "token_id": scored[0][1].token_id}
        )

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        if self.phase == "choose_progress":
            return self._bot_choose_progress()

        bot = self.cities["bot"]
        avail = self._available_slots()
        if not avail:
            return None

        candidates: list[tuple[float, dict[str, Any]]] = []
        for slot in avail:
            # 1. Build card (if affordable)
            build_cost, _ = self.compute_build_cost(
                "bot", slot.card.cost_coins, slot.card.cost_resources, is_wonder=False
            )
            if bot.coins >= build_cost:
                val = self._eval_bot_build_card(slot)
                candidates.append((val, {"action": "build", "slot_id": slot.slot_id}))

            # 2. Build any unbuilt Wonder (if affordable)
            for pw in bot.wonders:
                if pw.built:
                    continue
                w_cost, _ = self.compute_build_cost(
                    "bot", 0, pw.spec.cost_resources, is_wonder=True
                )
                if bot.coins >= w_cost:
                    val = self._eval_bot_wonder(slot, pw)
                    candidates.append(
                        (
                            val,
                            {
                                "action": "build_wonder",
                                "slot_id": slot.slot_id,
                                "wonder_id": pw.spec.wonder_id,
                            },
                        )
                    )

            # 3. Discard for coins (always legal!)
            val = self._eval_bot_discard(slot)
            candidates.append((val, {"action": "discard", "slot_id": slot.slot_id}))

        if self.difficulty == "easy":
            # Easy bot plays mostly casually with wide noise (still catches exact 1000-pt wins occasionally)
            scored = [
                (v + self._rng.uniform(-14.0, 14.0), act) for v, act in candidates
            ]
            scored.sort(key=lambda x: x[0], reverse=True)
            chosen = scored[0][1]
        elif self.difficulty == "normal":
            scored = [
                (v + self._rng.uniform(-2.2, 2.2), act) for v, act in candidates
            ]
            scored.sort(key=lambda x: x[0], reverse=True)
            chosen = scored[0][1]
        else:
            candidates.sort(key=lambda x: x[0], reverse=True)
            best_v = candidates[0][0]
            near = [act for v, act in candidates if v >= best_v - 0.1]
            chosen = self._rng.choice(near)

        return self.apply_action("bot", chosen)

    # ------------------------------------------------------------------
    # Serialization (STRICT ZERO-LEAK!)
    # ------------------------------------------------------------------

    def get_result_summary(self) -> dict[str, Any]:
        h_vp = self.compute_vp_breakdown("human")
        b_vp = self.compute_vp_breakdown("bot")
        if self.finished:
            if self.winner == "human":
                summary = f"玩家赢得星穹双城对决（{self.win_reason}）"
            elif self.winner == "bot":
                summary = f"星灵赢得星穹双城对决（{self.win_reason}）"
            else:
                summary = f"星穹双城对决平局（双方各 {h_vp['total']} 分）"
        else:
            summary = f"第 {self.age}/{MAX_AGES} 纪元进行中（玩家 {h_vp['total']} 分 vs 星灵 {b_vp['total']} 分）"

        return {
            "game_type": self.GAME_TYPE,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "win_type": self.win_type,
            "reason": self.win_reason,
            "summary_text": summary,
            "age_reached": self.age,
            "move_count": self.move_count,
            "military_pos": self.military_pos,
            "scores": {"human": h_vp["total"], "bot": b_vp["total"]},
            "vp_breakdown": {"human": h_vp, "bot": b_vp},
        }

    def _serialize_city(self, actor: Actor) -> dict[str, Any]:
        city = self.cities[actor]
        vp_bd = self.compute_vp_breakdown(actor)
        wonders_out: list[dict[str, Any]] = []
        for pw in city.wonders:
            w_cost, w_trade = self.compute_build_cost(
                actor, 0, pw.spec.cost_resources, is_wonder=True
            )
            wonders_out.append(
                {
                    **pw.spec.as_dict(),
                    "built": pw.built,
                    "built_age": pw.built_age,
                    "build_cost": w_cost,
                    "trade_cost": w_trade,
                    "can_build": (not pw.built) and (city.coins >= w_cost),
                }
            )
        return {
            "actor_id": actor,
            "label": _actor_label(actor),
            "coins": city.coins,
            "discard_gain": 2 + city.yellow_count,
            "production": dict(city.production),
            "trade_discounts": sorted(city.trade_discounts),
            "science_counts": dict(city.science_counts),
            "distinct_science_count": city.distinct_science_count,
            "cards": [c.as_dict() for c in city.cards],
            "card_counts_by_color": {
                col: city.color_count(col) for col in COLOR_LABELS
            },
            "wonders": wonders_out,
            "built_wonders_count": city.built_wonders_count,
            "progress_tokens": [t.as_dict() for t in city.progress_tokens],
            "vp_breakdown": vp_bd,
            "total_vp": vp_bd["total"],
        }

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        viewer = viewer_id if viewer_id in VALID_ACTORS else "spectator"
        # Pricing perspective: show build costs for viewer if player, else for current active turn
        cost_actor: Actor = viewer if viewer in VALID_ACTORS else self.turn  # type: ignore[assignment]
        cost_city = self.cities[cost_actor]

        pyramid_out: list[dict[str, Any]] = []
        for slot in self.pyramid:
            if slot.taken:
                pyramid_out.append(
                    {
                        "slot_id": slot.slot_id,
                        "age": slot.age,
                        "row": slot.row,
                        "col": slot.col,
                        "x": slot.x,
                        "taken": True,
                        "face_up": False,
                        "available": False,
                        "blocked_by": [],
                        "card": None,
                        "can_build": False,
                        "build_cost": None,
                        "trade_cost": None,
                    }
                )
                continue

            rem_blockers = [b for b in slot.blockers if not self._slot_map[b].taken]
            avail = len(rem_blockers) == 0

            # STRICT ZERO-LEAK: face-down pyramid cards reveal ZERO card details before finish!
            if not slot.face_up and not self.finished:
                pyramid_out.append(
                    {
                        "slot_id": slot.slot_id,
                        "age": slot.age,
                        "row": slot.row,
                        "col": slot.col,
                        "x": slot.x,
                        "taken": False,
                        "face_up": False,
                        "available": False,
                        "blocked_by": rem_blockers,
                        "card": None,
                        "can_build": False,
                        "build_cost": None,
                        "trade_cost": None,
                    }
                )
                continue

            total_cost, trade_cost = self.compute_build_cost(
                cost_actor,
                slot.card.cost_coins,
                slot.card.cost_resources,
                is_wonder=False,
            )
            pyramid_out.append(
                {
                    "slot_id": slot.slot_id,
                    "age": slot.age,
                    "row": slot.row,
                    "col": slot.col,
                    "x": slot.x,
                    "taken": False,
                    "face_up": True,
                    "available": avail,
                    "blocked_by": rem_blockers,
                    "card": slot.card.as_dict(),
                    "can_build": avail and (cost_city.coins >= total_cost),
                    "build_cost": total_cost,
                    "trade_cost": trade_cost,
                }
            )

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "viewer_id": viewer,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "win_type": self.win_type,
            "win_reason": self.win_reason,
            "turn": self.turn,
            "is_bot_turn": self.is_bot_turn(),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "age": self.age,
            "max_ages": MAX_AGES,
            "remaining_cards": self._remaining_cards_in_age(),
            "military_pos": self.military_pos,
            "military_win_pos": MILITARY_WIN_POS,
            "science_win_symbols": SCIENCE_WIN_SYMBOLS,
            "military_raids_triggered": dict(self.military_raids_triggered),
            "pyramid": pyramid_out,
            "available_slot_ids": [s.slot_id for s in self._available_slots()],
            "available_progress_tokens": [t.as_dict() for t in self.available_progress_tokens],
            "discard_count": len(self.discard_pile),
            "resources_meta": {k: dict(v) for k, v in RESOURCE_META.items()},
            "science_meta": {k: dict(v) for k, v in SCIENCE_META.items()},
            "players": {
                "human": self._serialize_city("human"),
                "bot": self._serialize_city("bot"),
            },
            "events": list(self.events),
            "result_summary": self.get_result_summary(),
        }
