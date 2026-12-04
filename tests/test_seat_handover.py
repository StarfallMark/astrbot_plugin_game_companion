from __future__ import annotations

import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.room_manager import RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer

ROOT = Path(__file__).resolve().parents[1]


async def _make_group_room(
    manager: RoomManager,
    *,
    game_type: str = "gomoku",
    admin_room: bool = False,
):
    return await manager.create_room(
        source="group",
        session_id="aiocqhttp:GroupMessage:888001",
        platform="aiocqhttp",
        group_id="888001",
        creator_qq="10001",
        creator_name="一号房主",
        admin_room=admin_room,
        game_type=game_type,
        difficulty="normal",
    )


async def _bind_visitor(
    manager: RoomManager, room, visitor, *, qq: str, name: str
) -> None:
    await manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=visitor.binding_token,
        qq=qq,
        display_name=name,
    )


@pytest.mark.asyncio
async def test_group_gomoku_player_exits_midgame_seat_auto_releases_and_friend_continues() -> None:
    """Exact group-chat bug: Player 1 plays Gomoku and closes browser; Player 2 takes over."""
    manager = RoomManager(max_group_rooms=1, empty_player_timeout=60, idle_timeout=300)
    room = await _make_group_room(manager, game_type="gomoku")
    p1 = await manager.join(room)
    p2 = await manager.join(room)
    await _bind_visitor(manager, room, p1, qq="10001", name="玩家甲")
    await _bind_visitor(manager, room, p2, qq="10002", name="玩家乙")

    await manager.claim_and_start(room, p1.token, "human_black")
    await manager.player_move(room, p1.token, row=7, column=7)
    moves_before = len(room.game.history)
    assert moves_before >= 1

    # Player 1 closes browser; Player 2 stays online polling
    t0 = time.time()
    p1.connected = False
    p1.left_at = t0
    p1.last_seen_at = t0
    p2.connected = True
    p2.last_seen_at = t0 + 9.0

    # Within 8s grace: protected from accidental refresh hijacking
    assert await manager.sweep_expired(now=t0 + 5.0) == []
    assert room.player_token == p1.token
    with pytest.raises(ValueError, match="玩家席已经有人"):
        await manager.claim_and_start(room, p2.token, "human_black", now=t0 + 5.0)

    # After 8s grace: room stays ALIVE (because p2 is online), p1's seat auto-releases!
    assert await manager.sweep_expired(now=t0 + 9.0) == []
    assert room.room_id in manager.rooms
    assert room.player_token == ""
    assert room.status == "active"
    assert room.game is not None and len(room.game.history) == moves_before

    snap2 = room.public_snapshot(p2.token)
    assert snap2["can_takeover_seat"] is True

    # Player 2 claims seat and seamlessly continues the EXACT Gomoku board!
    await manager.claim_and_start(room, p2.token, "human_black", now=t0 + 9.5)
    assert room.player_token == p2.token
    assert room.player_qq == "10002"
    assert room.status == "active"
    assert len(room.game.history) == moves_before

    # Player 2 can immediately play the next move
    await manager.player_move(room, p2.token, row=7, column=8)
    assert len(room.game.history) > moves_before


@pytest.mark.asyncio
async def test_group_gomoku_finished_player_exits_keeps_room_alive_for_spectator() -> None:
    """When Player 1 finishes Gomoku and closes browser, waiting group friend can start next game."""
    manager = RoomManager(max_group_rooms=1, empty_player_timeout=60, idle_timeout=300)
    room = await _make_group_room(manager, game_type="gomoku")
    p1 = await manager.join(room)
    p2 = await manager.join(room)
    await _bind_visitor(manager, room, p1, qq="10001", name="玩家甲")
    await _bind_visitor(manager, room, p2, qq="10002", name="玩家乙")

    await manager.claim_and_start(room, p1.token, "human_black")
    room.status = "finished"
    room.game.winner = room.game.human_color

    t0 = time.time()
    p1.connected = False
    p1.left_at = t0
    p1.last_seen_at = t0
    p2.connected = True
    p2.last_seen_at = t0 + 9.0

    # Must NOT destroy room while p2 is online; instead vacates seat & resets to setup
    assert await manager.sweep_expired(now=t0 + 9.0) == []
    assert room.room_id in manager.rooms
    assert room.player_token == ""
    assert room.status == "setup"
    assert room.game is None

    # Player 2 joins and immediately starts a brand-new Gomoku game
    await manager.claim_and_start(room, p2.token, "human_black", now=t0 + 10.0)
    assert room.player_token == p2.token
    assert room.status == "active"
    assert room.game is not None and room.game.history == []


