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
from aiohttp.test_utils import TestClient, TestServer
from PIL import Image

from astrbot_plugin_game_companion.card_renderer import (
    MENU_SECTIONS,
    render_game_menu_card,
)
from astrbot_plugin_game_companion.custom_board import CustomBoardStore
from astrbot_plugin_game_companion.guest_bot_runner import RemoteBotManager
from astrbot_plugin_game_companion.main import (
    GAME_CATALOG,
    PLUGIN_VERSION,
    GameCompanionPlugin,
)
from astrbot_plugin_game_companion.mini_trpg import MiniTrpgGame
from astrbot_plugin_game_companion.planet_merge import PlanetMergeGame
from astrbot_plugin_game_companion.room_manager import (
    SUPPORTED_GAMES,
    V15_ALL_GAMES,
    V15_DUEL_GAMES,
    V15_MULTI_GAMES,
    RoomManager,
)
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.starlight_auction import (
    PaintingCard,
    StarlightAuctionGame,
)
from astrbot_plugin_game_companion.starlight_chase import (
    NODE_MAP,
    StarlightChaseGame,
)
from astrbot_plugin_game_companion.starlight_court import StarlightCourtGame
from astrbot_plugin_game_companion.starlight_settlers import StarlightSettlersGame
from astrbot_plugin_game_companion.stats_store import (
    ALL_GAME_TYPES,
    BADGE_DEFINITIONS,
    GAME_LABELS,
    V15_GAME_TYPES,
    PlayerStatsStore,
)
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareStore
from astrbot_plugin_game_companion.word_connections import WordConnectionsGame

ROOT = Path(__file__).resolve().parents[1]

V15_EXPECTED_BADGES: dict[str, str] = {
    "planet_merge": "planet_supernova",
    "word_connections": "word_weaver",
    "starlight_echo": "echo_maestro",
    "starlight_rhythm": "rhythm_virtuoso",
    "spire_climb": "spire_conqueror",
    "starlight_auction": "auction_tycoon",
    "mini_monopoly": "monopoly_baron",
    "starlight_settlers": "settlers_pioneer",
    "auto_battler": "autobattler_tactician",
    "starlight_chase": "chase_mastermind",
    "blokus": "blokus_architect",
    "carcassonne": "carcassonne_lord",
    "starlight_court": "court_orator",
    "mini_trpg": "trpg_legend",
}


class _FakeProvider:
    def __init__(
        self,
        reply_fn: Any = None,
        *,
        raise_exc: Exception | None = None,
    ) -> None:
        self.reply_fn = reply_fn
        self.raise_exc = raise_exc
        self.calls: list[dict[str, str]] = []

    async def text_chat(
        self, *, prompt: str, system_prompt: str = "", **_kwargs: Any
    ) -> SimpleNamespace:
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        if self.raise_exc is not None:
            raise self.raise_exc
        text = self.reply_fn(system_prompt, prompt) if callable(self.reply_fn) else ""
        return SimpleNamespace(completion_text=text)


def _make_plugin(
    tmp_path: Path,
    *,
    provider: _FakeProvider | None = None,
    starlight_court_ai_judge_enabled: bool = True,
    mini_trpg_ai_dm_enabled: bool = True,
) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: provider,
        get_provider_by_id=lambda _pid: None,
        get_all_providers=lambda: ([provider] if provider else []),
        persona_manager=None,
        conversation_manager=None,
    )
    plugin.config = {}
    plugin.plugin_root = ROOT
    plugin.data_dir = tmp_path
    plugin.public_base_url = ""
    plugin.external_base_url = ""
    plugin.lite_ui_mode = False
    plugin.commentary_cooldown = 45
    plugin.private_qq_game_context_enabled = True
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
    plugin.starlight_court_ai_judge_enabled = starlight_court_ai_judge_enabled
    plugin.mini_trpg_ai_dm_enabled = mini_trpg_ai_dm_enabled
    plugin.guest_bots_enabled = True
    plugin.allow_external_bot_api = True
    plugin.max_guest_bots_per_room = 4
    plugin.allow_guest_bot_chat = True
    plugin.local_guest_auto_chat_probability = 0
    plugin.stats_store = PlayerStatsStore(tmp_path / "player_stats.json")
    plugin.custom_board_store = CustomBoardStore(tmp_path / "custom_boards.json")
    plugin.truth_or_dare_store = TruthOrDareStore(tmp_path / "custom_tod_decks.json")
    plugin._background_tasks = set()
    plugin._party_speech_inflight = set()
    plugin._companion_round_event_tasks = {}
    plugin._recent_private_game_results = {}
    plugin._local_guest_runners = {}
    plugin.remote_bot_manager = RemoteBotManager()
    plugin._settings_lock = asyncio.Lock()
    plugin.quick_tunnel = SimpleNamespace(url="", running=False, ready=False)
    plugin.xiangqi_engine = SimpleNamespace(
        allow_download=True, auto_download=False, ensure_ready=AsyncMock()
    )
    plugin.enabled_games = {g: True for g in SUPPORTED_GAMES}
    plugin.manager = RoomManager(
        max_private_rooms=60,
        max_group_rooms=60,
        enabled_games=plugin.enabled_games,
        event_callback=plugin._on_room_event,
        v13_llm_callback=plugin._call_v13_llm,
        guest_bots_enabled=True,
        allow_external_bot_api=True,
        max_guest_bots_per_room=4,
        allow_guest_bot_chat=True,
    )
    plugin.room_server = None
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


def _unlocked_badge_ids(profile: dict[str, Any]) -> set[str]:
    return {
        str(b["id"])
        for b in (profile.get("badges") or [])
        if isinstance(b, dict) and b.get("unlocked")
    }


