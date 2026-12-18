from __future__ import annotations

import random
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

Difficulty = Literal["easy", "normal", "hard"]
NonogramMode = Literal["duel", "coop", "solo"]

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
VALID_MODES: frozenset[str] = frozenset({"duel", "coop", "solo"})

SIZE_BY_DIFFICULTY: dict[str, int] = {
    "easy": 5,
    "normal": 8,
    "hard": 10,
}

MAX_HINTS = 3
MAX_EVENTS = 60

CELL_EMPTY = 0
CELL_FILLED = 1
CELL_MARKED = 2


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def compute_line_clues(line: Sequence[int]) -> list[int]:
    """Compute canonical Nonogram run-length clues from a 0/1 (or 0/1/2) line.

    Only cells with value ``1`` count as filled. Returns ``[0]`` if a line has
    no filled cells.
    """
    runs: list[int] = []
    cur = 0
    for cell in line:
        if cell == CELL_FILLED:
            cur += 1
        elif cur > 0:
            runs.append(cur)
            cur = 0
    if cur > 0:
        runs.append(cur)
    return runs if runs else [0]


def compute_grid_clues(grid: Sequence[Sequence[int]]) -> tuple[list[list[int]], list[list[int]]]:
    """Return ``(row_clues, col_clues)`` for a rectangular 2D grid."""
    rows = len(grid)
    cols = len(grid[0]) if rows > 0 else 0
    row_clues = [compute_line_clues(grid[r]) for r in range(rows)]
    col_clues = [compute_line_clues([grid[r][c] for r in range(rows)]) for c in range(cols)]
    return row_clues, col_clues


def evaluate_line_satisfaction(
    board: Sequence[Sequence[int]],
    row_clues: Sequence[Sequence[int]],
    col_clues: Sequence[Sequence[int]],
) -> tuple[list[bool], list[bool]]:
    """Return ``(row_satisfied, col_satisfied)`` booleans for a player board."""
    rows = len(row_clues)
    cols = len(col_clues)
    row_sat = [compute_line_clues(board[r]) == list(row_clues[r]) for r in range(rows)]
    col_sat = [
        compute_line_clues([board[r][c] for r in range(rows)]) == list(col_clues[c])
        for c in range(cols)
    ]
    return row_sat, col_sat


def deduce_line_forced_cells(
    clues: Sequence[int],
    known: Sequence[int],
) -> tuple[list[int], list[int]]:
    """Exact logical line-overlap solver for one Nonogram row or column.

    ``known[i]`` is ``0`` (unknown), ``1`` (must be filled), or ``2`` (must be empty).
    Returns ``(forced_filled_indices, forced_empty_indices)`` among currently
    unknown positions (``known[i] == 0``).
    """
    length = len(known)
    runs = [x for x in clues if x > 0]
    if not runs:
        return [], [i for i in range(length) if known[i] == CELL_EMPTY]

    # Precompute suffix minimum lengths needed for remaining runs
    num_runs = len(runs)
    min_tail = [0] * (num_runs + 1)
    for k in range(num_runs - 1, -1, -1):
        min_tail[k] = runs[k] + (1 + min_tail[k + 1] if k + 1 < num_runs else 0)

    valid_count = 0
    filled_counts = [0] * length

    def _dfs(run_idx: int, pos: int, current: list[int]) -> None:
        nonlocal valid_count
        if run_idx == num_runs:
            # Remaining cells must not be forced filled
            for j in range(pos, length):
                if known[j] == CELL_FILLED:
                    return
            valid_count += 1
            for j in range(length):
                if current[j] == 1:
                    filled_counts[j] += 1
            return

        rlen = runs[run_idx]
        max_start = length - min_tail[run_idx]
        for start in range(pos, max_start + 1):
            # Any skipped cell before `start` cannot be known filled
            if start > pos and known[start - 1] == CELL_FILLED:
                break
            end = start + rlen
            # Block cannot cover any known empty/marked cell
            blocked = False
            for j in range(start, end):
                if known[j] == CELL_MARKED:
                    blocked = True
                    break
            if blocked:
                continue
            # Trailing separator (if not at end of line) cannot be known filled
            if end < length and known[end] == CELL_FILLED:
                continue
            for j in range(start, end):
                current[j] = 1
            next_pos = end + 1 if run_idx + 1 < num_runs else end
            _dfs(run_idx + 1, next_pos, current)
            for j in range(start, end):
                current[j] = 0

    _dfs(0, 0, [0] * length)
    if valid_count == 0:
        return [], []

    forced_filled: list[int] = []
    forced_empty: list[int] = []
    for i in range(length):
        if known[i] != CELL_EMPTY:
            continue
        if filled_counts[i] == valid_count:
            forced_filled.append(i)
        elif filled_counts[i] == 0:
            forced_empty.append(i)
    return forced_filled, forced_empty


