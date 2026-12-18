from __future__ import annotations

import random
import secrets
from collections.abc import Mapping
from typing import Any, Literal

from .base import is_strict_int, normalize_difficulty

ActorId = Literal["human", "bot"]
WinnerId = Literal["human", "bot", "draw"] | None
Difficulty = Literal["easy", "normal", "hard"]

VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})

GRID_SIZE = 8
MAX_HP = 100
MAX_SHIELD = 30
MAX_MANA = 100

GEM_TYPES: tuple[str, ...] = ("crimson", "azure", "gold", "emerald", "violet")

GEM_META: dict[str, dict[str, Any]] = {
    "crimson": {
        "id": "crimson",
        "name": "星焰",
        "color": "#ef4444",
        "damage_per_gem": 3,
        "mana_per_gem": 0,
        "shield_per_gem": 0,
        "heal_per_gem": 0,
        "desc": "造成攻击伤害",
    },
    "azure": {
        "id": "azure",
        "name": "星泉",
        "color": "#38bdf8",
        "damage_per_gem": 0,
        "mana_per_gem": 5,
        "shield_per_gem": 0,
        "heal_per_gem": 0,
        "desc": "回复星力（法力值）",
    },
    "gold": {
        "id": "gold",
        "name": "星盾",
        "color": "#f59e0b",
        "damage_per_gem": 0,
        "mana_per_gem": 0,
        "shield_per_gem": 3,
        "heal_per_gem": 0,
        "desc": "获得护盾值",
    },
    "emerald": {
        "id": "emerald",
        "name": "星露",
        "color": "#10b981",
        "damage_per_gem": 0,
        "mana_per_gem": 0,
        "shield_per_gem": 0,
        "heal_per_gem": 3,
        "desc": "恢复生命值",
    },
    "violet": {
        "id": "violet",
        "name": "星核",
        "color": "#a855f7",
        "damage_per_gem": 4,
        "mana_per_gem": 3,
        "shield_per_gem": 0,
        "heal_per_gem": 0,
        "desc": "高额伤害并爆发星力",
    },
}

SKILLS_META: dict[str, dict[str, Any]] = {
    "nova_blast": {
        "id": "nova_blast",
        "name": "新星冲击",
        "mana_cost": 40,
        "piercing_damage": 24,
        "needs_target": False,
        "desc": "消耗 40 星力，无视护盾造成 24 点穿透伤害（不结束回合）",
    },
    "star_beam": {
        "id": "star_beam",
        "name": "星束贯通",
        "mana_cost": 55,
        "needs_target": True,
        "desc": "消耗 55 星力，清除目标格所在的整行与整列并收集全部宝石效果（不结束回合）",
    },
    "aegis_pulse": {
        "id": "aegis_pulse",
        "name": "圣盾脉冲",
        "mana_cost": 35,
        "shield_gain": 18,
        "heal_gain": 12,
        "needs_target": False,
        "desc": "消耗 35 星力，获得 18 点护盾并恢复 12 点生命（不结束回合）",
    },
}


def _opponent(actor: ActorId) -> ActorId:
    return "bot" if actor == "human" else "human"


def _clone_board(board: list[list[str]]) -> list[list[str]]:
    return [list(row) for row in board]


def _find_match_groups(board: list[list[str]]) -> list[dict[str, Any]]:
    """Find all contiguous horizontal and vertical runs of length >= 3."""
    size = len(board)
    groups: list[dict[str, Any]] = []

    # Horizontal runs
    for r in range(size):
        c = 0
        while c < size:
            gem = board[r][c]
            if not gem:
                c += 1
                continue
            end = c + 1
            while end < size and board[r][end] == gem:
                end += 1
            length = end - c
            if length >= 3:
                groups.append(
                    {
                        "gem": gem,
                        "orientation": "h",
                        "length": length,
                        "cells": [[r, col] for col in range(c, end)],
                    }
                )
            c = end

    # Vertical runs
    for c in range(size):
        r = 0
        while r < size:
            gem = board[r][c]
            if not gem:
                r += 1
                continue
            end = r + 1
            while end < size and board[end][c] == gem:
                end += 1
            length = end - r
            if length >= 3:
                groups.append(
                    {
                        "gem": gem,
                        "orientation": "v",
                        "length": length,
                        "cells": [[row, c] for row in range(r, end)],
                    }
                )
            r = end

    return groups


