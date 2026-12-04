from __future__ import annotations

import itertools
import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

PokerSuit = Literal["S", "H", "D", "C"]
PokerStreet = Literal["preflop", "flop", "turn", "river", "showdown"]
PokerPhase = Literal["preflop", "flop", "turn", "river", "showdown", "finished"]

POKER_SUITS: tuple[PokerSuit, ...] = ("S", "H", "D", "C")
SUIT_SYMBOLS: dict[PokerSuit, str] = {
    "S": "♠",
    "H": "♥",
    "D": "♦",
    "C": "♣",
}
RANK_LABELS: dict[int, str] = {
    2: "2",
    3: "3",
    4: "4",
    5: "5",
    6: "6",
    7: "7",
    8: "8",
    9: "9",
    10: "10",
    11: "J",
    12: "Q",
    13: "K",
    14: "A",
}

CATEGORY_NAMES_ZH: dict[int, str] = {
    9: "皇家同花顺",
    8: "同花顺",
    7: "四条",
    6: "葫芦",
    5: "同花",
    4: "顺子",
    3: "三条",
    2: "两对",
    1: "一对",
    0: "高牌",
}

MIN_PLAYERS = 2
MAX_PLAYERS = 8
MAX_EVENTS = 100


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class PokerCard:
    """One immutable card in a standard 52-card Texas Hold'em deck."""

    rank: int
    suit: PokerSuit

    def __post_init__(self) -> None:
        if self.rank not in RANK_LABELS or self.suit not in SUIT_SYMBOLS:
            raise ValueError("无效的德州扑克牌")

    @property
    def rank_label(self) -> str:
        return RANK_LABELS[self.rank]

    @property
    def suit_symbol(self) -> str:
        return SUIT_SYMBOLS[self.suit]

    @property
    def id(self) -> str:
        return f"{self.rank_label}{self.suit}"

    @property
    def label(self) -> str:
        return f"{self.suit_symbol}{self.rank_label}"

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "rank": self.rank,
            "rank_label": self.rank_label,
            "suit": self.suit,
            "suit_symbol": self.suit_symbol,
            "label": self.label,
        }


def build_poker_deck() -> list[PokerCard]:
    """Build a fresh 52-card standard poker deck."""
    return [
        PokerCard(rank=rank, suit=suit)
        for suit in POKER_SUITS
        for rank in range(2, 15)
    ]


# ------------------------------------------------------------------
# Exact 5-of-7 Hand Evaluator & Side-Pot Calculator
# ------------------------------------------------------------------


def evaluate_5cards(cards: Sequence[PokerCard]) -> tuple[tuple[int, ...], str]:
    """Evaluate exactly 5 cards -> (comparable rank_tuple, Chinese category name)."""
    if len(cards) != 5:
        raise ValueError("5 张牌评估器需要恰好 5 张牌")

    ranks = sorted((c.rank for c in cards), reverse=True)
    suits = [c.suit for c in cards]
    is_flush = len(set(suits)) == 1

    unique_ranks = sorted(set(ranks), reverse=True)
    is_straight = False
    straight_high = 0
    if len(unique_ranks) == 5:
        if unique_ranks[0] - unique_ranks[4] == 4:
            is_straight = True
            straight_high = unique_ranks[0]
        elif unique_ranks == [14, 5, 4, 3, 2]:
            # A-2-3-4-5 wheel straight (5-high)
            is_straight = True
            straight_high = 5

    if is_flush and is_straight:
        if straight_high == 14:
            return (9, 14), CATEGORY_NAMES_ZH[9]
        return (8, straight_high), CATEGORY_NAMES_ZH[8]

    counts = Counter(ranks)
    # Sort groups by (frequency desc, rank desc)
    groups = sorted(counts.items(), key=lambda item: (item[1], item[0]), reverse=True)
    pattern = tuple(cnt for _, cnt in groups)

    if pattern == (4, 1):
        return (7, groups[0][0], groups[1][0]), CATEGORY_NAMES_ZH[7]
    if pattern == (3, 2):
        return (6, groups[0][0], groups[1][0]), CATEGORY_NAMES_ZH[6]
    if is_flush:
        return (5, *ranks), CATEGORY_NAMES_ZH[5]
    if is_straight:
        return (4, straight_high), CATEGORY_NAMES_ZH[4]
    if pattern == (3, 1, 1):
        return (3, groups[0][0], groups[1][0], groups[2][0]), CATEGORY_NAMES_ZH[3]
    if pattern == (2, 2, 1):
        return (2, groups[0][0], groups[1][0], groups[2][0]), CATEGORY_NAMES_ZH[2]
    if pattern == (2, 1, 1, 1):
        return (
            1,
            groups[0][0],
            groups[1][0],
            groups[2][0],
            groups[3][0],
        ), CATEGORY_NAMES_ZH[1]
    return (0, *ranks), CATEGORY_NAMES_ZH[0]


def _order_best_5(cards: Sequence[PokerCard], rank_tuple: tuple[int, ...]) -> list[PokerCard]:
    """Order the winning 5 cards cleanly for display (groups first, wheel 5-4-3-2-A)."""
    category = rank_tuple[0]
    if category in {4, 8} and rank_tuple[1] == 5:
        wheel_order = {5: 0, 4: 1, 3: 2, 2: 3, 14: 4}
        return sorted(cards, key=lambda c: wheel_order.get(c.rank, 9))
    counts = Counter(c.rank for c in cards)
    return sorted(cards, key=lambda c: (counts[c.rank], c.rank), reverse=True)


def evaluate_best_hand(
    cards: Sequence[PokerCard],
) -> tuple[tuple[int, ...], str, list[PokerCard]]:
    """Find the exact strongest 5-card hand from 5–7 cards."""
    if len(cards) < 5:
        raise ValueError("评估最佳牌型至少需要 5 张牌")
    best_tuple: tuple[int, ...] | None = None
    best_name = ""
    best_combo: tuple[PokerCard, ...] = ()

    for combo in itertools.combinations(cards, 5):
        rank_tuple, name = evaluate_5cards(combo)
        if best_tuple is None or rank_tuple > best_tuple:
            best_tuple = rank_tuple
            best_name = name
            best_combo = combo

    assert best_tuple is not None
    return best_tuple, best_name, _order_best_5(best_combo, best_tuple)


