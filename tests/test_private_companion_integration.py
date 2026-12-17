from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.room_manager import RoomManager


async def make_bound_room():
    manager = RoomManager(max_private_rooms=2)
    room = await manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )
    player = await manager.join(room)
    spectator = await manager.join(room)
    for visitor, qq, name in (
        (player, "10001", "玩家"),
        (spectator, "10002", "观众"),
    ):
        token = room.public_snapshot(visitor.token)["identity_token"]
        await manager.bind_visitor_identity(
            session_id=room.session_id,
            identity_token=str(token),
            qq=qq,
            display_name=name,
        )
    await manager.claim_and_start(room, player.token, "human_black")
    return manager, room, player, spectator


@pytest.mark.asyncio
async def test_game_result_is_reported_only_for_actual_bound_players() -> None:
    manager, room, player, _spectator = await make_bound_room()
    room.current_score.completed = 1
    room.current_score.human_wins = 1
    recorder = AsyncMock(return_value={"ok": True})
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = manager
    plugin.companion_afterglow_enabled = True
    plugin._private_companion_api = lambda: SimpleNamespace(  # type: ignore[method-assign]
        record_game_event=recorder
    )
    plugin._capture_round_participants(room, reset=True)
    room.chat_transcripts[player.qq] = [
        {"role": "user", "content": "刚才我有点走神"},
        {"role": "bot", "content": "那也算这一局。"},
    ]

    await plugin._report_companion_game_event(
        room,
        "round_finished",
        {"result": "human_win"},
    )

    recorder.assert_awaited_once()
    payload = recorder.await_args.args[0]
    assert payload["user_id"] == player.qq
    assert payload["bot_result"] == "bot_loss"
    assert payload["round_number"] == 1
    assert payload["event_id"].endswith(":round_finished:10001")
    assert "刚才我有点走神" in payload["recent_context"]
    assert "10002" not in payload["recent_context"]


def test_proactive_invite_respects_room_capacity_and_current_players() -> None:
    manager = RoomManager(max_private_rooms=1)
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = manager
    plugin.companion_invites_enabled = True
    plugin.server_enabled = True
    plugin.private_rooms_enabled = True

    assert plugin._companion_invite_available({"user": {"user_id": "10001"}})

    manager.rooms["occupied"] = SimpleNamespace(
        source="private",
        creator_qq="20001",
        player_qq="20001",
        multiplayer=SimpleNamespace(enabled=False),
        player=None,
    )
    assert not plugin._companion_invite_available({"user": {"user_id": "10001"}})


def test_proactive_invite_tolerates_malformed_afterglow_numbers() -> None:
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = RoomManager(max_private_rooms=1)
    plugin.companion_invites_enabled = True
    plugin.server_enabled = True
    plugin.private_rooms_enabled = True
    context = {
        "user": {
            "user_id": "10001",
            "game_afterglow": {
                "expires_at": "not-a-number",
                "invite_interest": "also-not-a-number",
                "game_label": "五子棋",
                "tone": "还想再赢回来",
            },
        }
    }

    assert plugin._companion_invite_available(context)
    result = plugin._execute_companion_invite(context)
    assert result["ok"] is True
    assert "五子棋、中国象棋" in result["context"]


def test_proactive_invite_registration_uses_companion_ability_api() -> None:
    captured = {}
    api = SimpleNamespace(
        register_proactive_ability=lambda spec: captured.update(spec) or True,
        unregister_proactive_ability=lambda _name: True,
    )
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.companion_invites_enabled = True
    plugin.companion_invite_probability = 0.18
    plugin.companion_invite_cooldown_hours = 24
    plugin._companion_invite_api = None
    plugin._next_companion_registration_at = 0.0
    plugin._private_companion_api = lambda: api  # type: ignore[method-assign]

    assert plugin._register_companion_invite_ability()
    assert captured["name"] == "game_companion_invite"
    assert captured["availability"] == plugin._companion_invite_available
    assert captured["executor"] == plugin._execute_companion_invite
    assert captured["default_enabled"] is True


