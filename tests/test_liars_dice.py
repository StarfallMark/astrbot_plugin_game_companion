from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.liars_dice import LiarsDiceGame


def test_initial_state_and_starting_dice_clamping() -> None:
    game = LiarsDiceGame(starting_dice=5, ones_wild=True, first_actor="human")

    assert game.phase == "bidding"
    assert game.round_number == 1
    assert game.turn == "human"
    assert game.winner is None
    assert game.draw is False
    assert game.finished is False
    assert game.wild_active is True
    assert game.human_dice_count == 5
    assert game.bot_dice_count == 5
    assert game.total_dice == 10
    assert len(game.human_dice) == 5
    assert len(game.bot_dice) == 5
    assert all(1 <= d <= 6 for d in game.human_dice + game.bot_dice)

    low = LiarsDiceGame(starting_dice=1)
    high = LiarsDiceGame(starting_dice=99)
    assert low.starting_dice == 3 and len(low.human_dice) == 3
    assert high.starting_dice == 6 and len(high.human_dice) == 6

    rnd = LiarsDiceGame(first_actor="random")
    assert rnd.turn in {"human", "bot"}


def test_strict_bid_validation_and_wild_one_zhaiju_rule() -> None:
    game = LiarsDiceGame(
        human_dice=[1, 2, 3, 4, 5],
        bot_dice=[1, 1, 3, 6, 6],
        ones_wild=True,
        first_actor="human",
    )

    game.bid("human", 2, 3)
    assert game.turn == "bot"
    assert game.wild_active is True
    assert game.current_bid == {
        "actor": "human",
        "quantity": 2,
        "face": 3,
        "round_number": 1,
    }

    # Lower or equal bids rejected
    with pytest.raises(ValueError, match="严格高于"):
        game.bid("bot", 2, 3)
    with pytest.raises(ValueError, match="严格高于"):
        game.bid("bot", 2, 2)
    with pytest.raises(ValueError, match="严格高于"):
        game.bid("bot", 1, 6)

    # Out of range quantity or face rejected
    with pytest.raises(ValueError, match="数量"):
        game.bid("bot", 11, 3)
    with pytest.raises(ValueError, match="点数"):
        game.bid("bot", 3, 7)
    with pytest.raises(ValueError, match="整数"):
        game.bid("bot", True, 4)  # type: ignore[arg-type]

    # Wrong actor rejected
    with pytest.raises(ValueError, match="轮到"):
        game.bid("human", 2, 4)

    # Same quantity with higher face is legal
    game.bid("bot", 2, 5)
    assert game.turn == "human"
    assert game.wild_active is True

    # Bidding face 1 triggers 斋局 (wild_active -> False for rest of round)
    game.bid("human", 3, 1)
    assert game.wild_active is False
    assert game.turn == "bot"

    # Subsequent non-1 bids in the same round stay non-wild ("斋局")
    game.bid("bot", 3, 3)
    assert game.wild_active is False


def test_challenge_counts_wild_ones_when_active_and_not_when_zhaiju() -> None:
    # Wild active: human=[1, 4, 5], bot=[1, 2, 4] -> face 4 matches: 4, 4 + wild 1, 1 = 4
    game = LiarsDiceGame(
        starting_dice=3,
        human_dice=[1, 4, 5],
        bot_dice=[1, 2, 4],
        ones_wild=True,
        first_actor="human",
    )
    game.bid("human", 4, 4)
    reveal = game.challenge("bot")

    assert reveal["wild_active"] is True
    assert reveal["exact_count"] == 2
    assert reveal["wild_count"] == 2
    assert reveal["actual_count"] == 4
    assert reveal["bid_succeeded"] is True
    assert reveal["round_winner"] == "human"
    assert reveal["loser"] == "bot"
    assert reveal["human_dice"] == [1, 4, 5]
    assert reveal["bot_dice"] == [1, 2, 4]
    assert game.phase == "reveal"
    assert game.human_dice_count == 3
    assert game.bot_dice_count == 2
    assert not game.finished

    # Non-wild (斋局 triggered by bidding face 1)
    zhai = LiarsDiceGame(
        starting_dice=3,
        human_dice=[1, 4, 5],
        bot_dice=[1, 2, 4],
        ones_wild=True,
        first_actor="human",
    )
    zhai.bid("human", 2, 1)  # disables wilds for round
    zhai.bid("bot", 3, 4)  # only two actual 4s because 1s are no longer wild
    reveal2 = zhai.challenge("human")

    assert reveal2["wild_active"] is False
    assert reveal2["exact_count"] == 2
    assert reveal2["wild_count"] == 0
    assert reveal2["actual_count"] == 2
    assert reveal2["bid_succeeded"] is False
    assert reveal2["round_winner"] == "human"
    assert reveal2["loser"] == "bot"


def test_ones_wild_false_never_counts_wilds() -> None:
    game = LiarsDiceGame(
        starting_dice=3,
        human_dice=[1, 1, 6],
        bot_dice=[1, 2, 3],
        ones_wild=False,
        first_actor="human",
    )
    assert game.wild_active is False
    game.bid("human", 2, 6)
    reveal = game.challenge("bot")

    assert reveal["wild_active"] is False
    assert reveal["actual_count"] == 1
    assert reveal["bid_succeeded"] is False
    assert reveal["loser"] == "human"


