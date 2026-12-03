from __future__ import annotations

import pytest

from astrbot_plugin_game_companion.boss_raid import (
    BOND_MAX,
    CARD_CATALOG,
    HERO_MAX_HP,
    TOTAL_STAGES,
    BossRaidGame,
)


def test_initial_state_boss_stage_and_hand_draw() -> None:
    game = BossRaidGame(difficulty="normal")

    assert game.stage == 1
    assert game.boss_name == "迷雾傀儡"
    assert game.boss_hp == 36 and game.boss_max_hp == 36
    assert game.human_hp == HERO_MAX_HP
    assert game.bot_hp == HERO_MAX_HP
    assert game.human_energy == 3
    assert len(game.hand) == 4
    assert game.finished is False
    assert game.coop_won is False
    assert game.winner == ""
    assert game.draw is False

    easy = BossRaidGame(difficulty="easy")
    hard = BossRaidGame(difficulty="hard")
    assert easy.boss_max_hp < game.boss_max_hp < hard.boss_max_hp


def test_playing_cards_vulnerable_multiplier_energy_and_ally_block() -> None:
    game = BossRaidGame(difficulty="normal")
    game.hand = [
        CARD_CATALOG["armor_break"],
        CARD_CATALOG["star_slash"],
        CARD_CATALOG["jade_ward"],
        CARD_CATALOG["spirit_charge"],
    ]

    # Play armor_break (4 dmg + 2 vulnerable, cost 1)
    ev1 = game.play_card(0, target="boss")
    assert ev1["damage"] == 4
    assert game.boss_vulnerable == 2
    assert game.human_energy == 2

    # Play star_slash against vulnerable boss (7 + 3 = 10 dmg, cost 1)
    ev2 = game.play_card(0, target="boss")
    assert ev2["damage"] == 10
    assert game.boss_hp == 36 - 14
    assert game.human_energy == 1

    # Play jade_ward targeting bot (+7 block to bot, cost 1)
    ev3 = game.play_card(0, target="bot")
    assert ev3["target"] == "bot"
    assert game.bot_block == 7
    assert game.human_energy == 0

    # Out of energy -> rejected
    with pytest.raises(ValueError, match="能量不足"):
        game.play_card(0)


def test_bond_gauge_unleashes_ultimate_synergy_and_bot_shields_target() -> None:
    game = BossRaidGame(difficulty="normal")
    game.bond_gauge = BOND_MAX
    game.human_hp = 20
    game.bot_hp = 20
    hp_before = game.boss_hp

    res = game.end_turn()
    assert res["bot_action"]["bond_unleashed"] is True
    assert res["bot_action"]["damage"] == 18
    assert game.bond_gauge == 0
    assert game.boss_hp == hp_before - 18

    # When Boss targets low-HP human, Bot shields Human!
    g2 = BossRaidGame(difficulty="normal")
    g2.human_hp = 15
    g2.human_block = 0
    g2.boss_intent = {"kind": "attack_human", "label": "重拳", "value": 10, "target": "human"}
    r2 = g2.end_turn()
    assert r2["bot_action"]["skill"] == "翡翠守护"
    # Human gained 9 block vs 10 dmg -> only 1 HP lost!
    assert g2.human_hp == 14


def test_stage_progression_three_boss_victory_and_defeat() -> None:
    game = BossRaidGame(difficulty="normal")
    game.human_hp = 20
    game.bot_hp = 20

    # Defeat Stage 1 -> advances to Stage 2 (曜石巨像) & heals +6 HP
    game.boss_hp = 5
    game.hand = [CARD_CATALOG["star_slash"]]
    ev1 = game.play_card(0)
    assert ev1["stage_cleared"] is True
    assert game.stage == 2
    assert game.boss_name == "曜石巨像"
    assert game.human_hp == 26
    assert game.bot_hp == 26
    assert game.finished is False

    # Defeat Stage 2 -> advances to Stage 3 (星穹古龙)
    game.boss_hp = 5
    game.hand = [CARD_CATALOG["star_slash"]]
    ev2 = game.play_card(0)
    assert ev2["stage_cleared"] is True
    assert game.stage == TOTAL_STAGES == 3
    assert game.boss_name == "星穹古龙"

    # Defeat Stage 3 -> CO-OP TEAM VICTORY!
    game.boss_hp = 5
    game.hand = [CARD_CATALOG["star_slash"]]
    ev3 = game.play_card(0)
    assert ev3["finished"] is True
    assert ev3["coop_won"] is True
    assert ev3["winner"] == "team"
    assert game.finished is True

    # Defeat when an ally HP hits 0
    lose = BossRaidGame(difficulty="normal")
    lose.human_hp = 2
    lose.human_block = 0
    lose.boss_intent = {"kind": "charge_burst", "label": "终焉", "value": 25, "target": "human"}
    lose.end_turn()
    assert lose.finished is True
    assert lose.coop_won is False
    assert lose.winner == "failed"


def test_snapshot_shape_and_resign() -> None:
    game = BossRaidGame(difficulty="normal")
    snap = game.snapshot()
    assert snap["kind"] == "boss_raid"
    assert snap["total_stages"] == 3
    assert set(snap["boss"].keys()) == {"name", "hp", "max_hp", "block", "vulnerable", "intent"}
    assert set(snap["human"].keys()) == {"hp", "max_hp", "block", "energy", "max_energy"}
    assert set(snap["bot"].keys()) == {"hp", "max_hp", "block"}
    assert game.public_snapshot() == snap

    game.resign_human()
    assert game.finished is True
    assert game.coop_won is False
    assert game.winner == "failed"
