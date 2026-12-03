from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

BattleshipActor = Literal["human", "bot"]
BattleshipPhase = Literal["setup", "playing", "finished"]
Orientation = Literal["h", "v"]

BOARD_SIZE = 8
CELL_EMPTY = 0
CELL_SHIP = 1
CELL_MISS = 2
CELL_HIT = 3
CELL_SUNK = 4

FLEET_SPEC: tuple[tuple[str, str, int], ...] = (
    ("carrier", "航母", 4),
    ("cruiser", "巡洋舰", 3),
    ("destroyer", "驱逐舰", 3),
    ("submarine", "潜艇", 2),
)
FLEET_LOOKUP: dict[str, tuple[str, int]] = {
    ship_id: (name, size) for ship_id, name, size in FLEET_SPEC
}
TOTAL_SHIP_CELLS = sum(size for _ship_id, _name, size in FLEET_SPEC)
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
ORTHOGONAL_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _normalize_orientation(orientation: str) -> Orientation:
    raw = str(orientation or "").strip().lower()
    if raw in {"h", "horizontal", "row"}:
        return "h"
    if raw in {"v", "vertical", "col"}:
        return "v"
    raise ValueError("舰船方向必须是 h（横向）或 v（纵向）")


def _ship_cells(
    row: int, col: int, size: int, orientation: Orientation
) -> tuple[tuple[int, int], ...]:
    if orientation == "h":
        return tuple((row, col + offset) for offset in range(size))
    return tuple((row + offset, col) for offset in range(size))


@dataclass(slots=True)
class ShipPlacement:
    """One placed ship on an 8x8 Battleship grid."""

    ship_id: str
    name: str
    size: int
    row: int
    col: int
    orientation: Orientation
    hits: set[tuple[int, int]] = field(default_factory=set)

    @property
    def cells(self) -> tuple[tuple[int, int], ...]:
        return _ship_cells(self.row, self.col, self.size, self.orientation)

    @property
    def sunk(self) -> bool:
        return len(self.hits) >= self.size

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.ship_id,
            "ship_id": self.ship_id,
            "name": self.name,
            "size": self.size,
            "row": self.row,
            "col": self.col,
            "orientation": self.orientation,
            "cells": [[r, c] for r, c in self.cells],
            "hits": [[r, c] for r, c in sorted(self.hits)],
            "sunk": self.sunk,
        }


def generate_random_fleet(*, seed: int | None = None) -> list[ShipPlacement]:
    """Generate a valid non-overlapping 4-ship fleet on an 8x8 grid."""
    rng = (
        random.Random(seed)
        if seed is not None
        else random.Random(secrets.randbits(64))
    )
    for _attempt in range(200):
        occupied: set[tuple[int, int]] = set()
        ships: list[ShipPlacement] = []
        ok = True
        for ship_id, name, size in FLEET_SPEC:
            candidates: list[tuple[int, int, Orientation, tuple[tuple[int, int], ...]]] = []
            for orientation in ("h", "v"):
                max_r = BOARD_SIZE - (size if orientation == "v" else 1)
                max_c = BOARD_SIZE - (size if orientation == "h" else 1)
                for r in range(max_r + 1):
                    for c in range(max_c + 1):
                        cells = _ship_cells(r, c, size, orientation)
                        if not any(cell in occupied for cell in cells):
                            candidates.append((r, c, orientation, cells))
            if not candidates:
                ok = False
                break
            r, c, orientation, cells = rng.choice(candidates)
            occupied.update(cells)
            ships.append(
                ShipPlacement(
                    ship_id=ship_id,
                    name=name,
                    size=size,
                    row=r,
                    col=c,
                    orientation=orientation,
                )
            )
        if ok and len(ships) == len(FLEET_SPEC):
            return ships
    raise RuntimeError("无法生成合法的海战棋舰队布局")