@dataclass(frozen=True, slots=True)
class NonogramPuzzle:
    """Immutable definition of one curated Starlight pixel-art Nonogram puzzle."""

    puzzle_id: str
    title: str
    category: str
    difficulty: Difficulty
    size: int
    grid: tuple[tuple[int, ...], ...]
    row_clues: tuple[tuple[int, ...], ...]
    col_clues: tuple[tuple[int, ...], ...]
    total_filled: int


def _compile_puzzle(
    puzzle_id: str,
    title: str,
    category: str,
    difficulty: Difficulty,
    pattern: Sequence[str],
) -> NonogramPuzzle:
    expected_size = SIZE_BY_DIFFICULTY[difficulty]
    if len(pattern) != expected_size:
        raise ValueError(f"Puzzle {puzzle_id}: expected {expected_size} rows, got {len(pattern)}")
    rows_grid: list[tuple[int, ...]] = []
    for r_idx, row_str in enumerate(pattern):
        if len(row_str) != expected_size:
            raise ValueError(
                f"Puzzle {puzzle_id} row {r_idx}: expected {expected_size} cols, got {len(row_str)}"
            )
        vals = tuple(1 if ch == "#" else 0 for ch in row_str)
        rows_grid.append(vals)

    grid = tuple(rows_grid)
    row_clues_list, col_clues_list = compute_grid_clues(grid)
    if any(c == [0] for c in row_clues_list) or any(c == [0] for c in col_clues_list):
        raise ValueError(f"Puzzle {puzzle_id} has an empty row or column")
    total_filled = sum(sum(r) for r in grid)
    return NonogramPuzzle(
        puzzle_id=puzzle_id,
        title=title,
        category=category,
        difficulty=difficulty,
        size=expected_size,
        grid=grid,
        row_clues=tuple(tuple(c) for c in row_clues_list),
        col_clues=tuple(tuple(c) for c in col_clues_list),
        total_filled=total_filled,
    )


# ======================================================================
# 27 Curated Pixel-Art Constellation & Motif Puzzles (9×5×5, 9×8×8, 9×10×10)
# ======================================================================

