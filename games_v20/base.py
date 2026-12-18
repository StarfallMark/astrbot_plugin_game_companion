"""Shared contracts, helpers, and registry for v0.20.0 WebUI games (32 games).

This module provides:
- Pure stdlib validation and event helpers (``is_strict_int``, ``clamp_int``,
  ``push_event``, ``normalize_difficulty``).
- Runtime-checkable typing protocols (``V20DuelProtocol``, ``V20MultiProtocol``)
  defining the exact engine contract for all 20 duel/solo/coop engines and
  12 multiplayer lobby engines.
- The immutable ``V20_GAME_SPECS`` registry covering Constellations LXIII–XCIV
  with Chinese titles, subtitles, taglines, search aliases, discovery tags,
  frontend bundle names, and lazy class loaders.
"""

from __future__ import annotations

import importlib
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, ClassVar, Literal, Protocol, runtime_checkable

Difficulty = Literal["easy", "normal", "hard"]
V20GameKind = Literal["duel", "multi"]
V20GameCategory = Literal[
    "board",
    "duel_tabletop",
    "card_party",
    "arcade",
    "puzzle_party",
]

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
VALID_V20_KINDS: frozenset[str] = frozenset({"duel", "multi"})
VALID_V20_CATEGORIES: frozenset[str] = frozenset(
    {"board", "duel_tabletop", "card_party", "arcade", "puzzle_party"}
)

V20_CATEGORY_LABELS: Mapping[V20GameCategory, str] = MappingProxyType(
    {
        "board": "经典棋类",
        "duel_tabletop": "双人/策略桌游",
        "card_party": "扑克与派对卡牌",
        "arcade": "街机与竞技",
        "puzzle_party": "解谜与创意派对",
    }
)

_DIFFICULTY_ALIASES: Mapping[str, Difficulty] = MappingProxyType(
    {
        "easy": "easy",
        "e": "easy",
        "low": "easy",
        "casual": "easy",
        "简单": "easy",
        "入门": "easy",
        "轻松": "easy",
        "休闲": "easy",
        "normal": "normal",
        "n": "normal",
        "medium": "normal",
        "med": "normal",
        "standard": "normal",
        "普通": "normal",
        "中等": "normal",
        "标准": "normal",
        "hard": "hard",
        "h": "hard",
        "high": "hard",
        "expert": "hard",
        "master": "hard",
        "困难": "hard",
        "高手": "hard",
        "大师": "hard",
        "地狱": "hard",
    }
)

DEFAULT_EVENT_LIMIT = 80


# ---------------------------------------------------------------------------
# Shared Helpers
# ---------------------------------------------------------------------------


def is_strict_int(value: object) -> bool:
    """Return True iff ``value`` is an ``int`` and NOT a ``bool``."""
    return isinstance(value, int) and not isinstance(value, bool)


def clamp_int(
    value: object,
    lo: int,
    hi: int,
    default: int | None = None,
) -> int:
    """Clamp a strict integer into ``[lo, hi]``; fall back to ``default`` (or ``lo``).

    Booleans, floats, strings, and ``None`` are intentionally rejected as
    non-strict integers and yield the fallback value.
    """
    if lo > hi:
        lo, hi = hi, lo
    if is_strict_int(value):
        val = int(value)  # type: ignore[arg-type]
        if val < lo:
            return lo
        if val > hi:
            return hi
        return val
    if default is None:
        return lo
    return default


def normalize_difficulty(
    value: object,
    default: Difficulty = "normal",
) -> Difficulty:
    """Normalize difficulty inputs (English or Chinese) to ``easy|normal|hard``."""
    fallback: Difficulty = default if default in VALID_DIFFICULTIES else "normal"
    if value is None:
        return fallback
    key = str(value).strip().lower()
    if not key:
        return fallback
    return _DIFFICULTY_ALIASES.get(key, fallback)


def push_event(
    events: list[dict[str, Any]],
    kind: str,
    text: str = "",
    *,
    actor: str = "",
    extra: Mapping[str, Any] | None = None,
    limit: int = DEFAULT_EVENT_LIMIT,
    **fields: Any,
) -> dict[str, Any]:
    """Append a bounded JSON-safe event dict onto ``events`` and return it."""
    entry: dict[str, Any] = {
        "kind": str(kind or "event").strip() or "event",
        "text": str(text or "").strip(),
    }
    clean_actor = str(actor or "").strip()
    if clean_actor:
        entry["actor"] = clean_actor
    if extra is not None:
        for k, v in extra.items():
            entry[str(k)] = v
    for k, v in fields.items():
        entry[str(k)] = v
    events.append(entry)
    if limit > 0 and len(events) > limit:
        del events[:-limit]
    return entry


# ---------------------------------------------------------------------------
# Engine Typing Protocols
# ---------------------------------------------------------------------------


@runtime_checkable
class V20DuelProtocol(Protocol):
    """Contract implemented by all 20 v0.20.0 duel / solo / coop engines."""

    GAME_TYPE: ClassVar[str]
    GAME_KIND: ClassVar[str]
    TITLE_ZH: ClassVar[str]
    MIN_PLAYERS: ClassVar[int]
    MAX_PLAYERS: ClassVar[int]
    DEFAULT_PLAYERS: ClassVar[int]
    SUPPORTS_SOLO: ClassVar[bool]
    SUPPORTS_COOP: ClassVar[bool]

    difficulty: str
    mode: str
    phase: str
    finished: bool
    winner: str | None
    winner_ids: list[str]
    turn: str
    move_count: int
    status_text: str
    events: list[dict[str, Any]]

    def is_bot_turn(self) -> bool: ...

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]: ...

    def bot_step(self) -> dict[str, Any] | None: ...

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]: ...

    def get_result_summary(self) -> dict[str, Any]: ...


