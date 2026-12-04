from __future__ import annotations

import json
import logging
import os
import re
import secrets
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from .gomoku import Difficulty
from .stats_store import normalize_qq

try:
    from astrbot.api import logger
except ImportError:  # pragma: no cover - standalone fallback
    logger = logging.getLogger(__name__)

BoardActor = Literal["human", "bot"]
BoardPhase = Literal["playing", "finished"]
BoardTurnPhase = Literal[
    "human_roll",
    "human_tile_event",
    "bot_roll",
    "bot_tile_event",
    "finished",
]
CellEffect = Literal["none", "forward", "back", "bonus_roll", "skip", "prompt"]

MIN_BOARD_SIZE = 16
MAX_BOARD_SIZE = 40
DEFAULT_BOARD_SIZE = 28
MAX_TITLE_LEN = 24
MAX_TEXT_LEN = 120
MAX_TEMPLATE_NAME_LEN = 32
MAX_EFFECT_STEP = 5
MAX_CONSECUTIVE_BONUS_ROLLS = 3

VALID_EFFECTS: frozenset[str] = frozenset(
    {"none", "forward", "back", "bonus_roll", "skip", "prompt"}
)

EFFECT_LABELS: dict[str, str] = {
    "none": "普通格",
    "forward": "前进",
    "back": "后退",
    "bonus_roll": "再掷一次",
    "skip": "休息一回合",
    "prompt": "互动事件",
}

_DANGEROUS_PATTERN = re.compile(
    r"<\s*/?\s*script|javascript\s*:|on[a-z]+\s*=", re.IGNORECASE
)
_HTML_TAG_PATTERN = re.compile(r"<[^>]*>")
_CONTROL_CHAR_PATTERN = re.compile(r"[\x00-\x1f\x7f]")
_TEMPLATE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,48}$")


def sanitize_plain_text(value: Any, *, limit: int, field_name: str = "文本") -> str:
    """Validate and clean user-supplied plain text (strictly rejects script/HTML)."""
    raw = str(value or "")
    if _DANGEROUS_PATTERN.search(raw):
        raise ValueError(f"{field_name}不能包含脚本或危险 HTML 代码")
    cleaned = _CONTROL_CHAR_PATTERN.sub(" ", raw)
    cleaned = _HTML_TAG_PATTERN.sub("", cleaned)
    cleaned = cleaned.replace("<", "").replace(">", "")
    cleaned = " ".join(cleaned.strip().split())
    return cleaned[:limit]


def _make_cell(
    index: int,
    title: str,
    text: str = "",
    effect: str = "none",
    value: int = 0,
    *,
    is_boundary: bool = False,
) -> dict[str, Any]:
    clean_title = sanitize_plain_text(title, limit=MAX_TITLE_LEN, field_name="格子标题")
    if not clean_title:
        clean_title = "起点" if index == 0 else (f"第 {index} 格")
    clean_text = sanitize_plain_text(text, limit=MAX_TEXT_LEN, field_name="格子说明")

    norm_effect = str(effect or "none").strip().lower()
    if norm_effect not in VALID_EFFECTS:
        raise ValueError(f"不支持的格子效果：{effect}")

    if is_boundary:
        norm_effect = "none"
        norm_value = 0
    elif norm_effect in {"forward", "back"}:
        try:
            parsed = abs(int(value))
        except (TypeError, ValueError) as exc:
            raise ValueError("前进或后退格数必须是整数") from exc
        norm_value = max(1, min(parsed or 2, MAX_EFFECT_STEP))
    else:
        norm_value = 0

    return {
        "index": int(index),
        "title": clean_title,
        "text": clean_text,
        "effect": norm_effect,
        "value": norm_value,
    }


