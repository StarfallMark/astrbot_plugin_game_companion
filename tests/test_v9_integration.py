from __future__ import annotations

import asyncio
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.azul import AzulGame, PatternLine
from astrbot_plugin_game_companion.chain_reaction import ChainReactionGame
from astrbot_plugin_game_companion.custom_board import CustomBoardStore
from astrbot_plugin_game_companion.laser_chess import (
    DIR_N,
    DIR_S,
    LaserChessGame,
    LaserPiece,
)
from astrbot_plugin_game_companion.main import (
    GAME_CATALOG,
    GameCompanionPlugin,
)
from astrbot_plugin_game_companion.peggle import (
    MAX_BUCKET_REFUNDS,
    PeggleGame,
    PegglePeg,
)
from astrbot_plugin_game_companion.room_manager import (
    SHOWSTOPPER_V9_GAMES,
    SUPPORTED_GAMES,
    RoomManager,
)
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import (
    BADGE_DEFINITIONS,
    PlayerStatsStore,
)
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareStore
from astrbot_plugin_game_companion.tsuro import TsuroGame

ROOT = Path(__file__).resolve().parents[1]


def _make_plugin(tmp_path: Path) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: None,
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
    plugin.stats_store = PlayerStatsStore(tmp_path / "player_stats.json")
    plugin.custom_board_store = CustomBoardStore(tmp_path / "custom_boards.json")
    plugin.truth_or_dare_store = TruthOrDareStore(tmp_path / "custom_tod_decks.json")
    plugin._background_tasks = set()
    plugin._companion_round_event_tasks = {}
    plugin._recent_private_game_results = {}
    plugin._settings_lock = asyncio.Lock()
    plugin.quick_tunnel = SimpleNamespace(url="", running=False, ready=False)
    plugin.xiangqi_engine = SimpleNamespace(
        allow_download=True, auto_download=False, ensure_ready=AsyncMock()
    )
    plugin.enabled_games = {g: True for g in SUPPORTED_GAMES}
    plugin.manager = RoomManager(
        max_private_rooms=10,
        enabled_games=plugin.enabled_games,
        event_callback=plugin._on_room_event,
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


async def _setup_room(
    plugin: GameCompanionPlugin,
    game_type: str,
    qq: str = "90001",
    *,
    auto_start: bool = True,
    board_id: str = "",
):
    room = await plugin.manager.create_room(
        source="private",
        session_id=f"aiocqhttp:private:{qq}",
        platform="aiocqhttp",
        group_id="",
        creator_qq=qq,
        creator_name="星穹测试玩家",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
        bot_name="星铃",
    )
    player = await plugin.manager.join(room)
    anon = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq=qq,
        display_name="星穹测试玩家",
    )
    if auto_start:
        await plugin.manager.claim_and_start(room, player.token, "", board_id=board_id)
    return room, player, anon


