from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

AuctionPhase = Literal["select_card", "bidding", "finished"]
AuctionType = Literal["open", "sealed", "fixed", "dutch"]
ArtSchool = Literal["aurora", "nebula", "eclipse", "quasar", "celestial"]

MIN_PLAYERS = 3
MAX_PLAYERS = 5
DEFAULT_TARGET_PLAYERS = 4
STARTING_COINS = 100
MAX_ROUNDS = 4
ROUND_TRIGGER_COUNT = 5
ROUND_TOP_PAYOUTS: tuple[int, int, int] = (30, 20, 10)
DUTCH_STEP = 5
MAX_EVENT_HISTORY = 80
PUBLIC_EVENT_LIMIT = 12

# Prestige order (tie-breaker from highest to lowest, matching classic Modern Art)
SCHOOL_ORDER: tuple[ArtSchool, ...] = (
    "aurora",
    "nebula",
    "eclipse",
    "quasar",
    "celestial",
)
SCHOOL_SET: frozenset[str] = frozenset(SCHOOL_ORDER)

SCHOOL_META: dict[ArtSchool, dict[str, Any]] = {
    "aurora": {
        "id": "aurora",
        "name": "极光派",
        "color": "#38bdf8",
        "total_cards": 12,
        "titles": (
            "极昼光幕",
            "磁极之舞",
            "寒穹流辉",
            "北境霜华",
            "星风绸带",
            "极夜初醒",
        ),
    },
    "nebula": {
        "id": "nebula",
        "name": "星云派",
        "color": "#a855f7",
        "total_cards": 13,
        "titles": (
            "紫尘创世",
            "猎户之眼",
            "迷雾星渊",
            "以太织梦",
            "玫瑰星云",
            "流光坍缩",
        ),
    },
    "eclipse": {
        "id": "eclipse",
        "name": "蚀月派",
        "color": "#f43f5e",
        "total_cards": 14,
        "titles": (
            "绯月凌空",
            "日冕暗环",
            "影蚀残章",
            "赤潮夜曲",
            "双影交食",
            "寂静红晕",
        ),
    },
    "quasar": {
        "id": "quasar",
        "name": "类星派",
        "color": "#f59e0b",
        "total_cards": 15,
        "titles": (
            "炽核脉冲",
            "金焰喷流",
            "白昼灯塔",
            "超新残影",
            "耀斑狂想",
            "恒星礼赞",
        ),
    },
    "celestial": {
        "id": "celestial",
        "name": "天穹派",
        "color": "#10b981",
        "total_cards": 16,
        "titles": (
            "翡翠星轨",
            "黄道圆仪",
            "苍穹穹顶",
            "辰宿列张",
            "星盘秘境",
            "万象天球",
        ),
    },
}

AUCTION_TYPE_META: dict[AuctionType, dict[str, str]] = {
    "open": {
        "id": "open",
        "name": "公开竞价",
        "desc": "轮流加价，价高者得；全员放弃则拍卖师免费收回。",
    },
    "sealed": {
        "id": "sealed",
        "name": "暗标竞价",
        "desc": "全员同时秘密出价一次，开标后价高者得（平局顺位优先）。",
    },
    "fixed": {
        "id": "fixed",
        "name": "一口价",
        "desc": "拍卖师定价，顺位首位买下成交；无人买则拍卖师自购。",
    },
    "dutch": {
        "id": "dutch",
        "name": "荷兰式降价",
        "desc": "从高价起步逐轮降价，首位抢拍即成交。",
    },
}

