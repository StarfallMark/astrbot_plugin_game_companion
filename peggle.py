from __future__ import annotations

import math
import random
import secrets
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

PeggleActor = Literal["human", "bot"]
PegglePhase = Literal["playing", "finished"]
PeggleWinner = Literal["human", "bot", "draw", ""]
PegKind = Literal["star", "core", "prism", "nova"]

# Normalized deterministic 2D arena constants
WIDTH = 600.0
HEIGHT = 680.0
LAUNCHER_X = 300.0
LAUNCHER_Y = 44.0
BARREL_LEN = 26.0
R_BALL = 8.5
R_PEG = 13.0
COLLISION_DIST = R_BALL + R_PEG
COLLISION_DIST_SQ = COLLISION_DIST * COLLISION_DIST
GRAVITY = 560.0
V_LAUNCH = 620.0
DT = 1.0 / 120.0
WALL_RESTITUTION = 0.86
PEG_RESTITUTION = 0.84

MIN_ANGLE_DEG = -76.0
MAX_ANGLE_DEG = 76.0

BUCKET_Y = 648.0
BUCKET_WIDTH = 112.0
BUCKET_HALF_WIDTH = BUCKET_WIDTH * 0.5
BUCKET_CENTER_X = 300.0
BUCKET_AMPLITUDE = 215.0
BUCKET_OMEGA = 1.35
BUCKET_BONUS_POINTS = 500

NOVA_RADIUS = 82.0
NOVA_RADIUS_SQ = NOVA_RADIUS * NOVA_RADIUS

MAX_STEPS = 1600
STUCK_TICKS_THRESHOLD = int(round(0.6 / DT))  # 72 ticks = 0.6s
STUCK_SPEED_SQ = 45.0 * 45.0
STUCK_RADIUS_SQ = 14.0 * 14.0
MAX_PATH_POINTS = 156

INITIAL_SHOTS = 10
MAX_BUCKET_REFUNDS = 3
FEVER_COMBO_THRESHOLD = 8

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

PEG_BASE_SCORES: dict[PegKind, int] = {
    "star": 100,
    "core": 250,
    "prism": 300,
    "nova": 200,
}

CONSTELLATION_IDS: tuple[str, ...] = (
    "star_sanctuary",
    "jade_rings",
    "neon_galaxy",
)

CONSTELLATION_NAMES: dict[str, str] = {
    "star_sanctuary": "星穹圣殿",
    "jade_rings": "翠影双环",
    "neon_galaxy": "霓虹银河",
}

_CONSTELLATION_ALIASES: dict[str, str] = {
    "star_sanctuary": "star_sanctuary",
    "星穹圣殿": "star_sanctuary",
    "jade_rings": "jade_rings",
    "翠影双环": "jade_rings",
    "neon_galaxy": "neon_galaxy",
    "霓虹银河": "neon_galaxy",
}


def _build_star_sanctuary() -> tuple[tuple[float, float, PegKind], ...]:
    rows: list[tuple[list[int], list[int], list[PegKind]]] = [
        # Row 1: Cathedral Arch Crown (7: 3 core, 4 star)
        (
            [120, 180, 240, 300, 360, 420, 480],
            [204, 178, 162, 156, 162, 178, 204],
            ["star", "core", "star", "core", "star", "core", "star"],
        ),
        # Row 2: Upper Prism Wing Gallery (8: 2 core, 2 prism, 4 star)
        (
            [76, 140, 204, 268, 332, 396, 460, 524],
            [268, 250, 242, 236, 236, 242, 250, 268],
            ["star", "prism", "core", "star", "star", "core", "prism", "star"],
        ),
        # Row 3: Astral Halo Upper (7: 4 core, 3 star)
        (
            [108, 172, 236, 300, 364, 428, 492],
            [328, 314, 304, 298, 304, 314, 328],
            ["core", "star", "core", "star", "core", "star", "core"],
        ),
        # Row 4: Twin Nova Sanctum (8: 4 core, 2 nova, 2 star)
        (
            [74, 138, 206, 270, 330, 394, 462, 526],
            [394, 382, 376, 370, 370, 376, 382, 394],
            ["star", "core", "nova", "core", "core", "nova", "core", "star"],
        ),
        # Row 5: Lower Choir Arc (7: 3 core, 4 star)
        (
            [108, 172, 236, 300, 364, 428, 492],
            [462, 446, 444, 448, 444, 446, 462],
            ["star", "star", "core", "core", "core", "star", "star"],
        ),
        # Row 6: Sanctuary Base Pillars (7: 2 core, 5 star)
        (
            [84, 156, 228, 300, 372, 444, 516],
            [532, 518, 524, 536, 524, 518, 532],
            ["star", "core", "star", "star", "star", "core", "star"],
        ),
    ]
    pegs: list[tuple[float, float, PegKind]] = []
    for xs, ys, kinds in rows:
        for x, y, kind in zip(xs, ys, kinds):
            pegs.append((float(x), float(y), kind))
    return tuple(pegs)


