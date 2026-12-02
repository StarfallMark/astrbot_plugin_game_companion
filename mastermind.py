from __future__ import annotations

import itertools
import random
import secrets
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

MastermindMode = Literal["crack", "duel"]
MastermindPhase = Literal["setup", "playing", "finished"]
MastermindActor = Literal["human", "bot"]

CODE_LENGTH = 4
COLOR_COUNT = 6
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
VALID_MODES: frozenset[str] = frozenset({"crack", "duel"})

COLORS: tuple[dict[str, Any], ...] = (
    {"id": 0, "key": "emerald", "name": "翡翠绿", "symbol": "◆"},
    {"id": 1, "key": "amber", "name": "琥珀金", "symbol": "●"},
    {"id": 2, "key": "ruby", "name": "红宝石", "symbol": "▲"},
    {"id": 3, "key": "sapphire", "name": "蓝宝石", "symbol": "■"},
    {"id": 4, "key": "amethyst", "name": "紫水晶", "symbol": "★"},
    {"id": 5, "key": "pearl", "name": "月光白", "symbol": "○"},
)

DIFFICULTY_RULES: dict[Difficulty, tuple[bool, int]] = {
    # (allow_duplicates, max_attempts)
    "easy": (False, 10),
    "normal": (True, 10),
    "hard": (True, 8),
}

