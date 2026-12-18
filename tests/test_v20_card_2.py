from __future__ import annotations

import json
from typing import Any

import pytest
from astrbot_plugin_game_companion.games_v20.base import (
    V20_SPECS_BY_TYPE,
    V20MultiProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.coup import (
    COPIES_PER_ROLE,
    ROLES,
    CoupGame,
)
from astrbot_plugin_game_companion.games_v20.diamant import (
    HAZARD_COPIES,
    HAZARD_TYPES,
    RELIC_CATALOG,
    TREASURE_VALUES,
    CaveCard,
    DiamantGame,
)
from astrbot_plugin_game_companion.games_v20.six_nimmt import (
    SixNimmtGame,
    bullheads_for_card,
)
from astrbot_plugin_game_companion.games_v20.skull import (
    DISC_ROSE,
    DISC_SKULL,
    SkullGame,
)


def _make_players(count: int, *, all_ai: bool = False) -> list[dict[str, Any]]:
    return [
        {
            "id": f"p{i}",
            "name": f"玩家{i}",
            "is_ai": all_ai or (i > 1),
            "visitor_number": None if (all_ai or i > 1) else i,
        }
        for i in range(1, count + 1)
    ]


def _make_humans(count: int) -> list[dict[str, Any]]:
    return [
        {
            "id": f"p{i}",
            "name": f"玩家{i}",
            "is_ai": False,
            "visitor_number": i,
        }
        for i in range(1, count + 1)
    ]


def _run_ai_to_completion(game: Any, *, max_steps: int = 800) -> int:
    steps = 0
    while not game.finished and steps < max_steps:
        pending = game.pending_ai_ids()
        assert pending, f"Stalled in phase={game.phase} with no pending AIs!"
        res = game.ai_step()
        assert res is not None and res.get("ok") is True
        steps += 1
    assert game.finished, (
        f"{game.GAME_TYPE} failed to finish within {max_steps} steps "
        f"(phase={game.phase}, move_count={game.move_count})"
    )
    return steps


# ======================================================================
# 1. Unified V20 Multi Contract & Protocol Compliance
# ======================================================================


@pytest.mark.parametrize(
    ("game_cls", "game_type", "min_p", "max_p", "default_p"),
    [
        (SixNimmtGame, "six_nimmt", 2, 8, 4),
        (CoupGame, "coup", 2, 6, 4),
        (SkullGame, "skull", 2, 6, 4),
        (DiamantGame, "diamant", 2, 6, 4),
    ],
)
def test_v20_multi_contract_and_protocol(
    game_cls: type[Any],
    game_type: str,
    min_p: int,
    max_p: int,
    default_p: int,
) -> None:
    assert game_cls.GAME_TYPE == game_type
    assert game_cls.GAME_KIND == "multi"
    assert game_cls.MIN_PLAYERS == min_p
    assert game_cls.MAX_PLAYERS == max_p
    assert game_cls.DEFAULT_PLAYERS == default_p
    assert game_cls.SUPPORTS_SOLO is False
    assert game_cls.SUPPORTS_COOP is False

    spec = V20_SPECS_BY_TYPE[game_type]
    assert game_cls.TITLE_ZH == spec.title_zh
    assert load_v20_game_class(game_type) is game_cls

    # Bounds rejection
    with pytest.raises(ValueError):
        game_cls(players=_make_humans(min_p - 1))
    with pytest.raises(ValueError):
        game_cls(players=_make_humans(max_p + 1))

    game = game_cls(players=_make_players(default_p), difficulty="hard", seed=42)
    assert isinstance(game, V20MultiProtocol)
    assert game.difficulty == "hard"
    assert game.mode == "multi"
    assert game.finished is False
    assert game.winner is None
    assert game.winner_ids == []
    assert game.move_count == 0
    assert isinstance(game.status_text, str) and len(game.status_text) > 0
    assert isinstance(game.events, list)

    # JSON serializability for player viewer & spectator
    snap_p1 = game.to_dict("p1")
    snap_spec = game.to_dict("")
    json.dumps(snap_p1, ensure_ascii=False)
    json.dumps(snap_spec, ensure_ascii=False)
    json.dumps(game.get_result_summary(), ensure_ascii=False)

    # Takeover human as AI
    assert game.takeover_player_as_ai("p1") is True
    assert game.takeover_player_as_ai("nonexistent") is False
    assert any(p["id"] == "p1" and p["is_ai"] for p in game.to_dict()["players"])


# ======================================================================
# 2. SixNimmtGame (谁是牛头王)
# ======================================================================


def test_six_nimmt_exact_official_bullheads() -> None:
    assert bullheads_for_card(55) == 7
    for mult11 in (11, 22, 33, 44, 66, 77, 88, 99):
        assert bullheads_for_card(mult11) == 5
    for mult10 in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100):
        assert bullheads_for_card(mult10) == 3
    for mult5 in (5, 15, 25, 35, 45, 65, 75, 85, 95):
        assert bullheads_for_card(mult5) == 2
    for regular in (1, 2, 3, 4, 6, 7, 54, 56, 101, 104):
        assert bullheads_for_card(regular) == 1

    # Total bullheads across all 104 cards = 7 + 8*5 + 10*3 + 9*2 + 76*1 = 171
    assert sum(bullheads_for_card(n) for n in range(1, 105)) == 171

    with pytest.raises(ValueError):
        bullheads_for_card(0)
    with pytest.raises(ValueError):
        bullheads_for_card(105)
    with pytest.raises(ValueError):
        bullheads_for_card(True)  # type: ignore[arg-type]