def _build_cozy_daily_cells() -> list[dict[str, Any]]:
    """Built-in 28-cell wholesome daily companion board (100% clean & cozy)."""
    raw: tuple[tuple[str, str, str, int], ...] = (
        ("起点 · 晨光出发", "和搭档一起开启轻松温暖的冒险之旅吧！", "none", 0),
        ("今日夸夸", "认真夸对方一个最近让你觉得很棒的小闪光点！", "prompt", 0),
        ("顺风小跑", "微风正好、步履轻快，向前加速 2 格！", "forward", 2),
        ("茶铺歇脚", "路过街角茶铺，点一杯喜欢的饮品放松一下。", "none", 0),
        ("小确幸分享", "分享一件最近让你嘴角上扬的小确幸吧！", "prompt", 0),
        ("灵感闪现", "状态拉满，立刻获得额外再掷一次的机会！", "bonus_roll", 0),
        ("慢步赏花", "路边开满淡色小花，安安静静欣赏一会儿风景。", "none", 0),
        ("踩到香蕉皮", "光顾着聊天脚底一滑，笑嘻嘻后退 2 格！", "back", 2),
        ("脑筋急转弯", "出一道轻松有趣的脑筋急转弯或冷笑话考考对方！", "prompt", 0),
        ("午后小憩", "阳光太舒服啦，在长椅上打个小盹，下回合休息一次。", "skip", 0),
        ("顺风滑板", "借到一块丝滑滑板，一路畅快前进 3 格！", "forward", 3),
        ("歌单推荐", "向对方安利一首你最近单曲循环的宝藏歌曲！", "prompt", 0),
        ("书店偶遇", "在独立书店翻到一句很喜欢的句子，心情变晴朗。", "none", 0),
        ("幸运四叶草", "在草坪角落发现四叶草，立刻再掷一次骰子！", "bonus_roll", 0),
        ("夜宵大拷问", "如果现在立刻瞬移去吃夜宵，你最想点哪一样？", "prompt", 0),
        ("绕路撸猫", "被路边一只圆滚滚的橘猫吸引，回头撸猫退 1 格！", "back", 1),
        ("云朵幻想", "抬头看看天空，想象此刻的云朵像什么小动物。", "none", 0),
        ("彩虹捷径", "雨后彩虹铺出一条秘密近道，开心前进 3 格！", "forward", 3),
        ("默契问答", "说说周末最想做的放松活动，看看咱俩默契度！", "prompt", 0),
        ("看反地图", "哎呀地图拿倒啦，笑着掉头后退 2 格重新认路！", "back", 2),
        ("星光许愿", "说出一个这个月最想实现的小小愿望吧！", "prompt", 0),
        ("能量满格", "喝完热可可元气满满，立即再掷一次骰子！", "bonus_roll", 0),
        ("发呆驿站", "坐在海风长椅上放空两分钟，下回合歇息一次。", "skip", 0),
        ("阵风助推", "清风拂过背脊，轻松向前跨出 2 格！", "forward", 2),
        ("温暖寄语", "给对方的明天送上一句真诚又元气的加油祝福！", "prompt", 0),
        ("阵雨躲檐", "突然飘起几滴太阳雨，回屋檐下避一避退 1 格。", "back", 1),
        ("冲刺拱门", "终点就在眼前一步之遥，深呼吸准备冲线！", "none", 0),
        ("终点 · 星空纪念馆", "恭喜抵达终点！把这一路的小快乐都收藏起来吧！", "none", 0),
    )
    last_idx = len(raw) - 1
    return [
        _make_cell(
            idx,
            title,
            text,
            effect,
            value,
            is_boundary=(idx == 0 or idx == last_idx),
        )
        for idx, (title, text, effect, value) in enumerate(raw)
    ]


def _build_blank_cells(size: int = DEFAULT_BOARD_SIZE) -> list[dict[str, Any]]:
    clamped = max(MIN_BOARD_SIZE, min(int(size), MAX_BOARD_SIZE))
    cells: list[dict[str, Any]] = []
    for idx in range(clamped):
        if idx == 0:
            cells.append(
                _make_cell(
                    0,
                    "起点",
                    "冒险起点，点击任意格子即可自由编辑规则！",
                    "none",
                    0,
                    is_boundary=True,
                )
            )
        elif idx == clamped - 1:
            cells.append(
                _make_cell(
                    idx,
                    "终点",
                    "率先抵达终点即可获胜！",
                    "none",
                    0,
                    is_boundary=True,
                )
            )
        else:
            cells.append(_make_cell(idx, f"第 {idx} 格", "", "none", 0))
    return cells


