from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from astrbot_plugin_game_companion.blackjack import BlackjackCard, BlackjackGame
from astrbot_plugin_game_companion.games_v20.base import V20_ALL_GAMES
from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.room_manager import RoomManager


def make_plugin() -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.config = {}
    plugin.manager = RoomManager()
    plugin.blackjack_max_players = 1
    plugin.xiangqi_engine = SimpleNamespace(
        allow_download=True,
        auto_download=False,
    )
    plugin._settings_lock = asyncio.Lock()
    return plugin


def test_settings_snapshot_contains_every_game_and_editable_values() -> None:
    plugin = make_plugin()

    snapshot = plugin._game_settings_snapshot()

    games = {item["game_type"]: item for item in snapshot["games"]}
    assert set(games) == {
        "gomoku",
        "xiangqi",
        "tictactoe",
        "othello",
        "connect4",
        "liars_dice",
        "battleship",
        "mastermind",
        "twenty_questions",
        "fate_roulette",
        "ludo",
        "liars_bar",
        "old_maid",
        "custom_board",
        "truth_or_dare",
        "hanabi",
        "bomb_defusal",
        "boss_raid",
        "coop_minesweeper",
        "codenames_duet",
        "the_mind",
        "laser_chess",
        "azul",
        "chain_reaction",
        "tsuro",
        "peggle",
        "turtle_soup",
        "pig_dice",
        "draw_guess",
        "blackjack",
        "werewolf",
        "avalon",
        "undercover",
        "uno",
        "draw_relay",
        "texas_holdem",
        "chess",
        "go",
        "hive",
        "game_2048",
        "doudizhu",
        "mahjong",
        "splendor",
        "love_letter",
        "da_vinci_code",
        "exploding_kittens",
        "wavelength",
        "micro_mystery",
        "planet_merge",
        "word_connections",
        "starlight_echo",
        "starlight_rhythm",
        "spire_climb",
        "starlight_auction",
        "mini_monopoly",
        "starlight_settlers",
        "auto_battler",
        "starlight_chase",
        "blokus",
        "carcassonne",
        "starlight_court",
        "mini_trpg",
        *V20_ALL_GAMES,
    }
    assert len(games) == 94
    assert all(item["enabled"] is True for item in games.values())
    pig_fields = {item["key"]: item for item in games["pig_dice"]["fields"]}
    assert pig_fields["target_score"]["value"] == 50
    assert pig_fields["target_score"]["minimum"] == 20
    blackjack_fields = {
        item["key"]: item for item in games["blackjack"]["fields"]
    }
    assert blackjack_fields["max_players"]["value"] == 1
    assert blackjack_fields["max_players"]["maximum"] == 6
    liars_fields = {item["key"]: item for item in games["liars_dice"]["fields"]}
    assert liars_fields["starting_dice"]["value"] == 5
    assert liars_fields["ones_wild"]["value"] is True
    tq_fields = {item["key"]: item for item in games["twenty_questions"]["fields"]}
    assert tq_fields["max_questions"]["value"] == 20
    assert tq_fields["max_hints"]["value"] == 3
    fr_fields = {item["key"]: item for item in games["fate_roulette"]["fields"]}
    assert fr_fields["starting_hp"]["value"] == 4
    ludo_fields = {item["key"]: item for item in games["ludo"]["fields"]}
    assert ludo_fields["planes_per_side"]["value"] == 2
    tod_fields = {item["key"]: item for item in games["truth_or_dare"]["fields"]}
    assert tod_fields["default_tier"]["value"] == "chill"
    bomb_fields = {item["key"]: item for item in games["bomb_defusal"]["fields"]}
    assert bomb_fields["time_limit_seconds"]["value"] == 300
    duet_fields = {item["key"]: item for item in games["codenames_duet"]["fields"]}
    assert duet_fields["max_turns"]["value"] == 9
    mind_fields = {item["key"]: item for item in games["the_mind"]["fields"]}
    assert mind_fields["max_level"]["value"] == 6
    peggle_fields = {item["key"]: item for item in games["peggle"]["fields"]}
    assert peggle_fields["default_board"]["value"] == "random"
    assert peggle_fields["shots_per_side"]["value"] == 10
    ww_fields = {item["key"]: item for item in games["werewolf"]["fields"]}
    assert ww_fields["default_preset"]["value"] == "6p_fast"
    assert ww_fields["ai_speech_mode"]["value"] == "llm"
    uc_fields = {item["key"]: item for item in games["undercover"]["fields"]}
    assert uc_fields["ai_speech_mode"]["value"] == "llm"
    uno_fields = {item["key"]: item for item in games["uno"]["fields"]}
    assert uno_fields["stack_draw"]["value"] is True
    th_fields = {item["key"]: item for item in games["texas_holdem"]["fields"]}
    assert th_fields["starting_chips"]["value"] == 1000
    assert th_fields["max_hands"]["value"] == 8
    go_fields = {item["key"]: item for item in games["go"]["fields"]}
    assert go_fields["board_size"]["value"] == "9"
    mj_fields = {item["key"]: item for item in games["mahjong"]["fields"]}
    assert mj_fields["default_players"]["value"] == 2
    wl_fields = {item["key"]: item for item in games["wavelength"]["fields"]}
    assert wl_fields["target_score"]["value"] == 10
    mm_fields = {item["key"]: item for item in games["micro_mystery"]["fields"]}
    assert mm_fields["ai_interrogation"]["value"] is True