def _build_jade_rings() -> tuple[tuple[float, float, PegKind], ...]:
    pegs: list[tuple[float, float, PegKind]] = [
        # Top Crown Arch (7: 3 core, 4 star)
        (96.0, 200.0, "star"),
        (164.0, 174.0, "core"),
        (232.0, 160.0, "star"),
        (300.0, 156.0, "core"),
        (368.0, 160.0, "star"),
        (436.0, 174.0, "core"),
        (504.0, 200.0, "star"),
        # Upper Flanks & Twin Prisms (4: 2 prism, 2 star)
        (76.0, 258.0, "star"),
        (242.0, 230.0, "prism"),
        (358.0, 230.0, "prism"),
        (524.0, 258.0, "star"),
    ]
    # Left & Right Orbital Jade Rings (9 each = 18: 8 core, 8 star, 2 nova)
    for cx in (168.0, 432.0):
        pegs.append((cx, 356.0, "nova"))
        for k in range(8):
            ang = math.radians(k * 45.0)
            px = round(cx + 78.0 * math.cos(ang), 1)
            py = round(356.0 + 78.0 * math.sin(ang), 1)
            pegs.append((px, py, "core" if k % 2 == 0 else "star"))
    # Central Jade Spine (3: 3 core)
    pegs.extend(
        [
            (300.0, 290.0, "core"),
            (300.0, 356.0, "core"),
            (300.0, 422.0, "core"),
        ]
    )
    # Lower Outer Flanks (4: 2 core, 2 star)
    pegs.extend(
        [
            (58.0, 424.0, "star"),
            (74.0, 496.0, "core"),
            (542.0, 424.0, "star"),
            (526.0, 496.0, "core"),
        ]
    )
    # Bottom Cascade Crescent (8: 2 core, 6 star)
    pegs.extend(
        [
            (134.0, 494.0, "core"),
            (218.0, 492.0, "star"),
            (382.0, 492.0, "star"),
            (466.0, 494.0, "core"),
            (176.0, 548.0, "star"),
            (258.0, 548.0, "star"),
            (342.0, 548.0, "star"),
            (424.0, 548.0, "star"),
        ]
    )
    return tuple(pegs)


def _build_neon_galaxy() -> tuple[tuple[float, float, PegKind], ...]:
    # 180-degree point-symmetric twin-arm spiral galaxy centered at (300, 356)
    # 22 upper-half points mirrored into 44 pegs: 18 core, 22 star, 2 prism, 2 nova
    half: tuple[tuple[float, float, PegKind], ...] = (
        (246.0, 330.0, "nova"),
        (178.0, 342.0, "core"),
        (108.0, 352.0, "star"),
        (312.0, 294.0, "core"),
        (234.0, 260.0, "core"),
        (160.0, 276.0, "star"),
        (88.0, 286.0, "core"),
        (382.0, 274.0, "star"),
        (454.0, 288.0, "core"),
        (524.0, 304.0, "star"),
        (366.0, 208.0, "core"),
        (438.0, 218.0, "star"),
        (510.0, 232.0, "core"),
        (296.0, 224.0, "prism"),
        (294.0, 158.0, "star"),
        (222.0, 188.0, "star"),
        (152.0, 206.0, "core"),
        (84.0, 218.0, "star"),
        (368.0, 154.0, "star"),
        (444.0, 160.0, "core"),
        (146.0, 152.0, "star"),
        (72.0, 162.0, "star"),
    )
    pegs: list[tuple[float, float, PegKind]] = []
    for x, y, kind in half:
        pegs.append((x, y, kind))
        pegs.append((round(600.0 - x, 1), round(712.0 - y, 1), kind))
    return tuple(pegs)


CONSTELLATION_LAYOUTS: dict[str, tuple[tuple[float, float, PegKind], ...]] = {
    "star_sanctuary": _build_star_sanctuary(),
    "jade_rings": _build_jade_rings(),
    "neon_galaxy": _build_neon_galaxy(),
}


def bucket_x(t: float, phase: float) -> float:
    """Deterministic horizontal center of the moving energy bucket at time ``t``."""
    return BUCKET_CENTER_X + BUCKET_AMPLITUDE * math.sin(BUCKET_OMEGA * t + phase)


def combo_multiplier(combo: int) -> int:
    """Progressive combo multiplier: ``1 + combo // 4``."""
    return 1 + max(0, int(combo)) // 4


def fever_multiplier(cores_remaining: int) -> int:
    """Core-scarcity Fever multiplier: 1x -> 2x (<=8) -> 3x (<=3) -> 5x (last core)."""
    rem = int(cores_remaining)
    if rem <= 1:
        return 5
    if rem <= 3:
        return 3
    if rem <= 8:
        return 2
    return 1


def _validate_angle(angle_deg: Any) -> float:
    if isinstance(angle_deg, bool) or not isinstance(angle_deg, (int, float)):
        raise ValueError("发射角度必须是数字")
    val = float(angle_deg)
    if not math.isfinite(val):
        raise ValueError("发射角度必须是有限数值")
    if val < MIN_ANGLE_DEG - 1e-9 or val > MAX_ANGLE_DEG + 1e-9:
        raise ValueError(
            f"发射角度必须在 {MIN_ANGLE_DEG:.0f}° 到 +{MAX_ANGLE_DEG:.0f}° 之间"
        )
    return max(MIN_ANGLE_DEG, min(MAX_ANGLE_DEG, val))


