from __future__ import annotations

import random
import secrets
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from .base import Difficulty, is_strict_int, normalize_difficulty

Side = Literal["human", "bot"]
PieceColor = Literal["red", "black"]
Winner = Literal["human", "bot", "draw"] | None
Phase = Literal["setup", "playing", "finished"]

ROWS = 4
COLS = 8
TOTAL_PIECES = 32
MAX_QUIET_MOVES = 50
MAX_EVENTS = 60

ORTHO_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

# (piece_type, rank, red_zh, black_zh, count_per_color)
PIECE_ROSTER: tuple[tuple[str, int, str, str, int], ...] = (
    ("general", 7, "帅", "将", 1),
    ("advisor", 6, "仕", "士", 2),
    ("elephant", 5, "相", "象", 2),
    ("chariot", 4, "车", "车", 2),
    ("horse", 3, "马", "马", 2),
    ("cannon", 2, "炮", "炮", 2),
    ("soldier", 1, "兵", "卒", 5),
)

PIECE_BASE_VALUE: dict[int, float] = {
    7: 105.0,  # 帅/将
    6: 82.0,   # 仕/士
    5: 56.0,   # 相/象
    4: 46.0,   # 车
    3: 32.0,   # 马
    2: 72.0,   # 炮 (strong due to jumping capture of any rank)
    1: 22.0,   # 兵/卒 (boosted dynamically when enemy general is alive)
}


def _opponent(side: Side) -> Side:
    return "bot" if side == "human" else "human"


def _other_color(color: PieceColor) -> PieceColor:
    return "black" if color == "red" else "red"


def _side_label(side: Side) -> str:
    return "玩家" if side == "human" else "Bot"


def _color_label(color: PieceColor) -> str:
    return "红方" if color == "red" else "黑方"


def _can_adjacent_capture(att_rank: int, def_rank: int) -> bool:
    """Authentic Dark Xiangqi orthogonal 1-step capture rules.
    Cannon (rank 2) CANNOT capture adjacent pieces directly; it must jump over 1 screen.
    Soldier (rank 1) captures General (rank 7); General (rank 7) cannot capture Soldier (rank 1).
    """
    if att_rank == 2:
        return False
    if att_rank == 1 and def_rank == 7:
        return True
    if att_rank == 7 and def_rank == 1:
        return False
    return att_rank >= def_rank


@dataclass(slots=True)
class DarkXiangqiPiece:
    color: PieceColor
    piece_type: str
    rank: int
    name_zh: str
    revealed: bool = False

    def public_dict(self, owner: Side | None, *, force_reveal: bool = False) -> dict[str, Any]:
        if not self.revealed and not force_reveal:
            return {"revealed": False, "hidden": True}
        data: dict[str, Any] = {
            "revealed": self.revealed,
            "hidden": not self.revealed,
            "color": self.color,
            "owner": owner,
            "piece_type": self.piece_type,
            "rank": self.rank,
            "name_zh": self.name_zh,
        }
        if not self.revealed and force_reveal:
            data["revealed_at_end"] = True
        return data


