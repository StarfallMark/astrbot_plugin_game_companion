from __future__ import annotations

import math
import random
import secrets
import time
from dataclasses import dataclass, field
from typing import Any

from .gomoku import Difficulty

ROWS = 6
COLS = 7
EMPTY = 0
RED = 1
YELLOW = 2

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
CENTER_ORDER: tuple[int, ...] = (3, 2, 4, 1, 5, 0, 6)
DIRECTIONS: tuple[tuple[int, int], ...] = ((0, 1), (1, 0), (1, 1), (1, -1))

# Bitboard layout: column c uses bits [c*7 .. c*7+5] from bottom (row=5) to top (row=0),
# with bit c*7+6 always 0 as a sentinel to prevent cross-column shift wraparound.
_COL_STRIDE = ROWS + 1
_COL_BOTTOM: tuple[int, ...] = tuple(1 << (c * _COL_STRIDE) for c in range(COLS))
_COL_TOP: tuple[int, ...] = tuple(1 << (c * _COL_STRIDE + ROWS - 1) for c in range(COLS))
_COL_MASK: tuple[int, ...] = tuple(
    ((1 << ROWS) - 1) << (c * _COL_STRIDE) for c in range(COLS)
)
_FULL_BOARD_MASK: int = sum(_COL_MASK)
_NEAR_CENTER_MASK: int = _COL_MASK[2] | _COL_MASK[4]
_WIN_BASE = 100_000
_TT_EXACT = 0
_TT_LOWER = 1
_TT_UPPER = 2
_MAX_TT_ENTRIES = 32_768


def _bit_for(row: int, col: int) -> int:
    # row 5 is bottom (bit 0 in column), row 0 is top (bit 5 in column).
    return 1 << (col * _COL_STRIDE + (ROWS - 1 - row))


def _build_window_masks() -> tuple[int, ...]:
    masks: list[int] = []
    # Horizontal
    for r in range(ROWS):
        for c in range(COLS - 3):
            masks.append(
                _bit_for(r, c)
                | _bit_for(r, c + 1)
                | _bit_for(r, c + 2)
                | _bit_for(r, c + 3)
            )
    # Vertical
    for r in range(ROWS - 3):
        for c in range(COLS):
            masks.append(
                _bit_for(r, c)
                | _bit_for(r + 1, c)
                | _bit_for(r + 2, c)
                | _bit_for(r + 3, c)
            )
    # Diagonal down-right
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            masks.append(
                _bit_for(r, c)
                | _bit_for(r + 1, c + 1)
                | _bit_for(r + 2, c + 2)
                | _bit_for(r + 3, c + 3)
            )
    # Diagonal up-right
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            masks.append(
                _bit_for(r, c)
                | _bit_for(r - 1, c + 1)
                | _bit_for(r - 2, c + 2)
                | _bit_for(r - 3, c + 3)
            )
    return tuple(masks)


_WINDOW_MASKS: tuple[int, ...] = _build_window_masks()


def _has_four(bitboard: int) -> bool:
    for shift in (1, 7, 6, 8):
        pair = bitboard & (bitboard >> shift)
        if pair & (pair >> (2 * shift)):
            return True
    return False


