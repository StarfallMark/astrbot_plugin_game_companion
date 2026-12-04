from __future__ import annotations

import json
from collections import Counter

import pytest
from astrbot_plugin_game_companion.uno import (
    UNO_COLORS,
    UNO_NUMBER_VALUES,
    UnoCard,
    UnoGame,
    build_uno_deck,
)


def _make_players(count: int, *, human_count: int = 6) -> list[dict[str, object]]:
    players: list[dict[str, object]] = []
    for i in range(1, count + 1):
        is_ai = i > human_count
        players.append(
            {
                "seat_id": f"p{i}" if not is_ai else f"ai_{i}",
                "visitor_number": None if is_ai else i,
                "name": f"玩家{i}" if not is_ai else f"AI{i}",
                "is_ai": is_ai,
                "persona": "激进快攻" if is_ai else "",
            }
        )
    return players


def _total_cards(game: UnoGame) -> int:
    return (
        sum(len(s.hand) for s in game.seats)
        + len(game.draw_pile)
        + len(game.discard_pile)
    )


def test_uno_108_card_deck_and_opening_number_card() -> None:
    deck = build_uno_deck()
    assert len(deck) == 108
    assert len({c.id for c in deck}) == 108

    by_color = Counter(c.color for c in deck)
    for col in UNO_COLORS:
        assert by_color[col] == 25
        col_vals = Counter(c.value for c in deck if c.color == col)
        assert col_vals["0"] == 1
        for num in UNO_NUMBER_VALUES[1:]:
            assert col_vals[num] == 2
        for act in ("skip", "reverse", "draw2"):
            assert col_vals[act] == 2
    assert by_color["wild"] == 8
    assert Counter(c.value for c in deck if c.color == "wild") == {
        "wild": 4,
        "wild4": 4,
    }

    with pytest.raises(ValueError):
        UnoGame(_make_players(1), seed=1)
    with pytest.raises(ValueError):
        UnoGame(_make_players(7), seed=1)

    for seed in range(1, 31):
        g = UnoGame(_make_players(4, human_count=4), seed=seed)
        assert g.top_card.color in UNO_COLORS
        assert g.top_card.value in UNO_NUMBER_VALUES
        assert g.active_color == g.top_card.color
        assert _total_cards(g) == 108


def test_uno_2p_reverse_acts_as_skip_and_3p_reverses_order() -> None:
    # 2-player Reverse MUST act as Skip (turn returns to p1!)
    g2 = UnoGame(_make_players(2, human_count=2), seed=11)
    g2.discard_pile = [UnoCard("top", "red", "5")]
    g2.active_color = "red"
    g2.seats[0].hand = [UnoCard("r1", "red", "reverse"), UnoCard("r2", "blue", "3")]
    g2.seats[1].hand = [UnoCard("b1", "red", "7"), UnoCard("b2", "green", "2")]

    g2.play_card("p1", "r1")
    assert g2.direction == -1
    assert g2.current_seat_id == "p1"
    assert g2.last_fx is not None and g2.last_fx["kind"] == "uno_reverse"
    assert g2.last_fx["acted_as_skip"] is True

    # 3-player Reverse flips direction clockwise -> counter-clockwise (p1 -> p3)
    g3 = UnoGame(_make_players(3, human_count=3), seed=12)
    g3.discard_pile = [UnoCard("top", "green", "4")]
    g3.active_color = "green"
    g3.seats[0].hand = [UnoCard("g1", "green", "reverse"), UnoCard("g2", "red", "9")]
    g3.play_card("p1", "g1")
    assert g3.direction == -1
    assert g3.current_seat_id == "p3"