class DarkXiangqiGame:
    """Authentic 4x8 Chinese Dark Xiangqi (象棋翻翻棋) engine adhering to V20 Duel Contract."""

    GAME_TYPE: str = "dark_xiangqi"
    GAME_KIND: Literal["duel"] = "duel"
    TITLE_ZH: str = "象棋翻翻棋"
    MIN_PLAYERS: int = 1
    MAX_PLAYERS: int = 2
    DEFAULT_PLAYERS: int = 2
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
        del kwargs
        self.difficulty: Difficulty = normalize_difficulty(difficulty)
        norm_mode = mode.strip().lower() if isinstance(mode, str) and mode.strip() else "duel"
        if norm_mode != "duel":
            raise ValueError("象棋翻翻棋仅支持 duel 模式")
        self.mode: str = "duel"

        self._seed: int = seed if is_strict_int(seed) else secrets.randbits(32)
        self._rng = random.Random(self._seed)

        self.phase: Phase = "playing"
        self.finished: bool = False
        self.winner: Winner = None
        self.winner_ids: list[str] = []
        self.turn: Side = "human"
        self.move_count: int = 0
        self.quiet_moves: int = 0
        self.human_color: PieceColor | None = None
        self.bot_color: PieceColor | None = None
        self.status_text: str = "象棋翻翻棋开局！请玩家翻开第一枚棋子以决定红黑归属。"
        self.events: list[dict[str, Any]] = []
        self._event_seq: int = 0

        deck: list[DarkXiangqiPiece] = []
        for ptype, rank, red_zh, black_zh, count in PIECE_ROSTER:
            for _ in range(count):
                deck.append(DarkXiangqiPiece("red", ptype, rank, red_zh, revealed=False))
                deck.append(DarkXiangqiPiece("black", ptype, rank, black_zh, revealed=False))
        self._rng.shuffle(deck)

        self.board: list[list[DarkXiangqiPiece | None]] = [
            [deck[r * COLS + c] for c in range(COLS)] for r in range(ROWS)
        ]
        self.captured: dict[PieceColor, list[dict[str, Any]]] = {"red": [], "black": []}
        self.last_move: dict[str, Any] | None = None
        self._win_reason: str = ""
        self._recent_visible_hashes: Counter[tuple[Any, ...]] = Counter()
        self._push_event(
            "game_start",
            "象棋翻翻棋开始，32 枚棋子已随机暗置，首翻定红黑。",
            {"difficulty": self.difficulty},
        )

    def _push_event(
        self,
        kind: str,
        text: str,
        extra: Mapping[str, Any] | None = None,
    ) -> None:
        self._event_seq += 1
        entry: dict[str, Any] = {
            "seq": self._event_seq,
            "kind": kind,
            "text": text,
            "move_count": self.move_count,
        }
        if extra:
            entry.update(dict(extra))
        self.events.append(entry)
        if len(self.events) > MAX_EVENTS:
            self.events = self.events[-MAX_EVENTS:]

    def _color_of(self, side: Side) -> PieceColor | None:
        return self.human_color if side == "human" else self.bot_color

    def _owner_of(self, color: PieceColor) -> Side | None:
        if self.human_color == color:
            return "human"
        if self.bot_color == color:
            return "bot"
        return None

    def is_bot_turn(self) -> bool:
        return not self.finished and self.phase == "playing" and self.turn == "bot"

    def _unrevealed_count(self) -> int:
        cnt = 0
        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is not None and not p.revealed:
                    cnt += 1
        return cnt

    def _remaining_by_color(self) -> dict[PieceColor, int]:
        # Strictly derived from public captured counts (16 - captured) => zero leak!
        return {
            "red": 16 - len(self.captured["red"]),
            "black": 16 - len(self.captured["black"]),
        }

    def _visible_hash(self) -> tuple[Any, ...]:
        cells: list[Any] = []
        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is None:
                    cells.append(0)
                elif not p.revealed:
                    cells.append(-1)
                else:
                    cells.append((p.color, p.rank))
        return (self.turn, tuple(cells))

    def _cannon_capture_targets(
        self,
        sr: int,
        sc: int,
        my_color: PieceColor,
        grid: list[list[DarkXiangqiPiece | None]] | None = None,
    ) -> list[tuple[int, int]]:
        board = self.board if grid is None else grid
        targets: list[tuple[int, int]] = []
        for dr, dc in ORTHO_DIRS:
            r, c = sr + dr, sc + dc
            screen_seen = False
            while 0 <= r < ROWS and 0 <= c < COLS:
                cell = board[r][c]
                if cell is not None:
                    if not screen_seen:
                        # Any piece (face-up or face-down, friendly or enemy) acts as cannon screen
                        screen_seen = True
                    else:
                        # First piece beyond screen: capturable iff face-up enemy piece
                        if cell.revealed and cell.color != my_color:
                            targets.append((r, c))
                        break
                r += dr
                c += dc
        return targets

    def _legal_moves_for_side(
        self,
        side: Side,
        grid: list[list[DarkXiangqiPiece | None]] | None = None,
    ) -> list[dict[str, Any]]:
        board = self.board if grid is None else grid
        my_color = self._color_of(side)
        moves: list[dict[str, Any]] = []

        # 1. Flip any face-down piece
        for r in range(ROWS):
            for c in range(COLS):
                p = board[r][c]
                if p is not None and not p.revealed:
                    moves.append({"action": "flip", "pos": [r, c]})

        # 2. Move / Capture with revealed friendly pieces
        if my_color is None:
            return moves

        for r in range(ROWS):
            for c in range(COLS):
                p = board[r][c]
                if p is None or not p.revealed or p.color != my_color:
                    continue
                for dr, dc in ORTHO_DIRS:
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < ROWS and 0 <= nc < COLS):
                        continue
                    target = board[nr][nc]
                    if target is None:
                        moves.append(
                            {
                                "action": "move",
                                "from": [r, c],
                                "to": [nr, nc],
                                "capture": False,
                                "cannon_jump": False,
                            }
                        )
                    elif (
                        target.revealed
                        and target.color != my_color
                        and _can_adjacent_capture(p.rank, target.rank)
                    ):
                        moves.append(
                            {
                                "action": "move",
                                "from": [r, c],
                                "to": [nr, nc],
                                "capture": True,
                                "cannon_jump": False,
                            }
                        )

                if p.rank == 2:  # Cannon jump captures
                    for tr, tc in self._cannon_capture_targets(r, c, my_color, board):
                        moves.append(
                            {
                                "action": "move",
                                "from": [r, c],
                                "to": [tr, tc],
                                "capture": True,
                                "cannon_jump": True,
                            }
                        )
        return moves

    def get_legal_moves(self, side: Side | None = None) -> list[dict[str, Any]]:
        if self.finished:
            return []
        actor: Side = self.turn if side is None else side
        return self._legal_moves_for_side(actor)

    def _parse_pos(self, payload: Mapping[str, Any]) -> tuple[int, int]:
        if "pos" in payload:
            pos = payload["pos"]
            if not isinstance(pos, (list, tuple)) or len(pos) != 2:
                raise ValueError("坐标格式错误，应为 [row, col]")
            r, c = pos[0], pos[1]
        elif "row" in payload and "col" in payload:
            r, c = payload["row"], payload["col"]
        else:
            raise ValueError("缺少翻棋坐标（pos 或 row/col）")
        if not (is_strict_int(r) and is_strict_int(c)):
            raise ValueError("棋盘坐标必须是整数")
        ri, ci = int(r), int(c)
        if not (0 <= ri < ROWS and 0 <= ci < COLS):
            raise ValueError("坐标超出棋盘范围")
        return ri, ci

    def _parse_move(self, payload: Mapping[str, Any]) -> tuple[int, int, int, int]:
        if "from" in payload and "to" in payload:
            src = payload["from"]
            dst = payload["to"]
            if (
                not isinstance(src, (list, tuple))
                or not isinstance(dst, (list, tuple))
                or len(src) != 2
                or len(dst) != 2
            ):
                raise ValueError("坐标格式错误，应为 [row, col]")
            sr, sc, tr, tc = src[0], src[1], dst[0], dst[1]
        elif all(k in payload for k in ("from_row", "from_col", "to_row", "to_col")):
            sr = payload["from_row"]
            sc = payload["from_col"]
            tr = payload["to_row"]
            tc = payload["to_col"]
        else:
            raise ValueError("缺少起点或终点坐标（from/to 或 from_row/from_col/to_row/to_col）")
        if not (
            is_strict_int(sr)
            and is_strict_int(sc)
            and is_strict_int(tr)
            and is_strict_int(tc)
        ):
            raise ValueError("棋盘坐标必须是整数")
        sri, sci, tri, tci = int(sr), int(sc), int(tr), int(tc)
        if not (0 <= sri < ROWS and 0 <= sci < COLS and 0 <= tri < ROWS and 0 <= tci < COLS):
            raise ValueError("坐标超出棋盘范围")
        if sri == tri and sci == tci:
            raise ValueError("起点和终点不能相同")
        return sri, sci, tri, tci

    def _finish(self, winner: Winner, reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [] if winner in (None, "draw") else [winner]
        self._win_reason = reason
        self.status_text = reason
        self._push_event("game_over", reason, {"winner": winner})

    def _post_turn_check(self, actor: Side, summary_text: str) -> None:
        opp = _opponent(actor)
        rem = self._remaining_by_color()
        opp_color = self._color_of(opp)
        if opp_color is not None and rem[opp_color] <= 0:
            self._finish(
                actor,
                f"{_side_label(actor)}吃光了{_color_label(opp_color)}全部棋子，{_side_label(actor)}获胜！",
            )
            return

        self.turn = opp
        opp_moves = self._legal_moves_for_side(opp)
        if not opp_moves:
            self._finish(
                actor,
                f"{_side_label(opp)}已无任何合法走法，{_side_label(actor)}获胜！",
            )
            return

        if self.quiet_moves >= MAX_QUIET_MOVES:
            self._finish(
                "draw",
                f"双方连续 {MAX_QUIET_MOVES} 步未翻棋且未吃子，判定和棋！",
            )
            return

        self._recent_visible_hashes[self._visible_hash()] += 1
        self.status_text = f"{summary_text} 轮到{_side_label(self.turn)}行动。"

    def apply_action(self, actor_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是字典")  # noqa: TRY004
        if actor_id not in ("human", "bot"):
            raise ValueError("无效的行动方，仅支持 human 或 bot")
        actor: Side = actor_id  # type: ignore[assignment]
        if self.finished or self.phase != "playing":
            raise ValueError("对局已经结束")

        raw_action = payload.get("action")
        if raw_action is None or str(raw_action).strip() == "":
            if "pos" in payload or ("row" in payload and "col" in payload):
                action = "flip"
            else:
                action = "move"
        else:
            action = str(raw_action).strip().lower()

        if action == "resign":
            opp = _opponent(actor)
            self._finish(opp, f"{_side_label(actor)}认输，{_side_label(opp)}获胜！")
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": True,
                "winner": self.winner,
            }

        if actor != self.turn:
            raise ValueError("当前不是你的回合")

        if action == "flip":
            r, c = self._parse_pos(payload)
            piece = self.board[r][c]
            if piece is None:
                raise ValueError("该位置没有棋子，无法翻开")
            if piece.revealed:
                raise ValueError("该棋子已经翻开")

            piece.revealed = True
            self.move_count += 1
            self.quiet_moves = 0

            assigned_colors = False
            if self.human_color is None:
                assigned_colors = True
                if actor == "human":
                    self.human_color = piece.color
                    self.bot_color = _other_color(piece.color)
                else:
                    self.bot_color = piece.color
                    self.human_color = _other_color(piece.color)

            revealed_info = {
                "color": piece.color,
                "owner": self._owner_of(piece.color),
                "piece_type": piece.piece_type,
                "rank": piece.rank,
                "name_zh": piece.name_zh,
            }
            move_record: dict[str, Any] = {
                "actor": actor,
                "action": "flip",
                "pos": [r, c],
                "piece": revealed_info,
                "assigned_colors": assigned_colors,
                "move_number": self.move_count,
            }
            self.last_move = move_record

            if assigned_colors:
                assert self.human_color is not None and self.bot_color is not None
                text = (
                    f"{_side_label(actor)}翻开 ({r},{c}) 露出{_color_label(piece.color)}{piece.name_zh}，"
                    f"确定玩家执{_color_label(self.human_color)}、Bot 执{_color_label(self.bot_color)}！"
                )
            else:
                text = f"{_side_label(actor)}翻开 ({r},{c})，露出{_color_label(piece.color)}{piece.name_zh}。"
            self._push_event("flip", text, move_record)
            self._post_turn_check(actor, text)
            return {
                "ok": True,
                "action": "flip",
                "move": move_record,
                "revealed": revealed_info,
                "finished": self.finished,
                "winner": self.winner,
                "status_text": self.status_text,
            }

        if action == "move":
            my_color = self._color_of(actor)
            if my_color is None:
                raise ValueError("开局第一步必须先翻开一枚暗棋")
            sr, sc, tr, tc = self._parse_move(payload)
            mover = self.board[sr][sc]
            if mover is None:
                raise ValueError("起点没有棋子")
            if not mover.revealed:
                raise ValueError("不能移动尚未翻开的暗棋")
            if mover.color != my_color:
                raise ValueError("只能移动己方颜色的棋子")

            target = self.board[tr][tc]
            dr = tr - sr
            dc = tc - sc
            dist = abs(dr) + abs(dc)
            cannon_jump = False

            if dist == 1:
                if target is None:
                    pass  # Normal 1-step move to empty square
                else:
                    if not target.revealed:
                        raise ValueError("不能吃掉尚未翻开的暗棋")
                    if target.color == my_color:
                        raise ValueError("不能吃掉己方棋子")
                    if mover.rank == 2:
                        raise ValueError("炮不能直接吃相邻棋子，必须隔一子打吃")
                    if not _can_adjacent_capture(mover.rank, target.rank):
                        if mover.rank == 7 and target.rank == 1:
                            raise ValueError("帅/将不能吃兵/卒")
                        raise ValueError("该棋子等级不足，无法吃掉目标棋子")
            else:
                if mover.rank != 2:
                    raise ValueError("除炮隔子打吃外，棋子每次只能上下左右走一格")
                if dr != 0 and dc != 0:
                    raise ValueError("炮只能沿同行或同列直线隔子打吃")
                if target is None:
                    raise ValueError("炮跳格时目标位置必须有敌方明子")
                if not target.revealed:
                    raise ValueError("炮不能隔子吃未翻开的暗棋")
                if target.color == my_color:
                    raise ValueError("炮不能吃己方棋子")
                step_r = 0 if dr == 0 else (1 if dr > 0 else -1)
                step_c = 0 if dc == 0 else (1 if dc > 0 else -1)
                r, c = sr + step_r, sc + step_c
                screens = 0
                while (r, c) != (tr, tc):
                    if self.board[r][c] is not None:
                        screens += 1
                    r += step_r
                    c += step_c
                if screens != 1:
                    raise ValueError("炮打吃时中间必须恰好隔着一枚棋子（炮架）")
                cannon_jump = True

            self.board[sr][sc] = None
            self.board[tr][tc] = mover
            self.move_count += 1

            captured_dict: dict[str, Any] | None = None
            if target is not None:
                self.quiet_moves = 0
                captured_dict = {
                    "color": target.color,
                    "owner": self._owner_of(target.color),
                    "piece_type": target.piece_type,
                    "rank": target.rank,
                    "name_zh": target.name_zh,
                }
                self.captured[target.color].append(captured_dict)
            else:
                self.quiet_moves += 1

            move_record = {
                "actor": actor,
                "action": "move",
                "from": [sr, sc],
                "to": [tr, tc],
                "piece": mover.name_zh,
                "color": mover.color,
                "rank": mover.rank,
                "captured": captured_dict,
                "cannon_jump": cannon_jump,
                "move_number": self.move_count,
            }
            self.last_move = move_record

            if target is not None:
                via = "隔子炮击吃掉" if cannon_jump else "吃掉"
                text = (
                    f"{_side_label(actor)}的{_color_label(mover.color)}{mover.name_zh} "
                    f"({sr},{sc})→({tr},{tc}) {via}{_color_label(target.color)}{target.name_zh}。"
                )
            else:
                text = (
                    f"{_side_label(actor)}的{_color_label(mover.color)}{mover.name_zh} "
                    f"({sr},{sc})→({tr},{tc})。"
                )
            self._push_event("move", text, move_record)
            self._post_turn_check(actor, text)
            return {
                "ok": True,
                "action": "move",
                "move": move_record,
                "captured": captured_dict,
                "finished": self.finished,
                "winner": self.winner,
                "status_text": self.status_text,
            }

        raise ValueError(f"不支持的操作类型：{action}")

    # --- Probabilistic + Tactical Non-Cheating AI ---

    def _public_unrevealed_pool(self) -> list[tuple[PieceColor, int]]:
        """Exact multiset of unrevealed pieces derived strictly from public information."""
        full: Counter[tuple[PieceColor, int]] = Counter()
        for _, rank, _, _, count in PIECE_ROSTER:
            full[("red", rank)] = count
            full[("black", rank)] = count

        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is not None and p.revealed:
                    full[(p.color, p.rank)] -= 1
        for color in ("red", "black"):
            for item in self.captured[color]:
                full[(color, int(item["rank"]))] -= 1

        pool: list[tuple[PieceColor, int]] = []
        for key, cnt in full.items():
            if cnt > 0:
                pool.extend([key] * cnt)
        return pool

    def _piece_value(self, rank: int, enemy_general_alive: bool) -> float:
        base = PIECE_BASE_VALUE[rank]
        if rank == 1 and enemy_general_alive:
            return base + 15.0
        return base

    def _is_square_threatened_by(
        self,
        tr: int,
        tc: int,
        defender_color: PieceColor,
        defender_rank: int,
        board: list[list[DarkXiangqiPiece | None]],
    ) -> float:
        """Return max threat severity if a visible enemy piece can capture `(tr, tc)` next turn."""
        enemy_color = _other_color(defender_color)
        threat = 0.0
        # Adjacent enemy pieces
        for dr, dc in ORTHO_DIRS:
            nr, nc = tr + dr, tc + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS:
                p = board[nr][nc]
                if (
                    p is not None
                    and p.revealed
                    and p.color == enemy_color
                    and _can_adjacent_capture(p.rank, defender_rank)
                ):
                    threat = max(threat, 1.0)
        # Enemy cannons along same row/col
        for dr, dc in ORTHO_DIRS:
            r, c = tr + dr, tc + dc
            screens = 0
            while 0 <= r < ROWS and 0 <= c < COLS:
                p = board[r][c]
                if p is not None:
                    screens += 1
                    if screens == 2:
                        if p.revealed and p.color == enemy_color and p.rank == 2:
                            threat = max(threat, 1.0)
                        break
                r += dr
                c += dc
        return threat

    def _clone_public_board(self) -> list[list[DarkXiangqiPiece | None]]:
        """Clone board with hidden pieces stripped of identity so AI physically cannot cheat."""
        out: list[list[DarkXiangqiPiece | None]] = [[None] * COLS for _ in range(ROWS)]
        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is None:
                    continue
                if p.revealed:
                    out[r][c] = DarkXiangqiPiece(p.color, p.piece_type, p.rank, p.name_zh, True)
                else:
                    # Placeholder hidden piece with neutral sentinel (never read for color/rank)
                    out[r][c] = DarkXiangqiPiece("red", "hidden", 0, "?", False)
        return out

    def _score_public_board(
        self,
        board: list[list[DarkXiangqiPiece | None]],
        bot_color: PieceColor,
        enemy_gen_alive: bool,
        bot_gen_alive: bool,
    ) -> float:
        human_color = _other_color(bot_color)
        bot_vis: list[tuple[int, int, int]] = []
        hum_vis: list[tuple[int, int, int]] = []
        for r in range(ROWS):
            for c in range(COLS):
                p = board[r][c]
                if p is None or not p.revealed:
                    continue
                if p.color == bot_color:
                    bot_vis.append((r, c, p.rank))
                else:
                    hum_vis.append((r, c, p.rank))

        score = 0.0
        for r, c, rank in bot_vis:
            val = self._piece_value(rank, enemy_gen_alive)
            score += val
            if self._is_square_threatened_by(r, c, bot_color, rank, board) > 0:
                score -= val * 0.55
            # Pursuit bonus towards catchable visible human pieces
            best_chase = 0.0
            for hr, hc, hrank in hum_vis:
                if rank == 2:
                    if r == hr or c == hc:
                        best_chase = max(best_chase, 5.0)
                elif _can_adjacent_capture(rank, hrank):
                    dist = abs(r - hr) + abs(c - hc)
                    chase_val = (10.0 - dist) * (0.6 + hrank * 0.18)
                    best_chase = max(best_chase, chase_val)
            score += best_chase

        for r, c, rank in hum_vis:
            val = self._piece_value(rank, bot_gen_alive)
            score -= val
            if self._is_square_threatened_by(r, c, human_color, rank, board) > 0:
                score += val * 0.35

        return score

    def _evaluate_flip(
        self,
        r: int,
        c: int,
        bot_color: PieceColor,
        pool: list[tuple[PieceColor, int]],
        board: list[list[DarkXiangqiPiece | None]],
        enemy_gen_alive: bool,
    ) -> float:
        if not pool:
            return -1000.0
        human_color = _other_color(bot_color)
        n = float(len(pool))
        p_bot = sum(1 for col, _ in pool if col == bot_color) / n
        # Baseline curiosity / tempo value for flipping
        score = 10.0 + (p_bot - 0.5) * 14.0

        # Check adjacent visible pieces for probabilistic risk/reward
        for dr, dc in ORTHO_DIRS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < ROWS and 0 <= nc < COLS):
                continue
            adj = board[nr][nc]
            if adj is None or not adj.revealed:
                continue
            if adj.color == bot_color:
                # Risk that newly flipped piece is a human piece that can eat our adjacent piece!
                killers = sum(
                    1
                    for col, rk in pool
                    if col == human_color and _can_adjacent_capture(rk, adj.rank)
                )
                p_kill = killers / n
                score -= p_kill * self._piece_value(adj.rank, enemy_gen_alive) * 0.85
            else:
                # Chance we reveal a bot piece that gets eaten immediately vs threatens enemy
                bot_killers = sum(
                    1
                    for col, rk in pool
                    if col == bot_color and _can_adjacent_capture(rk, adj.rank)
                )
                bot_victims = sum(
                    1
                    for col, rk in pool
                    if col == bot_color and _can_adjacent_capture(adj.rank, rk)
                )
                score += (bot_killers / n) * self._piece_value(adj.rank, enemy_gen_alive) * 0.32
                score -= (bot_victims / n) * 28.0

        # Slight edge/corner preference for safer opening flips
        if (r in (0, ROWS - 1)) and (c in (0, COLS - 1)):
            score += 2.0
        return score

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None

        moves = self._legal_moves_for_side("bot")
        if not moves:
            self._finish("human", "Bot 已无任何合法走法，玩家获胜！")
            return {"ok": True, "action": "forfeit", "finished": True, "winner": "human"}

        if self.bot_color is None:
            # First move ever (if bot somehow moves first): flip random corner/cell
            chosen = self._rng.choice(moves)
            return self.apply_action("bot", {"action": "flip", "pos": chosen["pos"]})

        bot_color = self.bot_color
        human_color = _other_color(bot_color)
        pub_board = self._clone_public_board()
        pool = self._public_unrevealed_pool()

        enemy_gen_alive = not any(item["rank"] == 7 for item in self.captured[human_color])
        bot_gen_alive = not any(item["rank"] == 7 for item in self.captured[bot_color])
        base_score = self._score_public_board(pub_board, bot_color, enemy_gen_alive, bot_gen_alive)

        def max_enemy_capture_loss(board_state: list[list[DarkXiangqiPiece | None]]) -> float:
            worst = 0.0
            for rep in self._legal_moves_for_side("human", board_state):
                if rep["action"] != "move" or not rep.get("capture"):
                    continue
                rtr, rtc = rep["to"]
                victim = board_state[rtr][rtc]
                if victim is not None and victim.revealed and victim.color == bot_color:
                    loss = self._piece_value(victim.rank, enemy_gen_alive) * 0.92
                    worst = max(worst, loss)
            return worst

        base_reply_loss = max_enemy_capture_loss(pub_board) if self.difficulty == "hard" else 0.0

        scored: list[tuple[float, dict[str, Any]]] = []
        for mv in moves:
            if mv["action"] == "flip":
                r, c = mv["pos"]
                val = self._evaluate_flip(r, c, bot_color, pool, pub_board, enemy_gen_alive)
                if self.difficulty == "hard":
                    val -= base_reply_loss
                if self.quiet_moves >= 12:
                    val += 8.0  # Break stalls by flipping
                scored.append((val, mv))
            else:
                sr, sc = mv["from"]
                tr, tc = mv["to"]
                mover = pub_board[sr][sc]
                target = pub_board[tr][tc]
                assert mover is not None

                # Simulate on public board
                pub_board[sr][sc] = None
                pub_board[tr][tc] = mover

                immediate_gain = 0.0
                if target is not None and target.revealed:
                    immediate_gain = self._piece_value(target.rank, enemy_gen_alive) * 1.15

                after_score = self._score_public_board(
                    pub_board, bot_color, enemy_gen_alive, bot_gen_alive
                )
                delta = (after_score - base_score) + immediate_gain

                # Hard mode: 1-ply visible enemy reply check (avoid blundering into captures / cannons)
                if self.difficulty == "hard":
                    delta -= max_enemy_capture_loss(pub_board)

                # Anti-repetition penalty for quiet moves
                if target is None:
                    cells = []
                    for rr in range(ROWS):
                        for cc in range(COLS):
                            pp = pub_board[rr][cc]
                            if pp is None:
                                cells.append(0)
                            elif not pp.revealed:
                                cells.append(-1)
                            else:
                                cells.append((pp.color, pp.rank))
                    h = ("human", tuple(cells))
                    seen = self._recent_visible_hashes.get(h, 0)
                    if seen > 0:
                        delta -= 22.0 * seen

                pub_board[sr][sc] = mover
                pub_board[tr][tc] = target
                scored.append((delta, mv))

        scored.sort(key=lambda item: item[0], reverse=True)

        if self.difficulty == "easy":
            pool_top = scored[: min(5, len(scored))]
            weights = [max(1, 6 - idx) for idx in range(len(pool_top))]
            chosen = self._rng.choices([m for _, m in pool_top], weights=weights, k=1)[0]
        elif self.difficulty == "normal":
            best_v = scored[0][0]
            near = [m for v, m in scored if v >= best_v - 4.0][:3]
            chosen = self._rng.choice(near)
        else:
            best_v = scored[0][0]
            tied = [m for v, m in scored if v >= best_v - 0.25]
            chosen = self._rng.choice(tied)

        if chosen["action"] == "flip":
            return self.apply_action("bot", {"action": "flip", "pos": chosen["pos"]})
        return self.apply_action(
            "bot",
            {"action": "move", "from": chosen["from"], "to": chosen["to"]},
        )

    def get_result_summary(self) -> dict[str, Any]:
        rem = self._remaining_by_color()
        if self.human_color is not None and self.bot_color is not None:
            h_rem = rem[self.human_color]
            b_rem = rem[self.bot_color]
        else:
            h_rem = 16
            b_rem = 16

        if self.winner == "human":
            score_text = f"玩家胜（剩余棋子 {h_rem} : {b_rem}）"
        elif self.winner == "bot":
            score_text = f"Bot 胜（剩余棋子 {h_rem} : {b_rem}）"
        elif self.winner == "draw":
            score_text = f"和棋（剩余棋子 {h_rem} : {b_rem}，共 {self.move_count} 步）"
        else:
            score_text = f"对局进行中（剩余棋子 {h_rem} : {b_rem}）"

        highlights: list[str] = []
        if self._win_reason:
            highlights.append(self._win_reason)
        highlights.append(
            f"已吃子统计：红方损失 {len(self.captured['red'])} 子，黑方损失 {len(self.captured['black'])} 子"
        )
        return {
            "winner": self.winner,
            "score_text": score_text,
            "highlights": highlights,
            "move_count": self.move_count,
        }

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id  # Face-down pieces are hidden from ALL viewers until flipped or finished!
        force_reveal = self.finished
        legal = self.get_legal_moves() if not self.finished else []
        legal_flips: list[list[int]] = []
        by_from: dict[str, list[list[int]]] = {}
        for m in legal:
            if m["action"] == "flip":
                legal_flips.append(m["pos"])
            else:
                key = f"{m['from'][0]},{m['from'][1]}"
                by_from.setdefault(key, []).append(m["to"])

        board_view: list[list[dict[str, Any] | None]] = []
        for r in range(ROWS):
            row_out: list[dict[str, Any] | None] = []
            for c in range(COLS):
                p = self.board[r][c]
                if p is None:
                    row_out.append(None)
                else:
                    owner = self._owner_of(p.color)
                    row_out.append(p.public_dict(owner, force_reveal=force_reveal))
            board_view.append(row_out)

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "title_zh": self.TITLE_ZH,
            "difficulty": self.difficulty,
            "mode": self.mode,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "turn": self.turn,
            "move_count": self.move_count,
            "quiet_moves": self.quiet_moves,
            "max_quiet_moves": MAX_QUIET_MOVES,
            "status_text": self.status_text,
            "rows": ROWS,
            "cols": COLS,
            "human_color": self.human_color,
            "bot_color": self.bot_color,
            "unrevealed_count": self._unrevealed_count(),
            "board": board_view,
            "captured": {
                "red": [dict(item) for item in self.captured["red"]],
                "black": [dict(item) for item in self.captured["black"]],
            },
            "pieces_remaining": self._remaining_by_color(),
            "last_move": dict(self.last_move) if self.last_move is not None else None,
            "legal_moves": legal,
            "legal_flips": legal_flips,
            "legal_moves_by_from": by_from,
            "events": [dict(e) for e in self.events[-40:]],
            "result_summary": self.get_result_summary() if self.finished else None,
        }