def get_builtin_presets() -> dict[str, dict[str, Any]]:
    """Return fresh deep-copied built-in presets."""
    cozy_cells = _build_cozy_daily_cells()
    blank_cells = _build_blank_cells(DEFAULT_BOARD_SIZE)
    return {
        "cozy_daily": {
            "id": "cozy_daily",
            "preset_id": "cozy_daily",
            "name": "温馨日常模板",
            "description": "28 格轻松温暖的 1v1 陪伴互动棋盘，开箱即玩。",
            "board_size": len(cozy_cells),
            "builtin": True,
            "cells": cozy_cells,
        },
        "blank": {
            "id": "blank",
            "preset_id": "blank",
            "name": "纯空白模板",
            "description": "28 格全空白 DIY 棋盘，支持逐格编辑与本地 JSON 导入导出。",
            "board_size": len(blank_cells),
            "builtin": True,
            "cells": blank_cells,
        },
    }


def validate_template(
    payload: Mapping[str, Any],
    *,
    default_id: str = "",
) -> dict[str, Any]:
    """Strictly validate and normalize a custom board template dict."""
    if not isinstance(payload, Mapping):
        raise ValueError("棋盘模板必须是 JSON 对象")

    raw_cells = payload.get("cells")
    if not isinstance(raw_cells, list):
        raise ValueError("棋盘模板缺少 cells 数组")
    if not (MIN_BOARD_SIZE <= len(raw_cells) <= MAX_BOARD_SIZE):
        raise ValueError(
            f"棋盘格数必须在 {MIN_BOARD_SIZE} 到 {MAX_BOARD_SIZE} 之间"
        )

    name = sanitize_plain_text(
        payload.get("name") or payload.get("template_name") or "我的自定义棋盘",
        limit=MAX_TEMPLATE_NAME_LEN,
        field_name="模板名称",
    )
    if not name:
        name = "我的自定义棋盘"

    raw_id = str(payload.get("id") or payload.get("template_id") or default_id).strip()
    if raw_id and _TEMPLATE_ID_PATTERN.fullmatch(raw_id) and raw_id not in {
        "cozy_daily",
        "blank",
    }:
        template_id = raw_id
    elif default_id and _TEMPLATE_ID_PATTERN.fullmatch(default_id):
        template_id = default_id
    else:
        template_id = f"board_{secrets.token_hex(4)}"

    last_idx = len(raw_cells) - 1
    cells: list[dict[str, Any]] = []
    for idx, raw_cell in enumerate(raw_cells):
        if not isinstance(raw_cell, Mapping):
            raise ValueError(f"第 {idx} 格格式无效")
        title_fallback = "起点" if idx == 0 else ("终点" if idx == last_idx else f"第 {idx} 格")
        cells.append(
            _make_cell(
                idx,
                raw_cell.get("title") or title_fallback,
                raw_cell.get("text") or "",
                raw_cell.get("effect") or "none",
                raw_cell.get("value") or 0,
                is_boundary=(idx == 0 or idx == last_idx),
            )
        )

    return {
        "version": 1,
        "id": template_id,
        "name": name,
        "board_size": len(cells),
        "cells": cells,
    }


