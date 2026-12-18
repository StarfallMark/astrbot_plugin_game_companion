from __future__ import annotations

import random
from collections.abc import Mapping
from typing import Any

from .base import is_strict_int as _is_strict_int
from .base import normalize_difficulty as _normalize_difficulty

GAME_TYPE = "dots_boxes"
GAME_KIND = "duel"
TITLE_ZH = "点格棋"
MIN_PLAYERS = 1
MAX_PLAYERS = 2
DEFAULT_PLAYERS = 2

DEFAULT_SIZE = 5  # 5x5 boxes (6x6 dots)
MIN_SIZE = 2
MAX_SIZE = 6
MAX_EVENTS = 80

Edge = tuple[str, int, int]


def _adjacent_boxes(size: int, kind: str, r: int, c: int) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    if kind == "h":
        if r > 0:
            out.append((r - 1, c))
        if r < size:
            out.append((r, c))
    else:
        if c > 0:
            out.append((r, c - 1))
        if c < size:
            out.append((r, c))
    return out


def _box_edges(br: int, bc: int) -> tuple[Edge, Edge, Edge, Edge]:
    return (
        ("h", br, bc),
        ("h", br + 1, bc),
        ("v", br, bc),
        ("v", br, bc + 1),
    )


def _is_edge_drawn(
    h: list[list[str | None]], v: list[list[str | None]], edge: Edge
) -> bool:
    kind, r, c = edge
    return (h[r][c] is not None) if kind == "h" else (v[r][c] is not None)


def _box_side_count(
    h: list[list[str | None]], v: list[list[str | None]], br: int, bc: int
) -> int:
    return (
        (1 if h[br][bc] is not None else 0)
        + (1 if h[br + 1][bc] is not None else 0)
        + (1 if v[br][bc] is not None else 0)
        + (1 if v[br][bc + 1] is not None else 0)
    )


def _box_open_edges(
    h: list[list[str | None]], v: list[list[str | None]], br: int, bc: int
) -> list[Edge]:
    return [e for e in _box_edges(br, bc) if not _is_edge_drawn(h, v, e)]


def _clone_edges(
    h: list[list[str | None]], v: list[list[str | None]]
) -> tuple[list[list[str | None]], list[list[str | None]]]:
    return [list(row) for row in h], [list(row) for row in v]


def _simulate_greedy_cascade(
    h_in: list[list[str | None]],
    v_in: list[list[str | None]],
    size: int,
    first_edge: Edge | None = None,
) -> tuple[int, list[list[str | None]], list[list[str | None]]]:
    """Simulate placing `first_edge` (optional) and then greedily capturing every
    available 3-sided box cascade. Returns (boxes_captured_in_cascade, h_after, v_after)."""
    h, v = _clone_edges(h_in, v_in)
    if first_edge is not None:
        kind, r, c = first_edge
        if kind == "h":
            h[r][c] = "sim"
        else:
            v[r][c] = "sim"

    captured = 0
    while True:
        progress = False
        for br in range(size):
            for bc in range(size):
                if _box_side_count(h, v, br, bc) == 3:
                    open_e = _box_open_edges(h, v, br, bc)[0]
                    ek, er, ec = open_e
                    if ek == "h":
                        h[er][ec] = "sim"
                    else:
                        v[er][ec] = "sim"
                    # Count how many boxes this single edge completed (1 or 2)
                    for abr, abc in _adjacent_boxes(size, ek, er, ec):
                        if _box_side_count(h, v, abr, abc) == 4:
                            captured += 1
                    progress = True
        if not progress:
            break
    return captured, h, v


def _min_next_chain_size(
    h: list[list[str | None]], v: list[list[str | None]], size: int
) -> int:
    """Compute the minimum cascade size among all remaining undrawn edges."""
    best = 999
    for r in range(size + 1):
        for c in range(size):
            if h[r][c] is None:
                casc, _, _ = _simulate_greedy_cascade(h, v, size, ("h", r, c))
                if casc < best:
                    best = casc
                    if best == 0:
                        return 0
    for r in range(size):
        for c in range(size + 1):
            if v[r][c] is None:
                casc, _, _ = _simulate_greedy_cascade(h, v, size, ("v", r, c))
                if casc < best:
                    best = casc
                    if best == 0:
                        return 0
    return 0 if best == 999 else best


