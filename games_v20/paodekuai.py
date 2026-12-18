from __future__ import annotations

import random
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from .base import is_strict_int, normalize_difficulty

PaodekuaiSuit = Literal["S", "H", "C", "D"]
PaodekuaiPhase = Literal["playing", "finished"]

SUITS: tuple[PaodekuaiSuit, ...] = ("S", "H", "C", "D")
SUIT_SYMBOLS: dict[str, str] = {
    "S": "♠",
    "H": "♥",
    "C": "♣",
    "D": "♦",
}
SUIT_ORDER: dict[str, int] = {
    "S": 4,
    "H": 3,
    "C": 2,
    "D": 1,
}
RANK_LABELS: dict[int, str] = {
    3: "3",
    4: "4",
    5: "5",
    6: "6",
    7: "7",
    8: "8",
    9: "9",
    10: "10",
    11: "J",
    12: "Q",
    13: "K",
    14: "A",
    15: "2",
}
HAND_TYPE_LABELS: dict[str, str] = {
    "single": "单张",
    "pair": "对子",
    "straight": "顺子",
    "pair_straight": "连对",
    "triple": "三张（尾牌）",
    "triple_one": "三带一（尾牌）",
    "triple_two": "三带二",
    "airplane": "飞机",
    "bomb": "炸弹",
}

OPENING_CARD_ID = "3S"
BOMB_BONUS_PER_OPPONENT = 10
MAX_EVENTS = 120


@dataclass(frozen=True, slots=True)
class PDKCard:
    """One immutable card in the classic 48-card Paodekuai deck."""

    id: str
    rank: int
    suit: PaodekuaiSuit
    label: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "rank": self.rank,
            "suit": self.suit,
            "label": self.label,
            "rank_label": RANK_LABELS[self.rank],
            "color": "red" if self.suit in ("H", "D") else "black",
        }


def _card_sort_key(card: PDKCard) -> tuple[int, int]:
    return (card.rank, SUIT_ORDER[card.suit])


def sort_cards_desc(cards: Sequence[PDKCard]) -> list[PDKCard]:
    return sorted(cards, key=_card_sort_key, reverse=True)


def build_paodekuai_deck() -> list[PDKCard]:
    """Build the authentic 48-card 16-card Paodekuai deck.

    Contains:
    - Ranks 3..K in all 4 suits (44 cards)
    - Three Aces: ♥A, ♣A, ♦A (removes ♠A)
    - One Two: ♠2 (highest single card; removes ♥2, ♣2, ♦2)
    Total: 48 cards (16 per player for 3 players).
    """
    deck: list[PDKCard] = []
    for rank in range(3, 14):
        rlabel = RANK_LABELS[rank]
        for suit in SUITS:
            deck.append(
                PDKCard(
                    id=f"{rlabel}{suit}",
                    rank=rank,
                    suit=suit,
                    label=f"{SUIT_SYMBOLS[suit]}{rlabel}",
                )
            )
    # Three Aces (H, C, D)
    for suit in ("H", "C", "D"):
        deck.append(
            PDKCard(
                id=f"A{suit}",
                rank=14,
                suit=suit,
                label=f"{SUIT_SYMBOLS[suit]}A",
            )
        )
    # Single highest 2 (♠2)
    deck.append(PDKCard(id="2S", rank=15, suit="S", label="♠2"))
    return deck


@dataclass(frozen=True, slots=True)
class PDKPattern:
    """Evaluated Paodekuai card combination."""

    hand_type: str
    label: str
    main_rank: int
    chain_len: int
    card_count: int
    core_ranks: tuple[int, ...] = ()
    short_finish: bool = False

    @property
    def is_bomb(self) -> bool:
        return self.hand_type == "bomb"

    @property
    def family(self) -> str:
        """Comparison family so short-wing finishing triples/airplanes beat full ones."""
        if self.hand_type in {"triple", "triple_one", "triple_two"}:
            return "triple_family"
        return self.hand_type


def _find_consecutive_runs(
    ranks: Sequence[int], run_len: int
) -> list[tuple[int, ...]]:
    """Return all consecutive ascending runs of length ``run_len`` with rank <= A (14)."""
    eligible = sorted(r for r in set(ranks) if r <= 14)
    if len(eligible) < run_len:
        return []
    runs: list[tuple[int, ...]] = []
    for idx in range(len(eligible) - run_len + 1):
        window = eligible[idx : idx + run_len]
        if window[-1] - window[0] == run_len - 1:
            runs.append(tuple(window))
    return runs


