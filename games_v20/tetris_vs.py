"""星穹俄罗斯方块对战 (Tetris VS) — v0.20.0 Hybrid 60fps & Server-Authoritative Engine.

Supports:
- Authentic 10x20 Guideline Tetris boards for human and AI opponent.
- Fair 7-bag tetromino generator (identical piece sequence for both sides in duel).
- Hold slot, Next-5 queue preview, SRS 4-rotation shapes, and 3-corner T-Spin checks.
- Guideline garbage attack table (Double=1, Triple=2, Tetris=4, T-Spin Single/Double/Triple
  = 2/4/6, Back-to-Back +1, REN combo bonus, Perfect Clear +6) with garbage cancellation.
- Pierre-Dellacherie heuristic AI (landing height, eroded piece cells, row/col transitions,
  holes, cumulative well sums) with calibrated easy/normal/hard difficulty tiers.
- Both server-authoritative piece drops (``drop_piece``, ``hold``) and anti-cheat-validated
  60fps real-time canvas sync (``sync_snapshot``, ``finish_realtime``).
- Duel KO mode (with hurry-up pressure escalation) and Solo 40-line Sprint / Marathon mode.
"""

from __future__ import annotations

import random
import secrets
import zlib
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

TetrisMode = Literal["duel", "solo"]
TetrisTurn = Literal["human", "bot"]
TetrisWinner = Literal["human", "bot", "draw"] | None

VALID_MODES: frozenset[str] = frozenset({"duel", "solo"})
VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})

BOARD_WIDTH = 10
BOARD_HEIGHT = 20
NEXT_PREVIEW_COUNT = 5
MAX_PENDING_GARBAGE = 20
MAX_GARBAGE_PER_RISE = 8
DEFAULT_SPRINT_LINES = 40
DEFAULT_HURRY_UP_PIECES = 60
DEFAULT_MAX_DUEL_PIECES = 240

PIECE_TYPES: tuple[str, ...] = ("I", "O", "T", "S", "Z", "J", "L")
GARBAGE_CELL = "G"
VALID_CELL_TOKENS: frozenset[str] = frozenset((*PIECE_TYPES, GARBAGE_CELL))

PIECE_COLORS: dict[str, dict[str, str]] = {
    "I": {"fill": "#38bdf8", "glow": "#bae6fd", "name": "星轨长条"},
    "O": {"fill": "#facc15", "glow": "#fef08a", "name": "恒星方阵"},
    "T": {"fill": "#a855f7", "glow": "#e9d5ff", "name": "星枢T块"},
    "S": {"fill": "#34d399", "glow": "#a7f3d0", "name": "翠星S块"},
    "Z": {"fill": "#fb7185", "glow": "#fecdd3", "name": "绯星Z块"},
    "J": {"fill": "#60a5fa", "glow": "#bfdbfe", "name": "蓝星J块"},
    "L": {"fill": "#fb923c", "glow": "#fed7aa", "name": "琥珀L块"},
    "G": {"fill": "#64748b", "glow": "#94a3b8", "name": "星岩垃圾"},
}

# Normalized bounding-box coordinates (min_dr == 0, min_dc == 0) for SRS rotations 0, 1, 2, 3.
PIECE_SHAPES: dict[str, tuple[tuple[tuple[int, int], ...], ...]] = {
    "I": (
        ((0, 0), (0, 1), (0, 2), (0, 3)),
        ((0, 0), (1, 0), (2, 0), (3, 0)),
        ((0, 0), (0, 1), (0, 2), (0, 3)),
        ((0, 0), (1, 0), (2, 0), (3, 0)),
    ),
    "O": (
        ((0, 0), (0, 1), (1, 0), (1, 1)),
        ((0, 0), (0, 1), (1, 0), (1, 1)),
        ((0, 0), (0, 1), (1, 0), (1, 1)),
        ((0, 0), (0, 1), (1, 0), (1, 1)),
    ),
    "T": (
        ((0, 1), (1, 0), (1, 1), (1, 2)),
        ((0, 0), (1, 0), (1, 1), (2, 0)),
        ((0, 0), (0, 1), (0, 2), (1, 1)),
        ((0, 1), (1, 0), (1, 1), (2, 1)),
    ),
    "S": (
        ((0, 1), (0, 2), (1, 0), (1, 1)),
        ((0, 0), (1, 0), (1, 1), (2, 1)),
        ((0, 1), (0, 2), (1, 0), (1, 1)),
        ((0, 0), (1, 0), (1, 1), (2, 1)),
    ),
    "Z": (
        ((0, 0), (0, 1), (1, 1), (1, 2)),
        ((0, 1), (1, 0), (1, 1), (2, 0)),
        ((0, 0), (0, 1), (1, 1), (1, 2)),
        ((0, 1), (1, 0), (1, 1), (2, 0)),
    ),
    "J": (
        ((0, 0), (1, 0), (1, 1), (1, 2)),
        ((0, 0), (0, 1), (1, 0), (2, 0)),
        ((0, 0), (0, 1), (0, 2), (1, 2)),
        ((0, 1), (1, 1), (2, 0), (2, 1)),
    ),
    "L": (
        ((0, 2), (1, 0), (1, 1), (1, 2)),
        ((0, 0), (1, 0), (2, 0), (2, 1)),
        ((0, 0), (0, 1), (0, 2), (1, 0)),
        ((0, 0), (0, 1), (1, 1), (2, 1)),
    ),
}

# Unique rotation indices per piece to keep AI search lean and fast.
UNIQUE_ROTATIONS: dict[str, tuple[int, ...]] = {
    "O": (0,),
    "I": (0, 1),
    "S": (0, 1),
    "Z": (0, 1),
    "T": (0, 1, 2, 3),
    "J": (0, 1, 2, 3),
    "L": (0, 1, 2, 3),
}

# T-piece center offsets (dr, dc) relative to normalized bounding box for 3-corner T-Spin rule.
_T_CENTER_OFFSET: tuple[tuple[int, int], ...] = (
    (1, 1),  # rot 0: .X. / XXX
    (1, 0),  # rot 1: X. / XX / X.
    (0, 1),  # rot 2: XXX / .X.
    (1, 1),  # rot 3: .X / XX / .X
)

# Guideline garbage attack tables.
NORMAL_ATTACK_TABLE: dict[int, int] = {0: 0, 1: 0, 2: 1, 3: 2, 4: 4}
TSPIN_ATTACK_TABLE: dict[int, int] = {0: 0, 1: 2, 2: 4, 3: 6}

# Guideline base line-clear scores.
NORMAL_SCORE_TABLE: dict[int, int] = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}
TSPIN_SCORE_TABLE: dict[int, int] = {0: 400, 1: 800, 2: 1200, 3: 1600}

# Pierre-Dellacherie heuristic weights (El-Tetris tuned canonical constants).
_PD_LANDING_HEIGHT = -4.500158825082766
_PD_ERODED_CELLS = 3.4181268101392694
_PD_ROW_TRANSITIONS = -3.2178882868487753
_PD_COL_TRANSITIONS = -9.348695305445199
_PD_HOLES = -7.899265427351652
_PD_WELL_SUMS = -3.3855972247263626


