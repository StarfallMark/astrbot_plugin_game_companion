from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

MonopolyPhase = Literal["roll", "decision", "trade_pending", "finished"]
TileKind = Literal["start", "property", "chance", "tax", "nebula_dock", "warp_gate"]

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 4
STARTING_COINS = 1500
DEFAULT_MAX_ROUNDS = 15
PASS_START_BONUS = 200
LAND_START_BONUS = 300
WARP_POT_BASE = 100
DOCK_FEE = 50
MAX_TOWER_LEVEL = 3
MAX_UPGRADES_PER_TURN = 2
MAX_TRADES_PER_TURN = 2
MAX_EVENT_HISTORY = 80
PUBLIC_EVENT_LIMIT = 12

SEAT_COLORS: tuple[str, ...] = ("#38bdf8", "#f43f5e", "#facc15", "#10b981")

COLOR_GROUPS: dict[str, dict[str, Any]] = {
    "amber": {"id": "amber", "name": "琥珀星区", "color": "#f59e0b", "tile_ids": [1, 3]},
    "cyan": {"id": "cyan", "name": "苍青星区", "color": "#06b6d4", "tile_ids": [5, 7, 8]},
    "violet": {"id": "violet", "name": "紫微星区", "color": "#a855f7", "tile_ids": [9, 11, 13]},
    "rose": {"id": "rose", "name": "绯红星区", "color": "#f43f5e", "tile_ids": [14, 15, 17]},
    "emerald": {"id": "emerald", "name": "翠影星区", "color": "#10b981", "tile_ids": [19, 20, 21]},
    "gold": {"id": "gold", "name": "星冠核心", "color": "#eab308", "tile_ids": [22, 23]},
}


@dataclass(frozen=True, slots=True)
class TileSpec:
    tile_id: int
    kind: TileKind
    name: str
    group: str = ""
    price: int = 0
    upgrade_cost: int = 0
    rents: tuple[int, int, int, int] = (0, 0, 0, 0)
    tax_amount: int = 0


# Exact 24-tile loop: 1 start, 16 properties (6 groups), 3 chance, 2 tax, 1 nebula_dock, 1 warp_gate
BOARD_SPECS: tuple[TileSpec, ...] = (
    TileSpec(0, "start", "星港起点"),
    TileSpec(1, "property", "琥珀前哨", "amber", 100, 60, (14, 40, 88, 160)),
    TileSpec(2, "chance", "星运奇遇·Ⅰ"),
    TileSpec(3, "property", "琥珀灯塔", "amber", 120, 60, (18, 48, 102, 185)),
    TileSpec(4, "tax", "航道关税", tax_amount=120),
    TileSpec(5, "property", "苍青船坞", "cyan", 150, 80, (22, 60, 125, 220)),
    TileSpec(6, "nebula_dock", "星云滞留港"),
    TileSpec(7, "property", "苍青星门", "cyan", 160, 80, (24, 65, 135, 240)),
    TileSpec(8, "property", "苍青望台", "cyan", 180, 80, (28, 72, 150, 270)),
    TileSpec(9, "property", "紫微市场", "violet", 200, 100, (32, 82, 170, 310)),
    TileSpec(10, "chance", "星运奇遇·Ⅱ"),
    TileSpec(11, "property", "紫微星廊", "violet", 220, 100, (36, 92, 190, 340)),
    TileSpec(12, "warp_gate", "跃迁自由港"),
    TileSpec(13, "property", "紫微观象", "violet", 240, 100, (40, 102, 210, 375)),
    TileSpec(14, "property", "绯红矿港", "rose", 260, 120, (44, 112, 230, 405)),
    TileSpec(15, "property", "绯红星环", "rose", 280, 120, (48, 122, 250, 440)),
    TileSpec(16, "tax", "星际奢侈税", tax_amount=180),
    TileSpec(17, "property", "绯红圣殿", "rose", 300, 120, (54, 135, 275, 480)),
    TileSpec(18, "chance", "星运奇遇·Ⅲ"),
    TileSpec(19, "property", "翠影星港", "emerald", 320, 150, (60, 150, 305, 530)),
    TileSpec(20, "property", "翠穹枢机", "emerald", 340, 150, (66, 165, 330, 570)),
    TileSpec(21, "property", "翠澜星城", "emerald", 360, 150, (72, 180, 360, 620)),
    TileSpec(22, "property", "星冠天文台", "gold", 420, 180, (90, 225, 440, 740)),
    TileSpec(23, "property", "星穹圣都", "gold", 480, 200, (110, 265, 520, 860)),
)


@dataclass(frozen=True, slots=True)
class ChanceCard:
    card_id: str
    title: str
    desc: str
    effect: str
    value: int = 0


CHANCE_DECK_SPECS: tuple[ChanceCard, ...] = (
    ChanceCard("ch_01", "星矿丰收", "远星矿脉增产，获得 220 星币红利！", "gain", 220),
    ChanceCard("ch_02", "观测基金", "星穹议会发放科研津贴 +150 星币。", "gain", 150),
    ChanceCard("ch_03", "超新星礼赞", "向每位未破产对手收取 60 星币观礼费。", "collect_all", 60),
    ChanceCard("ch_04", "曲速返航", "立即跃迁回【星港起点】并领取 300 星币！", "goto_start", 0),
    ChanceCard("ch_05", "自由港引力", "立即跃迁至【跃迁自由港】，独享奖池！", "goto_warp", 0),
    ChanceCard("ch_06", "顺风星流", "星风推进，额外前进 3 格！", "move_rel", 3),
    ChanceCard("ch_07", "引力回溯", "空间乱流来袭，后退 2 格。", "move_rel", -2),
    ChanceCard("ch_08", "船体检修", "紧急修复护盾，支付 110 星币注入自由港奖池。", "pay", 110),
    ChanceCard("ch_09", "陨石保险", "缴纳星区陨石险 140 星币注入自由港奖池。", "pay", 140),
    ChanceCard("ch_10", "星塔维护", "每座已建观星塔缴纳 35 星币维护费。", "tower_tax", 35),
    ChanceCard("ch_11", "星云羁留", "航道异常，被牵引至【星云滞留港】停泊 1 轮。", "goto_dock", 0),
    ChanceCard("ch_12", "星商投资", "神秘星商注资 +180 星币！", "gain", 180),
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(slots=True)
class PropertyState:
    tile_id: int
    owner_seat_id: str | None = None
    level: int = 0  # 0..3 Stargazing Towers
    mortgaged: bool = False


@dataclass(slots=True)
class PendingTrade:
    proposer_seat_id: str
    target_seat_id: str
    offer_coins: int
    request_coins: int
    offer_tiles: list[int]
    request_tiles: list[int]

    def as_dict(self, seat_names: Mapping[str, str]) -> dict[str, Any]:
        return {
            "proposer_seat_id": self.proposer_seat_id,
            "proposer_name": seat_names.get(self.proposer_seat_id, self.proposer_seat_id),
            "target_seat_id": self.target_seat_id,
            "target_name": seat_names.get(self.target_seat_id, self.target_seat_id),
            "offer_coins": self.offer_coins,
            "request_coins": self.request_coins,
            "offer_tiles": list(self.offer_tiles),
            "offer_tile_names": [BOARD_SPECS[t].name for t in self.offer_tiles],
            "request_tiles": list(self.request_tiles),
            "request_tile_names": [BOARD_SPECS[t].name for t in self.request_tiles],
        }


@dataclass(slots=True)
class MonopolySeat:
    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    color: str
    persona: str = ""
    coins: int = STARTING_COINS
    position: int = 0
    jail_turns: int = 0
    bankrupt: bool = False
    last_action: str = ""


def _parse_seats(players: Sequence[Mapping[str, Any]]) -> list[MonopolySeat]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"迷你星际大富翁需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")

    seats: list[MonopolySeat] = []
    seen_ids: set[str] = set()
    ai_counter = 0

    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家数据无效")
        is_ai = bool(raw.get("is_ai", False))
        vnum_raw = raw.get("visitor_number")
        visitor_number: int | None
        if vnum_raw is None:
            visitor_number = None
        elif _is_strict_int(vnum_raw):
            visitor_number = int(vnum_raw)
        else:
            raise ValueError(f"第 {idx + 1} 位玩家的 visitor_number 无效")

        explicit_sid = str(raw.get("seat_id") or "").strip()
        if explicit_sid:
            seat_id = explicit_sid
        elif not is_ai and visitor_number is not None:
            seat_id = f"h_{visitor_number}"
        else:
            ai_counter += 1
            seat_id = f"ai_{ai_counter}"

        while seat_id in seen_ids:
            ai_counter += 1
            seat_id = f"ai_{ai_counter}"
        seen_ids.add(seat_id)

        name = str(raw.get("name") or seat_id).strip() or seat_id
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            MonopolySeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                color=SEAT_COLORS[idx % len(SEAT_COLORS)],
                persona=persona,
            )
        )
    return seats


