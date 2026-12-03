from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

RaidPhase = Literal["player_turn", "finished"]
IntentKind = Literal["attack_human", "attack_bot", "aoe_sweep", "fortify", "charge_burst"]

TOTAL_STAGES = 3
HERO_MAX_HP = 30
PLAYER_MAX_ENERGY = 3
HAND_DRAW_SIZE = 4
BOND_MAX = 100
STAGE_CLEAR_HEAL = 6
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

DIFFICULTY_SCALE: dict[Difficulty, tuple[float, int]] = {
    # (boss_hp_multiplier, boss_damage_delta)
    "easy": (0.85, -1),
    "normal": (1.0, 0),
    "hard": (1.2, 2),
}

BOSS_STAGES: tuple[dict[str, Any], ...] = (
    {
        "stage": 1,
        "name": "迷雾傀儡",
        "base_hp": 36,
        "intents": (
            ("attack_human", "暗雾重拳", 8, "human"),
            ("fortify", "迷雾甲胄", 8, "boss"),
            ("attack_bot", "幻影挥击", 8, "bot"),
            ("aoe_sweep", "寒雾横扫", 6, "both"),
        ),
    },
    {
        "stage": 2,
        "name": "曜石巨像",
        "base_hp": 52,
        "intents": (
            ("attack_human", "曜石崩砸", 10, "human"),
            ("aoe_sweep", "震地冲击", 7, "both"),
            ("fortify", "黑曜壁垒", 10, "boss"),
            ("attack_bot", "巨臂碾压", 10, "bot"),
            ("charge_burst", "熔核爆裂", 13, "human"),
        ),
    },
    {
        "stage": 3,
        "name": "星穹古龙",
        "base_hp": 68,
        "intents": (
            ("aoe_sweep", "星尘吐息", 8, "both"),
            ("attack_human", "龙爪撕裂", 11, "human"),
            ("fortify", "星穹龙鳞", 12, "boss"),
            ("attack_bot", "龙尾横拍", 11, "bot"),
            ("charge_burst", "陨星终焉", 15, "human"),
        ),
    },
)


@dataclass(frozen=True, slots=True)
class RaidCard:
    """One tactical card in the player's raid deck."""

    card_id: str
    name: str
    cost: int
    kind: str
    value: int
    bond_gain: int
    desc: str
    target_mode: Literal["boss", "ally", "none"]

    def as_dict(self, index: int) -> dict[str, Any]:
        return {
            "index": index,
            "id": self.card_id,
            "name": self.name,
            "cost": self.cost,
            "kind": self.kind,
            "value": self.value,
            "desc": self.desc,
            "target_mode": self.target_mode,
        }


CARD_CATALOG: dict[str, RaidCard] = {
    "star_slash": RaidCard(
        card_id="star_slash",
        name="星刃斩",
        cost=1,
        kind="attack",
        value=7,
        bond_gain=10,
        desc="对首领造成 7 点伤害，羁绊 +10",
        target_mode="boss",
    ),
    "jade_ward": RaidCard(
        card_id="jade_ward",
        name="玉翠护壁",
        cost=1,
        kind="block",
        value=7,
        bond_gain=10,
        desc="为指定队友施加 7 点护盾，羁绊 +10",
        target_mode="ally",
    ),
    "armor_break": RaidCard(
        card_id="armor_break",
        name="破甲印记",
        cost=1,
        kind="debuff",
        value=4,
        bond_gain=12,
        desc="造成 4 点伤害并施加 2 回合易伤（受伤 +50%），羁绊 +12",
        target_mode="boss",
    ),
    "spirit_charge": RaidCard(
        card_id="spirit_charge",
        name="灵能充能",
        cost=1,
        kind="charge",
        value=25,
        bond_gain=25,
        desc="羁绊 +25，抽 1 张牌并返还 1 点能量",
        target_mode="none",
    ),
    "gale_combo": RaidCard(
        card_id="gale_combo",
        name="疾风连击",
        cost=2,
        kind="multi_attack",
        value=12,
        bond_gain=16,
        desc="连续 2 段打击共造成 12 点伤害（2×6），羁绊 +16",
        target_mode="boss",
    ),
    "guardian_prayer": RaidCard(
        card_id="guardian_prayer",
        name="守护祈愿",
        cost=1,
        kind="heal_shield",
        value=4,
        bond_gain=15,
        desc="为双方恢复 4 点生命并各获 4 点护盾，羁绊 +15",
        target_mode="none",
    ),
}

