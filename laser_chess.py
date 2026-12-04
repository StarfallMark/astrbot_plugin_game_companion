from __future__ import annotations

import random
import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

LaserActor = Literal["human", "bot"]
LaserWinner = Literal["human", "bot", "draw", ""]
PieceType = Literal["sphinx", "pharaoh", "anubis", "pyramid", "scarab"]
MoveAction = Literal["move", "rotate_cw", "rotate_ccw"]

ROWS = 8
COLS = 10
MAX_RAY_STEPS = 160
MAX_MOVES_DRAW = 200

DIR_N = 0
DIR_E = 1
DIR_S = 2
DIR_W = 3
DIR_NAMES: tuple[str, ...] = ("N", "E", "S", "W")
DIR_DELTAS: tuple[tuple[int, int], ...] = (
    (-1, 0),  # 0 = North
    (0, 1),   # 1 = East
    (1, 0),   # 2 = South
    (0, -1),  # 3 = West
)

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
VALID_PIECE_TYPES: frozenset[str] = frozenset(
    {"sphinx", "pharaoh", "anubis", "pyramid", "scarab"}
)
SCARAB_SWAPPABLE: frozenset[str] = frozenset({"anubis", "pyramid"})
EIGHT_DIRS: tuple[tuple[int, int], ...] = (
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
)

SPHINX_POS: dict[LaserActor, tuple[int, int]] = {
    "human": (7, 9),
    "bot": (0, 0),
}
SPHINX_ALLOWED_ORIS: dict[LaserActor, tuple[int, int]] = {
    "human": (DIR_N, DIR_W),  # (0, 3)
    "bot": (DIR_S, DIR_E),    # (2, 1)
}
RESERVED_CORNERS: frozenset[tuple[int, int]] = frozenset({(0, 0), (7, 9)})

# Exact 45-degree single-sided Pyramid mirror reflection table.
# Key: (piece_ori, enter_face), where enter_face = (beam_travel_dir + 2) % 4
# represents which side of the square the incoming beam strikes:
#   enter_face 0 = incoming from North (beam traveling South)
#   enter_face 1 = incoming from East  (beam traveling West)
#   enter_face 2 = incoming from South (beam traveling North)
#   enter_face 3 = incoming from West  (beam traveling East)
# Value: reflected outgoing beam travel_dir (0=N, 1=E, 2=S, 3=W).
# Any (piece_ori, enter_face) pair absent from this table hits the opaque
# back of the pyramid and destroys it!
#
#   ori=0 (reflective faces N & E): from N -> E, from E -> N; from S/W -> destroyed
#   ori=1 (reflective faces E & S): from E -> S, from S -> E; from W/N -> destroyed
#   ori=2 (reflective faces S & W): from S -> W, from W -> S; from N/E -> destroyed
#   ori=3 (reflective faces W & N): from W -> N, from N -> W; from E/S -> destroyed
PYRAMID_REFLECT: dict[tuple[int, int], int] = {
    (0, DIR_N): DIR_E,
    (0, DIR_E): DIR_N,
    (1, DIR_E): DIR_S,
    (1, DIR_S): DIR_E,
    (2, DIR_S): DIR_W,
    (2, DIR_W): DIR_S,
    (3, DIR_W): DIR_N,
    (3, DIR_N): DIR_W,
}

# Exact double-sided Scarab crystal reflection table (indestructible).
# Key: (ori % 2, enter_face) -> outgoing beam travel_dir.
#   ori in (0, 2) -> "/" diagonal (SW-to-NE):
#     from N -> W, from W -> N, from S -> E, from E -> S
#   ori in (1, 3) -> "\" diagonal (NW-to-SE):
#     from N -> E, from E -> N, from S -> W, from W -> S
SCARAB_REFLECT: dict[tuple[int, int], int] = {
    (0, DIR_N): DIR_W,
    (0, DIR_W): DIR_N,
    (0, DIR_S): DIR_E,
    (0, DIR_E): DIR_S,
    (1, DIR_N): DIR_E,
    (1, DIR_E): DIR_N,
    (1, DIR_S): DIR_W,
    (1, DIR_W): DIR_S,
}

_PIECE_VALUES: dict[str, int] = {
    "pharaoh": 100_000,
    "anubis": 380,
    "pyramid": 320,
    "scarab": 0,
    "sphinx": 0,
}