@runtime_checkable
class V20MultiProtocol(Protocol):
    """Contract implemented by all 12 v0.20.0 multiplayer lobby engines."""

    GAME_TYPE: ClassVar[str]
    GAME_KIND: ClassVar[str]
    TITLE_ZH: ClassVar[str]
    MIN_PLAYERS: ClassVar[int]
    MAX_PLAYERS: ClassVar[int]
    DEFAULT_PLAYERS: ClassVar[int]
    SUPPORTS_SOLO: ClassVar[bool]
    SUPPORTS_COOP: ClassVar[bool]

    difficulty: str
    mode: str
    phase: str
    finished: bool
    winner: str | None
    winner_ids: list[str]
    move_count: int
    status_text: str
    events: list[dict[str, Any]]

    def current_turn_player_id(self) -> str | None: ...

    def pending_ai_ids(self) -> list[str]: ...

    def takeover_player_as_ai(self, player_id: str) -> Any: ...

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]: ...

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None: ...

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]: ...

    def get_result_summary(self) -> dict[str, Any]: ...


# ---------------------------------------------------------------------------
# Game Specification & Registry (32 WebUI Games, LXIII - XCIV)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class V20GameSpec:
    """Immutable metadata descriptor for one v0.20.0 WebUI game."""

    game_type: str
    title_zh: str
    subtitle_zh: str
    tagline_zh: str
    kind: V20GameKind
    category: V20GameCategory
    min_players: int
    max_players: int
    default_players: int
    supports_solo: bool
    supports_coop: bool
    aliases: tuple[str, ...]
    tags: tuple[str, ...]
    module_name: str
    class_name: str
    frontend_bundle: str
    constellation_num: str
    latin_name: str

    @property
    def kicker(self) -> str:
        """Starlight Observatory constellation header matching v0.15 style."""
        return f"CONSTELLATION {self.constellation_num} · {self.latin_name}"

    def to_public_dict(self) -> dict[str, Any]:
        """Serialize metadata for catalog discovery, admin UI, and frontend."""
        return {
            "game_type": self.game_type,
            "title_zh": self.title_zh,
            "subtitle_zh": self.subtitle_zh,
            "tagline_zh": self.tagline_zh,
            "kind": self.kind,
            "category": self.category,
            "category_label": V20_CATEGORY_LABELS[self.category],
            "min_players": self.min_players,
            "max_players": self.max_players,
            "default_players": self.default_players,
            "supports_solo": self.supports_solo,
            "supports_coop": self.supports_coop,
            "aliases": list(self.aliases),
            "tags": list(self.tags),
            "module_name": self.module_name,
            "class_name": self.class_name,
            "frontend_bundle": self.frontend_bundle,
            "constellation_num": self.constellation_num,
            "latin_name": self.latin_name,
            "kicker": self.kicker,
        }


