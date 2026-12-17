from __future__ import annotations

import socket
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from astrbot_plugin_game_companion.blackjack import BlackjackCard, BlackjackGame
from astrbot_plugin_game_companion.pig_dice import PigDiceGame
from astrbot_plugin_game_companion.room_manager import RoomManager
from astrbot_plugin_game_companion.server import GameRoomServer


class EndingXiangqiEngine:
    async def ensure_ready(self) -> None:
        return None

    async def legal_moves(self, moves: list[str]) -> list[str]:
        return ["a3a4"] if not moves else []


def fixed_blackjack_shoe(ranks: list[str]) -> list[BlackjackCard]:
    suits = ("♠", "♥", "♦", "♣")
    return [
        BlackjackCard(rank=rank, suit=suits[index % 4])
        for index, rank in enumerate(reversed(ranks))
    ]


def make_server(port: int = 6331, plugin=None) -> GameRoomServer:
    plugin = plugin or SimpleNamespace(
        public_base_url="", quick_tunnel=SimpleNamespace(url="", running=False)
    )
    return GameRoomServer(
        plugin,
        RoomManager(),
        host="127.0.0.1",
        port=port,
        web_root=Path(__file__).resolve().parents[1] / "web",
    )


@pytest.mark.asyncio
async def test_chat_endpoint_routes_message_to_plugin_without_qq_transport() -> None:
    plugin = SimpleNamespace(
        public_base_url="",
        quick_tunnel=SimpleNamespace(url="", running=False),
        submit_room_chat=AsyncMock(
            return_value={"action": "chat", "reply": "房间内回复"}
        ),
    )
    server = make_server(0, plugin)
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        difficulty="normal",
    )
    visitor = await server.manager.join(room)

    async with TestClient(TestServer(server._build_app())) as client:
        response = await client.post(
            f"/api/room/{room.access_token}/chat",
            json={"visitor_token": visitor.token, "text": "你好"},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        payload = await response.json()

    assert response.status == 200
    assert payload["data"]["reply"] == "房间内回复"
    plugin.submit_room_chat.assert_awaited_once_with(
        room, "你好", visitor_token=visitor.token
    )


@pytest.mark.asyncio
async def test_blackjack_action_endpoint_advances_the_round() -> None:
    server = make_server()
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="blackjack",
        difficulty="normal",
    )
    visitor = await server.manager.join(room)
    await server.manager.claim_and_start(room, visitor.token, "")
    room.game = BlackjackGame.deal(
        difficulty="normal",
        player_numbers=[visitor.number],
        shoe=fixed_blackjack_shoe(["10", "10", "10", "10"]),
    )
    room.status = "active"

    async with TestClient(TestServer(server._build_app())) as client:
        response = await client.post(
            f"/api/room/{room.access_token}/blackjack/action",
            json={"visitor_token": visitor.token, "action": "stand"},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        payload = await response.json()

    assert response.status == 200
    assert payload["data"]["room"]["status"] == "finished"
    assert payload["data"]["room"]["game"]["finished"] is True
    assert payload["data"]["room"]["game"]["results"][str(visitor.number)] == "push"


def test_origin_requires_exact_local_or_public_origin() -> None:
    server = make_server()
    same = SimpleNamespace(
        headers={"Origin": "http://127.0.0.1:6331"},
        scheme="http",
        host="127.0.0.1:6331",
    )
    foreign = SimpleNamespace(
        headers={"Origin": "https://attacker.example"},
        scheme="http",
        host="127.0.0.1:6331",
    )

    assert server._origin_allowed(same)
    assert not server._origin_allowed(foreign)


def test_public_https_origin_is_exact() -> None:
    server = make_server()
    server.plugin.public_base_url = "https://games.example.com/path"
    allowed = SimpleNamespace(
        headers={"Origin": "https://games.example.com"},
        scheme="http",
        host="127.0.0.1:6331",
    )
    wrong_port = SimpleNamespace(
        headers={"Origin": "https://games.example.com:8443"},
        scheme="http",
        host="127.0.0.1:6331",
    )

    assert server._origin_allowed(allowed)
    assert not server._origin_allowed(wrong_port)


@pytest.mark.asyncio
async def test_server_skips_an_occupied_port_without_touching_listener() -> None:
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.bind(("127.0.0.1", 0))
    blocker.listen(1)
    occupied_port = blocker.getsockname()[1]
    if occupied_port >= 65535:
        blocker.close()
        pytest.skip("No next TCP port is available")
    server = make_server(occupied_port)
    try:
        await server.start()
        assert server.port > occupied_port
        assert blocker.getsockname()[1] == occupied_port
    finally:
        await server.stop()
        blocker.close()


def test_security_policy_blocks_external_assets_and_framing() -> None:
    headers = make_server()._headers("text/html")

    assert "script-src 'self'" in headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert headers["Referrer-Policy"] == "no-referrer"


@pytest.mark.asyncio
async def test_expired_room_api_returns_structured_close_reason() -> None:
    server = make_server(0)
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        difficulty="normal",
    )
    access_token = room.access_token
    await server.manager.destroy(room.room_id, "房间测试关闭")

    app = server._build_app()
    async with TestClient(TestServer(app)) as client:
        response = await client.get(f"/api/room/{access_token}/state")
        payload = await response.json()

    assert response.status == 410
    assert payload == {"status": "error", "message": "房间测试关闭"}


