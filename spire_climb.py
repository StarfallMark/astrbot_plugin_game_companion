from __future__ import annotations

import random
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

Difficulty = Literal["easy", "normal", "hard"]
SpireMode = Literal["solo", "coop"]
SpirePhase = Literal[
    "map",
    "combat",
    "reward",
    "campfire",
    "shop",
    "event",
    "finished",
]
NodeKind = Literal["battle", "elite", "campfire", "shop", "event", "boss"]
CardKind = Literal["attack", "skill", "power"]
CardRarity = Literal["starter", "common", "uncommon", "rare"]
TargetMode = Literal["single_enemy", "all_enemies", "self"]

VALID_MODES: frozenset[str] = frozenset({"solo", "coop"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

TOTAL_ACTS = 3
FLOORS_PER_ACT = 4
TOTAL_FLOORS = TOTAL_ACTS * FLOORS_PER_ACT
BASE_MAX_ENERGY = 3
BASE_HAND_DRAW = 5
MAX_HAND_SIZE = 10
STARTING_GOLD = 100
SKIP_REWARD_GOLD = 10
SHOP_HEAL_BASE_PRICE = 40

ACT_NAMES: dict[int, str] = {
    1: "星尘外环",
    2: "日蚀回廊",
    3: "虚空星巅",
}

NODE_LABELS: dict[NodeKind, tuple[str, str]] = {
    "battle": ("星域遭遇", "击败敌人获取金币与卡牌奖励"),
    "elite": ("星穹精英", "强敌阻路 · 必掉 1 件星穹遗物"),
    "campfire": ("星火营地", "休整回复 30% 生命，或强化 1 张卡牌"),
    "shop": ("星港商栈", "消耗金币购入强力卡牌、遗物或星露治疗"),
    "event": ("星海奇遇", "未知星域事件 · 抉择机遇与代价"),
    "boss": ("星域首领", "击败首领迈入下一星域"),
}

DIFFICULTY_CONFIG: dict[Difficulty, dict[str, Any]] = {
    "easy": {
        "player_max_hp": 80,
        "enemy_hp_mult": 0.82,
        "enemy_dmg_delta": -1,
    },
    "normal": {
        "player_max_hp": 72,
        "enemy_hp_mult": 1.0,
        "enemy_dmg_delta": 0,
    },
    "hard": {
        "player_max_hp": 66,
        "enemy_hp_mult": 1.22,
        "enemy_dmg_delta": 2,
    },
}

COOP_ENEMY_HP_MULT = 1.15


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


# ---------------------------------------------------------------------------
# 24 Distinct Starlight Cards (All with Upgraded '+' Versions)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CardSpec:
    """Static blueprint for a Starlight deckbuilder card."""

    card_id: str
    name: str
    kind: CardKind
    rarity: CardRarity
    target_mode: TargetMode
    cost: int
    upgraded_cost: int
    damage: int = 0
    upgraded_damage: int = 0
    hits: int = 1
    upgraded_hits: int = 1
    block: int = 0
    upgraded_block: int = 0
    draw: int = 0
    upgraded_draw: int = 0
    energy_gain: int = 0
    upgraded_energy_gain: int = 0
    heal: int = 0
    upgraded_heal: int = 0
    vulnerable: int = 0
    upgraded_vulnerable: int = 0
    weak: int = 0
    upgraded_weak: int = 0
    strength_gain: int = 0
    upgraded_strength_gain: int = 0
    dexterity_gain: int = 0
    upgraded_dexterity_gain: int = 0
    end_turn_block: int = 0
    upgraded_end_turn_block: int = 0
    turn_energy_bonus: int = 0
    upgraded_turn_energy_bonus: int = 0
    turn_draw_bonus: int = 0
    upgraded_turn_draw_bonus: int = 0
    attack_block_bonus: int = 0
    upgraded_attack_block_bonus: int = 0
    skill_bonus_damage: int = 0
    upgraded_skill_bonus_damage: int = 0
    block_as_damage: bool = False
    exhaust: bool = False
    desc_base: str = ""
    desc_upgraded: str = ""

    def effective_cost(self, upgraded: bool) -> int:
        return self.upgraded_cost if upgraded else self.cost

    def effective_desc(self, upgraded: bool) -> str:
        return self.desc_upgraded if upgraded else self.desc_base


CARD_SPECS: tuple[CardSpec, ...] = (
    # --- Starter (2) ---
    CardSpec(
        card_id="strike",
        name="星辉打击",
        kind="attack",
        rarity="starter",
        target_mode="single_enemy",
        cost=1,
        upgraded_cost=1,
        damage=6,
        upgraded_damage=9,
        desc_base="对目标造成 6 点伤害。",
        desc_upgraded="对目标造成 9 点伤害。",
    ),
    CardSpec(
        card_id="defend",
        name="观测壁垒",
        kind="skill",
        rarity="starter",
        target_mode="self",
        cost=1,
        upgraded_cost=1,
        block=5,
        upgraded_block=8,
        desc_base="获得 5 点格挡。",
        desc_upgraded="获得 8 点格挡。",
    ),
    # --- Common (8) ---
    CardSpec(
        card_id="star_lance",
        name="星枪突刺",
        kind="attack",
        rarity="common",
        target_mode="single_enemy",
        cost=1,
        upgraded_cost=1,
        damage=8,
        upgraded_damage=11,
        vulnerable=2,
        upgraded_vulnerable=3,
        desc_base="造成 8 点伤害，施加 2 层易伤。",
        desc_upgraded="造成 11 点伤害，施加 3 层易伤。",
    ),
    CardSpec(
        card_id="aegis_ward",
        name="星盾护佑",
        kind="skill",
        rarity="common",
        target_mode="self",
        cost=1,
        upgraded_cost=1,
        block=7,
        upgraded_block=10,
        draw=1,
        upgraded_draw=1,
        desc_base="获得 7 点格挡，抽 1 张牌。",
        desc_upgraded="获得 10 点格挡，抽 1 张牌。",
    ),
    CardSpec(
        card_id="quasar_bolt",
        name="类星体射线",
        kind="attack",
        rarity="common",
        target_mode="single_enemy",
        cost=1,
        upgraded_cost=1,
        damage=9,
        upgraded_damage=12,
        skill_bonus_damage=4,
        upgraded_skill_bonus_damage=6,
        desc_base="造成 9 点伤害；若本回合打过技能牌，额外 +4 伤害。",
        desc_upgraded="造成 12 点伤害；若本回合打过技能牌，额外 +6 伤害。",
    ),
    CardSpec(
        card_id="comet_sweep",
        name="彗尾横扫",
        kind="attack",
        rarity="common",
        target_mode="all_enemies",
        cost=1,
        upgraded_cost=1,
        damage=7,
        upgraded_damage=10,
        desc_base="对所有敌人造成 7 点伤害。",
        desc_upgraded="对所有敌人造成 10 点伤害。",
    ),
    CardSpec(
        card_id="nebula_veil",
        name="星云护幕",
        kind="skill",
        rarity="common",
        target_mode="self",
        cost=1,
        upgraded_cost=1,
        block=6,
        upgraded_block=9,
        weak=1,
        upgraded_weak=2,
        desc_base="获得 6 点格挡，对所有敌人施加 1 层虚弱。",
        desc_upgraded="获得 9 点格挡，对所有敌人施加 2 层虚弱。",
    ),
    CardSpec(
        card_id="pulse_charge",
        name="脉冲充能",
        kind="skill",
        rarity="common",
        target_mode="self",
        cost=0,
        upgraded_cost=0,
        energy_gain=1,
        upgraded_energy_gain=2,
        draw=1,
        upgraded_draw=1,
        exhaust=True,
        desc_base="获得 1 点能量，抽 1 张牌。（消耗）",
        desc_upgraded="获得 2 点能量，抽 1 张牌。（消耗）",
    ),
    CardSpec(
        card_id="void_slash",
        name="虚空斩击",
        kind="attack",
        rarity="common",
        target_mode="single_enemy",
        cost=1,
        upgraded_cost=1,
        damage=7,
        upgraded_damage=10,
        block=4,
        upgraded_block=6,
        desc_base="造成 7 点伤害，获得 4 点格挡。",
        desc_upgraded="造成 10 点伤害，获得 6 点格挡。",
    ),
    CardSpec(
        card_id="gravity_crush",
        name="引力碾压",
        kind="attack",
        rarity="common",
        target_mode="single_enemy",
        cost=2,
        upgraded_cost=2,
        damage=14,
        upgraded_damage=19,
        weak=2,
        upgraded_weak=3,
        desc_base="造成 14 点伤害，施加 2 层虚弱。",
        desc_upgraded="造成 19 点伤害，施加 3 层虚弱。",
    ),
    # --- Uncommon (8) ---
    CardSpec(
        card_id="meteor_rain",
        name="陨石雨",
        kind="attack",
        rarity="uncommon",
        target_mode="all_enemies",
        cost=2,
        upgraded_cost=2,
        damage=6,
        upgraded_damage=9,
        hits=2,
        upgraded_hits=2,
        desc_base="对所有敌人造成 2 段各 6 点伤害。",
        desc_upgraded="对所有敌人造成 2 段各 9 点伤害。",
    ),
    CardSpec(
        card_id="quantum_combo",
        name="量子连击",
        kind="attack",
        rarity="uncommon",
        target_mode="single_enemy",
        cost=1,
        upgraded_cost=1,
        damage=3,
        upgraded_damage=3,
        hits=3,
        upgraded_hits=4,
        desc_base="连续造成 3 段各 3 点伤害（每段均享力量加成）。",
        desc_upgraded="连续造成 4 段各 3 点伤害（每段均享力量加成）。",
    ),
    CardSpec(
        card_id="eclipse_drain",
        name="虚空虹吸",
        kind="attack",
        rarity="uncommon",
        target_mode="single_enemy",
        cost=2,
        upgraded_cost=2,
        damage=10,
        upgraded_damage=14,
        heal=5,
        upgraded_heal=7,
        desc_base="造成 10 点伤害，回复 5 点生命。",
        desc_upgraded="造成 14 点伤害，回复 7 点生命。",
    ),
    CardSpec(
        card_id="astral_surge",
        name="星界涌动",
        kind="skill",
        rarity="uncommon",
        target_mode="self",
        cost=1,
        upgraded_cost=1,
        draw=3,
        upgraded_draw=4,
        desc_base="抽 3 张牌。",
        desc_upgraded="抽 4 张牌。",
    ),
    CardSpec(
        card_id="starlight_fortress",
        name="星穹壁垒",
        kind="skill",
        rarity="uncommon",
        target_mode="self",
        cost=2,
        upgraded_cost=2,
        block=15,
        upgraded_block=20,
        desc_base="获得 15 点格挡。",
        desc_upgraded="获得 20 点格挡。",
    ),
    CardSpec(
        card_id="solar_flare",
        name="耀斑灼烧",
        kind="attack",
        rarity="uncommon",
        target_mode="all_enemies",
        cost=1,
        upgraded_cost=1,
        damage=6,
        upgraded_damage=9,
        vulnerable=2,
        upgraded_vulnerable=3,
        desc_base="对所有敌人造成 6 点伤害并施加 2 层易伤。",
        desc_upgraded="对所有敌人造成 9 点伤害并施加 3 层易伤。",
    ),
    CardSpec(
        card_id="cosmic_focus",
        name="宇宙专注",
        kind="power",
        rarity="uncommon",
        target_mode="self",
        cost=1,
        upgraded_cost=1,
        strength_gain=2,
        upgraded_strength_gain=3,
        desc_base="能力：本场战斗获得 +2 力量。",
        desc_upgraded="能力：本场战斗获得 +3 力量。",
    ),
    CardSpec(
        card_id="orbital_shield",
        name="轨道护盾",
        kind="power",
        rarity="uncommon",
        target_mode="self",
        cost=1,
        upgraded_cost=1,
        dexterity_gain=2,
        upgraded_dexterity_gain=3,
        end_turn_block=3,
        upgraded_end_turn_block=5,
        desc_base="能力：本场战斗获得 +2 敏捷，每回合结束自动 +3 格挡。",
        desc_upgraded="能力：本场战斗获得 +3 敏捷，每回合结束自动 +5 格挡。",
    ),
    # --- Rare (6) ---
    CardSpec(
        card_id="nova_burst",
        name="超新星爆发",
        kind="attack",
        rarity="rare",
        target_mode="all_enemies",
        cost=3,
        upgraded_cost=2,
        damage=24,
        upgraded_damage=28,
        vulnerable=2,
        upgraded_vulnerable=3,
        desc_base="对所有敌人造成 24 点巨额伤害，施加 2 层易伤。",
        desc_upgraded="对所有敌人造成 28 点巨额伤害，施加 3 层易伤。",
    ),
    CardSpec(
        card_id="time_fold",
        name="时间折叠",
        kind="skill",
        rarity="rare",
        target_mode="self",
        cost=1,
        upgraded_cost=0,
        energy_gain=2,
        upgraded_energy_gain=2,
        draw=2,
        upgraded_draw=3,
        exhaust=True,
        desc_base="获得 2 点能量，抽 2 张牌。（消耗）",
        desc_upgraded="0 费获得 2 点能量，抽 3 张牌。（消耗）",
    ),
    CardSpec(
        card_id="celestial_wrath",
        name="天穹神罚",
        kind="attack",
        rarity="rare",
        target_mode="single_enemy",
        cost=2,
        upgraded_cost=2,
        damage=16,
        upgraded_damage=22,
        block_as_damage=True,
        desc_base="造成 16 点伤害，并附加等同于当前格挡值的额外伤害。",
        desc_upgraded="造成 22 点伤害，并附加等同于当前格挡值的额外伤害。",
    ),
    CardSpec(
        card_id="starlight_sanctuary",
        name="星光圣域",
        kind="skill",
        rarity="rare",
        target_mode="self",
        cost=2,
        upgraded_cost=2,
        block=14,
        upgraded_block=18,
        heal=6,
        upgraded_heal=9,
        exhaust=True,
        desc_base="获得 14 点格挡，回复 6 点生命。（消耗）",
        desc_upgraded="获得 18 点格挡，回复 9 点生命。（消耗）",
    ),
    CardSpec(
        card_id="singularity_core",
        name="奇点核心",
        kind="power",
        rarity="rare",
        target_mode="self",
        cost=2,
        upgraded_cost=1,
        turn_energy_bonus=1,
        upgraded_turn_energy_bonus=1,
        turn_draw_bonus=1,
        upgraded_turn_draw_bonus=1,
        desc_base="能力：本场战斗每回合开始额外获得 +1 能量并多抽 1 张牌。",
        desc_upgraded="能力：1 费启动，每回合开始额外获得 +1 能量并多抽 1 张牌。",
    ),
    CardSpec(
        card_id="astral_echo",
        name="星穹回响",
        kind="power",
        rarity="rare",
        target_mode="self",
        cost=1,
        upgraded_cost=1,
        attack_block_bonus=3,
        upgraded_attack_block_bonus=5,
        desc_base="能力：本场战斗每打出 1 张攻击牌，自动获得 3 点格挡。",
        desc_upgraded="能力：本场战斗每打出 1 张攻击牌，自动获得 5 点格挡。",
    ),
)

CARD_CATALOG: dict[str, CardSpec] = {c.card_id: c for c in CARD_SPECS}
REWARD_POOL_COMMON: tuple[str, ...] = tuple(
    c.card_id for c in CARD_SPECS if c.rarity == "common"
)
REWARD_POOL_UNCOMMON: tuple[str, ...] = tuple(
    c.card_id for c in CARD_SPECS if c.rarity == "uncommon"
)
REWARD_POOL_RARE: tuple[str, ...] = tuple(
    c.card_id for c in CARD_SPECS if c.rarity == "rare"
)

STARTER_DECK_IDS: tuple[str, ...] = (
    "strike",
    "strike",
    "strike",
    "strike",
    "defend",
    "defend",
    "defend",
    "defend",
    "star_lance",
    "aegis_ward",
)

CARD_BASE_PRICES: dict[CardRarity, int] = {
    "starter": 35,
    "common": 45,
    "uncommon": 70,
    "rare": 105,
}


# ---------------------------------------------------------------------------
# 12 Distinct Starlight Relics (All with Real Mechanical Hooks)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RelicSpec:
    """Static blueprint for a Starlight relic."""

    relic_id: str
    name: str
    rarity: Literal["starter", "common", "uncommon", "rare"]
    icon: str
    shop_price: int
    desc: str


RELIC_SPECS: tuple[RelicSpec, ...] = (
    RelicSpec(
        relic_id="brass_astrolabe",
        name="黄铜星盘",
        rarity="starter",
        icon="🧭",
        shop_price=95,
        desc="每场战斗第 1 回合获得 +1 点额外能量。",
    ),
    RelicSpec(
        relic_id="starlight_lens",
        name="星光透镜",
        rarity="common",
        icon="🔭",
        shop_price=105,
        desc="每回合开始额外抽 1 张牌。",
    ),
    RelicSpec(
        relic_id="lunar_chalice",
        name="新月圣杯",
        rarity="common",
        icon="🌙",
        shop_price=100,
        desc="每场战斗胜利后回复 6 点生命。",
    ),
    RelicSpec(
        relic_id="comet_spur",
        name="彗星刺",
        rarity="common",
        icon="☄️",
        shop_price=100,
        desc="战斗中每打出 3 张攻击牌，对所有敌人造成 4 点星光穿透伤害。",
    ),
    RelicSpec(
        relic_id="aegis_core",
        name="护盾核心",
        rarity="common",
        icon="🛡️",
        shop_price=95,
        desc="每场战斗开始时自动获得 6 点格挡。",
    ),
    RelicSpec(
        relic_id="nebula_hourglass",
        name="星云沙漏",
        rarity="uncommon",
        icon="⏳",
        shop_price=110,
        desc="每回合开始时，对所有存活敌人造成 3 点伤害。",
    ),
    RelicSpec(
        relic_id="obsidian_prism",
        name="黑曜棱镜",
        rarity="uncommon",
        icon="💎",
        shop_price=120,
        desc="每场战斗开始时获得 +2 力量。",
    ),
    RelicSpec(
        relic_id="jade_compass",
        name="翠玉星罗盘",
        rarity="uncommon",
        icon="❇️",
        shop_price=115,
        desc="每场战斗开始时获得 +2 敏捷。",
    ),
    RelicSpec(
        relic_id="astral_coin",
        name="星辉金币袋",
        rarity="common",
        icon="🪙",
        shop_price=90,
        desc="战斗胜利金币 +40%，商栈消费享 8 折优惠。",
    ),
    RelicSpec(
        relic_id="void_mirror",
        name="虚空之镜",
        rarity="rare",
        icon="🪞",
        shop_price=135,
        desc="每场战斗打出的第 1 张牌消耗降为 0 能量。",
    ),
    RelicSpec(
        relic_id="solar_crown",
        name="烈日冠冕",
        rarity="rare",
        icon="👑",
        shop_price=145,
        desc="最大能量永久 +1（每回合基础 4 点能量）。",
    ),
    RelicSpec(
        relic_id="phoenix_feather",
        name="星凰羽",
        rarity="rare",
        icon="🪶",
        shop_price=130,
        desc="受到致命伤害时免死并回复至 35% 最大生命 +10 格挡（整局 1 次）。",
    ),
)

RELIC_CATALOG: dict[str, RelicSpec] = {r.relic_id: r for r in RELIC_SPECS}


# ---------------------------------------------------------------------------
# Enemies & Act 1 / 2 / 3 Boss Blueprints
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class IntentSpec:
    kind: Literal[
        "attack",
        "multi_attack",
        "defend",
        "buff",
        "attack_defend",
        "debuff_attack",
    ]
    label: str
    value: int = 0
    hits: int = 1
    block_gain: int = 0
    strength_gain: int = 0
    debuff_kind: Literal["", "weak", "vulnerable", "frail"] = ""
    debuff_amount: int = 0


@dataclass(frozen=True, slots=True)
class EnemySpec:
    enemy_id: str
    name: str
    tier: Literal["normal", "elite", "boss"]
    base_hp: int
    intents: tuple[IntentSpec, ...]


ENEMY_CATALOG: dict[str, EnemySpec] = {
    # --- Act 1 ---
    "stardust_drifter": EnemySpec(
        enemy_id="stardust_drifter",
        name="星尘游弋者",
        tier="normal",
        base_hp=24,
        intents=(
            IntentSpec("attack", "尘翼突袭", value=7),
            IntentSpec("attack_defend", "星砂护体", value=5, block_gain=5),
            IntentSpec("attack", "星尾甩击", value=8),
        ),
    ),
    "glimmer_moth": EnemySpec(
        enemy_id="glimmer_moth",
        name="微光星蛾",
        tier="normal",
        base_hp=18,
        intents=(
            IntentSpec("debuff_attack", "星粉扰乱", value=5, debuff_kind="weak", debuff_amount=1),
            IntentSpec("defend", "光茧偏折", block_gain=7),
            IntentSpec("attack", "微光刺击", value=7),
        ),
    ),
    "rogue_probe": EnemySpec(
        enemy_id="rogue_probe",
        name="失控观测机",
        tier="normal",
        base_hp=36,
        intents=(
            IntentSpec("attack", "脉冲光束", value=9),
            IntentSpec("buff", "校准超频", block_gain=6, strength_gain=2),
            IntentSpec("multi_attack", "双联射线", value=5, hits=2),
        ),
    ),
    "meteor_slime": EnemySpec(
        enemy_id="meteor_slime",
        name="陨铁史莱姆",
        tier="normal",
        base_hp=22,
        intents=(
            IntentSpec("attack", "陨铁撞击", value=6),
            IntentSpec("debuff_attack", "粘滞星泥", value=5, debuff_kind="frail", debuff_amount=1),
            IntentSpec("defend", "熔铁凝壳", block_gain=6),
        ),
    ),
    "ring_hunter": EnemySpec(
        enemy_id="ring_hunter",
        name="星环猎手",
        tier="elite",
        base_hp=52,
        intents=(
            IntentSpec("attack", "星刃猛劈", value=11),
            IntentSpec("buff", "猎星凝势", block_gain=8, strength_gain=2),
            IntentSpec("multi_attack", "星环连斩", value=6, hits=2),
            IntentSpec("debuff_attack", "锁星重击", value=10, debuff_kind="vulnerable", debuff_amount=1),
        ),
    ),
    "darkstar_sentinel": EnemySpec(
        enemy_id="darkstar_sentinel",
        name="暗星哨卫",
        tier="boss",
        base_hp=76,
        intents=(
            IntentSpec("attack", "暗星重炮", value=11),
            IntentSpec("buff", "哨卫矩阵", block_gain=10, strength_gain=2),
            IntentSpec("multi_attack", "引力连射", value=6, hits=2),
            IntentSpec("debuff_attack", "虚暗压制", value=9, debuff_kind="weak", debuff_amount=2),
        ),
    ),
    # --- Act 2 ---
    "eclipse_guard": EnemySpec(
        enemy_id="eclipse_guard",
        name="日蚀卫士",
        tier="normal",
        base_hp=36,
        intents=(
            IntentSpec("attack_defend", "蚀刃盾击", value=8, block_gain=7),
            IntentSpec("attack", "日蚀重砍", value=11),
            IntentSpec("buff", "黑冕整备", block_gain=8, strength_gain=1),
        ),
    ),
    "ember_wisp": EnemySpec(
        enemy_id="ember_wisp",
        name="炽焰星灵",
        tier="normal",
        base_hp=26,
        intents=(
            IntentSpec("debuff_attack", "耀斑灼烧", value=7, debuff_kind="vulnerable", debuff_amount=1),
            IntentSpec("multi_attack", "火星齐射", value=4, hits=2),
            IntentSpec("attack", "爆燃冲击", value=10),
        ),
    ),
    "corona_wyrm": EnemySpec(
        enemy_id="corona_wyrm",
        name="日冕吞噬虫",
        tier="normal",
        base_hp=54,
        intents=(
            IntentSpec("attack", "日冕撕咬", value=12),
            IntentSpec("buff", "熔核甲壳", block_gain=10, strength_gain=2),
            IntentSpec("debuff_attack", "热浪震荡", value=10, debuff_kind="frail", debuff_amount=2),
        ),
    ),
    "twin_automaton": EnemySpec(
        enemy_id="twin_automaton",
        name="双子星傀",
        tier="normal",
        base_hp=30,
        intents=(
            IntentSpec("attack", "同步冲撞", value=8),
            IntentSpec("defend", "星阵联防", block_gain=8),
            IntentSpec("attack_defend", "双星回旋", value=7, block_gain=5),
        ),
    ),
    "eclipse_arbiter": EnemySpec(
        enemy_id="eclipse_arbiter",
        name="日蚀裁决官",
        tier="elite",
        base_hp=72,
        intents=(
            IntentSpec("multi_attack", "日蚀双斩", value=7, hits=2),
            IntentSpec("buff", "黑日法典", block_gain=12, strength_gain=2),
            IntentSpec("debuff_attack", "裁决炽枪", value=13, debuff_kind="vulnerable", debuff_amount=2),
        ),
    ),
    "eclipse_devourer": EnemySpec(
        enemy_id="eclipse_devourer",
        name="蚀日吞噬者",
        tier="boss",
        base_hp=110,
        intents=(
            IntentSpec("attack", "蚀日啃噬", value=14),
            IntentSpec("attack_defend", "黑焰吞吐", value=10, block_gain=10),
            IntentSpec("multi_attack", "烈日坍缩", value=8, hits=2),
            IntentSpec("buff", "暗日蓄能", block_gain=13, strength_gain=3),
        ),
    ),
    # --- Act 3 ---
    "void_stalker": EnemySpec(
        enemy_id="void_stalker",
        name="虚空潜行者",
        tier="normal",
        base_hp=44,
        intents=(
            IntentSpec("multi_attack", "裂隙连刺", value=6, hits=2),
            IntentSpec("debuff_attack", "暗影侵蚀", value=10, debuff_kind="weak", debuff_amount=2),
            IntentSpec("attack", "虚空背刺", value=14),
        ),
    ),
    "star_acolyte": EnemySpec(
        enemy_id="star_acolyte",
        name="星蚀祭司",
        tier="normal",
        base_hp=36,
        intents=(
            IntentSpec("buff", "虚空咏唱", block_gain=9, strength_gain=2),
            IntentSpec("debuff_attack", "星咒轰击", value=9, debuff_kind="vulnerable", debuff_amount=2),
            IntentSpec("attack", "暗能射线", value=12),
        ),
    ),
    "collapse_colossus": EnemySpec(
        enemy_id="collapse_colossus",
        name="坍缩巨像",
        tier="normal",
        base_hp=70,
        intents=(
            IntentSpec("attack", "重力铁拳", value=15),
            IntentSpec("buff", "黑洞装甲", block_gain=14, strength_gain=2),
            IntentSpec("attack_defend", "坍缩震击", value=12, block_gain=8),
        ),
    ),
    "rift_seraph": EnemySpec(
        enemy_id="rift_seraph",
        name="裂隙双翼",
        tier="normal",
        base_hp=40,
        intents=(
            IntentSpec("attack", "裂空羽刃", value=10),
            IntentSpec("attack_defend", "星翼回护", value=8, block_gain=7),
            IntentSpec("debuff_attack", "虚风扫荡", value=9, debuff_kind="frail", debuff_amount=1),
        ),
    ),
    "void_inquisitor": EnemySpec(
        enemy_id="void_inquisitor",
        name="虚空审判者",
        tier="elite",
        base_hp=88,
        intents=(
            IntentSpec("multi_attack", "虚空双裁", value=8, hits=2),
            IntentSpec("debuff_attack", "星界断罪", value=15, debuff_kind="frail", debuff_amount=2),
            IntentSpec("buff", "审判护幕", block_gain=14, strength_gain=3),
        ),
    ),
    "void_astral_dragon": EnemySpec(
        enemy_id="void_astral_dragon",
        name="虚空星穹龙",
        tier="boss",
        base_hp=144,
        intents=(
            IntentSpec("debuff_attack", "虚空龙息", value=15, debuff_kind="vulnerable", debuff_amount=1),
            IntentSpec("buff", "星穹龙鳞", block_gain=15, strength_gain=3),
            IntentSpec("multi_attack", "灭星连爪", value=7, hits=3),
            IntentSpec("attack", "终焉陨星", value=20),
        ),
    ),
}

ENCOUNTER_POOLS: dict[tuple[int, str], tuple[tuple[str, ...], ...]] = {
    (1, "battle"): (
        ("stardust_drifter", "glimmer_moth"),
        ("rogue_probe",),
        ("meteor_slime", "meteor_slime"),
    ),
    (1, "elite"): (("ring_hunter",),),
    (1, "boss"): (("darkstar_sentinel",),),
    (2, "battle"): (
        ("eclipse_guard", "ember_wisp"),
        ("corona_wyrm",),
        ("twin_automaton", "twin_automaton"),
    ),
    (2, "elite"): (("eclipse_arbiter",),),
    (2, "boss"): (("eclipse_devourer",),),
    (3, "battle"): (
        ("void_stalker", "star_acolyte"),
        ("collapse_colossus",),
        ("rift_seraph", "rift_seraph"),
    ),
    (3, "elite"): (("void_inquisitor",),),
    (3, "boss"): (("void_astral_dragon",),),
}


# ---------------------------------------------------------------------------
# 6 Curated Starlight Random Encounters
# ---------------------------------------------------------------------------

EVENT_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "event_id": "star_forge",
        "title": "古老星炉",
        "desc": "废弃星轨旁矗立着一座燃烧湛蓝星焰的古老星炉，炉心映出你卡组的微光。",
        "options": [
            {
                "option": 0,
                "label": "淬炼星牌",
                "hint": "失去 6 点生命（至少保留 1 血），随机强化牌组中 1 张卡牌",
            },
            {
                "option": 1,
                "label": "拾取星渣",
                "hint": "平安离开并带走炉边散落的 45 金币",
            },
        ],
    },
    {
        "event_id": "wandering_astronomer",
        "title": "流浪观星师",
        "desc": "一位身披银河斗篷的观星师拦住去路，掌心悬浮着一枚嗡鸣的星穹遗物。",
        "options": [
            {
                "option": 0,
                "label": "以金易宝",
                "hint": "支付 55 金币（不足则清空金币并失 5 血），获得 1 件随机星穹遗物",
            },
            {
                "option": 1,
                "label": "聆听星谕",
                "hint": "回复 12 点生命，并获赠 1 张精良或稀有星穹卡牌",
            },
        ],
    },
    {
        "event_id": "void_altar",
        "title": "虚空祭坛",
        "desc": "悬浮在碎星间的漆黑祭坛低语着力量与代价，暗紫星辉在石阶上涌动。",
        "options": [
            {
                "option": 0,
                "label": "献祭血辉",
                "hint": "失去 12 点生命（至少保留 1 血），最大生命 +8 并获得 1 张稀有卡牌",
            },
            {
                "option": 1,
                "label": "净化祭坛",
                "hint": "驱散暗影，回复 10 点生命并获得 35 金币",
            },
        ],
    },
    {
        "event_id": "crystal_spring",
        "title": "星露灵泉",
        "desc": "一汪倒映着整片星云的澄澈泉水静静流淌，令人旅途疲惫尽消。",
        "options": [
            {
                "option": 0,
                "label": "痛饮星露",
                "hint": "最大生命 +4，并回复 35% 最大生命",
            },
            {
                "option": 1,
                "label": "装瓶带走",
                "hint": "获得 55 金币，并随机强化 1 张卡牌",
            },
        ],
    },
    {
        "event_id": "sunken_vault",
        "title": "沉星宝库",
        "desc": "残破星舰的金库大门半掩着，内部遗物闪烁，但警报核心仍在明灭。",
        "options": [
            {
                "option": 0,
                "label": "强行破门",
                "hint": "触发警报失去 10 点生命（至少保留 1 血），夺得 1 件遗物 + 50 金币",
            },
            {
                "option": 1,
                "label": "谨慎搜刮",
                "hint": "避开警报陷阱，稳妥取得 65 金币",
            },
        ],
    },
    {
        "event_id": "nebula_mirror",
        "title": "星云万象镜",
        "desc": "巨型星镜映照出平行星域中的另一个你，镜面缓缓伸出两道星光。",
        "options": [
            {
                "option": 0,
                "label": "映照复制",
                "hint": "失去 5 点生命（至少保留 1 血），复制牌组中 1 张高阶卡牌",
            },
            {
                "option": 1,
                "label": "碎镜悟道",
                "hint": "移除 1 张基础牌精简牌组，并获得 30 金币",
            },
        ],
    },
)


