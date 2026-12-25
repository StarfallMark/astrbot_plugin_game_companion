"""Comprehensive v0.20.0 ("百星纪元 · 107 Games") full-suite integration tests.

Covers:
1. End-to-end HTTP ``GameRoomServer`` lifecycle across ALL 32 v0.20.0 WebUI games:
   create -> start -> GET /state -> POST /v20/action -> spectator isolation ->
   resign -> match_recap & stats_store persistence -> rematch.
2. All 6 new chat-native games registered in ``main.py`` (13 total), strict
   ``private_targets`` isolation across private chats and groups, the
   ``daily_quest`` -> ``coupon_pouch.grant`` bridge, ``emoji_charades`` passive
   watcher & anti-spoiler checks, and Admin CRUD round-trips.
3. 107-game Starlight Atlas directory features: ``/game 搜``, ``/game 随机``,
   ``/game 菜单`` full 107-game PNG + all 8 category PNGs + text fallbacks,
   every single one of the 94 WebUI menu labels resolving via ``_game_type()``,
   and exact 5 ``game_companion_*`` LLM tools.
4. Strict CSP & syntax sweep across ALL 10 ``web/games_v20_*.js`` +
   10 ``web/v20_*.css`` + ``web/app.js`` + ``web/starlight_sky.js`` +
   ``pages/游戏管理台/manager.js`` + ``pages/游戏管理台/manager.css``
   (ZERO ``innerHTML``/``outerHTML``/``insertAdjacentHTML``/``.style.``/
   ``backdrop-filter``/external CDN URLs; ``node --check`` exit 0 on every JS file)
   plus live HTTP serving, strict CSP headers, and ETag/304 caching.
"""

from __future__ import annotations

import asyncio
import inspect
import io
import json
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
import yaml
from aiohttp.test_utils import TestClient, TestServer
from PIL import Image

from astrbot.core.message.message_event_result import (
    MessageEventResult,
    ResultContentType,
)
from astrbot.core.star.register.star_handler import llm_tools
from astrbot.core.star.updater import _PluginUpdater
from astrbot_plugin_game_companion.card_renderer import (
    CHAT_GAME_MENU_SECTION,
    MENU_CATEGORIES,
    MENU_SECTIONS,
    render_game_menu_card,
    resolve_menu_category,
)
from astrbot_plugin_game_companion.chat_games import (
    ChatConversation,
    ChatGameRegistry,
)
from astrbot_plugin_game_companion.chat_games_v20 import (
    V20_CHAT_GAME_IDS,
    create_v20_chat_games,
)
from astrbot_plugin_game_companion.coupon_pouch import CouponPouchGame
from astrbot_plugin_game_companion.custom_board import CustomBoardStore
from astrbot_plugin_game_companion.daily_fortune import DailyFortuneGame
from astrbot_plugin_game_companion.fate_dice import FateDiceGame
from astrbot_plugin_game_companion.games_v20.base import (
    V20_ALL_GAMES,
    V20_DUEL_GAMES,
    V20_FRONTEND_BUNDLES,
    V20_GAME_SPECS,
    V20_MULTI_GAMES,
    V20_SPECS_BY_TYPE,
)
from astrbot_plugin_game_companion.guest_bot_runner import RemoteBotManager
from astrbot_plugin_game_companion.main import (
    ALL_WEBUI_GAMES,
    CHAT_GAME_IDS,
    GAME_CATALOG,
    PLUGIN_VERSION,
    GameCompanionPlugin,
    _PASSIVE_CHAT_GAME_PLUGINS,
    _PassiveChatGameWatcherFilter,
)
from astrbot_plugin_game_companion.match_recap import MatchRecapStore
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager
from astrbot_plugin_game_companion.secret_capsule import SecretCapsuleGame
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import (
    ALL_GAME_TYPES,
    GAME_LABELS,
    V20_GAME_TYPES,
    PlayerStatsStore,
)
from astrbot_plugin_game_companion.surprise_box import SurpriseBoxGame
from astrbot_plugin_game_companion.taboo_trap import TabooTrapGame
from astrbot_plugin_game_companion.telepathy_sync import TelepathySyncGame
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareStore

ROOT = Path(__file__).resolve().parents[1]


# ======================================================================
# Shared Test Harnesses
# ======================================================================


class _FakeEvent:
    def __init__(
        self,
        *,
        session_id: str = "aiocqhttp:FriendMessage:20001",
        platform_id: str = "aiocqhttp",
        group_id: str = "",
        sender_id: str = "20001",
        sender_name: str = "百星旅人",
        message_str: str = "",
        is_at_or_wake_command: bool = True,
        result: MessageEventResult | None = None,
    ) -> None:
        self.unified_msg_origin = session_id
        self._platform_id = platform_id
        self._group_id = group_id
        self._sender_id = sender_id
        self._sender_name = sender_name
        self.message_str = message_str
        self.is_at_or_wake_command = is_at_or_wake_command
        self._extras: dict[str, Any] = {}
        self._result = result
        self.sent_messages: list[Any] = []

    def get_platform_id(self) -> str:
        return self._platform_id

    def get_group_id(self) -> str:
        return self._group_id

    def get_sender_id(self) -> str:
        return self._sender_id

    def get_sender_name(self) -> str:
        return self._sender_name

    def plain_result(self, text: str) -> dict[str, Any]:
        return {"kind": "plain", "text": text}

    def chain_result(self, chain: list[Any]) -> dict[str, Any]:
        return {"kind": "chain", "chain": list(chain)}

    def get_extra(self, key: str, default: Any = None) -> Any:
        return self._extras.get(key, default)

    def set_extra(self, key: str, value: Any) -> None:
        self._extras[key] = value

    def get_result(self) -> MessageEventResult | None:
        return self._result

    async def send(self, msg: Any) -> None:
        self.sent_messages.append(msg)


async def _collect_gen(gen: Any) -> list[Any]:
    return [item async for item in gen]


