from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

AutoBattlerPhase = Literal["prep", "battle_replay", "finished"]
SynergyId = Literal["knight", "mage", "sniper", "mech", "healer"]

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 4
DEFAULT_MAX_ROUNDS = 12
STARTING_HP = 30
STARTING_GOLD = 6
BASE_ROUND_INCOME = 5
MAX_INTEREST = 3
REROLL_COST = 2
SHOP_SLOTS = 4
BENCH_LIMIT = 6
BOARD_SIZE = 5
PLAYER_DEPLOY_ROWS: tuple[int, int] = (3, 4)
MAX_COMBAT_TICKS = 60
MAX_EVENTS = 60


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class SynergySpec:
    id: SynergyId
    name: str
    tiers: tuple[int, ...]
    desc: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "tiers": list(self.tiers),
            "desc": self.desc,
        }


SYNERGY_SPECS: dict[SynergyId, SynergySpec] = {
    "knight": SynergySpec(
        id="knight",
        name="星盾骑士",
        tiers=(2, 3),
        desc="2件：全队开局获35护盾；3件：护盾增至65且骑士减伤25%",
    ),
    "mage": SynergySpec(
        id="mage",
        name="奥术星师",
        tiers=(2, 3),
        desc="2件：全队技能威力+30%；3件：技能威力+60%且法师开局+35法力",
    ),
    "sniper": SynergySpec(
        id="sniper",
        name="星轨狙击",
        tiers=(2, 3),
        desc="2件：狙击攻击+25%且射程+1；3件：攻击+50%且暴击率+35%",
    ),
    "mech": SynergySpec(
        id="mech",
        name="星核机甲",
        tiers=(2, 3),
        desc="2件：机甲生命+25%且每4刻回血18；3件：生命+45%且反伤20%",
    ),
    "healer": SynergySpec(
        id="healer",
        name="圣辉疗师",
        tiers=(2, 3),
        desc="2件：每4刻治疗最伤友军22点且受疗+30%；3件：每4刻治疗增至40点",
    ),
}

SYNERGY_ORDER: tuple[SynergyId, ...] = ("knight", "mage", "sniper", "mech", "healer")


@dataclass(frozen=True, slots=True)
class UnitBlueprint:
    id: str
    name: str
    cost: int
    synergies: tuple[SynergyId, ...]
    hp: int
    atk: int
    attack_range: int
    max_mana: int
    skill_name: str
    skill_desc: str
    role: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "cost": self.cost,
            "synergies": list(self.synergies),
            "hp": self.hp,
            "atk": self.atk,
            "range": self.attack_range,
            "max_mana": self.max_mana,
            "skill_name": self.skill_name,
            "skill_desc": self.skill_desc,
            "role": self.role,
        }


UNIT_BLUEPRINTS: tuple[UnitBlueprint, ...] = (
    # Cost 1
    UnitBlueprint(
        id="star_squire",
        name="星辉侍卫",
        cost=1,
        synergies=("knight",),
        hp=215,
        atk=22,
        attack_range=1,
        max_mana=60,
        skill_name="星盾猛击",
        skill_desc="对目标造成150%攻击伤害并获40护盾",
        role="tank",
    ),
    UnitBlueprint(
        id="spark_apprentice",
        name="弧光学徒",
        cost=1,
        synergies=("mage",),
        hp=145,
        atk=26,
        attack_range=3,
        max_mana=50,
        skill_name="星火飞弹",
        skill_desc="向至多2名敌军发射星火造成145%伤害",
        role="caster",
    ),
    UnitBlueprint(
        id="scout_marksman",
        name="巡星游侠",
        cost=1,
        synergies=("sniper",),
        hp=138,
        atk=29,
        attack_range=4,
        max_mana=60,
        skill_name="穿星长箭",
        skill_desc="狙击最远敌军造成170%伤害",
        role="carry",
    ),
    UnitBlueprint(
        id="drone_medic",
        name="疗愈微机",
        cost=1,
        synergies=("mech", "healer"),
        hp=170,
        atk=19,
        attack_range=2,
        max_mana=50,
        skill_name="纳米修补",
        skill_desc="为生命最低友军恢复65点生命",
        role="support",
    ),
    # Cost 2
    UnitBlueprint(
        id="aegis_paladin",
        name="圣盾骑官",
        cost=2,
        synergies=("knight", "healer"),
        hp=275,
        atk=26,
        attack_range=1,
        max_mana=65,
        skill_name="圣光壁垒",
        skill_desc="为自身及最伤友军各施放55护盾并回血40",
        role="tank",
    ),
    UnitBlueprint(
        id="prism_arcanist",
        name="棱镜法尊",
        cost=2,
        synergies=("mage", "sniper"),
        hp=178,
        atk=34,
        attack_range=3,
        max_mana=60,
        skill_name="折射光束",
        skill_desc="穿透打击至多2名敌军造成155%伤害",
        role="caster",
    ),
    UnitBlueprint(
        id="bastion_golem",
        name="堡垒重甲",
        cost=2,
        synergies=("mech", "knight"),
        hp=320,
        atk=25,
        attack_range=1,
        max_mana=70,
        skill_name="超载震荡",
        skill_desc="震击周围所有敌军造成135%伤害并获60护盾",
        role="tank",
    ),
    UnitBlueprint(
        id="void_ranger",
        name="虚空机狙",
        cost=2,
        synergies=("sniper", "mech"),
        hp=172,
        atk=40,
        attack_range=4,
        max_mana=60,
        skill_name="暗星狙杀",
        skill_desc="锁定血量最低敌军造成195%致命伤害",
        role="carry",
    ),
    # Cost 3
    UnitBlueprint(
        id="astral_valkyrie",
        name="星穹女武神",
        cost=3,
        synergies=("knight", "mage"),
        hp=335,
        atk=38,
        attack_range=1,
        max_mana=65,
        skill_name="星陨斩",
        skill_desc="横扫至多2名敌军造成180%伤害并自愈65生命",
        role="fighter",
    ),
    UnitBlueprint(
        id="nova_archmage",
        name="超新星魔导",
        cost=3,
        synergies=("mage",),
        hp=218,
        atk=44,
        attack_range=3,
        max_mana=65,
        skill_name="超新星爆裂",
        skill_desc="轰炸至多3名敌军造成170%奥术伤害",
        role="caster",
    ),
    UnitBlueprint(
        id="titan_colossus",
        name="泰坦星核",
        cost=3,
        synergies=("mech", "sniper"),
        hp=365,
        atk=36,
        attack_range=3,
        max_mana=70,
        skill_name="轨道齐射",
        skill_desc="齐射2枚星核导弹各造150%伤害并自获55护盾",
        role="carry",
    ),
    UnitBlueprint(
        id="celestial_oracle",
        name="苍穹圣谕",
        cost=3,
        synergies=("healer", "mage"),
        hp=235,
        atk=30,
        attack_range=3,
        max_mana=60,
        skill_name="星辉降临",
        skill_desc="全体友军恢复70生命并附加30护盾",
        role="support",
    ),
)