def test_six_nimmt_zero_leak_simultaneous_pick() -> None:
    game = SixNimmtGame(players=_make_humans(3), seed=101)
    assert game.phase == "pick"
    assert game.current_turn_player_id() is None
    assert len(game.rows) == 4
    assert all(len(r) == 1 for r in game.rows)
    assert all(len(p.hand) == 10 for p in game.players)

    # All dealt cards + 4 row starters are strictly unique
    all_dealt = [c for r in game.rows for c in r] + [
        c for p in game.players for c in p.hand
    ]
    assert len(all_dealt) == 34
    assert len(set(all_dealt)) == 34

    p1_card = game.players[0].hand[0]
    p2_card = game.players[1].hand[0]
    game.apply_action("p1", {"action": "play_card", "card": p1_card})

    # P1 cannot pick twice
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "play_card", "card": game.players[0].hand[1]})

    # Strict zero-leak: P2 and spectator MUST NOT see P1's picked card or hand!
    snap_p1 = game.to_dict("p1")
    snap_p2 = game.to_dict("p2")
    snap_spec = game.to_dict("")

    assert snap_p1["my_picked_card"]["number"] == p1_card
    assert snap_p2["my_picked_card"] is None
    assert snap_spec["my_picked_card"] is None
    assert snap_spec["my_hand"] == []
    assert [c["number"] for c in snap_p2["my_hand"]] == game.players[1].hand
    assert p1_card not in [c["number"] for c in snap_p2["my_hand"]]
    assert "hand" not in snap_p2["players"][0]
    assert snap_p2["players"][0]["has_picked"] is True
    assert snap_p2["players"][1]["has_picked"] is False
    # Check lock_pick event does NOT leak P1's secret card
    lock_ev = snap_spec["events"][-1]
    assert lock_ev["kind"] == "lock_pick"
    assert "card" not in lock_ev
    assert f"[{p1_card}]" not in lock_ev["text"]

    # P2 picks too -> still waiting for P3
    game.apply_action("p2", {"action": "play_card", "card": p2_card})
    assert game.phase == "pick"


def test_six_nimmt_sixth_card_eat_and_lowest_card_choose_row() -> None:
    game = SixNimmtGame(players=_make_humans(3), seed=7)

    # Deterministically craft rows and hands to test BOTH 6th-card eat AND lowest-card choose_row
    game.rows = [
        [10, 12, 14, 16, 18],  # Row 0: 5 cards! (3+1+1+1+1 = 7 bullheads)
        [30, 35],              # Row 1: 2 cards (3+2 = 5 bullheads)
        [55],                  # Row 2: 1 card (7 bullheads)
        [80],                  # Row 3: 1 card (3 bullheads)
    ]
    game.players[0].hand = [5, 90]   # 5 < ALL row tails -> triggers choose_row!
    game.players[1].hand = [20, 91]  # 20 lands on Row 0 (tail 18) -> 6th card! Eats Row 0 (7 bh)!
    game.players[2].hand = [40, 92]  # 40 lands on Row 1 (tail 35) -> safe 3rd card!

    game.apply_action("p1", {"action": "play_card", "card": 5})
    game.apply_action("p2", {"action": "play_card", "card": 20})
    res = game.apply_action("p3", {"action": "play_card", "card": 40})

    # Ascending order: 5 resolves FIRST -> lower than all tails (18, 35, 55, 80) -> pauses in choose_row!
    assert res["resolved"] is True
    assert game.phase == "choose_row"
    assert game.current_turn_player_id() == "p1"

    # Wrong player or invalid row rejected
    with pytest.raises(ValueError):
        game.apply_action("p2", {"action": "choose_row", "row": 3})
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "choose_row", "row": 4})

    # P1 chooses Row 3 ([80], only 3 bullheads!) -> P1 eats [80] (+3 bh), Row 3 becomes [5].
    # Then resolution resumes automatically:
    # - P2's 20 -> highest tail < 20 is Row 0 (tail 18, length 5!) -> P2 eats Row 0 (+7 bh), Row 0 becomes [20]!
    # - P3's 40 -> highest tail < 40 is Row 1 (tail 35, length 2) -> appended safely, Row 1 becomes [30, 35, 40]!
    res2 = game.apply_action("p1", {"action": "choose_row", "row": 3})
    assert res2["ok"] is True
    assert game.phase == "pick"
    assert game.players[0].bullheads == 3
    assert game.players[1].bullheads == 7
    assert game.players[2].bullheads == 0
    assert game.rows[3] == [5]
    assert game.rows[0] == [20]
    assert game.rows[1] == [30, 35, 40]
    assert game.rows[2] == [55]