V20_GAME_SPECS: tuple[V20GameSpec, ...] = (
    # ---- Board 1 (v20_board1): LXIII - LXV ----
    V20GameSpec(
        game_type="jungle_chess",
        title_zh="斗兽棋",
        subtitle_zh="9×7 河道兽穴 · 食物链克制与狮虎跳河",
        tagline_zh="象狮虎豹狼狗猫鼠八兽争锋，鼠可下河制象、狮虎凌波跃河，直取敌营兽穴！",
        kind="duel",
        category="board",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "斗兽棋",
            "兽棋",
            "动物棋",
            "十二兽棋",
            "象狮虎豹",
            "jungle_chess",
            "jungle-chess",
            "jungle chess",
            "dou shou qi",
            "doushouqi",
        ),
        tags=("棋类", "双人", "1v1", "传统", "童年", "策略", "经典"),
        module_name="jungle_chess",
        class_name="JungleChessGame",
        frontend_bundle="v20_board1",
        constellation_num="LXIII",
        latin_name="BESTIAE ASTRORUM",
    ),
    V20GameSpec(
        game_type="dark_xiangqi",
        title_zh="象棋翻翻棋",
        subtitle_zh="4×8 暗棋半盘 · 翻子定色与隔山打炮",
        tagline_zh="三十二枚暗子随机伏盘，首翻定红黑，兵卒克帅将、炮可隔子远击，步步惊心！",
        kind="duel",
        category="board",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "象棋翻翻棋",
            "翻翻棋",
            "暗棋",
            "象棋暗棋",
            "盲棋",
            "半盘象棋",
            "台湾暗棋",
            "翻棋象棋",
            "dark_xiangqi",
            "dark-xiangqi",
            "dark xiangqi",
            "banqi",
        ),
        tags=("棋类", "双人", "1v1", "暗棋", "传统", "快节奏", "运筹"),
        module_name="dark_xiangqi",
        class_name="DarkXiangqiGame",
        frontend_bundle="v20_board1",
        constellation_num="LXIV",
        latin_name="XIANGQI UMBRAE",
    ),
    V20GameSpec(
        game_type="luzhanqi",
        title_zh="军棋",
        subtitle_zh="12×5 铁路行营 · 暗棋侦察与工兵排雷",
        tagline_zh="司令至工兵二十五子严阵以待，行营庇护、铁道奔袭、暗棋迷雾直夺敌方军旗！",
        kind="duel",
        category="board",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "军棋",
            "陆战棋",
            "军旗",
            "翻翻军棋",
            "暗棋军棋",
            "明棋军棋",
            "四国军棋",
            "luzhanqi",
            "lu-zhan-qi",
            "army chess",
            "stratego",
        ),
        tags=("棋类", "双人", "1v1", "暗棋", "军事", "策略", "童年", "经典"),
        module_name="luzhanqi",
        class_name="LuzhanqiGame",
        frontend_bundle="v20_board1",
        constellation_num="LXV",
        latin_name="STRATEGIA CASTRORUM",
    ),
    # ---- Board 2 (v20_board2): LXVI - LXIX ----
    V20GameSpec(
        game_type="chinese_checkers",
        title_zh="中国跳棋",
        subtitle_zh="121 孔六角星盘 · 2-6 人连环搭桥飞跳",
        tagline_zh="在六芒星阵中巧搭人梯一跳千里，率先将十枚星珠全数归入对角星巢即胜！",
        kind="multi",
        category="board",
        min_players=2,
        max_players=6,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "中国跳棋",
            "跳棋",
            "玻璃球跳棋",
            "六角跳棋",
            "星形跳棋",
            "弹珠跳棋",
            "chinese_checkers",
            "chinese-checkers",
            "chinese checkers",
            "halma",
        ),
        tags=("棋类", "多人", "双人", "童年", "经典", "家庭", "轻策略"),
        module_name="chinese_checkers",
        class_name="ChineseCheckersGame",
        frontend_bundle="v20_board2",
        constellation_num="LXVI",
        latin_name="STELLA SALIENS",
    ),
    V20GameSpec(
        game_type="quoridor",
        title_zh="步步为营",
        subtitle_zh="9×9 迷宫筑墙 · 封路绕行与越子借跳",
        tagline_zh="手持十道星墙步步筑垒，堵截对手去路同时保持生路畅通，先抵彼岸者称王！",
        kind="duel",
        category="board",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "步步为营",
            "围墙棋",
            "挡板棋",
            "迷宫围堵",
            "筑墙棋",
            "quoridor",
        ),
        tags=("棋类", "双人", "1v1", "抽象棋", "烧脑", "策略", "桌游"),
        module_name="quoridor",
        class_name="QuoridorGame",
        frontend_bundle="v20_board2",
        constellation_num="LXVII",
        latin_name="LABYRINTHUS VALLI",
    ),
    V20GameSpec(
        game_type="mancala",
        title_zh="播棋",
        subtitle_zh="2×6 星坑播种 · 尾子入库连动与对坑截胡",
        tagline_zh="古老智慧星石播种术，巧算落点触发额外回合与空坑反杀，满仓星石赢取胜利！",
        kind="duel",
        category="board",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "播棋",
            "播种棋",
            "非洲播棋",
            "卡拉棋",
            "分豆棋",
            "曼卡拉",
            "mancala",
            "kalah",
        ),
        tags=("棋类", "双人", "1v1", "抽象棋", "经典", "计算", "上手快"),
        module_name="mancala",
        class_name="MancalaGame",
        frontend_bundle="v20_board2",
        constellation_num="LXVIII",
        latin_name="SEMINA KALAH",
    ),
    V20GameSpec(
        game_type="dots_boxes",
        title_zh="点格棋",
        subtitle_zh="星点连线封格 · 连锁吞格与双交叉陷阱",
        tagline_zh="一笔连点成格即获额外连走，布下长链诱饵与双交叉反制，收割满盘星格！",
        kind="duel",
        category="board",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "点格棋",
            "圈地棋",
            "连点成格",
            "点线棋",
            "格子棋",
            "dots_boxes",
            "dots-boxes",
            "dots and boxes",
            "dots_and_boxes",
        ),
        tags=("棋类", "双人", "1v1", "抽象棋", "纸笔", "快节奏", "烧脑"),
        module_name="dots_boxes",
        class_name="DotsBoxesGame",
        frontend_bundle="v20_board2",
        constellation_num="LXIX",
        latin_name="PUNCTUM ET ARCA",
    ),
    # ---- Duel / Tabletop 1 (v20_duel1): LXX - LXXII ----
    V20GameSpec(
        game_type="rummikub",
        title_zh="拉密",
        subtitle_zh="106 块数字砖 · 破冰 30 分与全场拆牌重组",
        tagline_zh="以色列经典数字麻将，巧组同色顺子与异色刻子，拆解重组公共牌阵率先清空手牌！",
        kind="multi",
        category="duel_tabletop",
        min_players=2,
        max_players=4,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "拉密",
            "拉密数字牌",
            "以色列麻将",
            "数字麻将",
            "魔力桥",
            "rummikub",
            "rummy",
        ),
        tags=("桌游", "多人", "双人", "数字", "烧脑", "经典", "家庭"),
        module_name="rummikub",
        class_name="RummikubGame",
        frontend_bundle="v20_duel1",
        constellation_num="LXX",
        latin_name="TEGULAE NUMERORUM",
    ),
    V20GameSpec(
        game_type="jaipur",
        title_zh="斋浦尔",
        subtitle_zh="星市商贸博弈 · 骆驼换货与连售红利三局两胜",
        tagline_zh="掌控七张手牌上限与星驼商队，精准把握三四五连售高额红利，赢取两枚卓越之印！",
        kind="duel",
        category="duel_tabletop",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "斋浦尔",
            "斋普尔",
            "骆驼商队",
            "印度集市",
            "jaipur",
        ),
        tags=("桌游", "双人", "1v1", "双人桌游", "卡牌", "商贸", "轻策略"),
        module_name="jaipur",
        class_name="JaipurGame",
        frontend_bundle="v20_duel1",
        constellation_num="LXXI",
        latin_name="FORUM GEMMARUM",
    ),
    V20GameSpec(
        game_type="lost_cities",
        title_zh="失落的城市",
        subtitle_zh="五大遗迹探险 · 升序出牌与加倍投资豪赌",
        tagline_zh="五条古星遗迹险象环生，投资翻倍卡与 20 分启动成本交织，控弃牌稳中求胜！",
        kind="duel",
        category="duel_tabletop",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "失落的城市",
            "失落之城",
            "遗迹探险",
            "lost_cities",
            "lost-cities",
            "lost cities",
        ),
        tags=("桌游", "双人", "1v1", "双人桌游", "卡牌", "风险管理", "经典"),
        module_name="lost_cities",
        class_name="LostCitiesGame",
        frontend_bundle="v20_duel1",
        constellation_num="LXXII",
        latin_name="URBES PERDITAE",
    ),
    # ---- Duel / Tabletop 2 (v20_duel2): LXXIII - LXXV ----
    V20GameSpec(
        game_type="hanamikoji",
        title_zh="花见小路",
        subtitle_zh="七位星灵花魁 · 密藏弃二赠一分堆心理暗战",
        tagline_zh="每轮仅四枚行动令却步步诛心，借密藏与二选二分堆博弈人心，赢得花魁倾心！",
        kind="duel",
        category="duel_tabletop",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "花见小路",
            "花见",
            "星灵花魁",
            "艺伎小路",
            "hanamikoji",
        ),
        tags=("桌游", "双人", "1v1", "双人桌游", "心理博弈", "卡牌", "快节奏"),
        module_name="hanamikoji",
        class_name="HanamikojiGame",
        frontend_bundle="v20_duel2",
        constellation_num="LXXIII",
        latin_name="VIA FLORUM",
    ),
    V20GameSpec(
        game_type="yahtzee",
        title_zh="快艇骰子",
        subtitle_zh="五骰三掷 13 轮 · 上区红利与五同快艇暴击",
        tagline_zh="保留心仪骰面三掷搏出大顺、葫芦与五同快艇，冲刺上区 63 分额外红利决胜！",
        kind="duel",
        category="duel_tabletop",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "快艇骰子",
            "快艇",
            "游艇骰子",
            "五骰子",
            "雅兹骰子",
            "yahtzee",
            "yacht",
            "yacht dice",
        ),
        tags=("桌游", "双人", "1v1", "骰子", "休闲", "概率", "上手快"),
        module_name="yahtzee",
        class_name="YahtzeeGame",
        frontend_bundle="v20_duel2",
        constellation_num="LXXIV",
        latin_name="ALEA QUINTUPLEX",
    ),
    V20GameSpec(
        game_type="starlight_duel",
        title_zh="星穹双城对决",
        subtitle_zh="三纪元金字塔选牌 · 军事科技双绝杀与奇观建造",
        tagline_zh="逐层揭开星穹金字塔牌阵，在军事拔河、六大科技符号与星光奇观中开辟三条胜路！",
        kind="duel",
        category="duel_tabletop",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "星穹双城对决",
            "双城对决",
            "七大奇迹对决",
            "七大奇迹",
            "奇迹对决",
            "starlight_duel",
            "starlight-duel",
            "starlight duel",
            "7 wonders duel",
            "7wonders duel",
        ),
        tags=("桌游", "双人", "1v1", "双人桌游", "德策", "文明", "策略", "烧脑"),
        module_name="starlight_duel",
        class_name="StarlightDuelGame",
        frontend_bundle="v20_duel2",
        constellation_num="LXXV",
        latin_name="DUO IMPERIA",
    ),
    # ---- Card & Party 1 (v20_card1): LXXVI - LXXVIII ----
    V20GameSpec(
        game_type="paodekuai",
        title_zh="跑得快",
        subtitle_zh="三人 48 张快节奏 · 有大必管与报单顶大",
        tagline_zh="黑桃 3 先手疾风出牌，炸弹加分、连对飞机压制与春天翻倍，抢先甩空手牌！",
        kind="multi",
        category="card_party",
        min_players=3,
        max_players=3,
        default_players=3,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "跑得快",
            "关牌",
            "争上游",
            "锄大地",
            "paodekuai",
            "pdk",
        ),
        tags=("扑克", "卡牌", "多人", "快节奏", "国民", "经典"),
        module_name="paodekuai",
        class_name="PaodekuaiGame",
        frontend_bundle="v20_card1",
        constellation_num="LXXVI",
        latin_name="CURSUS CARTARUM",
    ),
    V20GameSpec(
        game_type="hearts",
        title_zh="红心大战",
        subtitle_zh="四人 52 张避分墩牌 · 传牌躲猪与全收猪羊变色",
        tagline_zh="开局互传三牌暗藏杀机，避开红心与 13 分黑桃 Q，或逆天改命一举全收 26 分！",
        kind="multi",
        category="card_party",
        min_players=4,
        max_players=4,
        default_players=4,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "红心大战",
            "拱猪",
            "红桃大战",
            "黑桃皇后",
            "hearts",
        ),
        tags=("扑克", "卡牌", "多人", "经典", "策略", "心理博弈"),
        module_name="hearts",
        class_name="HeartsGame",
        frontend_bundle="v20_card1",
        constellation_num="LXXVII",
        latin_name="CORDA RUBRA",
    ),
    V20GameSpec(
        game_type="sevens",
        title_zh="憋七",
        subtitle_zh="黑桃 7 起手接龙 · 控牌卡位与被迫扣牌罚分",
        tagline_zh="以四花色 7 为锚双向接龙，巧妙憋住关键点数逼迫对手扣大牌，最低罚分胜出！",
        kind="multi",
        category="card_party",
        min_players=3,
        max_players=4,
        default_players=4,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "憋七",
            "排七",
            "接竹竿七",
            "七鬼五二三",
            "接七",
            "扑克接龙",
            "sevens",
            "fan tan",
            "fantan",
        ),
        tags=("扑克", "卡牌", "多人", "轻策略", "上手快", "聚会"),
        module_name="sevens",
        class_name="SevensGame",
        frontend_bundle="v20_card1",
        constellation_num="LXXVIII",
        latin_name="SEPTEM CATENA",
    ),
    # ---- Card & Party 2 (v20_card2): LXXIX - LXXXII ----
    V20GameSpec(
        game_type="six_nimmt",
        title_zh="谁是牛头王",
        subtitle_zh="2-8 人同步暗出 · 104 张牛头牌与第六张爆雷",
        tagline_zh="全员盲选同步翻牌按升序落列，踩中第六张全行吞牛头，谁能笑到最后牛头最少！",
        kind="multi",
        category="card_party",
        min_players=2,
        max_players=8,
        default_players=4,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "谁是牛头王",
            "牛头王",
            "6nimmt",
            "6 nimmt",
            "six_nimmt",
            "six-nimmt",
            "six nimmt",
            "take 5",
            "take5",
        ),
        tags=("派对", "聚会", "卡牌", "桌游", "多人", "欢乐", "破冰"),
        module_name="six_nimmt",
        class_name="SixNimmtGame",
        frontend_bundle="v20_card2",
        constellation_num="LXXIX",
        latin_name="SEXTA CAPUT",
    ),
    V20GameSpec(
        game_type="coup",
        title_zh="政变",
        subtitle_zh="2-6 人宫廷吹牛暗战 · 质疑反制与十币强制政变",
        tagline_zh="公爵刺客船长大使伯爵夫人虚实难辨，大胆吹牛、果断质疑或反制，笑到最后掌权！",
        kind="multi",
        category="card_party",
        min_players=2,
        max_players=6,
        default_players=4,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "政变",
            "宫廷政变",
            "星穹政变",
            "政变桌游",
            "coup",
        ),
        tags=("派对", "聚会", "卡牌", "桌游", "多人", "吹牛", "心理博弈", "快节奏"),
        module_name="coup",
        class_name="CoupGame",
        frontend_bundle="v20_card2",
        constellation_num="LXXX",
        latin_name="CONIURATIO AULAE",
    ),
    V20GameSpec(
        game_type="skull",
        title_zh="骷髅玫瑰",
        subtitle_zh="2-6 人极简心理叫价 · 三玫一骷与盲翻赌胆",
        tagline_zh="暗盖玫瑰或骷髅步步叫价，最高价者须先翻己叠再挑敌牌，翻中玫瑰得胜、遇骷损牌！",
        kind="multi",
        category="card_party",
        min_players=2,
        max_players=6,
        default_players=4,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "骷髅玫瑰",
            "骷髅与玫瑰",
            "玫瑰骷髅",
            "骷髅桌游",
            "skull",
            "skull and roses",
        ),
        tags=("派对", "聚会", "桌游", "多人", "吹牛", "心理博弈", "破冰"),
        module_name="skull",
        class_name="SkullGame",
        frontend_bundle="v20_card2",
        constellation_num="LXXXI",
        latin_name="ROSA ET CALVARIA",
    ),
    V20GameSpec(
        game_type="diamant",
        title_zh="星窟探险",
        subtitle_zh="2-6 人五轮贪心探宝 · 同步抉择独吞圣物与双险归零",
        tagline_zh="深入星窟分宝石还是见好就收？独返独享圣物，贪心撞上重复陷阱则口袋全空！",
        kind="multi",
        category="card_party",
        min_players=2,
        max_players=6,
        default_players=4,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "星窟探险",
            "印加宝藏",
            "印加黄金",
            "钻石探险",
            "贪心洞窟",
            "diamant",
            "incan gold",
            "incan_gold",
        ),
        tags=("派对", "聚会", "桌游", "多人", "欢乐", "风险管理", "破冰"),
        module_name="diamant",
        class_name="DiamantGame",
        frontend_bundle="v20_card2",
        constellation_num="LXXXII",
        latin_name="SPECUS GEMMARUM",
    ),
    # ---- Arcade 1 (v20_arcade1): LXXXIII - LXXXV ----
    V20GameSpec(
        game_type="tetris_vs",
        title_zh="星穹俄罗斯方块对战",
        subtitle_zh="7-Bag 竞技对战 · T-Spin 垃圾行互攻与单人竞速",
        tagline_zh="双屏 10×20 极速消行对轰，暂存连消抵消垃圾行，挑战高强度星灵 AI 或 40 行冲刺！",
        kind="duel",
        category="arcade",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=True,
        supports_coop=False,
        aliases=(
            "星穹俄罗斯方块对战",
            "俄罗斯方块对战",
            "俄罗斯方块",
            "俄方块",
            "方块对战",
            "tetris_vs",
            "tetris-vs",
            "tetris vs",
            "tetris",
        ),
        tags=("街机", "实时", "双人", "单人", "1v1", "消除", "经典", "竞技"),
        module_name="tetris_vs",
        class_name="TetrisVsGame",
        frontend_bundle="v20_arcade1",
        constellation_num="LXXXIII",
        latin_name="TETROMINO DUALIS",
    ),
    V20GameSpec(
        game_type="air_hockey",
        title_zh="霓虹空气曲棍球",
        subtitle_zh="60fps 物理冰球台 · 7 球决胜与高速折射抽射",
        tagline_zh="霓虹光轨滑行击球，打出刁钻贴墙折射与极速抽射，率先攻入七球主宰冰台！",
        kind="duel",
        category="arcade",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "霓虹空气曲棍球",
            "空气曲棍球",
            "桌上冰球",
            "冰球对战",
            "气垫球",
            "曲棍球",
            "air_hockey",
            "air-hockey",
            "air hockey",
        ),
        tags=("街机", "实时", "物理", "反应", "双人", "1v1", "竞技", "爽快"),
        module_name="air_hockey",
        class_name="AirHockeyGame",
        frontend_bundle="v20_arcade1",
        constellation_num="LXXXIV",
        latin_name="DISCUS NEONIS",
    ),
    V20GameSpec(
        game_type="bubble_bobble",
        title_zh="星晶泡泡龙对决",
        subtitle_zh="六角蜂窝折射发射 · 悬空雪崩坠落与干扰压制",
        tagline_zh="借墙反弹精准切入六角晶阵，三连爆破引发悬空晶球大雪崩，向对手倾泻压力泡！",
        kind="duel",
        category="arcade",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=True,
        supports_coop=False,
        aliases=(
            "星晶泡泡龙对决",
            "泡泡龙对决",
            "泡泡龙",
            "泡泡射击",
            "打泡泡",
            "bubble_bobble",
            "bubble-bobble",
            "bubble bobble",
            "puzzle bobble",
            "bubble shooter",
        ),
        tags=("街机", "消除", "弹射", "双人", "单人", "1v1", "休闲", "解压"),
        module_name="bubble_bobble",
        class_name="BubbleBobbleGame",
        frontend_bundle="v20_arcade1",
        constellation_num="LXXXV",
        latin_name="BULLAE CRYSTALLI",
    ),
    # ---- Arcade 2 (v20_arcade2): LXXXVI - LXXXIX ----
    V20GameSpec(
        game_type="match3_duel",
        title_zh="星穹三消对战",
        subtitle_zh="8×8 共享宝石盘 · 四消连动与星灵技能攻防",
        tagline_zh="消除星焰星盾星泉星露实时对攻，四连触发额外回合，积蓄法力释放新星爆破绝杀！",
        kind="duel",
        category="arcade",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "星穹三消对战",
            "三消对战",
            "宝石三消",
            "消消乐对战",
            "星穹消消乐",
            "三消",
            "消消乐",
            "match3_duel",
            "match3-duel",
            "match3 duel",
            "match3",
            "puzzle quest",
        ),
        tags=("街机", "消除", "双人", "1v1", "RPG", "轻策略", "解压"),
        module_name="match3_duel",
        class_name="Match3DuelGame",
        frontend_bundle="v20_arcade2",
        constellation_num="LXXXVI",
        latin_name="GEMMAE BELLUM",
    ),
    V20GameSpec(
        game_type="neon_snake",
        title_zh="光轮贪吃蛇",
        subtitle_zh="20×16 霓虹光轨场 · 五局三胜抢食星果与围堵封杀",
        tagline_zh="同步驰骋光轮竞技场，抢食黄金星果加速成长，用光尾编织死角令对手无路可逃！",
        kind="duel",
        category="arcade",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "光轮贪吃蛇",
            "贪吃蛇对战",
            "霓虹贪吃蛇",
            "贪吃蛇",
            "光轮摩托",
            "tron",
            "neon_snake",
            "neon-snake",
            "neon snake",
            "snake",
        ),
        tags=("街机", "双人", "1v1", "实时", "反应", "经典", "竞技"),
        module_name="neon_snake",
        class_name="NeonSnakeGame",
        frontend_bundle="v20_arcade2",
        constellation_num="LXXXVII",
        latin_name="SERPENS LUCIS",
    ),
    V20GameSpec(
        game_type="starlight_zuma",
        title_zh="星轨祖玛",
        subtitle_zh="螺旋星轨发射 · 磁吸回退连锁与黑洞阻击",
        tagline_zh="瞄准奔向黑洞的星珠长链精准嵌射，触发磁吸回退连环爆破，守卫星穹或对决高分！",
        kind="duel",
        category="arcade",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=True,
        supports_coop=False,
        aliases=(
            "星轨祖玛",
            "星光祖玛",
            "祖玛",
            "祖玛消除",
            "星珠祖玛",
            "starlight_zuma",
            "starlight-zuma",
            "starlight zuma",
            "zuma",
        ),
        tags=("街机", "消除", "弹珠", "双人", "单人", "1v1", "解压", "经典"),
        module_name="starlight_zuma",
        class_name="StarlightZumaGame",
        frontend_bundle="v20_arcade2",
        constellation_num="LXXXVIII",
        latin_name="ORBITA ZUMA",
    ),
    V20GameSpec(
        game_type="memory_duel",
        title_zh="技能记忆翻牌",
        subtitle_zh="6×6 十八星象配对 · 连击加分与星视乱流战术卡",
        tagline_zh="连翻配对赢取额外回合与连击红利，巧用星视偷窥、星云洗牌和双倍星辉智胜 AI！",
        kind="duel",
        category="arcade",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "技能记忆翻牌",
            "记忆翻牌",
            "记忆翻牌对战",
            "翻牌配对",
            "对对碰",
            "连连翻",
            "memory_duel",
            "memory-duel",
            "memory duel",
            "memory match",
        ),
        tags=("街机", "记忆", "双人", "1v1", "休闲", "轻策略", "上手快"),
        module_name="memory_duel",
        class_name="MemoryDuelGame",
        frontend_bundle="v20_arcade2",
        constellation_num="LXXXIX",
        latin_name="MEMORIA ASTRORUM",
    ),
    # ---- Puzzle & Coop (v20_puzzle): XC - XCII ----
    V20GameSpec(
        game_type="handle_idiom",
        title_zh="汉兜成语",
        subtitle_zh="汉字声韵调四维推理 · 10 步竞速与单人猜词",
        tagline_zh="四字成语融合字形、声母、韵母与声调四维提示，抽丝剥茧抢先于星灵前破解谜底！",
        kind="duel",
        category="puzzle_party",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=True,
        supports_coop=False,
        aliases=(
            "汉兜成语",
            "汉兜",
            "汉字wordle",
            "成语wordle",
            "猜成语",
            "拼音猜成语",
            "四字成语推理",
            "handle_idiom",
            "handle-idiom",
            "handle idiom",
            "handle",
            "wordle",
        ),
        tags=("解谜", "文字", "成语", "推理", "双人", "单人", "1v1", "烧脑"),
        module_name="handle_idiom",
        class_name="HandleIdiomGame",
        frontend_bundle="v20_puzzle",
        constellation_num="XC",
        latin_name="VERBUM QUADRATUM",
    ),
    V20GameSpec(
        game_type="nonogram",
        title_zh="星图数织",
        subtitle_zh="行列数字逻辑绘图 · 竞速双人协作与像素星画",
        tagline_zh="依据行列数字线索严密推理填色，在 5×5 至 10×10 网格中一点点点亮像素星象图！",
        kind="duel",
        category="puzzle_party",
        min_players=1,
        max_players=2,
        default_players=2,
        supports_solo=True,
        supports_coop=True,
        aliases=(
            "星图数织",
            "数织",
            "逻辑绘图",
            "绘图方块",
            "像素填色",
            "nonogram",
            "picross",
            "griddlers",
        ),
        tags=("解谜", "像素", "推理", "单人", "双人", "合作", "协作", "休闲"),
        module_name="nonogram",
        class_name="NonogramGame",
        frontend_bundle="v20_puzzle",
        constellation_num="XCI",
        latin_name="PICTURA NUMERORUM",
    ),
    V20GameSpec(
        game_type="mirror_escape",
        title_zh="星穹镜像密室",
        subtitle_zh="双人非对称协作解谜 · 领航图纸与操作机关三关逃生",
        tagline_zh="一人手握星图蓝图、一人直面机关面板，全靠沟通默契连破符文锁、棱镜阵与引力仪！",
        kind="multi",
        category="puzzle_party",
        min_players=2,
        max_players=2,
        default_players=2,
        supports_solo=False,
        supports_coop=True,
        aliases=(
            "星穹镜像密室",
            "镜像密室",
            "双人密室",
            "双人密室逃脱",
            "密室逃脱",
            "合作密室",
            "mirror_escape",
            "mirror-escape",
            "mirror escape",
            "we were here",
        ),
        tags=("解谜", "密室", "逃生", "合作", "协作", "双人", "高互动", "默契"),
        module_name="mirror_escape",
        class_name="MirrorEscapeGame",
        frontend_bundle="v20_puzzle",
        constellation_num="XCII",
        latin_name="SPECULUM ARCANA",
    ),
    # ---- Creative Party (v20_party): XCIII - XCIV ----
    V20GameSpec(
        game_type="fake_artist",
        title_zh="伪装画家",
        subtitle_zh="3-6 人一笔共画推理 · 揪出不知题词的潜伏画师",
        tagline_zh="每人每轮仅落一笔共绘主题，混迹其中的伪装画家全凭临场脑补，投票揪出还是逆转猜词？",
        kind="multi",
        category="puzzle_party",
        min_players=3,
        max_players=6,
        default_players=4,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "伪装画家",
            "假画家",
            "纽约伪装画家",
            "一笔共画",
            "卧底画师",
            "画画卧底",
            "fake_artist",
            "fake-artist",
            "fake artist",
        ),
        tags=("派对", "聚会", "画画", "涂鸦", "推理", "多人", "欢乐", "创意"),
        module_name="fake_artist",
        class_name="FakeArtistGame",
        frontend_bundle="v20_party",
        constellation_num="XCIII",
        latin_name="PICTOR FALSUS",
    ),
    V20GameSpec(
        game_type="starlight_dixit",
        title_zh="星穹画语",
        subtitle_zh="3-6 人 64 张星象意境牌 · 诗意线索与混淆视听投票",
        tagline_zh="讲述者以半明半暗的诗意线索点题，众人暗投迷惑牌搅局，恰到好处的共鸣方能高分！",
        kind="multi",
        category="puzzle_party",
        min_players=3,
        max_players=6,
        default_players=4,
        supports_solo=False,
        supports_coop=False,
        aliases=(
            "星穹画语",
            "画语",
            "只言片语",
            "说书人",
            "妙语说书人",
            "迪克西特",
            "starlight_dixit",
            "starlight-dixit",
            "starlight dixit",
            "dixit",
        ),
        tags=("派对", "聚会", "脑洞", "创意", "卡牌", "桌游", "多人", "治愈"),
        module_name="starlight_dixit",
        class_name="StarlightDixitGame",
        frontend_bundle="v20_party",
        constellation_num="XCIV",
        latin_name="FABULA IMAGINUM",
    ),
)

