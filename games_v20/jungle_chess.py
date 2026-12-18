from __future__ import annotations

import random
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from .base import Difficulty, is_strict_int, normalize_difficulty

Side = Literal["human", "bot"]
Winner = Literal["human", "bot", "draw"] | None
Phase = Literal["setup", "playing", "finished"]

ROWS = 9
COLS = 7
MAX_PLIES = 120
MAX_EVENTS = 60

BOT_DEN: tuple[int, int] = (0, 3)
HUMAN_DEN: tuple[int, int] = (8, 3)

BOT_TRAPS: frozenset[tuple[int, int]] = frozenset({(0, 2), (0, 4), (1, 3)})
HUMAN_TRAPS: frozenset[tuple[int, int]] = frozenset({(8, 2), (8, 4), (7, 3)})

RIVER_CELLS: frozenset[tuple[int, int]] = frozenset(
    {(r, c) for r in (3, 4, 5) for c in (1, 2, 4, 5)}
)

# rank -> (piece_id, name_zh)
PIECE_SPECS: dict[int, tuple[str, str]] = {
    1: ("rat", "鼠"),
    2: ("cat", "猫"),
    3: ("dog", "狗"),
    4: ("wolf", "狼"),
    5: ("leopard", "豹"),
    6: ("tiger", "虎"),
    7: ("lion", "狮"),
    8: ("elephant", "象"),
}

# Authentic 9x7 Jungle Chess starting positions (180-degree symmetric)
BOT_INITIAL_POSITIONS: tuple[tuple[int, int, int], ...] = (
    (0, 0, 7),  # Lion
    (0, 6, 6),  # Tiger
    (1, 1, 3),  # Dog
    (1, 5, 2),  # Cat
    (2, 0, 1),  # Rat
    (2, 2, 5),  # Leopard
    (2, 4, 4),  # Wolf
    (2, 6, 8),  # Elephant
)

HUMAN_INITIAL_POSITIONS: tuple[tuple[int, int, int], ...] = tuple(
    (ROWS - 1 - r, COLS - 1 - c, rank) for r, c, rank in BOT_INITIAL_POSITIONS
)

ORTHO_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

# Base evaluation weights (centipawn-like scale)
BASE_PIECE_VALUES: dict[int, int] = {
    1: 390,   # Rat (kills Elephant & swims)
    2: 180,   # Cat
    3: 270,   # Dog
    4: 360,   # Wolf
    5: 500,   # Leopard
    6: 740,   # Tiger (jumps river)
    7: 880,   # Lion (jumps river)
    8: 940,   # Elephant
}

INF_SCORE = 100_000


def _opponent(side: Side) -> Side:
    return "bot" if side == "human" else "human"


def _side_label(side: Side) -> str:
    return "玩家" if side == "human" else "Bot"


def _terrain_at(r: int, c: int) -> str:
    pos = (r, c)
    if pos == BOT_DEN:
        return "den_bot"
    if pos == HUMAN_DEN:
        return "den_human"
    if pos in BOT_TRAPS:
        return "trap_bot"
    if pos in HUMAN_TRAPS:
        return "trap_human"
    if pos in RIVER_CELLS:
        return "river"
    return "land"


@dataclass(slots=True)
class JunglePiece:
    owner: Side
    rank: int

    @property
    def piece_id(self) -> str:
        return PIECE_SPECS[self.rank][0]

    @property
    def name_zh(self) -> str:
        return PIECE_SPECS[self.rank][1]

    def effective_rank_at(self, r: int, c: int) -> int:
        enemy_traps = BOT_TRAPS if self.owner == "human" else HUMAN_TRAPS
        if (r, c) in enemy_traps:
            return 0
        return self.rank

    def to_dict(self, r: int, c: int) -> dict[str, Any]:
        eff = self.effective_rank_at(r, c)
        return {
            "owner": self.owner,
            "piece_id": self.piece_id,
            "rank": self.rank,
            "effective_rank": eff,
            "name_zh": self.name_zh,
            "in_trap": eff == 0,
            "in_river": (r, c) in RIVER_CELLS,
        }


