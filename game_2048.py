from __future__ import annotations

import math
import random
import secrets
import time
from typing import Any, Literal

from .gomoku import Difficulty

Actor2048 = Literal["human", "bot"]
Winner2048 = Literal["human", "bot", "draw", ""]
Mode2048 = Literal["duel", "solo"]
Dir2048 = Literal["up", "down", "left", "right"]

BOARD_SIZE = 4
FROST_TILE = -1
FROST_TTL = 3
FROST_TRIGGER_TILE = 256
MAX_FROST_PER_BOARD = 2

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
VALID_MODES: frozenset[str] = frozenset({"duel", "solo"})
ALL_DIRS: tuple[Dir2048, ...] = ("up", "down", "left", "right")

# Classic corner-anchored snake gradient favoring top-left (0, 0) max tile
_SNAKE_WEIGHTS: tuple[tuple[float, ...], ...] = (
    (65536.0, 32768.0, 16384.0, 8192.0),
    (512.0, 1024.0, 2048.0, 4096.0),
    (256.0, 128.0, 64.0, 32.0),
    (2.0, 4.0, 8.0, 16.0),
)

_DIR_CN: dict[str, str] = {
    "up": "上",
    "down": "下",
    "left": "左",
    "right": "右",
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _slide_line_left(line: list[int]) -> tuple[list[int], int, list[int], bool]:
    """Slide a 4-cell line toward index 0, treating -1 frost tiles as immovable walls."""
    out = [0, 0, 0, 0]
    score_gain = 0
    merged_tiles: list[int] = []
    idx = 0
    while idx < BOARD_SIZE:
        if line[idx] == FROST_TILE:
            out[idx] = FROST_TILE
            idx += 1
            continue
        seg_start = idx
        vals: list[int] = []
        while idx < BOARD_SIZE and line[idx] != FROST_TILE:
            if line[idx] > 0:
                vals.append(line[idx])
            idx += 1
        # Merge adjacent equal tiles left-to-right
        res: list[int] = []
        vi = 0
        n = len(vals)
        while vi < n:
            if vi + 1 < n and vals[vi] == vals[vi + 1]:
                merged = vals[vi] * 2
                res.append(merged)
                merged_tiles.append(merged)
                score_gain += merged
                vi += 2
            else:
                res.append(vals[vi])
                vi += 1
        for offset, val in enumerate(res):
            out[seg_start + offset] = val

    changed = out != line
    return out, score_gain, merged_tiles, changed


def _simulate_slide(
    board: list[list[int]], direction: Dir2048
) -> tuple[list[list[int]], int, list[int], bool]:
    """Pure board slide simulation without mutating ``board``."""
    new_board = [[0] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    total_gain = 0
    all_merges: list[int] = []
    any_changed = False

    if direction == "left":
        for r in range(BOARD_SIZE):
            out, gain, merges, ch = _slide_line_left(board[r])
            new_board[r] = out
            total_gain += gain
            all_merges.extend(merges)
            any_changed = any_changed or ch
    elif direction == "right":
        for r in range(BOARD_SIZE):
            rev = list(reversed(board[r]))
            out, gain, merges, ch = _slide_line_left(rev)
            new_board[r] = list(reversed(out))
            total_gain += gain
            all_merges.extend(merges)
            any_changed = any_changed or ch
    elif direction == "up":
        for c in range(BOARD_SIZE):
            col = [board[r][c] for r in range(BOARD_SIZE)]
            out, gain, merges, ch = _slide_line_left(col)
            for r in range(BOARD_SIZE):
                new_board[r][c] = out[r]
            total_gain += gain
            all_merges.extend(merges)
            any_changed = any_changed or ch
    elif direction == "down":
        for c in range(BOARD_SIZE):
            col = [board[BOARD_SIZE - 1 - r][c] for r in range(BOARD_SIZE)]
            out, gain, merges, ch = _slide_line_left(col)
            for r in range(BOARD_SIZE):
                new_board[BOARD_SIZE - 1 - r][c] = out[r]
            total_gain += gain
            all_merges.extend(merges)
            any_changed = any_changed or ch

    return new_board, total_gain, all_merges, any_changed


def _legal_dirs_for(board: list[list[int]]) -> list[Dir2048]:
    dirs: list[Dir2048] = []
    for d in ALL_DIRS:
        _, _, _, changed = _simulate_slide(board, d)
        if changed:
            dirs.append(d)
    return dirs


def _max_tile_of(board: list[list[int]]) -> int:
    best = 0
    for row in board:
        for v in row:
            best = max(best, v)
    return best


def _empty_cells_of(board: list[list[int]]) -> list[tuple[int, int]]:
    return [
        (r, c)
        for r in range(BOARD_SIZE)
        for c in range(BOARD_SIZE)
        if board[r][c] == 0
    ]


def _evaluate_2048_board(board: list[list[int]], merge_gain: int = 0) -> float:
    """Corner-monotonicity, smoothness, and empty-space evaluator."""
    snake_score = 0.0
    empty_count = 0
    smoothness = 0.0
    merge_potential = 0.0
    max_val = 0
    max_pos = (0, 0)

    for r in range(BOARD_SIZE):
        row = board[r]
        w_row = _SNAKE_WEIGHTS[r]
        for c in range(BOARD_SIZE):
            v = row[c]
            if v == 0:
                empty_count += 1
                continue
            if v == FROST_TILE:
                snake_score -= 180.0
                continue
            if v > max_val:
                max_val = v
                max_pos = (r, c)
            snake_score += v * w_row[c] * 0.05

            lv = math.log2(v)
            if c + 1 < BOARD_SIZE and row[c + 1] > 0:
                rv = row[c + 1]
                if rv == v:
                    merge_potential += v * 2.2
                else:
                    smoothness -= abs(lv - math.log2(rv)) * 45.0
            if r + 1 < BOARD_SIZE and board[r + 1][c] > 0:
                dv = board[r + 1][c]
                if dv == v:
                    merge_potential += v * 2.2
                else:
                    smoothness -= abs(lv - math.log2(dv)) * 45.0

    corner_bonus = max_val * 6.0 if max_pos == (0, 0) else -max_val * 2.5
    empty_bonus = empty_count * 1400.0 + (empty_count * empty_count) * 90.0
    return (
        snake_score
        + corner_bonus
        + empty_bonus
        + merge_potential
        + smoothness
        + merge_gain * 3.5
    )


class Game2048:
    """Starlight 2048 (星穹2048) supporting same-seed Duel (with Frost Meteors) & Solo modes."""

    game_type: str = "game_2048"

    def __init__(
        self,
        mode: str = "duel",
        max_moves: int | None = None,
        difficulty: Difficulty = "normal",
        *,
        seed: int | None = None,
    ) -> None:
        norm_mode = mode.strip().lower() if isinstance(mode, str) else "duel"
        if norm_mode not in VALID_MODES:
            raise ValueError("模式必须是 duel 或 solo")
        if difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        self.mode: Mode2048 = "duel" if norm_mode == "duel" else "solo"
        if max_moves is None:
            self.max_moves: int = 120 if self.mode == "duel" else 0
        else:
            if not _is_strict_int(max_moves) or max_moves < 0:
                raise ValueError("最大步数必须是非负整数")
            self.max_moves = max_moves

        self.difficulty: Difficulty = difficulty
        base_seed = seed if seed is not None else secrets.randbits(32)
        self._human_rng = random.Random(base_seed)
        self._bot_rng = random.Random(base_seed)
        self._ai_rng = random.Random(base_seed ^ 0x5A5A5A5A)

        self.human_board: list[list[int]] = [
            [0] * BOARD_SIZE for _ in range(BOARD_SIZE)
        ]
        self.human_frost: list[dict[str, int]] = []
        self.human_score: int = 0
        self.human_moves: int = 0
        self.human_alive: bool = True

        self.bot_board: list[list[int]] = [
            [0] * BOARD_SIZE for _ in range(BOARD_SIZE)
        ]
        self.bot_frost: list[dict[str, int]] = []
        self.bot_score: int = 0
        self._bot_moves: int = 0
        self.bot_alive: bool = self.mode == "duel"

        # Same-seed twin opening spawns
        self._spawn_tile(self.human_board, self._human_rng)
        self._spawn_tile(self.human_board, self._human_rng)
        if self.mode == "duel":
            self._spawn_tile(self.bot_board, self._bot_rng)
            self._spawn_tile(self.bot_board, self._bot_rng)

        self.human_max_tile: int = _max_tile_of(self.human_board)
        self.bot_max_tile: int = _max_tile_of(self.bot_board)
        self.pending_frost_sent: int = 0

        self.turn: Actor2048 = "human"
        self.finished: bool = False
        self.winner: Winner2048 = ""
        self.draw: bool = False
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None

        if self.mode == "duel":
            limit_txt = f"限 {self.max_moves} 步" if self.max_moves > 0 else "无步数上限"
            self.summary: str = (
                f"星穹2048 同种子对决开局（{limit_txt}）："
                "合成 ≥256 方块将向对手投掷持续 3 步的冰霜陨石！"
            )
        else:
            self.summary = "星穹2048 单人无尽模式开局：滑动棋盘合成更高星阶！"
        self._add_event(self.summary)

    def summary_text(self) -> str:
        return self.summary

    def _add_event(self, text: str) -> None:
        self.seq += 1
        self.events.append({"seq": self.seq, "text": text})
        if len(self.events) > 48:
            del self.events[:-48]

    def _spawn_tile(self, board: list[list[int]], rng: random.Random) -> tuple[int, int, int] | None:
        empties = _empty_cells_of(board)
        if not empties:
            return None
        r, c = rng.choice(empties)
        val = 4 if rng.random() < 0.10 else 2
        board[r][c] = val
        return (r, c, val)

    def _tick_frost(
        self, board: list[list[int]], frost_list: list[dict[str, int]]
    ) -> list[list[int]]:
        melted: list[list[int]] = []
        remaining: list[dict[str, int]] = []
        for item in frost_list:
            new_ttl = item["ttl"] - 1
            if new_ttl <= 0:
                if board[item["r"]][item["c"]] == FROST_TILE:
                    board[item["r"]][item["c"]] = 0
                melted.append([item["r"], item["c"]])
            else:
                remaining.append({"r": item["r"], "c": item["c"], "ttl": new_ttl})
        frost_list[:] = remaining
        return melted

    def _drop_frost_meteor(
        self,
        target_board: list[list[int]],
        target_frost: list[dict[str, int]],
        rng: random.Random,
    ) -> dict[str, int] | None:
        if len(target_frost) >= MAX_FROST_PER_BOARD:
            return None
        empties = _empty_cells_of(target_board)
        if not empties:
            return None
        r, c = rng.choice(empties)
        target_board[r][c] = FROST_TILE
        entry = {"r": r, "c": c, "ttl": FROST_TTL}
        target_frost.append(entry)
        return dict(entry)

    def _finalize_duel(self, reason: str) -> None:
        self.finished = True
        if self.human_score > self.bot_score:
            self.winner = "human"
            self.draw = False
            verdict = "你获胜！"
        elif self.bot_score > self.human_score:
            self.winner = "bot"
            self.draw = False
            verdict = "星穹对手获胜！"
        elif self.human_max_tile > self.bot_max_tile:
            self.winner = "human"
            self.draw = False
            verdict = "积分相同，你凭更高星阶方块获胜！"
        elif self.bot_max_tile > self.human_max_tile:
            self.winner = "bot"
            self.draw = False
            verdict = "积分相同，星穹对手凭更高星阶方块获胜！"
        else:
            self.winner = "draw"
            self.draw = True
            verdict = "双方势均力敌，平局！"

        self.summary = (
            f"{reason} 最终结算：你 {self.human_score} 分（最高 {self.human_max_tile}）"
            f" vs 对手 {self.bot_score} 分（最高 {self.bot_max_tile}），{verdict}"
        )
        self.last_fx = {
            "type": "duel_finish",
            "winner": self.winner,
            "human_score": self.human_score,
            "bot_score": self.bot_score,
            "human_max_tile": self.human_max_tile,
            "bot_max_tile": self.bot_max_tile,
        }
        self._add_event(self.summary)

    def _finalize_solo(self, reason: str) -> None:
        self.finished = True
        if self.human_max_tile >= 2048:
            self.winner = "human"
            self.draw = False
            verdict = "达成星穹 2048 里程碑！"
        else:
            self.winner = "draw"
            self.draw = True
            verdict = "单人挑战结算完成。"
        self.summary = (
            f"{reason} 最终得分 {self.human_score}，最高方块 {self.human_max_tile}（"
            f"共 {self.human_moves} 步），{verdict}"
        )
        self.last_fx = {
            "type": "solo_finish",
            "winner": self.winner,
            "human_score": self.human_score,
            "human_max_tile": self.human_max_tile,
        }
        self._add_event(self.summary)

    def _human_can_continue(self) -> bool:
        if not self.human_alive:
            return False
        return self.max_moves == 0 or self.human_moves < self.max_moves

    def _bot_can_continue(self) -> bool:
        if self.mode != "duel" or not self.bot_alive:
            return False
        return self.max_moves == 0 or self._bot_moves < self.max_moves

    def apply_human_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已经结束")
        if not payload or not hasattr(payload, "get"):
            raise ValueError("无效的操作请求")

        action = str(payload.get("action", "")).strip().lower()
        if action == "resign":
            if self.mode == "solo":
                self._finalize_solo("主动结束单人挑战。")
            else:
                self.finished = True
                self.winner = "bot"
                self.draw = False
                self.summary = "你选择认输，星穹对手获胜。"
                self.last_fx = {"type": "resign", "actor": "human"}
                self._add_event(self.summary)
            return {
                "ok": True,
                "action": "resign",
                "finished": True,
                "winner": self.winner,
                "seq": self.seq,
            }

        if action == "finish":
            if self.mode == "solo":
                self._finalize_solo("主动提前结算。")
            elif not self._bot_can_continue():
                self._finalize_duel("对手已停盘，你提前结算。")
            else:
                self.finished = True
                self.winner = "bot"
                self.draw = False
                self.summary = "你在对决中提前结束，星穹对手获胜。"
                self.last_fx = {"type": "finish", "actor": "human"}
                self._add_event(self.summary)
            return {
                "ok": True,
                "action": "finish",
                "finished": True,
                "winner": self.winner,
                "seq": self.seq,
            }

        if action != "slide":
            raise ValueError(f"不支持的 2048 操作：{action}")
        if self.turn != "human":
            raise ValueError("现在还没有轮到你操作")
        if not self._human_can_continue():
            raise ValueError("当前无法继续滑动")

        raw_dir = str(payload.get("direction", "")).strip().lower()
        if raw_dir not in ALL_DIRS:
            raise ValueError("滑动方向必须是 up、down、left 或 right")
        direction: Dir2048 = raw_dir  # type: ignore[assignment]

        new_board, gain, merges, changed = _simulate_slide(self.human_board, direction)
        if not changed:
            raise ValueError("该方向无法移动或合并任何方块")

        self.human_board = new_board
        self.human_score += gain
        self.human_moves += 1
        self.move_count += 1
        melted = self._tick_frost(self.human_board, self.human_frost)
        spawned = self._spawn_tile(self.human_board, self._human_rng)
        self.human_max_tile = _max_tile_of(self.human_board)
        self.human_alive = bool(_legal_dirs_for(self.human_board))

        frost_sent: list[dict[str, int]] = []
        if self.mode == "duel" and self.bot_alive:
            high_merges = [m for m in merges if m >= FROST_TRIGGER_TILE]
            for _ in high_merges:
                dropped = self._drop_frost_meteor(
                    self.bot_board, self.bot_frost, self._bot_rng
                )
                if dropped is not None:
                    frost_sent.append(dropped)
                    self.pending_frost_sent += 1
            if frost_sent:
                self.bot_alive = bool(_legal_dirs_for(self.bot_board))

        dir_cn = _DIR_CN[direction]
        if frost_sent:
            msg = (
                f"你向{dir_cn}滑动（+{gain} 分），合成高阶星核并向对手投掷 "
                f"{len(frost_sent)} 颗冰霜陨石！"
            )
            fx_type = "frost_attack"
        elif gain > 0:
            msg = f"你向{dir_cn}滑动，获得 +{gain} 分（总计 {self.human_score} 分）。"
            fx_type = "merge"
        else:
            msg = f"你向{dir_cn}滑动棋盘。"
            fx_type = "slide"

        if self.mode == "solo":
            if not self._human_can_continue():
                reason = "棋盘已满无法继续滑动。" if not self.human_alive else "已达最大步数。"
                self._finalize_solo(reason)
            else:
                self.summary = msg
                self.last_fx = {
                    "type": fx_type,
                    "actor": "human",
                    "direction": direction,
                    "score_gain": gain,
                    "merges": merges,
                    "melted": melted,
                    "spawned": list(spawned) if spawned else None,
                }
                self._add_event(self.summary)
        else:
            if self._bot_can_continue():
                self.turn = "bot"
                self.summary = msg
                self.last_fx = {
                    "type": fx_type,
                    "actor": "human",
                    "direction": direction,
                    "score_gain": gain,
                    "merges": merges,
                    "frost_sent": frost_sent,
                    "melted": melted,
                }
                self._add_event(self.summary)
            elif not self._human_can_continue():
                self._finalize_duel("双方均已结束行动。")
            else:
                self.turn = "human"
                self.summary = f"{msg} 对手已停盘，你可以继续冲刺高分！"
                self.last_fx = {
                    "type": fx_type,
                    "actor": "human",
                    "direction": direction,
                    "score_gain": gain,
                    "merges": merges,
                    "melted": melted,
                }
                self._add_event(self.summary)

        return {
            "ok": True,
            "action": "slide",
            "actor": "human",
            "direction": direction,
            "score_gain": gain,
            "frost_sent": frost_sent,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def _choose_bot_dir(
        self, level: Difficulty, legal: list[Dir2048], *, fast_only: bool = False
    ) -> Dir2048:
        if len(legal) == 1:
            return legal[0]

        scored_1ply: list[tuple[float, Dir2048, list[list[int]]]] = []
        for d in legal:
            nb, gain, merges, _ = _simulate_slide(self.bot_board, d)
            val = _evaluate_2048_board(nb, gain)
            if any(m >= FROST_TRIGGER_TILE for m in merges):
                val += 1800.0
            scored_1ply.append((val, d, nb))
        scored_1ply.sort(key=lambda item: item[0], reverse=True)

        if fast_only or level == "normal":
            return scored_1ply[0][1]

        if level == "easy":
            pool = scored_1ply[: min(3, len(scored_1ply))]
            weights = [len(pool) - i for i in range(len(pool))]
            return self._ai_rng.choices(
                [d for _v, d, _nb in pool], weights=weights, k=1
            )[0]

        # Hard: 2-ply expectimax-lite over up to 4 representative empty spawns
        deadline = time.monotonic() + 0.038
        best_dir = scored_1ply[0][1]
        best_val = -1e18

        for _base_val, d, nb in scored_1ply:
            empties = _empty_cells_of(nb)
            if not empties:
                val = _evaluate_2048_board(nb)
            else:
                sample = empties[:4]
                exp_sum = 0.0
                for er, ec in sample:
                    if time.monotonic() >= deadline:
                        break
                    # 90% spawn 2, 10% spawn 4
                    cell_exp = 0.0
                    for tile_val, prob in ((2, 0.9), (4, 0.1)):
                        nb[er][ec] = tile_val
                        best_reply = -1e18
                        for rd in ALL_DIRS:
                            nb2, rgain, _rm, rch = _simulate_slide(nb, rd)
                            if not rch:
                                continue
                            rv = _evaluate_2048_board(nb2, rgain)
                            best_reply = max(best_reply, rv)
                        if best_reply < -1e17:
                            best_reply = -500_000.0
                        cell_exp += prob * best_reply
                    nb[er][ec] = 0
                    exp_sum += cell_exp
                val = exp_sum / len(sample)
            if val > best_val:
                best_val = val
                best_dir = d

        return best_dir

    def _execute_single_bot_slide(
        self, level: Difficulty, *, fast_only: bool = False
    ) -> dict[str, Any] | None:
        legal = _legal_dirs_for(self.bot_board)
        if not legal:
            self.bot_alive = False
            return None

        direction = self._choose_bot_dir(level, legal, fast_only=fast_only)
        new_board, gain, merges, _ = _simulate_slide(self.bot_board, direction)
        self.bot_board = new_board
        self.bot_score += gain
        self._bot_moves += 1
        self.move_count += 1
        melted = self._tick_frost(self.bot_board, self.bot_frost)
        self._spawn_tile(self.bot_board, self._bot_rng)
        self.bot_max_tile = _max_tile_of(self.bot_board)
        self.bot_alive = bool(_legal_dirs_for(self.bot_board))

        frost_sent: list[dict[str, int]] = []
        if self.human_alive:
            high_merges = [m for m in merges if m >= FROST_TRIGGER_TILE]
            for _ in high_merges:
                dropped = self._drop_frost_meteor(
                    self.human_board, self.human_frost, self._human_rng
                )
                if dropped is not None:
                    frost_sent.append(dropped)
            if frost_sent:
                self.human_alive = bool(_legal_dirs_for(self.human_board))

        return {
            "direction": direction,
            "score_gain": gain,
            "merges": merges,
            "frost_sent": frost_sent,
            "melted": melted,
        }

    def step_bot(self, difficulty: Difficulty | None = None) -> dict[str, Any] | None:
        if self.finished or self.mode != "duel" or self.turn != "bot":
            return None
        level = difficulty if difficulty is not None else self.difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        step_info = self._execute_single_bot_slide(level)
        if step_info is None:
            if not self._human_can_continue():
                self._finalize_duel("双方均已无法继续滑动。")
            else:
                self.turn = "human"
                self.summary = "星穹对手棋盘已满停盘，你可以继续冲刺高分！"
                self._add_event(self.summary)
            return {
                "ok": True,
                "actor": "bot",
                "stopped": True,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        direction = step_info["direction"]
        gain = step_info["score_gain"]
        frost_sent = step_info["frost_sent"]

        # If human can no longer move (locked up or hit max_moves), finish cleanly
        if not self._human_can_continue():
            # If human hit max_moves and bot just equalized max_moves, conclude immediately.
            # If human busted early while bot is still behind and alive, fast-forward bot
            # within a 35ms budget until it overtakes human, busts, or hits max_moves.
            ff_deadline = time.monotonic() + 0.035
            ff_cap = 200
            while (
                self._bot_can_continue()
                and self.bot_score <= self.human_score
                and ff_cap > 0
                and time.monotonic() < ff_deadline
            ):
                if self.max_moves > 0 and self._bot_moves >= self.max_moves:
                    break
                extra = self._execute_single_bot_slide(level, fast_only=True)
                if extra is None:
                    break
                ff_cap -= 1

            reason = (
                f"双方已完成 {self.max_moves} 步对决。"
                if self.max_moves > 0
                and self.human_moves >= self.max_moves
                and self._bot_moves >= self.max_moves
                else "对决分出胜负。"
            )
            self._finalize_duel(reason)
        else:
            self.turn = "human"
            dir_cn = _DIR_CN[direction]
            if frost_sent:
                self.summary = (
                    f"星穹对手向{dir_cn}滑动（+{gain} 分），向你的棋盘投下 "
                    f"{len(frost_sent)} 颗冰霜陨石！轮到你操作。"
                )
                fx_type = "bot_frost_attack"
            else:
                self.summary = (
                    f"星穹对手向{dir_cn}滑动（+{gain} 分，当前 {self.bot_score} 分），轮到你操作。"
                )
                fx_type = "bot_slide"
            self.last_fx = {
                "type": fx_type,
                "actor": "bot",
                "direction": direction,
                "score_gain": gain,
                "merges": step_info["merges"],
                "frost_sent": frost_sent,
                "melted": step_info["melted"],
            }
            self._add_event(self.summary)

        return {
            "ok": True,
            "action": "slide",
            "actor": "bot",
            "direction": direction,
            "score_gain": gain,
            "frost_sent": frost_sent,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        del viewer_number, viewer_is_player
        legal_dirs = (
            list(_legal_dirs_for(self.human_board))
            if not self.finished and self.turn == "human" and self._human_can_continue()
            else []
        )
        return {
            "game_type": self.game_type,
            "finished": self.finished,
            "winner": self.winner,
            "draw": self.draw,
            "turn": self.turn,
            "difficulty": self.difficulty,
            "move_count": self.move_count,
            "seq": self.seq,
            "summary": self.summary,
            "events": [dict(ev) for ev in self.events],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "mode": self.mode,
            "max_moves": self.max_moves,
            "human_board": [list(row) for row in self.human_board],
            "human_frost": [dict(f) for f in self.human_frost],
            "human_score": self.human_score,
            "human_max_tile": self.human_max_tile,
            "human_alive": self.human_alive,
            "human_moves": self.human_moves,
            "bot_board": [list(row) for row in self.bot_board],
            "bot_frost": [dict(f) for f in self.bot_frost],
            "bot_score": self.bot_score,
            "bot_max_tile": self.bot_max_tile,
            "bot_alive": self.bot_alive,
            "pending_frost_sent": self.pending_frost_sent,
            "legal_dirs": legal_dirs,
        }

    def public_snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        return self.snapshot(
            viewer_number=viewer_number, viewer_is_player=viewer_is_player
        )