V20_SPECS_BY_TYPE: Mapping[str, V20GameSpec] = MappingProxyType(
    {spec.game_type: spec for spec in V20_GAME_SPECS}
)
V20_DUEL_GAMES: tuple[str, ...] = tuple(
    spec.game_type for spec in V20_GAME_SPECS if spec.kind == "duel"
)
V20_MULTI_GAMES: tuple[str, ...] = tuple(
    spec.game_type for spec in V20_GAME_SPECS if spec.kind == "multi"
)
V20_ALL_GAMES: tuple[str, ...] = tuple(spec.game_type for spec in V20_GAME_SPECS)

V20_FRONTEND_BUNDLES: tuple[str, ...] = tuple(
    dict.fromkeys(spec.frontend_bundle for spec in V20_GAME_SPECS)
)

V20_ALIAS_MAP: Mapping[str, str] = MappingProxyType(
    {
        alias.strip().lower(): spec.game_type
        for spec in V20_GAME_SPECS
        for alias in (spec.game_type, spec.title_zh, *spec.aliases)
        if alias and alias.strip()
    }
)

_CLASS_NAME_TO_TYPE: Mapping[str, str] = MappingProxyType(
    {spec.class_name: spec.game_type for spec in V20_GAME_SPECS}
)

_CLASS_CACHE: dict[str, type[Any]] = {}