# ---------------------------------------------------------------------------
# Runtime Dataclasses
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class CardInstance:
    """One concrete card instance owned by the player."""

    uid: str
    card_id: str
    upgraded: bool = False

    @property
    def spec(self) -> CardSpec:
        return CARD_CATALOG[self.card_id]

    @property
    def display_name(self) -> str:
        base = self.spec.name
        return f"{base}+" if self.upgraded else base

    def clone(self) -> CardInstance:
        return CardInstance(uid=self.uid, card_id=self.card_id, upgraded=self.upgraded)

    def to_dict(self, *, index: int | None = None, deck_index: int | None = None) -> dict[str, Any]:
        spec = self.spec
        data: dict[str, Any] = {
            "uid": self.uid,
            "card_id": self.card_id,
            "name": self.display_name,
            "base_name": spec.name,
            "kind": spec.kind,
            "rarity": spec.rarity,
            "target_mode": spec.target_mode,
            "cost": spec.effective_cost(self.upgraded),
            "base_cost": spec.effective_cost(self.upgraded),
            "upgraded": self.upgraded,
            "exhaust": spec.exhaust,
            "desc": spec.effective_desc(self.upgraded),
            "can_upgrade": not self.upgraded,
        }
        if index is not None:
            data["index"] = index
        if deck_index is not None:
            data["deck_index"] = deck_index
        return data


