from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Literal

GemColor = Literal["white", "blue", "green", "red", "black"]
TokenColor = Literal["white", "blue", "green", "red", "black", "gold"]
SplendorPhase = Literal["playing", "discard", "finished"]

GEM_COLORS: tuple[GemColor, ...] = ("white", "blue", "green", "red", "black")
ALL_COLORS: tuple[TokenColor, ...] = ("white", "blue", "green", "red", "black", "gold")
GEM_COLOR_SET: frozenset[str] = frozenset(GEM_COLORS)
ALL_COLOR_SET: frozenset[str] = frozenset(ALL_COLORS)

COLOR_LABELS_ZH: dict[str, str] = {
    "white": "钻",
    "blue": "蓝",
    "green": "翠",
    "red": "红",
    "black": "曜",
    "gold": "金",
}

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 2
DEFAULT_TARGET_POINTS = 15
MAX_TOKENS = 10
MAX_RESERVED = 3
MAX_EVENTS = 80
TIER_SLOTS = 4

BANK_GEMS_BY_PLAYERS: dict[int, int] = {
    2: 4,
    3: 5,
    4: 7,
}
BANK_GOLD_TOKENS = 5


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class SplendorCard:
    """One immutable development card in the authentic 90-card Splendor deck."""

    id: str
    tier: Literal[1, 2, 3]
    bonus: GemColor
    points: int
    cost: dict[GemColor, int]

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "tier": self.tier,
            "bonus": self.bonus,
            "points": self.points,
            "cost": dict(self.cost),
        }


@dataclass(frozen=True, slots=True)
class SplendorNoble:
    """One immutable Noble tile worth 3 prestige points."""

    id: str
    name: str
    points: int
    req: dict[GemColor, int]

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "points": self.points,
            "req": dict(self.req),
        }


def build_splendor_decks() -> dict[int, list[SplendorCard]]:
    """Build the authentic 90-card Splendor decks (40 Tier-1, 30 Tier-2, 20 Tier-3)."""
    tier1: list[SplendorCard] = []
    tier2: list[SplendorCard] = []
    tier3: list[SplendorCard] = []

    idx1 = 1
    idx2 = 1
    idx3 = 1

    for i, bonus in enumerate(GEM_COLORS):
        o0 = bonus
        o1 = GEM_COLORS[(i + 1) % 5]
        o2 = GEM_COLORS[(i + 2) % 5]
        o3 = GEM_COLORS[(i + 3) % 5]
        o4 = GEM_COLORS[(i + 4) % 5]

        # Tier 1: 8 cards per bonus color (40 total)
        t1_specs: tuple[tuple[int, dict[GemColor, int]], ...] = (
            (0, {o1: 1, o2: 1, o3: 1, o4: 1}),
            (0, {o1: 1, o2: 2, o3: 1, o4: 1}),
            (0, {o1: 2, o2: 2, o4: 1}),
            (0, {o0: 1, o1: 3, o4: 1}),
            (0, {o3: 2, o4: 1}),
            (0, {o1: 2, o4: 2}),
            (0, {o1: 3}),
            (1, {o2: 4}),
        )
        for pts, cost in t1_specs:
            tier1.append(
                SplendorCard(
                    id=f"t1_{idx1:02d}",
                    tier=1,
                    bonus=bonus,
                    points=pts,
                    cost=cost,
                )
            )
            idx1 += 1

        # Tier 2: 6 cards per bonus color (30 total)
        t2_specs: tuple[tuple[int, dict[GemColor, int]], ...] = (
            (1, {o2: 3, o3: 2, o4: 2}),
            (1, {o0: 2, o1: 3, o3: 3}),
            (2, {o2: 1, o3: 4, o4: 2}),
            (2, {o3: 5, o4: 3}),
            (2, {o3: 5}),
            (3, {o0: 6}),
        )
        for pts, cost in t2_specs:
            tier2.append(
                SplendorCard(
                    id=f"t2_{idx2:02d}",
                    tier=2,
                    bonus=bonus,
                    points=pts,
                    cost=cost,
                )
            )
            idx2 += 1

        # Tier 3: 4 cards per bonus color (20 total)
        t3_specs: tuple[tuple[int, dict[GemColor, int]], ...] = (
            (3, {o1: 3, o2: 3, o3: 5, o4: 3}),
            (4, {o4: 7}),
            (4, {o0: 3, o3: 3, o4: 6}),
            (5, {o0: 3, o4: 7}),
        )
        for pts, cost in t3_specs:
            tier3.append(
                SplendorCard(
                    id=f"t3_{idx3:02d}",
                    tier=3,
                    bonus=bonus,
                    points=pts,
                    cost=cost,
                )
            )
            idx3 += 1

    return {1: tier1, 2: tier2, 3: tier3}