def empty_grid() -> list[list[str | None]]:
    """Create a fresh 20x10 empty board (row 0 = top, row 19 = bottom)."""
    return [[None for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]


def clone_grid(grid: list[list[str | None]]) -> list[list[str | None]]:
    return [list(row) for row in grid]


def board_checksum(grid: list[list[str | None]]) -> str:
    """Compute a deterministic CRC32 hex digest for a 20x10 board."""
    flat = "".join(
        "." if cell is None else str(cell)[0]
        for row in grid
        for cell in row
    )
    return f"{zlib.crc32(flat.encode('ascii')) & 0xFFFFFFFF:08x}"


def piece_cells(piece: str, rotation: int) -> tuple[tuple[int, int], ...]:
    return PIECE_SHAPES[piece][rotation % 4]


def piece_bounds(piece: str, rotation: int) -> tuple[int, int]:
    """Return ``(height, width)`` of the normalized piece bounding box."""
    cells = piece_cells(piece, rotation)
    max_r = max(dr for dr, _ in cells)
    max_c = max(dc for _, dc in cells)
    return max_r + 1, max_c + 1


def can_place(
    grid: list[list[str | None]],
    piece: str,
    rotation: int,
    row: int,
    col: int,
) -> bool:
    for dr, dc in piece_cells(piece, rotation):
        r = row + dr
        c = col + dc
        if r < 0 or r >= BOARD_HEIGHT or c < 0 or c >= BOARD_WIDTH:
            return False
        if grid[r][c] is not None:
            return False
    return True


def hard_drop_row(
    grid: list[list[str | None]],
    piece: str,
    rotation: int,
    col: int,
) -> int | None:
    """Drop piece straight down from row 0; return resting row or ``None`` if blocked at spawn."""
    if not can_place(grid, piece, rotation, 0, col):
        return None
    r = 0
    while can_place(grid, piece, rotation, r + 1, col):
        r += 1
    return r


def count_t_spin_corners(
    grid: list[list[str | None]],
    rotation: int,
    row: int,
    col: int,
) -> int:
    """Count occupied or wall/floor diagonal corners around the T-piece center."""
    cdr, cdc = _T_CENTER_OFFSET[rotation % 4]
    cr = row + cdr
    cc = col + cdc
    filled = 0
    for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        nr = cr + dr
        nc = cc + dc
        if (
            nc < 0
            or nc >= BOARD_WIDTH
            or nr >= BOARD_HEIGHT
            or (nr >= 0 and grid[nr][nc] is not None)
        ):
            filled += 1
    return filled


def find_tucked_t_spin_row(
    grid: list[list[str | None]],
    rotation: int,
    col: int,
    start_row: int,
) -> int | None:
    """Find a legal supported T-Spin cavity in column ``col`` at or below ``start_row``."""
    height, _ = piece_bounds("T", rotation)
    lo = max(0, start_row)
    hi = BOARD_HEIGHT - height
    for r in range(lo, hi + 1):
        if (
            can_place(grid, "T", rotation, r, col)
            and not can_place(grid, "T", rotation, r + 1, col)
            and count_t_spin_corners(grid, rotation, r, col) >= 3
        ):
            return r
    return None


def combo_garbage_bonus(combo_streak: int) -> int:
    """Guideline REN combo garbage bonus (streak 1 = first clear -> 0 bonus)."""
    if combo_streak <= 1:
        return 0
    if combo_streak <= 3:
        return 1
    if combo_streak <= 5:
        return 2
    if combo_streak <= 7:
        return 3
    return 4


def compute_garbage_attack(
    lines_cleared: int,
    *,
    t_spin: bool = False,
    b2b_active: bool = False,
    combo: int = 0,
    perfect_clear: bool = False,
) -> int:
    """Compute Guideline garbage lines sent for a piece lock."""
    if lines_cleared <= 0:
        return 0
    base = (
        TSPIN_ATTACK_TABLE.get(lines_cleared, 0)
        if t_spin
        else NORMAL_ATTACK_TABLE.get(lines_cleared, 0)
    )
    is_difficult = (lines_cleared == 4) or (t_spin and lines_cleared >= 1)
    b2b_bonus = 1 if (is_difficult and b2b_active) else 0
    combo_bonus = combo_garbage_bonus(combo)
    pc_bonus = 6 if perfect_clear else 0
    return base + b2b_bonus + combo_bonus + pc_bonus


def compute_lock_score(
    lines_cleared: int,
    *,
    drop_rows: int = 0,
    t_spin: bool = False,
    b2b_active: bool = False,
    combo: int = 0,
    perfect_clear: bool = False,
) -> int:
    """Compute Guideline score gained on a single piece lock."""
    base = (
        TSPIN_SCORE_TABLE.get(lines_cleared, 0)
        if t_spin
        else NORMAL_SCORE_TABLE.get(lines_cleared, 0)
    )
    is_difficult = (lines_cleared == 4) or (t_spin and lines_cleared >= 1)
    if is_difficult and b2b_active:
        base = round(base * 1.5)
    combo_pts = 50 * max(0, combo - 1) if lines_cleared > 0 else 0
    pc_pts = 2000 if (perfect_clear and lines_cleared > 0) else 0
    drop_pts = max(0, drop_rows) * 2
    return base + combo_pts + pc_pts + drop_pts


def clear_full_lines(
    grid: list[list[str | None]],
) -> tuple[list[list[str | None]], list[int]]:
    """Remove all full rows from ``grid`` and return ``(new_grid, cleared_row_indices)``."""
    cleared_indices: list[int] = []
    remaining: list[list[str | None]] = []
    for r, row in enumerate(grid):
        if all(cell is not None for cell in row):
            cleared_indices.append(r)
        else:
            remaining.append(list(row))
    if not cleared_indices:
        return remaining, cleared_indices
    pad = [[None for _ in range(BOARD_WIDTH)] for _ in range(len(cleared_indices))]
    return pad + remaining, cleared_indices


def is_board_empty(grid: list[list[str | None]]) -> bool:
    return all(cell is None for row in grid for cell in row)


def evaluate_dellacherie(
    grid: list[list[str | None]],
    *,
    landing_height: float,
    eroded_piece_cells: int,
    attack: int = 0,
    attack_weight: float = 0.0,
) -> float:
    """Pierre-Dellacherie board evaluation heuristic (higher is better)."""
    row_transitions = 0
    for r in range(BOARD_HEIGHT):
        row = grid[r]
        prev_filled = True  # Left wall counts as filled
        for c in range(BOARD_WIDTH):
            curr_filled = row[c] is not None
            if curr_filled != prev_filled:
                row_transitions += 1
            prev_filled = curr_filled
        if not prev_filled:  # Right wall counts as filled
            row_transitions += 1

    col_transitions = 0
    holes = 0
    for c in range(BOARD_WIDTH):
        prev_filled = False  # Sky above row 0 is empty
        seen_block = False
        for r in range(BOARD_HEIGHT):
            curr_filled = grid[r][c] is not None
            if curr_filled != prev_filled:
                col_transitions += 1
            if curr_filled:
                seen_block = True
            elif seen_block:
                holes += 1
            prev_filled = curr_filled
        if not prev_filled:  # Floor below row 19 counts as filled
            col_transitions += 1

    well_sums = 0
    for c in range(BOARD_WIDTH):
        depth = 0
        for r in range(BOARD_HEIGHT):
            if grid[r][c] is None:
                left_filled = True if c == 0 else (grid[r][c - 1] is not None)
                right_filled = (
                    True if c == BOARD_WIDTH - 1 else (grid[r][c + 1] is not None)
                )
                if left_filled and right_filled:
                    depth += 1
                    well_sums += depth
                else:
                    depth = 0
            else:
                depth = 0

    return (
        _PD_LANDING_HEIGHT * landing_height
        + _PD_ERODED_CELLS * eroded_piece_cells
        + _PD_ROW_TRANSITIONS * row_transitions
        + _PD_COL_TRANSITIONS * col_transitions
        + _PD_HOLES * holes
        + _PD_WELL_SUMS * well_sums
        + attack_weight * attack
    )


class SevenBag:
    """Guideline 7-Bag randomizer yielding every tetromino once per shuffled bag."""

    def __init__(self, rng: random.Random) -> None:
        self._rng = rng
        self._queue: list[str] = []
        self._ensure(NEXT_PREVIEW_COUNT + 2)

    def _refill(self) -> None:
        bag = list(PIECE_TYPES)
        self._rng.shuffle(bag)
        self._queue.extend(bag)

    def _ensure(self, count: int) -> None:
        while len(self._queue) < count:
            self._refill()

    def pop_next(self) -> str:
        self._ensure(NEXT_PREVIEW_COUNT + 2)
        piece = self._queue.pop(0)
        self._ensure(NEXT_PREVIEW_COUNT + 1)
        return piece

    def peek(self, count: int = NEXT_PREVIEW_COUNT) -> list[str]:
        self._ensure(count)
        return list(self._queue[:count])


@dataclass
class _PlayerBoardState:
    actor: str
    bag: SevenBag
    garbage_rng: random.Random
    grid: list[list[str | None]] = field(default_factory=empty_grid)
    current_piece: str = ""
    hold_piece: str | None = None
    hold_used_this_turn: bool = False
    score: int = 0
    lines_cleared: int = 0
    pieces_placed: int = 0
    combo: int = 0
    max_combo: int = 0
    b2b: bool = False
    b2b_streak: int = 0
    t_spins: int = 0
    tetrises: int = 0
    perfect_clears: int = 0
    garbage_sent: int = 0
    garbage_received: int = 0
    garbage_cancelled: int = 0
    pending_garbage: int = 0
    last_garbage_hole: int = -1
    topped_out: bool = False

    def __post_init__(self) -> None:
        if not self.current_piece:
            self.current_piece = self.bag.pop_next()

    def next_preview(self) -> list[str]:
        return self.bag.peek(NEXT_PREVIEW_COUNT)

    def max_stack_height(self) -> int:
        for r in range(BOARD_HEIGHT):
            if any(cell is not None for cell in self.grid[r]):
                return BOARD_HEIGHT - r
        return 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "actor": self.actor,
            "grid": [list(row) for row in self.grid],
            "checksum": board_checksum(self.grid),
            "current_piece": self.current_piece,
            "hold_piece": self.hold_piece,
            "hold_used_this_turn": self.hold_used_this_turn,
            "next_queue": self.next_preview(),
            "score": self.score,
            "lines_cleared": self.lines_cleared,
            "pieces_placed": self.pieces_placed,
            "combo": self.combo,
            "max_combo": self.max_combo,
            "b2b": self.b2b,
            "b2b_streak": self.b2b_streak,
            "t_spins": self.t_spins,
            "tetrises": self.tetrises,
            "perfect_clears": self.perfect_clears,
            "garbage_sent": self.garbage_sent,
            "garbage_received": self.garbage_received,
            "garbage_cancelled": self.garbage_cancelled,
            "pending_garbage": self.pending_garbage,
            "max_stack_height": self.max_stack_height(),
            "topped_out": self.topped_out,
        }