@pytest.mark.parametrize("n_players", [2, 4, 8])
@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_six_nimmt_full_ai_simulation(n_players: int, difficulty: str) -> None:
    game = SixNimmtGame(
        players=_make_players(n_players, all_ai=True),
        difficulty=difficulty,
        seed=100 + n_players,
    )
    _run_ai_to_completion(game, max_steps=500)
    assert game.phase == "finished"
    assert game.winner is not None
    assert len(game.winner_ids) >= 1
    min_bh = min(p.bullheads for p in game.players)
    assert set(game.winner_ids) == {
        p.id for p in game.players if p.bullheads == min_bh
    }
    summary = game.get_result_summary()
    assert summary["finished"] is True
    assert summary["rankings"][0]["bullheads"] == min_bh


def test_six_nimmt_66_bullhead_multi_round_mode() -> None:
    game = SixNimmtGame(
        players=_make_players(4, all_ai=True),
        target_bullheads=66,
        seed=55,
    )
    assert game.max_rounds == 20
    _run_ai_to_completion(game, max_steps=1500)
    assert game.finished is True
    assert game.round >= 1
    assert any(p.bullheads >= 66 for p in game.players) or game.round == 20


# ======================================================================
# 3. CoupGame (政变)
# ======================================================================


def test_coup_initial_invariants_and_2p_starting_coins() -> None:
    # 2P rule: first player starts with 1 coin, second starts with 2 coins
    g2 = CoupGame(players=_make_humans(2), seed=12)
    assert g2.players[0].coins == 1
    assert g2.players[1].coins == 2

    # 4P rule: everyone starts with 2 coins, 15 cards total (3 copies per role)
    g4 = CoupGame(players=_make_humans(4), seed=12)
    assert all(p.coins == 2 for p in g4.players)
    all_cards = list(g4._court_deck) + [c for p in g4.players for c in p.alive_cards]
    assert len(all_cards) == 15
    for role in ROLES:
        assert all_cards.count(role) == COPIES_PER_ROLE


def test_coup_zero_leak_and_mandatory_10_coin_coup() -> None:
    game = CoupGame(players=_make_humans(3), seed=21)
    game.players[0].alive_cards = ["duke", "assassin"]
    game.players[1].alive_cards = ["captain", "contessa"]
    game.players[2].alive_cards = ["ambassador", "duke"]

    # Strict zero-leak check
    snap_p1 = game.to_dict("p1")
    snap_spec = game.to_dict("")
    assert [c["role"] for c in snap_p1["my_cards"]] == ["duke", "assassin"]
    assert snap_spec["my_cards"] == []
    # P2 and P3 cards MUST be None in P1's view and spectator's view
    for p_view in snap_p1["players"]:
        if p_view["id"] != "p1":
            assert all(c["role"] is None for c in p_view["cards"])
    for p_view in snap_spec["players"]:
        assert all(c["role"] is None for c in p_view["cards"])

    # Mandatory Coup when coins >= 10
    game.players[0].coins = 10
    assert game.to_dict("p1")["valid_actions"] == ["coup"]
    for forbidden in ("income", "foreign_aid", "tax", "exchange"):
        with pytest.raises(ValueError):
            game.apply_action("p1", {"action": forbidden})
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "steal", "target_id": "p2"})
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "assassinate", "target_id": "p2"})

    # Executing coup works, deducts 7 coins, prompts target to lose 1 influence
    res = game.apply_action("p1", {"action": "coup", "target_id": "p2"})
    assert res["ok"] is True
    assert game.players[0].coins == 3
    assert game.phase == "lose_influence"
    assert game.current_turn_player_id() == "p2"
    game.apply_action("p2", {"action": "lose_influence", "card_index": 0})
    assert len(game.players[1].alive_cards) == 1
    assert game.players[1].revealed_cards == ["captain"]
    assert game.phase == "action"
    assert game.current_turn_player_id() == "p2"


