from __future__ import annotations

import random
import secrets
import time
from typing import Any, Literal

from .gomoku import Difficulty

ChessActor = Literal["human", "bot"]
ChessWinner = Literal["human", "bot", "draw", ""]
ChessColor = Literal["w", "b"]

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
VALID_PROMOTIONS: tuple[str, ...] = ("Q", "R", "B", "N")
FILES: str = "abcdefgh"
RANKS: str = "87654321"

KNIGHT_OFFSETS: tuple[tuple[int, int], ...] = (
    (-2, -1),
    (-2, 1),
    (-1, -2),
    (-1, 2),
    (1, -2),
    (1, 2),
    (2, -1),
    (2, 1),
)
KING_OFFSETS: tuple[tuple[int, int], ...] = (
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
)
BISHOP_DIRS: tuple[tuple[int, int], ...] = ((-1, -1), (-1, 1), (1, -1), (1, 1))
ROOK_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
QUEEN_DIRS: tuple[tuple[int, int], ...] = BISHOP_DIRS + ROOK_DIRS

PIECE_VALUES: dict[str, int] = {
    "P": 100,
    "N": 320,
    "B": 330,
    "R": 500,
    "Q": 900,
    "K": 20000,
}

# Piece-square tables from White's perspective (row 0 = rank 8, row 7 = rank 1)
_PST_PAWN: tuple[int, ...] = (
    0, 0, 0, 0, 0, 0, 0, 0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
    5, 5, 10, 25, 25, 10, 5, 5,
    0, 0, 0, 20, 20, 0, 0, 0,
    5, -5, -10, 0, 0, -10, -5, 5,
    5, 10, 10, -20, -20, 10, 10, 5,
    0, 0, 0, 0, 0, 0, 0, 0,
)
_PST_KNIGHT: tuple[int, ...] = (
    -50, -40, -30, -30, -30, -30, -40, -50,
    -40, -20, 0, 0, 0, 0, -20, -40,
    -30, 0, 10, 15, 15, 10, 0, -30,
    -30, 5, 15, 20, 20, 15, 5, -30,
    -30, 0, 15, 20, 20, 15, 0, -30,
    -30, 5, 10, 15, 15, 10, 5, -30,
    -40, -20, 0, 5, 5, 0, -20, -40,
    -50, -40, -30, -30, -30, -30, -40, -50,
)
_PST_BISHOP: tuple[int, ...] = (
    -20, -10, -10, -10, -10, -10, -10, -20,
    -10, 0, 0, 0, 0, 0, 0, -10,
    -10, 0, 5, 10, 10, 5, 0, -10,
    -10, 5, 5, 10, 10, 5, 5, -10,
    -10, 0, 10, 10, 10, 10, 0, -10,
    -10, 10, 10, 10, 10, 10, 10, -10,
    -10, 5, 0, 0, 0, 0, 5, -10,
    -20, -10, -10, -10, -10, -10, -10, -20,
)
_PST_ROOK: tuple[int, ...] = (
    0, 0, 0, 0, 0, 0, 0, 0,
    5, 10, 10, 10, 10, 10, 10, 5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    -5, 0, 0, 0, 0, 0, 0, -5,
    0, 0, 0, 5, 5, 0, 0, 0,
)
_PST_QUEEN: tuple[int, ...] = (
    -20, -10, -10, -5, -5, -10, -10, -20,
    -10, 0, 0, 0, 0, 0, 0, -10,
    -10, 0, 5, 5, 5, 5, 0, -10,
    -5, 0, 5, 5, 5, 5, 0, -5,
    0, 0, 5, 5, 5, 5, 0, -5,
    -10, 5, 5, 5, 5, 5, 0, -10,
    -10, 0, 5, 0, 0, 0, 0, -10,
    -20, -10, -10, -5, -5, -10, -10, -20,
)
_PST_KING_MID: tuple[int, ...] = (
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -20, -30, -30, -40, -40, -30, -30, -20,
    -10, -20, -20, -20, -20, -20, -20, -10,
    20, 20, 0, 0, 0, 0, 20, 20,
    20, 30, 10, 0, 0, 10, 30, 20,
)

_PST_WHITE: dict[str, tuple[int, ...]] = {
    "P": _PST_PAWN,
    "N": _PST_KNIGHT,
    "B": _PST_BISHOP,
    "R": _PST_ROOK,
    "Q": _PST_QUEEN,
    "K": _PST_KING_MID,
}


