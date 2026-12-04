from __future__ import annotations

import asyncio
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.custom_board import CustomBoardGame, CustomBoardStore
from astrbot_plugin_game_companion.fate_roulette import FateRouletteGame
from astrbot_plugin_game_companion.liars_bar import LiarsBarGame
from astrbot_plugin_game_companion.ludo import LudoGame
from astrbot_plugin_game_companion.main import GAME_CATALOG, GameCompanionPlugin
from astrbot_plugin_game_companion.old_maid import OldMaidGame
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import PlayerStatsStore
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareGame, TruthOrDareStore


class _FakeProvider:
    def __init__(self, reply: str = "好的，我来认真回答！") -> None:
        self.reply = reply
        self.calls: list[dict[str, str]] = []

    async def text_chat(self, *, prompt: str, system_prompt: str = "", **_kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        return SimpleNamespace(completion_text=self.reply)


def _make_plugin(
    tmp_path: Path, provider: _FakeProvider | None = None
) -> GameCompanionPlugin:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: provider,
        persona_manager=None,
        conversation_manager=None,
    )
    plugin.config = {}
    plugin.plugin_root = Path(__file__).resolve().parents[1]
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
        web_root=Path(__file__).resolve().parents[1] / "web",
    )


def _headers(client: TestClient) -> dict[str, str]:
    return {"Origin": str(client.make_url("/")).rstrip("/")}


async def _setup_room_with_player_and_anon(
    plugin: GameCompanionPlugin, game_type: str, qq: str = "50001"
):
    room = await plugin.manager.create_room(
        source="private",
        session_id=f"aiocqhttp:private:{qq}",
        platform="aiocqhttp",
        group_id="",
        creator_qq=qq,
        creator_name="测试玩家",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
    )
    player = await plugin.manager.join(room)
    anon = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=player.binding_token,
        qq=qq,
        display_name="测试玩家",
    )
    await plugin.manager.claim_and_start(room, player.token, "")
    return room, player, anon


