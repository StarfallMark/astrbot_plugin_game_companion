from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

BombPhase = Literal["armed", "finished"]
ModuleKind = Literal["wires", "keypad", "frequency", "led_sequence"]

MIN_TIME_LIMIT = 120
MAX_TIME_LIMIT = 600
MAX_STRIKES = 3
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
MODULE_COUNT_BY_DIFFICULTY: dict[Difficulty, int] = {
    "easy": 3,
    "normal": 4,
    "hard": 5,
}

INDICATOR_CODES: tuple[str, ...] = ("CAR", "FRK", "SIG", "NSA", "IND", "BOB")
WIRE_COLORS: tuple[tuple[str, str], ...] = (
    ("red", "红线"),
    ("blue", "蓝线"),
    ("amber", "琥珀线"),
    ("emerald", "翠绿线"),
    ("white", "白线"),
)
WIRE_LABEL_MAP: dict[str, str] = dict(WIRE_COLORS)

RUNE_SPECS: tuple[tuple[str, str], ...] = (
    ("◈", "星棱"),
    ("▲", "三角"),
    ("★", "星辰"),
    ("●", "圆月"),
    ("◆", "菱晶"),
    ("✦", "芒星"),
)
RUNE_NAME_MAP: dict[str, str] = dict(RUNE_SPECS)
# Three deterministic manual priority tables indexed by batteries % 3
KEYPAD_TABLES: tuple[tuple[str, ...], ...] = (
    ("◈", "▲", "★", "●", "◆", "✦"),
    ("✦", "◆", "▲", "◈", "●", "★"),
    ("★", "●", "◈", "✦", "▲", "◆"),
)

CALLSIGN_FREQUENCIES: dict[str, tuple[float, float]] = {
    # callsign -> (low_battery_freq [1-2], high_battery_freq [3-4])
    "NOVA": (3.505, 3.555),
    "JADE": (3.515, 3.565),
    "LYRA": (3.522, 3.572),
    "ECHO": (3.532, 3.582),
    "APEX": (3.542, 3.592),
    "FLUX": (3.545, 3.595),
    "IRIS": (3.552, 3.600),
    "AURA": (3.535, 3.575),
}
ALL_FREQUENCIES: tuple[float, ...] = (
    3.505, 3.515, 3.522, 3.532, 3.535, 3.542, 3.545, 3.552,
    3.555, 3.565, 3.572, 3.575, 3.582, 3.592, 3.595, 3.600,
)

LED_COLORS: tuple[tuple[str, str], ...] = (
    ("emerald", "翠绿灯"),
    ("ruby", "绯红灯"),
    ("amber", "琥珀灯"),
    ("sapphire", "星蓝灯"),
)
LED_LABEL_MAP: dict[str, str] = dict(LED_COLORS)

SERIAL_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
SERIAL_DIGITS = "0123456789"


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _secure_shuffle(items: list[Any]) -> None:
    for idx in range(len(items) - 1, 0, -1):
        swap = secrets.randbelow(idx + 1)
        items[idx], items[swap] = items[swap], items[idx]


def _generate_serial() -> str:
    p1 = "".join(secrets.choice(SERIAL_LETTERS) for _ in range(2))
    d1 = secrets.choice(SERIAL_DIGITS)
    p2 = secrets.choice(SERIAL_DIGITS) + secrets.choice(SERIAL_LETTERS) + secrets.choice(SERIAL_DIGITS)
    return f"{p1}{d1}-{p2}"


def _serial_last_digit_odd(serial_number: str) -> bool:
    digits = [ch for ch in serial_number if ch.isdigit()]
    return bool(digits and int(digits[-1]) % 2 == 1)