def find_valid_swaps(board: list[list[str]]) -> list[tuple[int, int, int, int]]:
    """Return all unique adjacent swaps (r1, c1, r2, c2) that create at least one 3+ match."""
    size = len(board)
    valid: list[tuple[int, int, int, int]] = []
    for r in range(size):
        for c in range(size):
            gem = board[r][c]
            if c + 1 < size and board[r][c + 1] != gem:
                board[r][c], board[r][c + 1] = board[r][c + 1], board[r][c]
                if _has_match_at(board, r, c) or _has_match_at(board, r, c + 1):
                    valid.append((r, c, r, c + 1))
                board[r][c], board[r][c + 1] = board[r][c + 1], board[r][c]
            if r + 1 < size and board[r + 1][c] != gem:
                board[r][c], board[r + 1][c] = board[r + 1][c], board[r][c]
                if _has_match_at(board, r, c) or _has_match_at(board, r + 1, c):
                    valid.append((r, c, r + 1, c))
                board[r][c], board[r + 1][c] = board[r + 1][c], board[r][c]
    return valid


def _has_match_at(board: list[list[str]], r: int, c: int) -> bool:
    size = len(board)
    gem = board[r][c]
    if not gem:
        return False

    # Horizontal count
    count = 1
    cc = c - 1
    while cc >= 0 and board[r][cc] == gem:
        count += 1
        cc -= 1
    cc = c + 1
    while cc < size and board[r][cc] == gem:
        count += 1
        cc += 1
    if count >= 3:
        return True

    # Vertical count
    count = 1
    rr = r - 1
    while rr >= 0 and board[rr][c] == gem:
        count += 1
        rr -= 1
    rr = r + 1
    while rr < size and board[rr][c] == gem:
        count += 1
        rr += 1
    return count >= 3