def _mirror_pst(table: tuple[int, ...]) -> tuple[int, ...]:
    out: list[int] = [0] * 64
    for r in range(8):
        mr = 7 - r
        for c in range(8):
            out[mr * 8 + c] = table[r * 8 + c]
    return tuple(out)


_PST_BLACK: dict[str, tuple[int, ...]] = {
    k: _mirror_pst(v) for k, v in _PST_WHITE.items()
}

MATE_SCORE = 100_000

# Move tuple: (from_sq, to_sq, promo, castle, is_ep)
# promo: "" | "Q" | "R" | "B" | "N"
# castle: "" | "K" | "Q"
MoveTuple = tuple[int, int, str, str, bool]


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _opp_color(color: ChessColor) -> ChessColor:
    return "b" if color == "w" else "w"


def _sq_name(sq: int) -> str:
    return f"{FILES[sq & 7]}{RANKS[sq >> 3]}"


def _initial_board() -> list[str]:
    board = [""] * 64
    back = ("R", "N", "B", "Q", "K", "B", "N", "R")
    for c, ptype in enumerate(back):
        board[c] = f"b{ptype}"
        board[8 + c] = "bP"
        board[48 + c] = "wP"
        board[56 + c] = f"w{ptype}"
    return board


class _SearchTimeout(Exception):
    pass