@dataclass(slots=True)
class PegglePeg:
    """One glowing rune peg on the Arcane Peggle arena."""

    id: int
    x: float
    y: float
    kind: PegKind
    alive: bool = True

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "x": self.x,
            "y": self.y,
            "kind": self.kind,
            "alive": self.alive,
        }


def _downsample_path(
    raw_points: list[tuple[float, float, float, bool]],
    max_points: int = MAX_PATH_POINTS,
) -> list[list[float]]:
    """Compact trajectory to <= ``max_points`` keyframes while preserving all bounce/hit vertices."""
    if len(raw_points) <= max_points:
        return [
            [round(x, 1), round(y, 1), round(t, 3)]
            for x, y, t, _key in raw_points
        ]

    # Always keep index 0, last index, and every collision/bounce keyframe
    last_idx = len(raw_points) - 1
    kept_indices: set[int] = {0, last_idx}
    for idx, (_x, _y, _t, is_key) in enumerate(raw_points):
        if is_key:
            kept_indices.add(idx)

    if len(kept_indices) >= max_points:
        # Rare ultra-long pinball bounce chain: thin evenly while retaining start and end
        ordered_keys = sorted(kept_indices)
        stride = (len(ordered_keys) - 1) / float(max_points - 1)
        picked = {ordered_keys[0], ordered_keys[-1]}
        for slot in range(1, max_points - 1):
            picked.add(ordered_keys[int(round(slot * stride))])
        final_indices = sorted(picked)
    else:
        budget = max_points - len(kept_indices)
        non_key = [idx for idx in range(len(raw_points)) if idx not in kept_indices]
        if len(non_key) <= budget:
            kept_indices.update(non_key)
        else:
            step = len(non_key) / float(budget)
            for slot in range(budget):
                kept_indices.add(non_key[int(slot * step)])
        final_indices = sorted(kept_indices)

    return [
        [round(raw_points[i][0], 1), round(raw_points[i][1], 1), round(raw_points[i][2], 3)]
        for i in final_indices
    ]


