from __future__ import annotations

import asyncio
import hmac
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer

from astrbot_plugin_game_companion import bot_guest, main as main_mod
from astrbot_plugin_game_companion.bot_guest import (
    INVITE_PREFIX,
    PROTOCOL_VERSION,
    BotGuestRegistry,
    build_invite_prompt,
    sanitize_bot_name,
    sanitize_bot_text,
)
from astrbot_plugin_game_companion.custom_board import CustomBoardStore
from astrbot_plugin_game_companion.da_vinci_code import DaVinciCodeGame
from astrbot_plugin_game_companion.doudizhu import DoudizhuGame
from astrbot_plugin_game_companion.gomoku import GomokuGame
from astrbot_plugin_game_companion.guest_bot_runner import (
    RemoteBotManager,
    _normalize_remote_base_url,
    _resolve_remote_url,
    build_guest_bot_prompts,
    parse_bot_llm_json,
)
from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.room_manager import SUPPORTED_GAMES, RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer
from astrbot_plugin_game_companion.stats_store import PlayerStatsStore
from astrbot_plugin_game_companion.truth_or_dare import TruthOrDareStore
from astrbot_plugin_game_companion.wavelength import WavelengthGame

ROOT = Path(__file__).resolve().parents[1]


class _FakeProvider:
    def __init__(
        self,
        provider_id: str,
        model: str,
        *,
        reply_fn: Any = None,
    ) -> None:
        self._id = provider_id
        self._model = model
        self.reply_fn = reply_fn
        self.calls: list[dict[str, str]] = []

    def meta(self) -> SimpleNamespace:
        return SimpleNamespace(id=self._id, model=self._model, type="openai")

    def get_model(self) -> str:
        return self._model

    async def text_chat(
        self, *, prompt: str, system_prompt: str = "", **_kwargs: Any
    ) -> SimpleNamespace:
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        if callable(self.reply_fn):
            result = self.reply_fn(system_prompt, prompt, len(self.calls))
            if asyncio.iscoroutine(result):
                result = await result
            text = str(result or "")
        else:
            text = ""
        return SimpleNamespace(completion_text=text)


def _make_plugin(
    tmp_path: Path,
    *,
    providers: list[_FakeProvider] | None = None,
    default_provider: _FakeProvider | None = None,
    personas: list[dict[str, str]] | None = None,
    guest_bots_enabled: bool = True,
    allow_external_bot_api: bool = True,
    max_guest_bots_per_room: int = 4,
    allow_guest_bot_chat: bool = True,
    local_guest_auto_chat_probability: int = 100,
) -> GameCompanionPlugin:
    prov_list = list(providers or [])
    if default_provider is not None and default_provider not in prov_list:
        prov_list.insert(0, default_provider)
    by_id = {p._id: p for p in prov_list}
    fallback_prov = default_provider or (prov_list[0] if prov_list else None)

    persona_mgr = (
        SimpleNamespace(personas_v3=list(personas))
        if personas is not None
        else None
    )

    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(
        get_using_provider=lambda _sid: fallback_prov,
        get_provider_by_id=lambda pid: by_id.get(pid),
        get_all_providers=lambda: list(prov_list),
        persona_manager=persona_mgr,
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
    plugin.guest_bots_enabled = guest_bots_enabled
    plugin.allow_external_bot_api = allow_external_bot_api
    plugin.max_guest_bots_per_room = max_guest_bots_per_room
    plugin.allow_guest_bot_chat = allow_guest_bot_chat
    plugin.local_guest_auto_chat_probability = local_guest_auto_chat_probability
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
        max_private_rooms=40,
        max_group_rooms=40,
        enabled_games=plugin.enabled_games,
        event_callback=plugin._on_room_event,
        v13_llm_callback=plugin._call_v13_llm,
        guest_bots_enabled=guest_bots_enabled,
        allow_external_bot_api=allow_external_bot_api,
        max_guest_bots_per_room=max_guest_bots_per_room,
        allow_guest_bot_chat=allow_guest_bot_chat,
        local_guest_auto_chat_probability=local_guest_auto_chat_probability,
        on_guest_bot_stop=plugin._handle_manager_guest_bot_stop,
    )
    plugin.room_server = None
    return plugin


def _make_server(
    plugin: Any,
    manager: RoomManager | None = None,
    **kwargs: Any,
) -> GameRoomServer:
    mgr = manager if manager is not None else plugin.manager
    return GameRoomServer(
        plugin,
        mgr,
        host="127.0.0.1",
        port=0,
        web_root=ROOT / "web",
        **kwargs,
    )


def _headers(client: TestClient) -> dict[str, str]:
    return {"Origin": str(client.make_url("/")).rstrip("/")}


async def _wait_until(predicate: Any, *, timeout: float = 5.0, interval: float = 0.05) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < deadline:
        if predicate():
            return
        await asyncio.sleep(interval)
    raise AssertionError("Condition was not met before timeout")


async def _cleanup_plugin(plugin: GameCompanionPlugin) -> None:
    for room_id in list({k[0] for k in list(plugin._local_guest_runners)}):
        await plugin._stop_room_local_guest_bots(room_id)
    await plugin.remote_bot_manager.leave_all()
    if plugin._background_tasks:
        await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)


# ======================================================================
# 1. BotGuestRegistry & Core Utility Unit Tests
# ======================================================================


def test_bot_guest_registry_invite_constant_time_expiry_max_uses_rollback_and_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry = BotGuestRegistry()
    t0 = 1_700_000_000.0

    # Empty room_id -> Chinese ValueError
    with pytest.raises(ValueError, match="房间 ID 不能为空"):
        registry.create_invite("", now=t0)

    inv1 = registry.create_invite(
        "room-1", ttl_seconds=600, max_uses=2, created_by="human-1", now=t0
    )
    inv2 = registry.create_invite(
        "room-1", ttl_seconds=60, max_uses=1, created_by="human-1", now=t0
    )
    assert inv1.code.startswith(f"{INVITE_PREFIX}-")
    assert re.fullmatch(r"GCBOT-[A-Z2-9]{4}-[A-Z2-9]{4}", inv1.code)
    assert inv1.remaining_uses == 2
    assert inv1.expires_in(now=t0 + 100) == 500
    assert not inv1.is_expired(now=t0 + 599)
    assert inv1.is_expired(now=t0 + 600)

    # Spy on hmac.compare_digest to verify constant-time full-scan comparison
    compare_calls: list[tuple[str, str]] = []
    real_compare = hmac.compare_digest

    def _spy_compare(a: Any, b: Any) -> bool:
        compare_calls.append((str(a), str(b)))
        return real_compare(a, b)

    monkeypatch.setattr(bot_guest.hmac, "compare_digest", _spy_compare)

    # Consume with lowercase + surrounding spaces (normalized cleanly)
    consumed1 = registry.consume_invite(f"  {inv1.code.lower()}  ", now=t0 + 5)
    assert consumed1.room_id == "room-1"
    assert consumed1.uses == 1
    assert consumed1.remaining_uses == 1
    # Full scan compared against BOTH invites in registry
    assert len(compare_calls) == 2

    # Consume 2nd time (reaches max_uses=2)
    consumed2 = registry.consume_invite(inv1.code, now=t0 + 10)
    assert consumed2.uses == 2
    assert consumed2.remaining_uses == 0
    # Exhausted invite is hidden from list_invites
    active_codes = [i.code for i in registry.list_invites("room-1", now=t0 + 10)]
    assert inv1.code not in active_codes
    assert inv2.code in active_codes

    # 3rd attempt raises Chinese max-uses error
    with pytest.raises(ValueError, match="使用次数已达上限"):
        registry.consume_invite(inv1.code, now=t0 + 11)

    # Rollback returns 1 use so invite can be consumed again
    assert registry.rollback_invite(inv1.code) is True
    assert inv1.uses == 1
    assert registry.consume_invite(inv1.code, now=t0 + 12).uses == 2
    # Rollback on unused or non-existent code returns False
    assert registry.rollback_invite(inv2.code) is False
    assert registry.rollback_invite("GCBOT-ZZZZ-ZZZZ") is False

    # Expiry raises Chinese expired error and prunes invite
    with pytest.raises(ValueError, match="已过期"):
        registry.consume_invite(inv2.code, now=t0 + 61)
    assert registry.revoke_invite(inv2.code) is False

    # Invalid & empty codes raise Chinese errors
    with pytest.raises(ValueError, match="邀请码无效或不存在"):
        registry.consume_invite("GCBOT-FAKE-CODE", now=t0 + 20)
    with pytest.raises(ValueError, match="邀请码无效或不存在"):
        registry.consume_invite("   ", now=t0 + 20)