def test_coup_challenge_success_and_challenge_fail_card_swap() -> None:
    game = CoupGame(players=_make_humans(3), seed=33)
    game.players[0].alive_cards = ["duke", "contessa"]
    game.players[1].alive_cards = ["captain", "ambassador"]
    game.players[2].alive_cards = ["assassin", "captain"]
    game._court_deck = ["duke", "duke", "assassin", "assassin", "captain", "ambassador", "ambassador", "contessa", "contessa"]
    deck_before = len(game._court_deck)

    # 1. P1 plays truthful tax (Duke). P2 challenges -> challenge FAILS!
    # P1 proves Duke, swaps it back & draws replacement; P2 loses 1 influence; P1 gets +3 coins!
    game.apply_action("p1", {"action": "tax"})
    assert game.phase == "response_challenge"
    res = game.apply_action("p2", {"action": "challenge"})
    assert res["challenge_succeeded"] is False
    assert len(game._court_deck) == deck_before  # Swapped 1-for-1!
    assert game.phase == "lose_influence"
    assert game.current_turn_player_id() == "p2"

    game.apply_action("p2", {"action": "lose_influence", "card_index": 1})
    assert game.players[1].revealed_cards == ["ambassador"]
    assert game.players[0].coins == 5  # Started with 2, gained +3 from tax!
    assert game.phase == "action"
    assert game.current_turn_player_id() == "p2"

    # 2. P2 bluffs tax (holds only Captain!). P3 challenges -> challenge SUCCEEDS!
    # P2 has only 1 alive card left -> auto-revealed & eliminated! Action cancelled!
    game.apply_action("p2", {"action": "tax"})
    assert game.phase == "response_challenge"
    res2 = game.apply_action("p3", {"action": "challenge"})
    assert res2["challenge_succeeded"] is True
    assert game.players[1].alive is False
    assert game.players[1].coins == 2  # Did NOT get +3!
    assert game.phase == "action"
    assert game.current_turn_player_id() == "p3"


def test_coup_assassinate_block_bluff_double_elimination_and_refund() -> None:
    # Case A: Bluff assassinate challenged -> 3 coins REFUNDED!
    g_ref = CoupGame(players=_make_humans(3), seed=44)
    g_ref.players[0].alive_cards = ["duke", "duke"]
    g_ref.players[0].coins = 4
    g_ref.apply_action("p1", {"action": "assassinate", "target_id": "p2"})
    assert g_ref.players[0].coins == 1  # Paid up front
    g_ref.apply_action("p2", {"action": "challenge"})
    assert g_ref.players[0].coins == 4  # Refunded when caught bluffing!
    assert g_ref.phase == "lose_influence"
    assert g_ref.current_turn_player_id() == "p1"

    # Case B: Real assassinate -> target bluffs Contessa -> actor challenges block -> DOUBLE KILL!
    game = CoupGame(players=_make_humans(3), seed=45)
    game.players[0].alive_cards = ["assassin", "duke"]
    game.players[0].coins = 4
    game.players[1].alive_cards = ["captain", "ambassador"]  # NO Contessa!
    game.players[2].alive_cards = ["duke", "contessa"]

    game.apply_action("p1", {"action": "assassinate", "target_id": "p2"})
    assert game.players[0].coins == 1
    assert game.phase == "response_challenge"
    game.apply_action("p2", {"action": "pass"})
    game.apply_action("p3", {"action": "pass"})
    assert game.phase == "response_block"
    assert game.pending_player_ids() == ["p2"]  # Only target can block assassinate!

    # P2 bluffs Contessa block
    game.apply_action("p2", {"action": "block", "role": "contessa"})
    assert game.phase == "response_block_challenge"

    # P1 challenges P2's fake Contessa -> P2 must lose 1 influence (from failed bluff)
    # AND then assassination executes and kills P2's remaining 2nd card!
    res = game.apply_action("p1", {"action": "challenge"})
    assert res["challenge_succeeded"] is True
    assert game.phase == "lose_influence"
    assert game.current_turn_player_id() == "p2"
    game.apply_action("p2", {"action": "lose_influence", "card_index": 0})
    # P2 lost card 0 from bluff, then automatically lost their last card from assassination!
    assert game.players[1].alive is False
    assert len(game.players[1].revealed_cards) == 2
    assert game.phase == "action"