def _generate_playable_board(rng: random.Random) -> list[list[str]]:
    """Generate an 8x8 board with zero initial matches and at least one valid swap."""
    for _ in range(128):
        board: list[list[str]] = [["" for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                forbidden: set[str] = set()
                if c >= 2 and board[r][c - 1] == board[r][c - 2]:
                    forbidden.add(board[r][c - 1])
                if r >= 2 and board[r - 1][c] == board[r - 2][c]:
                    forbidden.add(board[r - 1][c])
                choices = [g for g in GEM_TYPES if g not in forbidden]
                board[r][c] = rng.choice(choices)
        if find_valid_swaps(board):
            return board

    # Deterministic guaranteed fallback pattern (match-free with immediate valid swap)
    board = [
        [GEM_TYPES[(r * 2 + c) % len(GEM_TYPES)] for c in range(GRID_SIZE)]
        for r in range(GRID_SIZE)
    ]
    # Plant a clean L-shape swap at (0, 0)-(0, 1) without pre-matching
    board[0][0] = "crimson"
    board[0][1] = "azure"
    board[0][2] = "crimson"
    board[0][3] = "crimson"
    if not _find_match_groups(board) and find_valid_swaps(board):
        return board
    return board


def _apply_gravity_and_refill(
    board: list[list[str]],
    cleared: set[tuple[int, int]],
    rng: random.Random,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Drop remaining gems down into cleared slots and spawn fresh gems from the top."""
    falls: list[dict[str, Any]] = []
    spawns: list[dict[str, Any]] = []

    for c in range(GRID_SIZE):
        survivors: list[tuple[int, str]] = []
        for r in range(GRID_SIZE - 1, -1, -1):
            if (r, c) not in cleared:
                survivors.append((r, board[r][c]))

        write_row = GRID_SIZE - 1
        for orig_r, gem in survivors:
            board[write_row][c] = gem
            if orig_r != write_row:
                falls.append({"from": [orig_r, c], "to": [write_row, c], "gem": gem})
            write_row -= 1

        while write_row >= 0:
            new_gem = rng.choice(GEM_TYPES)
            board[write_row][c] = new_gem
            spawns.append({"to": [write_row, c], "gem": new_gem})
            write_row -= 1

    return falls, spawns


class Match3DuelGame:
    """星穹三消对战：Puzzle Quest 风格共享 8×8 棋盘回合制三消 RPG 对决。"""

    GAME_TYPE: str = "match3_duel"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "星穹三消对战"
    MIN_PLAYERS: int = 1
    MAX_PLAYERS: int = 2
    DEFAULT_PLAYERS: int = 2
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        del kwargs
        self.difficulty: Difficulty = normalize_difficulty(difficulty)
        norm_mode = str(mode or "duel").strip().lower()
        if norm_mode != "duel":
            raise ValueError("星穹三消对战仅支持 duel 模式")
        self.mode: str = "duel"
        self.seed: int = (
            int(seed) if is_strict_int(seed) else secrets.randbelow(2_147_483_647)
        )
        self._rng = random.Random(self.seed)
        self._ai_rng = random.Random(self.seed ^ 0x5A3C91E7)

        self.game_type: str = self.GAME_TYPE
        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: WinnerId = None
        self.winner_ids: list[str] = []
        self.turn: ActorId = "human"
        self.move_count: int = 0
        self.seq: int = 0
        self.reshuffle_count: int = 0

        self.players: dict[ActorId, dict[str, int]] = {
            "human": self._new_player_state(),
            "bot": self._new_player_state(),
        }
        self._used_skills_this_turn: set[str] = set()

        self.board: list[list[str]] = _generate_playable_board(self._rng)
        self.last_action: dict[str, Any] | None = None
        self.last_cascade_steps: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.status_text: str = "星穹三消对战开始！交换相邻宝石形成三连，四连可获额外回合。"
        self._push_event(self.status_text, kind="start")

    @staticmethod
    def _new_player_state() -> dict[str, int]:
        return {
            "hp": MAX_HP,
            "max_hp": MAX_HP,
            "shield": 0,
            "max_shield": MAX_SHIELD,
            "mana": 0,
            "max_mana": MAX_MANA,
            "damage_dealt": 0,
            "gems_cleared": 0,
            "max_cascade": 0,
            "extra_turns": 0,
            "skills_used": 0,
        }

    def _push_event(self, text: str, *, kind: str = "info", actor: str | None = None) -> None:
        self.seq += 1
        entry: dict[str, Any] = {"seq": self.seq, "kind": kind, "text": text}
        if actor is not None:
            entry["actor"] = actor
        self.events.append(entry)
        if len(self.events) > 60:
            self.events = self.events[-60:]

    def is_bot_turn(self) -> bool:
        return not self.finished and self.turn == "bot"

    def has_valid_moves(self) -> bool:
        return bool(find_valid_swaps(self.board))

    def _finalize(self, winner: WinnerId, reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [winner] if winner in ("human", "bot") else []
        self.status_text = reason
        self._push_event(reason, kind="finish", actor=winner if winner in ("human", "bot") else None)

    def _apply_damage(
        self,
        attacker: ActorId,
        defender: ActorId,
        *,
        damage: int = 0,
        piercing_damage: int = 0,
    ) -> dict[str, int]:
        att_state = self.players[attacker]
        def_state = self.players[defender]

        shield_absorbed = 0
        hp_damage = 0

        if damage > 0:
            absorbed = min(def_state["shield"], damage)
            def_state["shield"] -= absorbed
            shield_absorbed += absorbed
            overflow = damage - absorbed
            if overflow > 0:
                actual_hp = min(def_state["hp"], overflow)
                def_state["hp"] -= actual_hp
                hp_damage += actual_hp

        if piercing_damage > 0:
            actual_pierce = min(def_state["hp"], piercing_damage)
            def_state["hp"] -= actual_pierce
            hp_damage += actual_pierce

        att_state["damage_dealt"] += shield_absorbed + hp_damage
        return {
            "damage": damage,
            "piercing_damage": piercing_damage,
            "shield_absorbed": shield_absorbed,
            "hp_damage": hp_damage,
        }

    def _apply_gem_effects(
        self,
        actor: ActorId,
        gem_counts: dict[str, int],
        multiplier: float,
    ) -> dict[str, int]:
        state = self.players[actor]
        opp = _opponent(actor)

        raw_damage = 0
        raw_mana = 0
        raw_shield = 0
        raw_heal = 0

        for gem, count in gem_counts.items():
            if count <= 0 or gem not in GEM_META:
                continue
            meta = GEM_META[gem]
            raw_damage += meta["damage_per_gem"] * count
            raw_mana += meta["mana_per_gem"] * count
            raw_shield += meta["shield_per_gem"] * count
            raw_heal += meta["heal_per_gem"] * count

        damage = round(raw_damage * multiplier) if raw_damage > 0 else 0
        mana_gain = round(raw_mana * multiplier) if raw_mana > 0 else 0
        shield_gain = round(raw_shield * multiplier) if raw_shield > 0 else 0
        heal_gain = round(raw_heal * multiplier) if raw_heal > 0 else 0

        dmg_res = self._apply_damage(actor, opp, damage=damage)

        actual_mana = min(state["max_mana"] - state["mana"], mana_gain)
        state["mana"] += actual_mana

        actual_shield = min(state["max_shield"] - state["shield"], shield_gain)
        state["shield"] += actual_shield

        actual_heal = min(state["max_hp"] - state["hp"], heal_gain)
        state["hp"] += actual_heal

        return {
            "damage": dmg_res["damage"],
            "piercing_damage": 0,
            "shield_absorbed": dmg_res["shield_absorbed"],
            "hp_damage": dmg_res["hp_damage"],
            "mana_gain": actual_mana,
            "shield_gain": actual_shield,
            "heal": actual_heal,
        }

    def _resolve_cascades(
        self,
        actor: ActorId,
        *,
        initial_step_index: int = 1,
    ) -> tuple[list[dict[str, Any]], bool, dict[str, int]]:
        """Resolve all match-3+ cascades until board stabilizes or defender is KO'd."""
        opp = _opponent(actor)
        steps: list[dict[str, Any]] = []
        extra_turn = False
        totals = {
            "damage": 0,
            "piercing_damage": 0,
            "shield_absorbed": 0,
            "hp_damage": 0,
            "mana_gain": 0,
            "shield_gain": 0,
            "heal": 0,
            "gems_cleared": 0,
        }

        step_idx = initial_step_index
        guard = 0
        while guard < 30:
            groups = _find_match_groups(self.board)
            if not groups:
                break
            guard += 1

            multiplier = min(3.0, round(1.0 + 0.25 * (step_idx - 1), 2))
            cleared: set[tuple[int, int]] = set()
            step_extra = False
            for grp in groups:
                if grp["length"] >= 4:
                    step_extra = True
                for r, c in grp["cells"]:
                    cleared.add((r, c))

            if step_extra:
                extra_turn = True

            gem_counts: dict[str, int] = {}
            for r, c in cleared:
                gem = self.board[r][c]
                gem_counts[gem] = gem_counts.get(gem, 0) + 1

            effects = self._apply_gem_effects(actor, gem_counts, multiplier)
            self.players[actor]["gems_cleared"] += len(cleared)
            totals["gems_cleared"] += len(cleared)
            for key in (
                "damage",
                "piercing_damage",
                "shield_absorbed",
                "hp_damage",
                "mana_gain",
                "shield_gain",
                "heal",
            ):
                totals[key] += effects[key]

            falls, spawns = _apply_gravity_and_refill(self.board, cleared, self._rng)
            steps.append(
                {
                    "step": step_idx,
                    "kind": "match" if step_idx == 1 else "cascade",
                    "multiplier": multiplier,
                    "matched_cells": sorted([r, c] for r, c in cleared),
                    "groups": groups,
                    "gem_counts": gem_counts,
                    "effects": effects,
                    "extra_turn": step_extra,
                    "falls": falls,
                    "spawns": spawns,
                    "board_after": _clone_board(self.board),
                }
            )
            step_idx += 1

            if self.players[opp]["hp"] <= 0:
                break

        cascade_depth = len(steps)
        self.players[actor]["max_cascade"] = max(
            self.players[actor]["max_cascade"], cascade_depth
        )

        return steps, extra_turn, totals

    def _ensure_playable_or_reshuffle(self, cascade_steps: list[dict[str, Any]]) -> bool:
        if self.finished or find_valid_swaps(self.board):
            return False
        self.board = _generate_playable_board(self._rng)
        self.reshuffle_count += 1
        cascade_steps.append(
            {
                "step": len(cascade_steps) + 1,
                "kind": "reshuffle",
                "multiplier": 1.0,
                "matched_cells": [],
                "groups": [],
                "gem_counts": {},
                "effects": {
                    "damage": 0,
                    "piercing_damage": 0,
                    "shield_absorbed": 0,
                    "hp_damage": 0,
                    "mana_gain": 0,
                    "shield_gain": 0,
                    "heal": 0,
                },
                "extra_turn": False,
                "falls": [],
                "spawns": [],
                "board_after": _clone_board(self.board),
            }
        )
        self._push_event("星盘无可用消除，已自动重排棋盘！", kind="reshuffle")
        return True

    def _parse_swap_coords(self, data: Mapping[str, Any]) -> tuple[int, int, int, int]:
        if "from" in data and "to" in data:
            src = data["from"]
            dst = data["to"]
            if (
                isinstance(src, (list, tuple))
                and isinstance(dst, (list, tuple))
                and len(src) == 2
                and len(dst) == 2
                and all(is_strict_int(v) for v in (*src, *dst))
            ):
                r1, c1 = int(src[0]), int(src[1])
                r2, c2 = int(dst[0]), int(dst[1])
            else:
                raise ValueError("交换坐标 from/to 必须是长度为 2 的整数坐标")
        else:
            r1 = data.get("r1")
            c1 = data.get("c1")
            r2 = data.get("r2")
            c2 = data.get("c2")
            if not all(is_strict_int(v) for v in (r1, c1, r2, c2)):
                raise ValueError("交换操作必须提供整数坐标 r1, c1, r2, c2")
            r1, c1, r2, c2 = int(r1), int(c1), int(r2), int(c2)  # type: ignore[arg-type]

        if not all(0 <= v < GRID_SIZE for v in (r1, c1, r2, c2)):
            raise ValueError(f"坐标必须在 0..{GRID_SIZE - 1} 范围内")
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            raise ValueError("只能交换上下或左右相邻的两颗宝石")
        return r1, c1, r2, c2

    def _apply_swap(self, actor: ActorId, data: Mapping[str, Any]) -> dict[str, Any]:
        r1, c1, r2, c2 = self._parse_swap_coords(data)
        if self.board[r1][c1] == self.board[r2][c2]:
            raise ValueError("相同宝石交换无法产生新三连")

        self.board[r1][c1], self.board[r2][c2] = self.board[r2][c2], self.board[r1][c1]
        if not _find_match_groups(self.board):
            # Revert invalid swap cleanly
            self.board[r1][c1], self.board[r2][c2] = self.board[r2][c2], self.board[r1][c1]
            raise ValueError("该交换无法形成三连消除")

        self.move_count += 1
        self._used_skills_this_turn.clear()

        cascade_steps, extra_turn, totals = self._resolve_cascades(actor, initial_step_index=1)
        opp = _opponent(actor)
        reshuffled = False
        actor_label = "你" if actor == "human" else "星穹对手"

        if self.players[opp]["hp"] <= 0:
            self._finalize(
                actor,
                f"{actor_label}触发 {len(cascade_steps)} 段连锁消除，击败对手赢得胜利！",
            )
        else:
            reshuffled = self._ensure_playable_or_reshuffle(cascade_steps)
            if extra_turn:
                self.players[actor]["extra_turns"] += 1
                self.turn = actor
                self.status_text = (
                    f"{actor_label}达成四连以上消除（{len(cascade_steps)} 段连锁，"
                    f"伤害 {totals['damage']}），获得额外回合！"
                )
            else:
                self.turn = opp
                next_label = "你" if opp == "human" else "星穹对手"
                self.status_text = (
                    f"{actor_label}完成 {len(cascade_steps)} 段消除（伤害 {totals['damage']}，"
                    f"星力 +{totals['mana_gain']}），轮到{next_label}行动。"
                )
            self._push_event(self.status_text, kind="swap", actor=actor)

        self.last_cascade_steps = cascade_steps
        self.last_action = {
            "type": "swap",
            "actor": actor,
            "from": [r1, c1],
            "to": [r2, c2],
            "cascade_count": sum(1 for s in cascade_steps if s["kind"] in ("match", "cascade")),
            "extra_turn": extra_turn,
            "reshuffled": reshuffled,
            "totals": totals,
        }
        return {
            "ok": True,
            "action": "swap",
            "actor": actor,
            "from": [r1, c1],
            "to": [r2, c2],
            "cascade_steps": cascade_steps,
            "extra_turn": extra_turn,
            "reshuffled": reshuffled,
            "totals": totals,
            "turn": self.turn,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_skill(self, actor: ActorId, data: Mapping[str, Any]) -> dict[str, Any]:
        skill_id = str(data.get("skill") or data.get("skill_id") or "").strip().lower()
        if skill_id not in SKILLS_META:
            raise ValueError(f"未知技能：{skill_id}")
        if skill_id in self._used_skills_this_turn:
            raise ValueError("本回合已施放过该技能，请先完成一次宝石交换")

        spec = SKILLS_META[skill_id]
        cost = int(spec["mana_cost"])
        state = self.players[actor]
        opp = _opponent(actor)
        if state["mana"] < cost:
            raise ValueError(f"星力不足：施放 {spec['name']} 需要 {cost} 点星力，当前 {state['mana']}")

        actor_label = "你" if actor == "human" else "星穹对手"
        cascade_steps: list[dict[str, Any]] = []
        totals = {
            "damage": 0,
            "piercing_damage": 0,
            "shield_absorbed": 0,
            "hp_damage": 0,
            "mana_gain": 0,
            "shield_gain": 0,
            "heal": 0,
            "gems_cleared": 0,
        }
        reshuffled = False
        target_pos: list[int] | None = None

        if skill_id == "star_beam":
            raw_r = data.get("row", data.get("r"))
            raw_c = data.get("col", data.get("c"))
            if not (is_strict_int(raw_r) and is_strict_int(raw_c)):
                raise ValueError("星束贯通必须提供整数目标坐标 row 和 col")
            tr, tc = int(raw_r), int(raw_c)  # type: ignore[arg-type]
            if not (0 <= tr < GRID_SIZE and 0 <= tc < GRID_SIZE):
                raise ValueError(f"目标坐标必须在 0..{GRID_SIZE - 1} 范围内")
            target_pos = [tr, tc]

            state["mana"] -= cost
            state["skills_used"] += 1
            self._used_skills_this_turn.add(skill_id)
            self.move_count += 1

            cleared: set[tuple[int, int]] = set()
            for idx in range(GRID_SIZE):
                cleared.add((tr, idx))
                cleared.add((idx, tc))

            gem_counts: dict[str, int] = {}
            for r, c in cleared:
                gem = self.board[r][c]
                gem_counts[gem] = gem_counts.get(gem, 0) + 1

            effects = self._apply_gem_effects(actor, gem_counts, 1.0)
            state["gems_cleared"] += len(cleared)
            totals["gems_cleared"] += len(cleared)
            for key in (
                "damage",
                "piercing_damage",
                "shield_absorbed",
                "hp_damage",
                "mana_gain",
                "shield_gain",
                "heal",
            ):
                totals[key] += effects[key]

            falls, spawns = _apply_gravity_and_refill(self.board, cleared, self._rng)
            cascade_steps.append(
                {
                    "step": 1,
                    "kind": "skill_clear",
                    "skill": "star_beam",
                    "target": [tr, tc],
                    "multiplier": 1.0,
                    "matched_cells": sorted([r, c] for r, c in cleared),
                    "groups": [],
                    "gem_counts": gem_counts,
                    "effects": effects,
                    "extra_turn": False,
                    "falls": falls,
                    "spawns": spawns,
                    "board_after": _clone_board(self.board),
                }
            )

            if self.players[opp]["hp"] > 0:
                extra_steps, _extra, cascade_totals = self._resolve_cascades(
                    actor, initial_step_index=2
                )
                cascade_steps.extend(extra_steps)
                for key in totals:
                    totals[key] += cascade_totals[key]

        elif skill_id == "nova_blast":
            state["mana"] -= cost
            state["skills_used"] += 1
            self._used_skills_this_turn.add(skill_id)
            self.move_count += 1

            pierce = int(spec["piercing_damage"])
            dmg_res = self._apply_damage(actor, opp, piercing_damage=pierce)
            totals["piercing_damage"] = pierce
            totals["hp_damage"] = dmg_res["hp_damage"]
            cascade_steps.append(
                {
                    "step": 1,
                    "kind": "skill_effect",
                    "skill": "nova_blast",
                    "multiplier": 1.0,
                    "matched_cells": [],
                    "groups": [],
                    "gem_counts": {},
                    "effects": {
                        "damage": 0,
                        "piercing_damage": pierce,
                        "shield_absorbed": 0,
                        "hp_damage": dmg_res["hp_damage"],
                        "mana_gain": 0,
                        "shield_gain": 0,
                        "heal": 0,
                    },
                    "extra_turn": False,
                    "falls": [],
                    "spawns": [],
                    "board_after": _clone_board(self.board),
                }
            )

        else:  # aegis_pulse
            state["mana"] -= cost
            state["skills_used"] += 1
            self._used_skills_this_turn.add(skill_id)
            self.move_count += 1

            shield_add = min(state["max_shield"] - state["shield"], int(spec["shield_gain"]))
            heal_add = min(state["max_hp"] - state["hp"], int(spec["heal_gain"]))
            state["shield"] += shield_add
            state["hp"] += heal_add
            totals["shield_gain"] = shield_add
            totals["heal"] = heal_add
            cascade_steps.append(
                {
                    "step": 1,
                    "kind": "skill_effect",
                    "skill": "aegis_pulse",
                    "multiplier": 1.0,
                    "matched_cells": [],
                    "groups": [],
                    "gem_counts": {},
                    "effects": {
                        "damage": 0,
                        "piercing_damage": 0,
                        "shield_absorbed": 0,
                        "hp_damage": 0,
                        "mana_gain": 0,
                        "shield_gain": shield_add,
                        "heal": heal_add,
                    },
                    "extra_turn": False,
                    "falls": [],
                    "spawns": [],
                    "board_after": _clone_board(self.board),
                }
            )

        if self.players[opp]["hp"] <= 0:
            self._finalize(actor, f"{actor_label}施放【{spec['name']}】一击制胜！")
        else:
            reshuffled = self._ensure_playable_or_reshuffle(cascade_steps)
            self.turn = actor
            self.status_text = f"{actor_label}施放【{spec['name']}】！本回合仍可继续行动。"
            self._push_event(self.status_text, kind="skill", actor=actor)

        self.last_cascade_steps = cascade_steps
        self.last_action = {
            "type": "skill",
            "actor": actor,
            "skill": skill_id,
            "target": target_pos,
            "totals": totals,
            "reshuffled": reshuffled,
        }
        return {
            "ok": True,
            "action": "skill",
            "actor": actor,
            "skill": skill_id,
            "target": target_pos,
            "cascade_steps": cascade_steps,
            "extra_turn": not self.finished,
            "reshuffled": reshuffled,
            "totals": totals,
            "turn": self.turn,
            "finished": self.finished,
            "winner": self.winner,
        }

    def apply_action(
        self,
        actor_id: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        actor = str(actor_id or "").strip().lower()
        if actor not in VALID_ACTORS:
            raise ValueError("actor_id 必须是 human 或 bot")
        if not isinstance(payload, Mapping):
            raise ValueError("payload 必须是字典")  # noqa: TRY004

        act = str(payload.get("action") or "").strip().lower()
        if act == "resign":
            if self.finished:
                return {
                    "ok": True,
                    "action": "resign",
                    "actor": actor,
                    "finished": True,
                    "winner": self.winner,
                }
            winner = _opponent(actor)  # type: ignore[arg-type]
            reason = (
                "你选择认输，星穹对手赢得星穹三消对战。"
                if actor == "human"
                else "星穹对手认输，你赢得星穹三消对战！"
            )
            self._finalize(winner, reason)
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": True,
                "winner": self.winner,
            }

        if self.finished:
            raise ValueError("对局已结束，无法继续操作")
        if actor != self.turn:
            raise ValueError("当前不是你的回合")

        if act == "swap":
            return self._apply_swap(actor, payload)  # type: ignore[arg-type]
        if act == "skill":
            return self._apply_skill(actor, payload)  # type: ignore[arg-type]

        raise ValueError(f"不支持的星穹三消操作：{act}")

    def _score_swap_move(
        self,
        actor: ActorId,
        move: tuple[int, int, int, int],
    ) -> float:
        r1, c1, r2, c2 = move
        sim_board = _clone_board(self.board)
        sim_board[r1][c1], sim_board[r2][c2] = sim_board[r2][c2], sim_board[r1][c1]
        groups = _find_match_groups(sim_board)
        if not groups:
            return -10_000.0

        cleared: set[tuple[int, int]] = set()
        extra_turn = False
        for grp in groups:
            if grp["length"] >= 4:
                extra_turn = True
            for r, c in grp["cells"]:
                cleared.add((r, c))

        gem_counts: dict[str, int] = {}
        for r, c in cleared:
            gem = sim_board[r][c]
            gem_counts[gem] = gem_counts.get(gem, 0) + 1

        damage = sum(GEM_META[g]["damage_per_gem"] * cnt for g, cnt in gem_counts.items())
        mana_gain = sum(GEM_META[g]["mana_per_gem"] * cnt for g, cnt in gem_counts.items())
        shield_gain = sum(GEM_META[g]["shield_per_gem"] * cnt for g, cnt in gem_counts.items())
        heal_gain = sum(GEM_META[g]["heal_per_gem"] * cnt for g, cnt in gem_counts.items())

        att = self.players[actor]
        opp = self.players[_opponent(actor)]

        absorbed = min(opp["shield"], damage)
        hp_dmg = max(0, damage - absorbed)
        score = 0.0
        if hp_dmg >= opp["hp"]:
            score += 10_000.0
        if extra_turn:
            score += 55.0

        score += hp_dmg * 2.8 + absorbed * 1.3
        eff_heal = min(att["max_hp"] - att["hp"], heal_gain)
        score += eff_heal * (2.6 if att["hp"] <= 65 else 1.2)
        eff_shield = min(att["max_shield"] - att["shield"], shield_gain)
        score += eff_shield * 1.6
        eff_mana = min(att["max_mana"] - att["mana"], mana_gain)
        mana_weight = 1.6 if att["mana"] < 55 else 0.9
        score += eff_mana * mana_weight
        score += len(cleared) * 1.5
        return score

    def _best_star_beam_target(self, actor: ActorId) -> tuple[int, int, float]:
        att = self.players[actor]
        opp = self.players[_opponent(actor)]
        best_r, best_c, best_val = 0, 0, -1.0
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                cleared = {(r, idx) for idx in range(GRID_SIZE)} | {
                    (idx, c) for idx in range(GRID_SIZE)
                }
                counts: dict[str, int] = {}
                for rr, cc in cleared:
                    g = self.board[rr][cc]
                    counts[g] = counts.get(g, 0) + 1
                dmg = sum(GEM_META[g]["damage_per_gem"] * cnt for g, cnt in counts.items())
                heal = sum(GEM_META[g]["heal_per_gem"] * cnt for g, cnt in counts.items())
                shield = sum(GEM_META[g]["shield_per_gem"] * cnt for g, cnt in counts.items())
                mana = sum(GEM_META[g]["mana_per_gem"] * cnt for g, cnt in counts.items())
                hp_dmg = max(0, dmg - opp["shield"])
                val = (
                    (10_000.0 if hp_dmg >= opp["hp"] else 0.0)
                    + hp_dmg * 2.6
                    + min(opp["shield"], dmg) * 1.2
                    + min(att["max_hp"] - att["hp"], heal) * (2.4 if att["hp"] <= 70 else 1.0)
                    + min(att["max_shield"] - att["shield"], shield) * 1.5
                    + mana * 0.7
                )
                if val > best_val:
                    best_r, best_c, best_val = r, c, val
        return best_r, best_c, best_val

    def _choose_bot_skill(self, level: Difficulty) -> dict[str, Any] | None:
        bot = self.players["bot"]
        human = self.players["human"]
        if level == "easy" and self._ai_rng.random() > 0.45:
            return None

        # 1. Instant kill with Nova Blast
        if (
            "nova_blast" not in self._used_skills_this_turn
            and bot["mana"] >= SKILLS_META["nova_blast"]["mana_cost"]
            and human["hp"] <= SKILLS_META["nova_blast"]["piercing_damage"]
        ):
            return {"action": "skill", "skill": "nova_blast"}

        # 2. Defensive heal/shield when wounded
        if (
            "aegis_pulse" not in self._used_skills_this_turn
            and bot["mana"] >= SKILLS_META["aegis_pulse"]["mana_cost"]
            and (bot["hp"] <= 60 or (bot["hp"] <= 80 and bot["shield"] <= 6))
        ):
            return {"action": "skill", "skill": "aegis_pulse"}

        # 3. Star Beam for massive board clear & damage
        if (
            "star_beam" not in self._used_skills_this_turn
            and bot["mana"] >= SKILLS_META["star_beam"]["mana_cost"]
        ):
            br, bc, _val = self._best_star_beam_target("bot")
            return {"action": "skill", "skill": "star_beam", "row": br, "col": bc}

        # 4. Offensive Nova Blast when mana is high or enemy has heavy shield
        if (
            "nova_blast" not in self._used_skills_this_turn
            and bot["mana"] >= SKILLS_META["nova_blast"]["mana_cost"]
            and (bot["mana"] >= 70 or human["shield"] >= 12 or level == "hard")
        ):
            return {"action": "skill", "skill": "nova_blast"}

        return None

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        level = self.difficulty if difficulty is None else normalize_difficulty(difficulty)

        skill_payload = self._choose_bot_skill(level)
        if skill_payload is not None:
            return self.apply_action("bot", skill_payload)

        valid_swaps = find_valid_swaps(self.board)
        if not valid_swaps:
            # Safety guard: reshuffle if somehow empty
            steps: list[dict[str, Any]] = []
            self._ensure_playable_or_reshuffle(steps)
            valid_swaps = find_valid_swaps(self.board)
            if not valid_swaps:
                self._finalize("draw", "星盘耗尽且无法重排，双方战成平局。")
                return {
                    "ok": True,
                    "action": "draw",
                    "actor": "bot",
                    "finished": True,
                    "winner": "draw",
                }

        scored = [
            (
                self._score_swap_move("bot", mv)
                + (0.0 if level == "hard" else self._ai_rng.uniform(-4.0, 4.0)),
                mv,
            )
            for mv in valid_swaps
        ]
        scored.sort(key=lambda item: item[0], reverse=True)

        if level == "hard":
            chosen = scored[0][1]
        elif level == "normal":
            top = scored[: min(3, len(scored))]
            weights = [65, 25, 10][: len(top)]
            chosen = self._ai_rng.choices([m for _, m in top], weights=weights, k=1)[0]
        else:
            top = scored[: min(6, len(scored))]
            chosen = self._ai_rng.choice([m for _, m in top])

        r1, c1, r2, c2 = chosen
        return self.apply_action("bot", {"action": "swap", "r1": r1, "c1": c1, "r2": r2, "c2": c2})

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id
        return {
            "game_type": self.game_type,
            "game_kind": self.GAME_KIND,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "turn": self.turn,
            "is_bot_turn": self.is_bot_turn(),
            "move_count": self.move_count,
            "seq": self.seq,
            "status_text": self.status_text,
            "events": [dict(ev) for ev in self.events[-20:]],
            "grid_size": GRID_SIZE,
            "board": _clone_board(self.board),
            "players": {
                "human": dict(self.players["human"]),
                "bot": dict(self.players["bot"]),
            },
            "used_skills_this_turn": sorted(self._used_skills_this_turn),
            "reshuffle_count": self.reshuffle_count,
            "valid_moves_count": len(find_valid_swaps(self.board)),
            "last_action": dict(self.last_action) if self.last_action is not None else None,
            "cascade_steps": [dict(s) for s in self.last_cascade_steps],
            "gems_meta": {k: dict(v) for k, v in GEM_META.items()},
            "skills_meta": {k: dict(v) for k, v in SKILLS_META.items()},
            "seed": self.seed,
        }

    def get_result_summary(self) -> dict[str, Any]:
        return {
            "game_type": self.game_type,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "human_hp": self.players["human"]["hp"],
            "bot_hp": self.players["bot"]["hp"],
            "human_damage_dealt": self.players["human"]["damage_dealt"],
            "bot_damage_dealt": self.players["bot"]["damage_dealt"],
            "human_max_cascade": self.players["human"]["max_cascade"],
            "bot_max_cascade": self.players["bot"]["max_cascade"],
            "reshuffle_count": self.reshuffle_count,
            "status_text": self.status_text,
        }
