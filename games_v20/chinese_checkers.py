from __future__ import annotations

import math
import random
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .base import is_strict_int as _is_strict_int
from .base import normalize_difficulty as _normalize_difficulty

GAME_TYPE = "chinese_checkers"
GAME_KIND = "multi"
TITLE_ZH = "中国跳棋"
MIN_PLAYERS = 2
MAX_PLAYERS = 6
DEFAULT_PLAYERS = 2
MAX_EVENTS = 60

# Six axial hex directions (q, r) where s = -q - r
HEX_DIRS: tuple[tuple[int, int], ...] = (
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
    (1, -1),
    (-1, 1),
)

# Corner metadata in clockwise geometric order around the 6-point hex star:
# 0: South (r > 4), 1: SW (q < -4), 2: NW (s > 4),
# 3: North (r < -4), 4: NE (q > 4), 5: SE (s < -4)
CORNER_META: tuple[dict[str, str], ...] = (
    {"color": "crimson", "hex": "#ef4444", "label": "赤星", "dir_zh": "南角"},
    {"color": "amber", "hex": "#f59e0b", "label": "流金", "dir_zh": "西南角"},
    {"color": "emerald", "hex": "#10b981", "label": "翠曜", "dir_zh": "西北角"},
    {"color": "cyan", "hex": "#38bdf8", "label": "苍蓝", "dir_zh": "北角"},
    {"color": "violet", "hex": "#a855f7", "label": "紫微", "dir_zh": "东北角"},
    {"color": "rose", "hex": "#f43f5e", "label": "绯樱", "dir_zh": "东南角"},
)

CORNER_TIPS: dict[int, tuple[int, int]] = {
    0: (-4, 8),
    1: (-8, 4),
    2: (-4, -4),
    3: (4, -8),
    4: (8, -4),
    5: (4, 4),
}

# Symmetric corner assignments for 2, 3, 4, 6 players (and valid fallback for 5)
PLAYER_COUNT_CORNERS: dict[int, tuple[int, ...]] = {
    2: (0, 3),
    3: (0, 2, 4),
    4: (0, 1, 3, 4),
    5: (0, 1, 2, 3, 4),
    6: (0, 1, 2, 3, 4, 5),
}


def _corner_of_node(q: int, r: int) -> int | None:
    s = -q - r
    if r > 4:
        return 0
    if q < -4:
        return 1
    if s > 4:
        return 2
    if r < -4:
        return 3
    if q > 4:
        return 4
    if s < -4:
        return 5
    return None


def _build_star_board() -> tuple[
    tuple[tuple[int, int], ...],
    frozenset[tuple[int, int]],
    dict[int, frozenset[tuple[int, int]]],
    dict[tuple[int, int], tuple[float, float]],
    dict[tuple[int, int], int | None],
]:
    """Build the authentic 121-node 6-point hex star board in axial (q, r) coords.

    A cube coordinate (q, r, s) with q + r + s = 0 belongs to the 121-node star
    iff at most one of |q|, |r|, |s| exceeds 4 (central radius-4 hexagon = 61
    nodes plus six 10-node triangular points = 60 nodes -> 121 nodes total).
    """
    nodes: list[tuple[int, int]] = []
    corners_mut: dict[int, set[tuple[int, int]]] = {i: set() for i in range(6)}
    node_zone: dict[tuple[int, int], int | None] = {}
    layout: dict[tuple[int, int], tuple[float, float]] = {}

    sqrt3 = math.sqrt(3.0)
    span = 8.0 * sqrt3  # vertical tip-to-tip span; shared for x & y -> 1:1 ratio
    usable = 0.88  # maps y into [0.06, 0.94]

    for r in range(-8, 9):
        for q in range(-8, 9):
            s = -q - r
            exceeds = (abs(q) > 4) + (abs(r) > 4) + (abs(s) > 4)
            if exceeds <= 1:
                coord = (q, r)
                nodes.append(coord)
                zone = _corner_of_node(q, r)
                node_zone[coord] = zone
                if zone is not None:
                    corners_mut[zone].add(coord)
                # Pointy-top star projection: South tip (-4, 8) -> (0, +4*sqrt3),
                # North tip (4, -8) -> (0, -4*sqrt3)
                px = q + r * 0.5
                py = r * (sqrt3 * 0.5)
                nx = round(0.5 + (px / span) * usable, 5)
                ny = round(0.5 + (py / span) * usable, 5)
                layout[coord] = (nx, ny)

    nodes.sort(key=lambda pt: (pt[1], pt[0]))
    nodes_tuple = tuple(nodes)
    node_set = frozenset(nodes_tuple)
    corner_triangles = {k: frozenset(v) for k, v in corners_mut.items()}
    return nodes_tuple, node_set, corner_triangles, layout, node_zone


