from __future__ import annotations

import random
import secrets
import time
from typing import Any, Literal

from .gomoku import Difficulty

HiveActor = Literal["human", "bot"]
HiveWinner = Literal["human", "bot", "draw", ""]
HiveColor = Literal["white", "black"]
PieceType = Literal["queen", "beetle", "spider", "grasshopper", "ant"]
HexCoord = tuple[int, int]

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
HEX_DIRS: tuple[HexCoord, ...] = (
    (1, 0),
    (1, -1),
    (0, -1),
    (-1, 0),
    (-1, 1),
    (0, 1),
)
PIECE_ORDER: tuple[PieceType, ...] = (
    "queen",
    "beetle",
    "spider",
    "grasshopper",
    "ant",
)
PIECE_SET: frozenset[str] = frozenset(PIECE_ORDER)
INITIAL_RESERVE: dict[str, int] = {
    "queen": 1,
    "beetle": 2,
    "spider": 2,
    "grasshopper": 3,
    "ant": 3,
}
PIECE_CN: dict[str, str] = {
    "queen": "蜂后",
    "beetle": "甲虫",
    "spider": "蜘蛛",
    "grasshopper": "蚱蜢",
    "ant": "兵蚁",
}
PIECE_ATTACK_VALUE: dict[str, float] = {
    "queen": 20.0,
    "ant": 44.0,
    "beetle": 38.0,
    "grasshopper": 30.0,
    "spider": 24.0,
}

MAX_PLIES_DRAW = 200


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _opp_actor(actor: HiveActor) -> HiveActor:
    return "bot" if actor == "human" else "human"


def _hex_dist(a: HexCoord, b: HexCoord) -> int:
    dq = a[0] - b[0]
    dr = a[1] - b[1]
    return (abs(dq) + abs(dq + dr) + abs(dr)) // 2


def _hex_neighbors(pos: HexCoord) -> tuple[HexCoord, ...]:
    q, r = pos
    return (
        (q + 1, r),
        (q + 1, r - 1),
        (q, r - 1),
        (q - 1, r),
        (q - 1, r + 1),
        (q, r + 1),
    )


