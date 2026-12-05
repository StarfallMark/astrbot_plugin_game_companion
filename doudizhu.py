from __future__ import annotations

import random
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

DoudizhuSuit = Literal["S", "H", "C", "D", "J"]
DoudizhuPhase = Literal["bidding", "playing", "finished"]
DoudizhuRole = Literal["landlord", "farmer", ""]

MIN_PLAYERS = 3
MAX_PLAYERS = 3
DEFAULT_TARGET_PLAYERS = 3
MAX_EVENTS = 100

SUITS: tuple[Literal["S", "H", "C", "D"], ...] = ("S", "H", "C", "D")
SUIT_SYMBOLS: dict[str, str] = {
    "S": "♠",
    "H": "♥",
    "C": "♣",
    "D": "♦",
    "J": "",
}
SUIT_ORDER: dict[str, int] = {
    "J": 5,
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
    16: "小王",
    17: "大王",
}

HAND_TYPE_LABELS: dict[str, str] = {
    "single": "单张",
    "pair": "对子",
    "triple": "三张",
    "triple_one": "三带一",
    "triple_pair": "三带对",
    "straight": "顺子",
    "pair_straight": "连对",
    "airplane": "飞机",
    "airplane_singles": "飞机带单",
    "airplane_pairs": "飞机带对",
    "four_two_singles": "四带二单",
    "four_two_pairs": "四带两对",
    "bomb": "炸弹",
    "rocket": "王炸",
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class DoudizhuCard:
    """One immutable card in a standard 54-card Dou Dizhu deck."""

    id: str
    rank: int
    suit: DoudizhuSuit
    label: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "rank": self.rank,
            "suit": self.suit,
            "label": self.label,
        }


def _card_sort_key(card: DoudizhuCard) -> tuple[int, int]:
    return (card.rank, SUIT_ORDER.get(card.suit, 0))


def sort_cards_desc(cards: Sequence[DoudizhuCard]) -> list[DoudizhuCard]:
    return sorted(cards, key=_card_sort_key, reverse=True)


def build_doudizhu_deck() -> list[DoudizhuCard]:
    """Build a fresh 54-card Dou Dizhu deck with unique card IDs."""
    deck: list[DoudizhuCard] = []
    for rank in range(3, 16):
        rlabel = RANK_LABELS[rank]
        for suit in SUITS:
            deck.append(
                DoudizhuCard(
                    id=f"{rlabel}{suit}",
                    rank=rank,
                    suit=suit,
                    label=f"{SUIT_SYMBOLS[suit]}{rlabel}",
                )
            )
    deck.append(DoudizhuCard(id="SJ", rank=16, suit="J", label="小王"))
    deck.append(DoudizhuCard(id="BJ", rank=17, suit="J", label="大王"))
    return deck


@dataclass(frozen=True, slots=True)
class HandPattern:
    """Evaluated Dou Dizhu card combination."""

    hand_type: str
    label: str
    main_rank: int
    chain_len: int
    card_count: int
    core_ranks: tuple[int, ...] = ()

    @property
    def is_bomb(self) -> bool:
        return self.hand_type == "bomb"

    @property
    def is_rocket(self) -> bool:
        return self.hand_type == "rocket"


def _find_consecutive_runs(
    ranks: Sequence[int], run_len: int
) -> list[tuple[int, ...]]:
    """Return all consecutive runs of length ``run_len`` within sorted ``ranks`` (<= 14)."""
    eligible = sorted(r for r in ranks if r <= 14)
    if len(eligible) < run_len:
        return []
    runs: list[tuple[int, ...]] = []
    for idx in range(len(eligible) - run_len + 1):
        window = eligible[idx : idx + run_len]
        if window[-1] - window[0] == run_len - 1:
            runs.append(tuple(window))
    return runs