@dataclass(slots=True)
class CustomBoardGame:
    """Server-authoritative 1v1 DIY Adventure Board game."""

    difficulty: Difficulty = "normal"
    preset_id: str = "cozy_daily"
    allow_custom_edit: bool = True
    template: Mapping[str, Any] | None = None
    template_id: str = "cozy_daily"
    template_name: str = "温馨日常模板"
    cells: list[dict[str, Any]] = field(default_factory=list)
    turn: BoardActor = "human"
    turn_phase: BoardTurnPhase = "human_roll"
    human_pos: int = 0
    bot_pos: int = 0
    human_skip: bool = False
    bot_skip: bool = False
    phase: BoardPhase = "playing"
    winner: str = ""
    consecutive_bonus_rolls: int = 0
    event_id: int = 0
    prompt_replied: bool = False
    awaiting_bot_reply: bool = False
    bot_reply_error: str = ""
    _next_turn_after_event: BoardActor = "bot"
    last_event: dict[str, Any] | None = None
    pending_prompt: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.template is not None and self.allow_custom_edit:
            self.apply_template(self.template)
        else:
            preset = self.preset_id or "cozy_daily"
            if not self.allow_custom_edit and preset != "cozy_daily":
                preset = "cozy_daily"
            self.apply_preset(preset)

    @property
    def finished(self) -> bool:
        return self.phase == "finished"

    @property
    def draw(self) -> bool:
        return False

    @property
    def board_size(self) -> int:
        return len(self.cells)

    @property
    def can_ack(self) -> bool:
        if self.finished:
            return False
        if self.turn_phase == "human_tile_event":
            return True
        if self.turn_phase == "bot_tile_event":
            return self.prompt_replied
        return False

    @property
    def ack_block_reason(self) -> str:
        if self.finished:
            return "本局自定义冒险棋已经结束"
        if self.turn_phase not in {"human_tile_event", "bot_tile_event"}:
            return "当前没有需要确认的格子互动事件"
        if self.turn_phase == "bot_tile_event" and not self.prompt_replied:
            if self.awaiting_bot_reply:
                return "请等待搭档在右侧聊天室回应此格事件后再继续（也可点击跳过）"
            return "搭档尚未回应此格事件，可在右侧提醒一下，或点击跳过继续"
        return ""

    def mark_prompt_replied(
        self, event_id: int | None = None, *, actor: BoardActor | None = None
    ) -> bool:
        """Record a chat reply for the active tile prompt event."""
        if self.finished or self.turn_phase not in {"human_tile_event", "bot_tile_event"}:
            return False
        expected_actor: BoardActor = (
            "human" if self.turn_phase == "human_tile_event" else "bot"
        )
        if actor is not None and actor != expected_actor:
            return False
        if event_id is not None and int(event_id) != self.event_id:
            return False
        self.prompt_replied = True
        if expected_actor == "bot":
            self.awaiting_bot_reply = False
            self.bot_reply_error = ""
        return True

    def mark_bot_reply_failed(
        self, event_id: int | None = None, reason: str = ""
    ) -> bool:
        """Clear Bot waiting indicator if auto-response failed or timed out."""
        if self.finished or self.turn_phase != "bot_tile_event":
            return False
        if event_id is not None and int(event_id) != self.event_id:
            return False
        self.awaiting_bot_reply = False
        if not self.prompt_replied:
            self.bot_reply_error = str(reason or "搭档暂时没能发出回应")[:120]
        return True

    def apply_preset(self, preset_id: str) -> dict[str, Any]:
        """Switch to a built-in preset and reset board progress."""
        presets = get_builtin_presets()
        key = str(preset_id or "cozy_daily").strip().lower()
        if not self.allow_custom_edit and key != "cozy_daily":
            raise PermissionError(
                "当前群聊房间未开放自定义棋盘编辑，仅支持内置「温馨日常模板」（私聊不受限制）"
            )
        preset = presets.get(key)
        if preset is None:
            raise ValueError("未知的内置棋盘模板，可选：cozy_daily 或 blank")
        self.preset_id = key
        self.template_id = key
        self.template_name = str(preset["name"])
        self.cells = [dict(cell) for cell in preset["cells"]]
        self._reset_match_state()
        return self.snapshot()

    def apply_template(self, template: Mapping[str, Any]) -> dict[str, Any]:
        """Apply a validated custom board template and reset board progress."""
        if not self.allow_custom_edit:
            raise PermissionError(
                "当前群聊房间未开放导入自定义棋盘，仅支持内置「温馨日常模板」（私聊或管理员开启后可用）"
            )
        validated = validate_template(template)
        self.preset_id = "custom"
        self.template_id = str(validated["id"])
        self.template_name = str(validated["name"])
        self.cells = [dict(cell) for cell in validated["cells"]]
        self._reset_match_state()
        return self.snapshot()

    apply_custom_board = apply_template

    def edit_cell(
        self,
        index: int,
        *,
        title: str,
        text: str = "",
        effect: str = "none",
        value: int = 0,
    ) -> dict[str, Any]:
        """Edit one cell in place with full plain-text & effect validation."""
        if not self.allow_custom_edit:
            raise PermissionError(
                "当前群聊房间未开放编辑自定义棋盘格子（私聊或管理员开启后可用）"
            )
        try:
            idx = int(index)
        except (TypeError, ValueError) as exc:
            raise ValueError("格子编号必须是整数") from exc
        if not (0 <= idx < len(self.cells)):
            raise ValueError(f"格子编号超出范围（0..{len(self.cells) - 1}）")
        is_boundary = idx == 0 or idx == len(self.cells) - 1
        updated = _make_cell(
            idx,
            title,
            text,
            effect,
            value,
            is_boundary=is_boundary,
        )
        self.cells[idx] = updated
        if self.preset_id in {"cozy_daily", "blank"}:
            self.preset_id = "custom"
        return dict(updated)

    def ack_event(self, *, skipped: bool = False) -> dict[str, Any]:
        """Resolve the active tile prompt event and advance to the next turn phase."""
        if self.finished:
            raise ValueError("本局自定义冒险棋已经结束")
        if self.turn_phase not in {"human_tile_event", "bot_tile_event"}:
            self.pending_prompt = None
            return {
                "acked": False,
                "skipped": bool(skipped),
                "skipped_opponent": False,
                "next_turn": self.turn,
                "turn_phase": self.turn_phase,
            }
        if not skipped and not self.can_ack:
            raise ValueError(self.ack_block_reason)

        resolved_actor: BoardActor = (
            "human" if self.turn_phase == "human_tile_event" else "bot"
        )
        target: BoardActor = self._next_turn_after_event
        skipped_opponent = False
        if target == "human" and self.human_skip:
            self.human_skip = False
            target = "bot"
            skipped_opponent = True
        elif target == "bot" and self.bot_skip:
            self.bot_skip = False
            target = "human"
            skipped_opponent = True

        self.event_id += 1
        self.pending_prompt = None
        self.prompt_replied = False
        self.awaiting_bot_reply = False
        self.bot_reply_error = ""
        self.turn = target
        self.turn_phase = "bot_roll" if target == "bot" else "human_roll"
        return {
            "acked": True,
            "actor": resolved_actor,
            "skipped": bool(skipped),
            "skipped_opponent": skipped_opponent,
            "next_turn": self.turn,
            "turn_phase": self.turn_phase,
        }

    def export_template(self) -> dict[str, Any]:
        """Export current board configuration as a clean shareable JSON dict."""
        return {
            "version": 1,
            "id": self.template_id,
            "name": self.template_name,
            "board_size": len(self.cells),
            "cells": [dict(cell) for cell in self.cells],
        }

    def roll(
        self,
        actor: BoardActor,
        *,
        value: int | None = None,
    ) -> dict[str, Any]:
        """Roll 1d6, advance token, resolve cell effect, and update turn phase."""
        if self.finished:
            raise ValueError("本局自定义冒险棋已经结束")
        if actor not in {"human", "bot"}:
            raise ValueError("无效的行动方")
        if self.turn_phase in {"human_tile_event", "bot_tile_event"}:
            raise ValueError("请先完成或跳过当前格子的互动事件再掷骰")
        expected_phase: BoardTurnPhase = (
            "human_roll" if actor == "human" else "bot_roll"
        )
        if actor != self.turn or self.turn_phase != expected_phase:
            raise ValueError("现在还没有轮到这一方行动")

        now = time.time()
        self.pending_prompt = None
        self.prompt_replied = False
        self.awaiting_bot_reply = False
        self.bot_reply_error = ""
        last_idx = len(self.cells) - 1

        # Safety guard if current actor still has a pending skip flag.
        if (actor == "human" and self.human_skip) or (actor == "bot" and self.bot_skip):
            if actor == "human":
                self.human_skip = False
                pos = self.human_pos
            else:
                self.bot_skip = False
                pos = self.bot_pos
            self.turn = "bot" if actor == "human" else "human"
            self.turn_phase = "bot_roll" if self.turn == "bot" else "human_roll"
            self.consecutive_bonus_rolls = 0
            cell = self.cells[pos]
            event: dict[str, Any] = {
                "actor": actor,
                "roll": 0,
                "skipped": True,
                "from_pos": pos,
                "landed_pos": pos,
                "final_pos": pos,
                "effect": "skip",
                "effect_value": 0,
                "cell_title": cell["title"],
                "cell_text": cell["text"],
                "bonus_roll": False,
                "skipped_opponent": False,
                "prompt": None,
                "next_turn": self.turn,
                "turn_phase": self.turn_phase,
                "finished": False,
                "winner": "",
                "at": now,
            }
            self.last_event = event
            self._append_history(event)
            return dict(event)

        rolled = (secrets.randbelow(6) + 1) if value is None else int(value)
        if not 1 <= rolled <= 6:
            raise ValueError("骰子点数必须在 1 到 6 之间")

        from_pos = self.human_pos if actor == "human" else self.bot_pos
        landed_pos = min(last_idx, from_pos + rolled)
        cell = self.cells[landed_pos]
        effect = str(cell["effect"])
        effect_value = int(cell["value"])

        final_pos = landed_pos
        bonus_roll_granted = False
        prompt_payload: dict[str, Any] | None = None

        if landed_pos < last_idx:
            if effect == "forward":
                final_pos = min(last_idx, landed_pos + effect_value)
            elif effect == "back":
                final_pos = max(0, landed_pos - effect_value)
            elif effect == "bonus_roll":
                if self.consecutive_bonus_rolls < MAX_CONSECUTIVE_BONUS_ROLLS:
                    bonus_roll_granted = True
            elif effect == "skip":
                if actor == "human":
                    self.human_skip = True
                else:
                    self.bot_skip = True
            elif effect == "prompt":
                self.event_id += 1
                prompt_payload = {
                    "event_id": self.event_id,
                    "actor": actor,
                    "cell_index": final_pos,
                    "title": cell["title"],
                    "text": cell["text"],
                    "effect": "prompt",
                }
                self.pending_prompt = prompt_payload

        if actor == "human":
            self.human_pos = final_pos
        else:
            self.bot_pos = final_pos

        skipped_opponent = False
        opponent: BoardActor = "bot" if actor == "human" else "human"
        if final_pos >= last_idx:
            self.phase = "finished"
            self.turn_phase = "finished"
            self.winner = actor
            self.consecutive_bonus_rolls = 0
            self.pending_prompt = None
        elif prompt_payload is not None:
            self.consecutive_bonus_rolls = 0
            self.turn = actor
            self._next_turn_after_event = opponent
            self.turn_phase = (
                "human_tile_event" if actor == "human" else "bot_tile_event"
            )
            self.prompt_replied = False
            self.awaiting_bot_reply = actor == "bot"
            self.bot_reply_error = ""
        elif bonus_roll_granted:
            self.consecutive_bonus_rolls += 1
            self.turn = actor
            self.turn_phase = "human_roll" if actor == "human" else "bot_roll"
        else:
            self.consecutive_bonus_rolls = 0
            if opponent == "human" and self.human_skip:
                self.human_skip = False
                skipped_opponent = True
                self.turn = actor
            elif opponent == "bot" and self.bot_skip:
                self.bot_skip = False
                skipped_opponent = True
                self.turn = actor
            else:
                self.turn = opponent
            self.turn_phase = "human_roll" if self.turn == "human" else "bot_roll"

        event = {
            "actor": actor,
            "roll": rolled,
            "skipped": False,
            "from_pos": from_pos,
            "landed_pos": landed_pos,
            "final_pos": final_pos,
            "effect": effect,
            "effect_value": effect_value,
            "cell_title": cell["title"],
            "cell_text": cell["text"],
            "bonus_roll": bonus_roll_granted,
            "skipped_opponent": skipped_opponent,
            "prompt": dict(prompt_payload) if prompt_payload else None,
            "next_turn": self.turn,
            "turn_phase": self.turn_phase,
            "finished": self.finished,
            "winner": self.winner,
            "at": now,
        }
        self.last_event = event
        self._append_history(event)
        return dict(event)

    def resign_human(self) -> None:
        if self.finished:
            raise ValueError("本局自定义冒险棋已经结束")
        self.phase = "finished"
        self.turn_phase = "finished"
        self.winner = "bot"
        self.event_id += 1
        self.pending_prompt = None
        self.prompt_replied = False
        self.awaiting_bot_reply = False
        self.bot_reply_error = ""
        event: dict[str, Any] = {
            "actor": "human",
            "roll": 0,
            "skipped": False,
            "from_pos": self.human_pos,
            "landed_pos": self.human_pos,
            "final_pos": self.human_pos,
            "effect": "resign",
            "effect_value": 0,
            "cell_title": "认输结束",
            "cell_text": "玩家主动结束了本局冒险。",
            "bonus_roll": False,
            "skipped_opponent": False,
            "prompt": None,
            "next_turn": self.turn,
            "turn_phase": self.turn_phase,
            "finished": True,
            "winner": "bot",
            "at": time.time(),
        }
        self.last_event = event
        self._append_history(event)

    def snapshot(self) -> dict[str, Any]:
        return {
            "kind": "custom_board",
            "phase": self.phase,
            "turn": self.turn,
            "turn_phase": self.turn_phase,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "difficulty": self.difficulty,
            "preset_id": self.preset_id,
            "allow_custom_edit": self.allow_custom_edit,
            "template_id": self.template_id,
            "template_name": self.template_name,
            "board_size": len(self.cells),
            "cells": [dict(cell) for cell in self.cells],
            "human_pos": self.human_pos,
            "bot_pos": self.bot_pos,
            "human_skip": self.human_skip,
            "bot_skip": self.bot_skip,
            "event_id": self.event_id,
            "prompt_replied": self.prompt_replied,
            "awaiting_bot_reply": self.awaiting_bot_reply,
            "bot_reply_error": self.bot_reply_error,
            "can_ack": self.can_ack,
            "ack_block_reason": self.ack_block_reason,
            "last_event": dict(self.last_event) if self.last_event else None,
            "pending_prompt": (
                dict(self.pending_prompt) if self.pending_prompt else None
            ),
            "history": [dict(item) for item in self.history[-60:]],
        }

    public_snapshot = snapshot

    def _reset_match_state(self) -> None:
        self.turn = "human"
        self.turn_phase = "human_roll"
        self.human_pos = 0
        self.bot_pos = 0
        self.human_skip = False
        self.bot_skip = False
        self.phase = "playing"
        self.winner = ""
        self.consecutive_bonus_rolls = 0
        self.event_id += 1
        self.prompt_replied = False
        self.awaiting_bot_reply = False
        self.bot_reply_error = ""
        self._next_turn_after_event = "bot"
        self.last_event = None
        self.pending_prompt = None
        self.history.clear()

    def _append_history(self, event: dict[str, Any]) -> None:
        self.history.append(dict(event))
        del self.history[:-80]


