"""Group rooms must work when AstrBot/adapters isolate sessions per group member.

With ``unique_session`` enabled, every member of one group gets a different
``unified_msg_origin`` (e.g. ``aiocqhttp:GroupMessage:10002_20001``), so rooms
and group recaps must also match by platform + group ID, not only the exact
session string of the room creator.
"""

from __future__ import annotations

import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from astrbot_plugin_game_companion.main import GameCompanionPlugin
from astrbot_plugin_game_companion.match_recap import (
    MatchRecapStore,
    build_match_recap,
)
from astrbot_plugin_game_companion.models import GameRoom
from astrbot_plugin_game_companion.room_manager import RoomManager

CREATOR_SESSION = "qq:GroupMessage:10001_20001"
MEMBER_SESSION = "qq:GroupMessage:10002_20001"


async def make_group_room(manager: RoomManager) -> GameRoom:
    return await manager.create_room(
        source="group",
        session_id=CREATOR_SESSION,
        platform="qq",
        group_id="20001",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )


def fake_event(
    *,
    session_id: str,
    sender_qq: str,
    group_id: str = "20001",
    platform_id: str = "qq",
) -> SimpleNamespace:
    return SimpleNamespace(
        unified_msg_origin=session_id,
        get_sender_id=lambda: sender_qq,
        get_sender_name=lambda: f"成员{sender_qq}",
        get_group_id=lambda: group_id,
        get_platform_id=lambda: platform_id,
        message_str="",
    )


async def identity_token(manager: RoomManager, room: GameRoom) -> str:
    visitor = await manager.join(room)
    return str(room.public_snapshot(visitor.token)["identity_token"])


@pytest.mark.asyncio
async def test_isolated_group_member_can_bind_browser_identity() -> None:
    manager = RoomManager()
    room = await make_group_room(manager)
    token = await identity_token(manager, room)

    # Exact-session matching alone cannot see the creator's room.
    with pytest.raises(ValueError, match="无效"):
        await manager.bind_visitor_identity(
            session_id=MEMBER_SESSION, identity_token=token, qq="10002"
        )

    bound_room, visitor = await manager.bind_visitor_identity(
        session_id=MEMBER_SESSION,
        identity_token=token,
        qq="10002",
        display_name="若闲",
        platform="qq",
        group_id="20001",
    )
    assert bound_room is room
    assert visitor.qq == "10002"
    assert visitor.identity_confirmed


@pytest.mark.asyncio
async def test_group_matching_stays_scoped_to_same_group_and_platform() -> None:
    manager = RoomManager()
    room = await make_group_room(manager)
    token = await identity_token(manager, room)

    for platform, group_id in (("qq", "20002"), ("other_qq", "20001"), ("qq", "")):
        with pytest.raises(ValueError, match="无效"):
            await manager.bind_visitor_identity(
                session_id="qq:GroupMessage:10002_20002",
                identity_token=token,
                qq="10002",
                platform=platform,
                group_id=group_id,
            )
    assert manager.for_conversation(
        "qq:FriendMessage:10002", platform="qq", group_id=""
    ) == []
    assert manager.for_conversation(
        MEMBER_SESSION, platform="qq", group_id="20001"
    ) == [room]

    blank_manager = RoomManager()
    blank_platform_room = await blank_manager.create_room(
        source="group",
        session_id="blank-a",
        platform="",
        group_id="20099",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
    )
    assert blank_manager.for_conversation("blank-b", platform="", group_id="20099") == []
    assert blank_manager.for_conversation("blank-a", platform="", group_id="20099") == [
        blank_platform_room
    ]


@pytest.mark.asyncio
async def test_plugin_commands_resolve_group_room_for_isolated_member() -> None:
    manager = RoomManager()
    room = await make_group_room(manager)
    token = await identity_token(manager, room)
    plugin = GameCompanionPlugin.__new__(GameCompanionPlugin)
    plugin.manager = manager
    plugin.game_admin_ids = set()

    member = fake_event(session_id=MEMBER_SESSION, sender_qq="10002")
    assert plugin._event_rooms(member) == [room]
    assert plugin._resolve_event_room(member, room.room_id) is room

    reply = await plugin._bind_game_player_text(member, token)
    assert "已将你绑定" in reply
    assert any(v.qq == "10002" for v in room.visitors.values())

    stranger = fake_event(
        session_id="qq:GroupMessage:10003_20009",
        sender_qq="10003",
        group_id="20009",
    )
    assert plugin._event_rooms(stranger) == []
    with pytest.raises(PermissionError):
        plugin._resolve_event_room(stranger, room.room_id)


def test_group_recaps_visible_to_isolated_group_members(tmp_path: Path) -> None:
    now = time.time()
    store = MatchRecapStore(tmp_path / "match_recaps.json")
    room = GameRoom(
        room_id="g1",
        access_token="tok-g1",
        source="group",
        session_id=CREATOR_SESSION,
        platform="qq",
        group_id="20001",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
        bot_name="星铃",
    )
    store.record(
        build_match_recap(
            room,
            {"result": "human_win"},
            game_label="五子棋",
            outcome_text="创建者获胜",
            now=now - 10,
        ),
        now=now,
    )

    def visible(session_id: str, group_id: str) -> list:
        return store.list_recent(
            session_id=session_id,
            scope="group",
            sender_qq="10002",
            group_id=group_id,
            now=now,
        )

    assert len(visible(MEMBER_SESSION, "20001")) == 1
    assert store.search(
        query="五子棋",
        session_id=MEMBER_SESSION,
        scope="group",
        group_id="20001",
        now=now,
    )
    assert visible(MEMBER_SESSION, "") == []
    assert visible("qq:GroupMessage:10002_20002", "20002") == []
    assert visible("other_qq:GroupMessage:10002_20001", "20001") == []
    assert visible(":GroupMessage:10002_20001", "20001") == []
    assert visible("no_colon_session", "20001") == []

    no_prefix_room = GameRoom(
        room_id="g2",
        access_token="tok-g2",
        source="group",
        session_id="plain_a",
        platform="",
        group_id="20088",
        creator_qq="10001",
        creator_name="创建者",
        admin_room=False,
        game_type="gomoku",
        difficulty="normal",
        bot_name="星铃",
    )
    store.record(
        build_match_recap(
            no_prefix_room,
            {"result": "human_win"},
            game_label="五子棋",
            outcome_text="创建者获胜",
            now=now - 5,
        ),
        now=now,
    )
    assert visible("plain_b", "20088") == []
    assert len(visible("plain_a", "20088")) == 1
