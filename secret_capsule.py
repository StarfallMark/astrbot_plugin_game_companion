"""Two-way chat-native Secret Surprise Capsule game (keyword & time-locked unlocks).

Lives directly in everyday QQ / WeChat chat without WebUI rooms or match recaps:
- Bot or User can seal a hidden surprise message with 1-8 trigger keywords, a future
  unlock timestamp / delay in minutes, or both (hybrid mode).
- Sealed content and keywords stay hidden from the opposite side until unlocked.
- ``inspect_message`` passively checks incoming user/bot chat messages and unlocks
  any time-matured or keyword-matched capsules automatically.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from pathlib import Path
import re
import secrets
import threading
import time
from typing import Any, Literal, Mapping

from .chat_games import (
    BaseChatGame,
    ChatConversation,
    ChatGameDescriptor,
    read_json_file,
    write_json_atomic,
)

AuthorRole = Literal["user", "bot"]
TriggerOnKind = Literal["any", "user", "bot"]
ViewerKind = Literal["bot", "user", "admin"]

_DEFAULT_STORAGE_FILENAME = "secret_capsules.json"
_KEYWORD_SPLIT_RE = re.compile(r"[,，;；|｜\r\n]+")

_DEFAULT_MAX_SEALED_PER_CONV = 20
_MAX_UNLOCKED_HISTORY_PER_CONV = 20
_MAX_TRACKED_CONVERSATIONS = 200
_MAX_KEYWORDS_PER_CAPSULE = 8
_MAX_KEYWORD_LENGTH = 24
_MAX_DELAY_MINUTES = 365 * 24 * 60


def _resolve_storage_path(path: Path | str, default_filename: str) -> Path:
    p = Path(path)
    if (p.exists() and p.is_dir()) or not p.suffix:
        return p / default_filename
    return p


def _clean(value: Any, limit: int = 160) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split()).strip()[:limit]


def _normalize_keywords(raw: Any) -> list[str]:
    if raw is None or raw == "":
        return []
    if isinstance(raw, str):
        parts = _KEYWORD_SPLIT_RE.split(raw)
    elif isinstance(raw, (list, tuple, set)):
        parts = [str(item or "") for item in raw]
    else:
        raise ValueError("暗号关键词（trigger_keywords）必须是字符串或字符串列表。")

    out: list[str] = []
    seen_lower: set[str] = set()
    for part in parts:
        kw = " ".join(part.replace("\x00", " ").split()).strip()
        if not kw:
            continue
        if len(kw) > _MAX_KEYWORD_LENGTH:
            raise ValueError(f"单个暗号关键词长度不能超过 {_MAX_KEYWORD_LENGTH} 个字符。")
        key = kw.lower()
        if key not in seen_lower:
            seen_lower.add(key)
            out.append(kw)
            if len(out) > _MAX_KEYWORDS_PER_CAPSULE:
                raise ValueError(f"单个胶囊最多设置 {_MAX_KEYWORDS_PER_CAPSULE} 个暗号关键词。")
    return out


def _parse_unlock_at(raw: Any) -> float:
    if raw is None or raw == "":
        return 0.0
    if isinstance(raw, (int, float)):
        return float(raw)
    text = str(raw).strip()
    if not text:
        return 0.0
    try:
        return float(text)
    except ValueError:
        pass
    iso_text = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        dt = datetime.fromisoformat(iso_text)
        return dt.timestamp()
    except ValueError as exc:
        raise ValueError(f"无法解析定时解锁时间「{raw}」，请提供 Unix 时间戳或 ISO 时间格式。") from exc


def _conv_from_admin_payload(payload: Mapping[str, Any]) -> ChatConversation:
    session_id = str(payload.get("session_id") or "").strip()
    platform = str(payload.get("platform") or "").strip()
    group_id = str(payload.get("group_id") or "").strip()
    scope = str(payload.get("scope") or "").strip()
    sender_name = str(payload.get("sender_name") or "").strip()
    conv_key = str(payload.get("conversation_key") or "").strip()
    if not session_id and not group_id and conv_key:
        if conv_key.startswith("session:"):
            session_id = conv_key[len("session:") :].strip()
            scope = scope or "private"
        elif conv_key.startswith("group:"):
            rest = conv_key[len("group:") :]
            if ":" in rest:
                plat, gid = rest.split(":", 1)
                platform = platform or plat.strip()
                group_id = gid.strip()
                scope = "group"
    return ChatConversation.from_admin_target(
        session_id=session_id,
        platform=platform,
        group_id=group_id,
        scope=scope,
        sender_name=sender_name,
    )


class SecretCapsuleGame(BaseChatGame):
    """Two-way keyword-triggered and time-locked surprise capsule engine."""

    descriptor = ChatGameDescriptor(
        game_id="secret_capsule",
        name="暗号惊喜胶囊",
        tagline="埋下一枚暗号或定时惊喜胶囊，触发瞬间自动拆封弹出",
        description=(
            "纯聊天双向惊喜胶囊：Bot 或用户都可以提前封存一段隐藏留言或彩蛋，"
            "设置暗号关键词或定时解锁时间；未解锁前严防剧透，"
            "一旦聊天中说到暗号或时间到期，立即自动触发拆封。"
        ),
        category="time_surprise",
        icon="mail-plus",
        tool_name="game_companion_chat_game",
        commands=("/game 胶囊", "/game 暗号胶囊"),
        supports_group=True,
        supports_private=True,
        supports_two_way=True,
        default_enabled=True,
    )

    def __init__(
        self,
        storage_path: Path | str,
        *,
        max_sealed_per_conversation: int = _DEFAULT_MAX_SEALED_PER_CONV,
    ) -> None:
        super().__init__()
        self._lock = threading.RLock()
        self.storage_path = _resolve_storage_path(storage_path, _DEFAULT_STORAGE_FILENAME)
        self.max_sealed_per_conversation = max(1, min(int(max_sealed_per_conversation), 50))

        self._sealed: dict[str, list[dict[str, Any]]] = {}
        self._unlocked: dict[str, list[dict[str, Any]]] = {}
        self._stats: dict[str, int] = {
            "total_sealed": 0,
            "total_unlocked": 0,
            "bot_sealed": 0,
            "user_sealed": 0,
        }
        self._load()

    def configure(self, settings: Mapping[str, Any]) -> None:
        with self._lock:
            super().configure(settings)
            if "max_sealed_per_conversation" in settings:
                try:
                    self.max_sealed_per_conversation = max(
                        1, min(int(settings["max_sealed_per_conversation"]), 50)
                    )
                except (TypeError, ValueError):
                    pass

    # ------------------------------------------------------------------
    # Sealing, inspection & unlocking mechanics
    # ------------------------------------------------------------------

    def seal_capsule(
        self,
        conv: ChatConversation,
        content: str,
        *,
        author_role: AuthorRole = "user",
        author_name: str = "",
        title: str = "",
        trigger_keywords: Any = None,
        delay_minutes: float | int = 0,
        unlock_at: float | int | str | None = None,
        one_shot: bool = True,
        trigger_on: str = "",
        now: float | None = None,
    ) -> dict[str, Any]:
        """Seal a hidden surprise capsule and return a spoiler-free receipt."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)

        cleaned_content = _clean(content, 500)
        if not cleaned_content:
            raise ValueError("胶囊内容（content）不能为空。")

        norm_role: AuthorRole = "bot" if str(author_role or "").strip().lower() == "bot" else "user"
        norm_title = _clean(title, 48) or (
            "Bot 悄悄埋下的惊喜胶囊" if norm_role == "bot" else "悄悄封存的惊喜胶囊"
        )
        norm_author = _clean(
            author_name or (conv.sender_name if norm_role == "user" else "Bot"), 40
        ) or ("Bot" if norm_role == "bot" else "对方")

        keywords = _normalize_keywords(trigger_keywords)
        ts = float(time.time() if now is None else now)

        target_unlock_at = 0.0
        if unlock_at is not None and unlock_at != "":
            parsed = _parse_unlock_at(unlock_at)
            if parsed <= ts:
                raise ValueError("定时解锁时间（unlock_at）必须晚于当前时间。")
            target_unlock_at = parsed
        elif delay_minutes:
            try:
                delay_val = float(delay_minutes)
            except (TypeError, ValueError) as exc:
                raise ValueError("定时延迟分钟数（delay_minutes）必须是有效数字。") from exc
            if delay_val < 0:
                raise ValueError("定时延迟分钟数（delay_minutes）不能为负数。")
            if delay_val > _MAX_DELAY_MINUTES:
                raise ValueError(f"定时延迟最长不超过 {_MAX_DELAY_MINUTES} 分钟（一年）。")
            if delay_val > 0:
                target_unlock_at = ts + delay_val * 60.0

        if not keywords and target_unlock_at <= ts:
            raise ValueError("封存胶囊至少需要设置 1 个暗号关键词，或设置大于 0 的定时解锁时间。")

        raw_trig = str(trigger_on or "").strip().lower()
        if raw_trig in {"any", "user", "bot"}:
            norm_trigger_on: TriggerOnKind = raw_trig  # type: ignore[assignment]
        elif not raw_trig:
            norm_trigger_on = "user" if norm_role == "bot" else "bot"
        else:
            raise ValueError("触发对象（trigger_on）仅支持 any、user 或 bot。")

        if keywords and target_unlock_at > 0:
            mode = "hybrid"
        elif keywords:
            mode = "keyword"
        else:
            mode = "timer"

        conv_key = conv.canonical_key
        with self._lock:
            bucket = self._sealed.setdefault(conv_key, [])
            if len(bucket) >= self.max_sealed_per_conversation:
                raise ValueError(
                    f"当前会话待解锁的惊喜胶囊已达上限（{self.max_sealed_per_conversation} 枚），"
                    "请先等待解锁或删除旧胶囊。"
                )

            capsule: dict[str, Any] = {
                "capsule_id": f"cap-{secrets.token_hex(4)}",
                "conversation_key": conv_key,
                "conversation_label": conv.display_label,
                "title": norm_title,
                "content": cleaned_content,
                "author_role": norm_role,
                "author_name": norm_author,
                "trigger_keywords": keywords,
                "trigger_on": norm_trigger_on,
                "unlock_at": round(target_unlock_at, 3) if target_unlock_at > 0 else 0.0,
                "mode": mode,
                "one_shot": bool(one_shot),
                "status": "sealed",
                "created_at": round(ts, 3),
                "unlocked_at": 0.0,
                "trigger_count": 0,
                "last_trigger_reason": "",
            }
            bucket.append(capsule)
            self._stats["total_sealed"] += 1
            if norm_role == "bot":
                self._stats["bot_sealed"] += 1
            else:
                self._stats["user_sealed"] += 1
            self._enforce_caps_locked()
            self._save_locked()

            return {
                "capsule_id": capsule["capsule_id"],
                "conversation_key": conv_key,
                "title": capsule["title"],
                "author_role": capsule["author_role"],
                "author_name": capsule["author_name"],
                "mode": capsule["mode"],
                "trigger_on": capsule["trigger_on"],
                "unlock_at": capsule["unlock_at"],
                "keyword_count": len(keywords),
                "one_shot": capsule["one_shot"],
                "status": "sealed",
                "created_at": capsule["created_at"],
                "narration_hint": (
                    "惊喜胶囊已安全封存！请不要在聊天里提前泄露胶囊内容或具体暗号，"
                    "可以神秘地告诉对方『我已经悄悄埋好一枚小胶囊，等暗号或时间一到就会自动拆封哦』。"
                ),
            }

    def _unlock_capsule_locked(
        self,
        conv_key: str,
        capsule: dict[str, Any],
        *,
        trigger_reason: str,
        triggered_by_time: bool,
        ts: float,
    ) -> tuple[dict[str, Any], bool]:
        """Build unlock event dict and return ``(event, should_remove_from_sealed)``."""
        capsule["trigger_count"] = int(capsule.get("trigger_count", 0)) + 1
        capsule["last_trigger_reason"] = trigger_reason
        self._stats["total_unlocked"] += 1

        one_shot = bool(capsule.get("one_shot", True))
        # Timer-only capsules always consume on time maturity to prevent infinite re-firing.
        should_remove = one_shot or (triggered_by_time and not capsule.get("trigger_keywords"))
        if triggered_by_time and not should_remove:
            capsule["unlock_at"] = 0.0
            capsule["mode"] = "keyword"

        unlocked_record = {
            "capsule_id": capsule["capsule_id"],
            "conversation_key": conv_key,
            "conversation_label": capsule.get("conversation_label", conv_key),
            "title": capsule["title"],
            "content": capsule["content"],
            "author_role": capsule["author_role"],
            "author_name": capsule["author_name"],
            "mode": capsule["mode"],
            "status": "unlocked" if should_remove else "sealed",
            "trigger_reason": trigger_reason,
            "created_at": capsule.get("created_at", 0.0),
            "unlocked_at": round(ts, 3),
        }
        hist = self._unlocked.setdefault(conv_key, [])
        hist.append(unlocked_record)
        if len(hist) > _MAX_UNLOCKED_HISTORY_PER_CONV:
            del hist[:-_MAX_UNLOCKED_HISTORY_PER_CONV]

        summary = (
            f"✨ 暗号惊喜胶囊「{capsule['title']}」已解锁（{trigger_reason}）：{capsule['content']}"
        )
        event = {
            "game_id": "secret_capsule",
            "event": "unlocked",
            "capsule_id": capsule["capsule_id"],
            "title": capsule["title"],
            "author_role": capsule["author_role"],
            "author_name": capsule["author_name"],
            "content": capsule["content"],
            "trigger_reason": trigger_reason,
            "unlocked_at": round(ts, 3),
            "summary": summary,
            "narration_hint": (
                f"刚刚意外触发了「{capsule['title']}」惊喜胶囊（{trigger_reason}）！"
                "请用自然惊喜的聊天口吻把胶囊里的隐藏内容呈现出来并接上互动。"
            ),
        }
        return event, should_remove

    def has_active_capsules(self, conv_or_key: ChatConversation | str) -> bool:
        """O(1) check whether a conversation currently has any sealed capsules."""
        key = (
            conv_or_key.canonical_key
            if isinstance(conv_or_key, ChatConversation)
            else str(conv_or_key or "").strip()
        )
        with self._lock:
            return bool(self._sealed.get(key))

    def inspect_message(
        self,
        conv: ChatConversation,
        speaker: str,
        text: str,
        *,
        now: float | None = None,
    ) -> list[dict[str, Any]]:
        """Check active sealed capsules for timer maturity or keyword match."""
        allowed, _ = self.check_allowed(conv)
        if not allowed:
            return []

        conv_key = conv.canonical_key
        with self._lock:
            bucket = self._sealed.get(conv_key)
            if not bucket:
                return []

            ts = float(time.time() if now is None else now)
            norm_speaker = "bot" if str(speaker or "").strip().lower() == "bot" else "user"
            raw_text = str(text or "").strip()
            is_command = raw_text.startswith(("/", "!", "／", "！"))
            lower_text = raw_text.lower()

            events: list[dict[str, Any]] = []
            remaining: list[dict[str, Any]] = []
            dirty = False

            for capsule in bucket:
                unlock_at = float(capsule.get("unlock_at", 0.0) or 0.0)
                triggered_reason = ""
                triggered_by_time = False

                if unlock_at > 0 and ts >= unlock_at:
                    triggered_reason = "定时到期自动解锁"
                    triggered_by_time = True
                elif raw_text and not is_command:
                    keywords = capsule.get("trigger_keywords") or ()
                    trig_on = str(capsule.get("trigger_on") or "any").strip().lower()
                    speaker_ok = trig_on == "any" or trig_on == norm_speaker
                    if keywords and speaker_ok:
                        for kw in keywords:
                            kw_str = str(kw).strip()
                            if kw_str and kw_str.lower() in lower_text:
                                triggered_reason = f"命中暗号「{kw_str}」"
                                break

                if triggered_reason:
                    event, should_remove = self._unlock_capsule_locked(
                        conv_key,
                        capsule,
                        trigger_reason=triggered_reason,
                        triggered_by_time=triggered_by_time,
                        ts=ts,
                    )
                    events.append(event)
                    dirty = True
                    if not should_remove:
                        remaining.append(capsule)
                else:
                    remaining.append(capsule)

            if dirty:
                if remaining:
                    self._sealed[conv_key] = remaining
                else:
                    self._sealed.pop(conv_key, None)
                self._enforce_caps_locked()
                self._save_locked()
            return events

    def open_due(
        self, conv: ChatConversation, now: float | None = None
    ) -> list[dict[str, Any]]:
        """Check and open all time-matured sealed capsules on demand."""
        allowed, err = self.check_allowed(conv)
        if not allowed:
            raise PermissionError(err)

        ts = float(time.time() if now is None else now)
        conv_key = conv.canonical_key
        with self._lock:
            bucket = self._sealed.get(conv_key)
            if not bucket:
                return []
            events: list[dict[str, Any]] = []
            remaining: list[dict[str, Any]] = []
            dirty = False
            for capsule in bucket:
                unlock_at = float(capsule.get("unlock_at", 0.0) or 0.0)
                if unlock_at > 0 and ts >= unlock_at:
                    event, should_remove = self._unlock_capsule_locked(
                        conv_key,
                        capsule,
                        trigger_reason="定时到期自动解锁",
                        triggered_by_time=True,
                        ts=ts,
                    )
                    events.append(event)
                    dirty = True
                    if not should_remove:
                        remaining.append(capsule)
                else:
                    remaining.append(capsule)
            if dirty:
                if remaining:
                    self._sealed[conv_key] = remaining
                else:
                    self._sealed.pop(conv_key, None)
                self._enforce_caps_locked()
                self._save_locked()
            return events

    def list_capsules(
        self,
        conv: ChatConversation,
        viewer: ViewerKind = "bot",
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """List sealed & unlocked capsules for a conversation with strict spoiler protection."""
        norm_viewer = str(viewer or "bot").strip().lower()
        if norm_viewer not in {"bot", "user", "admin"}:
            norm_viewer = "bot"
        conv_key = conv.canonical_key

        with self._lock:
            sealed_raw = self._sealed.get(conv_key, ())
            unlocked_raw = list(self._unlocked.get(conv_key, ()))
            unlocked_raw.reverse()

            sealed_view: list[dict[str, Any]] = []
            for cap in sealed_raw:
                if norm_viewer == "admin":
                    sealed_view.append(deepcopy(cap))
                else:
                    # Strictly metadata-only: NEVER leaks sealed content or trigger_keywords.
                    sealed_view.append(
                        {
                            "capsule_id": cap["capsule_id"],
                            "title": cap["title"],
                            "author_role": cap["author_role"],
                            "author_name": cap["author_name"],
                            "mode": cap["mode"],
                            "trigger_on": cap["trigger_on"],
                            "status": "sealed",
                            "unlock_at": cap["unlock_at"],
                            "keyword_count": len(cap.get("trigger_keywords") or ()),
                            "one_shot": bool(cap.get("one_shot", True)),
                            "created_at": cap["created_at"],
                        }
                    )

            return {
                "enabled": self.enabled,
                "conversation_key": conv_key,
                "viewer": norm_viewer,
                "sealed_count": len(sealed_view),
                "unlocked_count": len(unlocked_raw),
                "sealed": sealed_view,
                "unlocked": deepcopy(unlocked_raw),
            }

    def delete_capsule(
        self, conv_key_or_id: ChatConversation | str, capsule_id: str = ""
    ) -> dict[str, Any]:
        """Delete a sealed or unlocked capsule by conversation + id (or id alone)."""
        if isinstance(conv_key_or_id, ChatConversation):
            target_key = conv_key_or_id.canonical_key
            target_id = str(capsule_id or "").strip()
        else:
            first = str(conv_key_or_id or "").strip()
            second = str(capsule_id or "").strip()
            if not second:
                target_key = ""
                target_id = first
            else:
                target_key = first
                target_id = second

        if not target_id:
            raise ValueError("删除胶囊需要提供胶囊 ID（capsule_id）。")

        with self._lock:
            candidate_keys: list[str]
            if target_key:
                candidate_keys = [target_key]
                if not target_key.startswith(("session:", "group:")):
                    candidate_keys.append(f"session:{target_key}")
            else:
                candidate_keys = list(
                    dict.fromkeys(list(self._sealed.keys()) + list(self._unlocked.keys()))
                )

            for key in candidate_keys:
                bucket = self._sealed.get(key)
                if bucket:
                    for idx, cap in enumerate(bucket):
                        if cap.get("capsule_id") == target_id:
                            removed = bucket.pop(idx)
                            if not bucket:
                                self._sealed.pop(key, None)
                            self._save_locked()
                            return {
                                "deleted": True,
                                "capsule_id": target_id,
                                "conversation_key": key,
                                "title": removed.get("title", ""),
                                "was_status": "sealed",
                            }
                hist = self._unlocked.get(key)
                if hist:
                    for idx, cap in enumerate(hist):
                        if cap.get("capsule_id") == target_id:
                            removed = hist.pop(idx)
                            if not hist:
                                self._unlocked.pop(key, None)
                            self._save_locked()
                            return {
                                "deleted": True,
                                "capsule_id": target_id,
                                "conversation_key": key,
                                "title": removed.get("title", ""),
                                "was_status": "unlocked",
                            }
        raise ValueError(f"找不到惊喜胶囊：{target_id}")

    # ------------------------------------------------------------------
    # Unified LLM tool & Admin UI handlers
    # ------------------------------------------------------------------

    def handle_tool_action(
        self, conv: ChatConversation, action: str, params: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "list").strip().lower()
        if act == "seal":
            return self.seal_capsule(
                conv,
                content=str(params.get("content") or ""),
                author_role="user"
                if str(params.get("author_role") or "bot").strip().lower() == "user"
                else "bot",
                author_name=str(params.get("author_name") or ""),
                title=str(params.get("title") or ""),
                trigger_keywords=(
                    params.get("trigger_keywords")
                    if "trigger_keywords" in params
                    else params.get("keywords")
                ),
                delay_minutes=params.get("delay_minutes") or 0,
                unlock_at=params.get("unlock_at"),
                one_shot=True if params.get("one_shot") is None else bool(params.get("one_shot")),
                trigger_on=str(params.get("trigger_on") or ""),
            )
        if act == "check":
            events = self.open_due(conv)
            state = self.list_capsules(conv, viewer=params.get("viewer", "bot"))
            return {
                "unlocked": events,
                "unlocked_count": len(events),
                "state": state,
                "narration_hint": (
                    "有定时惊喜胶囊刚刚到期解锁啦！请自然揭晓 unlocked 中的内容。"
                    if events
                    else "当前还没有到期的定时胶囊；如果有未解锁的暗号胶囊，继续正常聊天也许随时会触发哦。"
                ),
            }
        if act == "list":
            return self.list_capsules(conv, viewer=params.get("viewer", "bot"))
        if act == "delete":
            cid = str(params.get("capsule_id") or params.get("id") or "").strip()
            return self.delete_capsule(conv, cid)
        raise ValueError(
            f"不支持的暗号惊喜胶囊操作：{action}（支持 seal/check/list/delete）"
        )

    def handle_admin_action(
        self, action: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "seal_capsule":
            conv = _conv_from_admin_payload(payload)
            role_raw = str(payload.get("author_role") or "user").strip().lower()
            author_role: AuthorRole = "bot" if role_raw == "bot" else "user"
            receipt = self.seal_capsule(
                conv,
                content=str(payload.get("content") or ""),
                author_role=author_role,
                author_name=str(payload.get("author_name") or payload.get("sender_name") or ""),
                title=str(payload.get("title") or ""),
                trigger_keywords=(
                    payload.get("trigger_keywords")
                    if "trigger_keywords" in payload
                    else payload.get("keywords")
                ),
                delay_minutes=payload.get("delay_minutes") or 0,
                unlock_at=payload.get("unlock_at"),
                one_shot=True if payload.get("one_shot") is None else bool(payload.get("one_shot")),
                trigger_on=str(payload.get("trigger_on") or ""),
            )
            return {
                "message": f"惊喜胶囊「{receipt['title']}」已封存到目标会话！",
                "capsule": receipt,
                "conversation": conv.to_meta(),
            }
        if act == "delete_capsule":
            cid = str(payload.get("capsule_id") or payload.get("id") or "").strip()
            conv_key = str(payload.get("conversation_key") or "").strip()
            res = self.delete_capsule(conv_key, cid)
            return {"message": f"已删除惊喜胶囊 {res['capsule_id']}", "result": res}
        raise ValueError(f"不支持的暗号惊喜胶囊管理操作：{action}")

    def summary_stats(self) -> dict[str, Any]:
        with self._lock:
            sealed_total = sum(len(items) for items in self._sealed.values())
            unlocked_cached = sum(len(items) for items in self._unlocked.values())
            return {
                **self._stats,
                "active_sealed": sealed_total,
                "unlocked_history": unlocked_cached,
            }

    def admin_detail(self) -> dict[str, Any]:
        with self._lock:
            sealed_all: list[dict[str, Any]] = []
            for items in self._sealed.values():
                sealed_all.extend(items)
            sealed_all.sort(key=lambda item: float(item.get("created_at", 0.0)), reverse=True)

            unlocked_all: list[dict[str, Any]] = []
            for items in self._unlocked.values():
                unlocked_all.extend(items)
            unlocked_all.sort(
                key=lambda item: float(item.get("unlocked_at", 0.0)), reverse=True
            )
            return {
                **self.admin_snapshot(),
                "config": {
                    "enabled": self.enabled,
                    "allow_group": self.allow_group,
                    "allow_private": self.allow_private,
                    "max_sealed_per_conversation": self.max_sealed_per_conversation,
                },
                "sealed_capsules": deepcopy(sealed_all),
                "unlocked_capsules": deepcopy(unlocked_all[:40]),
                "stats": self.summary_stats(),
            }

    # ------------------------------------------------------------------
    # Persistence & caps
    # ------------------------------------------------------------------

    def _enforce_caps_locked(self) -> None:
        if len(self._sealed) > _MAX_TRACKED_CONVERSATIONS:
            ordered = sorted(
                self._sealed.items(),
                key=lambda kv: max(
                    (float(x.get("created_at", 0.0)) for x in kv[1]), default=0.0
                ),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._sealed = dict(ordered)
        if len(self._unlocked) > _MAX_TRACKED_CONVERSATIONS:
            ordered_u = sorted(
                self._unlocked.items(),
                key=lambda kv: max(
                    (float(x.get("unlocked_at", 0.0)) for x in kv[1]), default=0.0
                ),
                reverse=True,
            )[:_MAX_TRACKED_CONVERSATIONS]
            self._unlocked = dict(ordered_u)

    def _load(self) -> None:
        raw = read_json_file(self.storage_path)
        if not raw:
            return
        if isinstance(raw.get("sealed"), dict):
            for key, items in raw["sealed"].items():
                if not isinstance(items, list):
                    continue
                valid_list: list[dict[str, Any]] = []
                for item in items[: self.max_sealed_per_conversation]:
                    if (
                        isinstance(item, dict)
                        and item.get("capsule_id")
                        and item.get("content")
                    ):
                        valid_list.append(dict(item))
                if valid_list:
                    self._sealed[str(key)] = valid_list
        if isinstance(raw.get("unlocked"), dict):
            for key, items in raw["unlocked"].items():
                if isinstance(items, list):
                    valid_u = [
                        dict(x)
                        for x in items[-_MAX_UNLOCKED_HISTORY_PER_CONV:]
                        if isinstance(x, dict) and x.get("capsule_id")
                    ]
                    if valid_u:
                        self._unlocked[str(key)] = valid_u
        if isinstance(raw.get("stats"), dict):
            for k in self._stats:
                try:
                    self._stats[k] = max(0, int(raw["stats"].get(k, self._stats[k])))
                except (TypeError, ValueError):
                    pass

    def _save_locked(self) -> None:
        try:
            write_json_atomic(
                self.storage_path,
                {
                    "schema": 1,
                    "sealed": self._sealed,
                    "unlocked": self._unlocked,
                    "stats": self._stats,
                },
            )
        except OSError:
            pass