def test_v9_registry_aliases_tool_schema_and_admin_console_contracts(
    tmp_path: Path,
) -> None:
    assert SHOWSTOPPER_V9_GAMES == (
        "laser_chess",
        "azul",
        "chain_reaction",
        "tsuro",
        "peggle",
    )
    assert len(SUPPORTED_GAMES) == 62
    assert len(GAME_CATALOG) == 62
    assert len(BADGE_DEFINITIONS) == 67
    assert set(SHOWSTOPPER_V9_GAMES).issubset(set(SUPPORTED_GAMES))
    assert set(SHOWSTOPPER_V9_GAMES).issubset(
        {item["game_type"] for item in GAME_CATALOG}
    )
    assert "games_v9.js" in GameRoomServer.ASSETS
    assert "v9.css" in GameRoomServer.ASSETS

    doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(doc) < 860
    assert "全部由用户进入 WebUI 后完成" in doc
    for key in SHOWSTOPPER_V9_GAMES:
        assert key in doc

    alias_cases = [
        ("星镜折射", "laser_chess"),
        ("激光棋", "laser_chess"),
        ("折射棋", "laser_chess"),
        ("镜子棋", "laser_chess"),
        ("激光反射棋", "laser_chess"),
        ("khet", "laser_chess"),
        ("laser_chess", "laser_chess"),
        ("laser chess", "laser_chess"),
        ("琉璃花窗", "azul"),
        ("花砖物语", "azul"),
        ("花砖", "azul"),
        ("瓷砖拼花", "azul"),
        ("拼花砖", "azul"),
        ("琉璃砖", "azul"),
        ("azul", "azul"),
        ("量子链爆", "chain_reaction"),
        ("链式反应", "chain_reaction"),
        ("连锁反应", "chain_reaction"),
        ("星核链爆", "chain_reaction"),
        ("链爆", "chain_reaction"),
        ("多米诺爆破", "chain_reaction"),
        ("chain_reaction", "chain_reaction"),
        ("chain reaction", "chain_reaction"),
        ("星河航道", "tsuro"),
        ("星轨拼图", "tsuro"),
        ("龙行天下", "tsuro"),
        ("星轨航道", "tsuro"),
        ("星河轨道", "tsuro"),
        ("tsuro", "tsuro"),
        ("星辉弹珠", "peggle"),
        ("幻幻球", "peggle"),
        ("符文弹珠", "peggle"),
        ("秘法弹珠", "peggle"),
        ("弹珠台", "peggle"),
        ("弹球", "peggle"),
        ("peggle", "peggle"),
    ]
    plugin = _make_plugin(tmp_path)
    dummy_room = SimpleNamespace(game_type="gomoku", game=None, status="finished")
    for alias, expected in alias_cases:
        assert GameCompanionPlugin._game_type(alias) == expected
        act, opts = plugin._room_chat_action(dummy_room, f"换{alias}")
        assert act == "switch_game", f"alias {alias} failed chat switch"
        assert opts["game_type"] == expected

    # Admin Console static contract checks
    admin_html = (ROOT / "pages" / "游戏管理台" / "index.html").read_text(
        encoding="utf-8"
    )
    admin_js = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(
        encoding="utf-8"
    )
    assert "已开放 62 / 62" in admin_html
    assert "62/62" in admin_html
    assert "https://" not in admin_html
    assert "<script>" not in admin_html
    for key, label, icon in (
        ("laser_chess", "星镜折射", "zap"),
        ("azul", "琉璃花窗", "gem"),
        ("chain_reaction", "量子链爆", "atom"),
        ("tsuro", "星河航道", "orbit"),
        ("peggle", "星辉弹珠", "star"),
    ):
        assert f'["{key}", "{label}"]' in admin_js
        assert f'icon: "{icon}"' in admin_js
        assert f'room.game_type === "{key}"' in admin_js


