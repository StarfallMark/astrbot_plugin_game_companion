from __future__ import annotations

import json
from typing import Any

import pytest
from astrbot_plugin_game_companion.games_v20 import (
    V20MultiProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.hearts import (
    HeartsCard,
    HeartsGame,
    build_hearts_deck,
    sort_hearts_hand,
)
from astrbot_plugin_game_companion.games_v20.paodekuai import (
    BOMB_BONUS_PER_OPPONENT,
    PaodekuaiGame,
    PDKCard,
    analyze_play,
    build_paodekuai_deck,
    can_beat,
    sort_cards_desc,
)
from astrbot_plugin_game_companion.games_v20.sevens import (
    CLEAN_SWEEP_BONUS,
    SevensCard,
    SevensGame,
    build_sevens_deck,
    sort_sevens_hand,
)


def _make_players(count: int, *, ai_count: int = 0) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    human_count = count - ai_count
    for i in range(count):
        is_ai = i >= human_count
        out.append(
            {
                "id": f"p{i}",
                "name": f"AI{i}" if is_ai else f"玩家{i}",
                "is_ai": is_ai,
                "seat": i,
            }
        )
    return out


def _pdk_card(cid: str) -> PDKCard:
    by_id = {c.id: c for c in build_paodekuai_deck()}
    return by_id[cid]


def _hearts_card(cid: str) -> HeartsCard:
    by_id = {c.id: c for c in build_hearts_deck()}
    return by_id[cid]


def _sevens_card(cid: str) -> SevensCard:
    by_id = {c.id: c for c in build_sevens_deck()}
    return by_id[cid]


# ======================================================================
# 0. Shared V20 Multi Contract & Lazy Loader Compliance
# ======================================================================


def test_v20_registry_and_multi_protocol_compliance() -> None:
    assert load_v20_game_class("paodekuai") is PaodekuaiGame
    assert load_v20_game_class("hearts") is HeartsGame
    assert load_v20_game_class("sevens") is SevensGame

    pdk = PaodekuaiGame(players=_make_players(3, ai_count=2), seed=1)
    hearts = HeartsGame(players=_make_players(4, ai_count=3), seed=2)
    sevens = SevensGame(players=_make_players(4, ai_count=3), seed=3)

    for game, expected_type, min_p, max_p, def_p in [
        (pdk, "paodekuai", 3, 3, 3),
        (hearts, "hearts", 4, 4, 4),
        (sevens, "sevens", 3, 4, 4),
    ]:
        assert isinstance(game, V20MultiProtocol)
        assert game.GAME_TYPE == expected_type
        assert game.GAME_KIND == "multi"
        assert game.SUPPORTS_SOLO is False
        assert game.SUPPORTS_COOP is False
        assert game.MIN_PLAYERS == min_p
        assert game.MAX_PLAYERS == max_p
        assert game.DEFAULT_PLAYERS == def_p
        assert game.mode == "multi"
        assert game.difficulty == "normal"
        assert game.finished is False
        assert game.winner is None
        assert game.winner_ids == []
        assert isinstance(game.status_text, str) and game.status_text
        assert isinstance(game.events, list)

        snap = game.to_dict("p0")
        json.dumps(snap, ensure_ascii=False)
        spec_snap = game.to_dict("")
        json.dumps(spec_snap, ensure_ascii=False)
        summary = game.get_result_summary()
        json.dumps(summary, ensure_ascii=False)
        assert {"winner", "score_text", "highlights", "move_count"} <= set(summary.keys())


def test_invalid_constructor_arguments_rejected() -> None:
    with pytest.raises(ValueError):
        PaodekuaiGame(players=_make_players(2))
    with pytest.raises(ValueError):
        PaodekuaiGame(players=_make_players(4))
    with pytest.raises(ValueError):
        PaodekuaiGame(players=_make_players(3), mode="solo")

    with pytest.raises(ValueError):
        HeartsGame(players=_make_players(3))
    with pytest.raises(ValueError):
        HeartsGame(players=_make_players(4), target_score=10)
    with pytest.raises(ValueError):
        HeartsGame(players=_make_players(4), target_score=True)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        SevensGame(players=_make_players(2))
    with pytest.raises(ValueError):
        SevensGame(players=_make_players(5))

    dup_players = [
        {"id": "dup", "name": "A", "is_ai": False, "seat": 0},
        {"id": "dup", "name": "B", "is_ai": True, "seat": 1},
        {"id": "p2", "name": "C", "is_ai": True, "seat": 2},
    ]
    with pytest.raises(ValueError):
        PaodekuaiGame(players=dup_players)
    with pytest.raises(ValueError):
        SevensGame(players=dup_players)


# ======================================================================
# 1. PaodekuaiGame (跑得快)
# ======================================================================


def test_pdk_48_card_deck_and_opening_3s_rule() -> None:
    deck = build_paodekuai_deck()
    assert len(deck) == 48
    assert len({c.id for c in deck}) == 48
    twos = [c for c in deck if c.rank == 15]
    aces = [c for c in deck if c.rank == 14]
    assert len(twos) == 1
    assert len(aces) == 3
    for r in range(3, 14):
        assert sum(1 for c in deck if c.rank == r) == 4
    assert any(c.id == "3S" for c in deck)

    game = PaodekuaiGame(players=_make_players(3), seed=42)
    assert [len(p.hand) for p in game.players] == [16, 16, 16]
    starter_id = game.current_turn_player_id()
    assert starter_id is not None
    starter = next(p for p in game.players if p.id == starter_id)
    assert any(c.id == "3S" for c in starter.hand)

    # Zero-leak right after deal: viewer sees only their 16 cards, never opponents' 32 cards
    for viewer in game.players:
        snap = game.to_dict(viewer.id)
        serialized = json.dumps(snap, ensure_ascii=False)
        other_ids = {
            c.id for p in game.players if p.id != viewer.id for c in p.hand
        }
        assert len(other_ids) == 32
        for cid in other_ids:
            assert f'"{cid}"' not in serialized

    spec_serialized = json.dumps(game.to_dict(""), ensure_ascii=False)
    for p in game.players:
        for c in p.hand:
            assert f'"{c.id}"' not in spec_serialized

    # Opening play cannot pass and must include 3S
    snap_starter = game.to_dict(starter_id)
    assert snap_starter["can_pass"] is False
    assert snap_starter["must_include_card_id"] == "3S"
    assert "3S" in snap_starter["hint_play"]

    with pytest.raises(ValueError, match="过牌"):
        game.apply_action(starter_id, {"action": "pass"})

    non_3s = next(c.id for c in starter.hand if c.id != "3S")
    with pytest.raises(ValueError, match="♠3"):
        game.apply_action(starter_id, {"action": "play", "card_ids": [non_3s]})

    # Out-of-turn player rejected
    other_id = next(p.id for p in game.players if p.id != starter_id)
    with pytest.raises(ValueError):
        game.apply_action(other_id, {"action": "play", "card_ids": [game.players[0].hand[0].id]})

    res = game.apply_action(starter_id, {"action": "play", "card_ids": ["3S"]})
    assert res["ok"] is True
    assert res["hand_type"] == "single"
    assert game.is_first_play is False


def test_pdk_patterns_short_finish_and_airplane() -> None:
    # 2 consecutive pairs (3344) is valid in PDK and beaten by 4455
    p_3344 = analyze_play([_pdk_card(x) for x in ("3S", "3H", "4S", "4H")])
    p_4455 = analyze_play([_pdk_card(x) for x in ("4C", "4D", "5S", "5H")])
    assert p_3344 is not None and p_3344.hand_type == "pair_straight"
    assert p_4455 is not None and can_beat(p_4455, p_3344)

    # Straight 5+ consecutive up to A; 2 cannot be in straight
    s_10a = analyze_play([_pdk_card(x) for x in ("10S", "JH", "QC", "KD", "AH")])
    assert s_10a is not None and s_10a.hand_type == "straight"
    assert analyze_play([_pdk_card(x) for x in ("JS", "QH", "KC", "AH", "2S")]) is None

    # Triple / triple+1 ONLY allowed when emptying last cards!
    tri_cards = [_pdk_card(x) for x in ("7S", "7H", "7C")]
    tri1_cards = [_pdk_card(x) for x in ("7S", "7H", "7C", "4D")]
    tri2_cards = [_pdk_card(x) for x in ("6S", "6H", "6C", "3D", "5D")]
    tri2_pair_kicker = [_pdk_card(x) for x in ("8S", "8H", "8C", "3S", "3H")]
    assert analyze_play(tri_cards, is_emptying=False) is None
    assert analyze_play(tri1_cards, is_emptying=False) is None
    p_tri_end = analyze_play(tri_cards, is_emptying=True)
    p_tri1_end = analyze_play(tri1_cards, is_emptying=True)
    p_tri2 = analyze_play(tri2_cards, is_emptying=False)
    p_tri2_pair = analyze_play(tri2_pair_kicker, is_emptying=False)
    assert p_tri_end is not None and p_tri1_end is not None
    assert p_tri2 is not None and p_tri2_pair is not None
    assert can_beat(p_tri2_pair, p_tri2)
    assert can_beat(p_tri_end, p_tri2)
    assert can_beat(p_tri1_end, p_tri2)

    # 4-of-a-kind + 1 kicker is NOT a valid triple_two
    assert analyze_play([_pdk_card(x) for x in ("7S", "7H", "7C", "7D", "4D")]) is None

    # Airplane: 2 consecutive triples + 4 kickers (10 cards)
    plane_lo = analyze_play(
        [_pdk_card(x) for x in ("3S", "3H", "3C", "4S", "4H", "4C", "7D", "8D", "9D", "10D")]
    )
    plane_hi = analyze_play(
        [_pdk_card(x) for x in ("5S", "5H", "5C", "6S", "6H", "6C", "7S", "8S", "9S", "10S")]
    )
    assert plane_lo is not None and plane_lo.hand_type == "airplane"
    assert plane_hi is not None and can_beat(plane_hi, plane_lo)
    # Short airplane rejected mid-game, allowed when emptying
    bare_plane = [_pdk_card(x) for x in ("5S", "5H", "5C", "6S", "6H", "6C")]
    assert analyze_play(bare_plane, is_emptying=False) is None
    p_bare_end = analyze_play(bare_plane, is_emptying=True)
    assert p_bare_end is not None and can_beat(p_bare_end, plane_lo)


def test_pdk_must_beat_bomb_bonus_single_alert_and_spring() -> None:
    game = PaodekuaiGame(players=_make_players(3), seed=7)
    p0, p1, p2 = game.players
    game.is_first_play = False
    game._current_index = 0
    game._table_pattern = None
    game._table_cards = []
    game._table_owner_id = None

    # Test 1: 报单顶大 when next player (p1) has 1 card left!
    p0.hand = sort_cards_desc([_pdk_card(x) for x in ("5S", "KS", "7H", "7C")])
    p1.hand = sort_cards_desc([_pdk_card("9S")])
    p2.hand = sort_cards_desc([_pdk_card(x) for x in ("4S", "4H", "4C", "4D", "6D", "8D")])

    snap0 = game.to_dict("p0")
    assert snap0["next_player_single_warning"] is True
    # Leading a non-max single (5S when KS is in hand) must be rejected!
    with pytest.raises(ValueError, match="顶大"):
        game.apply_action("p0", {"action": "play", "card_ids": ["5S"]})

    # Leading max single (KS) is allowed!
    res_ks = game.apply_action("p0", {"action": "play", "card_ids": ["KS"]})
    assert res_ks["ok"] is True

    # Also verify non-single lead (pair) is allowed even when next player has 1 card,
    # AND following a single when next player has 1 card ALSO enforces 报单顶大!
    g_follow = PaodekuaiGame(players=_make_players(3), seed=8)
    f0, f1, f2 = g_follow.players
    g_follow.is_first_play = False
    g_follow._current_index = 0
    f0.hand = sort_cards_desc([_pdk_card(x) for x in ("5S", "5H", "8D", "9D")])
    f1.hand = sort_cards_desc([_pdk_card(x) for x in ("7S", "AH", "6C")])
    f2.hand = sort_cards_desc([_pdk_card("JS")])  # next player after f1 has 1 card!
    g_follow.apply_action("p0", {"action": "play", "card_ids": ["5S"]})
    with pytest.raises(ValueError, match="顶大"):
        g_follow.apply_action("p1", {"action": "play", "card_ids": ["7S"]})
    res_hi = g_follow.apply_action("p1", {"action": "play", "card_ids": ["AH"]})
    assert res_hi["ok"] is True

    # Leading a pair when next player has 1 card is completely legal
    g_pair = PaodekuaiGame(players=_make_players(3), seed=9)
    g_pair.is_first_play = False
    g_pair._current_index = 0
    g_pair.players[0].hand = sort_cards_desc([_pdk_card(x) for x in ("5S", "5H", "KS")])
    g_pair.players[1].hand = sort_cards_desc([_pdk_card("9S")])
    g_pair.players[2].hand = sort_cards_desc([_pdk_card(x) for x in ("7S", "7H")])
    assert g_pair.apply_action("p0", {"action": "play", "card_ids": ["5S", "5H"]})["ok"] is True

    # Short-finish triple_one beating triple_two triggers must-beat (cannot pass!)
    g_short = PaodekuaiGame(players=_make_players(3), seed=10)
    g_short.is_first_play = False
    g_short._current_index = 0
    g_short.players[0].hand = sort_cards_desc(
        [_pdk_card(x) for x in ("5S", "5H", "5C", "3D", "4D", "2S")]
    )
    g_short.players[1].hand = sort_cards_desc([_pdk_card(x) for x in ("6S", "6H", "6C", "7D")])
    g_short.players[2].hand = sort_cards_desc([_pdk_card(x) for x in ("8D", "9D")])
    g_short.apply_action(
        "p0", {"action": "play", "card_ids": ["5S", "5H", "5C", "3D", "4D"]}
    )
    assert g_short.to_dict("p1")["can_pass"] is False
    with pytest.raises(ValueError, match="有大必管"):
        g_short.apply_action("p1", {"action": "pass"})
    win_short = g_short.apply_action(
        "p1", {"action": "play", "card_ids": ["6S", "6H", "6C", "7D"]}
    )
    assert win_short["finished"] is True and g_short.winner == "p1"

    # Now p1 has only 9S, cannot beat KS -> can_pass is True and must pass!
    snap1 = game.to_dict("p1")
    assert snap1["can_pass"] is True
    assert snap1["hint_play"] == []
    game.apply_action("p1", {"action": "pass"})

    # Now p2 holds 4444 (bomb) + 6D, 8D -> under 有大必管, p2 MUST beat KS with bomb 4444!
    snap2 = game.to_dict("p2")
    assert snap2["can_pass"] is False
    assert snap2["must_beat"] is True
    with pytest.raises(ValueError, match="有大必管"):
        game.apply_action("p2", {"action": "pass"})

    # p2 plays bomb 4444 -> instant bomb bonus (+20 for p2, -10 each for p0 & p1)!
    res_bomb = game.apply_action(
        "p2", {"action": "play", "card_ids": ["4S", "4H", "4C", "4D"]}
    )
    assert res_bomb["ok"] is True
    assert res_bomb["bomb_bonus"] == BOMB_BONUS_PER_OPPONENT * 2
    assert p2.bomb_score == 20
    assert p0.bomb_score == -10
    assert p1.bomb_score == -10
    assert game.bomb_count == 1

    # Test 2: 春天 (Spring) scoring when winner empties hand and an opponent played 0 cards!
    game2 = PaodekuaiGame(players=_make_players(3), seed=99)
    q0, q1, q2 = game2.players
    game2.is_first_play = False
    game2._current_index = 0
    q0.hand = sort_cards_desc([_pdk_card(x) for x in ("9S", "9H", "9C")])  # 3-card empty finish!
    q0.play_count = 3
    q1.hand = sort_cards_desc([_pdk_card(x) for x in ("3D", "4D", "5D", "6D", "7D")])
    q1.play_count = 0  # Played 0 cards -> 春天 (5 * 2 = 10 pts)!
    q2.hand = sort_cards_desc([_pdk_card(x) for x in ("10D", "JD", "QD")])
    q2.play_count = 2  # Normal (3 * 1 = 3 pts)

    res_win = game2.apply_action("p0", {"action": "play", "card_ids": ["9S", "9H", "9C"]})
    assert res_win["finished"] is True
    assert game2.finished is True
    assert game2.winner == "p0"
    assert game2.spring is True
    assert game2.spring_victims == ["p1"]
    assert q1.was_spring is True and q1.hand_score == -10
    assert q2.was_spring is False and q2.hand_score == -3
    assert q0.hand_score == 13
    assert sum(p.total_score for p in game2.players) == 0


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_pdk_full_ai_matches_complete_cleanly(difficulty: str) -> None:
    for seed in (11, 22, 33):
        game = PaodekuaiGame(
            players=_make_players(3, ai_count=3),
            difficulty=difficulty,
            seed=seed,
        )
        steps = 0
        while not game.finished and steps < 250:
            res = game.ai_step()
            assert res is not None and res["ok"] is True
            steps += 1
        assert game.finished is True
        assert game.winner in {"p0", "p1", "p2"}
        assert game.winner_ids == [game.winner]
        assert sum(p.total_score for p in game.players) == 0
        assert game.ai_step() is None
        summary = game.get_result_summary()
        assert summary["winner"] == game.winner


def test_pdk_takeover_player_as_ai() -> None:
    game = PaodekuaiGame(players=_make_players(3, ai_count=2), seed=55)
    assert game.takeover_player_as_ai("p0") is True
    assert game.takeover_player_as_ai("p0") is False
    assert game.takeover_player_as_ai("unknown") is False
    steps = 0
    while not game.finished and steps < 250:
        assert game.ai_step() is not None
        steps += 1
    assert game.finished is True


# ======================================================================
# 2. HeartsGame (红心大战)
# ======================================================================


def test_hearts_passing_zero_leak_and_direction_rotation() -> None:
    game = HeartsGame(players=_make_players(4), seed=101, target_score=100)
    assert game.phase == "passing"
    assert game.pass_direction == "left"
    assert game.current_turn_player_id() is None
    assert [len(p.hand) for p in game.players] == [13, 13, 13, 13]

    # Validation on bad pass counts / duplicate cards
    p0_ids = [c.id for c in game.players[0].hand]
    with pytest.raises(ValueError, match="3"):
        game.apply_action("p0", {"action": "pass_cards", "card_ids": p0_ids[:2]})
    with pytest.raises(ValueError, match="重复"):
        game.apply_action(
            "p0", {"action": "pass_cards", "card_ids": [p0_ids[0], p0_ids[0], p0_ids[1]]}
        )

    # Zero-leak right after deal AND after p0 submits pass choices!
    p0_pass = p0_ids[:3]
    res0 = game.apply_action("p0", {"action": "pass_cards", "card_ids": p0_pass})
    assert res0["pass_completed"] is False

    # Double submit rejected
    with pytest.raises(ValueError, match="已提交"):
        game.apply_action("p0", {"action": "pass_cards", "card_ids": p0_ids[3:6]})

    # p0 sees own pass selection; p1 and spectator MUST NOT see p0's cards or selection!
    snap0 = game.to_dict("p0")
    assert snap0["my_pass_selection"] == p0_pass
    assert snap0["can_act"] is False

    snap1_json = json.dumps(game.to_dict("p1"), ensure_ascii=False)
    spec_json = json.dumps(game.to_dict(""), ensure_ascii=False)
    for cid in p0_ids:
        assert f'"{cid}"' not in snap1_json
        assert f'"{cid}"' not in spec_json

    # Remaining 3 players submit -> Left pass (+1) executes cleanly!
    submitted: dict[str, list[str]] = {"p0": p0_pass}
    for i in (1, 2, 3):
        pid = f"p{i}"
        picks = [c.id for c in game.players[i].hand[:3]]
        submitted[pid] = picks
        res = game.apply_action(pid, {"action": "pass_cards", "card_ids": picks})
        assert res["ok"] is True

    assert game.phase == "playing"
    # Left pass: seat i sent to seat (i + 1) % 4
    for i in range(4):
        recipient = game.players[(i + 1) % 4]
        rec_hand_ids = {c.id for c in recipient.hand}
        for cid in submitted[f"p{i}"]:
            assert cid in rec_hand_ids
        assert set(game.to_dict(recipient.id)["my_received_card_ids"]) == set(
            submitted[f"p{i}"]
        )

    # Holder of 2C must lead Trick 1
    leader_id = game.current_turn_player_id()
    assert leader_id is not None
    assert game.to_dict(leader_id)["legal_card_ids"] == ["2C"]


def test_hearts_trick1_no_points_and_broken_hearts_rules() -> None:
    game = HeartsGame(players=_make_players(4), seed=5, target_score=100)
    # Craft deterministic playing state in trick 1
    game.phase = "playing"
    game.trick_number = 1
    game.hearts_broken = False
    game._current_trick = []
    game._current_index = 0

    p0, p1, p2, p3 = game.players
    p0.hand = sort_hearts_hand([_hearts_card(x) for x in ("2C", "3H", "4D")])
    p1.hand = sort_hearts_hand([_hearts_card(x) for x in ("QS", "AH", "5D")])  # void in C!
    p2.hand = sort_hearts_hand([_hearts_card(x) for x in ("9C", "KH", "6D")])  # has Club!
    p3.hand = sort_hearts_hand([_hearts_card(x) for x in ("AC", "2H", "7D")])

    # Trick 1 lead MUST be 2C
    with pytest.raises(ValueError, match="♣2"):
        game.apply_action("p0", {"action": "play", "card_id": "4D"})
    game.apply_action("p0", {"action": "play", "card_id": "2C"})

    # p1 is void in C, holds QS, AH, 5D -> Trick 1 forbids QS & AH; only 5D is legal!
    assert game.to_dict("p1")["legal_card_ids"] == ["5D"]
    with pytest.raises(ValueError, match="第 1 墩"):
        game.apply_action("p1", {"action": "play", "card_id": "QS"})
    with pytest.raises(ValueError, match="第 1 墩"):
        game.apply_action("p1", {"action": "play", "card_id": "AH"})
    game.apply_action("p1", {"action": "play", "card_id": "5D"})

    # p2 holds 9C -> must follow Clubs!
    with pytest.raises(ValueError, match="跟出"):
        game.apply_action("p2", {"action": "play", "card_id": "6D"})
    game.apply_action("p2", {"action": "play", "card_id": "9C"})
    game.apply_action("p3", {"action": "play", "card_id": "AC"})

    # p3 won trick 1 with AC -> Trick 2 starts, p3 leads, hearts NOT broken!
    assert game.trick_number == 2
    assert game.current_turn_player_id() == "p3"
    assert game.hearts_broken is False
    assert game.to_dict("p3")["legal_card_ids"] == ["7D"]
    with pytest.raises(ValueError, match="红心尚未破冰"):
        game.apply_action("p3", {"action": "play", "card_id": "2H"})

    # p3 leads 7D; p0 follows 4D; p1 has NO Diamonds -> dumps AH -> breaks Hearts!
    game.apply_action("p3", {"action": "play", "card_id": "7D"})
    game.apply_action("p0", {"action": "play", "card_id": "4D"})
    assert "AH" in game.to_dict("p1")["legal_card_ids"]
    game.apply_action("p1", {"action": "play", "card_id": "AH"})
    assert game.hearts_broken is True
    game.apply_action("p2", {"action": "play", "card_id": "6D"})

    # Trick 3: p3 won trick 2 and now CAN lead Hearts (2H) because Hearts are broken!
    assert game.current_turn_player_id() == "p3"
    assert game.to_dict("p3")["legal_card_ids"] == ["2H"]

    # Edge case A: Trick 1 void in Clubs with ONLY penalty cards (Hearts + QS) -> allowed, no deadlock!
    g_edge = HeartsGame(players=_make_players(4), seed=6, target_score=100)
    g_edge.phase = "playing"
    g_edge.trick_number = 1
    g_edge.hearts_broken = False
    g_edge._current_trick = []
    g_edge._current_index = 0
    g_edge.players[0].hand = [_hearts_card("2C"), _hearts_card("5D")]
    g_edge.players[1].hand = [_hearts_card("QS"), _hearts_card("AH")]  # all penalty!
    g_edge.players[2].hand = [_hearts_card("3C"), _hearts_card("6D")]
    g_edge.players[3].hand = [_hearts_card("4C"), _hearts_card("7D")]
    g_edge.apply_action("p0", {"action": "play", "card_id": "2C"})
    assert set(g_edge.to_dict("p1")["legal_card_ids"]) == {"QS", "AH"}
    g_edge.apply_action("p1", {"action": "play", "card_id": "AH"})
    assert g_edge.hearts_broken is True

    # Edge case B: Trick 2+ leading when hearts NOT broken and hand has ONLY Hearts -> allowed!
    g_only_h = HeartsGame(players=_make_players(4), seed=7, target_score=100)
    g_only_h.phase = "playing"
    g_only_h.trick_number = 2
    g_only_h.hearts_broken = False
    g_only_h._current_trick = []
    g_only_h._current_index = 0
    g_only_h.players[0].hand = [_hearts_card("4H"), _hearts_card("9H")]
    assert set(g_only_h.to_dict("p0")["legal_card_ids"]) == {"4H", "9H"}
    g_only_h.apply_action("p0", {"action": "play", "card_id": "4H"})
    assert g_only_h.hearts_broken is True


def test_hearts_takeover_and_targeted_ai_step() -> None:
    game = HeartsGame(players=_make_players(4, ai_count=2), seed=44, target_score=50)
    assert game.phase == "passing"
    assert game.pending_ai_ids() == ["p2", "p3"]
    assert game.ai_step("p0") is None
    res_p3 = game.ai_step("p3")
    assert res_p3 is not None and res_p3["player_id"] == "p3"
    assert game.pending_ai_ids() == ["p2"]
    assert game.takeover_player_as_ai("p0") is True
    assert game.takeover_player_as_ai("p1") is True
    assert game.takeover_player_as_ai("p0") is False
    steps = 0
    while not game.finished and steps < 800:
        assert game.ai_step() is not None
        steps += 1
    assert game.finished is True


def test_hearts_shoot_the_moon_scoring() -> None:
    game = HeartsGame(players=_make_players(4), seed=12, target_score=50)
    # Build a deterministic 13-trick round where p0 wins ALL 13 tricks (taking all 26 pts!)
    game.phase = "playing"
    game.trick_number = 1
    game.hearts_broken = False
    game._current_trick = []
    game._current_index = 0

    # Give p0 all top Clubs (except 2C led by p0) + all high Hearts + QS + high Spades
    # Actually simplest guaranteed 13-trick sweep: p0 holds ALL 13 Spades? No, 2C must lead!
    # Give p0: 2C? If p0 leads 2C, p1 wins with AC. So give p0 AC..2C? Wait:
    # Give p0: all 13 Clubs? Wait: if p0 has all 13 Clubs (including 2C!), p0 leads Clubs
    # every trick, wins ALL 13 tricks (nobody else has Clubs!), and p1/p2/p3 dump all 13 Hearts + QS onto p0!
    deck = build_hearts_deck()
    clubs = [c for c in deck if c.suit == "C"]
    others = [c for c in deck if c.suit != "C"]
    game.players[0].hand = sort_hearts_hand(clubs)
    game.players[1].hand = sort_hearts_hand(others[0:13])
    game.players[2].hand = sort_hearts_hand(others[13:26])
    game.players[3].hand = sort_hearts_hand(others[26:39])

    for _ in range(52):
        cid_player = game.current_turn_player_id()
        assert cid_player is not None
        p = game._player_map[cid_player]
        legal = game.legal_cards_for(p)
        game.apply_action(cid_player, {"action": "play", "card_id": legal[0].id})

    # Round 1 complete -> p0 shot the moon! p0 gets 0, p1/p2/p3 each get +26!
    assert len(game.round_history) == 1
    rh = game.round_history[0]
    assert rh["moon_shooter_id"] == "p0"
    assert game.players[0].total_score == 0
    assert game.players[0].moons_shot == 1
    assert [p.total_score for p in game.players[1:]] == [26, 26, 26]
    # Next round should rotate pass direction to "right"
    assert game.finished is False
    assert game.round_number == 2
    assert game.pass_direction == "right"


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_hearts_full_multi_round_ai_completion(difficulty: str) -> None:
    # Test default target_score=50 and also target_score=100 (reaches 4+ rounds including "hold"!)
    for target, seed in ((50, 10), (100, 20)):
        game = HeartsGame(
            players=_make_players(4, ai_count=4),
            difficulty=difficulty,
            seed=seed,
            target_score=target,
        )
        seen_directions: set[str] = {game.pass_direction}
        steps = 0
        while not game.finished and steps < 1200:
            seen_directions.add(game.pass_direction)
            res = game.ai_step()
            assert res is not None and res["ok"] is True
            steps += 1
        assert game.finished is True
        assert any(p.total_score >= target for p in game.players)
        min_s = min(p.total_score for p in game.players)
        expected_winners = [p.id for p in game.players if p.total_score == min_s]
        assert game.winner_ids == expected_winners
        assert game.ai_step() is None
        if target == 100 and len(game.round_history) >= 4:
            assert "hold" in seen_directions


# ======================================================================
# 3. SevensGame (憋七 / 排七)
# ======================================================================


def test_sevens_dealing_opening_7s_adjacent_and_forced_cover_zero_leak() -> None:
    # 4-player dealing: 13 each
    g4 = SevensGame(players=_make_players(4), seed=77)
    assert sorted(len(p.hand) for p in g4.players) == [13, 13, 13, 13]
    assert len({c.id for p in g4.players for c in p.hand}) == 52

    # 3-player dealing: 17/17/18
    g3 = SevensGame(players=_make_players(3), seed=88)
    assert sorted(len(p.hand) for p in g3.players) == [17, 17, 18]
    assert len({c.id for p in g3.players for c in p.hand}) == 52

    # Zero-leak right after deal
    for viewer in g4.players:
        snap_json = json.dumps(g4.to_dict(viewer.id), ensure_ascii=False)
        for other in g4.players:
            if other.id == viewer.id:
                continue
            for c in other.hand:
                assert f'"{c.id}"' not in snap_json

    # Craft deterministic scenario for opening 7S, adjacency, forced cover, and zero-leak!
    game = SevensGame(players=_make_players(4), seed=1)
    p0, p1, p2, p3 = game.players
    game.is_first_move = True
    game._current_index = 0
    game.suit_ranges = {s: None for s in ("S", "H", "C", "D")}
    game.board_cards = {s: [] for s in ("S", "H", "C", "D")}

    p0.hand = sort_sevens_hand([_sevens_card(x) for x in ("7S", "7H", "6S")])
    p1.hand = sort_sevens_hand([_sevens_card(x) for x in ("KH", "AS", "3D")])  # NO playable after 7S!
    p2.hand = sort_sevens_hand([_sevens_card(x) for x in ("8S", "9S", "5S")])
    p3.hand = sort_sevens_hand([_sevens_card(x) for x in ("7C", "7D", "2C")])

    # Opening move MUST be 7S; cannot play 7H or cover
    snap0 = game.to_dict("p0")
    assert snap0["legal_card_ids"] == ["7S"]
    assert snap0["must_cover"] is False
    with pytest.raises(ValueError, match="♠7"):
        game.apply_action("p0", {"action": "play", "card_id": "7H"})
    with pytest.raises(ValueError, match="不能扣牌"):
        game.apply_action("p0", {"action": "cover", "card_id": "7H"})

    game.apply_action("p0", {"action": "play", "card_id": "7S"})
    assert game.suit_ranges["S"] == (7, 7)

    # p1 has KH, AS, 3D -> NO legal plays! must_cover is True!
    snap1 = game.to_dict("p1")
    assert snap1["must_cover"] is True
    assert snap1["legal_card_ids"] == []
    assert set(snap1["coverable_card_ids"]) == {"KH", "AS", "3D"}
    with pytest.raises(ValueError, match="扣牌"):
        game.apply_action("p1", {"action": "play", "card_id": "KH"})

    # p1 covers KH (13 penalty points) face-down!
    res_cov = game.apply_action("p1", {"action": "cover", "card_id": "KH"})
    assert res_cov["ok"] is True
    assert p1.penalty_score == 13
    assert len(p1.covered_cards) == 1

    # STRICT ZERO-LEAK: p0, p2, p3, and spectator MUST NOT see KH or p1's penalty_score=13!
    for vid in ("p0", "p2", "p3", ""):
        snap_v = game.to_dict(vid)
        p1_view = next(item for item in snap_v["players"] if item["id"] == "p1")
        assert p1_view["covered_count"] == 1
        assert p1_view["covered_cards"] == []
        assert p1_view["penalty_score"] is None
        assert '"KH"' not in json.dumps(snap_v, ensure_ascii=False)
        assert "♥K" not in json.dumps(snap_v, ensure_ascii=False)

    # p1 themselves CAN see their own covered card & penalty!
    snap1_after = game.to_dict("p1")
    assert snap1_after["my_penalty_score"] == 13
    assert [c["id"] for c in snap1_after["my_covered_cards"]] == ["KH"]

    # p2 has 8S, 9S, 5S -> ONLY 8S is adjacent to (7, 7); 9S and 5S are rejected!
    assert game.to_dict("p2")["legal_card_ids"] == ["8S"]
    with pytest.raises(ValueError, match="接龙"):
        game.apply_action("p2", {"action": "play", "card_id": "9S"})
    game.apply_action("p2", {"action": "play", "card_id": "8S"})
    assert game.suit_ranges["S"] == (7, 8)

    # p3 plays 7C -> starts Clubs at (7, 7)
    assert set(game.to_dict("p3")["legal_card_ids"]) == {"7C", "7D"}
    game.apply_action("p3", {"action": "play", "card_id": "7C"})
    assert game.suit_ranges["C"] == (7, 7)


def test_sevens_clean_sweep_and_reveal_at_finish() -> None:
    game = SevensGame(players=_make_players(3), seed=3)
    p0, p1, p2 = game.players
    game.is_first_move = False
    game._current_index = 0
    game.suit_ranges = {"S": (7, 7), "H": None, "C": None, "D": None}
    game.board_cards = {"S": [_sevens_card("7S")], "H": [], "C": [], "D": []}

    p0.hand = [_sevens_card("6S")]
    p1.hand = [_sevens_card("KD")]  # forced cover (+13)
    p2.hand = [_sevens_card("8S")]

    r0 = game.apply_action("p0", {"action": "play", "card_id": "6S"})
    assert r0["clean_sweep"] is True
    assert p0.clean_sweep is True
    assert p0.clean_sweep_bonus == CLEAN_SWEEP_BONUS
    assert game.finished is False

    game.apply_action("p1", {"action": "cover", "card_id": "KD"})
    r2 = game.apply_action("p2", {"action": "play", "card_id": "8S"})
    assert r2["finished"] is True
    assert game.finished is True
    assert set(game.winner_ids) == {"p0", "p2"}
    assert game.winner == "draw"
    assert set(game.clean_sweep_ids) == {"p0", "p2"}

    # After game finishes, covered cards & penalty scores are revealed for everyone!
    spec = game.to_dict("")
    p1_view = next(item for item in spec["players"] if item["id"] == "p1")
    assert p1_view["penalty_score"] == 13
    assert [c["id"] for c in p1_view["covered_cards"]] == ["KD"]


@pytest.mark.parametrize("player_count", [3, 4])
@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_sevens_full_ai_matches_3p_and_4p(player_count: int, difficulty: str) -> None:
    for seed in (10, 20):
        game = SevensGame(
            players=_make_players(player_count, ai_count=player_count),
            difficulty=difficulty,
            seed=seed,
        )
        steps = 0
        while not game.finished and steps < 60:
            res = game.ai_step()
            assert res is not None and res["ok"] is True
            steps += 1
        assert game.finished is True
        assert steps == 52
        assert game.move_count == 52
        total_board = sum(len(cards) for cards in game.board_cards.values())
        total_covered = sum(len(p.covered_cards) for p in game.players)
        assert total_board + total_covered == 52
        for p in game.players:
            assert len(p.hand) == 0
            assert p.penalty_score == sum(c.pip_value for c in p.covered_cards)
        min_pen = min(p.penalty_score for p in game.players)
        assert game.winner_ids == [
            p.id for p in game.players if p.penalty_score == min_pen
        ]
        assert game.ai_step() is None


def test_sevens_ai_strategy_and_takeover() -> None:
    # Smart AI prefers covering low pip (AS=1) over high pip (KD=13) or self-stranding card (8D)
    game = SevensGame(
        players=_make_players(4, ai_count=4), difficulty="hard", seed=15
    )
    game.is_first_move = False
    game._current_index = 0
    game.suit_ranges = {"S": (7, 7), "H": None, "C": None, "D": None}
    game.board_cards = {"S": [_sevens_card("7S")], "H": [], "C": [], "D": []}
    game.players[0].hand = sort_sevens_hand(
        [_sevens_card("AS"), _sevens_card("8D"), _sevens_card("KD")]
    )
    game.players[1].hand = [_sevens_card("8S")]
    game.players[2].hand = [_sevens_card("6S")]
    game.players[3].hand = [_sevens_card("7H")]
    res = game.ai_step("p0")
    assert res is not None and res["action"] == "cover"
    assert [c.id for c in game.players[0].covered_cards] == ["AS"]
    assert game.players[0].penalty_score == 1

    # Takeover test on 3P game
    g3 = SevensGame(players=_make_players(3, ai_count=2), seed=91)
    assert g3.takeover_player_as_ai("p0") is True
    assert g3.takeover_player_as_ai("p0") is False
    assert g3.takeover_player_as_ai("nope") is False
    steps = 0
    while not g3.finished and steps < 60:
        assert g3.ai_step() is not None
        steps += 1
    assert g3.finished is True and steps == 52