def get_v20_spec(game_type: str) -> V20GameSpec | None:
    """Look up a ``V20GameSpec`` by canonical ``game_type`` or alias."""
    key = str(game_type or "").strip().lower()
    if not key:
        return None
    direct = V20_SPECS_BY_TYPE.get(key)
    if direct is not None:
        return direct
    mapped = V20_ALIAS_MAP.get(key)
    return V20_SPECS_BY_TYPE.get(mapped) if mapped else None


def clear_v20_class_cache() -> None:
    """Clear the lazy game-class cache (primarily for tests/reloads)."""
    _CLASS_CACHE.clear()


def load_v20_game_class(game_type: str) -> type[Any]:
    """Lazily import and return the engine class for ``game_type``.

    Raises ``ValueError`` if ``game_type`` is not a registered v0.20 game,
    or ``ImportError`` / ``AttributeError`` if the game module is unavailable.
    """
    key = str(game_type or "").strip()
    spec = V20_SPECS_BY_TYPE.get(key)
    if spec is None:
        raise ValueError(f"未知的 v0.20.0 游戏类型：{game_type}")
    cached = _CLASS_CACHE.get(key)
    if cached is not None:
        return cached
    pkg = __package__ or "games_v20"
    mod_target = (
        spec.module_name
        if spec.module_name.startswith(".")
        else f".{spec.module_name}"
    )
    module = importlib.import_module(mod_target, package=pkg)
    cls = getattr(module, spec.class_name)
    _CLASS_CACHE[key] = cls
    return cls


