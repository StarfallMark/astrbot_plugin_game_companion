from __future__ import annotations

import random
import secrets
from collections import Counter, deque
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from .base import Difficulty, is_strict_int, normalize_difficulty

Side = Literal["human", "bot"]
LuzhanqiMode = Literal["dark", "open"]
FormationName = Literal["balanced", "rush", "fortress"]
Winner = Literal["human", "bot", "draw"] | None
Phase = Literal["setup", "playing", "finished"]

ROWS = 12
COLS = 5
MAX_PLIES = 240
MAX_QUIET_MOVES = 60
MAX_EVENTS = 60

VALID_MODES: frozenset[str] = frozenset({"dark", "open"})
VALID_FORMATIONS: frozenset[str] = frozenset({"balanced", "rush", "fortress"})

# 4 Headquarters (2 per side)
BOT_HQS: frozenset[tuple[int, int]] = frozenset({(0, 1), (0, 3)})
HUMAN_HQS: frozenset[tuple[int, int]] = frozenset({(11, 1), (11, 3)})
ALL_HQS: frozenset[tuple[int, int]] = BOT_HQS | HUMAN_HQS

# 10 Safe Camps (5 per side, empty at start, pieces inside cannot be attacked)
BOT_CAMPS: frozenset[tuple[int, int]] = frozenset(
    {(2, 1), (2, 3), (3, 2), (4, 1), (4, 3)}
)
HUMAN_CAMPS: frozenset[tuple[int, int]] = frozenset(
    {(7, 1), (7, 3), (8, 2), (9, 1), (9, 3)}
)
ALL_CAMPS: frozenset[tuple[int, int]] = BOT_CAMPS | HUMAN_CAMPS

# Mountains block frontline crossing at cols 1 & 3 (only cols 0, 2, 4 cross row 5 <-> 6)
MOUNTAIN_BLOCKED_EDGES: frozenset[tuple[tuple[int, int], tuple[int, int]]] = frozenset(
    {
        ((5, 1), (6, 1)),
        ((6, 1), (5, 1)),
        ((5, 3), (6, 3)),
        ((6, 3), (5, 3)),
    }
)

# Authentic 25 pieces per side: piece_type -> (rank, name_zh, count, immobile)
PIECE_SPECS: dict[str, tuple[int, str, int, bool]] = {
    "commander": (9, "司令", 1, False),
    "corps": (8, "军长", 1, False),
    "division": (7, "师长", 2, False),
    "brigade": (6, "旅长", 2, False),
    "regiment": (5, "团长", 2, False),
    "battalion": (4, "营长", 2, False),
    "company": (3, "连长", 3, False),
    "platoon": (2, "排长", 3, False),
    "sapper": (1, "工兵", 3, False),
    "bomb": (0, "炸弹", 2, False),
    "mine": (0, "地雷", 3, True),
    "flag": (0, "军旗", 1, True),
}

EXPECTED_PIECE_COUNTS: dict[str, int] = {
    ptype: spec[2] for ptype, spec in PIECE_SPECS.items()
}

AI_PIECE_VALUE: dict[str, float] = {
    "commander": 120.0,
    "corps": 95.0,
    "division": 74.0,
    "brigade": 58.0,
    "regiment": 45.0,
    "battalion": 34.0,
    "company": 24.0,
    "platoon": 18.0,
    "sapper": 52.0,  # High strategic value: clears mines & rides turning railways
    "bomb": 76.0,
    "mine": 42.0,
    "flag": 1000.0,
}

# Build authoritative railway adjacency graph and highway/camp-diagonal adjacency graph
def _build_rail_adj() -> dict[tuple[int, int], frozenset[tuple[int, int]]]:
    adj: dict[tuple[int, int], set[tuple[int, int]]] = {}

    def link(a: tuple[int, int], b: tuple[int, int]) -> None:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    # Horizontal railways: rows 1, 5, 6, 10 across cols 0..4
    for r in (1, 5, 6, 10):
        for c in range(COLS - 1):
            link((r, c), (r, c + 1))

    # Outer vertical railways: cols 0 and 4 across rows 1..10
    for c in (0, 4):
        for r in range(1, 10):
            link((r, c), (r + 1, c))

    # Center frontline rail bridge across the middle pass (5, 2) <-> (6, 2)
    link((5, 2), (6, 2))

    return {k: frozenset(v) for k, v in adj.items()}


def _build_step_adj() -> dict[tuple[int, int], frozenset[tuple[int, int]]]:
    adj: dict[tuple[int, int], set[tuple[int, int]]] = {}

    def link(a: tuple[int, int], b: tuple[int, int]) -> None:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    # Orthogonal highways everywhere except mountain blockers
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < ROWS
                    and 0 <= nc < COLS
                    and ((r, c), (nr, nc)) not in MOUNTAIN_BLOCKED_EDGES
                ):
                    link((r, c), (nr, nc))

    # Diagonal connections radiating from every Camp to its 4 diagonal neighbors
    for cr, cc in ALL_CAMPS:
        for dr in (-1, 1):
            for dc in (-1, 1):
                nr, nc = cr + dr, cc + dc
                if 0 <= nr < ROWS and 0 <= nc < COLS:
                    link((cr, cc), (nr, nc))

    return {k: frozenset(v) for k, v in adj.items()}