(
    BOARD_NODES,
    BOARD_NODE_SET,
    CORNER_TRIANGLES,
    NODE_LAYOUT,
    NODE_ZONE,
) = _build_star_board()


def _hex_distance(a: tuple[int, int], b: tuple[int, int]) -> int:
    dq = a[0] - b[0]
    dr = a[1] - b[1]
    ds = (-a[0] - a[1]) - (-b[0] - b[1])
    return (abs(dq) + abs(dr) + abs(ds)) // 2


def _forward_progress(coord: tuple[int, int], target_corner: int) -> int:
    """Exact axial progress toward `target_corner` in range [-8, +8]."""
    q, r = coord
    s = -q - r
    if target_corner == 0:
        return r
    if target_corner == 1:
        return -q
    if target_corner == 2:
        return s
    if target_corner == 3:
        return -r
    if target_corner == 4:
        return q
    return -s


def _lateral_deviation(coord: tuple[int, int], target_corner: int) -> int:
    """Distance from the straight axis connecting home tip and target tip."""
    q, r = coord
    s = -q - r
    if target_corner in (0, 3):
        return abs(q - s)
    if target_corner in (1, 4):
        return abs(r - s)
    return abs(q - r)


def _min_dist_to_triangle(coord: tuple[int, int], triangle: frozenset[tuple[int, int]]) -> int:
    if coord in triangle:
        return 0
    return min(_hex_distance(coord, t) for t in triangle)


def _parse_coord(raw: Any, fallback_q: Any = None, fallback_r: Any = None) -> tuple[int, int]:
    if isinstance(raw, (list, tuple)) and len(raw) == 2:
        q, r = raw[0], raw[1]
        if _is_strict_int(q) and _is_strict_int(r):
            return (int(q), int(r))
    if isinstance(raw, Mapping) and "q" in raw and "r" in raw:
        q, r = raw["q"], raw["r"]
        if _is_strict_int(q) and _is_strict_int(r):
            return (int(q), int(r))
    if isinstance(raw, str) and "," in raw:
        parts = raw.split(",", 1)
        try:
            return (int(parts[0].strip()), int(parts[1].strip()))
        except ValueError:
            pass
    if _is_strict_int(fallback_q) and _is_strict_int(fallback_r):
        return (int(fallback_q), int(fallback_r))
    raise ValueError("坐标格式无效，需要 [q, r] 整数坐标")


@dataclass(slots=True)
class CheckersPlayer:
    id: str
    name: str
    is_ai: bool
    seat: int
    corner: int
    target_corner: int
    color: str
    color_hex: str
    color_label: str
    resigned: bool = False
    blocked_turns: int = 0
    recent_moves: list[tuple[tuple[int, int], tuple[int, int]]] = field(
        default_factory=list
    )


