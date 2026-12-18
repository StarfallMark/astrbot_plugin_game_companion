from __future__ import annotations

import asyncio
import inspect
import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.avalon import AvalonGame
from astrbot_plugin_game_companion.custom_board import CustomBoardStore
from astrbot_plugin_game_companion.draw_relay import DrawRelayGame
from astrbot_plugin_game_companion.main import (
    GAME_CATALOG,
    PLUGIN_VERSION,
    GameCompanionPlugin,
)
from astrbot_plugin_game_companion.room_manager import (
    PARTY_V10_GAMES,
    SUPPORTED_GAMES,
    RoomManager,
)
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import (
    BADGE_DEFINITIONS,
    PARTY_V10_GAME_TYPES,
    PlayerStatsStore,
)
from astrbot_plugin_game_companion.texas_holdem import PokerCard, TexasHoldemGame
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareStore
from astrbot_plugin_game_companion.undercover import UndercoverGame
from astrbot_plugin_game_companion.uno import UnoCard, UnoGame
from astrbot_plugin_game_companion.werewolf import WerewolfGame

ROOT = Path(__file__).resolve().parents[1]


class _FakeProvider:
    def __init__(self, reply_fn=None) -> None:
        self.reply_fn = reply_fn
        self.calls: list[dict[str, str]] = []

    async def text_chat(self, *, prompt: str, system_prompt: str = "", **_kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        if callable(self.reply_fn):
            text = self.reply_fn(system_prompt, prompt)
        else:
            text = "{}"
        return SimpleNamespace(completion_text=text)


def _make_plugin(
    tmp_path: Path,
    *,
    provider: _FakeProvider | None = None,
) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: provider,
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
        max_private_rooms=20,
        max_group_rooms=20,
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


async def _drain_tasks(plugin: GameCompanionPlugin) -> None:
    for _ in range(5):
        pending = [t for t in list(plugin._background_tasks) if not t.done()]
        if not pending:
            break
        await asyncio.gather(*pending, return_exceptions=True)


async def _setup_party_lobby(
    plugin: GameCompanionPlugin,
    game_type: str,
    *,
    qq_a: str = "81001",
    qq_b: str = "81002",
    bot_name: str = "星铃",
):
    room = await plugin.manager.create_room(
        source="group",
        session_id=f"aiocqhttp:group:99{game_type}",
        platform="aiocqhttp",
        group_id="999888",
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
        qq="81099",
        display_name="迟到丙",
    )
    return room, client_a, client_b, spectator, late_joiner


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


def test_v10_registry_aliases_tool_doc_admin_console_and_strict_csp(
    tmp_path: Path,
) -> None:
    assert PLUGIN_VERSION == "0.20.0"
    assert PARTY_V10_GAMES == (
        "werewolf",
        "avalon",
        "undercover",
        "uno",
        "draw_relay",
        "texas_holdem",
    )
    assert PARTY_V10_GAME_TYPES == PARTY_V10_GAMES
    assert len(SUPPORTED_GAMES) == 94
    assert len(GAME_CATALOG) == 94
    assert len(BADGE_DEFINITIONS) == 67
    assert "games_v10.js" in GameRoomServer.ASSETS
    assert "v10.css" in GameRoomServer.ASSETS

    # create_room_tool.__doc__ stays compact (< 860 chars across 48 games) and exposes all 6 v10 games
    doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(doc) < 860
    for key in PARTY_V10_GAMES:
        assert key in doc

    # QQ natural-language aliases & Web chat switching
    alias_cases = [
        ("月影狼人杀", "werewolf"),
        ("狼人杀", "werewolf"),
        ("天黑请闭眼", "werewolf"),
        ("狼杀", "werewolf"),
        ("werewolf", "werewolf"),
        ("阿瓦隆", "avalon"),
        ("圆桌骑士", "avalon"),
        ("抵抗组织", "avalon"),
        ("avalon", "avalon"),
        ("谁是卧底", "undercover"),
        ("抓卧底", "undercover"),
        ("undercover", "undercover"),
        ("霓虹UNO", "uno"),
        ("乌诺", "uno"),
        ("优诺", "uno"),
        ("uno", "uno"),
        ("灵魂画手传声筒", "draw_relay"),
        ("画画传声筒", "draw_relay"),
        ("传声筒", "draw_relay"),
        ("gartic phone", "draw_relay"),
        ("draw_relay", "draw_relay"),
        ("星曜德州扑克", "texas_holdem"),
        ("德州扑克", "texas_holdem"),
        ("德扑", "texas_holdem"),
        ("holdem", "texas_holdem"),
        ("texas_holdem", "texas_holdem"),
    ]
    plugin = _make_plugin(tmp_path)
    dummy_room = SimpleNamespace(game_type="gomoku", game=None, status="finished")
    for alias, expected in alias_cases:
        assert GameCompanionPlugin._game_type(alias) == expected
        act, opts = plugin._room_chat_action(dummy_room, f"换{alias}")
        assert act == "switch_game", f"Alias '{alias}' failed chat switch"
        assert opts["game_type"] == expected

    # Strict CSP checks on web/index.html, web/games_v10.js, web/v10.css
    index_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    games_v10_js = (ROOT / "web" / "games_v10.js").read_text(encoding="utf-8")
    v10_css = (ROOT / "web" / "v10.css").read_text(encoding="utf-8")

    assert "https://" not in index_html
    assert "<script>" not in index_html
    assert "<style" not in index_html.lower()
    assert not re.search(r"\bstyle\s*=", index_html, flags=re.IGNORECASE)
    assert "切换游戏" not in index_html
    assert "games_v10.js" in index_html
    assert "v10.css" in index_html
    for stage_id in (
        "werewolfStage",
        "avalonStage",
        "undercoverStage",
        "unoStage",
        "drawRelayStage",
        "texasHoldemStage",
    ):
        assert f'id="{stage_id}"' in index_html

    assert "https://" not in games_v10_js
    assert ".style" not in games_v10_js
    assert 'setAttribute("style"' not in games_v10_js
    assert "setAttribute('style'" not in games_v10_js
    assert "window.confirm" not in games_v10_js

    assert "https://" not in v10_css
    assert v10_css.count("{") == v10_css.count("}")
    assert v10_css.count("{") > 100

    # Admin console manager.js registration check
    admin_js = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(encoding="utf-8")
    for key, label, icon, cat in (
        ("werewolf", "月影狼人杀", "moon", "party"),
        ("avalon", "阿瓦隆", "shield", "party"),
        ("undercover", "谁是卧底", "eye-off", "party"),
        ("uno", "霓虹UNO", "flame", "cards"),
        ("draw_relay", "灵魂画手传声筒", "brush", "party"),
        ("texas_holdem", "星曜德州扑克", "spade", "cards"),
    ):
        assert f'["{key}", "{label}"]' in admin_js
        assert f'{key}: {{ label: "{label}", icon: "{icon}", category: "{cat}"' in admin_js


@pytest.mark.asyncio
async def test_v10_assets_lobby_midgame_join_block_ai_fill_and_admin_settings(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)

    # Admin Console 62-game settings round-trip + invalid rejection
    snap = plugin._game_settings_snapshot()
    assert len(snap["games"]) == 94
    changes = plugin._validated_game_settings(
        {
            "games": {
                "werewolf": {
                    "enabled": True,
                    "default_preset": "9p_std",
                    "ai_speech_mode": "rule",
                },
                "undercover": {"enabled": True, "ai_speech_mode": "rule"},
                "uno": {"enabled": True, "stack_draw": False},
                "texas_holdem": {
                    "enabled": True,
                    "starting_chips": 2000,
                    "max_hands": 12,
                },
                "avalon": {"enabled": False},
            }
        }
    )
    await plugin._persist_game_settings(plugin._game_settings_config_patch(changes))
    plugin._apply_game_settings_runtime()
    assert plugin.manager.werewolf_default_preset == "9p_std"
    assert plugin.manager.werewolf_ai_speech_mode == "rule"
    assert plugin.manager.undercover_ai_speech_mode == "rule"
    assert plugin.manager.uno_stack_draw is False
    assert plugin.manager.texas_holdem_starting_chips == 2000
    assert plugin.manager.texas_holdem_max_hands == 12
    assert plugin.manager.game_enabled("avalon") is False
    plugin.manager.enabled_games["avalon"] = True

    with pytest.raises(ValueError):
        plugin._validated_game_settings(
            {"games": {"werewolf": {"default_preset": "99p_broken"}}}
        )
    with pytest.raises(ValueError):
        plugin._validated_game_settings(
            {"games": {"texas_holdem": {"starting_chips": 50}}}
        )

    # Multi-client lobby claim + AI fill with room.bot_name + mid-game join block + assets 200
    room, client_a, client_b, spectator, late_joiner = await _setup_party_lobby(
        plugin, "werewolf", bot_name="星铃"
    )
    async with TestClient(TestServer(server._build_app())) as client:
        for asset in ("games_v10.js", "v10.css"):
            r_asset = await client.get(f"/assets/{asset}")
            assert r_asset.status == 200

        # Client A claims -> setup lobby (does NOT auto-start party game!)
        r_claim_a = await client.post(
            f"/api/room/{room.access_token}/claim",
            json={"visitor_token": client_a.token, "side": ""},
            headers=_headers(client),
        )
        assert r_claim_a.status == 200
        st_a = (await r_claim_a.json())["data"]["room"]
        assert st_a["status"] == "setup"
        assert st_a["is_host"] is True

        # Client B claims -> joins roster, not host
        r_claim_b = await client.post(
            f"/api/room/{room.access_token}/claim",
            json={"visitor_token": client_b.token, "side": ""},
            headers=_headers(client),
        )
        assert r_claim_b.status == 200
        st_b = (await r_claim_b.json())["data"]["room"]
        assert st_b["status"] == "setup"
        assert st_b["is_host"] is False
        assert st_b["multiplayer_enabled"] is True
        assert len(st_b["player_numbers"]) == 2
        assert st_b["player_capacity"] == 9

        # Host starts 6p game via /start -> AI fill uses room.bot_name ("星铃") for first AI!
        r_start = await client.post(
            f"/api/room/{room.access_token}/start",
            json={
                "visitor_token": client_a.token,
                "options": {
                    "preset": "6p_fast",
                    "target_players": 6,
                    "fill_ai": True,
                    "ai_speech_mode": "rule",
                },
            },
            headers=_headers(client),
        )
        assert r_start.status == 200
        assert room.status == "active"
        assert isinstance(room.game, WerewolfGame)
        assert len(room.game.seats) == 6
        ai_seats = [s for s in room.game.seats if s.is_ai]
        assert len(ai_seats) == 4
        assert ai_seats[0].name == "星铃"

        # Mid-game join attempt by Client C MUST be blocked!
        r_late = await client.post(
            f"/api/room/{room.access_token}/claim",
            json={"visitor_token": late_joiner.token, "side": ""},
            headers=_headers(client),
        )
        assert r_late.status == 400
        late_body = await r_late.json()
        assert "进行中" in str(late_body.get("message") or late_body.get("error") or late_body)

        # CSRF check: missing Origin rejected with 403
        r_no_origin = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={"visitor_token": client_a.token, "action": "speak", "text": "hi"},
        )
        assert r_no_origin.status == 403

        # Spectator action rejected with 403
        r_spec_act = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={"visitor_token": spectator.token, "action": "speak", "text": "偷发言"},
            headers=_headers(client),
        )
        assert r_spec_act.status == 403


