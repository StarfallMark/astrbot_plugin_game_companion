"""Extensible framework for chat-native interactive games (no WebUI room, no recap store).

Chat-native games happen directly inside normal QQ / WeChat / AstrBot conversations
so they enrich everyday chat naturally without jumping to an isolated WebUI room or
polluting board/card match recaps. Future lightweight conversational games only need
to subclass :class:`BaseChatGame` and register with :class:`ChatGameRegistry`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import threading
import time
from typing import Any, Literal, Mapping, Sequence

ChatScope = Literal["group", "private"]

_MAX_RECENT_CONVERSATIONS = 48
_MAX_PRIVATE_TARGETS = 30
_PRIVATE_TARGET_SPLIT_RE = re.compile(r"[,，;；\r\n]+")


def _clean_text(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def normalize_private_targets(raw: Any) -> list[str]:
    """Normalize optional private-chat target identifiers.

    Empty list means global (effective in all allowed group & private chats);
    non-empty list restricts visibility strictly to matching private chats.
    """
    if raw is None:
        return []
    if isinstance(raw, str):
        items: list[Any] = _PRIVATE_TARGET_SPLIT_RE.split(raw)
    elif isinstance(raw, (list, tuple, set)):
        items = list(raw)
    else:
        return []
    out: list[str] = []
    seen: set[str] = set()
    for entry in items:
        text = str(entry or "").replace("\x00", "").strip()[:180]
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= _MAX_PRIVATE_TARGETS:
            break
    return out


def is_target_visible(
    private_targets: Sequence[str] | None,
    conv: "ChatConversation | None",
) -> bool:
    """Return True iff an item scoped by ``private_targets`` is visible in ``conv``.

    - Empty ``private_targets`` -> always visible (global).
    - Non-empty ``private_targets`` -> visible ONLY when ``conv`` is a private chat
      matching one of the targets; NEVER leaks into group chats or unknown contexts.
    """
    if private_targets is None:
        return True
    if isinstance(private_targets, str):
        targets = normalize_private_targets(private_targets)
    elif isinstance(private_targets, Sequence):
        targets = normalize_private_targets(list(private_targets))
    else:
        targets = normalize_private_targets(private_targets)
    if not targets:
        return True
    if conv is None or conv.scope != "private":
        return False

    candidates: set[str] = set()
    raw_values = [conv.canonical_key, conv.session_id, conv.sender_id]
    if ":" in conv.session_id:
        raw_values.append(conv.session_id.rsplit(":", 1)[-1])
    for val in raw_values:
        clean = str(val or "").strip()
        if not clean:
            continue
        candidates.add(clean)
        if clean.startswith("session:"):
            stripped = clean[len("session:"):].strip()
            if stripped:
                candidates.add(stripped)

    for target in targets:
        if target in candidates:
            return True
        if target.startswith("session:"):
            stripped_target = target[len("session:"):].strip()
            if stripped_target and stripped_target in candidates:
                return True
    return False


def read_json_file(path: Path) -> dict[str, Any]:
    """Read a JSON object safely, returning an empty dict if missing or malformed."""
    try:
        if not path.exists():
            return {}
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    """Persist a JSON object atomically via a temp sibling and ``os.replace``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)