class DotsBoxesGame:
    """Authentic Dots & Boxes (点格棋) duel engine with double-cross & chain AI."""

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
        size: int = DEFAULT_SIZE,
        **kwargs: Any,
    ) -> None:
        _ = mode
        raw_size = kwargs.get("grid_size", kwargs.get("boxes", size))
        if not _is_strict_int(raw_size) or not (MIN_SIZE <= int(raw_size) <= MAX_SIZE):
            raise ValueError(f"点格棋格子边长 size 必须为 {MIN_SIZE}..{MAX_SIZE} 的整数（推荐 4 或 5）")

        self.game_type: str = GAME_TYPE
        self.difficulty: str = _normalize_difficulty(difficulty)
        self.mode: str = "duel"
        self.seed: int | None = seed
        self._rng: random.Random = random.Random(seed)

        self.size: int = int(raw_size)
        self.dot_size: int = self.size + 1
        self.total_boxes: int = self.size * self.size
        self.total_edges: int = 2 * self.size * (self.size + 1)

        first = str(kwargs.get("first_player") or "").strip().lower()
        side = str(kwargs.get("side") or "").strip().lower()
        self.turn: str = "bot" if (first == "bot" or side == "second") else "human"

        # h[r][c]: r in 0..size, c in 0..size-1
        self.h: list[list[str | None]] = [
            [None for _ in range(self.size)] for _ in range(self.size + 1)
        ]
        # v[r][c]: r in 0..size-1, c in 0..size
        self.v: list[list[str | None]] = [
            [None for _ in range(self.size + 1)] for _ in range(self.size)
        ]
        # boxes[r][c]: r in 0..size-1, c in 0..size-1
        self.boxes: list[list[str | None]] = [
            [None for _ in range(self.size)] for _ in range(self.size)
        ]
        self.scores: dict[str, int] = {"human": 0, "bot": 0}
        self.edges_drawn: int = 0

        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self._seq: int = 0
        self.last_move: dict[str, Any] | None = None
        self.events: list[dict[str, Any]] = []

        starter = "你" if self.turn == "human" else "星穹对手"
        self.status_text: str = (
            f"点格棋开局（{self.size}×{self.size} 格 · {self.dot_size}×{self.dot_size} 星点）！"
            f"轮到{starter}连线。"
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

    def get_legal_edges(self) -> list[Edge]:
        if self.finished:
            return []
        edges: list[Edge] = []
        for r in range(self.size + 1):
            for c in range(self.size):
                if self.h[r][c] is None:
                    edges.append(("h", r, c))
        for r in range(self.size):
            for c in range(self.size + 1):
                if self.v[r][c] is None:
                    edges.append(("v", r, c))
        return edges

    def _parse_edge(self, payload: Mapping[str, Any]) -> Edge:
        raw_kind = (
            payload.get("kind")
            or payload.get("edge_type")
            or payload.get("orientation")
            or payload.get("orient")
            or ""
        )
        kind = str(raw_kind).strip().lower()
        if kind in ("h", "horiz", "horizontal"):
            kind = "h"
        elif kind in ("v", "vert", "vertical"):
            kind = "v"
        else:
            raise ValueError("边类型 kind 必须是 h（横边）或 v（竖边）")

        r = payload.get("row", payload.get("r"))
        c = payload.get("col", payload.get("c"))
        if not (_is_strict_int(r) and _is_strict_int(c)):
            raise ValueError("边坐标 row/col 必须为整数")
        ri, ci = int(r), int(c)
        if kind == "h":
            if not (0 <= ri <= self.size and 0 <= ci < self.size):
                raise ValueError(
                    f"横边坐标 ({ri}, {ci}) 越界（范围 row: 0..{self.size}, col: 0..{self.size - 1}）"
                )
        else:
            if not (0 <= ri < self.size and 0 <= ci <= self.size):
                raise ValueError(
                    f"竖边坐标 ({ri}, {ci}) 越界（范围 row: 0..{self.size - 1}, col: 0..{self.size}）"
                )
        return (kind, ri, ci)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004
        if self.finished:
            raise ValueError("点格棋对局已结束")

        actor = str(actor_id or "").strip().lower()
        if actor not in ("human", "bot"):
            raise ValueError(f"未知行动方：{actor_id}")

        action = str(payload.get("action") or "draw").strip().lower()
        if action in ("resign", "surrender"):
            winner = "bot" if actor == "human" else "human"
            self.finished = True
            self.phase = "finished"
            self.winner = winner
            self.winner_ids = [winner]
            label = "你" if actor == "human" else "星穹对手"
            win_label = "星穹对手" if winner == "bot" else "你"
            self.status_text = f"{label}选择认输，{win_label}赢得点格棋对决！"
            self._push_event("finish", winner, self.status_text, winner=winner)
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
            raise ValueError("当前尚未轮到你连线")

        if action not in ("draw", "edge", "move", "line"):
            raise ValueError(f"不支持的点格棋操作：{action}")

        edge = self._parse_edge(payload)
        if _is_edge_drawn(self.h, self.v, edge):
            raise ValueError("这条边已经连过了，请选择未绘制的边")

        return self._execute_draw(actor, edge)

    def _execute_draw(self, actor: str, edge: Edge) -> dict[str, Any]:
        kind, r, c = edge
        if kind == "h":
            self.h[r][c] = actor
        else:
            self.v[r][c] = actor

        self.edges_drawn += 1
        self.move_count += 1

        completed_boxes: list[list[int]] = []
        for br, bc in _adjacent_boxes(self.size, kind, r, c):
            if self.boxes[br][bc] is None and _box_side_count(self.h, self.v, br, bc) == 4:
                self.boxes[br][bc] = actor
                self.scores[actor] += 1
                completed_boxes.append([br, bc])

        total_claimed = self.scores["human"] + self.scores["bot"]
        extra_turn = False
        actor_zh = "你" if actor == "human" else "星穹对手"
        opp = "bot" if actor == "human" else "human"
        opp_zh = "星穹对手" if opp == "bot" else "你"

        if total_claimed >= self.total_boxes:
            self.finished = True
            self.phase = "finished"
            hs = self.scores["human"]
            bs = self.scores["bot"]
            if hs > bs:
                self.winner = "human"
                self.winner_ids = ["human"]
                verdict = f"棋盘全部封格（你 {hs} : 对手 {bs}），你赢得点格棋胜利！"
            elif bs > hs:
                self.winner = "bot"
                self.winner_ids = ["bot"]
                verdict = f"棋盘全部封格（你 {hs} : 对手 {bs}），星穹对手赢得胜利！"
            else:
                self.winner = "draw"
                self.winner_ids = []
                verdict = f"棋盘全部封格（{hs} : {bs}），双方战成平局！"
            self.status_text = verdict
        elif completed_boxes:
            extra_turn = True
            self.turn = actor
            cnt = len(completed_boxes)
            if cnt == 2:
                self.status_text = (
                    f"{actor_zh}一举连封 2 格（当前 {self.scores['human']}:{self.scores['bot']}），"
                    f"继续行动！"
                )
            else:
                self.status_text = (
                    f"{actor_zh}封下 1 格（当前 {self.scores['human']}:{self.scores['bot']}），"
                    f"获得额外回合！"
                )
        else:
            self.turn = opp
            dir_zh = "横边" if kind == "h" else "竖边"
            self.status_text = f"{actor_zh}连下{dir_zh} ({r}, {c})，轮到{opp_zh}连线。"

        self.last_move = {
            "actor": actor,
            "kind": kind,
            "row": r,
            "col": c,
            "completed_boxes": completed_boxes,
            "extra_turn": extra_turn,
        }
        self._push_event(
            "finish" if self.finished else "draw",
            actor,
            self.status_text,
            edge={"kind": kind, "row": r, "col": c},
            completed_boxes=completed_boxes,
            extra_turn=extra_turn,
        )

        return {
            "ok": True,
            "action": "draw",
            "actor": actor,
            "kind": kind,
            "row": r,
            "col": c,
            "completed_boxes": completed_boxes,
            "extra_turn": extra_turn,
            "scores": dict(self.scores),
            "finished": self.finished,
            "winner": self.winner,
            "turn": self.turn,
            "move_count": self.move_count,
            "status_text": self.status_text,
        }

    # ------------------------------------------------------------------
    # Smart AI (Capture / Safe / Smallest-Chain Sacrifice / Hard Double-Cross)
    # ------------------------------------------------------------------

    def _find_double_cross_edge(self) -> Edge | None:
        """Detect the classic Dots & Boxes double-cross (hard-hearted handout) move.

        When no safe moves remain on the board and the currently open chain has
        exactly 2 boxes left while a larger unopened chain (>= 3 boxes) awaits
        afterward (and taking the 2 boxes would not already clinch victory),
        playing the far closing edge hands the 2-box double pair to the opponent
        so the opponent must open the larger chain for us!
        """
        active_boxes, h_after, v_after = _simulate_greedy_cascade(
            self.h, self.v, self.size, first_edge=None
        )
        if active_boxes != 2:
            return None

        # Never give up boxes if taking them already wins the game
        if self.scores["bot"] + active_boxes > self.total_boxes // 2:
            return None

        # Check remaining unopened boxes after this 2-box chain
        remaining_after = (
            self.total_boxes - self.scores["human"] - self.scores["bot"] - active_boxes
        )
        if remaining_after < 3:
            return None

        next_chain = _min_next_chain_size(h_after, v_after, self.size)
        if next_chain < 3:
            return None

        # Locate the exact 2-box pair (B1 with 3 sides sharing e_shared with 2-sided B2)
        for br in range(self.size):
            for bc in range(self.size):
                if _box_side_count(self.h, self.v, br, bc) != 3:
                    continue
                e_shared = _box_open_edges(self.h, self.v, br, bc)[0]
                adj = _adjacent_boxes(self.size, *e_shared)
                others = [b for b in adj if b != (br, bc)]
                if len(others) != 1:
                    continue
                b2r, b2c = others[0]
                if _box_side_count(self.h, self.v, b2r, b2c) != 2:
                    continue
                b2_open = _box_open_edges(self.h, self.v, b2r, b2c)
                far_edges = [e for e in b2_open if e != e_shared]
                if len(far_edges) != 1:
                    continue
                e_far = far_edges[0]

                # Ensure e_far does NOT immediately complete any box (so turn passes!)
                completes_now = any(
                    _box_side_count(self.h, self.v, ar, ac) == 3
                    for ar, ac in _adjacent_boxes(self.size, *e_far)
                )
                if completes_now:
                    continue

                # Ensure opponent's immediate cascade after e_far is EXACTLY 2 boxes
                opp_gain, _, _ = _simulate_greedy_cascade(
                    self.h, self.v, self.size, first_edge=e_far
                )
                if opp_gain == 2:
                    return e_far

        return None

    def _choose_bot_edge(self) -> Edge:
        legal = self.get_legal_edges()
        if len(legal) == 1:
            return legal[0]

        capturing: list[tuple[int, Edge]] = []
        safe: list[tuple[int, Edge]] = []
        giving: list[Edge] = []

        for edge in legal:
            adj = _adjacent_boxes(self.size, *edge)
            counts = [_box_side_count(self.h, self.v, br, bc) for br, bc in adj]
            comp = sum(1 for cnt in counts if cnt == 3)
            if comp > 0:
                capturing.append((comp, edge))
            elif all(cnt < 2 for cnt in counts):
                max_cnt = max(counts) if counts else 0
                safe.append((max_cnt, edge))
            else:
                giving.append(edge)

        # 1. Capturing moves (with hard-mode double-cross tactic when no safe edges left!)
        if capturing:
            if self.difficulty == "hard" and not safe:
                dc_edge = self._find_double_cross_edge()
                if dc_edge is not None:
                    return dc_edge

            # Always prefer completing 2 boxes on a single edge first
            capturing.sort(key=lambda item: item[0], reverse=True)
            best_comp = capturing[0][0]
            top_caps = [e for comp, e in capturing if comp == best_comp]
            if self.difficulty == "hard" and best_comp == 1 and len(top_caps) > 1 and not safe:
                # Prefer an edge that keeps a 2-box end intact if possible
                for e in top_caps:
                    h2, v2 = _clone_edges(self.h, self.v)
                    ek, er, ec = e
                    if ek == "h":
                        h2[er][ec] = "sim"
                    else:
                        v2[er][ec] = "sim"
                    rem, _, _ = _simulate_greedy_cascade(h2, v2, self.size)
                    if rem == 2:
                        return e
            return self._rng.choice(top_caps)

        # 2. Safe moves (never give away 3rd side of a 2-sided box!)
        if safe:
            if self.difficulty == "easy" and giving and self._rng.random() < 0.12:
                return self._rng.choice(giving)
            if self.difficulty == "hard":
                # Prefer edges that keep adjacent boxes at 0 sides rather than creating 2-sided corridors
                min_adj = min(mc for mc, _ in safe)
                best_safe = [e for mc, e in safe if mc == min_adj]
                # Mild center preference for board flexibility
                mid = self.size * 0.5
                best_safe.sort(
                    key=lambda e: abs(e[1] - mid) + abs(e[2] - mid) + self._rng.uniform(0.0, 0.4)
                )
                return best_safe[0]
            if self.difficulty == "normal":
                min_adj = min(mc for mc, _ in safe)
                best_safe = [e for mc, e in safe if mc == min_adj]
                return self._rng.choice(best_safe)
            return self._rng.choice([e for _, e in safe])

        # 3. No safe moves left -> smallest-chain sacrifice!
        sacrifices: list[tuple[int, Edge]] = []
        for edge in giving:
            casc, _, _ = _simulate_greedy_cascade(self.h, self.v, self.size, first_edge=edge)
            sacrifices.append((casc, edge))
        sacrifices.sort(key=lambda item: item[0])

        if self.difficulty == "easy":
            pool = sacrifices[: min(3, len(sacrifices))]
            weights = [max(1, len(pool) - i) for i in range(len(pool))]
            return self._rng.choices([e for _, e in pool], weights=weights, k=1)[0]

        min_casc = sacrifices[0][0]
        best_sacs = [e for c, e in sacrifices if c == min_casc]
        return self._rng.choice(best_sacs)

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        edge = self._choose_bot_edge()
        return self._execute_draw("bot", edge)

    # ------------------------------------------------------------------
    # Serialization & Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        viewer = str(viewer_id or "human").strip()
        legal_edges = [
            {"kind": k, "row": r, "col": c} for k, r, c in self.get_legal_edges()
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
            "turn": self.turn,
            "is_bot_turn": self.is_bot_turn(),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "viewer_id": viewer,
            "size": self.size,
            "dot_size": self.dot_size,
            "total_boxes": self.total_boxes,
            "total_edges": self.total_edges,
            "edges_drawn": self.edges_drawn,
            "edges_remaining": self.total_edges - self.edges_drawn,
            "h": [list(row) for row in self.h],
            "v": [list(row) for row in self.v],
            "boxes": [list(row) for row in self.boxes],
            "scores": dict(self.scores),
            "legal_edges": legal_edges,
            "last_move": dict(self.last_move) if self.last_move is not None else None,
            "events": [dict(ev) for ev in self.events[-30:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        return {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "finished": self.finished,
            "phase": self.phase,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "scores": dict(self.scores),
            "status_text": self.status_text,
            "summary": self.status_text,
        }