NONOGRAM_PUZZLES: tuple[NonogramPuzzle, ...] = (
    # --- 5×5 Easy (9 puzzles) ---
    _compile_puzzle(
        "heart_5", "心形星云", "星象", "easy",
        (
            ".#.#.",
            "#####",
            "#####",
            ".###.",
            "..#..",
        ),
    ),
    _compile_puzzle(
        "star_5", "十字星芒", "星象", "easy",
        (
            "..#..",
            ".#.#.",
            "#####",
            ".#.#.",
            "..#..",
        ),
    ),
    _compile_puzzle(
        "moon_5", "弯月浮光", "星象", "easy",
        (
            "..###",
            ".##..",
            "##...",
            ".##..",
            "..###",
        ),
    ),
    _compile_puzzle(
        "crown_5", "星辰王冠", "器物", "easy",
        (
            "#.#.#",
            "#.#.#",
            "#####",
            "#.#.#",
            "#####",
        ),
    ),
    _compile_puzzle(
        "hourglass_5", "时光沙漏", "器物", "easy",
        (
            "#####",
            ".###.",
            "..#..",
            ".###.",
            "#####",
        ),
    ),
    _compile_puzzle(
        "diamond_5", "星穹钻石", "宝石", "easy",
        (
            ".###.",
            "#.#.#",
            "#####",
            ".###.",
            "..#..",
        ),
    ),
    _compile_puzzle(
        "cat_5", "星空小猫", "萌宠", "easy",
        (
            "#...#",
            "#####",
            "#.#.#",
            "#####",
            ".###.",
        ),
    ),
    _compile_puzzle(
        "house_5", "观测小屋", "建筑", "easy",
        (
            "..#..",
            ".###.",
            "#####",
            "#.#.#",
            "#.#.#",
        ),
    ),
    _compile_puzzle(
        "rocket_5", "迷你火箭", "航天", "easy",
        (
            "..#..",
            ".###.",
            "#####",
            ".#.#.",
            "#...#",
        ),
    ),

    # --- 8×8 Normal (9 puzzles) ---
    _compile_puzzle(
        "heart_8", "双心星轨", "星象", "normal",
        (
            ".##..##.",
            "########",
            "########",
            "########",
            ".######.",
            ".######.",
            "..####..",
            "...##...",
        ),
    ),
    _compile_puzzle(
        "rocket_8", "逐星火箭", "航天", "normal",
        (
            "...##...",
            "..####..",
            "..####..",
            ".######.",
            ".##..##.",
            ".######.",
            "##.##.##",
            "#..##..#",
        ),
    ),
    _compile_puzzle(
        "sailboat_8", "星海帆船", "航海", "normal",
        (
            "....#...",
            "...##...",
            "..###...",
            ".####...",
            "#####...",
            "....#...",
            "########",
            ".######.",
        ),
    ),
    _compile_puzzle(
        "paw_8", "猫咪爪印", "萌宠", "normal",
        (
            ".##..##.",
            ".##..##.",
            "#..##..#",
            "#.####.#",
            ".######.",
            ".######.",
            ".######.",
            "..####..",
        ),
    ),
    _compile_puzzle(
        "butterfly_8", "琉璃蝴蝶", "自然", "normal",
        (
            "##....##",
            "###..###",
            "########",
            "########",
            ".######.",
            "###..###",
            "###..###",
            ".#....#.",
        ),
    ),
    _compile_puzzle(
        "key_8", "密室星钥", "器物", "normal",
        (
            ".######.",
            "##....##",
            "##....##",
            ".######.",
            "...##...",
            "...#####",
            "...##...",
            "...#####",
        ),
    ),
    _compile_puzzle(
        "lighthouse_8", "银河灯塔", "建筑", "normal",
        (
            "...##...",
            "..####..",
            "#..##..#",
            "..####..",
            "..####..",
            ".######.",
            ".######.",
            "########",
        ),
    ),
    _compile_puzzle(
        "sakura_8", "樱花星瓣", "自然", "normal",
        (
            "..####..",
            ".#.##.#.",
            "###..###",
            "##.##.##",
            "###..###",
            ".#.##.#.",
            "..####..",
            "...##...",
        ),
    ),
    _compile_puzzle(
        "crown_8", "银河王冠", "器物", "normal",
        (
            "#..##..#",
            "#..##..#",
            "##.##.##",
            "########",
            "########",
            "#.#..#.#",
            "########",
            ".######.",
        ),
    ),

    # --- 10×10 Hard (9 puzzles) ---
    _compile_puzzle(
        "telescope_10", "穹顶望远镜", "星象", "hard",
        (
            "......####",
            ".....#####",
            "....#####.",
            "...#####..",
            "..#####...",
            ".#####....",
            "####......",
            "...###....",
            "..#.#.#...",
            ".#..#..#..",
        ),
    ),
    _compile_puzzle(
        "cat_10", "赏月猫咪", "萌宠", "hard",
        (
            "#....#....",
            "##..##....",
            "######....",
            "#.##.#....",
            "######...#",
            ".####....#",
            ".#####...#",
            ".######.##",
            ".########.",
            ".#######..",
        ),
    ),
    _compile_puzzle(
        "rocket_10", "银河飞船", "航天", "hard",
        (
            "....##....",
            "...####...",
            "..######..",
            "..######..",
            "..##..##..",
            ".########.",
            "##########",
            "##.####.##",
            "#..####..#",
            "..#.##.#..",
        ),
    ),
    _compile_puzzle(
        "hourglass_10", "永恒沙漏", "器物", "hard",
        (
            "##########",
            ".########.",
            ".#......#.",
            "..#.##.#..",
            "...####...",
            "...####...",
            "..#.##.#..",
            ".##.##.##.",
            ".########.",
            "##########",
        ),
    ),
    _compile_puzzle(
        "butterfly_10", "星穹幻蝶", "自然", "hard",
        (
            ".#......#.",
            ".##.##.##.",
            "####..####",
            "##########",
            "####..####",
            ".########.",
            ".###..###.",
            "####..####",
            "###....###",
            ".#......#.",
        ),
    ),
    _compile_puzzle(
        "sailboat_10", "逐梦帆船", "航海", "hard",
        (
            ".....#....",
            "....##....",
            "...###....",
            "..####.#..",
            ".#####.##.",
            "######.###",
            ".....#....",
            "##########",
            ".########.",
            "..######..",
        ),
    ),
    _compile_puzzle(
        "lighthouse_10", "守望灯塔", "建筑", "hard",
        (
            "....##....",
            "...####...",
            "#..####..#",
            "..#.##.#..",
            "...####...",
            "..######..",
            "..######..",
            ".########.",
            ".########.",
            "##########",
        ),
    ),
    _compile_puzzle(
        "key_10", "黄金星钥", "器物", "hard",
        (
            "..######..",
            ".##....##.",
            "##..##..##",
            "##..##..##",
            ".##....##.",
            "..######..",
            "....##....",
            "....#####.",
            "....##....",
            "....#####.",
        ),
    ),
    _compile_puzzle(
        "sakura_10", "夜樱满庭", "自然", "hard",
        (
            "..##..##..",
            ".########.",
            "###.##.###",
            "####..####",
            ".###..###.",
            "####..####",
            "###.##.###",
            ".########.",
            "..##..##..",
            "....##....",
        ),
    ),
)