class TetrisVsGame:
    """星穹俄罗斯方块对战 (Tetris VS) — Duel & Solo Sprint/Marathon Engine."""

    GAME_TYPE: ClassVar[str] = "tetris_vs"
    GAME_KIND: ClassVar[str] = "duel"
    TITLE_ZH: ClassVar[str] = "星穹俄罗斯方块对战"
    MIN_PLAYERS: ClassVar[int] = 1
    MAX_PLAYERS: ClassVar[int] = 2
    DEFAULT_PLAYERS: ClassVar[int] = 2
    SUPPORTS_SOLO: ClassVar[bool] = True
    SUPPORTS_COOP: ClassVar[bool] = False
    game_type: str = "tetris_vs"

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
        self.mode: TetrisMode = "solo" if norm_mode == "solo" else "duel"

        self.seed: int = (
            int(seed) & 0x7FFFFFFF if is_strict_int(seed) else secrets.randbits(31)
        )

        raw_solo_mode = str(kwargs.get("solo_mode") or "sprint").strip().lower()
        self.solo_mode: str = "marathon" if raw_solo_mode == "marathon" else "sprint"
        raw_target_lines = kwargs.get("target_lines", kwargs.get("sprint_lines"))
        if raw_target_lines is None:
            self.target_lines: int = (
                DEFAULT_SPRINT_LINES
                if (self.mode == "solo" and self.solo_mode == "sprint")
                else 0
            )
        else:
            if not is_strict_int(raw_target_lines) or int(raw_target_lines) < 0:
                raise ValueError("target_lines 必须是非负整数")
            self.target_lines = clamp_int(raw_target_lines, 0, 999, DEFAULT_SPRINT_LINES)

        self.hurry_up_pieces: int = clamp_int(
            kwargs.get("hurry_up_pieces"),
            10,
            500,
            DEFAULT_HURRY_UP_PIECES,
        )
        self.max_duel_pieces: int = clamp_int(
            kwargs.get("max_pieces"),
            20,
            1000,
            DEFAULT_MAX_DUEL_PIECES,
        )

        # Fair competitive 7-bag: both sides share the exact same seed stream.
        human_bag_rng = random.Random(self.seed)
        bot_bag_rng = random.Random(self.seed)
        human_garb_rng = random.Random(self.seed ^ 0x5A17C3)
        bot_garb_rng = random.Random(self.seed ^ 0x3C71A5)
        self._ai_rng = random.Random(self.seed ^ 0x7F4A7C15)

        self.human: _PlayerBoardState = _PlayerBoardState(
            actor="human",
            bag=SevenBag(human_bag_rng),
            garbage_rng=human_garb_rng,
        )
        self.bot: _PlayerBoardState = _PlayerBoardState(
            actor="bot",
            bag=SevenBag(bot_bag_rng),
            garbage_rng=bot_garb_rng,
        )

        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: TetrisWinner = None
        self.winner_ids: list[str] = []
        self.turn: TetrisTurn = "human"
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None

        if self.mode == "duel":
            self.status_text: str = (
                f"星穹俄罗斯方块 1v1 对战开局（难度：{self.difficulty}）："
                "双屏 10×20 同序列 7-Bag 公平开战，连消与 T-Spin 可向对手倾泻垃圾行！"
            )
        elif self.target_lines > 0:
            self.status_text = (
                f"星穹俄罗斯方块单人 {self.target_lines} 行竞速开始："
                "保持高效堆叠与连消，极速冲线！"
            )
        else:
            self.status_text = (
                "星穹俄罗斯方块单人马拉松开始：连续消行与 T-Spin 冲击极限高分！"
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

    def _set_winner(self, winner: TetrisWinner) -> None:
        self.winner = winner
        self.winner_ids = [winner] if winner in ("human", "bot") else []

    def _finalize(
        self,
        winner: TetrisWinner,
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
            "human_lines": self.human.lines_cleared,
            "bot_lines": self.bot.lines_cleared,
            **(dict(fx_extra) if fx_extra else {}),
        }
        self._emit("finish", self.status_text, winner=self.winner)

    def _resolve_duel_tiebreak(self, prefix: str) -> None:
        h_key = (self.human.garbage_sent, self.human.score, self.human.lines_cleared)
        b_key = (self.bot.garbage_sent, self.bot.score, self.bot.lines_cleared)
        if h_key > b_key:
            verdict = "你以更高输出与分数获胜！"
            winner: TetrisWinner = "human"
        elif b_key > h_key:
            verdict = "星穹对手以更高输出与分数获胜！"
            winner = "bot"
        else:
            verdict = "双方势均力敌，握手言和！"
            winner = "draw"
        self._finalize(
            winner,
            f"{prefix} 结算：你 {self.human.score} 分（消 {self.human.lines_cleared} 行 / "
            f"发 {self.human.garbage_sent} 垃圾）vs 对手 {self.bot.score} 分（消 "
            f"{self.bot.lines_cleared} 行 / 发 {self.bot.garbage_sent} 垃圾），{verdict}",
        )

    def _apply_hold(self, state: _PlayerBoardState) -> dict[str, Any]:
        if state.hold_used_this_turn:
            raise ValueError("本回合已经使用过暂存（Hold），落块后方可再次暂存")
        prev_current = state.current_piece
        if state.hold_piece is None:
            state.hold_piece = prev_current
            state.current_piece = state.bag.pop_next()
        else:
            state.current_piece, state.hold_piece = state.hold_piece, prev_current
        state.hold_used_this_turn = True
        return {
            "previous_piece": prev_current,
            "current_piece": state.current_piece,
            "hold_piece": state.hold_piece,
        }

    def _rise_garbage(self, state: _PlayerBoardState, count: int) -> tuple[int, bool]:
        """Push ``count`` garbage rows up from the bottom; return ``(risen, topped_out)``."""
        rise = max(0, min(count, state.pending_garbage, MAX_GARBAGE_PER_RISE))
        if rise <= 0:
            return 0, False
        state.pending_garbage -= rise
        state.garbage_received += rise

        # Any block pushed off the top of the 20-row well triggers a KO top-out.
        pushed_out = any(
            cell is not None for row in state.grid[:rise] for cell in row
        )
        new_rows: list[list[str | None]] = []
        hole = state.last_garbage_hole
        for _ in range(rise):
            if hole < 0 or state.garbage_rng.random() < 0.30:
                hole = state.garbage_rng.randrange(BOARD_WIDTH)
            row: list[str | None] = [GARBAGE_CELL for _ in range(BOARD_WIDTH)]
            row[hole] = None
            new_rows.append(row)
        state.last_garbage_hole = hole
        state.grid = state.grid[rise:] + new_rows
        if pushed_out:
            state.topped_out = True
        return rise, pushed_out

    def _execute_piece_lock(
        self,
        state: _PlayerBoardState,
        opponent: _PlayerBoardState | None,
        *,
        col: int,
        rotation: int,
        use_hold: bool = False,
        t_spin_requested: bool = False,
        explicit_row: int | None = None,
    ) -> dict[str, Any]:
        """Validate and lock a single piece for ``state``, updating lines, garbage, and score."""
        # Validate hold eligibility & peek candidate piece without mutating state/bag
        if use_hold:
            if state.hold_used_this_turn:
                raise ValueError("本回合已经使用过暂存（Hold），落块后方可再次暂存")
            piece = (
                state.hold_piece
                if state.hold_piece is not None
                else state.bag.peek(1)[0]
            )
        else:
            piece = state.current_piece

        if not is_strict_int(rotation) or not (0 <= rotation <= 3):
            raise ValueError("rotation 必须是 0 到 3 的整数")
        height, width = piece_bounds(piece, rotation)
        if not is_strict_int(col) or not (0 <= col <= BOARD_WIDTH - width):
            raise ValueError(f"col 超出棋盘范围（允许 0..{BOARD_WIDTH - width}）")

        landing_row: int | None
        is_t_spin = False

        if explicit_row is not None:
            if not is_strict_int(explicit_row) or not (
                0 <= explicit_row <= BOARD_HEIGHT - height
            ):
                raise ValueError("指定的落点 row 超出合法棋盘范围")
            if not can_place(state.grid, piece, rotation, explicit_row, col):
                raise ValueError("指定的落点与已有方块冲突")
            if can_place(state.grid, piece, rotation, explicit_row + 1, col):
                raise ValueError("指定的落点悬空，未落在底部或方块之上")
            landing_row = explicit_row
            if piece == "T" and t_spin_requested:
                is_t_spin = count_t_spin_corners(state.grid, rotation, landing_row, col) >= 3
        else:
            landing_row = hard_drop_row(state.grid, piece, rotation, col)
            if piece == "T" and t_spin_requested:
                if (
                    landing_row is not None
                    and count_t_spin_corners(state.grid, rotation, landing_row, col) >= 3
                ):
                    is_t_spin = True
                else:
                    tuck_search_start = 0 if landing_row is None else landing_row
                    tucked = find_tucked_t_spin_row(
                        state.grid, rotation, col, tuck_search_start
                    )
                    if tucked is not None:
                        landing_row = tucked
                        is_t_spin = True

        # All validations passed — commit hold mutation atomically now
        used_hold = False
        if use_hold:
            self._apply_hold(state)
            used_hold = True

        if landing_row is None:
            state.topped_out = True
            state.pieces_placed += 1
            state.hold_used_this_turn = False
            return {
                "piece": piece,
                "rotation": rotation,
                "col": col,
                "row": None,
                "used_hold": used_hold,
                "lines_cleared": 0,
                "cleared_rows": [],
                "is_t_spin": False,
                "perfect_clear": False,
                "b2b_triggered": False,
                "combo": 0,
                "attack": 0,
                "garbage_cancelled": 0,
                "garbage_sent": 0,
                "garbage_received": 0,
                "score_gain": 0,
                "topped_out": True,
            }

        # Stamp piece onto board
        for dr, dc in piece_cells(piece, rotation):
            state.grid[landing_row + dr][col + dc] = piece

        new_grid, cleared_rows = clear_full_lines(state.grid)
        state.grid = new_grid
        lines_cleared = len(cleared_rows)
        perfect_clear = lines_cleared > 0 and is_board_empty(state.grid)

        prev_b2b = state.b2b
        is_difficult = (lines_cleared == 4) or (is_t_spin and lines_cleared >= 1)
        b2b_triggered = is_difficult and prev_b2b

        if lines_cleared > 0:
            state.combo += 1
            state.max_combo = max(state.max_combo, state.combo)
            if is_difficult:
                state.b2b = True
                state.b2b_streak += 1
            else:
                state.b2b = False
                state.b2b_streak = 0
        else:
            state.combo = 0

        if is_t_spin and lines_cleared > 0:
            state.t_spins += 1
        if lines_cleared == 4:
            state.tetrises += 1
        if perfect_clear:
            state.perfect_clears += 1

        attack = compute_garbage_attack(
            lines_cleared,
            t_spin=is_t_spin,
            b2b_active=prev_b2b,
            combo=state.combo,
            perfect_clear=perfect_clear,
        )
        score_gain = compute_lock_score(
            lines_cleared,
            drop_rows=landing_row,
            t_spin=is_t_spin,
            b2b_active=prev_b2b,
            combo=state.combo,
            perfect_clear=perfect_clear,
        )

        state.score += score_gain
        state.lines_cleared += lines_cleared
        state.pieces_placed += 1
        state.hold_used_this_turn = False

        garbage_cancelled = 0
        garbage_sent = 0
        garbage_received = 0
        topped_out = False

        if attack > 0:
            garbage_cancelled = min(attack, state.pending_garbage)
            state.pending_garbage -= garbage_cancelled
            state.garbage_cancelled += garbage_cancelled
            net_attack = attack - garbage_cancelled
            if net_attack > 0 and opponent is not None and self.mode == "duel":
                opponent.pending_garbage = min(
                    MAX_PENDING_GARBAGE, opponent.pending_garbage + net_attack
                )
                state.garbage_sent += net_attack
                garbage_sent = net_attack
        elif state.pending_garbage > 0:
            garbage_received, topped_out = self._rise_garbage(
                state, state.pending_garbage
            )

        # Hurry-up escalation in long duels so matches always reach decisive KO
        if (
            not topped_out
            and self.mode == "duel"
            and state.pieces_placed >= self.hurry_up_pieces
            and (state.pieces_placed - self.hurry_up_pieces) % 4 == 0
        ):
            state.pending_garbage = min(MAX_PENDING_GARBAGE, state.pending_garbage + 1)

        # Advance to next piece from 7-bag
        state.current_piece = state.bag.pop_next()

        return {
            "piece": piece,
            "rotation": rotation,
            "col": col,
            "row": landing_row,
            "used_hold": used_hold,
            "lines_cleared": lines_cleared,
            "cleared_rows": cleared_rows,
            "is_t_spin": is_t_spin,
            "perfect_clear": perfect_clear,
            "b2b_triggered": b2b_triggered,
            "combo": state.combo,
            "attack": attack,
            "garbage_cancelled": garbage_cancelled,
            "garbage_sent": garbage_sent,
            "garbage_received": garbage_received,
            "score_gain": score_gain,
            "topped_out": topped_out,
        }

    def _describe_lock(self, who: str, res: Mapping[str, Any]) -> str:
        piece = res["piece"]
        lines = int(res["lines_cleared"])
        is_t_spin = bool(res["is_t_spin"])
        b2b = bool(res["b2b_triggered"])
        pc = bool(res["perfect_clear"])
        combo = int(res["combo"])
        sent = int(res["garbage_sent"])
        cancelled = int(res["garbage_cancelled"])
        received = int(res["garbage_received"])

        tags: list[str] = []
        if b2b:
            tags.append("B2B")
        if is_t_spin and lines > 0:
            t_names = {1: "T-Spin Single", 2: "T-Spin Double", 3: "T-Spin Triple"}
            tags.append(t_names.get(lines, "T-Spin"))
        elif lines == 4:
            tags.append("TETRIS 四消")
        elif lines == 3:
            tags.append("三连消")
        elif lines == 2:
            tags.append("双消")
        elif lines == 1:
            tags.append("单消")
        if pc:
            tags.append("全清 PERFECT CLEAR!")
        if combo >= 2:
            tags.append(f"{combo} 连击")

        parts: list[str] = [f"{who} 落下 {piece} 块"]
        if tags:
            parts.append("触发 " + " · ".join(tags))
        if cancelled > 0:
            parts.append(f"抵消 {cancelled} 行垃圾")
        if sent > 0:
            parts.append(f"向对手发送 {sent} 行垃圾")
        if received > 0:
            parts.append(f"承受 {received} 行垃圾抬升")
        return "，".join(parts) + "。"

    def _check_post_human_state(self, lock_res: Mapping[str, Any]) -> None:
        if lock_res["topped_out"]:
            if self.mode == "solo":
                self._finalize(
                    "bot",
                    f"方块堆叠触顶！单人挑战结束，最终消除 {self.human.lines_cleared} 行，"
                    f"得分 {self.human.score}。",
                    fx_extra={"reason": "human_ko"},
                )
            else:
                self._finalize(
                    "bot",
                    f"你的棋盘触顶 KO！星穹对手赢得俄罗斯方块对决（你 {self.human.score} 分 vs "
                    f"对手 {self.bot.score} 分）。",
                    fx_extra={"reason": "human_ko"},
                )
            return

        if self.mode == "solo":
            if self.target_lines > 0 and self.human.lines_cleared >= self.target_lines:
                self._finalize(
                    "human",
                    f"恭喜达成 {self.target_lines} 行冲刺目标！共落块 {self.human.pieces_placed} 枚，"
                    f"得分 {self.human.score}。",
                    fx_extra={"reason": "sprint_clear"},
                )
                return
            self.status_text = self._describe_lock("你", lock_res)
            self.last_fx = {"type": "piece_lock", "actor": "human", **dict(lock_res)}
            self._emit("drop_piece", self.status_text, actor="human", **dict(lock_res))
            return

        # Duel mode: pass turn to bot
        self.turn = "bot"
        self.status_text = self._describe_lock("你", lock_res)
        self.last_fx = {"type": "piece_lock", "actor": "human", **dict(lock_res)}
        self._emit("drop_piece", self.status_text, actor="human", **dict(lock_res))

    def _validate_and_apply_grid(
        self, raw_grid: Any, checksum: Any
    ) -> list[list[str | None]]:
        if not isinstance(raw_grid, list) or len(raw_grid) != BOARD_HEIGHT:
            raise ValueError(f"同步棋盘必须是 {BOARD_HEIGHT}×{BOARD_WIDTH} 的二维列表")
        cleaned: list[list[str | None]] = []
        for row in raw_grid:
            if not isinstance(row, list) or len(row) != BOARD_WIDTH:
                raise ValueError(f"同步棋盘每行必须有 {BOARD_WIDTH} 列")
            out_row: list[str | None] = []
            for cell in row:
                if cell is None or cell == "" or cell == ".":
                    out_row.append(None)
                else:
                    tok = str(cell).strip().upper()
                    if tok not in VALID_CELL_TOKENS:
                        raise ValueError(f"同步棋盘包含非法方块标识：{cell}")
                    out_row.append(tok)
            cleaned.append(out_row)

        if checksum is not None:
            expected = board_checksum(cleaned)
            if str(checksum).strip().lower() != expected:
                raise ValueError("棋盘校验和不匹配（反作弊校验未通过）")
        return cleaned

    def _apply_sync_snapshot(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Anti-cheat-validated live 60fps canvas state sync (atomic on rejection)."""
        new_grid: list[list[str | None]] | None = None
        if "grid" in data:
            new_grid = self._validate_and_apply_grid(
                data.get("grid"), data.get("checksum")
            )
        elif "checksum" in data:
            expected = board_checksum(self.human.grid)
            if str(data["checksum"]).strip().lower() != expected:
                raise ValueError("棋盘校验和不匹配（反作弊校验未通过）")

        pieces_delta = 0
        if "pieces_delta" in data:
            raw_pd = data["pieces_delta"]
            if not is_strict_int(raw_pd) or raw_pd < 0 or raw_pd > 20:
                raise ValueError("pieces_delta 必须是 0 到 20 的整数")
            pieces_delta = int(raw_pd)
        elif "pieces_placed" in data:
            raw_pp = data["pieces_placed"]
            if not is_strict_int(raw_pp) or raw_pp < self.human.pieces_placed:
                raise ValueError("pieces_placed 不能倒退或为非法值")
            pieces_delta = int(raw_pp) - self.human.pieces_placed
            if pieces_delta > 20:
                raise ValueError("单次同步落块增量超出反作弊上限（最多 20）")

        lines_delta = 0
        if "lines_delta" in data:
            raw_ld = data["lines_delta"]
            if not is_strict_int(raw_ld) or raw_ld < 0 or raw_ld > 16:
                raise ValueError("lines_delta 必须是 0 到 16 的整数")
            lines_delta = int(raw_ld)
        elif "lines_cleared" in data:
            raw_lc = data["lines_cleared"]
            if not is_strict_int(raw_lc) or raw_lc < self.human.lines_cleared:
                raise ValueError("lines_cleared 不能倒退或为非法值")
            lines_delta = int(raw_lc) - self.human.lines_cleared
            if lines_delta > 16:
                raise ValueError("单次同步消行增量超出反作弊上限（最多 16）")

        # Anti-cheat score ceiling per sync window
        max_allowed_score_delta = (
            max(1, pieces_delta) * 400 + lines_delta * 2500 + 2500
        )
        score_delta = 0
        if "score_delta" in data:
            raw_sd = data["score_delta"]
            if not is_strict_int(raw_sd) or raw_sd < 0:
                raise ValueError("score_delta 必须是非负整数")
            if int(raw_sd) > max_allowed_score_delta:
                raise ValueError("分数增量超出合理物理上限（反作弊拦截）")
            score_delta = int(raw_sd)
        elif "score" in data:
            raw_sc = data["score"]
            if not is_strict_int(raw_sc) or raw_sc < self.human.score:
                raise ValueError("score 不能倒退或为非法值")
            score_delta = int(raw_sc) - self.human.score
            if score_delta > max_allowed_score_delta:
                raise ValueError("分数增量超出合理物理上限（反作弊拦截）")

        # Validate garbage sent bound
        sent_req = 0
        if "garbage_sent" in data:
            raw_gs = data["garbage_sent"]
            if not is_strict_int(raw_gs) or raw_gs < 0:
                raise ValueError("garbage_sent 必须是非负整数")
            max_garb = lines_delta * 2 + (4 if lines_delta >= 4 else 0)
            if int(raw_gs) > max(12, max_garb) or (lines_delta == 0 and int(raw_gs) > 0):
                raise ValueError("垃圾攻击行数与消行数不符（反作弊拦截）")
            sent_req = int(raw_gs)

        new_current_piece: str | None = None
        if "current_piece" in data and data["current_piece"] is not None:
            cp = str(data["current_piece"]).strip().upper()
            if cp not in PIECE_TYPES:
                raise ValueError(f"非法 current_piece：{cp}")
            new_current_piece = cp

        update_hold = "hold_piece" in data
        new_hold_piece: str | None = None
        if update_hold:
            hp = data["hold_piece"]
            if hp is not None and hp != "":
                hp_tok = str(hp).strip().upper()
                if hp_tok not in PIECE_TYPES:
                    raise ValueError(f"非法 hold_piece：{hp}")
                new_hold_piece = hp_tok

        # All validations passed — commit state atomically
        if new_grid is not None:
            self.human.grid = new_grid
        if new_current_piece is not None:
            self.human.current_piece = new_current_piece
        if update_hold:
            self.human.hold_piece = new_hold_piece

        if "combo" in data:
            self.human.combo = clamp_int(data.get("combo"), 0, 50, self.human.combo)
            self.human.max_combo = max(self.human.max_combo, self.human.combo)
        if "b2b" in data:
            self.human.b2b = bool(data["b2b"])

        self.human.pieces_placed += pieces_delta
        self.human.lines_cleared += lines_delta
        self.human.score += score_delta
        self.move_count += 1

        # Deliver pending garbage back to client and clear queue if acknowledged
        delivered_to_human = 0
        if bool(data.get("ack_pending_garbage", False)):
            delivered_to_human = self.human.pending_garbage
            self.human.garbage_received += delivered_to_human
            self.human.pending_garbage = 0

        cancelled = 0
        net_sent = 0
        if sent_req > 0:
            cancelled = min(sent_req, self.human.pending_garbage)
            self.human.pending_garbage -= cancelled
            self.human.garbage_cancelled += cancelled
            net_sent = sent_req - cancelled
            if net_sent > 0 and self.mode == "duel":
                self.bot.pending_garbage = min(
                    MAX_PENDING_GARBAGE, self.bot.pending_garbage + net_sent
                )
                self.human.garbage_sent += net_sent

        topped_out = bool(data.get("topped_out", False))
        if topped_out:
            self.human.topped_out = True
            if self.mode == "solo":
                self._finalize(
                    "bot",
                    f"实时对局触顶结束：共消除 {self.human.lines_cleared} 行，"
                    f"得分 {self.human.score}。",
                    fx_extra={"reason": "human_ko"},
                )
            else:
                self._finalize(
                    "bot",
                    f"你在实时对战中触顶 KO！星穹对手获胜（你 {self.human.score} 分 vs "
                    f"对手 {self.bot.score} 分）。",
                    fx_extra={"reason": "human_ko"},
                )
        elif (
            self.mode == "solo"
            and self.target_lines > 0
            and self.human.lines_cleared >= self.target_lines
        ):
            self._finalize(
                "human",
                f"实时冲刺完成 {self.target_lines} 行目标！得分 {self.human.score}。",
                fx_extra={"reason": "sprint_clear"},
            )
        else:
            if self.mode == "duel" and pieces_delta > 0:
                self.turn = "bot"
            self.status_text = (
                f"实时同步完成：当前 {self.human.score} 分 · 消 {self.human.lines_cleared} 行"
                + (f" · 发送 {net_sent} 行垃圾" if net_sent > 0 else "")
                + "。"
            )
            self.last_fx = {
                "type": "sync_snapshot",
                "actor": "human",
                "score_delta": score_delta,
                "lines_delta": lines_delta,
                "garbage_sent": net_sent,
                "garbage_cancelled": cancelled,
                "delivered_to_human": delivered_to_human,
            }
            self._emit("sync_snapshot", self.status_text, actor="human")

        return {
            "ok": True,
            "action": "sync_snapshot",
            "score": self.human.score,
            "lines_cleared": self.human.lines_cleared,
            "garbage_sent": net_sent,
            "garbage_cancelled": cancelled,
            "pending_garbage_for_human": self.human.pending_garbage,
            "checksum": board_checksum(self.human.grid),
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def _apply_finish_realtime(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Finalize a 60fps real-time match after strict anti-cheat checks (atomic on rejection)."""
        new_grid: list[list[str | None]] | None = None
        if "grid" in data:
            new_grid = self._validate_and_apply_grid(
                data.get("grid"), data.get("checksum")
            )
        elif "checksum" in data and str(data["checksum"]).strip().lower() != board_checksum(
            self.human.grid
        ):
            raise ValueError("终局棋盘校验和不匹配（反作弊校验未通过）")

        new_lines = self.human.lines_cleared
        if "lines_cleared" in data:
            lc = data["lines_cleared"]
            if not is_strict_int(lc) or lc < self.human.lines_cleared or lc > 2000:
                raise ValueError("终局消行数超出合法范围")
            if int(lc) - self.human.lines_cleared > 60:
                raise ValueError("终局消行增量超出反作弊上限")
            new_lines = int(lc)

        new_pieces = self.human.pieces_placed
        if "pieces_placed" in data:
            pp = data["pieces_placed"]
            if not is_strict_int(pp) or pp < self.human.pieces_placed or pp > 5000:
                raise ValueError("终局落块数超出合法范围")
            new_pieces = int(pp)

        new_score = self.human.score
        if "score" in data:
            sc = data["score"]
            max_total_score = (
                max(new_lines, 1) * 3000
                + max(new_pieces, 1) * 120
                + 10_000
            )
            if not is_strict_int(sc) or sc < self.human.score or sc > max_total_score:
                raise ValueError("终局分数超出反作弊合法上限")
            new_score = int(sc)

        reason = str(data.get("reason") or "").strip().lower()

        # Pre-validate termination reason preconditions before committing any state
        if (
            self.mode == "solo"
            and reason == "sprint_clear"
            and self.target_lines > 0
            and new_lines < self.target_lines
        ):
            raise ValueError("尚未达到冲刺消行目标，无法判定冲刺通关")
        if (
            self.mode == "duel"
            and reason == "bot_ko"
            and not self.bot.topped_out
            and self.human.garbage_sent == 0
            and new_lines == 0
        ):
            raise ValueError("对手尚未处于触顶或受压状态，无法直接声明对手 KO")

        # All validations passed — commit state atomically
        if new_grid is not None:
            self.human.grid = new_grid
        self.human.lines_cleared = new_lines
        self.human.pieces_placed = new_pieces
        self.human.score = new_score
        self.move_count += 1

        if self.mode == "solo":
            if reason == "sprint_clear" or (
                self.target_lines > 0 and self.human.lines_cleared >= self.target_lines
            ):
                self._finalize(
                    "human",
                    f"单人冲刺通关！消除 {self.human.lines_cleared} 行，得分 {self.human.score}。",
                    fx_extra={"reason": "sprint_clear"},
                )
            elif self.target_lines == 0 and self.human.score >= 5000 and reason != "forfeit":
                self._finalize(
                    "human",
                    f"单人马拉松佳绩达成！消除 {self.human.lines_cleared} 行，得分 {self.human.score}。",
                    fx_extra={"reason": reason or "marathon_finish"},
                )
            else:
                self.human.topped_out = reason == "human_ko"
                self._finalize(
                    "bot",
                    f"单人挑战结束（消除 {self.human.lines_cleared} 行，得分 {self.human.score}）。",
                    fx_extra={"reason": reason or "solo_finish"},
                )
        else:
            if reason == "bot_ko":
                self.bot.topped_out = True
                self._finalize(
                    "human",
                    f"你成功击溃星穹对手！最终得分 {self.human.score}（消 {self.human.lines_cleared} 行）。",
                    fx_extra={"reason": "bot_ko"},
                )
            elif reason in ("human_ko", "forfeit", "resign"):
                self.human.topped_out = reason == "human_ko"
                self._finalize(
                    "bot",
                    f"星穹对手赢得俄罗斯方块对战（你 {self.human.score} 分 vs 对手 {self.bot.score} 分）。",
                    fx_extra={"reason": reason},
                )
            else:
                self._resolve_duel_tiebreak("实时对局时间到！")

        return {
            "ok": True,
            "action": "finish_realtime",
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "seq": self.seq,
        }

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
                    "你选择认输，本局星穹俄罗斯方块结束。",
                    fx_extra={"reason": "forfeit", "actor": actor},
                )
            else:
                self._finalize(
                    "human",
                    "星穹对手认输，你赢得本局星穹俄罗斯方块对战！",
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
            raise ValueError("bot 请通过 bot_step() 执行落块")

        if action == "sync_snapshot":
            return self._apply_sync_snapshot(payload)

        if action == "finish_realtime":
            return self._apply_finish_realtime(payload)

        if self.turn != "human":
            raise ValueError("当前轮到星穹对手落块")

        if action == "hold":
            hold_res = self._apply_hold(self.human)
            self.status_text = (
                f"已暂存 {hold_res['previous_piece']} 块，当前切换为 {hold_res['current_piece']} 块。"
            )
            self.last_fx = {"type": "hold", "actor": "human", **hold_res}
            self._emit("hold", self.status_text, actor="human", **hold_res)
            return {
                "ok": True,
                "action": "hold",
                "actor": "human",
                **hold_res,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        if action == "drop_piece":
            if "col" not in payload or "rotation" not in payload:
                raise ValueError("drop_piece 必须提供 col 和 rotation")
            use_hold = bool(payload.get("use_hold", False))
            t_spin_req = bool(payload.get("t_spin", False))
            explicit_row = payload.get("row")
            lock_res = self._execute_piece_lock(
                self.human,
                self.bot if self.mode == "duel" else None,
                col=payload["col"],  # type: ignore[arg-type]
                rotation=payload["rotation"],  # type: ignore[arg-type]
                use_hold=use_hold,
                t_spin_requested=t_spin_req,
                explicit_row=explicit_row,  # type: ignore[arg-type]
            )
            self.move_count += 1
            self._check_post_human_state(lock_res)
            return {
                "ok": True,
                "action": "drop_piece",
                "actor": "human",
                **lock_res,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        raise ValueError(f"不支持的俄罗斯方块操作：{action}")

    def _enumerate_bot_candidates(
        self, level: Difficulty
    ) -> list[tuple[float, bool, int, int, int | None, bool]]:
        """Evaluate legal bot placements using Pierre-Dellacherie heuristic."""
        options: list[tuple[bool, str]] = [(False, self.bot.current_piece)]
        consider_hold = (
            not self.bot.hold_used_this_turn
            and (level == "hard" or (level == "normal" and self._ai_rng.random() < 0.5))
        )
        if consider_hold:
            alt_piece = (
                self.bot.hold_piece
                if self.bot.hold_piece is not None
                else self.bot.bag.peek(1)[0]
            )
            if alt_piece != self.bot.current_piece:
                options.append((True, alt_piece))

        attack_weight = 2.6 if level == "hard" else (1.2 if level == "normal" else 0.0)
        scored: list[tuple[float, bool, int, int, int | None, bool]] = []

        for use_hold, piece in options:
            for rot in UNIQUE_ROTATIONS[piece]:
                _height, width = piece_bounds(piece, rot)
                for col in range(BOARD_WIDTH - width + 1):
                    r = hard_drop_row(self.bot.grid, piece, rot, col)
                    placements: list[tuple[int | None, bool]] = [(r, False)]
                    # On hard difficulty, also detect genuine tucked T-Spin cavities
                    if level == "hard" and piece == "T":
                        tuck_r = find_tucked_t_spin_row(
                            self.bot.grid, rot, col, 0 if r is None else r
                        )
                        if tuck_r is not None:
                            placements.append((tuck_r, True))

                    for target_r, want_tspin in placements:
                        if target_r is None:
                            scored.append((-1e9, use_hold, rot, col, None, False))
                            continue

                        sim_grid = clone_grid(self.bot.grid)
                        placed_rows: set[int] = set()
                        for dr, dc in piece_cells(piece, rot):
                            sim_grid[target_r + dr][col + dc] = piece
                            placed_rows.add(target_r + dr)

                        after_grid, cleared_rows = clear_full_lines(sim_grid)
                        lines_cleared = len(cleared_rows)
                        cleared_set = set(cleared_rows)
                        piece_cells_in_cleared = sum(
                            1
                            for dr, _ in piece_cells(piece, rot)
                            if (target_r + dr) in cleared_set
                        )
                        eroded = lines_cleared * piece_cells_in_cleared
                        is_tspin = (
                            want_tspin
                            and piece == "T"
                            and count_t_spin_corners(self.bot.grid, rot, target_r, col) >= 3
                        )
                        pc = lines_cleared > 0 and is_board_empty(after_grid)
                        next_combo = self.bot.combo + 1 if lines_cleared > 0 else 0
                        atk = compute_garbage_attack(
                            lines_cleared,
                            t_spin=is_tspin,
                            b2b_active=self.bot.b2b,
                            combo=next_combo,
                            perfect_clear=pc,
                        )
                        min_r = min(placed_rows)
                        max_r = max(placed_rows)
                        landing_h = BOARD_HEIGHT - (min_r + max_r) / 2.0

                        val = evaluate_dellacherie(
                            after_grid,
                            landing_height=landing_h,
                            eroded_piece_cells=eroded,
                            attack=atk,
                            attack_weight=attack_weight,
                        )
                        # Small nudge for using hold only when clearly helpful
                        if use_hold:
                            val -= 0.8
                        scored.append(
                            (
                                val,
                                use_hold,
                                rot,
                                col,
                                target_r if is_tspin else None,
                                is_tspin,
                            )
                        )

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        level: Difficulty = (
            self.difficulty
            if difficulty is None
            else normalize_difficulty(difficulty, default=self.difficulty)
        )

        candidates = self._enumerate_bot_candidates(level)
        if not candidates:
            # Should never happen, fallback to center drop
            chosen = (0.0, False, 0, 0, None, False)
        elif level == "hard":
            chosen = candidates[0]
        elif level == "normal":
            safe = [c for c in candidates if c[0] > -1e8] or candidates
            top = safe[: min(3, len(safe))]
            weights = [70, 22, 8][: len(top)]
            chosen = self._ai_rng.choices(top, weights=weights, k=1)[0]
        else:
            safe = [c for c in candidates if c[0] > -1e8] or candidates
            top = safe[: min(6, len(safe))]
            weights = [len(top) - i for i in range(len(top))]
            chosen = self._ai_rng.choices(top, weights=weights, k=1)[0]

        _, use_hold, rot, col, explicit_row, is_tspin = chosen
        lock_res = self._execute_piece_lock(
            self.bot,
            self.human,
            col=col,
            rotation=rot,
            use_hold=use_hold,
            t_spin_requested=is_tspin,
            explicit_row=explicit_row,
        )
        self.move_count += 1

        if lock_res["topped_out"]:
            self._finalize(
                "human",
                f"星穹对手触顶 KO！你赢得星穹俄罗斯方块对战（你 {self.human.score} 分 vs "
                f"对手 {self.bot.score} 分）！",
                fx_extra={"reason": "bot_ko"},
            )
        elif (
            self.human.pieces_placed >= self.max_duel_pieces
            and self.bot.pieces_placed >= self.max_duel_pieces
        ):
            self._resolve_duel_tiebreak(f"双方已完成 {self.max_duel_pieces} 块极限拉锯！")
        else:
            self.turn = "human"
            self.status_text = self._describe_lock("星穹对手", lock_res) + " 轮到你落块。"
            self.last_fx = {"type": "piece_lock", "actor": "bot", **dict(lock_res)}
            self._emit("bot_drop", self.status_text, actor="bot", **dict(lock_res))

        return {
            "ok": True,
            "action": "drop_piece",
            "actor": "bot",
            **lock_res,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id
        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "solo_mode": self.solo_mode,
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
            "board_width": BOARD_WIDTH,
            "board_height": BOARD_HEIGHT,
            "target_lines": self.target_lines,
            "hurry_up_pieces": self.hurry_up_pieces,
            "max_duel_pieces": self.max_duel_pieces,
            "human": self.human.to_dict(),
            "bot": self.bot.to_dict() if self.mode == "duel" else None,
            "piece_colors": {k: dict(v) for k, v in PIECE_COLORS.items()},
            "piece_shapes": {
                k: [[list(cell) for cell in rot] for rot in rots]
                for k, rots in PIECE_SHAPES.items()
            },
            "garbage_table": {
                "normal": dict(NORMAL_ATTACK_TABLE),
                "t_spin": dict(TSPIN_ATTACK_TABLE),
                "b2b_bonus": 1,
                "perfect_clear_bonus": 6,
            },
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
            "human_lines": self.human.lines_cleared,
            "human_pieces": self.human.pieces_placed,
            "human_garbage_sent": self.human.garbage_sent,
            "human_t_spins": self.human.t_spins,
            "human_tetrises": self.human.tetrises,
            "human_max_combo": self.human.max_combo,
            "bot_score": self.bot.score if self.mode == "duel" else None,
            "bot_lines": self.bot.lines_cleared if self.mode == "duel" else None,
            "bot_garbage_sent": self.bot.garbage_sent if self.mode == "duel" else None,
        }


__all__ = [
    "BOARD_HEIGHT",
    "BOARD_WIDTH",
    "GARBAGE_CELL",
    "NORMAL_ATTACK_TABLE",
    "PIECE_COLORS",
    "PIECE_SHAPES",
    "PIECE_TYPES",
    "TSPIN_ATTACK_TABLE",
    "SevenBag",
    "TetrisVsGame",
    "board_checksum",
    "can_place",
    "clear_full_lines",
    "combo_garbage_bonus",
    "compute_garbage_attack",
    "compute_lock_score",
    "count_t_spin_corners",
    "empty_grid",
    "evaluate_dellacherie",
    "hard_drop_row",
]
