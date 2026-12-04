from __future__ import annotations

import random
import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

ChainActor = Literal["human", "bot"]
ChainWinner = Literal["human", "bot", "draw", ""]

ROWS = 6
COLS = 9
TOTAL_CELLS = ROWS * COLS  # 54
MAX_WAVES = 80
MAX_RECORDED_WAVES = 20

EMPTY_CODE = 0
HUMAN_CODE = 1
BOT_CODE = 2
CODE_TO_OWNER: tuple[str, str, str] = ("", "human", "bot")
OWNER_TO_CODE: dict[str, int] = {"human": HUMAN_CODE, "bot": BOT_CODE}

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
ORTHOGONAL_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _build_neighbors() -> tuple[tuple[tuple[tuple[int, int], ...], ...], ...]:
    grid: list[tuple[tuple[tuple[int, int], ...], ...]] = []
    for r in range(ROWS):
        row_nb: list[tuple[tuple[int, int], ...]] = []
        for c in range(COLS):
            nbs = tuple(
                (r + dr, c + dc)
                for dr, dc in ORTHOGONAL_DIRS
                if 0 <= r + dr < ROWS and 0 <= c + dc < COLS
            )
            row_nb.append(nbs)
        grid.append(tuple(row_nb))
    return tuple(grid)


NEIGHBORS: tuple[tuple[tuple[tuple[int, int], ...], ...], ...] = _build_neighbors()
CRITICAL_MASS: tuple[tuple[int, ...], ...] = tuple(
    tuple(len(NEIGHBORS[r][c]) for c in range(COLS)) for r in range(ROWS)
)

