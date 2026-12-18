from __future__ import annotations

import random
import re
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

Difficulty = Literal["easy", "normal", "hard"]
EscapeRole = Literal["navigator", "operator"]

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

MIN_PLAYERS = 2
MAX_PLAYERS = 2
DEFAULT_PLAYERS = 2
MAX_MISTAKES = 5
MAX_EVENTS = 80
MAX_COMMS_LEN = 240

_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# ======================================================================
# Celestial Chamber Constants
# ======================================================================

ASTRAL_RUNES: tuple[tuple[str, str], ...] = (
    ("☉", "日轮"),
    ("☽", "银月"),
    ("★", "北辰"),
    ("✦", "星芒"),
    ("◈", "星棱"),
    ("⟐", "菱镜"),
    ("▲", "星塔"),
    ("❖", "星花"),
)
RUNE_SYMBOLS: tuple[str, ...] = tuple(sym for sym, _ in ASTRAL_RUNES)
RUNE_NAME_MAP: dict[str, str] = dict(ASTRAL_RUNES)

ZODIAC_CONSTELLATIONS: tuple[tuple[str, str], ...] = (
    ("cygnus", "天鹅座 · Cygnus"),
    ("orion", "猎户座 · Orion"),
    ("lyra", "天琴座 · Lyra"),
    ("cassiopeia", "仙后座 · Cassiopeia"),
    ("scorpius", "天蝎座 · Scorpius"),
    ("gemini", "双子座 · Gemini"),
)

PRISM_CRYSTALS: tuple[tuple[str, str, int], ...] = (
    ("crimson", "红晶", 11),
    ("azure", "蓝晶", 17),
    ("gold", "金晶", 23),
    ("emerald", "翠晶", 29),
    ("violet", "紫晶", 37),
    ("silver", "银晶", 43),
)
CRYSTAL_WATTAGE_MAP: dict[str, int] = {zh: w for _, zh, w in PRISM_CRYSTALS}
CRYSTAL_ID_TO_ZH: dict[str, str] = {cid: zh for cid, zh, _ in PRISM_CRYSTALS}

CIRCUIT_SCHEMATIC_IDS: tuple[str, ...] = ("ALPHA", "BETA", "GAMMA", "DELTA")

PLANETARY_ORBS: tuple[tuple[str, str, str], ...] = (
    ("orb_0", "炽星石", "crimson"),
    ("orb_1", "潮汐核", "azure"),
    ("orb_2", "翡翠晶", "emerald"),
    ("orb_3", "琥珀核", "amber"),
)
ORB_MASS_POOL: tuple[int, ...] = (1, 2, 4, 8)  # Binary basis => mathematically unique subset sums!

ORBITAL_RINGS: tuple[dict[str, Any], ...] = (
    {"ring": 0, "name": "内环", "multiplier": 1},
    {"ring": 1, "name": "中环", "multiplier": 2},
    {"ring": 2, "name": "外环", "multiplier": 3},
)

CALIBRATION_SEALS: tuple[tuple[str, str], ...] = (
    ("EQUINOX", "春分星印 · EQUINOX"),
    ("SOLSTICE", "至日星印 · SOLSTICE"),
    ("ECLIPSE", "星蚀封印 · ECLIPSE"),
    ("ZENITH", "天顶星印 · ZENITH"),
)

CHAMBER_META: tuple[dict[str, Any], ...] = (
    {
        "index": 0,
        "phase": "chamber_1",
        "kind": "rune_lock",
        "title": "第一密室 · 星盘符文锁",
        "subtitle": "对照星图星座密码表与旋转规则，破译 4 枚星盘符文",
    },
    {
        "index": 1,
        "phase": "chamber_2",
        "kind": "prism_circuit",
        "title": "第二密室 · 棱镜电路阵",
        "subtitle": "依据星图蓝图回路与覆写规则，精准切换 6 路棱镜开关",
    },
    {
        "index": 2,
        "phase": "chamber_3",
        "kind": "gravity_scale",
        "title": "第三密室 · 引力天平仪",
        "subtitle": "结合星核质量表与轨道力矩目标，配平 4 颗星核至 3 道星环",
    },
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _sanitize_text(raw: Any, max_len: int = MAX_COMMS_LEN) -> str:
    text = str(raw or "")
    text = _CTRL_RE.sub("", text)
    text = " ".join(text.replace("\r", " ").replace("\n", " ").replace("\t", " ").split())
    if len(text) > max_len:
        return text[:max_len]
    return text


@dataclass(slots=True)
class EscapePlayer:
    """One player seat in MirrorEscapeGame."""

    id: str
    name: str
    is_ai: bool
    role: EscapeRole
    visitor_number: int | None = None

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "is_ai": self.is_ai,
            "role": self.role,
            "role_zh": "星图领航员" if self.role == "navigator" else "机关操作员",
            "visitor_number": self.visitor_number,
        }


