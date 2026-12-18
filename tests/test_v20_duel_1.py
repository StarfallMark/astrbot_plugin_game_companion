from __future__ import annotations

import json
from collections import Counter
from typing import Any

import pytest
from astrbot_plugin_game_companion.games_v20.base import (
    V20DuelProtocol,
    V20MultiProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.jaipur import (
    CAMEL_BONUS_POINTS,
    DECK_COMPOSITION,
    GOOD_TYPES,
    HAND_LIMIT,
    INITIAL_BONUS_TOKENS,
    INITIAL_GOOD_TOKENS,
    JaipurGame,
)
from astrbot_plugin_game_companion.games_v20.jaipur import (
    TOTAL_CARDS as JAIPUR_TOTAL_CARDS,
)
from astrbot_plugin_game_companion.games_v20.lost_cities import (
    EXPEDITION_COLORS,
    LostCitiesCard,
    LostCitiesGame,
    build_lost_cities_deck,
    score_expedition,
)
from astrbot_plugin_game_companion.games_v20.lost_cities import (
    HAND_SIZE as LC_HAND_SIZE,
)
from astrbot_plugin_game_companion.games_v20.lost_cities import (
    TOTAL_CARDS as LC_TOTAL_CARDS,
)
from astrbot_plugin_game_companion.games_v20.rummikub import (
    INITIAL_HAND_SIZE,
    INITIAL_MELD_MIN_POINTS,
    JOKER_PENALTY,
    RUMMIKUB_COLORS,
    TOTAL_TILES,
    RummikubGame,
    RummikubTile,
    build_rummikub_bag,
    validate_meld,
)


def _rummikub_players(humans: int, ais: int) -> list[dict[str, Any]]:
    roster: list[dict[str, Any]] = []
    for i in range(1, humans + 1):
        roster.append(
            {
                "id": f"h_{i}",
                "seat_id": f"h_{i}",
                "visitor_number": i,
                "name": f"玩家{i}",
                "is_ai": False,
            }
        )
    for j in range(1, ais + 1):
        roster.append(
            {
                "id": f"ai_{j}",
                "seat_id": f"ai_{j}",
                "visitor_number": None,
                "name": f"拉密AI{j}",
                "is_ai": True,
            }
        )
    return roster


def _tile(color: str, num: int, copy: int = 1) -> RummikubTile:
    if color == "joker":
        return RummikubTile(id=f"joker_{copy}", color="joker", number=0, is_joker=True)
    return RummikubTile(
        id=f"{color}_{num:02d}_{copy}",
        color=color,  # type: ignore[arg-type]
        number=num,
        is_joker=False,
    )


def _lc_card(color: str, val: int, wager_idx: int = 1) -> LostCitiesCard:
    if val == 0:
        return LostCitiesCard(
            id=f"{color}_w{wager_idx}",
            color=color,  # type: ignore[arg-type]
            value=0,
            is_wager=True,
        )
    return LostCitiesCard(
        id=f"{color}_{val:02d}",
        color=color,  # type: ignore[arg-type]
        value=val,
        is_wager=False,
    )


# ======================================================================
# 0. V20 Contract & Registry Compliance
# ======================================================================


def test_v20_contracts_and_registry_loading() -> None:
    assert load_v20_game_class("rummikub") is RummikubGame
    assert load_v20_game_class("jaipur") is JaipurGame
    assert load_v20_game_class("lost_cities") is LostCitiesGame

    r = RummikubGame(players=_rummikub_players(1, 1), difficulty="normal", seed=1)
    j = JaipurGame(difficulty="normal", mode="duel", seed=1)
    lc = LostCitiesGame(difficulty="normal", mode="duel", seed=1)

    assert isinstance(r, V20MultiProtocol)
    assert isinstance(j, V20DuelProtocol)
    assert isinstance(lc, V20DuelProtocol)

    assert RummikubGame.GAME_TYPE == "rummikub"
    assert RummikubGame.GAME_KIND == "multi"
    assert (RummikubGame.MIN_PLAYERS, RummikubGame.MAX_PLAYERS, RummikubGame.DEFAULT_PLAYERS) == (2, 4, 2)
    assert RummikubGame.SUPPORTS_SOLO is False and RummikubGame.SUPPORTS_COOP is False

    for cls, gtype in ((JaipurGame, "jaipur"), (LostCitiesGame, "lost_cities")):
        assert cls.GAME_TYPE == gtype
        assert cls.GAME_KIND == "duel"
        assert (cls.MIN_PLAYERS, cls.MAX_PLAYERS, cls.DEFAULT_PLAYERS) == (1, 2, 2)
        assert cls.SUPPORTS_SOLO is False and cls.SUPPORTS_COOP is False

    for g in (r, j, lc):
        for attr in (
            "difficulty",
            "mode",
            "phase",
            "finished",
            "winner",
            "winner_ids",
            "move_count",
            "status_text",
            "events",
        ):
            assert hasattr(g, attr)
        snap = g.to_dict()
        summary = g.get_result_summary()
        json.dumps(snap, ensure_ascii=False)
        json.dumps(summary, ensure_ascii=False)


# ======================================================================
# 1. RummikubGame (拉密)
# ======================================================================


def test_rummikub_bag_and_meld_validation_edge_cases() -> None:
    bag = build_rummikub_bag()
    assert len(bag) == TOTAL_TILES == 106
    assert len({t.id for t in bag}) == 106
    jokers = [t for t in bag if t.is_joker]
    assert len(jokers) == 2
    numbered = [t for t in bag if not t.is_joker]
    assert len(numbered) == 104
    counts = Counter((t.color, t.number) for t in numbered)
    assert len(counts) == len(RUMMIKUB_COLORS) * 13
    assert all(v == 2 for v in counts.values())

    # Valid groups
    g3 = validate_meld([_tile("red", 7), _tile("blue", 7), _tile("amber", 7)])
    assert g3.valid and g3.kind == "group" and g3.points == 21
    g4 = validate_meld(
        [_tile("red", 10), _tile("blue", 10), _tile("amber", 10), _tile("violet", 10)]
    )
    assert g4.valid and g4.kind == "group" and g4.points == 40
    gj = validate_meld([_tile("red", 10), _tile("blue", 10), _tile("joker", 0, 1)])
    assert gj.valid and gj.kind == "group" and gj.points == 30

    # Invalid groups
    assert not validate_meld([_tile("red", 7, 1), _tile("red", 7, 2), _tile("blue", 7)]).valid
    assert not validate_meld([_tile("red", 7), _tile("blue", 8), _tile("amber", 7)]).valid
    assert not validate_meld([_tile("red", 7), _tile("blue", 7)]).valid
    assert not validate_meld(
        [
            _tile("red", 7),
            _tile("blue", 7),
            _tile("amber", 7),
            _tile("violet", 7),
            _tile("joker", 0, 1),
        ]
    ).valid

    # Valid runs (including joker gap & high-end interpretation)
    r3 = validate_meld([_tile("blue", 5), _tile("blue", 6), _tile("blue", 7)])
    assert r3.valid and r3.kind == "run" and r3.points == 18
    r_gap = validate_meld([_tile("amber", 9), _tile("joker", 0, 1), _tile("amber", 11)])
    assert r_gap.valid and r_gap.kind == "run" and r_gap.points == 30
    r_high = validate_meld([_tile("red", 11), _tile("red", 12), _tile("joker", 0, 1)])
    assert r_high.valid and r_high.kind == "run" and r_high.points == 36  # 11+12+13
    r_top = validate_meld([_tile("red", 12), _tile("red", 13), _tile("joker", 0, 1)])
    assert r_top.valid and r_top.kind == "run" and r_top.points == 36  # 11+12+13
    r_full = validate_meld([_tile("violet", n) for n in range(1, 14)])
    assert r_full.valid and r_full.kind == "run" and r_full.points == 91

    # Invalid runs (wrap-around, mixed color, duplicate number, too big gap)
    assert not validate_meld([_tile("red", 12), _tile("red", 13), _tile("red", 1)]).valid
    assert not validate_meld([_tile("red", 4), _tile("blue", 5), _tile("red", 6)]).valid
    assert not validate_meld([_tile("red", 4, 1), _tile("red", 4, 2), _tile("red", 5)]).valid
    assert not validate_meld([_tile("red", 1), _tile("joker", 0, 1), _tile("red", 4)]).valid


def test_rummikub_initial_meld_rearrangement_and_guards() -> None:
    with pytest.raises(ValueError):
        RummikubGame(players=_rummikub_players(1, 0))
    with pytest.raises(ValueError):
        RummikubGame(players=_rummikub_players(2, 3))

    game = RummikubGame(players=_rummikub_players(2, 0), seed=42)
    assert len(game.seats[0].hand) == INITIAL_HAND_SIZE
    assert len(game.seats[1].hand) == INITIAL_HAND_SIZE
    assert len(game.pool) == TOTAL_TILES - 2 * INITIAL_HAND_SIZE

    # Craft deterministic hands for testing exact initial meld + rearrangement rules
    p1 = game.seats[0]
    p2 = game.seats[1]
    p1.hand = [
        _tile("red", 4, 1),
        _tile("red", 5, 1),
        _tile("red", 6, 1),
        _tile("red", 7, 1),
        _tile("red", 8, 1),  # sum = 30 exact!
        _tile("blue", 9, 1),
        _tile("blue", 9, 2),
    ]
    p2.hand = [
        _tile("red", 6, 2),  # will split p1's run after p2 melds!
        _tile("amber", 9, 1),
        _tile("amber", 10, 1),
        _tile("amber", 11, 1),  # sum = 30
        _tile("violet", 2, 1),
        _tile("violet", 3, 1),
        _tile("violet", 4, 1),  # sum = 9 (< 30)
    ]

    # 1. Reject initial meld < 30 (4+5+6 = 15)
    with pytest.raises(ValueError, match="30"):
        game.apply_action(
            "h_1", {"action": "play_meld", "tile_ids": ["red_04_1", "red_05_1", "red_06_1"]}
        )

    # 2. Accept exact 30-pt initial meld (4+5+6+7+8 = 30)
    res1 = game.apply_action(
        "h_1",
        {
            "action": "play_meld",
            "tile_ids": ["red_04_1", "red_05_1", "red_06_1", "red_07_1", "red_08_1"],
        },
    )
    assert res1["ok"] is True and res1["initial_meld"] is True
    assert p1.has_melded is True
    assert game.current_turn_player_id() == "h_2"

    # 3. Before p2 initial meld: CANNOT add_to_meld or modify p1's table meld!
    with pytest.raises(ValueError, match="破冰"):
        game.apply_action(
            "h_2", {"action": "add_to_meld", "meld_index": 0, "tile_ids": ["red_06_2"]}
        )
    with pytest.raises(ValueError, match="破冰"):
        game.apply_action(
            "h_2",
            {
                "action": "submit_table",
                "table_melds": [
                    ["red_04_1", "red_05_1", "red_06_1"],
                    ["red_06_2", "red_07_1", "red_08_1"],
                    ["amber_09_1", "amber_10_1", "amber_11_1"],
                ],
            },
        )
    # Also reject < 30 pure hand meld for p2
    with pytest.raises(ValueError, match="30"):
        game.apply_action(
            "h_2",
            {"action": "play_meld", "tile_ids": ["violet_02_1", "violet_03_1", "violet_04_1"]},
        )

    # 4. p2 completes valid 30-pt initial meld via play_meld
    res2 = game.apply_action(
        "h_2",
        {"action": "play_meld", "tile_ids": ["amber_09_1", "amber_10_1", "amber_11_1"]},
    )
    assert res2["ok"] is True and p2.has_melded is True

    # p1 draws so it's p2's turn again
    game.apply_action("h_1", {"action": "draw"})

    # 5. p2 rejects stealing table tile (missing amber_11_1)
    with pytest.raises(ValueError, match="回收"):
        game.apply_action(
            "h_2",
            {
                "action": "submit_table",
                "table_melds": [
                    ["red_04_1", "red_05_1", "red_06_1"],
                    ["red_06_2", "red_07_1", "red_08_1"],
                ],
            },
        )

    # 6. p2 rejects submitting unchanged table (0 hand tiles played)
    with pytest.raises(ValueError, match="至少"):
        game.apply_action(
            "h_2",
            {
                "action": "submit_table",
                "table_melds": [
                    ["red_04_1", "red_05_1", "red_06_1", "red_07_1", "red_08_1"],
                    ["amber_09_1", "amber_10_1", "amber_11_1"],
                ],
            },
        )

    # 7. p2 performs FULL TABLE REARRANGEMENT: splits red 4-8 with hand red_06_2!
    res3 = game.apply_action(
        "h_2",
        {
            "action": "submit_table",
            "table_melds": [
                ["red_04_1", "red_05_1", "red_06_1"],
                ["red_06_2", "red_07_1", "red_08_1"],
                ["amber_09_1", "amber_10_1", "amber_11_1"],
            ],
        },
    )
    assert res3["ok"] is True and res3["played_count"] == 1
    assert len(game.table_melds) == 3

    # 8. p2 empties rack on next turn -> wins with exact positive sum of opponent penalties!
    game.apply_action("h_1", {"action": "draw"})
    p1.hand = [_tile("red", 5, 2), _tile("joker", 0, 1)]  # penalty = 5 + 30 = 35
    res_win = game.apply_action(
        "h_2",
        {"action": "play_meld", "tile_ids": ["violet_02_1", "violet_03_1", "violet_04_1"]},
    )
    assert res_win["finished"] is True
    assert game.finished is True
    assert game.winner == "h_2"
    assert game.winner_ids == ["h_2"]
    assert p1.score == -(5 + JOKER_PENALTY)
    assert p2.score == 5 + JOKER_PENALTY


def test_rummikub_ai_rearrangement_hint_stalemate_and_zero_leak() -> None:
    # A. Zero-leak check before game finishes
    game = RummikubGame(players=_rummikub_players(1, 2), seed=77)
    snap_h = game.to_dict("h_1")
    snap_spec = game.to_dict("")
    raw_h = json.dumps(snap_h, ensure_ascii=False)
    raw_spec = json.dumps(snap_spec, ensure_ascii=False)

    assert len(snap_h["my_hand"]) == INITIAL_HAND_SIZE
    assert snap_spec["my_hand"] == []
    for ai_seat in game.seats[1:]:
        for t in ai_seat.hand:
            assert t.id not in raw_h, f"Leaked opponent tile {t.id} to human!"
            assert t.id not in raw_spec, f"Leaked tile {t.id} to spectator!"
    for t in game.pool:
        assert t.id not in raw_h, f"Leaked pool tile {t.id}!"
        assert t.id not in raw_spec, f"Leaked pool tile {t.id}!"
    for h_tile in game.seats[0].hand:
        assert h_tile.id not in raw_spec, f"Leaked human tile {h_tile.id} to spectator!"

    # B. Verify AI & auto_hint actually split a run and borrow from a 4-group!
    rearr = RummikubGame(players=_rummikub_players(1, 1), difficulty="hard", seed=9)
    rearr.seats[0].has_melded = True
    rearr.seats[1].has_melded = True
    rearr.table_melds = [
        validate_meld(
            [
                _tile("red", 5, 1),
                _tile("blue", 5, 1),
                _tile("amber", 5, 1),
                _tile("violet", 5, 1),
            ]
        ),
        validate_meld(
            [
                _tile("blue", 4, 1),
                _tile("blue", 5, 2),
                _tile("blue", 6, 1),
                _tile("blue", 7, 1),
                _tile("blue", 8, 1),
            ]
        ),
    ]
    # Human hand can borrow red_05_1 from 4-group AND split blue 4-8 with blue_06_2!
    rearr.seats[0].hand = [
        _tile("red", 6, 1),
        _tile("red", 7, 1),
        _tile("blue", 6, 2),
    ]
    hint_res = rearr.apply_action("h_1", {"action": "auto_hint"})
    assert hint_res["ok"] is True
    assert hint_res["hint"]["action"] == "submit_table"
    play_res = rearr.apply_action("h_1", hint_res["hint"])
    assert play_res["finished"] is True
    assert rearr.winner == "h_1"

    # C. Pool exhaustion stalemate scoring (negative remaining tile sum, joker = 30)
    stale = RummikubGame(players=_rummikub_players(2, 0), seed=11)
    stale.pool.clear()
    stale.seats[0].hand = [_tile("red", 3, 1), _tile("joker", 0, 1)]  # -33
    stale.seats[1].hand = [_tile("blue", 10, 1), _tile("amber", 5, 1)]  # -15
    r1 = stale.apply_action("h_1", {"action": "draw"})
    assert r1["finished"] is False
    r2 = stale.apply_action("h_2", {"action": "draw"})
    assert r2["finished"] is True
    assert stale.winner == "h_2"
    assert stale.seats[0].score == -33
    assert stale.seats[1].score == -15
    assert stale.get_result_summary()["end_reason"] == "pool_exhausted"

    # D. Takeover human as AI + regression: ai_step(ai_id) must NEVER hijack human turns!
    tk = RummikubGame(players=_rummikub_players(1, 1), seed=15)
    assert tk.pending_ai_ids() == []
    assert tk.ai_step() is None
    assert tk.ai_step("h_1") is None
    assert tk.move_count == 0
    assert tk.takeover_player_as_ai("h_1") is True
    assert tk.pending_ai_ids() == ["h_1"]
    tk_res = tk.ai_step("h_1")
    assert tk_res is not None and tk_res["ok"] is True and tk_res["actor_id"] == "h_1"

    # E. Duplicate-tile multi-meld exact 30-pt initial meld + joker reclamation by AI
    dup = RummikubGame(players=_rummikub_players(1, 1), difficulty="hard", seed=17)
    dup.seats[0].hand = [
        _tile("red", 4, 1),
        _tile("red", 5, 1),
        _tile("red", 6, 1),    # 15 pts
        _tile("red", 5, 2),
        _tile("blue", 5, 1),
        _tile("amber", 5, 1),  # 15 pts -> total == INITIAL_MELD_MIN_POINTS (30)!
        _tile("violet", 1, 1),
    ]
    hint_dup = dup.apply_action("h_1", {"action": "auto_hint"})
    assert hint_dup["hint"]["action"] == "play_meld"
    assert INITIAL_MELD_MIN_POINTS == 30
    res_dup = dup.apply_action("h_1", hint_dup["hint"])
    assert res_dup["ok"] is True and res_dup["initial_meld"] is True
    assert len(dup.seats[0].hand) == 1

    # Joker reclamation by AI: table has [red_08_1, joker_1(as red 9), red_10_1];
    # AI holds red_09_1 + blue_02_1 + amber_02_1 -> replaces joker_1 with red_09_1 and dumps all 3!
    jrec = RummikubGame(players=_rummikub_players(0, 2), difficulty="hard", seed=19)
    jrec.seats[0].has_melded = True
    jrec.table_melds = [
        validate_meld([_tile("red", 8, 1), _tile("joker", 0, 1), _tile("red", 10, 1)])
    ]
    jrec.seats[0].hand = [_tile("red", 9, 1), _tile("blue", 2, 1), _tile("amber", 2, 1)]
    jres = jrec.ai_step()
    assert jres is not None and jres["finished"] is True
    assert jrec.winner == "ai_1"

    # F. add_to_meld & resign
    add_g = RummikubGame(players=_rummikub_players(2, 0), seed=21)
    add_g.seats[0].has_melded = True
    add_g.table_melds = [
        validate_meld([_tile("blue", 3, 1), _tile("blue", 4, 1), _tile("blue", 5, 1)])
    ]
    add_g.seats[0].hand = [_tile("blue", 6, 1), _tile("red", 1, 1)]
    ares = add_g.apply_action(
        "h_1", {"action": "add_to_meld", "meld_index": 0, "tile_ids": ["blue_06_1"]}
    )
    assert ares["ok"] is True and len(add_g.table_melds[0].ordered_tiles) == 4
    r_res = add_g.apply_action("h_2", {"action": "resign"})
    assert r_res["finished"] is True and add_g.winner == "h_1"


@pytest.mark.parametrize("num_players,diff,seed", [(2, "easy", 101), (3, "normal", 202), (4, "hard", 303)])
def test_rummikub_full_ai_matches_complete_cleanly(
    num_players: int, diff: str, seed: int
) -> None:
    game = RummikubGame(
        players=_rummikub_players(0, num_players), difficulty=diff, seed=seed
    )
    steps = 0
    while not game.finished and steps < 500:
        cur = game.current_turn_player_id()
        assert cur is not None
        assert game.pending_ai_ids() == [cur]
        res = game.ai_step()
        assert res is not None and res["ok"] is True
        steps += 1

    assert game.finished is True
    assert game.winner is not None
    assert len(game.winner_ids) >= 1
    # Conservation of all 106 tiles across table + hands + pool!
    table_count = sum(len(m.ordered_tiles) for m in game.table_melds)
    hand_count = sum(len(s.hand) for s in game.seats)
    assert table_count + hand_count + len(game.pool) == TOTAL_TILES
    assert json.dumps(game.get_result_summary(), ensure_ascii=False)


# ======================================================================
# 2. JaipurGame (斋浦尔)
# ======================================================================


def test_jaipur_setup_tokens_and_action_rules() -> None:
    with pytest.raises(ValueError):
        JaipurGame(mode="solo")

    game = JaipurGame(difficulty="normal", mode="duel", seed=42)
    # Total 55 cards conserved: market(5) + human(5) + bot(5) + deck(40) = 55
    all_cards = (
        list(game.market)
        + list(game.deck)
        + list(game.players["human"].hand)
        + ["camel"] * game.players["human"].camels
        + list(game.players["bot"].hand)
        + ["camel"] * game.players["bot"].camels
    )
    assert len(all_cards) == JAIPUR_TOTAL_CARDS == 55
    assert Counter(all_cards) == Counter(DECK_COMPOSITION)
    assert len(game.market) == 5
    assert game.market.count("camel") >= 3
    assert len(game.deck) == 40
    assert len(game.players["human"].hand) + game.players["human"].camels == 5
    assert len(game.players["bot"].hand) + game.players["bot"].camels == 5

    # Exact token stacks & bonus ranges
    for g in GOOD_TYPES:
        assert tuple(game.good_tokens[g]) == INITIAL_GOOD_TOKENS[g]
    for tier, expected_vals in INITIAL_BONUS_TOKENS.items():
        assert sorted(game.bonus_stacks[tier]) == sorted(expected_vals)

    # Craft deterministic market & human hand to test every rule edge case
    game.market = ["diamond", "gold", "cloth", "camel", "camel"]
    game.players["human"].hand = ["diamond", "leather", "leather", "leather", "spice", "spice"]
    game.players["human"].camels = 2
    game.turn = "human"

    # Reject taking camel via take_good
    with pytest.raises(ValueError, match="骆驼"):
        game.apply_action("human", {"action": "take_good", "market_index": 3})

    # Reject selling 1 diamond (precious min = 2!)
    with pytest.raises(ValueError, match="2"):
        game.apply_action("human", {"action": "sell", "good": "diamond", "count": 1})

    # Reject exchange returning same good type taken (taking diamond, giving diamond)
    with pytest.raises(ValueError, match="同种"):
        game.apply_action(
            "human",
            {
                "action": "exchange",
                "take_indices": [0, 1],
                "give_cards": ["diamond", "leather"],
                "give_camels": 0,
            },
        )

    # Reject exchange taking a camel from market
    with pytest.raises(ValueError, match="骆驼"):
        game.apply_action(
            "human",
            {
                "action": "exchange",
                "take_indices": [0, 3],
                "give_cards": ["leather", "spice"],
                "give_camels": 0,
            },
        )

    # Reject exchange exceeding hand limit (hand=6 + 2 camels given -> 8 > 7!)
    with pytest.raises(ValueError, match="上限"):
        game.apply_action(
            "human",
            {
                "action": "exchange",
                "take_indices": [0, 1],
                "give_cards": [],
                "give_camels": 2,
            },
        )

    # Legal exchange: take diamond + gold, give 1 spice + 1 camel -> hand becomes 7 (exactly HAND_LIMIT!)
    deck_before = len(game.deck)
    ex_res = game.apply_action(
        "human",
        {
            "action": "exchange",
            "take_indices": [0, 1],
            "give_cards": ["spice"],
            "give_camels": 1,
        },
    )
    assert ex_res["ok"] is True
    assert len(game.players["human"].hand) == HAND_LIMIT
    assert game.players["human"].camels == 1
    assert len(game.deck) == deck_before  # exchange never draws from deck!
    assert game.turn == "bot"

    # Bot takes all camels
    cam_res = game.apply_action("bot", {"action": "take_camels"})
    assert cam_res["ok"] is True and cam_res["camels_taken"] == 3  # 2 original + 1 swapped in!
    assert len(game.market) == 5

    # Human has 7 cards -> reject take_good!
    non_camel_idx = next(i for i, c in enumerate(game.market) if c != "camel")
    with pytest.raises(ValueError, match="上限"):
        game.apply_action("human", {"action": "take_good", "market_index": non_camel_idx})

    # Human sells 3 leather -> gets top 3 leather tokens (4+3+2=9) + 3-card bonus (1..3)
    sell_res = game.apply_action("human", {"action": "sell", "good": "leather", "count": 3})
    assert sell_res["ok"] is True
    assert sell_res["good_points"] == 4 + 3 + 2
    assert sell_res["bonus_tier"] == "3"
    assert 1 <= sell_res["bonus_points"] <= 3

    # Test 5-card bonus (8..10 pts), camel-string exchange shorthand, and resign
    g5 = JaipurGame(difficulty="normal", seed=50)
    g5.players["human"].hand = ["cloth"] * 5
    res5 = g5.apply_action("human", {"action": "sell", "good": "cloth", "count": 5})
    assert res5["bonus_tier"] == "5"
    assert 8 <= res5["bonus_points"] <= 10
    assert res5["good_points"] == 5 + 3 + 3 + 2 + 2

    g_ex = JaipurGame(difficulty="normal", seed=51)
    g_ex.market = ["diamond", "gold", "cloth", "camel", "camel"]
    g_ex.players["human"].hand = ["leather", "spice"]
    g_ex.players["human"].camels = 2
    res_ex = g_ex.apply_action(
        "human",
        {
            "action": "exchange",
            "take_indices": [0, 1],
            "give_cards": ["leather", "camel"],
        },
    )
    assert res_ex["ok"] is True
    assert g_ex.players["human"].camels == 1
    assert g_ex.apply_action("human", {"action": "resign"})["winner"] == "bot"


def test_jaipur_round_end_camel_bonus_tiebreakers_and_seals() -> None:
    game = JaipurGame(difficulty="hard", seed=99, target_seals=2)

    # Round 1: trigger round end by emptying 3rd good token stack
    game.good_tokens["diamond"] = []
    game.good_tokens["gold"] = []
    game.good_tokens["silver"] = [5, 5]
    game.players["human"].hand = ["silver", "silver", "silver", "silver"]
    game.players["human"].camels = 4
    game.players["bot"].camels = 2
    game.players["bot"].good_tokens = [7]
    game.turn = "human"

    # Selling 4 silver empties 3rd stack (silver), earns 2 tokens (10 pts) + 4-card bonus (4..6) + camel bonus (+5)!
    res = game.apply_action("human", {"action": "sell", "good": "silver", "count": 4})
    assert res["round_ended"] is True
    assert res["finished"] is False
    rs = res["round_summary"]
    assert rs["reason"] == "three_stacks_empty"
    assert rs["camel_winner"] == "human"
    assert rs["human"]["camel_bonus"] == CAMEL_BONUS_POINTS
    assert rs["bot"]["camel_bonus"] == 0
    assert rs["human"]["good_points"] == 10
    assert 4 <= rs["human"]["bonus_points"] <= 6
    assert rs["round_winner"] == "human"
    assert game.seals == {"human": 1, "bot": 0}
    assert game.round == 2
    # Authentic Jaipur rule: loser of Round 1 (bot) starts Round 2!
    assert game.turn == "bot"

    # Round 2: tie on total score -> tiebreaker by bonus token count + deck exhaustion!
    game.deck = []  # empty deck -> taking a good leaves market at 4 < 5 -> round ends!
    game.market = ["leather", "cloth", "spice", "camel", "camel"]
    game.players["human"].hand = ["leather"]
    game.players["bot"].hand = ["leather"]
    game.players["human"].camels = 3
    game.players["bot"].camels = 3  # tied camels -> 0 camel bonus for BOTH!
    game.players["human"].good_tokens = [5, 5]  # 10 pts, 0 bonus tokens
    game.players["human"].bonus_tokens = []
    game.players["bot"].good_tokens = [6]       # 6 pts + 4 bonus = 10 pts, 1 bonus token -> bot wins tiebreak!
    game.players["bot"].bonus_tokens = [4]
    game.turn = "bot"

    res2 = game.apply_action("bot", {"action": "take_good", "market_index": 0})
    assert res2["round_ended"] is True
    assert res2["finished"] is False
    rs2 = res2["round_summary"]
    assert rs2["reason"] == "deck_exhausted"
    assert rs2["camel_winner"] is None
    assert rs2["human"]["total"] == 10 and rs2["bot"]["total"] == 10
    assert rs2["round_winner"] == "bot"
    assert game.seals == {"human": 1, "bot": 1}
    assert game.round == 3
    assert game.turn == "human"  # Round 2 loser starts Round 3!

    # Round 3: human wins 2nd Seal -> match finishes!
    game.deck = []
    game.market = ["cloth", "spice", "leather", "camel", "camel"]
    game.players["human"].hand = []
    game.players["human"].good_tokens = [7, 7, 5]
    game.players["bot"].good_tokens = [1]
    res3 = game.apply_action("human", {"action": "take_good", "market_index": 0})
    assert res3["finished"] is True
    assert game.finished is True
    assert game.winner == "human"
    assert game.winner_ids == ["human"]
    assert game.seals["human"] == 2


def test_jaipur_strict_zero_leak_and_full_ai_matches() -> None:
    game = JaipurGame(difficulty="hard", seed=123)
    # Give bot a secret bonus token so we verify it is NOT leaked!
    game.players["bot"].bonus_tokens.append(9)
    game.players["bot"].bonus_tiers.append("5")
    snap_h = game.to_dict("human")
    snap_spec = game.to_dict("spectator")

    assert "hand" not in snap_h["players"]["bot"]
    assert "bonus_tokens" not in snap_h["players"]["bot"]
    assert "exact_score" not in snap_h["players"]["bot"]
    assert "deck" not in snap_h
    assert "bonus_stacks" not in snap_h
    assert "hand" not in snap_spec["players"]["human"]
    assert "hand" not in snap_spec["players"]["bot"]
    assert snap_spec["my_hand"] == []

    # Simulate full best-of-3 matches across all difficulties & seeds (AI vs AI policy)
    for diff, seed in (("easy", 11), ("normal", 22), ("hard", 33)):
        sim = JaipurGame(difficulty=diff, seed=seed)
        steps = 0
        while not sim.finished and steps < 400:
            if sim.is_bot_turn():
                res = sim.bot_step()
                assert res is not None and res["ok"] is True
            else:
                act = sim._choose_ai_action("human", "normal")
                res = sim.apply_action("human", act)
                assert res["ok"] is True
            steps += 1
        assert sim.finished is True
        assert sim.winner in {"human", "bot", "draw"}
        assert max(sim.seals.values()) == 2 or len(sim.round_history) >= 2
        summary = sim.get_result_summary()
        assert summary["finished"] is True
        json.dumps(summary, ensure_ascii=False)


# ======================================================================
# 3. LostCitiesGame (失落的城市)
# ======================================================================


def test_lost_cities_deck_and_exact_scoring_formula() -> None:
    deck = build_lost_cities_deck()
    assert len(deck) == LC_TOTAL_CARDS == 60
    assert len({c.id for c in deck}) == 60
    for color in EXPEDITION_COLORS:
        color_cards = [c for c in deck if c.color == color]
        assert len(color_cards) == 12
        assert sum(1 for c in color_cards if c.is_wager) == 3
        assert sorted(c.value for c in color_cards if not c.is_wager) == list(range(2, 11))

    # Exact scoring edge cases: (sum_values - 20) * (1 + num_wagers) + (20 if len >= 8 else 0)
    assert score_expedition([])["score"] == 0
    assert score_expedition([_lc_card("red", 0, 1)])["score"] == -40
    assert (
        score_expedition(
            [_lc_card("red", 0, 1), _lc_card("red", 0, 2), _lc_card("red", 0, 3)]
        )["score"]
        == -80
    )
    assert (
        score_expedition([_lc_card("blue", 2), _lc_card("blue", 5), _lc_card("blue", 10)])[
            "score"
        ]
        == -3
    )
    assert (
        score_expedition(
            [
                _lc_card("green", 0, 1),
                _lc_card("green", 2),
                _lc_card("green", 4),
                _lc_card("green", 6),
                _lc_card("green", 8),
                _lc_card("green", 10),
            ]
        )["score"]
        == 20
    )
    # 8 cards with 1 wager: (2+3+4+5+6+7+8 - 20) * 2 + 20 = 15 * 2 + 20 = 50 (bonus NOT multiplied!)
    eight_cards = [_lc_card("yellow", 0, 1)] + [_lc_card("yellow", v) for v in range(2, 9)]
    ev8 = score_expedition(eight_cards)
    assert ev8["bonus"] == 20
    assert ev8["score"] == 50


def test_lost_cities_ascending_wager_and_no_redraw_discard_rules() -> None:
    with pytest.raises(ValueError):
        LostCitiesGame(mode="solo")
    with pytest.raises(ValueError):
        LostCitiesGame(total_rounds=0)

    game = LostCitiesGame(difficulty="normal", total_rounds=1, seed=55)
    assert len(game.hands["human"]) == LC_HAND_SIZE == 8
    assert len(game.hands["bot"]) == LC_HAND_SIZE == 8
    assert len(game.deck) == 44

    # Craft hand for strict ascending + wager + no-redraw-discard checks
    game.hands["human"] = [
        _lc_card("red", 0, 1),
        _lc_card("red", 0, 2),
        _lc_card("red", 5),
        _lc_card("red", 3),
        _lc_card("red", 8),
        _lc_card("blue", 4),
        _lc_card("blue", 9),
        _lc_card("green", 6),
    ]
    game.discards["blue"] = [_lc_card("blue", 7)]

    # Cannot draw before playing/discarding
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "draw_deck"})

    # Play wager 1 on empty red -> OK
    r1 = game.apply_action("human", {"action": "play_expedition", "card_id": "red_w1"})
    assert r1["ok"] is True and game.phase == "draw"
    # Cannot play again before drawing
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "play_expedition", "card_id": "red_05"})
    # Draw from deck -> switches to bot
    game.apply_action("human", {"action": "draw_deck"})
    assert game.is_bot_turn()
    bot_res = game.bot_step()
    assert bot_res is not None and bot_res["ok"] is True
    assert game.turn == "human" and game.phase == "play"

    # Play red_05 on top of red_w1 -> OK
    game.apply_action("human", {"action": "play_expedition", "card_id": "red_05"})
    game.apply_action("human", {"action": "draw_deck"})
    game.bot_step()

    # Now red expedition is [red_w1, red_05]:
    # 1. Wager AFTER numbered card MUST be rejected!
    with pytest.raises(ValueError, match="投资卡"):
        game.apply_action("human", {"action": "play_expedition", "card_id": "red_w2"})
    # 2. Lower numbered card (red_03 < red_05) MUST be rejected!
    with pytest.raises(ValueError, match="升序"):
        game.apply_action("human", {"action": "play_expedition", "card_id": "red_03"})

    # 3. Discard red_03 -> MUST NOT allow re-drawing red_03 immediately!
    game.apply_action("human", {"action": "discard", "card_id": "red_03"})
    snap_draw = game.to_dict("human")
    assert snap_draw["forbidden_discard_color"] == "red"
    with pytest.raises(ValueError, match="刚"):
        game.apply_action("human", {"action": "draw_discard", "color": "red"})

    # Drawing from a DIFFERENT non-empty discard pile (blue) IS legal!
    if game.discards["blue"]:
        d_res = game.apply_action("human", {"action": "draw_discard", "color": "blue"})
        assert d_res["ok"] is True
    else:
        game.apply_action("human", {"action": "draw_deck"})
    assert game.turn == "bot"