def test_next_round_and_match_finish_when_dice_hit_zero() -> None:
    game = LiarsDiceGame(
        starting_dice=3,
        human_dice=[2, 3],
        bot_dice=[5],
        ones_wild=True,
        first_actor="human",
    )
    # Human bids 2x6 (actually 0) -> Bot challenges -> human loses 1 die (2 -> 1)
    game.bid("human", 2, 6)
    reveal1 = game.challenge("bot")
    assert reveal1["loser"] == "human"
    assert game.phase == "reveal"
    assert game.human_dice_count == 1
    assert game.bot_dice_count == 1

    # Cannot bid while in reveal phase
    with pytest.raises(ValueError, match="开盅展示"):
        game.bid("human", 1, 2)

    # Next round starts with loser ("human") bidding first and wild_active reset
    info = game.next_round(human_dice=[6], bot_dice=[3])
    assert info["round_number"] == 2
    assert info["turn"] == "human"
    assert info["wild_active"] is True
    assert game.phase == "bidding"
    assert game.current_bid is None
    assert game.bid_history == []

    # Human bids 1x6 -> Bot challenges -> actual=1 >= 1 -> Bot loses last die -> Human wins!
    game.bid("human", 1, 6)
    reveal2 = game.challenge("bot")
    assert reveal2["match_finished"] is True
    assert reveal2["match_winner"] == "human"
    assert game.finished is True
    assert game.phase == "finished"
    assert game.winner == "human"
    assert game.bot_dice_count == 0

    with pytest.raises(ValueError, match="已经结束"):
        game.next_round()


def test_privacy_invariants_across_all_phases() -> None:
    game = LiarsDiceGame(
        starting_dice=4,
        human_dice=[1, 3, 4, 6],
        bot_dice=[2, 2, 5, 6],
        first_actor="human",
    )

    # During bidding: player sees own dice, NEVER bot_dice
    player_snap = game.snapshot(viewer_is_player=True)
    assert player_snap["human_dice"] == [1, 3, 4, 6]
    assert player_snap["bot_dice"] == []
    assert player_snap["bot_dice_count"] == 4
    assert game.public_snapshot(viewer_is_player=True) == player_snap

    # During bidding: spectator sees NEITHER hand
    spec_snap = game.snapshot(viewer_is_player=False)
    assert spec_snap["human_dice"] == []
    assert spec_snap["bot_dice"] == []

    # After challenge -> reveal: both hands visible to everyone
    game.bid("human", 4, 6)
    game.challenge("bot")
    reveal_spec = game.snapshot(viewer_is_player=False)
    assert reveal_spec["phase"] == "reveal"
    assert reveal_spec["human_dice"] == [1, 3, 4, 6]
    assert reveal_spec["bot_dice"] == [2, 2, 5, 6]

    # After next_round: fresh cups hidden again!
    game.next_round()
    next_player = game.snapshot(viewer_is_player=True)
    next_spec = game.snapshot(viewer_is_player=False)
    assert len(next_player["human_dice"]) == game.human_dice_count
    assert next_player["bot_dice"] == []
    assert next_spec["human_dice"] == []
    assert next_spec["bot_dice"] == []


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_bot_ai_plays_legal_actions_and_challenges_impossible_bids(
    difficulty: str,
) -> None:
    # Opening bid
    opening = LiarsDiceGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        starting_dice=5,
        human_dice=[2, 3, 4, 5, 6],
        bot_dice=[1, 4, 4, 5, 6],
        first_actor="bot",
    )
    action = opening.choose_bot_action(seed=42)
    assert action["action"] == "bid"
    opening.bid("bot", action["quantity"], action["face"])
    assert opening.turn == "human"

    # Impossible bid (10 sixes when bot holds zero 1s and zero 6s) -> MUST challenge
    impossible = LiarsDiceGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        starting_dice=5,
        human_dice=[6, 6, 6, 6, 6],
        bot_dice=[2, 2, 3, 4, 5],
        first_actor="human",
    )
    impossible.bid("human", 10, 6)
    reply = impossible.choose_bot_action(seed=7)
    assert reply == {"action": "challenge"}

    # At maximum possible bid (total_dice, 6) -> MUST challenge even if Bot holds all 6s
    ceiling = LiarsDiceGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        starting_dice=3,
        human_dice=[6, 6, 6],
        bot_dice=[6, 6, 6],
        first_actor="human",
    )
    ceiling.bid("human", 6, 6)
    assert ceiling.choose_bot_action(seed=1) == {"action": "challenge"}


def test_challenge_before_any_bid_rejected_and_resign_works() -> None:
    game = LiarsDiceGame(first_actor="human")
    with pytest.raises(ValueError, match="还没有人叫骰"):
        game.challenge("human")

    game.resign_human()
    assert game.finished is True
    assert game.winner == "bot"
    assert game.phase == "finished"


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_full_match_simulation_always_legal_and_terminates(difficulty: str) -> None:
    game = LiarsDiceGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        starting_dice=3,
        ones_wild=True,
        first_actor="bot",
    )
    rounds = 0
    while not game.finished and rounds < 15:
        rounds += 1
        steps = 0
        while game.phase == "bidding":
            steps += 1
            assert steps < 40
            # Verify privacy at every single bidding step
            assert game.snapshot(viewer_is_player=True)["bot_dice"] == []
            assert game.snapshot(viewer_is_player=False)["human_dice"] == []
            if game.turn == "bot":
                act = game.choose_bot_action(seed=100 * rounds + steps)
                if act["action"] == "bid":
                    game.bid("bot", act["quantity"], act["face"])
                else:
                    game.challenge("bot")
            else:
                # Simple deterministic human opponent: escalate by +1 or challenge
                if game.current_bid is None:
                    game.bid("human", 1, 2)
                elif game.current_bid["quantity"] >= game.total_dice - 1:
                    game.challenge("human")
                else:
                    game.bid("human", game.current_bid["quantity"] + 1, game.current_bid["face"])
        if game.phase == "reveal":
            assert game.last_reveal is not None
            assert len(game.snapshot(viewer_is_player=False)["bot_dice"]) > 0
            game.next_round()

    assert game.finished is True
    assert game.winner in {"human", "bot"}
