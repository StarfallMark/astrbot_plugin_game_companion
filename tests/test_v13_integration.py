from __future__ import annotations

import asyncio
import inspect
import io
import json
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from PIL import Image

from astrbot_plugin_game_companion.card_renderer import (
    MENU_SECTIONS,
    render_game_menu_card,
)
from astrbot_plugin_game_companion.chess_game import ChessGame
from astrbot_plugin_game_companion.custom_board import CustomBoardStore
from astrbot_plugin_game_companion.da_vinci_code import DaVinciCodeGame
from astrbot_plugin_game_companion.doudizhu import DoudizhuGame
from astrbot_plugin_game_companion.exploding_kittens import (
    EKCard,
    ExplodingKittensGame,
)
from astrbot_plugin_game_companion.game_2048 import Game2048
from astrbot_plugin_game_companion.go_game import GoGame
from astrbot_plugin_game_companion.hive_game import HiveGame
from astrbot_plugin_game_companion.love_letter import LoveLetterCard, LoveLetterGame
from astrbot_plugin_game_companion.mahjong import MahjongGame
from astrbot_plugin_game_companion.main import GAME_CATALOG, GameCompanionPlugin
from astrbot_plugin_game_companion.micro_mystery import (
    MYSTERY_CASES,
    MicroMysteryGame,
)
from astrbot_plugin_game_companion.room_manager import (
    SUPPORTED_GAMES,
    V13_ALL_GAMES,
    V13_DUEL_GAMES,
    V13_MULTI_GAMES,
    RoomManager,
)
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.splendor import SplendorGame
from astrbot_plugin_game_companion.stats_store import (
    ALL_GAME_TYPES,
    BADGE_DEFINITIONS,
    GAME_LABELS,
    V13_GAME_TYPES,
    PlayerStatsStore,
)
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareStore
from astrbot_plugin_game_companion.wavelength import WavelengthGame

ROOT = Path(__file__).resolve().parents[1]


class _FakeProvider:
    def __init__(self, reply_fn=None, *, raise_exc: Exception | None = None) -> None:
        self.reply_fn = reply_fn
        self.raise_exc = raise_exc
        self.calls: list[dict[str, str]] = []

    async def text_chat(self, *, prompt: str, system_prompt: str = "", **_kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        if self.raise_exc is not None:
            raise self.raise_exc
        if callable(self.reply_fn):
            text = self.reply_fn(system_prompt, prompt)
        else:
            text = ""
        return SimpleNamespace(completion_text=text)


def _make_plugin(
    tmp_path: Path,
    *,
    provider: _FakeProvider | None = None,
    micro_mystery_ai_interrogation: bool = True,
) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: provider,
        get_provider_by_id=lambda _pid: None,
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
    plugin.stats_store = PlayerStatsStore(tmp_path / "player_stats.json")
    plugin.custom_board_store = CustomBoardStore(tmp_path / "custom_boards.json")
    plugin.truth_or_dare_store = TruthOrDareStore(tmp_path / "custom_tod_decks.json")
    plugin._background_tasks = set()
    plugin._party_speech_inflight = set()
    plugin._companion_round_event_tasks = {}
    plugin._recent_private_game_results = {}
    plugin._settings_lock = asyncio.Lock()
    plugin.quick_tunnel = SimpleNamespace(url="", running=False, ready=False)
    plugin.xiangqi_engine = SimpleNamespace(
        allow_download=True, auto_download=False, ensure_ready=AsyncMock()
    )
    plugin.enabled_games = {g: True for g in SUPPORTED_GAMES}
    plugin.manager = RoomManager(
        max_private_rooms=40,
        max_group_rooms=40,
        enabled_games=plugin.enabled_games,
        event_callback=plugin._on_room_event,
        v13_llm_callback=plugin._call_v13_llm,
        micro_mystery_ai_interrogation=micro_mystery_ai_interrogation,
    )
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


def _unlocked_badge_ids(profile: dict[str, object]) -> set[str]:
    badges = profile.get("badges") or []
    return {
        str(b["id"])
        for b in badges
        if isinstance(b, dict) and b.get("unlocked")
    }


async def _get_state(
    client: TestClient, access_token: str, visitor_token: str
) -> dict[str, object]:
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
    qq: str = "91001",
    bot_name: str = "星穹执弈者",
):
    room = await plugin.manager.create_room(
        source="private",
        session_id=f"aiocqhttp:private:{qq}:{game_type}",
        platform="aiocqhttp",
        group_id="",
        creator_qq=qq,
        creator_name="弈客甲",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
        bot_name=bot_name,
    )
    player = await plugin.manager.join(room)
    spectator = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq=qq,
        display_name="弈客甲",
    )
    return room, player, spectator


async def _setup_multi_lobby(
    plugin: GameCompanionPlugin,
    game_type: str,
    *,
    qq_a: str = "92001",
    qq_b: str = "92002",
    bot_name: str = "星铃",
):
    room = await plugin.manager.create_room(
        source="group",
        session_id=f"aiocqhttp:group:v13_{game_type}",
        platform="aiocqhttp",
        group_id="990013",
        creator_qq=qq_a,
        creator_name="房主甲",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
        bot_name=bot_name,
    )
    client_a = await plugin.manager.join(room)
    client_b = await plugin.manager.join(room)
    spectator = await plugin.manager.join(room)
    late_joiner = await plugin.manager.join(room)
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
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=late_joiner.binding_token,
        qq="92099",
        display_name="迟到丙",
    )
    return room, client_a, client_b, spectator, late_joiner


