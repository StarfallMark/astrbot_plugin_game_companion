from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

BlokusPhase = Literal["playing", "finished"]

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 4
MAX_EVENTS = 60

SEAT_COLORS: tuple[str, ...] = ("cyan", "amber", "rose", "emerald")
SEAT_COLOR_LABELS_ZH: dict[str, str] = {
    "cyan": "星蓝",
    "amber": "流金",
    "rose": "绯樱",
    "emerald": "翠曜",
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class PolyominoSpec:
    id: str
    code: str
    name: str
    cells: tuple[tuple[int, int], ...]

    @property
    def size(self) -> int:
        return len(self.cells)

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "size": self.size,
            "cells": [[r, c] for r, c in self.cells],
        }


# All 21 standard Blokus polyominoes (total = 89 squares)
POLYOMINO_SPECS: tuple[PolyominoSpec, ...] = (
    # Size 1 (1)
    PolyominoSpec("p1", "I1", "单星", ((0, 0),)),
    # Size 2 (1)
    PolyominoSpec("p2", "I2", "双星", ((0, 0), (0, 1))),
    # Size 3 (2)
    PolyominoSpec("p3", "I3", "三连", ((0, 0), (0, 1), (0, 2))),
    PolyominoSpec("p4", "V3", "曲角", ((0, 0), (1, 0), (1, 1))),
    # Size 4 (5)
    PolyominoSpec("p5", "I4", "四连", ((0, 0), (0, 1), (0, 2), (0, 3))),
    PolyominoSpec("p6", "O4", "星方", ((0, 0), (0, 1), (1, 0), (1, 1))),
    PolyominoSpec("p7", "T4", "星丁", ((0, 0), (0, 1), (0, 2), (1, 1))),
    PolyominoSpec("p8", "L4", "星拐", ((0, 0), (1, 0), (2, 0), (2, 1))),
    PolyominoSpec("p9", "Z4", "星电", ((0, 0), (0, 1), (1, 1), (1, 2))),
    # Size 5 (12 pentominoes: I, L, Y, N, P, U, V, W, Z, T, X, F)
    PolyominoSpec("p10", "I5", "五连", ((0, 0), (0, 1), (0, 2), (0, 3), (0, 4))),
    PolyominoSpec("p11", "L5", "长拐", ((0, 0), (1, 0), (2, 0), (3, 0), (3, 1))),
    PolyominoSpec("p12", "Y5", "星戟", ((0, 0), (1, 0), (2, 0), (3, 0), (1, 1))),
    PolyominoSpec("p13", "N5", "星阶", ((0, 0), (1, 0), (1, 1), (2, 1), (3, 1))),
    PolyominoSpec("p14", "P5", "星旗", ((0, 0), (0, 1), (1, 0), (1, 1), (2, 0))),
    PolyominoSpec("p15", "U5", "星湾", ((0, 0), (0, 2), (1, 0), (1, 1), (1, 2))),
    PolyominoSpec("p16", "V5", "巨角", ((0, 0), (1, 0), (2, 0), (2, 1), (2, 2))),
    PolyominoSpec("p17", "W5", "星翼", ((0, 0), (1, 0), (1, 1), (2, 1), (2, 2))),
    PolyominoSpec("p18", "Z5", "折电", ((0, 0), (0, 1), (1, 1), (2, 1), (2, 2))),
    PolyominoSpec("p19", "T5", "巨丁", ((0, 0), (0, 1), (0, 2), (1, 1), (2, 1))),
    PolyominoSpec("p20", "X5", "星十字", ((0, 1), (1, 0), (1, 1), (1, 2), (2, 1))),
    PolyominoSpec("p21", "F5", "旋星", ((0, 1), (0, 2), (1, 0), (1, 1), (2, 1))),
)

PIECE_MAP: dict[str, PolyominoSpec] = {p.id: p for p in POLYOMINO_SPECS}
ALL_PIECE_IDS: tuple[str, ...] = tuple(p.id for p in POLYOMINO_SPECS)
PIECES_DESC_SIZE: tuple[str, ...] = tuple(
    p.id for p in sorted(POLYOMINO_SPECS, key=lambda x: (x.size, x.id), reverse=True)
)