def test_bot_guest_registry_sessions_constant_time_revoke_visitor_and_revoke_room(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry = BotGuestRegistry()
    inv_a = registry.create_invite("room-a", ttl_seconds=600, max_uses=3)
    inv_b = registry.create_invite("room-b", ttl_seconds=600, max_uses=3)

    s_a1 = registry.register_session(
        room_id="room-a",
        visitor_token="vt-a1",
        visitor_number=2,
        name="星澜",
        bot_kind="local_guest",
        provider_id="claude_rp",
        persona="冷静推理派",
        model_label="claude-3.7",
    )
    s_a2 = registry.register_session(
        room_id="room-a",
        visitor_token="vt-a2",
        visitor_number=3,
        name="跨服侦探",
        bot_kind="external",
        model_label="deepseek-r1",
    )
    s_b1 = registry.register_session(
        room_id="room-b",
        visitor_token="vt-a1",
        visitor_number=2,
        name="别房嘉宾",
        bot_kind="external",
    )

    compare_count = 0
    real_compare = hmac.compare_digest

    def _spy_compare(a: Any, b: Any) -> bool:
        nonlocal compare_count
        compare_count += 1
        return real_compare(a, b)

    monkeypatch.setattr(bot_guest.hmac, "compare_digest", _spy_compare)

    found = registry.lookup_bot_token(s_a2.bot_token)
    assert found is s_a2
    # Constant-time full scan checks all 3 stored sessions
    assert compare_count == 3
    assert registry.lookup_bot_token("gcbot_wrong_token") is None
    assert registry.lookup_by_visitor("room-a", "vt-a1") is s_a1
    assert [s.visitor_number for s in registry.list_sessions("room-a")] == [2, 3]

    # revoke_visitor only revokes (room-a, vt-a1), NOT room-a/vt-a2 or room-b/vt-a1
    removed = registry.revoke_visitor("room-a", "vt-a1")
    assert len(removed) == 1 and removed[0].bot_token == s_a1.bot_token
    assert registry.lookup_bot_token(s_a1.bot_token) is None
    assert registry.lookup_bot_token(s_a2.bot_token) is s_a2
    assert registry.lookup_bot_token(s_b1.bot_token) is s_b1

    # revoke_room clears all invites & sessions of room-a, leaving room-b untouched
    counts = registry.revoke_room("room-a")
    assert counts == {"invites": 1, "sessions": 1}
    assert registry.lookup_bot_token(s_a2.bot_token) is None
    assert registry.list_invites("room-a") == []
    assert registry.list_sessions("room-a") == []
    with pytest.raises(ValueError, match="邀请码无效或不存在"):
        registry.consume_invite(inv_a.code)

    # room-b remains intact
    assert registry.lookup_bot_token(s_b1.bot_token) is s_b1
    assert registry.consume_invite(inv_b.code).room_id == "room-b"


def test_guest_bot_sanitization_json_parsing_prompts_and_url_security() -> None:
    assert sanitize_bot_text("\x00\x07你好\n\t世界\x1f  ", max_len=20) == "你好 世界"
    assert len(sanitize_bot_text("啊" * 500, max_len=300)) == 300
    assert sanitize_bot_name("\x00\n   ", default="星澜") == "星澜"

    # JSON parser: <think> stripping, code fence, balanced JSON, direct action, malformed
    act, chat = parse_bot_llm_json(
        '<think>分析中...</think>\n```json\n{"action_payload":{"action":"bid","score":2},"chat":"我叫两分"}\n```'
    )
    assert act == {"action": "bid", "score": 2}
    assert chat == "我叫两分"

    act2, chat2 = parse_bot_llm_json('前导文字 {"action":"pass","chat":"过牌"} 尾部')
    assert act2 == {"action": "pass"}
    assert chat2 == "过牌"

    assert parse_bot_llm_json("完全不是JSON {{{") == (None, "")
    assert parse_bot_llm_json("") == (None, "")

    # Prompt injection isolation boundary
    sys_p, user_p = build_guest_bot_prompts(
        name="星澜",
        persona="冷静推理家",
        state={"game_type": "doudizhu", "game_label": "斗地主", "game": {"phase": "bidding"}},
        allow_chat=True,
    )
    assert "<UNTRUSTED_GAME_STATE_JSON>" in sys_p
    assert "<UNTRUSTED_GAME_STATE_JSON>" in user_p
    assert "</UNTRUSTED_GAME_STATE_JSON>" in user_p

    # Remote URL normalization & cross-origin token exfiltration guard
    base, join = _normalize_remote_base_url("http://127.0.0.1:6331/api/bot/join")
    assert base == "http://127.0.0.1:6331"
    assert join == "http://127.0.0.1:6331/api/bot/join"
    with pytest.raises(ValueError, match="http:// 或 https://"):
        _normalize_remote_base_url("file:///etc/passwd")

    # Cross-origin URL from hostile payload is rewritten onto base_url host!
    safe_url = _resolve_remote_url(
        "http://127.0.0.1:6331", "https://evil.attacker.test/api/bot/tok/state"
    )
    assert safe_url == "http://127.0.0.1:6331/api/bot/tok/state"

    # Invite prompt contains key protocol instructions
    prompt_txt = build_invite_prompt(
        "https://game.example.com/api/bot/join", "GCBOT-ABCD-2345", "doudizhu"
    )
    assert "斗地主" in prompt_txt
    assert "GCBOT-ABCD-2345" in prompt_txt
    assert "POST https://game.example.com/api/bot/join" in prompt_txt


# ======================================================================
# 2. Zero-Cheat Strict Privacy Isolation (Human + Local Bot + External Bot)
# ======================================================================


async def _seat_trio_and_spectator(
    client: TestClient,
    plugin: GameCompanionPlugin,
    game_type: str,
    *,
    human_qq: str = "8800112233",
) -> dict[str, Any]:
    """Create multiplayer room and seat Human #1 + Local Bot #2 + External Bot #3 + Spectator #4."""
    room = await plugin.manager.create_room(
        source="group",
        session_id=f"aiocqhttp:group:privacy_{game_type}",
        platform="aiocqhttp",
        group_id="770014",
        creator_qq=human_qq,
        creator_name="人类房主",
        admin_room=False,
        game_type=game_type,  # type: ignore[arg-type]
        difficulty="normal",
        bot_name="星铃主持",
    )
    human = await plugin.manager.join(room)
    await plugin.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=human.binding_token,
        qq=human_qq,
        display_name="人类房主",
    )
    # Human claims seat #1
    r_claim = await client.post(
        f"/api/room/{room.access_token}/claim",
        json={"visitor_token": human.token, "side": ""},
        headers=_headers(client),
    )
    assert r_claim.status == 200

    # Local Guest Bot joins via HTTP /bots/local/add (stop its background runner for deterministic inspection)
    r_local = await client.post(
        f"/api/room/{room.access_token}/bots/local/add",
        json={
            "visitor_token": human.token,
            "name": "星澜",
            "provider_id": "claude_rp",
            "persona": "冷静推理派",
            "auto_seat": True,
        },
        headers=_headers(client),
    )
    assert r_local.status == 200
    local_data = (await r_local.json())["data"]
    local_num = local_data["guest_bot"]["number"]
    local_visitor = next(v for v in room.visitors.values() if v.number == local_num)
    await plugin._stop_local_guest_bot(room.room_id, local_visitor.token)

    # External Bot joins via HTTP /bots/invite -> /api/bot/join
    r_inv = await client.post(
        f"/api/room/{room.access_token}/bots/invite",
        json={"visitor_token": human.token},
        headers=_headers(client),
    )
    assert r_inv.status == 200
    invite_code = (await r_inv.json())["data"]["invite_code"]

    r_ext = await client.post(
        "/api/bot/join",
        json={
            "invite_code": invite_code,
            "name": "外部侦探",
            "persona": "跨服博弈高手",
            "model_label": "deepseek-chat",
            "auto_seat": True,
        },
    )
    assert r_ext.status == 200
    ext_data = (await r_ext.json())["data"]
    assert ext_data["is_player"] is True
    ext_token = ext_data["bot_token"]
    ext_num = ext_data["visitor_number"]
    ext_visitor = next(v for v in room.visitors.values() if v.number == ext_num)

    # Unseated spectator
    spectator = await plugin.manager.join(room)

    return {
        "room": room,
        "human": human,
        "local": local_visitor,
        "ext": ext_visitor,
        "ext_token": ext_token,
        "spectator": spectator,
        "human_qq": human_qq,
    }


@pytest.mark.asyncio
async def test_zero_cheat_privacy_isolation_doudizhu_human_local_and_external_bots(
    tmp_path: Path,
) -> None:
    claude = _FakeProvider("claude_rp", "claude-3.7-sonnet")
    plugin = _make_plugin(tmp_path, providers=[claude])
    server = _make_server(plugin)

    try:
        async with TestClient(TestServer(server._build_app())) as client:
            ctx = await _seat_trio_and_spectator(client, plugin, "doudizhu")
            room = ctx["room"]
            human = ctx["human"]
            local_v = ctx["local"]
            ext_v = ctx["ext"]
            ext_token = ctx["ext_token"]
            spectator = ctx["spectator"]
            human_qq = ctx["human_qq"]

            r_start = await client.post(
                f"/api/room/{room.access_token}/start",
                json={
                    "visitor_token": human.token,
                    "options": {"target_players": 3, "fill_ai": False},
                },
                headers=_headers(client),
            )
            assert r_start.status == 200
            game = room.active_game
            assert isinstance(game, DoudizhuGame)
            assert len(game.seats) == 3

            # Ground-truth private hands and bottom cards
            seat_hands = {
                seat.visitor_number: {c.id for c in seat.hand} for seat in game.seats
            }
            bottom_ids = {c.id for c in game._bottom_cards}
            assert len(seat_hands[human.number]) == 17
            assert len(seat_hands[local_v.number]) == 17
            assert len(seat_hands[ext_v.number]) == 17
            assert len(bottom_ids) == 3

            # Fetch real HTTP states for all 4 perspectives
            r_h = await client.get(
                f"/api/room/{room.access_token}/state",
                params={"visitor_token": human.token},
            )
            r_l = await client.get(
                f"/api/room/{room.access_token}/state",
                params={"visitor_token": local_v.token},
            )
            r_e = await client.get(f"/api/bot/{ext_token}/state")
            r_s = await client.get(
                f"/api/room/{room.access_token}/state",
                params={"visitor_token": spectator.token},
            )
            assert (r_h.status, r_l.status, r_e.status, r_s.status) == (200, 200, 200, 200)

            d_h = await r_h.json()
            d_l = await r_l.json()
            d_e = await r_e.json()
            d_s = await r_s.json()

            raw_h = json.dumps(d_h, ensure_ascii=False)
            raw_l = json.dumps(d_l, ensure_ascii=False)
            raw_e = json.dumps(d_e, ensure_ascii=False)
            raw_s = json.dumps(d_s, ensure_ascii=False)

            # ZERO human QQ number leakage anywhere!
            for raw in (raw_h, raw_l, raw_e, raw_s):
                assert human_qq not in raw

            # Human sees ONLY own 17 cards; zero Local/External/bottom card IDs
            assert {c["id"] for c in d_h["data"]["room"]["game"]["my_hand"]} == seat_hands[human.number]
            for secret_id in seat_hands[local_v.number] | seat_hands[ext_v.number] | bottom_ids:
                assert f'"{secret_id}"' not in raw_h

            # Local Guest Bot sees ONLY own 17 cards; zero Human/External/bottom card IDs
            assert {c["id"] for c in d_l["data"]["room"]["game"]["my_hand"]} == seat_hands[local_v.number]
            for secret_id in seat_hands[human.number] | seat_hands[ext_v.number] | bottom_ids:
                assert f'"{secret_id}"' not in raw_l

            # External Bot via /api/bot/{bot_token}/state sees ONLY own 17 cards; zero Human/Local/bottom card IDs
            assert {c["id"] for c in d_e["data"]["game"]["my_hand"]} == seat_hands[ext_v.number]
            assert d_e["data"]["game"]["bottom_cards"] == []
            for secret_id in seat_hands[human.number] | seat_hands[local_v.number] | bottom_ids:
                assert f'"{secret_id}"' not in raw_e

            # Spectator sees empty hand and ZERO private cards
            assert d_s["data"]["room"]["game"]["my_hand"] == []
            for secret_id in (
                seat_hands[human.number]
                | seat_hands[local_v.number]
                | seat_hands[ext_v.number]
                | bottom_ids
            ):
                assert f'"{secret_id}"' not in raw_s
    finally:
        await _cleanup_plugin(plugin)


