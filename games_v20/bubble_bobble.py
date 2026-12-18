"""星晶泡泡龙对决 (Starlight Bubble Bobble) — v0.20.0 Hex-Grid Physics & AI Engine.

Supports:
- Authentic odd-r offset hex grid (8 columns × 12 rows) with 6 starlight crystal colors.
- Server-authoritative raycast flight simulation with wall bounce reflections, gap-aware
  collision detection, and nearest-hex-cell snapping.
- BFS connected same-color cluster pop (>= 3) followed by ceiling-anchor BFS floating
  cluster detection (**Avalanche Drop Bonus**).
- Duel pressure garbage bubbles (with cancellation & underside frontier attachment) and
  Solo board-clear / high-score challenge mode.
- Smart Bot AI evaluating sweep, direct-target, and left/right wall bank-shot angles
  (plus swap-bubble lookahead) to maximize cluster pops and floating avalanches.
- Full bounce trajectory waypoints, snapped cell, popped cells, and dropped cells in
  every action response so the 60fps canvas renders fluid flights & explosions.
"""

from __future__ import annotations

import math
import random
import secrets
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, ClassVar, Literal

from .base import (
    Difficulty,
    clamp_int,
    is_strict_int,
    normalize_difficulty,
    push_event,
)

BubbleMode = Literal["duel", "solo"]
BubbleTurn = Literal["human", "bot"]
BubbleWinner = Literal["human", "bot", "draw"] | None

VALID_MODES: frozenset[str] = frozenset({"duel", "solo"})
VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})

# Odd-r offset hex grid geometry (8 cols x 12 rows)
GRID_COLS = 8
GRID_ROWS = 12
INITIAL_FILLED_ROWS = 5

BUBBLE_RADIUS = 24.0
BUBBLE_DIAMETER = BUBBLE_RADIUS * 2.0
ROW_STEP = BUBBLE_RADIUS * math.sqrt(3.0)
BOARD_WIDTH = (GRID_COLS + 0.5) * BUBBLE_DIAMETER  # 408.0 px
SHOOTER_X = BOARD_WIDTH * 0.5  # 204.0 px
SHOOTER_Y = BUBBLE_RADIUS + (GRID_ROWS + 0.5) * ROW_STEP
COLLISION_DIST = BUBBLE_DIAMETER * 0.88
RAY_STEP = 3.0
MAX_RAY_STEPS = 1400

ANGLE_MIN_DEG = 12.0
ANGLE_MAX_DEG = 168.0
ANGLE_UP_DEG = 90.0

MAX_PENDING_GARBAGE = 12
MAX_GARBAGE_PER_INJECT = 4
DEFAULT_MAX_DUEL_SHOTS = 80
DEFAULT_MAX_SOLO_SHOTS = 120

BUBBLE_COLORS: tuple[str, ...] = (
    "ruby",
    "amber",
    "emerald",
    "sapphire",
    "amethyst",
    "pearl",
)

COLOR_META: dict[str, dict[str, str]] = {
    "ruby": {"id": "ruby", "name": "红晶", "fill": "#f43f5e", "glow": "#fda4af"},
    "amber": {"id": "amber", "name": "琥珀", "fill": "#f59e0b", "glow": "#fde68a"},
    "emerald": {"id": "emerald", "name": "翠晶", "fill": "#10b981", "glow": "#a7f3d0"},
    "sapphire": {"id": "sapphire", "name": "蓝晶", "fill": "#38bdf8", "glow": "#bae6fd"},
    "amethyst": {"id": "amethyst", "name": "紫晶", "fill": "#a855f7", "glow": "#e9d5ff"},
    "pearl": {"id": "pearl", "name": "月珠", "fill": "#e2e8f0", "glow": "#f8fafc"},
}

# Odd-r offset neighbor deltas (dr, dc)
_EVEN_ROW_DELTAS: tuple[tuple[int, int], ...] = (
    (0, -1),
    (0, 1),
    (-1, -1),
    (-1, 0),
    (1, -1),
    (1, 0),
)
_ODD_ROW_DELTAS: tuple[tuple[int, int], ...] = (
    (0, -1),
    (0, 1),
    (-1, 0),
    (-1, 1),
    (1, 0),
    (1, 1),
)


def _is_finite_number(value: object) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return math.isfinite(float(value))
    return False