@pytest.mark.asyncio
async def test_same_origin_leave_beacon_records_browser_departure() -> None:
    server = make_server(0)
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        difficulty="normal",
    )
    visitor = await server.manager.join(room)

    app = server._build_app()
    async with TestClient(TestServer(app)) as client:
        response = await client.post(
            f"/api/room/{room.access_token}/leave",
            json={"visitor_token": visitor.token},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        payload = await response.json()

    assert response.status == 200
    assert payload == {"status": "ok", "data": {"left": True}}
    assert not visitor.connected
    assert visitor.left_at is not None


@pytest.mark.asyncio
async def test_browser_cannot_claim_player_seat_before_qq_binding() -> None:
    server = make_server(0)
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        difficulty="normal",
    )
    visitor = await server.manager.join(room)
    app = server._build_app()
    async with TestClient(TestServer(app)) as client:
        response = await client.post(
            f"/api/room/{room.access_token}/claim",
            json={"visitor_token": visitor.token, "side": "human_black"},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        payload = await response.json()

        identity_token = room.public_snapshot(visitor.token)["identity_token"]
        await server.manager.bind_visitor_identity(
            session_id=room.session_id,
            identity_token=str(identity_token),
            qq="10002",
            display_name="测试玩家",
        )
        bound_response = await client.post(
            f"/api/room/{room.access_token}/claim",
            json={"visitor_token": visitor.token, "side": "human_black"},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )

    assert response.status == 403
    assert payload["status"] == "error"
    assert "绑定页面令牌" in payload["message"]
    assert bound_response.status == 200
    assert room.player_qq == "10002"


@pytest.mark.asyncio
async def test_xiangqi_move_endpoint_accepts_start_and_end_coordinates() -> None:
    server = make_server(0)
    server.manager.xiangqi_engine = EndingXiangqiEngine()  # type: ignore[assignment]
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="xiangqi",
        difficulty="normal",
    )
    visitor = await server.manager.join(room)
    await server.manager.claim_and_start(room, visitor.token, "human_red")

    app = server._build_app()
    async with TestClient(TestServer(app)) as client:
        response = await client.post(
            f"/api/room/{room.access_token}/move",
            json={
                "visitor_token": visitor.token,
                "from_row": 6,
                "from_column": 0,
                "to_row": 5,
                "to_column": 0,
            },
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        payload = await response.json()

    assert response.status == 200
    assert payload["data"]["room"]["game"]["last_move"] == [6, 0, 5, 0]
    assert payload["data"]["room"]["status"] == "finished"


@pytest.mark.asyncio
async def test_tictactoe_move_endpoint_accepts_cell_coordinates() -> None:
    server = make_server(0)
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="tictactoe",
        difficulty="easy",
    )
    visitor = await server.manager.join(room)
    await server.manager.claim_and_start(room, visitor.token, "human_x")

    app = server._build_app()
    async with TestClient(TestServer(app)) as client:
        response = await client.post(
            f"/api/room/{room.access_token}/move",
            json={"visitor_token": visitor.token, "row": 1, "column": 1},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        payload = await response.json()

    assert response.status == 200
    game = payload["data"]["room"]["game"]
    assert game["board"][1][1] == 1


@pytest.mark.asyncio
async def test_othello_move_endpoint_returns_flips_and_next_legal_moves() -> None:
    server = make_server(0)
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="othello",
        difficulty="easy",
    )
    visitor = await server.manager.join(room)
    await server.manager.claim_and_start(room, visitor.token, "human_black")

    async with TestClient(TestServer(server._build_app())) as client:
        response = await client.post(
            f"/api/room/{room.access_token}/move",
            json={"visitor_token": visitor.token, "row": 2, "column": 3},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        payload = await response.json()

    assert response.status == 200
    game = payload["data"]["room"]["game"]
    assert game["board"][2][3] == 1
    assert game["last_move"] in ([2, 2], [2, 4], [4, 2])
    # Human (2,3) flipped (3,3) to black; only a bot reply at (2,2) flips (3,3) back to white.
    assert game["board"][3][3] == (2 if game["last_move"] == [2, 2] else 1)
    assert game["black_count"] == 3
    assert game["white_count"] == 3
    assert game["last_flipped_count"] == 1
    assert game["turn"] == 1
    assert game["legal_moves"]
    assert game["move_count"] == 2


@pytest.mark.asyncio
async def test_pig_dice_endpoint_never_accepts_a_client_supplied_roll(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "astrbot_plugin_game_companion.pig_dice.secrets.randbelow", lambda _n: 4
    )
    server = make_server(0)
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="pig_dice",
        difficulty="normal",
    )
    visitor = await server.manager.join(room)
    room.player_token = visitor.token
    room.status = "active"
    room.game = PigDiceGame(turn="human")

    app = server._build_app()
    async with TestClient(TestServer(app)) as client:
        response = await client.post(
            f"/api/room/{room.access_token}/dice/action",
            json={"visitor_token": visitor.token, "action": "roll", "value": 6},
            headers={"Origin": str(client.make_url("/")).rstrip("/")},
        )
        payload = await response.json()

    assert response.status == 200
    game = payload["data"]["room"]["game"]
    assert game["last_roll"] == 5
    assert game["turn_total"] == 5