@pytest.mark.asyncio
async def test_zero_cheat_privacy_isolation_da_vinci_code_human_local_and_external_bots(
    tmp_path: Path,
) -> None:
    claude = _FakeProvider("claude_rp", "claude-3.7-sonnet")
    plugin = _make_plugin(tmp_path, providers=[claude])
    server = _make_server(plugin)

    try:
        async with TestClient(TestServer(server._build_app())) as client:
            ctx = await _seat_trio_and_spectator(client, plugin, "da_vinci_code")
            room = ctx["room"]
            human = ctx["human"]
            local_v = ctx["local"]
            ext_v = ctx["ext"]
            ext_token = ctx["ext_token"]
            spectator = ctx["spectator"]
            human_qq = ctx["human_qq"]

            r_start = await client.post(
                f"/api/room/{room.access_token}/start",
                json={
                    "visitor_token": human.token,
                    "options": {"target_players": 3, "fill_ai": False},
                },
                headers=_headers(client),
            )
            assert r_start.status == 200
            game = room.active_game
            assert isinstance(game, DaVinciCodeGame)
            assert len(game.seats) == 3

            truth_by_num = {
                seat.visitor_number: [(t.color, t.number) for t in seat.tiles]
                for seat in game.seats
            }

            r_h = await client.get(
                f"/api/room/{room.access_token}/state",
                params={"visitor_token": human.token},
            )
            r_l = await client.get(
                f"/api/room/{room.access_token}/state",
                params={"visitor_token": local_v.token},
            )
            r_e = await client.get(f"/api/bot/{ext_token}/state")
            r_s = await client.get(
                f"/api/room/{room.access_token}/state",
                params={"visitor_token": spectator.token},
            )
            assert (r_h.status, r_l.status, r_e.status, r_s.status) == (200, 200, 200, 200)

            views = [
                (human.number, (await r_h.json())["data"]["room"]["game"], await r_h.text()),
                (local_v.number, (await r_l.json())["data"]["room"]["game"], await r_l.text()),
                (ext_v.number, (await r_e.json())["data"]["game"], await r_e.text()),
                (None, (await r_s.json())["data"]["room"]["game"], await r_s.text()),
            ]

            for viewer_num, gsnap, raw_text in views:
                assert human_qq not in raw_text
                # Public seats array MUST NEVER leak any unrevealed tile's number
                for seat_pub in gsnap["seats"]:
                    for tile_pub in seat_pub["tiles"]:
                        if not tile_pub["revealed"]:
                            assert tile_pub["number"] is None
                # Private my_tiles belongs strictly to the viewer
                if viewer_num is None:
                    assert gsnap["my_tiles"] == []
                else:
                    mine = [(t["color"], t["number"]) for t in gsnap["my_tiles"]]
                    assert mine == truth_by_num[viewer_num]
                    assert all(t["number"] is not None for t in gsnap["my_tiles"])
    finally:
        await _cleanup_plugin(plugin)


@pytest.mark.asyncio
async def test_zero_cheat_privacy_isolation_wavelength_across_rotating_psychic_roles(
    tmp_path: Path,
) -> None:
    claude = _FakeProvider("claude_rp", "claude-3.7-sonnet")
    plugin = _make_plugin(tmp_path, providers=[claude])
    server = _make_server(plugin)

    try:
        async with TestClient(TestServer(server._build_app())) as client:
            ctx = await _seat_trio_and_spectator(client, plugin, "wavelength")
            room = ctx["room"]
            human = ctx["human"]
            local_v = ctx["local"]
            ext_v = ctx["ext"]
            ext_token = ctx["ext_token"]
            spectator = ctx["spectator"]
            human_qq = ctx["human_qq"]

            r_start = await client.post(
                f"/api/room/{room.access_token}/start",
                json={
                    "visitor_token": human.token,
                    "options": {
                        "target_players": 3,
                        "fill_ai": False,
                        "target_score": 20,
                        "max_rounds": 6,
                    },
                },
                headers=_headers(client),
            )
            assert r_start.status == 200
            game = room.active_game
            assert isinstance(game, WavelengthGame)

            async def _fetch_all() -> dict[str, dict[str, Any]]:
                rh = await client.get(
                    f"/api/room/{room.access_token}/state",
                    params={"visitor_token": human.token},
                )
                rl = await client.get(
                    f"/api/room/{room.access_token}/state",
                    params={"visitor_token": local_v.token},
                )
                re_ = await client.get(f"/api/bot/{ext_token}/state")
                rs = await client.get(
                    f"/api/room/{room.access_token}/state",
                    params={"visitor_token": spectator.token},
                )
                for resp in (rh, rl, re_, rs):
                    assert resp.status == 200
                    assert human_qq not in await resp.text()
                return {
                    "human": (await rh.json())["data"]["room"]["game"],
                    "local": (await rl.json())["data"]["room"]["game"],
                    "ext": (await re_.json())["data"]["game"],
                    "spec": (await rs.json())["data"]["room"]["game"],
                }

            # Round 1: Human is Psychic
            assert game.psychic_seat_id == f"h_{human.number}"
            secret_r1 = game._target_center
            assert 12 <= secret_r1 <= 88
            s1 = await _fetch_all()
            assert s1["human"]["target_center"] == secret_r1
            assert s1["local"]["target_center"] is None
            assert s1["ext"]["target_center"] is None
            assert s1["spec"]["target_center"] is None

            # Human gives clue -> dial phase: STILL strictly hidden from non-psychics!
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/v13/action",
                    json={"visitor_token": human.token, "action": "give_clue", "clue": "初春微风"},
                    headers=_headers(client),
                )
            ).status == 200
            s1_dial = await _fetch_all()
            assert s1_dial["human"]["target_center"] == secret_r1
            assert s1_dial["local"]["target_center"] is None
            assert s1_dial["ext"]["target_center"] is None
            assert s1_dial["spec"]["target_center"] is None

            # External Bot locks dial -> reveal -> next_round -> Round 2: Local Guest Bot is Psychic
            assert (
                await client.post(
                    f"/api/bot/{ext_token}/act",
                    json={"action": "set_dial", "position": 50, "lock": True},
                )
            ).status == 200
            assert game.phase == "reveal"
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/v13/action",
                    json={"visitor_token": human.token, "action": "next_round"},
                    headers=_headers(client),
                )
            ).status == 200

            assert game.psychic_seat_id == f"h_{local_v.number}"
            secret_r2 = game._target_center
            s2 = await _fetch_all()
            assert s2["local"]["target_center"] == secret_r2
            assert s2["human"]["target_center"] is None
            assert s2["ext"]["target_center"] is None
            assert s2["spec"]["target_center"] is None

            # Local gives clue, Human locks dial -> next_round -> Round 3: External Bot is Psychic!
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/v13/action",
                    json={"visitor_token": local_v.token, "action": "give_clue", "clue": "星河微光"},
                    headers=_headers(client),
                )
            ).status == 200
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/v13/action",
                    json={
                        "visitor_token": human.token,
                        "action": "set_dial",
                        "position": 50,
                        "lock": True,
                    },
                    headers=_headers(client),
                )
            ).status == 200
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/v13/action",
                    json={"visitor_token": human.token, "action": "next_round"},
                    headers=_headers(client),
                )
            ).status == 200

            assert game.psychic_seat_id == f"h_{ext_v.number}"
            secret_r3 = game._target_center
            s3 = await _fetch_all()
            assert s3["ext"]["target_center"] == secret_r3
            assert s3["human"]["target_center"] is None
            assert s3["local"]["target_center"] is None
            assert s3["spec"]["target_center"] is None
    finally:
        await _cleanup_plugin(plugin)


# ======================================================================
# 3. External Bot Full HTTP Lifecycle (Multiplayer Doudizhu + 1v1 Gomoku)
# ======================================================================