@dataclass(frozen=True)
class ChatConversation:
    """Normalized conversation identity compatible with ``unique_session`` isolation."""

    session_id: str
    platform: str = ""
    group_id: str = ""
    scope: ChatScope = "private"
    sender_id: str = ""
    sender_name: str = ""

    @property
    def canonical_key(self) -> str:
        """Stable key shared by all members of one group, isolated per private user."""
        norm_group = self.group_id.strip()
        norm_platform = self.platform.strip()
        if self.scope == "group" and norm_group and norm_platform:
            return f"group:{norm_platform}:{norm_group}"
        return f"session:{self.session_id.strip()}"

    @property
    def display_label(self) -> str:
        if self.scope == "group":
            plat = self.platform.strip() or "群聊"
            gid = self.group_id.strip() or self.session_id.strip()
            return f"群聊 · {plat} / {gid}"
        name = self.sender_name.strip()
        sid = self.sender_id.strip() or self.session_id.strip()
        return f"私聊 · {name} ({sid})" if name else f"私聊 · {sid}"

    def to_meta(self) -> dict[str, Any]:
        return {
            "conversation_key": self.canonical_key,
            "session_id": self.session_id,
            "platform": self.platform,
            "group_id": self.group_id,
            "scope": self.scope,
            "sender_id": self.sender_id,
            "sender_name": self.sender_name,
            "label": self.display_label,
        }

    @classmethod
    def from_event(cls, event: Any) -> "ChatConversation":
        """Build a normalized conversation from an AstrBot ``AstrMessageEvent``."""
        session_id = str(getattr(event, "unified_msg_origin", "") or "").strip()
        platform = ""
        group_id = ""
        sender_id = ""
        sender_name = ""
        for attr, target in (
            ("get_platform_id", "platform"),
            ("get_group_id", "group_id"),
            ("get_sender_id", "sender_id"),
            ("get_sender_name", "sender_name"),
        ):
            getter = getattr(event, attr, None)
            val = ""
            if callable(getter):
                try:
                    val = str(getter() or "").strip()
                except Exception:
                    val = ""
            if target == "platform":
                platform = val[:64]
            elif target == "group_id":
                group_id = val[:64]
            elif target == "sender_id":
                sender_id = val[:64]
            elif target == "sender_name":
                sender_name = _clean_text(val, 40)
        if not platform and ":" in session_id:
            platform = session_id.split(":", 1)[0].strip()[:64]
        low = session_id.lower()
        scope: ChatScope = (
            "group"
            if group_id or ":group:" in low or ":groupmessage:" in low or ":guild:" in low
            else "private"
        )
        return cls(
            session_id=session_id,
            platform=platform,
            group_id=group_id if scope == "group" else "",
            scope=scope,
            sender_id=sender_id,
            sender_name=sender_name,
        )

    @classmethod
    def from_admin_target(
        cls,
        *,
        session_id: str = "",
        platform: str = "",
        group_id: str = "",
        scope: str = "",
        sender_name: str = "",
    ) -> "ChatConversation":
        """Construct a target conversation from an Admin UI request."""
        sid = str(session_id or "").strip()[:180]
        plat = str(platform or "").strip()[:64]
        gid = str(group_id or "").strip()[:64]
        if not plat and ":" in sid:
            plat = sid.split(":", 1)[0].strip()[:64]
        norm_scope = str(scope or "").strip().lower()
        if norm_scope not in {"group", "private"}:
            low = sid.lower()
            norm_scope = (
                "group"
                if gid or ":group:" in low or ":groupmessage:" in low or ":guild:" in low
                else "private"
            )
        if norm_scope == "group" and not gid and not sid:
            raise ValueError("群聊目标至少需要填写群号（group_id）或会话 ID")
        if norm_scope == "private" and not sid:
            raise ValueError("私聊目标需要填写会话 ID（unified_msg_origin）")
        if norm_scope == "group" and gid and not plat:
            raise ValueError("按群号定向封箱时请同时提供平台 ID（platform）或完整会话 ID")
        return cls(
            session_id=sid or f"{plat}:GroupMessage:{gid}",
            platform=plat,
            group_id=gid if norm_scope == "group" else "",
            scope="group" if norm_scope == "group" else "private",
            sender_name=_clean_text(sender_name, 40),
        )


@dataclass(frozen=True)
class ChatGameDescriptor:
    """Metadata describing one registered chat-native interactive game."""

    game_id: str
    name: str
    tagline: str
    description: str
    category: str = "daily_surprise"
    icon: str = "gift"
    tool_name: str = ""
    commands: tuple[str, ...] = field(default_factory=tuple)
    supports_group: bool = True
    supports_private: bool = True
    supports_two_way: bool = False
    default_enabled: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "game_id": self.game_id,
            "name": self.name,
            "tagline": self.tagline,
            "description": self.description,
            "category": self.category,
            "icon": self.icon,
            "tool_name": self.tool_name,
            "commands": list(self.commands),
            "supports_group": self.supports_group,
            "supports_private": self.supports_private,
            "supports_two_way": self.supports_two_way,
            "default_enabled": self.default_enabled,
        }