def test_coup_ambassador_exchange_zero_leak_and_steal_block() -> None:
    game = CoupGame(players=_make_humans(3), seed=56)
    game.players[0].alive_cards = ["ambassador", "contessa"]
    game.players[1].alive_cards = ["captain", "duke"]
    game.players[2].alive_cards = ["assassin", "duke"]
    deck_size = len(game._court_deck)

    game.apply_action("p1", {"action": "exchange"})
    game.apply_action("p2", {"action": "pass"})
    game.apply_action("p3", {"action": "pass"})
    assert game.phase == "exchange_pick"
    assert game.current_turn_player_id() == "p1"

    # Zero-leak: ONLY p1 sees exchange_options!
    snap_p1 = game.to_dict("p1")
    snap_p2 = game.to_dict("p2")
    snap_spec = game.to_dict("")
    assert snap_p1["exchange_options"] is not None
    assert len(snap_p1["exchange_options"]["pool"]) == 4
    assert snap_p1["exchange_options"]["keep_count"] == 2
    assert snap_p2["exchange_options"] is None
    assert snap_spec["exchange_options"] is None

    # Invalid keep count rejected
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "exchange_pick", "keep_indices": [0]})

    # Keep indices [1, 3]
    kept_expected = [
        snap_p1["exchange_options"]["pool"][1]["role"],
        snap_p1["exchange_options"]["pool"][3]["role"],
    ]
    game.apply_action("p1", {"action": "exchange_pick", "keep_indices": [1, 3]})
    assert game.players[0].alive_cards == kept_expected
    assert len(game._court_deck) == deck_size
    assert game.phase == "action"

    # Steal blocked by Ambassador/Captain + foreign aid blocked by Duke
    game.players[1].alive_cards = ["captain", "duke"]
    game.players[2].alive_cards = ["ambassador", "contessa"]
    game.players[2].coins = 3
    game.apply_action("p2", {"action": "steal", "target_id": "p3"})
    game.apply_action("p1", {"action": "pass"})
    game.apply_action("p3", {"action": "pass"})
    assert game.phase == "response_block"
    game.apply_action("p3", {"action": "block", "role": "ambassador"})
    assert game.phase == "response_block_challenge"
    game.apply_action("p1", {"action": "pass"})
    game.apply_action("p2", {"action": "pass"})
    assert game.players[2].coins == 3  # Steal blocked!
    assert game.phase == "action"


def test_coup_foreign_aid_duke_block_and_ai_guaranteed_bluff_catch() -> None:
    # 1. Foreign aid unblocked (+2) vs blocked by Duke
    game = CoupGame(players=_make_humans(2), seed=61)
    game.players[0].alive_cards = ["captain", "contessa"]
    game.players[1].alive_cards = ["duke", "assassin"]
    game.apply_action("p1", {"action": "foreign_aid"})
    assert game.phase == "response_block"
    game.apply_action("p2", {"action": "block", "role": "duke"})
    assert game.phase == "response_block_challenge"
    # P1 passes -> block succeeds -> P1 still has 1 coin (2P opener)!
    game.apply_action("p1", {"action": "pass"})
    assert game.players[0].coins == 1
    assert game.phase == "action"

    # P2 takes unblocked foreign_aid -> +2 coins
    game.apply_action("p2", {"action": "foreign_aid"})
    game.apply_action("p1", {"action": "pass"})
    assert game.players[1].coins == 4

    # 2. Hard AI with mathematical proof (3/3 Dukes accounted for) ALWAYS catches bluff!
    g_ai = CoupGame(players=_make_players(3, all_ai=False), difficulty="hard", seed=62)
    g_ai.players[0].alive_cards = ["captain", "contessa"]  # P1 (human) has NO Duke!
    g_ai.players[1].alive_cards = ["duke", "ambassador"]   # P2 (AI) holds 1 Duke
    g_ai.players[1].revealed_cards = ["duke"]              # 2nd Duke revealed
    g_ai.players[2].revealed_cards = ["duke"]              # 3rd Duke revealed!
    g_ai.players[2].alive_cards = ["assassin"]

    g_ai.apply_action("p1", {"action": "tax"})  # P1 blatantly bluffs Duke!
    assert g_ai.phase == "response_challenge"
    res = g_ai.ai_step("p2")
    assert res is not None
    assert res["action"] == "challenge"
    assert res["challenge_succeeded"] is True
    assert g_ai.phase == "lose_influence"
    assert g_ai.current_turn_player_id() == "p1"


@pytest.mark.parametrize("n_players", [2, 4, 6])
@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_coup_full_ai_simulation(n_players: int, difficulty: str) -> None:
    game = CoupGame(
        players=_make_players(n_players, all_ai=True),
        difficulty=difficulty,
        seed=200 + n_players,
    )
    _run_ai_to_completion(game, max_steps=1000)
    assert game.phase == "finished"
    alive = [p for p in game.players if p.alive]
    assert len(alive) == 1
    assert game.winner == alive[0].id
    assert game.winner_ids == [alive[0].id]
    # Card conservation invariant still holds at game end!
    total_cards = len(game._court_deck) + sum(
        len(p.alive_cards) + len(p.revealed_cards) for p in game.players
    )
    assert total_cards == 15


