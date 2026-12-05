from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Literal

LoveLetterPhase = Literal["playing", "round_end", "finished"]

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 3
MAX_EVENTS = 80

TARGET_TOKENS_BY_PLAYERS: dict[int, int] = {
    2: 5,
    3: 5,
    4: 4,
}

# Authentic 16-card Love Letter specification: value -> (name, count, desc)
CARD_SPECS: dict[int, tuple[str, int, str]] = {
    1: ("守卫", 5, "指定一名未受保护的对手并猜测其非守卫手牌，猜中即令其出局。"),
    2: ("牧师", 2, "秘密查看一名未受保护对手的手牌（仅你可见）。"),
    3: ("男爵", 2, "与一名未受保护的对手秘密比拼剩余手牌点数，较小者出局。"),
    4: ("侍女", 2, "直到你下回合开始前，免疫所有其他卡牌的效果。"),
    5: ("王子", 2, "指定任意未受保护的玩家（含自己）弃牌并重抽 1 张；弃公主则出局。"),
    6: ("国王", 1, "与一名未受保护的对手秘密交换彼此的手牌。"),
    7: ("女伯爵", 1, "若同时持有国王(6)或王子(5)则必须打出女伯爵；本身无额外效果。"),
    8: ("公主", 1, "若以任何方式打出或弃置公主，你立即在本轮出局。"),
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class LoveLetterCard:
    """One immutable card in the authentic 16-card Love Letter deck."""

    id: str
    value: int
    name: str
    desc: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "value": self.value,
            "name": self.name,
            "desc": self.desc,
        }


def build_love_letter_deck(round_num: int = 1) -> list[LoveLetterCard]:
    """Build the authentic 16-card Love Letter deck (values 1..8) with unique per-round IDs."""
    cards: list[LoveLetterCard] = []
    idx = 1
    for value in range(1, 9):
        name, count, desc = CARD_SPECS[value]
        for _ in range(count):
            cards.append(
                LoveLetterCard(
                    id=f"r{round_num}_ll_{idx:02d}",
                    value=value,
                    name=name,
                    desc=desc,
                )
            )
            idx += 1
    return cards


