from __future__ import annotations

import math
import random
from collections.abc import Mapping
from typing import Any

from .base import is_strict_int as _is_strict_int
from .base import normalize_difficulty as _normalize_difficulty

GAME_TYPE = "mancala"
GAME_KIND = "duel"
TITLE_ZH = "播棋"
MIN_PLAYERS = 1
MAX_PLAYERS = 2
DEFAULT_PLAYERS = 2

PITS_PER_SIDE = 6
HUMAN_STORE = 6
BOT_STORE = 13
BOARD_LEN = 14
MAX_EVENTS = 60

VALID_SEEDS_PER_PIT: frozenset[int] = frozenset({4, 6})


def _simulate_sow(
    board: list[int], pit: int, is_bot: bool
) -> tuple[list[int], list[int], bool, int, bool]:
    """Pure Kalah sowing simulation.

    Returns (new_board, sow_path, extra_turn, captured_seeds, finished).
    """
    nb = list(board)
    seeds = nb[pit]
    nb[pit] = 0

    own_store = BOT_STORE if is_bot else HUMAN_STORE
    opp_store = HUMAN_STORE if is_bot else BOT_STORE
    own_lo = 7 if is_bot else 0
    own_hi = 12 if is_bot else 5

    cur = pit
    sow_path: list[int] = []
    while seeds > 0:
        cur = (cur + 1) % BOARD_LEN
        if cur == opp_store:
            continue
        nb[cur] += 1
        sow_path.append(cur)
        seeds -= 1

    extra_turn = cur == own_store
    captured = 0
    if not extra_turn and own_lo <= cur <= own_hi and nb[cur] == 1:
        opp_pit = 12 - cur
        if nb[opp_pit] > 0:
            captured = nb[cur] + nb[opp_pit]
            nb[own_store] += captured
            nb[cur] = 0
            nb[opp_pit] = 0

    human_rem = nb[0] + nb[1] + nb[2] + nb[3] + nb[4] + nb[5]
    bot_rem = nb[7] + nb[8] + nb[9] + nb[10] + nb[11] + nb[12]
    finished = False
    if human_rem == 0 or bot_rem == 0:
        nb[HUMAN_STORE] += human_rem
        nb[BOT_STORE] += bot_rem
        for i in range(6):
            nb[i] = 0
            nb[7 + i] = 0
        finished = True
        extra_turn = False

    return nb, sow_path, extra_turn, captured, finished


def _evaluate_board(board: list[int], total_seeds: int, finished: bool) -> float:
    """Evaluate Kalah board from Bot's perspective."""
    diff = board[BOT_STORE] - board[HUMAN_STORE]
    if finished:
        if diff > 0:
            return 100_000.0 + diff * 100.0
        if diff < 0:
            return -100_000.0 + diff * 100.0
        return 0.0

    half = total_seeds // 2
    if board[BOT_STORE] > half:
        return 40_000.0 + diff * 50.0
    if board[HUMAN_STORE] > half:
        return -40_000.0 + diff * 50.0

    bot_side = board[7] + board[8] + board[9] + board[10] + board[11] + board[12]
    hum_side = board[0] + board[1] + board[2] + board[3] + board[4] + board[5]

    # Count immediate extra-turn threats
    bot_extra = sum(1 for p in range(7, 13) if board[p] == (BOT_STORE - p))
    hum_extra = sum(1 for p in range(6) if board[p] == (HUMAN_STORE - p))

    # Count capture opportunities (empty own pit with loaded opposite pit)
    bot_cap_sites = sum(
        1 for p in range(7, 13) if board[p] == 0 and board[12 - p] >= 2
    )
    hum_cap_sites = sum(
        1 for p in range(6) if board[p] == 0 and board[12 - p] >= 2
    )

    return (
        diff * 14.0
        + (bot_side - hum_side) * 2.2
        + (bot_extra - hum_extra) * 3.5
        + (bot_cap_sites - hum_cap_sites) * 1.4
    )


def _ordered_pits(board: list[int], is_bot: bool) -> list[int]:
    """Order legal pits for high alpha-beta pruning efficiency:
    extra-turn pits first, then right-to-left (closest to store first)."""
    lo, hi, store = (7, 13, BOT_STORE) if is_bot else (0, 6, HUMAN_STORE)
    extra: list[int] = []
    normal: list[int] = []
    for pit in range(hi - 1, lo - 1, -1):
        cnt = board[pit]
        if cnt <= 0:
            continue
        if cnt == (store - pit):
            extra.append(pit)
        else:
            normal.append(pit)
    return extra + normal