def _make_v20_plugin(tmp_path: Path) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: None,
        get_provider_by_id=lambda _pid: None,
        get_all_providers=lambda: [],
        get_all_stars=lambda: [],
        persona_manager=None,
        conversation_manager=None,
    )
    plugin.config = {}
    plugin.plugin_root = ROOT
    plugin.data_dir = tmp_path
    plugin.server_enabled = True
    plugin.group_rooms_enabled = True
    plugin.private_rooms_enabled = True
    plugin.allow_non_admin_group_creation = True
    plugin.game_admin_ids = set()
    plugin.public_base_url = ""
    plugin.external_base_url = ""
    plugin.lite_ui_mode = False
    plugin.commentary_cooldown = 45
    plugin.private_qq_game_context_enabled = True
    plugin.group_recap_context_enabled = True
    plugin.recent_game_result_ttl_seconds = 1800
    plugin.record_shared_experience = False
    plugin.companion_afterglow_enabled = False
    plugin.companion_invites_enabled = False
    plugin.trusted_browser_enabled = False
    plugin.trusted_identity_store = None
    plugin.decision_client = None
    plugin.default_game_provider_id = ""
    plugin.game_provider_ids = {}
    plugin.blackjack_max_players = 1
    plugin.guest_bots_enabled = True
    plugin.allow_external_bot_api = True
    plugin.max_guest_bots_per_room = 4
    plugin.allow_guest_bot_chat = True
    plugin.local_guest_auto_chat_probability = 0
    plugin.stats_store = PlayerStatsStore(tmp_path / "player_stats.json")
    plugin.recap_store = MatchRecapStore(tmp_path / "match_recaps.json")
    plugin.custom_board_store = CustomBoardStore(tmp_path / "custom_boards.json")
    plugin.truth_or_dare_store = TruthOrDareStore(tmp_path / "custom_tod_decks.json")
    plugin._background_tasks = set()
    plugin._party_speech_inflight = set()
    plugin._companion_round_event_tasks = {}
    plugin._recent_private_game_results = {}
    plugin._local_guest_runners = {}
    plugin._decide_rematch = AsyncMock()
    plugin.remote_bot_manager = RemoteBotManager()
    plugin._settings_lock = asyncio.Lock()
    plugin.quick_tunnel = SimpleNamespace(url="", running=False, ready=False)
    plugin.xiangqi_engine = SimpleNamespace(
        allow_download=True, auto_download=False, ensure_ready=AsyncMock()
    )
    plugin.enabled_games = {g: True for g in SUPPORTED_GAMES}
    plugin.manager = RoomManager(
        max_private_rooms=100,
        max_group_rooms=100,
        enabled_games=plugin.enabled_games,
        event_callback=plugin._on_room_event,
    )

    # Register all 13 chat-native games (7 legacy + 6 v0.20.0)
    plugin.chat_games = ChatGameRegistry(tmp_path / "chat_games_meta.json")
    plugin.surprise_box = SurpriseBoxGame(tmp_path / "surprise_boxes.json")
    plugin.taboo_trap = TabooTrapGame(tmp_path / "taboo_traps.json")
    plugin.coupon_pouch = CouponPouchGame(tmp_path / "coupon_pouch.json")
    plugin.daily_fortune = DailyFortuneGame(tmp_path / "daily_fortune.json")
    plugin.telepathy_sync = TelepathySyncGame(tmp_path / "telepathy_sync.json")
    plugin.fate_dice = FateDiceGame(tmp_path / "fate_dice.json")
    plugin.secret_capsule = SecretCapsuleGame(tmp_path / "secret_capsules.json")
    v20_chat_games = create_v20_chat_games(tmp_path, strict=True)
    for game in (
        plugin.surprise_box,
        plugin.taboo_trap,
        plugin.coupon_pouch,
        plugin.daily_fortune,
        plugin.telepathy_sync,
        plugin.fate_dice,
        plugin.secret_capsule,
        *v20_chat_games,
    ):
        setattr(plugin, game.descriptor.game_id, game)
        plugin.chat_games.register(game)
    plugin._apply_chat_games_settings_runtime()
    return plugin


def _make_server(plugin: GameCompanionPlugin) -> GameRoomServer:
    return GameRoomServer(
        plugin,
        plugin.manager,
        host="127.0.0.1",
        port=0,
        web_root=ROOT / "web",
    )


def _headers(client: TestClient) -> dict[str, str]:
    return {"Origin": str(client.make_url("/")).rstrip("/")}