BLUEPRINT_MAP: dict[str, UnitBlueprint] = {bp.id: bp for bp in UNIT_BLUEPRINTS}


def _star_multiplier(star: int) -> float:
    if star <= 1:
        return 1.0
    if star == 2:
        return 1.8
    return 2.9


@dataclass(slots=True)
class OwnedUnit:
    unit_id: str
    blueprint_id: str
    star: int = 1
    row: int | None = None
    col: int | None = None

    @property
    def blueprint(self) -> UnitBlueprint:
        return BLUEPRINT_MAP[self.blueprint_id]

    @property
    def deployed(self) -> bool:
        return self.row is not None and self.col is not None

    @property
    def max_hp(self) -> int:
        return round(self.blueprint.hp * _star_multiplier(self.star))

    @property
    def atk(self) -> int:
        return round(self.blueprint.atk * _star_multiplier(self.star))

    @property
    def sell_value(self) -> int:
        base = self.blueprint.cost
        if self.star == 1:
            return base
        if self.star == 2:
            return base * 2 + 1
        return base * 4

    def as_dict(self) -> dict[str, Any]:
        bp = self.blueprint
        return {
            "unit_id": self.unit_id,
            "blueprint_id": self.blueprint_id,
            "name": bp.name,
            "star": self.star,
            "cost": bp.cost,
            "sell_value": self.sell_value,
            "synergies": list(bp.synergies),
            "hp": self.max_hp,
            "atk": self.atk,
            "range": bp.attack_range,
            "max_mana": bp.max_mana,
            "skill_name": bp.skill_name,
            "role": bp.role,
            "row": self.row,
            "col": self.col,
            "deployed": self.deployed,
        }


@dataclass(slots=True)
class AutoBattlerSeat:
    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    hp: int = STARTING_HP
    gold: int = STARTING_GOLD
    wins: int = 0
    losses: int = 0
    streak: int = 0
    eliminated_round: int | None = None
    ready: bool = False
    replay_ack: bool = False
    units: list[OwnedUnit] = field(default_factory=list)
    shop: list[str | None] = field(default_factory=list)
    last_action: str = ""

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def deployed_units(self) -> list[OwnedUnit]:
        return [u for u in self.units if u.deployed]

    def bench_units(self) -> list[OwnedUnit]:
        return [u for u in self.units if not u.deployed]

    def active_synergies(self) -> dict[str, dict[str, Any]]:
        """Count distinct deployed blueprints per synergy and compute active tier."""
        seen_by_syn: dict[SynergyId, set[str]] = {s: set() for s in SYNERGY_ORDER}
        for unit in self.deployed_units():
            for syn in unit.blueprint.synergies:
                seen_by_syn[syn].add(unit.blueprint_id)
        result: dict[str, dict[str, Any]] = {}
        for syn in SYNERGY_ORDER:
            count = len(seen_by_syn[syn])
            if count <= 0:
                continue
            spec = SYNERGY_SPECS[syn]
            tier = 0
            for idx, req in enumerate(spec.tiers, start=1):
                if count >= req:
                    tier = idx
            result[syn] = {
                "id": syn,
                "name": spec.name,
                "count": count,
                "tier": tier,
                "tiers": list(spec.tiers),
            }
        return result


@dataclass(slots=True)
class _CombatUnit:
    uid: str
    blueprint_id: str
    name: str
    side: Literal["A", "B"]
    seat_id: str
    star: int
    row: int
    col: int
    max_hp: int
    hp: int
    shield: int
    atk: int
    attack_range: int
    max_mana: int
    mana: int
    synergies: tuple[SynergyId, ...]
    skill_name: str
    dmg_reduce: float = 0.0
    spell_mult: float = 1.0
    crit_chance: float = 0.05
    thorns_ratio: float = 0.0
    heal_received_mult: float = 1.0

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def initial_dict(self) -> dict[str, Any]:
        return {
            "id": self.uid,
            "blueprint_id": self.blueprint_id,
            "name": self.name,
            "side": self.side,
            "seat_id": self.seat_id,
            "star": self.star,
            "row": self.row,
            "col": self.col,
            "max_hp": self.max_hp,
            "hp": self.hp,
            "shield": self.shield,
            "atk": self.atk,
            "range": self.attack_range,
            "max_mana": self.max_mana,
            "mana": self.mana,
            "synergies": list(self.synergies),
            "skill_name": self.skill_name,
        }


