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


def test_choreography_last_turn_events_live_bot_preview_and_intent_detail() -> None:
    game = BossRaidGame(difficulty="normal")
    game.boss_intent = {"kind": "attack_human", "label": "暗雾重拳", "value": 10, "target": "human"}
    game.human_hp = 22
    game.human_block = 0
    game.boss_block = 4
    game.hand = [
        CARD_CATALOG["jade_ward"],
        CARD_CATALOG["gale_combo"],
    ]

    # Live preview initially sees unblocked lethal pressure -> Bot plans 翡翠守护!
    snap0 = game.snapshot()
    assert snap0["bond_max"] == BOND_MAX
    assert snap0["synergy_ready"] is False
    assert snap0["bot_preview"]["skill"] == "翡翠守护"
    assert snap0["intent_detail"]["human_incoming"] == 10
    assert snap0["intent_detail"]["human_unblocked"] == 10
    assert snap0["event_seq"] == 0

    # Play jade_ward (+7 block to human) -> human_unblocked drops to 3, Bot preview shifts dynamically!
    ev1 = game.play_card(0, target="human")
    assert ev1["seq"] == 1
    assert "护盾" in ev1["summary"]
    snap1 = game.snapshot()
    assert snap1["event_seq"] == 1
    assert snap1["intent_detail"]["human_unblocked"] == 3
    assert snap1["bot_preview"]["skill"] != "翡翠守护"

    # Play 2-hit gale_combo against boss with 4 block -> breaks shield and logs hits=[6, 6]
    ev2 = game.play_card(0, target="boss")
    assert ev2["hits"] == [6, 6]
    assert ev2["block_absorbed"] == 4
    assert ev2["shield_broken"] is True
    snap2 = game.snapshot()
    assert snap2["event_seq"] == 2
    assert snap2["last_turn_events"][0]["step"] == "human_card"
    assert snap2["last_turn_events"][0]["shield_broken"] is True

    # End turn -> choreography has beat 0 (bot_skill) and beat 1 (boss_action),
    # with state_after captured BEFORE next-turn block reset!
    end_res = game.end_turn()
    assert end_res["seq"] == 3
    snap3 = game.snapshot()
    assert snap3["event_seq"] == 3
    beats = snap3["last_turn_events"]
    assert len(beats) == 2
    assert beats[0]["step"] == "bot_skill"
    assert beats[1]["step"] == "boss_action"
    assert beats[1]["human_blocked"] == 7
    assert beats[1]["human_hp_damage"] == 3
    assert beats[1]["human_shield_broken"] is True
    assert beats[1]["state_after"]["human_hp"] == 19
    assert snap3["human"]["block"] == 0
    assert all(item.get("summary") for item in snap3["history"])

    # Bond gauge full -> synergy_ready=True and bot_preview shows ultimate!
    game.bond_gauge = BOND_MAX
    snap_ult = game.snapshot()
    assert snap_ult["synergy_ready"] is True
    assert snap_ult["bot_preview"]["kind"] == "ultimate"
    assert snap_ult["bot_preview"]["bond_ready"] is True
    ult_res = game.end_turn()
    assert ult_res["events"][0]["step"] == "bot_ultimate"
    assert ult_res["events"][0]["bond_unleashed"] is True
