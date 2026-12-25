from __future__ import annotations

import asyncio
import inspect
import math
import re
import secrets
import time
from collections.abc import Awaitable, Callable, Mapping
from typing import Any, Literal

from .auto_battler import AutoBattlerGame
from .avalon import AvalonGame
from .azul import AzulGame
from .battleship import BattleshipGame
from .blackjack import BlackjackGame
from .blokus import BlokusGame
from .bomb_defusal import BombDefusalGame
from .boss_raid import BossRaidGame
from .bot_guest import (
    BotGuestRegistry,
    BotKind,
    sanitize_bot_name,
    sanitize_bot_text,
)
from .carcassonne import CarcassonneGame
from .chain_reaction import ChainReactionGame
from .chess_game import ChessGame
from .codenames_duet import CodenamesDuetGame
from .connect4 import RED as CONNECT4_RED
from .connect4 import YELLOW as CONNECT4_YELLOW
from .connect4 import Connect4Game
from .coop_minesweeper import CoopMinesweeperGame
from .custom_board import CustomBoardGame
from .da_vinci_code import DaVinciCodeGame
from .doudizhu import DoudizhuGame
from .draw_guess import DrawGuessGame
from .draw_relay import DrawRelayGame
from .exploding_kittens import ExplodingKittensGame
from .fate_roulette import FateRouletteGame
from .game_2048 import Game2048
from .games_v20.base import (
    V20_GAME_SPECS,
    V20_SPECS_BY_TYPE,
    is_strict_int as _v20_is_strict_int,
    load_v20_game_class,
)
from .go_game import GoGame
from .gomoku import BLACK, WHITE, Difficulty, GomokuGame
from .hanabi import SUIT_LABELS as _HANABI_COLOR_LABELS
from .hanabi import HanabiGame
from .hive_game import HiveGame
from .laser_chess import LaserChessGame
from .liars_bar import LiarsBarGame
from .liars_dice import LiarsDiceGame
from .love_letter import LoveLetterGame
from .ludo import LudoGame
from .mahjong import MahjongGame
from .mastermind import MastermindGame
from .micro_mystery import MicroMysteryGame
from .mini_monopoly import MiniMonopolyGame
from .mini_trpg import MiniTrpgGame
from .models import (
    V13_DUEL_GAME_CLASSES,
    V13_GAME_CLASSES,
    V13_MULTI_GAME_CLASSES,
    V15_DUEL_GAME_CLASSES,
    V15_GAME_CLASSES,
    V15_MULTI_GAME_CLASSES,
    V20_DUEL_GAME_CLASSES,
    V20_GAME_CLASSES,
    V20_MULTI_GAME_CLASSES,
    GameRoom,
    GameType,
    MultiplayerState,
    PlayerSeat,
    RoomSource,
    SeatSwapRequest,
    TurtleSoupMode,
    Visitor,
)
from .old_maid import OldMaidGame
from .othello import BLACK as OTHELLO_BLACK
from .othello import WHITE as OTHELLO_WHITE
from .othello import OthelloGame
from .party_ai import generate_undercover_speeches, generate_werewolf_speeches
from .peggle import CONSTELLATION_IDS as PEGGLE_CONSTELLATION_IDS
from .peggle import CONSTELLATION_NAMES as PEGGLE_CONSTELLATION_NAMES
from .peggle import PeggleGame
from .pig_dice import PigDiceGame
from .pikafish import PikafishService
from .planet_merge import PlanetMergeGame
from .spire_climb import SpireClimbGame
from .splendor import SplendorGame
from .starlight_auction import StarlightAuctionGame
from .starlight_chase import StarlightChaseGame
from .starlight_court import StarlightCourtGame
from .starlight_echo import StarlightEchoGame
from .starlight_rhythm import StarlightRhythmGame
from .starlight_settlers import StarlightSettlersGame
from .stats_store import normalize_qq
from .texas_holdem import TexasHoldemGame
from .the_mind import TheMindGame
from .tictactoe import NOUGHT as TICTACTOE_NOUGHT
from .tictactoe import TicTacToeGame
from .tictactoe import X as TICTACTOE_X
from .trusted_identity import TrustedIdentity
from .truth_or_dare import (
    TodTier,
    TruthOrDareGame,
    normalize_tier as normalize_tod_tier,
)
from .tsuro import TsuroGame
from .turtle_soup import (
    SoupContentLevel,
    SoupPuzzle,
    SoupVerdict,
    TurtleSoupGame,
    clean_player_text,
)
from .twenty_questions import (
    TwentyQuestionsGame,
    TwentyQuestionsMode,
    clean_text as clean_20q_text,
    default_opening_question,
    normalize_mode as normalize_20q_mode,
)
from .undercover import CATEGORY_LABELS as UNDERCOVER_CATEGORY_LABELS
from .undercover import UndercoverGame
from .uno import UnoGame
from .wavelength import WavelengthGame
from .werewolf import WerewolfGame
from .word_connections import WordConnectionsGame
from .xiangqi import BLACK as XIANGQI_BLACK
from .xiangqi import RED as XIANGQI_RED
from .xiangqi import XiangqiGame

RoomCallback = Callable[[str, GameRoom, dict[str, Any]], Awaitable[None]]
V13LlmCallback = Callable[[GameRoom, str, str], Awaitable[str]]

SHOWSTOPPER_V9_GAMES: tuple[GameType, ...] = (
    "laser_chess",
    "azul",
    "chain_reaction",
    "tsuro",
    "peggle",
)

PARTY_V10_GAMES: tuple[GameType, ...] = (
    "werewolf",
    "avalon",
    "undercover",
    "uno",
    "draw_relay",
    "texas_holdem",
)

V13_DUEL_GAMES: tuple[GameType, ...] = (
    "chess",
    "go",
    "hive",
    "game_2048",
)

V13_MULTI_GAMES: tuple[GameType, ...] = (
    "doudizhu",
    "mahjong",
    "splendor",
    "love_letter",
    "da_vinci_code",
    "exploding_kittens",
    "wavelength",
    "micro_mystery",
)

V13_ALL_GAMES: tuple[GameType, ...] = (*V13_DUEL_GAMES, *V13_MULTI_GAMES)

V15_DUEL_GAMES: tuple[GameType, ...] = (
    "planet_merge",
    "word_connections",
    "starlight_echo",
    "starlight_rhythm",
    "spire_climb",
)

V15_MULTI_GAMES: tuple[GameType, ...] = (
    "starlight_auction",
    "mini_monopoly",
    "starlight_settlers",
    "auto_battler",
    "starlight_chase",
    "blokus",
    "carcassonne",
    "starlight_court",
    "mini_trpg",
)

V15_ALL_GAMES: tuple[GameType, ...] = (*V15_DUEL_GAMES, *V15_MULTI_GAMES)

# v0.20.0: 32 modular engines registered through ``games_v20.base.V20_GAME_SPECS``.
V20_DUEL_GAMES: tuple[GameType, ...] = tuple(  # type: ignore[assignment]
    spec.game_type for spec in V20_GAME_SPECS if spec.kind == "duel"
)
V20_MULTI_GAMES: tuple[GameType, ...] = tuple(  # type: ignore[assignment]
    spec.game_type for spec in V20_GAME_SPECS if spec.kind == "multi"
)
V20_ALL_GAMES: tuple[GameType, ...] = tuple(  # type: ignore[assignment]
    spec.game_type for spec in V20_GAME_SPECS
)
V20_GAME_LABELS: dict[str, str] = {
    spec.game_type: spec.title_zh for spec in V20_GAME_SPECS
}
# Safety caps so a misbehaving engine can never spin the event loop forever.
V20_MAX_DUEL_BOT_STEPS = 96
V20_MAX_MULTI_AI_STEPS = 128
V20_MAX_RETURNED_EVENTS = 64
# Start-option keys consumed by the room layer and never forwarded to engines.
_V20_ROOM_OPTION_KEYS: frozenset[str] = frozenset(
    {
        "action",
        "visitor_token",
        "options",
        "side",
        "board_id",
        "fill_ai",
        "target_players",
        "difficulty",
        "players",
        "seed",
    }
)

MULTIPLAYER_LOBBY_GAMES: tuple[GameType, ...] = (
    *PARTY_V10_GAMES,
    *V13_MULTI_GAMES,
    *V15_MULTI_GAMES,
    *V20_MULTI_GAMES,
)

SUPPORTED_GAMES: tuple[GameType, ...] = (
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
    *SHOWSTOPPER_V9_GAMES,
    "turtle_soup",
    "pig_dice",
    "draw_guess",
    "blackjack",
    *PARTY_V10_GAMES,
    *V13_ALL_GAMES,
    *V15_ALL_GAMES,
    *V20_ALL_GAMES,
)

COOP_V7_GAMES = (
    HanabiGame,
    BombDefusalGame,
    BossRaidGame,
    CoopMinesweeperGame,
    CodenamesDuetGame,
    TheMindGame,
)

SHOWSTOPPER_V9_GAME_CLASSES = (
    LaserChessGame,
    AzulGame,
    ChainReactionGame,
    TsuroGame,
    PeggleGame,
)

PARTY_V10_GAME_CLASSES = (
    WerewolfGame,
    AvalonGame,
    UndercoverGame,
    UnoGame,
    DrawRelayGame,
    TexasHoldemGame,
)

MULTIPLAYER_LOBBY_GAME_CLASSES = (
    *PARTY_V10_GAME_CLASSES,
    *V13_MULTI_GAME_CLASSES,
    *V15_MULTI_GAME_CLASSES,
)

PARTY_V10_CAPACITIES: dict[GameType, int] = {
    "werewolf": 9,
    "avalon": 8,
    "undercover": 8,
    "uno": 6,
    "draw_relay": 8,
    "texas_holdem": 8,
}

V13_MULTI_CAPACITIES: dict[GameType, int] = {
    "doudizhu": DoudizhuGame.MAX_PLAYERS,
    "mahjong": MahjongGame.MAX_PLAYERS,
    "splendor": SplendorGame.MAX_PLAYERS,
    "love_letter": LoveLetterGame.MAX_PLAYERS,
    "da_vinci_code": DaVinciCodeGame.MAX_PLAYERS,
    "exploding_kittens": ExplodingKittensGame.MAX_PLAYERS,
    "wavelength": WavelengthGame.MAX_PLAYERS,
    "micro_mystery": MicroMysteryGame.MAX_PLAYERS,
}

V15_MULTI_CAPACITIES: dict[GameType, int] = {
    "starlight_auction": StarlightAuctionGame.MAX_PLAYERS,
    "mini_monopoly": MiniMonopolyGame.MAX_PLAYERS,
    "starlight_settlers": StarlightSettlersGame.MAX_PLAYERS,
    "auto_battler": AutoBattlerGame.MAX_PLAYERS,
    "starlight_chase": StarlightChaseGame.MAX_PLAYERS,
    "blokus": BlokusGame.MAX_PLAYERS,
    "carcassonne": CarcassonneGame.MAX_PLAYERS,
    "starlight_court": StarlightCourtGame.MAX_PLAYERS,
    "mini_trpg": MiniTrpgGame.MAX_PLAYERS,
}

V20_MULTI_CAPACITIES: dict[GameType, int] = {
    spec.game_type: spec.max_players  # type: ignore[misc]
    for spec in V20_GAME_SPECS
    if spec.kind == "multi"
}

MULTIPLAYER_LOBBY_CAPACITIES: dict[GameType, int] = {
    **PARTY_V10_CAPACITIES,
    **V13_MULTI_CAPACITIES,
    **V15_MULTI_CAPACITIES,
    **V20_MULTI_CAPACITIES,
}

# (min_players, max_players, default_players)
PARTY_V10_PLAYER_BOUNDS: dict[GameType, tuple[int, int, int]] = {
    "werewolf": (6, 9, 6),
    "avalon": (5, 8, 5),
    "undercover": (3, 8, 5),
    "uno": (2, 6, 4),
    "draw_relay": (3, 8, 4),
    "texas_holdem": (2, 8, 4),
}

V13_MULTI_PLAYER_BOUNDS: dict[GameType, tuple[int, int, int]] = {
    "doudizhu": (
        DoudizhuGame.MIN_PLAYERS,
        DoudizhuGame.MAX_PLAYERS,
        DoudizhuGame.DEFAULT_TARGET_PLAYERS,
    ),
    "mahjong": (
        MahjongGame.MIN_PLAYERS,
        MahjongGame.MAX_PLAYERS,
        MahjongGame.DEFAULT_TARGET_PLAYERS,
    ),
    "splendor": (
        SplendorGame.MIN_PLAYERS,
        SplendorGame.MAX_PLAYERS,
        SplendorGame.DEFAULT_TARGET_PLAYERS,
    ),
    "love_letter": (
        LoveLetterGame.MIN_PLAYERS,
        LoveLetterGame.MAX_PLAYERS,
        LoveLetterGame.DEFAULT_TARGET_PLAYERS,
    ),
    "da_vinci_code": (
        DaVinciCodeGame.MIN_PLAYERS,
        DaVinciCodeGame.MAX_PLAYERS,
        DaVinciCodeGame.DEFAULT_TARGET_PLAYERS,
    ),
    "exploding_kittens": (
        ExplodingKittensGame.MIN_PLAYERS,
        ExplodingKittensGame.MAX_PLAYERS,
        ExplodingKittensGame.DEFAULT_TARGET_PLAYERS,
    ),
    "wavelength": (
        WavelengthGame.MIN_PLAYERS,
        WavelengthGame.MAX_PLAYERS,
        WavelengthGame.DEFAULT_TARGET_PLAYERS,
    ),
    "micro_mystery": (
        MicroMysteryGame.MIN_PLAYERS,
        MicroMysteryGame.MAX_PLAYERS,
        MicroMysteryGame.DEFAULT_TARGET_PLAYERS,
    ),
}

V15_MULTI_PLAYER_BOUNDS: dict[GameType, tuple[int, int, int]] = {
    "starlight_auction": (3, 5, 4),
    "mini_monopoly": (2, 4, 4),
    "starlight_settlers": (2, 4, 4),
    "auto_battler": (2, 4, 4),
    "starlight_chase": (2, 5, 4),
    "blokus": (2, 4, 4),
    "carcassonne": (2, 4, 4),
    "starlight_court": (3, 6, 4),
    "mini_trpg": (1, 4, 3),
}

V20_MULTI_PLAYER_BOUNDS: dict[GameType, tuple[int, int, int]] = {
    spec.game_type: (  # type: ignore[misc]
        spec.min_players,
        spec.max_players,
        spec.default_players,
    )
    for spec in V20_GAME_SPECS
    if spec.kind == "multi"
}

MULTIPLAYER_LOBBY_PLAYER_BOUNDS: dict[GameType, tuple[int, int, int]] = {
    **PARTY_V10_PLAYER_BOUNDS,
    **V13_MULTI_PLAYER_BOUNDS,
    **V15_MULTI_PLAYER_BOUNDS,
    **V20_MULTI_PLAYER_BOUNDS,
}

_PARTY_AI_NAMES: tuple[str, ...] = (
    "星澜",
    "墨羽",
    "琉璃",
    "寒霜",
    "绯月",
    "青岚",
    "琥珀",
    "沧溟",
)

_PARTY_AI_PERSONAS: tuple[str, ...] = (
    "逻辑派",
    "直觉派",
    "谨慎派",
    "活跃派",
    "观察派",
    "戏精派",
)

_LASER_PIECE_LABELS: dict[str, str] = {
    "pharaoh": "法老核心",
    "anubis": "护盾方尖碑",
    "pyramid": "单面棱镜",
    "scarab": "双面晶镜",
    "sphinx": "激光塔",
}

_PEGGLE_BOARD_ALIASES: dict[str, str] = {
    "": "",
    "random": "",
    "随机": "",
    "随机星图": "",
    **{cid: cid for cid in PEGGLE_CONSTELLATION_IDS},
    **{name: cid for cid, name in PEGGLE_CONSTELLATION_NAMES.items()},
}


class RoomManager:
    """Own room quotas, seats, game transitions, and expiry rules."""

    CLOSED_ACCESS_TTL_SECONDS = 15 * 60
    MAX_CLOSED_ACCESS_RECORDS = 256
    FINISHED_PLAYER_LEAVE_GRACE_SECONDS = 8
    FINISHED_PLAYER_HEARTBEAT_TIMEOUT_SECONDS = 60
    ACTIVE_PLAYER_LEAVE_GRACE_SECONDS = 8
    ACTIVE_PLAYER_HEARTBEAT_TIMEOUT_SECONDS = 30
    IDENTITY_TOKEN_TTL_SECONDS = 300
    CHAT_COOLDOWN_SECONDS = 0.35
    GUEST_BOT_CHAT_COOLDOWN_SECONDS = 2.0
    MAX_CONSECUTIVE_BOT_CHATS = 3
    GUEST_BOT_CHAT_WINDOW_SECONDS = 60.0
    GUEST_BOT_CHAT_MAX_PER_WINDOW = 6
    GUEST_BOT_DUPLICATE_CHAT_WINDOW_SECONDS = 30.0

    def __init__(
        self,
        *,
        max_group_rooms: int = 1,
        max_private_rooms: int = 1,
        empty_player_timeout: int = 60,
        idle_timeout: int = 300,
        turtle_soup_max_hints: int = 3,
        turtle_soup_content_level: SoupContentLevel = "normal",
        turtle_soup_max_players: int = 6,
        multiplayer_turn_timeout: int = 60,
        swap_request_cooldown: int = 30,
        swap_request_expiry: int = 20,
        draw_guess_max_guesses: int = 5,
        draw_guess_duration_seconds: int = 120,
        pig_dice_target_score: int = 50,
        blackjack_max_players: int = 1,
        liars_dice_starting_dice: int = 5,
        liars_dice_ones_wild: bool = True,
        twenty_questions_max_questions: int = 20,
        twenty_questions_max_hints: int = 3,
        fate_roulette_starting_hp: int = 4,
        ludo_planes_per_side: int = 2,
        truth_or_dare_default_tier: TodTier = "chill",
        truth_or_dare_group_max_tier: TodTier = "fun",
        custom_board_allow_group_custom_edit: bool = False,
        bomb_defusal_time_limit_seconds: int = 300,
        codenames_duet_max_turns: int = 9,
        the_mind_max_level: int = 6,
        peggle_default_board: str = "random",
        peggle_shots_per_side: int = 10,
        werewolf_default_preset: str = "6p_fast",
        werewolf_ai_speech_mode: str = "llm",
        undercover_ai_speech_mode: str = "llm",
        uno_stack_draw: bool = True,
        texas_holdem_starting_chips: int = 1000,
        texas_holdem_max_hands: int = 8,
        go_board_size: int | str = 9,
        mahjong_default_players: int = 2,
        wavelength_target_score: int = 10,
        micro_mystery_ai_interrogation: bool = True,
        gomoku_allow_playful_drag: bool = False,
        guest_bots_enabled: bool = True,
        allow_external_bot_api: bool = True,
        max_guest_bots_per_room: int = 4,
        allow_guest_bot_chat: bool = True,
        local_guest_auto_chat_probability: int = 35,
        bot_registry: BotGuestRegistry | None = None,
        on_guest_bot_stop: Callable[[str, str], Any] | None = None,
        enabled_games: Mapping[GameType, bool] | None = None,
        xiangqi_engine: PikafishService | None = None,
        event_callback: RoomCallback | None = None,
        v13_llm_callback: V13LlmCallback | None = None,
    ) -> None:
        self.max_group_rooms = max(0, int(max_group_rooms))
        self.max_private_rooms = max(0, int(max_private_rooms))
        self.empty_player_timeout = max(0, int(empty_player_timeout))
        self.idle_timeout = max(0, int(idle_timeout))
        self.turtle_soup_max_hints = max(0, int(turtle_soup_max_hints))
        self.turtle_soup_content_level = turtle_soup_content_level
        self.turtle_soup_max_players = max(0, int(turtle_soup_max_players))
        self.multiplayer_turn_timeout = max(0, int(multiplayer_turn_timeout))
        self.swap_request_cooldown = max(0, int(swap_request_cooldown))
        self.swap_request_expiry = max(1, int(swap_request_expiry))
        self.draw_guess_max_guesses = max(1, min(int(draw_guess_max_guesses), 10))
        self.draw_guess_duration_seconds = max(
            10, min(int(draw_guess_duration_seconds), 600)
        )
        self.pig_dice_target_score = max(20, min(int(pig_dice_target_score), 200))
        self.blackjack_max_players = max(1, min(int(blackjack_max_players), 6))
        self.liars_dice_starting_dice = max(3, min(int(liars_dice_starting_dice), 6))
        self.liars_dice_ones_wild = bool(liars_dice_ones_wild)
        self.twenty_questions_max_questions = max(
            10, min(int(twenty_questions_max_questions), 30)
        )
        self.twenty_questions_max_hints = max(
            0, min(int(twenty_questions_max_hints), 5)
        )
        self.fate_roulette_starting_hp = max(
            3, min(int(fate_roulette_starting_hp), 6)
        )
        self.ludo_planes_per_side = max(2, min(int(ludo_planes_per_side), 4))
        try:
            self.truth_or_dare_default_tier: TodTier = normalize_tod_tier(
                truth_or_dare_default_tier
            )
        except ValueError:
            self.truth_or_dare_default_tier = "chill"
        try:
            self.truth_or_dare_group_max_tier: TodTier = normalize_tod_tier(
                truth_or_dare_group_max_tier
            )
        except ValueError:
            self.truth_or_dare_group_max_tier = "fun"
        self.custom_board_allow_group_custom_edit = bool(
            custom_board_allow_group_custom_edit
        )
        self.bomb_defusal_time_limit_seconds = max(
            120, min(int(bomb_defusal_time_limit_seconds), 600)
        )
        self.codenames_duet_max_turns = max(
            6, min(int(codenames_duet_max_turns), 15)
        )
        self.the_mind_max_level = max(4, min(int(the_mind_max_level), 10))
        self.peggle_default_board = self._normalize_peggle_board(
            peggle_default_board, fallback=""
        )
        self.peggle_shots_per_side = max(6, min(int(peggle_shots_per_side), 15))
        preset_norm = str(werewolf_default_preset or "6p_fast").strip().lower()
        self.werewolf_default_preset = (
            preset_norm if preset_norm in {"6p_fast", "9p_std"} else "6p_fast"
        )
        ww_mode_norm = str(werewolf_ai_speech_mode or "llm").strip().lower()
        self.werewolf_ai_speech_mode = (
            ww_mode_norm if ww_mode_norm in {"llm", "rule"} else "llm"
        )
        uc_mode_norm = str(undercover_ai_speech_mode or "llm").strip().lower()
        self.undercover_ai_speech_mode = (
            uc_mode_norm if uc_mode_norm in {"llm", "rule"} else "llm"
        )
        self.uno_stack_draw = bool(uno_stack_draw)
        self.texas_holdem_starting_chips = max(
            200, min(int(texas_holdem_starting_chips), 10000)
        )
        self.texas_holdem_max_hands = max(1, min(int(texas_holdem_max_hands), 30))
        try:
            parsed_go_size = int(str(go_board_size or 9).strip())
        except (TypeError, ValueError):
            parsed_go_size = 9
        self.go_board_size = 13 if parsed_go_size == 13 else 9
        self.mahjong_default_players = max(2, min(int(mahjong_default_players), 4))
        self.wavelength_target_score = max(6, min(int(wavelength_target_score), 20))
        self.micro_mystery_ai_interrogation = bool(micro_mystery_ai_interrogation)
        self.gomoku_allow_playful_drag = bool(gomoku_allow_playful_drag)
        self.guest_bots_enabled = bool(guest_bots_enabled)
        self.allow_external_bot_api = bool(allow_external_bot_api)
        self.max_guest_bots_per_room = max(1, min(int(max_guest_bots_per_room), 8))
        self.allow_guest_bot_chat = bool(allow_guest_bot_chat)
        self.local_guest_auto_chat_probability = max(
            0, min(int(local_guest_auto_chat_probability), 100)
        )
        self.bot_registry: BotGuestRegistry = (
            bot_registry if bot_registry is not None else BotGuestRegistry()
        )
        self.on_guest_bot_stop = on_guest_bot_stop
        configured_games = enabled_games or {}
        self.enabled_games: dict[GameType, bool] = {
            game_type: bool(configured_games.get(game_type, True))
            for game_type in SUPPORTED_GAMES
        }
        self.xiangqi_engine = xiangqi_engine
        self.event_callback = event_callback
        self.v13_llm_callback = v13_llm_callback
        self.rooms: dict[str, GameRoom] = {}
        self._access_index: dict[str, str] = {}
        self._closed_access: dict[str, tuple[str, float]] = {}
        self._lock = asyncio.Lock()

    async def create_room(
        self,
        *,
        source: RoomSource,
        session_id: str,
        platform: str,
        group_id: str,
        creator_qq: str,
        creator_name: str,
        admin_room: bool,
        game_type: GameType = "gomoku",
        difficulty: Difficulty,
        turtle_soup_mode: TurtleSoupMode = "bot_host",
        twenty_questions_mode: TwentyQuestionsMode = "bot_host",
        bot_name: str = "Bot",
    ) -> GameRoom:
        """Create a room atomically under the source-wide quota."""
        self.require_game_enabled(game_type)
        async with self._lock:
            limit = (
                self.max_group_rooms if source == "group" else self.max_private_rooms
            )
            active_count = sum(room.source == source for room in self.rooms.values())
            if limit and active_count >= limit:
                label = "群聊" if source == "group" else "私聊"
                raise ValueError(f"{label}房间已达到并行上限 {limit}")
            room_id = secrets.token_hex(4)
            while room_id in self.rooms:
                room_id = secrets.token_hex(4)
            access_token = secrets.token_urlsafe(32)
            room = GameRoom(
                room_id=room_id,
                access_token=access_token,
                source=source,
                session_id=session_id,
                platform=platform,
                group_id=group_id,
                creator_qq=creator_qq,
                creator_name=creator_name,
                admin_room=admin_room,
                game_type=game_type,
                difficulty=difficulty,
                turtle_soup_mode=turtle_soup_mode,
                twenty_questions_mode=twenty_questions_mode,
                bot_name=str(bot_name or "").strip()[:32] or "Bot",
                party_defaults=self._party_defaults_dict(),
                guest_bots_enabled=self.guest_bots_enabled,
            )
            self._configure_multiplayer(room)
            self.rooms[room_id] = room
            self._access_index[access_token] = room_id
            return room

    def get_room(self, room_id: str) -> GameRoom | None:
        """Resolve an active room by its room_id."""
        return self.rooms.get(str(room_id or ""))

    def by_access_token(self, access_token: str) -> GameRoom | None:
        """Resolve an unguessable public room token."""
        room_id = self._access_index.get(str(access_token or ""))
        return self.rooms.get(room_id or "")

    def closed_reason_by_access_token(self, access_token: str) -> str:
        """Return a short-lived close reason without retaining room data."""
        self._purge_closed_access()
        record = self._closed_access.get(str(access_token or ""))
        return record[0] if record else ""

    def for_session(self, session_id: str) -> list[GameRoom]:
        """Return rooms attached to one real AstrBot conversation."""
        return [room for room in self.rooms.values() if room.session_id == session_id]

    @staticmethod
    def room_in_conversation(
        room: GameRoom,
        session_id: str,
        *,
        platform: str = "",
        group_id: str = "",
    ) -> bool:
        """Match a room to a conversation, tolerating per-member group sessions.

        When AstrBot or an adapter enables group session isolation
        (unique_session), every member of one group gets a different
        unified_msg_origin, so group rooms also match by platform and group ID.
        """
        if room.session_id == str(session_id or ""):
            return True
        normalized_group = str(group_id or "").strip()
        normalized_platform = str(platform or "").strip()
        return bool(
            normalized_group
            and normalized_platform
            and room.source == "group"
            and room.group_id == normalized_group
            and str(room.platform or "").strip() == normalized_platform
        )

    def for_conversation(
        self,
        session_id: str,
        *,
        platform: str = "",
        group_id: str = "",
    ) -> list[GameRoom]:
        """Return rooms visible from one conversation, including isolated group members."""
        return [
            room
            for room in self.rooms.values()
            if self.room_in_conversation(
                room, session_id, platform=platform, group_id=group_id
            )
        ]

    async def join(
        self,
        room: GameRoom,
        visitor_token: str = "",
        *,
        trusted_identity: TrustedIdentity | None = None,
    ) -> Visitor:
        """Resume a browser identity or assign the next stable room number."""
        async with room.lock:
            visitor = room.visitors.get(str(visitor_token or ""))
            if trusted_identity is not None:
                existing = next(
                    (
                        item
                        for item in room.visitors.values()
                        if item.identity_confirmed and item.qq == trusted_identity.qq
                    ),
                    None,
                )
                if existing is not None:
                    visitor = existing
                elif visitor is None or (
                    visitor.identity_confirmed
                    and visitor.qq != trusted_identity.qq
                ):
                    visitor = Visitor(number=room.next_visitor_number)
                    room.next_visitor_number += 1
                    room.visitors[visitor.token] = visitor
                self._confirm_visitor_identity(
                    room,
                    visitor,
                    trusted_identity.qq,
                    trusted_identity.display_name,
                    allow_trusted_enrollment=False,
                )
            elif visitor is None:
                visitor = Visitor(number=room.next_visitor_number)
                room.next_visitor_number += 1
                room.visitors[visitor.token] = visitor
            visitor.connected = True
            visitor.last_seen_at = time.time()
            visitor.left_at = None
            visitor.ensure_binding_token(ttl=self.IDENTITY_TOKEN_TTL_SECONDS)
            return visitor

    async def bind_visitor_identity(
        self,
        *,
        session_id: str,
        identity_token: str,
        qq: str,
        display_name: str = "",
        platform: str = "",
        group_id: str = "",
    ) -> tuple[GameRoom, Visitor]:
        """Consume a browser challenge from the matching QQ conversation."""
        normalized_token = str(identity_token or "").strip().upper()
        normalized_qq = str(qq or "").strip()
        if not normalized_token:
            raise ValueError("身份令牌不能为空")
        if not normalize_qq(normalized_qq):
            raise ValueError("发送者用户 ID 无效")
        now = time.time()
        candidates = self.for_conversation(
            session_id, platform=platform, group_id=group_id
        )
        for room in candidates:
            async with room.lock:
                if room.admin_room:
                    continue
                visitor = next(
                    (
                        item
                        for item in room.visitors.values()
                        if item.binding_token
                        and secrets.compare_digest(
                            item.binding_token.upper(), normalized_token
                        )
                        and item.binding_expires_at > now
                    ),
                    None,
                )
                if visitor is None:
                    continue
                existing = next(
                    (
                        item
                        for item in room.visitors.values()
                        if item.identity_confirmed
                        and item.qq == normalized_qq
                        and item.token != visitor.token
                    ),
                    None,
                )
                if existing is not None:
                    raise ValueError("这个 QQ 已经绑定了本房间的其他访客")
                self._confirm_visitor_identity(
                    room,
                    visitor,
                    normalized_qq,
                    display_name,
                    allow_trusted_enrollment=True,
                )
                room.touch()
                return room, visitor
        raise ValueError("身份令牌无效、已使用或已过期")

    async def require_visitor_identity(
        self, room: GameRoom, visitor_token: str
    ) -> Visitor:
        """Require a browser visitor to have completed QQ binding."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if not visitor.identity_confirmed:
                raise PermissionError("请先在 QQ 中绑定页面令牌，再进入玩家席")
            return visitor

    async def heartbeat(self, room: GameRoom, visitor_token: str) -> Visitor:
        """Refresh presence without extending the room activity deadline."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            visitor.connected = True
            visitor.last_seen_at = time.time()
            visitor.left_at = None
            visitor.ensure_binding_token(ttl=self.IDENTITY_TOKEN_TTL_SECONDS)
            return visitor

    async def leave(self, room: GameRoom, visitor_token: str) -> None:
        """Record a browser departure without extending meaningful activity."""
        was_guest = False
        token_key = ""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            visitor.connected = False
            visitor.left_at = time.time()
            was_guest = visitor.is_bot_guest
            token_key = visitor.token
        if was_guest and token_key:
            self.bot_registry.revoke_visitor(room.room_id, token_key)
            await self._notify_guest_bot_stop(room.room_id, token_key)

    async def begin_room_chat(
        self, room: GameRoom, visitor_token: str, text: str
    ) -> tuple[Visitor, str, bool, bool]:
        """Publish one UI chat message and return its authoritative room role."""
        cleaned = " ".join(str(text or "").strip().split())
        if not cleaned:
            raise ValueError("消息不能为空")
        if len(cleaned) > 500:
            raise ValueError("单条消息不能超过 500 个字符")
        now = time.time()
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.is_bot_guest:
                raise PermissionError(
                    "客座 Bot 请使用专用 /api/bot/{bot_token}/chat 接口发言"
                )
            if now - visitor.last_chat_at < self.CHAT_COOLDOWN_SECONDS:
                raise ValueError("发送得太快了，请稍后再试")
            visitor.last_chat_at = now
            is_player = self._is_player_token(room, visitor.token)
            is_current_player = visitor.token == (
                room.multiplayer.current_token
                if room.multiplayer.enabled
                else room.player_token
            )
            room.add_message("user", cleaned, visitor=visitor)
            room.record_chat_memory(visitor, "user", cleaned)
            room.touch()
            return visitor, cleaned, is_player, is_current_player

    async def add_room_chat_reply(
        self,
        room: GameRoom,
        visitor: Visitor,
        text: str,
        *,
        message_type: str = "chat",
        reply_to: dict[str, object] | None = None,
        extra_visitors: list[Visitor] | None = None,
    ) -> None:
        """Publish a Bot reply and privately associate it with the addressed QQ(s)."""
        async with room.lock:
            if room.status == "closed" or room.room_id not in self.rooms:
                return
            room.add_message(
                "bot", text, message_type=message_type, reply_to=reply_to
            )
            seen_qqs: set[str] = set()
            for target_visitor in (visitor, *(extra_visitors or ())):
                qq = str(getattr(target_visitor, "qq", "") or "")
                if qq and qq in seen_qqs:
                    continue
                if qq:
                    seen_qqs.add(qq)
                room.record_chat_memory(target_visitor, "bot", text)
            room.notify_waiters()

    async def set_chat_bot_mode(
        self, room: GameRoom, visitor_token: str, mode: str
    ) -> tuple[str, str]:
        """Toggle room chat Bot participation between auto / all / mention."""
        target = str(mode or "auto").strip().lower()
        if target not in {"auto", "all", "mention"}:
            raise ValueError("不支持的聊天回复模式")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if (
                room.player_token or room.multiplayer.seats
            ) and not self._is_player_token(room, visitor.token):
                raise PermissionError("只有玩家席可以切换聊天回复模式")
            room.chat_bot_mode = target  # type: ignore[assignment]
            effective = room.effective_chat_bot_mode()
            label = (
                "仅 @Bot / 点名时回复"
                if effective == "mention"
                else "全员自动回复（带引用防错位）"
            )
            room.add_message("system", f"聊天栏回复模式已切换为：{label}。")
            room.touch()
            return room.chat_bot_mode, effective

    async def _notify_guest_bot_stop(
        self, room_id: str, visitor_token: str = ""
    ) -> None:
        callback = getattr(self, "on_guest_bot_stop", None)
        if not callable(callback):
            return
        try:
            result = callback(str(room_id or ""), str(visitor_token or ""))
            if inspect.isawaitable(result):
                await result
        except Exception:
            pass

    def list_guest_bots(self, room: GameRoom) -> list[dict[str, Any]]:
        """Return public metadata for all active Guest Bots in one room."""
        now = time.time()
        player_tokens = (
            {seat.visitor_token for seat in room.multiplayer.seats}
            if room.multiplayer.enabled
            else ({room.player_token} if room.player_token else set())
        )
        items: list[dict[str, Any]] = []
        for visitor in sorted(room.visitors.values(), key=lambda v: v.number):
            if not visitor.is_bot_guest or visitor.left_at is not None:
                continue
            items.append(
                {
                    "number": visitor.number,
                    "name": visitor.display_name or f"{visitor.number}号",
                    "bot_kind": visitor.bot_kind or "local_guest",
                    "provider_id": visitor.bot_provider_id,
                    "bot_model_label": visitor.bot_model_label,
                    "bot_persona": visitor.bot_persona,
                    "online": visitor.is_online(now=now),
                    "is_player": visitor.token in player_tokens,
                }
            )
        return items

    async def add_guest_bot_visitor(
        self,
        room: GameRoom,
        *,
        name: str,
        bot_kind: BotKind | str,
        provider_id: str = "",
        persona: str = "",
        model_label: str = "",
        auto_seat: bool = True,
        now: float | None = None,
    ) -> tuple[Visitor, bool]:
        """Add an external or same-AstrBot Guest Bot visitor and optionally claim an open seat."""
        if not self.guest_bots_enabled:
            raise PermissionError("客座 Bot 功能已在插件配置中关闭")
        kind: Literal["external", "local_guest"] = (
            "local_guest"
            if str(bot_kind or "").strip().lower() == "local_guest"
            else "external"
        )
        if kind == "external" and not self.allow_external_bot_api:
            raise PermissionError("外部 Bot 跨实例联机接口未开启")
        clean_name = sanitize_bot_name(
            name, default="星澜" if kind == "local_guest" else "外部Bot"
        )
        clean_provider_id = str(provider_id or "").strip()[:80]
        clean_persona = sanitize_bot_text(persona, max_len=240)
        clean_model_label = sanitize_bot_text(model_label, max_len=64)
        current = time.time() if now is None else float(now)

        seated = False
        async with room.lock:
            if room.status == "closed" or room.room_id not in self.rooms:
                raise ValueError("房间已结束或不存在")
            active_guests = [
                item
                for item in room.visitors.values()
                if item.is_bot_guest and item.left_at is None
            ]
            if len(active_guests) >= self.max_guest_bots_per_room:
                raise ValueError(
                    f"当前房间客座 Bot 已达上限（{self.max_guest_bots_per_room} 位）"
                )
            visitor = Visitor(
                number=room.next_visitor_number,
                joined_at=current,
                last_seen_at=current,
                left_at=None,
                connected=True,
                qq="",
                display_name=clean_name,
                identity_confirmed=True,
                is_bot_guest=True,
                bot_kind=kind,
                bot_provider_id=clean_provider_id,
                bot_persona=clean_persona,
                bot_model_label=clean_model_label,
            )
            room.next_visitor_number += 1
            room.visitors[visitor.token] = visitor

            if auto_seat:
                if room.multiplayer.enabled:
                    if not self._is_locked_midgame_party(room):
                        can_sit = (
                            room.multiplayer.capacity == 0
                            or len(room.multiplayer.seats) < room.multiplayer.capacity
                        )
                        if not can_sit:
                            departed_seat = next(
                                (
                                    seat
                                    for seat in room.multiplayer.seats
                                    if self._visitor_departed(
                                        room.visitors.get(seat.visitor_token), current
                                    )
                                ),
                                None,
                            )
                            if departed_seat is not None:
                                departed_v = room.visitors.get(
                                    departed_seat.visitor_token
                                )
                                self._remove_multiplayer_seat(
                                    room, departed_seat.visitor_token
                                )
                                if departed_v is not None:
                                    room.add_message(
                                        "system",
                                        f"{self._visitor_label(departed_v)}已离线，席位已释放。",
                                    )
                                can_sit = True
                        if can_sit:
                            room.multiplayer.seats.append(
                                PlayerSeat(
                                    visitor_token=visitor.token,
                                    qq="",
                                    display_name=visitor.display_name,
                                    identity_confirmed=True,
                                )
                            )
                            self._sync_primary_player(room)
                            room.player_empty_since = None
                            if room.status == "waiting":
                                room.status = "setup"
                            self._reset_turn_deadline(room, now=current)
                            seated = True
                else:
                    existing_player = (
                        room.visitors.get(room.player_token)
                        if room.player_token
                        else None
                    )
                    can_claim_1v1 = (
                        not room.player_token
                        or self._visitor_departed(existing_player, current)
                    ) and not room.player_seat_locked
                    if can_claim_1v1:
                        room.player_token = visitor.token
                        room.player_qq = ""
                        room.player_identity_confirmed = True
                        room.player_empty_since = None
                        if room.status == "waiting":
                            room.status = "setup"
                        seated = True

            kind_label = "外部联机 Bot" if kind == "external" else "同机 AI 嘉宾"
            model_suffix = f"（{clean_model_label}）" if clean_model_label else ""
            seat_suffix = "并已入座玩家席" if seated else "并进入观众席"
            room.add_message(
                "system",
                f"{kind_label}「{clean_name}」{model_suffix}已加入房间{seat_suffix}。",
            )
            room.touch(reset_chat_chain=False)

        if seated:
            await self._emit(
                "seats_changed", room, {"joined": visitor.number, "guest_bot": True}
            )
        return visitor, seated

    async def remove_guest_bot_visitor(
        self, room: GameRoom, visitor_number_or_token: int | str
    ) -> Visitor:
        """Remove a Guest Bot, vacate its seat, revoke registry session, and announce departure."""
        dealer_ready = False
        v15_multi_takeover = False
        v20_multi_takeover = False
        was_player = False
        async with room.lock:
            visitor: Visitor | None = None
            if isinstance(visitor_number_or_token, int) and not isinstance(
                visitor_number_or_token, bool
            ):
                visitor = next(
                    (
                        item
                        for item in room.visitors.values()
                        if item.number == visitor_number_or_token
                    ),
                    None,
                )
            else:
                raw_key = str(visitor_number_or_token or "").strip()
                visitor = room.visitors.get(raw_key)
                if visitor is None and raw_key.isdigit():
                    num = int(raw_key)
                    visitor = next(
                        (
                            item
                            for item in room.visitors.values()
                            if item.number == num
                        ),
                        None,
                    )
            if visitor is None:
                raise ValueError("房间内未找到该客座 Bot")
            if not visitor.is_bot_guest:
                raise ValueError("该访客不是客座 Bot，无法通过此操作移出")

            was_player = (
                room.multiplayer.seat_for_token(visitor.token) is not None
                if room.multiplayer.enabled
                else visitor.token == room.player_token
            )
            if room.multiplayer.enabled and was_player:
                self._remove_multiplayer_seat(room, visitor.token)
                dealer_ready = bool(
                    isinstance(room.game, BlackjackGame)
                    and room.status == "active"
                    and not room.game.finished
                    and room.game.phase == "player_turns"
                    and room.game.all_players_done()
                )
                active_v15 = room.active_game
                if (
                    room.status == "active"
                    and isinstance(active_v15, V15_MULTI_GAME_CLASSES)
                    and not active_v15.finished
                ):
                    departing_seat = active_v15.seat_for_visitor(visitor.number)
                    if departing_seat is not None:
                        departing_seat.is_ai = True
                        departing_seat.visitor_number = None
                        v15_multi_takeover = True
                v20_multi_takeover = self._v20_takeover_visitor_locked(room, visitor)
            visitor.connected = False
            visitor.left_at = time.time()
            room.visitors.pop(visitor.token, None)
            if was_player:
                if room.multiplayer.enabled and room.multiplayer.seats:
                    self._sync_primary_player(room)
                    room.player_empty_since = None
                    self._reset_turn_deadline(room)
                else:
                    self._clear_primary_player(room)
                    room.player_seat_locked = False
                    room.player_empty_since = time.time()
                    if room.status in {"finished", "rematch_pending"}:
                        room.status = "setup"
                        room.clear_game()
                    elif room.status == "setup" or room.active_game is None:
                        room.status = "waiting"
                    elif not any(item.is_online() for item in room.visitors.values()):
                        room.clear_game()
                        room.status = "waiting"
            kind_label = (
                "外部联机 Bot" if visitor.bot_kind == "external" else "同机 AI 嘉宾"
            )
            display_label = visitor.display_name or f"{visitor.number}号"
            room.add_message("system", f"{kind_label}「{display_label}」已离开房间。")
            room.touch(reset_chat_chain=False)

        self.bot_registry.revoke_visitor(room.room_id, visitor.token)
        await self._notify_guest_bot_stop(room.room_id, visitor.token)
        if dealer_ready:
            await self._blackjack_dealer_turn(room)
        if v15_multi_takeover and room.status == "active":
            await self._advance_v15_multi_ai(room)
            active_after = room.active_game
            if active_after is not None and active_after.finished:
                await self._finish_game(room)
        if v20_multi_takeover and room.status == "active":
            await self._advance_v20_multi_ai(room)
            active_after = room.active_game
            if active_after is not None and active_after.finished:
                await self._finish_game(room)
        if was_player:
            await self._emit(
                "seats_changed", room, {"removed": visitor.number, "guest_bot": True}
            )
        return visitor

    async def add_guest_bot_chat(
        self, room: GameRoom, visitor_token: str, text: str
    ) -> dict[str, Any]:
        """Validate, rate-limit, and publish one Guest Bot chat message into the WebUI."""
        if not self.allow_guest_bot_chat:
            raise PermissionError("当前房间未开启客座 Bot 聊天功能")
        cleaned = sanitize_bot_text(text, max_len=300)
        if not cleaned:
            raise ValueError("聊天内容不能为空")
        now = time.time()
        async with room.lock:
            if room.status == "closed" or room.room_id not in self.rooms:
                raise ValueError("房间已结束或不存在")
            visitor = self._visitor(room, visitor_token)
            if not visitor.is_bot_guest:
                raise PermissionError("仅客座 Bot 可调用此聊天接口")
            if now - visitor.last_chat_at < self.GUEST_BOT_CHAT_COOLDOWN_SECONDS:
                raise ValueError("发言太频繁，请间隔至少 2 秒后再试")
            if int(room.consecutive_bot_chats) >= self.MAX_CONSECUTIVE_BOT_CHATS:
                raise ValueError(
                    f"已触发防无限互聊保护：连续 Bot 发言已达上限（{self.MAX_CONSECUTIVE_BOT_CHATS} 条），"
                    "请等待人类玩家发言或开启新一局后再继续聊天"
                )
            recent_ts = [
                ts
                for ts in visitor.recent_chat_timestamps
                if now - ts < self.GUEST_BOT_CHAT_WINDOW_SECONDS
            ]
            if len(recent_ts) >= self.GUEST_BOT_CHAT_MAX_PER_WINDOW:
                raise ValueError(
                    f"发言频率超限：单名 Bot 每分钟最多发送 {self.GUEST_BOT_CHAT_MAX_PER_WINDOW} 条聊天"
                )
            if (
                visitor.last_chat_text
                and visitor.last_chat_text == cleaned
                and now - visitor.last_chat_at
                < self.GUEST_BOT_DUPLICATE_CHAT_WINDOW_SECONDS
            ):
                raise ValueError("请勿短时间内重复发送相同聊天内容")
            visitor.last_chat_at = now
            visitor.last_chat_text = cleaned
            recent_ts.append(now)
            visitor.recent_chat_timestamps = recent_ts
            visitor.last_seen_at = now
            visitor.connected = True
            speaker = visitor.display_name.strip() or f"{visitor.number}号"
            chain_before = int(room.bot_chat_chain_count)
            room.add_message(
                "guest_bot",
                cleaned,
                visitor=visitor,
                speaker_name=speaker,
                bot_kind=visitor.bot_kind,
                bot_model_label=visitor.bot_model_label,
            )
            if room.bot_chat_chain_count >= 1:
                room.bot_chat_chain_count += 1
            room.touch(reset_chat_chain=False, bump_state=False)
            message = dict(room.messages[-1]) if room.messages else {}
            chain_after = int(room.bot_chat_chain_count)
            consecutive_after = int(room.consecutive_bot_chats)
        session = self.bot_registry.lookup_by_visitor(room.room_id, visitor.token)
        if session is not None:
            session.last_chat_at = now
        return {
            "message": message,
            "speaker_name": speaker,
            "text": cleaned,
            "bot_chat_chain_count": chain_after,
            "chain_count_before": chain_before,
            "consecutive_bot_chats": consecutive_after,
            "chat_allowed_now": consecutive_after < self.MAX_CONSECUTIVE_BOT_CHATS,
        }

    @staticmethod
    def _is_player_token(room: GameRoom, visitor_token: str) -> bool:
        if room.multiplayer.enabled:
            return room.multiplayer.seat_for_token(visitor_token) is not None
        return bool(room.player_token and room.player_token == visitor_token)

    @staticmethod
    def _is_locked_midgame_party(room: GameRoom) -> bool:
        active = room.active_game
        return bool(
            room.status == "active"
            and isinstance(
                active,
                (BlackjackGame, *MULTIPLAYER_LOBBY_GAME_CLASSES, *V20_MULTI_GAME_CLASSES),
            )
            and not active.finished
        )

    @staticmethod
    def _has_other_online_visitors(
        room: GameRoom, excluded_tokens: set[str], now: float
    ) -> bool:
        return any(
            token not in excluded_tokens and item.is_online(now=now)
            for token, item in room.visitors.items()
        )

    def _visitor_departed(self, visitor: Visitor | None, now: float) -> bool:
        if visitor is None:
            return True
        return visitor.is_departed(
            now=now,
            leave_grace=self.ACTIVE_PLAYER_LEAVE_GRACE_SECONDS,
            heartbeat_timeout=self.ACTIVE_PLAYER_HEARTBEAT_TIMEOUT_SECONDS,
        )

    async def claim_and_start(
        self,
        room: GameRoom,
        visitor_token: str,
        side: str = "human_black",
        *,
        board_id: str = "",
        options: Mapping[str, Any] | None = None,
        auto_start: bool | None = None,
        now: float | None = None,
    ) -> None:
        """Claim a normal room's empty or departed player seat and start or resume."""
        self.require_game_enabled(room.game_type)
        current = time.time() if now is None else float(now)
        start_required = False
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.admin_room:
                raise ValueError("这个房间需要管理员从游戏管理台安排玩家")
            if room.multiplayer.enabled:
                if self._is_locked_midgame_party(room):
                    raise ValueError("本局进行中，请等这一局结束后再加入玩家席")
                if room.multiplayer.seat_for_token(visitor.token) is not None:
                    raise ValueError("你已经在玩家席")
                if (
                    room.multiplayer.capacity
                    and len(room.multiplayer.seats) >= room.multiplayer.capacity
                ):
                    departed_seat = next(
                        (
                            seat
                            for seat in room.multiplayer.seats
                            if self._visitor_departed(
                                room.visitors.get(seat.visitor_token), current
                            )
                        ),
                        None,
                    )
                    if departed_seat is None:
                        raise ValueError("玩家席已经坐满")
                    departed_visitor = room.visitors.get(departed_seat.visitor_token)
                    self._remove_multiplayer_seat(room, departed_seat.visitor_token)
                    if departed_visitor is not None:
                        room.add_message(
                            "system",
                            f"{self._visitor_label(departed_visitor)}已离线，席位已释放。",
                        )
                first = not room.multiplayer.seats
                room.multiplayer.seats.append(
                    PlayerSeat(
                        visitor_token=visitor.token,
                        qq=(
                            visitor.qq
                            if visitor.identity_confirmed and not visitor.is_bot_guest
                            else ""
                        ),
                        display_name=visitor.display_name,
                        identity_confirmed=visitor.identity_confirmed,
                    )
                )
                if visitor.identity_confirmed and visitor.qq and not visitor.is_bot_guest:
                    room.confirmed_participant_qqs.add(visitor.qq)
                    room.participant_names[visitor.qq] = visitor.display_name
                self._sync_primary_player(room)
                room.player_empty_since = None
                room.touch()
                if first:
                    if (
                        room.status in {"active", "paused"}
                        and room.game is not None
                        and not room.game.finished
                    ):
                        start_required = False
                        room.add_message(
                            "system",
                            f"{self._visitor_label(visitor)}接管了玩家席。",
                        )
                    else:
                        room.status = "setup"
                        start_required = not (
                            (
                                room.game_type == "blackjack"
                                and room.multiplayer.capacity > 1
                            )
                            or room.game_type in MULTIPLAYER_LOBBY_GAMES
                        )
                else:
                    room.add_message(
                        "system", f"{self._visitor_label(visitor)}加入了玩家席。"
                    )
                self._reset_turn_deadline(room, now=current)
            else:
                existing_player = (
                    room.visitors.get(room.player_token) if room.player_token else None
                )
                takeover_departed = bool(
                    room.player_token
                    and room.player_token != visitor.token
                    and self._visitor_departed(existing_player, current)
                )
                if (
                    room.player_token
                    and room.player_token != visitor.token
                    and not takeover_departed
                ):
                    raise ValueError("玩家席已经有人，可向当前玩家申请交换席位")
                if (
                    room.player_seat_locked
                    and room.player_token != visitor.token
                    and not takeover_departed
                ):
                    raise ValueError("玩家席已由创建者锁定")
                previous_token = room.player_token
                room.player_token = visitor.token
                room.player_qq = (
                    visitor.qq
                    if visitor.identity_confirmed and not visitor.is_bot_guest
                    else ""
                )
                room.player_identity_confirmed = visitor.identity_confirmed
                room.player_seat_locked = False
                if visitor.identity_confirmed and visitor.qq and not visitor.is_bot_guest:
                    room.confirmed_participant_qqs.add(visitor.qq)
                    room.participant_names[visitor.qq] = visitor.display_name
                room.multiplayer.swap_requests = {
                    key: item
                    for key, item in room.multiplayer.swap_requests.items()
                    if visitor.token not in {item.requester_token, item.target_token}
                    and previous_token not in {item.requester_token, item.target_token}
                }
                room.player_empty_since = None
                room.touch()
                if (
                    room.status in {"active", "paused"}
                    and room.game is not None
                    and not room.game.finished
                ):
                    start_required = False
                    if takeover_departed and existing_player is not None:
                        room.add_message(
                            "system",
                            f"原玩家 {self._visitor_label(existing_player)} 已离线，{self._visitor_label(visitor)} 接管了玩家席并继续当前对局。",
                        )
                    else:
                        room.add_message(
                            "system",
                            f"{self._visitor_label(visitor)} 接管了玩家席，继续当前对局。",
                        )
                else:
                    room.status = "setup"
                    start_required = True if auto_start is None else bool(auto_start)
                    if takeover_departed and existing_player is not None:
                        room.add_message(
                            "system",
                            f"原玩家 {self._visitor_label(existing_player)} 已离开，{self._visitor_label(visitor)} 接管了玩家席。",
                        )
        if start_required:
            await self.start_game(
                room, visitor_token, side, board_id=board_id, options=options
            )
        else:
            await self._emit("seats_changed", room, {"joined": visitor.number})

    async def leave_seat(self, room: GameRoom, visitor_token: str) -> None:
        """Voluntarily step down from the player seat back to spectator."""
        now = time.time()
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.admin_room:
                raise ValueError("管理员房间请由管理员在游戏管理台调整玩家席")
            if self._is_locked_midgame_party(room):
                raise ValueError("本局进行中暂不能让出席位，请等本局结束后再操作")
            if room.multiplayer.enabled:
                if room.multiplayer.seat_for_token(visitor.token) is None:
                    raise ValueError("你当前不在玩家席")
                self._remove_multiplayer_seat(room, visitor.token)
                self._sync_primary_player(room)
                if not room.multiplayer.seats:
                    room.player_empty_since = now
                    if room.status in {"finished", "rematch_pending"}:
                        room.status = "setup"
                        room.clear_game()
                room.add_message(
                    "system",
                    f"{self._visitor_label(visitor)}让出了玩家席，退回观众席。",
                )
                room.touch()
            else:
                if room.player_token != visitor.token:
                    raise ValueError("你当前不在玩家席")
                self._clear_primary_player(room)
                room.player_seat_locked = False
                room.player_empty_since = now
                room.multiplayer.swap_requests = {
                    key: item
                    for key, item in room.multiplayer.swap_requests.items()
                    if visitor.token not in {item.requester_token, item.target_token}
                }
                if room.status in {"finished", "rematch_pending"}:
                    room.status = "setup"
                    room.clear_game()
                    room.add_message(
                        "system",
                        f"{self._visitor_label(visitor)}让出了玩家席，其他已绑定访客可点击加入开始新一局。",
                    )
                else:
                    room.add_message(
                        "system",
                        f"{self._visitor_label(visitor)}让出了玩家席，其他已绑定访客可点击「接管玩家席」继续。",
                    )
                room.touch()
        await self._emit("seats_changed", room, {"left_seat": visitor.number})

    async def assign_player(
        self,
        room: GameRoom,
        visitor_number: int,
        player_qq: str,
        *,
        allow_non_numeric: bool = False,
    ) -> None:
        """Assign an administrator-reviewed visitor and QQ identity."""
        async with room.lock:
            visitor = self._visitor_by_number(room, visitor_number)
            player_qq = str(player_qq or "").strip()
            if not player_qq:
                raise ValueError("玩家身份不能为空")
            if not allow_non_numeric and not normalize_qq(player_qq):
                raise ValueError("玩家 ID 格式无效")
            if any(
                item.identity_confirmed
                and item.qq == player_qq
                and item.token != visitor.token
                for item in room.visitors.values()
            ):
                raise ValueError("这个 QQ 已经绑定了本房间的其他访客")
            if room.multiplayer.enabled:
                seat = room.multiplayer.seat_for_token(visitor.token)
                if seat is None:
                    if (
                        room.multiplayer.capacity
                        and len(room.multiplayer.seats) >= room.multiplayer.capacity
                    ):
                        raise ValueError("玩家席已经坐满")
                    seat = PlayerSeat(visitor_token=visitor.token)
                    room.multiplayer.seats.append(seat)
                seat.qq = player_qq
                seat.display_name = visitor.display_name
                seat.identity_confirmed = True
                visitor.qq = player_qq
                if not visitor.display_name and player_qq == room.creator_qq:
                    visitor.display_name = room.creator_name
                    seat.display_name = visitor.display_name
                visitor.identity_confirmed = True
                visitor.binding_token = ""
                visitor.binding_expires_at = 0.0
                room.confirmed_participant_qqs.add(player_qq)
                room.participant_names[player_qq] = visitor.display_name
                first = room.player_token == ""
                self._sync_primary_player(room)
                room.player_seat_locked = True
                room.player_empty_since = None
                if room.game is None and room.status == "waiting":
                    room.status = "setup"
                if first:
                    room.status = "setup"
                self._reset_turn_deadline(room)
                room.touch()
            else:
                room.player_token = visitor.token
                room.player_qq = player_qq
                room.player_identity_confirmed = True
                visitor.qq = player_qq
                if not visitor.display_name and player_qq == room.creator_qq:
                    visitor.display_name = room.creator_name
                visitor.identity_confirmed = True
                visitor.binding_token = ""
                visitor.binding_expires_at = 0.0
                room.confirmed_participant_qqs.add(player_qq)
                room.participant_names[player_qq] = visitor.display_name
                room.player_seat_locked = True
                room.player_empty_since = None
                room.clear_game()
                room.status = "setup"
                room.touch()
        await self._emit("player_confirmed", room, {})

    async def correct_creator(
        self, room: GameRoom, actor_qq: str, visitor_number: int
    ) -> None:
        """Reset a stolen normal room and swap the creator into the player seat."""
        async with room.lock:
            if room.admin_room:
                raise ValueError("管理员房间请从游戏管理台重新安排玩家")
            if str(actor_qq) != room.creator_qq:
                raise PermissionError("只有房间创建者能纠正玩家身份")
            visitor = self._visitor_by_number(room, visitor_number)
            if room.multiplayer.enabled:
                seats = room.multiplayer.seats
                target_index = next(
                    (
                        index
                        for index, seat in enumerate(seats)
                        if seat.visitor_token == visitor.token
                    ),
                    -1,
                )
                creator_seat = PlayerSeat(
                    visitor_token=visitor.token,
                    qq=room.creator_qq,
                    display_name=visitor.display_name,
                    identity_confirmed=True,
                )
                if seats:
                    previous_primary = seats[0]
                    seats[0] = creator_seat
                    if target_index > 0:
                        seats[target_index] = PlayerSeat(
                            visitor_token=previous_primary.visitor_token,
                            qq=room.visitors.get(previous_primary.visitor_token).qq
                            if room.visitors.get(previous_primary.visitor_token)
                            and room.visitors.get(previous_primary.visitor_token).identity_confirmed
                            else "",
                            display_name=room.visitors.get(previous_primary.visitor_token).display_name
                            if room.visitors.get(previous_primary.visitor_token)
                            else "",
                            identity_confirmed=bool(
                                room.visitors.get(previous_primary.visitor_token)
                                and room.visitors.get(previous_primary.visitor_token).identity_confirmed
                            ),
                        )
                else:
                    seats.append(creator_seat)
                room.multiplayer.current_turn_index = 0
                room.multiplayer.swap_requests.clear()
                self._sync_primary_player(room)
                room.confirmed_participant_qqs.add(room.creator_qq)
                room.participant_names[room.creator_qq] = (
                    visitor.display_name or room.creator_name
                )
            else:
                room.player_token = visitor.token
                room.player_qq = room.creator_qq
                room.player_identity_confirmed = True
                room.confirmed_participant_qqs.add(room.creator_qq)
                room.participant_names[room.creator_qq] = (
                    visitor.display_name or room.creator_name
                )
            room.player_seat_locked = True
            room.player_empty_since = None
            room.clear_game()
            room.status = "setup"
            room.touch()
            self._reset_turn_deadline(room)
            room.add_message(
                "system", f"身份已纠正：{visitor.number} 号成为玩家，对局已重置。"
            )
        await self._emit("player_confirmed", room, {"corrected": True})

    async def confirm_creator(self, room: GameRoom, actor_qq: str) -> None:
        """Confirm that the current browser player is the room creator."""
        async with room.lock:
            if str(actor_qq) != room.creator_qq:
                raise PermissionError("只有房间创建者能确认自己的身份")
            if not room.player_token:
                raise ValueError("当前还没有人在玩家席")
            if room.multiplayer.enabled:
                seat = room.multiplayer.seat_for_token(room.player_token)
                if seat is None:
                    raise ValueError("当前还没有主玩家席")
                seat.qq = room.creator_qq
                seat.display_name = room.creator_name
                seat.identity_confirmed = True
                player = room.visitors.get(seat.visitor_token)
                if player is not None:
                    player.qq = room.creator_qq
                    player.display_name = room.creator_name
                    player.identity_confirmed = True
                    player.binding_token = ""
                    player.binding_expires_at = 0.0
                room.confirmed_participant_qqs.add(room.creator_qq)
                room.participant_names[room.creator_qq] = room.creator_name
                self._sync_primary_player(room)
            else:
                room.player_qq = room.creator_qq
                room.player_identity_confirmed = True
                player = room.player
                if player is not None:
                    player.qq = room.creator_qq
                    player.display_name = room.creator_name
                    player.identity_confirmed = True
                    player.binding_token = ""
                    player.binding_expires_at = 0.0
                room.confirmed_participant_qqs.add(room.creator_qq)
                room.participant_names[room.creator_qq] = room.creator_name
            room.player_seat_locked = True
            room.touch()
        await self._emit("player_confirmed", room, {})

    _CLASSIC_SIDE_GAME_TYPES: frozenset[str] = frozenset(
        {"gomoku", "xiangqi", "tictactoe", "othello", "connect4"}
    )

    @classmethod
    def _normalize_classic_side(cls, game_type: str, side: str) -> str:
        """Normalize a classic board game's first/second side token (empty if unrecognized)."""
        raw = str(side or "").strip().lower()
        if not raw or game_type not in cls._CLASSIC_SIDE_GAME_TYPES:
            return ""
        if raw in {"random", "rand"}:
            return "random"
        if game_type in {"gomoku", "othello"}:
            if raw in {"human_black", "human_first", "black", "first", "human"}:
                return "human_black"
            if raw in {
                "bot_black",
                "bot_first",
                "human_white",
                "white",
                "second",
                "bot",
            }:
                return "bot_black"
            return ""
        if game_type == "xiangqi":
            if raw in {"human_red", "human_first", "red", "first", "human"}:
                return "human_red"
            if raw in {
                "human_black",
                "bot_red",
                "bot_first",
                "black",
                "second",
                "bot",
            }:
                return "human_black"
            return ""
        if game_type == "tictactoe":
            if raw in {"human_x", "human_first", "x", "first", "human"}:
                return "human_x"
            if raw in {"human_o", "bot_x", "bot_first", "o", "second", "bot"}:
                return "human_o"
            return ""
        if game_type == "connect4":
            if raw in {
                "human_red",
                "human_black",
                "human_first",
                "red",
                "first",
                "human",
            }:
                return "human_red"
            if raw in {
                "bot_red",
                "bot_black",
                "human_yellow",
                "bot_first",
                "yellow",
                "second",
                "bot",
            }:
                return "bot_red"
            return ""
        return ""

    @classmethod
    def _classic_side_note(cls, game_type: str, normalized_side: str) -> str:
        if not normalized_side:
            return ""
        if normalized_side == "random":
            return "随机先手"
        if normalized_side in {"bot_black", "bot_red", "human_o"} or (
            game_type == "xiangqi" and normalized_side == "human_black"
        ):
            return "Bot 先手"
        return "我先手"

    @staticmethod
    def _classic_game_is_bot_first(game: Any) -> bool:
        if isinstance(game, XiangqiGame):
            return game.human_side != XIANGQI_RED
        if isinstance(game, GomokuGame):
            return game.human_color != BLACK
        if isinstance(game, TicTacToeGame):
            return game.human_mark != TICTACTOE_X
        if isinstance(game, OthelloGame):
            return game.human_color != OTHELLO_BLACK
        if isinstance(game, Connect4Game):
            return game.human_color != CONNECT4_RED
        return False

    async def start_game(
        self,
        room: GameRoom,
        visitor_token: str,
        side: str,
        *,
        board_id: str = "",
        options: Mapping[str, Any] | None = None,
    ) -> None:
        """Start a game after a seat has been assigned."""
        self.require_game_enabled(room.game_type)
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.multiplayer.enabled:
                allowed = room.multiplayer.seat_for_token(visitor.token) is not None
            else:
                allowed = visitor.token == room.player_token
            if not allowed:
                raise PermissionError("只有当前玩家可以开始对局")
            if room.status not in {"setup", "finished", "rematch_pending"}:
                raise ValueError("当前房间状态不能开始新对局")
            if not visitor.is_bot_guest:
                room.consecutive_bot_chats = 0
            room.pending_rematch_side = ""
            if room.game_type == "xiangqi":
                engine = self._require_xiangqi_engine()
                normalized_side = (
                    self._normalize_classic_side("xiangqi", side) or "human_red"
                )
                if normalized_side == "random":
                    normalized_side = secrets.choice(("human_red", "human_black"))
                human_side = (
                    XIANGQI_RED if normalized_side == "human_red" else XIANGQI_BLACK
                )
                room.game = await XiangqiGame.create(
                    engine,
                    human_side=human_side,
                    difficulty=room.difficulty,
                )
                side_label = "红" if human_side == XIANGQI_RED else "黑"
            elif room.game_type == "gomoku":
                normalized_side = (
                    self._normalize_classic_side("gomoku", side) or "human_black"
                )
                if normalized_side == "random":
                    normalized_side = secrets.choice(("human_black", "bot_black"))
                human_color = BLACK if normalized_side == "human_black" else WHITE
                room.game = GomokuGame(
                    human_color=human_color, difficulty=room.difficulty
                )
                side_label = "黑" if human_color == BLACK else "白"
            elif room.game_type == "tictactoe":
                normalized_side = (
                    self._normalize_classic_side("tictactoe", side) or "human_x"
                )
                if normalized_side == "random":
                    normalized_side = secrets.choice(("human_x", "human_o"))
                human_mark = (
                    TICTACTOE_X if normalized_side == "human_x" else TICTACTOE_NOUGHT
                )
                room.game = TicTacToeGame(
                    human_mark=human_mark, difficulty=room.difficulty
                )
                side_label = "X" if human_mark == TICTACTOE_X else "O"
            elif room.game_type == "othello":
                normalized_side = (
                    self._normalize_classic_side("othello", side) or "human_black"
                )
                if normalized_side == "random":
                    normalized_side = secrets.choice(("human_black", "bot_black"))
                human_color = (
                    OTHELLO_BLACK
                    if normalized_side == "human_black"
                    else OTHELLO_WHITE
                )
                room.game = OthelloGame(
                    human_color=human_color, difficulty=room.difficulty
                )
                side_label = "黑" if human_color == OTHELLO_BLACK else "白"
            elif room.game_type == "connect4":
                normalized_side = (
                    self._normalize_classic_side("connect4", side) or "human_red"
                )
                if normalized_side == "random":
                    normalized_side = secrets.choice(("human_red", "bot_red"))
                human_color = (
                    CONNECT4_RED
                    if normalized_side == "human_red"
                    else CONNECT4_YELLOW
                )
                room.game = Connect4Game(
                    human_color=human_color, difficulty=room.difficulty
                )
                side_label = "红" if human_color == CONNECT4_RED else "黄"
            elif room.game_type == "liars_dice":
                room.game = LiarsDiceGame(
                    difficulty=room.difficulty,
                    starting_dice=self.liars_dice_starting_dice,
                    ones_wild=self.liars_dice_ones_wild,
                    first_actor="random",
                )
                side_label = ""
            elif room.game_type == "battleship":
                room.game = BattleshipGame(difficulty=room.difficulty)
                side_label = ""
            elif room.game_type == "mastermind":
                normalized_mode = str(side or "crack").strip().lower()
                mm_mode = "duel" if normalized_mode == "duel" else "crack"
                room.game = MastermindGame(
                    difficulty=room.difficulty, mode=mm_mode
                )
                side_label = ""
            elif room.game_type == "twenty_questions":
                raw_side = str(side or "").strip().lower()
                tq_mode: TwentyQuestionsMode = (
                    "player_host"
                    if raw_side == "player_host"
                    else "bot_host"
                    if raw_side == "bot_host"
                    else room.twenty_questions_mode
                )
                room.twenty_questions_mode = tq_mode
                room.game = TwentyQuestionsGame(
                    mode=tq_mode,
                    max_questions=self.twenty_questions_max_questions,
                    max_hints=self.twenty_questions_max_hints,
                    difficulty=room.difficulty,
                    exclude_answers=tuple(room.twenty_questions_recent_answers),
                )
                if tq_mode == "bot_host" and room.game.concept is not None:
                    room.twenty_questions_recent_answers.append(
                        room.game.concept.answer
                    )
                    del room.twenty_questions_recent_answers[:-20]
                side_label = ""
            elif room.game_type == "fate_roulette":
                room.game = FateRouletteGame(
                    difficulty=room.difficulty,
                    starting_hp=self.fate_roulette_starting_hp,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "ludo":
                room.game = LudoGame(
                    difficulty=room.difficulty,
                    planes_per_side=self.ludo_planes_per_side,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "liars_bar":
                room.game = LiarsBarGame(
                    difficulty=room.difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "old_maid":
                room.game = OldMaidGame(
                    difficulty=room.difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "custom_board":
                allow_cb_edit = (
                    True
                    if room.source == "private"
                    else self.custom_board_allow_group_custom_edit
                )
                preset_id = (
                    "blank"
                    if allow_cb_edit and str(side or "").strip().lower() == "blank"
                    else "cozy_daily"
                )
                room.game = CustomBoardGame(
                    difficulty=room.difficulty,
                    preset_id=preset_id,
                    allow_custom_edit=allow_cb_edit,
                )
                side_label = ""
            elif room.game_type == "truth_or_dare":
                try:
                    tod_tier = (
                        normalize_tod_tier(side)
                        if str(side or "").strip().lower()
                        in {"chill", "fun", "sweet", "custom"}
                        else self.truth_or_dare_default_tier
                    )
                except ValueError:
                    tod_tier = self.truth_or_dare_default_tier
                tod_max_tier: TodTier = (
                    self.truth_or_dare_group_max_tier
                    if room.source == "group"
                    else "custom"
                )
                room.game = TruthOrDareGame(
                    difficulty=room.difficulty,
                    tier=tod_tier,
                    max_tier=tod_max_tier,
                )
                side_label = ""
            elif room.game_type == "hanabi":
                room.game = HanabiGame(
                    difficulty=room.difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "bomb_defusal":
                room.game = BombDefusalGame(
                    difficulty=room.difficulty,
                    time_limit_seconds=self.bomb_defusal_time_limit_seconds,
                )
                side_label = ""
            elif room.game_type == "boss_raid":
                room.game = BossRaidGame(difficulty=room.difficulty)
                side_label = ""
            elif room.game_type == "coop_minesweeper":
                room.game = CoopMinesweeperGame(
                    difficulty=room.difficulty,
                    auto_assist=True,
                )
                side_label = ""
            elif room.game_type == "codenames_duet":
                room.game = CodenamesDuetGame(
                    difficulty=room.difficulty,
                    max_turns=self.codenames_duet_max_turns,
                    first_role="human_guess",
                    auto_opening_clue=True,
                )
                side_label = ""
            elif room.game_type == "the_mind":
                room.game = TheMindGame(
                    difficulty=room.difficulty,
                    max_level=self.the_mind_max_level,
                )
                side_label = ""
            elif room.game_type == "laser_chess":
                room.game = LaserChessGame(
                    difficulty=room.difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "azul":
                room.game = AzulGame(
                    difficulty=room.difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "chain_reaction":
                room.game = ChainReactionGame(
                    difficulty=room.difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "tsuro":
                room.game = TsuroGame(
                    difficulty=room.difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif room.game_type == "peggle":
                chosen_board = self._resolve_peggle_board(board_id, side)
                room.game = PeggleGame(
                    difficulty=room.difficulty,
                    board_id=chosen_board,
                    first_actor="human",
                    human_shots=self.peggle_shots_per_side,
                    bot_shots=self.peggle_shots_per_side,
                )
                side_label = ""
            elif room.game_type == "pig_dice":
                room.game = PigDiceGame(
                    difficulty=room.difficulty,
                    target_score=self.pig_dice_target_score,
                )
                side_label = ""
            elif room.game_type == "draw_guess":
                room.game = DrawGuessGame(
                    difficulty=room.difficulty,
                    max_guesses=self.draw_guess_max_guesses,
                    duration_seconds=self.draw_guess_duration_seconds,
                )
                side_label = ""
            elif room.game_type == "blackjack":
                room.game = BlackjackGame.deal(
                    difficulty=room.difficulty,
                    player_numbers=[
                        room.visitors[seat.visitor_token].number
                        for seat in room.multiplayer.seats
                        if seat.visitor_token in room.visitors
                    ],
                )
                room.multiplayer.current_turn_index = 0
                side_label = ""
            elif room.game_type in PARTY_V10_GAMES:
                room.party_defaults = self._party_defaults_dict()
                room.game = self._create_party_game_locked(
                    room, room.game_type, options=options
                )
                self._step_party_ai_locked(room.game)
                side_label = ""
            elif room.game_type in V13_DUEL_GAMES:
                room.set_game(
                    self._create_v13_duel_game_locked(
                        room, room.game_type, side=side, options=options
                    )
                )
                side_label = ""
            elif room.game_type in V13_MULTI_GAMES:
                room.party_defaults = self._party_defaults_dict()
                room.set_game(
                    self._create_v13_multi_game_locked(
                        room, room.game_type, options=options
                    )
                )
                side_label = ""
            elif room.game_type in V15_DUEL_GAMES:
                room.set_game(
                    self._create_v15_duel_game_locked(
                        room, room.game_type, options=options
                    )
                )
                side_label = ""
            elif room.game_type in V15_MULTI_GAMES:
                room.party_defaults = self._party_defaults_dict()
                room.set_game(
                    self._create_v15_multi_game_locked(
                        room, room.game_type, options=options
                    )
                )
                side_label = ""
            elif room.game_type in V20_DUEL_GAMES:
                room.set_game(
                    self._create_v20_duel_game_locked(
                        room, room.game_type, options=options
                    )
                )
                side_label = ""
            elif room.game_type in V20_MULTI_GAMES:
                room.party_defaults = self._party_defaults_dict()
                room.set_game(
                    self._create_v20_multi_game_locked(
                        room, room.game_type, options=options
                    )
                )
                side_label = ""
            else:
                room.game = TurtleSoupGame(
                    difficulty=room.difficulty,
                    max_hints=self.turtle_soup_max_hints,
                    content_level=self.turtle_soup_content_level,
                    mode=room.turtle_soup_mode,
                )
                side_label = ""
            if not isinstance(room.game, V13_GAME_CLASSES):
                room.v13_game = None
            if not isinstance(room.game, V15_GAME_CLASSES):
                room.v15_game = None
            if not isinstance(room.game, V20_GAME_CLASSES):
                room.v20_game = None
            room.recent_unlocked_badges.clear()
            room.status = "active"
            room.touch()
            if isinstance(room.game, TurtleSoupGame):
                room.add_message(
                    "system",
                    "Bot 正在准备一道新的海龟汤。"
                    if room.game.mode == "bot_host"
                    else "玩家出题模式开始，请当前玩家提供第一条公开线索。",
                )
            elif isinstance(room.game, PigDiceGame):
                first = "玩家" if room.game.turn == "human" else "Bot"
                room.add_message(
                    "system",
                    f"新一局贪心骰子开始，由{first}先掷，目标 {room.game.target_score} 分。",
                )
            elif isinstance(room.game, LiarsDiceGame):
                first = "玩家" if room.game.turn == "human" else "Bot"
                wild_note = "1点默认万能" if room.game.ones_wild else "纯点数斋局"
                room.add_message(
                    "system",
                    f"新一局大话骰开始，每人 {room.game.starting_dice} 颗骰子（{wild_note}），由{first}先叫。",
                )
            elif isinstance(room.game, BattleshipGame):
                room.add_message(
                    "system",
                    "新一局海战棋开始，请调整舰队阵型后点击「舰队就绪 · 开战」。",
                )
            elif isinstance(room.game, MastermindGame):
                room.add_message(
                    "system",
                    "新一局珠玑妙算（双人互破竞速）开始，请先设定你的 4 色密码。"
                    if room.game.mode == "duel"
                    else f"新一局珠玑妙算开始，请在 {room.game.max_attempts} 次内破译 Bot 的 4 色密码。",
                )
            elif isinstance(room.game, TwentyQuestionsGame):
                if room.game.mode == "bot_host":
                    room.add_message(
                        "system",
                        f"新一局 20 问开始（分类：{room.game.category}），开场线索：{room.game.starter_clue}",
                    )
                else:
                    opening = default_opening_question()
                    room.game.record_bot_turn("question", opening, heat=10)
                    room.add_message(
                        "system",
                        "新一局 20 问（你来想词、我来猜）开始，想好一样东西后用左侧按钮回答我吧。",
                    )
            elif isinstance(room.game, FateRouletteGame):
                room.add_message(
                    "system",
                    f"新一局命运轮盘开始！双方各 {room.game.max_hp} 点护盾，"
                    f"首轮装填 {room.game.live_remaining} 实弹 / {room.game.blank_remaining} 空弹。",
                )
            elif isinstance(room.game, LudoGame):
                room.add_message(
                    "system",
                    f"新一局飞行棋开始！每方 {room.game.planes_per_side} 架飞机，掷出 6 点即可起飞并获得连掷。",
                )
            elif isinstance(room.game, LiarsBarGame):
                room.add_message(
                    "system",
                    f"新一局骗子酒馆开始！本轮目标牌面：{room.game.target_rank}，请选择 1–3 张手牌暗出。",
                )
            elif isinstance(room.game, OldMaidGame):
                room.add_message(
                    "system",
                    "新一局抽鬼牌开始！已自动丢弃初始对子，请点击 Bot 的一张牌面抽取。",
                )
            elif isinstance(room.game, CustomBoardGame):
                room.add_message(
                    "system",
                    f"新一局自定义冒险棋（{room.game.template_name}）开始，掷骰子出发吧！",
                )
            elif isinstance(room.game, TruthOrDareGame):
                room.add_message(
                    "system",
                    "新一局真心话大冒险开始！转动转盘或直接选择挑战对象吧。",
                )
            elif isinstance(room.game, HanabiGame):
                room.add_message(
                    "system",
                    "新一局烟花协奏开始！你们只能看见对方的手牌，默契配合把 5 色烟花从 1 燃放到 5 吧。",
                )
            elif isinstance(room.game, BombDefusalGame):
                room.add_message(
                    "system",
                    f"新一局双人拆弹开始！共 {room.game.total_modules} 个待拆模块、限时 {room.game.time_limit_seconds} 秒，"
                    "可点击「向搭档报读面板」获取核验手册步骤。",
                )
            elif isinstance(room.game, BossRaidGame):
                room.add_message(
                    "system",
                    f"新一局秘境共斗开始！第 {room.game.stage} 关首领「{room.game.boss_name}」现身（HP {room.game.boss_max_hp}），"
                    "与搭档默契出牌蓄力羁绊必杀吧！",
                )
            elif isinstance(room.game, CoopMinesweeperGame):
                room.add_message(
                    "system",
                    f"新一局协力扫雷开始！雷区 {room.game.rows}×{room.game.cols} 共 {room.game.total_mines} 颗雷，"
                    f"共有 {room.game.shields} 面护盾，随时可呼叫搭档推理协防。",
                )
            elif isinstance(room.game, CodenamesDuetGame):
                opening = room.game.active_clue or {}
                clue_hint = (
                    f"搭档开场暗号：「{opening.get('word')}」× {opening.get('count')}。"
                    if opening.get("word")
                    else "准备开始交替出暗号猜词。"
                )
                room.add_message(
                    "system",
                    f"新一局双人代号开始！共 {room.game.max_turns} 回合找出全部 {room.game.agents_total} 名特工，避开黑牌杀手。{clue_hint}",
                )
            elif isinstance(room.game, TheMindGame):
                room.add_message(
                    "system",
                    f"新一局心灵感应开始！共 {room.game.max_level} 关（第 1 关每人 1 张牌），"
                    "不报具体数字，凭默契由小到大共同出牌吧！",
                )
            elif isinstance(room.game, LaserChessGame):
                room.add_message(
                    "system",
                    "新一局星镜折射开始！你执翡翠阵营先手，移动或旋转镜面后激光塔将自动开火，击毁对方核心获胜。",
                )
            elif isinstance(room.game, AzulGame):
                room.add_message(
                    "system",
                    "新一局琉璃花窗开始！请从 5 座工坊或中央展台挑选同色琉璃放入备料槽，率先完成整行触发终局计分。",
                )
            elif isinstance(room.game, ChainReactionGame):
                room.add_message(
                    "system",
                    "新一局量子链爆开始！在空格或己方格充能，达到临界值即引发连锁引爆并同化邻格能量球。",
                )
            elif isinstance(room.game, TsuroGame):
                room.add_message(
                    "system",
                    "新一局星河航道开始！从手牌选择并旋转星轨板块铺设在飞船前方，守住航道或诱敌出界获胜。",
                )
            elif isinstance(room.game, PeggleGame):
                room.add_message(
                    "system",
                    f"新一局星辉弹珠开始！当前星图「{room.game.board_name}」（共 {room.game.total_cores} 颗星核），"
                    f"每方 {room.game.human_shots} 发弹珠，拖动瞄准线发射吧！",
                )
            elif isinstance(room.game, DrawGuessGame):
                room.add_message(
                    "system",
                    f"你画我猜开始。玩家有 {room.game.duration_seconds} 秒作画，"
                    f"可让 Bot 猜 {room.game.max_guesses} 次。",
                )
            elif isinstance(room.game, BlackjackGame):
                room.add_message(
                    "system",
                    "新一局二十一点开始，Bot 是庄家。轮到当前玩家要牌或停牌。",
                )
            elif isinstance(room.game, PARTY_V10_GAME_CLASSES):
                room.add_message("system", self._party_start_message(room.game))
            elif isinstance(room.game, V13_GAME_CLASSES):
                room.add_message("system", self._v13_start_message(room.game))
            elif isinstance(room.game, V15_GAME_CLASSES):
                room.add_message("system", self._v15_start_message(room.game))
            elif isinstance(room.game, V20_GAME_CLASSES):
                room.add_message("system", self._v20_start_message(room, room.game))
            else:
                room.add_message(
                    "system",
                    f"新对局开始，玩家执{side_label}，Bot 使用{self._difficulty_label(room.difficulty)}棋力。",
                )
        if isinstance(room.game, TurtleSoupGame) and room.game.mode == "bot_host":
            await self._emit("soup_generation_requested", room, {})
            return
        if isinstance(room.game, TurtleSoupGame):
            async with room.lock:
                self._reset_turn_deadline(room)
        if isinstance(room.game, BlackjackGame):
            async with room.lock:
                if not room.game.finished:
                    self._advance_blackjack_turn(room)
                self._reset_turn_deadline(room)
            if room.game.finished:
                await self._finish_game(room)
                return
            if room.game.all_players_done():
                await self._blackjack_dealer_turn(room)
                return
        if isinstance(room.game, PARTY_V10_GAME_CLASSES):
            if room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"party": True})
            await self._maybe_dispatch_party_ai_speeches(room)
            return
        if isinstance(room.game, V13_DUEL_GAME_CLASSES):
            await self._advance_v13_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"v13": True})
            return
        if isinstance(room.game, V13_MULTI_GAME_CLASSES):
            await self._advance_v13_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"party": True, "v13": True})
            return
        if isinstance(room.game, V15_DUEL_GAME_CLASSES):
            await self._advance_v15_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"v15": True})
            return
        if isinstance(room.game, V15_MULTI_GAME_CLASSES):
            await self._advance_v15_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"party": True, "v15": True})
            return
        if isinstance(room.game, V20_DUEL_GAME_CLASSES):
            await self._advance_v20_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"v20": True})
            return
        if isinstance(room.game, V20_MULTI_GAME_CLASSES):
            await self._advance_v20_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"party": True, "v20": True})
            return
        await self._emit("game_started", room, {})
        if self._is_bot_turn(room):
            await self._bot_turn(room)

    async def switch_opening_side(
        self,
        room: GameRoom,
        visitor_token: str,
        side: str,
    ) -> dict[str, Any]:
        """Switch first/second player side before move 1 on classic board games."""
        self.require_game_enabled(room.game_type)
        if room.game_type not in self._CLASSIC_SIDE_GAME_TYPES:
            raise ValueError("当前游戏不支持切换开局先后手")
        normalized_side = self._normalize_classic_side(room.game_type, side)
        if not normalized_side:
            raise ValueError("无效的先后手选项")
        if room.status == "setup":
            await self.start_game(room, visitor_token, normalized_side)
            return {
                "switched": True,
                "started": True,
                "bot_first": self._classic_game_is_bot_first(room.game),
            }
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.multiplayer.enabled:
                raise ValueError("多人房间暂不支持开局后切换先后手")
            if visitor.token != room.player_token:
                raise PermissionError("只有当前玩家可以切换先后手")
            if room.status != "active" or room.game is None or room.game.finished:
                raise ValueError("当前状态不能直接切换先后手，可在再来一局时选择")
            move_count = (
                len(room.game.moves)
                if isinstance(room.game, XiangqiGame)
                else len(getattr(room.game, "history", ()))
            )
            if move_count > 0:
                raise ValueError("本局已经落子，请在本局结束后通过再来一局切换先后手")
            if self._game_is_bot_turn(room.game):
                raise ValueError("Bot 正在先手落子，请稍候")
            if not visitor.is_bot_guest:
                room.consecutive_bot_chats = 0
            room.pending_rematch_side = ""
            resolved = normalized_side
            if room.game_type == "xiangqi":
                engine = self._require_xiangqi_engine()
                if resolved == "random":
                    resolved = secrets.choice(("human_red", "human_black"))
                human_side = XIANGQI_RED if resolved == "human_red" else XIANGQI_BLACK
                room.game = await XiangqiGame.create(
                    engine, human_side=human_side, difficulty=room.difficulty
                )
                side_label = "红" if human_side == XIANGQI_RED else "黑"
            elif room.game_type == "gomoku":
                if resolved == "random":
                    resolved = secrets.choice(("human_black", "bot_black"))
                human_color = BLACK if resolved == "human_black" else WHITE
                room.game = GomokuGame(
                    human_color=human_color, difficulty=room.difficulty
                )
                side_label = "黑" if human_color == BLACK else "白"
            elif room.game_type == "tictactoe":
                if resolved == "random":
                    resolved = secrets.choice(("human_x", "human_o"))
                human_mark = (
                    TICTACTOE_X if resolved == "human_x" else TICTACTOE_NOUGHT
                )
                room.game = TicTacToeGame(
                    human_mark=human_mark, difficulty=room.difficulty
                )
                side_label = "X" if human_mark == TICTACTOE_X else "O"
            elif room.game_type == "othello":
                if resolved == "random":
                    resolved = secrets.choice(("human_black", "bot_black"))
                human_color = (
                    OTHELLO_BLACK if resolved == "human_black" else OTHELLO_WHITE
                )
                room.game = OthelloGame(
                    human_color=human_color, difficulty=room.difficulty
                )
                side_label = "黑" if human_color == OTHELLO_BLACK else "白"
            else:
                if resolved == "random":
                    resolved = secrets.choice(("human_red", "bot_red"))
                human_color = (
                    CONNECT4_RED if resolved == "human_red" else CONNECT4_YELLOW
                )
                room.game = Connect4Game(
                    human_color=human_color, difficulty=room.difficulty
                )
                side_label = "红" if human_color == CONNECT4_RED else "黄"
            bot_first = self._classic_game_is_bot_first(room.game)
            first_actor = "Bot" if bot_first else "玩家"
            room.round_start_message_id = room.next_message_id
            room.add_message(
                "system",
                f"已切换先后手：玩家执{side_label}，由{first_actor}先行。",
            )
            self._reset_turn_deadline(room)
            room.touch()
        await self._emit(
            "game_started",
            room,
            {"side_switched": True, "bot_first": bot_first},
        )
        if self._is_bot_turn(room):
            await self._bot_turn(room)
        return {
            "switched": True,
            "started": False,
            "bot_first": bot_first,
            "side_label": side_label,
        }

    async def player_move(
        self,
        room: GameRoom,
        visitor_token: str,
        *,
        row: int = -1,
        column: int = -1,
        from_row: int = -1,
        from_column: int = -1,
        to_row: int = -1,
        to_column: int = -1,
        interaction: str = "click",
        pair_row: int = -1,
        pair_column: int = -1,
    ) -> None:
        """Apply one authoritative browser move, then calculate the Bot response off-loop."""
        board_event: dict[str, object] = {"actor": "human"}
        follow_up_event: dict[str, object] | None = None
        mode = str(interaction or "click").strip().lower()
        if mode not in {"click", "drag", "drag_pair", "drag_assist"}:
            mode = "click"
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or room.game is None:
                raise ValueError("当前没有正在进行的对局")
            if isinstance(
                room.game,
                (
                    TurtleSoupGame,
                    PigDiceGame,
                    DrawGuessGame,
                    BlackjackGame,
                    LiarsDiceGame,
                    BattleshipGame,
                    MastermindGame,
                    TwentyQuestionsGame,
                    FateRouletteGame,
                    LudoGame,
                    LiarsBarGame,
                    OldMaidGame,
                    CustomBoardGame,
                    TruthOrDareGame,
                    *COOP_V7_GAMES,
                    *SHOWSTOPPER_V9_GAME_CLASSES,
                    *PARTY_V10_GAME_CLASSES,
                    *V13_GAME_CLASSES,
                    *V15_GAME_CLASSES,
                    *V20_GAME_CLASSES,
                ),
            ):
                raise ValueError("当前游戏不使用棋盘落子接口")
            if isinstance(room.game, XiangqiGame):
                await room.game.place_human(
                    self._require_xiangqi_engine(),
                    int(from_row),
                    int(from_column),
                    int(to_row),
                    int(to_column),
                )
            elif isinstance(room.game, GomokuGame):
                game = room.game
                has_guest_bot = any(
                    v.is_bot_guest for v in room.visitors.values()
                )
                playful_allowed = (
                    bool(getattr(self, "gomoku_allow_playful_drag", False))
                    and not room.multiplayer.enabled
                    and not has_guest_bot
                )
                if mode in {"drag_pair", "drag_assist"} and not playful_allowed:
                    raise PermissionError(
                        "当前房间未开启五子棋趣味双子/代 Bot 拖子互动（可在管理台五子棋配置中开启）"
                    )
                if mode == "drag_assist":
                    game.assist_bot_move(int(row), int(column))
                    board_event.update(
                        actor="bot",
                        row=int(row),
                        column=int(column),
                        color=game.bot_color,
                        interaction="drag_assist",
                    )
                elif mode == "drag_pair":
                    placed_second = game.place_pair_atomic(
                        int(row), int(column), int(pair_row), int(pair_column)
                    )
                    board_event.update(
                        actor="human",
                        row=int(row),
                        column=int(column),
                        color=game.human_color,
                        interaction="drag_pair",
                    )
                    if placed_second:
                        follow_up_event = {
                            "actor": "bot",
                            "row": int(pair_row),
                            "column": int(pair_column),
                            "color": game.bot_color,
                            "interaction": "drag_pair",
                        }
                else:
                    # Standard click or own-stone drag: strictly enforces human turn & color.
                    game.place(int(row), int(column), game.human_color)
                    board_event.update(
                        row=int(row),
                        column=int(column),
                        color=game.human_color,
                        interaction="drag" if mode == "drag" else "click",
                    )
            elif isinstance(room.game, TicTacToeGame):
                room.game.place(int(row), int(column), room.game.human_mark)
                board_event.update(
                    row=int(row),
                    column=int(column),
                    color=room.game.human_mark,
                )
            elif isinstance(room.game, OthelloGame):
                room.game.place(int(row), int(column), room.game.human_color)
                board_event.update(
                    row=int(row),
                    column=int(column),
                    color=room.game.human_color,
                    passed_color=room.game.last_passed,
                )
                if room.game.last_passed:
                    passed = (
                        "黑"
                        if room.game.last_passed == OTHELLO_BLACK
                        else "白"
                    )
                    room.add_message(
                        "system", f"{passed}方没有合法落子，本回合跳过。"
                    )
            elif isinstance(room.game, Connect4Game):
                landed_row, landed_col = room.game.drop_disc(
                    int(column), room.game.human_color
                )
                board_event.update(
                    row=landed_row,
                    column=landed_col,
                    color=room.game.human_color,
                )
            else:
                raise ValueError("当前游戏不支持棋盘落子")
            room.touch()
            finished = room.game.finished
        await self._emit("board_changed", room, board_event)
        if follow_up_event is not None:
            await self._emit("board_changed", room, follow_up_event)
        if finished:
            await self._finish_game(room)
            return
        if self._is_bot_turn(room):
            await self._bot_turn(room)

    async def player_dice_action(
        self, room: GameRoom, visitor_token: str, action: str
    ) -> None:
        """Apply one authoritative player action in Pig, then run the Bot turn."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"roll", "hold"}:
            raise ValueError("骰子操作只能是继续掷或收手")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, PigDiceGame):
                raise ValueError("当前没有正在进行的贪心骰子")
            game = room.game
            if game.turn != "human":
                raise ValueError("现在是 Bot 的回合")
            if normalized == "roll":
                game.roll("human")
            else:
                game.hold("human")
            payload = dict(game.history[-1])
            room.touch()
            finished = game.finished
            bot_turn = not finished and game.turn == "bot"
        await self._emit("dice_changed", room, payload)
        if finished:
            await self._finish_game(room)
        elif bot_turn:
            await self._bot_turn(room)

    @staticmethod
    def _liars_dice_apply_bot_locked(
        room: GameRoom, game: LiarsDiceGame
    ) -> dict[str, Any] | None:
        if game.finished or game.phase != "bidding" or game.turn != "bot":
            return None
        decision = game.choose_bot_action()
        if decision.get("action") == "challenge":
            reveal = game.challenge("bot")
            loser_label = "玩家" if reveal.get("loser") == "human" else "Bot"
            room.add_message(
                "system",
                f"Bot 质疑开盅！桌面共有 {reveal.get('actual_count')} 个匹配点数，{loser_label}减少 1 颗骰子。",
            )
            return {"action": "challenge", "reveal": reveal}
        qty = int(decision["quantity"])
        face = int(decision["face"])
        bid = game.bid("bot", qty, face)
        zhai = "（斋局）" if not game.wild_active and game.ones_wild else ""
        room.add_message("system", f"Bot 叫了 {qty} 个 {face}{zhai}。")
        return {"action": "bid", "bid": bid}

    async def player_liars_dice_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        quantity: int | None = None,
        face: int | None = None,
    ) -> dict[str, Any]:
        """Apply one player bid/challenge/next_round in Liar's Dice and run Bot reply."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"bid", "challenge", "next_round"}:
            raise ValueError("大话骰操作只能是 bid、challenge 或 next_round")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, LiarsDiceGame):
                raise ValueError("当前没有正在进行的大话骰")
            game = room.game
            result: dict[str, Any] = {"action": normalized}
            if normalized == "bid":
                if quantity is None or face is None:
                    raise ValueError("叫点数需要提供 quantity 和 face")
                result["bid"] = game.bid("human", int(quantity), int(face))
                bot_res = self._liars_dice_apply_bot_locked(room, game)
                if bot_res is not None:
                    result["bot_action"] = bot_res
            elif normalized == "challenge":
                reveal = game.challenge("human")
                result["reveal"] = reveal
                loser_label = "玩家" if reveal.get("loser") == "human" else "Bot"
                room.add_message(
                    "system",
                    f"玩家开盅质疑！桌面共有 {reveal.get('actual_count')} 个匹配点数，{loser_label}减少 1 颗骰子。",
                )
            else:
                result["round"] = game.next_round()
                bot_res = self._liars_dice_apply_bot_locked(room, game)
                if bot_res is not None:
                    result["bot_action"] = bot_res
            room.touch()
            finished = game.finished
        await self._emit("liars_dice_changed", room, result)
        if finished:
            await self._finish_game(room)
        return result

    async def player_battleship_setup(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        ship_id: str = "",
        row: int | None = None,
        col: int | None = None,
        orientation: str = "h",
    ) -> None:
        """Adjust or confirm the human player's Battleship fleet during setup."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"randomize", "place", "confirm"}:
            raise ValueError("布阵操作只能是 randomize、place 或 confirm")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, BattleshipGame):
                raise ValueError("当前没有正在进行的海战棋")
            game = room.game
            if normalized == "randomize":
                game.randomize_human_fleet()
            elif normalized == "place":
                if row is None or col is None or not ship_id:
                    raise ValueError("放置舰船需要提供 ship_id、row 和 col")
                game.place_human_ship(
                    str(ship_id), int(row), int(col), str(orientation or "h")
                )
            else:
                game.confirm_setup()
                room.add_message(
                    "system", "舰队布阵就绪，海战开始！点击敌方海域开火吧。"
                )
            room.touch()
        await self._emit("battleship_changed", room, {"action": normalized})

    async def player_battleship_fire(
        self,
        room: GameRoom,
        visitor_token: str,
        *,
        row: int,
        col: int,
    ) -> dict[str, Any]:
        """Fire one player shot in Battleship and execute Bot's counter-shot."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, BattleshipGame):
                raise ValueError("当前没有正在进行的海战棋")
            game = room.game
            human_shot = game.fire("human", int(row), int(col))
            if human_shot.get("sunk_ship"):
                ship_name = str(human_shot["sunk_ship"].get("name") or "战舰")
                room.add_message("system", f"命中并击沉了 Bot 的{ship_name}！")
            bot_shot: dict[str, Any] | None = None
            if not game.finished and game.turn == "bot":
                bot_row, bot_col = await asyncio.to_thread(game.choose_bot_shot)
                bot_shot = game.fire("bot", bot_row, bot_col)
                if bot_shot.get("sunk_ship"):
                    ship_name = str(bot_shot["sunk_ship"].get("name") or "战舰")
                    room.add_message("system", f"Bot 击沉了我方{ship_name}！")
            room.touch()
            finished = game.finished
        payload: dict[str, Any] = {
            "human_shot": human_shot,
            "bot_shot": bot_shot,
        }
        await self._emit("battleship_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    async def player_mastermind_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        guess: Any = None,
        code: Any = None,
        mode: str = "",
    ) -> dict[str, Any]:
        """Handle Mastermind mode switch, duel secret setup, or 4-color guess."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"guess", "set_secret", "randomize_secret", "set_mode"}:
            raise ValueError(
                "珠玑妙算操作只能是 guess、set_secret、randomize_secret 或 set_mode"
            )
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, MastermindGame):
                raise ValueError("当前没有正在进行的珠玑妙算")
            game = room.game
            payload: dict[str, Any] = {"action": normalized}
            if normalized == "set_mode":
                target_mode = str(mode or "").strip().lower()
                payload["result"] = game.set_mode(target_mode)  # type: ignore[arg-type]
                room.add_message(
                    "system",
                    "珠玑妙算已切换为双人互破竞速模式，请设定你的 4 色密码。"
                    if target_mode == "duel"
                    else "珠玑妙算已切换为单人破译模式。",
                )
            elif normalized == "set_secret":
                if not isinstance(code, list):
                    raise ValueError("密码必须是长度为 4 的颜色索引数组")
                game.set_human_secret(code)
                room.add_message("system", "你的秘密组合已锁定，双人互破竞速开始！")
            elif normalized == "randomize_secret":
                game.set_human_secret(None)
                room.add_message("system", "已随机生成你的秘密组合，竞速开始！")
            else:
                if not isinstance(guess, list):
                    raise ValueError("猜测必须是长度为 4 的颜色索引数组")
                human_res = game.submit_human_guess(guess)
                payload["human_guess"] = human_res
                if not game.finished and game.mode == "duel":
                    bot_res = await asyncio.to_thread(game.step_bot_guess)
                    payload["bot_guess"] = bot_res
            room.touch()
            finished = game.finished
        await self._emit("mastermind_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    async def begin_twenty_questions_ask(
        self, room: GameRoom, visitor_token: str, text: str
    ) -> tuple[TwentyQuestionsGame, str, dict[str, Any] | None]:
        """Validate a 20Q ask/guess; resolve exact answers immediately at 0 tokens."""
        cleaned = clean_20q_text(text, limit=200)
        fast_entry: dict[str, Any] | None = None
        finished = False
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("只有玩家席可以推进 20 问")
            if room.status != "active" or not isinstance(
                room.game, TwentyQuestionsGame
            ):
                raise ValueError("当前没有正在进行的 20 问")
            game = room.game
            if game.mode != "bot_host":
                raise ValueError("当前是玩家想词模式，请使用下方判定按钮回答 Bot")
            if game.finished:
                raise ValueError("本局 20 问已经结束")
            if game.processing:
                raise ValueError("Bot 正在思考上一条提问")
            fast_entry = game.submit_fast_guess(cleaned)
            if fast_entry is not None:
                room.touch()
                finished = game.finished
            else:
                game.begin_processing()
                room.touch()
        if finished:
            await self._finish_game(room)
        return game, cleaned, fast_entry

    async def resolve_twenty_questions_ask(
        self,
        room: GameRoom,
        game: TwentyQuestionsGame,
        question: str,
        *,
        verdict: str,
        heat: int | None,
        tag: str = "",
        reply: str = "",
        solved: bool = False,
    ) -> dict[str, Any]:
        async with room.lock:
            if room.game is not game or room.status != "active":
                raise RuntimeError("房间状态已变化，请刷新查看")
            entry = game.record_question_turn(
                question,
                verdict=verdict,
                heat=heat,
                tag=tag,
                reply=reply,
                solved=solved,
            )
            room.touch()
            finished = game.finished
        if finished:
            await self._finish_game(room)
        return entry

    async def cancel_twenty_questions_processing(
        self, room: GameRoom, game: TwentyQuestionsGame, reason: str = ""
    ) -> None:
        async with room.lock:
            if room.game is game:
                game.cancel_processing(reason)

    async def request_twenty_questions_hint(
        self, room: GameRoom, visitor_token: str
    ) -> str:
        """Reveal one progressive curated hint at 0 LLM tokens."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("只有玩家席可以申请提示")
            if room.status != "active" or not isinstance(
                room.game, TwentyQuestionsGame
            ):
                raise ValueError("当前没有正在进行的 20 问")
            hint = room.game.request_hint()
            room.touch()
            return hint

    async def record_twenty_questions_verdict(
        self,
        room: GameRoom,
        visitor_token: str,
        verdict: str,
        *,
        note: str = "",
    ) -> tuple[TwentyQuestionsGame, dict[str, Any], bool]:
        """Record a player_host verdict tap and reserve Bot's next question slot."""
        finished = False
        needs_bot_turn = False
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("只有玩家席可以回答 Bot 的提问")
            if room.status != "active" or not isinstance(
                room.game, TwentyQuestionsGame
            ):
                raise ValueError("当前没有正在进行的 20 问")
            game = room.game
            if game.mode != "player_host":
                raise ValueError("当前不是玩家想词、Bot 来猜模式")
            if game.processing:
                raise ValueError("Bot 正在思考下一个问题")
            entry = game.record_player_verdict(verdict, note=note)
            room.touch()
            finished = game.finished
            if not finished:
                game.begin_processing()
                needs_bot_turn = True
        if finished:
            await self._finish_game(room)
        return game, entry, needs_bot_turn

    async def resolve_twenty_questions_bot_turn(
        self,
        room: GameRoom,
        game: TwentyQuestionsGame,
        *,
        kind: Literal["question", "guess"],
        text: str,
        heat: int | None = None,
    ) -> dict[str, Any]:
        async with room.lock:
            if room.game is not game or room.status != "active":
                raise RuntimeError("房间状态已变化")
            entry = game.record_bot_turn(kind, text, heat=heat)
            room.touch()
            return entry

    async def switch_twenty_questions_mode(
        self, room: GameRoom, visitor_token: str, mode: str
    ) -> None:
        """Switch 20 Questions between bot_host and player_host cleanly."""
        target = normalize_20q_mode(mode)
        async with room.lock:
            if visitor_token:
                visitor = self._visitor(room, visitor_token)
                if visitor.token != room.player_token:
                    raise PermissionError("只有玩家席可以切换 20 问模式")
            if room.game_type != "twenty_questions":
                raise ValueError("当前房间不是 20 问")
            room.twenty_questions_mode = target
            room.recent_unlocked_badges.clear()
            room.game = TwentyQuestionsGame(
                mode=target,
                max_questions=self.twenty_questions_max_questions,
                max_hints=self.twenty_questions_max_hints,
                difficulty=room.difficulty,
                exclude_answers=tuple(room.twenty_questions_recent_answers),
            )
            room.status = "active"
            if target == "bot_host" and room.game.concept is not None:
                room.twenty_questions_recent_answers.append(
                    room.game.concept.answer
                )
                del room.twenty_questions_recent_answers[:-20]
                room.add_message(
                    "system",
                    f"20 问已切换为 Bot 想词（分类：{room.game.category}），开场线索：{room.game.starter_clue}",
                )
            else:
                opening = default_opening_question()
                room.game.record_bot_turn("question", opening, heat=10)
                room.add_message(
                    "system",
                    "20 问已切换为你来想词、我来猜！在心里想好一样东西并用左侧按钮回答我吧。",
                )
            room.touch()
        await self._emit("game_switched", room, {"twenty_questions_mode": target})

    async def player_fate_roulette_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        target: str = "",
        slot_index: int | None = None,
    ) -> dict[str, Any]:
        """Execute one player item/shot in Fate Roulette and run Bot's turn loop."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"shoot", "use_item"}:
            raise ValueError("命运轮盘操作只能是 shoot 或 use_item")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(
                room.game, FateRouletteGame
            ):
                raise ValueError("当前没有正在进行的命运轮盘")
            game = room.game
            if normalized == "use_item":
                if slot_index is None:
                    raise ValueError("使用道具需要提供 slot_index")
                event = game.use_item("human", int(slot_index))
                item_name = str(event.get("item_name") or event.get("item") or "道具")
                ejected_shell = event.get("ejected_shell") or event.get("ejected")
                if event.get("item") == "ejector" and ejected_shell:
                    shell_zh = "实弹" if ejected_shell == "live" else "空弹"
                    room.add_message(
                        "system", f"玩家使用了退膛器，弹出一发{shell_zh}。"
                    )
                else:
                    room.add_message("system", f"玩家使用了{item_name}。")
            else:
                if not target:
                    raise ValueError("射击需要指定目标（self 或 opponent）")
                event = game.shoot("human", target)
                shell_zh = "实弹" if event.get("shell") == "live" else "空弹"
                tgt_zh = (
                    "自己"
                    if event.get("target") == "self"
                    or event.get("target_actor") == "human"
                    else "Bot"
                )
                dmg = int(event.get("damage") or 0)
                room.add_message(
                    "system",
                    f"玩家朝{tgt_zh}扣动扳机：{shell_zh}"
                    + (f"（造成 {dmg} 点伤害）！" if dmg else "。"),
                )
            bot_events: list[dict[str, Any]] = []
            steps = 0
            while not game.finished and game.turn == "bot" and steps < 20:
                steps += 1
                decision = game.choose_bot_action()
                if decision.get("action") == "use_item":
                    b_ev = game.use_item("bot", int(decision["slot_index"]))
                    bot_events.append(b_ev)
                    b_name = str(b_ev.get("item_name") or "道具")
                    b_ejected = b_ev.get("ejected_shell") or b_ev.get("ejected")
                    if b_ev.get("item") == "ejector" and b_ejected:
                        s_zh = "实弹" if b_ejected == "live" else "空弹"
                        room.add_message("system", f"Bot 使用了退膛器，弹出一发{s_zh}。")
                    else:
                        room.add_message("system", f"Bot 使用了{b_name}。")
                else:
                    b_ev = game.shoot("bot", str(decision.get("target") or "opponent"))
                    bot_events.append(b_ev)
                    s_zh = "实弹" if b_ev.get("shell") == "live" else "空弹"
                    t_zh = (
                        "自己"
                        if b_ev.get("target") == "self"
                        or b_ev.get("target_actor") == "bot"
                        else "玩家"
                    )
                    dmg = int(b_ev.get("damage") or 0)
                    room.add_message(
                        "system",
                        f"Bot 朝{t_zh}扣动扳机：{s_zh}"
                        + (f"（造成 {dmg} 点伤害）！" if dmg else "。"),
                    )
            room.touch()
            finished = game.finished
        payload: dict[str, Any] = {"event": event, "bot_events": bot_events}
        await self._emit("fate_roulette_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    async def player_ludo_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        plane_index: int | None = None,
    ) -> dict[str, Any]:
        """Execute one Ludo roll or plane move and run Bot's turn loop."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"roll", "move"}:
            raise ValueError("飞行棋操作只能是 roll 或 move")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, LudoGame):
                raise ValueError("当前没有正在进行的飞行棋")
            game = room.game
            if normalized == "roll":
                event = game.roll("human")
                if event.get("three_sixes_forfeit"):
                    room.add_message("system", "玩家连续掷出 3 个 6，本回合跳过。")
                elif event.get("auto_passed"):
                    room.add_message(
                        "system", f"玩家掷出 {event.get('roll')} 点，暂无可动飞机。"
                    )
            else:
                if plane_index is None:
                    raise ValueError("移动飞机需要提供 plane_index")
                event = game.move_plane("human", int(plane_index))
                if event.get("bumped"):
                    room.add_message("system", "玩家撞落了 Bot 的飞机，将其送回停机坪！")
                elif event.get("shortcut"):
                    room.add_message("system", "玩家触发飞跃捷径，一口气飞过 12 格！")
            bot_events: list[dict[str, Any]] = []
            steps = 0
            while not game.finished and game.turn == "bot" and steps < 12:
                steps += 1
                if game.phase == "roll":
                    r_ev = game.roll("bot")
                    bot_events.append(r_ev)
                    if r_ev.get("auto_passed"):
                        continue
                if not game.finished and game.turn == "bot" and game.phase == "move":
                    idx = game.choose_bot_plane()
                    m_ev = game.move_plane("bot", idx)
                    bot_events.append(m_ev)
                    if m_ev.get("bumped"):
                        room.add_message("system", "Bot 撞落了你的飞机，送回停机坪！")
                    elif m_ev.get("shortcut"):
                        room.add_message("system", "Bot 触发了飞跃捷径！")
            room.touch()
            finished = game.finished
        payload: dict[str, Any] = {"event": event, "bot_events": bot_events}
        await self._emit("ludo_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    @staticmethod
    def _liars_bar_apply_bot_locked(
        room: GameRoom, game: LiarsBarGame
    ) -> dict[str, Any] | None:
        if game.finished or game.phase != "playing" or game.turn != "bot":
            return None
        decision = game.choose_bot_action()
        if decision.get("action") == "call_liar":
            reveal = game.call_liar("bot")
            loser_zh = "玩家" if reveal.get("loser") == "human" else "Bot"
            outcome_zh = "触发致命弹仓！" if reveal.get("lethal") else "惊险过关！"
            room.add_message(
                "system",
                f"Bot 喊了「骗子！」翻牌结果：{loser_zh}扣动命运轮盘——{outcome_zh}",
            )
            return {"action": "call_liar", "reveal": reveal}
        indices = list(decision.get("card_indices") or [])
        play_ev = game.play_cards("bot", indices)
        room.add_message(
            "system",
            f"Bot 暗出了 {play_ev.get('count')} 张牌，宣称都是 {play_ev.get('claimed_rank')}。",
        )
        return {"action": "play", "event": play_ev}

    async def player_liars_bar_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        card_indices: Any = None,
    ) -> dict[str, Any]:
        """Execute play/call_liar/next_round in Liar's Bar and run Bot's reply."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"play", "call_liar", "next_round"}:
            raise ValueError("骗子酒馆操作只能是 play、call_liar 或 next_round")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, LiarsBarGame):
                raise ValueError("当前没有正在进行的骗子酒馆")
            game = room.game
            result: dict[str, Any] = {"action": normalized}
            if normalized == "play":
                if not isinstance(card_indices, list):
                    raise ValueError("暗出牌需要提供 card_indices 数组")
                result["event"] = game.play_cards("human", card_indices)
                bot_res = self._liars_bar_apply_bot_locked(room, game)
                if bot_res is not None:
                    result["bot_action"] = bot_res
            elif normalized == "call_liar":
                reveal = game.call_liar("human")
                result["reveal"] = reveal
                loser_zh = "玩家" if reveal.get("loser") == "human" else "Bot"
                outcome_zh = "触发致命弹仓！" if reveal.get("lethal") else "惊险过关！"
                room.add_message(
                    "system",
                    f"玩家喊了「骗子！」翻牌结果：{loser_zh}扣动命运轮盘——{outcome_zh}",
                )
            else:
                result["round"] = game.next_round()
                room.add_message(
                    "system",
                    f"骗子酒馆第 {game.round_number} 轮开始，新目标牌面：{game.target_rank}。",
                )
                bot_res = self._liars_bar_apply_bot_locked(room, game)
                if bot_res is not None:
                    result["bot_action"] = bot_res
            room.touch()
            finished = game.finished
        await self._emit("liars_bar_changed", room, result)
        if finished:
            await self._finish_game(room)
        return result

    async def player_old_maid_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        slot_index: int | None = None,
    ) -> dict[str, Any]:
        """Execute Old Maid draw or hand shuffle and run Bot's counter-draw."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"draw", "shuffle"}:
            raise ValueError("抽鬼牌操作只能是 draw 或 shuffle")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, OldMaidGame):
                raise ValueError("当前没有正在进行的抽鬼牌")
            game = room.game
            if normalized == "shuffle":
                game.shuffle_hand("human")
                room.touch()
                return {"action": "shuffle"}
            if slot_index is None:
                raise ValueError("抽牌需要提供 slot_index")
            event = game.draw_card("human", int(slot_index))
            bot_event: dict[str, Any] | None = None
            if not game.finished and game.turn == "bot":
                bot_slot = game.choose_bot_draw()
                bot_event = game.draw_card("bot", bot_slot)
            room.touch()
            finished = game.finished
        payload: dict[str, Any] = {
            "action": "draw",
            "event": event,
            "bot_event": bot_event,
        }
        await self._emit("old_maid_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    async def player_custom_board_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        preset_id: str = "",
        template: Any = None,
        index: int | None = None,
        title: str = "",
        text: str = "",
        effect: str = "none",
        value: int = 0,
        skipped: bool = False,
    ) -> dict[str, Any]:
        """Execute one paced Custom Board action (roll, bot_roll, ack, skip_event, DIY)."""
        normalized = str(action or "").strip().lower()
        if normalized not in {
            "roll",
            "bot_roll",
            "ack",
            "skip_event",
            "apply_preset",
            "apply_template",
            "edit_cell",
        }:
            raise ValueError(
                "自定义冒险棋操作只能是 roll、bot_roll、ack、skip_event、apply_preset、apply_template 或 edit_cell"
            )
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(
                room.game, CustomBoardGame
            ):
                raise ValueError("当前没有正在进行的自定义冒险棋")
            game = room.game
            payload: dict[str, Any] = {"action": normalized}
            prompt_events: list[dict[str, Any]] = []
            if normalized == "apply_preset":
                game.apply_preset(preset_id or "cozy_daily")
                room.add_message(
                    "system", f"已切换棋盘模板：{game.template_name}，进度已重置。"
                )
            elif normalized == "apply_template":
                if not isinstance(template, Mapping):
                    raise ValueError("自定义模板必须是 JSON 对象")
                game.apply_template(template)
                room.add_message(
                    "system", f"已应用自定义棋盘：{game.template_name}，新对局开始！"
                )
            elif normalized == "edit_cell":
                if index is None:
                    raise ValueError("编辑格子需要提供 index")
                cell = game.edit_cell(
                    int(index), title=title, text=text, effect=effect, value=value
                )
                payload["cell"] = cell
            elif normalized in {"ack", "skip_event"}:
                ack_res = game.ack_event(
                    skipped=(normalized == "skip_event" or bool(skipped))
                )
                payload["ack"] = ack_res
            elif normalized == "bot_roll":
                b_ev = game.roll("bot")
                payload["event"] = b_ev
                payload["bot_events"] = [b_ev]
                if b_ev.get("prompt"):
                    b_prompt = b_ev.get("prompt")
                    prompt_events.append(
                        {
                            "actor": "bot",
                            "cell": b_prompt,
                            "event_id": game.event_id,
                        }
                    )
                    if isinstance(b_prompt, Mapping):
                        cell_no = int(b_prompt.get("index", b_ev.get("final_pos", 0))) + 1
                        p_title = str(b_prompt.get("title") or "互动格")[:24]
                        p_text = str(b_prompt.get("text") or "")[:120]
                        room.add_message(
                            "system",
                            f"{room.bot_name} 踩中第 {cell_no} 格互动「{p_title}」：{p_text}",
                        )
                payload["prompt_events"] = prompt_events
            else:
                event = game.roll("human")
                payload["event"] = event
                if event.get("prompt"):
                    h_prompt = event.get("prompt")
                    prompt_events.append(
                        {
                            "actor": "human",
                            "cell": h_prompt,
                            "event_id": game.event_id,
                        }
                    )
                    if isinstance(h_prompt, Mapping):
                        cell_no = int(h_prompt.get("index", event.get("final_pos", 0))) + 1
                        p_title = str(h_prompt.get("title") or "互动格")[:24]
                        p_text = str(h_prompt.get("text") or "")[:120]
                        room.add_message(
                            "system",
                            f"你踩中第 {cell_no} 格互动「{p_title}」：{p_text}（轮到你在聊天室互动）",
                        )
                payload["bot_events"] = []
                payload["prompt_events"] = prompt_events
            payload["turn_phase"] = game.turn_phase
            room.touch()
            finished = game.finished
        await self._emit("custom_board_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    async def player_truth_or_dare_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        target: str = "",
        kind: str = "",
        tier: str = "",
        custom_cards: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute one Truth or Dare turn step or finish session."""
        normalized = str(action or "").strip().lower()
        if normalized not in {
            "spin",
            "pick_target",
            "choose_kind",
            "reroll",
            "complete",
            "skip",
            "set_tier",
            "finish",
        }:
            raise ValueError("不支持的真心话大冒险操作")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(
                room.game, TruthOrDareGame
            ):
                raise ValueError("当前没有正在进行的真心话大冒险")
            game = room.game
            res: dict[str, Any] = {}
            if normalized == "spin":
                res = game.spin("human")
            elif normalized == "pick_target":
                res = game.pick_target(target)
            elif normalized == "choose_kind":
                res = game.choose_kind(kind)
                kind_zh = "真心话" if res.get("kind") == "truth" else "大冒险"
                tgt_zh = "Bot" if res.get("target") == "bot" else "玩家"
                room.add_message(
                    "system",
                    f"第 {res.get('round_number')} 轮 · {tgt_zh}抽到{kind_zh}：{res.get('card')}",
                )
            elif normalized == "reroll":
                res = game.reroll()
                kind_zh = "真心话" if res.get("kind") == "truth" else "大冒险"
                room.add_message(
                    "system", f"已换一题（{kind_zh}）：{res.get('card')}"
                )
            elif normalized == "complete":
                res = game.complete_round(skipped=False)
            elif normalized == "skip":
                res = game.complete_round(skipped=True)
            elif normalized == "set_tier":
                res = game.set_tier(tier or game.tier, custom_cards=custom_cards)
            else:
                res = game.finish_session()
            room.touch()
            finished = game.finished
            emit_payload: dict[str, Any] = {
                "action": normalized,
                "result": res,
                "prompt_id": game.prompt_id,
                "awaiting_bot_reply": game.awaiting_bot_reply,
                "target": game.current_target,
                "kind": game.current_kind,
                "card": game.current_card,
            }
        await self._emit("truth_or_dare_changed", room, emit_payload)
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res}

    @staticmethod
    def _hanabi_apply_bot_locked(
        room: GameRoom, game: HanabiGame
    ) -> dict[str, Any] | None:
        if game.finished or game.turn != "bot":
            return None
        choice = game.choose_bot_action()
        act = str(choice.get("action") or "")
        if act == "give_clue":
            ctype = str(choice.get("clue_type") or "")
            cval = choice.get("value")
            event = game.give_clue("bot", ctype, cval)  # type: ignore[arg-type]
            slots = "、".join(str(idx + 1) for idx in event.get("matched_slots", []))
            if ctype == "color":
                val_zh = f"{_HANABI_COLOR_LABELS.get(str(cval), str(cval))}色"
            else:
                val_zh = f"数字 {cval}"
            room.add_message(
                "system",
                f"{room.bot_name} 给出线索：你第 {slots} 张手牌是{val_zh}。",
            )
            return event
        if act == "play":
            slot = int(choice.get("slot_index", 0))
            event = game.play_card("bot", slot)
            card = event.get("card") or {}
            col_zh = _HANABI_COLOR_LABELS.get(str(card.get("color", "")), "")
            num = card.get("number", "")
            if event.get("success"):
                bonus = "（完成 5 号烟花，回复 1 枚线索！）" if event.get("clue_refunded") else ""
                room.add_message(
                    "system",
                    f"{room.bot_name} 成功燃放了 {col_zh}{num}！当前总分 {game.score}/25。{bonus}",
                )
            else:
                room.add_message(
                    "system",
                    f"{room.bot_name} 打出 {col_zh}{num} 失误，引信剩余 {game.fuses}。",
                )
            return event
        slot = int(choice.get("slot_index", 0))
        event = game.discard_card("bot", slot)
        card = event.get("card") or {}
        col_zh = _HANABI_COLOR_LABELS.get(str(card.get("color", "")), "")
        num = card.get("number", "")
        room.add_message(
            "system",
            f"{room.bot_name} 弃置了 {col_zh}{num}，线索回复至 {game.clues}/8。",
        )
        return event

    async def player_hanabi_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        clue_type: str = "",
        value: Any = None,
        slot_index: int | None = None,
    ) -> dict[str, Any]:
        """Apply one Human Hanabi action and run Bot's zero-cheat partner turn."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"give_clue", "play", "discard"}:
            raise ValueError("烟花协奏操作只能是 give_clue、play 或 discard")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, HanabiGame):
                raise ValueError("当前没有正在进行的烟花协奏")
            game = room.game
            if normalized == "give_clue":
                if not clue_type or value is None:
                    raise ValueError("给出线索需要提供 clue_type 和 value")
                res = game.give_clue("human", clue_type, value)  # type: ignore[arg-type]
                slots = "、".join(str(idx + 1) for idx in res.get("matched_slots", []))
                val_zh = (
                    f"{_HANABI_COLOR_LABELS.get(str(res.get('value')), str(res.get('value')))}色"
                    if res.get("clue_type") == "color"
                    else f"数字 {res.get('value')}"
                )
                room.add_message(
                    "system",
                    f"玩家给出线索：{room.bot_name} 第 {slots} 张手牌是{val_zh}。",
                )
            elif normalized == "play":
                if slot_index is None:
                    raise ValueError("打出烟花需要提供 slot_index")
                res = game.play_card("human", int(slot_index))
                card = res.get("card") or {}
                col_zh = _HANABI_COLOR_LABELS.get(str(card.get("color", "")), "")
                num = card.get("number", "")
                if res.get("success"):
                    bonus = "（回复 1 枚线索！）" if res.get("clue_refunded") else ""
                    room.add_message(
                        "system",
                        f"玩家成功燃放 {col_zh}{num}！总分 {game.score}/25。{bonus}",
                    )
                else:
                    room.add_message(
                        "system",
                        f"玩家打出 {col_zh}{num} 失误，引信剩余 {game.fuses}。",
                    )
            else:
                if slot_index is None:
                    raise ValueError("弃牌需要提供 slot_index")
                res = game.discard_card("human", int(slot_index))
                card = res.get("card") or {}
                col_zh = _HANABI_COLOR_LABELS.get(str(card.get("color", "")), "")
                num = card.get("number", "")
                room.add_message(
                    "system",
                    f"玩家弃置了 {col_zh}{num}，线索回复至 {game.clues}/8。",
                )
            bot_event = self._hanabi_apply_bot_locked(room, game)
            room.touch()
            finished = game.finished
            emit_payload: dict[str, Any] = {
                "action": normalized,
                "result": res,
                "bot_event": bot_event,
                "score": game.score,
                "fuses": game.fuses,
                "clues": game.clues,
                "finished": finished,
            }
        await self._emit("hanabi_changed", room, emit_payload)
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res, "bot_event": bot_event}

    async def bomb_defusal_act_module(
        self,
        room: GameRoom,
        visitor_token: str,
        module_index: int,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute one player defusal action on a bomb module."""
        timed_out = False
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, BombDefusalGame):
                raise ValueError("当前没有正在进行的双人拆弹")
            game = room.game
            if game.check_timeout():
                room.add_message("system", "拆弹倒计时归零，未能及时解除全部模块。")
                room.touch()
                timed_out = True
                res: dict[str, Any] = {
                    "action": "timeout",
                    "finished": True,
                    "coop_won": False,
                    "winner": "failed",
                }
            else:
                res = game.act_module(int(module_index), dict(payload or {}))
                title = str(res.get("module_title") or f"模块 {int(module_index) + 1}")
                if res.get("module_disarmed"):
                    room.add_message(
                        "system",
                        f"已成功拆除「{title}」（进度 {game.disarmed_count}/{game.total_modules}）！",
                    )
                elif not res.get("correct", True):
                    room.add_message(
                        "system",
                        f"「{title}」触发警报！当前失误 {game.strikes}/3。",
                    )
                room.touch()
            finished = game.finished
        if timed_out:
            await self._finish_game(room)
            return {"action": "timeout", "result": res}
        await self._emit("bomb_defusal_changed", room, res)
        if finished:
            await self._finish_game(room)
        return {"action": "act_module", "result": res}

    async def bomb_defusal_request_brief(
        self,
        room: GameRoom,
        visitor_token: str,
        module_index: int,
    ) -> dict[str, Any]:
        """Record a module report and return Bot's 100% deterministic verified manual brief."""
        timed_out = False
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, BombDefusalGame):
                raise ValueError("当前没有正在进行的双人拆弹")
            game = room.game
            if game.check_timeout():
                room.add_message("system", "拆弹倒计时归零，未能及时解除全部模块。")
                room.touch()
                timed_out = True
                res: dict[str, Any] = {
                    "action": "timeout",
                    "finished": True,
                    "coop_won": False,
                    "winner": "failed",
                }
            else:
                res = game.request_brief(int(module_index))
                room.touch()
        if timed_out:
            await self._finish_game(room)
            return {"action": "timeout", "result": res}
        await self._emit("bomb_defusal_brief_requested", room, res)
        return res

    async def player_boss_raid_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        card_index: int | None = None,
        target: str = "",
    ) -> dict[str, Any]:
        """Apply one player card play or end_turn in Boss Raid."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"play_card", "end_turn"}:
            raise ValueError("秘境共斗操作只能是 play_card 或 end_turn")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, BossRaidGame):
                raise ValueError("当前没有正在进行的秘境共斗")
            game = room.game
            if normalized == "play_card":
                if card_index is None:
                    raise ValueError("出牌需要提供 card_index")
                res = game.play_card(int(card_index), target=target)
                if res.get("stage_cleared") and not game.finished:
                    room.add_message(
                        "system",
                        f"阶段突破！第 {game.stage} 关首领「{game.boss_name}」登场（HP {game.boss_max_hp}）。",
                    )
            else:
                res = game.end_turn()
                bot_turn = res.get("bot_action") or res.get("bot_turn") or {}
                if isinstance(bot_turn, Mapping) and bot_turn.get("bond_unleashed"):
                    room.add_message(
                        "system",
                        f"羁绊必杀发动！{room.bot_name} 与你合击重创首领！",
                    )
                if res.get("stage_cleared") and not game.finished:
                    room.add_message(
                        "system",
                        f"阶段突破！第 {game.stage} 关首领「{game.boss_name}」登场（HP {game.boss_max_hp}）。",
                    )
            room.touch()
            finished = game.finished
            emit_payload: dict[str, Any] = {
                "action": normalized,
                "result": res,
                "stage": game.stage,
                "boss_hp": game.boss_hp,
                "bond_gauge": game.bond_gauge,
                "finished": finished,
            }
        await self._emit("boss_raid_changed", room, emit_payload)
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res}

    async def player_coop_minesweeper_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        row: int | None = None,
        col: int | None = None,
        enabled: bool | None = None,
    ) -> dict[str, Any]:
        """Apply one player action in Co-op Minesweeper."""
        normalized = str(action or "").strip().lower()
        if normalized not in {
            "reveal",
            "toggle_flag",
            "chord",
            "sonar_scan",
            "bot_assist",
            "set_auto_assist",
        }:
            raise ValueError(
                "协力扫雷操作只能是 reveal、toggle_flag、chord、sonar_scan、bot_assist 或 set_auto_assist"
            )
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(
                room.game, CoopMinesweeperGame
            ):
                raise ValueError("当前没有正在进行的协力扫雷")
            game = room.game
            if normalized in {"reveal", "toggle_flag", "chord", "sonar_scan"}:
                if row is None or col is None:
                    raise ValueError("扫雷格子操作需要提供 row 和 col")
                if normalized == "reveal":
                    res = game.reveal(int(row), int(col))
                    if res.get("hit_mine") and not game.finished:
                        room.add_message(
                            "system",
                            f"触发地雷！护盾已吸收本次爆炸，剩余护盾 {game.shields}。",
                        )
                elif normalized == "toggle_flag":
                    res = game.toggle_flag(int(row), int(col))
                elif normalized == "sonar_scan":
                    res = game.sonar_scan(int(row), int(col))
                    mines_3x3 = int(res.get("mines_in_3x3") or 0)
                    raw_decoded = res.get("cells_decoded")
                    decoded = (
                        len(raw_decoded)
                        if isinstance(raw_decoded, (list, tuple, set))
                        else int(raw_decoded or 0)
                    )
                    decode_note = f"，解码 {decoded} 处干扰信号" if decoded else ""
                    room.add_message(
                        "system",
                        f"{room.bot_name} 声呐扫描 ({int(row) + 1},{int(col) + 1}) 3×3 区域：探测到 {mines_3x3} 颗地雷{decode_note}。",
                    )
                else:
                    res = game.chord(int(row), int(col))
                    if res.get("mines_hit") and not game.finished:
                        room.add_message(
                            "system",
                            f"双击展开踩中地雷！剩余护盾 {game.shields}。",
                        )
                if res.get("resonance_triggered") and not game.finished:
                    room.add_message(
                        "system",
                        f"双人共振达成！声呐充能恢复（当前护盾 {game.shields}）。",
                    )
            elif normalized == "bot_assist":
                res = game.bot_assist()
                reason = str(res.get("reason") or "")
                if reason:
                    room.add_message("system", f"{room.bot_name} 推理协防：{reason}")
            else:
                res = game.set_auto_assist(bool(enabled))
            room.touch()
            finished = game.finished
            emit_payload: dict[str, Any] = {
                "action": normalized,
                "result": res,
                "safe_revealed": game.safe_revealed,
                "safe_total": game.safe_total,
                "shields": game.shields,
                "finished": finished,
            }
        await self._emit("coop_minesweeper_changed", room, emit_payload)
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res}

    async def codenames_duet_guess(
        self, room: GameRoom, visitor_token: str, index: int
    ) -> dict[str, Any]:
        """Apply one Human card guess in Codenames Duet."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(
                room.game, CodenamesDuetGame
            ):
                raise ValueError("当前没有正在进行的双人代号")
            game = room.game
            res = game.guess_card(int(index))
            role_zh = {
                "agent": "绿色特工",
                "bystander": "路人（回合结束）",
                "assassin": "黑色杀手",
            }.get(str(res.get("role", "")), "")
            room.add_message(
                "system",
                f"玩家翻开「{res.get('word')}」→ {role_zh}（已找到 {game.agents_found}/{game.agents_total}）。",
            )
            room.touch()
            finished = game.finished
        await self._emit("codenames_duet_changed", room, res)
        if finished:
            await self._finish_game(room)
        return {"action": "guess", "result": res}

    async def codenames_duet_end_turn(
        self, room: GameRoom, visitor_token: str
    ) -> dict[str, Any]:
        """Let Human voluntarily end their guessing turn in Codenames Duet."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(
                room.game, CodenamesDuetGame
            ):
                raise ValueError("当前没有正在进行的双人代号")
            game = room.game
            res = game.end_turn()
            room.add_message(
                "system",
                f"玩家主动结束本回合猜词，剩余回合 {game.turns_left}。",
            )
            room.touch()
            finished = game.finished
        await self._emit("codenames_duet_changed", room, res)
        if finished:
            await self._finish_game(room)
        return {"action": "end_turn", "result": res}

    async def codenames_duet_begin_bot_guess(
        self,
        room: GameRoom,
        visitor_token: str,
        clue: str,
        count: int,
    ) -> tuple[CodenamesDuetGame, dict[str, Any]]:
        """Record Human's clue for Bot without holding lock during Decision/LLM inference."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(
                room.game, CodenamesDuetGame
            ):
                raise ValueError("当前没有正在进行的双人代号")
            game = room.game
            res = game.give_clue(clue, int(count))
            room.add_message(
                "system",
                f"玩家给出暗号：「{res.get('clue')}」× {res.get('count')}，轮到 {room.bot_name} 猜词。",
            )
            room.touch()
            return game, res

    async def codenames_duet_apply_bot_guesses(
        self,
        room: GameRoom,
        game: CodenamesDuetGame,
        indices: list[int],
        *,
        source: str = "decision",
    ) -> dict[str, Any]:
        """Apply Bot's chosen card indices sequentially, then conclude Bot's turn cleanly."""
        events: list[dict[str, Any]] = []
        finished = False
        async with room.lock:
            if (
                room.game is not game
                or room.status != "active"
                or game.finished
                or game.turn_role != "bot_guess"
            ):
                return {"bot_guesses": [], "source": source, "finished": game.finished}
            for idx in indices:
                if game.finished or game.turn_role != "bot_guess":
                    break
                if (
                    not (0 <= idx < len(game.cards))
                    or game.cards[idx].revealed
                    or getattr(game.cards[idx], "missed_by_bot", False)
                ):
                    continue
                ev = game.apply_bot_guess(int(idx))
                events.append(ev)
            if not game.finished and game.turn_role == "bot_guess":
                game.finish_bot_turn()
            if events:
                summary_parts = []
                for ev in events:
                    tag = {"agent": "特工✓", "bystander": "路人", "assassin": "杀手✗"}.get(
                        str(ev.get("role", "")), ""
                    )
                    summary_parts.append(f"「{ev.get('word')}」({tag})")
                room.add_message(
                    "system",
                    f"{room.bot_name} 翻开了 {'、'.join(summary_parts)}（特工 {game.agents_found}/{game.agents_total}）。",
                )
            room.touch()
            finished = game.finished
            next_role = game.turn_role
        payload = {
            "action": "bot_guess",
            "bot_guesses": events,
            "source": source,
            "finished": finished,
            "next_turn_role": next_role,
        }
        await self._emit("codenames_duet_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    async def codenames_duet_set_bot_clue(
        self,
        room: GameRoom,
        game: CodenamesDuetGame,
        clue: str,
        count: int,
        *,
        source: str = "llm",
    ) -> dict[str, Any] | None:
        """Refine Bot's clue at the start of a human_guess turn if no guesses were made yet."""
        async with room.lock:
            if (
                room.game is not game
                or room.status != "active"
                or game.finished
                or game.turn_role != "human_guess"
                or game.guesses_made_this_turn > 0
            ):
                return None
            updated = game.set_bot_clue(clue, count, source=source)
            room.touch()
        await self._emit(
            "codenames_duet_changed",
            room,
            {"action": "bot_clue", "active_clue": updated},
        )
        return updated

    async def player_the_mind_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        signal: str = "",
    ) -> dict[str, Any]:
        """Apply one player action (play_lowest / send_signal / use_star) in The Mind."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"play_lowest", "send_signal", "use_star"}:
            raise ValueError("心灵感应操作只能是 play_lowest、send_signal 或 use_star")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, TheMindGame):
                raise ValueError("当前没有正在进行的心灵感应")
            game = room.game
            if normalized == "play_lowest":
                res = game.play_lowest()
                if res.get("mistake"):
                    skipped = "、".join(str(x) for x in res.get("skipped_cards", []))
                    room.add_message(
                        "system",
                        f"玩家打出 {res.get('card')}，跳过了 {room.bot_name} 手中更小的 {skipped}（剩余生命 {game.lives}）。",
                    )
                elif res.get("level_cleared") and not game.finished:
                    room.add_message(
                        "system",
                        f"第 {res.get('cleared_level')} 关完美同步通过！进入第 {game.level} 关。",
                    )
            elif normalized == "send_signal":
                if not signal:
                    raise ValueError("默契信号不能为空")
                res = game.send_signal(signal)
                if res.get("mistake"):
                    skipped = "、".join(str(x) for x in res.get("skipped_cards", []))
                    room.add_message(
                        "system",
                        f"{room.bot_name} 响应「{res.get('signal_label')}」打出 {res.get('bot_card')}，跳过了更小的 {skipped}（剩余生命 {game.lives}）。",
                    )
                elif res.get("level_cleared") and not game.finished:
                    room.add_message(
                        "system",
                        f"第 {res.get('cleared_level')} 关默契通关！进入第 {game.level} 关。",
                    )
            else:
                res = game.use_star()
                room.add_message(
                    "system",
                    f"使用同频飞镖！安全弃置双方最小牌（剩余飞镖 {game.stars}）。",
                )
                if res.get("level_cleared") and not game.finished:
                    room.add_message(
                        "system",
                        f"第 {res.get('cleared_level')} 关通过！进入第 {game.level} 关。",
                    )
            room.touch()
            finished = game.finished
            emit_payload: dict[str, Any] = {
                "action": normalized,
                "result": res,
                "level": game.level,
                "lives": game.lives,
                "stars": game.stars,
                "sync_rate": game.sync_rate,
                "finished": finished,
            }
        await self._emit("the_mind_changed", room, emit_payload)
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res}

    @staticmethod
    def _require_strict_int(value: Any, label: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            if isinstance(value, str) and value.strip().lstrip("+-").isdigit():
                return int(value.strip())
            raise ValueError(f"{label}必须是整数")
        return value

    @staticmethod
    def _log_laser_chess_milestone(
        room: GameRoom, event: dict[str, Any], *, actor: str
    ) -> None:
        destroyed = event.get("destroyed")
        if not isinstance(destroyed, Mapping):
            return
        who = "玩家" if actor == "human" else room.bot_name
        target_owner = str(destroyed.get("owner") or "")
        owner_zh = "己方" if target_owner == actor else "对方"
        piece_zh = _LASER_PIECE_LABELS.get(
            str(destroyed.get("piece_type") or ""), "棋子"
        )
        laser = event.get("laser")
        bounces = int(laser.get("bounce_count") or 0) if isinstance(laser, Mapping) else 0
        ray_txt = f"经 {bounces} 次折射" if bounces > 0 else "直射"
        room.add_message(
            "system", f"{who}激光{ray_txt}击毁了{owner_zh}{piece_zh}！"
        )

    async def player_laser_chess_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        from_r: int | None = None,
        from_c: int | None = None,
        to_r: int | None = None,
        to_c: int | None = None,
    ) -> dict[str, Any]:
        """Apply one Human Laser Mirror Chess action and run Bot's reply off-loop."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"move", "rotate_cw", "rotate_ccw", "resign"}:
            raise ValueError(
                "星镜折射操作只能是 move、rotate_cw、rotate_ccw 或 resign"
            )
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, LaserChessGame):
                raise ValueError("当前没有正在进行的星镜折射")
            game = room.game
            bot_event: dict[str, Any] | None = None
            if normalized == "resign":
                event = game.resign_human()
                room.add_message("system", "玩家选择认输，本局星镜折射结束。")
            else:
                if from_r is None or from_c is None:
                    raise ValueError("星镜折射操作需要提供 from_r 和 from_c")
                fr = self._require_strict_int(from_r, "棋子行坐标")
                fc = self._require_strict_int(from_c, "棋子列坐标")
                tr = (
                    self._require_strict_int(to_r, "目标行坐标")
                    if to_r is not None
                    else None
                )
                tc = (
                    self._require_strict_int(to_c, "目标列坐标")
                    if to_c is not None
                    else None
                )
                event = game.apply_move(
                    "human",
                    from_r=fr,
                    from_c=fc,
                    action=normalized,  # type: ignore[arg-type]
                    to_r=tr,
                    to_c=tc,
                )
                self._log_laser_chess_milestone(room, event, actor="human")
                if not game.finished and game.turn == "bot":
                    bot_choice = await asyncio.to_thread(game.choose_bot_action)
                    bot_event = game.apply_move(
                        "bot",
                        from_r=int(bot_choice["from_r"]),
                        from_c=int(bot_choice["from_c"]),
                        action=bot_choice["action"],
                        to_r=bot_choice.get("to_r"),
                        to_c=bot_choice.get("to_c"),
                    )
                    self._log_laser_chess_milestone(room, bot_event, actor="bot")
            room.touch()
            finished = game.finished
            payload: dict[str, Any] = {
                "action": normalized,
                "event": event,
                "bot_event": bot_event,
                "finished": finished,
            }
        await self._emit("laser_chess_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    @staticmethod
    def _log_azul_round_milestone(
        room: GameRoom, game: AzulGame, event: dict[str, Any]
    ) -> None:
        if not event.get("round_ended"):
            return
        tiling = event.get("tiling_events") or []
        highlights: list[str] = []
        for item in tiling:
            if not isinstance(item, Mapping):
                continue
            who = "玩家" if item.get("actor") == "human" else room.bot_name
            if item.get("completed_row"):
                highlights.append(f"{who}完成整行花窗")
            elif item.get("completed_col"):
                highlights.append(f"{who}完成整列花窗")
            elif item.get("completed_color"):
                highlights.append(f"{who}集齐满色琉璃")
        extra = f"（{'、'.join(highlights[:3])}）" if highlights else ""
        round_no = int(event.get("round_number") or game.round_number)
        if event.get("endgame_bonuses"):
            room.add_message(
                "system",
                f"第 {round_no} 轮终局计分完成{extra}：玩家 {game.human.score} 分 · {room.bot_name} {game.bot.score} 分。",
            )
        else:
            room.add_message(
                "system",
                f"第 {round_no} 轮花窗镶嵌结算{extra}：玩家 {game.human.score} 分 · {room.bot_name} {game.bot.score} 分。",
            )

    async def player_azul_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        source: str = "",
        factory_index: int | None = None,
        color: str = "",
        target_row: int = 0,
    ) -> dict[str, Any]:
        """Apply one Human Azul draft/resign and loop Bot's replies off-loop."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"draft", "resign"}:
            raise ValueError("琉璃花窗操作只能是 draft 或 resign")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, AzulGame):
                raise ValueError("当前没有正在进行的琉璃花窗")
            game = room.game
            bot_events: list[dict[str, Any]] = []
            any_round_ended = False
            if normalized == "resign":
                event = game.resign_human()
                room.add_message("system", "玩家选择认输，本局琉璃花窗结束。")
            else:
                norm_source = str(source or "").strip().lower()
                norm_color = str(color or "").strip().lower()
                f_idx = (
                    self._require_strict_int(factory_index, "工坊编号")
                    if factory_index is not None
                    else None
                )
                t_row = self._require_strict_int(target_row, "目标行")
                event = game.draft(
                    "human",
                    source=norm_source,  # type: ignore[arg-type]
                    factory_index=f_idx,
                    color=norm_color,  # type: ignore[arg-type]
                    target_row=t_row,
                )
                if event.get("round_ended"):
                    any_round_ended = True
                    self._log_azul_round_milestone(room, game, event)
                steps = 0
                while not game.finished and game.turn == "bot" and steps < 32:
                    steps += 1
                    bot_choice = await asyncio.to_thread(game.choose_bot_action)
                    b_ev = game.draft(
                        "bot",
                        source=bot_choice["source"],
                        factory_index=bot_choice.get("factory_index"),
                        color=bot_choice["color"],
                        target_row=int(bot_choice["target_row"]),
                    )
                    bot_events.append(b_ev)
                    if b_ev.get("round_ended"):
                        any_round_ended = True
                        self._log_azul_round_milestone(room, game, b_ev)
            room.touch()
            finished = game.finished
            payload: dict[str, Any] = {
                "action": normalized,
                "event": event,
                "bot_events": bot_events,
                "bot_event": bot_events[-1] if bot_events else None,
                "round_ended": any_round_ended,
                "finished": finished,
            }
        await self._emit("azul_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    @staticmethod
    def _log_chain_reaction_milestone(
        room: GameRoom, event: dict[str, Any], *, actor: str
    ) -> None:
        explosions = int(event.get("total_explosions") or 0)
        if explosions < 4:
            return
        who = "玩家" if actor == "human" else room.bot_name
        waves = int(event.get("cascade_waves") or 0)
        assimilated = int(event.get("assimilated_count") or 0)
        prefix = "超级连锁爆发！" if explosions >= 6 else "连锁引爆！"
        room.add_message(
            "system",
            f"{prefix}{who}触发 {explosions} 次量子链爆（{waves} 波，同化 {assimilated} 格）！",
        )

    async def player_chain_reaction_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        r: int | None = None,
        c: int | None = None,
    ) -> dict[str, Any]:
        """Apply one Human Chain Reaction placement/resign and run Bot off-loop."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"place", "resign"}:
            raise ValueError("量子链爆操作只能是 place 或 resign")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(
                room.game, ChainReactionGame
            ):
                raise ValueError("当前没有正在进行的量子链爆")
            game = room.game
            bot_event: dict[str, Any] | None = None
            if normalized == "resign":
                event = game.resign_human()
                room.add_message("system", "玩家选择认输，本局量子链爆结束。")
            else:
                if r is None or c is None:
                    raise ValueError("量子链爆充能需要提供 r 和 c")
                rr = self._require_strict_int(r, "行坐标")
                cc = self._require_strict_int(c, "列坐标")
                event = game.place("human", rr, cc)
                self._log_chain_reaction_milestone(room, event, actor="human")
                if not game.finished and game.turn == "bot":
                    bot_choice = await asyncio.to_thread(game.choose_bot_action)
                    bot_event = game.place(
                        "bot", int(bot_choice["r"]), int(bot_choice["c"])
                    )
                    self._log_chain_reaction_milestone(room, bot_event, actor="bot")
            room.touch()
            finished = game.finished
            payload: dict[str, Any] = {
                "action": normalized,
                "event": event,
                "bot_event": bot_event,
                "finished": finished,
            }
        await self._emit("chain_reaction_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    @staticmethod
    def _log_tsuro_milestone(room: GameRoom, event: dict[str, Any]) -> None:
        ships_after = event.get("ships_after")
        if not isinstance(ships_after, Mapping):
            return
        h_ship = ships_after.get("human") or {}
        b_ship = ships_after.get("bot") or {}
        h_alive = bool(h_ship.get("alive", True))
        b_alive = bool(b_ship.get("alive", True))
        if h_alive and b_alive:
            return
        h_reason = str(h_ship.get("elim_reason") or "")
        b_reason = str(b_ship.get("elim_reason") or "")
        if h_reason == "collision" or b_reason == "collision":
            room.add_message("system", "星轨交汇！双方飞船正面相撞！")
        elif not h_alive and not b_alive:
            room.add_message("system", "双方飞船同时驶离星域边界，按总航程决胜！")
        elif not b_alive:
            room.add_message(
                "system",
                f"{room.bot_name} 的飞船驶出星域边界，玩家成功守住星河航道！",
            )
        elif not h_alive:
            room.add_message("system", "玩家飞船偏离星域边界出局！")

    async def player_tsuro_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        hand_index: int | None = None,
        rotation: int = 0,
    ) -> dict[str, Any]:
        """Apply one Human Tsuro tile placement/resign and run Bot off-loop."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"place", "resign"}:
            raise ValueError("星河航道操作只能是 place 或 resign")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, TsuroGame):
                raise ValueError("当前没有正在进行的星河航道")
            game = room.game
            bot_events: list[dict[str, Any]] = []
            if normalized == "resign":
                event = game.resign_human()
                room.add_message("system", "玩家选择认输，本局星河航道结束。")
            else:
                if hand_index is None:
                    raise ValueError("放置星轨需要提供 hand_index")
                h_idx = self._require_strict_int(hand_index, "手牌编号")
                rot = self._require_strict_int(rotation, "旋转角度")
                event = game.place_tile("human", h_idx, rot)
                self._log_tsuro_milestone(room, event)
                steps = 0
                while not game.finished and game.turn == "bot" and steps < 16:
                    steps += 1
                    bot_choice = await asyncio.to_thread(game.choose_bot_action)
                    b_ev = game.place_tile(
                        "bot",
                        int(bot_choice["hand_index"]),
                        int(bot_choice["rotation"]),
                    )
                    bot_events.append(b_ev)
                    self._log_tsuro_milestone(room, b_ev)
            room.touch()
            finished = game.finished
            payload: dict[str, Any] = {
                "action": normalized,
                "event": event,
                "bot_events": bot_events,
                "bot_event": bot_events[-1] if bot_events else None,
                "finished": finished,
            }
        await self._emit("tsuro_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    @staticmethod
    def _log_peggle_milestone(
        room: GameRoom, event: dict[str, Any], *, actor: str
    ) -> None:
        who = "玩家" if actor == "human" else room.bot_name
        combo = int(event.get("combo") or 0)
        shot_score = int(event.get("shot_score") or 0)
        fever = bool(event.get("fever_triggered"))
        caught = bool(event.get("bucket_caught"))
        refunded = bool(event.get("shot_refunded"))
        if fever:
            catch_note = (
                "并落入能量桶 +500 分回充 +1 发！"
                if caught and refunded
                else "并落入能量桶 +500 分！"
                if caught
                else "！"
            )
            room.add_message(
                "system",
                f"星辉狂热！{who}单发 {combo} 连击狂揽 {shot_score} 分{catch_note}",
            )
        elif caught:
            refund_note = "并回充 +1 发弹珠" if refunded else ""
            room.add_message(
                "system",
                f"能量桶接球！{who}获得 +500 奖励分{refund_note}（本发共 {shot_score} 分）。",
            )
        elif combo >= 6:
            room.add_message(
                "system",
                f"{who}打出 {combo} 连击，本发斩获 {shot_score} 分！",
            )

    async def player_peggle_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        *,
        angle_deg: float | None = None,
    ) -> dict[str, Any]:
        """Fire one Human Peggle orb (off-loop physics) and run Bot's shot loop."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"fire", "resign"}:
            raise ValueError("星辉弹珠操作只能是 fire 或 resign")
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("当前浏览器不在玩家席")
            if room.status != "active" or not isinstance(room.game, PeggleGame):
                raise ValueError("当前没有正在进行的星辉弹珠")
            game = room.game
            bot_events: list[dict[str, Any]] = []
            if normalized == "resign":
                event = game.resign_human()
                room.add_message("system", "玩家选择认输，本局星辉弹珠结束。")
            else:
                if angle_deg is None or isinstance(angle_deg, bool):
                    raise ValueError("发射弹珠需要提供有效的 angle_deg")
                try:
                    angle_val = float(angle_deg)
                except (TypeError, ValueError):
                    raise ValueError("发射角度必须是数字") from None
                event = await asyncio.to_thread(game.fire, "human", angle_val)
                self._log_peggle_milestone(room, event, actor="human")
                steps = 0
                while not game.finished and game.turn == "bot" and steps < 16:
                    steps += 1
                    bot_angle = await asyncio.to_thread(game.choose_bot_angle)
                    b_ev = await asyncio.to_thread(game.fire, "bot", bot_angle)
                    bot_events.append(b_ev)
                    self._log_peggle_milestone(room, b_ev, actor="bot")
            room.touch()
            finished = game.finished
            payload: dict[str, Any] = {
                "action": normalized,
                "event": event,
                "bot_events": bot_events,
                "bot_event": bot_events[-1] if bot_events else None,
                "finished": finished,
            }
        await self._emit("peggle_changed", room, payload)
        if finished:
            await self._finish_game(room)
        return payload

    async def player_blackjack_action(
        self, room: GameRoom, visitor_token: str, action: str
    ) -> None:
        """Apply one hit or stand for the player whose turn it is."""
        normalized = str(action or "").strip().lower()
        if normalized not in {"hit", "stand"}:
            raise ValueError("二十一点操作只能是要牌或停牌")
        dealer_ready = False
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.status != "active" or not isinstance(room.game, BlackjackGame):
                raise ValueError("当前没有正在进行的二十一点")
            game = room.game
            if game.finished or game.phase != "player_turns":
                raise ValueError("当前不是玩家要牌阶段")
            if visitor.token != room.multiplayer.current_token:
                raise PermissionError("还没轮到这位玩家")
            event = (
                game.hit(visitor.number)
                if normalized == "hit"
                else game.stand(visitor.number)
            )
            room.touch()
            if game.all_players_done():
                dealer_ready = True
                room.multiplayer.turn_deadline = 0.0
            else:
                dealer_ready = self._advance_blackjack_turn(room)
        await self._emit("blackjack_changed", room, event)
        if dealer_ready:
            await self._blackjack_dealer_turn(room)

    def _advance_blackjack_turn(
        self, room: GameRoom, *, now: float | None = None
    ) -> bool:
        """Move to the next unresolved hand and return whether all hands are done."""
        state = room.multiplayer
        game = room.game
        if (
            not state.enabled
            or not state.seats
            or not isinstance(game, BlackjackGame)
            or game.phase != "player_turns"
            or game.finished
        ):
            state.turn_deadline = 0.0
            return False
        current = time.time() if now is None else float(now)
        count = len(state.seats)
        start = state.current_turn_index % count
        for offset in range(count):
            index = (start + offset) % count
            seat = state.seats[index]
            visitor = room.visitors.get(seat.visitor_token)
            if visitor is None:
                continue
            hand = game.hands.get(visitor.number)
            if hand is None or hand.status != "playing":
                continue
            if visitor.is_online(now=current):
                state.current_turn_index = index
                self._reset_turn_deadline(room, now=current)
                return game.all_players_done()
            game.stand(visitor.number)
            room.add_message(
                "system",
                f"{self._visitor_label(visitor)}已离线，当前手牌自动停牌。",
            )
            if game.all_players_done():
                state.turn_deadline = 0.0
                return True
        state.turn_deadline = 0.0
        return game.all_players_done()

    async def _blackjack_dealer_turn(self, room: GameRoom) -> None:
        """Reveal the dealer hole card, draw to 17, then settle all hands."""
        async with room.lock:
            game = room.game
            if (
                room.status != "active"
                or not isinstance(game, BlackjackGame)
                or game.finished
                or game.phase != "player_turns"
                or not game.all_players_done()
            ):
                return
            game.phase = "dealer_turn"
            game.reveal_dealer()
            room.touch()
        await self._emit(
            "blackjack_dealer_revealed",
            room,
            {
                "dealer_total": game.dealer_total,
                "dealer_soft": game.dealer_soft,
            },
        )
        finished = False
        while True:
            async with room.lock:
                game = room.game
                if (
                    room.status != "active"
                    or not isinstance(game, BlackjackGame)
                    or game.phase != "dealer_turn"
                    or game.finished
                ):
                    return
                if game.has_pending_hands() and game.dealer_must_hit:
                    card = game.draw_dealer()
                    room.touch()
                    event = {
                        "action": "dealer_hit",
                        "card": card.as_dict(),
                        "dealer_total": game.dealer_total,
                        "dealer_soft": game.dealer_soft,
                    }
                else:
                    game.settle()
                    room.touch()
                    event = {
                        "action": "settle",
                        "dealer_total": game.dealer_total,
                        "dealer_soft": game.dealer_soft,
                        "results": {
                            str(key): value for key, value in game.results.items()
                        },
                    }
                    finished = True
            await self._emit("blackjack_changed", room, event)
            if finished:
                break
            await asyncio.sleep(0.65)
        await self._finish_game(room)

    async def update_drawing(
        self, room: GameRoom, visitor_token: str, strokes: Any
    ) -> None:
        """Replace the authoritative drawing with one bounded stroke document."""
        normalized = self._normalize_strokes(strokes)
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("只有玩家席可以操作画布")
            if room.status != "active" or not isinstance(room.game, DrawGuessGame):
                raise ValueError("当前没有正在进行的你画我猜")
            if room.game.processing:
                raise ValueError("Bot 正在看图，暂时不能修改画布")
            room.game.replace_strokes(normalized)
            room.touch()
        await self._emit("drawing_changed", room, {"revision": room.game.revision})

    async def begin_draw_guess(
        self, room: GameRoom, visitor_token: str
    ) -> DrawGuessGame:
        """Reserve one visual guess without exposing the hidden target."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("只有玩家席可以让 Bot 猜图")
            if room.status != "active" or not isinstance(room.game, DrawGuessGame):
                raise ValueError("当前没有正在进行的你画我猜")
            game = room.game
            if game.processing:
                raise ValueError("Bot 已经在看这幅画了")
            if game.finished:
                raise ValueError("本局已经结束")
            if not game.strokes:
                raise ValueError("请先画几笔，再让 Bot 猜")
            if game.is_expired():
                game.timeout()
                raise ValueError("作画时间已经结束")
            game.processing = True
            room.touch()
            return game

    async def abort_draw_guess(self, room: GameRoom) -> None:
        async with room.lock:
            if isinstance(room.game, DrawGuessGame):
                room.game.processing = False

    async def complete_draw_guess(
        self, room: GameRoom, visitor_token: str, guess: str
    ) -> dict[str, Any]:
        """Record one Bot guess and finish the cooperative round when appropriate."""
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if visitor.token != room.player_token:
                raise PermissionError("玩家席已经发生变化")
            if room.status != "active" or not isinstance(room.game, DrawGuessGame):
                raise ValueError("当前你画我猜已经结束")
            game = room.game
            if not game.processing:
                raise ValueError("当前没有待完成的 Bot 猜测")
            correct = game.matches(guess)
            item = game.record_guess(guess, correct=correct)
            game.processing = False
            room.touch()
            room.add_message(
                "bot",
                f"我猜是“{item['guess']}”。" + ("猜中了。" if correct else "好像不对。"),
                message_type="game",
            )
            finished = game.finished
        await self._emit("draw_guess_completed", room, dict(item))
        if finished:
            await self._finish_game(room)
        return dict(item)

    async def request_rematch(
        self,
        room: GameRoom,
        visitor_token: str,
        *,
        side: str = "",
        record_message: bool = True,
        request_text: str = "",
    ) -> None:
        """Put a finished room into a Bot-decided rematch request state."""
        self.require_game_enabled(room.game_type)
        normalized_side = self._normalize_classic_side(room.game_type, side)
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.game_type in MULTIPLAYER_LOBBY_GAMES and room.multiplayer.enabled:
                if room.multiplayer.seat_for_token(visitor.token) is None:
                    raise PermissionError("只有已入座的玩家可以申请再来一局")
            else:
                expected = (
                    room.multiplayer.current_token
                    if room.multiplayer.enabled
                    else room.player_token
                )
                if visitor.token != expected:
                    raise PermissionError("只有当前玩家能申请再来一局")
            if room.status != "finished":
                raise ValueError("当前还不能申请再来一局")
            room.status = "rematch_pending"
            room.pending_rematch_side = normalized_side
            room.touch()
            if record_message:
                side_note = self._classic_side_note(room.game_type, normalized_side)
                control_text = (
                    f"想再来一局（{side_note}）。" if side_note else "想再来一局。"
                )
                room.add_message(
                    "user", control_text, visitor=visitor, message_type="control"
                )
        await self._emit(
            "rematch_requested",
            room,
            {
                "visitor_token": visitor_token,
                "side": normalized_side,
                "request_text": str(request_text or "想再来一局。").strip()[:240],
            },
        )

    async def resolve_rematch(
        self,
        room: GameRoom,
        *,
        accepted: bool,
        message: str = "",
        difficulty: Difficulty | None = None,
    ) -> bool:
        """Apply a pending Bot decision and reject stale concurrent decisions."""
        async with room.lock:
            if room.status != "rematch_pending":
                return False
            if message:
                room.add_message("bot", message)
            if accepted:
                if difficulty is not None:
                    room.difficulty = difficulty
                room.touch()
                return True
        if not accepted:
            await self.destroy(room.room_id, "Bot 没有接受再来一局")
        return True

    async def restart_finished_game(
        self, room: GameRoom, *, difficulty: Difficulty, side: str = ""
    ) -> None:
        """Start another game in the same room, preserving its player and score."""
        self.require_game_enabled(room.game_type)
        async with room.lock:
            if not room.player_token or room.player is None:
                raise ValueError("当前房间没有可以继续对局的玩家")
            if room.status not in {"finished", "rematch_pending"} or room.game is None:
                raise ValueError("当前对局尚未结束，不能直接再来一局")
            room.difficulty = difficulty
            requested_side = self._normalize_classic_side(
                room.game_type,
                str(side or getattr(room, "pending_rematch_side", "") or ""),
            )
            room.pending_rematch_side = ""
            side_switched = False
            generation_requested = (
                isinstance(room.game, TurtleSoupGame)
                and room.turtle_soup_mode == "bot_host"
            )
            if isinstance(room.game, TurtleSoupGame):
                room.game = TurtleSoupGame(
                    difficulty=difficulty,
                    max_hints=self.turtle_soup_max_hints,
                    content_level=self.turtle_soup_content_level,
                    mode=room.turtle_soup_mode,
                )
                side_label = ""
            elif isinstance(room.game, XiangqiGame):
                prev_side = room.game.human_side
                if requested_side:
                    resolved = (
                        secrets.choice(("human_red", "human_black"))
                        if requested_side == "random"
                        else requested_side
                    )
                    human_side = (
                        XIANGQI_RED if resolved == "human_red" else XIANGQI_BLACK
                    )
                    side_switched = human_side != prev_side
                else:
                    human_side = prev_side
                room.game = await XiangqiGame.create(
                    self._require_xiangqi_engine(),
                    human_side=human_side,
                    difficulty=difficulty,
                )
                side_label = "红" if human_side == XIANGQI_RED else "黑"
            elif isinstance(room.game, GomokuGame):
                prev_color = room.game.human_color
                if requested_side:
                    resolved = (
                        secrets.choice(("human_black", "bot_black"))
                        if requested_side == "random"
                        else requested_side
                    )
                    human_color = BLACK if resolved == "human_black" else WHITE
                    side_switched = human_color != prev_color
                else:
                    human_color = prev_color
                room.game = GomokuGame(human_color=human_color, difficulty=difficulty)
                side_label = "黑" if human_color == BLACK else "白"
            elif isinstance(room.game, TicTacToeGame):
                prev_mark = room.game.human_mark
                if requested_side:
                    resolved = (
                        secrets.choice(("human_x", "human_o"))
                        if requested_side == "random"
                        else requested_side
                    )
                    human_mark = (
                        TICTACTOE_X if resolved == "human_x" else TICTACTOE_NOUGHT
                    )
                    side_switched = human_mark != prev_mark
                else:
                    human_mark = prev_mark
                room.game = TicTacToeGame(human_mark=human_mark, difficulty=difficulty)
                side_label = "X" if human_mark == TICTACTOE_X else "O"
            elif isinstance(room.game, OthelloGame):
                prev_color = room.game.human_color
                if requested_side:
                    resolved = (
                        secrets.choice(("human_black", "bot_black"))
                        if requested_side == "random"
                        else requested_side
                    )
                    human_color = (
                        OTHELLO_BLACK if resolved == "human_black" else OTHELLO_WHITE
                    )
                    side_switched = human_color != prev_color
                else:
                    human_color = prev_color
                room.game = OthelloGame(
                    human_color=human_color, difficulty=difficulty
                )
                side_label = "黑" if human_color == OTHELLO_BLACK else "白"
            elif isinstance(room.game, Connect4Game):
                prev_color = room.game.human_color
                if requested_side:
                    resolved = (
                        secrets.choice(("human_red", "bot_red"))
                        if requested_side == "random"
                        else requested_side
                    )
                    human_color = (
                        CONNECT4_RED if resolved == "human_red" else CONNECT4_YELLOW
                    )
                    side_switched = human_color != prev_color
                else:
                    human_color = prev_color
                room.game = Connect4Game(
                    human_color=human_color, difficulty=difficulty
                )
                side_label = "红" if human_color == CONNECT4_RED else "黄"
            elif isinstance(room.game, LiarsDiceGame):
                room.game = LiarsDiceGame(
                    difficulty=difficulty,
                    starting_dice=self.liars_dice_starting_dice,
                    ones_wild=self.liars_dice_ones_wild,
                    first_actor="random",
                )
                side_label = ""
            elif isinstance(room.game, BattleshipGame):
                room.game = BattleshipGame(difficulty=difficulty)
                side_label = ""
            elif isinstance(room.game, MastermindGame):
                room.game = MastermindGame(
                    difficulty=difficulty, mode=room.game.mode
                )
                side_label = ""
            elif isinstance(room.game, TwentyQuestionsGame):
                tq_mode = room.twenty_questions_mode
                room.game = TwentyQuestionsGame(
                    mode=tq_mode,
                    max_questions=self.twenty_questions_max_questions,
                    max_hints=self.twenty_questions_max_hints,
                    difficulty=difficulty,
                    exclude_answers=tuple(room.twenty_questions_recent_answers),
                )
                if tq_mode == "bot_host" and room.game.concept is not None:
                    room.twenty_questions_recent_answers.append(
                        room.game.concept.answer
                    )
                    del room.twenty_questions_recent_answers[:-20]
                side_label = ""
            elif isinstance(room.game, FateRouletteGame):
                room.game = FateRouletteGame(
                    difficulty=difficulty,
                    starting_hp=self.fate_roulette_starting_hp,
                    first_actor="human",
                )
                side_label = ""
            elif isinstance(room.game, LudoGame):
                room.game = LudoGame(
                    difficulty=difficulty,
                    planes_per_side=self.ludo_planes_per_side,
                    first_actor="human",
                )
                side_label = ""
            elif isinstance(room.game, LiarsBarGame):
                room.game = LiarsBarGame(
                    difficulty=difficulty, first_actor="human"
                )
                side_label = ""
            elif isinstance(room.game, OldMaidGame):
                room.game = OldMaidGame(
                    difficulty=difficulty, first_actor="human"
                )
                side_label = ""
            elif isinstance(room.game, CustomBoardGame):
                allow_cb_edit = (
                    True
                    if room.source == "private"
                    else self.custom_board_allow_group_custom_edit
                )
                prev_template = room.game.export_template() if allow_cb_edit else None
                room.game = CustomBoardGame(
                    difficulty=difficulty,
                    template=prev_template,
                    allow_custom_edit=allow_cb_edit,
                )
                side_label = ""
            elif isinstance(room.game, TruthOrDareGame):
                tod_max_tier: TodTier = (
                    self.truth_or_dare_group_max_tier
                    if room.source == "group"
                    else "custom"
                )
                prev_cards = (
                    {
                        "id": room.game.custom_deck_id,
                        "name": room.game.custom_deck_name,
                        "truths": list(room.game.custom_truths),
                        "dares": list(room.game.custom_dares),
                    }
                    if tod_max_tier == "custom"
                    and (room.game.custom_truths or room.game.custom_dares)
                    else None
                )
                room.game = TruthOrDareGame(
                    difficulty=difficulty,
                    tier=room.game.tier,
                    max_tier=tod_max_tier,
                    custom_cards=prev_cards,
                )
                side_label = ""
            elif isinstance(room.game, HanabiGame):
                room.game = HanabiGame(difficulty=difficulty, first_actor="human")
                side_label = ""
            elif isinstance(room.game, BombDefusalGame):
                room.game = BombDefusalGame(
                    difficulty=difficulty,
                    time_limit_seconds=self.bomb_defusal_time_limit_seconds,
                )
                side_label = ""
            elif isinstance(room.game, BossRaidGame):
                room.game = BossRaidGame(difficulty=difficulty)
                side_label = ""
            elif isinstance(room.game, CoopMinesweeperGame):
                room.game = CoopMinesweeperGame(
                    difficulty=difficulty,
                    auto_assist=True,
                )
                side_label = ""
            elif isinstance(room.game, CodenamesDuetGame):
                room.game = CodenamesDuetGame(
                    difficulty=difficulty,
                    max_turns=self.codenames_duet_max_turns,
                    first_role="human_guess",
                    auto_opening_clue=True,
                )
                side_label = ""
            elif isinstance(room.game, TheMindGame):
                room.game = TheMindGame(
                    difficulty=difficulty,
                    max_level=self.the_mind_max_level,
                )
                side_label = ""
            elif isinstance(room.game, LaserChessGame):
                room.game = LaserChessGame(
                    difficulty=difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif isinstance(room.game, AzulGame):
                room.game = AzulGame(
                    difficulty=difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif isinstance(room.game, ChainReactionGame):
                room.game = ChainReactionGame(
                    difficulty=difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif isinstance(room.game, TsuroGame):
                room.game = TsuroGame(
                    difficulty=difficulty,
                    first_actor="human",
                )
                side_label = ""
            elif isinstance(room.game, PeggleGame):
                room.game = PeggleGame(
                    difficulty=difficulty,
                    board_id=self.peggle_default_board,
                    first_actor="human",
                    human_shots=self.peggle_shots_per_side,
                    bot_shots=self.peggle_shots_per_side,
                )
                side_label = ""
            elif isinstance(room.game, PigDiceGame):
                room.game = PigDiceGame(
                    difficulty=difficulty,
                    target_score=self.pig_dice_target_score,
                )
                side_label = ""
            elif isinstance(room.game, DrawGuessGame):
                room.game = DrawGuessGame(
                    difficulty=difficulty,
                    max_guesses=self.draw_guess_max_guesses,
                    duration_seconds=self.draw_guess_duration_seconds,
                )
                side_label = ""
            elif isinstance(room.game, BlackjackGame):
                room.game = BlackjackGame.deal(
                    difficulty=difficulty,
                    player_numbers=[
                        room.visitors[seat.visitor_token].number
                        for seat in room.multiplayer.seats
                        if seat.visitor_token in room.visitors
                    ],
                )
                room.multiplayer.current_turn_index = 0
                side_label = ""
            elif isinstance(room.game, PARTY_V10_GAME_CLASSES):
                prev_game = room.game
                rematch_opts: dict[str, Any] = {
                    "target_players": len(prev_game.seats),
                    "fill_ai": any(s.is_ai for s in prev_game.seats),
                }
                if isinstance(prev_game, WerewolfGame):
                    rematch_opts["preset"] = prev_game.preset
                    rematch_opts["ai_speech_mode"] = prev_game.ai_speech_mode
                elif isinstance(prev_game, UndercoverGame):
                    rematch_opts["category"] = prev_game.category
                    rematch_opts["include_blank"] = prev_game.include_blank
                    rematch_opts["ai_speech_mode"] = prev_game.ai_speech_mode
                elif isinstance(prev_game, UnoGame):
                    rematch_opts["stack_draw"] = prev_game.stack_draw
                    rematch_opts["starting_hand"] = prev_game.starting_hand
                elif isinstance(prev_game, DrawRelayGame):
                    rematch_opts["total_steps"] = prev_game.total_steps
                elif isinstance(prev_game, TexasHoldemGame):
                    rematch_opts["starting_chips"] = prev_game.starting_chips
                    rematch_opts["small_blind"] = prev_game.small_blind
                    rematch_opts["big_blind"] = prev_game.big_blind
                    rematch_opts["max_hands"] = prev_game.max_hands
                room.party_defaults = self._party_defaults_dict()
                room.game = self._create_party_game_locked(
                    room, room.game_type, options=rematch_opts
                )
                self._step_party_ai_locked(room.game)
                side_label = ""
            elif isinstance(room.game, V13_DUEL_GAME_CLASSES):
                prev_v13 = room.game
                duel_opts: dict[str, Any] = {}
                duel_side = ""
                if isinstance(prev_v13, ChessGame):
                    duel_side = "human_white" if prev_v13.human_color == "w" else "human_black"
                elif isinstance(prev_v13, GoGame):
                    duel_side = "human_black" if prev_v13.human_color == 1 else "human_white"
                    duel_opts["board_size"] = prev_v13.size
                elif isinstance(prev_v13, HiveGame):
                    duel_side = "human_white" if prev_v13.human_color == "white" else "human_black"
                elif isinstance(prev_v13, Game2048):
                    duel_opts["mode"] = prev_v13.mode
                    duel_opts["max_moves"] = prev_v13.max_moves
                room.set_game(
                    self._create_v13_duel_game_locked(
                        room, room.game_type, side=duel_side, options=duel_opts
                    )
                )
                side_label = ""
            elif isinstance(room.game, V13_MULTI_GAME_CLASSES):
                prev_multi = room.game
                multi_opts: dict[str, Any] = {
                    "target_players": len(prev_multi.seats),
                    "fill_ai": any(s.is_ai for s in prev_multi.seats),
                }
                if isinstance(prev_multi, SplendorGame):
                    multi_opts["target_points"] = prev_multi.target_points
                elif isinstance(prev_multi, LoveLetterGame):
                    multi_opts["target_tokens"] = prev_multi.target_tokens
                elif isinstance(prev_multi, WavelengthGame):
                    multi_opts["target_score"] = prev_multi.target_score
                    multi_opts["max_rounds"] = prev_multi.max_rounds
                elif isinstance(prev_multi, MicroMysteryGame):
                    multi_opts["ap_max"] = prev_multi.ap_max
                room.party_defaults = self._party_defaults_dict()
                room.set_game(
                    self._create_v13_multi_game_locked(
                        room, room.game_type, options=multi_opts
                    )
                )
                side_label = ""
            elif isinstance(room.game, V15_DUEL_GAME_CLASSES):
                prev_v15 = room.game
                v15_duel_opts: dict[str, Any] = {}
                if isinstance(prev_v15, PlanetMergeGame):
                    v15_duel_opts["mode"] = prev_v15.mode
                    v15_duel_opts["max_drops"] = prev_v15.max_drops
                elif isinstance(prev_v15, WordConnectionsGame):
                    v15_duel_opts["mode"] = prev_v15.mode
                elif isinstance(prev_v15, StarlightEchoGame):
                    v15_duel_opts["mode"] = prev_v15.mode
                    v15_duel_opts["target_length"] = prev_v15.target_length
                elif isinstance(prev_v15, StarlightRhythmGame):
                    v15_duel_opts["mode"] = prev_v15.mode
                    v15_duel_opts["track_id"] = prev_v15.track_id
                elif isinstance(prev_v15, SpireClimbGame):
                    v15_duel_opts["mode"] = prev_v15.mode
                room.set_game(
                    self._create_v15_duel_game_locked(
                        room, room.game_type, options=v15_duel_opts
                    )
                )
                side_label = ""
            elif isinstance(room.game, V15_MULTI_GAME_CLASSES):
                prev_v15_m = room.game
                v15_multi_opts: dict[str, Any] = {
                    "target_players": len(prev_v15_m.seats),
                    "fill_ai": any(s.is_ai for s in prev_v15_m.seats),
                }
                if isinstance(prev_v15_m, StarlightAuctionGame):
                    v15_multi_opts["max_rounds"] = prev_v15_m.max_rounds
                elif isinstance(prev_v15_m, MiniMonopolyGame):
                    v15_multi_opts["max_rounds"] = prev_v15_m.max_rounds
                elif isinstance(prev_v15_m, StarlightSettlersGame):
                    v15_multi_opts["target_vp"] = prev_v15_m.target_vp
                elif isinstance(prev_v15_m, AutoBattlerGame):
                    v15_multi_opts["max_rounds"] = prev_v15_m.max_rounds
                elif isinstance(prev_v15_m, StarlightChaseGame):
                    v15_multi_opts["max_rounds"] = prev_v15_m.max_rounds
                elif isinstance(prev_v15_m, StarlightCourtGame):
                    v15_multi_opts["max_rounds"] = prev_v15_m.max_rounds
                elif isinstance(prev_v15_m, MiniTrpgGame):
                    v15_multi_opts["max_rounds"] = prev_v15_m.max_rounds
                room.party_defaults = self._party_defaults_dict()
                room.set_game(
                    self._create_v15_multi_game_locked(
                        room, room.game_type, options=v15_multi_opts
                    )
                )
                side_label = ""
            elif isinstance(room.game, V20_DUEL_GAME_CLASSES):
                room.set_game(
                    self._create_v20_duel_game_locked(
                        room,
                        room.game_type,
                        options=dict(room.v20_start_options or {}),
                    )
                )
                side_label = ""
            elif isinstance(room.game, V20_MULTI_GAME_CLASSES):
                v20_rematch_opts: dict[str, Any] = dict(room.v20_start_options or {})
                prev_players = getattr(room.game, "players", None)
                if "target_players" not in v20_rematch_opts and isinstance(
                    prev_players, (list, tuple)
                ):
                    v20_rematch_opts["target_players"] = len(prev_players)
                room.party_defaults = self._party_defaults_dict()
                room.set_game(
                    self._create_v20_multi_game_locked(
                        room, room.game_type, options=v20_rematch_opts
                    )
                )
                side_label = ""
            else:
                raise ValueError("当前游戏状态无法重新开始")
            if not isinstance(room.game, V13_GAME_CLASSES):
                room.v13_game = None
            if not isinstance(room.game, V15_GAME_CLASSES):
                room.v15_game = None
            if not isinstance(room.game, V20_GAME_CLASSES):
                room.v20_game = None
            room.recent_unlocked_badges.clear()
            room.status = "active"
            room.touch()
            if isinstance(room.game, TurtleSoupGame):
                room.add_message("system", "Bot 正在准备一道全新的海龟汤。")
                if room.game.mode == "player_host":
                    room.messages[-1]["content"] = (
                        "新一轮玩家出题开始，请当前玩家提供第一条公开线索。"
                    )
            elif isinstance(room.game, PigDiceGame):
                first = "玩家" if room.game.turn == "human" else "Bot"
                room.add_message(
                    "system",
                    f"新一局贪心骰子开始，由{first}先掷，目标 {room.game.target_score} 分。",
                )
            elif isinstance(room.game, LiarsDiceGame):
                first = "玩家" if room.game.turn == "human" else "Bot"
                room.add_message(
                    "system",
                    f"新一局大话骰开始，每人 {room.game.starting_dice} 颗骰子，由{first}先叫。",
                )
            elif isinstance(room.game, BattleshipGame):
                room.add_message(
                    "system",
                    "新一局海战棋开始，请调整舰队阵型后点击「舰队就绪 · 开战」。",
                )
            elif isinstance(room.game, MastermindGame):
                room.add_message(
                    "system",
                    "新一局珠玑妙算（双人互破竞速）开始，请先设定你的 4 色密码。"
                    if room.game.mode == "duel"
                    else f"新一局珠玑妙算开始，请在 {room.game.max_attempts} 次内破译密码。",
                )
            elif isinstance(room.game, TwentyQuestionsGame):
                if room.game.mode == "bot_host":
                    room.add_message(
                        "system",
                        f"新一局 20 问开始（分类：{room.game.category}），开场线索：{room.game.starter_clue}",
                    )
                else:
                    opening = default_opening_question()
                    room.game.record_bot_turn("question", opening, heat=10)
                    room.add_message(
                        "system",
                        "新一局 20 问（你来想词、我来猜）开始，想好一样东西后用左侧按钮回答我吧。",
                    )
            elif isinstance(room.game, FateRouletteGame):
                room.add_message(
                    "system",
                    f"新一局命运轮盘开始！本轮装填 {room.game.live_remaining} 实弹 / {room.game.blank_remaining} 空弹。",
                )
            elif isinstance(room.game, LudoGame):
                room.add_message(
                    "system",
                    f"新一局飞行棋开始！每方 {room.game.planes_per_side} 架飞机。",
                )
            elif isinstance(room.game, LiarsBarGame):
                room.add_message(
                    "system",
                    f"新一局骗子酒馆开始！本轮目标牌面：{room.game.target_rank}。",
                )
            elif isinstance(room.game, OldMaidGame):
                room.add_message(
                    "system",
                    "新一局抽鬼牌开始！请从 Bot 手牌中抽取一张。",
                )
            elif isinstance(room.game, CustomBoardGame):
                room.add_message(
                    "system",
                    f"新一局自定义冒险棋（{room.game.template_name}）开始！",
                )
            elif isinstance(room.game, TruthOrDareGame):
                room.add_message(
                    "system", "新一局真心话大冒险开始！"
                )
            elif isinstance(room.game, HanabiGame):
                room.add_message(
                    "system", "新一局烟花协奏开始！继续冲击 25 分满放吧。"
                )
            elif isinstance(room.game, BombDefusalGame):
                room.add_message(
                    "system",
                    f"新一局双人拆弹开始！共 {room.game.total_modules} 个模块，限时 {room.game.time_limit_seconds} 秒。",
                )
            elif isinstance(room.game, BossRaidGame):
                room.add_message(
                    "system",
                    f"新一局秘境共斗开始！第 1 关首领「{room.game.boss_name}」现身。",
                )
            elif isinstance(room.game, CoopMinesweeperGame):
                room.add_message(
                    "system",
                    f"新一局协力扫雷开始！{room.game.rows}×{room.game.cols} 雷区共 {room.game.total_mines} 颗雷。",
                )
            elif isinstance(room.game, CodenamesDuetGame):
                opening = room.game.active_clue or {}
                clue_hint = (
                    f"搭档开场暗号：「{opening.get('word')}」× {opening.get('count')}。"
                    if opening.get("word")
                    else ""
                )
                room.add_message("system", f"新一局双人代号开始！{clue_hint}")
            elif isinstance(room.game, TheMindGame):
                room.add_message(
                    "system",
                    f"新一局心灵感应开始！目标通关 {room.game.max_level} 关。",
                )
            elif isinstance(room.game, LaserChessGame):
                room.add_message(
                    "system",
                    "新一局星镜折射开始！你执翡翠阵营先手，继续折射对决。",
                )
            elif isinstance(room.game, AzulGame):
                room.add_message(
                    "system",
                    "新一局琉璃花窗开始！工坊已重新铺满琉璃花砖。",
                )
            elif isinstance(room.game, ChainReactionGame):
                room.add_message(
                    "system",
                    "新一局量子链爆开始！请落子充能布局连锁阵势。",
                )
            elif isinstance(room.game, TsuroGame):
                room.add_message(
                    "system",
                    "新一局星河航道开始！新星图与 3 张初始星轨已发牌。",
                )
            elif isinstance(room.game, PeggleGame):
                room.add_message(
                    "system",
                    f"新一局星辉弹珠开始！新星图「{room.game.board_name}」，每方 {room.game.human_shots} 发弹珠。",
                )
            elif isinstance(room.game, DrawGuessGame):
                room.add_message(
                    "system",
                    f"新一轮你画我猜开始，可让 Bot 猜 {room.game.max_guesses} 次。",
                )
            elif isinstance(room.game, BlackjackGame):
                room.add_message(
                    "system", "新一轮二十一点开始，Bot 是庄家，请当前玩家先行动。"
                )
            elif isinstance(room.game, PARTY_V10_GAME_CLASSES):
                room.add_message("system", self._party_start_message(room.game))
            elif isinstance(room.game, V13_GAME_CLASSES):
                room.add_message("system", self._v13_start_message(room.game))
            elif isinstance(room.game, V15_GAME_CLASSES):
                room.add_message("system", self._v15_start_message(room.game))
            elif isinstance(room.game, V20_GAME_CLASSES):
                room.add_message("system", self._v20_start_message(room, room.game))
            else:
                first_actor = (
                    "Bot 先手"
                    if self._classic_game_is_bot_first(room.game)
                    else "玩家先手"
                )
                side_prefix = f"玩家执{side_label}（{first_actor}）" if side_switched else f"玩家继续执{side_label}"
                room.add_message(
                    "system",
                    f"新对局开始，{side_prefix}，Bot 使用{self._difficulty_label(difficulty)}棋力。",
                )
            self._reset_turn_deadline(room)
        if generation_requested:
            await self._emit("soup_generation_requested", room, {"rematch": True})
            return
        if isinstance(room.game, BlackjackGame):
            async with room.lock:
                if not room.game.finished:
                    self._advance_blackjack_turn(room)
                self._reset_turn_deadline(room)
            if room.game.finished:
                await self._finish_game(room)
                return
            if room.game.all_players_done():
                await self._blackjack_dealer_turn(room)
                return
        if isinstance(room.game, PARTY_V10_GAME_CLASSES):
            if room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"rematch": True, "party": True})
            await self._maybe_dispatch_party_ai_speeches(room)
            return
        if isinstance(room.game, V13_DUEL_GAME_CLASSES):
            await self._advance_v13_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"rematch": True, "v13": True})
            return
        if isinstance(room.game, V13_MULTI_GAME_CLASSES):
            await self._advance_v13_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit(
                "game_started", room, {"rematch": True, "party": True, "v13": True}
            )
            return
        if isinstance(room.game, V15_DUEL_GAME_CLASSES):
            await self._advance_v15_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"rematch": True, "v15": True})
            return
        if isinstance(room.game, V15_MULTI_GAME_CLASSES):
            await self._advance_v15_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit(
                "game_started", room, {"rematch": True, "party": True, "v15": True}
            )
            return
        if isinstance(room.game, V20_DUEL_GAME_CLASSES):
            await self._advance_v20_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit("game_started", room, {"rematch": True, "v20": True})
            return
        if isinstance(room.game, V20_MULTI_GAME_CLASSES):
            await self._advance_v20_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
                return
            await self._emit(
                "game_started", room, {"rematch": True, "party": True, "v20": True}
            )
            return
        await self._emit("game_started", room, {"rematch": True})
        if self._is_bot_turn(room):
            await self._bot_turn(room)

    async def undo(self, room: GameRoom) -> int:
        """Undo the latest complete player round after a QQ-side decision."""
        async with room.lock:
            if room.status != "active" or room.game is None:
                raise ValueError("当前没有可以悔棋的对局")
            if not isinstance(
                room.game,
                (GomokuGame, XiangqiGame, TicTacToeGame, OthelloGame, Connect4Game),
            ):
                raise ValueError("当前游戏不支持悔棋")
            if isinstance(room.game, XiangqiGame):
                removed = await room.game.undo_round(self._require_xiangqi_engine())
            else:
                removed = room.game.undo_round()
            room.touch()
            room.add_message("system", "Bot 同意了悔棋。")
            return removed

    async def resign(self, room: GameRoom, *, visitor_token: str = "") -> None:
        """Finish a solo game as a Bot win, or surrender one Blackjack hand."""
        dealer_ready = False
        blackjack_continues = False
        v20_multi_continue = False
        async with room.lock:
            if room.status != "active" or room.game is None:
                raise ValueError("当前没有正在进行的对局")
            if isinstance(room.game, BlackjackGame):
                game = room.game
                if game.finished or game.phase != "player_turns":
                    raise ValueError("当前不是玩家要牌阶段")
                if (
                    not visitor_token
                    or visitor_token != room.multiplayer.current_token
                ):
                    raise PermissionError("还没轮到这位玩家投降")
                visitor = self._visitor(room, visitor_token)
                game.surrender(visitor.number)
                room.add_message(
                    "system",
                    f"{self._visitor_label(visitor)}选择投降，这一手记为输。",
                )
                room.touch()
                if game.all_players_done():
                    dealer_ready = True
                    room.multiplayer.turn_deadline = 0.0
                else:
                    self._advance_blackjack_turn(room)
                    blackjack_continues = True
            elif isinstance(room.game, TurtleSoupGame):
                room.game.give_up()
            elif isinstance(room.game, TwentyQuestionsGame):
                room.game.give_up()
            elif isinstance(room.game, XiangqiGame):
                room.game.winner = room.game.bot_side
            elif isinstance(room.game, GomokuGame):
                room.game.winner = room.game.bot_color
            elif isinstance(room.game, TicTacToeGame):
                room.game.winner = room.game.bot_mark
            elif isinstance(room.game, OthelloGame):
                room.game.winner = room.game.bot_color
            elif isinstance(room.game, Connect4Game):
                room.game.winner = room.game.bot_color
            elif isinstance(room.game, PigDiceGame):
                room.game.resign_human()
            elif isinstance(room.game, LiarsDiceGame):
                room.game.resign_human()
            elif isinstance(room.game, BattleshipGame):
                room.game.resign_human()
            elif isinstance(room.game, MastermindGame):
                room.game.resign_human()
            elif isinstance(room.game, FateRouletteGame):
                room.game.resign_human()
            elif isinstance(room.game, LudoGame):
                room.game.resign_human()
            elif isinstance(room.game, LiarsBarGame):
                room.game.resign_human()
            elif isinstance(room.game, OldMaidGame):
                room.game.resign_human()
            elif isinstance(room.game, CustomBoardGame):
                room.game.resign_human()
            elif isinstance(room.game, TruthOrDareGame):
                room.game.resign_human()
            elif isinstance(room.game, COOP_V7_GAMES):
                room.game.resign_human()
            elif isinstance(room.game, SHOWSTOPPER_V9_GAME_CLASSES):
                room.game.resign_human()
            elif isinstance(room.game, DrawGuessGame):
                room.game.timeout()
            elif isinstance(room.game, TexasHoldemGame):
                room.game.end_match()
            elif isinstance(room.game, V13_DUEL_GAME_CLASSES):
                room.game.apply_human_action({"action": "resign"})
            elif isinstance(room.game, V15_DUEL_GAME_CLASSES):
                room.game.resign("human")
            elif isinstance(room.game, V20_DUEL_GAME_CLASSES):
                self._v20_resign_duel_locked(room.game)
            elif isinstance(room.game, V20_MULTI_GAME_CLASSES):
                v20_multi_continue = self._v20_resign_multi_locked(
                    room, room.game, visitor_token
                )
            elif isinstance(room.game, MULTIPLAYER_LOBBY_GAME_CLASSES):
                raise ValueError("多人派对游戏暂不支持直接认输，请继续对局或切换游戏")
            else:
                raise ValueError("当前游戏不能认输")
            room.touch()
        if blackjack_continues:
            return
        if dealer_ready:
            await self._blackjack_dealer_turn(room)
            return
        if v20_multi_continue:
            await self._advance_v20_multi_ai(room)
            active_after = room.active_game
            if active_after is None or not active_after.finished:
                await self._emit(
                    "v20_changed",
                    room,
                    {"game_type": room.game_type, "action": "resign"},
                )
                return
        await self._finish_game(room)

    async def remove_player(
        self,
        room: GameRoom,
        visitor_number: int = 0,
        *,
        reason: str = "玩家已被移到观众席",
    ) -> None:
        """Clear one seat, preserving multiplayer games while seats remain."""
        dealer_ready = False
        async with room.lock:
            if room.multiplayer.enabled:
                target = (
                    self._visitor_by_number(room, visitor_number)
                    if visitor_number
                    else room.player
                )
                if target is None:
                    raise ValueError("当前没有玩家可以移到观众席")
                self._remove_multiplayer_seat(room, target.token)
                dealer_ready = bool(
                    isinstance(room.game, BlackjackGame)
                    and room.status == "active"
                    and not room.game.finished
                    and room.game.phase == "player_turns"
                    and room.game.all_players_done()
                )
                if room.multiplayer.seats:
                    room.player_empty_since = None
                    self._sync_primary_player(room)
                    self._reset_turn_deadline(room)
                else:
                    self._clear_primary_player(room)
                    room.player_empty_since = time.time()
                    room.clear_game()
                    room.status = "waiting"
            else:
                self._clear_primary_player(room)
                room.player_seat_locked = room.admin_room
                room.player_empty_since = time.time()
                room.clear_game()
                room.status = "waiting"
            room.touch()
            room.add_message("system", reason)
        if dealer_ready:
            await self._blackjack_dealer_turn(room)

    async def kick_visitor(self, room: GameRoom, visitor_number: int) -> None:
        """Invalidate one browser identity and clear its seat if necessary."""
        dealer_ready = False
        v15_multi_takeover = False
        v20_multi_takeover = False
        kicked_token = ""
        kicked_is_guest = False
        async with room.lock:
            visitor = self._visitor_by_number(room, visitor_number)
            kicked_token = visitor.token
            kicked_is_guest = visitor.is_bot_guest
            was_player = (
                room.multiplayer.seat_for_token(visitor.token) is not None
                if room.multiplayer.enabled
                else visitor.token == room.player_token
            )
            if room.multiplayer.enabled and was_player:
                self._remove_multiplayer_seat(room, visitor.token)
                dealer_ready = bool(
                    isinstance(room.game, BlackjackGame)
                    and room.status == "active"
                    and not room.game.finished
                    and room.game.phase == "player_turns"
                    and room.game.all_players_done()
                )
                active_v15 = room.active_game
                if (
                    room.status == "active"
                    and isinstance(active_v15, V15_MULTI_GAME_CLASSES)
                    and not active_v15.finished
                ):
                    departing_seat = active_v15.seat_for_visitor(visitor.number)
                    if departing_seat is not None:
                        departing_seat.is_ai = True
                        departing_seat.visitor_number = None
                        v15_multi_takeover = True
                v20_multi_takeover = self._v20_takeover_visitor_locked(room, visitor)
            visitor.connected = False
            visitor.left_at = time.time()
            room.visitors.pop(visitor.token, None)
            if was_player:
                if room.multiplayer.enabled and room.multiplayer.seats:
                    self._sync_primary_player(room)
                    room.player_empty_since = None
                    self._reset_turn_deadline(room)
                else:
                    self._clear_primary_player(room)
                    room.player_empty_since = time.time()
                    room.clear_game()
                    room.status = "waiting"
            room.touch()
            room.add_message("system", f"{visitor.number} 号已被移出房间。")
        if kicked_is_guest and kicked_token:
            self.bot_registry.revoke_visitor(room.room_id, kicked_token)
            await self._notify_guest_bot_stop(room.room_id, kicked_token)
        if dealer_ready:
            await self._blackjack_dealer_turn(room)
        if v15_multi_takeover and room.status == "active":
            await self._advance_v15_multi_ai(room)
            active_after = room.active_game
            if active_after is not None and active_after.finished:
                await self._finish_game(room)
        if v20_multi_takeover and room.status == "active":
            await self._advance_v20_multi_ai(room)
            active_after = room.active_game
            if active_after is not None and active_after.finished:
                await self._finish_game(room)

    async def pause(self, room: GameRoom) -> None:
        """Pause an active game without changing its board."""
        async with room.lock:
            if room.status != "active":
                raise ValueError("当前对局不能暂停")
            if isinstance(room.game, DrawGuessGame):
                room.game.pause()
            room.status = "paused"
            self._reset_turn_deadline(room)
            room.touch()
            room.add_message("system", "对局已暂停。")

    async def resume(self, room: GameRoom) -> None:
        """Resume a paused game."""
        async with room.lock:
            if room.status != "paused" or room.game is None:
                raise ValueError("当前没有已暂停的对局")
            if isinstance(room.game, DrawGuessGame):
                room.game.resume()
            room.status = "active"
            room.touch()
            self._reset_turn_deadline(room)
            room.add_message("system", "对局继续。")
            blackjack_dealer = bool(
                isinstance(room.game, BlackjackGame)
                and room.game.phase == "dealer_turn"
                and not room.game.finished
            )
            v13_duel_bot = bool(
                isinstance(room.game, V13_DUEL_GAME_CLASSES)
                and not room.game.finished
                and getattr(room.game, "turn", "") == "bot"
            )
            v13_multi_active = bool(
                isinstance(room.game, V13_MULTI_GAME_CLASSES)
                and not room.game.finished
            )
            v15_duel_bot = bool(
                isinstance(room.game, V15_DUEL_GAME_CLASSES)
                and not room.game.finished
                and getattr(room.game, "turn", "") == "bot"
            )
            v15_multi_active = bool(
                isinstance(room.game, V15_MULTI_GAME_CLASSES)
                and not room.game.finished
            )
            v20_duel_bot = bool(
                isinstance(room.game, V20_DUEL_GAME_CLASSES)
                and not room.game.finished
            )
            v20_multi_active = bool(
                isinstance(room.game, V20_MULTI_GAME_CLASSES)
                and not room.game.finished
            )
            bot_turn = self._is_bot_turn(room)
        if blackjack_dealer:
            await self._blackjack_dealer_turn(room)
            return
        if v13_duel_bot:
            await self._advance_v13_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
            return
        if v13_multi_active:
            await self._advance_v13_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
            return
        if v15_duel_bot:
            await self._advance_v15_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
            return
        if v15_multi_active:
            await self._advance_v15_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
            return
        if v20_duel_bot:
            await self._advance_v20_duel_bot(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
            return
        if v20_multi_active:
            await self._advance_v20_multi_ai(room)
            if room.game is not None and room.game.finished:
                await self._finish_game(room)
            return
        if bot_turn:
            await self._bot_turn(room)

    async def switch_game(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        force: bool = False,
    ) -> bool:
        """Switch one room's game while preserving access, seats, and scores."""
        if game_type not in SUPPORTED_GAMES:
            raise ValueError("不支持的游戏类型")
        self.require_game_enabled(game_type)
        if game_type == "xiangqi":
            await self._require_xiangqi_engine().ensure_ready()
        async with room.lock:
            if room.game_type == game_type:
                return False
            if room.status in {"active", "paused"} and not force:
                raise ValueError("当前对局尚未结束，需要明确放弃本局后才能切换游戏")
            previous = room.game_type
            room.game_type = game_type
            room.pending_rematch_side = ""
            room.recent_unlocked_badges.clear()
            room.party_defaults = self._party_defaults_dict()
            self._configure_multiplayer(room)
            room.clear_game()
            room.status = "setup" if room.player_token else "waiting"
            room.player_empty_since = None if room.player_token else time.time()
            room.touch()
            room.add_message(
                "system",
                f"游戏已从{self._game_label(previous)}切换为{self._game_label(game_type)}。",
            )
        await self._emit(
            "game_switched", room, {"from": previous, "to": game_type, "forced": force}
        )
        return True

    def game_enabled(self, game_type: GameType) -> bool:
        """Return whether new rounds of one supported game may start."""
        return bool(self.enabled_games.get(game_type, False))

    def require_game_enabled(self, game_type: GameType) -> None:
        """Reject new rooms, switches and rematches for an administratively closed game."""
        if not self.game_enabled(game_type):
            raise PermissionError(f"管理员暂未开放{self._game_label(game_type)}")

    async def switch_turtle_soup_mode(
        self,
        room: GameRoom,
        mode: TurtleSoupMode,
        *,
        force: bool = False,
        visitor_token: str = "",
    ) -> bool:
        """Change only the turtle-soup variant while preserving room seats."""
        if mode not in {"bot_host", "player_host"}:
            raise ValueError("不支持的海龟汤玩法")
        async with room.lock:
            if visitor_token:
                visitor = self._visitor(room, visitor_token)
                if not self._is_player_token(room, visitor.token):
                    raise PermissionError("只有玩家席可以切换海龟汤玩法")
            if room.game_type != "turtle_soup":
                raise ValueError("当前房间不是海龟汤")
            if room.turtle_soup_mode == mode:
                return False
            if room.status in {"active", "paused"} and not force:
                raise ValueError("当前海龟汤尚未结束，请先点击「结束本题」后再切换玩法")
            room.turtle_soup_mode = mode
            room.clear_game()
            room.status = (
                "setup"
                if (room.player_token or room.multiplayer.seats)
                else "waiting"
            )
            room.touch()
            room.add_message(
                "system",
                "海龟汤玩法已切换为"
                + (
                    "Bot 出题、玩家猜。" if mode == "bot_host" else "玩家出题、Bot 猜。"
                ),
            )
            self._reset_turn_deadline(room)
        await self._emit("game_switched", room, {"soup_mode": mode})
        return True

    async def complete_turtle_soup_generation(
        self,
        room: GameRoom,
        game: TurtleSoupGame,
        puzzle: SoupPuzzle,
    ) -> bool:
        """Publish one immutable puzzle if the room still expects it."""
        async with room.lock:
            if room.game is not game or room.status not in {"active", "paused"}:
                return False
            game.set_puzzle(puzzle)
            room.turtle_soup_recent_signatures.append(puzzle.signature)
            del room.turtle_soup_recent_signatures[:-8]
            room.touch()
            room.add_message("system", f"海龟汤《{puzzle.title}》已经准备好。")
            self._reset_turn_deadline(room)
        await self._emit("game_started", room, {"turtle_soup": True})
        return True

    async def begin_turtle_soup_interaction(
        self,
        room: GameRoom,
        text: str,
        *,
        source: str,
        visitor_token: str = "",
        actor_qq: str = "",
        limit: int,
    ) -> tuple[TurtleSoupGame, str]:
        """Reserve the single judge slot without holding the lock during LLM work."""
        cleaned = clean_player_text(text, limit=limit)
        async with room.lock:
            game = self._turtle_soup_game(room)
            player_number = self._require_turtle_soup_player(
                room,
                source=source,
                visitor_token=visitor_token,
                actor_qq=actor_qq,
            )
            if room.status == "paused":
                raise ValueError("当前海龟汤已经暂停")
            if room.status != "active":
                raise ValueError("当前没有正在进行的海龟汤")
            game.begin_processing()
            game.processing_player_number = player_number
            room.multiplayer.turn_deadline = 0.0
            room.touch()
            return game, cleaned

    async def cancel_turtle_soup_interaction(
        self, room: GameRoom, game: TurtleSoupGame, reason: str
    ) -> None:
        async with room.lock:
            if room.game is game:
                game.cancel_processing(reason)
                self._reset_turn_deadline(room)

    async def resolve_turtle_soup_question(
        self,
        room: GameRoom,
        game: TurtleSoupGame,
        question: str,
        verdict: SoupVerdict,
        *,
        source: Literal["web", "qq"],
        matched_facts: set[int],
    ) -> bool:
        async with room.lock:
            if room.game is not game or room.status != "active":
                return False
            newly_discovered = game.record_question(
                question,
                verdict,
                source=source,
                matched_facts=matched_facts,
                player_number=game.processing_player_number,
            )
            room.touch()
            self._advance_multiplayer_turn(room)
        await self._emit(
            "soup_question_answered",
            room,
            {
                "source": source,
                "verdict": verdict,
                "new_facts": len(newly_discovered),
            },
        )
        return True

    async def resolve_turtle_soup_answer(
        self,
        room: GameRoom,
        game: TurtleSoupGame,
        answer: str,
        *,
        solved: bool,
        source: Literal["web", "qq"],
        matched_facts: set[int],
    ) -> bool:
        async with room.lock:
            if room.game is not game or room.status != "active":
                return False
            newly_discovered = game.record_answer(
                answer,
                solved=solved,
                source=source,
                matched_facts=matched_facts,
                player_number=game.processing_player_number,
            )
            room.touch()
            self._advance_multiplayer_turn(room)
        if solved:
            await self._finish_game(room)
        else:
            await self._emit(
                "soup_answer_attempted",
                room,
                {"source": source, "new_facts": len(newly_discovered)},
            )
        return True

    async def request_turtle_soup_hint(
        self,
        room: GameRoom,
        *,
        source: Literal["web", "qq"],
        visitor_token: str = "",
        actor_qq: str = "",
    ) -> str:
        async with room.lock:
            game = self._turtle_soup_game(room)
            player_number = self._require_turtle_soup_player(
                room,
                source=source,
                visitor_token=visitor_token,
                actor_qq=actor_qq,
            )
            if room.status != "active":
                raise ValueError("当前不能申请提示")
            if game.mode != "bot_host":
                raise ValueError("玩家出题模式不提供 Bot 预设提示")
            hint = game.reveal_hint(source=source, player_number=player_number)
            room.touch()
            self._advance_multiplayer_turn(room)
        await self._emit(
            "soup_hint_revealed",
            room,
            {
                "source": source,
                "hint": hint,
                "visitor_token": visitor_token,
            },
        )
        return hint

    async def resolve_reverse_turtle_soup_turn(
        self,
        room: GameRoom,
        game: TurtleSoupGame,
        player_text: str,
        *,
        bot_action: Literal["question", "guess"],
        bot_text: str,
        source: Literal["web", "qq"],
    ) -> bool:
        """Publish one public Bot question or guess in player-hosted mode."""
        async with room.lock:
            if room.game is not game or room.status != "active":
                return False
            player_number = game.processing_player_number
            game.record_reverse_turn(
                player_text,
                bot_action=bot_action,
                bot_text=bot_text,
                source=source,
                player_number=player_number,
            )
            room.add_message("bot", bot_text)
            room.touch()
            self._advance_multiplayer_turn(room)
        await self._emit(
            "soup_reverse_turn",
            room,
            {"source": source, "bot_action": bot_action},
        )
        return True

    async def confirm_reverse_turtle_soup_guess(
        self,
        room: GameRoom,
        *,
        source: Literal["web", "qq"],
        visitor_token: str = "",
        actor_qq: str = "",
    ) -> None:
        """Let the current player authoritatively mark the Bot's guess correct."""
        async with room.lock:
            game = self._turtle_soup_game(room)
            self._require_turtle_soup_player(
                room,
                source=source,
                visitor_token=visitor_token,
                actor_qq=actor_qq,
            )
            if room.status != "active":
                raise ValueError("当前不能判定 Bot 的猜测")
            game.confirm_bot_guess(correct=True)
            room.touch()
        await self._finish_game(room)

    async def give_up_turtle_soup(
        self,
        room: GameRoom,
        *,
        source: Literal["web", "qq"] = "web",
        visitor_token: str = "",
        actor_qq: str = "",
    ) -> None:
        """Let the current Turtle Soup player end the puzzle via the dedicated answer bar."""
        async with room.lock:
            game = self._turtle_soup_game(room)
            self._require_turtle_soup_player(
                room,
                source=source,
                visitor_token=visitor_token,
                actor_qq=actor_qq,
            )
            if room.status != "active":
                raise ValueError("当前没有正在进行的海龟汤")
            if game.processing:
                raise ValueError("Bot 正在判断上一条内容，请稍后再结束")
            game.give_up(source=source)
            room.multiplayer.turn_deadline = 0.0
            room.touch()
        await self._finish_game(room)

    async def request_seat_swap(
        self,
        room: GameRoom,
        visitor_token: str,
        target_number: int,
        *,
        now: float | None = None,
    ) -> str:
        """Create a rate-limited spectator request, or take over an offline seat."""
        current = time.time() if now is None else float(now)
        immediate_swapped = False
        request_id = ""
        async with room.lock:
            state = room.multiplayer
            if self._is_locked_midgame_party(room):
                raise ValueError("本局进行中暂不支持交换席位，请等本局结束后再操作")
            requester = self._visitor(room, visitor_token)
            self._purge_swap_requests(room, current)
            if self._is_player_token(room, requester.token):
                raise ValueError("玩家席内不能申请交换其他玩家")
            target = self._visitor_by_number(room, target_number)
            if not self._is_player_token(room, target.token):
                raise ValueError("目标访客当前不在玩家席")
            if (
                not room.admin_room
                and requester.identity_confirmed
                and self._visitor_departed(target, current)
            ):
                if state.enabled:
                    target_index = next(
                        (
                            index
                            for index, seat in enumerate(state.seats)
                            if seat.visitor_token == target.token
                        ),
                        -1,
                    )
                    if target_index < 0:
                        raise ValueError("目标玩家已经不在玩家席")
                    state.seats[target_index] = PlayerSeat(
                        visitor_token=requester.token,
                        qq=requester.qq,
                        display_name=requester.display_name,
                        identity_confirmed=True,
                    )
                    self._sync_primary_player(room)
                    self._reset_turn_deadline(room, now=current)
                else:
                    room.player_token = requester.token
                    room.player_qq = requester.qq
                    room.player_identity_confirmed = True
                    room.player_seat_locked = False
                    if room.status in {"finished", "rematch_pending"}:
                        room.status = "setup"
                        room.clear_game()
                if requester.identity_confirmed and requester.qq and not requester.is_bot_guest:
                    room.confirmed_participant_qqs.add(requester.qq)
                    room.participant_names[requester.qq] = requester.display_name
                room.player_empty_since = None
                state.swap_requests = {
                    key: item
                    for key, item in state.swap_requests.items()
                    if requester.token not in {item.requester_token, item.target_token}
                    and target.token not in {item.requester_token, item.target_token}
                }
                room.add_message(
                    "system",
                    f"原玩家 {self._visitor_label(target)} 已离线，{self._visitor_label(requester)} 已直接接管其玩家席。",
                )
                room.touch()
                immediate_swapped = True
            else:
                cooldown_seconds = (
                    state.swap_cooldown_seconds or self.swap_request_cooldown
                )
                expiry_seconds = (
                    state.swap_request_expiry_seconds or self.swap_request_expiry
                )
                cooldown_until = (
                    state.last_swap_request_at.get(requester.token, 0)
                    + cooldown_seconds
                )
                if cooldown_seconds and current < cooldown_until:
                    remaining = max(1, int(cooldown_until - current + 0.999))
                    raise ValueError(f"请等待 {remaining} 秒后再发送交换申请")
                if any(
                    item.requester_token == requester.token
                    for item in state.swap_requests.values()
                ):
                    raise ValueError("你已经有一条等待处理的交换申请")
                request_id = secrets.token_urlsafe(10)
                state.swap_requests[request_id] = SeatSwapRequest(
                    request_id=request_id,
                    requester_token=requester.token,
                    target_token=target.token,
                    created_at=current,
                    expires_at=current + expiry_seconds,
                )
                state.last_swap_request_at[requester.token] = current
        if immediate_swapped:
            await self._emit("seats_changed", room, {"swapped": True, "offline": True})
        return request_id

    async def resolve_seat_swap(
        self,
        room: GameRoom,
        visitor_token: str,
        request_id: str,
        *,
        accepted: bool,
        now: float | None = None,
    ) -> bool:
        """Accept or decline one request as its target player."""
        current = time.time() if now is None else float(now)
        async with room.lock:
            state = room.multiplayer
            visitor = self._visitor(room, visitor_token)
            self._purge_swap_requests(room, current)
            swap = state.swap_requests.get(str(request_id or ""))
            if swap is None:
                raise ValueError("交换申请不存在或已经失效")
            if swap.target_token != visitor.token:
                raise PermissionError("只有被申请的玩家可以处理这条申请")
            requester = room.visitors.get(swap.requester_token)
            state.swap_requests.pop(swap.request_id, None)
            if not accepted:
                return False
            if self._is_locked_midgame_party(room):
                raise ValueError("本局进行中暂不支持交换席位，请等本局结束后再操作")
            if requester is None or self._is_player_token(room, requester.token):
                raise ValueError("申请者已经离开或身份已经变化")
            if not room.admin_room and not requester.identity_confirmed:
                raise PermissionError("申请者需要先在 QQ 中绑定页面令牌")
            if state.enabled:
                target_index = next(
                    (
                        index
                        for index, seat in enumerate(state.seats)
                        if seat.visitor_token == swap.target_token
                    ),
                    -1,
                )
                if target_index < 0:
                    raise ValueError("目标玩家已经不在玩家席")
                state.seats[target_index] = PlayerSeat(
                    visitor_token=requester.token,
                    qq=requester.qq if requester.identity_confirmed else "",
                    display_name=requester.display_name,
                    identity_confirmed=requester.identity_confirmed,
                )
                self._sync_primary_player(room)
                self._reset_turn_deadline(room, now=current)
            else:
                if room.player_token != swap.target_token:
                    raise ValueError("目标玩家已经不在玩家席")
                room.player_token = requester.token
                room.player_qq = requester.qq if requester.identity_confirmed else ""
                room.player_identity_confirmed = requester.identity_confirmed
                room.player_seat_locked = False
            if requester.identity_confirmed and requester.qq and not requester.is_bot_guest:
                room.confirmed_participant_qqs.add(requester.qq)
                room.participant_names[requester.qq] = requester.display_name
            room.player_empty_since = None
            state.swap_requests = {
                key: item
                for key, item in state.swap_requests.items()
                if requester.token not in {item.requester_token, item.target_token}
                and visitor.token not in {item.requester_token, item.target_token}
            }
            room.add_message(
                "system",
                f"{self._visitor_label(requester)}与 {self._visitor_label(visitor)}完成席位交换。",
            )
            room.touch()
        await self._emit("seats_changed", room, {"swapped": True})
        return True

    async def destroy(self, room_id: str, reason: str) -> GameRoom | None:
        """Destroy a room and release its quota exactly once."""
        async with self._lock:
            room = self.rooms.pop(str(room_id or ""), None)
            if room is None:
                return None
            self._access_index.pop(room.access_token, None)
            room.status = "closed"
            room.close_reason = str(reason or "房间已结束")[:200]
            room.bot_replying = False
            room._pending_bot_chats.clear()
            pending_task = room._bot_reply_task
            room._bot_reply_task = None
            if pending_task is not None and not pending_task.done():
                pending_task.cancel()
            room.notify_waiters()
            self._closed_access[room.access_token] = (
                room.close_reason,
                time.time() + self.CLOSED_ACCESS_TTL_SECONDS,
            )
            self._purge_closed_access()
        self.bot_registry.revoke_room(room.room_id)
        await self._notify_guest_bot_stop(room.room_id, "")
        await self._emit("room_destroyed", room, {"reason": room.close_reason})
        return room

    async def sweep_expired(self, *, now: float | None = None) -> list[str]:
        """Destroy rooms that exceed the configured empty or idle timeout."""
        current = time.time() if now is None else float(now)
        expired: list[tuple[str, str]] = []
        for room in list(self.rooms.values()):
            await self._tick_multiplayer_room(room, current)
            if (
                room.status == "active"
                and isinstance(room.game, DrawGuessGame)
                and not room.game.processing
                and room.game.is_expired(current)
            ):
                async with room.lock:
                    room.game.timeout()
                    room.touch()
                await self._finish_game(room)
            if (
                room.status == "active"
                and isinstance(room.game, BombDefusalGame)
                and not room.game.finished
            ):
                timed_out = False
                async with room.lock:
                    if (
                        room.status == "active"
                        and isinstance(room.game, BombDefusalGame)
                        and not room.game.finished
                        and room.game.check_timeout(now=current)
                    ):
                        room.add_message(
                            "system", "拆弹倒计时归零，未能及时解除全部模块。"
                        )
                        room.touch()
                        timed_out = True
                if timed_out:
                    await self._finish_game(room)
            # Auto-release departed player seats when other online visitors are still in the room,
            # preventing group-chat rooms from stalling or destroying under waiting friends.
            vacated_numbers: list[int] = []
            async with room.lock:
                self._purge_swap_requests(room, current)
                if not room.admin_room:
                    if room.multiplayer.enabled:
                        if not self._is_locked_midgame_party(room) and room.multiplayer.seats:
                            departed_tokens = [
                                seat.visitor_token
                                for seat in room.multiplayer.seats
                                if self._visitor_departed(
                                    room.visitors.get(seat.visitor_token), current
                                )
                            ]
                            if departed_tokens and self._has_other_online_visitors(
                                room, set(departed_tokens), current
                            ):
                                for token in departed_tokens:
                                    departed_v = room.visitors.get(token)
                                    self._remove_multiplayer_seat(room, token)
                                    if departed_v is not None:
                                        vacated_numbers.append(departed_v.number)
                                        room.add_message(
                                            "system",
                                            f"{self._visitor_label(departed_v)}已离线，已自动释放其玩家席。",
                                        )
                                self._sync_primary_player(room)
                                if not room.multiplayer.seats:
                                    room.player_empty_since = current
                                    if room.status in {"finished", "rematch_pending"}:
                                        room.status = "setup"
                                        room.clear_game()
                    else:
                        single_player = room.player
                        if (
                            single_player is not None
                            and self._visitor_departed(single_player, current)
                            and self._has_other_online_visitors(
                                room, {single_player.token}, current
                            )
                        ):
                            vacated_numbers.append(single_player.number)
                            self._clear_primary_player(room)
                            room.player_seat_locked = False
                            room.player_empty_since = current
                            room.multiplayer.swap_requests = {
                                key: item
                                for key, item in room.multiplayer.swap_requests.items()
                                if single_player.token
                                not in {item.requester_token, item.target_token}
                            }
                            if room.status in {"finished", "rematch_pending"}:
                                room.status = "setup"
                                room.clear_game()
                                room.add_message(
                                    "system",
                                    f"原玩家 {self._visitor_label(single_player)} 已离开，玩家席已自动释放，其他已绑定访客可点击加入开始新一局。",
                                )
                            else:
                                room.add_message(
                                    "system",
                                    f"原玩家 {self._visitor_label(single_player)} 已离线，玩家席已自动释放，其他已绑定访客可点击「接管玩家席」继续对局。",
                                )
            if vacated_numbers:
                await self._emit(
                    "seats_changed",
                    room,
                    {"vacated": vacated_numbers, "reason": "offline"},
                )
            await self._sweep_v20_disconnect_takeover(room, current)
            player = room.player
            if room.status == "finished" and player is not None:
                seated_visitors = (
                    [
                        room.visitors[seat.visitor_token]
                        for seat in room.multiplayer.seats
                        if seat.visitor_token in room.visitors
                    ]
                    if room.multiplayer.enabled
                    else [player]
                )
                human_seated = [
                    item for item in seated_visitors if not item.is_bot_guest
                ]
                check_visitors = human_seated or seated_visitors
                all_departed = bool(check_visitors) and all(
                    (
                        visitor.left_at is not None
                        and current - visitor.left_at
                        >= self.FINISHED_PLAYER_LEAVE_GRACE_SECONDS
                    )
                    or current - visitor.last_seen_at
                    >= self.FINISHED_PLAYER_HEARTBEAT_TIMEOUT_SECONDS
                    for visitor in check_visitors
                )
                if all_departed:
                    expired.append(
                        (room.room_id, "本局结束后玩家已离开，房间已自动销毁")
                    )
                    continue
            if isinstance(room.game, TurtleSoupGame) and room.game.phase == "preparing":
                continue
            if (
                self.empty_player_timeout
                and room.player_empty_since is not None
                and current - room.player_empty_since >= self.empty_player_timeout
            ):
                expired.append((room.room_id, "玩家席长时间无人，房间已自动销毁"))
                continue
            if (
                self.idle_timeout
                and current - room.last_activity_at >= self.idle_timeout
            ):
                expired.append((room.room_id, "房间长时间无操作，已自动销毁"))
        for room_id, reason in expired:
            await self.destroy(room_id, reason)
        return [room_id for room_id, _reason in expired]

    async def close_all(self, reason: str = "插件已重载") -> None:
        """Destroy every in-memory room without persistence."""
        for room_id in list(self.rooms):
            await self.destroy(room_id, reason)

    async def _bot_turn(self, room: GameRoom) -> None:
        while True:
            await asyncio.sleep(
                {"easy": 0.55, "normal": 0.85, "hard": 1.05}[room.difficulty]
            )
            if isinstance(room.game, PigDiceGame):
                await self._pig_dice_bot_turn(room)
                return
            if isinstance(room.game, LiarsDiceGame):
                async with room.lock:
                    if (
                        room.status != "active"
                        or not isinstance(room.game, LiarsDiceGame)
                        or room.game.finished
                        or room.game.phase != "bidding"
                        or room.game.turn != "bot"
                    ):
                        return
                    bot_res = self._liars_dice_apply_bot_locked(room, room.game)
                    finished = room.game.finished
                if bot_res is not None:
                    await self._emit("liars_dice_changed", room, bot_res)
                if finished:
                    await self._finish_game(room)
                return
            board_event: dict[str, object] = {"actor": "bot"}
            async with room.lock:
                if room.status != "active" or room.game is None or room.game.finished:
                    return
                game = room.game
                if isinstance(
                    game,
                    (
                        TurtleSoupGame,
                        DrawGuessGame,
                        BlackjackGame,
                        BattleshipGame,
                        MastermindGame,
                        TwentyQuestionsGame,
                        FateRouletteGame,
                        LudoGame,
                        LiarsBarGame,
                        OldMaidGame,
                        CustomBoardGame,
                        TruthOrDareGame,
                        *COOP_V7_GAMES,
                        *SHOWSTOPPER_V9_GAME_CLASSES,
                        *PARTY_V10_GAME_CLASSES,
                        *V13_GAME_CLASSES,
                        *V15_GAME_CLASSES,
                        *V20_GAME_CLASSES,
                    ),
                ):
                    return
                if not self._game_is_bot_turn(game):
                    return
                if isinstance(game, XiangqiGame):
                    try:
                        await game.place_bot(self._require_xiangqi_engine())
                    except Exception:
                        room.status = "paused"
                        room.add_message(
                            "system",
                            "象棋引擎暂时不可用，对局已暂停。恢复引擎后可在 QQ 或管理台继续。",
                        )
                        raise
                elif isinstance(game, GomokuGame):
                    move = await asyncio.to_thread(game.choose_bot_move)
                    game.place(move[0], move[1], game.bot_color)
                    board_event.update(
                        row=move[0], column=move[1], color=game.bot_color
                    )
                elif isinstance(game, OthelloGame):
                    move = await asyncio.to_thread(game.choose_bot_move)
                    game.place(move[0], move[1], game.bot_color)
                    board_event.update(
                        row=move[0],
                        column=move[1],
                        color=game.bot_color,
                        passed_color=game.last_passed,
                    )
                    if game.last_passed:
                        passed = (
                            "黑"
                            if game.last_passed == OTHELLO_BLACK
                            else "白"
                        )
                        room.add_message(
                            "system", f"{passed}方没有合法落子，本回合跳过。"
                        )
                elif isinstance(game, Connect4Game):
                    col = await asyncio.to_thread(game.choose_bot_move)
                    row, col = game.drop_disc(col, game.bot_color)
                    board_event.update(row=row, column=col, color=game.bot_color)
                else:
                    move = game.choose_bot_move()
                    game.place(move[0], move[1], game.bot_mark)
                    board_event.update(
                        row=move[0], column=move[1], color=game.bot_mark
                    )
                finished = game.finished
            await self._emit("board_changed", room, board_event)
            if finished:
                await self._finish_game(room)
                return
            # Othello permits a pass. If the human has no legal move, the Bot
            # keeps playing instead of leaving the room waiting on an impossible move.
            if not isinstance(room.game, OthelloGame) or not self._is_bot_turn(room):
                return

    async def _pig_dice_bot_turn(self, room: GameRoom) -> None:
        """Play a visible multi-roll Bot turn without invoking the language model."""
        while True:
            async with room.lock:
                if (
                    room.status != "active"
                    or not isinstance(room.game, PigDiceGame)
                    or room.game.finished
                    or room.game.turn != "bot"
                ):
                    return
                game = room.game
                if game.bot_should_hold():
                    game.hold("bot")
                else:
                    game.roll("bot")
                payload = dict(game.history[-1])
                room.touch()
                finished = game.finished
                bot_done = finished or game.turn != "bot"
            await self._emit("dice_changed", room, payload)
            if finished:
                await self._finish_game(room)
                return
            if bot_done:
                return
            await asyncio.sleep(0)

    async def _finish_game(self, room: GameRoom) -> None:
        async with room.lock:
            active_game = room.active_game
            if (
                active_game is None
                or not active_game.finished
                or room.status == "finished"
            ):
                return
            room.status = "finished"
            room.completed_games += 1
            if isinstance(active_game, TurtleSoupGame):
                room.turtle_soup_stats.questions += active_game.question_count
                room.turtle_soup_stats.hints += active_game.hints_used
                room.turtle_soup_stats.answer_attempts += active_game.answer_attempts
                if active_game.winner == "human":
                    room.human_wins += 1
                    result = "human_win"
                else:
                    room.bot_wins += 1
                    result = "bot_win"
            elif isinstance(active_game, DrawGuessGame):
                if active_game.solved:
                    room.human_wins += 1
                    result = "cooperative_success"
                else:
                    room.bot_wins += 1
                    result = "cooperative_unsolved"
            elif isinstance(active_game, COOP_V7_GAMES):
                if bool(active_game.coop_won or active_game.winner == "team"):
                    room.human_wins += 1
                    result = "cooperative_success"
                else:
                    room.bot_wins += 1
                    result = "cooperative_unsolved"
            elif isinstance(active_game, BlackjackGame):
                results = list(active_game.results.values())
                human = sum(
                    1 for value in results if value in {"win", "blackjack_win"}
                )
                bot = sum(1 for value in results if value == "loss")
                pushes = sum(1 for value in results if value == "push")
                room.human_wins += human
                room.bot_wins += bot
                room.draws += pushes
                if human and not bot:
                    result = "human_win"
                elif bot and not human:
                    result = "bot_win"
                elif human and bot:
                    result = "mixed"
                else:
                    result = "draw"
            elif isinstance(active_game, V20_GAME_CLASSES):
                result = self._v20_result(room, active_game)
                if result == "human_win":
                    room.human_wins += 1
                elif result == "draw":
                    room.draws += 1
                else:
                    room.bot_wins += 1
            elif isinstance(active_game, MULTIPLAYER_LOBBY_GAME_CLASSES):
                if active_game.human_won():
                    room.human_wins += 1
                    result = "human_win"
                else:
                    room.bot_wins += 1
                    result = "bot_win"
            elif getattr(active_game, "draw", False) or (
                isinstance(active_game, V15_DUEL_GAME_CLASSES)
                and active_game.winner == "draw"
            ):
                room.draws += 1
                result = "draw"
            elif self._game_human_won(active_game):
                room.human_wins += 1
                result = "human_win"
            else:
                room.bot_wins += 1
                result = "bot_win"
            room.multiplayer.turn_deadline = 0.0
            room.touch()
        await self._emit("game_finished", room, {"result": result})

    async def _emit(self, event: str, room: GameRoom, payload: dict[str, Any]) -> None:
        if self.event_callback is not None:
            await self.event_callback(event, room, payload)

    async def _tick_multiplayer_room(self, room: GameRoom, now: float) -> None:
        """Expire swap requests and rotate an overdue active turn."""
        dealer_ready = False
        async with room.lock:
            state = room.multiplayer
            if not state.enabled:
                return
            self._purge_swap_requests(room, now)
            game = room.active_game
            if isinstance(
                game, (*MULTIPLAYER_LOBBY_GAME_CLASSES, *V20_MULTI_GAME_CLASSES)
            ):
                state.turn_deadline = 0.0
                return
            if isinstance(game, BlackjackGame):
                dealer_ready = self._tick_blackjack_locked(room, now)
            else:
                turn_active = bool(
                    room.status == "active"
                    and isinstance(game, TurtleSoupGame)
                    and game.phase == "ready"
                    and not game.processing
                    and state.seats
                    and state.turn_timeout_seconds
                )
                if not turn_active:
                    state.turn_deadline = 0.0
                    return
                if not state.turn_deadline:
                    self._reset_turn_deadline(room, now=now)
                    return
                if now < state.turn_deadline:
                    return
                previous = room.visitors.get(state.current_token)
                self._advance_multiplayer_turn(room, now=now)
                current = room.visitors.get(state.current_token)
                if previous and current and previous.token != current.token:
                    room.add_message(
                        "system",
                        f"{self._visitor_label(previous)}回合超时，已轮到 {self._visitor_label(current)}。",
                    )
        if dealer_ready:
            await self._blackjack_dealer_turn(room)

    def _tick_blackjack_locked(self, room: GameRoom, now: float) -> bool:
        """Rotate or auto-stand an overdue Blackjack hand; return dealer-ready."""
        state = room.multiplayer
        game = room.game
        if (
            room.status != "active"
            or not isinstance(game, BlackjackGame)
            or game.finished
            or game.phase != "player_turns"
        ):
            state.turn_deadline = 0.0
            return False
        if game.all_players_done():
            state.turn_deadline = 0.0
            return True
        previous = room.visitors.get(state.current_token)
        if previous is not None:
            hand = game.hands.get(previous.number)
            if hand is not None and hand.status == "playing":
                offline = not previous.is_online(now=now)
                if offline:
                    game.stand(previous.number)
                    room.add_message(
                        "system",
                        f"{self._visitor_label(previous)}已离线，当前手牌自动停牌。",
                    )
                    if game.all_players_done():
                        state.turn_deadline = 0.0
                        return True
                    return self._advance_blackjack_turn(room, now=now)
        if not state.seats or not state.turn_timeout_seconds:
            state.turn_deadline = 0.0
            return False
        if not state.turn_deadline:
            self._reset_turn_deadline(room, now=now)
            return False
        if now < state.turn_deadline:
            return False
        if previous is not None:
            hand = game.hands.get(previous.number)
            if hand is not None and hand.status == "playing":
                game.stand(previous.number)
                room.add_message(
                    "system",
                    f"{self._visitor_label(previous)}回合超时，已自动停牌。",
                )
        if game.all_players_done():
            state.turn_deadline = 0.0
            return True
        return self._advance_blackjack_turn(room, now=now)

    def _configure_multiplayer(self, room: GameRoom) -> None:
        """Apply the current game's seat policy without losing its primary player."""
        if room.game_type in {"turtle_soup", "blackjack", *MULTIPLAYER_LOBBY_GAMES}:
            if room.game_type == "turtle_soup":
                capacity = self.turtle_soup_max_players
            elif room.game_type == "blackjack":
                capacity = self.blackjack_max_players
            else:
                capacity = MULTIPLAYER_LOBBY_CAPACITIES[room.game_type]
            turn_timeout = (
                0
                if room.game_type in MULTIPLAYER_LOBBY_GAMES
                else self.multiplayer_turn_timeout
            )
            if room.multiplayer.enabled:
                room.multiplayer.capacity = capacity
                room.multiplayer.turn_timeout_seconds = turn_timeout
                room.multiplayer.swap_cooldown_seconds = self.swap_request_cooldown
                room.multiplayer.swap_request_expiry_seconds = self.swap_request_expiry
                if room.game_type in MULTIPLAYER_LOBBY_GAMES:
                    room.multiplayer.turn_deadline = 0.0
                return
            seats = (
                [
                    PlayerSeat(
                        visitor_token=room.player_token,
                        qq=room.player_qq,
                        display_name=(
                            room.visitors.get(room.player_token).display_name
                            if room.visitors.get(room.player_token)
                            else ""
                        ),
                        identity_confirmed=room.player_identity_confirmed,
                    )
                ]
                if room.player_token
                else []
            )
            room.multiplayer = MultiplayerState(
                enabled=True,
                capacity=capacity,
                turn_timeout_seconds=turn_timeout,
                swap_cooldown_seconds=self.swap_request_cooldown,
                swap_request_expiry_seconds=self.swap_request_expiry,
                seats=seats,
            )
            self._sync_primary_player(room)
            return
        if room.multiplayer.enabled:
            self._sync_primary_player(room)
        room.multiplayer = MultiplayerState(
            enabled=False,
            capacity=1,
            swap_cooldown_seconds=self.swap_request_cooldown,
            swap_request_expiry_seconds=self.swap_request_expiry,
        )

    @staticmethod
    def _visitor_label(visitor: Visitor) -> str:
        return (
            f"{visitor.display_name}（{visitor.number}号）"
            if visitor.display_name
            else f"{visitor.number}号"
        )

    @staticmethod
    def _clear_primary_player(room: GameRoom) -> None:
        room.player_token = ""
        room.player_qq = ""
        room.player_identity_confirmed = False

    def _sync_primary_player(self, room: GameRoom) -> None:
        if not room.multiplayer.enabled or not room.multiplayer.seats:
            self._clear_primary_player(room)
            return
        seat = room.multiplayer.seats[0]
        room.player_token = seat.visitor_token
        room.player_qq = seat.qq
        room.player_identity_confirmed = seat.identity_confirmed

    def _remove_multiplayer_seat(self, room: GameRoom, visitor_token: str) -> None:
        state = room.multiplayer
        old_index = next(
            (
                index
                for index, seat in enumerate(state.seats)
                if seat.visitor_token == visitor_token
            ),
            -1,
        )
        if old_index < 0:
            raise ValueError("该访客当前不在玩家席")
        was_current = old_index == state.current_turn_index
        departing = room.visitors.get(visitor_token)
        if (
            departing is not None
            and isinstance(room.game, BlackjackGame)
            and not room.game.finished
        ):
            hand = room.game.hands.get(departing.number)
            if (
                hand is not None
                and hand.status in {"playing", "stand", "blackjack"}
                and not hand.result
            ):
                room.game.surrender(departing.number)
        state.seats.pop(old_index)
        if state.seats:
            if old_index < state.current_turn_index:
                state.current_turn_index -= 1
            elif was_current:
                state.current_turn_index %= len(state.seats)
            else:
                state.current_turn_index %= len(state.seats)
        else:
            state.current_turn_index = 0
            state.turn_deadline = 0.0
        if (
            state.seats
            and isinstance(room.game, BlackjackGame)
            and room.status == "active"
            and room.game.phase == "player_turns"
            and not room.game.finished
        ):
            self._advance_blackjack_turn(room)
        state.swap_requests = {
            key: item
            for key, item in state.swap_requests.items()
            if visitor_token not in {item.requester_token, item.target_token}
        }

    def _advance_multiplayer_turn(
        self, room: GameRoom, *, now: float | None = None
    ) -> None:
        state = room.multiplayer
        if not state.enabled or not state.seats:
            return
        current = time.time() if now is None else float(now)
        count = len(state.seats)
        start = state.current_turn_index % count
        chosen = start
        for offset in range(1, count + 1):
            index = (start + offset) % count
            visitor = room.visitors.get(state.seats[index].visitor_token)
            if visitor and visitor.is_online(now=current):
                chosen = index
                break
        state.current_turn_index = chosen
        self._reset_turn_deadline(room, now=current)

    def _reset_turn_deadline(self, room: GameRoom, *, now: float | None = None) -> None:
        state = room.multiplayer
        game = room.game
        if not state.enabled:
            return
        active = bool(
            state.turn_timeout_seconds
            and state.seats
            and room.status == "active"
            and (
                (
                    isinstance(game, TurtleSoupGame)
                    and game.phase == "ready"
                    and not game.processing
                )
                or (
                    isinstance(game, BlackjackGame)
                    and game.phase == "player_turns"
                    and not game.finished
                    and not game.all_players_done()
                )
            )
        )
        state.turn_deadline = (
            (time.time() if now is None else float(now)) + state.turn_timeout_seconds
            if active
            else 0.0
        )

    @staticmethod
    def _purge_swap_requests(room: GameRoom, now: float) -> None:
        state = room.multiplayer
        state.swap_requests = {
            key: item
            for key, item in state.swap_requests.items()
            if item.expires_at > now
            and item.requester_token in room.visitors
            and item.target_token in room.visitors
        }

    def _purge_closed_access(self) -> None:
        now = time.time()
        expired = [
            token
            for token, (_reason, expires_at) in self._closed_access.items()
            if expires_at <= now
        ]
        for token in expired:
            self._closed_access.pop(token, None)
        overflow = len(self._closed_access) - self.MAX_CLOSED_ACCESS_RECORDS
        if overflow > 0:
            oldest = sorted(
                self._closed_access, key=lambda token: self._closed_access[token][1]
            )[:overflow]
            for token in oldest:
                self._closed_access.pop(token, None)

    @staticmethod
    def _visitor(room: GameRoom, token: str) -> Visitor:
        visitor = room.visitors.get(str(token or ""))
        if visitor is None:
            raise PermissionError("访客身份无效，请重新打开房间")
        return visitor

    @staticmethod
    def _visitor_by_number(room: GameRoom, number: int) -> Visitor:
        visitor = next(
            (item for item in room.visitors.values() if item.number == int(number)),
            None,
        )
        if visitor is None:
            raise ValueError(f"房间内没有 {number} 号访客")
        return visitor

    @staticmethod
    def _normalize_strokes(value: Any) -> list[dict[str, Any]]:
        if not isinstance(value, list):
            raise ValueError("画布笔迹格式无效")
        if len(value) > 400:
            raise ValueError("画布笔画过多，请先清理部分内容")
        normalized: list[dict[str, Any]] = []
        total_points = 0
        for raw in value:
            if not isinstance(raw, dict):
                raise ValueError("画布笔迹格式无效")
            color = str(raw.get("color") or "#202522").lower()
            if not re.fullmatch(r"#[0-9a-f]{6}", color):
                raise ValueError("画笔颜色无效")
            try:
                width = float(raw.get("width") or 4)
            except (TypeError, ValueError):
                raise ValueError("画笔粗细无效") from None
            if not math.isfinite(width) or not 1 <= width <= 32:
                raise ValueError("画笔粗细超出范围")
            raw_points = raw.get("points")
            if not isinstance(raw_points, list) or not raw_points:
                raise ValueError("笔画没有有效坐标")
            points: list[list[float]] = []
            for point in raw_points:
                if not isinstance(point, list) or len(point) != 2:
                    raise ValueError("笔画坐标格式无效")
                try:
                    x, y = float(point[0]), float(point[1])
                except (TypeError, ValueError):
                    raise ValueError("笔画坐标格式无效") from None
                if not math.isfinite(x) or not math.isfinite(y) or not (
                    0 <= x <= 1 and 0 <= y <= 1
                ):
                    raise ValueError("笔画坐标超出画布")
                points.append([round(x, 5), round(y, 5)])
            total_points += len(points)
            if total_points > 12000:
                raise ValueError("画布坐标过多，请先清理部分内容")
            normalized.append(
                {"color": color, "width": round(width, 2), "points": points}
            )
        return normalized

    def _confirm_visitor_identity(
        self,
        room: GameRoom,
        visitor: Visitor,
        qq: str,
        display_name: str,
        *,
        allow_trusted_enrollment: bool,
    ) -> None:
        visitor.qq = str(qq or "").strip()
        visitor.display_name = str(display_name or "").strip()[:40]
        visitor.identity_confirmed = True
        visitor.binding_token = ""
        visitor.binding_expires_at = 0.0
        visitor.trusted_browser_enrollment_pending = allow_trusted_enrollment
        seat = room.multiplayer.seat_for_token(visitor.token)
        if seat is not None:
            seat.qq = visitor.qq
            seat.display_name = visitor.display_name
            seat.identity_confirmed = True
            if visitor.qq and not visitor.is_bot_guest:
                room.confirmed_participant_qqs.add(visitor.qq)
                room.participant_names[visitor.qq] = visitor.display_name
            self._sync_primary_player(room)

    @staticmethod
    def _difficulty_label(difficulty: Difficulty) -> str:
        return {"easy": "简单", "normal": "普通", "hard": "困难"}[difficulty]

    def _require_xiangqi_engine(self) -> PikafishService:
        if self.xiangqi_engine is None:
            raise RuntimeError("象棋引擎服务尚未配置")
        return self.xiangqi_engine

    def _is_bot_turn(self, room: GameRoom) -> bool:
        return bool(
            room.game
            and not isinstance(
                room.game,
                (
                    TurtleSoupGame,
                    DrawGuessGame,
                    BlackjackGame,
                    BattleshipGame,
                    MastermindGame,
                    TwentyQuestionsGame,
                    FateRouletteGame,
                    LudoGame,
                    LiarsBarGame,
                    OldMaidGame,
                    CustomBoardGame,
                    TruthOrDareGame,
                    *COOP_V7_GAMES,
                    *SHOWSTOPPER_V9_GAME_CLASSES,
                    *PARTY_V10_GAME_CLASSES,
                    *V13_GAME_CLASSES,
                    *V15_GAME_CLASSES,
                    *V20_GAME_CLASSES,
                ),
            )
            and self._game_is_bot_turn(room.game)
        )

    @staticmethod
    def _game_is_bot_turn(
        game: GomokuGame
        | OthelloGame
        | XiangqiGame
        | TicTacToeGame
        | Connect4Game
        | PigDiceGame
        | LiarsDiceGame
        | BlackjackGame,
    ) -> bool:
        if isinstance(game, BlackjackGame):
            return False
        if isinstance(game, LiarsDiceGame):
            return not game.finished and game.phase == "bidding" and game.turn == "bot"
        if isinstance(game, PigDiceGame):
            return game.turn == "bot"
        if isinstance(game, XiangqiGame):
            return game.turn == game.bot_side
        if isinstance(game, (GomokuGame, OthelloGame, Connect4Game)):
            return game.turn == game.bot_color
        return game.turn == game.bot_mark

    @staticmethod
    def _game_human_won(
        game: (
            GomokuGame
            | OthelloGame
            | XiangqiGame
            | TicTacToeGame
            | Connect4Game
            | LiarsDiceGame
            | BattleshipGame
            | MastermindGame
            | TwentyQuestionsGame
            | FateRouletteGame
            | LudoGame
            | LiarsBarGame
            | OldMaidGame
            | CustomBoardGame
            | TruthOrDareGame
            | HanabiGame
            | BombDefusalGame
            | BossRaidGame
            | CoopMinesweeperGame
            | CodenamesDuetGame
            | TheMindGame
            | LaserChessGame
            | AzulGame
            | ChainReactionGame
            | TsuroGame
            | PeggleGame
            | TurtleSoupGame
            | PigDiceGame
            | DrawGuessGame
            | WerewolfGame
            | AvalonGame
            | UndercoverGame
            | UnoGame
            | DrawRelayGame
            | TexasHoldemGame
            | ChessGame
            | GoGame
            | HiveGame
            | Game2048
            | DoudizhuGame
            | MahjongGame
            | SplendorGame
            | LoveLetterGame
            | DaVinciCodeGame
            | ExplodingKittensGame
            | WavelengthGame
            | MicroMysteryGame
            | PlanetMergeGame
            | WordConnectionsGame
            | StarlightEchoGame
            | StarlightRhythmGame
            | SpireClimbGame
            | StarlightAuctionGame
            | MiniMonopolyGame
            | StarlightSettlersGame
            | AutoBattlerGame
            | StarlightChaseGame
            | BlokusGame
            | CarcassonneGame
            | StarlightCourtGame
            | MiniTrpgGame
        ),
    ) -> bool:
        if isinstance(game, MULTIPLAYER_LOBBY_GAME_CLASSES):
            return bool(game.human_won())
        if isinstance(game, COOP_V7_GAMES):
            return bool(game.coop_won or game.winner == "team")
        if isinstance(
            game,
            (
                PigDiceGame,
                TurtleSoupGame,
                LiarsDiceGame,
                BattleshipGame,
                MastermindGame,
                TwentyQuestionsGame,
                FateRouletteGame,
                LudoGame,
                LiarsBarGame,
                OldMaidGame,
                CustomBoardGame,
                TruthOrDareGame,
                *SHOWSTOPPER_V9_GAME_CLASSES,
                *V13_DUEL_GAME_CLASSES,
                *V15_DUEL_GAME_CLASSES,
                *V20_DUEL_GAME_CLASSES,
            ),
        ):
            return game.winner == "human"
        if isinstance(game, DrawGuessGame):
            return game.solved
        if isinstance(game, XiangqiGame):
            return game.winner == game.human_side
        if isinstance(game, (GomokuGame, OthelloGame, Connect4Game)):
            return game.winner == game.human_color
        return game.winner == game.human_mark

    @staticmethod
    def _game_label(game_type: GameType) -> str:
        return {
            "gomoku": "五子棋",
            "xiangqi": "中国象棋",
            "tictactoe": "井字棋",
            "othello": "黑白棋",
            "connect4": "四子棋",
            "liars_dice": "大话骰",
            "battleship": "海战棋",
            "mastermind": "珠玑妙算",
            "twenty_questions": "20问",
            "fate_roulette": "命运轮盘",
            "ludo": "飞行棋",
            "liars_bar": "骗子酒馆",
            "old_maid": "抽鬼牌",
            "custom_board": "自定义冒险棋",
            "truth_or_dare": "真心话大冒险",
            "hanabi": "烟花协奏",
            "bomb_defusal": "双人拆弹",
            "boss_raid": "秘境共斗",
            "coop_minesweeper": "协力扫雷",
            "codenames_duet": "双人代号",
            "the_mind": "心灵感应",
            "laser_chess": "星镜折射",
            "azul": "琉璃花窗",
            "chain_reaction": "量子链爆",
            "tsuro": "星河航道",
            "peggle": "星辉弹珠",
            "turtle_soup": "海龟汤",
            "pig_dice": "贪心骰子",
            "draw_guess": "你画我猜",
            "blackjack": "二十一点",
            "werewolf": "月影狼人杀",
            "avalon": "阿瓦隆",
            "undercover": "谁是卧底",
            "uno": "霓虹UNO",
            "draw_relay": "灵魂画手传声筒",
            "texas_holdem": "星曜德州扑克",
            "chess": "国际象棋",
            "go": "迷你围棋",
            "hive": "昆虫棋",
            "game_2048": "星穹2048",
            "doudizhu": "斗地主",
            "mahjong": "星穹麻将",
            "splendor": "璀璨宝石",
            "love_letter": "星穹密信",
            "da_vinci_code": "达芬奇密码",
            "exploding_kittens": "超新星炸弹猫",
            "wavelength": "星盘波长",
            "micro_mystery": "迷你搜证推理",
            "planet_merge": "行星大合成",
            "word_connections": "星穹连词",
            "starlight_echo": "星盘回响",
            "starlight_rhythm": "星轨节拍",
            "spire_climb": "星穹爬塔",
            "starlight_auction": "星穹拍卖行",
            "mini_monopoly": "迷你星际大富翁",
            "starlight_settlers": "星海拓荒",
            "auto_battler": "星穹迷你自走棋",
            "starlight_chase": "星海追凶",
            "blokus": "星界拼砖",
            "carcassonne": "星界卡卡颂",
            "starlight_court": "星穹荒诞法庭",
            "mini_trpg": "10回合微跑团",
            **V20_GAME_LABELS,
        }[game_type]

    @staticmethod
    def _normalize_peggle_board(value: Any, *, fallback: str = "") -> str:
        raw = str(value or "").strip()
        if not raw:
            return ""
        mapped = _PEGGLE_BOARD_ALIASES.get(
            raw, _PEGGLE_BOARD_ALIASES.get(raw.lower())
        )
        if mapped is not None:
            return mapped
        return fallback

    def _resolve_peggle_board(self, board_id: Any, side: Any) -> str:
        raw_board = str(board_id or "").strip()
        if raw_board:
            mapped = _PEGGLE_BOARD_ALIASES.get(
                raw_board, _PEGGLE_BOARD_ALIASES.get(raw_board.lower())
            )
            if mapped is not None:
                return mapped
            # Pass unrecognized explicit board_id through so PeggleGame raises a crisp ValueError
            return raw_board
        raw_side = str(side or "").strip()
        if raw_side:
            mapped_side = _PEGGLE_BOARD_ALIASES.get(
                raw_side, _PEGGLE_BOARD_ALIASES.get(raw_side.lower())
            )
            if mapped_side is not None:
                return mapped_side
        return self.peggle_default_board

    @staticmethod
    def _turtle_soup_game(room: GameRoom) -> TurtleSoupGame:
        if room.game_type != "turtle_soup" or not isinstance(room.game, TurtleSoupGame):
            raise ValueError("当前房间不是海龟汤")
        return room.game

    def _require_turtle_soup_player(
        self,
        room: GameRoom,
        *,
        source: str,
        visitor_token: str,
        actor_qq: str,
    ) -> int:
        expected_token = (
            room.multiplayer.current_token
            if room.multiplayer.enabled
            else room.player_token
        )
        if source == "web":
            visitor = self._visitor(room, visitor_token)
            if visitor.token != expected_token:
                raise PermissionError("还没有轮到你这个当前玩家推进海龟汤")
            return visitor.number
        if room.multiplayer.enabled:
            seat = room.multiplayer.seat_for_qq(actor_qq)
            if seat is None:
                raise PermissionError("你的 QQ 尚未绑定到玩家席，请在 WebUI 操作")
            if seat.visitor_token != expected_token:
                raise PermissionError("还没有轮到你这个当前玩家推进海龟汤")
            visitor = room.visitors.get(seat.visitor_token)
            if visitor is None:
                raise PermissionError("绑定的玩家席已经失效")
            return visitor.number
        if not room.player_qq or str(actor_qq or "") != room.player_qq:
            raise PermissionError("只有当前玩家可以推进海龟汤")
        player = room.player
        if player is None:
            raise PermissionError("当前玩家席已经失效")
        return player.number

    def _party_defaults_dict(self) -> dict[str, Any]:
        return {
            "werewolf_default_preset": self.werewolf_default_preset,
            "werewolf_ai_speech_mode": self.werewolf_ai_speech_mode,
            "undercover_ai_speech_mode": self.undercover_ai_speech_mode,
            "uno_stack_draw": self.uno_stack_draw,
            "texas_holdem_starting_chips": self.texas_holdem_starting_chips,
            "texas_holdem_max_hands": self.texas_holdem_max_hands,
            "go_board_size": self.go_board_size,
            "mahjong_default_players": self.mahjong_default_players,
            "wavelength_target_score": self.wavelength_target_score,
            "micro_mystery_ai_interrogation": self.micro_mystery_ai_interrogation,
        }

    def refresh_party_defaults(self) -> None:
        """Propagate updated party defaults to all active rooms."""
        defaults = self._party_defaults_dict()
        for room in self.rooms.values():
            room.party_defaults = dict(defaults)

    @staticmethod
    def _parse_bool(value: Any, default: bool) -> bool:
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        text = str(value).strip().lower()
        if text in {"1", "true", "yes", "on", "approve", "success"}:
            return True
        if text in {"0", "false", "no", "off", "reject", "fail"}:
            return False
        return default

    @staticmethod
    def _parse_required_bool(
        data: Mapping[str, Any], primary_key: str, fallback_key: str = ""
    ) -> bool:
        raw = data.get(primary_key)
        if raw is None and fallback_key:
            raw = data.get(fallback_key)
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, int) and raw in {0, 1}:
            return bool(raw)
        if isinstance(raw, str):
            lower = raw.strip().lower()
            if lower in {"1", "true", "yes", "approve", "success"}:
                return True
            if lower in {"0", "false", "no", "reject", "fail"}:
                return False
        raise ValueError(f"参数 {primary_key} 必须为布尔值")

    @staticmethod
    def _parse_int(value: Any, label: str, *, default: int | None = None) -> int:
        if value is None or value == "":
            if default is not None:
                return default
            raise ValueError(f"缺少有效的数值参数：{label}")
        if isinstance(value, bool):
            raise ValueError(f"参数 {label} 必须为整数")
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValueError(f"参数 {label} 必须为整数") from None

    @staticmethod
    def _merge_party_start_options(
        payload: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        data = dict(payload or {})
        nested = data.get("options")
        merged: dict[str, Any] = dict(nested) if isinstance(nested, Mapping) else {}
        for key, value in data.items():
            if key not in {"action", "visitor_token", "options"}:
                merged[key] = value
        return merged

    @staticmethod
    def _party_seat_id_for_visitor(game: Any, visitor_number: int) -> str:
        lookup = getattr(game, "seat_id_for_visitor", None)
        if callable(lookup):
            seat_id = lookup(visitor_number)
            if seat_id:
                return str(seat_id)
        for seat in getattr(game, "seats", ()):
            if (
                not getattr(seat, "is_ai", False)
                and getattr(seat, "visitor_number", None) == visitor_number
            ):
                return str(seat.seat_id)
        raise PermissionError("你不在本局已入座玩家名单中")

    @staticmethod
    def _has_pending_ai_speeches(game: Any) -> bool:
        if not isinstance(game, (WerewolfGame, UndercoverGame)) or game.finished:
            return False
        if getattr(game, "ai_speeches_pending", False):
            return True
        pending_fn = getattr(game, "pending_ai_speeches", None)
        return bool(callable(pending_fn) and pending_fn())

    @staticmethod
    def _step_party_ai_locked(game: Any) -> None:
        if game.finished:
            return
        if isinstance(game, (UnoGame, TexasHoldemGame)):
            for _ in range(40):
                if game.finished:
                    break
                if game.step_ai() is None:
                    break
        elif isinstance(game, DrawRelayGame):
            for _ in range(12):
                if game.finished or game.phase == "cinema":
                    break
                if not game.fill_ai_step():
                    break
        elif isinstance(game, AvalonGame):
            game.step_ai()

    def _build_party_roster(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        target_players: int | None = None,
        fill_ai: bool = True,
    ) -> list[dict[str, Any]]:
        min_p, max_p, default_p = MULTIPLAYER_LOBBY_PLAYER_BOUNDS[game_type]
        if game_type == "mahjong":
            default_p = max(min_p, min(self.mahjong_default_players, max_p))
        players: list[dict[str, Any]] = []
        for seat in room.multiplayer.seats:
            visitor = room.visitors.get(seat.visitor_token)
            if visitor is None:
                continue
            players.append(
                {
                    "seat_id": f"h_{visitor.number}",
                    "visitor_number": visitor.number,
                    "name": (visitor.display_name or f"{visitor.number}号").strip(),
                    "is_ai": False,
                    "persona": "",
                }
            )
        if not players:
            raise ValueError("请先入座玩家席后再开始对局")
        if len(players) > max_p:
            raise ValueError(
                f"{self._game_label(game_type)}最多支持 {max_p} 名玩家，当前已入座 {len(players)} 人"
            )
        if not fill_ai:
            if len(players) < min_p:
                raise ValueError("真人玩家人数不足，请邀请更多好友入座或开启 AI 补位")
            return players

        if target_players is None:
            desired = max(len(players), default_p)
        else:
            desired = self._parse_int(target_players, "target_players")
            if desired < min_p or desired > max_p:
                raise ValueError(
                    f"{self._game_label(game_type)}需要 {min_p} 至 {max_p} 名玩家"
                )
            desired = max(desired, len(players))
        desired = min(max(desired, min_p), max_p)

        if len(players) < desired:
            first_ai_name = str(room.bot_name or "").strip()[:24] or "星澜"
            ai_names = [first_ai_name] + [
                name for name in _PARTY_AI_NAMES if name != first_ai_name
            ]
            ai_idx = 1
            while len(players) < desired:
                ai_name = (
                    ai_names[ai_idx - 1]
                    if ai_idx - 1 < len(ai_names)
                    else f"星伴{ai_idx}"
                )
                persona = _PARTY_AI_PERSONAS[(ai_idx - 1) % len(_PARTY_AI_PERSONAS)]
                players.append(
                    {
                        "seat_id": f"ai_{ai_idx}",
                        "visitor_number": None,
                        "name": ai_name,
                        "is_ai": True,
                        "persona": persona,
                    }
                )
                ai_idx += 1
        return players

    def _create_party_game_locked(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        options: Mapping[str, Any] | None = None,
    ) -> (
        WerewolfGame
        | AvalonGame
        | UndercoverGame
        | UnoGame
        | DrawRelayGame
        | TexasHoldemGame
    ):
        opts = dict(options or {})
        fill_ai = self._parse_bool(opts.get("fill_ai"), True)
        raw_target = opts.get("target_players")
        target_players = (
            None
            if raw_target is None or raw_target == ""
            else self._parse_int(raw_target, "target_players")
        )

        if game_type == "werewolf":
            raw_preset = str(
                opts.get("preset") or self.werewolf_default_preset
            ).strip().lower()
            preset = raw_preset if raw_preset in {"6p_fast", "9p_std"} else self.werewolf_default_preset
            if target_players is None:
                target_players = 9 if preset == "9p_std" else 6
            raw_mode = str(
                opts.get("ai_speech_mode")
                or room.party_defaults.get("werewolf_ai_speech_mode")
                or self.werewolf_ai_speech_mode
            ).strip().lower()
            speech_mode: Literal["llm", "rule"] = (
                "rule" if raw_mode == "rule" else "llm"
            )
            witch_self_save = self._parse_bool(opts.get("witch_night1_self_save"), True)
            players = self._build_party_roster(
                room, "werewolf", target_players=target_players, fill_ai=fill_ai
            )
            return WerewolfGame(
                players,
                preset=preset,
                ai_speech_mode=speech_mode,
                witch_night1_self_save=witch_self_save,
                auto_step_ai=True,
            )

        if game_type == "avalon":
            players = self._build_party_roster(
                room, "avalon", target_players=target_players, fill_ai=fill_ai
            )
            return AvalonGame(players, auto_step_ai=True)

        if game_type == "undercover":
            category = str(opts.get("category") or "random").strip().lower() or "random"
            custom_civ = str(opts.get("custom_civilian_word") or "").strip()
            custom_uc = str(opts.get("custom_undercover_word") or "").strip()
            include_blank = self._parse_bool(opts.get("include_blank"), False)
            undercover_count = self._parse_int(
                opts.get("undercover_count"), "undercover_count", default=0
            )
            raw_mode = str(
                opts.get("ai_speech_mode")
                or room.party_defaults.get("undercover_ai_speech_mode")
                or self.undercover_ai_speech_mode
            ).strip().lower()
            speech_mode = "rule" if raw_mode == "rule" else "llm"
            players = self._build_party_roster(
                room, "undercover", target_players=target_players, fill_ai=fill_ai
            )
            return UndercoverGame(
                players,
                category=category,
                custom_civilian_word=custom_civ,
                custom_undercover_word=custom_uc,
                include_blank=include_blank,
                undercover_count=undercover_count,
                ai_speech_mode=speech_mode,
                auto_step_ai=True,
            )

        if game_type == "uno":
            stack_draw = self._parse_bool(opts.get("stack_draw"), self.uno_stack_draw)
            starting_hand = self._parse_int(
                opts.get("starting_hand"), "starting_hand", default=7
            )
            players = self._build_party_roster(
                room, "uno", target_players=target_players, fill_ai=fill_ai
            )
            return UnoGame(
                players,
                stack_draw=stack_draw,
                starting_hand=starting_hand,
            )

        if game_type == "draw_relay":
            total_steps = self._parse_int(
                opts.get("total_steps"), "total_steps", default=0
            )
            players = self._build_party_roster(
                room, "draw_relay", target_players=target_players, fill_ai=fill_ai
            )
            return DrawRelayGame(players, total_steps=total_steps)

        if game_type == "texas_holdem":
            starting_chips = self._parse_int(
                opts.get("starting_chips"),
                "starting_chips",
                default=self.texas_holdem_starting_chips,
            )
            small_blind = self._parse_int(
                opts.get("small_blind"), "small_blind", default=10
            )
            big_blind = self._parse_int(
                opts.get("big_blind"),
                "big_blind",
                default=max(20, small_blind * 2),
            )
            max_hands = self._parse_int(
                opts.get("max_hands"),
                "max_hands",
                default=self.texas_holdem_max_hands,
            )
            players = self._build_party_roster(
                room, "texas_holdem", target_players=target_players, fill_ai=fill_ai
            )
            return TexasHoldemGame(
                players,
                starting_chips=starting_chips,
                small_blind=small_blind,
                big_blind=big_blind,
                max_hands=max_hands,
            )

        raise ValueError(f"不支持的多人派对游戏：{game_type}")

    @staticmethod
    def _party_start_message(game: Any) -> str:
        seat_count = len(getattr(game, "seats", ()))
        ai_count = sum(1 for seat in getattr(game, "seats", ()) if seat.is_ai)
        human_count = seat_count - ai_count
        if isinstance(game, WerewolfGame):
            preset_label = "9人标准局" if game.preset == "9p_std" else "6人极速局"
            return (
                f"新一局月影狼人杀开始（{preset_label} · {human_count} 真人 / {ai_count} AI），"
                "天黑请闭眼，请查看自己的私密身份卡。"
            )
        if isinstance(game, AvalonGame):
            return (
                f"新一局阿瓦隆开始（{seat_count} 人局 · {human_count} 真人 / {ai_count} AI），"
                "圆桌骑士集结完毕，请查看私密阵营视野。"
            )
        if isinstance(game, UndercoverGame):
            cat_label = UNDERCOVER_CATEGORY_LABELS.get(
                game.resolved_category, game.resolved_category
            )
            return (
                f"新一局谁是卧底开始（词库：{cat_label} · {seat_count} 人局），"
                "词语已私密派发，请用一句话隐晦描述你的词！"
            )
        if isinstance(game, UnoGame):
            stack_note = "允许叠加 +2/+4" if game.stack_draw else "禁止叠加罚牌"
            return (
                f"新一局霓虹UNO开始（{seat_count} 人局 · {stack_note}），"
                "率先打光手牌并在剩 1 张时喊出 UNO 吧！"
            )
        if isinstance(game, DrawRelayGame):
            return (
                f"新一局灵魂画手传声筒开始（{seat_count} 人局 · 共 {game.total_steps} 步接龙），"
                "请先输入你的天马行空出题词！"
            )
        if isinstance(game, TexasHoldemGame):
            return (
                f"新一局星曜德州扑克开始（{seat_count} 人局 · 起始筹码 {game.starting_chips} · 共 {game.max_hands} 手），"
                f"盲注 {game.small_blind}/{game.big_blind}，底牌已私密派发！"
            )
        return "新一局多人派对游戏开始！"

    async def _maybe_dispatch_party_ai_speeches(self, room: GameRoom) -> None:
        async with room.lock:
            if (
                room.status != "active"
                or not isinstance(room.game, (WerewolfGame, UndercoverGame))
                or not self._has_pending_ai_speeches(room.game)
            ):
                return
            game = room.game
            game_type = room.game_type
            round_num = game.round
            speech_mode = game.ai_speech_mode
            use_rule_now = speech_mode == "rule" or self.event_callback is None
        if use_rule_now:
            if isinstance(game, WerewolfGame):
                speeches = await generate_werewolf_speeches(game, mode="rule")
            else:
                speeches = await generate_undercover_speeches(game, mode="rule")
            await self.apply_party_ai_speeches(room, game_type, round_num, speeches)
            return
        await self._emit(
            "party_ai_speeches_needed",
            room,
            {"game_type": game_type, "round": round_num},
        )

    async def apply_party_ai_speeches(
        self,
        room: GameRoom,
        game_type: str,
        round_num: int,
        speeches: Mapping[str, str],
    ) -> list[dict[str, Any]]:
        """Commit batch-generated AI speeches if the room is still on the same round."""
        finished = False
        applied: list[dict[str, Any]] = []
        next_pending = False
        async with room.lock:
            if (
                room.status != "active"
                or room.game_type != game_type
                or not isinstance(room.game, (WerewolfGame, UndercoverGame))
                or room.game.finished
                or room.game.round != int(round_num)
            ):
                return []
            if not self._has_pending_ai_speeches(room.game):
                return []
            applied = room.game.apply_ai_speeches(dict(speeches or {}))
            if applied:
                room.touch()
            finished = room.game.finished
            if (
                not finished
                and room.game.round != int(round_num)
                and self._has_pending_ai_speeches(room.game)
            ):
                next_pending = True
        if applied:
            await self._emit(
                "party_changed",
                room,
                {
                    "game_type": game_type,
                    "action": "ai_speeches",
                    "count": len(applied),
                },
            )
        if finished:
            await self._finish_game(room)
        elif next_pending:
            await self._maybe_dispatch_party_ai_speeches(room)
        return applied

    async def werewolf_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Handle all Moonshadow Werewolf actions including lobby start."""
        normalized = str(action or "").strip().lower()
        data = dict(payload or {})
        if room.game_type != "werewolf":
            raise ValueError("当前房间不是月影狼人杀")
        if normalized == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(room, visitor_token, "", options=opts)
            return {"action": "start", "started": True}
        if normalized == "set_speech_mode":
            mode = str(
                data.get("mode") or data.get("ai_speech_mode") or ""
            ).strip().lower()
            if mode not in {"llm", "rule"}:
                raise ValueError("AI 发言模式只能是 llm 或 rule")
            should_dispatch = False
            async with room.lock:
                visitor = self._visitor(room, visitor_token)
                if room.multiplayer.seat_for_token(visitor.token) is None:
                    raise PermissionError("只有已入座的玩家可以切换 AI 发言模式")
                room.party_defaults["werewolf_ai_speech_mode"] = mode
                if isinstance(room.game, WerewolfGame):
                    room.game.ai_speech_mode = mode  # type: ignore[assignment]
                    should_dispatch = (
                        room.status == "active"
                        and self._has_pending_ai_speeches(room.game)
                    )
                room.touch()
            await self._emit(
                "party_changed",
                room,
                {"game_type": "werewolf", "action": "set_speech_mode", "mode": mode},
            )
            if should_dispatch:
                await self._maybe_dispatch_party_ai_speeches(room)
            return {"action": "set_speech_mode", "ai_speech_mode": mode}

        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.status != "active" or not isinstance(room.game, WerewolfGame):
                raise ValueError("当前没有正在进行的月影狼人杀")
            game = room.game
            seat_id = self._party_seat_id_for_visitor(game, visitor.number)
            if normalized == "night_kill":
                target = str(
                    data.get("target_seat_id") or data.get("target") or ""
                ).strip()
                res = game.night_kill(seat_id, target)
            elif normalized == "wolf_chat":
                text = str(data.get("text") or data.get("message") or "")
                res = game.wolf_chat(seat_id, text)
            elif normalized == "seer_check":
                target = str(
                    data.get("target_seat_id") or data.get("target") or ""
                ).strip()
                res = game.seer_check(seat_id, target)
            elif normalized in {
                "witch_action",
                "witch_save",
                "witch_poison",
                "witch_pass",
            }:
                if normalized == "witch_save":
                    w_act = "save"
                elif normalized == "witch_poison":
                    w_act = "poison"
                elif normalized == "witch_pass":
                    w_act = "pass"
                else:
                    w_act = str(
                        data.get("witch_act")
                        or data.get("sub_action")
                        or data.get("mode")
                        or data.get("choice")
                        or data.get("witch_action")
                        or ""
                    ).strip().lower()
                raw_target = data.get("target_seat_id") or data.get("target")
                target_str = str(raw_target).strip() if raw_target else None
                res = game.witch_action(seat_id, w_act, target_seat_id=target_str)  # type: ignore[arg-type]
            elif normalized in {"hunter_shoot", "hunter_skip"}:
                raw_target = (
                    None
                    if normalized == "hunter_skip"
                    else (data.get("target_seat_id") or data.get("target"))
                )
                target_str = str(raw_target).strip() if raw_target else None
                res = game.hunter_shoot(seat_id, target_seat_id=target_str)
            elif normalized == "speak":
                text = str(data.get("text") or data.get("message") or "")
                res = game.speak(seat_id, text)
            elif normalized in {"ready_vote", "end_speech"}:
                res = game.ready_vote(seat_id)
            elif normalized in {"advance_to_vote", "start_vote"}:
                res = game.advance_to_vote(seat_id)
            elif normalized == "vote":
                raw_target = (
                    data.get("target_seat_id")
                    if "target_seat_id" in data
                    else data.get("target")
                )
                if raw_target is None or str(raw_target).strip().lower() in {
                    "",
                    "abstain",
                    "skip",
                }:
                    target_str = None
                else:
                    target_str = str(raw_target).strip()
                res = game.vote(seat_id, target_str)
            else:
                raise ValueError(f"不支持的月影狼人杀操作：{action}")
            room.touch()
            finished = game.finished
        await self._emit(
            "party_changed",
            room,
            {"game_type": "werewolf", "action": normalized},
        )
        if finished:
            await self._finish_game(room)
        else:
            await self._maybe_dispatch_party_ai_speeches(room)
        return {"action": normalized, "result": res}

    async def avalon_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Handle all Avalon actions including lobby start."""
        normalized = str(action or "").strip().lower()
        data = dict(payload or {})
        if room.game_type != "avalon":
            raise ValueError("当前房间不是阿瓦隆")
        if normalized == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(room, visitor_token, "", options=opts)
            return {"action": "start", "started": True}
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.status != "active" or not isinstance(room.game, AvalonGame):
                raise ValueError("当前没有正在进行的阿瓦隆")
            game = room.game
            seat_id = self._party_seat_id_for_visitor(game, visitor.number)
            if normalized == "propose_team":
                raw_team = (
                    data.get("team_seat_ids")
                    if "team_seat_ids" in data
                    else data.get("team")
                    if "team" in data
                    else data.get("members")
                )
                if not isinstance(raw_team, list):
                    raise ValueError("提议出征队伍需要提供座位编号数组")
                res = game.propose_team(seat_id, [str(item).strip() for item in raw_team])
            elif normalized == "vote_team":
                approve = self._parse_required_bool(data, "approve", "vote")
                res = game.vote_team(seat_id, approve)
            elif normalized == "quest_vote":
                success = self._parse_required_bool(data, "success", "vote")
                res = game.quest_vote(seat_id, success)
            elif normalized == "assassinate":
                target = str(
                    data.get("target_seat_id") or data.get("target") or ""
                ).strip()
                res = game.assassinate(seat_id, target)
            else:
                raise ValueError(f"不支持的阿瓦隆操作：{action}")
            self._step_party_ai_locked(game)
            room.touch()
            finished = game.finished
        await self._emit(
            "party_changed",
            room,
            {"game_type": "avalon", "action": normalized},
        )
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res}

    async def undercover_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Handle all Who is Undercover actions including lobby start."""
        normalized = str(action or "").strip().lower()
        data = dict(payload or {})
        if room.game_type != "undercover":
            raise ValueError("当前房间不是谁是卧底")
        if normalized == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(room, visitor_token, "", options=opts)
            return {"action": "start", "started": True}
        if normalized == "set_speech_mode":
            mode = str(
                data.get("mode") or data.get("ai_speech_mode") or ""
            ).strip().lower()
            if mode not in {"llm", "rule"}:
                raise ValueError("AI 发言模式只能是 llm 或 rule")
            should_dispatch = False
            async with room.lock:
                visitor = self._visitor(room, visitor_token)
                if room.multiplayer.seat_for_token(visitor.token) is None:
                    raise PermissionError("只有已入座的玩家可以切换 AI 发言模式")
                room.party_defaults["undercover_ai_speech_mode"] = mode
                if isinstance(room.game, UndercoverGame):
                    room.game.ai_speech_mode = mode  # type: ignore[assignment]
                    should_dispatch = (
                        room.status == "active"
                        and self._has_pending_ai_speeches(room.game)
                    )
                room.touch()
            await self._emit(
                "party_changed",
                room,
                {"game_type": "undercover", "action": "set_speech_mode", "mode": mode},
            )
            if should_dispatch:
                await self._maybe_dispatch_party_ai_speeches(room)
            return {"action": "set_speech_mode", "ai_speech_mode": mode}

        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.status != "active" or not isinstance(room.game, UndercoverGame):
                raise ValueError("当前没有正在进行的谁是卧底")
            game = room.game
            seat_id = self._party_seat_id_for_visitor(game, visitor.number)
            if normalized == "speak":
                text = str(
                    data.get("text") or data.get("clue") or data.get("message") or ""
                )
                res = game.speak(seat_id, text)
            elif normalized == "vote":
                target = str(
                    data.get("target_seat_id") or data.get("target") or ""
                ).strip()
                res = game.vote(seat_id, target)
            else:
                raise ValueError(f"不支持的谁是卧底操作：{action}")
            room.touch()
            finished = game.finished
        await self._emit(
            "party_changed",
            room,
            {"game_type": "undercover", "action": normalized},
        )
        if finished:
            await self._finish_game(room)
        else:
            await self._maybe_dispatch_party_ai_speeches(room)
        return {"action": normalized, "result": res}

    async def uno_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Handle all Neon UNO actions and auto-step AI turns."""
        normalized = str(action or "").strip().lower()
        data = dict(payload or {})
        if room.game_type != "uno":
            raise ValueError("当前房间不是霓虹UNO")
        if normalized == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(room, visitor_token, "", options=opts)
            return {"action": "start", "started": True}
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.status != "active" or not isinstance(room.game, UnoGame):
                raise ValueError("当前没有正在进行的霓虹UNO")
            game = room.game
            seat_id = self._party_seat_id_for_visitor(game, visitor.number)
            if normalized == "play_card":
                card_id = str(data.get("card_id") or "").strip()
                chosen_color = str(
                    data.get("chosen_color") or data.get("color") or ""
                ).strip().lower()
                res = game.play_card(seat_id, card_id, chosen_color=chosen_color)
            elif normalized == "draw_card":
                res = game.draw_card(seat_id)
            elif normalized == "pass_turn":
                res = game.pass_turn(seat_id)
            elif normalized == "call_uno":
                res = game.call_uno(seat_id)
            elif normalized == "catch_uno":
                target = str(
                    data.get("target_seat_id") or data.get("target") or ""
                ).strip()
                res = game.catch_uno(seat_id, target)
            else:
                raise ValueError(f"不支持的霓虹UNO操作：{action}")
            self._step_party_ai_locked(game)
            room.touch()
            finished = game.finished
        await self._emit(
            "party_changed",
            room,
            {"game_type": "uno", "action": normalized},
        )
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res}

    async def draw_relay_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Handle all Draw Relay (Telephone Pictionary) actions and auto-fill AI steps."""
        normalized = str(action or "").strip().lower()
        data = dict(payload or {})
        if room.game_type != "draw_relay":
            raise ValueError("当前房间不是灵魂画手传声筒")
        if normalized == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(room, visitor_token, "", options=opts)
            return {"action": "start", "started": True}
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.status != "active" or not isinstance(room.game, DrawRelayGame):
                raise ValueError("当前没有正在进行的灵魂画手传声筒")
            game = room.game
            seat_id = self._party_seat_id_for_visitor(game, visitor.number)
            if normalized == "submit_prompt":
                text = str(data.get("text") or data.get("prompt") or "")
                res = game.submit_prompt(seat_id, text)
                self._step_party_ai_locked(game)
            elif normalized == "submit_drawing":
                strokes = data.get("strokes")
                if not isinstance(strokes, list):
                    raise ValueError("画作笔迹必须为数组格式")
                res = game.submit_drawing(seat_id, strokes)
                self._step_party_ai_locked(game)
            elif normalized == "submit_guess":
                text = str(data.get("text") or data.get("guess") or "")
                res = game.submit_guess(seat_id, text)
                self._step_party_ai_locked(game)
            elif normalized == "cinema_next":
                res = game.cinema_next(seat_id)
            elif normalized == "cinema_prev":
                res = game.cinema_prev(seat_id)
            elif normalized == "cinema_select":
                chain_index = self._parse_int(
                    data.get("chain_index"), "chain_index", default=0
                )
                step_index = self._parse_int(
                    data.get("step_index"), "step_index", default=0
                )
                res = game.cinema_select(seat_id, chain_index, step_index)
            elif normalized == "finish_cinema":
                res = game.finish_cinema(seat_id)
            else:
                raise ValueError(f"不支持的灵魂画手传声筒操作：{action}")
            room.touch()
            finished = game.finished
        await self._emit(
            "party_changed",
            room,
            {"game_type": "draw_relay", "action": normalized},
        )
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res}

    async def texas_holdem_action(
        self,
        room: GameRoom,
        visitor_token: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Handle all Starlight Texas Hold'em actions and auto-step AI turns."""
        normalized = str(action or "").strip().lower()
        data = dict(payload or {})
        if room.game_type != "texas_holdem":
            raise ValueError("当前房间不是星曜德州扑克")
        if normalized == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(room, visitor_token, "", options=opts)
            return {"action": "start", "started": True}
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            if room.status != "active" or not isinstance(room.game, TexasHoldemGame):
                raise ValueError("当前没有正在进行的星曜德州扑克")
            game = room.game
            seat_id = self._party_seat_id_for_visitor(game, visitor.number)
            if normalized == "fold":
                res = game.fold(seat_id)
            elif normalized == "check":
                res = game.check(seat_id)
            elif normalized == "call":
                res = game.call(seat_id)
            elif normalized in {"raise", "bet", "raise_bet", "raise_to"}:
                raw_amount = (
                    data.get("amount")
                    if data.get("amount") is not None
                    else data.get("raise_to")
                )
                amount = self._parse_int(raw_amount, "amount")
                res = game.raise_bet(seat_id, amount)
            elif normalized == "all_in":
                res = game.all_in(seat_id)
            elif normalized == "next_hand":
                res = game.next_hand(seat_id)
            elif normalized == "end_match":
                res = game.end_match(seat_id)
            else:
                raise ValueError(f"不支持的星曜德州扑克操作：{action}")
            self._step_party_ai_locked(game)
            room.touch()
            finished = game.finished
        await self._emit(
            "party_changed",
            room,
            {"game_type": "texas_holdem", "action": normalized},
        )
        if finished:
            await self._finish_game(room)
        return {"action": normalized, "result": res}

    # ------------------------------------------------------------------
    # v0.13.0 Unified 12-Game Lifecycle & Action Engine
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_v13_llm_text(raw: Any, *, max_len: int = 200) -> str:
        text = str(raw or "").strip()
        if not text:
            return ""
        first_line = next(
            (line.strip() for line in text.splitlines() if line.strip()),
            "",
        )
        cleaned = first_line.strip(" \"'“”‘’「」『』《》`")
        cleaned = " ".join(cleaned.split())
        if len(cleaned) > max_len:
            cleaned = cleaned[: max_len - 1].rstrip() + "…"
        return cleaned

    def _create_v13_duel_game_locked(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        side: str = "",
        options: Mapping[str, Any] | None = None,
    ) -> ChessGame | GoGame | HiveGame | Game2048:
        opts = self._merge_party_start_options(options)
        raw_side = str(opts.get("side") or side or "").strip().lower()
        if raw_side == "bot_black":
            raw_side = "human_white"

        if game_type == "chess":
            chosen_side = (
                raw_side
                if raw_side in {"human_white", "human_black", "random"}
                else "human_white"
            )
            return ChessGame(side=chosen_side, difficulty=room.difficulty)

        if game_type == "go":
            raw_size = opts.get("board_size", self.go_board_size)
            try:
                parsed_size = int(str(raw_size).strip())
            except (TypeError, ValueError):
                parsed_size = self.go_board_size
            board_size = 13 if parsed_size == 13 else 9
            chosen_side = (
                raw_side
                if raw_side in {"human_black", "human_white", "random"}
                else "human_black"
            )
            return GoGame(
                board_size=board_size,
                side=chosen_side,
                difficulty=room.difficulty,
            )

        if game_type == "hive":
            chosen_side = (
                raw_side
                if raw_side in {"human_white", "human_black", "random"}
                else "human_white"
            )
            return HiveGame(side=chosen_side, difficulty=room.difficulty)

        if game_type == "game_2048":
            raw_mode = str(opts.get("mode") or "duel").strip().lower()
            mode = "solo" if raw_mode == "solo" else "duel"
            raw_max = opts.get("max_moves")
            max_moves = (
                None
                if raw_max is None or raw_max == ""
                else self._parse_int(raw_max, "max_moves")
            )
            return Game2048(
                mode=mode,
                max_moves=max_moves,
                difficulty=room.difficulty,
            )

        raise ValueError(f"不支持的 v0.13 双人对战游戏：{game_type}")

    def _create_v13_multi_game_locked(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        options: Mapping[str, Any] | None = None,
    ) -> (
        DoudizhuGame
        | MahjongGame
        | SplendorGame
        | LoveLetterGame
        | DaVinciCodeGame
        | ExplodingKittensGame
        | WavelengthGame
        | MicroMysteryGame
    ):
        opts = self._merge_party_start_options(options)
        fill_ai = self._parse_bool(opts.get("fill_ai"), True)
        raw_target = opts.get("target_players")
        target_players = (
            None
            if raw_target is None or raw_target == ""
            else self._parse_int(raw_target, "target_players")
        )
        players = self._build_party_roster(
            room, game_type, target_players=target_players, fill_ai=fill_ai
        )

        if game_type == "doudizhu":
            return DoudizhuGame(players)
        if game_type == "mahjong":
            return MahjongGame(players)
        if game_type == "splendor":
            target_points = self._parse_int(
                opts.get("target_points"), "target_points", default=15
            )
            return SplendorGame(players, target_points=target_points)
        if game_type == "love_letter":
            raw_tokens = opts.get("target_tokens")
            target_tokens = (
                None
                if raw_tokens is None or raw_tokens == ""
                else self._parse_int(raw_tokens, "target_tokens")
            )
            return LoveLetterGame(players, target_tokens=target_tokens)
        if game_type == "da_vinci_code":
            return DaVinciCodeGame(players)
        if game_type == "exploding_kittens":
            return ExplodingKittensGame(players)
        if game_type == "wavelength":
            target_score = self._parse_int(
                opts.get("target_score"),
                "target_score",
                default=self.wavelength_target_score,
            )
            max_rounds = self._parse_int(
                opts.get("max_rounds"), "max_rounds", default=6
            )
            return WavelengthGame(
                players,
                target_score=target_score,
                max_rounds=max_rounds,
            )
        if game_type == "micro_mystery":
            raw_case = str(opts.get("case_id") or "").strip()
            case_id = raw_case or None
            ap_max = self._parse_int(opts.get("ap_max"), "ap_max", default=10)
            return MicroMysteryGame(players, case_id=case_id, ap_max=ap_max)

        raise ValueError(f"不支持的 v0.13 多人桌游：{game_type}")

    @staticmethod
    def _v13_start_message(game: Any) -> str:
        if isinstance(game, ChessGame):
            side_txt = "白棋先行" if game.human_color == "w" else "黑棋后手"
            return f"新一局星穹国际象棋开始！你执{side_txt}，点击棋子查看星光合法落点。"
        if isinstance(game, GoGame):
            side_txt = "黑棋先行" if game.human_color == 1 else "白棋受贴目"
            return f"新一局 {game.size}×{game.size} 迷你围棋开始！你执{side_txt}（贴 {game.komi} 目）。"
        if isinstance(game, HiveGame):
            side_txt = "白方先手" if game.human_color == "white" else "黑方后手"
            return f"新一局昆虫棋开始！你执{side_txt}，前 4 手内须放下蜂后，围困敌方蜂后即胜。"
        if isinstance(game, Game2048):
            if game.mode == "solo":
                return "新一局星穹2048（无尽独奏）开始！合成更高天体冲击 2048+ 吧！"
            return f"新一局星穹2048（双屏对决 · 限 {game.max_moves} 步）开始！高阶合成将投掷冰霜陨石冻结敌盘！"

        seat_count = len(getattr(game, "seats", ()))
        ai_count = sum(1 for seat in getattr(game, "seats", ()) if seat.is_ai)
        human_count = seat_count - ai_count
        if isinstance(game, DoudizhuGame):
            return f"新一局斗地主开始（3 人局 · {human_count} 真人 / {ai_count} AI），手牌已发齐，请叫分抢地主！"
        if isinstance(game, MahjongGame):
            return f"新一局星穹麻将开始（{seat_count} 人局 · {human_count} 真人 / {ai_count} AI），牌山已筑成，祝早日听牌胡牌！"
        if isinstance(game, SplendorGame):
            return f"新一局璀璨宝石开始（{seat_count} 人局 · 目标 {game.target_points} 声望），收集宝石购卡赢取贵族青睐！"
        if isinstance(game, LoveLetterGame):
            return f"新一局星穹密信开始（{seat_count} 人局 · 目标 {game.target_tokens} 枚信物），善用 8 种宫廷身份牌脱颖而出！"
        if isinstance(game, DaVinciCodeGame):
            return f"新一局达芬奇密码开始（{seat_count} 人局），根据黑白升序规律逐步破译对手全部暗牌！"
        if isinstance(game, ExplodingKittensGame):
            return f"新一局超新星炸弹猫开始（{seat_count} 人局），灵活使用预知、跳过、甩锅与拆除卡存活到最后！"
        if isinstance(game, WavelengthGame):
            return f"新一局星盘波长开始（{seat_count} 人局 · 目标 {game.target_score} 分 / 共 {game.max_rounds} 轮），齐心把星盘指针拨向目标波长！"
        if isinstance(game, MicroMysteryGame):
            case_title = getattr(getattr(game, "_case", None), "title", "密室悬案")
            return f"新一局迷你搜证推理《{case_title}》开始（{seat_count} 人局 · {game.ap_max} 行动点），勘验证物、盘问嫌疑人并指认真凶！"
        return "新一局对局开始！"

    async def _advance_v13_duel_bot(self, room: GameRoom) -> list[dict[str, Any]]:
        """Run Bot moves for v0.13 1v1 duel games off the event loop via ``asyncio.to_thread``."""
        bot_events: list[dict[str, Any]] = []
        for _ in range(8):
            async with room.lock:
                active = room.active_game
                if (
                    room.status != "active"
                    or not isinstance(active, V13_DUEL_GAME_CLASSES)
                    or active.finished
                    or getattr(active, "turn", "") != "bot"
                ):
                    break
                ev = await asyncio.to_thread(active.step_bot, room.difficulty)
                if ev is None:
                    break
                bot_events.append(ev)
                room.touch()
                if active.finished:
                    break
        return bot_events

    async def _advance_v13_multi_ai(self, room: GameRoom) -> list[dict[str, Any]]:
        """Advance AI turns for v0.13 multiplayer games, with optional LLM clue for Wavelength."""
        ai_events: list[dict[str, Any]] = []
        wavelength_llm_attempted_round: int | None = None
        for _ in range(64):
            # Optional LLM clue hook for Wavelength AI Psychic (outside room.lock!)
            llm_prompt: dict[str, str] | None = None
            wl_round = 0
            wl_seat_id = ""
            wl_game: WavelengthGame | None = None
            async with room.lock:
                active = room.active_game
                if (
                    room.status != "active"
                    or not isinstance(active, V13_MULTI_GAME_CLASSES)
                    or active.finished
                ):
                    break
                if (
                    isinstance(active, WavelengthGame)
                    and active.phase == "clue"
                    and self.v13_llm_callback is not None
                    and wavelength_llm_attempted_round != active.round
                ):
                    psychic = next(
                        (
                            s
                            for s in getattr(active, "seats", ())
                            if s.seat_id == active.psychic_seat_id
                        ),
                        None,
                    )
                    if psychic is not None and psychic.is_ai:
                        try:
                            llm_prompt = active.build_llm_clue_prompt()
                            wl_round = active.round
                            wl_seat_id = psychic.seat_id
                            wl_game = active
                            wavelength_llm_attempted_round = active.round
                        except Exception:
                            llm_prompt = None

            if llm_prompt is not None and wl_game is not None and self.v13_llm_callback is not None:
                raw_clue = ""
                try:
                    raw_clue = await asyncio.wait_for(
                        self.v13_llm_callback(
                            room, llm_prompt["system"], llm_prompt["user"]
                        ),
                        timeout=6.0,
                    )
                except Exception:
                    raw_clue = ""
                cleaned_clue = self._clean_v13_llm_text(raw_clue, max_len=36)
                if cleaned_clue:
                    injected = False
                    async with room.lock:
                        if (
                            room.status == "active"
                            and room.active_game is wl_game
                            and not wl_game.finished
                            and wl_game.phase == "clue"
                            and wl_game.round == wl_round
                            and wl_game.psychic_seat_id == wl_seat_id
                        ):
                            try:
                                ev = wl_game.inject_clue(
                                    cleaned_clue, seat_id=wl_seat_id
                                )
                                ai_events.append(ev)
                                room.touch()
                                injected = True
                            except ValueError:
                                injected = False
                    if injected:
                        continue

            async with room.lock:
                active = room.active_game
                if (
                    room.status != "active"
                    or not isinstance(active, V13_MULTI_GAME_CLASSES)
                    or active.finished
                ):
                    break
                ev = await asyncio.to_thread(active.step_ai_turn)
                if ev is None:
                    break
                ai_events.append(ev)
                room.touch()
                if active.finished:
                    break
        return ai_events

    async def v13_action(
        self,
        room: GameRoom,
        visitor_token: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Unified action dispatcher for all 12 v0.13.0 duel & multiplayer games."""
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")
        data = dict(payload)
        action_name = str(data.get("action") or "").strip().lower()
        if room.game_type not in V13_ALL_GAMES:
            raise ValueError("当前房间不是 v0.13.0 游戏")

        if action_name == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(
                room, visitor_token, str(data.get("side") or ""), options=opts
            )
            return {"action": "start", "started": True}

        action_payload = {
            k: v for k, v in data.items() if k != "visitor_token"
        }

        # 1. Duel 1v1 games (chess, go, hive, game_2048)
        if room.game_type in V13_DUEL_GAMES:
            async with room.lock:
                visitor = self._visitor(room, visitor_token)
                if visitor.token != room.player_token:
                    raise PermissionError("当前浏览器不在玩家席")
                active = room.active_game
                if room.status != "active" or not isinstance(
                    active, V13_DUEL_GAME_CLASSES
                ):
                    raise ValueError(f"当前没有正在进行的{self._game_label(room.game_type)}")
                human_res = active.apply_human_action(action_payload)
                room.touch()
                finished = bool(active.finished)

            bot_events: list[dict[str, Any]] = []
            if not finished:
                bot_events = await self._advance_v13_duel_bot(room)
                active_after = room.active_game
                finished = bool(active_after is not None and active_after.finished)

            await self._emit(
                "v13_changed",
                room,
                {"game_type": room.game_type, "action": action_name},
            )
            if finished:
                await self._finish_game(room)
            return {
                "action": action_name,
                "result": human_res,
                "bot_events": bot_events,
            }

        # 2. Multiplayer table games (doudizhu, mahjong, splendor, love_letter,
        #    da_vinci_code, exploding_kittens, wavelength, micro_mystery)
        llm_interrogation_answer = ""
        use_mm_llm = bool(
            room.game_type == "micro_mystery"
            and action_name == "ask"
            and self.micro_mystery_ai_interrogation
            and self.v13_llm_callback is not None
            and not str(action_payload.get("answer") or "").strip()
        )
        if use_mm_llm and self.v13_llm_callback is not None:
            mm_prompt: dict[str, str] | None = None
            mm_suspect_id = str(action_payload.get("suspect_id") or "").strip()
            mm_question = str(action_payload.get("question") or "").strip()
            async with room.lock:
                visitor = self._visitor(room, visitor_token)
                active = room.active_game
                if room.status != "active" or not isinstance(
                    active, MicroMysteryGame
                ):
                    raise ValueError("当前没有正在进行的迷你搜证推理")
                self._party_seat_id_for_visitor(active, visitor.number)
                if active.finished:
                    raise ValueError("本局迷你搜证推理已经结束")
                if active.phase != "investigate":
                    raise ValueError("当前不在搜证盘问阶段")
                if active.ap_left <= 0:
                    raise ValueError("搜证行动点已耗尽，请进入指认投票阶段")
                if not mm_suspect_id:
                    raise ValueError("盘问嫌疑人必须指定 suspect_id")
                if not mm_question:
                    raise ValueError("提问内容不能为空")
                mm_prompt = active.build_llm_interrogation_prompt(
                    mm_suspect_id, mm_question
                )
            if mm_prompt is not None:
                try:
                    raw_ans = await asyncio.wait_for(
                        self.v13_llm_callback(
                            room, mm_prompt["system"], mm_prompt["user"]
                        ),
                        timeout=8.0,
                    )
                    llm_interrogation_answer = self._clean_v13_llm_text(
                        raw_ans, max_len=210
                    )
                except Exception:
                    llm_interrogation_answer = ""

        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            active = room.active_game
            if room.status != "active" or not isinstance(
                active, V13_MULTI_GAME_CLASSES
            ):
                raise ValueError(f"当前没有正在进行的{self._game_label(room.game_type)}")
            seat_id = self._party_seat_id_for_visitor(active, visitor.number)
            if (
                isinstance(active, MicroMysteryGame)
                and action_name == "ask"
                and llm_interrogation_answer
            ):
                seat_res = active.record_interrogation_answer(
                    seat_id,
                    str(action_payload.get("suspect_id") or "").strip(),
                    str(action_payload.get("question") or "").strip(),
                    llm_interrogation_answer,
                )
            else:
                seat_res = active.apply_seat_action(seat_id, action_payload)
            room.touch()
            finished = bool(active.finished)

        ai_events: list[dict[str, Any]] = []
        if not finished:
            ai_events = await self._advance_v13_multi_ai(room)
            active_after = room.active_game
            finished = bool(active_after is not None and active_after.finished)

        await self._emit(
            "v13_changed",
            room,
            {"game_type": room.game_type, "action": action_name},
        )
        if finished:
            await self._finish_game(room)
        return {
            "action": action_name,
            "result": seat_res,
            "ai_events": ai_events,
        }

    # ------------------------------------------------------------------
    # v0.15.0 Unified 14-Game Lifecycle & Action Engine
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_v15_llm_text(raw: Any, *, max_len: int = 240) -> str:
        text = str(raw or "").strip()
        if not text:
            return ""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        joined = " ".join(lines)
        cleaned = joined.strip(" \"'“”‘’`")
        cleaned = " ".join(cleaned.split())
        if len(cleaned) > max_len:
            cleaned = cleaned[: max_len - 1].rstrip() + "…"
        return cleaned

    def _create_v15_duel_game_locked(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        options: Mapping[str, Any] | None = None,
    ) -> (
        PlanetMergeGame
        | WordConnectionsGame
        | StarlightEchoGame
        | StarlightRhythmGame
        | SpireClimbGame
    ):
        opts = self._merge_party_start_options(options)

        if game_type == "planet_merge":
            raw_mode = str(opts.get("mode") or "duel").strip().lower()
            mode = "solo" if raw_mode == "solo" else "duel"
            raw_max = opts.get("max_drops")
            max_drops = (
                None
                if raw_max is None or raw_max == ""
                else self._parse_int(raw_max, "max_drops")
            )
            return PlanetMergeGame(
                mode=mode,
                max_drops=max_drops,
                difficulty=room.difficulty,
            )

        if game_type == "word_connections":
            raw_mode = str(opts.get("mode") or "duel").strip().lower()
            mode = raw_mode if raw_mode in {"duel", "solo", "coop"} else "duel"
            raw_pid = str(opts.get("puzzle_id") or "").strip()
            puzzle_id = None if not raw_pid or raw_pid.lower() == "random" else raw_pid
            return WordConnectionsGame(
                mode=mode,
                difficulty=room.difficulty,
                puzzle_id=puzzle_id,
            )

        if game_type == "starlight_echo":
            raw_mode = str(opts.get("mode") or "duel").strip().lower()
            mode = "coop" if raw_mode == "coop" else "duel"
            target_length = self._parse_int(
                opts.get("target_length"), "target_length", default=10
            )
            target_length = max(4, min(target_length, 32))
            return StarlightEchoGame(
                mode=mode,
                difficulty=room.difficulty,
                target_length=target_length,
            )

        if game_type == "starlight_rhythm":
            raw_mode = str(opts.get("mode") or "duel").strip().lower()
            mode = "solo" if raw_mode == "solo" else "duel"
            raw_track = str(opts.get("track_id") or "").strip().lower()
            track_id = None if not raw_track or raw_track == "random" else raw_track
            return StarlightRhythmGame(
                mode=mode,
                track_id=track_id,
                difficulty=room.difficulty,
            )

        if game_type == "spire_climb":
            raw_mode = str(opts.get("mode") or "solo").strip().lower()
            mode = "coop" if raw_mode == "coop" else "solo"
            return SpireClimbGame(
                mode=mode,
                difficulty=room.difficulty,
            )

        raise ValueError(f"不支持的 v0.15 单人/对决游戏：{game_type}")

    def _create_v15_multi_game_locked(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        options: Mapping[str, Any] | None = None,
    ) -> (
        StarlightAuctionGame
        | MiniMonopolyGame
        | StarlightSettlersGame
        | AutoBattlerGame
        | StarlightChaseGame
        | BlokusGame
        | CarcassonneGame
        | StarlightCourtGame
        | MiniTrpgGame
    ):
        opts = self._merge_party_start_options(options)
        fill_ai = self._parse_bool(opts.get("fill_ai"), True)
        raw_target = opts.get("target_players")
        target_players = (
            None
            if raw_target is None or raw_target == ""
            else self._parse_int(raw_target, "target_players")
        )
        players = self._build_party_roster(
            room, game_type, target_players=target_players, fill_ai=fill_ai
        )

        if game_type == "starlight_auction":
            max_rounds = self._parse_int(
                opts.get("max_rounds"), "max_rounds", default=4
            )
            return StarlightAuctionGame(players, max_rounds=max_rounds)

        if game_type == "mini_monopoly":
            max_rounds = self._parse_int(
                opts.get("max_rounds"), "max_rounds", default=15
            )
            return MiniMonopolyGame(players, max_rounds=max_rounds)

        if game_type == "starlight_settlers":
            target_vp = self._parse_int(
                opts.get("target_vp"), "target_vp", default=8
            )
            return StarlightSettlersGame(players, target_vp=target_vp)

        if game_type == "auto_battler":
            max_rounds = self._parse_int(
                opts.get("max_rounds"), "max_rounds", default=12
            )
            return AutoBattlerGame(players, max_rounds=max_rounds)

        if game_type == "starlight_chase":
            max_rounds = self._parse_int(
                opts.get("max_rounds"), "max_rounds", default=12
            )
            raw_thief = opts.get("thief_seat_index")
            if isinstance(raw_thief, str) and raw_thief.strip().lower() == "random":
                thief_seat_index = secrets.randbelow(len(players))
            elif raw_thief is None or raw_thief == "":
                thief_seat_index = 0
            else:
                thief_seat_index = self._parse_int(raw_thief, "thief_seat_index")
                if not (0 <= thief_seat_index < len(players)):
                    thief_seat_index = 0
            return StarlightChaseGame(
                players,
                thief_seat_index=thief_seat_index,
                max_rounds=max_rounds,
            )

        if game_type == "blokus":
            return BlokusGame(players)

        if game_type == "carcassonne":
            return CarcassonneGame(players)

        if game_type == "starlight_court":
            max_rounds = self._parse_int(
                opts.get("max_rounds"), "max_rounds", default=3
            )
            return StarlightCourtGame(players, max_rounds=max_rounds)

        if game_type == "mini_trpg":
            raw_scenario = str(opts.get("scenario_id") or "").strip()
            scenario_id = (
                None
                if not raw_scenario or raw_scenario.lower() == "random"
                else raw_scenario
            )
            max_rounds = self._parse_int(
                opts.get("max_rounds"), "max_rounds", default=10
            )
            skip_class_pick = self._parse_bool(opts.get("skip_class_pick"), False)
            return MiniTrpgGame(
                players,
                scenario_id=scenario_id,
                max_rounds=max_rounds,
                skip_class_pick=skip_class_pick,
            )

        raise ValueError(f"不支持的 v0.15 多人桌游：{game_type}")

    @staticmethod
    def _v15_start_message(game: Any) -> str:
        if isinstance(game, PlanetMergeGame):
            if game.mode == "solo":
                return "新一局行星大合成（单人无尽）开始！投放星体连续碰撞合成超新星吧！"
            return (
                f"新一局行星大合成（1v1 干扰对决 · 限 {game.max_drops} 次投放）开始！"
                "合成蓝星及以上天体将向对手投掷冰霜陨石！"
            )
        if isinstance(game, WordConnectionsGame):
            mode_cn = {"duel": "1v1 竞速", "coop": "双人协作", "solo": "单人挑战"}.get(
                game.mode, "挑战"
            )
            return (
                f"新一局星穹连词（{mode_cn} · 主题《{game.puzzle_theme}》）开始！"
                "从 16 个星词中找出 4 组隐藏关联！"
            )
        if isinstance(game, StarlightEchoGame):
            if game.mode == "coop":
                return (
                    f"新一局星盘回响（双星协奏 · 目标 {game.target_length} 音）开始！"
                    "聆听星穹竖琴旋律并默契接力演奏！"
                )
            return "新一局星盘回响（1v1 记忆对决）开始！复现星盘旋律并追加新音考验对手！"
        if isinstance(game, StarlightRhythmGame):
            title = str((game.track or {}).get("title") or "星穹乐章")
            mode_cn = "1v1 同谱面竞速" if game.mode == "duel" else "单人打歌"
            return (
                f"新一局星轨节拍（{mode_cn}）就绪！当前曲目《{title}》，"
                "可自由换曲或直接按下 4 轨音符开演！"
            )
        if isinstance(game, SpireClimbGame):
            mode_cn = "双星共攀（星灵搭档协同）" if game.mode == "coop" else "单人肉鸽爬塔"
            return (
                f"新一局星穹爬塔（{mode_cn}）启程！构筑星穹牌组、收集遗物，连克三层首领登顶吧！"
            )

        seat_count = len(getattr(game, "seats", ()))
        ai_count = sum(1 for seat in getattr(game, "seats", ()) if seat.is_ai)
        human_count = seat_count - ai_count
        if isinstance(game, StarlightAuctionGame):
            return (
                f"新一局星穹拍卖行开槌（{seat_count} 人局 · {human_count} 真人 / {ai_count} AI · "
                f"共 {game.max_rounds} 季），操盘五大画派低买高卖赢取星币！"
            )
        if isinstance(game, MiniMonopolyGame):
            return (
                f"新一局迷你星际大富翁开局（{seat_count} 人局 · {game.max_rounds} 轮决胜），"
                "掷骰抢占星港、建造观星塔并自由谈判交易吧！"
            )
        if isinstance(game, StarlightSettlersGame):
            return (
                f"新一局星海拓荒开始（{seat_count} 人局 · 目标 {game.target_vp} 分），"
                "掷 2d6 采集星矿、交易资源并建设航道与星城！"
            )
        if isinstance(game, AutoBattlerGame):
            return (
                f"新一局星穹迷你自走棋开战（{seat_count} 人局 · 最多 {game.max_rounds} 回合），"
                "招募星灵三合一升星、凑齐羁绊排兵布阵！"
            )
        if isinstance(game, StarlightChaseGame):
            return (
                f"新一局星海追凶打响（{seat_count} 人局 · 1 名隐身星盗 vs {seat_count - 1} 名侦探），"
                f"第 3/6/9/12 回合显形，限时 {game.max_rounds} 回合全城围捕！"
            )
        if isinstance(game, BlokusGame):
            return (
                f"新一局星界拼砖开始（{seat_count} 人 · {game.board_size}×{game.board_size} 星盘），"
                "首步占角、角对角延伸，抢占最大星界版图！"
            )
        if isinstance(game, CarcassonneGame):
            return (
                f"新一局星界卡卡颂开局（{seat_count} 人局 · 共 {game.total_tiles} 块星图瓦片），"
                "拼接星城星路与星院，巧妙派遣星灵米宝赢取高分！"
            )
        if isinstance(game, StarlightCourtGame):
            return (
                f"新一局星穹荒诞法庭开庭（{seat_count} 人局 · 共 {game.max_rounds} 案），"
                "请各位辩手针对荒诞案情提交最离谱又最有理的辩词！"
            )
        if isinstance(game, MiniTrpgGame):
            title = getattr(getattr(game, "_scenario", None), "title", "星穹微冒险")
            return (
                f"新一局 10 回合微跑团《{title}》启程（{seat_count} 人小队 · "
                f"{human_count} 真人 / {ai_count} AI），选择职业卡掷响命运 D20！"
            )
        return "新一局 v0.15 对局开始！"

    async def _advance_v15_duel_bot(self, room: GameRoom) -> list[dict[str, Any]]:
        """Run Bot turns for v0.15 duel/coop games off the event loop via ``asyncio.to_thread``."""
        bot_events: list[dict[str, Any]] = []
        for _ in range(8):
            async with room.lock:
                active = room.active_game
                if (
                    room.status != "active"
                    or not isinstance(active, V15_DUEL_GAME_CLASSES)
                    or active.finished
                    or getattr(active, "turn", "") != "bot"
                ):
                    break
                ev = await asyncio.to_thread(active.step_bot, room.difficulty)
                if ev is None:
                    break
                bot_events.append(ev)
                room.touch()
                if active.finished:
                    break
        return bot_events

    async def _advance_v15_multi_ai(self, room: GameRoom) -> list[dict[str, Any]]:
        """Advance AI turns for v0.15 multiplayer games, with optional LLM hooks outside room.lock."""
        ai_events: list[dict[str, Any]] = []
        llm_attempted: set[tuple[str, int]] = set()
        for _ in range(64):
            llm_kind = ""
            llm_round = 0
            llm_prompt: dict[str, str] | None = None
            llm_target: StarlightCourtGame | MiniTrpgGame | None = None

            async with room.lock:
                active = room.active_game
                if (
                    room.status != "active"
                    or not isinstance(active, V15_MULTI_GAME_CLASSES)
                    or active.finished
                ):
                    break
                if self.v13_llm_callback is not None:
                    if (
                        isinstance(active, StarlightCourtGame)
                        and active.phase == "verdict"
                        and getattr(active, "_verdict_source", "rule") == "rule"
                        and ("starlight_court", active.round) not in llm_attempted
                    ):
                        try:
                            llm_prompt = active.build_llm_judge_prompt()
                            llm_kind = "court"
                            llm_round = active.round
                            llm_target = active
                            llm_attempted.add(("starlight_court", active.round))
                        except Exception:
                            llm_prompt = None
                    elif (
                        isinstance(active, MiniTrpgGame)
                        and active.phase == "resolution"
                        and ("mini_trpg", active.round) not in llm_attempted
                    ):
                        last_res = getattr(active, "_last_resolution", None)
                        if (
                            isinstance(last_res, Mapping)
                            and last_res.get("narration_source") == "rule"
                        ):
                            try:
                                llm_prompt = active.build_llm_narration_prompt()
                                llm_kind = "trpg"
                                llm_round = active.round
                                llm_target = active
                                llm_attempted.add(("mini_trpg", active.round))
                            except Exception:
                                llm_prompt = None

            if (
                llm_prompt is not None
                and llm_target is not None
                and self.v13_llm_callback is not None
            ):
                raw_llm = ""
                try:
                    raw_llm = await asyncio.wait_for(
                        self.v13_llm_callback(
                            room, llm_prompt["system"], llm_prompt["user"]
                        ),
                        timeout=6.0,
                    )
                except Exception:
                    raw_llm = ""
                cleaned_llm = self._clean_v15_llm_text(
                    raw_llm, max_len=240 if llm_kind == "court" else 280
                )
                if cleaned_llm:
                    async with room.lock:
                        if (
                            room.status == "active"
                            and room.active_game is llm_target
                            and not llm_target.finished
                            and llm_target.round == llm_round
                        ):
                            if (
                                llm_kind == "court"
                                and isinstance(llm_target, StarlightCourtGame)
                                and llm_target.phase == "verdict"
                                and getattr(llm_target, "_verdict_source", None) == "rule"
                            ):
                                llm_target.apply_llm_verdict(cleaned_llm)
                                ai_events.append(
                                    {
                                        "kind": "llm_verdict",
                                        "round": llm_round,
                                        "source": "llm",
                                    }
                                )
                                room.touch()
                            elif (
                                llm_kind == "trpg"
                                and isinstance(llm_target, MiniTrpgGame)
                                and llm_target.phase == "resolution"
                            ):
                                cur_res = getattr(llm_target, "_last_resolution", None)
                                if (
                                    isinstance(cur_res, Mapping)
                                    and cur_res.get("narration_source") == "rule"
                                ):
                                    llm_target.apply_llm_narration(cleaned_llm)
                                    ai_events.append(
                                        {
                                            "kind": "llm_narration",
                                            "round": llm_round,
                                            "source": "llm",
                                        }
                                    )
                                    room.touch()

            async with room.lock:
                active = room.active_game
                if (
                    room.status != "active"
                    or not isinstance(active, V15_MULTI_GAME_CLASSES)
                    or active.finished
                ):
                    break
                ev = await asyncio.to_thread(active.step_ai)
                if ev is None:
                    break
                ai_events.append(ev)
                room.touch()
                if active.finished:
                    break
        return ai_events

    async def v15_action(
        self,
        room: GameRoom,
        visitor_token: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Unified action dispatcher for all 14 v0.15.0 duel & multiplayer games."""
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")
        data = dict(payload)
        action_name = str(data.get("action") or "").strip().lower()
        if room.game_type not in V15_ALL_GAMES:
            raise ValueError("当前房间不是 v0.15.0 游戏")

        if action_name == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(
                room, visitor_token, str(data.get("side") or ""), options=opts
            )
            return {"action": "start", "started": True}

        action_payload = {
            k: v for k, v in data.items() if k != "visitor_token"
        }

        # 1. Duel / Solo / Co-op games (5)
        if room.game_type in V15_DUEL_GAMES:
            async with room.lock:
                visitor = self._visitor(room, visitor_token)
                if visitor.token != room.player_token:
                    raise PermissionError("当前浏览器不在玩家席")
                active = room.active_game
                if room.status != "active" or not isinstance(
                    active, V15_DUEL_GAME_CLASSES
                ):
                    raise ValueError(
                        f"当前没有正在进行的{self._game_label(room.game_type)}"
                    )
                human_res = active.apply_action(action_name, action_payload)
                room.touch()
                finished = bool(active.finished)

            bot_events: list[dict[str, Any]] = []
            if not finished:
                bot_events = await self._advance_v15_duel_bot(room)
                active_after = room.active_game
                finished = bool(active_after is not None and active_after.finished)

            await self._emit(
                "v15_changed",
                room,
                {"game_type": room.game_type, "action": action_name},
            )
            if finished:
                await self._finish_game(room)
            return {
                "action": action_name,
                "result": human_res,
                "bot_events": bot_events,
            }

        # 2. Multiplayer Lobby games (9)
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            active = room.active_game
            if room.status != "active" or not isinstance(
                active, V15_MULTI_GAME_CLASSES
            ):
                raise ValueError(
                    f"当前没有正在进行的{self._game_label(room.game_type)}"
                )
            seat_id = self._party_seat_id_for_visitor(active, visitor.number)
            seat_res = active.apply_action(seat_id, action_name, action_payload)
            room.touch()
            finished = bool(active.finished)

        ai_events: list[dict[str, Any]] = []
        if not finished:
            ai_events = await self._advance_v15_multi_ai(room)
            active_after = room.active_game
            finished = bool(active_after is not None and active_after.finished)

        await self._emit(
            "v15_changed",
            room,
            {"game_type": room.game_type, "action": action_name},
        )
        if finished:
            await self._finish_game(room)
        return {
            "action": action_name,
            "result": seat_res,
            "ai_events": ai_events,
        }

    # ------------------------------------------------------------------
    # v0.20.0 Modular Engines (32 games: 20 duel/solo/coop + 12 multiplayer)
    # ------------------------------------------------------------------

    @staticmethod
    def _v20_engine_kwargs(opts: Mapping[str, Any]) -> dict[str, Any]:
        """Forward only engine-relevant start options (room-level keys stripped)."""
        kwargs: dict[str, Any] = {}
        for key, value in opts.items():
            clean_key = str(key or "").strip()
            if (
                not clean_key
                or clean_key in _V20_ROOM_OPTION_KEYS
                or not clean_key.isidentifier()
                or clean_key.startswith("_")
            ):
                continue
            if value is None or value == "":
                continue
            kwargs[clean_key] = value
        return kwargs

    @staticmethod
    def _v20_seed(opts: Mapping[str, Any]) -> int | None:
        raw = opts.get("seed")
        return int(raw) if _v20_is_strict_int(raw) else None

    @staticmethod
    def _v20_instantiate(cls: type[Any], label: str, **kwargs: Any) -> Any:
        try:
            return cls(**kwargs)
        except TypeError as exc:
            raise ValueError(f"{label}开局参数无效：{exc}") from None

    def _create_v20_duel_game_locked(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        options: Mapping[str, Any] | None = None,
    ) -> Any:
        """Instantiate one v0.20.0 duel / solo / coop engine from start options."""
        spec = V20_SPECS_BY_TYPE.get(str(game_type))
        if spec is None or spec.kind != "duel":
            raise ValueError(f"不支持的 v0.20 单人/对决游戏：{game_type}")
        opts = self._merge_party_start_options(options)
        engine_kwargs = self._v20_engine_kwargs(opts)
        raw_mode = str(engine_kwargs.pop("mode", "") or "").strip().lower()
        mode = raw_mode or "duel"
        if mode == "solo" and not spec.supports_solo:
            raise ValueError(f"{spec.title_zh}暂不支持单人模式")
        if mode == "coop" and not spec.supports_coop:
            raise ValueError(f"{spec.title_zh}暂不支持双人协作模式")
        cls = load_v20_game_class(spec.game_type)
        game = self._v20_instantiate(
            cls,
            spec.title_zh,
            difficulty=room.difficulty,
            mode=mode,
            seed=self._v20_seed(opts),
            **engine_kwargs,
        )
        room.v20_start_options = {**engine_kwargs, "mode": mode}
        room.v20_player_ids = {}
        room.v20_human_ids = []
        return game

    def _create_v20_multi_game_locked(
        self,
        room: GameRoom,
        game_type: GameType,
        *,
        options: Mapping[str, Any] | None = None,
    ) -> Any:
        """Instantiate one v0.20.0 multiplayer engine from the seated lobby roster."""
        spec = V20_SPECS_BY_TYPE.get(str(game_type))
        if spec is None or spec.kind != "multi":
            raise ValueError(f"不支持的 v0.20 多人桌游：{game_type}")
        opts = self._merge_party_start_options(options)
        fill_ai = self._parse_bool(opts.get("fill_ai"), True)
        raw_target = opts.get("target_players")
        target_players = (
            None
            if raw_target is None or raw_target == ""
            else self._parse_int(raw_target, "target_players")
        )
        roster = self._build_party_roster(
            room, game_type, target_players=target_players, fill_ai=fill_ai
        )
        players: list[dict[str, Any]] = []
        player_ids: dict[int, str] = {}
        human_ids: list[str] = []
        for index, entry in enumerate(roster):
            pid = str(entry["seat_id"])
            players.append(
                {
                    "id": pid,
                    "player_id": pid,
                    "seat_id": pid,
                    "seat": index,
                    "name": entry["name"],
                    "is_ai": bool(entry["is_ai"]),
                    "visitor_number": entry["visitor_number"],
                    "persona": entry.get("persona", ""),
                }
            )
            visitor_number = entry.get("visitor_number")
            if not entry["is_ai"] and _v20_is_strict_int(visitor_number):
                player_ids[int(visitor_number)] = pid
                human_ids.append(pid)
        engine_kwargs = self._v20_engine_kwargs(opts)
        cls = load_v20_game_class(spec.game_type)
        game = self._v20_instantiate(
            cls,
            spec.title_zh,
            players=players,
            difficulty=room.difficulty,
            seed=self._v20_seed(opts),
            **engine_kwargs,
        )
        room.v20_start_options = {
            **engine_kwargs,
            "fill_ai": fill_ai,
            "target_players": len(players),
        }
        room.v20_player_ids = player_ids
        room.v20_human_ids = human_ids
        return game

    @staticmethod
    def _v20_start_message(room: GameRoom, game: Any) -> str:
        spec = V20_SPECS_BY_TYPE.get(str(room.game_type))
        title = spec.title_zh if spec else str(room.game_type)
        tagline = spec.tagline_zh if spec else ""
        if isinstance(game, V20_MULTI_GAME_CLASSES):
            total = int(room.v20_start_options.get("target_players") or 0)
            humans = len(room.v20_human_ids)
            ais = max(0, total - humans)
            return (
                f"新一局{title}开局（{total} 人局 · {humans} 真人 / {ais} AI）！{tagline}"
            )
        mode = str(getattr(game, "mode", "") or "duel")
        mode_cn = {"solo": "单人挑战", "coop": "双人协作"}.get(mode, "1v1 对决")
        return f"新一局{title}（{mode_cn}）开始！{tagline}"

    @staticmethod
    def _v20_progress_key(game: Any) -> tuple[Any, ...]:
        events = getattr(game, "events", None)
        return (
            getattr(game, "move_count", None),
            getattr(game, "phase", None),
            getattr(game, "turn", None),
            bool(getattr(game, "finished", False)),
            len(events) if isinstance(events, list) else None,
            events[-1].get("seq") if isinstance(events, list) and events and isinstance(events[-1], Mapping) else None,
        )

    async def _advance_v20_duel_bot(self, room: GameRoom) -> list[dict[str, Any]]:
        """Run bounded Bot turns for v0.20 duel engines off the event loop."""
        bot_events: list[dict[str, Any]] = []
        for _ in range(V20_MAX_DUEL_BOT_STEPS):
            async with room.lock:
                active = room.active_game
                if (
                    room.status != "active"
                    or not isinstance(active, V20_DUEL_GAME_CLASSES)
                    or active.finished
                ):
                    break
                try:
                    bot_turn = bool(active.is_bot_turn())
                except Exception:
                    break
                if not bot_turn:
                    break
                before = self._v20_progress_key(active)
                ev = await asyncio.to_thread(active.bot_step)
                if ev is None:
                    break
                bot_events.append(dict(ev) if isinstance(ev, Mapping) else {"result": ev})
                room.touch()
                if active.finished or self._v20_progress_key(active) == before:
                    break
        return bot_events[-V20_MAX_RETURNED_EVENTS:]

    async def _advance_v20_multi_ai(self, room: GameRoom) -> list[dict[str, Any]]:
        """Run bounded AI seats for v0.20 multiplayer engines off the event loop."""
        ai_events: list[dict[str, Any]] = []
        for _ in range(V20_MAX_MULTI_AI_STEPS):
            async with room.lock:
                active = room.active_game
                if (
                    room.status != "active"
                    or not isinstance(active, V20_MULTI_GAME_CLASSES)
                    or active.finished
                ):
                    break
                try:
                    pending = [str(pid) for pid in (active.pending_ai_ids() or ())]
                except Exception:
                    break
                if not pending:
                    break
                ev = await asyncio.to_thread(active.ai_step, None)
                if ev is None:
                    for pid in pending:
                        ev = await asyncio.to_thread(active.ai_step, pid)
                        if ev is not None:
                            break
                if ev is None:
                    break
                ai_events.append(dict(ev) if isinstance(ev, Mapping) else {"result": ev})
                room.touch()
                if active.finished:
                    break
        return ai_events[-V20_MAX_RETURNED_EVENTS:]

    @staticmethod
    def _v20_player_id_for_visitor(room: GameRoom, visitor: Visitor) -> str:
        pid = room.v20_player_ids.get(visitor.number)
        if not pid:
            if (
                room.multiplayer.enabled
                and room.multiplayer.seat_for_token(visitor.token) is not None
                and any(
                    item == f"h_{visitor.number}" for item in room.v20_human_ids
                )
            ):
                raise PermissionError("你的席位已由星灵 AI 接管，本局结束后可重新入座")
            raise PermissionError("你不在本局已入座玩家名单中")
        return pid

    def _v20_takeover_visitor_locked(self, room: GameRoom, visitor: Visitor) -> bool:
        """Hand one departing visitor's v0.20 multiplayer seat to the engine AI."""
        active = room.active_game
        if (
            room.status != "active"
            or not isinstance(active, V20_MULTI_GAME_CLASSES)
            or active.finished
        ):
            return False
        pid = room.v20_player_ids.pop(visitor.number, None)
        if not pid:
            return False
        try:
            result = active.takeover_player_as_ai(pid)
        except Exception:
            result = False
        if result is False:
            return False
        room.add_message(
            "system",
            f"{self._visitor_label(visitor)}离开了对局，其席位已由星灵 AI 接管。",
        )
        return True

    async def _sweep_v20_disconnect_takeover(self, room: GameRoom, now: float) -> None:
        """Let AI take over departed human seats so v0.20 tables never stall."""
        taken = False
        async with room.lock:
            active = room.active_game
            if (
                room.admin_room
                or room.status != "active"
                or not room.multiplayer.enabled
                or not isinstance(active, V20_MULTI_GAME_CLASSES)
                or active.finished
                or not room.v20_player_ids
            ):
                return
            departed = [
                seat.visitor_token
                for seat in room.multiplayer.seats
                if self._visitor_departed(room.visitors.get(seat.visitor_token), now)
            ]
            if not departed or not self._has_other_online_visitors(
                room, set(departed), now
            ):
                return
            for token in departed:
                departed_visitor = room.visitors.get(token)
                if departed_visitor is None:
                    continue
                if self._v20_takeover_visitor_locked(room, departed_visitor):
                    taken = True
            if taken:
                room.touch()
        if not taken:
            return
        await self._advance_v20_multi_ai(room)
        active_after = room.active_game
        if active_after is not None and active_after.finished:
            await self._finish_game(room)
        else:
            await self._emit(
                "v20_changed",
                room,
                {"game_type": room.game_type, "action": "ai_takeover"},
            )

    @staticmethod
    def _v20_force_finish(game: Any, winner: str) -> None:
        """Last-resort terminal state for engines without a resign action."""
        try:
            game.finished = True
            game.winner = winner
            game.winner_ids = [winner] if winner in {"human", "bot"} else []
            game.phase = "finished"
        except Exception:
            pass

    def _v20_resign_duel_locked(self, game: Any) -> None:
        for payload in ({"action": "resign"}, {"action": "forfeit"}):
            try:
                game.apply_action("human", payload)
            except (ValueError, PermissionError, KeyError, TypeError):
                continue
            if game.finished:
                return
        if not game.finished:
            self._v20_force_finish(game, "bot")

    def _v20_resign_multi_locked(
        self, room: GameRoom, game: Any, visitor_token: str
    ) -> bool:
        """Resign one seat; return True when the table continues without it."""
        if not visitor_token:
            raise PermissionError("请指定要认输的玩家")
        visitor = self._visitor(room, visitor_token)
        pid = self._v20_player_id_for_visitor(room, visitor)
        try:
            game.apply_action(pid, {"action": "resign"})
        except ValueError:
            raise ValueError(
                "该多人游戏暂不支持直接认输，请继续对局或切换游戏"
            ) from None
        room.add_message("system", f"{self._visitor_label(visitor)}选择认输。")
        room.touch()
        return not bool(game.finished)

    @staticmethod
    def _v20_result(room: GameRoom, game: Any) -> str:
        """Map a finished v0.20 engine onto ``human_win`` / ``bot_win`` / ``draw``."""
        winner = str(getattr(game, "winner", "") or "").strip()
        winner_ids = {
            str(item) for item in (getattr(game, "winner_ids", None) or ()) if item
        }
        if isinstance(game, V20_MULTI_GAME_CLASSES):
            human_ids = set(room.v20_human_ids)
            human_won = bool(human_ids & winner_ids) or winner in human_ids
            if winner in {"team", "coop", "humans", "players"}:
                return "human_win" if (not winner_ids or human_won) else "bot_win"
            if winner == "draw":
                if human_won or not winner_ids:
                    return "draw"
                return "bot_win"
            return "human_win" if human_won else "bot_win"
        if winner in {"human", "team", "coop"} or getattr(game, "coop_won", False) is True:
            return "human_win"
        if winner == "draw" or (winner_ids == {"human", "bot"}):
            return "draw"
        if "human" in winner_ids and "bot" not in winner_ids:
            return "human_win"
        return "bot_win"

    async def v20_action(
        self,
        room: GameRoom,
        visitor_token: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Unified action dispatcher for all 32 v0.20.0 duel & multiplayer games."""
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")
        data = dict(payload)
        action_name = str(data.get("action") or "").strip().lower()
        if room.game_type not in V20_ALL_GAMES:
            raise ValueError("当前房间不是 v0.20.0 游戏")
        if not action_name:
            raise ValueError("缺少操作类型 action")

        if action_name == "start":
            opts = self._merge_party_start_options(data)
            await self.start_game(
                room, visitor_token, str(data.get("side") or ""), options=opts
            )
            return {"action": "start", "started": True}

        action_payload = {
            k: v for k, v in data.items() if k not in {"visitor_token", "options"}
        }
        action_payload["action"] = action_name

        # 1. Duel / Solo / Co-op engines (20)
        if room.game_type in V20_DUEL_GAMES:
            async with room.lock:
                visitor = self._visitor(room, visitor_token)
                if visitor.token != room.player_token:
                    raise PermissionError("当前浏览器不在玩家席")
                active = room.active_game
                if room.status != "active" or not isinstance(
                    active, V20_DUEL_GAME_CLASSES
                ):
                    raise ValueError(
                        f"当前没有正在进行的{self._game_label(room.game_type)}"
                    )
                human_res = active.apply_action("human", action_payload)
                room.touch()
                finished = bool(active.finished)

            bot_events: list[dict[str, Any]] = []
            if not finished:
                bot_events = await self._advance_v20_duel_bot(room)
                active_after = room.active_game
                finished = bool(active_after is not None and active_after.finished)

            await self._emit(
                "v20_changed",
                room,
                {"game_type": room.game_type, "action": action_name},
            )
            if finished:
                await self._finish_game(room)
            return {
                "action": action_name,
                "result": human_res,
                "bot_events": bot_events,
            }

        # 2. Multiplayer lobby engines (12)
        async with room.lock:
            visitor = self._visitor(room, visitor_token)
            active = room.active_game
            if room.status != "active" or not isinstance(
                active, V20_MULTI_GAME_CLASSES
            ):
                raise ValueError(
                    f"当前没有正在进行的{self._game_label(room.game_type)}"
                )
            player_id = self._v20_player_id_for_visitor(room, visitor)
            seat_res = active.apply_action(player_id, action_payload)
            room.touch()
            finished = bool(active.finished)

        ai_events: list[dict[str, Any]] = []
        if not finished:
            ai_events = await self._advance_v20_multi_ai(room)
            active_after = room.active_game
            finished = bool(active_after is not None and active_after.finished)

        await self._emit(
            "v20_changed",
            room,
            {"game_type": room.game_type, "action": action_name},
        )
        if finished:
            await self._finish_game(room)
        return {
            "action": action_name,
            "result": seat_res,
            "ai_events": ai_events,
        }
