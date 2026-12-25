from __future__ import annotations

import asyncio
import secrets
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from .auto_battler import AutoBattlerGame
from .avalon import AvalonGame
from .azul import AzulGame
from .battleship import BattleshipGame
from .blackjack import BlackjackGame
from .blokus import BlokusGame
from .bomb_defusal import BombDefusalGame
from .boss_raid import BossRaidGame
from .carcassonne import CarcassonneGame
from .chain_reaction import ChainReactionGame
from .chess_game import ChessGame
from .codenames_duet import CodenamesDuetGame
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
    V20_ALL_GAMES as _V20_ALL_GAME_TYPES,
)
from .games_v20.base import (
    V20DuelProtocol,
    V20MultiProtocol,
    v20_duel_game_classes,
    v20_multi_game_classes,
)
from .go_game import GoGame
from .gomoku import Difficulty, GomokuGame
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
from .old_maid import OldMaidGame
from .othello import OthelloGame
from .peggle import PeggleGame
from .pig_dice import PigDiceGame
from .planet_merge import PlanetMergeGame
from .spire_climb import SpireClimbGame
from .splendor import SplendorGame
from .starlight_auction import StarlightAuctionGame
from .starlight_chase import StarlightChaseGame
from .starlight_court import StarlightCourtGame
from .starlight_echo import StarlightEchoGame
from .starlight_rhythm import StarlightRhythmGame
from .starlight_settlers import StarlightSettlersGame
from .texas_holdem import TexasHoldemGame
from .the_mind import TheMindGame
from .tictactoe import TicTacToeGame
from .truth_or_dare import TruthOrDareGame
from .tsuro import TsuroGame
from .turtle_soup import TurtleSoupGame
from .twenty_questions import TwentyQuestionsGame, TwentyQuestionsMode
from .undercover import UndercoverGame
from .uno import UnoGame
from .wavelength import WavelengthGame
from .werewolf import WerewolfGame
from .word_connections import WordConnectionsGame
from .xiangqi import XiangqiGame

V13_DUEL_GAME_CLASSES = (
    ChessGame,
    GoGame,
    HiveGame,
    Game2048,
)
V13_MULTI_GAME_CLASSES = (
    DoudizhuGame,
    MahjongGame,
    SplendorGame,
    LoveLetterGame,
    DaVinciCodeGame,
    ExplodingKittensGame,
    WavelengthGame,
    MicroMysteryGame,
)
V13_GAME_CLASSES = (*V13_DUEL_GAME_CLASSES, *V13_MULTI_GAME_CLASSES)

V15_DUEL_GAME_CLASSES = (
    PlanetMergeGame,
    WordConnectionsGame,
    StarlightEchoGame,
    StarlightRhythmGame,
    SpireClimbGame,
)
V15_MULTI_GAME_CLASSES = (
    StarlightAuctionGame,
    MiniMonopolyGame,
    StarlightSettlersGame,
    AutoBattlerGame,
    StarlightChaseGame,
    BlokusGame,
    CarcassonneGame,
    StarlightCourtGame,
    MiniTrpgGame,
)
V15_GAME_CLASSES = (*V15_DUEL_GAME_CLASSES, *V15_MULTI_GAME_CLASSES)

# v0.20.0 engines are resolved through the lazy ``games_v20`` registry so the
# 32 modular engines never need to be hand-listed here.
V20_DUEL_GAME_CLASSES: tuple[type[Any], ...] = v20_duel_game_classes()
V20_MULTI_GAME_CLASSES: tuple[type[Any], ...] = v20_multi_game_classes()
V20_GAME_CLASSES: tuple[type[Any], ...] = (
    *V20_DUEL_GAME_CLASSES,
    *V20_MULTI_GAME_CLASSES,
)

RoomSource = Literal["group", "private"]
GameType = Literal[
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
    # v0.20.0 (32)
    "jungle_chess",
    "dark_xiangqi",
    "luzhanqi",
    "chinese_checkers",
    "quoridor",
    "mancala",
    "dots_boxes",
    "rummikub",
    "jaipur",
    "lost_cities",
    "hanamikoji",
    "yahtzee",
    "starlight_duel",
    "paodekuai",
    "hearts",
    "sevens",
    "six_nimmt",
    "coup",
    "skull",
    "diamant",
    "tetris_vs",
    "air_hockey",
    "bubble_bobble",
    "match3_duel",
    "neon_snake",
    "starlight_zuma",
    "memory_duel",
    "handle_idiom",
    "nonogram",
    "mirror_escape",
    "fake_artist",
    "starlight_dixit",
]
RoomStatus = Literal[
    "waiting", "setup", "active", "finished", "rematch_pending", "paused", "closed"
]
TurtleSoupMode = Literal["bot_host", "player_host"]


@dataclass(slots=True)
class GameScore:
    completed: int = 0
    human_wins: int = 0
    bot_wins: int = 0
    draws: int = 0


@dataclass(slots=True)
class TurtleSoupStats:
    questions: int = 0
    hints: int = 0
    answer_attempts: int = 0


@dataclass(slots=True)
class PlayerSeat:
    """A browser visitor occupying one reusable multiplayer seat."""

    visitor_token: str
    qq: str = ""
    display_name: str = ""
    identity_confirmed: bool = False
    seated_at: float = field(default_factory=time.time)


@dataclass(slots=True)
class SeatSwapRequest:
    """A short-lived request from one spectator to one occupied seat."""

    request_id: str
    requester_token: str
    target_token: str
    created_at: float
    expires_at: float


@dataclass(slots=True)
class MultiplayerState:
    """Game-agnostic seats, round order and spectator swap requests."""

    enabled: bool = False
    capacity: int = 1
    turn_timeout_seconds: int = 0
    swap_cooldown_seconds: int = 0
    swap_request_expiry_seconds: int = 20
    seats: list[PlayerSeat] = field(default_factory=list)
    current_turn_index: int = 0
    turn_deadline: float = 0.0
    swap_requests: dict[str, SeatSwapRequest] = field(default_factory=dict)
    last_swap_request_at: dict[str, float] = field(default_factory=dict)

    @property
    def current_token(self) -> str:
        if not self.seats:
            return ""
        self.current_turn_index %= len(self.seats)
        return self.seats[self.current_turn_index].visitor_token

    def seat_for_token(self, token: str) -> PlayerSeat | None:
        return next(
            (seat for seat in self.seats if seat.visitor_token == str(token or "")),
            None,
        )

    def seat_for_qq(self, qq: str) -> PlayerSeat | None:
        return next(
            (
                seat
                for seat in self.seats
                if seat.identity_confirmed and seat.qq and seat.qq == str(qq or "")
            ),
            None,
        )