def test_uno_draw2_and_wild4_stacking_on_vs_off() -> None:
    # 1. stack_draw=True: +2 -> +2 -> +4 (= +8), draw2 cannot stack on wild4, victim draws 8!
    g = UnoGame(_make_players(4, human_count=4), stack_draw=True, seed=21)
    g.discard_pile = [UnoCard("top", "red", "3")]
    g.active_color = "red"
    g.seats[0].hand = [UnoCard("p1_d2", "red", "draw2"), UnoCard("p1_x", "blue", "1")]
    g.seats[1].hand = [UnoCard("p2_d2", "blue", "draw2"), UnoCard("p2_x", "green", "2")]
    g.seats[2].hand = [UnoCard("p3_w4", "wild", "wild4"), UnoCard("p3_x", "yellow", "4")]
    g.seats[3].hand = [UnoCard("p4_d2", "yellow", "draw2"), UnoCard("p4_x", "red", "6")]

    g.play_card("p1", "p1_d2")
    assert g.pending_draw == 2
    assert g.current_seat_id == "p2"

    # p2 cannot play normal card under pending draw
    with pytest.raises(ValueError):
        g.play_card("p2", "p2_x")
    g.play_card("p2", "p2_d2")
    assert g.pending_draw == 4
    assert g.current_seat_id == "p3"

    # p3 stacks wild4 on top of draw2 -> pending_draw == 8!
    g.play_card("p3", "p3_w4", chosen_color="yellow")
    assert g.pending_draw == 8
    assert g.active_color == "yellow"
    assert g.current_seat_id == "p4"

    # p4 CANNOT stack draw2 on wild4!
    with pytest.raises(ValueError):
        g.play_card("p4", "p4_d2")

    before_len = len(g.seats[3].hand)
    ev = g.draw_card("p4")
    assert ev["kind"] == "stack_hit"
    assert ev["count"] == 8
    assert len(g.seats[3].hand) == before_len + 8
    assert g.pending_draw == 0
    assert g.current_seat_id == "p1"

    # 2. stack_draw=False: p2 CANNOT stack draw2 or wild4 on draw2!
    g_no = UnoGame(_make_players(3, human_count=3), stack_draw=False, seed=22)
    g_no.discard_pile = [UnoCard("top", "blue", "2")]
    g_no.active_color = "blue"
    g_no.seats[0].hand = [UnoCard("a1", "blue", "draw2"), UnoCard("a2", "red", "1")]
    g_no.seats[1].hand = [UnoCard("b1", "blue", "draw2"), UnoCard("b2", "wild", "wild4")]

    g_no.play_card("p1", "a1")
    assert g_no.pending_draw == 2
    with pytest.raises(ValueError):
        g_no.play_card("p2", "b1")
    with pytest.raises(ValueError):
        g_no.play_card("p2", "b2", chosen_color="red")
    g_no.draw_card("p2")
    assert len(g_no.seats[1].hand) == 4
    assert g_no.pending_draw == 0
    assert g_no.current_seat_id == "p3"


def test_uno_discard_reshuffle_and_draw_playable_pass_or_play() -> None:
    g = UnoGame(_make_players(2, human_count=2), seed=31)
    g.discard_pile = [
        UnoCard("old1", "yellow", "1"),
        UnoCard("old2", "yellow", "2"),
        UnoCard("old3", "yellow", "3"),
        UnoCard("top", "red", "9"),
    ]
    g.active_color = "red"
    g.draw_pile = []
    g.seats[0].hand = [UnoCard("h1", "green", "4"), UnoCard("h2", "blue", "5")]
    g.seats[1].hand = [UnoCard("h3", "green", "6"), UnoCard("h4", "blue", "7")]

    # Drawing from empty draw_pile triggers discard reshuffle!
    g.draw_card("p1")
    assert any(ev["kind"] == "reshuffle" for ev in g.events)
    assert len(g.discard_pile) == 1
    assert g.top_card.id == "top"
    assert len(g.draw_pile) == 2

    # Draw-and-playable flow: put playable red card on top of draw_pile
    g.current_index = 0
    g.drawn_playable_card_id = None
    g.seats[0].hand = [UnoCard("k1", "red", "1"), UnoCard("k2", "green", "2")]
    g.draw_pile = [UnoCard("drawn_match", "red", "7")]

    ev_draw = g.draw_card("p1")
    assert ev_draw["playable"] is True
    assert g.drawn_playable_card_id == "drawn_match"
    assert g.current_seat_id == "p1"

    # Active viewer sees drawn_playable_card_id & can_pass; other seat & spectator do NOT!
    s1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    s2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    ss = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert s1["drawn_playable_card_id"] == "drawn_match"
    assert s1["can_pass"] is True
    assert s1["playable_card_ids"] == ["drawn_match"]
    assert s2["drawn_playable_card_id"] is None
    assert ss["drawn_playable_card_id"] is None

    # Playing a different card while locked raises ValueError
    with pytest.raises(ValueError):
        g.play_card("p1", "k1")

    # Passing works and advances turn to p2
    g.pass_turn("p1")
    assert g.drawn_playable_card_id is None
    assert g.current_seat_id == "p2"

    # Now test drawing playable card and playing it immediately
    g.draw_pile = [UnoCard("p2_drawn", "red", "8")]
    g.draw_card("p2")
    assert g.drawn_playable_card_id == "p2_drawn"
    g.play_card("p2", "p2_drawn")
    assert g.top_card.id == "p2_drawn"
    assert g.current_seat_id == "p1"


