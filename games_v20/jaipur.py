"""Jaipur (斋浦尔) 2-player tabletop card game engine for v0.20.0.

Authentic Space Cowboys / BGG #1 2P Jaipur rules:
- 55 cards: 6 diamond, 6 gold, 6 silver, 8 cloth, 8 spice, 10 leather, 11 camels.
- Market starts with 3 camels + 2 drawn cards; each player dealt 5 cards
  (camels immediately placed in herd; hand limit = 7 non-camel cards).
- Exact 4 actions:
  1. ``take_good``: take 1 non-camel good from market (requires hand < 7), refill 1 from deck.
  2. ``take_camels``: take ALL camels from market to herd, refill market up to 5 from deck.
  3. ``exchange``: swap 2..5 non-camel goods from market with equal number from hand/herd
     (cannot return same good type taken; resulting hand size <= 7).
  4. ``sell``: sell >= 1 of a regular good or >= 2 of diamond/gold/silver; earn descending
     good tokens + face-down bonus token for selling 3 (1..3), 4 (4..6), or 5+ (8..10) cards.
- Round ends immediately when 3 good token stacks are empty OR deck cannot refill market to 5.
- Largest camel herd earns +5 bonus; tiebreakers: bonus token count -> good token count.
- Best of 3 rounds: first player to 2 Seals of Excellence wins the match.
- Strict zero-leak privacy in ``to_dict(viewer_id)`` and ``events``.
"""

from __future__ import annotations

import itertools
import random
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Literal

from .base import (
    DEFAULT_EVENT_LIMIT,
    clamp_int,
    is_strict_int,
    normalize_difficulty,
    push_event,
)

JaipurActor = Literal["human", "bot"]
GoodType = Literal["diamond", "gold", "silver", "cloth", "spice", "leather"]
CardType = Literal["diamond", "gold", "silver", "cloth", "spice", "leather", "camel"]

GOOD_TYPES: tuple[GoodType, ...] = (
    "diamond",
    "gold",
    "silver",
    "cloth",
    "spice",
    "leather",
)
GOOD_ORDER: dict[str, int] = {g: i for i, g in enumerate(GOOD_TYPES)}
GOOD_SET: frozenset[str] = frozenset(GOOD_TYPES)
PRECIOUS_GOODS: frozenset[str] = frozenset({"diamond", "gold", "silver"})

CARD_LABELS_ZH: dict[str, str] = {
    "diamond": "钻石",
    "gold": "黄金",
    "silver": "白银",
    "cloth": "布匹",
    "spice": "香料",
    "leather": "皮革",
    "camel": "骆驼",
}

DECK_COMPOSITION: dict[CardType, int] = {
    "diamond": 6,
    "gold": 6,
    "silver": 6,
    "cloth": 8,
    "spice": 8,
    "leather": 10,
    "camel": 11,
}
TOTAL_CARDS = sum(DECK_COMPOSITION.values())  # 55

# Authentic descending good token stacks (index 0 = top / highest value)
INITIAL_GOOD_TOKENS: dict[GoodType, tuple[int, ...]] = {
    "diamond": (7, 7, 5, 5, 5),
    "gold": (6, 6, 5, 5, 5),
    "silver": (5, 5, 5, 5, 5),
    "cloth": (5, 3, 3, 2, 2, 1, 1),
    "spice": (5, 3, 3, 2, 2, 1, 1),
    "leather": (4, 3, 2, 1, 1, 1, 1, 1, 1),
}

# Authentic face-down bonus token pools
INITIAL_BONUS_TOKENS: dict[str, tuple[int, ...]] = {
    "3": (1, 1, 2, 2, 2, 3, 3),  # 7 tokens, 1..3 pts
    "4": (4, 4, 5, 5, 6, 6),     # 6 tokens, 4..6 pts
    "5": (8, 8, 9, 9, 10),       # 5 tokens, 8..10 pts
}

EXPECTED_BONUS_BY_COUNT: dict[int, float] = {
    3: 2.0,
    4: 5.0,
    5: 8.8,
}

MARKET_SIZE = 5
INITIAL_MARKET_CAMELS = 3
INITIAL_DEAL_SIZE = 5
HAND_LIMIT = 7
CAMEL_BONUS_POINTS = 5
EMPTY_STACKS_TO_END = 3
DEFAULT_TARGET_SEALS = 2


def _opponent_of(actor: JaipurActor) -> JaipurActor:
    return "bot" if actor == "human" else "human"


def _sort_hand(hand: Sequence[str]) -> list[str]:
    return sorted(hand, key=lambda g: GOOD_ORDER.get(g, 99))


@dataclass(slots=True)
class JaipurPlayerState:
    """Mutable per-round state for one Jaipur merchant."""

    hand: list[str] = field(default_factory=list)
    camels: int = 0
    good_tokens: list[int] = field(default_factory=list)
    bonus_tokens: list[int] = field(default_factory=list)
    bonus_tiers: list[str] = field(default_factory=list)

    @property
    def visible_score(self) -> int:
        return sum(self.good_tokens)

    @property
    def secret_bonus_total(self) -> int:
        return sum(self.bonus_tokens)

    @property
    def current_total_without_camel(self) -> int:
        return self.visible_score + self.secret_bonus_total