_TT_EXACT = 0
_TT_LOWER = 1
_TT_UPPER = 2


def _alphabeta(
    board: list[int],
    depth: int,
    alpha: float,
    beta: float,
    maximizing: bool,
    total_seeds: int,
    cache: dict[tuple[tuple[int, ...], int, bool], tuple[int, float]],
) -> float:
    human_rem = board[0] + board[1] + board[2] + board[3] + board[4] + board[5]
    bot_rem = board[7] + board[8] + board[9] + board[10] + board[11] + board[12]
    if human_rem == 0 or bot_rem == 0:
        return _evaluate_board(board, total_seeds, finished=True)
    if depth <= 0:
        return _evaluate_board(board, total_seeds, finished=False)

    half = total_seeds // 2
    if board[BOT_STORE] > half or board[HUMAN_STORE] > half:
        return _evaluate_board(board, total_seeds, finished=False)

    orig_alpha = alpha
    orig_beta = beta
    key = (tuple(board), depth, maximizing)
    entry = cache.get(key)
    if entry is not None:
        flag, cached_val = entry
        if flag == _TT_EXACT:
            return cached_val
        if flag == _TT_LOWER:
            alpha = max(alpha, cached_val)
        elif cached_val < beta:
            beta = cached_val
        if alpha >= beta:
            return cached_val

    pits = _ordered_pits(board, maximizing)
    if not pits:
        return _evaluate_board(board, total_seeds, finished=True)

    if maximizing:
        value = -math.inf
        for pit in pits:
            nb, _, extra, _, fin = _simulate_sow(board, pit, True)
            if fin:
                sc = _evaluate_board(nb, total_seeds, finished=True)
            else:
                sc = _alphabeta(
                    nb,
                    depth - 1,
                    alpha,
                    beta,
                    extra,
                    total_seeds,
                    cache,
                )
            value = max(value, sc)
            alpha = max(alpha, value)
            if alpha >= beta:
                break
    else:
        value = math.inf
        for pit in pits:
            nb, _, extra, _, fin = _simulate_sow(board, pit, False)
            if fin:
                sc = _evaluate_board(nb, total_seeds, finished=True)
            else:
                sc = _alphabeta(
                    nb,
                    depth - 1,
                    alpha,
                    beta,
                    not extra,
                    total_seeds,
                    cache,
                )
            value = min(value, sc)
            beta = min(beta, value)
            if alpha >= beta:
                break

    if len(cache) < 40_000:
        if value <= orig_alpha:
            flag = _TT_UPPER
        elif value >= orig_beta:
            flag = _TT_LOWER
        else:
            flag = _TT_EXACT
        cache[key] = (flag, value)
    return value


