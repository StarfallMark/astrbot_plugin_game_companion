"""Rummikub (拉密) multiplayer tabletop game engine for v0.20.0.

Authentic 106-tile Rummikub implementation:
- 4 colors (red, blue, amber, violet) × numbers 1..13 × 2 copies = 104 numbered tiles + 2 Jokers = 106 tiles.
- 2–4 players, 14 tiles dealt to each player.
- Exact meld rules:
  * Group (刻子): 3 or 4 tiles of the same number and all distinct colors (+ jokers).
  * Run (顺子): 3–13 consecutive tiles of the same color (+ jokers filling gaps within 1..13).
- Initial meld ("破冰"): ≥ 30 points using ONLY hand tiles; table melds cannot be touched before initial meld.
- Full table rearrangement via ``submit_table``, plus convenience actions ``play_meld``,
  ``add_to_meld``, ``draw``/``pass``, ``auto_hint``, and ``resign``.
- Real backtracking meld & table-rearrangement solver powering ``auto_hint`` and multi-difficulty AI.
- Strict zero-leak privacy in ``to_dict(viewer_id)`` and ``events`` before ``finished``.
"""

from __future__ import annotations

import itertools
import random
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Literal

from .base import (
    DEFAULT_EVENT_LIMIT,
    is_strict_int,
    normalize_difficulty,
    push_event,
)

RummikubColor = Literal["red", "blue", "amber", "violet"]
TileColor = Literal["red", "blue", "amber", "violet", "joker"]
MeldKind = Literal["group", "run"]

RUMMIKUB_COLORS: tuple[RummikubColor, ...] = ("red", "blue", "amber", "violet")
COLOR_ORDER: dict[str, int] = {c: idx for idx, c in enumerate(RUMMIKUB_COLORS)}
COLOR_LABELS_ZH: dict[str, str] = {
    "red": "红",
    "blue": "蓝",
    "amber": "琥珀",
    "violet": "紫",
    "joker": "百搭",
}

MIN_NUMBER = 1
MAX_NUMBER = 13
COPIES_PER_TILE = 2
NUM_JOKERS = 2
TOTAL_TILES = len(RUMMIKUB_COLORS) * MAX_NUMBER * COPIES_PER_TILE + NUM_JOKERS  # 106
INITIAL_HAND_SIZE = 14
INITIAL_MELD_MIN_POINTS = 30
JOKER_PENALTY = 30


@dataclass(frozen=True, slots=True)
class RummikubTile:
    """One immutable tile in the 106-tile Rummikub bag."""

    id: str
    color: TileColor
    number: int  # 1..13 for numbered tiles, 0 for joker
    is_joker: bool = False

    @property
    def penalty_value(self) -> int:
        return JOKER_PENALTY if self.is_joker else self.number

    @property
    def label_zh(self) -> str:
        if self.is_joker:
            return "百搭"
        return f"{COLOR_LABELS_ZH[self.color]}{self.number}"

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "color": self.color,
            "number": self.number,
            "is_joker": self.is_joker,
            "label": self.label_zh,
        }


def build_rummikub_bag() -> list[RummikubTile]:
    """Build the authentic 106-tile Rummikub bag with unique deterministic IDs."""
    tiles: list[RummikubTile] = []
    for color in RUMMIKUB_COLORS:
        for num in range(MIN_NUMBER, MAX_NUMBER + 1):
            for copy in range(1, COPIES_PER_TILE + 1):
                tiles.append(
                    RummikubTile(
                        id=f"{color}_{num:02d}_{copy}",
                        color=color,
                        number=num,
                        is_joker=False,
                    )
                )
    for j in range(1, NUM_JOKERS + 1):
        tiles.append(
            RummikubTile(
                id=f"joker_{j}",
                color="joker",
                number=0,
                is_joker=True,
            )
        )
    return tiles


def sort_hand_tiles(tiles: Sequence[RummikubTile]) -> list[RummikubTile]:
    """Sort tiles cleanly by color then number, jokers last."""
    return sorted(
        tiles,
        key=lambda t: (
            1 if t.is_joker else 0,
            COLOR_ORDER.get(t.color, 99),
            t.number,
            t.id,
        ),
    )


@dataclass(frozen=True, slots=True)
class MeldEvaluation:
    """Validation result and canonical representation of a single Rummikub meld."""

    valid: bool
    kind: MeldKind | None = None
    points: int = 0
    ordered_tiles: tuple[RummikubTile, ...] = ()
    # For each tile in ordered_tiles: (assigned_color, assigned_number)
    assigned_slots: tuple[tuple[str, int], ...] = ()
    reason: str = ""

    def as_dict(self, index: int) -> dict[str, Any]:
        tile_entries: list[dict[str, Any]] = []
        for tile, (ac, an) in zip(self.ordered_tiles, self.assigned_slots):
            entry = tile.as_dict()
            if tile.is_joker:
                entry["represents_color"] = ac
                entry["represents_number"] = an
            tile_entries.append(entry)
        return {
            "index": index,
            "kind": self.kind,
            "points": self.points,
            "tiles": tile_entries,
        }


def _evaluate_group(tiles: Sequence[RummikubTile]) -> MeldEvaluation:
    n = len(tiles)
    if n < 3 or n > 4:
        return MeldEvaluation(False, reason="刻子长度必须为 3 或 4 张")
    non_jokers = [t for t in tiles if not t.is_joker]
    jokers = [t for t in tiles if t.is_joker]
    if not non_jokers:
        return MeldEvaluation(False, reason="牌组至少需要 1 张数字牌")
    target_num = non_jokers[0].number
    seen_colors: set[str] = set()
    for t in non_jokers:
        if t.number != target_num:
            return MeldEvaluation(False, reason="刻子内数字牌必须点数相同")
        if t.color in seen_colors:
            return MeldEvaluation(False, reason="刻子内不能出现重复花色")
        seen_colors.add(t.color)

    ordered_non = sorted(non_jokers, key=lambda t: COLOR_ORDER[t.color])
    missing_colors = [c for c in RUMMIKUB_COLORS if c not in seen_colors]
    ordered: list[RummikubTile] = list(ordered_non) + sorted(jokers, key=lambda t: t.id)
    slots: list[tuple[str, int]] = [(t.color, t.number) for t in ordered_non]
    for idx, _ in enumerate(jokers):
        slots.append((missing_colors[idx], target_num))

    return MeldEvaluation(
        valid=True,
        kind="group",
        points=target_num * n,
        ordered_tiles=tuple(ordered),
        assigned_slots=tuple(slots),
    )


