from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from astrbot_plugin_game_companion.codenames_duet import (
    AGENTS_TOTAL,
    BOARD_COUNT,
    WORD_BANK,
    CodenamesDuetGame,
)
from astrbot_plugin_game_companion.codenames_duet_ai import (
    choose_bot_guesses_with_decision,
    clue_prompt,
    deterministic_bot_guess_indices,
    guess_prompt,
    parse_clue_response,
    parse_guess_response,
)
from astrbot_plugin_game_companion.decision_client import (
    DecisionUnavailableError,
    NormalizedDecisionAnswer,
)


def test_word_bank_has_200_plus_unique_tagged_chinese_words() -> None:
    assert len(WORD_BANK) >= 200
    words = [entry.word for entry in WORD_BANK]
    assert len(set(words)) == len(words), "Duplicate word in WORD_BANK"
    for entry in WORD_BANK:
        assert 1 <= len(entry.word) <= 6
        assert len(entry.tags) >= 2


def test_board_distribution_and_strict_asymmetric_privacy() -> None:
    game = CodenamesDuetGame(max_turns=9, first_role="human_guess")
    assert len(game.cards) == BOARD_COUNT
    roles = [c.role for c in game.cards]
    assert roles.count("agent") == AGENTS_TOTAL
    assert roles.count("assassin") == 1
    assert roles.count("bystander") == 7
    assert game.active_clue is not None

    # On human_guess: BOTH player and spectator see strictly "hidden" for unrevealed cards!
    for viewer_is_player in (True, False):
        snap = game.snapshot(viewer_is_player=viewer_is_player)
        assert snap["kind"] == "codenames_duet"
        assert snap["turn_role"] == "human_guess"
        assert all(c["role"] == "hidden" for c in snap["cards"])
        assert all(c["key_role"] == "hidden" for c in snap["cards"])

    # End turn -> transitions to bot_guess!
    game.end_turn()
    assert game.turn_role == "bot_guess"
    assert game.turns_left == 8

    # On bot_guess: player sees key_role (spymaster), spectator STILL sees "hidden"!
    player_snap = game.snapshot(viewer_is_player=True)
    spectator_snap = game.snapshot(viewer_is_player=False)
    assert all(c["role"] == "hidden" for c in player_snap["cards"])
    assert sum(1 for c in player_snap["cards"] if c["key_role"] == "agent") == 8
    assert sum(1 for c in player_snap["cards"] if c["key_role"] == "assassin") == 1
    assert all(c["key_role"] == "hidden" for c in spectator_snap["cards"])
    assert all(c["role"] == "hidden" for c in spectator_snap["cards"])


def test_coop_victory_assassin_defeat_bystander_and_clue_legality() -> None:
    # 1. Co-op victory by finding all 8 agents
    game = CodenamesDuetGame(max_turns=9, first_role="human_guess")
    agent_indices = [c.index for c in game.cards if c.role == "agent"]
    for idx in agent_indices:
        if game.finished:
            break
        if game.turn_role == "bot_guess":
            rem = game.agents_total - game.agents_found
            game.give_clue("神秘暗号", min(2, rem))
            game.apply_bot_guess(idx)
            if not game.finished and game.turn_role == "bot_guess":
                game.finish_bot_turn()
        else:
            game.guess_card(idx)

    assert game.finished is True
    assert game.coop_won is True
    assert game.winner == "team"
    assert game.agents_found == 8
    # Full keymap revealed on finish
    fin = game.snapshot(viewer_is_player=False)
    assert all(c["role"] != "hidden" for c in fin["cards"])

    # 2. Assassin triggers immediate defeat
    game2 = CodenamesDuetGame(max_turns=9, first_role="human_guess")
    assassin_idx = next(c.index for c in game2.cards if c.role == "assassin")
    ev = game2.guess_card(assassin_idx)
    assert ev["role"] == "assassin"
    assert game2.finished is True
    assert game2.coop_won is False
    assert game2.winner == "failed"

    # 3. Bystander immediately ends human_guess turn -> bot_guess
    game3 = CodenamesDuetGame(max_turns=9, first_role="human_guess")
    bystander_idx = next(c.index for c in game3.cards if c.role == "bystander")
    ev3 = game3.guess_card(bystander_idx)
    assert ev3["role"] == "bystander"
    assert ev3["turn_ended"] is True
    assert game3.turn_role == "bot_guess"
    assert game3.turns_left == 8

    # 4. Illegal clue matching an unrevealed board word is rejected
    unrevealed_word = next(c.word for c in game3.cards if not c.revealed)
    with pytest.raises(ValueError, match="包含"):
        game3.give_clue(unrevealed_word, 1)