RAIL_ADJ: dict[tuple[int, int], frozenset[tuple[int, int]]] = _build_rail_adj()
STEP_ADJ: dict[tuple[int, int], frozenset[tuple[int, int]]] = _build_step_adj()
RAIL_NODES: frozenset[tuple[int, int]] = frozenset(RAIL_ADJ.keys())

# 3 authentic preset formations for Human side (rows 6..11, 25 non-camp cells)
HUMAN_FORMATIONS: dict[FormationName, dict[tuple[int, int], str]] = {
    "balanced": {
        # Row 6 (frontline: no bombs, no mines, no flag)
        (6, 0): "regiment",
        (6, 1): "company",
        (6, 2): "division",
        (6, 3): "company",
        (6, 4): "brigade",
        # Row 7 (camps at 7,1 and 7,3)
        (7, 0): "bomb",
        (7, 2): "corps",
        (7, 4): "division",
        # Row 8 (camp at 8,2)
        (8, 0): "sapper",
        (8, 1): "brigade",
        (8, 3): "commander",
        (8, 4): "sapper",
        # Row 9 (camps at 9,1 and 9,3)
        (9, 0): "battalion",
        (9, 2): "bomb",
        (9, 4): "battalion",
        # Row 10 (back-2 rail row)
        (10, 0): "mine",
        (10, 1): "mine",
        (10, 2): "sapper",
        (10, 3): "regiment",
        (10, 4): "platoon",
        # Row 11 (HQs at 11,1 and 11,3)
        (11, 0): "mine",
        (11, 1): "flag",
        (11, 2): "company",
        (11, 3): "platoon",
        (11, 4): "platoon",
    },
    "rush": {
        (6, 0): "commander",
        (6, 1): "platoon",
        (6, 2): "corps",
        (6, 3): "sapper",
        (6, 4): "division",
        (7, 0): "bomb",
        (7, 2): "division",
        (7, 4): "brigade",
        (8, 0): "brigade",
        (8, 1): "regiment",
        (8, 3): "bomb",
        (8, 4): "regiment",
        (9, 0): "sapper",
        (9, 2): "battalion",
        (9, 4): "battalion",
        (10, 0): "company",
        (10, 1): "company",
        (10, 2): "mine",
        (10, 3): "mine",
        (10, 4): "sapper",
        (11, 0): "platoon",
        (11, 1): "company",
        (11, 2): "platoon",
        (11, 3): "flag",
        (11, 4): "mine",
    },
    "fortress": {
        (6, 0): "sapper",
        (6, 1): "battalion",
        (6, 2): "company",
        (6, 3): "battalion",
        (6, 4): "sapper",
        (7, 0): "division",
        (7, 2): "bomb",
        (7, 4): "division",
        (8, 0): "regiment",
        (8, 1): "commander",
        (8, 3): "corps",
        (8, 4): "regiment",
        (9, 0): "bomb",
        (9, 2): "brigade",
        (9, 4): "brigade",
        (10, 0): "mine",
        (10, 1): "mine",
        (10, 2): "mine",
        (10, 3): "company",
        (10, 4): "sapper",
        (11, 0): "platoon",
        (11, 1): "flag",
        (11, 2): "company",
        (11, 3): "platoon",
        (11, 4): "platoon",
    },
}


def _normalize_mode(mode: object) -> LuzhanqiMode:
    if mode is None:
        return "dark"
    if not isinstance(mode, str):
        raise ValueError("模式必须是 dark（暗棋）或 open（明棋）")  # noqa: TRY004
    norm = mode.strip().lower()
    if not norm or norm == "duel":
        return "dark"
    if norm not in VALID_MODES:
        raise ValueError("模式必须是 dark（暗棋）或 open（明棋）")
    return norm  # type: ignore[return-value]


def _opponent(side: Side) -> Side:
    return "bot" if side == "human" else "human"


def _side_label(side: Side) -> str:
    return "玩家" if side == "human" else "Bot"


def _terrain_at(r: int, c: int) -> str:
    pos = (r, c)
    if pos in BOT_HQS:
        return "hq_bot"
    if pos in HUMAN_HQS:
        return "hq_human"
    if pos in BOT_CAMPS:
        return "camp_bot"
    if pos in HUMAN_CAMPS:
        return "camp_human"
    if pos in RAIL_NODES:
        return "rail"
    return "road"


def _validate_piece_placement(side: Side, piece_type: str, r: int, c: int) -> str | None:
    """Return Chinese error reason if `(piece_type)` cannot be deployed at `(r, c)` for `side`, else None."""
    own_rows = range(6, 12) if side == "human" else range(6)
    own_hqs = HUMAN_HQS if side == "human" else BOT_HQS
    own_camps = HUMAN_CAMPS if side == "human" else BOT_CAMPS
    front_row = 6 if side == "human" else 5
    back_two_rows = (10, 11) if side == "human" else (0, 1)

    if r not in own_rows or not (0 <= c < COLS):
        return "棋子必须布置在己方半场"
    if (r, c) in own_camps:
        return "开局时行营内不能放置棋子"
    if piece_type == "flag" and (r, c) not in own_hqs:
        return "军旗必须放置在己方大本营内"
    if piece_type == "mine" and r not in back_two_rows:
        return "地雷只能放置在己方后两排"
    if piece_type == "bomb" and r == front_row:
        return "炸弹不能放置在己方第一排（前线）"
    return None