class ChineseCheckersGame:
    """Authentic 121-node 6-point hex star Chinese Checkers (中国跳棋) engine."""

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
        players: Sequence[Mapping[str, Any]],
        *,
        difficulty: str = "normal",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        _ = kwargs
        if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
            raise ValueError("players 必须是玩家序列")  # noqa: TRY004
        count = len(players)
        if not (MIN_PLAYERS <= count <= MAX_PLAYERS):
            raise ValueError(f"中国跳棋需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")

        self.game_type: str = GAME_TYPE
        self.difficulty: str = _normalize_difficulty(difficulty)
        self.mode: str = "multi"
        self.seed: int | None = seed
        self._rng: random.Random = random.Random(seed)

        corners = PLAYER_COUNT_CORNERS[count]
        parsed: list[CheckersPlayer] = []
        seen_ids: set[str] = set()
        for idx, raw in enumerate(players):
            if not isinstance(raw, Mapping):
                raise ValueError(f"第 {idx + 1} 名玩家配置无效")  # noqa: TRY004
            pid = str(raw.get("id") or raw.get("seat_id") or f"p{idx}").strip()
            if not pid:
                pid = f"p{idx}"
            if pid in seen_ids:
                raise ValueError(f"重复的玩家 ID：{pid}")
            seen_ids.add(pid)
            name = str(raw.get("name") or pid).strip() or pid
            is_ai = bool(raw.get("is_ai", False))
            raw_seat = raw.get("seat", raw.get("seat_index", idx))
            seat = int(raw_seat) if _is_strict_int(raw_seat) else idx
            corner = corners[idx]
            target_corner = (corner + 3) % 6
            meta = CORNER_META[corner]
            parsed.append(
                CheckersPlayer(
                    id=pid,
                    name=name,
                    is_ai=is_ai,
                    seat=seat,
                    corner=corner,
                    target_corner=target_corner,
                    color=meta["color"],
                    color_hex=meta["hex"],
                    color_label=meta["label"],
                )
            )

        self._players: list[CheckersPlayer] = parsed
        self._player_map: dict[str, CheckersPlayer] = {p.id: p for p in parsed}

        # Board occupancy: coord -> player_id (only occupied nodes stored in dict)
        self._board: dict[tuple[int, int], str] = {}
        self._marbles: dict[str, set[tuple[int, int]]] = {}
        for p in self._players:
            home_nodes = set(CORNER_TRIANGLES[p.corner])
            self._marbles[p.id] = home_nodes
            for coord in home_nodes:
                self._board[coord] = p.id

        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self._current_idx: int = 0
        self._seq: int = 0
        self._no_progress_plies: int = 0
        self._best_progress_sum: dict[str, int] = {
            p.id: self._player_progress_sum(p) for p in self._players
        }
        self._max_moves: int = 240 * count
        self.last_move: dict[str, Any] | None = None
        self.events: list[dict[str, Any]] = []

        first = self._players[0]
        self.status_text: str = (
            f"中国跳棋开局（{count} 人局，121 星点六角棋盘）！轮到 {first.name} 行棋。"
        )
        self._push_event("start", first.id, self.status_text)

    # ------------------------------------------------------------------
    # Multi Contract Methods
    # ------------------------------------------------------------------

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        return self._players[self._current_idx].id

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        cur = self._players[self._current_idx]
        return [cur.id] if cur.is_ai else []

    def takeover_player_as_ai(self, player_id: str) -> bool:
        pid = str(player_id or "").strip()
        player = self._player_map.get(pid)
        if player is None:
            return False
        if not player.is_ai:
            player.is_ai = True
            self._push_event(
                "takeover",
                pid,
                f"{player.name} 已由星灵 AI 接管继续行棋。",
            )
        return True

    # ------------------------------------------------------------------
    # Event & Progress Helpers
    # ------------------------------------------------------------------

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

    def _player_progress_sum(self, player: CheckersPlayer) -> int:
        tc = player.target_corner
        return sum(_forward_progress(c, tc) for c in self._marbles[player.id])

    def _marbles_in_target(self, player: CheckersPlayer) -> int:
        target = CORNER_TRIANGLES[player.target_corner]
        return len(self._marbles[player.id] & target)

    def _active_players(self) -> list[CheckersPlayer]:
        return [p for p in self._players if not p.resigned]

    # ------------------------------------------------------------------
    # Authentic Legal Moves (1-step + Arbitrary-Length BFS Chain Jump)
    # ------------------------------------------------------------------

    def _reachable_from(
        self, start: tuple[int, int]
    ) -> dict[tuple[int, int], tuple[list[tuple[int, int]], bool]]:
        """Return mapping dest -> (full_path, is_jump) from `start`.

        Supports both 1-step adjacent moves and arbitrary-length BFS chain hops
        over adjacent single marbles.
        """
        board = self._board
        results: dict[tuple[int, int], tuple[list[tuple[int, int]], bool]] = {}

        # 1. Single-step adjacent moves
        sq, sr = start
        for dq, dr in HEX_DIRS:
            nxt = (sq + dq, sr + dr)
            if nxt in BOARD_NODE_SET and nxt not in board:
                results[nxt] = ([start, nxt], False)

        # 2. Arbitrary-length BFS chain jumps over single adjacent marbles
        visited: set[tuple[int, int]] = {start}
        parent: dict[tuple[int, int], tuple[int, int]] = {}
        queue: deque[tuple[int, int]] = deque([start])

        while queue:
            cq, cr = queue.popleft()
            for dq, dr in HEX_DIRS:
                mid = (cq + dq, cr + dr)
                if mid not in board or mid == start:
                    continue
                land = (cq + 2 * dq, cr + 2 * dr)
                if land not in BOARD_NODE_SET or land in visited:
                    continue
                if land in board:
                    continue
                visited.add(land)
                parent[land] = (cq, cr)
                queue.append(land)

                # Reconstruct exact hop path start -> ... -> land
                path: list[tuple[int, int]] = [land]
                cur = land
                while cur != start:
                    cur = parent[cur]
                    path.append(cur)
                path.reverse()
                # Prefer chain jump record if land wasn't reachable (actually jumps
                # are distance 2 so never collide with 1-step adjacent moves on first hop,
                # though a 2-hop loop could land adjacent to start; preserve jump path too
                # only if not already a 1-step or overwrite? Wait: 1-step is simpler and
                # direct, keeping shorter path if already in results!)
                if land not in results:
                    results[land] = (path, True)

        return results

    def _validate_custom_jump_path(
        self, start: tuple[int, int], dest: tuple[int, int], raw_path: Any
    ) -> list[tuple[int, int]] | None:
        if not isinstance(raw_path, Sequence) or isinstance(raw_path, (str, bytes)):
            return None
        if len(raw_path) < 2:
            return None
        try:
            pts = [_parse_coord(item) for item in raw_path]
        except ValueError:
            return None
        if pts[0] != start or pts[-1] != dest:
            return None
        board = self._board
        if len(pts) == 2:
            dq = pts[1][0] - pts[0][0]
            dr = pts[1][1] - pts[0][1]
            if (dq, dr) in HEX_DIRS and pts[1] in BOARD_NODE_SET and pts[1] not in board:
                return pts
        seen: set[tuple[int, int]] = {start}
        for i in range(len(pts) - 1):
            a = pts[i]
            b = pts[i + 1]
            dq = b[0] - a[0]
            dr = b[1] - a[1]
            if dq % 2 != 0 or dr % 2 != 0:
                return None
            step = (dq // 2, dr // 2)
            if step not in HEX_DIRS:
                return None
            mid = (a[0] + step[0], a[1] + step[1])
            if mid not in board or mid == start:
                return None
            if b not in BOARD_NODE_SET or b in seen or b in board:
                return None
            seen.add(b)
        return pts

    def get_legal_moves(self, player_id: str) -> list[dict[str, Any]]:
        if player_id not in self._marbles:
            raise ValueError(f"未知玩家：{player_id}")
        moves: list[dict[str, Any]] = []
        for start in sorted(self._marbles[player_id], key=lambda c: (c[1], c[0])):
            reach = self._reachable_from(start)
            for dest, (path, is_jump) in reach.items():
                moves.append(
                    {
                        "from": [start[0], start[1]],
                        "to": [dest[0], dest[1]],
                        "path": [[q, r] for q, r in path],
                        "is_jump": is_jump,
                        "hops": len(path) - 1,
                    }
                )
        return moves

    # ------------------------------------------------------------------
    # Win & Anti-Stall Detection
    # ------------------------------------------------------------------

    def _check_victory(self, player: CheckersPlayer) -> tuple[bool, str]:
        target = CORNER_TRIANGLES[player.target_corner]
        my_marbles = self._marbles[player.id]
        in_target = len(my_marbles & target)

        # 1. Authentic complete win: all 10 marbles occupy opposite home triangle
        if in_target == 10:
            return True, f"{player.name} 将全部 10 颗星子送入对岸营地，赢得中国跳棋胜利！"

        # 2. Anti-stall / anti-camping rule:
        # If every slot of player's target triangle is occupied (0 empty slots),
        # player already has >= 7 marbles inside, and remaining 1..3 slots are
        # occupied by opponents camping inside player's target triangle, ONLY
        # trigger when all remaining outside marbles have actually arrived near
        # the target triangle (never prematurely when stragglers are still far).
        target_occupied = sum(1 for node in target if node in self._board)
        if target_occupied == 10 and in_target >= 7:
            outside = my_marbles - target
            all_close = all(_min_dist_to_triangle(c, target) <= 2 for c in outside)
            all_nearby = all(_min_dist_to_triangle(c, target) <= 3 for c in outside)
            if all_close:
                return (
                    True,
                    f"{player.name} 触发反卡位规则（目标营地已满且对手滞留占位），判定 {player.name} 获胜！",
                )
            if all_nearby:
                player.blocked_turns += 1
                if player.blocked_turns >= 2:
                    return (
                        True,
                        f"{player.name} 触发反卡位规则（目标营地已满且对手滞留占位），判定 {player.name} 获胜！",
                    )
            else:
                player.blocked_turns = 0
        else:
            player.blocked_turns = 0

        return False, ""

    def _finish_by_tiebreak(self, reason: str) -> None:
        active = self._active_players()
        if not active:
            active = list(self._players)

        def rank_key(p: CheckersPlayer) -> tuple[int, int, int]:
            in_t = self._marbles_in_target(p)
            prog = self._player_progress_sum(p)
            tip = CORNER_TIPS[p.target_corner]
            neg_dist = -sum(_hex_distance(c, tip) for c in self._marbles[p.id])
            return (in_t, prog, neg_dist)

        best_key = max(rank_key(p) for p in active)
        winners = [p for p in active if rank_key(p) == best_key]
        self.finished = True
        self.phase = "finished"
        self.winner_ids = [p.id for p in winners]
        self.winner = winners[0].id if len(winners) == 1 else "draw"
        names = "、".join(p.name for p in winners)
        if len(winners) == 1:
            self.status_text = f"{reason} 按营地进度结算，{names} 获胜！"
        else:
            self.status_text = f"{reason} 双方进度完全一致，判为平局（{names}）。"
        self._push_event(
            "finish",
            self.winner,
            self.status_text,
            winner=self.winner,
            winner_ids=list(self.winner_ids),
        )

    def _advance_turn(self) -> None:
        n = len(self._players)
        for step in range(1, n + 1):
            nxt_idx = (self._current_idx + step) % n
            if not self._players[nxt_idx].resigned:
                self._current_idx = nxt_idx
                return
        # Fallback if somehow all resigned
        self._finish_by_tiebreak("所有玩家均已退出。")

    # ------------------------------------------------------------------
    # Actions & AI
    # ------------------------------------------------------------------

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004
        if self.finished:
            raise ValueError("中国跳棋对局已结束")

        pid = str(actor_id or "").strip()
        player = self._player_map.get(pid)
        if player is None:
            raise ValueError(f"未知玩家：{actor_id}")
        if player.resigned:
            raise ValueError("该玩家已认输退出")

        action = str(payload.get("action") or "move").strip().lower()

        if action in ("resign", "surrender"):
            return self._apply_resign(player)

        if pid != self.current_turn_player_id():
            cur = self._players[self._current_idx]
            raise ValueError(f"当前轮到 {cur.name} 行棋，尚未轮到 {player.name}")

        if action != "move":
            raise ValueError(f"不支持的中国跳棋操作：{action}")

        start = _parse_coord(
            payload.get("from"),
            payload.get("from_q"),
            payload.get("from_r"),
        )
        dest = _parse_coord(
            payload.get("to"),
            payload.get("to_q"),
            payload.get("to_r"),
        )
        if start not in BOARD_NODE_SET or dest not in BOARD_NODE_SET:
            raise ValueError("坐标超出 121 星点六角棋盘范围")
        if self._board.get(start) != pid:
            raise ValueError("起点位置没有你的棋子")
        if dest in self._board:
            raise ValueError("目标位置已有棋子占据")

        reach = self._reachable_from(start)
        if dest not in reach:
            raise ValueError("该落点不可通过单步或合法连跳到达")

        custom_path = None
        if "path" in payload and payload.get("path") is not None:
            custom_path = self._validate_custom_jump_path(start, dest, payload["path"])
        if custom_path is not None:
            path = custom_path
            is_jump = len(path) > 2 or _hex_distance(path[0], path[1]) == 2
        else:
            path, is_jump = reach[dest]

        return self._execute_move(player, start, dest, path, is_jump)

    def _apply_resign(self, player: CheckersPlayer) -> dict[str, Any]:
        player.resigned = True
        remaining = self._active_players()
        if len(remaining) == 1:
            champ = remaining[0]
            self.finished = True
            self.phase = "finished"
            self.winner = champ.id
            self.winner_ids = [champ.id]
            self.status_text = f"{player.name} 认输，{champ.name} 赢得中国跳棋胜利！"
            self._push_event(
                "finish",
                player.id,
                self.status_text,
                winner=self.winner,
                winner_ids=list(self.winner_ids),
            )
        else:
            # Clear resigned player's marbles so they never block target triangles
            for coord in list(self._marbles[player.id]):
                if self._board.get(coord) == player.id:
                    del self._board[coord]
            self._marbles[player.id].clear()
            self._push_event("resign", player.id, f"{player.name} 认输离场，已清空其棋子。")
            if self._players[self._current_idx].id == player.id:
                self._advance_turn()
            cur = self._players[self._current_idx]
            self.status_text = f"{player.name} 认输离场，轮到 {cur.name} 行棋。"

        return {
            "ok": True,
            "action": "resign",
            "actor": player.id,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "next_player_id": self.current_turn_player_id(),
            "move_count": self.move_count,
            "status_text": self.status_text,
        }

    def _execute_move(
        self,
        player: CheckersPlayer,
        start: tuple[int, int],
        dest: tuple[int, int],
        path: list[tuple[int, int]],
        is_jump: bool,
    ) -> dict[str, Any]:
        del self._board[start]
        self._board[dest] = player.id
        self._marbles[player.id].remove(start)
        self._marbles[player.id].add(dest)

        self.move_count += 1
        player.recent_moves.append((start, dest))
        if len(player.recent_moves) > 6:
            del player.recent_moves[: len(player.recent_moves) - 6]

        new_prog = self._player_progress_sum(player)
        if new_prog > self._best_progress_sum[player.id]:
            self._best_progress_sum[player.id] = new_prog
            self._no_progress_plies = 0
        else:
            self._no_progress_plies += 1

        path_json = [[q, r] for q, r in path]
        hops = len(path) - 1
        self.last_move = {
            "actor": player.id,
            "name": player.name,
            "from": [start[0], start[1]],
            "to": [dest[0], dest[1]],
            "path": path_json,
            "is_jump": is_jump,
            "hops": hops,
        }

        won, win_msg = self._check_victory(player)
        if won:
            self.finished = True
            self.phase = "finished"
            self.winner = player.id
            self.winner_ids = [player.id]
            self.status_text = win_msg
            self._push_event(
                "move",
                player.id,
                win_msg,
                path=path_json,
                is_jump=is_jump,
                hops=hops,
                winner=self.winner,
            )
        elif (
            self.move_count >= self._max_moves
            or self._no_progress_plies >= 40 * len(self._players)
        ):
            self._finish_by_tiebreak("对局达到最大步数/停滞上限，进入终局判定。")
        else:
            self._advance_turn()
            nxt = self._players[self._current_idx]
            if is_jump and hops >= 2:
                desc = f"{player.name} 完成 {hops} 连跳！"
            elif is_jump:
                desc = f"{player.name} 跃过星子前进。"
            else:
                desc = f"{player.name} 移动星子。"
            self.status_text = f"{desc} 轮到 {nxt.name} 行棋。"
            self._push_event(
                "move",
                player.id,
                desc,
                path=path_json,
                is_jump=is_jump,
                hops=hops,
            )

        return {
            "ok": True,
            "action": "move",
            "actor": player.id,
            "from": [start[0], start[1]],
            "to": [dest[0], dest[1]],
            "path": path_json,
            "is_jump": is_jump,
            "hops": hops,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "next_player_id": self.current_turn_player_id(),
            "move_count": self.move_count,
            "status_text": self.status_text,
        }

    # ------------------------------------------------------------------
    # Strong Forward-Progress + Chain-Hop + Straggler-Rescue AI
    # ------------------------------------------------------------------

    def _score_move(
        self,
        player: CheckersPlayer,
        start: tuple[int, int],
        dest: tuple[int, int],
        path: list[tuple[int, int]],
        is_jump: bool,
        median_prog: float,
    ) -> float:
        tc = player.target_corner
        target = CORNER_TRIANGLES[tc]
        home = CORNER_TRIANGLES[player.corner]
        my_marbles = self._marbles[player.id]

        # Immediate complete win check
        in_target_before = len(my_marbles & target)
        in_target_after = (
            in_target_before
            + (1 if dest in target else 0)
            - (1 if start in target else 0)
        )
        if in_target_after == 10:
            return 1_000_000.0

        p_start = _forward_progress(start, tc)
        p_dest = _forward_progress(dest, tc)
        delta_prog = p_dest - p_start

        score = delta_prog * 18.0

        # Chain-hop reward when moving forward
        hops = len(path) - 1
        if is_jump and delta_prog > 0:
            score += 2.0 + max(0, hops - 1) * 3.0

        # Straggler rescue: strongly prioritize advancing rearmost marbles!
        lag = median_prog - p_start
        if lag > 0 and delta_prog > 0:
            score += lag * delta_prog * 1.35 + lag * 2.5

        # Evacuate own home triangle cleanly
        if start in home and dest not in home:
            score += 9.0
        elif start in home and delta_prog > 0:
            score += 4.5

        # Enter and fill target triangle deeply from tip outward
        if dest in target and start not in target:
            score += 26.0 + (p_dest - 4) * 4.0
        elif start in target and dest in target:
            # Moving deeper toward the target tip clears entry slots
            score += delta_prog * 12.0
        elif start in target and dest not in target:
            score -= 48.0

        # Keep marbles near the central corridor (prevents wing stragglers)
        lat_start = _lateral_deviation(start, tc)
        lat_dest = _lateral_deviation(dest, tc)
        if dest not in target:
            score += (lat_start - lat_dest) * 1.45

        # Distance to empty target slots (critical for endgame funneling!)
        empty_targets = [t for t in target if t not in self._board]
        if empty_targets and start not in target:
            d_before = min(_hex_distance(start, t) for t in empty_targets)
            d_after = min(_hex_distance(dest, t) for t in empty_targets)
            score += (d_before - d_after) * 6.5

        # Anti-oscillation / anti-reversal penalty
        for prev_from, prev_to in player.recent_moves[-4:]:
            if start == prev_to and dest == prev_from:
                score -= 65.0
                break
            if dest == prev_from and delta_prog <= 0:
                score -= 20.0

        return score

    def _best_followup_jump_gain(
        self,
        player: CheckersPlayer,
        moved_from: tuple[int, int],
        moved_to: tuple[int, int],
    ) -> float:
        """Fast 1-ply self-continuation probe for `hard` AI (bridge & chain setup)."""
        tc = player.target_corner
        # Temporarily apply move
        del self._board[moved_from]
        self._board[moved_to] = player.id
        self._marbles[player.id].remove(moved_from)
        self._marbles[player.id].add(moved_to)
        try:
            best_gain = 0.0
            # Check follow-up jumps from the moved marble plus the 2 rearmost marbles
            ordered = sorted(
                self._marbles[player.id],
                key=lambda c: _forward_progress(c, tc),
            )
            probes = {moved_to, *ordered[:2]}
            for m in probes:
                p0 = _forward_progress(m, tc)
                reach = self._reachable_from(m)
                for dest in reach:
                    gain = float(_forward_progress(dest, tc) - p0)
                    best_gain = max(best_gain, gain)
            return best_gain
        finally:
            del self._board[moved_to]
            self._board[moved_from] = player.id
            self._marbles[player.id].remove(moved_to)
            self._marbles[player.id].add(moved_from)

    def _choose_ai_move(
        self, player: CheckersPlayer
    ) -> tuple[tuple[int, int], tuple[int, int], list[tuple[int, int]], bool] | None:
        tc = player.target_corner
        progs = sorted(_forward_progress(c, tc) for c in self._marbles[player.id])
        median_prog = (progs[4] + progs[5]) * 0.5

        candidates: list[
            tuple[float, tuple[int, int], tuple[int, int], list[tuple[int, int]], bool]
        ] = []
        for start in sorted(self._marbles[player.id], key=lambda c: (c[1], c[0])):
            reach = self._reachable_from(start)
            for dest, (path, is_jump) in reach.items():
                sc = self._score_move(player, start, dest, path, is_jump, median_prog)
                candidates.append((sc, start, dest, path, is_jump))

        if not candidates:
            return None

        candidates.sort(key=lambda item: item[0], reverse=True)

        if candidates[0][0] >= 900_000.0:
            _, s, d, p, j = candidates[0]
            return s, d, p, j

        if self.difficulty == "hard":
            top_k = candidates[: min(8, len(candidates))]
            best_item = top_k[0]
            best_total = -1e18
            for sc, s, d, p, j in top_k:
                follow = self._best_followup_jump_gain(player, s, d)
                total = sc + follow * 4.5 + self._rng.uniform(-0.3, 0.3)
                if total > best_total:
                    best_total = total
                    best_item = (sc, s, d, p, j)
            _, s, d, p, j = best_item
            return s, d, p, j

        if self.difficulty == "normal":
            scored = [
                (sc + self._rng.uniform(-2.5, 2.5), s, d, p, j)
                for sc, s, d, p, j in candidates[: min(10, len(candidates))]
            ]
            scored.sort(key=lambda item: item[0], reverse=True)
            _, s, d, p, j = scored[0]
            return s, d, p, j

        # easy: weighted pick among top 4 decent candidates
        pool = candidates[: min(4, len(candidates))]
        weights = [max(1, len(pool) - i) for i in range(len(pool))]
        chosen = self._rng.choices(pool, weights=weights, k=1)[0]
        _, s, d, p, j = chosen
        return s, d, p, j

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None:
        if self.finished:
            return None
        cur = self._players[self._current_idx]
        if ai_id is not None and str(ai_id).strip() != cur.id:
            return None
        if not cur.is_ai:
            return None

        chosen = self._choose_ai_move(cur)
        if chosen is None:
            # Extremely rare deadlock fallback: advance turn cleanly
            self._no_progress_plies += 1
            if self._no_progress_plies >= 40 * len(self._players):
                self._finish_by_tiebreak("无可用步法，进入终局判定。")
            else:
                self._advance_turn()
                nxt = self._players[self._current_idx]
                self.status_text = f"{cur.name} 暂无可移动棋子，轮到 {nxt.name} 行棋。"
                self._push_event("pass", cur.id, self.status_text)
            return {
                "ok": True,
                "action": "pass",
                "actor": cur.id,
                "finished": self.finished,
                "winner": self.winner,
                "winner_ids": list(self.winner_ids),
                "next_player_id": self.current_turn_player_id(),
                "move_count": self.move_count,
                "status_text": self.status_text,
            }

        start, dest, path, is_jump = chosen
        return self._execute_move(cur, start, dest, path, is_jump)

    # ------------------------------------------------------------------
    # Serialization & Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        cur_id = self.current_turn_player_id()
        viewer = str(viewer_id or "").strip()

        nodes_view: list[dict[str, Any]] = []
        for coord in BOARD_NODES:
            q, r = coord
            x, y = NODE_LAYOUT[coord]
            owner_id = self._board.get(coord)
            owner_player = self._player_map.get(owner_id) if owner_id else None
            nodes_view.append(
                {
                    "q": q,
                    "r": r,
                    "x": x,
                    "y": y,
                    "zone": NODE_ZONE[coord],
                    "owner": owner_id,
                    "seat": owner_player.seat if owner_player else None,
                    "color": owner_player.color if owner_player else None,
                    "color_hex": owner_player.color_hex if owner_player else None,
                }
            )

        players_view: list[dict[str, Any]] = []
        for p in self._players:
            in_t = self._marbles_in_target(p)
            prog = self._player_progress_sum(p)
            players_view.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "seat": p.seat,
                    "corner": p.corner,
                    "target_corner": p.target_corner,
                    "color": p.color,
                    "color_hex": p.color_hex,
                    "color_label": p.color_label,
                    "in_target": in_t,
                    "total_marbles": len(self._marbles[p.id]),
                    "progress": prog,
                    "resigned": p.resigned,
                    "is_current": (not self.finished and p.id == cur_id),
                }
            )

        legal_moves_by_marble: dict[str, list[dict[str, Any]]] = {}
        if not self.finished and cur_id is not None:
            for start in sorted(self._marbles[cur_id], key=lambda c: (c[1], c[0])):
                reach = self._reachable_from(start)
                if reach:
                    key = f"{start[0]},{start[1]}"
                    legal_moves_by_marble[key] = [
                        {
                            "to": [dest[0], dest[1]],
                            "path": [[q, r] for q, r in path],
                            "is_jump": is_jump,
                            "hops": len(path) - 1,
                        }
                        for dest, (path, is_jump) in sorted(
                            reach.items(), key=lambda kv: (kv[0][1], kv[0][0])
                        )
                    ]

        return {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "difficulty": self.difficulty,
            "mode": self.mode,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "viewer_id": viewer,
            "current_turn_player_id": cur_id,
            "pending_ai_ids": self.pending_ai_ids(),
            "can_act": bool(not self.finished and cur_id is not None and viewer == cur_id),
            "node_count": len(BOARD_NODES),
            "nodes": nodes_view,
            "players": players_view,
            "legal_moves_by_marble": legal_moves_by_marble,
            "last_move": dict(self.last_move) if self.last_move is not None else None,
            "events": [dict(ev) for ev in self.events[-30:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        scores = {p.id: self._marbles_in_target(p) for p in self._players}
        progress = {p.id: self._player_progress_sum(p) for p in self._players}
        return {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "finished": self.finished,
            "phase": self.phase,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "scores": scores,
            "progress": progress,
            "status_text": self.status_text,
            "summary": self.status_text,
        }