@pytest.mark.asyncio
async def test_game_switch_command_supports_all_v9_aliases(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    plugin._ensure_public_access = AsyncMock()
    plugin._room_url = lambda room: f"http://127.0.0.1:6331/room/{room.access_token}"
    room, _player, _anon = await _setup_room(plugin, "gomoku", "90010")
    room.status = "finished"

    event = SimpleNamespace(
        unified_msg_origin=room.session_id,
        get_sender_id=lambda: "90010",
        plain_result=lambda text: text,
    )
    for phrase, expected in (
        ("激光棋", "laser_chess"),
        ("花砖物语", "azul"),
        ("链式反应", "chain_reaction"),
        ("龙行天下", "tsuro"),
        ("幻幻球", "peggle"),
    ):
        outputs = [
            msg
            async for msg in plugin.game_switch_command(event, phrase, "")
        ]
        assert outputs
        assert room.game_type == expected
        assert "已将当前房间切换为" in outputs[0]


@pytest.mark.asyncio
async def test_laser_chess_http_e2e_3bounce_kill_and_badge(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room(plugin, "laser_chess", "90001")
    assert isinstance(room.game, LaserChessGame)

    async with TestClient(TestServer(server._build_app())) as client:
        # CSRF check: missing Origin must fail with 403
        r_no_origin = await client.post(
            f"/api/room/{room.access_token}/laser_chess/action",
            json={"visitor_token": player.token, "action": "rotate_cw", "from_r": 7, "from_c": 9},
        )
        assert r_no_origin.status == 403

        # Spectator cannot act (403)
        r_spec = await client.post(
            f"/api/room/{room.access_token}/laser_chess/action",
            json={"visitor_token": anon.token, "action": "rotate_cw", "from_r": 7, "from_c": 9},
            headers=_headers(client),
        )
        assert r_spec.status == 403

        # Standard move triggers Human move+laser AND Bot reply
        r_open = await client.post(
            f"/api/room/{room.access_token}/laser_chess/action",
            json={
                "visitor_token": player.token,
                "action": "rotate_ccw",
                "from_r": 7,
                "from_c": 9,
            },
            headers=_headers(client),
        )
        assert r_open.status == 200
        d_open = (await r_open.json())["data"]
        assert d_open["event"]["actor"] == "human"
        assert d_open["bot_event"] is not None
        assert d_open["bot_event"]["actor"] == "bot"
        assert room.admin_snapshot()["laser_chess_progress"]["move_count"] == 2

        # Deterministic 3-bounce Pharaoh sniper kill:
        # Human Sphinx (7,9) shoots N -> (5,9) Pyramid ori=2 (S->W) -> (5,5) Pyramid ori=0 (E->N)
        # -> (2,5) Pyramid ori=1 (S->E) -> Bot Pharaoh at (2,7) destroyed after 3 bounces!
        g = room.game
        g.board = [[None for _ in range(10)] for _ in range(8)]
        g.board[7][9] = LaserPiece("sphinx", "human", DIR_N)
        g.board[7][4] = LaserPiece("pharaoh", "human", DIR_N)
        g.board[0][0] = LaserPiece("sphinx", "bot", DIR_S)
        g.board[2][7] = LaserPiece("pharaoh", "bot", DIR_S)
        g.board[5][9] = LaserPiece("pyramid", "human", 2)  # S->W
        g.board[5][5] = LaserPiece("pyramid", "human", 0)  # E->N
        # Place 3rd mirror at ori=0; rotating CW once turns it to ori=1 (S->E) to complete 3-bounce kill!
        g.board[2][5] = LaserPiece("pyramid", "human", 0)
        g.turn = "human"

        r_kill = await client.post(
            f"/api/room/{room.access_token}/laser_chess/action",
            json={
                "visitor_token": player.token,
                "action": "rotate_cw",
                "from_r": 2,
                "from_c": 5,
            },
            headers=_headers(client),
        )
        assert r_kill.status == 200
        d_kill = (await r_kill.json())["data"]
        assert d_kill["finished"] is True
        assert d_kill["event"]["laser"]["bounce_count"] == 3
        assert room.status == "finished"
        assert room.game.winner == "human"
        assert room.game.max_kill_bounces == 3
        assert any("3 次折射" in str(m.get("content") or "") for m in room.messages)

    profile = plugin.stats_store.get_profile("90001")
    assert profile["per_game"]["laser_chess"]["wins"] == 1
    assert "laser_sniper" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_azul_http_e2e_bot_round_loop_and_badge(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, _anon = await _setup_room(plugin, "azul", "90002")
    assert isinstance(room.game, AzulGame)

    async with TestClient(TestServer(server._build_app())) as client:
        # 1. Normal opening draft -> Bot replies
        snap = room.public_snapshot(player.token)["game"]
        f0_color = snap["factories"][0][0]
        r1 = await client.post(
            f"/api/room/{room.access_token}/azul/action",
            json={
                "visitor_token": player.token,
                "action": "draft",
                "source": "factory",
                "factory_index": 0,
                "color": f0_color,
                "target_row": 0,
            },
            headers=_headers(client),
        )
        assert r1.status == 200
        d1 = (await r1.json())["data"]
        assert len(d1["bot_events"]) >= 1
        assert room.admin_snapshot()["azul_progress"]["round_number"] >= 1

        # 2. Multi-turn Bot loop test across round boundary:
        # Leave 1 tile in center, Bot already holds starter token (next_round_starter == "bot").
        # Human drafts last tile -> round ends -> Round N+1 starts with turn="bot" ->
        # Backend loop MUST run Bot's opening move of Round N+1 so control returns to Human!
        g = room.game
        g.factories = [[] for _ in range(5)]
        g.center = ["emerald"]
        g.center_has_starter = False
        g.next_round_starter = "bot"
        g.turn = "human"
        g.human.pattern_lines[0] = PatternLine(capacity=1, color=None, count=0)
        g.human.wall[0] = [False, True, True, True, False]  # Not yet endgame
        prev_round = g.round_number

        r_loop = await client.post(
            f"/api/room/{room.access_token}/azul/action",
            json={
                "visitor_token": player.token,
                "action": "draft",
                "source": "center",
                "color": "emerald",
                "target_row": 0,
            },
            headers=_headers(client),
        )
        assert r_loop.status == 200
        d_loop = (await r_loop.json())["data"]
        assert d_loop["round_ended"] is True
        assert g.round_number == prev_round + 1
        assert len(d_loop["bot_events"]) == 1
        assert g.turn == "human"

        # 3. Complete full row 0 on Human wall to finish match and unlock stained_glass_master!
        g.factories = [[] for _ in range(5)]
        g.center = ["amethyst"]
        g.center_has_starter = False
        g.turn = "human"
        g.human.pattern_lines[0] = PatternLine(capacity=1, color=None, count=0)
        # Row 0 wall cols: 0=emerald, 1=amber, 2=sapphire, 3=ruby, 4=amethyst
        g.human.wall[0] = [True, True, True, True, False]
        g.human.score = 40
        g.bot.score = 10

        r_win = await client.post(
            f"/api/room/{room.access_token}/azul/action",
            json={
                "visitor_token": player.token,
                "action": "draft",
                "source": "center",
                "color": "amethyst",
                "target_row": 0,
            },
            headers=_headers(client),
        )
        assert r_win.status == 200
        assert room.status == "finished"
        assert room.game.winner == "human"
        assert room.game.human_completed_rows >= 1
        assert any("终局计分完成" in str(m.get("content") or "") for m in room.messages)

    profile = plugin.stats_store.get_profile("90002")
    assert profile["per_game"]["azul"]["wins"] == 1
    assert "stained_glass_master" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_chain_reaction_http_e2e_6cascade_and_badge(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, _anon = await _setup_room(plugin, "chain_reaction", "90003")
    assert isinstance(room.game, ChainReactionGame)

    async with TestClient(TestServer(server._build_app())) as client:
        # 1. Opening move + Bot reply
        r1 = await client.post(
            f"/api/room/{room.access_token}/chain_reaction/action",
            json={"visitor_token": player.token, "action": "place", "r": 0, "c": 0},
            headers=_headers(client),
        )
        assert r1.status == 200
        d1 = (await r1.json())["data"]
        assert d1["bot_event"] is not None
        assert room.admin_snapshot()["chain_reaction_progress"]["move_count"] == 2

        # 2. Construct deterministic >= 6 explosion domino chain clearing Bot's last orb
        g = room.game
        for rr in range(6):
            for cc in range(9):
                g.set_cell(rr, cc, "", 0)
        # Prime top row (0,0)=1 (crit 2), (0,1..5)=2 (crit 3), and Bot holds (0,6)=1!
        g.set_cell(0, 0, "human", 1)
        for cc in range(1, 6):
            g.set_cell(0, cc, "human", 2)
        g.set_cell(0, 6, "bot", 1)
        g.move_count = 4
        g.turn = "human"

        r_boom = await client.post(
            f"/api/room/{room.access_token}/chain_reaction/action",
            json={"visitor_token": player.token, "action": "place", "r": 0, "c": 0},
            headers=_headers(client),
        )
        assert r_boom.status == 200
        d_boom = (await r_boom.json())["data"]
        assert d_boom["finished"] is True
        assert d_boom["event"]["total_explosions"] >= 6
        assert room.status == "finished"
        assert room.game.winner == "human"
        assert room.game.human_max_cascade >= 6
        assert any("超级连锁爆发" in str(m.get("content") or "") for m in room.messages)

    profile = plugin.stats_store.get_profile("90003")
    assert profile["per_game"]["chain_reaction"]["wins"] == 1
    assert "quantum_cascade" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_tsuro_http_e2e_strict_privacy_and_badge(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room(plugin, "tsuro", "90004")
    assert isinstance(room.game, TsuroGame)

    # Privacy check BEFORE moves:
    p_snap = room.public_snapshot(player.token)["game"]
    s_snap = room.public_snapshot(anon.token)["game"]
    admin_snap = room.admin_snapshot()
    assert len(p_snap["human_hand"]) == 3
    assert "bot_hand" not in p_snap
    assert p_snap["bot_hand_count"] == 3
    assert s_snap["human_hand"] == []
    assert "bot_hand" not in s_snap
    assert '"bot_hand":' not in json.dumps(admin_snap)
    assert "bot_hand" not in admin_snap["tsuro_progress"]
    assert "human_hand" not in admin_snap["tsuro_progress"]
    assert admin_snap["tsuro_progress"]["bot_hand_count"] == 3
    assert '"tile_id"' not in json.dumps(admin_snap)

    # Zero leakage in _live_game_state & _private_qq_room_state
    live_text = "\n".join(plugin._live_game_state(room))
    priv_text = plugin._private_qq_room_state(room)
    assert "严禁透露双方隐藏手牌" in live_text
    assert "bot_hand" not in (live_text + priv_text)

    async with TestClient(TestServer(server._build_app())) as client:
        # Pick a safe tile from human hand via read-only preview
        safe_move = None
        for idx in range(len(room.game.human_hand)):
            for rot in range(4):
                prev = room.game.preview_placement("human", idx, rot)
                if prev["self_alive"]:
                    safe_move = (idx, rot)
                    break
            if safe_move is not None:
                break
        assert safe_move is not None

        r1 = await client.post(
            f"/api/room/{room.access_token}/tsuro/action",
            json={
                "visitor_token": player.token,
                "action": "place",
                "hand_index": safe_move[0],
                "rotation": safe_move[1],
            },
            headers=_headers(client),
        )
        assert r1.status == 200
        d1 = (await r1.json())["data"]
        assert d1["event"]["actor"] == "human"
        assert "bot_hand" not in d1["room"]["game"]
        # Spectator STILL cannot see human_hand after moves
        assert room.public_snapshot(anon.token)["game"]["human_hand"] == []

        # Drive completion with distance >= 12 to verify starlight_navigator badge
        if not room.game.finished:
            room.game._ships["human"].distance = 12
            room.game.human_distance = 12
            room.game.resign("bot")
            await plugin.manager._finish_game(room)

    profile = plugin.stats_store.get_profile("90004")
    assert profile["per_game"]["tsuro"]["wins"] == 1
    assert "starlight_navigator" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_peggle_http_e2e_board_selector_bot_trailing_shots_and_collector_badge(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, _anon = await _setup_room(
        plugin, "peggle", "90005", auto_start=False
    )

    async with TestClient(TestServer(server._build_app())) as client:
        # 1. Explicit board_id on POST /claim selects exact constellation!
        r_claim = await client.post(
            f"/api/room/{room.access_token}/claim",
            json={
                "visitor_token": player.token,
                "side": "",
                "board_id": "jade_rings",
            },
            headers=_headers(client),
        )
        assert r_claim.status == 200
        claimed_game = (await r_claim.json())["data"]["room"]["game"]
        assert claimed_game["board_id"] == "jade_rings"
        assert claimed_game["board_name"] == "翠影双环"
        assert isinstance(room.game, PeggleGame)
        assert room.admin_snapshot()["peggle_progress"]["board_id"] == "jade_rings"

        # 2. Fire one shot -> off-loop physics + Bot reply
        r_fire = await client.post(
            f"/api/room/{room.access_token}/peggle/action",
            json={
                "visitor_token": player.token,
                "action": "fire",
                "angle_deg": 0.0,
            },
            headers=_headers(client),
        )
        assert r_fire.status == 200
        d_fire = (await r_fire.json())["data"]
        assert d_fire["event"]["actor"] == "human"
        assert len(d_fire["event"]["ball_path"]) >= 2
        assert len(d_fire["bot_events"]) >= 1

        # 3. Trailing Bot shots loop: Human has 1 shot left, Bot has 2 shots left (e.g. bucket refund)
        #    Pin bucket_phase & max out refunds so random bucket catches never flake the shot count;
        #    keep 6 low-row cores (away from x=300) so shots_exhausted ends the game deterministically
        #    after Bot fires both trailing shots!
        g = room.game
        g.pegs = [
            PegglePeg(id=i, x=x, y=600.0, kind="core", alive=True)
            for i, x in enumerate((60.0, 140.0, 220.0, 380.0, 460.0, 540.0))
        ]
        g.bucket_phase = 1.5708
        g.human_bucket_refunds = MAX_BUCKET_REFUNDS
        g.bot_bucket_refunds = MAX_BUCKET_REFUNDS
        g.human_shots = 1
        g.bot_shots = 2
        g.human_score = 99000
        g.bot_score = 100
        g.human_fever_triggered = True
        g.human_max_combo = 9
        g.turn = "human"

        r_last = await client.post(
            f"/api/room/{room.access_token}/peggle/action",
            json={
                "visitor_token": player.token,
                "action": "fire",
                "angle_deg": 0.0,
            },
            headers=_headers(client),
        )
        assert r_last.status == 200
        d_last = (await r_last.json())["data"]
        # Bot MUST have fired both trailing shots so match finishes cleanly!
        assert len(d_last["bot_events"]) == 2
        assert d_last["finished"] is True
        assert room.status == "finished"
        assert room.game.winner == "human"

    profile = plugin.stats_store.get_profile("90005")
    assert profile["total_badge_count"] == 67
    assert profile["per_game"]["peggle"]["wins"] == 1
    assert "prism_fever" in _unlocked_badge_ids(profile)

    # 4. Also verify side="neon_galaxy" fallback on claim_and_start works cleanly
    room_ng, player_ng, _ = await _setup_room(
        plugin, "peggle", "90006", auto_start=False
    )
    await plugin.manager.claim_and_start(room_ng, player_ng.token, "neon_galaxy")
    assert isinstance(room_ng.game, PeggleGame)
    assert room_ng.game.board_id == "neon_galaxy"

    # 5. Winning all 5 showstopper games unlocks showstopper_collector!
    for gt in ("laser_chess", "azul", "chain_reaction", "tsuro"):
        plugin.stats_store.record_match("90005", "星穹测试玩家", gt, "win")
    collector_profile = plugin.stats_store.get_profile("90005")
    assert "showstopper_collector" in _unlocked_badge_ids(collector_profile)


@pytest.mark.asyncio
async def test_v9_all_five_games_resign_rematch_and_admin_settings(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)

    # Admin settings round-trip for Peggle & toggling a v9 game
    snap = plugin._game_settings_snapshot()
    assert len(snap["games"]) == 62
    changes = plugin._validated_game_settings(
        {
            "games": {
                "laser_chess": {"enabled": False},
                "peggle": {
                    "enabled": True,
                    "default_board": "star_sanctuary",
                    "shots_per_side": 8,
                },
            }
        }
    )
    await plugin._persist_game_settings(plugin._game_settings_config_patch(changes))
    plugin._apply_game_settings_runtime()
    assert plugin.manager.game_enabled("laser_chess") is False
    assert plugin.manager.peggle_default_board == "star_sanctuary"
    assert plugin.manager.peggle_shots_per_side == 8

    # Re-enable laser_chess and verify HTTP resign + restart_finished_game across all 5 v9 games
    plugin.manager.enabled_games["laser_chess"] = True
    async with TestClient(TestServer(server._build_app())) as client:
        for idx, gtype in enumerate(SHOWSTOPPER_V9_GAMES):
            room, player, _anon = await _setup_room(
                plugin, gtype, f"9100{idx}"
            )
            if gtype == "peggle":
                assert isinstance(room.game, PeggleGame)
                assert room.game.board_id == "star_sanctuary"
                assert room.game.human_shots == 8
                assert room.game.bot_shots == 8
            resp = await client.post(
                f"/api/room/{room.access_token}/{gtype}/action",
                json={"visitor_token": player.token, "action": "resign"},
                headers=_headers(client),
            )
            assert resp.status == 200
            assert room.status == "finished"
            assert room.game is not None and room.game.winner == "bot"
            # Rematch restarts cleanly with a fresh game instance
            old_game = room.game
            await plugin.manager.restart_finished_game(room, difficulty="hard")
            assert room.status == "active"
            assert room.game is not None and room.game is not old_game
            assert room.game.difficulty == "hard"
            await plugin.manager.destroy(room.room_id, "test_cleanup")