@pytest.mark.asyncio
async def test_direct_takeover_works_on_silent_heartbeat_timeout_without_sweep() -> None:
    """Even before watchdog runs, Player 2 can take over after silent 30s tab disconnect."""
    manager = RoomManager(max_group_rooms=1)
    room = await _make_group_room(manager, game_type="gomoku")
    p1 = await manager.join(room)
    p2 = await manager.join(room)
    await _bind_visitor(manager, room, p1, qq="10001", name="玩家甲")
    await _bind_visitor(manager, room, p2, qq="10002", name="玩家乙")

    await manager.claim_and_start(room, p1.token, "human_black")
    await manager.confirm_creator(room, "10001")
    assert room.player_seat_locked is True

    # Simulate silent crash (no leave() call, heartbeat stopped 31s ago)
    t0 = time.time()
    p1.last_seen_at = t0 - 31.0
    p1.left_at = None

    snap2 = room.public_snapshot(p2.token)
    assert snap2["player_offline"] is True
    assert snap2["can_takeover_seat"] is True

    await manager.claim_and_start(room, p2.token, "human_black", now=t0)
    assert room.player_token == p2.token
    assert room.player_qq == "10002"
    assert room.player_seat_locked is False


@pytest.mark.asyncio
async def test_voluntary_leave_seat_and_1v1_online_and_offline_swap() -> None:
    """Support voluntary leave_seat, 1v1 online swap, and instant offline swap."""
    manager = RoomManager(
        max_group_rooms=2, swap_request_cooldown=30, swap_request_expiry=20
    )
    room = await _make_group_room(manager, game_type="gomoku")
    p1 = await manager.join(room)
    p2 = await manager.join(room)
    await _bind_visitor(manager, room, p1, qq="10001", name="玩家甲")
    await _bind_visitor(manager, room, p2, qq="10002", name="玩家乙")

    await manager.claim_and_start(room, p1.token, "human_black")
    assert room.public_snapshot(p1.token)["can_leave_seat"] is True
    assert room.public_snapshot(p2.token)["can_request_swap"] is True

    # 1. Online 1v1 swap request -> accept
    t_now = time.time()
    req_id = await manager.request_seat_swap(room, p2.token, p1.number, now=t_now)
    assert req_id != ""
    snap1 = room.public_snapshot(p1.token)
    assert len(snap1["incoming_swap_requests"]) == 1

    accepted = await manager.resolve_seat_swap(
        room, p1.token, req_id, accepted=True, now=t_now + 2.0
    )
    assert accepted is True
    assert room.player_token == p2.token
    assert room.player_qq == "10002"
    assert room.status == "active"

    # 2. Voluntary leave_seat -> p2 steps down to spectator, p1 claims back
    await manager.leave_seat(room, p2.token)
    assert room.player_token == ""
    assert room.public_snapshot(p2.token)["is_player"] is False
    assert room.public_snapshot(p1.token)["can_takeover_seat"] is True

    await manager.claim_and_start(room, p1.token, "human_black")
    assert room.player_token == p1.token

    # 3. Offline instant swap takeover via request_seat_swap
    t_off = time.time()
    p1.connected = False
    p1.left_at = t_off - 10.0
    p1.last_seen_at = t_off - 10.0
    immediate_id = await manager.request_seat_swap(
        room, p2.token, p1.number, now=t_off
    )
    assert immediate_id == ""
    assert room.player_token == p2.token
    assert room.player_qq == "10002"


