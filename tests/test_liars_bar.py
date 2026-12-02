from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.liars_bar import (
    MAX_CHAMBERS,
    TARGET_RANKS,
    LiarsBarGame,
)


def test_initial_deal_target_rank_and_validation() -> None:
    game = LiarsBarGame(first_actor="human")

    assert game.phase == "playing"
    assert game.round_number == 1
    assert game.target_rank in TARGET_RANKS
    assert len(game.human_hand) == 5
    assert len(game.bot_hand) == 5
    assert game.human_triggers == 0
    assert game.bot_triggers == 0
    assert game.finished is False
    assert game.draw is False

    # Cannot call liar before any cards are played
    with pytest.raises(ValueError, match="还没有出牌"):
        game.call_liar("human")

    # Reject bad card counts / duplicates / out of range
    with pytest.raises(ValueError, match="1 到 3"):
        game.play_cards("human", [])
    with pytest.raises(ValueError, match="1 到 3"):
        game.play_cards("human", [0, 1, 2, 3])
    with pytest.raises(ValueError, match="重复"):
        game.play_cards("human", [0, 0])
    with pytest.raises(ValueError, match="超出"):
        game.play_cards("human", [9])


def test_truthful_joker_play_and_bluff_detection_with_trigger_survival_and_lethal() -> None:
    # Truthful play including JOKER -> challenger loses and pulls trigger!
    game = LiarsBarGame(
        target_rank="A",
        human_hand=["A", "JOKER", "Q", "K", "Q"],
        bot_hand=["K", "K", "Q", "Q", "A"],
        _human_lethal_chamber=3,
        _bot_lethal_chamber=2,
        first_actor="human",
    )
    play_ev = game.play_cards("human", [0, 1])  # A + JOKER -> truthful!
    assert play_ev["count"] == 2
    assert "cards" not in play_ev and "played_cards" not in play_ev
    assert game.pile_count == 2
    assert len(game.human_hand) == 3

    reveal1 = game.call_liar("bot")
    assert reveal1["was_bluff"] is False
    assert reveal1["loser"] == "bot"
    assert reveal1["played_cards"] == ["A", "JOKER"]
    assert reveal1["triggers_after"] == 1
    assert reveal1["survived"] is True
    assert reveal1["lethal"] is False
    assert game.phase == "reveal"
    assert game.bot_triggers == 1

    # Next round starts with loser ("bot")
    nr = game.next_round(
        target_rank="K",
        human_hand=["K", "Q", "A", "Q", "A"],
        bot_hand=["Q", "A", "Q", "A", "Q"],  # Zero Ks -> bot must bluff!
    )
    assert nr["round_number"] == 2
    assert nr["turn"] == "bot"
    assert game.phase == "playing"
    assert game.pile_count == 0

    game.play_cards("bot", [0])  # Q claiming K -> bluff!
    reveal2 = game.call_liar("human")
    assert reveal2["was_bluff"] is True
    assert reveal2["loser"] == "bot"
    assert reveal2["triggers_after"] == 2
    assert reveal2["lethal"] is True  # _bot_lethal_chamber == 2!
    assert reveal2["match_finished"] is True
    assert reveal2["match_winner"] == "human"
    assert game.finished is True
    assert game.winner == "human"


def test_privacy_invariants_never_leak_bot_hand_played_cards_or_lethal_chamber() -> None:
    game = LiarsBarGame(
        target_rank="Q",
        human_hand=["Q", "K", "A", "JOKER", "K"],
        bot_hand=["A", "A", "K", "Q", "Q"],
        _human_lethal_chamber=4,
        _bot_lethal_chamber=5,
        first_actor="human",
    )
    game.play_cards("human", [1, 2])  # Secret bluff K, A

    player_snap = game.snapshot(viewer_is_player=True)
    spec_snap = game.snapshot(viewer_is_player=False)

    # Check strict absence of secret fields everywhere in both snapshots
    for snap in (player_snap, spec_snap):
        assert "bot_hand" not in snap
        assert "lethal_chamber" not in snap
        assert "_human_lethal_chamber" not in snap
        assert "_bot_lethal_chamber" not in snap
        assert "_last_play_cards" not in snap
        assert snap["max_chambers"] == MAX_CHAMBERS
        assert snap["last_play"] == {
            "actor": "human",
            "count": 2,
            "claimed_rank": "Q",
            "round_number": 1,
        }
        assert "cards" not in snap["last_play"]
        assert "played_cards" not in snap["last_play"]

    # Active player sees remaining own hand; spectator sees empty hand!
    assert player_snap["human_hand"] == ["Q", "JOKER", "K"]
    assert spec_snap["human_hand"] == []
    assert spec_snap["human_card_count"] == 3
    assert spec_snap["bot_card_count"] == 5
    assert game.public_snapshot(viewer_is_player=True) == player_snap


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_bot_ai_catches_impossible_bluff_and_completes_full_match(
    difficulty: str,
) -> None:
    # Bot holds 6 Qs + 2 JOKERs... well hand size is 5, suppose Bot holds 5 valid Q/JOKER
    # and already spent 2 valid earlier -> only 1 valid card left in deck; human plays 3 -> IMPOSSIBLE!
    g = LiarsBarGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        target_rank="Q",
        human_hand=["K", "A", "K", "A", "K"],
        bot_hand=["Q", "Q", "Q", "JOKER", "JOKER"],
        first_actor="human",
    )
    g._bot_known_valid_spent = 2
    g.play_cards("human", [0, 1, 2])  # Claims 3 Qs when at most 1 exists outside Bot!
    act = g.choose_bot_action(seed=7)
    if difficulty != "easy":
        assert act == {"action": "call_liar"}

    # Full match simulation across rounds terminates cleanly with winner
    sim = LiarsBarGame(difficulty=difficulty, first_actor="bot")  # type: ignore[arg-type]
    rounds = 0
    while not sim.finished and rounds < 20:
        rounds += 1
        steps = 0
        while sim.phase == "playing":
            steps += 1
            assert steps < 20
            if sim.turn == "bot":
                act = sim.choose_bot_action(seed=rounds * 50 + steps)
                if act["action"] == "call_liar":
                    sim.call_liar("bot")
                else:
                    sim.play_cards("bot", act["card_indices"])
            else:
                if sim.last_play is not None and (
                    len(sim.human_hand) == 0 or steps >= 3
                ):
                    sim.call_liar("human")
                else:
                    sim.play_cards("human", [0])
        if sim.phase == "reveal":
            sim.next_round()
    assert sim.finished is True
    assert sim.winner in {"human", "bot"}


def test_resign_finishes_match() -> None:
    game = LiarsBarGame()
    game.resign_human()
    assert game.finished is True
    assert game.winner == "bot"
    assert game.phase == "finished"