@pytest.mark.asyncio
async def test_v2_star_discovery_readonly_snapshot_and_bot_name() -> None:
    realtime_mock = AsyncMock(side_effect=AssertionError("must not call get_realtime_context on 7.x"))
    snapshot_mock = AsyncMock(
        return_value={
            "schema": "companion.role-context-snapshot.v1",
            "role_state": {
                "mood": "轻松愉快",
                "energy": 82,
                "location": "书房",
                "conditions": [{"kind": "state", "text": "刚泡好红茶"}],
            },
            "life_lease": {"activity": "听雨看书"},
            "calendar_items": [{"title": "晚上九点散步"}],
            "role_profile": {"name": "星野"},
        }
    )
    api = SimpleNamespace(
        api_version="companion.product.v1",
        readonly_context_api_version="companion.readonly-context.v1",
        get_role_context_snapshot=snapshot_mock,
        get_realtime_context=realtime_mock,
        manifest=lambda: {
            "product": {"version": "7.5.9"},
            "providers": [{"plugin_id": "astrbot_plugin_game_companion"}],
            "extensions": [],
        },
    )
    star = SimpleNamespace(
        root_dir_name="astrbot_plugin_private_companion",
        version="7.5.9",
        activated=True,
        star_cls=SimpleNamespace(extension_api=api),
    )
    manager, room, player, _spectator = await make_bound_room()
    room.visitors.pop(_spectator.token, None)
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(get_all_stars=lambda: [star])
    plugin.manager = manager

    scene = await plugin._companion_scene_prompt(room)
    assert "心情：轻松愉快" in scene
    assert "精力：82" in scene
    assert "位置：书房" in scene
    assert "听雨看书" in scene
    assert "晚上九点散步" in scene
    realtime_mock.assert_not_awaited()

    visitor_scene = await plugin._companion_scene_for_visitor(room, player)
    assert "心情：轻松愉快" in visitor_scene

    bot_name = await plugin._resolve_bot_display_name(room)
    assert bot_name == "星野"

    diag = plugin._private_companion_status_snapshot()
    assert diag["state"] == "connected"
    assert diag["mode"] == "v2"
    assert diag["version"] == "7.5.9"
    assert diag["capabilities"]["readonly_context"] is True
    assert diag["capabilities"]["bot_identity"] is True
    assert diag["capabilities"]["external_provider_registered"] is True
    assert diag["bundled_game_active"] is False

    # Disabled or duplicate star must never be invoked.
    star.activated = False
    assert plugin._private_companion_api() is None
    assert plugin._private_companion_status_snapshot()["state"] == "disabled"
    star.activated = True
    plugin.context = SimpleNamespace(get_all_stars=lambda: [star, star])
    assert plugin._private_companion_api() is None
    assert plugin._private_companion_status_snapshot()["state"] == "conflict"


def test_v2_status_snapshot_flags_active_bundled_game_coexistence() -> None:
    api = SimpleNamespace(
        api_version="companion.product.v1",
        readonly_context_api_version="companion.readonly-context.v1",
        get_role_context_snapshot=AsyncMock(return_value=None),
        manifest=lambda: {
            "product": {"version": "7.5.3"},
            "providers": [],
            "extensions": [{"extension_id": "game", "integration_state": "connected"}],
        },
    )
    star = SimpleNamespace(
        root_dir_name="astrbot_plugin_private_companion",
        version="7.5.3",
        activated=True,
        star_cls=SimpleNamespace(extension_api=api),
    )
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(get_all_stars=lambda: [star])
    diag = plugin._private_companion_status_snapshot()
    assert diag["bundled_game_active"] is True
    assert "6331" in diag["coexistence_warning"]