# Cards dealt per player at the start of rounds 1..4 (total <= 70 for 3..5 players)
DEAL_COUNTS_BY_PLAYERS: dict[int, tuple[int, int, int, int]] = {
    3: (10, 6, 6, 0),
    4: (9, 4, 4, 0),
    5: (8, 3, 3, 0),
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class PaintingCard:
    """One immutable Starlight painting card."""

    card_id: str
    school: ArtSchool
    auction_type: AuctionType
    title: str

    def as_dict(self) -> dict[str, Any]:
        school_info = SCHOOL_META[self.school]
        type_info = AUCTION_TYPE_META[self.auction_type]
        return {
            "card_id": self.card_id,
            "school": self.school,
            "school_name": school_info["name"],
            "school_color": school_info["color"],
            "auction_type": self.auction_type,
            "auction_type_name": type_info["name"],
            "title": self.title,
        }


def build_auction_deck() -> list[PaintingCard]:
    """Build the 70-card Starlight Auction deck with balanced schools and auction types."""
    types_cycle: tuple[AuctionType, ...] = ("open", "sealed", "fixed", "dutch")
    deck: list[PaintingCard] = []
    idx = 1
    for school in SCHOOL_ORDER:
        meta = SCHOOL_META[school]
        total = int(meta["total_cards"])
        titles: tuple[str, ...] = meta["titles"]
        for i in range(total):
            atype = types_cycle[i % len(types_cycle)]
            title = f"{titles[i % len(titles)]}·{chr(65 + (i // len(titles)))}"
            deck.append(
                PaintingCard(
                    card_id=f"art_{idx:02d}",
                    school=school,
                    auction_type=atype,
                    title=title,
                )
            )
            idx += 1
    return deck


@dataclass(slots=True)
class AuctionSeat:
    """One seated player (human or AI) in Starlight Auction."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    coins: int = STARTING_COINS
    hand: list[PaintingCard] = field(default_factory=list)
    gallery: list[PaintingCard] = field(default_factory=list)
    total_bought: int = 0
    total_earned: int = 0
    last_action: str = ""


@dataclass(slots=True)
class ActiveAuction:
    """State of the painting currently on the auction block."""

    card: PaintingCard
    auctioneer_seat_id: str
    auction_type: AuctionType
    # Open auction state
    highest_bid: int = 0
    highest_bidder_id: str | None = None
    passed_seat_ids: set[str] = field(default_factory=set)
    # Fixed & Dutch price state
    asking_price: int = 0
    dutch_passed_round: set[str] = field(default_factory=set)
    # Sealed bid state (STRICTLY PRIVATE until resolution!)
    sealed_bids: dict[str, int] = field(default_factory=dict)


def _parse_seats(players: Sequence[Mapping[str, Any]]) -> list[AuctionSeat]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星穹拍卖行需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")

    seats: list[AuctionSeat] = []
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
            AuctionSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class StarlightAuctionGame:
    """Server-authoritative 3–5 player 《星穹拍卖行》 (Modern Art-inspired) engine.

    Strict Zero-Cheat Privacy Invariants:
    - ``my_hand`` exposes ONLY the viewing seat's cards (spectators receive ``[]``).
    - ``seats`` exposes ONLY ``hand_count`` — never another seat's hand.
    - During ``sealed`` bidding, ``active_auction`` NEVER exposes any player's bid
      amount until ALL seats have submitted their sealed bids and the auction resolves.
      Only ``sealed_submitted_seats`` (boolean/list of who has locked in) and viewer-only
      ``my_sealed_bid`` are visible while sealed bidding is in progress.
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
        max_rounds_raw = options.get("max_rounds", MAX_ROUNDS)
        if not _is_strict_int(max_rounds_raw) or not (1 <= int(max_rounds_raw) <= 6):
            raise ValueError("拍卖轮数必须在 1 到 6 之间")

        self.game_type: str = "starlight_auction"
        self.seats: list[AuctionSeat] = _parse_seats(players)
        self._seat_map: dict[str, AuctionSeat] = {s.seat_id: s for s in self.seats}
        self._seat_index: dict[str, int] = {
            s.seat_id: i for i, s in enumerate(self.seats)
        }
        self._rng: random.Random = random.Random(seed)
        self.max_rounds: int = int(max_rounds_raw)

        self.finished: bool = False
        self.winner: str | None = None
        self.winner_seat_ids: list[str] = []
        self.phase: AuctionPhase = "select_card"
        self.round: int = 1
        self.seq: int = 0

        self._deck: list[PaintingCard] = build_auction_deck()
        self._rng.shuffle(self._deck)

        self.played_counts: dict[ArtSchool, int] = {s: 0 for s in SCHOOL_ORDER}
        self.cumulative_values: dict[ArtSchool, int] = {s: 0 for s in SCHOOL_ORDER}
        self.round_history: list[dict[str, Any]] = []
        self.last_round_summary: dict[str, Any] | None = None
        self.last_resolved_auction: dict[str, Any] | None = None
        self._active_auction: ActiveAuction | None = None

        self.auctioneer_index: int = 0
        self.current_seat_id: str | None = self.seats[0].seat_id

        self.event_log: list[dict[str, Any]] = []
        self.status_text: str = ""

        # Deal Round 1 hands
        self._deal_for_round(1)
        first = self.seats[self.auctioneer_index]
        self.status_text = (
            f"第 1/{self.max_rounds} 季星穹拍卖开幕！请 {first.name} 选择一件藏品上拍。"
        )
        self._record_event("start", self.status_text)

    # ------------------------------------------------------------------
    # Multiplayer Lobby Contract Helpers
    # ------------------------------------------------------------------

    def seat_for_visitor(self, visitor_number: int | None) -> AuctionSeat | None:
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

    def _get_seat(self, seat_id: str) -> AuctionSeat:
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

    def _deal_for_round(self, round_num: int) -> None:
        counts = DEAL_COUNTS_BY_PLAYERS.get(len(self.seats), (9, 4, 4, 0))
        deal_n = counts[round_num - 1] if 1 <= round_num <= len(counts) else 0
        if deal_n <= 0:
            return
        max_per_seat = len(self._deck) // len(self.seats)
        actual = min(deal_n, max_per_seat)
        for _ in range(actual):
            for seat in self.seats:
                if self._deck:
                    seat.hand.append(self._deck.pop())
        for seat in self.seats:
            seat.hand.sort(
                key=lambda c: (SCHOOL_ORDER.index(c.school), c.auction_type, c.card_id)
            )

    def _clockwise_seats_from(
        self, start_seat_id: str, *, include_start: bool = True
    ) -> list[AuctionSeat]:
        start_idx = self._seat_index[start_seat_id]
        n = len(self.seats)
        order = [self.seats[(start_idx + offset) % n] for offset in range(n)]
        return order if include_start else order[1:]

    def _next_seat_with_cards(self, after_index: int) -> int | None:
        n = len(self.seats)
        for offset in range(1, n + 1):
            idx = (after_index + offset) % n
            if self.seats[idx].hand:
                return idx
        return None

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
            raise ValueError("本局星穹拍卖行已结束，无法继续操作")

        seat = self._get_seat(seat_id)
        act = str(action or "").strip().lower()
        data = dict(payload or {})

        if act == "offer":
            return self._handle_offer(seat, data)
        if act == "bid":
            return self._handle_bid(seat, data)
        if act == "pass_bid":
            return self._handle_pass_bid(seat)
        if act == "buy_now":
            return self._handle_buy_now(seat)
        if act == "drop_price":
            return self._handle_drop_price(seat)

        raise ValueError(f"不支持的拍卖操作：{action}")

    def _handle_offer(self, seat: AuctionSeat, data: dict[str, Any]) -> dict[str, Any]:
        if self.phase != "select_card":
            raise ValueError("当前不在选画上拍阶段")
        if seat.seat_id != self.current_seat_id:
            raise ValueError("还没轮到你作为拍卖师上拍")

        card_id = str(data.get("card_id") or "").strip()
        if not card_id:
            raise ValueError("请指定要上拍的画作编号 card_id")

        card_idx = next(
            (i for i, c in enumerate(seat.hand) if c.card_id == card_id), None
        )
        if card_idx is None:
            raise ValueError("你手中没有该编号的画作")

        card = seat.hand[card_idx]

        # Validate fixed_price before mutating state
        fixed_price = 0
        if card.auction_type == "fixed":
            raw_price = data.get("fixed_price")
            if raw_price is None:
                fixed_price = min(seat.coins, 15)
            else:
                if not _is_strict_int(raw_price):
                    raise ValueError("一口价金额必须为整数")
                fixed_price = int(raw_price)
                if fixed_price < 0:
                    raise ValueError("一口价不能为负数")
                if fixed_price > seat.coins:
                    raise ValueError(
                        f"一口价不能超过你当前持有的 {seat.coins} 星币（若无人买需自购）"
                    )

        dutch_start = 0
        if card.auction_type == "dutch":
            raw_start = data.get("start_price")
            if raw_start is None:
                dutch_start = min(50, max(15, 25 + 5 * self.round))
            else:
                if not _is_strict_int(raw_start):
                    raise ValueError("荷兰拍起拍价必须为整数")
                dutch_start = max(5, min(80, int(raw_start)))

        # Pop card from hand and update played count
        seat.hand.pop(card_idx)
        self.played_counts[card.school] += 1
        played_now = self.played_counts[card.school]
        school_name = SCHOOL_META[card.school]["name"]
        type_name = AUCTION_TYPE_META[card.auction_type]["name"]

        # 5th painting of the same school ends the round immediately without auction!
        if played_now >= ROUND_TRIGGER_COUNT:
            seat.last_action = f"亮出第 5 张【{school_name}】收官"
            trigger_text = (
                f"{seat.name} 亮出【{school_name}·{card.title}】（本季第 5 幅），"
                f"直接触发第 {self.round} 季封盘结算！"
            )
            self._record_event(
                "round_trigger",
                trigger_text,
                {"seat_id": seat.seat_id, "card": card.as_dict()},
            )
            return self._settle_round(
                trigger_reason=f"{school_name}达到 5 幅封盘",
                trigger_card=card,
            )

        # Open a live auction
        auction = ActiveAuction(
            card=card,
            auctioneer_seat_id=seat.seat_id,
            auction_type=card.auction_type,
        )
        self._active_auction = auction
        self.phase = "bidding"

        others = self._clockwise_seats_from(seat.seat_id, include_start=False)
        first_bidder = others[0]

        if card.auction_type == "open":
            self.current_seat_id = first_bidder.seat_id
            seat.last_action = f"公开拍【{school_name}】"
            self.status_text = (
                f"{seat.name} 上拍【{school_name}·{card.title}】（{type_name}），"
                f"请 {first_bidder.name} 率先出价或放弃。"
            )
        elif card.auction_type == "sealed":
            self.current_seat_id = seat.seat_id
            seat.last_action = f"暗标拍【{school_name}】"
            self.status_text = (
                f"{seat.name} 上拍【{school_name}·{card.title}】（{type_name}），"
                f"请全员秘密出价！"
            )
        elif card.auction_type == "fixed":
            auction.asking_price = fixed_price
            self.current_seat_id = first_bidder.seat_id
            seat.last_action = f"一口价 {fixed_price} 拍【{school_name}】"
            self.status_text = (
                f"{seat.name} 以一口价 {fixed_price} 星币上拍【{school_name}·{card.title}】，"
                f"轮到 {first_bidder.name} 决定是否买下。"
            )
        else:  # dutch
            auction.asking_price = dutch_start
            self.current_seat_id = first_bidder.seat_id
            seat.last_action = f"荷兰拍 {dutch_start} 起【{school_name}】"
            self.status_text = (
                f"{seat.name} 以 {dutch_start} 星币起拍【{school_name}·{card.title}】（{type_name}），"
                f"轮到 {first_bidder.name} 决定是否抢拍。"
            )

        return self._record_event(
            "offer",
            self.status_text,
            {
                "seat_id": seat.seat_id,
                "card": card.as_dict(),
                "asking_price": auction.asking_price,
            },
        )

    def _handle_bid(self, seat: AuctionSeat, data: dict[str, Any]) -> dict[str, Any]:
        if self.phase != "bidding" or self._active_auction is None:
            raise ValueError("当前没有正在进行的拍卖")

        auction = self._active_auction
        raw_amount = data.get("amount")
        if not _is_strict_int(raw_amount):
            raise ValueError("出价金额必须为整数")
        amount = int(raw_amount)
        if amount < 0:
            raise ValueError("出价金额不能为负数")
        if amount > seat.coins:
            raise ValueError(f"星币不足，你当前仅有 {seat.coins} 星币")

        if auction.auction_type == "sealed":
            if seat.seat_id in auction.sealed_bids:
                raise ValueError("你已在本轮暗标中提交过秘密出价")
            auction.sealed_bids[seat.seat_id] = amount
            seat.last_action = "已封存暗标出价"
            # STRICT PRIVACY: NEVER mention `amount` in event_log or status_text!
            if len(auction.sealed_bids) >= len(self.seats):
                return self._resolve_sealed_auction()
            self._update_sealed_current_seat()
            remaining = len(self.seats) - len(auction.sealed_bids)
            self.status_text = (
                f"{seat.name} 已封存暗标出价，还剩 {remaining} 位藏家待出价。"
            )
            return self._record_event(
                "sealed_lock",
                self.status_text,
                {"seat_id": seat.seat_id},
            )

        if auction.auction_type == "open":
            if seat.seat_id != self.current_seat_id:
                raise ValueError("还没轮到你出价")
            if seat.seat_id in auction.passed_seat_ids:
                raise ValueError("你已放弃本次公开竞价")
            min_bid = auction.highest_bid + 1
            if amount < min_bid:
                raise ValueError(f"公开竞价出价必须至少为 {min_bid} 星币")

            auction.highest_bid = amount
            auction.highest_bidder_id = seat.seat_id
            seat.last_action = f"出价 {amount} 星币"

            next_bidder = self._next_open_bidder(seat.seat_id)
            if next_bidder is None or next_bidder.seat_id == auction.highest_bidder_id:
                return self._complete_auction(
                    buyer_seat_id=seat.seat_id,
                    price=amount,
                    reveal_sealed=None,
                )

            self.current_seat_id = next_bidder.seat_id
            self.status_text = (
                f"{seat.name} 出价 {amount} 星币领先，轮到 {next_bidder.name} 竞价或放弃。"
            )
            return self._record_event(
                "bid",
                self.status_text,
                {"seat_id": seat.seat_id, "amount": amount},
            )

        raise ValueError(
            f"当前为【{AUCTION_TYPE_META[auction.auction_type]['name']}】，"
            f"请使用 buy_now / pass_bid / drop_price 操作"
        )

    def _handle_pass_bid(self, seat: AuctionSeat) -> dict[str, Any]:
        if self.phase != "bidding" or self._active_auction is None:
            raise ValueError("当前没有正在进行的拍卖")

        auction = self._active_auction

        if auction.auction_type == "sealed":
            if seat.seat_id in auction.sealed_bids:
                raise ValueError("你已提交过暗标选择")
            auction.sealed_bids[seat.seat_id] = 0
            seat.last_action = "已封存暗标出价"
            if len(auction.sealed_bids) >= len(self.seats):
                return self._resolve_sealed_auction()
            self._update_sealed_current_seat()
            remaining = len(self.seats) - len(auction.sealed_bids)
            self.status_text = (
                f"{seat.name} 已封存暗标选择，还剩 {remaining} 位藏家待决定。"
            )
            return self._record_event(
                "sealed_lock",
                self.status_text,
                {"seat_id": seat.seat_id},
            )

        if seat.seat_id != self.current_seat_id:
            raise ValueError("还没轮到你行动")

        if auction.auction_type == "open":
            auction.passed_seat_ids.add(seat.seat_id)
            seat.last_action = "放弃竞价"
            active_left = [
                s for s in self.seats if s.seat_id not in auction.passed_seat_ids
            ]

            if not active_left:
                # Everyone passed with no bid -> auctioneer keeps for 0
                return self._complete_auction(
                    buyer_seat_id=auction.auctioneer_seat_id,
                    price=0,
                    reveal_sealed=None,
                )
            if (
                len(active_left) == 1
                and auction.highest_bidder_id == active_left[0].seat_id
            ):
                return self._complete_auction(
                    buyer_seat_id=auction.highest_bidder_id,
                    price=auction.highest_bid,
                    reveal_sealed=None,
                )

            next_bidder = self._next_open_bidder(seat.seat_id)
            if next_bidder is None:
                winner_id = auction.highest_bidder_id or auction.auctioneer_seat_id
                price = auction.highest_bid if auction.highest_bidder_id else 0
                return self._complete_auction(
                    buyer_seat_id=winner_id,
                    price=price,
                    reveal_sealed=None,
                )

            self.current_seat_id = next_bidder.seat_id
            lead_txt = (
                f"当前最高 {auction.highest_bid} 星币"
                if auction.highest_bidder_id
                else "尚无人出价"
            )
            self.status_text = (
                f"{seat.name} 放弃竞价（{lead_txt}），轮到 {next_bidder.name}。"
            )
            return self._record_event(
                "pass_bid", self.status_text, {"seat_id": seat.seat_id}
            )

        if auction.auction_type == "fixed":
            if seat.seat_id == auction.auctioneer_seat_id:
                raise ValueError("一口价拍卖流拍时拍卖师将自动购入，无需放弃")
            auction.passed_seat_ids.add(seat.seat_id)
            seat.last_action = "跳过一口价"
            others = self._clockwise_seats_from(
                auction.auctioneer_seat_id, include_start=False
            )
            next_other = next(
                (s for s in others if s.seat_id not in auction.passed_seat_ids), None
            )
            if next_other is None:
                # Nobody bought -> auctioneer must buy from bank at asking_price
                return self._complete_auction(
                    buyer_seat_id=auction.auctioneer_seat_id,
                    price=auction.asking_price,
                    reveal_sealed=None,
                )
            self.current_seat_id = next_other.seat_id
            self.status_text = (
                f"{seat.name} 跳过一口价 {auction.asking_price} 星币，轮到 {next_other.name}。"
            )
            return self._record_event(
                "pass_bid", self.status_text, {"seat_id": seat.seat_id}
            )

        # Dutch auction pass
        if seat.seat_id == auction.auctioneer_seat_id:
            if auction.asking_price <= 0:
                return self._complete_auction(
                    buyer_seat_id=seat.seat_id,
                    price=0,
                    reveal_sealed=None,
                )
            raise ValueError("荷兰拍轮到拍卖师时，请选择降价 (drop_price) 或自购 (buy_now)")

        auction.dutch_passed_round.add(seat.seat_id)
        seat.last_action = f"跳过 {auction.asking_price} 价位"
        others = self._clockwise_seats_from(
            auction.auctioneer_seat_id, include_start=False
        )
        next_other = next(
            (s for s in others if s.seat_id not in auction.dutch_passed_round), None
        )
        if next_other is not None:
            self.current_seat_id = next_other.seat_id
            self.status_text = (
                f"{seat.name} 未抢拍 {auction.asking_price} 星币，轮到 {next_other.name}。"
            )
            return self._record_event(
                "pass_bid", self.status_text, {"seat_id": seat.seat_id}
            )

        # All others passed at current Dutch price
        if auction.asking_price <= 0:
            return self._complete_auction(
                buyer_seat_id=auction.auctioneer_seat_id,
                price=0,
                reveal_sealed=None,
            )
        self.current_seat_id = auction.auctioneer_seat_id
        auctioneer = self._get_seat(auction.auctioneer_seat_id)
        self.status_text = (
            f"其余藏家均跳过 {auction.asking_price} 星币，请拍卖师 {auctioneer.name} "
            f"选择降价或自购。"
        )
        return self._record_event(
            "pass_bid", self.status_text, {"seat_id": seat.seat_id}
        )

    def _handle_buy_now(self, seat: AuctionSeat) -> dict[str, Any]:
        if self.phase != "bidding" or self._active_auction is None:
            raise ValueError("当前没有正在进行的拍卖")

        auction = self._active_auction
        if auction.auction_type not in ("fixed", "dutch"):
            raise ValueError("仅一口价与荷兰式拍卖支持买下 (buy_now)")
        if seat.seat_id != self.current_seat_id:
            raise ValueError("还没轮到你行动")
        if seat.coins < auction.asking_price:
            raise ValueError(
                f"星币不足，买下需要 {auction.asking_price} 星币，你仅有 {seat.coins} 星币"
            )

        seat.last_action = f"以 {auction.asking_price} 星币拿下"
        return self._complete_auction(
            buyer_seat_id=seat.seat_id,
            price=auction.asking_price,
            reveal_sealed=None,
        )

    def _handle_drop_price(self, seat: AuctionSeat) -> dict[str, Any]:
        if self.phase != "bidding" or self._active_auction is None:
            raise ValueError("当前没有正在进行的拍卖")

        auction = self._active_auction
        if auction.auction_type != "dutch":
            raise ValueError("仅荷兰式拍卖支持降价操作")
        if seat.seat_id != auction.auctioneer_seat_id:
            raise ValueError("只有本轮拍卖师才能下调荷兰拍价格")
        if seat.seat_id != self.current_seat_id:
            raise ValueError("需等待其余藏家完成当前价位表态后才能降价")

        if auction.asking_price <= 0:
            return self._complete_auction(
                buyer_seat_id=seat.seat_id,
                price=0,
                reveal_sealed=None,
            )

        auction.asking_price = max(0, auction.asking_price - DUTCH_STEP)
        auction.dutch_passed_round.clear()
        seat.last_action = f"荷兰拍降价至 {auction.asking_price}"
        others = self._clockwise_seats_from(seat.seat_id, include_start=False)
        self.current_seat_id = others[0].seat_id
        self.status_text = (
            f"{seat.name} 将荷兰拍价格降至 {auction.asking_price} 星币，"
            f"轮到 {others[0].name} 决定是否抢拍。"
        )
        return self._record_event(
            "drop_price",
            self.status_text,
            {"seat_id": seat.seat_id, "asking_price": auction.asking_price},
        )

    def _next_open_bidder(self, after_seat_id: str) -> AuctionSeat | None:
        assert self._active_auction is not None
        auction = self._active_auction
        order = self._clockwise_seats_from(after_seat_id, include_start=False)
        for s in order:
            if s.seat_id not in auction.passed_seat_ids:
                return s
        return None

    def _update_sealed_current_seat(self) -> None:
        assert self._active_auction is not None
        auction = self._active_auction
        order = self._clockwise_seats_from(
            auction.auctioneer_seat_id, include_start=True
        )
        for s in order:
            if s.seat_id not in auction.sealed_bids:
                self.current_seat_id = s.seat_id
                return
        self.current_seat_id = None

    def _resolve_sealed_auction(self) -> dict[str, Any]:
        assert self._active_auction is not None
        auction = self._active_auction
        # Tie-breaker: auctioneer first, then clockwise
        order = self._clockwise_seats_from(
            auction.auctioneer_seat_id, include_start=True
        )
        best_seat = order[0]
        best_bid = -1
        for s in order:
            b = auction.sealed_bids.get(s.seat_id, 0)
            if b > best_bid:
                best_bid = b
                best_seat = s

        reveal_map = {s.seat_id: auction.sealed_bids.get(s.seat_id, 0) for s in order}
        if best_bid <= 0:
            return self._complete_auction(
                buyer_seat_id=auction.auctioneer_seat_id,
                price=0,
                reveal_sealed=reveal_map,
            )
        return self._complete_auction(
            buyer_seat_id=best_seat.seat_id,
            price=best_bid,
            reveal_sealed=reveal_map,
        )

    def _complete_auction(
        self,
        *,
        buyer_seat_id: str,
        price: int,
        reveal_sealed: dict[str, int] | None,
    ) -> dict[str, Any]:
        assert self._active_auction is not None
        auction = self._active_auction
        card = auction.card
        buyer = self._get_seat(buyer_seat_id)
        auctioneer = self._get_seat(auction.auctioneer_seat_id)
        actual_price = max(0, min(price, buyer.coins))

        buyer.coins -= actual_price
        buyer.gallery.append(card)
        buyer.total_bought += 1

        if buyer.seat_id != auctioneer.seat_id:
            auctioneer.coins += actual_price
            auctioneer.total_earned += actual_price
            payee_text = f"向 {auctioneer.name} 支付"
        else:
            payee_text = "向星穹银行支付"

        school_name = SCHOOL_META[card.school]["name"]
        if actual_price == 0:
            deal_text = (
                f"{buyer.name} 免费收入【{school_name}·{card.title}】！"
            )
        else:
            deal_text = (
                f"落槌！{buyer.name} {payee_text} {actual_price} 星币"
                f"拍得【{school_name}·{card.title}】。"
            )
        if reveal_sealed is not None:
            bids_summary = "、".join(
                f"{self._get_seat(sid).name}:{amt}"
                for sid, amt in reveal_sealed.items()
            )
            deal_text = f"暗标揭晓（{bids_summary}）！{deal_text}"

        self.last_resolved_auction = {
            "round": self.round,
            "card": card.as_dict(),
            "auctioneer_seat_id": auctioneer.seat_id,
            "buyer_seat_id": buyer.seat_id,
            "buyer_name": buyer.name,
            "price": actual_price,
            "paid_to_bank": buyer.seat_id == auctioneer.seat_id,
            "sealed_bids": dict(reveal_sealed) if reveal_sealed is not None else None,
        }
        self._active_auction = None

        # Advance to next auctioneer with cards; if nobody has cards, settle round
        next_idx = self._next_seat_with_cards(self.auctioneer_index)
        if next_idx is None:
            self._record_event("sold", deal_text, {"buyer_seat_id": buyer.seat_id, "price": actual_price})
            return self._settle_round(
                trigger_reason="全员手牌已全部拍完",
                trigger_card=None,
            )

        self.auctioneer_index = next_idx
        self.phase = "select_card"
        next_auctioneer = self.seats[next_idx]
        self.current_seat_id = next_auctioneer.seat_id
        self.status_text = f"{deal_text} 下一位拍卖师：{next_auctioneer.name}。"
        return self._record_event(
            "sold",
            self.status_text,
            {
                "buyer_seat_id": buyer.seat_id,
                "auctioneer_seat_id": auctioneer.seat_id,
                "price": actual_price,
                "card": card.as_dict(),
            },
        )

    def _settle_round(
        self,
        *,
        trigger_reason: str,
        trigger_card: PaintingCard | None,
    ) -> dict[str, Any]:
        # Rank schools by played_counts desc, tie-break by SCHOOL_ORDER index asc
        ranked = sorted(
            SCHOOL_ORDER,
            key=lambda s: (-self.played_counts[s], SCHOOL_ORDER.index(s)),
        )
        round_bonuses: dict[ArtSchool, int] = {s: 0 for s in SCHOOL_ORDER}
        effective_payouts: dict[ArtSchool, int] = {s: 0 for s in SCHOOL_ORDER}

        top_schools: list[dict[str, Any]] = []
        rank_slot = 0
        for school in ranked:
            count = self.played_counts[school]
            if count > 0 and rank_slot < len(ROUND_TOP_PAYOUTS):
                bonus = ROUND_TOP_PAYOUTS[rank_slot]
                round_bonuses[school] = bonus
                self.cumulative_values[school] += bonus
                effective_payouts[school] = self.cumulative_values[school]
                top_schools.append(
                    {
                        "rank": rank_slot + 1,
                        "school": school,
                        "school_name": SCHOOL_META[school]["name"],
                        "played_count": count,
                        "round_bonus": bonus,
                        "unit_payout": effective_payouts[school],
                    }
                )
                rank_slot += 1

        seat_payouts: list[dict[str, Any]] = []
        for seat in self.seats:
            earned = 0
            sold_count = len(seat.gallery)
            for card in seat.gallery:
                earned += effective_payouts[card.school]
            seat.coins += earned
            seat.gallery.clear()
            seat_payouts.append(
                {
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "paintings_count": sold_count,
                    "payout": earned,
                    "coins_after": seat.coins,
                }
            )

        summary = {
            "round": self.round,
            "trigger_reason": trigger_reason,
            "trigger_card": trigger_card.as_dict() if trigger_card else None,
            "played_counts": dict(self.played_counts),
            "top_schools": top_schools,
            "cumulative_values": dict(self.cumulative_values),
            "seat_payouts": seat_payouts,
        }
        self.last_round_summary = summary
        self.round_history.append(summary)

        top_str = (
            "、".join(
                f"第{item['rank']}名{item['school_name']}(+{item['round_bonus']}→单幅{item['unit_payout']})"
                for item in top_schools
            )
            or "无流派上榜"
        )
        settle_text = (
            f"第 {self.round} 季结算（{trigger_reason}）：{top_str}。"
        )

        # Check end of match
        if self.round >= self.max_rounds:
            return self._finish_game(settle_text)

        # Prepare next round
        self.round += 1
        self.played_counts = {s: 0 for s in SCHOOL_ORDER}
        self._active_auction = None
        self._deal_for_round(self.round)

        next_idx = self._next_seat_with_cards(self.auctioneer_index)
        if next_idx is None:
            return self._finish_game(f"{settle_text} 所有画作已拍罄，提前终局！")

        self.auctioneer_index = next_idx
        self.phase = "select_card"
        next_auctioneer = self.seats[next_idx]
        self.current_seat_id = next_auctioneer.seat_id
        self.status_text = (
            f"{settle_text} 第 {self.round}/{self.max_rounds} 季开启，"
            f"请 {next_auctioneer.name} 上拍！"
        )
        return self._record_event(
            "round_settle",
            self.status_text,
            {"round_summary": summary},
        )

    def _finish_game(self, prefix_text: str) -> dict[str, Any]:
        self.finished = True
        self.phase = "finished"
        self.current_seat_id = None
        self._active_auction = None

        max_coins = max(s.coins for s in self.seats)
        winners = [s for s in self.seats if s.coins == max_coins]
        self.winner_seat_ids = [s.seat_id for s in winners]
        self.winner = (
            self.winner_seat_ids[0] if len(self.winner_seat_ids) == 1 else "draw"
        )
        winner_names = "、".join(s.name for s in winners)
        if len(winners) == 1:
            self.status_text = (
                f"{prefix_text} 拍卖季圆满落幕，{winner_names} 以 {max_coins} 星币荣膺星穹大收藏家！"
            )
        else:
            self.status_text = (
                f"{prefix_text} 拍卖季圆满落幕，{winner_names} 以 {max_coins} 星币并列夺魁！"
            )
        return self._record_event(
            "finish",
            self.status_text,
            {"winner": self.winner, "winner_seat_ids": list(self.winner_seat_ids)},
        )

    # ------------------------------------------------------------------
    # Deterministic 0-Token AI
    # ------------------------------------------------------------------

    def _estimate_school_value(
        self, school: ArtSchool, seat: AuctionSeat
    ) -> float:
        """Estimate expected payout of 1 painting of `school` this round."""
        played = self.played_counts[school]
        in_hand = sum(1 for c in seat.hand if c.school == school)
        # Predict final rank using played + partial hand boost
        projected = {
            s: self.played_counts[s]
            + (0.55 if s == school else 0.0)
            + (0.4 * in_hand if s == school else 0.0)
            for s in SCHOOL_ORDER
        }
        ranked = sorted(
            SCHOOL_ORDER,
            key=lambda s: (-projected[s], SCHOOL_ORDER.index(s)),
        )
        rank = ranked.index(school)
        expected_bonus = ROUND_TOP_PAYOUTS[rank] if rank < 3 else 0
        # Blend probability of making top 3
        if played >= 3:
            prob = 0.92
        elif played == 2:
            prob = 0.78
        elif played == 1:
            prob = 0.58 if rank < 3 else 0.30
        else:
            prob = 0.40 if rank < 3 else 0.16
        return prob * (self.cumulative_values[school] + expected_bonus)

    def _ai_willingness_to_pay(
        self, seat: AuctionSeat, card: PaintingCard, *, is_auctioneer: bool
    ) -> int:
        est = self._estimate_school_value(card.school, seat)
        # Own-gallery synergy: slight boost if already collecting this school
        owned_same = sum(1 for c in seat.gallery if c.school == card.school)
        synergy = min(6.0, owned_same * 2.5)
        raw_val = est + synergy
        # Auctioneer pays bank & forfeits revenue from opponents -> lower self-buy threshold
        factor = 0.52 if is_auctioneer else 0.80
        jitter = self._rng.uniform(0.92, 1.08)
        wtp = int(round(raw_val * factor * jitter))
        return max(0, min(seat.coins, wtp))

    def step_ai(self) -> dict[str, Any] | None:
        if self.finished:
            return None

        # During sealed bidding, advance any unbid AI (prefer current_seat_id if AI)
        if (
            self.phase == "bidding"
            and self._active_auction is not None
            and self._active_auction.auction_type == "sealed"
        ):
            auction = self._active_auction
            target_ai: AuctionSeat | None = None
            if (
                self.current_seat_id is not None
                and self.current_seat_id not in auction.sealed_bids
            ):
                cur = self._seat_map[self.current_seat_id]
                if cur.is_ai:
                    target_ai = cur
            if target_ai is None:
                for s in self.seats:
                    if s.is_ai and s.seat_id not in auction.sealed_bids:
                        target_ai = s
                        break
            if target_ai is None:
                return None

            is_auc = target_ai.seat_id == auction.auctioneer_seat_id
            wtp = self._ai_willingness_to_pay(
                target_ai, auction.card, is_auctioneer=is_auc
            )
            bid_amt = max(0, min(target_ai.coins, int(round(wtp * 0.88))))
            return self.apply_action(target_ai.seat_id, "bid", {"amount": bid_amt})

        if self.current_seat_id is None:
            return None
        seat = self._seat_map[self.current_seat_id]
        if not seat.is_ai:
            return None

        if self.phase == "select_card":
            return self._ai_select_card(seat)
        if self.phase == "bidding" and self._active_auction is not None:
            return self._ai_bid_turn(seat, self._active_auction)
        return None

    def _ai_select_card(self, seat: AuctionSeat) -> dict[str, Any]:
        if not seat.hand:
            return self._settle_round(
                trigger_reason="拍卖师已无手牌", trigger_card=None
            )

        best_card = seat.hand[0]
        best_score = -1e9
        for card in seat.hand:
            played = self.played_counts[card.school]
            est = self._estimate_school_value(card.school, seat)
            own_gallery_cnt = sum(
                1 for c in seat.gallery if c.school == card.school
            )
            if played == ROUND_TRIGGER_COUNT - 1:
                # 5th card closes round: great if we own paintings of top schools!
                score = 25.0 + own_gallery_cnt * 22.0 + self.cumulative_values[card.school]
            else:
                score = est * 1.15 + played * 4.5 + self._rng.uniform(0.0, 3.0)
                if card.auction_type == "fixed" and seat.coins < 12:
                    score -= 6.0
            if score > best_score:
                best_score = score
                best_card = card

        payload: dict[str, Any] = {"card_id": best_card.card_id}
        if best_card.auction_type == "fixed":
            est = self._estimate_school_value(best_card.school, seat)
            price = min(seat.coins, max(1, int(round(est * 0.72))))
            payload["fixed_price"] = price
        elif best_card.auction_type == "dutch":
            est = self._estimate_school_value(best_card.school, seat)
            start = max(15, min(60, int((est + 15) // 5) * 5))
            payload["start_price"] = start

        return self.apply_action(seat.seat_id, "offer", payload)

    def _ai_bid_turn(
        self, seat: AuctionSeat, auction: ActiveAuction
    ) -> dict[str, Any]:
        is_auc = seat.seat_id == auction.auctioneer_seat_id
        wtp = self._ai_willingness_to_pay(seat, auction.card, is_auctioneer=is_auc)

        if auction.auction_type == "open":
            min_bid = auction.highest_bid + 1
            if min_bid <= wtp and min_bid <= seat.coins:
                step = min(max(1, (wtp - auction.highest_bid) // 3), 5)
                amount = min(seat.coins, wtp, auction.highest_bid + step)
                amount = max(min_bid, amount)
                return self.apply_action(seat.seat_id, "bid", {"amount": amount})
            return self.apply_action(seat.seat_id, "pass_bid")

        if auction.auction_type == "fixed":
            if auction.asking_price <= wtp and seat.coins >= auction.asking_price:
                return self.apply_action(seat.seat_id, "buy_now")
            return self.apply_action(seat.seat_id, "pass_bid")

        # Dutch auction
        if is_auc:
            if auction.asking_price <= 0:
                return self.apply_action(seat.seat_id, "buy_now")
            if auction.asking_price <= wtp and seat.coins >= auction.asking_price:
                return self.apply_action(seat.seat_id, "buy_now")
            return self.apply_action(seat.seat_id, "drop_price")

        if auction.asking_price <= wtp and seat.coins >= auction.asking_price:
            return self.apply_action(seat.seat_id, "buy_now")
        return self.apply_action(seat.seat_id, "pass_bid")

    # ------------------------------------------------------------------
    # Strict Zero-Cheat Public Snapshot
    # ------------------------------------------------------------------

    def public_snapshot(
        self, viewer_visitor_number: int | None = None
    ) -> dict[str, Any]:
        viewer_seat = self.seat_for_visitor(viewer_visitor_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None

        active_auction_view: dict[str, Any] | None = None
        my_sealed_bid: int | None = None
        can_act = False

        if self._active_auction is not None:
            auc = self._active_auction
            if auc.auction_type == "sealed":
                # STRICT ZERO-CHEAT: ONLY reveal booleans of who has bid, NEVER amounts!
                sealed_status = {
                    s.seat_id: (s.seat_id in auc.sealed_bids) for s in self.seats
                }
                if viewer_seat_id is not None and viewer_seat_id in auc.sealed_bids:
                    my_sealed_bid = auc.sealed_bids[viewer_seat_id]
                if (
                    not self.finished
                    and viewer_seat_id is not None
                    and viewer_seat_id not in auc.sealed_bids
                ):
                    can_act = True
                active_auction_view = {
                    "card": auc.card.as_dict(),
                    "auctioneer_seat_id": auc.auctioneer_seat_id,
                    "auctioneer_name": self._get_seat(auc.auctioneer_seat_id).name,
                    "auction_type": auc.auction_type,
                    "auction_type_name": AUCTION_TYPE_META[auc.auction_type]["name"],
                    "sealed_status": sealed_status,
                    "submitted_count": len(auc.sealed_bids),
                    "total_bidders": len(self.seats),
                }
            else:
                if not self.finished and viewer_seat_id == self.current_seat_id:
                    can_act = True
                active_auction_view = {
                    "card": auc.card.as_dict(),
                    "auctioneer_seat_id": auc.auctioneer_seat_id,
                    "auctioneer_name": self._get_seat(auc.auctioneer_seat_id).name,
                    "auction_type": auc.auction_type,
                    "auction_type_name": AUCTION_TYPE_META[auc.auction_type]["name"],
                    "highest_bid": auc.highest_bid,
                    "highest_bidder_id": auc.highest_bidder_id,
                    "highest_bidder_name": (
                        self._get_seat(auc.highest_bidder_id).name
                        if auc.highest_bidder_id
                        else None
                    ),
                    "asking_price": auc.asking_price,
                    "passed_seat_ids": sorted(auc.passed_seat_ids),
                    "dutch_passed_round": sorted(auc.dutch_passed_round),
                }
        elif not self.finished and viewer_seat_id == self.current_seat_id:
            can_act = True

        auctioneer_id = (
            self.seats[self.auctioneer_index].seat_id if not self.finished else None
        )
        seats_view: list[dict[str, Any]] = []
        for s in self.seats:
            is_cur = False
            if not self.finished:
                if (
                    self._active_auction is not None
                    and self._active_auction.auction_type == "sealed"
                ):
                    is_cur = s.seat_id not in self._active_auction.sealed_bids
                else:
                    is_cur = s.seat_id == self.current_seat_id
            seats_view.append(
                {
                    "seat_id": s.seat_id,
                    "visitor_number": s.visitor_number,
                    "name": s.name,
                    "is_ai": s.is_ai,
                    "persona": s.persona,
                    "coins": s.coins,
                    "hand_count": len(s.hand),
                    "gallery": [c.as_dict() for c in s.gallery],
                    "gallery_count": len(s.gallery),
                    "is_current": is_cur,
                    "is_auctioneer": s.seat_id == auctioneer_id,
                    "last_action": s.last_action,
                }
            )

        schools_board = [
            {
                "id": school,
                "name": SCHOOL_META[school]["name"],
                "color": SCHOOL_META[school]["color"],
                "played_count": self.played_counts[school],
                "trigger_count": ROUND_TRIGGER_COUNT,
                "cumulative_value": self.cumulative_values[school],
            }
            for school in SCHOOL_ORDER
        ]

        my_hand = (
            [c.as_dict() for c in viewer_seat.hand] if viewer_seat is not None else []
        )

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "max_rounds": self.max_rounds,
            "current_seat_id": self.current_seat_id,
            "viewer_seat_id": viewer_seat_id,
            "can_act": can_act,
            "seats": seats_view,
            "my_hand": my_hand,
            "my_sealed_bid": my_sealed_bid,
            "schools": schools_board,
            "auction_types": {k: dict(v) for k, v in AUCTION_TYPE_META.items()},
            "deck_remaining": len(self._deck),
            "active_auction": active_auction_view,
            "last_resolved_auction": (
                dict(self.last_resolved_auction)
                if self.last_resolved_auction is not None
                else None
            ),
            "last_round_summary": (
                dict(self.last_round_summary)
                if self.last_round_summary is not None
                else None
            ),
            "round_history": list(self.round_history),
            "finished": self.finished,
            "winner": self.winner,
            "winner_seat_ids": list(self.winner_seat_ids),
            "seq": self.seq,
            "status_text": self.status_text,
            "event_log": [dict(ev) for ev in self.event_log[-PUBLIC_EVENT_LIMIT:]],
        }