@pytest.mark.asyncio
async def test_validated_settings_persist_and_apply_without_reloading_plugin() -> None:
    plugin = make_plugin()
    changes = plugin._validated_game_settings(
        {
            "games": {
                "gomoku": {"enabled": False},
                "othello": {"enabled": False},
                "pig_dice": {"enabled": True, "target_score": 80},
                "draw_guess": {
                    "enabled": True,
                    "duration_seconds": 180,
                    "max_guesses": 7,
                    "vision_provider_id": "vision-provider",
                },
                "blackjack": {"enabled": True, "max_players": 3},
                "liars_dice": {
                    "enabled": True,
                    "starting_dice": 4,
                    "ones_wild": False,
                },
                "twenty_questions": {
                    "enabled": True,
                    "max_questions": 15,
                    "max_hints": 2,
                },
                "fate_roulette": {"enabled": True, "starting_hp": 5},
                "ludo": {"enabled": True, "planes_per_side": 3},
                "truth_or_dare": {"enabled": True, "default_tier": "sweet"},
                "bomb_defusal": {"enabled": True, "time_limit_seconds": 240},
                "codenames_duet": {"enabled": True, "max_turns": 12},
                "the_mind": {"enabled": True, "max_level": 8},
                "peggle": {
                    "enabled": True,
                    "default_board": "neon_galaxy",
                    "shots_per_side": 12,
                },
            }
        }
    )

    await plugin._persist_game_settings(plugin._game_settings_config_patch(changes))
    plugin._apply_game_settings_runtime()

    assert plugin.config["gomoku"]["enabled"] is False
    assert plugin.manager.game_enabled("gomoku") is False
    assert plugin.config["othello"]["enabled"] is False
    assert plugin.manager.game_enabled("othello") is False
    assert plugin.manager.pig_dice_target_score == 80
    assert plugin.manager.draw_guess_duration_seconds == 180
    assert plugin.manager.draw_guess_max_guesses == 7
    assert plugin.draw_guess_vision_provider_id == "vision-provider"
    assert plugin.manager.blackjack_max_players == 3
    assert plugin.manager.liars_dice_starting_dice == 4
    assert plugin.manager.liars_dice_ones_wild is False
    assert plugin.manager.twenty_questions_max_questions == 15
    assert plugin.manager.twenty_questions_max_hints == 2
    assert plugin.manager.fate_roulette_starting_hp == 5
    assert plugin.manager.ludo_planes_per_side == 3
    assert plugin.manager.truth_or_dare_default_tier == "sweet"
    assert plugin.manager.bomb_defusal_time_limit_seconds == 240
    assert plugin.manager.codenames_duet_max_turns == 12
    assert plugin.manager.the_mind_max_level == 8
    assert plugin.manager.peggle_default_board == "neon_galaxy"
    assert plugin.manager.peggle_shots_per_side == 12