class CustomBoardStore:
    """Atomic, bound-QQ-scoped local JSON storage for DIY adventure boards."""

    VERSION = 1
    DEFAULT_FILENAME = "custom_boards.json"

    def __init__(
        self,
        path: Path | str,
        *,
        max_templates_per_user: int = 20,
        max_users: int = 1000,
    ) -> None:
        raw_path = Path(path)
        self.path = (
            raw_path
            if raw_path.suffix.lower() == ".json"
            else raw_path / self.DEFAULT_FILENAME
        )
        self.max_templates_per_user = max(1, int(max_templates_per_user))
        self.max_users = max(20, int(max_users))
        self._lock = threading.RLock()
        self._by_owner: dict[str, dict[str, dict[str, Any]]] = self._load()

    def list_presets(self) -> list[dict[str, Any]]:
        """Return built-in wholesome & blank board presets."""
        return list(get_builtin_presets().values())

    def list_templates(self, owner_qq: Any) -> list[dict[str, Any]]:
        """Return saved custom boards for a bound QQ; anonymous always gets []."""
        qq = normalize_qq(owner_qq)
        if not qq:
            return []
        with self._lock:
            templates = list(self._by_owner.get(qq, {}).values())
            templates.sort(
                key=lambda item: float(item.get("updated_at") or 0.0),
                reverse=True,
            )
            return [self._clone_template(item) for item in templates]

    def get_template(self, owner_qq: Any, template_id: str) -> dict[str, Any] | None:
        presets = get_builtin_presets()
        tid = str(template_id or "").strip()
        if tid in presets:
            return presets[tid]
        qq = normalize_qq(owner_qq)
        if not qq or not tid:
            return None
        with self._lock:
            item = self._by_owner.get(qq, {}).get(tid)
            return self._clone_template(item) if item else None

    def save_template(
        self,
        owner_qq: Any,
        template: Mapping[str, Any],
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Validate and persist a custom board for a bound QQ."""
        qq = normalize_qq(owner_qq)
        if not qq:
            raise PermissionError("只有已绑定 QQ 的玩家可以保存自定义棋盘")

        validated = validate_template(template)
        current = time.time() if now is None else float(now)
        tid = str(validated["id"])

        with self._lock:
            user_map = self._by_owner.setdefault(qq, {})
            if tid not in user_map and len(user_map) >= self.max_templates_per_user:
                raise ValueError(
                    f"每位玩家最多保存 {self.max_templates_per_user} 套自定义棋盘，请先删除旧模板"
                )
            record = {
                **validated,
                "builtin": False,
                "updated_at": current,
            }
            user_map[tid] = record
            self._evict_overflow_users()
            self._save()
            return self._clone_template(record)

    def delete_template(self, owner_qq: Any, template_id: str) -> bool:
        """Delete one saved custom board belonging to a bound QQ."""
        qq = normalize_qq(owner_qq)
        if not qq:
            raise PermissionError("只有已绑定 QQ 的玩家可以删除自定义棋盘")
        tid = str(template_id or "").strip()
        if not tid:
            return False
        with self._lock:
            user_map = self._by_owner.get(qq)
            if not user_map or tid not in user_map:
                return False
            user_map.pop(tid, None)
            if not user_map:
                self._by_owner.pop(qq, None)
            self._save()
            return True

    def import_template(
        self,
        owner_qq: Any,
        payload: Any,
        *,
        now: float | None = None,
    ) -> dict[str, Any]:
        """Parse and save an imported custom board JSON string or dict."""
        if isinstance(payload, str):
            try:
                parsed = json.loads(payload)
            except json.JSONDecodeError as exc:
                raise ValueError("导入内容不是合法的 JSON 格式") from exc
        elif isinstance(payload, Mapping):
            parsed = dict(payload)
        else:
            raise ValueError("导入内容必须是 JSON 对象或 JSON 字符串")
        return self.save_template(owner_qq, parsed, now=now)

    @staticmethod
    def _clone_template(record: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "version": int(record.get("version") or 1),
            "id": str(record.get("id") or ""),
            "name": str(record.get("name") or ""),
            "board_size": len(record.get("cells") or []),
            "builtin": bool(record.get("builtin", False)),
            "updated_at": float(record.get("updated_at") or 0.0),
            "cells": [dict(cell) for cell in (record.get("cells") or [])],
        }

    def _evict_overflow_users(self) -> None:
        if len(self._by_owner) <= self.max_users:
            return
        ranked = sorted(
            self._by_owner.items(),
            key=lambda item: max(
                (float(tpl.get("updated_at") or 0.0) for tpl in item[1].values()),
                default=0.0,
            ),
            reverse=True,
        )
        for key, _val in ranked[self.max_users :]:
            self._by_owner.pop(key, None)

    def _load(self) -> dict[str, dict[str, dict[str, Any]]]:
        if not self.path.is_file():
            return {}
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            raw_owners = (
                payload.get("owners", {}) if isinstance(payload, dict) else {}
            )
            if not isinstance(raw_owners, dict):
                raise ValueError("owners 字段不是对象")
            result: dict[str, dict[str, dict[str, Any]]] = {}
            for raw_qq, raw_templates in raw_owners.items():
                qq = normalize_qq(raw_qq)
                if not qq or not isinstance(raw_templates, dict):
                    continue
                clean_map: dict[str, dict[str, Any]] = {}
                for tid, raw_tpl in raw_templates.items():
                    if not isinstance(raw_tpl, Mapping):
                        continue
                    try:
                        validated = validate_template(raw_tpl, default_id=str(tid))
                    except ValueError:
                        continue
                    clean_map[str(validated["id"])] = {
                        **validated,
                        "builtin": False,
                        "updated_at": float(raw_tpl.get("updated_at") or 0.0),
                    }
                    if len(clean_map) >= self.max_templates_per_user:
                        break
                if clean_map:
                    result[qq] = clean_map
            return result
        except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("[GameCompanion] 读取自定义棋盘失败，已回退空仓库: %s", exc)
            return {}

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(
            f".{self.path.name}.{secrets.token_hex(4)}.tmp"
        )
        payload = {
            "version": self.VERSION,
            "owners": self._by_owner,
        }
        try:
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            try:
                os.chmod(temporary, 0o600)
            except OSError:
                pass
            os.replace(temporary, self.path)
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
