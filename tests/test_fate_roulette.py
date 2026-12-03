from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.fate_roulette import (
    MAX_ITEMS,
    FateRouletteGame,
)


def test_initial_state_hp_clamping_and_chamber_guarantees() -> None:
    game = FateRouletteGame(starting_hp=4)

    assert game.phase == "playing"
    assert game.round_number == 1
    assert game.max_hp == 4
    assert game.human_hp == 4
    assert game.bot_hp == 4
    assert 3 <= game.chamber_size <= 8
    assert game.shells_remaining == game.chamber_size
    assert game.live_remaining >= 1
    assert game.blank_remaining >= 1
    assert game.live_remaining + game.blank_remaining == game.shells_remaining
    assert len(game.human_items) == 2
    assert len(game.bot_items) == 2

    low = FateRouletteGame(starting_hp=1)
    high = FateRouletteGame(starting_hp=99)
    assert low.max_hp == 3 and high.max_hp == 6


def test_blank_self_shot_keeps_turn_and_live_shot_deals_damage() -> None:
    game = FateRouletteGame(
        starting_hp=4,
        _chamber=["blank", "live", "blank"],
        human_items=["overload"],
        bot_items=["medkit"],
    )

    # Blank at self keeps human's turn!
    ev1 = game.shoot("human", "self")
    assert ev1["shell"] == "blank"
    assert ev1["damage"] == 0
    assert ev1["kept_turn"] is True
    assert game.turn == "human"
    assert game.human_hp == 4

    # Overload + live at opponent deals 2 damage and passes turn to bot
    game.use_item("human", 0)
    assert game.overloaded is True
    ev2 = game.shoot("human", "opponent")
    assert ev2["shell"] == "live"
    assert ev2["damage"] == 2
    assert ev2["overloaded"] is True
    assert game.bot_hp == 2
    assert game.overloaded is False
    assert game.turn == "bot"


def test_all_five_items_rules_and_no_stacking_guards() -> None:
    game = FateRouletteGame(
        starting_hp=4,
        _chamber=["live", "blank", "live"],
        human_items=["magnifier", "magnifier", "ejector", "handcuff", "handcuff", "overload", "medkit"],
        bot_items=["medkit"],
    )
    game.human_hp = 3

    # Magnifier sets private peek; duplicate magnifier on same shell rejected
    game.use_item("human", 0)
    assert game.snapshot(viewer_is_player=True)["peeked_shell"] == "live"
    with pytest.raises(ValueError, match="已经查看"):
        game.use_item("human", 0)

    # Ejector pops top shell ("live") publicly and clears peek
    ej = game.use_item("human", 1)
    assert ej["ejected_shell"] == "live"
    assert game.shells_remaining == 2
    assert game.snapshot(viewer_is_player=True)["peeked_shell"] == ""

    # Handcuff skips bot's next turn; double-stacking rejected
    game.use_item("human", 1)
    assert game.bot_handcuffed is True
    with pytest.raises(ValueError, match="重复叠加"):
        game.use_item("human", 1)

    # Medkit heals +1 up to max_hp (now 4)
    med = game.use_item("human", 3)
    assert med["hp_after"] == 4
    assert game.human_hp == 4

    # Shooting opponent with blank normally passes turn, but handcuff skips bot!
    ev = game.shoot("human", "opponent")
    assert ev["shell"] == "blank"
    assert ev["skipped_opponent"] is True
    assert game.bot_handcuffed is False
    assert game.turn == "human"


def test_auto_reload_refills_chamber_and_caps_items_at_max() -> None:
    game = FateRouletteGame(
        starting_hp=4,
        _chamber=["blank"],
        human_items=["medkit"] * 7,
        bot_items=["medkit"] * 8,
    )

    ev = game.shoot("human", "self")
    assert ev["reloaded"] is True
    assert game.round_number == 2
    assert 3 <= game.shells_remaining <= 8
    assert game.live_remaining >= 1 and game.blank_remaining >= 1
    assert len(game.human_items) == MAX_ITEMS
    assert len(game.bot_items) == MAX_ITEMS


