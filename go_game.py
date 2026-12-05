from __future__ import annotations

import random
import secrets
import time
from typing import Any, Literal

from .gomoku import Difficulty

GoActor = Literal["human", "bot"]
GoWinner = Literal["human", "bot", "draw", ""]
GoColor = Literal[1, 2]

EMPTY = 0
BLACK: GoColor = 1
WHITE: GoColor = 2

VALID_SIZES: frozenset[int] = frozenset({9, 13})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
ORTHO_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIAG_DIRS: tuple[tuple[int, int], ...] = ((-1, -1), (-1, 1), (1, -1), (1, 1))
COL_LABELS: str = "ABCDEFGHJKLMN"  # standard Go skips 'I'

HOSHI_POINTS: dict[int, frozenset[tuple[int, int]]] = {
    9: frozenset({(2, 2), (2, 6), (6, 2), (6, 6), (4, 4)}),
    13: frozenset(
        {
            (3, 3),
            (3, 9),
            (9, 3),
            (9, 9),
            (6, 6),
            (3, 6),
            (6, 3),
            (6, 9),
            (9, 6),
        }
    ),
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _opp_color(color: GoColor) -> GoColor:
    return WHITE if color == BLACK else BLACK


def _coord_label(r: int, c: int, size: int) -> str:
    return f"{COL_LABELS[c]}{size - r}"


class GoGame:
    """9x9 & 13x13 Starlight Go engine with Ko, Chinese Area Scoring, and <80ms tactical AI."""

    game_type: str = "go"

    def __init__(
        self,
        board_size: int = 9,
        side: str = "human_black",
        difficulty: Difficulty = "normal",
        *,
        seed: int | None = None,
    ) -> None:
        if not _is_strict_int(board_size) or board_size not in VALID_SIZES:
            raise ValueError("棋盘尺寸必须是 9 或 13")
        if difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        self.size: int = board_size
        self.komi: float = 5.5 if self.size == 9 else 6.5
        self.difficulty: Difficulty = difficulty
        self._rng = random.Random(seed) if seed is not None else random.Random(
            secrets.randbits(64)
        )

        norm_side = side.strip().lower() if isinstance(side, str) else "human_black"
        if norm_side in {"human_black", "black", "b", "1"}:
            self.human_color: GoColor = BLACK
        elif norm_side in {"human_white", "white", "w", "2"}:
            self.human_color = WHITE
        elif norm_side == "random":
            self.human_color = self._rng.choice((BLACK, WHITE))
        else:
            raise ValueError("执子方必须是 human_black、human_white 或 random")

        self.bot_color: GoColor = _opp_color(self.human_color)
        self.board: list[list[int]] = [
            [EMPTY for _ in range(self.size)] for _ in range(self.size)
        ]
        self.active_color: GoColor = BLACK
        self.captures: dict[str, int] = {"black": 0, "white": 0}
        self.consecutive_passes: int = 0
        self._ko_point: tuple[int, int] | None = None
        self.last_move: dict[str, Any] | None = None

        self.finished: bool = False
        self.winner: GoWinner = ""
        self.draw: bool = False
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._max_moves: int = self.size * self.size * 2

        side_cn = "黑棋" if self.human_color == BLACK else "白棋"
        self.summary: str = (
            f"星穹迷你围棋（{self.size}×{self.size}，贴目 {self.komi}）开局："
            f"你执{side_cn}，黑方先行。"
        )
        self._add_event(self.summary)

    @property
    def turn(self) -> GoActor:
        return "human" if self.active_color == self.human_color else "bot"

    @property
    def ko_point(self) -> list[int] | None:
        return [self._ko_point[0], self._ko_point[1]] if self._ko_point else None

    def summary_text(self) -> str:
        return self.summary

    def _add_event(self, text: str) -> None:
        self.seq += 1
        self.events.append({"seq": self.seq, "text": text})
        if len(self.events) > 48:
            del self.events[:-48]

    def _neighbors(self, r: int, c: int) -> list[tuple[int, int]]:
        size = self.size
        out: list[tuple[int, int]] = []
        if r > 0:
            out.append((r - 1, c))
        if r + 1 < size:
            out.append((r + 1, c))
        if c > 0:
            out.append((r, c - 1))
        if c + 1 < size:
            out.append((r, c + 1))
        return out

    def _group_and_liberties(
        self, r: int, c: int
    ) -> tuple[list[tuple[int, int]], set[tuple[int, int]]]:
        board = self.board
        size = self.size
        color = board[r][c]
        stones: list[tuple[int, int]] = []
        liberties: set[tuple[int, int]] = set()
        visited: set[tuple[int, int]] = {(r, c)}
        stack: list[tuple[int, int]] = [(r, c)]

        while stack:
            cr, cc = stack.pop()
            stones.append((cr, cc))
            if cr > 0:
                v = board[cr - 1][cc]
                if v == EMPTY:
                    liberties.add((cr - 1, cc))
                elif v == color and (cr - 1, cc) not in visited:
                    visited.add((cr - 1, cc))
                    stack.append((cr - 1, cc))
            if cr + 1 < size:
                v = board[cr + 1][cc]
                if v == EMPTY:
                    liberties.add((cr + 1, cc))
                elif v == color and (cr + 1, cc) not in visited:
                    visited.add((cr + 1, cc))
                    stack.append((cr + 1, cc))
            if cc > 0:
                v = board[cr][cc - 1]
                if v == EMPTY:
                    liberties.add((cr, cc - 1))
                elif v == color and (cr, cc - 1) not in visited:
                    visited.add((cr, cc - 1))
                    stack.append((cr, cc - 1))
            if cc + 1 < size:
                v = board[cr][cc + 1]
                if v == EMPTY:
                    liberties.add((cr, cc + 1))
                elif v == color and (cr, cc + 1) not in visited:
                    visited.add((cr, cc + 1))
                    stack.append((cr, cc + 1))

        return stones, liberties

    def _analyze_board_groups(
        self,
    ) -> tuple[list[list[int]], list[int], list[int], list[set[tuple[int, int]]]]:
        """Precompute group IDs, colors, sizes, and liberty sets in one O(N^2) pass."""
        size = self.size
        board = self.board
        gid_grid = [[-1] * size for _ in range(size)]
        g_colors: list[int] = []
        g_sizes: list[int] = []
        g_libs: list[set[tuple[int, int]]] = []

        for r in range(size):
            for c in range(size):
                color = board[r][c]
                if color == EMPTY or gid_grid[r][c] != -1:
                    continue
                gid = len(g_colors)
                g_colors.append(color)
                libs: set[tuple[int, int]] = set()
                stack = [(r, c)]
                gid_grid[r][c] = gid
                count = 0
                while stack:
                    cr, cc = stack.pop()
                    count += 1
                    for nr, nc in self._neighbors(cr, cc):
                        v = board[nr][nc]
                        if v == EMPTY:
                            libs.add((nr, nc))
                        elif v == color and gid_grid[nr][nc] == -1:
                            gid_grid[nr][nc] = gid
                            stack.append((nr, nc))
                g_sizes.append(count)
                g_libs.append(libs)

        return gid_grid, g_colors, g_sizes, g_libs

    def _is_legal_point(self, r: int, c: int, color: GoColor) -> bool:
        if not (0 <= r < self.size and 0 <= c < self.size):
            return False
        if self.board[r][c] != EMPTY:
            return False
        if self._ko_point is not None and self._ko_point == (r, c):
            return False

        opp = _opp_color(color)
        # Fast check: any empty neighbor guarantees >=1 liberty
        for nr, nc in self._neighbors(r, c):
            if self.board[nr][nc] == EMPTY:
                return True

        # Temporarily place stone to test captures and own liberties
        self.board[r][c] = color
        legal = False
        checked_enemy: set[tuple[int, int]] = set()
        for nr, nc in self._neighbors(r, c):
            if self.board[nr][nc] == opp and (nr, nc) not in checked_enemy:
                stones, libs = self._group_and_liberties(nr, nc)
                checked_enemy.update(stones)
                if not libs:
                    legal = True
                    break
        if not legal:
            _own_stones, own_libs = self._group_and_liberties(r, c)
            legal = len(own_libs) > 0
        self.board[r][c] = EMPTY
        return legal

    def _all_legal_points(self, color: GoColor) -> list[list[int]]:
        gid_grid, _g_colors, _g_sizes, g_libs = self._analyze_board_groups()
        opp = _opp_color(color)
        board = self.board
        size = self.size
        ko = self._ko_point
        points: list[list[int]] = []

        for r in range(size):
            for c in range(size):
                if board[r][c] != EMPTY:
                    continue
                if ko is not None and ko == (r, c):
                    continue
                is_legal = False
                for nr, nc in self._neighbors(r, c):
                    v = board[nr][nc]
                    if v == EMPTY:
                        is_legal = True
                        break
                    gid = gid_grid[nr][nc]
                    if v == opp and len(g_libs[gid]) == 1:
                        is_legal = True
                        break
                    if v == color and len(g_libs[gid]) > 1:
                        is_legal = True
                        break
                if is_legal:
                    points.append([r, c])
        return points

    def compute_territory(self) -> dict[str, Any]:
        """Compute exact enclosed Chinese territory & live area score."""
        size = self.size
        board = self.board
        black_stones = 0
        white_stones = 0
        for r in range(size):
            row = board[r]
            for c in range(size):
                v = row[c]
                if v == BLACK:
                    black_stones += 1
                elif v == WHITE:
                    white_stones += 1

        black_terr: list[list[int]] = []
        white_terr: list[list[int]] = []
        visited = [[False] * size for _ in range(size)]

        for r in range(size):
            for c in range(size):
                if board[r][c] != EMPTY or visited[r][c]:
                    continue
                region: list[list[int]] = []
                borders: set[int] = set()
                stack = [(r, c)]
                visited[r][c] = True
                while stack:
                    cr, cc = stack.pop()
                    region.append([cr, cc])
                    for nr, nc in self._neighbors(cr, cc):
                        v = board[nr][nc]
                        if v == EMPTY:
                            if not visited[nr][nc]:
                                visited[nr][nc] = True
                                stack.append((nr, nc))
                        else:
                            borders.add(v)
                if borders == {BLACK}:
                    black_terr.extend(region)
                elif borders == {WHITE}:
                    white_terr.extend(region)

        black_score = float(black_stones + len(black_terr))
        white_score = float(white_stones + len(white_terr)) + self.komi
        return {
            "black": black_terr,
            "white": white_terr,
            "black_score": black_score,
            "white_score": white_score,
        }

    def _finish_by_scoring(self, reason: str) -> None:
        terr = self.compute_territory()
        bs = terr["black_score"]
        ws = terr["white_score"]
        self.finished = True
        if bs > ws:
            win_color: GoColor = BLACK
            self.winner = "human" if self.human_color == BLACK else "bot"
            self.draw = False
            diff = bs - ws
            win_cn = f"黑胜 {diff:.1f} 目"
        elif ws > bs:
            win_color = WHITE
            self.winner = "human" if self.human_color == WHITE else "bot"
            self.draw = False
            diff = ws - bs
            win_cn = f"白胜 {diff:.1f} 目"
        else:
            win_color = BLACK
            self.winner = "draw"
            self.draw = True
            win_cn = "平局"

        winner_actor_cn = (
            "你获胜！"
            if self.winner == "human"
            else "星穹对手获胜！"
            if self.winner == "bot"
            else "双方战平！"
        )
        self.summary = (
            f"{reason}，中国规则数子结算：黑 {bs:.1f} 目 vs 白 {ws:.1f} 目（{win_cn}），"
            f"{winner_actor_cn}"
        )
        self.last_fx = {
            "type": "score_finish",
            "winner": self.winner,
            "win_color": win_color,
            "black_score": bs,
            "white_score": ws,
        }
        self._add_event(self.summary)

    def _commit_place(self, r: int, c: int, actor: GoActor) -> dict[str, Any]:
        color = self.active_color
        opp = _opp_color(color)
        self.board[r][c] = color

        captured_list: list[tuple[int, int]] = []
        checked_enemy: set[tuple[int, int]] = set()
        for nr, nc in self._neighbors(r, c):
            if self.board[nr][nc] == opp and (nr, nc) not in checked_enemy:
                stones, libs = self._group_and_liberties(nr, nc)
                checked_enemy.update(stones)
                if not libs:
                    for sr, sc in stones:
                        self.board[sr][sc] = EMPTY
                        captured_list.append((sr, sc))

        own_stones, own_libs = self._group_and_liberties(r, c)
        if not own_libs:
            # Rollback suicide defensively
            self.board[r][c] = EMPTY
            for sr, sc in captured_list:
                self.board[sr][sc] = opp
            raise ValueError("禁着点：不可自杀落子")

        # Update simple Ko point
        if (
            len(captured_list) == 1
            and len(own_stones) == 1
            and len(own_libs) == 1
        ):
            self._ko_point = captured_list[0]
        else:
            self._ko_point = None

        if captured_list:
            cap_key = "black" if color == BLACK else "white"
            self.captures[cap_key] += len(captured_list)

        self.consecutive_passes = 0
        self.move_count += 1
        cap_coords = [[sr, sc] for sr, sc in captured_list]
        self.last_move = {
            "r": r,
            "c": c,
            "pass": False,
            "color": color,
            "captured": cap_coords,
        }
        self.active_color = opp

        coord_str = _coord_label(r, c, self.size)
        actor_cn = "你" if actor == "human" else "星穹对手"
        if self.move_count >= self._max_moves:
            self._finish_by_scoring("达到最大手数")
        else:
            if captured_list:
                self.summary = (
                    f"{actor_cn}落子 {coord_str}，提掉对方 {len(captured_list)} 子！"
                )
                fx_type = "capture"
            else:
                next_cn = "轮到你落子" if self.turn == "human" else "轮到对手落子"
                self.summary = f"{actor_cn}落子 {coord_str}，{next_cn}。"
                fx_type = "place"
            self.last_fx = {
                "type": fx_type,
                "actor": actor,
                "r": r,
                "c": c,
                "color": color,
                "captured": cap_coords,
            }
            self._add_event(self.summary)

        return {
            "ok": True,
            "action": "place",
            "actor": actor,
            "row": r,
            "col": c,
            "color": color,
            "captured": cap_coords,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def _commit_pass(self, actor: GoActor) -> dict[str, Any]:
        color = self.active_color
        self.consecutive_passes += 1
        self._ko_point = None
        self.move_count += 1
        self.last_move = {
            "r": -1,
            "c": -1,
            "pass": True,
            "color": color,
            "captured": [],
        }
        self.active_color = _opp_color(color)

        actor_cn = "你" if actor == "human" else "星穹对手"
        if self.consecutive_passes >= 2:
            self._finish_by_scoring("双方连续停一手")
        else:
            next_cn = "轮到你行棋" if self.turn == "human" else "轮到对手行棋"
            self.summary = f"{actor_cn}选择停一手（Pass），{next_cn}。"
            self.last_fx = {"type": "pass", "actor": actor, "color": color}
            self._add_event(self.summary)

        return {
            "ok": True,
            "action": "pass",
            "actor": actor,
            "color": color,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def apply_human_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已经结束")
        if not payload or not hasattr(payload, "get"):
            raise ValueError("无效的操作请求")

        action = str(payload.get("action", "")).strip().lower()
        if action == "resign":
            self.finished = True
            self.winner = "bot"
            self.draw = False
            self.summary = "你选择投子认负，星穹对手中盘获胜。"
            self.last_fx = {"type": "resign", "actor": "human"}
            self._add_event(self.summary)
            return {
                "ok": True,
                "action": "resign",
                "finished": True,
                "winner": "bot",
                "seq": self.seq,
            }

        if self.turn != "human":
            raise ValueError("现在还没有轮到你落子")

        if action == "pass":
            return self._commit_pass("human")

        if action != "place":
            raise ValueError(f"不支持的围棋操作：{action}")

        row = payload.get("row")
        col = payload.get("col")
        if not (_is_strict_int(row) and _is_strict_int(col)):
            raise ValueError("落子坐标必须是整数")
        assert isinstance(row, int) and isinstance(col, int)
        if not (0 <= row < self.size and 0 <= col < self.size):
            raise ValueError("落子位置超出棋盘范围")
        if self.board[row][col] != EMPTY:
            raise ValueError("这个交叉点已经有棋子了")
        if self._ko_point is not None and self._ko_point == (row, col):
            raise ValueError("打劫禁着点：下一手不可立即提回")
        if not self._is_legal_point(row, col, self.human_color):
            raise ValueError("禁着点：不可自杀落子")

        return self._commit_place(row, col, "human")

    def _is_true_eye(self, r: int, c: int, color: GoColor) -> bool:
        board = self.board
        size = self.size
        for nr, nc in self._neighbors(r, c):
            if board[nr][nc] != color:
                return False

        diags = 0
        non_friendly_diags = 0
        for dr, dc in DIAG_DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < size and 0 <= nc < size:
                diags += 1
                if board[nr][nc] != color:
                    non_friendly_diags += 1
        if diags == 4:
            return non_friendly_diags <= 1
        return non_friendly_diags == 0

    def _score_candidate_moves(
        self, color: GoColor
    ) -> list[tuple[float, tuple[int, int]]]:
        size = self.size
        board = self.board
        opp = _opp_color(color)
        ko = self._ko_point
        gid_grid, _g_colors, g_sizes, g_libs = self._analyze_board_groups()
        hoshi = HOSHI_POINTS[size]
        last_pt: tuple[int, int] | None = None
        if self.last_move and not self.last_move.get("pass"):
            last_pt = (int(self.last_move["r"]), int(self.last_move["c"]))

        # Identify points already strictly inside settled territory
        terr = self.compute_territory()
        own_terr_set = {
            (pt[0], pt[1])
            for pt in (terr["black"] if color == BLACK else terr["white"])
        }
        opp_terr_set = {
            (pt[0], pt[1])
            for pt in (terr["white"] if color == BLACK else terr["black"])
        }
        board_stones = sum(
            1 for r in range(size) for c in range(size) if board[r][c] != EMPTY
        )
        early_phase = board_stones < (size * size) // 4

        scored: list[tuple[float, tuple[int, int]]] = []
        for r in range(size):
            for c in range(size):
                if board[r][c] != EMPTY:
                    continue
                if ko is not None and ko == (r, c):
                    continue

                empty_nbs: list[tuple[int, int]] = []
                adj_enemy: set[int] = set()
                adj_friend: set[int] = set()
                for nr, nc in self._neighbors(r, c):
                    v = board[nr][nc]
                    if v == EMPTY:
                        empty_nbs.append((nr, nc))
                    elif v == opp:
                        adj_enemy.add(gid_grid[nr][nc])
                    else:
                        adj_friend.add(gid_grid[nr][nc])

                captured_groups = [g for g in adj_enemy if len(g_libs[g]) == 1]
                captured_stones = sum(g_sizes[g] for g in captured_groups)

                # Approximate resulting liberties of our group
                res_libs: set[tuple[int, int]] = set(empty_nbs)
                for fg in adj_friend:
                    res_libs.update(g_libs[fg])
                res_libs.discard((r, c))
                if captured_stones > 0:
                    # Captured adjacent stones immediately become liberties
                    for nr, nc in self._neighbors(r, c):
                        if board[nr][nc] == opp and gid_grid[nr][nc] in captured_groups:
                            res_libs.add((nr, nc))

                # Suicide check
                if not res_libs and captured_stones == 0:
                    continue

                # Never fill our own true eye unless capturing an enemy
                if captured_stones == 0 and self._is_true_eye(r, c, color):
                    continue

                score = 0.0

                # 1. Capturing enemy stones
                if captured_stones > 0:
                    score += 140.0 + captured_stones * 115.0

                # 2. Saving friendly groups in atari
                saved_stones = 0
                for fg in adj_friend:
                    if len(g_libs[fg]) == 1:
                        saved_stones += g_sizes[fg]
                if saved_stones > 0:
                    if len(res_libs) >= 2:
                        score += 110.0 + saved_stones * 90.0
                    elif captured_stones == 0:
                        score -= 60.0  # futile extension into immediate recapture

                # 3. Putting enemy groups into atari (or reducing liberties)
                atari_stones = 0
                for eg in adj_enemy:
                    elib = len(g_libs[eg])
                    if elib == 2:
                        atari_stones += g_sizes[eg]
                    elif elib == 3:
                        score += 14.0 + g_sizes[eg] * 3.0
                if atari_stones > 0 and len(res_libs) >= 2:
                    score += 62.0 + atari_stones * 32.0

                # 4. Self-atari penalty
                if len(res_libs) == 1 and captured_stones == 0:
                    own_sz = 1 + sum(g_sizes[fg] for fg in adj_friend)
                    score -= 95.0 + own_sz * 38.0

                # 5. Connecting friendly groups / cutting enemy groups
                if len(adj_friend) >= 2:
                    score += 24.0 * (len(adj_friend) - 1)
                if len(adj_enemy) >= 2 and len(res_libs) >= 2:
                    score += 26.0 * (len(adj_enemy) - 1)

                # 6. Already-owned territory avoidance (don't waste moves inside safe own territory)
                if (r, c) in own_terr_set and captured_stones == 0 and saved_stones == 0:
                    score -= 68.0
                if (r, c) in opp_terr_set and captured_stones == 0 and len(res_libs) <= 2:
                    score -= 35.0

                # 7. Opening & shape heuristics (hoshi, 3rd/4th line, avoid 1st line early)
                edge_dist = min(r, c, size - 1 - r, size - 1 - c)
                if (r, c) in hoshi and early_phase:
                    score += 34.0
                if edge_dist == 0:
                    if captured_stones == 0 and saved_stones == 0 and atari_stones == 0:
                        score -= 18.0 if early_phase else 4.0
                elif edge_dist in (2, 3):
                    score += 16.0 if early_phase else 6.0
                elif edge_dist == 1:
                    score += 4.0

                # Diagonal shape & local response near opponent's last move
                diag_enemy = 0
                diag_friend = 0
                for dr, dc in DIAG_DIRS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < size and 0 <= nc < size:
                        dv = board[nr][nc]
                        if dv == opp:
                            diag_enemy += 1
                        elif dv == color:
                            diag_friend += 1
                score += diag_enemy * 5.0 + diag_friend * 4.5
                score += min(len(res_libs), 4) * 5.5

                if last_pt is not None:
                    dist = abs(r - last_pt[0]) + abs(c - last_pt[1])
                    if 1 <= dist <= 3:
                        score += (4 - dist) * 6.5

                scored.append((score, (r, c)))

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored

    def _one_ply_tactical_penalty(
        self, r: int, c: int, bot_color: GoColor
    ) -> float:
        """Simulate placing at (r,c) and check if opponent can immediately capture our group."""
        opp = _opp_color(bot_color)
        saved_board = [row[:] for row in self.board]
        self.board[r][c] = bot_color

        for nr, nc in self._neighbors(r, c):
            if self.board[nr][nc] == opp:
                stones, libs = self._group_and_liberties(nr, nc)
                if not libs:
                    for sr, sc in stones:
                        self.board[sr][sc] = EMPTY

        own_stones, own_libs = self._group_and_liberties(r, c)
        penalty = 0.0
        if len(own_libs) == 1:
            # Opponent can immediately capture this group unless it's Ko
            penalty = 110.0 + len(own_stones) * 65.0
        elif len(own_libs) == 2:
            # Mild caution if adjacent to stronger enemy presence
            adj_opp_cnt = sum(
                1 for nr, nc in self._neighbors(r, c) if self.board[nr][nc] == opp
            )
            if adj_opp_cnt >= 2:
                penalty = 12.0

        self.board = saved_board
        return penalty

    def step_bot(self, difficulty: Difficulty | None = None) -> dict[str, Any] | None:
        if self.finished or self.turn != "bot":
            return None
        level = difficulty if difficulty is not None else self.difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        bot_color = self.bot_color
        terr = self.compute_territory()
        bot_score = terr["black_score"] if bot_color == BLACK else terr["white_score"]
        human_score = terr["white_score"] if bot_color == BLACK else terr["black_score"]

        # If human passed and bot is already winning, pass to close cleanly
        if self.consecutive_passes >= 1 and bot_score > human_score:
            return self._commit_pass("bot")

        candidates = self._score_candidate_moves(bot_color)
        if not candidates:
            return self._commit_pass("bot")

        top_score = candidates[0][0]
        # Pass if human already passed and no meaningful positive move exists,
        # or late game when only negative/dame moves remain.
        if self.consecutive_passes >= 1 and top_score < 22.0:
            return self._commit_pass("bot")
        if self.move_count >= (self.size * self.size) // 2 and top_score < 6.0:
            return self._commit_pass("bot")

        if level == "easy":
            pool = [item for item in candidates[:6] if item[0] >= top_score - 35.0]
            if not pool:
                pool = candidates[:1]
            weights = [len(pool) - i for i in range(len(pool))]
            chosen = self._rng.choices(
                [pt for _s, pt in pool], weights=weights, k=1
            )[0]
            return self._commit_place(chosen[0], chosen[1], "bot")

        if level == "normal":
            near = [pt for val, pt in candidates[:4] if val >= top_score - 12.0]
            chosen = self._rng.choice(near) if near else candidates[0][1]
            return self._commit_place(chosen[0], chosen[1], "bot")

        # Hard: refine top 10 moves with fast 1-ply tactical verification under 45ms cap
        deadline = time.monotonic() + 0.045
        best_pt = candidates[0][1]
        best_val = -1e9
        for idx, (base_score, pt) in enumerate(candidates[:10]):
            if idx >= 3 and time.monotonic() >= deadline:
                break
            penalty = self._one_ply_tactical_penalty(pt[0], pt[1], bot_color)
            val = base_score - penalty
            if val > best_val:
                best_val = val
                best_pt = pt

        if self.consecutive_passes >= 1 and best_val < 18.0:
            return self._commit_pass("bot")
        return self._commit_place(best_pt[0], best_pt[1], "bot")

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        del viewer_number, viewer_is_player
        legal_pts = (
            self._all_legal_points(self.human_color)
            if not self.finished and self.turn == "human"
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
            "size": self.size,
            "komi": self.komi,
            "board": [list(row) for row in self.board],
            "human_color": self.human_color,
            "bot_color": self.bot_color,
            "active_color": self.active_color,
            "captures": dict(self.captures),
            "consecutive_passes": self.consecutive_passes,
            "ko_point": self.ko_point,
            "last_move": dict(self.last_move) if self.last_move is not None else None,
            "legal_points": legal_pts,
            "territory": self.compute_territory(),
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