@dataclass(slots=True)
class Visitor:
    """One browser identity inside a room."""

    number: int
    token: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    joined_at: float = field(default_factory=time.time)
    last_seen_at: float = field(default_factory=time.time)
    left_at: float | None = None
    connected: bool = True
    qq: str = ""
    display_name: str = ""
    identity_confirmed: bool = False
    binding_token: str = ""
    binding_expires_at: float = 0.0
    trusted_browser_enrollment_pending: bool = False
    last_chat_at: float = 0.0
    last_chat_text: str = ""
    recent_chat_timestamps: list[float] = field(default_factory=list, repr=False)
    is_bot_guest: bool = False
    bot_kind: Literal["", "external", "local_guest"] = ""
    bot_provider_id: str = ""
    bot_persona: str = ""
    bot_model_label: str = ""

    BINDING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

    def ensure_binding_token(self, *, now: float | None = None, ttl: int = 300) -> None:
        """Create a short-lived challenge only while this visitor is unbound."""
        if self.identity_confirmed:
            self.binding_token = ""
            self.binding_expires_at = 0.0
            return
        current = time.time() if now is None else float(now)
        if self.binding_token and self.binding_expires_at > current:
            return
        self.binding_token = "".join(
            secrets.choice(self.BINDING_ALPHABET) for _index in range(8)
        )
        self.binding_expires_at = current + max(1, int(ttl))

    def is_online(self, *, now: float | None = None) -> bool:
        """Return whether this visitor has recently polled while connected."""
        current = time.time() if now is None else float(now)
        if self.is_bot_guest and self.bot_kind == "local_guest":
            return bool(self.connected and self.left_at is None)
        if self.is_bot_guest and self.bot_kind == "external":
            return bool(
                self.connected
                and self.left_at is None
                and current - self.last_seen_at < 60
            )
        return bool(self.connected and current - self.last_seen_at < 15)

    def is_departed(
        self,
        *,
        now: float | None = None,
        leave_grace: float = 8.0,
        heartbeat_timeout: float = 30.0,
    ) -> bool:
        """Return whether this visitor explicitly left or silently timed out."""
        current = time.time() if now is None else float(now)
        if self.is_bot_guest and self.bot_kind == "local_guest":
            return self.left_at is not None
        if self.is_bot_guest and self.bot_kind == "external":
            return (self.left_at is not None) or (current - self.last_seen_at >= 90)
        if self.left_at is not None and current - self.left_at >= leave_grace:
            return True
        return current - self.last_seen_at >= heartbeat_timeout

    def public_snapshot(
        self,
        *,
        is_player: bool,
        is_current_player: bool = False,
        now: float | None = None,
    ) -> dict[str, object]:
        """Return fields safe to show to all room members."""
        current = time.time() if now is None else float(now)
        return {
            "number": self.number,
            "online": self.is_online(now=current),
            "departed": self.is_departed(now=current),
            "is_player": is_player,
            "is_current_player": is_current_player,
            "display_name": self.display_name if self.identity_confirmed else "",
            "identity_confirmed": self.identity_confirmed,
            "is_bot_guest": self.is_bot_guest,
            "bot_kind": self.bot_kind,
            "bot_model_label": self.bot_model_label,
        }


