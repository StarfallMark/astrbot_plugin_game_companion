from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.mastermind import (
    CODE_LENGTH,
    COLOR_COUNT,
    COLORS,
    MastermindGame,
    evaluate_guess,
)


@pytest.mark.parametrize(
    ("secret", "guess", "expected"),
    [
        ([0, 1, 2, 3], [0, 1, 2, 3], (4, 0)),
        ([0, 1, 2, 3], [3, 2, 1, 0], (0, 4)),
        ([0, 0, 1, 2], [0, 1, 0, 0], (1, 2)),
        ([0, 0, 1, 1], [1, 1, 0, 0], (0, 4)),
        ([0, 0, 0, 0], [0, 1, 2, 3], (1, 0)),
        ([5, 5, 4, 4], [5, 4, 5, 4], (2, 2)),
        ([0, 1, 2, 3], [4, 4, 5, 5], (0, 0)),
    ],
)
def test_evaluate_guess_handles_exact_misplaced_and_duplicates(
    secret: list[int], guess: list[int], expected: tuple[int, int]
) -> None:
    assert evaluate_guess(secret, guess) == expected


def test_difficulty_rules_and_color_metadata() -> None:
    assert len(COLORS) == COLOR_COUNT == 6
    assert CODE_LENGTH == 4

    easy = MastermindGame(difficulty="easy")
    assert easy.allow_duplicates is False
    assert easy.max_attempts == 10
    assert len(set(easy.bot_secret)) == 4

    normal = MastermindGame(difficulty="normal")
    assert normal.allow_duplicates is True
    assert normal.max_attempts == 10

    hard = MastermindGame(difficulty="hard")
    assert hard.allow_duplicates is True
    assert hard.max_attempts == 8


def test_crack_mode_win_and_loss_by_exhaustion() -> None:
    # Win path
    game = MastermindGame(difficulty="normal", mode="crack", bot_secret=[1, 3, 3, 5])
    assert game.phase == "playing"
    assert game.attempts_remaining == 10

    r1 = game.submit_human_guess([1, 2, 3, 4])
    assert r1["exact"] == 2
    assert r1["misplaced"] == 0
    assert r1["solved"] is False
    assert game.finished is False
    assert game.attempts_remaining == 9

    r2 = game.submit_human_guess([1, 3, 3, 5])
    assert r2["exact"] == 4
    assert r2["misplaced"] == 0
    assert r2["solved"] is True
    assert game.finished is True
    assert game.winner == "human"
    assert game.phase == "finished"

    # Loss path on hard (8 attempts)
    lose_game = MastermindGame(difficulty="hard", mode="crack", bot_secret=[0, 0, 0, 0])
    for _ in range(7):
        res = lose_game.submit_human_guess([5, 5, 5, 5])
        assert res["finished"] is False
    final = lose_game.submit_human_guess([5, 5, 5, 5])
    assert final["finished"] is True
    assert final["winner"] == "bot"
    assert lose_game.attempts_remaining == 0

    with pytest.raises(ValueError, match="已经结束"):
        lose_game.submit_human_guess([0, 0, 0, 0])


def test_input_validation_rejects_bad_codes() -> None:
    game = MastermindGame(difficulty="easy", mode="duel")
    assert game.phase == "setup"

    with pytest.raises(ValueError, match="不能重复"):
        game.set_human_secret([1, 1, 2, 3])
    with pytest.raises(ValueError, match="长度"):
        game.set_human_secret([0, 1, 2])
    with pytest.raises(ValueError, match="索引"):
        game.set_human_secret([0, 1, 2, 6])
    with pytest.raises(ValueError, match="索引"):
        game.set_human_secret([True, 1, 2, 3])  # type: ignore[list-item]

    # Cannot guess before setting secret in duel mode
    with pytest.raises(ValueError, match="秘密组合"):
        game.submit_human_guess([0, 1, 2, 3])

    secret = game.set_human_secret()
    assert len(secret) == 4 and len(set(secret)) == 4
    assert game.phase == "playing"