def test_uno_call_catch_penalty_winner_and_per_viewer_isolation() -> None:
    g = UnoGame(_make_players(3, human_count=3), seed=41)
    g.discard_pile = [UnoCard("top", "blue", "5")]
    g.active_color = "blue"
    g.seats[0].hand = [UnoCard("p1_a", "blue", "3"), UnoCard("p1_b", "yellow", "9")]
    g.seats[1].hand = [UnoCard("p2_a", "blue", "8"), UnoCard("p2_b", "green", "4")]
    g.seats[2].hand = [UnoCard("p3_a", "red", "1"), UnoCard("p3_b", "red", "2"), UnoCard("p3_c", "red", "7")]

    # Per-viewer hand isolation: p1 sees ONLY p1's cards, p2 sees ONLY p2's, spectator sees none!
    snap1 = g.snapshot(viewer_number=1, viewer_is_player=True)
    snap2 = g.snapshot(viewer_number=2, viewer_is_player=True)
    spec = g.snapshot(viewer_number=None, viewer_is_player=False)
    assert {c["id"] for c in snap1["my_hand"]} == {"p1_a", "p1_b"}
    assert "p2_a" not in json.dumps(snap1)
    assert {c["id"] for c in snap2["my_hand"]} == {"p2_a", "p2_b"}
    assert "p1_a" not in json.dumps(snap2)
    assert spec["my_hand"] == []
    assert spec["playable_card_ids"] == []
    assert "p1_a" not in json.dumps(spec)

    # p3 has 3 cards -> cannot call UNO
    with pytest.raises(ValueError):
        g.call_uno("p3")

    # p1 plays down to 1 card WITHOUT calling UNO -> becomes catchable!
    g.play_card("p1", "p1_a")
    assert len(g.seats[0].hand) == 1
    assert g.seats[0].uno_called is False
    assert "p1" in g.snapshot(viewer_number=2)["catchable_seat_ids"]

    # p2 catches p1 forgetting UNO -> p1 receives +2 penalty cards!
    catch_ev = g.catch_uno("p2", "p1")
    assert catch_ev["kind"] == "uno_catch"
    assert catch_ev["count"] == 2
    assert len(g.seats[0].hand) == 3

    # p2 calls UNO at 2 cards right before playing down to 1 -> NOT catchable!
    g.call_uno("p2")
    assert g.seats[1].uno_called is True
    g.play_card("p2", "p2_a")
    assert len(g.seats[1].hand) == 1
    assert "p2" not in g.snapshot(viewer_number=1)["catchable_seat_ids"]
    with pytest.raises(ValueError):
        g.catch_uno("p1", "p2")

    # p2 wins when playing last card (make it p2's turn on green)
    g.current_index = 1
    g.active_color = "green"
    win_ev = g.play_card("p2", "p2_b")
    assert win_ev["kind"] == "win"
    assert g.finished is True
    assert g.winner == "p2"
    assert g.human_won(2) is True
    assert g.human_won(1) is False
    assert g.winning_visitor_numbers() == [2]


def test_uno_ai_full_match_completion_and_card_conservation() -> None:
    for count in (2, 4, 6):
        for stack_draw in (True, False):
            g = UnoGame(
                _make_players(count, human_count=0),
                stack_draw=stack_draw,
                seed=500 + count * 10 + int(stack_draw),
            )
            for _ in range(600):
                if g.finished:
                    break
                assert _total_cards(g) == 108
                ev = g.step_ai()
                assert ev is not None
            assert g.finished is True
            assert g.winner in {s.seat_id for s in g.seats}
            assert _total_cards(g) == 108
