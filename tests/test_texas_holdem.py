from __future__ import annotations

import json

import pytest
from astrbot_plugin_game_companion.texas_holdem import (
    PokerCard,
    TexasHoldemGame,
    calculate_pots,
    evaluate_5cards,
    evaluate_best_hand,
)

_RANK_MAP = {
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
    "8": 8,
    "9": 9,
    "T": 10,
    "J": 11,
    "Q": 12,
    "K": 13,
    "A": 14,
}


def _cards(*codes: str) -> list[PokerCard]:
    return [PokerCard(rank=_RANK_MAP[c[0]], suit=c[1]) for c in codes]  # type: ignore[arg-type]


def _make_players(count: int, *, human_count: int = 8) -> list[dict[str, object]]:
    players: list[dict[str, object]] = []
    for i in range(1, count + 1):
        is_ai = i > human_count
        players.append(
            {
                "seat_id": f"p{i}" if not is_ai else f"ai_{i}",
                "visitor_number": None if is_ai else i,
                "name": f"牌手{i}" if not is_ai else f"AI牌手{i}",
                "is_ai": is_ai,
                "persona": "稳健凶悍" if is_ai else "",
            }
        )
    return players


def _assert_chip_conservation(game: TexasHoldemGame) -> None:
    assert sum(s.chips for s in game.seats) + game.pot == game.total_chips
    assert all(s.chips >= 0 for s in game.seats)


def test_holdem_all_10_hand_categories_wheel_royal_and_kickers() -> None:
    samples = [
        ("皇家同花顺", 9, _cards("AS", "KS", "QS", "JS", "TS")),
        ("同花顺", 8, _cards("9H", "8H", "7H", "6H", "5H")),
        ("同花顺", 8, _cards("5D", "4D", "3D", "2D", "AD")),  # A-2-3-4-5 steel wheel!
        ("四条", 7, _cards("KC", "KD", "KH", "KS", "2C")),
        ("葫芦", 6, _cards("QS", "QH", "QD", "7S", "7C")),
        ("同花", 5, _cards("AC", "JC", "8C", "5C", "2C")),
        ("顺子", 4, _cards("AS", "KH", "QD", "JC", "TS")),  # Broadway straight
        ("顺子", 4, _cards("5S", "4H", "3D", "2C", "AH")),  # A-2-3-4-5 wheel!
        ("三条", 3, _cards("JS", "JH", "JD", "9C", "4S")),
        ("两对", 2, _cards("AS", "AH", "9D", "9C", "KS")),
        ("一对", 1, _cards("TS", "TH", "AD", "8C", "3S")),
        ("高牌", 0, _cards("AS", "KH", "9D", "6C", "2S")),
    ]
    prev_tuple = None
    for expected_name, expected_cat, hand in samples:
        rank_tuple, name = evaluate_5cards(hand)
        assert name == expected_name
        assert rank_tuple[0] == expected_cat
        if prev_tuple is not None:
            assert prev_tuple > rank_tuple
        prev_tuple = rank_tuple

    # Verify wheel is strictly weaker than 6-high straight
    six_high, _ = evaluate_5cards(_cards("6S", "5H", "4D", "3C", "2H"))
    wheel, _ = evaluate_5cards(_cards("5S", "4H", "3D", "2C", "AH"))
    assert six_high > wheel
    assert wheel == (4, 5)

    # Exact 7-card best-5 selection & kicker tie-breaking
    board = _cards("AS", "KD", "7C", "4H", "2S")
    t_strong, name_s, best_s = evaluate_best_hand(_cards("AH", "QC") + board)
    t_weak, name_w, _ = evaluate_best_hand(_cards("AD", "JC") + board)
    assert name_s == "一对" and name_w == "一对"
    assert t_strong > t_weak  # Q kicker beats J kicker!
    assert len(best_s) == 5

    # Exact tie on 5-card board (both players play board flush/straight)
    broadway_board = _cards("AS", "KH", "QD", "JC", "TS")
    t1, _, _ = evaluate_best_hand(_cards("2C", "3D") + broadway_board)
    t2, _, _ = evaluate_best_hand(_cards("8H", "9S") + broadway_board)
    assert t1 == t2

    with pytest.raises(ValueError):
        TexasHoldemGame(_make_players(1), seed=1)
    with pytest.raises(ValueError):
        TexasHoldemGame(_make_players(9), seed=1)