def test_turn_exhaustion_ends_in_defeat() -> None:
    game = CodenamesDuetGame(max_turns=6, first_role="human_guess")
    while not game.finished:
        if game.turn_role == "human_guess":
            game.end_turn()
        else:
            game.give_clue("星际测试", 1)
            game.finish_bot_turn()
    assert game.turns_left == 0
    assert game.finished is True
    assert game.coop_won is False
    assert game.winner == "failed"


@pytest.mark.asyncio
async def test_ai_prompts_privacy_and_decision_client_integration() -> None:
    game = CodenamesDuetGame(max_turns=9, first_role="human_guess")
    sys_c, user_c = clue_prompt(game, persona_hint="温柔机智")
    assert "杀手词" in user_c
    assert "JSON" in sys_c

    # Illegal LLM clue echoing a board word falls back cleanly to legal deterministic clue
    board_word = game.cards[0].word
    fallback_word, fallback_count = parse_clue_response(
        json.dumps({"word": board_word, "count": 2}, ensure_ascii=False), game
    )
    assert game.is_legal_clue(fallback_word)
    assert 1 <= fallback_count <= 4

    # Switch to bot_guess -> guess_prompt MUST NOT leak any hidden role labels!
    game.end_turn()
    sys_g, user_g = guess_prompt(game, clue="光影", count=2)
    assert "agent" not in user_g.lower()
    assert "assassin" not in user_g.lower()
    assert "bystander" not in user_g.lower()
    assert "杀手" not in user_g
    assert "特工" not in user_g
    assert "不可信" in sys_g

    # Parse guess response + deterministic fallback
    parsed = parse_guess_response('{"indices":[1, 99, 2, 1]}', game, clue="光影", max_picks=2)
    assert parsed == [1, 2]
    det = deterministic_bot_guess_indices(game, clue="光影", count=2)
    assert len(det) == 2
    assert len(set(det)) == 2

    # DecisionClient.choose receives ONLY public words (zero keymap!) & stops early on low confidence
    captured_states: list[dict[str, object]] = []
    call_num = 0

    async def fake_choose(instructions, options, *, state=None):
        nonlocal call_num
        call_num += 1
        captured_states.append({"options": options, "state": state})
        first_key = next(iter(options))
        return NormalizedDecisionAnswer(
            kind="choice",
            value=first_key,
            confidence=0.82 if call_num == 1 else 0.15,  # Step 2 low confidence -> cautious stop!
            probability=0.82 if call_num == 1 else 0.15,
            probabilities={first_key: 0.82 if call_num == 1 else 0.15},
        )

    fake_decision = SimpleNamespace(
        is_configured=lambda: True,
        choose=fake_choose,
    )
    picks = await choose_bot_guesses_with_decision(
        game,
        clue="光影",
        count=3,
        decision_client=fake_decision,
        confidence_threshold=0.25,
    )
    # Stopped cautiously after pick #1 because pick #2 confidence was 0.15 < 0.25!
    assert len(picks) == 1
    serialized_state = json.dumps(captured_states, ensure_ascii=False)
    assert "assassin" not in serialized_state
    assert "bystander" not in serialized_state
    assert "key_role" not in serialized_state

    # Unconfigured DecisionClient raises DecisionUnavailableError for clean Main-LLM fallback
    with pytest.raises(DecisionUnavailableError):
        await choose_bot_guesses_with_decision(
            game,
            clue="光影",
            count=2,
            decision_client=SimpleNamespace(is_configured=lambda: False, choose=fake_choose),
        )