def transform_cells(
    cells: Sequence[tuple[int, int]],
    rotation: int = 0,
    flip: bool = False,
) -> tuple[tuple[int, int], ...]:
    """Deterministically mirror (if flip) then rotate clockwise `rotation % 4` times,
    normalized to origin (0, 0)."""
    pts: list[tuple[int, int]] = []
    rot = rotation % 4
    for r, c in cells:
        x, y = r, (-c if flip else c)
        for _ in range(rot):
            x, y = y, -x
        pts.append((x, y))
    min_r = min(p[0] for p in pts)
    min_c = min(p[1] for p in pts)
    return tuple(sorted((r - min_r, c - min_c) for r, c in pts))


@dataclass(frozen=True, slots=True)
class PieceOrientation:
    rotation: int
    flip: bool
    cells: tuple[tuple[int, int], ...]


def _build_unique_orientations() -> dict[str, tuple[PieceOrientation, ...]]:
    out: dict[str, tuple[PieceOrientation, ...]] = {}
    for spec in POLYOMINO_SPECS:
        seen: set[tuple[tuple[int, int], ...]] = set()
        orients: list[PieceOrientation] = []
        for flip in (False, True):
            for rot in range(4):
                norm = transform_cells(spec.cells, rotation=rot, flip=flip)
                if norm not in seen:
                    seen.add(norm)
                    orients.append(PieceOrientation(rotation=rot, flip=flip, cells=norm))
        out[spec.id] = tuple(orients)
    return out


PIECE_ORIENTATIONS: dict[str, tuple[PieceOrientation, ...]] = _build_unique_orientations()


@dataclass(slots=True)
class BlokusSeat:
    seat_id: str
    seat_index: int
    visitor_number: int | None
    name: str
    is_ai: bool
    color: str
    start_corner: tuple[int, int]
    persona: str = ""
    remaining_pieces: list[str] = field(default_factory=lambda: list(ALL_PIECE_IDS))
    placed_squares: int = 0
    moves_made: int = 0
    last_piece_id: str | None = None
    passed: bool = False
    last_action: str = ""

    @property
    def bonus(self) -> int:
        if self.remaining_pieces:
            return 0
        return 20 if self.last_piece_id == "p1" else 15

    @property
    def score(self) -> int:
        return self.placed_squares + self.bonus


def _start_corners_for(count: int, board_size: int) -> tuple[tuple[int, int], ...]:
    last = board_size - 1
    if count == 2:
        return ((0, 0), (last, last))
    if count == 3:
        return ((0, 0), (0, last), (last, last))
    return ((0, 0), (0, last), (last, last), (last, 0))


def _parse_seats(
    players: Sequence[Mapping[str, Any]], board_size: int
) -> list[BlokusSeat]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星界拼砖需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    corners = _start_corners_for(len(players), board_size)
    seats: list[BlokusSeat] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家数据无效")
        is_ai = bool(raw.get("is_ai", False))
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif _is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"第 {idx + 1} 位玩家的 visitor_number 无效")
        raw_seat_id = str(raw.get("seat_id") or "").strip()
        if raw_seat_id:
            seat_id = raw_seat_id
        elif not is_ai and visitor_number is not None:
            seat_id = f"h_{visitor_number}"
        else:
            seat_id = f"ai_{idx}"
        if seat_id in seen_ids:
            seat_id = f"{seat_id}_{idx}"
        seen_ids.add(seat_id)
        name = str(raw.get("name") or seat_id).strip() or seat_id
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            BlokusSeat(
                seat_id=seat_id,
                seat_index=idx,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                color=SEAT_COLORS[idx % len(SEAT_COLORS)],
                start_corner=corners[idx],
                persona=persona,
            )
        )
    return seats