# Classic Khet-inspired 180-degree symmetric opening layout for Bot (Amber, top).
# Human (Emerald, bottom) mirrors each piece to (7 - r, 9 - c) with (ori + 2) % 4.
# Each side has: 1 Sphinx, 1 Pharaoh, 2 Anubis, 7 Pyramids, 2 Scarabs (13 total).
_CLASSIC_BOT_SETUP: tuple[tuple[int, int, PieceType, int], ...] = (
    (0, 0, "sphinx", DIR_S),
    (0, 4, "anubis", DIR_S),
    (0, 5, "pharaoh", DIR_S),
    (0, 6, "anubis", DIR_S),
    (0, 7, "pyramid", 1),
    (1, 2, "pyramid", 2),
    (3, 0, "pyramid", 0),
    (3, 4, "scarab", 1),
    (3, 5, "scarab", 0),
    (3, 7, "pyramid", 1),
    (4, 0, "pyramid", 1),
    (4, 7, "pyramid", 0),
    (5, 6, "pyramid", 1),
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _opponent_of(actor: LaserActor) -> LaserActor:
    return "bot" if actor == "human" else "human"


@dataclass(slots=True)
class LaserPiece:
    """One optical chess piece on the 8x10 Laser Mirror Chess board."""

    type: PieceType
    owner: LaserActor
    ori: int = 0

    def __post_init__(self) -> None:
        if self.type not in VALID_PIECE_TYPES:
            raise ValueError(f"未知棋子类型：{self.type}")
        if self.owner not in {"human", "bot"}:
            raise ValueError(f"未知归属方：{self.owner}")
        if not _is_strict_int(self.ori):
            raise ValueError("棋子朝向必须是整数 0..3")
        self.ori = self.ori % 4

    def copy(self) -> LaserPiece:
        return LaserPiece(type=self.type, owner=self.owner, ori=self.ori)

    def as_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "owner": self.owner,
            "ori": self.ori,
        }


def build_classic_board() -> list[list[LaserPiece | None]]:
    """Build the classic 180-degree symmetric 8x10 Laser Mirror Chess starting board."""
    board: list[list[LaserPiece | None]] = [
        [None for _ in range(COLS)] for _ in range(ROWS)
    ]
    for r, c, ptype, ori in _CLASSIC_BOT_SETUP:
        board[r][c] = LaserPiece(type=ptype, owner="bot", ori=ori)
        hr, hc = ROWS - 1 - r, COLS - 1 - c
        hori = (ori + 2) % 4
        board[hr][hc] = LaserPiece(type=ptype, owner="human", ori=hori)
    return board


