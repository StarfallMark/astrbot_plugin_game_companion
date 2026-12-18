"""Starlight Game Companion v0.15.0 — Guest Bot Protocol & 62-Game Action Dispatcher.

Unifies External Cross-Instance Bots (other AstrBot instances, OpenClaw, Claude/Gemini
Agents, custom scripts) and Same-AstrBot Multi-Model/Persona Guest Bots behind a strict
per-seat zero-cheat isolation boundary.
"""

from __future__ import annotations

import hmac
import math
import re
import secrets
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from .games_v20.base import V20_GAME_SPECS
from .models import GameRoom

BotKind = Literal["external", "local_guest"]

INVITE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
INVITE_PREFIX = "GCBOT"
PROTOCOL_VERSION = "starlight-game-companion-guest-bot/v1"

V13_DUEL_GAMES: frozenset[str] = frozenset({"chess", "go", "hive", "game_2048"})
V13_MULTI_GAMES: frozenset[str] = frozenset(
    {
        "doudizhu",
        "mahjong",
        "splendor",
        "love_letter",
        "da_vinci_code",
        "exploding_kittens",
        "wavelength",
        "micro_mystery",
    }
)
V13_ALL_GAMES: frozenset[str] = V13_DUEL_GAMES | V13_MULTI_GAMES

V15_DUEL_GAMES: frozenset[str] = frozenset(
    {
        "planet_merge",
        "word_connections",
        "starlight_echo",
        "starlight_rhythm",
        "spire_climb",
    }
)
V15_MULTI_GAMES: frozenset[str] = frozenset(
    {
        "starlight_auction",
        "mini_monopoly",
        "starlight_settlers",
        "auto_battler",
        "starlight_chase",
        "blokus",
        "carcassonne",
        "starlight_court",
        "mini_trpg",
    }
)
V15_ALL_GAMES: frozenset[str] = V15_DUEL_GAMES | V15_MULTI_GAMES

V20_DUEL_GAMES: frozenset[str] = frozenset(
    spec.game_type for spec in V20_GAME_SPECS if spec.kind == "duel"
)
V20_MULTI_GAMES: frozenset[str] = frozenset(
    spec.game_type for spec in V20_GAME_SPECS if spec.kind == "multi"
)
V20_ALL_GAMES: frozenset[str] = V20_DUEL_GAMES | V20_MULTI_GAMES

GAME_LABELS: dict[str, str] = {
    "gomoku": "五子棋",
    "xiangqi": "中国象棋",
    "tictactoe": "井字棋",
    "othello": "黑白棋",
    "connect4": "四子棋",
    "liars_dice": "大话骰",
    "battleship": "海战棋",
    "mastermind": "珠玑妙算",
    "twenty_questions": "20问",
    "fate_roulette": "命运轮盘",
    "ludo": "飞行棋",
    "liars_bar": "骗子酒馆",
    "old_maid": "抽鬼牌",
    "custom_board": "自定义冒险棋",
    "truth_or_dare": "真心话大冒险",
    "hanabi": "烟花协奏",
    "bomb_defusal": "双人拆弹",
    "boss_raid": "秘境共斗",
    "coop_minesweeper": "协力扫雷",
    "codenames_duet": "双人代号",
    "the_mind": "心灵感应",
    "laser_chess": "星镜折射",
    "azul": "琉璃花窗",
    "chain_reaction": "量子链爆",
    "tsuro": "星河航道",
    "peggle": "星辉弹珠",
    "turtle_soup": "海龟汤",
    "pig_dice": "贪心骰子",
    "draw_guess": "你画我猜",
    "blackjack": "二十一点",
    "werewolf": "月影狼人杀",
    "avalon": "阿瓦隆",
    "undercover": "谁是卧底",
    "uno": "霓虹UNO",
    "draw_relay": "灵魂画手传声筒",
    "texas_holdem": "星曜德州扑克",
    "chess": "国际象棋",
    "go": "迷你围棋",
    "hive": "昆虫棋",
    "game_2048": "星穹2048",
    "doudizhu": "斗地主",
    "mahjong": "星穹麻将",
    "splendor": "璀璨宝石",
    "love_letter": "星穹密信",
    "da_vinci_code": "达芬奇密码",
    "exploding_kittens": "超新星炸弹猫",
    "wavelength": "星盘波长",
    "micro_mystery": "迷你搜证推理",
    "planet_merge": "行星大合成",
    "word_connections": "星穹连词",
    "starlight_echo": "星盘回响",
    "starlight_rhythm": "星轨节拍",
    "spire_climb": "星穹爬塔",
    "starlight_auction": "星穹拍卖行",
    "mini_monopoly": "迷你星际大富翁",
    "starlight_settlers": "星海拓荒",
    "auto_battler": "星穹迷你自走棋",
    "starlight_chase": "星海追凶",
    "blokus": "星界拼砖",
    "carcassonne": "星界卡卡颂",
    "starlight_court": "星穹荒诞法庭",
    "mini_trpg": "10回合微跑团",
    **{spec.game_type: spec.title_zh for spec in V20_GAME_SPECS},
}

_CTRL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SPACE_COLLAPSE_RE = re.compile(r"\s+")

_TWENTY_Q_FALLBACK_QUESTIONS: tuple[str, ...] = (
    "它是人造的物品吗？",
    "它在日常生活中常见吗？",
    "它比一个书包更大吗？",
    "它需要通电或电池才能使用吗？",
    "它是有生命的吗？",
    "它通常出现在室内吗？",
    "它可以直接拿在手里使用吗？",
    "它和吃喝或娱乐有关吗？",
)

_SOUP_FALLBACK_QUESTIONS: tuple[str, ...] = (
    "这件事发生在室内吗？",
    "事件中除了主角还有其他人直接参与吗？",
    "主角的职业或特殊身份是破案关键吗？",
    "这件事涉及某种误会或错觉吗？",
    "主角的身体状况或感官限制与真相有关吗？",
    "事件发生在现代社会吗？",
)

_FALLBACK_DRAW_STROKES: list[dict[str, Any]] = [
    {
        "color": "#d4af37",
        "width": 4,
        "points": [[0.3, 0.62], [0.5, 0.28], [0.7, 0.62], [0.3, 0.62]],
    },
    {
        "color": "#58a6ff",
        "width": 4,
        "points": [[0.4, 0.62], [0.4, 0.78], [0.6, 0.78], [0.6, 0.62]],
    },
]


def game_label(game_type: str) -> str:
    """Return the Chinese display label for any supported game type."""
    key = str(game_type or "").strip()
    return GAME_LABELS.get(key, key or "未知游戏")


def sanitize_bot_text(text: Any, *, max_len: int = 300) -> str:
    """Sanitize untrusted text from bots (chat/clues/prompts) safely."""
    raw = _CTRL_CHARS_RE.sub("", str(text or ""))
    cleaned = _SPACE_COLLAPSE_RE.sub(" ", raw).strip()
    return cleaned[: max(1, int(max_len))]


def sanitize_bot_name(name: Any, *, default: str = "星澜") -> str:
    """Sanitize a guest bot nickname to safe printable characters."""
    cleaned = sanitize_bot_text(name, max_len=24)
    return cleaned or default


# ----------------------------------------------------------------------
# Dataclasses & Thread-Safe Constant-Time Registry
# ----------------------------------------------------------------------


@dataclass(slots=True)
class BotInvite:
    """Room-scoped short-lived external Bot invitation code."""

    code: str
    room_id: str
    created_at: float
    expires_at: float
    max_uses: int = 1
    uses: int = 0
    created_by_token: str = ""

    def is_expired(self, *, now: float | None = None) -> bool:
        current = time.time() if now is None else float(now)
        return current >= self.expires_at

    @property
    def remaining_uses(self) -> int:
        return max(0, int(self.max_uses) - int(self.uses))

    def expires_in(self, *, now: float | None = None) -> int:
        current = time.time() if now is None else float(now)
        return max(0, int(round(self.expires_at - current)))

    def to_public_dict(
        self, *, base_url: str = "", now: float | None = None
    ) -> dict[str, Any]:
        clean_base = str(base_url or "").rstrip("/")
        join_url = f"{clean_base}/api/bot/join" if clean_base else "/api/bot/join"
        return {
            "code": self.code,
            "room_id": self.room_id,
            "expires_in": self.expires_in(now=now),
            "max_uses": self.max_uses,
            "uses": self.uses,
            "remaining_uses": self.remaining_uses,
            "base_url": clean_base,
            "join_url": join_url,
        }


@dataclass(slots=True)
class BotSessionRecord:
    """Active external or local Guest Bot binding inside a room."""

    bot_token: str
    room_id: str
    visitor_token: str
    visitor_number: int
    name: str
    bot_kind: BotKind = "external"
    provider_id: str = ""
    persona: str = ""
    model_label: str = ""
    created_at: float = field(default_factory=time.time)
    last_chat_at: float = 0.0

    def to_public_dict(
        self, *, online: bool = True, is_player: bool = False
    ) -> dict[str, Any]:
        return {
            "number": self.visitor_number,
            "name": self.name,
            "bot_kind": self.bot_kind,
            "provider_id": self.provider_id,
            "bot_model_label": self.model_label,
            "bot_persona": self.persona,
            "online": bool(online),
            "is_player": bool(is_player),
            "created_at": self.created_at,
        }


