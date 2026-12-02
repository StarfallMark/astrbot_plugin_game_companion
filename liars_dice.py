from __future__ import annotations

import math
import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

LiarsDiceActor = Literal["human", "bot"]
LiarsDicePhase = Literal["bidding", "reveal", "finished"]
FirstActorChoice = Literal["human", "bot", "random"]

MIN_STARTING_DICE = 3
MAX_STARTING_DICE = 6
MIN_FACE = 1
MAX_FACE = 6
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})


def _roll_dice(count: int) -> list[int]:
    """Roll ``count`` fair six-sided dice sorted ascending using ``secrets``."""
    return sorted(secrets.randbelow(MAX_FACE) + 1 for _ in range(count))


def _binom_tail(min_successes: int, trials: int, prob: float) -> float:
    """Return P(X >= min_successes) for X ~ Binomial(trials, prob)."""
    if min_successes <= 0:
        return 1.0
    if min_successes > trials:
        return 0.0
    if prob <= 0.0:
        return 0.0
    if prob >= 1.0:
        return 1.0
    q = 1.0 - prob
    total = 0.0
    for k in range(min_successes, trials + 1):
        total += math.comb(trials, k) * (prob**k) * (q ** (trials - k))
    return min(1.0, max(0.0, total))


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(slots=True)
class LiarsDiceGame:
    """Authoritative 1v1 Liar's Dice (大话骰) engine with zero-LLM Bot AI.

    Privacy invariant:
    - ``snapshot(viewer_is_player=...)`` NEVER leaks ``bot_dice`` during active
      ``"bidding"``.
    - ``human_dice`` is shown only to the active player during ``"bidding"``
      (hidden from spectators until cup reveal or match finish).
    """

    difficulty: Difficulty = "normal"
    starting_dice: int = 5
    ones_wild: bool = True
    first_actor: FirstActorChoice = "human"
    phase: LiarsDicePhase = "bidding"
    round_number: int = 1
    turn: LiarsDiceActor = "human"
    winner: LiarsDiceActor | None = None
    draw: bool = False
    wild_active: bool = True
    human_dice: list[int] = field(default_factory=list)
    bot_dice: list[int] = field(default_factory=list)
    human_dice_count: int = 0
    bot_dice_count: int = 0
    current_bid: dict[str, Any] | None = None
    bid_history: list[dict[str, Any]] = field(default_factory=list)
    last_reveal: dict[str, Any] | None = None
    _next_starter: LiarsDiceActor = "human"

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        self.starting_dice = max(
            MIN_STARTING_DICE, min(int(self.starting_dice), MAX_STARTING_DICE)
        )
        self.ones_wild = bool(self.ones_wild)
        self.wild_active = self.ones_wild

        if self.first_actor == "random":
            starter: LiarsDiceActor = secrets.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter
        self._next_starter = starter

        if self.human_dice:
            self.human_dice = self._validate_dice_list(self.human_dice)
            self.human_dice_count = (
                self.human_dice_count or len(self.human_dice)
            )
        else:
            count = self.human_dice_count or self.starting_dice
            self.human_dice_count = max(1, min(int(count), MAX_STARTING_DICE))
            self.human_dice = _roll_dice(self.human_dice_count)

        if self.bot_dice:
            self.bot_dice = self._validate_dice_list(self.bot_dice)
            self.bot_dice_count = self.bot_dice_count or len(self.bot_dice)
        else:
            count = self.bot_dice_count or self.starting_dice
            self.bot_dice_count = max(1, min(int(count), MAX_STARTING_DICE))
            self.bot_dice = _roll_dice(self.bot_dice_count)

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or self.winner is not None

    @property
    def total_dice(self) -> int:
        if self.phase == "bidding":
            return len(self.human_dice) + len(self.bot_dice)
        return self.human_dice_count + self.bot_dice_count

    def bid(self, actor: LiarsDiceActor, quantity: int, face: int) -> dict[str, Any]:
        """Place a strictly higher bid (higher quantity, or same quantity & higher face)."""
        if self.finished:
            raise ValueError("本局大话骰已经结束")
        if self.phase != "bidding":
            raise ValueError("当前处于开盅展示阶段，请先进入下一回合")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方叫骰")
        if not (_is_strict_int(quantity) and _is_strict_int(face)):
            raise ValueError("叫骰数量和点数必须是整数")
        if not (MIN_FACE <= face <= MAX_FACE):
            raise ValueError("骰子点数必须在 1 到 6 之间")
        table_total = len(self.human_dice) + len(self.bot_dice)
        if not (1 <= quantity <= table_total):
            raise ValueError(f"叫骰数量必须在 1 到 {table_total} 之间")

        if self.current_bid is not None:
            prev_qty = int(self.current_bid["quantity"])
            prev_face = int(self.current_bid["face"])
            if (quantity, face) <= (prev_qty, prev_face):
                raise ValueError("新叫骰必须严格高于当前叫骰（数量更多，或同数量点数更大）")

        if self.wild_active and face == 1:
            # Bidding face 1 turns the rest of this round into a non-wild ("斋局") round.
            self.wild_active = False

        entry: dict[str, Any] = {
            "round_number": self.round_number,
            "step": len(self.bid_history) + 1,
            "actor": actor,
            "quantity": quantity,
            "face": face,
            "wild_active": self.wild_active,
        }
        self.current_bid = {
            "actor": actor,
            "quantity": quantity,
            "face": face,
            "round_number": self.round_number,
        }
        self.bid_history.append(entry)
        self.turn = "bot" if actor == "human" else "human"
        return dict(entry)

    def challenge(self, actor: LiarsDiceActor) -> dict[str, Any]:
        """Challenge the current bid ("开盅！"), reveal cups, and remove 1 die from loser."""
        if self.finished:
            raise ValueError("本局大话骰已经结束")
        if self.phase != "bidding":
            raise ValueError("当前不在叫骰阶段，无法开盅")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方开盅")
        if self.current_bid is None:
            raise ValueError("还没有人叫骰，不能开盅")

        bidder: LiarsDiceActor = self.current_bid["actor"]
        if bidder == actor:
            raise ValueError("不能质疑自己的叫骰")

        bid_qty = int(self.current_bid["quantity"])
        bid_face = int(self.current_bid["face"])
        all_dice = [*self.human_dice, *self.bot_dice]

        exact_count = sum(1 for die in all_dice if die == bid_face)
        wild_count = (
            sum(1 for die in all_dice if die == 1)
            if (self.wild_active and bid_face != 1)
            else 0
        )
        actual_count = exact_count + wild_count
        bid_succeeded = actual_count >= bid_qty

        round_winner: LiarsDiceActor = bidder if bid_succeeded else actor
        loser: LiarsDiceActor = actor if bid_succeeded else bidder

        if loser == "human":
            self.human_dice_count = max(0, self.human_dice_count - 1)
        else:
            self.bot_dice_count = max(0, self.bot_dice_count - 1)

        if self.human_dice_count == 0 or self.bot_dice_count == 0:
            self.phase = "finished"
            self.winner = round_winner
        else:
            self.phase = "reveal"
            self._next_starter = loser
            self.turn = loser

        reveal: dict[str, Any] = {
            "round_number": self.round_number,
            "challenger": actor,
            "bidder": bidder,
            "bid": {
                "actor": bidder,
                "quantity": bid_qty,
                "face": bid_face,
            },
            "human_dice": list(self.human_dice),
            "bot_dice": list(self.bot_dice),
            "exact_count": exact_count,
            "wild_count": wild_count,
            "actual_count": actual_count,
            "wild_active": self.wild_active,
            "bid_succeeded": bid_succeeded,
            "round_winner": round_winner,
            "loser": loser,
            "human_dice_remaining": self.human_dice_count,
            "bot_dice_remaining": self.bot_dice_count,
            "match_finished": self.finished,
            "match_winner": self.winner,
        }
        self.last_reveal = reveal
        return dict(reveal)

    def next_round(
        self,
        *,
        human_dice: list[int] | None = None,
        bot_dice: list[int] | None = None,
    ) -> dict[str, Any]:
        """Advance from reveal phase to the next bidding round with freshly rolled cups."""
        if self.finished:
            raise ValueError("本局大话骰已经结束")
        if self.phase != "reveal":
            raise ValueError("当前尚未开盅，无法进入下一回合")

        self.round_number += 1
        if human_dice is not None:
            validated = self._validate_dice_list(human_dice)
            if len(validated) != self.human_dice_count:
                raise ValueError("玩家骰子数量与剩余骰子数不一致")
            self.human_dice = validated
        else:
            self.human_dice = _roll_dice(self.human_dice_count)

        if bot_dice is not None:
            validated = self._validate_dice_list(bot_dice)
            if len(validated) != self.bot_dice_count:
                raise ValueError("Bot 骰子数量与剩余骰子数不一致")
            self.bot_dice = validated
        else:
            self.bot_dice = _roll_dice(self.bot_dice_count)

        self.current_bid = None
        self.bid_history = []
        self.wild_active = self.ones_wild
        self.phase = "bidding"
        self.turn = self._next_starter
        return {
            "round_number": self.round_number,
            "turn": self.turn,
            "wild_active": self.wild_active,
            "human_dice_count": self.human_dice_count,
            "bot_dice_count": self.bot_dice_count,
        }

    def resign_human(self) -> None:
        """Allow the human player to forfeit the match cleanly."""
        if self.finished:
            raise ValueError("本局大话骰已经结束")
        self.phase = "finished"
        self.winner = "bot"

    def choose_bot_action(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> dict[str, Any]:
        """Choose a legal Bot bid or challenge based on exact binomial probabilities."""
        if self.finished or self.phase != "bidding" or self.turn != "bot":
            raise ValueError("现在不是 Bot 的叫骰回合")

        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        unknown_dice = len(self.human_dice)
        table_total = len(self.human_dice) + len(self.bot_dice)

        if self.current_bid is None:
            qty, face = self._choose_opening_bid(level, unknown_dice, table_total, rng)
            return {"action": "bid", "quantity": qty, "face": face}

        cur_qty = int(self.current_bid["quantity"])
        cur_face = int(self.current_bid["face"])

        legal_bids = self._legal_higher_bids(cur_qty, cur_face, table_total)
        if not legal_bids:
            return {"action": "challenge"}

        p_current = self._bid_probability(cur_qty, cur_face, self.wild_active, unknown_dice)

        # Evaluate legal candidate raises within reasonable escalation window.
        window_bids = [
            (q, f) for (q, f) in legal_bids if q <= cur_qty + 2
        ] or legal_bids[:6]

        scored_bids: list[tuple[float, int, int]] = []
        for q, f in window_bids:
            next_wild = self.wild_active and (f != 1)
            prob = self._bid_probability(q, f, next_wild, unknown_dice)
            scored_bids.append((prob, q, f))

        if level == "easy":
            return self._choose_easy_response(
                p_current, scored_bids, cur_qty, rng
            )
        if level == "normal":
            return self._choose_normal_response(
                p_current, scored_bids, cur_qty, table_total, rng
            )
        return self._choose_hard_response(
            p_current, scored_bids, cur_qty, cur_face, unknown_dice, table_total, rng
        )

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe game state.

        - During ``"bidding"``: ``bot_dice`` is ALWAYS ``[]``; ``human_dice`` is
          shown ONLY when ``viewer_is_player=True``.
        - During ``"reveal"`` or ``"finished"``: both cups are lifted and shown.
        """
        cups_revealed = self.phase in {"reveal", "finished"}
        visible_human_dice = (
            list(self.human_dice) if (cups_revealed or viewer_is_player) else []
        )
        visible_bot_dice = list(self.bot_dice) if cups_revealed else []
        return {
            "kind": "liars_dice",
            "phase": self.phase,
            "round_number": self.round_number,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "difficulty": self.difficulty,
            "starting_dice": self.starting_dice,
            "ones_wild": self.ones_wild,
            "wild_active": self.wild_active,
            "human_dice_count": self.human_dice_count,
            "bot_dice_count": self.bot_dice_count,
            "total_dice": self.total_dice,
            "human_dice": visible_human_dice,
            "bot_dice": visible_bot_dice,
            "current_bid": dict(self.current_bid) if self.current_bid else None,
            "bid_history": [dict(item) for item in self.bid_history],
            "last_reveal": dict(self.last_reveal) if self.last_reveal else None,
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    @staticmethod
    def _validate_dice_list(dice: list[int]) -> list[int]:
        if not dice:
            raise ValueError("骰子列表不能为空")
        validated: list[int] = []
        for die in dice:
            if not _is_strict_int(die) or not (MIN_FACE <= die <= MAX_FACE):
                raise ValueError("骰子点数必须在 1 到 6 之间")
            validated.append(die)
        return sorted(validated)

    def _bot_matching_count(self, face: int, wild_active: bool) -> int:
        if wild_active and face != 1:
            return sum(1 for die in self.bot_dice if die == face or die == 1)
        return sum(1 for die in self.bot_dice if die == face)

    def _bid_probability(
        self, quantity: int, face: int, wild_active: bool, unknown_dice: int
    ) -> float:
        own = self._bot_matching_count(face, wild_active)
        needed = max(0, quantity - own)
        single_prob = (2.0 / 6.0) if (wild_active and face != 1) else (1.0 / 6.0)
        return _binom_tail(needed, unknown_dice, single_prob)

    @staticmethod
    def _legal_higher_bids(
        cur_qty: int, cur_face: int, table_total: int
    ) -> list[tuple[int, int]]:
        bids: list[tuple[int, int]] = []
        for f in range(cur_face + 1, MAX_FACE + 1):
            bids.append((cur_qty, f))
        for q in range(cur_qty + 1, table_total + 1):
            for f in range(MIN_FACE, MAX_FACE + 1):
                bids.append((q, f))
        return bids

    def _choose_opening_bid(
        self,
        level: Difficulty,
        unknown_dice: int,
        table_total: int,
        rng: random.Random,
    ) -> tuple[int, int]:
        # Prefer faces 2..6 while wilds are active so we preserve wild 1s,
        # unless Bot holds multiple 1s and plays strategically.
        faces = [2, 3, 4, 5, 6] if self.wild_active else [1, 2, 3, 4, 5, 6]
        best_face = max(
            faces,
            key=lambda f: (self._bot_matching_count(f, self.wild_active), f),
        )
        own = self._bot_matching_count(best_face, self.wild_active)
        expected_unknown = unknown_dice * (
            (2.0 / 6.0) if (self.wild_active and best_face != 1) else (1.0 / 6.0)
        )

        if level == "easy":
            qty = max(1, min(table_total, own if own >= 2 else max(1, int(own + expected_unknown * 0.5))))
            return qty, best_face

        if level == "normal":
            # Mostly honest expected-value opening with a mild 20% bluff chance.
            if rng.random() < 0.20:
                bluff_face = rng.choice(faces)
                qty = max(1, min(table_total, int(round(1 + expected_unknown))))
                return qty, bluff_face
            qty = max(1, min(table_total, int(round(own + expected_unknown * 0.65))))
            return qty, best_face

        # Hard: sharp expected-value pressure, occasional sneaky bluff or 斋局 surprise.
        ones_count = sum(1 for d in self.bot_dice if d == 1)
        if self.wild_active and ones_count >= 3 and rng.random() < 0.35:
            # Surprise 斋局 opening when loaded with 1s.
            qty = max(2, min(table_total, ones_count))
            return qty, 1
        if rng.random() < 0.16 and table_total >= 4:
            # Tactical bluff on a face Bot doesn't strongly hold to bait an early challenge.
            weak_faces = [f for f in faces if f != best_face]
            bluff_face = rng.choice(weak_faces) if weak_faces else best_face
            qty = min(table_total, max(1, int(round(1 + expected_unknown * 0.85))))
            return qty, bluff_face
        qty = max(1, min(table_total, int(math.floor(own + expected_unknown * 0.8))))
        return max(1, qty), best_face

    def _choose_easy_response(
        self,
        p_current: float,
        scored_bids: list[tuple[float, int, int]],
        cur_qty: int,
        rng: random.Random,
    ) -> dict[str, Any]:
        # Conservative honest play: challenges obvious overbids, avoids deep bluffs.
        if p_current < 0.24:
            return {"action": "challenge"}
        safe_bids = [
            (prob, q, f)
            for (prob, q, f) in scored_bids
            if prob >= 0.34 and q <= cur_qty + 1
        ]
        if safe_bids:
            safe_bids.sort(key=lambda item: (-item[0], item[1], item[2]))
            top = safe_bids[: min(3, len(safe_bids))]
            _, q, f = rng.choice(top)
            return {"action": "bid", "quantity": q, "face": f}
        if p_current < 0.45:
            return {"action": "challenge"}
        # Reluctant minimal raise if current bid looks very plausible.
        best_prob, q, f = max(scored_bids, key=lambda item: (item[0], -item[1], -item[2]))
        if best_prob < 0.14:
            return {"action": "challenge"}
        return {"action": "bid", "quantity": q, "face": f}

    def _choose_normal_response(
        self,
        p_current: float,
        scored_bids: list[tuple[float, int, int]],
        cur_qty: int,
        table_total: int,
        rng: random.Random,
    ) -> dict[str, Any]:
        best_prob, best_q, best_f = max(
            scored_bids, key=lambda item: (item[0], -item[1], -item[2])
        )
        # Challenge when current bid looks unlikely.
        if p_current < 0.30:
            return {"action": "challenge"}
        if p_current < 0.44 and best_prob < 0.24:
            return {"action": "challenge"}

        # Light bluff (~18% chance) if the stakes aren't near the ceiling yet.
        if cur_qty <= table_total - 2 and rng.random() < 0.18:
            minimal = [item for item in scored_bids if item[1] <= cur_qty + 1]
            if minimal:
                _, q, f = rng.choice(minimal[: min(4, len(minimal))])
                return {"action": "bid", "quantity": q, "face": f}

        if best_prob >= 0.24:
            # Prefer solid raises without jumping too many quantities at once.
            good = [
                item
                for item in scored_bids
                if item[0] >= max(0.24, best_prob - 0.08) and item[1] <= cur_qty + 1
            ]
            pool = good or [(best_prob, best_q, best_f)]
            pool.sort(key=lambda item: (-item[0], item[1], item[2]))
            _, q, f = rng.choice(pool[: min(2, len(pool))])
            return {"action": "bid", "quantity": q, "face": f}

        return {"action": "challenge"}

    def _choose_hard_response(
        self,
        p_current: float,
        scored_bids: list[tuple[float, int, int]],
        cur_qty: int,
        cur_face: int,
        unknown_dice: int,
        table_total: int,
        rng: random.Random,
    ) -> dict[str, Any]:
        # Mild Bayesian adjustment: opponent bidding (cur_qty, cur_face) slightly raises
        # the chance they hold at least 1 matching die when their bid isn't extreme.
        own_for_cur = self._bot_matching_count(cur_face, self.wild_active)
        needed_for_cur = max(0, cur_qty - own_for_cur)
        single_p = (2.0 / 6.0) if (self.wild_active and cur_face != 1) else (1.0 / 6.0)
        if needed_for_cur > unknown_dice:
            # Mathematically impossible! Spot-challenge 100% of the time.
            return {"action": "challenge"}

        # Posterior probability current bid is true given opponent chose to bid it.
        p_bayes = _binom_tail(
            max(0, needed_for_cur - 1),
            max(0, unknown_dice - 1),
            single_p,
        )
        p_est = 0.62 * p_current + 0.38 * p_bayes
        challenge_win_prob = 1.0 - p_est

        # Rank legal raises by probability while preferring minimal escalation.
        ranked = sorted(
            scored_bids,
            key=lambda item: (item[0] - 0.04 * (item[1] - cur_qty), -item[1], -item[2]),
            reverse=True,
        )
        best_prob, best_q, best_f = ranked[0]

        # Spot-challenge decisively when challenge EV beats raising.
        if challenge_win_prob >= 0.62 and best_prob < 0.45:
            return {"action": "challenge"}
        if p_current < 0.22 and best_prob < 0.35:
            return {"action": "challenge"}

        # Tactical bluff (~22%) when bidding is mid-stage and Bot wants to apply pressure.
        if (
            cur_qty <= table_total - 2
            and challenge_win_prob < 0.58
            and rng.random() < 0.22
        ):
            # Pick a credible minimal raise (same qty higher face or +1 qty) to pressure human.
            pressure = [
                item
                for item in ranked
                if item[1] <= cur_qty + 1 and item[0] >= 0.16
            ]
            if pressure:
                _, q, f = rng.choice(pressure[: min(3, len(pressure))])
                return {"action": "bid", "quantity": q, "face": f}

        if best_prob >= max(0.26, challenge_win_prob - 0.18):
            return {"action": "bid", "quantity": best_q, "face": best_f}

        return {"action": "challenge"}