# ======================================================================
# 4. SkullGame (骷髅玫瑰)
# ======================================================================


def test_skull_zero_leak_own_stack_first_and_win_2_points() -> None:
    game = SkullGame(players=_make_humans(3), seed=77)
    assert game.phase == "initial_place"
    assert all(
        p.coasters.count(DISC_ROSE) == 3 and p.coasters.count(DISC_SKULL) == 1
        for p in game.players
    )

    # Round 1: initial simultaneous placement
    game.apply_action("p1", {"action": "place", "disc": "rose"})
    # Strict zero-leak: P2 & spectator MUST NOT see what P1 placed!
    snap_p2 = game.to_dict("p2")
    snap_spec = game.to_dict("")
    assert snap_p2["players"][0]["stack"] == [
        {"revealed": False, "disc": None, "disc_zh": "暗置"}
    ]
    assert "coasters" not in snap_p2["players"][0]
    assert snap_spec["my_stack"] == []
    assert snap_spec["my_hand"] == []

    game.apply_action("p2", {"action": "place", "disc": "rose"})
    game.apply_action("p3", {"action": "place", "disc": "skull"})
    assert game.phase == "turn_action"
    assert game.current_turn_player_id() == "p1"

    # P1 stacks a second rose, P2 bids 2, P3 passes, P1 raises to 3, P2 passes -> P1 flips!
    game.apply_action("p1", {"action": "place", "disc": "rose"})
    game.apply_action("p2", {"action": "bid", "amount": 2})
    assert game.phase == "bidding"
    game.apply_action("p3", {"action": "pass"})
    game.apply_action("p1", {"action": "bid", "amount": 3})
    game.apply_action("p2", {"action": "pass"})

    assert game.phase == "flipping"
    assert game.current_turn_player_id() == "p1"
    assert game.to_dict("p1")["must_flip_self"] is True

    # P1 MUST flip ALL own discs (2 of them) BEFORE touching P2!
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "flip", "target_id": "p2"})

    game.apply_action("p1", {"action": "flip", "target_id": "p1"})
    # Still 1 own disc unflipped -> STILL cannot flip P2!
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "flip", "target_id": "p2"})

    game.apply_action("p1", {"action": "flip", "target_id": "p1"})
    assert game.to_dict("p1")["must_flip_self"] is False

    # Now flip P2's rose -> 3/3 roses -> P1 scores Point 1 & starts Round 2!
    game.apply_action("p1", {"action": "flip", "target_id": "p2"})
    assert game.players[0].points == 1
    assert game.round == 2
    assert game.phase == "initial_place"

    # Round 2: P1 bids 1 and flips own rose -> Point 2 -> WINS!
    game.apply_action("p1", {"action": "place", "disc": "rose"})
    game.apply_action("p2", {"action": "place", "disc": "rose"})
    game.apply_action("p3", {"action": "place", "disc": "rose"})
    game.apply_action("p1", {"action": "bid", "amount": 1})
    game.apply_action("p2", {"action": "pass"})
    game.apply_action("p3", {"action": "pass"})
    assert game.phase == "flipping"
    game.apply_action("p1", {"action": "flip", "target_id": "p1"})

    assert game.finished is True
    assert game.phase == "finished"
    assert game.winner == "p1"
    assert game.winner_ids == ["p1"]


def test_skull_own_skull_choose_discard_and_opponent_skull_elimination() -> None:
    game = SkullGame(players=_make_humans(2), seed=88)

    # 1. Own skull -> enters choose_discard!
    game.apply_action("p1", {"action": "place", "disc": "skull"})
    game.apply_action("p2", {"action": "place", "disc": "rose"})
    game.apply_action("p1", {"action": "bid", "amount": 2})  # Max bid -> immediate flipping!
    assert game.phase == "flipping"
    res = game.apply_action("p1", {"action": "flip", "target_id": "p1"})
    assert res["disc"] == DISC_SKULL
    assert res["hit_own_skull"] is True
    assert game.phase == "choose_discard"
    assert game.current_turn_player_id() == "p1"

    game.apply_action("p1", {"action": "discard", "disc": "rose"})
    assert len(game.players[0].coasters) == 3
    assert game.players[0].coasters.count(DISC_SKULL) == 1
    assert game.players[0].coasters.count(DISC_ROSE) == 2
    assert game.phase == "initial_place"

    # 2. Opponent skull eliminates player when down to 1 coaster!
    game.players[0].coasters = [DISC_ROSE]
    game._start_round(3, starter_index=0)
    game.apply_action("p1", {"action": "place", "disc": "rose"})
    game.apply_action("p2", {"action": "place", "disc": "skull"})
    # P1 has empty hand -> cannot place, MUST bid!
    with pytest.raises(ValueError):
        game.apply_action("p1", {"action": "place", "disc": "rose"})
    game.apply_action("p1", {"action": "bid", "amount": 2})  # Max bid -> flipping!
    assert game.phase == "flipping"
    game.apply_action("p1", {"action": "flip", "target_id": "p1"})
    game.apply_action("p1", {"action": "flip", "target_id": "p2"})  # Hits P2's skull!

    assert game.players[0].alive is False
    assert len(game.players[0].coasters) == 0
    assert game.finished is True
    assert game.winner == "p2"
    assert game.winner_ids == ["p2"]