@dataclass(slots=True)
class BattleshipGame:
    """Authoritative 8x8 1v1 Battleship (海战棋) engine with zero-cheat Bot AI.

    Cell encoding in snapshots:
    - ``0``: empty / fog of war
    - ``1``: intact ship (NEVER present on ``enemy_board`` while unfinished, and
      NEVER present on ``human_board`` for spectators while unfinished)
    - ``2``: miss
    - ``3``: hit (ship still afloat)
    - ``4``: sunk ship cell
    """

    difficulty: Difficulty = "normal"
    phase: BattleshipPhase = "setup"
    turn: BattleshipActor = "human"
    winner: BattleshipActor | None = None
    draw: bool = False
    human_ships: list[ShipPlacement] = field(default_factory=list)
    bot_ships: list[ShipPlacement] = field(default_factory=list)
    human_shots: dict[tuple[int, int], bool] = field(default_factory=dict)
    bot_shots: dict[tuple[int, int], bool] = field(default_factory=dict)
    last_human_shot: dict[str, Any] | None = None
    last_bot_shot: dict[str, Any] | None = None
    _hunt_parity: int = field(default_factory=lambda: secrets.randbelow(2), repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if not self.human_ships:
            self.human_ships = generate_random_fleet()
        else:
            self._validate_fleet(self.human_ships)
        if not self.bot_ships:
            self.bot_ships = generate_random_fleet()
        else:
            self._validate_fleet(self.bot_ships)

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or self.winner is not None

    @property
    def human_ships_remaining(self) -> int:
        return sum(1 for ship in self.human_ships if not ship.sunk)

    @property
    def enemy_ships_remaining(self) -> int:
        return sum(1 for ship in self.bot_ships if not ship.sunk)

    def randomize_human_fleet(
        self, *, seed: int | None = None
    ) -> list[dict[str, Any]]:
        """Randomize the player's fleet during the setup phase."""
        if self.phase != "setup":
            raise ValueError("开战后不能再调整舰队布局")
        self.human_ships = generate_random_fleet(seed=seed)
        return [ship.as_dict() for ship in self.human_ships]

    def place_human_ship(
        self, ship_id: str, row: int, col: int, orientation: str
    ) -> dict[str, Any]:
        """Move and validate one player ship during the setup phase."""
        if self.phase != "setup":
            raise ValueError("开战后不能再移动舰船")
        key = str(ship_id or "").strip().lower()
        if key not in FLEET_LOOKUP:
            raise ValueError("未知的舰船类型")
        if not (_is_strict_int(row) and _is_strict_int(col)):
            raise ValueError("舰船坐标必须是整数")
        norm_orient = _normalize_orientation(orientation)
        name, size = FLEET_LOOKUP[key]
        new_cells = _ship_cells(row, col, size, norm_orient)
        if any(not (0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE) for r, c in new_cells):
            raise ValueError("舰船超出 8×8 海域边界")

        other_cells = {
            cell
            for ship in self.human_ships
            if ship.ship_id != key
            for cell in ship.cells
        }
        if any(cell in other_cells for cell in new_cells):
            raise ValueError("舰船位置与己方其他舰船重叠")

        updated = ShipPlacement(
            ship_id=key,
            name=name,
            size=size,
            row=row,
            col=col,
            orientation=norm_orient,
        )
        for index, ship in enumerate(self.human_ships):
            if ship.ship_id == key:
                self.human_ships[index] = updated
                return updated.as_dict()
        self.human_ships.append(updated)
        return updated.as_dict()

    def confirm_setup(self) -> None:
        """Lock fleet placement and enter active combat."""
        if self.phase != "setup":
            raise ValueError("舰队已经确认开战")
        self._validate_fleet(self.human_ships)
        self._validate_fleet(self.bot_ships)
        self.phase = "playing"
        self.turn = "human"

    def fire(self, actor: BattleshipActor, row: int, col: int) -> dict[str, Any]:
        """Fire one shot at ``(row, col)`` on the opponent's 8x8 board."""
        if self.finished:
            raise ValueError("本局海战已经结束")
        if self.phase != "playing":
            raise ValueError("请先确认舰队布阵再开火")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方开火")
        if not (_is_strict_int(row) and _is_strict_int(col)):
            raise ValueError("开火坐标必须是整数")
        if not (0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE):
            raise ValueError("开火坐标超出 8×8 海域边界")

        shots = self.human_shots if actor == "human" else self.bot_shots
        target_ships = self.bot_ships if actor == "human" else self.human_ships
        coord = (row, col)
        if coord in shots:
            raise ValueError("这个坐标已经开火过了")

        hit_ship: ShipPlacement | None = None
        for ship in target_ships:
            if coord in ship.cells:
                ship.hits.add(coord)
                hit_ship = ship
                break

        hit = hit_ship is not None
        shots[coord] = hit
        sunk_ship = hit_ship.as_dict() if (hit_ship is not None and hit_ship.sunk) else None

        if all(ship.sunk for ship in target_ships):
            self.phase = "finished"
            self.winner = actor
        else:
            self.turn = "bot" if actor == "human" else "human"

        event: dict[str, Any] = {
            "actor": actor,
            "row": row,
            "col": col,
            "hit": hit,
            "miss": not hit,
            "sunk_ship": sunk_ship,
            "finished": self.finished,
            "winner": self.winner,
        }
        if actor == "human":
            self.last_human_shot = dict(event)
        else:
            self.last_bot_shot = dict(event)
        return event

    def resign_human(self) -> None:
        """Allow the human player to forfeit the match."""
        if self.finished:
            raise ValueError("本局海战已经结束")
        self.phase = "finished"
        self.winner = "bot"

    def choose_bot_shot(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> tuple[int, int]:
        """Choose the Bot's next shot using ONLY public shot/hit/sunk knowledge."""
        if self.finished or self.phase != "playing" or self.turn != "bot":
            raise ValueError("现在不是 Bot 的开火回合")

        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        unfired = [
            (r, c)
            for r in range(BOARD_SIZE)
            for c in range(BOARD_SIZE)
            if (r, c) not in self.bot_shots
        ]
        if not unfired:
            raise ValueError("没有可开火的坐标")

        sunk_cells = {
            cell for ship in self.human_ships if ship.sunk for cell in ship.cells
        }
        active_hits = sorted(
            coord
            for coord, was_hit in self.bot_shots.items()
            if was_hit and coord not in sunk_cells
        )
        remaining_sizes = [
            ship.size for ship in self.human_ships if not ship.sunk
        ]

        if level == "easy":
            return self._choose_easy_shot(unfired, active_hits, rng)
        if level == "normal":
            return self._choose_normal_shot(unfired, active_hits, remaining_sizes, sunk_cells, rng)
        return self._choose_hard_shot(unfired, active_hits, remaining_sizes, sunk_cells, rng)

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe Battleship state.

        - ``enemy_board`` NEVER contains ``1`` (unhit ships) while unfinished.
        - When ``viewer_is_player=False`` and unfinished, ``human_ships`` is
          ``[]`` and ``human_board`` NEVER contains ``1``.
        """
        reveal_enemy = self.finished
        reveal_human = viewer_is_player or self.finished
        snap: dict[str, Any] = {
            "kind": "battleship",
            "board_size": BOARD_SIZE,
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "difficulty": self.difficulty,
            "human_ships": (
                [ship.as_dict() for ship in self.human_ships] if reveal_human else []
            ),
            "human_board": self._render_board(
                self.human_ships, self.bot_shots, reveal_ships=reveal_human
            ),
            "enemy_board": self._render_board(
                self.bot_ships, self.human_shots, reveal_ships=reveal_enemy
            ),
            "enemy_ships_sunk": [
                ship.as_dict() for ship in self.bot_ships if ship.sunk
            ],
            "enemy_ships_remaining": self.enemy_ships_remaining,
            "human_ships_remaining": self.human_ships_remaining,
            "shots_fired_human": len(self.human_shots),
            "shots_fired_bot": len(self.bot_shots),
            "last_human_shot": dict(self.last_human_shot) if self.last_human_shot else None,
            "last_bot_shot": dict(self.last_bot_shot) if self.last_bot_shot else None,
        }
        if reveal_enemy:
            snap["enemy_ships"] = [ship.as_dict() for ship in self.bot_ships]
        return snap

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    @staticmethod
    def _validate_fleet(ships: list[ShipPlacement]) -> None:
        if len(ships) != len(FLEET_SPEC):
            raise ValueError("舰队必须包含全部 4 艘舰船")
        seen_ids: set[str] = set()
        occupied: set[tuple[int, int]] = set()
        for ship in ships:
            if ship.ship_id not in FLEET_LOOKUP or ship.ship_id in seen_ids:
                raise ValueError("舰船配置重复或包含未知舰种")
            expected_name, expected_size = FLEET_LOOKUP[ship.ship_id]
            if ship.size != expected_size:
                raise ValueError(f"{expected_name}长度无效")
            seen_ids.add(ship.ship_id)
            for r, c in ship.cells:
                if not (0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE):
                    raise ValueError("舰船超出 8×8 海域边界")
                if (r, c) in occupied:
                    raise ValueError("舰队中存在重叠舰船")
                occupied.add((r, c))
        if len(occupied) != TOTAL_SHIP_CELLS:
            raise ValueError("舰队占据格数无效")

    @staticmethod
    def _render_board(
        ships: list[ShipPlacement],
        shots: dict[tuple[int, int], bool],
        *,
        reveal_ships: bool,
    ) -> list[list[int]]:
        grid = [[CELL_EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        ship_by_cell: dict[tuple[int, int], ShipPlacement] = {}
        for ship in ships:
            for r, c in ship.cells:
                ship_by_cell[(r, c)] = ship
                if reveal_ships:
                    grid[r][c] = CELL_SHIP
        for (r, c), was_hit in shots.items():
            if not was_hit:
                grid[r][c] = CELL_MISS
            else:
                ship = ship_by_cell.get((r, c))
                grid[r][c] = CELL_SUNK if (ship is not None and ship.sunk) else CELL_HIT
        return grid

    def _choose_easy_shot(
        self,
        unfired: list[tuple[int, int]],
        active_hits: list[tuple[int, int]],
        rng: random.Random,
    ) -> tuple[int, int]:
        if active_hits and rng.random() < 0.65:
            neighbors = self._orthogonal_unfired_neighbors(active_hits)
            if neighbors:
                return rng.choice(neighbors)
        return rng.choice(unfired)

    def _choose_normal_shot(
        self,
        unfired: list[tuple[int, int]],
        active_hits: list[tuple[int, int]],
        remaining_sizes: list[int],
        sunk_cells: set[tuple[int, int]],
        rng: random.Random,
    ) -> tuple[int, int]:
        if active_hits:
            # Directional lock when 2+ active hits align along a row or column.
            directional = self._directional_extensions(active_hits)
            if directional:
                return rng.choice(directional)
            neighbors = self._orthogonal_unfired_neighbors(active_hits)
            if neighbors:
                return rng.choice(neighbors)

        # Hunt mode: prefer cells that can host the smallest surviving ship.
        min_len = min(remaining_sizes) if remaining_sizes else 2
        blocked = {
            coord for coord, hit in self.bot_shots.items() if not hit
        } | sunk_cells
        viable = [
            coord
            for coord in unfired
            if self._cell_fits_length(coord, min_len, blocked)
        ]
        pool = viable or unfired
        parity_pool = [
            (r, c) for (r, c) in pool if (r + c) % 2 == self._hunt_parity
        ]
        return rng.choice(parity_pool if (parity_pool and rng.random() < 0.65) else pool)

    def _choose_hard_shot(
        self,
        unfired: list[tuple[int, int]],
        active_hits: list[tuple[int, int]],
        remaining_sizes: list[int],
        sunk_cells: set[tuple[int, int]],
        rng: random.Random,
    ) -> tuple[int, int]:
        blocked = {
            coord for coord, hit in self.bot_shots.items() if not hit
        } | sunk_cells
        active_set = set(active_hits)
        heat = [[0.0 for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

        for length in remaining_sizes:
            for orientation in ("h", "v"):
                max_r = BOARD_SIZE - (length if orientation == "v" else 1)
                max_c = BOARD_SIZE - (length if orientation == "h" else 1)
                for r in range(max_r + 1):
                    for c in range(max_c + 1):
                        cells = _ship_cells(r, c, length, orientation)
                        if any(cell in blocked for cell in cells):
                            continue
                        if active_set:
                            overlap = sum(1 for cell in cells if cell in active_set)
                            if overlap == 0:
                                continue
                            weight = float(100**overlap)
                        else:
                            weight = 1.0
                        for cr, cc in cells:
                            if (cr, cc) not in self.bot_shots:
                                heat[cr][cc] += weight

        if not active_set:
            # Checkerboard parity bonus in hunt mode for minimum-shot coverage.
            for r, c in unfired:
                if (r + c) % 2 == self._hunt_parity:
                    heat[r][c] *= 1.35

        best_score = max(heat[r][c] for r, c in unfired)
        if best_score <= 0.0:
            return rng.choice(unfired)
        top_cells = [
            (r, c) for r, c in unfired if heat[r][c] >= best_score - 1e-9
        ]
        return rng.choice(top_cells)

    def _orthogonal_unfired_neighbors(
        self, cells: list[tuple[int, int]]
    ) -> list[tuple[int, int]]:
        found: set[tuple[int, int]] = set()
        for r, c in cells:
            for dr, dc in ORTHOGONAL_DIRS:
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < BOARD_SIZE
                    and 0 <= nc < BOARD_SIZE
                    and (nr, nc) not in self.bot_shots
                ):
                    found.add((nr, nc))
        return sorted(found)

    def _directional_extensions(
        self, active_hits: list[tuple[int, int]]
    ) -> list[tuple[int, int]]:
        if len(active_hits) < 2:
            return []
        extensions: set[tuple[int, int]] = set()
        hit_set = set(active_hits)
        # Check horizontal runs
        by_row: dict[int, list[int]] = {}
        by_col: dict[int, list[int]] = {}
        for r, c in active_hits:
            by_row.setdefault(r, []).append(c)
            by_col.setdefault(c, []).append(r)

        for r, cols in by_row.items():
            if len(cols) >= 2:
                cols_sorted = sorted(cols)
                for candidate_c in (cols_sorted[0] - 1, cols_sorted[-1] + 1):
                    if (
                        0 <= candidate_c < BOARD_SIZE
                        and (r, candidate_c) not in self.bot_shots
                    ):
                        extensions.add((r, candidate_c))
                # Fill any internal gap between collinear hits
                for c in range(cols_sorted[0], cols_sorted[-1] + 1):
                    if (r, c) not in hit_set and (r, c) not in self.bot_shots:
                        extensions.add((r, c))

        for c, rows in by_col.items():
            if len(rows) >= 2:
                rows_sorted = sorted(rows)
                for candidate_r in (rows_sorted[0] - 1, rows_sorted[-1] + 1):
                    if (
                        0 <= candidate_r < BOARD_SIZE
                        and (candidate_r, c) not in self.bot_shots
                    ):
                        extensions.add((candidate_r, c))
                for r in range(rows_sorted[0], rows_sorted[-1] + 1):
                    if (r, c) not in hit_set and (r, c) not in self.bot_shots:
                        extensions.add((r, c))

        return sorted(extensions)

    @staticmethod
    def _cell_fits_length(
        coord: tuple[int, int], length: int, blocked: set[tuple[int, int]]
    ) -> bool:
        r, c = coord
        # Horizontal span
        left = c
        while left > 0 and (r, left - 1) not in blocked:
            left -= 1
        right = c
        while right + 1 < BOARD_SIZE and (r, right + 1) not in blocked:
            right += 1
        if right - left + 1 >= length:
            return True
        # Vertical span
        top = r
        while top > 0 and (top - 1, c) not in blocked:
            top -= 1
        bottom = r
        while bottom + 1 < BOARD_SIZE and (bottom + 1, c) not in blocked:
            bottom += 1
        return bottom - top + 1 >= length