class HiveGame:
    """Authoritative axial-hex Hive (昆虫棋) 1v1 engine with One-Hive & gate rules and <80ms AI."""

    game_type: str = "hive"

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
            self.human_color: HiveColor = "white"
        elif norm_side in {"human_black", "black", "b"}:
            self.human_color = "black"
        elif norm_side == "random":
            self.human_color = self._rng.choice(("white", "black"))
        else:
            raise ValueError("执棋方必须是 human_white、human_black 或 random")

        self.bot_color: HiveColor = "black" if self.human_color == "white" else "white"
        self.turn: HiveActor = "human" if self.human_color == "white" else "bot"

        # Axial coord (q, r) -> stack of piece dicts (bottom..top)
        self._stacks: dict[HexCoord, list[dict[str, str]]] = {}
        self.human_reserve: dict[str, int] = dict(INITIAL_RESERVE)
        self.bot_reserve: dict[str, int] = dict(INITIAL_RESERVE)
        self.human_turn_count: int = 0
        self.bot_turn_count: int = 0
        self._piece_serial: dict[tuple[str, str], int] = {}
        self._queen_pos: dict[HiveActor, HexCoord | None] = {
            "human": None,
            "bot": None,
        }

        self.finished: bool = False
        self.winner: HiveWinner = ""
        self.draw: bool = False
        self.move_count: int = 0
        self.seq: int = 0
        self.last_action: dict[str, Any] | None = None
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._state_counts: dict[tuple[Any, ...], int] = {}
        self._consecutive_passes: int = 0

        side_cn = "白方（先手）" if self.human_color == "white" else "黑方（后手）"
        self.summary: str = f"星穹昆虫棋开局：你执{side_cn}，第 4 回合前必须放置蜂后。"
        self._add_event(self.summary)

    def summary_text(self) -> str:
        return self.summary

    def _add_event(self, text: str) -> None:
        self.seq += 1
        self.events.append({"seq": self.seq, "text": text})
        if len(self.events) > 48:
            del self.events[:-48]

    def _reserve_for(self, actor: HiveActor) -> dict[str, int]:
        return self.human_reserve if actor == "human" else self.bot_reserve

    def _turn_count_for(self, actor: HiveActor) -> int:
        return self.human_turn_count if actor == "human" else self.bot_turn_count

    def _must_place_queen_for(self, actor: HiveActor) -> bool:
        return self._turn_count_for(actor) >= 3 and self._reserve_for(actor)["queen"] > 0

    def _queen_surrounded_counts(self) -> dict[str, int]:
        counts = {"human": 0, "bot": 0}
        for actor in ("human", "bot"):
            qpos = self._queen_pos[actor]
            if qpos is None:
                continue
            counts[actor] = sum(1 for nb in _hex_neighbors(qpos) if nb in self._stacks)
        return counts

    def _is_connected_without(self, removed: HexCoord) -> bool:
        total = len(self._stacks)
        if total <= 2:
            return True
        if len(self._stacks[removed]) > 1:
            return True

        start: HexCoord | None = None
        for pos in self._stacks:
            if pos != removed:
                start = pos
                break
        if start is None:
            return True

        visited: set[HexCoord] = {start}
        queue: list[HexCoord] = [start]
        while queue:
            cur = queue.pop()
            for nb in _hex_neighbors(cur):
                if nb != removed and nb in self._stacks and nb not in visited:
                    visited.add(nb)
                    queue.append(nb)
        return len(visited) == total - 1

    def _legal_placement_coords(self, actor: HiveActor) -> list[HexCoord]:
        if not self._stacks:
            return [(0, 0)]

        if self._turn_count_for(actor) == 0:
            # Second move of the game: place adjacent to opponent's first piece
            coords: set[HexCoord] = set()
            for pos in self._stacks:
                for nb in _hex_neighbors(pos):
                    if nb not in self._stacks:
                        coords.add(nb)
            return sorted(coords, key=lambda p: (p[1], p[0]))

        opp = _opp_actor(actor)
        candidates: set[HexCoord] = set()
        for pos, stack in self._stacks.items():
            if stack[-1]["owner"] == actor:
                for nb in _hex_neighbors(pos):
                    if nb not in self._stacks:
                        candidates.add(nb)

        legal: list[HexCoord] = []
        for cand in candidates:
            touches_opp = False
            for nb in _hex_neighbors(cand):
                nb_stack = self._stacks.get(nb)
                if nb_stack is not None and nb_stack[-1]["owner"] == opp:
                    touches_opp = True
                    break
            if not touches_opp:
                legal.append(cand)
        legal.sort(key=lambda p: (p[1], p[0]))
        return legal

    def _legal_placements_for(self, actor: HiveActor) -> tuple[list[str], list[HexCoord]]:
        reserve = self._reserve_for(actor)
        if self._must_place_queen_for(actor):
            piece_types = ["queen"]
        else:
            piece_types = [pt for pt in PIECE_ORDER if reserve[pt] > 0]
        if not piece_types:
            return [], []
        coords = self._legal_placement_coords(actor)
        if not coords:
            return [], []
        return piece_types, coords

    def _ground_slide_steps(
        self, cur: HexCoord, occupied: set[HexCoord]
    ) -> list[HexCoord]:
        cq, cr = cur
        out: list[HexCoord] = []
        for idx in range(6):
            dq, dr = HEX_DIRS[idx]
            nxt = (cq + dq, cr + dr)
            if nxt in occupied:
                continue
            lq, lr = HEX_DIRS[(idx - 1) % 6]
            rq, rr = HEX_DIRS[(idx + 1) % 6]
            left_occ = (cq + lq, cr + lr) in occupied
            right_occ = (cq + rq, cr + rr) in occupied
            # Exact XOR: one neighbor keeps contact with hive, the other leaves gate open
            if left_occ != right_occ:
                out.append(nxt)
        return out

    def _legal_moves_from(self, pos: HexCoord, actor: HiveActor) -> list[HexCoord]:
        stack = self._stacks.get(pos)
        if not stack or stack[-1]["owner"] != actor:
            return []
        # Cannot move any piece on board before placing own Queen
        if self._reserve_for(actor)["queen"] > 0:
            return []
        if not self._is_connected_without(pos):
            return []

        ptype = stack[-1]["type"]
        occupied_wo: set[HexCoord] = set(self._stacks.keys())
        if len(stack) == 1:
            occupied_wo.discard(pos)

        dests: set[HexCoord] = set()

        if ptype == "queen":
            for nxt in self._ground_slide_steps(pos, occupied_wo):
                dests.add(nxt)

        elif ptype == "ant":
            visited: set[HexCoord] = {pos}
            queue: list[HexCoord] = [pos]
            while queue:
                cur = queue.pop()
                for nxt in self._ground_slide_steps(cur, occupied_wo):
                    if nxt not in visited:
                        visited.add(nxt)
                        dests.add(nxt)
                        queue.append(nxt)

        elif ptype == "spider":
            # Exactly 3 non-revisiting ground slide steps
            def dfs(cur: HexCoord, step: int, path: set[HexCoord]) -> None:
                if step == 3:
                    dests.add(cur)
                    return
                for nxt in self._ground_slide_steps(cur, occupied_wo):
                    if nxt not in path:
                        path.add(nxt)
                        dfs(nxt, step + 1, path)
                        path.remove(nxt)

            dfs(pos, 0, {pos})

        elif ptype == "grasshopper":
            cq, cr = pos
            for dq, dr in HEX_DIRS:
                nq, nr = cq + dq, cr + dr
                if (nq, nr) not in self._stacks:
                    continue
                while (nq, nr) in self._stacks:
                    nq += dq
                    nr += dr
                dests.add((nq, nr))

        elif ptype == "beetle":
            cq, cr = pos
            h_cur = len(stack) - 1
            for idx in range(6):
                dq, dr = HEX_DIRS[idx]
                nxt = (cq + dq, cr + dr)
                h_nxt = len(self._stacks.get(nxt, ()))
                lq, lr = HEX_DIRS[(idx - 1) % 6]
                rq, rr = HEX_DIRS[(idx + 1) % 6]
                h_left = len(self._stacks.get((cq + lq, cr + lr), ()))
                h_right = len(self._stacks.get((cq + rq, cr + rr), ()))
                # Height-aware Freedom-to-Move gate rule
                if min(h_left, h_right) > max(h_cur, h_nxt):
                    continue
                # Ground-to-ground beetle step must stay touching the hive
                if h_cur == 0 and h_nxt == 0 and h_left == 0 and h_right == 0:
                    continue
                dests.add(nxt)

        return sorted(dests, key=lambda p: (p[1], p[0]))

    def _all_legal_moves_map(self, actor: HiveActor) -> dict[HexCoord, list[HexCoord]]:
        if self._must_place_queen_for(actor) or self._reserve_for(actor)["queen"] > 0:
            return {}
        out: dict[HexCoord, list[HexCoord]] = {}
        for pos, stack in self._stacks.items():
            if stack[-1]["owner"] == actor:
                dests = self._legal_moves_from(pos, actor)
                if dests:
                    out[pos] = dests
        return out

    def _state_signature(self, turn_override: HiveActor | None = None) -> tuple[Any, ...]:
        cells_sig = tuple(
            (pos, tuple((p["owner"], p["type"]) for p in self._stacks[pos]))
            for pos in sorted(self._stacks.keys())
        )
        return (turn_override or self.turn, cells_sig)

    def _finalize_turn(
        self, actor: HiveActor, action_dict: dict[str, Any], event_text: str, fx_type: str
    ) -> dict[str, Any]:
        if actor == "human":
            self.human_turn_count += 1
        else:
            self.bot_turn_count += 1
        self.move_count += 1
        self.last_action = dict(action_dict)

        surrounded = self._queen_surrounded_counts()
        h_surr = surrounded["human"]
        b_surr = surrounded["bot"]

        if h_surr >= 6 and b_surr >= 6:
            self.finished = True
            self.winner = "draw"
            self.draw = True
            self.summary = f"{event_text} 双方蜂后同时被完全包围，平局！"
            fx_type = "draw"
        elif b_surr >= 6:
            self.finished = True
            self.winner = "human"
            self.draw = False
            self.summary = f"{event_text} 对手蜂后被六面合围，你获胜！"
            fx_type = "victory"
        elif h_surr >= 6:
            self.finished = True
            self.winner = "bot"
            self.draw = False
            self.summary = f"{event_text} 你的蜂后被六面合围，星穹对手获胜！"
            fx_type = "defeat"
        else:
            self.turn = _opp_actor(actor)
            sig = self._state_signature()
            rep = self._state_counts.get(sig, 0) + 1
            self._state_counts[sig] = rep
            if self._consecutive_passes >= 2:
                self.finished = True
                self.winner = "draw"
                self.draw = True
                self.summary = "双方均无子可走，昆虫棋和局。"
                fx_type = "draw"
            elif rep >= 3:
                self.finished = True
                self.winner = "draw"
                self.draw = True
                self.summary = f"{event_text} 三次重复局面和棋。"
                fx_type = "draw"
            elif self.move_count >= MAX_PLIES_DRAW:
                self.finished = True
                self.winner = "draw"
                self.draw = True
                self.summary = f"{event_text} 达到最大回合数，双方和棋。"
                fx_type = "draw"
            else:
                next_cn = "轮到你行动" if self.turn == "human" else "轮到对手行动"
                self.summary = f"{event_text} {next_cn}。"

        self.last_fx = {
            "type": fx_type,
            "actor": actor,
            "action": dict(action_dict),
            "queen_surrounded": surrounded,
        }
        self._add_event(self.summary)
        return {
            "ok": True,
            "actor": actor,
            "action": dict(action_dict),
            "queen_surrounded": surrounded,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def _commit_place(
        self, actor: HiveActor, piece_type: str, pos: HexCoord
    ) -> dict[str, Any]:
        reserve = self._reserve_for(actor)
        reserve[piece_type] -= 1
        key = (actor, piece_type)
        idx = self._piece_serial.get(key, 0) + 1
        self._piece_serial[key] = idx
        color_prefix = "w" if (self.human_color if actor == "human" else self.bot_color) == "white" else "b"
        piece_id = f"{color_prefix}_{piece_type}_{idx}"
        piece = {"owner": actor, "type": piece_type, "id": piece_id}
        self._stacks[pos] = [piece]
        if piece_type == "queen":
            self._queen_pos[actor] = pos
        self._consecutive_passes = 0

        actor_cn = "你" if actor == "human" else "星穹对手"
        event_text = f"{actor_cn}在 ({pos[0]}, {pos[1]}) 放置了{PIECE_CN[piece_type]}。"
        action_dict = {
            "action": "place",
            "actor": actor,
            "piece_type": piece_type,
            "q": pos[0],
            "r": pos[1],
            "piece_id": piece_id,
        }
        return self._finalize_turn(actor, action_dict, event_text, "place")

    def _commit_move(
        self, actor: HiveActor, src: HexCoord, dst: HexCoord
    ) -> dict[str, Any]:
        piece = self._stacks[src].pop()
        if not self._stacks[src]:
            del self._stacks[src]
        stacked_on = dst in self._stacks
        self._stacks.setdefault(dst, []).append(piece)
        if piece["type"] == "queen":
            self._queen_pos[actor] = dst
        self._consecutive_passes = 0

        actor_cn = "你" if actor == "human" else "星穹对手"
        verb = "爬上了" if stacked_on else "移动至"
        event_text = (
            f"{actor_cn}将{PIECE_CN[piece['type']]}"
            f"从 ({src[0]}, {src[1]}) {verb} ({dst[0]}, {dst[1]})。"
        )
        action_dict = {
            "action": "move",
            "actor": actor,
            "piece_type": piece["type"],
            "from_q": src[0],
            "from_r": src[1],
            "to_q": dst[0],
            "to_r": dst[1],
            "stacked": stacked_on,
        }
        fx_type = "stack" if stacked_on else "move"
        return self._finalize_turn(actor, action_dict, event_text, fx_type)

    def _commit_pass(self, actor: HiveActor) -> dict[str, Any]:
        self._consecutive_passes += 1
        actor_cn = "你" if actor == "human" else "星穹对手"
        event_text = f"{actor_cn}无合法走法，被迫跳过本回合。"
        action_dict = {"action": "pass", "actor": actor}
        return self._finalize_turn(actor, action_dict, event_text, "pass")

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

        if self.turn != "human":
            raise ValueError("现在还没有轮到你行动")

        legal_ptypes, legal_coords = self._legal_placements_for("human")
        legal_moves = self._all_legal_moves_map("human")

        if action == "pass":
            if (legal_ptypes and legal_coords) or legal_moves:
                raise ValueError("当前仍有合法走法，不能跳过回合")
            return self._commit_pass("human")

        if action == "place":
            ptype = str(payload.get("piece_type", "")).strip().lower()
            q = payload.get("q")
            r = payload.get("r")
            if ptype not in PIECE_SET:
                raise ValueError(f"未知昆虫棋子类型：{ptype}")
            if not (_is_strict_int(q) and _is_strict_int(r)):
                raise ValueError("六角坐标 (q, r) 必须是整数")
            assert isinstance(q, int) and isinstance(r, int)
            if ptype not in legal_ptypes:
                if self._must_place_queen_for("human"):
                    raise ValueError("第 4 回合前必须放置蜂后（Queen）")
                raise ValueError("该昆虫棋子已用完或当前不可放置")
            pos = (q, r)
            if pos not in legal_coords:
                raise ValueError("该位置不符合昆虫棋放置规则")
            return self._commit_place("human", ptype, pos)

        if action == "move":
            fq = payload.get("from_q")
            fr = payload.get("from_r")
            tq = payload.get("to_q")
            tr = payload.get("to_r")
            if not all(_is_strict_int(v) for v in (fq, fr, tq, tr)):
                raise ValueError("移动坐标必须是整数")
            assert isinstance(fq, int) and isinstance(fr, int)
            assert isinstance(tq, int) and isinstance(tr, int)
            if self._reserve_for("human")["queen"] > 0:
                raise ValueError("放置蜂后之前不能移动棋盘上的棋子")
            src = (fq, fr)
            dst = (tq, tr)
            if dst not in legal_moves.get(src, ()):
                raise ValueError("不合法的昆虫棋移动（请检查单蜂巢连通性与滑动通道规则）")
            return self._commit_move("human", src, dst)

        raise ValueError(f"不支持的昆虫棋操作：{action}")

    def _apply_temp_action(
        self, actor: HiveActor, act: tuple[Any, ...]
    ) -> tuple[Any, ...]:
        kind = act[0]
        if kind == "place":
            _, ptype, pos = act
            self._reserve_for(actor)[ptype] -= 1
            piece = {"owner": actor, "type": ptype, "id": "__sim__"}
            self._stacks[pos] = [piece]
            prev_q = self._queen_pos[actor]
            if ptype == "queen":
                self._queen_pos[actor] = pos
            return ("place", actor, ptype, pos, prev_q)
        _, src, dst = act
        piece = self._stacks[src].pop()
        if not self._stacks[src]:
            del self._stacks[src]
        self._stacks.setdefault(dst, []).append(piece)
        prev_q = self._queen_pos[actor]
        if piece["type"] == "queen":
            self._queen_pos[actor] = dst
        return ("move", actor, src, dst, prev_q)

    def _undo_temp_action(self, undo: tuple[Any, ...]) -> None:
        if undo[0] == "place":
            _, actor, ptype, pos, prev_q = undo
            del self._stacks[pos]
            self._reserve_for(actor)[ptype] += 1
            self._queen_pos[actor] = prev_q
            return
        _, actor, src, dst, prev_q = undo
        piece = self._stacks[dst].pop()
        if not self._stacks[dst]:
            del self._stacks[dst]
        self._stacks.setdefault(src, []).append(piece)
        self._queen_pos[actor] = prev_q

    def _evaluate_board_for_bot(self) -> float:
        surr = self._queen_surrounded_counts()
        h_surr = surr["human"]
        b_surr = surr["bot"]

        if h_surr >= 6 and b_surr >= 6:
            return 0.0
        if h_surr >= 6:
            return 1_000_000.0
        if b_surr >= 6:
            return -1_000_000.0

        score = 0.0
        score += float(h_surr * h_surr) * 72.0
        score -= float(b_surr * b_surr) * 84.0

        hq = self._queen_pos["human"]
        bq = self._queen_pos["bot"]

        # Huge tactical value for Beetle sitting directly on top of a Queen
        if hq is not None and hq in self._stacks:
            top = self._stacks[hq][-1]
            if len(self._stacks[hq]) > 1 and top["owner"] == "bot":
                score += 420.0
        if bq is not None and bq in self._stacks:
            top = self._stacks[bq][-1]
            if len(self._stacks[bq]) > 1 and top["owner"] == "human":
                score -= 460.0

        # Evaluate deployed pieces, mobility (non-pinned), and proximity to enemy Queen
        for pos, stack in self._stacks.items():
            top = stack[-1]
            owner = top["owner"]
            ptype = top["type"]
            val = PIECE_ATTACK_VALUE.get(ptype, 20.0)
            pinned = len(stack) == 1 and not self._is_connected_without(pos)
            mob_factor = 0.25 if pinned else 1.0

            if owner == "bot":
                score += val * mob_factor
                if hq is not None:
                    d = _hex_dist(pos, hq)
                    if d == 1:
                        score += 58.0
                    elif d == 2:
                        score += 20.0
                    else:
                        score += max(0.0, 12.0 - d * 2.5)
                if len(stack) > 1:
                    score += 36.0
            else:
                score -= val * mob_factor
                if bq is not None:
                    d = _hex_dist(pos, bq)
                    if d == 1:
                        score -= 64.0
                    elif d == 2:
                        score -= 22.0
                if len(stack) > 1:
                    score -= 40.0

        # Encourage placing Queen smoothly by turn 2-3
        if self._queen_pos["bot"] is not None:
            score += 35.0
        elif self.bot_turn_count >= 1:
            score -= 18.0

        return score

    def _enumerate_actions(self, actor: HiveActor) -> list[tuple[Any, ...]]:
        actions: list[tuple[Any, ...]] = []
        ptypes, coords = self._legal_placements_for(actor)
        for pt in ptypes:
            for pos in coords:
                actions.append(("place", pt, pos))
        moves_map = self._all_legal_moves_map(actor)
        for src, dests in moves_map.items():
            for dst in dests:
                actions.append(("move", src, dst))
        return actions

    def _prune_actions(
        self, actor: HiveActor, actions: list[tuple[Any, ...]], limit: int
    ) -> list[tuple[Any, ...]]:
        if len(actions) <= limit:
            return actions
        enemy_q = self._queen_pos[_opp_actor(actor)]
        own_q = self._queen_pos[actor]

        def priority(act: tuple[Any, ...]) -> float:
            p = 0.0
            if act[0] == "place":
                _, pt, pos = act
                if pt == "queen":
                    p += 120.0
                elif pt in {"ant", "beetle"}:
                    p += 60.0
                else:
                    p += 35.0
                dst = pos
            else:
                _, src, dst = act
                if dst in self._stacks:
                    p += 95.0  # Beetle climbing
                if enemy_q is not None and _hex_dist(src, enemy_q) == 1:
                    p -= 80.0  # don't casually walk away from enemy Queen
                p += 25.0
            if enemy_q is not None:
                d = _hex_dist(dst, enemy_q)
                if d == 0:
                    p += 200.0
                elif d == 1:
                    p += 160.0
                elif d == 2:
                    p += 50.0
            if own_q is not None and _hex_dist(dst, own_q) == 1:
                p -= 35.0  # avoid self-surrounding own Queen!
            return p

        actions.sort(key=priority, reverse=True)
        return actions[:limit]

    def step_bot(self, difficulty: Difficulty | None = None) -> dict[str, Any] | None:
        if self.finished or self.turn != "bot":
            return None
        level = difficulty if difficulty is not None else self.difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        actions = self._enumerate_actions("bot")
        if not actions:
            return self._commit_pass("bot")

        deadline = time.monotonic() + (
            0.015 if level == "easy" else 0.035 if level == "normal" else 0.052
        )
        candidates = self._prune_actions("bot", actions, limit=48 if level != "easy" else 28)

        scored: list[tuple[float, tuple[Any, ...]]] = []
        for idx, act in enumerate(candidates):
            if idx >= 8 and time.monotonic() >= deadline:
                break
            undo = self._apply_temp_action("bot", act)
            val = self._evaluate_board_for_bot()
            # Mild penalty for repeating a previously seen board state
            sig = self._state_signature("human")
            if self._state_counts.get(sig, 0) >= 1:
                val -= 45.0
            self._undo_temp_action(undo)
            scored.append((val, act))

        scored.sort(key=lambda item: item[0], reverse=True)

        if scored[0][0] >= 900_000.0:
            chosen = scored[0][1]
        elif level == "easy":
            pool = scored[: min(5, len(scored))]
            weights = [len(pool) - i for i in range(len(pool))]
            chosen = self._rng.choices([a for _s, a in pool], weights=weights, k=1)[0]
        elif level == "normal":
            top_val = scored[0][0]
            near = [a for v, a in scored[:4] if v >= top_val - 24.0]
            chosen = self._rng.choice(near) if near else scored[0][1]
        else:
            # Hard: 2-ply opponent threat check over top 8 candidate moves under time cap
            best_act = scored[0][1]
            best_val = -1e12
            for idx, (base_val, act) in enumerate(scored[:8]):
                if idx >= 2 and time.monotonic() >= deadline:
                    break
                undo_b = self._apply_temp_action("bot", act)
                h_actions = self._prune_actions(
                    "human", self._enumerate_actions("human"), limit=18
                )
                worst_for_bot = base_val
                if h_actions:
                    worst_for_bot = 1e12
                    for h_idx, h_act in enumerate(h_actions):
                        if (h_idx & 3) == 0 and time.monotonic() >= deadline:
                            break
                        undo_h = self._apply_temp_action("human", h_act)
                        reply_val = self._evaluate_board_for_bot()
                        self._undo_temp_action(undo_h)
                        if reply_val < worst_for_bot:
                            worst_for_bot = reply_val
                            if worst_for_bot <= best_val:
                                break
                    if worst_for_bot > 1e11:
                        worst_for_bot = base_val
                self._undo_temp_action(undo_b)
                if worst_for_bot > best_val:
                    best_val = worst_for_bot
                    best_act = act
            chosen = best_act

        if chosen[0] == "place":
            return self._commit_place("bot", chosen[1], chosen[2])
        return self._commit_move("bot", chosen[1], chosen[2])

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        del viewer_number, viewer_is_player
        cells = [
            {
                "q": pos[0],
                "r": pos[1],
                "stack": [dict(p) for p in self._stacks[pos]],
            }
            for pos in sorted(self._stacks.keys(), key=lambda p: (p[1], p[0]))
        ]

        if not self.finished and self.turn == "human":
            ptypes, coords = self._legal_placements_for("human")
            legal_placements: dict[str, Any] = {
                "piece_types": ptypes,
                "coords": [[p[0], p[1]] for p in coords],
            }
            moves_map = self._all_legal_moves_map("human")
            legal_moves: dict[str, list[list[int]]] = {
                f"{src[0]},{src[1]}": [[dst[0], dst[1]] for dst in dests]
                for src, dests in moves_map.items()
            }
            must_queen = self._must_place_queen_for("human")
        else:
            legal_placements = {"piece_types": [], "coords": []}
            legal_moves = {}
            must_queen = False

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
            "human_color": self.human_color,
            "bot_color": self.bot_color,
            "cells": cells,
            "human_reserve": dict(self.human_reserve),
            "bot_reserve": dict(self.bot_reserve),
            "human_turn_count": self.human_turn_count,
            "bot_turn_count": self.bot_turn_count,
            "must_place_queen": must_queen,
            "legal_placements": legal_placements,
            "legal_moves": legal_moves,
            "queen_surrounded": self._queen_surrounded_counts(),
            "last_action": dict(self.last_action) if self.last_action else None,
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
