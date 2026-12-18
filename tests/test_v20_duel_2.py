"""Comprehensive pytest test suite for v0.20.0 Duel Group 2 engines:

- ``HanamikojiGame`` (花见小路)
- ``YahtzeeGame`` (快艇骰子)
- ``StarlightDuelGame`` (星穹双城对决)
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from astrbot_plugin_game_companion.games_v20.base import (
    V20DuelProtocol,
    load_v20_game_class,
)
from astrbot_plugin_game_companion.games_v20.hanamikoji import (
    MUSE_SPECS,
    TOTAL_DECK_SIZE,
    GiftCard,
    HanamikojiGame,
)
from astrbot_plugin_game_companion.games_v20.starlight_duel import (
    AGE_1_CARDS,
    AGE_2_CARDS,
    AGE_3_CARDS,
    PROGRESS_TOKEN_MAP,
    SCIENCE_SYMBOLS,
    DuelCard,
    PlayerWonder,
    StarlightDuelGame,
    WonderSpec,
)
from astrbot_plugin_game_companion.games_v20.yahtzee import (
    ALL_CATEGORIES,
    UPPER_BONUS_POINTS,
    YAHTZEE_BONUS_POINTS,
    YahtzeeGame,
    score_category_raw,
)

# ======================================================================
# 0. Shared V20 Duel Contract & Registry Compliance
# ======================================================================


@pytest.mark.parametrize(
    ("game_type", "cls"),
    [
        ("hanamikoji", HanamikojiGame),
        ("yahtzee", YahtzeeGame),
        ("starlight_duel", StarlightDuelGame),
    ],
)
def test_v20_duel_contract_and_registry(game_type: str, cls: type[Any]) -> None:
    loaded = load_v20_game_class(game_type)
    assert loaded is cls

    assert cls.GAME_TYPE == game_type
    assert cls.GAME_KIND == "duel"
    assert cls.MIN_PLAYERS == 1
    assert cls.MAX_PLAYERS == 2
    assert cls.DEFAULT_PLAYERS == 2
    assert cls.SUPPORTS_SOLO is False
    assert cls.SUPPORTS_COOP is False

    # Reject unsupported modes and difficulties
    with pytest.raises(ValueError):
        cls(mode="solo")
    with pytest.raises(ValueError):
        cls(mode="coop")
    with pytest.raises(ValueError):
        cls(difficulty="impossible")

    game = cls(difficulty="normal", mode="duel", seed=2026, unused_extra_kw="ok")
    assert isinstance(game, V20DuelProtocol)
    assert game.difficulty == "normal"
    assert game.mode == "duel"
    assert isinstance(game.phase, str) and game.phase
    assert game.finished is False
    assert game.winner is None
    assert game.winner_ids == []
    assert game.turn in {"human", "bot"}
    assert game.move_count == 0
    assert isinstance(game.status_text, str) and game.status_text
    assert isinstance(game.events, list) and len(game.events) >= 1

    # JSON-serializable snapshots across all viewer perspectives
    for viewer in ("human", "bot", "spectator"):
        snap = game.to_dict(viewer)
        assert snap["game_type"] == game_type
        assert snap["game_kind"] == "duel"
        assert snap["finished"] is False
        json.dumps(snap, ensure_ascii=False)

    summary = game.get_result_summary()
    assert summary["game_type"] == game_type
    assert summary["finished"] is False
    json.dumps(summary, ensure_ascii=False)

    # Resign works cleanly for both actors
    res = game.apply_action("human", {"action": "resign"})
    assert res["ok"] is True
    assert game.finished is True
    assert game.winner == "bot"
    assert game.winner_ids == ["bot"]
    assert game.bot_step() is None

    # No actions allowed after finish
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "resign"})


# ======================================================================
# 1. HanamikojiGame (花见小路)
# ======================================================================


def test_hanamikoji_deck_setup_and_all_four_actions() -> None:
    assert len(MUSE_SPECS) == 7
    assert [m.charm for m in MUSE_SPECS] == [2, 2, 2, 3, 3, 4, 5]
    assert [m.card_count for m in MUSE_SPECS] == [2, 2, 2, 3, 3, 4, 5]
    assert TOTAL_DECK_SIZE == 21

    game = HanamikojiGame(difficulty="hard", seed=42)
    assert game.round_number == 1
    assert game.turn == "human"
    assert game.is_bot_turn() is False
    # 1 removed + 7 human (6 dealt + 1 auto-draw) + 6 bot + 7 deck = 21
    assert len(game._players["human"].hand) == 7
    assert len(game._players["bot"].hand) == 6
    assert len(game._deck) == 7
    assert game._removed_card is not None

    # Reject wrong actor turn
    with pytest.raises(ValueError):
        game.apply_action("bot", {"action": "secret", "card_id": game._players["bot"].hand[0].card_id})

    # Action 1: secret (1 card)
    sec_card = game._players["human"].hand[0]
    res1 = game.apply_action("human", {"action": "secret", "card_id": sec_card.card_id})
    assert res1["ok"] is True
    assert game._players["human"].secret == sec_card
    assert game._players["human"].tokens_used["secret"] is True
    assert game.turn == "bot"
    assert game.is_bot_turn() is True
    assert len(game._players["bot"].hand) == 7  # bot auto-drew 1

    # Advance bot until it's human's turn again (handles pending choice if bot plays gift/comp)
    def _let_bot_act_until_human(g: HanamikojiGame) -> None:
        guard = 0
        while not g.finished and g.is_bot_turn():
            out = g.bot_step()
            assert out is not None and out["ok"] is True
            guard += 1
            assert guard < 10

    def _resolve_human_pending_if_any(g: HanamikojiGame) -> None:
        if g._pending_choice is not None and g.turn == "human":
            if g._pending_choice["kind"] == "gift":
                cid = g._pending_choice["cards"][0].card_id
                g.apply_action("human", {"action": "choose_gift", "card_id": cid})
            else:
                g.apply_action("human", {"action": "choose_competition", "choice": "pair_a"})

    _let_bot_act_until_human(game)
    _resolve_human_pending_if_any(game)
    assert game.turn == "human" and game.phase == "choose_action"

    # Reject reusing secret token & reject duplicate card_ids in discard
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "secret", "card_id": game._players["human"].hand[0].card_id})
    dup_id = game._players["human"].hand[0].card_id
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "discard", "card_ids": [dup_id, dup_id]})

    # Action 2: discard (2 cards)
    d_ids = [c.card_id for c in game._players["human"].hand[:2]]
    res2 = game.apply_action("human", {"action": "discard", "card_ids": d_ids})
    assert res2["ok"] is True
    assert len(game._players["human"].discarded) == 2

    _let_bot_act_until_human(game)
    _resolve_human_pending_if_any(game)

    # Action 3: gift (3 cards -> bot picks 1, human gets 2)
    g_cards = list(game._players["human"].hand[:3])
    res3 = game.apply_action("human", {"action": "gift", "card_ids": [c.card_id for c in g_cards]})
    assert res3["ok"] is True
    assert game.phase == "choose_gift"
    assert game.turn == "bot"
    assert game.is_bot_turn() is True

    # Bot resolves choose_gift, then plays its own token
    choose_res = game.bot_step()
    assert choose_res is not None and choose_res["action"] == "choose_gift"
    chosen_id = choose_res["chosen"]["card_id"]
    assert chosen_id in {c.card_id for c in g_cards}
    assert len(choose_res["kept"]) == 2

    _let_bot_act_until_human(game)
    _resolve_human_pending_if_any(game)

    # Action 4: competition (remaining 4 cards split 2+2 -> bot picks 1 pair, human gets other)
    rem_hand = list(game._players["human"].hand)
    assert len(rem_hand) == 4
    res4 = game.apply_action(
        "human",
        {
            "action": "competition",
            "pair_a": [rem_hand[0].card_id, rem_hand[1].card_id],
            "pair_b": [rem_hand[2].card_id, rem_hand[3].card_id],
        },
    )
    assert res4["ok"] is True
    assert game.phase == "choose_competition"
    assert game.turn == "bot"

    comp_res = game.bot_step()
    assert comp_res is not None and comp_res["action"] == "choose_competition"
    assert comp_res["choice"] in {"pair_a", "pair_b"}

    # Finish remaining turn of round 1 -> either game finished or entered round 2!
    _let_bot_act_until_human(game)
    _resolve_human_pending_if_any(game)
    assert game.finished or game.round_number == 2
    assert len(game.round_history) >= 1


def test_hanamikoji_strict_zero_leak() -> None:
    game = HanamikojiGame(difficulty="normal", seed=123)
    # Human plays secret, Bot plays secret/discard
    h_secret = game._players["human"].hand[0]
    game.apply_action("human", {"action": "secret", "card_id": h_secret.card_id})

    # Force bot to play secret and human to play discard so ALL hidden zones are populated!
    b_secret = game._players["bot"].hand[0]
    game.apply_action("bot", {"action": "secret", "card_id": b_secret.card_id})
    h_disc = [game._players["human"].hand[0].card_id, game._players["human"].hand[1].card_id]
    game.apply_action("human", {"action": "discard", "card_ids": h_disc})
    b_disc = [game._players["bot"].hand[0].card_id, game._players["bot"].hand[1].card_id]
    game.apply_action("bot", {"action": "discard", "card_ids": b_disc})

    assert not game.finished
    removed_id = game._removed_card.card_id  # type: ignore[union-attr]
    bot_hidden_ids = (
        {c.card_id for c in game._players["bot"].hand}
        | {b_secret.card_id}
        | set(b_disc)
        | {removed_id}
    )
    human_hidden_ids = (
        {c.card_id for c in game._players["human"].hand}
        | {h_secret.card_id}
        | set(h_disc)
        | {removed_id}
    )

    human_snap = game.to_dict("human")
    human_json = json.dumps(human_snap, ensure_ascii=False)
    for hidden_id in bot_hidden_ids:
        assert hidden_id not in human_json, f"Bot/removed hidden card leaked to human: {hidden_id}"
    assert human_snap["players"]["bot"]["hand"] is None
    assert human_snap["players"]["bot"]["secret"] is None
    assert human_snap["players"]["bot"]["discarded"] is None
    assert human_snap["removed_card"] is None
    # Human CAN see own hand, secret, and discarded
    assert human_snap["players"]["human"]["secret"]["card_id"] == h_secret.card_id
    assert len(human_snap["players"]["human"]["discarded"]) == 2

    bot_snap = game.to_dict("bot")
    bot_json = json.dumps(bot_snap, ensure_ascii=False)
    for hidden_id in human_hidden_ids:
        assert hidden_id not in bot_json, f"Human/removed hidden card leaked to bot: {hidden_id}"

    spec_snap = game.to_dict("spectator")
    spec_json = json.dumps(spec_snap, ensure_ascii=False)
    for hidden_id in bot_hidden_ids | human_hidden_ids:
        assert hidden_id not in spec_json, f"Hidden card leaked to spectator: {hidden_id}"
    assert spec_snap["my_hand"] is None


def test_hanamikoji_tie_favor_preservation_and_11pt_beats_4muses() -> None:
    # 1. Test tie preservation across rounds!
    game = HanamikojiGame(seed=7)
    # Simulate end of Round 1 where human has 3 muses (0, 1, 3 -> 2+2+3=7 pts),
    # bot has 3 muses (2, 4, 5 -> 2+3+4=9 pts), muse 6 (5 pts) is tied 0-0 -> neutral.
    game.favor = ["human", "human", "bot", "human", "bot", "bot", None]
    game.round_number = 2
    for st in game._players.values():
        st.reset_for_round()
        st.tokens_used = {t: True for t in st.tokens_used}

    # Round 2 gifts:
    # Muse 0 (prev human): tie 1-1 -> MUST stay human!
    game._players["human"].gifts[0] = [GiftCard("m0_0", 0)]
    game._players["bot"].gifts[0] = [GiftCard("m0_1", 0)]
    # Muse 1 (prev human): tie 0-0 -> MUST stay human!
    # Muse 2 (prev bot): tie 1-1 -> MUST stay bot!
    game._players["human"].gifts[2] = [GiftCard("m2_0", 2)]
    game._players["bot"].gifts[2] = [GiftCard("m2_1", 2)]
    # Muse 3 (prev human): bot beats 2-1 -> flips to bot!
    game._players["human"].gifts[3] = [GiftCard("m3_0", 3)]
    game._players["bot"].gifts[3] = [GiftCard("m3_1", 3), GiftCard("m3_2", 3)]
    # Muse 4 (prev bot): tie 0-0 -> stays bot!
    # Muse 5 (prev bot): human beats 2-1 -> flips to human!
    game._players["human"].gifts[5] = [GiftCard("m5_0", 5), GiftCard("m5_1", 5)]
    game._players["bot"].gifts[5] = [GiftCard("m5_2", 5)]
    # Muse 6 (prev None): human secret reveals 1-0 -> flips to human!
    game._players["human"].secret = GiftCard("m6_0", 6)

    # Check resulting favor after _resolve_round_end:
    # human: muse 0(2), 1(2), 5(4), 6(5) -> 4 muses, 13 charm!
    # Wait: let's test the EXACT official tie-break first:
    # human gets 3 muses: 4(3) + 5(4) + 6(5) = 12 charm (>=11!)
    # bot gets 4 muses: 0(2) + 1(2) + 2(2) + 3(3) = 9 charm (>=4 muses!)
    game2 = HanamikojiGame(seed=8)
    game2.favor = ["bot", "bot", "bot", "bot", "human", "human", None]
    for st in game2._players.values():
        st.reset_for_round()
        st.tokens_used = {t: True for t in st.tokens_used}
    # All muses 0..5 tie 0-0 -> preserve previous favor (bot keeps 0,1,2,3; human keeps 4,5!)
    # Muse 6 goes to human via secret -> human has 3 muses (3+4+5=12 pts), bot has 4 muses (2+2+2+3=9 pts)!
    game2._players["human"].secret = GiftCard("m6_0", 6)
    game2._resolve_round_end()
    assert game2.favor == ["bot", "bot", "bot", "bot", "human", "human", "human"]
    assert game2.finished is True
    assert game2.winner == "human"  # >= 11 charm beats >= 4 muses per official rules!
    assert "12" in game2.win_reason

    # Verify tie preservation on game (muse 0 stayed human on 1-1 tie, muse 2 stayed bot on 1-1 tie)
    game._resolve_round_end()
    assert game.favor[0] == "human"
    assert game.favor[1] == "human"
    assert game.favor[2] == "bot"
    assert game.favor[3] == "bot"
    assert game.favor[4] == "bot"
    assert game.favor[5] == "human"
    assert game.favor[6] == "human"
    assert game.finished is True and game.winner == "human"

    # Round 3 draw & tiebreak checks (neither reaches >=4 muses or >=11 charm)
    g3 = HanamikojiGame(seed=9)
    g3.round_number = 3
    g3.favor = ["human", "human", "human", "bot", "bot", "bot", None]
    # human: 2+2+2=6, bot: 3+3+4=10 -> neither >=4 muses or >=11 pts -> bot wins on higher charm!
    for st in g3._players.values():
        st.reset_for_round()
        st.tokens_used = {t: True for t in st.tokens_used}
    g3._resolve_round_end()
    assert g3.finished is True and g3.winner == "bot"

    # Exact Round 3 draw: human 2+2+4=8 (3 muses), bot 2+3+3=8 (3 muses), muse 6 neutral
    g4 = HanamikojiGame(seed=10)
    g4.round_number = 3
    g4.favor = ["human", "human", "bot", "bot", "bot", "human", None]
    for st in g4._players.values():
        st.reset_for_round()
        st.tokens_used = {t: True for t in st.tokens_used}
    g4._resolve_round_end()
    assert g4.finished is True and g4.winner == "draw" and g4.winner_ids == []

    # Reject overlapping pair_a/pair_b in competition
    g5 = HanamikojiGame(seed=12)
    h = g5._players["human"].hand
    with pytest.raises(ValueError):
        g5.apply_action(
            "human",
            {
                "action": "competition",
                "pair_a": [h[0].card_id, h[1].card_id],
                "pair_b": [h[1].card_id, h[2].card_id],
            },
        )


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_hanamikoji_full_automated_playthroughs(difficulty: str) -> None:
    for seed in (11, 22, 33):
        game = HanamikojiGame(
            difficulty=difficulty,
            seed=seed,
            first_actor="human" if seed % 2 == 1 else "bot",
        )
        steps = 0
        while not game.finished:
            steps += 1
            assert steps < 200, "Hanamikoji loop guard triggered!"
            if game.is_bot_turn():
                res = game.bot_step()
                assert res is not None and res["ok"] is True
            else:
                # Play a valid human move
                if game._pending_choice is not None:
                    if game._pending_choice["kind"] == "gift":
                        cid = game._pending_choice["cards"][0].card_id
                        game.apply_action("human", {"action": "choose_gift", "card_id": cid})
                    else:
                        game.apply_action("human", {"action": "choose_competition", "choice": "pair_a"})
                else:
                    st = game._players["human"]
                    avail = st.available_tokens()
                    tok = avail[0]
                    hand = st.hand
                    if tok == "secret":
                        game.apply_action("human", {"action": "secret", "card_id": hand[0].card_id})
                    elif tok == "discard":
                        game.apply_action("human", {"action": "discard", "card_ids": [hand[0].card_id, hand[1].card_id]})
                    elif tok == "gift":
                        game.apply_action("human", {"action": "gift", "card_ids": [c.card_id for c in hand[:3]]})
                    else:
                        game.apply_action(
                            "human",
                            {
                                "action": "competition",
                                "pair_a": [hand[0].card_id, hand[1].card_id],
                                "pair_b": [hand[2].card_id, hand[3].card_id],
                            },
                        )

        assert game.finished is True
        assert game.winner in {"human", "bot", "draw"}
        assert 1 <= game.round_number <= 3
        json.dumps(game.to_dict("human"), ensure_ascii=False)
        json.dumps(game.get_result_summary(), ensure_ascii=False)


# ======================================================================
# 2. YahtzeeGame (快艇骰子)
# ======================================================================


def test_yahtzee_all_13_categories_exact_scoring() -> None:
    assert len(ALL_CATEGORIES) == 13
    assert score_category_raw([1, 1, 3, 4, 1], "ones") == 3
    assert score_category_raw([2, 2, 2, 5, 6], "twos") == 6
    assert score_category_raw([3, 3, 3, 3, 1], "threes") == 12
    assert score_category_raw([4, 4, 1, 2, 3], "fours") == 8
    assert score_category_raw([5, 5, 5, 5, 5], "fives") == 25
    assert score_category_raw([6, 6, 6, 1, 2], "sixes") == 18

    assert score_category_raw([3, 3, 3, 5, 6], "three_of_a_kind") == 20
    assert score_category_raw([1, 2, 3, 4, 5], "three_of_a_kind") == 0
    assert score_category_raw([6, 6, 6, 6, 2], "four_of_a_kind") == 26
    assert score_category_raw([6, 6, 6, 2, 2], "four_of_a_kind") == 0

    assert score_category_raw([2, 2, 5, 5, 5], "full_house") == 25
    assert score_category_raw([5, 5, 5, 5, 5], "full_house") == 0  # Non-joker 5oak != Full House
    assert score_category_raw([5, 5, 5, 5, 5], "full_house", joker_lower=True) == 25

    assert score_category_raw([1, 2, 3, 4, 4], "small_straight") == 30
    assert score_category_raw([2, 3, 4, 5, 1], "small_straight") == 30
    assert score_category_raw([3, 4, 5, 6, 6], "small_straight") == 30
    assert score_category_raw([1, 2, 3, 5, 6], "small_straight") == 0

    assert score_category_raw([1, 2, 3, 4, 5], "large_straight") == 40
    assert score_category_raw([2, 3, 4, 5, 6], "large_straight") == 40
    assert score_category_raw([1, 2, 3, 4, 6], "large_straight") == 0

    assert score_category_raw([4, 4, 4, 4, 4], "yahtzee") == 50
    assert score_category_raw([4, 4, 4, 4, 5], "yahtzee") == 0
    assert score_category_raw([1, 3, 4, 5, 6], "chance") == 19


def test_yahtzee_rolls_holds_previews_upper_bonus_and_joker_bonus() -> None:
    game = YahtzeeGame(difficulty="hard", seed=99)
    snap0 = game.to_dict("human")
    assert snap0["rolls_used"] == 0
    assert snap0["rolls_left"] == 3
    assert snap0["preview_scores"] == {}

    # Cannot score or hold before first roll
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "score", "category": "chance"})
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "toggle_hold", "index": 0})

    # Roll 1
    r1 = game.apply_action("human", {"action": "roll"})
    assert r1["ok"] is True
    assert len(game.dice) == 5
    assert game.rolls_used == 1
    assert set(r1["preview_scores"].keys()) == set(ALL_CATEGORIES)

    # Toggle hold & Roll 2 preserves held dice
    kept_val = game.dice[0]
    game.apply_action("human", {"action": "toggle_hold", "index": 0})
    assert game.held == [True, False, False, False, False]
    game.apply_action("human", {"action": "roll"})
    assert game.rolls_used == 2
    assert game.dice[0] == kept_val

    # Roll 3 with hold_indices
    kept2 = game.dice[2]
    game.apply_action("human", {"action": "roll", "hold_indices": [2]})
    assert game.rolls_used == 3
    assert game.dice[2] == kept2
    assert game.phase == "must_score"

    # 4th roll rejected!
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "roll"})

    # Test Official Yahtzee Bonus (+100) + Joker Rules!
    # First score Yahtzee for 50
    game.dice = [4, 4, 4, 4, 4]
    res_y1 = game.apply_action("human", {"action": "score", "category": "yahtzee"})
    assert res_y1["points"] == 50
    assert res_y1["yahtzee_bonus_awarded"] == 0
    assert game.scorecards["human"].scores["yahtzee"] == 50

    # Let bot take its turn
    while game.is_bot_turn():
        game.bot_step()

    # Roll 2nd Yahtzee [4,4,4,4,4] while `fours` is UNUSED -> MUST use `fours` + get +100 bonus!
    game.apply_action("human", {"action": "roll"})
    game.dice = [4, 4, 4, 4, 4]
    snap_j1 = game.to_dict("human")
    assert snap_j1["joker_active"] is True
    assert snap_j1["joker_forced_category"] == "fours"
    assert snap_j1["legal_categories"] == ["fours"]
    assert snap_j1["yahtzee_bonus_pending"] == YAHTZEE_BONUS_POINTS
    assert snap_j1["preview_scores"]["fours"] == 20

    # Official rule: trying to score full_house while `fours` is open MUST be rejected!
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "score", "category": "full_house"})

    res_y2 = game.apply_action("human", {"action": "score", "category": "fours"})
    assert res_y2["points"] == 20
    assert res_y2["yahtzee_bonus_awarded"] == YAHTZEE_BONUS_POINTS
    assert game.scorecards["human"].yahtzee_bonus == 100

    while game.is_bot_turn():
        game.bot_step()

    # Roll 3rd Yahtzee [4,4,4,4,4] NOW that `fours` IS filled -> Joker unlocks Lower Section
    # and enforces Lower-before-Upper priority while any Lower box remains open!
    game.apply_action("human", {"action": "roll"})
    game.dice = [4, 4, 4, 4, 4]
    snap_j2 = game.to_dict("human")
    assert snap_j2["joker_active"] is True
    assert snap_j2["joker_forced_category"] is None
    assert "large_straight" in snap_j2["legal_categories"]
    assert "ones" not in snap_j2["legal_categories"]
    assert snap_j2["preview_scores"]["full_house"] == 25
    assert snap_j2["preview_scores"]["small_straight"] == 30
    assert snap_j2["preview_scores"]["large_straight"] == 40
    assert snap_j2["yahtzee_bonus_pending"] == YAHTZEE_BONUS_POINTS

    # Official rule: unrelated Upper box MUST be rejected while Lower boxes remain open!
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "score", "category": "ones"})

    res_y3 = game.apply_action("human", {"action": "score", "category": "large_straight"})
    assert res_y3["points"] == 40
    assert res_y3["yahtzee_bonus_awarded"] == YAHTZEE_BONUS_POINTS
    assert game.scorecards["human"].yahtzee_bonus == 200

    # Official rule: once matching Upper AND ALL Lower boxes are filled, another Upper box is allowed (for 0 + bonus)!
    g_upper_fb = YahtzeeGame(seed=8)
    for cat in (
        "fours",
        "three_of_a_kind",
        "four_of_a_kind",
        "full_house",
        "small_straight",
        "large_straight",
        "chance",
    ):
        g_upper_fb.scorecards["human"].scores[cat] = 10
    g_upper_fb.scorecards["human"].scores["yahtzee"] = 50
    g_upper_fb.apply_action("human", {"action": "roll"})
    g_upper_fb.dice = [4, 4, 4, 4, 4]
    snap_fb = g_upper_fb.to_dict("human")
    assert snap_fb["joker_active"] is True
    assert "ones" in snap_fb["legal_categories"]
    res_fb = g_upper_fb.apply_action("human", {"action": "score", "category": "ones"})
    assert res_fb["points"] == 0
    assert res_fb["yahtzee_bonus_awarded"] == YAHTZEE_BONUS_POINTS

    # Test Upper Bonus threshold: 62 -> 0, 63 -> +35!
    card = game.scorecards["human"]
    card.scores["ones"] = 3
    card.scores["twos"] = 6
    card.scores["threes"] = 9
    card.scores["fours"] = 12
    card.scores["fives"] = 15
    card.scores["sixes"] = 17  # sum = 62
    assert card.upper_subtotal == 62
    assert card.upper_bonus == 0
    card.scores["sixes"] = 18  # sum = 63
    assert card.upper_subtotal == 63
    assert card.upper_bonus == UPPER_BONUS_POINTS

    # Test Scratched Yahtzee (0) -> subsequent Yahtzee gets NO +100 bonus, but Joker still works
    g2 = YahtzeeGame(seed=5)
    g2.scorecards["human"].scores["yahtzee"] = 0
    g2.scorecards["human"].scores["threes"] = 9
    g2.apply_action("human", {"action": "roll"})
    g2.dice = [3, 3, 3, 3, 3]
    snap_zero_y = g2.to_dict("human")
    assert snap_zero_y["joker_active"] is True
    assert snap_zero_y["yahtzee_bonus_pending"] == 0
    assert snap_zero_y["preview_scores"]["full_house"] == 25
    r_zero_y = g2.apply_action("human", {"action": "score", "category": "full_house"})
    assert r_zero_y["points"] == 25
    assert r_zero_y["yahtzee_bonus_awarded"] == 0

    # Strict int rejection for toggle_hold (bool True is NOT a valid index) & reusing category
    g3 = YahtzeeGame(seed=6)
    g3.apply_action("human", {"action": "roll"})
    with pytest.raises(ValueError):
        g3.apply_action("human", {"action": "toggle_hold", "index": True})
    g3.apply_action("human", {"action": "score", "category": "chance"})
    while g3.is_bot_turn():
        g3.bot_step()
    g3.apply_action("human", {"action": "roll"})
    with pytest.raises(ValueError):
        g3.apply_action("human", {"action": "score", "category": "chance"})

    # Bot handles forced-upper Joker Yahtzee cleanly!
    g4 = YahtzeeGame(difficulty="hard", seed=7, first_actor="bot")
    g4.scorecards["bot"].scores["yahtzee"] = 50
    g4.apply_action("bot", {"action": "roll"})
    g4.dice = [6, 6, 6, 6, 6]
    res_b = g4.bot_step()
    assert res_b is not None and res_b["action"] == "score"
    assert res_b["category"] == "sixes"
    assert res_b["points"] == 30
    assert res_b["yahtzee_bonus_awarded"] == YAHTZEE_BONUS_POINTS


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_yahtzee_full_13_round_playthroughs(difficulty: str) -> None:
    for seed in (10, 20):
        game = YahtzeeGame(difficulty=difficulty, seed=seed)
        steps = 0
        while not game.finished:
            steps += 1
            assert steps < 300, "Yahtzee loop guard triggered!"
            if game.is_bot_turn():
                res = game.bot_step()
                assert res is not None and res["ok"] is True
            else:
                game.apply_action("human", {"action": "roll"})
                snap = game.to_dict("human")
                legal = snap["legal_categories"]
                preview = snap["preview_scores"]
                best_cat = max(legal, key=lambda c: preview[c])
                game.apply_action("human", {"action": "score", "category": best_cat})

        assert game.finished is True
        assert game.round_number == 13
        assert game.scorecards["human"].filled_count == 13
        assert game.scorecards["bot"].filled_count == 13
        assert game.winner in {"human", "bot", "draw"}
        summary = game.get_result_summary()
        assert summary["scores"]["human"] == game.scorecards["human"].total_score
        assert summary["scores"]["bot"] == game.scorecards["bot"].total_score
        json.dumps(game.to_dict("human"), ensure_ascii=False)


# ======================================================================
# 3. StarlightDuelGame (星穹双城对决)
# ======================================================================


def test_starlight_duel_decks_pyramids_blocking_and_zero_leak() -> None:
    assert len(AGE_1_CARDS) == 20
    assert len(AGE_2_CARDS) == 20
    assert len(AGE_3_CARDS) == 20
    all_ids = [c.card_id for c in AGE_1_CARDS + AGE_2_CARDS + AGE_3_CARDS]
    assert len(set(all_ids)) == 60

    # Verify exact 2 copies of each of the 6 science symbols across 3 Ages!
    sci_counts: dict[str, int] = {}
    for c in AGE_1_CARDS + AGE_2_CARDS + AGE_3_CARDS:
        if c.science:
            sci_counts[c.science] = sci_counts.get(c.science, 0) + 1
    assert set(sci_counts.keys()) == set(SCIENCE_SYMBOLS)
    assert all(cnt == 2 for cnt in sci_counts.values())

    game = StarlightDuelGame(difficulty="normal", seed=101)
    assert game.age == 1
    assert len(game.pyramid) == 20
    assert len(game.available_progress_tokens) == 5
    assert len(game.cities["human"].wonders) == 3
    assert len(game.cities["bot"].wonders) == 3

    # Initially row 4 (6 cards) is available; rows 1 & 3 (3+5=8 cards) are face-down!
    avail_ids = {s.slot_id for s in game._available_slots()}
    assert avail_ids == {f"a1_r4_c{c}" for c in range(6)}

    face_down_slots = [s for s in game.pyramid if not s.face_up]
    assert len(face_down_slots) == 8

    # STRICT ZERO-LEAK: face-down card IDs and names NEVER appear in to_dict() for any viewer!
    for viewer in ("human", "bot", "spectator"):
        snap = game.to_dict(viewer)
        snap_json = json.dumps(snap, ensure_ascii=False)
        for fd_slot in face_down_slots:
            assert fd_slot.card.card_id not in snap_json
            assert fd_slot.card.name not in snap_json
        # Future Ages' card IDs never appear either!
        for future_card in AGE_2_CARDS[:5] + AGE_3_CARDS[:5]:
            assert future_card.card_id not in snap_json

    # Trying to draft a blocked card MUST fail!
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "discard", "slot_id": "a1_r3_c0"})

    # Removing ONLY ONE blocker (a1_r4_c0) leaves a1_r3_c0 STILL blocked & face-down!
    game.apply_action("human", {"action": "discard", "slot_id": "a1_r4_c0"})
    slot_r3_c0 = game._slot_map["a1_r3_c0"]
    assert slot_r3_c0.face_up is False
    assert not game._is_slot_available(slot_r3_c0)

    # Removing SECOND blocker (a1_r4_c1) immediately flips a1_r3_c0 face-up & available!
    game.apply_action("bot", {"action": "discard", "slot_id": "a1_r4_c1"})
    assert slot_r3_c0.face_up is True
    assert game._is_slot_available(slot_r3_c0)

    # Verify Age II & Age III layouts have 20 slots and every non-bottom slot has >=1 blocker
    for age_num in (2, 3):
        game._setup_age_pyramid(age_num)
        assert len(game.pyramid) == 20
        avail = game._available_slots()
        assert len(avail) == 2  # Both Age II and Age III open with 2 bottom cards
        fd = [s for s in game.pyramid if not s.face_up]
        assert len(fd) > 0


def test_starlight_duel_trade_cost_economy_architecture_and_wonder_extra_turn() -> None:
    game = StarlightDuelGame(seed=55)
    # Give bot 2 star_iron production -> human pays 2 + 2 = 4 per missing star_iron!
    game.cities["bot"].production["star_iron"] = 2
    cost, trade = game.compute_build_cost("human", 1, (("star_iron", 2),))
    assert trade == 8
    assert cost == 9

    # Yellow trade discount locks missing star_iron to 1 coin each!
    game.cities["human"].trade_discounts.add("star_iron")
    cost_disc, trade_disc = game.compute_build_cost("human", 1, (("star_iron", 2),))
    assert trade_disc == 2
    assert cost_disc == 3

    # Architecture token waives 1 unit of most expensive missing resource on Wonders!
    game.cities["bot"].production["aether"] = 1  # unit price 3
    game.cities["human"].progress_tokens.append(PROGRESS_TOKEN_MAP["architecture"])
    w_cost, _ = game.compute_build_cost(
        "human", 0, (("star_iron", 1), ("aether", 1)), is_wonder=True
    )
    assert w_cost == 1  # waived aether (3), paid only discounted star_iron (1)!

    # Economy token transfers opponent's trade coins to owner!
    game.cities["bot"].progress_tokens.append(PROGRESS_TOKEN_MAP["economy"])
    game.cities["human"].coins = 20
    bot_coins_before = game.cities["bot"].coins
    # Put an extra-turn wonder on human
    extra_wonder = WonderSpec(
        "test_extra",
        "测试额外回合奇观",
        (("star_iron", 1), ("aether", 1)),
        vp=4,
        coins_gain=2,
        extra_turn=True,
    )
    game.cities["human"].wonders[0] = PlayerWonder(spec=extra_wonder)
    res_w = game.apply_action(
        "human",
        {"action": "build_wonder", "slot_id": "a1_r4_c0", "wonder_id": "test_extra"},
    )
    assert res_w["ok"] is True
    assert res_w["extra_turn"] is True
    assert game.cities["bot"].coins == bot_coins_before + 1  # received trade coin via economy!
    assert game.cities["human"].coins == 20 - 1 + 2
    assert game.turn == "human"  # Extra turn kept turn on human!

    # Discard yields 2 + yellow_count coins
    game.cities["human"].cards.append(DuelCard("y_test", 1, "商栈", "yellow"))
    game.cities["human"].cards.append(DuelCard("y_test2", 1, "钱庄", "yellow"))
    coins_before_disc = game.cities["human"].coins
    res_d = game.apply_action("human", {"action": "discard", "slot_id": "a1_r4_c1"})
    assert res_d["coins_gained"] == 4  # 2 + 2 yellow cards
    assert game.cities["human"].coins == coins_before_disc + 4
    assert game.turn == "bot"


def test_starlight_duel_military_supremacy_and_raids() -> None:
    game = StarlightDuelGame(seed=66)
    game.cities["human"].coins = 20
    game.cities["bot"].coins = 10
    game.cities["human"].progress_tokens.append(PROGRESS_TOKEN_MAP["strategy"])

    # Place high-shield red cards in bottom row
    for idx in range(3):
        sid = f"a1_r4_c{idx}"
        game._slot_map[sid].card = DuelCard(f"red_t{idx}", 3, f"战垒{idx}", "red", shields=2)

    # First red card: 2 + 1(strategy) = +3 shields -> triggers +3 raid (-2 bot coins)!
    game.apply_action("human", {"action": "build", "slot_id": "a1_r4_c0"})
    assert game.military_pos == 3
    assert game.military_raids_triggered["human_3"] is True
    assert game.cities["bot"].coins == 8

    game.apply_action("bot", {"action": "discard", "slot_id": "a1_r4_c5"})

    # Second red card: +3 shields -> +6 -> triggers +6 raid (-5 bot coins)!
    bot_c_pre = game.cities["bot"].coins
    game.apply_action("human", {"action": "build", "slot_id": "a1_r4_c1"})
    assert game.military_pos == 6
    assert game.military_raids_triggered["human_6"] is True
    assert game.cities["bot"].coins == bot_c_pre - 5

    game.apply_action("bot", {"action": "discard", "slot_id": "a1_r4_c4"})

    # Third red card: +3 shields -> +9 -> IMMEDIATE MILITARY SUPREMACY!
    game.apply_action("human", {"action": "build", "slot_id": "a1_r4_c2"})
    assert game.military_pos == 9
    assert game.finished is True
    assert game.winner == "human"
    assert game.win_type == "military_supremacy"


def test_starlight_duel_science_pair_progress_token_and_supremacy() -> None:
    game = StarlightDuelGame(seed=77)
    game.cities["human"].coins = 20
    # Ensure `law` progress token is available on board
    if not any(t.token_id == "law" for t in game.available_progress_tokens):
        game.available_progress_tokens[0] = PROGRESS_TOKEN_MAP["law"]

    # Give human 3 distinct science symbols already (astrolabe, quill, prism)
    game.cities["human"].science_counts = {"astrolabe": 1, "quill": 1, "prism": 1}
    # Put 4th distinct symbol (chronometer) and 2nd astrolabe (pair!) in bottom row
    game._slot_map["a1_r4_c0"].card = DuelCard("g_4th", 1, "星钟院", "green", science="chronometer")
    game._slot_map["a1_r4_c1"].card = DuelCard("g_pair", 2, "观星台", "green", science="astrolabe")

    # Build 4th distinct symbol -> still not won (need 5)
    game.apply_action("human", {"action": "build", "slot_id": "a1_r4_c0"})
    assert game.finished is False
    assert game.cities["human"].distinct_science_count == 4

    game.apply_action("bot", {"action": "discard", "slot_id": "a1_r4_c5"})

    # Build 2nd astrolabe -> triggers Science Pair -> phase="choose_progress"!
    res_pair = game.apply_action("human", {"action": "build", "slot_id": "a1_r4_c1"})
    assert res_pair["pair_triggered"] is True
    assert game.phase == "choose_progress"
    assert game.turn == "human"

    # Non-progress action rejected while in choose_progress!
    with pytest.raises(ValueError):
        game.apply_action("human", {"action": "discard", "slot_id": "a1_r4_c2"})

    # Pick `law` Progress Token -> adds 5th distinct symbol ("law") -> IMMEDIATE SCIENCE SUPREMACY!
    res_tok = game.apply_action("human", {"action": "choose_progress", "token_id": "law"})
    assert res_tok["ok"] is True
    assert game.finished is True
    assert game.winner == "human"
    assert game.win_type == "science_supremacy"


def test_starlight_duel_ai_defends_lethal_science_and_military_threats() -> None:
    # Hard bot MUST deny Human's 5th science symbol when exposed!
    game = StarlightDuelGame(difficulty="hard", seed=88, first_actor="bot")
    game.cities["human"].science_counts = {
        "astrolabe": 1,
        "quill": 1,
        "prism": 1,
        "chronometer": 1,
    }
    # Put a lethal 5th symbol (`compass`) in slot a1_r4_c2, all other bottom slots weak 0-vp brown/blue
    for idx in range(6):
        sid = f"a1_r4_c{idx}"
        if idx == 2:
            game._slot_map[sid].card = DuelCard("lethal_sci", 2, "圆规圣院", "green", science="compass")
        else:
            game._slot_map[sid].card = DuelCard(f"bland_{idx}", 1, f"平庸牌{idx}", "blue", vp=1)

    res = game.bot_step()
    assert res is not None and res["ok"] is True
    assert game._slot_map["a1_r4_c2"].taken is True, "Hard Bot must deny lethal Science card!"

    # Hard bot MUST win immediately if a Military Supremacy card is available!
    game2 = StarlightDuelGame(difficulty="hard", seed=89, first_actor="bot")
    game2.military_pos = -7
    game2.cities["bot"].coins = 20
    game2._slot_map["a1_r4_c3"].card = DuelCard("win_mil", 3, "决胜星炮", "red", shields=2)
    res2 = game2.bot_step()
    assert res2 is not None and res2["ok"] is True
    assert game2.finished is True
    assert game2.winner == "bot"
    assert game2.win_type == "military_supremacy"


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_starlight_duel_full_3_age_playthroughs(difficulty: str) -> None:
    for seed in (301, 302, 303):
        game = StarlightDuelGame(
            difficulty=difficulty,
            seed=seed,
            first_actor="human" if seed % 2 == 1 else "bot",
        )
        steps = 0
        while not game.finished:
            steps += 1
            assert steps < 120, "StarlightDuel loop guard triggered!"
            if game.is_bot_turn():
                res = game.bot_step()
                assert res is not None and res["ok"] is True
            else:
                if game.phase == "choose_progress":
                    tok_id = game.available_progress_tokens[0].token_id
                    game.apply_action("human", {"action": "choose_progress", "token_id": tok_id})
                else:
                    avail = game._available_slots()
                    # Prefer building an affordable card, otherwise discard
                    acted = False
                    for slot in avail:
                        cost, _ = game.compute_build_cost(
                            "human", slot.card.cost_coins, slot.card.cost_resources
                        )
                        if game.cities["human"].coins >= cost:
                            game.apply_action("human", {"action": "build", "slot_id": slot.slot_id})
                            acted = True
                            break
                    if not acted:
                        game.apply_action("human", {"action": "discard", "slot_id": avail[0].slot_id})

        assert game.finished is True
        assert game.winner in {"human", "bot", "draw"}
        assert game.win_type in {"military_supremacy", "science_supremacy", "civilian_vp"}
        summary = game.get_result_summary()
        assert summary["finished"] is True
        json.dumps(game.to_dict("human"), ensure_ascii=False)
        json.dumps(summary, ensure_ascii=False)


def test_starlight_duel_last_card_progress_token_theology_and_civilian_vp() -> None:
    # 1. Last card of Age I triggers Science Pair -> choose_progress -> cleanly transitions to Age II!
    game = StarlightDuelGame(seed=404)
    game.cities["human"].coins = 20
    game.cities["human"].science_counts = {"astrolabe": 1}
    for slot in game.pyramid:
        if slot.slot_id != "a1_r0_c0":
            slot.taken = True
    last_slot = game._slot_map["a1_r0_c0"]
    last_slot.face_up = True
    last_slot.card = DuelCard("last_sci", 1, "末牌星盘", "green", science="astrolabe")

    res = game.apply_action("human", {"action": "build", "slot_id": "a1_r0_c0"})
    assert res["pair_triggered"] is True
    assert game.age == 1
    assert game.phase == "choose_progress"

    # Pick a non-law token (e.g. philosophy or urbanism or first non-law)
    tok = next(t for t in game.available_progress_tokens if t.token_id != "law")
    game.apply_action("human", {"action": "choose_progress", "token_id": tok.token_id})
    assert game.age == 2
    assert game.phase == "drafting"
    assert len(game.pyramid) == 20

    # 2. Theology grants extra turn even on a Wonder without native extra_turn!
    g2 = StarlightDuelGame(seed=405)
    g2.cities["human"].coins = 25
    g2.cities["human"].progress_tokens.append(PROGRESS_TOKEN_MAP["theology"])
    plain_wonder = WonderSpec("plain_w", "朴素奇观", (("star_iron", 1),), vp=5, extra_turn=False)
    g2.cities["human"].wonders[0] = PlayerWonder(spec=plain_wonder)
    res_w = g2.apply_action(
        "human", {"action": "build_wonder", "slot_id": "a1_r4_c0", "wonder_id": "plain_w"}
    )
    assert res_w["extra_turn"] is True
    assert g2.turn == "human"
    # Rebuilding same wonder MUST fail
    with pytest.raises(ValueError):
        g2.apply_action(
            "human", {"action": "build_wonder", "slot_id": "a1_r4_c1", "wonder_id": "plain_w"}
        )

    # 3. Age III last card -> Civilian VP breakdown including philosophy/urbanism/mathematics/military/treasury
    g3 = StarlightDuelGame(seed=406)
    g3._setup_age_pyramid(3)
    for slot in g3.pyramid:
        if slot.slot_id != "a3_r0_c0":
            slot.taken = True
    g3._slot_map["a3_r0_c0"].face_up = True
    g3._slot_map["a3_r0_c0"].card = DuelCard("final_blue", 3, "星辉终殿", "blue", vp=6)
    g3.cities["human"].coins = 9  # 3 treasury VP
    g3.cities["human"].progress_tokens = [
        PROGRESS_TOKEN_MAP["philosophy"],   # +7
        PROGRESS_TOKEN_MAP["urbanism"],     # +4
        PROGRESS_TOKEN_MAP["mathematics"],  # +3 * 3 = +9
    ]
    g3.military_pos = 4  # +5 military VP for human
    g3.cities["bot"].coins = 3  # 1 treasury VP

    g3.apply_action("human", {"action": "build", "slot_id": "a3_r0_c0"})
    assert g3.finished is True
    assert g3.win_type == "civilian_vp"
    assert g3.winner == "human"
    h_vp = g3.compute_vp_breakdown("human")
    assert h_vp["blue"] == 6
    assert h_vp["progress"] == 7 + 4 + 9
    assert h_vp["military"] == 5
    assert h_vp["treasury"] == 3
    assert h_vp["total"] == 34