def build_splendor_nobles() -> list[SplendorNoble]:
    """Build the authentic 10 Noble tiles (five 4-4 pairs and five 3-3-3 trios)."""
    specs: tuple[tuple[str, dict[GemColor, int]], ...] = (
        ("白钻公爵", {"white": 4, "blue": 4}),
        ("星蓝女侯", {"blue": 4, "green": 4}),
        ("翠玉贤者", {"green": 4, "red": 4}),
        ("绯红亲王", {"red": 4, "black": 4}),
        ("曜石伯爵", {"black": 4, "white": 4}),
        ("星辉女王", {"white": 3, "blue": 3, "green": 3}),
        ("天穹大公", {"blue": 3, "green": 3, "red": 3}),
        ("光耀主教", {"green": 3, "red": 3, "black": 3}),
        ("绯月女公爵", {"red": 3, "black": 3, "white": 3}),
        ("星辰宰相", {"black": 3, "white": 3, "blue": 3}),
    )
    return [
        SplendorNoble(id=f"n_{idx:02d}", name=name, points=3, req=req)
        for idx, (name, req) in enumerate(specs, start=1)
    ]


@dataclass(slots=True)
class ReservedEntry:
    card: SplendorCard
    blind: bool = False


@dataclass(slots=True)
class SplendorSeat:
    """One seated player (human or AI) in a Splendor match."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    points: int = 0
    tokens: dict[TokenColor, int] = field(
        default_factory=lambda: {c: 0 for c in ALL_COLORS}
    )
    bonuses: dict[GemColor, int] = field(
        default_factory=lambda: {c: 0 for c in GEM_COLORS}
    )
    cards: list[SplendorCard] = field(default_factory=list)
    reserved: list[ReservedEntry] = field(default_factory=list)
    nobles: list[SplendorNoble] = field(default_factory=list)
    last_action: str = ""

    @property
    def token_total(self) -> int:
        return sum(self.tokens.values())


def _parse_seats(players: list[dict[str, Any]]) -> list[SplendorSeat]:
    if not isinstance(players, list) or not (
        MIN_PLAYERS <= len(players) <= MAX_PLAYERS
    ):
        raise ValueError(f"璀璨宝石需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[SplendorSeat] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(players):
        if not isinstance(raw, dict) or not str(raw.get("seat_id") or "").strip():
            raise ValueError(f"第 {index + 1} 位玩家缺少有效的 seat_id")
        seat_id = str(raw.get("seat_id") or "").strip()
        if seat_id in seen_ids:
            raise ValueError(f"座位编号重复：{seat_id}")
        seen_ids.add(seat_id)
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif _is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"座位 {seat_id} 的 visitor_number 无效")
        name = str(raw.get("name") or seat_id).strip() or seat_id
        is_ai = bool(raw.get("is_ai", False))
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            SplendorSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


def _format_gems_zh(gems: dict[str, int]) -> str:
    parts = [
        f"{COLOR_LABELS_ZH.get(c, c)}×{gems[c]}"
        for c in ALL_COLORS
        if gems.get(c, 0) > 0
    ]
    return "、".join(parts) if parts else "无"


class SplendorGame:
    """Server-authoritative 2–4 player 《璀璨宝石》 (Splendor) engine.

    Privacy invariants:
    - Blind-reserved cards (from ``reserve_deck``) NEVER leak their identity,
      bonus, cost, or points in ``events``, ``last_fx``, ``summary``, or any
      other viewer's ``snapshot()``.
    - ``my_reserved`` exposes ONLY the viewing seat's reserved cards
      (spectators receive ``[]``).
    - ``seats`` exposes only ``reserved_count`` for each seat.
    """

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: list[dict[str, Any]],
        *,
        seed: int | None = None,
        target_points: int = DEFAULT_TARGET_POINTS,
        **options: Any,
    ) -> None:
        _ = options
        if not _is_strict_int(target_points) or not (5 <= int(target_points) <= 30):
            raise ValueError("目标威望分数必须在 5 到 30 之间")

        self.game_type: str = "splendor"
        self.seats: list[SplendorSeat] = _parse_seats(players)
        self._seat_map: dict[str, SplendorSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)
        self.target_points: int = int(target_points)

        self.phase: SplendorPhase = "playing"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""
        self._winners: list[str] = []
        self.final_round: bool = False
        self.current_index: int = 0
        self._stalled_turns: int = 0

        # Bank tokens
        per_gem = BANK_GEMS_BY_PLAYERS[len(self.seats)]
        self.bank: dict[TokenColor, int] = {c: per_gem for c in GEM_COLORS}
        self.bank["gold"] = BANK_GOLD_TOKENS

        # Decks and 4 face-up slots per tier
        self._decks: dict[int, list[SplendorCard]] = build_splendor_decks()
        self.tiers: dict[int, list[SplendorCard]] = {1: [], 2: [], 3: []}
        for tier in (1, 2, 3):
            self._rng.shuffle(self._decks[tier])
            for _ in range(TIER_SLOTS):
                if self._decks[tier]:
                    self.tiers[tier].append(self._decks[tier].pop())

        # Nobles: players + 1
        all_nobles = build_splendor_nobles()
        self._rng.shuffle(all_nobles)
        self.nobles: list[SplendorNoble] = all_nobles[: len(self.seats) + 1]

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        first = self.seats[self.current_index]
        self.summary: str = (
            f"璀璨宝石开局（目标 {self.target_points} 威望），轮到 {first.name} 行动"
        )
        self._record_event(
            {
                "kind": "start",
                "target_points": self.target_points,
                "current_seat_id": first.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Properties & Shared Contract Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat(self) -> SplendorSeat:
        return self.seats[self.current_index]

    @property
    def current_seat_id(self) -> str | None:
        return None if self.finished else self.seats[self.current_index].seat_id

    def did_seat_win(self, seat_id: str) -> bool:
        return self.finished and seat_id in self._winners

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished:
            return []
        nums: list[int] = []
        for sid in self._winners:
            seat = self._seat_map.get(sid)
            if seat is not None and seat.visitor_number is not None:
                nums.append(seat.visitor_number)
        return nums

    def human_won(self, visitor_number: int | None = None) -> bool:
        winners = self.winning_visitor_numbers()
        if visitor_number is not None:
            if not _is_strict_int(visitor_number):
                return False
            return int(visitor_number) in winners
        return bool(winners)

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _get_seat(self, seat_id: str) -> SplendorSeat:
        seat = self._seat_map.get(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(self, viewer_number: int | None) -> SplendorSeat | None:
        if viewer_number is None or not _is_strict_int(viewer_number):
            return None
        num = int(viewer_number)
        for seat in self.seats:
            if seat.visitor_number == num:
                return seat
        return None

    def _emit_fx(self, kind: str, **payload: Any) -> dict[str, Any]:
        self._fx_seq += 1
        fx: dict[str, Any] = {"id": self._fx_seq, "kind": kind, **payload}
        self.last_fx = fx
        return fx

    def _record_event(self, event: dict[str, Any]) -> dict[str, Any]:
        self.seq += 1
        entry = {"seq": self.seq, **event}
        self.events.append(entry)
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]
        return dict(entry)

    def _compute_payment(
        self, seat: SplendorSeat, card: SplendorCard
    ) -> dict[TokenColor, int] | None:
        payment: dict[TokenColor, int] = {c: 0 for c in ALL_COLORS}
        gold_needed = 0
        for color in GEM_COLORS:
            req = max(0, card.cost.get(color, 0) - seat.bonuses[color])
            if req == 0:
                continue
            avail = seat.tokens[color]
            if avail >= req:
                payment[color] = req
            else:
                payment[color] = avail
                gold_needed += req - avail
        if gold_needed > seat.tokens["gold"]:
            return None
        payment["gold"] = gold_needed
        return payment

    def _can_afford(self, seat: SplendorSeat, card: SplendorCard) -> bool:
        return self._compute_payment(seat, card) is not None

    def _affordable_card_ids_for(self, seat: SplendorSeat) -> list[str]:
        if self.finished:
            return []
        if self.phase == "discard" and seat.seat_id == self.current_seat_id:
            return []
        ids: list[str] = []
        for tier in (1, 2, 3):
            for card in self.tiers[tier]:
                if self._can_afford(seat, card):
                    ids.append(card.id)
        for entry in seat.reserved:
            if self._can_afford(seat, entry.card):
                ids.append(entry.card.id)
        return ids

    def _find_table_card(self, card_id: str) -> tuple[int, int, SplendorCard] | None:
        for tier in (1, 2, 3):
            for idx, card in enumerate(self.tiers[tier]):
                if card.id == card_id:
                    return tier, idx, card
        return None

    def _check_noble_visit(self, seat: SplendorSeat) -> SplendorNoble | None:
        for idx, noble in enumerate(self.nobles):
            if all(seat.bonuses[c] >= req for c, req in noble.req.items()):
                claimed = self.nobles.pop(idx)
                seat.nobles.append(claimed)
                seat.points += claimed.points
                return claimed
        return None

    def _finish_game(self, reason: str = "") -> dict[str, Any]:
        self.finished = True
        self.phase = "finished"

        max_pts = max(s.points for s in self.seats)
        top_by_pts = [s for s in self.seats if s.points == max_pts]
        min_cards = min(len(s.cards) for s in top_by_pts)
        winners = [s for s in top_by_pts if len(s.cards) == min_cards]

        self._winners = [s.seat_id for s in winners]
        self.winner = winners[0].seat_id
        if len(winners) == 1:
            w = winners[0]
            self.winner_label = f"{w.name} 以 {w.points} 威望赢得璀璨宝石！"
        else:
            names = "、".join(w.name for w in winners)
            self.winner_label = f"{names} 并列 {max_pts} 威望共同获胜！"

        self.summary = (
            f"{reason} {self.winner_label}".strip() if reason else self.winner_label
        )
        self._emit_fx(
            "splendor_win",
            winner=self.winner,
            winners=list(self._winners),
            points=max_pts,
        )
        return self._record_event(
            {
                "kind": "win",
                "winner": self.winner,
                "winners": list(self._winners),
                "points": max_pts,
                "text": self.summary,
            }
        )

    def _end_turn(self, acting_seat: SplendorSeat) -> dict[str, Any] | None:
        """Finalize turn: check final-round trigger, advance seat, or finish match."""
        if acting_seat.points >= self.target_points and not self.final_round:
            self.final_round = True

        is_last_in_round = self.current_index == len(self.seats) - 1
        if self.final_round and is_last_in_round:
            return self._finish_game()

        self.current_index = (self.current_index + 1) % len(self.seats)
        if self.current_index == 0:
            self.round += 1
        self.phase = "playing"
        return None

    # ------------------------------------------------------------------
    # Player Actions
    # ------------------------------------------------------------------

    def apply_seat_action(
        self, seat_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Apply one authoritative player action for ``seat_id``."""
        if self.finished:
            raise ValueError("本局璀璨宝石已经结束")
        if not isinstance(payload, dict) or not payload:
            raise ValueError("操作参数必须是非空字典")

        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你行动")

        action = str(payload.get("action") or "").strip()
        if self.phase == "discard":
            if action != "discard_gems":
                excess = seat.token_total - MAX_TOKENS
                raise ValueError(f"当前宝石超过上限，必须先弃置 {excess} 枚宝石")
            return self._action_discard_gems(seat, payload)

        if action == "take_gems":
            return self._action_take_gems(seat, payload)
        if action == "buy":
            return self._action_buy(seat, payload)
        if action == "reserve":
            return self._action_reserve(seat, payload)
        if action == "reserve_deck":
            return self._action_reserve_deck(seat, payload)
        if action == "discard_gems":
            raise ValueError("当前未超过宝石上限，无需弃置宝石")
        raise ValueError(f"不支持的璀璨宝石操作：{action}")

    def _action_take_gems(
        self, seat: SplendorSeat, payload: dict[str, Any]
    ) -> dict[str, Any]:
        raw_gems = payload.get("gems")
        if not isinstance(raw_gems, dict) or not raw_gems:
            raise ValueError("拿取宝石必须提供非空的 gems 字典")

        gems: dict[GemColor, int] = {}
        for k, v in raw_gems.items():
            if not _is_strict_int(v) or int(v) < 0:
                raise ValueError("宝石数量必须是非负整数")
            cnt = int(v)
            if cnt == 0:
                continue
            if k == "gold":
                raise ValueError("黄金万能币只能通过预留发展卡获得，不能直接拿取")
            if k not in GEM_COLOR_SET:
                raise ValueError(f"未知的宝石颜色：{k}")
            gems[k] = cnt  # type: ignore[index]

        if not gems:
            raise ValueError("至少需要拿取 1 枚宝石")

        if len(gems) == 1:
            color, cnt = next(iter(gems.items()))
            if cnt == 2:
                if self.bank[color] < 4:
                    raise ValueError(
                        f"银行中{COLOR_LABELS_ZH[color]}宝石不足 4 枚，无法同色拿取 2 枚"
                    )
            elif cnt == 1:
                if self.bank[color] < 1:
                    raise ValueError(f"银行中{COLOR_LABELS_ZH[color]}宝石已空")
            else:
                raise ValueError("单色最多拿取 2 枚宝石")
        elif 2 <= len(gems) <= 3:
            for color, cnt in gems.items():
                if cnt != 1:
                    raise ValueError("拿取多种颜色宝石时，每种只能拿取 1 枚")
                if self.bank[color] < 1:
                    raise ValueError(f"银行中{COLOR_LABELS_ZH[color]}宝石不足")
        else:
            raise ValueError("每次最多拿取 3 种不同颜色的宝石")

        for color, cnt in gems.items():
            self.bank[color] -= cnt
            seat.tokens[color] += cnt

        self._stalled_turns = 0
        gems_text = _format_gems_zh(dict(gems))
        seat.last_action = f"拿取宝石：{gems_text}"

        if seat.token_total > MAX_TOKENS:
            self.phase = "discard"
            excess = seat.token_total - MAX_TOKENS
            self.summary = (
                f"{seat.name} 拿取了 {gems_text}，超出上限需弃置 {excess} 枚宝石"
            )
            self._emit_fx(
                "splendor_take",
                seat_id=seat.seat_id,
                gems=dict(gems),
                must_discard=excess,
            )
            return self._record_event(
                {
                    "kind": "take_gems",
                    "seat_id": seat.seat_id,
                    "gems": dict(gems),
                    "must_discard": excess,
                    "text": self.summary,
                }
            )

        win_event = self._end_turn(seat)
        if win_event is not None:
            return win_event

        next_seat = self.current_seat
        self.summary = f"{seat.name} 拿取了 {gems_text}，轮到 {next_seat.name}"
        self._emit_fx(
            "splendor_take",
            seat_id=seat.seat_id,
            gems=dict(gems),
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "take_gems",
                "seat_id": seat.seat_id,
                "gems": dict(gems),
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def _action_discard_gems(
        self, seat: SplendorSeat, payload: dict[str, Any]
    ) -> dict[str, Any]:
        raw_gems = payload.get("gems")
        if not isinstance(raw_gems, dict) or not raw_gems:
            raise ValueError("弃置宝石必须提供非空的 gems 字典")

        excess = seat.token_total - MAX_TOKENS
        if excess <= 0:
            self.phase = "playing"
            raise ValueError("当前宝石未超过上限")

        discard: dict[TokenColor, int] = {}
        for k, v in raw_gems.items():
            if not _is_strict_int(v) or int(v) < 0:
                raise ValueError("弃置数量必须是非负整数")
            cnt = int(v)
            if cnt == 0:
                continue
            if k not in ALL_COLOR_SET:
                raise ValueError(f"未知的宝石颜色：{k}")
            if seat.tokens[k] < cnt:  # type: ignore[index]
                raise ValueError(f"你的{COLOR_LABELS_ZH[k]}宝石数量不足")
            discard[k] = cnt  # type: ignore[index]

        if sum(discard.values()) != excess:
            raise ValueError(f"必须恰好弃置 {excess} 枚宝石使总数降至 {MAX_TOKENS}")

        for color, cnt in discard.items():
            seat.tokens[color] -= cnt
            self.bank[color] += cnt

        gems_text = _format_gems_zh(dict(discard))
        seat.last_action = f"弃置多余宝石：{gems_text}"

        win_event = self._end_turn(seat)
        if win_event is not None:
            return win_event

        next_seat = self.current_seat
        self.summary = f"{seat.name} 弃置了 {gems_text}，轮到 {next_seat.name}"
        self._emit_fx(
            "splendor_discard",
            seat_id=seat.seat_id,
            gems=dict(discard),
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "discard_gems",
                "seat_id": seat.seat_id,
                "gems": dict(discard),
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def _action_buy(
        self, seat: SplendorSeat, payload: dict[str, Any]
    ) -> dict[str, Any]:
        card_id = str(payload.get("card_id") or "").strip()
        if not card_id:
            raise ValueError("购买发展卡必须指定 card_id")

        from_reserved = False
        reserved_idx = -1
        card: SplendorCard | None = None
        table_tier = 0
        table_idx = -1

        for idx, entry in enumerate(seat.reserved):
            if entry.card.id == card_id:
                from_reserved = True
                reserved_idx = idx
                card = entry.card
                break

        if card is None:
            found = self._find_table_card(card_id)
            if found is not None:
                table_tier, table_idx, card = found

        if card is None:
            raise ValueError("未找到可购买的该发展卡")

        payment = self._compute_payment(seat, card)
        if payment is None:
            raise ValueError("宝石不足，无法购买该发展卡")

        for color, cnt in payment.items():
            if cnt > 0:
                seat.tokens[color] -= cnt
                self.bank[color] += cnt

        if from_reserved:
            seat.reserved.pop(reserved_idx)
        else:
            self.tiers[table_tier].pop(table_idx)
            if self._decks[table_tier]:
                self.tiers[table_tier].insert(table_idx, self._decks[table_tier].pop())

        seat.cards.append(card)
        seat.bonuses[card.bonus] += 1
        seat.points += card.points
        self._stalled_turns = 0

        noble = self._check_noble_visit(seat)
        bonus_zh = COLOR_LABELS_ZH[card.bonus]
        pts_text = f"+{card.points} 威望" if card.points > 0 else "0 威望"
        source_text = "预留" if from_reserved else f"{card.tier}级"
        noble_text = f"，并吸引贵族「{noble.name}」造访(+3)" if noble else ""
        final_note = ""
        if seat.points >= self.target_points and not self.final_round:
            final_note = "，触发最终同轮决胜！"

        seat.last_action = f"购买{source_text}{bonus_zh}卡（{pts_text}）{noble_text}"

        win_event = self._end_turn(seat)
        if win_event is not None:
            return win_event

        next_seat = self.current_seat
        self.summary = (
            f"{seat.name} 购买了{source_text}{bonus_zh}卡（{pts_text}）"
            f"{noble_text}{final_note}，轮到 {next_seat.name}"
        )
        self._emit_fx(
            "splendor_buy",
            seat_id=seat.seat_id,
            card=card.as_dict(),
            noble=noble.as_dict() if noble else None,
            points=seat.points,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "buy",
                "seat_id": seat.seat_id,
                "card": card.as_dict(),
                "from_reserved": from_reserved,
                "noble": noble.as_dict() if noble else None,
                "points": seat.points,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def _action_reserve(
        self, seat: SplendorSeat, payload: dict[str, Any]
    ) -> dict[str, Any]:
        if len(seat.reserved) >= MAX_RESERVED:
            raise ValueError(f"最多只能预留 {MAX_RESERVED} 张发展卡")

        card_id = str(payload.get("card_id") or "").strip()
        if not card_id:
            raise ValueError("预留桌面发展卡必须指定 card_id")

        found = self._find_table_card(card_id)
        if found is None:
            raise ValueError("桌面上不存在该发展卡")
        tier, idx, card = found

        self.tiers[tier].pop(idx)
        if self._decks[tier]:
            self.tiers[tier].insert(idx, self._decks[tier].pop())

        seat.reserved.append(ReservedEntry(card=card, blind=False))
        got_gold = False
        if self.bank["gold"] > 0:
            self.bank["gold"] -= 1
            seat.tokens["gold"] += 1
            got_gold = True

        self._stalled_turns = 0
        gold_note = "并获得 1 枚黄金" if got_gold else "（银行黄金已空）"
        seat.last_action = f"预留 {tier} 级发展卡{gold_note}"

        if seat.token_total > MAX_TOKENS:
            self.phase = "discard"
            excess = seat.token_total - MAX_TOKENS
            self.summary = (
                f"{seat.name} 预留了 1 张 {tier} 级发展卡{gold_note}，"
                f"需弃置 {excess} 枚宝石"
            )
            self._emit_fx(
                "splendor_reserve",
                seat_id=seat.seat_id,
                tier=tier,
                blind=False,
                got_gold=got_gold,
                must_discard=excess,
            )
            return self._record_event(
                {
                    "kind": "reserve",
                    "seat_id": seat.seat_id,
                    "tier": tier,
                    "blind": False,
                    "got_gold": got_gold,
                    "must_discard": excess,
                    "text": self.summary,
                }
            )

        win_event = self._end_turn(seat)
        if win_event is not None:
            return win_event

        next_seat = self.current_seat
        self.summary = (
            f"{seat.name} 预留了 1 张 {tier} 级发展卡{gold_note}，轮到 {next_seat.name}"
        )
        self._emit_fx(
            "splendor_reserve",
            seat_id=seat.seat_id,
            tier=tier,
            blind=False,
            got_gold=got_gold,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "reserve",
                "seat_id": seat.seat_id,
                "tier": tier,
                "blind": False,
                "got_gold": got_gold,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def _action_reserve_deck(
        self, seat: SplendorSeat, payload: dict[str, Any]
    ) -> dict[str, Any]:
        if len(seat.reserved) >= MAX_RESERVED:
            raise ValueError(f"最多只能预留 {MAX_RESERVED} 张发展卡")

        tier_raw = payload.get("tier")
        if _is_strict_int(tier_raw):
            tier = int(tier_raw)
        elif isinstance(tier_raw, str) and tier_raw.strip() in {"1", "2", "3"}:
            tier = int(tier_raw.strip())
        else:
            raise ValueError("盲预留必须指定有效等级（1、2 或 3）")

        if tier not in (1, 2, 3):
            raise ValueError("盲预留等级必须是 1、2 或 3")
        if not self._decks[tier]:
            raise ValueError(f"{tier} 级牌库已空，无法盲预留")

        card = self._decks[tier].pop()
        seat.reserved.append(ReservedEntry(card=card, blind=True))
        got_gold = False
        if self.bank["gold"] > 0:
            self.bank["gold"] -= 1
            seat.tokens["gold"] += 1
            got_gold = True

        self._stalled_turns = 0
        gold_note = "并获得 1 枚黄金" if got_gold else "（银行黄金已空）"
        seat.last_action = f"盲预留 {tier} 级牌库顶牌{gold_note}"

        # STRICT PRIVACY: NEVER leak card id, bonus, points, or cost!
        if seat.token_total > MAX_TOKENS:
            self.phase = "discard"
            excess = seat.token_total - MAX_TOKENS
            self.summary = (
                f"{seat.name} 从 {tier} 级牌库盲预留了 1 张卡{gold_note}，"
                f"需弃置 {excess} 枚宝石"
            )
            self._emit_fx(
                "splendor_reserve",
                seat_id=seat.seat_id,
                tier=tier,
                blind=True,
                got_gold=got_gold,
                must_discard=excess,
            )
            return self._record_event(
                {
                    "kind": "reserve_deck",
                    "seat_id": seat.seat_id,
                    "tier": tier,
                    "blind": True,
                    "got_gold": got_gold,
                    "must_discard": excess,
                    "text": self.summary,
                }
            )

        win_event = self._end_turn(seat)
        if win_event is not None:
            return win_event

        next_seat = self.current_seat
        self.summary = (
            f"{seat.name} 从 {tier} 级牌库盲预留了 1 张卡{gold_note}，"
            f"轮到 {next_seat.name}"
        )
        self._emit_fx(
            "splendor_reserve",
            seat_id=seat.seat_id,
            tier=tier,
            blind=True,
            got_gold=got_gold,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "reserve_deck",
                "seat_id": seat.seat_id,
                "tier": tier,
                "blind": True,
                "got_gold": got_gold,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Smart Value-Optimizing 0-Token AI
    # ------------------------------------------------------------------

    def _ai_noble_bonus_weight(self, seat: SplendorSeat, color: GemColor) -> float:
        score = 0.0
        for noble in self.nobles:
            req = noble.req.get(color, 0)
            if req <= 0 or seat.bonuses[color] >= req:
                continue
            rem_total = sum(
                max(0, r - seat.bonuses[c]) for c, r in noble.req.items()
            )
            if rem_total == 1:
                score += 48.0  # Buying this immediately triggers +3 Noble!
            elif rem_total <= 3:
                score += 11.0 / rem_total
            else:
                score += 3.5 / rem_total
        return score

    def _ai_card_deficit(self, seat: SplendorSeat, card: SplendorCard) -> dict[GemColor, int]:
        deficit: dict[GemColor, int] = {}
        for c in GEM_COLORS:
            need = max(0, card.cost.get(c, 0) - seat.bonuses[c] - seat.tokens[c])
            if need > 0:
                deficit[c] = need
        return deficit

    def _ai_goal_cards(self, seat: SplendorSeat) -> list[tuple[float, SplendorCard, bool]]:
        candidates: list[tuple[float, SplendorCard, bool]] = []
        for entry in seat.reserved:
            candidates.append((0.0, entry.card, True))
        for tier in (3, 2, 1):
            for card in self.tiers[tier]:
                candidates.append((0.0, card, False))

        scored: list[tuple[float, SplendorCard, bool]] = []
        late_game = seat.points >= self.target_points - 6 or self.final_round
        for _, card, is_res in candidates:
            deficit = self._ai_card_deficit(seat, card)
            raw_gap = max(0, sum(deficit.values()) - seat.tokens["gold"])
            noble_val = self._ai_noble_bonus_weight(seat, card.bonus)
            engine_val = 4.0 if late_game else 10.5
            pts_val = card.points * (22.0 if late_game else 16.0)
            res_bonus = 6.0 if is_res else 0.0
            win_bonus = (
                120.0
                if seat.points + card.points + (3 if noble_val >= 40.0 else 0)
                >= self.target_points
                else 0.0
            )
            # Prefer reachable cards
            value = (pts_val + noble_val + engine_val + res_bonus + win_bonus) / (
                1.0 + raw_gap * 0.72
            )
            scored.append((value, card, is_res))
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored

    def _ai_choose_discard(self, seat: SplendorSeat) -> dict[str, int]:
        excess = seat.token_total - MAX_TOKENS
        goals = self._ai_goal_cards(seat)[:2]
        needed: dict[TokenColor, int] = {c: 0 for c in ALL_COLORS}
        for _, card, _ in goals:
            for c in GEM_COLORS:
                req = max(0, card.cost.get(c, 0) - seat.bonuses[c])
                needed[c] = max(needed[c], req)

        discard: dict[TokenColor, int] = {c: 0 for c in ALL_COLORS}
        sim_tokens = dict(seat.tokens)
        for _ in range(excess):
            # Pick token with lowest utility (prefer surplus non-gold over needed, gold last)
            best_c: TokenColor | None = None
            best_score = -1e9
            for c in ALL_COLORS:
                if sim_tokens[c] <= 0:
                    continue
                if c == "gold":
                    score = -100.0
                else:
                    surplus = sim_tokens[c] - needed[c]
                    score = surplus * 10.0 + sim_tokens[c] * 0.5 + self._rng.random() * 0.1
                if score > best_score:
                    best_score = score
                    best_c = c
            assert best_c is not None
            sim_tokens[best_c] -= 1
            discard[best_c] += 1
        return {c: cnt for c, cnt in discard.items() if cnt > 0}

    def step_ai_turn(self) -> dict[str, Any] | None:
        """Execute ONE smart AI move if the active seat is AI, else return None."""
        if self.finished:
            return None
        seat = self.current_seat
        if not seat.is_ai:
            return None

        if self.phase == "discard":
            gems = self._ai_choose_discard(seat)
            return self.apply_seat_action(
                seat.seat_id, {"action": "discard_gems", "gems": gems}
            )

        # 1. Check affordable cards
        affordable: list[tuple[float, SplendorCard]] = []
        late_game = seat.points >= self.target_points - 6 or self.final_round
        for entry in seat.reserved:
            payment = self._compute_payment(seat, entry.card)
            if payment is not None:
                c = entry.card
                noble_val = self._ai_noble_bonus_weight(seat, c.bonus)
                win_now = (
                    500.0
                    if seat.points + c.points + (3 if noble_val >= 40.0 else 0)
                    >= self.target_points
                    else 0.0
                )
                score = (
                    win_now
                    + c.points * (24.0 if late_game else 18.0)
                    + noble_val
                    + (5.0 if late_game else 11.0)
                    + 5.0
                    - sum(payment.values()) * 1.1
                    - payment["gold"] * 1.2
                )
                affordable.append((score, c))

        for tier in (3, 2, 1):
            for c in self.tiers[tier]:
                payment = self._compute_payment(seat, c)
                if payment is not None:
                    noble_val = self._ai_noble_bonus_weight(seat, c.bonus)
                    win_now = (
                        500.0
                        if seat.points + c.points + (3 if noble_val >= 40.0 else 0)
                        >= self.target_points
                        else 0.0
                    )
                    score = (
                        win_now
                        + c.points * (24.0 if late_game else 18.0)
                        + noble_val
                        + (4.0 if late_game else 10.0)
                        - sum(payment.values()) * 1.1
                        - payment["gold"] * 1.2
                    )
                    affordable.append((score, c))

        if affordable:
            affordable.sort(key=lambda item: item[0], reverse=True)
            best_score, best_card = affordable[0]
            # Buy immediately if it gives points, noble, engine progress, or tokens high
            if best_score > 0.0 or seat.token_total >= 7 or best_card.points > 0:
                return self.apply_seat_action(
                    seat.seat_id, {"action": "buy", "card_id": best_card.id}
                )

        # 2. Identify goal cards and demand weights
        goals = self._ai_goal_cards(seat)
        demand: dict[GemColor, float] = {c: 0.0 for c in GEM_COLORS}
        for rank, (val, card, _) in enumerate(goals[:3]):
            weight = 1.0 if rank == 0 else (0.55 if rank == 1 else 0.25)
            deficit = self._ai_card_deficit(seat, card)
            for c, need in deficit.items():
                demand[c] += weight * need * max(1.0, val * 0.12)

        # Consider strategic reserve when a high-value table card is nearly reachable
        if (
            len(seat.reserved) < MAX_RESERVED
            and self.bank["gold"] > 0
            and seat.token_total <= 9
            and goals
        ):
            _, top_card, is_res = goals[0]
            top_gap = max(
                0, sum(self._ai_card_deficit(seat, top_card).values()) - seat.tokens["gold"]
            )
            if (
                not is_res
                and top_card.points >= 2
                and 1 <= top_gap <= 2
                and (top_gap == 1 or self._rng.random() < 0.35)
            ):
                return self.apply_seat_action(
                    seat.seat_id, {"action": "reserve", "card_id": top_card.id}
                )

        # 3. Choose best take_gems move
        avail_colors = [c for c in GEM_COLORS if self.bank[c] > 0]
        if avail_colors:
            best_take: dict[GemColor, int] | None = None
            best_take_score = -1e9

            # Option A: take 2 of same color (when bank >= 4)
            for c in avail_colors:
                if self.bank[c] >= 4:
                    cap_pen = max(0, seat.token_total + 2 - MAX_TOKENS) * 4.5
                    # Strong bonus when primary goal actually needs >= 2 of c
                    top_need = (
                        self._ai_card_deficit(seat, goals[0][1]).get(c, 0)
                        if goals
                        else 0
                    )
                    s = (
                        demand[c] * 1.45
                        + (5.5 if top_need >= 2 else -1.5)
                        - cap_pen
                        + self._rng.random() * 0.2
                    )
                    if s > best_take_score:
                        best_take_score = s
                        best_take = {c: 2}

            # Option B: take up to 3 distinct colors
            sorted_avail = sorted(
                avail_colors,
                key=lambda c: (demand[c], -seat.tokens[c], self._rng.random()),
                reverse=True,
            )
            max_k = min(3, len(sorted_avail))
            # Consider both full max_k and staying under 10 cap if close
            k_options = {max_k}
            room = MAX_TOKENS - seat.token_total
            if 1 <= room < max_k:
                k_options.add(room)
            for k in k_options:
                chosen = sorted_avail[:k]
                cap_pen = max(0, seat.token_total + k - MAX_TOKENS) * 4.5
                s = (
                    sum(demand[c] for c in chosen)
                    + k * 1.8
                    - cap_pen
                    + self._rng.random() * 0.2
                )
                if s > best_take_score:
                    best_take_score = s
                    best_take = {c: 1 for c in chosen}

            if best_take is not None:
                return self.apply_seat_action(
                    seat.seat_id, {"action": "take_gems", "gems": dict(best_take)}
                )

        # 4. Fallback: buy any affordable card, or reserve from table/deck
        if affordable:
            return self.apply_seat_action(
                seat.seat_id, {"action": "buy", "card_id": affordable[0][1].id}
            )
        if len(seat.reserved) < MAX_RESERVED:
            for tier in (1, 2, 3):
                if self.tiers[tier]:
                    return self.apply_seat_action(
                        seat.seat_id,
                        {"action": "reserve", "card_id": self.tiers[tier][0].id},
                    )
            for tier in (1, 2, 3):
                if self._decks[tier]:
                    return self.apply_seat_action(
                        seat.seat_id, {"action": "reserve_deck", "tier": tier}
                    )

        # Deadlock safeguard (all gems gone, 3 reserved, nothing affordable)
        self._stalled_turns += 1
        if self._stalled_turns >= len(self.seats):
            return self._finish_game("场上资源枯竭，提前按当前威望结算。")

        seat.last_action = "无可行操作，跳过回合"
        win_event = self._end_turn(seat)
        if win_event is not None:
            return win_event
        next_seat = self.current_seat
        self.summary = f"{seat.name} 无可行操作跳过回合，轮到 {next_seat.name}"
        return self._record_event(
            {
                "kind": "pass",
                "seat_id": seat.seat_id,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Zero-Leakage Snapshot
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot with strict blind-reserve isolation."""
        _ = viewer_is_player
        viewer_seat = self._resolve_viewer_seat(viewer_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        active_seat_id = self.current_seat_id

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "persona": seat.persona,
                    "is_current": (not self.finished and seat.seat_id == active_seat_id),
                    "last_action": seat.last_action,
                    "points": seat.points,
                    "tokens": dict(seat.tokens),
                    "bonuses": dict(seat.bonuses),
                    "reserved_count": len(seat.reserved),
                    "nobles": [n.as_dict() for n in seat.nobles],
                    "cards_count": len(seat.cards),
                }
            )

        if viewer_seat is not None:
            my_reserved = [entry.card.as_dict() for entry in viewer_seat.reserved]
            affordable_ids = self._affordable_card_ids_for(viewer_seat)
            can_act = (not self.finished) and (viewer_seat.seat_id == active_seat_id)
            must_discard = (
                max(0, viewer_seat.token_total - MAX_TOKENS)
                if (self.phase == "discard" and can_act)
                else 0
            )
        else:
            my_reserved = []
            affordable_ids = []
            can_act = False
            must_discard = 0

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "seq": self.seq,
            "finished": self.finished,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "summary": self.summary,
            "viewer_seat_id": viewer_seat_id,
            "current_seat_id": active_seat_id,
            "can_act": can_act,
            "seats": seats_view,
            "events": [dict(ev) for ev in self.events[-30:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "target_points": self.target_points,
            "final_round": self.final_round,
            "bank": dict(self.bank),
            "tiers": {
                "1": [c.as_dict() for c in self.tiers[1]],
                "2": [c.as_dict() for c in self.tiers[2]],
                "3": [c.as_dict() for c in self.tiers[3]],
            },
            "deck_counts": {
                "1": len(self._decks[1]),
                "2": len(self._decks[2]),
                "3": len(self._decks[3]),
            },
            "nobles": [n.as_dict() for n in self.nobles],
            "my_reserved": my_reserved,
            "affordable_card_ids": affordable_ids,
            "must_discard_count": must_discard,
        }
