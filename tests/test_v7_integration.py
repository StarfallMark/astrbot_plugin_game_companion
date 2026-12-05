from __future__ import annotations

import asyncio
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.bomb_defusal import BombDefusalGame
from astrbot_plugin_game_companion.boss_raid import BossRaidGame
from astrbot_plugin_game_companion.codenames_duet import CodenamesDuetGame
from astrbot_plugin_game_companion.coop_minesweeper import CoopMinesweeperGame
from astrbot_plugin_game_companion.custom_board import CustomBoardStore
from astrbot_plugin_game_companion.decision_client import (
    DecisionUnavailableError,
    NormalizedDecisionAnswer,
)
from astrbot_plugin_game_companion.hanabi import HanabiCard, HanabiGame
from astrbot_plugin_game_companion.main import (
    GAME_CATALOG,
    PLUGIN_VERSION,
    GameCompanionPlugin,
)
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import PlayerStatsStore
from astrbot_plugin_game_companion.the_mind import TheMindGame
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareStore


class _FakeProvider:
    def __init__(self, reply: str = "收到，我们默契配合！") -> None:
        self.reply = reply
        self.calls: list[dict[str, str]] = []

    async def text_chat(self, *, prompt: str, system_prompt: str = "", **_kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        return SimpleNamespace(completion_text=self.reply)


class _FakeDecisionClient:
    def __init__(
        self,
        *,
        pick_fn=None,
        fail: bool = False,
        configured: bool = True,
    ) -> None:
        self.pick_fn = pick_fn
        self.fail = fail
        self._configured = configured
        self.calls: list[dict[str, object]] = []

    def is_configured(self) -> bool:
        return self._configured

    async def choose(self, instructions: str, options: dict[str, str], *, state=None):
        self.calls.append(
            {"instructions": instructions, "options": dict(options), "state": state}
        )
        if self.fail:
            raise DecisionUnavailableError("simulated decision failure")
        if callable(self.pick_fn):
            val, conf = self.pick_fn(options, state)
            return NormalizedDecisionAnswer(
                kind="choice", value=str(val), confidence=float(conf)
            )
        first_key = next(iter(options))
        return NormalizedDecisionAnswer(
            kind="choice", value=str(first_key), confidence=0.92
        )


def _make_plugin(
    tmp_path: Path,
    *,
    provider: _FakeProvider | None = None,
    decision_client: _FakeDecisionClient | None = None,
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
    plugin.decision_client = decision_client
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


def _unlocked_badge_ids(profile: dict[str, object]) -> set[str]:
    badges = profile.get("badges") or []
    return {
        str(b["id"])
        for b in badges
        if isinstance(b, dict) and b.get("unlocked")
    }


def _headers(client: TestClient) -> dict[str, str]:
    return {"Origin": str(client.make_url("/")).rstrip("/")}


async def _setup_room(
    plugin: GameCompanionPlugin, game_type: str, qq: str = "70001"
):
    room = await plugin.manager.create_room(
        source="private",
        session_id=f"aiocqhttp:private:{qq}",
        platform="aiocqhttp",
        group_id="",
        creator_qq=qq,
        creator_name="协作测试玩家",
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
        display_name="协作测试玩家",
    )
    await plugin.manager.claim_and_start(room, player.token, "")
    return room, player, anon


def test_v7_registry_aliases_assets_and_lean_tool_schema() -> None:
    assert PLUGIN_VERSION == "0.14.0"
    assert len(SUPPORTED_GAMES) == 48
    assert len(GAME_CATALOG) == 48
    assert "games_v7.js" in GameRoomServer.ASSETS
    assert "v7.css" in GameRoomServer.ASSETS

    v7_keys = {
        "hanabi",
        "bomb_defusal",
        "boss_raid",
        "coop_minesweeper",
        "codenames_duet",
        "the_mind",
    }
    assert v7_keys.issubset(set(SUPPORTED_GAMES))
    assert v7_keys.issubset({item["game_type"] for item in GAME_CATALOG})

    doc = inspect.getdoc(GameCompanionPlugin.create_room_tool) or ""
    assert len(doc) < 860
    for key in v7_keys:
        assert key in doc

    assert GameCompanionPlugin._game_type("烟花协奏") == "hanabi"
    assert GameCompanionPlugin._game_type("双人拆弹") == "bomb_defusal"
    assert GameCompanionPlugin._game_type("ktane") == "bomb_defusal"
    assert GameCompanionPlugin._game_type("秘境共斗") == "boss_raid"
    assert GameCompanionPlugin._game_type("协力扫雷") == "coop_minesweeper"
    assert GameCompanionPlugin._game_type("双人代号") == "codenames_duet"
    assert GameCompanionPlugin._game_type("心灵感应") == "the_mind"


@pytest.mark.asyncio
async def test_hanabi_http_flow_privacy_and_badge(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room(plugin, "hanabi", "70001")
    assert isinstance(room.game, HanabiGame)

    # Strict asymmetric privacy before any action
    p_snap = room.public_snapshot(player.token)["game"]
    s_snap = room.public_snapshot(anon.token)["game"]
    assert all("color" not in card and "number" not in card for card in p_snap["human_hand"])
    assert all("color" in card and "number" in card for card in p_snap["bot_hand"])
    assert all("color" not in card and "number" not in card for card in s_snap["human_hand"])
    assert all("color" not in card and "number" not in card for card in s_snap["bot_hand"])
    admin_snap = room.admin_snapshot()
    assert admin_snap["hanabi_progress"]["max_score"] == 25
    assert "bot_hand" not in json.dumps(admin_snap)

    async with TestClient(TestServer(server._build_app())) as client:
        first_bot_color = room.game.bot_hand[0].color
        r1 = await client.post(
            f"/api/room/{room.access_token}/hanabi/action",
            json={
                "visitor_token": player.token,
                "action": "give_clue",
                "clue_type": "color",
                "value": first_bot_color,
            },
            headers=_headers(client),
        )
        assert r1.status == 200
        d1 = (await r1.json())["data"]
        assert d1["result"]["action"] == "give_clue"
        assert d1["bot_event"] is not None
        from astrbot_plugin_game_companion.hanabi import SUIT_LABELS

        expected_zh = f"{SUIT_LABELS[first_bot_color]}色"
        sys_texts = "\n".join(str(m.get("content") or "") for m in room.messages)
        assert expected_zh in sys_texts
        assert f"{first_bot_color}色" not in sys_texts

        # Drive cooperative 25/25 victory cleanly via HTTP play
        room.game.fireworks = {
            "emerald": 4,
            "amber": 5,
            "ruby": 5,
            "sapphire": 5,
            "amethyst": 5,
        }
        room.game.turn = "human"
        room.game.human_hand[0] = HanabiCard(card_id=99, color="emerald", number=5)
        r_win = await client.post(
            f"/api/room/{room.access_token}/hanabi/action",
            json={"visitor_token": player.token, "action": "play", "slot_index": 0},
            headers=_headers(client),
        )
        assert r_win.status == 200
        win_room = (await r_win.json())["data"]["room"]
        assert win_room["status"] == "finished"
        assert win_room["game"]["coop_won"] is True
        assert win_room["game"]["score"] == 25
        assert any("翡翠5" in str(m.get("content") or "") for m in room.messages)

    profile = plugin.stats_store.get_profile("70001")
    assert profile["per_game"]["hanabi"]["wins"] == 1
    assert "hanabi_maestro" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_bomb_defusal_http_grounded_brief_privacy_and_win(tmp_path: Path) -> None:
    provider = _FakeProvider(reply="别慌，按我念的手册来！")
    plugin = _make_plugin(tmp_path, provider=provider)
    server = _make_server(plugin)
    room, player, anon = await _setup_room(plugin, "bomb_defusal", "70002")
    assert isinstance(room.game, BombDefusalGame)

    # Privacy: solutions NEVER exposed while armed
    for tok in (player.token, anon.token):
        snap_text = json.dumps(room.public_snapshot(tok)["game"], ensure_ascii=False)
        assert '"solution"' not in snap_text
    admin_snap = room.admin_snapshot()
    assert admin_snap["bomb_defusal_progress"]["total_modules"] == room.game.total_modules
    assert '"solution"' not in json.dumps(admin_snap)

    async with TestClient(TestServer(server._build_app())) as client:
        # 1. Grounded Manual Brief with Main LLM persona lead-in
        expected_brief = room.game.get_bot_manual_brief(0)
        r_brief = await client.post(
            f"/api/room/{room.access_token}/bomb_defusal/action",
            json={
                "visitor_token": player.token,
                "action": "request_brief",
                "module_index": 0,
            },
            headers=_headers(client),
        )
        assert r_brief.status == 200
        b_data = (await r_brief.json())["data"]
        assert b_data["brief"] == expected_brief
        assert expected_brief in b_data["reply"]
        assert any(expected_brief in str(m.get("content") or "") for m in room.messages)

        # 2. Zero-LLM fallback still posts exact verified manual brief verbatim!
        plugin.context.get_using_provider = lambda _sid: None
        expected_brief_1 = room.game.get_bot_manual_brief(1)
        r_brief_fb = await client.post(
            f"/api/room/{room.access_token}/bomb_defusal/action",
            json={
                "visitor_token": player.token,
                "action": "request_brief",
                "module_index": 1,
            },
            headers=_headers(client),
        )
        assert r_brief_fb.status == 200
        assert expected_brief_1 in (await r_brief_fb.json())["data"]["reply"]

        # 3. Disarm every module cleanly via HTTP
        for mod in list(room.game._modules):
            if mod.kind == "wires":
                resp = await client.post(
                    f"/api/room/{room.access_token}/bomb_defusal/action",
                    json={
                        "visitor_token": player.token,
                        "action": "act_module",
                        "module_index": mod.index,
                        "payload": {"wire_index": mod.solution},
                    },
                    headers=_headers(client),
                )
                assert resp.status == 200
            elif mod.kind == "keypad":
                for sym in mod.solution:
                    resp = await client.post(
                        f"/api/room/{room.access_token}/bomb_defusal/action",
                        json={
                            "visitor_token": player.token,
                            "action": "act_module",
                            "module_index": mod.index,
                            "payload": {"symbol": sym},
                        },
                        headers=_headers(client),
                    )
                    assert resp.status == 200
            elif mod.kind == "frequency":
                resp = await client.post(
                    f"/api/room/{room.access_token}/bomb_defusal/action",
                    json={
                        "visitor_token": player.token,
                        "action": "act_module",
                        "module_index": mod.index,
                        "payload": {"frequency": mod.solution},
                    },
                    headers=_headers(client),
                )
                assert resp.status == 200
            else:
                resp = await client.post(
                    f"/api/room/{room.access_token}/bomb_defusal/action",
                    json={
                        "visitor_token": player.token,
                        "action": "act_module",
                        "module_index": mod.index,
                        "payload": {"switches": list(mod.solution)},
                    },
                    headers=_headers(client),
                )
                assert resp.status == 200

        assert room.status == "finished"
        assert room.game.coop_won is True

    profile = plugin.stats_store.get_profile("70002")
    assert profile["per_game"]["bomb_defusal"]["wins"] == 1
    assert "bomb_squad" in _unlocked_badge_ids(profile)

    # 4. Passive timeout via sweep_expired finishes an armed bomb cleanly
    await plugin.manager.destroy(room.room_id, "cleanup")
    room2, _p2, _a2 = await _setup_room(plugin, "bomb_defusal", "70022")
    assert isinstance(room2.game, BombDefusalGame)
    room2.game.started_at -= room2.game.time_limit_seconds + 5
    await plugin.manager.sweep_expired()
    assert room2.status == "finished"
    assert room2.game.coop_won is False


@pytest.mark.asyncio
async def test_boss_raid_http_flow_and_coop_victory_badge(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, _anon = await _setup_room(plugin, "boss_raid", "70003")
    assert isinstance(room.game, BossRaidGame)
    assert room.admin_snapshot()["boss_raid_progress"]["stage"] == 1

    async with TestClient(TestServer(server._build_app())) as client:
        r_play = await client.post(
            f"/api/room/{room.access_token}/boss_raid/action",
            json={
                "visitor_token": player.token,
                "action": "play_card",
                "card_index": 0,
                "target": "boss",
            },
            headers=_headers(client),
        )
        assert r_play.status == 200

        # Charge bond to 100 and end_turn -> verify bot_action bond_unleashed system banner fires!
        room.game.bond_gauge = 100
        r_end = await client.post(
            f"/api/room/{room.access_token}/boss_raid/action",
            json={"visitor_token": player.token, "action": "end_turn"},
            headers=_headers(client),
        )
        assert r_end.status == 200
        end_data = (await r_end.json())["data"]
        assert end_data["result"]["bot_action"]["bond_unleashed"] is True
        assert any("羁绊必杀发动" in str(m.get("content") or "") for m in room.messages)

        # Finish stage 3 boss cleanly
        room.game.stage = 3
        room.game.boss_hp = 1
        room.game.boss_block = 0
        attack_idx = next(
            (
                i
                for i, c in enumerate(room.game.hand)
                if c.kind in {"attack", "multi_attack", "debuff"}
                and c.cost <= room.game.human_energy
            ),
            None,
        )
        if attack_idx is None:
            from astrbot_plugin_game_companion.boss_raid import CARD_CATALOG

            room.game.hand.insert(0, CARD_CATALOG["star_slash"])
            room.game.human_energy = 3
            attack_idx = 0
        r_win = await client.post(
            f"/api/room/{room.access_token}/boss_raid/action",
            json={
                "visitor_token": player.token,
                "action": "play_card",
                "card_index": attack_idx,
                "target": "boss",
            },
            headers=_headers(client),
        )
        assert r_win.status == 200
        assert room.status == "finished"
        assert room.game.coop_won is True

    profile = plugin.stats_store.get_profile("70003")
    assert profile["per_game"]["boss_raid"]["wins"] == 1
    assert "dragon_slayer" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_coop_minesweeper_http_flow_privacy_and_bot_assist(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room(plugin, "coop_minesweeper", "70004")
    assert isinstance(room.game, CoopMinesweeperGame)
    assert room.game.auto_assist is True

    async with TestClient(TestServer(server._build_app())) as client:
        # First reveal guarantees safe 3x3 and places mines without leaking them
        r_rev = await client.post(
            f"/api/room/{room.access_token}/coop_minesweeper/action",
            json={"visitor_token": player.token, "action": "reveal", "row": 4, "col": 4},
            headers=_headers(client),
        )
        assert r_rev.status == 200
        for tok in (player.token, anon.token):
            assert "mines" not in room.public_snapshot(tok)["game"]
        assert '"mines"' not in json.dumps(room.admin_snapshot())

        # Bot Sonar Scan via HTTP endpoint: returns aggregate count without leaking mine coords
        r_sonar = await client.post(
            f"/api/room/{room.access_token}/coop_minesweeper/action",
            json={"visitor_token": player.token, "action": "sonar_scan", "row": 1, "col": 1},
            headers=_headers(client),
        )
        assert r_sonar.status == 200
        sonar_data = (await r_sonar.json())["data"]
        assert "mines_in_3x3" in sonar_data["result"]
        assert "mines" not in sonar_data["room"]["game"]
        assert any("声呐扫描" in str(m.get("content") or "") for m in room.messages)

        r_assist = await client.post(
            f"/api/room/{room.access_token}/coop_minesweeper/action",
            json={"visitor_token": player.token, "action": "bot_assist"},
            headers=_headers(client),
        )
        assert r_assist.status == 200

        r_auto = await client.post(
            f"/api/room/{room.access_token}/coop_minesweeper/action",
            json={
                "visitor_token": player.token,
                "action": "set_auto_assist",
                "enabled": False,
            },
            headers=_headers(client),
        )
        assert r_auto.status == 200
        assert room.game.auto_assist is False

        # Reveal all remaining safe cells to win cooperatively
        for r in range(room.game.rows):
            for c in range(room.game.cols):
                if room.game.finished:
                    break
                if (r, c) not in room.game._mines and room.game._states[r][c] == "hidden":
                    resp = await client.post(
                        f"/api/room/{room.access_token}/coop_minesweeper/action",
                        json={
                            "visitor_token": player.token,
                            "action": "reveal",
                            "row": r,
                            "col": c,
                        },
                        headers=_headers(client),
                    )
                    assert resp.status == 200
        assert room.status == "finished"
        assert room.game.coop_won is True
        assert "mines" in room.public_snapshot(player.token)["game"]

    profile = plugin.stats_store.get_profile("70004")
    assert profile["per_game"]["coop_minesweeper"]["wins"] == 1
    assert "mine_sweepers" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_codenames_duet_http_decision_client_privacy_and_fallback(
    tmp_path: Path,
) -> None:
    provider = _FakeProvider(reply='{"word":"星海","count":2}')
    decision = _FakeDecisionClient()
    plugin = _make_plugin(tmp_path, provider=provider, decision_client=decision)
    server = _make_server(plugin)
    room, player, anon = await _setup_room(plugin, "codenames_duet", "70005")
    assert isinstance(room.game, CodenamesDuetGame)

    # Privacy on human_guess turn: bot_key_role & unrevealed key_role MUST be hidden!
    # Spectator must NEVER see human_key_role or bot_key_role either.
    p_init = room.public_snapshot(player.token)["game"]
    s_init = room.public_snapshot(anon.token)["game"]
    assert p_init["dual_keycard"] is True
    assert all(
        c["role"] == "hidden" and c["key_role"] == "hidden" and c["bot_key_role"] == "hidden"
        for c in p_init["cards"]
    )
    assert all(
        c["role"] == "hidden"
        and c["key_role"] == "hidden"
        and c["human_key_role"] == "hidden"
        and c["bot_key_role"] == "hidden"
        for c in s_init["cards"]
    )
    assert "assassin" not in json.dumps(room.admin_snapshot())

    async with TestClient(TestServer(server._build_app())) as client:
        # Pick one bot_key_role agent card on human_guess turn, then end_turn -> bot_guess
        agent_idx = next(c.index for c in room.game.cards if c.bot_key_role == "agent")
        r_g = await client.post(
            f"/api/room/{room.access_token}/codenames_duet/action",
            json={"visitor_token": player.token, "action": "guess", "index": agent_idx},
            headers=_headers(client),
        )
        assert r_g.status == 200
        r_end = await client.post(
            f"/api/room/{room.access_token}/codenames_duet/action",
            json={"visitor_token": player.token, "action": "end_turn"},
            headers=_headers(client),
        )
        assert r_end.status == 200
        assert room.game.turn_role == "bot_guess"

        # Privacy on bot_guess turn: player sees ONLY human_key_role (never bot_key_role!);
        # spectator STILL sees hidden!
        p_cards = room.public_snapshot(player.token)["game"]["cards"]
        s_cards = room.public_snapshot(anon.token)["game"]["cards"]
        assert any(c["key_role"] == "assassin" for c in p_cards)
        assert all(c["bot_key_role"] == "hidden" for c in p_cards)
        assert all(
            c["key_role"] == "hidden" for c in s_cards if not c["revealed"]
        )

        # Configure DecisionClient to pick a non-assassin unrevealed human_key agent cleanly
        safe_agent = next(
            c.index
            for c in room.game.cards
            if not c.revealed and c.human_key_role == "agent"
        )
        decision.pick_fn = lambda opts, _st: (
            str(safe_agent) if str(safe_agent) in opts else next(iter(opts)),
            0.95,
        )
        provider.calls.clear()

        r_clue = await client.post(
            f"/api/room/{room.access_token}/codenames_duet/action",
            json={
                "visitor_token": player.token,
                "action": "give_clue",
                "clue": "默契",
                "count": 1,
            },
            headers=_headers(client),
        )
        assert r_clue.status == 200
        c_data = (await r_clue.json())["data"]
        assert c_data["source"] == "decision"
        assert len(decision.calls) == 1
        # Zero keymap leakage into DecisionClient!
        dec_blob = json.dumps(decision.calls[0], ensure_ascii=False)
        assert "assassin" not in dec_blob
        assert "bystander" not in dec_blob
        assert '"agent"' not in dec_blob
        # Main LLM was NOT called for guessing (only optional spymaster clue refinement)
        assert all("未翻开词卡" not in call["prompt"] for call in provider.calls)

        # Fallback test: when DecisionClient fails, gracefully falls back to Main LLM!
        if room.game.turn_role == "human_guess":
            await client.post(
                f"/api/room/{room.access_token}/codenames_duet/action",
                json={"visitor_token": player.token, "action": "end_turn"},
                headers=_headers(client),
            )
        next_agent = next(
            c.index
            for c in room.game.cards
            if not c.revealed and c.human_key_role == "agent"
        )
        decision.fail = True
        provider.reply = json.dumps({"indices": [next_agent]})
        r_fb = await client.post(
            f"/api/room/{room.access_token}/codenames_duet/action",
            json={
                "visitor_token": player.token,
                "action": "give_clue",
                "clue": "回退",
                "count": 1,
            },
            headers=_headers(client),
        )
        assert r_fb.status == 200
        assert (await r_fb.json())["data"]["source"] == "llm"

        # Finish remaining bot_key agents via human_guess & human_key agents via bot_guess
        for card in room.game.cards:
            if room.game.finished:
                break
            if not card.revealed and card.bot_key_role == "agent":
                if room.game.turn_role != "human_guess":
                    room.game.turn_role = "human_guess"
                    room.game.active_clue = {"word": "终章", "count": 5, "giver": "bot"}
                    room.game.guesses_remaining = 6
                r_fin = await client.post(
                    f"/api/room/{room.access_token}/codenames_duet/action",
                    json={
                        "visitor_token": player.token,
                        "action": "guess",
                        "index": card.index,
                    },
                    headers=_headers(client),
                )
                assert r_fin.status == 200

        remaining_human_agents = [
            card.index
            for card in room.game.cards
            if not card.revealed and card.human_key_role == "agent"
        ]
        if remaining_human_agents and not room.game.finished:
            if room.game.turn_role != "bot_guess":
                await client.post(
                    f"/api/room/{room.access_token}/codenames_duet/action",
                    json={"visitor_token": player.token, "action": "end_turn"},
                    headers=_headers(client),
                )
            provider.reply = json.dumps({"indices": remaining_human_agents})
            r_fin_b = await client.post(
                f"/api/room/{room.access_token}/codenames_duet/action",
                json={
                    "visitor_token": player.token,
                    "action": "give_clue",
                    "clue": "收官",
                    "count": len(remaining_human_agents),
                },
                headers=_headers(client),
            )
            assert r_fin_b.status == 200

        assert room.status == "finished"
        assert room.game.coop_won is True
        # After game finishes, bot_key_role is now revealed cleanly!
        fin_cards = room.public_snapshot(player.token)["game"]["cards"]
        assert any(c["bot_key_role"] == "assassin" for c in fin_cards)

    profile = plugin.stats_store.get_profile("70005")
    assert profile["per_game"]["codenames_duet"]["wins"] == 1
    assert "duet_agents" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_the_mind_http_flow_privacy_and_badge(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    room, player, anon = await _setup_room(plugin, "the_mind", "70006")
    assert isinstance(room.game, TheMindGame)

    # Privacy: bot_hand NEVER leaked while active; spectator sees neither hand!
    p_game = room.public_snapshot(player.token)["game"]
    s_game = room.public_snapshot(anon.token)["game"]
    assert "bot_hand" not in p_game
    assert p_game["bot_card_count"] == 1
    assert len(p_game["human_hand"]) == 1
    assert s_game["human_hand"] == []
    assert "bot_hand" not in s_game
    assert "bot_hand" not in json.dumps(room.admin_snapshot())

    async with TestClient(TestServer(server._build_app())) as client:
        r_sig = await client.post(
            f"/api/room/{room.access_token}/the_mind/action",
            json={"visitor_token": player.token, "action": "send_signal", "signal": "wait"},
            headers=_headers(client),
        )
        assert r_sig.status == 200

        r_star = await client.post(
            f"/api/room/{room.access_token}/the_mind/action",
            json={"visitor_token": player.token, "action": "use_star"},
            headers=_headers(client),
        )
        assert r_star.status == 200

        # Drive final level clear cleanly
        room.game.level = room.game.max_level
        room.game.human_hand = [12]
        room.game.bot_hand = [68]
        room.game.pile = []
        r_win = await client.post(
            f"/api/room/{room.access_token}/the_mind/action",
            json={"visitor_token": player.token, "action": "play_lowest"},
            headers=_headers(client),
        )
        assert r_win.status == 200
        assert room.status == "finished"
        assert room.game.coop_won is True

    profile = plugin.stats_store.get_profile("70006")
    assert profile["per_game"]["the_mind"]["wins"] == 1
    assert "telepathic_sync" in _unlocked_badge_ids(profile)


@pytest.mark.asyncio
async def test_coop_live_state_and_private_context_zero_secret_leakage(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    plugin.manager.max_private_rooms = 10

    # Verify _live_game_state & _private_qq_room_state across all 6 co-op games leak 0 secrets
    for gtype in (
        "hanabi",
        "bomb_defusal",
        "boss_raid",
        "coop_minesweeper",
        "codenames_duet",
        "the_mind",
    ):
        room, _p, _a = await _setup_room(plugin, gtype, "70099")
        live = "\n".join(plugin._live_game_state(room))
        priv = plugin._private_qq_room_state(room)
        combined = live + "\n" + priv
        assert combined.strip()
        if isinstance(room.game, BombDefusalGame):
            for mod in room.game._modules:
                assert mod.manual_brief not in combined
        elif isinstance(room.game, TheMindGame):
            # Bot's exact secret card number must not be leaked in state text
            secret_card = room.game.bot_hand[0]
            assert f"Bot手牌{secret_card}" not in combined
            assert "严禁" in live
        elif isinstance(room.game, CodenamesDuetGame):
            for c in room.game.cards:
                if c.human_key_role == "assassin" or c.bot_key_role == "assassin":
                    assert c.word not in combined