def _evaluate_run(tiles: Sequence[RummikubTile]) -> MeldEvaluation:
    n = len(tiles)
    if n < 3 or n > MAX_NUMBER:
        return MeldEvaluation(False, reason="顺子长度必须为 3 至 13 张")
    non_jokers = [t for t in tiles if not t.is_joker]
    jokers = sorted((t for t in tiles if t.is_joker), key=lambda t: t.id)
    if not non_jokers:
        return MeldEvaluation(False, reason="牌组至少需要 1 张数字牌")

    run_color = non_jokers[0].color
    by_num: dict[int, RummikubTile] = {}
    for t in non_jokers:
        if t.color != run_color:
            return MeldEvaluation(False, reason="顺子内所有数字牌必须同花色")
        if t.number in by_num:
            return MeldEvaluation(False, reason="顺子内不能出现重复点数")
        by_num[t.number] = t

    min_num = min(by_num)
    max_num = max(by_num)
    if (max_num - min_num + 1) > n:
        return MeldEvaluation(False, reason="顺子数字跨度过大，缺少足够牌面或百搭补齐")

    # Best valid start maximizes point sum (crucial for authentic 30-pt initial meld)
    # Valid start s satisfies: max(1, max_num - n + 1) <= s <= min(13 - n + 1, min_num)
    best_start = min(MAX_NUMBER - n + 1, min_num)
    ordered: list[RummikubTile] = []
    slots: list[tuple[str, int]] = []
    joker_idx = 0
    points = 0
    for val in range(best_start, best_start + n):
        points += val
        if val in by_num:
            ordered.append(by_num[val])
        else:
            ordered.append(jokers[joker_idx])
            joker_idx += 1
        slots.append((run_color, val))

    return MeldEvaluation(
        valid=True,
        kind="run",
        points=points,
        ordered_tiles=tuple(ordered),
        assigned_slots=tuple(slots),
    )


def validate_meld(tiles: Sequence[RummikubTile]) -> MeldEvaluation:
    """Validate whether ``tiles`` forms a legal Rummikub group or run."""
    if len(tiles) < 3:
        return MeldEvaluation(False, reason="每组牌至少需要 3 张")
    ids = [t.id for t in tiles]
    if len(set(ids)) != len(ids):
        return MeldEvaluation(False, reason="同一牌组内存在重复牌 ID")

    group_eval = _evaluate_group(tiles)
    run_eval = _evaluate_run(tiles)
    if group_eval.valid and run_eval.valid:
        return run_eval if run_eval.points >= group_eval.points else group_eval
    if run_eval.valid:
        return run_eval
    if group_eval.valid:
        return group_eval
    return MeldEvaluation(
        False,
        reason="不构成合法的同点异色刻子（3-4张）或同色连续顺子（3张以上）",
    )


@dataclass(slots=True)
class RummikubSeat:
    """One player seat in a Rummikub match."""

    player_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    hand: list[RummikubTile] = field(default_factory=list)
    has_melded: bool = False
    score: int = 0
    last_action: str = ""