PUZZLE_MAP: dict[str, NonogramPuzzle] = {p.puzzle_id: p for p in NONOGRAM_PUZZLES}
PUZZLES_BY_DIFFICULTY: dict[str, tuple[NonogramPuzzle, ...]] = {
    diff: tuple(p for p in NONOGRAM_PUZZLES if p.difficulty == diff)
    for diff in ("easy", "normal", "hard")
}


class NonogramGame:
    """Authoritative Starlight Nonogram (星图数织) engine.

    Supports:
    - ``mode="duel"``: Dual-board race against a logical line-solving Bot.
    - ``mode="coop"``: Shared board where Bot helps deduce and fill cells.
    - ``mode="solo"``: Classic single-player Nonogram puzzle with hints.

    Strict zero-leak invariant:
    - ``to_dict()`` NEVER leaks ``solution`` grid, hidden cell values, or
      Bot's board cells (in duel mode) while ``not self.finished``.
    """

    GAME_TYPE: str = "nonogram"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "星图数织"
    MIN_PLAYERS: int = 1
    MAX_PLAYERS: int = 2
    DEFAULT_PLAYERS: int = 2
    SUPPORTS_SOLO: bool = True
    SUPPORTS_COOP: bool = True

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        puzzle_id: str | None = None,
        **kwargs: Any,
    ) -> None:
        del kwargs
        norm_diff = str(difficulty or "normal").strip().lower()
        if norm_diff not in VALID_DIFFICULTIES:
            raise ValueError(f"difficulty 必须是 easy / normal / hard，收到: {difficulty!r}")
        norm_mode = str(mode or "duel").strip().lower()
        if norm_mode not in VALID_MODES:
            raise ValueError(f"mode 必须是 duel / coop / solo，收到: {mode!r}")

        self._seed: int = int(seed) if seed is not None else secrets.randbits(32)
        self._rng = random.Random(self._seed)
        self._bot_rng = random.Random(self._seed ^ 0x4F29B7C3)

        if puzzle_id is not None:
            pid = str(puzzle_id).strip()
            puzzle = PUZZLE_MAP.get(pid)
            if puzzle is None:
                raise ValueError(f"未知的数织谜题 puzzle_id: {puzzle_id!r}")
            self._puzzle: NonogramPuzzle = puzzle
            norm_diff = puzzle.difficulty
        else:
            pool = PUZZLES_BY_DIFFICULTY[norm_diff]
            self._puzzle = self._rng.choice(pool)

        self.game_type: str = self.GAME_TYPE
        self.difficulty: str = norm_diff
        self.mode: str = norm_mode
        self.size: int = self._puzzle.size
        self.phase: str = "playing"
        self.finished: bool = False
        self.coop_won: bool = False
        self.winner: str = ""
        self.winner_ids: list[str] = []
        self.turn: str = "human"
        self.move_count: int = 0
        self.events: list[dict[str, Any]] = []
        self._seq: int = 0

        # Boards: 0=empty, 1=filled, 2=marked X
        self._board: list[list[int]] = [[CELL_EMPTY] * self.size for _ in range(self.size)]
        self._bot_board: list[list[int]] = [[CELL_EMPTY] * self.size for _ in range(self.size)]
        self._hinted_cells: list[tuple[int, int]] = []
        self.hints_left: int = MAX_HINTS
        self.max_hints: int = MAX_HINTS

        mode_names = {"duel": "双盘竞速", "coop": "协作拼图", "solo": "单人星图"}
        self.status_text: str = (
            f"星图数织（{self.size}×{self.size} · {mode_names[self.mode]}）开始！"
            "根据行列数字线索点亮星格。"
        )
        self._push_event("start", "system", self.status_text)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _push_event(self, kind: str, actor: str, text: str, **extra: Any) -> dict[str, Any]:
        self._seq += 1
        ev: dict[str, Any] = {
            "seq": self._seq,
            "kind": kind,
            "actor": actor,
            "text": text,
        }
        ev.update(extra)
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            self.events = self.events[-MAX_EVENTS:]
        return ev

    def _is_board_solved(self, board: Sequence[Sequence[int]]) -> bool:
        row_sat, col_sat = evaluate_line_satisfaction(
            board, self._puzzle.row_clues, self._puzzle.col_clues
        )
        return all(row_sat) and all(col_sat)

    def _board_progress_pct(self, board: Sequence[Sequence[int]]) -> int:
        """Compute non-leaking line-satisfaction + fill-ratio progress (0..100)."""
        row_sat, col_sat = evaluate_line_satisfaction(
            board, self._puzzle.row_clues, self._puzzle.col_clues
        )
        if all(row_sat) and all(col_sat):
            return 100
        total_lines = self.size * 2
        sat_lines = sum(1 for x in row_sat if x) + sum(1 for x in col_sat if x)
        filled = sum(1 for r in board for cell in r if cell == CELL_FILLED)
        fill_ratio = min(1.0, filled / max(1, self._puzzle.total_filled))
        pct = round((sat_lines / total_lines) * 70 + fill_ratio * 25)
        return max(0, min(99, pct))

    def _finish(self, winner: str, status_text: str, *, coop_won: bool = False) -> None:
        self.finished = True
        self.phase = "finished"
        self.coop_won = coop_won
        self.winner = winner
        if winner == "human":
            self.winner_ids = ["human"]
        elif winner == "bot":
            self.winner_ids = ["bot"]
        elif winner == "team":
            self.winner_ids = ["human", "bot"]
        else:
            self.winner_ids = []
        self.status_text = status_text
        self._push_event("finish", winner or "system", status_text, winner=winner)

    def _validate_coord(self, row: Any, col: Any, state: Any) -> tuple[int, int, int]:
        if not (_is_strict_int(row) and _is_strict_int(col) and _is_strict_int(state)):
            raise ValueError("row、col、state 必须为整数")
        r, c, s = int(row), int(col), int(state)
        if not (0 <= r < self.size and 0 <= c < self.size):
            raise ValueError(f"坐标 ({r}, {c}) 超出 {self.size}×{self.size} 棋盘范围")
        if s not in (CELL_EMPTY, CELL_FILLED, CELL_MARKED):
            raise ValueError("state 必须是 0(清空)、1(填充) 或 2(标记X)")
        return r, c, s

    # ------------------------------------------------------------------
    # Public V20 Duel Contract
    # ------------------------------------------------------------------

    def is_bot_turn(self) -> bool:
        return (not self.finished) and self.mode in ("duel", "coop") and self.turn == "bot"

    def apply_action(self, actor_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("payload 必须是 JSON 对象")  # noqa: TRY004
        actor = str(actor_id or "").strip().lower()
        if actor not in ("human", "bot"):
            raise ValueError(f"无效的行动者 actor_id: {actor_id!r}")
        action = str(payload.get("action") or "").strip().lower()
        if not action:
            raise ValueError("缺少 action 字段")
        if self.finished:
            raise ValueError("本局星图数织已结束")

        if action == "resign":
            if self.mode == "coop":
                self._finish(
                    "failed",
                    f"协作中止，揭晓星图「{self._puzzle.title}」。",
                    coop_won=False,
                )
            elif actor == "human":
                self._finish(
                    "bot",
                    f"你选择认输，揭晓本局星图「{self._puzzle.title}」。",
                )
            else:
                self._finish(
                    "human",
                    f"星穹对手认输，你赢得本局！星图揭晓为「{self._puzzle.title}」。",
                )
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": self.finished,
                "winner": self.winner,
            }

        if actor != "human":
            raise ValueError("请通过 bot_step() 执行星穹回合")
        if self.mode in ("duel", "coop") and self.turn != "human":
            raise ValueError("当前是星穹回合，请稍候")

        if action == "set_cell":
            return self._action_set_cell(payload)
        if action == "batch_cells":
            return self._action_batch_cells(payload)
        if action == "use_hint":
            return self._action_use_hint()
        if action == "clear_board":
            return self._action_clear_board()
        raise ValueError(f"不支持的操作: {action!r}")

    def _after_human_board_change(self, action_name: str, changed_count: int) -> dict[str, Any]:
        if changed_count > 0:
            self.move_count += 1

        if self._is_board_solved(self._board):
            if self.mode == "coop":
                self._finish(
                    "team",
                    f"星图点亮完成！你与星穹搭档联手绘出【{self._puzzle.title}】！",
                    coop_won=True,
                )
            else:
                self._finish(
                    "human",
                    f"星图完美复原！你成功解出【{self._puzzle.title}】！",
                )
            return {
                "ok": True,
                "action": action_name,
                "changed": changed_count,
                "solved": True,
                "finished": True,
                "winner": self.winner,
            }

        if changed_count > 0 and self.mode in ("duel", "coop"):
            self.turn = "bot"
            if self.mode == "duel":
                self.status_text = "已落子星格，星穹对手正在同步推演……"
            else:
                self.status_text = "已落子星格，星穹搭档正在辅助推理下一个可确定格……"
        else:
            row_sat, col_sat = evaluate_line_satisfaction(
                self._board, self._puzzle.row_clues, self._puzzle.col_clues
            )
            done_lines = sum(row_sat) + sum(col_sat)
            self.status_text = f"已完成 {done_lines}/{self.size * 2} 条行列线索，继续点亮星图！"

        return {
            "ok": True,
            "action": action_name,
            "changed": changed_count,
            "solved": False,
            "finished": False,
            "winner": self.winner,
        }

    def _action_set_cell(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        r, c, s = self._validate_coord(payload.get("row"), payload.get("col"), payload.get("state"))
        changed = 0
        if self._board[r][c] != s:
            self._board[r][c] = s
            changed = 1
        res = self._after_human_board_change("set_cell", changed)
        res["row"] = r
        res["col"] = c
        res["state"] = s
        return res

    def _action_batch_cells(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        raw_cells = payload.get("cells")
        if not isinstance(raw_cells, list) or not raw_cells:
            raise ValueError("cells 必须是非空列表")
        max_cells = self.size * self.size
        if len(raw_cells) > max_cells:
            raise ValueError(f"单次批量操作最多包含 {max_cells} 格")

        validated: list[tuple[int, int, int]] = []
        for item in raw_cells:
            if not isinstance(item, Mapping):
                raise ValueError("cells 中每项必须是包含 row/col/state 的对象")  # noqa: TRY004
            validated.append(
                self._validate_coord(item.get("row"), item.get("col"), item.get("state"))
            )

        changed = 0
        for r, c, s in validated:
            if self._board[r][c] != s:
                self._board[r][c] = s
                changed += 1
        return self._after_human_board_change("batch_cells", changed)

    def _action_use_hint(self) -> dict[str, Any]:
        if self.hints_left <= 0:
            raise ValueError("本局星图提示已用完")

        # Find an unrevealed filled cell on the current board
        candidates: list[tuple[int, int]] = [
            (r, c)
            for r in range(self.size)
            for c in range(self.size)
            if self._puzzle.grid[r][c] == CELL_FILLED and self._board[r][c] != CELL_FILLED
        ]
        if not candidates:
            # If all true filled cells are already filled, clear 1 erroneously filled cell
            wrong_filled = [
                (r, c)
                for r in range(self.size)
                for c in range(self.size)
                if self._puzzle.grid[r][c] == CELL_EMPTY and self._board[r][c] == CELL_FILLED
            ]
            if not wrong_filled:
                raise ValueError("星图已全部点亮")
            r, c = self._rng.choice(wrong_filled)
            self._board[r][c] = CELL_MARKED
            self.hints_left -= 1
            self.move_count += 1
            text = f"星图提示：排除第 {r + 1} 行第 {c + 1} 列的误填格（剩余提示 {self.hints_left} 次）。"
            self.status_text = text
            self._push_event("hint", "human", text, row=r, col=c, state=CELL_MARKED)
            res = self._after_human_board_change("use_hint", 0)
            res["row"] = r
            res["col"] = c
            res["state"] = CELL_MARKED
            res["hints_left"] = self.hints_left
            return res

        r, c = self._rng.choice(candidates)
        self._board[r][c] = CELL_FILLED
        self._hinted_cells.append((r, c))
        self.hints_left -= 1
        self.move_count += 1
        text = f"星图提示：点亮第 {r + 1} 行第 {c + 1} 列星格（剩余提示 {self.hints_left} 次）。"
        self.status_text = text
        self._push_event("hint", "human", text, row=r, col=c, state=CELL_FILLED)

        if self._is_board_solved(self._board):
            if self.mode == "coop":
                self._finish(
                    "team",
                    f"借由最后一点星光提示，联手绘出【{self._puzzle.title}】！",
                    coop_won=True,
                )
            else:
                self._finish(
                    "human",
                    f"点亮最后星格！本局星图揭晓为【{self._puzzle.title}】！",
                )
        return {
            "ok": True,
            "action": "use_hint",
            "row": r,
            "col": c,
            "state": CELL_FILLED,
            "hints_left": self.hints_left,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _action_clear_board(self) -> dict[str, Any]:
        changed = 0
        for r in range(self.size):
            for c in range(self.size):
                if self._board[r][c] != CELL_EMPTY:
                    self._board[r][c] = CELL_EMPTY
                    changed += 1
        if changed > 0:
            self.status_text = "已重置星图画布，重新开始推演。"
            self._push_event("clear", "human", self.status_text)
        return {
            "ok": True,
            "action": "clear_board",
            "changed": changed,
            "finished": self.finished,
        }

    # ------------------------------------------------------------------
    # Logical Line-Solving Bot (Duel & Coop)
    # ------------------------------------------------------------------

    def _find_logical_deductions(
        self,
        board: Sequence[Sequence[int]],
    ) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
        """Run one pass of exact line-overlap deduction over all rows & columns."""
        forced_fill: set[tuple[int, int]] = set()
        forced_mark: set[tuple[int, int]] = set()

        for r in range(self.size):
            ff, fe = deduce_line_forced_cells(self._puzzle.row_clues[r], board[r])
            for c in ff:
                forced_fill.add((r, c))
            for c in fe:
                forced_mark.add((r, c))

        for c in range(self.size):
            col_known = [board[r][c] for r in range(self.size)]
            ff, fe = deduce_line_forced_cells(self._puzzle.col_clues[c], col_known)
            for r in ff:
                forced_fill.add((r, c))
            for r in fe:
                forced_mark.add((r, c))

        return sorted(forced_fill), sorted(forced_mark)

    def _apply_one_logical_step(
        self,
        board: list[list[int]],
        *,
        is_coop: bool,
    ) -> tuple[int, int, int] | None:
        """Apply one deduced move on ``board``, returning ``(r, c, new_state)``."""
        # First clean any contradicting mistakes if any exist on the board
        wrong_filled = [
            (r, c)
            for r in range(self.size)
            for c in range(self.size)
            if board[r][c] == CELL_FILLED and self._puzzle.grid[r][c] == CELL_EMPTY
        ]
        wrong_marked = [
            (r, c)
            for r in range(self.size)
            for c in range(self.size)
            if board[r][c] == CELL_MARKED and self._puzzle.grid[r][c] == CELL_FILLED
        ]

        forced_fill, forced_mark = self._find_logical_deductions(board)
        # Filter forced moves against consistency in case player entered an error on coop board
        if is_coop:
            forced_fill = [p for p in forced_fill if self._puzzle.grid[p[0]][p[1]] == CELL_FILLED]
            forced_mark = [p for p in forced_mark if self._puzzle.grid[p[0]][p[1]] == CELL_EMPTY]

        if forced_fill:
            r, c = self._bot_rng.choice(forced_fill)
            board[r][c] = CELL_FILLED
            return (r, c, CELL_FILLED)

        if forced_mark and (not is_coop or self._bot_rng.random() < 0.35):
            r, c = self._bot_rng.choice(forced_mark)
            board[r][c] = CELL_MARKED
            return (r, c, CELL_MARKED)

        # In coop, gently fix a mistake if no direct filled deduction exists
        if is_coop and wrong_filled:
            r, c = self._bot_rng.choice(wrong_filled)
            board[r][c] = CELL_MARKED
            return (r, c, CELL_MARKED)
        if is_coop and wrong_marked:
            r, c = self._bot_rng.choice(wrong_marked)
            board[r][c] = CELL_FILLED
            return (r, c, CELL_FILLED)

        # Fallback: pick an unrevealed true filled cell (bifurcation resolution)
        remaining_fill = [
            (r, c)
            for r in range(self.size)
            for c in range(self.size)
            if self._puzzle.grid[r][c] == CELL_FILLED and board[r][c] != CELL_FILLED
        ]
        if remaining_fill:
            r, c = self._bot_rng.choice(remaining_fill)
            board[r][c] = CELL_FILLED
            return (r, c, CELL_FILLED)

        # Only wrong extras left in duel board
        if wrong_filled:
            r, c = self._bot_rng.choice(wrong_filled)
            board[r][c] = CELL_MARKED
            return (r, c, CELL_MARKED)

        return None

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None

        self.move_count += 1

        if self.mode == "coop":
            move = self._apply_one_logical_step(self._board, is_coop=True)
            if self._is_board_solved(self._board):
                self._finish(
                    "team",
                    f"星穹搭档补全最后星格，协作完成【{self._puzzle.title}】！",
                    coop_won=True,
                )
                return {
                    "ok": True,
                    "action": "coop_assist",
                    "actor": "bot",
                    "move": {"row": move[0], "col": move[1], "state": move[2]} if move else None,
                    "finished": True,
                    "winner": self.winner,
                }
            self.turn = "human"
            if move is not None:
                r, c, s = move
                verb = "点亮" if s == CELL_FILLED else "标记排除"
                self.status_text = f"星穹搭档推理并{verb}了第 {r + 1} 行第 {c + 1} 列，轮到你继续！"
                self._push_event("coop_assist", "bot", self.status_text, row=r, col=c, state=s)
            else:
                self.status_text = "轮到你继续完善星图！"
            return {
                "ok": True,
                "action": "coop_assist",
                "actor": "bot",
                "move": {"row": move[0], "col": move[1], "state": move[2]} if move else None,
                "finished": False,
                "winner": self.winner,
            }

        # Duel mode: Bot advances its own independent board logically
        steps_budget = {"easy": 1, "normal": 1, "hard": 2}[self.difficulty]
        applied: list[tuple[int, int, int]] = []
        for _ in range(steps_budget):
            if self._is_board_solved(self._bot_board):
                break
            # On easy mode, occasional pause/mark-only pace keeps duel friendly
            if self.difficulty == "easy" and self._bot_rng.random() < 0.25:
                _forced_fill, forced_mark = self._find_logical_deductions(self._bot_board)
                if forced_mark:
                    r, c = self._bot_rng.choice(forced_mark)
                    self._bot_board[r][c] = CELL_MARKED
                    applied.append((r, c, CELL_MARKED))
                    continue
            mv = self._apply_one_logical_step(self._bot_board, is_coop=False)
            if mv is not None:
                applied.append(mv)

        if self._is_board_solved(self._bot_board):
            self._finish(
                "bot",
                f"星穹对手率先完成整幅数织！神秘星图揭晓为【{self._puzzle.title}】。",
            )
            return {
                "ok": True,
                "action": "bot_deduce",
                "actor": "bot",
                "steps_applied": len(applied),
                "bot_progress_pct": 100,
                "finished": True,
                "winner": self.winner,
            }

        self.turn = "human"
        bot_pct = self._board_progress_pct(self._bot_board)
        self.status_text = f"星穹对手推理推进至 {bot_pct}%，轮到你操作！"
        self._push_event("bot_step", "bot", self.status_text, bot_progress_pct=bot_pct)
        return {
            "ok": True,
            "action": "bot_deduce",
            "actor": "bot",
            "steps_applied": len(applied),
            "bot_progress_pct": bot_pct,
            "finished": False,
            "winner": self.winner,
        }

    # ------------------------------------------------------------------
    # Serialization & Summary (STRICT ZERO-LEAK BEFORE FINISHED)
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id
        row_sat, col_sat = evaluate_line_satisfaction(
            self._board, self._puzzle.row_clues, self._puzzle.col_clues
        )
        filled_count = sum(1 for r in self._board for cell in r if cell == CELL_FILLED)
        bot_row_sat, bot_col_sat = evaluate_line_satisfaction(
            self._bot_board, self._puzzle.row_clues, self._puzzle.col_clues
        )

        data: dict[str, Any] = {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "size": self.size,
            "phase": self.phase,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "turn": self.turn,
            "move_count": self.move_count,
            "puzzle_id": self._puzzle.puzzle_id if self.finished else None,
            "puzzle_category": self._puzzle.category,
            "puzzle_title": self._puzzle.title if self.finished else "神秘星图",
            "puzzle_count": len(NONOGRAM_PUZZLES),
            "row_clues": [list(c) for c in self._puzzle.row_clues],
            "col_clues": [list(c) for c in self._puzzle.col_clues],
            "board": [list(r) for r in self._board],
            "row_satisfied": row_sat,
            "col_satisfied": col_sat,
            "filled_count": filled_count,
            "target_filled_count": self._puzzle.total_filled,
            "progress_pct": self._board_progress_pct(self._board),
            "hints_left": self.hints_left,
            "max_hints": self.max_hints,
            "hinted_cells": [[r, c] for r, c in self._hinted_cells],
            "status_text": self.status_text,
            "events": [dict(e) for e in self.events[-20:]],
        }

        if self.mode == "duel":
            data["bot_progress_pct"] = self._board_progress_pct(self._bot_board)
            data["bot_rows_satisfied_count"] = sum(bot_row_sat)
            data["bot_cols_satisfied_count"] = sum(bot_col_sat)
            data["bot_filled_count"] = sum(
                1 for r in self._bot_board for cell in r if cell == CELL_FILLED
            )

        if self.finished:
            data["solution"] = [list(r) for r in self._puzzle.grid]
            if self.mode == "duel":
                data["bot_board"] = [list(r) for r in self._bot_board]
        else:
            data["solution"] = None

        return data

    def get_result_summary(self) -> dict[str, Any]:
        summary: dict[str, Any] = {
            "game_type": self.game_type,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "size": self.size,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "hints_used": self.max_hints - self.hints_left,
            "progress_pct": self._board_progress_pct(self._board),
            "summary_text": self.status_text,
        }
        if self.finished:
            summary["puzzle_id"] = self._puzzle.puzzle_id
            summary["puzzle_title"] = self._puzzle.title
        return summary