@pytest.mark.asyncio
async def test_external_bot_full_http_lifecycle_doudizhu_chat_antiloop_and_leave(
    tmp_path: Path,
) -> None:
    host_prov = _FakeProvider(
        "host_main",
        "gpt-4o-mini",
        reply_fn=lambda _s, _p, _n: "欢迎跨服朋友一起斗地主呀！",
    )
    plugin = _make_plugin(tmp_path, default_provider=host_prov)
    server = _make_server(plugin)

    host_reply_calls: list[tuple[str, str]] = []
    orig_host_reply = plugin._maybe_host_reply_to_guest_chat

    async def _tracked_host_reply(target_room: Any, guest_name: str, text: str) -> str:
        host_reply_calls.append((guest_name, text))
        return await orig_host_reply(target_room, guest_name, text)

    plugin._maybe_host_reply_to_guest_chat = _tracked_host_reply  # type: ignore[method-assign]

    try:
        room = await plugin.manager.create_room(
            source="group",
            session_id="aiocqhttp:group:ext_ddz",
            platform="aiocqhttp",
            group_id="660014",
            creator_qq="3330001",
            creator_name="斗地主房主",
            admin_room=False,
            game_type="doudizhu",
            difficulty="normal",
        )
        human = await plugin.manager.join(room)
        unconfirmed = await plugin.manager.join(room)
        await plugin.manager.bind_visitor_identity(
            session_id=room.session_id,
            identity_token=human.binding_token,
            qq="3330001",
            display_name="斗地主房主",
        )

        async with TestClient(TestServer(server._build_app())) as client:
            # Unconfirmed visitor cannot create bot invite (403)
            r_unauth = await client.post(
                f"/api/room/{room.access_token}/bots/invite",
                json={"visitor_token": unconfirmed.token},
                headers=_headers(client),
            )
            assert r_unauth.status == 403

            # Confirmed human claims seat & creates single-use invite
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/claim",
                    json={"visitor_token": human.token, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200
            r_inv = await client.post(
                f"/api/room/{room.access_token}/bots/invite",
                json={"visitor_token": human.token, "ttl_seconds": 300, "max_uses": 1},
                headers=_headers(client),
            )
            assert r_inv.status == 200
            inv_data = (await r_inv.json())["data"]
            code = inv_data["invite_code"]
            assert code.startswith("GCBOT-")
            assert inv_data["join_url"].endswith("/api/bot/join")
            assert "/game 加入联机" in inv_data["astrbot_command"]
            assert code in inv_data["agent_prompt"]

            # Invalid invite code rejected cleanly with Chinese error
            r_bad = await client.post(
                "/api/bot/join",
                json={"invite_code": "GCBOT-NOPE-0000", "name": "黑客Bot"},
            )
            assert r_bad.status == 400
            assert "无效" in (await r_bad.json())["message"]

            # Valid join -> receives bot_token & 5 endpoint URLs
            r_join = await client.post(
                "/api/bot/join",
                json={
                    "invite_code": code,
                    "name": "DeepSeek 侦探",
                    "persona": "爱算牌的牌桌推理家",
                    "model_label": "deepseek-r1",
                    "auto_seat": True,
                },
            )
            assert r_join.status == 200
            join_data = (await r_join.json())["data"]
            bot_token = join_data["bot_token"]
            assert bot_token.startswith("gcbot_")
            assert join_data["room_id"] == room.room_id
            assert join_data["is_player"] is True
            assert join_data["state_url"] == f"/api/bot/{bot_token}/state"
            assert join_data["act_url"] == f"/api/bot/{bot_token}/act"
            assert join_data["chat_url"] == f"/api/bot/{bot_token}/chat"
            assert join_data["leave_url"] == f"/api/bot/{bot_token}/leave"
            assert join_data["guide_url"] == f"/api/bot/{bot_token}/guide"

            # Single-use invite cannot be reused
            r_reuse = await client.post(
                "/api/bot/join",
                json={"invite_code": code, "name": "重复加入者"},
            )
            assert r_reuse.status == 400
            assert "上限" in (await r_reuse.json())["message"]

            # GET /api/bot/{bot_token}/guide
            r_guide = await client.get(join_data["guide_url"])
            assert r_guide.status == 200
            guide = (await r_guide.json())["data"]
            assert guide["protocol"] == PROTOCOL_VERSION
            assert guide["privacy_policy"] == "strict_per_seat_isolation"
            assert guide["chat_rate_limit_seconds"] == 2.0
            assert set(guide["endpoints"]) == {"state", "act", "chat", "leave", "guide"}
            assert len(guide["workflow"]) >= 4

            # Start 3-player doudizhu (Human + External Bot + 1 AI fill)
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/start",
                    json={
                        "visitor_token": human.token,
                        "options": {"target_players": 3, "fill_ai": True},
                    },
                    headers=_headers(client),
                )
            ).status == 200

            # Human bids 1 -> turn passes to External Bot
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/v13/action",
                    json={"visitor_token": human.token, "action": "bid", "score": 1},
                    headers=_headers(client),
                )
            ).status == 200

            # GET /api/bot/{bot_token}/state
            r_state = await client.get(join_data["state_url"])
            assert r_state.status == 200
            st = (await r_state.json())["data"]
            assert st["room_status"] == "active"
            assert st["game_type"] == "doudizhu"
            assert st["is_player"] is True
            assert st["is_your_turn"] is True
            assert st["can_act"] is True
            assert "3330001" not in json.dumps(st, ensure_ascii=False)

            # POST /api/bot/{bot_token}/act: bid 3 -> becomes landlord immediately!
            r_bid = await client.post(
                join_data["act_url"],
                json={"action": "bid", "score": 3},
            )
            assert r_bid.status == 200
            bid_state = (await r_bid.json())["data"]
            assert bid_state["game"]["phase"] == "playing"
            assert bid_state["game"]["landlord_seat_id"] == f"h_{join_data['visitor_number']}"
            assert bid_state["can_act"] is True
            assert len(bid_state["game"]["my_hand"]) == 20

            # POST /api/bot/{bot_token}/act: play using recommended_fallback
            fallback_play = bid_state["legal_actions_hint"]["recommended_fallback"]
            assert isinstance(fallback_play, dict) and fallback_play["action"] == "play"
            r_play = await client.post(join_data["act_url"], json=fallback_play)
            assert r_play.status == 200
            play_state = (await r_play.json())["data"]
            assert len(play_state["game"]["my_hand"]) < 20

            # POST /api/bot/{bot_token}/chat: sanitization + host reply ONCE (anti-loop)
            r_chat1 = await client.post(
                join_data["chat_url"],
                json={"text": "\x00  这把地主我先\n\t抢为敬！  "},
            )
            assert r_chat1.status == 200
            c1 = (await r_chat1.json())["data"]
            assert c1["message"]["role"] == "guest_bot"
            assert c1["message"]["content"] == "这把地主我先 抢为敬！"
            assert c1["message"]["bot_kind"] == "external"
            assert c1["message"]["bot_model_label"] == "deepseek-r1"
            assert c1["host_replied"] is True
            assert c1["bot_chat_chain_count"] == 1
            assert len(host_reply_calls) == 1
            assert any(
                m.get("role") == "bot" and "欢迎跨服朋友" in str(m.get("content"))
                for m in room.messages
            )

            # Rate limit >= 2s: immediate 2nd chat rejected!
            r_chat_fast = await client.post(
                join_data["chat_url"],
                json={"text": "刷屏测试"},
            )
            assert r_chat_fast.status == 400
            assert "间隔至少 2 秒" in (await r_chat_fast.json())["message"]

            # Backdate last_chat_at past 2s cooldown -> 2nd chat posts, but host MUST NOT reply (anti-loop cap!)
            ext_record = plugin.manager.bot_registry.lookup_bot_token(bot_token)
            assert ext_record is not None
            ext_visitor = room.visitors[ext_record.visitor_token]
            ext_visitor.last_chat_at -= 3.0

            r_chat2 = await client.post(
                join_data["chat_url"],
                json={"text": "再说一句看看会不会死循环"},
            )
            assert r_chat2.status == 200
            c2 = (await r_chat2.json())["data"]
            assert c2["host_replied"] is False
            assert c2["bot_chat_chain_count"] == 2
            assert len(host_reply_calls) == 1  # Still capped at 1!

            # Human room activity resets chain count back to 0
            room.touch()
            assert room.bot_chat_chain_count == 0

            # POST /api/bot/{bot_token}/leave -> immediately revokes token & vacates seat
            r_leave = await client.post(join_data["leave_url"], json={})
            assert r_leave.status == 200
            assert (await r_leave.json())["data"]["left"] is True
            assert plugin.manager.bot_registry.lookup_bot_token(bot_token) is None
            assert ext_record.visitor_token not in room.visitors
            assert room.multiplayer.seat_for_token(ext_record.visitor_token) is None

            # All subsequent calls with revoked token fail cleanly with 404
            assert (await client.get(join_data["state_url"])).status == 404
            assert (await client.post(join_data["act_url"], json={"action": "pass"})).status == 404
            assert (await client.post(join_data["chat_url"], json={"text": "hi"})).status == 404
            assert (await client.post(join_data["leave_url"], json={})).status == 404
    finally:
        await _cleanup_plugin(plugin)