def calculate_pots(
    contributions: dict[str, int],
    folded_ids: set[str],
) -> list[dict[str, Any]]:
    """Compute exact main pot and side pots with ironclad chip conservation.

    Each returned pot dict contains:
      - ``amount``: total chips in this pot slice
      - ``eligible_seat_ids``: sorted list of non-folded seats eligible to win it
    """
    positive = {sid: int(amt) for sid, amt in contributions.items() if amt > 0}
    if not positive:
        return []

    levels = sorted(set(positive.values()))
    raw_pots: list[dict[str, Any]] = []
    prev_level = 0
    non_folded_all = sorted(sid for sid in positive if sid not in folded_ids)

    for level in levels:
        delta = level - prev_level
        if delta <= 0:
            continue
        contributors_at_level = [sid for sid, amt in positive.items() if amt >= level]
        slice_amount = delta * len(contributors_at_level)
        eligible = sorted(
            sid for sid in contributors_at_level if sid not in folded_ids
        )
        if not eligible:
            # Dead money above all live stacks folds back into previous pot or live contenders
            if raw_pots:
                raw_pots[-1]["amount"] += slice_amount
            else:
                raw_pots.append(
                    {"amount": slice_amount, "eligible_seat_ids": list(non_folded_all)}
                )
        elif raw_pots and raw_pots[-1]["eligible_seat_ids"] == eligible:
            raw_pots[-1]["amount"] += slice_amount
        else:
            raw_pots.append({"amount": slice_amount, "eligible_seat_ids": eligible})
        prev_level = level

    return raw_pots


# ------------------------------------------------------------------
# AI Hand Strength Evaluators (0-Token)
# ------------------------------------------------------------------


def _chen_preflop_strength(c1: PokerCard, c2: PokerCard) -> float:
    """Normalized Chen preflop strength score in [0.0, 1.0]."""
    hi, lo = (c1, c2) if c1.rank >= c2.rank else (c2, c1)
    base_map = {14: 10.0, 13: 8.0, 12: 7.0, 11: 6.0}
    score = base_map.get(hi.rank, hi.rank / 2.0)

    if hi.rank == lo.rank:
        score = max(5.0, score * 2.0)
        if hi.rank == 5:
            score += 0.5
    else:
        if hi.suit == lo.suit:
            score += 2.0
        gap = hi.rank - lo.rank - 1
        if gap == 1:
            score -= 1.0
        elif gap == 2:
            score -= 2.0
        elif gap == 3:
            score -= 4.0
        elif gap >= 4:
            score -= 5.0
        if gap <= 1 and hi.rank < 12:
            score += 1.0

    # Typical range roughly [-1.0, 20.0] -> clamp into [0.05, 0.98]
    normalized = (score + 1.5) / 21.5
    return max(0.05, min(0.98, normalized))


def _postflop_strength(
    hole: list[PokerCard], community: list[PokerCard]
) -> float:
    """Estimate postflop made-hand + flush/straight draw equity in [0.05, 0.99]."""
    all_cards = list(hole) + list(community)
    rank_tuple, _, _ = evaluate_best_hand(all_cards)
    cat = rank_tuple[0]

    if cat == 0:
        base = 0.16 + (rank_tuple[1] / 14.0) * 0.14
    elif cat == 1:
        pair_rank = rank_tuple[1]
        board_max = max(c.rank for c in community)
        # Top pair / overpair stronger than bottom/board pair
        bonus = 0.08 if pair_rank >= board_max else 0.0
        base = 0.40 + (pair_rank / 14.0) * 0.16 + bonus
    elif cat == 2:
        base = 0.68 + (rank_tuple[1] / 14.0) * 0.08
    elif cat == 3:
        base = 0.78 + (rank_tuple[1] / 14.0) * 0.06
    elif cat == 4:
        base = 0.85
    elif cat == 5:
        base = 0.89
    elif cat == 6:
        base = 0.94
    else:
        base = 0.98

    # Draw equity on flop (3 board cards) and turn (4 board cards)
    if len(community) in {3, 4} and cat < 4:
        suit_counts = Counter(c.suit for c in all_cards)
        hole_suits = {c.suit for c in hole}
        has_flush_draw = any(
            cnt == 4 and suit in hole_suits for suit, cnt in suit_counts.items()
        )
        if has_flush_draw:
            base += 0.14 if len(community) == 3 else 0.08

        uniq = sorted({c.rank for c in all_cards})
        if 14 in uniq:
            uniq = [1] + uniq
        has_oesd = False
        for i in range(len(uniq) - 3):
            if uniq[i + 3] - uniq[i] == 3:
                has_oesd = True
                break
        if has_oesd:
            base += 0.11 if len(community) == 3 else 0.06

    return max(0.05, min(0.99, base))


# ------------------------------------------------------------------
# Seat & Game Engine
# ------------------------------------------------------------------


@dataclass(slots=True)
class HoldemSeat:
    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    chips: int = 1000
    bet: int = 0
    total_bet: int = 0
    folded: bool = False
    all_in: bool = False
    busted: bool = False
    last_action: str = ""
    hole_cards: list[PokerCard] = field(default_factory=list)


def _parse_seats(
    players: list[dict[str, Any]], starting_chips: int
) -> list[HoldemSeat]:
    if not isinstance(players, list) or not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星曜德州扑克需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[HoldemSeat] = []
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
            HoldemSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
                chips=starting_chips,
            )
        )
    return seats