# Fast integer-grid helpers for alpha-beta search:
# cell > 0 => human piece of rank `cell`
# cell < 0 => bot piece of rank `-cell`
# cell == 0 => empty
def _int_can_capture(
    att_val: int,
    sr: int,
    sc: int,
    def_val: int,
    tr: int,
    tc: int,
) -> bool:
    if att_val == 0 or def_val == 0 or (att_val > 0) == (def_val > 0):
        return False
    src_water = (sr, sc) in RIVER_CELLS
    dst_water = (tr, tc) in RIVER_CELLS
    if src_water != dst_water:
        return False

    att_is_human = att_val > 0
    att_rank = att_val if att_is_human else -att_val
    def_rank = def_val if def_val > 0 else -def_val

    # Defender in attacker's trap drops to effective rank 0 => capturable by any piece
    attacker_traps = HUMAN_TRAPS if att_is_human else BOT_TRAPS
    if (tr, tc) in attacker_traps:
        return True

    # Attacker inside enemy trap has effective rank 0 => cannot capture non-trapped enemy
    defender_traps = BOT_TRAPS if att_is_human else HUMAN_TRAPS
    if (sr, sc) in defender_traps:
        return False

    # Rat vs Elephant special rule (land-to-land only; water mismatch already rejected above)
    if att_rank == 1 and def_rank == 8:
        return True
    if att_rank == 8 and def_rank == 1:
        return False

    return att_rank >= def_rank


def _gen_int_moves(
    grid: list[list[int]],
    side_sign: int,
) -> list[tuple[int, int, int, int, bool]]:
    """Generate legal moves `(sr, sc, tr, tc, jumped)` on integer grid for `side_sign` (+1 human, -1 bot)."""
    own_den = HUMAN_DEN if side_sign > 0 else BOT_DEN
    moves: list[tuple[int, int, int, int, bool]] = []
    for r in range(ROWS):
        row = grid[r]
        for c in range(COLS):
            val = row[c]
            if val == 0 or (val > 0) != (side_sign > 0):
                continue
            rank = val if val > 0 else -val
            for dr, dc in ORTHO_DIRS:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < ROWS and 0 <= nc < COLS):
                    continue
                if (nr, nc) in RIVER_CELLS:
                    if rank == 1:
                        target = grid[nr][nc]
                        if target == 0 or _int_can_capture(val, r, c, target, nr, nc):
                            moves.append((r, c, nr, nc, False))
                    elif rank in (6, 7):
                        jr, jc = nr, nc
                        blocked = False
                        while (jr, jc) in RIVER_CELLS:
                            if grid[jr][jc] != 0:
                                blocked = True
                                break
                            jr += dr
                            jc += dc
                        if not blocked and 0 <= jr < ROWS and 0 <= jc < COLS:
                            if (jr, jc) == own_den:
                                continue
                            target = grid[jr][jc]
                            if target == 0 or _int_can_capture(val, r, c, target, jr, jc):
                                moves.append((r, c, jr, jc, True))
                else:
                    if (nr, nc) == own_den:
                        continue
                    target = grid[nr][nc]
                    if target == 0 or _int_can_capture(val, r, c, target, nr, nc):
                        moves.append((r, c, nr, nc, False))
    return moves


def _grid_hash(grid: list[list[int]], turn_sign: int) -> tuple[Any, ...]:
    return (turn_sign, tuple(tuple(row) for row in grid))