def test_skull_top_down_flip_order_verification() -> None:
    game = SkullGame(players=_make_humans(2), seed=89)
    # P1 places SKULL on bottom, then ROSE on top!
    game.apply_action("p1", {"action": "place", "disc": "skull"})
    game.apply_action("p2", {"action": "place", "disc": "rose"})
    game.apply_action("p1", {"action": "place", "disc": "rose"})
    # P2 bids 1, P1 passes? No, let P2 place rose and P1 bid 1!
    game.apply_action("p2", {"action": "place", "disc": "rose"})
    game.apply_action("p1", {"action": "bid", "amount": 1})
    game.apply_action("p2", {"action": "pass"})

    assert game.phase == "flipping"
    assert game.highest_bidder_id == "p1"
    # Flipping top disc of P1's stack reveals ROSE -> hits bid of 1 cleanly without exposing bottom SKULL!
    res = game.apply_action("p1", {"action": "flip", "target_id": "p1"})
    assert res["disc"] == DISC_ROSE
    assert game.players[0].points == 1
    assert game.round == 2


@pytest.mark.parametrize("n_players", [2, 4, 6])
@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_skull_full_ai_simulation(n_players: int, difficulty: str) -> None:
    game = SkullGame(
        players=_make_players(n_players, all_ai=True),
        difficulty=difficulty,
        seed=300 + n_players,
    )
    _run_ai_to_completion(game, max_steps=1200)
    assert game.phase == "finished"
    assert game.winner is not None
    winner_p = next(p for p in game.players if p.id == game.winner)
    assert winner_p.points >= game.win_points or len([p for p in game.players if p.alive]) == 1


# ======================================================================
# 5. DiamantGame (星窟探险 / 印加宝藏)
# ======================================================================


def test_diamant_deck_composition_and_relic_values() -> None:
    assert len(TREASURE_VALUES) == 15
    assert min(TREASURE_VALUES) == 1 and max(TREASURE_VALUES) == 17
    assert len(HAZARD_TYPES) == 5
    assert HAZARD_COPIES == 3
    assert [r["points"] for r in RELIC_CATALOG] == [5, 5, 5, 10, 10]

    game = DiamantGame(players=_make_humans(3), seed=99)
    # 15 treasure + 15 hazard + 1 relic = 31 cards, minus 1 flipped at expedition start = 30 remaining
    assert game.to_dict("p1")["deck_remaining"] == 30
    assert len(game.path) == 1
    assert game.phase == "decide"


def test_diamant_zero_leak_solo_relic_and_shared_return_no_relic() -> None:
    game = DiamantGame(players=_make_humans(3), seed=10)

    # Craft deterministic path: 11-gem treasure (3 players -> 3 each, 2 on floor) + 5-pt relic!
    game.path = [
        {"step": 1, "kind": "treasure", "gems": 11, "split_each": 3, "floor_gems": 2},
        {
            "step": 2,
            "kind": "relic",
            "relic_id": "relic_1",
            "relic_name": "星辉权杖",
            "relic_points": 5,
            "claimed_by": None,
            "floor_gems": 0,
        },
    ]
    for p in game.players:
        p.in_cave = True
        p.pocket = 3
        p.chest = 0
        p.relic_points = 0
    # Top of deck (popped next) is a safe 5-gem treasure
    game._expedition_deck = [CaveCard(kind="treasure", gems=5)]
    game._pending_choices.clear()
    game.phase = "decide"

    # P1 secretly chooses "return" -> STRICT ZERO-LEAK to P2 and spectator!
    game.apply_action("p1", {"action": "decide", "choice": "return"})
    snap_p1 = game.to_dict("p1")
    snap_p2 = game.to_dict("p2")
    snap_spec = game.to_dict("")
    assert snap_p1["my_choice"] == "return"
    assert snap_p2["my_choice"] is None
    assert snap_spec["my_choice"] is None
    assert snap_p2["players"][0]["has_decided"] is True
    assert "return" not in json.dumps(snap_spec["events"])

    # P2 and P3 choose "continue" -> P1 is the SOLO returner!
    game.apply_action("p2", {"action": "continue"})
    game.apply_action("p3", {"action": "continue"})

    # P1 banks pocket(3) + floor(2) = 5 chest AND claims the 5-pt Relic! Total = 10!
    assert game.players[0].in_cave is False
    assert game.players[0].chest == 5
    assert game.players[0].relic_points == 5
    assert game.players[0].total_score == 10
    assert game.path[1]["claimed_by"] == "p1"

    # P2 & P3 flipped the 5-gem treasure -> each +2 pocket (3+2=5), 1 left on floor
    assert game.players[1].pocket == 5
    assert game.players[2].pocket == 5
    assert game._total_floor_gems() == 1

    # Now add a 10-pt relic and have BOTH P2 and P3 return together -> NO ONE claims relic!
    game.path.append(
        {
            "step": 3,
            "kind": "relic",
            "relic_id": "relic_4",
            "relic_name": "虚空王冠",
            "relic_points": 10,
            "claimed_by": None,
            "floor_gems": 0,
        }
    )
    # Give floor 3 gems so 2 returners split 1 each + 1 remainder
    game.path[-2]["floor_gems"] = 3
    game.apply_action("p2", {"action": "return"})
    game.apply_action("p3", {"action": "return"})

    # Both banked 5 + 1 = 6 chest, NEITHER claimed the 10-pt relic, and expedition advanced to 2!
    assert game.players[1].chest == 6
    assert game.players[2].chest == 6
    assert game.players[1].relic_points == 0
    assert game.players[2].relic_points == 0
    assert game.expedition == 2