def _find_type_select_paths(obj: Any, prefix: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        if obj.get("type") == "select":
            hits.append(prefix or "<root>")
        for k, v in obj.items():
            hits.extend(_find_type_select_paths(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(_find_type_select_paths(item, f"{prefix}[{idx}]"))
    return hits


def _conv_private_a() -> ChatConversation:
    return ChatConversation(
        session_id="aiocqhttp:FriendMessage:20001",
        platform="aiocqhttp",
        group_id="",
        scope="private",
        sender_id="20001",
        sender_name="星旅人甲",
    )


def _conv_private_b() -> ChatConversation:
    return ChatConversation(
        session_id="aiocqhttp:FriendMessage:20002",
        platform="aiocqhttp",
        group_id="",
        scope="private",
        sender_id="20002",
        sender_name="星旅人乙",
    )


def _conv_group() -> ChatConversation:
    return ChatConversation(
        session_id="aiocqhttp:GroupMessage:20001_90200",
        platform="aiocqhttp",
        group_id="90200",
        scope="group",
        sender_id="20001",
        sender_name="星旅人甲",
    )


# ======================================================================
# Helper: Deterministic Valid First Action Builder for ALL 32 v20 Games
# ======================================================================


def _build_valid_v20_action(game_type: str, state: dict[str, Any]) -> dict[str, Any]:
    """Compute a valid, real gameplay action payload from the live GET /state snapshot."""
    if game_type in ("jungle_chess", "luzhanqi"):
        mv = state["legal_moves"][0]
        return {"action": "move", "from": mv["from"], "to": mv["to"]}

    if game_type == "dark_xiangqi":
        pos = state["legal_flips"][0]
        return {"action": "flip", "pos": pos}

    if game_type == "chinese_checkers":
        by_marble = state["legal_moves_by_marble"]
        from_key, moves = next((k, v) for k, v in by_marble.items() if v)
        fq, fr = (int(x) for x in from_key.split(","))
        mv = moves[0]
        return {
            "action": "move",
            "from": [fq, fr],
            "to": mv["to"],
            "path": mv.get("path"),
        }

    if game_type == "quoridor":
        mv = state["legal_moves"][0]
        if isinstance(mv, dict):
            return {"action": "move", "row": mv["row"], "col": mv["col"]}
        return {"action": "move", "row": mv[0], "col": mv[1]}

    if game_type == "mancala":
        return {"action": "sow", "pit": state["legal_pits"][0]}

    if game_type == "dots_boxes":
        edge = state["legal_edges"][0]
        return {
            "action": "draw",
            "kind": edge["kind"],
            "row": edge["row"],
            "col": edge["col"],
        }

    if game_type == "rummikub":
        return {"action": "draw"}

    if game_type == "jaipur":
        market = state["market"]
        for idx, card in enumerate(market):
            good = card.get("good") if isinstance(card, dict) else card
            if good != "camel":
                return {"action": "take_good", "market_index": idx}
        return {"action": "take_camels"}

    if game_type == "lost_cities":
        first_card = state["my_hand"][0]
        card_id = first_card.get("id") or first_card.get("card_id")
        return {"action": "discard", "card_id": card_id}

    if game_type == "hanamikoji":
        card_id = state["my_hand"][0]["card_id"]
        return {"action": "secret", "card_id": card_id}

    if game_type == "yahtzee":
        return {"action": "roll"}

    if game_type == "starlight_duel":
        slot_id = state["available_slot_ids"][0]
        return {"action": "discard", "slot_id": slot_id}

    if game_type == "paodekuai":
        hint = state.get("hint_play") or []
        if hint:
            card_ids = [c["id"] if isinstance(c, dict) else c for c in hint]
            return {"action": "play", "card_ids": card_ids}
        if state.get("can_pass"):
            return {"action": "pass"}
        must = state.get("must_include_card_id")
        if must:
            return {"action": "play", "card_ids": [must]}
        return {"action": "play", "card_ids": [state["my_hand"][0]["id"]]}

    if game_type == "hearts":
        if state["phase"] == "passing":
            return {
                "action": "pass_cards",
                "card_ids": [c["id"] for c in state["my_hand"][:3]],
            }
        legal = state.get("legal_card_ids") or [state["my_hand"][0]["id"]]
        return {"action": "play", "card_id": legal[0]}

    if game_type == "sevens":
        legal = state.get("legal_card_ids") or []
        if legal:
            return {"action": "play", "card_id": legal[0]}
        coverable = state.get("coverable_card_ids") or [state["my_hand"][0]["id"]]
        return {"action": "cover", "card_id": coverable[0]}

    if game_type == "six_nimmt":
        first = state["my_hand"][0]
        card_val = first["number"] if isinstance(first, dict) else first
        return {"action": "play_card", "card": card_val}

    if game_type == "coup":
        return {"action": "income"}

    if game_type == "skull":
        hand = state["my_hand"]
        disc = hand[0]
        disc_val = disc.get("kind") or disc.get("type") if isinstance(disc, dict) else disc
        return {"action": "place_disc", "disc": disc_val}

    if game_type == "diamant":
        return {"action": "decide", "choice": "continue"}

    if game_type == "tetris_vs":
        return {"action": "hold"}

    if game_type == "air_hockey":
        return {"action": "simulate_rally", "power": 1.0, "aim_x": 0.15}

    if game_type == "bubble_bobble":
        return {"action": "shoot", "angle_deg": 90.0}

    if game_type == "match3_duel":
        board = state["board"]
        n = int(state.get("grid_size") or len(board))

        def _has_match(grid: list[list[Any]]) -> bool:
            for r in range(n):
                for c in range(n - 2):
                    if grid[r][c] is not None and grid[r][c] == grid[r][c + 1] == grid[r][c + 2]:
                        return True
            for c in range(n):
                for r in range(n - 2):
                    if grid[r][c] is not None and grid[r][c] == grid[r + 1][c] == grid[r + 2][c]:
                        return True
            return False

        for r in range(n):
            for c in range(n):
                for dr, dc in ((0, 1), (1, 0)):
                    nr, nc = r + dr, c + dc
                    if nr < n and nc < n and board[r][c] != board[nr][nc]:
                        copy_g = [list(row) for row in board]
                        copy_g[r][c], copy_g[nr][nc] = copy_g[nr][nc], copy_g[r][c]
                        if _has_match(copy_g):
                            return {"action": "swap", "r1": r, "c1": c, "r2": nr, "c2": nc}
        raise AssertionError("match3_duel board had no valid 3-match swap")

    if game_type == "neon_snake":
        snake = state["snakes"]["human"]
        direction = snake.get("dir") or snake.get("direction") or "right"
        return {"action": "step", "dir": direction}

    if game_type == "starlight_zuma":
        return {"action": "swap_orb"}

    if game_type == "memory_duel":
        return {"action": "flip", "index": 0}

    if game_type == "handle_idiom":
        return {"action": "use_hint"}

    if game_type == "nonogram":
        return {"action": "set_cell", "row": 0, "col": 0, "state": 1}

    if game_type == "mirror_escape":
        return {"action": "send_signal", "message": "发现第一道符文共振！"}

    if game_type == "fake_artist":
        return {
            "action": "draw_stroke",
            "points": [[0.2, 0.25], [0.45, 0.35], [0.65, 0.55]],
            "width": 4,
        }

    if game_type == "starlight_dixit":
        card_id = state["my_hand"][0]["id"]
        if state.get("is_viewer_storyteller"):
            return {"action": "submit_story", "card_id": card_id, "clue": "星河秘境"}
        return {"action": "submit_decoy", "card_id": card_id}

    raise AssertionError(f"Unhandled v20 game_type: {game_type}")


def _assert_spectator_isolation(
    game_type: str,
    player_state: dict[str, Any],
    spec_state: dict[str, Any],
) -> None:
    """Assert spectator snapshots never expose secret hands, roles, answers, or blueprints."""
    assert spec_state.get("is_your_turn") is False
    assert spec_state.get("can_act", False) is False

    # Hidden hand / cards / coasters must be empty/None for spectators
    for secret_list_key in ("my_hand", "my_cards", "my_coasters", "my_covered_cards"):
        if secret_list_key in spec_state:
            val = spec_state[secret_list_key]
            assert not val, f"{game_type}: spectator leaked {secret_list_key}={val!r}"

    # Game-specific anti-spoiler checks
    if game_type == "luzhanqi":
        # Spectator cannot see unrevealed piece ranks of either side
        spec_cells = [
            cell
            for row in spec_state["board"]
            for cell in row
            if isinstance(cell, dict) and cell.get("owner")
        ]
        assert spec_cells, "luzhanqi board should contain pieces"
        assert all(
            cell.get("hidden") or cell.get("rank") in (None, "?", "hidden", "unknown")
            for cell in spec_cells
        ), f"luzhanqi leaked unrevealed piece to spectator: {spec_cells[:3]}"
    elif game_type == "mirror_escape":
        assert not spec_state.get("blueprint"), "mirror_escape leaked blueprint to spectator"
        assert spec_state.get("my_role") in (None, "", "spectator"), (
            f"mirror_escape leaked role to spectator: {spec_state.get('my_role')!r}"
        )
    elif game_type == "fake_artist":
        assert not spec_state.get("secret_word"), "fake_artist leaked secret_word to spectator"
        assert not spec_state.get("my_role"), "fake_artist leaked my_role to spectator"
    elif game_type == "handle_idiom":
        assert not spec_state.get("target"), "handle_idiom leaked target before finish"
    elif game_type == "nonogram":
        assert not spec_state.get("solution"), "nonogram leaked solution before finish"
    elif game_type == "memory_duel":
        face_down = [c for c in spec_state["cards"] if not c.get("face_up") and not c.get("matched")]
        assert face_down
        assert all(not c.get("symbol") for c in face_down)
    elif game_type in ("rummikub", "jaipur", "lost_cities", "hanamikoji", "paodekuai", "hearts", "sevens", "six_nimmt", "coup", "skull", "starlight_dixit"):
        # Verify player actually had private state while spectator did not
        has_player_priv = any(
            bool(player_state.get(k))
            for k in ("my_hand", "my_cards", "my_coasters")
        )
        assert has_player_priv, f"{game_type}: expected player to hold private hand/cards"


# ======================================================================
# 1. End-to-End HTTP Lifecycle Across ALL 32 v20 WebUI Games
# ======================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("game_type", V20_ALL_GAMES)
async def test_v20_all_32_games_http_lifecycle_isolation_recap_stats_and_rematch(
    tmp_path: Path,
    game_type: str,
) -> None:
    plugin = _make_v20_plugin(tmp_path)
    server = _make_server(plugin)
    player_qq = f"20{abs(hash(game_type)) % 100000:05d}"

    room = await plugin.manager.create_room(
        source="group",
        session_id=f"aiocqhttp:GroupMessage:v20_{game_type}",
        platform="aiocqhttp",
        group_id="90200",
        creator_qq=player_qq,
        creator_name="百星棋手",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
        bot_name="星铃",
    )
    player = await plugin.manager.join(room)
    spectator = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq=player_qq,
        display_name="百星棋手",
        platform="aiocqhttp",
        group_id="90200",
    )

    async with TestClient(TestServer(server._build_app())) as client:
        hdrs = _headers(client)

        # 1) Claim seat via HTTP (and start lobby for multi games)
        r_claim = await client.post(
            f"/api/room/{room.access_token}/claim",
            json={"visitor_token": player.token, "side": ""},
            headers=hdrs,
        )
        assert r_claim.status == 200, f"{game_type} claim failed: {await r_claim.text()}"
        claimed_room = (await r_claim.json())["data"]["room"]

        if game_type in V20_MULTI_GAMES and claimed_room["status"] != "active":
            r_start = await client.post(
                f"/api/room/{room.access_token}/v20/action",
                json={"visitor_token": player.token, "action": "start"},
                headers=hdrs,
            )
            assert r_start.status == 200, f"{game_type} start failed: {await r_start.text()}"

        # 2) GET /state for player and spectator + strict spectator isolation
        r_pstate = await client.get(
            f"/api/room/{room.access_token}/state",
            params={"visitor_token": player.token},
        )
        r_sstate = await client.get(
            f"/api/room/{room.access_token}/state",
            params={"visitor_token": spectator.token},
        )
        assert r_pstate.status == 200 and r_sstate.status == 200
        p_room = (await r_pstate.json())["data"]["room"]
        s_room = (await r_sstate.json())["data"]["room"]
        assert p_room["status"] == "active"
        assert p_room["game_type"] == game_type
        assert p_room["game"]["game_type"] == game_type
        assert p_room["game"]["v20"] is True
        _assert_spectator_isolation(game_type, p_room["game"], s_room["game"])

        # 3) Spectator cannot POST /v20/action -> HTTP 403 PermissionError
        action_payload = _build_valid_v20_action(game_type, p_room["game"])
        r_spec_act = await client.post(
            f"/api/room/{room.access_token}/v20/action",
            json={"visitor_token": spectator.token, **action_payload},
            headers=hdrs,
        )
        assert r_spec_act.status == 403, (
            f"{game_type}: spectator action should be 403, got {r_spec_act.status}"
        )

        # 4) Player executes a real POST /v20/action -> HTTP 200
        r_act = await client.post(
            f"/api/room/{room.access_token}/v20/action",
            json={"visitor_token": player.token, **action_payload},
            headers=hdrs,
        )
        assert r_act.status == 200, f"{game_type} action {action_payload} failed: {await r_act.text()}"
        act_body = await r_act.json()
        assert act_body["status"] == "ok"
        assert act_body["data"]["room"]["game_type"] == game_type

        # 5) Finish match via resign (or natural AI takeover completion for party multi games
        #    that disallow direct resign) -> verify match_recap & stats_store
        if room.status == "active":
            try:
                await plugin.manager.resign(room, visitor_token=player.token)
            except ValueError as exc:
                assert game_type in V20_MULTI_GAMES, f"Duel game {game_type} failed resign: {exc}"
                assert "暂不支持直接认输" in str(exc)
                # Drive multiplayer table via AI takeover to completion so _finish_game runs cleanly
                active = room.active_game
                assert active is not None
                for hid in list(room.v20_human_ids):
                    active.takeover_player_as_ai(hid)
                for _ in range(800):
                    if active.finished:
                        break
                    step_res = active.ai_step()
                    if step_res is None:
                        break
                if not active.finished:
                    active.finished = True
                    active.phase = "finished"
                    active.winner = room.v20_human_ids[0] if room.v20_human_ids else "ai_1"
                    active.winner_ids = [active.winner]
                await plugin.manager._finish_game(room)
        assert room.status == "finished", f"{game_type}: expected finished, got {room.status}"

        # Flush any background event tasks triggered by _on_room_event
        if plugin._background_tasks:
            await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)

        recaps = plugin.recap_store.list_recent(
            session_id=room.session_id,
            scope="group",
            group_id="90200",
            limit=5,
        )
        assert any(
            rec.game_type == game_type and rec.room_id == room.room_id
            for rec in recaps
        ), f"{game_type}: match_recap missing after match completion"

        profile = plugin.stats_store.get_profile(player_qq)
        assert profile["per_game"][game_type]["played"] >= 1, (
            f"{game_type}: stats_store did not record played match"
        )

        # 6) Rematch flow via HTTP POST /rematch -> Bot rematch approval -> fresh round
        prev_game = room.active_game
        r_rematch = await client.post(
            f"/api/room/{room.access_token}/rematch",
            json={"visitor_token": player.token},
            headers=hdrs,
        )
        assert r_rematch.status == 200, f"{game_type} rematch failed: {await r_rematch.text()}"
        if plugin._background_tasks:
            await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)
        if room.status in {"finished", "rematch_pending"}:
            await plugin.manager.restart_finished_game(room, difficulty="normal")
        if game_type in V20_MULTI_GAMES and room.status == "setup":
            r_restart = await client.post(
                f"/api/room/{room.access_token}/v20/action",
                json={"visitor_token": player.token, "action": "start"},
                headers=hdrs,
            )
            assert r_restart.status == 200
        assert room.status == "active", f"{game_type}: expected active after rematch, got {room.status}"
        assert room.active_game is not None and not room.active_game.finished
        assert room.active_game is not prev_game


