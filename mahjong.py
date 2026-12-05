from __future__ import annotations

import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Literal

MahjongSuit = Literal["m", "p", "s", "z"]
MahjongPhase = Literal["playing", "claim", "finished"]
MeldKind = Literal["chi", "pon", "kan"]
SeatWind = Literal["东", "南", "西", "北"]

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 2
MAX_EVENTS = 120
STARTING_SCORE = 25000

SEAT_WINDS: tuple[SeatWind, ...] = ("东", "南", "西", "北")
WIND_TO_IDX: dict[str, int] = {"东": 27, "南": 28, "西": 29, "北": 30}
DRAGON_NAMES: tuple[tuple[int, str], ...] = (
    (31, "红中"),
    (32, "发财"),
    (33, "白板"),
)

_NUM_ZH: tuple[str, ...] = ("一", "二", "三", "四", "五", "六", "七", "八", "九")
_HONOR_SPEC: tuple[tuple[str, str], ...] = (
    ("E", "东风"),
    ("S", "南风"),
    ("W", "西风"),
    ("N", "北风"),
    ("Z", "红中"),
    ("F", "发财"),
    ("B", "白板"),
)

# Canonical 0..33 tile metadata
TILE_CODES: tuple[str, ...] = (
    tuple(f"{n}m" for n in range(1, 10))
    + tuple(f"{n}p" for n in range(1, 10))
    + tuple(f"{n}s" for n in range(1, 10))
    + tuple(code for code, _ in _HONOR_SPEC)
)
CODE_TO_IDX: dict[str, int] = {code: idx for idx, code in enumerate(TILE_CODES)}
IDX_TO_LABEL: dict[int, str] = {
    **{i: f"{_NUM_ZH[i]}万" for i in range(9)},
    **{9 + i: f"{_NUM_ZH[i]}筒" for i in range(9)},
    **{18 + i: f"{_NUM_ZH[i]}条" for i in range(9)},
    **{27 + i: label for i, (_, label) in enumerate(_HONOR_SPEC)},
}
IDX_TO_SUIT: dict[int, MahjongSuit] = {
    **{i: "m" for i in range(9)},
    **{9 + i: "p" for i in range(9)},
    **{18 + i: "s" for i in range(9)},
    **{27 + i: "z" for i in range(7)},
}

POOL_2P_INDICES: tuple[int, ...] = tuple(range(0, 18)) + tuple(range(27, 34))
POOL_FULL_INDICES: tuple[int, ...] = tuple(range(0, 34))


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _dora_from_indicator_idx(indicator_idx: int) -> int:
    if indicator_idx < 27:
        base = (indicator_idx // 9) * 9
        return base + ((indicator_idx % 9) + 1) % 9
    if indicator_idx <= 30:
        return 27 + ((indicator_idx - 27 + 1) % 4)
    return 31 + ((indicator_idx - 31 + 1) % 3)


def _points_for_han(total_han: int) -> int:
    if total_han <= 1:
        return 1000
    if total_han == 2:
        return 2000
    if total_han == 3:
        return 4000
    if total_han == 4:
        return 6000
    if total_han == 5:
        return 8000
    if total_han <= 7:
        return 12000
    if total_han <= 10:
        return 16000
    if total_han <= 12:
        return 24000
    return 32000


@dataclass(frozen=True, slots=True)
class MahjongTile:
    """One immutable tile in the Starlight Mahjong pool."""

    id: str
    code: str
    label: str
    suit: MahjongSuit
    index: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "suit": self.suit,
        }


def build_mahjong_wall(player_count: int) -> tuple[list[MahjongTile], tuple[int, ...]]:
    """Build 100-tile fast pool for 2p (Manzu+Pinzu+Honors) or 136-tile pool for 3–4p."""
    pool_indices = POOL_2P_INDICES if player_count == 2 else POOL_FULL_INDICES
    wall: list[MahjongTile] = []
    for idx in pool_indices:
        code = TILE_CODES[idx]
        label = IDX_TO_LABEL[idx]
        suit = IDX_TO_SUIT[idx]
        for copy in range(4):
            wall.append(
                MahjongTile(
                    id=f"{code}_{copy}",
                    code=code,
                    label=label,
                    suit=suit,
                    index=idx,
                )
            )
    return wall, pool_indices


def sort_tiles(tiles: Sequence[MahjongTile]) -> list[MahjongTile]:
    return sorted(tiles, key=lambda t: (t.index, t.id))


@dataclass(slots=True)
class MahjongMeld:
    """One declared meld (chi, pon, or kan)."""

    meld_type: MeldKind
    tiles: list[MahjongTile]
    closed: bool = False

    @property
    def base_idx(self) -> int:
        return min(t.index for t in self.tiles)

    @property
    def kind_for_scoring(self) -> str:
        if self.meld_type == "chi":
            return "seq"
        if self.meld_type == "pon":
            return "tri"
        return "kan"

    def as_dict(self) -> dict[str, Any]:
        return {
            "type": self.meld_type,
            "tiles": [t.as_dict() for t in sort_tiles(self.tiles)],
        }


# ------------------------------------------------------------------
# Fast Exact Hand Decomposition, Tenpai & Shanten Algorithms
# ------------------------------------------------------------------


def _counts_from_tiles(tiles: Sequence[MahjongTile]) -> list[int]:
    counts = [0] * 34
    for tile in tiles:
        counts[tile.index] += 1
    return counts


def _decompose_melds_recursive(
    counts: list[int],
    needed: int,
    acc: list[tuple[str, int]],
    out: list[tuple[tuple[str, int], ...]],
) -> None:
    if needed == 0:
        if all(c == 0 for c in counts):
            out.append(tuple(acc))
        return

    first = -1
    for i in range(34):
        if counts[i] > 0:
            first = i
            break
    if first < 0:
        return

    # Option 1: Triplet at first
    if counts[first] >= 3:
        counts[first] -= 3
        acc.append(("tri", first))
        _decompose_melds_recursive(counts, needed - 1, acc, out)
        acc.pop()
        counts[first] += 3

    # Option 2: Sequence starting at first (only suited tiles 1..7)
    if (
        first < 27
        and (first % 9) <= 6
        and counts[first + 1] >= 1
        and counts[first + 2] >= 1
    ):
        counts[first] -= 1
        counts[first + 1] -= 1
        counts[first + 2] -= 1
        acc.append(("seq", first))
        _decompose_melds_recursive(counts, needed - 1, acc, out)
        acc.pop()
        counts[first] += 1
        counts[first + 1] += 1
        counts[first + 2] += 1


def decompose_standard_hand(
    counts: list[int], open_meld_count: int
) -> list[tuple[int, tuple[tuple[str, int], ...]]]:
    """Return all valid (pair_idx, concealed_melds) decompositions for a winning hand."""
    needed_melds = 4 - open_meld_count
    expected_tiles = needed_melds * 3 + 2
    if needed_melds < 0 or sum(counts) != expected_tiles:
        return []

    work = list(counts)
    results: list[tuple[int, tuple[tuple[str, int], ...]]] = []
    for pair_idx in range(34):
        if work[pair_idx] >= 2:
            work[pair_idx] -= 2
            melds_found: list[tuple[tuple[str, int], ...]] = []
            _decompose_melds_recursive(work, needed_melds, [], melds_found)
            for melds in melds_found:
                results.append((pair_idx, melds))
            work[pair_idx] += 2
    return results


def is_seven_pairs(counts: list[int], open_meld_count: int) -> bool:
    """Return True if a closed 14-tile hand consists of 7 distinct pairs."""
    if open_meld_count != 0 or sum(counts) != 14:
        return False
    return sum(1 for c in counts if c == 2) == 7


def is_winning_hand(counts: list[int], open_meld_count: int) -> bool:
    if is_seven_pairs(counts, open_meld_count):
        return True
    return bool(decompose_standard_hand(counts, open_meld_count))


def compute_tenpai_waits_from_counts(
    counts: list[int],
    open_meld_count: int,
    pool_indices: Sequence[int],
) -> list[str]:
    """Return sorted waiting tile codes for a concealed hand of size 13 - 3*open_melds."""
    expected = (4 - open_meld_count) * 3 + 1
    if sum(counts) != expected:
        return []
    work = list(counts)
    waits: list[str] = []
    for idx in pool_indices:
        if work[idx] >= 4:
            continue
        work[idx] += 1
        if is_winning_hand(work, open_meld_count):
            waits.append(TILE_CODES[idx])
        work[idx] -= 1
    return waits