def all_v20_game_classes(*, strict: bool = False) -> dict[str, type[Any]]:
    """Return ``{game_type: EngineClass}`` for all loadable v0.20 engines.

    When ``strict=False`` (default), modules that have not been written yet
    are skipped cleanly; real import errors inside an existing module still
    propagate. When ``strict=True``, every registered engine must load.
    """
    pkg = __package__ or "games_v20"
    loaded: dict[str, type[Any]] = {}
    for spec in V20_GAME_SPECS:
        expected_fqn = f"{pkg}.{spec.module_name}"
        try:
            loaded[spec.game_type] = load_v20_game_class(spec.game_type)
        except ModuleNotFoundError as exc:
            if not strict and exc.name in {expected_fqn, spec.module_name}:
                continue
            raise
    return loaded


def v20_duel_game_classes(*, strict: bool = False) -> tuple[type[Any], ...]:
    """Return a tuple of loaded v0.20 duel/solo/coop engine classes."""
    classes = all_v20_game_classes(strict=strict)
    return tuple(classes[gt] for gt in V20_DUEL_GAMES if gt in classes)


def v20_multi_game_classes(*, strict: bool = False) -> tuple[type[Any], ...]:
    """Return a tuple of loaded v0.20 multiplayer lobby engine classes."""
    classes = all_v20_game_classes(strict=strict)
    return tuple(classes[gt] for gt in V20_MULTI_GAMES if gt in classes)


