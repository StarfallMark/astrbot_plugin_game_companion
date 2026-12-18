"""Lost Cities (失落的城市) 2-player expedition card game engine for v0.20.0.

Authentic Reiner Knizia 2P Lost Cities rules:
- 60-card deck: 5 colors (yellow, blue, white, green, red) × [3 wagers (value 0) + values 2..10].
- 8 cards dealt to each player; 5 shared color discard piles; 44 cards in draw deck.
- 2-step turn structure (``phase`` = ``"play"`` -> ``"draw"``):
  1. Play a card to your own matching expedition (strictly ascending; wagers MUST precede
     all numbered cards) OR discard a card to the matching color discard pile.
  2. Draw 1 card from the draw deck OR top of any non-empty discard pile
     (STRICT rule: cannot re-draw the exact card you just discarded this turn!).
- Round ends immediately when the last card of the draw deck is drawn.
- Exact per-expedition scoring (only if started, i.e., >= 1 card):
  ``(sum_values - 20) * (1 + num_wagers) + (20 if len(cards) >= 8 else 0)``
- Configurable 1-round quick match or classic 3-round match (default 3 rounds).
- Smart EV-based AI evaluating expedition profitability, wager multiplier risk,
  ascending order preservation, and opponent-blocking discards.
- Strict zero-leak privacy in ``to_dict(viewer_id)`` and ``events``.
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, ClassVar, Literal

from .base import (
    DEFAULT_EVENT_LIMIT,
    is_strict_int,
    normalize_difficulty,
    push_event,
)

LostCitiesActor = Literal["human", "bot"]
ExpeditionColor = Literal["yellow", "blue", "white", "green", "red"]
LostCitiesPhase = Literal["play", "draw", "finished"]

EXPEDITION_COLORS: tuple[ExpeditionColor, ...] = (
    "yellow",
    "blue",
    "white",
    "green",
    "red",
)
COLOR_ORDER: dict[str, int] = {c: i for i, c in enumerate(EXPEDITION_COLORS)}
COLOR_SET: frozenset[str] = frozenset(EXPEDITION_COLORS)

COLOR_LABELS_ZH: dict[str, str] = {
    "yellow": "沙漠金",
    "blue": "深海蓝",
    "white": "雪峰白",
    "green": "雨林绿",
    "red": "火山红",
}

WAGERS_PER_COLOR = 3
NUMBER_VALUES: tuple[int, ...] = (2, 3, 4, 5, 6, 7, 8, 9, 10)
CARDS_PER_COLOR = WAGERS_PER_COLOR + len(NUMBER_VALUES)  # 12
TOTAL_CARDS = len(EXPEDITION_COLORS) * CARDS_PER_COLOR  # 60
HAND_SIZE = 8
EXPEDITION_COST = 20
LENGTH_BONUS_THRESHOLD = 8
LENGTH_BONUS_POINTS = 20
DEFAULT_TOTAL_ROUNDS = 3


def _opponent_of(actor: LostCitiesActor) -> LostCitiesActor:
    return "bot" if actor == "human" else "human"


@dataclass(frozen=True, slots=True)
class LostCitiesCard:
    """One immutable card in the 60-card Lost Cities deck."""

    id: str
    color: ExpeditionColor
    value: int  # 0 for wager/handshake, 2..10 for numbered expedition card
    is_wager: bool = False

    @property
    def label_zh(self) -> str:
        c_zh = COLOR_LABELS_ZH[self.color]
        return f"{c_zh}投资" if self.is_wager else f"{c_zh}{self.value}"

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "color": self.color,
            "value": self.value,
            "is_wager": self.is_wager,
            "label": self.label_zh,
        }


def build_lost_cities_deck() -> list[LostCitiesCard]:
    """Build the authentic 60-card Lost Cities deck."""
    cards: list[LostCitiesCard] = []
    for color in EXPEDITION_COLORS:
        for w in range(1, WAGERS_PER_COLOR + 1):
            cards.append(
                LostCitiesCard(
                    id=f"{color}_w{w}",
                    color=color,
                    value=0,
                    is_wager=True,
                )
            )
        for val in NUMBER_VALUES:
            cards.append(
                LostCitiesCard(
                    id=f"{color}_{val:02d}",
                    color=color,
                    value=val,
                    is_wager=False,
                )
            )
    return cards


def sort_hand(cards: Sequence[LostCitiesCard]) -> list[LostCitiesCard]:
    """Sort hand by color then value (wagers first within each color)."""
    return sorted(
        cards,
        key=lambda c: (COLOR_ORDER[c.color], c.value, c.id),
    )


def can_play_on_expedition(
    expedition: Sequence[LostCitiesCard], card: LostCitiesCard
) -> bool:
    """Return True iff ``card`` can legally be appended to ``expedition``."""
    if not expedition:
        return True
    top = expedition[-1]
    if card.is_wager:
        return top.is_wager
    return card.value > top.value


def score_expedition(cards: Sequence[LostCitiesCard]) -> dict[str, Any]:
    """Compute exact authentic Lost Cities score breakdown for one expedition column."""
    if not cards:
        return {
            "started": False,
            "count": 0,
            "wagers": 0,
            "sum_values": 0,
            "multiplier": 1,
            "bonus": 0,
            "score": 0,
        }
    wagers = sum(1 for c in cards if c.is_wager)
    sum_values = sum(c.value for c in cards)
    multiplier = 1 + wagers
    bonus = LENGTH_BONUS_POINTS if len(cards) >= LENGTH_BONUS_THRESHOLD else 0
    score = (sum_values - EXPEDITION_COST) * multiplier + bonus
    return {
        "started": True,
        "count": len(cards),
        "wagers": wagers,
        "sum_values": sum_values,
        "multiplier": multiplier,
        "bonus": bonus,
        "score": score,
    }


def score_all_expeditions(
    expeditions: Mapping[str, Sequence[LostCitiesCard]],
) -> tuple[int, dict[str, dict[str, Any]]]:
    """Return ``(round_total, breakdown_by_color)``."""
    breakdown: dict[str, dict[str, Any]] = {}
    total = 0
    for color in EXPEDITION_COLORS:
        info = score_expedition(expeditions[color])
        breakdown[color] = info
        total += info["score"]
    return total, breakdown


class LostCitiesGame:
    """Server-authoritative 2-player Lost Cities (失落的城市) duel engine."""

    GAME_TYPE: ClassVar[str] = "lost_cities"
    GAME_KIND: ClassVar[str] = "duel"
    TITLE_ZH: ClassVar[str] = "失落的城市"
    MIN_PLAYERS: ClassVar[int] = 1
    MAX_PLAYERS: ClassVar[int] = 2
    DEFAULT_PLAYERS: ClassVar[int] = 2
    SUPPORTS_SOLO: ClassVar[bool] = False
    SUPPORTS_COOP: ClassVar[bool] = False

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        clean_mode = str(mode or "duel").strip().lower()
        if clean_mode != "duel":
            raise ValueError(f"失落的城市仅支持 duel 对决模式，不支持：{mode}")

        self.difficulty: str = normalize_difficulty(difficulty)
        self.mode: str = "duel"
        self.seed: int | None = seed
        self._rng: random.Random = random.Random(seed)

        raw_rounds = kwargs.get("total_rounds")
        if raw_rounds is None:
            raw_rounds = kwargs.get("rounds")
        if raw_rounds is None:
            self.total_rounds: int = DEFAULT_TOTAL_ROUNDS
        else:
            if not is_strict_int(raw_rounds) or not (1 <= int(raw_rounds) <= 5):
                raise ValueError("total_rounds 必须为 1 至 5 的整数（经典为 3 轮，快速为 1 轮）")
            self.total_rounds = int(raw_rounds)

        raw_first = str(kwargs.get("first_player") or "human").strip().lower()
        first_actor: LostCitiesActor = "bot" if raw_first == "bot" else "human"

        self.round: int = 1
        self.match_scores: dict[LostCitiesActor, int] = {"human": 0, "bot": 0}
        self.round_history: list[dict[str, Any]] = []
        self.last_round_summary: dict[str, Any] | None = None

        self.deck: list[LostCitiesCard] = []
        self.hands: dict[LostCitiesActor, list[LostCitiesCard]] = {
            "human": [],
            "bot": [],
        }
        self.expeditions: dict[LostCitiesActor, dict[str, list[LostCitiesCard]]] = {
            "human": {c: [] for c in EXPEDITION_COLORS},
            "bot": {c: [] for c in EXPEDITION_COLORS},
        }
        self.discards: dict[str, list[LostCitiesCard]] = {
            c: [] for c in EXPEDITION_COLORS
        }

        self.last_discarded_card_id: str | None = None
        self.last_discarded_color: str | None = None
        self.consecutive_discard_draws: int = 0

        self.turn: LostCitiesActor = first_actor
        self._round_starter: LostCitiesActor = first_actor
        self.phase: LostCitiesPhase = "play"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.events: list[dict[str, Any]] = []
        self.status_text: str = ""

        self._setup_round(starter=first_actor)

    def _setup_round(self, *, starter: LostCitiesActor) -> None:
        self._round_starter = starter
        self.turn = starter
        self.phase = "play"
        self.last_discarded_card_id = None
        self.last_discarded_color = None
        self.consecutive_discard_draws = 0

        deck = build_lost_cities_deck()
        self._rng.shuffle(deck)
        self.hands = {
            "human": sort_hand([deck.pop() for _ in range(HAND_SIZE)]),
            "bot": sort_hand([deck.pop() for _ in range(HAND_SIZE)]),
        }
        self.deck = deck
        self.expeditions = {
            "human": {c: [] for c in EXPEDITION_COLORS},
            "bot": {c: [] for c in EXPEDITION_COLORS},
        }
        self.discards = {c: [] for c in EXPEDITION_COLORS}

        starter_zh = "你" if starter == "human" else "星灵对手"
        self.status_text = (
            f"第 {self.round}/{self.total_rounds} 轮探险启程！"
            f"轮到{starter_zh}出牌或弃牌"
        )
        push_event(
            self.events,
            "round_start",
            f"第 {self.round}/{self.total_rounds} 轮开始（牌堆 {len(self.deck)} 张），{starter_zh}先手",
            round=self.round,
            starter=starter,
            limit=DEFAULT_EVENT_LIMIT,
        )

    # ------------------------------------------------------------------
    # V20DuelProtocol methods
    # ------------------------------------------------------------------

    def is_bot_turn(self) -> bool:
        return (not self.finished) and self.turn == "bot"

    def _validate_actor(self, actor_id: str) -> LostCitiesActor:
        clean = str(actor_id or "").strip().lower()
        if clean not in {"human", "bot"}:
            raise ValueError(f"无效的行动方：{actor_id}")
        return clean  # type: ignore[return-value]

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004
        actor = self._validate_actor(actor_id)
        if self.finished:
            raise ValueError("对局已结束")

        action = str(payload.get("action") or "").strip().lower()
        if not action:
            raise ValueError("缺少 action 字段")

        if action == "resign":
            return self._handle_resign(actor)

        if actor != self.turn:
            raise ValueError("当前不是你的回合")

        if action in {"play_expedition", "play"}:
            return self._handle_play_expedition(actor, payload)
        if action == "discard":
            return self._handle_discard(actor, payload)
        if action == "draw_deck":
            return self._handle_draw_deck(actor)
        if action == "draw_discard":
            return self._handle_draw_discard(actor, payload)
        if action == "draw":
            source = str(payload.get("source") or "deck").strip().lower()
            if source == "deck":
                return self._handle_draw_deck(actor)
            if source == "discard":
                return self._handle_draw_discard(actor, payload)
            raise ValueError(f"无效的摸牌来源：{source}")

        raise ValueError(f"不支持的失落的城市操作：{action}")

    # ------------------------------------------------------------------
    # Step 1: Play Expedition or Discard
    # ------------------------------------------------------------------

    def _find_card_in_hand(
        self, actor: LostCitiesActor, card_id: Any
    ) -> LostCitiesCard:
        cid = str(card_id or "").strip()
        if not cid:
            raise ValueError("缺少 card_id")
        for card in self.hands[actor]:
            if card.id == cid:
                return card
        raise ValueError(f"手牌中不存在卡牌：{cid}")

    def _handle_play_expedition(
        self, actor: LostCitiesActor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "play":
            raise ValueError("本回合已完成出牌，请先摸牌")
        card = self._find_card_in_hand(actor, payload.get("card_id"))
        exp = self.expeditions[actor][card.color]
        if not can_play_on_expedition(exp, card):
            if card.is_wager:
                raise ValueError(
                    f"{COLOR_LABELS_ZH[card.color]}探险已打出数字牌，投资卡必须在数字牌之前打出"
                )
            raise ValueError(
                f"{COLOR_LABELS_ZH[card.color]}探险必须严格升序出牌（当前顶牌点数 {exp[-1].value}）"
            )

        self.hands[actor] = [c for c in self.hands[actor] if c.id != card.id]
        exp.append(card)
        self.last_discarded_card_id = None
        self.last_discarded_color = None
        self.phase = "draw"
        self.move_count += 1

        actor_zh = "你" if actor == "human" else "星灵对手"
        self.status_text = f"{actor_zh}向{COLOR_LABELS_ZH[card.color]}派出 {card.label_zh}，请摸 1 张牌"
        push_event(
            self.events,
            "play_expedition",
            f"{actor_zh}打出 {card.label_zh} 至探险列",
            actor=actor,
            card=card.as_dict(),
            limit=DEFAULT_EVENT_LIMIT,
        )
        return {
            "ok": True,
            "action": "play_expedition",
            "card": card.as_dict(),
            "phase": self.phase,
            "finished": False,
        }

    def _handle_discard(
        self, actor: LostCitiesActor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "play":
            raise ValueError("本回合已完成弃牌，请先摸牌")
        card = self._find_card_in_hand(actor, payload.get("card_id"))
        self.hands[actor] = [c for c in self.hands[actor] if c.id != card.id]
        self.discards[card.color].append(card)
        self.last_discarded_card_id = card.id
        self.last_discarded_color = card.color
        self.phase = "draw"
        self.move_count += 1

        actor_zh = "你" if actor == "human" else "星灵对手"
        self.status_text = f"{actor_zh}弃置了 {card.label_zh}，请摸 1 张牌（不可摸回刚弃的牌）"
        push_event(
            self.events,
            "discard",
            f"{actor_zh}弃置了 {card.label_zh}",
            actor=actor,
            card=card.as_dict(),
            limit=DEFAULT_EVENT_LIMIT,
        )
        return {
            "ok": True,
            "action": "discard",
            "card": card.as_dict(),
            "phase": self.phase,
            "finished": False,
        }

    # ------------------------------------------------------------------
    # Step 2: Draw from Deck or Discard Pile
    # ------------------------------------------------------------------

    def _handle_draw_deck(self, actor: LostCitiesActor) -> dict[str, Any]:
        if self.phase != "draw":
            raise ValueError("请先出牌或弃牌，再摸牌")
        if not self.deck:
            raise ValueError("牌堆已空")

        drawn = self.deck.pop()
        self.hands[actor] = sort_hand([*self.hands[actor], drawn])
        self.last_discarded_card_id = None
        self.last_discarded_color = None
        self.consecutive_discard_draws = 0
        self.move_count += 1

        actor_zh = "你" if actor == "human" else "星灵对手"
        # NEVER leak drawn card identity in public events!
        push_event(
            self.events,
            "draw_deck",
            f"{actor_zh}从牌堆摸了 1 张牌（牌堆余 {len(self.deck)} 张）",
            actor=actor,
            deck_count=len(self.deck),
            limit=DEFAULT_EVENT_LIMIT,
        )
        result: dict[str, Any] = {
            "ok": True,
            "action": "draw_deck",
            "deck_count": len(self.deck),
        }
        if actor == "human":
            result["drawn_card"] = drawn.as_dict()
        return self._after_draw(actor, result)

    def _handle_draw_discard(
        self, actor: LostCitiesActor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "draw":
            raise ValueError("请先出牌或弃牌，再摸牌")
        color = str(payload.get("color") or "").strip().lower()
        if color not in COLOR_SET:
            raise ValueError(f"无效的弃牌堆花色：{color}")
        pile = self.discards[color]
        if not pile:
            raise ValueError(f"{COLOR_LABELS_ZH[color]}弃牌堆为空")

        top_card = pile[-1]
        if (
            self.last_discarded_card_id is not None
            and top_card.id == self.last_discarded_card_id
        ):
            raise ValueError("不能立刻摸回本回合刚刚弃置的同一张牌")

        drawn = pile.pop()
        self.hands[actor] = sort_hand([*self.hands[actor], drawn])
        self.last_discarded_card_id = None
        self.last_discarded_color = None
        self.consecutive_discard_draws += 1
        self.move_count += 1

        actor_zh = "你" if actor == "human" else "星灵对手"
        push_event(
            self.events,
            "draw_discard",
            f"{actor_zh}从{COLOR_LABELS_ZH[color]}弃牌堆拾取了 {drawn.label_zh}",
            actor=actor,
            color=color,
            card=drawn.as_dict(),
            limit=DEFAULT_EVENT_LIMIT,
        )
        return self._after_draw(
            actor,
            {
                "ok": True,
                "action": "draw_discard",
                "color": color,
                "drawn_card": drawn.as_dict(),
                "deck_count": len(self.deck),
            },
        )

    def _handle_resign(self, actor: LostCitiesActor) -> dict[str, Any]:
        opp = _opponent_of(actor)
        self.move_count += 1
        self.finished = True
        self.phase = "finished"
        self.winner = opp
        self.winner_ids = [opp]
        actor_zh = "你" if actor == "human" else "星灵对手"
        opp_zh = "你" if opp == "human" else "星灵对手"
        self.status_text = f"{actor_zh}提前结束探险并认输，{opp_zh}获胜！"
        push_event(
            self.events,
            "resign",
            self.status_text,
            actor=actor,
            limit=DEFAULT_EVENT_LIMIT,
        )
        return {
            "ok": True,
            "action": "resign",
            "finished": True,
            "winner": self.winner,
        }

    # ------------------------------------------------------------------
    # Round & Match Progression
    # ------------------------------------------------------------------

    def _after_draw(
        self, actor: LostCitiesActor, result: dict[str, Any]
    ) -> dict[str, Any]:
        if len(self.deck) > 0:
            self.turn = _opponent_of(actor)
            self.phase = "play"
            next_zh = "你" if self.turn == "human" else "星灵对手"
            self.status_text = (
                f"第 {self.round}/{self.total_rounds} 轮（牌堆余 {len(self.deck)} 张），"
                f"轮到{next_zh}出牌或弃牌"
            )
            result["round_ended"] = False
            result["finished"] = False
            return result

        # Deck reached 0 -> Round ends immediately!
        summary = self._score_and_record_round()
        result["round_ended"] = True
        result["round_summary"] = summary

        if self.round >= self.total_rounds:
            self._finish_match()
            result["finished"] = True
            result["winner"] = self.winner
            return result

        # Authentic rule: round winner starts the next round (alternate on tie)
        rw = summary["round_winner"]
        if rw == "human":
            next_starter: LostCitiesActor = "human"
        elif rw == "bot":
            next_starter = "bot"
        else:
            next_starter = _opponent_of(self._round_starter)

        self.round += 1
        self._setup_round(starter=next_starter)
        result["finished"] = False
        result["next_round"] = self.round
        return result

    def _score_and_record_round(self) -> dict[str, Any]:
        h_total, h_break = score_all_expeditions(self.expeditions["human"])
        b_total, b_break = score_all_expeditions(self.expeditions["bot"])
        self.match_scores["human"] += h_total
        self.match_scores["bot"] += b_total

        if h_total > b_total:
            rw = "human"
        elif b_total > h_total:
            rw = "bot"
        else:
            rw = "draw"

        summary: dict[str, Any] = {
            "round": self.round,
            "round_winner": rw,
            "human": {
                "round_score": h_total,
                "cumulative_score": self.match_scores["human"],
                "expeditions": h_break,
            },
            "bot": {
                "round_score": b_total,
                "cumulative_score": self.match_scores["bot"],
                "expeditions": b_break,
            },
        }
        self.round_history.append(summary)
        self.last_round_summary = summary

        push_event(
            self.events,
            "round_end",
            f"第 {self.round}/{self.total_rounds} 轮探险结算！本轮 {h_total}:{b_total}，"
            f"累计 {self.match_scores['human']}:{self.match_scores['bot']}",
            round=self.round,
            round_winner=rw,
            human_round_score=h_total,
            bot_round_score=b_total,
            limit=DEFAULT_EVENT_LIMIT,
        )
        return summary

    def _finish_match(self) -> None:
        self.finished = True
        self.phase = "finished"
        hs = self.match_scores["human"]
        bs = self.match_scores["bot"]
        if hs > bs:
            self.winner = "human"
            self.winner_ids = ["human"]
            self.status_text = f"探险凯旋！你以总分 {hs} : {bs} 赢得失落的城市胜利！"
        elif bs > hs:
            self.winner = "bot"
            self.winner_ids = ["bot"]
            self.status_text = f"探险收官！星灵对手以总分 {bs} : {hs} 险胜！"
        else:
            self.winner = "draw"
            self.winner_ids = ["human", "bot"]
            self.status_text = f"平分秋色！双方以 {hs} : {bs} 总分并列！"
        push_event(
            self.events,
            "finish",
            self.status_text,
            winner=self.winner,
            match_scores=dict(self.match_scores),
            limit=DEFAULT_EVENT_LIMIT,
        )

    # ------------------------------------------------------------------
    # Smart Lost Cities AI
    # ------------------------------------------------------------------

    def _known_gone_values(self, color: str, actor: LostCitiesActor) -> set[int]:
        """Values of ``color`` already visible (on either expedition, in discard pile, or in actor's hand)."""
        gone: set[int] = set()
        for side in ("human", "bot"):
            for c in self.expeditions[side][color]:
                if not c.is_wager:
                    gone.add(c.value)
        for c in self.discards[color]:
            if not c.is_wager:
                gone.add(c.value)
        for c in self.hands[actor]:
            if c.color == color and not c.is_wager:
                gone.add(c.value)
        return gone

    def _estimate_color_ev(
        self, actor: LostCitiesActor, color: str
    ) -> tuple[float, int, list[LostCitiesCard]]:
        """Estimate final expedition EV if actor pursues ``color``.

        Returns ``(projected_score, playable_hand_sum, playable_hand_cards)``.
        """
        exp = self.expeditions[actor][color]
        top_val = exp[-1].value if exp else 0
        has_num = any(not c.is_wager for c in exp)
        cur_wagers = sum(1 for c in exp if c.is_wager)
        cur_sum = sum(c.value for c in exp)
        cur_len = len(exp)

        hand_cards = [c for c in self.hands[actor] if c.color == color]
        playable_nums = sorted(
            (c for c in hand_cards if (not c.is_wager) and c.value > top_val),
            key=lambda c: c.value,
        )
        playable_wagers = [c for c in hand_cards if c.is_wager and not has_num]
        playable_all = [*playable_wagers, *playable_nums]
        hand_num_sum = sum(c.value for c in playable_nums)

        # Estimate unseen higher cards we might still draw from deck
        gone = self._known_gone_values(color, actor)
        unseen_above = [v for v in NUMBER_VALUES if v > top_val and v not in gone]
        # Fraction of deck we expect to draw ourselves (~half of remaining deck)
        deck_frac = min(1.0, len(self.deck) / 44.0)
        my_draw_prob = 0.42 * deck_frac
        expected_extra_sum = sum(v * my_draw_prob for v in unseen_above)
        expected_extra_len = len(unseen_above) * my_draw_prob

        projected_sum = cur_sum + hand_num_sum + expected_extra_sum
        projected_len = cur_len + len(playable_all) + expected_extra_len
        mult = 1 + cur_wagers + (1 if (playable_wagers and projected_sum >= 24) else 0)
        bonus_ev = 20.0 if projected_len >= 8.0 else (8.0 if projected_len >= 7.0 else 0.0)
        projected_score = (projected_sum - EXPEDITION_COST) * mult + bonus_ev
        return projected_score, hand_num_sum, playable_all

    def _choose_play_or_discard(
        self, actor: LostCitiesActor, difficulty: str
    ) -> dict[str, Any]:
        opp = _opponent_of(actor)
        hand = self.hands[actor]
        deck_rem = len(self.deck)
        started_colors = sum(
            1 for c in EXPEDITION_COLORS if self.expeditions[actor][c]
        )

        # Precompute per-color projections
        color_ev: dict[str, tuple[float, int, list[LostCitiesCard]]] = {
            c: self._estimate_color_ev(actor, c) for c in EXPEDITION_COLORS
        }

        scored: list[tuple[float, dict[str, Any]]] = []

        for card in hand:
            exp = self.expeditions[actor][card.color]
            opp_exp = self.expeditions[opp][card.color]
            ev_score, hand_num_sum, playable_all = color_ev[card.color]

            # A. Evaluate PLAYING card to expedition
            if can_play_on_expedition(exp, card):
                cur_info = score_expedition(exp)
                next_info = score_expedition([*exp, card])
                imm_delta = float(next_info["score"] - cur_info["score"])

                if exp:
                    # Already started expedition!
                    play_score = imm_delta * 1.15 + 3.0
                    if card.is_wager:
                        # Adding a 2nd/3rd wager to started wager-only expedition
                        play_score = (
                            (ev_score - 12.0) * 0.65
                            if (ev_score >= 10.0 and (hand_num_sum >= 16 or deck_rem >= 18))
                            else -18.0
                        )
                    else:
                        # Check how many playable lower cards we are skipping!
                        skipped_in_hand = [
                            c
                            for c in playable_all
                            if (not c.is_wager) and c.value < card.value
                        ]
                        if skipped_in_hand:
                            # Never jump over a lower playable card in our own hand!
                            play_score -= 18.0 + sum(c.value for c in skipped_in_hand) * 1.5
                        # Penalty for skipping unseen lower cards early in the round
                        gap = card.value - (exp[-1].value if not exp[-1].is_wager else 1) - 1
                        if gap > 0 and deck_rem > 10:
                            play_score -= gap * 1.1 * (deck_rem / 44.0)
                        # Huge bonus when pushing toward 8-card +20 bonus
                        if len(exp) == 7:
                            play_score += 22.0
                        elif len(exp) == 6:
                            play_score += 7.0
                        # Urgency to dump remaining playable cards before deck runs out
                        if deck_rem <= 10:
                            play_score += card.value * (1 + cur_info["wagers"]) * 0.8
                else:
                    # Starting a BRAND NEW expedition (costs -20!)
                    # Must justify the -20 startup cost + avoid spreading too thin
                    spread_penalty = max(0, started_colors - 2) * (6.0 if deck_rem < 24 else 2.5)
                    if card.is_wager:
                        # Opening with wager is high-risk, high-reward!
                        wager_threshold = 22.0 if deck_rem >= 24 else 28.0
                        if hand_num_sum >= 18 or (ev_score >= wager_threshold and deck_rem >= 18):
                            play_score = ev_score * 0.65 - spread_penalty + 4.0
                        else:
                            play_score = -22.0
                    else:
                        # Opening with a numbered card
                        # Prefer opening with low card (2..5) when holding a strong run
                        skipped_in_hand = [
                            c for c in playable_all if c.value < card.value
                        ]
                        if skipped_in_hand:
                            play_score = -20.0
                        else:
                            min_ev = 5.0 if deck_rem >= 20 else 10.0
                            if ev_score >= min_ev and (
                                hand_num_sum >= 17 or (hand_num_sum >= 12 and deck_rem >= 26)
                            ):
                                play_score = ev_score * 0.72 - spread_penalty - (card.value - 2) * 0.8
                            else:
                                play_score = -14.0 + (ev_score - min_ev) * 0.4

                scored.append(
                    (play_score, {"action": "play_expedition", "card_id": card.id})
                )

            # B. Evaluate DISCARDING card
            # Dead for me?
            my_dead = not can_play_on_expedition(exp, card)
            opp_dead = not can_play_on_expedition(opp_exp, card)

            discard_score = 0.0
            if my_dead and opp_dead:
                # Completely dead card for both players -> ideal safe discard!
                discard_score = 12.0
            elif my_dead:
                discard_score = 5.0
            else:
                # Still playable for me: discarding has opportunity cost
                if exp:
                    # Discarding a playable card of our OWN started expedition hurts!
                    discard_score = -12.0 - card.value * (1 + sum(1 for c in exp if c.is_wager)) * 0.9
                else:
                    # Unstarted color
                    discard_score = 4.5 - max(0.0, ev_score) * 0.35 - card.value * 0.25

            # Opponent-blocking evaluation!
            if not opp_dead:
                if opp_exp:
                    # Opponent ALREADY started this color and CAN play this card!
                    opp_mult = 1 + sum(1 for c in opp_exp if c.is_wager)
                    danger = (
                        (card.value * opp_mult * 1.45)
                        if not card.is_wager
                        else (14.0 if opp_exp[-1].is_wager else 0.0)
                    )
                    if difficulty == "hard":
                        discard_score -= danger * 1.15
                    elif difficulty == "normal":
                        discard_score -= danger * 0.85
                    else:
                        discard_score -= danger * 0.35
                else:
                    # Opponent hasn't started this color, but high cards / wagers are still valuable bait
                    if difficulty == "hard":
                        discard_score -= (5.5 if card.is_wager else card.value * 0.45)

            scored.append((discard_score, {"action": "discard", "card_id": card.id}))

        if difficulty == "easy":
            jittered = [
                (s + self._rng.uniform(-6.0, 6.0), act) for s, act in scored
            ]
            jittered.sort(key=lambda x: x[0], reverse=True)
            return jittered[0][1]
        if difficulty == "normal":
            jittered = [
                (s + self._rng.uniform(-1.8, 1.8), act) for s, act in scored
            ]
            jittered.sort(key=lambda x: x[0], reverse=True)
            return jittered[0][1]

        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[0][1]

    def _choose_draw(
        self, actor: LostCitiesActor, difficulty: str
    ) -> dict[str, Any]:
        # Anti-stall guarantee: after 5 consecutive discard draws without shrinking deck, draw from deck
        if self.consecutive_discard_draws >= 5:
            return {"action": "draw_deck"}

        deck_rem = len(self.deck)
        best_action: dict[str, Any] = {"action": "draw_deck"}
        # Baseline value of drawing an unknown card from deck (also advances round clock)
        deck_val = 4.2 if deck_rem > 6 else 5.8
        best_score = deck_val

        for color in EXPEDITION_COLORS:
            pile = self.discards[color]
            if not pile:
                continue
            top = pile[-1]
            # STRICT rule: cannot re-draw the exact card we just discarded
            if (
                self.last_discarded_card_id is not None
                and top.id == self.last_discarded_card_id
            ):
                continue

            exp = self.expeditions[actor][color]
            if not can_play_on_expedition(exp, top):
                continue

            ev_score, hand_num_sum, _ = self._estimate_color_ev(actor, color)
            card_score = -10.0

            if exp:
                mult = 1 + sum(1 for c in exp if c.is_wager)
                if top.is_wager:
                    card_score = (ev_score - 10.0) * 0.5 if ev_score >= 16.0 else -10.0
                else:
                    card_score = top.value * mult * 0.95
                    if len(exp) >= 6:
                        card_score += 8.0
                    # Small extra value if card neatly bridges gap above our current top
                    top_v = exp[-1].value if not exp[-1].is_wager else 1
                    if top.value - top_v <= 2:
                        card_score += 2.5
            else:
                # Only pick up for an unstarted color if we already have strong cards in hand for it
                if not top.is_wager and hand_num_sum >= 15 and top.value >= 6 and deck_rem >= 10:
                    card_score = top.value * 0.75 + 1.0
                elif top.is_wager and hand_num_sum >= 22 and deck_rem >= 16:
                    card_score = 7.5

            if difficulty == "easy":
                card_score += self._rng.uniform(-3.0, 2.0)
            elif difficulty == "normal":
                card_score += self._rng.uniform(-0.8, 0.8)

            if card_score > best_score:
                best_score = card_score
                best_action = {"action": "draw_discard", "color": color}

        return best_action

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        diff = normalize_difficulty(difficulty) if difficulty else self.difficulty

        play_res: dict[str, Any] | None = None
        if self.phase == "play":
            play_act = self._choose_play_or_discard("bot", diff)
            play_res = self.apply_action("bot", play_act)

        if self.finished or self.turn != "bot":
            out = dict(play_res or {"ok": True})
            out["actor_id"] = "bot"
            return out

        draw_act = self._choose_draw("bot", diff)
        draw_res = self.apply_action("bot", draw_act)
        return {
            "ok": True,
            "actor_id": "bot",
            "play_step": play_res,
            "draw_step": draw_res,
            "round_ended": draw_res.get("round_ended", False),
            "finished": self.finished,
            "winner": self.winner,
        }

    # ------------------------------------------------------------------
    # Serialization & Summary (STRICT ZERO-LEAK)
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        viewer = str(viewer_id or "").strip().lower()
        reveal_human = self.finished or viewer == "human"
        reveal_bot = self.finished or viewer == "bot"

        h_round_score, h_break = score_all_expeditions(self.expeditions["human"])
        b_round_score, b_break = score_all_expeditions(self.expeditions["bot"])

        def _pub_player(
            actor: LostCitiesActor,
            r_score: int,
            r_break: dict[str, dict[str, Any]],
            reveal_hand: bool,
        ) -> dict[str, Any]:
            data: dict[str, Any] = {
                "id": actor,
                "hand_count": len(self.hands[actor]),
                "expeditions": {
                    c: [card.as_dict() for card in self.expeditions[actor][c]]
                    for c in EXPEDITION_COLORS
                },
                "expedition_scores": r_break,
                "round_score": r_score,
                "match_score": self.match_scores[actor],
            }
            if reveal_hand:
                data["hand"] = [card.as_dict() for card in self.hands[actor]]
            return data

        my_hand: list[dict[str, Any]] = []
        playable_card_ids: list[str] = []
        if viewer in {"human", "bot"}:
            v_actor: LostCitiesActor = viewer  # type: ignore[assignment]
            my_hand = [c.as_dict() for c in self.hands[v_actor]]
            if not self.finished and self.turn == v_actor and self.phase == "play":
                playable_card_ids = [
                    c.id
                    for c in self.hands[v_actor]
                    if can_play_on_expedition(self.expeditions[v_actor][c.color], c)
                ]

        forbidden_discard_color: str | None = None
        if (
            not self.finished
            and self.phase == "draw"
            and self.last_discarded_color is not None
        ):
            pile = self.discards[self.last_discarded_color]
            if pile and pile[-1].id == self.last_discarded_card_id:
                forbidden_discard_color = self.last_discarded_color

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "turn": self.turn,
            "move_count": self.move_count,
            "status_text": self.status_text,
            "round": self.round,
            "total_rounds": self.total_rounds,
            "match_scores": dict(self.match_scores),
            "deck_count": len(self.deck),
            "colors": list(EXPEDITION_COLORS),
            "discards": {
                c: {
                    "count": len(self.discards[c]),
                    "top": self.discards[c][-1].as_dict() if self.discards[c] else None,
                    "cards": [card.as_dict() for card in self.discards[c]],
                }
                for c in EXPEDITION_COLORS
            },
            "forbidden_discard_color": forbidden_discard_color,
            "players": {
                "human": _pub_player("human", h_round_score, h_break, reveal_human),
                "bot": _pub_player("bot", b_round_score, b_break, reveal_bot),
            },
            "viewer_id": viewer,
            "my_hand": my_hand,
            "playable_card_ids": playable_card_ids,
            "last_round_summary": self.last_round_summary,
            "round_history": list(self.round_history),
            "events": list(self.events),
        }

    def get_result_summary(self) -> dict[str, Any]:
        return {
            "game_type": self.GAME_TYPE,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "total_rounds": self.total_rounds,
            "rounds_played": len(self.round_history),
            "match_scores": dict(self.match_scores),
            "round_history": list(self.round_history),
            "status_text": self.status_text,
        }