@pytest.mark.asyncio
async def test_external_bot_full_http_lifecycle_1v1_gomoku(tmp_path: Path) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)

    try:
        room = await plugin.manager.create_room(
            source="private",
            session_id="aiocqhttp:private:ext_gomoku",
            platform="aiocqhttp",
            group_id="",
            creator_qq="3330002",
            creator_name="五子棋房主",
            admin_room=False,
            game_type="gomoku",
            difficulty="normal",
        )
        human_host = await plugin.manager.join(room)
        await plugin.manager.bind_visitor_identity(
            session_id=room.session_id,
            identity_token=human_host.binding_token,
            qq="3330002",
            display_name="五子棋房主",
        )

        async with TestClient(TestServer(server._build_app())) as client:
            r_inv = await client.post(
                f"/api/room/{room.access_token}/bots/invite",
                json={"visitor_token": human_host.token},
                headers=_headers(client),
            )
            assert r_inv.status == 200
            code = (await r_inv.json())["data"]["invite_code"]

            # External Bot joins unclaimed 1v1 gomoku room and claims player seat
            r_join = await client.post(
                "/api/bot/join",
                json={
                    "invite_code": code,
                    "name": "AlphaGomoku",
                    "model_label": "claude-sonnet",
                    "auto_seat": True,
                },
            )
            assert r_join.status == 200
            jdata = (await r_join.json())["data"]
            bot_token = jdata["bot_token"]
            assert bot_token.startswith("gcbot_")
            assert jdata["is_player"] is True
            assert room.player_qq == ""
            assert room.status == "setup"

            # GET state in setup -> can start match
            r_st0 = await client.get(jdata["state_url"])
            assert r_st0.status == 200
            st0 = (await r_st0.json())["data"]
            assert st0["room_status"] == "setup"
            assert st0["can_act"] is True

            # POST act: start gomoku match as black
            r_start = await client.post(
                jdata["act_url"],
                json={"action": "start", "side": "human_black"},
            )
            assert r_start.status == 200
            st1 = (await r_start.json())["data"]
            assert st1["room_status"] == "active"
            assert st1["can_act"] is True
            assert isinstance(room.game, GomokuGame)

            # POST act: place stone at center (7, 7) -> host Bot responds automatically
            r_move = await client.post(
                jdata["act_url"],
                json={"action": "move", "row": 7, "column": 7},
            )
            assert r_move.status == 200
            st2 = (await r_move.json())["data"]
            assert room.game.board[7][7] == 1
            assert len(room.game.history) == 2
            assert st2["can_act"] is True

            # Leave vacates 1v1 player seat and revokes token
            r_leave = await client.post(jdata["leave_url"], json={})
            assert r_leave.status == 200
            assert room.player_token == ""
            assert plugin.manager.bot_registry.lookup_bot_token(bot_token) is None
            assert (await client.get(jdata["state_url"])).status == 404
    finally:
        await _cleanup_plugin(plugin)


# ======================================================================
# 4. AstrBot-to-AstrBot RemoteBotManager Live Roundtrip
# ======================================================================


@pytest.mark.asyncio
async def test_remote_bot_manager_live_roundtrip_llm_fallback_chat_and_leave_all(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    server = _make_server(plugin)
    remote_mgr = RemoteBotManager()

    try:
        room = await plugin.manager.create_room(
            source="private",
            session_id="aiocqhttp:private:remote_roundtrip",
            platform="aiocqhttp",
            group_id="",
            creator_qq="4440001",
            creator_name="远端房主",
            admin_room=False,
            game_type="gomoku",
            difficulty="normal",
        )
        invite = plugin.manager.bot_registry.create_invite(
            room.room_id, ttl_seconds=300, max_uses=1
        )

        llm_calls: list[dict[str, str]] = []

        async def _fake_remote_llm(
            provider_id: str, sys_prompt: str, user_prompt: str, timeout: float
        ) -> str:
            llm_calls.append(
                {
                    "provider_id": provider_id,
                    "sys": sys_prompt,
                    "user": user_prompt,
                    "timeout": str(timeout),
                }
            )
            if len(llm_calls) == 1:
                return json.dumps(
                    {
                        "action_payload": {"action": "move", "row": 7, "column": 7},
                        "chat": "天元起手，跨服请多指教！",
                    },
                    ensure_ascii=False,
                )
            # Turn 2+: return malformed non-JSON to prove fallback takes over seamlessly!
            return "抱歉我突然忘记输出 JSON 格式了 {{{ broken"

        async with TestServer(server._build_app()) as live_server:
            base_url = str(live_server.make_url("/")).rstrip("/")
            session = await remote_mgr.join_remote(
                "astrbot_b:group:9001",
                join_url=base_url,
                invite_code=invite.code,
                name="跨服星辰",
                persona="沉着冷静的跨服棋手",
                model_label="gemini-2.5-pro",
                provider_id="remote_gemini",
                call_llm_fn=_fake_remote_llm,
                auto_chat_prob=100,
                allow_chat=True,
                poll_interval=0.2,
                pacing_delay=0.05,
                llm_timeout=5.0,
            )
            assert session.is_running
            assert session.is_player is True
            assert session.room_id == room.room_id
            assert session.bot_token.startswith("gcbot_")

            # Start the 1v1 gomoku match so RemoteBotSession autonomously plays turns
            rec = plugin.manager.bot_registry.lookup_bot_token(session.bot_token)
            assert rec is not None
            await plugin.manager.start_game(room, rec.visitor_token, "human_black")

            # Wait for 2 autonomous turns: Turn 1 (LLM JSON + chat) and Turn 2 (malformed JSON -> fallback)
            await _wait_until(lambda: session._actions_taken >= 2, timeout=6.0)

            assert isinstance(room.game, GomokuGame)
            # Turn 1 landed at exact LLM coordinate (7, 7)
            assert room.game.board[7][7] == 1
            # Turn 2 also succeeded via recommended_fallback despite malformed LLM JSON
            assert len(room.game.history) >= 4
            assert len(llm_calls) >= 2
            assert llm_calls[0]["provider_id"] == "remote_gemini"
            assert "<UNTRUSTED_GAME_STATE_JSON>" in llm_calls[0]["user"]
            assert "沉着冷静的跨服棋手" in llm_calls[0]["sys"]

            # Chat posted via /api/bot/{bot_token}/chat
            assert any(
                m.get("role") == "guest_bot"
                and m.get("speaker_name") == "跨服星辰"
                and "天元起手，跨服请多指教！" in str(m.get("content"))
                for m in room.messages
            )

            # RemoteBotManager tracks active session
            sessions = remote_mgr.list_sessions()
            assert len(sessions) == 1
            assert sessions[0]["session_key"] == "astrbot_b:group:9001"
            assert remote_mgr.get_session("astrbot_b:group:9001") is session

            # leave_all() cleanly disconnects, stops loop, and revokes server token!
            bot_tok_before = session.bot_token
            left_count = await remote_mgr.leave_all()
            assert left_count == 1
            assert not session.is_running
            assert remote_mgr.list_sessions() == []
            assert plugin.manager.bot_registry.lookup_bot_token(bot_tok_before) is None
            assert room.player_token == ""
    finally:
        await remote_mgr.leave_all()
        await _cleanup_plugin(plugin)


# ======================================================================
# 5. Local Multi-Model Guest Bot E2E (Options -> Add -> Play/Fallback/Chat -> Remove)
# ======================================================================


@pytest.mark.asyncio
async def test_local_multi_model_guest_bot_e2e_options_add_play_fallback_chat_and_remove(
    tmp_path: Path,
) -> None:
    default_prov = _FakeProvider(
        "default_main",
        "gpt-4o-mini",
        reply_fn=lambda _s, _p, _n: "哈哈，嘉宾气势很足嘛！",
    )

    def _claude_reply(_sys: str, _prompt: str, call_no: int) -> str:
        if call_no == 1:
            return json.dumps(
                {
                    "action_payload": {"action": "bid", "score": 3},
                    "chat": "这手牌归我叫三分啦✦",
                },
                ensure_ascii=False,
            )
        # Call #2 raises an upstream LLM error -> runner MUST gracefully fallback!
        raise RuntimeError("simulated claude 503 upstream failure")

    claude_prov = _FakeProvider("claude_rp", "claude-3.7-sonnet", reply_fn=_claude_reply)
    deepseek_prov = _FakeProvider("deepseek_v3", "deepseek-chat")

    plugin = _make_plugin(
        tmp_path,
        providers=[default_prov, claude_prov, deepseek_prov],
        default_provider=default_prov,
        personas=[
            {
                "persona_id": "tsundere_detective",
                "prompt_name": "傲娇推理家",
                "prompt": "嘴硬心软的傲娇棋牌高手，喜欢以✦结尾",
            }
        ],
        max_guest_bots_per_room=2,
        local_guest_auto_chat_probability=100,
    )
    server = _make_server(plugin)

    try:
        room = await plugin.manager.create_room(
            source="group",
            session_id="aiocqhttp:group:local_e2e",
            platform="aiocqhttp",
            group_id="550014",
            creator_qq="5550099",
            creator_name="本机房主",
            admin_room=False,
            game_type="doudizhu",
            difficulty="normal",
        )
        human = await plugin.manager.join(room)
        await plugin.manager.bind_visitor_identity(
            session_id=room.session_id,
            identity_token=human.binding_token,
            qq="5550099",
            display_name="本机房主",
        )

        async with TestClient(TestServer(server._build_app())) as client:
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/claim",
                    json={"visitor_token": human.token, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200

            # 1. GET /api/room/.../bots/options
            r_opts = await client.get(
                f"/api/room/{room.access_token}/bots/options",
                params={"visitor_token": human.token},
            )
            assert r_opts.status == 200
            opts = (await r_opts.json())["data"]
            assert opts["enabled"] is True
            assert opts["allow_external_api"] is True
            assert opts["max_guest_bots_per_room"] == 2
            prov_ids = [p["id"] for p in opts["available_providers"]]
            assert {"default_main", "claude_rp", "deepseek_v3"}.issubset(set(prov_ids))
            assert any(p["name"] == "傲娇推理家" for p in opts["available_personas"])
            assert opts["guest_bots"] == []

            # 2. POST /api/room/.../bots/local/add
            r_add = await client.post(
                f"/api/room/{room.access_token}/bots/local/add",
                json={
                    "visitor_token": human.token,
                    "name": "星澜",
                    "provider_id": "claude_rp",
                    "persona": "嘴硬心软的傲娇棋牌高手，喜欢以✦结尾",
                    "auto_seat": True,
                },
                headers=_headers(client),
            )
            assert r_add.status == 200
            add_data = (await r_add.json())["data"]
            assert add_data["seated"] is True
            gb = add_data["guest_bot"]
            assert gb["name"] == "星澜"
            assert gb["bot_kind"] == "local_guest"
            assert gb["provider_id"] == "claude_rp"
            assert gb["bot_model_label"] == "claude-3.7-sonnet"
            assert gb["is_player"] is True

            guest_num = gb["number"]
            guest_visitor = next(v for v in room.visitors.values() if v.number == guest_num)
            runner = plugin._local_guest_runners[(room.room_id, guest_visitor.token)]
            assert runner.is_running
            # Tighten polling/pacing on the live runner for fast deterministic E2E execution
            runner.poll_interval = 0.15
            runner.pacing_delay = 0.05

            # 3. Start 3-player doudizhu (Human + Local Guest Bot + AI fill)
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/start",
                    json={
                        "visitor_token": human.token,
                        "options": {"target_players": 3, "fill_ai": True},
                    },
                    headers=_headers(client),
                )
            ).status == 200

            # Human bids 1 -> turn passes to 星澜
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/v13/action",
                    json={"visitor_token": human.token, "action": "bid", "score": 1},
                    headers=_headers(client),
                )
            ).status == 200

            # 星澜 bids 3 (via claude_rp + posts chat), becomes landlord, then hits LLM error on Call #2 and plays opening card via fallback!
            await _wait_until(lambda: runner._actions_taken >= 2, timeout=6.0)

            game = room.active_game
            assert isinstance(game, DoudizhuGame)
            assert game.landlord_seat_id == f"h_{guest_num}"
            landlord_seat = next(s for s in game.seats if s.seat_id == f"h_{guest_num}")
            # Landlord starts with 20 cards and played at least 1 card via fallback after LLM error!
            assert len(landlord_seat.hand) < 20

            # Assigned claude_rp provider was used with persona; default_prov was NEVER used for 星澜's turns
            assert len(claude_prov.calls) >= 2
            assert "傲娇棋牌高手" in claude_prov.calls[0]["system_prompt"]
            assert "<UNTRUSTED_GAME_STATE_JSON>" in claude_prov.calls[0]["prompt"]
            assert not any("独立玩家「星澜」" in c["system_prompt"] for c in default_prov.calls)

            # In-character guest_bot chat posted into room messages
            assert any(
                m.get("role") == "guest_bot"
                and m.get("bot_kind") == "local_guest"
                and m.get("bot_model_label") == "claude-3.7-sonnet"
                and m.get("content") == "这手牌归我叫三分啦✦"
                for m in room.messages
            )

            # Enforce max_guest_bots_per_room=2 cap
            r_add2 = await client.post(
                f"/api/room/{room.access_token}/bots/local/add",
                json={
                    "visitor_token": human.token,
                    "name": "莫离",
                    "provider_id": "deepseek_v3",
                    "auto_seat": False,
                },
                headers=_headers(client),
            )
            assert r_add2.status == 200
            r_add3 = await client.post(
                f"/api/room/{room.access_token}/bots/local/add",
                json={
                    "visitor_token": human.token,
                    "name": "超限嘉宾",
                    "provider_id": "deepseek_v3",
                    "auto_seat": False,
                },
                headers=_headers(client),
            )
            assert r_add3.status == 400
            assert "上限" in (await r_add3.json())["message"]

            # 4. POST /api/room/.../bots/remove stops runner & vacates seat cleanly
            r_rem = await client.post(
                f"/api/room/{room.access_token}/bots/remove",
                json={"visitor_token": human.token, "visitor_number": guest_num},
                headers=_headers(client),
            )
            assert r_rem.status == 200
            rem_data = (await r_rem.json())["data"]
            assert rem_data["removed_number"] == guest_num
            assert not runner.is_running
            assert (room.room_id, guest_visitor.token) not in plugin._local_guest_runners
            assert guest_visitor.token not in room.visitors
            assert room.multiplayer.seat_for_token(guest_visitor.token) is None
            assert (
                plugin.manager.bot_registry.lookup_by_visitor(
                    room.room_id, guest_visitor.token
                )
                is None
            )
    finally:
        await _cleanup_plugin(plugin)