@pytest.mark.asyncio
async def test_accepted_blackjack_rematch_starts_a_new_round_in_the_same_room(
    monkeypatch,
) -> None:
    plugin = make_plugin()
    plugin._generate_persona_text = AsyncMock(
        return_value='{"accept": true, "difficulty": "hard", "reply": "再来一局。"}'
    )
    original_deal = BlackjackGame.deal.__func__

    def fixed_deal(*, difficulty, player_numbers, **_kwargs):
        ranks = ["10", "6", "9", "8"]
        suits = ("♠", "♥", "♦", "♣")
        shoe = [
            BlackjackCard(rank=rank, suit=suits[index % 4])
            for index, rank in enumerate(reversed(ranks))
        ]
        return original_deal(
            BlackjackGame,
            difficulty=difficulty,
            player_numbers=player_numbers,
            shoe=shoe,
        )

    monkeypatch.setattr(BlackjackGame, "deal", staticmethod(fixed_deal))
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="blackjack",
        difficulty="normal",
    )
    visitor = await plugin.manager.join(room)
    await plugin.manager.claim_and_start(room, visitor.token, "")
    previous_game = room.game
    assert isinstance(previous_game, BlackjackGame)
    previous_game.finished = True
    room.status = "finished"

    await plugin.manager.request_rematch(room, visitor.token)
    await plugin._decide_rematch(room, visitor=visitor)

    assert room.status == "active"
    assert isinstance(room.game, BlackjackGame)
    assert room.game is not previous_game
    assert room.difficulty == "hard"


@pytest.mark.parametrize(
    "payload",
    [
        {"games": {"pig_dice": {"target_score": 19}}},
        {"games": {"draw_guess": {"max_guesses": 11}}},
        {"games": {"turtle_soup": {"content_level": "invalid"}}},
        {"games": {"liars_dice": {"starting_dice": 2}}},
        {"games": {"twenty_questions": {"max_questions": 31}}},
        {"games": {"fate_roulette": {"starting_hp": 7}}},
        {"games": {"ludo": {"planes_per_side": 5}}},
        {"games": {"truth_or_dare": {"default_tier": "nsfw"}}},
        {"games": {"bomb_defusal": {"time_limit_seconds": 60}}},
        {"games": {"codenames_duet": {"max_turns": 20}}},
        {"games": {"the_mind": {"max_level": 12}}},
        {"games": {"peggle": {"shots_per_side": 20}}},
        {"games": {"peggle": {"default_board": "unknown_board"}}},
        {"games": {"gomoku": {"enabled": "yes"}}},
        {"games": {"unknown": {"enabled": True}}},
    ],
)
def test_invalid_game_settings_are_rejected_atomically(payload: dict) -> None:
    plugin = make_plugin()

    with pytest.raises(ValueError):
        plugin._validated_game_settings(payload)

    assert plugin.config == {}


def test_gomoku_allow_playful_drag_defaults_false_and_validates() -> None:
    plugin = make_plugin()

    snapshot = plugin._game_settings_snapshot()
    gomoku = next(item for item in snapshot["games"] if item["game_type"] == "gomoku")
    fields = {item["key"]: item for item in gomoku["fields"]}
    assert fields["allow_playful_drag"]["value"] is False
    assert plugin.manager.gomoku_allow_playful_drag is False

    validated = plugin._validated_game_settings(
        {"games": {"gomoku": {"allow_playful_drag": True}}}
    )
    assert validated["gomoku.allow_playful_drag"] is True
    with pytest.raises(ValueError):
        plugin._validated_game_settings(
            {"games": {"gomoku": {"allow_playful_drag": "yes"}}}
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "raw_reply",
    ["", "   ", "{accept: true}", '{"reply": "再来一局"}', '{"accept": "true"}'],
)
async def test_malformed_rematch_decision_never_restarts_room(raw_reply: str) -> None:
    plugin = make_plugin()
    plugin._generate_persona_text = AsyncMock(return_value=raw_reply)
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )
    visitor = await plugin.manager.join(room)
    await plugin.manager.claim_and_start(room, visitor.token, "human_black")
    previous_game = room.game
    room.status = "finished"
    previous_game.winner = 1

    await plugin.manager.request_rematch(room, visitor.token)
    await plugin._decide_rematch(room, visitor=visitor)

    assert room.status != "active"
    assert room.status == "closed"
    assert room.game is previous_game