class BaseChatGame:
    """Base contract for chat-native games that run directly in QQ / WeChat chat."""

    descriptor: ChatGameDescriptor

    def __init__(self) -> None:
        self.enabled: bool = bool(self.descriptor.default_enabled)
        self.allow_group: bool = bool(self.descriptor.supports_group)
        self.allow_private: bool = bool(self.descriptor.supports_private)

    def configure(self, settings: Mapping[str, Any]) -> None:
        if "enabled" in settings:
            self.enabled = bool(settings["enabled"])
        if "allow_group" in settings:
            self.allow_group = bool(settings["allow_group"])
        if "allow_private" in settings:
            self.allow_private = bool(settings["allow_private"])

    def check_allowed(self, conv: ChatConversation) -> tuple[bool, str]:
        if not self.enabled:
            return False, f"「{self.descriptor.name}」已在配置中关闭。"
        if conv.scope == "group" and not self.allow_group:
            return False, f"「{self.descriptor.name}」当前未在群聊中开放。"
        if conv.scope == "private" and not self.allow_private:
            return False, f"「{self.descriptor.name}」当前未在私聊中开放。"
        return True, ""

    def summary_stats(self) -> dict[str, Any]:
        return {}

    def admin_snapshot(self) -> dict[str, Any]:
        return {
            **self.descriptor.to_dict(),
            "enabled": self.enabled,
            "allow_group": self.allow_group,
            "allow_private": self.allow_private,
            "stats": self.summary_stats(),
        }

    def admin_detail(self) -> dict[str, Any]:
        return self.admin_snapshot()

    def handle_tool_action(
        self,
        conv: ChatConversation,
        action: str,
        params: Mapping[str, Any],
    ) -> dict[str, Any]:
        raise ValueError(f"「{self.descriptor.name}」不支持对话工具操作：{action}")

    def inspect_message(
        self,
        conv: ChatConversation,
        speaker: str,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        return []

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        raise ValueError(f"不支持的对话互动操作：{action}")


class ChatGameRegistry:
    """Registry for all chat-native interactive games and recent chat targets."""

    def __init__(self, meta_path: Path | None = None) -> None:
        self._lock = threading.RLock()
        self._games: dict[str, BaseChatGame] = {}
        self._meta_path = meta_path
        self._recent_conversations: dict[str, dict[str, Any]] = {}
        self._load_meta()

    def register(self, game: BaseChatGame) -> None:
        with self._lock:
            self._games[game.descriptor.game_id] = game

    def get(self, game_id: str) -> BaseChatGame | None:
        with self._lock:
            return self._games.get(str(game_id or "").strip())

    def all(self) -> list[BaseChatGame]:
        with self._lock:
            return list(self._games.values())

    def enabled_count(self) -> tuple[int, int]:
        with self._lock:
            total = len(self._games)
            enabled = sum(1 for item in self._games.values() if item.enabled)
            return enabled, total

    def catalog_snapshot(self) -> list[dict[str, Any]]:
        with self._lock:
            return [game.admin_snapshot() for game in self._games.values()]

    def remember_conversation(
        self, conv: ChatConversation, *, now: float | None = None
    ) -> None:
        if not conv.session_id and not (conv.platform and conv.group_id):
            return
        ts = float(time.time() if now is None else now)
        with self._lock:
            key = conv.canonical_key
            prev = self._recent_conversations.get(key)
            effective = conv
            if isinstance(prev, Mapping):
                merged_session = (
                    conv.session_id.strip() or str(prev.get("session_id") or "").strip()
                )
                merged_platform = (
                    conv.platform.strip() or str(prev.get("platform") or "").strip()
                )
                merged_group = (
                    (conv.group_id.strip() or str(prev.get("group_id") or "").strip())
                    if conv.scope == "group"
                    else ""
                )
                merged_sender_id = (
                    conv.sender_id.strip() or str(prev.get("sender_id") or "").strip()
                )
                merged_sender_name = (
                    conv.sender_name.strip() or str(prev.get("sender_name") or "").strip()
                )
                effective = ChatConversation(
                    session_id=merged_session,
                    platform=merged_platform,
                    group_id=merged_group,
                    scope=conv.scope,
                    sender_id=merged_sender_id,
                    sender_name=merged_sender_name,
                )
            meta = effective.to_meta()
            meta["last_seen_at"] = round(ts, 3)
            self._recent_conversations[effective.canonical_key] = meta
            if len(self._recent_conversations) > _MAX_RECENT_CONVERSATIONS:
                ordered = sorted(
                    self._recent_conversations.items(),
                    key=lambda kv: float(kv[1].get("last_seen_at", 0.0)),
                    reverse=True,
                )[:_MAX_RECENT_CONVERSATIONS]
                self._recent_conversations = dict(ordered)
            self._save_meta_locked()

    def recent_conversations(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._lock:
            items = sorted(
                self._recent_conversations.values(),
                key=lambda item: float(item.get("last_seen_at", 0.0)),
                reverse=True,
            )
            return [dict(item) for item in items[: max(1, min(limit, _MAX_RECENT_CONVERSATIONS))]]

    def recent_private_conversations(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._lock:
            items = sorted(
                (
                    item
                    for item in self._recent_conversations.values()
                    if item.get("scope") == "private"
                ),
                key=lambda item: float(item.get("last_seen_at", 0.0)),
                reverse=True,
            )
            return [dict(item) for item in items[: max(1, min(limit, _MAX_RECENT_CONVERSATIONS))]]

    def _load_meta(self) -> None:
        if self._meta_path is None:
            return
        raw = read_json_file(self._meta_path)
        items = raw.get("recent_conversations")
        if isinstance(items, list):
            for entry in items[:_MAX_RECENT_CONVERSATIONS]:
                if not isinstance(entry, dict):
                    continue
                key = str(entry.get("conversation_key") or "").strip()
                if key:
                    self._recent_conversations[key] = dict(entry)

    def _save_meta_locked(self) -> None:
        if self._meta_path is None:
            return
        try:
            write_json_atomic(
                self._meta_path,
                {
                    "schema": 1,
                    "recent_conversations": list(self._recent_conversations.values()),
                },
            )
        except OSError:
            pass