def test_proactive_invite_skips_repeat_probe_for_unsupported_v2_api() -> None:
    api = SimpleNamespace(api_version="companion.product.v1")
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.companion_invites_enabled = True
    plugin.companion_invite_probability = 0.18
    plugin.companion_invite_cooldown_hours = 24
    plugin._companion_invite_api = None
    plugin._companion_invite_unsupported_api = None
    plugin._next_companion_registration_at = 0.0
    plugin._private_companion_api = lambda: api  # type: ignore[method-assign]

    assert plugin._register_companion_invite_ability() is False
    assert plugin._companion_invite_unsupported_api is api
    plugin._next_companion_registration_at = 0.0
    assert plugin._register_companion_invite_ability() is False


@pytest.mark.asyncio
async def test_legacy_v1_realtime_context_supports_sync_and_async() -> None:
    manager, room, _player, spectator = await make_bound_room()
    room.visitors.pop(spectator.token, None)
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = manager
    plugin._private_companion_api = lambda: SimpleNamespace(  # type: ignore[method-assign]
        get_realtime_context=lambda uid, purpose="game": {"prompt": f"sync:{uid}:{purpose}"}
    )
    assert await plugin._companion_scene_prompt(room) == "sync:10001:game"

    plugin._private_companion_api = lambda: SimpleNamespace(  # type: ignore[method-assign]
        get_realtime_context=AsyncMock(return_value={"prompt": "async:10001"})
    )
    assert await plugin._companion_scene_prompt(room) == "async:10001"


@pytest.mark.asyncio
async def test_extension_api_status_local_url_and_mobile_rematch() -> None:
    from astrbot_plugin_game_companion.main import GameCompanionExtensionAPI

    manager = RoomManager(max_private_rooms=2)
    server = SimpleNamespace(
        running=False,
        local_base_url="http://127.0.0.1:6331",
        start=AsyncMock(),
    )
    async def start_server() -> None:
        server.running = True
    server.start.side_effect = start_server

    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace()
    plugin.manager = manager
    plugin.room_server = server
    plugin.server_enabled = True
    plugin.private_rooms_enabled = True
    plugin.enabled_games = dict(manager.enabled_games)
    plugin._choose_difficulty = AsyncMock(return_value="normal")  # type: ignore[method-assign]
    plugin._resolve_bot_display_name = AsyncMock(return_value="星野")  # type: ignore[method-assign]
    ext = GameCompanionExtensionAPI(plugin)

    assert ext.api_version == "companion.external-game.v1"
    status = ext.companion_v2_status()
    assert status == {
        "schema": "companion.provider-status.v1",
        "plugin_id": "astrbot_plugin_game_companion",
        "enabled": True,
        "runtime_ready": True,
    }
    assert server.running is False
    assert ext.local_base_url() == ""

    created = await ext.mobile_create_room("u-100", "tictactoe", via_mobile_gateway=True)
    assert ext.local_base_url() == "http://127.0.0.1:6331"
    room_id = created["room_id"]

    # Another user cannot rematch someone else's mobile room.
    with pytest.raises(LookupError):
        await ext.mobile_rematch_room("u-other", room_id, via_mobile_gateway=True)

    # Active round requires force=True.
    with pytest.raises(ValueError, match="尚未结束"):
        await ext.mobile_rematch_room("u-100", room_id, via_mobile_gateway=True)

    # Finished round restarts in place preserving room_id.
    manager.rooms[room_id].status = "finished"
    rematched = await ext.mobile_rematch_room("u-100", room_id, via_mobile_gateway=True)
    assert rematched["rematched"] is True
    assert rematched["previous_room_id"] == room_id
    assert rematched["room_id"] == room_id
    assert "/room/" in rematched["url"]

    # Force rematch while active recreates a clean room.
    forced = await ext.mobile_rematch_room(
        "u-100", room_id, force=True, via_mobile_gateway=True
    )
    assert forced["rematched"] is True
    assert forced["previous_room_id"] == room_id
    assert forced["room_id"] != room_id
    assert "/room/" in forced["url"]