def _solve_wires(wires: list[str], serial_number: str) -> tuple[int, str]:
    """Return ``(safe_wire_index, verified_rule_explanation)`` for 4..6 wires."""
    n = len(wires)
    odd = _serial_last_digit_odd(serial_number)
    parity_txt = "奇数" if odd else "偶数"

    def wire_desc(idx: int) -> str:
        return f"第 {idx + 1} 根（{WIRE_LABEL_MAP[wires[idx]]}）"

    if n == 4:
        red_indices = [i for i, c in enumerate(wires) if c == "red"]
        if len(red_indices) > 1 and odd:
            idx = red_indices[-1]
            return idx, f"4 根导线且红线超过 1 根、序列号末位为{parity_txt} → 剪断最后一根红线：{wire_desc(idx)}"
        if wires[-1] == "amber" and not red_indices:
            return 0, f"4 根导线且末根为琥珀线、无红线 → 剪断{wire_desc(0)}"
        if wires.count("blue") == 1:
            return 0, f"4 根导线且恰好只有 1 根蓝线 → 剪断{wire_desc(0)}"
        if wires.count("amber") > 1:
            return 3, f"4 根导线且琥珀线超过 1 根 → 剪断最后一根：{wire_desc(3)}"
        return 1, f"4 根导线走兜底规则 → 剪断{wire_desc(1)}"

    if n == 5:
        if wires[-1] == "white" and odd:
            return 3, f"5 根导线且末根为白线、序列号末位为{parity_txt} → 剪断{wire_desc(3)}"
        if wires.count("red") == 1 and wires.count("amber") > 1:
            return 0, f"5 根导线且恰好 1 根红线且琥珀线超过 1 根 → 剪断{wire_desc(0)}"
        if wires.count("emerald") == 0:
            return 1, f"5 根导线且没有翠绿线 → 剪断{wire_desc(1)}"
        return 0, f"5 根导线走兜底规则 → 剪断{wire_desc(0)}"

    # n == 6
    if wires.count("amber") == 0 and odd:
        return 2, f"6 根导线且无琥珀线、序列号末位为{parity_txt} → 剪断{wire_desc(2)}"
    if wires.count("amber") == 1 and wires.count("white") > 1:
        return 3, f"6 根导线且恰好 1 根琥珀线、白线超过 1 根 → 剪断{wire_desc(3)}"
    if wires.count("red") == 0:
        return 5, f"6 根导线且没有红线 → 剪断最后一根：{wire_desc(5)}"
    return 3, f"6 根导线走兜底规则 → 剪断{wire_desc(3)}"


def _solve_led_switches(
    led_colors: list[str], serial_number: str, batteries: int, indicator_code: str
) -> list[bool]:
    odd = _serial_last_digit_odd(serial_number)
    result: list[bool] = []
    for color in led_colors:
        if color == "emerald":
            result.append(batteries % 2 == 0)
        elif color == "ruby":
            result.append(odd)
        elif color == "amber":
            result.append(batteries % 2 == 1)
        else:  # sapphire
            result.append(indicator_code in {"CAR", "FRK", "SIG"})
    return result


@dataclass(slots=True)
class BombModule:
    """One deterministic bomb module with hidden solution & verified manual clue."""

    index: int
    kind: ModuleKind
    title: str
    state: dict[str, Any]
    solution: Any
    manual_brief: str
    disarmed: bool = False

    def public_view(self, *, reveal_solution: bool = False) -> dict[str, Any]:
        """Return safe module view — NEVER leaks ``solution`` while armed!"""
        view: dict[str, Any] = {
            "index": self.index,
            "kind": self.kind,
            "title": self.title,
            "disarmed": self.disarmed,
            "state": self._copy_state(),
        }
        if reveal_solution or self.disarmed:
            view["resolved"] = True
        return view

    def _copy_state(self) -> dict[str, Any]:
        copied: dict[str, Any] = {}
        for k, v in self.state.items():
            if isinstance(v, list):
                copied[k] = [dict(x) if isinstance(x, dict) else x for x in v]
            elif isinstance(v, dict):
                copied[k] = dict(v)
            else:
                copied[k] = v
        return copied