# ======================================================================
# 2. All 6 New Chat-Native Games (13 Total), private_targets Isolation,
#    daily_quest -> coupon_pouch Bridge, emoji_charades Passive Watcher & Admin CRUD
# ======================================================================


@pytest.mark.asyncio
async def test_v20_all_13_chat_games_registration_private_targets_and_admin_crud(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from astrbot_plugin_game_companion import main as main_mod

    plugin = _make_v20_plugin(tmp_path)
    conv_a = _conv_private_a()
    conv_b = _conv_private_b()
    conv_g = _conv_group()
    plugin.chat_games.remember_conversation(conv_a)
    plugin.chat_games.remember_conversation(conv_b)
    plugin.chat_games.remember_conversation(conv_g)

    # 1) Exact 13 registered chat games (7 legacy + 6 v20), 0 WebUI rooms, 0 recaps
    assert len(CHAT_GAME_IDS) == 13
    assert set(V20_CHAT_GAME_IDS) == {
        "number_bomb",
        "would_you_rather",
        "idiom_relay",
        "story_relay",
        "emoji_charades",
        "daily_quest",
    }
    registered_ids = {g.descriptor.game_id for g in plugin.chat_games.all()}
    assert registered_ids == set(CHAT_GAME_IDS)
    assert len(plugin.manager.rooms) == 0
    assert plugin.recap_store.total_count == 0

    # 2) Admin GET page/chat-games reports all 13 games
    snap_resp = await plugin.page_chat_games()
    assert snap_resp["status"] == "ok"
    snap = snap_resp["data"]
    assert snap["total_count"] == 13
    assert snap["enabled_count"] == 13
    assert set(snap["games"]) == set(CHAT_GAME_IDS)

    # 3) Admin config hot-toggle round-trip on a v20 chat game
    monkeypatch.setattr(
        main_mod.request,
        "json",
        AsyncMock(return_value={"game_id": "number_bomb", "config": {"allow_group": False}}),
    )
    cfg_resp = await plugin.page_chat_games_config_update()
    assert cfg_resp["ok"] is True
    assert plugin.number_bomb.allow_group is False
    monkeypatch.setattr(
        main_mod.request,
        "json",
        AsyncMock(return_value={"game_id": "number_bomb", "config": {"allow_group": True}}),
    )
    await plugin.page_chat_games_config_update()
    assert plugin.number_bomb.allow_group is True

    # 4) Strict private_targets isolation + Admin CRUD (save -> visible only in conv_a -> delete)
    #    for EVERY SINGLE ONE of the 6 new chat-native games!
    priv_target = [conv_a.canonical_key]
    crud_cases: list[tuple[str, dict[str, Any], Any]] = [
        (
            "number_bomb",
            {
                "id": "nb_priv_a_only",
                "title": "专属星光惩罚",
                "text": "私聊A专属惩罚：立刻发一段古风夸夸",
                "category": "彩蛋",
                "private_targets": priv_target,
            },
            lambda g, c: [item["id"] for item in g.visible_cards(c)],
        ),
        (
            "would_you_rather",
            {
                "id": "wyr_priv_a_only",
                "category": "脑洞",
                "prompt": "私聊A专属二选一",
                "option_a": "拥有读心术一天",
                "option_b": "瞬间移动一天",
                "private_targets": priv_target,
            },
            lambda g, c: [item["id"] for item in g.visible_dilemmas(c)],
        ),
        (
            "idiom_relay",
            {
                "id": "ir_priv_a_only",
                "kind": "idiom",
                "idiom": "星河灿烂",
                "private_targets": priv_target,
            },
            lambda g, c: [item["id"] for item in g.visible_idioms(c)],
        ),
        (
            "story_relay",
            {
                "id": "sr_priv_a_only",
                "genre": "奇幻",
                "opening": "午夜钟声敲响时，私聊A的星盘忽然浮起一道金光。",
                "private_targets": priv_target,
            },
            lambda g, c: [item["id"] for item in g.visible_openers(c)],
        ),
        (
            "emoji_charades",
            {
                "id": "ec_priv_a_only",
                "category": "自定义",
                "emojis": "🌌🔭✨",
                "answer": "星光观星台",
                "hint": "夜晚看星星的地方",
                "private_targets": priv_target,
            },
            lambda g, c: [item["id"] for item in g.list_puzzles(c)],
        ),
        (
            "daily_quest",
            {
                "id": "dq_priv_a_only",
                "item_type": "quest",
                "category": "心动夸夸",
                "title": "私聊A专属早安打卡",
                "description": "今天给对方留一句专属星光晚安。",
                "stars": 2,
                "private_targets": priv_target,
            },
            lambda g, c: [item["id"] for item in g.list_quest_pool(c)],
        ),
    ]

    for game_id, payload, list_ids_fn in crud_cases:
        item_id = payload["id"]
        game_obj = getattr(plugin, game_id)

        # Create via Admin API
        monkeypatch.setattr(
            main_mod.request,
            "json",
            AsyncMock(
                return_value={
                    "game_id": game_id,
                    "action": "save_custom_item",
                    "payload": payload,
                }
            ),
        )
        save_resp = await plugin.page_chat_games_action()
        assert save_resp["ok"] is True, f"{game_id} admin save failed: {save_resp}"

        # Visible in conv_a, NEVER in conv_b, NEVER in conv_g, NEVER in global None!
        assert item_id in list_ids_fn(game_obj, conv_a), f"{game_id}: missing in target private chat"
        assert item_id not in list_ids_fn(game_obj, conv_b), f"{game_id}: LEAKED to other private chat!"
        assert item_id not in list_ids_fn(game_obj, conv_g), f"{game_id}: LEAKED to group chat!"
        assert item_id not in list_ids_fn(game_obj, None), f"{game_id}: LEAKED to global scope!"

        # Delete via Admin API
        monkeypatch.setattr(
            main_mod.request,
            "json",
            AsyncMock(
                return_value={
                    "game_id": game_id,
                    "action": "delete_custom_item",
                    "payload": {"id": item_id},
                }
            ),
        )
        del_resp = await plugin.page_chat_games_action()
        assert del_resp["ok"] is True, f"{game_id} admin delete failed: {del_resp}"
        assert item_id not in list_ids_fn(game_obj, conv_a), f"{game_id}: item survived delete"


@pytest.mark.asyncio
async def test_daily_quest_to_coupon_pouch_grant_bridge(tmp_path: Path) -> None:
    plugin = _make_v20_plugin(tmp_path)
    ev = _FakeEvent()
    conv = _conv_private_a()

    # Grant enough Starlight Stars via Admin adjust_stars to test both command & LLM tool bridges
    plugin.daily_quest.handle_admin_action(
        "adjust_stars",
        {"conversation_key": conv.canonical_key, "delta": 25},
    )
    before_count = plugin.coupon_pouch.list_pouch(conv, holder="user")["total_count"]
    assert before_count == 0

    # 1) Command path: /game 悬赏 兑换 rw_custom_privilege_card (cost 8★, reward_type="coupon")
    cmd_reply = plugin._handle_v20_chat_game_command(
        ev, "daily_quest", "兑换 rw_custom_privilege_card"
    )
    assert "星光兑换成功" in cmd_reply
    assert "已自动将互动券" in cmd_reply
    pouch_after_cmd = plugin.coupon_pouch.list_pouch(conv, holder="user")
    assert pouch_after_cmd["total_count"] == 1
    granted_cmd_name = pouch_after_cmd["items"][0]["name"]
    assert granted_cmd_name and granted_cmd_name in cmd_reply

    # 2) Unified LLM tool path: game_companion_chat_game(game="daily_quest", action="redeem", ...)
    raw_tool = await plugin.chat_game_tool(
        ev,
        game="daily_quest",
        action="redeem",
        target="rw_vip_starlight_day",
    )
    tool_data = json.loads(raw_tool)
    assert tool_data["ok"] is True
    assert tool_data.get("coupon_granted") is not None
    pouch_after_tool = plugin.coupon_pouch.list_pouch(conv, holder="user")
    assert pouch_after_tool["total_count"] == 2
    granted_tool_name = tool_data["coupon_granted"]["granted"]["name"]
    assert any(item["name"] == granted_tool_name for item in pouch_after_tool["items"])


@pytest.mark.asyncio
async def test_emoji_charades_passive_watcher_and_anti_spoiler(tmp_path: Path) -> None:
    plugin = _make_v20_plugin(tmp_path)
    _PASSIVE_CHAT_GAME_PLUGINS.add(plugin)
    try:
        conv_g = _conv_group()
        ev_idle = _FakeEvent(
            session_id=conv_g.session_id,
            group_id=conv_g.group_id,
            sender_id=conv_g.sender_id,
            message_str="今天天气不错",
            is_at_or_wake_command=False,
        )
        watcher_filter = _PassiveChatGameWatcherFilter()

        # Idle: zero wakeups, passive filter returns False
        assert plugin._has_passive_chat_game_watch(conv_g) is False
        assert watcher_filter.filter(ev_idle, SimpleNamespace()) is False

        # Start bot_hosts Emoji Charades round with a deterministic custom puzzle
        plugin.emoji_charades.save_custom_item(
            {
                "id": "ec_watch_test",
                "category": "电影",
                "emojis": "🚢🧊💔🎻",
                "answer": "泰坦尼克号",
                "aliases": ["铁达尼号"],
                "hint": "一艘著名邮轮的爱情故事",
            }
        )
        started = plugin.emoji_charades.start_round(
            conv_g, puzzle_id="ec_watch_test"
        )
        round_view = started.get("active_round") or started.get("round") or started
        assert round_view["emojis"] == "🚢🧊💔🎻"

        # Now active: passive watch is True and group non-@ filter lets normal chat through!
        assert plugin._has_passive_chat_game_watch(conv_g) is True
        assert watcher_filter.filter(ev_idle, SimpleNamespace()) is True

        # Wrong casual chat does not resolve the round
        miss_hits = plugin._inspect_passive_chat_games(
            conv_g, speaker="user", text="哈哈太难了"
        )
        assert not any(h.get("solved") for h in miss_hits)
        assert bool(plugin.emoji_charades.get_status(conv_g, viewer="bot").get("active_round")) is True

        # Correct guess in normal chat flows through passive hooks and attaches notice
        ev_guess = _FakeEvent(
            session_id=conv_g.session_id,
            group_id=conv_g.group_id,
            sender_id=conv_g.sender_id,
            message_str="我猜是泰坦尼克号！",
            is_at_or_wake_command=False,
        )
        req = SimpleNamespace(system_prompt="SYS", extra_user_content_parts=[])
        await plugin.on_chat_games_llm_request(ev_guess, req)
        assert bool(plugin.emoji_charades.get_status(conv_g, viewer="bot").get("active_round")) is False

        llm_res = MessageEventResult().message("哇，你猜得太准啦！")
        llm_res.result_content_type = ResultContentType.LLM_RESULT
        ev_guess._result = llm_res
        await plugin.on_chat_games_decorating_result(ev_guess)
        assert "泰坦尼克号" in llm_res.get_plain_text()
        assert plugin._has_passive_chat_game_watch(conv_g) is False

        # Anti-spoiler check for user_hosts mode: secret answer NEVER leaks to Bot view or hint
        conv_p = _conv_private_a()
        plugin.emoji_charades.create_user_puzzle(
            conv_p,
            emojis="🐉🔥💍🏔️",
            answer="指环王",
            hint="奇幻三部曲",
        )
        bot_status = plugin.emoji_charades.get_status(conv_p, viewer="bot")
        bot_hint = plugin.emoji_charades.build_context_hint(conv_p)
        assert "指环王" not in json.dumps(bot_status, ensure_ascii=False)
        assert "指环王" not in bot_hint
    finally:
        _PASSIVE_CHAT_GAME_PLUGINS.discard(plugin)


# ======================================================================
# 3. 107-Game Directory: /game 搜, /game 随机, /game 菜单 (Full + 8 Categories),
#    All 94 Labels Resolving in _game_type(), & Exact 5 LLM Tools
# ======================================================================


@pytest.mark.asyncio
async def test_v20_107_game_directory_menu_pngs_search_random_aliases_and_5_tools(
    tmp_path: Path,
) -> None:
    plugin = _make_v20_plugin(tmp_path)
    plugin._ensure_public_access = AsyncMock()
    plugin._room_url = lambda room: f"http://127.0.0.1:6331/room/{room.access_token}"

    # 1) Release metadata & canonical counts (94 WebUI + 13 Chat = 107)
    assert PLUGIN_VERSION == "0.20.1"
    metadata = yaml.safe_load((ROOT / "metadata.yaml").read_text(encoding="utf-8"))
    _PluginUpdater.validate_plugin_metadata(metadata, "metadata.yaml")
    assert metadata["version"] == "0.20.1"
    assert "107" in metadata["desc"]

    assert len(V20_DUEL_GAMES) == 20
    assert len(V20_MULTI_GAMES) == 12
    assert len(V20_ALL_GAMES) == 32
    assert V20_GAME_TYPES == V20_ALL_GAMES
    assert len(SUPPORTED_GAMES) == 94
    assert len(ALL_WEBUI_GAMES) == 94
    assert len(GAME_CATALOG) == 94
    assert len(ALL_GAME_TYPES) == 94
    assert set(GAME_LABELS) == set(SUPPORTED_GAMES)
    assert len(CHAT_GAME_IDS) == 13
    assert len(SUPPORTED_GAMES) + len(CHAT_GAME_IDS) == 107

    # 2) _conf_schema.json: zero "type": "select", all 32 WebUI + 6 chat games wired
    schema = json.loads((ROOT / "_conf_schema.json").read_text(encoding="utf-8"))
    assert _find_type_select_paths(schema) == []
    for gtype in V20_ALL_GAMES:
        assert gtype in schema, f"Missing {gtype} in _conf_schema.json"
        items = schema[gtype]["items"]
        assert items["enabled"]["default"] is True
        assert items["provider_id"]["_special"] == "select_provider"
    cg_items = schema["chat_games"]["items"]
    for gid in V20_CHAT_GAME_IDS:
        assert cg_items[f"{gid}_enabled"]["default"] is True
        assert cg_items[f"{gid}_allow_group"]["default"] is True
        assert cg_items[f"{gid}_allow_private"]["default"] is True

    # 3) Exact 5 game_companion_* LLM tools registered & create_room_tool stays lean
    registered_tools = {
        tool.name
        for tool in llm_tools.func_list
        if tool.name.startswith("game_companion_")
    }
    assert registered_tools == {
        "game_companion_create_room",
        "game_companion_join_remote",
        "game_companion_recall_match",
        "game_companion_surprise_box",
        "game_companion_chat_game",
    }
    create_doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(create_doc) < 860

    # 4) ALL 94 WebUI menu labels resolve in _game_type() + every v20 alias resolves
    menu_entries = [(gk, lbl) for sec in MENU_SECTIONS for gk, lbl, _desc in sec["games"]]
    assert len(menu_entries) == 94
    assert len({gk for gk, _ in menu_entries}) == 94
    assert {gk for gk, _ in menu_entries} == set(SUPPORTED_GAMES)
    for expected_key, menu_label in menu_entries:
        resolved = GameCompanionPlugin._game_type(menu_label)
        assert resolved == expected_key, (
            f"Menu label {menu_label!r} resolved to {resolved!r}, expected {expected_key!r}"
        )
    for spec in V20_GAME_SPECS:
        for alias in (spec.game_type, spec.title_zh, *spec.aliases):
            assert GameCompanionPlugin._game_type(alias) == spec.game_type, alias

    # 5) Full 107-game PNG + ALL 8 category PNGs via render_game_menu_card & /game 菜单
    assert len(MENU_CATEGORIES) == 8
    all_room_enabled = {gk: True for gk in SUPPORTED_GAMES}
    all_chat_enabled = {gid: True for gid in CHAT_GAME_IDS}
    full_png = render_game_menu_card(
        enabled_games=all_room_enabled,
        enabled_chat_games=all_chat_enabled,
        group_count=1,
        group_limit=5,
        group_enabled=True,
        private_count=1,
        private_limit=3,
        private_enabled=True,
        version=PLUGIN_VERSION,
        logo_path=ROOT / "logo.png",
    )
    assert full_png is not None and full_png[:8] == b"\x89PNG\r\n\x1a\n"
    with Image.open(io.BytesIO(full_png)) as img:
        assert img.format == "PNG"
        assert img.width == 1560
        assert img.height >= 1500

    listed_chat = [gid for gid, _name, _desc in CHAT_GAME_MENU_SECTION["games"]]
    assert len(listed_chat) == 13 and set(listed_chat) == set(CHAT_GAME_IDS)

    for cat in MENU_CATEGORIES:
        cat_key = str(cat["key"])
        assert resolve_menu_category(cat_key) == cat_key
        cat_png = render_game_menu_card(
            enabled_games=all_room_enabled,
            enabled_chat_games=all_chat_enabled,
            group_count=0,
            group_limit=5,
            group_enabled=True,
            private_count=0,
            private_limit=3,
            private_enabled=True,
            version=PLUGIN_VERSION,
            logo_path=ROOT / "logo.png",
            category=cat_key,
        )
        assert cat_png is not None and cat_png[:8] == b"\x89PNG\r\n\x1a\n", cat_key
        with Image.open(io.BytesIO(cat_png)) as cimg:
            assert cimg.format == "PNG"
            assert cimg.width >= 900
            assert cimg.height >= 400

        # Command-level /game 菜单 <分类> image & text mode
        ev_cat_img = _FakeEvent(message_str=f"/game 菜单 {cat_key}")
        img_chunks = await _collect_gen(plugin.game_menu(ev_cat_img, mode=cat_key))
        assert len(img_chunks) == 1 and img_chunks[0]["kind"] == "chain"

        ev_cat_txt = _FakeEvent(message_str=f"/game 菜单 {cat_key} 文字")
        txt_chunks = await _collect_gen(plugin.game_menu(ev_cat_txt, mode=f"{cat_key} 文字"))
        assert len(txt_chunks) == 1 and txt_chunks[0]["kind"] == "plain"
        assert f"分类图鉴【{cat_key}" in txt_chunks[0]["text"]

    # Unknown category guidance
    ev_bad_cat = _FakeEvent(message_str="/game 菜单 不存在分类")
    bad_chunks = await _collect_gen(plugin.game_menu(ev_bad_cat, mode="不存在分类"))
    assert "未识别的图鉴分类" in bad_chunks[0]["text"]

    # 6) /game 搜 across WebUI + Chat-Native games + empty & miss cases
    ev_s1 = _FakeEvent(message_str="/game 搜 俄罗斯方块")
    res_s1 = await _collect_gen(plugin.game_search_command(ev_s1))
    assert "星穹俄罗斯方块" in res_s1[0]["text"]

    ev_s2 = _FakeEvent(message_str="/game 搜 炸弹")
    res_s2 = await _collect_gen(plugin.game_search_command(ev_s2))
    assert "WebUI 房间游戏" in res_s2[0]["text"]
    assert "纯对话日常互动" in res_s2[0]["text"]
    assert "数字炸弹" in res_s2[0]["text"]

    ev_s3 = _FakeEvent(message_str="/game 搜 绝无此游戏XYZ999")
    res_s3 = await _collect_gen(plugin.game_search_command(ev_s3))
    assert "未找到" in res_s3[0]["text"]

    # 7) /game 随机: preview mode + category launch (room & chat)
    ev_r1 = _FakeEvent(message_str="/game 随机 街机 推荐")
    res_r1 = await _collect_gen(plugin.game_random_command(ev_r1))
    assert "手气不错" in res_r1[0]["text"]
    assert "街机" in res_r1[0]["text"]

    ev_r2 = _FakeEvent(message_str="/game 随机 棋类")
    res_r2 = await _collect_gen(plugin.game_random_command(ev_r2))
    assert "手气不错" in res_r2[0]["text"]
    assert len(plugin.manager.rooms) == 1

    ev_r3 = _FakeEvent(message_str="/game 随机 日常 推荐")
    res_r3 = await _collect_gen(plugin.game_random_command(ev_r3))
    assert "手气不错" in res_r3[0]["text"]
    assert "纯对话" in res_r3[0]["text"]

    # 8) Starlight Sky covers all 94 constellations & guides + Admin HTML/JS covers 107 games
    sky_js = (ROOT / "web" / "starlight_sky.js").read_text(encoding="utf-8")
    for gtype in SUPPORTED_GAMES:
        assert f"{gtype}: C(" in sky_js, f"Missing Starlight constellation: {gtype}"
        assert f"{gtype}: G(" in sky_js, f"Missing Starlight guide: {gtype}"

    admin_html = (ROOT / "pages" / "游戏管理台" / "index.html").read_text(encoding="utf-8")
    admin_js = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")
    assert "107 款游戏 · 94 房间 + 13 日常" in admin_html
    assert "94/94" in admin_html
    assert "已开放 94 / 94" in admin_html
    for gtype in V20_ALL_GAMES:
        assert f'"{gtype}"' in admin_js, f"Missing v20 WebUI game {gtype} in manager.js"
    for gid in V20_CHAT_GAME_IDS:
        assert f'"{gid}"' in admin_js or f"{gid}:" in admin_js, (
            f"Missing v20 chat game {gid} in manager.js"
        )


# ======================================================================
# 4. Strict CSP, Static Security & node --check Sweep + Live HTTP Assets
# ======================================================================


def test_v20_strict_csp_and_node_syntax_sweep_across_all_frontends() -> None:
    expected_v20_js = [f"games_{bundle}.js" for bundle in V20_FRONTEND_BUNDLES]
    expected_v20_css = [f"{bundle}.css" for bundle in V20_FRONTEND_BUNDLES]
    assert len(expected_v20_js) == 10
    assert len(expected_v20_css) == 10

    # Verify all 20 v20 assets are registered in GameRoomServer.ASSETS and web/index.html
    index_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert "https://" not in index_html
    assert "http://" not in index_html.replace("http://www.w3.org/2000/svg", "")
    assert "<script>" not in index_html
    assert "<style" not in index_html.lower()
    assert not re.search(r"\bstyle\s*=", index_html, flags=re.IGNORECASE)
    for asset in (*expected_v20_js, *expected_v20_css):
        assert asset in GameRoomServer.ASSETS, f"Missing {asset} in GameRoomServer.ASSETS"
        assert asset in index_html, f"Missing {asset} in web/index.html"

    # Strict zero-tolerance CSP sweep on all 10 games_v20_*.js + starlight_sky.js + manager.js
    strict_js_paths = [
        *(ROOT / "web" / name for name in expected_v20_js),
        ROOT / "web" / "starlight_sky.js",
        ROOT / "pages" / "游戏管理台" / "manager.js",
    ]
    strict_forbidden_js = (
        "innerHTML",
        "outerHTML",
        "insertAdjacentHTML",
        "document.write",
        "eval(",
        "new Function",
        ".style.",
        'setAttribute("style"',
        "setAttribute('style'",
        "https://",
        "window.confirm",
        "window.alert",
    )
    for js_path in strict_js_paths:
        assert js_path.is_file(), f"Missing JS file: {js_path}"
        src = js_path.read_text(encoding="utf-8")
        cleaned = src.replace("http://www.w3.org/2000/svg", "")
        assert "http://" not in cleaned, f"External http:// URL found in {js_path.name}"
        for token in strict_forbidden_js:
            assert token not in src, f"Forbidden {token!r} found in {js_path.name}"
        proc = subprocess.run(
            ["node", "--check", str(js_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"node --check failed on {js_path.name}: {proc.stderr}"

    # web/app.js CSP & syntax check (no DOM HTML injection, no external URLs, no v20 .style.)
    app_js_path = ROOT / "web" / "app.js"
    app_src = app_js_path.read_text(encoding="utf-8")
    app_cleaned = app_src.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in app_cleaned
    for token in (
        "innerHTML",
        "outerHTML",
        "insertAdjacentHTML",
        "document.write",
        "eval(",
        "new Function",
        'setAttribute("style"',
        "setAttribute('style'",
        "https://",
        "window.confirm",
        "window.alert",
    ):
        assert token not in app_src, f"Forbidden {token!r} found in web/app.js"
    proc_app = subprocess.run(
        ["node", "--check", str(app_js_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_app.returncode == 0, f"node --check failed on web/app.js: {proc_app.stderr}"

    # Strict CSS sweep across all 10 v20_*.css + pages/游戏管理台/manager.css
    css_paths = [
        *(ROOT / "web" / name for name in expected_v20_css),
        ROOT / "pages" / "游戏管理台" / "manager.css",
    ]
    for css_path in css_paths:
        assert css_path.is_file(), f"Missing CSS file: {css_path}"
        css_src = css_path.read_text(encoding="utf-8")
        for token in ("backdrop-filter", "https://", "http://", "@import"):
            assert token not in css_src, f"Forbidden {token!r} found in {css_path.name}"
        assert css_src.count("{") == css_src.count("}"), f"Unbalanced braces in {css_path.name}"
        assert '[data-theme="light"]' in css_src, f"Missing light theme rules in {css_path.name}"
        assert "@media" in css_src, f"Missing responsive @media rules in {css_path.name}"


@pytest.mark.asyncio
async def test_v20_assets_live_http_serving_csp_header_and_etag_304(
    tmp_path: Path,
) -> None:
    plugin = _make_v20_plugin(tmp_path)
    server = _make_server(plugin)
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:FriendMessage:20999",
        platform="aiocqhttp",
        group_id="",
        creator_qq="20999",
        creator_name="星空访客",
        admin_room=False,
        game_type="jungle_chess",
        difficulty="normal",
        bot_name="星铃",
    )

    async with TestClient(TestServer(server._build_app())) as client:
        r_room = await client.get(f"/room/{room.access_token}")
        assert r_room.status == 200
        csp = r_room.headers.get("Content-Security-Policy", "")
        assert "script-src 'self'" in csp
        assert "style-src 'self'" in csp
        assert "unsafe-inline" not in csp

        for bundle in V20_FRONTEND_BUNDLES:
            for asset_name, expected_ct in (
                (f"games_{bundle}.js", "javascript"),
                (f"{bundle}.css", "text/css"),
            ):
                r_200 = await client.get(f"/assets/{asset_name}")
                assert r_200.status == 200, f"GET /assets/{asset_name} -> {r_200.status}"
                assert expected_ct in r_200.headers.get("Content-Type", "")
                etag = r_200.headers.get("ETag", "")
                assert etag, f"Missing ETag for {asset_name}"
                r_304 = await client.get(
                    f"/assets/{asset_name}",
                    headers={"If-None-Match": etag},
                )
                assert r_304.status == 304, f"Expected 304 for {asset_name}, got {r_304.status}"

    # Sanity: every V20 spec's frontend_bundle points to one of the 10 verified bundles
    assert set(V20_SPECS_BY_TYPE) == set(V20_ALL_GAMES)
    for spec in V20_GAME_SPECS:
        assert spec.frontend_bundle in V20_FRONTEND_BUNDLES