def test_lost_cities_strict_zero_leak_and_multi_round_completion() -> None:
    # Zero-leak check
    game = LostCitiesGame(difficulty="hard", total_rounds=3, seed=77)
    snap_h = game.to_dict("human")
    snap_spec = game.to_dict("spectator")
    raw_h = json.dumps(snap_h, ensure_ascii=False)
    raw_spec = json.dumps(snap_spec, ensure_ascii=False)

    assert "hand" not in snap_h["players"]["bot"]
    assert "hand" not in snap_spec["players"]["human"]
    assert "hand" not in snap_spec["players"]["bot"]
    for c in game.hands["bot"]:
        assert c.id not in raw_h, f"Leaked bot card {c.id} to human!"
        assert c.id not in raw_spec, f"Leaked bot card {c.id} to spectator!"
    for c in game.deck:
        assert c.id not in raw_h, f"Leaked deck card {c.id}!"
        assert c.id not in raw_spec, f"Leaked deck card {c.id}!"
    for c in game.hands["human"]:
        assert c.id not in raw_spec, f"Leaked human card {c.id} to spectator!"

    # Full 1-round quick match & classic 3-round matches across all difficulties
    for total_rounds, diff, seed in ((1, "easy", 10), (3, "normal", 20), (3, "hard", 30)):
        sim = LostCitiesGame(difficulty=diff, total_rounds=total_rounds, seed=seed)
        steps = 0
        while not sim.finished and steps < 500:
            if sim.is_bot_turn():
                res = sim.bot_step()
                assert res is not None and res["ok"] is True
            else:
                # Human uses AI helper policy for clean end-to-end simulation
                play_act = sim._choose_play_or_discard("human", "normal")
                sim.apply_action("human", play_act)
                draw_act = sim._choose_draw("human", "normal")
                sim.apply_action("human", draw_act)
            steps += 1

        assert sim.finished is True
        assert sim.winner in {"human", "bot", "draw"}
        assert len(sim.round_history) == total_rounds
        # Match score equals exact sum of per-round scores!
        assert sim.match_scores["human"] == sum(
            r["human"]["round_score"] for r in sim.round_history
        )
        assert sim.match_scores["bot"] == sum(
            r["bot"]["round_score"] for r in sim.round_history
        )
        summary = sim.get_result_summary()
        assert summary["finished"] is True
        assert summary["rounds_played"] == total_rounds
        json.dumps(summary, ensure_ascii=False)

    # Conservation of all 60 cards during mid-game + resign + draw/play aliases
    mid = LostCitiesGame(difficulty="normal", total_rounds=1, seed=88)
    for _ in range(10):
        p_act = mid._choose_play_or_discard("human", "hard")
        mid.apply_action("human", p_act)
        d_act = mid._choose_draw("human", "hard")
        mid.apply_action("human", d_act)
        if mid.finished:
            break
        mid.bot_step()
        if mid.finished:
            break
    total_present = (
        len(mid.deck)
        + len(mid.hands["human"])
        + len(mid.hands["bot"])
        + sum(len(v) for v in mid.expeditions["human"].values())
        + sum(len(v) for v in mid.expeditions["bot"].values())
        + sum(len(v) for v in mid.discards.values())
    )
    assert total_present == LC_TOTAL_CARDS == 60
    if not mid.finished:
        resign_r = mid.apply_action("human", {"action": "resign"})
        assert resign_r["finished"] is True and mid.winner == "bot"