def search_v20_specs(
    query: str = "",
    *,
    category: str = "",
    kind: str = "",
    tag: str = "",
    solo_only: bool = False,
    coop_only: bool = False,
) -> list[V20GameSpec]:
    """Filter ``V20_GAME_SPECS`` by query text, category, kind, tag, or mode."""
    q = str(query or "").strip().lower()
    cat = str(category or "").strip().lower()
    k = str(kind or "").strip().lower()
    t = str(tag or "").strip().lower()
    results: list[V20GameSpec] = []
    for spec in V20_GAME_SPECS:
        if cat and spec.category != cat:
            continue
        if k and spec.kind != k:
            continue
        if solo_only and not spec.supports_solo:
            continue
        if coop_only and not spec.supports_coop:
            continue
        if t and not any(t in tg.lower() for tg in spec.tags):
            continue
        if q:
            haystack = " ".join(
                (
                    spec.game_type,
                    spec.title_zh,
                    spec.subtitle_zh,
                    spec.tagline_zh,
                    spec.latin_name,
                    V20_CATEGORY_LABELS[spec.category],
                    *spec.aliases,
                    *spec.tags,
                )
            ).lower()
            if q not in haystack:
                continue
        results.append(spec)
    return results


__all__ = [
    "DEFAULT_EVENT_LIMIT",
    "Difficulty",
    "VALID_DIFFICULTIES",
    "VALID_V20_CATEGORIES",
    "VALID_V20_KINDS",
    "V20DuelProtocol",
    "V20GameCategory",
    "V20GameKind",
    "V20GameSpec",
    "V20MultiProtocol",
    "V20_ALIAS_MAP",
    "V20_ALL_GAMES",
    "V20_CATEGORY_LABELS",
    "V20_DUEL_GAMES",
    "V20_FRONTEND_BUNDLES",
    "V20_GAME_SPECS",
    "V20_MULTI_GAMES",
    "V20_SPECS_BY_TYPE",
    "all_v20_game_classes",
    "clamp_int",
    "clear_v20_class_cache",
    "get_v20_spec",
    "is_strict_int",
    "load_v20_game_class",
    "normalize_difficulty",
    "push_event",
    "search_v20_specs",
    "v20_duel_game_classes",
    "v20_multi_game_classes",
]