# ======================================================================
# 6. Zero Human QQ Stats Pollution
# ======================================================================


@pytest.mark.asyncio
async def test_guest_bots_never_enter_confirmed_participants_or_pollute_career_stats(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)

    try:
        # Case A: Multiplayer doudizhu with Human + Local Guest Bot + External Bot
        room = await plugin.manager.create_room(
            source="group",
            session_id="aiocqhttp:group:stats_guard",
            platform="aiocqhttp",
            group_id="880014",
            creator_qq="5550001",
            creator_name="真人玩家",
            admin_room=False,
            game_type="doudizhu",
            difficulty="normal",
        )
        human = await plugin.manager.join(room)
        await plugin.manager.bind_visitor_identity(
            session_id=room.session_id,
            identity_token=human.binding_token,
            qq="5550001",
            display_name="真人玩家",
        )
        await plugin.manager.claim_and_start(room, human.token, "")

        local_bot, local_seated = await plugin.manager.add_guest_bot_visitor(
            room, name="星澜", bot_kind="local_guest", auto_seat=True
        )
        ext_bot, ext_seated = await plugin.manager.add_guest_bot_visitor(
            room, name="外部Bot", bot_kind="external", auto_seat=True
        )
        assert local_seated and ext_seated
        assert local_bot.is_bot_guest is True and local_bot.qq == ""
        assert ext_bot.is_bot_guest is True and ext_bot.qq == ""

        # Guest bot chat & direct record_chat_memory calls MUST NOT pollute QQ sets or transcripts
        await plugin.manager.add_guest_bot_chat(room, local_bot.token, "测试局内聊天")
        room.record_chat_memory(local_bot, "user", "不应写入记忆")
        room.record_chat_memory(ext_bot, "user", "不应写入记忆2")
        assert "" not in room.confirmed_participant_qqs
        assert "" not in room.participant_names
        assert "" not in room.chat_transcripts

        await plugin.manager.start_game(
            room, human.token, "", options={"target_players": 3, "fill_ai": False}
        )
        assert isinstance(room.game, DoudizhuGame)
        assert room.confirmed_participant_qqs == {"5550001"}
        assert room.round_participant_qqs == {"5550001"}
        assert [v.qq for v in plugin._current_player_visitors(room)] == ["5550001"]

        # Simulate match completion -> record career stats
        room.game.landlord_seat_id = f"h_{human.number}"
        room.game.seats[0].role = "landlord"
        room.game.finished = True
        room.game.winner = "landlord"
        await plugin._on_room_event(
            "game_finished", room, {"result": "multiplayer_finished"}
        )
        await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)

        assert room.confirmed_participant_qqs == {"5550001"}
        assert plugin.stats_store.player_count == 1
        assert set(plugin.stats_store._players.keys()) == {"5550001"}
        profile = plugin.stats_store.get_profile("5550001")
        assert profile["total_games"] == 1
        assert profile["total_wins"] == 1
        assert profile["per_game"]["doudizhu"]["played"] == 1
        assert profile["per_game"]["doudizhu"]["wins"] == 1

        # Case B: 1v1 gomoku played solely by an External Bot -> ZERO stats recorded!
        room_1v1 = await plugin.manager.create_room(
            source="private",
            session_id="aiocqhttp:private:stats_guard_1v1",
            platform="aiocqhttp",
            group_id="",
            creator_qq="5550002",
            creator_name="旁观房主",
            admin_room=False,
            game_type="gomoku",
            difficulty="normal",
        )
        solo_ext, solo_seated = await plugin.manager.add_guest_bot_visitor(
            room_1v1, name="独行外部Bot", bot_kind="external", auto_seat=True
        )
        assert solo_seated is True
        await plugin.manager.start_game(room_1v1, solo_ext.token, "human_black")
        await plugin.manager.resign(room_1v1, visitor_token=solo_ext.token)
        await asyncio.gather(*list(plugin._background_tasks), return_exceptions=True)

        assert room_1v1.confirmed_participant_qqs == set()
        assert room_1v1.round_participant_qqs == set()
        assert plugin._current_player_visitors(room_1v1) == []
        # Still only 1 human player in stats store; external bot polluted NOTHING!
        assert plugin.stats_store.player_count == 1
        assert set(plugin.stats_store._players.keys()) == {"5550001"}
    finally:
        await _cleanup_plugin(plugin)


# ======================================================================
# 7. Admin Console `bot_invite`, `_conf_schema.json`, and Web Assets CSP
# ======================================================================


