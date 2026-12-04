from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Literal

UnoColor = Literal["red", "yellow", "green", "blue"]
UnoCardColor = Literal["red", "yellow", "green", "blue", "wild"]
UnoPhase = Literal["playing", "finished"]

UNO_COLORS: tuple[UnoColor, ...] = ("red", "yellow", "green", "blue")
UNO_COLOR_SET: frozenset[str] = frozenset(UNO_COLORS)
UNO_NUMBER_VALUES: tuple[str, ...] = (
    "0",
    "1",
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8",
    "9",
)
UNO_ACTION_VALUES: tuple[str, ...] = ("skip", "reverse", "draw2")
UNO_WILD_VALUES: tuple[str, ...] = ("wild", "wild4")

COLOR_LABELS_ZH: dict[str, str] = {
    "red": "红",
    "yellow": "黄",
    "green": "绿",
    "blue": "蓝",
    "wild": "万用",
}
VALUE_LABELS_ZH: dict[str, str] = {
    "skip": "跳过",
    "reverse": "反转",
    "draw2": "+2",
    "wild": "变色",
    "wild4": "+4",
}

MIN_PLAYERS = 2
MAX_PLAYERS = 6
MAX_EVENTS = 80
AI_UNO_CALL_RATE = 0.82
AI_CATCH_RATE = 0.45


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class UnoCard:
    """One immutable card in the 108-card UNO deck."""

    id: str
    color: UnoCardColor
    value: str

    def as_dict(self) -> dict[str, str]:
        return {"id": self.id, "color": self.color, "value": self.value}

    def label_zh(self) -> str:
        color_label = COLOR_LABELS_ZH.get(self.color, self.color)
        val_label = VALUE_LABELS_ZH.get(self.value, self.value)
        return f"{color_label}{val_label}"


def build_uno_deck() -> list[UnoCard]:
    """Build the authentic 108-card UNO deck with unique card IDs."""
    cards: list[UnoCard] = []
    idx = 1

    def _add(color: UnoCardColor, value: str) -> None:
        nonlocal idx
        cards.append(UnoCard(id=f"c{idx:03d}", color=color, value=value))
        idx += 1

    for color in UNO_COLORS:
        _add(color, "0")
        for num in UNO_NUMBER_VALUES[1:]:
            _add(color, num)
            _add(color, num)
        for action in UNO_ACTION_VALUES:
            _add(color, action)
            _add(color, action)

    for _ in range(4):
        _add("wild", "wild")
    for _ in range(4):
        _add("wild", "wild4")

    return cards


