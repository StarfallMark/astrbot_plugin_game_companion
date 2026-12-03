from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

HanabiActor = Literal["human", "bot"]
HanabiPhase = Literal["playing", "finished"]
ClueType = Literal["color", "number"]

SUITS: tuple[str, ...] = ("emerald", "amber", "ruby", "sapphire", "amethyst")
SUIT_LABELS: dict[str, str] = {
    "emerald": "翡翠",
    "amber": "琥珀",
    "ruby": "绯红",
    "sapphire": "星蓝",
    "amethyst": "紫晶",
}
NUMBER_DISTRIBUTION: tuple[int, ...] = (1, 1, 1, 2, 2, 3, 3, 4, 4, 5)
COPIES_PER_NUMBER: dict[int, int] = {1: 3, 2: 2, 3: 2, 4: 2, 5: 1}
HAND_SIZE = 5
MAX_CLUES = 8
MAX_FUSES = 3
MAX_SCORE = 25
WIN_SCORE_THRESHOLD = 15
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _secure_shuffle(items: list[Any]) -> None:
    for idx in range(len(items) - 1, 0, -1):
        swap = secrets.randbelow(idx + 1)
        items[idx], items[swap] = items[swap], items[idx]


@dataclass(slots=True)
class HanabiCard:
    """One Hanabi card with holder-visible clue knowledge and negative exclusions."""

    card_id: int
    color: str
    number: int
    known_color: str | None = None
    known_number: int | None = None
    excluded_colors: set[str] = field(default_factory=set)
    excluded_numbers: set[int] = field(default_factory=set)

    def hidden_view(self, slot: int) -> dict[str, Any]:
        """Return ONLY clue knowledge (NEVER exposes actual ``color`` or ``number``)."""
        return {
            "slot": slot,
            "known_color": self.known_color,
            "known_number": self.known_number,
            "excluded_colors": sorted(self.excluded_colors),
            "excluded_numbers": sorted(self.excluded_numbers),
        }

    def visible_view(self, slot: int) -> dict[str, Any]:
        """Return full card identity + clue knowledge (for partner viewing this hand)."""
        return {
            "slot": slot,
            "color": self.color,
            "number": self.number,
            "known_color": self.known_color,
            "known_number": self.known_number,
            "excluded_colors": sorted(self.excluded_colors),
            "excluded_numbers": sorted(self.excluded_numbers),
        }


def build_hanabi_deck() -> list[HanabiCard]:
    """Build and shuffle the standard 50-card Hanabi deck (5 suits × 10 cards)."""
    cards: list[HanabiCard] = []
    cid = 1
    for suit in SUITS:
        for num in NUMBER_DISTRIBUTION:
            cards.append(HanabiCard(card_id=cid, color=suit, number=num))
            cid += 1
    _secure_shuffle(cards)
    return cards