def test_privacy_invariants_chamber_and_magnifier_peek_never_leak() -> None:
    game = FateRouletteGame(
        starting_hp=4,
        _chamber=["live", "blank", "live"],
        human_items=["magnifier"],
        bot_items=["magnifier"],
    )

    # Human uses magnifier: ONLY viewer_is_player=True sees peeked_shell!
    game.use_item("human", 0)
    player_snap = game.snapshot(viewer_is_player=True)
    spec_snap = game.snapshot(viewer_is_player=False)

    assert player_snap["peeked_shell"] == "live"
    assert spec_snap["peeked_shell"] == ""
    assert "_chamber" not in player_snap and "chamber" not in player_snap
    # Last event MUST NOT contain the peeked shell value!
    assert "shell" not in (spec_snap["last_event"] or {})
    assert game.public_snapshot(viewer_is_player=True) == player_snap

    # Bot's turn: Bot uses magnifier -> player MUST NEVER see Bot's peek!
    game.shoot("human", "opponent")
    assert game.turn == "bot"
    game.use_item("bot", 0)
    assert game.snapshot(viewer_is_player=True)["peeked_shell"] == ""
    assert game.snapshot(viewer_is_player=False)["peeked_shell"] == ""


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_bot_ai_makes_smart_legal_actions_and_plays_to_finish(difficulty: str) -> None:
    # Guaranteed live shell -> Bot MUST shoot opponent (or overload/handcuff first, never self)
    g1 = FateRouletteGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        starting_hp=4,
        first_actor="bot",
        _chamber=["live", "live"],
        human_items=[],
        bot_items=["overload"],
    )
    act1 = g1.choose_bot_action(seed=10)
    if act1["action"] == "use_item":
        g1.use_item("bot", act1["slot_index"])
        act1 = g1.choose_bot_action(seed=11)
    assert act1 == {"action": "shoot", "target": "opponent"}

    # Full Bot-vs-Bot simulation terminates cleanly without error
    sim = FateRouletteGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        starting_hp=3,
        first_actor="bot",
    )
    steps = 0
    while not sim.finished and steps < 120:
        steps += 1
        if sim.turn == "bot":
            act = sim.choose_bot_action(seed=steps)
            if act["action"] == "use_item":
                sim.use_item("bot", act["slot_index"])
            else:
                sim.shoot("bot", act["target"])
        else:
            # Simple human policy: shoot opponent if live >= blank else self
            target = "opponent" if sim.live_remaining >= sim.blank_remaining else "self"
            sim.shoot("human", target)
    assert sim.finished is True
    assert sim.winner in {"human", "bot"}


def test_resign_and_kill_finishes_match() -> None:
    game = FateRouletteGame(starting_hp=3, _chamber=["live", "blank", "blank"])
    game.bot_hp = 1
    ev = game.shoot("human", "bot")
    assert ev["finished"] is True
    assert ev["winner"] == "human"
    assert game.finished is True

    g2 = FateRouletteGame(starting_hp=3)
    g2.resign_human()
    assert g2.finished is True
    assert g2.winner == "bot"


def test_action_seq_and_privacy_safe_state_after_for_staged_replay() -> None:
    game = FateRouletteGame(
        starting_hp=4,
        first_actor="bot",
        _chamber=["live", "blank", "live"],
        human_items=["medkit"],
        bot_items=["magnifier", "overload"],
    )
    assert game.snapshot()["action_seq"] == 0

    ev1 = game.use_item("bot", 0)  # magnifier
    assert ev1["seq"] == 1
    assert "shell" not in ev1
    assert "state_after" in ev1
    assert "_chamber" not in ev1["state_after"]
    assert "peeked_shell" not in ev1["state_after"]
    assert len(ev1["state_after"]["bot_items"]) == 1
    assert ev1["state_after"]["shells_remaining"] == 3

    ev2 = game.use_item("bot", 0)  # overload
    assert ev2["seq"] == 2
    assert ev2["state_after"]["overloaded"] is True
    assert len(ev2["state_after"]["bot_items"]) == 0

    ev3 = game.shoot("bot", "opponent")
    assert ev3["seq"] == 3
    assert ev3["damage"] == 2
    assert ev3["state_after"]["human_hp"] == 2
    assert ev3["state_after"]["overloaded"] is False
    assert ev3["state_after"]["shells_remaining"] == 2
    assert ev3["state_after"]["live_remaining"] == 1
    assert ev3["state_after"]["blank_remaining"] == 1
    assert ev3["state_after"]["turn"] == "human"

    snap = game.snapshot(viewer_is_player=True)
    assert snap["action_seq"] == 3
    assert [item["seq"] for item in snap["history"]] == [1, 2, 3]