def test_diamant_duplicate_hazard_bust_wipes_pocket_and_removes_hazard() -> None:
    game = DiamantGame(players=_make_humans(2), seed=11)

    game.path = [
        {"step": 1, "kind": "treasure", "gems": 14, "split_each": 7, "floor_gems": 0},
        {
            "step": 2,
            "kind": "hazard",
            "hazard_type": "lava",
            "hazard_name": "熔岩",
            "is_bust": False,
            "floor_gems": 0,
        },
    ]
    game.seen_hazards = ["lava"]
    game.players[0].in_cave = True
    game.players[0].pocket = 7
    game.players[0].chest = 4
    game.players[1].in_cave = True
    game.players[1].pocket = 7
    game.players[1].chest = 2
    game._pending_choices.clear()
    # Next popped card is a SECOND "lava" hazard!
    game._expedition_deck = [CaveCard(kind="hazard", hazard_type="lava")]

    # P1 returns safely (+7 pocket banked -> chest 11), P2 pushes luck and hits duplicate lava!
    game.apply_action("p1", {"action": "return"})
    game.apply_action("p2", {"action": "continue"})

    assert game.players[0].chest == 11
    assert game.players[1].chest == 2  # Pocket of 7 WIPED! Chest untouched!
    assert game.players[1].busts == 1
    assert "lava" in game.removed_hazards
    assert game._hazard_pool["lava"] == HAZARD_COPIES - 1
    assert game.expedition == 2
    assert game.expedition_history[0]["busted"] is True
    assert game.expedition_history[0]["bust_hazard"] == "lava"


@pytest.mark.parametrize("n_players", [2, 4, 6])
@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_diamant_full_ai_simulation(n_players: int, difficulty: str) -> None:
    game = DiamantGame(
        players=_make_players(n_players, all_ai=True),
        difficulty=difficulty,
        seed=400 + n_players,
    )
    _run_ai_to_completion(game, max_steps=1000)
    assert game.phase == "finished"
    assert game.expedition == 5
    assert len(game.expedition_history) == 5
    max_score = max(p.total_score for p in game.players)
    assert set(game.winner_ids) == {
        p.id for p in game.players if p.total_score == max_score
    }
    summary = game.get_result_summary()
    assert summary["finished"] is True
    assert summary["rankings"][0]["total_score"] == max_score


@pytest.mark.parametrize(
    "game_cls",
    [SixNimmtGame, CoupGame, SkullGame, DiamantGame],
)
def test_v20_card_2_multi_seed_stress_no_stalls_or_crashes(game_cls: type[Any]) -> None:
    for seed in range(1, 11):
        n_p = 2 + (seed % 4)  # 2..5 players
        game = game_cls(
            players=_make_players(n_p, all_ai=True),
            difficulty="normal" if seed % 2 == 0 else "hard",
            seed=1000 + seed,
        )
        _run_ai_to_completion(game, max_steps=1200)
        assert game.finished is True
        assert game.phase == "finished"
        assert game.winner is not None
        # Final snapshot & result summary must be cleanly JSON-serializable
        json.dumps(game.to_dict(""), ensure_ascii=False)
        json.dumps(game.get_result_summary(), ensure_ascii=False)

