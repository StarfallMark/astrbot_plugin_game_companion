from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.hanabi import (
    HAND_SIZE,
    MAX_CLUES,
    MAX_FUSES,
    MAX_SCORE,
    SUITS,
    HanabiCard,
    HanabiGame,
    build_hanabi_deck,
)


def test_standard_50_card_deck_and_initial_state() -> None:
    deck = build_hanabi_deck()
    assert len(deck) == 50
    for suit in SUITS:
        nums = sorted(c.number for c in deck if c.color == suit)
        assert nums == [1, 1, 1, 2, 2, 3, 3, 4, 4, 5]

    game = HanabiGame()
    assert len(game.human_hand) == HAND_SIZE
    assert len(game.bot_hand) == HAND_SIZE
    assert game.deck_remaining == 40
    assert game.clues == MAX_CLUES
    assert game.fuses == MAX_FUSES
    assert game.score == 0
    assert game.finished is False
    assert game.coop_won is False
    assert game.winner == ""
    assert game.draw is False


def test_strict_asymmetric_privacy_for_player_and_spectator() -> None:
    game = HanabiGame()

    # Active player: sees Bot's cards (color & number), NEVER sees own color/number!
    player_snap = game.snapshot(viewer_is_player=True)
    assert len(player_snap["bot_hand"]) == HAND_SIZE
    assert len(player_snap["human_hand"]) == HAND_SIZE
    for bot_card in player_snap["bot_hand"]:
        assert bot_card["color"] in SUITS
        assert 1 <= bot_card["number"] <= 5
    for human_card in player_snap["human_hand"]:
        assert "color" not in human_card
        assert "number" not in human_card
        assert "known_color" in human_card
        assert "known_number" in human_card
        assert "excluded_colors" in human_card
        assert "excluded_numbers" in human_card
    assert game.public_snapshot(viewer_is_player=True) == player_snap

    # Spectator: sees NEITHER hand's hidden color/number while active!
    spec_snap = game.snapshot(viewer_is_player=False)
    for card in spec_snap["bot_hand"] + spec_snap["human_hand"]:
        assert "color" not in card
        assert "number" not in card


def test_clues_positive_and_negative_exclusions_and_discard_guard() -> None:
    game = HanabiGame(
        human_hand=[
            HanabiCard(1, "ruby", 1),
            HanabiCard(2, "emerald", 2),
        ],
        bot_hand=[
            HanabiCard(3, "ruby", 1),
            HanabiCard(4, "sapphire", 1),
            HanabiCard(5, "amber", 4),
        ],
        _deck=[HanabiCard(6, "amethyst", 3)],
        first_actor="human",
    )

    # Cannot discard at 8/8 clues
    with pytest.raises(ValueError, match="线索已满"):
        game.discard_card("human", 0)

    # Must match >= 1 card
    with pytest.raises(ValueError, match="至少命中"):
        game.give_clue("human", "color", "amethyst")

    # Give number=1 clue to Bot -> slots 0 & 1 get known_number=1, slot 2 excludes 1
    ev = game.give_clue("human", "number", 1)
    assert ev["matched_slots"] == [0, 1]
    assert game.clues == 7
    assert game.bot_hand[0].known_number == 1
    assert game.bot_hand[1].known_number == 1
    assert 1 in game.bot_hand[2].excluded_numbers
    assert game.turn == "bot"

    # Bot can now discard slot 2 to recover clue back to 8
    d_ev = game.discard_card("bot", 2)
    assert d_ev["clues"] == 8
    assert len(game.discard_pile) == 1
    assert game.discard_pile[0] == {"color": "amber", "number": 4}
    assert game.deck_remaining == 0
    assert game.final_turns_left == 2


def test_play_success_five_clue_refund_perfect_win_and_fuse_explosion() -> None:
    # Play 5 -> refunds clue & reaches 25 -> instant team victory!
    fireworks = {suit: 5 for suit in SUITS}
    fireworks["ruby"] = 4
    win_game = HanabiGame(
        fireworks=fireworks,
        clues=5,
        human_hand=[HanabiCard(1, "ruby", 5)],
        bot_hand=[HanabiCard(2, "emerald", 1)],
        _deck=[],
        first_actor="human",
    )
    ev = win_game.play_card("human", 0)
    assert ev["success"] is True
    assert ev["clue_refunded"] is True
    assert win_game.clues == 6
    assert win_game.score == MAX_SCORE
    assert win_game.finished is True
    assert win_game.coop_won is True
    assert win_game.winner == "team"

    # 3 wrong plays blow all 3 fuses -> defeat!
    boom = HanabiGame(
        fuses=1,
        human_hand=[HanabiCard(1, "ruby", 3)],
        bot_hand=[HanabiCard(2, "emerald", 1)],
        _deck=[],
        first_actor="human",
    )
    bad = boom.play_card("human", 0)
    assert bad["success"] is False
    assert boom.fuses == 0
    assert boom.finished is True
    assert boom.coop_won is False
    assert boom.winner == "failed"


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_bot_ai_plays_guaranteed_clued_card_and_gives_legal_clues(
    difficulty: str,
) -> None:
    # Bot holds a known 1 while all fireworks are 0 -> guaranteed playable!
    card = HanabiCard(1, "ruby", 1, known_number=1)
    game = HanabiGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        human_hand=[HanabiCard(2, "emerald", 1), HanabiCard(3, "amber", 3)],
        bot_hand=[card, HanabiCard(4, "sapphire", 5)],
        _deck=[HanabiCard(5, "amethyst", 2)],
        first_actor="bot",
    )
    act = game.choose_bot_action(seed=11)
    assert act == {"action": "play", "slot_index": 0}
    res = game.play_card("bot", 0)
    assert res["success"] is True
    assert game.fireworks["ruby"] == 1

    # When Bot has no guaranteed plays and clues > 0, Bot gives a smart legal clue for Human's playable 1
    g2 = HanabiGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        human_hand=[HanabiCard(10, "emerald", 1), HanabiCard(11, "amber", 4)],
        bot_hand=[HanabiCard(12, "sapphire", 4), HanabiCard(13, "ruby", 3)],
        _deck=[HanabiCard(14, "amethyst", 2)],
        first_actor="bot",
    )
    act2 = g2.choose_bot_action(seed=22)
    assert act2["action"] == "give_clue"
    g2.give_clue("bot", act2["clue_type"], act2["value"])
    assert g2.clues == 7


def test_resign_ends_game_as_failed() -> None:
    game = HanabiGame()
    game.resign_human()
    assert game.finished is True
    assert game.coop_won is False
    assert game.winner == "failed"