STARTER_DECK_IDS: tuple[str, ...] = (
    "star_slash",
    "star_slash",
    "star_slash",
    "jade_ward",
    "jade_ward",
    "jade_ward",
    "armor_break",
    "armor_break",
    "spirit_charge",
    "gale_combo",
    "gale_combo",
    "guardian_prayer",
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _secure_shuffle(items: list[Any]) -> None:
    for idx in range(len(items) - 1, 0, -1):
        swap = secrets.randbelow(idx + 1)
        items[idx], items[swap] = items[swap], items[idx]


@dataclass(slots=True)
class BossRaidGame:
    """Authoritative 1v1 Cooperative Boss Raid (双人秘境共斗) tactical card battler."""

    difficulty: Difficulty = "normal"
    phase: RaidPhase = "player_turn"
    turn_number: int = 1
    finished: bool = False
    coop_won: bool = False
    winner: str = ""
    draw: bool = False
    stage: int = 1
    boss_name: str = ""
    boss_hp: int = 0
    boss_max_hp: int = 0
    boss_block: int = 0
    boss_vulnerable: int = 0
    boss_intent: dict[str, Any] = field(default_factory=dict)
    human_hp: int = HERO_MAX_HP
    human_max_hp: int = HERO_MAX_HP
    human_block: int = 0
    human_energy: int = PLAYER_MAX_ENERGY
    human_max_energy: int = PLAYER_MAX_ENERGY
    bot_hp: int = HERO_MAX_HP
    bot_max_hp: int = HERO_MAX_HP
    bot_block: int = 0
    bond_gauge: int = 0
    hand: list[RaidCard] = field(default_factory=list)
    draw_pile: list[RaidCard] = field(default_factory=list)
    discard_pile: list[RaidCard] = field(default_factory=list)
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _intent_cursor: int = field(default=0, repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if not self.draw_pile and not self.hand and not self.discard_pile:
            self.draw_pile = [CARD_CATALOG[cid] for cid in STARTER_DECK_IDS]
            _secure_shuffle(self.draw_pile)
            self._draw_cards(HAND_DRAW_SIZE)
        if not self.boss_name or self.boss_max_hp <= 0:
            self._spawn_boss(self.stage)

    def play_card(
        self, card_index: int, target: str | None = ""
    ) -> dict[str, Any]:
        """Play one tactical card from the player's hand."""
        if self.finished:
            raise ValueError("本局秘境共斗已经结束")
        if self.phase != "player_turn":
            raise ValueError("当前不是玩家出牌阶段")
        if not _is_strict_int(card_index) or not (0 <= card_index < len(self.hand)):
            raise ValueError("卡牌索引超出范围")

        card = self.hand[card_index]
        if self.human_energy < card.cost:
            raise ValueError(f"能量不足（需要 {card.cost}，当前 {self.human_energy}）")

        self.hand.pop(card_index)
        self.human_energy -= card.cost
        self.discard_pile.append(card)

        norm_target = str(target or "").strip().lower()
        dealt_damage = 0
        gained_block = 0
        healed = 0
        drew_extra = 0
        resolved_target = "boss"

        if card.kind == "attack":
            dealt_damage = self._deal_damage_to_boss(card.value)
            resolved_target = "boss"
        elif card.kind == "multi_attack":
            hit_dmg = card.value // 2
            dealt_damage = self._deal_damage_to_boss(hit_dmg) + self._deal_damage_to_boss(hit_dmg)
            resolved_target = "boss"
        elif card.kind == "debuff":
            dealt_damage = self._deal_damage_to_boss(card.value)
            self.boss_vulnerable += 2
            resolved_target = "boss"
        elif card.kind == "block":
            ally = "bot" if norm_target == "bot" else "human"
            if ally == "bot":
                self.bot_block += card.value
            else:
                self.human_block += card.value
            gained_block = card.value
            resolved_target = ally
        elif card.kind == "charge":
            self.human_energy = min(self.human_max_energy + 2, self.human_energy + 1)
            drew_extra = self._draw_cards(1)
            resolved_target = "team"
        elif card.kind == "heal_shield":
            self.human_hp = min(self.human_max_hp, self.human_hp + card.value)
            self.bot_hp = min(self.bot_max_hp, self.bot_hp + card.value)
            self.human_block += card.value
            self.bot_block += card.value
            healed = card.value
            gained_block = card.value
            resolved_target = "both"

        self.bond_gauge = min(BOND_MAX, self.bond_gauge + card.bond_gain)

        stage_cleared = False
        if self.boss_hp <= 0:
            stage_cleared = self._on_boss_defeated()

        event: dict[str, Any] = {
            "action": "play_card",
            "actor": "human",
            "card_id": card.card_id,
            "card_name": card.name,
            "target": resolved_target,
            "damage": dealt_damage,
            "block": gained_block,
            "healed": healed,
            "drew_extra": drew_extra,
            "bond_gauge": self.bond_gauge,
            "stage": self.stage,
            "stage_cleared": stage_cleared,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }
        self._record_event(event)
        return dict(event)

    def end_turn(self) -> dict[str, Any]:
        """End player's turn -> run cooperative Bot turn -> execute Boss intent -> draw next turn."""
        if self.finished:
            raise ValueError("本局秘境共斗已经结束")
        if self.phase != "player_turn":
            raise ValueError("当前不是玩家回合")

        # Discard remaining player hand
        self.discard_pile.extend(self.hand)
        self.hand.clear()

        # 1. Cooperative Bot Turn (deterministic, smart synergy)
        bot_action = self._run_bot_turn()
        stage_cleared = False
        boss_action: dict[str, Any] | None = None

        if self.boss_hp <= 0:
            stage_cleared = self._on_boss_defeated()
        else:
            # 2. Boss Turn executes telegraphed intent
            boss_action = self._run_boss_turn()
            if self.human_hp <= 0 or self.bot_hp <= 0:
                self._finish(coop_won=False)
            else:
                # 3. Prepare next player turn
                self.turn_number += 1
                self.human_block = 0
                self.bot_block = 0
                self.human_energy = self.human_max_energy
                self._draw_cards(HAND_DRAW_SIZE)
                self._pick_next_intent()

        event: dict[str, Any] = {
            "action": "end_turn",
            "turn_number": self.turn_number,
            "bot_action": bot_action,
            "boss_action": boss_action,
            "stage": self.stage,
            "stage_cleared": stage_cleared,
            "bond_gauge": self.bond_gauge,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }
        self._record_event(event)
        return dict(event)

    def resign_human(self) -> None:
        """Retreat from the raid as failed."""
        if self.finished:
            raise ValueError("本局秘境共斗已经结束")
        self._finish(coop_won=False)
        self._record_event({"action": "resign", "actor": "human", "winner": "failed"})

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return full co-op Boss Raid state."""
        _ = viewer_is_player
        return {
            "kind": "boss_raid",
            "phase": self.phase,
            "turn_number": self.turn_number,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "draw": self.draw,
            "difficulty": self.difficulty,
            "stage": self.stage,
            "total_stages": TOTAL_STAGES,
            "boss": {
                "name": self.boss_name,
                "hp": self.boss_hp,
                "max_hp": self.boss_max_hp,
                "block": self.boss_block,
                "vulnerable": self.boss_vulnerable,
                "intent": dict(self.boss_intent),
            },
            "human": {
                "hp": self.human_hp,
                "max_hp": self.human_max_hp,
                "block": self.human_block,
                "energy": self.human_energy,
                "max_energy": self.human_max_energy,
            },
            "bot": {
                "hp": self.bot_hp,
                "max_hp": self.bot_max_hp,
                "block": self.bot_block,
            },
            "bond_gauge": self.bond_gauge,
            "hand": [card.as_dict(idx) for idx, card in enumerate(self.hand)],
            "deck_remaining": len(self.draw_pile),
            "discard_count": len(self.discard_pile),
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(item) for item in self.history[-24:]],
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    def _spawn_boss(self, stage: int) -> None:
        spec = BOSS_STAGES[max(1, min(stage, TOTAL_STAGES)) - 1]
        hp_mult, _dmg_delta = DIFFICULTY_SCALE[self.difficulty]
        max_hp = max(12, int(round(spec["base_hp"] * hp_mult)))
        self.stage = spec["stage"]
        self.boss_name = spec["name"]
        self.boss_max_hp = max_hp
        self.boss_hp = max_hp
        self.boss_block = 0
        self.boss_vulnerable = 0
        self._intent_cursor = 0
        self._pick_next_intent()

    def _pick_next_intent(self) -> None:
        spec = BOSS_STAGES[self.stage - 1]
        intents = spec["intents"]
        kind, label, base_val, target = intents[self._intent_cursor % len(intents)]
        self._intent_cursor += 1
        _hp_mult, dmg_delta = DIFFICULTY_SCALE[self.difficulty]
        val = max(3, base_val + (dmg_delta if kind != "fortify" else 0))
        self.boss_intent = {
            "kind": kind,
            "label": label,
            "value": val,
            "target": target,
        }

    def _deal_damage_to_boss(self, base_damage: int) -> int:
        raw = base_damage + (base_damage // 2) if self.boss_vulnerable > 0 else base_damage
        absorbed = min(self.boss_block, raw)
        self.boss_block -= absorbed
        hp_dmg = max(0, raw - absorbed)
        self.boss_hp = max(0, self.boss_hp - hp_dmg)
        return raw

    def _deal_damage_to_hero(self, target: Literal["human", "bot"], amount: int) -> int:
        if target == "human":
            absorbed = min(self.human_block, amount)
            self.human_block -= absorbed
            hp_dmg = max(0, amount - absorbed)
            self.human_hp = max(0, self.human_hp - hp_dmg)
            return hp_dmg
        absorbed = min(self.bot_block, amount)
        self.bot_block -= absorbed
        hp_dmg = max(0, amount - absorbed)
        self.bot_hp = max(0, self.bot_hp - hp_dmg)
        return hp_dmg

    def _run_bot_turn(self) -> dict[str, Any]:
        # Ultimate Co-op Synergy Strike when Bond Gauge hits 100%!
        if self.bond_gauge >= BOND_MAX:
            self.bond_gauge = 0
            dmg = self._deal_damage_to_boss(18)
            self.human_block += 6
            self.bot_block += 6
            self.human_hp = min(self.human_max_hp, self.human_hp + 3)
            self.bot_hp = min(self.bot_max_hp, self.bot_hp + 3)
            return {
                "skill": "双人羁绊合击 · 星耀共鸣",
                "bond_unleashed": True,
                "damage": dmg,
                "block_each": 6,
                "heal_each": 3,
            }

        intent_kind = self.boss_intent.get("kind", "")
        intent_val = int(self.boss_intent.get("value", 0))

        # 1. Shield Human if Boss is aiming a big unblocked hit at Human
        if (
            intent_kind in {"attack_human", "charge_burst"}
            and self.human_block < intent_val
            and self.human_hp - (intent_val - self.human_block) <= 18
        ):
            self.human_block += 9
            self.bot_block += 4
            self.bond_gauge = min(BOND_MAX, self.bond_gauge + 12)
            return {
                "skill": "翡翠守护",
                "bond_unleashed": False,
                "human_block_gain": 9,
                "bot_block_gain": 4,
            }

        # 2. Heal injured ally when HP drops low
        if min(self.human_hp, self.bot_hp) <= 16:
            target = "human" if self.human_hp <= self.bot_hp else "bot"
            if target == "human":
                self.human_hp = min(self.human_max_hp, self.human_hp + 6)
            else:
                self.bot_hp = min(self.bot_max_hp, self.bot_hp + 6)
            self.human_block += 4
            self.bot_block += 4
            self.bond_gauge = min(BOND_MAX, self.bond_gauge + 12)
            return {
                "skill": "微光愈合",
                "bond_unleashed": False,
                "healed_target": target,
                "heal": 6,
                "block_each": 4,
            }

        # 3. Team barrier against AOE sweep when unshielded
        if intent_kind == "aoe_sweep" and (self.human_block < intent_val or self.bot_block < intent_val):
            self.human_block += 7
            self.bot_block += 7
            self.bond_gauge = min(BOND_MAX, self.bond_gauge + 12)
            return {
                "skill": "共鸣结界",
                "bond_unleashed": False,
                "block_each": 7,
            }

        # 4. Apply Vulnerable if Boss isn't vulnerable yet and still healthy
        if self.boss_vulnerable == 0 and self.boss_hp > 18:
            dmg = self._deal_damage_to_boss(5)
            self.boss_vulnerable += 2
            self.bond_gauge = min(BOND_MAX, self.bond_gauge + 12)
            return {
                "skill": "星纹破防",
                "bond_unleashed": False,
                "damage": dmg,
                "vulnerable_applied": 2,
            }

        # 5. Exploit Vulnerable / press offense with synchronized strike
        dmg = self._deal_damage_to_boss(9)
        self.bot_block += 3
        self.bond_gauge = min(BOND_MAX, self.bond_gauge + 15)
        return {
            "skill": "协同星击",
            "bond_unleashed": False,
            "damage": dmg,
            "bot_block_gain": 3,
        }

    def _run_boss_turn(self) -> dict[str, Any]:
        # Clear Boss's prior fortify block before Boss executes new intent
        self.boss_block = 0
        kind = str(self.boss_intent.get("kind", "attack_human"))
        label = str(self.boss_intent.get("label", "重击"))
        val = int(self.boss_intent.get("value", 8))

        human_dmg = 0
        bot_dmg = 0
        gained_block = 0

        if kind in {"attack_human", "charge_burst"}:
            human_dmg = self._deal_damage_to_hero("human", val)
        elif kind == "attack_bot":
            bot_dmg = self._deal_damage_to_hero("bot", val)
        elif kind == "aoe_sweep":
            human_dmg = self._deal_damage_to_hero("human", val)
            bot_dmg = self._deal_damage_to_hero("bot", val)
        elif kind == "fortify":
            self.boss_block += val
            gained_block = val

        if self.boss_vulnerable > 0:
            self.boss_vulnerable -= 1

        return {
            "kind": kind,
            "label": label,
            "value": val,
            "human_hp_damage": human_dmg,
            "bot_hp_damage": bot_dmg,
            "boss_block_gain": gained_block,
        }

    def _on_boss_defeated(self) -> bool:
        if self.stage >= TOTAL_STAGES:
            self._finish(coop_won=True)
            return True
        # Advance to next Boss stage with celebratory recovery!
        self.human_hp = min(self.human_max_hp, self.human_hp + STAGE_CLEAR_HEAL)
        self.bot_hp = min(self.bot_max_hp, self.bot_hp + STAGE_CLEAR_HEAL)
        self.human_block = 0
        self.bot_block = 0
        self.human_energy = self.human_max_energy
        self.turn_number += 1
        self.discard_pile.extend(self.hand)
        self.hand.clear()
        self._draw_cards(HAND_DRAW_SIZE)
        self._spawn_boss(self.stage + 1)
        return True

    def _draw_cards(self, count: int) -> int:
        drawn = 0
        for _ in range(count):
            if not self.draw_pile:
                if not self.discard_pile:
                    break
                self.draw_pile = list(self.discard_pile)
                self.discard_pile.clear()
                _secure_shuffle(self.draw_pile)
            self.hand.append(self.draw_pile.pop())
            drawn += 1
        return drawn

    def _finish(self, *, coop_won: bool) -> None:
        self.phase = "finished"
        self.finished = True
        self.coop_won = bool(coop_won)
        self.winner = "team" if self.coop_won else "failed"

    def _record_event(self, event: dict[str, Any]) -> None:
        self.last_event = dict(event)
        self.history.append(dict(event))
        del self.history[:-48]