@pytest.mark.asyncio
async def test_v10_werewolf_http_multiclient_privacy_llm_speech_rule_toggle_and_stats(
    tmp_path: Path,
) -> None:
    def _ww_llm(_sys: str, user_prompt: str) -> str:
        # Extract AI seat IDs from prompt (e.g. "- ai_1 (...")
        ids = re.findall(r"-\s+(ai_\d+)\s+\(", user_prompt)
        return json.dumps(
            {sid: f"我是冷静推理的好人，建议大家集中听一下发言再投票（{sid}）。" for sid in ids},
            ensure_ascii=False,
        )

    provider = _FakeProvider(reply_fn=_ww_llm)
    plugin = _make_plugin(tmp_path, provider=provider)
    server = _make_server(plugin)
    room, client_a, client_b, spectator, _ = await _setup_party_lobby(
        plugin, "werewolf", qq_a="82001", qq_b="82002"
    )

    async with TestClient(TestServer(server._build_app())) as client:
        for tok in (client_a.token, client_b.token):
            r = await client.post(
                f"/api/room/{room.access_token}/claim",
                json={"visitor_token": tok, "side": ""},
                headers=_headers(client),
            )
            assert r.status == 200

        r_start = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={
                "visitor_token": client_a.token,
                "action": "start",
                "preset": "6p_fast",
                "target_players": 6,
                "fill_ai": True,
                "ai_speech_mode": "llm",
            },
            headers=_headers(client),
        )
        assert r_start.status == 200
        assert isinstance(room.game, WerewolfGame)
        game = room.game
        # Drain any background task spawned by random opening roles before pinning deterministic test state
        await _drain_tasks(plugin)
        provider.calls.clear()

        # Pin deterministic roles so Client A = Werewolf, Client B = Seer for true multi-client privacy verification!
        seat_a = next(s for s in game.seats if s.visitor_number == client_a.number)
        seat_b = next(s for s in game.seats if s.visitor_number == client_b.number)
        ai_seats = [s for s in game.seats if s.is_ai]
        seat_a.role = "werewolf"
        seat_b.role = "seer"
        ai_seats[0].role = "werewolf"
        ai_seats[1].role = "witch"
        ai_seats[2].role = "villager"
        ai_seats[3].role = "villager"
        for s in game.seats:
            s.alive = True
        game.phase = "night_act"
        game.round = 1
        game._antidote_available = True
        game._poison_available = True
        game._wolf_votes = {}
        game._wolf_human_submitted = set()
        game._seer_checked_tonight = False
        game._ai_spoken_this_round = set()
        game._speeches_this_round = []

        # Wolf A sends secret wolf_chat via HTTP
        secret_wolf_msg = "绝密狼语_今晚刀村民"
        r_wc = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={
                "visitor_token": client_a.token,
                "action": "wolf_chat",
                "text": secret_wolf_msg,
            },
            headers=_headers(client),
        )
        assert r_wc.status == 200

        # TRUE MULTI-CLIENT HTTP /state PRIVACY CHECK: Client A vs Client B vs Spectator + Admin + Live State!
        st_a = await _get_state(client, room.access_token, client_a.token)
        st_b = await _get_state(client, room.access_token, client_b.token)
        st_s = await _get_state(client, room.access_token, spectator.token)

        assert st_a["game"]["my_intel"]["role"] == "werewolf"
        assert secret_wolf_msg in json.dumps(st_a["game"], ensure_ascii=False)
        assert st_b["game"]["my_intel"]["role"] == "seer"
        assert secret_wolf_msg not in json.dumps(st_b["game"], ensure_ascii=False)
        assert st_s["game"]["my_intel"] == {}
        assert all(s["role"] == "hidden" for s in st_s["game"]["seats"])
        assert secret_wolf_msg not in json.dumps(st_s["game"], ensure_ascii=False)
        assert secret_wolf_msg not in json.dumps(room.admin_snapshot(), ensure_ascii=False)
        live_blob = "\n".join(plugin._live_game_state(room)) + plugin._private_qq_room_state(room)
        assert secret_wolf_msg not in live_blob

        # Complete night_act (Wolf A kills ai_seats[2], Seer B checks Wolf A) -> AI witch resolves -> day_speak -> async LLM speech!
        r_kill = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={
                "visitor_token": client_a.token,
                "action": "night_kill",
                "target_seat_id": ai_seats[2].seat_id,
            },
            headers=_headers(client),
        )
        assert r_kill.status == 200
        r_check = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={
                "visitor_token": client_b.token,
                "action": "seer_check",
                "target_seat_id": seat_a.seat_id,
            },
            headers=_headers(client),
        )
        assert r_check.status == 200
        assert game.phase == "day_speak"

        # Await async party_ai_speeches_needed task -> verify batched LLM speeches committed!
        await _drain_tasks(plugin)
        ww_batch_calls = [
            c for c in provider.calls if "多角色AI发言编剧" in c["system_prompt"]
        ]
        assert len(ww_batch_calls) == 1
        assert len(game.snapshot()["speeches_this_round"]) >= 3

        # Rule toggle via HTTP switches mode to "rule"
        r_rule = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={
                "visitor_token": client_a.token,
                "action": "set_speech_mode",
                "mode": "rule",
            },
            headers=_headers(client),
        )
        assert r_rule.status == 200
        assert game.ai_speech_mode == "rule"

        # Drive Good victory via day_vote exiling last living wolf (first mark ai wolf dead)
        ai_seats[0].alive = False
        r_adv = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={"visitor_token": client_b.token, "action": "advance_to_vote"},
            headers=_headers(client),
        )
        assert r_adv.status == 200
        assert game.phase == "day_vote"
        # Pre-seed AI votes onto Wolf A so Wolf A is deterministically exiled!
        for s in game.seats:
            if s.is_ai and s.alive:
                game._day_votes[s.seat_id] = seat_a.seat_id
        r_va = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={
                "visitor_token": client_a.token,
                "action": "vote",
                "target_seat_id": seat_b.seat_id,
            },
            headers=_headers(client),
        )
        assert r_va.status == 200
        r_vb = await client.post(
            f"/api/room/{room.access_token}/werewolf/action",
            json={
                "visitor_token": client_b.token,
                "action": "vote",
                "target_seat_id": seat_a.seat_id,
            },
            headers=_headers(client),
        )
        assert r_vb.status == 200
        assert room.status == "finished"
        assert game.winner == "good"

    # Per-QQ career stats: Seer B (82002) won -> unlocked werewolf_hunter; Wolf A (82001) lost!
    prof_b = plugin.stats_store.get_profile("82002")
    prof_a = plugin.stats_store.get_profile("82001")
    assert prof_b["per_game"]["werewolf"]["wins"] == 1
    assert "werewolf_hunter" in _unlocked_badge_ids(prof_b)
    assert prof_a["per_game"]["werewolf"]["losses"] == 1
    assert "werewolf_hunter" not in _unlocked_badge_ids(prof_a)