@pytest.mark.asyncio
async def test_fate_roulette_http_flow_and_privacy(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room_with_player_and_anon(
        plugin, "fate_roulette", "50001"
    )
    assert isinstance(room.game, FateRouletteGame)
    room.game.human_items = ["magnifier", "overload"]

    async with TestClient(TestServer(server._build_app())) as client:
        # Use magnifier -> player sees peeked_shell; spectator MUST NOT!
        r_peek = await client.post(
            f"/api/room/{room.access_token}/fate_roulette/action",
            json={"visitor_token": player.token, "action": "use_item", "slot_index": 0},
            headers=_headers(client),
        )
        assert r_peek.status == 200
        p_game = (await r_peek.json())["data"]["room"]["game"]
        assert p_game["peeked_shell"] in {"live", "blank"}
        assert "_chamber" not in p_game

        s_game = room.public_snapshot(anon.token)["game"]
        assert s_game["peeked_shell"] == ""

        admin_snap = room.admin_snapshot()
        assert "peeked_shell" not in json.dumps(admin_snap)
        assert admin_snap["fate_roulette_progress"]["max_hp"] == 4

        # Use ejector & shoot self -> verify accurate system messages
        room.game.human_items = ["ejector"]
        room.game._chamber = ["blank", "blank", "live"]  # type: ignore[attr-defined]
        r_ej = await client.post(
            f"/api/room/{room.access_token}/fate_roulette/action",
            json={"visitor_token": player.token, "action": "use_item", "slot_index": 0},
            headers=_headers(client),
        )
        assert r_ej.status == 200
        assert any("弹出一发空弹" in str(m.get("content") or "") for m in room.messages)

        r_self = await client.post(
            f"/api/room/{room.access_token}/fate_roulette/action",
            json={"visitor_token": player.token, "action": "shoot", "target": "self"},
            headers=_headers(client),
        )
        assert r_self.status == 200
        assert any(
            "玩家朝自己扣动扳机：空弹" in str(m.get("content") or "")
            for m in room.messages
        )

        # Shoot opponent -> executes shot and Bot turn loop cleanly
        r_shoot = await client.post(
            f"/api/room/{room.access_token}/fate_roulette/action",
            json={"visitor_token": player.token, "action": "shoot", "target": "opponent"},
            headers=_headers(client),
        )
        assert r_shoot.status == 200
        s_data = (await r_shoot.json())["data"]
        assert s_data["event"]["action"] == "shoot"


@pytest.mark.asyncio
async def test_ludo_http_flow_and_admin_progress(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, _anon = await _setup_room_with_player_and_anon(
        plugin, "ludo", "50002"
    )
    assert isinstance(room.game, LudoGame)

    async with TestClient(TestServer(server._build_app())) as client:
        r_roll = await client.post(
            f"/api/room/{room.access_token}/ludo/action",
            json={"visitor_token": player.token, "action": "roll"},
            headers=_headers(client),
        )
        assert r_roll.status == 200
        d = (await r_roll.json())["data"]
        assert d["event"]["action"] == "roll"
        if d["room"]["game"]["phase"] == "move" and d["room"]["game"]["legal_plane_indices"]:
            idx = d["room"]["game"]["legal_plane_indices"][0]
            r_move = await client.post(
                f"/api/room/{room.access_token}/ludo/action",
                json={"visitor_token": player.token, "action": "move", "plane_index": idx},
                headers=_headers(client),
            )
            assert r_move.status == 200
        assert room.admin_snapshot()["ludo_progress"]["planes_per_side"] == 2


@pytest.mark.asyncio
async def test_liars_bar_http_flow_and_privacy(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room_with_player_and_anon(
        plugin, "liars_bar", "50003"
    )
    assert isinstance(room.game, LiarsBarGame)

    p_snap = room.public_snapshot(player.token)["game"]
    s_snap = room.public_snapshot(anon.token)["game"]
    assert len(p_snap["human_hand"]) == 5
    assert s_snap["human_hand"] == []
    assert "bot_hand" not in p_snap
    assert "lethal_chamber" not in json.dumps(p_snap)
    admin_json = json.dumps(room.admin_snapshot())
    assert "bot_hand" not in admin_json and "lethal_chamber" not in admin_json

    async with TestClient(TestServer(server._build_app())) as client:
        r_play = await client.post(
            f"/api/room/{room.access_token}/liars_bar/action",
            json={"visitor_token": player.token, "action": "play", "card_indices": [0]},
            headers=_headers(client),
        )
        assert r_play.status == 200
        data = (await r_play.json())["data"]
        assert "bot_action" in data
        if data["room"]["game"]["phase"] == "playing":
            r_call = await client.post(
                f"/api/room/{room.access_token}/liars_bar/action",
                json={"visitor_token": player.token, "action": "call_liar"},
                headers=_headers(client),
            )
            assert r_call.status == 200
            c_game = (await r_call.json())["data"]["room"]["game"]
            assert c_game["phase"] in {"reveal", "finished"}
            assert c_game["last_reveal"] is not None


@pytest.mark.asyncio
async def test_old_maid_http_flow_and_privacy(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room_with_player_and_anon(
        plugin, "old_maid", "50004"
    )
    assert isinstance(room.game, OldMaidGame)

    p_snap = room.public_snapshot(player.token)["game"]
    s_snap = room.public_snapshot(anon.token)["game"]
    assert len(p_snap["human_hand"]) >= 2
    assert s_snap["human_hand"] == []
    assert "bot_hand" not in p_snap
    assert room.admin_snapshot()["old_maid_progress"]["bot_card_count"] >= 2

    async with TestClient(TestServer(server._build_app())) as client:
        r_shuf = await client.post(
            f"/api/room/{room.access_token}/old_maid/action",
            json={"visitor_token": player.token, "action": "shuffle"},
            headers=_headers(client),
        )
        assert r_shuf.status == 200

        r_draw = await client.post(
            f"/api/room/{room.access_token}/old_maid/action",
            json={"visitor_token": player.token, "action": "draw", "slot_index": 0},
            headers=_headers(client),
        )
        assert r_draw.status == 200
        d = (await r_draw.json())["data"]
        assert d["event"]["action"] == "draw"


@pytest.mark.asyncio
async def test_custom_board_http_diy_templates_and_anon_gating(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room_with_player_and_anon(
        plugin, "custom_board", "50005"
    )
    assert isinstance(room.game, CustomBoardGame)

    async with TestClient(TestServer(server._build_app())) as client:
        # Edit a cell and switch preset
        r_edit = await client.post(
            f"/api/room/{room.access_token}/custom_board/action",
            json={
                "visitor_token": player.token,
                "action": "edit_cell",
                "index": 3,
                "title": "星光补给",
                "text": "互相夸夸一句！",
                "effect": "prompt",
                "value": 0,
            },
            headers=_headers(client),
        )
        assert r_edit.status == 200
        assert (await r_edit.json())["data"]["cell"]["title"] == "星光补给"

        template = room.game.export_template()
        template["name"] = "周末桌游夜"

        # Anonymous MUST get 403 when trying to save/import/delete templates
        r_anon_post = await client.post(
            f"/api/room/{room.access_token}/custom_board/templates",
            json={"visitor_token": anon.token, "action": "save", "template": template},
            headers=_headers(client),
        )
        assert r_anon_post.status == 403

        r_anon_get = await client.get(
            f"/api/room/{room.access_token}/custom_board/templates?visitor_token={anon.token}"
        )
        assert r_anon_get.status == 200
        anon_tpl_data = (await r_anon_get.json())["data"]
        assert anon_tpl_data["bound"] is False
        assert anon_tpl_data["templates"] == []
        assert len(anon_tpl_data["presets"]) == 2

        # Bound player saves & lists template cleanly
        r_save = await client.post(
            f"/api/room/{room.access_token}/custom_board/templates",
            json={"visitor_token": player.token, "action": "save", "template": template},
            headers=_headers(client),
        )
        assert r_save.status == 200
        save_data = (await r_save.json())["data"]
        assert save_data["saved"]["name"] == "周末桌游夜"
        assert save_data["template"]["id"] == save_data["saved"]["id"]

        # Make cells 1..6 prompt cells so human's first roll always lands on a real prompt!
        for idx in range(1, 7):
            room.game.edit_cell(
                idx, title="星光补给", text="互相夸夸一句！", effect="prompt", value=0
            )
        r_roll = await client.post(
            f"/api/room/{room.access_token}/custom_board/action",
            json={"visitor_token": player.token, "action": "roll"},
            headers=_headers(client),
        )
        assert r_roll.status == 200
        roll_data = (await r_roll.json())["data"]
        assert roll_data["prompt_events"]
        assert roll_data["prompt_events"][0]["cell"]["title"] == "星光补给"
        assert roll_data["prompt_events"][0]["cell"]["text"] == "互相夸夸一句！"
        # Paced turn state machine: roll ONLY moved human and paused in human_tile_event!
        assert roll_data["bot_events"] == []
        assert roll_data["room"]["game"]["turn_phase"] == "human_tile_event"
        assert roll_data["room"]["game"]["bot_pos"] == 0
        # Human landing on a prompt tile posts a clear system divider and MUST NOT
        # auto-fire a Bot LLM reply (which previously stole the player's prompt!).
        sys_msgs = [str(m.get("content") or "") for m in room.messages if m.get("role") == "system"]
        assert any("你踩中第" in msg and "星光补给" in msg for msg in sys_msgs)
        assert not [m for m in room.messages if m.get("role") == "bot"]
        assert not plugin._background_tasks

        # Spam-clicking roll while in human_tile_event MUST be rejected (HTTP 400)
        r_spam = await client.post(
            f"/api/room/{room.access_token}/custom_board/action",
            json={"visitor_token": player.token, "action": "roll"},
            headers=_headers(client),
        )
        assert r_spam.status == 400

        # Player chats in room -> prompt_replied flips True
        r_chat = await client.post(
            f"/api/room/{room.access_token}/chat",
            json={"visitor_token": player.token, "text": "你今天表现超棒！"},
            headers=_headers(client),
        )
        assert r_chat.status == 200
        assert (await r_chat.json())["data"]["room"]["game"]["prompt_replied"] is True

        # Ack advances cleanly to bot_roll
        r_ack = await client.post(
            f"/api/room/{room.access_token}/custom_board/action",
            json={"visitor_token": player.token, "action": "ack"},
            headers=_headers(client),
        )
        assert r_ack.status == 200
        assert (await r_ack.json())["data"]["room"]["game"]["turn_phase"] == "bot_roll"

        # Single paced bot_roll lands on prompt -> bot_tile_event -> awaiting_bot_reply
        r_broll = await client.post(
            f"/api/room/{room.access_token}/custom_board/action",
            json={"visitor_token": player.token, "action": "bot_roll"},
            headers=_headers(client),
        )
        assert r_broll.status == 200
        broll_data = (await r_broll.json())["data"]
        assert len(broll_data["bot_events"]) == 1
        assert broll_data["room"]["game"]["turn_phase"] == "bot_tile_event"
        assert broll_data["room"]["game"]["awaiting_bot_reply"] is True

        # Premature normal ack before Bot reply is blocked (HTTP 400); skip_event works!
        r_early_ack = await client.post(
            f"/api/room/{room.access_token}/custom_board/action",
            json={"visitor_token": player.token, "action": "ack"},
            headers=_headers(client),
        )
        assert r_early_ack.status == 400

        r_skip_ev = await client.post(
            f"/api/room/{room.access_token}/custom_board/action",
            json={"visitor_token": player.token, "action": "skip_event"},
            headers=_headers(client),
        )
        assert r_skip_ev.status == 200
        assert (await r_skip_ev.json())["data"]["room"]["game"]["turn_phase"] == "human_roll"


@pytest.mark.asyncio
async def test_truth_or_dare_http_bot_persona_and_custom_deck_gating(
    tmp_path: Path,
) -> None:
    provider = _FakeProvider("我最开心的是和你一起玩游戏的时候呀～")
    plugin = _make_plugin(tmp_path, provider=provider)
    server = _make_server(plugin)
    room, player, anon = await _setup_room_with_player_and_anon(
        plugin, "truth_or_dare", "50006"
    )
    if plugin._background_tasks:
        await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)
    provider.calls.clear()
    assert isinstance(room.game, TruthOrDareGame)

    async with TestClient(TestServer(server._build_app())) as client:
        # Anonymous cannot save custom deck (403)
        r_anon = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/decks",
            json={
                "visitor_token": anon.token,
                "action": "save",
                "deck": {"name": "越权卡组", "truths": ["测试"], "dares": ["测试"]},
            },
            headers=_headers(client),
        )
        assert r_anon.status == 403

        # Bound player saves custom deck
        r_save = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/decks",
            json={
                "visitor_token": player.token,
                "action": "save",
                "deck": {
                    "name": "闺蜜夜聊",
                    "truths": ["最近最想打卡的美食是什么？"],
                    "dares": ["给搭档写一句专属加油鼓励！"],
                },
            },
            headers=_headers(client),
        )
        assert r_save.status == 200
        deck_resp = (await r_save.json())["data"]
        deck_id = deck_resp["saved"]["id"]
        assert deck_resp["deck"]["id"] == deck_id

        # Switch to custom tier without deck_id auto-loads bound player's saved deck,
        # and explicit deck_id also works cleanly
        r_auto = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "set_tier", "tier": "custom"},
            headers=_headers(client),
        )
        assert r_auto.status == 200
        assert (await r_auto.json())["data"]["room"]["game"]["custom_card_counts"]["truths"] == 1

        r_tier = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={
                "visitor_token": player.token,
                "action": "set_tier",
                "tier": "custom",
                "deck_id": deck_id,
            },
            headers=_headers(client),
        )
        assert r_tier.status == 200

        # Pick Bot as target & draw Truth -> Bot triggers persona answer!
        r_pick = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "pick_target", "target": "bot"},
            headers=_headers(client),
        )
        assert r_pick.status == 200

        r_draw = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "choose_kind", "kind": "truth"},
            headers=_headers(client),
        )
        assert r_draw.status == 200
        draw_game = (await r_draw.json())["data"]["room"]["game"]
        assert draw_game["awaiting_bot_reply"] is True
        assert draw_game["can_complete"] is False

        # Premature completion BEFORE Bot finishes replying is strictly blocked (HTTP 400)
        if not room.game.bot_replied:
            r_premature = await client.post(
                f"/api/room/{room.access_token}/truth_or_dare/action",
                json={"visitor_token": player.token, "action": "complete"},
                headers=_headers(client),
            )
            assert r_premature.status == 400

        if plugin._background_tasks:
            await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)
        assert len(provider.calls) == 1
        assert "真心话" in provider.calls[0]["prompt"]
        assert room.game.bot_replied is True
        assert room.game.awaiting_bot_reply is False
        assert room.game.can_complete is True

        # Complete round now succeeds!
        r_comp = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "complete"},
            headers=_headers(client),
        )
        assert r_comp.status == 200

        # Human turn: complete blocked until player sends a normal chat message!
        r_pick_h = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "pick_target", "target": "human"},
            headers=_headers(client),
        )
        assert r_pick_h.status == 200
        r_draw_h = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "choose_kind", "kind": "dare"},
            headers=_headers(client),
        )
        assert r_draw_h.status == 200
        assert (await r_draw_h.json())["data"]["room"]["game"]["can_complete"] is False

        r_block_h = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "complete"},
            headers=_headers(client),
        )
        assert r_block_h.status == 400

        # Player answers in chat -> unlocks completion immediately
        r_ans_h = await client.post(
            f"/api/room/{room.access_token}/chat",
            json={"visitor_token": player.token, "text": "加油！你是最棒的搭档！"},
            headers=_headers(client),
        )
        assert r_ans_h.status == 200
        ans_game = (await r_ans_h.json())["data"]["room"]["game"]
        assert ans_game["human_replied"] is True
        assert ans_game["can_complete"] is True

        r_comp_h = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "complete"},
            headers=_headers(client),
        )
        assert r_comp_h.status == 200

        r_fin = await client.post(
            f"/api/room/{room.access_token}/truth_or_dare/action",
            json={"visitor_token": player.token, "action": "finish"},
            headers=_headers(client),
        )
        assert r_fin.status == 200
        fin_room = (await r_fin.json())["data"]["room"]
        assert fin_room["status"] == "finished"
        assert any(b["id"] == "truth_heart" for b in fin_room["newly_unlocked_badges"])


