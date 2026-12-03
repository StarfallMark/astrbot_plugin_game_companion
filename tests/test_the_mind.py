from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.the_mind import (
    VALID_SIGNALS,
    TheMindGame,
)


def test_initial_deal_disjoint_hands_and_strict_privacy() -> None:
    game = TheMindGame(max_level=6)
    assert game.level == 1
    assert len(game.human_hand) == 1
    assert len(game.bot_hand) == 1
    assert set(game.human_hand).isdisjoint(set(game.bot_hand))
    assert 1 <= game.human_hand[0] <= 100
    assert 1 <= game.bot_hand[0] <= 100

    # Player snapshot NEVER exposes bot_hand while active!
    player_snap = game.snapshot(viewer_is_player=True)
    assert player_snap["kind"] == "the_mind"
    assert player_snap["human_hand"] == game.human_hand
    assert player_snap["bot_card_count"] == 1
    assert "bot_hand" not in player_snap
    # Ensure bot's secret number does not leak into bot_status_text
    assert str(game.bot_hand[0]) not in player_snap["bot_status_text"]

    # Spectator snapshot hides BOTH human_hand and bot_hand while active!
    spectator_snap = game.snapshot(viewer_is_player=False)
    assert spectator_snap["human_hand"] == []
    assert "bot_hand" not in spectator_snap
    assert spectator_snap["human_card_count"] == 1
    assert spectator_snap["bot_card_count"] == 1


def test_clean_play_auto_drain_and_full_coop_victory() -> None:
    game = TheMindGame(max_level=4)

    for expected_level in range(1, 5):
        assert game.level == expected_level
        # Set deterministic known hands for each level to verify clean cooperative clearing
        game.human_hand = [10 * i for i in range(1, expected_level + 1)]
        game.bot_hand = [10 * i + 5 for i in range(1, expected_level + 1)]
        game.pile = []

        for step in range(expected_level):
            ev_h = game.play_lowest()
            assert ev_h["mistake"] is False
            if step < expected_level - 1:
                ev_b = game.send_signal("go")
                assert ev_b["bot_played"] is True
                assert ev_b["mistake"] is False
            else:
                # Last human card empties human_hand -> Bot auto-drains final card cleanly!
                assert ev_h["level_cleared"] is True

    assert game.finished is True
    assert game.coop_won is True
    assert game.winner == "team"
    assert game.perfect_levels == 4
    assert game.sync_rate == 100


def test_mistake_loses_life_auto_discards_lower_cards_and_triggers_defeat() -> None:
    game = TheMindGame(max_level=6, max_lives=2)
    game.human_hand = [50, 80]
    game.bot_hand = [12, 35, 90]
    game.pile = []

    # Human plays 50 while Bot holds 12 and 35 -> 1 life lost, 12 & 35 discarded ascending!
    ev1 = game.play_lowest()
    assert ev1["mistake"] is True
    assert ev1["skipped_cards"] == [12, 35]
    assert game.lives == 1
    assert game.pile == [12, 35, 50]
    assert game.bot_hand == [90]
    assert game.sync_rate < 100
    assert game.finished is False

    # Now human has [80], bot has [90]; force Bot to play 90 via "go" -> mistake skips 80 -> 0 lives!
    ev2 = game.send_signal("go")
    assert ev2["mistake"] is True
    assert ev2["skipped_cards"] == [80]
    assert game.lives == 0
    assert game.finished is True
    assert game.coop_won is False
    assert game.winner == "failed"


def test_all_six_signals_and_zero_cheat_bot_behavior() -> None:
    game = TheMindGame(max_level=6)
    game.human_hand = [45, 70]
    game.bot_hand = [85, 95]
    game.pile = []

    # "wait" NEVER triggers a Bot play
    ev_wait = game.send_signal("wait")
    assert ev_wait["bot_played"] is False
    assert game.bot_hand == [85, 95]

    # "very_low" with Bot holding 85 -> Bot yields cleanly!
    ev_low = game.send_signal("very_low")
    assert ev_low["bot_played"] is False
    assert game.bot_hand == [85, 95]

    # Bot holding 8 -> on "low" signal Bot plays 8 cleanly!
    game.bot_hand = [8, 95]
    ev_play = game.send_signal("low")
    assert ev_play["bot_played"] is True
    assert ev_play["bot_card"] == 8
    assert ev_play["mistake"] is False
    assert game.pile == [8]

    for sig in VALID_SIGNALS:
        assert sig in {"very_low", "low", "mid", "high", "wait", "go"}

    with pytest.raises(ValueError, match="无效的心灵信号"):
        game.send_signal("secret_number_42")


def test_throwing_star_safely_discards_both_lowest_and_resign() -> None:
    game = TheMindGame(max_level=6, max_stars=1)
    game.human_hand = [22, 60]
    game.bot_hand = [17, 88]
    game.pile = []

    ev = game.use_star()
    assert ev["human_discarded"] == 22
    assert ev["bot_discarded"] == 17
    assert game.stars == 0
    assert game.lives == 3
    assert game.human_hand == [60]
    assert game.bot_hand == [88]
    assert game.pile == [17, 22]

    with pytest.raises(ValueError, match="飞镖已经用完"):
        game.use_star()

    # Active snapshot never leaks remaining bot card 88
    active_snap = game.snapshot(viewer_is_player=True)
    assert "bot_hand" not in active_snap
    assert 88 not in active_snap["pile"]
    assert 88 not in active_snap["human_hand"]
    assert "88" not in active_snap["bot_status_text"]

    game.resign_human()
    assert game.finished is True
    assert game.coop_won is False
    assert game.winner == "failed"
    assert game.snapshot()["bot_hand"] == [88]
