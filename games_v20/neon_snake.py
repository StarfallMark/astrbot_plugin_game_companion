from __future__ import annotations

import random
import secrets
from collections import deque
from collections.abc import Mapping
from typing import Any, Literal

from .base import clamp_int, is_strict_int, normalize_difficulty

ActorId = Literal["human", "bot"]
WinnerId = Literal["human", "bot", "draw"] | None
Difficulty = Literal["easy", "normal", "hard"]
Direction = Literal["U", "D", "L", "R"]

VALID_MODES: frozenset[str] = frozenset({"duel", "solo"})
VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})

GRID_WIDTH = 20
GRID_HEIGHT = 16
INITIAL_LENGTH = 4
TARGET_ROUND_WINS = 3
MAX_ROUNDS = 15
MAX_ROUND_TICKS = 400
MAX_BATCH_STEPS = 64

STARFRUIT_SCORE = 10
GOLDEN_STARFRUIT_SCORE = 25
GOLDEN_BOOST_TICKS = 8
GOLDEN_TURBO_BONUS = 5
MAX_ACTIVE_FRUITS = 2

DIR_VECTORS: dict[Direction, tuple[int, int]] = {
    "U": (0, -1),
    "D": (0, 1),
    "L": (-1, 0),
    "R": (1, 0),
}
OPPOSITE_DIR: dict[Direction, Direction] = {
    "U": "D",
    "D": "U",
    "L": "R",
    "R": "L",
}
DIR_ALIASES: dict[str, Direction] = {
    "U": "U",
    "UP": "U",
    "N": "U",
    "D": "D",
    "DOWN": "D",
    "S": "D",
    "L": "L",
    "LEFT": "L",
    "W": "L",
    "R": "R",
    "RIGHT": "R",
    "E": "R",
}


def _parse_direction(value: object, current: Direction) -> Direction:
    if value is None or value == "":
        return current
    key = str(value).strip().upper()
    if key not in DIR_ALIASES:
        raise ValueError(f"无效方向：{value}，必须为 U、D、L 或 R")
    parsed = DIR_ALIASES[key]
    if parsed == OPPOSITE_DIR[current]:
        return current
    return parsed


def _in_bounds(pos: tuple[int, int]) -> bool:
    return 0 <= pos[0] < GRID_WIDTH and 0 <= pos[1] < GRID_HEIGHT


def _flood_fill_and_voronoi(
    bot_pos: tuple[int, int],
    human_pos: tuple[int, int] | None,
    blocked: set[tuple[int, int]],
    fruit_positions: dict[tuple[int, int], str],
    *,
    max_nodes: int = 180,
) -> tuple[int, int, float]:
    """Return (bot_reachable, voronoi_delta, fruit_bonus) via bounded BFS."""
    if not _in_bounds(bot_pos) or bot_pos in blocked:
        return 0, -999, 0.0

    # BFS from bot candidate head
    bot_dist: dict[tuple[int, int], int] = {bot_pos: 0}
    queue: deque[tuple[int, int]] = deque([bot_pos])
    while queue and len(bot_dist) < max_nodes:
        cx, cy = queue.popleft()
        cd = bot_dist[(cx, cy)]
        for dx, dy in DIR_VECTORS.values():
            nxt = (cx + dx, cy + dy)
            if _in_bounds(nxt) and nxt not in blocked and nxt not in bot_dist:
                bot_dist[nxt] = cd + 1
                queue.append(nxt)

    reachable = len(bot_dist)

    # BFS from human head (for Voronoi territory comparison)
    human_dist: dict[tuple[int, int], int] = {}
    if human_pos is not None and _in_bounds(human_pos):
        h_queue: deque[tuple[int, int]] = deque([human_pos])
        human_dist[human_pos] = 0
        while h_queue and len(human_dist) < max_nodes:
            cx, cy = h_queue.popleft()
            cd = human_dist[(cx, cy)]
            for dx, dy in DIR_VECTORS.values():
                nxt = (cx + dx, cy + dy)
                if _in_bounds(nxt) and nxt not in blocked and nxt not in human_dist:
                    human_dist[nxt] = cd + 1
                    h_queue.append(nxt)

    bot_territory = 0
    human_territory = 0
    all_cells = set(bot_dist.keys()) | set(human_dist.keys())
    for cell in all_cells:
        bd = bot_dist.get(cell, 9999)
        hd = human_dist.get(cell, 9999)
        if bd < hd:
            bot_territory += 1
        elif hd < bd:
            human_territory += 1

    voronoi_delta = bot_territory - human_territory

    fruit_bonus = 0.0
    for fpos, fkind in fruit_positions.items():
        if fpos in bot_dist:
            dist = bot_dist[fpos]
            base_val = 42.0 if fkind == "golden_starfruit" else 22.0
            hd = human_dist.get(fpos, 9999)
            race_mult = 1.35 if dist < hd else (0.7 if dist > hd else 1.0)
            fruit_bonus = max(fruit_bonus, (base_val * race_mult) / (dist + 1.0))

    return reachable, voronoi_delta, fruit_bonus