def _evaluate_bitboard(pos: int, mask: int) -> int:
    opp = mask ^ pos
    score = (
        7 * ((pos & _COL_MASK[3]).bit_count() - (opp & _COL_MASK[3]).bit_count())
        + 3
        * (
            (pos & _NEAR_CENTER_MASK).bit_count()
            - (opp & _NEAR_CENTER_MASK).bit_count()
        )
    )

    for window in _WINDOW_MASKS:
        my_bits = pos & window
        if my_bits:
            if opp & window:
                continue
            cnt = my_bits.bit_count()
            if cnt == 3:
                score += 48
            elif cnt == 2:
                score += 9
            else:
                score += 1
        else:
            opp_bits = opp & window
            if opp_bits:
                cnt = opp_bits.bit_count()
                if cnt == 3:
                    score -= 56
                elif cnt == 2:
                    score -= 10
                else:
                    score -= 1
    return score


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(slots=True)
class Connect4Game:
    """Authoritative 6x7 Connect 4 (四子棋) engine with fast bitboard Negamax AI."""

    human_color: int = RED
    difficulty: Difficulty = "normal"
    board: list[list[int]] = field(
        default_factory=lambda: [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
    )
    turn: int = RED
    winner: int = EMPTY
    draw: bool = False
    win_line: list[list[int]] = field(default_factory=list)
    history: list[tuple[int, int, int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.human_color not in {RED, YELLOW}:
            raise ValueError("棋子颜色必须是 RED(1) 或 YELLOW(2)")
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if len(self.board) != ROWS or any(len(row) != COLS for row in self.board):
            raise ValueError("四子棋棋盘必须是 6×7")

    @property
    def bot_color(self) -> int:
        return YELLOW if self.human_color == RED else RED

    @property
    def finished(self) -> bool:
        return self.winner != EMPTY or self.draw

    def legal_columns(self) -> list[int]:
        """Return all columns with at least one empty slot."""
        if self.finished:
            return []
        return [col for col in range(COLS) if self.board[0][col] == EMPTY]

    def drop_disc(self, column: int, color: int) -> tuple[int, int]:
        """Drop one disc into ``column`` and return its landing ``(row, column)``."""
        if self.finished:
            raise ValueError("对局已经结束")
        if color not in {RED, YELLOW} or color != self.turn:
            raise ValueError("现在还没有轮到这一方落子")
        if not _is_strict_int(column) or not (0 <= column < COLS):
            raise ValueError("落子列超出 0 到 6 范围")

        landing_row = -1
        for row in range(ROWS - 1, -1, -1):
            if self.board[row][column] == EMPTY:
                landing_row = row
                break
        if landing_row < 0:
            raise ValueError("这一列已经放满了")

        self.board[landing_row][column] = color
        self.history.append((landing_row, column, color))

        line = self._find_win_line(landing_row, column, color)
        if line:
            self.winner = color
            self.win_line = line
            return landing_row, column

        if len(self.history) == ROWS * COLS or all(
            self.board[0][col] != EMPTY for col in range(COLS)
        ):
            self.draw = True
            return landing_row, column

        self.turn = YELLOW if color == RED else RED
        return landing_row, column

    def undo_round(self) -> int:
        """Undo the latest human drop and any following Bot reply."""
        human_index = next(
            (
                index
                for index in range(len(self.history) - 1, -1, -1)
                if self.history[index][2] == self.human_color
            ),
            -1,
        )
        if human_index < 0:
            raise ValueError("还没有可以悔掉的玩家落子")
        removed = self.history[human_index:]
        for row, column, _color in removed:
            self.board[row][column] = EMPTY
        del self.history[human_index:]
        self.winner = EMPTY
        self.draw = False
        self.win_line = []
        self.turn = self.human_color
        return len(removed)

    def undo(self) -> int:
        """Alias for ``undo_round()``."""
        return self.undo_round()

    def choose_bot_move(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
        time_limit: float = 0.25,
    ) -> int:
        """Choose a legal column for the Bot using bitboard Negamax + Alpha-Beta."""
        if self.finished or self.turn != self.bot_color:
            raise ValueError("现在不是 Bot 的回合")
        legal = [col for col in CENTER_ORDER if self.board[0][col] == EMPTY]
        if not legal:
            raise ValueError("棋盘上没有可落子列")

        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        pos, mask = self._to_bitboards(self.bot_color)
        opp_pos = mask ^ pos

        # Immediate win / immediate block checks
        win_col = self._immediate_winning_col(pos, mask, legal)
        block_col = self._immediate_winning_col(opp_pos, mask, legal)

        if level == "easy":
            if win_col is not None and rng.random() < 0.72:
                return win_col
            if block_col is not None and rng.random() < 0.55:
                return block_col
            scored = self._score_root_moves(pos, mask, legal, depth=2, deadline=math.inf)
            scored.sort(key=lambda item: item[0], reverse=True)
            pool = [col for _val, col in scored[: min(3, len(scored))]]
            return rng.choice(pool)

        if win_col is not None:
            return win_col
        if block_col is not None:
            return block_col

        if level == "normal":
            scored = self._score_root_moves(pos, mask, legal, depth=4, deadline=math.inf)
            best_score = max(score for score, _col in scored)
            # Pick among moves very close to optimal so matches feel lively.
            near_best = [col for score, col in scored if score >= best_score - 6]
            return rng.choice(near_best)

        # Hard: fast depth-6 Negamax (iterative deepening with shared TT & alpha pruning)
        deadline = time.monotonic() + max(0.03, min(float(time_limit), 1.0))
        tt: dict[tuple[int, int], tuple[int, int, int]] = {}
        ordered = list(legal)
        best_col = ordered[0]
        target_depth = 7 if len(ordered) <= 4 else 6
        depths = list(range(2, target_depth + 1, 2))
        if depths[-1] != target_depth:
            depths.append(target_depth)
        for depth in depths:
            try:
                scored = self._score_root_moves(
                    pos,
                    mask,
                    ordered,
                    depth=depth,
                    deadline=deadline,
                    tt=tt,
                    prune_margin=0,
                )
            except TimeoutError:
                break
            scored.sort(key=lambda item: item[0], reverse=True)
            best_score, best_col = scored[0]
            ordered = [col for _val, col in scored]
            if best_score >= _WIN_BASE:
                break
        return best_col

    def tactical_state(self, color: int | None) -> str:
        """Return compact tactical commentary hint: ``win``, ``fork``, ``threat``, or ``""``."""
        if color not in {RED, YELLOW}:
            return ""
        if self.winner == color:
            return "win"
        if self.finished:
            return ""
        pos, mask = self._to_bitboards(color)
        threats = 0
        for col in range(COLS):
            if mask & _COL_TOP[col]:
                continue
            move_bit = (mask + _COL_BOTTOM[col]) & _COL_MASK[col]
            if _has_four(pos | move_bit):
                threats += 1
        if threats >= 2:
            return "fork"
        if threats == 1:
            return "threat"
        return ""

    def snapshot(self) -> dict[str, Any]:
        """Return browser-safe Connect 4 state including Endgame Replay Scrubber history."""
        return {
            "kind": "connect4",
            "rows": ROWS,
            "cols": COLS,
            "board": [row[:] for row in self.board],
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "human_color": self.human_color,
            "bot_color": self.bot_color,
            "difficulty": self.difficulty,
            "move_count": len(self.history),
            "last_move": list(self.history[-1][:2]) if self.history else None,
            "legal_columns": self.legal_columns(),
            "win_line": [list(point) for point in self.win_line],
            "replay_supported": True,
            "move_history": self._build_move_history() if self.finished else [],
        }

    def public_snapshot(self) -> dict[str, Any]:
        """Alias for ``snapshot()``."""
        return self.snapshot()

    def _build_move_history(self) -> list[dict[str, Any]]:
        steps: list[dict[str, Any]] = []
        for idx, (row, col, color) in enumerate(self.history, start=1):
            side_label = "红方" if color == RED else "黄方"
            steps.append(
                {
                    "step": idx,
                    "row": row,
                    "col": col,
                    "color": color,
                    "actor": "human" if color == self.human_color else "bot",
                    "label": f"{side_label} 第{col + 1}列",
                }
            )
        return steps

    def _find_win_line(self, row: int, col: int, color: int) -> list[list[int]]:
        for dr, dc in DIRECTIONS:
            run: list[tuple[int, int]] = [(row, col)]
            for direction in (-1, 1):
                step = 1
                while True:
                    nr = row + direction * step * dr
                    nc = col + direction * step * dc
                    if (
                        0 <= nr < ROWS
                        and 0 <= nc < COLS
                        and self.board[nr][nc] == color
                    ):
                        run.append((nr, nc))
                        step += 1
                    else:
                        break
            if len(run) >= 4:
                run.sort()
                # Return exact 4 contiguous coordinates that include the winning disc.
                target_idx = run.index((row, col))
                start = max(0, min(target_idx, len(run) - 4))
                return [[r, c] for r, c in run[start : start + 4]]
        return []

    def _to_bitboards(self, side: int) -> tuple[int, int]:
        pos = 0
        mask = 0
        for r in range(ROWS):
            for c in range(COLS):
                cell = self.board[r][c]
                if cell != EMPTY:
                    bit = _bit_for(r, c)
                    mask |= bit
                    if cell == side:
                        pos |= bit
        return pos, mask

    @staticmethod
    def _immediate_winning_col(pos: int, mask: int, legal: list[int]) -> int | None:
        for col in legal:
            move_bit = (mask + _COL_BOTTOM[col]) & _COL_MASK[col]
            if _has_four(pos | move_bit):
                return col
        return None

    def _score_root_moves(
        self,
        pos: int,
        mask: int,
        legal: list[int],
        *,
        depth: int,
        deadline: float,
        tt: dict[tuple[int, int], tuple[int, int, int]] | None = None,
        prune_margin: int | None = None,
    ) -> list[tuple[int, int]]:
        table = {} if tt is None else tt
        nodes = [0]
        scored: list[tuple[int, int]] = []
        best_so_far = -_WIN_BASE * 2
        for col in legal:
            move_bit = (mask + _COL_BOTTOM[col]) & _COL_MASK[col]
            new_pos = pos | move_bit
            new_mask = mask | move_bit
            if _has_four(new_pos):
                val = _WIN_BASE + depth
                scored.append((val, col))
                if val > best_so_far:
                    best_so_far = val
                continue
            if new_mask == _FULL_BOARD_MASK:
                val = 0
                scored.append((val, col))
                if val > best_so_far:
                    best_so_far = val
                continue
            alpha = (
                max(-_WIN_BASE * 2, best_so_far - prune_margin)
                if prune_margin is not None and best_so_far > -_WIN_BASE * 2
                else -_WIN_BASE * 2
            )
            val = -self._negamax(
                new_mask ^ new_pos,
                new_mask,
                depth - 1,
                -_WIN_BASE * 2,
                -alpha,
                table,
                deadline,
                nodes,
            )
            scored.append((val, col))
            if val > best_so_far:
                best_so_far = val
        return scored

    def _negamax(
        self,
        pos: int,
        mask: int,
        depth: int,
        alpha: int,
        beta: int,
        tt: dict[tuple[int, int], tuple[int, int, int]],
        deadline: float,
        nodes: list[int],
    ) -> int:
        nodes[0] += 1
        if (nodes[0] & 255) == 0 and deadline != math.inf and time.monotonic() >= deadline:
            raise TimeoutError

        if mask == _FULL_BOARD_MASK:
            return 0

        # Check if current side has an immediate winning drop (1-ply lookahead cut)
        for col in CENTER_ORDER:
            if not (mask & _COL_TOP[col]):
                move_bit = (mask + _COL_BOTTOM[col]) & _COL_MASK[col]
                if _has_four(pos | move_bit):
                    return _WIN_BASE + depth

        if depth <= 0:
            return _evaluate_bitboard(pos, mask)

        orig_alpha = alpha
        key = (pos, mask)
        cached = tt.get(key)
        if cached is not None:
            c_depth, c_flag, c_val = cached
            if c_depth >= depth:
                if c_flag == _TT_EXACT:
                    return c_val
                if c_flag == _TT_LOWER:
                    alpha = max(alpha, c_val)
                elif c_flag == _TT_UPPER:
                    beta = min(beta, c_val)
                if alpha >= beta:
                    return c_val

        best = -_WIN_BASE * 2
        for col in CENTER_ORDER:
            if mask & _COL_TOP[col]:
                continue
            move_bit = (mask + _COL_BOTTOM[col]) & _COL_MASK[col]
            new_mask = mask | move_bit
            new_opp = new_mask ^ (pos | move_bit)
            val = -self._negamax(
                new_opp,
                new_mask,
                depth - 1,
                -beta,
                -alpha,
                tt,
                deadline,
                nodes,
            )
            if val > best:
                best = val
            if best > alpha:
                alpha = best
            if alpha >= beta:
                break

        if len(tt) < _MAX_TT_ENTRIES:
            if best <= orig_alpha:
                flag = _TT_UPPER
            elif best >= beta:
                flag = _TT_LOWER
            else:
                flag = _TT_EXACT
            tt[key] = (depth, flag, best)
        return best
