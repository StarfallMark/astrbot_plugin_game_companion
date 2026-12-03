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
    event_seq: int = 0
    last_turn_events: list[dict[str, Any]] = field(default_factory=list)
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

    def _capture_combat_state(self) -> dict[str, Any]:
        """Capture an immutable mid-turn snapshot for staged battle choreography."""
        return {
            "stage": self.stage,
            "boss_name": self.boss_name,
            "boss_hp": self.boss_hp,
            "boss_max_hp": self.boss_max_hp,
            "boss_block": self.boss_block,
            "boss_vulnerable": self.boss_vulnerable,
            "human_hp": self.human_hp,
            "human_max_hp": self.human_max_hp,
            "human_block": self.human_block,
            "human_energy": self.human_energy,
            "bot_hp": self.bot_hp,
            "bot_max_hp": self.bot_max_hp,
            "bot_block": self.bot_block,
            "bond_gauge": self.bond_gauge,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }

    def preview_bot_action(self) -> dict[str, Any]:
        """Zero-side-effect live preview of what Bot will cast when the player ends turn."""
        if self.finished:
            return {
                "skill": "战斗结束",
                "kind": "idle",
                "bond_ready": False,
                "target": "none",
                "desc": "本局秘境共斗已结算",
            }
        vuln_mul = 1.5 if self.boss_vulnerable > 0 else 1.0
        if self.bond_gauge >= BOND_MAX:
            est_dmg = int(18 * vuln_mul)
            return {
                "skill": "双人羁绊合击 · 星耀共鸣",
                "kind": "ultimate",
                "bond_ready": True,
                "target": "boss",
                "desc": f"羁绊满溢！结束回合将发动合击：对首领造成 {est_dmg} 点伤害，双方护盾 +6、生命 +3！",
            }

        intent_kind = str(self.boss_intent.get("kind", ""))
        intent_val = int(self.boss_intent.get("value", 0))

        if (
            intent_kind in {"attack_human", "charge_burst"}
            and self.human_block < intent_val
            and self.human_hp - (intent_val - self.human_block) <= 18
        ):
            return {
                "skill": "翡翠守护",
                "kind": "shield",
                "bond_ready": False,
                "target": "human",
                "desc": "准备为你施加 9 点护盾（搭档 +4 护盾）挡下首领攻击，羁绊 +12",
            }

        if min(self.human_hp, self.bot_hp) <= 16:
            target = "human" if self.human_hp <= self.bot_hp else "bot"
            who = "你" if target == "human" else "搭档自己"
            return {
                "skill": "微光愈合",
                "kind": "heal",
                "bond_ready": False,
                "target": target,
                "desc": f"准备为{who}回复 6 点生命并为双方各套 4 点护盾，羁绊 +12",
            }

        if intent_kind == "aoe_sweep" and (
            self.human_block < intent_val or self.bot_block < intent_val
        ):
            return {
                "skill": "共鸣结界",
                "kind": "shield",
                "bond_ready": False,
                "target": "both",
                "desc": "准备展开双人结界：为双方各施加 7 点护盾抵御横扫，羁绊 +12",
            }

        if self.boss_vulnerable == 0 and self.boss_hp > 18:
            return {
                "skill": "星纹破防",
                "kind": "debuff",
                "bond_ready": False,
                "target": "boss",
                "desc": "准备造成 5 点伤害并施加 2 回合易伤（全队伤害 +50%），羁绊 +12",
            }

        est_strike = int(9 * vuln_mul)
        return {
            "skill": "协同星击",
            "kind": "attack",
            "bond_ready": False,
            "target": "boss",
            "desc": f"准备发动协同攻势：对首领造成 {est_strike} 点伤害（搭档护盾 +3），羁绊 +15",
        }

    def _build_intent_detail(self) -> dict[str, Any]:
        kind = str(self.boss_intent.get("kind", "attack_human"))
        label = str(self.boss_intent.get("label", "重击"))
        val = int(self.boss_intent.get("value", 0))

        human_incoming = 0
        bot_incoming = 0
        if kind in {"attack_human", "charge_burst"}:
            human_incoming = val
            action_type = "burst" if kind == "charge_burst" else "attack"
        elif kind == "attack_bot":
            bot_incoming = val
            action_type = "attack"
        elif kind == "aoe_sweep":
            human_incoming = val
            bot_incoming = val
            action_type = "aoe"
        else:
            action_type = "fortify"

        human_unblocked = max(0, human_incoming - self.human_block)
        bot_unblocked = max(0, bot_incoming - self.bot_block)

        if action_type == "fortify":
            desc = f"「{label}」：首领将构筑 {val} 点护盾，本回合不会攻击，适合蓄力或破甲"
        elif action_type == "aoe":
            h_note = "已满防" if human_unblocked == 0 else f"预计损血 {human_unblocked}"
            b_note = "已满防" if bot_unblocked == 0 else f"预计损血 {bot_unblocked}"
            desc = f"「{label}」：横扫双人各 {val} 点伤害（你：{h_note} · 搭档：{b_note}）"
        elif human_incoming > 0:
            if human_unblocked == 0:
                desc = f"「{label}」：瞄准你造成 {val} 点伤害（你的护盾已完全抵挡！）"
            else:
                blocked = min(self.human_block, val)
                desc = (
                    f"「{label}」：瞄准你造成 {val} 点伤害"
                    f"（护盾可挡 {blocked}，预计损血 {human_unblocked}）"
                )
        else:
            if bot_unblocked == 0:
                desc = f"「{label}」：瞄准搭档造成 {val} 点伤害（搭档护盾已完全抵挡！）"
            else:
                blocked = min(self.bot_block, val)
                desc = (
                    f"「{label}」：瞄准搭档造成 {val} 点伤害"
                    f"（护盾可挡 {blocked}，预计损血 {bot_unblocked}）"
                )

        return {
            "action_type": action_type,
            "desc": desc,
            "human_incoming": human_incoming,
            "human_unblocked": human_unblocked,
            "bot_incoming": bot_incoming,
            "bot_unblocked": bot_unblocked,
        }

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
        hp_damage = 0
        block_absorbed = 0
        shield_broken = False
        vuln_bonus = False
        hits: list[int] = []
        gained_block = 0
        healed = 0
        drew_extra = 0
        vuln_applied = 0
        resolved_target = "boss"
        boss_name_before = self.boss_name
        stage_before = self.stage

        if card.kind == "attack":
            raw, hp_d, abs_d, brk, vb = self._deal_damage_to_boss_detail(card.value)
            dealt_damage, hp_damage, block_absorbed, shield_broken, vuln_bonus = (
                raw, hp_d, abs_d, brk, vb
            )
            hits = [raw]
            resolved_target = "boss"
        elif card.kind == "multi_attack":
            hit_dmg = card.value // 2
            r1, h1, a1, b1, v1 = self._deal_damage_to_boss_detail(hit_dmg)
            r2, h2, a2, b2, v2 = self._deal_damage_to_boss_detail(hit_dmg)
            dealt_damage = r1 + r2
            hp_damage = h1 + h2
            block_absorbed = a1 + a2
            shield_broken = b1 or b2
            vuln_bonus = v1 or v2
            hits = [r1, r2]
            resolved_target = "boss"
        elif card.kind == "debuff":
            raw, hp_d, abs_d, brk, vb = self._deal_damage_to_boss_detail(card.value)
            dealt_damage, hp_damage, block_absorbed, shield_broken, vuln_bonus = (
                raw, hp_d, abs_d, brk, vb
            )
            hits = [raw]
            self.boss_vulnerable += 2
            vuln_applied = 2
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

        bond_before = self.bond_gauge
        self.bond_gauge = min(BOND_MAX, self.bond_gauge + card.bond_gain)
        bond_delta = self.bond_gauge - bond_before

        card_summary = self._summarize_human_card(
            card=card,
            target=resolved_target,
            boss_name=boss_name_before,
            raw_damage=dealt_damage,
            hp_damage=hp_damage,
            block_absorbed=block_absorbed,
            shield_broken=shield_broken,
            vuln_bonus=vuln_bonus,
            hits=hits,
            block_gain=gained_block,
            healed=healed,
            drew_extra=drew_extra,
            vuln_applied=vuln_applied,
        )

        self.event_seq += 1
        beats: list[dict[str, Any]] = [
            {
                "seq": self.event_seq,
                "beat_index": 0,
                "step": "human_card",
                "actor": "human",
                "target": resolved_target,
                "skill": card.name,
                "card_id": card.card_id,
                "card_kind": card.kind,
                "hits": hits,
                "raw_damage": dealt_damage,
                "hp_damage": hp_damage,
                "block_absorbed": block_absorbed,
                "shield_broken": shield_broken,
                "vulnerable_bonus": vuln_bonus,
                "vulnerable_applied": vuln_applied,
                "block_gain": gained_block,
                "heal": healed,
                "drew_extra": drew_extra,
                "bond_delta": bond_delta,
                "summary": card_summary,
                "state_after": self._capture_combat_state(),
            }
        ]

        stage_cleared = False
        if self.boss_hp <= 0:
            stage_cleared = self._on_boss_defeated()
            beats.append(
                {
                    "seq": self.event_seq,
                    "beat_index": len(beats),
                    "step": "stage_clear",
                    "actor": "system",
                    "target": "team",
                    "skill": "阶段突破" if not self.finished else "秘境通关",
                    "cleared_stage": stage_before,
                    "defeated_boss": boss_name_before,
                    "next_stage": self.stage,
                    "next_boss_name": self.boss_name,
                    "team_heal": 0 if self.finished else STAGE_CLEAR_HEAL,
                    "victory": self.coop_won,
                    "summary": (
                        f"击败最终首领「{boss_name_before}」！双人携手通关秘境！"
                        if self.finished
                        else f"击破第 {stage_before} 层「{boss_name_before}」！全队恢复 {STAGE_CLEAR_HEAL} 生命，第 {self.stage} 层「{self.boss_name}」现身！"
                    ),
                    "state_after": self._capture_combat_state(),
                }
            )

        self.last_turn_events = beats

        event: dict[str, Any] = {
            "seq": self.event_seq,
            "action": "play_card",
            "actor": "human",
            "card_id": card.card_id,
            "card_name": card.name,
            "target": resolved_target,
            "damage": dealt_damage,
            "hp_damage": hp_damage,
            "block_absorbed": block_absorbed,
            "shield_broken": shield_broken,
            "hits": hits,
            "block": gained_block,
            "healed": healed,
            "drew_extra": drew_extra,
            "bond_gauge": self.bond_gauge,
            "stage": self.stage,
            "stage_cleared": stage_cleared,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "summary": beats[-1]["summary"] if stage_cleared else card_summary,
            "events": [dict(b) for b in beats],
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

        self.event_seq += 1
        beats: list[dict[str, Any]] = []
        boss_name_before = self.boss_name
        stage_before = self.stage

        # 1. Cooperative Bot Turn (deterministic, smart synergy)
        bot_action = self._run_bot_turn()
        beats.append(
            {
                "seq": self.event_seq,
                "beat_index": len(beats),
                "step": "bot_ultimate" if bot_action.get("bond_unleashed") else "bot_skill",
                "actor": "bot",
                "target": bot_action.get("target", "boss"),
                "skill": bot_action["skill"],
                "bond_unleashed": bool(bot_action.get("bond_unleashed")),
                "raw_damage": int(bot_action.get("damage", 0)),
                "hp_damage": int(bot_action.get("hp_damage", 0)),
                "block_absorbed": int(bot_action.get("block_absorbed", 0)),
                "shield_broken": bool(bot_action.get("shield_broken", False)),
                "human_block_gain": int(
                    bot_action.get("human_block_gain", bot_action.get("block_each", 0))
                ),
                "bot_block_gain": int(
                    bot_action.get("bot_block_gain", bot_action.get("block_each", 0))
                ),
                "human_heal": int(
                    bot_action.get(
                        "heal_each",
                        bot_action.get("heal", 0)
                        if bot_action.get("healed_target") == "human"
                        else 0,
                    )
                ),
                "bot_heal": int(
                    bot_action.get(
                        "heal_each",
                        bot_action.get("heal", 0)
                        if bot_action.get("healed_target") == "bot"
                        else 0,
                    )
                ),
                "vulnerable_applied": int(bot_action.get("vulnerable_applied", 0)),
                "bond_delta": int(bot_action.get("bond_delta", 0)),
                "summary": bot_action["summary"],
                "state_after": self._capture_combat_state(),
            }
        )

        stage_cleared = False
        boss_action: dict[str, Any] | None = None

        if self.boss_hp <= 0:
            stage_cleared = self._on_boss_defeated()
            beats.append(
                {
                    "seq": self.event_seq,
                    "beat_index": len(beats),
                    "step": "stage_clear",
                    "actor": "system",
                    "target": "team",
                    "skill": "阶段突破" if not self.finished else "秘境通关",
                    "cleared_stage": stage_before,
                    "defeated_boss": boss_name_before,
                    "next_stage": self.stage,
                    "next_boss_name": self.boss_name,
                    "team_heal": 0 if self.finished else STAGE_CLEAR_HEAL,
                    "victory": self.coop_won,
                    "summary": (
                        f"击败最终首领「{boss_name_before}」！双人携手通关秘境！"
                        if self.finished
                        else f"击破第 {stage_before} 层「{boss_name_before}」！全队恢复 {STAGE_CLEAR_HEAL} 生命，第 {self.stage} 层「{self.boss_name}」现身！"
                    ),
                    "state_after": self._capture_combat_state(),
                }
            )
        else:
            # 2. Boss Turn executes telegraphed intent — capture state BEFORE next-turn block wipe!
            boss_action = self._run_boss_turn()
            beats.append(
                {
                    "seq": self.event_seq,
                    "beat_index": len(beats),
                    "step": "boss_action",
                    "actor": "boss",
                    "target": boss_action["target"],
                    "skill": boss_action["label"],
                    "intent_kind": boss_action["kind"],
                    "raw_value": boss_action["value"],
                    "human_blocked": boss_action["human_blocked"],
                    "human_hp_damage": boss_action["human_hp_damage"],
                    "human_shield_broken": boss_action["human_shield_broken"],
                    "bot_blocked": boss_action["bot_blocked"],
                    "bot_hp_damage": boss_action["bot_hp_damage"],
                    "bot_shield_broken": boss_action["bot_shield_broken"],
                    "boss_block_gain": boss_action["boss_block_gain"],
                    "summary": boss_action["summary"],
                    "state_after": self._capture_combat_state(),
                }
            )
            if self.human_hp <= 0 or self.bot_hp <= 0:
                self._finish(coop_won=False)
                fallen = "你" if self.human_hp <= 0 else "搭档"
                beats.append(
                    {
                        "seq": self.event_seq,
                        "beat_index": len(beats),
                        "step": "defeat",
                        "actor": "system",
                        "target": "team",
                        "skill": "战败撤退",
                        "summary": f"{fallen}生命耗尽，双人秘境共斗止步于第 {self.stage} 层。",
                        "state_after": self._capture_combat_state(),
                    }
                )
            else:
                # 3. Prepare next player turn
                self.turn_number += 1
                self.human_block = 0
                self.bot_block = 0
                self.human_energy = self.human_max_energy
                self._draw_cards(HAND_DRAW_SIZE)
                self._pick_next_intent()

        self.last_turn_events = beats
        summary_parts = [bot_action["summary"]]
        if boss_action:
            summary_parts.append(boss_action["summary"])
        elif stage_cleared:
            summary_parts.append(beats[-1]["summary"])
        turn_summary = "；".join(summary_parts)

        event: dict[str, Any] = {
            "seq": self.event_seq,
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
            "summary": turn_summary,
            "events": [dict(b) for b in beats],
        }
        self._record_event(event)
        return dict(event)

    def resign_human(self) -> None:
        """Retreat from the raid as failed."""
        if self.finished:
            raise ValueError("本局秘境共斗已经结束")
        self._finish(coop_won=False)
        self.event_seq += 1
        self.last_turn_events = []
        self._record_event(
            {
                "seq": self.event_seq,
                "action": "resign",
                "actor": "human",
                "winner": "failed",
                "summary": "你选择了撤离秘境",
            }
        )

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return full co-op Boss Raid state with live previews & choreography beats."""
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
            "bond_max": BOND_MAX,
            "synergy_ready": self.bond_gauge >= BOND_MAX,
            "bot_preview": self.preview_bot_action(),
            "intent_detail": self._build_intent_detail(),
            "hand": [card.as_dict(idx) for idx, card in enumerate(self.hand)],
            "deck_remaining": len(self.draw_pile),
            "discard_count": len(self.discard_pile),
            "event_seq": self.event_seq,
            "last_turn_events": [dict(b) for b in self.last_turn_events],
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

    def _deal_damage_to_boss_detail(
        self, base_damage: int
    ) -> tuple[int, int, int, bool, bool]:
        vuln_bonus = self.boss_vulnerable > 0
        raw = base_damage + (base_damage // 2) if vuln_bonus else base_damage
        had_block = self.boss_block > 0
        absorbed = min(self.boss_block, raw)
        self.boss_block -= absorbed
        shield_broken = had_block and self.boss_block == 0
        hp_dmg = max(0, raw - absorbed)
        self.boss_hp = max(0, self.boss_hp - hp_dmg)
        return raw, hp_dmg, absorbed, shield_broken, vuln_bonus

    def _deal_damage_to_boss(self, base_damage: int) -> int:
        raw, _hp_dmg, _absorbed, _broken, _vb = self._deal_damage_to_boss_detail(
            base_damage
        )
        return raw

    def _deal_damage_to_hero_detail(
        self, target: Literal["human", "bot"], amount: int
    ) -> tuple[int, int, bool]:
        if target == "human":
            had_block = self.human_block > 0
            absorbed = min(self.human_block, amount)
            self.human_block -= absorbed
            shield_broken = had_block and self.human_block == 0
            hp_dmg = max(0, amount - absorbed)
            self.human_hp = max(0, self.human_hp - hp_dmg)
            return hp_dmg, absorbed, shield_broken
        had_block = self.bot_block > 0
        absorbed = min(self.bot_block, amount)
        self.bot_block -= absorbed
        shield_broken = had_block and self.bot_block == 0
        hp_dmg = max(0, amount - absorbed)
        self.bot_hp = max(0, self.bot_hp - hp_dmg)
        return hp_dmg, absorbed, shield_broken

    def _deal_damage_to_hero(self, target: Literal["human", "bot"], amount: int) -> int:
        hp_dmg, _abs, _brk = self._deal_damage_to_hero_detail(target, amount)
        return hp_dmg

    @staticmethod
    def _summarize_human_card(
        *,
        card: RaidCard,
        target: str,
        boss_name: str,
        raw_damage: int,
        hp_damage: int,
        block_absorbed: int,
        shield_broken: bool,
        vuln_bonus: bool,
        hits: list[int],
        block_gain: int,
        healed: int,
        drew_extra: int,
        vuln_applied: int,
    ) -> str:
        if card.kind in {"attack", "multi_attack", "debuff"}:
            parts = [f"你打出「{card.name}」"]
            if len(hits) > 1:
                parts.append(f"连击（{'+'.join(str(h) for h in hits)}）")
            dmg_txt = f"对{boss_name}造成 {raw_damage} 点伤害"
            if vuln_bonus:
                dmg_txt += "（易伤加成）"
            if block_absorbed > 0:
                dmg_txt += f"（击碎护盾 {block_absorbed}，实伤 {hp_damage}）" if shield_broken else f"（首领护盾格挡 {block_absorbed}）"
            parts.append(dmg_txt)
            if vuln_applied > 0:
                parts.append(f"施加 {vuln_applied} 回合易伤")
            return "，".join(parts)
        if card.kind == "block":
            who = "搭档" if target == "bot" else "自己"
            return f"你打出「{card.name}」，为{who}施加 {block_gain} 点护盾"
        if card.kind == "charge":
            return f"你打出「{card.name}」，羁绊 +{card.bond_gain}，抽 {drew_extra} 张牌并返还 1 能量"
        return f"你打出「{card.name}」，双方恢复 {healed} 生命并各获 {block_gain} 护盾"

    def _run_bot_turn(self) -> dict[str, Any]:
        # Ultimate Co-op Synergy Strike when Bond Gauge hits 100%!
        if self.bond_gauge >= BOND_MAX:
            self.bond_gauge = 0
            raw, hp_dmg, absorbed, broken, _vb = self._deal_damage_to_boss_detail(18)
            self.human_block += 6
            self.bot_block += 6
            self.human_hp = min(self.human_max_hp, self.human_hp + 3)
            self.bot_hp = min(self.bot_max_hp, self.bot_hp + 3)
            return {
                "skill": "双人羁绊合击 · 星耀共鸣",
                "target": "boss",
                "bond_unleashed": True,
                "damage": raw,
                "hp_damage": hp_dmg,
                "block_absorbed": absorbed,
                "shield_broken": broken,
                "block_each": 6,
                "heal_each": 3,
                "bond_delta": -BOND_MAX,
                "summary": f"★ 双人羁绊合击！星耀共鸣轰出 {raw} 点伤害，双方护盾 +6、生命 +3！",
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
            bond_before = self.bond_gauge
            self.bond_gauge = min(BOND_MAX, self.bond_gauge + 12)
            return {
                "skill": "翡翠守护",
                "target": "human",
                "bond_unleashed": False,
                "human_block_gain": 9,
                "bot_block_gain": 4,
                "bond_delta": self.bond_gauge - bond_before,
                "summary": "Bot 施放「翡翠守护」，为你施加 9 点护盾（搭档 +4 护盾）",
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
            bond_before = self.bond_gauge
            self.bond_gauge = min(BOND_MAX, self.bond_gauge + 12)
            who = "你" if target == "human" else "自己"
            return {
                "skill": "微光愈合",
                "target": target,
                "bond_unleashed": False,
                "healed_target": target,
                "heal": 6,
                "block_each": 4,
                "bond_delta": self.bond_gauge - bond_before,
                "summary": f"Bot 施放「微光愈合」，为{who}恢复 6 点生命并给双方各加 4 点护盾",
            }

        # 3. Team barrier against AOE sweep when unshielded
        if intent_kind == "aoe_sweep" and (
            self.human_block < intent_val or self.bot_block < intent_val
        ):
            self.human_block += 7
            self.bot_block += 7
            bond_before = self.bond_gauge
            self.bond_gauge = min(BOND_MAX, self.bond_gauge + 12)
            return {
                "skill": "共鸣结界",
                "target": "both",
                "bond_unleashed": False,
                "block_each": 7,
                "bond_delta": self.bond_gauge - bond_before,
                "summary": "Bot 展开「共鸣结界」，为双方各施加 7 点护盾抵御横扫",
            }

        # 4. Apply Vulnerable if Boss isn't vulnerable yet and still healthy
        if self.boss_vulnerable == 0 and self.boss_hp > 18:
            raw, hp_dmg, absorbed, broken, _vb = self._deal_damage_to_boss_detail(5)
            self.boss_vulnerable += 2
            bond_before = self.bond_gauge
            self.bond_gauge = min(BOND_MAX, self.bond_gauge + 12)
            return {
                "skill": "星纹破防",
                "target": "boss",
                "bond_unleashed": False,
                "damage": raw,
                "hp_damage": hp_dmg,
                "block_absorbed": absorbed,
                "shield_broken": broken,
                "vulnerable_applied": 2,
                "bond_delta": self.bond_gauge - bond_before,
                "summary": f"Bot 施放「星纹破防」，造成 {raw} 点伤害并施加 2 回合易伤",
            }

        # 5. Exploit Vulnerable / press offense with synchronized strike
        raw, hp_dmg, absorbed, broken, _vb = self._deal_damage_to_boss_detail(9)
        self.bot_block += 3
        bond_before = self.bond_gauge
        self.bond_gauge = min(BOND_MAX, self.bond_gauge + 15)
        return {
            "skill": "协同星击",
            "target": "boss",
            "bond_unleashed": False,
            "damage": raw,
            "hp_damage": hp_dmg,
            "block_absorbed": absorbed,
            "shield_broken": broken,
            "bot_block_gain": 3,
            "bond_delta": self.bond_gauge - bond_before,
            "summary": f"Bot 发动「协同星击」，对首领造成 {raw} 点伤害（自身护盾 +3）",
        }

    def _run_boss_turn(self) -> dict[str, Any]:
        # Clear Boss's prior fortify block before Boss executes new intent
        self.boss_block = 0
        kind = str(self.boss_intent.get("kind", "attack_human"))
        label = str(self.boss_intent.get("label", "重击"))
        target = str(self.boss_intent.get("target", "human"))
        val = int(self.boss_intent.get("value", 8))

        human_dmg = 0
        human_blocked = 0
        human_broken = False
        bot_dmg = 0
        bot_blocked = 0
        bot_broken = False
        gained_block = 0

        if kind in {"attack_human", "charge_burst"}:
            human_dmg, human_blocked, human_broken = self._deal_damage_to_hero_detail(
                "human", val
            )
            if human_dmg == 0:
                summary = f"首领施放「{label}」（{val} 伤），你的护盾全额格挡！"
            elif human_blocked > 0:
                summary = f"首领施放「{label}」，护盾格挡 {human_blocked}，你受到 {human_dmg} 点生命伤害"
            else:
                summary = f"首领施放「{label}」，你受到 {human_dmg} 点伤害！"
        elif kind == "attack_bot":
            bot_dmg, bot_blocked, bot_broken = self._deal_damage_to_hero_detail(
                "bot", val
            )
            if bot_dmg == 0:
                summary = f"首领施放「{label}」（{val} 伤），Bot 的护盾全额格挡！"
            elif bot_blocked > 0:
                summary = f"首领施放「{label}」，Bot 护盾格挡 {bot_blocked}，受到 {bot_dmg} 点生命伤害"
            else:
                summary = f"首领施放「{label}」，Bot 受到 {bot_dmg} 点伤害！"
        elif kind == "aoe_sweep":
            human_dmg, human_blocked, human_broken = self._deal_damage_to_hero_detail(
                "human", val
            )
            bot_dmg, bot_blocked, bot_broken = self._deal_damage_to_hero_detail(
                "bot", val
            )
            h_txt = "全额格挡" if human_dmg == 0 else f"损血 {human_dmg}"
            b_txt = "全额格挡" if bot_dmg == 0 else f"损血 {bot_dmg}"
            summary = f"首领横扫「{label}」（各 {val} 伤）：你{h_txt}，Bot {b_txt}"
        elif kind == "fortify":
            self.boss_block += val
            gained_block = val
            summary = f"首领发动「{label}」，获得 {val} 点护盾"
        else:
            summary = f"首领发动「{label}」"

        if self.boss_vulnerable > 0:
            self.boss_vulnerable -= 1

        return {
            "kind": kind,
            "label": label,
            "target": target,
            "value": val,
            "human_hp_damage": human_dmg,
            "human_blocked": human_blocked,
            "human_shield_broken": human_broken,
            "bot_hp_damage": bot_dmg,
            "bot_blocked": bot_blocked,
            "bot_shield_broken": bot_broken,
            "boss_block_gain": gained_block,
            "summary": summary,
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