class MiniMonopolyGame:
    """Server-authoritative 2–4 player 《迷你星际大富翁》 engine.

    24-tile Starlight ring, 6 color-grouped port districts, Lv0–3 Stargazing Towers,
    Star Destiny cards, mortgage/unmortgage, free property/coin trading, bankruptcy,
    and 15-round Net Worth victory.
    """

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        **options: Any,
    ) -> None:
        seed = options.get("seed")
        max_rounds_raw = options.get("max_rounds", DEFAULT_MAX_ROUNDS)
        if not _is_strict_int(max_rounds_raw) or not (3 <= int(max_rounds_raw) <= 40):
            raise ValueError("最大回合数必须在 3 到 40 之间")

        self.game_type: str = "mini_monopoly"
        self.seats: list[MonopolySeat] = _parse_seats(players)
        self._seat_map: dict[str, MonopolySeat] = {s.seat_id: s for s in self.seats}
        self._seat_index: dict[str, int] = {
            s.seat_id: i for i, s in enumerate(self.seats)
        }
        self._rng: random.Random = random.Random(seed)
        self.max_rounds: int = int(max_rounds_raw)

        self.finished: bool = False
        self.winner: str | None = None
        self.winner_seat_ids: list[str] = []
        self.phase: MonopolyPhase = "roll"
        self.round: int = 1
        self.seq: int = 0

        self.properties: dict[int, PropertyState] = {
            spec.tile_id: PropertyState(tile_id=spec.tile_id)
            for spec in BOARD_SPECS
            if spec.kind == "property"
        }
        self._chance_deck: list[ChanceCard] = list(CHANCE_DECK_SPECS)
        self._rng.shuffle(self._chance_deck)

        self.warp_pot: int = WARP_POT_BASE
        self.turn_index: int = 0
        self.current_seat_id: str | None = self.seats[0].seat_id
        self.last_dice: list[int] | None = None
        self.pending_buy_tile_id: int | None = None
        self.pending_trade: PendingTrade | None = None
        self.last_chance_card: dict[str, Any] | None = None
        self._upgrades_this_turn: int = 0
        self._trades_this_turn: int = 0

        self.event_log: list[dict[str, Any]] = []
        self.status_text: str = (
            f"迷你星际大富翁启航（共 {self.max_rounds} 轮）！请 {self.seats[0].name} 掷骰出发。"
        )
        self._record_event("start", self.status_text)

    # ------------------------------------------------------------------
    # Multiplayer Lobby Contract Helpers
    # ------------------------------------------------------------------

    def seat_for_visitor(self, visitor_number: int | None) -> MonopolySeat | None:
        if visitor_number is None or not _is_strict_int(visitor_number):
            return None
        vnum = int(visitor_number)
        for seat in self.seats:
            if seat.visitor_number == vnum:
                return seat
        return None

    def human_won(self, visitor_number: int | None = None) -> bool:
        if not self.finished:
            return False
        if visitor_number is not None:
            seat = self.seat_for_visitor(visitor_number)
            return seat is not None and seat.seat_id in self.winner_seat_ids
        return any(
            (not s.is_ai) and (s.seat_id in self.winner_seat_ids) for s in self.seats
        )

    def _get_seat(self, seat_id: str) -> MonopolySeat:
        seat = self._seat_map.get(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未知的座位编号：{seat_id}")
        return seat

    def _record_event(
        self, kind: str, text: str, extra: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        self.seq += 1
        entry: dict[str, Any] = {
            "seq": self.seq,
            "round": self.round,
            "kind": kind,
            "text": text,
        }
        if extra:
            entry.update(extra)
        self.event_log.append(entry)
        if len(self.event_log) > MAX_EVENT_HISTORY:
            del self.event_log[: len(self.event_log) - MAX_EVENT_HISTORY]
        return dict(entry)

    # ------------------------------------------------------------------
    # Economy & Board Calculations
    # ------------------------------------------------------------------

    def _owned_tile_ids(self, seat_id: str) -> list[int]:
        return [
            tid
            for tid, prop in self.properties.items()
            if prop.owner_seat_id == seat_id
        ]

    def _has_full_group(self, seat_id: str, group: str) -> bool:
        if not group or group not in COLOR_GROUPS:
            return False
        tile_ids: list[int] = COLOR_GROUPS[group]["tile_ids"]
        return all(
            self.properties[tid].owner_seat_id == seat_id
            and not self.properties[tid].mortgaged
            for tid in tile_ids
        )

    def _effective_upgrade_cost(self, seat_id: str, tile_id: int) -> int:
        spec = BOARD_SPECS[tile_id]
        base = spec.upgrade_cost
        if self._has_full_group(seat_id, spec.group):
            return int(round(base * 0.75))
        return base

    def _unmortgage_cost(self, tile_id: int) -> int:
        spec = BOARD_SPECS[tile_id]
        return int(round(spec.price * 0.55))

    def _calculate_rent(self, tile_id: int) -> int:
        prop = self.properties.get(tile_id)
        if prop is None or prop.owner_seat_id is None or prop.mortgaged:
            return 0
        spec = BOARD_SPECS[tile_id]
        base = spec.rents[min(prop.level, MAX_TOWER_LEVEL)]
        if self._has_full_group(prop.owner_seat_id, spec.group):
            if prop.level == 0:
                return int(round(base * 1.5))
            return int(round(base * 1.2))
        return base

    def _seat_net_worth(self, seat: MonopolySeat) -> int:
        if seat.bankrupt:
            return 0
        total = seat.coins
        for tid, prop in self.properties.items():
            if prop.owner_seat_id == seat.seat_id:
                spec = BOARD_SPECS[tid]
                total += spec.price // 2 if prop.mortgaged else spec.price
                total += prop.level * spec.upgrade_cost
        return total

    def _alive_seats(self) -> list[MonopolySeat]:
        return [s for s in self.seats if not s.bankrupt]

    def _charge_player(
        self,
        payer: MonopolySeat,
        amount: int,
        *,
        creditor: MonopolySeat | None = None,
        to_warp_pot: bool = False,
        reason: str = "费用",
    ) -> tuple[bool, int, list[str]]:
        """Charge `payer` `amount`. Auto-mortgages lowest-value assets if needed.

        Returns `(survived, actual_paid, liquidated_names)`.
        """
        if amount <= 0:
            return True, 0, []

        liquidated: list[str] = []
        if payer.coins < amount:
            # Auto-liquidate lowest-value unmortgaged properties first
            candidates = [
                tid
                for tid, prop in self.properties.items()
                if prop.owner_seat_id == payer.seat_id and not prop.mortgaged
            ]
            candidates.sort(
                key=lambda tid: (
                    self.properties[tid].level,
                    BOARD_SPECS[tid].price,
                )
            )
            for tid in candidates:
                if payer.coins >= amount:
                    break
                prop = self.properties[tid]
                spec = BOARD_SPECS[tid]
                refund = (spec.price // 2) + prop.level * (spec.upgrade_cost // 2)
                prop.level = 0
                prop.mortgaged = True
                payer.coins += refund
                liquidated.append(spec.name)

        if payer.coins >= amount:
            payer.coins -= amount
            if creditor is not None:
                creditor.coins += amount
            elif to_warp_pot:
                self.warp_pot += amount
            return True, amount, liquidated

        # Bankruptcy!
        paid = max(0, payer.coins)
        payer.coins = 0
        payer.bankrupt = True
        payer.jail_turns = 0
        if creditor is not None:
            creditor.coins += paid
            for prop in self.properties.values():
                if prop.owner_seat_id == payer.seat_id:
                    prop.owner_seat_id = creditor.seat_id
                    prop.level = 0
        else:
            if to_warp_pot:
                self.warp_pot += paid
            for prop in self.properties.values():
                if prop.owner_seat_id == payer.seat_id:
                    prop.owner_seat_id = None
                    prop.level = 0
                    prop.mortgaged = False

        payer.last_action = f"因{reason}破产退场"
        return False, paid, liquidated

    def _draw_chance_card(self) -> ChanceCard:
        if not self._chance_deck:
            self._chance_deck = list(CHANCE_DECK_SPECS)
            self._rng.shuffle(self._chance_deck)
        return self._chance_deck.pop()

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def apply_action(
        self,
        seat_id: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("本局迷你星际大富翁已结束")

        seat = self._get_seat(seat_id)
        if seat.bankrupt:
            raise ValueError("你已破产退场，无法继续操作")

        act = str(action or "").strip().lower()
        data = dict(payload or {})

        if act == "roll":
            return self._handle_roll(seat)
        if act == "buy":
            return self._handle_buy(seat)
        if act == "skip_buy":
            return self._handle_skip_buy(seat)
        if act == "upgrade":
            return self._handle_upgrade(seat, data)
        if act == "mortgage":
            return self._handle_mortgage(seat, data)
        if act == "unmortgage":
            return self._handle_unmortgage(seat, data)
        if act == "propose_trade":
            return self._handle_propose_trade(seat, data)
        if act == "respond_trade":
            return self._handle_respond_trade(seat, data)
        if act == "end_turn":
            return self._handle_end_turn(seat)

        raise ValueError(f"不支持的大富翁操作：{action}")

    def _handle_roll(self, seat: MonopolySeat) -> dict[str, Any]:
        if self.phase != "roll":
            raise ValueError("当前不在掷骰阶段")
        if seat.seat_id != self.current_seat_id:
            raise ValueError("还没轮到你掷骰")

        d1 = self._rng.randint(1, 6)
        d2 = self._rng.randint(1, 6)
        total = d1 + d2
        self.last_dice = [d1, d2]
        self.last_chance_card = None
        self.pending_buy_tile_id = None

        # Handle Nebula Dock (jail/skip)
        if seat.jail_turns > 0:
            if d1 == d2:
                seat.jail_turns = 0
                prefix = f"{seat.name} 掷出双星 {d1}+{d2}，成功挣脱星云滞留港！"
            else:
                seat.jail_turns -= 1
                fee = min(DOCK_FEE, seat.coins)
                seat.coins -= fee
                self.warp_pot += fee
                seat.last_action = f"滞留港修整（交费 {fee}）"
                self.phase = "decision"
                self.status_text = (
                    f"{seat.name} 掷出 {d1}+{d2} 未脱离滞留港，支付修整费 {fee} 星币后"
                    f"停泊本轮（可管理地产或结束回合）。"
                )
                return self._record_event(
                    "dock_wait",
                    self.status_text,
                    {"seat_id": seat.seat_id, "dice": [d1, d2], "fee": fee},
                )
        else:
            prefix = f"{seat.name} 掷出 {d1}+{d2}={total}"

        old_pos = seat.position
        new_pos = (old_pos + total) % len(BOARD_SPECS)
        passed_start = (old_pos + total) >= len(BOARD_SPECS) and new_pos != 0
        seat.position = new_pos

        notes: list[str] = [prefix]
        if passed_start:
            seat.coins += PASS_START_BONUS
            notes.append(f"途经星港起点领 +{PASS_START_BONUS} 星币")

        return self._resolve_landing(seat, notes, allow_chance=True)

    def _resolve_landing(
        self,
        seat: MonopolySeat,
        notes: list[str],
        *,
        allow_chance: bool,
    ) -> dict[str, Any]:
        spec = BOARD_SPECS[seat.position]
        notes.append(f"抵达【{spec.name}】")

        if spec.kind == "start":
            seat.coins += LAND_START_BONUS
            notes.append(f"精准降落起点，获得 +{LAND_START_BONUS} 星币！")
            seat.last_action = f"降落起点 +{LAND_START_BONUS}"
            self.phase = "decision"
            self.status_text = "，".join(notes) + "。"
            return self._record_event(
                "roll", self.status_text, {"seat_id": seat.seat_id, "tile_id": spec.tile_id}
            )

        if spec.kind == "warp_gate":
            prize = self.warp_pot
            seat.coins += prize
            self.warp_pot = WARP_POT_BASE
            notes.append(f"喜提自由港星币奖池 +{prize} 星币！")
            seat.last_action = f"自由港领奖 +{prize}"
            self.phase = "decision"
            self.status_text = "，".join(notes) + "。"
            return self._record_event(
                "warp_jackpot",
                self.status_text,
                {"seat_id": seat.seat_id, "prize": prize},
            )

        if spec.kind == "nebula_dock":
            seat.jail_turns = 1
            notes.append("被星云引力捕获，下轮将滞留修整 1 回合")
            seat.last_action = "停泊星云滞留港"
            self.phase = "decision"
            self.status_text = "，".join(notes) + "。"
            return self._record_event(
                "docked", self.status_text, {"seat_id": seat.seat_id}
            )

        if spec.kind == "tax":
            survived, paid, liq = self._charge_player(
                seat,
                spec.tax_amount,
                to_warp_pot=True,
                reason=spec.name,
            )
            if liq:
                notes.append(f"自动抵押 {'、'.join(liq)} 筹款")
            if not survived:
                notes.append(f"无力缴纳 {spec.tax_amount} 星币税款，宣告破产！")
                return self._after_bankruptcy(seat, "，".join(notes))
            notes.append(f"缴纳 {paid} 星币注入自由港奖池")
            seat.last_action = f"缴税 -{paid}"
            self.phase = "decision"
            self.status_text = "，".join(notes) + "。"
            return self._record_event(
                "tax", self.status_text, {"seat_id": seat.seat_id, "paid": paid}
            )

        if spec.kind == "chance" and allow_chance:
            return self._resolve_chance(seat, notes)

        if spec.kind == "property":
            prop = self.properties[spec.tile_id]
            if prop.owner_seat_id is None:
                self.pending_buy_tile_id = spec.tile_id
                notes.append(f"无主星港（售价 {spec.price} 星币），可选择购入或跳过")
                seat.last_action = f"抵达无主港【{spec.name}】"
                self.phase = "decision"
                self.status_text = "，".join(notes) + "。"
                return self._record_event(
                    "land_unowned",
                    self.status_text,
                    {"seat_id": seat.seat_id, "tile_id": spec.tile_id, "price": spec.price},
                )
            if prop.owner_seat_id == seat.seat_id:
                notes.append("回到自家星港，可升级观星塔或结束回合")
                seat.last_action = f"巡视【{spec.name}】"
                self.phase = "decision"
                self.status_text = "，".join(notes) + "。"
                return self._record_event(
                    "land_own",
                    self.status_text,
                    {"seat_id": seat.seat_id, "tile_id": spec.tile_id},
                )
            owner = self._get_seat(prop.owner_seat_id)
            if prop.mortgaged:
                notes.append(f"该港由 {owner.name} 抵押中，免收通行费")
                seat.last_action = f"免租途经【{spec.name}】"
                self.phase = "decision"
                self.status_text = "，".join(notes) + "。"
                return self._record_event(
                    "land_mortgaged",
                    self.status_text,
                    {"seat_id": seat.seat_id, "tile_id": spec.tile_id},
                )
            rent = self._calculate_rent(spec.tile_id)
            survived, paid, liq = self._charge_player(
                seat,
                rent,
                creditor=owner,
                reason=f"支付 {owner.name} 过路费",
            )
            if liq:
                notes.append(f"被迫抵押 {'、'.join(liq)} 筹措过路费")
            if not survived:
                notes.append(
                    f"无力向 {owner.name} 支付 {rent} 星币过路费，破产并将剩余资产移交 {owner.name}！"
                )
                return self._after_bankruptcy(seat, "，".join(notes))
            notes.append(f"向 {owner.name} 支付过路费 {paid} 星币")
            seat.last_action = f"付租 -{paid} 给 {owner.name}"
            self.phase = "decision"
            self.status_text = "，".join(notes) + "。"
            return self._record_event(
                "rent",
                self.status_text,
                {
                    "seat_id": seat.seat_id,
                    "owner_seat_id": owner.seat_id,
                    "tile_id": spec.tile_id,
                    "rent": paid,
                },
            )

        self.phase = "decision"
        self.status_text = "，".join(notes) + "。"
        return self._record_event("roll", self.status_text, {"seat_id": seat.seat_id})

    def _resolve_chance(
        self, seat: MonopolySeat, notes: list[str]
    ) -> dict[str, Any]:
        card = self._draw_chance_card()
        self.last_chance_card = {
            "card_id": card.card_id,
            "title": card.title,
            "desc": card.desc,
            "seat_id": seat.seat_id,
            "seat_name": seat.name,
        }
        notes.append(f"抽到星运卡【{card.title}】：{card.desc}")

        if card.effect == "gain":
            seat.coins += card.value
            seat.last_action = f"星运 +{card.value}"
            self.phase = "decision"
            self.status_text = "，".join(notes)
            return self._record_event(
                "chance", self.status_text, {"seat_id": seat.seat_id, "card": self.last_chance_card}
            )

        if card.effect == "collect_all":
            total_got = 0
            for other in self._alive_seats():
                if other.seat_id == seat.seat_id:
                    continue
                take = min(card.value, other.coins)
                other.coins -= take
                seat.coins += take
                total_got += take
            notes.append(f"共收得 {total_got} 星币")
            seat.last_action = f"星运收租 +{total_got}"
            self.phase = "decision"
            self.status_text = "，".join(notes) + "。"
            return self._record_event(
                "chance", self.status_text, {"seat_id": seat.seat_id, "card": self.last_chance_card}
            )

        if card.effect == "pay":
            survived, paid, liq = self._charge_player(
                seat, card.value, to_warp_pot=True, reason=card.title
            )
            if liq:
                notes.append(f"自动抵押 {'、'.join(liq)} 筹款")
            if not survived:
                notes.append("无力支付而破产！")
                return self._after_bankruptcy(seat, "，".join(notes))
            seat.last_action = f"星运 -{paid}"
            self.phase = "decision"
            self.status_text = "，".join(notes)
            return self._record_event(
                "chance", self.status_text, {"seat_id": seat.seat_id, "card": self.last_chance_card}
            )

        if card.effect == "tower_tax":
            towers = sum(
                p.level
                for p in self.properties.values()
                if p.owner_seat_id == seat.seat_id
            )
            due = towers * card.value
            if due > 0:
                survived, paid, liq = self._charge_player(
                    seat, due, to_warp_pot=True, reason="观星塔维护费"
                )
                if liq:
                    notes.append(f"自动抵押 {'、'.join(liq)} 筹款")
                if not survived:
                    notes.append(f"共 {towers} 座观星塔需缴 {due} 星币，无力支付而破产！")
                    return self._after_bankruptcy(seat, "，".join(notes))
                notes.append(f"共计 {towers} 座塔缴纳 {paid} 星币")
            else:
                notes.append("名下暂无观星塔，免缴维护费")
            seat.last_action = f"星塔维护 -{due}"
            self.phase = "decision"
            self.status_text = "，".join(notes) + "。"
            return self._record_event(
                "chance", self.status_text, {"seat_id": seat.seat_id, "card": self.last_chance_card}
            )

        if card.effect == "goto_start":
            seat.position = 0
            return self._resolve_landing(seat, notes, allow_chance=False)

        if card.effect == "goto_warp":
            if seat.position > 12:
                seat.coins += PASS_START_BONUS
                notes.append(f"绕经起点 +{PASS_START_BONUS} 星币")
            seat.position = 12
            return self._resolve_landing(seat, notes, allow_chance=False)

        if card.effect == "goto_dock":
            seat.position = 6
            return self._resolve_landing(seat, notes, allow_chance=False)

        if card.effect == "move_rel":
            old_p = seat.position
            new_p = (old_p + card.value) % len(BOARD_SPECS)
            if card.value > 0 and old_p + card.value >= len(BOARD_SPECS) and new_p != 0:
                seat.coins += PASS_START_BONUS
                notes.append(f"途经起点 +{PASS_START_BONUS} 星币")
            seat.position = new_p
            return self._resolve_landing(seat, notes, allow_chance=False)

        self.phase = "decision"
        self.status_text = "，".join(notes)
        return self._record_event("chance", self.status_text, {"seat_id": seat.seat_id})

    def _after_bankruptcy(self, bankrupt_seat: MonopolySeat, text: str) -> dict[str, Any]:
        self.pending_buy_tile_id = None
        self.pending_trade = None
        alive = self._alive_seats()
        if len(alive) <= 1:
            self._record_event("bankrupt", text, {"seat_id": bankrupt_seat.seat_id})
            return self._finish_game(reason="其余对手全部破产")

        self._record_event("bankrupt", text, {"seat_id": bankrupt_seat.seat_id})
        return self._advance_turn(prefix_text=text)

    def _handle_buy(self, seat: MonopolySeat) -> dict[str, Any]:
        if self.phase != "decision" or seat.seat_id != self.current_seat_id:
            raise ValueError("当前不在你的决策阶段")
        if self.pending_buy_tile_id is None:
            raise ValueError("当前没有待购买的无主星港")

        tid = self.pending_buy_tile_id
        spec = BOARD_SPECS[tid]
        prop = self.properties[tid]
        if prop.owner_seat_id is not None:
            raise ValueError("该星港已有归属")
        if seat.coins < spec.price:
            raise ValueError(
                f"星币不足，购入【{spec.name}】需要 {spec.price} 星币，你仅有 {seat.coins} 星币"
            )

        seat.coins -= spec.price
        prop.owner_seat_id = seat.seat_id
        prop.level = 0
        prop.mortgaged = False
        self.pending_buy_tile_id = None
        seat.last_action = f"购入【{spec.name}】"

        monopoly_note = (
            f" 凑齐【{COLOR_GROUPS[spec.group]['name']}】全套垄断！"
            if self._has_full_group(seat.seat_id, spec.group)
            else ""
        )
        self.status_text = (
            f"{seat.name} 花费 {spec.price} 星币购入【{spec.name}】！{monopoly_note}"
        )
        return self._record_event(
            "buy",
            self.status_text,
            {"seat_id": seat.seat_id, "tile_id": tid, "price": spec.price},
        )

    def _handle_skip_buy(self, seat: MonopolySeat) -> dict[str, Any]:
        if self.phase != "decision" or seat.seat_id != self.current_seat_id:
            raise ValueError("当前不在你的决策阶段")
        if self.pending_buy_tile_id is None:
            raise ValueError("当前没有可跳过的购地提示")

        spec = BOARD_SPECS[self.pending_buy_tile_id]
        self.pending_buy_tile_id = None
        seat.last_action = f"放弃购入【{spec.name}】"
        self.status_text = f"{seat.name} 放弃购入【{spec.name}】，可继续管理地产或结束回合。"
        return self._record_event(
            "skip_buy",
            self.status_text,
            {"seat_id": seat.seat_id, "tile_id": spec.tile_id},
        )

    def _handle_upgrade(
        self, seat: MonopolySeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "decision" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的决策阶段建造观星塔")
        if self._upgrades_this_turn >= MAX_UPGRADES_PER_TURN:
            raise ValueError(f"每回合最多升级 {MAX_UPGRADES_PER_TURN} 次观星塔")

        raw_tid = data.get("tile_id")
        if not _is_strict_int(raw_tid) or int(raw_tid) not in self.properties:
            raise ValueError("无效的星港编号 tile_id")
        tid = int(raw_tid)
        prop = self.properties[tid]
        spec = BOARD_SPECS[tid]

        if prop.owner_seat_id != seat.seat_id:
            raise ValueError("你并不拥有该星港")
        if prop.mortgaged:
            raise ValueError("已抵押的星港需先赎回才能建造观星塔")
        if prop.level >= MAX_TOWER_LEVEL:
            raise ValueError(f"【{spec.name}】观星塔已达最高等级 Lv{MAX_TOWER_LEVEL}")

        cost = self._effective_upgrade_cost(seat.seat_id, tid)
        if seat.coins < cost:
            raise ValueError(f"星币不足，升级需要 {cost} 星币，你仅有 {seat.coins} 星币")

        seat.coins -= cost
        prop.level += 1
        self._upgrades_this_turn += 1
        new_rent = self._calculate_rent(tid)
        seat.last_action = f"升级【{spec.name}】至 Lv{prop.level}"
        self.status_text = (
            f"{seat.name} 花费 {cost} 星币将【{spec.name}】观星塔升至 Lv{prop.level}"
            f"（当前过路费 {new_rent} 星币）！"
        )
        return self._record_event(
            "upgrade",
            self.status_text,
            {"seat_id": seat.seat_id, "tile_id": tid, "level": prop.level, "cost": cost},
        )

    def _handle_mortgage(
        self, seat: MonopolySeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "decision" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的决策阶段抵押星港")

        raw_tid = data.get("tile_id")
        if not _is_strict_int(raw_tid) or int(raw_tid) not in self.properties:
            raise ValueError("无效的星港编号 tile_id")
        tid = int(raw_tid)
        prop = self.properties[tid]
        spec = BOARD_SPECS[tid]

        if prop.owner_seat_id != seat.seat_id:
            raise ValueError("你并不拥有该星港")
        if prop.mortgaged:
            raise ValueError("该星港已经处于抵押状态")

        refund = (spec.price // 2) + prop.level * (spec.upgrade_cost // 2)
        prop.level = 0
        prop.mortgaged = True
        seat.coins += refund
        seat.last_action = f"抵押【{spec.name}】+{refund}"
        self.status_text = f"{seat.name} 抵押【{spec.name}】，套现 {refund} 星币。"
        return self._record_event(
            "mortgage",
            self.status_text,
            {"seat_id": seat.seat_id, "tile_id": tid, "refund": refund},
        )

    def _handle_unmortgage(
        self, seat: MonopolySeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "decision" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的决策阶段赎回星港")

        raw_tid = data.get("tile_id")
        if not _is_strict_int(raw_tid) or int(raw_tid) not in self.properties:
            raise ValueError("无效的星港编号 tile_id")
        tid = int(raw_tid)
        prop = self.properties[tid]
        spec = BOARD_SPECS[tid]

        if prop.owner_seat_id != seat.seat_id:
            raise ValueError("你并不拥有该星港")
        if not prop.mortgaged:
            raise ValueError("该星港并未抵押")

        cost = self._unmortgage_cost(tid)
        if seat.coins < cost:
            raise ValueError(f"星币不足，赎回需要 {cost} 星币，你仅有 {seat.coins} 星币")

        seat.coins -= cost
        prop.mortgaged = False
        seat.last_action = f"赎回【{spec.name}】"
        self.status_text = f"{seat.name} 支付 {cost} 星币赎回【{spec.name}】！"
        return self._record_event(
            "unmortgage",
            self.status_text,
            {"seat_id": seat.seat_id, "tile_id": tid, "cost": cost},
        )

    def _handle_propose_trade(
        self, seat: MonopolySeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "decision" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的决策阶段发起星港交易")
        if self._trades_this_turn >= MAX_TRADES_PER_TURN:
            raise ValueError(f"每回合最多发起 {MAX_TRADES_PER_TURN} 次交易提案")

        target_id = str(data.get("target_seat_id") or "").strip()
        if not target_id or target_id == seat.seat_id:
            raise ValueError("请选择另一位有效的交易对象")
        target = self._get_seat(target_id)
        if target.bankrupt:
            raise ValueError("目标玩家已破产，无法交易")

        offer_coins = data.get("offer_coins", 0)
        request_coins = data.get("request_coins", 0)
        if not _is_strict_int(offer_coins) or int(offer_coins) < 0:
            raise ValueError("提供的星币数量无效")
        if not _is_strict_int(request_coins) or int(request_coins) < 0:
            raise ValueError("索取的星币数量无效")
        offer_coins = int(offer_coins)
        request_coins = int(request_coins)

        raw_offer_tiles = data.get("offer_tiles") or []
        raw_req_tiles = data.get("request_tiles") or []
        if not isinstance(raw_offer_tiles, list) or not isinstance(raw_req_tiles, list):
            raise ValueError("交易地块列表格式无效")

        offer_tiles: list[int] = []
        for t in raw_offer_tiles:
            if not _is_strict_int(t) or int(t) not in self.properties:
                raise ValueError(f"无效的提供星港编号：{t}")
            tid = int(t)
            if tid in offer_tiles:
                raise ValueError("提供星港列表存在重复项")
            prop = self.properties[tid]
            if prop.owner_seat_id != seat.seat_id:
                raise ValueError(f"你并未拥有【{BOARD_SPECS[tid].name}】")
            if prop.mortgaged:
                raise ValueError(f"【{BOARD_SPECS[tid].name}】处于抵押中，不可交易")
            offer_tiles.append(tid)

        request_tiles: list[int] = []
        for t in raw_req_tiles:
            if not _is_strict_int(t) or int(t) not in self.properties:
                raise ValueError(f"无效的索取星港编号：{t}")
            tid = int(t)
            if tid in request_tiles:
                raise ValueError("索取星港列表存在重复项")
            prop = self.properties[tid]
            if prop.owner_seat_id != target.seat_id:
                raise ValueError(f"{target.name} 并未拥有【{BOARD_SPECS[tid].name}】")
            if prop.mortgaged:
                raise ValueError(f"【{BOARD_SPECS[tid].name}】处于抵押中，不可交易")
            request_tiles.append(tid)

        if offer_coins > seat.coins:
            raise ValueError(f"你仅有 {seat.coins} 星币，无法提供 {offer_coins} 星币")
        if request_coins > target.coins:
            raise ValueError(f"{target.name} 仅有 {target.coins} 星币，无法支付 {request_coins} 星币")

        if (
            offer_coins == 0
            and request_coins == 0
            and not offer_tiles
            and not request_tiles
        ):
            raise ValueError("交易内容不能为空")

        self._trades_this_turn += 1
        self.pending_trade = PendingTrade(
            proposer_seat_id=seat.seat_id,
            target_seat_id=target.seat_id,
            offer_coins=offer_coins,
            request_coins=request_coins,
            offer_tiles=offer_tiles,
            request_tiles=request_tiles,
        )
        self.phase = "trade_pending"
        self.current_seat_id = target.seat_id
        seat.last_action = f"向 {target.name} 发起交易"

        offer_desc = self._format_trade_side(offer_coins, offer_tiles)
        req_desc = self._format_trade_side(request_coins, request_tiles)
        self.status_text = (
            f"{seat.name} 向 {target.name} 提出星港交易：以【{offer_desc}】换取【{req_desc}】，"
            f"请 {target.name} 决定接受或拒绝。"
        )
        return self._record_event(
            "trade_offer",
            self.status_text,
            {
                "proposer_seat_id": seat.seat_id,
                "target_seat_id": target.seat_id,
            },
        )

    def _handle_respond_trade(
        self, seat: MonopolySeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "trade_pending" or self.pending_trade is None:
            raise ValueError("当前没有待回复的交易提案")
        trade = self.pending_trade
        if seat.seat_id != trade.target_seat_id:
            raise ValueError("只有交易受邀方才能回复该交易")

        accept = bool(data.get("accept", False))
        proposer = self._get_seat(trade.proposer_seat_id)
        self.pending_trade = None
        self.phase = "decision"
        self.current_seat_id = proposer.seat_id

        if not accept:
            seat.last_action = "拒绝了交易提案"
            self.status_text = (
                f"{seat.name} 拒绝了 {proposer.name} 的交易提案，继续 {proposer.name} 的回合。"
            )
            return self._record_event(
                "trade_reject",
                self.status_text,
                {"proposer_seat_id": proposer.seat_id, "target_seat_id": seat.seat_id},
            )

        # Re-validate atomically
        if proposer.coins < trade.offer_coins or seat.coins < trade.request_coins:
            raise ValueError("交易双方星币余额已变化，无法成交")
        for tid in trade.offer_tiles:
            if self.properties[tid].owner_seat_id != proposer.seat_id:
                raise ValueError("提供星港归属已变化，无法成交")
        for tid in trade.request_tiles:
            if self.properties[tid].owner_seat_id != seat.seat_id:
                raise ValueError("索取星港归属已变化，无法成交")

        proposer.coins = proposer.coins - trade.offer_coins + trade.request_coins
        seat.coins = seat.coins - trade.request_coins + trade.offer_coins
        for tid in trade.offer_tiles:
            self.properties[tid].owner_seat_id = seat.seat_id
        for tid in trade.request_tiles:
            self.properties[tid].owner_seat_id = proposer.seat_id

        seat.last_action = "达成星港交易"
        proposer.last_action = "达成星港交易"
        self.status_text = (
            f"成交！{proposer.name} 与 {seat.name} 完成星港交易，继续 {proposer.name} 的回合。"
        )
        return self._record_event(
            "trade_accept",
            self.status_text,
            {"proposer_seat_id": proposer.seat_id, "target_seat_id": seat.seat_id},
        )

    def _handle_end_turn(self, seat: MonopolySeat) -> dict[str, Any]:
        if self.phase != "decision" or seat.seat_id != self.current_seat_id:
            raise ValueError("当前不在你的决策结束阶段")
        self.pending_buy_tile_id = None
        seat.last_action = seat.last_action or "结束回合"
        return self._advance_turn(prefix_text=f"{seat.name} 结束了回合")

    def _advance_turn(self, *, prefix_text: str) -> dict[str, Any]:
        alive = self._alive_seats()
        if len(alive) <= 1:
            return self._finish_game(reason="仅存一位星际大亨")

        n = len(self.seats)
        prev_idx = self.turn_index
        next_idx = prev_idx
        wrapped = False
        for step in range(1, n + 1):
            cand = (prev_idx + step) % n
            if cand <= prev_idx:
                wrapped = True
            if not self.seats[cand].bankrupt:
                next_idx = cand
                break

        if wrapped:
            self.round += 1
            if self.round > self.max_rounds:
                self.round = self.max_rounds
                return self._finish_game(reason=f"第 {self.max_rounds} 轮圆满结束")

        self.turn_index = next_idx
        self.phase = "roll"
        self.pending_buy_tile_id = None
        self.pending_trade = None
        self._upgrades_this_turn = 0
        self._trades_this_turn = 0
        next_seat = self.seats[next_idx]
        self.current_seat_id = next_seat.seat_id
        self.status_text = (
            f"{prefix_text}。第 {self.round}/{self.max_rounds} 轮，轮到 {next_seat.name} 掷骰！"
        )
        return self._record_event(
            "next_turn",
            self.status_text,
            {"next_seat_id": next_seat.seat_id},
        )

    def _finish_game(self, *, reason: str) -> dict[str, Any]:
        self.finished = True
        self.phase = "finished"
        self.current_seat_id = None
        self.pending_buy_tile_id = None
        self.pending_trade = None

        alive = self._alive_seats()
        contenders = alive if alive else list(self.seats)
        scores = {s.seat_id: self._seat_net_worth(s) for s in contenders}
        best = max(scores.values())
        winners = [s for s in contenders if scores[s.seat_id] == best]
        self.winner_seat_ids = [s.seat_id for s in winners]
        self.winner = (
            self.winner_seat_ids[0] if len(self.winner_seat_ids) == 1 else "draw"
        )
        names = "、".join(s.name for s in winners)
        if len(winners) == 1:
            self.status_text = (
                f"终局结算（{reason}）：{names} 以 {best} 星币总资产荣膺星际大富翁！"
            )
        else:
            self.status_text = (
                f"终局结算（{reason}）：{names} 以 {best} 星币总资产并列夺冠！"
            )
        return self._record_event(
            "finish",
            self.status_text,
            {"winner": self.winner, "winner_seat_ids": list(self.winner_seat_ids)},
        )

    def _format_trade_side(self, coins: int, tiles: list[int]) -> str:
        parts: list[str] = []
        if coins > 0:
            parts.append(f"{coins}星币")
        for tid in tiles:
            parts.append(BOARD_SPECS[tid].name)
        return "+".join(parts) if parts else "无"

    # ------------------------------------------------------------------
    # Deterministic 0-Token AI
    # ------------------------------------------------------------------

    def _ai_property_value(self, tid: int, for_seat_id: str) -> float:
        spec = BOARD_SPECS[tid]
        prop = self.properties[tid]
        base = float(spec.price + prop.level * spec.upgrade_cost)
        group_tids: list[int] = COLOR_GROUPS[spec.group]["tile_ids"]
        owned_in_group = sum(
            1
            for gtid in group_tids
            if self.properties[gtid].owner_seat_id == for_seat_id
        )
        if owned_in_group == len(group_tids) - 1 and prop.owner_seat_id != for_seat_id:
            return base * 1.45
        if owned_in_group == len(group_tids) and prop.owner_seat_id == for_seat_id:
            return base * 1.50
        return base

    def step_ai(self) -> dict[str, Any] | None:
        if self.finished or self.current_seat_id is None:
            return None
        seat = self._seat_map[self.current_seat_id]
        if not seat.is_ai or seat.bankrupt:
            return None

        if self.phase == "roll":
            return self.apply_action(seat.seat_id, "roll")

        if self.phase == "trade_pending" and self.pending_trade is not None:
            trade = self.pending_trade
            gain_val = float(trade.offer_coins) + sum(
                self._ai_property_value(t, seat.seat_id) for t in trade.offer_tiles
            )
            give_val = float(trade.request_coins) + sum(
                self._ai_property_value(t, seat.seat_id) for t in trade.request_tiles
            )
            # Also penalize letting proposer complete a monopoly cheaply
            for tid in trade.request_tiles:
                group_tids: list[int] = COLOR_GROUPS[BOARD_SPECS[tid].group]["tile_ids"]
                prop_owned = sum(
                    1
                    for g in group_tids
                    if self.properties[g].owner_seat_id == trade.proposer_seat_id
                )
                if prop_owned == len(group_tids) - 1:
                    give_val += 80.0
            accept = gain_val >= give_val - 15.0
            return self.apply_action(seat.seat_id, "respond_trade", {"accept": accept})

        if self.phase == "decision":
            # 1. Decide on pending unowned property
            if self.pending_buy_tile_id is not None:
                tid = self.pending_buy_tile_id
                spec = BOARD_SPECS[tid]
                group_tids: list[int] = COLOR_GROUPS[spec.group]["tile_ids"]
                near_set = (
                    sum(
                        1
                        for g in group_tids
                        if self.properties[g].owner_seat_id == seat.seat_id
                    )
                    >= len(group_tids) - 1
                )
                min_reserve = 60 if near_set else 160
                if seat.coins >= spec.price + min_reserve:
                    return self.apply_action(seat.seat_id, "buy")
                return self.apply_action(seat.seat_id, "skip_buy")

            # 2. Unmortgage if rich
            mortgaged_owned = [
                tid
                for tid, p in self.properties.items()
                if p.owner_seat_id == seat.seat_id and p.mortgaged
            ]
            mortgaged_owned.sort(key=lambda tid: -BOARD_SPECS[tid].price)
            for tid in mortgaged_owned:
                cost = self._unmortgage_cost(tid)
                if seat.coins >= cost + 350:
                    return self.apply_action(seat.seat_id, "unmortgage", {"tile_id": tid})

            # 3. Upgrade best owned unmortgaged port (up to per-turn cap)
            if self._upgrades_this_turn < MAX_UPGRADES_PER_TURN:
                upgradable = [
                    tid
                    for tid, p in self.properties.items()
                    if p.owner_seat_id == seat.seat_id
                    and not p.mortgaged
                    and p.level < MAX_TOWER_LEVEL
                ]
                upgradable.sort(
                    key=lambda tid: (
                        1 if self._has_full_group(seat.seat_id, BOARD_SPECS[tid].group) else 0,
                        BOARD_SPECS[tid].rents[self.properties[tid].level + 1]
                        - BOARD_SPECS[tid].rents[self.properties[tid].level],
                    ),
                    reverse=True,
                )
                for tid in upgradable:
                    cost = self._effective_upgrade_cost(seat.seat_id, tid)
                    if seat.coins >= cost + 240:
                        return self.apply_action(seat.seat_id, "upgrade", {"tile_id": tid})

            # 4. Smart color-set trade proposal (at most once per turn when 1 away from monopoly)
            if self._trades_this_turn == 0 and seat.coins >= 420:
                trade_payload = self._ai_find_trade_proposal(seat)
                if trade_payload is not None:
                    return self.apply_action(seat.seat_id, "propose_trade", trade_payload)

            return self.apply_action(seat.seat_id, "end_turn")

        return None

    def _ai_find_trade_proposal(self, seat: MonopolySeat) -> dict[str, Any] | None:
        for group, meta in COLOR_GROUPS.items():
            tids: list[int] = meta["tile_ids"]
            mine = [t for t in tids if self.properties[t].owner_seat_id == seat.seat_id]
            if len(mine) != len(tids) - 1:
                continue
            missing = next(t for t in tids if t not in mine)
            prop = self.properties[missing]
            if (
                prop.owner_seat_id is None
                or prop.owner_seat_id == seat.seat_id
                or prop.mortgaged
            ):
                continue
            target = self._seat_map[prop.owner_seat_id]
            if target.bankrupt:
                continue
            offer_cash = int(round(BOARD_SPECS[missing].price * 1.25))
            if seat.coins >= offer_cash + 220:
                return {
                    "target_seat_id": target.seat_id,
                    "offer_coins": offer_cash,
                    "request_coins": 0,
                    "offer_tiles": [],
                    "request_tiles": [missing],
                }
        return None

    # ------------------------------------------------------------------
    # Public Snapshot
    # ------------------------------------------------------------------

    def public_snapshot(
        self, viewer_visitor_number: int | None = None
    ) -> dict[str, Any]:
        viewer_seat = self.seat_for_visitor(viewer_visitor_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        can_act = (
            not self.finished
            and viewer_seat_id is not None
            and viewer_seat_id == self.current_seat_id
        )

        seat_names = {s.seat_id: s.name for s in self.seats}
        board_view: list[dict[str, Any]] = []
        for spec in BOARD_SPECS:
            entry: dict[str, Any] = {
                "tile_id": spec.tile_id,
                "kind": spec.kind,
                "name": spec.name,
                "group": spec.group,
                "group_color": (
                    COLOR_GROUPS[spec.group]["color"] if spec.group in COLOR_GROUPS else ""
                ),
                "price": spec.price,
                "upgrade_cost": spec.upgrade_cost,
                "rents": list(spec.rents),
                "tax_amount": spec.tax_amount,
            }
            if spec.kind == "property":
                prop = self.properties[spec.tile_id]
                entry.update(
                    {
                        "owner_seat_id": prop.owner_seat_id,
                        "owner_name": (
                            seat_names.get(prop.owner_seat_id)
                            if prop.owner_seat_id
                            else None
                        ),
                        "level": prop.level,
                        "mortgaged": prop.mortgaged,
                        "current_rent": self._calculate_rent(spec.tile_id),
                        "effective_upgrade_cost": (
                            self._effective_upgrade_cost(prop.owner_seat_id, spec.tile_id)
                            if prop.owner_seat_id
                            else spec.upgrade_cost
                        ),
                        "unmortgage_cost": self._unmortgage_cost(spec.tile_id),
                        "group_monopoly": (
                            self._has_full_group(prop.owner_seat_id, spec.group)
                            if prop.owner_seat_id
                            else False
                        ),
                    }
                )
            board_view.append(entry)

        seats_view: list[dict[str, Any]] = []
        for s in self.seats:
            owned = self._owned_tile_ids(s.seat_id)
            seats_view.append(
                {
                    "seat_id": s.seat_id,
                    "visitor_number": s.visitor_number,
                    "name": s.name,
                    "is_ai": s.is_ai,
                    "persona": s.persona,
                    "color": s.color,
                    "coins": s.coins,
                    "net_worth": self._seat_net_worth(s),
                    "position": s.position,
                    "tile_name": BOARD_SPECS[s.position].name,
                    "jail_turns": s.jail_turns,
                    "bankrupt": s.bankrupt,
                    "owned_tiles": owned,
                    "owned_count": len(owned),
                    "is_current": (not self.finished and s.seat_id == self.current_seat_id),
                    "last_action": s.last_action,
                }
            )

        legal_hints: dict[str, Any] = {
            "can_buy": False,
            "upgradeable_tiles": [],
            "mortgageable_tiles": [],
            "unmortgageable_tiles": [],
        }
        if can_act and viewer_seat is not None and self.phase == "decision":
            if self.pending_buy_tile_id is not None:
                legal_hints["can_buy"] = (
                    viewer_seat.coins >= BOARD_SPECS[self.pending_buy_tile_id].price
                )
            if self._upgrades_this_turn < MAX_UPGRADES_PER_TURN:
                legal_hints["upgradeable_tiles"] = [
                    tid
                    for tid, p in self.properties.items()
                    if p.owner_seat_id == viewer_seat.seat_id
                    and not p.mortgaged
                    and p.level < MAX_TOWER_LEVEL
                    and viewer_seat.coins >= self._effective_upgrade_cost(viewer_seat.seat_id, tid)
                ]
            legal_hints["mortgageable_tiles"] = [
                tid
                for tid, p in self.properties.items()
                if p.owner_seat_id == viewer_seat.seat_id and not p.mortgaged
            ]
            legal_hints["unmortgageable_tiles"] = [
                tid
                for tid, p in self.properties.items()
                if p.owner_seat_id == viewer_seat.seat_id
                and p.mortgaged
                and viewer_seat.coins >= self._unmortgage_cost(tid)
            ]

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "max_rounds": self.max_rounds,
            "current_seat_id": self.current_seat_id,
            "viewer_seat_id": viewer_seat_id,
            "can_act": can_act,
            "seats": seats_view,
            "board": board_view,
            "color_groups": {k: dict(v) for k, v in COLOR_GROUPS.items()},
            "dice": list(self.last_dice) if self.last_dice is not None else None,
            "warp_pot": self.warp_pot,
            "pending_buy_tile_id": self.pending_buy_tile_id,
            "pending_trade": (
                self.pending_trade.as_dict(seat_names)
                if self.pending_trade is not None
                else None
            ),
            "last_chance_card": (
                dict(self.last_chance_card) if self.last_chance_card is not None else None
            ),
            "legal_hints": legal_hints,
            "finished": self.finished,
            "winner": self.winner,
            "winner_seat_ids": list(self.winner_seat_ids),
            "seq": self.seq,
            "status_text": self.status_text,
            "event_log": [dict(ev) for ev in self.event_log[-PUBLIC_EVENT_LIMIT:]],
        }