@dataclass(slots=True)
class LuzhanqiPiece:
    owner: Side
    piece_type: str
    revealed: bool = False
    has_moved: bool = False

    @property
    def rank(self) -> int:
        return PIECE_SPECS[self.piece_type][0]

    @property
    def name_zh(self) -> str:
        return PIECE_SPECS[self.piece_type][1]

    @property
    def immobile(self) -> bool:
        return PIECE_SPECS[self.piece_type][3]

    def public_dict(self, *, visible: bool) -> dict[str, Any]:
        if not visible:
            return {
                "owner": self.owner,
                "revealed": False,
                "hidden": True,
                "name_zh": "?",
            }
        return {
            "owner": self.owner,
            "piece_type": self.piece_type,
            "rank": self.rank,
            "name_zh": self.name_zh,
            "immobile": self.immobile,
            "revealed": self.revealed,
            "hidden": False,
        }


class LuzhanqiGame:
    """Authentic 12x5 Chinese Military Chess (军棋/陆战棋) engine adhering to V20 Duel Contract."""

    GAME_TYPE: str = "luzhanqi"
    GAME_KIND: Literal["duel"] = "duel"
    TITLE_ZH: str = "军棋"
    MIN_PLAYERS: int = 1
    MAX_PLAYERS: int = 2
    DEFAULT_PLAYERS: int = 2
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "dark",
        seed: int | None = None,
        formation: str = "balanced",
        **kwargs: Any,
    ) -> None:
        del kwargs
        self.difficulty: Difficulty = normalize_difficulty(difficulty)
        self.mode: LuzhanqiMode = _normalize_mode(mode)

        norm_form = formation.strip().lower() if isinstance(formation, str) and formation.strip() else "balanced"
        if norm_form not in VALID_FORMATIONS:
            raise ValueError("阵型必须是 balanced、rush 或 fortress")
        self.human_formation: FormationName = norm_form  # type: ignore[assignment]

        self._seed: int = seed if is_strict_int(seed) else secrets.randbits(32)
        self._rng = random.Random(self._seed)

        self.phase: Phase = "playing"
        self.finished: bool = False
        self.winner: Winner = None
        self.winner_ids: list[str] = []
        self.turn: Side = "human"
        self.move_count: int = 0
        self.quiet_moves: int = 0
        self.status_text: str = (
            "军棋开局（暗棋模式）！首步走子前可切换阵型或微调换位，亦可直接出兵。"
            if self.mode == "dark"
            else "军棋开局（明棋模式）！首步走子前可切换阵型或微调换位，亦可直接出兵。"
        )
        self.events: list[dict[str, Any]] = []
        self._event_seq: int = 0

        self.board: list[list[LuzhanqiPiece | None]] = [
            [None for _ in range(COLS)] for _ in range(ROWS)
        ]

        # Pick bot formation randomly (and optionally mirror left/right) for unpredictability
        self._bot_formation: FormationName = self._rng.choice(("balanced", "rush", "fortress"))
        self._bot_mirrored: bool = bool(self._rng.randint(0, 1))
        self._deploy_side("bot", self._bot_formation, mirror_cols=self._bot_mirrored)
        self._deploy_side("human", self.human_formation, mirror_cols=False)

        self.captured: dict[Side, list[dict[str, Any]]] = {"human": [], "bot": []}
        self.flag_revealed: dict[Side, bool] = {
            "human": self.mode == "open",
            "bot": self.mode == "open",
        }
        self.last_move: dict[str, Any] | None = None
        self._win_reason: str = ""
        self._recent_moves: deque[tuple[int, int, int, int]] = deque(maxlen=12)
        # Non-cheating AI deduction: track human squares known to have turned rail corners (must be sapper!)
        self._deduced_human_sappers: set[tuple[int, int]] = set()

        self._push_event(
            "game_start",
            f"军棋（{'暗棋' if self.mode == 'dark' else '明棋'}）对局开始，首步走子前可切换阵型或换位。",
            {"difficulty": self.difficulty, "mode": self.mode},
        )

    def _deploy_side(self, side: Side, formation: FormationName, *, mirror_cols: bool) -> None:
        rows = range(6, 12) if side == "human" else range(6)
        for r in rows:
            for c in range(COLS):
                self.board[r][c] = None

        template = HUMAN_FORMATIONS[formation]
        initial_revealed = self.mode == "open"
        for (hr, hc), ptype in template.items():
            if side == "human":
                r, c = hr, (COLS - 1 - hc if mirror_cols else hc)
            else:
                r = ROWS - 1 - hr
                c = hc if mirror_cols else (COLS - 1 - hc)
            err = _validate_piece_placement(side, ptype, r, c)
            if err is not None:
                raise RuntimeError(f"内置阵型 {formation} 非法：{err}")
            self.board[r][c] = LuzhanqiPiece(
                owner=side,
                piece_type=ptype,
                revealed=initial_revealed,
                has_moved=False,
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

    def _find_flag(self, side: Side) -> tuple[int, int] | None:
        hqs = HUMAN_HQS if side == "human" else BOT_HQS
        for r, c in hqs:
            p = self.board[r][c]
            if p is not None and p.owner == side and p.piece_type == "flag":
                return (r, c)
        return None

    def _reveal_flag(self, owner: Side) -> None:
        pos = self._find_flag(owner)
        if pos is not None:
            flag_piece = self.board[pos[0]][pos[1]]
            if flag_piece is not None:
                flag_piece.revealed = True
        self.flag_revealed[owner] = True
        self._push_event(
            "flag_revealed",
            f"{_side_label(owner)}司令阵亡，{_side_label(owner)}军旗位置已暴露！",
            {"owner": owner, "flag_pos": list(pos) if pos is not None else None},
        )

    def _reachable_destinations(
        self,
        sr: int,
        sc: int,
        piece: LuzhanqiPiece,
    ) -> dict[tuple[int, int], bool]:
        """Return `{ (tr, tc): via_rail }` for all legal destinations of `piece` at `(sr, sc)`."""
        if piece.immobile or (sr, sc) in ALL_HQS:
            return {}

        dests: dict[tuple[int, int], bool] = {}

        # 1. Highway & camp-diagonal 1-step neighbors
        for nr, nc in STEP_ADJ.get((sr, sc), ()):
            target = self.board[nr][nc]
            if target is None or (target.owner != piece.owner and (nr, nc) not in ALL_CAMPS):
                dests[(nr, nc)] = False

        # 2. Railway movement (if starting on a railway node)
        if (sr, sc) in RAIL_ADJ:
            if piece.piece_type == "sapper":
                # Sapper rides ANY connected unobstructed railway path via BFS (can turn corners!)
                visited: set[tuple[int, int]] = {(sr, sc)}
                queue: deque[tuple[int, int]] = deque([(sr, sc)])
                while queue:
                    r, c = queue.popleft()
                    for nr, nc in RAIL_ADJ.get((r, c), ()):
                        if (nr, nc) in visited:
                            continue
                        visited.add((nr, nc))
                        target = self.board[nr][nc]
                        if target is None:
                            if (nr, nc) not in dests or abs(nr - sr) + abs(nc - sc) > 1:
                                dests[(nr, nc)] = True
                            queue.append((nr, nc))
                        else:
                            if (
                                target.owner != piece.owner
                                and (nr, nc) not in ALL_CAMPS
                                and ((nr, nc) not in dests or abs(nr - sr) + abs(nc - sc) > 1)
                            ):
                                dests[(nr, nc)] = True
                            # Blocked by piece: cannot pass through!
            else:
                # Normal movable pieces ride STRAIGHT unobstructed rail lines only
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    r, c = sr, sc
                    steps = 0
                    while True:
                        nr, nc = r + dr, c + dc
                        if (nr, nc) not in RAIL_ADJ.get((r, c), ()):
                            break
                        steps += 1
                        target = self.board[nr][nc]
                        if target is None:
                            if steps > 1 or (nr, nc) not in dests:
                                dests[(nr, nc)] = steps > 1
                            r, c = nr, nc
                        else:
                            if (
                                target.owner != piece.owner
                                and (nr, nc) not in ALL_CAMPS
                                and (steps > 1 or (nr, nc) not in dests)
                            ):
                                dests[(nr, nc)] = steps > 1
                            break

        return dests

    def get_legal_moves(self, side: Side | None = None) -> list[dict[str, Any]]:
        if self.finished:
            return []
        actor: Side = self.turn if side is None else side
        moves: list[dict[str, Any]] = []
        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is None or p.owner != actor or p.immobile or (r, c) in ALL_HQS:
                    continue
                dests = self._reachable_destinations(r, c, p)
                for (tr, tc), via_rail in dests.items():
                    target = self.board[tr][tc]
                    moves.append(
                        {
                            "from": [r, c],
                            "to": [tr, tc],
                            "attack": target is not None,
                            "via_rail": via_rail,
                            "into_camp": (tr, tc) in ALL_CAMPS,
                        }
                    )
        return moves

    def _parse_pair(self, raw: object, label: str) -> tuple[int, int]:
        if not isinstance(raw, (list, tuple)) or len(raw) != 2:
            raise ValueError(f"{label}格式错误，应为 [row, col]")
        r, c = raw[0], raw[1]
        if not (is_strict_int(r) and is_strict_int(c)):
            raise ValueError(f"{label}坐标必须是整数")
        ri, ci = int(r), int(c)
        if not (0 <= ri < ROWS and 0 <= ci < COLS):
            raise ValueError(f"{label}坐标超出棋盘范围")
        return ri, ci

    def _parse_move_coords(self, payload: Mapping[str, Any]) -> tuple[int, int, int, int]:
        if "from" in payload and "to" in payload:
            sr, sc = self._parse_pair(payload["from"], "起点")
            tr, tc = self._parse_pair(payload["to"], "终点")
        elif all(k in payload for k in ("from_row", "from_col", "to_row", "to_col")):
            sr, sc = self._parse_pair(
                [payload["from_row"], payload["from_col"]], "起点"
            )
            tr, tc = self._parse_pair(
                [payload["to_row"], payload["to_col"]], "终点"
            )
        else:
            raise ValueError("缺少起点或终点坐标（from/to 或 from_row/from_col/to_row/to_col）")
        if sr == tr and sc == tc:
            raise ValueError("起点和终点不能相同")
        return sr, sc, tr, tc

    def _resolve_combat(
        self,
        attacker: LuzhanqiPiece,
        defender: LuzhanqiPiece,
    ) -> Literal["capture_flag", "mutual_destroy", "mine_cleared", "attacker_wins", "defender_wins"]:
        if defender.piece_type == "flag":
            return "capture_flag"
        if attacker.piece_type == "bomb" or defender.piece_type == "bomb":
            return "mutual_destroy"
        if defender.piece_type == "mine":
            if attacker.piece_type == "sapper":
                return "mine_cleared"
            return "defender_wins"
        if attacker.rank > defender.rank:
            return "attacker_wins"
        if attacker.rank < defender.rank:
            return "defender_wins"
        return "mutual_destroy"

    def _finish(self, winner: Winner, reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [] if winner in (None, "draw") else [winner]
        self._win_reason = reason
        self.status_text = reason
        # Reveal all pieces at game end for post-game review
        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is not None:
                    p.revealed = True
        self.flag_revealed["human"] = True
        self.flag_revealed["bot"] = True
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

        # Pre-move-1 formation selection & custom swap (human only)
        if action == "select_formation":
            if actor != "human":
                raise ValueError("只有玩家可以切换开局阵型")
            if self.move_count > 0:
                raise ValueError("开局走子后不能再切换阵型")
            form = str(payload.get("formation") or "").strip().lower()
            if form not in VALID_FORMATIONS:
                raise ValueError("阵型必须是 balanced、rush 或 fortress")
            self.human_formation = form  # type: ignore[assignment]
            self._deploy_side("human", self.human_formation, mirror_cols=False)
            self.status_text = "玩家已切换开局阵型！可继续换位或直接走子开战。"
            self._push_event("formation", "玩家已切换开局阵型。")
            return {"ok": True, "action": "select_formation", "formation": form}

        if action == "swap":
            if actor != "human":
                raise ValueError("只有玩家可以调整开局布阵")
            if self.move_count > 0:
                raise ValueError("开局走子后不能再调整布阵")
            if "pos1" in payload and "pos2" in payload:
                r1, c1 = self._parse_pair(payload["pos1"], "位置1")
                r2, c2 = self._parse_pair(payload["pos2"], "位置2")
            elif "from" in payload and "to" in payload:
                r1, c1 = self._parse_pair(payload["from"], "位置1")
                r2, c2 = self._parse_pair(payload["to"], "位置2")
            else:
                raise ValueError("换位操作需要提供 pos1/pos2 或 from/to")
            if (r1, c1) == (r2, c2):
                raise ValueError("两个换位坐标不能相同")
            p1 = self.board[r1][c1]
            p2 = self.board[r2][c2]
            if p1 is None or p2 is None:
                raise ValueError("只能交换两枚已布置的己方棋子（行营开局必须留空）")
            if p1.owner != "human" or p2.owner != "human":
                raise ValueError("只能交换己方半场的棋子")

            err1 = _validate_piece_placement("human", p1.piece_type, r2, c2)
            if err1 is not None:
                raise ValueError(f"换位不合法：{p1.name_zh}不能放置到 ({r2},{c2})（{err1}）")
            err2 = _validate_piece_placement("human", p2.piece_type, r1, c1)
            if err2 is not None:
                raise ValueError(f"换位不合法：{p2.name_zh}不能放置到 ({r1},{c1})（{err2}）")

            self.board[r1][c1], self.board[r2][c2] = p2, p1
            text = f"玩家调整了开局布阵：交换 ({r1},{c1}) 与 ({r2},{c2})。"
            self.status_text = text
            self._push_event("swap", text, {"pos1": [r1, c1], "pos2": [r2, c2]})
            return {"ok": True, "action": "swap", "pos1": [r1, c1], "pos2": [r2, c2]}

        if actor != self.turn:
            raise ValueError("当前不是你的回合")
        if action != "move":
            raise ValueError(f"不支持的操作类型：{action}")

        sr, sc, tr, tc = self._parse_move_coords(payload)
        mover = self.board[sr][sc]
        if mover is None:
            raise ValueError("起点没有棋子")
        if mover.owner != actor:
            raise ValueError("只能移动己方棋子")
        if mover.piece_type == "flag":
            raise ValueError("军旗不可移动")
        if mover.piece_type == "mine":
            raise ValueError("地雷不可移动")
        if (sr, sc) in ALL_HQS:
            raise ValueError("大本营内的棋子不可移动")

        target = self.board[tr][tc]
        if target is not None and target.owner == actor:
            raise ValueError("目标位置已有己方棋子")
        if target is not None and (tr, tc) in ALL_CAMPS:
            raise ValueError("行营内的敌方棋子受到保护，不可被攻击")

        dests = self._reachable_destinations(sr, sc, mover)
        if (tr, tc) not in dests:
            if ((sr, sc), (tr, tc)) in MOUNTAIN_BLOCKED_EDGES:
                raise ValueError("山界阻挡，不能从第 1 列或第 3 列跨越前线")
            raise ValueError("移动路线不合法（无通路或铁路被阻挡）")

        via_rail = dests[(tr, tc)]
        mover.has_moved = True
        self.move_count += 1

        # Public AI deduction: if a human piece moved non-collinearly on rail, it MUST be a Sapper!
        if actor == "human":
            was_sapper = (sr, sc) in self._deduced_human_sappers
            self._deduced_human_sappers.discard((sr, sc))
            if (via_rail and sr != tr and sc != tc) or was_sapper:
                self._deduced_human_sappers.add((tr, tc))

        combat_outcome: str | None = None
        commander_lost_sides: list[Side] = []

        if target is None:
            self.board[sr][sc] = None
            self.board[tr][tc] = mover
            self.quiet_moves += 1
            move_text = f"{_side_label(actor)}调动一枚棋子 ({sr},{sc})→({tr},{tc})。"
            if mover.revealed:
                move_text = f"{_side_label(actor)}的{mover.name_zh} ({sr},{sc})→({tr},{tc})。"
        else:
            self.quiet_moves = 0
            # Combat reveals both engaged pieces (authentic dark mode combat reveal)
            mover.revealed = True
            target.revealed = True
            combat_outcome = self._resolve_combat(mover, target)

            att_info = {
                "owner": mover.owner,
                "piece_type": mover.piece_type,
                "rank": mover.rank,
                "name_zh": mover.name_zh,
            }
            def_info = {
                "owner": target.owner,
                "piece_type": target.piece_type,
                "rank": target.rank,
                "name_zh": target.name_zh,
            }

            if combat_outcome == "capture_flag":
                self.board[sr][sc] = None
                self.board[tr][tc] = mover
                self.captured[actor].append(def_info)
                move_text = f"{_side_label(actor)}的{mover.name_zh} ({sr},{sc})→({tr},{tc}) 夺取敌方军旗！"
            elif combat_outcome == "mine_cleared":
                self.board[sr][sc] = None
                self.board[tr][tc] = mover
                self.captured[actor].append(def_info)
                move_text = f"{_side_label(actor)}的工兵 ({sr},{sc})→({tr},{tc}) 成功排除了地雷！"
            elif combat_outcome == "attacker_wins":
                self.board[sr][sc] = None
                self.board[tr][tc] = mover
                self.captured[actor].append(def_info)
                if target.piece_type == "commander":
                    commander_lost_sides.append(target.owner)
                move_text = f"{_side_label(actor)}的{mover.name_zh} ({sr},{sc})→({tr},{tc}) 击溃了敌方{target.name_zh}！"
            elif combat_outcome == "defender_wins":
                self.board[sr][sc] = None
                # Defender survives on (tr, tc)
                self.captured[target.owner].append(att_info)
                if mover.piece_type == "commander":
                    commander_lost_sides.append(mover.owner)
                if target.piece_type == "mine":
                    move_text = f"{_side_label(actor)}的{mover.name_zh} ({sr},{sc})→({tr},{tc}) 触雷阵亡！"
                else:
                    move_text = f"{_side_label(actor)}的{mover.name_zh} ({sr},{sc})→({tr},{tc}) 攻打{target.name_zh}失败阵亡！"
            else:  # mutual_destroy
                self.board[sr][sc] = None
                self.board[tr][tc] = None
                self.captured[actor].append(def_info)
                self.captured[target.owner].append(att_info)
                if mover.piece_type == "commander":
                    commander_lost_sides.append(mover.owner)
                if target.piece_type == "commander":
                    commander_lost_sides.append(target.owner)
                move_text = f"{_side_label(actor)}的{mover.name_zh}与敌方{target.name_zh}在 ({tr},{tc}) 同归于尽！"

            if actor == "human" and combat_outcome in ("defender_wins", "mutual_destroy"):
                self._deduced_human_sappers.discard((tr, tc))

        # IMPORTANT: Do not leak hidden mover piece_type in last_move for non-combat dark moves!
        move_record: dict[str, Any] = {
            "actor": actor,
            "from": [sr, sc],
            "to": [tr, tc],
            "via_rail": via_rail,
            "combat": combat_outcome,
            "move_number": self.move_count,
        }
        if mover.revealed:
            move_record["piece"] = mover.name_zh
        if target is not None:
            move_record["target"] = target.name_zh
        self.last_move = move_record
        self._recent_moves.append((sr, sc, tr, tc))

        self._push_event("move", move_text, move_record)

        # Losing Commander immediately reveals that side's Flag!
        for lost_side in commander_lost_sides:
            if combat_outcome != "capture_flag":
                self._reveal_flag(lost_side)

        opp = _opponent(actor)
        if combat_outcome == "capture_flag":
            self._finish(actor, f"{_side_label(actor)}成功夺取{_side_label(opp)}军旗，{_side_label(actor)}大获全胜！")
        else:
            self.turn = opp
            opp_moves = self.get_legal_moves(opp)
            if not opp_moves:
                self._finish(actor, f"{_side_label(opp)}已无子可动，{_side_label(actor)}获胜！")
            elif self.quiet_moves >= MAX_QUIET_MOVES:
                self._finish("draw", f"双方连续 {MAX_QUIET_MOVES} 步未发生交战，判定和棋！")
            elif self.move_count >= MAX_PLIES:
                self._finish("draw", f"双方激战 {MAX_PLIES} 步未分胜负，判定和棋！")
            else:
                self.status_text = f"{move_text} 轮到{_side_label(self.turn)}行动。"

        return {
            "ok": True,
            "action": "move",
            "move": move_record,
            "combat": combat_outcome,
            "finished": self.finished,
            "winner": self.winner,
            "status_text": self.status_text,
        }

    # --- Non-Cheating Tactical AI (Railway BFS + Camp Control + Sapper Scouting) ---

    def _estimate_unknown_human_combat(
        self,
        att: LuzhanqiPiece,
        tr: int,
        tc: int,
        target: LuzhanqiPiece,
    ) -> float:
        """Estimate expected value of `att` attacking `target` WITHOUT peeking at hidden rank."""
        if target.revealed:
            outcome = self._resolve_combat(att, target)
            if outcome == "capture_flag":
                return 5000.0
            if outcome == "mine_cleared":
                return 85.0  # Sapper clearing mine is huge!
            if outcome == "attacker_wins":
                return AI_PIECE_VALUE[target.piece_type] * 1.25
            if outcome == "mutual_destroy":
                return AI_PIECE_VALUE[target.piece_type] - AI_PIECE_VALUE[att.piece_type] + 12.0
            # defender_wins
            return -AI_PIECE_VALUE[att.piece_type] * 1.15

        # Hidden enemy piece: reason strictly from public clues!
        if (tr, tc) in HUMAN_HQS:
            if self.flag_revealed["human"]:
                # True flag is already revealed at the other HQ; this unrevealed HQ is just an immobile defender/mine!
                return -30.0 if att.piece_type in ("commander", "corps") else 10.0
            # Could be the enemy Flag! Especially attractive for scouts / medium pieces
            if att.piece_type in ("commander", "corps"):
                return 35.0
            return 220.0

        # Deduced sapper (moved around rail corners)
        if (tr, tc) in self._deduced_human_sappers:
            if att.rank >= 2:
                return 62.0
            if att.piece_type == "sapper":
                return 12.0
            return -10.0

        # Back two rows (10..11) and never moved => high chance of Mine!
        if tr in (10, 11) and not target.has_moved:
            if att.piece_type == "sapper":
                return 72.0  # Sappers LOVE scouting/clearing unmoved back-row pieces!
            if att.piece_type == "bomb":
                return 28.0  # Bomb can clear stubborn mines blocking HQ
            if att.rank >= 7:
                return -90.0  # Never suicide Commander/Corps/Division into likely Mine!
            if att.rank <= 3:
                return 8.0   # Cheap scout probe
            return -25.0

        # Front/midfield unknown enemy piece: probe with cheap/mid pieces, dominate with strong ones
        if att.piece_type == "bomb":
            return 14.0 if target.has_moved else -5.0
        if att.piece_type == "sapper":
            return -15.0  # Save sapper for back-row mines & HQ flag!
        if att.rank >= 8:
            # Commander/Corps: great against moved frontline pieces (usually officers, risk of bomb)
            return 42.0 if tr <= 8 else 20.0
        if att.rank >= 5:
            return 34.0
        return 26.0  # Cheap units love probing unknown enemies to gain info!

    def _bot_hq_threat_squares(self) -> set[tuple[int, int]]:
        """Squares containing human pieces dangerously close to Bot's Flag HQ."""
        flag_pos = self._find_flag("bot")
        if flag_pos is None:
            return set()
        fr, fc = flag_pos
        threats: set[tuple[int, int]] = set()
        for r in range(ROWS):
            for c in range(COLS):
                p = self.board[r][c]
                if p is not None and p.owner == "human" and abs(r - fr) + abs(c - fc) <= 3:
                    threats.add((r, c))
        return threats

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None

        moves = self.get_legal_moves("bot")
        if not moves:
            self._finish("human", "Bot 已无子可动，玩家获胜！")
            return {"ok": True, "action": "forfeit", "finished": True, "winner": "human"}

        human_flag_known = self._find_flag("human") if self.flag_revealed["human"] else None
        # Target coordinates for forward pressure
        target_hqs = [human_flag_known] if human_flag_known is not None else list(HUMAN_HQS)
        hq_threats = self._bot_hq_threat_squares()
        recent_counter = Counter(self._recent_moves)

        scored: list[tuple[float, dict[str, Any]]] = []
        for mv in moves:
            sr, sc = mv["from"]
            tr, tc = mv["to"]
            mover = self.board[sr][sc]
            assert mover is not None
            target = self.board[tr][tc]

            score = 0.0
            if target is not None:
                score += self._estimate_unknown_human_combat(mover, tr, tc, target)
                # Bonus for eliminating enemies threatening our HQ!
                if (tr, tc) in hq_threats:
                    score += 55.0
                # If attacking an enemy on a railway line, slight tactical bonus
                if (tr, tc) in RAIL_NODES:
                    score += 6.0
            else:
                # Positional / tactical movement
                # 1. Camp safety & control
                if (tr, tc) in ALL_CAMPS and (sr, sc) not in ALL_CAMPS:
                    camp_bonus = 24.0 if mover.rank >= 6 else 14.0
                    # Extra value for occupying forward enemy camps (7,1),(7,3),(8,2)!
                    if (tr, tc) in HUMAN_CAMPS:
                        camp_bonus += 22.0
                    score += camp_bonus
                elif (sr, sc) in ALL_CAMPS and (tr, tc) not in ALL_CAMPS:
                    # Leaving camp: slight reluctance for high-rank pieces unless advancing aggressively
                    score -= 10.0 if mover.rank >= 7 else 4.0

                # 2. Forward advancement towards human HQs (especially revealed flag!)
                old_dist = min(abs(sr - hr) + abs(sc - hc) for hr, hc in target_hqs)
                new_dist = min(abs(tr - hr) + abs(tc - hc) for hr, hc in target_hqs)
                advance = old_dist - new_dist
                if human_flag_known is not None:
                    score += advance * 14.0
                else:
                    score += advance * 9.5

                # 3. Railway mobility bonus (especially for Sapper reaching back rows!)
                if mv["via_rail"]:
                    score += 8.0
                    if mover.piece_type == "sapper" and tr >= 9:
                        score += 24.0

                # 4. HQ defense if human is approaching our flag
                if hq_threats and mover.piece_type != "bomb":
                    bot_flag = self._find_flag("bot")
                    if bot_flag is not None:
                        d_old = abs(sr - bot_flag[0]) + abs(sc - bot_flag[1])
                        d_new = abs(tr - bot_flag[0]) + abs(tc - bot_flag[1])
                        if d_new < d_old and d_new <= 2:
                            score += 26.0

                # 5. Avoid stepping into an empty HQ (gets permanently stuck!)
                if (tr, tc) in ALL_HQS:
                    score -= 180.0

                # 6. Hard mode danger check: avoid exposing high-rank piece to adjacent revealed stronger enemy or bomb
                if self.difficulty == "hard" and (tr, tc) not in ALL_CAMPS:
                    for nr, nc in STEP_ADJ.get((tr, tc), ()):
                        adj = self.board[nr][nc]
                        if (
                            adj is not None
                            and adj.owner == "human"
                            and adj.revealed
                            and (adj.piece_type == "bomb" or adj.rank > mover.rank)
                        ):
                            score -= AI_PIECE_VALUE[mover.piece_type] * 0.48

            # Anti-oscillation / anti-repetition penalty to guarantee brisk progress
            rev_count = recent_counter[(tr, tc, sr, sc)] + recent_counter[(sr, sc, tr, tc)]
            if rev_count > 0:
                score -= 28.0 * rev_count

            # Encourage breaking quiet streaks with attacks
            if self.quiet_moves >= 15 and target is not None:
                score += 25.0

            scored.append((score, mv))

        scored.sort(key=lambda item: item[0], reverse=True)

        if self.difficulty == "easy":
            pool = scored[: min(5, len(scored))]
            weights = [max(1, 6 - idx) for idx in range(len(pool))]
            chosen = self._rng.choices([m for _, m in pool], weights=weights, k=1)[0]
        elif self.difficulty == "normal":
            best_v = scored[0][0]
            near = [m for v, m in scored if v >= best_v - 6.0][:3]
            chosen = self._rng.choice(near)
        else:
            best_v = scored[0][0]
            tied = [m for v, m in scored if v >= best_v - 0.5]
            chosen = self._rng.choice(tied)

        return self.apply_action(
            "bot",
            {"action": "move", "from": chosen["from"], "to": chosen["to"]},
        )

    def get_result_summary(self) -> dict[str, Any]:
        h_left = self._piece_count("human")
        b_left = self._piece_count("bot")
        if self.winner == "human":
            score_text = f"玩家胜（剩余兵力 {h_left} : {b_left}）"
        elif self.winner == "bot":
            score_text = f"Bot 胜（剩余兵力 {h_left} : {b_left}）"
        elif self.winner == "draw":
            score_text = f"和棋（剩余兵力 {h_left} : {b_left}，共 {self.move_count} 步）"
        else:
            score_text = f"对局进行中（剩余兵力 {h_left} : {b_left}）"

        highlights: list[str] = []
        if self._win_reason:
            highlights.append(self._win_reason)
        highlights.append(
            f"战损统计：玩家消灭 {len(self.captured['human'])} 子，Bot 消灭 {len(self.captured['bot'])} 子"
        )
        return {
            "winner": self.winner,
            "score_text": score_text,
            "highlights": highlights,
            "move_count": self.move_count,
        }

    def _is_piece_visible_to(self, piece: LuzhanqiPiece, viewer_id: str) -> bool:
        if self.finished or self.mode == "open":
            return True
        if piece.revealed:
            return True
        return viewer_id == piece.owner

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        # Strictly guard legal_moves in dark mode so opponent/spectator cannot infer hidden mines/flag/sappers!
        can_see_turn_moves = (
            not self.finished
            and (self.mode == "open" or viewer_id == self.turn)
        )
        legal = self.get_legal_moves() if can_see_turn_moves else []
        by_from: dict[str, list[list[int]]] = {}
        for m in legal:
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
                    vis = self._is_piece_visible_to(p, viewer_id)
                    row_out.append(p.public_dict(visible=vis))
            board_view.append(row_out)

        terrain: list[list[str]] = [
            [_terrain_at(r, c) for c in range(COLS)] for r in range(ROWS)
        ]

        show_human_form = self.finished or self.mode == "open" or viewer_id == "human"
        data: dict[str, Any] = {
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
            "max_plies": MAX_PLIES,
            "status_text": self.status_text,
            "rows": ROWS,
            "cols": COLS,
            "can_edit_formation": self.move_count == 0 and not self.finished,
            "available_formations": sorted(VALID_FORMATIONS),
            "human_formation": self.human_formation if show_human_form else None,
            "flag_revealed": dict(self.flag_revealed),
            "terrain": terrain,
            "mountain_blocked_cols": [1, 3],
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
        if self.finished or self.mode == "open":
            data["bot_formation"] = self._bot_formation
        return data
