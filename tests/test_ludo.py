from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.ludo import (
    BOT_START_OFFSET,
    FINISH_POS,
    HANGAR_POS,
    HUMAN_START_OFFSET,
    LudoGame,
    pos_to_progress,
    progress_to_pos,
)


def test_coordinate_bijection_and_initial_state() -> None:
    game = LudoGame(planes_per_side=2)
    assert game.phase == "roll"
    assert game.human_planes == [-1, -1]
    assert game.bot_planes == [-1, -1]
    assert game.finished is False
    assert game.draw is False

    for prog in range(46):
        h_pos = progress_to_pos("human", prog)
        b_pos = progress_to_pos("bot", prog)
        assert pos_to_progress("human", h_pos) == prog
        assert pos_to_progress("bot", b_pos) == prog
    assert progress_to_pos("human", 0) == HUMAN_START_OFFSET == 0
    assert progress_to_pos("bot", 0) == BOT_START_OFFSET == 20


def test_launch_on_six_auto_pass_without_six_and_three_sixes_forfeit() -> None:
    game = LudoGame(planes_per_side=2, first_actor="human")

    # Rolling 3 with all planes in hangar -> auto-passes to bot
    r1 = game.roll("human", value=3)
    assert r1["auto_passed"] is True
    assert r1["legal_plane_indices"] == []
    assert game.turn == "bot"
    assert game.phase == "roll"

    # Bot rolls 6 -> can launch either plane, gets bonus roll
    r2 = game.roll("bot", value=6)
    assert r2["auto_passed"] is False
    assert r2["legal_plane_indices"] == [0, 1]
    assert game.phase == "move"

    m2 = game.move_plane("bot", 0)
    assert m2["launched"] is True
    assert m2["to_pos"] == 20
    assert m2["bonus_roll"] is True
    assert game.turn == "bot"
    assert game.phase == "roll"

    # Second 6 moves bot plane 0 (progress 0 -> 6, jump +4 -> 10 => pos 30)
    game.roll("bot", value=6)
    m3 = game.move_plane("bot", 0)
    assert m3["jumped"] is True
    assert m3["to_pos"] == 30
    assert game.turn == "bot"

    # Third consecutive 6 forfeits turn cleanly!
    r4 = game.roll("bot", value=6)
    assert r4["three_sixes_forfeit"] is True
    assert r4["auto_passed"] is True
    assert game.turn == "human"
    assert game.consecutive_sixes == 0


def test_jump_shortcut_chain_and_opponent_bump() -> None:
    # Human plane 0 at pos 8; rolling 2 lands on 10 (jump tile -> +4 -> 14 shortcut tile -> +12 -> 26!)
    # Put Bot plane 0 at pos 26 to verify bump back to hangar!
    game = LudoGame(
        human_planes=[8, -1],
        bot_planes=[26, -1],
        first_actor="human",
    )
    game.roll("human", value=2)
    ev = game.move_plane("human", 0)

    assert ev["jumped"] is True
    assert ev["shortcut"] is True
    assert ev["to_pos"] == 26
    assert ev["bumped"] == [0]
    assert game.human_planes[0] == 26
    assert game.bot_planes[0] == HANGAR_POS


def test_bot_symmetric_shortcut_and_wraparound_to_runway() -> None:
    # Bot plane 0 at global pos 31 (progress 11); rolling 3 lands on global 34 (progress 14 = Bot shortcut -> global 6!)
    game = LudoGame(
        human_planes=[-1, -1],
        bot_planes=[31, 18],  # plane 1 at global 18 (progress 38)
        first_actor="bot",
    )
    game.roll("bot", value=3)
    ev1 = game.move_plane("bot", 0)
    assert ev1["shortcut"] is True
    assert ev1["to_pos"] == 6

    # Human passes -> Bot rolls 4 on plane 1 (progress 38 + 4 = 42, enters runway!)
    game.roll("human", value=2)
    game.roll("bot", value=4)
    ev2 = game.move_plane("bot", 1)
    assert ev2["to_pos"] == 42
    assert game.bot_planes[1] == 42


def test_exact_finish_bounce_back_and_victory() -> None:
    game = LudoGame(
        human_planes=[43, 45],
        bot_planes=[10, 12],
        first_actor="human",
    )
    # Roll 5 from 43 -> raw 48 -> bounces back 3 from 45 -> 42!
    game.roll("human", value=5)
    ev1 = game.move_plane("human", 0)
    assert ev1["bounced"] is True
    assert ev1["to_pos"] == 42
    assert game.finished is False

    # Bot takes a turn, then human rolls exact 3 from 42 -> 45 -> VICTORY!
    game.roll("bot", value=1)
    game.move_plane("bot", 0)
    game.roll("human", value=3)
    ev2 = game.move_plane("human", 0)
    assert ev2["finished_plane"] is True
    assert ev2["to_pos"] == FINISH_POS
    assert ev2["finished"] is True
    assert ev2["winner"] == "human"
    assert game.finished is True
    assert game.winner == "human"


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_bot_ai_prefers_finishing_and_completes_full_match(difficulty: str) -> None:
    # Given choice between finishing plane 0 (43 + 2 = 45) vs moving plane 1 (20 + 2 = 22),
    # normal and hard MUST pick plane 0!
    g = LudoGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        human_planes=[5, 6],
        bot_planes=[43, 20],
        first_actor="bot",
    )
    g.roll("bot", value=2)
    chosen = g.choose_bot_plane(seed=7)
    assert chosen in g.legal_plane_indices
    if difficulty != "easy":
        assert chosen == 0

    # Full match simulation finishes cleanly without error
    sim = LudoGame(difficulty=difficulty, planes_per_side=2, first_actor="human")  # type: ignore[arg-type]
    turns = 0
    while not sim.finished and turns < 600:
        turns += 1
        actor = sim.turn
        r = sim.roll(actor)
        if not r["auto_passed"]:
            if actor == "bot":
                idx = sim.choose_bot_plane(seed=turns)
            else:
                idx = sim.legal_plane_indices[0]
            sim.move_plane(actor, idx)
    assert sim.finished is True
    assert sim.winner in {"human", "bot"}


def test_snapshot_shape_and_resign() -> None:
    game = LudoGame(planes_per_side=3)
    snap = game.snapshot()
    assert snap["kind"] == "ludo"
    assert snap["planes_per_side"] == 3
    assert snap["jump_interval"] == 4
    assert snap["shortcut_tiles"]["human"] == {"from": 14, "to": 26}
    assert snap["shortcut_tiles"]["bot"] == {"from": 34, "to": 6}
    assert game.public_snapshot() == snap

    game.resign_human()
    assert game.finished is True
    assert game.winner == "bot"