@dataclass(slots=True)
class GameRoom:
    """In-memory room state. Active rooms intentionally do not survive reloads."""

    room_id: str
    access_token: str
    source: RoomSource
    session_id: str
    platform: str
    group_id: str
    creator_qq: str
    creator_name: str
    admin_room: bool
    game_type: GameType
    difficulty: Difficulty
    turtle_soup_mode: TurtleSoupMode = "bot_host"
    twenty_questions_mode: TwentyQuestionsMode = "bot_host"
    created_at: float = field(default_factory=time.time)
    last_activity_at: float = field(default_factory=time.time)
    player_empty_since: float | None = field(default_factory=time.time)
    status: RoomStatus = "waiting"
    visitors: dict[str, Visitor] = field(default_factory=dict)
    next_visitor_number: int = 1
    player_token: str = ""
    player_qq: str = ""
    player_identity_confirmed: bool = False
    player_seat_locked: bool = False
    confirmed_participant_qqs: set[str] = field(default_factory=set)
    participant_names: dict[str, str] = field(default_factory=dict)
    round_participant_qqs: set[str] = field(default_factory=set)
    multiplayer: MultiplayerState = field(default_factory=MultiplayerState)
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
        | BlackjackGame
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
        | V20DuelProtocol
        | V20MultiProtocol
        | None
    ) = None
    v13_game: Any = None
    v15_game: Any = None
    v20_game: Any = None
    # v0.20.0 multiplayer seat mapping: visitor number -> engine player id.
    v20_player_ids: dict[int, str] = field(default_factory=dict)
    # Engine player ids that belonged to human seats when the round started.
    v20_human_ids: list[str] = field(default_factory=list)
    # Normalized start options of the current v0.20.0 round (reused by rematch).
    v20_start_options: dict[str, Any] = field(default_factory=dict)
    scores: dict[GameType, GameScore] = field(
        default_factory=lambda: {
            "gomoku": GameScore(),
            "xiangqi": GameScore(),
            "tictactoe": GameScore(),
            "othello": GameScore(),
            "connect4": GameScore(),
            "liars_dice": GameScore(),
            "battleship": GameScore(),
            "mastermind": GameScore(),
            "twenty_questions": GameScore(),
            "fate_roulette": GameScore(),
            "ludo": GameScore(),
            "liars_bar": GameScore(),
            "old_maid": GameScore(),
            "custom_board": GameScore(),
            "truth_or_dare": GameScore(),
            "hanabi": GameScore(),
            "bomb_defusal": GameScore(),
            "boss_raid": GameScore(),
            "coop_minesweeper": GameScore(),
            "codenames_duet": GameScore(),
            "the_mind": GameScore(),
            "laser_chess": GameScore(),
            "azul": GameScore(),
            "chain_reaction": GameScore(),
            "tsuro": GameScore(),
            "peggle": GameScore(),
            "turtle_soup": GameScore(),
            "pig_dice": GameScore(),
            "draw_guess": GameScore(),
            "blackjack": GameScore(),
            "werewolf": GameScore(),
            "avalon": GameScore(),
            "undercover": GameScore(),
            "uno": GameScore(),
            "draw_relay": GameScore(),
            "texas_holdem": GameScore(),
            "chess": GameScore(),
            "go": GameScore(),
            "hive": GameScore(),
            "game_2048": GameScore(),
            "doudizhu": GameScore(),
            "mahjong": GameScore(),
            "splendor": GameScore(),
            "love_letter": GameScore(),
            "da_vinci_code": GameScore(),
            "exploding_kittens": GameScore(),
            "wavelength": GameScore(),
            "micro_mystery": GameScore(),
            "planet_merge": GameScore(),
            "word_connections": GameScore(),
            "starlight_echo": GameScore(),
            "starlight_rhythm": GameScore(),
            "spire_climb": GameScore(),
            "starlight_auction": GameScore(),
            "mini_monopoly": GameScore(),
            "starlight_settlers": GameScore(),
            "auto_battler": GameScore(),
            "starlight_chase": GameScore(),
            "blokus": GameScore(),
            "carcassonne": GameScore(),
            "starlight_court": GameScore(),
            "mini_trpg": GameScore(),
            **{game_type: GameScore() for game_type in _V20_ALL_GAME_TYPES},
        }
    )
    party_defaults: dict[str, Any] = field(default_factory=dict)
    pending_rematch_side: str = ""
    turtle_soup_stats: TurtleSoupStats = field(default_factory=TurtleSoupStats)
    turtle_soup_recent_signatures: list[str] = field(default_factory=list)
    twenty_questions_recent_answers: list[str] = field(default_factory=list)
    recent_unlocked_badges: dict[str, list[dict[str, object]]] = field(
        default_factory=dict
    )
    messages: list[dict[str, object]] = field(default_factory=list)
    next_message_id: int = 1
    round_start_message_id: int = 1
    recent_recaps: list[dict[str, Any]] = field(default_factory=list, repr=False)
    chat_transcripts: dict[str, list[dict[str, str]]] = field(default_factory=dict)
    bot_name: str = "Bot"
    close_reason: str = ""
    last_commentary_at: float = 0.0
    bot_chat_chain_count: int = 0
    consecutive_bot_chats: int = 0
    state_seq: int = 0
    last_human_chat_seq: int = 0
    guest_bots_enabled: bool = True
    chat_bot_mode: Literal["auto", "all", "mention"] = "auto"
    bot_replying: bool = False
    _pending_bot_chats: list[dict[str, Any]] = field(default_factory=list, repr=False)
    _bot_reply_task: asyncio.Task[Any] | None = field(default=None, repr=False)
    _bot_reply_deadline: float = field(default=0.0, repr=False)
    _bot_reply_first_queued_at: float = field(default=0.0, repr=False)
    _state_waiters: list[asyncio.Event] = field(default_factory=list, repr=False)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)
    chat_lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)

    @property
    def player(self) -> Visitor | None:
        return self.visitors.get(self.player_token)

    @property
    def active_game(self) -> Any:
        """Return the active game instance across legacy, v0.13, v0.15 and v0.20 engines."""
        if self.game is not None:
            return self.game
        if self.v13_game is not None:
            return self.v13_game
        if self.v15_game is not None:
            return self.v15_game
        return self.v20_game

    def set_game(self, instance: Any) -> None:
        """Assign an active game and synchronize ``v13/v15/v20_game`` mirrors cleanly."""
        self.game = instance
        self.v13_game = instance if isinstance(instance, V13_GAME_CLASSES) else None
        self.v15_game = instance if isinstance(instance, V15_GAME_CLASSES) else None
        self.v20_game = instance if isinstance(instance, V20_GAME_CLASSES) else None
        if self.v20_game is None:
            self.v20_player_ids = {}
            self.v20_human_ids = []

    def clear_game(self) -> None:
        """Clear legacy, v0.13, v0.15 and v0.20 active game references."""
        self.game = None
        self.v13_game = None
        self.v15_game = None
        self.v20_game = None
        self.v20_player_ids = {}
        self.v20_human_ids = []

    def v20_viewer_id(
        self, visitor: Visitor | None, player_tokens: list[str] | None = None
    ) -> str:
        """Resolve the engine ``viewer_id`` for one browser in a v0.20.0 room.

        Duel engines see ``"human"`` for the seated player and ``"spectator"``
        for everyone else; multiplayer engines see the visitor's own player id
        (``"h_<number>"``) or ``""`` for spectators / AI-taken-over seats.
        """
        active = self.active_game
        if isinstance(active, V20_MULTI_GAME_CLASSES):
            if visitor is None:
                return ""
            return str(self.v20_player_ids.get(visitor.number, "") or "")
        if visitor is None:
            return "spectator"
        if player_tokens is None:
            player_tokens = (
                [seat.visitor_token for seat in self.multiplayer.seats]
                if self.multiplayer.enabled
                else ([self.player_token] if self.player_token else [])
            )
        return "human" if visitor.token in player_tokens else "spectator"

    @staticmethod
    def _v20_is_viewer_turn(
        game: Any, viewer_id: str, snap: Mapping[str, Any]
    ) -> bool:
        if bool(getattr(game, "finished", False)):
            return False
        for key in ("is_your_turn", "is_my_turn", "your_turn", "can_act"):
            value = snap.get(key)
            if isinstance(value, bool):
                return value
        if isinstance(game, V20_MULTI_GAME_CLASSES):
            if not viewer_id:
                return False
            pending_fn = getattr(game, "pending_player_ids", None)
            try:
                if callable(pending_fn):
                    return viewer_id in set(pending_fn() or ())
                return game.current_turn_player_id() == viewer_id
            except Exception:
                return False
        if viewer_id != "human":
            return False
        turn = getattr(game, "turn", None)
        if turn in ("human", "bot"):
            return turn == "human"
        try:
            return not bool(game.is_bot_turn())
        except Exception:
            return False

    def _v20_game_snapshot(
        self, game: Any, visitor: Visitor | None, player_tokens: list[str]
    ) -> dict[str, Any]:
        """Serialize a v0.20.0 engine strictly from the requesting viewer's seat."""
        is_multi = isinstance(game, V20_MULTI_GAME_CLASSES)
        viewer_id = self.v20_viewer_id(visitor, player_tokens)
        raw = game.to_dict(viewer_id=viewer_id)
        snap: dict[str, Any] = dict(raw) if isinstance(raw, Mapping) else {}
        snap.setdefault("game_type", self.game_type)
        snap.setdefault("game_kind", "multi" if is_multi else "duel")
        snap["v20"] = True
        snap["viewer_id"] = viewer_id
        snap["is_your_turn"] = self._v20_is_viewer_turn(game, viewer_id, snap)
        if is_multi and "current_turn_player_id" not in snap:
            try:
                snap["current_turn_player_id"] = game.current_turn_player_id()
            except Exception:
                snap["current_turn_player_id"] = None
        return snap

    @property
    def current_score(self) -> GameScore:
        return self.scores[self.game_type]

    @property
    def completed_games(self) -> int:
        return self.current_score.completed

    @completed_games.setter
    def completed_games(self, value: int) -> None:
        self.current_score.completed = int(value)

    @property
    def human_wins(self) -> int:
        return self.current_score.human_wins

    @human_wins.setter
    def human_wins(self, value: int) -> None:
        self.current_score.human_wins = int(value)

    @property
    def bot_wins(self) -> int:
        return self.current_score.bot_wins

    @bot_wins.setter
    def bot_wins(self, value: int) -> None:
        self.current_score.bot_wins = int(value)

    @property
    def draws(self) -> int:
        return self.current_score.draws

    @draws.setter
    def draws(self, value: int) -> None:
        self.current_score.draws = int(value)

    def add_message(
        self,
        role: str,
        content: str,
        *,
        visitor: Visitor | None = None,
        message_type: str = "chat",
        speaker_name: str = "",
        bot_kind: str = "",
        bot_model_label: str = "",
        count_bot_chat: bool = False,
        reply_to: dict[str, object] | None = None,
    ) -> dict[str, object] | None:
        """Append one bounded room message without exposing private identity fields."""
        cleaned = str(content or "").strip()
        if not cleaned:
            return None
        resolved_msg_type = (
            "event"
            if role == "system" and message_type == "chat"
            else str(message_type or "chat")[:30]
        )
        is_human_actor = role == "user" and (
            visitor is None or not visitor.is_bot_guest
        )
        if is_human_actor:
            self.bot_chat_chain_count = 0
            self.consecutive_bot_chats = 0
        elif role == "guest_bot" or count_bot_chat:
            self.consecutive_bot_chats += 1
        sender_name = ""
        sender_number: int | None = None
        sender_bound = False
        resolved_speaker = str(speaker_name or "").strip()[:40]
        resolved_bot_kind = str(bot_kind or "").strip()
        resolved_model_label = str(bot_model_label or "").strip()[:64]
        if visitor is not None:
            sender_number = visitor.number
            sender_bound = visitor.identity_confirmed
            sender_name = (
                visitor.display_name.strip()
                if visitor.identity_confirmed and visitor.display_name.strip()
                else "匿名观众"
            )
            if role == "guest_bot" or visitor.is_bot_guest:
                if not resolved_bot_kind:
                    resolved_bot_kind = str(visitor.bot_kind or "").strip()
                if not resolved_model_label:
                    resolved_model_label = str(visitor.bot_model_label or "").strip()[:64]
                if not resolved_speaker:
                    resolved_speaker = sender_name if sender_name != "匿名观众" else f"{visitor.number}号"
                sender_name = resolved_speaker
        elif role == "bot":
            sender_name = str(self.bot_name or "").strip()[:32] or "Bot"
        elif role == "guest_bot":
            resolved_speaker = resolved_speaker or "客座 Bot"
            sender_name = resolved_speaker
        entry_id = self.next_message_id
        entry: dict[str, object] = {
            "id": entry_id,
            "role": role,
            "content": cleaned[:800],
            "at": time.time(),
            "game_type": self.game_type,
            "message_type": resolved_msg_type,
            "sender_name": sender_name,
            "sender_number": sender_number,
            "sender_bound": sender_bound,
        }
        if (
            role == "guest_bot"
            or resolved_bot_kind
            or resolved_model_label
            or resolved_speaker
        ):
            entry["speaker_name"] = resolved_speaker or sender_name
            entry["bot_kind"] = resolved_bot_kind
            entry["bot_model_label"] = resolved_model_label
        if isinstance(reply_to, dict) and int(reply_to.get("id") or 0) > 0:
            raw_num = reply_to.get("sender_number")
            entry["reply_to"] = {
                "id": int(reply_to.get("id") or 0),
                "sender_name": str(reply_to.get("sender_name") or "玩家")[:32],
                "sender_number": int(raw_num) if raw_num is not None else None,
                "preview": str(reply_to.get("preview") or "").strip()[:72],
                "interleaved": bool(reply_to.get("interleaved")),
                "batch_count": max(1, int(reply_to.get("batch_count") or 1)),
                "show": bool(reply_to.get("show")),
            }
        self.messages.append(entry)
        self.next_message_id += 1
        del self.messages[:-80]
        if is_human_actor and resolved_msg_type == "chat":
            self.last_human_chat_seq = entry_id
            self.notify_waiters()
        return entry

    def record_chat_memory(self, visitor: Visitor, role: str, content: str) -> None:
        """Retain private per-QQ chat excerpts only for confirmed human identities."""
        if visitor.is_bot_guest or not visitor.identity_confirmed or not visitor.qq:
            return
        qq = visitor.qq
        self.confirmed_participant_qqs.add(qq)
        self.participant_names[qq] = visitor.display_name
        transcript = self.chat_transcripts.setdefault(qq, [])
        transcript.append(
            {
                "role": str(role or "user")[:12],
                "content": str(content or "").strip()[:500],
            }
        )
        del transcript[:-24]

    def notify_waiters(self) -> None:
        """Wake all active long-poll waiters for this room."""
        if not self._state_waiters:
            return
        for event in list(self._state_waiters):
            try:
                event.set()
            except Exception:
                continue

    def register_waiter(self) -> asyncio.Event:
        """Register an asyncio.Event woken on meaningful room transitions."""
        event = asyncio.Event()
        self._state_waiters.append(event)
        return event

    def unregister_waiter(self, event: asyncio.Event) -> None:
        try:
            self._state_waiters.remove(event)
        except ValueError:
            pass

    def touch(
        self, *, reset_chat_chain: bool = True, bump_state: bool = True
    ) -> None:
        """Mark a meaningful room operation and optionally wake long-pollers."""
        self.last_activity_at = time.time()
        if reset_chat_chain:
            self.bot_chat_chain_count = 0
        if bump_state:
            self.state_seq += 1
            self.notify_waiters()

    def _active_guest_bot_count(self) -> int:
        return sum(
            1
            for item in self.visitors.values()
            if item.is_bot_guest and item.left_at is None
        )

    def active_human_count(self, *, now: float | None = None) -> int:
        """Count active human visitors currently present in the room."""
        current = time.time() if now is None else float(now)
        return sum(
            1
            for item in self.visitors.values()
            if not item.is_bot_guest
            and item.left_at is None
            and not item.is_departed(now=current)
        )

    def effective_chat_bot_mode(
        self, *, now: float | None = None
    ) -> Literal["all", "mention"]:
        """Resolve whether Bot replies to every message or only when addressed."""
        if self.chat_bot_mode == "all":
            return "all"
        if self.chat_bot_mode == "mention":
            return "mention"
        return "mention" if self.active_human_count(now=now) >= 2 else "all"

    def public_snapshot(self, visitor_token: str = "") -> dict[str, object]:
        """Return room state without QQ identities or management secrets."""
        visitor = self.visitors.get(visitor_token)
        player = self.player
        multiplayer = self.multiplayer
        player_tokens = (
            [seat.visitor_token for seat in multiplayer.seats]
            if multiplayer.enabled
            else ([self.player_token] if self.player_token else [])
        )
        current_token = (
            multiplayer.current_token if multiplayer.enabled else self.player_token
        )
        now = time.time()
        incoming_requests: list[dict[str, object]] = []
        outgoing_request: dict[str, object] | None = None
        player_names = [
            self.visitors[token].display_name
            for token in player_tokens
            if token in self.visitors and self.visitors[token].display_name
        ]
        player_labels = [
            (
                f"{self.visitors[token].display_name}（{self.visitors[token].number}号）"
                if token in self.visitors and self.visitors[token].display_name
                else f"{self.visitors[token].number}号"
            )
            for token in player_tokens
            if token in self.visitors
        ]
        current_player = self.visitors.get(current_token)
        if visitor:
            for swap in multiplayer.swap_requests.values():
                if swap.expires_at <= now:
                    continue
                requester = self.visitors.get(swap.requester_token)
                target = self.visitors.get(swap.target_token)
                if swap.target_token == visitor.token and requester:
                    incoming_requests.append(
                        {
                            "request_id": swap.request_id,
                            "requester_number": requester.number,
                            "requester_name": (
                                requester.display_name
                                if requester.identity_confirmed
                                else ""
                            ),
                            "expires_at": swap.expires_at,
                        }
                    )
                if swap.requester_token == visitor.token and target:
                    outgoing_request = {
                        "request_id": swap.request_id,
                        "target_number": target.number,
                        "expires_at": swap.expires_at,
                    }
        active_game = self.active_game
        locked_midgame_party = bool(
            self.status == "active"
            and isinstance(
                active_game,
                (
                    BlackjackGame,
                    WerewolfGame,
                    AvalonGame,
                    UndercoverGame,
                    UnoGame,
                    DrawRelayGame,
                    TexasHoldemGame,
                    *V13_MULTI_GAME_CLASSES,
                    *V15_MULTI_GAME_CLASSES,
                    *V20_MULTI_GAME_CLASSES,
                ),
            )
            and not active_game.finished
        )
        player_offline = bool(player is not None and player.is_departed(now=now))
        any_seated_offline = any(
            token in self.visitors and self.visitors[token].is_departed(now=now)
            for token in player_tokens
        )
        viewer_is_seated = bool(visitor and visitor.token in player_tokens)
        if self.admin_room or visitor is None or viewer_is_seated:
            can_takeover_seat = False
        elif multiplayer.enabled:
            capacity = multiplayer.capacity
            can_takeover_seat = (not locked_midgame_party) and (
                capacity == 0 or len(player_tokens) < capacity or any_seated_offline
            )
        else:
            can_takeover_seat = (not self.player_token) or player_offline
        can_leave_seat = bool(
            not self.admin_room and viewer_is_seated and not locked_midgame_party
        )
        can_request_swap = bool(
            visitor is not None
            and not viewer_is_seated
            and bool(player_tokens)
            and not locked_midgame_party
        )
        return {
            "room_id": self.room_id,
            "game_type": self.game_type,
            "source": self.source,
            "admin_room": self.admin_room,
            "status": self.status,
            "created_at": self.created_at,
            "visitor_number": visitor.number if visitor else None,
            "visitor_display_name": (
                visitor.display_name if visitor and visitor.identity_confirmed else ""
            ),
            "is_player": viewer_is_seated,
            "is_host": bool(
                visitor and self.player_token and visitor.token == self.player_token
            ),
            "is_current_player": bool(visitor and visitor.token == current_token),
            "party_defaults": dict(self.party_defaults),
            "player_number": player.number if player else None,
            "player_offline": player_offline,
            "can_takeover_seat": can_takeover_seat,
            "can_leave_seat": can_leave_seat,
            "can_request_swap": can_request_swap,
            "player_numbers": [
                self.visitors[token].number
                for token in player_tokens
                if token in self.visitors
            ],
            "player_names": player_names,
            "player_labels": player_labels,
            "current_player_name": (
                current_player.display_name
                if current_player and current_player.identity_confirmed
                else ""
            ),
            "player_capacity": multiplayer.capacity if multiplayer.enabled else 1,
            "multiplayer_enabled": multiplayer.enabled,
            "current_player_number": (
                self.visitors[current_token].number
                if current_token in self.visitors
                else None
            ),
            "turn_deadline": multiplayer.turn_deadline if multiplayer.enabled else 0,
            "turn_timeout_seconds": (
                multiplayer.turn_timeout_seconds if multiplayer.enabled else 0
            ),
            "incoming_swap_requests": incoming_requests,
            "outgoing_swap_request": outgoing_request,
            "swap_cooldown_until": (
                multiplayer.last_swap_request_at.get(visitor.token, 0)
                + multiplayer.swap_cooldown_seconds
                if visitor and multiplayer.swap_cooldown_seconds
                else 0
            ),
            "server_time": now,
            "player_confirmed": (
                visitor.identity_confirmed
                if visitor is not None
                else self.player_identity_confirmed
            ),
            "identity_token": (
                visitor.binding_token
                if visitor and not visitor.identity_confirmed and not self.admin_room
                else ""
            ),
            "identity_token_expires_at": (
                visitor.binding_expires_at
                if visitor and not visitor.identity_confirmed and not self.admin_room
                else 0
            ),
            "turtle_soup_mode": self.turtle_soup_mode,
            "twenty_questions_mode": self.twenty_questions_mode,
            "difficulty": self.difficulty,
            "bot_name": str(self.bot_name or "").strip()[:32] or "Bot",
            "visitors": [
                item.public_snapshot(
                    is_player=item.token in player_tokens,
                    is_current_player=item.token == current_token,
                    now=now,
                )
                for item in sorted(
                    self.visitors.values(), key=lambda value: value.number
                )
            ],
            "game": (
                self._v20_game_snapshot(active_game, visitor, player_tokens)
                if isinstance(active_game, V20_GAME_CLASSES)
                else active_game.public_snapshot(
                    "human"
                    if bool(visitor and visitor.token in player_tokens)
                    else "spectator"
                )
                if isinstance(active_game, V15_DUEL_GAME_CLASSES)
                else active_game.public_snapshot(visitor.number if visitor else None)
                if isinstance(active_game, V15_MULTI_GAME_CLASSES)
                else active_game.snapshot(
                    viewer_number=visitor.number if visitor else None,
                    viewer_is_player=bool(
                        visitor and visitor.token in player_tokens
                    ),
                )
                if isinstance(
                    active_game,
                    (
                        WerewolfGame,
                        AvalonGame,
                        UndercoverGame,
                        UnoGame,
                        DrawRelayGame,
                        TexasHoldemGame,
                        *V13_GAME_CLASSES,
                    ),
                )
                else active_game.snapshot(
                    reveal_answer=bool(
                        visitor and visitor.token in player_tokens
                    )
                    or self.status in {"finished", "rematch_pending"}
                )
                if isinstance(active_game, DrawGuessGame)
                else active_game.snapshot(
                    viewer_is_player=bool(
                        visitor and visitor.token in player_tokens
                    )
                )
                if isinstance(
                    active_game,
                    (
                        LiarsDiceGame,
                        BattleshipGame,
                        MastermindGame,
                        FateRouletteGame,
                        LiarsBarGame,
                        OldMaidGame,
                        HanabiGame,
                        BombDefusalGame,
                        BossRaidGame,
                        CoopMinesweeperGame,
                        CodenamesDuetGame,
                        TheMindGame,
                        TsuroGame,
                    ),
                )
                else active_game.snapshot()
                if active_game
                else None
            ),
            "newly_unlocked_badges": (
                [
                    dict(badge)
                    for badge in self.recent_unlocked_badges.get(visitor.qq, ())
                ]
                if visitor and visitor.identity_confirmed and visitor.qq
                else []
            ),
            "score": {
                "human": self.human_wins,
                "bot": self.bot_wins,
                "draws": self.draws,
                "games": self.completed_games,
            },
            "turtle_soup_stats": {
                "questions": self.turtle_soup_stats.questions,
                "hints": self.turtle_soup_stats.hints,
                "answer_attempts": self.turtle_soup_stats.answer_attempts,
            },
            "messages": self.messages[-60:],
            "bot_replying": bool(self.bot_replying),
            "chat_bot_mode": self.chat_bot_mode,
            "chat_effective_mode": self.effective_chat_bot_mode(now=now),
            "online_human_count": self.active_human_count(now=now),
            "close_reason": self.close_reason,
            "guest_bots_enabled": bool(self.guest_bots_enabled),
            "guest_bot_count": self._active_guest_bot_count(),
        }

    def admin_snapshot(self) -> dict[str, object]:
        """Return operational data for the authenticated plugin page."""
        player = self.player
        multiplayer = self.multiplayer
        player_tokens = (
            [seat.visitor_token for seat in multiplayer.seats]
            if multiplayer.enabled
            else ([self.player_token] if self.player_token else [])
        )
        current_token = (
            multiplayer.current_token if multiplayer.enabled else self.player_token
        )
        return {
            "room_id": self.room_id,
            "source": self.source,
            "session_id": self.session_id,
            "group_id": self.group_id,
            "creator_qq": self.creator_qq,
            "creator_name": self.creator_name,
            "admin_room": self.admin_room,
            "game_type": self.game_type,
            "turtle_soup_mode": self.turtle_soup_mode,
            "twenty_questions_mode": self.twenty_questions_mode,
            "status": self.status,
            "created_at": self.created_at,
            "last_activity_at": self.last_activity_at,
            "difficulty": self.difficulty,
            "scores": {
                game_type: {
                    "human": score.human_wins,
                    "bot": score.bot_wins,
                    "draws": score.draws,
                    "games": score.completed,
                }
                for game_type, score in self.scores.items()
            },
            "turtle_soup_progress": self._turtle_soup_progress(),
            "pig_dice_progress": self._pig_dice_progress(),
            "draw_guess_progress": self._draw_guess_progress(),
            "blackjack_progress": self._blackjack_progress(),
            "liars_dice_progress": self._liars_dice_progress(),
            "battleship_progress": self._battleship_progress(),
            "connect4_progress": self._connect4_progress(),
            "mastermind_progress": self._mastermind_progress(),
            "twenty_questions_progress": self._twenty_questions_progress(),
            "fate_roulette_progress": self._fate_roulette_progress(),
            "ludo_progress": self._ludo_progress(),
            "liars_bar_progress": self._liars_bar_progress(),
            "old_maid_progress": self._old_maid_progress(),
            "custom_board_progress": self._custom_board_progress(),
            "truth_or_dare_progress": self._truth_or_dare_progress(),
            "hanabi_progress": self._hanabi_progress(),
            "bomb_defusal_progress": self._bomb_defusal_progress(),
            "boss_raid_progress": self._boss_raid_progress(),
            "coop_minesweeper_progress": self._coop_minesweeper_progress(),
            "codenames_duet_progress": self._codenames_duet_progress(),
            "the_mind_progress": self._the_mind_progress(),
            "laser_chess_progress": self._laser_chess_progress(),
            "azul_progress": self._azul_progress(),
            "chain_reaction_progress": self._chain_reaction_progress(),
            "tsuro_progress": self._tsuro_progress(),
            "peggle_progress": self._peggle_progress(),
            "werewolf_progress": self._werewolf_progress(),
            "avalon_progress": self._avalon_progress(),
            "undercover_progress": self._undercover_progress(),
            "uno_progress": self._uno_progress(),
            "draw_relay_progress": self._draw_relay_progress(),
            "texas_holdem_progress": self._texas_holdem_progress(),
            "v13_progress": self._v13_progress(),
            "v15_progress": self._v15_progress(),
            "v20_progress": self._v20_progress(),
            "player_number": player.number if player else None,
            "player_numbers": [
                self.visitors[token].number
                for token in player_tokens
                if token in self.visitors
            ],
            "player_names": [
                self.visitors[token].display_name
                for token in player_tokens
                if token in self.visitors and self.visitors[token].display_name
            ],
            "player_labels": [
                (
                    f"{self.visitors[token].display_name}（{self.visitors[token].number}号）"
                    if token in self.visitors and self.visitors[token].display_name
                    else f"{self.visitors[token].number}号"
                )
                for token in player_tokens
                if token in self.visitors
            ],
            "player_capacity": multiplayer.capacity if multiplayer.enabled else 1,
            "current_player_number": (
                self.visitors[current_token].number
                if current_token in self.visitors
                else None
            ),
            "player_qq": self.player_qq,
            "player_confirmed": self.player_identity_confirmed,
            "guest_bots_enabled": bool(self.guest_bots_enabled),
            "guest_bot_count": self._active_guest_bot_count(),
            "visitors": [
                {
                    **item.public_snapshot(
                        is_player=item.token in player_tokens,
                        is_current_player=item.token == current_token,
                    ),
                    "player_qq": (
                        multiplayer.seat_for_token(item.token).qq
                        if multiplayer.enabled
                        and multiplayer.seat_for_token(item.token) is not None
                        else self.player_qq
                        if item.token == self.player_token
                        else ""
                    ),
                    "display_name": (
                        multiplayer.seat_for_token(item.token).display_name
                        if multiplayer.enabled
                        and multiplayer.seat_for_token(item.token) is not None
                        else self.player.display_name
                        if item.token == self.player_token and self.player
                        else item.display_name
                    ),
                }
                for item in sorted(
                    self.visitors.values(), key=lambda value: value.number
                )
            ],
        }

    def _turtle_soup_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, TurtleSoupGame):
            return None
        return {
            "phase": self.game.phase,
            "processing": self.game.processing,
            "question_count": self.game.question_count,
            "hints_used": self.game.hints_used,
            "answer_attempts": self.game.answer_attempts,
            "solved": self.game.solved,
            "gave_up": self.game.gave_up,
            "content_level": self.game.content_level,
            "mode": self.game.mode,
            "turn_count": self.game.turn_count,
        }

    def _pig_dice_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, PigDiceGame):
            return None
        return {
            "turn": self.game.turn,
            "human_score": self.game.human_score,
            "bot_score": self.game.bot_score,
            "turn_total": self.game.turn_total,
            "target_score": self.game.target_score,
            "risk_style": self.game.bot_risk_style,
        }

    def _draw_guess_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, DrawGuessGame):
            return None
        return {
            "guess_count": len(self.game.guesses),
            "max_guesses": self.game.max_guesses,
            "processing": self.game.processing,
            "solved": self.game.solved,
            "timed_out": self.game.timed_out,
            "remaining_seconds": self.game.remaining_seconds,
        }

    def _blackjack_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, BlackjackGame):
            return None
        return {
            "phase": self.game.phase,
            "finished": self.game.finished,
            "dealer_blackjack": self.game.dealer_blackjack,
            "hand_count": len(self.game.hands),
        }

    def _liars_dice_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, LiarsDiceGame):
            return None
        return {
            "phase": self.game.phase,
            "round_number": self.game.round_number,
            "wild_active": self.game.wild_active,
            "human_dice_count": self.game.human_dice_count,
            "bot_dice_count": self.game.bot_dice_count,
            "total_dice": self.game.total_dice,
        }

    def _battleship_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, BattleshipGame):
            return None
        return {
            "phase": self.game.phase,
            "human_ships_remaining": self.game.human_ships_remaining,
            "enemy_ships_remaining": self.game.enemy_ships_remaining,
            "shots_fired_human": len(self.game.human_shots),
            "shots_fired_bot": len(self.game.bot_shots),
        }

    def _connect4_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, Connect4Game):
            return None
        return {
            "move_count": len(self.game.history),
            "turn": self.game.turn,
            "finished": self.game.finished,
        }

    def _mastermind_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, MastermindGame):
            return None
        used = len(self.game.human_guesses)
        return {
            "mode": self.game.mode,
            "phase": self.game.phase,
            "human_attempts": used,
            "attempts_used": used,
            "max_attempts": self.game.max_attempts,
            "attempts_remaining": self.game.attempts_remaining,
        }

    def _twenty_questions_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, TwentyQuestionsGame):
            return None
        return {
            "mode": self.game.mode,
            "phase": self.game.phase,
            "processing": self.game.processing,
            "question_count": self.game.question_count,
            "max_questions": self.game.max_questions,
            "hints_used": self.game.hints_used,
            "heat": self.game.heat,
            "solved": self.game.solved,
            "gave_up": self.game.gave_up,
        }

    def _fate_roulette_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, FateRouletteGame):
            return None
        return {
            "round_number": self.game.round_number,
            "phase": self.game.phase,
            "turn": self.game.turn,
            "human_hp": self.game.human_hp,
            "bot_hp": self.game.bot_hp,
            "max_hp": self.game.max_hp,
            "shells_remaining": self.game.shells_remaining,
            "live_remaining": self.game.live_remaining,
            "blank_remaining": self.game.blank_remaining,
        }

    def _ludo_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, LudoGame):
            return None
        return {
            "turn": self.game.turn,
            "planes_per_side": self.game.planes_per_side,
            "human_finished": self.game.human_finished_count,
            "bot_finished": self.game.bot_finished_count,
            "last_roll": self.game.current_roll,
        }

    def _liars_bar_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, LiarsBarGame):
            return None
        return {
            "round_number": self.game.round_number,
            "phase": self.game.phase,
            "target_rank": self.game.target_rank,
            "human_card_count": len(self.game.human_hand),
            "bot_card_count": len(self.game.bot_hand),
            "human_triggers": self.game.human_triggers,
            "bot_triggers": self.game.bot_triggers,
            "pile_count": self.game.pile_count,
        }

    def _old_maid_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, OldMaidGame):
            return None
        return {
            "turn": self.game.turn,
            "human_card_count": len(self.game.human_hand),
            "bot_card_count": len(self.game.bot_hand),
            "pairs_discarded": self.game.pairs_discarded,
            "finished": self.game.finished,
        }

    def _custom_board_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, CustomBoardGame):
            return None
        return {
            "template_name": self.game.template_name,
            "board_size": self.game.board_size,
            "turn": self.game.turn,
            "human_pos": self.game.human_pos,
            "bot_pos": self.game.bot_pos,
            "finished": self.game.finished,
        }

    def _truth_or_dare_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, TruthOrDareGame):
            return None
        return {
            "tier": self.game.tier,
            "phase": self.game.phase,
            "round_number": self.game.round_number,
            "current_target": self.game.current_target,
            "current_kind": self.game.current_kind,
            "completed_human": self.game.completed_human,
            "completed_bot": self.game.completed_bot,
            "skipped": self.game.skipped,
        }

    def _hanabi_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, HanabiGame):
            return None
        return {
            "score": self.game.score,
            "max_score": 25,
            "clues": self.game.clues,
            "fuses": self.game.fuses,
            "deck_remaining": self.game.deck_remaining,
            "finished": self.game.finished,
            "coop_won": self.game.coop_won,
        }

    def _bomb_defusal_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, BombDefusalGame):
            return None
        return {
            "disarmed_count": self.game.disarmed_count,
            "total_modules": self.game.total_modules,
            "strikes": self.game.strikes,
            "max_strikes": 3,
            "remaining_seconds": self.game.remaining_seconds,
            "finished": self.game.finished,
            "coop_won": self.game.coop_won,
        }

    def _boss_raid_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, BossRaidGame):
            return None
        return {
            "stage": self.game.stage,
            "total_stages": 3,
            "boss_name": self.game.boss_name,
            "boss_hp": self.game.boss_hp,
            "boss_max_hp": self.game.boss_max_hp,
            "human_hp": self.game.human_hp,
            "bot_hp": self.game.bot_hp,
            "bond_gauge": self.game.bond_gauge,
            "finished": self.game.finished,
            "coop_won": self.game.coop_won,
        }

    def _coop_minesweeper_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, CoopMinesweeperGame):
            return None
        return {
            "rows": self.game.rows,
            "cols": self.game.cols,
            "total_mines": self.game.total_mines,
            "safe_revealed": self.game.safe_revealed,
            "safe_total": self.game.safe_total,
            "shields": self.game.shields,
            "max_shields": 3,
            "finished": self.game.finished,
            "coop_won": self.game.coop_won,
        }

    def _codenames_duet_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, CodenamesDuetGame):
            return None
        return {
            "turn_role": self.game.turn_role,
            "turns_left": self.game.turns_left,
            "max_turns": self.game.max_turns,
            "agents_found": self.game.agents_found,
            "agents_total": self.game.agents_total,
            "finished": self.game.finished,
            "coop_won": self.game.coop_won,
        }

    def _the_mind_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, TheMindGame):
            return None
        return {
            "level": self.game.level,
            "max_level": self.game.max_level,
            "lives": self.game.lives,
            "stars": self.game.stars,
            "sync_rate": self.game.sync_rate,
            "pile_top": self.game.pile_top,
            "finished": self.game.finished,
            "coop_won": self.game.coop_won,
        }

    def _laser_chess_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, LaserChessGame):
            return None
        counts = self.game._piece_counts()
        return {
            "turn": self.game.turn,
            "move_count": self.game.move_count,
            "human_pieces": counts["human"],
            "bot_pieces": counts["bot"],
            "max_kill_bounces": self.game.max_kill_bounces,
            "finished": self.game.finished,
        }

    def _azul_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, AzulGame):
            return None
        return {
            "round_number": self.game.round_number,
            "turn": self.game.turn,
            "human_score": self.game.human.score,
            "bot_score": self.game.bot.score,
            "human_completed_rows": self.game.human_completed_rows,
            "bot_completed_rows": self.game.bot_completed_rows,
            "bag_count": len(self.game.bag),
            "finished": self.game.finished,
        }

    def _chain_reaction_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, ChainReactionGame):
            return None
        return {
            "turn": self.game.turn,
            "move_count": self.game.move_count,
            "human_orbs": self.game.human_orbs,
            "bot_orbs": self.game.bot_orbs,
            "human_cells": self.game.human_cells,
            "bot_cells": self.game.bot_cells,
            "human_max_cascade": self.game.human_max_cascade,
            "finished": self.game.finished,
        }

    def _tsuro_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, TsuroGame):
            return None
        return {
            "turn": self.game.turn,
            "move_count": self.game.move_count,
            "deck_remaining": self.game.deck_remaining,
            "human_distance": self.game.human_distance,
            "bot_distance": self.game.bot_distance,
            "human_hand_count": len(self.game._human_hand),
            "bot_hand_count": self.game.bot_hand_count,
            "finished": self.game.finished,
        }

    def _peggle_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, PeggleGame):
            return None
        return {
            "turn": self.game.turn,
            "board_id": self.game.board_id,
            "board_name": self.game.board_name,
            "human_score": self.game.human_score,
            "bot_score": self.game.bot_score,
            "human_shots": self.game.human_shots,
            "bot_shots": self.game.bot_shots,
            "cores_remaining": self.game.cores_remaining,
            "total_cores": self.game.total_cores,
            "finished": self.game.finished,
        }

    def _werewolf_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, WerewolfGame):
            return None
        return {
            "preset": self.game.preset,
            "phase": self.game.phase,
            "round": self.game.round,
            "ai_speech_mode": self.game.ai_speech_mode,
            "seat_count": len(self.game.seats),
            "alive_count": sum(1 for seat in self.game.seats if seat.alive),
            "finished": self.game.finished,
            "winner": self.game.winner,
            "winner_label": self.game.winner_label,
        }

    def _avalon_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, AvalonGame):
            return None
        return {
            "phase": self.game.phase,
            "round": self.game.round,
            "good_wins": self.game.good_wins,
            "evil_wins": self.game.evil_wins,
            "reject_track": self.game.reject_track,
            "seat_count": len(self.game.seats),
            "finished": self.game.finished,
            "winner": self.game.winner,
            "winner_label": self.game.winner_label,
        }

    def _undercover_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, UndercoverGame):
            return None
        return {
            "phase": self.game.phase,
            "round": self.game.round,
            "category": self.game.resolved_category,
            "ai_speech_mode": self.game.ai_speech_mode,
            "include_blank": self.game.include_blank,
            "seat_count": len(self.game.seats),
            "alive_count": sum(1 for seat in self.game.seats if seat.alive),
            "finished": self.game.finished,
            "winner": self.game.winner,
            "winner_label": self.game.winner_label,
        }

    def _uno_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, UnoGame):
            return None
        return {
            "phase": self.game.phase,
            "round": self.game.round,
            "active_color": self.game.active_color,
            "direction": self.game.direction,
            "pending_draw": self.game.pending_draw,
            "stack_draw": self.game.stack_draw,
            "draw_pile_count": len(self.game.draw_pile),
            "seat_count": len(self.game.seats),
            "finished": self.game.finished,
            "winner_label": self.game.winner_label,
        }

    def _draw_relay_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, DrawRelayGame):
            return None
        return {
            "phase": self.game.phase,
            "step_index": self.game.step_index,
            "total_steps": self.game.total_steps,
            "step_kind": self.game.step_kind,
            "seat_count": len(self.game.seats),
            "finished": self.game.finished,
            "winner_label": self.game.winner_label,
        }

    def _texas_holdem_progress(self) -> dict[str, object] | None:
        if not isinstance(self.game, TexasHoldemGame):
            return None
        return {
            "phase": self.game.phase,
            "street": self.game.street,
            "hand_number": self.game.hand_number,
            "max_hands": self.game.max_hands,
            "pot": self.game.pot,
            "current_bet": self.game.current_bet,
            "seat_count": len(self.game.seats),
            "finished": self.game.finished,
            "winner_label": self.game.winner_label,
        }

    def _v13_progress(self) -> dict[str, object] | None:
        active = self.active_game
        if not isinstance(active, V13_GAME_CLASSES):
            return None
        info: dict[str, object] = {
            "game_type": str(getattr(active, "game_type", self.game_type)),
            "finished": bool(getattr(active, "finished", False)),
            "winner": str(getattr(active, "winner", "")),
            "seq": int(getattr(active, "seq", 0)),
        }
        if isinstance(active, V13_DUEL_GAME_CLASSES):
            info["turn"] = str(getattr(active, "turn", ""))
            info["move_count"] = int(getattr(active, "move_count", 0))
            info["draw"] = bool(getattr(active, "draw", False))
            if isinstance(active, GoGame):
                info["board_size"] = int(active.size)
            elif isinstance(active, Game2048):
                info["mode"] = str(active.mode)
                info["human_score"] = int(active.human_score)
                info["bot_score"] = int(active.bot_score)
        else:
            info["phase"] = str(getattr(active, "phase", ""))
            info["round"] = int(getattr(active, "round", 1))
            info["seat_count"] = len(getattr(active, "seats", ()))
            info["winner_label"] = str(getattr(active, "winner_label", ""))
        return info

    def _v20_progress(self) -> dict[str, object] | None:
        active = self.active_game
        if not isinstance(active, V20_GAME_CLASSES):
            return None
        is_multi = isinstance(active, V20_MULTI_GAME_CLASSES)
        info: dict[str, object] = {
            "game_type": str(getattr(active, "GAME_TYPE", self.game_type)),
            "game_kind": "multi" if is_multi else "duel",
            "mode": str(getattr(active, "mode", "") or ""),
            "phase": str(getattr(active, "phase", "") or ""),
            "finished": bool(getattr(active, "finished", False)),
            "winner": str(getattr(active, "winner", "") or ""),
            "winner_ids": [str(item) for item in (getattr(active, "winner_ids", None) or ())],
            "move_count": int(getattr(active, "move_count", 0) or 0),
            "status_text": str(getattr(active, "status_text", "") or "")[:160],
        }
        if is_multi:
            try:
                info["current_turn_player_id"] = active.current_turn_player_id()
            except Exception:
                info["current_turn_player_id"] = None
            info["seat_count"] = int(
                self.v20_start_options.get("target_players")
                or len(self.v20_human_ids)
            )
            info["human_player_ids"] = list(self.v20_human_ids)
            info["ai_controlled_humans"] = [
                pid
                for pid in self.v20_human_ids
                if pid not in set(self.v20_player_ids.values())
            ]
        else:
            info["turn"] = str(getattr(active, "turn", "") or "")
        return info

    def _v15_progress(self) -> dict[str, object] | None:
        active = self.active_game
        if not isinstance(active, V15_GAME_CLASSES):
            return None
        info: dict[str, object] = {
            "game_type": str(getattr(active, "game_type", self.game_type)),
            "finished": bool(getattr(active, "finished", False)),
            "winner": str(getattr(active, "winner", "") or ""),
            "seq": int(getattr(active, "seq", 0)),
        }
        if isinstance(active, V15_DUEL_GAME_CLASSES):
            info["mode"] = str(getattr(active, "mode", ""))
            info["turn"] = str(getattr(active, "turn", ""))
            info["move_count"] = int(getattr(active, "move_count", 0))
            if isinstance(active, PlanetMergeGame):
                info["human_score"] = int(active.human_score)
                info["bot_score"] = int(active.bot_score)
                info["drops_used"] = int(active.drops_used)
            elif isinstance(active, WordConnectionsGame):
                info["solved_count"] = len(active.solved_groups)
                info["mistakes_left"] = int(active.mistakes_left)
            elif isinstance(active, StarlightEchoGame):
                info["sequence_length"] = len(active.sequence)
                info["round"] = int(active.round)
            elif isinstance(active, StarlightRhythmGame):
                info["phase"] = str(active.phase)
                info["track_id"] = str(active.track_id)
            elif isinstance(active, SpireClimbGame):
                info["phase"] = str(active.phase)
                info["act"] = int(active.act)
                info["floor"] = int(active.floor)
                info["hp"] = int(active.hp)
        else:
            info["phase"] = str(getattr(active, "phase", ""))
            info["round"] = int(getattr(active, "round", 1))
            info["seat_count"] = len(getattr(active, "seats", ()))
            info["winner_label"] = str(getattr(active, "winner_label", ""))
        return info