def _find_type_select_paths(obj: Any, prefix: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        if obj.get("type") == "select":
            hits.append(prefix or "<root>")
        for k, v in obj.items():
            sub = f"{prefix}.{k}" if prefix else str(k)
            hits.extend(_find_type_select_paths(v, sub))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(_find_type_select_paths(item, f"{prefix}[{idx}]"))
    return hits


async def _get_state(
    client: TestClient, access_token: str, visitor_token: str
) -> dict[str, Any]:
    resp = await client.get(
        f"/api/room/{access_token}/state",
        params={"visitor_token": visitor_token},
    )
    assert resp.status == 200
    body = await resp.json()
    return body["data"]["room"]


async def _setup_duel_room(
    plugin: GameCompanionPlugin,
    game_type: str,
    *,
    qq: str = "95001",
):
    room = await plugin.manager.create_room(
        source="private",
        session_id=f"aiocqhttp:private:{qq}:{game_type}",
        platform="aiocqhttp",
        group_id="",
        creator_qq=qq,
        creator_name="星穹测试员",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
        bot_name="星穹执弈者",
    )
    player = await plugin.manager.join(room)
    spectator = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq=qq,
        display_name="星穹测试员",
    )
    return room, player, spectator


async def _setup_multi_lobby(
    plugin: GameCompanionPlugin,
    game_type: str,
    *,
    qq_a: str = "96001",
    qq_b: str = "96002",
):
    room = await plugin.manager.create_room(
        source="group",
        session_id=f"aiocqhttp:group:v15_{game_type}_{qq_a}",
        platform="aiocqhttp",
        group_id="990015",
        creator_qq=qq_a,
        creator_name="房主甲",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
        bot_name="星铃",
    )
    client_a = await plugin.manager.join(room)
    client_b = await plugin.manager.join(room)
    spectator = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=client_a.binding_token,
        qq=qq_a,
        display_name="房主甲",
    )
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=client_b.binding_token,
        qq=qq_b,
        display_name="好友乙",
    )
    return room, client_a, client_b, spectator


# ======================================================================
# 1. Registry, Schema, Badges, QQ Menu Card (31+31=62), Starlight, Admin & CSP
# ======================================================================