class BlokusGame:
    """Server-authoritative 2-4 player 《星界拼砖》 (Blokus) engine."""

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        seed: int | None = None,
        **options: Any,
    ) -> None:
        _ = options
        if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
            raise ValueError("玩家列表格式无效")
        if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
            raise ValueError(f"星界拼砖需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")

        self.game_type: str = "blokus"
        self.board_size: int = 14 if len(players) == 2 else 20
        self.seats: list[BlokusSeat] = _parse_seats(players, self.board_size)
        self._seat_map: dict[str, BlokusSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)

        # -1 means empty; 0..len(seats)-1 is seat_index
        self.board: list[list[int]] = [
            [-1] * self.board_size for _ in range(self.board_size)
        ]

        self.phase: BlokusPhase = "playing"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_seat_ids: list[str] = []
        self._current_index: int = 0
        self.last_placement: dict[str, Any] | None = None
        self.event_log: list[dict[str, Any]] = []
        self._cached_hint_seq: int = -1
        self._cached_hint_move: dict[str, Any] | None = None

        first = self.seats[0]
        sr, sc = first.start_corner
        self.status_text: str = (
            f"星界拼砖开局（{self.board_size}×{self.board_size} 棋盘，每人 21 块星砖）！"
            f"轮到 {first.name} 从角落 ({sr}, {sc}) 落下第一块星砖。"
        )
        self._record_event("start", self.status_text, current_seat_id=first.seat_id)

    # ------------------------------------------------------------------
    # Shared Contract Properties & Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat(self) -> BlokusSeat:
        return self.seats[self._current_index]

    @property
    def current_seat_id(self) -> str | None:
        return None if self.finished else self.seats[self._current_index].seat_id

    def seat_for_visitor(self, visitor_number: int | None) -> BlokusSeat | None:
        if visitor_number is None or not _is_strict_int(visitor_number):
            return None
        target = int(visitor_number)
        for seat in self.seats:
            if seat.visitor_number == target:
                return seat
        return None

    def human_won(self, visitor_number: int | None = None) -> bool:
        if not self.finished or not self.winner_seat_ids:
            return False
        if visitor_number is not None:
            seat = self.seat_for_visitor(visitor_number)
            return seat is not None and seat.seat_id in self.winner_seat_ids
        return any(
            (not s.is_ai)
            and s.visitor_number is not None
            and s.seat_id in self.winner_seat_ids
            for s in self.seats
        )

    # ------------------------------------------------------------------
    # Fast Rule Validation & Frontier Search
    # ------------------------------------------------------------------

    def _get_seat(self, seat_id: str) -> BlokusSeat:
        seat = self._seat_map.get(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未知座位：{seat_id}")
        return seat

    def _record_event(
        self, kind: str, text: str, **extra: Any
    ) -> dict[str, Any]:
        self.seq += 1
        entry: dict[str, Any] = {
            "seq": self.seq,
            "round": self.round,
            "kind": kind,
            "text": text,
            **extra,
        }
        self.event_log.append(entry)
        if len(self.event_log) > MAX_EVENTS:
            del self.event_log[: len(self.event_log) - MAX_EVENTS]
        return dict(entry)

    def _validate_placement(
        self,
        seat: BlokusSeat,
        piece_id: str,
        rotation: int,
        flip: bool,
        row: int,
        col: int,
    ) -> list[tuple[int, int]]:
        if piece_id not in PIECE_MAP:
            raise ValueError(f"未知拼砖编号：{piece_id}")
        if piece_id not in seat.remaining_pieces:
            raise ValueError("该拼砖已使用过")
        if not _is_strict_int(rotation) or not (0 <= int(rotation) <= 3):
            raise ValueError("旋转角度必须为 0 到 3")
        if not isinstance(flip, bool):
            raise ValueError("翻转标志必须为布尔值")
        if not (_is_strict_int(row) and _is_strict_int(col)):
            raise ValueError("落砖坐标必须为整数")

        rel_cells = transform_cells(
            PIECE_MAP[piece_id].cells, rotation=int(rotation), flip=flip
        )
        n = self.board_size
        abs_cells: list[tuple[int, int]] = []
        r0, c0 = int(row), int(col)
        for dr, dc in rel_cells:
            r, c = r0 + dr, c0 + dc
            if not (0 <= r < n and 0 <= c < n):
                raise ValueError("拼砖超出棋盘边界")
            if self.board[r][c] != -1:
                raise ValueError("落砖位置与已有星砖重叠")
            abs_cells.append((r, c))

        sidx = seat.seat_index
        if seat.moves_made == 0:
            if seat.start_corner not in abs_cells:
                sr, sc = seat.start_corner
                raise ValueError(f"首块拼砖必须覆盖己方起始角落 ({sr}, {sc})")
            return abs_cells

        touches_diag = False
        for r, c in abs_cells:
            for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if 0 <= nr < n and 0 <= nc < n and self.board[nr][nc] == sidx:
                    raise ValueError("不可与己方星砖共享正交边")
            if not touches_diag:
                for nr, nc in (
                    (r - 1, c - 1),
                    (r - 1, c + 1),
                    (r + 1, c - 1),
                    (r + 1, c + 1),
                ):
                    if 0 <= nr < n and 0 <= nc < n and self.board[nr][nc] == sidx:
                        touches_diag = True
                        break

        if not touches_diag:
            raise ValueError("后续拼砖必须至少与一块己方星砖呈对角接触")
        return abs_cells

    def _frontier_and_forbidden(
        self, seat: BlokusSeat
    ) -> tuple[list[tuple[int, int]], list[list[bool]]]:
        """Compute valid anchor cells and O(1) forbidden lookup grid for `seat`."""
        n = self.board_size
        sidx = seat.seat_index
        board = self.board
        forbidden: list[list[bool]] = [[False] * n for _ in range(n)]

        for r in range(n):
            row_vals = board[r]
            forb_row = forbidden[r]
            for c in range(n):
                val = row_vals[c]
                if val != -1:
                    forb_row[c] = True
                    if val == sidx:
                        if r > 0:
                            forbidden[r - 1][c] = True
                        if r + 1 < n:
                            forbidden[r + 1][c] = True
                        if c > 0:
                            forb_row[c - 1] = True
                        if c + 1 < n:
                            forb_row[c + 1] = True

        if seat.moves_made == 0:
            sr, sc = seat.start_corner
            if not forbidden[sr][sc]:
                return [(sr, sc)], forbidden
            return [], forbidden

        frontier_set: set[tuple[int, int]] = set()
        for r in range(n):
            row_vals = board[r]
            for c in range(n):
                if row_vals[c] == sidx:
                    for nr, nc in (
                        (r - 1, c - 1),
                        (r - 1, c + 1),
                        (r + 1, c - 1),
                        (r + 1, c + 1),
                    ):
                        if 0 <= nr < n and 0 <= nc < n and not forbidden[nr][nc]:
                            frontier_set.add((nr, nc))
        return sorted(frontier_set), forbidden

    def _has_any_legal_move(self, seat: BlokusSeat) -> bool:
        return self.find_legal_move(seat.seat_id, fast_first=True) is not None

    def find_legal_move(
        self,
        seat_id: str,
        *,
        fast_first: bool = False,
        max_candidates: int = 90,
    ) -> dict[str, Any] | None:
        """Fast frontier-anchored search returning a strong legal move dict (or None)."""
        seat = self._get_seat(seat_id)
        if seat.passed or not seat.remaining_pieces:
            return None

        frontier, forbidden = self._frontier_and_forbidden(seat)
        if not frontier:
            return None

        n = self.board_size
        rem_set = set(seat.remaining_pieces)
        # Prefer largest pieces first; keep p1 monomino for last for +5 bonus
        ordered_pieces = [pid for pid in PIECES_DESC_SIZE if pid in rem_set]
        if len(ordered_pieces) > 1 and "p1" in rem_set:
            ordered_pieces.remove("p1")
            ordered_pieces.append("p1")

        center = (n - 1) / 2.0
        best_move: dict[str, Any] | None = None
        best_score = -1e9
        seen_placements: set[tuple[str, int, bool, int, int]] = set()
        evaluated = 0
        best_size_found = 0

        for pid in ordered_pieces:
            spec = PIECE_MAP[pid]
            # Once we found good moves for larger sizes, don't waste time scanning tiny ones
            if not fast_first and best_size_found > 0 and spec.size < best_size_found - 1:
                break
            orients = PIECE_ORIENTATIONS[pid]
            for orient in orients:
                cells = orient.cells
                for fr, fc in frontier:
                    for dr, dc in cells:
                        r0 = fr - dr
                        c0 = fc - dc
                        if r0 < 0 or c0 < 0:
                            continue
                        key = (pid, orient.rotation, orient.flip, r0, c0)
                        if key in seen_placements:
                            continue
                        seen_placements.add(key)

                        valid = True
                        for cr, cc in cells:
                            rr = r0 + cr
                            cc2 = c0 + cc
                            if rr >= n or cc2 >= n or forbidden[rr][cc2]:
                                valid = False
                                break
                        if not valid:
                            continue

                        move_dict = {
                            "piece_id": pid,
                            "rotation": orient.rotation,
                            "flip": orient.flip,
                            "row": r0,
                            "col": c0,
                        }
                        if fast_first:
                            return move_dict

                        # Tactical heuristic: size + center expansion + opponent proximity
                        dist_sum = 0.0
                        opp_touch = 0
                        new_corners = 0
                        sidx = seat.seat_index
                        for cr, cc in cells:
                            rr = r0 + cr
                            cc2 = c0 + cc
                            dist_sum += abs(rr - center) + abs(cc2 - center)
                            for nr, nc in (
                                (rr - 1, cc2),
                                (rr + 1, cc2),
                                (rr, cc2 - 1),
                                (rr, cc2 + 1),
                            ):
                                if 0 <= nr < n and 0 <= nc < n:
                                    bval = self.board[nr][nc]
                                    if bval != -1 and bval != sidx:
                                        opp_touch += 1
                            for nr, nc in (
                                (rr - 1, cc2 - 1),
                                (rr - 1, cc2 + 1),
                                (rr + 1, cc2 - 1),
                                (rr + 1, cc2 + 1),
                            ):
                                if 0 <= nr < n and 0 <= nc < n and not forbidden[nr][nc]:
                                    new_corners += 1
                        avg_center_dist = dist_sum / spec.size
                        score = (
                            spec.size * 12.0
                            - avg_center_dist * 1.1
                            + new_corners * 0.45
                            + opp_touch * 0.6
                            + self._rng.uniform(0.0, 0.25)
                        )
                        if score > best_score:
                            best_score = score
                            best_move = move_dict
                        if spec.size > best_size_found:
                            best_size_found = spec.size

                        evaluated += 1
                        if evaluated >= max_candidates:
                            return best_move
        return best_move

    def _get_current_hint(self) -> dict[str, Any] | None:
        if self.finished:
            return None
        if self._cached_hint_seq != self.seq:
            self._cached_hint_move = self.find_legal_move(
                self.current_seat.seat_id, max_candidates=40
            )
            self._cached_hint_seq = self.seq
        return dict(self._cached_hint_move) if self._cached_hint_move is not None else None

    # ------------------------------------------------------------------
    # Turn Advancement & Scoring
    # ------------------------------------------------------------------

    def _finish_game(self) -> dict[str, Any]:
        self.finished = True
        self.phase = "finished"
        ranked = sorted(
            self.seats,
            key=lambda s: (s.score, s.placed_squares, -len(s.remaining_pieces)),
            reverse=True,
        )
        top_score = ranked[0].score
        winners = [s for s in ranked if s.score == top_score]
        self.winner_seat_ids = [s.seat_id for s in winners]
        self.winner = self.winner_seat_ids[0] if len(self.winner_seat_ids) == 1 else "draw"
        names = "、".join(f"{s.name}({s.score}分)" for s in winners)
        self.status_text = f"星界拼砖终局结算！胜者：{names}！"
        return self._record_event(
            "finish",
            self.status_text,
            winner=self.winner,
            winner_seat_ids=list(self.winner_seat_ids),
        )

    def _advance_turn(self) -> dict[str, Any] | None:
        n_seats = len(self.seats)
        idx = self._current_index
        for _ in range(n_seats):
            idx = (idx + 1) % n_seats
            if idx == 0:
                self.round += 1
            nxt_seat = self.seats[idx]
            if nxt_seat.passed:
                continue
            if not nxt_seat.remaining_pieces or not self._has_any_legal_move(nxt_seat):
                nxt_seat.passed = True
                nxt_seat.last_action = (
                    "全砖拼毕！" if not nxt_seat.remaining_pieces else "无合法落点自动跳过"
                )
                self._record_event(
                    "auto_pass",
                    f"{nxt_seat.name} {nxt_seat.last_action}",
                    seat_id=nxt_seat.seat_id,
                )
                continue
            self._current_index = idx
            return None

        return self._finish_game()

    # ------------------------------------------------------------------
    # Public Actions & AI
    # ------------------------------------------------------------------

    def apply_action(
        self,
        seat_id: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("星界拼砖对局已结束")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError(f"当前轮到 {self.current_seat.name} 落砖")
        data: Mapping[str, Any] = payload if isinstance(payload, Mapping) else {}
        act = str(action or "").strip()

        if act == "place":
            return self._action_place(seat, data)
        if act == "pass":
            return self._action_pass(seat)
        raise ValueError(f"不支持的星界拼砖操作：{act}")

    def _action_place(
        self, seat: BlokusSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        piece_id = str(data.get("piece_id") or "").strip()
        rotation = data.get("rotation", 0)
        flip = bool(data.get("flip", False))
        row = data.get("row")
        col = data.get("col")

        abs_cells = self._validate_placement(seat, piece_id, rotation, flip, row, col)
        for r, c in abs_cells:
            self.board[r][c] = seat.seat_index

        seat.remaining_pieces.remove(piece_id)
        seat.placed_squares += len(abs_cells)
        seat.moves_made += 1
        seat.last_piece_id = piece_id
        if not seat.remaining_pieces:
            seat.passed = True

        spec = PIECE_MAP[piece_id]
        self.last_placement = {
            "seat_id": seat.seat_id,
            "seat_index": seat.seat_index,
            "piece_id": piece_id,
            "cells": [[r, c] for r, c in abs_cells],
        }
        seat.last_action = f"落子 {spec.name}({spec.size}格)"
        extra_note = ""
        if not seat.remaining_pieces:
            extra_note = f" 全部 21 块星砖拼毕，获得 +{seat.bonus} 终局加分！"

        text = f"{seat.name} 在 ({row}, {col}) 拼入 {spec.name}（+{spec.size}格）。{extra_note}"
        self.status_text = text
        ev = self._record_event(
            "place",
            text,
            seat_id=seat.seat_id,
            piece_id=piece_id,
            cells=[[r, c] for r, c in abs_cells],
        )
        fin = self._advance_turn()
        if fin is not None:
            return fin
        self.status_text = f"{seat.name} 拼入 {spec.name}，轮到 {self.current_seat.name} 落砖。"
        return ev

    def _action_pass(self, seat: BlokusSeat) -> dict[str, Any]:
        seat.passed = True
        seat.last_action = "宣告停手"
        text = f"{seat.name} 宣告本局停手（当前 {seat.score} 分）。"
        self.status_text = text
        ev = self._record_event("pass", text, seat_id=seat.seat_id)
        fin = self._advance_turn()
        if fin is not None:
            return fin
        self.status_text = f"{seat.name} 停手，轮到 {self.current_seat.name} 落砖。"
        return ev

    def step_ai(self) -> dict[str, Any] | None:
        if self.finished:
            return None
        seat = self.current_seat
        if not seat.is_ai:
            return None
        move = self.find_legal_move(seat.seat_id, max_candidates=90)
        if move is None:
            return self._action_pass(seat)
        return self._action_place(seat, move)

    # ------------------------------------------------------------------
    # Public Snapshot
    # ------------------------------------------------------------------

    def public_snapshot(
        self, viewer_visitor_number: int | None = None
    ) -> dict[str, Any]:
        viewer_seat = self.seat_for_visitor(viewer_visitor_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        active_seat_id = self.current_seat_id

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "seat_index": seat.seat_index,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "color": seat.color,
                    "color_label": SEAT_COLOR_LABELS_ZH.get(seat.color, seat.color),
                    "start_corner": list(seat.start_corner),
                    "remaining_pieces": list(seat.remaining_pieces),
                    "remaining_count": len(seat.remaining_pieces),
                    "placed_squares": seat.placed_squares,
                    "bonus": seat.bonus,
                    "score": seat.score,
                    "passed": seat.passed,
                    "is_current": (not self.finished and seat.seat_id == active_seat_id),
                    "last_action": seat.last_action,
                }
            )

        can_act = (
            not self.finished
            and viewer_seat is not None
            and viewer_seat.seat_id == active_seat_id
        )
        hint_move = self._get_current_hint()

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "board_size": self.board_size,
            "board": [list(row) for row in self.board],
            "last_placement": dict(self.last_placement) if self.last_placement else None,
            "current_seat_id": active_seat_id,
            "viewer_seat_id": viewer_seat_id,
            "can_act": can_act,
            "legal_hint_move": hint_move,
            "my_remaining_pieces": (
                list(viewer_seat.remaining_pieces) if viewer_seat is not None else []
            ),
            "pieces_meta": [p.as_dict() for p in POLYOMINO_SPECS],
            "seats": seats_view,
            "finished": self.finished,
            "winner": self.winner,
            "winner_seat_ids": list(self.winner_seat_ids),
            "seq": self.seq,
            "status_text": self.status_text,
            "event_log": [dict(ev) for ev in self.event_log[-12:]],
        }