# Flat 54-cell precomputed tables for ultra-fast Bot AI simulation
_FLAT_NEIGHBORS: tuple[tuple[int, ...], ...] = tuple(
    tuple(nr * COLS + nc for nr, nc in NEIGHBORS[idx // COLS][idx % COLS])
    for idx in range(TOTAL_CELLS)
)
_FLAT_CRIT: tuple[int, ...] = tuple(
    len(_FLAT_NEIGHBORS[idx]) for idx in range(TOTAL_CELLS)
)


def critical_mass(r: int, c: int) -> int:
    """Return the explosion threshold for ``(r, c)``: 2 at corners, 3 at edges, 4 interior."""
    if not (0 <= r < ROWS and 0 <= c < COLS):
        raise ValueError("坐标超出 6×9 棋盘范围")
    return CRITICAL_MASS[r][c]


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _opponent_of(actor: ChainActor) -> ChainActor:
    return "bot" if actor == "human" else "human"


def _sim_flat_place(
    owners: list[int],
    counts: list[int],
    move_count_after: int,
    actor_code: int,
    idx: int,
) -> tuple[list[int], list[int], int, int, int, bool]:
    """Fast flat-array wave simulation for Bot AI.

    Returns ``(new_owners, new_counts, total_explosions, waves, assimilated, won)``.
    """
    ow = owners[:]
    ct = counts[:]
    opp_code = BOT_CODE if actor_code == HUMAN_CODE else HUMAN_CODE

    ow[idx] = actor_code
    ct[idx] += 1

    total_explosions = 0
    waves = 0
    assimilated = 0
    won = False

    for _ in range(MAX_WAVES):
        exploding = [i for i in range(TOTAL_CELLS) if ct[i] >= _FLAT_CRIT[i]]
        if not exploding:
            break
        waves += 1
        total_explosions += len(exploding)

        deltas = [0] * TOTAL_CELLS
        touched: set[int] = set()
        assim_wave: set[int] = set()

        for e_idx in exploding:
            deltas[e_idx] -= _FLAT_CRIT[e_idx]
            for nb in _FLAT_NEIGHBORS[e_idx]:
                deltas[nb] += 1
                touched.add(nb)
                if ow[nb] == opp_code:
                    assim_wave.add(nb)

        assimilated += len(assim_wave)

        for i in range(TOTAL_CELLS):
            d = deltas[i]
            if d != 0:
                nv = ct[i] + d
                if nv <= 0:
                    ct[i] = 0
                    ow[i] = EMPTY_CODE
                else:
                    ct[i] = nv
                    if i in touched:
                        ow[i] = actor_code

        if move_count_after >= 2:
            has_opp = False
            for i in range(TOTAL_CELLS):
                if ow[i] == opp_code and ct[i] > 0:
                    has_opp = True
                    break
            if not has_opp:
                won = True
                break

    if not won and move_count_after >= 2:
        if not any(ow[i] == opp_code and ct[i] > 0 for i in range(TOTAL_CELLS)):
            won = True

    return ow, ct, total_explosions, waves, assimilated, won


@dataclass(slots=True)
class ChainReactionGame:
    """Authoritative 6x9 Quantum Chain Reaction (量子链爆) engine with wave cascade playback."""

    difficulty: Difficulty = "normal"
    first_actor: Literal["human", "bot", "random"] = "human"
    turn: ChainActor = "human"
    winner: ChainWinner = ""
    draw: bool = False
    win_reason: str = ""
    move_count: int = 0
    action_seq: int = 0
    human_max_cascade: int = 0
    bot_max_cascade: int = 0
    last_turn_events: list[dict[str, Any]] = field(default_factory=list)
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _owners: list[list[int]] = field(
        default_factory=lambda: [[EMPTY_CODE for _ in range(COLS)] for _ in range(ROWS)],
        repr=False,
    )
    _counts: list[list[int]] = field(
        default_factory=lambda: [[0 for _ in range(COLS)] for _ in range(ROWS)],
        repr=False,
    )

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if self.first_actor == "random":
            starter: ChainActor = secrets.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter

        if len(self._owners) != ROWS or any(len(row) != COLS for row in self._owners):
            raise ValueError("量子链爆棋盘必须是 6×9")
        if len(self._counts) != ROWS or any(len(row) != COLS for row in self._counts):
            raise ValueError("量子链爆计数矩阵必须是 6×9")

    @property
    def finished(self) -> bool:
        return self.winner != ""

    @property
    def event_seq(self) -> int:
        return self.action_seq

    @property
    def human_orbs(self) -> int:
        return self._count_orbs(HUMAN_CODE)

    @property
    def bot_orbs(self) -> int:
        return self._count_orbs(BOT_CODE)

    @property
    def human_cells(self) -> int:
        return self._count_cells(HUMAN_CODE)

    @property
    def bot_cells(self) -> int:
        return self._count_cells(BOT_CODE)

    def cell_at(self, r: int, c: int) -> dict[str, Any]:
        """Return ``{'owner': ''|'human'|'bot', 'count': int}`` for ``(r, c)``."""
        if not (0 <= r < ROWS and 0 <= c < COLS):
            raise ValueError("坐标超出 6×9 棋盘范围")
        return {
            "owner": CODE_TO_OWNER[self._owners[r][c]],
            "count": self._counts[r][c],
        }

    def set_cell(self, r: int, c: int, owner: Literal["", "human", "bot"], count: int) -> None:
        """Helper for deterministic setup/tests to place orbs directly on ``(r, c)``."""
        if not (0 <= r < ROWS and 0 <= c < COLS):
            raise ValueError("坐标超出 6×9 棋盘范围")
        if count < 0:
            raise ValueError("能量球数量不能为负")
        if count == 0 or owner == "":
            self._owners[r][c] = EMPTY_CODE
            self._counts[r][c] = 0
        else:
            if owner not in OWNER_TO_CODE:
                raise ValueError("归属方必须是 ''、human 或 bot")
            self._owners[r][c] = OWNER_TO_CODE[owner]
            self._counts[r][c] = int(count)

    def legal_moves(self, actor: ChainActor | None = None) -> list[list[int]]:
        """Return all legal ``[r, c]`` cells (empty or owned by ``actor``)."""
        if self.finished:
            return []
        side: ChainActor = self.turn if actor is None else actor
        if side not in OWNER_TO_CODE:
            return []
        code = OWNER_TO_CODE[side]
        moves: list[list[int]] = []
        for r in range(ROWS):
            for c in range(COLS):
                if self._owners[r][c] in (EMPTY_CODE, code):
                    moves.append([r, c])
        return moves

    def place(self, actor: ChainActor, r: int, c: int) -> dict[str, Any]:
        """Add +1 orb at ``(r, c)`` for ``actor`` and resolve simultaneous explosion waves."""
        if self.finished:
            raise ValueError("本局量子链爆已经结束")
        if actor not in OWNER_TO_CODE or actor != self.turn:
            raise ValueError("现在还没有轮到这一方充能")
        if not (_is_strict_int(r) and _is_strict_int(c)):
            raise ValueError("落点坐标必须是整数")
        if not (0 <= r < ROWS and 0 <= c < COLS):
            raise ValueError("落点超出 6×9 棋盘范围")

        actor_code = OWNER_TO_CODE[actor]
        opp_code = BOT_CODE if actor_code == HUMAN_CODE else HUMAN_CODE
        if self._owners[r][c] not in (EMPTY_CODE, actor_code):
            raise ValueError("不能在对手占领的格子里充能")

        self._owners[r][c] = actor_code
        self._counts[r][c] += 1
        self.move_count += 1

        waves: list[dict[str, Any]] = []
        waves_truncated = False
        wave_cap_hit = False
        total_explosions = 0
        cascade_waves = 0
        assimilated_count = 0

        for wave_num in range(1, MAX_WAVES + 1):
            exploding: list[tuple[int, int]] = []
            for rr in range(ROWS):
                for cc in range(COLS):
                    if self._counts[rr][cc] >= CRITICAL_MASS[rr][cc]:
                        exploding.append((rr, cc))
            if not exploding:
                break

            cascade_waves += 1
            total_explosions += len(exploding)

            deltas = [[0] * COLS for _ in range(ROWS)]
            touched: set[tuple[int, int]] = set()
            assimilated_wave: set[tuple[int, int]] = set()
            explosions_payload: list[dict[str, Any]] = []

            for er, ec in exploding:
                deltas[er][ec] -= CRITICAL_MASS[er][ec]
                targets: list[list[int]] = []
                for nr, nc in NEIGHBORS[er][ec]:
                    deltas[nr][nc] += 1
                    touched.add((nr, nc))
                    if self._owners[nr][nc] == opp_code:
                        assimilated_wave.add((nr, nc))
                    targets.append([nr, nc])
                explosions_payload.append({"r": er, "c": ec, "targets": targets})

            assimilated_count += len(assimilated_wave)

            for rr in range(ROWS):
                for cc in range(COLS):
                    d = deltas[rr][cc]
                    if d != 0:
                        nv = self._counts[rr][cc] + d
                        if nv <= 0:
                            self._counts[rr][cc] = 0
                            self._owners[rr][cc] = EMPTY_CODE
                        else:
                            self._counts[rr][cc] = nv
                            if (rr, cc) in touched:
                                self._owners[rr][cc] = actor_code

            wave_entry: dict[str, Any] = {
                "wave_index": wave_num,
                "explosions": explosions_payload,
                "assimilated_in_wave": len(assimilated_wave),
                "board_after": self._render_board(),
            }
            if len(waves) < MAX_RECORDED_WAVES:
                waves.append(wave_entry)
            else:
                waves_truncated = True
                waves[-1] = wave_entry

            # CRITICAL INFINITE-LOOP GUARD: stop exploding immediately once opponent is eliminated!
            if self.move_count >= 2 and self._count_orbs(opp_code) == 0:
                self.winner = actor
                self.win_reason = "elimination"
                break
        else:
            # Check if board is still unstable after hitting MAX_WAVES safety cap
            if any(
                self._counts[rr][cc] >= CRITICAL_MASS[rr][cc]
                for rr in range(ROWS)
                for cc in range(COLS)
            ):
                wave_cap_hit = True

        if not self.finished and self.move_count >= 2 and self._count_orbs(opp_code) == 0:
            self.winner = actor
            self.win_reason = "elimination"

        if actor == "human":
            self.human_max_cascade = max(self.human_max_cascade, total_explosions)
        else:
            self.bot_max_cascade = max(self.bot_max_cascade, total_explosions)

        if not self.finished:
            self.turn = _opponent_of(actor)

        event: dict[str, Any] = {
            "actor": actor,
            "action_kind": "place",
            "r": r,
            "c": c,
            "waves": waves,
            "waves_truncated": waves_truncated,
            "wave_cap_hit": wave_cap_hit,
            "total_explosions": total_explosions,
            "cascade_waves": cascade_waves,
            "assimilated_count": assimilated_count,
            "human_orbs": self.human_orbs,
            "bot_orbs": self.bot_orbs,
            "finished": self.finished,
            "winner": self.winner,
            "win_reason": self.win_reason,
        }
        self._record_event(event, actor=actor)
        return dict(event)

    def resign(self, actor: ChainActor = "human") -> dict[str, Any]:
        """Forfeit the match cleanly for ``actor``."""
        if self.finished:
            raise ValueError("本局量子链爆已经结束")
        if actor not in OWNER_TO_CODE:
            raise ValueError("认输方必须是 human 或 bot")
        self.winner = _opponent_of(actor)
        self.win_reason = "resign"
        event: dict[str, Any] = {
            "actor": actor,
            "action_kind": "resign",
            "r": None,
            "c": None,
            "waves": [],
            "waves_truncated": False,
            "wave_cap_hit": False,
            "total_explosions": 0,
            "cascade_waves": 0,
            "assimilated_count": 0,
            "human_orbs": self.human_orbs,
            "bot_orbs": self.bot_orbs,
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
        time_limit: float = 0.032,
    ) -> dict[str, int]:
        """Choose a fast tactical ``{'r': int, 'c': int}`` for Bot (< 40ms, zero LLM tokens)."""
        if self.finished or self.turn != "bot":
            raise ValueError("现在不是 Bot 的回合")
        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        flat_owners = [self._owners[r][c] for r in range(ROWS) for c in range(COLS)]
        flat_counts = [self._counts[r][c] for r in range(ROWS) for c in range(COLS)]
        legal_indices = [
            i for i in range(TOTAL_CELLS) if flat_owners[i] in (EMPTY_CODE, BOT_CODE)
        ]
        if not legal_indices:
            raise ValueError("Bot 当前没有合法充能位置")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        deadline = time.monotonic() + max(0.01, min(float(time_limit), 0.15))

        next_move_count = self.move_count + 1
        immediate_wins: list[tuple[int, int]] = []
        scored: list[tuple[float, int, list[int], list[int]]] = []

        for idx in legal_indices:
            ow, ct, exps, _w, assim, won = _sim_flat_place(
                flat_owners, flat_counts, next_move_count, BOT_CODE, idx
            )
            if won:
                immediate_wins.append((exps, idx))
                continue
            val = self._evaluate_flat_board(ow, ct, exps, assim, placed_idx=idx)
            scored.append((val, idx, ow, ct))

        if immediate_wins:
            immediate_wins.sort(key=lambda item: item[0], reverse=True)
            if level != "easy" or rng.random() < 0.82 or not scored:
                win_idx = immediate_wins[0][1]
                return {"r": win_idx // COLS, "c": win_idx % COLS}

        scored.sort(key=lambda item: item[0], reverse=True)

        if level == "easy":
            pool = scored[: min(6, len(scored))]
            weights = [len(pool) - i for i in range(len(pool))]
            chosen_idx = rng.choices([item[1] for item in pool], weights=weights, k=1)[0]
            return {"r": chosen_idx // COLS, "c": chosen_idx % COLS}

        if level == "normal":
            best = scored[0][0]
            near = [item[1] for item in scored if item[0] >= best - 8.0]
            chosen_idx = rng.choice(near)
            return {"r": chosen_idx // COLS, "c": chosen_idx % COLS}

        # Hard: 2-ply counter-explosion threat check on top 10 candidates
        best_idx = scored[0][1]
        best_val = -1e12
        top_candidates = scored[: min(10, len(scored))]
        for rank, (base_val, idx, ow, ct) in enumerate(top_candidates):
            if rank >= 3 and time.monotonic() >= deadline:
                break
            threat_penalty = self._worst_human_counter(
                ow, ct, next_move_count + 1, deadline=deadline
            )
            val = base_val - threat_penalty
            if val > best_val:
                best_val = val
                best_idx = idx
        return {"r": best_idx // COLS, "c": best_idx % COLS}

    def snapshot(self) -> dict[str, Any]:
        """Return full public Quantum Chain Reaction state with wave animation payload."""
        return {
            "kind": "chain_reaction",
            "rows": ROWS,
            "cols": COLS,
            "critical_mass_grid": [list(row) for row in CRITICAL_MASS],
            "board": self._render_board(),
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "win_reason": self.win_reason,
            "difficulty": self.difficulty,
            "move_count": self.move_count,
            "action_seq": self.action_seq,
            "event_seq": self.action_seq,
            "human_orbs": self.human_orbs,
            "bot_orbs": self.bot_orbs,
            "human_cells": self.human_cells,
            "bot_cells": self.bot_cells,
            "human_max_cascade": self.human_max_cascade,
            "bot_max_cascade": self.bot_max_cascade,
            "legal_moves": self.legal_moves(),
            "last_turn_events": [dict(ev) for ev in self.last_turn_events],
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(ev) for ev in self.history[-24:]],
        }

    def public_snapshot(self) -> dict[str, Any]:
        """Alias for ``snapshot()``."""
        return self.snapshot()

    def _count_orbs(self, code: int) -> int:
        total = 0
        for r in range(ROWS):
            row_o = self._owners[r]
            row_c = self._counts[r]
            for c in range(COLS):
                if row_o[c] == code:
                    total += row_c[c]
        return total

    def _count_cells(self, code: int) -> int:
        total = 0
        for r in range(ROWS):
            row_o = self._owners[r]
            for c in range(COLS):
                if row_o[c] == code and self._counts[r][c] > 0:
                    total += 1
        return total

    def _render_board(self) -> list[list[dict[str, Any]]]:
        return [
            [
                {
                    "owner": CODE_TO_OWNER[self._owners[r][c]],
                    "count": self._counts[r][c],
                }
                for c in range(COLS)
            ]
            for r in range(ROWS)
        ]

    def _compact_state(self) -> dict[str, Any]:
        return {
            "board": self._render_board(),
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "move_count": self.move_count,
            "human_orbs": self.human_orbs,
            "bot_orbs": self.bot_orbs,
            "human_cells": self.human_cells,
            "bot_cells": self.bot_cells,
        }

    def _record_event(self, event: dict[str, Any], *, actor: ChainActor) -> None:
        self.action_seq += 1
        event["seq"] = self.action_seq
        event["state_after"] = self._compact_state()
        full_event = dict(event)
        if actor == "human":
            self.last_turn_events = [full_event]
        else:
            if self.last_turn_events and self.last_turn_events[-1]["actor"] == "human":
                self.last_turn_events.append(full_event)
            else:
                self.last_turn_events = [full_event]
        self.last_event = full_event

        # Keep history compact (omit per-wave board_after snapshots from older history entries)
        history_entry = {
            "seq": full_event["seq"],
            "actor": full_event["actor"],
            "action_kind": full_event["action_kind"],
            "r": full_event["r"],
            "c": full_event["c"],
            "total_explosions": full_event["total_explosions"],
            "cascade_waves": full_event["cascade_waves"],
            "assimilated_count": full_event["assimilated_count"],
            "human_orbs": full_event["human_orbs"],
            "bot_orbs": full_event["bot_orbs"],
            "finished": full_event["finished"],
            "winner": full_event["winner"],
        }
        self.history.append(history_entry)
        del self.history[:-48]

    @staticmethod
    def _evaluate_flat_board(
        ow: list[int],
        ct: list[int],
        explosions: int,
        assimilated: int,
        *,
        placed_idx: int,
    ) -> float:
        score = assimilated * 26.0 + explosions * 5.5
        bot_orbs = 0
        human_orbs = 0
        bot_cells = 0
        human_cells = 0

        for i in range(TOTAL_CELLS):
            owner = ow[i]
            if owner == EMPTY_CODE:
                continue
            cnt = ct[i]
            crit = _FLAT_CRIT[i]
            primed = cnt == crit - 1
            pos_bonus = 18.0 if crit == 2 else (8.0 if crit == 3 else 2.5)

            if owner == BOT_CODE:
                bot_orbs += cnt
                bot_cells += 1
                score += pos_bonus
                if primed:
                    score += 16.0 if crit == 2 else (11.0 if crit == 3 else 6.0)

                # Check adjacent enemy bombs and friendly chain links
                enemy_primed_adj = False
                friendly_primed_adj = 0
                for nb in _FLAT_NEIGHBORS[i]:
                    nb_owner = ow[nb]
                    if nb_owner == HUMAN_CODE:
                        if ct[nb] == _FLAT_CRIT[nb] - 1:
                            enemy_primed_adj = True
                    elif nb_owner == BOT_CODE and ct[nb] == _FLAT_CRIT[nb] - 1:
                        friendly_primed_adj += 1

                if enemy_primed_adj:
                    # Vulnerable to immediate Human detonation!
                    score -= (42.0 if primed else 24.0) * (1.0 + cnt * 0.45)
                elif primed:
                    score += friendly_primed_adj * 9.0
            else:
                human_orbs += cnt
                human_cells += 1
                score -= pos_bonus * 0.9
                if primed:
                    score -= 13.0 if crit == 2 else (8.5 if crit == 3 else 4.5)

        # Extra caution against placing right next to a primed enemy cell without detonating it
        if explosions == 0:
            for nb in _FLAT_NEIGHBORS[placed_idx]:
                if ow[nb] == HUMAN_CODE and ct[nb] == _FLAT_CRIT[nb] - 1:
                    score -= 36.0

        score += (bot_orbs - human_orbs) * 14.0 + (bot_cells - human_cells) * 7.5
        return score

    @staticmethod
    def _worst_human_counter(
        ow: list[int],
        ct: list[int],
        move_count_after: int,
        *,
        deadline: float,
    ) -> float:
        """Estimate Human's strongest immediate counter-explosion penalty after Bot's move."""
        # Focus on primed Human cells and Human cells adjacent to Bot's orbs
        threats: list[int] = []
        for i in range(TOTAL_CELLS):
            if ow[i] != HUMAN_CODE:
                continue
            if ct[i] >= _FLAT_CRIT[i] - 1:
                threats.append(i)
            elif any(ow[nb] == BOT_CODE for nb in _FLAT_NEIGHBORS[i]):
                threats.append(i)

        if not threats:
            return 0.0

        bot_orbs_before = sum(ct[i] for i in range(TOTAL_CELLS) if ow[i] == BOT_CODE)
        worst = 0.0
        for idx_num, h_idx in enumerate(threats[:14]):
            if (idx_num & 7) == 0 and time.monotonic() >= deadline:
                break
            h_ow, h_ct, _exps, _w, h_assim, h_won = _sim_flat_place(
                ow, ct, move_count_after, HUMAN_CODE, h_idx
            )
            if h_won:
                return 900_000.0
            bot_orbs_after = sum(
                h_ct[i] for i in range(TOTAL_CELLS) if h_ow[i] == BOT_CODE
            )
            loss = (bot_orbs_before - bot_orbs_after) * 18.0 + h_assim * 22.0
            if loss > worst:
                worst = loss
        return worst