@dataclass(slots=True)
class EnemyState:
    """One live enemy inside a combat encounter."""

    enemy_id: str
    name: str
    tier: Literal["normal", "elite", "boss"]
    hp: int
    max_hp: int
    intents: tuple[IntentSpec, ...]
    dmg_delta: int = 0
    block: int = 0
    strength: int = 0
    vulnerable: int = 0
    weak: int = 0
    intent_cursor: int = 0

    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def current_intent(self) -> IntentSpec:
        return self.intents[self.intent_cursor % len(self.intents)]

    def raw_intent_damage(self) -> int:
        intent = self.current_intent
        if intent.value <= 0:
            return 0
        return max(1, intent.value + self.dmg_delta)

    def preview_damage_per_hit(self, player_vulnerable: int) -> int:
        base = self.raw_intent_damage()
        if base <= 0:
            return 0
        dmg = base + self.strength
        if self.weak > 0:
            dmg = int(dmg * 0.75)
        if player_vulnerable > 0:
            dmg = int(dmg * 1.5)
        return max(0, dmg)

    def intent_dict(self, player_vulnerable: int) -> dict[str, Any]:
        intent = self.current_intent
        per_hit = self.preview_damage_per_hit(player_vulnerable)
        total_dmg = per_hit * intent.hits if per_hit > 0 else 0
        parts: list[str] = []
        if total_dmg > 0:
            if intent.hits > 1:
                parts.append(f"攻击 {per_hit}×{intent.hits}（共 {total_dmg}）")
            else:
                parts.append(f"攻击 {per_hit}")
        if intent.block_gain > 0:
            parts.append(f"格挡 +{intent.block_gain}")
        if intent.strength_gain > 0:
            parts.append(f"力量 +{intent.strength_gain}")
        if intent.debuff_kind and intent.debuff_amount > 0:
            debuff_cn = {
                "weak": "虚弱",
                "vulnerable": "易伤",
                "frail": "脆弱",
            }[intent.debuff_kind]
            parts.append(f"施加 {intent.debuff_amount} 层{debuff_cn}")
        desc = f"「{intent.label}」" + ("：" + "，".join(parts) if parts else "")
        return {
            "kind": intent.kind,
            "label": intent.label,
            "value": per_hit,
            "hits": intent.hits,
            "effective_damage": total_dmg,
            "block_gain": intent.block_gain,
            "strength_gain": intent.strength_gain,
            "debuff_kind": intent.debuff_kind,
            "debuff_amount": intent.debuff_amount,
            "desc": desc,
        }

    def to_dict(self, index: int, player_vulnerable: int) -> dict[str, Any]:
        return {
            "index": index,
            "enemy_id": self.enemy_id,
            "name": self.name,
            "tier": self.tier,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "block": self.block,
            "strength": self.strength,
            "vulnerable": self.vulnerable,
            "weak": self.weak,
            "alive": self.alive,
            "intent": self.intent_dict(player_vulnerable) if self.alive else None,
        }


@dataclass(slots=True)
class MapNode:
    """One node on the 3-Act × 4-Floor branching Star Map."""

    node_id: str
    act: int
    floor: int
    lane: int
    kind: NodeKind
    label: str
    subtitle: str
    is_boss: bool
    next_ids: list[str] = field(default_factory=list)
    visited: bool = False


# ---------------------------------------------------------------------------
# Main Engine: SpireClimbGame
# ---------------------------------------------------------------------------


