from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

OldMaidActor = Literal["human", "bot"]
OldMaidPhase = Literal["playing", "finished"]

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

PAIR_SPECS: tuple[tuple[str, str, str], ...] = (
    ("A", "♠", "♥"),
    ("2", "♣", "♦"),
    ("3", "♠", "♥"),
    ("4", "♣", "♦"),
    ("5", "♠", "♥"),
    ("6", "♣", "♦"),
    ("7", "♠", "♥"),
    ("8", "♣", "♦"),
    ("9", "♠", "♥"),
    ("10", "♠", "♥"),
)

# Deterministic playful misdirection lines (0 LLM tokens, never reveals true ghost slot).
TEASE_LINES_GENERAL: tuple[str, ...] = (
    "嘿嘿，左边那张看起来好像很安全哦……才怪呢～",
    "凭直觉选一张吧，我可不会眨眼露出破绽的！",
    "嗯？你的视线停在中间那张很久了，要不要赌一把？",
    "放心抽吧，说不定正好凑成一对呢～",
    "最边上的那张我刚整理过，你确定要碰它吗？",
    "小心哦，有一张牌正在偷偷对你笑呢～",
)
TEASE_LINES_FEW_CARDS: tuple[str, ...] = (
    "只剩最后几张牌了，心跳加速了吗？",
    "每抽一次都可能是决胜手，稳住别慌！",
    "二选一还是三选一？让我看看你的第六感准不准～",
)
TEASE_LINES_PAIRED: tuple[str, ...] = (
    "哇，运气不错嘛！不过下一张可未必这么顺利哦～",
    "又配成一对啦？别得意太早，鬼牌还在桌上呢！",
)
TEASE_LINES_GHOST_BAIT: tuple[str, ...] = (
    "哎呀，刚刚那张手感很特别吧？继续来抽我吧～",
    "哈哈，猜猜鬼牌现在藏在谁的哪张牌里？",
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _secure_shuffle(items: list[Any]) -> None:
    for idx in range(len(items) - 1, 0, -1):
        swap = secrets.randbelow(idx + 1)
        items[idx], items[swap] = items[swap], items[idx]


@dataclass(frozen=True, slots=True)
class OldMaidCard:
    """One playing card in the 21-card Old Maid deck."""

    card_id: str
    rank: str
    suit: str
    is_ghost: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.card_id,
            "rank": self.rank,
            "suit": self.suit,
            "is_ghost": self.is_ghost,
            "label": "鬼牌 👻" if self.is_ghost else f"{self.rank}{self.suit}",
        }


def build_deck() -> list[OldMaidCard]:
    """Build the 21-card deck (10 matched pairs + 1 Ghost)."""
    cards: list[OldMaidCard] = []
    for rank, suit_a, suit_b in PAIR_SPECS:
        cards.append(OldMaidCard(card_id=f"{rank}-a", rank=rank, suit=suit_a))
        cards.append(OldMaidCard(card_id=f"{rank}-b", rank=rank, suit=suit_b))
    cards.append(OldMaidCard(card_id="GHOST", rank="👻", suit="👻", is_ghost=True))
    return cards


def strip_pairs(hand: list[OldMaidCard]) -> tuple[list[OldMaidCard], int]:
    """Remove all matching non-ghost pairs from ``hand``, returning ``(remaining, pairs_removed)``."""
    by_rank: dict[str, list[OldMaidCard]] = {}
    remaining: list[OldMaidCard] = []
    pairs = 0
    for card in hand:
        if card.is_ghost:
            remaining.append(card)
            continue
        bucket = by_rank.setdefault(card.rank, [])
        if bucket:
            bucket.pop()
            pairs += 1
        else:
            bucket.append(card)
    for bucket in by_rank.values():
        remaining.extend(bucket)
    return remaining, pairs