def test_holdem_heads_up_blinds_dealer_rotation_and_split_pot() -> None:
    g = TexasHoldemGame(
        _make_players(2, human_count=2),
        starting_chips=500,
        small_blind=10,
        big_blind=20,
        max_hands=4,
        seed=15,
    )
    _assert_chip_conservation(g)
    # Heads-up Hand 1: Dealer == SB == p1, BB == p2; Preflop SB acts first!
    assert g.seats[g.dealer_index].seat_id == "p1"
    assert g.seats[g.sb_index].seat_id == "p1"
    assert g.seats[g.bb_index].seat_id == "p2"
    assert g.current_seat_id == "p1"
    assert g.pot == 30

    # Force identical board straight so Hand 1 splits an odd pot cleanly!
    g.seats[0].hole_cards = _cards("2C", "3D")
    g.seats[1].hole_cards = _cards("2H", "3S")
    # Deck pops from the end; burn + 3 flop, burn + turn, burn + river
    g.deck = list(
        reversed(
            _cards("6C", "AS", "KH", "QD", "7C", "JC", "8C", "TS")
        )
    )

    # Preflop: p1 calls 10 -> p2 checks -> Flop (postflop BB=p2 acts first!)
    g.call("p1")
    assert g.current_seat_id == "p2"
    g.check("p2")
    assert g.street == "flop"
    assert g.current_seat_id == "p2"

    # Check down flop, turn, river to split pot
    for expected_street in ("turn", "river", "showdown"):
        g.check("p2")
        g.check("p1")
        assert g.street == expected_street
    assert g.phase == "showdown"
    assert g.showdown_info is not None
    assert len(g.showdown_info["winners"]) == 2
    assert g.seats[0].chips == 500 and g.seats[1].chips == 500
    _assert_chip_conservation(g)

    # Hand 2: Dealer & SB rotate to p2, BB rotates to p1!
    g.next_hand("p1")
    assert g.hand_number == 2
    assert g.seats[g.dealer_index].seat_id == "p2"
    assert g.seats[g.sb_index].seat_id == "p2"
    assert g.seats[g.bb_index].seat_id == "p1"
    assert g.current_seat_id == "p2"
    _assert_chip_conservation(g)


def test_holdem_three_way_all_in_side_pots_and_chip_conservation() -> None:
    # Direct unit test of calculate_pots
    pots = calculate_pots({"p1": 100, "p2": 300, "p3": 600}, folded_ids=set())
    assert pots == [
        {"amount": 300, "eligible_seat_ids": ["p1", "p2", "p3"]},
        {"amount": 400, "eligible_seat_ids": ["p2", "p3"]},
        {"amount": 300, "eligible_seat_ids": ["p3"]},
    ]

    # Full in-engine 3-way all-in with distinct stacks (100, 300, 600):
    # p1 (short 100) holds AA -> wins Main Pot (300)
    # p2 (med 300) holds KK -> wins Side Pot 1 (400)
    # p3 (big 600) holds QQ -> receives Side Pot 2 / uncalled excess (300)
    g = TexasHoldemGame(
        _make_players(3, human_count=3),
        starting_chips=600,
        small_blind=10,
        big_blind=20,
        max_hands=5,
        seed=25,
    )
    # Configure exact clean stacks before blinds reset via custom preflop setup
    # Hand 1: p1=dealer (UTG), p2=SB (bet 10), p3=BB (bet 20)
    g.seats[0].chips = 100
    g.seats[0].bet = 0
    g.seats[0].total_bet = 0
    g.seats[1].chips = 290
    g.seats[1].bet = 10
    g.seats[1].total_bet = 10
    g.seats[2].chips = 580
    g.seats[2].bet = 20
    g.seats[2].total_bet = 20
    g.pot = 30
    g.total_chips = 100 + 300 + 600
    g.current_bet = 20
    g.current_index = 0  # p1 acts first preflop in 3p!

    g.seats[0].hole_cards = _cards("AS", "AH")
    g.seats[1].hole_cards = _cards("KS", "KH")
    g.seats[2].hole_cards = _cards("QS", "QH")
    # Blank low rainbow board (no straight/flush)
    g.deck = list(
        reversed(_cards("2C", "9D", "7C", "4S", "3H", "8H", "5D", "2S"))
    )

    g.all_in("p1")  # puts in 100
    _assert_chip_conservation(g)
    g.all_in("p2")  # puts in 290 -> total 300
    _assert_chip_conservation(g)
    g.all_in("p3")  # puts in 580 -> total 600 -> triggers runout & showdown!
    _assert_chip_conservation(g)

    assert g.phase == "showdown"
    assert g.seats[0].chips == 300  # won main pot 300
    assert g.seats[1].chips == 400  # won side pot 400
    assert g.seats[2].chips == 300  # kept uncalled 300
    assert g.pot == 0
    _assert_chip_conservation(g)