@pytest.mark.asyncio
async def test_multiplayer_party_lobby_releases_departed_host_and_blocks_midgame_leave() -> None:
    """In Werewolf lobby, offline host auto-releases to friend; mid-game blocks leave_seat."""
    manager = RoomManager()
    room = await _make_group_room(manager, game_type="werewolf")
    p1 = await manager.join(room)
    p2 = await manager.join(room)
    await _bind_visitor(manager, room, p1, qq="10001", name="房主甲")
    await _bind_visitor(manager, room, p2, qq="10002", name="旅人乙")

    await manager.claim_and_start(room, p1.token, "")
    await manager.claim_and_start(room, p2.token, "")
    assert room.player_token == p1.token

    # Host closes browser while still in setup lobby
    t0 = time.time()
    p1.connected = False
    p1.left_at = t0
    p1.last_seen_at = t0
    p2.connected = True
    p2.last_seen_at = t0 + 9.0

    assert await manager.sweep_expired(now=t0 + 9.0) == []
    assert room.player_token == p2.token
    assert [seat.visitor_token for seat in room.multiplayer.seats] == [p2.token]

    # Start Werewolf game with AI fill; mid-game leave_seat must be blocked cleanly
    await manager.start_game(
        room, p2.token, "", options={"fill_ai": True, "ai_speech_mode": "rule"}
    )
    assert room.status == "active"
    assert room.public_snapshot(p2.token)["can_leave_seat"] is False
    with pytest.raises(ValueError, match="本局进行中"):
        await manager.leave_seat(room, p2.token)


@pytest.mark.asyncio
async def test_http_seat_leave_and_1v1_swap_endpoints_and_admin_guard() -> None:
    """End-to-end HTTP check of /seat/leave, /seat/swap/request, /seat/swap/respond & admin guard."""
    manager = RoomManager(
        max_group_rooms=2, swap_request_cooldown=30, swap_request_expiry=20
    )
    plugin = SimpleNamespace(
        trusted_browser_enabled=False,
        trusted_identity_store=None,
        lite_ui_mode=False,
    )
    server = GameRoomServer(
        plugin, manager, host="127.0.0.1", port=0, web_root=ROOT / "web"
    )
    app = server._build_app()

    room = await _make_group_room(manager, game_type="gomoku")
    admin_room = await _make_group_room(manager, game_type="gomoku", admin_room=True)

    async with TestClient(TestServer(app)) as client:
        origin = {"Origin": str(client.make_url("/")).rstrip("/")}

        r1 = await client.post(
            f"/api/room/{room.access_token}/join", json={}, headers=origin
        )
        t1 = (await r1.json())["data"]["visitor_token"]
        r2 = await client.post(
            f"/api/room/{room.access_token}/join", json={}, headers=origin
        )
        t2 = (await r2.json())["data"]["visitor_token"]

        v1 = room.visitors[t1]
        v2 = room.visitors[t2]
        await _bind_visitor(manager, room, v1, qq="20001", name="甲")
        await _bind_visitor(manager, room, v2, qq="20002", name="乙")

        # Player 1 claims & starts Gomoku
        res_claim = await client.post(
            f"/api/room/{room.access_token}/claim",
            json={"visitor_token": t1, "side": "human_black"},
            headers=origin,
        )
        assert res_claim.status == 200
        assert (await res_claim.json())["data"]["room"]["can_leave_seat"] is True

        # Player 2 requests 1v1 swap via HTTP
        res_swap = await client.post(
            f"/api/room/{room.access_token}/seat/swap/request",
            json={"visitor_token": t2, "target_number": v1.number},
            headers=origin,
        )
        assert res_swap.status == 200
        swap_data = (await res_swap.json())["data"]
        assert swap_data["immediate"] is False
        req_id = swap_data["request_id"]

        # Player 1 accepts swap via HTTP
        res_resp = await client.post(
            f"/api/room/{room.access_token}/seat/swap/respond",
            json={"visitor_token": t1, "request_id": req_id, "accepted": True},
            headers=origin,
        )
        assert res_resp.status == 200
        assert room.player_token == t2

        # Player 2 voluntarily leaves seat via HTTP /seat/leave
        res_leave = await client.post(
            f"/api/room/{room.access_token}/seat/leave",
            json={"visitor_token": t2},
            headers=origin,
        )
        assert res_leave.status == 200
        leave_data = (await res_leave.json())["data"]
        assert leave_data["left_seat"] is True
        assert leave_data["room"]["is_player"] is False
        assert leave_data["room"]["can_takeover_seat"] is True

        # Admin room still forbids self leave_seat
        ra = await client.post(
            f"/api/room/{admin_room.access_token}/join", json={}, headers=origin
        )
        ta = (await ra.json())["data"]["visitor_token"]
        await manager.assign_player(admin_room, admin_room.visitors[ta].number, "30001")
        res_admin_leave = await client.post(
            f"/api/room/{admin_room.access_token}/seat/leave",
            json={"visitor_token": ta},
            headers=origin,
        )
        assert res_admin_leave.status == 400
