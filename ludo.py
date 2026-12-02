from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

LudoActor = Literal["human", "bot"]
LudoPhase = Literal["roll", "move", "finished"]

MIN_PLANES = 2
MAX_PLANES = 4
HANGAR_POS = -1
OUTER_LEN = 40
RUNWAY_START = 40
FINISH_POS = 45
HUMAN_START_OFFSET = 0
BOT_START_OFFSET = 20
JUMP_INTERVAL = 4
SHORTCUT_PROGRESS_FROM = 14
SHORTCUT_PROGRESS_TO = 26
MAX_CONSECUTIVE_SIXES = 3

# Progress tiles (0..39) where landing triggers a +4 same-color jump (never overshooting into runway)
JUMP_PROGRESS_TILES: frozenset[int] = frozenset({2, 6, 10, 18, 22, 26, 30, 34})
SHORTCUT_TILES: dict[str, dict[str, int]] = {
    "human": {"from": 14, "to": 26},
    "bot": {"from": 34, "to": 6},
}
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def pos_to_progress(actor: LudoActor, pos: int) -> int:
    """Convert global board position (``-1``, ``0..39``, ``40..44``, ``45``) to actor progress."""
    if pos == HANGAR_POS or pos >= RUNWAY_START:
        return pos
    if actor == "human":
        return pos
    return (pos - BOT_START_OFFSET) % OUTER_LEN


def progress_to_pos(actor: LudoActor, progress: int) -> int:
    """Convert actor progress (``-1``, ``0..39``, ``40..44``, ``45``) to global board position."""
    if progress == HANGAR_POS or progress >= RUNWAY_START:
        return progress
    offset = HUMAN_START_OFFSET if actor == "human" else BOT_START_OFFSET
    return (offset + progress) % OUTER_LEN