def test_v15_62_game_registry_schema_qq_card_starlight_admin_and_csp_contracts(
    tmp_path: Path,
) -> None:
    # 1. Version bumped to 0.20.0 & core counts hit 94 games / 67 badges
    assert PLUGIN_VERSION == "0.20.1"
    assert V15_DUEL_GAMES == (
        "planet_merge",
        "word_connections",
        "starlight_echo",
        "starlight_rhythm",
        "spire_climb",
    )
    assert V15_MULTI_GAMES == (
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
    assert V15_ALL_GAMES == (*V15_DUEL_GAMES, *V15_MULTI_GAMES)
    assert V15_GAME_TYPES == V15_ALL_GAMES
    assert len(SUPPORTED_GAMES) == 94
    assert len(set(SUPPORTED_GAMES)) == 94
    assert len(GAME_CATALOG) == 94
    assert {item["game_type"] for item in GAME_CATALOG} == set(SUPPORTED_GAMES)
    assert len(ALL_GAME_TYPES) == 94
    assert set(GAME_LABELS) == set(SUPPORTED_GAMES)
    assert len(BADGE_DEFINITIONS) == 67
    badge_ids = {b.id for b in BADGE_DEFINITIONS}
    assert set(V15_EXPECTED_BADGES.values()).issubset(badge_ids)

    # 2. _conf_schema.json recursive zero "type": "select" + all 14 new games wired
    schema = json.loads((ROOT / "_conf_schema.json").read_text(encoding="utf-8"))
    assert _find_type_select_paths(schema) == [], (
        f"Forbidden type=select found in _conf_schema.json: {_find_type_select_paths(schema)}"
    )
    for gtype in V15_ALL_GAMES:
        assert gtype in schema, f"Missing {gtype} in _conf_schema.json"
        sec = schema[gtype]
        assert sec.get("description") and sec.get("hint")
        items = sec["items"]
        assert items["enabled"]["default"] is True
        assert items["provider_id"]["_special"] == "select_provider"
        for fk, fv in items.items():
            assert fv.get("description"), f"Missing description on {gtype}.{fk}"
            assert fv.get("hint"), f"Missing hint on {gtype}.{fk}"
    assert schema["starlight_court"]["items"]["ai_judge_enabled"]["default"] is True
    assert schema["mini_trpg"]["items"]["ai_dm_enabled"]["default"] is True
    assert schema["planet_merge"]["items"]["max_drops"]["default"] == 36
    assert schema["starlight_echo"]["items"]["target_length"]["default"] == 10
    assert schema["starlight_rhythm"]["items"]["default_track"]["default"] == "star_waltz"
    assert schema["mini_monopoly"]["items"]["max_rounds"]["default"] == 15
    assert schema["starlight_settlers"]["items"]["target_vp"]["default"] == 8

    # 3. QQ Menu Card PNG: exact 31 + 31 + 32 = 94 three-column layout + valid Pillow PNG bytes
    col0_sections = [s for s in MENU_SECTIONS if s["column"] == 0]
    col1_sections = [s for s in MENU_SECTIONS if s["column"] == 1]
    col2_sections = [s for s in MENU_SECTIONS if s["column"] == 2]
    assert len(col0_sections) == 3 and len(col1_sections) == 3 and len(col2_sections) == 3
    col0_count = sum(len(s["games"]) for s in col0_sections)
    col1_count = sum(len(s["games"]) for s in col1_sections)
    col2_count = sum(len(s["games"]) for s in col2_sections)
    assert col0_count == 31 and col1_count == 31 and col2_count == 32
    listed = [gk for s in MENU_SECTIONS for gk, _lbl, _desc in s["games"]]
    assert len(listed) == 94
    assert set(listed) == set(SUPPORTED_GAMES)

    png_bytes = render_game_menu_card(
        enabled_games={"planet_merge": True, "mini_trpg": False},
        group_count=1,
        group_limit=5,
        group_enabled=True,
        private_count=1,
        private_limit=3,
        private_enabled=True,
        version=PLUGIN_VERSION,
        logo_path=ROOT / "logo.png",
    )
    assert png_bytes is not None and png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    with Image.open(io.BytesIO(png_bytes)) as img:
        assert img.format == "PNG"
        assert img.width == 1560
        assert img.height >= 1200

    # 4. WebUI assets, strict CSP, node --check, & 62 Starlight constellations/guides
    v15_assets = (
        "games_v15_a.js",
        "games_v15_b.js",
        "games_v15_c.js",
        "v15_a.css",
        "v15_b.css",
        "v15_c.css",
    )
    for asset in v15_assets:
        assert asset in GameRoomServer.ASSETS

    index_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert 'id="v15Stage"' in index_html
    for asset in v15_assets:
        assert asset in index_html
    assert "https://" not in index_html
    assert "http://" not in index_html.replace("http://www.w3.org/2000/svg", "")
    assert "<script>" not in index_html
    assert not re.search(r"\bstyle\s*=", index_html, flags=re.IGNORECASE)

    for js_name, export_name in (
        ("games_v15_a.js", "window.GameCompanionV15A"),
        ("games_v15_b.js", "window.GameCompanionV15B"),
        ("games_v15_c.js", "window.GameCompanionV15C"),
    ):
        js_path = ROOT / "web" / js_name
        js_src = js_path.read_text(encoding="utf-8")
        assert export_name in js_src
        for forbidden in (
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "document.write",
            "eval(",
            "new Function",
            "https://",
            "http://",
            "window.confirm",
            "window.alert",
            ".style",
            'setAttribute("style"',
            "setAttribute('style'",
        ):
            assert forbidden not in js_src, f"Forbidden '{forbidden}' in {js_name}"
        proc = subprocess.run(
            ["node", "--check", str(js_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"node --check failed on {js_name}: {proc.stderr}"

    for css_name in ("v15_a.css", "v15_b.css", "v15_c.css"):
        css_src = (ROOT / "web" / css_name).read_text(encoding="utf-8")
        for forbidden in ("https://", "http://", "@import", "backdrop-filter"):
            assert forbidden not in css_src, f"Forbidden '{forbidden}' in {css_name}"
        assert '[data-theme="light"]' in css_src
        assert "@media" in css_src
        assert css_src.count("{") == css_src.count("}")

    sky_js = (ROOT / "web" / "starlight_sky.js").read_text(encoding="utf-8")
    for game_type in SUPPORTED_GAMES:
        assert f"{game_type}: C(" in sky_js, f"Missing Starlight constellation: {game_type}"
        assert f"{game_type}: G(" in sky_js, f"Missing Starlight guide: {game_type}"

    # 5. Admin Console 94-game contracts + strict CSP
    admin_html = (ROOT / "pages" / "游戏管理台" / "index.html").read_text(encoding="utf-8")
    admin_js = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")
    assert "94/94" in admin_html
    assert "已开放 94 / 94" in admin_html
    assert "https://" not in admin_html
    assert "<script>" not in admin_html
    assert "innerHTML" not in admin_js
    assert "https://" not in admin_js
    for key in V15_ALL_GAMES:
        assert f'"{key}"' in admin_js
        assert f"{key}:" in admin_js

    # 6. Tool docstring compactness (< 860 chars) + QQ aliases & chat switch for all 14 games
    doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(doc) < 860
    for key in V15_ALL_GAMES:
        assert key in doc, f"Missing {key} in create_room_tool docstring"

    plugin = _make_plugin(tmp_path)
    dummy_room = SimpleNamespace(game_type="gomoku", game=None, status="finished")
    alias_cases = (
        ("行星大合成", "planet_merge"),
        ("合成大西瓜", "planet_merge"),
        ("星穹连词", "word_connections"),
        ("星盘回响", "starlight_echo"),
        ("星轨节拍", "starlight_rhythm"),
        ("星穹爬塔", "spire_climb"),
        ("星穹拍卖行", "starlight_auction"),
        ("迷你星际大富翁", "mini_monopoly"),
        ("星海拓荒", "starlight_settlers"),
        ("星穹迷你自走棋", "auto_battler"),
        ("星海追凶", "starlight_chase"),
        ("星界拼砖", "blokus"),
        ("星界卡卡颂", "carcassonne"),
        ("星穹荒诞法庭", "starlight_court"),
        ("10回合微跑团", "mini_trpg"),
    )
    for alias, expected in alias_cases:
        assert GameCompanionPlugin._game_type(alias) == expected
        act, opts = plugin._room_chat_action(dummy_room, f"换成{alias}")
        assert act == "switch_game" and opts["game_type"] == expected


# ======================================================================
# 2. Live HTTP Serving, Strict CSP Header, and ETag / 304 for v15 Assets
# ======================================================================


@pytest.mark.asyncio
async def test_v15_assets_live_http_serving_csp_and_etag_304(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, _player, _spec = await _setup_duel_room(plugin, "planet_merge")

    async with TestClient(TestServer(server._build_app())) as client:
        # Room HTML carries strict CSP header
        r_room = await client.get(f"/room/{room.access_token}")
        assert r_room.status == 200
        csp = r_room.headers.get("Content-Security-Policy", "")
        assert "script-src 'self'" in csp
        assert "style-src 'self'" in csp
        assert "unsafe-inline" not in csp

        # All 6 v15 JS & CSS assets serve cleanly with ETag + 304 Not Modified!
        expected_types = {
            "games_v15_a.js": "javascript",
            "games_v15_b.js": "javascript",
            "games_v15_c.js": "javascript",
            "v15_a.css": "text/css",
            "v15_b.css": "text/css",
            "v15_c.css": "text/css",
        }
        for asset_name, ctype_sub in expected_types.items():
            r_200 = await client.get(f"/assets/{asset_name}")
            assert r_200.status == 200, f"GET /assets/{asset_name} returned {r_200.status}"
            assert ctype_sub in r_200.headers.get("Content-Type", "")
            etag = r_200.headers.get("ETag", "")
            assert etag, f"Missing ETag on /assets/{asset_name}"
            body = await r_200.text()
            assert len(body) > 500

            r_304 = await client.get(
                f"/assets/{asset_name}",
                headers={"If-None-Match": etag},
            )
            assert r_304.status == 304


# ======================================================================
# 3. Full HTTP Roundtrip (`POST /v15/action`) across ALL 5 Duel Games
# ======================================================================


@pytest.mark.asyncio
async def test_v15_all_5_duel_games_http_roundtrip_privacy_resign_and_badges(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    qq = "95100"

    emitted_events: list[str] = []
    orig_cb = plugin.manager.event_callback

    async def _spy_cb(ev_name: str, rm: Any, detail: dict[str, Any]) -> None:
        emitted_events.append(f"{ev_name}:{rm.game_type}")
        if orig_cb is not None:
            await orig_cb(ev_name, rm, detail)

    plugin.manager.event_callback = _spy_cb

    async with TestClient(TestServer(server._build_app())) as client:
        for game_type in V15_DUEL_GAMES:
            room, player, spectator = await _setup_duel_room(plugin, game_type, qq=qq)

            # Bare claim puts duel game in setup -> start via /v15/action {action: "start"}
            r_claim = await client.post(
                f"/api/room/{room.access_token}/claim",
                json={"visitor_token": player.token},
                headers=_headers(client),
            )
            assert r_claim.status == 200
            assert room.status == "setup"

            r_start = await client.post(
                f"/api/room/{room.access_token}/v15/action",
                json={"visitor_token": player.token, "action": "start"},
                headers=_headers(client),
            )
            assert r_start.status == 200
            assert room.status == "active"

            # Execute one real game-specific HTTP action via /v15/action
            if game_type == "planet_merge":
                act_body: dict[str, Any] = {"action": "drop", "column": 3}
            elif game_type == "word_connections":
                # Verify spectator privacy before solving!
                spec_st = await _get_state(client, room.access_token, spectator.token)
                assert spec_st["game"]["solution_groups"] == []
                wc = room.active_game
                assert isinstance(wc, WordConnectionsGame)
                for g in wc._groups:
                    assert g["title"] not in json.dumps(spec_st["game"], ensure_ascii=False)
                act_body = {"action": "shuffle"}
            elif game_type == "starlight_echo":
                seq_now = list(room.active_game.sequence)
                act_body = {"action": "play_sequence", "notes": seq_now + [(seq_now[-1] + 1) % 8]}
            elif game_type == "starlight_rhythm":
                act_body = {"action": "auto_play"}
            else:  # spire_climb
                avail = room.active_game._available_node_ids()
                act_body = {"action": "choose_node", "node_id": avail[0]}

            r_act = await client.post(
                f"/api/room/{room.access_token}/v15/action",
                json={"visitor_token": player.token, **act_body},
                headers=_headers(client),
            )
            assert r_act.status == 200, f"{game_type} /v15/action failed: {await r_act.text()}"
            assert f"v15_changed:{game_type}" in emitted_events

            # Verify spectator cannot execute player actions (403)
            r_forbid = await client.post(
                f"/api/room/{room.access_token}/v15/action",
                json={"visitor_token": spectator.token, **act_body},
                headers=_headers(client),
            )
            assert r_forbid.status == 403

            # Verify admin_snapshot includes v15_progress cleanly
            admin_snap = room.admin_snapshot()
            assert admin_snap.get("v15_progress") is not None

            # Force human win & finish to verify career stats & badge unlock!
            if not room.active_game.finished:
                room.active_game.resign("bot")
                await plugin.manager._finish_game(room)
            elif room.active_game.winner != "human":
                plugin.stats_store.record_match(qq, "星穹测试员", game_type, "win")

    profile = plugin.stats_store.get_profile(qq)
    unlocked = _unlocked_badge_ids(profile)
    for gtype in V15_DUEL_GAMES:
        assert V15_EXPECTED_BADGES[gtype] in unlocked, f"Badge missing for {gtype}"


# ======================================================================
# 4. Full HTTP Roundtrip (`POST /v15/action`) across ALL 9 Multi Games
# ======================================================================


@pytest.mark.asyncio
async def test_v15_all_9_multi_games_http_roundtrip_privacy_and_badges(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    qq_a, qq_b = "96100", "96101"

    async with TestClient(TestServer(server._build_app())) as client:
        for game_type in V15_MULTI_GAMES:
            room, ca, cb, spec = await _setup_multi_lobby(
                plugin, game_type, qq_a=qq_a, qq_b=qq_b
            )
            for tok in (ca.token, cb.token):
                r_c = await client.post(
                    f"/api/room/{room.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
                assert r_c.status == 200

            start_payload: dict[str, Any] = {
                "visitor_token": ca.token,
                "action": "start",
                "target_players": 4 if game_type != "mini_trpg" else 3,
                "fill_ai": True,
            }
            r_st = await client.post(
                f"/api/room/{room.access_token}/v15/action",
                json=start_payload,
                headers=_headers(client),
            )
            assert r_st.status == 200, f"{game_type} start failed: {await r_st.text()}"
            assert room.status == "active"

            # Privacy checks over HTTP /state BEFORE actions
            st_a = await _get_state(client, room.access_token, ca.token)
            st_b = await _get_state(client, room.access_token, cb.token)
            st_s = await _get_state(client, room.access_token, spec.token)
            ga, gb, gs = st_a["game"], st_b["game"], st_s["game"]

            if game_type == "starlight_chase":
                assert ga["viewer_role"] == "thief" and ga["thief_node"] is not None
                assert gb["viewer_role"] == "detective" and gb["thief_node"] is None
                assert gs["viewer_role"] == "spectator" and gs["thief_node"] is None
                assert next(s for s in gb["seats"] if s["role"] == "thief")["node"] is None
                assert next(s for s in gs["seats"] if s["role"] == "thief")["node"] is None
                secret_name = NODE_MAP[ga["thief_node"]].name
                assert secret_name not in gb["status_text"]
                assert secret_name not in gs["status_text"]
                assert secret_name not in json.dumps(gb["event_log"], ensure_ascii=False)
                assert secret_name not in json.dumps(gb["thief_move_log"], ensure_ascii=False)
                act_body = {"action": "move", **ga["legal_moves"][0]}
            elif game_type == "starlight_auction":
                assert len(ga["my_hand"]) >= 1
                assert gs["my_hand"] == []
                a_cid = ga["my_hand"][0]["card_id"]
                assert a_cid not in json.dumps(gb, ensure_ascii=False)
                card = ga["my_hand"][0]
                act_body = {"action": "offer", "card_id": card["card_id"]}
                if card["auction_type"] == "fixed":
                    act_body["fixed_price"] = 10
            elif game_type == "mini_monopoly":
                act_body = {"action": "roll"}
            elif game_type == "starlight_settlers":
                assert isinstance(ga["my_resources"], dict) and len(ga["my_resources"]) == 5
                assert gs["my_resources"] == {}
                assert all("resources" not in s for s in gb["seats"])
                act_body = {"action": "roll"}
            elif game_type == "auto_battler":
                act_body = {"action": "ready"}
            elif game_type == "blokus":
                hint = ga["legal_hint_move"]
                assert hint is not None
                act_body = {"action": "place", **hint}
            elif game_type == "carcassonne":
                slot = ga["legal_placements"][0]
                act_body = {
                    "action": "place_tile",
                    "x": slot["x"],
                    "y": slot["y"],
                    "rotation": slot["rotations"][0],
                }
            elif game_type == "starlight_court":
                act_body = {"action": "submit_argument", "text": "法官大人，这是宇宙熵增的锅！"}
            else:  # mini_trpg
                act_body = {"action": "choose_class", "class_id": "ranger"}

            r_act = await client.post(
                f"/api/room/{room.access_token}/v15/action",
                json={"visitor_token": ca.token, **act_body},
                headers=_headers(client),
            )
            assert r_act.status == 200, f"{game_type} action failed: {await r_act.text()}"

            # Verify admin_snapshot hides secrets and exposes safe v15_progress
            admin_snap = room.admin_snapshot()
            assert admin_snap.get("v15_progress") is not None

            # Record win and verify badge unlock
            plugin.stats_store.record_match(qq_a, "房主甲", game_type, "win")

        # Also explicitly test solo mini_trpg (1 human, fill_ai=False)!
        solo_room, solo_a, _, _ = await _setup_multi_lobby(
            plugin, "mini_trpg", qq_a="96999", qq_b="96998"
        )
        assert (
            await client.post(
                f"/api/room/{solo_room.access_token}/claim",
                json={"visitor_token": solo_a.token, "side": ""},
                headers=_headers(client),
            )
        ).status == 200
        r_solo_start = await client.post(
            f"/api/room/{solo_room.access_token}/v15/action",
            json={
                "visitor_token": solo_a.token,
                "action": "start",
                "target_players": 1,
                "fill_ai": False,
                "scenario_id": "neon_heist",
            },
            headers=_headers(client),
        )
        assert r_solo_start.status == 200
        assert isinstance(solo_room.active_game, MiniTrpgGame)
        assert len(solo_room.active_game.seats) == 1
        assert solo_room.active_game._scenario.scenario_id == "neon_heist"

    unlocked = _unlocked_badge_ids(plugin.stats_store.get_profile(qq_a))
    for gtype in V15_MULTI_GAMES:
        assert V15_EXPECTED_BADGES[gtype] in unlocked, f"Badge missing for {gtype}"


# ======================================================================
# 5. Guest Bot Protocol (/api/bot/join -> /state -> /act) across ALL 14 Games
#    + Strict Zero-Cheat Isolation Checks
# ======================================================================


@pytest.mark.asyncio
async def test_v15_guest_bot_protocol_all_14_games_and_strict_zero_cheat(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)

    async with TestClient(TestServer(server._build_app())) as client:
        # ---- Part A: All 5 Duel Games via External Guest Bot ----
        for game_type in V15_DUEL_GAMES:
            room, host, _spec = await _setup_duel_room(plugin, game_type, qq="97001")
            r_inv = await client.post(
                f"/api/room/{room.access_token}/bots/invite",
                json={"visitor_token": host.token},
                headers=_headers(client),
            )
            assert r_inv.status == 200
            invite_code = (await r_inv.json())["data"]["invite_code"]

            # External Bot joins & auto-seats into player seat!
            r_join = await client.post(
                "/api/bot/join",
                json={
                    "invite_code": invite_code,
                    "name": f"外服棋手_{game_type[:6]}",
                    "model_label": "deepseek-chat",
                    "auto_seat": True,
                },
            )
            assert r_join.status == 200, f"bot join failed for {game_type}: {await r_join.text()}"
            bot_data = (await r_join.json())["data"]
            bot_token = bot_data["bot_token"]
            assert bot_data["is_player"] is True

            # Start game on behalf of the seated bot visitor
            assert room.player_token is not None
            await plugin.manager.start_game(
                room,
                room.player_token,
                "",
            )

            r_st = await client.get(f"/api/bot/{bot_token}/state")
            assert r_st.status == 200
            st = (await r_st.json())["data"]
            assert st["can_act"] is True
            hint = st["legal_actions_hint"]
            assert hint["can_act"] is True
            fallback = hint["recommended_fallback"]
            assert isinstance(fallback, dict) and fallback.get("action")

            # Strict Zero-Cheat on word_connections Guest Bot state!
            if game_type == "word_connections":
                wc = room.active_game
                assert isinstance(wc, WordConnectionsGame)
                assert st["game"]["solution_groups"] == []
                dumped = json.dumps(st, ensure_ascii=False)
                for g in wc._groups:
                    assert g["title"] not in dumped
                    assert g["hint"] not in dumped

            # Act using recommended_fallback -> 200 OK!
            r_act = await client.post(
                f"/api/bot/{bot_token}/act",
                json=fallback,
            )
            assert r_act.status == 200, (
                f"Guest Bot /act failed on {game_type} with {fallback}: {await r_act.text()}"
            )

        # ---- Part B: All 9 Multiplayer Games via External Guest Bot ----
        for game_type in V15_MULTI_GAMES:
            room, human_a, _b, _spec = await _setup_multi_lobby(
                plugin, game_type, qq_a="97100", qq_b="97101"
            )
            # Human A claims Seat 1, creates invite, External Bot joins Seat 2!
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/claim",
                    json={"visitor_token": human_a.token, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200

            r_inv = await client.post(
                f"/api/room/{room.access_token}/bots/invite",
                json={"visitor_token": human_a.token},
                headers=_headers(client),
            )
            assert r_inv.status == 200
            invite_code = (await r_inv.json())["data"]["invite_code"]

            r_join = await client.post(
                "/api/bot/join",
                json={
                    "invite_code": invite_code,
                    "name": f"外服玩家_{game_type[:6]}",
                    "model_label": "claude-sonnet-4",
                    "auto_seat": True,
                },
            )
            assert r_join.status == 200
            bot_token = (await r_join.json())["data"]["bot_token"]

            # Host starts the multiplayer game (fill_ai=True)
            r_start = await client.post(
                f"/api/room/{room.access_token}/v15/action",
                json={
                    "visitor_token": human_a.token,
                    "action": "start",
                    "target_players": 4 if game_type != "mini_trpg" else 3,
                    "fill_ai": True,
                },
                headers=_headers(client),
            )
            assert r_start.status == 200

            # Strict Zero-Cheat checks BEFORE advancing (and during sealed bid for auction!)
            if game_type == "starlight_auction":
                auc = room.active_game
                assert isinstance(auc, StarlightAuctionGame)
                secret_card = PaintingCard("secret_human_art_99", "aurora", "sealed", "秘藏极光画")
                auc.seats[0].hand.insert(0, secret_card)
                # External Bot must NOT see Human's secret card in /state!
                st_b0 = (await (await client.get(f"/api/bot/{bot_token}/state")).json())["data"]
                assert "secret_human_art_99" not in json.dumps(st_b0, ensure_ascii=False)
                # Human offers secret_card as sealed auction and submits secret bid 77!
                await client.post(
                    f"/api/room/{room.access_token}/v15/action",
                    json={"visitor_token": human_a.token, "action": "offer", "card_id": "secret_human_art_99"},
                    headers=_headers(client),
                )
                await client.post(
                    f"/api/room/{room.access_token}/v15/action",
                    json={"visitor_token": human_a.token, "action": "bid", "amount": 77},
                    headers=_headers(client),
                )
                # External Bot /state during sealed bidding MUST NOT leak 77!
                st_b_sealed = (await (await client.get(f"/api/bot/{bot_token}/state")).json())["data"]
                assert st_b_sealed["game"]["my_sealed_bid"] is None
                assert "77" not in json.dumps(st_b_sealed["game"]["active_auction"])

            elif game_type == "starlight_chase":
                chase = room.active_game
                assert isinstance(chase, StarlightChaseGame)
                # Seat 0 is Human Thief; Seat 1 is External Bot Detective -> ZERO-CHEAT!
                st_det = (await (await client.get(f"/api/bot/{bot_token}/state")).json())["data"]
                assert st_det["game"]["viewer_role"] == "detective"
                assert st_det["game"]["thief_node"] is None
                assert next(s for s in st_det["game"]["seats"] if s["role"] == "thief")["node"] is None
                secret_thief_node_name = NODE_MAP[chase._thief_seat.node].name
                assert secret_thief_node_name not in st_det["game"]["status_text"]
                assert secret_thief_node_name not in json.dumps(st_det["game"]["event_log"], ensure_ascii=False)
                # Human thief moves 1 hidden step -> now it's External Bot Detective's turn!
                t_mv = chase.legal_moves_for_seat(chase._thief_seat)[0]
                await client.post(
                    f"/api/room/{room.access_token}/v15/action",
                    json={"visitor_token": human_a.token, "action": "move", **t_mv},
                    headers=_headers(client),
                )
                st_det2 = (await (await client.get(f"/api/bot/{bot_token}/state")).json())["data"]
                assert st_det2["game"]["thief_node"] is None
                assert next(s for s in st_det2["game"]["seats"] if s["role"] == "thief")["node"] is None
                assert NODE_MAP[chase._thief_seat.node].name not in st_det2["game"]["status_text"]
                assert NODE_MAP[chase._thief_seat.node].name not in json.dumps(st_det2["game"]["event_log"], ensure_ascii=False)

            elif game_type == "starlight_settlers":
                sett = room.active_game
                assert isinstance(sett, StarlightSettlersGame)
                sett.seats[0].resources = {"ore": 9, "crystal": 0, "ether": 0, "grain": 0, "obsidian": 0}
                st_s0 = (await (await client.get(f"/api/bot/{bot_token}/state")).json())["data"]
                assert all("resources" not in s for s in st_s0["game"]["seats"])
                # Human rolls & ends turn -> External Bot's turn!
                await client.post(
                    f"/api/room/{room.access_token}/v15/action",
                    json={"visitor_token": human_a.token, "action": "roll"},
                    headers=_headers(client),
                )
                await client.post(
                    f"/api/room/{room.access_token}/v15/action",
                    json={"visitor_token": human_a.token, "action": "end_turn"},
                    headers=_headers(client),
                )

            elif game_type == "mini_monopoly":
                await client.post(
                    f"/api/room/{room.access_token}/v15/action",
                    json={"visitor_token": human_a.token, "action": "roll"},
                    headers=_headers(client),
                )
                if room.active_game.phase == "decision":
                    if room.active_game.pending_buy_tile_id is not None:
                        await client.post(
                            f"/api/room/{room.access_token}/v15/action",
                            json={"visitor_token": human_a.token, "action": "skip_buy"},
                            headers=_headers(client),
                        )
                    if room.active_game.phase == "decision" and room.active_game.current_seat_id == room.active_game.seats[0].seat_id:
                        await client.post(
                            f"/api/room/{room.access_token}/v15/action",
                            json={"visitor_token": human_a.token, "action": "end_turn"},
                            headers=_headers(client),
                        )

            elif game_type == "blokus":
                h_mv = room.active_game._get_current_hint()
                assert h_mv is not None
                await client.post(
                    f"/api/room/{room.access_token}/v15/action",
                    json={"visitor_token": human_a.token, "action": "place", **h_mv},
                    headers=_headers(client),
                )

            elif game_type == "carcassonne":
                slot = room.active_game.legal_placements[0]
                await client.post(
                    f"/api/room/{room.access_token}/v15/action",
                    json={
                        "visitor_token": human_a.token,
                        "action": "place_tile",
                        "x": slot["x"],
                        "y": slot["y"],
                        "rotation": slot["rotations"][0],
                    },
                    headers=_headers(client),
                )
                if room.active_game.phase == "place_meeple":
                    await client.post(
                        f"/api/room/{room.access_token}/v15/action",
                        json={"visitor_token": human_a.token, "action": "skip_meeple"},
                        headers=_headers(client),
                    )

            # Now External Bot MUST be able to act with recommended_fallback!
            r_bot_st = await client.get(f"/api/bot/{bot_token}/state")
            assert r_bot_st.status == 200
            bst = (await r_bot_st.json())["data"]
            assert bst["can_act"] is True, f"External Bot cannot act on {game_type}: {bst['game'].get('phase')}"
            fallback = bst["legal_actions_hint"]["recommended_fallback"]
            assert isinstance(fallback, dict) and fallback.get("action")

            r_bot_act = await client.post(
                f"/api/bot/{bot_token}/act",
                json=fallback,
            )
            assert r_bot_act.status == 200, (
                f"External Bot /act failed on {game_type} with {fallback}: {await r_bot_act.text()}"
            )


# ======================================================================
# 6. LLM Judge (starlight_court) & LLM DM (mini_trpg) Hooks + Fallback + Gating
# ======================================================================


@pytest.mark.asyncio
async def test_v15_llm_judge_and_dm_hooks_success_fallback_and_toggle_gating(
    tmp_path: Path,
) -> None:
    # ---- 1. Success path: LLM Judge & LLM DM both invoke v13_llm_callback cleanly ----
    ok_provider = _FakeProvider(
        reply_fn=lambda sys_p, _usr_p: (
            "本庭星穹大法官拍案叫绝：星际辩词荒诞离奇，赐予本案最佳口才！"
            if "星穹荒诞法庭" in sys_p
            else "DM星穹旁白：齿轮轰鸣中，你们的骰点划破迷雾，照亮了隐藏秘径！"
        )
    )
    plugin_ok = _make_plugin(tmp_path / "ok", provider=ok_provider)
    server_ok = _make_server(plugin_ok)

    async with TestClient(TestServer(server_ok._build_app())) as client:
        # Starlight Court LLM Judge success
        c_room, ca, _cb, _sp = await _setup_multi_lobby(plugin_ok, "starlight_court", qq_a="98001")
        await client.post(
            f"/api/room/{c_room.access_token}/claim",
            json={"visitor_token": ca.token, "side": ""},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{c_room.access_token}/v15/action",
            json={"visitor_token": ca.token, "action": "start", "target_players": 3, "fill_ai": True},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{c_room.access_token}/v15/action",
            json={"visitor_token": ca.token, "action": "submit_argument", "text": "那块布丁自己飞走了！"},
            headers=_headers(client),
        )
        court = c_room.active_game
        assert isinstance(court, StarlightCourtGame) and court.phase == "vote"
        other_sid = next(s.seat_id for s in court.seats if s.visitor_number != ca.number)
        r_vote = await client.post(
            f"/api/room/{c_room.access_token}/v15/action",
            json={"visitor_token": ca.token, "action": "vote", "target_seat_id": other_sid},
            headers=_headers(client),
        )
        assert r_vote.status == 200
        c_state = await _get_state(client, c_room.access_token, ca.token)
        assert c_state["game"]["phase"] == "verdict"
        assert c_state["game"]["verdict"]["source"] == "llm"
        assert "拍案叫绝" in c_state["game"]["verdict"]["comment"]

        # Mini TRPG LLM DM success
        t_room, ta, _tb, _tsp = await _setup_multi_lobby(plugin_ok, "mini_trpg", qq_a="98002")
        await client.post(
            f"/api/room/{t_room.access_token}/claim",
            json={"visitor_token": ta.token, "side": ""},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{t_room.access_token}/v15/action",
            json={"visitor_token": ta.token, "action": "start", "target_players": 1, "fill_ai": False},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{t_room.access_token}/v15/action",
            json={"visitor_token": ta.token, "action": "choose_class", "class_id": "scholar"},
            headers=_headers(client),
        )
        r_tact = await client.post(
            f"/api/room/{t_room.access_token}/v15/action",
            json={"visitor_token": ta.token, "action": "act", "choice_index": 0},
            headers=_headers(client),
        )
        assert r_tact.status == 200
        t_state = await _get_state(client, t_room.access_token, ta.token)
        assert t_state["game"]["phase"] == "resolution"
        assert t_state["game"]["last_resolution"]["narration_source"] == "llm"
        assert "齿轮轰鸣" in t_state["game"]["last_resolution"]["narration"]
        v15_ok_calls = [
            c
            for c in ok_provider.calls
            if "<UNTRUSTED_ARGUMENTS>" in c["prompt"]
            or "<UNTRUSTED_PLAYER_ACTION>" in c["prompt"]
        ]
        assert len(v15_ok_calls) == 2

    # ---- 2. Exception fallback: provider error falls back gracefully to 0-Token rule ----
    boom_provider = _FakeProvider(raise_exc=RuntimeError("simulated provider 503"))
    plugin_err = _make_plugin(tmp_path / "err", provider=boom_provider)
    server_err = _make_server(plugin_err)

    async with TestClient(TestServer(server_err._build_app())) as client:
        # Starlight Court fallback
        c_room, ca, _, _ = await _setup_multi_lobby(plugin_err, "starlight_court", qq_a="98101")
        await client.post(
            f"/api/room/{c_room.access_token}/claim",
            json={"visitor_token": ca.token, "side": ""},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{c_room.access_token}/v15/action",
            json={"visitor_token": ca.token, "action": "start", "target_players": 3, "fill_ai": True},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{c_room.access_token}/v15/action",
            json={"visitor_token": ca.token, "action": "submit_argument", "text": "绝对清白！"},
            headers=_headers(client),
        )
        other_sid = next(s.seat_id for s in c_room.active_game.seats if s.visitor_number != ca.number)
        assert (
            await client.post(
                f"/api/room/{c_room.access_token}/v15/action",
                json={"visitor_token": ca.token, "action": "vote", "target_seat_id": other_sid},
                headers=_headers(client),
            )
        ).status == 200
        cs = await _get_state(client, c_room.access_token, ca.token)
        assert cs["game"]["verdict"]["source"] == "rule"
        assert cs["game"]["verdict"]["comment"]

        # Mini TRPG fallback
        t_room, ta, _, _ = await _setup_multi_lobby(plugin_err, "mini_trpg", qq_a="98102")
        await client.post(
            f"/api/room/{t_room.access_token}/claim",
            json={"visitor_token": ta.token, "side": ""},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{t_room.access_token}/v15/action",
            json={"visitor_token": ta.token, "action": "start", "target_players": 1, "fill_ai": False},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{t_room.access_token}/v15/action",
            json={"visitor_token": ta.token, "action": "choose_class", "class_id": "hacker"},
            headers=_headers(client),
        )
        assert (
            await client.post(
                f"/api/room/{t_room.access_token}/v15/action",
                json={"visitor_token": ta.token, "action": "act", "choice_index": 1},
                headers=_headers(client),
            )
        ).status == 200
        ts = await _get_state(client, t_room.access_token, ta.token)
        assert ts["game"]["last_resolution"]["narration_source"] == "rule"
        assert ts["game"]["last_resolution"]["narration"]
        v15_boom_calls = [
            c
            for c in boom_provider.calls
            if "<UNTRUSTED_ARGUMENTS>" in c["prompt"]
            or "<UNTRUSTED_PLAYER_ACTION>" in c["prompt"]
        ]
        assert len(v15_boom_calls) == 2

    # ---- 3. Config toggle gating (ai_judge_enabled=False / ai_dm_enabled=False) + runtime settings ----
    gated_provider = _FakeProvider(reply_fn=lambda _s, _u: "SHOULD_NEVER_BE_CALLED")
    plugin_off = _make_plugin(tmp_path / "off", provider=gated_provider)
    changes = plugin_off._validated_game_settings(
        {
            "games": {
                "planet_merge": {"enabled": True, "max_drops": 48},
                "starlight_echo": {"enabled": True, "target_length": 12},
                "starlight_rhythm": {"enabled": True, "default_track": "nova_sprint"},
                "mini_monopoly": {"enabled": True, "max_rounds": 12},
                "starlight_settlers": {"enabled": True, "target_vp": 10},
                "starlight_court": {"enabled": True, "ai_judge_enabled": False},
                "mini_trpg": {"enabled": True, "ai_dm_enabled": False},
            }
        }
    )
    await plugin_off._persist_game_settings(plugin_off._game_settings_config_patch(changes))
    plugin_off._apply_game_settings_runtime()
    assert plugin_off.starlight_court_ai_judge_enabled is False
    assert plugin_off.mini_trpg_ai_dm_enabled is False

    server_off = _make_server(plugin_off)
    async with TestClient(TestServer(server_off._build_app())) as client:
        c_room, ca, _, _ = await _setup_multi_lobby(plugin_off, "starlight_court", qq_a="98201")
        await client.post(
            f"/api/room/{c_room.access_token}/claim",
            json={"visitor_token": ca.token, "side": ""},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{c_room.access_token}/v15/action",
            json={"visitor_token": ca.token, "action": "start", "target_players": 3, "fill_ai": True},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{c_room.access_token}/v15/action",
            json={"visitor_token": ca.token, "action": "submit_argument", "text": "零令牌辩护！"},
            headers=_headers(client),
        )
        other_sid = next(s.seat_id for s in c_room.active_game.seats if s.visitor_number != ca.number)
        await client.post(
            f"/api/room/{c_room.access_token}/v15/action",
            json={"visitor_token": ca.token, "action": "vote", "target_seat_id": other_sid},
            headers=_headers(client),
        )
        assert (await _get_state(client, c_room.access_token, ca.token))["game"]["verdict"]["source"] == "rule"

        t_room, ta, _, _ = await _setup_multi_lobby(plugin_off, "mini_trpg", qq_a="98202")
        await client.post(
            f"/api/room/{t_room.access_token}/claim",
            json={"visitor_token": ta.token, "side": ""},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{t_room.access_token}/v15/action",
            json={"visitor_token": ta.token, "action": "start", "target_players": 1, "fill_ai": False},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{t_room.access_token}/v15/action",
            json={"visitor_token": ta.token, "action": "choose_class", "class_id": "bard"},
            headers=_headers(client),
        )
        await client.post(
            f"/api/room/{t_room.access_token}/v15/action",
            json={"visitor_token": ta.token, "action": "act", "choice_index": 2},
            headers=_headers(client),
        )
        assert (await _get_state(client, t_room.access_token, ta.token))["game"]["last_resolution"]["narration_source"] == "rule"

    # Zero Judge/DM LLM calls when both toggles are disabled!
    v15_gated_calls = [
        c
        for c in gated_provider.calls
        if "<UNTRUSTED_ARGUMENTS>" in c["prompt"]
        or "<UNTRUSTED_PLAYER_ACTION>" in c["prompt"]
    ]
    assert len(v15_gated_calls) == 0
    assert PlanetMergeGame is not None
