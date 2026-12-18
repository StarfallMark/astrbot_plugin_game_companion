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

GRID_ROWS = 6
GRID_COLS = 6
TOTAL_CARDS = GRID_ROWS * GRID_COLS
TOTAL_PAIRS = TOTAL_CARDS // 2

BASE_PAIR_POINTS = 10
STREAK_BONUS_POINTS = 2
STAR_SIGHT_COUNT = 3
SHUFFLE_NEBULA_COUNT = 6

BOT_RECALL_PROB: dict[Difficulty, float] = {
    "easy": 0.45,
    "normal": 0.78,
    "hard": 0.97,
}
BOT_DECAY_PER_MOVE: dict[Difficulty, float] = {
    "easy": 0.012,
    "normal": 0.008,
    "hard": 0.002,
}

CONSTELLATION_SYMBOLS: tuple[dict[str, str], ...] = (
    {"id": "aries", "name": "白羊星纹", "glyph": "♈", "color": "#f43f5e"},
    {"id": "taurus", "name": "金牛星纹", "glyph": "♉", "color": "#f97316"},
    {"id": "gemini", "name": "双子星纹", "glyph": "♊", "color": "#eab308"},
    {"id": "cancer", "name": "巨蟹星纹", "glyph": "♋", "color": "#84cc16"},
    {"id": "leo", "name": "狮子星纹", "glyph": "♌", "color": "#f59e0b"},
    {"id": "virgo", "name": "室女星纹", "glyph": "♍", "color": "#10b981"},
    {"id": "libra", "name": "天秤星纹", "glyph": "♎", "color": "#14b8a6"},
    {"id": "scorpio", "name": "天蝎星纹", "glyph": "♏", "color": "#ec4899"},
    {"id": "sagittarius", "name": "射手星纹", "glyph": "♐", "color": "#6366f1"},
    {"id": "capricorn", "name": "摩羯星纹", "glyph": "♑", "color": "#8b5cf6"},
    {"id": "aquarius", "name": "水瓶星纹", "glyph": "♒", "color": "#06b6d4"},
    {"id": "pisces", "name": "双鱼星纹", "glyph": "♓", "color": "#3b82f6"},
    {"id": "orion", "name": "猎户星环", "glyph": "✦", "color": "#38bdf8"},
    {"id": "lyra", "name": "天琴星弦", "glyph": "✧", "color": "#c084fc"},
    {"id": "cygnus", "name": "天鹅星翼", "glyph": "✶", "color": "#60a5fa"},
    {"id": "draco", "name": "天龙星核", "glyph": "❖", "color": "#a855f7"},
    {"id": "phoenix", "name": "凤凰星焰", "glyph": "✹", "color": "#fb7185"},
    {"id": "cassiopeia", "name": "仙后星冠", "glyph": "★", "color": "#facc15"},
)
SYMBOL_META: dict[str, dict[str, str]] = {item["id"]: item for item in CONSTELLATION_SYMBOLS}

SKILLS_META: dict[str, dict[str, Any]] = {
    "star_sight": {
        "id": "star_sight",
        "name": "星瞳透视",
        "uses": 1,
        "desc": "仅向施放者短暂透视 3 张未翻开星牌的星座符号（每局 1 次）",
    },
    "shuffle_nebula": {
        "id": "shuffle_nebula",
        "name": "星云洗牌",
        "uses": 1,
        "desc": "随机打乱 6 张未翻开星牌的位置，彻底扰乱对手记忆（每局 1 次）",
    },
    "double_star": {
        "id": "double_star",
        "name": "双星增幅",
        "uses": 1,
        "desc": "本回合下一次成功配对获得双倍积分（每局 1 次）",
    },
}


def _opponent(actor: ActorId) -> ActorId:
    return "bot" if actor == "human" else "human"


def _derange_values(values: list[str], rng: random.Random) -> list[str]:
    """Shuffle values so at least one position changes whenever possible."""
    if len(values) < 2:
        return list(values)
    result = list(values)
    for _ in range(16):
        rng.shuffle(result)
        if result != values:
            return result
    # Guaranteed rotation fallback if all elements aren't identical
    return values[1:] + values[:1]


