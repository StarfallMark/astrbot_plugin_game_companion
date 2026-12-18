from __future__ import annotations

import random
from collections import deque
from collections.abc import Mapping
from typing import Any

from .base import is_strict_int as _is_strict_int
from .base import normalize_difficulty as _normalize_difficulty

GAME_TYPE = "quoridor"
GAME_KIND = "duel"
TITLE_ZH = "步步为营"
MIN_PLAYERS = 1
MAX_PLAYERS = 2
DEFAULT_PLAYERS = 2

BOARD_SIZE = 9
WALL_GRID_SIZE = BOARD_SIZE - 1  # 8 (junctions 0..7 x 0..7)
INITIAL_WALLS = 10
MAX_EVENTS = 60
MAX_MOVES = 240

ORTHO_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

GOAL_ROWS: dict[str, int] = {"human": 0, "bot": 8}
START_POSITIONS: dict[str, tuple[int, int]] = {"human": (8, 4), "bot": (0, 4)}


def _canon_edge(
    a: tuple[int, int], b: tuple[int, int]
) -> tuple[tuple[int, int], tuple[int, int]]:
    return (a, b) if a <= b else (b, a)


def _wall_blocked_edges(
    orientation: str, wr: int, wc: int
) -> tuple[
    tuple[tuple[int, int], tuple[int, int]],
    tuple[tuple[int, int], tuple[int, int]],
]:
    if orientation == "H":
        return (
            ((wr, wc), (wr + 1, wc)),
            ((wr, wc + 1), (wr + 1, wc + 1)),
        )
    return (
        ((wr, wc), (wr, wc + 1)),
        ((wr + 1, wc), (wr + 1, wc + 1)),
    )