@dataclass(slots=True)
class PeggleGame:
    """Authoritative 1v1 Arcane Peggle (《星辉弹珠》) deterministic 2D physics engine."""

    difficulty: Difficulty = "normal"
    board_id: str = ""
    first_actor: Literal["human", "bot", "random"] = "human"
    seed: int | None = None
    phase: PegglePhase = "playing"
    turn: PeggleActor = "human"
    winner: PeggleWinner = ""
    draw: bool = False
    end_reason: str = ""
    human_score: int = 0
    bot_score: int = 0
    human_shots: int = INITIAL_SHOTS
    bot_shots: int = INITIAL_SHOTS
    human_bucket_refunds: int = 0
    bot_bucket_refunds: int = 0
    human_bucket_catches: int = 0
    bot_bucket_catches: int = 0
    human_max_combo: int = 0
    bot_max_combo: int = 0
    human_fever_triggered: bool = False
    bot_fever_triggered: bool = False
    bucket_phase: float = 0.0
    move_count: int = 0
    action_seq: int = 0
    last_event: dict[str, Any] | None = None
    last_turn_events: list[dict[str, Any]] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)
    pegs: list[PegglePeg] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(self.seed)
            if self.seed is not None
            else random.Random(secrets.randbits(64))
        )

        if self.first_actor == "random":
            starter: PeggleActor = rng.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter

        raw_board = str(self.board_id or "").strip()
        if not raw_board:
            chosen_board = rng.choice(CONSTELLATION_IDS)
        else:
            chosen_board = _CONSTELLATION_ALIASES.get(
                raw_board, _CONSTELLATION_ALIASES.get(raw_board.lower(), "")
            )
            if not chosen_board:
                raise ValueError(f"未知星辉棋盘：{self.board_id}")
        self.board_id = chosen_board

        if not self.pegs:
            layout = CONSTELLATION_LAYOUTS[self.board_id]
            self.pegs = [
                PegglePeg(id=idx, x=px, y=py, kind=kind, alive=True)
                for idx, (px, py, kind) in enumerate(layout)
            ]

        if self.bucket_phase == 0.0 and self.seed is None and self.move_count == 0:
            # Slight deterministic-looking initial phase in [0, 2pi) for variety
            self.bucket_phase = round(rng.uniform(0.0, 2.0 * math.pi), 4)

    @property
    def board_name(self) -> str:
        return CONSTELLATION_NAMES[self.board_id]

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or bool(self.winner) or self.draw

    @property
    def cores_remaining(self) -> int:
        return sum(1 for p in self.pegs if p.alive and p.kind == "core")

    @property
    def total_cores(self) -> int:
        return sum(1 for p in self.pegs if p.kind == "core")

    @property
    def pegs_remaining(self) -> int:
        return sum(1 for p in self.pegs if p.alive)

    def preview_aim(self, angle_deg: float, *, max_bounces: int = 1) -> list[list[float]]:
        """Compute a short deterministic ballistic guide line from the launcher."""
        angle = _validate_angle(angle_deg)
        rad = math.radians(angle)
        x = LAUNCHER_X + BARREL_LEN * math.sin(rad)
        y = LAUNCHER_Y + BARREL_LEN * math.cos(rad)
        vx = V_LAUNCH * math.sin(rad)
        vy = V_LAUNCH * math.cos(rad)
        active = [p for p in self.pegs if p.alive]

        pts: list[list[float]] = [[round(x, 1), round(y, 1)]]
        bounces = 0
        for step in range(1, 140):
            vy += GRAVITY * DT
            x += vx * DT
            y += vy * DT
            hit_something = False
            if x < R_BALL:
                x = R_BALL
                vx = abs(vx) * WALL_RESTITUTION
                hit_something = True
            elif x > WIDTH - R_BALL:
                x = WIDTH - R_BALL
                vx = -abs(vx) * WALL_RESTITUTION
                hit_something = True
            if y < R_BALL:
                y = R_BALL
                vy = abs(vy) * WALL_RESTITUTION
                hit_something = True
            for peg in active:
                dx = x - peg.x
                dy = y - peg.y
                if dx * dx + dy * dy < COLLISION_DIST_SQ:
                    dist = math.hypot(dx, dy)
                    nx, ny = (dx / dist, dy / dist) if dist > 1e-6 else (0.0, -1.0)
                    x = peg.x + nx * COLLISION_DIST
                    y = peg.y + ny * COLLISION_DIST
                    vn = vx * nx + vy * ny
                    if vn < 0.0:
                        vx -= (1.0 + PEG_RESTITUTION) * vn * nx
                        vy -= (1.0 + PEG_RESTITUTION) * vn * ny
                    hit_something = True
                    break
            if hit_something:
                pts.append([round(x, 1), round(y, 1)])
                bounces += 1
                if bounces > max_bounces:
                    break
            elif step % 5 == 0:
                pts.append([round(x, 1), round(y, 1)])
            if y > BUCKET_Y:
                break
        return pts

    def fire(self, actor: PeggleActor, angle_deg: float) -> dict[str, Any]:
        """Fire one deterministic orb at ``angle_deg`` in ``[-76, +76]`` and resolve scoring."""
        if self.finished:
            raise ValueError("本局星辉弹珠已经结束")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方发射")

        shots_left = self.human_shots if actor == "human" else self.bot_shots
        if shots_left <= 0:
            raise ValueError("当前没有剩余弹珠可发射")

        angle = _validate_angle(angle_deg)
        sim = self._simulate_shot(angle, record_path=True)

        # Spend 1 shot
        if actor == "human":
            self.human_shots -= 1
        else:
            self.bot_shots -= 1

        # Remove struck pegs AFTER the shot finishes (authentic Peggle!)
        cleared_ids: list[int] = sim["cleared_peg_ids"]
        cleared_set = set(cleared_ids)
        for peg in self.pegs:
            if peg.id in cleared_set:
                peg.alive = False

        # Bucket catch reward: +500 bonus points & +1 shot refund (capped at +3 per player/match)
        shot_refunded = False
        bucket_caught = bool(sim["bucket_caught"])
        bucket_bonus = BUCKET_BONUS_POINTS if bucket_caught else 0
        total_points = int(sim["peg_score"]) + bucket_bonus

        if actor == "human":
            self.human_score += total_points
            self.human_max_combo = max(self.human_max_combo, int(sim["combo"]))
            if sim["fever_triggered"]:
                self.human_fever_triggered = True
            if bucket_caught:
                self.human_bucket_catches += 1
                if self.human_bucket_refunds < MAX_BUCKET_REFUNDS:
                    self.human_bucket_refunds += 1
                    self.human_shots += 1
                    shot_refunded = True
        else:
            self.bot_score += total_points
            self.bot_max_combo = max(self.bot_max_combo, int(sim["combo"]))
            if sim["fever_triggered"]:
                self.bot_fever_triggered = True
            if bucket_caught:
                self.bot_bucket_catches += 1
                if self.bot_bucket_refunds < MAX_BUCKET_REFUNDS:
                    self.bot_bucket_refunds += 1
                    self.bot_shots += 1
                    shot_refunded = True

        # Persist deterministic bucket phase continuously for next shot
        self.bucket_phase = float(sim["bucket_end_phase"])
        self.move_count += 1

        # Check end conditions: all Core pegs cleared OR both sides out of shots OR board empty
        cores_left = self.cores_remaining
        if cores_left == 0 or (self.human_shots <= 0 and self.bot_shots <= 0) or self.pegs_remaining == 0:
            self.phase = "finished"
            if cores_left == 0:
                self.end_reason = "all_cores_cleared"
            elif self.pegs_remaining == 0:
                self.end_reason = "board_cleared"
            else:
                self.end_reason = "shots_exhausted"
            if self.human_score > self.bot_score:
                self.winner = "human"
                self.draw = False
            elif self.bot_score > self.human_score:
                self.winner = "bot"
                self.draw = False
            else:
                self.winner = "draw"
                self.draw = True
        else:
            opponent: PeggleActor = "bot" if actor == "human" else "human"
            opp_shots = self.bot_shots if opponent == "bot" else self.human_shots
            self.turn = opponent if opp_shots > 0 else actor

        event: dict[str, Any] = {
            "action": "fire",
            "actor": actor,
            "angle_deg": round(angle, 2),
            "ball_path": sim["ball_path"],
            "hit_events": sim["hit_events"],
            "cleared_peg_ids": cleared_ids,
            "combo": int(sim["combo"]),
            "cores_cleared_this_shot": int(sim["cores_hit"]),
            "peg_score": int(sim["peg_score"]),
            "bucket_start_phase": round(float(sim["bucket_start_phase"]), 4),
            "bucket_end_phase": round(float(sim["bucket_end_phase"]), 4),
            "bucket_caught": bucket_caught,
            "bucket_bonus": bucket_bonus,
            "shot_refunded": shot_refunded,
            "shot_score": total_points,
            "fever_triggered": bool(sim["fever_triggered"]),
            "flight_time": round(float(sim["flight_time"]), 3),
            "finished": self.finished,
            "winner": self.winner,
            "draw": self.draw,
            "end_reason": self.end_reason,
            "next_turn": self.turn,
        }
        self._record_event(event)
        return dict(event)

    def choose_bot_angle(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> float:
        """Select Bot's launch angle using fast deterministic physics dry-runs."""
        if self.finished or self.turn != "bot":
            raise ValueError("现在不是 Bot 的发射回合")
        if self.bot_shots <= 0:
            raise ValueError("Bot 当前没有剩余弹珠")

        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )

        if level == "easy":
            angles = [(-68.0 + i * 17.0) for i in range(9)]
        elif level == "normal":
            angles = [(-72.0 + i * 8.0) for i in range(19)]
        else:
            angles = [(-74.0 + i * (148.0 / 32.0)) for i in range(33)]

        # Precompute spatial Y-strips ONCE across all candidate dry-runs
        precomputed = self._build_sim_index()
        scored: list[tuple[float, float]] = []
        for ang in angles:
            val = self._evaluate_bot_angle(ang, level, precomputed=precomputed)
            scored.append((val, ang))
        scored.sort(key=lambda item: item[0], reverse=True)

        if level == "easy":
            top_k = scored[: min(3, len(scored))]
            base_angle = rng.choice(top_k)[1]
            jitter = rng.uniform(-4.0, 4.0)
            return round(
                max(MIN_ANGLE_DEG, min(MAX_ANGLE_DEG, base_angle + jitter)), 2
            )

        if level == "normal":
            best_angle = scored[0][1]
            jitter = rng.uniform(-0.8, 0.8)
            return round(
                max(MIN_ANGLE_DEG, min(MAX_ANGLE_DEG, best_angle + jitter)), 2
            )

        # Hard: local fine search around top 2 coarse candidates
        best_val, best_angle = scored[0]
        refine_seeds = [scored[0][1]]
        if len(scored) > 1:
            refine_seeds.append(scored[1][1])
        offsets = (-2.4, -1.2, 1.2, 2.4)
        for center in refine_seeds:
            for delta in offsets:
                cand = max(MIN_ANGLE_DEG, min(MAX_ANGLE_DEG, center + delta))
                val = self._evaluate_bot_angle(cand, level, precomputed=precomputed)
                if val > best_val:
                    best_val = val
                    best_angle = cand
        return round(best_angle, 2)

    def choose_bot_action(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> dict[str, float]:
        """Dict wrapper around ``choose_bot_angle()`` for uniform engine dispatch."""
        return {"angle_deg": self.choose_bot_angle(difficulty, seed=seed)}

    def resign(self, actor: PeggleActor = "human") -> dict[str, Any]:
        """Forfeit the match cleanly."""
        if self.finished:
            raise ValueError("本局星辉弹珠已经结束")
        if actor not in {"human", "bot"}:
            raise ValueError("认输方必须是 human 或 bot")
        self.phase = "finished"
        self.winner = "bot" if actor == "human" else "human"
        self.draw = False
        self.end_reason = f"{actor}_resign"
        event: dict[str, Any] = {
            "action": "resign",
            "actor": actor,
            "finished": True,
            "winner": self.winner,
            "draw": False,
            "end_reason": self.end_reason,
            "next_turn": self.turn,
        }
        self._record_event(event)
        return dict(event)

    def resign_human(self) -> dict[str, Any]:
        """Alias matching other 1v1 engines."""
        return self.resign("human")

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return full public Arcane Peggle arena snapshot."""
        _ = viewer_is_player  # Full information game; kept for uniform snapshot API
        cores_left = self.cores_remaining
        return {
            "kind": "peggle",
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "end_reason": self.end_reason,
            "difficulty": self.difficulty,
            "board_id": self.board_id,
            "board_name": self.board_name,
            "arena": {
                "width": WIDTH,
                "height": HEIGHT,
                "launcher_x": LAUNCHER_X,
                "launcher_y": LAUNCHER_Y,
                "barrel_len": BARREL_LEN,
                "ball_radius": R_BALL,
                "peg_radius": R_PEG,
                "min_angle_deg": MIN_ANGLE_DEG,
                "max_angle_deg": MAX_ANGLE_DEG,
                "bucket_y": BUCKET_Y,
                "bucket_width": BUCKET_WIDTH,
                "bucket_center_x": BUCKET_CENTER_X,
                "bucket_amplitude": BUCKET_AMPLITUDE,
                "bucket_omega": BUCKET_OMEGA,
                "nova_radius": NOVA_RADIUS,
            },
            "bucket_phase": round(self.bucket_phase, 4),
            "human_score": self.human_score,
            "bot_score": self.bot_score,
            "human_shots": self.human_shots,
            "bot_shots": self.bot_shots,
            "human_bucket_refunds": self.human_bucket_refunds,
            "bot_bucket_refunds": self.bot_bucket_refunds,
            "max_bucket_refunds": MAX_BUCKET_REFUNDS,
            "human_bucket_catches": self.human_bucket_catches,
            "bot_bucket_catches": self.bot_bucket_catches,
            "human_max_combo": self.human_max_combo,
            "bot_max_combo": self.bot_max_combo,
            "human_fever_triggered": self.human_fever_triggered,
            "bot_fever_triggered": self.bot_fever_triggered,
            "cores_remaining": cores_left,
            "total_cores": self.total_cores,
            "pegs_remaining": self.pegs_remaining,
            "fever_multiplier": fever_multiplier(cores_left),
            "pegs": [peg.as_dict() for peg in self.pegs],
            "move_count": self.move_count,
            "action_seq": self.action_seq,
            "last_event": dict(self.last_event) if self.last_event else None,
            "last_turn_events": [dict(ev) for ev in self.last_turn_events],
            "history": [dict(item) for item in self.history[-30:]],
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    def _build_sim_index(
        self,
    ) -> tuple[
        list[tuple[int, float, float, PegKind]],
        tuple[tuple[tuple[int, float, float, PegKind], ...], ...],
        int,
        float,
        float,
    ]:
        """Build spatial Y-strip lookup preserving exact ascending peg-ID collision order."""
        active_pegs: list[tuple[int, float, float, PegKind]] = [
            (p.id, p.x, p.y, p.kind) for p in self.pegs if p.alive
        ]
        num_strips = 12  # 64px strips cover y in [0, 768)
        buckets: list[list[tuple[int, float, float, PegKind]]] = [
            [] for _ in range(num_strips)
        ]
        cores = 0
        min_y = HEIGHT
        max_y = 0.0
        for item in active_pegs:
            _pid, _px, py, kind = item
            if kind == "core":
                cores += 1
            lo = py - COLLISION_DIST
            hi = py + COLLISION_DIST
            if lo < min_y:
                min_y = lo
            if hi > max_y:
                max_y = hi
            s0 = max(0, int(lo // 64.0))
            s1 = min(num_strips - 1, int(hi // 64.0))
            for s in range(s0, s1 + 1):
                buckets[s].append(item)
        strips = tuple(tuple(b) for b in buckets)
        return active_pegs, strips, cores, min_y, max_y

    def _evaluate_bot_angle(
        self,
        angle_deg: float,
        level: Difficulty,
        *,
        precomputed: Any = None,
    ) -> float:
        sim = self._simulate_shot(
            angle_deg, record_path=False, precomputed=precomputed
        )
        peg_score = float(sim["peg_score"])
        cores_hit = int(sim["cores_hit"])
        novas_hit = int(sim["novas_hit"])
        prisms_hit = int(sim["prisms_hit"])
        caught = bool(sim["bucket_caught"])
        bucket_pts = float(BUCKET_BONUS_POINTS if caught else 0)
        total_gain = peg_score + bucket_pts
        cores_after = int(sim["cores_remaining_after"])

        val = total_gain + cores_hit * 420.0 + novas_hit * 180.0 + prisms_hit * 120.0
        if caught:
            val += 340.0 if self.bot_bucket_refunds < MAX_BUCKET_REFUNDS else 120.0

        if level == "hard" and cores_after == 0:
            # Finishing the last Core peg immediately ends the match!
            if self.bot_score + total_gain > self.human_score:
                val += 5000.0
            elif self.bot_score + total_gain < self.human_score and self.bot_shots > 1:
                # Don't trigger Finale while trailing if we still have shots to catch up!
                val -= 4000.0
        return val

    def _simulate_shot(
        self,
        angle_deg: float,
        *,
        record_path: bool,
        precomputed: Any = None,
    ) -> dict[str, Any]:
        """Pure deterministic fixed-timestep 2D physics simulation for one shot."""
        rad = math.radians(angle_deg)
        sin_a = math.sin(rad)
        cos_a = math.cos(rad)

        x = LAUNCHER_X + BARREL_LEN * sin_a
        y = LAUNCHER_Y + BARREL_LEN * cos_a
        vx = V_LAUNCH * sin_a
        vy = V_LAUNCH * cos_a

        start_phase = self.bucket_phase
        if precomputed is None:
            active_pegs, strips, cores_remaining, min_peg_y, max_peg_y = (
                self._build_sim_index()
            )
        else:
            active_pegs, strips, cores_remaining, min_peg_y, max_peg_y = precomputed

        # Pegs dissolved mid-shot only if the ball gets stuck on one (anti-stuck guard)
        ghosted_peg_ids: set[int] = set()
        hit_ids: set[int] = set()
        cleared_order: list[int] = []
        hit_events: list[dict[str, Any]] = []

        combo = 0
        prism_mult = 1
        peg_score = 0
        cores_hit = 0
        novas_hit = 0
        prisms_hit = 0

        raw_path: list[tuple[float, float, float, bool]] = []
        if record_path:
            raw_path.append((x, y, 0.0, True))

        bucket_caught = False
        flight_time = 0.0
        stuck_ticks = 0
        anchor_x = x
        anchor_y = y
        last_touched_peg_id: int | None = None

        r_ball = R_BALL
        max_x = WIDTH - r_ball
        coll_dist = COLLISION_DIST
        coll_dist_sq = COLLISION_DIST_SQ
        gravity_dt = GRAVITY * DT
        dt = DT
        wall_rest = WALL_RESTITUTION
        peg_rest = PEG_RESTITUTION
        bucket_y = BUCKET_Y
        bucket_half = BUCKET_HALF_WIDTH
        exit_y = HEIGHT + r_ball

        def register_peg_hit(
            pid: int,
            px: float,
            py: float,
            kind: PegKind,
            t_hit: float,
        ) -> None:
            nonlocal combo, prism_mult, peg_score, cores_remaining
            nonlocal cores_hit, novas_hit, prisms_hit

            hit_ids.add(pid)
            cleared_order.append(pid)
            combo += 1
            f_mult = fever_multiplier(cores_remaining)
            c_mult = combo_multiplier(combo)
            pts = PEG_BASE_SCORES[kind] * c_mult * prism_mult * f_mult
            peg_score += pts

            if kind == "core":
                cores_hit += 1
                cores_remaining = max(0, cores_remaining - 1)
            elif kind == "prism":
                prisms_hit += 1
                prism_mult *= 2
            elif kind == "nova":
                novas_hit += 1

            splash_ids: list[int] = []
            splash_points = 0

            if kind == "nova":
                # BFS AoE shockwave (supports chained Novas cleanly without loops)
                queue: deque[tuple[float, float]] = deque([(px, py)])
                while queue:
                    nx0, ny0 = queue.popleft()
                    nearby: list[tuple[float, int, float, float, PegKind]] = []
                    for spid, spx, spy, skind in active_pegs:
                        if spid in hit_ids:
                            continue
                        sdx = spx - nx0
                        sdy = spy - ny0
                        sd2 = sdx * sdx + sdy * sdy
                        if sd2 <= NOVA_RADIUS_SQ:
                            nearby.append((sd2, spid, spx, spy, skind))
                    nearby.sort(key=lambda item: (item[0], item[1]))
                    for _sd2, spid, spx, spy, skind in nearby:
                        if spid in hit_ids:
                            continue
                        hit_ids.add(spid)
                        cleared_order.append(spid)
                        splash_ids.append(spid)
                        combo += 1
                        sf_mult = fever_multiplier(cores_remaining)
                        sc_mult = combo_multiplier(combo)
                        spts = PEG_BASE_SCORES[skind] * sc_mult * prism_mult * sf_mult
                        peg_score += spts
                        splash_points += spts
                        if skind == "core":
                            cores_hit += 1
                            cores_remaining = max(0, cores_remaining - 1)
                        elif skind == "prism":
                            prisms_hit += 1
                            prism_mult *= 2
                        elif skind == "nova":
                            novas_hit += 1
                            queue.append((spx, spy))

            if record_path:
                hit_events.append(
                    {
                        "peg_id": pid,
                        "kind": kind,
                        "x": px,
                        "y": py,
                        "t": round(t_hit, 3),
                        "combo": combo,
                        "points": pts + splash_points,
                        "total_shot_score": peg_score,
                        "nova_splash_ids": splash_ids,
                    }
                )

        for step in range(1, MAX_STEPS + 1):
            t = step * dt
            flight_time = t
            prev_y = y

            # Semi-implicit Euler integration
            vy += gravity_dt
            x += vx * dt
            y += vy * dt

            keyframe = False

            # Arena walls (left, right, ceiling)
            if x < r_ball:
                x = r_ball
                vx = abs(vx) * wall_rest
                keyframe = True
            elif x > max_x:
                x = max_x
                vx = -abs(vx) * wall_rest
                keyframe = True

            if y < r_ball:
                y = r_ball
                vy = abs(vy) * wall_rest
                keyframe = True

            # Peg circle collisions (spatial Y-strip index preserves ascending peg-ID order)
            if min_peg_y <= y <= max_peg_y:
                strip_idx = int(y * (1.0 / 64.0))
                if strip_idx < 0:
                    strip_idx = 0
                elif strip_idx > 11:
                    strip_idx = 11
                for pid, px, py, kind in strips[strip_idx]:
                    if ghosted_peg_ids and pid in ghosted_peg_ids:
                        continue
                    dx = x - px
                    dy = y - py
                    dist_sq = dx * dx + dy * dy
                    if dist_sq < coll_dist_sq:
                        dist = math.sqrt(dist_sq)
                        if dist > 1e-6:
                            nx = dx / dist
                            ny = dy / dist
                        else:
                            nx = 0.0
                            ny = -1.0
                        # Separate penetration
                        x = px + nx * coll_dist
                        y = py + ny * coll_dist
                        vn = vx * nx + vy * ny
                        if vn < 0.0:
                            factor = (1.0 + peg_rest) * vn
                            vx -= factor * nx
                            vy -= factor * ny
                            # Anti-stuck tangential nudge if balancing dead-vertical on top of a peg
                            if ny < -0.92 and abs(vx) < 28.0:
                                nudge_sign = (
                                    1.0
                                    if dx > 1e-4
                                    else (-1.0 if dx < -1e-4 else (1.0 if (pid % 2 == 0) else -1.0))
                                )
                                vx += nudge_sign * 26.0
                        last_touched_peg_id = pid
                        keyframe = True
                        if pid not in hit_ids:
                            register_peg_hit(pid, px, py, kind, t)

            # Moving Energy Bucket catch check when descending across bucket mouth
            if vy > 0.0 and prev_y <= bucket_y + r_ball and y >= bucket_y - r_ball:
                bx = BUCKET_CENTER_X + BUCKET_AMPLITUDE * math.sin(
                    BUCKET_OMEGA * t + start_phase
                )
                if abs(x - bx) <= bucket_half:
                    bucket_caught = True
                    y = bucket_y
                    if record_path:
                        raw_path.append((x, y, t, True))
                    break

            # Exited below arena floor
            if y > exit_y:
                if record_path:
                    raw_path.append((x, HEIGHT, t, True))
                break

            # Stuck-ball auto-clear guard (> 0.6s low speed / tiny displacement)
            disp_sq = (x - anchor_x) * (x - anchor_x) + (y - anchor_y) * (y - anchor_y)
            speed_sq = vx * vx + vy * vy
            if disp_sq < STUCK_RADIUS_SQ or speed_sq < STUCK_SPEED_SQ:
                stuck_ticks += 1
                if stuck_ticks >= STUCK_TICKS_THRESHOLD:
                    if last_touched_peg_id is not None:
                        ghosted_peg_ids.add(last_touched_peg_id)
                        last_touched_peg_id = None
                    vy += 95.0
                    vx += 24.0 if (step % 2 == 0) else -24.0
                    stuck_ticks = 0
                    anchor_x = x
                    anchor_y = y
                    keyframe = True
            else:
                stuck_ticks = 0
                anchor_x = x
                anchor_y = y

            if record_path and (keyframe or step % 6 == 0):
                raw_path.append((x, y, t, keyframe))
        else:
            # Hit MAX_STEPS without bottom exit or bucket catch: append terminal point
            if record_path and (
                not raw_path or raw_path[-1][2] != flight_time
            ):
                raw_path.append((x, y, flight_time, True))

        end_phase = (start_phase + BUCKET_OMEGA * flight_time) % (2.0 * math.pi)
        fever_triggered = cores_remaining == 0 or combo >= FEVER_COMBO_THRESHOLD

        result: dict[str, Any] = {
            "cleared_peg_ids": cleared_order,
            "combo": combo,
            "peg_score": peg_score,
            "cores_hit": cores_hit,
            "novas_hit": novas_hit,
            "prisms_hit": prisms_hit,
            "cores_remaining_after": cores_remaining,
            "bucket_start_phase": start_phase,
            "bucket_end_phase": end_phase,
            "bucket_caught": bucket_caught,
            "fever_triggered": fever_triggered,
            "flight_time": flight_time,
        }
        if record_path:
            result["ball_path"] = _downsample_path(raw_path)
            result["hit_events"] = hit_events
        return result

    def _public_state_after(self) -> dict[str, Any]:
        """Compact post-shot state frame for staged WebUI Canvas replay."""
        cores_left = self.cores_remaining
        return {
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "end_reason": self.end_reason,
            "human_score": self.human_score,
            "bot_score": self.bot_score,
            "human_shots": self.human_shots,
            "bot_shots": self.bot_shots,
            "human_bucket_refunds": self.human_bucket_refunds,
            "bot_bucket_refunds": self.bot_bucket_refunds,
            "human_max_combo": self.human_max_combo,
            "human_fever_triggered": self.human_fever_triggered,
            "cores_remaining": cores_left,
            "pegs_remaining": self.pegs_remaining,
            "fever_multiplier": fever_multiplier(cores_left),
            "bucket_phase": round(self.bucket_phase, 4),
        }

    def _record_event(self, event: dict[str, Any]) -> None:
        self.action_seq += 1
        event["seq"] = self.action_seq
        event["state_after"] = self._public_state_after()

        full_event = dict(event)
        self.last_event = full_event
        if event.get("actor") == "human":
            self.last_turn_events = [full_event]
        elif (
            self.last_turn_events
            and self.last_turn_events[0].get("actor") == "human"
        ):
            self.last_turn_events.append(full_event)
        else:
            self.last_turn_events = [full_event]

        # Store compact history entry (omit heavy ball_path/hit_events from rolling history)
        compact = {
            k: v
            for k, v in full_event.items()
            if k not in {"ball_path", "hit_events"}
        }
        self.history.append(compact)
        del self.history[:-48]