class MemoryDuelGame:
    """技能记忆翻牌：6×6 星空星座配对、连击额外回合、战术技能牌与真实记忆衰减 AI。"""

    GAME_TYPE: str = "memory_duel"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "技能记忆翻牌"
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
            raise ValueError("技能记忆翻牌仅支持 duel 模式")
        self.mode: str = "duel"
        self.seed: int = (
            int(seed) if is_strict_int(seed) else secrets.randbelow(2_147_483_647)
        )
        self._rng = random.Random(self.seed)
        self._ai_rng = random.Random(self.seed ^ 0x4E83D129)

        self.game_type: str = self.GAME_TYPE
        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: WinnerId = None
        self.winner_ids: list[str] = []
        self.turn: ActorId = "human"
        self.move_count: int = 0
        self.seq: int = 0

        # Private hidden deck of 36 cards (18 pairs) — NEVER leaked before reveal/finish!
        deck = [item["id"] for item in CONSTELLATION_SYMBOLS for _ in range(2)]
        self._rng.shuffle(deck)
        self._deck: list[str] = deck

        self.matched_by: list[ActorId | None] = [None] * TOTAL_CARDS
        self.face_up_indices: list[int] = []

        self.players: dict[ActorId, dict[str, Any]] = {
            "human": self._new_player_state(),
            "bot": self._new_player_state(),
        }

        # Active per-turn states
        self._double_star_active: bool = False
        self._active_peek: dict[str, Any] | None = None  # {"caster": actor, "cards": {idx: sym}}
        self.last_mismatch: dict[str, Any] | None = None
        self.last_match: dict[str, Any] | None = None
        self.last_shuffle_indices: list[int] = []

        # Realistic Memory-Decay Bot Memory: index -> {"symbol": str, "seen_at": int}
        self._bot_memory: dict[int, dict[str, Any]] = {}
        self.bot_recall_prob: float = BOT_RECALL_PROB[self.difficulty]

        self.events: list[dict[str, Any]] = []
        self.status_text: str = "技能记忆翻牌开始！翻开两张星牌寻找星座配对，成功配对获额外回合！"
        self._push_event(self.status_text, kind="start")

    @staticmethod
    def _new_player_state() -> dict[str, Any]:
        return {
            "pairs": 0,
            "score": 0,
            "streak": 0,
            "max_streak": 0,
            "skills": {
                "star_sight": True,
                "shuffle_nebula": True,
                "double_star": True,
            },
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

    def _unmatched_indices(self, *, exclude_face_up: bool = True) -> list[int]:
        face_set = set(self.face_up_indices) if exclude_face_up else set()
        return [
            i
            for i in range(TOTAL_CARDS)
            if self.matched_by[i] is None and i not in face_set
        ]

    def _bot_observe(self, index: int, symbol: str) -> None:
        if self.matched_by[index] is None:
            self._bot_memory[index] = {
                "symbol": symbol,
                "seen_at": self.move_count,
            }

    def _bot_forget(self, indices: list[int]) -> None:
        for idx in indices:
            self._bot_memory.pop(idx, None)

    def _bot_recall_prob_for_entry(self, entry: Mapping[str, Any], level: Difficulty) -> float:
        base = BOT_RECALL_PROB[level]
        age = max(0, self.move_count - int(entry.get("seen_at", self.move_count)))
        # Grace window of 2 moves so fresh cards match difficulty recall rate cleanly
        effective_age = max(0, age - 2)
        decayed = base - effective_age * BOT_DECAY_PER_MOVE[level]
        return max(0.15, min(0.99, decayed))

    def _bot_recall_map(self, level: Difficulty) -> dict[int, str]:
        """Sample Bot's recalled card map using difficulty-calibrated recall probability + decay."""
        recalled: dict[int, str] = {}
        for idx, entry in list(self._bot_memory.items()):
            if self.matched_by[idx] is not None:
                self._bot_memory.pop(idx, None)
                continue
            p = self._bot_recall_prob_for_entry(entry, level)
            if self._ai_rng.random() < p:
                recalled[idx] = str(entry["symbol"])
        return recalled

    def _finalize(self, winner: WinnerId, reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [winner] if winner in ("human", "bot") else []
        self.status_text = reason
        self._push_event(reason, kind="finish", actor=winner if winner in ("human", "bot") else None)

    def _check_all_matched(self) -> None:
        total_matched = self.players["human"]["pairs"] + self.players["bot"]["pairs"]
        if total_matched < TOTAL_PAIRS:
            return
        hs = int(self.players["human"]["score"])
        bs = int(self.players["bot"]["score"])
        hp = int(self.players["human"]["pairs"])
        bp = int(self.players["bot"]["pairs"])
        if hs > bs:
            self._finalize("human", f"全部 18 组星座配对完成！你以 {hs}:{bs} 分（{hp}:{bp} 对）获胜！")
        elif bs > hs:
            self._finalize("bot", f"全部 18 组星座配对完成！星穹对手以 {bs}:{hs} 分（{bp}:{hp} 对）获胜。")
        elif hp > bp:
            self._finalize("human", f"积分打平 {hs}:{bs}，你凭借更多配对数（{hp}:{bp}）获胜！")
        elif bp > hp:
            self._finalize("bot", f"积分打平 {hs}:{bs}，星穹对手凭借更多配对数（{bp}:{hp}）获胜。")
        else:
            self._finalize("draw", f"全部 18 组星座配对完成，双方 {hs}:{bs} 分且配对数相同，战成平局！")

    def _apply_flip(self, actor: ActorId, data: Mapping[str, Any]) -> dict[str, Any]:
        raw_idx = data.get("index")
        if not is_strict_int(raw_idx):
            raise ValueError("flip 操作必须提供整数卡牌索引 index")
        idx = int(raw_idx)  # type: ignore[arg-type]
        if not (0 <= idx < TOTAL_CARDS):
            raise ValueError(f"卡牌索引必须在 0..{TOTAL_CARDS - 1} 范围内")
        if self.matched_by[idx] is not None:
            raise ValueError("该卡牌已配对消除")
        if idx in self.face_up_indices:
            raise ValueError("该卡牌已处于翻开状态，请选择另一张牌")

        self.move_count += 1
        symbol = self._deck[idx]
        self._bot_observe(idx, symbol)
        self.last_shuffle_indices = []

        # First flip of a pair attempt
        if len(self.face_up_indices) == 0:
            self.face_up_indices = [idx]
            self.last_mismatch = None
            self.last_match = None
            actor_label = "你" if actor == "human" else "星穹对手"
            self.status_text = (
                f"{actor_label}翻开了 {SYMBOL_META[symbol]['name']}，请翻开第二张星牌。"
            )
            return {
                "ok": True,
                "action": "flip",
                "actor": actor,
                "flip_number": 1,
                "index": idx,
                "symbol": symbol,
                "resolved": False,
                "matched": False,
                "extra_turn": False,
                "turn": self.turn,
                "finished": self.finished,
                "winner": self.winner,
            }

        # Second flip -> resolve match or mismatch!
        first_idx = self.face_up_indices[0]
        first_sym = self._deck[first_idx]
        second_idx = idx
        second_sym = symbol

        self.face_up_indices = []
        state = self.players[actor]
        actor_label = "你" if actor == "human" else "星穹对手"

        if first_sym == second_sym:
            # MATCH!
            self.matched_by[first_idx] = actor
            self.matched_by[second_idx] = actor
            self._bot_forget([first_idx, second_idx])

            if self._active_peek is not None:
                self._active_peek["cards"].pop(first_idx, None)
                self._active_peek["cards"].pop(second_idx, None)
                if not self._active_peek["cards"]:
                    self._active_peek = None

            state["pairs"] += 1
            state["streak"] += 1
            state["max_streak"] = max(state["max_streak"], state["streak"])

            streak_bonus = STREAK_BONUS_POINTS if state["streak"] >= 2 else 0
            double_applied = self._double_star_active
            multiplier = 2 if double_applied else 1
            points_gained = (BASE_PAIR_POINTS + streak_bonus) * multiplier
            state["score"] += points_gained
            self._double_star_active = False

            self.last_mismatch = None
            self.last_match = {
                "actor": actor,
                "indices": [first_idx, second_idx],
                "symbol": first_sym,
                "points_gained": points_gained,
                "streak": state["streak"],
                "streak_bonus": streak_bonus,
                "double_applied": double_applied,
            }

            self._check_all_matched()
            if not self.finished:
                self.turn = actor  # EXTRA TURN!
                bonus_note = f"（{state['streak']} 连击 +{streak_bonus}）" if streak_bonus else ""
                double_note = "【双星增幅×2】" if double_applied else ""
                self.status_text = (
                    f"{actor_label}成功配对【{SYMBOL_META[first_sym]['name']}】{double_note}"
                    f"{bonus_note}，+{points_gained} 分，获得额外回合！"
                )
                self._push_event(self.status_text, kind="match", actor=actor)

            return {
                "ok": True,
                "action": "flip",
                "actor": actor,
                "flip_number": 2,
                "index": second_idx,
                "symbol": second_sym,
                "pair_indices": [first_idx, second_idx],
                "resolved": True,
                "matched": True,
                "points_gained": points_gained,
                "base_points": BASE_PAIR_POINTS,
                "streak": state["streak"],
                "streak_bonus": streak_bonus,
                "double_applied": double_applied,
                "extra_turn": not self.finished,
                "turn": self.turn,
                "finished": self.finished,
                "winner": self.winner,
            }

        # MISMATCH!
        state["streak"] = 0
        self._double_star_active = False
        self._active_peek = None
        self.last_match = None
        self.last_mismatch = {
            "actor": actor,
            "cards": [
                {"index": first_idx, "symbol": first_sym},
                {"index": second_idx, "symbol": second_sym},
            ],
            "move_count": self.move_count,
        }
        opp = _opponent(actor)
        self.turn = opp
        next_label = "你" if opp == "human" else "星穹对手"
        self.status_text = (
            f"{actor_label}翻开【{SYMBOL_META[first_sym]['name']}】与"
            f"【{SYMBOL_META[second_sym]['name']}】未能配对，盖回星牌，轮到{next_label}。"
        )
        self._push_event(self.status_text, kind="mismatch", actor=actor)
        return {
            "ok": True,
            "action": "flip",
            "actor": actor,
            "flip_number": 2,
            "index": second_idx,
            "symbol": second_sym,
            "pair_indices": [first_idx, second_idx],
            "resolved": True,
            "matched": False,
            "points_gained": 0,
            "streak": 0,
            "streak_bonus": 0,
            "double_applied": False,
            "extra_turn": False,
            "last_mismatch": dict(self.last_mismatch),
            "turn": self.turn,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_skill(self, actor: ActorId, data: Mapping[str, Any]) -> dict[str, Any]:
        skill_id = str(data.get("skill") or data.get("skill_id") or "").strip().lower()
        if skill_id not in SKILLS_META:
            raise ValueError(f"未知技能：{skill_id}")

        state = self.players[actor]
        if not state["skills"].get(skill_id, False):
            raise ValueError(f"技能【{SKILLS_META[skill_id]['name']}】本局已使用")

        actor_label = "你" if actor == "human" else "星穹对手"

        if skill_id == "star_sight":
            candidates = self._unmatched_indices(exclude_face_up=True)
            if not candidates:
                raise ValueError("当前没有可供透视的未翻开星牌")
            count = min(STAR_SIGHT_COUNT, len(candidates))
            chosen = sorted(self._rng.sample(candidates, count))
            peek_map = {idx: self._deck[idx] for idx in chosen}

            state["skills"]["star_sight"] = False
            self.move_count += 1
            self._active_peek = {"caster": actor, "cards": peek_map}
            if actor == "bot":
                for idx, sym in peek_map.items():
                    self._bot_observe(idx, sym)

            self.status_text = f"{actor_label}施放【星瞳透视】，暗中窥探了 {count} 张星牌！"
            self._push_event(self.status_text, kind="skill", actor=actor)
            return {
                "ok": True,
                "action": "skill",
                "actor": actor,
                "skill": "star_sight",
                # Only return symbols directly to the caster's action response; to_dict enforces viewer_id isolation!
                "peeked_cards": (
                    [{"index": idx, "symbol": sym} for idx, sym in peek_map.items()]
                    if actor == "human"
                    else []
                ),
                "peeked_count": count,
                "turn": self.turn,
                "finished": self.finished,
                "winner": self.winner,
            }

        if skill_id == "shuffle_nebula":
            if self.face_up_indices:
                raise ValueError("翻开第一张牌后不可使用星云洗牌，请先完成本次配对")
            candidates = self._unmatched_indices(exclude_face_up=True)
            if len(candidates) < 2:
                raise ValueError("剩余未配对星牌不足 2 张，无法施放星云洗牌")
            count = min(SHUFFLE_NEBULA_COUNT, len(candidates))
            chosen = sorted(self._rng.sample(candidates, count))
            orig_symbols = [self._deck[idx] for idx in chosen]
            new_symbols = _derange_values(orig_symbols, self._rng)
            for idx, sym in zip(chosen, new_symbols, strict=True):
                self._deck[idx] = sym

            state["skills"]["shuffle_nebula"] = False
            self.move_count += 1
            self.last_mismatch = None
            self._active_peek = None
            self.last_shuffle_indices = list(chosen)
            # Bot strictly forgets every card affected by shuffle_nebula!
            self._bot_forget(chosen)

            self.status_text = (
                f"{actor_label}施放【星云洗牌】，{count} 张星牌位置发生星轨错位！"
            )
            self._push_event(self.status_text, kind="skill", actor=actor)
            return {
                "ok": True,
                "action": "skill",
                "actor": actor,
                "skill": "shuffle_nebula",
                "shuffled_indices": list(chosen),
                "turn": self.turn,
                "finished": self.finished,
                "winner": self.winner,
            }

        # double_star
        if self._double_star_active:
            raise ValueError("双星增幅效果已处于激活状态")
        state["skills"]["double_star"] = False
        self._double_star_active = True
        self.move_count += 1
        self.status_text = f"{actor_label}激活【双星增幅】！本回合下一次成功配对将获得双倍积分！"
        self._push_event(self.status_text, kind="skill", actor=actor)
        return {
            "ok": True,
            "action": "skill",
            "actor": actor,
            "skill": "double_star",
            "double_star_active": True,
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
            winner: WinnerId = "bot" if actor == "human" else "human"
            reason = (
                "你选择认输，星穹对手赢得技能记忆翻牌对决。"
                if actor == "human"
                else "星穹对手认输，你赢得技能记忆翻牌对决！"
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

        if act == "flip":
            return self._apply_flip(actor, payload)  # type: ignore[arg-type]
        if act == "skill":
            return self._apply_skill(actor, payload)  # type: ignore[arg-type]

        raise ValueError(f"不支持的技能记忆翻牌操作：{act}")

    @staticmethod
    def _find_known_pair(recalled: Mapping[int, str], unmatched: set[int]) -> tuple[int, int] | None:
        by_sym: dict[str, list[int]] = {}
        for idx, sym in recalled.items():
            if idx in unmatched:
                by_sym.setdefault(sym, []).append(idx)
        for indices in by_sym.values():
            if len(indices) >= 2:
                return indices[0], indices[1]
        return None

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        """Execute one complete Bot pair attempt (optional skill + flip 1 + flip 2)."""
        if not self.is_bot_turn():
            return None
        level = self.difficulty if difficulty is None else normalize_difficulty(difficulty)
        bot_state = self.players["bot"]
        skill_used: str | None = None

        # If a single card is already face-up on Bot's turn, finish flip 2 cleanly
        if len(self.face_up_indices) == 1:
            first_idx = self.face_up_indices[0]
            first_sym = self._deck[first_idx]
            unmatched = self._unmatched_indices(exclude_face_up=True)
            recalled = self._bot_recall_map(level)
            match_candidates = [
                idx for idx, sym in recalled.items() if idx in unmatched and sym == first_sym
            ]
            if match_candidates:
                second_idx = match_candidates[0]
            else:
                unknown = [idx for idx in unmatched if idx not in recalled]
                second_idx = self._ai_rng.choice(unknown if unknown else unmatched)
            flip2 = self._apply_flip("bot", {"index": second_idx})
            return {
                "ok": True,
                "action": "bot_turn",
                "actor": "bot",
                "skill_used": None,
                "flipped_indices": [first_idx, second_idx],
                "matched": flip2["matched"],
                "points_gained": flip2["points_gained"],
                "extra_turn": flip2["extra_turn"],
                "turn": self.turn,
                "finished": self.finished,
                "winner": self.winner,
            }

        unmatched_list = self._unmatched_indices(exclude_face_up=True)
        unmatched_set = set(unmatched_list)
        if len(unmatched_list) < 2:
            self._check_all_matched()
            return None

        recalled = self._bot_recall_map(level)
        known_pair = self._find_known_pair(recalled, unmatched_set)

        # Tactical skill usage before flipping
        if known_pair is None and bot_state["skills"]["star_sight"] and len(unmatched_list) >= 6:
            use_prob = 0.65 if level == "hard" else (0.45 if level == "normal" else 0.25)
            if self._ai_rng.random() < use_prob:
                self._apply_skill("bot", {"skill": "star_sight"})
                skill_used = "star_sight"
                # Bot just peeked 3 cards via active skill — refresh recalled view with those cards!
                if self._active_peek and self._active_peek["caster"] == "bot":
                    for idx, sym in self._active_peek["cards"].items():
                        recalled[idx] = sym
                known_pair = self._find_known_pair(recalled, unmatched_set)

        if (
            skill_used is None
            and known_pair is None
            and bot_state["skills"]["shuffle_nebula"]
            and len(unmatched_list) >= 10
            and self.players["human"]["pairs"] >= self.players["bot"]["pairs"] + 2
        ):
            use_prob = 0.7 if level == "hard" else (0.4 if level == "normal" else 0.2)
            if self._ai_rng.random() < use_prob:
                self._apply_skill("bot", {"skill": "shuffle_nebula"})
                skill_used = "shuffle_nebula"
                recalled = self._bot_recall_map(level)
                known_pair = self._find_known_pair(recalled, unmatched_set)

        if (
            known_pair is not None
            and bot_state["skills"]["double_star"]
            and not self._double_star_active
            and (bot_state["streak"] >= 1 or len(unmatched_list) <= 16 or level == "hard")
        ):
            self._apply_skill("bot", {"skill": "double_star"})
            skill_used = "double_star"

        if known_pair is not None:
            first_idx, second_idx = known_pair
            self._apply_flip("bot", {"index": first_idx})
            flip2 = self._apply_flip("bot", {"index": second_idx})
            return {
                "ok": True,
                "action": "bot_turn",
                "actor": "bot",
                "skill_used": skill_used,
                "flipped_indices": [first_idx, second_idx],
                "matched": flip2["matched"],
                "points_gained": flip2["points_gained"],
                "extra_turn": flip2["extra_turn"],
                "turn": self.turn,
                "finished": self.finished,
                "winner": self.winner,
            }

        # No known pair yet -> explore an unseen card for flip 1!
        unknown_first = [idx for idx in unmatched_list if idx not in recalled]
        first_idx = self._ai_rng.choice(unknown_first if unknown_first else unmatched_list)
        flip1 = self._apply_flip("bot", {"index": first_idx})
        first_sym = str(flip1["symbol"])

        # After seeing flip 1, check if recalled memory contains its partner!
        remaining = [idx for idx in unmatched_list if idx != first_idx]
        partner_candidates = [
            idx for idx, sym in recalled.items() if idx in remaining and sym == first_sym
        ]
        if partner_candidates:
            second_idx = partner_candidates[0]
        else:
            unknown_second = [idx for idx in remaining if idx not in recalled]
            second_idx = self._ai_rng.choice(unknown_second if unknown_second else remaining)

        flip2 = self._apply_flip("bot", {"index": second_idx})
        return {
            "ok": True,
            "action": "bot_turn",
            "actor": "bot",
            "skill_used": skill_used,
            "flipped_indices": [first_idx, second_idx],
            "matched": flip2["matched"],
            "points_gained": flip2["points_gained"],
            "extra_turn": flip2["extra_turn"],
            "turn": self.turn,
            "finished": self.finished,
            "winner": self.winner,
        }

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        """Serialize public state with STRICT zero-leak of unflipped face-down symbols."""
        norm_viewer = str(viewer_id).strip().lower()
        face_set = set(self.face_up_indices)

        # Peeked cards ONLY visible to the caster!
        viewer_peeks: dict[int, str] = {}
        if (
            self._active_peek is not None
            and not self.finished
            and self._active_peek["caster"] == norm_viewer
        ):
            viewer_peeks = dict(self._active_peek["cards"])

        cards: list[dict[str, Any]] = []
        for idx in range(TOTAL_CARDS):
            owner = self.matched_by[idx]
            is_matched = owner is not None
            is_face_up = idx in face_set
            is_peeked = idx in viewer_peeks
            reveal_symbol = self.finished or is_matched or is_face_up or is_peeked

            cards.append(
                {
                    "index": idx,
                    "row": idx // GRID_COLS,
                    "col": idx % GRID_COLS,
                    "matched": is_matched,
                    "matched_by": owner,
                    "face_up": is_face_up,
                    "peeked": is_peeked,
                    "symbol": self._deck[idx] if reveal_symbol else None,
                }
            )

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
            "grid_rows": GRID_ROWS,
            "grid_cols": GRID_COLS,
            "total_pairs": TOTAL_PAIRS,
            "matched_pairs": self.players["human"]["pairs"] + self.players["bot"]["pairs"],
            "cards": cards,
            "face_up_indices": list(self.face_up_indices),
            "double_star_active": self._double_star_active,
            "peeked_cards": [
                {"index": idx, "symbol": sym} for idx, sym in sorted(viewer_peeks.items())
            ],
            "last_mismatch": (
                {
                    "actor": self.last_mismatch["actor"],
                    "cards": [dict(c) for c in self.last_mismatch["cards"]],
                    "move_count": self.last_mismatch["move_count"],
                }
                if self.last_mismatch is not None
                else None
            ),
            "last_match": dict(self.last_match) if self.last_match is not None else None,
            "last_shuffle_indices": list(self.last_shuffle_indices),
            "players": {
                actor: {
                    "pairs": int(info["pairs"]),
                    "score": int(info["score"]),
                    "streak": int(info["streak"]),
                    "max_streak": int(info["max_streak"]),
                    "skills": dict(info["skills"]),
                }
                for actor, info in self.players.items()
            },
            "symbols_meta": {k: dict(v) for k, v in SYMBOL_META.items()},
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
            "human_pairs": int(self.players["human"]["pairs"]),
            "bot_pairs": int(self.players["bot"]["pairs"]),
            "human_score": int(self.players["human"]["score"]),
            "bot_score": int(self.players["bot"]["score"]),
            "human_max_streak": int(self.players["human"]["max_streak"]),
            "bot_max_streak": int(self.players["bot"]["max_streak"]),
            "status_text": self.status_text,
        }
