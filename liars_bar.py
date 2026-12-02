from __future__ import annotations

import math
import random
import secrets
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

LiarsBarActor = Literal["human", "bot"]
LiarsBarPhase = Literal["playing", "reveal", "finished"]
TargetRank = Literal["Q", "K", "A"]
CardRank = Literal["Q", "K", "A", "JOKER"]

TARGET_RANKS: tuple[TargetRank, ...] = ("Q", "K", "A")
VALID_CARDS: frozenset[str] = frozenset({"Q", "K", "A", "JOKER"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
HAND_SIZE = 5
MAX_PLAY_CARDS = 3
MAX_CHAMBERS = 6
DECK_SIZE = 20
TOTAL_TRUTHFUL_IN_DECK = 8  # 6 matching rank + 2 JOKER


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _fresh_deck() -> list[CardRank]:
    deck: list[CardRank] = ["Q"] * 6 + ["K"] * 6 + ["A"] * 6 + ["JOKER"] * 2
    for idx in range(len(deck) - 1, 0, -1):
        swap = secrets.randbelow(idx + 1)
        deck[idx], deck[swap] = deck[swap], deck[idx]
    return deck


def _sort_hand(hand: list[CardRank], target_rank: TargetRank) -> list[CardRank]:
    order = {target_rank: 0, "JOKER": 1, "A": 2, "K": 3, "Q": 4}
    return sorted(hand, key=lambda card: (order.get(card, 9), card))


def _hypergeom_all_valid_prob(
    played_count: int, remaining_valid: int, unknown_pool: int
) -> float:
    """Probability that ``played_count`` drawn from ``unknown_pool`` are all valid."""
    if played_count <= 0:
        return 1.0
    if remaining_valid < played_count or unknown_pool < played_count:
        return 0.0
    return math.comb(remaining_valid, played_count) / math.comb(
        unknown_pool, played_count
    )


@dataclass(slots=True)
class LiarsBarGame:
    """Authoritative 1v1 Liar's Bar (骗子酒馆) engine with 6-chamber fate cylinders.

    Privacy invariants:
    - ``bot_hand``, unrevealed ``_last_play_cards``, and both players'
      ``lethal_chamber`` values are NEVER exposed in ``snapshot()``.
    - ``human_hand`` is shown ONLY when ``viewer_is_player=True`` (empty for
      spectators while unfinished).
    """

    difficulty: Difficulty = "normal"
    first_actor: Literal["human", "bot", "random"] = "human"
    phase: LiarsBarPhase = "playing"
    round_number: int = 1
    turn: LiarsBarActor = "human"
    winner: LiarsBarActor | None = None
    draw: bool = False
    target_rank: TargetRank = "Q"
    human_hand: list[CardRank] = field(default_factory=list)
    bot_hand: list[CardRank] = field(default_factory=list)
    human_triggers: int = 0
    bot_triggers: int = 0
    pile_count: int = 0
    last_play: dict[str, Any] | None = None
    last_reveal: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _last_play_cards: list[CardRank] = field(default_factory=list, repr=False)
    _bot_known_valid_spent: int = field(default=0, repr=False)
    _bot_total_spent: int = field(default=0, repr=False)
    _human_lethal_chamber: int = field(
        default_factory=lambda: secrets.randbelow(MAX_CHAMBERS) + 1, repr=False
    )
    _bot_lethal_chamber: int = field(
        default_factory=lambda: secrets.randbelow(MAX_CHAMBERS) + 1, repr=False
    )
    _next_starter: LiarsBarActor = field(default="human", repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if self.first_actor == "random":
            starter: LiarsBarActor = secrets.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter
        self._next_starter = starter

        if not self.human_hand and not self.bot_hand:
            self.target_rank = secrets.choice(TARGET_RANKS)
            deck = _fresh_deck()
            self.human_hand = _sort_hand(deck[:HAND_SIZE], self.target_rank)
            self.bot_hand = _sort_hand(
                deck[HAND_SIZE : HAND_SIZE * 2], self.target_rank
            )
        else:
            if self.target_rank not in TARGET_RANKS:
                raise ValueError("目标牌面必须是 Q、K 或 A")
            self.human_hand = self._validate_hand(self.human_hand)
            self.bot_hand = self._validate_hand(self.bot_hand)

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or self.winner is not None

    def play_cards(
        self, actor: LiarsBarActor, card_indices: Sequence[int]
    ) -> dict[str, Any]:
        """Play 1–3 cards face-down claiming they all match ``target_rank``."""
        if self.finished:
            raise ValueError("本局骗子酒馆已经结束")
        if self.phase != "playing":
            raise ValueError("当前处于翻牌结算阶段，请先进入下一轮")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方出牌")

        hand = self.human_hand if actor == "human" else self.bot_hand
        if not hand:
            raise ValueError("你已没有手牌，只能选择喊骗子翻牌")

        if isinstance(card_indices, (str, bytes)) or not isinstance(
            card_indices, Sequence
        ):
            raise ValueError("出牌索引必须是列表")
        indices = list(card_indices)
        if not (1 <= len(indices) <= MAX_PLAY_CARDS):
            raise ValueError("每次出牌必须选择 1 到 3 张牌")
        if any(not _is_strict_int(idx) for idx in indices):
            raise ValueError("手牌索引必须是整数")
        if len(set(indices)) != len(indices):
            raise ValueError("不能重复选择同一张手牌")
        if any(not (0 <= idx < len(hand)) for idx in indices):
            raise ValueError("手牌索引超出范围")

        played: list[CardRank] = [hand[idx] for idx in sorted(indices)]
        for idx in sorted(indices, reverse=True):
            hand.pop(idx)

        if actor == "bot":
            self._bot_total_spent += len(played)
            self._bot_known_valid_spent += sum(
                1 for card in played if card in {self.target_rank, "JOKER"}
            )

        self._last_play_cards = played
        self.pile_count += len(played)
        self.last_play = {
            "actor": actor,
            "count": len(played),
            "claimed_rank": self.target_rank,
            "round_number": self.round_number,
        }
        self.turn = "bot" if actor == "human" else "human"

        event: dict[str, Any] = {
            "action": "play",
            "actor": actor,
            "count": len(played),
            "claimed_rank": self.target_rank,
            "pile_count": self.pile_count,
            "round_number": self.round_number,
            "next_turn": self.turn,
        }
        self._append_history(event)
        return dict(event)

    def call_liar(self, actor: LiarsBarActor) -> dict[str, Any]:
        """Challenge the opponent's last face-down play and trigger the loser's fate cylinder."""
        if self.finished:
            raise ValueError("本局骗子酒馆已经结束")
        if self.phase != "playing":
            raise ValueError("当前不在出牌阶段，无法喊骗子")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方质疑")
        if self.last_play is None or not self._last_play_cards:
            raise ValueError("牌桌中央还没有出牌，无法喊骗子")

        accused: LiarsBarActor = self.last_play["actor"]
        if accused == actor:
            raise ValueError("不能质疑自己打出的牌")

        played_cards = list(self._last_play_cards)
        was_bluff = not all(
            card in {self.target_rank, "JOKER"} for card in played_cards
        )
        loser: LiarsBarActor = accused if was_bluff else actor
        other: LiarsBarActor = "bot" if loser == "human" else "human"

        if loser == "human":
            self.human_triggers += 1
            triggers_after = self.human_triggers
            lethal = triggers_after >= self._human_lethal_chamber
        else:
            self.bot_triggers += 1
            triggers_after = self.bot_triggers
            lethal = triggers_after >= self._bot_lethal_chamber

        if lethal:
            self.phase = "finished"
            self.winner = other
        else:
            self.phase = "reveal"
            self._next_starter = loser
            self.turn = loser

        reveal: dict[str, Any] = {
            "action": "call_liar",
            "round_number": self.round_number,
            "challenger": actor,
            "accused": accused,
            "target_rank": self.target_rank,
            "played_cards": played_cards,
            "was_bluff": was_bluff,
            "loser": loser,
            "triggers_after": triggers_after,
            "max_chambers": MAX_CHAMBERS,
            "lethal": lethal,
            "survived": not lethal,
            "match_finished": self.finished,
            "match_winner": self.winner,
        }
        self.last_reveal = reveal
        self._append_history(reveal)
        return dict(reveal)

    def next_round(
        self,
        *,
        target_rank: TargetRank | None = None,
        human_hand: list[CardRank] | None = None,
        bot_hand: list[CardRank] | None = None,
    ) -> dict[str, Any]:
        """Advance from reveal phase to a fresh round with a new target rank and 5-card hands."""
        if self.finished:
            raise ValueError("本局骗子酒馆已经结束")
        if self.phase != "reveal":
            raise ValueError("当前尚未完成翻牌结算，无法进入下一轮")

        self.round_number += 1
        self.target_rank = (
            target_rank if target_rank is not None else secrets.choice(TARGET_RANKS)
        )
        if self.target_rank not in TARGET_RANKS:
            raise ValueError("目标牌面必须是 Q、K 或 A")

        if human_hand is not None and bot_hand is not None:
            self.human_hand = self._validate_hand(human_hand)
            self.bot_hand = self._validate_hand(bot_hand)
        else:
            deck = _fresh_deck()
            self.human_hand = _sort_hand(deck[:HAND_SIZE], self.target_rank)
            self.bot_hand = _sort_hand(
                deck[HAND_SIZE : HAND_SIZE * 2], self.target_rank
            )

        self.pile_count = 0
        self.last_play = None
        self._last_play_cards = []
        self._bot_known_valid_spent = 0
        self._bot_total_spent = 0
        self.phase = "playing"
        self.turn = self._next_starter
        return {
            "round_number": self.round_number,
            "target_rank": self.target_rank,
            "turn": self.turn,
            "human_card_count": len(self.human_hand),
            "bot_card_count": len(self.bot_hand),
        }

    def resign_human(self) -> None:
        """Forfeit the match cleanly."""
        if self.finished:
            raise ValueError("本局骗子酒馆已经结束")
        self.phase = "finished"
        self.winner = "bot"
        self._append_history({"action": "resign", "actor": "human", "winner": "bot"})

    def choose_bot_action(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> dict[str, Any]:
        """Choose a legal Bot action (``play`` or ``call_liar``) using zero-cheat card counting."""
        if self.finished or self.phase != "playing" or self.turn != "bot":
            raise ValueError("现在不是 Bot 的出牌回合")
        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )

        # Must call liar if Bot has no cards left or Human just emptied their hand!
        if self.last_play is not None and (
            len(self.bot_hand) == 0 or len(self.human_hand) == 0
        ):
            return {"action": "call_liar"}

        bot_valid_in_hand = sum(
            1 for c in self.bot_hand if c in {self.target_rank, "JOKER"}
        )
        known_valid_seen = bot_valid_in_hand + self._bot_known_valid_spent
        remaining_valid_elsewhere = max(0, TOTAL_TRUTHFUL_IN_DECK - known_valid_seen)
        unknown_cards = max(1, DECK_SIZE - (len(self.bot_hand) + self._bot_total_spent))

        if self.last_play is not None:
            played_count = int(self.last_play["count"])
            # Impossible truth -> spot-call liar immediately!
            if played_count > remaining_valid_elsewhere:
                if level != "easy" or rng.random() < 0.75:
                    return {"action": "call_liar"}

            p_truth = _hypergeom_all_valid_prob(
                played_count, remaining_valid_elsewhere, unknown_cards
            )
            # Factor in pile escalation (if pile already large, odds human has more truth drop)
            prior_human_cards = max(0, self.pile_count - self._bot_total_spent - played_count)
            escalation_penalty = 0.08 * prior_human_cards
            p_est = max(0.0, p_truth - escalation_penalty)

            # Danger factor: when Bot is on late chambers (triggers >= 4), more cautious on false calls
            call_bias = 0.0
            if self.bot_triggers >= 4:
                call_bias -= 0.07
            if bot_valid_in_hand == 0:
                # If Bot has zero truthful cards left, calling is often safer than forced bluffing
                call_bias += 0.14

            if level == "easy":
                call_prob = max(0.05, min(0.85, (0.38 - p_est) * 1.1 + call_bias))
                if played_count == 3 and rng.random() < 0.45:
                    return {"action": "call_liar"}
                if rng.random() < call_prob:
                    return {"action": "call_liar"}
            elif level == "normal":
                threshold = 0.24 + call_bias
                if p_est < threshold or (played_count >= 3 and p_est < 0.35 + call_bias):
                    if rng.random() < 0.82:
                        return {"action": "call_liar"}
            else:
                # Hard: sharp probability-driven liar calling
                threshold = 0.28 + call_bias
                if p_est < threshold:
                    return {"action": "call_liar"}
                if played_count >= 2 and p_est < 0.36 + call_bias and rng.random() < 0.55:
                    return {"action": "call_liar"}

        # Otherwise choose 1..3 cards to play
        return {"action": "play", "card_indices": self._pick_bot_cards(level, rng)}

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe Liar's Bar state (NEVER leaks bot hand, unrevealed cards, or lethal chamber)."""
        visible_human_hand = (
            list(self.human_hand) if (viewer_is_player or self.finished) else []
        )
        return {
            "kind": "liars_bar",
            "phase": self.phase,
            "round_number": self.round_number,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "difficulty": self.difficulty,
            "target_rank": self.target_rank,
            "human_hand": visible_human_hand,
            "human_card_count": len(self.human_hand),
            "bot_card_count": len(self.bot_hand),
            "human_triggers": self.human_triggers,
            "bot_triggers": self.bot_triggers,
            "max_chambers": MAX_CHAMBERS,
            "pile_count": self.pile_count,
            "last_play": dict(self.last_play) if self.last_play else None,
            "last_reveal": dict(self.last_reveal) if self.last_reveal else None,
            "history": [dict(item) for item in self.history[-24:]],
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    @staticmethod
    def _validate_hand(hand: list[CardRank]) -> list[CardRank]:
        validated: list[CardRank] = []
        for card in hand:
            if card not in VALID_CARDS:
                raise ValueError(f"无效牌面：{card}")
            validated.append(card)
        return validated

    def _pick_bot_cards(self, level: Difficulty, rng: random.Random) -> list[int]:
        valid_indices = [
            idx
            for idx, card in enumerate(self.bot_hand)
            if card in {self.target_rank, "JOKER"}
        ]
        bluff_indices = [
            idx
            for idx, card in enumerate(self.bot_hand)
            if card not in {self.target_rank, "JOKER"}
        ]

        if valid_indices:
            # Prefer truthful plays, with calibrated bluff-mixing on normal/hard.
            if level == "easy":
                take = min(len(valid_indices), 1 if rng.random() < 0.7 else 2)
                return sorted(valid_indices[:take])
            if level == "normal":
                if bluff_indices and rng.random() < 0.22:
                    # Mix 1 truthful + 1 bluff card to shed junk safely
                    return sorted([valid_indices[0], bluff_indices[0]])
                take = min(len(valid_indices), rng.choice([1, 2]) if len(valid_indices) >= 2 else 1)
                return sorted(valid_indices[:take])
            # Hard: bait calls with truthful 2-card plays or occasional sneaky 1-card bluff
            if len(valid_indices) >= 2 and rng.random() < 0.55:
                return sorted(valid_indices[: min(len(valid_indices), 2)])
            if bluff_indices and self.bot_triggers < 4 and rng.random() < 0.20:
                return [bluff_indices[0]]
            return [valid_indices[0]]

        # No truthful cards: must bluff! Keep count small (1-2 cards) so it looks credible.
        max_bluff = min(len(bluff_indices), 2 if level != "hard" else 1)
        if level == "hard" and len(bluff_indices) >= 2 and rng.random() < 0.30:
            max_bluff = 2
        count = 1 if max_bluff <= 1 else rng.randint(1, max_bluff)
        return sorted(rng.sample(bluff_indices, count))

    def _append_history(self, event: dict[str, Any]) -> None:
        self.history.append(dict(event))
        del self.history[:-48]