@dataclass(slots=True)
class HanabiGame:
    """Authoritative 1v1 Cooperative Hanabi (烟花协奏 / 花火) engine.

    Strict asymmetric privacy invariants:
    - ``snapshot(viewer_is_player=True)`` exposes ``bot_hand`` with full
      ``color``/``number``, and ``human_hand`` with ONLY clue knowledge
      (NEVER exposing human's hidden ``color`` or ``number`` while active!).
    - ``snapshot(viewer_is_player=False)`` (spectator) exposes NEITHER hand's
      hidden ``color``/``number`` while active (masked clue-only views).
    """

    difficulty: Difficulty = "normal"
    first_actor: Literal["human", "bot", "random"] = "human"
    phase: HanabiPhase = "playing"
    turn: HanabiActor = "human"
    finished: bool = False
    coop_won: bool = False
    winner: str = ""
    draw: bool = False
    clues: int = MAX_CLUES
    fuses: int = MAX_FUSES
    final_turns_left: int | None = None
    fireworks: dict[str, int] = field(
        default_factory=lambda: {suit: 0 for suit in SUITS}
    )
    discard_pile: list[dict[str, Any]] = field(default_factory=list)
    human_hand: list[HanabiCard] = field(default_factory=list)
    bot_hand: list[HanabiCard] = field(default_factory=list)
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _deck: list[HanabiCard] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if self.first_actor == "random":
            starter: HanabiActor = secrets.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter

        if not self.human_hand and not self.bot_hand and not self._deck:
            deck = build_hanabi_deck()
            self.human_hand = [deck.pop() for _ in range(HAND_SIZE)]
            self.bot_hand = [deck.pop() for _ in range(HAND_SIZE)]
            self._deck = deck

    @property
    def score(self) -> int:
        return sum(self.fireworks.values())

    @property
    def deck_remaining(self) -> int:
        return len(self._deck)

    def give_clue(
        self, actor: HanabiActor, clue_type: ClueType, value: str | int
    ) -> dict[str, Any]:
        """Spend 1 clue token to reveal matching color or number in partner's hand."""
        self._require_turn(actor)
        if self.clues <= 0:
            raise ValueError("当前没有可用线索标记，请先弃牌或打出烟花")

        ctype = str(clue_type or "").strip().lower()
        target_hand = self.bot_hand if actor == "human" else self.human_hand
        partner: HanabiActor = "bot" if actor == "human" else "human"

        if ctype == "color":
            norm_val: str | int = str(value or "").strip().lower()
            if norm_val not in SUITS:
                raise ValueError("无效的烟花颜色线索")
            matched_slots = [
                idx for idx, card in enumerate(target_hand) if card.color == norm_val
            ]
            if not matched_slots:
                raise ValueError("颜色线索必须至少命中搭档手里的 1 张牌")
            for card in target_hand:
                if card.color == norm_val:
                    card.known_color = str(norm_val)
                else:
                    card.excluded_colors.add(str(norm_val))
        elif ctype == "number":
            if isinstance(value, str) and value.strip().isdigit():
                num_val = int(value.strip())
            elif _is_strict_int(value):
                num_val = int(value)
            else:
                raise ValueError("数字线索必须是 1 到 5 的整数")
            if not (1 <= num_val <= 5):
                raise ValueError("数字线索必须是 1 到 5 的整数")
            norm_val = num_val
            matched_slots = [
                idx for idx, card in enumerate(target_hand) if card.number == num_val
            ]
            if not matched_slots:
                raise ValueError("数字线索必须至少命中搭档手里的 1 张牌")
            for card in target_hand:
                if card.number == num_val:
                    card.known_number = num_val
                else:
                    card.excluded_numbers.add(num_val)
        else:
            raise ValueError("线索类型必须是 color 或 number")

        self.clues -= 1
        event: dict[str, Any] = {
            "action": "give_clue",
            "actor": actor,
            "target": partner,
            "clue_type": ctype,
            "value": norm_val,
            "matched_slots": matched_slots,
            "clues_remaining": self.clues,
        }
        self._advance_turn(actor, drew_last_card=False)
        event["finished"] = self.finished
        event["coop_won"] = self.coop_won
        event["winner"] = self.winner
        self._record_event(event)
        return dict(event)

    def play_card(self, actor: HanabiActor, slot_index: int) -> dict[str, Any]:
        """Play one card from ``actor``'s hand onto the fireworks tableau."""
        self._require_turn(actor)
        hand = self.human_hand if actor == "human" else self.bot_hand
        if not _is_strict_int(slot_index) or not (0 <= slot_index < len(hand)):
            raise ValueError("手牌槽位超出范围")

        card = hand.pop(slot_index)
        expected = self.fireworks[card.color] + 1
        success = card.number == expected
        clue_refunded = False

        if success:
            self.fireworks[card.color] = card.number
            if card.number == 5 and self.clues < MAX_CLUES:
                self.clues += 1
                clue_refunded = True
        else:
            self.fuses = max(0, self.fuses - 1)
            self.discard_pile.append({"color": card.color, "number": card.number})

        drew_last = self._draw_replacement(hand)

        if self.score >= MAX_SCORE:
            self._finish(coop_won=True)
        elif self.fuses <= 0:
            self._finish(coop_won=False)
        else:
            self._advance_turn(actor, drew_last_card=drew_last)

        event: dict[str, Any] = {
            "action": "play",
            "actor": actor,
            "slot_index": slot_index,
            "card": {"color": card.color, "number": card.number},
            "success": success,
            "clue_refunded": clue_refunded,
            "score": self.score,
            "fuses": self.fuses,
            "clues": self.clues,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }
        self._record_event(event)
        return dict(event)

    def discard_card(self, actor: HanabiActor, slot_index: int) -> dict[str, Any]:
        """Discard one card from ``actor``'s hand to recover +1 clue token."""
        self._require_turn(actor)
        if self.clues >= MAX_CLUES:
            raise ValueError("线索已满（8/8），不能弃牌，请先给出线索或打出烟花")
        hand = self.human_hand if actor == "human" else self.bot_hand
        if not _is_strict_int(slot_index) or not (0 <= slot_index < len(hand)):
            raise ValueError("手牌槽位超出范围")

        card = hand.pop(slot_index)
        self.discard_pile.append({"color": card.color, "number": card.number})
        self.clues = min(MAX_CLUES, self.clues + 1)
        drew_last = self._draw_replacement(hand)
        self._advance_turn(actor, drew_last_card=drew_last)

        event: dict[str, Any] = {
            "action": "discard",
            "actor": actor,
            "slot_index": slot_index,
            "card": {"color": card.color, "number": card.number},
            "clues": self.clues,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }
        self._record_event(event)
        return dict(event)

    def resign_human(self) -> None:
        """End the co-op session early as failed."""
        if self.finished:
            raise ValueError("本局烟花协奏已经结束")
        self._finish(coop_won=False)
        self._record_event({"action": "resign", "actor": "human", "winner": self.winner})

    def choose_bot_action(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> dict[str, Any]:
        """Choose a zero-cheat cooperative Bot action using ONLY legal Hanabi knowledge."""
        if self.finished or self.turn != "bot":
            raise ValueError("现在不是 Bot 的回合")
        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        use_counting = level == "hard"

        # 1. Play any 100% logically guaranteed playable card in Bot's own hand
        guaranteed_plays: list[tuple[int, int]] = []
        dead_slots: list[int] = []
        play_probs: list[tuple[float, int]] = []

        for idx, card in enumerate(self.bot_hand):
            possibilities = self._possible_identities(card, use_counting=use_counting)
            if not possibilities:
                continue
            playable_cnt = sum(
                1 for col, num in possibilities if self.fireworks[col] + 1 == num
            )
            dead_cnt = sum(
                1 for col, num in possibilities if self._is_dead_card(col, num)
            )
            prob = playable_cnt / len(possibilities)
            if playable_cnt == len(possibilities):
                # Prefer playing 5s (clue refund) and lower numbers first
                priority = 100 if card.known_number == 5 else (10 - (card.known_number or 3))
                guaranteed_plays.append((priority, idx))
            elif dead_cnt == len(possibilities):
                dead_slots.append(idx)
            else:
                play_probs.append((prob, idx))

        if guaranteed_plays:
            guaranteed_plays.sort(key=lambda item: (-item[0], -item[1]))
            return {"action": "play", "slot_index": guaranteed_plays[0][1]}

        # 2. Evaluate best clue for Human (when clues > 0 and human has cards)
        best_clue = self._best_clue_for_human(level) if (self.clues > 0 and self.human_hand) else None
        if best_clue is not None:
            clue_score, ctype, cval = best_clue
            # Give high-value clues eagerly when we have clues; hold last clue only for immediately playable cards
            min_threshold = 70 if self.clues == 1 else (30 if self.clues <= 3 else 12)
            if clue_score >= min_threshold or self.clues >= MAX_CLUES:
                return {"action": "give_clue", "clue_type": ctype, "value": cval}

        # 3. Controlled risky play if fuses are safe and a clued card has very high play probability
        if play_probs and self.fuses >= 2:
            play_probs.sort(key=lambda item: (-item[0], -item[1]))
            top_prob, top_idx = play_probs[0]
            risk_bar = 0.78 if level == "hard" else (0.68 if level == "normal" else 0.60)
            if top_prob >= risk_bar or (self.final_turns_left is not None and top_prob >= 0.5):
                return {"action": "play", "slot_index": top_idx}

        # 4. Discard safely when clues < MAX_CLUES
        if self.clues < MAX_CLUES and self.bot_hand:
            if dead_slots:
                return {"action": "discard", "slot_index": dead_slots[0]}
            # Classic chop: prefer oldest completely unclued card (avoid known 5s)
            unclued = [
                idx
                for idx, c in enumerate(self.bot_hand)
                if c.known_color is None and c.known_number is None
            ]
            if unclued:
                slot = unclued[0] if level != "easy" else rng.choice(unclued)
                return {"action": "discard", "slot_index": slot}
            non_fives = [
                idx for idx, c in enumerate(self.bot_hand) if c.known_number != 5
            ]
            return {"action": "discard", "slot_index": non_fives[0] if non_fives else 0}

        # 5. Clues == MAX_CLUES (cannot discard): give the best legal clue to Human
        if best_clue is not None:
            _, ctype, cval = best_clue
            return {"action": "give_clue", "clue_type": ctype, "value": cval}

        # Edge fallback if human hand is somehow empty
        return {"action": "play", "slot_index": 0}

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return strictly asymmetric privacy-safe Hanabi state."""
        reveal_all = self.finished
        # Human NEVER sees their own actual card color/number while active!
        human_view = [
            card.visible_view(idx) if reveal_all else card.hidden_view(idx)
            for idx, card in enumerate(self.human_hand)
        ]
        # Active player sees Bot's cards; spectators see masked clue-only backs while active!
        bot_view = [
            card.visible_view(idx)
            if (viewer_is_player or reveal_all)
            else card.hidden_view(idx)
            for idx, card in enumerate(self.bot_hand)
        ]
        return {
            "kind": "hanabi",
            "phase": self.phase,
            "turn": self.turn,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "draw": self.draw,
            "difficulty": self.difficulty,
            "score": self.score,
            "max_score": MAX_SCORE,
            "clues": self.clues,
            "max_clues": MAX_CLUES,
            "fuses": self.fuses,
            "max_fuses": MAX_FUSES,
            "deck_remaining": self.deck_remaining,
            "final_turns_left": self.final_turns_left,
            "fireworks": dict(self.fireworks),
            "discard_pile": [dict(item) for item in self.discard_pile],
            "bot_hand": bot_view,
            "human_hand": human_view,
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(item) for item in self.history[-24:]],
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    def _require_turn(self, actor: HanabiActor) -> None:
        if self.finished:
            raise ValueError("本局烟花协奏已经结束")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方行动")

    def _draw_replacement(self, hand: list[HanabiCard]) -> bool:
        if not self._deck:
            return False
        hand.append(self._deck.pop())
        return len(self._deck) == 0

    def _advance_turn(self, actor: HanabiActor, *, drew_last_card: bool) -> None:
        if self.finished:
            return
        if self.final_turns_left is not None:
            self.final_turns_left -= 1
            if self.final_turns_left <= 0:
                self._finish(coop_won=self.score >= WIN_SCORE_THRESHOLD)
                return
        elif drew_last_card:
            self.final_turns_left = 2
        self.turn = "bot" if actor == "human" else "human"

    def _finish(self, *, coop_won: bool) -> None:
        self.phase = "finished"
        self.finished = True
        self.coop_won = bool(coop_won)
        self.winner = "team" if self.coop_won else "failed"

    def _is_dead_card(self, color: str, number: int) -> bool:
        if number <= self.fireworks[color]:
            return True
        # Check if any lower required rank of this suit was completely discarded
        for req in range(self.fireworks[color] + 1, number):
            discarded = sum(
                1
                for item in self.discard_pile
                if item["color"] == color and item["number"] == req
            )
            if discarded >= COPIES_PER_NUMBER[req]:
                return True
        return False

    def _remaining_unseen_copies(self, color: str, number: int) -> int:
        total = COPIES_PER_NUMBER[number]
        seen = 0
        if self.fireworks[color] >= number:
            seen += 1
        seen += sum(
            1
            for item in self.discard_pile
            if item["color"] == color and item["number"] == number
        )
        seen += sum(
            1
            for card in self.human_hand
            if card.color == color and card.number == number
        )
        return max(0, total - seen)

    def _possible_identities(
        self, card: HanabiCard, *, use_counting: bool
    ) -> list[tuple[str, int]]:
        colors = (
            [card.known_color]
            if card.known_color is not None
            else [s for s in SUITS if s not in card.excluded_colors]
        )
        numbers = (
            [card.known_number]
            if card.known_number is not None
            else [n for n in range(1, 6) if n not in card.excluded_numbers]
        )
        pairs: list[tuple[str, int]] = []
        for col in colors:
            for num in numbers:
                if use_counting and self._remaining_unseen_copies(col, num) <= 0:
                    continue
                pairs.append((col, num))
        return pairs

    def _best_clue_for_human(
        self, level: Difficulty
    ) -> tuple[float, ClueType, str | int] | None:
        candidates: list[tuple[float, ClueType, str | int]] = []
        present_colors = sorted({c.color for c in self.human_hand})
        present_numbers = sorted({c.number for c in self.human_hand})

        for col in present_colors:
            score = self._score_clue("color", col, level)
            candidates.append((score, "color", col))
        for num in present_numbers:
            score = self._score_clue("number", num, level)
            candidates.append((score, "number", num))

        if not candidates:
            return None
        candidates.sort(key=lambda item: -item[0])
        return candidates[0]

    def _score_clue(
        self, clue_type: ClueType, value: str | int, level: Difficulty
    ) -> float:
        score = 0.0
        new_info_count = 0
        for idx, card in enumerate(self.human_hand):
            matches = (
                card.color == value if clue_type == "color" else card.number == value
            )
            if not matches:
                continue
            already_known = (
                card.known_color is not None
                if clue_type == "color"
                else card.known_number is not None
            )
            if not already_known:
                new_info_count += 1

            is_playable = self.fireworks[card.color] + 1 == card.number
            will_know_color = card.known_color is not None or clue_type == "color"
            will_know_number = card.known_number is not None or clue_type == "number"

            if is_playable:
                if not already_known:
                    score += 45.0
                if will_know_color and will_know_number and not (
                    card.known_color is not None and card.known_number is not None
                ):
                    score += 75.0
                elif (
                    clue_type == "number"
                    and value == 1
                    and all(v == 0 for v in self.fireworks.values())
                    and not already_known
                ):
                    score += 80.0
                if card.number == 5 and not already_known:
                    score += 35.0
            else:
                # Save a critical 5 on chop (slot 0) from accidental discard
                if (
                    card.number == 5
                    and clue_type == "number"
                    and not already_known
                    and idx == 0
                    and level != "easy"
                ):
                    score += 40.0
                elif not already_known and not self._is_dead_card(card.color, card.number):
                    score += 8.0
                else:
                    score -= 4.0

        if new_info_count == 0:
            score -= 25.0
        return score

    def _record_event(self, event: dict[str, Any]) -> None:
        self.last_event = dict(event)
        self.history.append(dict(event))
        del self.history[:-48]