@lru_cache(maxsize=65536)
def _suit_melds_taatsu(suit_counts: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    """Return Pareto-optimal (melds, taatsu) pairs extractable from one 9-rank suit."""
    first = -1
    for i in range(9):
        if suit_counts[i] > 0:
            first = i
            break
    if first < 0:
        return ((0, 0),)

    best_by_melds: dict[int, int] = {}

    def _merge(sub: tuple[tuple[int, int], ...], dm: int, dt: int) -> None:
        for m, t in sub:
            nm = m + dm
            nt = t + dt
            if nt > best_by_melds.get(nm, -1):
                best_by_melds[nm] = nt

    arr = list(suit_counts)
    c = arr[first]

    # 1. Triplet
    if c >= 3:
        arr[first] -= 3
        _merge(_suit_melds_taatsu(tuple(arr)), 1, 0)
        arr[first] += 3

    # 2. Sequence
    if first <= 6 and arr[first + 1] >= 1 and arr[first + 2] >= 1:
        arr[first] -= 1
        arr[first + 1] -= 1
        arr[first + 2] -= 1
        _merge(_suit_melds_taatsu(tuple(arr)), 1, 0)
        arr[first] += 1
        arr[first + 1] += 1
        arr[first + 2] += 1

    # 3. Pair taatsu
    if c >= 2:
        arr[first] -= 2
        _merge(_suit_melds_taatsu(tuple(arr)), 0, 1)
        arr[first] += 2

    # 4. Adjacent taatsu (ryanmen / penchan)
    if first <= 7 and arr[first + 1] >= 1:
        arr[first] -= 1
        arr[first + 1] -= 1
        _merge(_suit_melds_taatsu(tuple(arr)), 0, 1)
        arr[first] += 1
        arr[first + 1] += 1

    # 5. Gap taatsu (kanchan)
    if first <= 6 and arr[first + 2] >= 1:
        arr[first] -= 1
        arr[first + 2] -= 1
        _merge(_suit_melds_taatsu(tuple(arr)), 0, 1)
        arr[first] += 1
        arr[first + 2] += 1

    # 6. Drop remaining copies of first as isolated tiles
    saved = arr[first]
    arr[first] = 0
    _merge(_suit_melds_taatsu(tuple(arr)), 0, 0)
    arr[first] = saved

    return tuple(sorted(best_by_melds.items()))


def _combine_suit_pairs(
    a: Sequence[tuple[int, int]], b: Sequence[tuple[int, int]]
) -> list[tuple[int, int]]:
    best: dict[int, int] = {}
    for m1, t1 in a:
        for m2, t2 in b:
            nm = m1 + m2
            nt = t1 + t2
            if nt > best.get(nm, -1):
                best[nm] = nt
    return list(best.items())


def calculate_shanten(counts: list[int], open_meld_count: int) -> int:
    """Compute exact shanten (-1 = winning, 0 = tenpai, 1+ = tiles away from tenpai)."""
    max_sets = 4 - open_meld_count
    if max_sets < 0:
        return 8

    best_shanten = 8

    # Seven-pairs shanten (only when closed)
    if open_meld_count == 0:
        pairs = sum(1 for c in counts if c >= 2)
        kinds = sum(1 for c in counts if c >= 1)
        chiitoi = 6 - pairs + max(0, 7 - kinds)
        if chiitoi < best_shanten:
            best_shanten = chiitoi

    def _eval_standard(work: list[int], has_head: int) -> int:
        hm = 0
        ht = 0
        for idx in range(27, 34):
            c = work[idx]
            if c >= 3:
                hm += 1
            elif c == 2:
                ht += 1
        s0 = _suit_melds_taatsu(tuple(work[0:9]))
        s1 = _suit_melds_taatsu(tuple(work[9:18]))
        s2 = _suit_melds_taatsu(tuple(work[18:27]))
        combined = _combine_suit_pairs(_combine_suit_pairs(s0, s1), s2)
        local_best = 8
        for sm, st in combined:
            total_m = min(max_sets, sm + hm)
            total_t = min(max_sets - total_m, st + ht)
            sh = 2 * max_sets - 2 * total_m - total_t - has_head
            if sh < local_best:
                local_best = sh
        return local_best

    work = list(counts)
    # Without head pair
    best_shanten = min(best_shanten, _eval_standard(work, 0))

    # Trying each possible pair as head
    for idx in range(34):
        if work[idx] >= 2:
            work[idx] -= 2
            sh = _eval_standard(work, 1)
            if sh < best_shanten:
                best_shanten = sh
            work[idx] += 2

    return best_shanten


# ------------------------------------------------------------------
# Authentic Fan Scorer
# ------------------------------------------------------------------


def score_winning_hand(
    concealed_tiles: Sequence[MahjongTile],
    melds: Sequence[MahjongMeld],
    *,
    win_type: Literal["tsumo", "ron"],
    riichi: bool,
    rinshan: bool,
    seat_wind: SeatWind,
    dora_indicator: MahjongTile | None,
) -> tuple[list[dict[str, Any]], int, int]:
    """Evaluate highest-scoring fan breakdown -> (fans, total_han, points)."""
    counts = _counts_from_tiles(concealed_tiles)
    open_meld_count = len(melds)
    is_menzen = all(m.closed for m in melds)

    all_tiles: list[MahjongTile] = list(concealed_tiles)
    for m in melds:
        all_tiles.extend(m.tiles)

    suits_used = {t.suit for t in all_tiles if t.suit != "z"}
    has_honors = any(t.suit == "z" for t in all_tiles)
    has_terminals = any(
        t.index < 27 and (t.index % 9 in (0, 8)) for t in all_tiles
    )
    dora_idx = (
        _dora_from_indicator_idx(dora_indicator.index)
        if dora_indicator is not None
        else -1
    )
    dora_count = sum(1 for t in all_tiles if t.index == dora_idx)
    seat_wind_idx = WIND_TO_IDX.get(seat_wind, 27)

    def _base_fans() -> list[dict[str, Any]]:
        fans: list[dict[str, Any]] = []
        if riichi:
            fans.append({"name": "立直", "han": 1})
        if is_menzen:
            fans.append({"name": "门前清", "han": 1})
        if win_type == "tsumo":
            fans.append({"name": "自摸", "han": 1})
        if win_type == "tsumo" and rinshan:
            fans.append({"name": "杠上开花", "han": 2})
        if not has_honors and not has_terminals:
            fans.append({"name": "断幺九", "han": 1})
        if len(suits_used) == 1 and not has_honors:
            fans.append({"name": "清一色", "han": 6 if is_menzen else 5})
        elif len(suits_used) == 1 and has_honors:
            fans.append({"name": "混一色", "han": 3 if is_menzen else 2})
        return fans

    candidate_breakdowns: list[list[dict[str, Any]]] = []

    # Seven Pairs decomposition
    if is_seven_pairs(counts, open_meld_count):
        fans = _base_fans()
        fans.append({"name": "七对", "han": 2})
        if dora_count > 0:
            fans.append({"name": f"宝牌 ×{dora_count}", "han": dora_count})
        candidate_breakdowns.append(fans)

    # Standard 4-meld + 1-pair decompositions
    declared_melds = [(m.kind_for_scoring, m.base_idx) for m in melds]
    for pair_idx, concealed_melds in decompose_standard_hand(counts, open_meld_count):
        all_melds = declared_melds + list(concealed_melds)
        fans = _base_fans()

        all_seq = len(all_melds) == 4 and all(k == "seq" for k, _ in all_melds)
        all_tri = len(all_melds) == 4 and all(
            k in ("tri", "kan") for k, _ in all_melds
        )
        if (
            is_menzen
            and all_seq
            and pair_idx not in (31, 32, 33, seat_wind_idx)
        ):
            fans.append({"name": "平胡", "han": 1})
        if all_tri:
            fans.append({"name": "碰碰胡", "han": 2})

        for d_idx, d_name in DRAGON_NAMES:
            if any(k in ("tri", "kan") and b == d_idx for k, b in all_melds):
                fans.append({"name": f"三元牌·{d_name}", "han": 1})

        if any(k in ("tri", "kan") and b == seat_wind_idx for k, b in all_melds):
            fans.append({"name": f"自风·{seat_wind}风", "han": 1})

        if dora_count > 0:
            fans.append({"name": f"宝牌 ×{dora_count}", "han": dora_count})

        if not fans:
            fans.append({"name": "基础胡牌", "han": 1})
        candidate_breakdowns.append(fans)

    if not candidate_breakdowns:
        fallback = [{"name": "基础胡牌", "han": 1}]
        return fallback, 1, _points_for_han(1)

    best_fans = max(
        candidate_breakdowns,
        key=lambda flist: (sum(int(f["han"]) for f in flist), len(flist)),
    )
    total_han = sum(int(f["han"]) for f in best_fans)
    points = _points_for_han(total_han)
    return best_fans, total_han, points


# ------------------------------------------------------------------
# Seat Parsing & Game Engine
# ------------------------------------------------------------------


@dataclass(slots=True)
class MahjongSeat:
    """One seated player (human or AI) in a 2–4p Starlight Mahjong table."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    wind: SeatWind = "东"
    hand: list[MahjongTile] = field(default_factory=list)
    melds: list[MahjongMeld] = field(default_factory=list)
    discards: list[MahjongTile] = field(default_factory=list)
    riichi: bool = False
    score: int = STARTING_SCORE
    last_action: str = ""

    @property
    def is_menzen(self) -> bool:
        return all(m.closed for m in self.melds)


def _parse_seats(players: list[dict[str, Any]]) -> list[MahjongSeat]:
    if not isinstance(players, list) or not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星穹麻将需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[MahjongSeat] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(players):
        if not isinstance(raw, dict) or not str(raw.get("seat_id") or "").strip():
            raise ValueError(f"第 {index + 1} 位玩家缺少有效的 seat_id")
        seat_id = str(raw.get("seat_id") or "").strip()
        if seat_id in seen_ids:
            raise ValueError(f"座位编号重复：{seat_id}")
        seen_ids.add(seat_id)
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif _is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"座位 {seat_id} 的 visitor_number 无效")
        name = str(raw.get("name") or seat_id).strip() or seat_id
        is_ai = bool(raw.get("is_ai", False))
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            MahjongSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
                wind=SEAT_WINDS[index],
            )
        )
    return seats


class MahjongGame:
    """Server-authoritative 2–4 player Starlight Mahjong (星穹麻将) engine.

    - 2p mode uses a brisk 100-tile pool (Manzu + Pinzu + Honors).
    - 3–4p mode uses the full 136-tile pool (Manzu + Pinzu + Souzu + Honors).
    - Privacy invariants:
      - Other players' concealed hands and tenpai waits are NEVER exposed in ``snapshot()``,
        ``events``, or ``last_fx`` (except the single winner's hand on ``finished``).
      - Remaining wall tiles are NEVER exposed (only ``wall_remaining`` and ``dora_indicator``).
      - Spectators receive ``my_hand=[]``, ``my_tenpai_waits=[]``, ``available_actions=[]``.
    """

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: list[dict[str, Any]],
        *,
        seed: int | None = None,
        **options: Any,
    ) -> None:
        _ = options
        self.game_type: str = "mahjong"
        self.seats: list[MahjongSeat] = _parse_seats(players)
        self._seat_map: dict[str, MahjongSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)

        self.phase: MahjongPhase = "playing"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""

        self._turn_steps: int = 0
        self.current_index: int = 0
        self._drawn_tile_id: str | None = None
        self._rinshan_flag: bool = False
        self._just_claimed_open: bool = False
        self._riichi_pot: int = 0

        self._last_discard_seat_id: str | None = None
        self._last_discard_tile: MahjongTile | None = None

        # Priority-ordered claim queue: list of (seat_id, actions_list)
        self._claim_queue: list[tuple[str, list[dict[str, Any]]]] = []
        self._claim_discarder_index: int = 0

        self.winning_hand: dict[str, Any] | None = None

        # Build and shuffle wall
        self.wall, self._pool_indices = build_mahjong_wall(len(self.seats))
        self._rng.shuffle(self.wall)

        # Reveal 1 dora indicator from the back of the wall
        self.dora_indicator: MahjongTile | None = self.wall.pop()

        # Deal 13 tiles to each player
        for seat in self.seats:
            dealt = [self.wall.pop() for _ in range(13)]
            seat.hand = sort_tiles(dealt)

        # East (seat 0) draws the 14th tile to open play
        opening_draw = self.wall.pop()
        self.seats[0].hand = sort_tiles(self.seats[0].hand + [opening_draw])
        self._drawn_tile_id = opening_draw.id

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        pool_desc = "100 张快节奏牌池" if len(self.seats) == 2 else "136 张标准全牌池"
        dora_txt = self.dora_indicator.label if self.dora_indicator else "无"
        first_seat = self.seats[0]
        self.summary: str = (
            f"开局配牌完成（{pool_desc}，宝牌指示牌 {dora_txt}），"
            f"东家 {first_seat.name} 已摸牌请出牌"
        )
        self._record_event(
            {
                "kind": "start",
                "current_seat_id": first_seat.seat_id,
                "dora_indicator": (
                    self.dora_indicator.as_dict() if self.dora_indicator else None
                ),
                "wall_remaining": len(self.wall),
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Properties & Shared Contract Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat(self) -> MahjongSeat:
        if self.phase == "claim" and self._claim_queue:
            return self._seat_map[self._claim_queue[0][0]]
        return self.seats[self.current_index]

    @property
    def current_seat_id(self) -> str | None:
        if self.finished:
            return None
        if self.phase == "claim":
            return self._claim_queue[0][0] if self._claim_queue else None
        return self.seats[self.current_index].seat_id

    def did_seat_win(self, seat_id: str) -> bool:
        if not self.finished or not self.winner or self.winner == "draw":
            return False
        return seat_id == self.winner

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished or not self.winner or self.winner == "draw":
            return []
        seat = self._seat_map.get(self.winner)
        if seat is None or seat.visitor_number is None:
            return []
        return [seat.visitor_number]

    def human_won(self, visitor_number: int | None = None) -> bool:
        winners = self.winning_visitor_numbers()
        if visitor_number is not None:
            if not _is_strict_int(visitor_number):
                return False
            return int(visitor_number) in winners
        return bool(winners)

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _get_seat(self, seat_id: str) -> MahjongSeat:
        seat = self._seat_map.get(seat_id)
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _seat_index(self, seat_id: str) -> int:
        for idx, seat in enumerate(self.seats):
            if seat.seat_id == seat_id:
                return idx
        raise ValueError(f"未知的座位：{seat_id}")

    def _resolve_viewer_seat(self, viewer_number: int | None) -> MahjongSeat | None:
        if viewer_number is None or not _is_strict_int(viewer_number):
            return None
        num = int(viewer_number)
        for seat in self.seats:
            if seat.visitor_number == num:
                return seat
        return None

    def _emit_fx(self, kind: str, **payload: Any) -> dict[str, Any]:
        self._fx_seq += 1
        fx: dict[str, Any] = {"id": self._fx_seq, "kind": kind, **payload}
        self.last_fx = fx
        return fx

    def _record_event(self, event: dict[str, Any]) -> dict[str, Any]:
        self.seq += 1
        entry = {"seq": self.seq, **event}
        self.events.append(entry)
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]
        return dict(entry)

    def _resolve_code_from_token(self, token: str) -> str:
        raw = str(token or "").strip()
        if raw in CODE_TO_IDX:
            return raw
        if "_" in raw:
            prefix = raw.split("_", 1)[0]
            if prefix in CODE_TO_IDX:
                return prefix
        return ""

    def _find_chi_combos(
        self, hand: Sequence[MahjongTile], target: MahjongTile
    ) -> list[tuple[MahjongTile, MahjongTile]]:
        """Return unique (tile1, tile2) pairs from ``hand`` that form a sequence with ``target``."""
        if target.suit == "z":
            return []
        suit_base = (target.index // 9) * 9
        pos = target.index % 9  # 0..8
        first_by_idx: dict[int, MahjongTile] = {}
        for t in sort_tiles(hand):
            if t.index not in first_by_idx:
                first_by_idx[t.index] = t

        combos: list[tuple[MahjongTile, MahjongTile]] = []
        offsets = ((-2, -1), (-1, 1), (1, 2))
        for d1, d2 in offsets:
            p1, p2 = pos + d1, pos + d2
            if 0 <= p1 <= 8 and 0 <= p2 <= 8:
                i1, i2 = suit_base + p1, suit_base + p2
                if i1 in first_by_idx and i2 in first_by_idx:
                    combos.append((first_by_idx[i1], first_by_idx[i2]))
        return combos

    def _riichi_discard_ids_for(self, seat: MahjongSeat) -> list[str]:
        """Return tile IDs in ``seat.hand`` whose discard leaves ``seat`` in tenpai."""
        if (
            seat.riichi
            or not seat.is_menzen
            or self._just_claimed_open
            or len(self.wall) < len(self.seats)
            or seat.score < 1000
        ):
            return []
        expected = (4 - len(seat.melds)) * 3 + 2
        if len(seat.hand) != expected:
            return []

        counts = _counts_from_tiles(seat.hand)
        tenpai_indices: set[int] = set()
        for idx in set(t.index for t in seat.hand):
            counts[idx] -= 1
            waits = compute_tenpai_waits_from_counts(
                counts, len(seat.melds), self._pool_indices
            )
            counts[idx] += 1
            if waits:
                tenpai_indices.add(idx)

        return [t.id for t in seat.hand if t.index in tenpai_indices]

    def _self_kan_options_for(self, seat: MahjongSeat) -> list[dict[str, Any]]:
        """Return concealed Ankan and added Kakan options for ``seat`` on their turn."""
        if (
            seat.riichi
            or self._just_claimed_open
            or len(self.wall) < 1
        ):
            return []
        options: list[dict[str, Any]] = []
        code_counts = Counter(t.code for t in seat.hand)
        # Concealed Ankan (4 identical tiles in hand)
        for code in sorted(code_counts.keys(), key=lambda c: CODE_TO_IDX[c]):
            if code_counts[code] == 4:
                matching = [t.id for t in seat.hand if t.code == code]
                label = IDX_TO_LABEL[CODE_TO_IDX[code]]
                options.append(
                    {
                        "type": "kan",
                        "kan_kind": "ankan",
                        "code": code,
                        "tiles": matching,
                        "label": f"暗杠 {label}",
                    }
                )
        # Added Kakan (1 tile in hand matching an existing open Pon)
        for meld in seat.melds:
            if meld.meld_type == "pon" and meld.tiles:
                code = meld.tiles[0].code
                if code_counts.get(code, 0) >= 1:
                    tile = next(t for t in seat.hand if t.code == code)
                    options.append(
                        {
                            "type": "kan",
                            "kan_kind": "kakan",
                            "code": code,
                            "tiles": [tile.id],
                            "label": f"加杠 {tile.label}",
                        }
                    )
        return options

    def _available_actions_for_seat(self, seat: MahjongSeat) -> list[dict[str, Any]]:
        if self.finished or seat.seat_id != self.current_seat_id:
            return []

        if self.phase == "claim":
            if self._claim_queue and self._claim_queue[0][0] == seat.seat_id:
                return [dict(a) for a in self._claim_queue[0][1]]
            return []

        # Playing phase
        actions: list[dict[str, Any]] = []
        counts = _counts_from_tiles(seat.hand)
        if not self._just_claimed_open and is_winning_hand(counts, len(seat.melds)):
            actions.append(
                {
                    "type": "tsumo",
                    "tiles": [self._drawn_tile_id] if self._drawn_tile_id else [],
                    "label": "自摸胡牌",
                }
            )
        riichi_ids = self._riichi_discard_ids_for(seat)
        if riichi_ids:
            actions.append(
                {
                    "type": "riichi",
                    "tiles": riichi_ids,
                    "label": "立直",
                }
            )
        for kan_opt in self._self_kan_options_for(seat):
            actions.append(kan_opt)
        return actions

    def _tenpai_waits_for_seat(self, seat: MahjongSeat) -> list[str]:
        """Compute live waiting tile codes for ``seat`` (13-tile or pre-discard 14-tile)."""
        open_melds = len(seat.melds)
        expected_13 = (4 - open_melds) * 3 + 1
        counts = _counts_from_tiles(seat.hand)
        if len(seat.hand) == expected_13:
            return compute_tenpai_waits_from_counts(
                counts, open_melds, self._pool_indices
            )
        if len(seat.hand) == expected_13 + 1:
            # If newly drawn tile is present and the pre-draw 13 tiles are already tenpai, show those waits
            if (
                seat.seat_id == self.current_seat_id
                and self._drawn_tile_id is not None
            ):
                drawn = next(
                    (t for t in seat.hand if t.id == self._drawn_tile_id), None
                )
                if drawn is not None:
                    counts[drawn.index] -= 1
                    base_waits = compute_tenpai_waits_from_counts(
                        counts, open_melds, self._pool_indices
                    )
                    counts[drawn.index] += 1
                    if base_waits and seat.riichi:
                        return base_waits
            # Otherwise union of waits reachable via any single legal discard
            wait_set: set[str] = set()
            for idx in set(t.index for t in seat.hand):
                counts[idx] -= 1
                for w in compute_tenpai_waits_from_counts(
                    counts, open_melds, self._pool_indices
                ):
                    wait_set.add(w)
                counts[idx] += 1
            return sorted(wait_set, key=lambda c: CODE_TO_IDX[c])
        return []

    def _build_claim_queue(
        self, discarder_index: int, tile: MahjongTile
    ) -> list[tuple[str, list[dict[str, Any]]]]:
        """Build strict-priority claim stages: Ron > Pon/Kan > Chi."""
        n = len(self.seats)
        next_idx = (discarder_index + 1) % n

        ron_seats: list[str] = []
        pon_kan_seat: str | None = None
        pon_kan_actions: list[dict[str, Any]] = []
        chi_seat: str | None = None
        chi_actions: list[dict[str, Any]] = []

        for step in range(1, n):
            idx = (discarder_index + step) % n
            seat = self.seats[idx]

            # Ron check
            test_counts = _counts_from_tiles(seat.hand)
            test_counts[tile.index] += 1
            if is_winning_hand(test_counts, len(seat.melds)):
                ron_seats.append(seat.seat_id)

            # Pon / Daiminkan check (disallowed while in Riichi)
            if not seat.riichi:
                matching = [t for t in seat.hand if t.code == tile.code]
                if len(matching) >= 2:
                    pon_kan_seat = seat.seat_id
                    if len(matching) == 3 and len(self.wall) >= 1:
                        pon_kan_actions.append(
                            {
                                "type": "kan",
                                "code": tile.code,
                                "tiles": [t.id for t in matching[:3]],
                                "label": f"明杠 {tile.label}",
                            }
                        )
                    pon_kan_actions.append(
                        {
                            "type": "pon",
                            "code": tile.code,
                            "tiles": [t.id for t in matching[:2]],
                            "label": f"碰 {tile.label}",
                        }
                    )

            # Chi check (immediate next seat only, disallowed in Riichi)
            if idx == next_idx and not seat.riichi:
                combos = self._find_chi_combos(seat.hand, tile)
                if combos:
                    chi_seat = seat.seat_id
                    for t1, t2 in combos:
                        chi_actions.append(
                            {
                                "type": "chi",
                                "tiles": [t1.id, t2.id],
                                "tile_ids": [t1.id, t2.id],
                                "label": f"吃 {t1.label}{t2.label}",
                            }
                        )

        pass_opt = {"type": "pass", "tiles": [], "label": "过"}
        queue: list[tuple[str, list[dict[str, Any]]]] = []

        # Combine cleanly when single Ron seat also holds top-priority non-Ron calls
        if len(ron_seats) == 1:
            r_sid = ron_seats[0]
            bundled: list[dict[str, Any]] = [
                {"type": "ron", "tiles": [tile.id], "label": f"荣胡 {tile.label}"}
            ]
            consumed_pon_kan = False
            consumed_chi = False
            if pon_kan_seat == r_sid:
                bundled.extend(pon_kan_actions)
                consumed_pon_kan = True
            if chi_seat == r_sid and (pon_kan_seat is None or pon_kan_seat == r_sid):
                bundled.extend(chi_actions)
                consumed_chi = True
            bundled.append(dict(pass_opt))
            queue.append((r_sid, bundled))

            if pon_kan_seat and not consumed_pon_kan:
                acts = list(pon_kan_actions)
                if chi_seat == pon_kan_seat and not consumed_chi:
                    acts.extend(chi_actions)
                    consumed_chi = True
                acts.append(dict(pass_opt))
                queue.append((pon_kan_seat, acts))
            if chi_seat and not consumed_chi:
                queue.append((chi_seat, list(chi_actions) + [dict(pass_opt)]))
            return queue

        # Multiple Ron seats: ask every Ron seat first strictly before any Pon/Kan/Chi
        for r_sid in ron_seats:
            queue.append(
                (
                    r_sid,
                    [
                        {
                            "type": "ron",
                            "tiles": [tile.id],
                            "label": f"荣胡 {tile.label}",
                        },
                        dict(pass_opt),
                    ],
                )
            )
        if pon_kan_seat:
            acts = list(pon_kan_actions)
            if chi_seat == pon_kan_seat:
                acts.extend(chi_actions)
                chi_seat = None
            acts.append(dict(pass_opt))
            queue.append((pon_kan_seat, acts))
        if chi_seat:
            queue.append((chi_seat, list(chi_actions) + [dict(pass_opt)]))
        return queue

    def _finish_exhaustive_draw(self) -> dict[str, Any]:
        """Settle an exhaustive wall draw (荒牌流局) with standard noten payments."""
        self.finished = True
        self.phase = "finished"
        self.winner = "draw"
        self.winning_hand = None
        self._drawn_tile_id = None
        self._claim_queue = []

        tenpai_seats: list[MahjongSeat] = []
        noten_seats: list[MahjongSeat] = []
        for seat in self.seats:
            waits = compute_tenpai_waits_from_counts(
                _counts_from_tiles(seat.hand), len(seat.melds), self._pool_indices
            )
            if waits:
                tenpai_seats.append(seat)
            else:
                noten_seats.append(seat)

        if tenpai_seats and noten_seats:
            total_pool = 3000
            pay_each = total_pool // len(noten_seats)
            gain_each = (pay_each * len(noten_seats)) // len(tenpai_seats)
            for s in noten_seats:
                s.score -= pay_each
            for s in tenpai_seats:
                s.score += gain_each

        tenpai_names = "、".join(s.name for s in tenpai_seats)
        if tenpai_seats:
            self.winner_label = f"荒牌流局！听牌：{tenpai_names}"
        else:
            self.winner_label = "荒牌流局（全员未听牌，平局）"
        self.summary = self.winner_label
        self._emit_fx(
            "mahjong_draw",
            tenpai_seat_ids=[s.seat_id for s in tenpai_seats],
        )
        return self._record_event(
            {
                "kind": "draw",
                "tenpai_seat_ids": [s.seat_id for s in tenpai_seats],
                "text": self.summary,
            }
        )

    def _advance_to_next_draw(self, after_index: int) -> dict[str, Any] | None:
        """Advance turn to the seat after ``after_index`` and draw 1 tile from the wall."""
        self._claim_queue = []
        self._rinshan_flag = False
        self._just_claimed_open = False

        if not self.wall:
            return self._finish_exhaustive_draw()

        n = len(self.seats)
        self.current_index = (after_index + 1) % n
        self._turn_steps += 1
        self.round = 1 + (self._turn_steps // n)

        seat = self.seats[self.current_index]
        drawn = self.wall.pop()
        seat.hand = sort_tiles(seat.hand + [drawn])
        self._drawn_tile_id = drawn.id
        self.phase = "playing"
        return None

    def _finalize_win(
        self,
        winner_seat: MahjongSeat,
        *,
        win_type: Literal["tsumo", "ron"],
        win_tile: MahjongTile,
        discarder_seat: MahjongSeat | None = None,
    ) -> dict[str, Any]:
        concealed = (
            sort_tiles(winner_seat.hand)
            if win_type == "tsumo"
            else sort_tiles(winner_seat.hand + [win_tile])
        )
        fans, total_han, points = score_winning_hand(
            concealed,
            winner_seat.melds,
            win_type=win_type,
            riichi=winner_seat.riichi,
            rinshan=(win_type == "tsumo" and self._rinshan_flag),
            seat_wind=winner_seat.wind,
            dora_indicator=self.dora_indicator,
        )

        if win_type == "ron" and discarder_seat is not None:
            discarder_seat.score -= points
            winner_seat.score += points + self._riichi_pot
        else:
            others = [s for s in self.seats if s.seat_id != winner_seat.seat_id]
            share = points // max(1, len(others))
            for other in others:
                other.score -= share
            winner_seat.score += share * len(others) + self._riichi_pot
        self._riichi_pot = 0

        self.finished = True
        self.phase = "finished"
        self.winner = winner_seat.seat_id
        self._claim_queue = []
        self._drawn_tile_id = None

        self.winning_hand = {
            "seat_id": winner_seat.seat_id,
            "tiles": [t.as_dict() for t in concealed],
            "melds": [m.as_dict() for m in winner_seat.melds],
            "win_tile": win_tile.as_dict(),
            "fans": fans,
            "total_han": total_han,
            "points": points,
        }

        fan_text = "、".join(f"{f['name']}({f['han']}番)" for f in fans)
        win_verb = "自摸" if win_type == "tsumo" else "荣胡"
        winner_seat.last_action = f"{win_verb}胡牌 {total_han}番 {points}点"
        self.winner_label = (
            f"{winner_seat.name} {win_verb}胡牌！【{fan_text}】共 {total_han} 番 · {points} 点"
        )
        self.summary = self.winner_label
        self._emit_fx(
            "mahjong_win",
            seat_id=winner_seat.seat_id,
            name=winner_seat.name,
            win_type=win_type,
            win_tile=win_tile.as_dict(),
            total_han=total_han,
            points=points,
            fans=fans,
        )
        return self._record_event(
            {
                "kind": "win",
                "seat_id": winner_seat.seat_id,
                "name": winner_seat.name,
                "win_type": win_type,
                "win_tile": win_tile.as_dict(),
                "total_han": total_han,
                "points": points,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Unified Action Dispatcher
    # ------------------------------------------------------------------

    def apply_seat_action(
        self, seat_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute a validated Mahjong action."""
        if self.finished:
            raise ValueError("本局星穹麻将已经结束")
        if not isinstance(payload, dict):
            raise ValueError("操作参数必须是字典")
        action = str(payload.get("action") or "").strip().lower()

        if action == "discard":
            return self._action_discard(seat_id, payload.get("tile_id"), declare_riichi=False)
        if action == "riichi":
            return self._action_discard(seat_id, payload.get("tile_id"), declare_riichi=True)
        if action == "tsumo":
            return self._action_tsumo(seat_id)
        if action == "ron":
            return self._action_ron(seat_id)
        if action == "pon":
            return self._action_pon(seat_id)
        if action == "kan":
            return self._action_kan(seat_id, payload.get("code"))
        if action == "chi":
            return self._action_chi(seat_id, payload.get("tile_ids"))
        if action == "pass":
            return self._action_pass(seat_id)
        raise ValueError(f"不支持的麻将操作：{action or '空'}")

    def _action_discard(
        self, seat_id: str, tile_id_raw: Any, *, declare_riichi: bool
    ) -> dict[str, Any]:
        if self.phase != "playing":
            raise ValueError("当前处于鸣牌决策窗口，不能打牌")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你打牌")

        tile_id = str(tile_id_raw or "").strip()
        if not tile_id:
            raise ValueError("请指定要打出的牌 tile_id")
        tile_idx = -1
        for idx, t in enumerate(seat.hand):
            if t.id == tile_id:
                tile_idx = idx
                break
        if tile_idx < 0:
            raise ValueError(f"你的手牌中不存在牌 {tile_id}")

        if declare_riichi:
            legal_riichi_ids = self._riichi_discard_ids_for(seat)
            if not legal_riichi_ids:
                raise ValueError("当前不满足立直条件（需门前清听牌且牌山充足、点数 >= 1000）")
            if tile_id not in legal_riichi_ids:
                raise ValueError("打出该牌后无法听牌，不能以此牌立直")
            seat.riichi = True
            seat.score -= 1000
            self._riichi_pot += 1000
        elif seat.riichi:
            if self._drawn_tile_id is not None and tile_id != self._drawn_tile_id:
                raise ValueError("立直后只能打出刚摸到的牌（或自摸胡牌）")

        discarded = seat.hand.pop(tile_idx)
        seat.hand = sort_tiles(seat.hand)
        seat.discards.append(discarded)

        self._last_discard_seat_id = seat.seat_id
        self._last_discard_tile = discarded
        self._drawn_tile_id = None
        self._rinshan_flag = False
        self._just_claimed_open = False

        discarder_index = self._seat_index(seat.seat_id)
        if declare_riichi:
            seat.last_action = f"立直！打出 {discarded.label}"
        else:
            seat.last_action = f"打出 {discarded.label}"

        # Check claim opportunities for other seats
        claim_queue = self._build_claim_queue(discarder_index, discarded)
        if claim_queue:
            self.phase = "claim"
            self._claim_queue = claim_queue
            self._claim_discarder_index = discarder_index
            claimer = self._seat_map[claim_queue[0][0]]
            prefix = f"{seat.name} 宣告立直并打出" if declare_riichi else f"{seat.name} 打出"
            self.summary = f"{prefix} {discarded.label}，等待 {claimer.name} 决定是否鸣牌/胡牌"
            self._emit_fx(
                "mahjong_riichi" if declare_riichi else "mahjong_discard",
                seat_id=seat.seat_id,
                name=seat.name,
                tile=discarded.as_dict(),
                riichi=declare_riichi,
                claim_seat_id=claimer.seat_id,
            )
            return self._record_event(
                {
                    "kind": "riichi" if declare_riichi else "discard",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "tile": discarded.as_dict(),
                    "riichi": declare_riichi,
                    "claim_seat_id": claimer.seat_id,
                    "wall_remaining": len(self.wall),
                    "text": self.summary,
                }
            )

        # No claims -> advance immediately and draw for next player
        draw_end_event = self._advance_to_next_draw(discarder_index)
        if draw_end_event is not None:
            return draw_end_event

        next_seat = self.seats[self.current_index]
        prefix = f"{seat.name} 宣告立直并打出" if declare_riichi else f"{seat.name} 打出"
        self.summary = f"{prefix} {discarded.label}，轮到 {next_seat.name} 摸牌出牌"
        self._emit_fx(
            "mahjong_riichi" if declare_riichi else "mahjong_discard",
            seat_id=seat.seat_id,
            name=seat.name,
            tile=discarded.as_dict(),
            riichi=declare_riichi,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "riichi" if declare_riichi else "discard",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "tile": discarded.as_dict(),
                "riichi": declare_riichi,
                "next_seat_id": next_seat.seat_id,
                "wall_remaining": len(self.wall),
                "text": self.summary,
            }
        )

    def _action_tsumo(self, seat_id: str) -> dict[str, Any]:
        if self.phase != "playing":
            raise ValueError("当前不是自摸回合")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你操作")
        if self._just_claimed_open:
            raise ValueError("吃/碰后不能立即自摸，请先打出一张牌")
        if not is_winning_hand(_counts_from_tiles(seat.hand), len(seat.melds)):
            raise ValueError("当前手牌尚未构成胡牌牌型")

        win_tile = next(
            (t for t in seat.hand if t.id == self._drawn_tile_id),
            seat.hand[-1],
        )
        return self._finalize_win(seat, win_type="tsumo", win_tile=win_tile)

    def _action_ron(self, seat_id: str) -> dict[str, Any]:
        if self.phase != "claim" or not self._claim_queue:
            raise ValueError("当前没有可荣胡的牌")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你响应鸣牌/荣胡")
        avail = self._claim_queue[0][1]
        if not any(a["type"] == "ron" for a in avail):
            raise ValueError("当前手牌无法荣胡该弃牌")
        assert self._last_discard_tile is not None and self._last_discard_seat_id is not None
        discarder = self._seat_map[self._last_discard_seat_id]
        win_tile = self._last_discard_tile
        return self._finalize_win(
            seat, win_type="ron", win_tile=win_tile, discarder_seat=discarder
        )

    def _action_pon(self, seat_id: str) -> dict[str, Any]:
        if self.phase != "claim" or not self._claim_queue:
            raise ValueError("当前没有可碰的牌")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你响应鸣牌")
        avail = self._claim_queue[0][1]
        if not any(a["type"] == "pon" for a in avail):
            raise ValueError("当前无法碰这张牌")

        assert self._last_discard_tile is not None and self._last_discard_seat_id is not None
        discarder = self._seat_map[self._last_discard_seat_id]
        claimed = self._last_discard_tile
        if discarder.discards and discarder.discards[-1].id == claimed.id:
            discarder.discards.pop()

        matched: list[MahjongTile] = []
        remaining: list[MahjongTile] = []
        for t in seat.hand:
            if t.code == claimed.code and len(matched) < 2:
                matched.append(t)
            else:
                remaining.append(t)
        seat.hand = sort_tiles(remaining)
        meld = MahjongMeld(meld_type="pon", tiles=matched + [claimed], closed=False)
        seat.melds.append(meld)
        seat.last_action = f"碰 {claimed.label}"

        self.current_index = self._seat_index(seat.seat_id)
        self.phase = "playing"
        self._claim_queue = []
        self._last_discard_tile = None
        self._last_discard_seat_id = None
        self._drawn_tile_id = None
        self._rinshan_flag = False
        self._just_claimed_open = True

        self.summary = f"{seat.name} 碰了 {claimed.label}！请 {seat.name} 打出一张牌"
        self._emit_fx(
            "mahjong_pon",
            seat_id=seat.seat_id,
            name=seat.name,
            tile=claimed.as_dict(),
            meld=meld.as_dict(),
        )
        return self._record_event(
            {
                "kind": "pon",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "tile": claimed.as_dict(),
                "text": self.summary,
            }
        )

    def _action_kan(self, seat_id: str, code_raw: Any) -> dict[str, Any]:
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你操作")

        # Case 1: Daiminkan during claim window
        if self.phase == "claim":
            if not self._claim_queue:
                raise ValueError("当前没有可杠的牌")
            avail = self._claim_queue[0][1]
            kan_act = next((a for a in avail if a["type"] == "kan"), None)
            if kan_act is None:
                raise ValueError("当前无法明杠这张牌")
            if code_raw:
                resolved = self._resolve_code_from_token(str(code_raw))
                if resolved != kan_act["code"]:
                    raise ValueError(f"明杠牌面不匹配：{code_raw}")
            if not self.wall:
                raise ValueError("牌山已空，无法补牌开杠")

            assert self._last_discard_tile is not None and self._last_discard_seat_id is not None
            discarder = self._seat_map[self._last_discard_seat_id]
            claimed = self._last_discard_tile
            if discarder.discards and discarder.discards[-1].id == claimed.id:
                discarder.discards.pop()

            matched = [t for t in seat.hand if t.code == claimed.code][:3]
            matched_ids = {t.id for t in matched}
            seat.hand = sort_tiles([t for t in seat.hand if t.id not in matched_ids])
            meld = MahjongMeld(meld_type="kan", tiles=matched + [claimed], closed=False)
            seat.melds.append(meld)

            replacement = self.wall.pop()
            seat.hand = sort_tiles(seat.hand + [replacement])
            self.current_index = self._seat_index(seat.seat_id)
            self.phase = "playing"
            self._claim_queue = []
            self._last_discard_tile = None
            self._last_discard_seat_id = None
            self._drawn_tile_id = replacement.id
            self._rinshan_flag = True
            self._just_claimed_open = False

            seat.last_action = f"明杠 {claimed.label}"
            self.summary = f"{seat.name} 明杠 {claimed.label} 并补摸一张岭上牌！"
            self._emit_fx(
                "mahjong_kan",
                seat_id=seat.seat_id,
                name=seat.name,
                kan_kind="daiminkan",
                tile=claimed.as_dict(),
                meld=meld.as_dict(),
            )
            return self._record_event(
                {
                    "kind": "kan",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "kan_kind": "daiminkan",
                    "tile": claimed.as_dict(),
                    "wall_remaining": len(self.wall),
                    "text": self.summary,
                }
            )

        # Case 2: Ankan / Kakan during playing phase
        if self.phase != "playing":
            raise ValueError("当前阶段无法开杠")
        kan_opts = self._self_kan_options_for(seat)
        if not kan_opts:
            raise ValueError("当前手牌没有可开杠的组合")

        resolved_code = self._resolve_code_from_token(str(code_raw or ""))
        if not resolved_code:
            if len(kan_opts) == 1:
                chosen = kan_opts[0]
            else:
                raise ValueError("存在多个可杠牌型，请指定要杠的牌 code")
        else:
            chosen = next(
                (opt for opt in kan_opts if opt["code"] == resolved_code), None
            )
            if chosen is None:
                raise ValueError(f"无法对 {code_raw} 执行开杠")

        target_code = chosen["code"]
        kan_kind = chosen["kan_kind"]
        if kan_kind == "ankan":
            matched = [t for t in seat.hand if t.code == target_code]
            seat.hand = sort_tiles([t for t in seat.hand if t.code != target_code])
            meld = MahjongMeld(meld_type="kan", tiles=matched, closed=True)
            seat.melds.append(meld)
            verb = "暗杠"
            kan_tile = matched[0]
        else:
            tile_to_add = next(t for t in seat.hand if t.code == target_code)
            seat.hand = sort_tiles([t for t in seat.hand if t.id != tile_to_add.id])
            meld = next(
                m
                for m in seat.melds
                if m.meld_type == "pon" and m.tiles and m.tiles[0].code == target_code
            )
            meld.meld_type = "kan"
            meld.tiles = sort_tiles(meld.tiles + [tile_to_add])
            verb = "加杠"
            kan_tile = tile_to_add

        replacement = self.wall.pop()
        seat.hand = sort_tiles(seat.hand + [replacement])
        self._drawn_tile_id = replacement.id
        self._rinshan_flag = True
        self._just_claimed_open = False

        seat.last_action = f"{verb} {kan_tile.label}"
        self.summary = f"{seat.name} {verb} {kan_tile.label} 并补摸一张岭上牌！"
        self._emit_fx(
            "mahjong_kan",
            seat_id=seat.seat_id,
            name=seat.name,
            kan_kind=kan_kind,
            tile=kan_tile.as_dict(),
            meld=meld.as_dict(),
        )
        return self._record_event(
            {
                "kind": "kan",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "kan_kind": kan_kind,
                "tile": kan_tile.as_dict(),
                "wall_remaining": len(self.wall),
                "text": self.summary,
            }
        )

    def _action_chi(self, seat_id: str, tile_ids_raw: Any) -> dict[str, Any]:
        if self.phase != "claim" or not self._claim_queue:
            raise ValueError("当前没有可吃的牌")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你响应鸣牌")
        avail = self._claim_queue[0][1]
        chi_opts = [a for a in avail if a["type"] == "chi"]
        if not chi_opts:
            raise ValueError("当前无法吃这张牌")

        assert self._last_discard_tile is not None and self._last_discard_seat_id is not None
        claimed = self._last_discard_tile

        hand_by_id = {t.id: t for t in seat.hand}
        chosen_tiles: list[MahjongTile] = []
        if tile_ids_raw is None:
            if len(chi_opts) != 1:
                raise ValueError("存在多种吃牌组合，请指定 tile_ids")
            t_ids = chi_opts[0]["tiles"]
            chosen_tiles = [hand_by_id[t_ids[0]], hand_by_id[t_ids[1]]]
        else:
            if not isinstance(tile_ids_raw, list) or len(tile_ids_raw) != 2:
                raise ValueError("吃牌需要提供手牌中恰好 2 张牌的 tile_ids")
            id1 = str(tile_ids_raw[0] or "").strip()
            id2 = str(tile_ids_raw[1] or "").strip()
            if not id1 or not id2 or id1 == id2:
                raise ValueError("吃牌 tile_ids 无效或重复")
            t1 = hand_by_id.get(id1)
            t2 = hand_by_id.get(id2)
            if t1 is None or t2 is None:
                raise ValueError("指定的吃牌不在你的手牌中")
            seq = sort_tiles([t1, t2, claimed])
            if (
                seq[0].suit == "z"
                or seq[0].suit != seq[1].suit
                or seq[1].suit != seq[2].suit
                or seq[1].index != seq[0].index + 1
                or seq[2].index != seq[1].index + 1
            ):
                raise ValueError("所选两张手牌无法与目标牌组成顺子")
            chosen_tiles = [t1, t2]

        discarder = self._seat_map[self._last_discard_seat_id]
        if discarder.discards and discarder.discards[-1].id == claimed.id:
            discarder.discards.pop()

        used_ids = {t.id for t in chosen_tiles}
        seat.hand = sort_tiles([t for t in seat.hand if t.id not in used_ids])
        meld_tiles = sort_tiles(chosen_tiles + [claimed])
        meld = MahjongMeld(meld_type="chi", tiles=meld_tiles, closed=False)
        seat.melds.append(meld)
        seat.last_action = f"吃 {''.join(t.label for t in meld_tiles)}"

        self.current_index = self._seat_index(seat.seat_id)
        self.phase = "playing"
        self._claim_queue = []
        self._last_discard_tile = None
        self._last_discard_seat_id = None
        self._drawn_tile_id = None
        self._rinshan_flag = False
        self._just_claimed_open = True

        self.summary = f"{seat.name} 吃进 {claimed.label} 组成顺子！请 {seat.name} 打出一张牌"
        self._emit_fx(
            "mahjong_chi",
            seat_id=seat.seat_id,
            name=seat.name,
            tile=claimed.as_dict(),
            meld=meld.as_dict(),
        )
        return self._record_event(
            {
                "kind": "chi",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "tile": claimed.as_dict(),
                "text": self.summary,
            }
        )

    def _action_pass(self, seat_id: str) -> dict[str, Any]:
        if self.phase != "claim" or not self._claim_queue:
            raise ValueError("当前不在鸣牌决策窗口，不能选择过")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你决定是否鸣牌")

        seat.last_action = "过"
        self._claim_queue.pop(0)
        if self._claim_queue:
            next_claimer = self._seat_map[self._claim_queue[0][0]]
            self.summary = f"{seat.name} 选择过牌，等待 {next_claimer.name} 决策"
            return self._record_event(
                {
                    "kind": "pass",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "next_seat_id": next_claimer.seat_id,
                    "text": self.summary,
                }
            )

        draw_end_event = self._advance_to_next_draw(self._claim_discarder_index)
        if draw_end_event is not None:
            return draw_end_event

        next_seat = self.seats[self.current_index]
        self.summary = f"{seat.name} 放弃鸣牌，轮到 {next_seat.name} 摸牌出牌"
        return self._record_event(
            {
                "kind": "pass",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "next_seat_id": next_seat.seat_id,
                "wall_remaining": len(self.wall),
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Smart Shanten-Minimizing 0-Token AI
    # ------------------------------------------------------------------

    def _visible_tile_counts(self, seat: MahjongSeat) -> list[int]:
        """Count tiles visible to ``seat`` (own hand + public discards + melds + dora indicator)."""
        vis = [0] * 34
        for t in seat.hand:
            vis[t.index] += 1
        for s in self.seats:
            for t in s.discards:
                vis[t.index] += 1
            for m in s.melds:
                for t in m.tiles:
                    vis[t.index] += 1
        if self.dora_indicator is not None:
            vis[self.dora_indicator.index] += 1
        return vis

    def _best_post_discard_shanten(
        self, counts: list[int], open_meld_count: int
    ) -> int:
        best = 8
        for idx in range(34):
            if counts[idx] > 0:
                counts[idx] -= 1
                sh = calculate_shanten(counts, open_meld_count)
                counts[idx] += 1
                if sh < best:
                    best = sh
        return best

    def _choose_best_discard(self, seat: MahjongSeat) -> MahjongTile:
        """Choose the shanten-minimizing, ukeire-maximizing discard using ONLY legal info."""
        counts = _counts_from_tiles(seat.hand)
        open_melds = len(seat.melds)
        visible = self._visible_tile_counts(seat)
        dora_idx = (
            _dora_from_indicator_idx(self.dora_indicator.index)
            if self.dora_indicator is not None
            else -1
        )
        opponent_riichi_discards: set[int] = set()
        any_opponent_riichi = False
        for other in self.seats:
            if other.seat_id != seat.seat_id and other.riichi:
                any_opponent_riichi = True
                for dt in other.discards:
                    opponent_riichi_discards.add(dt.index)

        # Evaluate distinct tile indices in hand
        unique_indices = sorted(set(t.index for t in seat.hand))
        shanten_by_idx: dict[int, int] = {}
        min_shanten = 8
        for idx in unique_indices:
            counts[idx] -= 1
            sh = calculate_shanten(counts, open_melds)
            counts[idx] += 1
            shanten_by_idx[idx] = sh
            if sh < min_shanten:
                min_shanten = sh

        # Score candidates achieving min_shanten by exact ukeire (improving tiles remaining)
        best_idx = unique_indices[0]
        best_score = -1e9
        for idx in unique_indices:
            if shanten_by_idx[idx] > min_shanten:
                continue
            counts[idx] -= 1
            ukeire = 0
            for draw_idx in self._pool_indices:
                rem = max(0, 4 - visible[draw_idx])
                if rem == 0 or counts[draw_idx] >= 4:
                    continue
                counts[draw_idx] += 1
                if min_shanten == 0:
                    if is_winning_hand(counts, open_melds):
                        ukeire += rem
                else:
                    if calculate_shanten(counts, open_melds) < min_shanten:
                        ukeire += rem
                counts[draw_idx] -= 1
            counts[idx] += 1

            score = float(ukeire) * 4.0
            # Keep dora
            if idx == dora_idx:
                score -= 3.5
            # Prefer discarding isolated honors / terminals over middle suited tiles
            if idx >= 27:
                score += 1.4 if counts[idx] == 1 else -0.5
            elif (idx % 9) in (0, 8):
                score += 0.65
            elif 2 <= (idx % 9) <= 6:
                score -= 0.45
            # Safety against opponent Riichi when we are not already tenpai
            if any_opponent_riichi and min_shanten >= 1 and idx in opponent_riichi_discards:
                score += 4.5
            score += self._rng.random() * 0.05

            if score > best_score:
                best_score = score
                best_idx = idx

        # Return a concrete tile with best_idx
        return next(t for t in seat.hand if t.index == best_idx)

    def _choose_best_riichi_discard(
        self, seat: MahjongSeat, legal_ids: Sequence[str]
    ) -> str:
        counts = _counts_from_tiles(seat.hand)
        visible = self._visible_tile_counts(seat)
        open_melds = len(seat.melds)

        best_tid = legal_ids[0]
        best_val = -1
        for tid in legal_ids:
            tile = next(t for t in seat.hand if t.id == tid)
            counts[tile.index] -= 1
            waits = compute_tenpai_waits_from_counts(
                counts, open_melds, self._pool_indices
            )
            counts[tile.index] += 1
            rem_copies = sum(
                max(0, 4 - visible[CODE_TO_IDX[w]]) for w in waits
            )
            val = rem_copies * 10 + len(waits)
            if val > best_val:
                best_val = val
                best_tid = tid
        return best_tid

    def step_ai_turn(self) -> dict[str, Any] | None:
        """Execute ONE smart AI move if an AI seat can act, else return None."""
        if self.finished:
            return None
        seat = self.current_seat
        if not seat.is_ai:
            return None

        actions = self._available_actions_for_seat(seat)

        # Claim phase AI
        if self.phase == "claim":
            if any(a["type"] == "ron" for a in actions):
                return self.apply_seat_action(seat.seat_id, {"action": "ron"})

            assert self._last_discard_tile is not None
            claimed = self._last_discard_tile
            base_counts = _counts_from_tiles(seat.hand)
            base_shanten = calculate_shanten(base_counts, len(seat.melds))

            # Consider Daiminkan
            kan_act = next((a for a in actions if a["type"] == "kan"), None)
            if kan_act is not None and base_shanten <= 2:
                test = list(base_counts)
                test[claimed.index] -= 3
                if calculate_shanten(test, len(seat.melds) + 1) <= base_shanten:
                    return self.apply_seat_action(
                        seat.seat_id, {"action": "kan", "code": kan_act["code"]}
                    )

            # Consider Pon
            pon_act = next((a for a in actions if a["type"] == "pon"), None)
            if pon_act is not None:
                test = list(base_counts)
                test[claimed.index] -= 2
                after_sh = self._best_post_discard_shanten(test, len(seat.melds) + 1)
                is_value_honor = claimed.index in (31, 32, 33, WIND_TO_IDX[seat.wind])
                if after_sh < base_shanten and (
                    is_value_honor or not seat.is_menzen or after_sh == 0
                ):
                    return self.apply_seat_action(seat.seat_id, {"action": "pon"})

            # Consider Chi
            chi_acts = [a for a in actions if a["type"] == "chi"]
            if chi_acts:
                best_chi: dict[str, Any] | None = None
                best_chi_sh = base_shanten
                hand_by_id = {t.id: t for t in seat.hand}
                for opt in chi_acts:
                    t1 = hand_by_id[opt["tiles"][0]]
                    t2 = hand_by_id[opt["tiles"][1]]
                    test = list(base_counts)
                    test[t1.index] -= 1
                    test[t2.index] -= 1
                    after_sh = self._best_post_discard_shanten(
                        test, len(seat.melds) + 1
                    )
                    if after_sh < best_chi_sh and (
                        not seat.is_menzen or after_sh == 0
                    ):
                        best_chi_sh = after_sh
                        best_chi = opt
                if best_chi is not None:
                    return self.apply_seat_action(
                        seat.seat_id,
                        {"action": "chi", "tile_ids": list(best_chi["tiles"])},
                    )

            return self.apply_seat_action(seat.seat_id, {"action": "pass"})

        # Playing phase AI
        if any(a["type"] == "tsumo" for a in actions):
            return self.apply_seat_action(seat.seat_id, {"action": "tsumo"})

        if seat.riichi and self._drawn_tile_id is not None:
            return self.apply_seat_action(
                seat.seat_id, {"action": "discard", "tile_id": self._drawn_tile_id}
            )

        # Declare Riichi immediately when tenpai with closed hand
        riichi_act = next((a for a in actions if a["type"] == "riichi"), None)
        if riichi_act is not None and riichi_act["tiles"]:
            best_tid = self._choose_best_riichi_discard(seat, riichi_act["tiles"])
            return self.apply_seat_action(
                seat.seat_id, {"action": "riichi", "tile_id": best_tid}
            )

        # Consider self-Kan (Ankan / Kakan) if it does not worsen shanten
        kan_acts = [a for a in actions if a["type"] == "kan"]
        if kan_acts:
            base_counts = _counts_from_tiles(seat.hand)
            base_sh = self._best_post_discard_shanten(base_counts, len(seat.melds))
            for kopt in kan_acts:
                c_idx = CODE_TO_IDX[kopt["code"]]
                test = list(base_counts)
                if kopt.get("kan_kind") == "ankan":
                    test[c_idx] -= 4
                    new_sh = calculate_shanten(test, len(seat.melds) + 1)
                else:
                    test[c_idx] -= 1
                    new_sh = calculate_shanten(test, len(seat.melds))
                if new_sh <= base_sh:
                    return self.apply_seat_action(
                        seat.seat_id, {"action": "kan", "code": kopt["code"]}
                    )

        discard_tile = self._choose_best_discard(seat)
        return self.apply_seat_action(
            seat.seat_id, {"action": "discard", "tile_id": discard_tile.id}
        )

    # ------------------------------------------------------------------
    # Zero-Leakage Snapshot
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot with zero private-hand leakage."""
        _ = viewer_is_player
        viewer_seat = self._resolve_viewer_seat(viewer_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        active_seat_id = self.current_seat_id
        can_act = (
            not self.finished
            and viewer_seat_id is not None
            and viewer_seat_id == active_seat_id
        )

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "persona": seat.persona,
                    "is_current": (not self.finished and seat.seat_id == active_seat_id),
                    "last_action": seat.last_action,
                    "hand_count": len(seat.hand),
                    "melds": [m.as_dict() for m in seat.melds],
                    "discards": [t.as_dict() for t in seat.discards],
                    "riichi": seat.riichi,
                    "score": seat.score,
                    "wind": seat.wind,
                }
            )

        if viewer_seat is not None:
            my_hand = [t.as_dict() for t in sort_tiles(viewer_seat.hand)]
            my_drawn_tile_id = (
                self._drawn_tile_id
                if (
                    not self.finished
                    and self.phase == "playing"
                    and viewer_seat.seat_id == active_seat_id
                )
                else None
            )
            my_tenpai_waits = (
                self._tenpai_waits_for_seat(viewer_seat) if not self.finished else []
            )
            available_actions = (
                self._available_actions_for_seat(viewer_seat) if can_act else []
            )
        else:
            my_hand = []
            my_drawn_tile_id = None
            my_tenpai_waits = []
            available_actions = []

        last_discard_view = (
            {
                "seat_id": self._last_discard_seat_id,
                "tile": self._last_discard_tile.as_dict(),
            }
            if (
                self._last_discard_seat_id is not None
                and self._last_discard_tile is not None
            )
            else None
        )

        winning_hand_view = None
        if self.finished and self.winning_hand is not None:
            winning_hand_view = {
                "seat_id": self.winning_hand["seat_id"],
                "tiles": [dict(t) for t in self.winning_hand["tiles"]],
                "melds": [
                    {
                        "type": m["type"],
                        "tiles": [dict(t) for t in m["tiles"]],
                    }
                    for m in self.winning_hand["melds"]
                ],
                "win_tile": dict(self.winning_hand["win_tile"]),
                "fans": [dict(f) for f in self.winning_hand["fans"]],
                "total_han": self.winning_hand["total_han"],
                "points": self.winning_hand["points"],
            }

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "seq": self.seq,
            "finished": self.finished,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "summary": self.summary,
            "viewer_seat_id": viewer_seat_id,
            "current_seat_id": active_seat_id,
            "can_act": can_act,
            "seats": seats_view,
            "events": [dict(ev) for ev in self.events[-30:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "wall_remaining": len(self.wall),
            "dora_indicator": (
                self.dora_indicator.as_dict() if self.dora_indicator is not None else None
            ),
            "last_discard": last_discard_view,
            "my_hand": my_hand,
            "my_drawn_tile_id": my_drawn_tile_id,
            "my_tenpai_waits": my_tenpai_waits,
            "available_actions": available_actions,
            "winning_hand": winning_hand_view,
        }