@dataclass(slots=True)
class LaserChessGame:
    """Authoritative 8x10 Laser Mirror Chess (星镜折射) engine with 3-difficulty AI."""

    difficulty: Difficulty = "normal"
    first_actor: Literal["human", "bot", "random"] = "human"
    board: list[list[LaserPiece | None]] = field(default_factory=build_classic_board)
    turn: LaserActor = "human"
    winner: LaserWinner = ""
    draw: bool = False
    win_reason: str = ""
    move_count: int = 0
    action_seq: int = 0
    max_kill_bounces: int = 0
    last_laser: dict[str, Any] | None = None
    turn_events: list[dict[str, Any]] = field(default_factory=list)
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if self.first_actor == "random":
            starter: LaserActor = secrets.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter

        if len(self.board) != ROWS or any(len(row) != COLS for row in self.board):
            raise ValueError("星镜折射棋盘必须是 8×10")

    @property
    def finished(self) -> bool:
        return self.winner != ""

    @property
    def event_seq(self) -> int:
        return self.action_seq

    def trace_laser(self, owner: LaserActor) -> dict[str, Any]:
        """Trace ``owner``'s Sphinx laser deterministically without mutating board state."""
        if owner not in {"human", "bot"}:
            raise ValueError("激光归属方必须是 human 或 bot")

        sphinx_pos = self._find_sphinx(owner)
        if sphinx_pos is None:
            return {
                "owner": owner,
                "origin": None,
                "origin_dir": 0,
                "segments": [],
                "bounces": [],
                "outcome": "out_of_bounds",
                "hit": None,
                "bounce_count": 0,
                "steps": 0,
                "loop_guard_triggered": False,
            }

        sr, sc = sphinx_pos
        sphinx = self.board[sr][sc]
        assert sphinx is not None
        cur_dir = sphinx.ori
        dr, dc = DIR_DELTAS[cur_dir]

        segments: list[dict[str, Any]] = []
        bounces: list[dict[str, Any]] = []
        seg_r, seg_c = sr, sc
        r, c = sr + dr, sc + dc
        steps = 0
        outcome: Literal["out_of_bounds", "absorbed", "destroyed"] = "out_of_bounds"
        hit: dict[str, Any] | None = None
        loop_guard_triggered = False

        while steps < MAX_RAY_STEPS:
            if not (0 <= r < ROWS and 0 <= c < COLS):
                segments.append(
                    {
                        "from_r": seg_r,
                        "from_c": seg_c,
                        "to_r": r,
                        "to_c": c,
                        "dir": cur_dir,
                    }
                )
                outcome = "out_of_bounds"
                hit = None
                break

            steps += 1
            piece = self.board[r][c]
            if piece is None:
                r += dr
                c += dc
                continue

            segments.append(
                {
                    "from_r": seg_r,
                    "from_c": seg_c,
                    "to_r": r,
                    "to_c": c,
                    "dir": cur_dir,
                }
            )
            enter_face = (cur_dir + 2) % 4

            if piece.type == "sphinx":
                outcome = "absorbed"
                hit = {
                    "r": r,
                    "c": c,
                    "piece_type": "sphinx",
                    "owner": piece.owner,
                }
                break

            if piece.type == "pharaoh":
                outcome = "destroyed"
                hit = {
                    "r": r,
                    "c": c,
                    "piece_type": "pharaoh",
                    "owner": piece.owner,
                }
                break

            if piece.type == "anubis":
                if enter_face == piece.ori:
                    outcome = "absorbed"
                else:
                    outcome = "destroyed"
                hit = {
                    "r": r,
                    "c": c,
                    "piece_type": "anubis",
                    "owner": piece.owner,
                }
                break

            if piece.type == "pyramid":
                reflected = PYRAMID_REFLECT.get((piece.ori, enter_face))
                if reflected is None:
                    outcome = "destroyed"
                    hit = {
                        "r": r,
                        "c": c,
                        "piece_type": "pyramid",
                        "owner": piece.owner,
                    }
                    break
                bounces.append(
                    {
                        "r": r,
                        "c": c,
                        "in_dir": cur_dir,
                        "out_dir": reflected,
                        "piece_type": "pyramid",
                        "owner": piece.owner,
                    }
                )
                cur_dir = reflected
                dr, dc = DIR_DELTAS[cur_dir]
                seg_r, seg_c = r, c
                r += dr
                c += dc
                continue

            # piece.type == "scarab" (indestructible 2-sided mirror)
            reflected = SCARAB_REFLECT[(piece.ori % 2, enter_face)]
            bounces.append(
                {
                    "r": r,
                    "c": c,
                    "in_dir": cur_dir,
                    "out_dir": reflected,
                    "piece_type": "scarab",
                    "owner": piece.owner,
                }
            )
            cur_dir = reflected
            dr, dc = DIR_DELTAS[cur_dir]
            seg_r, seg_c = r, c
            r += dr
            c += dc
        else:
            loop_guard_triggered = True
            outcome = "absorbed"
            hit = None
            last_r = max(0, min(ROWS - 1, r - dr))
            last_c = max(0, min(COLS - 1, c - dc))
            if (last_r, last_c) != (seg_r, seg_c):
                segments.append(
                    {
                        "from_r": seg_r,
                        "from_c": seg_c,
                        "to_r": last_r,
                        "to_c": last_c,
                        "dir": cur_dir,
                    }
                )

        return {
            "owner": owner,
            "origin": [sr, sc],
            "origin_dir": sphinx.ori,
            "segments": segments,
            "bounces": bounces,
            "outcome": outcome,
            "hit": hit,
            "bounce_count": len(bounces),
            "steps": steps,
            "loop_guard_triggered": loop_guard_triggered,
        }

    def preview_laser(self, owner: LaserActor) -> dict[str, Any]:
        """Read-only laser preview alias for UI/AI inspection."""
        return self.trace_laser(owner)

    def legal_actions_for(self, actor: LaserActor, r: int, c: int) -> dict[str, Any]:
        """Return all legal moves and rotations for ``actor``'s piece at ``(r, c)``."""
        if (
            self.finished
            or actor not in {"human", "bot"}
            or not _is_strict_int(r)
            or not _is_strict_int(c)
            or not (0 <= r < ROWS and 0 <= c < COLS)
        ):
            return {
                "r": r,
                "c": c,
                "moves": [],
                "can_rotate_cw": False,
                "can_rotate_ccw": False,
            }

        piece = self.board[r][c]
        if piece is None or piece.owner != actor:
            return {
                "r": r,
                "c": c,
                "moves": [],
                "can_rotate_cw": False,
                "can_rotate_ccw": False,
            }

        if piece.type == "sphinx":
            allowed = SPHINX_ALLOWED_ORIS[actor]
            cw_ori = (piece.ori + 1) % 4
            ccw_ori = (piece.ori - 1) % 4
            return {
                "r": r,
                "c": c,
                "moves": [],
                "can_rotate_cw": cw_ori in allowed,
                "can_rotate_ccw": ccw_ori in allowed,
            }

        moves: list[dict[str, Any]] = []
        for dr, dc in EIGHT_DIRS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < ROWS and 0 <= nc < COLS):
                continue
            if (nr, nc) in RESERVED_CORNERS:
                continue
            target = self.board[nr][nc]
            if target is None:
                moves.append({"to_r": nr, "to_c": nc, "swap": False})
            elif piece.type == "scarab" and target.type in SCARAB_SWAPPABLE:
                moves.append({"to_r": nr, "to_c": nc, "swap": True})

        return {
            "r": r,
            "c": c,
            "moves": moves,
            "can_rotate_cw": True,
            "can_rotate_ccw": True,
        }

    def all_legal_actions(self, actor: LaserActor) -> list[dict[str, Any]]:
        """Enumerate every legal action dict for ``actor``."""
        if self.finished or actor not in {"human", "bot"}:
            return []
        actions: list[dict[str, Any]] = []
        for r in range(ROWS):
            for c in range(COLS):
                piece = self.board[r][c]
                if piece is None or piece.owner != actor:
                    continue
                info = self.legal_actions_for(actor, r, c)
                for mv in info["moves"]:
                    actions.append(
                        {
                            "from_r": r,
                            "from_c": c,
                            "action": "move",
                            "to_r": mv["to_r"],
                            "to_c": mv["to_c"],
                        }
                    )
                if info["can_rotate_cw"]:
                    actions.append(
                        {
                            "from_r": r,
                            "from_c": c,
                            "action": "rotate_cw",
                            "to_r": None,
                            "to_c": None,
                        }
                    )
                if info["can_rotate_ccw"]:
                    actions.append(
                        {
                            "from_r": r,
                            "from_c": c,
                            "action": "rotate_ccw",
                            "to_r": None,
                            "to_c": None,
                        }
                    )
        return actions

    def apply_move(
        self,
        actor: LaserActor,
        *,
        from_r: int,
        from_c: int,
        action: MoveAction,
        to_r: int | None = None,
        to_c: int | None = None,
    ) -> dict[str, Any]:
        """Execute one legal move or rotation for ``actor``, then fire ``actor``'s laser."""
        if self.finished:
            raise ValueError("本局星镜折射已经结束")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方行动")
        if not (_is_strict_int(from_r) and _is_strict_int(from_c)):
            raise ValueError("棋子坐标必须是整数")
        if not (0 <= from_r < ROWS and 0 <= from_c < COLS):
            raise ValueError("棋子坐标超出 8×10 棋盘范围")
        if action not in {"move", "rotate_cw", "rotate_ccw"}:
            raise ValueError("操作类型必须是 move、rotate_cw 或 rotate_ccw")

        piece = self.board[from_r][from_c]
        if piece is None:
            raise ValueError("该格子没有棋子")
        if piece.owner != actor:
            raise ValueError("不能操作对手的棋子")

        swapped = False
        dest_r, dest_c = from_r, from_c
        prev_ori = piece.ori

        if action in {"rotate_cw", "rotate_ccw"}:
            delta = 1 if action == "rotate_cw" else -1
            new_ori = (piece.ori + delta) % 4
            if piece.type == "sphinx" and new_ori not in SPHINX_ALLOWED_ORIS[actor]:
                raise ValueError("激光塔只能朝向棋盘内侧的两个方向旋转")
            piece.ori = new_ori
        else:
            if piece.type == "sphinx":
                raise ValueError("激光塔固定在角落，只能转向不能移动")
            if not (_is_strict_int(to_r) and _is_strict_int(to_c)):
                raise ValueError("移动目标坐标必须是整数")
            assert to_r is not None and to_c is not None
            if not (0 <= to_r < ROWS and 0 <= to_c < COLS):
                raise ValueError("目标坐标超出 8×10 棋盘范围")
            if max(abs(to_r - from_r), abs(to_c - from_c)) != 1:
                raise ValueError("每次只能向周围 8 方向移动 1 格")
            if (to_r, to_c) in RESERVED_CORNERS:
                raise ValueError("不能进入激光塔所在角落")

            target = self.board[to_r][to_c]
            if target is None:
                self.board[to_r][to_c] = piece
                self.board[from_r][from_c] = None
            elif piece.type == "scarab" and target.type in SCARAB_SWAPPABLE:
                self.board[to_r][to_c] = piece
                self.board[from_r][from_c] = target
                swapped = True
            else:
                raise ValueError("目标格已有棋子，只有双面棱镜可与相邻神盾或单面镜互换")
            dest_r, dest_c = to_r, to_c

        self.move_count += 1

        # Fire actor's laser after movement/rotation
        laser = self.trace_laser(actor)
        destroyed: dict[str, Any] | None = None

        if laser["outcome"] == "destroyed" and laser["hit"] is not None:
            hit = laser["hit"]
            hr, hc = hit["r"], hit["c"]
            self.board[hr][hc] = None
            destroyed = dict(hit)

            if hit["piece_type"] == "pharaoh":
                loser: LaserActor = hit["owner"]
                self.winner = _opponent_of(loser)
                self.win_reason = (
                    "self_pharaoh_destroyed"
                    if loser == actor
                    else "pharaoh_destroyed"
                )
                if self.winner == "human" and actor == "human" and loser == "bot":
                    self.max_kill_bounces = max(
                        self.max_kill_bounces, int(laser["bounce_count"])
                    )

        if not self.finished:
            if self.move_count >= MAX_MOVES_DRAW:
                self.winner = "draw"
                self.draw = True
                self.win_reason = "move_limit"
            else:
                self.turn = _opponent_of(actor)

        self.last_laser = laser
        event: dict[str, Any] = {
            "actor": actor,
            "action_kind": action,
            "move": {
                "from_r": from_r,
                "from_c": from_c,
                "to_r": dest_r,
                "to_c": dest_c,
                "action": action,
                "piece_type": piece.type,
                "swapped": swapped,
                "prev_ori": prev_ori,
                "new_ori": piece.ori,
            },
            "laser": laser,
            "destroyed": destroyed,
            "finished": self.finished,
            "winner": self.winner,
            "win_reason": self.win_reason,
        }
        self._record_event(event, actor=actor)
        return dict(event)

    def resign(self, actor: LaserActor = "human") -> dict[str, Any]:
        """Forfeit the match cleanly for ``actor``."""
        if self.finished:
            raise ValueError("本局星镜折射已经结束")
        if actor not in {"human", "bot"}:
            raise ValueError("认输方必须是 human 或 bot")
        self.winner = _opponent_of(actor)
        self.win_reason = "resign"
        event: dict[str, Any] = {
            "actor": actor,
            "action_kind": "resign",
            "move": None,
            "laser": None,
            "destroyed": None,
            "finished": True,
            "winner": self.winner,
            "win_reason": self.win_reason,
        }
        self._record_event(event, actor=actor)
        return dict(event)

    def resign_human(self) -> dict[str, Any]:
        """Convenience alias for ``resign('human')``."""
        return self.resign("human")

    def choose_bot_action(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
        time_limit: float = 0.065,
    ) -> dict[str, Any]:
        """Choose a fast tactical Bot action (< 80ms) with zero LLM tokens."""
        if self.finished or self.turn != "bot":
            raise ValueError("现在不是 Bot 的回合")
        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        actions = self.all_legal_actions("bot")
        if not actions:
            raise ValueError("Bot 当前没有合法行动")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        deadline = time.monotonic() + max(0.015, min(float(time_limit), 0.25))

        # 1-ply evaluation across all legal bot actions
        immediate_wins: list[tuple[int, dict[str, Any]]] = []
        non_suicide: list[tuple[float, dict[str, Any]]] = []
        all_scored: list[tuple[float, dict[str, Any]]] = []

        for act in actions:
            undo_info = self._apply_raw(act)
            laser = self.trace_laser("bot")
            hit = laser["hit"] if laser["outcome"] == "destroyed" else None

            if hit is not None and hit["piece_type"] == "pharaoh":
                if hit["owner"] == "human":
                    immediate_wins.append((int(laser["bounce_count"]), act))
                    all_scored.append((1_000_000.0 + laser["bounce_count"] * 5.0, act))
                    self._undo_raw(undo_info)
                    continue
                # Self-Pharaoh kill — strictly avoid!
                all_scored.append((-1_000_000.0, act))
                self._undo_raw(undo_info)
                continue

            removed_piece: LaserPiece | None = None
            if hit is not None:
                hr, hc = hit["r"], hit["c"]
                removed_piece = self.board[hr][hc]
                self.board[hr][hc] = None

            score = self._evaluate_after_bot_move(laser, hit, check_opp_beam=(level != "easy"))

            if removed_piece is not None and hit is not None:
                self.board[hit["r"]][hit["c"]] = removed_piece
            self._undo_raw(undo_info)

            non_suicide.append((score, act))
            all_scored.append((score, act))

        if immediate_wins:
            immediate_wins.sort(key=lambda item: item[0], reverse=True)
            if level != "easy" or rng.random() < 0.85 or not non_suicide:
                return dict(immediate_wins[0][1])

        if not non_suicide:
            # Forced suicide fallback
            all_scored.sort(key=lambda item: item[0], reverse=True)
            return dict(all_scored[0][1])

        non_suicide.sort(key=lambda item: item[0], reverse=True)

        if level == "easy":
            pool = non_suicide[: min(6, len(non_suicide))]
            weights = [len(pool) - idx for idx in range(len(pool))]
            return dict(rng.choices([act for _s, act in pool], weights=weights, k=1)[0])

        if level == "normal":
            # Check top 8 candidates against immediate human Pharaoh mate if budget allows
            refined: list[tuple[float, dict[str, Any]]] = []
            human_replies_checked = 0
            for base_score, act in non_suicide[:8]:
                if time.monotonic() >= deadline and human_replies_checked >= 2:
                    refined.append((base_score, act))
                    continue
                penalty = self._worst_human_reply_penalty(act, deadline=deadline, fast=True)
                human_replies_checked += 1
                refined.append((base_score - penalty * 0.85, act))
            refined.sort(key=lambda item: item[0], reverse=True)
            best_score = refined[0][0]
            near = [act for val, act in refined if val >= best_score - 12.0]
            return dict(rng.choice(near))

        # Hard: 2-ply tactical search over top 16 candidate moves
        best_act = non_suicide[0][1]
        best_val = -1e12
        candidates = non_suicide[: min(16, len(non_suicide))]
        for idx, (base_score, act) in enumerate(candidates):
            if idx >= 4 and time.monotonic() >= deadline:
                break
            worst_reply = self._worst_human_reply_penalty(act, deadline=deadline, fast=False)
            val = base_score - worst_reply
            if val > best_val:
                best_val = val
                best_act = act
        return dict(best_act)

    def snapshot(self) -> dict[str, Any]:
        """Return browser-safe full Laser Mirror Chess state."""
        legal_map: dict[str, dict[str, Any]] = {}
        if not self.finished:
            for r in range(ROWS):
                for c in range(COLS):
                    piece = self.board[r][c]
                    if piece is not None and piece.owner == self.turn:
                        legal_map[f"{r},{c}"] = self.legal_actions_for(self.turn, r, c)

        return {
            "kind": "laser_chess",
            "rows": ROWS,
            "cols": COLS,
            "board": [
                [cell.as_dict() if cell is not None else None for cell in row]
                for row in self.board
            ],
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "win_reason": self.win_reason,
            "difficulty": self.difficulty,
            "move_count": self.move_count,
            "action_seq": self.action_seq,
            "event_seq": self.action_seq,
            "max_kill_bounces": self.max_kill_bounces,
            "sphinx_pos": {side: list(pos) for side, pos in SPHINX_POS.items()},
            "piece_counts": self._piece_counts(),
            "last_laser": dict(self.last_laser) if self.last_laser else None,
            "legal_actions": legal_map,
            "turn_events": [dict(ev) for ev in self.turn_events],
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(ev) for ev in self.history[-24:]],
        }

    def public_snapshot(self) -> dict[str, Any]:
        """Alias for ``snapshot()``."""
        return self.snapshot()

    def _find_sphinx(self, owner: LaserActor) -> tuple[int, int] | None:
        sr, sc = SPHINX_POS[owner]
        piece = self.board[sr][sc]
        if piece is not None and piece.type == "sphinx" and piece.owner == owner:
            return sr, sc
        for r in range(ROWS):
            for c in range(COLS):
                cell = self.board[r][c]
                if cell is not None and cell.type == "sphinx" and cell.owner == owner:
                    return r, c
        return None

    def _find_pharaoh(self, owner: LaserActor) -> tuple[int, int] | None:
        for r in range(ROWS):
            for c in range(COLS):
                cell = self.board[r][c]
                if cell is not None and cell.type == "pharaoh" and cell.owner == owner:
                    return r, c
        return None

    def _piece_counts(self) -> dict[str, int]:
        human_cnt = 0
        bot_cnt = 0
        for row in self.board:
            for cell in row:
                if cell is None:
                    continue
                if cell.owner == "human":
                    human_cnt += 1
                else:
                    bot_cnt += 1
        return {"human": human_cnt, "bot": bot_cnt}

    def _compact_state(self) -> dict[str, Any]:
        return {
            "board": [
                [cell.as_dict() if cell is not None else None for cell in row]
                for row in self.board
            ],
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "move_count": self.move_count,
            "piece_counts": self._piece_counts(),
        }

    def _record_event(self, event: dict[str, Any], *, actor: LaserActor) -> None:
        self.action_seq += 1
        event["seq"] = self.action_seq
        event["state_after"] = self._compact_state()
        copied = dict(event)
        if actor == "human":
            self.turn_events = [copied]
        else:
            if self.turn_events and self.turn_events[-1]["actor"] == "human":
                self.turn_events.append(copied)
            else:
                self.turn_events = [copied]
        self.last_event = copied
        self.history.append(copied)
        del self.history[:-48]

    def _apply_raw(self, act: dict[str, Any]) -> tuple[Any, ...]:
        fr, fc = act["from_r"], act["from_c"]
        action = act["action"]
        piece = self.board[fr][fc]
        assert piece is not None
        if action == "rotate_cw":
            prev_ori = piece.ori
            piece.ori = (piece.ori + 1) % 4
            return ("rot", fr, fc, prev_ori)
        if action == "rotate_ccw":
            prev_ori = piece.ori
            piece.ori = (piece.ori - 1) % 4
            return ("rot", fr, fc, prev_ori)
        tr, tc = act["to_r"], act["to_c"]
        target = self.board[tr][tc]
        self.board[tr][tc] = piece
        self.board[fr][fc] = target
        return ("move", fr, fc, tr, tc, piece, target)

    def _undo_raw(self, undo_info: tuple[Any, ...]) -> None:
        if undo_info[0] == "rot":
            _, fr, fc, prev_ori = undo_info
            piece = self.board[fr][fc]
            if piece is not None:
                piece.ori = prev_ori
        else:
            _, fr, fc, tr, tc, piece, target = undo_info
            self.board[fr][fc] = piece
            self.board[tr][tc] = target

    def _evaluate_after_bot_move(
        self,
        bot_laser: dict[str, Any],
        hit: dict[str, Any] | None,
        *,
        check_opp_beam: bool,
    ) -> float:
        score = 0.0

        # Immediate capture / self-damage from bot's laser
        if hit is not None:
            val = _PIECE_VALUES.get(hit["piece_type"], 0)
            if hit["owner"] == "human":
                score += val * 1.15 + bot_laser["bounce_count"] * 4.0
            else:
                score -= val * 1.25

        # Static board evaluation: material, Pharaoh guard, mirror centrality
        bot_pharaoh = self._find_pharaoh("bot")
        human_pharaoh = self._find_pharaoh("human")
        for r in range(ROWS):
            for c in range(COLS):
                piece = self.board[r][c]
                if piece is None:
                    continue
                sign = 1.0 if piece.owner == "bot" else -1.0
                score += sign * _PIECE_VALUES.get(piece.type, 0)
                center_bonus = max(0.0, 6.0 - (abs(r - 3.5) + abs(c - 4.5)))
                if piece.type == "scarab":
                    score += sign * center_bonus * 4.5
                elif piece.type == "pyramid":
                    score += sign * center_bonus * 1.8
                elif piece.type == "anubis":
                    own_p = bot_pharaoh if piece.owner == "bot" else human_pharaoh
                    if own_p is not None:
                        dist = max(abs(r - own_p[0]), abs(c - own_p[1]))
                        if dist == 1:
                            score += sign * 26.0

        # Reward aiming our laser closer to the enemy Pharaoh
        if human_pharaoh is not None and bot_laser["segments"]:
            best_dist = 99
            hpr, hpc = human_pharaoh
            for seg in bot_laser["segments"]:
                d1 = abs(seg["to_r"] - hpr) + abs(seg["to_c"] - hpc)
                if d1 < best_dist:
                    best_dist = d1
            score += max(0, 14 - best_dist) * 3.0

        # Static opponent laser threat check
        if check_opp_beam:
            opp_laser = self.trace_laser("human")
            opp_hit = opp_laser["hit"] if opp_laser["outcome"] == "destroyed" else None
            if opp_hit is not None:
                if opp_hit["owner"] == "bot":
                    if opp_hit["piece_type"] == "pharaoh":
                        score -= 750_000.0
                    else:
                        score -= _PIECE_VALUES.get(opp_hit["piece_type"], 0) * 0.72
                elif opp_hit["piece_type"] != "pharaoh":
                    score += _PIECE_VALUES.get(opp_hit["piece_type"], 0) * 0.25

        return score

    def _worst_human_reply_penalty(
        self,
        bot_act: dict[str, Any],
        *,
        deadline: float,
        fast: bool,
    ) -> float:
        """Compute the strongest immediate tactical reply available to Human after ``bot_act``."""
        undo_bot = self._apply_raw(bot_act)
        bot_laser = self.trace_laser("bot")
        bot_hit = bot_laser["hit"] if bot_laser["outcome"] == "destroyed" else None
        removed_by_bot: LaserPiece | None = None
        if bot_hit is not None:
            removed_by_bot = self.board[bot_hit["r"]][bot_hit["c"]]
            self.board[bot_hit["r"]][bot_hit["c"]] = None

        worst_penalty = 0.0
        human_actions = self.all_legal_actions("human")
        if fast and len(human_actions) > 48:
            # Prioritize rotations & central pieces for fast normal-mode check
            human_actions.sort(
                key=lambda a: (
                    0 if a["action"] != "move" else 1,
                    abs(a["from_r"] - 3.5) + abs(a["from_c"] - 4.5),
                )
            )
            human_actions = human_actions[:48]

        for idx, h_act in enumerate(human_actions):
            if (idx & 15) == 0 and time.monotonic() >= deadline:
                break
            undo_h = self._apply_raw(h_act)
            h_laser = self.trace_laser("human")
            h_hit = h_laser["hit"] if h_laser["outcome"] == "destroyed" else None
            self._undo_raw(undo_h)

            if h_hit is None:
                continue
            if h_hit["owner"] == "human" and h_hit["piece_type"] == "pharaoh":
                continue  # Human wouldn't suicide their own Pharaoh
            if h_hit["owner"] == "bot":
                if h_hit["piece_type"] == "pharaoh":
                    worst_penalty = 900_000.0
                    break
                val = float(_PIECE_VALUES.get(h_hit["piece_type"], 0))
                if val > worst_penalty:
                    worst_penalty = val

        if removed_by_bot is not None and bot_hit is not None:
            self.board[bot_hit["r"]][bot_hit["c"]] = removed_by_bot
        self._undo_raw(undo_bot)
        return worst_penalty