class JungleChessGame:
    """Authentic 9x7 Chinese Jungle Chess (斗兽棋) engine adhering to V20 Duel Contract."""

    GAME_TYPE: str = "jungle_chess"
    GAME_KIND: Literal["duel"] = "duel"
    TITLE_ZH: str = "斗兽棋"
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
            raise ValueError("斗兽棋仅支持 duel 模式")
        self.mode: str = "duel"

        self._seed: int = seed if is_strict_int(seed) else secrets.randbits(32)
        self._rng = random.Random(self._seed)

        self.phase: Phase = "playing"
        self.finished: bool = False
        self.winner: Winner = None
        self.winner_ids: list[str] = []
        self.turn: Side = "human"
        self.move_count: int = 0
        self.status_text: str = "斗兽棋开局！请玩家先行（红蓝对阵，率先进入敌方兽穴或吃光对手获胜）。"
        self.events: list[dict[str, Any]] = []
        self._event_seq: int = 0

        self.board: list[list[JunglePiece | None]] = [
            [None for _ in range(COLS)] for _ in range(ROWS)
        ]
        for r, c, rank in BOT_INITIAL_POSITIONS:
            self.board[r][c] = JunglePiece(owner="bot", rank=rank)
        for r, c, rank in HUMAN_INITIAL_POSITIONS:
            self.board[r][c] = JunglePiece(owner="human", rank=rank)

        self.captured: dict[Side, list[dict[str, Any]]] = {"human": [], "bot": []}
        self.last_move: dict[str, Any] | None = None
        self._win_reason: str = ""
        self._position_counts: dict[tuple[Any, ...], int] = {}
        self._record_position()
        self._push_event(
            "game_start",
            "斗兽棋对局开始，玩家先手。",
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

    def _to_int_grid(self) -> list[list[int]]:
        grid: list[list[int]] = [[0] * COLS for _ in range(ROWS)]
        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is not None:
                    grid[r][c] = p.rank if p.owner == "human" else -p.rank
        return grid

    def _record_position(self) -> None:
        turn_sign = 1 if self.turn == "human" else -1
        h = _grid_hash(self._to_int_grid(), turn_sign)
        self._position_counts[h] = self._position_counts.get(h, 0) + 1

    def is_bot_turn(self) -> bool:
        return not self.finished and self.phase == "playing" and self.turn == "bot"

    def _piece_count(self, side: Side) -> int:
        total = 0
        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is not None and p.owner == side:
                    total += 1
        return total

    def get_legal_moves(self, side: Side | None = None) -> list[dict[str, Any]]:
        if self.finished:
            return []
        actor: Side = self.turn if side is None else side
        sign = 1 if actor == "human" else -1
        enemy_den = BOT_DEN if actor == "human" else HUMAN_DEN
        grid = self._to_int_grid()
        raw = _gen_int_moves(grid, sign)
        out: list[dict[str, Any]] = []
        for sr, sc, tr, tc, jumped in raw:
            out.append(
                {
                    "from": [sr, sc],
                    "to": [tr, tc],
                    "capture": grid[tr][tc] != 0,
                    "jump": jumped,
                    "enters_den": (tr, tc) == enemy_den,
                }
            )
        return out

    def _parse_move_coords(self, payload: Mapping[str, Any]) -> tuple[int, int, int, int]:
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
        sr_i, sc_i, tr_i, tc_i = int(sr), int(sc), int(tr), int(tc)
        if not (0 <= sr_i < ROWS and 0 <= sc_i < COLS and 0 <= tr_i < ROWS and 0 <= tc_i < COLS):
            raise ValueError("坐标超出棋盘范围")
        if sr_i == tr_i and sc_i == tc_i:
            raise ValueError("起点和终点不能相同")
        return sr_i, sc_i, tr_i, tc_i

    def _validate_and_classify_move(
        self,
        actor: Side,
        sr: int,
        sc: int,
        tr: int,
        tc: int,
    ) -> bool:
        """Validate a move and return `jumped_river: bool`, or raise ValueError with Chinese reason."""
        piece = self.board[sr][sc]
        if piece is None:
            raise ValueError("起点没有棋子")
        if piece.owner != actor:
            raise ValueError("只能移动己方棋子")

        own_den = HUMAN_DEN if actor == "human" else BOT_DEN
        if (tr, tc) == own_den:
            raise ValueError("不能进入己方兽穴")

        target = self.board[tr][tc]
        if target is not None and target.owner == actor:
            raise ValueError("不能吃掉己方棋子")

        dr = tr - sr
        dc = tc - sc
        dist = abs(dr) + abs(dc)
        jumped_river = False

        if dist == 1:
            if (tr, tc) in RIVER_CELLS and piece.rank != 1:
                raise ValueError("只有鼠可以下河")
        else:
            # Must be a Lion/Tiger orthogonal river jump
            if piece.rank not in (6, 7):
                raise ValueError("只有狮和虎可以跳河，其他棋子每次只能走一格")
            if dr != 0 and dc != 0:
                raise ValueError("棋子只能沿上下左右直线移动或跳河")
            step_r = 0 if dr == 0 else (1 if dr > 0 else -1)
            step_c = 0 if dc == 0 else (1 if dc > 0 else -1)
            jr, jc = sr + step_r, sc + step_c
            if (jr, jc) not in RIVER_CELLS:
                raise ValueError("狮和虎在陆地上每次只能走一格，仅跨河时可跳跃")
            while (jr, jc) in RIVER_CELLS:
                if self.board[jr][jc] is not None:
                    raise ValueError("河中有鼠阻挡，无法跳河")
                jr += step_r
                jc += step_c
            if (jr, jc) != (tr, tc):
                raise ValueError("跳河落点必须正好是对岸陆地")
            jumped_river = True

        if target is not None:
            src_water = (sr, sc) in RIVER_CELLS
            dst_water = (tr, tc) in RIVER_CELLS
            if src_water != dst_water:
                raise ValueError("河中与陆地上的棋子不能互相吃子")
            att_val = piece.rank if actor == "human" else -piece.rank
            def_val = target.rank if target.owner == "human" else -target.rank
            if not _int_can_capture(att_val, sr, sc, def_val, tr, tc):
                if piece.effective_rank_at(sr, sc) == 0:
                    raise ValueError("己方棋子处于敌方陷阱中失去战斗力，无法吃子")
                if piece.rank == 8 and target.rank == 1:
                    raise ValueError("象不能吃陆地上的鼠")
                raise ValueError("该棋子等级不足，无法吃掉目标棋子")

        return jumped_river

    def _finish(self, winner: Winner, reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [] if winner in (None, "draw") else [winner]
        self._win_reason = reason
        self.status_text = reason
        self._push_event("game_over", reason, {"winner": winner})

    def apply_action(self, actor_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是字典")  # noqa: TRY004
        if actor_id not in ("human", "bot"):
            raise ValueError("无效的行动方，仅支持 human 或 bot")
        actor: Side = actor_id  # type: ignore[assignment]
        if self.finished or self.phase != "playing":
            raise ValueError("对局已经结束")

        action = str(payload.get("action") or "move").strip().lower()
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
        if action != "move":
            raise ValueError(f"不支持的操作类型：{action}")

        sr, sc, tr, tc = self._parse_move_coords(payload)
        jumped_river = self._validate_and_classify_move(actor, sr, sc, tr, tc)

        mover = self.board[sr][sc]
        assert mover is not None
        captured = self.board[tr][tc]

        self.board[sr][sc] = None
        self.board[tr][tc] = mover
        self.move_count += 1

        captured_dict: dict[str, Any] | None = None
        if captured is not None:
            captured_dict = {
                "owner": captured.owner,
                "piece_id": captured.piece_id,
                "rank": captured.rank,
                "name_zh": captured.name_zh,
            }
            self.captured[actor].append(captured_dict)

        move_record: dict[str, Any] = {
            "actor": actor,
            "from": [sr, sc],
            "to": [tr, tc],
            "piece": mover.name_zh,
            "rank": mover.rank,
            "captured": captured_dict,
            "jumped_river": jumped_river,
            "move_number": self.move_count,
        }
        self.last_move = move_record

        desc_parts = [f"{_side_label(actor)}的{mover.name_zh} ({sr},{sc})→({tr},{tc})"]
        if jumped_river:
            desc_parts.append("跃过小河")
        if captured is not None:
            desc_parts.append(f"吃掉{captured.name_zh}")
        if mover.effective_rank_at(tr, tc) == 0:
            desc_parts.append("踏入敌方陷阱")
        move_text = "，".join(desc_parts) + "。"
        self._push_event("move", move_text, move_record)

        opp = _opponent(actor)
        enemy_den = BOT_DEN if actor == "human" else HUMAN_DEN

        # 1. Entered opponent's den
        if (tr, tc) == enemy_den:
            self._finish(actor, f"{_side_label(actor)}的{mover.name_zh}攻入敌方兽穴，{_side_label(actor)}获胜！")
        # 2. Eliminated all opponent pieces
        elif self._piece_count(opp) == 0:
            self._finish(actor, f"{_side_label(actor)}吃光了全部敌方棋子，{_side_label(actor)}获胜！")
        else:
            self.turn = opp
            self._record_position()
            # 3. Opponent immobilized
            opp_moves = self.get_legal_moves(opp)
            if not opp_moves:
                self._finish(actor, f"{_side_label(opp)}已无合法着法，{_side_label(actor)}获胜！")
            # 4. 120-ply draw protection
            elif self.move_count >= MAX_PLIES:
                self._finish("draw", f"双方激战 {MAX_PLIES} 步未分胜负，判定和棋！")
            else:
                self.status_text = f"{move_text} 轮到{_side_label(self.turn)}行动。"

        return {
            "ok": True,
            "action": "move",
            "move": move_record,
            "captured": captured_dict,
            "finished": self.finished,
            "winner": self.winner,
            "status_text": self.status_text,
        }

    # --- Alpha-Beta Tactical AI ---

    def _evaluate_grid(self, grid: list[list[int]]) -> int:
        """Evaluate board from Bot's perspective (positive = good for Bot)."""
        bot_has_rat = False
        human_has_rat = False
        bot_pieces: list[tuple[int, int, int]] = []
        human_pieces: list[tuple[int, int, int]] = []

        for r in range(ROWS):
            row = grid[r]
            for c in range(COLS):
                v = row[c]
                if v < 0:
                    rank = -v
                    bot_pieces.append((r, c, rank))
                    if rank == 1:
                        bot_has_rat = True
                elif v > 0:
                    human_pieces.append((r, c, v))
                    if v == 1:
                        human_has_rat = True

        if not human_pieces:
            return INF_SCORE - 50
        if not bot_pieces:
            return -(INF_SCORE - 50)

        score = 0
        bot_closest_den = 99
        human_closest_den = 99

        for r, c, rank in bot_pieces:
            val = BASE_PIECE_VALUES[rank]
            if rank == 8 and human_has_rat:
                val -= 65
            elif rank == 1 and any(hr == 8 for _, _, hr in human_pieces):
                val += 55
            score += val

            # Distance to human den (8, 3)
            dist = abs(HUMAN_DEN[0] - r) + abs(HUMAN_DEN[1] - c)
            bot_closest_den = min(bot_closest_den, dist)
            # Advancing towards enemy den
            progress = (12 - dist) * (10 + rank * 2)
            score += progress
            if dist == 1:
                score += 650  # Threatening immediate den entry!
            elif dist == 2:
                score += 220

            # Trap penalty if inside human trap and any human piece is adjacent
            if (r, c) in HUMAN_TRAPS:
                threatened = False
                for dr, dc in ORTHO_DIRS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < ROWS and 0 <= nc < COLS and grid[nr][nc] > 0:
                        threatened = True
                        break
                if threatened:
                    score -= val - 80

            # River jump readiness bonus for Lion/Tiger
            if rank in (6, 7) and (r in (2, 6) and c in (1, 2, 4, 5) or (r in (3, 4, 5) and c in (0, 3, 6))):
                score += 35

            # Den defense bonus if human is close to bot den
            if abs(BOT_DEN[0] - r) + abs(BOT_DEN[1] - c) <= 2:
                score += 25

        for r, c, rank in human_pieces:
            val = BASE_PIECE_VALUES[rank]
            if rank == 8 and bot_has_rat:
                val -= 65
            elif rank == 1 and any(br == 8 for _, _, br in bot_pieces):
                val += 55
            score -= val

            dist = abs(BOT_DEN[0] - r) + abs(BOT_DEN[1] - c)
            human_closest_den = min(human_closest_den, dist)
            progress = (12 - dist) * (10 + rank * 2)
            score -= progress
            if dist == 1:
                score -= 700  # Urgent defense needed!
            elif dist == 2:
                score -= 240

            if (r, c) in BOT_TRAPS:
                threatened = False
                for dr, dc in ORTHO_DIRS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < ROWS and 0 <= nc < COLS and grid[nr][nc] < 0:
                        threatened = True
                        break
                if threatened:
                    score += val - 80

            if rank in (6, 7) and (r in (2, 6) and c in (1, 2, 4, 5) or (r in (3, 4, 5) and c in (0, 3, 6))):
                score -= 35

            if abs(HUMAN_DEN[0] - r) + abs(HUMAN_DEN[1] - c) <= 2:
                score -= 25

        # Tempo race bonus for closest piece to den
        score += (human_closest_den - bot_closest_den) * 28
        return score

    def _order_moves(
        self,
        grid: list[list[int]],
        moves: list[tuple[int, int, int, int, bool]],
        side_sign: int,
    ) -> list[tuple[int, int, int, int, bool]]:
        enemy_den = HUMAN_DEN if side_sign < 0 else BOT_DEN

        def key_fn(m: tuple[int, int, int, int, bool]) -> int:
            sr, sc, tr, tc, jumped = m
            if (tr, tc) == enemy_den:
                return 1_000_000
            sc_val = 0
            target = grid[tr][tc]
            if target != 0:
                sc_val += 10_000 + abs(target) * 500 - abs(grid[sr][sc]) * 20
            if jumped:
                sc_val += 400
            old_d = abs(enemy_den[0] - sr) + abs(enemy_den[1] - sc)
            new_d = abs(enemy_den[0] - tr) + abs(enemy_den[1] - tc)
            sc_val += (old_d - new_d) * 120
            return sc_val

        return sorted(moves, key=key_fn, reverse=True)

    def _alphabeta(
        self,
        grid: list[list[int]],
        depth: int,
        alpha: int,
        beta: int,
        maximizing_bot: bool,
        ply_from_root: int,
    ) -> int:
        side_sign = -1 if maximizing_bot else 1
        moves = _gen_int_moves(grid, side_sign)
        if not moves:
            return -(INF_SCORE - ply_from_root) if maximizing_bot else (INF_SCORE - ply_from_root)
        if depth <= 0:
            return self._evaluate_grid(grid)

        enemy_den = HUMAN_DEN if maximizing_bot else BOT_DEN
        ordered = self._order_moves(grid, moves, side_sign)

        if maximizing_bot:
            best = -INF_SCORE - 10
            for sr, sc, tr, tc, _ in ordered:
                if (tr, tc) == enemy_den:
                    return INF_SCORE - ply_from_root - 1
                moved = grid[sr][sc]
                captured = grid[tr][tc]
                grid[sr][sc] = 0
                grid[tr][tc] = moved
                val = self._alphabeta(grid, depth - 1, alpha, beta, False, ply_from_root + 1)
                grid[sr][sc] = moved
                grid[tr][tc] = captured
                best = max(best, val)
                alpha = max(alpha, best)
                if beta <= alpha:
                    break
            return best

        best = INF_SCORE + 10
        for sr, sc, tr, tc, _ in ordered:
            if (tr, tc) == enemy_den:
                return -(INF_SCORE - ply_from_root - 1)
            moved = grid[sr][sc]
            captured = grid[tr][tc]
            grid[sr][sc] = 0
            grid[tr][tc] = moved
            val = self._alphabeta(grid, depth - 1, alpha, beta, True, ply_from_root + 1)
            grid[sr][sc] = moved
            grid[tr][tc] = captured
            best = min(best, val)
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None

        grid = self._to_int_grid()
        moves = _gen_int_moves(grid, -1)
        if not moves:
            self._finish("human", "Bot 已无合法着法，玩家获胜！")
            return {"ok": True, "action": "forfeit", "finished": True, "winner": "human"}

        # Immediate winning den entry check across all difficulties
        for sr, sc, tr, tc, _ in moves:
            if (tr, tc) == HUMAN_DEN:
                return self.apply_action("bot", {"action": "move", "from": [sr, sc], "to": [tr, tc]})

        total_pieces = self._piece_count("human") + self._piece_count("bot")
        if self.difficulty == "easy":
            search_depth = 0
        elif self.difficulty == "normal":
            search_depth = 1
        else:
            search_depth = 3 if total_pieces <= 7 else 2

        ordered = self._order_moves(grid, moves, -1)
        scored_moves: list[tuple[int, tuple[int, int, int, int, bool]]] = []

        for move in ordered:
            sr, sc, tr, tc, _ = move
            moved = grid[sr][sc]
            captured = grid[tr][tc]
            grid[sr][sc] = 0
            grid[tr][tc] = moved

            if search_depth == 0:
                val = self._evaluate_grid(grid)
            else:
                val = self._alphabeta(
                    grid,
                    depth=search_depth,
                    alpha=-INF_SCORE - 10,
                    beta=INF_SCORE + 10,
                    maximizing_bot=False,
                    ply_from_root=1,
                )

            # Penalize repeating previous board positions so AI always drives progress
            next_hash = _grid_hash(grid, 1)
            seen_times = self._position_counts.get(next_hash, 0)
            if seen_times > 0:
                val -= 180 * seen_times

            grid[sr][sc] = moved
            grid[tr][tc] = captured
            scored_moves.append((val, move))

        scored_moves.sort(key=lambda item: item[0], reverse=True)

        if self.difficulty == "easy":
            pool = scored_moves[: min(4, len(scored_moves))]
            weights = [max(1, 5 - idx) for idx in range(len(pool))]
            chosen = self._rng.choices([m for _, m in pool], weights=weights, k=1)[0]
        elif self.difficulty == "normal":
            best_score = scored_moves[0][0]
            near_best = [m for sc_v, m in scored_moves if sc_v >= best_score - 35][:3]
            chosen = self._rng.choice(near_best)
        else:
            best_score = scored_moves[0][0]
            tied = [m for sc_v, m in scored_moves if sc_v == best_score]
            chosen = self._rng.choice(tied)

        sr, sc, tr, tc, _ = chosen
        return self.apply_action("bot", {"action": "move", "from": [sr, sc], "to": [tr, tc]})

    def get_result_summary(self) -> dict[str, Any]:
        h_left = self._piece_count("human")
        b_left = self._piece_count("bot")
        if self.winner == "human":
            score_text = f"玩家胜（剩余棋子 {h_left} : {b_left}）"
        elif self.winner == "bot":
            score_text = f"Bot 胜（剩余棋子 {h_left} : {b_left}）"
        elif self.winner == "draw":
            score_text = f"和棋（剩余棋子 {h_left} : {b_left}，共 {self.move_count} 步）"
        else:
            score_text = f"对局进行中（剩余棋子 {h_left} : {b_left}）"

        highlights: list[str] = []
        if self._win_reason:
            highlights.append(self._win_reason)
        highlights.append(
            f"吃子统计：玩家吃掉 {len(self.captured['human'])} 子，Bot 吃掉 {len(self.captured['bot'])} 子"
        )
        return {
            "winner": self.winner,
            "score_text": score_text,
            "highlights": highlights,
            "move_count": self.move_count,
        }

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id  # Open-information game
        legal = self.get_legal_moves() if not self.finished else []
        by_from: dict[str, list[list[int]]] = {}
        for m in legal:
            key = f"{m['from'][0]},{m['from'][1]}"
            by_from.setdefault(key, []).append(m["to"])

        board_view: list[list[dict[str, Any] | None]] = [
            [
                self.board[r][c].to_dict(r, c) if self.board[r][c] is not None else None
                for c in range(COLS)
            ]
            for r in range(ROWS)
        ]
        terrain: list[list[str]] = [
            [_terrain_at(r, c) for c in range(COLS)] for r in range(ROWS)
        ]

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
            "max_plies": MAX_PLIES,
            "status_text": self.status_text,
            "rows": ROWS,
            "cols": COLS,
            "terrain": terrain,
            "board": board_view,
            "captured": {
                "human": [dict(item) for item in self.captured["human"]],
                "bot": [dict(item) for item in self.captured["bot"]],
            },
            "pieces_remaining": {
                "human": self._piece_count("human"),
                "bot": self._piece_count("bot"),
            },
            "last_move": dict(self.last_move) if self.last_move is not None else None,
            "legal_moves": legal,
            "legal_moves_by_from": by_from,
            "events": [dict(e) for e in self.events[-40:]],
            "result_summary": self.get_result_summary() if self.finished else None,
        }
