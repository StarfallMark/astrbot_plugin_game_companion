from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from astrbot_plugin_game_companion.codenames_duet import (
    AGENTS_TOTAL,
    BOARD_COUNT,
    SHARED_AGENTS,
    SIDE_AGENTS_TOTAL,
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


def test_dual_keycard_distribution_and_strict_asymmetric_privacy() -> None:
    game = CodenamesDuetGame(max_turns=9, first_role="human_guess")
    assert len(game.cards) == BOARD_COUNT
    shared = [c for c in game.cards if c.human_key_role == "agent" and c.bot_key_role == "agent"]
    human_only = [c for c in game.cards if c.human_key_role == "agent" and c.bot_key_role != "agent"]
    bot_only = [c for c in game.cards if c.bot_key_role == "agent" and c.human_key_role != "agent"]
    human_assassins = [c for c in game.cards if c.human_key_role == "assassin"]
    bot_assassins = [c for c in game.cards if c.bot_key_role == "assassin"]

    assert len(shared) == SHARED_AGENTS == 2
    assert len(human_only) == 3
    assert len(bot_only) == 3
    assert game.human_key_agents_total == SIDE_AGENTS_TOTAL == 5
    assert game.bot_key_agents_total == SIDE_AGENTS_TOTAL == 5
    assert game.agents_total == AGENTS_TOTAL == 8
    assert len(human_assassins) == 1
    assert len(bot_assassins) == 1
    assert human_assassins[0].index != bot_assassins[0].index
    assert game.active_clue is not None

    # On human_guess:
    # - role & key_role & bot_key_role are strictly "hidden" for BOTH player and spectator!
    # - human_key_role shows ONLY player's own 5 agents + 1 human-key assassin to player (NEVER bot_key!),
    #   and strictly "hidden" to spectator!
    p_snap = game.snapshot(viewer_is_player=True)
    s_snap = game.snapshot(viewer_is_player=False)
    assert p_snap["dual_keycard"] is True
    assert p_snap["human_key_agents_total"] == 5
    assert p_snap["bot_key_agents_total"] == 5
    assert all(c["role"] == "hidden" for c in p_snap["cards"])
    assert all(c["key_role"] == "hidden" for c in p_snap["cards"])
    assert all(c["bot_key_role"] == "hidden" for c in p_snap["cards"])
    assert sum(1 for c in p_snap["cards"] if c["human_key_role"] == "agent") == 5
    assert sum(1 for c in p_snap["cards"] if c["human_key_role"] == "assassin") == 1
    # Bot-only agents & bot assassin MUST look like bystanders on human_key_role!
    for card in bot_only + bot_assassins:
        assert p_snap["cards"][card.index]["human_key_role"] == "bystander"
        assert p_snap["cards"][card.index]["bot_key_role"] == "hidden"

    assert all(c["role"] == "hidden" for c in s_snap["cards"])
    assert all(c["key_role"] == "hidden" for c in s_snap["cards"])
    assert all(c["human_key_role"] == "hidden" for c in s_snap["cards"])
    assert all(c["bot_key_role"] == "hidden" for c in s_snap["cards"])

    # End turn -> transitions to bot_guess!
    game.end_turn()
    assert game.turn_role == "bot_guess"
    assert game.turns_left == 8

    # On bot_guess: player sees ONLY their own 5-agent + 1-assassin human_key via key_role;
    # bot_key_role MUST STILL be 100% hidden! Spectator STILL sees all "hidden"!
    player_snap = game.snapshot(viewer_is_player=True)
    spectator_snap = game.snapshot(viewer_is_player=False)
    assert all(c["role"] == "hidden" for c in player_snap["cards"])
    assert all(c["bot_key_role"] == "hidden" for c in player_snap["cards"])
    assert sum(1 for c in player_snap["cards"] if c["key_role"] == "agent") == 5
    assert sum(1 for c in player_snap["cards"] if c["key_role"] == "assassin") == 1
    for card in bot_only + bot_assassins:
        assert player_snap["cards"][card.index]["key_role"] == "bystander"

    assert all(c["key_role"] == "hidden" for c in spectator_snap["cards"])
    assert all(c["human_key_role"] == "hidden" for c in spectator_snap["cards"])
    assert all(c["bot_key_role"] == "hidden" for c in spectator_snap["cards"])
    assert all(c["role"] == "hidden" for c in spectator_snap["cards"])


def test_bystander_miss_never_soft_locks_other_sides_agent_and_blocks_reclick() -> None:
    game = CodenamesDuetGame(max_turns=9, first_role="human_guess")

    # 1. Human clicks a human-only agent during human_guess -> bystander on bot_key!
    human_only = next(
        c for c in game.cards if c.human_key_role == "agent" and c.bot_key_role == "bystander"
    )
    ev_h = game.guess_card(human_only.index)
    assert ev_h["role"] == "bystander"
    assert ev_h["turn_ended"] is True
    assert ev_h["seq"] == 1
    assert human_only.revealed is False
    assert human_only.missed_by_human is True
    assert human_only.missed_by_bot is False
    assert game.turn_role == "bot_guess"

    # Now on bot_guess, Bot CAN STILL guess that exact card and reveal it as an agent!
    game.give_clue("搭档测试", 2)
    assert human_only.index in game.unrevealed_public_words()
    ev_b_hit = game.apply_bot_guess(human_only.index)
    assert ev_b_hit["role"] == "agent"
    assert human_only.revealed is True
    assert game.agents_found == 1
    assert game.human_key_agents_found == 1
    assert game.bot_key_agents_found == 0

    # 2. Bot clicks a bot-only agent during bot_guess -> bystander on human_key!
    bot_only = next(
        c for c in game.cards if c.bot_key_role == "agent" and c.human_key_role == "bystander"
    )
    ev_b_miss = game.apply_bot_guess(bot_only.index)
    assert ev_b_miss["role"] == "bystander"
    assert ev_b_miss["turn_ended"] is True
    assert bot_only.revealed is False
    assert bot_only.missed_by_bot is True
    assert bot_only.missed_by_human is False
    assert game.turn_role == "human_guess"
    # Excluded from Bot's future guessable word pool, but STILL clickable by Human!
    assert bot_only.index not in game.unrevealed_public_words(for_actor="bot")
    assert bot_only.index in game.unrevealed_public_words(for_actor="human")

    ev_h_hit = game.guess_card(bot_only.index)
    assert ev_h_hit["role"] == "agent"
    assert bot_only.revealed is True
    assert game.agents_found == 2
    assert game.bot_key_agents_found == 1

    # 3. Re-clicking a pure bystander already missed by Human is rejected
    pure_bystander = next(
        c
        for c in game.cards
        if not c.revealed
        and c.human_key_role == "bystander"
        and c.bot_key_role == "bystander"
    )
    game.guess_card(pure_bystander.index)
    assert pure_bystander.missed_by_human is True
    assert game.turn_role == "bot_guess"
    game.give_clue("继续测试", 1)
    game.finish_bot_turn()
    assert game.turn_role == "human_guess"
    with pytest.raises(ValueError, match="重复"):
        game.guess_card(pure_bystander.index)


def test_coop_victory_side_exhaustion_auto_skip_assassins_and_clue_legality() -> None:
    # 1. Co-op victory finding all 5 bot_key agents first -> auto-skips to bot_guess for remaining 3!
    game = CodenamesDuetGame(max_turns=9, first_role="human_guess")
    bot_key_agents = [c.index for c in game.cards if c.bot_key_role == "agent"]
    for idx in bot_key_agents:
        if game.turn_role != "human_guess":
            game.give_clue("过渡暗号", 1)
            game.finish_bot_turn()
        game.guess_card(idx)

    assert game.bot_key_agents_found == 5
    assert game.bot_key_agents_remaining == 0
    assert game.human_key_agents_remaining == 3
    assert game.finished is False
    # Automatically handed off to bot_guess because bot_key has 0 agents remaining!
    assert game.turn_role == "bot_guess"

    # Even if Bot ends turn early with 0 bot_key agents left, turn STAYS on bot_guess!
    remaining_human_agents = [
        c.index for c in game.cards if not c.revealed and c.human_key_role == "agent"
    ]
    assert len(remaining_human_agents) == 3
    game.give_clue("一轮测试", 1)
    game.apply_bot_guess(remaining_human_agents[0])
    assert game.finished is False
    assert game.turn_role == "bot_guess"

    game.give_clue("终局暗号", 2)
    game.apply_bot_guess(remaining_human_agents[1])
    game.apply_bot_guess(remaining_human_agents[2])

    assert game.finished is True
    assert game.coop_won is True
    assert game.winner == "team"
    assert game.agents_found == 8
    assert game.human_key_agents_found == 5
    assert game.bot_key_agents_found == 5
    # Full dual keymap revealed on finish
    fin = game.snapshot(viewer_is_player=False)
    assert all(c["role"] != "hidden" for c in fin["cards"])
    assert all(c["human_key_role"] != "hidden" for c in fin["cards"])
    assert all(c["bot_key_role"] != "hidden" for c in fin["cards"])

    # 2. Bot-key assassin triggers immediate defeat when Human guesses it
    game2 = CodenamesDuetGame(max_turns=9, first_role="human_guess")
    bot_assassin_idx = next(c.index for c in game2.cards if c.bot_key_role == "assassin")
    ev2 = game2.guess_card(bot_assassin_idx)
    assert ev2["role"] == "assassin"
    assert game2.finished is True
    assert game2.coop_won is False
    assert game2.winner == "failed"

    # 3. Human-key assassin triggers immediate defeat when Bot guesses it
    game3 = CodenamesDuetGame(max_turns=9, first_role="bot_guess")
    human_assassin_idx = next(c.index for c in game3.cards if c.human_key_role == "assassin")
    game3.give_clue("风险测试", 1)
    ev3 = game3.apply_bot_guess(human_assassin_idx)
    assert ev3["role"] == "assassin"
    assert game3.finished is True
    assert game3.coop_won is False
    assert game3.winner == "failed"

    # 4. Illegal clue matching an unrevealed board word is rejected
    game4 = CodenamesDuetGame(max_turns=9, first_role="bot_guess")
    unrevealed_word = next(c.word for c in game4.cards if not c.revealed)
    with pytest.raises(ValueError, match="包含"):
        game4.give_clue(unrevealed_word, 1)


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
    # Verify clue_prompt targets strictly bot_key_role (not human_only agents!)
    bot_assassin_word = next(c.word for c in game.cards if c.bot_key_role == "assassin")
    human_only_word = next(
        c.word for c in game.cards if c.human_key_role == "agent" and c.bot_key_role == "bystander"
    )
    assert bot_assassin_word in user_c
    assert human_only_word in user_c.split("路人词")[1]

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
            confidence=0.82 if call_num == 1 else 0.15,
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
    assert len(picks) == 1
    serialized_state = json.dumps(captured_states, ensure_ascii=False)
    assert "assassin" not in serialized_state
    assert "bystander" not in serialized_state
    assert "key_role" not in serialized_state
    assert "bot_key_role" not in serialized_state

    with pytest.raises(DecisionUnavailableError):
        await choose_bot_guesses_with_decision(
            game,
            clue="光影",
            count=2,
            decision_client=SimpleNamespace(is_configured=lambda: False, choose=fake_choose),
        )