@pytest.mark.asyncio
async def test_v10_all_remaining_five_games_http_privacy_and_all_7_party_badges(
    tmp_path: Path,
) -> None:
    def _uc_llm(_sys: str, user_prompt: str) -> str:
        ids = re.findall(r"-\s+(ai_\d+)\s+\(", user_prompt)
        return json.dumps(
            {sid: f"这个在日常生活里大家都很熟悉，特征鲜明（{sid}）。" for sid in ids},
            ensure_ascii=False,
        )

    provider = _FakeProvider(reply_fn=_uc_llm)
    plugin = _make_plugin(tmp_path, provider=provider)
    server = _make_server(plugin)
    hero_qq = "83001"
    peer_qq = "83002"

    # Pre-record werewolf win for hero_qq (already verified live in test above) so hero unlocks party_host on 6th game!
    plugin.stats_store.record_match(hero_qq, "房主甲", "werewolf", "win")

    async with TestClient(TestServer(server._build_app())) as client:
        # ---- 1. AVALON HTTP flow + multi-client vision privacy + avalon_knight ----
        room_av, av_a, av_b, av_spec, _ = await _setup_party_lobby(
            plugin, "avalon", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (av_a.token, av_b.token):
            assert (
                await client.post(
                    f"/api/room/{room_av.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_av.access_token}/avalon/action",
                json={
                    "visitor_token": av_a.token,
                    "action": "start",
                    "target_players": 5,
                    "fill_ai": True,
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(room_av.game, AvalonGame)
        av_g = room_av.game
        # Multi-client /state privacy check
        av_sa = await _get_state(client, room_av.access_token, av_a.token)
        av_sb = await _get_state(client, room_av.access_token, av_b.token)
        av_ss = await _get_state(client, room_av.access_token, av_spec.token)
        assert av_sa["game"]["my_intel"]["role"] != "hidden"
        assert av_sb["game"]["my_intel"]["role"] != "hidden"
        assert av_ss["game"]["my_intel"] == {}
        assert all(s["role"] == "hidden" for s in av_ss["game"]["seats"])
        assert "merlin" not in json.dumps(room_av.admin_snapshot())

        # Drive clean assassination miss so Hero (Merlin) wins via HTTP!
        seat_av_a = next(s for s in av_g.seats if s.visitor_number == av_a.number)
        seat_av_b = next(s for s in av_g.seats if s.visitor_number == av_b.number)
        ai_av = [s for s in av_g.seats if s.is_ai]
        seat_av_a.role = "merlin"
        seat_av_b.role = "assassin"
        ai_av[0].role = "percival"
        ai_av[1].role = "loyal"
        ai_av[2].role = "morgana"
        av_g.good_wins = 3
        av_g.phase = "assassinate"

        r_assass = await client.post(
            f"/api/room/{room_av.access_token}/avalon/action",
            json={
                "visitor_token": av_b.token,
                "action": "assassinate",
                "target_seat_id": ai_av[1].seat_id,  # misses Merlin -> Good (Hero) wins!
            },
            headers=_headers(client),
        )
        assert r_assass.status == 200
        assert room_av.status == "finished"
        assert av_g.winner == "good"
        assert "avalon_knight" in _unlocked_badge_ids(plugin.stats_store.get_profile(hero_qq))

        # ---- 2. UNDERCOVER HTTP flow + multi-client word privacy + LLM speech + undercover_ace ----
        room_uc, uc_a, uc_b, uc_spec, _ = await _setup_party_lobby(
            plugin, "undercover", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (uc_a.token, uc_b.token):
            assert (
                await client.post(
                    f"/api/room/{room_uc.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_uc.access_token}/undercover/action",
                json={
                    "visitor_token": uc_a.token,
                    "action": "start",
                    "target_players": 4,
                    "fill_ai": True,
                    "custom_civilian_word": "月光宝盒",
                    "custom_undercover_word": "星辰魔方",
                    "ai_speech_mode": "llm",
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(room_uc.game, UndercoverGame)
        uc_g = room_uc.game
        await _drain_tasks(plugin)
        uc_batch_calls = [
            c for c in provider.calls if "多角色AI线索编剧" in c["system_prompt"]
        ]
        assert len(uc_batch_calls) == 1  # Async LLM clues ran ONCE in a batch for AI seats!

        # Pin A=civilian, B=undercover for multi-client word isolation verification
        seat_uc_a = next(s for s in uc_g.seats if s.visitor_number == uc_a.number)
        seat_uc_b = next(s for s in uc_g.seats if s.visitor_number == uc_b.number)
        ai_uc = [s for s in uc_g.seats if s.is_ai]
        seat_uc_a.role, seat_uc_a.word = "civilian", "月光宝盒"
        seat_uc_b.role, seat_uc_b.word = "undercover", "星辰魔方"
        for ai_s in ai_uc:
            ai_s.role, ai_s.word = "civilian", "月光宝盒"

        uc_sa = await _get_state(client, room_uc.access_token, uc_a.token)
        uc_sb = await _get_state(client, room_uc.access_token, uc_b.token)
        uc_ss = await _get_state(client, room_uc.access_token, uc_spec.token)
        assert uc_sa["game"]["my_intel"]["my_word"] == "月光宝盒"
        assert "星辰魔方" not in json.dumps(uc_sa["game"], ensure_ascii=False)
        assert uc_sb["game"]["my_intel"]["my_word"] == "星辰魔方"
        assert "月光宝盒" not in json.dumps(uc_sb["game"], ensure_ascii=False)
        assert "月光宝盒" not in json.dumps(uc_ss["game"], ensure_ascii=False)
        assert "星辰魔方" not in json.dumps(uc_ss["game"], ensure_ascii=False)
        assert "月光宝盒" not in json.dumps(room_uc.admin_snapshot(), ensure_ascii=False)

        # Toggle rule mode via HTTP
        assert (
            await client.post(
                f"/api/room/{room_uc.access_token}/undercover/action",
                json={"visitor_token": uc_a.token, "action": "set_speech_mode", "mode": "rule"},
                headers=_headers(client),
            )
        ).status == 200
        assert uc_g.ai_speech_mode == "rule"

        # Humans speak -> enters vote -> eliminate undercover B -> Civilians (Hero) win!
        for tok, clue in ((uc_a.token, "古代神话里很有名的容器"), (uc_b.token, "立体几何结构还能转动")):
            assert (
                await client.post(
                    f"/api/room/{room_uc.access_token}/undercover/action",
                    json={"visitor_token": tok, "action": "speak", "text": clue},
                    headers=_headers(client),
                )
            ).status == 200
        assert uc_g.phase == "vote"
        for ai_s in ai_uc:
            uc_g._votes[ai_s.seat_id] = seat_uc_b.seat_id
        assert (
            await client.post(
                f"/api/room/{room_uc.access_token}/undercover/action",
                json={"visitor_token": uc_a.token, "action": "vote", "target_seat_id": seat_uc_b.seat_id},
                headers=_headers(client),
            )
        ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_uc.access_token}/undercover/action",
                json={"visitor_token": uc_b.token, "action": "vote", "target_seat_id": seat_uc_a.seat_id},
                headers=_headers(client),
            )
        ).status == 200
        assert room_uc.status == "finished"
        assert uc_g.winner == "civilians"
        assert "undercover_ace" in _unlocked_badge_ids(plugin.stats_store.get_profile(hero_qq))

        # ---- 3. UNO HTTP flow + multi-client hand privacy + uno_champion ----
        room_uno, uno_a, uno_b, uno_spec, _ = await _setup_party_lobby(
            plugin, "uno", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (uno_a.token, uno_b.token):
            assert (
                await client.post(
                    f"/api/room/{room_uno.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_uno.access_token}/uno/action",
                json={
                    "visitor_token": uno_a.token,
                    "action": "start",
                    "target_players": 3,
                    "fill_ai": True,
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(room_uno.game, UnoGame)
        uno_g = room_uno.game
        uno_g.current_index = 0
        uno_g.discard_pile = [UnoCard("top_u", "red", "5")]
        uno_g.active_color = "red"
        uno_g.seats[0].hand = [UnoCard("hero_secret_card", "red", "9")]
        uno_g.seats[1].hand = [UnoCard("peer_secret_card", "blue", "3")]

        u_sa = await _get_state(client, room_uno.access_token, uno_a.token)
        u_sb = await _get_state(client, room_uno.access_token, uno_b.token)
        u_ss = await _get_state(client, room_uno.access_token, uno_spec.token)
        assert "hero_secret_card" in json.dumps(u_sa["game"])
        assert "peer_secret_card" not in json.dumps(u_sa["game"])
        assert "hero_secret_card" not in json.dumps(u_sb["game"])
        assert "hero_secret_card" not in json.dumps(u_ss["game"])
        assert "hero_secret_card" not in json.dumps(room_uno.admin_snapshot())

        r_uno_win = await client.post(
            f"/api/room/{room_uno.access_token}/uno/action",
            json={
                "visitor_token": uno_a.token,
                "action": "play_card",
                "card_id": "hero_secret_card",
            },
            headers=_headers(client),
        )
        assert r_uno_win.status == 200
        assert room_uno.status == "finished"
        assert uno_g.human_won(uno_a.number) is True
        assert "uno_champion" in _unlocked_badge_ids(plugin.stats_store.get_profile(hero_qq))

        # ---- 4. DRAW RELAY HTTP flow + multi-client task privacy + cinema + draw_relay_artist ----
        room_dr, dr_a, dr_b, dr_spec, _ = await _setup_party_lobby(
            plugin, "draw_relay", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (dr_a.token, dr_b.token):
            assert (
                await client.post(
                    f"/api/room/{room_dr.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_dr.access_token}/draw_relay/action",
                json={
                    "visitor_token": dr_a.token,
                    "action": "start",
                    "target_players": 3,
                    "fill_ai": True,
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(room_dr.game, DrawRelayGame)
        dr_g = room_dr.game

        for tok, txt in ((dr_a.token, "房主秘题_火龙吃冰"), (dr_b.token, "好友秘题_企鹅冲浪")):
            assert (
                await client.post(
                    f"/api/room/{room_dr.access_token}/draw_relay/action",
                    json={"visitor_token": tok, "action": "submit_prompt", "text": txt},
                    headers=_headers(client),
                )
            ).status == 200
        assert dr_g.phase == "draw"

        # Strict per-viewer draw task isolation via /state!
        dr_sa = await _get_state(client, room_dr.access_token, dr_a.token)
        dr_sb = await _get_state(client, room_dr.access_token, dr_b.token)
        dr_ss = await _get_state(client, room_dr.access_token, dr_spec.token)
        assert dr_sa["game"]["chains"] == []
        assert dr_sa["game"]["my_task"]["input_text"] != dr_sb["game"]["my_task"]["input_text"]
        assert dr_ss["game"]["my_task"] is None
        assert "房主秘题_火龙吃冰" not in json.dumps(dr_ss["game"], ensure_ascii=False)

        strokes = [{"color": "#10b981", "width": 5, "points": [[40, 40], [220, 180]]}]
        for tok in (dr_a.token, dr_b.token):
            assert (
                await client.post(
                    f"/api/room/{room_dr.access_token}/draw_relay/action",
                    json={"visitor_token": tok, "action": "submit_drawing", "strokes": strokes},
                    headers=_headers(client),
                )
            ).status == 200
        assert dr_g.phase == "guess"
        for tok, guess in ((dr_a.token, "绿色巨龙"), (dr_b.token, "海浪企鹅")):
            assert (
                await client.post(
                    f"/api/room/{room_dr.access_token}/draw_relay/action",
                    json={"visitor_token": tok, "action": "submit_guess", "text": guess},
                    headers=_headers(client),
                )
            ).status == 200
        assert dr_g.phase == "cinema"
        assert (
            await client.post(
                f"/api/room/{room_dr.access_token}/draw_relay/action",
                json={"visitor_token": dr_a.token, "action": "cinema_next"},
                headers=_headers(client),
            )
        ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_dr.access_token}/draw_relay/action",
                json={"visitor_token": dr_a.token, "action": "finish_cinema"},
                headers=_headers(client),
            )
        ).status == 200
        assert room_dr.status == "finished"
        assert "draw_relay_artist" in _unlocked_badge_ids(plugin.stats_store.get_profile(hero_qq))

        # ---- 5. TEXAS HOLD'EM HTTP flow + multi-client hole-card privacy + texas_shark + party_host ----
        room_th, th_a, th_b, th_spec, _ = await _setup_party_lobby(
            plugin, "texas_holdem", qq_a=hero_qq, qq_b=peer_qq
        )
        for tok in (th_a.token, th_b.token):
            assert (
                await client.post(
                    f"/api/room/{room_th.access_token}/claim",
                    json={"visitor_token": tok, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
        assert (
            await client.post(
                f"/api/room/{room_th.access_token}/texas_holdem/action",
                json={
                    "visitor_token": th_a.token,
                    "action": "start",
                    "target_players": 2,
                    "fill_ai": False,
                    "starting_chips": 500,
                    "max_hands": 3,
                },
                headers=_headers(client),
            )
        ).status == 200
        assert isinstance(room_th.game, TexasHoldemGame)
        th_g = room_th.game
        th_g.seats[0].hole_cards = [PokerCard(14, "S"), PokerCard(14, "H")]
        th_g.seats[1].hole_cards = [PokerCard(2, "C"), PokerCard(7, "D")]

        # Strict hole-card isolation via /state!
        th_sa = await _get_state(client, room_th.access_token, th_a.token)
        th_sb = await _get_state(client, room_th.access_token, th_b.token)
        th_ss = await _get_state(client, room_th.access_token, th_spec.token)
        assert {c["id"] for c in th_sa["game"]["my_cards"]} == {"AS", "AH"}
        assert '"2C"' not in json.dumps(th_sa["game"])
        assert {c["id"] for c in th_sb["game"]["my_cards"]} == {"2C", "7D"}
        assert '"AS"' not in json.dumps(th_sb["game"])
        assert th_ss["game"]["my_cards"] == []
        assert '"AS"' not in json.dumps(th_ss["game"])
        assert '"AS"' not in json.dumps(room_th.admin_snapshot())

        # Give Hero chip lead and end_match via HTTP -> crowns Hero champion!
        th_g.seats[0].chips += 200
        th_g.seats[1].chips -= 200
        r_th_end = await client.post(
            f"/api/room/{room_th.access_token}/texas_holdem/action",
            json={"visitor_token": th_a.token, "action": "end_match"},
            headers=_headers(client),
        )
        assert r_th_end.status == 200
        assert room_th.status == "finished"

    # Verify ALL 7 new badges unlocked on hero_qq (including mythic party_host)!
    hero_profile = plugin.stats_store.get_profile(hero_qq)
    unlocked = _unlocked_badge_ids(hero_profile)
    for badge_id in (
        "werewolf_hunter",
        "avalon_knight",
        "undercover_ace",
        "uno_champion",
        "draw_relay_artist",
        "texas_shark",
        "party_host",
    ):
        assert badge_id in unlocked, f"Expected badge '{badge_id}' unlocked for {hero_qq}"
    assert hero_profile["total_badge_count"] == 67


@pytest.mark.asyncio
async def test_v10_game_switch_command_supports_all_party_aliases(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    plugin._ensure_public_access = AsyncMock()
    plugin._room_url = lambda room: f"http://127.0.0.1:6331/room/{room.access_token}"
    room = await plugin.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:84001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="84001",
        creator_name="派对玩家",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )
    room.status = "finished"

    event = SimpleNamespace(
        unified_msg_origin=room.session_id,
        get_sender_id=lambda: "84001",
        plain_result=lambda text: text,
    )
    for phrase, expected in (
        ("狼人杀", "werewolf"),
        ("阿瓦隆", "avalon"),
        ("谁是卧底", "undercover"),
        ("霓虹UNO", "uno"),
        ("画画传声筒", "draw_relay"),
        ("德州扑克", "texas_holdem"),
    ):
        outputs = [
            msg async for msg in plugin.game_switch_command(event, phrase, "")
        ]
        assert outputs
        assert room.game_type == expected
        assert "已将当前房间切换为" in outputs[0]