def analyze_all_patterns(
    cards: Sequence[PDKCard],
    *,
    is_emptying: bool = False,
) -> list[PDKPattern]:
    """Return all valid Paodekuai interpretations for ``cards``.

    ``is_emptying`` must be True ONLY when ``cards`` is the player's entire
    remaining hand; this unlocks short-wing finishing plays (bare triple,
    triple+1, and short-wing airplanes).
    """
    n = len(cards)
    if n == 0:
        return []

    counts: Counter[int] = Counter(c.rank for c in cards)
    unique_ranks = sorted(counts.keys())
    freq_sorted = sorted(counts.values())
    patterns: list[PDKPattern] = []

    # 1. Single
    if n == 1:
        r = unique_ranks[0]
        patterns.append(
            PDKPattern("single", HAND_TYPE_LABELS["single"], r, 1, 1, (r,))
        )
        return patterns

    # 2. Pair
    if n == 2:
        if len(unique_ranks) == 1:
            r = unique_ranks[0]
            patterns.append(
                PDKPattern("pair", HAND_TYPE_LABELS["pair"], r, 1, 2, (r,))
            )
        return patterns

    # 3. Bare triple (ONLY when emptying last cards)
    if n == 3:
        if is_emptying and len(unique_ranks) == 1:
            r = unique_ranks[0]
            patterns.append(
                PDKPattern(
                    "triple",
                    HAND_TYPE_LABELS["triple"],
                    r,
                    1,
                    3,
                    (r,),
                    short_finish=True,
                )
            )
        return patterns

    # 4. Bomb (4-of-a-kind) / Triple+1 (ONLY when emptying) / 2-Pair Straight (连对)
    if n == 4:
        if len(unique_ranks) == 1:
            r = unique_ranks[0]
            patterns.append(
                PDKPattern("bomb", HAND_TYPE_LABELS["bomb"], r, 1, 4, (r,))
            )
            return patterns
        if is_emptying and freq_sorted == [1, 3]:
            tri = next(r for r, c in counts.items() if c == 3)
            patterns.append(
                PDKPattern(
                    "triple_one",
                    HAND_TYPE_LABELS["triple_one"],
                    tri,
                    1,
                    4,
                    (tri,),
                    short_finish=True,
                )
            )
        if (
            len(unique_ranks) == 2
            and all(v == 2 for v in counts.values())
            and unique_ranks[-1] <= 14
            and unique_ranks[1] - unique_ranks[0] == 1
        ):
            patterns.append(
                PDKPattern(
                    "pair_straight",
                    HAND_TYPE_LABELS["pair_straight"],
                    unique_ranks[-1],
                    2,
                    4,
                    tuple(unique_ranks),
                )
            )
        return patterns

    # 5. Triple + 2 kickers (any 2 cards, not 4-of-a-kind + 1)
    if n == 5 and freq_sorted in ([1, 1, 3], [2, 3]):
        tri = next(r for r, c in counts.items() if c == 3)
        patterns.append(
            PDKPattern(
                "triple_two",
                HAND_TYPE_LABELS["triple_two"],
                tri,
                1,
                5,
                (tri,),
            )
        )

    # 6. Straight (5+ consecutive singles, max rank <= A)
    if (
        n >= 5
        and len(unique_ranks) == n
        and unique_ranks[-1] <= 14
        and unique_ranks[-1] - unique_ranks[0] == n - 1
    ):
        patterns.append(
            PDKPattern(
                "straight",
                HAND_TYPE_LABELS["straight"],
                unique_ranks[-1],
                n,
                n,
                tuple(unique_ranks),
            )
        )

    # 7. Consecutive Pairs (2+ consecutive pairs, max rank <= A)
    if (
        n >= 4
        and n % 2 == 0
        and all(v == 2 for v in counts.values())
        and unique_ranks[-1] <= 14
        and unique_ranks[-1] - unique_ranks[0] == (n // 2) - 1
    ):
        k = n // 2
        patterns.append(
            PDKPattern(
                "pair_straight",
                HAND_TYPE_LABELS["pair_straight"],
                unique_ranks[-1],
                k,
                n,
                tuple(unique_ranks),
            )
        )

    # 8. Airplane (k >= 2 consecutive triples + 2k kickers; or < 2k kickers ONLY when emptying)
    tri_candidates = [r for r, c in counts.items() if c >= 3 and r <= 14]
    if len(tri_candidates) >= 2:
        # Full airplane: n == 5 * k
        if n >= 10 and n % 5 == 0:
            k = n // 5
            runs = _find_consecutive_runs(tri_candidates, k)
            for run in reversed(runs):
                patterns.append(
                    PDKPattern(
                        "airplane",
                        HAND_TYPE_LABELS["airplane"],
                        run[-1],
                        k,
                        n,
                        run,
                        short_finish=False,
                    )
                )
        # Short-wing airplane ONLY when emptying hand: 3*k <= n < 5*k
        if is_emptying and n >= 6:
            max_k = min(len(tri_candidates), n // 3)
            for k in range(max_k, 1, -1):
                if 3 * k <= n < 5 * k:
                    runs = _find_consecutive_runs(tri_candidates, k)
                    for run in reversed(runs):
                        patterns.append(
                            PDKPattern(
                                "airplane",
                                "飞机（尾牌）",
                                run[-1],
                                k,
                                n,
                                run,
                                short_finish=True,
                            )
                        )

    return patterns


def can_beat(play: PDKPattern, target: PDKPattern) -> bool:
    """Return True if ``play`` strictly beats ``target`` under Paodekuai rules."""
    if play.is_bomb:
        if not target.is_bomb:
            return True
        return play.main_rank > target.main_rank
    if target.is_bomb:
        return False

    # Triples: full triple_two beats triple_two; short-finish triple/triple_one can beat triple_two!
    if play.family == "triple_family" and target.family == "triple_family":
        if not play.short_finish and target.hand_type != "triple_two":
            return False
        return play.main_rank > target.main_rank

    if play.hand_type == "airplane" and target.hand_type == "airplane":
        return play.chain_len == target.chain_len and play.main_rank > target.main_rank

    return (
        play.hand_type == target.hand_type
        and play.chain_len == target.chain_len
        and play.card_count == target.card_count
        and play.main_rank > target.main_rank
    )


def analyze_play(
    cards: Sequence[PDKCard],
    *,
    target: PDKPattern | None = None,
    is_emptying: bool = False,
) -> PDKPattern | None:
    """Evaluate ``cards``; when ``target`` is provided, pick an interpretation beating it."""
    patterns = analyze_all_patterns(cards, is_emptying=is_emptying)
    if not patterns:
        return None
    if target is None:
        return patterns[0]
    for pat in patterns:
        if can_beat(pat, target):
            return pat
    return None


def _order_played_cards(
    cards: Sequence[PDKCard], pattern: PDKPattern
) -> list[PDKCard]:
    """Order core cards before kickers for clean visual presentation."""
    if pattern.hand_type in {"triple_one", "triple_two", "airplane"}:
        core_set = set(pattern.core_ranks)
        taken: Counter[int] = Counter()
        core_cards: list[PDKCard] = []
        wings: list[PDKCard] = []
        for card in sort_cards_desc(cards):
            if card.rank in core_set and taken[card.rank] < 3:
                core_cards.append(card)
                taken[card.rank] += 1
            else:
                wings.append(card)
        return core_cards + wings
    return sort_cards_desc(cards)


def _group_hand(hand: Sequence[PDKCard]) -> dict[int, list[PDKCard]]:
    grouped: dict[int, list[PDKCard]] = defaultdict(list)
    for card in sort_cards_desc(hand):
        grouped[card.rank].append(card)
    return grouped


def _pick_kickers(
    grouped: dict[int, list[PDKCard]],
    exclude_quota: Mapping[int, int],
    needed: int,
    *,
    forbid_core_ranks: bool = False,
    must_include_id: str | None = None,
) -> list[PDKCard] | None:
    """Pick ``needed`` lowest-cost kicker cards without breaking bombs if avoidable."""
    if needed <= 0:
        return []
    pool: list[tuple[int, int, PDKCard]] = []
    forced_card: PDKCard | None = None
    for rank in sorted(grouped.keys()):
        used = exclude_quota.get(rank, 0)
        if forbid_core_ranks and used > 0:
            continue
        left = grouped[rank][used:]
        if not left:
            continue
        orig_len = len(grouped[rank])
        if orig_len == 4 and used == 0:
            priority = 4
        elif len(left) == 1:
            priority = 0
        elif len(left) == 2:
            priority = 1
        else:
            priority = 2
        for idx, card in enumerate(left):
            if must_include_id is not None and card.id == must_include_id:
                forced_card = card
                continue
            pool.append((priority + (1 if idx > 0 else 0), rank, card))

    chosen: list[PDKCard] = []
    if forced_card is not None:
        chosen.append(forced_card)
    rem_needed = needed - len(chosen)
    if len(pool) < rem_needed:
        return None
    pool.sort(key=lambda item: (item[0], item[1]))
    chosen.extend(item[2] for item in pool[:rem_needed])
    return chosen


def find_beating_plays(
    hand: Sequence[PDKCard],
    target: PDKPattern,
    *,
    next_has_one_card: bool = False,
) -> list[tuple[list[PDKCard], PDKPattern]]:
    """Enumerate all clean legal plays from ``hand`` that strictly beat ``target``.

    Respects:
    - 报单顶大: if ``next_has_one_card`` is True, any single play MUST be max rank in hand.
    - Short-wing finishing plays when emptying the entire remaining hand.
    - Bombs beat any non-bomb or lower bomb.
    """
    if not hand:
        return []

    grouped = _group_hand(hand)
    ranks_asc = sorted(grouped.keys())
    max_hand_rank = ranks_asc[-1]
    hand_len = len(hand)
    results: list[tuple[list[PDKCard], PDKPattern]] = []
    seen_ids: set[frozenset[str]] = set()

    def _add(cards: Sequence[PDKCard]) -> None:
        key = frozenset(c.id for c in cards)
        if key in seen_ids:
            return
        is_emp = len(cards) == hand_len
        pat = analyze_play(cards, target=target, is_emptying=is_emp)
        if pat is None:
            return
        if pat.hand_type == "single" and next_has_one_card and pat.main_rank != max_hand_rank:
            return
        seen_ids.add(key)
        results.append((_order_played_cards(cards, pat), pat))

    # Fast path: can the entire remaining hand beat target directly?
    _add(hand)

    t_type = target.hand_type
    t_rank = target.main_rank
    t_len = target.chain_len

    if t_type == "single":
        for r in ranks_asc:
            if r > t_rank:
                if next_has_one_card and r != max_hand_rank:
                    continue
                _add([grouped[r][0]])

    elif t_type == "pair":
        for r in ranks_asc:
            if r > t_rank and len(grouped[r]) >= 2:
                _add(grouped[r][:2])

    elif t_type == "straight":
        eligible = [r for r in ranks_asc if r <= 14]
        for run in _find_consecutive_runs(eligible, t_len):
            if run[-1] > t_rank:
                _add([grouped[r][0] for r in run])

    elif t_type == "pair_straight":
        eligible = [r for r in ranks_asc if r <= 14 and len(grouped[r]) >= 2]
        for run in _find_consecutive_runs(eligible, t_len):
            if run[-1] > t_rank:
                cards: list[PDKCard] = []
                for r in run:
                    cards.extend(grouped[r][:2])
                _add(cards)

    elif target.family == "triple_family":
        for r in ranks_asc:
            if r > t_rank and len(grouped[r]) == 3:
                if hand_len >= 5:
                    kickers = _pick_kickers(
                        grouped, {r: 3}, 2, forbid_core_ranks=True
                    )
                    if kickers:
                        _add(grouped[r][:3] + kickers)
                elif hand_len in (3, 4):
                    # Emptying last 3 or 4 cards with triple / triple_one
                    _add(hand)

    elif t_type == "airplane":
        eligible = [r for r in ranks_asc if r <= 14 and len(grouped[r]) >= 3]
        for run in _find_consecutive_runs(eligible, t_len):
            if run[-1] > t_rank:
                quota = {r: 3 for r in run}
                base: list[PDKCard] = []
                for r in run:
                    base.extend(grouped[r][:3])
                needed_wings = 2 * t_len
                if hand_len >= 5 * t_len:
                    kickers = _pick_kickers(grouped, quota, needed_wings)
                    if kickers is not None:
                        _add(base + kickers)
                elif 3 * t_len <= hand_len < 5 * t_len:
                    _add(hand)

    # Bombs always beat non-bombs or lower bombs
    for r in ranks_asc:
        if len(grouped[r]) == 4 and (not target.is_bomb or r > t_rank):
            _add(grouped[r][:4])

    return results


def _generate_lead_candidates(
    hand: Sequence[PDKCard],
    *,
    must_include_id: str | None = None,
    next_has_one_card: bool = False,
) -> list[tuple[list[PDKCard], PDKPattern]]:
    """Generate clean legal lead candidates from ``hand``."""
    if not hand:
        return []

    grouped = _group_hand(hand)
    ranks_asc = sorted(grouped.keys())
    max_hand_rank = ranks_asc[-1]
    hand_len = len(hand)
    bomb_ranks = {r for r, clist in grouped.items() if len(clist) == 4}

    candidates: list[tuple[list[PDKCard], PDKPattern]] = []
    seen_ids: set[frozenset[str]] = set()

    def _add(cards: Sequence[PDKCard]) -> None:
        if must_include_id is not None and not any(c.id == must_include_id for c in cards):
            return
        key = frozenset(c.id for c in cards)
        if key in seen_ids:
            return
        is_emp = len(cards) == hand_len
        pat = analyze_play(cards, is_emptying=is_emp)
        if pat is None:
            return
        if pat.hand_type == "single" and next_has_one_card and pat.main_rank != max_hand_rank:
            return
        seen_ids.add(key)
        candidates.append((_order_played_cards(cards, pat), pat))

    def _pick_from_rank(rank: int, count: int) -> list[PDKCard]:
        clist = grouped[rank]
        if must_include_id is not None:
            matching = [c for c in clist if c.id == must_include_id]
            if matching:
                others = [c for c in clist if c.id != must_include_id]
                return matching + others[: count - 1]
        return clist[:count]

    # Fast check: entire remaining hand in one go!
    _add(hand)
    if len(candidates) == 1 and len(candidates[0][0]) == hand_len:
        return candidates

    # Airplanes (k >= 2 consecutive triples + 2k kickers)
    tri_ranks = [r for r in ranks_asc if r <= 14 and len(grouped[r]) >= 3 and r not in bomb_ranks]
    for run_len in range(len(tri_ranks), 1, -1):
        for run in _find_consecutive_runs(tri_ranks, run_len):
            base: list[PDKCard] = []
            for r in run:
                base.extend(_pick_from_rank(r, 3))
            quota = {r: 3 for r in run}
            need_id = (
                must_include_id
                if must_include_id is not None and not any(c.id == must_include_id for c in base)
                else None
            )
            kickers = _pick_kickers(grouped, quota, 2 * run_len, must_include_id=need_id)
            if kickers is not None:
                _add(base + kickers)

    # Consecutive pairs (2+ consecutive pairs, avoiding breaking bombs)
    pair_ranks = [r for r in ranks_asc if r <= 14 and 2 <= len(grouped[r]) <= 3]
    for run_len in range(min(len(pair_ranks), 10), 1, -1):
        for run in _find_consecutive_runs(pair_ranks, run_len):
            cards: list[PDKCard] = []
            for r in run:
                cards.extend(_pick_from_rank(r, 2))
            _add(cards)

    # Straights (5+ consecutive singles, avoiding bombs first)
    non_bomb_seq = [r for r in ranks_asc if r <= 14 and r not in bomb_ranks]
    for run_len in range(min(len(non_bomb_seq), 12), 4, -1):
        for run in _find_consecutive_runs(non_bomb_seq, run_len):
            _add([_pick_from_rank(r, 1)[0] for r in run])

    # Triple + 2 kickers
    for r in ranks_asc:
        if len(grouped[r]) == 3:
            base = _pick_from_rank(r, 3)
            need_id = (
                must_include_id
                if must_include_id is not None and not any(c.id == must_include_id for c in base)
                else None
            )
            kickers = _pick_kickers(
                grouped, {r: 3}, 2, forbid_core_ranks=True, must_include_id=need_id
            )
            if kickers is not None:
                _add(base + kickers)

    # Pure pairs
    for r in ranks_asc:
        if len(grouped[r]) == 2:
            _add(_pick_from_rank(r, 2))

    # Pure singles
    for r in ranks_asc:
        if len(grouped[r]) == 1:
            _add(_pick_from_rank(r, 1))

    # Fallback splits (pairs/triples if needed)
    for r in ranks_asc:
        if r not in bomb_ranks:
            _add(_pick_from_rank(r, 1))
            if len(grouped[r]) >= 2:
                _add(_pick_from_rank(r, 2))

    # Bombs
    for r in sorted(bomb_ranks):
        _add(grouped[r][:4])

    # Guaranteed fallback when must_include_id is locked inside a bomb
    if not candidates and must_include_id is not None:
        target_card = next((c for c in hand if c.id == must_include_id), None)
        if target_card is not None:
            _add([target_card])

    return candidates


def _score_lead_candidate(
    hand: Sequence[PDKCard],
    cards: Sequence[PDKCard],
    pat: PDKPattern,
    *,
    next_cards: int,
    min_enemy_cards: int,
) -> float:
    """Heuristic score for leading a play in Paodekuai (higher is better)."""
    if len(cards) == len(hand):
        return 10000.0

    grouped = _group_hand(hand)
    bomb_ranks = {r for r, clist in grouped.items() if len(clist) == 4}
    used_counts = Counter(c.rank for c in cards)
    breaks_bomb = any(r in bomb_ranks and used_counts[r] < 4 for r in used_counts)

    if pat.is_bomb:
        score = 110.0 - pat.main_rank if len(hand) <= 6 else -260.0 - pat.main_rank * 2.0
    else:
        type_bonus = {
            "airplane": 150.0,
            "pair_straight": 128.0,
            "straight": 122.0,
            "triple_two": 100.0,
            "pair": 58.0,
            "single": 40.0,
        }.get(pat.hand_type, 30.0)
        score = type_bonus + len(cards) * 9.0 - pat.main_rank * 4.5

        if pat.hand_type == "single":
            orig = len(grouped[pat.main_rank])
            if orig == 2:
                score -= 22.0
            elif orig == 3:
                score -= 35.0
            if next_cards == 1:
                # Prefer non-singles when next player has 1 card left!
                score -= 45.0
            elif min_enemy_cards == 1:
                score -= 25.0 - pat.main_rank * 2.5

        if pat.hand_type == "pair" and len(grouped[pat.main_rank]) == 3:
            score -= 24.0
        if pat.hand_type == "pair" and next_cards == 2:
            score -= 20.0

    if breaks_bomb:
        score -= 220.0
    return score


def _score_follow_candidate(
    hand: Sequence[PDKCard],
    cards: Sequence[PDKCard],
    pat: PDKPattern,
    *,
    urgent: bool,
) -> float:
    """Heuristic score for following a play in Paodekuai (higher is better)."""
    if len(cards) == len(hand):
        return 10000.0

    grouped = _group_hand(hand)
    bomb_ranks = {r for r, clist in grouped.items() if len(clist) == 4}
    used_counts = Counter(c.rank for c in cards)
    breaks_bomb = any(r in bomb_ranks and used_counts[r] < 4 for r in used_counts)

    if pat.is_bomb:
        # In PDK bombs also give instant +20 pts, so bombing is quite attractive when urgent or small hand
        base = 170.0 if (urgent or len(hand) <= 6) else -90.0
        return base - pat.main_rank * 2.0

    score = 220.0 - pat.main_rank * 7.5
    if pat.hand_type == "single":
        orig = len(grouped[pat.main_rank])
        if orig == 2:
            score -= 18.0 if not urgent else 5.0
        elif orig == 3:
            score -= 30.0 if not urgent else 8.0
    elif pat.hand_type == "pair" and len(grouped[pat.main_rank]) == 3:
        score -= 22.0 if not urgent else 6.0

    if breaks_bomb:
        score -= 240.0 if not urgent else 85.0
    return score


@dataclass(slots=True)
class PDKPlayer:
    """One seated player in a 3-player Paodekuai match."""

    id: str
    name: str
    is_ai: bool
    seat: int
    hand: list[PDKCard] = field(default_factory=list)
    passed: bool = False
    last_play: dict[str, Any] | None = None
    last_action: str = ""
    play_count: int = 0
    bomb_count: int = 0
    bomb_score: int = 0
    hand_score: int = 0
    was_spring: bool = False

    @property
    def total_score(self) -> int:
        return self.hand_score + self.bomb_score


def _parse_players(
    players: Sequence[Mapping[str, Any]],
    *,
    min_players: int,
    max_players: int,
    title: str,
) -> list[PDKPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError(f"{title}玩家列表无效")  # noqa: TRY004
    if not (min_players <= len(players) <= max_players):
        raise ValueError(f"{title}需要恰好 {min_players} 名玩家")
    parsed: list[tuple[int, int, PDKPlayer]] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家配置无效")  # noqa: TRY004
        pid = str(raw.get("id") or raw.get("seat_id") or "").strip()
        if not pid:
            raise ValueError(f"第 {idx + 1} 位玩家缺少有效的 id")
        if pid in seen_ids:
            raise ValueError(f"玩家 id 重复：{pid}")
        seen_ids.add(pid)
        raw_seat = raw.get("seat", idx)
        if not is_strict_int(raw_seat) or raw_seat < 0:
            raise ValueError(f"玩家 {pid} 的 seat 必须为非负整数")
        name = str(raw.get("name") or f"玩家{idx + 1}").strip() or f"玩家{idx + 1}"
        is_ai = bool(raw.get("is_ai", False))
        parsed.append(
            (raw_seat, idx, PDKPlayer(id=pid, name=name, is_ai=is_ai, seat=raw_seat))
        )
    parsed.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in parsed]


class PaodekuaiGame:
    """Authentic 3-player 16-card Paodekuai (跑得快) engine for V20 Multi Contract."""

    GAME_TYPE: str = "paodekuai"
    GAME_KIND: str = "multi"
    TITLE_ZH: str = "跑得快"
    MIN_PLAYERS: int = 3
    MAX_PLAYERS: int = 3
    DEFAULT_PLAYERS: int = 3
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        difficulty: str = "normal",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.difficulty: str = normalize_difficulty(difficulty)
        raw_mode = str(kwargs.get("mode") or "multi").strip().lower()
        if raw_mode != "multi":
            raise ValueError(f"跑得快仅支持 multi 模式，不支持：{raw_mode}")
        self.mode: str = "multi"
        self._rng = random.Random(seed)

        self.players: list[PDKPlayer] = _parse_players(
            players,
            min_players=self.MIN_PLAYERS,
            max_players=self.MAX_PLAYERS,
            title=self.TITLE_ZH,
        )
        self._player_map: dict[str, PDKPlayer] = {p.id: p for p in self.players}
        self._index_by_id: dict[str, int] = {
            p.id: idx for idx, p in enumerate(self.players)
        }

        self.phase: PaodekuaiPhase = "playing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.trick_number: int = 1
        self.bomb_count: int = 0
        self.spring: bool = False
        self.spring_victims: list[str] = []
        self.is_first_play: bool = True
        self.events: list[dict[str, Any]] = []
        self.status_text: str = ""

        self._table_pattern: PDKPattern | None = None
        self._table_cards: list[PDKCard] = []
        self._table_owner_id: str | None = None
        self._consecutive_passes: int = 0
        self._current_index: int = 0

        self._deal_deck()

    def _deal_deck(self) -> None:
        deck = build_paodekuai_deck()
        self._rng.shuffle(deck)
        for idx, player in enumerate(self.players):
            player.hand = sort_cards_desc(deck[idx * 16 : (idx + 1) * 16])
            if any(c.id == OPENING_CARD_ID for c in player.hand):
                self._current_index = idx

        starter = self.players[self._current_index]
        self.status_text = f"跑得快开局！{starter.name} 持有 ♠3 先手出牌（首手必须包含 ♠3）"
        self._record_event(
            {
                "kind": "deal",
                "starter_id": starter.id,
                "starter_name": starter.name,
                "text": self.status_text,
            }
        )

    def _record_event(self, event: dict[str, Any]) -> dict[str, Any]:
        entry = dict(event)
        entry["move"] = self.move_count
        self.events.append(entry)
        if len(self.events) > MAX_EVENTS:
            del self.events[:-MAX_EVENTS]
        return entry

    # ------------------------------------------------------------------
    # V20 Multi Contract Queries & Takeover
    # ------------------------------------------------------------------

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        return self.players[self._current_index].id

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        cur = self.players[self._current_index]
        return [cur.id] if cur.is_ai else []

    def takeover_player_as_ai(self, pid: str) -> bool:
        player = self._player_map.get(str(pid))
        if player is None or player.is_ai:
            return False
        player.is_ai = True
        self._record_event(
            {
                "kind": "takeover",
                "player_id": player.id,
                "player_name": player.name,
                "text": f"{player.name} 已由 AI 接管",
            }
        )
        return True

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _is_free_lead(self, player_id: str) -> bool:
        return self._table_pattern is None or self._table_owner_id == player_id

    def _next_player(self, player_id: str) -> PDKPlayer:
        idx = self._index_by_id[player_id]
        return self.players[(idx + 1) % len(self.players)]

    def _next_player_has_one_card(self, player_id: str) -> bool:
        return len(self._next_player(player_id).hand) == 1

    def _can_pass_for(self, player: PDKPlayer) -> bool:
        if self.finished or player.id != self.current_turn_player_id():
            return False
        if self._is_free_lead(player.id):
            return False
        assert self._table_pattern is not None
        beating = find_beating_plays(
            player.hand,
            self._table_pattern,
            next_has_one_card=self._next_player_has_one_card(player.id),
        )
        return len(beating) == 0

    def _compute_hint_play(self, player: PDKPlayer) -> list[str]:
        if self.finished or player.id != self.current_turn_player_id():
            return []
        next_one = self._next_player_has_one_card(player.id)
        min_enemy = min(
            len(p.hand) for p in self.players if p.id != player.id
        )
        if self._is_free_lead(player.id):
            must_id = OPENING_CARD_ID if self.is_first_play else None
            cands = _generate_lead_candidates(
                player.hand,
                must_include_id=must_id,
                next_has_one_card=next_one,
            )
            if not cands:
                return []
            best_cards, _ = max(
                cands,
                key=lambda item: _score_lead_candidate(
                    player.hand,
                    item[0],
                    item[1],
                    next_cards=len(self._next_player(player.id).hand),
                    min_enemy_cards=min_enemy,
                ),
            )
            return [c.id for c in best_cards]

        assert self._table_pattern is not None
        beating = find_beating_plays(
            player.hand,
            self._table_pattern,
            next_has_one_card=next_one,
        )
        if not beating:
            return []
        urgent = min_enemy <= 3
        best_cards, _ = max(
            beating,
            key=lambda item: _score_follow_candidate(
                player.hand, item[0], item[1], urgent=urgent
            ),
        )
        return [c.id for c in best_cards]

    # ------------------------------------------------------------------
    # Authoritative Action Application
    # ------------------------------------------------------------------

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已结束，无法继续操作")
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是字典对象")  # noqa: TRY004
        player = self._player_map.get(str(actor_id))
        if player is None:
            raise ValueError(f"未知玩家：{actor_id}")
        cur_id = self.current_turn_player_id()
        if player.id != cur_id:
            cur_name = self._player_map[cur_id].name if cur_id else ""
            raise ValueError(f"当前未轮到你出牌（正在等待 {cur_name}）")

        action = str(payload.get("action") or "").strip().lower()
        if action == "play":
            return self._apply_play(player, payload)
        if action == "pass":
            return self._apply_pass(player)
        raise ValueError(f"跑得快不支持操作：{action or '空'}")

    def _apply_play(
        self, player: PDKPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        raw_ids = (
            payload.get("card_ids")
            if "card_ids" in payload
            else payload.get("cards")
        )
        if (
            not isinstance(raw_ids, Sequence)
            or isinstance(raw_ids, (str, bytes))
            or len(raw_ids) == 0
        ):
            raise ValueError("请先选择要打出的手牌")

        card_ids: list[str] = []
        seen: set[str] = set()
        for item in raw_ids:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("卡牌编号格式无效")
            cid = item.strip()
            if cid in seen:
                raise ValueError(f"重复选择了同一张牌：{cid}")
            seen.add(cid)
            card_ids.append(cid)

        hand_by_id = {c.id: c for c in player.hand}
        selected: list[PDKCard] = []
        for cid in card_ids:
            card = hand_by_id.get(cid)
            if card is None:
                raise ValueError(f"手牌中不包含 {cid}")
            selected.append(card)

        if self.is_first_play and OPENING_CARD_ID not in seen:
            raise ValueError("首手出牌必须包含黑桃3（♠3）")

        free_lead = self._is_free_lead(player.id)
        is_emptying = len(selected) == len(player.hand)
        target = None if free_lead else self._table_pattern
        pattern = analyze_play(selected, target=target, is_emptying=is_emptying)
        if pattern is None:
            if not free_lead:
                base_pat = analyze_play(selected, is_emptying=is_emptying)
                if base_pat is not None:
                    raise ValueError("所选牌型无法压过当前桌面牌型")
            raise ValueError("所选牌组合不是合法的跑得快牌型")

        # 报单顶大 check (next player has 1 card left and we play a single)
        next_player = self._next_player(player.id)
        if pattern.hand_type == "single" and len(next_player.hand) == 1:
            max_rank = max(c.rank for c in player.hand)
            if pattern.main_rank < max_rank:
                raise ValueError("下家已报单，出单张必须顶大（打出手中最大的单牌）")

        ordered = _order_played_cards(selected, pattern)
        if free_lead:
            for p in self.players:
                p.passed = False
                p.last_play = None

        # Remove played cards from hand
        player.hand = [c for c in player.hand if c.id not in seen]
        player.play_count += 1
        player.passed = False
        self.is_first_play = False
        self.move_count += 1

        play_record = {
            "player_id": player.id,
            "player_name": player.name,
            "hand_type": pattern.hand_type,
            "label": pattern.label,
            "main_rank": pattern.main_rank,
            "chain_len": pattern.chain_len,
            "card_count": pattern.card_count,
            "cards": [c.as_dict() for c in ordered],
        }
        player.last_play = play_record
        cards_str = " ".join(c.label for c in ordered)
        player.last_action = f"打出{pattern.label} {cards_str}"

        self._table_pattern = pattern
        self._table_cards = ordered
        self._table_owner_id = player.id
        self._consecutive_passes = 0

        # Instant bomb bonus points!
        bomb_bonus = 0
        if pattern.is_bomb:
            self.bomb_count += 1
            player.bomb_count += 1
            for other in self.players:
                if other.id == player.id:
                    continue
                other.bomb_score -= BOMB_BONUS_PER_OPPONENT
                player.bomb_score += BOMB_BONUS_PER_OPPONENT
                bomb_bonus += BOMB_BONUS_PER_OPPONENT

        if len(player.hand) == 0:
            self._finish_match(player)
            ev = self._record_event(
                {
                    "kind": "play",
                    "player_id": player.id,
                    "player_name": player.name,
                    "hand_type": pattern.hand_type,
                    "label": pattern.label,
                    "cards": [c.as_dict() for c in ordered],
                    "bomb_bonus": bomb_bonus,
                    "finished": True,
                    "text": self.status_text,
                }
            )
            return {
                "ok": True,
                "action": "play",
                "player_id": player.id,
                "hand_type": pattern.hand_type,
                "cards": [c.id for c in ordered],
                "bomb_bonus": bomb_bonus,
                "finished": True,
                "winner": self.winner,
                "event": ev,
            }

        # Advance turn to next player
        self._current_index = (self._current_index + 1) % len(self.players)
        upcoming = self.players[self._current_index]
        alert = "（报单！）" if len(player.hand) == 1 else ""
        bomb_msg = f"（炸弹现结 +{bomb_bonus} 分！）" if bomb_bonus > 0 else ""
        self.status_text = (
            f"{player.name} 打出{pattern.label} {cards_str}{bomb_msg}{alert}，轮到 {upcoming.name}"
        )
        ev = self._record_event(
            {
                "kind": "play",
                "player_id": player.id,
                "player_name": player.name,
                "hand_type": pattern.hand_type,
                "label": pattern.label,
                "cards": [c.as_dict() for c in ordered],
                "bomb_bonus": bomb_bonus,
                "single_alert": len(player.hand) == 1,
                "next_player_id": upcoming.id,
                "text": self.status_text,
            }
        )
        return {
            "ok": True,
            "action": "play",
            "player_id": player.id,
            "hand_type": pattern.hand_type,
            "cards": [c.id for c in ordered],
            "bomb_bonus": bomb_bonus,
            "finished": False,
            "next_player_id": upcoming.id,
            "event": ev,
        }

    def _apply_pass(self, player: PDKPlayer) -> dict[str, Any]:
        if self._is_free_lead(player.id):
            raise ValueError("当前由你领出，不能过牌")
        assert self._table_pattern is not None
        beating = find_beating_plays(
            player.hand,
            self._table_pattern,
            next_has_one_card=self._next_player_has_one_card(player.id),
        )
        if beating:
            raise ValueError("有大必管：手中有能压过上家的牌，不能过牌")

        self.move_count += 1
        player.passed = True
        player.last_action = "要不起（过）"
        self._consecutive_passes += 1

        self._current_index = (self._current_index + 1) % len(self.players)
        upcoming = self.players[self._current_index]
        trick_won = False
        if self._consecutive_passes >= len(self.players) - 1:
            trick_won = True
            if self._table_owner_id is not None:
                self._current_index = self._index_by_id[self._table_owner_id]
                upcoming = self.players[self._current_index]
            self._table_pattern = None
            self._table_cards = []
            self._table_owner_id = None
            self._consecutive_passes = 0
            self.trick_number += 1
            for p in self.players:
                p.passed = False
                p.last_play = None

        if trick_won:
            self.status_text = (
                f"{player.name} 要不起，{upcoming.name} 获得牌权自由出牌"
            )
        else:
            self.status_text = f"{player.name} 要不起，轮到 {upcoming.name}"

        ev = self._record_event(
            {
                "kind": "pass",
                "player_id": player.id,
                "player_name": player.name,
                "trick_won": trick_won,
                "next_player_id": upcoming.id,
                "text": self.status_text,
            }
        )
        return {
            "ok": True,
            "action": "pass",
            "player_id": player.id,
            "trick_won": trick_won,
            "next_player_id": upcoming.id,
            "finished": False,
            "event": ev,
        }

    def _finish_match(self, winner: PDKPlayer) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner.id
        self.winner_ids = [winner.id]

        victims: list[str] = []
        for opp in self.players:
            if opp.id == winner.id:
                continue
            rem = len(opp.hand)
            if opp.play_count == 0 and rem > 0:
                opp.was_spring = True
                victims.append(opp.id)
                penalty = rem * 2
            else:
                penalty = rem
            opp.hand_score = -penalty
            winner.hand_score += penalty

        self.spring_victims = victims
        self.spring = bool(victims)
        spring_note = "（触发春天双倍结算！）" if self.spring else ""
        self.status_text = (
            f"{winner.name} 率先出完手牌获胜{spring_note}！最终得分 {winner.total_score:+d} 分"
        )

    # ------------------------------------------------------------------
    # Smart 0-Token AI
    # ------------------------------------------------------------------

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None:
        if self.finished:
            return None
        pending = self.pending_ai_ids()
        if not pending:
            return None
        target_id = pending[0] if ai_id is None else str(ai_id)
        if target_id not in pending:
            return None

        player = self._player_map[target_id]
        next_player = self._next_player(player.id)
        next_one = len(next_player.hand) == 1
        min_enemy = min(len(p.hand) for p in self.players if p.id != player.id)

        if self._is_free_lead(player.id):
            must_id = OPENING_CARD_ID if self.is_first_play else None
            cands = _generate_lead_candidates(
                player.hand,
                must_include_id=must_id,
                next_has_one_card=next_one,
            )
            scored = [
                (
                    _score_lead_candidate(
                        player.hand,
                        cards,
                        pat,
                        next_cards=len(next_player.hand),
                        min_enemy_cards=min_enemy,
                    ),
                    cards,
                )
                for cards, pat in cands
            ]
            scored.sort(key=lambda item: item[0], reverse=True)
            chosen_cards = self._select_by_difficulty(scored)
            return self.apply_action(
                player.id,
                {"action": "play", "card_ids": [c.id for c in chosen_cards]},
            )

        assert self._table_pattern is not None
        beating = find_beating_plays(
            player.hand,
            self._table_pattern,
            next_has_one_card=next_one,
        )
        if not beating:
            return self.apply_action(player.id, {"action": "pass"})

        # Must-beat: always play one of the legal beating options
        urgent = min_enemy <= 3
        scored = [
            (
                _score_follow_candidate(player.hand, cards, pat, urgent=urgent),
                cards,
            )
            for cards, pat in beating
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        chosen_cards = self._select_by_difficulty(scored)
        return self.apply_action(
            player.id,
            {"action": "play", "card_ids": [c.id for c in chosen_cards]},
        )

    def _select_by_difficulty(
        self, scored: list[tuple[float, list[PDKCard]]]
    ) -> list[PDKCard]:
        if len(scored) == 1 or scored[0][0] >= 9000.0:
            return scored[0][1]
        if self.difficulty == "hard":
            return scored[0][1]
        if self.difficulty == "normal":
            top_k = min(2, len(scored))
            if top_k > 1 and scored[0][0] - scored[1][0] <= 18.0 and self._rng.random() < 0.25:
                return scored[1][1]
            return scored[0][1]
        # easy: pick among top 3 candidates with mild randomness
        top_k = min(3, len(scored))
        return scored[self._rng.randrange(top_k)][1]

    # ------------------------------------------------------------------
    # Zero-Leak Serialization & Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        viewer = self._player_map.get(str(viewer_id)) if viewer_id else None
        cur_id = self.current_turn_player_id()
        can_act = bool(
            not self.finished and viewer is not None and viewer.id == cur_id
        )

        players_view: list[dict[str, Any]] = []
        for p in self.players:
            p_info: dict[str, Any] = {
                "id": p.id,
                "name": p.name,
                "is_ai": p.is_ai,
                "seat": p.seat,
                "is_current": (not self.finished and p.id == cur_id),
                "hand_count": len(p.hand),
                "passed": p.passed,
                "last_play": (
                    {
                        **p.last_play,
                        "cards": [dict(c) for c in p.last_play["cards"]],
                    }
                    if p.last_play is not None
                    else None
                ),
                "last_action": p.last_action,
                "play_count": p.play_count,
                "bomb_count": p.bomb_count,
                "bomb_score": p.bomb_score,
                "hand_score": p.hand_score,
                "score": p.total_score,
                "is_single_alert": len(p.hand) == 1,
                "was_spring": p.was_spring,
            }
            if self.finished:
                p_info["revealed_hand"] = [c.as_dict() for c in p.hand]
            players_view.append(p_info)

        if viewer is not None:
            my_hand = [c.as_dict() for c in viewer.hand]
            can_pass = self._can_pass_for(viewer) if can_act else False
            must_beat = bool(
                can_act and not self._is_free_lead(viewer.id) and not can_pass
            )
            hint_play = self._compute_hint_play(viewer) if can_act else []
            next_single_warning = bool(
                can_act and self._next_player_has_one_card(viewer.id)
            )
        else:
            my_hand = []
            can_pass = False
            must_beat = False
            hint_play = []
            next_single_warning = False

        table_play = None
        if self._table_pattern is not None and self._table_owner_id is not None:
            owner = self._player_map[self._table_owner_id]
            table_play = {
                "player_id": owner.id,
                "player_name": owner.name,
                "hand_type": self._table_pattern.hand_type,
                "label": self._table_pattern.label,
                "main_rank": self._table_pattern.main_rank,
                "chain_len": self._table_pattern.chain_len,
                "card_count": self._table_pattern.card_count,
                "cards": [c.as_dict() for c in self._table_cards],
            }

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
            "move_count": self.move_count,
            "round": self.trick_number,
            "status_text": self.status_text,
            "viewer_id": viewer.id if viewer is not None else "",
            "current_turn_player_id": cur_id,
            "pending_ai_ids": self.pending_ai_ids(),
            "can_act": can_act,
            "is_first_play": self.is_first_play,
            "must_include_card_id": (
                OPENING_CARD_ID if (can_act and self.is_first_play) else None
            ),
            "next_player_single_warning": next_single_warning,
            "table_play": table_play,
            "players": players_view,
            "my_hand": my_hand,
            "can_pass": can_pass,
            "must_beat": must_beat,
            "hint_play": hint_play,
            "bomb_count": self.bomb_count,
            "spring": self.spring,
            "spring_victims": list(self.spring_victims),
            "events": [dict(ev) for ev in self.events[-30:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        scores = {p.id: p.total_score for p in self.players}
        score_parts = [
            f"{p.name}: {p.total_score:+d}分（余{len(p.hand)}张）"
            for p in sorted(self.players, key=lambda x: x.total_score, reverse=True)
        ]
        highlights: list[str] = []
        if self.winner and self.winner in self._player_map:
            highlights.append(f"胜者：{self._player_map[self.winner].name}")
        if self.bomb_count > 0:
            highlights.append(f"全场共打出 {self.bomb_count} 个炸弹")
        if self.spring:
            victim_names = "、".join(
                self._player_map[vid].name for vid in self.spring_victims
            )
            highlights.append(f"触发春天双倍结算（{victim_names} 0张出牌）")
        return {
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "score_text": " | ".join(score_parts),
            "scores": scores,
            "highlights": highlights,
            "move_count": self.move_count,
            "bomb_count": self.bomb_count,
            "spring": self.spring,
        }