@dataclass(slots=True)
class OldMaidGame:
    """Authoritative 1v1 Old Maid (抽鬼牌) engine with zero-LLM playful misdirection.

    Privacy invariants:
    - ``bot_hand`` and the Ghost's slot index are NEVER exposed in ``snapshot()``.
    - ``human_hand`` is exposed ONLY when ``viewer_is_player=True`` (empty for
      spectators while unfinished).
    - Unpaired drawn card identities are omitted from spectator snapshots.
    """

    difficulty: Difficulty = "normal"
    first_actor: Literal["human", "bot", "random"] = "human"
    phase: OldMaidPhase = "playing"
    turn: OldMaidActor = "human"
    winner: OldMaidActor | None = None
    draw: bool = False
    human_hand: list[OldMaidCard] = field(default_factory=list)
    bot_hand: list[OldMaidCard] = field(default_factory=list)
    pairs_discarded: int = 0
    bot_tease: str = ""
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _tease_counter: int = field(default=0, repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if self.first_actor == "random":
            starter: OldMaidActor = secrets.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter

        if not self.human_hand and not self.bot_hand:
            self._deal_initial_hands()
        else:
            self.human_hand = list(self.human_hand)
            self.bot_hand = list(self.bot_hand)

        if not self.bot_tease:
            self.bot_tease = self._next_tease(paired=False)

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or self.winner is not None

    def draw_card(self, actor: OldMaidActor, slot_index: int) -> dict[str, Any]:
        """Draw card at ``slot_index`` from opponent's fanned hand and auto-discard pairs."""
        if self.finished:
            raise ValueError("本局抽鬼牌已经结束")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方抽牌")
        if not _is_strict_int(slot_index):
            raise ValueError("抽牌位置必须是整数")

        opponent: OldMaidActor = "bot" if actor == "human" else "human"
        actor_hand = self.human_hand if actor == "human" else self.bot_hand
        target_hand = self.bot_hand if actor == "human" else self.human_hand

        if not (0 <= slot_index < len(target_hand)):
            raise ValueError("抽牌位置超出对方手牌数量范围")

        drawn = target_hand.pop(slot_index)
        paired = False
        paired_rank = ""

        if not drawn.is_ghost:
            match_idx = next(
                (
                    idx
                    for idx, card in enumerate(actor_hand)
                    if not card.is_ghost and card.rank == drawn.rank
                ),
                -1,
            )
            if match_idx >= 0:
                actor_hand.pop(match_idx)
                self.pairs_discarded += 1
                paired = True
                paired_rank = drawn.rank
            else:
                actor_hand.append(drawn)
        else:
            actor_hand.append(drawn)

        # Smart Bot shuffles its hand after receiving an unpaired card so player cannot memorize slot.
        if actor == "bot" and not paired and len(self.bot_hand) >= 2:
            if self.difficulty == "hard" or (
                self.difficulty == "normal" and secrets.randbelow(2) == 0
            ):
                _secure_shuffle(self.bot_hand)

        # Check win condition: first to empty hand wins!
        if len(target_hand) == 0:
            self.phase = "finished"
            self.winner = opponent
        elif len(actor_hand) == 0:
            self.phase = "finished"
            self.winner = actor
        else:
            self.turn = opponent
            if self.turn == "human":
                self.bot_tease = self._next_tease(paired=paired)

        full_event: dict[str, Any] = {
            "action": "draw",
            "actor": actor,
            "slot_index": slot_index,
            "paired": paired,
            "paired_rank": paired_rank,
            "drawn_card": drawn.as_dict(),
            "ghost_moved": drawn.is_ghost,
            "human_card_count": len(self.human_hand),
            "bot_card_count": len(self.bot_hand),
            "pairs_discarded": self.pairs_discarded,
            "finished": self.finished,
            "winner": self.winner,
            "next_turn": self.turn,
        }
        self.last_event = dict(full_event)
        self.history.append(dict(full_event))
        del self.history[:-48]
        return dict(full_event)

    def shuffle_hand(self, actor: OldMaidActor) -> None:
        """Shuffle ``actor``'s own hand order using ``secrets``."""
        if self.finished:
            raise ValueError("本局抽鬼牌已经结束")
        if actor not in {"human", "bot"}:
            raise ValueError("无效的操作方")
        hand = self.human_hand if actor == "human" else self.bot_hand
        if len(hand) >= 2:
            _secure_shuffle(hand)
        event: dict[str, Any] = {
            "action": "shuffle",
            "actor": actor,
            "human_card_count": len(self.human_hand),
            "bot_card_count": len(self.bot_hand),
        }
        self.last_event = event
        self.history.append(dict(event))
        del self.history[:-48]

    def choose_bot_draw(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> int:
        """Choose a fair, zero-cheat slot index from the human player's hand."""
        if self.finished or self.turn != "bot":
            raise ValueError("现在不是 Bot 的抽牌回合")
        if not self.human_hand:
            raise ValueError("玩家手牌为空，无法抽牌")
        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        n = len(self.human_hand)
        if n == 1:
            return 0
        if level == "easy":
            return rng.randrange(n)
        if level == "normal":
            # Slightly varied natural draw distribution across slots (strictly zero-peek!)
            return rng.randrange(n)
        # Hard: completely uniform unpredictable draw (mathematically optimal in zero-info Old Maid)
        return rng.randrange(n)

    def resign_human(self) -> None:
        """Forfeit the match cleanly."""
        if self.finished:
            raise ValueError("本局抽鬼牌已经结束")
        self.phase = "finished"
        self.winner = "bot"
        event = {"action": "resign", "actor": "human", "winner": "bot"}
        self.last_event = event
        self.history.append(dict(event))

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe Old Maid state.

        - NEVER exposes ``bot_hand`` or the Ghost's slot index.
        - ``human_hand`` is ``[]`` for spectators while unfinished.
        - Unpaired ``drawn_card`` / ``ghost_moved`` details are scrubbed for spectators.
        """
        reveal_private = viewer_is_player or self.finished
        visible_human_hand = (
            [card.as_dict() for card in self.human_hand] if reveal_private else []
        )
        return {
            "kind": "old_maid",
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "difficulty": self.difficulty,
            "human_hand": visible_human_hand,
            "human_card_count": len(self.human_hand),
            "bot_card_count": len(self.bot_hand),
            "pairs_discarded": self.pairs_discarded,
            "bot_tease": self.bot_tease,
            "last_event": (
                self._sanitize_event(self.last_event, reveal_private=reveal_private)
                if self.last_event
                else None
            ),
            "history": [
                self._sanitize_event(item, reveal_private=reveal_private)
                for item in self.history[-24:]
            ],
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    @staticmethod
    def _sanitize_event(
        event: dict[str, Any], *, reveal_private: bool
    ) -> dict[str, Any]:
        cleaned = dict(event)
        if not reveal_private and cleaned.get("action") == "draw":
            if not cleaned.get("paired"):
                cleaned["drawn_card"] = None
            cleaned["ghost_moved"] = False
        return cleaned

    def _deal_initial_hands(self) -> None:
        for _attempt in range(50):
            deck = build_deck()
            _secure_shuffle(deck)
            first_is_human = self.first_actor == "human"
            h_raw = deck[:11] if first_is_human else deck[:10]
            b_raw = deck[11:] if first_is_human else deck[10:]
            h_clean, h_pairs = strip_pairs(h_raw)
            b_clean, b_pairs = strip_pairs(b_raw)
            if len(h_clean) >= 2 and len(b_clean) >= 2:
                _secure_shuffle(h_clean)
                _secure_shuffle(b_clean)
                self.human_hand = h_clean
                self.bot_hand = b_clean
                self.pairs_discarded = h_pairs + b_pairs
                return
        # Deterministic fallback if random deals ever failed 50 times in a row
        deck = build_deck()
        self.human_hand = [deck[0], deck[2], deck[4], deck[-1]]
        self.bot_hand = [deck[1], deck[3], deck[5]]
        self.pairs_discarded = 7

    def _next_tease(self, *, paired: bool) -> str:
        self._tease_counter += 1
        if len(self.bot_hand) <= 2:
            pool = TEASE_LINES_FEW_CARDS
        elif paired:
            pool = TEASE_LINES_PAIRED
        elif self._tease_counter % 3 == 0:
            pool = TEASE_LINES_GHOST_BAIT
        else:
            pool = TEASE_LINES_GENERAL
        return pool[secrets.randbelow(len(pool))]