class MancalaGame:
    """Authentic Kalah 2x6 Mancala (播棋) duel engine with depth-6 alpha-beta AI."""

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
        seeds_per_pit: int = 4,
        **kwargs: Any,
    ) -> None:
        _ = mode
        if not _is_strict_int(seeds_per_pit) or int(seeds_per_pit) not in VALID_SEEDS_PER_PIT:
            raise ValueError("seeds_per_pit 仅支持 4（标准48子）或 6（深局72子）")

        self.game_type: str = GAME_TYPE
        self.difficulty: str = _normalize_difficulty(difficulty)
        self.mode: str = "duel"
        self.seed: int | None = seed
        self._rng: random.Random = random.Random(seed)
        self.seeds_per_pit: int = int(seeds_per_pit)
        self.total_seeds: int = self.seeds_per_pit * PITS_PER_SIDE * 2

        first = str(kwargs.get("first_player") or "").strip().lower()
        side = str(kwargs.get("side") or "").strip().lower()
        self.turn: str = "bot" if (first == "bot" or side == "second") else "human"

        # 14-slot counter-clockwise ring:
        # 0..5 = human pits, 6 = human store, 7..12 = bot pits, 13 = bot store
        self.board: list[int] = (
            [self.seeds_per_pit] * PITS_PER_SIDE
            + [0]
            + [self.seeds_per_pit] * PITS_PER_SIDE
            + [0]
        )

        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self._seq: int = 0
        self.last_sow_path: list[int] = []
        self.last_move: dict[str, Any] | None = None
        self.events: list[dict[str, Any]] = []

        starter = "你" if self.turn == "human" else "星穹对手"
        self.status_text: str = (
            f"播棋开局（2×6 凹坑 · 每坑 {self.seeds_per_pit} 颗星子，共 {self.total_seeds} 颗）！"
            f"轮到{starter}播种。"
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

    def get_legal_pits(self, actor_id: str | None = None) -> list[int]:
        if self.finished:
            return []
        actor = self.turn if actor_id is None else str(actor_id).strip().lower()
        if actor == "human":
            return [i for i in range(6) if self.board[i] > 0]
        if actor == "bot":
            return [i for i in range(7, 13) if self.board[i] > 0]
        raise ValueError(f"未知行动方：{actor_id}")

    def _resolve_pit(self, actor: str, payload: Mapping[str, Any]) -> int:
        if "pit" in payload and payload.get("pit") is not None:
            raw_pit = payload["pit"]
            if not _is_strict_int(raw_pit):
                raise ValueError("pit 必须为整数")
            pit = int(raw_pit)
            valid_range = range(6) if actor == "human" else range(7, 13)
            if pit not in valid_range:
                raise ValueError(
                    f"pit={pit} 不属于当前行动方的凹坑（合法范围：{valid_range.start}..{valid_range.stop - 1}）"
                )
            return pit

        if "slot" in payload and payload.get("slot") is not None:
            raw_slot = payload["slot"]
            if not _is_strict_int(raw_slot) or not (0 <= int(raw_slot) < PITS_PER_SIDE):
                raise ValueError("slot 必须为 0 到 5 的整数")
            return int(raw_slot) if actor == "human" else 7 + int(raw_slot)

        raise ValueError("缺少凹坑参数 pit（或 slot）")

    # ------------------------------------------------------------------
    # Actions & AI
    # ------------------------------------------------------------------

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004
        if self.finished:
            raise ValueError("播棋对局已结束")

        actor = str(actor_id or "").strip().lower()
        if actor not in ("human", "bot"):
            raise ValueError(f"未知行动方：{actor_id}")

        action = str(payload.get("action") or "sow").strip().lower()
        if action in ("resign", "surrender"):
            winner = "bot" if actor == "human" else "human"
            self.finished = True
            self.phase = "finished"
            self.winner = winner
            self.winner_ids = [winner]
            label = "你" if actor == "human" else "星穹对手"
            win_label = "星穹对手" if winner == "bot" else "你"
            self.status_text = f"{label}选择认输，{win_label}赢得播棋对决！"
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
            raise ValueError("当前尚未轮到你播种")

        if action not in ("sow", "move", "pick"):
            raise ValueError(f"不支持的播棋操作：{action}")

        pit = self._resolve_pit(actor, payload)
        if self.board[pit] <= 0:
            raise ValueError(f"凹坑 {pit} 当前为空，无法播种")

        return self._execute_sow(actor, pit)

    def _execute_sow(self, actor: str, pit: int) -> dict[str, Any]:
        is_bot = actor == "bot"
        seeds_picked = self.board[pit]
        new_board, sow_path, extra_turn, captured, finished = _simulate_sow(
            self.board, pit, is_bot
        )
        end_pit = sow_path[-1]
        captured_opp_pit = (12 - end_pit) if captured > 0 else None

        self.board = new_board
        self.move_count += 1
        self.last_sow_path = list(sow_path)
        self.last_move = {
            "actor": actor,
            "start_pit": pit,
            "seeds": seeds_picked,
            "sow_path": list(sow_path),
            "end_pit": end_pit,
            "extra_turn": extra_turn,
            "captured": captured,
            "captured_opposite_pit": captured_opp_pit,
        }

        actor_zh = "你" if actor == "human" else "星穹对手"
        opp = "bot" if actor == "human" else "human"
        opp_zh = "星穹对手" if opp == "bot" else "你"
        slot_num = (pit + 1) if actor == "human" else (pit - 6)

        if finished:
            self.finished = True
            self.phase = "finished"
            h_score = self.board[HUMAN_STORE]
            b_score = self.board[BOT_STORE]
            if h_score > b_score:
                self.winner = "human"
                self.winner_ids = ["human"]
                verdict = f"终局结算（你 {h_score} : 对手 {b_score}），你赢得播棋胜利！"
            elif b_score > h_score:
                self.winner = "bot"
                self.winner_ids = ["bot"]
                verdict = f"终局结算（你 {h_score} : 对手 {b_score}），星穹对手赢得胜利！"
            else:
                self.winner = "draw"
                self.winner_ids = []
                verdict = f"终局结算（{h_score} : {b_score}），双方平分秋色！"
            self.status_text = verdict
            self._push_event(
                "finish",
                actor,
                verdict,
                start_pit=pit,
                sow_path=list(sow_path),
                captured=captured,
                winner=self.winner,
            )
        else:
            if extra_turn:
                self.turn = actor
                self.status_text = (
                    f"{actor_zh}从 {slot_num} 号坑播下 {seeds_picked} 颗星子，末子落入星库获得额外回合！"
                )
            else:
                self.turn = opp
                if captured > 0:
                    self.status_text = (
                        f"{actor_zh}从 {slot_num} 号坑播种触发对岸捕获（+{captured} 颗入库）！"
                        f"轮到{opp_zh}播种。"
                    )
                else:
                    self.status_text = (
                        f"{actor_zh}从 {slot_num} 号坑播下 {seeds_picked} 颗星子，轮到{opp_zh}播种。"
                    )
            self._push_event(
                "sow",
                actor,
                self.status_text,
                start_pit=pit,
                sow_path=list(sow_path),
                extra_turn=extra_turn,
                captured=captured,
            )

        return {
            "ok": True,
            "action": "sow",
            "actor": actor,
            "pit": pit,
            "seeds": seeds_picked,
            "sow_path": list(sow_path),
            "end_pit": end_pit,
            "extra_turn": extra_turn,
            "captured": captured,
            "finished": self.finished,
            "winner": self.winner,
            "turn": self.turn,
            "move_count": self.move_count,
            "status_text": self.status_text,
        }

    def _choose_bot_pit(self) -> int:
        legal = _ordered_pits(self.board, is_bot=True)
        if len(legal) == 1:
            return legal[0]

        depth = {"easy": 1, "normal": 3, "hard": 6}[self.difficulty]
        cache: dict[tuple[tuple[int, ...], int, bool], tuple[int, float]] = {}
        scored: list[tuple[float, int]] = []
        alpha = -math.inf

        for pit in legal:
            nb, _, extra, _, fin = _simulate_sow(self.board, pit, True)
            if fin:
                sc = _evaluate_board(nb, self.total_seeds, finished=True)
            else:
                root_alpha = (
                    (alpha - 1.0)
                    if (self.difficulty == "hard" and alpha > -math.inf)
                    else -math.inf
                )
                sc = _alphabeta(
                    nb,
                    depth - 1,
                    root_alpha,
                    math.inf,
                    extra,
                    self.total_seeds,
                    cache,
                )
            alpha = max(alpha, sc)
            scored.append((sc, pit))

        if self.difficulty == "hard":
            best_sc = max(s for s, _ in scored)
            best_pits = [p for s, p in scored if s >= best_sc - 1e-6]
            return self._rng.choice(best_pits)

        if self.difficulty == "normal":
            scored.sort(
                key=lambda item: item[0] + self._rng.uniform(-3.0, 3.0), reverse=True
            )
            return scored[0][1]

        # easy: weighted choice among top 3 legal pits
        scored.sort(key=lambda item: item[0], reverse=True)
        pool = scored[: min(3, len(scored))]
        weights = [max(1, len(pool) - i) for i in range(len(pool))]
        return self._rng.choices([p for _, p in pool], weights=weights, k=1)[0]

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        pit = self._choose_bot_pit()
        return self._execute_sow("bot", pit)

    # ------------------------------------------------------------------
    # Serialization & Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        viewer = str(viewer_id or "human").strip()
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
            "seeds_per_pit": self.seeds_per_pit,
            "total_seeds": self.total_seeds,
            "board": list(self.board),
            "human_pits": list(self.board[0:6]),
            "human_store": self.board[HUMAN_STORE],
            "bot_pits": list(self.board[7:13]),
            "bot_store": self.board[BOT_STORE],
            "scores": {
                "human": self.board[HUMAN_STORE],
                "bot": self.board[BOT_STORE],
            },
            "legal_pits": self.get_legal_pits(self.turn),
            "last_sow_path": list(self.last_sow_path),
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
            "scores": {
                "human": self.board[HUMAN_STORE],
                "bot": self.board[BOT_STORE],
            },
            "status_text": self.status_text,
            "summary": self.status_text,
        }