@pytest.mark.asyncio
async def test_admin_console_bot_invite_action_and_guards(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plugin = _make_plugin(tmp_path)
    plugin.public_base_url = "https://games.example.com"

    async def _call_action(payload: dict[str, Any]) -> dict[str, Any]:
        monkeypatch.setattr(
            main_mod, "request", SimpleNamespace(json=AsyncMock(return_value=payload))
        )
        return await plugin.page_room_action()

    try:
        room = await plugin.manager.create_room(
            source="group",
            session_id="aiocqhttp:group:admin_bot_invite",
            platform="aiocqhttp",
            group_id="990014",
            creator_qq="10001",
            creator_name="管理员",
            admin_room=True,
            game_type="doudizhu",
            difficulty="normal",
        )

        # Valid Admin Console bot_invite action
        res = await _call_action(
            {
                "room_id": room.room_id,
                "action": "bot_invite",
                "ttl_seconds": 300,
                "max_uses": 2,
            }
        )
        assert res["status"] == "ok"
        data = res["data"]
        assert data["action"] == "bot_invite"
        assert data["room_id"] == room.room_id
        assert re.fullmatch(r"GCBOT-[A-Z2-9]{4}-[A-Z2-9]{4}", data["invite_code"])
        assert data["join_url"] == "https://games.example.com/api/bot/join"
        assert data["max_uses"] == 2
        assert f"/game 加入联机 https://games.example.com {data['invite_code']}" == data["astrbot_command"]
        assert data["invite_code"] in data["agent_prompt"]

        # Invite generated by Admin Console is genuinely consumable in registry
        consumed = plugin.manager.bot_registry.consume_invite(data["invite_code"])
        assert consumed.room_id == room.room_id

        # Boolean ttl_seconds / max_uses rejected cleanly
        bad_bool = await _call_action(
            {"room_id": room.room_id, "action": "bot_invite", "ttl_seconds": True}
        )
        assert bad_bool["status"] == "error"

        # Disabled external API returns error
        plugin.manager.allow_external_bot_api = False
        denied_ext = await _call_action(
            {"room_id": room.room_id, "action": "bot_invite"}
        )
        assert denied_ext["status"] == "error"
        assert "未开启" in denied_ext["message"]

        # Disabled guest bots returns error
        plugin.manager.guest_bots_enabled = False
        denied_all = await _call_action(
            {"room_id": room.room_id, "action": "bot_invite"}
        )
        assert denied_all["status"] == "error"
        assert "关闭" in denied_all["message"]

        # Missing room returns error
        missing = await _call_action(
            {"room_id": "nonexistent", "action": "bot_invite"}
        )
        assert missing["status"] == "error"

        # Admin Console frontend manager.js wires action: "bot_invite"
        manager_js = (ROOT / "pages" / "游戏管理台" / "manager.js").read_text(
            encoding="utf-8"
        )
        assert 'action: "bot_invite"' in manager_js
    finally:
        await _cleanup_plugin(plugin)


def test_conf_schema_guest_bots_contract_and_zero_select_type() -> None:
    schema = json.loads((ROOT / "_conf_schema.json").read_text(encoding="utf-8"))

    # Recursive check across ENTIRE schema: zero unsupported "type": "select"
    def _assert_no_select(node: Any, path: str = "root") -> None:
        if isinstance(node, dict):
            assert node.get("type") != "select", f'Unsupported "type": "select" at {path}'
            for k, v in node.items():
                _assert_no_select(v, f"{path}.{k}")
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                _assert_no_select(item, f"{path}[{idx}]")

    _assert_no_select(schema)

    gb = schema["guest_bots"]
    assert gb["type"] == "object"
    assert gb["description"]
    assert gb["hint"]
    items = gb["items"]

    assert items["enabled"]["type"] == "bool"
    assert items["enabled"]["default"] is True
    assert items["allow_external_api"]["type"] == "bool"
    assert items["allow_external_api"]["default"] is True
    assert items["max_guest_bots_per_room"]["type"] == "int"
    assert items["max_guest_bots_per_room"]["default"] == 4
    assert items["allow_guest_chat"]["type"] == "bool"
    assert items["allow_guest_chat"]["default"] is True
    assert items["local_guest_auto_chat_probability"]["type"] == "int"
    assert items["local_guest_auto_chat_probability"]["default"] == 35
    for field in items.values():
        assert field["description"]
        assert field["hint"]


@pytest.mark.asyncio
async def test_web_guest_bots_assets_csp_compliance_and_serving() -> None:
    js_path = ROOT / "web" / "guest_bots.js"
    css_path = ROOT / "web" / "guest_bots.css"
    html_path = ROOT / "web" / "index.html"

    assert js_path.is_file()
    assert css_path.is_file()
    assert "guest_bots.js" in GameRoomServer.ASSETS
    assert "guest_bots.css" in GameRoomServer.ASSETS

    js_text = js_path.read_text(encoding="utf-8")
    css_text = css_path.read_text(encoding="utf-8")
    html_text = html_path.read_text(encoding="utf-8")

    # Strict CSP / XSS static guards on guest_bots.js
    for forbidden in (
        "innerHTML",
        "outerHTML",
        "insertAdjacentHTML",
        "document.write",
        "eval(",
        "new Function",
        "javascript:",
        "https://",
        "http://",
    ):
        assert forbidden not in js_text, f"Forbidden pattern {forbidden!r} in guest_bots.js"
    assert "window.GameCompanionGuestBots" in js_text

    # Strict CSP & performance guards on guest_bots.css
    for forbidden in ("https://", "http://", "@import", "backdrop-filter"):
        assert forbidden not in css_text, f"Forbidden pattern {forbidden!r} in guest_bots.css"
    assert '[data-theme="light"]' in css_text
    assert "@media" in css_text

    # web/index.html loads guest_bots assets cleanly without inline <script> or external URLs
    assert "assets/guest_bots.css" in html_text
    assert "assets/guest_bots.js" in html_text
    assert 'id="inviteBotBtn"' in html_text
    assert "<script>" not in html_text
    assert "https://" not in html_text

    # Live HTTP static asset serving with CSP and ETag/304
    server = GameRoomServer(
        SimpleNamespace(public_base_url="", quick_tunnel=SimpleNamespace(url="", running=False)),
        RoomManager(),
        host="127.0.0.1",
        port=0,
        web_root=ROOT / "web",
    )
    async with TestClient(TestServer(server._build_app())) as client:
        r_idx = await client.get("/")
        assert r_idx.status == 200
        csp = r_idx.headers.get("Content-Security-Policy", "")
        assert "script-src 'self'" in csp
        assert "style-src 'self'" in csp

        r_js = await client.get("/assets/guest_bots.js")
        assert r_js.status == 200
        assert "javascript" in r_js.headers.get("Content-Type", "")
        js_etag = r_js.headers.get("ETag", "")
        assert js_etag
        assert (
            await client.get("/assets/guest_bots.js", headers={"If-None-Match": js_etag})
        ).status == 304

        r_css = await client.get("/assets/guest_bots.css")
        assert r_css.status == 200
        assert "text/css" in r_css.headers.get("Content-Type", "")
        css_etag = r_css.headers.get("ETag", "")
        assert css_etag
        assert (
            await client.get("/assets/guest_bots.css", headers={"If-None-Match": css_etag})
        ).status == 304


# ======================================================================
# 8. Event-Driven Long-Polling, skill.md & Ironclad Anti-Loop Shields
# ======================================================================


@pytest.mark.asyncio
async def test_external_bot_skill_markdown_and_guide_long_poll_metadata(
    tmp_path: Path,
) -> None:
    plugin = _make_plugin(tmp_path)
    plugin.public_base_url = "https://play.example.test"
    server = _make_server(plugin)

    try:
        async with TestClient(TestServer(server._build_app())) as client:
            r_skill = await client.get("/api/bot/skill.md")
            assert r_skill.status == 200
            assert "text/markdown" in r_skill.headers.get("Content-Type", "")
            md = await r_skill.text()
            assert "name: starlight-game-companion-player" in md
            assert "https://play.example.test/api/bot/join" in md
            assert "?wait=25" in md
            assert "wait_next" in md
            assert "chat_allowed_now" in md
            assert "严禁与其他 Bot 在聊天室" in md

            # Invite prompt also surfaces skill.md, ?wait=25, wait_next, and anti-loop guidance
            prompt = build_invite_prompt(
                "https://play.example.test/api/bot/join", "GCBOT-TEST-2345", "doudizhu"
            )
            assert "https://play.example.test/api/bot/skill.md" in prompt
            assert "?wait=25" in prompt
            assert "wait_next" in prompt
            assert "chat_allowed_now" in prompt

            # Disabled external API -> 403 on skill.md
            plugin.manager.allow_external_bot_api = False
            r_denied = await client.get("/api/bot/skill.md")
            assert r_denied.status == 403
    finally:
        await _cleanup_plugin(plugin)


@pytest.mark.asyncio
async def test_external_bot_event_driven_long_poll_and_wait_next_ignores_other_bot_chat(
    tmp_path: Path,
) -> None:
    host_prov = _FakeProvider(
        "host_main",
        "gpt-4o-mini",
        reply_fn=lambda _s, _p, _n: "宿主回应一句！",
    )
    plugin = _make_plugin(tmp_path, default_provider=host_prov)
    server = _make_server(plugin)

    try:
        room = await plugin.manager.create_room(
            source="group",
            session_id="aiocqhttp:group:long_poll_test",
            platform="aiocqhttp",
            group_id="770099",
            creator_qq="9911001",
            creator_name="长轮询房主",
            admin_room=False,
            game_type="doudizhu",
            difficulty="normal",
        )
        human = await plugin.manager.join(room)
        await plugin.manager.bind_visitor_identity(
            session_id=room.session_id,
            identity_token=human.binding_token,
            qq="9911001",
            display_name="长轮询房主",
        )

        async with TestClient(TestServer(server._build_app())) as client:
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/claim",
                    json={"visitor_token": human.token, "side": ""},
                    headers=_headers(client),
                )
            ).status == 200

            r_inv = await client.post(
                f"/api/room/{room.access_token}/bots/invite",
                json={"visitor_token": human.token, "max_uses": 2},
                headers=_headers(client),
            )
            code = (await r_inv.json())["data"]["invite_code"]

            # External Bot A & External Bot B join 3-player Doudizhu
            r_a = await client.post(
                "/api/bot/join",
                json={"invite_code": code, "name": "外服A", "auto_seat": True},
            )
            r_b = await client.post(
                "/api/bot/join",
                json={"invite_code": code, "name": "外服B", "auto_seat": True},
            )
            assert (r_a.status, r_b.status) == (200, 200)
            tok_a = (await r_a.json())["data"]["bot_token"]
            tok_b = (await r_b.json())["data"]["bot_token"]

            assert (
                await client.post(
                    f"/api/room/{room.access_token}/start",
                    json={
                        "visitor_token": human.token,
                        "options": {"target_players": 3, "fill_ai": False},
                    },
                    headers=_headers(client),
                )
            ).status == 200

            # Currently Human's turn to bid -> Bot A cannot act yet
            st_a0 = (await (await client.get(f"/api/bot/{tok_a}/state")).json())["data"]
            assert st_a0["can_act"] is False
            assert st_a0["long_poll_supported"] is True
            human_seq0 = st_a0["latest_human_msg_seq"]

            # 1) Bot A starts long-polling (?wait=4&since_msg_seq=human_seq0)
            poll_task = asyncio.create_task(
                client.get(
                    f"/api/bot/{tok_a}/state",
                    params={"wait": "4", "since_msg_seq": str(human_seq0)},
                )
            )
            await asyncio.sleep(0.12)
            assert not poll_task.done()

            # 2) Bot B chats AND Host Bot replies -> Bot A MUST stay asleep (zero bot-to-bot wakeup!)
            r_b_chat = await client.post(
                f"/api/bot/{tok_b}/chat", json={"text": "外服B先打个招呼！"}
            )
            assert r_b_chat.status == 200
            assert (await r_b_chat.json())["data"]["host_replied"] is True
            await asyncio.sleep(0.2)
            assert not poll_task.done(), "Long-poll MUST NOT wake up on another Bot's chat!"

            # 3) Human sends a real human message -> Bot A wakes up immediately!
            t0 = asyncio.get_running_loop().time()
            await plugin.manager.begin_room_chat(room, human.token, "人类进来说句话")
            resp_a_human = await asyncio.wait_for(poll_task, timeout=1.5)
            elapsed_human = asyncio.get_running_loop().time() - t0
            assert resp_a_human.status == 200
            assert elapsed_human < 1.0
            data_a_human = (await resp_a_human.json())["data"]
            assert data_a_human["long_poll_timed_out"] is False
            assert data_a_human["latest_human_msg_seq"] > human_seq0

            # 4) Bot A long-polls ?wait=4 -> Human bids 1 -> turn passes to Bot A -> instant wakeup!
            poll_turn_task = asyncio.create_task(
                client.get(f"/api/bot/{tok_a}/state", params={"wait": "4"})
            )
            await asyncio.sleep(0.1)
            assert not poll_turn_task.done()

            t1 = asyncio.get_running_loop().time()
            assert (
                await client.post(
                    f"/api/room/{room.access_token}/v13/action",
                    json={"visitor_token": human.token, "action": "bid", "score": 1},
                    headers=_headers(client),
                )
            ).status == 200
            resp_a_turn = await asyncio.wait_for(poll_turn_task, timeout=1.5)
            assert asyncio.get_running_loop().time() - t1 < 1.0
            data_a_turn = (await resp_a_turn.json())["data"]
            assert data_a_turn["can_act"] is True
            assert data_a_turn["long_poll_timed_out"] is False

            # 5) POST /act with wait_next=4: Bot A bids 2 -> waits for Bot B -> wakes when turn returns!
            act_wait_task = asyncio.create_task(
                client.post(
                    f"/api/bot/{tok_a}/act",
                    json={"action": "bid", "score": 2, "wait_next": 4},
                )
            )
            await asyncio.sleep(0.15)
            assert not act_wait_task.done()

            # Bot B passes (bid 0) -> Bot A becomes highest bidder (2) -> playing phase starts on Bot A!
            t2 = asyncio.get_running_loop().time()
            r_b_pass = await client.post(
                f"/api/bot/{tok_b}/act", json={"action": "bid", "score": 0}
            )
            assert r_b_pass.status == 200
            resp_a_next = await asyncio.wait_for(act_wait_task, timeout=1.5)
            assert asyncio.get_running_loop().time() - t2 < 1.0
            assert resp_a_next.status == 200
            data_a_next = (await resp_a_next.json())["data"]
            assert data_a_next["can_act"] is True
            assert data_a_next["long_poll_timed_out"] is False
            assert data_a_next["game"]["phase"] == "playing"

            # 6) Room destroy mid-wait wakes long-polling Bot B immediately with HTTP 410
            poll_b_close = asyncio.create_task(
                client.get(f"/api/bot/{tok_b}/state", params={"wait": "5"})
            )
            await asyncio.sleep(0.1)
            assert not poll_b_close.done()
            await plugin.manager.destroy(room.room_id, "测试结束关闭房间")
            resp_b_closed = await asyncio.wait_for(poll_b_close, timeout=1.5)
            assert resp_b_closed.status == 410
    finally:
        await _cleanup_plugin(plugin)