@dataclass(slots=True)
class LudoGame:
    """Authoritative 1v1 Flying Chess / Ludo (经典飞行棋) engine.

    Position encoding:
    - ``-1``: hangar (needs roll of 6 to launch)
    - ``0..39``: shared 40-cell outer loop (human starts at 0, bot starts at 20)
    - ``40..44``: private 5-cell home runway (safe from bumps)
    - ``45``: finished
    """

    difficulty: Difficulty = "normal"
    planes_per_side: int = 2
    first_actor: Literal["human", "bot", "random"] = "human"
    phase: LudoPhase = "roll"
    turn: LudoActor = "human"
    winner: LudoActor | None = None
    draw: bool = False
    human_planes: list[int] = field(default_factory=list)
    bot_planes: list[int] = field(default_factory=list)
    current_roll: int | None = None
    legal_plane_indices: list[int] = field(default_factory=list)
    consecutive_sixes: int = 0
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        self.planes_per_side = max(
            MIN_PLANES, min(int(self.planes_per_side), MAX_PLANES)
        )
        if self.first_actor == "random":
            starter: LudoActor = secrets.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter

        if not self.human_planes:
            self.human_planes = [HANGAR_POS] * self.planes_per_side
        else:
            self.human_planes = self._validate_planes(self.human_planes)
            self.planes_per_side = len(self.human_planes)

        if not self.bot_planes:
            self.bot_planes = [HANGAR_POS] * self.planes_per_side
        else:
            self.bot_planes = self._validate_planes(self.bot_planes)
            if len(self.bot_planes) != self.planes_per_side:
                raise ValueError("双方飞机数量必须一致")

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or self.winner is not None

    @property
    def human_finished_count(self) -> int:
        return sum(1 for pos in self.human_planes if pos == FINISH_POS)

    @property
    def bot_finished_count(self) -> int:
        return sum(1 for pos in self.bot_planes if pos == FINISH_POS)

    def roll(self, actor: LudoActor, *, value: int | None = None) -> dict[str, Any]:
        """Roll 1d6, compute legal plane indices, and auto-pass if none exist or 3 sixes occur."""
        if self.finished:
            raise ValueError("本局飞行棋已经结束")
        if self.phase != "roll":
            raise ValueError("请先选择要移动的飞机")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方掷骰")

        if value is None:
            rolled = secrets.randbelow(6) + 1
        else:
            if not _is_strict_int(value) or not (1 <= value <= 6):
                raise ValueError("骰子点数必须在 1 到 6 之间")
            rolled = value

        self.current_roll = rolled
        opponent: LudoActor = "bot" if actor == "human" else "human"

        if rolled == 6:
            self.consecutive_sixes += 1
        else:
            self.consecutive_sixes = 0

        if self.consecutive_sixes >= MAX_CONSECUTIVE_SIXES:
            self.consecutive_sixes = 0
            self.legal_plane_indices = []
            self.phase = "roll"
            self.turn = opponent
            event: dict[str, Any] = {
                "action": "roll",
                "actor": actor,
                "roll": rolled,
                "legal_plane_indices": [],
                "auto_passed": True,
                "three_sixes_forfeit": True,
                "next_turn": self.turn,
            }
            self._record_event(event)
            return dict(event)

        planes = self.human_planes if actor == "human" else self.bot_planes
        legal = [
            idx
            for idx, pos in enumerate(planes)
            if (pos == HANGAR_POS and rolled == 6) or (0 <= pos < FINISH_POS)
        ]

        if not legal:
            self.legal_plane_indices = []
            self.phase = "roll"
            self.turn = opponent
            self.consecutive_sixes = 0
            event = {
                "action": "roll",
                "actor": actor,
                "roll": rolled,
                "legal_plane_indices": [],
                "auto_passed": True,
                "three_sixes_forfeit": False,
                "next_turn": self.turn,
            }
            self._record_event(event)
            return dict(event)

        self.legal_plane_indices = legal
        self.phase = "move"
        event = {
            "action": "roll",
            "actor": actor,
            "roll": rolled,
            "legal_plane_indices": list(legal),
            "auto_passed": False,
            "three_sixes_forfeit": False,
            "next_turn": self.turn,
        }
        self._record_event(event)
        return dict(event)

    def move_plane(self, actor: LudoActor, plane_index: int) -> dict[str, Any]:
        """Move one legal plane using ``current_roll``, resolving jumps, shortcuts, and bumps."""
        if self.finished:
            raise ValueError("本局飞行棋已经结束")
        if self.phase != "move" or self.current_roll is None:
            raise ValueError("请先掷骰子再移动飞机")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方移动")
        if not _is_strict_int(plane_index) or plane_index not in self.legal_plane_indices:
            raise ValueError("该飞机当前不能移动")

        roll = self.current_roll
        planes = self.human_planes if actor == "human" else self.bot_planes
        opp_planes = self.bot_planes if actor == "human" else self.human_planes
        opponent: LudoActor = "bot" if actor == "human" else "human"

        sim = self._simulate_move(actor, planes[plane_index], roll, opp_planes)

        # Commit plane movement & bumps
        planes[plane_index] = sim["to_pos"]
        for bumped_idx in sim["bumped"]:
            opp_planes[bumped_idx] = HANGAR_POS

        self.legal_plane_indices = []
        finished_plane = sim["to_pos"] == FINISH_POS
        bonus_roll = False

        if all(pos == FINISH_POS for pos in planes):
            self.phase = "finished"
            self.winner = actor
        else:
            bonus_roll = roll == 6
            self.phase = "roll"
            if bonus_roll:
                self.turn = actor
            else:
                self.turn = opponent
                self.consecutive_sixes = 0

        event: dict[str, Any] = {
            "action": "move",
            "actor": actor,
            "roll": roll,
            "plane_index": plane_index,
            "from_pos": sim["from_pos"],
            "to_pos": sim["to_pos"],
            "steps": sim["steps"],
            "launched": sim["launched"],
            "jumped": sim["jumped"],
            "shortcut": sim["shortcut"],
            "bounced": sim["bounced"],
            "bumped": sim["bumped"],
            "finished_plane": finished_plane,
            "bonus_roll": bonus_roll,
            "finished": self.finished,
            "winner": self.winner,
            "next_turn": self.turn,
        }
        self._record_event(event)
        return dict(event)

    def choose_bot_plane(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> int:
        """Select a legal plane for the Bot using deterministic tactical scoring."""
        if self.finished or self.phase != "move" or self.turn != "bot":
            raise ValueError("现在不是 Bot 的选机回合")
        if not self.legal_plane_indices or self.current_roll is None:
            raise ValueError("Bot 当前没有可移动的飞机")

        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        if len(self.legal_plane_indices) == 1:
            return self.legal_plane_indices[0]

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        if level == "easy" and rng.random() < 0.55:
            return rng.choice(self.legal_plane_indices)

        scored: list[tuple[float, int]] = []
        for idx in self.legal_plane_indices:
            sim = self._simulate_move(
                "bot", self.bot_planes[idx], self.current_roll, self.human_planes
            )
            score = self._score_move(sim, level)
            scored.append((score, idx))

        best_score = max(val for val, _idx in scored)
        tol = 8.0 if level == "normal" else 0.001
        best_choices = [idx for val, idx in scored if val >= best_score - tol]
        return rng.choice(best_choices)

    def resign_human(self) -> None:
        """Forfeit the match cleanly."""
        if self.finished:
            raise ValueError("本局飞行棋已经结束")
        self.phase = "finished"
        self.winner = "bot"
        self.legal_plane_indices = []
        self._record_event({"action": "resign", "actor": "human", "winner": "bot"})

    def snapshot(self) -> dict[str, Any]:
        """Return full public Ludo board state."""
        return {
            "kind": "ludo",
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "difficulty": self.difficulty,
            "planes_per_side": self.planes_per_side,
            "human_planes": list(self.human_planes),
            "bot_planes": list(self.bot_planes),
            "current_roll": self.current_roll,
            "legal_plane_indices": list(self.legal_plane_indices),
            "consecutive_sixes": self.consecutive_sixes,
            "shortcut_tiles": {
                side: dict(info) for side, info in SHORTCUT_TILES.items()
            },
            "jump_interval": JUMP_INTERVAL,
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(item) for item in self.history[-24:]],
        }

    def public_snapshot(self) -> dict[str, Any]:
        """Alias for ``snapshot()``."""
        return self.snapshot()

    @staticmethod
    def _validate_planes(planes: list[int]) -> list[int]:
        if not (MIN_PLANES <= len(planes) <= MAX_PLANES):
            raise ValueError("每方飞机数必须在 2 到 4 架之间")
        validated: list[int] = []
        for pos in planes:
            if not _is_strict_int(pos) or not (HANGAR_POS <= pos <= FINISH_POS):
                raise ValueError("飞机坐标无效")
            validated.append(pos)
        return validated

    @staticmethod
    def _simulate_move(
        actor: LudoActor,
        from_pos: int,
        roll: int,
        opp_planes: list[int],
    ) -> dict[str, Any]:
        launched = False
        jumped = False
        shortcut = False
        bounced = False
        bumped_set: set[int] = set()
        steps: list[int] = []

        def check_bump(tile: int) -> None:
            if 0 <= tile < OUTER_LEN:
                for opp_idx, opp_pos in enumerate(opp_planes):
                    if opp_pos == tile:
                        bumped_set.add(opp_idx)

        if from_pos == HANGAR_POS:
            launched = True
            to_progress = 0
            to_pos = progress_to_pos(actor, 0)
            steps.append(to_pos)
            check_bump(to_pos)
        else:
            from_progress = pos_to_progress(actor, from_pos)
            raw_progress = from_progress + roll
            if raw_progress > FINISH_POS:
                bounced = True
                to_progress = FINISH_POS - (raw_progress - FINISH_POS)
                for p in range(from_progress + 1, FINISH_POS + 1):
                    steps.append(progress_to_pos(actor, p))
                for p in range(FINISH_POS - 1, to_progress - 1, -1):
                    steps.append(progress_to_pos(actor, p))
            else:
                to_progress = raw_progress
                for p in range(from_progress + 1, to_progress + 1):
                    steps.append(progress_to_pos(actor, p))

            to_pos = progress_to_pos(actor, to_progress)
            check_bump(to_pos)

            if 0 <= to_progress < OUTER_LEN:
                if to_progress == SHORTCUT_PROGRESS_FROM:
                    shortcut = True
                    to_progress = SHORTCUT_PROGRESS_TO
                    to_pos = progress_to_pos(actor, to_progress)
                    steps.append(to_pos)
                    check_bump(to_pos)
                elif to_progress in JUMP_PROGRESS_TILES:
                    jumped = True
                    to_progress += JUMP_INTERVAL
                    to_pos = progress_to_pos(actor, to_progress)
                    steps.append(to_pos)
                    check_bump(to_pos)
                    if to_progress == SHORTCUT_PROGRESS_FROM:
                        shortcut = True
                        to_progress = SHORTCUT_PROGRESS_TO
                        to_pos = progress_to_pos(actor, to_progress)
                        steps.append(to_pos)
                        check_bump(to_pos)

        return {
            "from_pos": from_pos,
            "to_pos": to_pos,
            "to_progress": to_progress,
            "steps": steps,
            "launched": launched,
            "jumped": jumped,
            "shortcut": shortcut,
            "bounced": bounced,
            "bumped": sorted(bumped_set),
        }

    def _score_move(self, sim: dict[str, Any], level: Difficulty) -> float:
        score = 0.0
        to_pos = sim["to_pos"]
        from_pos = sim["from_pos"]
        to_progress = sim["to_progress"]

        if to_pos == FINISH_POS:
            score += 1000.0
        if sim["bumped"]:
            score += 320.0 * len(sim["bumped"])
        if sim["shortcut"]:
            score += 240.0
        if sim["launched"]:
            score += 170.0
        if from_pos < RUNWAY_START <= to_pos:
            score += 190.0
        if sim["jumped"]:
            score += 85.0
        if sim["bounced"]:
            score -= 35.0
        score += 1.8 * max(0, to_progress)

        if level == "hard":
            # Reward escaping threats and penalize landing right in front of human planes.
            if 0 <= from_pos < OUTER_LEN:
                score += 45.0 * self._threat_count(from_pos, self.human_planes)
            if 0 <= to_pos < OUTER_LEN:
                remaining_humans = [
                    pos
                    for idx, pos in enumerate(self.human_planes)
                    if idx not in sim["bumped"]
                ]
                score -= 85.0 * self._threat_count(to_pos, remaining_humans)

        return score

    @staticmethod
    def _threat_count(tile: int, opp_planes: list[int]) -> int:
        threats = 0
        for opp_pos in opp_planes:
            if 0 <= opp_pos < OUTER_LEN:
                dist = (tile - opp_pos) % OUTER_LEN
                if 1 <= dist <= 6:
                    threats += 1
        return threats

    def _record_event(self, event: dict[str, Any]) -> None:
        self.last_event = dict(event)
        self.history.append(dict(event))
        del self.history[:-48]
