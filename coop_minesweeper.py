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
INITIAL_SONAR_CHARGES = 3
MAX_SONAR_CHARGES = 4
MAX_RESONANCE = 100
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
BOARD_SPECS: dict[Difficulty, tuple[int, int, int]] = {
    # (rows, cols, total_mines)
    "easy": (9, 9, 10),
    "normal": (9, 9, 10),
    "hard": (10, 10, 16),
}
JAMMED_COUNTS: dict[Difficulty, int] = {
    "easy": 3,
    "normal": 3,
    "hard": 5,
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
    """Authoritative 1v1 Asymmetric Cooperative Minesweeper (双人协力扫雷).

    Dual Asymmetric Roles:
    - Player (前线工兵): Reveals/flags/chords safe cells and calls Bot's Sonar Radar.
    - Bot (后方声呐侦察员): Operates a 3x3 Sonar Radar that reports aggregate mine
      density (0..9), decodes signal-jammed ``?`` cells, auto-clears 0-mine sectors,
      and actively executes deterministic constraint sweeps/flags using BOTH revealed
      numbers and 3x3 sonar equations.

    Strict privacy invariants:
    - Unrevealed mine coordinates are NEVER exposed in ``snapshot()`` while active.
    - Jammed markers are NEVER exposed on hidden cells (so they never leak safety).
    - ``bot_assist()`` & partner sweeps are 100% zero-cheat deterministic constraint
      solvers inspecting ONLY public revealed non-jammed numbers, flags, defused
      mines, and public 3x3 sonar aggregate counts.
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
    sonar_charges: int = INITIAL_SONAR_CHARGES
    max_sonar_charges: int = MAX_SONAR_CHARGES
    resonance: int = 0
    max_resonance: int = MAX_RESONANCE
    human_moves: int = 0
    bot_moves: int = 0
    sonar_scans: list[dict[str, Any]] = field(default_factory=list)
    last_bot_steps: list[dict[str, Any]] = field(default_factory=list)
    last_assist: dict[str, Any] | None = None
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _mines: set[tuple[int, int]] = field(default_factory=set, repr=False)
    _mines_placed: bool = field(default=False, repr=False)
    _states: list[list[CellState]] = field(default_factory=list, repr=False)
    _by: list[list[str]] = field(default_factory=list, repr=False)
    _jammed: set[tuple[int, int]] = field(default_factory=set, repr=False)
    _decoded: set[tuple[int, int]] = field(default_factory=set, repr=False)
    _scanned_cells: set[tuple[int, int]] = field(default_factory=set, repr=False)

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

    @property
    def jammed_remaining(self) -> int:
        return len(self._jammed)

    @property
    def jammed_exposed(self) -> int:
        return sum(
            1
            for r, c in self._jammed
            if 0 <= r < self.rows
            and 0 <= c < self.cols
            and self._states[r][c] == "revealed"
        )

    def set_auto_assist(self, enabled: bool) -> dict[str, Any]:
        """Toggle automatic Bot partner sweeps after safe human actions."""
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

        self.last_bot_steps = []
        if actor == "human":
            self.human_moves += 1

        event = self._reveal_cell_internal(row, col, actor=actor)

        resonance_event: dict[str, Any] | None = None
        if not event["hit_mine"]:
            gain = min(16, 6 + int(event["revealed_count"]) * 2)
            resonance_event = self._add_resonance(gain)

        # Automatic Bot partner sweeps after a safe human reveal (100% deterministic, zero guessing!)
        bot_steps: list[dict[str, Any]] = []
        if (
            self.auto_assist
            and actor == "human"
            and not self.finished
            and not event["hit_mine"]
        ):
            bot_steps = self._run_bot_partner_steps(max_steps=2)
            if bot_steps:
                event["auto_assist_event"] = bot_steps[0]
                event["bot_steps"] = list(bot_steps)
                event["finished"] = self.finished
                event["coop_won"] = self.coop_won
                event["winner"] = self.winner
                event["shields"] = self.shields
                event["safe_revealed"] = self.safe_revealed
                last_step = bot_steps[-1]
                self.last_assist = {
                    "row": last_step["row"],
                    "col": last_step["col"],
                    "action": last_step["action"],
                    "reason": last_step["reason"],
                }

        if resonance_event and resonance_event["triggered"]:
            event["resonance_triggered"] = resonance_event
        event["resonance"] = self.resonance
        event["sonar_charges"] = self.sonar_charges
        event["jammed_hit"] = (row, col) in self._jammed

        self._record_event(event)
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

        if actor == "human":
            self.human_moves += 1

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
        """Chord-reveal all hidden neighbors around a satisfied, unjammed numbered cell."""
        self._require_active()
        self._validate_coord(row, col)

        if self._states[row][col] != "revealed":
            raise ValueError("只能对已翻开的数字格执行双击展开")
        if (row, col) in self._jammed:
            raise ValueError("该格正受信号干扰，请先使用搭档声呐扫描破译数字后再展开")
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

        self.last_bot_steps = []
        if actor == "human":
            self.human_moves += 1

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

        resonance_event: dict[str, Any] | None = None
        if mines_hit == 0 and total_revealed > 0:
            resonance_event = self._add_resonance(15)

        bot_steps: list[dict[str, Any]] = []
        if self.auto_assist and actor == "human" and not self.finished and mines_hit == 0:
            bot_steps = self._run_bot_partner_steps(max_steps=2)
            if bot_steps:
                last_step = bot_steps[-1]
                self.last_assist = {
                    "row": last_step["row"],
                    "col": last_step["col"],
                    "action": last_step["action"],
                    "reason": last_step["reason"],
                }

        event: dict[str, Any] = {
            "action": "chord",
            "actor": actor,
            "row": row,
            "col": col,
            "revealed_count": total_revealed,
            "mines_hit": mines_hit,
            "shields": self.shields,
            "safe_revealed": self.safe_revealed,
            "resonance": self.resonance,
            "sonar_charges": self.sonar_charges,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }
        if bot_steps:
            event["auto_assist_event"] = bot_steps[0]
            event["bot_steps"] = list(bot_steps)
        if resonance_event and resonance_event["triggered"]:
            event["resonance_triggered"] = resonance_event
        self._record_event(event)
        return dict(event)

    def sonar_scan(self, row: int, col: int) -> dict[str, Any]:
        """Bot's exclusive 3x3 Sonar Radar scan.

        - Reports ONLY aggregate mine count (0..9) inside the 3x3 sector (zero mine-coord leak!).
        - Permanently decodes any jammed cells inside the 3x3 sector.
        - Auto-clears all hidden cells in the 3x3 sector if ``mines_in_3x3 == 0``.
        - Feeds the 3x3 mine-count equation into Bot's deterministic constraint solver.
        """
        self._require_active()
        self._validate_coord(row, col)
        if self.sonar_charges <= 0:
            raise ValueError("声呐充能已耗尽！继续排雷蓄满共振槽即可补充声呐")

        if not self._mines_placed:
            self._place_mines(safe_center=(row, col))

        sector = self._sector_3x3(row, col)
        jammed_in_sector = [cell for cell in sector if cell in self._jammed]
        already_scanned = any(
            int(s["row"]) == row and int(s["col"]) == col for s in self.sonar_scans
        )
        if already_scanned and not jammed_in_sector:
            raise ValueError("该 3×3 区域已完成声呐扫描，请扫描其他区域")

        self.last_bot_steps = []
        self.sonar_charges -= 1
        self.bot_moves += 1

        mine_count = sum(1 for cell in sector if cell in self._mines)
        for cell in sector:
            self._scanned_cells.add(cell)

        decoded_coords: list[list[int]] = []
        for cell in jammed_in_sector:
            self._jammed.discard(cell)
            self._decoded.add(cell)
            decoded_coords.append([cell[0], cell[1]])

        auto_cleared = 0
        if mine_count == 0:
            for sr, sc in sector:
                if self.finished:
                    break
                if self._states[sr][sc] == "hidden":
                    sub = self._reveal_cell_internal(sr, sc, actor="bot")
                    auto_cleared += int(sub["revealed_count"])

        scan_entry: dict[str, Any] = {
            "row": row,
            "col": col,
            "mines_in_3x3": mine_count,
            "cells_decoded": decoded_coords,
            "auto_cleared": auto_cleared,
        }
        self.sonar_scans = [
            s
            for s in self.sonar_scans
            if not (int(s["row"]) == row and int(s["col"]) == col)
        ]
        self.sonar_scans.append(scan_entry)

        resonance_gain = 12 + len(decoded_coords) * 15
        resonance_event = self._add_resonance(resonance_gain)

        bot_steps: list[dict[str, Any]] = []
        if self.auto_assist and not self.finished:
            bot_steps = self._run_bot_partner_steps(max_steps=1)

        parts = [f"声呐扫描 ({row + 1}, {col + 1}) 3×3 区域：探测到 {mine_count} 颗地雷"]
        if decoded_coords:
            parts.append(f"破译 {len(decoded_coords)} 处干扰信号")
        if auto_cleared:
            parts.append(f"安全区自动清空 {auto_cleared} 格")
        if resonance_event["triggered"]:
            parts.append("触发双人共振充能！")
        reason = "，".join(parts) + "。"

        event: dict[str, Any] = {
            "action": "sonar_scan",
            "actor": "bot",
            "row": row,
            "col": col,
            "mines_in_3x3": mine_count,
            "cells_decoded": decoded_coords,
            "auto_cleared": auto_cleared,
            "sonar_charges": self.sonar_charges,
            "resonance": self.resonance,
            "shields": self.shields,
            "safe_revealed": self.safe_revealed,
            "reason": reason,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }
        if bot_steps:
            event["bot_steps"] = list(bot_steps)
        if resonance_event["triggered"]:
            event["resonance_triggered"] = resonance_event

        self.last_assist = {
            "row": row,
            "col": col,
            "action": "sonar_scan",
            "reason": reason,
        }
        self.last_bot_steps = [dict(event), *bot_steps]
        self._record_event(event)
        return dict(event)

    def bot_assist(self) -> dict[str, Any]:
        """Run deterministic zero-cheat constraint solver (1 proven flag/reveal, jam decode, or safe recommendation)."""
        self._require_active()
        self.last_bot_steps = []
        result = self._run_bot_assist(allow_recommend_only=False)
        if result is None:
            # If an exposed jammed cell is blocking progress and Sonar has charge, decode it!
            exposed_jam = next(
                (
                    (r, c)
                    for r, c in sorted(self._jammed)
                    if self._states[r][c] == "revealed"
                ),
                None,
            )
            if exposed_jam is not None and self.sonar_charges > 0:
                return self.sonar_scan(exposed_jam[0], exposed_jam[1])
            result = self._run_bot_assist(allow_recommend_only=True)
            assert result is not None
        else:
            self.bot_moves += 1
            res_ev = self._add_resonance(12)
            if res_ev["triggered"]:
                result["resonance_triggered"] = res_ev
            result["resonance"] = self.resonance
            result["sonar_charges"] = self.sonar_charges
            result["shields"] = self.shields

        self.last_assist = {
            "row": result["row"],
            "col": result["col"],
            "action": result["action"],
            "reason": result["reason"],
        }
        self.last_bot_steps = [dict(result)]
        self._record_event(result)
        return dict(result)

    def resign_human(self) -> None:
        """Forfeit the co-op minesweeper board cleanly."""
        self._require_active()
        self._finish(coop_won=False)
        self._record_event({"action": "resign", "actor": "human", "winner": "failed"})

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe board state (NEVER leaks unrevealed mines or hidden jam positions while active!)."""
        _ = viewer_is_player
        cells: list[list[dict[str, Any]]] = []
        for r in range(self.rows):
            row_cells: list[dict[str, Any]] = []
            for c in range(self.cols):
                st = self._states[r][c]
                is_jammed = st == "revealed" and (r, c) in self._jammed
                adj = (
                    self._adjacent_mines(r, c)
                    if (st == "revealed" and not is_jammed)
                    else None
                )
                row_cells.append(
                    {
                        "state": st,
                        "adjacent": adj,
                        "by": self._by[r][c],
                        "jammed": is_jammed,
                        "decoded": (r, c) in self._decoded,
                        "scanned": (r, c) in self._scanned_cells,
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
            "sonar_charges": self.sonar_charges,
            "max_sonar_charges": self.max_sonar_charges,
            "sonar_scans": [dict(s) for s in self.sonar_scans[-12:]],
            "resonance": self.resonance,
            "max_resonance": self.max_resonance,
            "jammed_remaining": self.jammed_remaining,
            "jammed_exposed": self.jammed_exposed,
            "human_moves": self.human_moves,
            "bot_moves": self.bot_moves,
            "last_bot_steps": [dict(step) for step in self.last_bot_steps],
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

    def _sector_3x3(self, row: int, col: int) -> list[tuple[int, int]]:
        return [
            (r, c)
            for r in range(max(0, row - 1), min(self.rows, row + 2))
            for c in range(max(0, col - 1), min(self.cols, col + 2))
        ]

    def _adjacent_mines(self, row: int, col: int) -> int:
        return sum(1 for nr, nc in self._neighbors(row, col) if (nr, nc) in self._mines)

    def _place_mines(self, *, safe_center: tuple[int, int]) -> None:
        sr, sc = safe_center
        safe_zone = set(self._sector_3x3(sr, sc))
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

        # Place signal-jammed safe numbered cells outside the 3x3 opening safe zone.
        if not self._jammed:
            jam_target = JAMMED_COUNTS.get(self.difficulty, 3)
            jam_candidates = [
                (r, c)
                for r in range(self.rows)
                for c in range(self.cols)
                if (r, c) not in self._mines
                and (r, c) not in safe_zone
                and self._adjacent_mines(r, c) >= 1
            ]
            for idx in range(len(jam_candidates) - 1, 0, -1):
                swap = secrets.randbelow(idx + 1)
                jam_candidates[idx], jam_candidates[swap] = (
                    jam_candidates[swap],
                    jam_candidates[idx],
                )
            self._jammed = set(jam_candidates[:jam_target])

    def _add_resonance(self, amount: int) -> dict[str, Any]:
        if amount <= 0 or self.finished:
            return {"triggered": False, "sonar_gained": 0, "shield_gained": 0}
        self.resonance += int(amount)
        sonar_gained = 0
        shield_gained = 0
        triggered = False
        while self.resonance >= self.max_resonance:
            self.resonance -= self.max_resonance
            triggered = True
            if self.sonar_charges < self.max_sonar_charges:
                self.sonar_charges += 1
                sonar_gained += 1
            if self.shields < MAX_SHIELDS:
                self.shields += 1
                shield_gained += 1
        return {
            "triggered": triggered,
            "sonar_gained": sonar_gained,
            "shield_gained": shield_gained,
        }

    def _run_bot_partner_steps(self, *, max_steps: int = 2) -> list[dict[str, Any]]:
        steps: list[dict[str, Any]] = []
        for _ in range(max_steps):
            if self.finished:
                break
            assist = self._run_bot_assist(allow_recommend_only=False)
            if assist is None:
                break
            self.bot_moves += 1
            res_ev = self._add_resonance(12)
            if res_ev["triggered"]:
                assist["resonance_triggered"] = res_ev
            assist["resonance"] = self.resonance
            assist["sonar_charges"] = self.sonar_charges
            steps.append(assist)
        self.last_bot_steps = [dict(step) for step in steps]
        return steps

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
            if (cr, cc) not in self._jammed and self._adjacent_mines(cr, cc) == 0:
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
        if self.safe_revealed == 0 and not self.sonar_scans:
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

        # Collect frontier equations strictly from PUBLIC revealed non-jammed cells
        # AND public 3x3 sonar scan aggregate counts (ZERO access to self._mines!).
        equations: list[tuple[frozenset[tuple[int, int]], int, str]] = []
        contradiction_cell: tuple[int, int] | None = None

        for r in range(self.rows):
            for c in range(self.cols):
                if self._states[r][c] != "revealed" or (r, c) in self._jammed:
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

                equations.append((frozenset(hidden), rem, f"({r + 1},{c + 1})"))

        # Add public 3x3 Sonar Scan equations (aggregate count only!)
        for scan in self.sonar_scans:
            sr, sc = int(scan["row"]), int(scan["col"])
            total_in_sector = int(scan["mines_in_3x3"])
            sector = self._sector_3x3(sr, sc)
            known_mines = sum(
                1
                for nr, nc in sector
                if self._states[nr][nc] in {"flagged", "defused"}
            )
            hidden = [
                (nr, nc)
                for nr, nc in sector
                if self._states[nr][nc] == "hidden"
            ]
            rem = total_in_sector - known_mines
            if rem < 0:
                contradiction_cell = (sr, sc)
                continue
            if not hidden:
                continue
            if rem == 0:
                tr, tc = hidden[0]
                res = self._reveal_cell_internal(tr, tc, actor="bot")
                return {
                    **res,
                    "action": "reveal",
                    "actor": "bot",
                    "row": tr,
                    "col": tc,
                    "reason": f"结合 ({sr + 1}, {sc + 1}) 声呐读数 {total_in_sector}，推演 ({tr + 1}, {tc + 1}) 100% 安全并已翻开！",
                }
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
                    "reason": f"结合 ({sr + 1}, {sc + 1}) 声呐读数 {total_in_sector}，锁定 ({tr + 1}, {tc + 1}) 必为地雷并已标旗！",
                }
            equations.append((frozenset(hidden), rem, f"声呐({sr + 1},{sc + 1})"))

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
                        "reason": f"联立 {src1} 与 {src2} 的差集推演，({tr + 1}, {tc + 1}) 100% 安全并已翻开！",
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
                        "reason": f"联立 {src1} 与 {src2} 的差集推演，({tr + 1}, {tc + 1}) 必为地雷并已标旗！",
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
                "reason": f"注意：({cr + 1}, {cc + 1}) 周围标旗数超过了数字/声呐提示，请检查附近是否有误标旗！",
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
        sonar_hint = (
            " 也可以切换「声呐扫描」探测可疑区域！" if self.sonar_charges > 0 else ""
        )
        return {
            "action": "recommend",
            "actor": "bot",
            "row": best_cell[0],
            "col": best_cell[1],
            "reason": f"当前没有 100% 必定推演格，不冒护盾风险；推荐试探风险较低的 ({best_cell[0] + 1}, {best_cell[1] + 1})（估计雷率约 {est_pct}%）。{sonar_hint}",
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