class SpireClimbGame:
    """Starlight Roguelike Deckbuilder (星穹爬塔) supporting Solo & Co-op modes."""

    game_type: str = "spire_climb"

    def __init__(
        self,
        mode: str = "solo",
        difficulty: str = "normal",
        *,
        seed: int | None = None,
    ) -> None:
        norm_mode = mode.strip().lower() if isinstance(mode, str) else "solo"
        if norm_mode not in VALID_MODES:
            raise ValueError("模式必须是 solo 或 coop")
        norm_diff = difficulty.strip().lower() if isinstance(difficulty, str) else "normal"
        if norm_diff not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        self.mode: SpireMode = "coop" if norm_mode == "coop" else "solo"
        self.difficulty: Difficulty = norm_diff  # type: ignore[assignment]
        self._seed: int = seed if seed is not None else secrets.randbits(32)
        self._rng = random.Random(self._seed)
        self._uid_counter: int = 0

        # Duel Engine Contract Fields
        self.finished: bool = False
        self.winner: str | None = None
        self.turn: str = "human"
        self.move_count: int = 0
        self.seq: int = 0
        self.phase: SpirePhase = "map"
        self.status_text: str = ""

        # Progression & Map
        self.act: int = 1
        self.floor: int = 0
        self.current_node_id: str | None = None
        self.visited_node_ids: list[str] = []
        self.map_nodes: list[MapNode] = []
        self._node_by_id: dict[str, MapNode] = {}
        self._build_star_map()

        # Player Persistent State
        diff_cfg = DIFFICULTY_CONFIG[self.difficulty]
        self.max_hp: int = int(diff_cfg["player_max_hp"])
        self.hp: int = self.max_hp
        self.gold: int = STARTING_GOLD
        self.relic_ids: list[str] = ["brass_astrolabe"]
        self.phoenix_feather_spent: bool = False
        self.deck: list[CardInstance] = [
            self._make_card(cid) for cid in STARTER_DECK_IDS
        ]
        self._seen_events: set[str] = set()

        # Combat Volatile State
        self.combat_turn: int = 0
        self.current_encounter_kind: NodeKind = "battle"
        self.block: int = 0
        self.energy: int = self.max_energy
        self.strength: int = 0
        self.dexterity: int = 0
        self.vulnerable: int = 0
        self.weak: int = 0
        self.frail: int = 0
        self.end_turn_block: int = 0
        self.extra_turn_energy: int = 0
        self.extra_turn_draw: int = 0
        self.attack_block_bonus: int = 0
        self.cards_played_this_turn: int = 0
        self.attacks_played_this_turn: int = 0
        self.skills_played_this_turn: int = 0
        self.cards_played_combat: int = 0
        self.attacks_played_combat: int = 0
        self.hand: list[CardInstance] = []
        self.draw_pile: list[CardInstance] = []
        self.discard_pile: list[CardInstance] = []
        self.exhaust_pile: list[CardInstance] = []
        self.enemies: list[EnemyState] = []

        # Non-Combat Phase State
        self.reward_choices: list[CardInstance] = []
        self.reward_meta: dict[str, Any] | None = None
        self.shop_items: dict[str, Any] | None = None
        self.event_data: dict[str, Any] | None = None

        # Co-op Starlight Spirit Partner State
        self.partner_assists: int = 0
        self.partner_last_action: dict[str, Any] | None = None

        # Telemetry & Event Log
        self.combat_log: list[dict[str, Any]] = []
        self.last_event: dict[str, Any] | None = None
        self.run_stats: dict[str, int] = {
            "floors_cleared": 0,
            "combats_won": 0,
            "elites_defeated": 0,
            "bosses_defeated": 0,
            "cards_played": 0,
            "total_damage_dealt": 0,
            "gold_earned": STARTING_GOLD,
        }

        mode_hint = (
            "双星共攀模式：星灵搭档「露米娜」将在每回合结束自动协同支援！"
            if self.mode == "coop"
            else "单人爬塔模式：构筑你的星穹牌组，征服三层星域！"
        )
        self.status_text = f"星穹爬塔启程！{mode_hint} 请在星图选择第 1 层路线。"
        self._push_log(self.status_text, kind="system")

    # ------------------------------------------------------------------
    # Properties & Helpers
    # ------------------------------------------------------------------

    @property
    def max_energy(self) -> int:
        return BASE_MAX_ENERGY + (1 if self.has_relic("solar_crown") else 0)

    def has_relic(self, relic_id: str) -> bool:
        return relic_id in self.relic_ids

    def _make_card(self, card_id: str, *, upgraded: bool = False) -> CardInstance:
        self._uid_counter += 1
        return CardInstance(
            uid=f"c{self._uid_counter}",
            card_id=card_id,
            upgraded=upgraded,
        )

    def _push_log(self, text: str, *, kind: str = "info") -> None:
        self.seq += 1
        self.combat_log.append({"seq": self.seq, "text": text, "kind": kind})
        if len(self.combat_log) > 36:
            del self.combat_log[:-36]

    def _heal_player(self, amount: int) -> int:
        if amount <= 0 or self.hp <= 0:
            return 0
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def _gain_gold(self, amount: int) -> int:
        if amount <= 0:
            return 0
        self.gold += amount
        self.run_stats["gold_earned"] += amount
        return amount

    def _discount_price(self, base_price: int) -> int:
        if self.has_relic("astral_coin"):
            return max(10, int(round(base_price * 0.8)))
        return base_price

    def _available_node_ids(self) -> list[str]:
        if self.finished or self.phase != "map":
            return []
        if self.current_node_id is None:
            return [n.node_id for n in self.map_nodes if n.floor == 1]
        cur = self._node_by_id.get(self.current_node_id)
        if cur is None:
            return []
        return list(cur.next_ids)

    def _build_star_map(self) -> None:
        """Build 3 Acts × 4 Floors (12 floors total) branching constellation map."""
        act_floor_templates: dict[int, tuple[tuple[NodeKind, NodeKind], ...]] = {
            1: (
                ("battle", "event"),
                ("elite", "shop"),
                ("campfire", "battle"),
            ),
            2: (
                ("battle", "shop"),
                ("elite", "event"),
                ("campfire", "battle"),
            ),
            3: (
                ("battle", "event"),
                ("elite", "shop"),
                ("campfire", "battle"),
            ),
        }
        boss_titles: dict[int, tuple[str, str]] = {
            1: ("暗星哨卫", "第 1 幕首领 · 浅空守护者"),
            2: ("蚀日吞噬者", "第 2 幕首领 · 吞噬恒星的巨兽"),
            3: ("虚空星穹龙", "最终首领 · 征服星穹之巅！"),
        }

        floor_nodes: dict[int, list[MapNode]] = {}
        for act in range(1, TOTAL_ACTS + 1):
            base_floor = (act - 1) * FLOORS_PER_ACT
            for offset, pair in enumerate(act_floor_templates[act], start=1):
                floor_num = base_floor + offset
                kinds = list(pair)
                if self._rng.random() < 0.5:
                    kinds.reverse()
                nodes_here: list[MapNode] = []
                for lane, kind in enumerate(kinds):
                    label, subtitle = NODE_LABELS[kind]
                    node = MapNode(
                        node_id=f"f{floor_num}_{lane}",
                        act=act,
                        floor=floor_num,
                        lane=lane,
                        kind=kind,
                        label=label,
                        subtitle=subtitle,
                        is_boss=False,
                    )
                    nodes_here.append(node)
                    self.map_nodes.append(node)
                    self._node_by_id[node.node_id] = node
                floor_nodes[floor_num] = nodes_here

            boss_floor = base_floor + FLOORS_PER_ACT
            b_name, b_sub = boss_titles[act]
            boss_node = MapNode(
                node_id=f"f{boss_floor}_boss",
                act=act,
                floor=boss_floor,
                lane=0,
                kind="boss",
                label=f"首领：{b_name}",
                subtitle=b_sub,
                is_boss=True,
            )
            floor_nodes[boss_floor] = [boss_node]
            self.map_nodes.append(boss_node)
            self._node_by_id[boss_node.node_id] = boss_node

        # Connect each floor cleanly to the next floor's choices
        for floor_num in range(1, TOTAL_FLOORS):
            next_ids = [n.node_id for n in floor_nodes[floor_num + 1]]
            for node in floor_nodes[floor_num]:
                node.next_ids = list(next_ids)

    # ------------------------------------------------------------------
    # Public Duel Engine API
    # ------------------------------------------------------------------

    def step_bot(self, difficulty: str = "normal") -> dict[str, Any] | None:
        """Enemy & co-op partner turns resolve synchronously inside end_turn."""
        _ = difficulty
        return None

    def resign(self, side: str = "human") -> dict[str, Any]:
        """Forfeit the current Spire Climb run."""
        if self.finished:
            raise ValueError("本局星穹爬塔已经结束")
        norm_side = str(side or "human").strip().lower()
        self.finished = True
        self.phase = "finished"
        self.winner = "bot" if norm_side == "human" else "human"
        self.status_text = (
            f"你在第 {self.floor} 层选择了撤离星穹，本局爬塔结束。"
            if self.winner == "bot"
            else "敌方放弃抵抗，你获得了星穹胜利！"
        )
        self._push_log(self.status_text, kind="finish")
        event = {
            "ok": True,
            "action": "resign",
            "finished": True,
            "winner": self.winner,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    def apply_action(
        self, action: str, payload: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        """Dispatch a validated player action for the current Spire phase."""
        if self.finished:
            raise ValueError("本局星穹爬塔已经结束")

        data = dict(payload) if payload is not None else {}
        norm_action = str(action or "").strip().lower()
        if not norm_action:
            raise ValueError("缺少操作类型 action")

        if norm_action == "resign":
            return self.resign("human")

        if self.phase == "map":
            if norm_action != "choose_node":
                raise ValueError("当前处于星图选路阶段，请使用 choose_node 选择节点")
            return self._action_choose_node(data)

        if self.phase == "combat":
            if norm_action == "play_card":
                return self._action_play_card(data)
            if norm_action == "end_turn":
                return self._action_end_turn()
            raise ValueError("战斗阶段仅支持 play_card 或 end_turn 操作")

        if self.phase == "reward":
            if norm_action == "pick_card":
                return self._action_pick_card(data)
            if norm_action == "skip_reward":
                return self._action_skip_reward()
            raise ValueError("战利品阶段仅支持 pick_card 或 skip_reward 操作")

        if self.phase == "campfire":
            if norm_action == "rest":
                return self._action_campfire_rest()
            if norm_action == "upgrade":
                return self._action_campfire_upgrade(data)
            raise ValueError("营地阶段仅支持 rest 或 upgrade 操作")

        if self.phase == "shop":
            if norm_action == "buy_card":
                return self._action_shop_buy_card(data)
            if norm_action == "buy_relic":
                return self._action_shop_buy_relic(data)
            if norm_action == "heal_shop":
                return self._action_shop_heal()
            if norm_action == "leave_shop":
                return self._action_shop_leave()
            raise ValueError("商栈阶段仅支持 buy_card、buy_relic、heal_shop 或 leave_shop")

        if self.phase == "event":
            if norm_action != "choose_event":
                raise ValueError("奇遇阶段仅支持 choose_event 操作")
            return self._action_choose_event(data)

        raise ValueError(f"当前阶段 {self.phase} 无法执行操作")

    # ------------------------------------------------------------------
    # Phase 1: Map Node Selection
    # ------------------------------------------------------------------

    def _action_choose_node(self, data: dict[str, Any]) -> dict[str, Any]:
        node_id = str(data.get("node_id", "")).strip()
        avail = self._available_node_ids()
        if node_id not in avail:
            raise ValueError("所选星图节点不可达，请选择当前高亮路线")

        node = self._node_by_id[node_id]
        node.visited = True
        self.current_node_id = node_id
        self.visited_node_ids.append(node_id)
        self.floor = node.floor
        self.act = node.act
        self.move_count += 1

        if node.kind in {"battle", "elite", "boss"}:
            self._start_combat(node)
        elif node.kind == "campfire":
            self.phase = "campfire"
            heal_amt = self._campfire_rest_amount()
            self.status_text = (
                f"抵达第 {self.floor} 层星火营地：可休整回复 {heal_amt} 点生命，或强化 1 张卡牌。"
            )
            self._push_log(self.status_text, kind="campfire")
        elif node.kind == "shop":
            self._open_shop()
        elif node.kind == "event":
            self._open_event()

        event = {
            "ok": True,
            "action": "choose_node",
            "node_id": node_id,
            "node_kind": node.kind,
            "floor": self.floor,
            "act": self.act,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    # ------------------------------------------------------------------
    # Phase 2: Combat Setup, Card Play, Co-op Partner & Enemy Turn
    # ------------------------------------------------------------------

    def _start_combat(self, node: MapNode) -> None:
        self.phase = "combat"
        self.current_encounter_kind = node.kind
        self.combat_turn = 1
        self.block = 0
        self.strength = 0
        self.dexterity = 0
        self.vulnerable = 0
        self.weak = 0
        self.frail = 0
        self.end_turn_block = 0
        self.extra_turn_energy = 0
        self.extra_turn_draw = 0
        self.attack_block_bonus = 0
        self.cards_played_this_turn = 0
        self.attacks_played_this_turn = 0
        self.skills_played_this_turn = 0
        self.cards_played_combat = 0
        self.attacks_played_combat = 0
        self.partner_last_action = None

        # Spawn encounter enemies
        pool = ENCOUNTER_POOLS[(node.act, node.kind)]
        enemy_ids = self._rng.choice(pool)
        diff_cfg = DIFFICULTY_CONFIG[self.difficulty]
        hp_mult = float(diff_cfg["enemy_hp_mult"]) * (
            COOP_ENEMY_HP_MULT if self.mode == "coop" else 1.0
        )
        dmg_delta = int(diff_cfg["enemy_dmg_delta"])

        self.enemies = []
        dup_counts: dict[str, int] = {}
        for eid in enemy_ids:
            dup_counts[eid] = dup_counts.get(eid, 0) + 1
        seen_counts: dict[str, int] = {}
        for idx, eid in enumerate(enemy_ids):
            spec = ENEMY_CATALOG[eid]
            scaled_hp = max(10, int(round(spec.base_hp * hp_mult)))
            seen_counts[eid] = seen_counts.get(eid, 0) + 1
            suffix = (
                f" {chr(ord('A') + seen_counts[eid] - 1)}"
                if dup_counts[eid] > 1
                else ""
            )
            self.enemies.append(
                EnemyState(
                    enemy_id=spec.enemy_id,
                    name=f"{spec.name}{suffix}",
                    tier=spec.tier,
                    hp=scaled_hp,
                    max_hp=scaled_hp,
                    intents=spec.intents,
                    dmg_delta=dmg_delta,
                    intent_cursor=idx % len(spec.intents),
                )
            )

        # Prepare combat piles from persistent deck
        self.hand = []
        self.discard_pile = []
        self.exhaust_pile = []
        self.draw_pile = [card.clone() for card in self.deck]
        self._rng.shuffle(self.draw_pile)

        # Start-of-combat relic hooks
        self.energy = self.max_energy
        relic_notes: list[str] = []
        if self.has_relic("brass_astrolabe"):
            self.energy += 1
            relic_notes.append("黄铜星盘 +1 首回合能量")
        if self.has_relic("aegis_core"):
            self.block += 6
            relic_notes.append("护盾核心 +6 格挡")
        if self.has_relic("obsidian_prism"):
            self.strength += 2
            relic_notes.append("黑曜棱镜 +2 力量")
        if self.has_relic("jade_compass"):
            self.dexterity += 2
            relic_notes.append("翠玉星罗盘 +2 敏捷")
        if self.has_relic("nebula_hourglass"):
            for enemy in self.enemies:
                enemy.hp = max(1, enemy.hp - 3)
            relic_notes.append("星云沙漏造成 3 点全体先手伤害")

        draw_n = BASE_HAND_DRAW + (1 if self.has_relic("starlight_lens") else 0)
        self._draw_cards(draw_n)

        foe_names = "、".join(e.name for e in self.enemies)
        note_str = f"（遗物触发：{'、'.join(relic_notes)}）" if relic_notes else ""
        self.status_text = f"第 {self.floor} 层遭遇「{foe_names}」！{note_str}"
        self._push_log(self.status_text, kind="combat")

    def _draw_cards(self, count: int) -> int:
        drawn = 0
        for _ in range(count):
            if len(self.hand) >= MAX_HAND_SIZE:
                break
            if not self.draw_pile:
                if not self.discard_pile:
                    break
                self.draw_pile = list(self.discard_pile)
                self.discard_pile.clear()
                self._rng.shuffle(self.draw_pile)
            self.hand.append(self.draw_pile.pop())
            drawn += 1
        return drawn

    def _effective_card_cost(self, card: CardInstance) -> int:
        if self.has_relic("void_mirror") and self.cards_played_combat == 0:
            return 0
        return card.spec.effective_cost(card.upgraded)

    def _compute_player_damage(self, base: int, enemy: EnemyState | None = None) -> int:
        dmg = base + self.strength
        if self.weak > 0:
            dmg = int(dmg * 0.75)
        if enemy is not None and enemy.vulnerable > 0:
            dmg = int(dmg * 1.5)
        return max(0, dmg)

    def _compute_player_block(self, base: int) -> int:
        blk = base + self.dexterity
        if self.frail > 0:
            blk = int(blk * 0.75)
        return max(0, blk)

    def _deal_damage_to_enemy(self, enemy: EnemyState, raw_damage: int) -> tuple[int, int]:
        if not enemy.alive or raw_damage <= 0:
            return 0, 0
        blocked = min(enemy.block, raw_damage)
        enemy.block -= blocked
        hp_dmg = min(enemy.hp, raw_damage - blocked)
        enemy.hp -= hp_dmg
        self.run_stats["total_damage_dealt"] += raw_damage
        return hp_dmg, blocked

    def _first_alive_enemy_index(self) -> int | None:
        for idx, enemy in enumerate(self.enemies):
            if enemy.alive:
                return idx
        return None

    def _all_enemies_defeated(self) -> bool:
        return all(not e.alive for e in self.enemies)

    def _action_play_card(self, data: dict[str, Any]) -> dict[str, Any]:
        card_index = data.get("card_index")
        if not _is_strict_int(card_index) or not (0 <= card_index < len(self.hand)):
            raise ValueError("卡牌索引无效")

        card = self.hand[card_index]
        spec = card.spec
        cost = self._effective_card_cost(card)
        if self.energy < cost:
            raise ValueError(f"能量不足（需要 {cost}，当前 {self.energy}）")

        target_enemy: EnemyState | None = None
        target_index_resolved: int | None = None
        if spec.target_mode == "single_enemy":
            raw_target = data.get("target_index")
            if raw_target is None:
                auto_idx = self._first_alive_enemy_index()
                if auto_idx is None:
                    raise ValueError("当前没有可攻击的存活敌人")
                target_index_resolved = auto_idx
                target_enemy = self.enemies[auto_idx]
            else:
                if not _is_strict_int(raw_target) or not (
                    0 <= raw_target < len(self.enemies)
                ):
                    raise ValueError("目标敌人索引无效")
                if not self.enemies[raw_target].alive:
                    raise ValueError("该敌人已被击败，请选择存活目标")
                target_index_resolved = raw_target
                target_enemy = self.enemies[raw_target]

        # Pay energy & move card out of hand
        void_mirror_used = (
            self.has_relic("void_mirror")
            and self.cards_played_combat == 0
            and spec.effective_cost(card.upgraded) > 0
        )
        self.energy -= cost
        self.hand.pop(card_index)
        self.move_count += 1
        self.cards_played_this_turn += 1
        self.cards_played_combat += 1
        self.run_stats["cards_played"] += 1

        up = card.upgraded
        base_dmg = spec.upgraded_damage if up else spec.damage
        hits = spec.upgraded_hits if up else spec.hits
        base_blk = spec.upgraded_block if up else spec.block
        draw_n = spec.upgraded_draw if up else spec.draw
        energy_gain = spec.upgraded_energy_gain if up else spec.energy_gain
        heal_n = spec.upgraded_heal if up else spec.heal
        vuln_n = spec.upgraded_vulnerable if up else spec.vulnerable
        weak_n = spec.upgraded_weak if up else spec.weak
        str_gain = spec.upgraded_strength_gain if up else spec.strength_gain
        dex_gain = spec.upgraded_dexterity_gain if up else spec.dexterity_gain
        et_blk = spec.upgraded_end_turn_block if up else spec.end_turn_block
        te_bonus = spec.upgraded_turn_energy_bonus if up else spec.turn_energy_bonus
        td_bonus = spec.upgraded_turn_draw_bonus if up else spec.turn_draw_bonus
        ab_bonus = spec.upgraded_attack_block_bonus if up else spec.attack_block_bonus
        skill_bonus = spec.upgraded_skill_bonus_damage if up else spec.skill_bonus_damage

        if skill_bonus > 0 and self.skills_played_this_turn > 0:
            base_dmg += skill_bonus
        if spec.block_as_damage:
            base_dmg += self.block

        total_hp_dmg = 0
        total_raw_dmg = 0
        effects_notes: list[str] = []

        # Resolve attack damage
        if base_dmg > 0:
            targets: list[EnemyState]
            if spec.target_mode == "all_enemies":
                targets = [e for e in self.enemies if e.alive]
            elif target_enemy is not None:
                targets = [target_enemy]
            else:
                targets = []

            for _ in range(hits):
                for enemy in targets:
                    if not enemy.alive:
                        continue
                    dmg = self._compute_player_damage(base_dmg, enemy)
                    hp_d, _blk_d = self._deal_damage_to_enemy(enemy, dmg)
                    total_raw_dmg += dmg
                    total_hp_dmg += hp_d
            if total_raw_dmg > 0:
                if spec.target_mode == "all_enemies":
                    effects_notes.append(f"全体造成共 {total_raw_dmg} 点伤害")
                elif target_enemy is not None:
                    effects_notes.append(
                        f"对「{target_enemy.name}」造成 {total_raw_dmg} 点伤害"
                    )

        # Resolve debuffs
        if vuln_n > 0:
            if spec.target_mode == "all_enemies":
                for enemy in self.enemies:
                    if enemy.alive:
                        enemy.vulnerable += vuln_n
                effects_notes.append(f"全体施加 {vuln_n} 层易伤")
            elif target_enemy is not None and target_enemy.alive:
                target_enemy.vulnerable += vuln_n
                effects_notes.append(f"施加 {vuln_n} 层易伤")
        if weak_n > 0:
            if spec.target_mode in {"all_enemies", "self"}:
                for enemy in self.enemies:
                    if enemy.alive:
                        enemy.weak += weak_n
                effects_notes.append(f"全体施加 {weak_n} 层虚弱")
            elif target_enemy is not None and target_enemy.alive:
                target_enemy.weak += weak_n
                effects_notes.append(f"施加 {weak_n} 层虚弱")

        # Resolve block, heal, energy, draw, powers
        gained_block = 0
        if base_blk > 0:
            gained_block = self._compute_player_block(base_blk)
            self.block += gained_block
            effects_notes.append(f"格挡 +{gained_block}")
        if heal_n > 0:
            actual_heal = self._heal_player(heal_n)
            effects_notes.append(f"生命 +{actual_heal}")
        if energy_gain > 0:
            self.energy += energy_gain
            effects_notes.append(f"能量 +{energy_gain}")
        if str_gain > 0:
            self.strength += str_gain
            effects_notes.append(f"力量 +{str_gain}")
        if dex_gain > 0:
            self.dexterity += dex_gain
            effects_notes.append(f"敏捷 +{dex_gain}")
        if et_blk > 0:
            self.end_turn_block += et_blk
            effects_notes.append(f"回合末格挡 +{et_blk}")
        if te_bonus > 0:
            self.extra_turn_energy += te_bonus
            effects_notes.append(f"每回合能量 +{te_bonus}")
        if td_bonus > 0:
            self.extra_turn_draw += td_bonus
            effects_notes.append(f"每回合抽牌 +{td_bonus}")
        if ab_bonus > 0:
            self.attack_block_bonus += ab_bonus
            effects_notes.append(f"攻击附带格挡 +{ab_bonus}")

        # Card destination (exhaust/power vs discard) BEFORE drawing so draw reshuffle stays clean
        if spec.kind == "power" or spec.exhaust:
            self.exhaust_pile.append(card)
        else:
            self.discard_pile.append(card)

        if draw_n > 0:
            drew = self._draw_cards(draw_n)
            effects_notes.append(f"抽 {drew} 张牌")

        # Track attack/skill counts & trigger attack hooks
        if spec.kind == "attack":
            self.attacks_played_this_turn += 1
            self.attacks_played_combat += 1
            if self.attack_block_bonus > 0:
                self.block += self.attack_block_bonus
                effects_notes.append(f"星穹回响格挡 +{self.attack_block_bonus}")
            if self.has_relic("comet_spur") and self.attacks_played_combat % 3 == 0:
                spur_hits = 0
                for enemy in self.enemies:
                    if enemy.alive:
                        self._deal_damage_to_enemy(enemy, 4)
                        spur_hits += 1
                if spur_hits > 0:
                    effects_notes.append("彗星刺触发：全体 4 点穿透伤害")
        elif spec.kind == "skill":
            self.skills_played_this_turn += 1

        free_tag = "（虚空之镜 0 费）" if void_mirror_used else ""
        detail = "，".join(effects_notes) if effects_notes else "生效"
        play_msg = f"打出「{card.display_name}」{free_tag}：{detail}。"
        self._push_log(play_msg, kind="play_card")

        victory_summary = ""
        if self._all_enemies_defeated():
            victory_summary = self._on_combat_victory()
        else:
            self.status_text = play_msg

        event = {
            "ok": True,
            "action": "play_card",
            "card_id": card.card_id,
            "card_name": card.display_name,
            "target_index": target_index_resolved,
            "damage": total_raw_dmg,
            "hp_damage": total_hp_dmg,
            "block_gain": gained_block,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
            "summary": victory_summary or play_msg,
        }
        self.last_event = dict(event)
        return event

    def _compute_total_incoming_damage(self) -> int:
        total = 0
        for enemy in self.enemies:
            if not enemy.alive:
                continue
            intent = enemy.current_intent
            total += enemy.preview_damage_per_hit(self.vulnerable) * intent.hits
        return total

    def _choose_partner_plan(self) -> dict[str, Any]:
        """Deterministic tactical preview for Co-op Starlight Spirit partner."""
        incoming = self._compute_total_incoming_damage()
        unblocked = max(0, incoming - self.block)
        alive = [e for e in self.enemies if e.alive]
        shield_val = 7 + self.act * 2
        heal_val = 5 + self.act * 2
        debuff_dmg = 5 + self.act * 2
        single_dmg = 7 + self.act * 3
        aoe_dmg = 5 + self.act * 2

        if unblocked >= 6 or (unblocked > 0 and self.hp - unblocked <= int(self.max_hp * 0.45)):
            return {
                "card_id": "spirit_aegis",
                "name": "星灵护壁",
                "kind": "shield",
                "value": shield_val,
                "desc": f"为你施加 {shield_val} 点星灵格挡，抵御敌方攻势",
                "quote": "「别慌，这发星光结界我来撑着！」",
            }

        if self.hp <= int(self.max_hp * 0.65):
            return {
                "card_id": "spirit_mend",
                "name": "星辉治愈",
                "kind": "heal",
                "value": heal_val,
                "block": 4,
                "desc": f"为你回复 {heal_val} 点生命并附加 4 点格挡",
                "quote": "「喝口星露稳住状态，咱们继续往上冲～」",
            }

        primary = alive[0] if alive else None
        if primary is not None and primary.vulnerable == 0 and primary.hp > single_dmg:
            return {
                "card_id": "spirit_mark",
                "name": "破星印记",
                "kind": "debuff",
                "value": debuff_dmg,
                "vulnerable": 2,
                "target_name": primary.name,
                "desc": f"对「{primary.name}」造成 {debuff_dmg} 点伤害并施加 2 层易伤",
                "quote": "「弱点我已经用星标锁定了，下回合尽管爆发！」",
            }

        if len(alive) >= 2:
            return {
                "card_id": "spirit_twin_flash",
                "name": "双星连闪",
                "kind": "aoe_attack",
                "value": aoe_dmg,
                "desc": f"对所有存活敌人各造成 {aoe_dmg} 点星光伤害",
                "quote": "「双星齐射清场！这波配合真顺手～」",
            }

        target_name = primary.name if primary else "敌人"
        return {
            "card_id": "spirit_lance",
            "name": "星灵星矢",
            "kind": "attack",
            "value": single_dmg,
            "target_name": target_name,
            "desc": f"对「{target_name}」造成 {single_dmg} 点精准星击",
            "quote": "「补上一发星矢，别让它喘息！」",
        }

    def _run_partner_assist(self) -> dict[str, Any]:
        plan = self._choose_partner_plan()
        self.partner_assists += 1
        kind = plan["kind"]
        alive = [e for e in self.enemies if e.alive]

        summary = ""
        if kind == "shield":
            val = int(plan["value"])
            self.block += val
            summary = f"星灵搭档施放「{plan['name']}」，为你增加 {val} 点格挡！{plan['quote']}"
        elif kind == "heal":
            healed = self._heal_player(int(plan["value"]))
            blk = int(plan.get("block", 0))
            self.block += blk
            summary = f"星灵搭档施放「{plan['name']}」，回复 {healed} 点生命并 +{blk} 格挡！{plan['quote']}"
        elif kind == "debuff" and alive:
            target = alive[0]
            dmg = int(plan["value"])
            if target.vulnerable > 0:
                dmg = int(dmg * 1.5)
            self._deal_damage_to_enemy(target, dmg)
            if target.alive:
                target.vulnerable += int(plan.get("vulnerable", 2))
            summary = f"星灵搭档施放「{plan['name']}」，对「{target.name}」造成 {dmg} 伤害并施加易伤！{plan['quote']}"
        elif kind == "aoe_attack" and alive:
            total = 0
            for enemy in alive:
                dmg = int(plan["value"])
                if enemy.vulnerable > 0:
                    dmg = int(dmg * 1.5)
                self._deal_damage_to_enemy(enemy, dmg)
                total += dmg
            summary = f"星灵搭档施放「{plan['name']}」，对全体敌人造成共 {total} 点伤害！{plan['quote']}"
        elif alive:
            target = alive[0]
            dmg = int(plan["value"])
            if target.vulnerable > 0:
                dmg = int(dmg * 1.5)
            self._deal_damage_to_enemy(target, dmg)
            summary = f"星灵搭档施放「{plan['name']}」，对「{target.name}」造成 {dmg} 点伤害！{plan['quote']}"
        else:
            summary = f"星灵搭档为你鼓舞星光！{plan['quote']}"

        result = {
            "card_id": plan["card_id"],
            "name": plan["name"],
            "kind": kind,
            "quote": plan["quote"],
            "summary": summary,
        }
        self.partner_last_action = dict(result)
        self._push_log(summary, kind="partner")
        return result

    def _action_end_turn(self) -> dict[str, Any]:
        self.move_count += 1

        # 1. End-of-turn player effects & discard hand
        if self.end_turn_block > 0:
            self.block += self.end_turn_block
            self._push_log(
                f"轨道护盾触发：回合结束获得 +{self.end_turn_block} 点格挡。",
                kind="power",
            )
        self.discard_pile.extend(self.hand)
        self.hand.clear()

        # 2. Co-op Starlight Spirit Partner assist
        partner_action: dict[str, Any] | None = None
        if self.mode == "coop" and not self._all_enemies_defeated():
            partner_action = self._run_partner_assist()
            if self._all_enemies_defeated():
                victory_msg = self._on_combat_victory()
                event = {
                    "ok": True,
                    "action": "end_turn",
                    "partner_action": partner_action,
                    "enemy_actions": [],
                    "phase": self.phase,
                    "finished": self.finished,
                    "winner": self.winner,
                    "seq": self.seq,
                    "summary": victory_msg,
                }
                self.last_event = dict(event)
                return event

        # 3. Enemy Turn Resolution
        enemy_actions: list[dict[str, Any]] = []
        for enemy in self.enemies:
            if not enemy.alive:
                continue
            enemy.block = 0
            intent = enemy.current_intent
            per_hit = enemy.preview_damage_per_hit(self.vulnerable)
            total_hp_taken = 0
            total_blocked = 0
            revived = False

            if per_hit > 0:
                for _ in range(intent.hits):
                    blk_used = min(self.block, per_hit)
                    self.block -= blk_used
                    hp_loss = max(0, per_hit - blk_used)
                    self.hp = max(0, self.hp - hp_loss)
                    total_blocked += blk_used
                    total_hp_taken += hp_loss
                    if self.hp <= 0:
                        if self.has_relic("phoenix_feather") and not self.phoenix_feather_spent:
                            self.phoenix_feather_spent = True
                            self.hp = max(1, int(round(self.max_hp * 0.35)))
                            self.block += 10
                            revived = True
                            self._push_log(
                                f"星凰羽炽燃触发！抵消致命伤害，回复至 {self.hp} 点生命并获得 10 点格挡！",
                                kind="relic",
                            )
                        else:
                            break

            if intent.block_gain > 0:
                enemy.block += intent.block_gain
            if intent.strength_gain > 0:
                enemy.strength += intent.strength_gain
            if intent.debuff_kind and intent.debuff_amount > 0 and self.hp > 0:
                if intent.debuff_kind == "weak":
                    self.weak += intent.debuff_amount
                elif intent.debuff_kind == "vulnerable":
                    self.vulnerable += intent.debuff_amount
                elif intent.debuff_kind == "frail":
                    self.frail += intent.debuff_amount

            action_parts: list[str] = []
            if per_hit > 0:
                raw_total = per_hit * intent.hits
                if total_hp_taken == 0:
                    action_parts.append(f"攻击 {raw_total}（已完全格挡）")
                elif total_blocked > 0:
                    action_parts.append(
                        f"攻击 {raw_total}（格挡 {total_blocked}，损血 {total_hp_taken}）"
                    )
                else:
                    action_parts.append(f"造成 {total_hp_taken} 点伤害")
            if intent.block_gain > 0:
                action_parts.append(f"护盾 +{intent.block_gain}")
            if intent.strength_gain > 0:
                action_parts.append(f"力量 +{intent.strength_gain}")
            if intent.debuff_kind and intent.debuff_amount > 0:
                debuff_cn = {"weak": "虚弱", "vulnerable": "易伤", "frail": "脆弱"}[
                    intent.debuff_kind
                ]
                action_parts.append(f"施加 {intent.debuff_amount} 层{debuff_cn}")
            e_summary = f"「{enemy.name}」发动「{intent.label}」：" + "，".join(action_parts) + "。"
            self._push_log(e_summary, kind="enemy")
            enemy_actions.append(
                {
                    "enemy_name": enemy.name,
                    "label": intent.label,
                    "hp_damage": total_hp_taken,
                    "blocked": total_blocked,
                    "revived": revived,
                    "summary": e_summary,
                }
            )

            # Tick enemy debuffs and advance intent
            enemy.vulnerable = max(0, enemy.vulnerable - 1)
            enemy.weak = max(0, enemy.weak - 1)
            enemy.intent_cursor = (enemy.intent_cursor + 1) % len(enemy.intents)

            if self.hp <= 0:
                break

        # Check player defeat
        if self.hp <= 0:
            self.finished = True
            self.phase = "finished"
            self.winner = "bot"
            self.status_text = (
                f"你在第 {self.floor} 层（{ACT_NAMES[self.act]}）力竭倒下，星穹攀登止步于此。"
            )
            self._push_log(self.status_text, kind="finish")
            event = {
                "ok": True,
                "action": "end_turn",
                "partner_action": partner_action,
                "enemy_actions": enemy_actions,
                "phase": self.phase,
                "finished": True,
                "winner": "bot",
                "seq": self.seq,
                "summary": self.status_text,
            }
            self.last_event = dict(event)
            return event

        # 4. Prepare next Player Turn
        self.combat_turn += 1
        self.block = 0
        self.vulnerable = max(0, self.vulnerable - 1)
        self.weak = max(0, self.weak - 1)
        self.frail = max(0, self.frail - 1)
        self.cards_played_this_turn = 0
        self.attacks_played_this_turn = 0
        self.skills_played_this_turn = 0
        self.energy = self.max_energy + self.extra_turn_energy

        # Start-of-turn relic hook: Nebula Hourglass
        if self.has_relic("nebula_hourglass"):
            hit_any = False
            for enemy in self.enemies:
                if enemy.alive:
                    self._deal_damage_to_enemy(enemy, 3)
                    hit_any = True
            if hit_any:
                self._push_log("星云沙漏触发：对所有敌人造成 3 点星砂伤害。", kind="relic")
            if self._all_enemies_defeated():
                victory_msg = self._on_combat_victory()
                event = {
                    "ok": True,
                    "action": "end_turn",
                    "partner_action": partner_action,
                    "enemy_actions": enemy_actions,
                    "phase": self.phase,
                    "finished": self.finished,
                    "winner": self.winner,
                    "seq": self.seq,
                    "summary": victory_msg,
                }
                self.last_event = dict(event)
                return event

        draw_n = (
            BASE_HAND_DRAW
            + (1 if self.has_relic("starlight_lens") else 0)
            + self.extra_turn_draw
        )
        self._draw_cards(draw_n)
        self.status_text = (
            f"第 {self.combat_turn} 回合开始：能量 {self.energy}/{self.max_energy}，"
            f"已抽 {len(self.hand)} 张手牌。"
        )
        event = {
            "ok": True,
            "action": "end_turn",
            "combat_turn": self.combat_turn,
            "partner_action": partner_action,
            "enemy_actions": enemy_actions,
            "phase": self.phase,
            "finished": False,
            "winner": None,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    def _acquire_random_relic(self) -> RelicSpec | None:
        unowned = [r for r in RELIC_SPECS if r.relic_id not in self.relic_ids]
        if not unowned:
            return None
        chosen = self._rng.choice(unowned)
        self.relic_ids.append(chosen.relic_id)
        return chosen

    def _roll_reward_cards(self, kind: NodeKind) -> list[CardInstance]:
        """Generate 3 distinct Starlight card rewards weighted by encounter tier."""
        chosen_ids: list[str] = []
        attempts = 0
        while len(chosen_ids) < 3 and attempts < 40:
            attempts += 1
            roll = self._rng.random()
            if kind == "boss":
                pool = REWARD_POOL_RARE if roll < 0.65 else REWARD_POOL_UNCOMMON
            elif kind == "elite":
                if roll < 0.30:
                    pool = REWARD_POOL_RARE
                elif roll < 0.78:
                    pool = REWARD_POOL_UNCOMMON
                else:
                    pool = REWARD_POOL_COMMON
            else:
                if roll < 0.12:
                    pool = REWARD_POOL_RARE
                elif roll < 0.48:
                    pool = REWARD_POOL_UNCOMMON
                else:
                    pool = REWARD_POOL_COMMON
            cid = self._rng.choice(pool)
            if cid not in chosen_ids:
                chosen_ids.append(cid)

        upgraded_chance = 0.25 if self.act == 3 else (0.12 if self.act == 2 else 0.0)
        return [
            self._make_card(cid, upgraded=(self._rng.random() < upgraded_chance))
            for cid in chosen_ids
        ]

    def _clear_combat_piles(self) -> None:
        self.hand.clear()
        self.draw_pile.clear()
        self.discard_pile.clear()
        self.exhaust_pile.clear()
        self.block = 0
        self.strength = 0
        self.dexterity = 0
        self.vulnerable = 0
        self.weak = 0
        self.frail = 0
        self.end_turn_block = 0
        self.extra_turn_energy = 0
        self.extra_turn_draw = 0
        self.attack_block_bonus = 0
        self.combat_turn = 0

    def _on_combat_victory(self) -> str:
        kind = self.current_encounter_kind
        self.run_stats["combats_won"] += 1
        self.run_stats["floors_cleared"] = max(self.run_stats["floors_cleared"], self.floor)
        if kind == "elite":
            self.run_stats["elites_defeated"] += 1
        elif kind == "boss":
            self.run_stats["bosses_defeated"] += 1

        # Lunar Chalice post-combat heal
        chalice_heal = 0
        if self.has_relic("lunar_chalice"):
            chalice_heal = self._heal_player(6)

        # Gold reward
        base_gold = {"battle": 28, "elite": 52, "boss": 85}.get(kind, 28) + self.act * 8
        if self.has_relic("astral_coin"):
            base_gold = int(round(base_gold * 1.4))
        gained_gold = self._gain_gold(base_gold)

        # Final Boss victory check (Act 3 Floor 12)
        if kind == "boss" and self.floor >= TOTAL_FLOORS:
            self._clear_combat_piles()
            self.finished = True
            self.phase = "finished"
            self.winner = "human"
            mode_label = "双星携手" if self.mode == "coop" else "孤星登顶"
            self.status_text = (
                f"击败最终首领「虚空星穹龙」！{mode_label}征服全部 12 层星穹，"
                f"荣耀通关！（总分 {self._compute_score()}）"
            )
            self._push_log(self.status_text, kind="finish")
            return self.status_text

        # Relic reward for Elites & Act 1/2 Bosses
        gained_relic: RelicSpec | None = None
        if kind in {"elite", "boss"}:
            gained_relic = self._acquire_random_relic()
            if gained_relic is None:
                gained_gold += self._gain_gold(55)

        # Act clear rest heal for Act 1 & Act 2 Bosses
        act_heal = 0
        if kind == "boss":
            missing = max(0, self.max_hp - self.hp)
            act_heal = self._heal_player(max(12, int(round(missing * 0.45))))

        self._clear_combat_piles()
        self.reward_choices = self._roll_reward_cards(kind)
        self.reward_meta = {
            "source_kind": kind,
            "gold_gained": gained_gold,
            "relic_gained": (
                {
                    "relic_id": gained_relic.relic_id,
                    "name": gained_relic.name,
                    "icon": gained_relic.icon,
                    "desc": gained_relic.desc,
                }
                if gained_relic is not None
                else None
            ),
            "heal_gained": chalice_heal + act_heal,
        }
        self.phase = "reward"

        notes = [f"获得 {gained_gold} 金币"]
        if gained_relic is not None:
            notes.append(f"获得遗物「{gained_relic.name}」")
        if chalice_heal + act_heal > 0:
            notes.append(f"回复 {chalice_heal + act_heal} 点生命")
        self.status_text = (
            f"第 {self.floor} 层战斗胜利！{'，'.join(notes)}。请从 3 张战利品卡牌中选择 1 张加入牌组（或跳过）。"
        )
        self._push_log(self.status_text, kind="reward")
        return self.status_text

    # ------------------------------------------------------------------
    # Phase 3: Post-Combat Reward
    # ------------------------------------------------------------------

    def _action_pick_card(self, data: dict[str, Any]) -> dict[str, Any]:
        if not self.reward_choices:
            raise ValueError("当前没有可选战利品卡牌")

        chosen: CardInstance | None = None
        if "index" in data and data["index"] is not None:
            idx = data["index"]
            if not _is_strict_int(idx) or not (0 <= idx < len(self.reward_choices)):
                raise ValueError("战利品卡牌索引无效")
            chosen = self.reward_choices[idx]
        else:
            cid = str(data.get("card_id", "")).strip()
            for item in self.reward_choices:
                if item.card_id == cid or item.uid == cid:
                    chosen = item
                    break
            if chosen is None:
                raise ValueError("所选战利品卡牌不在当前奖励列表中")

        self.deck.append(chosen)
        self.reward_choices = []
        self.reward_meta = None
        self.phase = "map"
        self.move_count += 1
        self.status_text = f"将「{chosen.display_name}」收入牌组！请选择下一层星图节点。"
        self._push_log(self.status_text, kind="reward")

        event = {
            "ok": True,
            "action": "pick_card",
            "card_id": chosen.card_id,
            "card_name": chosen.display_name,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    def _action_skip_reward(self) -> dict[str, Any]:
        self.reward_choices = []
        self.reward_meta = None
        bonus = self._gain_gold(SKIP_REWARD_GOLD)
        self.phase = "map"
        self.move_count += 1
        self.status_text = f"跳过加牌，回收 {bonus} 金币星尘。请选择下一层星图节点。"
        self._push_log(self.status_text, kind="reward")

        event = {
            "ok": True,
            "action": "skip_reward",
            "gold_gained": bonus,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    # ------------------------------------------------------------------
    # Phase 4: Campfire (Rest / Upgrade)
    # ------------------------------------------------------------------

    def _campfire_rest_amount(self) -> int:
        return max(1, int(round(self.max_hp * 0.30)))

    def _action_campfire_rest(self) -> dict[str, Any]:
        healed = self._heal_player(self._campfire_rest_amount())
        self.run_stats["floors_cleared"] = max(self.run_stats["floors_cleared"], self.floor)
        self.phase = "map"
        self.move_count += 1
        self.status_text = f"在星火营地安然休整，回复 {healed} 点生命（{self.hp}/{self.max_hp}）。请选择下一层路线。"
        self._push_log(self.status_text, kind="campfire")

        event = {
            "ok": True,
            "action": "rest",
            "healed": healed,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    def _action_campfire_upgrade(self, data: dict[str, Any]) -> dict[str, Any]:
        raw_idx = data.get("deck_index")
        if raw_idx is None:
            raw_idx = data.get("index")
        if not _is_strict_int(raw_idx) or not (0 <= raw_idx < len(self.deck)):
            raise ValueError("要强化的卡牌索引无效")

        card = self.deck[raw_idx]
        if card.upgraded:
            raise ValueError(f"「{card.display_name}」已经强化过了，请选择其他卡牌")

        card.upgraded = True
        self.run_stats["floors_cleared"] = max(self.run_stats["floors_cleared"], self.floor)
        self.phase = "map"
        self.move_count += 1
        self.status_text = f"在星火中锻造完成！「{card.display_name}」威力提升！请选择下一层路线。"
        self._push_log(self.status_text, kind="campfire")

        event = {
            "ok": True,
            "action": "upgrade",
            "deck_index": raw_idx,
            "card_id": card.card_id,
            "card_name": card.display_name,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    # ------------------------------------------------------------------
    # Phase 5: Starlight Shop
    # ------------------------------------------------------------------

    def _open_shop(self) -> None:
        self.phase = "shop"
        c_common = self._rng.choice(REWARD_POOL_COMMON)
        c_uncommon = self._rng.choice(REWARD_POOL_UNCOMMON)
        c_rare = self._rng.choice(REWARD_POOL_RARE)

        shop_cards: list[dict[str, Any]] = []
        for idx, cid in enumerate((c_common, c_uncommon, c_rare)):
            inst = self._make_card(cid, upgraded=(self.act == 3 and idx == 0))
            base_price = CARD_BASE_PRICES[inst.spec.rarity]
            shop_cards.append(
                {
                    "index": idx,
                    "card": inst,
                    "price": self._discount_price(base_price),
                    "sold": False,
                }
            )

        unowned_relics = [r for r in RELIC_SPECS if r.relic_id not in self.relic_ids]
        self._rng.shuffle(unowned_relics)
        shop_relics: list[dict[str, Any]] = []
        for idx, rspec in enumerate(unowned_relics[:2]):
            shop_relics.append(
                {
                    "index": idx,
                    "relic_id": rspec.relic_id,
                    "name": rspec.name,
                    "rarity": rspec.rarity,
                    "icon": rspec.icon,
                    "desc": rspec.desc,
                    "price": self._discount_price(rspec.shop_price),
                    "sold": False,
                }
            )

        self.shop_items = {
            "cards": shop_cards,
            "relics": shop_relics,
            "heal": {
                "price": self._discount_price(SHOP_HEAL_BASE_PRICE),
                "heal_amount": max(12, int(round(self.max_hp * 0.30))),
                "purchased": False,
            },
            "discount_pct": 20 if self.has_relic("astral_coin") else 0,
        }
        self.status_text = f"进入第 {self.floor} 层星港商栈（当前持有 {self.gold} 金币），可选购卡牌、遗物或治疗后离开。"
        self._push_log(self.status_text, kind="shop")

    def _reprice_shop_after_discount(self) -> None:
        if not self.shop_items:
            return
        self.shop_items["discount_pct"] = 20
        for item in self.shop_items["cards"]:
            if not item["sold"]:
                base = CARD_BASE_PRICES[item["card"].spec.rarity]
                item["price"] = self._discount_price(base)
        for item in self.shop_items["relics"]:
            if not item["sold"]:
                base = RELIC_CATALOG[item["relic_id"]].shop_price
                item["price"] = self._discount_price(base)
        heal_info = self.shop_items["heal"]
        if not heal_info["purchased"]:
            heal_info["price"] = self._discount_price(SHOP_HEAL_BASE_PRICE)

    def _action_shop_buy_card(self, data: dict[str, Any]) -> dict[str, Any]:
        if not self.shop_items:
            raise ValueError("当前不在商栈中")
        idx = data.get("index")
        cards = self.shop_items["cards"]
        if not _is_strict_int(idx) or not (0 <= idx < len(cards)):
            raise ValueError("商品卡牌索引无效")
        item = cards[idx]
        if item["sold"]:
            raise ValueError("该卡牌已售罄")
        price = int(item["price"])
        if self.gold < price:
            raise ValueError(f"金币不足（需要 {price}，当前 {self.gold}）")

        self.gold -= price
        item["sold"] = True
        bought: CardInstance = item["card"]
        self.deck.append(bought)
        self.move_count += 1
        self.status_text = f"花费 {price} 金币购入卡牌「{bought.display_name}」（剩余 {self.gold} 金币）。"
        self._push_log(self.status_text, kind="shop")

        event = {
            "ok": True,
            "action": "buy_card",
            "index": idx,
            "card_id": bought.card_id,
            "card_name": bought.display_name,
            "price": price,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    def _action_shop_buy_relic(self, data: dict[str, Any]) -> dict[str, Any]:
        if not self.shop_items:
            raise ValueError("当前不在商栈中")
        idx = data.get("index")
        relics = self.shop_items["relics"]
        if not _is_strict_int(idx) or not (0 <= idx < len(relics)):
            raise ValueError("商品遗物索引无效")
        item = relics[idx]
        if item["sold"]:
            raise ValueError("该遗物已售罄")
        price = int(item["price"])
        if self.gold < price:
            raise ValueError(f"金币不足（需要 {price}，当前 {self.gold}）")

        self.gold -= price
        item["sold"] = True
        relic_id = str(item["relic_id"])
        self.relic_ids.append(relic_id)
        if relic_id == "astral_coin":
            self._reprice_shop_after_discount()
        self.move_count += 1
        self.status_text = f"花费 {price} 金币购入遗物「{item['name']}」（剩余 {self.gold} 金币）。"
        self._push_log(self.status_text, kind="shop")

        event = {
            "ok": True,
            "action": "buy_relic",
            "index": idx,
            "relic_id": relic_id,
            "relic_name": item["name"],
            "price": price,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    def _action_shop_heal(self) -> dict[str, Any]:
        if not self.shop_items:
            raise ValueError("当前不在商栈中")
        heal_info = self.shop_items["heal"]
        if heal_info["purchased"]:
            raise ValueError("本商栈的星露治疗已购买过")
        if self.hp >= self.max_hp:
            raise ValueError("生命值已满，无需购买治疗")
        price = int(heal_info["price"])
        if self.gold < price:
            raise ValueError(f"金币不足（需要 {price}，当前 {self.gold}）")

        self.gold -= price
        heal_info["purchased"] = True
        healed = self._heal_player(int(heal_info["heal_amount"]))
        self.move_count += 1
        self.status_text = (
            f"花费 {price} 金币享用星露治疗，回复 {healed} 点生命（{self.hp}/{self.max_hp}）。"
        )
        self._push_log(self.status_text, kind="shop")

        event = {
            "ok": True,
            "action": "heal_shop",
            "healed": healed,
            "price": price,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    def _action_shop_leave(self) -> dict[str, Any]:
        self.shop_items = None
        self.run_stats["floors_cleared"] = max(self.run_stats["floors_cleared"], self.floor)
        self.phase = "map"
        self.move_count += 1
        self.status_text = "离开星港商栈，继续星穹之旅！请选择下一层路线。"
        self._push_log(self.status_text, kind="shop")

        event = {
            "ok": True,
            "action": "leave_shop",
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    # ------------------------------------------------------------------
    # Phase 6: Curated Starlight Random Encounters
    # ------------------------------------------------------------------

    def _open_event(self) -> None:
        self.phase = "event"
        unseen = [ev for ev in EVENT_CATALOG if ev["event_id"] not in self._seen_events]
        pool = unseen if unseen else list(EVENT_CATALOG)
        chosen = self._rng.choice(pool)
        self._seen_events.add(chosen["event_id"])
        self.event_data = {
            "event_id": chosen["event_id"],
            "title": chosen["title"],
            "desc": chosen["desc"],
            "options": [dict(opt) for opt in chosen["options"]],
        }
        self.status_text = f"第 {self.floor} 层触发奇遇「{chosen['title']}」：请做出你的抉择。"
        self._push_log(self.status_text, kind="event")

    def _lose_hp_nonlethal(self, amount: int) -> int:
        if amount <= 0 or self.hp <= 1:
            return 0
        before = self.hp
        self.hp = max(1, self.hp - amount)
        return before - self.hp

    def _upgrade_random_deck_card(self) -> CardInstance | None:
        candidates = [c for c in self.deck if not c.upgraded]
        if not candidates:
            return None
        chosen = self._rng.choice(candidates)
        chosen.upgraded = True
        return chosen

    def _action_choose_event(self, data: dict[str, Any]) -> dict[str, Any]:
        if not self.event_data:
            raise ValueError("当前没有进行中的奇遇事件")
        option = data.get("option")
        options = self.event_data["options"]
        if not _is_strict_int(option) or not (0 <= option < len(options)):
            raise ValueError("奇遇选项索引无效")

        ev_id = self.event_data["event_id"]
        title = self.event_data["title"]
        outcome = ""

        if ev_id == "star_forge":
            if option == 0:
                lost = self._lose_hp_nonlethal(6)
                upgraded = self._upgrade_random_deck_card()
                if upgraded is not None:
                    outcome = f"在古老星炉中淬炼成功（失去 {lost} 生命），「{upgraded.display_name}」完成强化！"
                else:
                    bonus = self._gain_gold(40)
                    outcome = f"牌组已全部强化，星炉赠予你 {bonus} 金币（失去 {lost} 生命）。"
            else:
                bonus = self._gain_gold(45)
                outcome = f"拾取炉边星渣获得 {bonus} 金币，安然启程。"

        elif ev_id == "wandering_astronomer":
            if option == 0:
                if self.gold >= 55:
                    self.gold -= 55
                    cost_txt = "支付 55 金币"
                else:
                    spent = self.gold
                    self.gold = 0
                    lost = self._lose_hp_nonlethal(5)
                    cost_txt = f"付尽 {spent} 金币并以 {lost} 点星血补足"
                relic = self._acquire_random_relic()
                if relic is not None:
                    outcome = f"{cost_txt}，从观星师手中换得遗物「{relic.name}」！"
                else:
                    bonus = self._gain_gold(80)
                    outcome = f"{cost_txt}，你已集齐全部遗物，观星师回赠 {bonus} 金币！"
            else:
                healed = self._heal_player(12)
                cid = self._rng.choice(REWARD_POOL_UNCOMMON + REWARD_POOL_RARE)
                card = self._make_card(cid)
                self.deck.append(card)
                outcome = f"聆听古老星谕，回复 {healed} 点生命并领悟卡牌「{card.display_name}」！"

        elif ev_id == "void_altar":
            if option == 0:
                lost = self._lose_hp_nonlethal(12)
                self.max_hp += 8
                self.hp = min(self.max_hp, self.hp + 8)
                cid = self._rng.choice(REWARD_POOL_RARE)
                card = self._make_card(cid)
                self.deck.append(card)
                outcome = (
                    f"献祭 {lost} 点血辉，获得最大生命 +8 与稀有卡牌「{card.display_name}」！"
                )
            else:
                healed = self._heal_player(10)
                bonus = self._gain_gold(35)
                outcome = f"净化虚空祭坛，回复 {healed} 点生命并获得 {bonus} 金币。"

        elif ev_id == "crystal_spring":
            if option == 0:
                self.max_hp += 4
                healed = self._heal_player(int(round(self.max_hp * 0.35)))
                outcome = f"痛饮星露灵泉，最大生命 +4 并回复 {healed} 点生命！"
            else:
                bonus = self._gain_gold(55)
                upgraded = self._upgrade_random_deck_card()
                up_txt = f"，并强化了「{upgraded.display_name}」" if upgraded else ""
                outcome = f"装瓶星露换得 {bonus} 金币{up_txt}！"

        elif ev_id == "sunken_vault":
            if option == 0:
                lost = self._lose_hp_nonlethal(10)
                bonus = self._gain_gold(50)
                relic = self._acquire_random_relic()
                relic_txt = f"与遗物「{relic.name}」" if relic else "与额外珍宝"
                if relic is None:
                    bonus += self._gain_gold(40)
                outcome = f"硬扛警报（失去 {lost} 生命）闯入沉星宝库，夺得 {bonus} 金币{relic_txt}！"
            else:
                bonus = self._gain_gold(65)
                outcome = f"巧妙绕开警报，安全搜刮 {bonus} 金币！"

        elif ev_id == "nebula_mirror":
            if option == 0:
                lost = self._lose_hp_nonlethal(5)
                rarity_rank = {"rare": 3, "uncommon": 2, "common": 1, "starter": 0}
                best_card = max(
                    self.deck,
                    key=lambda c: (rarity_rank[c.spec.rarity], int(c.upgraded)),
                )
                dup = self._make_card(best_card.card_id, upgraded=best_card.upgraded)
                self.deck.append(dup)
                outcome = f"星镜映照成功（失去 {lost} 生命），复制了「{dup.display_name}」加入牌组！"
            else:
                starters = [i for i, c in enumerate(self.deck) if c.spec.rarity == "starter"]
                removed_txt = ""
                if starters and len(self.deck) > 5:
                    removed = self.deck.pop(starters[0])
                    removed_txt = f"移除基础牌「{removed.display_name}」精简卡组，"
                bonus = self._gain_gold(30)
                outcome = f"碎镜悟道：{removed_txt}获得 {bonus} 金币！"

        self.event_data = None
        self.run_stats["floors_cleared"] = max(self.run_stats["floors_cleared"], self.floor)
        self.phase = "map"
        self.move_count += 1
        self.status_text = f"奇遇「{title}」结算：{outcome} 请选择下一层星图节点。"
        self._push_log(self.status_text, kind="event")

        event = {
            "ok": True,
            "action": "choose_event",
            "event_id": ev_id,
            "option": option,
            "phase": self.phase,
            "seq": self.seq,
            "summary": self.status_text,
        }
        self.last_event = dict(event)
        return event

    # ------------------------------------------------------------------
    # Scoring & Public Snapshot
    # ------------------------------------------------------------------

    def _compute_score(self) -> int:
        base = (
            self.run_stats["floors_cleared"] * 45
            + self.run_stats["elites_defeated"] * 80
            + self.run_stats["bosses_defeated"] * 150
            + len(self.relic_ids) * 35
            + self.gold // 2
        )
        if self.winner == "human":
            base += 500
        if self.difficulty == "hard":
            base = int(round(base * 1.25))
        return base

    def _legal_actions_for(self, viewer_role: str) -> list[str]:
        if self.finished or viewer_role == "spectator":
            return []
        if self.phase == "map":
            return ["choose_node"]
        if self.phase == "combat":
            return ["play_card", "end_turn"]
        if self.phase == "reward":
            return ["pick_card", "skip_reward"]
        if self.phase == "campfire":
            return ["rest", "upgrade"]
        if self.phase == "shop":
            return ["buy_card", "buy_relic", "heal_shop", "leave_shop"]
        if self.phase == "event":
            return ["choose_event"]
        return []

    def _serialize_hand(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        primary_enemy = next((e for e in self.enemies if e.alive), None)
        for idx, card in enumerate(self.hand):
            spec = card.spec
            up = card.upgraded
            eff_cost = self._effective_card_cost(card)
            base_dmg = spec.upgraded_damage if up else spec.damage
            hits = spec.upgraded_hits if up else spec.hits
            skill_bonus = spec.upgraded_skill_bonus_damage if up else spec.skill_bonus_damage
            if skill_bonus > 0 and self.skills_played_this_turn > 0:
                base_dmg += skill_bonus
            if spec.block_as_damage:
                base_dmg += self.block
            base_blk = spec.upgraded_block if up else spec.block

            item = card.to_dict(index=idx)
            item["cost"] = eff_cost
            item["playable"] = self.phase == "combat" and self.energy >= eff_cost
            item["preview_damage"] = (
                self._compute_player_damage(base_dmg, primary_enemy) * hits
                if base_dmg > 0
                else 0
            )
            item["preview_block"] = (
                self._compute_player_block(base_blk) if base_blk > 0 else 0
            )
            out.append(item)
        return out

    def _serialize_shop(self) -> dict[str, Any] | None:
        if not self.shop_items:
            return None
        cards_out: list[dict[str, Any]] = []
        for entry in self.shop_items["cards"]:
            card_inst: CardInstance = entry["card"]
            cdict = card_inst.to_dict(index=entry["index"])
            cdict["price"] = entry["price"]
            cdict["sold"] = entry["sold"]
            cdict["affordable"] = (not entry["sold"]) and self.gold >= entry["price"]
            cards_out.append(cdict)

        relics_out: list[dict[str, Any]] = []
        for entry in self.shop_items["relics"]:
            rdict = dict(entry)
            rdict["affordable"] = (not entry["sold"]) and self.gold >= entry["price"]
            relics_out.append(rdict)

        heal_info = dict(self.shop_items["heal"])
        heal_info["affordable"] = (
            (not heal_info["purchased"])
            and self.hp < self.max_hp
            and self.gold >= heal_info["price"]
        )
        return {
            "cards": cards_out,
            "relics": relics_out,
            "heal": heal_info,
            "discount_pct": self.shop_items["discount_pct"],
        }

    def _serialize_partner(self) -> dict[str, Any] | None:
        if self.mode != "coop":
            return None
        return {
            "name": "星灵搭档 · 露米娜",
            "title": "星穹共攀灵伴",
            "aura": "星光共鸣",
            "aura_desc": "每回合结束自动施放 1 张星灵协同牌（护盾 / 治愈 / 破防 / 星击），随星域层数成长。",
            "assists_count": self.partner_assists,
            "deck": [
                {"name": "星灵护壁", "kind": "shield", "desc": f"+{7 + self.act * 2} 格挡"},
                {"name": "星辉治愈", "kind": "heal", "desc": f"+{5 + self.act * 2} 生命 & +4 格挡"},
                {"name": "破星印记", "kind": "debuff", "desc": f"{5 + self.act * 2} 伤害 + 2 易伤"},
                {"name": "双星连闪", "kind": "attack", "desc": f"单体 {7 + self.act * 3} / 全体 {5 + self.act * 2} 伤害"},
            ],
            "next_preview": (
                self._choose_partner_plan()
                if self.phase == "combat" and not self.finished
                else None
            ),
            "last_action": (
                dict(self.partner_last_action) if self.partner_last_action else None
            ),
        }

    def public_snapshot(self, viewer_role: str = "human") -> dict[str, Any]:
        """Return complete 100% JSON-serializable Spire Climb state snapshot."""
        avail_ids = set(self._available_node_ids())
        map_out = [
            {
                "node_id": n.node_id,
                "act": n.act,
                "floor": n.floor,
                "lane": n.lane,
                "kind": n.kind,
                "label": n.label,
                "subtitle": n.subtitle,
                "is_boss": n.is_boss,
                "next_ids": list(n.next_ids),
                "visited": n.visited,
                "available": n.node_id in avail_ids,
                "current": n.node_id == self.current_node_id,
            }
            for n in self.map_nodes
        ]

        relics_out: list[dict[str, Any]] = []
        for rid in self.relic_ids:
            spec = RELIC_CATALOG[rid]
            r_obj: dict[str, Any] = {
                "relic_id": spec.relic_id,
                "name": spec.name,
                "rarity": spec.rarity,
                "icon": spec.icon,
                "desc": spec.desc,
            }
            if rid == "phoenix_feather":
                r_obj["spent"] = self.phoenix_feather_spent
            relics_out.append(r_obj)

        campfire_info = (
            {
                "rest_heal": self._campfire_rest_amount(),
                "upgradable_indices": [
                    idx for idx, c in enumerate(self.deck) if not c.upgraded
                ],
            }
            if self.phase == "campfire"
            else None
        )

        stats_out = dict(self.run_stats)
        stats_out["score"] = self._compute_score()

        return {
            "game_type": self.game_type,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "turn": self.turn,
            "finished": self.finished,
            "winner": self.winner,
            "move_count": self.move_count,
            "seq": self.seq,
            "status_text": self.status_text,
            "phase": self.phase,
            "act": self.act,
            "act_name": ACT_NAMES[self.act],
            "acts_total": TOTAL_ACTS,
            "floor": self.floor,
            "total_floors": TOTAL_FLOORS,
            "current_node_id": self.current_node_id,
            "available_node_ids": self._available_node_ids(),
            "visited_node_ids": list(self.visited_node_ids),
            "map_nodes": map_out,
            "player": {
                "hp": self.hp,
                "max_hp": self.max_hp,
                "block": self.block,
                "energy": self.energy,
                "max_energy": self.max_energy,
                "gold": self.gold,
                "strength": self.strength,
                "dexterity": self.dexterity,
                "vulnerable": self.vulnerable,
                "weak": self.weak,
                "frail": self.frail,
                "end_turn_block": self.end_turn_block,
                "extra_turn_energy": self.extra_turn_energy,
                "extra_turn_draw": self.extra_turn_draw,
                "attack_block_bonus": self.attack_block_bonus,
                "attacks_played_combat": self.attacks_played_combat,
                "void_mirror_ready": (
                    self.phase == "combat"
                    and self.has_relic("void_mirror")
                    and self.cards_played_combat == 0
                ),
            },
            "relics": relics_out,
            "hand": self._serialize_hand(),
            "draw_count": len(self.draw_pile),
            "discard_count": len(self.discard_pile),
            "exhaust_count": len(self.exhaust_pile),
            "deck": [c.to_dict(deck_index=idx) for idx, c in enumerate(self.deck)],
            "combat_turn": self.combat_turn,
            "enemies": [
                e.to_dict(idx, self.vulnerable) for idx, e in enumerate(self.enemies)
            ],
            "reward_choices": [
                c.to_dict(index=idx) for idx, c in enumerate(self.reward_choices)
            ],
            "reward_meta": dict(self.reward_meta) if self.reward_meta else None,
            "shop_items": self._serialize_shop(),
            "event_data": (
                {
                    "event_id": self.event_data["event_id"],
                    "title": self.event_data["title"],
                    "desc": self.event_data["desc"],
                    "options": [dict(o) for o in self.event_data["options"]],
                }
                if self.event_data
                else None
            ),
            "campfire_info": campfire_info,
            "partner": self._serialize_partner(),
            "combat_log": [dict(entry) for entry in self.combat_log[-24:]],
            "last_event": dict(self.last_event) if self.last_event else None,
            "run_stats": stats_out,
            "legal_actions": self._legal_actions_for(viewer_role),
        }