@pytest.mark.asyncio
async def test_memory_companion_v26_star_discovery_and_attribution_fields() -> None:
    composer = AsyncMock(return_value="记得你喜欢下五子棋")
    recorder = AsyncMock(return_value="game-companion-r1-10001")
    bridge = SimpleNamespace(
        _active=True,
        _plugin=SimpleNamespace(_terminated=False),
        compose_context=composer,
        record_shared_experience=recorder,
    )
    star = SimpleNamespace(
        root_dir_name="astrbot_plugin_memory_companion",
        version="2.6.15",
        activated=True,
        star_cls=SimpleNamespace(_terminated=False, memory_companion=bridge),
    )
    manager, room, player, spectator = await make_bound_room()
    room.visitors.pop(spectator.token, None)
    room.bot_name = "星野"
    room.current_score.completed = 1
    room.current_score.human_wins = 1
    room.confirmed_participant_qqs.add(player.qq)

    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.context = SimpleNamespace(get_all_stars=lambda: [star])
    plugin.manager = manager
    plugin.record_shared_experience = True
    plugin._resolve_persona_data = AsyncMock(return_value=("人设文本", "星野人格"))  # type: ignore[method-assign]

    assert plugin._memory_bridge() is bridge
    ctx_text = await plugin._memory_context(room, "刚才那步")
    assert ctx_text == "记得你喜欢下五子棋"
    sent_ctx = composer.await_args.kwargs["session_context"]
    assert sent_ctx["persona_id"] == "星野人格"
    assert sent_ctx["user_name"] == "玩家"

    await plugin._memory_context_for_visitor(room, player, "下盘继续")
    assert composer.await_args.kwargs["session_context"]["persona_id"] == "星野人格"

    # Private room writes private_pair with empty group_id, persona_id, and bot_name.
    await plugin._record_room_memory(room)
    priv_kw = recorder.await_args.kwargs
    assert priv_kw["scope"] == "private"
    assert priv_kw["visibility"] == "private_pair"
    assert priv_kw["group_id"] == ""
    assert priv_kw["persona_id"] == "星野人格"
    assert priv_kw["bot_name"] == "星野"

    # Group room writes group_public scoped to room.group_id.
    room.source = "group"
    room.group_id = "888999"
    await plugin._record_room_memory(room)
    grp_kw = recorder.await_args.kwargs
    assert grp_kw["scope"] == "group"
    assert grp_kw["visibility"] == "group_public"
    assert grp_kw["group_id"] == "888999"
    assert grp_kw["persona_id"] == "星野人格"

    # Deactivated bridge, terminated instance, disabled star, or duplicate star must fail closed.
    bridge._active = False
    assert plugin._memory_bridge() is None
    assert plugin._memory_bridge_record()[2] == "inactive"
    bridge._active = True
    star.star_cls._terminated = True
    assert plugin._memory_bridge() is None
    assert plugin._memory_bridge_record()[2] == "disabled"
    star.star_cls._terminated = False
    star.activated = False
    assert plugin._memory_bridge() is None
    star.activated = True
    plugin.context = SimpleNamespace(get_all_stars=lambda: [star, star])
    assert plugin._memory_bridge() is None
    assert plugin._memory_bridge_record()[2] == "conflict"


