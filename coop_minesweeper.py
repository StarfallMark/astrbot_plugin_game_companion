from __future__ import annotations

import secrets
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

MinesweeperPhase = Literal["playing", "finished"]
CellState = Literal["hidden", "revealed", "flagged", "defused"]
MinesweeperActor = Literal["human", "bot"]

MAX_SHIELDS = 3
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
BOARD_SPECS: dict[Difficulty, tuple[int, int, int]] = {
    # (rows, cols, total_mines)
    "easy": (9, 9, 10),
    "normal": (9, 9, 10),
    "hard": (10, 10, 16),
}
NEIGHBOR_DELTAS: tuple[tuple[int, int], ...] = (
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1),           (0, 1),
    (1, -1),  (1, 0),  (1, 1),
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(slots=True)
class CoopMinesweeperGame:
    """Authoritative 1v1 Cooperative Minesweeper (双人协力扫雷) with logical Bot solver.

    Strict privacy invariant:
    - Unrevealed mine coordinates are NEVER exposed in ``snapshot()`` while active.
    - ``bot_assist()`` is a 100% zero-cheat deterministic constraint solver that
      inspects ONLY public revealed numbers, flags, and defused mines.
    """

    difficulty: Difficulty = "normal"
    phase: MinesweeperPhase = "playing"
    finished: bool = False
    coop_won: bool = False
    winner: str = ""
    draw: bool = False
    rows: int = 9
    cols: int = 9
    total_mines: int = 10
    shields: int = MAX_SHIELDS
    auto_assist: bool = False
    last_assist: dict[str, Any] | None = None
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _mines: set[tuple[int, int]] = field(default_factory=set, repr=False)
    _mines_placed: bool = field(default=False, repr=False)
    _states: list[list[CellState]] = field(default_factory=list, repr=False)
    _by: list[list[str]] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if not self._states:
            default_r, default_c, default_m = BOARD_SPECS[self.difficulty]
            if self._mines:
                self._mines_placed = True
                self.total_mines = len(self._mines)
            else:
                self.rows = default_r
                self.cols = default_c
                self.total_mines = default_m
            self._states = [
                ["hidden" for _ in range(self.cols)] for _ in range(self.rows)
            ]
            self._by = [["" for _ in range(self.cols)] for _ in range(self.rows)]

    @property
    def safe_total(self) -> int:
        return self.rows * self.cols - self.total_mines

    @property
    def safe_revealed(self) -> int:
        return sum(
            1
            for r in range(self.rows)
            for c in range(self.cols)
            if self._states[r][c] == "revealed"
        )

    @property
    def flags_placed(self) -> int:
        return sum(
            1
            for r in range(self.rows)
            for c in range(self.cols)
            if self._states[r][c] == "flagged"
        )

    def set_auto_assist(self, enabled: bool) -> dict[str, Any]:
        """Toggle automatic Bot logical assistance after human safe reveals."""
        self.auto_assist = bool(enabled)
        event = {"action": "set_auto_assist", "auto_assist": self.auto_assist}
        self._record_event(event)
        return dict(event)

    def reveal(
        self, row: int, col: int, *, actor: MinesweeperActor = "human"
    ) -> dict[str, Any]:
        """Reveal cell ``(row, col)``; guarantees safe 3x3 first click and absorbs mine hits with shields."""
        self._require_active()
        self._validate_coord(row, col)

        state = self._states[row][col]
        if state == "flagged":
            raise ValueError("该格已标旗，请先取消标旗再翻开")
        if state in {"revealed", "defused"}:
            raise ValueError("该格已经翻开")

        if not self._mines_placed:
            self._place_mines(safe_center=(row, col))

        event = self._reveal_cell_internal(row, col, actor=actor)

        # Optional automatic Bot logical assist after a safe human move (never guesses!)
        auto_result: dict[str, Any] | None = None
        if (
            self.auto_assist
            and actor == "human"
            and not self.finished
            and not event["hit_mine"]
        ):
            assist = self._run_bot_assist(allow_recommend_only=False)
            if assist is not None:
                auto_result = assist
                event["auto_assist_event"] = assist
                event["finished"] = self.finished
                event["coop_won"] = self.coop_won
                event["winner"] = self.winner

        self._record_event(event)
        if auto_result is not None:
            self.last_assist = {
                "row": auto_result["row"],
                "col": auto_result["col"],
                "action": auto_result["action"],
                "reason": auto_result["reason"],
            }
        return dict(event)

    def toggle_flag(
        self, row: int, col: int, *, actor: MinesweeperActor = "human"
    ) -> dict[str, Any]:
        """Place or remove a mine flag on a hidden cell."""
        self._require_active()
        self._validate_coord(row, col)

        state = self._states[row][col]
        if state == "hidden":
            self._states[row][col] = "flagged"
            self._by[row][col] = actor
            flagged = True
        elif state == "flagged":
            self._states[row][col] = "hidden"
            self._by[row][col] = ""
            flagged = False
        else:
            raise ValueError("已翻开或已排雷的格子不能标旗")

        event: dict[str, Any] = {
            "action": "toggle_flag",
            "actor": actor,
            "row": row,
            "col": col,
            "flagged": flagged,
            "flags_placed": self.flags_placed,
        }
        self._record_event(event)
        return dict(event)

    def chord(
        self, row: int, col: int, *, actor: MinesweeperActor = "human"
    ) -> dict[str, Any]:
        """Chord-reveal all hidden neighbors around a satisfied numbered cell."""
        self._require_active()
        self._validate_coord(row, col)

        if self._states[row][col] != "revealed":
            raise ValueError("只能对已翻开的数字格执行双击展开")
        adj = self._adjacent_mines(row, col)
        if adj <= 0:
            raise ValueError("空白格无需双击展开")

        neighbors = self._neighbors(row, col)
        marked = sum(
            1
            for nr, nc in neighbors
            if self._states[nr][nc] in {"flagged", "defused"}
        )
        if marked != adj:
            raise ValueError("周围已标旗数量与数字不匹配，无法双击展开")

        hidden_targets = [
            (nr, nc) for nr, nc in neighbors if self._states[nr][nc] == "hidden"
        ]
        if not hidden_targets:
            raise ValueError("周围没有可展开的未翻开格子")

        total_revealed = 0
        mines_hit = 0
        for nr, nc in hidden_targets:
            if self.finished:
                break
            if self._states[nr][nc] != "hidden":
                continue
            sub = self._reveal_cell_internal(nr, nc, actor=actor)
            total_revealed += int(sub["revealed_count"])
            if sub["hit_mine"]:
                mines_hit += 1

        event: dict[str, Any] = {
            "action": "chord",
            "actor": actor,
            "row": row,
            "col": col,
            "revealed_count": total_revealed,
            "mines_hit": mines_hit,
            "shields": self.shields,
            "safe_revealed": self.safe_revealed,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }
        self._record_event(event)
        return dict(event)

    def bot_assist(self) -> dict[str, Any]:
        """Run deterministic zero-cheat constraint solver (1 proven flag/reveal or safe recommendation)."""
        self._require_active()
        result = self._run_bot_assist(allow_recommend_only=True)
        assert result is not None
        self.last_assist = {
            "row": result["row"],
            "col": result["col"],
            "action": result["action"],
            "reason": result["reason"],
        }
        self._record_event(result)
        return dict(result)

    def resign_human(self) -> None:
        """Forfeit the co-op minesweeper board cleanly."""
        self._require_active()
        self._finish(coop_won=False)
        self._record_event({"action": "resign", "actor": "human", "winner": "failed"})

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe board state (NEVER leaks unrevealed mines while active!)."""
        _ = viewer_is_player
        cells: list[list[dict[str, Any]]] = []
        for r in range(self.rows):
            row_cells: list[dict[str, Any]] = []
            for c in range(self.cols):
                st = self._states[r][c]
                adj = self._adjacent_mines(r, c) if st == "revealed" else None
                row_cells.append(
                    {
                        "state": st,
                        "adjacent": adj,
                        "by": self._by[r][c],
                    }
                )
            cells.append(row_cells)

        snap: dict[str, Any] = {
            "kind": "coop_minesweeper",
            "phase": self.phase,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "draw": self.draw,
            "difficulty": self.difficulty,
            "rows": self.rows,
            "cols": self.cols,
            "total_mines": self.total_mines,
            "flags_placed": self.flags_placed,
            "safe_revealed": self.safe_revealed,
            "safe_total": self.safe_total,
            "shields": self.shields,
            "max_shields": MAX_SHIELDS,
            "auto_assist": self.auto_assist,
            "cells": cells,
            "last_assist": dict(self.last_assist) if self.last_assist else None,
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(item) for item in self.history[-24:]],
        }
        if self.finished:
            snap["mines"] = [[r, c] for r, c in sorted(self._mines)]
        return snap

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    def _require_active(self) -> None:
        if self.finished:
            raise ValueError("本局协力扫雷已经结束")

    def _validate_coord(self, row: int, col: int) -> None:
        if not (_is_strict_int(row) and _is_strict_int(col)):
            raise ValueError("坐标必须是整数")
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            raise ValueError("坐标超出雷区范围")

    def _neighbors(self, row: int, col: int) -> list[tuple[int, int]]:
        result: list[tuple[int, int]] = []
        for dr, dc in NEIGHBOR_DELTAS:
            nr, nc = row + dr, col + dc
            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                result.append((nr, nc))
        return result

    def _adjacent_mines(self, row: int, col: int) -> int:
        return sum(1 for nr, nc in self._neighbors(row, col) if (nr, nc) in self._mines)

    def _place_mines(self, *, safe_center: tuple[int, int]) -> None:
        sr, sc = safe_center
        safe_zone = {
            (r, c)
            for r in range(max(0, sr - 1), min(self.rows, sr + 2))
            for c in range(max(0, sc - 1), min(self.cols, sc + 2))
        }
        candidates = [
            (r, c)
            for r in range(self.rows)
            for c in range(self.cols)
            if (r, c) not in safe_zone
        ]
        # Fisher-Yates shuffle via secrets
        for idx in range(len(candidates) - 1, 0, -1):
            swap = secrets.randbelow(idx + 1)
            candidates[idx], candidates[swap] = candidates[swap], candidates[idx]
        self._mines = set(candidates[: self.total_mines])
        self._mines_placed = True

    def _reveal_cell_internal(
        self, row: int, col: int, *, actor: MinesweeperActor
    ) -> dict[str, Any]:
        if (row, col) in self._mines:
            self._states[row][col] = "defused"
            self._by[row][col] = actor
            self.shields = max(0, self.shields - 1)
            if self.shields <= 0:
                self._finish(coop_won=False)
            return {
                "action": "reveal",
                "actor": actor,
                "row": row,
                "col": col,
                "hit_mine": True,
                "defused": True,
                "revealed_count": 0,
                "shields": self.shields,
                "safe_revealed": self.safe_revealed,
                "finished": self.finished,
                "coop_won": self.coop_won,
                "winner": self.winner,
            }

        # Flood-fill BFS on zero-adjacent safe regions
        revealed_count = 0
        queue: deque[tuple[int, int]] = deque([(row, col)])
        while queue:
            cr, cc = queue.popleft()
            if self._states[cr][cc] != "hidden":
                continue
            if (cr, cc) in self._mines:
                continue
            self._states[cr][cc] = "revealed"
            self._by[cr][cc] = actor
            revealed_count += 1
            if self._adjacent_mines(cr, cc) == 0:
                for nr, nc in self._neighbors(cr, cc):
                    if self._states[nr][nc] == "hidden" and (nr, nc) not in self._mines:
                        queue.append((nr, nc))

        if self.safe_revealed >= self.safe_total:
            self._finish(coop_won=True)

        return {
            "action": "reveal",
            "actor": actor,
            "row": row,
            "col": col,
            "hit_mine": False,
            "defused": False,
            "revealed_count": revealed_count,
            "shields": self.shields,
            "safe_revealed": self.safe_revealed,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }

    def _run_bot_assist(
        self, *, allow_recommend_only: bool
    ) -> dict[str, Any] | None:
        # Unopened board: safe center recommendation (never risks a shield)
        if self.safe_revealed == 0:
            if not allow_recommend_only:
                return None
            cr, cc = self.rows // 2, self.cols // 2
            return {
                "action": "recommend",
                "actor": "bot",
                "row": cr,
                "col": cc,
                "reason": f"首步 3×3 绝对安全，推荐先点中心格 ({cr + 1}, {cc + 1}) 展开视野！",
            }

        # Collect frontier equations strictly from PUBLIC revealed cells & flags/defused
        equations: list[tuple[frozenset[tuple[int, int]], int, tuple[int, int]]] = []
        contradiction_cell: tuple[int, int] | None = None

        for r in range(self.rows):
            for c in range(self.cols):
                if self._states[r][c] != "revealed":
                    continue
                adj = self._adjacent_mines(r, c)
                if adj <= 0:
                    continue
                neighbors = self._neighbors(r, c)
                known_mines = sum(
                    1
                    for nr, nc in neighbors
                    if self._states[nr][nc] in {"flagged", "defused"}
                )
                hidden = [
                    (nr, nc)
                    for nr, nc in neighbors
                    if self._states[nr][nc] == "hidden"
                ]
                rem = adj - known_mines
                if rem < 0:
                    contradiction_cell = (r, c)
                    continue
                if not hidden:
                    continue

                # Rule 1a: 100% proven safe cell!
                if rem == 0:
                    tr, tc = hidden[0]
                    res = self._reveal_cell_internal(tr, tc, actor="bot")
                    return {
                        **res,
                        "action": "reveal",
                        "actor": "bot",
                        "row": tr,
                        "col": tc,
                        "reason": f"由 ({r + 1}, {c + 1}) 的数字 {adj} 周围地雷已满，逻辑推演 ({tr + 1}, {tc + 1}) 100% 安全并已翻开！",
                    }

                # Rule 1b: 100% proven mine cell!
                if rem == len(hidden):
                    tr, tc = hidden[0]
                    self._states[tr][tc] = "flagged"
                    self._by[tr][tc] = "bot"
                    return {
                        "action": "flag",
                        "actor": "bot",
                        "row": tr,
                        "col": tc,
                        "flags_placed": self.flags_placed,
                        "reason": f"由 ({r + 1}, {c + 1}) 的数字 {adj} 仅剩 {rem} 个未翻格，逻辑锁定 ({tr + 1}, {tc + 1}) 必为地雷并已标旗！",
                    }

                equations.append((frozenset(hidden), rem, (r, c)))

        # Rule 2: Coupled subset-difference constraint solver (H1 < H2)
        for idx_a, (h1, r1, src1) in enumerate(equations):
            for idx_b, (h2, r2, src2) in enumerate(equations):
                if idx_a == idx_b or not (h1 < h2):
                    continue
                diff = sorted(h2 - h1)
                r_diff = r2 - r1
                if r_diff == 0:
                    tr, tc = diff[0]
                    res = self._reveal_cell_internal(tr, tc, actor="bot")
                    return {
                        **res,
                        "action": "reveal",
                        "actor": "bot",
                        "row": tr,
                        "col": tc,
                        "reason": f"联立 ({src1[0] + 1},{src1[1] + 1}) 与 ({src2[0] + 1},{src2[1] + 1}) 的差集推演，({tr + 1}, {tc + 1}) 100% 安全并已翻开！",
                    }
                if r_diff == len(diff):
                    tr, tc = diff[0]
                    self._states[tr][tc] = "flagged"
                    self._by[tr][tc] = "bot"
                    return {
                        "action": "flag",
                        "actor": "bot",
                        "row": tr,
                        "col": tc,
                        "flags_placed": self.flags_placed,
                        "reason": f"联立 ({src1[0] + 1},{src1[1] + 1}) 与 ({src2[0] + 1},{src2[1] + 1}) 的差集推演，({tr + 1}, {tc + 1}) 必为地雷并已标旗！",
                    }

        if not allow_recommend_only:
            return None

        if contradiction_cell is not None:
            cr, cc = contradiction_cell
            return {
                "action": "recommend",
                "actor": "bot",
                "row": cr,
                "col": cc,
                "reason": f"注意：({cr + 1}, {cc + 1}) 周围标旗数超过了数字提示，请检查附近是否有误标旗！",
            }

        # Rule 3: No 100% proof exists -> recommend lowest-risk cell WITHOUT risking a shield!
        risk_map: dict[tuple[int, int], float] = {}
        for h_set, rem, _src in equations:
            local_risk = rem / len(h_set)
            for cell in h_set:
                risk_map[cell] = max(risk_map.get(cell, 0.0), local_risk)

        hidden_all = [
            (r, c)
            for r in range(self.rows)
            for c in range(self.cols)
            if self._states[r][c] == "hidden"
        ]
        if not hidden_all:
            return {
                "action": "recommend",
                "actor": "bot",
                "row": 0,
                "col": 0,
                "reason": "当前没有未翻开的格子。",
            }

        # Interior/non-frontier cells estimate remaining density
        rem_mines_est = max(
            1,
            self.total_mines
            - sum(
                1
                for r in range(self.rows)
                for c in range(self.cols)
                if self._states[r][c] in {"flagged", "defused"}
            ),
        )
        base_density = min(0.95, rem_mines_est / len(hidden_all))
        best_cell = min(
            hidden_all,
            key=lambda cell: (risk_map.get(cell, base_density), cell),
        )
        est_pct = int(round(risk_map.get(best_cell, base_density) * 100))
        return {
            "action": "recommend",
            "actor": "bot",
            "row": best_cell[0],
            "col": best_cell[1],
            "reason": f"当前没有 100% 必定推演格，不冒护盾风险；推荐试探风险较低的 ({best_cell[0] + 1}, {best_cell[1] + 1})（估计雷率约 {est_pct}%）。",
        }

    def _finish(self, *, coop_won: bool) -> None:
        self.phase = "finished"
        self.finished = True
        self.coop_won = bool(coop_won)
        self.winner = "team" if self.coop_won else "failed"

    def _record_event(self, event: dict[str, Any]) -> None:
        self.last_event = dict(event)
        self.history.append(dict(event))
        del self.history[:-48]