def test_privacy_invariants_in_crack_and_duel_modes() -> None:
    game = MastermindGame(
        difficulty="normal",
        mode="duel",
        bot_secret=[2, 4, 4, 1],
    )
    game.set_human_secret([0, 5, 3, 2])

    # Active player sees own secret, NEVER bot_secret
    player_snap = game.snapshot(viewer_is_player=True)
    assert player_snap["human_secret"] == [0, 5, 3, 2]
    assert player_snap["bot_secret"] == []
    assert game.public_snapshot(viewer_is_player=True) == player_snap

    # Spectator sees NEITHER secret while playing
    spec_snap = game.snapshot(viewer_is_player=False)
    assert spec_snap["human_secret"] == []
    assert spec_snap["bot_secret"] == []

    # After finishing: BOTH secrets are revealed!
    game.submit_human_guess([2, 4, 4, 1])
    end_spec = game.snapshot(viewer_is_player=False)
    assert end_spec["finished"] is True
    assert end_spec["bot_secret"] == [2, 4, 4, 1]
    assert end_spec["human_secret"] == [0, 5, 3, 2]


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_duel_bot_solver_cracks_human_secret_efficiently(difficulty: str) -> None:
    secret = [0, 2, 4, 5] if difficulty == "easy" else [2, 5, 2, 0]
    game = MastermindGame(
        difficulty=difficulty,  # type: ignore[arg-type]
        mode="duel",
        bot_secret=[1, 1, 1, 1] if difficulty != "easy" else [1, 2, 3, 4],
    )
    game.set_human_secret(secret)

    turns = 0
    while not game.finished and turns < game.max_attempts:
        turns += 1
        # Human intentionally guesses wrong so Bot gets to solve
        game.submit_human_guess([3, 3, 3, 3])
        if not game.finished:
            bot_res = game.step_bot_guess(seed=50 + turns)
            assert len(bot_res["guess"]) == 4

    assert game.finished is True
    if difficulty == "hard":
        # Hard minimax solver MUST crack any 4-peg code within 8 turns (typically <= 5)
        assert game.winner == "bot"
        assert len(game.bot_guesses) <= 6


def test_duel_mode_set_mode_and_resign() -> None:
    game = MastermindGame(difficulty="normal", mode="crack")
    switched = game.set_mode("duel")
    assert switched == {"mode": "duel", "phase": "setup"}
    game.set_human_secret([0, 1, 2, 3])

    game.submit_human_guess([5, 5, 5, 5])
    with pytest.raises(ValueError, match="切换模式"):
        game.set_mode("crack")

    game.resign_human()
    assert game.finished is True
    assert game.winner == "bot"
    assert len(game.snapshot()["bot_secret"]) == 4


def test_hard_bot_solver_cracks_diverse_secrets_reliably() -> None:
    secrets_to_crack = [
        [0, 0, 0, 0],
        [5, 5, 2, 2],
        [0, 1, 2, 3],
        [4, 4, 4, 1],
        [3, 5, 1, 5],
        [2, 0, 4, 2],
    ]
    for idx, target in enumerate(secrets_to_crack):
        game = MastermindGame(
            difficulty="hard",
            mode="duel",
            bot_secret=[5, 5, 5, 5],
            human_secret=target,
        )
        while not game.finished and len(game.bot_guesses) < game.max_attempts:
            game.step_bot_guess(seed=300 + idx * 17 + len(game.bot_guesses))
        assert game.finished is True
        assert game.winner == "bot"
        assert len(game.bot_guesses) <= 6


def test_duel_mode_ends_in_draw_when_both_exhaust_attempts() -> None:
    game = MastermindGame(
        difficulty="hard",
        mode="duel",
        bot_secret=[0, 0, 0, 0],
        human_secret=[5, 5, 5, 5],
    )
    # Manually simulate 7 wrong guesses on both sides, then 8th wrong guess -> draw
    for i in range(7):
        game.submit_human_guess([1, 1, 1, 1])
        game.bot_guesses.append(
            {"attempt": i + 1, "guess": [2, 2, 2, 2], "exact": 0, "misplaced": 0, "solved": False}
        )
    assert game.finished is False
    # 8th human guess fails -> not finished yet until bot takes 8th turn
    game.submit_human_guess([1, 1, 1, 1])
    assert game.finished is False
    # Force bot's 8th guess to also miss by picking a non-5 code if needed;
    # here check bot_guesses finishing draw when human_guesses already at 8:
    game.bot_guesses.append(
        {"attempt": 8, "guess": [3, 3, 3, 3], "exact": 0, "misplaced": 0, "solved": False}
    )
    # Verify exact draw trigger via submit_human_guess when bot already used 8 attempts
    game2 = MastermindGame(
        difficulty="hard",
        mode="duel",
        bot_secret=[0, 0, 0, 0],
        human_secret=[5, 5, 5, 5],
    )
    for i in range(8):
        game2.bot_guesses.append(
            {"attempt": i + 1, "guess": [2, 2, 2, 2], "exact": 0, "misplaced": 0, "solved": False}
        )
    for _ in range(7):
        game2.submit_human_guess([1, 1, 1, 1])
    res = game2.submit_human_guess([1, 1, 1, 1])
    assert res["finished"] is True
    assert res["draw"] is True
    assert res["winner"] is None