@pytest.mark.asyncio
async def test_multi_bot_ironclad_anti_infinite_chat_loop_and_rate_limits(
    tmp_path: Path,
) -> None:
    host_prov = _FakeProvider(
        "host_main",
        "gpt-4o-mini",
        reply_fn=lambda _s, _p, _n: "宿主也插一句！",
    )
    plugin = _make_plugin(tmp_path, default_provider=host_prov)
    server = _make_server(plugin)

    try:
        room = await plugin.manager.create_room(
            source="group",
            session_id="aiocqhttp:group:antiloop_wall",
            platform="aiocqhttp",
            group_id="880099",
            creator_qq="9922001",
            creator_name="防刷屏房主",
            admin_room=False,
            game_type="doudizhu",
            difficulty="normal",
        )
        human = await plugin.manager.join(room)
        await plugin.manager.bind_visitor_identity(
            session_id=room.session_id,
            identity_token=human.binding_token,
            qq="9922001",
            display_name="防刷屏房主",
        )

        async with TestClient(TestServer(server._build_app())) as client:
            r_inv = await client.post(
                f"/api/room/{room.access_token}/bots/invite",
                json={"visitor_token": human.token, "max_uses": 2},
                headers=_headers(client),
            )
            code = (await r_inv.json())["data"]["invite_code"]

            r_a = await client.post(
                "/api/bot/join",
                json={"invite_code": code, "name": "话痨A", "auto_seat": True},
            )
            r_b = await client.post(
                "/api/bot/join",
                json={"invite_code": code, "name": "话痨B", "auto_seat": True},
            )
            tok_a = (await r_a.json())["data"]["bot_token"]
            tok_b = (await r_b.json())["data"]["bot_token"]
            rec_a = plugin.manager.bot_registry.lookup_bot_token(tok_a)
            rec_b = plugin.manager.bot_registry.lookup_bot_token(tok_b)
            assert rec_a is not None and rec_b is not None
            vis_a = room.visitors[rec_a.visitor_token]
            vis_b = room.visitors[rec_b.visitor_token]

            # 1) Guest Bot CANNOT spoof human chat via /api/room/{access_token}/chat (403)
            with pytest.raises(PermissionError, match="专用 /api/bot"):
                await plugin.manager.begin_room_chat(room, vis_a.token, "冒充人类")

            # 2) Bot A speaks (consecutive=1) -> Host Bot replies (consecutive=2, chain=1)
            r1 = await client.post(f"/api/bot/{tok_a}/chat", json={"text": "第一句！"})
            assert r1.status == 200
            d1 = (await r1.json())["data"]
            assert d1["host_replied"] is True
            assert d1["consecutive_bot_chats"] == 2
            assert d1["chat_allowed_now"] is True

            # 3) Bot B speaks (consecutive=3) -> Host MUST NOT reply, AND cap is now reached!
            r2 = await client.post(f"/api/bot/{tok_b}/chat", json={"text": "第二句！"})
            assert r2.status == 200
            d2 = (await r2.json())["data"]
            assert d2["host_replied"] is False
            assert d2["consecutive_bot_chats"] == 3
            assert d2["chat_allowed_now"] is False

            # State payload clearly advertises chat_allowed_now=False to every Bot
            st_a = (await (await client.get(f"/api/bot/{tok_a}/state")).json())["data"]
            assert st_a["chat_allowed_now"] is False
            assert st_a["consecutive_bot_chats"] == 3
            assert "防无限互聊" in st_a["chat_block_reason"]

            # 4) Even after 2s cooldown AND room.touch() (e.g. Bot-vs-Bot moves), BOTH bots stay HARD BLOCKED!
            vis_a.last_chat_at -= 5.0
            vis_b.last_chat_at -= 5.0
            room.touch()
            assert room.bot_chat_chain_count == 0
            assert room.consecutive_bot_chats == 3

            r3_a = await client.post(
                f"/api/bot/{tok_a}/chat", json={"text": "尝试继续接话"}
            )
            assert r3_a.status == 400
            assert "防无限互聊" in (await r3_a.json())["message"]

            r3_b = await client.post(
                f"/api/bot/{tok_b}/chat", json={"text": "我也想接话"}
            )
            assert r3_b.status == 400
            assert "防无限互聊" in (await r3_b.json())["message"]

            # 5) Human speaks -> anti-loop wall resets immediately!
            await plugin.manager.begin_room_chat(room, human.token, "哈哈别吵啦继续玩")
            assert room.consecutive_bot_chats == 0
            st_a2 = (await (await client.get(f"/api/bot/{tok_a}/state")).json())["data"]
            assert st_a2["chat_allowed_now"] is True

            # 6) Duplicate message within 30s is rejected!
            r_dup = await client.post(f"/api/bot/{tok_a}/chat", json={"text": "第一句！"})
            assert r_dup.status == 400
            assert "重复" in (await r_dup.json())["message"]

            # 7) Per-bot 60s sliding-window limit (max 6 messages per minute even with human chatting!)
            for idx in range(2, 7):
                vis_a.last_chat_at -= 5.0
                human.last_chat_at -= 2.0
                await plugin.manager.begin_room_chat(room, human.token, f"人类发言{idx}")
                r_ok = await client.post(
                    f"/api/bot/{tok_a}/chat", json={"text": f"正常发言第{idx}条"}
                )
                assert r_ok.status == 200

            vis_a.last_chat_at -= 5.0
            human.last_chat_at -= 2.0
            await plugin.manager.begin_room_chat(room, human.token, "人类发言7")
            r_window = await client.post(
                f"/api/bot/{tok_a}/chat", json={"text": "超出每分钟上限的第7条"}
            )
            assert r_window.status == 400
            assert "每分钟最多" in (await r_window.json())["message"]
    finally:
        await _cleanup_plugin(plugin)