@dataclass(slots=True)
class UnoSeat:
    """One seated player (human or AI) in a UNO match."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    hand: list[UnoCard] = field(default_factory=list)
    uno_called: bool = False
    last_action: str = ""


def _parse_seats(players: list[dict[str, Any]]) -> list[UnoSeat]:
    if not isinstance(players, list) or not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"霓虹 UNO 需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[UnoSeat] = []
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
            UnoSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class UnoGame:
    """Server-authoritative 2–6 player 《霓虹 UNO》 engine.

    Privacy invariants:
    - Other players' hands are NEVER exposed in ``snapshot()`` or ``events`` / ``last_fx``.
    - Spectators (``viewer_number=None``) receive ``my_hand=[]`` and ``playable_card_ids=[]``.
    - ``drawn_playable_card_id`` is exposed ONLY to the active viewer seat.
    """

    def __init__(
        self,
        players: list[dict[str, Any]],
        *,
        stack_draw: bool = True,
        starting_hand: int = 7,
        seed: int | None = None,
    ) -> None:
        if not _is_strict_int(starting_hand) or not (1 <= starting_hand <= 10):
            raise ValueError("初始手牌数必须在 1 到 10 之间")

        self.seats: list[UnoSeat] = _parse_seats(players)
        self._seat_map: dict[str, UnoSeat] = {s.seat_id: s for s in self.seats}
        self.stack_draw: bool = bool(stack_draw)
        self.starting_hand: int = int(starting_hand)
        self._rng: random.Random = random.Random(seed)

        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""
        self.phase: UnoPhase = "playing"
        self.round: int = 1
        self.seq: int = 0
        self._turn_steps: int = 0

        self.direction: Literal[1, -1] = 1
        self.current_index: int = 0
        self.pending_draw: int = 0
        self._pending_draw_type: str = ""
        self.drawn_playable_card_id: str | None = None

        self.draw_pile: list[UnoCard] = build_uno_deck()
        self._rng.shuffle(self.draw_pile)
        self.discard_pile: list[UnoCard] = []

        # Deal initial hands round-robin
        for _ in range(self.starting_hand):
            for seat in self.seats:
                seat.hand.append(self.draw_pile.pop())

        # Opening flip MUST be a number card (never Wild / Wild+4 / action)
        skipped_openers: list[UnoCard] = []
        opening_card: UnoCard | None = None
        while self.draw_pile:
            candidate = self.draw_pile.pop()
            if candidate.color != "wild" and candidate.value in UNO_NUMBER_VALUES:
                opening_card = candidate
                break
            skipped_openers.append(candidate)
        if opening_card is None:
            raise RuntimeError("牌堆中未找到有效数字起始牌")
        if skipped_openers:
            self.draw_pile.extend(skipped_openers)
            self._rng.shuffle(self.draw_pile)

        self.discard_pile.append(opening_card)
        self.active_color: UnoColor = opening_card.color  # type: ignore[assignment]

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        first_seat = self.seats[self.current_index]
        self.summary: str = (
            f"开局翻牌 {opening_card.label_zh()}，轮到 {first_seat.name} 出牌"
        )
        self._record_event(
            {
                "kind": "start",
                "top_card": opening_card.as_dict(),
                "active_color": self.active_color,
                "current_seat_id": first_seat.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Properties & Shared Contract Helpers
    # ------------------------------------------------------------------

    @property
    def top_card(self) -> UnoCard:
        return self.discard_pile[-1]

    @property
    def current_seat(self) -> UnoSeat:
        return self.seats[self.current_index]

    @property
    def current_seat_id(self) -> str:
        return "" if self.finished else self.seats[self.current_index].seat_id

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished or not self.winner:
            return []
        seat = self._seat_map.get(self.winner)
        if seat is None or seat.visitor_number is None:
            return []
        return [seat.visitor_number]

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

    def _get_seat(self, seat_id: str) -> UnoSeat:
        seat = self._seat_map.get(seat_id)
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(self, viewer_number: int | None) -> UnoSeat | None:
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

    def _reshuffle_if_needed(self) -> bool:
        if self.draw_pile:
            return True
        if len(self.discard_pile) <= 1:
            return False
        top = self.discard_pile[-1]
        recycled = self.discard_pile[:-1]
        self._rng.shuffle(recycled)
        self.draw_pile = recycled
        self.discard_pile = [top]
        self._record_event(
            {
                "kind": "reshuffle",
                "draw_pile_count": len(self.draw_pile),
                "text": f"牌堆耗尽，已将弃牌堆 {len(self.draw_pile)} 张牌重新洗入抽牌堆",
            }
        )
        return True

    def _draw_one(self) -> UnoCard | None:
        if not self._reshuffle_if_needed():
            return None
        return self.draw_pile.pop()

    def _is_card_playable(self, card: UnoCard, *, ignore_drawn_lock: bool = False) -> bool:
        if self.finished:
            return False
        if not ignore_drawn_lock and self.drawn_playable_card_id is not None:
            return card.id == self.drawn_playable_card_id
        if self.pending_draw > 0:
            if not self.stack_draw:
                return False
            if self._pending_draw_type == "draw2":
                return card.value in {"draw2", "wild4"}
            if self._pending_draw_type == "wild4":
                return card.value == "wild4"
            return False
        if card.color == "wild":
            return True
        return card.color == self.active_color or card.value == self.top_card.value

    def _playable_card_ids_for(self, seat: UnoSeat) -> list[str]:
        if self.finished or seat.seat_id != self.current_seat_id:
            return []
        return [card.id for card in seat.hand if self._is_card_playable(card)]

    def _can_call_uno(self, seat: UnoSeat) -> bool:
        if self.finished or seat.uno_called:
            return False
        if len(seat.hand) == 1:
            return True
        if len(seat.hand) == 2 and seat.seat_id == self.current_seat_id:
            return bool(self._playable_card_ids_for(seat))
        return False

    def _advance_turn(self, steps: int = 1) -> UnoSeat:
        n = len(self.seats)
        self.current_index = (self.current_index + self.direction * steps) % n
        self._turn_steps += 1
        self.round = 1 + (self._turn_steps // n)
        return self.seats[self.current_index]

    def _peek_seat(self, steps: int = 1) -> UnoSeat:
        n = len(self.seats)
        return self.seats[(self.current_index + self.direction * steps) % n]

    # ------------------------------------------------------------------
    # Player Actions
    # ------------------------------------------------------------------

    def play_card(
        self,
        seat_id: str,
        card_id: str,
        chosen_color: str = "",
    ) -> dict[str, Any]:
        """Play one legal card from the active seat's hand."""
        if self.finished:
            raise ValueError("本局 UNO 已经结束")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你出牌")

        card_index = -1
        for idx, candidate in enumerate(seat.hand):
            if candidate.id == card_id:
                card_index = idx
                break
        if card_index < 0:
            raise ValueError("你的手牌中不存在这张牌")

        card = seat.hand[card_index]
        if not self._is_card_playable(card):
            if self.drawn_playable_card_id is not None:
                raise ValueError("刚摸到可打出的牌，只能选择打出该牌或跳过回合")
            if self.pending_draw > 0:
                if self.stack_draw:
                    raise ValueError(
                        f"当前有 +{self.pending_draw} 罚抽，需叠加同级或更高罚抽牌，或选择摸牌承接"
                    )
                raise ValueError(f"当前有 +{self.pending_draw} 罚抽，必须先摸牌承接")
            raise ValueError("该牌与当前桌面颜色或牌面不匹配，无法打出")

        if card.color == "wild":
            if chosen_color not in UNO_COLOR_SET:
                raise ValueError("打出万用牌必须指定红/黄/绿/蓝其中一种颜色")
            new_color: UnoColor = chosen_color  # type: ignore[assignment]
        else:
            new_color = card.color

        # Execute play
        seat.hand.pop(card_index)
        self.discard_pile.append(card)
        self.active_color = new_color
        self.drawn_playable_card_id = None

        if len(seat.hand) > 1:
            seat.uno_called = False

        color_zh = COLOR_LABELS_ZH[new_color]
        card_text = card.label_zh()
        if card.color == "wild":
            seat.last_action = f"打出 {card_text} → 变色为{color_zh}"
        else:
            seat.last_action = f"打出 {card_text}"

        # Immediate victory check
        if len(seat.hand) == 0:
            self.finished = True
            self.phase = "finished"
            self.winner = seat.seat_id
            self.winner_label = f"{seat.name} 率先清空手牌！"
            self.pending_draw = 0
            self._pending_draw_type = ""
            self.summary = self.winner_label
            self._emit_fx(
                "uno_win",
                seat_id=seat.seat_id,
                name=seat.name,
                card=card.as_dict(),
                active_color=self.active_color,
            )
            return self._record_event(
                {
                    "kind": "win",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "card": card.as_dict(),
                    "active_color": self.active_color,
                    "text": self.winner_label,
                }
            )

        # Card effects
        steps = 1
        skipped_seat_id = ""
        acted_as_skip = False
        fx_kind = "uno_play"
        fx_extra: dict[str, Any] = {}

        if card.value == "reverse":
            self.direction = -1 if self.direction == 1 else 1
            if len(self.seats) == 2:
                # Official 2-player UNO rule: Reverse acts as Skip
                steps = 2
                acted_as_skip = True
                skipped_seat_id = self._peek_seat(1).seat_id
            else:
                steps = 1
            fx_kind = "uno_reverse"
            fx_extra = {
                "direction": self.direction,
                "acted_as_skip": acted_as_skip,
                "skipped_seat_id": skipped_seat_id,
            }
        elif card.value == "skip":
            steps = 2
            skipped_seat_id = self._peek_seat(1).seat_id
            fx_kind = "uno_skip"
            fx_extra = {"skipped_seat_id": skipped_seat_id}
        elif card.value == "draw2":
            self.pending_draw += 2
            self._pending_draw_type = "draw2"
            steps = 1
            fx_kind = "uno_stack_add"
            fx_extra = {"delta": 2, "pending_draw": self.pending_draw}
        elif card.value == "wild4":
            self.pending_draw += 4
            self._pending_draw_type = "wild4"
            steps = 1
            fx_kind = "uno_wild4"
            fx_extra = {
                "chosen_color": new_color,
                "delta": 4,
                "pending_draw": self.pending_draw,
            }
        elif card.value == "wild":
            fx_kind = "uno_wild"
            fx_extra = {"chosen_color": new_color}

        next_seat = self._advance_turn(steps)
        if self.pending_draw > 0:
            self.summary = (
                f"{seat.name} 打出 {card_text}"
                + (f"（指定{color_zh}色）" if card.color == "wild" else "")
                + f"，罚抽叠加至 +{self.pending_draw}，轮到 {next_seat.name}"
            )
        elif card.value == "skip" or acted_as_skip:
            skipped_name = self._seat_map[skipped_seat_id].name
            self.summary = (
                f"{seat.name} 打出 {card_text}，跳过 {skipped_name}，轮到 {next_seat.name}"
            )
        elif card.value == "reverse":
            dir_text = "顺时针" if self.direction == 1 else "逆时针"
            self.summary = (
                f"{seat.name} 打出反转牌，方向改为{dir_text}，轮到 {next_seat.name}"
            )
        elif card.color == "wild":
            self.summary = (
                f"{seat.name} 打出变色牌指定{color_zh}色，轮到 {next_seat.name}"
            )
        else:
            self.summary = f"{seat.name} 打出 {card_text}，轮到 {next_seat.name}"

        self._emit_fx(
            fx_kind,
            seat_id=seat.seat_id,
            name=seat.name,
            card=card.as_dict(),
            active_color=self.active_color,
            next_seat_id=next_seat.seat_id,
            **fx_extra,
        )
        return self._record_event(
            {
                "kind": "play",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "card": card.as_dict(),
                "active_color": self.active_color,
                "direction": self.direction,
                "pending_draw": self.pending_draw,
                "hand_count": len(seat.hand),
                "uno_called": seat.uno_called,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def draw_card(self, seat_id: str) -> dict[str, Any]:
        """Draw either the stacked penalty bomb or 1 normal card."""
        if self.finished:
            raise ValueError("本局 UNO 已经结束")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你摸牌")
        if self.drawn_playable_card_id is not None:
            raise ValueError("你已摸到可打出的牌，请选择立即打出或跳过回合")

        if self.pending_draw > 0:
            penalty = self.pending_draw
            drawn_count = 0
            for _ in range(penalty):
                card = self._draw_one()
                if card is None:
                    break
                seat.hand.append(card)
                drawn_count += 1
            self.pending_draw = 0
            self._pending_draw_type = ""
            if len(seat.hand) > 1:
                seat.uno_called = False
            seat.last_action = f"承接罚抽 +{drawn_count}"
            next_seat = self._advance_turn(1)
            self.summary = (
                f"{seat.name} 承接罚抽摸了 {drawn_count} 张牌，轮到 {next_seat.name}"
            )
            self._emit_fx(
                "uno_stack_hit",
                seat_id=seat.seat_id,
                name=seat.name,
                count=drawn_count,
                next_seat_id=next_seat.seat_id,
            )
            return self._record_event(
                {
                    "kind": "stack_hit",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "count": drawn_count,
                    "hand_count": len(seat.hand),
                    "next_seat_id": next_seat.seat_id,
                    "text": self.summary,
                }
            )

        # Normal single-card draw
        drawn = self._draw_one()
        if drawn is None:
            seat.last_action = "牌堆已空，自动过牌"
            next_seat = self._advance_turn(1)
            self.summary = f"牌堆已无余牌，{seat.name} 跳过回合，轮到 {next_seat.name}"
            self._emit_fx(
                "uno_pass",
                seat_id=seat.seat_id,
                name=seat.name,
                next_seat_id=next_seat.seat_id,
            )
            return self._record_event(
                {
                    "kind": "pass",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "next_seat_id": next_seat.seat_id,
                    "text": self.summary,
                }
            )

        seat.hand.append(drawn)
        if len(seat.hand) > 1:
            seat.uno_called = False

        if self._is_card_playable(drawn, ignore_drawn_lock=True):
            self.drawn_playable_card_id = drawn.id
            seat.last_action = "摸 1 张牌（可立即打出）"
            self.summary = f"{seat.name} 摸了 1 张牌，正在决定是否立即打出"
            self._emit_fx(
                "uno_draw",
                seat_id=seat.seat_id,
                name=seat.name,
                count=1,
                playable=True,
            )
            return self._record_event(
                {
                    "kind": "draw",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "count": 1,
                    "playable": True,
                    "hand_count": len(seat.hand),
                    "next_seat_id": seat.seat_id,
                    "text": self.summary,
                }
            )

        seat.last_action = "摸 1 张牌"
        next_seat = self._advance_turn(1)
        self.summary = f"{seat.name} 摸了 1 张牌，轮到 {next_seat.name}"
        self._emit_fx(
            "uno_draw",
            seat_id=seat.seat_id,
            name=seat.name,
            count=1,
            playable=False,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "draw",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "count": 1,
                "playable": False,
                "hand_count": len(seat.hand),
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def pass_turn(self, seat_id: str) -> dict[str, Any]:
        """Pass after drawing a playable card instead of playing it immediately."""
        if self.finished:
            raise ValueError("本局 UNO 已经结束")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你操作")
        if self.drawn_playable_card_id is None:
            raise ValueError("只有刚摸到可打出的牌后才能选择跳过回合")

        self.drawn_playable_card_id = None
        seat.last_action = "保留摸牌并过牌"
        next_seat = self._advance_turn(1)
        self.summary = f"{seat.name} 保留了摸到的牌并过牌，轮到 {next_seat.name}"
        self._emit_fx(
            "uno_pass",
            seat_id=seat.seat_id,
            name=seat.name,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "pass",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "hand_count": len(seat.hand),
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def call_uno(self, seat_id: str) -> dict[str, Any]:
        """Declare UNO when holding 1 card or right before playing from 2 down to 1."""
        if self.finished:
            raise ValueError("本局 UNO 已经结束")
        seat = self._get_seat(seat_id)
        if seat.uno_called:
            raise ValueError("你已经喊过 UNO 了")
        if not self._can_call_uno(seat):
            raise ValueError("仅在剩余 1 张牌，或轮到你出牌且即将剩 1 张牌时才能喊 UNO")

        seat.uno_called = True
        seat.last_action = "大喊 UNO！"
        self.summary = f"{seat.name} 高声喊出 UNO！"
        self._emit_fx(
            "uno_call",
            seat_id=seat.seat_id,
            name=seat.name,
        )
        return self._record_event(
            {
                "kind": "uno_call",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "hand_count": len(seat.hand),
                "text": self.summary,
            }
        )

    def catch_uno(self, caller_seat_id: str, target_seat_id: str) -> dict[str, Any]:
        """Catch another player sitting on 1 card who forgot to call UNO (+2 penalty)."""
        if self.finished:
            raise ValueError("本局 UNO 已经结束")
        caller = self._get_seat(caller_seat_id)
        target = self._get_seat(target_seat_id)
        if caller.seat_id == target.seat_id:
            raise ValueError("不能举报自己忘喊 UNO")
        if len(target.hand) != 1 or target.uno_called:
            raise ValueError(f"{target.name} 当前不可被举报忘喊 UNO")

        drawn_count = 0
        for _ in range(2):
            card = self._draw_one()
            if card is None:
                break
            target.hand.append(card)
            drawn_count += 1
        target.uno_called = False
        caller.last_action = f"抓住 {target.name} 忘喊 UNO！"
        target.last_action = f"忘喊 UNO 被罚 +{drawn_count}"
        self.summary = (
            f"{caller.name} 抓到 {target.name} 忘喊 UNO，罚摸 {drawn_count} 张牌！"
        )
        self._emit_fx(
            "uno_catch",
            caller_seat_id=caller.seat_id,
            caller_name=caller.name,
            target_seat_id=target.seat_id,
            target_name=target.name,
            count=drawn_count,
        )
        return self._record_event(
            {
                "kind": "uno_catch",
                "caller_seat_id": caller.seat_id,
                "caller_name": caller.name,
                "target_seat_id": target.seat_id,
                "target_name": target.name,
                "count": drawn_count,
                "target_hand_count": len(target.hand),
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Smart 0-Token AI
    # ------------------------------------------------------------------

    def _pick_best_color(self, hand: list[UnoCard], exclude_id: str = "") -> UnoColor:
        counts: dict[UnoColor, int] = {c: 0 for c in UNO_COLORS}
        for card in hand:
            if card.id == exclude_id or card.color == "wild":
                continue
            counts[card.color] += 1
        best_count = max(counts.values())
        best_colors = [c for c, cnt in counts.items() if cnt == best_count]
        return self._rng.choice(best_colors)

    def _score_ai_card(self, seat: UnoSeat, card: UnoCard) -> float:
        next_seat = self._peek_seat(1)
        urgent = len(next_seat.hand) <= 2

        if self.pending_draw > 0:
            # Prefer stacking draw2 first to conserve wild4
            if card.value == "draw2":
                return 100.0
            if card.value == "wild4":
                return 80.0
            return 0.0

        # Count how many cards of each color the AI holds
        color_counts: dict[str, int] = {c: 0 for c in UNO_COLORS}
        for c in seat.hand:
            if c.color != "wild":
                color_counts[c.color] += 1

        if card.value == "draw2":
            return 78.0 if urgent else 58.0 + color_counts.get(card.color, 0) * 1.5
        if card.value == "skip":
            return 74.0 if urgent else 52.0 + color_counts.get(card.color, 0) * 1.5
        if card.value == "reverse":
            if len(self.seats) == 2:
                return 75.0 if urgent else 54.0
            return 64.0 if urgent else 48.0 + color_counts.get(card.color, 0) * 1.5
        if card.color != "wild":
            # Shed higher numbers and dominant colors first
            num_val = int(card.value) if card.value.isdigit() else 5
            return 30.0 + num_val * 1.2 + color_counts.get(card.color, 0) * 2.5
        if card.value == "wild4":
            return 76.0 if urgent else 16.0
        # Regular wild: save for emergencies unless hand is almost empty
        return 42.0 if len(seat.hand) <= 2 else 22.0

    def step_ai(self) -> dict[str, Any] | None:
        """Execute one smart AI turn if the active seat is AI. Returns None otherwise."""
        if self.finished:
            return None
        seat = self.current_seat
        if not seat.is_ai:
            return None

        # Opportunistically catch a vulnerable opponent who forgot UNO
        vulnerable = [
            other
            for other in self.seats
            if other.seat_id != seat.seat_id
            and len(other.hand) == 1
            and not other.uno_called
        ]
        if vulnerable and self._rng.random() < AI_CATCH_RATE:
            target = self._rng.choice(vulnerable)
            return self.catch_uno(seat.seat_id, target.seat_id)

        # If previously holding a drawn playable card, play it immediately
        if self.drawn_playable_card_id is not None:
            card = next(
                (c for c in seat.hand if c.id == self.drawn_playable_card_id),
                None,
            )
            if card is not None:
                chosen = (
                    self._pick_best_color(seat.hand, exclude_id=card.id)
                    if card.color == "wild"
                    else ""
                )
                return self.play_card(seat.seat_id, card.id, chosen_color=chosen)
            return self.pass_turn(seat.seat_id)

        playable = [c for c in seat.hand if self._is_card_playable(c)]
        if playable:
            best_card = max(
                playable,
                key=lambda c: (self._score_ai_card(seat, c), self._rng.random()),
            )
            # Call UNO ~82% of the time when dropping from 2 -> 1 card
            if (
                len(seat.hand) == 2
                and not seat.uno_called
                and self._rng.random() < AI_UNO_CALL_RATE
            ):
                self.call_uno(seat.seat_id)
            chosen = (
                self._pick_best_color(seat.hand, exclude_id=best_card.id)
                if best_card.color == "wild"
                else ""
            )
            return self.play_card(seat.seat_id, best_card.id, chosen_color=chosen)

        # No playable cards -> draw (or accept penalty)
        draw_event = self.draw_card(seat.seat_id)
        if not self.finished and self.drawn_playable_card_id is not None:
            drawn_card = next(
                (c for c in seat.hand if c.id == self.drawn_playable_card_id),
                None,
            )
            if drawn_card is not None:
                chosen = (
                    self._pick_best_color(seat.hand, exclude_id=drawn_card.id)
                    if drawn_card.color == "wild"
                    else ""
                )
                return self.play_card(
                    seat.seat_id, drawn_card.id, chosen_color=chosen
                )
        return draw_event

    # ------------------------------------------------------------------
    # Zero-Leakage Snapshot
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot with zero secret-hand leakage."""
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
                    "hand_count": len(seat.hand),
                    "uno_called": seat.uno_called,
                    "last_action": seat.last_action,
                    "is_current": (not self.finished and seat.seat_id == active_seat_id),
                }
            )

        if viewer_seat is not None:
            my_hand = [card.as_dict() for card in viewer_seat.hand]
            playable_ids = self._playable_card_ids_for(viewer_seat)
            drawn_playable = (
                self.drawn_playable_card_id
                if (not self.finished and viewer_seat.seat_id == active_seat_id)
                else None
            )
            can_pass = drawn_playable is not None
            can_call_uno = self._can_call_uno(viewer_seat)
        else:
            my_hand = []
            playable_ids = []
            drawn_playable = None
            can_pass = False
            can_call_uno = False

        catchable_ids = (
            [
                s.seat_id
                for s in self.seats
                if len(s.hand) == 1
                and not s.uno_called
                and s.seat_id != viewer_seat_id
            ]
            if not self.finished
            else []
        )

        return {
            "game_type": "uno",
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
            "top_card": self.top_card.as_dict(),
            "active_color": self.active_color,
            "direction": self.direction,
            "current_seat_id": active_seat_id,
            "pending_draw": self.pending_draw,
            "stack_draw": self.stack_draw,
            "draw_pile_count": len(self.draw_pile),
            "discard_pile_count": len(self.discard_pile),
            "my_hand": my_hand,
            "playable_card_ids": playable_ids,
            "drawn_playable_card_id": drawn_playable,
            "can_pass": can_pass,
            "can_call_uno": can_call_uno,
            "catchable_seat_ids": catchable_ids,
        }