@dataclass(slots=True)
class BombDefusalGame:
    """Authoritative 1v1 Cooperative Bomb Defusal (双人拆弹专家) engine.

    Strict asymmetric privacy invariant:
    - ``snapshot()`` exposes ONLY physical bomb panels & casing metadata.
    - Module ``solution`` values are NEVER present in ``snapshot()`` while armed.
    - ``get_bot_manual_brief(module_index)`` produces a 100% mathematically
      verified rule instruction derived directly from the module's exact rules.
    """

    difficulty: Difficulty = "normal"
    time_limit_seconds: int = 300
    phase: BombPhase = "armed"
    finished: bool = False
    coop_won: bool = False
    winner: str = ""
    draw: bool = False
    strikes: int = 0
    serial_number: str = ""
    batteries: int = 0
    indicator_code: str = ""
    started_at: float = field(default_factory=time.time)
    ended_at: float | None = None
    last_brief: dict[str, Any] | None = None
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _modules: list[BombModule] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        self.time_limit_seconds = max(
            MIN_TIME_LIMIT, min(int(self.time_limit_seconds), MAX_TIME_LIMIT)
        )
        if not self.serial_number:
            self.serial_number = _generate_serial()
        if not (1 <= self.batteries <= 4):
            self.batteries = secrets.randbelow(4) + 1
        if self.indicator_code not in INDICATOR_CODES:
            self.indicator_code = secrets.choice(INDICATOR_CODES)
        if not self._modules:
            self._modules = self._build_modules()

    @property
    def total_modules(self) -> int:
        return len(self._modules)

    @property
    def disarmed_count(self) -> int:
        return sum(1 for mod in self._modules if mod.disarmed)

    @property
    def remaining_seconds(self) -> int:
        ref = self.ended_at if self.ended_at is not None else time.time()
        elapsed = max(0.0, ref - self.started_at)
        return max(0, int(self.time_limit_seconds - elapsed))

    def check_timeout(self, *, now: float | None = None) -> bool:
        """Fail the bomb if the countdown clock has reached zero."""
        if self.finished:
            return False
        current = time.time() if now is None else float(now)
        if current - self.started_at >= self.time_limit_seconds:
            self._finish(coop_won=False, now=current)
            self._record_event(
                {
                    "action": "timeout",
                    "finished": True,
                    "coop_won": False,
                    "winner": "failed",
                }
            )
            return True
        return False

    def get_bot_manual_brief(self, module_index: int) -> str:
        """Return the 100% deterministic, mathematically verified manual clue for a module."""
        mod = self._get_module(module_index)
        return mod.manual_brief

    def request_brief(self, module_index: int) -> dict[str, Any]:
        """Record a player report of ``module_index`` and return Bot's verified manual brief."""
        if self.finished:
            raise ValueError("本局拆弹已经结束")
        if self.check_timeout():
            raise ValueError("拆弹倒计时已耗尽")
        mod = self._get_module(module_index)
        brief_info: dict[str, Any] = {
            "action": "request_brief",
            "module_index": mod.index,
            "module_kind": mod.kind,
            "module_title": mod.title,
            "brief": mod.manual_brief,
            "disarmed": mod.disarmed,
        }
        self.last_brief = dict(brief_info)
        self._record_event(brief_info)
        return dict(brief_info)

    def act_module(self, module_index: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Execute a defusal action on ``module_index`` and resolve disarm or strike."""
        if self.finished:
            raise ValueError("本局拆弹已经结束")
        if self.check_timeout():
            raise ValueError("拆弹倒计时已耗尽")
        if not isinstance(payload, dict):
            raise ValueError("模块操作参数必须是对象")

        mod = self._get_module(module_index)
        if mod.disarmed:
            raise ValueError("该模块已经成功拆除")

        if mod.kind == "wires":
            result = self._handle_wires(mod, payload)
        elif mod.kind == "keypad":
            result = self._handle_keypad(mod, payload)
        elif mod.kind == "frequency":
            result = self._handle_frequency(mod, payload)
        else:
            result = self._handle_led_sequence(mod, payload)

        if not result["correct"]:
            self.strikes += 1
            if self.strikes >= MAX_STRIKES:
                self._finish(coop_won=False)
        elif all(m.disarmed for m in self._modules):
            self._finish(coop_won=True)

        event: dict[str, Any] = {
            "action": "act_module",
            "module_index": mod.index,
            "module_kind": mod.kind,
            "module_title": mod.title,
            **result,
            "module_disarmed": mod.disarmed,
            "disarmed_count": self.disarmed_count,
            "total_modules": self.total_modules,
            "strikes": self.strikes,
            "max_strikes": MAX_STRIKES,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
        }
        self._record_event(event)
        return dict(event)

    def resign_human(self) -> None:
        """Abort the bomb defusal session as failed."""
        if self.finished:
            raise ValueError("本局拆弹已经结束")
        self._finish(coop_won=False)
        self._record_event({"action": "resign", "actor": "human", "winner": "failed"})

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe bomb panel state (NEVER exposes armed module solutions)."""
        _ = viewer_is_player  # Physical panel + casing are identical; solutions strictly private.
        return {
            "kind": "bomb_defusal",
            "phase": self.phase,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "draw": self.draw,
            "difficulty": self.difficulty,
            "strikes": self.strikes,
            "max_strikes": MAX_STRIKES,
            "time_limit_seconds": self.time_limit_seconds,
            "remaining_seconds": self.remaining_seconds,
            "serial_number": self.serial_number,
            "batteries": self.batteries,
            "indicator_code": self.indicator_code,
            "modules": [
                mod.public_view(reveal_solution=self.finished)
                for mod in self._modules
            ],
            "disarmed_count": self.disarmed_count,
            "total_modules": self.total_modules,
            "last_brief": dict(self.last_brief) if self.last_brief else None,
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(item) for item in self.history[-24:]],
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    def _get_module(self, module_index: int) -> BombModule:
        if not _is_strict_int(module_index) or not (0 <= module_index < len(self._modules)):
            raise ValueError("模块编号超出范围")
        return self._modules[module_index]

    def _finish(self, *, coop_won: bool, now: float | None = None) -> None:
        self.phase = "finished"
        self.finished = True
        self.coop_won = bool(coop_won)
        self.winner = "team" if self.coop_won else "failed"
        self.ended_at = time.time() if now is None else float(now)

    def _build_modules(self) -> list[BombModule]:
        count = MODULE_COUNT_BY_DIFFICULTY[self.difficulty]
        kinds_pool: list[ModuleKind] = ["wires", "keypad", "frequency", "led_sequence"]
        if count == 3:
            chosen: list[ModuleKind] = ["wires", "keypad", "frequency"]
        elif count == 4:
            chosen = list(kinds_pool)
        else:
            extra: ModuleKind = secrets.choice(("wires", "keypad", "led_sequence"))
            chosen = [*kinds_pool, extra]
        _secure_shuffle(chosen)
        modules: list[BombModule] = []
        for idx, kind in enumerate(chosen):
            if kind == "wires":
                modules.append(self._make_wires_module(idx))
            elif kind == "keypad":
                modules.append(self._make_keypad_module(idx))
            elif kind == "frequency":
                modules.append(self._make_frequency_module(idx))
            else:
                modules.append(self._make_led_module(idx))
        return modules

    def _make_wires_module(self, idx: int) -> BombModule:
        wire_count = secrets.choice((4, 5, 6))
        colors = [WIRE_COLORS[secrets.randbelow(len(WIRE_COLORS))][0] for _ in range(wire_count)]
        safe_idx, rule_text = _solve_wires(colors, self.serial_number)
        wires_state = [
            {
                "index": i,
                "color": c,
                "label": WIRE_LABEL_MAP[c],
                "cut": False,
            }
            for i, c in enumerate(colors)
        ]
        brief = f"【模块 {idx + 1} · 导线手册】核对序列号「{self.serial_number}」：{rule_text}。"
        return BombModule(
            index=idx,
            kind="wires",
            title="导线阵列",
            state={"wires": wires_state, "wire_count": wire_count},
            solution=safe_idx,
            manual_brief=brief,
        )

    def _make_keypad_module(self, idx: int) -> BombModule:
        table_idx = self.batteries % len(KEYPAD_TABLES)
        master_order = KEYPAD_TABLES[table_idx]
        picked = list(master_order)
        _secure_shuffle(picked)
        chosen_four = picked[:4]
        solution = [sym for sym in master_order if sym in chosen_four]
        display = list(chosen_four)
        _secure_shuffle(display)
        keys_state = [
            {
                "index": i,
                "symbol": sym,
                "name": RUNE_NAME_MAP[sym],
                "pressed": False,
            }
            for i, sym in enumerate(display)
        ]
        seq_text = " → ".join(f"{sym}({RUNE_NAME_MAP[sym]})" for sym in solution)
        brief = (
            f"【模块 {idx + 1} · 符文手册】本机电池数为 {self.batteries} 节（对应符文表 #{table_idx + 1}），"
            f"请按严格顺序依次按下：{seq_text}。"
        )
        return BombModule(
            index=idx,
            kind="keypad",
            title="符文键盘",
            state={"keys": keys_state, "pressed_order": []},
            solution=solution,
            manual_brief=brief,
        )

    def _make_frequency_module(self, idx: int) -> BombModule:
        callsign = secrets.choice(tuple(CALLSIGN_FREQUENCIES.keys()))
        low_f, high_f = CALLSIGN_FREQUENCIES[callsign]
        target_freq = high_f if self.batteries >= 3 else low_f
        distractors = [f for f in ALL_FREQUENCIES if abs(f - target_freq) > 1e-6]
        _secure_shuffle(distractors)
        options = sorted([target_freq, *distractors[:4]])
        battery_rule = "电池 ≥ 3 节取高频段" if self.batteries >= 3 else "电池 ≤ 2 节取低频段"
        brief = (
            f"【模块 {idx + 1} · 无线电手册】呼号「{callsign}」且当前电池 {self.batteries} 节"
            f"（{battery_rule}），目标频率已锁定为 {target_freq:.3f} MHz，调准后点击锁定即可。"
        )
        return BombModule(
            index=idx,
            kind="frequency",
            title="无线电调频",
            state={
                "callsign": callsign,
                "frequencies": options,
                "current_index": 0,
                "locked_frequency": None,
            },
            solution=target_freq,
            manual_brief=brief,
        )

    def _make_led_module(self, idx: int) -> BombModule:
        # Pick 4 LED colors ensuring at least 1 switch is ON so player must toggle.
        colors: list[str] = []
        solution: list[bool] = [False, False, False, False]
        for _attempt in range(30):
            colors = [LED_COLORS[secrets.randbelow(len(LED_COLORS))][0] for _ in range(4)]
            solution = _solve_led_switches(
                colors, self.serial_number, self.batteries, self.indicator_code
            )
            if any(solution):
                break
        if not any(solution):
            # Guaranteed ON since emerald (even batteries) and amber (odd batteries) cover all cases.
            colors = ["emerald", "amber", "ruby", "sapphire"]
            solution = _solve_led_switches(
                colors, self.serial_number, self.batteries, self.indicator_code
            )

        leds_state = [
            {"index": i, "color": c, "label": LED_LABEL_MAP[c]}
            for i, c in enumerate(colors)
        ]
        on_list = [f"第 {i + 1} 位" for i, flag in enumerate(solution) if flag]
        off_list = [f"第 {i + 1} 位" for i, flag in enumerate(solution) if not flag]
        on_txt = "、".join(on_list) if on_list else "无"
        off_txt = "、".join(off_list) if off_list else "无"
        brief = (
            f"【模块 {idx + 1} · 信号灯手册】核对电池({self.batteries})、序列号({self.serial_number})与指示牌({self.indicator_code})："
            f"请将【{on_txt}】拨至「开(ON)」，【{off_txt}】保持「关(OFF)」，然后提交开关阵列。"
        )
        return BombModule(
            index=idx,
            kind="led_sequence",
            title="信号灯开关",
            state={"leds": leds_state, "switches": [False, False, False, False]},
            solution=solution,
            manual_brief=brief,
        )

    def _handle_wires(self, mod: BombModule, payload: dict[str, Any]) -> dict[str, Any]:
        raw = payload.get("wire_index", payload.get("index", payload.get("cut_wire")))
        if not _is_strict_int(raw):
            raise ValueError("请指定要剪断的导线编号")
        wires = mod.state["wires"]
        if not (0 <= raw < len(wires)):
            raise ValueError("导线编号超出范围")
        if wires[raw]["cut"]:
            raise ValueError("这根导线已经被剪断了")
        wires[raw]["cut"] = True
        correct = raw == mod.solution
        if correct:
            mod.disarmed = True
        return {"op": "cut_wire", "wire_index": raw, "correct": correct}

    def _handle_keypad(self, mod: BombModule, payload: dict[str, Any]) -> dict[str, Any]:
        keys = mod.state["keys"]
        symbol = payload.get("symbol")
        key_index = payload.get("key_index", payload.get("index"))
        if symbol is None and _is_strict_int(key_index):
            if not (0 <= key_index < len(keys)):
                raise ValueError("符文按键编号超出范围")
            symbol = keys[key_index]["symbol"]
        if not isinstance(symbol, str) or symbol not in RUNE_NAME_MAP:
            raise ValueError("无效的符文按键")

        target_key = next((k for k in keys if k["symbol"] == symbol), None)
        if target_key is None:
            raise ValueError("当前模块不包含该符文")
        if target_key["pressed"]:
            raise ValueError("该符文已经被按下")

        pressed_order: list[str] = mod.state["pressed_order"]
        expected = mod.solution[len(pressed_order)]
        correct = symbol == expected
        if correct:
            target_key["pressed"] = True
            pressed_order.append(symbol)
            if len(pressed_order) == len(mod.solution):
                mod.disarmed = True
        return {"op": "press_key", "symbol": symbol, "correct": correct}

    def _handle_frequency(
        self, mod: BombModule, payload: dict[str, Any]
    ) -> dict[str, Any]:
        freqs: list[float] = mod.state["frequencies"]
        freq_index = payload.get("freq_index", payload.get("index"))
        raw_freq = payload.get("frequency")

        if _is_strict_int(freq_index):
            if not (0 <= freq_index < len(freqs)):
                raise ValueError("频率档位超出范围")
            chosen_idx = freq_index
            chosen_freq = freqs[chosen_idx]
        elif isinstance(raw_freq, (int, float)) and not isinstance(raw_freq, bool):
            val = float(raw_freq)
            match_idx = next(
                (i for i, f in enumerate(freqs) if abs(f - val) < 1e-4), -1
            )
            if match_idx < 0:
                raise ValueError("该频率不在当前面板可选频段内")
            chosen_idx = match_idx
            chosen_freq = freqs[chosen_idx]
        else:
            raise ValueError("请提供有效的频率或频段索引")

        mod.state["current_index"] = chosen_idx
        correct = abs(chosen_freq - float(mod.solution)) < 1e-4
        if correct:
            mod.state["locked_frequency"] = chosen_freq
            mod.disarmed = True
        return {"op": "lock_frequency", "frequency": chosen_freq, "correct": correct}

    def _handle_led_sequence(
        self, mod: BombModule, payload: dict[str, Any]
    ) -> dict[str, Any]:
        raw = payload.get("switches")
        if not isinstance(raw, list) or len(raw) != 4:
            raise ValueError("开关阵列必须是长度为 4 的布尔列表")
        switches = [bool(v) for v in raw]
        mod.state["switches"] = list(switches)
        correct = switches == list(mod.solution)
        if correct:
            mod.disarmed = True
        return {"op": "submit_switches", "switches": switches, "correct": correct}

    def _record_event(self, event: dict[str, Any]) -> None:
        self.last_event = dict(event)
        self.history.append(dict(event))
        del self.history[:-48]