# ======================================================================
# 1. Static / Registry / Schema / QQ Menu Card / Starlight / Admin Contracts
# ======================================================================


def test_v13_48_game_registry_schema_stats_qq_card_starlight_and_admin_contracts(
    tmp_path: Path,
) -> None:
    # 1. Core counts: 48 games / 53 badges / 12 new games (4 duel + 8 multi)
    assert V13_DUEL_GAMES == ("chess", "go", "hive", "game_2048")
    assert V13_MULTI_GAMES == (
        "doudizhu",
        "mahjong",
        "splendor",
        "love_letter",
        "da_vinci_code",
        "exploding_kittens",
        "wavelength",
        "micro_mystery",
    )
    assert V13_ALL_GAMES == (*V13_DUEL_GAMES, *V13_MULTI_GAMES)
    assert V13_GAME_TYPES == V13_ALL_GAMES
    assert len(SUPPORTED_GAMES) == 94
    assert len(set(SUPPORTED_GAMES)) == 94
    assert len(GAME_CATALOG) == 94
    assert {item["game_type"] for item in GAME_CATALOG} == set(SUPPORTED_GAMES)
    assert len(ALL_GAME_TYPES) == 94
    assert set(GAME_LABELS) == set(SUPPORTED_GAMES)
    assert len(BADGE_DEFINITIONS) == 67

    # 2. _conf_schema.json: all 48 games present, zero "type": "select"
    schema = json.loads((ROOT / "_conf_schema.json").read_text(encoding="utf-8"))
    for section_key, section in schema.items():
        assert section.get("type") != "select", f"Forbidden type=select in {section_key}"
        for field_key, field in (section.get("items") or {}).items():
            assert field.get("type") != "select", (
                f"Forbidden type=select in {section_key}.{field_key}"
            )
    for gtype in SUPPORTED_GAMES:
        assert gtype in schema, f"Missing {gtype} in _conf_schema.json"
        items = schema[gtype]["items"]
        assert items["enabled"]["default"] is True
        assert items["provider_id"]["_special"] == "select_provider"
    assert schema["go"]["items"]["board_size"]["options"] == ["9", "13"]
    assert schema["mahjong"]["items"]["default_players"]["default"] == 2
    assert schema["wavelength"]["items"]["target_score"]["default"] == 10
    assert schema["micro_mystery"]["items"]["ai_interrogation"]["default"] is True

    # 3. 94-game QQ Menu PNG card rendering & balanced 31+31+32 sections
    left_count = sum(len(s["games"]) for s in MENU_SECTIONS if s["column"] == 0)
    mid_count = sum(len(s["games"]) for s in MENU_SECTIONS if s["column"] == 1)
    right_count = sum(len(s["games"]) for s in MENU_SECTIONS if s["column"] == 2)
    assert left_count == 31 and mid_count == 31 and right_count == 32
    listed = [gk for s in MENU_SECTIONS for gk, _lbl, _desc in s["games"]]
    assert set(listed) == set(SUPPORTED_GAMES)

    png_bytes = render_game_menu_card(
        enabled_games={"chess": True, "micro_mystery": False},
        group_count=2,
        group_limit=5,
        group_enabled=True,
        private_count=1,
        private_limit=3,
        private_enabled=True,
        version="0.13.0",
        logo_path=ROOT / "logo.png",
    )
    assert png_bytes is not None and png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    with Image.open(io.BytesIO(png_bytes)) as img:
        assert img.format == "PNG"
        assert img.width == 1560
        assert img.height >= 1000

    # 4. WebUI + Starlight 48 constellations / 48 guides + v13 assets & strict CSP
    for asset in ("games_v13_a.js", "games_v13_b.js", "v13_a.css", "v13_b.css"):
        assert asset in GameRoomServer.ASSETS

    index_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert 'id="v13Stage"' in index_html
    for asset in ("games_v13_a.js", "games_v13_b.js", "v13_a.css", "v13_b.css"):
        assert asset in index_html
    assert "https://" not in index_html
    assert "<script>" not in index_html
    assert not re.search(r"\bstyle\s*=", index_html, flags=re.IGNORECASE)

    for js_name, export_name in (
        ("games_v13_a.js", "window.GameCompanionV13A"),
        ("games_v13_b.js", "window.GameCompanionV13B"),
    ):
        js_path = ROOT / "web" / js_name
        js_src = js_path.read_text(encoding="utf-8")
        assert export_name in js_src
        assert "https://" not in js_src
        assert "window.confirm" not in js_src
        assert ".style" not in js_src
        assert 'setAttribute("style"' not in js_src
        # Syntax check via node --check
        proc = subprocess.run(
            ["node", "--check", str(js_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"node --check failed on {js_name}: {proc.stderr}"

    for css_name in ("v13_a.css", "v13_b.css"):
        css_src = (ROOT / "web" / css_name).read_text(encoding="utf-8")
        assert "https://" not in css_src
        assert "backdrop-filter" not in css_src
        assert '[data-theme="light"]' in css_src
        assert "@media" in css_src
        assert css_src.count("{") == css_src.count("}")

    sky_js = (ROOT / "web" / "starlight_sky.js").read_text(encoding="utf-8")
    for game_type in SUPPORTED_GAMES:
        assert f"{game_type}: C(" in sky_js, f"Missing Starlight constellation: {game_type}"
        assert f"{game_type}: G(" in sky_js, f"Missing Starlight gameplay guide: {game_type}"

    # 5. Admin Console 94-game contracts
    admin_html = (ROOT / "pages" / "游戏管理台" / "index.html").read_text(encoding="utf-8")
    admin_js = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")
    assert "94/94" in admin_html
    assert "已开放 94 / 94" in admin_html
    assert "https://" not in admin_html
    assert "<script>" not in admin_html
    for key, label in (
        ("chess", "国际象棋"),
        ("go", "迷你围棋"),
        ("hive", "昆虫棋"),
        ("game_2048", "星穹2048"),
        ("doudizhu", "斗地主"),
        ("mahjong", "星穹麻将"),
        ("splendor", "璀璨宝石"),
        ("love_letter", "星穹密信"),
        ("da_vinci_code", "达芬奇密码"),
        ("exploding_kittens", "超新星炸弹猫"),
        ("wavelength", "星盘波长"),
        ("micro_mystery", "迷你搜证推理"),
    ):
        assert f'["{key}", "{label}"]' in admin_js
        assert f'{key}: {{ label: "{label}"' in admin_js

    # 6. Tool docstring compactness + QQ aliases & chat switching for all 12 games
    doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(doc) < 860
    for key in V13_ALL_GAMES:
        assert key in doc

    plugin = _make_plugin(tmp_path)
    dummy_room = SimpleNamespace(game_type="gomoku", game=None, status="finished")
    alias_cases = (
        ("国际象棋", "chess"),
        ("国象", "chess"),
        ("chess", "chess"),
        ("迷你围棋", "go"),
        ("围棋", "go"),
        ("昆虫棋", "hive"),
        ("hive", "hive"),
        ("星穹2048", "game_2048"),
        ("2048", "game_2048"),
        ("斗地主", "doudizhu"),
        ("doudizhu", "doudizhu"),
        ("星穹麻将", "mahjong"),
        ("麻将", "mahjong"),
        ("璀璨宝石", "splendor"),
        ("splendor", "splendor"),
        ("星穹密信", "love_letter"),
        ("情书", "love_letter"),
        ("达芬奇密码", "da_vinci_code"),
        ("超新星炸弹猫", "exploding_kittens"),
        ("炸弹猫", "exploding_kittens"),
        ("星盘波长", "wavelength"),
        ("波长", "wavelength"),
        ("迷你搜证推理", "micro_mystery"),
        ("搜证推理", "micro_mystery"),
    )
    for alias, expected in alias_cases:
        assert GameCompanionPlugin._game_type(alias) == expected
        act, opts = plugin._room_chat_action(dummy_room, f"换成{alias}")
        assert act == "switch_game" and opts["game_type"] == expected, alias


@pytest.mark.asyncio
async def test_v13_admin_settings_runtime_round_trip(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    snap = plugin._game_settings_snapshot()
    assert len(snap["games"]) == 94

    changes = plugin._validated_game_settings(
        {
            "games": {
                "go": {"enabled": True, "board_size": "13"},
                "mahjong": {"enabled": True, "default_players": 4},
                "wavelength": {"enabled": True, "target_score": 14},
                "micro_mystery": {"enabled": True, "ai_interrogation": False},
                "hive": {"enabled": False},
            }
        }
    )
    await plugin._persist_game_settings(plugin._game_settings_config_patch(changes))
    plugin._apply_game_settings_runtime()

    assert plugin.manager.go_board_size == 13
    assert plugin.manager.mahjong_default_players == 4
    assert plugin.manager.wavelength_target_score == 14
    assert plugin.manager.micro_mystery_ai_interrogation is False
    assert plugin.manager.game_enabled("hive") is False

    with pytest.raises(ValueError):
        plugin._validated_game_settings({"games": {"go": {"board_size": "19"}}})
    with pytest.raises(ValueError):
        plugin._validated_game_settings({"games": {"mahjong": {"default_players": 6}}})
    with pytest.raises(ValueError):
        plugin._validated_game_settings({"games": {"wavelength": {"target_score": 99}}})


# ======================================================================
# 2. HTTP E2E for ALL 4 v13 Duel Games (chess, go, hive, game_2048)
# ======================================================================


@pytest.mark.asyncio
async def test_v13_duel_games_http_e2e_assets_actions_resign_rematch_switch(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)

    async with TestClient(TestServer(server._build_app())) as client:
        # 1. All 4 new static assets served with HTTP 200
        for asset in ("games_v13_a.js", "games_v13_b.js", "v13_a.css", "v13_b.css"):
            r_asset = await client.get(f"/assets/{asset}")
            assert r_asset.status == 200

        # 2. Chess: optionless claim (stays setup) -> start (human_black bot-first!) -> /v13/action -> resign -> rematch -> switch
        room_ch, p_ch, spec_ch = await _setup_duel_room(plugin, "chess", qq="91001")
        r_claim = await client.post(
            f"/api/room/{room_ch.access_token}/claim",
            json={"visitor_token": p_ch.token},
            headers=_headers(client),
        )
        assert r_claim.status == 200
        assert (await r_claim.json())["data"]["room"]["status"] == "setup"

        r_start = await client.post(
            f"/api/room/{room_ch.access_token}/start",
            json={"visitor_token": p_ch.token, "side": "human_black"},
            headers=_headers(client),
        )
        assert r_start.status == 200
        assert isinstance(room_ch.active_game, ChessGame)
        assert room_ch.active_game.human_color == "b"
        assert room_ch.active_game.move_count == 1  # Bot (White) auto-played first!
        assert room_ch.active_game.turn == "human"

        # Spectator cannot submit /v13/action
        r_spec_err = await client.post(
            f"/api/room/{room_ch.access_token}/v13/action",
            json={"visitor_token": spec_ch.token, "action": "resign"},
            headers=_headers(client),
        )
        assert r_spec_err.status == 403

        # Legal human move via /v13/action -> Bot responds!
        snap_ch = room_ch.active_game.snapshot()
        from_key, moves_list = next(iter(snap_ch["legal_moves"].items()))
        fr, fc = (int(x) for x in from_key.split(","))
        tr, tc = moves_list[0]["to"]
        r_mv = await client.post(
            f"/api/room/{room_ch.access_token}/v13/action",
            json={
                "visitor_token": p_ch.token,
                "action": "move",
                "from_row": fr,
                "from_col": fc,
                "to_row": tr,
                "to_col": tc,
            },
            headers=_headers(client),
        )
        assert r_mv.status == 200
        assert room_ch.active_game.move_count >= 3
        assert room_ch.admin_snapshot()["v13_progress"] is not None

        # Resign -> finish -> rematch -> switch_game!
        r_res = await client.post(
            f"/api/room/{room_ch.access_token}/v13/action",
            json={"visitor_token": p_ch.token, "action": "resign"},
            headers=_headers(client),
        )
        assert r_res.status == 200
        assert room_ch.status == "finished"

        await plugin.manager.restart_finished_game(room_ch, difficulty="normal")
        assert room_ch.status == "active"
        assert isinstance(room_ch.active_game, ChessGame)

        await plugin.manager.switch_game(room_ch, "go", force=True)
        assert room_ch.game_type == "go"
        assert room_ch.status == "setup"
        assert room_ch.active_game is None

        # 3. Go (13x13): start -> place -> pass -> resign
        r_go_start = await client.post(
            f"/api/room/{room_ch.access_token}/start",
            json={
                "visitor_token": p_ch.token,
                "side": "human_black",
                "board_size": 13,
            },
            headers=_headers(client),
        )
        assert r_go_start.status == 200
        assert isinstance(room_ch.active_game, GoGame)
        assert room_ch.active_game.size == 13
        r_go_place = await client.post(
            f"/api/room/{room_ch.access_token}/v13/action",
            json={"visitor_token": p_ch.token, "action": "place", "row": 3, "col": 3},
            headers=_headers(client),
        )
        assert r_go_place.status == 200
        assert room_ch.active_game.move_count >= 2

        # 4. Hive: optionless claim -> start -> place queen -> bot replies
        room_hv, p_hv, _ = await _setup_duel_room(plugin, "hive", qq="91002")
        assert (
            await client.post(
                f"/api/room/{room_hv.access_token}/claim",
                json={"visitor_token": p_hv.token},
                headers=_headers(client),
            )
        ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_hv.access_token}/start",
                json={"visitor_token": p_hv.token, "side": "human_white"},
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(room_hv.active_game, HiveGame)
        r_hv = await client.post(
            f"/api/room/{room_hv.access_token}/v13/action",
            json={
                "visitor_token": p_hv.token,
                "action": "place",
                "piece_type": "queen",
                "q": 0,
                "r": 0,
            },
            headers=_headers(client),
        )
        assert r_hv.status == 200
        assert room_hv.active_game.move_count >= 2

        # 5. Game 2048: 1-click claim with start options -> slide -> bot replies
        room_2k, p_2k, _ = await _setup_duel_room(plugin, "game_2048", qq="91003")
        assert (
            await client.post(
                f"/api/room/{room_2k.access_token}/claim",
                json={"visitor_token": p_2k.token, "mode": "duel", "max_moves": 30},
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(room_2k.active_game, Game2048)
        legal_dir = room_2k.active_game.snapshot()["legal_dirs"][0]
        r_2k = await client.post(
            f"/api/room/{room_2k.access_token}/v13/action",
            json={"visitor_token": p_2k.token, "action": "slide", "direction": legal_dir},
            headers=_headers(client),
        )
        assert r_2k.status == 200
        assert room_2k.active_game.human_moves == 1
        assert room_2k.active_game._bot_moves == 1


# ======================================================================
# 3. HTTP E2E for ALL 8 v13 Multiplayer Games + Strict Privacy + Badges
# ======================================================================


@pytest.mark.asyncio
async def test_v13_all_eight_multiplayer_games_http_privacy_rematch_and_badges(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path, micro_mystery_ai_interrogation=False)
    server = _make_server(plugin)
    hero_qq = "93001"
    peer_qq = "93002"

    async with TestClient(TestServer(server._build_app())) as client:
        # ---- 1. DOUDIZHU ----
        r_ddz, a, b, spec, late = await _setup_multi_lobby(
            plugin, "doudizhu", qq_a=hero_qq, qq_b=peer_qq, bot_name="星铃"
        )
        for tok in (a.token, b.token):
            assert (
                await client.post(
                    f"/api/room/{r_ddz.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_ddz.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {"target_players": 3, "fill_ai": True},
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(r_ddz.active_game, DoudizhuGame)
        assert any(s.is_ai and s.name == "星铃" for s in r_ddz.active_game.seats)
        # Mid-game join blocked!
        r_late = await client.post(
            f"/api/room/{r_ddz.access_token}/claim",
            json={"visitor_token": late.token, "side": ""},
            headers=_headers(client),
        )
        assert r_late.status in (400, 403, 409)

        # Strict hand isolation over HTTP /state
        st_a = await _get_state(client, r_ddz.access_token, a.token)
        st_b = await _get_state(client, r_ddz.access_token, b.token)
        st_sp = await _get_state(client, r_ddz.access_token, spec.token)
        a_cards = {c["id"] for c in st_a["game"]["my_hand"]}
        b_cards = {c["id"] for c in st_b["game"]["my_hand"]}
        assert a_cards and b_cards and a_cards.isdisjoint(b_cards)
        assert st_sp["game"]["my_hand"] == []
        assert next(iter(a_cards)) not in json.dumps(st_b["game"])
        assert next(iter(a_cards)) not in json.dumps(r_ddz.admin_snapshot())

        # Bid (or play hint_cards if AI already locked bid=3) via /v13/action
        cur_id = r_ddz.active_game.current_seat_id
        actor_tok = a.token if cur_id == f"h_{a.number}" else b.token
        actor_num = a.number if cur_id == f"h_{a.number}" else b.number
        if r_ddz.active_game.phase == "bidding":
            r_act = await client.post(
                f"/api/room/{r_ddz.access_token}/v13/action",
                json={"visitor_token": actor_tok, "action": "bid", "score": 3},
                headers=_headers(client),
            )
            assert r_act.status == 200
            assert r_ddz.active_game.phase == "playing"
        else:
            ddz_snap = r_ddz.active_game.snapshot(
                viewer_number=actor_num, viewer_is_player=True
            )
            r_act = await client.post(
                f"/api/room/{r_ddz.access_token}/v13/action",
                json={
                    "visitor_token": actor_tok,
                    "action": "play",
                    "card_ids": ddz_snap["hint_cards"],
                },
                headers=_headers(client),
            )
            assert r_act.status == 200

        # Finish with hero (seat_1) winning -> badge unlocked -> rematch works!
        ddz_g = r_ddz.active_game
        ddz_g.finished = True
        ddz_g.phase = "finished"
        ddz_g.winner = "landlord" if ddz_g.seats[0].role == "landlord" else "farmers"
        await plugin.manager._finish_game(r_ddz)
        assert "doudizhu_tycoon" in _unlocked_badge_ids(
            plugin.stats_store.get_profile(hero_qq)
        )
        await plugin.manager.restart_finished_game(r_ddz, difficulty="normal")
        assert r_ddz.status == "active" and isinstance(r_ddz.active_game, DoudizhuGame)

        # ---- 2. MAHJONG ----
        r_mj, a, b, spec, _ = await _setup_multi_lobby(
            plugin, "mahjong", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (a.token, b.token):
            assert (
                await client.post(
                    f"/api/room/{r_mj.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_mj.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {"target_players": 2, "fill_ai": False},
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(r_mj.active_game, MahjongGame)
        mj_sa = await _get_state(client, r_mj.access_token, a.token)
        mj_sb = await _get_state(client, r_mj.access_token, b.token)
        mj_sp = await _get_state(client, r_mj.access_token, spec.token)
        assert len(mj_sa["game"]["my_hand"]) == 14
        assert len(mj_sb["game"]["my_hand"]) == 13
        assert mj_sp["game"]["my_hand"] == []
        assert mj_sa["game"]["my_hand"][0]["id"] not in json.dumps(mj_sb["game"])

        first_tid = mj_sa["game"]["my_hand"][0]["id"]
        assert (
            await client.post(
                f"/api/room/{r_mj.access_token}/v13/action",
                json={
                    "visitor_token": a.token,
                    "action": "discard",
                    "tile_id": first_tid,
                },
                headers=_headers(client),
            )
        ).status == 200

        # ---- 3. SPLENDOR ----
        r_sp, a, b, spec, _ = await _setup_multi_lobby(
            plugin, "splendor", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (a.token, b.token):
            assert (
                await client.post(
                    f"/api/room/{r_sp.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_sp.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {"target_players": 2, "fill_ai": False},
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(r_sp.active_game, SplendorGame)
        blind_id = r_sp.active_game._decks[1][-1].id
        assert (
            await client.post(
                f"/api/room/{r_sp.access_token}/v13/action",
                json={"visitor_token": a.token, "action": "reserve_deck", "tier": 1},
                headers=_headers(client),
            )
        ).status == 200
        sp_sa = await _get_state(client, r_sp.access_token, a.token)
        sp_sb = await _get_state(client, r_sp.access_token, b.token)
        sp_ss = await _get_state(client, r_sp.access_token, spec.token)
        assert any(c["id"] == blind_id for c in sp_sa["game"]["my_reserved"])
        assert blind_id not in json.dumps(sp_sb["game"])
        assert blind_id not in json.dumps(sp_ss["game"])
        assert blind_id not in json.dumps(r_sp.admin_snapshot())

        # ---- 4. LOVE LETTER ----
        r_ll, a, b, spec, _ = await _setup_multi_lobby(
            plugin, "love_letter", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (a.token, b.token):
            assert (
                await client.post(
                    f"/api/room/{r_ll.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_ll.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {"target_players": 2, "fill_ai": False},
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(r_ll.active_game, LoveLetterGame)
        ll_g = r_ll.active_game
        ll_g.seats[0].hand = [
            LoveLetterCard("ll_priest", 2, "牧师", ""),
            LoveLetterCard("ll_guard", 1, "守卫", ""),
        ]
        ll_g.seats[1].hand = [LoveLetterCard("ll_secret_king", 6, "国王", "")]
        assert (
            await client.post(
                f"/api/room/{r_ll.access_token}/v13/action",
                json={
                    "visitor_token": a.token,
                    "action": "play",
                    "card_value": 2,
                    "target_seat_id": f"h_{b.number}",
                },
                headers=_headers(client),
            )
        ).status == 200
        ll_sa = await _get_state(client, r_ll.access_token, a.token)
        ll_sb = await _get_state(client, r_ll.access_token, b.token)
        ll_ss = await _get_state(client, r_ll.access_token, spec.token)
        assert ll_sa["game"]["my_peek"]["card"]["value"] == 6
        assert ll_sb["game"]["my_peek"] is None
        assert ll_ss["game"]["my_peek"] is None
        assert "ll_secret_king" not in json.dumps(ll_ss["game"])

        # ---- 5. DA VINCI CODE ----
        r_dvc, a, b, spec, _ = await _setup_multi_lobby(
            plugin, "da_vinci_code", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (a.token, b.token):
            assert (
                await client.post(
                    f"/api/room/{r_dvc.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_dvc.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {"target_players": 2, "fill_ai": False},
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(r_dvc.active_game, DaVinciCodeGame)
        assert (
            await client.post(
                f"/api/room/{r_dvc.access_token}/v13/action",
                json={"visitor_token": a.token, "action": "draw", "color": "black"},
                headers=_headers(client),
            )
        ).status == 200
        dvc_sa = await _get_state(client, r_dvc.access_token, a.token)
        dvc_ss = await _get_state(client, r_dvc.access_token, spec.token)
        assert all(
            t["number"] is None
            for s in dvc_sa["game"]["seats"]
            for t in s["tiles"]
            if not t["revealed"]
        )
        assert len(dvc_sa["game"]["my_tiles"]) == 5
        assert dvc_ss["game"]["my_tiles"] == []

        # ---- 6. EXPLODING KITTENS ----
        r_ek, a, b, spec, _ = await _setup_multi_lobby(
            plugin, "exploding_kittens", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (a.token, b.token):
            assert (
                await client.post(
                    f"/api/room/{r_ek.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_ek.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {"target_players": 2, "fill_ai": False},
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(r_ek.active_game, ExplodingKittensGame)
        ek_g = r_ek.active_game
        ek_g.seats[0].hand.append(EKCard("ek_sf_test", "see_future"))
        ek_g.deck.insert(0, EKCard("ek_top_secret_bomb", "bomb"))
        assert (
            await client.post(
                f"/api/room/{r_ek.access_token}/v13/action",
                json={
                    "visitor_token": a.token,
                    "action": "play",
                    "card_id": "ek_sf_test",
                },
                headers=_headers(client),
            )
        ).status == 200
        ek_sa = await _get_state(client, r_ek.access_token, a.token)
        ek_sb = await _get_state(client, r_ek.access_token, b.token)
        ek_ss = await _get_state(client, r_ek.access_token, spec.token)
        assert ek_sa["game"]["my_future_peek"][0]["id"] == "ek_top_secret_bomb"
        assert ek_sb["game"]["my_future_peek"] is None
        assert ek_ss["game"]["my_future_peek"] is None
        assert "ek_top_secret_bomb" not in json.dumps(ek_sb["game"])

        # ---- 7. WAVELENGTH ----
        r_wl, a, b, spec, _ = await _setup_multi_lobby(
            plugin, "wavelength", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (a.token, b.token):
            assert (
                await client.post(
                    f"/api/room/{r_wl.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_wl.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {"target_players": 2, "fill_ai": False, "target_score": 6},
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(r_wl.active_game, WavelengthGame)
        wl_sa = await _get_state(client, r_wl.access_token, a.token)
        wl_sb = await _get_state(client, r_wl.access_token, b.token)
        wl_ss = await _get_state(client, r_wl.access_token, spec.token)
        assert isinstance(wl_sa["game"]["target_center"], int)
        assert wl_sb["game"]["target_center"] is None
        assert wl_ss["game"]["target_center"] is None
        assert (
            await client.post(
                f"/api/room/{r_wl.access_token}/v13/action",
                json={
                    "visitor_token": a.token,
                    "action": "give_clue",
                    "clue": "冬日温泉",
                },
                headers=_headers(client),
            )
        ).status == 200
        center = r_wl.active_game._target_center
        assert (
            await client.post(
                f"/api/room/{r_wl.access_token}/v13/action",
                json={
                    "visitor_token": b.token,
                    "action": "set_dial",
                    "position": center,
                    "lock": True,
                },
                headers=_headers(client),
            )
        ).status == 200
        wl_rev = await _get_state(client, r_wl.access_token, b.token)
        assert wl_rev["game"]["phase"] == "reveal"
        assert wl_rev["game"]["target_center"] == center

        # ---- 8. MICRO MYSTERY ----
        r_mm, a, b, spec, _ = await _setup_multi_lobby(
            plugin, "micro_mystery", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (a.token, b.token):
            assert (
                await client.post(
                    f"/api/room/{r_mm.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_mm.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {
                        "target_players": 2,
                        "fill_ai": False,
                        "case_id": MYSTERY_CASES[0].id,
                    },
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(r_mm.active_game, MicroMysteryGame)
        mm_sa = await _get_state(client, r_mm.access_token, a.token)
        assert mm_sa["game"]["truth"] is None
        assert all("is_culprit" not in s for s in mm_sa["game"]["suspects"])
        assert all(ev["detail"] is None for ev in mm_sa["game"]["evidences"])
        assert MYSTERY_CASES[0].full_story not in json.dumps(
            r_mm.admin_snapshot(), ensure_ascii=False
        )

        # Inspect -> Start vote -> Vote culprit -> Finish -> mystery_sleuth badge!
        ev_id = MYSTERY_CASES[0].evidences[0].id
        assert (
            await client.post(
                f"/api/room/{r_mm.access_token}/v13/action",
                json={
                    "visitor_token": a.token,
                    "action": "inspect",
                    "evidence_id": ev_id,
                },
                headers=_headers(client),
            )
        ).status == 200
        assert (
            await client.post(
                f"/api/room/{r_mm.access_token}/v13/action",
                json={"visitor_token": a.token, "action": "start_vote"},
                headers=_headers(client),
            )
        ).status == 200
        culprit_id = MYSTERY_CASES[0].culprit_id
        assert (
            await client.post(
                f"/api/room/{r_mm.access_token}/v13/action",
                json={
                    "visitor_token": a.token,
                    "action": "vote",
                    "suspect_id": culprit_id,
                },
                headers=_headers(client),
            )
        ).status == 200
        # Before seat_2 votes, seat_2 must NOT see seat_1's vote!
        mm_mid = await _get_state(client, r_mm.access_token, b.token)
        assert all(s["vote_suspect_id"] is None for s in mm_mid["game"]["seats"])
        assert (
            await client.post(
                f"/api/room/{r_mm.access_token}/v13/action",
                json={
                    "visitor_token": b.token,
                    "action": "vote",
                    "suspect_id": culprit_id,
                },
                headers=_headers(client),
            )
        ).status == 200
        assert r_mm.status == "finished"
        assert "mystery_sleuth" in _unlocked_badge_ids(
            plugin.stats_store.get_profile(hero_qq)
        )


# ======================================================================
# 4. Micro Mystery LLM Interrogation & Wavelength LLM Clue Hooks + Fallback
# ======================================================================


@pytest.mark.asyncio
async def test_v13_llm_hooks_and_graceful_fallback_for_micro_mystery_and_wavelength(
    tmp_path: Path,
) -> None:
    # 1. Micro Mystery LLM interrogation success
    ok_provider = _FakeProvider(
        reply_fn=lambda _sys, _usr: "「我整晚都在一层摆弄座钟发条，绝没靠近过圆顶半步！」"
    )
    plugin_ok = _make_plugin(
        tmp_path / "mm_ok", provider=ok_provider, micro_mystery_ai_interrogation=True
    )
    server_ok = _make_server(plugin_ok)
    room_mm, a, _b, _spec, _ = await _setup_multi_lobby(
        plugin_ok, "micro_mystery", qq_a="94001", qq_b="94002"
    )
    async with TestClient(TestServer(server_ok._build_app())) as client:
        assert (
            await client.post(
                f"/api/room/{room_mm.access_token}/claim",
                json={"visitor_token": a.token, "side": ""},
                headers=_headers(client),
            )
        ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_mm.access_token}/start",
                json={
                    "visitor_token": a.token,
                    "options": {
                        "target_players": 2,
                        "fill_ai": True,
                        "case_id": MYSTERY_CASES[0].id,
                    },
                },
                headers=_headers(client),
            )
        ).status == 200
        r_ask = await client.post(
            f"/api/room/{room_mm.access_token}/v13/action",
            json={
                "visitor_token": a.token,
                "action": "ask",
                "suspect_id": "s2",
                "question": "你为什么袖口有松香？",
            },
            headers=_headers(client),
        )
        assert r_ask.status == 200
        ask_calls = [c for c in ok_provider.calls if "扮演嫌疑人" in c["system_prompt"]]
        assert len(ask_calls) == 1
        mm_state = (await r_ask.json())["data"]["room"]["game"]
        s2_view = next(s for s in mm_state["suspects"] if s["id"] == "s2")
        assert any("摆弄座钟发条" in t["a"] for t in s2_view["testimonies"])

    # 2. Micro Mystery LLM failure -> graceful 0-Token fallback
    bad_provider = _FakeProvider(raise_exc=RuntimeError("LLM upstream 503"))
    plugin_fb = _make_plugin(
        tmp_path / "mm_fb", provider=bad_provider, micro_mystery_ai_interrogation=True
    )
    server_fb = _make_server(plugin_fb)
    room_fb, a_fb, _, _, _ = await _setup_multi_lobby(
        plugin_fb, "micro_mystery", qq_a="94003", qq_b="94004"
    )
    async with TestClient(TestServer(server_fb._build_app())) as client:
        assert (
            await client.post(
                f"/api/room/{room_fb.access_token}/claim",
                json={"visitor_token": a_fb.token, "side": ""},
                headers=_headers(client),
            )
        ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_fb.access_token}/start",
                json={
                    "visitor_token": a_fb.token,
                    "options": {
                        "target_players": 2,
                        "fill_ai": True,
                        "case_id": MYSTERY_CASES[0].id,
                    },
                },
                headers=_headers(client),
            )
        ).status == 200
        r_ask_fb = await client.post(
            f"/api/room/{room_fb.access_token}/v13/action",
            json={
                "visitor_token": a_fb.token,
                "action": "ask",
                "suspect_id": "s2",
                "question": "座钟为什么慢了？",
            },
            headers=_headers(client),
        )
        assert r_ask_fb.status == 200
        fb_calls = [c for c in bad_provider.calls if "扮演嫌疑人" in c["system_prompt"]]
        assert len(fb_calls) == 1
        mm_fb_state = (await r_ask_fb.json())["data"]["room"]["game"]
        s2_fb = next(s for s in mm_fb_state["suspects"] if s["id"] == "s2")
        assert len(s2_fb["testimonies"]) >= 1
        assert s2_fb["testimonies"][0]["a"]  # Deterministic 0-Token answer recorded!

    # 3. Wavelength AI Psychic LLM clue hook + graceful 0-Token fallback
    wl_provider = _FakeProvider(reply_fn=lambda _sys, _usr: "「极地温泉」")
    plugin_wl = _make_plugin(tmp_path / "wl_ok", provider=wl_provider)
    server_wl = _make_server(plugin_wl)
    room_wl, a_wl, _, _, _ = await _setup_multi_lobby(
        plugin_wl, "wavelength", qq_a="94005", qq_b="94006"
    )
    async with TestClient(TestServer(server_wl._build_app())) as client:
        assert (
            await client.post(
                f"/api/room/{room_wl.access_token}/claim",
                json={"visitor_token": a_wl.token, "side": ""},
                headers=_headers(client),
            )
        ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_wl.access_token}/start",
                json={
                    "visitor_token": a_wl.token,
                    "options": {"target_players": 2, "fill_ai": True},
                },
                headers=_headers(client),
            )
        ).status == 200
        # Round 1: human (seat_1) is Psychic -> give clue -> AI guesser locks -> reveal
        assert (
            await client.post(
                f"/api/room/{room_wl.access_token}/v13/action",
                json={"visitor_token": a_wl.token, "action": "give_clue", "clue": "夏日冰茶"},
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(room_wl.active_game, WavelengthGame)
        assert room_wl.active_game.phase == "reveal"

        # Round 2: next_round rotates Psychic to seat_2 (AI) -> LLM hook injects "极地温泉"!
        r_r2 = await client.post(
            f"/api/room/{room_wl.access_token}/v13/action",
            json={"visitor_token": a_wl.token, "action": "next_round"},
            headers=_headers(client),
        )
        assert r_r2.status == 200
        wl_clue_calls = [c for c in wl_provider.calls if "担任本轮灵媒" in c["system_prompt"]]
        assert len(wl_clue_calls) == 1
        assert room_wl.active_game.phase == "dial"
        assert room_wl.active_game.clue == "极地温泉"

        # Now make provider fail on Round 4 (next AI Psychic turn) -> fallback to curated 0-Token band clue!
        wl_provider.raise_exc = RuntimeError("timeout")
        # Finish round 2 -> round 3 (human psychic) -> round 4 (AI psychic)
        assert (
            await client.post(
                f"/api/room/{room_wl.access_token}/v13/action",
                json={
                    "visitor_token": a_wl.token,
                    "action": "set_dial",
                    "position": 50,
                    "lock": True,
                },
                headers=_headers(client),
            )
        ).status == 200
        room_wl.active_game.total_coop_score = 0  # prevent early win
        assert (
            await client.post(
                f"/api/room/{room_wl.access_token}/v13/action",
                json={"visitor_token": a_wl.token, "action": "next_round"},
                headers=_headers(client),
            )
        ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_wl.access_token}/v13/action",
                json={"visitor_token": a_wl.token, "action": "give_clue", "clue": "秋风落叶"},
                headers=_headers(client),
            )
        ).status == 200
        room_wl.active_game.total_coop_score = 0
        r_r4 = await client.post(
            f"/api/room/{room_wl.access_token}/v13/action",
            json={"visitor_token": a_wl.token, "action": "next_round"},
            headers=_headers(client),
        )
        assert r_r4.status == 200
        wl_clue_calls_after = [
            c for c in wl_provider.calls if "担任本轮灵媒" in c["system_prompt"]
        ]
        assert len(wl_clue_calls_after) == 2
        assert room_wl.active_game.phase == "dial"
        assert room_wl.active_game.clue != ""
        assert room_wl.active_game.clue != "极地温泉"