_ALL_CODES_WITH_DUPES: tuple[tuple[int, int, int, int], ...] = tuple(
    itertools.product(range(COLOR_COUNT), repeat=CODE_LENGTH)
)
_ALL_CODES_DISTINCT: tuple[tuple[int, int, int, int], ...] = tuple(
    itertools.permutations(range(COLOR_COUNT), CODE_LENGTH)
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def evaluate_guess(
    secret: Sequence[int], guess: Sequence[int]
) -> tuple[int, int]:
    """Return ``(exact, misplaced)`` feedback (A/B) handling duplicate colors accurately."""
    exact = 0
    secret_rem = [0] * COLOR_COUNT
    guess_rem = [0] * COLOR_COUNT
    for s_val, g_val in zip(secret, guess):
        if s_val == g_val:
            exact += 1
        else:
            secret_rem[s_val] += 1
            guess_rem[g_val] += 1
    misplaced = sum(min(sc, gc) for sc, gc in zip(secret_rem, guess_rem))
    return exact, misplaced


def generate_secret_code(*, allow_duplicates: bool) -> list[int]:
    """Generate a cryptographically random 4-peg secret code using ``secrets``."""
    if allow_duplicates:
        return [secrets.randbelow(COLOR_COUNT) for _ in range(CODE_LENGTH)]
    pool = list(range(COLOR_COUNT))
    code: list[int] = []
    for _ in range(CODE_LENGTH):
        idx = secrets.randbelow(len(pool))
        code.append(pool.pop(idx))
    return code


@dataclass(slots=True)
class MastermindGame:
    """Authoritative 1v1 Mastermind (珠玑妙算) engine supporting Crack & Duel modes.

    Privacy invariant:
    - ``bot_secret`` is NEVER exposed in ``snapshot()`` while unfinished.
    - ``human_secret`` is hidden from spectators (``viewer_is_player=False``)
      while unfinished.
    """

    difficulty: Difficulty = "normal"
    mode: MastermindMode = "crack"
    phase: MastermindPhase = "playing"
    allow_duplicates: bool = True
    max_attempts: int = 10
    bot_secret: list[int] = field(default_factory=list)
    human_secret: list[int] = field(default_factory=list)
    human_guesses: list[dict[str, Any]] = field(default_factory=list)
    bot_guesses: list[dict[str, Any]] = field(default_factory=list)
    winner: MastermindActor | None = None
    draw: bool = False

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if self.mode not in VALID_MODES:
            raise ValueError("模式必须是 crack（破译模式）或 duel（双人互破竞速）")

        allow_dupes, attempts = DIFFICULTY_RULES[self.difficulty]
        self.allow_duplicates = allow_dupes
        self.max_attempts = attempts

        if self.bot_secret:
            self.bot_secret = self._validate_code(
                self.bot_secret, enforce_distinct=not self.allow_duplicates
            )
        else:
            self.bot_secret = generate_secret_code(
                allow_duplicates=self.allow_duplicates
            )

        if self.mode == "duel":
            if self.human_secret:
                self.human_secret = self._validate_code(
                    self.human_secret, enforce_distinct=not self.allow_duplicates
                )
                self.phase = "playing"
            else:
                self.phase = "setup"
        else:
            self.human_secret = []
            self.phase = "playing"

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or self.winner is not None or self.draw

    @property
    def attempts_remaining(self) -> int:
        return max(0, self.max_attempts - len(self.human_guesses))

    def set_mode(self, mode: MastermindMode) -> dict[str, Any]:
        """Switch between ``crack`` and ``duel`` before any guesses have been submitted."""
        if self.finished:
            raise ValueError("本局珠玑妙算已经结束")
        if self.human_guesses or self.bot_guesses:
            raise ValueError("开猜后不能切换模式")
        if mode not in VALID_MODES:
            raise ValueError("模式必须是 crack 或 duel")
        self.mode = mode
        self.bot_secret = generate_secret_code(allow_duplicates=self.allow_duplicates)
        self.human_secret = []
        self.phase = "setup" if mode == "duel" else "playing"
        return {"mode": self.mode, "phase": self.phase}

    def set_human_secret(
        self, code: Sequence[int] | None = None
    ) -> list[int]:
        """Set or randomize the human's secret 4-color code for ``duel`` mode."""
        if self.finished:
            raise ValueError("本局珠玑妙算已经结束")
        if self.mode != "duel":
            raise ValueError("只有双人互破竞速模式需要设置己方密码")
        if self.phase != "setup":
            raise ValueError("密码已锁定开战，不能再修改")
        if code is None:
            self.human_secret = generate_secret_code(
                allow_duplicates=self.allow_duplicates
            )
        else:
            self.human_secret = self._validate_code(
                code, enforce_distinct=not self.allow_duplicates
            )
        self.phase = "playing"
        return list(self.human_secret)

    def submit_human_guess(self, guess: Sequence[int]) -> dict[str, Any]:
        """Submit a 4-color guess against Bot's secret code."""
        if self.finished:
            raise ValueError("本局珠玑妙算已经结束")
        if self.phase != "playing":
            raise ValueError("请先设置己方秘密组合再开始竞速")
        if len(self.human_guesses) >= self.max_attempts:
            raise ValueError("本局猜测次数已用完")

        validated = self._validate_code(guess, enforce_distinct=False)
        exact, misplaced = evaluate_guess(self.bot_secret, validated)
        solved = exact == CODE_LENGTH
        entry: dict[str, Any] = {
            "attempt": len(self.human_guesses) + 1,
            "guess": validated,
            "exact": exact,
            "misplaced": misplaced,
            "solved": solved,
        }
        self.human_guesses.append(entry)

        if solved:
            self.phase = "finished"
            self.winner = "human"
        elif self.mode == "crack" and len(self.human_guesses) >= self.max_attempts:
            self.phase = "finished"
            self.winner = "bot"
        elif (
            self.mode == "duel"
            and len(self.human_guesses) >= self.max_attempts
            and len(self.bot_guesses) >= self.max_attempts
        ):
            self.phase = "finished"
            self.draw = True

        return {
            **entry,
            "finished": self.finished,
            "winner": self.winner,
            "draw": self.draw,
            "attempts_remaining": self.attempts_remaining,
        }

    def step_bot_guess(self, *, seed: int | None = None) -> dict[str, Any]:
        """Run one deterministic candidate-elimination Bot guess in ``duel`` mode."""
        if self.finished:
            raise ValueError("本局珠玑妙算已经结束")
        if self.mode != "duel":
            raise ValueError("破译模式下 Bot 不需要猜密码")
        if self.phase != "playing" or not self.human_secret:
            raise ValueError("请先设置己方秘密组合")
        if len(self.bot_guesses) >= self.max_attempts:
            raise ValueError("Bot 已用完本局猜测次数")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        guess = self._choose_bot_guess(rng)
        exact, misplaced = evaluate_guess(self.human_secret, guess)
        solved = exact == CODE_LENGTH
        entry: dict[str, Any] = {
            "attempt": len(self.bot_guesses) + 1,
            "guess": guess,
            "exact": exact,
            "misplaced": misplaced,
            "solved": solved,
        }
        self.bot_guesses.append(entry)

        if solved:
            self.phase = "finished"
            self.winner = "bot"
        elif (
            len(self.human_guesses) >= self.max_attempts
            and len(self.bot_guesses) >= self.max_attempts
        ):
            self.phase = "finished"
            self.draw = True

        return {
            **entry,
            "finished": self.finished,
            "winner": self.winner,
            "draw": self.draw,
        }

    def resign_human(self) -> None:
        """Allow the player to reveal the answer and forfeit."""
        if self.finished:
            raise ValueError("本局珠玑妙算已经结束")
        self.phase = "finished"
        self.winner = "bot"

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe Mastermind state.

        - ``bot_secret`` is ALWAYS ``[]`` while unfinished.
        - ``human_secret`` is ``[]`` for spectators while unfinished.
        """
        reveal_bot = self.finished
        reveal_human = viewer_is_player or self.finished
        return {
            "kind": "mastermind",
            "mode": self.mode,
            "phase": self.phase,
            "difficulty": self.difficulty,
            "code_length": CODE_LENGTH,
            "color_count": COLOR_COUNT,
            "allow_duplicates": self.allow_duplicates,
            "max_attempts": self.max_attempts,
            "colors": [dict(item) for item in COLORS],
            "human_guesses": [dict(item) for item in self.human_guesses],
            "bot_guesses": [dict(item) for item in self.bot_guesses],
            "human_secret": list(self.human_secret) if reveal_human else [],
            "bot_secret": list(self.bot_secret) if reveal_bot else [],
            "finished": self.finished,
            "winner": self.winner,
            "draw": self.draw,
            "attempts_remaining": self.attempts_remaining,
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    @staticmethod
    def _validate_code(
        code: Sequence[int], *, enforce_distinct: bool
    ) -> list[int]:
        if isinstance(code, (str, bytes)) or not isinstance(code, Sequence):
            raise ValueError("密码必须是 4 个宝石颜色索引组成的列表")
        items = list(code)
        if len(items) != CODE_LENGTH:
            raise ValueError(f"密码长度必须是 {CODE_LENGTH}")
        validated: list[int] = []
        for val in items:
            if not _is_strict_int(val) or not (0 <= val < COLOR_COUNT):
                raise ValueError(f"每个宝石颜色索引必须在 0 到 {COLOR_COUNT - 1} 之间")
            validated.append(val)
        if enforce_distinct and len(set(validated)) != CODE_LENGTH:
            raise ValueError("简单难度密码的 4 颗宝石不能重复")
        return validated

    def _choose_bot_guess(self, rng: random.Random) -> list[int]:
        universe = (
            _ALL_CODES_WITH_DUPES if self.allow_duplicates else _ALL_CODES_DISTINCT
        )
        prior_guesses = {tuple(item["guess"]) for item in self.bot_guesses}

        # Opening guess
        if not self.bot_guesses:
            palette = list(range(COLOR_COUNT))
            rng.shuffle(palette)
            if self.difficulty == "hard" and self.allow_duplicates:
                # Knuth-style balanced pair opening (permuted colors for variety)
                return [palette[0], palette[0], palette[1], palette[1]]
            if self.difficulty == "normal" and self.allow_duplicates:
                return [palette[0], palette[0], palette[1], palette[2]]
            if not self.allow_duplicates:
                return palette[:CODE_LENGTH]
            return [rng.randrange(COLOR_COUNT) for _ in range(CODE_LENGTH)]

        consistent = [
            code
            for code in universe
            if code not in prior_guesses
            and all(
                evaluate_guess(code, item["guess"])
                == (item["exact"], item["misplaced"])
                for item in self.bot_guesses
            )
        ]
        if not consistent:
            # Should never happen unless human_secret violated allow_duplicates
            fallback = [code for code in universe if code not in prior_guesses]
            return list(rng.choice(fallback or list(universe)))

        if len(consistent) == 1:
            return list(consistent[0])

        if self.difficulty == "easy":
            # Occasionally use only the most recent 2 clues so human has an edge in duel.
            if len(self.bot_guesses) >= 2 and rng.random() < 0.35:
                recent = self.bot_guesses[-2:]
                loose = [
                    code
                    for code in universe
                    if code not in prior_guesses
                    and all(
                        evaluate_guess(code, item["guess"])
                        == (item["exact"], item["misplaced"])
                        for item in recent
                    )
                ]
                if loose:
                    return list(rng.choice(loose))
            return list(rng.choice(consistent))

        if self.difficulty == "normal":
            return list(rng.choice(consistent))

        # Hard: Knuth minimax worst-case partition minimization
        if len(consistent) == 2:
            return list(consistent[0])

        # Bounded pool keeps worst-case latency under ~10ms on 2c2g VPS
        if len(consistent) <= 96:
            candidates = consistent
        else:
            candidates = rng.sample(consistent, 64)
        sample_targets = (
            consistent if len(consistent) <= 128 else rng.sample(consistent, 128)
        )

        best_code = candidates[0]
        best_worst = len(sample_targets) + 1
        best_expected_sq = float("inf")
        for candidate in candidates:
            buckets: dict[tuple[int, int], int] = {}
            worst = 0
            for target in sample_targets:
                fb = evaluate_guess(target, candidate)
                cnt = buckets.get(fb, 0) + 1
                buckets[fb] = cnt
                if cnt > worst:
                    worst = cnt
                    if worst > best_worst:
                        break
            if worst > best_worst:
                continue
            expected_sq = sum(c * c for c in buckets.values())
            if worst < best_worst or (
                worst == best_worst and expected_sq < best_expected_sq
            ):
                best_worst = worst
                best_expected_sq = expected_sq
                best_code = candidate
        return list(best_code)