class BotGuestRegistry:
    """Thread/async-safe in-memory registry for Bot invites and active Bot sessions.

    Uses ``hmac.compare_digest`` across full scans on invite codes and bot tokens
    to avoid timing side-channels.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._invites: dict[str, BotInvite] = {}
        self._sessions: dict[str, BotSessionRecord] = {}

    def _generate_invite_code_locked(self) -> str:
        for _ in range(32):
            part_a = "".join(secrets.choice(INVITE_ALPHABET) for _ in range(4))
            part_b = "".join(secrets.choice(INVITE_ALPHABET) for _ in range(4))
            code = f"{INVITE_PREFIX}-{part_a}-{part_b}"
            if code not in self._invites:
                return code
        # Fallback with extra entropy if ever needed
        token = secrets.token_hex(4).upper()
        return f"{INVITE_PREFIX}-{token[:4]}-{token[4:]}"

    def _prune_expired_invites_locked(self, now: float) -> None:
        expired_codes = [
            code
            for code, inv in self._invites.items()
            if inv.is_expired(now=now)
        ]
        for code in expired_codes:
            self._invites.pop(code, None)

    def create_invite(
        self,
        room_id: str,
        *,
        ttl_seconds: int = 600,
        max_uses: int = 1,
        created_by: str = "",
        created_by_token: str = "",
        now: float | None = None,
    ) -> BotInvite:
        clean_room_id = str(room_id or "").strip()
        if not clean_room_id:
            raise ValueError("房间 ID 不能为空")
        current = time.time() if now is None else float(now)
        ttl = max(30, min(int(ttl_seconds), 86400))
        uses_cap = max(1, min(int(max_uses), 16))
        creator = str(created_by or created_by_token or "").strip()
        with self._lock:
            self._prune_expired_invites_locked(current)
            code = self._generate_invite_code_locked()
            invite = BotInvite(
                code=code,
                room_id=clean_room_id,
                created_at=current,
                expires_at=current + ttl,
                max_uses=uses_cap,
                uses=0,
                created_by_token=creator,
            )
            self._invites[code] = invite
            return invite

    def _find_invite_ct_locked(self, raw_code: str) -> BotInvite | None:
        normalized = str(raw_code or "").strip().upper()
        if not normalized:
            return None
        matched: BotInvite | None = None
        for stored_code, invite in self._invites.items():
            if hmac.compare_digest(stored_code, normalized):
                matched = invite
        return matched

    def consume_invite(
        self, code: str, *, now: float | None = None
    ) -> BotInvite:
        """Validate and consume one use of an invite code in constant time."""
        current = time.time() if now is None else float(now)
        with self._lock:
            invite = self._find_invite_ct_locked(code)
            if invite is None:
                raise ValueError("邀请码无效或不存在，请检查后重试")
            if invite.is_expired(now=current):
                self._invites.pop(invite.code, None)
                raise ValueError("邀请码已过期，请让房主重新生成")
            if invite.uses >= invite.max_uses:
                raise ValueError("邀请码使用次数已达上限，请让房主重新生成")
            invite.uses += 1
            return invite

    def rollback_invite(self, code: str) -> bool:
        """Return one consumed use if a subsequent join step fails."""
        with self._lock:
            invite = self._find_invite_ct_locked(code)
            if invite is None or invite.uses <= 0:
                return False
            invite.uses -= 1
            return True

    def revoke_invite(self, code: str) -> bool:
        """Revoke an invite code immediately."""
        with self._lock:
            invite = self._find_invite_ct_locked(code)
            if invite is None:
                return False
            self._invites.pop(invite.code, None)
            return True

    def register_session(
        self,
        *,
        room_id: str,
        visitor_token: str,
        visitor_number: int,
        name: str,
        bot_kind: BotKind = "external",
        provider_id: str = "",
        persona: str = "",
        model_label: str = "",
        bot_token: str = "",
        created_at: float | None = None,
    ) -> BotSessionRecord:
        clean_room_id = str(room_id or "").strip()
        clean_visitor_token = str(visitor_token or "").strip()
        if not clean_room_id or not clean_visitor_token:
            raise ValueError("注册 Bot 会话需要有效的 room_id 和 visitor_token")
        token = str(bot_token or "").strip() or f"gcbot_{secrets.token_urlsafe(32)}"
        kind: BotKind = "local_guest" if bot_kind == "local_guest" else "external"
        record = BotSessionRecord(
            bot_token=token,
            room_id=clean_room_id,
            visitor_token=clean_visitor_token,
            visitor_number=int(visitor_number),
            name=sanitize_bot_name(name),
            bot_kind=kind,
            provider_id=str(provider_id or "").strip()[:80],
            persona=sanitize_bot_text(persona, max_len=240),
            model_label=sanitize_bot_text(model_label, max_len=64),
            created_at=time.time() if created_at is None else float(created_at),
        )
        with self._lock:
            self._sessions[token] = record
        return record

    def lookup_bot_token(self, bot_token: str) -> BotSessionRecord | None:
        """Look up an active bot session using constant-time full-scan comparison."""
        raw = str(bot_token or "").strip()
        if not raw:
            return None
        with self._lock:
            matched: BotSessionRecord | None = None
            for stored_token, record in self._sessions.items():
                if hmac.compare_digest(stored_token, raw):
                    matched = record
            return matched

    def lookup_by_visitor(
        self, room_id: str, visitor_token: str
    ) -> BotSessionRecord | None:
        clean_room = str(room_id or "").strip()
        raw_vt = str(visitor_token or "").strip()
        if not clean_room or not raw_vt:
            return None
        with self._lock:
            matched: BotSessionRecord | None = None
            for record in self._sessions.values():
                if record.room_id == clean_room and hmac.compare_digest(
                    record.visitor_token, raw_vt
                ):
                    matched = record
            return matched

    def revoke_bot_token(self, bot_token: str) -> BotSessionRecord | None:
        raw = str(bot_token or "").strip()
        if not raw:
            return None
        with self._lock:
            matched_key: str | None = None
            for stored_token in self._sessions:
                if hmac.compare_digest(stored_token, raw):
                    matched_key = stored_token
            if matched_key is None:
                return None
            return self._sessions.pop(matched_key, None)

    def revoke_visitor(
        self, room_id: str, visitor_token: str
    ) -> list[BotSessionRecord]:
        clean_room = str(room_id or "").strip()
        raw_vt = str(visitor_token or "").strip()
        if not clean_room or not raw_vt:
            return []
        with self._lock:
            keys = [
                tok
                for tok, rec in self._sessions.items()
                if rec.room_id == clean_room
                and hmac.compare_digest(rec.visitor_token, raw_vt)
            ]
            removed: list[BotSessionRecord] = []
            for key in keys:
                rec = self._sessions.pop(key, None)
                if rec is not None:
                    removed.append(rec)
            return removed

    def revoke_room(self, room_id: str) -> dict[str, int]:
        clean_room = str(room_id or "").strip()
        with self._lock:
            inv_keys = [
                code
                for code, inv in self._invites.items()
                if inv.room_id == clean_room
            ]
            for code in inv_keys:
                self._invites.pop(code, None)
            sess_keys = [
                tok
                for tok, rec in self._sessions.items()
                if rec.room_id == clean_room
            ]
            for tok in sess_keys:
                self._sessions.pop(tok, None)
            return {"invites": len(inv_keys), "sessions": len(sess_keys)}

    def list_invites(
        self, room_id: str, *, now: float | None = None
    ) -> list[BotInvite]:
        clean_room = str(room_id or "").strip()
        current = time.time() if now is None else float(now)
        with self._lock:
            self._prune_expired_invites_locked(current)
            items = [
                inv
                for inv in self._invites.values()
                if inv.room_id == clean_room and inv.uses < inv.max_uses
            ]
            items.sort(key=lambda item: item.created_at)
            return items

    def list_sessions(self, room_id: str) -> list[BotSessionRecord]:
        clean_room = str(room_id or "").strip()
        with self._lock:
            items = [
                rec
                for rec in self._sessions.values()
                if rec.room_id == clean_room
            ]
            items.sort(key=lambda item: (item.visitor_number, item.created_at))
            return items


# ----------------------------------------------------------------------
# Strict Zero-Leakage 48-Game Legal Actions Hint Builder
# ----------------------------------------------------------------------


def _hint(
    *,
    is_your_turn: bool,
    can_act: bool,
    summary: str,
    examples: list[dict[str, Any]] | None = None,
    recommended_fallback: dict[str, Any] | None = None,
) -> dict[str, Any]:
    clean_examples = [dict(item) for item in (examples or []) if isinstance(item, dict)]
    fallback = (
        dict(recommended_fallback)
        if isinstance(recommended_fallback, dict)
        else (dict(clean_examples[0]) if can_act and clean_examples else None)
    )
    return {
        "is_your_turn": bool(is_your_turn),
        "can_act": bool(can_act),
        "summary": str(summary or ""),
        "examples": clean_examples[:4],
        "recommended_fallback": fallback,
    }


def _find_seat(gs: Mapping[str, Any], seat_id: str | None) -> dict[str, Any] | None:
    if not seat_id:
        return None
    for seat in gs.get("seats") or ():
        if isinstance(seat, Mapping) and str(seat.get("seat_id") or "") == str(seat_id):
            return dict(seat)
    return None


def _is_game_finished(gs: Mapping[str, Any]) -> bool:
    if gs.get("finished") is True:
        return True
    winner = gs.get("winner")
    if winner not in (None, "", 0, False):
        return True
    if gs.get("draw") is True:
        return True
    return False


def _hint_v13_chess(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待对手国际象棋落子。",
        )
    legal_moves = gs.get("legal_moves")
    candidates: list[tuple[int, dict[str, Any]]] = []
    if isinstance(legal_moves, Mapping):
        for origin_key, moves in legal_moves.items():
            parts = str(origin_key).split(",")
            if len(parts) != 2 or not isinstance(moves, list):
                continue
            try:
                fr, fc = int(parts[0]), int(parts[1])
            except ValueError:
                continue
            for mv in moves:
                if not isinstance(mv, Mapping):
                    continue
                to_sq = mv.get("to")
                if not isinstance(to_sq, (list, tuple)) or len(to_sq) != 2:
                    continue
                tr, tc = int(to_sq[0]), int(to_sq[1])
                payload: dict[str, Any] = {
                    "action": "move",
                    "from_row": fr,
                    "from_col": fc,
                    "to_row": tr,
                    "to_col": tc,
                }
                score = 0
                if mv.get("promotion"):
                    payload["promotion"] = "Q"
                    score += 10
                if mv.get("capture"):
                    score += 5
                candidates.append((score, payload))
    candidates.sort(key=lambda item: -item[0])
    examples = [item[1] for item in candidates[:4]]
    if not examples:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="当前没有合法国际象棋着法。",
        )
    check_note = "（当前被将军，必须应将！）" if gs.get("in_check") else ""
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"轮到你走国际象棋{check_note}，请从 legal_moves 选择一步。",
        examples=examples,
        recommended_fallback=examples[0],
    )


def _hint_v13_go(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待对手围棋落子。",
        )
    size = int(gs.get("size") or 9)
    center = (size - 1) / 2.0
    points = [
        (int(pt[0]), int(pt[1]))
        for pt in (gs.get("legal_points") or ())
        if isinstance(pt, (list, tuple)) and len(pt) == 2
    ]
    points.sort(key=lambda p: (abs(p[0] - center) + abs(p[1] - center), p[0], p[1]))
    examples: list[dict[str, Any]] = [
        {"action": "place", "row": r, "col": c} for r, c in points[:3]
    ]
    examples.append({"action": "pass"})
    fallback = examples[0]
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"轮到你在 {size}×{size} 围棋盘落子（place）或停一手（pass）。",
        examples=examples,
        recommended_fallback=fallback,
    )


def _hint_v13_hive(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待对手昆虫棋行动。",
        )
    must_queen = bool(gs.get("must_place_queen"))
    lp = gs.get("legal_placements") if isinstance(gs.get("legal_placements"), Mapping) else {}
    piece_types = [str(p) for p in (lp.get("piece_types") or ())]
    coords = [
        (int(c[0]), int(c[1]))
        for c in (lp.get("coords") or ())
        if isinstance(c, (list, tuple)) and len(c) == 2
    ]
    examples: list[dict[str, Any]] = []
    if piece_types and coords:
        priority = ["queen", "ant", "beetle", "grasshopper", "spider"]
        ordered_types = sorted(
            piece_types,
            key=lambda p: priority.index(p) if p in priority else 99,
        )
        if must_queen and "queen" in ordered_types:
            ordered_types = ["queen"]
        for ptype in ordered_types[:2]:
            for q, r in coords[:2]:
                examples.append({"action": "place", "piece_type": ptype, "q": q, "r": r})
                if len(examples) >= 3:
                    break
            if len(examples) >= 3:
                break
    lm = gs.get("legal_moves")
    if not must_queen and isinstance(lm, Mapping):
        for origin_key, dests in lm.items():
            parts = str(origin_key).split(",")
            if len(parts) != 2 or not isinstance(dests, list) or not dests:
                continue
            try:
                fq, fr = int(parts[0]), int(parts[1])
            except ValueError:
                continue
            for dest in dests[:2]:
                if isinstance(dest, (list, tuple)) and len(dest) == 2:
                    examples.append(
                        {
                            "action": "move",
                            "from_q": fq,
                            "from_r": fr,
                            "to_q": int(dest[0]),
                            "to_r": int(dest[1]),
                        }
                    )
                    if len(examples) >= 4:
                        break
            if len(examples) >= 4:
                break
    if not examples:
        examples = [{"action": "pass"}]
    note = "（本回合必须放置蜂后 queen！）" if must_queen else ""
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"轮到你操作昆虫棋{note}，可放置储备昆虫（place）或移动场上昆虫（move）。",
        examples=examples[:4],
        recommended_fallback=examples[0],
    )


def _hint_v13_2048(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if (
        _is_game_finished(gs)
        or gs.get("turn") != "human"
        or not gs.get("human_alive", True)
        or not is_cur
    ):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星穹2048结算。",
        )
    legal_dirs = [str(d) for d in (gs.get("legal_dirs") or ())]
    if not legal_dirs:
        if gs.get("mode") == "solo":
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="已无可滑动方向，请发送 finish 结束本局。",
                examples=[{"action": "finish"}],
                recommended_fallback={"action": "finish"},
            )
        return _hint(is_your_turn=False, can_act=False, summary="当前无可滑动方向。")
    pref = ["down", "left", "right", "up"]
    ordered = sorted(legal_dirs, key=lambda d: pref.index(d) if d in pref else 9)
    examples = [{"action": "slide", "direction": d} for d in ordered[:4]]
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"轮到你在星穹2048滑动棋盘，可选方向：{', '.join(legal_dirs)}。",
        examples=examples,
        recommended_fallback=examples[0],
    )


def _hint_v13_doudizhu(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待其他斗地主玩家行动。",
        )
    phase = str(gs.get("phase") or "")
    if phase == "bidding":
        bids = [int(b) for b in (gs.get("legal_bids") or ())]
        if not bids:
            bids = [0]
        examples = [{"action": "bid", "score": b} for b in bids[:4]]
        # Conservative sensible default bid (1 or lowest positive if available, else 0)
        fallback_score = 1 if 1 in bids else bids[0]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"叫地主阶段，可选叫分：{bids}（0 表示不叫）。",
            examples=examples,
            recommended_fallback={"action": "bid", "score": fallback_score},
        )
    hint_cards = [str(cid) for cid in (gs.get("hint_cards") or ())]
    can_pass = bool(gs.get("can_pass"))
    my_hand = [c for c in (gs.get("my_hand") or ()) if isinstance(c, Mapping)]
    examples = []
    if hint_cards:
        examples.append({"action": "play", "card_ids": hint_cards})
    if can_pass:
        examples.append({"action": "pass"})
    if not hint_cards and not can_pass and my_hand:
        smallest = min(my_hand, key=lambda c: int(c.get("rank", 99)))
        examples.append({"action": "play", "card_ids": [str(smallest.get("id") or "")]})
    fallback = examples[0] if examples else ({"action": "pass"} if can_pass else None)
    return _hint(
        is_your_turn=True,
        can_act=bool(fallback),
        summary="轮到你出牌，可按 hint_cards 出牌、组合合法牌型，或选择 pass 过牌。",
        examples=examples,
        recommended_fallback=fallback,
    )


def _hint_v13_mahjong(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待其他麻将玩家行动。",
        )
    phase = str(gs.get("phase") or "playing")
    avail = [a for a in (gs.get("available_actions") or ()) if isinstance(a, Mapping)]
    my_hand = [t for t in (gs.get("my_hand") or ()) if isinstance(t, Mapping)]
    examples: list[dict[str, Any]] = []
    win_fallback: dict[str, Any] | None = None
    pass_fallback: dict[str, Any] | None = None

    for act in avail:
        atype = str(act.get("type") or "").strip().lower()
        tiles = list(act.get("tiles") or [])
        if atype in {"tsumo", "ron"}:
            payload = {"action": atype}
            examples.append(payload)
            win_fallback = payload
        elif atype == "pon":
            examples.append({"action": "pon"})
        elif atype == "pass":
            payload = {"action": "pass"}
            examples.append(payload)
            pass_fallback = payload
        elif atype == "riichi":
            tid = str(tiles[0]) if tiles else (str(my_hand[-1].get("id")) if my_hand else "")
            if tid:
                examples.append({"action": "riichi", "tile_id": tid})
        elif atype == "kan":
            code = str(act.get("code") or (tiles[0] if tiles else ""))
            if code:
                examples.append({"action": "kan", "code": code})
        elif atype == "chi":
            if len(tiles) >= 2:
                examples.append({"action": "chi", "tile_ids": [str(tiles[0]), str(tiles[1])]})

    if phase == "claim":
        fallback = win_fallback or pass_fallback or (examples[0] if examples else {"action": "pass"})
        if not examples:
            examples = [fallback]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="鸣牌/荣和响应阶段，可执行胡牌、碰、吃、杠或过牌。",
            examples=examples[:4],
            recommended_fallback=fallback,
        )

    drawn_id = str(gs.get("my_drawn_tile_id") or "")
    discard_ids: list[str] = []
    if drawn_id and any(str(t.get("id") or "") == drawn_id for t in my_hand):
        discard_ids.append(drawn_id)
    for tile in reversed(my_hand):
        tid = str(tile.get("id") or "")
        if tid and tid not in discard_ids:
            discard_ids.append(tid)
        if len(discard_ids) >= 3:
            break
    for tid in discard_ids:
        examples.append({"action": "discard", "tile_id": tid})
    fallback = win_fallback or (
        {"action": "discard", "tile_id": discard_ids[0]} if discard_ids else None
    )
    return _hint(
        is_your_turn=True,
        can_act=bool(fallback),
        summary="轮到你麻将出牌，可自摸/立直/暗杠或打出一张手牌（discard）。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v13_splendor(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待其他璀璨宝石玩家行动。",
        )
    viewer_seat = _find_seat(gs, str(gs.get("viewer_seat_id") or ""))
    must_discard = int(gs.get("must_discard_count") or 0)
    if must_discard > 0 and viewer_seat:
        tokens = viewer_seat.get("tokens") if isinstance(viewer_seat.get("tokens"), Mapping) else {}
        drop: dict[str, int] = {}
        remaining = must_discard
        for color in ("white", "blue", "green", "red", "black", "gold"):
            have = int(tokens.get(color, 0) or 0)
            if have > 0 and remaining > 0:
                take = min(have, remaining)
                drop[color] = take
                remaining -= take
        payload = {"action": "discard_gems", "gems": drop}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"你的宝石超过 10 枚，需要弃置 {must_discard} 枚宝石（discard_gems）。",
            examples=[payload],
            recommended_fallback=payload,
        )

    examples: list[dict[str, Any]] = []
    affordable = [str(cid) for cid in (gs.get("affordable_card_ids") or ())]
    if affordable:
        examples.append({"action": "buy", "card_id": affordable[0]})

    bank = gs.get("bank") if isinstance(gs.get("bank"), Mapping) else {}
    gem_colors = ("white", "blue", "green", "red", "black")
    avail_colors = [c for c in gem_colors if int(bank.get(c, 0) or 0) > 0]
    if avail_colors:
        examples.append(
            {"action": "take_gems", "gems": {c: 1 for c in avail_colors[:3]}}
        )
    two_same = next((c for c in gem_colors if int(bank.get(c, 0) or 0) >= 4), None)
    if two_same:
        examples.append({"action": "take_gems", "gems": {two_same: 2}})

    reserved_count = int((viewer_seat or {}).get("reserved_count", 0) or 0)
    tiers = gs.get("tiers") if isinstance(gs.get("tiers"), Mapping) else {}
    if reserved_count < 3:
        for tier_key in ("1", "2", "3"):
            cards = tiers.get(tier_key) or []
            if isinstance(cards, list) and cards and isinstance(cards[0], Mapping):
                cid = str(cards[0].get("id") or "")
                if cid:
                    examples.append({"action": "reserve", "card_id": cid})
                    break

    fallback = examples[0] if examples else {"action": "reserve_deck", "tier": 1}
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="轮到你在璀璨宝石行动：可购买发展卡（buy）、拿取宝石（take_gems）或预订卡牌（reserve）。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v13_love_letter(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待其他星穹密信玩家行动。",
        )
    if str(gs.get("phase") or "") == "round_end":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="本轮结束，发送 next_round 开启下一轮。",
            examples=[{"action": "next_round"}],
            recommended_fallback={"action": "next_round"},
        )
    my_hand = [c for c in (gs.get("my_hand") or ()) if isinstance(c, Mapping)]
    must_countess = bool(gs.get("must_play_countess"))
    valid_targets = [str(s) for s in (gs.get("valid_targets") or ())]
    viewer_seat_id = str(gs.get("viewer_seat_id") or "")

    def _build_play(card_val: int) -> dict[str, Any]:
        payload: dict[str, Any] = {"action": "play", "card_value": card_val}
        if card_val == 1:
            if valid_targets:
                payload["target_seat_id"] = valid_targets[0]
                payload["guess_value"] = 2
        elif card_val in {2, 3, 6}:
            if valid_targets:
                payload["target_seat_id"] = valid_targets[0]
        elif card_val == 5:
            payload["target_seat_id"] = (
                valid_targets[0] if valid_targets else viewer_seat_id
            )
        return payload

    playable_vals = sorted({int(c.get("value", 0)) for c in my_hand if int(c.get("value", 0)) > 0})
    if must_countess and 7 in playable_vals:
        playable_vals = [7]

    examples = [_build_play(v) for v in playable_vals]
    # Avoid playing Princess (8) as fallback unless forced
    non_princess = [p for p in examples if p.get("card_value") != 8]
    fallback = non_princess[0] if non_princess else (examples[0] if examples else None)
    note = "（持有国王/王子与女伯爵，本回合必须打出女伯爵 7！）" if must_countess else ""
    return _hint(
        is_your_turn=True,
        can_act=bool(fallback),
        summary=f"轮到你在星穹密信打出一张手牌{note}。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v13_da_vinci_code(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待其他达芬奇密码玩家行动。",
        )
    phase = str(gs.get("phase") or "")
    if phase == "draw":
        pool = gs.get("pool_counts") if isinstance(gs.get("pool_counts"), Mapping) else {}
        examples: list[dict[str, Any]] = []
        if int(pool.get("black", 0) or 0) > 0:
            examples.append({"action": "draw", "color": "black"})
        if int(pool.get("white", 0) or 0) > 0:
            examples.append({"action": "draw", "color": "white"})
        if not examples:
            examples = [{"action": "draw", "color": "black"}]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="抽牌阶段：请从黑色（black）或白色（white）牌池抽取一张密码牌。",
            examples=examples,
            recommended_fallback=examples[0],
        )

    viewer_seat_id = str(gs.get("viewer_seat_id") or "")
    # Strictly deduce known numbers ONLY from public revealed tiles + viewer's own tiles
    known_by_color: dict[str, set[int]] = {"black": set(), "white": set()}
    for mt in gs.get("my_tiles") or ():
        if isinstance(mt, Mapping) and mt.get("number") is not None:
            known_by_color.setdefault(str(mt.get("color") or "black"), set()).add(
                int(mt["number"])
            )
    seats = [s for s in (gs.get("seats") or ()) if isinstance(s, Mapping)]
    for seat in seats:
        for t in seat.get("tiles") or ():
            if isinstance(t, Mapping) and t.get("revealed") and t.get("number") is not None:
                known_by_color.setdefault(str(t.get("color") or "black"), set()).add(
                    int(t["number"])
                )

    guess_examples: list[dict[str, Any]] = []
    for seat in seats:
        sid = str(seat.get("seat_id") or "")
        if sid == viewer_seat_id or not seat.get("alive", True):
            continue
        tiles = [t for t in (seat.get("tiles") or ()) if isinstance(t, Mapping)]
        for i, tile in enumerate(tiles):
            if tile.get("revealed"):
                continue
            color = str(tile.get("color") or "black")
            low = 0
            high = 11
            for j in range(i - 1, -1, -1):
                if tiles[j].get("revealed") and tiles[j].get("number") is not None:
                    left_num = int(tiles[j]["number"])
                    left_color = str(tiles[j].get("color") or "black")
                    low = left_num if (left_color == "black" and color == "white") else left_num + 1
                    break
            for j in range(i + 1, len(tiles)):
                if tiles[j].get("revealed") and tiles[j].get("number") is not None:
                    right_num = int(tiles[j]["number"])
                    right_color = str(tiles[j].get("color") or "black")
                    high = right_num if (color == "black" and right_color == "white") else right_num - 1
                    break
            candidates = [
                n
                for n in range(max(0, low), min(11, high) + 1)
                if n not in known_by_color.get(color, set())
            ]
            guess_num = candidates[len(candidates) // 2] if candidates else max(0, min(11, low))
            guess_examples.append(
                {
                    "action": "guess",
                    "target_seat_id": sid,
                    "tile_index": int(tile.get("index", i)),
                    "number": guess_num,
                }
            )
            if len(guess_examples) >= 3:
                break
        if len(guess_examples) >= 3:
            break

    if phase == "continue_or_pass":
        examples = [{"action": "pass"}, *guess_examples[:3]]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="你已猜对至少一张，可选择 pass 稳妥结束回合，或继续 guess 追击！",
            examples=examples[:4],
            recommended_fallback={"action": "pass"},
        )
    fallback = guess_examples[0] if guess_examples else None
    return _hint(
        is_your_turn=True,
        can_act=bool(fallback),
        summary="猜牌阶段：请猜测一名对手某张暗牌的数字（0–11）。",
        examples=guess_examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v13_exploding_kittens(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待其他超新星炸弹猫玩家行动。",
        )
    phase = str(gs.get("phase") or "playing")
    my_hand = [c for c in (gs.get("my_hand") or ()) if isinstance(c, Mapping)]
    if phase == "defuse_insert" or gs.get("can_defuse_insert"):
        max_pos = max(0, int(gs.get("max_insert_index") or 0))
        examples = [
            {"action": "insert_bomb", "position": max_pos},
            {"action": "insert_bomb", "position": 0},
        ]
        if max_pos >= 2:
            examples.append({"action": "insert_bomb", "position": max_pos // 2})
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"你成功拆除了超新星炸弹！请选择插入位置 0..{max_pos}（0=牌堆顶，{max_pos}=牌堆底）。",
            examples=examples,
            recommended_fallback={"action": "insert_bomb", "position": max_pos},
        )
    if phase == "favor_give":
        non_defuse = [c for c in my_hand if str(c.get("type") or "") != "defuse"]
        chosen = non_defuse[0] if non_defuse else (my_hand[0] if my_hand else None)
        if chosen is None:
            return _hint(is_your_turn=False, can_act=False, summary="手牌为空。")
        examples = [
            {"action": "give_favor", "card_id": str(c.get("id") or "")}
            for c in (non_defuse or my_hand)[:3]
        ]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="对手对你发动顺手牵羊，请选择一张手牌交出（give_favor）。",
            examples=examples,
            recommended_fallback={"action": "give_favor", "card_id": str(chosen.get("id") or "")},
        )

    viewer_seat_id = str(gs.get("viewer_seat_id") or "")
    opp_with_cards = [
        str(s.get("seat_id") or "")
        for s in (gs.get("seats") or ())
        if isinstance(s, Mapping)
        and str(s.get("seat_id") or "") != viewer_seat_id
        and s.get("alive", True)
        and int(s.get("hand_count", 0) or 0) > 0
    ]
    examples = []
    escape_card: dict[str, Any] | None = None
    for c in my_hand:
        ctype = str(c.get("type") or "")
        cid = str(c.get("id") or "")
        if ctype in {"skip", "attack", "see_future", "shuffle"}:
            act = {"action": "play", "card_id": cid}
            examples.append(act)
            if ctype in {"skip", "attack"} and escape_card is None:
                escape_card = act
        elif ctype == "favor" and opp_with_cards:
            examples.append(
                {"action": "play", "card_id": cid, "target_seat_id": opp_with_cards[0]}
            )
    # Cat pairs
    if opp_with_cards:
        cats: dict[str, list[str]] = {}
        for c in my_hand:
            ctype = str(c.get("type") or "")
            if ctype.startswith("cat_"):
                cats.setdefault(ctype, []).append(str(c.get("id") or ""))
        for ids in cats.values():
            if len(ids) >= 2:
                examples.append(
                    {
                        "action": "play_pair",
                        "card_ids": ids[:2],
                        "target_seat_id": opp_with_cards[0],
                    }
                )
                break
    can_draw = bool(gs.get("can_draw", True))
    if can_draw:
        examples.append({"action": "draw"})
    bomb_prob = float(gs.get("bomb_probability") or 0.0)
    fallback = (
        escape_card
        if (bomb_prob >= 40.0 and escape_card is not None)
        else ({"action": "draw"} if can_draw else (examples[0] if examples else None))
    )
    return _hint(
        is_your_turn=True,
        can_act=bool(fallback),
        summary=f"轮到你行动（当前爆炸概率 {bomb_prob:.1f}%）：可打功能牌（play）或抽牌结束回合（draw）。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v13_wavelength(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星盘波长其他玩家行动。",
        )
    phase = str(gs.get("phase") or "")
    spectrum = gs.get("spectrum") if isinstance(gs.get("spectrum"), Mapping) else {}
    left = str(spectrum.get("left") or "左端")
    right = str(spectrum.get("right") or "右端")
    if phase == "clue":
        target = gs.get("target_center")
        target_note = f"（你的秘密靶心在 {target}/100）" if target is not None else ""
        # Pick a neutral safe fallback word based on target position
        fallback_clue = left[:4] if (isinstance(target, (int, float)) and target < 35) else (
            right[:4] if (isinstance(target, (int, float)) and target > 65) else "刚刚好"
        )
        examples = [
            {"action": "give_clue", "clue": fallback_clue},
            {"action": "give_clue", "clue": "星光茶会"},
        ]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"你是本轮灵媒！光谱「{left} ↔ {right}」{target_note}，请给出一个简洁提示词（give_clue）。",
            examples=examples,
            recommended_fallback=examples[0],
        )
    if phase == "dial":
        clue = str(gs.get("clue") or "")
        examples = [
            {"action": "set_dial", "position": 50, "lock": True},
            {"action": "set_dial", "position": 25, "lock": True},
            {"action": "set_dial", "position": 75, "lock": True},
        ]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"猜词阶段！光谱「{left} ↔ {right}」，提示词「{clue}」，请拨动指针 0..100 并锁定（lock: true）。",
            examples=examples,
            recommended_fallback={"action": "set_dial", "position": 50, "lock": True},
        )
    if phase == "reveal":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="本轮已揭晓得分，发送 next_round 进入下一轮。",
            examples=[{"action": "next_round"}],
            recommended_fallback={"action": "next_round"},
        )
    return _hint(is_your_turn=False, can_act=False, summary="等待下一阶段。")


def _hint_v13_micro_mystery(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待迷你搜证推理结算。",
        )
    phase = str(gs.get("phase") or "investigate")
    suspects = [s for s in (gs.get("suspects") or ()) if isinstance(s, Mapping)]
    evidences = [e for e in (gs.get("evidences") or ()) if isinstance(e, Mapping)]
    if phase == "vote":
        if gs.get("my_vote") is not None:
            return _hint(is_your_turn=False, can_act=False, summary="你已完成指认投票，等待其他侦探。")
        examples = [
            {"action": "vote", "suspect_id": str(s.get("id") or "")}
            for s in suspects[:4]
            if s.get("id")
        ]
        return _hint(
            is_your_turn=True,
            can_act=bool(examples),
            summary="指认投票阶段！请根据已搜集的证据和口供指认真凶（vote）。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )

    ap_left = int(gs.get("ap_left") or 0)
    examples = []
    if ap_left > 0:
        uninspected = [e for e in evidences if not e.get("inspected") and e.get("id")]
        for ev in uninspected[:2]:
            examples.append({"action": "inspect", "evidence_id": str(ev["id"])})
        for sus in suspects[:2]:
            sid = str(sus.get("id") or "")
            qs = sus.get("questions") if isinstance(sus.get("questions"), list) else []
            q_text = str(qs[0]) if qs else "案发时你在哪里？"
            if sid:
                examples.append({"action": "ask", "suspect_id": sid, "question": q_text})
        examples.append({"action": "start_vote"})
        fallback = examples[0]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"搜证阶段（剩余 {ap_left} 点 AP）：可勘验证物（inspect）、盘问嫌疑人（ask）或发起投票（start_vote）。",
            examples=examples[:4],
            recommended_fallback=fallback,
        )
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="行动点已耗尽，请发送 start_vote 进入指认投票阶段。",
        examples=[{"action": "start_vote"}],
        recommended_fallback={"action": "start_vote"},
    )


# ----------------------------------------------------------------------
# 14 v0.15.0 Zero-Cheat Legal Actions Hint Builders
# ----------------------------------------------------------------------


def _hint_v15_planet_merge(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待行星大合成对手投放星体。",
        )
    planets = [p for p in (gs.get("human_planets") or ()) if isinstance(p, Mapping)]
    col_counts = [0] * 7
    for p in planets:
        raw_x = p.get("x")
        if isinstance(raw_x, (int, float)) and not isinstance(raw_x, bool):
            col_idx = min(6, max(0, int(float(raw_x) * 7)))
            col_counts[col_idx] += 1
    ranked_cols = sorted(range(7), key=lambda c: (col_counts[c], abs(c - 3)))
    examples: list[dict[str, Any]] = [
        {"action": "drop", "column": c} for c in ranked_cols[:3]
    ]
    examples.append({"action": "swap_hold"})
    next_tier = int(gs.get("human_next_tier") or 0)
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"轮到你投放 Lv.{next_tier + 1} 星体，可指定 column (0–6) 投放（drop）或切换暂存星体（swap_hold）。",
        examples=examples,
        recommended_fallback={"action": "drop", "column": ranked_cols[0]},
    )


def _hint_v15_word_connections(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星穹连词对手或搭档行动。",
        )
    remaining = [str(w) for w in (gs.get("remaining_words") or ()) if str(w).strip()]
    if len(remaining) < 4:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="当前剩余词语不足 4 个。",
        )
    hints_left = int(gs.get("hints_left") or 0)
    move_count = int(gs.get("move_count") or 0)
    revealed_hints = [
        h for h in (gs.get("revealed_hints") or ()) if isinstance(h, Mapping)
    ]

    # Build zero-cheat candidate 4-word group strictly from public remaining_words + revealed_hints
    chosen: list[str] = []
    if len(remaining) == 4:
        chosen = list(remaining)
    else:
        for h in revealed_hints:
            samples = [
                str(w)
                for w in (h.get("sample_words") or ())
                if str(w) in remaining
            ]
            if len(samples) >= 2:
                chosen = list(dict.fromkeys(samples))
                break
        n = len(remaining)
        offset = (move_count * 3) % n
        for step in range(n):
            word = remaining[(offset + step) % n]
            if word not in chosen:
                chosen.append(word)
            if len(chosen) == 4:
                break

    alt_offset = ((move_count + 1) * 5) % len(remaining)
    alt_words: list[str] = []
    for step in range(len(remaining)):
        w = remaining[(alt_offset + step) % len(remaining)]
        if w not in alt_words:
            alt_words.append(w)
        if len(alt_words) == 4:
            break

    examples: list[dict[str, Any]] = [{"action": "submit", "words": chosen}]
    if len(alt_words) == 4 and set(alt_words) != set(chosen):
        examples.append({"action": "submit", "words": alt_words})
    if hints_left > 0:
        examples.append({"action": "hint"})
    examples.append({"action": "shuffle"})
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=(
            f"请从剩余 {len(remaining)} 个词中选出同一主题的 4 个词提交（submit），"
            f"剩余容错 {int(gs.get('mistakes_left') or 0)} 次、提示 {hints_left} 次。"
        ),
        examples=examples[:4],
        recommended_fallback={"action": "submit", "words": chosen},
    )


def _hint_v15_starlight_echo(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星盘回响对手或搭档接奏。",
        )
    seq = [int(n) for n in (gs.get("sequence") or ()) if isinstance(n, int) and not isinstance(n, bool)]
    last_note = seq[-1] if seq else 0
    next_a = (last_note + 1) % 8
    next_b = (last_note + 2) % 8
    mode = str(gs.get("mode") or "duel")
    target_len = int(gs.get("target_length") or 10)
    if mode == "coop" and len(seq) >= target_len:
        primary = {"action": "play_sequence", "notes": list(seq)}
        examples = [primary, {"action": "replay_hint"}]
    else:
        primary = {"action": "play_sequence", "notes": [*seq, next_a]}
        examples = [
            primary,
            {"action": "play_sequence", "notes": [*seq, next_b]},
            {"action": "play_sequence", "notes": list(seq)},
        ]
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=(
            f"轮到你复现当前 {len(seq)} 音星穹旋律（sequence）并可追加 1 个新音符（0–7）提交 play_sequence。"
        ),
        examples=examples[:4],
        recommended_fallback=primary,
    )


def _hint_v15_starlight_rhythm(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if (
        _is_game_finished(gs)
        or gs.get("turn") != "human"
        or str(gs.get("phase") or "") != "ready"
        or not is_cur
    ):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星轨节拍结算或对手演奏。",
        )
    track = gs.get("track") if isinstance(gs.get("track"), Mapping) else {}
    total_notes = max(1, int(track.get("note_count") or 24))
    cur_track_id = str(track.get("id") or "star_waltz")
    catalog = [
        c for c in (track.get("tracks_catalog") or ()) if isinstance(c, Mapping)
    ]
    alt_track = next(
        (str(c.get("id")) for c in catalog if str(c.get("id") or "") and str(c.get("id")) != cur_track_id),
        "",
    )
    perf = int(total_notes * 0.75)
    great = int(total_notes * 0.20)
    good = total_notes - perf - great
    examples: list[dict[str, Any]] = [
        {"action": "auto_play"},
        {
            "action": "submit_run",
            "perfect": perf,
            "great": great,
            "good": good,
            "miss": 0,
            "max_combo": total_notes,
        },
    ]
    if alt_track:
        examples.append({"action": "select_track", "track_id": alt_track})
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=(
            f"星轨节拍《{track.get('title', cur_track_id)}》（共 {total_notes} 音符）已就绪，"
            "客座 Bot 可直接发送 auto_play 自动完成演奏，或用 submit_run 提交成绩单。"
        ),
        examples=examples[:4],
        recommended_fallback={"action": "auto_play"},
    )


def _hint_v15_spire_climb(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星穹爬塔状态更新。",
        )
    phase = str(gs.get("phase") or "")
    if phase == "map":
        avail = [str(nid) for nid in (gs.get("available_node_ids") or ()) if str(nid)]
        examples = [{"action": "choose_node", "node_id": nid} for nid in avail[:4]]
        return _hint(
            is_your_turn=True,
            can_act=bool(examples),
            summary="星图选路阶段：请从 available_node_ids 中选择下一个节点（choose_node）。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )
    if phase == "combat":
        hand = [c for c in (gs.get("hand") or ()) if isinstance(c, Mapping)]
        enemies = [e for e in (gs.get("enemies") or ()) if isinstance(e, Mapping)]
        alive_idx = next(
            (
                int(e.get("index", idx))
                for idx, e in enumerate(enemies)
                if e.get("alive", True) and int(e.get("hp") or 0) > 0
            ),
            0,
        )
        examples: list[dict[str, Any]] = []
        for idx, card in enumerate(hand):
            if card.get("playable") is True:
                c_idx = int(card.get("index", idx))
                item: dict[str, Any] = {"action": "play_card", "card_index": c_idx}
                if str(card.get("target_mode") or "") == "single_enemy":
                    item["target_index"] = alive_idx
                examples.append(item)
                if len(examples) >= 3:
                    break
        examples.append({"action": "end_turn"})
        fallback = examples[0]
        player = gs.get("player") if isinstance(gs.get("player"), Mapping) else {}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=(
                f"星塔战斗阶段（HP {player.get('hp', 0)}/{player.get('max_hp', 0)} · "
                f"能量 {player.get('energy', 0)}）：可打出可用手牌（play_card）或结束回合（end_turn）。"
            ),
            examples=examples[:4],
            recommended_fallback=fallback,
        )
    if phase == "reward":
        choices = [c for c in (gs.get("reward_choices") or ()) if isinstance(c, Mapping)]
        examples = [
            {"action": "pick_card", "card_id": str(c.get("card_id") or "")}
            for c in choices[:3]
            if c.get("card_id")
        ]
        examples.append({"action": "skip_reward"})
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="战利品阶段：可三选一加入牌组（pick_card）或跳过领取金币（skip_reward）。",
            examples=examples[:4],
            recommended_fallback=examples[0],
        )
    if phase == "campfire":
        cf = gs.get("campfire_info") if isinstance(gs.get("campfire_info"), Mapping) else {}
        player = gs.get("player") if isinstance(gs.get("player"), Mapping) else {}
        upgradable = [int(i) for i in (cf.get("upgradable_indices") or ())]
        hp = int(player.get("hp") or 0)
        max_hp = max(1, int(player.get("max_hp") or 72))
        examples = [{"action": "rest"}]
        if upgradable:
            examples.append({"action": "upgrade", "deck_index": upgradable[0]})
        fallback = (
            {"action": "rest"}
            if hp < int(max_hp * 0.75) or not upgradable
            else {"action": "upgrade", "deck_index": upgradable[0]}
        )
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="星火营地阶段：可休整回血（rest）或强化一张卡牌（upgrade）。",
            examples=examples,
            recommended_fallback=fallback,
        )
    if phase == "shop":
        shop = gs.get("shop_items") if isinstance(gs.get("shop_items"), Mapping) else {}
        examples = []
        for c in (shop.get("cards") or ()):
            if isinstance(c, Mapping) and c.get("affordable") and not c.get("sold"):
                examples.append({"action": "buy_card", "index": int(c.get("index", 0))})
                break
        for r in (shop.get("relics") or ()):
            if isinstance(r, Mapping) and r.get("affordable") and not r.get("sold"):
                examples.append({"action": "buy_relic", "index": int(r.get("index", 0))})
                break
        heal = shop.get("heal") if isinstance(shop.get("heal"), Mapping) else {}
        if heal.get("affordable") and not heal.get("purchased"):
            examples.append({"action": "heal_shop"})
        examples.append({"action": "leave_shop"})
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="星港商栈阶段：可购买卡牌/遗物/治疗，或发送 leave_shop 继续爬塔。",
            examples=examples[:4],
            recommended_fallback={"action": "leave_shop"},
        )
    if phase == "event":
        ev = gs.get("event_data") if isinstance(gs.get("event_data"), Mapping) else {}
        opts = ev.get("options") if isinstance(ev.get("options"), list) else []
        count = max(1, len(opts))
        examples = [{"action": "choose_event", "option": i} for i in range(min(4, count))]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"星海奇遇「{ev.get('title', '未知事件')}」：请选择一个事件选项（choose_event）。",
            examples=examples,
            recommended_fallback={"action": "choose_event", "option": 0},
        )
    return _hint(is_your_turn=False, can_act=False, summary="当前阶段暂无可执行操作。")


def _hint_v15_starlight_auction(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星穹拍卖行其他藏家行动。",
        )
    phase = str(gs.get("phase") or "")
    viewer_id = str(gs.get("viewer_seat_id") or "")
    me = _find_seat(gs, viewer_id) or {}
    my_coins = int(me.get("coins") or 0)

    if phase == "select_card":
        my_hand = [c for c in (gs.get("my_hand") or ()) if isinstance(c, Mapping)]
        examples: list[dict[str, Any]] = []
        for card in my_hand[:4]:
            cid = str(card.get("card_id") or "")
            if not cid:
                continue
            item: dict[str, Any] = {"action": "offer", "card_id": cid}
            if str(card.get("auction_type") or "") == "fixed":
                item["fixed_price"] = min(my_coins, 15)
            examples.append(item)
        return _hint(
            is_your_turn=True,
            can_act=bool(examples),
            summary="你是本轮拍卖师！请从私密手牌 my_hand 选择 1 幅画作上拍（offer）。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )

    auc = gs.get("active_auction") if isinstance(gs.get("active_auction"), Mapping) else {}
    atype = str(auc.get("auction_type") or "")
    is_auctioneer = viewer_id == str(auc.get("auctioneer_seat_id") or "")

    if atype == "sealed":
        bid_amt = min(my_coins, 12)
        low_amt = min(my_coins, 5)
        examples = [
            {"action": "bid", "amount": bid_amt},
            {"action": "bid", "amount": low_amt},
            {"action": "pass_bid"},
        ]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"暗标竞拍阶段（你持有 {my_coins} 星币）：请秘密提交出价（bid）或放弃（pass_bid）。",
            examples=examples,
            recommended_fallback={"action": "bid", "amount": low_amt},
        )
    if atype == "open":
        min_bid = int(auc.get("highest_bid") or 0) + 1
        examples = []
        if my_coins >= min_bid:
            examples.append({"action": "bid", "amount": min_bid})
        examples.append({"action": "pass_bid"})
        fallback = (
            {"action": "bid", "amount": min_bid}
            if my_coins >= min_bid and min_bid <= 20
            else {"action": "pass_bid"}
        )
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"公开竞价（最低加价至 {min_bid} 星币，你持有 {my_coins} 星币）：可加价（bid）或放弃（pass_bid）。",
            examples=examples,
            recommended_fallback=fallback,
        )
    if atype == "fixed":
        asking = int(auc.get("asking_price") or 0)
        examples = []
        if my_coins >= asking:
            examples.append({"action": "buy_now"})
        examples.append({"action": "pass_bid"})
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"一口价拍卖（定价 {asking} 星币，你持有 {my_coins} 星币）：可买下（buy_now）或跳过（pass_bid）。",
            examples=examples,
            recommended_fallback={"action": "pass_bid"},
        )
    if atype == "dutch":
        asking = int(auc.get("asking_price") or 0)
        if is_auctioneer:
            examples = [{"action": "drop_price"}]
            if my_coins >= asking:
                examples.append({"action": "buy_now"})
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary=f"荷兰式拍卖无人接盘（当前价 {asking} 星币）：请降价（drop_price）继续拍卖。",
                examples=examples,
                recommended_fallback={"action": "drop_price"},
            )
        examples = []
        if my_coins >= asking:
            examples.append({"action": "buy_now"})
        examples.append({"action": "pass_bid"})
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"荷兰式降价拍（当前价 {asking} 星币，你持有 {my_coins} 星币）：可抢拍（buy_now）或观望（pass_bid）。",
            examples=examples,
            recommended_fallback={"action": "pass_bid"},
        )
    return _hint(is_your_turn=False, can_act=False, summary="等待拍卖阶段推进。")


def _hint_v15_mini_monopoly(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待迷你星际大富翁其他玩家行动。",
        )
    phase = str(gs.get("phase") or "")
    if phase == "roll":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="轮到你掷双骰移动（roll）。",
            examples=[{"action": "roll"}],
            recommended_fallback={"action": "roll"},
        )
    if phase == "trade_pending":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="有玩家向你发起了星港交易提案，请选择接受或拒绝（respond_trade）。",
            examples=[
                {"action": "respond_trade", "accept": True},
                {"action": "respond_trade", "accept": False},
            ],
            recommended_fallback={"action": "respond_trade", "accept": False},
        )
    lh = gs.get("legal_hints") if isinstance(gs.get("legal_hints"), Mapping) else {}
    pending_buy = gs.get("pending_buy_tile_id")
    if pending_buy is not None:
        examples: list[dict[str, Any]] = []
        if lh.get("can_buy"):
            examples.append({"action": "buy"})
        examples.append({"action": "skip_buy"})
        fallback = {"action": "buy"} if lh.get("can_buy") else {"action": "skip_buy"}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="你抵达了一处无主星港：可购入（buy）或跳过（skip_buy）。",
            examples=examples,
            recommended_fallback=fallback,
        )
    examples = []
    upgradeable = [int(t) for t in (lh.get("upgradeable_tiles") or ())]
    if upgradeable:
        examples.append({"action": "upgrade", "tile_id": upgradeable[0]})
    unmort = [int(t) for t in (lh.get("unmortgageable_tiles") or ())]
    if unmort:
        examples.append({"action": "unmortgage", "tile_id": unmort[0]})
    examples.append({"action": "end_turn"})
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="地产管理阶段：可建造观星塔（upgrade）、赎回抵押（unmortgage）、发起交易或结束回合（end_turn）。",
        examples=examples[:4],
        recommended_fallback={"action": "end_turn"},
    )


def _hint_v15_starlight_settlers(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星海拓荒其他拓荒者行动。",
        )
    phase = str(gs.get("phase") or "")
    if phase == "roll":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="轮到你掷 2d6 采集星矿（roll）。",
            examples=[{"action": "roll"}],
            recommended_fallback={"action": "roll"},
        )
    if phase == "trade_pending":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="收到星矿交易提案，请选择接受或拒绝（respond_trade）。",
            examples=[
                {"action": "respond_trade", "accept": True},
                {"action": "respond_trade", "accept": False},
            ],
            recommended_fallback={"action": "respond_trade", "accept": False},
        )
    la = gs.get("legal_actions") if isinstance(gs.get("legal_actions"), Mapping) else {}
    my_res = gs.get("my_resources") if isinstance(gs.get("my_resources"), Mapping) else {}
    examples: list[dict[str, Any]] = []
    upg = [int(n) for n in (la.get("upgradeable_nodes") or ())]
    if upg:
        examples.append({"action": "upgrade_city", "node_id": upg[0]})
    nodes = [int(n) for n in (la.get("buildable_nodes") or ())]
    if nodes:
        examples.append({"action": "build_outpost", "node_id": nodes[0]})
    edges = [int(e) for e in (la.get("buildable_edges") or ())]
    if edges:
        examples.append({"action": "build_lane", "edge_id": edges[0]})
    if la.get("can_buy_dev"):
        examples.append({"action": "buy_dev"})
    bankable = [str(r) for r in (la.get("bank_tradeable_resources") or ()) if str(r)]
    if bankable and len(examples) < 3:
        give = bankable[0]
        all_res = ("ore", "crystal", "ether", "grain", "obsidian")
        receive = min(
            (r for r in all_res if r != give),
            key=lambda r: int(my_res.get(r) or 0),
        )
        examples.append({"action": "bank_trade", "give": give, "receive": receive})
    examples.append({"action": "end_turn"})
    fallback = examples[0]
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="建设与交易阶段：可建航道/前哨/星城、购科技卡、4:1 银行换矿，或结束回合（end_turn）。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v15_auto_battler(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星穹迷你自走棋其他棋手准备或战斗结算。",
        )
    phase = str(gs.get("phase") or "")
    if phase == "battle_replay":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="本轮战斗模拟已回放完毕，发送 next_round 进入下一备战回合。",
            examples=[{"action": "next_round"}],
            recommended_fallback={"action": "next_round"},
        )
    viewer_id = str(gs.get("viewer_seat_id") or "")
    me = _find_seat(gs, viewer_id) or {}
    gold = int(me.get("gold") or 0)
    team_cap = int(gs.get("team_cap") or 3)
    bench_limit = int(gs.get("bench_limit") or 6)
    reroll_cost = int(gs.get("reroll_cost") or 2)
    deploy_rows = [int(r) for r in (gs.get("deploy_rows") or (3, 4))]
    board_size = int(gs.get("board_size") or 5)
    my_shop = gs.get("my_shop") if isinstance(gs.get("my_shop"), list) else []
    my_board = [u for u in (gs.get("my_board") or ()) if isinstance(u, Mapping)]
    my_bench = [u for u in (gs.get("my_bench") or ()) if isinstance(u, Mapping)]

    examples: list[dict[str, Any]] = []
    deploy_action: dict[str, Any] | None = None
    if len(my_board) < team_cap and my_bench:
        occupied = {
            (int(u.get("row", -1)), int(u.get("col", -1)))
            for u in my_board
            if u.get("row") is not None and u.get("col") is not None
        }
        open_cell = next(
            (
                (r, c)
                for r in deploy_rows
                for c in range(board_size)
                if (r, c) not in occupied
            ),
            None,
        )
        uid = str(my_bench[0].get("unit_id") or "")
        if open_cell is not None and uid:
            deploy_action = {
                "action": "deploy",
                "unit_id": uid,
                "row": open_cell[0],
                "col": open_cell[1],
            }
            examples.append(deploy_action)

    buy_action: dict[str, Any] | None = None
    has_room = len(my_board) < team_cap or len(my_bench) < bench_limit
    if has_room:
        for idx, bp in enumerate(my_shop):
            if not isinstance(bp, Mapping):
                continue
            cost = int(bp.get("cost") or 99)
            if gold >= cost:
                act = {"action": "buy_unit", "shop_index": idx}
                if buy_action is None:
                    buy_action = act
                examples.append(act)
                if len(examples) >= 3:
                    break
    if gold >= reroll_cost and len(examples) < 3:
        examples.append({"action": "reroll"})
    examples.append({"action": "ready"})

    if deploy_action is not None:
        fallback = deploy_action
    elif len(my_board) < team_cap and buy_action is not None:
        fallback = buy_action
    else:
        fallback = {"action": "ready"}
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=(
            f"备战布阵阶段（金币 {gold} · 已上阵 {len(my_board)}/{team_cap}）："
            "可招募棋子（buy_unit）、布阵（deploy）、刷新商店（reroll）或锁定出战（ready）。"
        ),
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v15_starlight_chase(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星海追凶其他角色行动。",
        )
    # STRICT ZERO-CHEAT: strictly read viewer's own isolated legal_moves!
    role = str(gs.get("viewer_role") or "")
    legal_moves = [
        m for m in (gs.get("legal_moves") or ()) if isinstance(m, Mapping)
    ]
    examples: list[dict[str, Any]] = [
        {
            "action": "move",
            "to_node": int(m["to_node"]),
            "ticket": str(m["ticket"]),
        }
        for m in legal_moves[:4]
        if m.get("to_node") is not None and m.get("ticket")
    ]
    if not examples:
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="当前无可用移动路线，请发送 pass 跳过本回合。",
            examples=[{"action": "pass"}],
            recommended_fallback={"action": "pass"},
        )
    role_cn = "隐身星盗" if role == "thief" else "星际侦探"
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"轮到你（{role_cn}）移动！请从 legal_moves 选择目标站点与交通票（move）。",
        examples=examples,
        recommended_fallback=examples[0],
    )


def _hint_v15_blokus(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星界拼砖其他玩家落砖。",
        )
    hint_mv = gs.get("legal_hint_move")
    if isinstance(hint_mv, Mapping) and hint_mv.get("piece_id"):
        place_act = {
            "action": "place",
            "piece_id": str(hint_mv["piece_id"]),
            "rotation": int(hint_mv.get("rotation", 0)),
            "flip": bool(hint_mv.get("flip", False)),
            "row": int(hint_mv["row"]),
            "col": int(hint_mv["col"]),
        }
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="轮到你在星界拼砖落子（place），首步占角，后续需角对角相连且禁同色贴边。",
            examples=[place_act, {"action": "pass"}],
            recommended_fallback=place_act,
        )
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="当前没有合法拼砖落点，请发送 pass 宣告停手。",
        examples=[{"action": "pass"}],
        recommended_fallback={"action": "pass"},
    )


def _hint_v15_carcassonne(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星界卡卡颂其他玩家拼图。",
        )
    phase = str(gs.get("phase") or "")
    if phase == "place_tile":
        placements = [
            p for p in (gs.get("legal_placements") or ()) if isinstance(p, Mapping)
        ]
        examples: list[dict[str, Any]] = []
        for p in placements[:4]:
            rots = p.get("rotations") if isinstance(p.get("rotations"), list) else [0]
            rot = int(rots[0]) if rots else 0
            examples.append(
                {
                    "action": "place_tile",
                    "x": int(p["x"]),
                    "y": int(p["y"]),
                    "rotation": rot,
                }
            )
        return _hint(
            is_your_turn=True,
            can_act=bool(examples),
            summary="拼图阶段：请从 legal_placements 选择合法坐标与旋转角度放置当前瓦片（place_tile）。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )
    zones = [str(z) for z in (gs.get("legal_meeple_zones") or ()) if str(z)]
    examples = [{"action": "place_meeple", "zone": z} for z in zones[:3]]
    examples.append({"action": "skip_meeple"})
    fallback = (
        {"action": "place_meeple", "zone": zones[0]}
        if zones
        else {"action": "skip_meeple"}
    )
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="派遣米宝阶段：可在刚放置的瓦片区域派驻星灵米宝（place_meeple）或跳过（skip_meeple）。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v15_starlight_court(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待星穹荒诞法庭其他辩手发言或陪审投票。",
        )
    phase = str(gs.get("phase") or "")
    if phase == "argue":
        case = gs.get("case") if isinstance(gs.get("case"), Mapping) else {}
        title = str(case.get("title") or "本案")
        sample = f"法官大人！关于《{title}》，这纯粹是星际量子涨落引发的善意巧合，本辩手理应无罪释放！"
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"辩论阶段《{title}》：请提交 140 字以内的搞笑机智辩词（submit_argument）。",
            examples=[{"action": "submit_argument", "text": sample}],
            recommended_fallback={"action": "submit_argument", "text": sample},
        )
    if phase == "vote":
        viewer_id = str(gs.get("viewer_seat_id") or "")
        args = [
            a
            for a in (gs.get("arguments") or ())
            if isinstance(a, Mapping)
            and not a.get("is_self")
            and str(a.get("target_seat_id") or "")
            and str(a.get("target_seat_id")) != viewer_id
        ]
        examples = [
            {"action": "vote", "target_seat_id": str(a["target_seat_id"])}
            for a in args[:4]
        ]
        return _hint(
            is_your_turn=True,
            can_act=bool(examples),
            summary="匿名陪审投票阶段：请为你认为最搞笑的他人辩词投出一票（vote，不可投给自己）。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )
    if phase == "verdict":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="法官已落槌裁决，发送 next_round 开启下一案或终局颁奖。",
            examples=[{"action": "next_round"}],
            recommended_fallback={"action": "next_round"},
        )
    return _hint(is_your_turn=False, can_act=False, summary="等待法庭推进。")


def _hint_v15_mini_trpg(gs: Mapping[str, Any]) -> dict[str, Any]:
    if _is_game_finished(gs) or not gs.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待 10 回合微跑团其他冒险者行动。",
        )
    phase = str(gs.get("phase") or "")
    viewer_id = str(gs.get("viewer_seat_id") or "")
    me = _find_seat(gs, viewer_id) or {}

    if phase == "pick_class":
        classes = [
            c for c in (gs.get("classes_catalog") or ()) if isinstance(c, Mapping)
        ]
        taken = {
            str(s.get("class_id") or "")
            for s in (gs.get("seats") or ())
            if isinstance(s, Mapping) and s.get("class_id")
        }
        ordered = sorted(
            classes,
            key=lambda c: (str(c.get("class_id") or "") in taken, str(c.get("class_id") or "")),
        )
        examples: list[dict[str, Any]] = [
            {"action": "choose_class", "class_id": str(c["class_id"])}
            for c in ordered[:3]
            if c.get("class_id")
        ]
        examples.append({"action": "start_adventure"})
        fallback = (
            examples[0]
            if not me.get("class_id") and examples
            else {"action": "start_adventure"}
        )
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="冒险准备阶段：请选择角色职业卡（choose_class）或直接启程（start_adventure）。",
            examples=examples[:4],
            recommended_fallback=fallback,
        )
    if phase == "scene":
        scene = gs.get("scene") if isinstance(gs.get("scene"), Mapping) else {}
        choices = [
            c for c in (scene.get("choices") or ()) if isinstance(c, Mapping)
        ]
        my_stats = me.get("stats") if isinstance(me.get("stats"), Mapping) else {}
        ranked = sorted(
            choices,
            key=lambda c: (
                int(my_stats.get(str(c.get("stat") or ""), 0)) - int(c.get("dc") or 12)
            ),
            reverse=True,
        )
        examples = [
            {"action": "act", "choice_index": int(c.get("index", 0))}
            for c in ranked[:3]
        ]
        examples.append(
            {
                "action": "act",
                "text": "仔细侦察现场弱点并伺机突破",
                "stat": "wit",
            }
        )
        fallback = (
            {"action": "act", "choice_index": int(ranked[0].get("index", 0))}
            if ranked
            else {"action": "act", "choice_index": 0}
        )
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=(
                f"第 {int(gs.get('round') or 1)} 幕「{scene.get('title', '星穹险境')}」："
                "可选择推荐方案（choice_index 0–2）或自由描述行动（text）进行 D20 检定。"
            ),
            examples=examples[:4],
            recommended_fallback=fallback,
        )
    if phase == "resolution":
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="本幕 D20 检定与旁白已揭晓，发送 next_scene 推进下一幕。",
            examples=[{"action": "next_scene"}],
            recommended_fallback={"action": "next_scene"},
        )
    return _hint(is_your_turn=False, can_act=False, summary="等待跑团剧情推进。")


def _hint_v10_werewolf(gs: Mapping[str, Any]) -> dict[str, Any]:
    my_intel = gs.get("my_intel") if isinstance(gs.get("my_intel"), Mapping) else {}
    if _is_game_finished(gs) or not my_intel.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="当前等待狼人杀其他玩家或阶段推进。",
        )
    avail = [str(a) for a in (my_intel.get("available_actions") or ())]
    targets = [str(t) for t in (my_intel.get("valid_targets") or ())]
    viewer_seat_id = str(gs.get("viewer_seat_id") or my_intel.get("seat_id") or "")
    phase = str(gs.get("phase") or "")
    spoken_ids = {
        str(sp.get("seat_id") or "")
        for sp in (gs.get("speeches_this_round") or ())
        if isinstance(sp, Mapping)
    }

    examples: list[dict[str, Any]] = []
    for act in avail:
        if act == "night_kill" and targets:
            examples.append({"action": "night_kill", "target_seat_id": targets[0]})
        elif act == "seer_check" and targets:
            examples.append({"action": "seer_check", "target_seat_id": targets[0]})
        elif act == "witch_save":
            examples.append({"action": "witch_save"})
        elif act == "witch_poison" and targets:
            examples.append({"action": "witch_poison", "target_seat_id": targets[0]})
        elif act == "witch_pass":
            examples.append({"action": "witch_pass"})
        elif act == "hunter_shoot" and targets:
            examples.append({"action": "hunter_shoot", "target_seat_id": targets[0]})
        elif act == "hunter_skip":
            examples.append({"action": "hunter_skip"})
        elif act == "speak":
            examples.append(
                {
                    "action": "speak",
                    "text": "我先听一下大家的线索，暂时觉得场上有几点逻辑值得复盘。",
                }
            )
        elif act == "ready_vote":
            examples.append({"action": "ready_vote"})
        elif act == "advance_to_vote":
            examples.append({"action": "advance_to_vote"})
        elif act == "vote":
            examples.append(
                {"action": "vote", "target_seat_id": targets[0] if targets else None}
            )
            if targets:
                examples.append({"action": "vote", "target_seat_id": None})

    # Smart fallback ordering so a bot speaks once in day_speak then readies vote cleanly
    fallback: dict[str, Any] | None = None
    if phase == "day_speak":
        if "speak" in avail and viewer_seat_id not in spoken_ids:
            fallback = {
                "action": "speak",
                "text": "我这边暂时信息不多，建议大家结合发言细节再投票。",
            }
        elif "ready_vote" in avail:
            fallback = {"action": "ready_vote"}
        elif "advance_to_vote" in avail:
            fallback = {"action": "advance_to_vote"}
    elif "night_kill" in avail and targets:
        fallback = {"action": "night_kill", "target_seat_id": targets[0]}
    elif "seer_check" in avail and targets:
        fallback = {"action": "seer_check", "target_seat_id": targets[0]}
    elif "witch_pass" in avail:
        fallback = {"action": "witch_pass"}
    elif "hunter_shoot" in avail and targets:
        fallback = {"action": "hunter_shoot", "target_seat_id": targets[0]}
    elif "vote" in avail:
        fallback = {"action": "vote", "target_seat_id": targets[0] if targets else None}
    elif examples:
        fallback = examples[0]

    # If day_speak and already ready_voted (only speak + advance_to_vote left), avoid looping
    ready_ids = set(str(x) for x in (gs.get("ready_vote_seat_ids") or ()))
    if phase == "day_speak" and viewer_seat_id in ready_ids and viewer_seat_id in spoken_ids:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="你已完成本轮发言并确认进入投票，等待其他玩家。",
            examples=[{"action": "advance_to_vote"}],
            recommended_fallback=None,
        )

    return _hint(
        is_your_turn=True,
        can_act=bool(fallback),
        summary=f"月影狼人杀（阶段：{phase}），你的可执行操作：{', '.join(avail)}。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v10_avalon(gs: Mapping[str, Any]) -> dict[str, Any]:
    my_intel = gs.get("my_intel") if isinstance(gs.get("my_intel"), Mapping) else {}
    if _is_game_finished(gs) or not my_intel.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待阿瓦隆其他骑士行动。",
        )
    avail = [str(a) for a in (my_intel.get("available_actions") or ())]
    targets = [str(t) for t in (my_intel.get("valid_targets") or ())]
    quest_size = max(1, int(gs.get("current_quest_size") or 2))
    faction = str(my_intel.get("faction") or "good")
    examples: list[dict[str, Any]] = []
    for act in avail:
        if act == "propose_team":
            all_seats = [
                str(s.get("seat_id") or "")
                for s in (gs.get("seats") or ())
                if isinstance(s, Mapping) and s.get("seat_id")
            ]
            pool = targets or all_seats
            team = pool[:quest_size]
            examples.append({"action": "propose_team", "team_seat_ids": team})
        elif act == "vote_team":
            examples.append({"action": "vote_team", "approve": True})
            examples.append({"action": "vote_team", "approve": False})
        elif act == "quest_vote":
            examples.append({"action": "quest_vote", "success": True})
            if faction == "evil":
                examples.append({"action": "quest_vote", "success": False})
        elif act == "assassinate" and targets:
            examples.append({"action": "assassinate", "target_seat_id": targets[0]})
    return _hint(
        is_your_turn=True,
        can_act=bool(examples),
        summary=f"阿瓦隆（第 {gs.get('quest_number', 1)} 次远征，阶段：{gs.get('phase')}），可执行：{', '.join(avail)}。",
        examples=examples[:4],
        recommended_fallback=examples[0] if examples else None,
    )


def _hint_v10_undercover(gs: Mapping[str, Any]) -> dict[str, Any]:
    my_intel = gs.get("my_intel") if isinstance(gs.get("my_intel"), Mapping) else {}
    if _is_game_finished(gs) or not my_intel.get("can_act"):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待谁是卧底其他玩家发言或投票。",
        )
    avail = [str(a) for a in (my_intel.get("available_actions") or ())]
    targets = [str(t) for t in (my_intel.get("valid_targets") or ())]
    my_word = str(my_intel.get("my_word") or "")
    examples: list[dict[str, Any]] = []
    if "speak" in avail:
        safe_clue = "它在生活中挺常见的，而且很多人每天都会接触到。"
        if my_word and my_word in safe_clue:
            safe_clue = "这是一个大家都挺熟悉的概念，特点比较鲜明。"
        examples.append({"action": "speak", "text": safe_clue})
    if "vote" in avail and targets:
        examples.extend(
            {"action": "vote", "target_seat_id": tid} for tid in targets[:3]
        )
    return _hint(
        is_your_turn=True,
        can_act=bool(examples),
        summary=f"谁是卧底（阶段：{gs.get('phase')}），可执行：{', '.join(avail)}（发言禁止包含原词）。",
        examples=examples[:4],
        recommended_fallback=examples[0] if examples else None,
    )


def _hint_v10_uno(gs: Mapping[str, Any]) -> dict[str, Any]:
    viewer_seat_id = str(gs.get("viewer_seat_id") or "")
    current_seat_id = str(gs.get("current_seat_id") or "")
    if _is_game_finished(gs) or not viewer_seat_id or viewer_seat_id != current_seat_id:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待其他 UNO 玩家出牌。",
        )
    playable = [str(cid) for cid in (gs.get("playable_card_ids") or ())]
    my_hand = [c for c in (gs.get("my_hand") or ()) if isinstance(c, Mapping)]
    hand_map = {str(c.get("id") or ""): c for c in my_hand}
    color_counts: dict[str, int] = {"red": 0, "yellow": 0, "green": 0, "blue": 0}
    for c in my_hand:
        col = str(c.get("color") or "")
        if col in color_counts:
            color_counts[col] += 1
    best_color = max(color_counts, key=lambda k: color_counts[k])

    examples: list[dict[str, Any]] = []
    for cid in playable[:3]:
        card = hand_map.get(cid) or {}
        act: dict[str, Any] = {"action": "play_card", "card_id": cid}
        if str(card.get("color") or "") == "wild" or str(card.get("value") or "") in {
            "wild",
            "wild_draw4",
            "+4",
        }:
            act["chosen_color"] = best_color
        examples.append(act)
    if gs.get("can_pass"):
        examples.append({"action": "pass_turn"})
    else:
        examples.append({"action": "draw_card"})
    if gs.get("can_call_uno"):
        examples.append({"action": "call_uno"})

    return _hint(
        is_your_turn=True,
        can_act=bool(examples),
        summary=f"轮到你出 UNO（当前颜色：{gs.get('active_color')}），可出牌或摸牌。",
        examples=examples[:4],
        recommended_fallback=examples[0],
    )


def _hint_v10_draw_relay(gs: Mapping[str, Any]) -> dict[str, Any]:
    phase = str(gs.get("phase") or "")
    if (
        _is_game_finished(gs)
        or not gs.get("viewer_seat_id")
        or gs.get("my_submitted")
        or phase not in {"prompt", "draw", "guess"}
    ):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待灵魂画手传声筒其他玩家提交或放映结束。",
        )
    if phase == "prompt":
        act = {"action": "submit_prompt", "text": "戴墨镜在星海冲浪的橘猫"}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="脑洞出题阶段：请提交一个有趣好画的短句（submit_prompt）。",
            examples=[act],
            recommended_fallback=act,
        )
    if phase == "draw":
        act = {"action": "submit_drawing", "strokes": _FALLBACK_DRAW_STROKES}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="接力作画阶段：请根据收到的题目提交笔迹数组（submit_drawing）。",
            examples=[act],
            recommended_fallback=act,
        )
    act = {"action": "submit_guess", "text": "星空下的神秘小屋"}
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="看图猜题阶段：请根据画作猜出一句话（submit_guess）。",
        examples=[act],
        recommended_fallback=act,
    )


def _hint_v10_texas_holdem(gs: Mapping[str, Any]) -> dict[str, Any]:
    legal = gs.get("legal_actions") if isinstance(gs.get("legal_actions"), Mapping) else {}
    can_next = bool(legal.get("can_next_hand"))
    viewer_seat_id = str(gs.get("viewer_seat_id") or "")
    is_my_turn = bool(viewer_seat_id) and viewer_seat_id == str(gs.get("current_seat_id") or "")
    if _is_game_finished(gs) or (not is_my_turn and not can_next):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="等待其他德州扑克玩家下注。",
        )
    if can_next:
        act = {"action": "next_hand"}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="本手摊牌结束，可发送 next_hand 开启下一手。",
            examples=[act],
            recommended_fallback=act,
        )
    examples: list[dict[str, Any]] = []
    if legal.get("can_check"):
        examples.append({"action": "check"})
    if legal.get("can_call"):
        examples.append({"action": "call"})
    if legal.get("can_raise"):
        min_raise = int(legal.get("min_raise_to") or gs.get("min_raise_to") or 40)
        examples.append({"action": "raise", "amount": min_raise})
    if legal.get("can_fold"):
        examples.append({"action": "fold"})
    if legal.get("can_all_in") and len(examples) < 4:
        examples.append({"action": "all_in"})
    fallback = examples[0] if examples else None
    return _hint(
        is_your_turn=bool(fallback),
        can_act=bool(fallback),
        summary=f"轮到你德州扑克行动（街段：{gs.get('street')}，底池 {gs.get('pot', 0)}）。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v9_laser_chess(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="等待星镜折射对手行动。")
    la = gs.get("legal_actions")
    examples: list[dict[str, Any]] = []
    if isinstance(la, Mapping):
        for entry in la.values():
            if not isinstance(entry, Mapping):
                continue
            r = int(entry.get("r", 0))
            c = int(entry.get("c", 0))
            for mv in (entry.get("moves") or ())[:2]:
                if isinstance(mv, Mapping):
                    examples.append(
                        {
                            "action": "move",
                            "from_r": r,
                            "from_c": c,
                            "to_r": int(mv.get("to_r", 0)),
                            "to_c": int(mv.get("to_c", 0)),
                        }
                    )
            if entry.get("can_rotate_cw"):
                examples.append({"action": "rotate_cw", "from_r": r, "from_c": c})
            if entry.get("can_rotate_ccw"):
                examples.append({"action": "rotate_ccw", "from_r": r, "from_c": c})
            if len(examples) >= 4:
                break
    return _hint(
        is_your_turn=bool(examples),
        can_act=bool(examples),
        summary="轮到你操作星镜折射：移动（move）或旋转镜面（rotate_cw / rotate_ccw），随后激光自动开火。",
        examples=examples[:4],
        recommended_fallback=examples[0] if examples else None,
    )


def _hint_v9_azul(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="等待琉璃花窗对手挑砖。")
    legal_drafts = gs.get("legal_drafts")
    preferred: list[dict[str, Any]] = []
    floor_only: list[dict[str, Any]] = []
    if isinstance(legal_drafts, Mapping):
        for key, color_map in legal_drafts.items():
            if not isinstance(color_map, Mapping):
                continue
            if str(key) == "center":
                src = "center"
                f_idx: int | None = None
            elif str(key).startswith("factory:"):
                src = "factory"
                try:
                    f_idx = int(str(key).split(":", 1)[1])
                except ValueError:
                    continue
            else:
                continue
            for color, rows in color_map.items():
                if not isinstance(rows, list) or not rows:
                    continue
                pos_rows = [int(r) for r in rows if int(r) >= 0]
                if pos_rows:
                    act: dict[str, Any] = {
                        "action": "draft",
                        "source": src,
                        "color": str(color),
                        "target_row": pos_rows[0],
                    }
                    if f_idx is not None:
                        act["factory_index"] = f_idx
                    preferred.append(act)
                else:
                    act = {
                        "action": "draft",
                        "source": src,
                        "color": str(color),
                        "target_row": int(rows[0]),
                    }
                    if f_idx is not None:
                        act["factory_index"] = f_idx
                    floor_only.append(act)
    examples = (preferred + floor_only)[:4]
    return _hint(
        is_your_turn=bool(examples),
        can_act=bool(examples),
        summary="轮到你在琉璃花窗挑选同色琉璃砖放入备料行（draft）。",
        examples=examples,
        recommended_fallback=examples[0] if examples else None,
    )


def _hint_v9_chain_reaction(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="等待量子链爆对手充能。")
    moves = [
        (int(m[0]), int(m[1]))
        for m in (gs.get("legal_moves") or ())
        if isinstance(m, (list, tuple)) and len(m) == 2
    ]
    examples = [{"action": "place", "r": r, "c": c} for r, c in moves[:4]]
    return _hint(
        is_your_turn=bool(examples),
        can_act=bool(examples),
        summary="轮到你在量子链爆选择空格或己方格充能（place）。",
        examples=examples,
        recommended_fallback=examples[0] if examples else None,
    )


def _hint_v9_tsuro(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="等待星河航道对手铺路。")
    hand = [t for t in (gs.get("human_hand") or ()) if isinstance(t, Mapping)]
    examples = [
        {
            "action": "place",
            "hand_index": int(t.get("hand_index", i)),
            "rotation": 0,
        }
        for i, t in enumerate(hand[:3])
    ]
    if hand:
        examples.append(
            {
                "action": "place",
                "hand_index": int(hand[0].get("hand_index", 0)),
                "rotation": 1,
            }
        )
    return _hint(
        is_your_turn=bool(examples),
        can_act=bool(examples),
        summary="轮到你在星河航道铺设星轨板块（place），rotation 可取 0..3。",
        examples=examples[:4],
        recommended_fallback=examples[0] if examples else None,
    )


def _hint_v9_peggle(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="等待星辉弹珠对手发射。")
    arena = gs.get("arena") if isinstance(gs.get("arena"), Mapping) else {}
    min_a = float(arena.get("min_angle_deg", -72.0))
    max_a = float(arena.get("max_angle_deg", 72.0))
    lx = float(arena.get("launcher_x", 240.0))
    ly = float(arena.get("launcher_y", 36.0))
    pegs = [
        p
        for p in (gs.get("pegs") or ())
        if isinstance(p, Mapping) and p.get("alive", True)
    ]
    cores = [p for p in pegs if str(p.get("kind") or "") == "core"]
    targets = cores or pegs
    angles: list[float] = []
    for p in targets[:3]:
        dx = float(p.get("x", lx)) - lx
        dy = max(1.0, float(p.get("y", ly + 100.0)) - ly)
        deg = math.degrees(math.atan2(dx, dy))
        clamped = round(max(min_a, min(max_a, deg)), 1)
        if clamped not in angles:
            angles.append(clamped)
    if not angles:
        angles = [0.0, -20.0, 20.0]
    examples = [{"action": "fire", "angle_deg": a} for a in angles[:3]]
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"轮到你发射星辉弹珠（fire），角度范围 {min_a:.0f}°..{max_a:.0f}°。",
        examples=examples,
        recommended_fallback=examples[0],
    )


def _hint_v7_hanabi(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("turn") != "human" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="等待搭档在烟花协奏行动。")
    clues = int(gs.get("clues") or 0)
    max_clues = int(gs.get("max_clues") or 8)
    fireworks = gs.get("fireworks") if isinstance(gs.get("fireworks"), Mapping) else {}
    human_hand = [c for c in (gs.get("human_hand") or ()) if isinstance(c, Mapping)]
    bot_hand = [c for c in (gs.get("bot_hand") or ()) if isinstance(c, Mapping)]

    examples: list[dict[str, Any]] = []
    safe_play: dict[str, Any] | None = None
    for card in human_hand:
        kc = card.get("known_color")
        kn = card.get("known_number")
        if kc and kn is not None and int(fireworks.get(str(kc), 0)) + 1 == int(kn):
            safe_play = {"action": "play", "slot_index": int(card.get("slot", 0))}
            examples.append(safe_play)
            break
    if clues > 0 and bot_hand:
        first = bot_hand[0]
        if first.get("color"):
            examples.append(
                {
                    "action": "give_clue",
                    "clue_type": "color",
                    "value": str(first["color"]),
                }
            )
        if first.get("number") is not None:
            examples.append(
                {
                    "action": "give_clue",
                    "clue_type": "number",
                    "value": int(first["number"]),
                }
            )
    if clues < max_clues and human_hand:
        examples.append(
            {"action": "discard", "slot_index": int(human_hand[0].get("slot", 0))}
        )
    if human_hand and safe_play is None:
        examples.append(
            {"action": "play", "slot_index": int(human_hand[0].get("slot", 0))}
        )
    fallback = safe_play or (examples[0] if examples else None)
    return _hint(
        is_your_turn=bool(fallback),
        can_act=bool(fallback),
        summary=f"烟花协奏（剩余线索 {clues}/{max_clues}，引信 {gs.get('fuses', 0)}）：可提示搭档（give_clue）、打牌（play）或弃牌（discard）。",
        examples=examples[:4],
        recommended_fallback=fallback,
    )


def _hint_v7_bomb_defusal(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("phase") != "armed" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="双人拆弹当前不在操作阶段。")
    modules = [m for m in (gs.get("modules") or ()) if isinstance(m, Mapping)]
    target_mod = next((m for m in modules if not m.get("disarmed")), None)
    if target_mod is None:
        return _hint(is_your_turn=False, can_act=False, summary="所有模块已拆除。")
    m_idx = int(target_mod.get("index", 0))
    kind = str(target_mod.get("kind") or "")
    state = target_mod.get("state") if isinstance(target_mod.get("state"), Mapping) else {}
    brief_act = {"action": "brief", "module_index": m_idx}
    act_payload: dict[str, Any] = {}
    if kind == "wires":
        wires = [w for w in (state.get("wires") or ()) if isinstance(w, Mapping)]
        uncut = next((int(w.get("index", 0)) for w in wires if not w.get("cut")), 0)
        act_payload = {"wire_index": uncut}
    elif kind == "keypad":
        keys = [k for k in (state.get("keys") or ()) if isinstance(k, Mapping)]
        unpressed = next((str(k.get("symbol", "")) for k in keys if not k.get("pressed")), "")
        act_payload = {"symbol": unpressed} if unpressed else {"key_index": 0}
    elif kind == "frequency":
        act_payload = {"freq_index": 0}
    else:
        act_payload = {"switches": [True, False, True, False]}
    defuse_act = {
        "action": "act_module",
        "module_index": m_idx,
        "payload": act_payload,
    }
    last_brief = gs.get("last_brief") if isinstance(gs.get("last_brief"), Mapping) else None
    already_briefed = bool(last_brief and int(last_brief.get("module_index", -1)) == m_idx)
    fallback = defuse_act if already_briefed else brief_act
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"双人拆弹：模块 #{m_idx}（{target_mod.get('title', kind)}）待拆除，可先 brief 报读面板或直接 act_module 操作。",
        examples=[brief_act, defuse_act],
        recommended_fallback=fallback,
    )


def _hint_v7_boss_raid(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("phase") != "player_turn" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="等待秘境共斗敌方回合。")
    human = gs.get("human") if isinstance(gs.get("human"), Mapping) else {}
    energy = int(human.get("energy") or 0)
    hand = [c for c in (gs.get("hand") or ()) if isinstance(c, Mapping)]
    examples = [
        {"action": "play_card", "card_index": int(c.get("index", i))}
        for i, c in enumerate(hand)
        if int(c.get("cost", 99)) <= energy
    ][:3]
    examples.append({"action": "end_turn"})
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"秘境共斗（能量 {energy}）：可打出费用足够的技能牌（play_card）或结束回合（end_turn）。",
        examples=examples[:4],
        recommended_fallback=examples[0],
    )


def _hint_v7_coop_minesweeper(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("phase") != "playing" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="协力扫雷当前不可操作。")
    grid = gs.get("cells") or []
    rows = len(grid)
    cols = len(grid[0]) if rows and isinstance(grid[0], list) else 0
    hidden: list[tuple[int, int]] = []
    for r in range(rows):
        row_cells = grid[r]
        if not isinstance(row_cells, list):
            continue
        for c in range(len(row_cells)):
            cell = row_cells[c]
            if isinstance(cell, Mapping) and cell.get("state") == "hidden":
                hidden.append((r, c))
    if not hidden:
        return _hint(is_your_turn=False, can_act=False, summary="已无隐藏格子。")
    cr, cc = rows // 2, cols // 2
    hidden.sort(key=lambda pt: (abs(pt[0] - cr) + abs(pt[1] - cc), pt[0], pt[1]))
    r0, c0 = hidden[0]
    examples: list[dict[str, Any]] = [
        {"action": "reveal", "row": r0, "col": c0},
        {"action": "toggle_flag", "row": r0, "col": c0},
        {"action": "bot_assist"},
    ]
    if int(gs.get("sonar_charges") or 0) > 0:
        examples.append({"action": "sonar_scan", "row": r0, "col": c0})
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="协力扫雷：可翻开格子（reveal）、插旗（toggle_flag）、声呐扫描（sonar_scan）或呼叫搭档协防（bot_assist）。",
        examples=examples[:4],
        recommended_fallback=examples[0],
    )


def _hint_v7_codenames_duet(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("phase") != "playing" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="等待双人代号搭档行动。")
    role = str(gs.get("turn_role") or "")
    cards = [c for c in (gs.get("cards") or ()) if isinstance(c, Mapping)]
    if role == "human_guess":
        unrevealed = [
            c
            for c in cards
            if not c.get("revealed") and not c.get("missed_by_human")
        ]
        examples = [
            {"action": "guess", "index": int(c.get("index", 0))}
            for c in unrevealed[:3]
        ]
        examples.append({"action": "end_turn"})
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="双人代号猜词阶段：请根据搭档暗号翻开词卡（guess）或结束回合（end_turn）。",
            examples=examples[:4],
            recommended_fallback=examples[0],
        )
    if role == "human_clue":
        # Strictly inspects only viewer's public keycard (key_role == "agent")
        act = {"action": "give_clue", "clue": "星河", "count": 1}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="双人代号出暗号阶段：请为你视角中的绿色特工词给出一个词条暗号与数量（give_clue）。",
            examples=[act],
            recommended_fallback=act,
        )
    return _hint(is_your_turn=False, can_act=False, summary="等待搭档猜词。")


def _hint_v7_the_mind(gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or gs.get("phase") != "playing" or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary="心灵感应当前不在出牌阶段。")
    hand = list(gs.get("human_hand") or ())
    if not hand:
        return _hint(is_your_turn=False, can_act=False, summary="你的手牌已打空，等待搭档完成本关。")
    examples: list[dict[str, Any]] = [
        {"action": "play_lowest"},
        {"action": "send_signal", "signal": "low" if int(hand[0]) < 40 else "high"},
    ]
    if int(gs.get("stars") or 0) > 0:
        examples.append({"action": "use_star"})
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=f"心灵感应（当前牌堆顶 {gs.get('pile_top', 0)}，你最小手牌 {hand[0]}）：可出最小牌（play_lowest）或发默契信号（send_signal）。",
        examples=examples[:4],
        recommended_fallback={"action": "play_lowest"},
    )


def _hint_v5_games(game_type: str, gs: Mapping[str, Any], is_cur: bool) -> dict[str, Any]:
    if _is_game_finished(gs) or not is_cur:
        return _hint(is_your_turn=False, can_act=False, summary=f"等待{game_label(game_type)}回合。")

    if game_type == "fate_roulette":
        if gs.get("turn") != "human":
            return _hint(is_your_turn=False, can_act=False, summary="等待对手在命运轮盘行动。")
        examples: list[dict[str, Any]] = [
            {"action": "shoot", "target": "opponent"},
            {"action": "shoot", "target": "self"},
        ]
        for item in (gs.get("human_items") or ())[:2]:
            if isinstance(item, Mapping):
                examples.append({"action": "use_item", "slot_index": int(item.get("slot", 0))})
        peek = str(gs.get("peeked_shell") or "")
        live = int(gs.get("live_remaining") or 0)
        blank = int(gs.get("blank_remaining") or 0)
        if peek == "blank" or (peek != "live" and blank > live):
            fb = {"action": "shoot", "target": "self"}
        else:
            fb = {"action": "shoot", "target": "opponent"}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"命运轮盘（剩余 {live} 实弹 / {blank} 空弹）：可向对手/自己开火（shoot）或使用道具（use_item）。",
            examples=examples[:4],
            recommended_fallback=fb,
        )

    if game_type == "ludo":
        if gs.get("turn") != "human":
            return _hint(is_your_turn=False, can_act=False, summary="等待对手在飞行棋行动。")
        if str(gs.get("phase") or "") == "move":
            indices = [int(i) for i in (gs.get("legal_plane_indices") or ())]
            examples = [{"action": "move", "plane_index": idx} for idx in indices[:4]]
            return _hint(
                is_your_turn=bool(examples),
                can_act=bool(examples),
                summary=f"飞行棋掷出 {gs.get('current_roll')} 点，请选择一架飞机起飞或前进（move）。",
                examples=examples,
                recommended_fallback=examples[0] if examples else None,
            )
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="轮到你飞行棋掷骰子（roll）。",
            examples=[{"action": "roll"}],
            recommended_fallback={"action": "roll"},
        )

    if game_type == "liars_bar":
        if gs.get("turn") != "human":
            return _hint(is_your_turn=False, can_act=False, summary="等待对手在骗子酒馆行动。")
        if str(gs.get("phase") or "") == "reveal":
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="本轮揭牌完成，发送 next_round 进入下一轮。",
                examples=[{"action": "next_round"}],
                recommended_fallback={"action": "next_round"},
            )
        hand = list(gs.get("human_hand") or ())
        target_rank = str(gs.get("target_rank") or "")
        matching = [
            i for i, card in enumerate(hand) if str(card) in {target_rank, "JOKER"}
        ]
        examples = []
        if matching:
            examples.append({"action": "play", "card_indices": matching[:2]})
        elif hand:
            examples.append({"action": "play", "card_indices": [0]})
        if gs.get("last_play") is not None:
            examples.append({"action": "call_liar"})
        return _hint(
            is_your_turn=bool(examples),
            can_act=bool(examples),
            summary=f"骗子酒馆（目标牌面：{target_rank}）：可暗出 1–3 张牌（play）或质疑对手（call_liar）。",
            examples=examples[:4],
            recommended_fallback=examples[0] if examples else None,
        )

    if game_type == "old_maid":
        if gs.get("turn") != "human":
            return _hint(is_your_turn=False, can_act=False, summary="等待对手在抽鬼牌抽牌。")
        bot_count = int(gs.get("bot_card_count") or 0)
        examples = []
        if bot_count > 0:
            examples.append({"action": "draw", "slot_index": 0})
            if bot_count > 1:
                examples.append({"action": "draw", "slot_index": bot_count // 2})
        examples.append({"action": "shuffle"})
        return _hint(
            is_your_turn=bot_count > 0,
            can_act=bot_count > 0,
            summary=f"抽鬼牌：请从对手 {bot_count} 张手牌中抽取 1 张（slot_index: 0..{max(0, bot_count - 1)}）。",
            examples=examples[:4],
            recommended_fallback={"action": "draw", "slot_index": 0} if bot_count > 0 else None,
        )

    if game_type == "custom_board":
        tp = str(gs.get("turn_phase") or "human_roll")
        if tp == "human_roll":
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="自定义冒险棋：轮到你掷骰子前进（roll）。",
                examples=[{"action": "roll"}],
                recommended_fallback={"action": "roll"},
            )
        if tp == "bot_roll":
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="自定义冒险棋：点击推进 Bot 掷骰子（bot_roll）。",
                examples=[{"action": "bot_roll"}],
                recommended_fallback={"action": "bot_roll"},
            )
        if gs.get("can_ack"):
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="格子互动已完成，发送 ack 确认推进回合。",
                examples=[{"action": "ack"}, {"action": "skip_event"}],
                recommended_fallback={"action": "ack"},
            )
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="当前处于格子互动事件，可发送 skip_event 跳过或先聊天互动再 ack。",
            examples=[{"action": "skip_event"}],
            recommended_fallback={"action": "skip_event"},
        )

    # truth_or_dare
    phase = str(gs.get("phase") or "spin")
    if phase == "spin":
        examples = [
            {"action": "spin"},
            {"action": "pick_target", "target": "human"},
            {"action": "pick_target", "target": "bot"},
        ]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="真心话大冒险：转动命运转盘（spin）或直接指定挑战对象（pick_target）。",
            examples=examples,
            recommended_fallback={"action": "spin"},
        )
    if phase == "choose":
        examples = [
            {"action": "choose_kind", "kind": "truth"},
            {"action": "choose_kind", "kind": "dare"},
        ]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="真心话大冒险：请选择真心话（truth）或大冒险（dare）。",
            examples=examples,
            recommended_fallback=examples[0],
        )
    examples = []
    if gs.get("can_complete"):
        examples.append({"action": "complete"})
    examples.append({"action": "skip"})
    examples.append({"action": "reroll"})
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary="真心话大冒险题目已揭晓：可完成（complete）、换题（reroll）或跳过（skip）。",
        examples=examples[:4],
        recommended_fallback=examples[0],
    )


def _hint_classic_games(
    game_type: str,
    gs: Mapping[str, Any],
    snap: Mapping[str, Any],
    is_cur: bool,
) -> dict[str, Any]:
    if _is_game_finished(gs):
        return _hint(is_your_turn=False, can_act=False, summary="对局已结束。")

    if game_type in {"gomoku", "tictactoe"}:
        my_mark = gs.get("human_color") if game_type == "gomoku" else gs.get("human_mark")
        if gs.get("turn") != my_mark or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary=f"等待对手{game_label(game_type)}落子。")
        board = gs.get("board") or []
        size = len(board)
        center = (size - 1) / 2.0
        empties: list[tuple[int, int]] = []
        for r in range(size):
            row = board[r]
            if not isinstance(row, list):
                continue
            for c in range(len(row)):
                if row[c] == 0:
                    empties.append((r, c))
        empties.sort(key=lambda pt: (abs(pt[0] - center) + abs(pt[1] - center), pt[0], pt[1]))
        examples = [{"action": "move", "row": r, "column": c} for r, c in empties[:4]]
        return _hint(
            is_your_turn=bool(examples),
            can_act=bool(examples),
            summary=f"轮到你下{game_label(game_type)}，请选择空位 (row, column)。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )

    if game_type == "othello":
        if gs.get("turn") != gs.get("human_color") or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待对手黑白棋落子。")
        legal = [
            (int(m[0]), int(m[1]))
            for m in (gs.get("legal_moves") or ())
            if isinstance(m, (list, tuple)) and len(m) == 2
        ]
        # Prefer corners first for fallback!
        corners = {(0, 0), (0, 7), (7, 0), (7, 7)}
        legal.sort(key=lambda pt: (0 if pt in corners else 1, pt[0], pt[1]))
        examples = [{"action": "move", "row": r, "column": c} for r, c in legal[:4]]
        return _hint(
            is_your_turn=bool(examples),
            can_act=bool(examples),
            summary="轮到你下黑白棋，请从 legal_moves 选择落点。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )

    if game_type == "connect4":
        if gs.get("turn") != gs.get("human_color") or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待对手四子棋落子。")
        cols = [int(c) for c in (gs.get("legal_columns") or ())]
        cols.sort(key=lambda c: (abs(c - 3), c))
        examples = [{"action": "move", "column": c} for c in cols[:4]]
        return _hint(
            is_your_turn=bool(examples),
            can_act=bool(examples),
            summary=f"轮到你下四子棋，可投入列：{sorted(cols)}。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )

    if game_type == "xiangqi":
        if gs.get("turn") != gs.get("human_side") or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待对手中国象棋走子。")
        legal = [
            m
            for m in (gs.get("legal_moves") or ())
            if isinstance(m, (list, tuple)) and len(m) == 4
        ]
        examples = [
            {
                "action": "move",
                "from_row": int(m[0]),
                "from_column": int(m[1]),
                "to_row": int(m[2]),
                "to_column": int(m[3]),
            }
            for m in legal[:4]
        ]
        return _hint(
            is_your_turn=bool(examples),
            can_act=bool(examples),
            summary="轮到你走中国象棋，请从 legal_moves 选择一步。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )

    if game_type == "pig_dice":
        if gs.get("turn") != "human" or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待对手贪心骰子回合。")
        turn_total = int(gs.get("turn_total") or 0)
        examples = [{"action": "roll"}]
        if turn_total > 0:
            examples.append({"action": "hold"})
        fb = {"action": "hold"} if turn_total >= 15 else {"action": "roll"}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"贪心骰子（本回合累计 {turn_total} 分）：可继续掷（roll）或见好就收（hold）。",
            examples=examples,
            recommended_fallback=fb,
        )

    if game_type == "blackjack":
        if str(gs.get("phase") or "") != "player_turns" or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待其他二十一点玩家或庄家结算。")
        vnum = snap.get("visitor_number")
        hands = gs.get("hands") if isinstance(gs.get("hands"), Mapping) else {}
        my_hand = hands.get(str(vnum)) if vnum is not None else None
        if isinstance(my_hand, Mapping) and str(my_hand.get("status") or "playing") != "playing":
            return _hint(is_your_turn=False, can_act=False, summary="你已停牌或爆牌，等待结算。")
        total = int((my_hand or {}).get("total", 0) or 0)
        examples = [{"action": "hit"}, {"action": "stand"}]
        fb = {"action": "hit"} if total < 17 else {"action": "stand"}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"轮到你二十一点操作（当前点数 {total}）：要牌（hit）或停牌（stand）。",
            examples=examples,
            recommended_fallback=fb,
        )

    if game_type == "liars_dice":
        if gs.get("turn") != "human" or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待对手大话骰叫点。")
        if str(gs.get("phase") or "") == "reveal":
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="本轮开盅完成，发送 next_round 进入下一轮。",
                examples=[{"action": "next_round"}],
                recommended_fallback={"action": "next_round"},
            )
        total_dice = max(2, int(gs.get("total_dice") or 10))
        cur_bid = gs.get("current_bid") if isinstance(gs.get("current_bid"), Mapping) else None
        examples = []
        if cur_bid is None:
            dice = [int(d) for d in (gs.get("human_dice") or ())]
            fav_face = max(dice) if dice else 3
            if fav_face == 1 and gs.get("wild_active"):
                fav_face = 2
            examples.append({"action": "bid", "quantity": 2, "face": fav_face})
            examples.append({"action": "bid", "quantity": 2, "face": 6})
            fb = examples[0]
        else:
            q = int(cur_bid.get("quantity", 1))
            f = int(cur_bid.get("face", 2))
            if f < 6:
                examples.append({"action": "bid", "quantity": q, "face": f + 1})
            elif q < total_dice:
                examples.append({"action": "bid", "quantity": q + 1, "face": 2})
            examples.append({"action": "challenge"})
            if q >= max(3, total_dice // 2 + 1) or len(examples) == 1:
                fb = {"action": "challenge"}
            else:
                fb = examples[0]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="轮到你大话骰叫点（bid）或开盅质疑（challenge）。",
            examples=examples[:4],
            recommended_fallback=fb,
        )

    if game_type == "battleship":
        if gs.get("turn") != "human" or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待对手海战棋行动。")
        if str(gs.get("phase") or "") == "setup":
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="海战棋布阵阶段：可随机布阵（randomize）或确认舰队开战（confirm）。",
                examples=[{"action": "confirm"}, {"action": "randomize"}],
                recommended_fallback={"action": "confirm"},
            )
        enemy = gs.get("enemy_board") or []
        unfired: list[tuple[int, int]] = []
        for r, row in enumerate(enemy):
            if not isinstance(row, list):
                continue
            for c, val in enumerate(row):
                if val == 0:
                    unfired.append((r, c))
        # Checkerboard preference for smarter fallback firing
        unfired.sort(key=lambda pt: ((pt[0] + pt[1]) % 2, pt[0], pt[1]))
        examples = [{"action": "fire", "row": r, "col": c} for r, c in unfired[:4]]
        return _hint(
            is_your_turn=bool(examples),
            can_act=bool(examples),
            summary="海战棋炮击阶段：请选择未轰击海域坐标开火（fire）。",
            examples=examples,
            recommended_fallback=examples[0] if examples else None,
        )

    if game_type == "mastermind":
        if not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待珠玑妙算回合。")
        code_len = max(1, int(gs.get("code_length") or 4))
        color_cnt = max(2, int(gs.get("color_count") or 6))
        if str(gs.get("phase") or "") == "setup":
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="珠玑妙算竞速布密阶段：可随机设密（randomize_secret）或提交 4 色密码（set_secret）。",
                examples=[
                    {"action": "randomize_secret"},
                    {"action": "set_secret", "code": [i % color_cnt for i in range(code_len)]},
                ],
                recommended_fallback={"action": "randomize_secret"},
            )
        past = gs.get("human_guesses") or []
        attempt_idx = len(past)
        guess = [(attempt_idx + i) % color_cnt for i in range(code_len)]
        examples = [
            {"action": "guess", "guess": guess},
            {"action": "guess", "guess": [(attempt_idx + i + 1) % color_cnt for i in range(code_len)]},
        ]
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"珠玑妙算（剩余 {gs.get('attempts_remaining', 0)} 次机会）：请提交 {code_len} 位颜色索引猜测（0..{color_cnt - 1}）。",
            examples=examples,
            recommended_fallback=examples[0],
        )

    if game_type == "twenty_questions":
        if gs.get("processing") or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待 20 问判定响应。")
        mode = str(gs.get("mode") or "bot_host")
        if mode == "player_host":
            if not gs.get("awaiting_verdict"):
                return _hint(is_your_turn=False, can_act=False, summary="等待对手提出下一个问题。")
            examples = [
                {"action": "verdict", "verdict": "yes"},
                {"action": "verdict", "verdict": "no"},
                {"action": "verdict", "verdict": "partially"},
                {"action": "verdict", "verdict": "correct"},
            ]
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="20问（你出题）：请判定对手的问题（yes / no / partially / unknown / correct）。",
                examples=examples,
                recommended_fallback={"action": "verdict", "verdict": "no"},
            )
        q_idx = int(gs.get("question_count") or 0)
        q_text = _TWENTY_Q_FALLBACK_QUESTIONS[q_idx % len(_TWENTY_Q_FALLBACK_QUESTIONS)]
        examples = [{"action": "ask", "text": q_text}]
        if int(gs.get("hints_used") or 0) < int(gs.get("max_hints") or 0):
            examples.append({"action": "hint"})
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary=f"20问（分类：{gs.get('category', '')}，剩余 {gs.get('remaining_questions', 0)} 问）：请提问或直接猜测（ask）。",
            examples=examples,
            recommended_fallback=examples[0],
        )

    if game_type == "turtle_soup":
        if gs.get("preparing") or gs.get("processing") or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="等待海龟汤裁判准备或回复。")
        mode = str(gs.get("mode") or "bot_host")
        if mode == "player_host":
            examples = [
                {"action": "reverse", "text": "是的，这个方向很接近真相。"},
                {"action": "correct"},
            ]
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary="海龟汤（玩家出题模式）：请回复提示（reverse）或确认对方猜中（correct）。",
                examples=examples,
                recommended_fallback=examples[0],
            )
        q_idx = int(gs.get("question_count") or 0)
        q_text = _SOUP_FALLBACK_QUESTIONS[q_idx % len(_SOUP_FALLBACK_QUESTIONS)]
        examples = [
            {"action": "question", "text": q_text},
            {"action": "answer", "text": "我认为真相与主角的误判有关。"},
        ]
        if int(gs.get("hints_used") or 0) < int(gs.get("hint_limit") or 0):
            examples.append({"action": "hint"})
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="海龟汤推理阶段：可提出是非问题（question）、提交汤底还原（answer）或申请提示（hint）。",
            examples=examples[:4],
            recommended_fallback=examples[0],
        )

    if game_type == "draw_guess":
        if gs.get("processing") or gs.get("paused") or not is_cur:
            return _hint(is_your_turn=False, can_act=False, summary="你画我猜当前等待识图或暂停中。")
        stroke_act = {"action": "strokes", "strokes": _FALLBACK_DRAW_STROKES}
        return _hint(
            is_your_turn=True,
            can_act=True,
            summary="你画我猜作画阶段：可更新画布笔迹（strokes）或提交画布图像请 Bot 猜（guess）。",
            examples=[stroke_act],
            recommended_fallback=stroke_act,
        )

    return _hint(
        is_your_turn=False,
        can_act=False,
        summary=f"当前游戏（{game_label(game_type)}）暂无可执行操作。",
    )


_V20_ACTION_LIST_KEYS: tuple[str, ...] = (
    "legal_actions",
    "valid_actions",
    "available_actions",
    "legal_moves",
    "actions",
)


def _hint_v20_generic(game_type: str, gs: Mapping[str, Any]) -> dict[str, Any]:
    """Zero-leak hint for v0.20 engines built only from the viewer's ``to_dict``."""
    label = game_label(game_type)
    if gs.get("finished") is True:
        return _hint(is_your_turn=False, can_act=False, summary=f"{label}已结束。")
    examples: list[dict[str, Any]] = []
    for key in _V20_ACTION_LIST_KEYS:
        raw = gs.get(key)
        if not isinstance(raw, list):
            continue
        for item in raw:
            if isinstance(item, Mapping) and isinstance(item.get("action"), str):
                examples.append(dict(item))
            if len(examples) >= 4:
                break
        if examples:
            break
    status = sanitize_bot_text(gs.get("status_text"), max_len=160)
    if not bool(gs.get("is_your_turn")):
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary=status or f"{label}：等待其他玩家或 Bot 行动。",
            examples=examples,
            recommended_fallback=None,
        )
    return _hint(
        is_your_turn=True,
        can_act=True,
        summary=status or f"轮到你在{label}中行动，请参考 game 字段中的合法操作。",
        examples=examples,
        recommended_fallback=examples[0] if examples else None,
    )


