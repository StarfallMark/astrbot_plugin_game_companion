from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.old_maid import (
    OldMaidCard,
    OldMaidGame,
    build_deck,
)


def _card(rank: str, suffix: str = "a", suit: str = "♠") -> OldMaidCard:
    return OldMaidCard(card_id=f"{rank}-{suffix}", rank=rank, suit=suit, is_ghost=False)


def _ghost() -> OldMaidCard:
    return OldMaidCard(card_id="GHOST", rank="👻", suit="👻", is_ghost=True)


def test_initial_deal_auto_discards_pairs_and_preserves_single_ghost() -> None:
    assert len(build_deck()) == 21
    game = OldMaidGame(first_actor="human")

    assert game.phase == "playing"
    assert game.finished is False
    assert game.draw is False
    assert len(game.human_hand) >= 2
    assert len(game.bot_hand) >= 2
    assert game.bot_tease != ""

    all_cards = [*game.human_hand, *game.bot_hand]
    assert sum(1 for c in all_cards if c.is_ghost) == 1
    assert len(all_cards) + game.pairs_discarded * 2 == 21

    # No duplicate non-ghost ranks inside either starting hand
    h_ranks = [c.rank for c in game.human_hand if not c.is_ghost]
    b_ranks = [c.rank for c in game.bot_hand if not c.is_ghost]
    assert len(h_ranks) == len(set(h_ranks))
    assert len(b_ranks) == len(set(b_ranks))


def test_draw_pair_discard_ghost_pass_and_win_conditions() -> None:
    # Human holds [A, 3], Bot holds [A, 3, GHOST]
    game = OldMaidGame(
        human_hand=[_card("A", "a"), _card("3", "a")],
        bot_hand=[_card("A", "b", "♥"), _card("3", "b", "♥"), _ghost()],
        first_actor="human",
    )

    # Human draws Bot slot 0 (A) -> pairs with human's A!
    ev1 = game.draw_card("human", 0)
    assert ev1["paired"] is True
    assert ev1["paired_rank"] == "A"
    assert ev1["ghost_moved"] is False
    assert len(game.human_hand) == 1
    assert len(game.bot_hand) == 2
    assert game.turn == "bot"

    # Bot draws Human slot 0 (3) -> Human empties hand immediately -> HUMAN WINS!
    ev2 = game.draw_card("bot", 0)
    assert ev2["paired"] is True
    assert ev2["finished"] is True
    assert ev2["winner"] == "human"
    assert game.finished is True
    assert game.winner == "human"
    assert len(game.human_hand) == 0
    assert len(game.bot_hand) == 1 and game.bot_hand[0].is_ghost is True


def test_drawing_ghost_never_pairs_and_passes_ghost_cleanly() -> None:
    game = OldMaidGame(
        human_hand=[_card("5", "a")],
        bot_hand=[_ghost(), _card("5", "b", "♥")],
        first_actor="human",
    )

    ev = game.draw_card("human", 0)
    assert ev["paired"] is False
    assert ev["ghost_moved"] is True
    assert any(c.is_ghost for c in game.human_hand)
    assert game.finished is False
    assert game.turn == "bot"

    # Bot draws 5 from Human (slot 0) -> Bot pairs its 5 and empties hand -> BOT WINS!
    ev2 = game.draw_card("bot", 0)
    assert ev2["paired"] is True
    assert ev2["finished"] is True
    assert ev2["winner"] == "bot"
    assert len(game.human_hand) == 1 and game.human_hand[0].is_ghost is True


def test_shuffle_hand_preserves_multiset_and_validation() -> None:
    cards = [_card("A", "a"), _card("2", "a"), _card("3", "a"), _ghost()]
    game = OldMaidGame(
        human_hand=list(cards),
        bot_hand=[_card("A", "b"), _card("2", "b"), _card("3", "b")],
        first_actor="human",
    )

    game.shuffle_hand("human")
    assert {c.card_id for c in game.human_hand} == {c.card_id for c in cards}

    with pytest.raises(ValueError, match="超出"):
        game.draw_card("human", 9)
    with pytest.raises(ValueError, match="轮到"):
        game.draw_card("bot", 0)
    with pytest.raises(ValueError, match="整数"):
        game.draw_card("human", True)  # type: ignore[arg-type]


def test_privacy_invariants_hide_bot_hand_ghost_slot_and_spectator_details() -> None:
    game = OldMaidGame(
        human_hand=[_card("7", "a"), _card("8", "a")],
        bot_hand=[_ghost(), _card("7", "b"), _card("8", "b")],
        first_actor="human",
    )

    # Human draws Bot's ghost at slot 0
    game.draw_card("human", 0)

    player_snap = game.snapshot(viewer_is_player=True)
    spec_snap = game.snapshot(viewer_is_player=False)

    # Neither snapshot ever contains bot_hand or ghost slot index
    for snap in (player_snap, spec_snap):
        assert "bot_hand" not in snap
        assert "ghost_slot" not in snap
        assert "ghost_index" not in snap
        assert snap["bot_card_count"] == 2
        assert snap["human_card_count"] == 3

    # Active player sees own hand & ghost_moved; spectator sees NEITHER!
    assert len(player_snap["human_hand"]) == 3
    assert player_snap["last_event"]["ghost_moved"] is True
    assert player_snap["last_event"]["drawn_card"]["is_ghost"] is True

    assert spec_snap["human_hand"] == []
    assert spec_snap["last_event"]["ghost_moved"] is False
    assert spec_snap["last_event"]["drawn_card"] is None
    assert game.public_snapshot(viewer_is_player=True) == player_snap


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_full_game_simulation_terminates_cleanly_at_every_difficulty(
    difficulty: str,
) -> None:
    game = OldMaidGame(difficulty=difficulty, first_actor="human")  # type: ignore[arg-type]
    turns = 0
    while not game.finished and turns < 200:
        turns += 1
        if game.turn == "human":
            game.draw_card("human", turns % len(game.bot_hand))
        else:
            slot = game.choose_bot_draw(seed=turns)
            game.draw_card("bot", slot)

    assert game.finished is True
    assert game.winner in {"human", "bot"}
    # Loser holds strictly the single Ghost card
    loser_hand = game.bot_hand if game.winner == "human" else game.human_hand
    assert len(loser_hand) == 1 and loser_hand[0].is_ghost is True


def test_resign_finishes_match() -> None:
    game = OldMaidGame()
    game.resign_human()
    assert game.finished is True
    assert game.winner == "bot"