@pytest.mark.asyncio
async def test_gomoku_switch_side_and_rematch_side_http_endpoints(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fast_sleep(_delay: float) -> None:
        return None

    monkeypatch.setattr(
        "astrbot_plugin_game_companion.room_manager.asyncio.sleep", fast_sleep
    )
    server = make_server(0)
    room = await server.manager.create_room(
        source="private",
        session_id="aiocqhttp:private:10001",
        platform="aiocqhttp",
        group_id="",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="easy",
    )
    visitor = await server.manager.join(room)
    await server.manager.bind_visitor_identity(
        session_id=room.session_id,
        identity_token=visitor.binding_token,
        qq="10001",
        display_name="创建者",
    )
    await server.manager.claim_and_start(room, visitor.token, "human_black")
    assert room.game is not None
    assert room.game.human_color == 1
    assert room.game.history == []

    async with TestClient(TestServer(server._build_app())) as client:
        origin = str(client.make_url("/")).rstrip("/")
        # 1. Opening switch-side to Bot-first before move 1
        resp = await client.post(
            f"/api/room/{room.access_token}/switch-side",
            json={"visitor_token": visitor.token, "side": "bot_black"},
            headers={"Origin": origin},
        )
        data = await resp.json()
        assert resp.status == 200
        assert data["data"]["bot_first"] is True
        game = data["data"]["room"]["game"]
        assert game["human_color"] == 2
        assert game["bot_color"] == 1
        assert game["move_count"] == 1
        assert game["last_move"] == [7, 7]
        assert game["turn"] == 2

        # 2. Switch-side after a stone is placed is rejected with 400
        resp_mid = await client.post(
            f"/api/room/{room.access_token}/switch-side",
            json={"visitor_token": visitor.token, "side": "human_black"},
            headers={"Origin": origin},
        )
        assert resp_mid.status == 400

        # 3. Rematch endpoint preserves selected side for restart_finished_game
        room.status = "finished"
        resp_rematch = await client.post(
            f"/api/room/{room.access_token}/rematch",
            json={"visitor_token": visitor.token, "side": "human_black"},
            headers={"Origin": origin},
        )
        assert resp_rematch.status == 200
        assert room.pending_rematch_side == "human_black"
        await server.manager.restart_finished_game(room, difficulty="easy")
        assert room.game is not None
        assert room.game.human_color == 1
        assert room.game.history == []