@dataclass(slots=True)
class LoveLetterSeat:
    """One seated player (human or AI) in a Love Letter match."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    tokens: int = 0
    alive: bool = True
    protected: bool = False
    hand: list[LoveLetterCard] = field(default_factory=list)
    discards: list[LoveLetterCard] = field(default_factory=list)
    last_action: str = ""


def _parse_seats(players: list[dict[str, Any]]) -> list[LoveLetterSeat]:
    if not isinstance(players, list) or not (
        MIN_PLAYERS <= len(players) <= MAX_PLAYERS
    ):
        raise ValueError(f"星穹密信需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[LoveLetterSeat] = []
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
            LoveLetterSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class LoveLetterGame:
    """Server-authoritative 2–4 player 《星穹密信》 (Love Letter) engine.

    Privacy invariants:
    - Other players' active hands are NEVER exposed in ``snapshot()``, ``events``,
      ``last_fx``, or ``summary``.
    - Priest peeks (``my_peek``) are STRICTLY isolated to the peeking seat only.
    - Baron winner's card and King swapped cards are NEVER revealed publicly.
    - Spectators (``viewer_number=None``) receive ``my_hand=[]``, ``my_peek=None``,
      ``must_play_countess=False``, ``valid_targets=[]``.
    """

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: list[dict[str, Any]],
        *,
        seed: int | None = None,
        target_tokens: int | None = None,
        **options: Any,
    ) -> None:
        _ = options
        self.game_type: str = "love_letter"
        self.seats: list[LoveLetterSeat] = _parse_seats(players)
        self._seat_map: dict[str, LoveLetterSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)

        default_tokens = TARGET_TOKENS_BY_PLAYERS[len(self.seats)]
        if target_tokens is None:
            self.target_tokens: int = default_tokens
        else:
            if not _is_strict_int(target_tokens) or not (1 <= int(target_tokens) <= 10):
                raise ValueError("目标信物数必须在 1 到 10 之间")
            self.target_tokens = int(target_tokens)

        self.phase: LoveLetterPhase = "playing"
        self.round: int = 0
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""
        self._winners: list[str] = []
        self.current_index: int = 0
        self._next_starter_index: int = 0

        self._deck: list[LoveLetterCard] = []
        self._burned_card: LoveLetterCard | None = None
        self.face_up_removed: list[LoveLetterCard] = []
        # Strictly per-viewer Priest peeks: peeker_seat_id -> peek dict
        self._peeks: dict[str, dict[str, Any]] = {}
        # Strictly per-AI private deduction memory: observer_seat_id -> {target_seat_id: value}
        self._ai_memory: dict[str, dict[str, int]] = {}

        self.round_summary: str = ""
        self.summary: str = ""
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        self._start_new_round(initial=True)

    # ------------------------------------------------------------------
    # Properties & Shared Contract Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat(self) -> LoveLetterSeat:
        return self.seats[self.current_index]

    @property
    def current_seat_id(self) -> str | None:
        if self.finished or self.phase != "playing":
            return None
        return self.seats[self.current_index].seat_id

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

    def _get_seat(self, seat_id: str) -> LoveLetterSeat:
        seat = self._seat_map.get(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(
        self, viewer_number: int | None
    ) -> LoveLetterSeat | None:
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

    def _must_play_countess(self, seat: LoveLetterSeat) -> bool:
        values = {c.value for c in seat.hand}
        return 7 in values and (5 in values or 6 in values)

    def _unprotected_opponents(self, seat: LoveLetterSeat) -> list[LoveLetterSeat]:
        return [
            other
            for other in self.seats
            if other.alive and not other.protected and other.seat_id != seat.seat_id
        ]

    def _forget_target_knowledge(self, target_seat_id: str) -> None:
        for mem in self._ai_memory.values():
            mem.pop(target_seat_id, None)

    def _start_new_round(self, *, initial: bool = False) -> dict[str, Any]:
        self.round += 1
        self.phase = "playing"
        self.round_summary = ""
        self._peeks.clear()
        self._ai_memory = {s.seat_id: {} for s in self.seats}

        deck = build_love_letter_deck(self.round)
        self._rng.shuffle(deck)
        # Authentic rule: 1 hidden burned card
        self._burned_card = deck.pop()
        # Authentic 2-player rule: 3 additional face-up removed cards
        if len(self.seats) == 2:
            self.face_up_removed = [deck.pop() for _ in range(3)]
        else:
            self.face_up_removed = []
        self._deck = deck

        for seat in self.seats:
            seat.alive = True
            seat.protected = False
            seat.hand = [self._deck.pop()]
            seat.discards = []
            seat.last_action = ""

        self.current_index = self._next_starter_index % len(self.seats)
        starter = self.seats[self.current_index]
        # Starter draws 2nd card to begin turn
        starter.hand.append(self._deck.pop())

        removed_note = (
            f"（已明置移除 {'、'.join(f'{c.name}{c.value}' for c in self.face_up_removed)}）"
            if self.face_up_removed
            else ""
        )
        self.summary = (
            f"第 {self.round} 轮星穹密信开始{removed_note}，轮到 {starter.name} 出牌"
        )
        if not initial:
            self._emit_fx(
                "ll_new_round",
                round=self.round,
                current_seat_id=starter.seat_id,
            )
        return self._record_event(
            {
                "kind": "start" if initial else "new_round",
                "round": self.round,
                "current_seat_id": starter.seat_id,
                "text": self.summary,
            }
        )

    def _resolve_round_end(self) -> dict[str, Any]:
        alive_seats = [s for s in self.seats if s.alive]
        if len(alive_seats) == 1:
            round_winners = [alive_seats[0]]
            detail = f"{alive_seats[0].name} 成为本轮唯一幸存者，赢得 1 枚好感信物！"
        else:
            # Showdown: highest hand value, tiebreaker = sum of discarded values
            def _score_key(seat: LoveLetterSeat) -> tuple[int, int]:
                hand_val = seat.hand[0].value if seat.hand else 0
                discard_sum = sum(c.value for c in seat.discards)
                return (hand_val, discard_sum)

            best_key = max(_score_key(s) for s in alive_seats)
            round_winners = [s for s in alive_seats if _score_key(s) == best_key]
            reveal_parts = [
                f"{s.name}({s.hand[0].name}{s.hand[0].value})"
                for s in alive_seats
                if s.hand
            ]
            win_names = "、".join(w.name for w in round_winners)
            detail = (
                f"牌库耗尽摊牌：{'、'.join(reveal_parts)} → "
                f"{win_names} 赢得本轮（+1 信物）！"
            )

        for w in round_winners:
            w.tokens += 1

        # Next round starts with the round winner
        first_winner_idx = self.seats.index(round_winners[0])
        self._next_starter_index = first_winner_idx
        self.round_summary = detail

        # Check overall match win
        reached = [s for s in self.seats if s.tokens >= self.target_tokens]
        if reached:
            max_tok = max(s.tokens for s in reached)
            match_winners = [s for s in reached if s.tokens == max_tok]
            self.finished = True
            self.phase = "finished"
            self._winners = [s.seat_id for s in match_winners]
            self.winner = match_winners[0].seat_id
            if len(match_winners) == 1:
                mw = match_winners[0]
                self.winner_label = (
                    f"{mw.name} 集齐 {mw.tokens} 枚信物，赢得星穹密信胜利！"
                )
            else:
                names = "、".join(mw.name for mw in match_winners)
                self.winner_label = f"{names} 并列集齐 {max_tok} 枚信物共同获胜！"
            self.summary = f"{detail} {self.winner_label}"
            self._emit_fx(
                "ll_win",
                winner=self.winner,
                winners=list(self._winners),
                round=self.round,
            )
            return self._record_event(
                {
                    "kind": "win",
                    "round": self.round,
                    "winner": self.winner,
                    "winners": list(self._winners),
                    "round_winners": [w.seat_id for w in round_winners],
                    "text": self.summary,
                }
            )

        self.phase = "round_end"
        self.summary = detail
        self._emit_fx(
            "ll_round_end",
            round=self.round,
            round_winners=[w.seat_id for w in round_winners],
        )
        return self._record_event(
            {
                "kind": "round_end",
                "round": self.round,
                "round_winners": [w.seat_id for w in round_winners],
                "text": detail,
            }
        )

    def _advance_to_next_turn(self) -> LoveLetterSeat:
        n = len(self.seats)
        for offset in range(1, n + 1):
            idx = (self.current_index + offset) % n
            candidate = self.seats[idx]
            if candidate.alive:
                self.current_index = idx
                candidate.protected = False
                candidate.hand.append(self._deck.pop())
                return candidate
        raise RuntimeError("未找到存活玩家推进回合")

    # ------------------------------------------------------------------
    # Player Actions
    # ------------------------------------------------------------------

    def apply_seat_action(
        self, seat_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Apply one authoritative Love Letter action for ``seat_id``."""
        if self.finished:
            raise ValueError("本局星穹密信已经结束")
        if not isinstance(payload, dict) or not payload:
            raise ValueError("操作参数必须是非空字典")

        seat = self._get_seat(seat_id)
        action = str(payload.get("action") or "").strip()

        if action == "next_round":
            if self.phase != "round_end":
                raise ValueError("当前不在轮间结算阶段，无法开始下一轮")
            return self._start_new_round(initial=False)

        if self.phase != "playing":
            raise ValueError("当前轮次已结算，请先点击开始下一轮")
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你出牌")
        if action != "play":
            raise ValueError(f"不支持的星穹密信操作：{action}")

        return self._action_play(seat, payload)

    def _action_play(
        self, seat: LoveLetterSeat, payload: dict[str, Any]
    ) -> dict[str, Any]:
        raw_val = payload.get("card_value")
        if not _is_strict_int(raw_val):
            raise ValueError("出牌必须指定有效的整数 card_value (1..8)")
        card_value = int(raw_val)
        if not (1 <= card_value <= 8):
            raise ValueError("卡牌点数必须在 1 到 8 之间")

        # Locate card in seat's hand
        card_idx = -1
        for idx, c in enumerate(seat.hand):
            if c.value == card_value:
                card_idx = idx
                break
        if card_idx < 0:
            raise ValueError(f"你的手牌中没有点数为 {card_value} 的牌")

        # Authentic Countess mandatory rule
        if self._must_play_countess(seat) and card_value != 7:
            raise ValueError("同时持有女伯爵(7)与国王(6)/王子(5)时，必须打出女伯爵！")

        target_raw = payload.get("target_seat_id")
        target_id = str(target_raw).strip() if target_raw is not None else ""
        guess_raw = payload.get("guess_value")

        unprotected_opps = self._unprotected_opponents(seat)
        unprotected_opp_ids = {s.seat_id for s in unprotected_opps}

        # Pre-validate target & guess BEFORE mutating state
        target_seat: LoveLetterSeat | None = None
        guess_value: int | None = None

        if card_value in (1, 2, 3, 6):
            if unprotected_opps:
                if not target_id:
                    raise ValueError(
                        f"打出{CARD_SPECS[card_value][0]}必须指定一名未受保护的对手"
                    )
                if target_id == seat.seat_id:
                    raise ValueError(
                        f"{CARD_SPECS[card_value][0]}不能指定自己作为目标"
                    )
                if target_id not in unprotected_opp_ids:
                    raise ValueError("指定目标无效（已出局或受侍女保护）")
                target_seat = self._seat_map[target_id]
                if card_value == 1:
                    if not _is_strict_int(guess_raw):
                        raise ValueError("打出守卫必须猜测目标的手牌点数（2..8）")
                    guess_value = int(guess_raw)
                    if not (2 <= guess_value <= 8):
                        raise ValueError("守卫只能猜测 2 到 8 点（不能猜守卫 1）")
            else:
                # All opponents protected by Handmaid: card fizzles harmlessly if no target given
                if target_id:
                    raise ValueError("目标玩家受侍女保护无法指定（全部对手受保护时无需选择目标）")
                target_seat = None
        elif card_value == 5:
            # Prince can target any alive unprotected seat, including self
            valid_prince_ids = unprotected_opp_ids | {seat.seat_id}
            if not target_id:
                if not unprotected_opps:
                    target_seat = seat
                else:
                    raise ValueError("打出王子必须指定一名未受保护的玩家（含自己）")
            else:
                if target_id not in valid_prince_ids:
                    raise ValueError("王子的指定目标无效（已出局或受侍女保护）")
                target_seat = self._seat_map[target_id]

        # Execute play: remove played card and put in seat's discards
        played_card = seat.hand.pop(card_idx)
        seat.discards.append(played_card)
        # Playing a card changes seat's hand -> invalidate other AIs' old memory of seat
        self._forget_target_knowledge(seat.seat_id)

        effect_text = ""
        fx_kind = "ll_play"
        fx_extra: dict[str, Any] = {}
        eliminated_seat_id: str | None = None

        if card_value == 8:
            # Princess: immediate self-elimination; remaining card is discarded face-up
            while seat.hand:
                seat.discards.append(seat.hand.pop(0))
            seat.alive = False
            eliminated_seat_id = seat.seat_id
            effect_text = f"{seat.name} 打出了公主(8)，立即出局！"
            fx_kind = "ll_eliminate"
            fx_extra = {"eliminated_seat_id": seat.seat_id}

        elif card_value == 7:
            effect_text = f"{seat.name} 打出女伯爵(7)"

        elif card_value == 4:
            seat.protected = True
            effect_text = f"{seat.name} 打出侍女(4)，获得一回合免疫保护"
            fx_kind = "ll_shield"

        elif card_value == 1:
            if target_seat is None:
                effect_text = f"{seat.name} 打出守卫(1)，但所有对手均受侍女保护，效果落空"
            else:
                assert guess_value is not None
                guess_name = CARD_SPECS[guess_value][0]
                if target_seat.hand and target_seat.hand[0].value == guess_value:
                    revealed = target_seat.hand.pop(0)
                    target_seat.discards.append(revealed)
                    target_seat.alive = False
                    eliminated_seat_id = target_seat.seat_id
                    self._forget_target_knowledge(target_seat.seat_id)
                    effect_text = (
                        f"{seat.name} 打出守卫(1) 精准猜中 {target_seat.name} "
                        f"持有 {guess_name}({guess_value})，{target_seat.name} 出局！"
                    )
                    fx_kind = "ll_eliminate"
                    fx_extra = {
                        "target_seat_id": target_seat.seat_id,
                        "eliminated_seat_id": target_seat.seat_id,
                        "guess_value": guess_value,
                        "hit": True,
                    }
                else:
                    effect_text = (
                        f"{seat.name} 打出守卫(1) 猜测 {target_seat.name} "
                        f"是 {guess_name}({guess_value})，未猜中"
                    )
                    fx_extra = {
                        "target_seat_id": target_seat.seat_id,
                        "guess_value": guess_value,
                        "hit": False,
                    }

        elif card_value == 2:
            if target_seat is None:
                effect_text = f"{seat.name} 打出牧师(2)，但所有对手均受侍女保护，效果落空"
            else:
                # STRICT PRIVACY: store peek ONLY in self._peeks[seat.seat_id]
                peeked = target_seat.hand[0]
                self._peeks[seat.seat_id] = {
                    "seat_id": target_seat.seat_id,
                    "seat_name": target_seat.name,
                    "card": peeked.as_dict(),
                    "round": self.round,
                }
                if seat.is_ai:
                    self._ai_memory.setdefault(seat.seat_id, {})[
                        target_seat.seat_id
                    ] = peeked.value
                effect_text = f"{seat.name} 打出牧师(2)，秘密查看了 {target_seat.name} 的手牌"
                fx_kind = "ll_peek"
                fx_extra = {"target_seat_id": target_seat.seat_id}

        elif card_value == 3:
            if target_seat is None:
                effect_text = f"{seat.name} 打出男爵(3)，但所有对手均受侍女保护，效果落空"
            else:
                my_val = seat.hand[0].value
                opp_val = target_seat.hand[0].value
                if my_val > opp_val:
                    loser_card = target_seat.hand.pop(0)
                    target_seat.discards.append(loser_card)
                    target_seat.alive = False
                    eliminated_seat_id = target_seat.seat_id
                    self._forget_target_knowledge(target_seat.seat_id)
                    effect_text = (
                        f"{seat.name} 对 {target_seat.name} 打出男爵(3) 比拼，"
                        f"{target_seat.name}（{loser_card.name}{loser_card.value}）点数较小出局！"
                    )
                    fx_kind = "ll_eliminate"
                    fx_extra = {
                        "target_seat_id": target_seat.seat_id,
                        "eliminated_seat_id": target_seat.seat_id,
                    }
                elif opp_val > my_val:
                    loser_card = seat.hand.pop(0)
                    seat.discards.append(loser_card)
                    seat.alive = False
                    eliminated_seat_id = seat.seat_id
                    effect_text = (
                        f"{seat.name} 对 {target_seat.name} 打出男爵(3) 比拼，"
                        f"{seat.name}（{loser_card.name}{loser_card.value}）点数较小出局！"
                    )
                    fx_kind = "ll_eliminate"
                    fx_extra = {
                        "target_seat_id": target_seat.seat_id,
                        "eliminated_seat_id": seat.seat_id,
                    }
                else:
                    # Tie: NEVER reveal either card publicly!
                    # Both players privately learn they hold identical card values
                    if seat.is_ai:
                        self._ai_memory.setdefault(seat.seat_id, {})[
                            target_seat.seat_id
                        ] = my_val
                    if target_seat.is_ai:
                        self._ai_memory.setdefault(target_seat.seat_id, {})[
                            seat.seat_id
                        ] = opp_val
                    effect_text = (
                        f"{seat.name} 与 {target_seat.name} 男爵(3) 秘密比拼点数相同，平安无事"
                    )
                    fx_extra = {"target_seat_id": target_seat.seat_id, "tie": True}

        elif card_value == 5:
            assert target_seat is not None
            discarded = target_seat.hand.pop(0)
            target_seat.discards.append(discarded)
            self._forget_target_knowledge(target_seat.seat_id)
            target_label = "自己" if target_seat.seat_id == seat.seat_id else target_seat.name
            if discarded.value == 8:
                target_seat.alive = False
                eliminated_seat_id = target_seat.seat_id
                effect_text = (
                    f"{seat.name} 对 {target_label} 打出王子(5)，"
                    f"{target_seat.name} 被迫弃置公主(8)立即出局！"
                )
                fx_kind = "ll_eliminate"
                fx_extra = {
                    "target_seat_id": target_seat.seat_id,
                    "eliminated_seat_id": target_seat.seat_id,
                    "discarded_value": 8,
                }
            else:
                if self._deck:
                    target_seat.hand.append(self._deck.pop())
                elif self._burned_card is not None:
                    target_seat.hand.append(self._burned_card)
                    self._burned_card = None
                effect_text = (
                    f"{seat.name} 对 {target_label} 打出王子(5)，"
                    f"弃置 {discarded.name}({discarded.value}) 并重抽 1 张牌"
                )
                fx_extra = {
                    "target_seat_id": target_seat.seat_id,
                    "discarded_value": discarded.value,
                }

        elif card_value == 6:
            if target_seat is None:
                effect_text = f"{seat.name} 打出国王(6)，但所有对手均受侍女保护，效果落空"
            else:
                my_given = seat.hand[0].value
                opp_given = target_seat.hand[0].value
                seat.hand, target_seat.hand = target_seat.hand, seat.hand
                self._forget_target_knowledge(target_seat.seat_id)
                if seat.is_ai:
                    self._ai_memory.setdefault(seat.seat_id, {})[
                        target_seat.seat_id
                    ] = my_given
                if target_seat.is_ai:
                    self._ai_memory.setdefault(target_seat.seat_id, {})[
                        seat.seat_id
                    ] = opp_given
                effect_text = f"{seat.name} 打出国王(6)，与 {target_seat.name} 秘密交换了手牌"
                fx_kind = "ll_swap"
                fx_extra = {"target_seat_id": target_seat.seat_id}

        seat.last_action = effect_text
        self._emit_fx(
            fx_kind,
            seat_id=seat.seat_id,
            card=played_card.as_dict(),
            **fx_extra,
        )
        play_event = self._record_event(
            {
                "kind": "play",
                "round": self.round,
                "seat_id": seat.seat_id,
                "card": played_card.as_dict(),
                "eliminated_seat_id": eliminated_seat_id,
                "text": effect_text,
            }
        )

        # Check round end condition: <=1 alive OR deck exhausted
        alive_count = sum(1 for s in self.seats if s.alive)
        if alive_count <= 1 or len(self._deck) == 0:
            self._resolve_round_end()
            return play_event

        next_seat = self._advance_to_next_turn()
        self.summary = f"{effect_text}，轮到 {next_seat.name} 出牌"
        return play_event

    # ------------------------------------------------------------------
    # Smart Deduction 0-Token AI (Zero-Cheating)
    # ------------------------------------------------------------------

    def _ai_unseen_counts(self, seat: LoveLetterSeat) -> dict[int, int]:
        counts = {val: CARD_SPECS[val][1] for val in range(1, 9)}
        for c in self.face_up_removed:
            counts[c.value] = max(0, counts[c.value] - 1)
        for s in self.seats:
            for c in s.discards:
                counts[c.value] = max(0, counts[c.value] - 1)
        for c in seat.hand:
            counts[c.value] = max(0, counts[c.value] - 1)
        return counts

    def _ai_best_guard_guess(self, seat: LoveLetterSeat) -> int:
        unseen = self._ai_unseen_counts(seat)
        candidates = [(val, cnt) for val, cnt in unseen.items() if val >= 2 and cnt > 0]
        if not candidates:
            return self._rng.randint(2, 8)
        # Prefer higher unseen frequency, slightly favoring dangerous high-value cards
        best_val = max(
            candidates,
            key=lambda item: (
                item[1] * 10.0 + item[0] * 0.45 + self._rng.random() * 1.2
            ),
        )[0]
        return best_val

    def _ai_choose_move(self, seat: LoveLetterSeat) -> dict[str, Any]:
        assert len(seat.hand) == 2
        c0, c1 = seat.hand[0], seat.hand[1]
        unprotected_opps = self._unprotected_opponents(seat)
        known = self._ai_memory.get(seat.seat_id, {})

        # 1. Countess mandatory rule
        if self._must_play_countess(seat):
            return {"action": "play", "card_value": 7}

        # Filter out Princess (never voluntarily self-destruct unless impossible)
        options: list[tuple[LoveLetterCard, LoveLetterCard]] = []
        if c0.value != 8:
            options.append((c0, c1))
        if c1.value != 8 and c1.value != c0.value:
            options.append((c1, c0))
        if not options:
            options.append((c0, c1))

        best_score = -1e9
        best_payload: dict[str, Any] = {"action": "play", "card_value": options[0][0].value}

        for play_card, keep_card in options:
            val = play_card.value
            if val == 1:  # Guard
                if not unprotected_opps:
                    score = 18.0 + keep_card.value * 0.8
                    payload: dict[str, Any] = {"action": "play", "card_value": 1}
                else:
                    # Check for guaranteed kill from memory!
                    known_kill = next(
                        (
                            opp
                            for opp in unprotected_opps
                            if known.get(opp.seat_id, 0) >= 2
                        ),
                        None,
                    )
                    if known_kill is not None:
                        score = 150.0
                        payload = {
                            "action": "play",
                            "card_value": 1,
                            "target_seat_id": known_kill.seat_id,
                            "guess_value": known[known_kill.seat_id],
                        }
                    else:
                        target = self._rng.choice(unprotected_opps)
                        guess = self._ai_best_guard_guess(seat)
                        score = 52.0 + keep_card.value * 1.5
                        payload = {
                            "action": "play",
                            "card_value": 1,
                            "target_seat_id": target.seat_id,
                            "guess_value": guess,
                        }
            elif val == 2:  # Priest
                if not unprotected_opps:
                    score = 14.0
                    payload = {"action": "play", "card_value": 2}
                else:
                    unknown_opps = [
                        opp for opp in unprotected_opps if opp.seat_id not in known
                    ]
                    target = (
                        self._rng.choice(unknown_opps)
                        if unknown_opps
                        else self._rng.choice(unprotected_opps)
                    )
                    score = 58.0 if unknown_opps else 30.0
                    payload = {
                        "action": "play",
                        "card_value": 2,
                        "target_seat_id": target.seat_id,
                    }
            elif val == 3:  # Baron
                if not unprotected_opps:
                    score = 16.0
                    payload = {"action": "play", "card_value": 3}
                else:
                    # Check if we know someone with strictly smaller card
                    beatable = [
                        opp
                        for opp in unprotected_opps
                        if opp.seat_id in known and known[opp.seat_id] < keep_card.value
                    ]
                    if beatable:
                        target = min(beatable, key=lambda o: known[o.seat_id])
                        score = 135.0
                        payload = {
                            "action": "play",
                            "card_value": 3,
                            "target_seat_id": target.seat_id,
                        }
                    else:
                        safe_opps = [
                            opp
                            for opp in unprotected_opps
                            if opp.seat_id not in known
                            or known[opp.seat_id] <= keep_card.value
                        ]
                        target = (
                            self._rng.choice(safe_opps)
                            if safe_opps
                            else self._rng.choice(unprotected_opps)
                        )
                        if keep_card.value >= 7:
                            score = 88.0
                        elif keep_card.value >= 5:
                            score = 56.0
                        elif keep_card.value == 4:
                            score = 32.0
                        else:
                            score = 5.0
                        payload = {
                            "action": "play",
                            "card_value": 3,
                            "target_seat_id": target.seat_id,
                        }
            elif val == 4:  # Handmaid
                # Great protective move, especially when holding high value card
                score = 64.0 + (12.0 if keep_card.value >= 6 else 0.0)
                payload = {"action": "play", "card_value": 4}
            elif val == 5:  # Prince
                princess_opp = next(
                    (opp for opp in unprotected_opps if known.get(opp.seat_id) == 8),
                    None,
                )
                if princess_opp is not None:
                    score = 160.0
                    payload = {
                        "action": "play",
                        "card_value": 5,
                        "target_seat_id": princess_opp.seat_id,
                    }
                elif unprotected_opps:
                    high_opp = max(
                        unprotected_opps,
                        key=lambda o: (known.get(o.seat_id, 4), self._rng.random()),
                    )
                    score = 46.0 + (10.0 if known.get(high_opp.seat_id, 0) >= 6 else 0.0)
                    payload = {
                        "action": "play",
                        "card_value": 5,
                        "target_seat_id": high_opp.seat_id,
                    }
                else:
                    # Must self-target! Avoid if holding Princess!
                    score = -200.0 if keep_card.value == 8 else 28.0
                    payload = {
                        "action": "play",
                        "card_value": 5,
                        "target_seat_id": seat.seat_id,
                    }
            elif val == 6:  # King
                if not unprotected_opps:
                    score = 10.0
                    payload = {"action": "play", "card_value": 6}
                else:
                    better_opp = [
                        opp
                        for opp in unprotected_opps
                        if known.get(opp.seat_id, 0) > keep_card.value
                    ]
                    if better_opp:
                        target = max(better_opp, key=lambda o: known[o.seat_id])
                        score = 82.0
                    else:
                        target = self._rng.choice(unprotected_opps)
                        score = 48.0 if keep_card.value <= 3 else (12.0 if keep_card.value <= 6 else -30.0)
                    payload = {
                        "action": "play",
                        "card_value": 6,
                        "target_seat_id": target.seat_id,
                    }
            elif val == 7:  # Countess
                score = 34.0
                payload = {"action": "play", "card_value": 7}
            else:  # Princess (8)
                score = -999.0
                payload = {"action": "play", "card_value": 8}

            score += self._rng.random() * 2.5
            if score > best_score:
                best_score = score
                best_payload = payload

        return best_payload

    def step_ai_turn(self) -> dict[str, Any] | None:
        """Execute ONE smart AI move if an AI seat can act, else return None."""
        if self.finished:
            return None

        if self.phase == "round_end":
            # In all-AI rooms, auto-advance to next round; with humans, wait for human click
            if all(s.is_ai for s in self.seats):
                return self.apply_seat_action(
                    self.seats[0].seat_id, {"action": "next_round"}
                )
            return None

        seat = self.current_seat
        if not seat.is_ai:
            return None

        move = self._ai_choose_move(seat)
        return self.apply_seat_action(seat.seat_id, move)

    # ------------------------------------------------------------------
    # Zero-Leakage Snapshot
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot with strict Priest-peek & hand privacy."""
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
                    "is_current": (
                        not self.finished
                        and self.phase == "playing"
                        and seat.seat_id == active_seat_id
                    ),
                    "last_action": seat.last_action,
                    "alive": seat.alive,
                    "protected": seat.protected,
                    "tokens": seat.tokens,
                    "hand_count": len(seat.hand),
                    "discards": [c.as_dict() for c in seat.discards],
                }
            )

        if viewer_seat is not None:
            my_hand = [c.as_dict() for c in viewer_seat.hand]
            raw_peek = self._peeks.get(viewer_seat.seat_id)
            my_peek = (
                {
                    "seat_id": raw_peek["seat_id"],
                    "seat_name": raw_peek["seat_name"],
                    "card": dict(raw_peek["card"]),
                    "round": raw_peek["round"],
                }
                if raw_peek is not None
                else None
            )
            if self.phase == "playing" and viewer_seat.seat_id == active_seat_id:
                can_act = True
                must_countess = self._must_play_countess(viewer_seat)
                opp_ids = [s.seat_id for s in self._unprotected_opponents(viewer_seat)]
                holds_prince = any(c.value == 5 for c in viewer_seat.hand)
                if holds_prince and not must_countess:
                    valid_targets = [*opp_ids, viewer_seat.seat_id]
                else:
                    valid_targets = opp_ids
            elif self.phase == "round_end":
                can_act = True
                must_countess = False
                valid_targets = []
            else:
                can_act = False
                must_countess = False
                valid_targets = []
        else:
            my_hand = []
            my_peek = None
            can_act = False
            must_countess = False
            valid_targets = []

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
            "target_tokens": self.target_tokens,
            "deck_count": len(self._deck),
            "face_up_removed": [c.as_dict() for c in self.face_up_removed],
            "my_hand": my_hand,
            "my_peek": my_peek,
            "must_play_countess": must_countess,
            "valid_targets": valid_targets,
            "round_summary": self.round_summary,
        }