class ChessGame:
    """Full-rules Western Chess 1v1 engine with SAN notation and <80ms Alpha-Beta AI."""

    game_type: str = "chess"

    def __init__(
        self,
        side: str = "human_white",
        difficulty: Difficulty = "normal",
        *,
        seed: int | None = None,
    ) -> None:
        if difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        self.difficulty: Difficulty = difficulty
        self._rng = random.Random(seed) if seed is not None else random.Random(
            secrets.randbits(64)
        )

        norm_side = side.strip().lower() if isinstance(side, str) else "human_white"
        if norm_side in {"human_white", "white", "w"}:
            self.human_color: ChessColor = "w"
        elif norm_side in {"human_black", "black", "b"}:
            self.human_color = "b"
        elif norm_side == "random":
            self.human_color = self._rng.choice(("w", "b"))
        else:
            raise ValueError("执棋方必须是 human_white、human_black 或 random")

        self.bot_color: ChessColor = _opp_color(self.human_color)
        self._board: list[str] = _initial_board()
        self.active_color: ChessColor = "w"
        self._castling: str = "KQkq"
        self._ep_square: int | None = None
        self._halfmove_clock: int = 0
        self._king_sq: dict[ChessColor, int] = {"w": 60, "b": 4}

        self.finished: bool = False
        self.winner: ChessWinner = ""
        self.draw: bool = False
        self.move_count: int = 0
        self.seq: int = 0
        self.in_check: bool = False
        self.check_square: list[int] | None = None
        self.checkmate: bool = False
        self.stalemate: bool = False
        self.captured_by_white: list[str] = []
        self.captured_by_black: list[str] = []
        self.last_move: dict[str, Any] | None = None
        self.history: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._position_counts: dict[tuple[Any, ...], int] = {}
        self._record_position_key()

        side_cn = "白棋" if self.human_color == "w" else "黑棋"
        self.summary: str = f"星穹国际象棋开局：你执{side_cn}，白方先行。"
        self._add_event(self.summary)

    @property
    def turn(self) -> ChessActor:
        return "human" if self.active_color == self.human_color else "bot"

    def summary_text(self) -> str:
        return self.summary

    def _add_event(self, text: str) -> None:
        self.seq += 1
        self.events.append({"seq": self.seq, "text": text})
        if len(self.events) > 48:
            del self.events[:-48]

    def _serialize_board(self) -> list[list[Any]]:
        rows: list[list[Any]] = []
        b = self._board
        for r in range(8):
            row: list[Any] = []
            base = r * 8
            for c in range(8):
                piece = b[base + c]
                if not piece:
                    row.append("")
                else:
                    row.append({"color": piece[0], "type": piece[1]})
            rows.append(row)
        return rows

    def _position_key(self) -> tuple[Any, ...]:
        ep_key: int | None = None
        if self._ep_square is not None:
            ep_r, ep_c = self._ep_square >> 3, self._ep_square & 7
            pawn_r = ep_r + 1 if self.active_color == "w" else ep_r - 1
            want = f"{self.active_color}P"
            for dc in (-1, 1):
                nc = ep_c + dc
                if 0 <= nc < 8 and self._board[pawn_r * 8 + nc] == want:
                    ep_key = self._ep_square
                    break
        return (tuple(self._board), self.active_color, self._castling, ep_key)

    def _record_position_key(self) -> int:
        key = self._position_key()
        cnt = self._position_counts.get(key, 0) + 1
        self._position_counts[key] = cnt
        return cnt

    def _is_square_attacked(self, sq: int, by_color: ChessColor) -> bool:
        b = self._board
        r = sq >> 3
        c = sq & 7

        # Pawn attacks
        pawn = f"{by_color}P"
        pr = r + 1 if by_color == "w" else r - 1
        if 0 <= pr < 8:
            base = pr * 8
            if c > 0 and b[base + c - 1] == pawn:
                return True
            if c < 7 and b[base + c + 1] == pawn:
                return True

        # Knight attacks
        knight = f"{by_color}N"
        for dr, dc in KNIGHT_OFFSETS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 8 and 0 <= nc < 8 and b[nr * 8 + nc] == knight:
                return True

        # King attacks
        king = f"{by_color}K"
        for dr, dc in KING_OFFSETS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 8 and 0 <= nc < 8 and b[nr * 8 + nc] == king:
                return True

        # Diagonal rays (Bishop / Queen)
        bishop = f"{by_color}B"
        queen = f"{by_color}Q"
        for dr, dc in BISHOP_DIRS:
            nr, nc = r + dr, c + dc
            while 0 <= nr < 8 and 0 <= nc < 8:
                p = b[nr * 8 + nc]
                if p:
                    if p == bishop or p == queen:
                        return True
                    break
                nr += dr
                nc += dc

        # Orthogonal rays (Rook / Queen)
        rook = f"{by_color}R"
        for dr, dc in ROOK_DIRS:
            nr, nc = r + dr, c + dc
            while 0 <= nr < 8 and 0 <= nc < 8:
                p = b[nr * 8 + nc]
                if p:
                    if p == rook or p == queen:
                        return True
                    break
                nr += dr
                nc += dc

        return False

    def _is_in_check(self, color: ChessColor) -> bool:
        ksq = self._king_sq[color]
        return self._is_square_attacked(ksq, _opp_color(color))

    def _make_move_fast(self, move: MoveTuple) -> tuple[Any, ...]:
        from_sq, to_sq, promo, castle, is_ep = move
        b = self._board
        piece = b[from_sq]
        captured = b[to_sq]
        prev_castling = self._castling
        prev_ep = self._ep_square
        prev_halfmove = self._halfmove_clock
        prev_active = self.active_color
        color: ChessColor = "w" if piece[0] == "w" else "b"
        ptype = piece[1]
        prev_king_sq = self._king_sq[color]

        ep_cap_sq = -1
        ep_cap_piece = ""

        b[from_sq] = ""
        if is_ep:
            ep_cap_sq = (from_sq >> 3) * 8 + (to_sq & 7)
            ep_cap_piece = b[ep_cap_sq]
            b[ep_cap_sq] = ""

        b[to_sq] = f"{color}{promo}" if promo else piece

        if ptype == "K":
            self._king_sq[color] = to_sq
            if castle == "K":
                if color == "w":
                    b[63] = ""
                    b[61] = "wR"
                else:
                    b[7] = ""
                    b[5] = "bR"
            elif castle == "Q":
                if color == "w":
                    b[56] = ""
                    b[59] = "wR"
                else:
                    b[0] = ""
                    b[3] = "bR"

        # Update castling rights
        if self._castling:
            c_rights = self._castling
            if from_sq == 60 or to_sq == 60:
                c_rights = c_rights.replace("K", "").replace("Q", "")
            if from_sq == 63 or to_sq == 63:
                c_rights = c_rights.replace("K", "")
            if from_sq == 56 or to_sq == 56:
                c_rights = c_rights.replace("Q", "")
            if from_sq == 4 or to_sq == 4:
                c_rights = c_rights.replace("k", "").replace("q", "")
            if from_sq == 7 or to_sq == 7:
                c_rights = c_rights.replace("k", "")
            if from_sq == 0 or to_sq == 0:
                c_rights = c_rights.replace("q", "")
            self._castling = c_rights

        # En passant target
        if ptype == "P" and abs((to_sq >> 3) - (from_sq >> 3)) == 2:
            self._ep_square = (from_sq + to_sq) >> 1
        else:
            self._ep_square = None

        if ptype == "P" or captured or is_ep:
            self._halfmove_clock = 0
        else:
            self._halfmove_clock += 1

        self.active_color = _opp_color(color)
        return (
            move,
            piece,
            captured,
            ep_cap_sq,
            ep_cap_piece,
            prev_castling,
            prev_ep,
            prev_halfmove,
            prev_active,
            prev_king_sq,
        )

    def _unmake_move_fast(self, undo: tuple[Any, ...]) -> None:
        (
            move,
            piece,
            captured,
            ep_cap_sq,
            ep_cap_piece,
            prev_castling,
            prev_ep,
            prev_halfmove,
            prev_active,
            prev_king_sq,
        ) = undo
        from_sq, to_sq, _promo, castle, is_ep = move
        b = self._board
        color: ChessColor = "w" if piece[0] == "w" else "b"

        b[from_sq] = piece
        b[to_sq] = captured
        if is_ep and ep_cap_sq >= 0:
            b[ep_cap_sq] = ep_cap_piece

        if castle == "K":
            if color == "w":
                b[61] = ""
                b[63] = "wR"
            else:
                b[5] = ""
                b[7] = "bR"
        elif castle == "Q":
            if color == "w":
                b[59] = ""
                b[56] = "wR"
            else:
                b[3] = ""
                b[0] = "bR"

        self._king_sq[color] = prev_king_sq
        self._castling = prev_castling
        self._ep_square = prev_ep
        self._halfmove_clock = prev_halfmove
        self.active_color = prev_active

    def _generate_pseudo_moves(
        self, color: ChessColor, *, captures_only: bool = False
    ) -> list[MoveTuple]:
        b = self._board
        opp = _opp_color(color)
        moves: list[MoveTuple] = []
        ep_sq = self._ep_square

        for sq in range(64):
            piece = b[sq]
            if not piece or piece[0] != color:
                continue
            ptype = piece[1]
            r = sq >> 3
            c = sq & 7

            if ptype == "P":
                step = -1 if color == "w" else 1
                start_row = 6 if color == "w" else 1
                promo_row = 0 if color == "w" else 7
                nr = r + step

                # Forward moves
                if not captures_only and 0 <= nr < 8:
                    fwd = nr * 8 + c
                    if not b[fwd]:
                        if nr == promo_row:
                            for p in VALID_PROMOTIONS:
                                moves.append((sq, fwd, p, "", False))
                        else:
                            moves.append((sq, fwd, "", "", False))
                            if r == start_row:
                                fwd2 = (r + step * 2) * 8 + c
                                if not b[fwd2]:
                                    moves.append((sq, fwd2, "", "", False))

                # Captures & en passant
                if 0 <= nr < 8:
                    for dc in (-1, 1):
                        nc = c + dc
                        if 0 <= nc < 8:
                            dst = nr * 8 + nc
                            target = b[dst]
                            if target and target[0] == opp:
                                if nr == promo_row:
                                    for p in VALID_PROMOTIONS:
                                        moves.append((sq, dst, p, "", False))
                                else:
                                    moves.append((sq, dst, "", "", False))
                            elif ep_sq is not None and dst == ep_sq:
                                moves.append((sq, dst, "", "", True))

            elif ptype == "N":
                for dr, dc in KNIGHT_OFFSETS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 8 and 0 <= nc < 8:
                        dst = nr * 8 + nc
                        target = b[dst]
                        if not target:
                            if not captures_only:
                                moves.append((sq, dst, "", "", False))
                        elif target[0] == opp:
                            moves.append((sq, dst, "", "", False))

            elif ptype == "K":
                for dr, dc in KING_OFFSETS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 8 and 0 <= nc < 8:
                        dst = nr * 8 + nc
                        target = b[dst]
                        if not target:
                            if not captures_only:
                                moves.append((sq, dst, "", "", False))
                        elif target[0] == opp:
                            moves.append((sq, dst, "", "", False))

                if not captures_only:
                    if color == "w" and sq == 60:
                        if (
                            "K" in self._castling
                            and b[63] == "wR"
                            and not b[61]
                            and not b[62]
                            and not self._is_square_attacked(60, "b")
                            and not self._is_square_attacked(61, "b")
                            and not self._is_square_attacked(62, "b")
                        ):
                            moves.append((60, 62, "", "K", False))
                        if (
                            "Q" in self._castling
                            and b[56] == "wR"
                            and not b[59]
                            and not b[58]
                            and not b[57]
                            and not self._is_square_attacked(60, "b")
                            and not self._is_square_attacked(59, "b")
                            and not self._is_square_attacked(58, "b")
                        ):
                            moves.append((60, 58, "", "Q", False))
                    elif color == "b" and sq == 4:
                        if (
                            "k" in self._castling
                            and b[7] == "bR"
                            and not b[5]
                            and not b[6]
                            and not self._is_square_attacked(4, "w")
                            and not self._is_square_attacked(5, "w")
                            and not self._is_square_attacked(6, "w")
                        ):
                            moves.append((4, 6, "", "K", False))
                        if (
                            "q" in self._castling
                            and b[0] == "bR"
                            and not b[3]
                            and not b[2]
                            and not b[1]
                            and not self._is_square_attacked(4, "w")
                            and not self._is_square_attacked(3, "w")
                            and not self._is_square_attacked(2, "w")
                        ):
                            moves.append((4, 2, "", "Q", False))

            else:
                dirs = (
                    BISHOP_DIRS
                    if ptype == "B"
                    else ROOK_DIRS
                    if ptype == "R"
                    else QUEEN_DIRS
                )
                for dr, dc in dirs:
                    nr, nc = r + dr, c + dc
                    while 0 <= nr < 8 and 0 <= nc < 8:
                        dst = nr * 8 + nc
                        target = b[dst]
                        if not target:
                            if not captures_only:
                                moves.append((sq, dst, "", "", False))
                        else:
                            if target[0] == opp:
                                moves.append((sq, dst, "", "", False))
                            break
                        nr += dr
                        nc += dc

        return moves

    def _generate_legal_moves(
        self, color: ChessColor, *, captures_only: bool = False
    ) -> list[MoveTuple]:
        legal: list[MoveTuple] = []
        for mv in self._generate_pseudo_moves(color, captures_only=captures_only):
            undo = self._make_move_fast(mv)
            if not self._is_in_check(color):
                legal.append(mv)
            self._unmake_move_fast(undo)
        return legal

    def _is_insufficient_material(self) -> bool:
        b = self._board
        non_kings: list[tuple[str, int]] = []
        for sq, piece in enumerate(b):
            if not piece or piece[1] == "K":
                continue
            ptype = piece[1]
            if ptype in {"P", "Q", "R"}:
                return False
            non_kings.append((ptype, sq))

        if len(non_kings) <= 1:
            return True
        if all(pt == "B" for pt, _sq in non_kings):
            sq_colors = {((sq >> 3) + (sq & 7)) & 1 for _pt, sq in non_kings}
            if len(sq_colors) == 1:
                return True
        return False

    def _format_san_prefix(
        self, move: MoveTuple, all_legal: list[MoveTuple]
    ) -> tuple[str, str | None]:
        from_sq, to_sq, promo, castle, is_ep = move
        piece = self._board[from_sq]
        ptype = piece[1]
        captured_piece = self._board[to_sq]
        captured_type: str | None = (
            "P" if is_ep else (captured_piece[1] if captured_piece else None)
        )
        is_capture = captured_type is not None

        if castle == "K":
            return "O-O", None
        if castle == "Q":
            return "O-O-O", None

        dest = _sq_name(to_sq)
        if ptype == "P":
            base = f"{FILES[from_sq & 7]}x{dest}" if is_capture else dest
            if promo:
                base += f"={promo}"
            return base, captured_type

        # Disambiguation for non-pawn pieces
        ambiguous = [
            m[0]
            for m in all_legal
            if m[0] != from_sq
            and m[1] == to_sq
            and self._board[m[0]] == piece
        ]
        disambig = ""
        if ambiguous:
            from_file = from_sq & 7
            from_rank = from_sq >> 3
            same_file = any((sq & 7) == from_file for sq in ambiguous)
            same_rank = any((sq >> 3) == from_rank for sq in ambiguous)
            if not same_file:
                disambig = FILES[from_file]
            elif not same_rank:
                disambig = RANKS[from_rank]
            else:
                disambig = _sq_name(from_sq)

        cap_str = "x" if is_capture else ""
        return f"{ptype}{disambig}{cap_str}{dest}", captured_type

    def _commit_move(
        self, move: MoveTuple, actor: ChessActor, all_legal: list[MoveTuple]
    ) -> dict[str, Any]:
        mover_color = self.active_color
        san_base, captured_type = self._format_san_prefix(move, all_legal)
        from_sq, to_sq, promo, castle, is_ep = move

        self._make_move_fast(move)
        self.move_count += 1

        if captured_type is not None:
            if mover_color == "w":
                self.captured_by_white.append(captured_type)
            else:
                self.captured_by_black.append(captured_type)

        next_color = self.active_color
        opp_in_check = self._is_in_check(next_color)
        next_legal = self._generate_legal_moves(next_color)
        rep_count = self._record_position_key()

        self.in_check = opp_in_check
        if opp_in_check:
            ksq = self._king_sq[next_color]
            self.check_square = [ksq >> 3, ksq & 7]
        else:
            self.check_square = None

        self.checkmate = False
        self.stalemate = False
        san_suffix = ""
        draw_reason = ""

        if not next_legal:
            self.finished = True
            if opp_in_check:
                self.checkmate = True
                self.winner = actor
                self.draw = False
                san_suffix = "#"
            else:
                self.stalemate = True
                self.winner = "draw"
                self.draw = True
                draw_reason = "逼和（无子可动）"
        else:
            if opp_in_check:
                san_suffix = "+"
            if self._halfmove_clock >= 100:
                self.finished = True
                self.winner = "draw"
                self.draw = True
                draw_reason = "50 回合无吃子无兵动规则和棋"
            elif self._is_insufficient_material():
                self.finished = True
                self.winner = "draw"
                self.draw = True
                draw_reason = "子力不足自动和棋"
            elif rep_count >= 3:
                self.finished = True
                self.winner = "draw"
                self.draw = True
                draw_reason = "三次重复局面和棋"

        san = f"{san_base}{san_suffix}"
        from_pos = [from_sq >> 3, from_sq & 7]
        to_pos = [to_sq >> 3, to_sq & 7]
        self.last_move = {
            "from": from_pos,
            "to": to_pos,
            "san": san,
            "captured": captured_type,
            "promotion": promo if promo else None,
        }

        board_snap = self._serialize_board()
        self.history.append(
            {
                "ply": self.move_count,
                "san": san,
                "from": from_pos,
                "to": to_pos,
                "board": board_snap,
            }
        )
        if len(self.history) > 60:
            del self.history[:-60]

        actor_label = "你" if actor == "human" else "星穹对手"
        if self.checkmate:
            win_label = "你获胜！" if self.winner == "human" else "星穹对手获胜！"
            self.summary = f"{actor_label}走 {san} 将杀！{win_label}"
            fx_type = "checkmate"
        elif self.draw:
            self.summary = f"{actor_label}走 {san}，{draw_reason}。"
            fx_type = "draw"
        elif self.in_check:
            self.summary = f"{actor_label}走 {san} 将军！"
            fx_type = "check"
        elif castle:
            self.summary = f"{actor_label}王车易位 {san}。"
            fx_type = "castle"
        elif promo:
            self.summary = f"{actor_label}兵底线升变 {san}！"
            fx_type = "promotion"
        elif captured_type:
            self.summary = f"{actor_label}吃子 {san}。"
            fx_type = "capture"
        else:
            next_label = "轮到你行棋" if self.turn == "human" else "轮到对手思考"
            self.summary = f"{actor_label}走 {san}，{next_label}。"
            fx_type = "move"

        self.last_fx = {
            "type": fx_type,
            "actor": actor,
            "san": san,
            "from": from_pos,
            "to": to_pos,
            "captured": captured_type,
            "promotion": promo if promo else None,
            "en_passant": is_ep,
            "castle": castle if castle else None,
        }
        self._add_event(self.summary)
        return {
            "ok": True,
            "actor": actor,
            "san": san,
            "from": from_pos,
            "to": to_pos,
            "captured": captured_type,
            "promotion": promo if promo else None,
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
            self.summary = "你选择认输，星穹对手获胜。"
            self.last_fx = {"type": "resign", "actor": "human"}
            self._add_event(self.summary)
            return {
                "ok": True,
                "action": "resign",
                "finished": True,
                "winner": "bot",
                "seq": self.seq,
            }

        if action != "move":
            raise ValueError(f"不支持的国际象棋操作：{action}")
        if self.turn != "human":
            raise ValueError("现在还没有轮到你行棋")

        fr = payload.get("from_row")
        fc = payload.get("from_col")
        tr = payload.get("to_row")
        tc = payload.get("to_col")
        if not all(_is_strict_int(v) for v in (fr, fc, tr, tc)):
            raise ValueError("走法坐标必须是 0..7 的整数")
        assert isinstance(fr, int) and isinstance(fc, int)
        assert isinstance(tr, int) and isinstance(tc, int)
        if not (0 <= fr < 8 and 0 <= fc < 8 and 0 <= tr < 8 and 0 <= tc < 8):
            raise ValueError("走法坐标超出棋盘范围")

        raw_promo = payload.get("promotion")
        promo_req = ""
        if raw_promo is not None and str(raw_promo).strip():
            promo_req = str(raw_promo).strip().upper()
            if promo_req not in VALID_PROMOTIONS:
                raise ValueError("升变棋子必须是 Q、R、B 或 N")

        from_sq = fr * 8 + fc
        to_sq = tr * 8 + tc
        legal = self._generate_legal_moves(self.human_color)
        matches = [m for m in legal if m[0] == from_sq and m[1] == to_sq]
        if not matches:
            raise ValueError("不合法的国际象棋走法")

        chosen: MoveTuple | None = None
        if matches[0][2]:  # promotion move
            want = promo_req or "Q"
            for m in matches:
                if m[2] == want:
                    chosen = m
                    break
        else:
            chosen = matches[0]

        if chosen is None:
            raise ValueError("无效的升变选择")
        return self._commit_move(chosen, "human", legal)

    def _evaluate(self) -> int:
        """Static evaluation from the side-to-move's perspective (centipawns)."""
        b = self._board
        score_w = 0
        for sq in range(64):
            piece = b[sq]
            if not piece:
                continue
            ptype = piece[1]
            val = PIECE_VALUES[ptype]
            if piece[0] == "w":
                score_w += val + _PST_WHITE[ptype][sq]
            else:
                score_w -= val + _PST_BLACK[ptype][sq]
        return score_w if self.active_color == "w" else -score_w

    def _order_moves(
        self, moves: list[MoveTuple], pv_move: MoveTuple | None = None
    ) -> list[MoveTuple]:
        b = self._board

        def score_mv(mv: MoveTuple) -> int:
            if pv_move is not None and mv == pv_move:
                return 1_000_000
            from_sq, to_sq, promo, castle, is_ep = mv
            s = 0
            victim = b[to_sq]
            attacker = b[from_sq]
            if victim:
                s += 10_000 + PIECE_VALUES[victim[1]] * 10 - PIECE_VALUES[attacker[1]]
            elif is_ep:
                s += 10_900
            if promo:
                s += 8_000 + PIECE_VALUES[promo]
            if castle:
                s += 400
            # Center preference
            tr, tc = to_sq >> 3, to_sq & 7
            s += 16 - (abs(tr * 2 - 7) + abs(tc * 2 - 7))
            return s

        return sorted(moves, key=score_mv, reverse=True)

    def _quiesce(
        self, alpha: int, beta: int, qdepth: int, deadline: float, nodes: list[int]
    ) -> int:
        nodes[0] += 1
        if (nodes[0] & 15) == 0 and time.monotonic() >= deadline:
            raise _SearchTimeout()

        stand_pat = self._evaluate()
        if stand_pat >= beta:
            return beta
        alpha = max(alpha, stand_pat)
        if qdepth <= 0:
            return alpha

        captures = self._generate_legal_moves(self.active_color, captures_only=True)
        if not captures:
            return alpha
        for mv in self._order_moves(captures):
            undo = self._make_move_fast(mv)
            try:
                val = -self._quiesce(-beta, -alpha, qdepth - 1, deadline, nodes)
            finally:
                self._unmake_move_fast(undo)
            if val >= beta:
                return beta
            alpha = max(alpha, val)
        return alpha

    def _negamax(
        self,
        depth: int,
        ply: int,
        alpha: int,
        beta: int,
        deadline: float,
        nodes: list[int],
    ) -> int:
        nodes[0] += 1
        if (nodes[0] & 15) == 0 and time.monotonic() >= deadline:
            raise _SearchTimeout()

        if ply > 0 and self._halfmove_clock >= 100:
            return 0
        if ply > 0 and self._position_counts.get(self._position_key(), 0) >= 2:
            return 0

        if depth <= 0:
            return self._quiesce(alpha, beta, 2, deadline, nodes)

        color = self.active_color
        legal = self._generate_legal_moves(color)
        if not legal:
            if self._is_in_check(color):
                return -MATE_SCORE + ply
            return 0

        best = -MATE_SCORE * 2
        for mv in self._order_moves(legal):
            undo = self._make_move_fast(mv)
            try:
                val = -self._negamax(depth - 1, ply + 1, -beta, -alpha, deadline, nodes)
            finally:
                self._unmake_move_fast(undo)
            best = max(best, val)
            alpha = max(alpha, val)
            if alpha >= beta:
                break
        return best

    def _choose_bot_move(self, level: Difficulty, legal: list[MoveTuple]) -> MoveTuple:
        if len(legal) == 1:
            return legal[0]

        now = time.monotonic()
        if level == "easy":
            deadline = now + 0.015
            max_depth = 1
        elif level == "normal":
            deadline = now + 0.030
            max_depth = 2
        else:
            deadline = now + 0.044
            max_depth = 3

        ordered = self._order_moves(legal)
        best_move = ordered[0]
        scored_root: list[tuple[int, MoveTuple]] = []
        nodes = [0]

        # Depth 1 quick guaranteed pass
        for mv in ordered:
            undo = self._make_move_fast(mv)
            if self._position_counts.get(self._position_key(), 0) >= 2:
                val = -15  # mild aversion to repetition unless losing
            else:
                val = -self._evaluate()
            self._unmake_move_fast(undo)
            scored_root.append((val, mv))

        scored_root.sort(key=lambda item: item[0], reverse=True)
        best_move = scored_root[0][1]

        if level == "easy":
            pool = scored_root[: min(4, len(scored_root))]
            top_score = pool[0][0]
            # Avoid throwing away a queen if obvious free capture exists
            filtered = [item for item in pool if item[0] >= top_score - 220]
            if not filtered:
                filtered = pool[:1]
            weights = [len(filtered) - i for i in range(len(filtered))]
            return self._rng.choices(
                [mv for _s, mv in filtered], weights=weights, k=1
            )[0]

        # Iterative deepening depths 2..max_depth
        pv_move: MoveTuple | None = best_move
        for depth in range(2, max_depth + 1):
            if time.monotonic() >= deadline:
                break
            iter_scores: list[tuple[int, MoveTuple]] = []
            alpha = -MATE_SCORE * 2
            beta = MATE_SCORE * 2
            cur_best = pv_move
            completed = True
            root_moves = self._order_moves(legal, pv_move=pv_move)
            try:
                for mv in root_moves:
                    undo = self._make_move_fast(mv)
                    try:
                        if self._position_counts.get(self._position_key(), 0) >= 2:
                            val = 0
                        else:
                            val = -self._negamax(
                                depth - 1, 1, -beta, -alpha, deadline, nodes
                            )
                    finally:
                        self._unmake_move_fast(undo)
                    iter_scores.append((val, mv))
                    if val > alpha:
                        alpha = val
                        cur_best = mv
            except _SearchTimeout:
                completed = False

            if completed and iter_scores:
                iter_scores.sort(key=lambda item: item[0], reverse=True)
                scored_root = iter_scores
                best_move = iter_scores[0][1]
                pv_move = best_move
                if iter_scores[0][0] >= MATE_SCORE - 100:
                    break
            elif cur_best is not None and iter_scores:
                iter_scores.sort(key=lambda item: item[0], reverse=True)
                if iter_scores[0][0] > scored_root[0][0] + 60:
                    best_move = iter_scores[0][1]
                break

        if level == "normal" and len(scored_root) > 1:
            top_val = scored_root[0][0]
            near = [mv for val, mv in scored_root[:4] if val >= top_val - 22]
            if near:
                return self._rng.choice(near)

        return best_move

    def step_bot(self, difficulty: Difficulty | None = None) -> dict[str, Any] | None:
        if self.finished or self.turn != "bot":
            return None
        level = difficulty if difficulty is not None else self.difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        legal = self._generate_legal_moves(self.bot_color)
        if not legal:
            return None
        chosen = self._choose_bot_move(level, legal)
        return self._commit_move(chosen, "bot", legal)

    def _build_legal_moves_map(self) -> dict[str, list[dict[str, Any]]]:
        if self.finished or self.turn != "human":
            return {}
        legal = self._generate_legal_moves(self.human_color)
        grouped: dict[str, list[dict[str, Any]]] = {}
        seen: set[tuple[int, int]] = set()
        for from_sq, to_sq, promo, castle, is_ep in legal:
            pair = (from_sq, to_sq)
            if pair in seen:
                continue
            seen.add(pair)
            key = f"{from_sq >> 3},{from_sq & 7}"
            is_cap = bool(self._board[to_sq]) or is_ep
            grouped.setdefault(key, []).append(
                {
                    "to": [to_sq >> 3, to_sq & 7],
                    "capture": is_cap,
                    "promotion": bool(promo),
                    "castle": castle if castle else None,
                    "en_passant": is_ep,
                }
            )
        return grouped

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        del viewer_number, viewer_is_player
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
            "board": self._serialize_board(),
            "human_color": self.human_color,
            "bot_color": self.bot_color,
            "active_color": self.active_color,
            "in_check": self.in_check,
            "check_square": list(self.check_square) if self.check_square else None,
            "checkmate": self.checkmate,
            "stalemate": self.stalemate,
            "last_move": dict(self.last_move) if self.last_move is not None else None,
            "captured_by_white": list(self.captured_by_white),
            "captured_by_black": list(self.captured_by_black),
            "legal_moves": self._build_legal_moves_map(),
            "history": [dict(item) for item in self.history],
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