class NeonSnakeGame:
    """光轮贪吃蛇：Tron 光轮竞技 + 贪吃蛇五局三胜（20×16 网格）。"""

    GAME_TYPE: str = "neon_snake"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "光轮贪吃蛇"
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
        norm_mode = str(mode or "duel").strip().lower()
        if norm_mode not in VALID_MODES:
            raise ValueError("模式必须是 duel 或 solo")
        self.mode: str = norm_mode
        self.seed: int = (
            int(seed) if is_strict_int(seed) else secrets.randbelow(2_147_483_647)
        )
        self._rng = random.Random(self.seed)
        self._ai_rng = random.Random(self.seed ^ 0x2F41B8C3)

        self.game_type: str = self.GAME_TYPE
        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: WinnerId = None
        self.winner_ids: list[str] = []
        self.turn: ActorId = "human"
        self.move_count: int = 0
        self.seq: int = 0

        self.round_number: int = 0
        self.target_round_wins: int = TARGET_ROUND_WINS
        self.round_wins: dict[ActorId, int] = {"human": 0, "bot": 0}
        self.round_draws: int = 0
        self.total_scores: dict[ActorId, int] = {"human": 0, "bot": 0}
        self.round_history: list[dict[str, Any]] = []
        self.last_round_result: dict[str, Any] | None = None

        self.round_ticks: int = 0
        self.fruits: list[dict[str, Any]] = []
        self._fruit_spawn_counter: int = 0
        self.snakes: dict[ActorId, dict[str, Any]] = {}

        self.events: list[dict[str, Any]] = []
        self.status_text: str = ""
        self._start_round(initial=True)

    def _push_event(self, text: str, *, kind: str = "info", actor: str | None = None) -> None:
        self.seq += 1
        entry: dict[str, Any] = {"seq": self.seq, "kind": kind, "text": text}
        if actor is not None:
            entry["actor"] = actor
        self.events.append(entry)
        if len(self.events) > 60:
            self.events = self.events[-60:]

    def _start_round(self, *, initial: bool = False) -> None:
        self.round_number += 1
        self.round_ticks = 0
        self.phase = "playing"
        self.turn = "human"

        # Opposite sides, initial length 4, staggered by 1 row vertically for open clash
        human_body = [(4, 8), (3, 8), (2, 8), (1, 8)]
        bot_body = [(15, 7), (16, 7), (17, 7), (18, 7)]

        self.snakes = {
            "human": {
                "body": human_body,
                "dir": "R",
                "alive": True,
                "pending_growth": 0,
                "round_score": 0,
                "boost_ticks": 0,
                "fruits_eaten": 0,
                "golden_eaten": 0,
                "death_reason": None,
            },
            "bot": {
                "body": bot_body if self.mode == "duel" else [],
                "dir": "L",
                "alive": self.mode == "duel",
                "pending_growth": 0,
                "round_score": 0,
                "boost_ticks": 0,
                "fruits_eaten": 0,
                "golden_eaten": 0,
                "death_reason": None,
            },
        }
        self.fruits = []
        self._spawn_missing_fruits(ensure_normal=True)

        if initial:
            self.status_text = (
                f"光轮贪吃蛇第 {self.round_number} 回合开始！"
                f"五局三胜（先赢 {self.target_round_wins} 局），收集星果并封锁对手路线！"
            )
            self._push_event(self.status_text, kind="start")
        else:
            self.status_text = (
                f"第 {self.round_number} 回合开启！当前比分 "
                f"你 {self.round_wins['human']} : {self.round_wins['bot']} 对手。"
            )
            self._push_event(self.status_text, kind="round_start")

    def _occupied_cells(self) -> set[tuple[int, int]]:
        occ: set[tuple[int, int]] = set()
        for snake in self.snakes.values():
            if snake["alive"]:
                for seg in snake["body"]:
                    occ.add(seg)
        for fruit in self.fruits:
            occ.add((int(fruit["x"]), int(fruit["y"])))
        return occ

    def _spawn_missing_fruits(self, *, ensure_normal: bool = False) -> None:
        occupied = self._occupied_cells()
        open_cells = [
            (x, y)
            for x in range(GRID_WIDTH)
            for y in range(GRID_HEIGHT)
            if (x, y) not in occupied
        ]
        while len(self.fruits) < MAX_ACTIVE_FRUITS and open_cells:
            idx = self._rng.randrange(len(open_cells))
            fx, fy = open_cells.pop(idx)
            self._fruit_spawn_counter += 1
            has_normal = any(f["kind"] == "starfruit" for f in self.fruits)
            has_golden = any(f["kind"] == "golden_starfruit" for f in self.fruits)
            if ensure_normal and not has_normal:
                kind = "starfruit"
            elif not has_golden and (
                self._fruit_spawn_counter % 4 == 0 or self._rng.random() < 0.22
            ):
                kind = "golden_starfruit"
            else:
                kind = "starfruit"
            self.fruits.append(
                {
                    "x": fx,
                    "y": fy,
                    "kind": kind,
                    "score": GOLDEN_STARFRUIT_SCORE if kind == "golden_starfruit" else STARFRUIT_SCORE,
                }
            )

    def is_bot_turn(self) -> bool:
        return False

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        del difficulty
        if not self.is_bot_turn():
            return None
        return None

    def choose_bot_direction(self, difficulty: str | None = None) -> Direction:
        """Select Bot's next direction using flood-fill survival + Voronoi territory + fruit chase."""
        level = self.difficulty if difficulty is None else normalize_difficulty(difficulty)
        bot = self.snakes["bot"]
        human = self.snakes["human"]
        cur_dir: Direction = bot["dir"]
        if not bot["alive"] or not bot["body"]:
            return cur_dir

        bx, by = bot["body"][0]
        h_head = human["body"][0] if (human["alive"] and human["body"]) else None

        # Conservative solid set: all segments except tails that will vacate
        bot_tail_vacates = bot["pending_growth"] == 0
        hum_tail_vacates = human["alive"] and human["pending_growth"] == 0

        blocked: set[tuple[int, int]] = set(
            bot["body"][:-1] if bot_tail_vacates else bot["body"]
        )
        if human["alive"] and human["body"]:
            blocked.update(human["body"][:-1] if hum_tail_vacates else human["body"])

        # Potential next cells for human head (to avoid reckless head-on collisions)
        human_danger: set[tuple[int, int]] = set()
        if h_head is not None:
            hx, hy = h_head
            h_cur: Direction = human["dir"]
            for d, (dx, dy) in DIR_VECTORS.items():
                if d == OPPOSITE_DIR[h_cur]:
                    continue
                human_danger.add((hx + dx, hy + dy))

        fruit_map = {(int(f["x"]), int(f["y"])): str(f["kind"]) for f in self.fruits}
        bot_len = len(bot["body"])
        candidates: list[tuple[float, Direction]] = []

        for d, (dx, dy) in DIR_VECTORS.items():
            if d == OPPOSITE_DIR[cur_dir]:
                continue
            nxt = (bx + dx, by + dy)
            if not _in_bounds(nxt) or nxt in blocked:
                candidates.append((-100_000.0 + (1.0 if d == cur_dir else 0.0), d))
                continue

            # Add current head as solid for post-move flood fill
            sim_blocked = set(blocked)
            sim_blocked.add((bx, by))
            if nxt in fruit_map and bot["body"]:
                # Growing on fruit keeps the tail solid
                sim_blocked.add(bot["body"][-1])

            horizon = 180 if level == "hard" else (120 if level == "normal" else 48)
            reachable, voronoi_delta, fruit_bonus = _flood_fill_and_voronoi(
                nxt,
                h_head,
                sim_blocked,
                fruit_map,
                max_nodes=horizon,
            )

            score = 0.0
            # Survival space: strongly avoid trapping self in pocket smaller than own body
            if reachable < bot_len:
                score -= 4000.0 - reachable * 65.0
            else:
                score += min(reachable, 80) * 2.5

            # Voronoi territory control (Tron light-cycle cut-off instinct)
            voronoi_weight = 2.4 if level == "hard" else (1.3 if level == "normal" else 0.4)
            score += voronoi_delta * voronoi_weight

            # Fruit hunting
            fruit_weight = 2.6 if level == "hard" else (2.1 if level == "normal" else 1.5)
            score += fruit_bonus * fruit_weight
            if nxt in fruit_map:
                score += 65.0 if fruit_map[nxt] == "golden_starfruit" else 35.0

            # Avoid head-on tie crash unless no safer move
            if nxt in human_danger:
                score -= 320.0

            # Open exits from nxt (anti-corridor / anti-dead-end heuristic)
            exits = sum(
                1
                for edx, edy in DIR_VECTORS.values()
                if _in_bounds((nxt[0] + edx, nxt[1] + edy))
                and (nxt[0] + edx, nxt[1] + edy) not in sim_blocked
            )
            if exits == 0:
                score -= 2500.0
            elif exits == 1:
                score -= 45.0
            else:
                score += exits * 6.0

            # Center awareness (slight wall aversion)
            edge_dist = min(nxt[0], GRID_WIDTH - 1 - nxt[0], nxt[1], GRID_HEIGHT - 1 - nxt[1])
            score += min(edge_dist, 3) * 2.5

            if level == "normal":
                score += self._ai_rng.uniform(-8.0, 8.0)
            elif level == "easy":
                score += self._ai_rng.uniform(-32.0, 32.0)

            candidates.append((score, d))

        candidates.sort(key=lambda item: item[0], reverse=True)
        if level == "easy":
            safe = [d for s, d in candidates if s > -50_000.0]
            if len(safe) >= 2 and self._ai_rng.random() < 0.25:
                return safe[1]
        return candidates[0][1]

    def _finalize_match(self, winner: WinnerId, reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [winner] if winner in ("human", "bot") else []
        self.status_text = reason
        self._push_event(reason, kind="finish", actor=winner if winner in ("human", "bot") else None)

    def _conclude_round(
        self,
        round_winner: WinnerId,
        reason: str,
        *,
        human_death: str | None = None,
        bot_death: str | None = None,
    ) -> dict[str, Any]:
        human = self.snakes["human"]
        bot = self.snakes["bot"]

        if round_winner == "human":
            self.round_wins["human"] += 1
        elif round_winner == "bot":
            self.round_wins["bot"] += 1
        else:
            self.round_draws += 1

        self.total_scores["human"] += int(human["round_score"])
        self.total_scores["bot"] += int(bot["round_score"])

        summary = {
            "round": self.round_number,
            "winner": round_winner,
            "reason": reason,
            "ticks": self.round_ticks,
            "human_score": int(human["round_score"]),
            "bot_score": int(bot["round_score"]),
            "human_length": len(human["body"]),
            "bot_length": len(bot["body"]),
            "human_death": human_death,
            "bot_death": bot_death,
            "round_wins": dict(self.round_wins),
        }
        self.round_history.append(summary)
        self.last_round_result = summary
        self.phase = "round_over"

        if self.mode == "solo":
            solo_win = round_winner == "human" or human["round_score"] >= 100
            self._finalize_match("human" if solo_win else "bot", reason)
            return summary

        if self.round_wins["human"] >= self.target_round_wins:
            self._finalize_match(
                "human",
                f"{reason} 你以 {self.round_wins['human']}:{self.round_wins['bot']} 夺得光轮贪吃蛇总冠军！",
            )
        elif self.round_wins["bot"] >= self.target_round_wins:
            self._finalize_match(
                "bot",
                f"{reason} 星穹对手以 {self.round_wins['bot']}:{self.round_wins['human']} 赢得光轮贪吃蛇总决赛。",
            )
        elif self.round_number >= MAX_ROUNDS:
            if self.round_wins["human"] > self.round_wins["bot"]:
                w: WinnerId = "human"
            elif self.round_wins["bot"] > self.round_wins["human"]:
                w = "bot"
            elif self.total_scores["human"] > self.total_scores["bot"]:
                w = "human"
            elif self.total_scores["bot"] > self.total_scores["human"]:
                w = "bot"
            else:
                w = "draw"
            self._finalize_match(w, f"已达最大回合数（{MAX_ROUNDS} 局），按积分结算胜负！")
        else:
            self.status_text = (
                f"第 {self.round_number} 回合结束：{reason} "
                f"总比分 你 {self.round_wins['human']} : {self.round_wins['bot']} 对手。"
            )
            self._push_event(self.status_text, kind="round_end", actor=round_winner if round_winner in ("human", "bot") else None)

        return summary

    def _step_once(self, human_dir_raw: object) -> dict[str, Any]:
        # Validate direction BEFORE mutating round state when transitioning out of round_over
        base_dir: Direction = (
            "R" if self.phase == "round_over" else self.snakes["human"]["dir"]
        )
        h_dir = _parse_direction(human_dir_raw, base_dir)

        if self.phase == "round_over" and not self.finished:
            self._start_round()

        human = self.snakes["human"]
        bot = self.snakes["bot"]

        b_dir = self.choose_bot_direction() if (self.mode == "duel" and bot["alive"]) else bot["dir"]

        human["dir"] = h_dir
        bot["dir"] = b_dir
        self.round_ticks += 1
        self.move_count += 1

        hx, hy = human["body"][0]
        hdx, hdy = DIR_VECTORS[h_dir]
        h_next = (hx + hdx, hy + hdy)

        fruit_lookup: dict[tuple[int, int], int] = {
            (int(f["x"]), int(f["y"])): idx for idx, f in enumerate(self.fruits)
        }
        h_ate_idx = fruit_lookup.get(h_next)

        if self.mode == "duel" and bot["alive"]:
            bx, by = bot["body"][0]
            bdx, bdy = DIR_VECTORS[b_dir]
            b_next: tuple[int, int] | None = (bx + bdx, by + bdy)
            b_ate_idx = fruit_lookup.get(b_next)
        else:
            b_next = None
            b_ate_idx = None

        h_grows = human["pending_growth"] > 0 or h_ate_idx is not None
        b_grows = (bot["pending_growth"] > 0 or b_ate_idx is not None) if b_next is not None else False

        h_solid = set(human["body"]) if h_grows else set(human["body"][:-1])
        b_solid = (
            (set(bot["body"]) if b_grows else set(bot["body"][:-1]))
            if (self.mode == "duel" and bot["alive"])
            else set()
        )

        head_on = b_next is not None and h_next == b_next
        head_swap = (
            b_next is not None
            and h_next == bot["body"][0]
            and b_next == human["body"][0]
        )

        h_death: str | None = None
        b_death: str | None = None

        if not _in_bounds(h_next):
            h_death = "wall"
        elif head_on or head_swap:
            h_death = "head_on"
        elif h_next in h_solid:
            h_death = "self"
        elif h_next in b_solid:
            h_death = "opponent_body"

        if b_next is not None:
            if not _in_bounds(b_next):
                b_death = "wall"
            elif head_on or head_swap:
                b_death = "head_on"
            elif b_next in b_solid:
                b_death = "self"
            elif b_next in h_solid:
                b_death = "opponent_body"

        if h_death is not None or b_death is not None:
            if h_death is not None:
                human["alive"] = False
                human["death_reason"] = h_death
            if b_death is not None:
                bot["alive"] = False
                bot["death_reason"] = b_death

            if h_death is not None and b_death is not None:
                r_winner: WinnerId = "draw"
                reason = "双方光轮同时撞毁，本回合平局！"
            elif b_death is not None:
                r_winner = "human"
                death_zh = {
                    "wall": "撞墙",
                    "self": "自撞光尾",
                    "opponent_body": "撞上你的光轮尾迹",
                }.get(b_death, "出局")
                reason = f"星穹对手{death_zh}，你赢下第 {self.round_number} 回合！"
            else:
                r_winner = "bot"
                death_zh = {
                    "wall": "撞击边界",
                    "self": "撞上自身尾迹",
                    "opponent_body": "撞上对手光轮尾迹",
                }.get(h_death or "", "出局")
                reason = f"你的光轮{death_zh}，对手赢下第 {self.round_number} 回合。"

            round_summary = self._conclude_round(
                r_winner, reason, human_death=h_death, bot_death=b_death
            )
            return {
                "ok": True,
                "action": "step",
                "tick": self.round_ticks,
                "human_dir": h_dir,
                "bot_dir": b_dir,
                "eaten": [],
                "round_ended": True,
                "round_result": round_summary,
                "phase": self.phase,
                "finished": self.finished,
                "winner": self.winner,
            }

        # Both survived: apply growth from eaten fruits & advance bodies
        if h_ate_idx is not None:
            human["pending_growth"] += 1
        human["body"].insert(0, h_next)
        if human["pending_growth"] > 0:
            human["pending_growth"] -= 1
        else:
            human["body"].pop()

        if b_next is not None:
            if b_ate_idx is not None:
                bot["pending_growth"] += 1
            bot["body"].insert(0, b_next)
            if bot["pending_growth"] > 0:
                bot["pending_growth"] -= 1
            else:
                bot["body"].pop()

        # Tick down existing boost timers before applying new golden fruit
        if human["boost_ticks"] > 0:
            human["boost_ticks"] -= 1
        if bot["boost_ticks"] > 0:
            bot["boost_ticks"] -= 1

        eaten_events: list[dict[str, Any]] = []
        eaten_indices: set[int] = set()
        if h_ate_idx is not None:
            eaten_indices.add(h_ate_idx)
            fruit = self.fruits[h_ate_idx]
            bonus = GOLDEN_TURBO_BONUS if human["boost_ticks"] > 0 else 0
            gained = int(fruit["score"]) + bonus
            human["round_score"] += gained
            human["fruits_eaten"] += 1
            if fruit["kind"] == "golden_starfruit":
                human["golden_eaten"] += 1
                human["boost_ticks"] = GOLDEN_BOOST_TICKS
            eaten_events.append({"actor": "human", "kind": fruit["kind"], "score": gained})

        if b_ate_idx is not None and b_ate_idx not in eaten_indices:
            eaten_indices.add(b_ate_idx)
            fruit = self.fruits[b_ate_idx]
            bonus = GOLDEN_TURBO_BONUS if bot["boost_ticks"] > 0 else 0
            gained = int(fruit["score"]) + bonus
            bot["round_score"] += gained
            bot["fruits_eaten"] += 1
            if fruit["kind"] == "golden_starfruit":
                bot["golden_eaten"] += 1
                bot["boost_ticks"] = GOLDEN_BOOST_TICKS
            eaten_events.append({"actor": "bot", "kind": fruit["kind"], "score": gained})

        if eaten_indices:
            self.fruits = [f for i, f in enumerate(self.fruits) if i not in eaten_indices]
            self._spawn_missing_fruits(ensure_normal=True)

        # Round tick safety limit
        if self.round_ticks >= MAX_ROUND_TICKS:
            if self.mode == "solo":
                r_winner = "human"
                reason = f"单人模式达成 {MAX_ROUND_TICKS} 步生存极限！"
            elif human["round_score"] > bot["round_score"]:
                r_winner = "human"
                reason = f"回合达到 {MAX_ROUND_TICKS} 步上限，你以更高星果积分胜出！"
            elif bot["round_score"] > human["round_score"]:
                r_winner = "bot"
                reason = f"回合达到 {MAX_ROUND_TICKS} 步上限，星穹对手以更高积分胜出。"
            elif len(human["body"]) > len(bot["body"]):
                r_winner = "human"
                reason = "回合步数上限，你以更长光轮胜出！"
            elif len(bot["body"]) > len(human["body"]):
                r_winner = "bot"
                reason = "回合步数上限，星穹对手以更长光轮胜出。"
            else:
                r_winner = "draw"
                reason = "回合步数上限，双方积分与长度相同，判为平局。"
            round_summary = self._conclude_round(r_winner, reason)
            return {
                "ok": True,
                "action": "step",
                "tick": self.round_ticks,
                "human_dir": h_dir,
                "bot_dir": b_dir,
                "eaten": eaten_events,
                "round_ended": True,
                "round_result": round_summary,
                "phase": self.phase,
                "finished": self.finished,
                "winner": self.winner,
            }

        self.status_text = (
            f"第 {self.round_number} 回合 · 第 {self.round_ticks} 步 | "
            f"得分 {human['round_score']} : {bot['round_score']}"
        )
        return {
            "ok": True,
            "action": "step",
            "tick": self.round_ticks,
            "human_dir": h_dir,
            "bot_dir": b_dir,
            "eaten": eaten_events,
            "round_ended": False,
            "round_result": None,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_client_round_result(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Validated client-driven real-time round completion."""
        raw_winner = str(data.get("round_winner", data.get("winner", ""))).strip().lower()
        if raw_winner not in ("human", "bot", "draw"):
            raise ValueError("round_winner 必须是 human、bot 或 draw")

        if self.phase == "round_over" and not self.finished:
            self._start_round()

        human_score = clamp_int(data.get("human_score"), 0, 1500, self.snakes["human"]["round_score"])
        bot_score = clamp_int(data.get("bot_score"), 0, 1500, self.snakes["bot"]["round_score"])
        ticks = clamp_int(data.get("ticks"), 1, MAX_ROUND_TICKS, max(1, self.round_ticks))
        reason = str(data.get("reason") or "").strip()[:120]
        if not reason:
            reason = {
                "human": f"实时竞技第 {self.round_number} 回合你赢得胜利！",
                "bot": f"实时竞技第 {self.round_number} 回合星穹对手胜出。",
                "draw": f"实时竞技第 {self.round_number} 回合双方战平！",
            }[raw_winner]

        self.snakes["human"]["round_score"] = human_score
        self.snakes["bot"]["round_score"] = bot_score
        self.round_ticks = ticks
        self.move_count += 1

        h_death = data.get("human_death")
        b_death = data.get("bot_death")
        round_summary = self._conclude_round(
            raw_winner,  # type: ignore[arg-type]
            reason,
            human_death=str(h_death) if h_death is not None else None,
            bot_death=str(b_death) if b_death is not None else None,
        )
        return {
            "ok": True,
            "action": "finish_round",
            "round_ended": True,
            "round_result": round_summary,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
        }

    def apply_action(
        self,
        actor_id: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        actor = str(actor_id or "").strip().lower()
        if actor not in VALID_ACTORS:
            raise ValueError("actor_id 必须是 human 或 bot")
        if not isinstance(payload, Mapping):
            raise ValueError("payload 必须是字典")  # noqa: TRY004

        act = str(payload.get("action") or "").strip().lower()
        if act == "resign":
            if self.finished:
                return {
                    "ok": True,
                    "action": "resign",
                    "actor": actor,
                    "finished": True,
                    "winner": self.winner,
                }
            winner: WinnerId = "bot" if actor == "human" else "human"
            reason = (
                "你选择认输，星穹对手赢得光轮贪吃蛇对决。"
                if actor == "human"
                else "星穹对手认输，你赢得光轮贪吃蛇对决！"
            )
            self._finalize_match(winner, reason)
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": True,
                "winner": self.winner,
            }

        if self.finished:
            raise ValueError("对局已结束，无法继续操作")
        if actor != "human":
            raise ValueError("光轮贪吃蛇由玩家步进同步驱动双方光轮")

        if act == "next_round":
            if self.phase != "round_over":
                raise ValueError("当前回合尚未结束，无需开启下一回合")
            self._start_round()
            return {
                "ok": True,
                "action": "next_round",
                "round_number": self.round_number,
                "phase": self.phase,
                "finished": self.finished,
                "winner": self.winner,
            }

        if act == "step":
            raw_dir = payload.get("dir", payload.get("direction"))
            return self._step_once(raw_dir)

        if act == "batch_steps":
            raw_dirs = payload.get("dirs")
            if not isinstance(raw_dirs, (list, tuple)) or not raw_dirs:
                raise ValueError("batch_steps 需要非空的 dirs 方向列表")
            if len(raw_dirs) > MAX_BATCH_STEPS:
                raise ValueError(f"单次 batch_steps 最多包含 {MAX_BATCH_STEPS} 步")
            for d in raw_dirs:
                if d is not None and d != "" and str(d).strip().upper() not in DIR_ALIASES:
                    raise ValueError(f"无效方向：{d}，必须为 U、D、L 或 R")
            steps_executed: list[dict[str, Any]] = []
            last_res: dict[str, Any] | None = None
            for d in raw_dirs:
                if self.finished:
                    break
                res = self._step_once(d)
                steps_executed.append(res)
                last_res = res
                if res["round_ended"] or self.finished:
                    break
            return {
                "ok": True,
                "action": "batch_steps",
                "steps_count": len(steps_executed),
                "steps": steps_executed,
                "round_ended": bool(last_res and last_res["round_ended"]),
                "round_result": last_res["round_result"] if last_res else None,
                "phase": self.phase,
                "finished": self.finished,
                "winner": self.winner,
            }

        if act in ("finish_round", "round_result"):
            return self._apply_client_round_result(payload)

        raise ValueError(f"不支持的光轮贪吃蛇操作：{act}")

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id
        return {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "turn": self.turn,
            "is_bot_turn": self.is_bot_turn(),
            "move_count": self.move_count,
            "seq": self.seq,
            "status_text": self.status_text,
            "events": [dict(ev) for ev in self.events[-20:]],
            "grid_width": GRID_WIDTH,
            "grid_height": GRID_HEIGHT,
            "round_number": self.round_number,
            "target_round_wins": self.target_round_wins,
            "round_ticks": self.round_ticks,
            "round_wins": dict(self.round_wins),
            "round_draws": self.round_draws,
            "total_scores": dict(self.total_scores),
            "snakes": {
                actor: {
                    "body": [[x, y] for x, y in info["body"]],
                    "dir": info["dir"],
                    "alive": info["alive"],
                    "length": len(info["body"]),
                    "pending_growth": info["pending_growth"],
                    "round_score": info["round_score"],
                    "boost_ticks": info["boost_ticks"],
                    "fruits_eaten": info["fruits_eaten"],
                    "golden_eaten": info["golden_eaten"],
                    "death_reason": info["death_reason"],
                }
                for actor, info in self.snakes.items()
            },
            "fruits": [dict(f) for f in self.fruits],
            "last_round_result": (
                dict(self.last_round_result) if self.last_round_result is not None else None
            ),
            "round_history": [dict(r) for r in self.round_history],
            "seed": self.seed,
        }

    def get_result_summary(self) -> dict[str, Any]:
        return {
            "game_type": self.game_type,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "rounds_played": len(self.round_history),
            "round_wins": dict(self.round_wins),
            "round_draws": self.round_draws,
            "total_scores": dict(self.total_scores),
            "status_text": self.status_text,
        }