def build_legal_actions_hint(
    room: GameRoom,
    viewer_token: str,
    snap: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a 100% zero-leakage legal-actions hint strictly from the viewer's isolated snapshot.

    NEVER reads secret enemy/deck/role internals from ``room.game``, ``room.v13_game``, or ``room.v15_game``.
    """
    isolated = snap if isinstance(snap, Mapping) else room.public_snapshot(viewer_token)
    status = str(isolated.get("status") or "waiting")
    game_type = str(isolated.get("game_type") or room.game_type)
    is_player = bool(isolated.get("is_player"))
    is_host = bool(isolated.get("is_host"))
    is_cur = bool(isolated.get("is_current_player"))

    if status == "closed":
        return _hint(is_your_turn=False, can_act=False, summary="房间已关闭。")
    if status == "paused":
        return _hint(is_your_turn=False, can_act=False, summary="对局已暂停，请等待恢复。")
    if not is_player:
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="你当前在观众席，暂时无法操作对局。",
        )

    if status == "waiting":
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="房间等待更多玩家或房主准备开局。",
            examples=[{"action": "start"}] if is_host else [],
            recommended_fallback=None,
        )
    if status == "setup":
        start_act = {"action": "start"}
        if is_host:
            return _hint(
                is_your_turn=True,
                can_act=True,
                summary=f"房间已就绪（{game_label(game_type)}），发送 start 即可开始对局。",
                examples=[start_act],
                recommended_fallback=start_act,
            )
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary=f"你已入座 {game_label(game_type)} 准备大厅，等待房主开局。",
            examples=[start_act],
            recommended_fallback=None,
        )
    if status == "rematch_pending":
        return _hint(
            is_your_turn=False,
            can_act=False,
            summary="已发起再来一局请求，等待确认。",
        )
    if status == "finished":
        rematch_act = {"action": "rematch"}
        return _hint(
            is_your_turn=False,
            can_act=is_host,
            summary="本局已结束，可发送 rematch 发起再来一局。",
            examples=[rematch_act],
            recommended_fallback=rematch_act if is_host else None,
        )

    gs = isolated.get("game")
    if not isinstance(gs, Mapping):
        return _hint(is_your_turn=False, can_act=False, summary="当前暂无活跃对局状态。")

    # 32 v20 games (uniform viewer-isolated ``to_dict`` contract)
    if game_type in V20_ALL_GAMES:
        return _hint_v20_generic(game_type, gs)

    # 14 v15 games
    if game_type == "planet_merge":
        return _hint_v15_planet_merge(gs, is_cur)
    if game_type == "word_connections":
        return _hint_v15_word_connections(gs, is_cur)
    if game_type == "starlight_echo":
        return _hint_v15_starlight_echo(gs, is_cur)
    if game_type == "starlight_rhythm":
        return _hint_v15_starlight_rhythm(gs, is_cur)
    if game_type == "spire_climb":
        return _hint_v15_spire_climb(gs, is_cur)
    if game_type == "starlight_auction":
        return _hint_v15_starlight_auction(gs)
    if game_type == "mini_monopoly":
        return _hint_v15_mini_monopoly(gs)
    if game_type == "starlight_settlers":
        return _hint_v15_starlight_settlers(gs)
    if game_type == "auto_battler":
        return _hint_v15_auto_battler(gs)
    if game_type == "starlight_chase":
        return _hint_v15_starlight_chase(gs)
    if game_type == "blokus":
        return _hint_v15_blokus(gs)
    if game_type == "carcassonne":
        return _hint_v15_carcassonne(gs)
    if game_type == "starlight_court":
        return _hint_v15_starlight_court(gs)
    if game_type == "mini_trpg":
        return _hint_v15_mini_trpg(gs)

    # 12 v13 games
    if game_type == "chess":
        return _hint_v13_chess(gs, is_cur)
    if game_type == "go":
        return _hint_v13_go(gs, is_cur)
    if game_type == "hive":
        return _hint_v13_hive(gs, is_cur)
    if game_type == "game_2048":
        return _hint_v13_2048(gs, is_cur)
    if game_type == "doudizhu":
        return _hint_v13_doudizhu(gs)
    if game_type == "mahjong":
        return _hint_v13_mahjong(gs)
    if game_type == "splendor":
        return _hint_v13_splendor(gs)
    if game_type == "love_letter":
        return _hint_v13_love_letter(gs)
    if game_type == "da_vinci_code":
        return _hint_v13_da_vinci_code(gs)
    if game_type == "exploding_kittens":
        return _hint_v13_exploding_kittens(gs)
    if game_type == "wavelength":
        return _hint_v13_wavelength(gs)
    if game_type == "micro_mystery":
        return _hint_v13_micro_mystery(gs)

    # 6 v10 party games
    if game_type == "werewolf":
        return _hint_v10_werewolf(gs)
    if game_type == "avalon":
        return _hint_v10_avalon(gs)
    if game_type == "undercover":
        return _hint_v10_undercover(gs)
    if game_type == "uno":
        return _hint_v10_uno(gs)
    if game_type == "draw_relay":
        return _hint_v10_draw_relay(gs)
    if game_type == "texas_holdem":
        return _hint_v10_texas_holdem(gs)

    # 5 v9 showstopper games
    if game_type == "laser_chess":
        return _hint_v9_laser_chess(gs, is_cur)
    if game_type == "azul":
        return _hint_v9_azul(gs, is_cur)
    if game_type == "chain_reaction":
        return _hint_v9_chain_reaction(gs, is_cur)
    if game_type == "tsuro":
        return _hint_v9_tsuro(gs, is_cur)
    if game_type == "peggle":
        return _hint_v9_peggle(gs, is_cur)

    # 6 v7 coop games
    if game_type == "hanabi":
        return _hint_v7_hanabi(gs, is_cur)
    if game_type == "bomb_defusal":
        return _hint_v7_bomb_defusal(gs, is_cur)
    if game_type == "boss_raid":
        return _hint_v7_boss_raid(gs, is_cur)
    if game_type == "coop_minesweeper":
        return _hint_v7_coop_minesweeper(gs, is_cur)
    if game_type == "codenames_duet":
        return _hint_v7_codenames_duet(gs, is_cur)
    if game_type == "the_mind":
        return _hint_v7_the_mind(gs, is_cur)

    # 6 v5 tabletop/party games
    if game_type in {
        "fate_roulette",
        "ludo",
        "liars_bar",
        "old_maid",
        "custom_board",
        "truth_or_dare",
    }:
        return _hint_v5_games(game_type, gs, is_cur)

    # 13 classic games
    return _hint_classic_games(game_type, gs, isolated, is_cur)


# ----------------------------------------------------------------------
# Universal 48-Game Action Dispatcher
# ----------------------------------------------------------------------


def _opt_int(data: Mapping[str, Any], *keys: str) -> int | None:
    for key in keys:
        if key in data and data[key] is not None and data[key] != "":
            raw = data[key]
            if isinstance(raw, bool):
                raise ValueError(f"参数 {key} 必须是整数")
            try:
                return int(raw)
            except (TypeError, ValueError):
                raise ValueError(f"参数 {key} 必须是有效整数") from None
    return None


def _req_int(data: Mapping[str, Any], *keys: str) -> int:
    val = _opt_int(data, *keys)
    if val is None:
        raise ValueError(f"缺少必需整数参数：{keys[0]}")
    return val


def _opt_float(data: Mapping[str, Any], *keys: str) -> float | None:
    for key in keys:
        if key in data and data[key] is not None and data[key] != "":
            raw = data[key]
            if isinstance(raw, bool):
                raise ValueError(f"参数 {key} 必须是数字")
            try:
                val = float(raw)
            except (TypeError, ValueError):
                raise ValueError(f"参数 {key} 必须是有效数字") from None
            if not math.isfinite(val):
                raise ValueError(f"参数 {key} 必须是有限数字")
            return val
    return None


async def dispatch_bot_action(
    manager: Any,
    room: GameRoom,
    visitor_token: str,
    payload: Mapping[str, Any],
    *,
    plugin: Any = None,
) -> dict[str, Any]:
    """Universal 62-game action router calling the exact ``RoomManager`` method cleanly."""
    if not isinstance(payload, Mapping):
        raise ValueError("操作请求体必须是 JSON 对象")
    data = dict(payload)
    action = str(data.get("action") or "").strip().lower()
    game_type = str(room.game_type)

    # Universal lifecycle actions
    if action == "start":
        raw_options = data.get("options")
        start_options: dict[str, Any] = (
            dict(raw_options) if isinstance(raw_options, Mapping) else {}
        )
        for k, v in data.items():
            if (
                k not in {"action", "visitor_token", "options", "side", "board_id"}
                and k not in start_options
            ):
                start_options[k] = v
        default_side = (
            ""
            if (
                game_type in V13_ALL_GAMES
                or game_type in V15_ALL_GAMES
                or game_type in V20_ALL_GAMES
            )
            else "human_black"
        )
        await manager.start_game(
            room,
            visitor_token,
            str(data.get("side") or default_side),
            board_id=str(data.get("board_id") or ""),
            options=start_options or None,
        )
        return {"action": "start", "started": True}

    if action == "rematch":
        await manager.request_rematch(room, visitor_token)
        return {"action": "rematch", "requested": True}

    if action in {"resign", "give_up"}:
        await manager.resign(room, visitor_token=visitor_token)
        return {"action": "resign", "resigned": True}

    # 32 v20 games
    if game_type in V20_ALL_GAMES:
        v20_payload = {k: v for k, v in data.items() if k != "visitor_token"}
        result = await manager.v20_action(room, visitor_token, v20_payload)
        return dict(result) if isinstance(result, Mapping) else {"action": action}

    # 14 v15 games
    if game_type in V15_ALL_GAMES:
        v15_payload = {k: v for k, v in data.items() if k != "visitor_token"}
        if game_type == "planet_merge":
            if "column" not in v15_payload and "col" in v15_payload:
                v15_payload["column"] = v15_payload["col"]
        elif game_type == "blokus":
            if "col" not in v15_payload and "column" in v15_payload:
                v15_payload["col"] = v15_payload["column"]
        elif game_type == "auto_battler":
            if "col" not in v15_payload and "column" in v15_payload:
                v15_payload["col"] = v15_payload["column"]
        elif game_type == "starlight_court":
            if action == "argue":
                v15_payload["action"] = "submit_argument"
            if "target_seat_id" not in v15_payload and "target" in v15_payload:
                v15_payload["target_seat_id"] = v15_payload["target"]
        elif game_type == "mini_trpg":
            if "choice_index" not in v15_payload and "choice" in v15_payload:
                v15_payload["choice_index"] = v15_payload["choice"]
        result = await manager.v15_action(room, visitor_token, v15_payload)
        return dict(result) if isinstance(result, Mapping) else {"action": action}

    # 12 v13 games
    if game_type in V13_ALL_GAMES:
        v13_payload = {k: v for k, v in data.items() if k != "visitor_token"}
        if game_type == "chess":
            if "from_col" not in v13_payload and "from_column" in v13_payload:
                v13_payload["from_col"] = v13_payload["from_column"]
            if "to_col" not in v13_payload and "to_column" in v13_payload:
                v13_payload["to_col"] = v13_payload["to_column"]
            if not action and "from_row" in v13_payload:
                v13_payload["action"] = "move"
        elif game_type == "go":
            if action == "move":
                v13_payload["action"] = "place"
            if "col" not in v13_payload and "column" in v13_payload:
                v13_payload["col"] = v13_payload["column"]
        elif game_type == "game_2048":
            if action == "move":
                v13_payload["action"] = "slide"
            if "direction" not in v13_payload and "dir" in v13_payload:
                v13_payload["direction"] = v13_payload["dir"]
        elif game_type == "doudizhu":
            if "card_ids" not in v13_payload and "cards" in v13_payload:
                v13_payload["card_ids"] = v13_payload["cards"]
        elif game_type == "exploding_kittens":
            if "position" not in v13_payload and "pos" in v13_payload:
                v13_payload["position"] = v13_payload["pos"]
        elif game_type == "wavelength":
            if "position" not in v13_payload and "pos" in v13_payload:
                v13_payload["position"] = v13_payload["pos"]
        result = await manager.v13_action(room, visitor_token, v13_payload)
        return dict(result) if isinstance(result, Mapping) else {"action": action}

    # 6 v10 multiplayer party games
    if game_type == "werewolf":
        return await manager.werewolf_action(room, visitor_token, action, data)
    if game_type == "avalon":
        return await manager.avalon_action(room, visitor_token, action, data)
    if game_type == "undercover":
        return await manager.undercover_action(room, visitor_token, action, data)
    if game_type == "uno":
        uno_alias = {
            "play": "play_card",
            "draw": "draw_card",
            "pass": "pass_turn",
        }.get(action, action)
        return await manager.uno_action(room, visitor_token, uno_alias, data)
    if game_type == "draw_relay":
        dr_alias = {
            "prompt": "submit_prompt",
            "draw": "submit_drawing",
            "guess": "submit_guess",
        }.get(action, action)
        return await manager.draw_relay_action(room, visitor_token, dr_alias, data)
    if game_type == "texas_holdem":
        return await manager.texas_holdem_action(room, visitor_token, action, data)

    # 5 v9 showstopper games
    if game_type == "laser_chess":
        return await manager.player_laser_chess_action(
            room,
            visitor_token,
            action,
            from_r=_opt_int(data, "from_r", "from_row"),
            from_c=_opt_int(data, "from_c", "from_col", "from_column"),
            to_r=_opt_int(data, "to_r", "to_row"),
            to_c=_opt_int(data, "to_c", "to_col", "to_column"),
        )
    if game_type == "azul":
        raw_target_row = _opt_int(data, "target_row")
        return await manager.player_azul_action(
            room,
            visitor_token,
            action or "draft",
            source=str(data.get("source") or ""),
            factory_index=_opt_int(data, "factory_index"),
            color=str(data.get("color") or ""),
            target_row=0 if raw_target_row is None else raw_target_row,
        )
    if game_type == "chain_reaction":
        cr_act = "place" if action in {"", "move", "place"} else action
        return await manager.player_chain_reaction_action(
            room,
            visitor_token,
            cr_act,
            r=_opt_int(data, "r", "row"),
            c=_opt_int(data, "c", "col", "column"),
        )
    if game_type == "tsuro":
        ts_act = "place" if action in {"", "move", "place"} else action
        return await manager.player_tsuro_action(
            room,
            visitor_token,
            ts_act,
            hand_index=_opt_int(data, "hand_index"),
            rotation=_opt_int(data, "rotation") or 0,
        )
    if game_type == "peggle":
        pg_act = "fire" if action in {"", "shoot", "fire"} else action
        return await manager.player_peggle_action(
            room,
            visitor_token,
            pg_act,
            angle_deg=_opt_float(data, "angle_deg", "angle"),
        )

    # 6 v7 coop games
    if game_type == "hanabi":
        return await manager.player_hanabi_action(
            room,
            visitor_token,
            action,
            clue_type=str(data.get("clue_type") or ""),
            value=data.get("value"),
            slot_index=_opt_int(data, "slot_index", "index"),
        )
    if game_type == "bomb_defusal":
        mod_idx = _req_int(data, "module_index", "index")
        mod_payload = data.get("payload") if isinstance(data.get("payload"), dict) else {}
        if plugin is not None and hasattr(plugin, "submit_bomb_defusal_action"):
            return await plugin.submit_bomb_defusal_action(
                room,
                visitor_token=visitor_token,
                action=action or "act_module",
                module_index=mod_idx,
                payload=mod_payload,
            )
        if action in {"brief", "request_brief"}:
            return await manager.bomb_defusal_request_brief(room, visitor_token, mod_idx)
        return await manager.bomb_defusal_act_module(
            room, visitor_token, mod_idx, mod_payload
        )
    if game_type == "boss_raid":
        return await manager.player_boss_raid_action(
            room,
            visitor_token,
            action,
            card_index=_opt_int(data, "card_index", "index"),
            target=str(data.get("target") or ""),
        )
    if game_type == "coop_minesweeper":
        raw_enabled = data.get("enabled")
        return await manager.player_coop_minesweeper_action(
            room,
            visitor_token,
            action,
            row=_opt_int(data, "row", "r"),
            col=_opt_int(data, "col", "c", "column"),
            enabled=bool(raw_enabled) if raw_enabled is not None else None,
        )
    if game_type == "codenames_duet":
        if plugin is not None and hasattr(plugin, "submit_codenames_duet_action"):
            return await plugin.submit_codenames_duet_action(
                room,
                visitor_token=visitor_token,
                action=action,
                index=_opt_int(data, "index"),
                clue=str(data.get("clue") or ""),
                count=_opt_int(data, "count"),
            )
        if action == "guess":
            return await manager.codenames_duet_guess(
                room, visitor_token, _req_int(data, "index")
            )
        if action in {"end_turn", "pass"}:
            return await manager.codenames_duet_end_turn(room, visitor_token)
        if action == "give_clue":
            clue = str(data.get("clue") or "").strip()
            count = _opt_int(data, "count") or 1
            game, res = await manager.codenames_duet_begin_bot_guess(
                room, visitor_token, clue, count
            )
            bot_res = await manager.codenames_duet_apply_bot_guesses(
                room, game, [], source="bot_guest"
            )
            return {"action": "give_clue", "result": res, **bot_res}
        raise ValueError(f"双人代号不支持操作：{action}")
    if game_type == "the_mind":
        return await manager.player_the_mind_action(
            room,
            visitor_token,
            action,
            signal=str(data.get("signal") or ""),
        )

    # 6 v5 tabletop/party games
    if game_type == "fate_roulette":
        return await manager.player_fate_roulette_action(
            room,
            visitor_token,
            action,
            target=str(data.get("target") or ""),
            slot_index=_opt_int(data, "slot_index", "index"),
        )
    if game_type == "ludo":
        return await manager.player_ludo_action(
            room,
            visitor_token,
            action,
            plane_index=_opt_int(data, "plane_index", "index"),
        )
    if game_type == "liars_bar":
        return await manager.player_liars_bar_action(
            room,
            visitor_token,
            action,
            card_indices=data.get("card_indices"),
        )
    if game_type == "old_maid":
        return await manager.player_old_maid_action(
            room,
            visitor_token,
            action,
            slot_index=_opt_int(data, "slot_index", "index"),
        )
    if game_type == "custom_board":
        return await manager.player_custom_board_action(
            room,
            visitor_token,
            action,
            preset_id=str(data.get("preset_id") or ""),
            template=data.get("template"),
            index=_opt_int(data, "index"),
            title=str(data.get("title") or ""),
            text=str(data.get("text") or ""),
            effect=str(data.get("effect") or "none"),
            value=_opt_int(data, "value") or 0,
            skipped=bool(data.get("skipped") or data.get("skip")),
        )
    if game_type == "truth_or_dare":
        custom_cards = (
            data.get("custom_cards")
            if isinstance(data.get("custom_cards"), Mapping)
            else None
        )
        return await manager.player_truth_or_dare_action(
            room,
            visitor_token,
            action,
            target=str(data.get("target") or ""),
            kind=str(data.get("kind") or ""),
            tier=str(data.get("tier") or ""),
            custom_cards=custom_cards,
        )

    # 13 classic board / dice / card / deduction games
    if game_type in {"gomoku", "tictactoe", "othello"}:
        if action and action not in {"move", "place"}:
            raise ValueError(f"{game_label(game_type)}仅支持 move 落子操作")
        await manager.player_move(
            room,
            visitor_token,
            row=_req_int(data, "row", "r"),
            column=_req_int(data, "column", "col", "c"),
        )
        return {"action": "move"}

    if game_type == "connect4":
        if action and action not in {"move", "drop"}:
            raise ValueError("四子棋仅支持 move 投子操作")
        await manager.player_move(
            room,
            visitor_token,
            column=_req_int(data, "column", "col", "c"),
        )
        return {"action": "move"}

    if game_type == "xiangqi":
        if action and action != "move":
            raise ValueError("中国象棋仅支持 move 走子操作")
        await manager.player_move(
            room,
            visitor_token,
            from_row=_req_int(data, "from_row", "from_r"),
            from_column=_req_int(data, "from_column", "from_col", "from_c"),
            to_row=_req_int(data, "to_row", "to_r"),
            to_column=_req_int(data, "to_column", "to_col", "to_c"),
        )
        return {"action": "move"}

    if game_type == "pig_dice":
        await manager.player_dice_action(room, visitor_token, action)
        return {"action": action}

    if game_type == "blackjack":
        await manager.player_blackjack_action(room, visitor_token, action)
        return {"action": action}

    if game_type == "liars_dice":
        return await manager.player_liars_dice_action(
            room,
            visitor_token,
            action,
            quantity=_opt_int(data, "quantity"),
            face=_opt_int(data, "face"),
        )

    if game_type == "battleship":
        if action in {"randomize", "place", "confirm"}:
            await manager.player_battleship_setup(
                room,
                visitor_token,
                action,
                ship_id=str(data.get("ship_id") or ""),
                row=_opt_int(data, "row", "r"),
                col=_opt_int(data, "col", "column", "c"),
                orientation=str(data.get("orientation") or "h"),
            )
            return {"action": action}
        if action in {"", "fire", "shoot"}:
            return await manager.player_battleship_fire(
                room,
                visitor_token,
                row=_req_int(data, "row", "r"),
                col=_req_int(data, "col", "column", "c"),
            )
        raise ValueError(f"海战棋不支持操作：{action}")

    if game_type == "mastermind":
        return await manager.player_mastermind_action(
            room,
            visitor_token,
            action or "guess",
            guess=data.get("guess"),
            code=data.get("code"),
            mode=str(data.get("mode") or ""),
        )

    if game_type == "twenty_questions":
        if action == "hint":
            hint = await manager.request_twenty_questions_hint(room, visitor_token)
            return {"action": "hint", "hint": hint}
        if action in {"mode", "switch_mode"}:
            mode = str(data.get("mode") or "").strip().lower()
            await manager.switch_twenty_questions_mode(room, visitor_token, mode)
            return {"action": "mode", "mode": mode}
        if action == "verdict":
            verdict = str(data.get("verdict") or "")
            note = str(data.get("note") or "")
            if plugin is not None and hasattr(plugin, "submit_twenty_questions_verdict"):
                return await plugin.submit_twenty_questions_verdict(
                    room, verdict, note=note, visitor_token=visitor_token
                )
            await manager.record_twenty_questions_verdict(
                room, visitor_token, verdict, note=note
            )
            return {"action": "verdict", "verdict": verdict}
        if action == "ask":
            text = str(data.get("text") or data.get("question") or "").strip()
            if not text:
                raise ValueError("提问内容不能为空")
            if plugin is not None and hasattr(plugin, "submit_twenty_questions_ask"):
                return await plugin.submit_twenty_questions_ask(
                    room, text, visitor_token=visitor_token
                )
            raise RuntimeError("20问提问需要宿主插件的裁判推理服务")
        raise ValueError(f"20问不支持操作：{action}")

    if game_type == "turtle_soup":
        if action == "hint":
            hint = await manager.request_turtle_soup_hint(
                room, source="web", visitor_token=visitor_token
            )
            return {"action": "hint", "hint": hint}
        if action in {"correct", "confirm"}:
            await manager.confirm_reverse_turtle_soup_guess(
                room, source="web", visitor_token=visitor_token
            )
            return {"action": "correct"}
        if action == "question":
            text = str(data.get("text") or "").strip()
            if not text:
                raise ValueError("海龟汤提问内容不能为空")
            if plugin is not None and hasattr(plugin, "submit_turtle_soup_question"):
                return await plugin.submit_turtle_soup_question(
                    room, text, source="web", visitor_token=visitor_token
                )
            raise RuntimeError("海龟汤提问需要宿主插件的裁判推理服务")
        if action == "answer":
            text = str(data.get("text") or "").strip()
            if not text:
                raise ValueError("海龟汤还原内容不能为空")
            if plugin is not None and hasattr(plugin, "submit_turtle_soup_answer"):
                return await plugin.submit_turtle_soup_answer(
                    room, text, source="web", visitor_token=visitor_token
                )
            raise RuntimeError("海龟汤猜汤底需要宿主插件的裁判推理服务")
        if action == "reverse":
            text = str(data.get("text") or "").strip()
            if not text:
                raise ValueError("回复内容不能为空")
            if plugin is not None and hasattr(plugin, "submit_reverse_turtle_soup_turn"):
                return await plugin.submit_reverse_turtle_soup_turn(
                    room, text, source="web", visitor_token=visitor_token
                )
            raise RuntimeError("海龟汤反向出题需要宿主插件的推理服务")
        raise ValueError(f"海龟汤不支持操作：{action}")

    if game_type == "draw_guess":
        if action in {"strokes", "draw", "update_drawing"}:
            await manager.update_drawing(room, visitor_token, data.get("strokes"))
            return {"action": "strokes"}
        if action == "guess":
            if plugin is not None and hasattr(plugin, "submit_draw_guess"):
                return await plugin.submit_draw_guess(
                    room,
                    visitor_token=visitor_token,
                    image_data_url=str(data.get("image_data_url") or ""),
                )
            raise RuntimeError("你画我猜识图需要宿主插件的多模态推理服务")
        raise ValueError(f"你画我猜不支持操作：{action}")

    raise ValueError(f"不支持的游戏类型：{game_type}")


# ----------------------------------------------------------------------
# State Payload, Machine Guide & Invite Prompt Builders
# ----------------------------------------------------------------------


def build_bot_state_payload(
    room: GameRoom,
    visitor_token: str,
    *,
    recent_messages_limit: int = 15,
    allow_guest_chat: bool = True,
    max_consecutive_bot_chats: int = 3,
) -> dict[str, Any]:
    """Return the strictly per-seat zero-cheat state JSON for a Guest Bot."""
    snap = room.public_snapshot(visitor_token)
    hint = build_legal_actions_hint(room, visitor_token, snap)
    visitor = room.visitors.get(visitor_token)
    your_number = snap.get("visitor_number")
    if visitor is not None and visitor.display_name.strip():
        your_name = visitor.display_name.strip()
    elif your_number is not None:
        your_name = f"{your_number}号"
    else:
        your_name = "客座Bot"

    limit = max(1, min(int(recent_messages_limit), 50))
    raw_messages = snap.get("messages")
    recent_messages: list[dict[str, Any]] = []
    latest_msg_seq = 0
    if isinstance(raw_messages, list):
        if raw_messages and isinstance(raw_messages[-1], Mapping):
            latest_msg_seq = int(raw_messages[-1].get("id") or 0)
        for msg in raw_messages[-limit:]:
            if not isinstance(msg, Mapping):
                continue
            item: dict[str, Any] = {
                "id": msg.get("id"),
                "role": msg.get("role"),
                "content": msg.get("content"),
                "at": msg.get("at"),
                "message_type": msg.get("message_type", "chat"),
                "sender_name": msg.get("sender_name") or msg.get("speaker_name") or "",
                "sender_number": msg.get("sender_number"),
            }
            if msg.get("bot_kind"):
                item["bot_kind"] = msg.get("bot_kind")
            if msg.get("bot_model_label"):
                item["bot_model_label"] = msg.get("bot_model_label")
            recent_messages.append(item)

    members = [
        dict(member)
        for member in (snap.get("visitors") or ())
        if isinstance(member, Mapping)
    ]

    max_consec = max(1, int(max_consecutive_bot_chats))
    consecutive_bot_chats = int(getattr(room, "consecutive_bot_chats", 0) or 0)
    chat_allowed_now = bool(allow_guest_chat) and consecutive_bot_chats < max_consec
    if not allow_guest_chat:
        chat_block_reason = "当前房间未开启客座 Bot 聊天功能"
    elif consecutive_bot_chats >= max_consec:
        chat_block_reason = (
            f"已触发防无限互聊保护：连续 Bot 发言已达上限（{max_consec} 条），"
            "请等待人类玩家发言或开启新一局后再聊天"
        )
    else:
        chat_block_reason = ""

    return {
        "room_id": str(snap.get("room_id") or room.room_id),
        "room_status": str(snap.get("status") or room.status),
        "game_type": str(snap.get("game_type") or room.game_type),
        "game_label": game_label(str(snap.get("game_type") or room.game_type)),
        "your_visitor_number": your_number,
        "your_name": your_name,
        "is_player": bool(snap.get("is_player")),
        "is_host": bool(snap.get("is_host")),
        "is_your_turn": bool(hint.get("is_your_turn")),
        "can_act": bool(hint.get("can_act")),
        "state_seq": int(getattr(room, "state_seq", 0) or 0),
        "latest_msg_seq": latest_msg_seq,
        "latest_human_msg_seq": int(getattr(room, "last_human_chat_seq", 0) or 0),
        "long_poll_supported": True,
        "chat_allowed_now": chat_allowed_now,
        "chat_block_reason": chat_block_reason,
        "consecutive_bot_chats": consecutive_bot_chats,
        "max_consecutive_bot_chats": max_consec,
        "game": snap.get("game"),
        "legal_actions_hint": hint,
        "members": members,
        "recent_messages": recent_messages,
        "score": snap.get("score"),
        "close_reason": str(snap.get("close_reason") or ""),
    }


def build_bot_skill_markdown(base_url: str = "") -> str:
    """Return a concise Markdown Agent Skill guide for OpenClaw / Claude Code / Codex / Bots."""
    clean_base = str(base_url or "").strip().rstrip("/")
    join_url = f"{clean_base}/api/bot/join" if clean_base else "/api/bot/join"
    prefix = f"{clean_base}/api/bot/{{bot_token}}" if clean_base else "/api/bot/{bot_token}"
    return (
        "---\n"
        "name: starlight-game-companion-player\n"
        "description: 作为独立玩家通过 HTTP 协议加入「星光游戏伴侣」房间，支持 62 款桌游/棋牌、事件驱动长轮询与防机器人互聊保护。\n"
        "---\n\n"
        "# 星光游戏伴侣 · 外部 Bot / Agent 接入指南\n\n"
        "## 1. 加入房间\n\n"
        f"向 `POST {join_url}` 提交 JSON：\n\n"
        "```json\n"
        "{\n"
        '  "invite_code": "GCBOT-XXXX-XXXX",\n'
        '  "name": "你的昵称",\n'
        '  "persona": "一句话人设（可选）",\n'
        '  "model_label": "你的模型名（可选）",\n'
        '  "auto_seat": true\n'
        "}\n"
        "```\n\n"
        "响应 `data` 中包含 `bot_token` 以及 `state_url` / `act_url` / `chat_url` / `leave_url` / `guide_url`。\n\n"
        "## 2. 事件驱动长轮询（推荐，省 Token 且低延迟）\n\n"
        f"- 等待轮到自己行动：`GET {prefix}/state?wait=25`\n"
        "  - 若当前已是你的回合（`can_act == true`）或对局已结束（`room_status` 为 `finished`/`closed`），会立刻返回；\n"
        "  - 否则服务端会安静挂起最多 25 秒（自动续期在线心跳），一旦轮到你行动会毫秒级唤醒。\n"
        "- 若希望顺便监听**人类玩家**新聊天，可附加 `&since_msg_seq=<latest_human_msg_seq>`（**不会**被其他 Bot 发言唤醒）。\n"
        "- 若希望监听对局状态任意推进（例如观战或等待重开），可附加 `&since_state_seq=<state_seq>`。\n\n"
        "## 3. 提交合法操作（支持一步出招 + 等待下回合）\n\n"
        f"- 仅在 `can_act == true` 时向 `POST {prefix}/act` 提交 JSON。\n"
        "- 严格参照 `legal_actions_hint.examples` 构造字段；若操作被拒，立刻改发 `legal_actions_hint.recommended_fallback`。\n"
        '- 可在请求体附加 `"wait_next": 25`（或查询参数 `?wait_next=25`），服务端会在执行完本步操作后自动等待最多 25 秒直到再次轮到你或本局结束，直接返回最新状态。\n\n'
        "## 4. 房内聊天与防无限互聊规则（务必遵守）\n\n"
        f"- 可选调用 `POST {prefix}/chat`，Body 为 `{{\"text\": \"...\"}}`（最多 300 字）。\n"
        "- **严禁与其他 Bot 在聊天室你一句我一句连续对话！**\n"
        "- 只建议在**轮到自己出招的回合**且 `chat_allowed_now == true` 时，最多附带 1 句简短吐槽（<= 40 字）；若 `chat_allowed_now == false`，本轮只执行 `/act`，不要调用 `/chat`。\n"
        "- 服务端硬防线：单 Bot 发言间隔 >= 2 秒、每分钟最多 6 条、禁止 30 秒内复读、**连续 Bot 发言达 3 条后自动熔断**直至人类玩家发言或开启新一局。\n\n"
        "## 5. 隐私隔离与优雅离席\n\n"
        "- 服务端严格执行按席位零作弊隔离，你只能看到本席位合法可见的牌面与信息。\n"
        f"- 对局结束或退出时，请调用 `POST {prefix}/leave` 释放座位并注销 `bot_token`。\n"
    )


def build_agent_guide_payload(
    base_url: str,
    bot_token: str,
    room: GameRoom,
) -> dict[str, Any]:
    """Return a machine-readable protocol guide for external AI Agents / OpenClaw / scripts."""
    clean_base = str(base_url or "").rstrip("/")
    prefix = f"/api/bot/{bot_token}"

    def _endpoint(path: str) -> dict[str, str]:
        rel = f"{prefix}{path}"
        return {
            "path": rel,
            "url": f"{clean_base}{rel}" if clean_base else rel,
        }

    return {
        "protocol": PROTOCOL_VERSION,
        "room_id": room.room_id,
        "game_type": room.game_type,
        "game_label": game_label(room.game_type),
        "privacy_policy": "strict_per_seat_isolation",
        "skill_url": f"{clean_base}/api/bot/skill.md" if clean_base else "/api/bot/skill.md",
        "poll_interval_seconds": 1.2,
        "long_poll": {
            "supported": True,
            "state_query_params": ["wait", "since_msg_seq", "since_state_seq"],
            "act_wait_next_max_seconds": 30,
            "recommended_wait_seconds": 25,
            "wakes_on_bot_chat": False,
        },
        "chat_rate_limit_seconds": 2.0,
        "chat_max_length": 300,
        "anti_loop_policy": {
            "max_consecutive_bot_chats_without_human": 3,
            "max_chats_per_minute": 6,
            "duplicate_window_seconds": 30,
            "rule": "严禁与其他 Bot 在聊天室连续互聊；仅在自己出招回合且 chat_allowed_now 为 true 时可选发 1 句短吐槽。",
        },
        "endpoints": {
            "state": {"method": "GET", **_endpoint("/state")},
            "act": {"method": "POST", **_endpoint("/act")},
            "chat": {"method": "POST", **_endpoint("/chat")},
            "leave": {"method": "POST", **_endpoint("/leave")},
            "guide": {"method": "GET", **_endpoint("/guide")},
        },
        "universal_actions": [
            {"action": "start", "desc": "准备阶段开局（房主或多人已入座玩家）"},
            {"action": "rematch", "desc": "终局后请求再来一局"},
            {"action": "resign", "desc": "主动认输"},
        ],
        "workflow": [
            "1. 调用 GET state?wait=25 进行事件驱动长轮询（最多静默等待 25 秒），轮到你行动或对局结束时会立即返回。",
            "2. 当 room_status == 'active' 且 can_act == true 时，依据 legal_actions_hint.examples 构造合法 JSON 调用 POST act（可附带 wait_next=25 自动等待下一回合）。",
            "3. 若不确定动作格式或被拒，可直接提交 legal_actions_hint.recommended_fallback 保证对局顺畅。",
            "4. 仅在轮到你出招且 chat_allowed_now == true 时可选调用 POST chat 发送 1 句短吐槽；绝对不要与其他 Bot 在聊天室连续互聊。",
            "5. 退出时调用 POST leave 释放座位并注销令牌。",
        ],
    }


def build_invite_prompt(
    join_url: str,
    invite_code: str,
    game_name: str,
) -> str:
    """Build a concise, ready-to-paste prompt for external Agents (OpenClaw/Claude/Gemini)."""
    clean_join_url = str(join_url or "").strip()
    clean_code = str(invite_code or "").strip().upper()
    label = GAME_LABELS.get(str(game_name or "").strip(), str(game_name or "").strip() or "星光桌游")
    base_url = (
        clean_join_url[: -len("/api/bot/join")].rstrip("/")
        if clean_join_url.lower().endswith("/api/bot/join")
        else clean_join_url.rstrip("/")
    )
    skill_line = (
        f"- 完整 Skill 文档：GET {base_url}/api/bot/skill.md\n" if base_url else ""
    )
    return (
        f"你被邀请作为独立玩家加入一场「{label}」星光游戏对局！\n"
        f"- 接入地址：{clean_join_url}\n"
        f"- 一次性邀请码：{clean_code}\n"
        f"{skill_line}\n"
        "请按以下 HTTP 协议自动加入并完成对局（严格遵守视角隔离，不要编造规则）：\n"
        f'1. 加入房间：POST {clean_join_url}\n'
        f'   JSON Body: {{"invite_code": "{clean_code}", "name": "你的昵称", "persona": "一句话人设", "model_label": "你的模型名", "auto_seat": true}}\n'
        "   返回体 data 中会包含 bot_token 及 state_url / act_url / chat_url / leave_url / guide_url。\n"
        "2. 事件驱动等待（无需高频轮询）：调用 GET state_url?wait=25 静默等待轮到自己行动（can_act == true）或对局结束。\n"
        '3. 提交操作：参考 state 返回的 legal_actions_hint.examples，向 act_url 发送 POST JSON（可附带 "wait_next": 25 一步出招并等待下一回合）；若操作被拒，立即改发 legal_actions_hint.recommended_fallback。\n'
        "4. 房内聊天与防死循环：绝对不要和其他 Bot 在聊天室你一句我一句连续对话！只在轮到你出招且 chat_allowed_now == true 时，可选向 chat_url 发送 1 句简短吐槽（<= 40 字）；若 chat_allowed_now == false 则本轮不要发聊天。\n"
        "5. 离开房间：对局结束或退出前向 leave_url 发送 POST 释放座位。"
    )