def _is_step_blocked(
    r1: int,
    c1: int,
    r2: int,
    c2: int,
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> bool:
    """Return True iff a wall sits directly between orthogonally adjacent cells."""
    if r1 == r2:
        c = min(c1, c2)
        return (r1, c) in v_walls or (r1 - 1, c) in v_walls
    r = min(r1, r2)
    return (r, c1) in h_walls or (r, c1 - 1) in h_walls


def _wall_geometry_valid(
    orientation: str,
    wr: int,
    wc: int,
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> bool:
    if orientation not in ("H", "V"):
        return False
    if not (0 <= wr < WALL_GRID_SIZE and 0 <= wc < WALL_GRID_SIZE):
        return False
    # Forbid exact overlap and H/V crossing at same junction
    if (wr, wc) in h_walls or (wr, wc) in v_walls:
        return False
    if orientation == "H":
        if (wr, wc - 1) in h_walls or (wr, wc + 1) in h_walls:
            return False
    else:
        if (wr - 1, wc) in v_walls or (wr + 1, wc) in v_walls:
            return False
    return True


def _shortest_path_dist(
    start: tuple[int, int],
    goal_row: int,
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> int | None:
    """Exact BFS shortest path distance from `start` to any cell in `goal_row`."""
    if start[0] == goal_row:
        return 0
    visited = [[False] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    sr, sc = start
    visited[sr][sc] = True
    queue: deque[tuple[int, int, int]] = deque([(sr, sc, 0)])

    while queue:
        r, c, dist = queue.popleft()
        nd = dist + 1
        # North
        if (
            r > 0
            and not visited[r - 1][c]
            and (r - 1, c) not in h_walls
            and (r - 1, c - 1) not in h_walls
        ):
            if r - 1 == goal_row:
                return nd
            visited[r - 1][c] = True
            queue.append((r - 1, c, nd))
        # South
        if (
            r + 1 < BOARD_SIZE
            and not visited[r + 1][c]
            and (r, c) not in h_walls
            and (r, c - 1) not in h_walls
        ):
            if r + 1 == goal_row:
                return nd
            visited[r + 1][c] = True
            queue.append((r + 1, c, nd))
        # West
        if (
            c > 0
            and not visited[r][c - 1]
            and (r, c - 1) not in v_walls
            and (r - 1, c - 1) not in v_walls
        ):
            visited[r][c - 1] = True
            queue.append((r, c - 1, nd))
        # East
        if (
            c + 1 < BOARD_SIZE
            and not visited[r][c + 1]
            and (r, c) not in v_walls
            and (r - 1, c) not in v_walls
        ):
            visited[r][c + 1] = True
            queue.append((r, c + 1, nd))
    return None


def _shortest_path_with_edges(
    start: tuple[int, int],
    goal_row: int,
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> tuple[int | None, set[tuple[tuple[int, int], tuple[int, int]]]]:
    """Return (dist, edge_set) for one shortest path to `goal_row`."""
    if start[0] == goal_row:
        return 0, set()
    parent: dict[tuple[int, int], tuple[int, int]] = {}
    visited = [[False] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    sr, sc = start
    visited[sr][sc] = True
    queue: deque[tuple[int, int, int]] = deque([(sr, sc, 0)])
    goal_cell: tuple[int, int] | None = None
    found_dist: int | None = None

    while queue:
        r, c, dist = queue.popleft()
        nd = dist + 1
        for dr, dc in ORTHO_DIRS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE):
                continue
            if visited[nr][nc]:
                continue
            if _is_step_blocked(r, c, nr, nc, h_walls, v_walls):
                continue
            visited[nr][nc] = True
            parent[(nr, nc)] = (r, c)
            if nr == goal_row:
                goal_cell = (nr, nc)
                found_dist = nd
                queue.clear()
                break
            queue.append((nr, nc, nd))

    if goal_cell is None or found_dist is None:
        return None, set()

    edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    cur = goal_cell
    while cur != start:
        prev = parent[cur]
        edges.add(_canon_edge(prev, cur))
        cur = prev
    return found_dist, edges


def _legal_pawn_moves(
    my_pos: tuple[int, int],
    opp_pos: tuple[int, int],
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Exact Quoridor pawn moves: orthogonal step, straight jump, or diagonal
    side-step jump ONLY when straight jump is blocked by wall or board edge."""
    r, c = my_pos
    moves: list[tuple[int, int]] = []
    for dr, dc in ORTHO_DIRS:
        nr, nc = r + dr, c + dc
        if not (0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE):
            continue
        if _is_step_blocked(r, c, nr, nc, h_walls, v_walls):
            continue
        if (nr, nc) != opp_pos:
            moves.append((nr, nc))
            continue

        # Opponent is orthogonally adjacent with no wall between us
        jr, jc = nr + dr, nc + dc
        straight_open = (
            0 <= jr < BOARD_SIZE
            and 0 <= jc < BOARD_SIZE
            and not _is_step_blocked(nr, nc, jr, jc, h_walls, v_walls)
        )
        if straight_open:
            moves.append((jr, jc))
        else:
            # Diagonal side-step jumps ONLY when straight jump is blocked
            perps = ((0, -1), (0, 1)) if dr != 0 else ((-1, 0), (1, 0))
            for pdr, pdc in perps:
                sr, sc = nr + pdr, nc + pdc
                if (
                    0 <= sr < BOARD_SIZE
                    and 0 <= sc < BOARD_SIZE
                    and not _is_step_blocked(nr, nc, sr, sc, h_walls, v_walls)
                ):
                    moves.append((sr, sc))
    return moves


class QuoridorGame:
    """Authentic 9x9 Quoridor (步步为营) duel engine with BFS wall lock & tactical AI."""

    GAME_TYPE: str = GAME_TYPE
    GAME_KIND: str = GAME_KIND
    TITLE_ZH: str = TITLE_ZH
    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_PLAYERS: int = DEFAULT_PLAYERS
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        _ = mode
        self.game_type: str = GAME_TYPE
        self.difficulty: str = _normalize_difficulty(difficulty)
        self.mode: str = "duel"
        self.seed: int | None = seed
        self._rng: random.Random = random.Random(seed)

        first = str(kwargs.get("first_player") or "").strip().lower()
        side = str(kwargs.get("side") or "").strip().lower()
        self.turn: str = "bot" if (first == "bot" or side == "second") else "human"

        self.pawns: dict[str, tuple[int, int]] = {
            "human": START_POSITIONS["human"],
            "bot": START_POSITIONS["bot"],
        }
        self.walls_left: dict[str, int] = {
            "human": INITIAL_WALLS,
            "bot": INITIAL_WALLS,
        }
        self.h_walls: set[tuple[int, int]] = set()
        self.v_walls: set[tuple[int, int]] = set()
        self._wall_records: list[dict[str, Any]] = []

        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self._seq: int = 0
        self._last_bot_prev_pos: tuple[int, int] | None = None
        self._wall_count_at_last_bot_move: int = 0
        self.last_action: dict[str, Any] | None = None
        self.events: list[dict[str, Any]] = []

        starter = "你" if self.turn == "human" else "星穹对手"
        self.status_text: str = (
            f"步步为营开局（9×9 迷宫，双方各 10 堵星墙）！轮到{starter}行动。"
        )
        self._push_event("start", self.turn, self.status_text)

    # ------------------------------------------------------------------
    # Duel Contract Methods & Helpers
    # ------------------------------------------------------------------

    def is_bot_turn(self) -> bool:
        return not self.finished and self.turn == "bot"

    def _push_event(
        self, kind: str, actor: str | None, text: str, **extra: Any
    ) -> dict[str, Any]:
        self._seq += 1
        ev: dict[str, Any] = {
            "seq": self._seq,
            "kind": kind,
            "actor": actor,
            "text": text,
            **extra,
        }
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]
        return ev

    def get_legal_pawn_moves(self, actor_id: str | None = None) -> list[tuple[int, int]]:
        actor = self.turn if actor_id is None else str(actor_id).strip().lower()
        if actor not in ("human", "bot"):
            raise ValueError(f"未知行动方：{actor_id}")
        opp = "bot" if actor == "human" else "human"
        return _legal_pawn_moves(
            self.pawns[actor], self.pawns[opp], self.h_walls, self.v_walls
        )

    def _can_place_wall_fast(
        self,
        orientation: str,
        wr: int,
        wc: int,
        human_edges: set[tuple[tuple[int, int], tuple[int, int]]] | None = None,
        bot_edges: set[tuple[tuple[int, int], tuple[int, int]]] | None = None,
    ) -> tuple[bool, str]:
        if not _wall_geometry_valid(orientation, wr, wc, self.h_walls, self.v_walls):
            if orientation not in ("H", "V"):
                return False, "墙体方向必须是 H（横向）或 V（纵向）"
            if not (0 <= wr < WALL_GRID_SIZE and 0 <= wc < WALL_GRID_SIZE):
                return False, "墙体坐标必须在 0..7 × 0..7 范围内"
            if (wr, wc) in self.h_walls or (wr, wc) in self.v_walls:
                return False, "该交点已存在墙体，不可重叠或交叉"
            return False, "新墙体与已有相邻墙体发生重叠"

        e1, e2 = _wall_blocked_edges(orientation, wr, wc)
        need_h = human_edges is None or e1 in human_edges or e2 in human_edges
        need_b = bot_edges is None or e1 in bot_edges or e2 in bot_edges
        if not need_h and not need_b:
            return True, ""

        target_set = self.h_walls if orientation == "H" else self.v_walls
        target_set.add((wr, wc))
        try:
            if (
                need_h
                and _shortest_path_dist(
                    self.pawns["human"], GOAL_ROWS["human"], self.h_walls, self.v_walls
                )
                is None
            ):
                return False, "不可完全封死己方或对手通往终点的路径"
            if (
                need_b
                and _shortest_path_dist(
                    self.pawns["bot"], GOAL_ROWS["bot"], self.h_walls, self.v_walls
                )
                is None
            ):
                return False, "不可完全封死己方或对手通往终点的路径"
        finally:
            target_set.remove((wr, wc))
        return True, ""

    def is_valid_wall(
        self, orientation: str, row: int, col: int, actor_id: str | None = None
    ) -> tuple[bool, str]:
        orient = str(orientation or "").strip().upper()
        if not (_is_strict_int(row) and _is_strict_int(col)):
            return False, "墙体坐标必须为整数"
        if actor_id is not None:
            actor = str(actor_id).strip().lower()
            if actor in self.walls_left and self.walls_left[actor] <= 0:
                return False, "剩余墙体数量不足"
        return self._can_place_wall_fast(orient, int(row), int(col))

    def get_legal_walls(self, actor_id: str | None = None) -> list[dict[str, Any]]:
        actor = self.turn if actor_id is None else str(actor_id).strip().lower()
        if self.finished or self.walls_left.get(actor, 0) <= 0:
            return []
        _, h_edges = _shortest_path_with_edges(
            self.pawns["human"], GOAL_ROWS["human"], self.h_walls, self.v_walls
        )
        _, b_edges = _shortest_path_with_edges(
            self.pawns["bot"], GOAL_ROWS["bot"], self.h_walls, self.v_walls
        )
        valid: list[dict[str, Any]] = []
        for orient in ("H", "V"):
            for wr in range(WALL_GRID_SIZE):
                for wc in range(WALL_GRID_SIZE):
                    ok, _ = self._can_place_wall_fast(
                        orient, wr, wc, human_edges=h_edges, bot_edges=b_edges
                    )
                    if ok:
                        valid.append({"orientation": orient, "row": wr, "col": wc})
        return valid

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _parse_move_target(self, payload: Mapping[str, Any]) -> tuple[int, int]:
        to = payload.get("to")
        if isinstance(to, (list, tuple)) and len(to) == 2:
            r, c = to[0], to[1]
        else:
            r = payload.get("row", payload.get("r"))
            c = payload.get("col", payload.get("c"))
        if not (_is_strict_int(r) and _is_strict_int(c)):
            raise ValueError("落子坐标 row/col 必须为整数")
        return (int(r), int(c))

    def _parse_wall_payload(self, payload: Mapping[str, Any]) -> tuple[str, int, int]:
        raw_orient = (
            payload.get("orientation")
            or payload.get("orient")
            or payload.get("dir")
            or payload.get("kind")
            or ""
        )
        orient = str(raw_orient).strip().upper()
        if orient in ("HORIZONTAL", "HORIZ"):
            orient = "H"
        elif orient in ("VERTICAL", "VERT"):
            orient = "V"
        pos = payload.get("pos")
        if isinstance(pos, (list, tuple)) and len(pos) == 2:
            wr, wc = pos[0], pos[1]
        else:
            wr = payload.get("row", payload.get("wr", payload.get("r")))
            wc = payload.get("col", payload.get("wc", payload.get("c")))
        if not (_is_strict_int(wr) and _is_strict_int(wc)):
            raise ValueError("墙体坐标 row/col 必须为整数")
        return orient, int(wr), int(wc)

    def _finish(self, winner: str, message: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [] if winner == "draw" else [winner]
        self.status_text = message
        self._push_event(
            "finish",
            None if winner == "draw" else winner,
            message,
            winner=winner,
        )

    def _check_move_cap(self) -> bool:
        if self.move_count < MAX_MOVES:
            return False
        dh = _shortest_path_dist(
            self.pawns["human"], GOAL_ROWS["human"], self.h_walls, self.v_walls
        )
        db = _shortest_path_dist(
            self.pawns["bot"], GOAL_ROWS["bot"], self.h_walls, self.v_walls
        )
        dh_val = dh if dh is not None else 999
        db_val = db if db is not None else 999
        if dh_val < db_val:
            self._finish("human", "达到最大回合数，按距终点最短路径结算，你获胜！")
        elif db_val < dh_val:
            self._finish("bot", "达到最大回合数，按距终点最短路径结算，星穹对手获胜！")
        else:
            self._finish("draw", "达到最大回合数且双方距终点步数相同，判为平局！")
        return True

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004
        if self.finished:
            raise ValueError("步步为营对局已结束")

        actor = str(actor_id or "").strip().lower()
        if actor not in ("human", "bot"):
            raise ValueError(f"未知行动方：{actor_id}")

        action = str(payload.get("action") or "").strip().lower()
        if not action:
            if any(k in payload for k in ("orientation", "orient", "wr", "wc")):
                action = "wall"
            else:
                action = "move"

        if action in ("resign", "surrender"):
            winner = "bot" if actor == "human" else "human"
            label = "你" if actor == "human" else "星穹对手"
            win_label = "星穹对手" if winner == "bot" else "你"
            self._finish(winner, f"{label}选择认输，{win_label}赢得步步为营对决！")
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": True,
                "winner": self.winner,
                "turn": self.turn,
                "move_count": self.move_count,
                "status_text": self.status_text,
            }

        if actor != self.turn:
            raise ValueError("当前尚未轮到你行动")

        if action == "move":
            dest = self._parse_move_target(payload)
            return self._execute_pawn_move(actor, dest)
        if action in ("wall", "place_wall"):
            orient, wr, wc = self._parse_wall_payload(payload)
            return self._execute_wall_place(actor, orient, wr, wc)

        raise ValueError(f"不支持的步步为营操作：{action}")

    def _execute_pawn_move(
        self, actor: str, dest: tuple[int, int]
    ) -> dict[str, Any]:
        legal = self.get_legal_pawn_moves(actor)
        if dest not in legal:
            raise ValueError(f"目标格 {list(dest)} 不是合法的移动或跳子落点")

        prev = self.pawns[actor]
        dr = abs(dest[0] - prev[0])
        dc = abs(dest[1] - prev[1])
        if dr + dc == 1:
            jump_kind = None
        elif dr == 2 or dc == 2:
            jump_kind = "straight"
        else:
            jump_kind = "diagonal"

        self.pawns[actor] = dest
        self.move_count += 1
        if actor == "bot":
            self._last_bot_prev_pos = prev
            self._wall_count_at_last_bot_move = len(self._wall_records)

        self.last_action = {
            "action": "move",
            "actor": actor,
            "from": [prev[0], prev[1]],
            "to": [dest[0], dest[1]],
            "jump_kind": jump_kind,
        }

        actor_zh = "你" if actor == "human" else "星穹对手"
        opp = "bot" if actor == "human" else "human"
        opp_zh = "星穹对手" if opp == "bot" else "你"

        if dest[0] == GOAL_ROWS[actor]:
            self._finish(
                actor,
                f"{actor_zh}成功抵达底线 ({dest[0]}, {dest[1]})，赢得步步为营胜利！",
            )
        elif not self._check_move_cap():
            self.turn = opp
            if jump_kind == "diagonal":
                verb = f"斜跳至 ({dest[0]}, {dest[1]})"
            elif jump_kind == "straight":
                verb = f"跃过对手至 ({dest[0]}, {dest[1]})"
            else:
                verb = f"移至 ({dest[0]}, {dest[1]})"
            self.status_text = f"{actor_zh}{verb}，轮到{opp_zh}行动。"
            self._push_event(
                "move",
                actor,
                f"{actor_zh}{verb}",
                from_pos=[prev[0], prev[1]],
                to_pos=[dest[0], dest[1]],
                jump_kind=jump_kind,
            )

        return {
            "ok": True,
            "action": "move",
            "actor": actor,
            "from": [prev[0], prev[1]],
            "to": [dest[0], dest[1]],
            "jump_kind": jump_kind,
            "finished": self.finished,
            "winner": self.winner,
            "turn": self.turn,
            "move_count": self.move_count,
            "status_text": self.status_text,
        }

    def _execute_wall_place(
        self, actor: str, orient: str, wr: int, wc: int
    ) -> dict[str, Any]:
        if self.walls_left[actor] <= 0:
            raise ValueError("你的星墙已全部用完，只能移动棋子")
        ok, err = self._can_place_wall_fast(orient, wr, wc)
        if not ok:
            raise ValueError(err)

        if orient == "H":
            self.h_walls.add((wr, wc))
        else:
            self.v_walls.add((wr, wc))
        self.walls_left[actor] -= 1
        self.move_count += 1
        rec = {"orientation": orient, "row": wr, "col": wc, "owner": actor}
        self._wall_records.append(rec)
        self.last_action = {
            "action": "wall",
            "actor": actor,
            "orientation": orient,
            "row": wr,
            "col": wc,
        }

        actor_zh = "你" if actor == "human" else "星穹对手"
        opp = "bot" if actor == "human" else "human"
        opp_zh = "星穹对手" if opp == "bot" else "你"
        dir_zh = "横墙" if orient == "H" else "竖墙"

        if not self._check_move_cap():
            self.turn = opp
            self.status_text = (
                f"{actor_zh}在 ({wr}, {wc}) 筑起{dir_zh}（余 {self.walls_left[actor]} 墙），"
                f"轮到{opp_zh}行动。"
            )
            self._push_event(
                "wall",
                actor,
                f"{actor_zh}在 ({wr}, {wc}) 放置{dir_zh}",
                orientation=orient,
                row=wr,
                col=wc,
            )

        return {
            "ok": True,
            "action": "wall",
            "actor": actor,
            "orientation": orient,
            "row": wr,
            "col": wc,
            "walls_left": self.walls_left[actor],
            "finished": self.finished,
            "winner": self.winner,
            "turn": self.turn,
            "move_count": self.move_count,
            "status_text": self.status_text,
        }

    # ------------------------------------------------------------------
    # Strategic Shortest-Path Differential + Blocking AI
    # ------------------------------------------------------------------

    def _evaluate_state(
        self,
        human_pos: tuple[int, int],
        bot_pos: tuple[int, int],
        h_walls: set[tuple[int, int]],
        v_walls: set[tuple[int, int]],
        human_walls: int,
        bot_walls: int,
    ) -> float:
        if bot_pos[0] == GOAL_ROWS["bot"]:
            return 100_000.0
        if human_pos[0] == GOAL_ROWS["human"]:
            return -100_000.0

        d_bot = _shortest_path_dist(bot_pos, GOAL_ROWS["bot"], h_walls, v_walls)
        d_hum = _shortest_path_dist(human_pos, GOAL_ROWS["human"], h_walls, v_walls)
        if d_bot is None or d_hum is None:
            return -50_000.0

        # Account for immediate 1-step jump threats by human
        hum_moves = _legal_pawn_moves(human_pos, bot_pos, h_walls, v_walls)
        if any(r == GOAL_ROWS["human"] for r, _ in hum_moves):
            d_hum = 1

        # Race-aware shortest-path differential:
        # When bot is behind (d_bot > d_hum), delaying human is worth more than
        # blindly racing to a certain loss, motivating strategic wall-building.
        if d_bot > d_hum:
            score = d_hum * 17.5 - d_bot * 14.0
        else:
            score = (d_hum - d_bot) * 14.0

        # Extra urgency penalty when human is very close to winning while bot lags
        if d_hum <= 2 and d_bot > d_hum:
            score -= (3 - d_hum) * 6.0

        score += bot_walls * 2.0 - human_walls * 1.35
        score += bot_pos[0] * 0.45 - (8 - human_pos[0]) * 0.35
        score += (4 - abs(bot_pos[1] - 4)) * 0.3
        return score

    def _candidate_walls_for(
        self,
        target_actor: str,
        human_pos: tuple[int, int],
        bot_pos: tuple[int, int],
        h_walls: set[tuple[int, int]],
        v_walls: set[tuple[int, int]],
        limit: int,
    ) -> list[tuple[str, int, int]]:
        """Generate high-relevance legal walls targeting `target_actor`."""
        d_h, h_edges = _shortest_path_with_edges(
            human_pos, GOAL_ROWS["human"], h_walls, v_walls
        )
        d_b, b_edges = _shortest_path_with_edges(
            bot_pos, GOAL_ROWS["bot"], h_walls, v_walls
        )
        if d_h is None or d_b is None:
            return []

        target_pos = human_pos if target_actor == "human" else bot_pos
        target_edges = h_edges if target_actor == "human" else b_edges
        tr, tc = target_pos

        # Collect junction coordinates near target's path, target pawn, or existing walls
        candidate_coords: set[tuple[str, int, int]] = set()
        for u, v in target_edges:
            r1, c1 = u
            r2, c2 = v
            if r1 != r2:
                wr = min(r1, r2)
                for wc in (c1 - 1, c1):
                    if 0 <= wr < WALL_GRID_SIZE and 0 <= wc < WALL_GRID_SIZE:
                        candidate_coords.add(("H", wr, wc))
            else:
                wc = min(c1, c2)
                for wr in (r1 - 1, r1):
                    if 0 <= wr < WALL_GRID_SIZE and 0 <= wc < WALL_GRID_SIZE:
                        candidate_coords.add(("V", wr, wc))

        for dr in range(-2, 2):
            for dc in range(-2, 2):
                wr, wc = tr + dr, tc + dc
                if 0 <= wr < WALL_GRID_SIZE and 0 <= wc < WALL_GRID_SIZE:
                    candidate_coords.add(("H", wr, wc))
                    candidate_coords.add(("V", wr, wc))

        scored: list[tuple[int, str, int, int]] = []
        for orient, wr, wc in candidate_coords:
            if not _wall_geometry_valid(orient, wr, wc, h_walls, v_walls):
                continue
            e1, e2 = _wall_blocked_edges(orient, wr, wc)
            cuts_h = e1 in h_edges or e2 in h_edges
            cuts_b = e1 in b_edges or e2 in b_edges

            target_set = h_walls if orient == "H" else v_walls
            target_set.add((wr, wc))
            try:
                nd_h = (
                    _shortest_path_dist(human_pos, GOAL_ROWS["human"], h_walls, v_walls)
                    if cuts_h
                    else d_h
                )
                if nd_h is None:
                    continue
                nd_b = (
                    _shortest_path_dist(bot_pos, GOAL_ROWS["bot"], h_walls, v_walls)
                    if cuts_b
                    else d_b
                )
                if nd_b is None:
                    continue
            finally:
                target_set.remove((wr, wc))

            if target_actor == "human":
                gain = (nd_h - d_h) - (nd_b - d_b)
            else:
                gain = (nd_b - d_b) - (nd_h - d_h)

            if gain > 0:
                scored.append((gain, orient, wr, wc))

        scored.sort(key=lambda item: (item[0], -abs(item[2] - tr) - abs(item[3] - tc)), reverse=True)
        return [(o, wr, wc) for _, o, wr, wc in scored[:limit]]

    def _human_best_reply_score(
        self,
        human_pos: tuple[int, int],
        bot_pos: tuple[int, int],
        h_walls: set[tuple[int, int]],
        v_walls: set[tuple[int, int]],
        human_walls: int,
        bot_walls: int,
    ) -> float:
        """Minimax reply layer (human minimizes bot's evaluation)."""
        if bot_pos[0] == GOAL_ROWS["bot"]:
            return 100_000.0
        if human_pos[0] == GOAL_ROWS["human"]:
            return -100_000.0

        best_min = 1e18

        # 1. Human pawn moves
        for dest in _legal_pawn_moves(human_pos, bot_pos, h_walls, v_walls):
            if dest[0] == GOAL_ROWS["human"]:
                return -99_000.0
            sc = self._evaluate_state(
                dest, bot_pos, h_walls, v_walls, human_walls, bot_walls
            )
            best_min = min(best_min, sc)

        # 2. Top blocking walls by human against bot
        if human_walls > 0:
            reply_walls = self._candidate_walls_for(
                "bot", human_pos, bot_pos, h_walls, v_walls, limit=6
            )
            for orient, wr, wc in reply_walls:
                wset = h_walls if orient == "H" else v_walls
                wset.add((wr, wc))
                try:
                    sc = self._evaluate_state(
                        human_pos, bot_pos, h_walls, v_walls, human_walls - 1, bot_walls
                    )
                finally:
                    wset.remove((wr, wc))
                best_min = min(best_min, sc)

        return best_min

    def _choose_bot_action(self) -> tuple[str, Any]:
        human_pos = self.pawns["human"]
        bot_pos = self.pawns["bot"]
        bot_moves = _legal_pawn_moves(bot_pos, human_pos, self.h_walls, self.v_walls)

        # Immediate winning move always taken first
        for dest in bot_moves:
            if dest[0] == GOAL_ROWS["bot"]:
                return ("move", dest)

        wall_unchanged = len(self._wall_records) == self._wall_count_at_last_bot_move
        scored_actions: list[tuple[float, str, Any]] = []

        # Evaluate pawn moves
        for dest in bot_moves:
            if self.difficulty == "hard":
                sc = self._human_best_reply_score(
                    human_pos,
                    dest,
                    self.h_walls,
                    self.v_walls,
                    self.walls_left["human"],
                    self.walls_left["bot"],
                )
            else:
                sc = self._evaluate_state(
                    human_pos,
                    dest,
                    self.h_walls,
                    self.v_walls,
                    self.walls_left["human"],
                    self.walls_left["bot"],
                )
            # Mild anti-oscillation penalty if stepping back with no new walls
            if wall_unchanged and self._last_bot_prev_pos == dest:
                sc -= 9.0
            scored_actions.append((sc, "move", dest))

        # Evaluate strategic wall placements
        if self.walls_left["bot"] > 0:
            wall_limit = 14 if self.difficulty == "hard" else (10 if self.difficulty == "normal" else 5)
            cand_walls = self._candidate_walls_for(
                "human", human_pos, bot_pos, self.h_walls, self.v_walls, limit=wall_limit
            )
            for orient, wr, wc in cand_walls:
                wset = self.h_walls if orient == "H" else self.v_walls
                wset.add((wr, wc))
                try:
                    if self.difficulty == "hard":
                        sc = self._human_best_reply_score(
                            human_pos,
                            bot_pos,
                            self.h_walls,
                            self.v_walls,
                            self.walls_left["human"],
                            self.walls_left["bot"] - 1,
                        )
                    else:
                        sc = self._evaluate_state(
                            human_pos,
                            bot_pos,
                            self.h_walls,
                            self.v_walls,
                            self.walls_left["human"],
                            self.walls_left["bot"] - 1,
                        )
                finally:
                    wset.remove((wr, wc))
                scored_actions.append((sc, "wall", (orient, wr, wc)))

        if self.difficulty == "hard":
            scored_actions.sort(
                key=lambda x: x[0] + self._rng.uniform(-0.15, 0.15), reverse=True
            )
            _, kind, data = scored_actions[0]
            return kind, data

        if self.difficulty == "normal":
            scored_actions.sort(
                key=lambda x: x[0] + self._rng.uniform(-1.5, 1.5), reverse=True
            )
            _, kind, data = scored_actions[0]
            return kind, data

        # easy: mostly move pawn forward, occasionally place a simple wall
        pawn_only = [item for item in scored_actions if item[1] == "move"]
        wall_only = [item for item in scored_actions if item[1] == "wall"]
        pawn_only.sort(key=lambda x: x[0], reverse=True)
        wall_only.sort(key=lambda x: x[0], reverse=True)
        if wall_only and self._rng.random() < 0.25:
            top_w = wall_only[: min(3, len(wall_only))]
            _, kind, data = self._rng.choice(top_w)
            return kind, data
        top_p = pawn_only[: min(2, len(pawn_only))]
        weights = [75, 25][: len(top_p)]
        _, kind, data = self._rng.choices(top_p, weights=weights, k=1)[0]
        return kind, data

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        kind, data = self._choose_bot_action()
        if kind == "move":
            return self._execute_pawn_move("bot", data)
        orient, wr, wc = data
        return self._execute_wall_place("bot", orient, wr, wc)

    # ------------------------------------------------------------------
    # Serialization & Result Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        viewer = str(viewer_id or "human").strip()
        d_human = _shortest_path_dist(
            self.pawns["human"], GOAL_ROWS["human"], self.h_walls, self.v_walls
        )
        d_bot = _shortest_path_dist(
            self.pawns["bot"], GOAL_ROWS["bot"], self.h_walls, self.v_walls
        )
        legal_moves = (
            [[r, c] for r, c in self.get_legal_pawn_moves(self.turn)]
            if not self.finished
            else []
        )
        legal_walls = self.get_legal_walls(self.turn) if not self.finished else []

        return {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "difficulty": self.difficulty,
            "mode": self.mode,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "turn": self.turn,
            "is_bot_turn": self.is_bot_turn(),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "viewer_id": viewer,
            "board_size": BOARD_SIZE,
            "wall_grid_size": WALL_GRID_SIZE,
            "pawns": {
                "human": [self.pawns["human"][0], self.pawns["human"][1]],
                "bot": [self.pawns["bot"][0], self.pawns["bot"][1]],
            },
            "goal_rows": dict(GOAL_ROWS),
            "walls_left": dict(self.walls_left),
            "walls": [dict(w) for w in self._wall_records],
            "h_walls": [[r, c] for r, c in sorted(self.h_walls)],
            "v_walls": [[r, c] for r, c in sorted(self.v_walls)],
            "shortest_paths": {"human": d_human, "bot": d_bot},
            "legal_moves": legal_moves,
            "legal_walls": legal_walls,
            "last_action": dict(self.last_action) if self.last_action is not None else None,
            "events": [dict(ev) for ev in self.events[-30:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        d_human = _shortest_path_dist(
            self.pawns["human"], GOAL_ROWS["human"], self.h_walls, self.v_walls
        )
        d_bot = _shortest_path_dist(
            self.pawns["bot"], GOAL_ROWS["bot"], self.h_walls, self.v_walls
        )
        return {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "finished": self.finished,
            "phase": self.phase,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "scores": {
                "human_distance": d_human,
                "bot_distance": d_bot,
                "human_walls_left": self.walls_left["human"],
                "bot_walls_left": self.walls_left["bot"],
            },
            "status_text": self.status_text,
            "summary": self.status_text,
        }