def _parse_players(
    players: Sequence[Mapping[str, Any]],
    *,
    swap_roles: bool = False,
) -> list[EscapePlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("players 必须是包含 2 名玩家的列表")  # noqa: TRY004
    if len(players) != 2:
        raise ValueError("星穹镜像密室严格需要恰好 2 名玩家（1 名星图领航员 + 1 名机关操作员）")

    roles: tuple[EscapeRole, EscapeRole] = (
        ("operator", "navigator") if swap_roles else ("navigator", "operator")
    )
    parsed: list[EscapePlayer] = []
    seen: set[str] = set()
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家数据格式无效")  # noqa: TRY004
        is_ai = bool(raw.get("is_ai", False))
        vnum_raw = raw.get("visitor_number")
        vnum = int(vnum_raw) if _is_strict_int(vnum_raw) else None
        explicit = str(
            raw.get("id") or raw.get("player_id") or raw.get("seat_id") or ""
        ).strip()
        if explicit:
            pid = explicit
        elif vnum is not None:
            pid = f"p{vnum}"
        else:
            pid = f"ai_{idx + 1}" if is_ai else f"p{idx + 1}"
        if pid in seen:
            raise ValueError(f"玩家 ID 重复: {pid!r}")
        seen.add(pid)
        name = _sanitize_text(raw.get("name") or pid, max_len=32) or pid
        parsed.append(
            EscapePlayer(
                id=pid,
                name=name,
                is_ai=is_ai,
                role=roles[idx],
                visitor_number=vnum,
            )
        )
    return parsed


# ======================================================================
# Deterministic Chamber Builders (100% Solvable & Mathematically Unique)
# ======================================================================


def _build_chamber_1(rng: random.Random) -> dict[str, Any]:
    """Chamber 1: 星盘符文锁 — 4-symbol sequence decoded from zodiac blueprint."""
    cipher_table: list[dict[str, Any]] = []
    used_seqs: set[tuple[str, ...]] = set()
    for zid, zname in ZODIAC_CONSTELLATIONS:
        while True:
            seq = tuple(rng.sample(RUNE_SYMBOLS, 4))
            if seq not in used_seqs:
                used_seqs.add(seq)
                break
        cipher_table.append(
            {
                "zodiac_id": zid,
                "zodiac_name": zname,
                "base_runes": list(seq),
            }
        )

    active_row = rng.choice(cipher_table)
    star_magnitude = rng.randint(1, 4)
    dial_orientation = rng.choice(["clockwise", "counterclockwise"])
    shift = (star_magnitude - 1) % 4
    base = active_row["base_runes"]
    shifted = base[shift:] + base[:shift]
    solution = list(reversed(shifted)) if dial_orientation == "counterclockwise" else list(shifted)

    return {
        "index": 0,
        "kind": "rune_lock",
        "title": CHAMBER_META[0]["title"],
        "subtitle": CHAMBER_META[0]["subtitle"],
        # Navigator-ONLY blueprint data
        "blueprint": {
            "kind": "rune_lock",
            "title": "星穹档案 · 星座符文译码表",
            "zodiac_cipher_table": cipher_table,
            "rune_legend": [{"symbol": sym, "name": zh} for sym, zh in ASTRAL_RUNES],
            "rules": [
                "1. 询问操作员星盘边缘刻着的「星座名称」、点亮的「星等颗数 M（1~4）」与「旋转方向」。",
                "2. 在星座密码表中找到该星座的 4 枚基础符文，将其整体循环左移 (M - 1) 位。",
                "3. 若方向为「逆时针」，再将 4 枚符文顺序整体反转；若为「顺时针」则保持不变。",
                "4. 将最终 4 枚符文按序告知操作员填入星盘锁并提交！",
            ],
        },
        # Operator-ONLY physical control panel metadata (static markings)
        "panel_markings": {
            "zodiac_id": active_row["zodiac_id"],
            "zodiac_name": active_row["zodiac_name"],
            "star_magnitude": star_magnitude,
            "dial_orientation": dial_orientation,
            "dial_orientation_zh": "顺时针" if dial_orientation == "clockwise" else "逆时针",
        },
        # Live mutable operator panel state
        "state": {
            "input_slots": ["", "", "", ""],
        },
        # Authoritative hidden solution
        "solution": {
            "runes": solution,
        },
    }


def _build_chamber_2(rng: random.Random) -> dict[str, Any]:
    """Chamber 2: 棱镜电路阵 — 6 astral switches matching blueprint schematic & flux."""
    crystals_zh = [zh for _, zh, _ in PRISM_CRYSTALS]
    panel_crystals = list(crystals_zh)
    rng.shuffle(panel_crystals)

    schematics: list[dict[str, Any]] = []
    used_pairs: set[tuple[frozenset[str], frozenset[str]]] = set()
    for code in CIRCUIT_SCHEMATIC_IDS:
        while True:
            on_single = sorted(rng.sample(crystals_zh, 3))
            on_dual = sorted(rng.sample(crystals_zh, 4))
            pair_key = (frozenset(on_single), frozenset(on_dual))
            if pair_key not in used_pairs:
                used_pairs.add(pair_key)
                break
        schematics.append(
            {
                "circuit_code": code,
                "on_colors_single": on_single,
                "on_colors_dual": on_dual,
            }
        )

    active_schematic = rng.choice(schematics)
    relay_mode = rng.choice(["single", "dual"])
    required_colors = (
        set(active_schematic["on_colors_single"])
        if relay_mode == "single"
        else set(active_schematic["on_colors_dual"])
    )
    sol_switches = [panel_crystals[i] in required_colors for i in range(6)]
    # Deterministic Mirror Override Rule: if S1 and S6 share the same state, flip S3
    override_triggered = sol_switches[0] == sol_switches[5]
    if override_triggered:
        sol_switches[2] = not sol_switches[2]
    target_flux = sum(
        CRYSTAL_WATTAGE_MAP[panel_crystals[i]] for i in range(6) if sol_switches[i]
    )

    return {
        "index": 1,
        "kind": "prism_circuit",
        "title": CHAMBER_META[1]["title"],
        "subtitle": CHAMBER_META[1]["subtitle"],
        "blueprint": {
            "kind": "prism_circuit",
            "title": "星穹档案 · 棱镜回路蓝图",
            "schematics": schematics,
            "crystal_wattages": [
                {"crystal": zh, "color_id": cid, "flux": w}
                for cid, zh, w in PRISM_CRYSTALS
            ],
            "override_rule": "镜像覆写规则：按基础色表设定后，若 S1 与 S6 处于相同状态（同开或同关），则必须将 S3 开关状态翻转！",
            "rules": [
                "1. 询问操作员控制台的「回路代号（ALPHA/BETA/GAMMA/DELTA）」、「稳压模式（单频稳压/双频共振）」及 S1~S6 对应的晶石颜色。",
                "2. 根据蓝图找出对应模式下需要开启的晶石颜色，初步确定 S1~S6 的开关组合。",
                "3. 检查镜像覆写规则：若初步组合中 S1 与 S6 同开或同关，则翻转 S3 状态。",
                "4. 可用晶石通量表求和核对操作员面板的实时通量读数，确认无误后锁定电路！",
            ],
        },
        "panel_markings": {
            "circuit_code": active_schematic["circuit_code"],
            "relay_mode": relay_mode,
            "relay_mode_zh": "单频稳压" if relay_mode == "single" else "双频共振",
            "switch_crystals": [
                {
                    "index": i,
                    "code": f"S{i + 1}",
                    "crystal": panel_crystals[i],
                }
                for i in range(6)
            ],
        },
        "state": {
            "switches": [False] * 6,
        },
        "solution": {
            "switches": sol_switches,
            "target_flux": target_flux,
            "override_triggered": override_triggered,
        },
    }


def _build_chamber_3(rng: random.Random) -> dict[str, Any]:
    """Chamber 3: 引力天平仪 — 4 binary-mass planetary orbs across 3 orbital rings."""
    masses = list(ORB_MASS_POOL)
    rng.shuffle(masses)
    orb_masses: dict[str, int] = {
        PLANETARY_ORBS[i][0]: masses[i] for i in range(4)
    }

    # Generate 4 distinct valid orbital assignments (using all 3 rings or at least 2 distinct rings)
    valid_patterns: list[tuple[int, int, int, int]] = []
    for r0 in range(3):
        for r1 in range(3):
            for r2 in range(3):
                for r3 in range(3):
                    pat = (r0, r1, r2, r3)
                    if len(set(pat)) == 3:  # All 3 orbital rings hold at least 1 orb!
                        valid_patterns.append(pat)

    chosen_pats = rng.sample(valid_patterns, len(CALIBRATION_SEALS))
    seal_blueprints: list[dict[str, Any]] = []
    pat_by_seal: dict[str, list[int]] = {}
    for (seal_id, seal_name), pat in zip(CALIBRATION_SEALS, chosen_pats):
        ring_masses = [0, 0, 0]
        for orb_idx, ring_idx in enumerate(pat):
            ring_masses[ring_idx] += masses[orb_idx]
        torques = [ring_masses[0] * 1, ring_masses[1] * 2, ring_masses[2] * 3]
        seal_blueprints.append(
            {
                "seal_id": seal_id,
                "seal_name": seal_name,
                "target_torques": {
                    "inner": torques[0],
                    "middle": torques[1],
                    "outer": torques[2],
                },
                "target_torques_list": torques,
            }
        )
        pat_by_seal[seal_id] = list(pat)

    active_seal = rng.choice(seal_blueprints)
    sol_rings = pat_by_seal[active_seal["seal_id"]]

    return {
        "index": 2,
        "kind": "gravity_scale",
        "title": CHAMBER_META[2]["title"],
        "subtitle": CHAMBER_META[2]["subtitle"],
        "blueprint": {
            "kind": "gravity_scale",
            "title": "星穹档案 · 引力星核质量与力矩表",
            "orb_mass_table": [
                {
                    "id": oid,
                    "name": oname,
                    "color": ocolor,
                    "mass": orb_masses[oid],
                }
                for oid, oname, ocolor in PLANETARY_ORBS
            ],
            "ring_multipliers": [dict(r) for r in ORBITAL_RINGS],
            "seal_blueprints": seal_blueprints,
            "rules": [
                "1. 询问操作员天平底座铭刻的「校准星印代号（EQUINOX/SOLSTICE/ECLIPSE/ZENITH）」。",
                "2. 查看该星印所需的内环(×1)、中环(×2)、外环(×3)目标力矩，分别除以对应倍率得到各环所需质量之和。",
                "3. 4 颗星核质量为 1/2/4/8 星吨，任一组合质量之和唯一！据此唯一确定每颗星核所属轨道环。",
                "4. 告知操作员将 4 颗星核放上对应轨道环并锁定引力校准，开启最终星门！",
            ],
        },
        "panel_markings": {
            "seal_id": active_seal["seal_id"],
            "seal_name": active_seal["seal_name"],
            "orbs": [
                {"id": oid, "name": oname, "color": ocolor}
                for oid, oname, ocolor in PLANETARY_ORBS
            ],
            "rings": [dict(r) for r in ORBITAL_RINGS],
        },
        "state": {
            "orb_rings": [-1, -1, -1, -1],
        },
        "solution": {
            "orb_rings": sol_rings,
            "target_torques": list(active_seal["target_torques_list"]),
            "orb_masses": dict(orb_masses),
        },
    }


class MirrorEscapeGame:
    """Authoritative Asymmetric 2-Player Cooperative Escape Room (星穹镜像密室).

    - Role 0 (``navigator`` 星图领航员): sees ONLY the Starlight Blueprint & Cipher Reference.
    - Role 1 (``operator`` 机关操作员): sees ONLY the Interactive Control Panel & live state.

    STRICT ASYMMETRY INVARIANT:
    - ``to_dict(navigator_id)`` has ``blueprint != None`` and ``control_panel is None``,
      and NEVER contains Operator's panel markings, live inputs, or chamber solutions.
    - ``to_dict(operator_id)`` has ``control_panel != None`` and ``blueprint is None``,
      and NEVER contains Navigator's blueprint tables, target flux/torques, orb masses,
      or chamber solutions.
    - ``to_dict("")`` (spectator) has BOTH ``blueprint is None`` and ``control_panel is None``.
    """

    GAME_TYPE: str = "mirror_escape"
    GAME_KIND: str = "multi"
    TITLE_ZH: str = "星穹镜像密室"
    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_PLAYERS: int = DEFAULT_PLAYERS
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = True

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        difficulty: str = "normal",
        seed: int | None = None,
        swap_roles: bool = False,
        **kwargs: Any,
    ) -> None:
        del kwargs
        norm_diff = str(difficulty or "normal").strip().lower()
        if norm_diff not in VALID_DIFFICULTIES:
            raise ValueError(f"difficulty 必须是 easy / normal / hard，收到: {difficulty!r}")

        self.game_type: str = self.GAME_TYPE
        self.difficulty: str = norm_diff
        self.mode: str = "coop"
        self.finished: bool = False
        self.coop_won: bool = False
        self.winner: str = ""
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.events: list[dict[str, Any]] = []
        self._seq: int = 0

        self._seed: int = int(seed) if seed is not None else secrets.randbits(32)
        self._rng = random.Random(self._seed)

        self._players: list[EscapePlayer] = _parse_players(players, swap_roles=bool(swap_roles))
        self._player_map: dict[str, EscapePlayer] = {p.id: p for p in self._players}
        self._navigator: EscapePlayer = next(p for p in self._players if p.role == "navigator")
        self._operator: EscapePlayer = next(p for p in self._players if p.role == "operator")

        self.max_mistakes: int = MAX_MISTAKES
        self.mistakes: int = 0
        self.chamber_index: int = 0
        self.chambers_cleared: int = 0
        self.phase: str = CHAMBER_META[0]["phase"]

        self._chambers: list[dict[str, Any]] = [
            _build_chamber_1(self._rng),
            _build_chamber_2(self._rng),
            _build_chamber_3(self._rng),
        ]

        # Shared walkie-talkie comms log
        self._comms_log: list[dict[str, Any]] = []

        # Per-chamber AI coordination state (prevents any infinite loop)
        self._op_reported: bool = False
        self._nav_brief_stage: int = 0
        self._nav_clue_requested: bool = False
        self._pending_directive: dict[str, Any] | None = None

        self.status_text: str = (
            f"星穹镜像密室开启！{self._navigator.name}（星图领航员）与 {self._operator.name}（机关操作员）"
            f"正面对【{self._chambers[0]['title']}】，请通过星波通讯协作破解三道星门！"
        )
        self._push_event("start", "system", self.status_text, chamber=1)

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _current_chamber(self) -> dict[str, Any]:
        return self._chambers[self.chamber_index]

    def _push_event(self, kind: str, actor: str, text: str, **extra: Any) -> dict[str, Any]:
        self._seq += 1
        ev: dict[str, Any] = {
            "seq": self._seq,
            "kind": kind,
            "actor": actor,
            "text": text,
        }
        ev.update(extra)
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            self.events = self.events[-MAX_EVENTS:]
        return ev

    def _push_comms(
        self,
        sender: EscapePlayer,
        message: str,
        *,
        kind: str = "signal",
    ) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "index": len(self._comms_log) + 1,
            "chamber": self.chamber_index + 1,
            "sender_id": sender.id,
            "sender_name": sender.name,
            "sender_role": sender.role,
            "kind": kind,
            "message": message,
        }
        self._comms_log.append(entry)
        return entry

    def _reset_chamber_ai_flags(self) -> None:
        self._op_reported = False
        self._nav_brief_stage = 0
        self._nav_clue_requested = False
        self._pending_directive = None

    def _finish(self, *, coop_won: bool, status_text: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.coop_won = coop_won
        self.winner = "team" if coop_won else "failed"
        self.winner_ids = [p.id for p in self._players] if coop_won else []
        self.status_text = status_text
        self._push_event("finish", self.winner, status_text, coop_won=coop_won)

    def _compute_chamber2_flux(self, chamber: dict[str, Any]) -> int:
        switches = chamber["state"]["switches"]
        crystals = chamber["panel_markings"]["switch_crystals"]
        return sum(
            CRYSTAL_WATTAGE_MAP[crystals[i]["crystal"]]
            for i in range(6)
            if switches[i]
        )

    def _record_mistake(self, reason: str) -> dict[str, Any]:
        self.mistakes += 1
        stability_left = max(0, self.max_mistakes - self.mistakes)
        if self.mistakes >= self.max_mistakes:
            self._finish(
                coop_won=False,
                status_text=f"{reason} 稳定度归零，镜像密室坍塌！未能逃脱。",
            )
            return {
                "ok": True,
                "action": "submit_chamber",
                "unlocked": False,
                "mistakes": self.mistakes,
                "stability": 0,
                "finished": True,
                "winner": self.winner,
            }

        # Prompt AI navigator to provide clearer help if operator is human
        if self._navigator.is_ai and not self._operator.is_ai:
            self._nav_clue_requested = True

        self.status_text = f"{reason} 密室稳定度下降（剩余 {stability_left}/{self.max_mistakes}）！"
        self._push_event(
            "mistake",
            self._operator.id,
            self.status_text,
            chamber=self.chamber_index + 1,
            mistakes=self.mistakes,
        )
        return {
            "ok": True,
            "action": "submit_chamber",
            "unlocked": False,
            "mistakes": self.mistakes,
            "stability": stability_left,
            "finished": False,
            "winner": self.winner,
        }

    def _unlock_current_chamber(self) -> dict[str, Any]:
        cleared_title = self._current_chamber()["title"]
        self.chambers_cleared += 1
        if self.chamber_index + 1 >= len(self._chambers):
            self._finish(
                coop_won=True,
                status_text=(
                    f"【{cleared_title}】解锁！三道星穹镜像密室全部突破，"
                    f"{self._navigator.name} 与 {self._operator.name} 默契逃生成功！"
                ),
            )
            return {
                "ok": True,
                "action": "submit_chamber",
                "unlocked": True,
                "chamber_cleared": 3,
                "finished": True,
                "winner": self.winner,
            }

        self.chamber_index += 1
        self.phase = CHAMBER_META[self.chamber_index]["phase"]
        self._reset_chamber_ai_flags()
        next_title = self._current_chamber()["title"]
        self.status_text = f"【{cleared_title}】破解成功！星门开启，进入【{next_title}】！"
        self._push_event(
            "chamber_unlocked",
            self._operator.id,
            self.status_text,
            cleared_chamber=self.chamber_index,
            next_chamber=self.chamber_index + 1,
        )
        return {
            "ok": True,
            "action": "submit_chamber",
            "unlocked": True,
            "chamber_cleared": self.chamber_index,
            "next_phase": self.phase,
            "finished": False,
            "winner": self.winner,
        }

    # ------------------------------------------------------------------
    # Public V20 Multi Contract
    # ------------------------------------------------------------------

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        pending = self.pending_ai_ids()
        if pending:
            return pending[0]
        # When waiting on humans: if human is navigator & operator is AI, it's navigator's turn to direct
        if not self._navigator.is_ai and self._operator.is_ai:
            return self._navigator.id
        return self._operator.id

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        nav = self._navigator
        op = self._operator

        # 1. If AI Operator has a directive ready from Navigator, execute & submit it!
        if op.is_ai and self._pending_directive is not None:
            return [op.id]

        # 2. If AI Operator hasn't reported the visible control panel markings yet, report first!
        if op.is_ai and not self._op_reported:
            return [op.id]

        # 3. If AI Navigator needs to brief (initial clue, requested clue, or driving an AI Operator)
        if nav.is_ai:
            if op.is_ai and self._op_reported and self._pending_directive is None:
                return [nav.id]
            if (not op.is_ai) and (self._nav_brief_stage == 0 or self._nav_clue_requested):
                return [nav.id]

        return []

    def takeover_player_as_ai(self, pid: str) -> bool:
        key = str(pid or "").strip()
        player = self._player_map.get(key)
        if player is None:
            return False
        if not player.is_ai:
            player.is_ai = True
            self._push_event(
                "ai_takeover",
                player.id,
                f"{player.name}（{'星图领航员' if player.role == 'navigator' else '机关操作员'}）已由星灵 AI 接管协作。",
                player_id=player.id,
            )
        return True

    def apply_action(self, actor_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("payload 必须是 JSON 对象")  # noqa: TRY004
        actor_key = str(actor_id or "").strip()
        player = self._player_map.get(actor_key)
        if player is None:
            raise ValueError(f"未知的玩家 actor_id: {actor_id!r}")
        if self.finished:
            raise ValueError("本局星穹镜像密室已结束")

        action = str(payload.get("action") or "").strip().lower()
        if not action:
            raise ValueError("缺少 action 字段")

        if action == "resign":
            self._finish(
                coop_won=False,
                status_text=f"{player.name} 触发紧急撤离，本次密室逃脱终止。",
            )
            return {
                "ok": True,
                "action": "resign",
                "actor": player.id,
                "finished": True,
                "winner": self.winner,
            }

        if action == "send_signal":
            msg = _sanitize_text(payload.get("message") or "")
            if not msg:
                raise ValueError("通讯消息不能为空")
            self.move_count += 1
            entry = self._push_comms(player, msg, kind="signal")
            self._push_event("comms", player.id, f"{player.name}：{msg}")
            return {"ok": True, "action": "send_signal", "comms": entry, "finished": False}

        if action == "request_clue":
            if player.role != "operator":
                raise ValueError("仅机关操作员可向领航员请求星图提示")
            self.move_count += 1
            self._nav_clue_requested = True
            entry = self._push_comms(player, "领航员，请求再核对一次当前密室的星图解码提示！", kind="request")
            self._push_event("request_clue", player.id, f"{player.name} 请求星图领航提示")
            return {"ok": True, "action": "request_clue", "comms": entry, "finished": False}

        if action == "send_directive":
            if player.role != "navigator":
                raise ValueError("仅星图领航员可下达解码指令")
            return self._action_send_directive(player, payload)

        # All physical control panel actions belong STRICTLY to the Operator!
        if player.role != "operator":
            raise ValueError("星图领航员无法直接触碰机关室面板，请通过通讯指导操作员！")

        chamber = self._current_chamber()
        kind = chamber["kind"]

        if kind == "rune_lock":
            if action == "press_rune":
                return self._op_press_rune(chamber, payload)
            if action == "set_rune_slot":
                return self._op_set_rune_slot(chamber, payload)
            if action == "set_runes":
                return self._op_set_runes(chamber, payload)
            if action == "clear_runes":
                return self._op_clear_runes(chamber)
            if action in ("submit_chamber", "submit_runes"):
                return self._op_submit_chamber_1(chamber, payload)
            raise ValueError(f"第一密室不支持操作: {action!r}")

        if kind == "prism_circuit":
            if action == "toggle_switch":
                return self._op_toggle_switch(chamber, payload)
            if action == "set_switches":
                return self._op_set_switches(chamber, payload)
            if action in ("submit_chamber", "submit_switches"):
                return self._op_submit_chamber_2(chamber, payload)
            raise ValueError(f"第二密室不支持操作: {action!r}")

        if kind == "gravity_scale":
            if action == "place_orb":
                return self._op_place_orb(chamber, payload)
            if action == "set_orb_rings":
                return self._op_set_orb_rings(chamber, payload)
            if action in ("submit_chamber", "submit_gravity"):
                return self._op_submit_chamber_3(chamber, payload)
            raise ValueError(f"第三密室不支持操作: {action!r}")

        raise ValueError(f"不支持的操作: {action!r}")

    # ------------------------------------------------------------------
    # Navigator Directive Action
    # ------------------------------------------------------------------

    def _action_send_directive(
        self,
        navigator: EscapePlayer,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        chamber = self._current_chamber()
        kind = chamber["kind"]
        note = _sanitize_text(payload.get("note") or "", max_len=120)

        if kind == "rune_lock":
            raw_runes = payload.get("runes")
            if not isinstance(raw_runes, list) or len(raw_runes) != 4:
                raise ValueError("第一密室指令需提供恰好 4 枚符文 runes")
            runes = [str(r).strip() for r in raw_runes]
            if not all(r in RUNE_NAME_MAP for r in runes):
                raise ValueError("符文列表中包含无效星盘符文")
            directive: dict[str, Any] = {"kind": "rune_lock", "runes": runes}
            desc = " → ".join(f"{r}({RUNE_NAME_MAP[r]})" for r in runes)
            msg = f"【领航解码指令】符文序列：{desc}" + (f"（{note}）" if note else "")
        elif kind == "prism_circuit":
            raw_sw = payload.get("switches")
            if not isinstance(raw_sw, list) or len(raw_sw) != 6 or not all(isinstance(x, bool) for x in raw_sw):
                raise ValueError("第二密室指令需提供长度 6 的布尔开关数组 switches")
            switches = list(raw_sw)
            directive = {"kind": "prism_circuit", "switches": switches}
            on_codes = [f"S{i + 1}" for i, v in enumerate(switches) if v]
            desc = "、".join(on_codes) if on_codes else "全部关闭"
            msg = f"【领航解码指令】开启棱镜开关：{desc}" + (f"（{note}）" if note else "")
        else:
            raw_rings = payload.get("orb_rings")
            if (
                not isinstance(raw_rings, list)
                or len(raw_rings) != 4
                or not all(_is_strict_int(x) and 0 <= int(x) <= 2 for x in raw_rings)
            ):
                raise ValueError("第三密室指令需提供长度 4 的轨道编号数组 orb_rings (0/1/2)")
            orb_rings = [int(x) for x in raw_rings]
            directive = {"kind": "gravity_scale", "orb_rings": orb_rings}
            ring_names = ["内环", "中环", "外环"]
            desc = "，".join(
                f"{PLANETARY_ORBS[i][1]}→{ring_names[orb_rings[i]]}" for i in range(4)
            )
            msg = f"【领航解码指令】引力配平方案：{desc}" + (f"（{note}）" if note else "")

        self.move_count += 1
        self._pending_directive = directive
        entry = self._push_comms(navigator, msg, kind="directive")
        self._push_event("directive", navigator.id, f"{navigator.name} 下达解码指令")
        return {
            "ok": True,
            "action": "send_directive",
            "directive": dict(directive),
            "comms": entry,
            "finished": False,
        }

    # ------------------------------------------------------------------
    # Operator Control Panel Actions
    # ------------------------------------------------------------------

    def _op_press_rune(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        rune = str(payload.get("rune") or "").strip()
        if rune not in RUNE_NAME_MAP:
            raise ValueError(f"无效的星盘符文: {rune!r}")
        slots: list[str] = chamber["state"]["input_slots"]
        try:
            idx = slots.index("")
        except ValueError as exc:
            raise ValueError("4 个符文槽已满，请先清空或覆盖指定槽位") from exc
        slots[idx] = rune
        self.move_count += 1
        return {"ok": True, "action": "press_rune", "slot": idx, "rune": rune, "input_slots": list(slots)}

    def _op_set_rune_slot(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        slot_raw = payload.get("slot")
        if not _is_strict_int(slot_raw) or not (0 <= int(slot_raw) < 4):
            raise ValueError("slot 必须是 0 到 3 的整数")
        rune = str(payload.get("rune") or "").strip()
        if rune != "" and rune not in RUNE_NAME_MAP:
            raise ValueError(f"无效的星盘符文: {rune!r}")
        idx = int(slot_raw)
        chamber["state"]["input_slots"][idx] = rune
        self.move_count += 1
        return {
            "ok": True,
            "action": "set_rune_slot",
            "slot": idx,
            "rune": rune,
            "input_slots": list(chamber["state"]["input_slots"]),
        }

    def _op_set_runes(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        raw = payload.get("runes")
        if not isinstance(raw, list) or len(raw) != 4:
            raise ValueError("runes 必须是长度为 4 的符文列表")
        runes = [str(x).strip() for x in raw]
        if not all(r in RUNE_NAME_MAP for r in runes):
            raise ValueError("runes 包含无效符文")
        chamber["state"]["input_slots"] = runes
        self.move_count += 1
        return {"ok": True, "action": "set_runes", "input_slots": list(runes)}

    def _op_clear_runes(self, chamber: dict[str, Any]) -> dict[str, Any]:
        chamber["state"]["input_slots"] = ["", "", "", ""]
        self.move_count += 1
        return {"ok": True, "action": "clear_runes", "input_slots": ["", "", "", ""]}

    def _op_submit_chamber_1(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        if "runes" in payload and payload["runes"] is not None:
            self._op_set_runes(chamber, payload)
        slots = chamber["state"]["input_slots"]
        if any(not r for r in slots):
            raise ValueError("请先填满全部 4 个符文槽位再锁定提交")
        self.move_count += 1
        if slots == chamber["solution"]["runes"]:
            return self._unlock_current_chamber()
        return self._record_mistake("星盘符文共振失败，顺序与蓝图不符！")

    def _op_toggle_switch(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        idx_raw = payload.get("index")
        if not _is_strict_int(idx_raw) or not (0 <= int(idx_raw) < 6):
            raise ValueError("开关 index 必须是 0 到 5 的整数")
        idx = int(idx_raw)
        chamber["state"]["switches"][idx] = not chamber["state"]["switches"][idx]
        self.move_count += 1
        return {
            "ok": True,
            "action": "toggle_switch",
            "index": idx,
            "on": chamber["state"]["switches"][idx],
            "current_flux": self._compute_chamber2_flux(chamber),
        }

    def _op_set_switches(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        raw = payload.get("switches")
        if not isinstance(raw, list) or len(raw) != 6 or not all(isinstance(x, bool) for x in raw):
            raise ValueError("switches 必须是长度为 6 的布尔列表")
        chamber["state"]["switches"] = list(raw)
        self.move_count += 1
        return {
            "ok": True,
            "action": "set_switches",
            "switches": list(raw),
            "current_flux": self._compute_chamber2_flux(chamber),
        }

    def _op_submit_chamber_2(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        if "switches" in payload and payload["switches"] is not None:
            self._op_set_switches(chamber, payload)
        self.move_count += 1
        if chamber["state"]["switches"] == chamber["solution"]["switches"]:
            return self._unlock_current_chamber()
        return self._record_mistake("棱镜回路通量不匹配，电路过载触发警报！")

    def _op_place_orb(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        ring_raw = payload.get("ring")
        if not _is_strict_int(ring_raw) or int(ring_raw) not in (-1, 0, 1, 2):
            raise ValueError("ring 必须是 -1(移下)、0(内环)、1(中环) 或 2(外环)")
        orb_idx: int | None = None
        if "orb_index" in payload and payload["orb_index"] is not None:
            if not _is_strict_int(payload["orb_index"]) or not (0 <= int(payload["orb_index"]) < 4):
                raise ValueError("orb_index 必须是 0 到 3 的整数")
            orb_idx = int(payload["orb_index"])
        elif "orb_id" in payload:
            oid = str(payload.get("orb_id") or "").strip()
            for i, (pid, _, _) in enumerate(PLANETARY_ORBS):
                if pid == oid:
                    orb_idx = i
                    break
        if orb_idx is None:
            raise ValueError("请提供有效的 orb_id (orb_0..orb_3) 或 orb_index (0..3)")

        chamber["state"]["orb_rings"][orb_idx] = int(ring_raw)
        self.move_count += 1
        return {
            "ok": True,
            "action": "place_orb",
            "orb_index": orb_idx,
            "ring": int(ring_raw),
            "orb_rings": list(chamber["state"]["orb_rings"]),
        }

    def _op_set_orb_rings(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        raw = payload.get("orb_rings")
        if (
            not isinstance(raw, list)
            or len(raw) != 4
            or not all(_is_strict_int(x) and int(x) in (-1, 0, 1, 2) for x in raw)
        ):
            raise ValueError("orb_rings 必须是长度为 4、元素为 -1/0/1/2 的整数列表")
        chamber["state"]["orb_rings"] = [int(x) for x in raw]
        self.move_count += 1
        return {
            "ok": True,
            "action": "set_orb_rings",
            "orb_rings": list(chamber["state"]["orb_rings"]),
        }

    def _op_submit_chamber_3(self, chamber: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
        if "orb_rings" in payload and payload["orb_rings"] is not None:
            self._op_set_orb_rings(chamber, payload)
        rings = chamber["state"]["orb_rings"]
        if any(r not in (0, 1, 2) for r in rings):
            raise ValueError("请先将全部 4 颗星核放置到内/中/外环后再锁定校准")
        self.move_count += 1
        if rings == chamber["solution"]["orb_rings"]:
            return self._unlock_current_chamber()
        return self._record_mistake("引力天平失衡，各轨道力矩未能与星印校准！")

    # ------------------------------------------------------------------
    # AI Companion Step (Supports Human+AI in EITHER role AND AI+AI!)
    # ------------------------------------------------------------------

    def _compose_operator_report(self, chamber: dict[str, Any]) -> str:
        kind = chamber["kind"]
        pm = chamber["panel_markings"]
        if kind == "rune_lock":
            return (
                f"【机关室汇报】我面前的星盘铭刻着「{pm['zodiac_name']}」，"
                f"外圈点亮了 {pm['star_magnitude']} 颗星，刻度方向为「{pm['dial_orientation_zh']}」！"
                "领航员，请对照星图蓝图发给我解码后的 4 枚符文指令！"
            )
        if kind == "prism_circuit":
            sw_desc = "、".join(f"{item['code']}={item['crystal']}" for item in pm["switch_crystals"])
            return (
                f"【机关室汇报】棱镜面板标号「{pm['circuit_code']}」，模式「{pm['relay_mode_zh']}」，"
                f"六路晶石排布为：{sw_desc}。领航员，请核对蓝图与镜像覆写规则后下达开关指令！"
            )
        return (
            f"【机关室汇报】引力天平底座刻着「{pm['seal_name']}」，"
            "托盘上摆放着炽星石、潮汐核、翡翠晶、琥珀核四颗星核，三道星环倍率分别为内环×1、中环×2、外环×3。"
            "领航员，请计算每颗星核应放的轨道并下达指令！"
        )

    def _compose_navigator_clue(self, chamber: dict[str, Any], *, direct: bool) -> str:
        kind = chamber["kind"]
        pm = chamber["panel_markings"]
        sol = chamber["solution"]
        bp = chamber["blueprint"]

        if kind == "rune_lock":
            row = next(
                r for r in bp["zodiac_cipher_table"] if r["zodiac_id"] == pm["zodiac_id"]
            )
            base_txt = " ".join(f"{r}({RUNE_NAME_MAP[r]})" for r in row["base_runes"])
            sol_txt = " → ".join(f"{r}({RUNE_NAME_MAP[r]})" for r in sol["runes"])
            shift = (pm["star_magnitude"] - 1) % 4
            if not direct:
                return (
                    f"【星图蓝图提示】「{pm['zodiac_name']}」的基础符文为：{base_txt}。"
                    f"请将其循环左移 {shift} 位"
                    + ("，再因「逆时针」整体反转顺序！" if pm["dial_orientation"] == "counterclockwise" else "（顺时针无需反转）！")
                )
            return (
                f"【星图精准解码】「{pm['zodiac_name']}」基础序列 {base_txt} → "
                f"左移 {shift} 位"
                + ("再反转" if pm["dial_orientation"] == "counterclockwise" else "")
                + f"，请依次输入：{sol_txt}！"
            )

        if kind == "prism_circuit":
            sch = next(
                s for s in bp["schematics"] if s["circuit_code"] == pm["circuit_code"]
            )
            colors = (
                sch["on_colors_single"] if pm["relay_mode"] == "single" else sch["on_colors_dual"]
            )
            on_codes = [f"S{i + 1}" for i, v in enumerate(sol["switches"]) if v]
            on_txt = "、".join(on_codes) if on_codes else "全部关闭"
            if not direct:
                return (
                    f"【星图蓝图提示】回路「{pm['circuit_code']}」在「{pm['relay_mode_zh']}」下基础需开启晶石："
                    f"{'、'.join(colors)}；别忘了镜像覆写规则（若 S1 与 S6 同开或同关则翻转 S3），目标通量 {sol['target_flux']} MW！"
                )
            override_note = "（已触发 S3 镜像覆写翻转）" if sol["override_triggered"] else "（未触发覆写）"
            return (
                f"【星图精准解码】回路「{pm['circuit_code']}·{pm['relay_mode_zh']}」{override_note}，"
                f"请开启开关：{on_txt}（其余关闭），通量应正好为 {sol['target_flux']} MW！"
            )

        # Chamber 3: gravity_scale
        ring_names = ["内环", "中环", "外环"]
        mass_txt = "、".join(f"{o['name']}={o['mass']}吨" for o in bp["orb_mass_table"])
        t = sol["target_torques"]
        assign_txt = "，".join(
            f"{PLANETARY_ORBS[i][1]}→{ring_names[sol['orb_rings'][i]]}" for i in range(4)
        )
        if not direct:
            return (
                f"【星图蓝图提示】星核质量：{mass_txt}。「{pm['seal_name']}」目标力矩："
                f"内环(×1)={t[0]}、中环(×2)={t[1]}、外环(×3)={t[2]}，除以倍率即可推算出每环星核！"
            )
        return (
            f"【星图精准解码】星核质量（{mass_txt}）配平「{pm['seal_name']}」目标力矩 {t[0]}/{t[1]}/{t[2]}，"
            f"请摆放：{assign_txt}！"
        )

    def _ai_operator_execute_directive(self, chamber: dict[str, Any]) -> dict[str, Any]:
        directive = self._pending_directive
        self._pending_directive = None
        assert directive is not None
        kind = chamber["kind"]
        if kind == "rune_lock":
            chamber["state"]["input_slots"] = list(directive["runes"])
            res = self._op_submit_chamber_1(chamber, {})
        elif kind == "prism_circuit":
            chamber["state"]["switches"] = list(directive["switches"])
            res = self._op_submit_chamber_2(chamber, {})
        else:
            chamber["state"]["orb_rings"] = list(directive["orb_rings"])
            res = self._op_submit_chamber_3(chamber, {})
        res["actor"] = self._operator.id
        return res

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None:
        pending = self.pending_ai_ids()
        if not pending:
            return None
        target_id = str(ai_id).strip() if ai_id is not None else pending[0]
        if target_id not in pending:
            return None

        chamber = self._current_chamber()
        if target_id == self._operator.id:
            if self._pending_directive is not None:
                return self._ai_operator_execute_directive(chamber)
            # Report physical panel markings to Navigator
            self._op_reported = True
            self.move_count += 1
            msg = self._compose_operator_report(chamber)
            entry = self._push_comms(self._operator, msg, kind="report")
            self.status_text = f"{self._operator.name} 已传回机关室情报，等待 {self._navigator.name} 解码指令！"
            self._push_event("ai_report", self._operator.id, self.status_text, chamber=self.chamber_index + 1)
            return {
                "ok": True,
                "action": "ai_report",
                "actor": self._operator.id,
                "comms": entry,
                "finished": self.finished,
            }

        # target_id == self._navigator.id
        self.move_count += 1
        direct = (
            self.difficulty in ("easy", "normal")
            or self._nav_clue_requested
            or self._nav_brief_stage >= 1
            or self._operator.is_ai
        )
        msg = self._compose_navigator_clue(chamber, direct=direct)
        self._nav_brief_stage = 2 if direct else 1
        self._nav_clue_requested = False
        entry = self._push_comms(self._navigator, msg, kind="clue")

        # If partner Operator is also AI, queue verified structured directive directly
        if self._operator.is_ai:
            sol = chamber["solution"]
            if chamber["kind"] == "rune_lock":
                self._pending_directive = {"kind": "rune_lock", "runes": list(sol["runes"])}
            elif chamber["kind"] == "prism_circuit":
                self._pending_directive = {"kind": "prism_circuit", "switches": list(sol["switches"])}
            else:
                self._pending_directive = {"kind": "gravity_scale", "orb_rings": list(sol["orb_rings"])}

        self.status_text = f"{self._navigator.name} 已发送星图解码线索，轮到 {self._operator.name} 操作机关！"
        self._push_event("ai_clue", self._navigator.id, self.status_text, chamber=self.chamber_index + 1)
        return {
            "ok": True,
            "action": "ai_clue",
            "actor": self._navigator.id,
            "comms": entry,
            "finished": self.finished,
        }

    # ------------------------------------------------------------------
    # STRICT ASYMMETRIC SERIALIZATION (to_dict) & SUMMARY
    # ------------------------------------------------------------------

    def _build_navigator_view(self, chamber: dict[str, Any]) -> dict[str, Any]:
        """Deep-copy Blueprint ONLY — zero control panel markings, state, or solution."""
        bp = chamber["blueprint"]
        if bp["kind"] == "rune_lock":
            return {
                "kind": "rune_lock",
                "title": bp["title"],
                "zodiac_cipher_table": [
                    {
                        "zodiac_id": r["zodiac_id"],
                        "zodiac_name": r["zodiac_name"],
                        "base_runes": list(r["base_runes"]),
                    }
                    for r in bp["zodiac_cipher_table"]
                ],
                "rune_legend": [dict(x) for x in bp["rune_legend"]],
                "rules": list(bp["rules"]),
            }
        if bp["kind"] == "prism_circuit":
            return {
                "kind": "prism_circuit",
                "title": bp["title"],
                "schematics": [
                    {
                        "circuit_code": s["circuit_code"],
                        "on_colors_single": list(s["on_colors_single"]),
                        "on_colors_dual": list(s["on_colors_dual"]),
                    }
                    for s in bp["schematics"]
                ],
                "crystal_wattages": [dict(x) for x in bp["crystal_wattages"]],
                "override_rule": bp["override_rule"],
                "rules": list(bp["rules"]),
            }
        return {
            "kind": "gravity_scale",
            "title": bp["title"],
            "orb_mass_table": [dict(x) for x in bp["orb_mass_table"]],
            "ring_multipliers": [dict(x) for x in bp["ring_multipliers"]],
            "seal_blueprints": [
                {
                    "seal_id": s["seal_id"],
                    "seal_name": s["seal_name"],
                    "target_torques": dict(s["target_torques"]),
                    "target_torques_list": list(s["target_torques_list"]),
                }
                for s in bp["seal_blueprints"]
            ],
            "rules": list(bp["rules"]),
        }

    def _build_operator_view(self, chamber: dict[str, Any]) -> dict[str, Any]:
        """Deep-copy Control Panel ONLY — zero blueprint tables, masses, targets, or solution."""
        pm = chamber["panel_markings"]
        st = chamber["state"]
        kind = chamber["kind"]

        if kind == "rune_lock":
            return {
                "kind": "rune_lock",
                "title": "机关室控制台 · 星盘符文锁",
                "zodiac_id": pm["zodiac_id"],
                "zodiac_name": pm["zodiac_name"],
                "star_magnitude": pm["star_magnitude"],
                "dial_orientation": pm["dial_orientation"],
                "dial_orientation_zh": pm["dial_orientation_zh"],
                "available_runes": [
                    {"symbol": sym, "name": zh} for sym, zh in ASTRAL_RUNES
                ],
                "input_slots": list(st["input_slots"]),
            }

        if kind == "prism_circuit":
            switches_state = st["switches"]
            return {
                "kind": "prism_circuit",
                "title": "机关室控制台 · 棱镜电路阵",
                "circuit_code": pm["circuit_code"],
                "relay_mode": pm["relay_mode"],
                "relay_mode_zh": pm["relay_mode_zh"],
                "switches": [
                    {
                        "index": item["index"],
                        "code": item["code"],
                        "crystal": item["crystal"],
                        "on": bool(switches_state[item["index"]]),
                    }
                    for item in pm["switch_crystals"]
                ],
                "active_count": sum(1 for x in switches_state if x),
                "current_flux": self._compute_chamber2_flux(chamber),
            }

        orb_rings = st["orb_rings"]
        placed_count = sum(1 for r in orb_rings if r in (0, 1, 2))
        return {
            "kind": "gravity_scale",
            "title": "机关室控制台 · 引力天平仪",
            "seal_id": pm["seal_id"],
            "seal_name": pm["seal_name"],
            "orbs": [
                {
                    "id": orb["id"],
                    "name": orb["name"],
                    "color": orb["color"],
                    "ring": orb_rings[idx],
                }
                for idx, orb in enumerate(pm["orbs"])
            ],
            "rings": [dict(r) for r in pm["rings"]],
            "placed_count": placed_count,
            "ready_to_submit": placed_count == 4,
        }

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        viewer_key = str(viewer_id or "").strip()
        viewer = self._player_map.get(viewer_key)
        my_role: str = viewer.role if viewer is not None else "spectator"

        chamber = self._current_chamber()
        blueprint_view: dict[str, Any] | None = None
        panel_view: dict[str, Any] | None = None

        if not self.finished:
            if my_role == "navigator":
                blueprint_view = self._build_navigator_view(chamber)
            elif my_role == "operator":
                panel_view = self._build_operator_view(chamber)

        data: dict[str, Any] = {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "chamber_index": self.chamber_index,
            "chamber_number": self.chamber_index + 1,
            "total_chambers": len(self._chambers),
            "chambers_cleared": self.chambers_cleared,
            "chamber_kind": chamber["kind"],
            "chamber_title": chamber["title"],
            "chamber_subtitle": chamber["subtitle"],
            "mistakes": self.mistakes,
            "max_mistakes": self.max_mistakes,
            "stability": max(0, self.max_mistakes - self.mistakes),
            "my_id": viewer.id if viewer is not None else "",
            "my_role": my_role,
            "my_role_zh": (
                "星图领航员"
                if my_role == "navigator"
                else ("机关操作员" if my_role == "operator" else "观战星灵")
            ),
            "current_turn_player_id": self.current_turn_player_id(),
            "pending_ai_ids": self.pending_ai_ids(),
            "players": [p.to_public_dict() for p in self._players],
            "blueprint": blueprint_view,
            "control_panel": panel_view,
            "comms_log": [dict(c) for c in self._comms_log[-30:]],
            "status_text": self.status_text,
            "events": [dict(e) for e in self.events[-24:]],
        }

        if self.finished:
            data["solution_recap"] = [
                {
                    "chamber_number": ch["index"] + 1,
                    "kind": ch["kind"],
                    "title": ch["title"],
                    "solution": {
                        k: list(v) if isinstance(v, list) else (dict(v) if isinstance(v, dict) else v)
                        for k, v in ch["solution"].items()
                    },
                }
                for ch in self._chambers
            ]
        else:
            data["solution_recap"] = []

        return data

    def get_result_summary(self) -> dict[str, Any]:
        return {
            "game_type": self.game_type,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "finished": self.finished,
            "coop_won": self.coop_won,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "chambers_cleared": self.chambers_cleared,
            "total_chambers": len(self._chambers),
            "mistakes": self.mistakes,
            "max_mistakes": self.max_mistakes,
            "move_count": self.move_count,
            "summary_text": self.status_text,
        }