class JaipurGame:
    """Server-authoritative 2-player Jaipur (斋浦尔) duel engine."""

    GAME_TYPE: ClassVar[str] = "jaipur"
    GAME_KIND: ClassVar[str] = "duel"
    TITLE_ZH: ClassVar[str] = "斋浦尔"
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
            raise ValueError(f"斋浦尔仅支持 duel 对决模式，不支持：{mode}")

        self.difficulty: str = normalize_difficulty(difficulty)
        self.mode: str = "duel"
        self.seed: int | None = seed
        self._rng: random.Random = random.Random(seed)

        self.target_seals: int = clamp_int(
            kwargs.get("target_seals"), 1, 3, default=DEFAULT_TARGET_SEALS
        )
        self.max_rounds: int = self.target_seals * 2 + 1
        raw_first = str(kwargs.get("first_player") or "human").strip().lower()
        first_actor: JaipurActor = "bot" if raw_first == "bot" else "human"

        self.round: int = 1
        self.seals: dict[JaipurActor, int] = {"human": 0, "bot": 0}
        self.total_match_points: dict[JaipurActor, int] = {"human": 0, "bot": 0}
        self.round_history: list[dict[str, Any]] = []
        self.last_round_summary: dict[str, Any] | None = None

        self.deck: list[str] = []
        self.market: list[str] = []
        self.discard_pile: list[str] = []
        self.good_tokens: dict[str, list[int]] = {}
        self.bonus_stacks: dict[str, list[int]] = {}
        self.players: dict[JaipurActor, JaipurPlayerState] = {
            "human": JaipurPlayerState(),
            "bot": JaipurPlayerState(),
        }

        self.turn: JaipurActor = first_actor
        self._round_starter: JaipurActor = first_actor
        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.consecutive_exchanges: int = 0
        self.events: list[dict[str, Any]] = []
        self.status_text: str = ""

        self._setup_round(starter=first_actor)

    def _setup_round(self, *, starter: JaipurActor) -> None:
        self._round_starter = starter
        self.turn = starter
        self.phase = "playing"
        self.consecutive_exchanges = 0
        self.discard_pile = []

        # Authentic 55-card setup: 3 camels placed in market first, remaining 52 shuffled
        self.market = ["camel"] * INITIAL_MARKET_CAMELS
        remaining: list[str] = []
        for card_type, qty in DECK_COMPOSITION.items():
            count = qty - INITIAL_MARKET_CAMELS if card_type == "camel" else qty
            remaining.extend([card_type] * count)
        self._rng.shuffle(remaining)
        self.deck = remaining

        # Deal 5 cards to each player; camels go straight to herd
        for actor in ("human", "bot"):
            st = JaipurPlayerState()
            for _ in range(INITIAL_DEAL_SIZE):
                card = self.deck.pop()
                if card == "camel":
                    st.camels += 1
                else:
                    st.hand.append(card)
            st.hand = _sort_hand(st.hand)
            self.players[actor] = st

        # Draw 2 cards into market -> 5 cards total, 40 left in deck
        for _ in range(MARKET_SIZE - INITIAL_MARKET_CAMELS):
            self.market.append(self.deck.pop())

        # Fresh token stacks & shuffled face-down bonus tokens
        self.good_tokens = {
            g: list(vals) for g, vals in INITIAL_GOOD_TOKENS.items()
        }
        self.bonus_stacks = {}
        for tier, vals in INITIAL_BONUS_TOKENS.items():
            pool = list(vals)
            self._rng.shuffle(pool)
            self.bonus_stacks[tier] = pool

        starter_label = "你" if starter == "human" else "星灵对手"
        self.status_text = (
            f"第 {self.round} 轮星市开张（印章 {self.seals['human']}:{self.seals['bot']}），"
            f"轮到{starter_label}行动！"
        )
        push_event(
            self.events,
            "round_start",
            f"第 {self.round} 轮开始！集市已备好 3 头骆驼与 2 件商品，{starter_label}先手",
            round=self.round,
            starter=starter,
            limit=DEFAULT_EVENT_LIMIT,
        )

    # ------------------------------------------------------------------
    # V20DuelProtocol methods
    # ------------------------------------------------------------------

    def is_bot_turn(self) -> bool:
        return (not self.finished) and self.turn == "bot"

    def _validate_actor(self, actor_id: str) -> JaipurActor:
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

        if action == "take_good":
            return self._handle_take_good(actor, payload)
        if action == "take_camels":
            return self._handle_take_camels(actor)
        if action == "exchange":
            return self._handle_exchange(actor, payload)
        if action == "sell":
            return self._handle_sell(actor, payload)

        raise ValueError(f"不支持的斋浦尔操作：{action}")

    # ------------------------------------------------------------------
    # Exact 4 Jaipur Actions
    # ------------------------------------------------------------------

    def _handle_take_good(
        self, actor: JaipurActor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        raw_idx = payload.get("market_index")
        if raw_idx is None:
            raw_idx = payload.get("card_index")
        if raw_idx is None:
            raw_idx = payload.get("index")
        if not is_strict_int(raw_idx):
            raise ValueError("market_index 必须为整数")
        idx = int(raw_idx)
        if not (0 <= idx < len(self.market)):
            raise ValueError(f"market_index 越界：{idx}")

        card = self.market[idx]
        if card == "camel":
            raise ValueError("不能用拿单张商品操作拿取骆驼，请使用 take_camels 拿走全部骆驼")

        st = self.players[actor]
        if len(st.hand) >= HAND_LIMIT:
            raise ValueError(f"手牌已达上限（{HAND_LIMIT} 张），请先出售或换货")

        self.market.pop(idx)
        st.hand = _sort_hand([*st.hand, card])
        refilled = 0
        if self.deck:
            self.market.append(self.deck.pop())
            refilled = 1

        self.move_count += 1
        self.consecutive_exchanges = 0
        actor_zh = "你" if actor == "human" else "星灵对手"
        push_event(
            self.events,
            "take_good",
            f"{actor_zh}从集市拿取了 1 张{CARD_LABELS_ZH[card]}",
            actor=actor,
            good=card,
            limit=DEFAULT_EVENT_LIMIT,
        )
        return self._after_turn(
            actor,
            {
                "ok": True,
                "action": "take_good",
                "good": card,
                "refilled": refilled,
            },
        )

    def _handle_take_camels(self, actor: JaipurActor) -> dict[str, Any]:
        camel_count = sum(1 for c in self.market if c == "camel")
        if camel_count <= 0:
            raise ValueError("集市中当前没有骆驼可拿取")

        self.market = [c for c in self.market if c != "camel"]
        st = self.players[actor]
        st.camels += camel_count

        refilled = 0
        while len(self.market) < MARKET_SIZE and self.deck:
            self.market.append(self.deck.pop())
            refilled += 1

        self.move_count += 1
        self.consecutive_exchanges = 0
        actor_zh = "你" if actor == "human" else "星灵对手"
        push_event(
            self.events,
            "take_camels",
            f"{actor_zh}收编了集市全部 {camel_count} 头骆驼",
            actor=actor,
            camels_taken=camel_count,
            limit=DEFAULT_EVENT_LIMIT,
        )
        return self._after_turn(
            actor,
            {
                "ok": True,
                "action": "take_camels",
                "camels_taken": camel_count,
                "refilled": refilled,
            },
        )

    def _handle_exchange(
        self, actor: JaipurActor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        raw_take = payload.get("take_indices")
        if not isinstance(raw_take, Sequence) or isinstance(raw_take, (str, bytes)):
            raise ValueError("take_indices 必须为集市下标列表")  # noqa: TRY004
        take_indices: list[int] = []
        seen_idx: set[int] = set()
        for item in raw_take:
            if not is_strict_int(item):
                raise ValueError("take_indices 元素必须为整数")
            idx = int(item)
            if not (0 <= idx < len(self.market)):
                raise ValueError(f"take_indices 下标越界：{idx}")
            if idx in seen_idx:
                raise ValueError("take_indices 中存在重复下标")
            seen_idx.add(idx)
            take_indices.append(idx)

        k = len(take_indices)
        if not (2 <= k <= MARKET_SIZE):
            raise ValueError("换货必须从集市拿取 2 至 5 张商品")

        taken_goods = [self.market[i] for i in take_indices]
        if any(c == "camel" for c in taken_goods):
            raise ValueError("换货不能从集市拿取骆驼")

        raw_give_cards = payload.get("give_cards")
        give_goods: list[str] = []
        camels_in_give_cards = 0
        if raw_give_cards is not None:
            if not isinstance(raw_give_cards, Sequence) or isinstance(
                raw_give_cards, (str, bytes)
            ):
                raise ValueError("give_cards 必须为卡牌类型列表")
            for raw_c in raw_give_cards:
                c = str(raw_c or "").strip().lower()
                if c == "camel":
                    camels_in_give_cards += 1
                elif c in GOOD_SET:
                    give_goods.append(c)
                else:
                    raise ValueError(f"give_cards 包含无效卡牌类型：{raw_c}")

        raw_give_camels = payload.get("give_camels", 0)
        if not is_strict_int(raw_give_camels) or int(raw_give_camels) < 0:
            raise ValueError("give_camels 必须为非负整数")
        give_camels = int(raw_give_camels) + camels_in_give_cards

        if len(give_goods) + give_camels != k:
            raise ValueError(
                f"换货数量必须对等：拿取 {k} 张，但交出 {len(give_goods)} 张商品 + {give_camels} 头骆驼"
            )

        # Authentic rule: cannot give back any good type that is being taken
        overlap = set(taken_goods) & set(give_goods)
        if overlap:
            names = "、".join(CARD_LABELS_ZH[g] for g in sorted(overlap))
            raise ValueError(f"换货不能交出与拿取同种的商品：{names}")

        st = self.players[actor]
        hand_counts = Counter(st.hand)
        give_counts = Counter(give_goods)
        for good, need in give_counts.items():
            if hand_counts[good] < need:
                raise ValueError(f"手牌中{CARD_LABELS_ZH[good]}数量不足")
        if give_camels > st.camels:
            raise ValueError("商队中骆驼数量不足")

        new_hand_size = len(st.hand) - len(give_goods) + k
        if new_hand_size > HAND_LIMIT:
            raise ValueError(
                f"换货后手牌将达 {new_hand_size} 张，超出上限 {HAND_LIMIT} 张"
            )

        # Apply atomic swap
        new_hand = list(st.hand)
        for good in give_goods:
            new_hand.remove(good)
        new_hand.extend(taken_goods)
        st.hand = _sort_hand(new_hand)
        st.camels -= give_camels

        put_back = list(give_goods) + ["camel"] * give_camels
        for m_idx, card_in in zip(take_indices, put_back):
            self.market[m_idx] = card_in

        self.move_count += 1
        self.consecutive_exchanges += 1
        actor_zh = "你" if actor == "human" else "星灵对手"
        taken_zh = "、".join(CARD_LABELS_ZH[g] for g in taken_goods)
        push_event(
            self.events,
            "exchange",
            f"{actor_zh}以 {len(give_goods)} 张手牌与 {give_camels} 头骆驼换取了 {taken_zh}",
            actor=actor,
            taken=list(taken_goods),
            given_goods=list(give_goods),
            given_camels=give_camels,
            limit=DEFAULT_EVENT_LIMIT,
        )
        return self._after_turn(
            actor,
            {
                "ok": True,
                "action": "exchange",
                "taken": taken_goods,
                "given_goods": give_goods,
                "given_camels": give_camels,
            },
        )

    def _handle_sell(
        self, actor: JaipurActor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        good = str(payload.get("good") or "").strip().lower()
        if good not in GOOD_SET:
            raise ValueError(f"无法出售无效商品类型：{good}")

        st = self.players[actor]
        owned = sum(1 for c in st.hand if c == good)
        raw_count = payload.get("count")
        if raw_count is None:
            count = owned
        else:
            if not is_strict_int(raw_count):
                raise ValueError("count 必须为整数")
            count = int(raw_count)

        if count < 1:
            raise ValueError("出售数量至少为 1 张")
        if good in PRECIOUS_GOODS and count < 2:
            raise ValueError(
                f"{CARD_LABELS_ZH[good]}属于珍稀货物，每次至少须出售 2 张"
            )
        if count > owned:
            raise ValueError(
                f"手牌中仅有 {owned} 张{CARD_LABELS_ZH[good]}，不足以出售 {count} 张"
            )

        # Remove sold cards
        removed = 0
        remaining_hand: list[str] = []
        for c in st.hand:
            if c == good and removed < count:
                removed += 1
                self.discard_pile.append(c)
            else:
                remaining_hand.append(c)
        st.hand = remaining_hand

        # Collect descending good tokens
        stack = self.good_tokens[good]
        earned_good_tokens: list[int] = []
        for _ in range(count):
            if stack:
                tok = stack.pop(0)
                earned_good_tokens.append(tok)
                st.good_tokens.append(tok)
        good_pts = sum(earned_good_tokens)

        # Collect face-down bonus token if selling 3, 4, or 5+
        bonus_tier: str | None = None
        bonus_pts = 0
        if count >= 3:
            tier = "5" if count >= 5 else str(count)
            b_stack = self.bonus_stacks[tier]
            if b_stack:
                bonus_pts = b_stack.pop()
                bonus_tier = tier
                st.bonus_tokens.append(bonus_pts)
                st.bonus_tiers.append(tier)

        self.move_count += 1
        self.consecutive_exchanges = 0
        actor_zh = "你" if actor == "human" else "星灵对手"
        bonus_note = f"并赢得 {bonus_tier} 连售红利筹码" if bonus_tier else ""
        push_event(
            self.events,
            "sell",
            f"{actor_zh}出售 {count} 张{CARD_LABELS_ZH[good]}，得 {good_pts} 分{bonus_note}",
            actor=actor,
            good=good,
            count=count,
            good_points=good_pts,
            bonus_tier=bonus_tier,
            limit=DEFAULT_EVENT_LIMIT,
        )
        result: dict[str, Any] = {
            "ok": True,
            "action": "sell",
            "good": good,
            "count": count,
            "good_tokens_earned": earned_good_tokens,
            "good_points": good_pts,
            "bonus_tier": bonus_tier,
        }
        if actor == "human":
            result["bonus_points"] = bonus_pts
        return self._after_turn(actor, result)

    def _handle_resign(self, actor: JaipurActor) -> dict[str, Any]:
        opp = _opponent_of(actor)
        self.move_count += 1
        self.finished = True
        self.phase = "finished"
        self.winner = opp
        self.winner_ids = [opp]
        actor_zh = "你" if actor == "human" else "星灵对手"
        opp_zh = "你" if opp == "human" else "星灵对手"
        self.status_text = f"{actor_zh}认输，{opp_zh}获得本场斋浦尔胜利！"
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

    def _is_round_over(self) -> tuple[bool, str]:
        empty_stacks = sum(1 for stack in self.good_tokens.values() if not stack)
        if empty_stacks >= EMPTY_STACKS_TO_END:
            return True, "three_stacks_empty"
        if len(self.market) < MARKET_SIZE:
            return True, "deck_exhausted"
        return False, ""

    def _after_turn(
        self, actor: JaipurActor, result: dict[str, Any]
    ) -> dict[str, Any]:
        round_over, reason = self._is_round_over()
        if not round_over:
            self.turn = _opponent_of(actor)
            next_zh = "你" if self.turn == "human" else "星灵对手"
            self.status_text = (
                f"第 {self.round} 轮（印章 {self.seals['human']}:{self.seals['bot']}），"
                f"轮到{next_zh}行动"
            )
            result["round_ended"] = False
            result["finished"] = False
            return result

        # Score the completed round
        summary = self._score_and_record_round(reason)
        result["round_ended"] = True
        result["round_summary"] = summary

        # Check match victory (first to target_seals, or max_rounds safety cap)
        if (
            self.seals["human"] >= self.target_seals
            or self.seals["bot"] >= self.target_seals
            or self.round >= self.max_rounds
        ):
            self._finish_match()
            result["finished"] = True
            result["winner"] = self.winner
            return result

        # Start next round immediately; authentic Jaipur rule: loser of previous round starts
        rw = summary["round_winner"]
        if rw == "human":
            next_starter: JaipurActor = "bot"
        elif rw == "bot":
            next_starter = "human"
        else:
            next_starter = _opponent_of(self._round_starter)

        self.round += 1
        self._setup_round(starter=next_starter)
        result["finished"] = False
        result["next_round"] = self.round
        return result

    def _score_and_record_round(self, reason: str) -> dict[str, Any]:
        h = self.players["human"]
        b = self.players["bot"]

        camel_winner: str | None = None
        h_camel_bonus = 0
        b_camel_bonus = 0
        if h.camels > b.camels:
            camel_winner = "human"
            h_camel_bonus = CAMEL_BONUS_POINTS
        elif b.camels > h.camels:
            camel_winner = "bot"
            b_camel_bonus = CAMEL_BONUS_POINTS

        h_total = h.visible_score + h.secret_bonus_total + h_camel_bonus
        b_total = b.visible_score + b.secret_bonus_total + b_camel_bonus
        self.total_match_points["human"] += h_total
        self.total_match_points["bot"] += b_total

        # Official tiebreakers: total -> most bonus tokens -> most good tokens
        h_key = (h_total, len(h.bonus_tokens), len(h.good_tokens))
        b_key = (b_total, len(b.bonus_tokens), len(b.good_tokens))
        if h_key > b_key:
            round_winner: str = "human"
            self.seals["human"] += 1
        elif b_key > h_key:
            round_winner = "bot"
            self.seals["bot"] += 1
        else:
            round_winner = "draw"

        summary: dict[str, Any] = {
            "round": self.round,
            "reason": reason,
            "round_winner": round_winner,
            "camel_winner": camel_winner,
            "human": {
                "good_points": h.visible_score,
                "bonus_points": h.secret_bonus_total,
                "bonus_tokens": list(h.bonus_tokens),
                "camel_bonus": h_camel_bonus,
                "camels": h.camels,
                "good_token_count": len(h.good_tokens),
                "total": h_total,
                "leftover_hand": list(h.hand),
            },
            "bot": {
                "good_points": b.visible_score,
                "bonus_points": b.secret_bonus_total,
                "bonus_tokens": list(b.bonus_tokens),
                "camel_bonus": b_camel_bonus,
                "camels": b.camels,
                "good_token_count": len(b.good_tokens),
                "total": b_total,
                "leftover_hand": list(b.hand),
            },
            "seals": dict(self.seals),
        }
        self.round_history.append(summary)
        self.last_round_summary = summary

        reason_zh = (
            "三堆商品筹码售罄"
            if reason == "three_stacks_empty"
            else "牌堆耗尽无法补满集市"
        )
        rw_zh = (
            "你赢得 1 枚卓越之印"
            if round_winner == "human"
            else ("星灵对手赢得 1 枚卓越之印" if round_winner == "bot" else "本轮平分秋色")
        )
        push_event(
            self.events,
            "round_end",
            f"第 {self.round} 轮结束（{reason_zh}）！比分 {h_total}:{b_total}，{rw_zh}",
            round=self.round,
            round_winner=round_winner,
            human_score=h_total,
            bot_score=b_total,
            camel_winner=camel_winner,
            limit=DEFAULT_EVENT_LIMIT,
        )
        return summary

    def _finish_match(self) -> None:
        self.finished = True
        self.phase = "finished"
        hs, bs = self.seals["human"], self.seals["bot"]
        if hs > bs:
            self.winner = "human"
            self.winner_ids = ["human"]
            self.status_text = (
                f"恭喜获胜！你以 {hs}:{bs} 枚卓越之印成为斋浦尔首席御用商人！"
            )
        elif bs > hs:
            self.winner = "bot"
            self.winner_ids = ["bot"]
            self.status_text = (
                f"星灵对手以 {bs}:{hs} 枚卓越之印赢得本场斋浦尔对决！"
            )
        else:
            hp, bp = self.total_match_points["human"], self.total_match_points["bot"]
            if hp > bp:
                self.winner = "human"
                self.winner_ids = ["human"]
                self.status_text = f"印章打平，你凭借总分优势（{hp}:{bp}）胜出！"
            elif bp > hp:
                self.winner = "bot"
                self.winner_ids = ["bot"]
                self.status_text = f"印章打平，星灵对手凭借总分优势（{bp}:{hp}）胜出！"
            else:
                self.winner = "draw"
                self.winner_ids = ["human", "bot"]
                self.status_text = f"势均力敌！双方以 {hs}:{bs} 印章与 {hp}:{bp} 总分握手言和！"

        push_event(
            self.events,
            "finish",
            self.status_text,
            winner=self.winner,
            seals=dict(self.seals),
            limit=DEFAULT_EVENT_LIMIT,
        )

    # ------------------------------------------------------------------
    # Smart Jaipur AI
    # ------------------------------------------------------------------

    def _expected_token_value(self, good: str, count: int) -> float:
        stack = self.good_tokens[good]
        good_pts = float(sum(stack[:count]))
        bonus_ev = 0.0
        if count >= 3:
            tier = "5" if count >= 5 else str(count)
            b_stack = self.bonus_stacks[tier]
            if b_stack:
                bonus_ev = EXPECTED_BONUS_BY_COUNT[min(5, count)]
        return good_pts + bonus_ev

    def _good_unit_value(self, good: str) -> float:
        stack = self.good_tokens[good]
        if not stack:
            return 0.4  # still contributes toward 3/4/5 bonus tokens
        top = float(stack[0])
        if good in PRECIOUS_GOODS:
            return top + 0.9
        return top + 0.35

    def _choose_ai_action(self, actor: JaipurActor, difficulty: str) -> dict[str, Any]:
        st = self.players[actor]
        opp = self.players[_opponent_of(actor)]
        hand_counts = Counter(st.hand)
        empty_stacks = sum(1 for s in self.good_tokens.values() if not s)
        endgame_urgency = (
            1.0
            if (empty_stacks >= 2 or len(self.deck) <= 8)
            else (0.45 if (empty_stacks == 1 or len(self.deck) <= 16) else 0.0)
        )

        scored_actions: list[tuple[float, dict[str, Any]]] = []

        # 1. Evaluate all legal SELL actions
        for good, owned in hand_counts.items():
            min_sell = 2 if good in PRECIOUS_GOODS else 1
            if owned < min_sell:
                continue
            # Usually selling all owned copies is optimal; also evaluate selling partial only rarely
            val = self._expected_token_value(good, owned)
            score = val

            # Bonus-timing logic: reward 4/5-card sales strongly, slight patience for 3-card if plenty of deck
            if owned >= 5:
                score += 4.5
            elif owned == 4:
                score += 2.6
            elif owned == 3:
                # If another copy is right in the market and not endgame, wait a turn for 4-card bonus
                if (
                    difficulty == "hard"
                    and endgame_urgency < 0.8
                    and len(st.hand) < HAND_LIMIT
                    and good in self.market
                    and self.bonus_stacks["4"]
                ):
                    score -= 2.2
                else:
                    score += 1.0
            elif good in PRECIOUS_GOODS and owned == 2:
                # High-value early rush on top diamond/gold tokens!
                top_val = self.good_tokens[good][0] if self.good_tokens[good] else 0
                score += 2.2 if top_val >= 6 else 0.8
            elif owned == 1:
                # Selling a single leather/spice/cloth is low-value unless endgame or freeing hand
                score -= 2.8 if endgame_urgency < 0.8 else 0.0

            if len(st.hand) >= HAND_LIMIT:
                score += 3.2
            if endgame_urgency >= 0.9:
                score += 3.5 + val * 0.25
            # If selling empties the 3rd stack while we are ahead, big bonus; if behind, slight penalty
            if len(self.good_tokens[good]) > 0 and len(self.good_tokens[good]) <= owned and empty_stacks == 2:
                my_est = st.current_total_without_camel + val + (
                    CAMEL_BONUS_POINTS if st.camels > opp.camels else 0
                )
                opp_est = opp.visible_score + len(opp.bonus_tiers) * 4.0 + (
                    CAMEL_BONUS_POINTS if opp.camels > st.camels else 0
                )
                score += 6.0 if my_est >= opp_est else -4.0

            scored_actions.append(
                (score, {"action": "sell", "good": good, "count": owned})
            )

        # 2. Evaluate all legal TAKE_GOOD actions
        if len(st.hand) < HAND_LIMIT:
            seen_good_types: set[str] = set()
            for idx, card in enumerate(self.market):
                if card == "camel" or card in seen_good_types:
                    continue
                seen_good_types.add(card)
                owned = hand_counts[card]
                unit = self._good_unit_value(card)
                score = unit * 0.95

                # Synergy with existing cards in hand
                if card in PRECIOUS_GOODS:
                    if owned == 1:
                        score += 5.2  # Unlocks legal 2-card precious sale!
                    elif owned >= 2:
                        score += 4.6  # Builds 3/4-card precious + bonus!
                    else:
                        score += 1.8 if endgame_urgency < 0.7 else -1.5
                else:
                    if owned == 2:
                        score += 2.6  # Reaches 3-card bonus!
                    elif owned == 3:
                        score += 3.8  # Reaches 4-card bonus!
                    elif owned == 4:
                        score += 4.8  # Reaches 5-card bonus!
                    elif owned == 1:
                        score += 1.1

                # Filling hand to 7 without strong sale potential is risky
                if len(st.hand) == HAND_LIMIT - 1 and owned == 0:
                    score -= 1.8
                if endgame_urgency >= 0.9 and owned == 0 and card in PRECIOUS_GOODS:
                    score -= 3.0  # Might get stuck holding 1 unsellable precious good!

                scored_actions.append(
                    (score, {"action": "take_good", "market_index": idx})
                )

        # 3. Evaluate TAKE_CAMELS
        market_camels = sum(1 for c in self.market if c == "camel")
        if market_camels > 0:
            camel_diff = st.camels - opp.camels
            # Base value: exchange liquidity + camel majority race
            score = market_camels * 1.45
            if camel_diff <= 0 and camel_diff + market_camels > 0:
                score += 3.8 + endgame_urgency * 3.0
            elif camel_diff > 2:
                score -= 1.5  # Diminishing returns when already way ahead on camels
            # Risk of revealing fresh cards for opponent when taking 3+ camels
            if market_camels >= 3 and difficulty == "hard" and endgame_urgency < 0.7:
                score -= 0.9
            if market_camels == 1 and len(st.hand) < HAND_LIMIT:
                score -= 1.6
            # When deck is almost empty and we are ahead, taking camels can immediately end round!
            if len(self.deck) < market_camels:
                my_est = st.current_total_without_camel + (
                    CAMEL_BONUS_POINTS if (st.camels + market_camels) > opp.camels else 0
                )
                opp_est = opp.visible_score + len(opp.bonus_tiers) * 4.0 + (
                    CAMEL_BONUS_POINTS if opp.camels > (st.camels + market_camels) else 0
                )
                score += 6.5 if my_est >= opp_est else -5.0

            scored_actions.append((score, {"action": "take_camels"}))

        # 4. Evaluate smart EXCHANGE actions (disabled when consecutive_exchanges >= 5 to guarantee termination)
        if self.consecutive_exchanges < 5:
            market_good_slots = [
                (i, c) for i, c in enumerate(self.market) if c != "camel"
            ]
            max_k = min(len(market_good_slots), 4 if difficulty == "hard" else 3)
            # Only consider taking subsets of size 2..max_k
            for k in range(2, max_k + 1):
                for take_combo in itertools.combinations(market_good_slots, k):
                    take_indices = [i for i, _ in take_combo]
                    taken_goods = [c for _, c in take_combo]
                    taken_set = set(taken_goods)

                    # Build best cheap give-list (camels + low-value hand cards not in taken_set)
                    # Hand limit requires: len(st.hand) + give_camels <= HAND_LIMIT
                    max_camels_use = min(st.camels, max(0, HAND_LIMIT - len(st.hand)), k)
                    eligible_hand = [c for c in st.hand if c not in taken_set]
                    # Sort eligible hand from least valuable to most valuable
                    eligible_hand.sort(
                        key=lambda g: (
                            hand_counts[g] >= 2,
                            g in PRECIOUS_GOODS,
                            self._good_unit_value(g),
                        )
                    )

                    # Try camel-first and balanced-give variants
                    camel_options = (
                        [max_camels_use, max(0, max_camels_use - 1)]
                        if max_camels_use > 0
                        else [0]
                    )
                    for use_camels in dict.fromkeys(camel_options):
                        need_goods = k - use_camels
                        if need_goods > len(eligible_hand):
                            continue
                        give_goods = eligible_hand[:need_goods]
                        # Evaluate net equity gain
                        gain = sum(self._good_unit_value(g) for g in taken_goods)
                        # Extra synergy for completing sets with taken goods
                        post_counts = Counter(st.hand)
                        for g in give_goods:
                            post_counts[g] -= 1
                        for g in taken_goods:
                            post_counts[g] += 1
                        synergy = 0.0
                        for g in taken_set:
                            before_n = hand_counts[g]
                            after_n = post_counts[g]
                            if g in PRECIOUS_GOODS and before_n < 2 <= after_n:
                                synergy += 5.0
                            if after_n >= 4 and before_n < 4:
                                synergy += 3.5
                            elif after_n >= 3 and before_n < 3:
                                synergy += 2.0

                        cost = sum(self._good_unit_value(g) for g in give_goods)
                        # Camels cost liquidity + potential +5 herd loss
                        camel_cost = use_camels * 1.4
                        if st.camels > opp.camels >= st.camels - use_camels:
                            camel_cost += 3.5
                        # Penalty for giving opponent precious goods
                        opp_gift_pen = sum(
                            2.5 for g in give_goods if g in PRECIOUS_GOODS
                        )

                        net = gain + synergy - cost - camel_cost - opp_gift_pen - 1.2
                        if net > 1.5:
                            scored_actions.append(
                                (
                                    net,
                                    {
                                        "action": "exchange",
                                        "take_indices": take_indices,
                                        "give_cards": give_goods,
                                        "give_camels": use_camels,
                                    },
                                )
                            )

        if not scored_actions:
            # Mathematical fallback (always legal in Jaipur)
            if market_camels > 0:
                return {"action": "take_camels"}
            if len(st.hand) < HAND_LIMIT:
                for idx, c in enumerate(self.market):
                    if c != "camel":
                        return {"action": "take_good", "market_index": idx}
            for good, owned in hand_counts.items():
                if owned >= (2 if good in PRECIOUS_GOODS else 1):
                    return {"action": "sell", "good": good, "count": owned}

        if difficulty == "easy":
            jittered = [
                (s + self._rng.uniform(-3.5, 3.5), act) for s, act in scored_actions
            ]
            jittered.sort(key=lambda x: x[0], reverse=True)
            return jittered[0][1]
        if difficulty == "normal":
            jittered = [
                (s + self._rng.uniform(-1.0, 1.0), act) for s, act in scored_actions
            ]
            jittered.sort(key=lambda x: x[0], reverse=True)
            return jittered[0][1]

        scored_actions.sort(key=lambda x: x[0], reverse=True)
        return scored_actions[0][1]

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        diff = normalize_difficulty(difficulty) if difficulty else self.difficulty
        chosen = self._choose_ai_action("bot", diff)
        res = self.apply_action("bot", chosen)
        res["actor_id"] = "bot"
        return res

    # ------------------------------------------------------------------
    # Serialization & Summary (STRICT ZERO-LEAK)
    # ------------------------------------------------------------------

    def _serialize_player(
        self, actor: JaipurActor, *, reveal_private: bool
    ) -> dict[str, Any]:
        st = self.players[actor]
        data: dict[str, Any] = {
            "id": actor,
            "hand_count": len(st.hand),
            "camels": st.camels,
            "good_tokens": list(st.good_tokens),
            "visible_score": st.visible_score,
            "bonus_tiers": list(st.bonus_tiers),
            "bonus_count": len(st.bonus_tokens),
            "seals": self.seals[actor],
            "total_match_points": self.total_match_points[actor],
        }
        if reveal_private:
            data["hand"] = list(st.hand)
            data["bonus_tokens"] = list(st.bonus_tokens)
            data["exact_score"] = st.current_total_without_camel
        return data

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        viewer = str(viewer_id or "").strip().lower()
        reveal_human = self.finished or viewer == "human"
        reveal_bot = self.finished or viewer == "bot"

        viewer_hand: list[str] = []
        viewer_camels = 0
        if viewer == "human":
            viewer_hand = list(self.players["human"].hand)
            viewer_camels = self.players["human"].camels
        elif viewer == "bot":
            viewer_hand = list(self.players["bot"].hand)
            viewer_camels = self.players["bot"].camels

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
            "target_seals": self.target_seals,
            "seals": dict(self.seals),
            "total_match_points": dict(self.total_match_points),
            "hand_limit": HAND_LIMIT,
            "deck_count": len(self.deck),
            "discard_count": len(self.discard_pile),
            "market": list(self.market),
            "good_tokens": {g: list(vals) for g, vals in self.good_tokens.items()},
            "empty_token_stacks": sum(
                1 for vals in self.good_tokens.values() if not vals
            ),
            "bonus_stack_counts": {
                tier: len(vals) for tier, vals in self.bonus_stacks.items()
            },
            "players": {
                "human": self._serialize_player("human", reveal_private=reveal_human),
                "bot": self._serialize_player("bot", reveal_private=reveal_bot),
            },
            "viewer_id": viewer,
            "my_hand": viewer_hand,
            "my_camels": viewer_camels,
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
            "rounds_played": len(self.round_history),
            "seals": dict(self.seals),
            "total_match_points": dict(self.total_match_points),
            "round_history": list(self.round_history),
            "status_text": self.status_text,
        }