def _parse_seats(players: Sequence[Mapping[str, Any]] | None) -> list[RummikubSeat]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("拉密需要 2 到 4 名玩家")  # noqa: TRY004
    if not (2 <= len(players) <= 4):
        raise ValueError("拉密需要 2 到 4 名玩家")

    seats: list[RummikubSeat] = []
    seen_ids: set[str] = set()
    ai_counter = 0
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家信息格式无效")  # noqa: TRY004
        is_ai = bool(raw.get("is_ai", False))
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"第 {idx + 1} 位玩家的 visitor_number 无效")

        pid = str(
            raw.get("id")
            or raw.get("seat_id")
            or raw.get("player_id")
            or ""
        ).strip()
        if not pid:
            if visitor_number is not None and not is_ai:
                pid = f"h_{visitor_number}"
            elif is_ai:
                ai_counter += 1
                pid = f"ai_{ai_counter}"
            else:
                pid = f"p_{idx + 1}"
        if pid in seen_ids:
            raise ValueError(f"玩家 ID 重复：{pid}")
        seen_ids.add(pid)

        name = str(raw.get("name") or pid).strip() or pid
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            RummikubSeat(
                player_id=pid,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


# ---------------------------------------------------------------------------
# Backtracking Meld & Table Rearrangement Solver
# ---------------------------------------------------------------------------


def _generate_hand_candidate_melds(
    tiles: Sequence[RummikubTile],
    *,
    allow_jokers: bool = True,
    max_joker_run_len: int = 6,
) -> list[MeldEvaluation]:
    """Generate deduplicated legal melds (groups & runs) from a pool of tiles."""
    non_jokers = [t for t in tiles if not t.is_joker]
    jokers = sorted((t for t in tiles if t.is_joker), key=lambda t: t.id)
    if not allow_jokers:
        jokers = []

    seen_sets: set[frozenset[str]] = set()
    candidates: list[MeldEvaluation] = []

    def _add_candidate(meld_tiles: Sequence[RummikubTile]) -> None:
        key = frozenset(t.id for t in meld_tiles)
        if key in seen_sets:
            return
        ev = validate_meld(meld_tiles)
        if ev.valid:
            seen_sets.add(key)
            candidates.append(ev)

    # 1. Groups by number (pick at most 1 representative per color per number;
    # if two copies of same (color, num) exist, pick first to avoid combinatorial blowup,
    # unless caller has both — second copy can form a second group in a later pass or via copy-aware list)
    by_num: dict[int, dict[str, list[RummikubTile]]] = {}
    for t in non_jokers:
        by_num.setdefault(t.number, {}).setdefault(t.color, []).append(t)

    for color_map in by_num.values():
        colors = list(color_map.keys())
        # Exact copy-aware 3-color and 4-color pure groups (<= 16 combos per number)
        for group_size in (4, 3):
            if len(colors) >= group_size:
                for combo_colors in itertools.combinations(colors, group_size):
                    for picked in itertools.product(
                        *(color_map[c] for c in combo_colors)
                    ):
                        _add_candidate(picked)

        # Groups using 1 or 2 jokers
        if jokers:
            if len(colors) >= 2:
                for c1, c2 in itertools.combinations(colors, 2):
                    for t1 in color_map[c1]:
                        for t2 in color_map[c2]:
                            _add_candidate([t1, t2, jokers[0]])
            if len(jokers) >= 2:
                for c1 in colors:
                    for t1 in color_map[c1]:
                        _add_candidate([t1, jokers[0], jokers[1]])

    # 2. Runs by color
    by_color: dict[str, dict[int, list[RummikubTile]]] = {}
    for t in non_jokers:
        by_color.setdefault(t.color, {}).setdefault(t.number, []).append(t)

    for num_map in by_color.values():
        present_nums = sorted(num_map.keys())
        # Pure runs (no jokers)
        for copy_idx in (0, 1):
            avail = [n for n in present_nums if len(num_map[n]) > copy_idx]
            if len(avail) < 3:
                continue
            i = 0
            while i < len(avail):
                j = i
                while j + 1 < len(avail) and avail[j + 1] == avail[j] + 1:
                    j += 1
                run_nums = avail[i : j + 1]
                if len(run_nums) >= 3:
                    # Add every contiguous sub-run of length >= 3
                    for a in range(len(run_nums)):
                        for b in range(a + 3, len(run_nums) + 1):
                            sub = [num_map[val][copy_idx] for val in run_nums[a:b]]
                            _add_candidate(sub)
                i = j + 1

        # Runs with 1 or 2 jokers
        if jokers and present_nums:
            max_j = len(jokers)
            for length in range(3, min(max_joker_run_len, MAX_NUMBER) + 1):
                for start in range(MIN_NUMBER, MAX_NUMBER - length + 2):
                    end = start + length - 1
                    present_in_win = [
                        num_map[v][0] for v in range(start, end + 1) if v in num_map
                    ]
                    missing = length - len(present_in_win)
                    if 1 <= missing <= max_j and len(present_in_win) >= 1:
                        # Avoid wasteful padding when a strictly shorter valid run uses fewer jokers
                        # unless missing == 1 (useful for 30-pt reach or dumping 2 tiles)
                        _add_candidate(present_in_win + jokers[:missing])

    candidates.sort(
        key=lambda ev: (
            len(ev.ordered_tiles),
            ev.points,
            -sum(1 for t in ev.ordered_tiles if t.is_joker),
        ),
        reverse=True,
    )
    return candidates


def _solve_disjoint_melds(
    tiles: Sequence[RummikubTile],
    *,
    min_points: int = 0,
    prefer_save_jokers: bool = True,
    max_nodes: int = 3500,
) -> list[MeldEvaluation]:
    """Exact backtracking branch-and-bound solver finding best disjoint melds from ``tiles``."""
    candidates = _generate_hand_candidate_melds(tiles, allow_jokers=True)
    if not candidates:
        return []

    cand_id_sets = [frozenset(t.id for t in c.ordered_tiles) for c in candidates]
    cand_jokers = [sum(1 for t in c.ordered_tiles if t.is_joker) for c in candidates]
    total_tiles = len(tiles)

    best_melds: list[MeldEvaluation] = []
    best_key: tuple[int, int, int, int] = (-1, -1, -1, -1)
    nodes = 0

    # Upper bound of remaining points from tile set
    tile_max_pts = sum(MAX_NUMBER if t.is_joker else t.number for t in tiles)

    def _score_key(
        chosen_tiles: int, chosen_pts: int, chosen_jokers: int
    ) -> tuple[int, int, int, int]:
        emptied = 1 if chosen_tiles == total_tiles else 0
        joker_term = -chosen_jokers if prefer_save_jokers else 0
        return (emptied, chosen_tiles, chosen_pts, joker_term)

    def _dfs(
        start_idx: int,
        used: frozenset[str],
        chosen: list[MeldEvaluation],
        chosen_pts: int,
        chosen_jokers: int,
    ) -> None:
        nonlocal best_melds, best_key, nodes
        if nodes >= max_nodes:
            return
        nodes += 1

        if chosen and chosen_pts >= min_points:
            key = _score_key(len(used), chosen_pts, chosen_jokers)
            if key > best_key:
                best_key = key
                best_melds = list(chosen)
                if key[0] == 1 and (not prefer_save_jokers or chosen_jokers == 0):
                    return

        rem_tiles = total_tiles - len(used)
        if rem_tiles < 3:
            return
        # Upper-bound prune when min_points > 0 and we haven't met it yet
        if chosen_pts + tile_max_pts < min_points:
            return
        if (
            best_key[0] == 1
            and len(used) + rem_tiles <= best_key[1]
            and not prefer_save_jokers
        ):
            # Already found a solution emptying the whole hand
            return

        for idx in range(start_idx, len(candidates)):
            if nodes >= max_nodes:
                break
            cset = cand_id_sets[idx]
            if not cset.isdisjoint(used):
                continue
            cand = candidates[idx]
            chosen.append(cand)
            _dfs(
                idx + 1,
                used | cset,
                chosen,
                chosen_pts + cand.points,
                chosen_jokers + cand_jokers[idx],
            )
            chosen.pop()

    _dfs(0, frozenset(), [], 0, 0)
    return best_melds


def _solve_exact_cover_subset(
    must_cover: Sequence[RummikubTile],
    optional_hand: Sequence[RummikubTile],
    *,
    max_nodes: int = 2500,
) -> tuple[list[MeldEvaluation], set[str]] | None:
    """Exact backtracking partition covering ALL ``must_cover`` tiles plus >=1 from ``optional_hand``."""
    all_tiles = list(must_cover) + list(optional_hand)
    if len(all_tiles) > 28 or not optional_hand:
        return None

    must_ids = frozenset(t.id for t in must_cover)
    hand_ids = frozenset(t.id for t in optional_hand)
    candidates = _generate_hand_candidate_melds(all_tiles, allow_jokers=True, max_joker_run_len=5)
    if not candidates:
        return None

    # Index candidates by tile ID so we can pick the most-constrained uncovered must_id
    cand_sets = [frozenset(t.id for t in c.ordered_tiles) for c in candidates]
    by_tile: dict[str, list[int]] = {t.id: [] for t in all_tiles}
    for idx, cset in enumerate(cand_sets):
        for tid in cset:
            by_tile[tid].append(idx)

    # Quick infeasibility check: every must_id must appear in >= 1 candidate
    for mid in must_ids:
        if not by_tile.get(mid):
            return None

    best_result: tuple[list[MeldEvaluation], set[str]] | None = None
    best_hand_used = 0
    nodes = 0

    def _dfs(
        used: frozenset[str],
        chosen: list[MeldEvaluation],
        hand_used_count: int,
    ) -> None:
        nonlocal best_result, best_hand_used, nodes
        if nodes >= max_nodes:
            return
        nodes += 1

        uncovered_must = must_ids - used
        if not uncovered_must:
            if hand_used_count > best_hand_used:
                best_hand_used = hand_used_count
                best_result = (list(chosen), set(used & hand_ids))
            return

        # Choose most constrained uncovered must-tile (MRV heuristic)
        pivot = min(
            uncovered_must,
            key=lambda tid: sum(1 for ci in by_tile[tid] if cand_sets[ci].isdisjoint(used)),
        )
        valid_options = [ci for ci in by_tile[pivot] if cand_sets[ci].isdisjoint(used)]
        if not valid_options:
            return

        # Prioritize candidates that consume more hand tiles
        valid_options.sort(
            key=lambda ci: (len(cand_sets[ci] & hand_ids), len(cand_sets[ci])),
            reverse=True,
        )
        for ci in valid_options:
            if nodes >= max_nodes:
                break
            cset = cand_sets[ci]
            chosen.append(candidates[ci])
            _dfs(
                used | cset,
                chosen,
                hand_used_count + len(cset & hand_ids),
            )
            chosen.pop()
            if best_hand_used == len(hand_ids):
                return

    _dfs(frozenset(), [], 0)
    return best_result


def _extract_borrowable_from_meld(
    ev: MeldEvaluation,
) -> list[tuple[RummikubTile, list[list[RummikubTile]]]]:
    """Return ``(borrowed_tile, remaining_valid_melds)`` for tiles safely removable from ``ev``."""
    tiles = list(ev.ordered_tiles)
    n = len(tiles)
    out: list[tuple[RummikubTile, list[list[RummikubTile]]]] = []
    if n < 4:
        return out

    if ev.kind == "group" and n == 4:
        for i in range(4):
            rem = tiles[:i] + tiles[i + 1 :]
            if validate_meld(rem).valid:
                out.append((tiles[i], [rem]))
        return out

    if ev.kind == "run":
        # Low end
        rem_low = tiles[1:]
        if validate_meld(rem_low).valid:
            out.append((tiles[0], [rem_low]))
        # High end
        rem_high = tiles[:-1]
        if validate_meld(rem_high).valid:
            out.append((tiles[-1], [rem_high]))
        # Middle splits (if run length >= 7, removing index i leaves [0:i] and [i+1:] both >= 3)
        if n >= 7:
            for i in range(3, n - 3):
                left = tiles[:i]
                right = tiles[i + 1 :]
                if validate_meld(left).valid and validate_meld(right).valid:
                    out.append((tiles[i], [left, right]))
    return out


class RummikubGame:
    """Server-authoritative 2–4 player Rummikub (拉密) engine."""

    GAME_TYPE: ClassVar[str] = "rummikub"
    GAME_KIND: ClassVar[str] = "multi"
    TITLE_ZH: ClassVar[str] = "拉密"
    MIN_PLAYERS: ClassVar[int] = 2
    MAX_PLAYERS: ClassVar[int] = 4
    DEFAULT_PLAYERS: ClassVar[int] = 2
    SUPPORTS_SOLO: ClassVar[bool] = False
    SUPPORTS_COOP: ClassVar[bool] = False

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]] | None = None,
        *,
        difficulty: str = "normal",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        del kwargs
        self.difficulty: str = normalize_difficulty(difficulty)
        self.mode: str = "multi"
        self.seed: int | None = seed
        self._rng: random.Random = random.Random(seed)

        self.seats: list[RummikubSeat] = _parse_seats(players)
        self._seat_by_id: dict[str, RummikubSeat] = {s.player_id: s for s in self.seats}

        bag = build_rummikub_bag()
        self._rng.shuffle(bag)
        self._all_tiles: dict[str, RummikubTile] = {t.id: t for t in bag}

        for seat in self.seats:
            dealt = [bag.pop() for _ in range(INITIAL_HAND_SIZE)]
            seat.hand = sort_hand_tiles(dealt)
            seat.has_melded = False
            seat.score = 0
            seat.last_action = ""

        self.pool: list[RummikubTile] = bag
        self.table_melds: list[MeldEvaluation] = []
        self.turn_index: int = 0
        self.consecutive_passes: int = 0

        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.events: list[dict[str, Any]] = []
        self.end_reason: str = ""

        first = self.seats[self.turn_index]
        self.status_text: str = f"牌局开始！轮到 {first.name} 出牌（首次破冰需纯手牌 ≥ 30 分）"
        push_event(
            self.events,
            "start",
            f"拉密开局（{len(self.seats)} 人局，每人 {INITIAL_HAND_SIZE} 张，牌池余 {len(self.pool)} 张）",
            limit=DEFAULT_EVENT_LIMIT,
        )

    # ------------------------------------------------------------------
    # V20MultiProtocol methods
    # ------------------------------------------------------------------

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        return self.seats[self.turn_index].player_id

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        cur = self.seats[self.turn_index]
        return [cur.player_id] if cur.is_ai else []

    def takeover_player_as_ai(self, pid: str) -> bool:
        seat = self._resolve_seat(pid)
        if seat is None:
            return False
        if not seat.is_ai:
            seat.is_ai = True
            push_event(
                self.events,
                "takeover",
                f"{seat.name} 已由 AI 接管",
                actor=seat.player_id,
                limit=DEFAULT_EVENT_LIMIT,
            )
        return True

    def _resolve_seat(self, pid: str) -> RummikubSeat | None:
        clean = str(pid or "").strip()
        if not clean:
            return None
        if clean in self._seat_by_id:
            return self._seat_by_id[clean]
        for seat in self.seats:
            if seat.visitor_number is not None and clean == f"h_{seat.visitor_number}":
                return seat
        return None

    # ------------------------------------------------------------------
    # Core Validation
    # ------------------------------------------------------------------

    def _validate_table_submission(
        self,
        seat: RummikubSeat,
        raw_table_melds: Any,
    ) -> tuple[list[MeldEvaluation], list[RummikubTile], int]:
        """Validate a full table layout submission.

        Returns ``(canonical_melds, played_hand_tiles, new_melds_points)``.
        Raises ``ValueError`` with clear Chinese feedback on any rule violation.
        """
        if not isinstance(raw_table_melds, Sequence) or isinstance(
            raw_table_melds, (str, bytes)
        ):
            raise ValueError("table_melds 必须为牌组列表")  # noqa: TRY004
        if not raw_table_melds:
            raise ValueError("桌面牌组不能为空，本回合至少须打出 1 张手牌")

        existing_map: dict[str, RummikubTile] = {
            t.id: t for ev in self.table_melds for t in ev.ordered_tiles
        }
        hand_map: dict[str, RummikubTile] = {t.id: t for t in seat.hand}

        submitted_evals: list[MeldEvaluation] = []
        seen_ids: set[str] = set()

        for m_idx, raw_meld in enumerate(raw_table_melds):
            if not isinstance(raw_meld, Sequence) or isinstance(raw_meld, (str, bytes)):
                raise ValueError(f"第 {m_idx + 1} 组牌格式无效")  # noqa: TRY004
            if len(raw_meld) < 3:
                raise ValueError(f"第 {m_idx + 1} 组牌不足 3 张")

            meld_tiles: list[RummikubTile] = []
            for raw_tid in raw_meld:
                if not isinstance(raw_tid, str) or not raw_tid.strip():
                    raise ValueError(f"第 {m_idx + 1} 组包含无效的牌 ID")
                tid = raw_tid.strip()
                if tid in seen_ids:
                    raise ValueError(f"牌 {tid} 在提交的桌面中重复出现")
                if tid in existing_map:
                    tile = existing_map[tid]
                elif tid in hand_map:
                    tile = hand_map[tid]
                else:
                    raise ValueError(f"无权使用不在手牌或桌面上的牌：{tid}")
                seen_ids.add(tid)
                meld_tiles.append(tile)

            ev = validate_meld(meld_tiles)
            if not ev.valid:
                raise ValueError(f"第 {m_idx + 1} 组牌不合法：{ev.reason}")
            submitted_evals.append(ev)

        missing_table = set(existing_map.keys()) - seen_ids
        if missing_table:
            raise ValueError(
                f"不能回收桌面已有牌（缺少 {len(missing_table)} 张原有桌面牌）"
            )

        played_ids = seen_ids - set(existing_map.keys())
        if not played_ids:
            raise ValueError("本回合至少需要从手牌打出 1 张牌")

        played_tiles = [hand_map[tid] for tid in played_ids]

        # Initial meld ("破冰") check: must NOT touch existing table melds, and new melds >= 30 pts
        if not seat.has_melded:
            existing_meld_counts: Counter[frozenset[str]] = Counter(
                frozenset(t.id for t in ev.ordered_tiles) for ev in self.table_melds
            )
            new_hand_points = 0
            for ev in submitted_evals:
                mset = frozenset(t.id for t in ev.ordered_tiles)
                has_existing = any(tid in existing_map for tid in mset)
                has_hand = any(tid in hand_map for tid in mset)
                if has_existing and has_hand:
                    raise ValueError(
                        "首次破冰前不能利用或拆改桌面已有牌组，必须纯手牌出牌且总分 ≥ 30"
                    )
                if has_existing:
                    if existing_meld_counts[mset] <= 0:
                        raise ValueError("首次破冰前不能拆改桌面已有牌组")
                    existing_meld_counts[mset] -= 1
                else:
                    new_hand_points += ev.points

            if any(cnt > 0 for cnt in existing_meld_counts.values()):
                raise ValueError("首次破冰前不能拆改桌面已有牌组")

            if new_hand_points < INITIAL_MELD_MIN_POINTS:
                raise ValueError(
                    f"首次破冰总分须 ≥ {INITIAL_MELD_MIN_POINTS} 分，当前仅 {new_hand_points} 分"
                )
            return submitted_evals, played_tiles, new_hand_points

        total_played_pts = sum(t.number for t in played_tiles)
        return submitted_evals, played_tiles, total_played_pts

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004
        action = str(payload.get("action") or "").strip().lower()
        if not action:
            raise ValueError("缺少 action 字段")

        seat = self._resolve_seat(actor_id)
        if seat is None:
            raise ValueError(f"未知玩家：{actor_id}")

        if self.finished:
            raise ValueError("对局已结束")

        if action == "resign":
            return self._handle_resign(seat)

        current_seat = self.seats[self.turn_index]
        if seat.player_id != current_seat.player_id:
            raise ValueError(f"当前轮到 {current_seat.name} 行动，尚不能操作")

        if action == "auto_hint":
            suggestion, summary = self.compute_hint(seat.player_id)
            return {
                "ok": True,
                "action": "auto_hint",
                "hint": suggestion,
                "summary": summary,
            }

        if action == "submit_table":
            return self._handle_submit_table(seat, payload.get("table_melds"))

        if action == "play_meld":
            return self._handle_play_meld(seat, payload)

        if action == "add_to_meld":
            return self._handle_add_to_meld(seat, payload)

        if action in {"draw", "pass"}:
            return self._handle_draw(seat)

        raise ValueError(f"不支持的拉密操作：{action}")

    def _commit_table_play(
        self,
        seat: RummikubSeat,
        new_table_melds: list[MeldEvaluation],
        played_tiles: list[RummikubTile],
        *,
        action_name: str,
        meld_points: int,
    ) -> dict[str, Any]:
        was_initial = not seat.has_melded
        played_ids = {t.id for t in played_tiles}
        seat.hand = [t for t in seat.hand if t.id not in played_ids]
        seat.has_melded = True
        self.table_melds = new_table_melds
        self.consecutive_passes = 0
        self.move_count += 1

        if was_initial:
            desc = f"{seat.name} 完成破冰（{meld_points} 分），打出 {len(played_tiles)} 张牌"
        elif action_name == "submit_table":
            desc = f"{seat.name} 拆牌重组并打出 {len(played_tiles)} 张牌"
        elif action_name == "add_to_meld":
            desc = f"{seat.name} 补牌 {len(played_tiles)} 张到桌面牌组"
        else:
            desc = f"{seat.name} 打出新牌组（{len(played_tiles)} 张）"
        seat.last_action = desc

        push_event(
            self.events,
            "initial_meld" if was_initial else action_name,
            desc,
            actor=seat.player_id,
            played_count=len(played_tiles),
            initial_meld=was_initial,
            limit=DEFAULT_EVENT_LIMIT,
        )

        if not seat.hand:
            self._finish_rack_empty(seat)
            return {
                "ok": True,
                "action": action_name,
                "played_count": len(played_tiles),
                "initial_meld": was_initial,
                "finished": True,
                "winner": self.winner,
            }

        self._advance_turn()
        return {
            "ok": True,
            "action": action_name,
            "played_count": len(played_tiles),
            "initial_meld": was_initial,
            "finished": False,
        }

    def _handle_submit_table(
        self, seat: RummikubSeat, raw_table_melds: Any
    ) -> dict[str, Any]:
        evals, played_tiles, pts = self._validate_table_submission(
            seat, raw_table_melds
        )
        return self._commit_table_play(
            seat, evals, played_tiles, action_name="submit_table", meld_points=pts
        )

    def _handle_play_meld(
        self, seat: RummikubSeat, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        raw_melds = payload.get("melds")
        raw_tile_ids = payload.get("tile_ids")
        new_melds_raw: list[list[str]] = []
        if raw_melds is not None:
            if not isinstance(raw_melds, Sequence) or isinstance(raw_melds, (str, bytes)):
                raise ValueError("melds 必须为牌组列表")
            for m in raw_melds:
                if not isinstance(m, Sequence) or isinstance(m, (str, bytes)):
                    raise ValueError("melds 中包含无效牌组")  # noqa: TRY004
                new_melds_raw.append([str(x) for x in m])
        elif raw_tile_ids is not None:
            if not isinstance(raw_tile_ids, Sequence) or isinstance(
                raw_tile_ids, (str, bytes)
            ):
                raise ValueError("tile_ids 必须为牌 ID 列表")
            new_melds_raw.append([str(x) for x in raw_tile_ids])
        else:
            raise ValueError("play_meld 需要提供 tile_ids 或 melds")

        if not new_melds_raw:
            raise ValueError("至少需要打出 1 组牌")

        combined_table = [
            [t.id for t in ev.ordered_tiles] for ev in self.table_melds
        ] + new_melds_raw
        evals, played_tiles, pts = self._validate_table_submission(seat, combined_table)
        return self._commit_table_play(
            seat, evals, played_tiles, action_name="play_meld", meld_points=pts
        )

    def _handle_add_to_meld(
        self, seat: RummikubSeat, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not seat.has_melded:
            raise ValueError("首次破冰前不能向桌面牌组补牌，请先纯手牌打出 ≥ 30 分")
        meld_index = payload.get("meld_index")
        if not is_strict_int(meld_index) or not (0 <= int(meld_index) < len(self.table_melds)):
            raise ValueError("meld_index 超出桌面牌组范围")
        raw_tile_ids = payload.get("tile_ids")
        if not isinstance(raw_tile_ids, Sequence) or isinstance(
            raw_tile_ids, (str, bytes)
        ) or not raw_tile_ids:
            raise ValueError("tile_ids 必须为非空列表")

        idx = int(meld_index)
        new_table_raw = [
            [t.id for t in ev.ordered_tiles] for ev in self.table_melds
        ]
        new_table_raw[idx] = new_table_raw[idx] + [str(x) for x in raw_tile_ids]
        evals, played_tiles, pts = self._validate_table_submission(seat, new_table_raw)
        return self._commit_table_play(
            seat, evals, played_tiles, action_name="add_to_meld", meld_points=pts
        )

    def _handle_draw(self, seat: RummikubSeat) -> dict[str, Any]:
        self.move_count += 1
        if self.pool:
            drawn = self.pool.pop()
            seat.hand = sort_hand_tiles([*seat.hand, drawn])
            self.consecutive_passes = 0
            desc = f"{seat.name} 从牌池摸了 1 张牌（牌池余 {len(self.pool)} 张）"
            seat.last_action = "摸牌 1 张"
            push_event(
                self.events,
                "draw",
                desc,
                actor=seat.player_id,
                pool_count=len(self.pool),
                limit=DEFAULT_EVENT_LIMIT,
            )
            self._advance_turn()
            return {
                "ok": True,
                "action": "draw",
                "drew_tile": True,
                "pool_count": len(self.pool),
                "finished": False,
            }

        # Pool is empty -> pass
        self.consecutive_passes += 1
        desc = f"{seat.name} 跳过回合（牌池已空，连续跳过 {self.consecutive_passes}/{len(self.seats)}）"
        seat.last_action = "牌池已空 · 跳过"
        push_event(
            self.events,
            "pass",
            desc,
            actor=seat.player_id,
            consecutive_passes=self.consecutive_passes,
            limit=DEFAULT_EVENT_LIMIT,
        )
        if self.consecutive_passes >= len(self.seats):
            self._finish_stalemate()
            return {
                "ok": True,
                "action": "pass",
                "drew_tile": False,
                "finished": True,
                "winner": self.winner,
            }

        self._advance_turn()
        return {
            "ok": True,
            "action": "pass",
            "drew_tile": False,
            "finished": False,
        }

    def _handle_resign(self, seat: RummikubSeat) -> dict[str, Any]:
        self.move_count += 1
        self.finished = True
        self.phase = "finished"
        self.end_reason = "resign"
        others = [s for s in self.seats if s.player_id != seat.player_id]
        for s in self.seats:
            s.score = -sum(t.penalty_value for t in s.hand)
        seat.score = -999
        best_score = max(s.score for s in others)
        winners = [s.player_id for s in others if s.score == best_score]
        self.winner_ids = winners
        self.winner = winners[0] if len(winners) == 1 else "draw"
        winner_names = "、".join(self._seat_by_id[w].name for w in winners)
        self.status_text = f"{seat.name} 认输，{winner_names} 获胜！"
        push_event(
            self.events,
            "resign",
            self.status_text,
            actor=seat.player_id,
            limit=DEFAULT_EVENT_LIMIT,
        )
        return {
            "ok": True,
            "action": "resign",
            "finished": True,
            "winner": self.winner,
        }

    def _advance_turn(self) -> None:
        self.turn_index = (self.turn_index + 1) % len(self.seats)
        nxt = self.seats[self.turn_index]
        tip = (
            "可自由拆牌重组或补牌"
            if nxt.has_melded
            else f"尚未破冰（需纯手牌 ≥ {INITIAL_MELD_MIN_POINTS} 分）"
        )
        self.status_text = f"轮到 {nxt.name} 出牌（{tip}）"

    def _finish_rack_empty(self, winner_seat: RummikubSeat) -> None:
        self.finished = True
        self.phase = "finished"
        self.end_reason = "rack_empty"
        total_penalty = 0
        for s in self.seats:
            if s.player_id == winner_seat.player_id:
                continue
            pen = sum(t.penalty_value for t in s.hand)
            s.score = -pen
            total_penalty += pen
        winner_seat.score = total_penalty
        self.winner = winner_seat.player_id
        self.winner_ids = [winner_seat.player_id]
        self.status_text = (
            f"{winner_seat.name} 率先清空手牌获胜！（得分 +{winner_seat.score}）"
        )
        push_event(
            self.events,
            "finish",
            self.status_text,
            actor=winner_seat.player_id,
            reason="rack_empty",
            limit=DEFAULT_EVENT_LIMIT,
        )

    def _finish_stalemate(self) -> None:
        self.finished = True
        self.phase = "finished"
        self.end_reason = "pool_exhausted"
        for s in self.seats:
            s.score = -sum(t.penalty_value for t in s.hand)
        best_score = max(s.score for s in self.seats)
        winners = [s.player_id for s in self.seats if s.score == best_score]
        self.winner_ids = winners
        if len(winners) == 1:
            self.winner = winners[0]
            w_name = self._seat_by_id[winners[0]].name
            self.status_text = (
                f"牌池耗尽全员跳过！{w_name} 剩余点数最少获胜（{best_score} 分）"
            )
        else:
            self.winner = "draw"
            names = "、".join(self._seat_by_id[w].name for w in winners)
            self.status_text = f"牌池耗尽全员跳过！{names} 同分平局（{best_score} 分）"
        push_event(
            self.events,
            "finish",
            self.status_text,
            reason="pool_exhausted",
            limit=DEFAULT_EVENT_LIMIT,
        )

    # ------------------------------------------------------------------
    # Solver & AI
    # ------------------------------------------------------------------

    def _solve_turn_for_seat(
        self, seat: RummikubSeat, *, difficulty: str
    ) -> tuple[dict[str, Any], str]:
        """Compute a legal action payload + Chinese explanation for ``seat``."""
        if not seat.has_melded:
            max_nodes = 1200 if difficulty == "easy" else (3000 if difficulty == "normal" else 5000)
            chosen = _solve_disjoint_melds(
                seat.hand,
                min_points=INITIAL_MELD_MIN_POINTS,
                prefer_save_jokers=(difficulty != "easy"),
                max_nodes=max_nodes,
            )
            if not chosen:
                return (
                    {"action": "draw"},
                    "当前手牌尚不足以凑齐 ≥ 30 分破冰，建议摸牌",
                )
            total_pts = sum(ev.points for ev in chosen)
            if len(chosen) == 1:
                tids = [t.id for t in chosen[0].ordered_tiles]
                return (
                    {"action": "play_meld", "tile_ids": tids},
                    f"可纯手牌破冰（{total_pts} 分，1 组 {len(tids)} 张）",
                )
            melds_ids = [[t.id for t in ev.ordered_tiles] for ev in chosen]
            return (
                {"action": "play_meld", "melds": melds_ids},
                f"可纯手牌破冰（{total_pts} 分，共 {len(melds_ids)} 组）",
            )

        # Already melded: run multi-pass extension + rearrangement solver
        work_table: list[MeldEvaluation] = list(self.table_melds)
        work_hand: list[RummikubTile] = list(seat.hand)
        rearranged = False
        initial_hand_len = len(work_hand)

        for _ in range(10):
            if not work_hand:
                break
            progressed = False

            # Pass 1: Play pure new melds from hand
            hand_melds = _solve_disjoint_melds(
                work_hand,
                min_points=0,
                prefer_save_jokers=(difficulty != "easy"),
                max_nodes=1000 if difficulty == "easy" else 2500,
            )
            if hand_melds:
                # On easy difficulty, occasionally play only the first meld
                selected = hand_melds[:1] if difficulty == "easy" else hand_melds
                used_ids = {t.id for ev in selected for t in ev.ordered_tiles}
                work_table.extend(selected)
                work_hand = [t for t in work_hand if t.id not in used_ids]
                progressed = True
                if not work_hand or difficulty == "easy":
                    break

            # Pass 2: Direct single-tile (or pair) extensions onto existing table melds
            ext_changed = True
            while ext_changed and work_hand:
                ext_changed = False
                for tile in list(work_hand):
                    if tile.is_joker and len(work_hand) > 2 and difficulty == "hard":
                        continue
                    best_idx = -1
                    best_ev: MeldEvaluation | None = None
                    for m_idx, ev in enumerate(work_table):
                        cand = validate_meld([*ev.ordered_tiles, tile])
                        if cand.valid:
                            best_idx = m_idx
                            best_ev = cand
                            break
                    if best_idx >= 0 and best_ev is not None:
                        work_table[best_idx] = best_ev
                        work_hand = [t for t in work_hand if t.id != tile.id]
                        progressed = True
                        ext_changed = True
                        break

            if not work_hand or difficulty == "easy":
                if progressed:
                    continue
                break

            # Pass 3: Run splitting (insert duplicate number into a run & split into 2 runs >= 3)
            split_done = False
            for tile in list(work_hand):
                if tile.is_joker:
                    continue
                for m_idx, ev in enumerate(work_table):
                    if ev.kind != "run" or len(ev.ordered_tiles) < 5:
                        continue
                    run_color = ev.assigned_slots[0][0]
                    if tile.color != run_color:
                        continue
                    # Find slot with matching number inside the run
                    match_pos = -1
                    for pos, (_, num) in enumerate(ev.assigned_slots):
                        if num == tile.number:
                            match_pos = pos
                            break
                    if match_pos < 2 or len(ev.ordered_tiles) - match_pos < 3:
                        continue
                    left_tiles = list(ev.ordered_tiles[: match_pos + 1])
                    right_tiles = [tile, *ev.ordered_tiles[match_pos + 1 :]]
                    left_ev = validate_meld(left_tiles)
                    right_ev = validate_meld(right_tiles)
                    if left_ev.valid and right_ev.valid:
                        work_table[m_idx : m_idx + 1] = [left_ev, right_ev]
                        work_hand = [t for t in work_hand if t.id != tile.id]
                        rearranged = True
                        progressed = True
                        split_done = True
                        break
                if split_done:
                    break
            if split_done:
                continue

            # Pass 4: Joker reclamation (substitute exact tile from hand -> free joker -> form new meld)
            joker_done = False
            for m_idx, ev in enumerate(work_table):
                for pos, (tile_in_meld, (ac, an)) in enumerate(
                    zip(ev.ordered_tiles, ev.assigned_slots)
                ):
                    if not tile_in_meld.is_joker:
                        continue
                    repl = next(
                        (
                            t
                            for t in work_hand
                            if not t.is_joker and t.color == ac and t.number == an
                        ),
                        None,
                    )
                    if repl is None:
                        continue
                    rem_hand = [t for t in work_hand if t.id != repl.id]
                    # Freed joker MUST be played immediately with remaining hand tiles
                    sub_melds = _solve_disjoint_melds(
                        [*rem_hand, tile_in_meld],
                        min_points=0,
                        prefer_save_jokers=False,
                        max_nodes=800,
                    )
                    joker_used = any(
                        any(t.id == tile_in_meld.id for t in sm.ordered_tiles)
                        for sm in sub_melds
                    )
                    if joker_used:
                        updated_tiles = list(ev.ordered_tiles)
                        updated_tiles[pos] = repl
                        updated_ev = validate_meld(updated_tiles)
                        if updated_ev.valid:
                            used_ids = {
                                t.id for sm in sub_melds for t in sm.ordered_tiles
                            }
                            work_table[m_idx] = updated_ev
                            work_table.extend(sub_melds)
                            work_hand = [t for t in rem_hand if t.id not in used_ids]
                            rearranged = True
                            progressed = True
                            joker_done = True
                            break
                if joker_done:
                    break
            if joker_done:
                continue

            # Pass 5: Borrow 1 surplus tile (or 2 on hard) from table melds to combine with hand tiles
            borrow_done = False
            borrowables: list[tuple[int, RummikubTile, list[list[RummikubTile]]]] = []
            for m_idx, ev in enumerate(work_table):
                for b_tile, rem_melds in _extract_borrowable_from_meld(ev):
                    borrowables.append((m_idx, b_tile, rem_melds))

            for m_idx, b_tile, rem_melds in borrowables:
                combo_melds = _solve_disjoint_melds(
                    [*work_hand, b_tile],
                    min_points=0,
                    prefer_save_jokers=(difficulty == "hard"),
                    max_nodes=600,
                )
                uses_borrowed = any(
                    any(t.id == b_tile.id for t in cm.ordered_tiles) for cm in combo_melds
                )
                used_hand_ids = {
                    t.id
                    for cm in combo_melds
                    for t in cm.ordered_tiles
                    if t.id != b_tile.id
                }
                if uses_borrowed and used_hand_ids:
                    rem_evals = [validate_meld(rm) for rm in rem_melds]
                    if all(re.valid for re in rem_evals):
                        work_table[m_idx : m_idx + 1] = rem_evals
                        work_table.extend(combo_melds)
                        work_hand = [t for t in work_hand if t.id not in used_hand_ids]
                        rearranged = True
                        progressed = True
                        borrow_done = True
                        break
            if borrow_done:
                continue

            # Pass 6 (hard): Focused exact-cover backtracking rearrangement on overlapping table melds
            if difficulty == "hard" and work_table and work_hand:
                cover_done = False
                for seed_tile in sorted(work_hand, key=lambda t: t.penalty_value, reverse=True):
                    if seed_tile.is_joker:
                        continue
                    rel_indices = [
                        idx
                        for idx, ev in enumerate(work_table)
                        if any(
                            (not t.is_joker)
                            and (
                                t.number == seed_tile.number
                                or (
                                    t.color == seed_tile.color
                                    and abs(t.number - seed_tile.number) <= 2
                                )
                            )
                            for t in ev.ordered_tiles
                        )
                    ]
                    if not rel_indices:
                        continue
                    # Cap subset size so exact cover stays instantaneous
                    selected_indices: list[int] = []
                    must_tiles: list[RummikubTile] = []
                    for idx in rel_indices:
                        if len(must_tiles) + len(work_table[idx].ordered_tiles) <= 18:
                            selected_indices.append(idx)
                            must_tiles.extend(work_table[idx].ordered_tiles)
                    if not selected_indices:
                        continue
                    opt_hand = [
                        t
                        for t in work_hand
                        if t.id == seed_tile.id
                        or t.is_joker
                        or t.number == seed_tile.number
                        or t.color == seed_tile.color
                    ][:8]
                    solved = _solve_exact_cover_subset(
                        must_tiles, opt_hand, max_nodes=2000
                    )
                    if solved is not None:
                        new_sub_melds, consumed_hand_ids = solved
                        if consumed_hand_ids:
                            sel_set = set(selected_indices)
                            untouched = [
                                ev for i, ev in enumerate(work_table) if i not in sel_set
                            ]
                            work_table = untouched + new_sub_melds
                            work_hand = [
                                t for t in work_hand if t.id not in consumed_hand_ids
                            ]
                            rearranged = True
                            progressed = True
                            cover_done = True
                            break
                if cover_done:
                    continue

            if not progressed:
                break

        dumped = initial_hand_len - len(work_hand)
        if dumped <= 0:
            return ({"action": "draw"}, "当前无可出牌或重组方案，建议摸牌")

        candidate_raw = [[t.id for t in ev.ordered_tiles] for ev in work_table]
        # Verify strictly through the exact same rule validator!
        try:
            self._validate_table_submission(seat, candidate_raw)
        except ValueError:
            return ({"action": "draw"}, "当前无可出牌方案，建议摸牌")

        mode_note = "拆牌重组并" if rearranged else ""
        return (
            {"action": "submit_table", "table_melds": candidate_raw},
            f"可{mode_note}打出 {dumped} 张手牌",
        )

    def compute_hint(self, player_id: str) -> tuple[dict[str, Any], str]:
        seat = self._resolve_seat(player_id)
        if seat is None:
            raise ValueError(f"未知玩家：{player_id}")
        return self._solve_turn_for_seat(seat, difficulty="hard")

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None:
        if self.finished:
            return None
        cur = self.seats[self.turn_index]
        if not cur.is_ai:
            return None
        if ai_id is not None and cur.player_id != str(ai_id).strip():
            return None

        action_payload, _ = self._solve_turn_for_seat(cur, difficulty=self.difficulty)
        try:
            res = self.apply_action(cur.player_id, action_payload)
        except ValueError:
            res = self.apply_action(cur.player_id, {"action": "draw"})
        res["actor_id"] = cur.player_id
        return res

    # ------------------------------------------------------------------
    # Serialization & Result Summary (STRICT ZERO-LEAK)
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        viewer = self._resolve_seat(viewer_id) if viewer_id else None
        cur_id = self.current_turn_player_id()

        players_pub: list[dict[str, Any]] = []
        for idx, seat in enumerate(self.seats):
            entry: dict[str, Any] = {
                "id": seat.player_id,
                "seat_id": seat.player_id,
                "seat_index": idx,
                "visitor_number": seat.visitor_number,
                "name": seat.name,
                "is_ai": seat.is_ai,
                "persona": seat.persona,
                "hand_count": len(seat.hand),
                "has_melded": seat.has_melded,
                "score": seat.score,
                "last_action": seat.last_action,
                "is_turn": (not self.finished and seat.player_id == cur_id),
            }
            if self.finished:
                entry["hand"] = [t.as_dict() for t in seat.hand]
                entry["remaining_penalty"] = sum(t.penalty_value for t in seat.hand)
            players_pub.append(entry)

        my_hand: list[dict[str, Any]] = []
        my_has_melded = False
        my_seat_id = ""
        is_my_turn = False
        if viewer is not None:
            my_hand = [t.as_dict() for t in viewer.hand]
            my_has_melded = viewer.has_melded
            my_seat_id = viewer.player_id
            is_my_turn = (not self.finished) and (viewer.player_id == cur_id)

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "end_reason": self.end_reason,
            "current_turn_player_id": cur_id,
            "turn_index": self.turn_index,
            "pool_count": len(self.pool),
            "consecutive_passes": self.consecutive_passes,
            "initial_meld_min_points": INITIAL_MELD_MIN_POINTS,
            "table_melds": [
                ev.as_dict(idx) for idx, ev in enumerate(self.table_melds)
            ],
            "players": players_pub,
            "viewer_id": my_seat_id,
            "my_seat_id": my_seat_id,
            "my_hand": my_hand,
            "my_has_melded": my_has_melded,
            "is_my_turn": is_my_turn,
            "events": list(self.events),
        }

    def get_result_summary(self) -> dict[str, Any]:
        rankings = sorted(
            (
                {
                    "player_id": s.player_id,
                    "name": s.name,
                    "is_ai": s.is_ai,
                    "score": s.score,
                    "remaining_tiles": len(s.hand),
                    "remaining_penalty": sum(t.penalty_value for t in s.hand),
                }
                for s in self.seats
            ),
            key=lambda r: (r["score"], -r["remaining_tiles"]),
            reverse=True,
        )
        return {
            "game_type": self.GAME_TYPE,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "end_reason": self.end_reason,
            "move_count": self.move_count,
            "scores": {s.player_id: s.score for s in self.seats},
            "rankings": rankings,
            "status_text": self.status_text,
        }