def test_cep_mobile_game_provider_register_reload_inactive_and_unregister() -> None:
    from astrbot_plugin_game_companion.main import GameCompanionExtensionAPI

    class FakeCEPBusAPI:
        def __init__(self, tag: str) -> None:
            self.tag = tag
            self.entries: dict[str, dict[str, object]] = {}
            self.register_calls = 0
            self.unregistered: list[str] = []

        def register_mobile_game_provider(
            self,
            provider_id: str,
            provider: object,
            *,
            priority: int = 50,
            is_active=None,
            namespace: str | None = None,
        ) -> str:
            self.register_calls += 1
            tok = f"game:{provider_id}:{self.tag}:{self.register_calls}"
            self.entries[tok] = {
                "provider_id": provider_id,
                "provider": provider,
                "priority": priority,
                "is_active": is_active,
                "namespace": namespace,
            }
            return tok

        def unregister_mobile_game_provider(self, token_or_id: str) -> bool:
            self.unregistered.append(token_or_id)
            return self.entries.pop(token_or_id, None) is not None

        def list_mobile_game_providers(self) -> list[tuple[str, object]]:
            out: list[tuple[str, object]] = []
            for entry in self.entries.values():
                fn = entry["is_active"]
                if callable(fn) and not fn():
                    continue
                out.append((str(entry["provider_id"]), entry["provider"]))
            return out

    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.server_enabled = True
    plugin.extension_api = GameCompanionExtensionAPI(plugin)
    plugin._mobile_game_provider_api = None
    plugin._mobile_game_provider_unsupported_api = None
    plugin._mobile_game_provider_token = ""
    plugin._next_mobile_game_reg_at = 0.0

    # 1. Fail-open when companion plugin is missing
    plugin._private_companion_api = lambda: None  # type: ignore[method-assign]
    assert plugin._register_companion_mobile_game_provider() is False

    # 2. Fail-open & cache unsupported older companion plugin
    old_api = SimpleNamespace(api_version="1.0")
    plugin._next_mobile_game_reg_at = 0.0
    plugin._private_companion_api = lambda: old_api  # type: ignore[method-assign]
    assert plugin._register_companion_mobile_game_provider() is False
    assert plugin._mobile_game_provider_unsupported_api is old_api

    # 3. Register on CEP v1/v2 companion API
    bus1 = FakeCEPBusAPI("bus1")
    plugin._next_mobile_game_reg_at = 0.0
    plugin._private_companion_api = lambda: bus1  # type: ignore[method-assign]
    assert plugin._register_companion_mobile_game_provider() is True
    assert bus1.register_calls == 1
    assert len(bus1.list_mobile_game_providers()) == 1
    tok1 = plugin._mobile_game_provider_token
    assert bus1.entries[tok1]["priority"] == 60
    assert bus1.entries[tok1]["namespace"] == "game_companion"
    assert bus1.entries[tok1]["provider"] is plugin.extension_api

    # 4. Disabling server_enabled makes active_providers() empty, but MUST NOT
    # trigger a 15s re-registration loop.
    plugin.server_enabled = False
    assert bus1.list_mobile_game_providers() == []
    plugin._next_mobile_game_reg_at = 0.0
    assert plugin._register_companion_mobile_game_provider() is True
    assert bus1.register_calls == 1

    # 5. Re-enabling server_enabled restores visibility; if bus cleared entries, re-register.
    plugin.server_enabled = True
    assert len(bus1.list_mobile_game_providers()) == 1
    bus1.entries.clear()
    plugin._next_mobile_game_reg_at = 0.0
    assert plugin._register_companion_mobile_game_provider() is True
    assert bus1.register_calls == 2

    # 6. Companion plugin hot-reload produces a new API instance -> unregister old & bind new
    bus2 = FakeCEPBusAPI("bus2")
    old_tok = plugin._mobile_game_provider_token
    plugin._next_mobile_game_reg_at = 0.0
    plugin._private_companion_api = lambda: bus2  # type: ignore[method-assign]
    assert plugin._register_companion_mobile_game_provider() is True
    assert old_tok in bus1.unregistered
    assert bus2.register_calls == 1
    tok2 = plugin._mobile_game_provider_token

    # 7. Unregister on terminate cleanly removes token from active bus
    plugin._unregister_companion_mobile_game_provider()
    assert tok2 in bus2.unregistered
    assert plugin._mobile_game_provider_token == ""
    assert plugin._mobile_game_provider_api is None