def analyze_all_patterns(cards: Sequence[DoudizhuCard]) -> list[HandPattern]:
    """Return every valid Dou Dizhu hand interpretation for ``cards`` (cleanest first)."""
    n = len(cards)
    if n == 0:
        return []

    counts: Counter[int] = Counter(c.rank for c in cards)
    unique_ranks = sorted(counts.keys())
    freq_sorted = sorted(counts.values())
    patterns: list[HandPattern] = []

    if n == 1:
        r = unique_ranks[0]
        patterns.append(
            HandPattern("single", HAND_TYPE_LABELS["single"], r, 1, 1, (r,))
        )
        return patterns

    if n == 2:
        if set(unique_ranks) == {16, 17}:
            patterns.append(
                HandPattern("rocket", HAND_TYPE_LABELS["rocket"], 17, 1, 2, (17, 16))
            )
        elif len(unique_ranks) == 1:
            r = unique_ranks[0]
            patterns.append(
                HandPattern("pair", HAND_TYPE_LABELS["pair"], r, 1, 2, (r,))
            )
        return patterns

    if n == 3:
        if len(unique_ranks) == 1:
            r = unique_ranks[0]
            patterns.append(
                HandPattern("triple", HAND_TYPE_LABELS["triple"], r, 1, 3, (r,))
            )
        return patterns

    if n == 4:
        if len(unique_ranks) == 1:
            r = unique_ranks[0]
            patterns.append(
                HandPattern("bomb", HAND_TYPE_LABELS["bomb"], r, 1, 4, (r,))
            )
        elif freq_sorted == [1, 3]:
            tri = next(r for r, c in counts.items() if c == 3)
            patterns.append(
                HandPattern(
                    "triple_one", HAND_TYPE_LABELS["triple_one"], tri, 1, 4, (tri,)
                )
            )
        return patterns

    if n == 5 and freq_sorted == [2, 3]:
        tri = next(r for r, c in counts.items() if c == 3)
        patterns.append(
            HandPattern(
                "triple_pair", HAND_TYPE_LABELS["triple_pair"], tri, 1, 5, (tri,)
            )
        )

    # Straight (>= 5 consecutive singles, max rank <= A)
    if (
        n >= 5
        and len(unique_ranks) == n
        and unique_ranks[-1] <= 14
        and unique_ranks[-1] - unique_ranks[0] == n - 1
    ):
        patterns.append(
            HandPattern(
                "straight",
                HAND_TYPE_LABELS["straight"],
                unique_ranks[-1],
                n,
                n,
                tuple(unique_ranks),
            )
        )

    # Pair straight (>= 3 consecutive pairs, max rank <= A)
    if (
        n >= 6
        and n % 2 == 0
        and all(v == 2 for v in counts.values())
        and unique_ranks[-1] <= 14
        and unique_ranks[-1] - unique_ranks[0] == (n // 2) - 1
    ):
        patterns.append(
            HandPattern(
                "pair_straight",
                HAND_TYPE_LABELS["pair_straight"],
                unique_ranks[-1],
                n // 2,
                n,
                tuple(unique_ranks),
            )
        )

    # Bare airplane (>= 2 consecutive triples, max rank <= A)
    if (
        n >= 6
        and n % 3 == 0
        and all(v == 3 for v in counts.values())
        and unique_ranks[-1] <= 14
        and unique_ranks[-1] - unique_ranks[0] == (n // 3) - 1
    ):
        patterns.append(
            HandPattern(
                "airplane",
                HAND_TYPE_LABELS["airplane"],
                unique_ranks[-1],
                n // 3,
                n,
                tuple(unique_ranks),
            )
        )

    # Airplane with single wings (n == 4 * k, k >= 2)
    if n >= 8 and n % 4 == 0:
        k = n // 4
        tri_candidates = [r for r, c in counts.items() if c >= 3 and r <= 14]
        runs = _find_consecutive_runs(tri_candidates, k)
        if runs:
            best_run = runs[-1]
            patterns.append(
                HandPattern(
                    "airplane_singles",
                    HAND_TYPE_LABELS["airplane_singles"],
                    best_run[-1],
                    k,
                    n,
                    best_run,
                )
            )

    # Airplane with pair wings (n == 5 * k, k >= 2)
    if n >= 10 and n % 5 == 0:
        k = n // 5
        tri_candidates = [r for r, c in counts.items() if c >= 3 and r <= 14]
        valid_runs: list[tuple[int, ...]] = []
        for run in _find_consecutive_runs(tri_candidates, k):
            rem = Counter(counts)
            for r in run:
                rem[r] -= 3
                if rem[r] == 0:
                    del rem[r]
            if all(cnt % 2 == 0 for cnt in rem.values()):
                valid_runs.append(run)
        if valid_runs:
            best_run = valid_runs[-1]
            patterns.append(
                HandPattern(
                    "airplane_pairs",
                    HAND_TYPE_LABELS["airplane_pairs"],
                    best_run[-1],
                    k,
                    n,
                    best_run,
                )
            )

    # Four with 2 singles (n == 6)
    if n == 6:
        quads = [r for r, c in counts.items() if c == 4]
        if quads:
            q = max(quads)
            patterns.append(
                HandPattern(
                    "four_two_singles",
                    HAND_TYPE_LABELS["four_two_singles"],
                    q,
                    1,
                    6,
                    (q,),
                )
            )

    # Four with 2 pairs (n == 8)
    if n == 8:
        quads = sorted((r for r, c in counts.items() if c == 4), reverse=True)
        for q in quads:
            rem = Counter(counts)
            del rem[q]
            if all(cnt % 2 == 0 for cnt in rem.values()):
                patterns.append(
                    HandPattern(
                        "four_two_pairs",
                        HAND_TYPE_LABELS["four_two_pairs"],
                        q,
                        1,
                        8,
                        (q,),
                    )
                )
                break

    return patterns


def can_beat(play: HandPattern, target: HandPattern) -> bool:
    """Return True if ``play`` strictly beats ``target`` under Dou Dizhu rules."""
    if play.is_rocket:
        return True
    if target.is_rocket:
        return False
    if play.is_bomb:
        if not target.is_bomb:
            return True
        return play.main_rank > target.main_rank
    return (
        play.hand_type == target.hand_type
        and play.chain_len == target.chain_len
        and play.card_count == target.card_count
        and play.main_rank > target.main_rank
    )


def analyze_hand(
    cards: Sequence[DoudizhuCard],
    target: HandPattern | None = None,
) -> HandPattern | None:
    """Analyze ``cards``; when ``target`` is set, pick an interpretation that beats it."""
    patterns = analyze_all_patterns(cards)
    if not patterns:
        return None
    if target is None:
        return patterns[0]
    for pat in patterns:
        if can_beat(pat, target):
            return pat
    return None


def _order_played_cards(
    cards: Sequence[DoudizhuCard], pattern: HandPattern
) -> list[DoudizhuCard]:
    """Arrange played cards cleanly with main core cards first, then wings."""
    core_set = set(pattern.core_ranks)
    if pattern.hand_type in {
        "triple_one",
        "triple_pair",
        "airplane_singles",
        "airplane_pairs",
        "four_two_singles",
        "four_two_pairs",
    }:
        core_quota = 4 if pattern.hand_type.startswith("four_") else 3
        taken: Counter[int] = Counter()
        core_cards: list[DoudizhuCard] = []
        wing_cards: list[DoudizhuCard] = []
        for card in sort_cards_desc(cards):
            if card.rank in core_set and taken[card.rank] < core_quota:
                core_cards.append(card)
                taken[card.rank] += 1
            else:
                wing_cards.append(card)
        return core_cards + wing_cards
    return sort_cards_desc(cards)


def _format_cards_brief(cards: Sequence[DoudizhuCard]) -> str:
    return " ".join(c.label for c in cards)


# ------------------------------------------------------------------
# Legal Beating Play Enumeration & Smart Hand Suggestion
# ------------------------------------------------------------------


def _group_hand(hand: Sequence[DoudizhuCard]) -> dict[int, list[DoudizhuCard]]:
    grouped: dict[int, list[DoudizhuCard]] = defaultdict(list)
    for card in sort_cards_desc(hand):
        grouped[card.rank].append(card)
    return grouped


def _pick_single_kickers(
    grouped: dict[int, list[DoudizhuCard]],
    exclude_quota: dict[int, int],
    needed: int,
) -> list[DoudizhuCard] | None:
    """Pick ``needed`` lowest-cost single kickers without breaking bombs/rockets if possible."""
    remaining: dict[int, list[DoudizhuCard]] = {}
    for rank, clist in grouped.items():
        used = exclude_quota.get(rank, 0)
        left = clist[used:]
        if left:
            remaining[rank] = left

    has_rocket = 16 in remaining and 17 in remaining
    # Prioritize pure singletons, then pairs, then triples, then bombs/jokers
    pool: list[tuple[int, int, DoudizhuCard]] = []
    for rank in sorted(remaining.keys()):
        left = remaining[rank]
        orig_len = len(grouped[rank])
        if rank in (16, 17) and has_rocket:
            priority = 5
        elif orig_len == 4 and exclude_quota.get(rank, 0) == 0:
            priority = 4
        elif len(left) == 1:
            priority = 0
        elif len(left) == 2:
            priority = 1
        else:
            priority = 2
        for idx, card in enumerate(left):
            # Avoid picking both jokers if another option exists
            p = priority + (1 if idx > 0 else 0)
            pool.append((p, rank, card))

    if len(pool) < needed:
        return None
    pool.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in pool[:needed]]


def _pick_pair_kickers(
    grouped: dict[int, list[DoudizhuCard]],
    exclude_quota: dict[int, int],
    needed_pairs: int,
) -> list[DoudizhuCard] | None:
    """Pick ``needed_pairs`` lowest-cost pairs from remaining cards."""
    pair_slots: list[tuple[int, int, list[DoudizhuCard]]] = []
    for rank in sorted(grouped.keys()):
        if rank >= 16:
            continue
        used = exclude_quota.get(rank, 0)
        left = grouped[rank][used:]
        if len(left) < 2:
            continue
        orig_len = len(grouped[rank])
        if orig_len == 4 and used == 0:
            priority = 3
        elif len(left) == 2:
            priority = 0
        else:
            priority = 1
        pair_slots.append((priority, rank, left[:2]))
        if len(left) >= 4:
            pair_slots.append((priority + 1, rank, left[2:4]))

    if len(pair_slots) < needed_pairs:
        return None
    pair_slots.sort(key=lambda item: (item[0], item[1]))
    chosen: list[DoudizhuCard] = []
    for _, _, pair in pair_slots[:needed_pairs]:
        chosen.extend(pair)
    return chosen


def find_beating_plays(
    hand: Sequence[DoudizhuCard],
    target: HandPattern,
) -> list[tuple[list[DoudizhuCard], HandPattern]]:
    """Enumerate clean legal plays from ``hand`` that strictly beat ``target``."""
    grouped = _group_hand(hand)
    ranks_asc = sorted(grouped.keys())
    results: list[tuple[list[DoudizhuCard], HandPattern]] = []
    seen_ids: set[frozenset[str]] = set()

    def _add_candidate(cards: list[DoudizhuCard]) -> None:
        key = frozenset(c.id for c in cards)
        if key in seen_ids:
            return
        pat = analyze_hand(cards, target)
        if pat is not None:
            seen_ids.add(key)
            results.append((_order_played_cards(cards, pat), pat))

    if target.is_rocket:
        return []

    t_type = target.hand_type
    t_rank = target.main_rank
    t_len = target.chain_len

    # 1. Matching-type non-bomb plays
    if t_type == "single":
        for r in ranks_asc:
            if r > t_rank:
                _add_candidate([grouped[r][0]])

    elif t_type == "pair":
        for r in ranks_asc:
            if r > t_rank and len(grouped[r]) >= 2:
                _add_candidate(grouped[r][:2])

    elif t_type == "triple":
        for r in ranks_asc:
            if r > t_rank and len(grouped[r]) >= 3:
                _add_candidate(grouped[r][:3])

    elif t_type == "triple_one":
        for r in ranks_asc:
            if r > t_rank and len(grouped[r]) >= 3:
                kickers = _pick_single_kickers(grouped, {r: 3}, 1)
                if kickers:
                    _add_candidate(grouped[r][:3] + kickers)

    elif t_type == "triple_pair":
        for r in ranks_asc:
            if r > t_rank and len(grouped[r]) >= 3:
                kickers = _pick_pair_kickers(grouped, {r: 3}, 1)
                if kickers:
                    _add_candidate(grouped[r][:3] + kickers)

    elif t_type == "straight":
        eligible = [r for r in ranks_asc if r <= 14]
        for run in _find_consecutive_runs(eligible, t_len):
            if run[-1] > t_rank:
                _add_candidate([grouped[r][0] for r in run])

    elif t_type == "pair_straight":
        eligible = [r for r in ranks_asc if r <= 14 and len(grouped[r]) >= 2]
        for run in _find_consecutive_runs(eligible, t_len):
            if run[-1] > t_rank:
                cards: list[DoudizhuCard] = []
                for r in run:
                    cards.extend(grouped[r][:2])
                _add_candidate(cards)

    elif t_type == "airplane":
        eligible = [r for r in ranks_asc if r <= 14 and len(grouped[r]) >= 3]
        for run in _find_consecutive_runs(eligible, t_len):
            if run[-1] > t_rank:
                cards = []
                for r in run:
                    cards.extend(grouped[r][:3])
                _add_candidate(cards)

    elif t_type == "airplane_singles":
        eligible = [r for r in ranks_asc if r <= 14 and len(grouped[r]) >= 3]
        for run in _find_consecutive_runs(eligible, t_len):
            if run[-1] > t_rank:
                quota = {r: 3 for r in run}
                kickers = _pick_single_kickers(grouped, quota, t_len)
                if kickers:
                    cards = []
                    for r in run:
                        cards.extend(grouped[r][:3])
                    cards.extend(kickers)
                    _add_candidate(cards)

    elif t_type == "airplane_pairs":
        eligible = [r for r in ranks_asc if r <= 14 and len(grouped[r]) >= 3]
        for run in _find_consecutive_runs(eligible, t_len):
            if run[-1] > t_rank:
                quota = {r: 3 for r in run}
                kickers = _pick_pair_kickers(grouped, quota, t_len)
                if kickers:
                    cards = []
                    for r in run:
                        cards.extend(grouped[r][:3])
                    cards.extend(kickers)
                    _add_candidate(cards)

    elif t_type == "four_two_singles":
        for r in ranks_asc:
            if r > t_rank and len(grouped[r]) == 4:
                kickers = _pick_single_kickers(grouped, {r: 4}, 2)
                if kickers:
                    _add_candidate(grouped[r][:4] + kickers)

    elif t_type == "four_two_pairs":
        for r in ranks_asc:
            if r > t_rank and len(grouped[r]) == 4:
                kickers = _pick_pair_kickers(grouped, {r: 4}, 2)
                if kickers:
                    _add_candidate(grouped[r][:4] + kickers)

    # 2. Bombs
    for r in ranks_asc:
        if len(grouped[r]) == 4:
            if not target.is_bomb or r > t_rank:
                _add_candidate(grouped[r][:4])

    # 3. Rocket
    if 16 in grouped and 17 in grouped:
        _add_candidate([grouped[17][0], grouped[16][0]])

    return results


def _generate_lead_candidates(
    hand: Sequence[DoudizhuCard],
) -> list[tuple[list[DoudizhuCard], HandPattern]]:
    """Generate structured lead candidates from ``hand`` (multi-card structures + basics)."""
    if not hand:
        return []

    # Fast check: entire remaining hand is one legal play!
    whole_pat = analyze_hand(hand)
    if whole_pat is not None:
        return [(_order_played_cards(hand, whole_pat), whole_pat)]

    grouped = _group_hand(hand)
    ranks_asc = sorted(grouped.keys())
    bomb_ranks = {r for r, clist in grouped.items() if len(clist) == 4}
    has_rocket = 16 in grouped and 17 in grouped

    candidates: list[tuple[list[DoudizhuCard], HandPattern]] = []
    seen_ids: set[frozenset[str]] = set()

    def _add(cards: list[DoudizhuCard]) -> None:
        key = frozenset(c.id for c in cards)
        if key in seen_ids:
            return
        pat = analyze_hand(cards)
        if pat is not None:
            seen_ids.add(key)
            candidates.append((_order_played_cards(cards, pat), pat))

    # Non-bomb ranks for building clean structures without breaking bombs
    tri_ranks = [r for r in ranks_asc if r <= 14 and len(grouped[r]) == 3]
    for run_len in range(len(tri_ranks), 1, -1):
        for run in _find_consecutive_runs(tri_ranks, run_len):
            base: list[DoudizhuCard] = []
            for r in run:
                base.extend(grouped[r][:3])
            quota = {r: 3 for r in run}
            pair_k = _pick_pair_kickers(grouped, quota, run_len)
            if pair_k:
                _add(base + pair_k)
            sing_k = _pick_single_kickers(grouped, quota, run_len)
            if sing_k:
                _add(base + sing_k)
            _add(base)

    # Pair straights (>= 3 pairs, avoiding bombs)
    pair_ranks = [r for r in ranks_asc if r <= 14 and 2 <= len(grouped[r]) <= 3]
    for run_len in range(min(len(pair_ranks), 10), 2, -1):
        for run in _find_consecutive_runs(pair_ranks, run_len):
            cards: list[DoudizhuCard] = []
            for r in run:
                cards.extend(grouped[r][:2])
            _add(cards)

    # Straights (>= 5 cards, avoiding bombs)
    non_bomb_seq = [r for r in ranks_asc if r <= 14 and r not in bomb_ranks]
    for run_len in range(min(len(non_bomb_seq), 12), 4, -1):
        for run in _find_consecutive_runs(non_bomb_seq, run_len):
            _add([grouped[r][0] for r in run])

    # Triples (with pair, with single, or bare)
    for r in ranks_asc:
        if len(grouped[r]) == 3:
            base = grouped[r][:3]
            pk = _pick_pair_kickers(grouped, {r: 3}, 1)
            if pk and pk[0].rank <= 13:
                _add(base + pk)
            sk = _pick_single_kickers(grouped, {r: 3}, 1)
            if sk and sk[0].rank <= 14:
                _add(base + sk)
            _add(base)

    # Pure pairs (and non-bomb pairs)
    for r in ranks_asc:
        if len(grouped[r]) == 2:
            _add(grouped[r][:2])

    # Pure singles (avoid splitting rocket unless needed)
    for r in ranks_asc:
        if len(grouped[r]) == 1 and not (has_rocket and r in (16, 17)):
            _add([grouped[r][0]])

    # Fallback: split pairs/triples if no pure singles
    for r in ranks_asc:
        if r not in bomb_ranks and not (has_rocket and r in (16, 17)):
            _add([grouped[r][0]])
            if len(grouped[r]) >= 2:
                _add(grouped[r][:2])

    # Bombs & rocket as last-resort leads
    for r in sorted(bomb_ranks):
        _add(grouped[r][:4])
    if has_rocket:
        _add([grouped[17][0], grouped[16][0]])

    return candidates


def _score_lead_candidate(
    hand: Sequence[DoudizhuCard],
    cards: list[DoudizhuCard],
    pat: HandPattern,
    *,
    partner_cards: int | None,
    min_enemy_cards: int,
) -> float:
    """Score a lead play (higher is better)."""
    if len(cards) == len(hand):
        return 10000.0

    grouped = _group_hand(hand)
    bomb_ranks = {r for r, clist in grouped.items() if len(clist) == 4}
    used_counts = Counter(c.rank for c in cards)
    breaks_bomb = any(
        r in bomb_ranks and used_counts[r] < 4 for r in used_counts
    )

    # Farmer feeding partner on last 1-2 cards
    if partner_cards == 1 and pat.hand_type == "single":
        return 500.0 - pat.main_rank * 8.0
    if partner_cards == 2 and pat.hand_type == "pair":
        return 500.0 - pat.main_rank * 8.0

    score = 0.0
    if pat.is_rocket:
        score = -400.0 if len(hand) > 4 else 120.0
    elif pat.is_bomb:
        score = -300.0 - pat.main_rank * 2.0 if len(hand) > 6 else 90.0 - pat.main_rank
    else:
        # Prefer shedding large low-rank multi-card combinations
        type_bonus = {
            "airplane_pairs": 140.0,
            "airplane_singles": 135.0,
            "airplane": 130.0,
            "pair_straight": 120.0,
            "straight": 115.0,
            "triple_pair": 95.0,
            "triple_one": 92.0,
            "triple": 78.0,
            "pair": 55.0,
            "single": 42.0,
            "four_two_singles": 10.0,
            "four_two_pairs": 10.0,
        }.get(pat.hand_type, 20.0)
        score = type_bonus + len(cards) * 8.0 - pat.main_rank * 4.5

        # Penalize breaking pure pairs/triples when leading a single
        if pat.hand_type == "single":
            orig = len(grouped[pat.main_rank])
            if orig == 2:
                score -= 22.0
            elif orig == 3:
                score -= 35.0
            if min_enemy_cards == 1:
                # Don't hand an easy tiny single to a 1-card opponent!
                score -= 60.0 - pat.main_rank * 3.5

        if pat.hand_type == "pair" and len(grouped[pat.main_rank]) == 3:
            score -= 25.0

    if breaks_bomb:
        score -= 180.0

    return score


def _score_follow_candidate(
    hand: Sequence[DoudizhuCard],
    cards: list[DoudizhuCard],
    pat: HandPattern,
    *,
    urgent: bool,
) -> float:
    """Score a beating play when following (higher is better)."""
    if len(cards) == len(hand):
        return 10000.0

    grouped = _group_hand(hand)
    bomb_ranks = {r for r, clist in grouped.items() if len(clist) == 4}
    used_counts = Counter(c.rank for c in cards)
    breaks_bomb = any(
        r in bomb_ranks and used_counts[r] < 4 for r in used_counts
    )

    if pat.is_rocket:
        return 120.0 if (urgent or len(hand) <= 5) else -220.0
    if pat.is_bomb:
        base = 160.0 if (urgent or len(hand) <= 6) else -150.0
        return base - pat.main_rank * 2.0

    score = 200.0 - pat.main_rank * 7.0
    if pat.hand_type == "single":
        orig = len(grouped[pat.main_rank])
        if orig == 2:
            score -= 18.0 if not urgent else 4.0
        elif orig == 3:
            score -= 32.0 if not urgent else 8.0
    elif pat.hand_type == "pair" and len(grouped[pat.main_rank]) == 3:
        score -= 22.0 if not urgent else 5.0

    if breaks_bomb:
        score -= 240.0 if not urgent else 80.0
    return score


def evaluate_bid_strength(hand: Sequence[DoudizhuCard]) -> float:
    """Estimate opening 17-card hand strength for 0/1/2/3 bidding."""
    grouped = _group_hand(hand)
    score = 0.0
    if 17 in grouped:
        score += 4.0
    if 16 in grouped:
        score += 3.0
    if 16 in grouped and 17 in grouped:
        score += 2.5
    score += len(grouped.get(15, [])) * 2.0
    score += len(grouped.get(14, [])) * 0.8
    score += len(grouped.get(13, [])) * 0.35

    for r, clist in grouped.items():
        if len(clist) == 4:
            score += 4.5
        elif len(clist) == 3 and r <= 14:
            score += 0.65

    eligible_seq = sorted(r for r in grouped if r <= 14)
    if _find_consecutive_runs(eligible_seq, 5):
        score += 0.9
    return score


# ------------------------------------------------------------------
# Seat Parsing & Game Engine
# ------------------------------------------------------------------


@dataclass(slots=True)
class DoudizhuSeat:
    """One seated player (human or AI) in a 3-player Dou Dizhu match."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    hand: list[DoudizhuCard] = field(default_factory=list)
    role: DoudizhuRole = ""
    bid: int | None = None
    last_play: dict[str, Any] | None = None
    passed: bool = False
    score_delta: int = 0
    last_action: str = ""


def _parse_seats(players: list[dict[str, Any]]) -> list[DoudizhuSeat]:
    if not isinstance(players, list) or not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"斗地主需要恰好 {MIN_PLAYERS} 名玩家")
    seats: list[DoudizhuSeat] = []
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
            DoudizhuSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class DoudizhuGame:
    """Server-authoritative 3-player Dou Dizhu (斗地主) engine.

    Privacy invariants:
    - Other players' hands are NEVER exposed in ``snapshot()``, ``events``, or ``last_fx``.
    - ``bottom_cards`` stays ``[]`` during ``bidding`` and is revealed once the landlord is decided.
    - Spectators (``viewer_number=None``) receive ``my_hand=[]``, ``hint_cards=[]``, ``legal_bids=[]``.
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
        self.game_type: str = "doudizhu"
        self.seats: list[DoudizhuSeat] = _parse_seats(players)
        self._seat_map: dict[str, DoudizhuSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)

        self.phase: DoudizhuPhase = "bidding"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""

        self.landlord_seat_id: str | None = None
        self.highest_bid: int = 0
        self._highest_bidder_index: int | None = None
        self._bids_taken: int = 0
        self._first_bidder_index: int = 0
        self.current_index: int = self._first_bidder_index

        self.multiplier: int = 1
        self.bomb_count: int = 0
        self.spring: bool = False
        self._landlord_play_count: int = 0
        self._farmer_play_count: int = 0

        self._table_pattern: HandPattern | None = None
        self._table_cards: list[DoudizhuCard] = []
        self._table_owner_seat_id: str | None = None
        self._consecutive_passes: int = 0

        # Deal 54-card deck: 17 each + 3 bottom cards
        deck = build_doudizhu_deck()
        self._rng.shuffle(deck)
        for idx, seat in enumerate(self.seats):
            seat.hand = sort_cards_desc(deck[idx * 17 : (idx + 1) * 17])
        self._bottom_cards: list[DoudizhuCard] = sort_cards_desc(deck[51:54])

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        first_seat = self.seats[self.current_index]
        self.summary: str = f"发牌完成！进入叫地主阶段，请 {first_seat.name} 选择叫分（0–3 分）"
        self._record_event(
            {
                "kind": "start",
                "current_seat_id": first_seat.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Properties & Shared Contract Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat(self) -> DoudizhuSeat:
        return self.seats[self.current_index]

    @property
    def current_seat_id(self) -> str | None:
        return None if self.finished else self.seats[self.current_index].seat_id

    def did_seat_win(self, seat_id: str) -> bool:
        if not self.finished or not self.winner:
            return False
        seat = self._seat_map.get(seat_id)
        if seat is None:
            return False
        if self.winner == "landlord":
            return seat.role == "landlord"
        if self.winner == "farmers":
            return seat.role == "farmer"
        return seat.seat_id == self.winner

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished or not self.winner:
            return []
        nums: list[int] = []
        for seat in self.seats:
            if (
                seat.visitor_number is not None
                and self.did_seat_win(seat.seat_id)
                and seat.visitor_number not in nums
            ):
                nums.append(seat.visitor_number)
        return nums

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

    def _get_seat(self, seat_id: str) -> DoudizhuSeat:
        seat = self._seat_map.get(seat_id)
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(self, viewer_number: int | None) -> DoudizhuSeat | None:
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

    def _legal_bids_for_current(self) -> list[int]:
        if self.phase != "bidding" or self.finished:
            return []
        return [0] + [score for score in (1, 2, 3) if score > self.highest_bid]

    def _is_free_lead(self, seat_id: str) -> bool:
        return (
            self._table_pattern is None
            or self._table_owner_seat_id is None
            or self._table_owner_seat_id == seat_id
        )

    def _finalize_landlord(self, landlord_index: int, *, forced: bool = False) -> None:
        self.phase = "playing"
        self.current_index = landlord_index
        landlord = self.seats[landlord_index]
        self.landlord_seat_id = landlord.seat_id
        if self.highest_bid <= 0:
            self.highest_bid = 1
        self.multiplier = self.highest_bid

        for seat in self.seats:
            seat.role = "landlord" if seat.seat_id == landlord.seat_id else "farmer"
            seat.passed = False
            seat.last_play = None

        landlord.hand = sort_cards_desc(landlord.hand + self._bottom_cards)
        bottom_text = _format_cards_brief(self._bottom_cards)
        if forced:
            self.summary = (
                f"三家均不叫，{landlord.name} 默认以 1 分成为地主！"
                f"底牌【{bottom_text}】，轮到地主率先出牌"
            )
        else:
            self.summary = (
                f"{landlord.name} 以 {self.highest_bid} 分抢下地主！"
                f"底牌【{bottom_text}】，轮到地主率先出牌"
            )
        self._emit_fx(
            "doudizhu_landlord",
            seat_id=landlord.seat_id,
            name=landlord.name,
            bid=self.highest_bid,
            bottom_cards=[c.as_dict() for c in self._bottom_cards],
        )

    def _table_play_dict(self) -> dict[str, Any] | None:
        if self._table_pattern is None or self._table_owner_seat_id is None:
            return None
        return {
            "seat_id": self._table_owner_seat_id,
            "type": self._table_pattern.hand_type,
            "label": self._table_pattern.label,
            "cards": [c.as_dict() for c in self._table_cards],
        }

    def _compute_hint_card_ids(self, seat: DoudizhuSeat) -> list[str]:
        if self.finished or self.phase != "playing" or seat.seat_id != self.current_seat_id:
            return []
        if self._is_free_lead(seat.seat_id):
            cands = _generate_lead_candidates(seat.hand)
            if not cands:
                return []
            partner_cards, min_enemy = self._seat_card_context(seat)
            best_cards, _ = max(
                cands,
                key=lambda item: _score_lead_candidate(
                    seat.hand,
                    item[0],
                    item[1],
                    partner_cards=partner_cards,
                    min_enemy_cards=min_enemy,
                ),
            )
            return [c.id for c in best_cards]

        assert self._table_pattern is not None
        beating = find_beating_plays(seat.hand, self._table_pattern)
        if not beating:
            return []
        _, min_enemy = self._seat_card_context(seat)
        best_cards, _ = max(
            beating,
            key=lambda item: _score_follow_candidate(
                seat.hand, item[0], item[1], urgent=(min_enemy <= 2)
            ),
        )
        return [c.id for c in best_cards]

    def _seat_card_context(self, seat: DoudizhuSeat) -> tuple[int | None, int]:
        """Return (partner_hand_count_or_None, min_opponent_hand_count)."""
        partner_cards: int | None = None
        enemy_counts: list[int] = []
        for other in self.seats:
            if other.seat_id == seat.seat_id:
                continue
            if seat.role == "farmer" and other.role == "farmer":
                partner_cards = len(other.hand)
            else:
                enemy_counts.append(len(other.hand))
        min_enemy = min(enemy_counts) if enemy_counts else 17
        return partner_cards, min_enemy

    # ------------------------------------------------------------------
    # Unified Action Dispatcher
    # ------------------------------------------------------------------

    def apply_seat_action(
        self, seat_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute a validated player action (``bid``, ``play``, or ``pass``)."""
        if self.finished:
            raise ValueError("本局斗地主已经结束")
        if not isinstance(payload, dict):
            raise ValueError("操作参数必须是字典")
        action = str(payload.get("action") or "").strip().lower()
        if action == "bid":
            return self._action_bid(seat_id, payload.get("score"))
        if action == "play":
            return self._action_play(seat_id, payload.get("card_ids"))
        if action == "pass":
            return self._action_pass(seat_id)
        raise ValueError(f"不支持的斗地主操作：{action or '空'}")

    def _action_bid(self, seat_id: str, score_raw: Any) -> dict[str, Any]:
        if self.phase != "bidding":
            raise ValueError("当前不是叫地主阶段")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你叫分")
        if not _is_strict_int(score_raw):
            raise ValueError("叫分必须是 0、1、2 或 3 的整数")
        score = int(score_raw)
        legal_bids = self._legal_bids_for_current()
        if score not in legal_bids:
            raise ValueError(f"当前允许的叫分为 {legal_bids}，不能叫 {score} 分")

        seat.bid = score
        seat.last_action = "不叫" if score == 0 else f"叫 {score} 分"
        self._bids_taken += 1

        if score > self.highest_bid:
            self.highest_bid = score
            self._highest_bidder_index = self.current_index

        if score == 3:
            self._finalize_landlord(self.current_index)
            return self._record_event(
                {
                    "kind": "bid_landlord",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "score": score,
                    "landlord_seat_id": self.landlord_seat_id,
                    "text": self.summary,
                }
            )

        if self._bids_taken >= len(self.seats):
            if self._highest_bidder_index is not None:
                self._finalize_landlord(self._highest_bidder_index)
            else:
                self._finalize_landlord(self._first_bidder_index, forced=True)
            return self._record_event(
                {
                    "kind": "bid_landlord",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "score": score,
                    "landlord_seat_id": self.landlord_seat_id,
                    "text": self.summary,
                }
            )

        self.current_index = (self.current_index + 1) % len(self.seats)
        next_seat = self.seats[self.current_index]
        bid_desc = "不叫" if score == 0 else f"叫 {score} 分"
        self.summary = f"{seat.name} 选择{bid_desc}，轮到 {next_seat.name} 叫分"
        self._emit_fx(
            "doudizhu_bid",
            seat_id=seat.seat_id,
            name=seat.name,
            score=score,
        )
        return self._record_event(
            {
                "kind": "bid",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "score": score,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def _action_play(self, seat_id: str, card_ids_raw: Any) -> dict[str, Any]:
        if self.phase != "playing":
            raise ValueError("当前不是出牌阶段")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你出牌")
        if not isinstance(card_ids_raw, list) or not card_ids_raw:
            raise ValueError("请选择至少一张要打出的牌")

        card_ids = [str(cid or "").strip() for cid in card_ids_raw]
        if any(not cid for cid in card_ids) or len(set(card_ids)) != len(card_ids):
            raise ValueError("出牌列表包含重复或无效的牌 ID")

        hand_by_id = {c.id: c for c in seat.hand}
        selected: list[DoudizhuCard] = []
        for cid in card_ids:
            card = hand_by_id.get(cid)
            if card is None:
                raise ValueError(f"手牌中不存在牌 {cid}")
            selected.append(card)

        free_lead = self._is_free_lead(seat.seat_id)
        if free_lead:
            pattern = analyze_hand(selected)
            if pattern is None:
                raise ValueError("所选牌型不合法，请重新组合")
            # Clear stale round marks on a fresh lead
            for other in self.seats:
                other.passed = False
                other.last_play = None
        else:
            assert self._table_pattern is not None
            raw_patterns = analyze_all_patterns(selected)
            if not raw_patterns:
                raise ValueError("所选牌型不合法，请重新组合")
            pattern = analyze_hand(selected, self._table_pattern)
            if pattern is None:
                raise ValueError(
                    f"所选牌型无法压过桌面的{self._table_pattern.label}"
                )

        ordered = _order_played_cards(selected, pattern)
        selected_set = set(card_ids)
        seat.hand = [c for c in seat.hand if c.id not in selected_set]
        seat.passed = False
        seat.last_play = {
            "type": pattern.hand_type,
            "label": pattern.label,
            "cards": [c.as_dict() for c in ordered],
        }
        cards_text = _format_cards_brief(ordered)
        seat.last_action = f"{pattern.label} {cards_text}"

        self._table_pattern = pattern
        self._table_cards = ordered
        self._table_owner_seat_id = seat.seat_id
        self._consecutive_passes = 0

        if seat.role == "landlord":
            self._landlord_play_count += 1
        else:
            self._farmer_play_count += 1

        fx_kind = "doudizhu_play"
        if pattern.is_rocket:
            self.bomb_count += 1
            self.multiplier *= 2
            fx_kind = "doudizhu_rocket"
        elif pattern.is_bomb:
            self.bomb_count += 1
            self.multiplier *= 2
            fx_kind = "doudizhu_bomb"

        # Check victory
        if len(seat.hand) == 0:
            self.finished = True
            self.phase = "finished"
            if seat.role == "landlord":
                self.winner = "landlord"
                if self._farmer_play_count == 0:
                    self.spring = True
                    self.multiplier *= 2
                for s in self.seats:
                    s.score_delta = (
                        2 * self.multiplier
                        if s.role == "landlord"
                        else -self.multiplier
                    )
                spring_tag = "【春天 ×2！】" if self.spring else ""
                self.winner_label = f"地主 {seat.name} 获胜！{spring_tag}（总倍率 ×{self.multiplier}）"
            else:
                self.winner = "farmers"
                if self._landlord_play_count == 1:
                    self.spring = True
                    self.multiplier *= 2
                for s in self.seats:
                    s.score_delta = (
                        -2 * self.multiplier
                        if s.role == "landlord"
                        else self.multiplier
                    )
                spring_tag = "【反春 ×2！】" if self.spring else ""
                self.winner_label = f"农民阵营（{seat.name} 走完）获胜！{spring_tag}（总倍率 ×{self.multiplier}）"

            self.summary = self.winner_label
            self._emit_fx(
                "doudizhu_win",
                seat_id=seat.seat_id,
                name=seat.name,
                winner=self.winner,
                spring=self.spring,
                multiplier=self.multiplier,
                play_type=pattern.hand_type,
                cards=[c.as_dict() for c in ordered],
            )
            return self._record_event(
                {
                    "kind": "win",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "winner": self.winner,
                    "play_type": pattern.hand_type,
                    "label": pattern.label,
                    "spring": self.spring,
                    "multiplier": self.multiplier,
                    "text": self.summary,
                }
            )

        self.current_index = (self.current_index + 1) % len(self.seats)
        next_seat = self.seats[self.current_index]
        mult_note = f"（倍率翻倍至 ×{self.multiplier}！）" if (pattern.is_bomb or pattern.is_rocket) else ""
        self.summary = (
            f"{seat.name} 打出{pattern.label}【{cards_text}】{mult_note}，轮到 {next_seat.name}"
        )
        self._emit_fx(
            fx_kind,
            seat_id=seat.seat_id,
            name=seat.name,
            play_type=pattern.hand_type,
            label=pattern.label,
            cards=[c.as_dict() for c in ordered],
            multiplier=self.multiplier,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "play",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "play_type": pattern.hand_type,
                "label": pattern.label,
                "hand_count": len(seat.hand),
                "multiplier": self.multiplier,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def _action_pass(self, seat_id: str) -> dict[str, Any]:
        if self.phase != "playing":
            raise ValueError("当前不是出牌阶段")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你操作")
        if self._is_free_lead(seat.seat_id):
            raise ValueError("当前为你自由出牌回合，必须出牌不能不出")

        seat.passed = True
        seat.last_play = None
        seat.last_action = "不出"
        self._consecutive_passes += 1
        self.current_index = (self.current_index + 1) % len(self.seats)
        next_seat = self.seats[self.current_index]

        trick_won = False
        if self._consecutive_passes >= len(self.seats) - 1:
            trick_won = True
            self._table_pattern = None
            self._table_cards = []
            self._table_owner_seat_id = None
            self._consecutive_passes = 0
            self.round += 1
            for s in self.seats:
                s.passed = False
                s.last_play = None

        if trick_won:
            self.summary = f"{seat.name} 不出，{next_seat.name} 获得牌权自由出牌"
        else:
            self.summary = f"{seat.name} 选择不出，轮到 {next_seat.name}"

        self._emit_fx(
            "doudizhu_pass",
            seat_id=seat.seat_id,
            name=seat.name,
            trick_won=trick_won,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "pass",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "trick_won": trick_won,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Smart 0-Token AI
    # ------------------------------------------------------------------

    def step_ai_turn(self) -> dict[str, Any] | None:
        """Execute ONE smart AI move if an AI seat can act, else return None."""
        if self.finished:
            return None
        seat = self.current_seat
        if not seat.is_ai:
            return None

        if self.phase == "bidding":
            strength = evaluate_bid_strength(seat.hand)
            legal = self._legal_bids_for_current()
            if strength >= 11.5:
                desired = 3
            elif strength >= 8.0:
                desired = 2
            elif strength >= 5.0:
                desired = 1
            else:
                desired = 0
            chosen_bid = desired if desired in legal else 0
            return self.apply_seat_action(
                seat.seat_id, {"action": "bid", "score": chosen_bid}
            )

        # Playing phase
        partner_cards, min_enemy = self._seat_card_context(seat)
        if self._is_free_lead(seat.seat_id):
            cands = _generate_lead_candidates(seat.hand)
            best_cards, _ = max(
                cands,
                key=lambda item: (
                    _score_lead_candidate(
                        seat.hand,
                        item[0],
                        item[1],
                        partner_cards=partner_cards,
                        min_enemy_cards=min_enemy,
                    ),
                    self._rng.random() * 0.5,
                ),
            )
            return self.apply_seat_action(
                seat.seat_id,
                {"action": "play", "card_ids": [c.id for c in best_cards]},
            )

        assert self._table_pattern is not None
        target = self._table_pattern
        beating = find_beating_plays(seat.hand, target)
        if not beating:
            return self.apply_seat_action(seat.seat_id, {"action": "pass"})

        # Immediate win beats everything regardless of table owner
        for cards, _ in beating:
            if len(cards) == len(seat.hand):
                return self.apply_seat_action(
                    seat.seat_id,
                    {"action": "play", "card_ids": [c.id for c in cards]},
                )

        owner_seat = (
            self._seat_map.get(self._table_owner_seat_id)
            if self._table_owner_seat_id
            else None
        )
        is_partner_lead = (
            owner_seat is not None
            and seat.role == "farmer"
            and owner_seat.role == "farmer"
        )
        if is_partner_lead and owner_seat is not None:
            # Respect farmer teammate unless they played a tiny card and we can smoothly run out
            if (
                len(owner_seat.hand) <= 4
                or target.is_bomb
                or target.is_rocket
                or target.main_rank >= 12
                or target.card_count >= 5
            ):
                return self.apply_seat_action(seat.seat_id, {"action": "pass"})
            non_bombs = [
                (cards, pat)
                for cards, pat in beating
                if not pat.is_bomb and not pat.is_rocket and pat.main_rank <= 13
            ]
            if not non_bombs or len(seat.hand) > len(owner_seat.hand):
                return self.apply_seat_action(seat.seat_id, {"action": "pass"})
            best_cards, _ = max(
                non_bombs,
                key=lambda item: _score_follow_candidate(
                    seat.hand, item[0], item[1], urgent=False
                ),
            )
            return self.apply_seat_action(
                seat.seat_id,
                {"action": "play", "card_ids": [c.id for c in best_cards]},
            )

        urgent = min_enemy <= 3 or (
            owner_seat is not None and len(owner_seat.hand) <= 3
        )
        non_bombs = [
            (cards, pat)
            for cards, pat in beating
            if not pat.is_bomb and not pat.is_rocket
        ]
        if non_bombs:
            best_cards, best_pat = max(
                non_bombs,
                key=lambda item: _score_follow_candidate(
                    seat.hand, item[0], item[1], urgent=urgent
                ),
            )
            best_score = _score_follow_candidate(
                seat.hand, best_cards, best_pat, urgent=urgent
            )
            if best_score >= -60.0 or urgent:
                return self.apply_seat_action(
                    seat.seat_id,
                    {"action": "play", "card_ids": [c.id for c in best_cards]},
                )
            # Only non-bomb options broke a bomb; consider bombing instead if close to winning
            bomb_only = [
                (cards, pat)
                for cards, pat in beating
                if pat.is_bomb or pat.is_rocket
            ]
            if not bomb_only:
                return self.apply_seat_action(seat.seat_id, {"action": "pass"})
            beating = bomb_only

        # Only bomb / rocket available
        should_bomb = (
            urgent
            or len(seat.hand) <= 6
            or target.card_count >= 6
            or (target.is_bomb and len(seat.hand) <= 8)
        )
        if not should_bomb:
            return self.apply_seat_action(seat.seat_id, {"action": "pass"})

        best_cards, _ = max(
            beating,
            key=lambda item: _score_follow_candidate(
                seat.hand, item[0], item[1], urgent=True
            ),
        )
        return self.apply_seat_action(
            seat.seat_id,
            {"action": "play", "card_ids": [c.id for c in best_cards]},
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
                    "role": seat.role,
                    "bid": seat.bid,
                    "last_play": (
                        {
                            "type": seat.last_play["type"],
                            "label": seat.last_play["label"],
                            "cards": [dict(c) for c in seat.last_play["cards"]],
                        }
                        if seat.last_play is not None
                        else None
                    ),
                    "passed": seat.passed,
                    "score_delta": seat.score_delta,
                }
            )

        if viewer_seat is not None:
            my_hand = [c.as_dict() for c in viewer_seat.hand]
            legal_bids = self._legal_bids_for_current() if can_act else []
            can_pass = (
                can_act
                and self.phase == "playing"
                and not self._is_free_lead(viewer_seat.seat_id)
            )
            hint_cards = self._compute_hint_card_ids(viewer_seat) if can_act else []
        else:
            my_hand = []
            legal_bids = []
            can_pass = False
            hint_cards = []

        bottom_cards_view = (
            [c.as_dict() for c in self._bottom_cards]
            if self.phase != "bidding"
            else []
        )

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
            "landlord_seat_id": self.landlord_seat_id,
            "bottom_cards": bottom_cards_view,
            "highest_bid": self.highest_bid,
            "multiplier": self.multiplier,
            "bomb_count": self.bomb_count,
            "spring": self.spring,
            "table_play": self._table_play_dict(),
            "my_hand": my_hand,
            "legal_bids": legal_bids,
            "can_pass": can_pass,
            "hint_cards": hint_cards,
        }