def empty_hex_grid() -> list[list[str | None]]:
    """Create an empty 12×8 odd-r hex grid."""
    return [[None for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]


def clone_hex_grid(grid: list[list[str | None]]) -> list[list[str | None]]:
    return [list(row) for row in grid]


def cell_center(row: int, col: int) -> tuple[float, float]:
    """Return pixel center ``(x, y)`` of odd-r hex cell ``(row, col)``."""
    x = (col + 0.5 + (0.5 if row % 2 == 1 else 0.0)) * BUBBLE_DIAMETER
    y = BUBBLE_RADIUS + row * ROW_STEP
    return x, y


def hex_neighbors(
    row: int, col: int, *, include_overflow_row: bool = False
) -> list[tuple[int, int]]:
    """Return valid odd-r hex neighbors of ``(row, col)``."""
    deltas = _ODD_ROW_DELTAS if (row % 2 == 1) else _EVEN_ROW_DELTAS
    max_row = GRID_ROWS if include_overflow_row else GRID_ROWS - 1
    out: list[tuple[int, int]] = []
    for dr, dc in deltas:
        nr = row + dr
        nc = col + dc
        if 0 <= nr <= max_row and 0 <= nc < GRID_COLS:
            out.append((nr, nc))
    return out


def remaining_bubbles(grid: list[list[str | None]]) -> int:
    return sum(1 for row in grid for cell in row if cell is not None)


def active_colors(grid: list[list[str | None]]) -> list[str]:
    present = {cell for row in grid for cell in row if cell is not None}
    return [c for c in BUBBLE_COLORS if c in present]


def max_occupied_row(grid: list[list[str | None]]) -> int:
    for r in range(GRID_ROWS - 1, -1, -1):
        if any(cell is not None for cell in grid[r]):
            return r
    return -1


def find_same_color_cluster(
    grid: list[list[str | None]], start_r: int, start_c: int
) -> list[tuple[int, int]]:
    """BFS connected component of identical crystal color starting at ``(start_r, start_c)``."""
    color = grid[start_r][start_c]
    if color is None:
        return []
    visited: set[tuple[int, int]] = {(start_r, start_c)}
    queue: deque[tuple[int, int]] = deque([(start_r, start_c)])
    cluster: list[tuple[int, int]] = []
    while queue:
        r, c = queue.popleft()
        cluster.append((r, c))
        for nr, nc in hex_neighbors(r, c):
            if (nr, nc) not in visited and grid[nr][nc] == color:
                visited.add((nr, nc))
                queue.append((nr, nc))
    return cluster


def find_floating_bubbles(grid: list[list[str | None]]) -> list[tuple[int, int]]:
    """BFS from ceiling row 0 to detect all unanchored floating bubbles."""
    anchored: set[tuple[int, int]] = set()
    queue: deque[tuple[int, int]] = deque()
    for c in range(GRID_COLS):
        if grid[0][c] is not None:
            anchored.add((0, c))
            queue.append((0, c))

    while queue:
        r, c = queue.popleft()
        for nr, nc in hex_neighbors(r, c):
            if (nr, nc) not in anchored and grid[nr][nc] is not None:
                anchored.add((nr, nc))
                queue.append((nr, nc))

    floating: list[tuple[int, int]] = []
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            if grid[r][c] is not None and (r, c) not in anchored:
                floating.append((r, c))
    return floating


def generate_initial_grid(
    rng: random.Random, *, rows: int = INITIAL_FILLED_ROWS
) -> list[list[str | None]]:
    """Generate a fair, cluster-friendly starting crystal formation."""
    grid = empty_hex_grid()
    fill_rows = max(1, min(rows, GRID_ROWS - 4))
    for r in range(fill_rows):
        for c in range(GRID_COLS):
            # Mild local clustering so opening shots have rich combos and roof-cuts
            neighbor_colors: list[str] = []
            for nr, nc in hex_neighbors(r, c):
                if grid[nr][nc] is not None:
                    neighbor_colors.append(grid[nr][nc])  # type: ignore[arg-type]
            if neighbor_colors and rng.random() < 0.34:
                grid[r][c] = rng.choice(neighbor_colors)
            else:
                grid[r][c] = rng.choice(BUBBLE_COLORS)
    return grid


def compute_bubble_garbage(
    popped_count: int, dropped_count: int, combo: int
) -> int:
    """Compute duel pressure garbage bubbles sent for a popping shot."""
    if popped_count < 3:
        return 0
    if popped_count == 3:
        base = 0
    elif popped_count <= 5:
        base = 1
    else:
        base = 2 + (popped_count - 6) // 3
    avalanche_bonus = (dropped_count + 1) // 2 if dropped_count > 0 else 0
    combo_bonus = 1 if combo >= 2 else 0
    return min(6, base + avalanche_bonus + combo_bonus)


def _snap_to_best_neighbor(
    grid: list[list[str | None]],
    impact_x: float,
    impact_y: float,
    hit_cells: list[tuple[int, int]],
) -> tuple[int, int] | None:
    """Find the closest empty hex neighbor around ``hit_cells`` (may return row == GRID_ROWS)."""
    candidates: set[tuple[int, int]] = set()
    for hr, hc in hit_cells:
        for nr, nc in hex_neighbors(hr, hc, include_overflow_row=True):
            if nr == GRID_ROWS or grid[nr][nc] is None:
                candidates.add((nr, nc))

    if not candidates:
        # Fallback: any empty cell on grid adjacent to occupied cell or ceiling
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                if grid[r][c] is None and (
                    r == 0
                    or any(grid[nr][nc] is not None for nr, nc in hex_neighbors(r, c))
                ):
                    candidates.add((r, c))
    if not candidates:
        return None

    best_cell: tuple[int, int] | None = None
    best_dist_sq = float("inf")
    for r, c in sorted(candidates):
        cx, cy = cell_center(r, c)
        d2 = (impact_x - cx) ** 2 + (impact_y - cy) ** 2
        if d2 < best_dist_sq:
            best_dist_sq = d2
            best_cell = (r, c)
    return best_cell


def trace_and_snap_shot(
    grid: list[list[str | None]],
    angle_deg: float,
) -> dict[str, Any]:
    """Raycast a shot from the launcher, bouncing off walls until snapping onto the hex grid.

    Does NOT mutate ``grid``. Returns trajectory waypoints, bounce count, and snapped cell
    (with ``overflow=True`` if the bubble cannot fit above the bottom danger line).
    """
    rad = math.radians(angle_deg)
    vx = math.cos(rad)
    vy = -math.sin(rad)

    x = SHOOTER_X
    y = SHOOTER_Y
    trajectory: list[dict[str, float]] = [{"x": round(x, 2), "y": round(y, 2)}]
    bounces = 0

    occupied: list[tuple[int, int, float, float]] = []
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            if grid[r][c] is not None:
                cx, cy = cell_center(r, c)
                occupied.append((r, c, cx, cy))

    collide_sq = COLLISION_DIST * COLLISION_DIST
    snapped: tuple[int, int] | None = None
    min_x = BUBBLE_RADIUS
    max_x = BOARD_WIDTH - BUBBLE_RADIUS

    for _ in range(MAX_RAY_STEPS):
        prev_x, prev_y = x, y
        nx = x + vx * RAY_STEP
        ny = y + vy * RAY_STEP

        # Left / right wall bounce reflection with exact intersection point
        if nx <= min_x:
            span = max(1e-9, x - nx)
            t = (x - min_x) / span
            hit_y = y + (ny - y) * t
            trajectory.append({"x": round(min_x, 2), "y": round(hit_y, 2)})
            vx = abs(vx)
            nx = min_x + (min_x - nx)
            bounces += 1
        elif nx >= max_x:
            span = max(1e-9, nx - x)
            t = (max_x - x) / span
            hit_y = y + (ny - y) * t
            trajectory.append({"x": round(max_x, 2), "y": round(hit_y, 2)})
            vx = -abs(vx)
            nx = max_x - (nx - max_x)
            bounces += 1

        # Ceiling arrival
        if ny <= BUBBLE_RADIUS:
            empty_top = [c for c in range(GRID_COLS) if grid[0][c] is None]
            if empty_top:
                best_c = min(
                    empty_top,
                    key=lambda c: abs(cell_center(0, c)[0] - nx),
                )
                snapped = (0, best_c)
            else:
                # Top row completely full: snap to nearest open neighbor below ceiling
                snapped = _snap_to_best_neighbor(
                    grid, nx, BUBBLE_RADIUS, [(0, c) for c in range(GRID_COLS)]
                )
            break

        # Collision with occupied bubbles
        hit_cells: list[tuple[int, int]] = []
        for r, c, cx, cy in occupied:
            dx = nx - cx
            dy = ny - cy
            if dx * dx + dy * dy <= collide_sq:
                hit_cells.append((r, c))

        if hit_cells:
            snapped = _snap_to_best_neighbor(grid, prev_x, prev_y, hit_cells)
            break

        x, y = nx, ny

    if snapped is None or snapped[0] >= GRID_ROWS:
        end_x = x if snapped is None else cell_center(snapped[0], snapped[1])[0]
        end_y = y if snapped is None else cell_center(snapped[0], snapped[1])[1]
        trajectory.append({"x": round(end_x, 2), "y": round(end_y, 2)})
        return {
            "snapped": snapped,
            "overflow": True,
            "bounces": bounces,
            "trajectory": trajectory,
        }

    sx, sy = cell_center(snapped[0], snapped[1])
    trajectory.append({"x": round(sx, 2), "y": round(sy, 2)})
    return {
        "snapped": snapped,
        "overflow": False,
        "bounces": bounces,
        "trajectory": trajectory,
    }


def simulate_shot_resolution(
    grid: list[list[str | None]],
    angle_deg: float,
    color: str,
    *,
    current_combo: int = 0,
) -> dict[str, Any]:
    """Simulate a full shot on a copy of ``grid`` (raycast, snap, BFS pop, floating drop)."""
    new_grid = clone_hex_grid(grid)
    trace = trace_and_snap_shot(new_grid, angle_deg)
    snapped: tuple[int, int] | None = trace["snapped"]
    bounces: int = int(trace["bounces"])
    trajectory: list[dict[str, float]] = trace["trajectory"]

    if trace["overflow"] or snapped is None:
        return {
            "grid": new_grid,
            "angle_deg": round(angle_deg, 2),
            "color": color,
            "bounces": bounces,
            "trajectory": trajectory,
            "snapped_cell": None,
            "popped_cells": [],
            "dropped_cells": [],
            "popped_count": 0,
            "dropped_count": 0,
            "combo": 0,
            "score_gain": 0,
            "attack": 0,
            "board_cleared": False,
            "overflow": True,
        }

    sr, sc = snapped
    sx, sy = cell_center(sr, sc)
    new_grid[sr][sc] = color

    cluster = find_same_color_cluster(new_grid, sr, sc)
    popped_cells: list[dict[str, Any]] = []
    dropped_cells: list[dict[str, Any]] = []

    if len(cluster) >= 3:
        for r, c in cluster:
            cx, cy = cell_center(r, c)
            popped_cells.append(
                {
                    "row": r,
                    "col": c,
                    "color": new_grid[r][c],
                    "x": round(cx, 2),
                    "y": round(cy, 2),
                }
            )
            new_grid[r][c] = None

        floating = find_floating_bubbles(new_grid)
        for r, c in floating:
            cx, cy = cell_center(r, c)
            dropped_cells.append(
                {
                    "row": r,
                    "col": c,
                    "color": new_grid[r][c],
                    "x": round(cx, 2),
                    "y": round(cy, 2),
                }
            )
            new_grid[r][c] = None

        new_combo = current_combo + 1
        popped_n = len(popped_cells)
        dropped_n = len(dropped_cells)
        pop_pts = popped_n * 100 + max(0, popped_n - 3) * 50
        drop_pts = dropped_n * 200
        combo_pts = max(0, new_combo - 1) * 100
        bank_pts = bounces * 150 if bounces > 0 else 0
        board_cleared = remaining_bubbles(new_grid) == 0
        clear_bonus = 1500 if board_cleared else 0
        score_gain = pop_pts + drop_pts + combo_pts + bank_pts + clear_bonus
        attack = compute_bubble_garbage(popped_n, dropped_n, new_combo)
    else:
        new_combo = 0
        score_gain = 10
        attack = 0
        board_cleared = False

    return {
        "grid": new_grid,
        "angle_deg": round(angle_deg, 2),
        "color": color,
        "bounces": bounces,
        "trajectory": trajectory,
        "snapped_cell": {
            "row": sr,
            "col": sc,
            "x": round(sx, 2),
            "y": round(sy, 2),
        },
        "popped_cells": popped_cells,
        "dropped_cells": dropped_cells,
        "popped_count": len(popped_cells),
        "dropped_count": len(dropped_cells),
        "combo": new_combo,
        "score_gain": score_gain,
        "attack": attack,
        "board_cleared": board_cleared,
        "overflow": False,
    }


def _inject_garbage_bubbles(
    grid: list[list[str | None]], count: int, rng: random.Random
) -> tuple[list[dict[str, Any]], bool]:
    """Attach up to ``count`` pressure bubbles onto empty frontier slots; return ``(added, overflow)``."""
    added: list[dict[str, Any]] = []
    for _ in range(max(0, count)):
        frontier: list[tuple[int, int]] = []
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                if grid[r][c] is not None:
                    continue
                if r == 0 or any(
                    grid[nr][nc] is not None for nr, nc in hex_neighbors(r, c)
                ):
                    frontier.append((r, c))

        if not frontier:
            return added, True

        # Prefer lower-mid frontier rows so pressure visibly descends toward danger line
        max_f_row = max(r for r, _ in frontier)
        preferred = [cell for cell in frontier if cell[0] >= max(0, max_f_row - 1)]
        target_r, target_c = rng.choice(preferred)

        # Pick a crystal color differing from neighbors to avoid free auto-pop gifts
        adj_colors = {
            grid[nr][nc]
            for nr, nc in hex_neighbors(target_r, target_c)
            if grid[nr][nc] is not None
        }
        pool = [col for col in BUBBLE_COLORS if col not in adj_colors] or list(
            BUBBLE_COLORS
        )
        chosen_color = rng.choice(pool)
        grid[target_r][target_c] = chosen_color
        cx, cy = cell_center(target_r, target_c)
        added.append(
            {
                "row": target_r,
                "col": target_c,
                "color": chosen_color,
                "x": round(cx, 2),
                "y": round(cy, 2),
            }
        )

    # Check if pressure has completely clogged the danger row with zero clearance
    overflow = all(grid[GRID_ROWS - 1][c] is not None for c in range(GRID_COLS))
    return added, overflow


@dataclass
class _BubblePlayerState:
    actor: str
    rng: random.Random
    grid: list[list[str | None]] = field(default_factory=empty_hex_grid)
    current_color: str = ""
    next_color: str = ""
    score: int = 0
    shots_fired: int = 0
    total_popped: int = 0
    total_dropped: int = 0
    bank_shot_pops: int = 0
    combo: int = 0
    max_combo: int = 0
    garbage_sent: int = 0
    garbage_received: int = 0
    garbage_cancelled: int = 0
    pending_garbage: int = 0
    overflowed: bool = False
    cleared: bool = False

    def roll_color(self) -> str:
        colors = active_colors(self.grid)
        pool = colors if colors else list(BUBBLE_COLORS)
        return self.rng.choice(pool)

    def ensure_queue(self) -> None:
        if not self.current_color:
            self.current_color = self.roll_color()
        if not self.next_color:
            self.next_color = self.roll_color()

    def advance_queue(self) -> str:
        fired = self.current_color
        self.current_color = self.next_color
        self.next_color = self.roll_color()
        # Keep active queue relevant to colors still present on the board
        present = active_colors(self.grid)
        if present:
            if self.current_color not in present:
                self.current_color = self.rng.choice(present)
            if self.next_color not in present:
                self.next_color = self.rng.choice(present)
        return fired

    def to_dict(self) -> dict[str, Any]:
        return {
            "actor": self.actor,
            "grid": [list(row) for row in self.grid],
            "current_color": self.current_color,
            "next_color": self.next_color,
            "remaining_bubbles": remaining_bubbles(self.grid),
            "max_occupied_row": max_occupied_row(self.grid),
            "score": self.score,
            "shots_fired": self.shots_fired,
            "total_popped": self.total_popped,
            "total_dropped": self.total_dropped,
            "bank_shot_pops": self.bank_shot_pops,
            "combo": self.combo,
            "max_combo": self.max_combo,
            "garbage_sent": self.garbage_sent,
            "garbage_received": self.garbage_received,
            "garbage_cancelled": self.garbage_cancelled,
            "pending_garbage": self.pending_garbage,
            "overflowed": self.overflowed,
            "cleared": self.cleared,
        }


class BubbleBobbleGame:
    """星晶泡泡龙对决 — Odd-r Hex-Grid Bubble Shooter Duel & Solo Engine."""

    GAME_TYPE: ClassVar[str] = "bubble_bobble"
    GAME_KIND: ClassVar[str] = "duel"
    TITLE_ZH: ClassVar[str] = "星晶泡泡龙对决"
    MIN_PLAYERS: ClassVar[int] = 1
    MAX_PLAYERS: ClassVar[int] = 2
    DEFAULT_PLAYERS: ClassVar[int] = 2
    SUPPORTS_SOLO: ClassVar[bool] = True
    SUPPORTS_COOP: ClassVar[bool] = False
    game_type: str = "bubble_bobble"

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.difficulty: Difficulty = normalize_difficulty(difficulty)
        norm_mode = str(mode or "duel").strip().lower()
        if norm_mode not in VALID_MODES:
            raise ValueError("模式必须是 duel 或 solo")
        self.mode: BubbleMode = "solo" if norm_mode == "solo" else "duel"

        self.seed: int = (
            int(seed) & 0x7FFFFFFF if is_strict_int(seed) else secrets.randbits(31)
        )
        initial_rows = clamp_int(
            kwargs.get("initial_rows"), 2, 7, INITIAL_FILLED_ROWS
        )
        default_max_shots = (
            DEFAULT_MAX_DUEL_SHOTS if self.mode == "duel" else DEFAULT_MAX_SOLO_SHOTS
        )
        self.max_shots: int = clamp_int(
            kwargs.get("max_shots"), 10, 300, default_max_shots
        )

        # Fair symmetric initial formation & RNG stream for both sides in duel mode
        human_rng = random.Random(self.seed)
        bot_rng = random.Random(self.seed)
        self._ai_rng = random.Random(self.seed ^ 0x6B2E9D13)

        human_grid = generate_initial_grid(human_rng, rows=initial_rows)
        bot_grid = generate_initial_grid(bot_rng, rows=initial_rows)

        self.human: _BubblePlayerState = _BubblePlayerState(
            actor="human",
            rng=human_rng,
            grid=human_grid,
        )
        self.human.ensure_queue()

        self.bot: _BubblePlayerState = _BubblePlayerState(
            actor="bot",
            rng=bot_rng,
            grid=bot_grid,
        )
        self.bot.ensure_queue()

        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: BubbleWinner = None
        self.winner_ids: list[str] = []
        self.turn: BubbleTurn = "human"
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None

        if self.mode == "duel":
            self.status_text: str = (
                f"星晶泡泡龙 1v1 对决开局（难度：{self.difficulty}）："
                "瞄准六角星阵借墙反弹，三连爆破触发悬空大雪崩向对手倾泻压力泡！"
            )
        else:
            self.status_text = (
                "星晶泡泡龙单人清盘挑战开始：精准借墙弹射，消除全部星晶冲击高分！"
            )
        self._emit("start", self.status_text)

    @property
    def summary(self) -> str:
        return self.status_text

    def _emit(
        self,
        kind: str,
        text: str,
        *,
        actor: str = "",
        **fields: Any,
    ) -> None:
        self.seq += 1
        push_event(
            self.events,
            kind,
            text,
            actor=actor,
            seq=self.seq,
            **fields,
        )

    def _set_winner(self, winner: BubbleWinner) -> None:
        self.winner = winner
        self.winner_ids = [winner] if winner in ("human", "bot") else []

    def _finalize(
        self,
        winner: BubbleWinner,
        reason: str,
        *,
        fx_extra: Mapping[str, Any] | None = None,
    ) -> None:
        self.finished = True
        self.phase = "finished"
        self._set_winner(winner)
        self.status_text = reason
        self.last_fx = {
            "type": "match_finish",
            "winner": self.winner,
            "human_score": self.human.score,
            "bot_score": self.bot.score,
            **(dict(fx_extra) if fx_extra else {}),
        }
        self._emit("finish", self.status_text, winner=self.winner)

    def _resolve_duel_tiebreak(self, prefix: str) -> None:
        h_rem = remaining_bubbles(self.human.grid)
        b_rem = remaining_bubbles(self.bot.grid)
        h_key = (self.human.score, -h_rem, self.human.total_dropped)
        b_key = (self.bot.score, -b_rem, self.bot.total_dropped)
        if h_key > b_key:
            winner: BubbleWinner = "human"
            verdict = "你赢得星晶泡泡龙对决！"
        elif b_key > h_key:
            winner = "bot"
            verdict = "星穹对手赢得对决！"
        else:
            winner = "draw"
            verdict = "双方旗鼓相当，平局！"
        self._finalize(
            winner,
            f"{prefix} 结算：你 {self.human.score} 分（余 {h_rem} 晶）vs "
            f"对手 {self.bot.score} 分（余 {b_rem} 晶），{verdict}",
        )

    def _execute_shot(
        self,
        state: _BubblePlayerState,
        opponent: _BubblePlayerState | None,
        *,
        angle_deg: float,
        use_swap: bool = False,
    ) -> dict[str, Any]:
        if not _is_finite_number(angle_deg):
            raise ValueError("angle_deg 必须是有限数值")
        angle = float(angle_deg)
        if not (ANGLE_MIN_DEG <= angle <= ANGLE_MAX_DEG):
            raise ValueError(
                f"发射角度必须在 {ANGLE_MIN_DEG:.0f}° 到 {ANGLE_MAX_DEG:.0f}° 之间"
            )

        if use_swap:
            state.current_color, state.next_color = state.next_color, state.current_color

        shot_color = state.current_color
        sim = simulate_shot_resolution(
            state.grid,
            angle,
            shot_color,
            current_combo=state.combo,
        )
        state.grid = sim["grid"]
        state.shots_fired += 1

        garbage_cancelled = 0
        garbage_sent = 0
        garbage_received_cells: list[dict[str, Any]] = []
        overflow = bool(sim["overflow"])

        if overflow:
            state.overflowed = True
            state.combo = 0
        else:
            state.score += int(sim["score_gain"])
            state.total_popped += int(sim["popped_count"])
            state.total_dropped += int(sim["dropped_count"])
            if int(sim["popped_count"]) >= 3 and int(sim["bounces"]) > 0:
                state.bank_shot_pops += 1
            state.combo = int(sim["combo"])
            state.max_combo = max(state.max_combo, state.combo)
            state.cleared = bool(sim["board_cleared"])

            attack = int(sim["attack"])
            if attack > 0:
                garbage_cancelled = min(attack, state.pending_garbage)
                state.pending_garbage -= garbage_cancelled
                state.garbage_cancelled += garbage_cancelled
                net_sent = attack - garbage_cancelled
                if net_sent > 0 and opponent is not None and self.mode == "duel":
                    opponent.pending_garbage = min(
                        MAX_PENDING_GARBAGE, opponent.pending_garbage + net_sent
                    )
                    state.garbage_sent += net_sent
                    garbage_sent = net_sent
            elif not state.cleared and state.pending_garbage > 0:
                inject_n = min(state.pending_garbage, MAX_GARBAGE_PER_INJECT)
                state.pending_garbage -= inject_n
                added_cells, inject_overflow = _inject_garbage_bubbles(
                    state.grid, inject_n, state.rng
                )
                garbage_received_cells = added_cells
                state.garbage_received += len(added_cells)
                if inject_overflow:
                    overflow = True
                    state.overflowed = True

        # Advance bubble queue
        if not overflow and not state.cleared:
            state.advance_queue()

        return {
            "angle_deg": sim["angle_deg"],
            "color": shot_color,
            "used_swap": use_swap,
            "bounces": sim["bounces"],
            "trajectory": sim["trajectory"],
            "snapped_cell": sim["snapped_cell"],
            "popped_cells": sim["popped_cells"],
            "dropped_cells": sim["dropped_cells"],
            "popped_count": sim["popped_count"],
            "dropped_count": sim["dropped_count"],
            "combo": state.combo,
            "score_gain": sim["score_gain"],
            "attack": sim["attack"],
            "garbage_cancelled": garbage_cancelled,
            "garbage_sent": garbage_sent,
            "garbage_received": len(garbage_received_cells),
            "garbage_received_cells": garbage_received_cells,
            "board_cleared": state.cleared,
            "overflow": overflow,
        }

    def _describe_shot(self, who: str, res: Mapping[str, Any]) -> str:
        color_name = COLOR_META[str(res["color"])]["name"]
        angle = float(res["angle_deg"])
        bounces = int(res["bounces"])
        popped = int(res["popped_count"])
        dropped = int(res["dropped_count"])
        sent = int(res["garbage_sent"])
        cancelled = int(res["garbage_cancelled"])
        received = int(res["garbage_received"])

        bank_txt = f"经 {bounces} 次借墙反弹" if bounces > 0 else "直射"
        parts = [f"{who} 以 {angle:.1f}° {bank_txt}发射{color_name}"]
        if popped > 0:
            parts.append(f"爆破 {popped} 颗星晶")
        if dropped > 0:
            parts.append(f"引发 {dropped} 颗悬空雪崩坠落")
        if cancelled > 0:
            parts.append(f"抵消 {cancelled} 颗压力泡")
        if sent > 0:
            parts.append(f"向对手发送 {sent} 颗压力泡")
        if received > 0:
            parts.append(f"承受 {received} 颗压力泡压境")
        return "，".join(parts) + "。"

    def is_bot_turn(self) -> bool:
        return not self.finished and self.mode == "duel" and self.turn == "bot"

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise TypeError("payload 必须是字典对象")
        actor = str(actor_id or "").strip().lower()
        if actor not in VALID_ACTORS:
            raise ValueError("actor_id 必须是 human 或 bot")
        if self.finished:
            raise ValueError("对局已经结束")

        action = str(payload.get("action") or "").strip().lower()

        if action in ("resign", "forfeit"):
            self.move_count += 1
            if self.mode == "solo" or actor == "human":
                self._finalize(
                    "bot",
                    "你选择认输，本局星晶泡泡龙结束。",
                    fx_extra={"reason": "forfeit", "actor": actor},
                )
            else:
                self._finalize(
                    "human",
                    "星穹对手认输，你赢得星晶泡泡龙对决！",
                    fx_extra={"reason": "forfeit", "actor": actor},
                )
            return {
                "ok": True,
                "action": action,
                "actor": actor,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        if actor != "human":
            raise ValueError("bot 请通过 bot_step() 执行发射")

        if self.turn != "human":
            raise ValueError("当前轮到星穹对手发射星晶")

        if action == "swap_bubble":
            self.human.current_color, self.human.next_color = (
                self.human.next_color,
                self.human.current_color,
            )
            cur_name = COLOR_META[self.human.current_color]["name"]
            self.status_text = f"已切换待发射星晶：当前装填【{cur_name}】。"
            self.last_fx = {
                "type": "swap_bubble",
                "actor": "human",
                "current_color": self.human.current_color,
                "next_color": self.human.next_color,
            }
            self._emit("swap_bubble", self.status_text, actor="human")
            return {
                "ok": True,
                "action": "swap_bubble",
                "actor": "human",
                "current_color": self.human.current_color,
                "next_color": self.human.next_color,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        if action == "shoot":
            if "angle_deg" not in payload:
                raise ValueError("shoot 必须提供 angle_deg")
            use_swap = bool(payload.get("use_swap", False))
            res = self._execute_shot(
                self.human,
                self.bot if self.mode == "duel" else None,
                angle_deg=payload["angle_deg"],  # type: ignore[arg-type]
                use_swap=use_swap,
            )
            self.move_count += 1

            if res["overflow"]:
                if self.mode == "solo":
                    self._finalize(
                        "bot",
                        f"星晶阵触底溢出！单人挑战结束，最终得分 {self.human.score}。",
                        fx_extra={"reason": "human_overflow", "shot": res},
                    )
                else:
                    self._finalize(
                        "bot",
                        f"你的星晶阵触底溢出！星穹对手赢得对决（你 {self.human.score} 分 vs "
                        f"对手 {self.bot.score} 分）。",
                        fx_extra={"reason": "human_overflow", "shot": res},
                    )
            elif res["board_cleared"]:
                self._finalize(
                    "human",
                    f"完美清盘！你清空了全部星晶，以 {self.human.score} 分赢得星晶泡泡龙！",
                    fx_extra={"reason": "human_clear", "shot": res},
                )
            elif self.mode == "solo":
                if self.human.shots_fired >= self.max_shots:
                    won_solo = self.human.score >= 2500
                    self._finalize(
                        "human" if won_solo else "bot",
                        f"单人 {self.max_shots} 发挑战完成！最终得分 {self.human.score}"
                        + ("，达成高分通关！" if won_solo else "，再接再厉！"),
                        fx_extra={"reason": "solo_shots_limit", "shot": res},
                    )
                else:
                    self.status_text = self._describe_shot("你", res)
                    self.last_fx = {"type": "shot", "actor": "human", **res}
                    self._emit("shoot", self.status_text, actor="human", **res)
            else:
                self.turn = "bot"
                self.status_text = self._describe_shot("你", res)
                self.last_fx = {"type": "shot", "actor": "human", **res}
                self._emit("shoot", self.status_text, actor="human", **res)

            return {
                "ok": True,
                "action": "shoot",
                "actor": "human",
                **res,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        raise ValueError(f"不支持的泡泡龙操作：{action}")

    def _candidate_angles_for_color(
        self,
        grid: list[list[str | None]],
        color: str,
        level: Difficulty,
    ) -> list[float]:
        """Generate sweep + direct-aim + left/right wall bank-shot angles."""
        angles: dict[int, float] = {}

        def _add_angle(deg: float) -> None:
            if ANGLE_MIN_DEG + 1.0 <= deg <= ANGLE_MAX_DEG - 1.0:
                key = round(deg * 2.0)
                if key not in angles:
                    angles[key] = round(deg, 2)

        step = 8 if level == "easy" else (5 if level == "normal" else 4)
        for deg in range(16, 165, step):
            _add_angle(float(deg))

        if level == "easy":
            return list(angles.values())

        # Targeted angles to empty neighbors of matching-color bubbles (direct + bank shots)
        min_x = BUBBLE_RADIUS
        max_x = BOARD_WIDTH - BUBBLE_RADIUS
        target_slots: set[tuple[int, int]] = set()
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                if grid[r][c] == color:
                    for nr, nc in hex_neighbors(r, c):
                        if grid[nr][nc] is None:
                            target_slots.add((nr, nc))

        for tr, tc in target_slots:
            tx, ty = cell_center(tr, tc)
            dy = SHOOTER_Y - ty
            if dy <= 1.0:
                continue
            # Direct line of sight
            dx_direct = tx - SHOOTER_X
            _add_angle(math.degrees(math.atan2(dy, dx_direct)))

            # Left wall mirror bank shot & right wall mirror bank shot
            if level == "hard" or self._ai_rng.random() < 0.6:
                tx_left = 2.0 * min_x - tx
                _add_angle(math.degrees(math.atan2(dy, tx_left - SHOOTER_X)))
                tx_right = 2.0 * max_x - tx
                _add_angle(math.degrees(math.atan2(dy, tx_right - SHOOTER_X)))

        return list(angles.values())

    def _score_bot_simulation(
        self, sim: Mapping[str, Any], shot_color: str, *, used_swap: bool
    ) -> float:
        if sim["overflow"]:
            return -1_000_000.0
        if sim["board_cleared"]:
            return 1_000_000.0

        popped = int(sim["popped_count"])
        dropped = int(sim["dropped_count"])
        attack = int(sim["attack"])
        bounces = int(sim["bounces"])
        after_grid: list[list[str | None]] = sim["grid"]
        snapped = sim["snapped_cell"]

        if popped >= 3:
            val = (
                popped * 135.0
                + dropped * 290.0
                + attack * 200.0
                + (24.0 if bounces > 0 else 0.0)
                - max_occupied_row(after_grid) * 8.0
            )
        else:
            sr = int(snapped["row"]) if snapped is not None else GRID_ROWS - 1
            sc = int(snapped["col"]) if snapped is not None else 0
            same_adj = sum(
                1
                for nr, nc in hex_neighbors(sr, sc)
                if after_grid[nr][nc] == shot_color
            )
            val = (
                same_adj * 58.0
                - sr * 20.0
                - max_occupied_row(after_grid) * 7.0
                - (8.0 if bounces > 0 else 0.0)
            )

        if used_swap:
            val -= 4.0
        return val

    def _choose_bot_shot(self, level: Difficulty) -> tuple[float, bool]:
        color_options: list[tuple[bool, str]] = [(False, self.bot.current_color)]
        if level in ("normal", "hard") and self.bot.next_color != self.bot.current_color:
            color_options.append((True, self.bot.next_color))

        candidates: list[tuple[float, float, bool]] = []
        for use_swap, color in color_options:
            for ang in self._candidate_angles_for_color(self.bot.grid, color, level):
                sim = simulate_shot_resolution(
                    self.bot.grid,
                    ang,
                    color,
                    current_combo=self.bot.combo,
                )
                score = self._score_bot_simulation(sim, color, used_swap=use_swap)
                candidates.append((score, ang, use_swap))

        candidates.sort(key=lambda item: item[0], reverse=True)
        if not candidates:
            return ANGLE_UP_DEG, False

        if level == "hard":
            _, best_ang, best_swap = candidates[0]
            return best_ang, best_swap

        safe = [c for c in candidates if c[0] > -500_000.0] or candidates
        if level == "normal":
            top = safe[: min(2, len(safe))]
            _, ang, use_swap = self._ai_rng.choices(
                top, weights=[75, 25][: len(top)], k=1
            )[0]
            jitter = self._ai_rng.uniform(-1.5, 1.5)
            return max(ANGLE_MIN_DEG, min(ANGLE_MAX_DEG, round(ang + jitter, 2))), use_swap

        # easy
        top = safe[: min(5, len(safe))]
        weights = [len(top) - i for i in range(len(top))]
        _, ang, use_swap = self._ai_rng.choices(top, weights=weights, k=1)[0]
        jitter = self._ai_rng.uniform(-5.0, 5.0)
        return max(ANGLE_MIN_DEG, min(ANGLE_MAX_DEG, round(ang + jitter, 2))), use_swap

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        level: Difficulty = (
            self.difficulty
            if difficulty is None
            else normalize_difficulty(difficulty, default=self.difficulty)
        )

        angle_deg, use_swap = self._choose_bot_shot(level)
        res = self._execute_shot(
            self.bot,
            self.human,
            angle_deg=angle_deg,
            use_swap=use_swap,
        )
        self.move_count += 1

        if res["overflow"]:
            self._finalize(
                "human",
                f"星穹对手的星晶阵触底溢出！你赢得星晶泡泡龙对决（你 {self.human.score} 分 vs "
                f"对手 {self.bot.score} 分）！",
                fx_extra={"reason": "bot_overflow", "shot": res},
            )
        elif res["board_cleared"]:
            self._finalize(
                "bot",
                f"星穹对手率先清空全部星晶，以 {self.bot.score} 分赢得对决！",
                fx_extra={"reason": "bot_clear", "shot": res},
            )
        elif (
            self.human.shots_fired >= self.max_shots
            and self.bot.shots_fired >= self.max_shots
        ):
            self._resolve_duel_tiebreak(f"双方已完成 {self.max_shots} 轮星晶对射！")
        else:
            self.turn = "human"
            self.status_text = self._describe_shot("星穹对手", res) + " 轮到你发射。"
            self.last_fx = {"type": "shot", "actor": "bot", **res}
            self._emit("bot_shoot", self.status_text, actor="bot", **res)

        return {
            "ok": True,
            "action": "shoot",
            "actor": "bot",
            **res,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def preview_trajectory(self, angle_deg: float) -> dict[str, Any]:
        """Compute bounce preview waypoints for the human board at ``angle_deg``."""
        if not _is_finite_number(angle_deg):
            raise ValueError("angle_deg 必须是有限数值")
        angle = float(angle_deg)
        if not (ANGLE_MIN_DEG <= angle <= ANGLE_MAX_DEG):
            raise ValueError(
                f"预览角度必须在 {ANGLE_MIN_DEG:.0f}° 到 {ANGLE_MAX_DEG:.0f}° 之间"
            )
        return trace_and_snap_shot(self.human.grid, angle)

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id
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
            "seq": self.seq,
            "seed": self.seed,
            "status_text": self.status_text,
            "summary": self.status_text,
            "events": [dict(ev) for ev in self.events[-20:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "max_shots": self.max_shots,
            "geometry": {
                "grid_cols": GRID_COLS,
                "grid_rows": GRID_ROWS,
                "hex_offset": "odd-r",
                "bubble_radius": BUBBLE_RADIUS,
                "bubble_diameter": BUBBLE_DIAMETER,
                "row_step": round(ROW_STEP, 4),
                "board_width": BOARD_WIDTH,
                "shooter_x": SHOOTER_X,
                "shooter_y": round(SHOOTER_Y, 2),
                "angle_min_deg": ANGLE_MIN_DEG,
                "angle_max_deg": ANGLE_MAX_DEG,
                "angle_up_deg": ANGLE_UP_DEG,
            },
            "colors_meta": {k: dict(v) for k, v in COLOR_META.items()},
            "human": self.human.to_dict(),
            "bot": self.bot.to_dict() if self.mode == "duel" else None,
        }

    def get_result_summary(self) -> dict[str, Any]:
        return {
            "game_type": self.GAME_TYPE,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "summary": self.status_text,
            "human_score": self.human.score,
            "human_popped": self.human.total_popped,
            "human_dropped": self.human.total_dropped,
            "human_bank_shot_pops": self.human.bank_shot_pops,
            "human_garbage_sent": self.human.garbage_sent,
            "human_remaining": remaining_bubbles(self.human.grid),
            "bot_score": self.bot.score if self.mode == "duel" else None,
            "bot_popped": self.bot.total_popped if self.mode == "duel" else None,
            "bot_dropped": self.bot.total_dropped if self.mode == "duel" else None,
            "bot_garbage_sent": self.bot.garbage_sent if self.mode == "duel" else None,
            "bot_remaining": (
                remaining_bubbles(self.bot.grid) if self.mode == "duel" else None
            ),
        }


__all__ = [
    "ANGLE_MAX_DEG",
    "ANGLE_MIN_DEG",
    "ANGLE_UP_DEG",
    "BOARD_WIDTH",
    "BUBBLE_COLORS",
    "BUBBLE_DIAMETER",
    "BUBBLE_RADIUS",
    "COLOR_META",
    "GRID_COLS",
    "GRID_ROWS",
    "ROW_STEP",
    "SHOOTER_X",
    "SHOOTER_Y",
    "BubbleBobbleGame",
    "active_colors",
    "cell_center",
    "compute_bubble_garbage",
    "empty_hex_grid",
    "find_floating_bubbles",
    "find_same_color_cluster",
    "generate_initial_grid",
    "hex_neighbors",
    "remaining_bubbles",
    "simulate_shot_resolution",
    "trace_and_snap_shot",
]