def test_v5_19_game_registry_aliases_assets_and_tool_budget(tmp_path: Path) -> None:
    assert len(SUPPORTED_GAMES) >= 19
    assert len(GAME_CATALOG) >= 19
    assert GameCompanionPlugin._game_type("命运轮盘") == "fate_roulette"
    assert GameCompanionPlugin._game_type("恶魔轮盘") == "fate_roulette"
    assert GameCompanionPlugin._game_type("飞行棋") == "ludo"
    assert GameCompanionPlugin._game_type("骗子酒馆") == "liars_bar"
    assert GameCompanionPlugin._game_type("抽鬼牌") == "old_maid"
    assert GameCompanionPlugin._game_type("自定义冒险棋") == "custom_board"
    assert GameCompanionPlugin._game_type("真心话大冒险") == "truth_or_dare"

    plugin = _make_plugin(tmp_path)
    room = SimpleNamespace(game_type="gomoku", game=None, status="active")
    assert plugin._room_chat_action(room, "想玩飞行棋")[1]["game_type"] == "ludo"
    assert plugin._room_chat_action(room, "来一局骗子酒馆")[1]["game_type"] == "liars_bar"
    assert plugin._room_chat_action(room, "切换命运轮盘")[1]["game_type"] == "fate_roulette"
    assert plugin._room_chat_action(room, "玩真心话大冒险")[1]["game_type"] == "truth_or_dare"

    assert {"games_v5.js", "v5.css"}.issubset(GameRoomServer.ASSETS)
    doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(doc) < 720
    assert "fate_roulette" in doc and "truth_or_dare" in doc