def test_holdem_folded_cards_stay_hidden_and_per_viewer_privacy() -> None:
    g = TexasHoldemGame(
        _make_players(3, human_count=3),
        starting_chips=500,
        small_blind=10,
        big_blind=20,
        max_hands=5,
        seed=35,
    )
    # Pre-showdown strict hole card privacy: p1 sees ONLY p1's hole cards; spectator sees NONE!
    p1_cards = {c.id for c in g.seats[0].hole_cards}
    p2_cards = {c.id for c in g.seats[1].hole_cards}
    p3_cards = {c.id for c in g.seats[2].hole_cards}

    s1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    s2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    spec = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert {c["id"] for c in s1["my_cards"]} == p1_cards
    assert all(s["hole_cards"] == [] for s in s1["seats"])
    assert not (p2_cards & set(json.dumps(s1).split('"')))
    assert {c["id"] for c in s2["my_cards"]} == p2_cards
    assert spec["my_cards"] == []
    assert all(s["hole_cards"] == [] for s in spec["seats"])

    # p1 folds; p2 & p3 check/call all the way to river showdown!
    assert g.current_seat_id == "p1"
    g.fold("p1")
    g.call("p2")
    g.check("p3")
    for _ in range(3):  # flop, turn, river
        g.check("p2")
        g.check("p3")

    assert g.phase == "showdown"
    assert g.showdown_info is not None
    assert g.showdown_info["by_fold"] is False
    # Folded p1 MUST NOT appear in showdown hands or public seats[].hole_cards!
    assert "p1" not in g.showdown_info["hands"]
    assert "p2" in g.showdown_info["hands"]
    assert "p3" in g.showdown_info["hands"]

    post_spec = g.snapshot(viewer_number=None, viewer_is_player=False)
    by_id = {s["seat_id"]: s for s in post_spec["seats"]}
    assert by_id["p1"]["hole_cards"] == []
    assert {c["id"] for c in by_id["p2"]["hole_cards"]} == p2_cards
    assert {c["id"] for c in by_id["p3"]["hole_cards"]} == p3_cards
    # Verify p1's folded cards didn't leak anywhere in spectator snapshot
    post_spec_blob = json.dumps(post_spec)
    for cid in p1_cards:
        assert f'"{cid}"' not in post_spec_blob


def test_holdem_early_bust_win_end_match_and_ai_auto_play() -> None:
    # 1. Early bust win: 2p all-in on Hand 1 where winner busts loser -> immediate finished!
    g_bust = TexasHoldemGame(
        _make_players(2, human_count=2),
        starting_chips=200,
        small_blind=10,
        big_blind=20,
        max_hands=8,
        seed=45,
    )
    g_bust.seats[0].hole_cards = _cards("AS", "AH")
    g_bust.seats[1].hole_cards = _cards("2C", "7D")
    g_bust.deck = list(
        reversed(_cards("3S", "AC", "KD", "9H", "4C", "QS", "5D", "8C"))
    )
    g_bust.all_in("p1")
    g_bust.all_in("p2")
    assert g_bust.finished is True
    assert g_bust.hand_number == 1
    assert g_bust.winner == "p1"
    assert g_bust.seats[0].chips == 400
    assert g_bust.seats[1].chips == 0 and g_bust.seats[1].busted is True
    assert g_bust.human_won(1) is True
    assert g_bust.human_won(2) is False
    _assert_chip_conservation(g_bust)

    # 2. end_match() mid-hand refunds current bets cleanly & crowns chip leader
    g_end = TexasHoldemGame(
        _make_players(3, human_count=3),
        starting_chips=400,
        small_blind=10,
        big_blind=20,
        max_hands=8,
        seed=46,
    )
    g_end.raise_bet("p1", 60)
    g_end.end_match("p1")
    assert g_end.finished is True
    assert g_end.pot == 0
    _assert_chip_conservation(g_end)

    # 3. Full AI auto-play across 2p, 4p, 6p, 8p with strict chip conservation every step!
    for count in (2, 4, 6, 8):
        g = TexasHoldemGame(
            _make_players(count, human_count=0),
            starting_chips=400,
            small_blind=10,
            big_blind=20,
            max_hands=4,
            seed=700 + count,
        )
        for _ in range(500):
            _assert_chip_conservation(g)
            if g.finished:
                break
            if g.phase == "showdown":
                g.next_hand()
            else:
                res = g.step_ai()
                assert res is not None
        assert g.finished is True
        assert g.winner != ""
        _assert_chip_conservation(g)