class TexasHoldemGame:
    """Server-authoritative 2–8 player 《星曜德州扑克》 tournament engine.

    Invariants:
    - Exact chip conservation: ``sum(s.chips for s in seats) + pot == total_chips``.
    - Zero leakage: opponents' hole cards are NEVER exposed before a true river showdown;
      folded players' hole cards remain hidden even at showdown and match end.
    - Spectators (``viewer_number=None``) receive ``my_cards=[]`` and disabled ``legal_actions``.
    """

    def __init__(
        self,
        players: list[dict[str, Any]],
        *,
        starting_chips: int = 1000,
        small_blind: int = 10,
        big_blind: int = 20,
        max_hands: int = 8,
        seed: int | None = None,
    ) -> None:
        if not _is_strict_int(starting_chips) or starting_chips < 40:
            raise ValueError("初始筹码必须是不小于 40 的整数")
        if not _is_strict_int(small_blind) or small_blind < 1:
            raise ValueError("小盲注必须是正整数")
        if not _is_strict_int(big_blind) or big_blind < small_blind:
            raise ValueError("大盲注必须大于等于小盲注")
        if not _is_strict_int(max_hands) or not (1 <= max_hands <= 50):
            raise ValueError("最大手牌局数必须在 1 到 50 之间")

        self.starting_chips: int = int(starting_chips)
        self.small_blind: int = int(small_blind)
        self.big_blind: int = int(big_blind)
        self.max_hands: int = int(max_hands)
        self._rng: random.Random = random.Random(seed)

        self.seats: list[HoldemSeat] = _parse_seats(players, self.starting_chips)
        self._seat_map: dict[str, HoldemSeat] = {s.seat_id: s for s in self.seats}
        self._seat_index_map: dict[str, int] = {
            s.seat_id: idx for idx, s in enumerate(self.seats)
        }
        self.total_chips: int = self.starting_chips * len(self.seats)

        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""
        self._winner_seat_ids: list[str] = []
        self.hand_number: int = 0
        self.round: int = 1
        self.seq: int = 0
        self.street: PokerStreet = "preflop"
        self.phase: PokerPhase = "preflop"

        self.deck: list[PokerCard] = []
        self.community_cards: list[PokerCard] = []
        self.pot: int = 0
        self.current_bet: int = 0
        self.last_raise_size: int = self.big_blind

        self.dealer_index: int = -1
        self.sb_index: int = 0
        self.bb_index: int = 1
        self.current_index: int = -1
        self._acted_this_street: set[str] = set()

        self.showdown_info: dict[str, Any] | None = None
        self._last_showdown_by_fold: bool = False

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0
        self.summary: str = ""

        # Deal Hand 1 immediately
        self._start_new_hand()

    # ------------------------------------------------------------------
    # Properties & Shared Contract Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat_id(self) -> str:
        if (
            self.finished
            or self.phase in {"showdown", "finished"}
            or not (0 <= self.current_index < len(self.seats))
        ):
            return ""
        return self.seats[self.current_index].seat_id

    @property
    def current_seat(self) -> HoldemSeat | None:
        sid = self.current_seat_id
        return self._seat_map.get(sid) if sid else None

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished:
            return []
        nums: list[int] = []
        for sid in self._winner_seat_ids:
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

    def _get_seat(self, seat_id: str) -> HoldemSeat:
        seat = self._seat_map.get(seat_id)
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(self, viewer_number: int | None) -> HoldemSeat | None:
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

    def _active_seat_indices(self) -> list[int]:
        return [idx for idx, seat in enumerate(self.seats) if not seat.busted]

    def _next_matching_index(
        self, start_index: int, predicate: Any
    ) -> int:
        n = len(self.seats)
        for offset in range(1, n + 1):
            idx = (start_index + offset) % n
            if predicate(self.seats[idx]):
                return idx
        return -1

    def _post_chips(self, seat: HoldemSeat, amount: int) -> int:
        paid = min(seat.chips, max(0, amount))
        seat.chips -= paid
        seat.bet += paid
        seat.total_bet += paid
        self.pot += paid
        if seat.chips == 0:
            seat.all_in = True
        return paid

    def _contender_seats(self) -> list[HoldemSeat]:
        return [s for s in self.seats if not s.busted and not s.folded]

    def _actionable_seats(self) -> list[HoldemSeat]:
        return [
            s
            for s in self.seats
            if not s.busted and not s.folded and not s.all_in and s.chips > 0
        ]

    def _min_raise_to_for(self, seat: HoldemSeat) -> int:
        max_to = seat.bet + seat.chips
        if max_to <= self.current_bet:
            return 0
        return min(max_to, self.current_bet + self.last_raise_size)

    def _legal_actions_for(self, seat: HoldemSeat | None) -> dict[str, Any]:
        if seat is None or self.finished:
            return {
                "can_fold": False,
                "can_check": False,
                "can_call": False,
                "call_amount": 0,
                "can_raise": False,
                "min_raise_to": 0,
                "max_raise_to": 0,
                "can_all_in": False,
                "can_next_hand": False,
            }
        if self.phase == "showdown":
            return {
                "can_fold": False,
                "can_check": False,
                "can_call": False,
                "call_amount": 0,
                "can_raise": False,
                "min_raise_to": 0,
                "max_raise_to": 0,
                "can_all_in": False,
                "can_next_hand": True,
            }
        if seat.seat_id != self.current_seat_id:
            return {
                "can_fold": False,
                "can_check": False,
                "can_call": False,
                "call_amount": 0,
                "can_raise": False,
                "min_raise_to": 0,
                "max_raise_to": 0,
                "can_all_in": False,
                "can_next_hand": False,
            }

        to_call = max(0, self.current_bet - seat.bet)
        can_check = to_call == 0
        can_call = to_call > 0 and seat.chips > 0
        call_amount = min(to_call, seat.chips) if can_call else 0
        max_raise_to = seat.bet + seat.chips
        can_raise = max_raise_to > self.current_bet and seat.chips > 0
        min_raise_to = self._min_raise_to_for(seat) if can_raise else 0
        return {
            "can_fold": True,
            "can_check": can_check,
            "can_call": can_call,
            "call_amount": call_amount,
            "can_raise": can_raise,
            "min_raise_to": min_raise_to,
            "max_raise_to": max_raise_to if can_raise else 0,
            "can_all_in": seat.chips > 0,
            "can_next_hand": False,
        }

    # ------------------------------------------------------------------
    # Hand Lifecycle
    # ------------------------------------------------------------------

    def _start_new_hand(self) -> None:
        for seat in self.seats:
            seat.busted = seat.chips <= 0
            seat.bet = 0
            seat.total_bet = 0
            seat.folded = seat.busted
            seat.all_in = False
            seat.last_action = "已出局" if seat.busted else ""
            seat.hole_cards = []

        active = self._active_seat_indices()
        if len(active) <= 1:
            self._finalize_match()
            return

        self.hand_number += 1
        self.round = self.hand_number
        self.street = "preflop"
        self.phase = "preflop"
        self.pot = 0
        self.current_bet = 0
        self.last_raise_size = self.big_blind
        self.community_cards = []
        self.showdown_info = None
        self._last_showdown_by_fold = False
        self._acted_this_street = set()

        # Rotate dealer button clockwise among active seats
        if self.dealer_index < 0:
            self.dealer_index = active[0]
        else:
            self.dealer_index = self._next_matching_index(
                self.dealer_index, lambda s: not s.busted
            )

        # Authentic blind positions (Heads-Up vs 3+ players)
        if len(active) == 2:
            # Heads-up: Dealer is Small Blind, other player is Big Blind
            self.sb_index = self.dealer_index
            self.bb_index = self._next_matching_index(
                self.dealer_index, lambda s: not s.busted
            )
        else:
            self.sb_index = self._next_matching_index(
                self.dealer_index, lambda s: not s.busted
            )
            self.bb_index = self._next_matching_index(
                self.sb_index, lambda s: not s.busted
            )

        # Fresh shuffled 52-card deck and deal 2 hole cards per active seat
        self.deck = build_poker_deck()
        self._rng.shuffle(self.deck)
        for _ in range(2):
            for idx in active:
                self.seats[idx].hole_cards.append(self.deck.pop())

        # Post Small Blind and Big Blind
        sb_seat = self.seats[self.sb_index]
        bb_seat = self.seats[self.bb_index]
        sb_paid = self._post_chips(sb_seat, self.small_blind)
        bb_paid = self._post_chips(bb_seat, self.big_blind)
        sb_seat.last_action = (
            f"小盲 ALL-IN ({sb_paid})" if sb_seat.all_in else f"小盲 {sb_paid}"
        )
        bb_seat.last_action = (
            f"大盲 ALL-IN ({bb_paid})" if bb_seat.all_in else f"大盲 {bb_paid}"
        )

        self.current_bet = max(sb_seat.bet, bb_seat.bet)
        self.last_raise_size = self.big_blind

        # Preflop first-to-act: Heads-up -> SB (Dealer); 3+ -> UTG (left of BB)
        if len(active) == 2:
            first_idx = self.sb_index
        else:
            first_idx = self._next_matching_index(
                self.bb_index, lambda s: not s.busted
            )

        # Pick first actually actionable seat starting from first_idx
        self.current_index = self._find_first_actionable_from(first_idx)

        self._emit_fx(
            "holdem_deal",
            hand_number=self.hand_number,
            dealer_seat_id=self.seats[self.dealer_index].seat_id,
            sb_seat_id=sb_seat.seat_id,
            bb_seat_id=bb_seat.seat_id,
            pot=self.pot,
        )
        self.summary = (
            f"第 {self.hand_number}/{self.max_hands} 手开局 · "
            f"{sb_seat.name} 小盲 {sb_paid}，{bb_seat.name} 大盲 {bb_paid}"
        )
        self._record_event(
            {
                "kind": "hand_start",
                "hand_number": self.hand_number,
                "dealer_seat_id": self.seats[self.dealer_index].seat_id,
                "sb_seat_id": sb_seat.seat_id,
                "bb_seat_id": bb_seat.seat_id,
                "pot": self.pot,
                "text": self.summary,
            }
        )

        # Edge case: blinds forced everyone (or all but 1 with matched bet) all-in
        if self._is_street_complete():
            self._advance_street_or_runout()
        elif self.current_seat is not None:
            self.summary = (
                f"第 {self.hand_number}/{self.max_hands} 手 · 翻牌前，"
                f"轮到 {self.current_seat.name} 行动（底池 {self.pot}）"
            )

    def _find_first_actionable_from(self, start_idx: int) -> int:
        n = len(self.seats)
        for offset in range(n):
            idx = (start_idx + offset) % n
            seat = self.seats[idx]
            if not seat.busted and not seat.folded and not seat.all_in and seat.chips > 0:
                return idx
        return -1

    def _is_street_complete(self) -> bool:
        contenders = self._contender_seats()
        if len(contenders) <= 1:
            return True
        actionable = self._actionable_seats()
        if not actionable:
            return True
        # Special case: if only 1 player has chips left AND they already matched current_bet
        # (even before acting, e.g. short blind all-in), no further betting is possible!
        if len(actionable) == 1 and actionable[0].bet >= self.current_bet:
            return True
        return all(
            s.seat_id in self._acted_this_street and s.bet == self.current_bet
            for s in actionable
        )

    def _advance_turn_after_action(self) -> None:
        contenders = self._contender_seats()
        if len(contenders) == 1:
            self._resolve_showdown(by_fold=True)
            return

        if self._is_street_complete():
            self._advance_street_or_runout()
            return

        # Move to next actionable seat clockwise
        next_idx = self._next_matching_index(
            self.current_index,
            lambda s: (
                not s.busted
                and not s.folded
                and not s.all_in
                and s.chips > 0
                and (s.seat_id not in self._acted_this_street or s.bet < self.current_bet)
            ),
        )
        if next_idx < 0:
            self._advance_street_or_runout()
            return
        self.current_index = next_idx
        nxt = self.seats[next_idx]
        street_zh = self._street_label_zh(self.street)
        self.summary = (
            f"第 {self.hand_number}/{self.max_hands} 手 · {street_zh}，"
            f"轮到 {nxt.name} 行动（底池 {self.pot}，当前注 {self.current_bet}）"
        )

    @staticmethod
    def _street_label_zh(street: str) -> str:
        return {
            "preflop": "翻牌前",
            "flop": "翻牌圈",
            "turn": "转牌圈",
            "river": "河牌圈",
            "showdown": "摊牌结算",
        }.get(street, street)

    def _deal_next_street(self) -> None:
        if self.street == "preflop":
            # Burn 1 card, deal 3 flop cards
            if self.deck:
                self.deck.pop()
            for _ in range(3):
                self.community_cards.append(self.deck.pop())
            self.street = "flop"
            self.phase = "flop"
        elif self.street == "flop":
            if self.deck:
                self.deck.pop()
            self.community_cards.append(self.deck.pop())
            self.street = "turn"
            self.phase = "turn"
        elif self.street == "turn":
            if self.deck:
                self.deck.pop()
            self.community_cards.append(self.deck.pop())
            self.street = "river"
            self.phase = "river"

        for seat in self.seats:
            seat.bet = 0
            if not seat.busted and not seat.folded and not seat.all_in:
                seat.last_action = ""
        self.current_bet = 0
        self.last_raise_size = self.big_blind
        self._acted_this_street = set()

        board_text = " ".join(c.label for c in self.community_cards)
        street_zh = self._street_label_zh(self.street)
        self._emit_fx(
            "holdem_street",
            street=self.street,
            community_cards=[c.as_dict() for c in self.community_cards],
            pot=self.pot,
        )
        self._record_event(
            {
                "kind": "street",
                "street": self.street,
                "community_cards": [c.as_dict() for c in self.community_cards],
                "pot": self.pot,
                "text": f"进入{street_zh}，公共牌：{board_text}",
            }
        )

    def _advance_street_or_runout(self) -> None:
        # If <= 1 actionable seat remains among >= 2 contenders -> auto-runout straight to showdown!
        while True:
            if self.street == "river":
                self._resolve_showdown(by_fold=False)
                return

            self._deal_next_street()
            actionable = self._actionable_seats()
            if len(actionable) <= 1:
                # All-in runout: keep dealing until river -> showdown
                continue

            # Postflop first to act:
            # Heads-up: Big Blind (non-dealer) acts first!
            # 3+: First actionable seat clockwise after Dealer!
            # Notice both are literally `_next_matching_index(self.dealer_index, actionable)`!
            first_idx = self._next_matching_index(
                self.dealer_index,
                lambda s: not s.busted and not s.folded and not s.all_in and s.chips > 0,
            )
            self.current_index = first_idx
            nxt = self.seats[first_idx]
            street_zh = self._street_label_zh(self.street)
            self.summary = (
                f"第 {self.hand_number}/{self.max_hands} 手 · {street_zh}，"
                f"轮到 {nxt.name} 行动（底池 {self.pot}）"
            )
            return

    def _resolve_showdown(self, *, by_fold: bool) -> None:
        self.street = "showdown"
        self.current_index = -1
        self._last_showdown_by_fold = by_fold

        for seat in self.seats:
            seat.bet = 0

        contenders = self._contender_seats()
        payout_totals: dict[str, int] = {}
        pots_report: list[dict[str, Any]] = []
        hands_report: dict[str, dict[str, Any]] = {}
        winning_card_ids: list[str] = []

        if by_fold:
            winner_seat = contenders[0]
            won_amount = self.pot
            winner_seat.chips += won_amount
            self.pot = 0
            payout_totals[winner_seat.seat_id] = won_amount
            pots_report.append(
                {
                    "amount": won_amount,
                    "eligible_seat_ids": [winner_seat.seat_id],
                    "winner_seat_ids": [winner_seat.seat_id],
                    "payouts": {winner_seat.seat_id: won_amount},
                }
            )
            winners_list = [
                {
                    "seat_id": winner_seat.seat_id,
                    "name": winner_seat.name,
                    "payout": won_amount,
                    "hand_name": "对手弃牌胜出",
                    "best_card_ids": [],
                }
            ]
            headline = f"{winner_seat.name} 凭对手全员弃牌赢下底池 +{won_amount}！"
        else:
            # Ensure 5 community cards exist
            while len(self.community_cards) < 5 and self.deck:
                self.community_cards.append(self.deck.pop())

            # Evaluate every non-folded contender's best 5-card hand
            eval_map: dict[str, tuple[tuple[int, ...], str, list[PokerCard]]] = {}
            for seat in contenders:
                rank_tuple, cat_name, best5 = evaluate_best_hand(
                    seat.hole_cards + self.community_cards
                )
                eval_map[seat.seat_id] = (rank_tuple, cat_name, best5)
                hands_report[seat.seat_id] = {
                    "category": cat_name,
                    "rank_tuple": list(rank_tuple),
                    "best_card_ids": [c.id for c in best5],
                    "hole_cards": [c.as_dict() for c in seat.hole_cards],
                }

            contributions = {
                s.seat_id: s.total_bet for s in self.seats if s.total_bet > 0
            }
            folded_ids = {s.seat_id for s in self.seats if s.folded}
            pots = calculate_pots(contributions, folded_ids)

            # Clockwise priority from left of dealer for odd chips
            n = len(self.seats)
            odd_chip_order = {
                self.seats[(self.dealer_index + 1 + offset) % n].seat_id: offset
                for offset in range(n)
            }

            for pot_slice in pots:
                amt = pot_slice["amount"]
                eligible = [
                    sid for sid in pot_slice["eligible_seat_ids"] if sid in eval_map
                ]
                if not eligible:
                    eligible = [s.seat_id for s in contenders]
                best_rank = max(eval_map[sid][0] for sid in eligible)
                pot_winners = sorted(
                    (sid for sid in eligible if eval_map[sid][0] == best_rank),
                    key=lambda sid: odd_chip_order.get(sid, 99),
                )
                share = amt // len(pot_winners)
                rem = amt % len(pot_winners)
                slice_payouts: dict[str, int] = {}
                for idx, sid in enumerate(pot_winners):
                    gain = share + (1 if idx < rem else 0)
                    slice_payouts[sid] = gain
                    payout_totals[sid] = payout_totals.get(sid, 0) + gain
                    self._seat_map[sid].chips += gain
                pots_report.append(
                    {
                        "amount": amt,
                        "eligible_seat_ids": eligible,
                        "winner_seat_ids": pot_winners,
                        "payouts": slice_payouts,
                    }
                )

            self.pot = 0
            seen_cards: set[str] = set()
            winners_list = []
            for sid, payout in sorted(
                payout_totals.items(), key=lambda kv: kv[1], reverse=True
            ):
                seat = self._seat_map[sid]
                _, cat_name, best5 = eval_map[sid]
                cids = [c.id for c in best5]
                for cid in cids:
                    if cid not in seen_cards:
                        seen_cards.add(cid)
                        winning_card_ids.append(cid)
                winners_list.append(
                    {
                        "seat_id": sid,
                        "name": seat.name,
                        "payout": payout,
                        "hand_name": cat_name,
                        "best_card_ids": cids,
                    }
                )

            parts = [
                f"{w['name']}（{w['hand_name']} +{w['payout']}）"
                for w in winners_list
            ]
            headline = f"第 {self.hand_number} 手摊牌：{'、'.join(parts)}！"

        # Update busted flags after payouts
        for seat in self.seats:
            if seat.chips <= 0:
                seat.busted = True

        self.showdown_info = {
            "hand_number": self.hand_number,
            "by_fold": by_fold,
            "pots": pots_report,
            "hands": hands_report,
            "winners": winners_list,
            "winning_card_ids": winning_card_ids,
        }

        self._emit_fx(
            "holdem_showdown",
            hand_number=self.hand_number,
            by_fold=by_fold,
            winners=winners_list,
            winning_card_ids=winning_card_ids,
        )
        self._record_event(
            {
                "kind": "showdown",
                "hand_number": self.hand_number,
                "by_fold": by_fold,
                "winners": winners_list,
                "text": headline,
            }
        )

        # Check tournament completion (last survivor or final hand)
        survivors = [s for s in self.seats if s.chips > 0]
        if len(survivors) <= 1 or self.hand_number >= self.max_hands:
            self._finalize_match(prefix=headline)
        else:
            self.phase = "showdown"
            self.summary = f"{headline} 点击下一手继续对决"

    def _finalize_match(self, *, prefix: str = "") -> None:
        self.finished = True
        self.phase = "finished"
        self.street = "showdown"
        self.current_index = -1

        max_chips = max(s.chips for s in self.seats)
        leaders = [s for s in self.seats if s.chips == max_chips]
        self._winner_seat_ids = [s.seat_id for s in leaders]

        if len(leaders) == 1:
            champ = leaders[0]
            self.winner = champ.seat_id
            self.winner_label = f"{champ.name} 以 {champ.chips} 筹码加冕牌桌冠军！"
        else:
            self.winner = ",".join(s.seat_id for s in leaders)
            names = " / ".join(s.name for s in leaders)
            self.winner_label = f"{names} 并列筹码冠军（{max_chips}）！"

        self.summary = (
            f"{prefix} {self.winner_label}".strip() if prefix else self.winner_label
        )
        self._emit_fx(
            "holdem_win",
            winner=self.winner,
            winner_seat_ids=list(self._winner_seat_ids),
            winner_label=self.winner_label,
            max_chips=max_chips,
        )
        self._record_event(
            {
                "kind": "match_finish",
                "winner": self.winner,
                "winner_seat_ids": list(self._winner_seat_ids),
                "max_chips": max_chips,
                "text": self.winner_label,
            }
        )

    # ------------------------------------------------------------------
    # Player Actions
    # ------------------------------------------------------------------

    def _require_active_turn(self, seat_id: str) -> HoldemSeat:
        if self.finished:
            raise ValueError("本场德州扑克锦标赛已经结束")
        if self.phase == "showdown":
            raise ValueError("当前处于摊牌结算阶段，请点击下一手继续")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你行动")
        return seat

    def fold(self, seat_id: str) -> dict[str, Any]:
        """Fold the current hand."""
        seat = self._require_active_turn(seat_id)
        seat.folded = True
        seat.last_action = "弃牌"
        self._acted_this_street.add(seat.seat_id)
        self._emit_fx("holdem_fold", seat_id=seat.seat_id, name=seat.name)
        event = self._record_event(
            {
                "kind": "action",
                "action": "fold",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "pot": self.pot,
                "text": f"{seat.name} 选择弃牌",
            }
        )
        self._advance_turn_after_action()
        return event

    def check(self, seat_id: str) -> dict[str, Any]:
        """Check when no bet needs to be called."""
        seat = self._require_active_turn(seat_id)
        if seat.bet < self.current_bet:
            raise ValueError(
                f"当前需要跟注 {self.current_bet - seat.bet}，不能直接过牌"
            )
        seat.last_action = "过牌"
        self._acted_this_street.add(seat.seat_id)
        self._emit_fx("holdem_check", seat_id=seat.seat_id, name=seat.name)
        event = self._record_event(
            {
                "kind": "action",
                "action": "check",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "pot": self.pot,
                "text": f"{seat.name} 过牌",
            }
        )
        self._advance_turn_after_action()
        return event

    def call(self, seat_id: str) -> dict[str, Any]:
        """Match the current street bet (or go all-in if short-stacked)."""
        seat = self._require_active_turn(seat_id)
        to_call = self.current_bet - seat.bet
        if to_call <= 0:
            raise ValueError("当前无需跟注，请选择过牌或加注")
        if seat.chips <= 0:
            raise ValueError("筹码不足，无法跟注")

        paid = self._post_chips(seat, to_call)
        self._acted_this_street.add(seat.seat_id)
        if seat.all_in:
            seat.last_action = f"全下跟注 {paid}"
            fx_kind = "holdem_all_in"
            text = f"{seat.name} 全下跟注 {paid}（底池 {self.pot}）"
        else:
            seat.last_action = f"跟注 {paid}"
            fx_kind = "holdem_call"
            text = f"{seat.name} 跟注 {paid}（底池 {self.pot}）"
        self._emit_fx(
            fx_kind,
            seat_id=seat.seat_id,
            name=seat.name,
            amount=paid,
            bet=seat.bet,
            pot=self.pot,
        )
        event = self._record_event(
            {
                "kind": "action",
                "action": "all_in" if seat.all_in else "call",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "amount": paid,
                "bet": seat.bet,
                "pot": self.pot,
                "text": text,
            }
        )
        self._advance_turn_after_action()
        return event

    def raise_bet(self, seat_id: str, amount: int) -> dict[str, Any]:
        """Bet or raise to a total street bet of ``amount``."""
        seat = self._require_active_turn(seat_id)
        if not _is_strict_int(amount):
            raise ValueError("加注目标金额必须是整数")
        target_bet = int(amount)
        max_raise_to = seat.bet + seat.chips
        if max_raise_to <= self.current_bet or seat.chips <= 0:
            raise ValueError("当前筹码不足以加注，请选择跟注或全下")
        min_raise_to = self._min_raise_to_for(seat)
        if target_bet < min_raise_to:
            raise ValueError(f"加注总额不能低于 {min_raise_to}")
        if target_bet > max_raise_to:
            raise ValueError(f"加注总额不能超过你的全部筹码上限 {max_raise_to}")

        prev_current_bet = self.current_bet
        delta = target_bet - seat.bet
        paid = self._post_chips(seat, delta)
        raise_inc = seat.bet - prev_current_bet
        self.current_bet = seat.bet
        self.last_raise_size = max(raise_inc, self.last_raise_size)
        self._acted_this_street = {seat.seat_id}

        verb = "下注" if prev_current_bet == 0 else "加注至"
        if seat.all_in:
            seat.last_action = f"ALL-IN {seat.bet}"
            fx_kind = "holdem_all_in"
            text = f"{seat.name} 全下推至 {seat.bet}（底池 {self.pot}）！"
        else:
            seat.last_action = f"{verb} {seat.bet}"
            fx_kind = "holdem_raise"
            text = f"{seat.name} {verb} {seat.bet}（底池 {self.pot}）"

        self._emit_fx(
            fx_kind,
            seat_id=seat.seat_id,
            name=seat.name,
            amount=paid,
            bet=seat.bet,
            pot=self.pot,
        )
        event = self._record_event(
            {
                "kind": "action",
                "action": "all_in" if seat.all_in else "raise",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "amount": paid,
                "bet": seat.bet,
                "pot": self.pot,
                "text": text,
            }
        )
        self._advance_turn_after_action()
        return event

    # Alias for callers expecting raise_to
    raise_to = raise_bet

    def all_in(self, seat_id: str) -> dict[str, Any]:
        """Push all remaining chips into the pot."""
        seat = self._require_active_turn(seat_id)
        if seat.chips <= 0:
            raise ValueError("你已没有剩余筹码")
        target_bet = seat.bet + seat.chips
        if target_bet <= self.current_bet:
            return self.call(seat_id)
        return self.raise_bet(seat_id, target_bet)

    def act(
        self, seat_id: str, action: str, amount: int = 0
    ) -> dict[str, Any]:
        """Unified action dispatcher: fold / check / call / raise / all_in."""
        act_name = str(action or "").strip().lower()
        if act_name == "fold":
            return self.fold(seat_id)
        if act_name == "check":
            return self.check(seat_id)
        if act_name == "call":
            return self.call(seat_id)
        if act_name in {"raise", "bet"}:
            return self.raise_bet(seat_id, amount)
        if act_name == "all_in":
            return self.all_in(seat_id)
        raise ValueError(f"不支持的德州扑克操作：{action}")

    def next_hand(self, seat_id: str | None = None) -> dict[str, Any]:
        """Advance from showdown to the next hand."""
        if self.finished:
            raise ValueError("本场德州扑克已经结束")
        if self.phase != "showdown":
            raise ValueError("当前不在摊牌结算阶段，无法开始下一手")
        if seat_id is not None:
            self._get_seat(seat_id)
        self._start_new_hand()
        return {
            "kind": "next_hand",
            "hand_number": self.hand_number,
            "phase": self.phase,
            "pot": self.pot,
            "text": self.summary,
        }

    def end_match(self, seat_id: str | None = None) -> dict[str, Any]:
        """Conclude the tournament early and crown the chip leader."""
        if self.finished:
            raise ValueError("本场德州扑克已经结束")
        if seat_id is not None:
            self._get_seat(seat_id)
        # If ended mid-hand, refund current hand bets to preserve exact chip conservation
        if self.pot > 0:
            for seat in self.seats:
                if seat.total_bet > 0:
                    seat.chips += seat.total_bet
                    seat.total_bet = 0
                    seat.bet = 0
            self.pot = 0
        self._finalize_match(prefix="房主提前结束本场锦标赛。")
        return {
            "kind": "end_match",
            "winner": self.winner,
            "winner_label": self.winner_label,
            "text": self.summary,
        }

    # ------------------------------------------------------------------
    # Smart 0-Token Poker AI
    # ------------------------------------------------------------------

    def step_ai(self) -> dict[str, Any] | None:
        """Execute one smart AI poker action if the active seat is AI."""
        if self.finished or self.phase == "showdown":
            return None
        seat = self.current_seat
        if seat is None or not seat.is_ai:
            return None

        legal = self._legal_actions_for(seat)
        if len(self.community_cards) < 3:
            strength = _chen_preflop_strength(seat.hole_cards[0], seat.hole_cards[1])
        else:
            strength = _postflop_strength(seat.hole_cards, self.community_cards)

        # Slight organic variance so AI mixes lines naturally
        jitter = self._rng.uniform(-0.07, 0.07)
        eff = max(0.02, min(0.99, strength + jitter))

        to_call = legal["call_amount"]
        pot_odds = to_call / max(1, self.pot + to_call)

        # Monster hand or short-stack jam
        if eff >= 0.89 and legal["can_raise"]:
            if seat.chips <= self.big_blind * 5 or self._rng.random() < 0.35:
                return self.all_in(seat.seat_id)
            target = max(
                legal["min_raise_to"],
                self.current_bet + max(self.big_blind * 2, int(self.pot * 0.75)),
            )
            target = min(target, legal["max_raise_to"])
            return self.raise_bet(seat.seat_id, target)

        # Strong value bet / raise
        raise_threshold = 0.68 if self.street == "preflop" else 0.64
        if eff >= raise_threshold and legal["can_raise"] and self._rng.random() < 0.68:
            sizing = (
                self.big_blind * self._rng.choice((2, 3))
                if self.street == "preflop" and self.current_bet <= self.big_blind
                else max(self.big_blind, int(self.pot * self._rng.uniform(0.45, 0.75)))
            )
            target = min(
                legal["max_raise_to"],
                max(legal["min_raise_to"], self.current_bet + sizing),
            )
            return self.raise_bet(seat.seat_id, target)

        # Occasional semi-bluff when checked to
        if legal["can_check"]:
            if legal["can_raise"] and eff < 0.35 and self._rng.random() < 0.09:
                target = min(
                    legal["max_raise_to"],
                    max(legal["min_raise_to"], self.current_bet + max(self.big_blind, int(self.pot * 0.5))),
                )
                return self.raise_bet(seat.seat_id, target)
            return self.check(seat.seat_id)

        # Facing a bet: compare effective hand strength vs pot odds
        if legal["can_call"]:
            cheap_call = to_call <= self.big_blind and eff >= 0.28
            if eff + 0.09 >= pot_odds or cheap_call:
                return self.call(seat.seat_id)
            # Rare hero call / bluff raise
            if legal["can_raise"] and eff >= 0.48 and self._rng.random() < 0.07:
                return self.raise_bet(seat.seat_id, legal["min_raise_to"])
            return self.fold(seat.seat_id)

        return self.fold(seat.seat_id)

    # ------------------------------------------------------------------
    # Zero-Leakage Snapshot
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot with zero hole-card leakage."""
        _ = viewer_is_player
        viewer_seat = self._resolve_viewer_seat(viewer_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        active_seat_id = self.current_seat_id

        reveal_at_showdown = (
            self.street == "showdown" and not self._last_showdown_by_fold
        )
        revealed_seat_ids: set[str] = (
            set(self.showdown_info["hands"].keys())
            if (
                reveal_at_showdown
                and self.showdown_info is not None
                and isinstance(self.showdown_info.get("hands"), dict)
            )
            else set()
        )
        dealer_sid = (
            self.seats[self.dealer_index].seat_id
            if 0 <= self.dealer_index < len(self.seats)
            else ""
        )
        sb_sid = (
            self.seats[self.sb_index].seat_id
            if 0 <= self.sb_index < len(self.seats)
            else ""
        )
        bb_sid = (
            self.seats[self.bb_index].seat_id
            if 0 <= self.bb_index < len(self.seats)
            else ""
        )

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            # STRICT ZERO LEAKAGE:
            # Other players' hole cards are NEVER shown before a true showdown,
            # and folded players' hole cards remain hidden even at showdown!
            show_public_hole = (
                reveal_at_showdown
                and not seat.folded
                and seat.seat_id in revealed_seat_ids
            )
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "persona": seat.persona,
                    "chips": seat.chips,
                    "bet": seat.bet,
                    "total_bet": seat.total_bet,
                    "folded": seat.folded,
                    "all_in": seat.all_in,
                    "busted": seat.busted,
                    "last_action": seat.last_action,
                    "is_current": (
                        not self.finished and seat.seat_id == active_seat_id
                    ),
                    "is_dealer": seat.seat_id == dealer_sid,
                    "is_sb": seat.seat_id == sb_sid,
                    "is_bb": seat.seat_id == bb_sid,
                    "hole_cards": (
                        [c.as_dict() for c in seat.hole_cards]
                        if show_public_hole
                        else []
                    ),
                }
            )

        my_cards: list[dict[str, Any]] = []
        my_hand_name = ""
        if viewer_seat is not None and viewer_seat.hole_cards:
            my_cards = [c.as_dict() for c in viewer_seat.hole_cards]
            if not viewer_seat.folded and len(self.community_cards) >= 3:
                _, my_hand_name, _ = evaluate_best_hand(
                    viewer_seat.hole_cards + self.community_cards
                )

        active_seat = self.current_seat
        min_raise_global = (
            self._min_raise_to_for(active_seat)
            if active_seat is not None
            else 0
        )

        live_pots = (
            calculate_pots(
                {s.seat_id: s.total_bet for s in self.seats if s.total_bet > 0},
                {s.seat_id for s in self.seats if s.folded},
            )
            if self.pot > 0
            else []
        )

        return {
            "game_type": "texas_holdem",
            "phase": self.phase,
            "round": self.round,
            "seq": self.seq,
            "finished": self.finished,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "summary": self.summary,
            "viewer_seat_id": viewer_seat_id,
            "seats": seats_view,
            "events": [dict(ev) for ev in self.events[-30:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "hand_number": self.hand_number,
            "max_hands": self.max_hands,
            "street": self.street,
            "pot": self.pot,
            "side_pots": live_pots,
            "small_blind": self.small_blind,
            "big_blind": self.big_blind,
            "current_bet": self.current_bet,
            "min_raise_to": min_raise_global,
            "community_cards": [c.as_dict() for c in self.community_cards],
            "dealer_seat_id": dealer_sid,
            "sb_seat_id": sb_sid,
            "bb_seat_id": bb_sid,
            "current_seat_id": active_seat_id,
            "my_cards": my_cards,
            "my_hand_name": my_hand_name,
            "legal_actions": self._legal_actions_for(viewer_seat),
            "showdown": (
                dict(self.showdown_info)
                if self.showdown_info is not None
                else None
            ),
        }