def _parse_seats(players: Sequence[Mapping[str, Any]]) -> list[AutoBattlerSeat]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星穹迷你自走棋需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[AutoBattlerSeat] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家数据无效")
        is_ai = bool(raw.get("is_ai", False))
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif _is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"第 {idx + 1} 位玩家的 visitor_number 无效")
        raw_seat_id = str(raw.get("seat_id") or "").strip()
        if raw_seat_id:
            seat_id = raw_seat_id
        elif not is_ai and visitor_number is not None:
            seat_id = f"h_{visitor_number}"
        else:
            seat_id = f"ai_{idx}"
        if seat_id in seen_ids:
            seat_id = f"{seat_id}_{idx}"
        seen_ids.add(seat_id)
        name = str(raw.get("name") or seat_id).strip() or seat_id
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            AutoBattlerSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class AutoBattlerGame:
    """Server-authoritative 2-4 player 《星穹迷你自走棋》 (Auto Battler) engine."""

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        seed: int | None = None,
        max_rounds: int = DEFAULT_MAX_ROUNDS,
        **options: Any,
    ) -> None:
        _ = options
        if not _is_strict_int(max_rounds) or not (3 <= int(max_rounds) <= 20):
            raise ValueError("最大回合数必须在 3 到 20 之间")

        self.game_type: str = "auto_battler"
        self.seats: list[AutoBattlerSeat] = _parse_seats(players)
        self._seat_map: dict[str, AutoBattlerSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)
        self.max_rounds: int = int(max_rounds)

        self.phase: AutoBattlerPhase = "prep"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_seat_ids: list[str] = []
        self.status_text: str = ""
        self.event_log: list[dict[str, Any]] = []
        self.battle_replays: list[dict[str, Any]] = []
        self._unit_seq: int = 0

        # Give each seat a free starting 1-cost unit on the front line & roll initial shop
        cost1_ids = [bp.id for bp in UNIT_BLUEPRINTS if bp.cost == 1]
        for seat in self.seats:
            starter_bp = self._rng.choice(cost1_ids)
            unit = self._create_unit(starter_bp, row=3, col=2)
            seat.units.append(unit)
            self._roll_shop_for(seat)

        self.status_text = (
            f"第 1 回合备战阶段：每位星灵棋手已配发初始棋子与 {STARTING_GOLD} 金币，"
            f"当前可上阵 {self.team_cap} 枚棋子，请招募布阵并准备迎战！"
        )
        self._record_event("start", self.status_text)

    # ------------------------------------------------------------------
    # Shared Contract Properties & Helpers
    # ------------------------------------------------------------------

    @property
    def team_cap(self) -> int:
        return min(BOARD_SIZE, 2 + self.round // 2)

    @property
    def current_seat_id(self) -> str | None:
        if self.finished:
            return None
        if self.phase == "prep":
            for seat in self.seats:
                if seat.alive and not seat.ready:
                    return seat.seat_id
            return None
        if self.phase == "battle_replay":
            for seat in self.seats:
                if seat.alive and not seat.is_ai and not seat.replay_ack:
                    return seat.seat_id
            for seat in self.seats:
                if seat.alive and not seat.replay_ack:
                    return seat.seat_id
            return None
        return None

    def seat_for_visitor(self, visitor_number: int | None) -> AutoBattlerSeat | None:
        if visitor_number is None or not _is_strict_int(visitor_number):
            return None
        target = int(visitor_number)
        for seat in self.seats:
            if seat.visitor_number == target:
                return seat
        return None

    def human_won(self, visitor_number: int | None = None) -> bool:
        if not self.finished or not self.winner_seat_ids:
            return False
        if visitor_number is not None:
            seat = self.seat_for_visitor(visitor_number)
            return seat is not None and seat.seat_id in self.winner_seat_ids
        return any(
            (not s.is_ai)
            and s.visitor_number is not None
            and s.seat_id in self.winner_seat_ids
            for s in self.seats
        )

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _get_seat(self, seat_id: str) -> AutoBattlerSeat:
        seat = self._seat_map.get(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未知座位：{seat_id}")
        return seat

    def _record_event(
        self, kind: str, text: str, **extra: Any
    ) -> dict[str, Any]:
        self.seq += 1
        entry: dict[str, Any] = {
            "seq": self.seq,
            "round": self.round,
            "kind": kind,
            "text": text,
            **extra,
        }
        self.event_log.append(entry)
        if len(self.event_log) > MAX_EVENTS:
            del self.event_log[: len(self.event_log) - MAX_EVENTS]
        return dict(entry)

    def _create_unit(
        self,
        blueprint_id: str,
        *,
        star: int = 1,
        row: int | None = None,
        col: int | None = None,
    ) -> OwnedUnit:
        self._unit_seq += 1
        return OwnedUnit(
            unit_id=f"u_{self._unit_seq}",
            blueprint_id=blueprint_id,
            star=star,
            row=row,
            col=col,
        )

    def _shop_cost_weights(self) -> tuple[float, float, float]:
        if self.round <= 2:
            return (0.65, 0.30, 0.05)
        if self.round <= 5:
            return (0.42, 0.40, 0.18)
        return (0.25, 0.40, 0.35)

    def _roll_shop_for(self, seat: AutoBattlerSeat) -> None:
        weights = self._shop_cost_weights()
        by_cost: dict[int, list[str]] = {1: [], 2: [], 3: []}
        for bp in UNIT_BLUEPRINTS:
            by_cost[bp.cost].append(bp.id)
        offers: list[str | None] = []
        for _ in range(SHOP_SLOTS):
            cost_pick = self._rng.choices((1, 2, 3), weights=weights, k=1)[0]
            offers.append(self._rng.choice(by_cost[cost_pick]))
        seat.shop = offers

    def _find_open_deploy_cell(
        self, seat: AutoBattlerSeat, *, prefer_front: bool = True
    ) -> tuple[int, int] | None:
        occupied = {
            (u.row, u.col)
            for u in seat.deployed_units()
            if u.row is not None and u.col is not None
        }
        rows = (3, 4) if prefer_front else (4, 3)
        cols = (2, 1, 3, 0, 4)
        for r in rows:
            for c in cols:
                if (r, c) not in occupied:
                    return (r, c)
        return None

    def _try_auto_merge(self, seat: AutoBattlerSeat) -> list[dict[str, Any]]:
        """Auto-merge 3 identical units of the same star into a higher star."""
        merges: list[dict[str, Any]] = []
        changed = True
        while changed:
            changed = False
            groups: dict[tuple[str, int], list[OwnedUnit]] = {}
            for unit in seat.units:
                if unit.star < 3:
                    groups.setdefault((unit.blueprint_id, unit.star), []).append(unit)
            for (bp_id, star), copies in groups.items():
                if len(copies) >= 3:
                    # Prefer keeping a deployed slot if any copy is on the board
                    deployed_copies = [u for u in copies if u.deployed]
                    anchor = deployed_copies[0] if deployed_copies else copies[0]
                    keep_row, keep_col = anchor.row, anchor.col
                    consumed = copies[:3]
                    consumed_ids = {u.unit_id for u in consumed}
                    seat.units = [u for u in seat.units if u.unit_id not in consumed_ids]
                    promoted = self._create_unit(
                        bp_id,
                        star=star + 1,
                        row=keep_row,
                        col=keep_col,
                    )
                    seat.units.append(promoted)
                    merges.append(
                        {
                            "unit_id": promoted.unit_id,
                            "blueprint_id": bp_id,
                            "name": promoted.blueprint.name,
                            "new_star": promoted.star,
                        }
                    )
                    changed = True
                    break
        return merges

    def _auto_fill_board(self, seat: AutoBattlerSeat) -> None:
        """If player has spare team cap and units on bench at combat start, deploy strongest."""
        cap = self.team_cap
        while len(seat.deployed_units()) < cap:
            bench = seat.bench_units()
            if not bench:
                break
            bench.sort(key=lambda u: (u.star, u.blueprint.cost, u.max_hp), reverse=True)
            pick = bench[0]
            prefer_front = pick.blueprint.attack_range <= 1
            cell = self._find_open_deploy_cell(seat, prefer_front=prefer_front)
            if cell is None:
                break
            pick.row, pick.col = cell

    # ------------------------------------------------------------------
    # Public Actions
    # ------------------------------------------------------------------

    def apply_action(
        self,
        seat_id: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已结束，无法继续操作")
        seat = self._get_seat(seat_id)
        data: Mapping[str, Any] = payload if isinstance(payload, Mapping) else {}
        act = str(action or "").strip()

        if act == "next_round":
            return self._action_next_round(seat)

        if self.phase != "prep":
            raise ValueError("当前处于战斗回放阶段，请先点击进入下一回合")
        if not seat.alive:
            raise ValueError("你已被淘汰，无法在备战阶段操作")
        if seat.ready:
            raise ValueError("你已锁定本回合布阵，请等待其他棋手准备完成")

        if act == "buy_unit":
            return self._action_buy_unit(seat, data)
        if act == "sell_unit":
            return self._action_sell_unit(seat, data)
        if act == "reroll":
            return self._action_reroll(seat)
        if act == "deploy":
            return self._action_deploy(seat, data)
        if act == "bench":
            return self._action_bench(seat, data)
        if act == "ready":
            return self._action_ready(seat)
        raise ValueError(f"不支持的自走棋操作：{act}")

    def _action_buy_unit(
        self, seat: AutoBattlerSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        idx = data.get("shop_index")
        if not _is_strict_int(idx) or not (0 <= int(idx) < len(seat.shop)):
            raise ValueError("商店槽位编号无效")
        shop_index = int(idx)
        bp_id = seat.shop[shop_index]
        if bp_id is None:
            raise ValueError("该商店槽位的棋子已被招募")
        bp = BLUEPRINT_MAP[bp_id]
        if seat.gold < bp.cost:
            raise ValueError(f"金币不足，招募 {bp.name} 需要 {bp.cost} 金币")

        # Check space: can buy if bench has room, OR board has room, OR buying completes a 3-of-a-kind merge
        same_star1 = [u for u in seat.units if u.blueprint_id == bp_id and u.star == 1]
        will_merge = len(same_star1) >= 2
        can_auto_deploy = len(seat.deployed_units()) < self.team_cap
        if not will_merge and not can_auto_deploy and len(seat.bench_units()) >= BENCH_LIMIT:
            raise ValueError(f"备战席已满（上限 {BENCH_LIMIT} 枚），请先出售或合并棋子")

        seat.gold -= bp.cost
        seat.shop[shop_index] = None

        row: int | None = None
        col: int | None = None
        if can_auto_deploy and not will_merge:
            cell = self._find_open_deploy_cell(seat, prefer_front=(bp.attack_range <= 1))
            if cell is not None:
                row, col = cell

        new_unit = self._create_unit(bp_id, star=1, row=row, col=col)
        seat.units.append(new_unit)
        merges = self._try_auto_merge(seat)

        merge_note = ""
        if merges:
            top = merges[-1]
            merge_note = f"，三合一升星为 {top['new_star']}★ {top['name']}！"
        seat.last_action = f"招募了 {bp.name}{merge_note}"
        self.status_text = f"{seat.name} 花费 {bp.cost} 金币招募了 {bp.name}{merge_note}"
        return self._record_event(
            "buy_unit",
            self.status_text,
            seat_id=seat.seat_id,
            blueprint_id=bp_id,
            merges=merges,
        )

    def _action_sell_unit(
        self, seat: AutoBattlerSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        unit_id = str(data.get("unit_id") or "").strip()
        target = next((u for u in seat.units if u.unit_id == unit_id), None)
        if target is None:
            raise ValueError("未找到指定棋子")
        refund = target.sell_value
        seat.units = [u for u in seat.units if u.unit_id != unit_id]
        seat.gold += refund
        seat.last_action = f"出售 {target.star}★ {target.blueprint.name} (+{refund}金)"
        self.status_text = (
            f"{seat.name} 出售了 {target.star}★ {target.blueprint.name}，获得 {refund} 金币"
        )
        return self._record_event(
            "sell_unit",
            self.status_text,
            seat_id=seat.seat_id,
            unit_id=unit_id,
            refund=refund,
        )

    def _action_reroll(self, seat: AutoBattlerSeat) -> dict[str, Any]:
        if seat.gold < REROLL_COST:
            raise ValueError(f"金币不足，刷新商店需要 {REROLL_COST} 金币")
        seat.gold -= REROLL_COST
        self._roll_shop_for(seat)
        seat.last_action = "刷新商店"
        self.status_text = f"{seat.name} 花费 {REROLL_COST} 金币刷新了星灵商店"
        return self._record_event("reroll", self.status_text, seat_id=seat.seat_id)

    def _action_deploy(
        self, seat: AutoBattlerSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        unit_id = str(data.get("unit_id") or "").strip()
        row = data.get("row")
        col = data.get("col")
        if not (_is_strict_int(row) and _is_strict_int(col)):
            raise ValueError("部署坐标必须为整数")
        r, c = int(row), int(col)
        if r not in PLAYER_DEPLOY_ROWS or not (0 <= c < BOARD_SIZE):
            raise ValueError("只能将棋子部署在己方半场（第 3–4 行，第 0–4 列）")
        unit = next((u for u in seat.units if u.unit_id == unit_id), None)
        if unit is None:
            raise ValueError("未找到指定棋子")

        occupant = next(
            (u for u in seat.units if u.unit_id != unit_id and u.row == r and u.col == c),
            None,
        )
        if occupant is not None:
            # Swap positions cleanly (whether unit came from board or bench)
            old_r, old_c = unit.row, unit.col
            unit.row, unit.col = r, c
            occupant.row, occupant.col = old_r, old_c
        else:
            if not unit.deployed and len(seat.deployed_units()) >= self.team_cap:
                raise ValueError(
                    f"当前回合最多上阵 {self.team_cap} 枚棋子，请先换下其他棋子或与场上棋子互换"
                )
            unit.row, unit.col = r, c

        seat.last_action = f"部署 {unit.blueprint.name} 至 ({r}, {c})"
        self.status_text = f"{seat.name} 将 {unit.star}★ {unit.blueprint.name} 部署至 ({r}, {c})"
        return self._record_event(
            "deploy",
            self.status_text,
            seat_id=seat.seat_id,
            unit_id=unit_id,
            row=r,
            col=c,
        )

    def _action_bench(
        self, seat: AutoBattlerSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        unit_id = str(data.get("unit_id") or "").strip()
        unit = next((u for u in seat.units if u.unit_id == unit_id), None)
        if unit is None:
            raise ValueError("未找到指定棋子")
        if not unit.deployed:
            raise ValueError("该棋子已在备战席中")
        if len(seat.bench_units()) >= BENCH_LIMIT:
            raise ValueError(f"备战席已满（上限 {BENCH_LIMIT} 枚）")
        unit.row = None
        unit.col = None
        seat.last_action = f"撤回 {unit.blueprint.name} 至备战席"
        self.status_text = f"{seat.name} 将 {unit.blueprint.name} 撤回备战席"
        return self._record_event(
            "bench",
            self.status_text,
            seat_id=seat.seat_id,
            unit_id=unit_id,
        )

    def _action_ready(self, seat: AutoBattlerSeat) -> dict[str, Any]:
        self._auto_fill_board(seat)
        seat.ready = True
        seat.last_action = "布阵完毕"
        self.status_text = f"{seat.name} 已完成第 {self.round} 回合布阵！"
        ev = self._record_event("ready", self.status_text, seat_id=seat.seat_id)

        if all(s.ready for s in self.seats if s.alive):
            return self._resolve_round_combats()
        return ev

    def _action_next_round(self, seat: AutoBattlerSeat) -> dict[str, Any]:
        if self.phase != "battle_replay":
            raise ValueError("当前不在战斗回放阶段")
        seat.replay_ack = True
        alive_humans = [s for s in self.seats if s.alive and not s.is_ai]
        # Advance once all alive humans (or caller if no alive humans) confirm
        if not alive_humans or all(s.replay_ack for s in alive_humans):
            return self._start_next_round()
        self.status_text = f"{seat.name} 已确认回放，等待其余星灵棋手进入下一回合"
        return self._record_event("replay_ack", self.status_text, seat_id=seat.seat_id)

    # ------------------------------------------------------------------
    # Deterministic Combat Engine
    # ------------------------------------------------------------------

    def _build_combat_side(
        self, seat: AutoBattlerSeat, side: Literal["A", "B"]
    ) -> tuple[list[_CombatUnit], dict[str, dict[str, Any]]]:
        synergies = seat.active_synergies()
        knight_tier = synergies.get("knight", {}).get("tier", 0)
        mage_tier = synergies.get("mage", {}).get("tier", 0)
        sniper_tier = synergies.get("sniper", {}).get("tier", 0)
        mech_tier = synergies.get("mech", {}).get("tier", 0)
        healer_tier = synergies.get("healer", {}).get("tier", 0)

        team_shield = 65 if knight_tier >= 2 else (35 if knight_tier == 1 else 0)
        spell_mult = 1.60 if mage_tier >= 2 else (1.30 if mage_tier == 1 else 1.0)
        heal_mult = 1.30 if healer_tier >= 1 else 1.0

        units: list[_CombatUnit] = []
        deployed = sorted(
            seat.deployed_units(),
            key=lambda u: (u.row or 0, u.col or 0, u.unit_id),
        )
        for idx, u in enumerate(deployed):
            bp = u.blueprint
            r = int(u.row if u.row is not None else 3)
            c = int(u.col if u.col is not None else idx % BOARD_SIZE)
            if side == "B":
                r = (BOARD_SIZE - 1) - r
                c = (BOARD_SIZE - 1) - c

            hp = u.max_hp
            atk = u.atk
            atk_range = bp.attack_range
            mana = 0
            dmg_reduce = 0.0
            crit = 0.05
            thorns = 0.0

            if "knight" in bp.synergies and knight_tier >= 2:
                dmg_reduce = 0.25
            if "mage" in bp.synergies and mage_tier >= 2:
                mana = 35
            if "sniper" in bp.synergies:
                if sniper_tier >= 1:
                    atk = round(atk * (1.50 if sniper_tier >= 2 else 1.25))
                    atk_range += 1
                if sniper_tier >= 2:
                    crit += 0.35
            if "mech" in bp.synergies:
                if mech_tier >= 1:
                    hp = round(hp * (1.45 if mech_tier >= 2 else 1.25))
                if mech_tier >= 2:
                    thorns = 0.20

            units.append(
                _CombatUnit(
                    uid=f"{side}_{idx}_{u.unit_id}",
                    blueprint_id=bp.id,
                    name=bp.name,
                    side=side,
                    seat_id=seat.seat_id,
                    star=u.star,
                    row=r,
                    col=c,
                    max_hp=hp,
                    hp=hp,
                    shield=team_shield,
                    atk=atk,
                    attack_range=atk_range,
                    max_mana=bp.max_mana,
                    mana=mana,
                    synergies=bp.synergies,
                    skill_name=bp.skill_name,
                    dmg_reduce=dmg_reduce,
                    spell_mult=spell_mult,
                    crit_chance=crit,
                    thorns_ratio=thorns,
                    heal_received_mult=heal_mult,
                )
            )
        return units, synergies

    def _simulate_battle(
        self,
        seat_a: AutoBattlerSeat,
        seat_b: AutoBattlerSeat,
        *,
        is_ghost_b: bool = False,
    ) -> dict[str, Any]:
        units_a, syn_a = self._build_combat_side(seat_a, "A")
        units_b, syn_b = self._build_combat_side(seat_b, "B")
        all_units: list[_CombatUnit] = units_a + units_b
        units_initial = [u.initial_dict() for u in all_units]
        events: list[dict[str, Any]] = []

        def _apply_damage(
            tick: int,
            src: _CombatUnit,
            dst: _CombatUnit,
            raw_dmg: int,
            *,
            kind: str = "attack",
            skill: str | None = None,
            crit: bool = False,
        ) -> int:
            if not dst.alive:
                return 0
            eff = max(1, round(raw_dmg * (1.0 - dst.dmg_reduce)))
            dealt = eff
            if dst.shield > 0:
                absorbed = min(dst.shield, eff)
                dst.shield -= absorbed
                eff -= absorbed
            dst.hp = max(0, dst.hp - eff)
            dst.mana = min(dst.max_mana, dst.mana + 10)
            ev: dict[str, Any] = {
                "tick": tick,
                "type": kind,
                "src": src.uid,
                "dst": dst.uid,
                "dmg": dealt,
                "hp_after": dst.hp,
                "shield_after": dst.shield,
            }
            if skill:
                ev["skill"] = skill
            if crit:
                ev["crit"] = True
            events.append(ev)
            if not dst.alive:
                events.append(
                    {
                        "tick": tick,
                        "type": "death",
                        "src": src.uid,
                        "dst": dst.uid,
                        "dmg": 0,
                        "hp_after": 0,
                    }
                )
            if kind == "attack" and dst.thorns_ratio > 0 and src.alive:
                reflect = max(1, round(dealt * dst.thorns_ratio))
                src.hp = max(0, src.hp - reflect)
                events.append(
                    {
                        "tick": tick,
                        "type": "thorns",
                        "src": dst.uid,
                        "dst": src.uid,
                        "dmg": reflect,
                        "hp_after": src.hp,
                    }
                )
                if not src.alive:
                    events.append(
                        {
                            "tick": tick,
                            "type": "death",
                            "src": dst.uid,
                            "dst": src.uid,
                            "dmg": 0,
                            "hp_after": 0,
                        }
                    )
            return dealt

        def _apply_heal(
            tick: int,
            src_id: str,
            dst: _CombatUnit,
            amount: int,
            *,
            skill: str | None = None,
        ) -> None:
            if not dst.alive or amount <= 0:
                return
            healed = max(1, round(amount * dst.heal_received_mult))
            actual = min(dst.max_hp - dst.hp, healed)
            if actual <= 0:
                return
            dst.hp += actual
            ev: dict[str, Any] = {
                "tick": tick,
                "type": "heal",
                "src": src_id,
                "dst": dst.uid,
                "dmg": -actual,
                "heal": actual,
                "hp_after": dst.hp,
            }
            if skill:
                ev["skill"] = skill
            events.append(ev)

        def _apply_shield(
            tick: int,
            src_id: str,
            dst: _CombatUnit,
            amount: int,
            *,
            skill: str | None = None,
        ) -> None:
            if not dst.alive or amount <= 0:
                return
            dst.shield += amount
            ev: dict[str, Any] = {
                "tick": tick,
                "type": "shield",
                "src": src_id,
                "dst": dst.uid,
                "dmg": 0,
                "shield": amount,
                "hp_after": dst.hp,
                "shield_after": dst.shield,
            }
            if skill:
                ev["skill"] = skill
            events.append(ev)

        def _dist(u1: _CombatUnit, u2: _CombatUnit) -> int:
            return max(abs(u1.row - u2.row), abs(u1.col - u2.col))

        def _cast_skill(tick: int, u: _CombatUnit, allies: list[_CombatUnit], enemies: list[_CombatUnit], primary: _CombatUnit) -> None:
            u.mana = 0
            bp_id = u.blueprint_id
            sm = u.spell_mult
            if bp_id == "star_squire":
                _apply_damage(tick, u, primary, round(u.atk * 1.5 * sm), kind="skill", skill=u.skill_name)
                _apply_shield(tick, u.uid, u, round(40 * sm), skill=u.skill_name)
            elif bp_id == "spark_apprentice":
                targets = sorted(enemies, key=lambda e: (_dist(u, e), e.hp, e.uid))[:2]
                for t in targets:
                    _apply_damage(tick, u, t, round(u.atk * 1.45 * sm), kind="skill", skill=u.skill_name)
            elif bp_id == "scout_marksman":
                farthest = max(enemies, key=lambda e: (_dist(u, e), -e.hp, e.uid))
                _apply_damage(tick, u, farthest, round(u.atk * 1.7 * sm), kind="skill", skill=u.skill_name)
            elif bp_id == "drone_medic":
                low_ally = min(allies, key=lambda a: (a.hp / max(1, a.max_hp), a.hp, a.uid))
                _apply_heal(tick, u.uid, low_ally, round(65 * sm), skill=u.skill_name)
            elif bp_id == "aegis_paladin":
                low_ally = min(allies, key=lambda a: (a.hp / max(1, a.max_hp), a.hp, a.uid))
                _apply_shield(tick, u.uid, u, round(55 * sm), skill=u.skill_name)
                _apply_heal(tick, u.uid, u, round(40 * sm), skill=u.skill_name)
                if low_ally.uid != u.uid:
                    _apply_shield(tick, u.uid, low_ally, round(55 * sm), skill=u.skill_name)
                    _apply_heal(tick, u.uid, low_ally, round(40 * sm), skill=u.skill_name)
            elif bp_id == "prism_arcanist":
                targets = sorted(enemies, key=lambda e: (_dist(u, e), e.hp, e.uid))[:2]
                for t in targets:
                    _apply_damage(tick, u, t, round(u.atk * 1.55 * sm), kind="skill", skill=u.skill_name)
            elif bp_id == "bastion_golem":
                near = [e for e in enemies if _dist(u, e) <= 2] or [primary]
                for t in near:
                    _apply_damage(tick, u, t, round(u.atk * 1.35 * sm), kind="skill", skill=u.skill_name)
                _apply_shield(tick, u.uid, u, round(60 * sm), skill=u.skill_name)
            elif bp_id == "void_ranger":
                low_enemy = min(enemies, key=lambda e: (e.hp, _dist(u, e), e.uid))
                _apply_damage(tick, u, low_enemy, round(u.atk * 1.95 * sm), kind="skill", skill=u.skill_name)
            elif bp_id == "astral_valkyrie":
                targets = sorted(enemies, key=lambda e: (_dist(u, e), e.hp, e.uid))[:2]
                for t in targets:
                    _apply_damage(tick, u, t, round(u.atk * 1.8 * sm), kind="skill", skill=u.skill_name)
                _apply_heal(tick, u.uid, u, round(65 * sm), skill=u.skill_name)
            elif bp_id == "nova_archmage":
                targets = sorted(enemies, key=lambda e: (_dist(u, e), e.hp, e.uid))[:3]
                for t in targets:
                    _apply_damage(tick, u, t, round(u.atk * 1.7 * sm), kind="skill", skill=u.skill_name)
            elif bp_id == "titan_colossus":
                targets = sorted(enemies, key=lambda e: (_dist(u, e), e.hp, e.uid))[:2]
                for t in targets:
                    _apply_damage(tick, u, t, round(u.atk * 1.5 * sm), kind="skill", skill=u.skill_name)
                _apply_shield(tick, u.uid, u, round(55 * sm), skill=u.skill_name)
            else:  # celestial_oracle
                for a in allies:
                    _apply_heal(tick, u.uid, a, round(70 * sm), skill=u.skill_name)
                    _apply_shield(tick, u.uid, a, round(30 * sm), skill=u.skill_name)

        mech_a = syn_a.get("mech", {}).get("tier", 0)
        mech_b = syn_b.get("mech", {}).get("tier", 0)
        heal_a = syn_a.get("healer", {}).get("tier", 0)
        heal_b = syn_b.get("healer", {}).get("tier", 0)

        for tick in range(1, MAX_COMBAT_TICKS + 1):
            alive_a = [u for u in units_a if u.alive]
            alive_b = [u for u in units_b if u.alive]
            if not alive_a or not alive_b:
                break

            # Periodic synergy ticks every 4 ticks
            if tick % 4 == 0:
                if mech_a >= 1:
                    for u in alive_a:
                        if "mech" in u.synergies:
                            _apply_heal(tick, "synergy_mech_A", u, 18, skill="星核修复")
                if mech_b >= 1:
                    for u in alive_b:
                        if "mech" in u.synergies:
                            _apply_heal(tick, "synergy_mech_B", u, 18, skill="星核修复")
                if heal_a >= 1 and alive_a:
                    low = min(alive_a, key=lambda a: (a.hp / max(1, a.max_hp), a.uid))
                    _apply_heal(tick, "synergy_healer_A", low, 40 if heal_a >= 2 else 22, skill="圣辉祈愿")
                if heal_b >= 1 and alive_b:
                    low = min(alive_b, key=lambda a: (a.hp / max(1, a.max_hp), a.uid))
                    _apply_heal(tick, "synergy_healer_B", low, 40 if heal_b >= 2 else 22, skill="圣辉祈愿")

            turn_order = sorted(
                [u for u in all_units if u.alive],
                key=lambda u: (
                    (0 if u.side == "A" else 1) if tick % 2 == 1 else (0 if u.side == "B" else 1),
                    u.row,
                    u.col,
                    u.uid,
                ),
            )
            for u in turn_order:
                if not u.alive:
                    continue
                allies = [a for a in (units_a if u.side == "A" else units_b) if a.alive]
                enemies = [e for e in (units_b if u.side == "A" else units_a) if e.alive]
                if not enemies:
                    break

                target = min(enemies, key=lambda e: (_dist(u, e), e.hp, e.row, e.col, e.uid))
                dist = _dist(u, target)
                if dist > u.attack_range:
                    # Step 1 cell toward target on the 5x5 grid
                    occupied = {(x.row, x.col) for x in all_units if x.alive}
                    best_cell: tuple[int, int] | None = None
                    best_score = (dist, 999)
                    for dr in (-1, 0, 1):
                        for dc in (-1, 0, 1):
                            if dr == 0 and dc == 0:
                                continue
                            nr, nc = u.row + dr, u.col + dc
                            if not (0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE):
                                continue
                            if (nr, nc) in occupied:
                                continue
                            nd = max(abs(nr - target.row), abs(nc - target.col))
                            manh = abs(nr - target.row) + abs(nc - target.col)
                            if (nd, manh) < best_score:
                                best_score = (nd, manh)
                                best_cell = (nr, nc)
                    if best_cell is not None:
                        old_pos = [u.row, u.col]
                        u.row, u.col = best_cell
                        events.append(
                            {
                                "tick": tick,
                                "type": "move",
                                "src": u.uid,
                                "dst": target.uid,
                                "dmg": 0,
                                "hp_after": u.hp,
                                "from": old_pos,
                                "to": [u.row, u.col],
                            }
                        )
                else:
                    if u.mana >= u.max_mana:
                        _cast_skill(tick, u, allies, enemies, target)
                    else:
                        u.mana = min(u.max_mana, u.mana + 20)
                        is_crit = self._rng.random() < u.crit_chance
                        dmg = round(u.atk * (1.5 if is_crit else 1.0))
                        _apply_damage(tick, u, target, dmg, kind="attack", crit=is_crit)

        alive_a = [u for u in units_a if u.alive]
        alive_b = [u for u in units_b if u.alive]
        winner_side: Literal["A", "B", "draw"]
        if len(alive_a) > len(alive_b):
            winner_side = "A"
        elif len(alive_b) > len(alive_a):
            winner_side = "B"
        else:
            ratio_a = sum(u.hp for u in alive_a) / max(1, sum(u.max_hp for u in units_a))
            ratio_b = sum(u.hp for u in alive_b) / max(1, sum(u.max_hp for u in units_b))
            if ratio_a > ratio_b + 1e-6:
                winner_side = "A"
            elif ratio_b > ratio_a + 1e-6:
                winner_side = "B"
            else:
                winner_side = "draw"

        late_bonus = 1 if self.round >= 7 else 0
        if winner_side == "A":
            winner_seat_id: str | None = seat_a.seat_id
            survivors = len(alive_a)
            hp_damage = 2 + survivors * 2 + late_bonus
        elif winner_side == "B":
            winner_seat_id = seat_b.seat_id
            survivors = len(alive_b)
            hp_damage = 2 + survivors * 2 + late_bonus
        else:
            winner_seat_id = None
            survivors = len(alive_a)
            hp_damage = 2

        return {
            "pair": [seat_a.seat_id, seat_b.seat_id],
            "seat_a_id": seat_a.seat_id,
            "seat_b_id": seat_b.seat_id,
            "seat_a_name": seat_a.name,
            "seat_b_name": f"{seat_b.name}（镜像）" if is_ghost_b else seat_b.name,
            "is_ghost_b": is_ghost_b,
            "synergies_a": syn_a,
            "synergies_b": syn_b,
            "units_initial": units_initial,
            "events": events,
            "winner_side": winner_side,
            "winner_seat_id": winner_seat_id,
            "hp_damage": hp_damage,
            "survivors": survivors,
        }

    def _resolve_round_combats(self) -> dict[str, Any]:
        alive = [s for s in self.seats if s.alive]
        # Deterministic rotation of pairings across rounds
        ordered = list(alive)
        if len(ordered) >= 3:
            rot = (self.round - 1) % len(ordered)
            ordered = ordered[rot:] + ordered[:rot]
        if len(ordered) == 4 and self.round % 3 == 2:
            ordered = [ordered[0], ordered[2], ordered[1], ordered[3]]
        elif len(ordered) == 4 and self.round % 3 == 0:
            ordered = [ordered[0], ordered[3], ordered[1], ordered[2]]

        replays: list[dict[str, Any]] = []
        idx = 0
        while idx < len(ordered):
            if idx + 1 < len(ordered):
                sa, sb = ordered[idx], ordered[idx + 1]
                replay = self._simulate_battle(sa, sb, is_ghost_b=False)
                replays.append(replay)
                w = replay["winner_seat_id"]
                dmg = int(replay["hp_damage"])
                if w == sa.seat_id:
                    sa.wins += 1
                    sa.streak = max(1, sa.streak + 1)
                    sb.losses += 1
                    sb.streak = min(-1, sb.streak - 1)
                    sb.hp = max(0, sb.hp - dmg)
                elif w == sb.seat_id:
                    sb.wins += 1
                    sb.streak = max(1, sb.streak + 1)
                    sa.losses += 1
                    sa.streak = min(-1, sa.streak - 1)
                    sa.hp = max(0, sa.hp - dmg)
                else:
                    sa.hp = max(0, sa.hp - dmg)
                    sb.hp = max(0, sb.hp - dmg)
                idx += 2
            else:
                sa = ordered[idx]
                ghost_host = ordered[0]
                replay = self._simulate_battle(sa, ghost_host, is_ghost_b=True)
                replays.append(replay)
                w = replay["winner_seat_id"]
                dmg = int(replay["hp_damage"])
                if w == sa.seat_id:
                    sa.wins += 1
                    sa.streak = max(1, sa.streak + 1)
                else:
                    sa.losses += 1
                    sa.streak = min(-1, sa.streak - 1)
                    sa.hp = max(0, sa.hp - dmg)
                idx += 1

        for seat in self.seats:
            if not seat.alive and seat.eliminated_round is None:
                seat.eliminated_round = self.round
            seat.replay_ack = False

        self.battle_replays = replays
        survivors = [s for s in self.seats if s.alive]
        if len(survivors) <= 1 or self.round >= self.max_rounds:
            return self._finish_game()

        self.phase = "battle_replay"
        self.status_text = (
            f"第 {self.round} 回合星灵交锋结束！观看战报后点击进入第 {self.round + 1} 回合。"
        )
        return self._record_event(
            "battle_resolved",
            self.status_text,
            replays_count=len(replays),
        )

    def _start_next_round(self) -> dict[str, Any]:
        self.round += 1
        self.phase = "prep"
        for seat in self.seats:
            seat.ready = False
            seat.replay_ack = False
            if seat.alive:
                interest = min(MAX_INTEREST, seat.gold // 10)
                streak_bonus = 1 if abs(seat.streak) >= 3 else 0
                seat.gold += BASE_ROUND_INCOME + interest + streak_bonus
                self._roll_shop_for(seat)
        self.status_text = (
            f"第 {self.round} 回合备战开始！全员发放星币与新商店，当前上阵上限 {self.team_cap} 枚。"
        )
        return self._record_event("round_start", self.status_text)

    def _finish_game(self) -> dict[str, Any]:
        self.finished = True
        self.phase = "finished"
        ranked = sorted(
            self.seats,
            key=lambda s: (
                s.hp,
                s.eliminated_round if s.eliminated_round is not None else self.max_rounds + 1,
                s.wins,
                sum(u.star for u in s.units),
            ),
            reverse=True,
        )
        top = ranked[0]
        top_key = (
            top.hp,
            top.eliminated_round if top.eliminated_round is not None else self.max_rounds + 1,
            top.wins,
        )
        winners = [
            s
            for s in ranked
            if (
                s.hp,
                s.eliminated_round if s.eliminated_round is not None else self.max_rounds + 1,
                s.wins,
            )
            == top_key
        ]
        self.winner_seat_ids = [s.seat_id for s in winners]
        self.winner = self.winner_seat_ids[0] if len(self.winner_seat_ids) == 1 else "draw"
        names = "、".join(s.name for s in winners)
        self.status_text = f"星穹迷你自走棋决出胜者：{names} 登顶星灵棋盘！（最终生命 {top.hp}）"
        return self._record_event(
            "finish",
            self.status_text,
            winner=self.winner,
            winner_seat_ids=list(self.winner_seat_ids),
        )

    # ------------------------------------------------------------------
    # Smart 0-Token AI
    # ------------------------------------------------------------------

    def _ai_prepare_seat(self, seat: AutoBattlerSeat) -> dict[str, Any]:
        """AI shops for pairs/synergies, upgrades, positions front/backline, then readies."""
        rerolls_left = 1 if seat.gold >= 7 else 0
        for _ in range(8):
            owned_counts: dict[str, int] = {}
            owned_syns: dict[str, int] = {}
            for u in seat.units:
                owned_counts[u.blueprint_id] = owned_counts.get(u.blueprint_id, 0) + 1
                for syn in u.blueprint.synergies:
                    owned_syns[syn] = owned_syns.get(syn, 0) + 1

            best_slot: int | None = None
            best_score = -1.0
            for idx, bp_id in enumerate(seat.shop):
                if bp_id is None:
                    continue
                bp = BLUEPRINT_MAP[bp_id]
                if seat.gold < bp.cost:
                    continue
                will_merge = sum(
                    1 for u in seat.units if u.blueprint_id == bp_id and u.star == 1
                ) >= 2
                has_space = (
                    will_merge
                    or len(seat.deployed_units()) < self.team_cap
                    or len(seat.bench_units()) < BENCH_LIMIT
                )
                if not has_space:
                    continue
                score = float(bp.cost) * 1.4
                same_cnt = owned_counts.get(bp_id, 0)
                if same_cnt >= 2:
                    score += 12.0  # Huge priority for 2-star merge!
                elif same_cnt == 1:
                    score += 4.0
                for syn in bp.synergies:
                    score += owned_syns.get(syn, 0) * 1.8
                if len(seat.deployed_units()) < self.team_cap:
                    score += 5.0
                if score > best_score:
                    best_score = score
                    best_slot = idx

            if best_slot is not None and best_score >= 2.2:
                self._action_buy_unit(seat, {"shop_index": best_slot})
                continue

            if rerolls_left > 0 and seat.gold >= REROLL_COST + 2:
                rerolls_left -= 1
                self._action_reroll(seat)
                continue
            break

        # Optimize board deployment: highest power units up to team_cap, melee row 3, ranged row 4
        if seat.units:
            for u in seat.units:
                u.row = None
                u.col = None
            ranked_units = sorted(
                seat.units,
                key=lambda u: (u.star * 100 + u.blueprint.cost * 25 + u.max_hp // 10),
                reverse=True,
            )
            chosen = ranked_units[: self.team_cap]
            front = [u for u in chosen if u.blueprint.attack_range <= 1]
            back = [u for u in chosen if u.blueprint.attack_range > 1]
            col_order = (2, 1, 3, 0, 4)
            occupied: set[tuple[int, int]] = set()
            for u in front:
                placed = False
                for r in (3, 4):
                    for c in col_order:
                        if (r, c) not in occupied:
                            u.row, u.col = r, c
                            occupied.add((r, c))
                            placed = True
                            break
                    if placed:
                        break
            for u in back:
                placed = False
                for r in (4, 3):
                    for c in col_order:
                        if (r, c) not in occupied:
                            u.row, u.col = r, c
                            occupied.add((r, c))
                            placed = True
                            break
                    if placed:
                        break

        return self._action_ready(seat)

    def step_ai(self) -> dict[str, Any] | None:
        if self.finished:
            return None
        if self.phase == "prep":
            for seat in self.seats:
                if seat.alive and seat.is_ai and not seat.ready:
                    return self._ai_prepare_seat(seat)
            return None
        if self.phase == "battle_replay":
            alive_humans = [s for s in self.seats if s.alive and not s.is_ai]
            if not alive_humans:
                return self._start_next_round()
            return None
        return None

    # ------------------------------------------------------------------
    # Snapshot
    # ------------------------------------------------------------------

    def public_snapshot(
        self, viewer_visitor_number: int | None = None
    ) -> dict[str, Any]:
        viewer_seat = self.seat_for_visitor(viewer_visitor_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "hp": seat.hp,
                    "max_hp": STARTING_HP,
                    "gold": seat.gold,
                    "alive": seat.alive,
                    "ready": seat.ready,
                    "wins": seat.wins,
                    "losses": seat.losses,
                    "streak": seat.streak,
                    "last_action": seat.last_action,
                    "board_units": [u.as_dict() for u in seat.deployed_units()],
                    "bench_count": len(seat.bench_units()),
                    "synergies": seat.active_synergies(),
                }
            )

        my_shop: list[dict[str, Any] | None] = []
        my_board: list[dict[str, Any]] = []
        my_bench: list[dict[str, Any]] = []
        my_synergies: dict[str, dict[str, Any]] = {}
        my_battle_replay: dict[str, Any] | None = None

        if viewer_seat is not None:
            my_shop = [
                BLUEPRINT_MAP[bp_id].as_dict() if bp_id is not None else None
                for bp_id in viewer_seat.shop
            ]
            my_board = [u.as_dict() for u in viewer_seat.deployed_units()]
            my_bench = [u.as_dict() for u in viewer_seat.bench_units()]
            my_synergies = viewer_seat.active_synergies()
            for rep in self.battle_replays:
                if viewer_seat.seat_id in rep["pair"] and not (
                    rep.get("is_ghost_b") and rep["seat_b_id"] == viewer_seat.seat_id
                ):
                    my_battle_replay = rep
                    break
        if my_battle_replay is None and self.battle_replays:
            my_battle_replay = self.battle_replays[0]

        can_act = False
        if not self.finished and viewer_seat is not None and viewer_seat.alive:
            if self.phase == "prep" and not viewer_seat.ready:
                can_act = True
            elif self.phase == "battle_replay" and not viewer_seat.replay_ack:
                can_act = True

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "max_rounds": self.max_rounds,
            "team_cap": self.team_cap,
            "board_size": BOARD_SIZE,
            "deploy_rows": list(PLAYER_DEPLOY_ROWS),
            "reroll_cost": REROLL_COST,
            "bench_limit": BENCH_LIMIT,
            "current_seat_id": self.current_seat_id,
            "viewer_seat_id": viewer_seat_id,
            "can_act": can_act,
            "seats": seats_view,
            "my_shop": my_shop,
            "my_board": my_board,
            "my_bench": my_bench,
            "my_synergies": my_synergies,
            "battle_replays": list(self.battle_replays),
            "my_battle_replay": my_battle_replay,
            "synergies_meta": [SYNERGY_SPECS[s].as_dict() for s in SYNERGY_ORDER],
            "blueprints_meta": [bp.as_dict() for bp in UNIT_BLUEPRINTS],
            "finished": self.finished,
            "winner": self.winner,
            "winner_seat_ids": list(self.winner_seat_ids),
            "seq": self.seq,
            "status_text": self.status_text,
            "event_log": [dict(ev) for ev in self.event_log[-12:]],
        }
