"""快艇骰子（Yahtzee）标准 13 回合双人对决引擎。

严格遵循官方 Yahtzee 规则：
- 双方各 13 个标准记分栏，进行 13 回合交替对决：
  - 上半区（Upper）：``ones`` ~ ``sixes``，上半区合计 ≥ 63 分获得 **+35 奖励分**。
  - 下半区（Lower）：``three_of_a_kind``（三条）、``four_of_a_kind``（四条）、
    ``full_house``（葫芦 25 分）、``small_straight``（小顺 30 分）、
    ``large_straight``（大顺 40 分）、``yahtzee``（快艇 50 分）、``chance``（全选）。
- 每回合最多掷 5 颗骰子 3 次，第 1 次全掷，第 2、3 次可锁定任意子集重掷，任意一次掷骰后均可立即记分。
- **官方额外快艇奖励（Yahtzee Bonus）与百搭规则（Joker Rule）**：
  - 若 ``yahtzee`` 栏已记 50 分后再次掷出快艇，每次立即额外奖励 **+100 分**（可无限叠加）。
  - 当 ``yahtzee`` 栏已填写（50 分或 0 分）后再次掷出点数 ``f`` 的快艇：
    1. 若对应的上半区栏（``ones``..``sixes``）尚未使用，必须记入该上半区栏（得 ``5*f`` 分）。
    2. 若对应上半区栏已使用，则可按百搭（Joker）记入任意未用的下半区栏，直接获得满分
       （``full_house=25``、``small_straight=30``、``large_straight=40``、
       ``three_of_a_kind/four_of_a_kind/chance=五骰之和``），或在其他上半区栏记 0 分。
- ``to_dict()`` 实时附带 ``preview_scores``（当前骰面下每个未填栏位的精确得分预览）与
  ``legal_categories``，便于前端即时高亮与一键记分。
- 内置精确多重集概率期望值（Exact Multinomial EV）AI，支持 ``easy`` / ``normal`` / ``hard`` 三档难度。
"""

from __future__ import annotations

import itertools
import math
import random
import secrets
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

Actor = Literal["human", "bot"]
Difficulty = Literal["easy", "normal", "hard"]

VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

DICE_COUNT = 5
MAX_ROLLS = 3
TOTAL_ROUNDS = 13
UPPER_BONUS_THRESHOLD = 63
UPPER_BONUS_POINTS = 35
YAHTZEE_POINTS = 50
YAHTZEE_BONUS_POINTS = 100
FULL_HOUSE_POINTS = 25
SMALL_STRAIGHT_POINTS = 30
LARGE_STRAIGHT_POINTS = 40
MAX_EVENTS = 100

UPPER_CATEGORIES: tuple[str, ...] = (
    "ones",
    "twos",
    "threes",
    "fours",
    "fives",
    "sixes",
)
LOWER_CATEGORIES: tuple[str, ...] = (
    "three_of_a_kind",
    "four_of_a_kind",
    "full_house",
    "small_straight",
    "large_straight",
    "yahtzee",
    "chance",
)
ALL_CATEGORIES: tuple[str, ...] = UPPER_CATEGORIES + LOWER_CATEGORIES
CATEGORY_SET: frozenset[str] = frozenset(ALL_CATEGORIES)
UPPER_FACE_BY_CATEGORY: dict[str, int] = {
    cat: idx + 1 for idx, cat in enumerate(UPPER_CATEGORIES)
}
UPPER_CATEGORY_BY_FACE: dict[int, str] = {
    idx + 1: cat for idx, cat in enumerate(UPPER_CATEGORIES)
}

CATEGORY_META: tuple[dict[str, Any], ...] = (
    {"key": "ones", "name": "一点", "section": "upper", "face": 1, "desc": "所有 1 点之和"},
    {"key": "twos", "name": "二点", "section": "upper", "face": 2, "desc": "所有 2 点之和"},
    {"key": "threes", "name": "三点", "section": "upper", "face": 3, "desc": "所有 3 点之和"},
    {"key": "fours", "name": "四点", "section": "upper", "face": 4, "desc": "所有 4 点之和"},
    {"key": "fives", "name": "五点", "section": "upper", "face": 5, "desc": "所有 5 点之和"},
    {"key": "sixes", "name": "六点", "section": "upper", "face": 6, "desc": "所有 6 点之和"},
    {"key": "three_of_a_kind", "name": "三条", "section": "lower", "desc": "至少 3 颗相同：五骰之和"},
    {"key": "four_of_a_kind", "name": "四条", "section": "lower", "desc": "至少 4 颗相同：五骰之和"},
    {"key": "full_house", "name": "葫芦", "section": "lower", "desc": "3 颗相同 + 2 颗相同：25 分"},
    {"key": "small_straight", "name": "小顺", "section": "lower", "desc": "4 颗连续点数：30 分"},
    {"key": "large_straight", "name": "大顺", "section": "lower", "desc": "5 颗连续点数：40 分"},
    {"key": "yahtzee", "name": "快艇", "section": "lower", "desc": "5 颗完全相同：50 分"},
    {"key": "chance", "name": "全选", "section": "lower", "desc": "任意组合：五骰之和"},
)
CATEGORY_NAME_MAP: dict[str, str] = {m["key"]: m["name"] for m in CATEGORY_META}

_SMALL_STRAIGHT_SETS: tuple[frozenset[int], ...] = (
    frozenset({1, 2, 3, 4}),
    frozenset({2, 3, 4, 5}),
    frozenset({3, 4, 5, 6}),
)
_LARGE_STRAIGHT_SETS: tuple[frozenset[int], ...] = (
    frozenset({1, 2, 3, 4, 5}),
    frozenset({2, 3, 4, 5, 6}),
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _opponent_of(actor: Actor) -> Actor:
    return "bot" if actor == "human" else "human"


def _actor_label(actor: Actor) -> str:
    return "玩家" if actor == "human" else "星灵"


def _normalize_difficulty(value: Any) -> Difficulty:
    text = str(value or "normal").strip().lower()
    if text not in VALID_DIFFICULTIES:
        raise ValueError(f"无效的难度：{value!r}（仅支持 easy / normal / hard）")
    return text  # type: ignore[return-value]


def is_yahtzee_dice(dice: list[int] | tuple[int, ...]) -> bool:
    return len(dice) == DICE_COUNT and len(set(dice)) == 1


def score_category_raw(
    dice: list[int] | tuple[int, ...],
    category: str,
    *,
    joker_lower: bool = False,
) -> int:
    """Compute exact score for ``dice`` in ``category``.

    When ``joker_lower=True`` (bonus Yahtzee with matching upper box already filled),
    official Yahtzee Joker rules grant full value to Lower Section fixed-score boxes.
    """
    if len(dice) != DICE_COUNT:
        raise ValueError("骰子数量必须为 5")
    if category in UPPER_FACE_BY_CATEGORY:
        face = UPPER_FACE_BY_CATEGORY[category]
        return sum(d for d in dice if d == face)

    total = sum(dice)
    counts = Counter(dice)
    freq = sorted(counts.values())
    unique = frozenset(dice)

    if category == "three_of_a_kind":
        return total if (joker_lower or freq[-1] >= 3) else 0
    if category == "four_of_a_kind":
        return total if (joker_lower or freq[-1] >= 4) else 0
    if category == "full_house":
        return FULL_HOUSE_POINTS if (joker_lower or freq == [2, 3]) else 0
    if category == "small_straight":
        if joker_lower or any(s.issubset(unique) for s in _SMALL_STRAIGHT_SETS):
            return SMALL_STRAIGHT_POINTS
        return 0
    if category == "large_straight":
        if joker_lower or unique in _LARGE_STRAIGHT_SETS:
            return LARGE_STRAIGHT_POINTS
        return 0
    if category == "yahtzee":
        return YAHTZEE_POINTS if freq[-1] == 5 else 0
    if category == "chance":
        return total
    raise ValueError(f"未知的记分栏位：{category!r}")


def _build_roll_distributions() -> tuple[tuple[tuple[tuple[int, ...], float], ...], ...]:
    """Precompute exact multinomial probability distributions for rerolling ``k = 0..5`` dice."""
    dists: list[tuple[tuple[tuple[int, ...], float], ...]] = []
    fact = [math.factorial(i) for i in range(DICE_COUNT + 1)]
    for k in range(DICE_COUNT + 1):
        denom = float(6**k)
        entries: list[tuple[tuple[int, ...], float]] = []
        for combo in itertools.combinations_with_replacement(range(1, 7), k):
            counts = Counter(combo)
            ways = fact[k]
            for c in counts.values():
                ways //= fact[c]
            entries.append((combo, ways / denom))
        dists.append(tuple(entries))
    return tuple(dists)


_ROLL_DISTRIBUTIONS = _build_roll_distributions()


@dataclass(slots=True)
class YahtzeeScorecard:
    """Single player's 13-slot Yahtzee scorecard with Upper Bonus and Yahtzee Bonus."""

    scores: dict[str, int | None] = field(
        default_factory=lambda: {cat: None for cat in ALL_CATEGORIES}
    )
    yahtzee_bonus_count: int = 0

    @property
    def upper_subtotal(self) -> int:
        return sum(self.scores[cat] or 0 for cat in UPPER_CATEGORIES)

    @property
    def upper_bonus(self) -> int:
        return UPPER_BONUS_POINTS if self.upper_subtotal >= UPPER_BONUS_THRESHOLD else 0

    @property
    def upper_total(self) -> int:
        return self.upper_subtotal + self.upper_bonus

    @property
    def lower_subtotal(self) -> int:
        return sum(self.scores[cat] or 0 for cat in LOWER_CATEGORIES)

    @property
    def yahtzee_bonus(self) -> int:
        return self.yahtzee_bonus_count * YAHTZEE_BONUS_POINTS

    @property
    def total_score(self) -> int:
        return self.upper_total + self.lower_subtotal + self.yahtzee_bonus

    @property
    def filled_count(self) -> int:
        return sum(1 for val in self.scores.values() if val is not None)

    def unused_categories(self) -> list[str]:
        return [cat for cat in ALL_CATEGORIES if self.scores[cat] is None]

    def evaluate_dice_context(
        self, dice: list[int] | tuple[int, ...]
    ) -> tuple[dict[str, int], list[str], bool, str | None, int]:
        """Return ``(preview_scores, legal_categories, joker_active, forced_cat, bonus_pending)``."""
        unused = self.unused_categories()
        if len(dice) != DICE_COUNT or not unused:
            return {}, [], False, None, 0

        is_bonus_yahtzee = is_yahtzee_dice(dice) and self.scores["yahtzee"] is not None
        bonus_pending = (
            YAHTZEE_BONUS_POINTS
            if (is_bonus_yahtzee and self.scores["yahtzee"] == YAHTZEE_POINTS)
            else 0
        )

        forced_cat: str | None = None
        joker_lower = False
        if is_bonus_yahtzee:
            matching_upper = UPPER_CATEGORY_BY_FACE[dice[0]]
            if self.scores[matching_upper] is None:
                forced_cat = matching_upper
            else:
                joker_lower = True

        preview: dict[str, int] = {}
        for cat in unused:
            preview[cat] = score_category_raw(dice, cat, joker_lower=joker_lower)

        if forced_cat is not None:
            legal = [forced_cat]
        elif joker_lower:
            open_lower = [c for c in LOWER_CATEGORIES if self.scores[c] is None]
            legal = open_lower if open_lower else list(unused)
        else:
            legal = list(unused)
        return preview, legal, is_bonus_yahtzee, forced_cat, bonus_pending

    def as_dict(self) -> dict[str, Any]:
        return {
            "scores": dict(self.scores),
            "upper_subtotal": self.upper_subtotal,
            "upper_bonus": self.upper_bonus,
            "upper_bonus_remaining": max(0, UPPER_BONUS_THRESHOLD - self.upper_subtotal),
            "upper_total": self.upper_total,
            "lower_subtotal": self.lower_subtotal,
            "yahtzee_bonus_count": self.yahtzee_bonus_count,
            "yahtzee_bonus": self.yahtzee_bonus,
            "total_score": self.total_score,
            "filled_count": self.filled_count,
            "remaining_count": TOTAL_ROUNDS - self.filled_count,
        }


class YahtzeeGame:
    """快艇骰子（Yahtzee）双人对决引擎。"""

    GAME_TYPE: str = "yahtzee"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "快艇骰子"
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
        self.difficulty: Difficulty = _normalize_difficulty(difficulty)
        mode_norm = str(mode or "duel").strip().lower()
        if mode_norm != "duel":
            raise ValueError(f"快艇骰子仅支持 duel 模式，收到：{mode!r}")
        self.mode: str = "duel"
        self.seed: int | None = seed
        self._rng: random.Random = (
            random.Random(seed) if seed is not None else random.Random(secrets.randbits(64))
        )

        first_raw = str(
            kwargs.get("first_actor") or kwargs.get("first_player") or "human"
        ).strip().lower()
        if first_raw == "random":
            starter: Actor = self._rng.choice(("human", "bot"))
        elif first_raw in VALID_ACTORS:
            starter = first_raw  # type: ignore[assignment]
        else:
            raise ValueError(f"无效的先手方：{first_raw!r}")

        self.first_actor: Actor = starter
        self.turn: Actor = starter
        self.round_number: int = 1
        self.total_rounds: int = TOTAL_ROUNDS
        self.phase: str = "rolling"
        self.finished: bool = False
        self.winner: Literal["human", "bot", "draw"] | None = None
        self.winner_ids: list[str] = []
        self.win_reason: str = ""
        self.move_count: int = 0
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []
        self._event_seq: int = 0

        self.dice: list[int] = []
        self.held: list[bool] = [False] * DICE_COUNT
        self.rolls_used: int = 0
        self.scorecards: dict[Actor, YahtzeeScorecard] = {
            "human": YahtzeeScorecard(),
            "bot": YahtzeeScorecard(),
        }
        self.last_scored: dict[str, Any] | None = None

        self._push_event(
            "system",
            "game_start",
            f"快艇骰子 13 回合对决开始！{_actor_label(starter)}先手掷骰。",
            starter=starter,
        )
        self._refresh_status_text()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _push_event(
        self, actor: str, kind: str, text: str, **extra: Any
    ) -> dict[str, Any]:
        self._event_seq += 1
        ev: dict[str, Any] = {
            "seq": self._event_seq,
            "round": self.round_number,
            "actor": actor,
            "kind": kind,
            "type": kind,
            "text": text,
        }
        ev.update(extra)
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            del self.events[:-MAX_EVENTS]
        return ev

    def _refresh_status_text(self) -> None:
        if self.finished:
            h_tot = self.scorecards["human"].total_score
            b_tot = self.scorecards["bot"].total_score
            if self.winner == "human":
                self.status_text = f"玩家获胜（{h_tot} : {b_tot}）！{self.win_reason}"
            elif self.winner == "bot":
                self.status_text = f"星灵获胜（{b_tot} : {h_tot}）！{self.win_reason}"
            else:
                self.status_text = f"双方平局（{h_tot} : {b_tot}）！{self.win_reason}"
            return

        label = _actor_label(self.turn)
        if self.rolls_used == 0:
            self.status_text = f"第 {self.round_number}/{TOTAL_ROUNDS} 回合 · 轮到{label}，请掷出 5 颗骰子。"
        elif self.rolls_used < MAX_ROLLS:
            left = MAX_ROLLS - self.rolls_used
            self.status_text = (
                f"第 {self.round_number}/{TOTAL_ROUNDS} 回合 · {label}还可重掷 {left} 次，或直接选择记分栏。"
            )
        else:
            self.status_text = (
                f"第 {self.round_number}/{TOTAL_ROUNDS} 回合 · {label}已用尽 3 次掷骰，请选择记分栏。"
            )

    def _parse_hold_from_payload(self, payload: Mapping[str, Any]) -> list[bool] | None:
        if "hold" in payload and payload["hold"] is not None:
            raw = payload["hold"]
            if not isinstance(raw, list):
                raise ValueError("hold 必须是布尔列表（长度 5）或索引列表")
            if len(raw) == DICE_COUNT and all(isinstance(x, bool) for x in raw):
                return list(raw)
            if all(_is_strict_int(x) for x in raw):
                return self._indices_to_hold(raw)
            raise ValueError("hold 格式错误：请传入长度 5 的布尔列表或 0..4 索引列表")
        if "hold_indices" in payload and payload["hold_indices"] is not None:
            raw_idx = payload["hold_indices"]
            if not isinstance(raw_idx, list) or not all(_is_strict_int(x) for x in raw_idx):
                raise ValueError("hold_indices 必须是 0..4 的整数列表")
            return self._indices_to_hold(raw_idx)
        return None

    @staticmethod
    def _indices_to_hold(indices: list[int]) -> list[bool]:
        mask = [False] * DICE_COUNT
        for idx in indices:
            if not (0 <= idx < DICE_COUNT):
                raise ValueError(f"骰子索引越界：{idx}（合法范围 0..4）")
            mask[idx] = True
        return mask

    def _finish(self, winner: Literal["human", "bot", "draw"], reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [] if winner == "draw" else [winner]
        self.win_reason = reason
        self._push_event("system", "game_over", reason, winner=winner)
        self._refresh_status_text()

    # ------------------------------------------------------------------
    # Public contract methods
    # ------------------------------------------------------------------

    def is_bot_turn(self) -> bool:
        return not self.finished and self.turn == "bot"

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if actor_id not in VALID_ACTORS:
            raise ValueError(f"无效的行动方：{actor_id!r}")
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是字典对象")  # noqa: TRY004
        if self.finished:
            raise ValueError("对局已结束，无法继续操作")

        actor: Actor = actor_id  # type: ignore[assignment]
        action = str(payload.get("action") or payload.get("type") or "").strip().lower()

        if action == "resign":
            opp = _opponent_of(actor)
            self.move_count += 1
            self._finish(opp, f"{_actor_label(actor)}主动认输，{_actor_label(opp)}获胜。")
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": True,
                "winner": self.winner,
            }

        if actor != self.turn:
            raise ValueError(f"当前轮到{_actor_label(self.turn)}行动，不能由{_actor_label(actor)}操作")

        if action == "toggle_hold":
            if self.rolls_used == 0:
                raise ValueError("尚未掷骰，无法锁定骰子")
            if self.rolls_used >= MAX_ROLLS:
                raise ValueError("本回合已无重掷次数，请直接记分")
            idx = payload.get("index")
            if not _is_strict_int(idx) or not (0 <= int(idx) < DICE_COUNT):  # type: ignore[arg-type]
                raise ValueError("toggle_hold 需要提供 0..4 的整数 index")
            i = int(idx)  # type: ignore[arg-type]
            self.held[i] = not self.held[i]
            return {
                "ok": True,
                "action": "toggle_hold",
                "actor": actor,
                "held": list(self.held),
                "finished": False,
                "winner": None,
            }

        if action == "set_hold":
            if self.rolls_used == 0:
                raise ValueError("尚未掷骰，无法锁定骰子")
            if self.rolls_used >= MAX_ROLLS:
                raise ValueError("本回合已无重掷次数，请直接记分")
            parsed = self._parse_hold_from_payload(payload)
            if parsed is None:
                raise ValueError("set_hold 需要提供 hold 或 hold_indices")
            self.held = parsed
            return {
                "ok": True,
                "action": "set_hold",
                "actor": actor,
                "held": list(self.held),
                "finished": False,
                "winner": None,
            }

        if action == "roll":
            if self.rolls_used >= MAX_ROLLS:
                raise ValueError("本回合 3 次掷骰已用尽，请选择记分栏")
            if self.rolls_used == 0:
                self.held = [False] * DICE_COUNT
                self.dice = [self._rng.randint(1, 6) for _ in range(DICE_COUNT)]
                self.rolls_used = 1
            else:
                parsed_hold = self._parse_hold_from_payload(payload)
                if parsed_hold is not None:
                    self.held = parsed_hold
                for idx in range(DICE_COUNT):
                    if not self.held[idx]:
                        self.dice[idx] = self._rng.randint(1, 6)
                self.rolls_used += 1

            self.move_count += 1
            self.phase = "must_score" if self.rolls_used >= MAX_ROLLS else "rolling"
            dice_str = " ".join(str(d) for d in self.dice)
            ev = self._push_event(
                actor,
                "roll",
                f"{_actor_label(actor)}第 {self.rolls_used} 掷：[{dice_str}]。",
                dice=list(self.dice),
                held=list(self.held),
                rolls_used=self.rolls_used,
            )
            self._refresh_status_text()
            preview, legal, joker_active, forced_cat, bonus_pending = (
                self.scorecards[actor].evaluate_dice_context(self.dice)
            )
            return {
                "ok": True,
                "action": "roll",
                "actor": actor,
                "dice": list(self.dice),
                "held": list(self.held),
                "rolls_used": self.rolls_used,
                "rolls_left": MAX_ROLLS - self.rolls_used,
                "preview_scores": preview,
                "legal_categories": legal,
                "joker_active": joker_active,
                "joker_forced_category": forced_cat,
                "yahtzee_bonus_pending": bonus_pending,
                "event": ev,
                "finished": False,
                "winner": None,
            }

        if action == "score":
            if self.rolls_used == 0 or len(self.dice) != DICE_COUNT:
                raise ValueError("请先至少掷一次骰子再记分")
            category = str(payload.get("category") or "").strip().lower()
            if category not in CATEGORY_SET:
                raise ValueError(f"无效的记分栏位：{category!r}")
            card = self.scorecards[actor]
            if card.scores[category] is not None:
                raise ValueError(f"记分栏【{CATEGORY_NAME_MAP[category]}】已使用")

            preview, legal, joker_active, forced_cat, bonus_pending = card.evaluate_dice_context(
                self.dice
            )
            if category not in legal:
                if forced_cat is not None:
                    raise ValueError(
                        f"触发快艇百搭规则：对应的上半区栏【{CATEGORY_NAME_MAP[forced_cat]}】尚未使用，必须先填入该栏！"
                    )
                if joker_active:
                    raise ValueError(
                        "触发快艇百搭规则：对应上半区栏已满且下半区仍有空栏，必须优先选择下半区栏位！"
                    )
                raise ValueError(f"当前不可选择记分栏：{category!r}")

            prev_upper_bonus = card.upper_bonus
            points = preview[category]
            card.scores[category] = points
            yahtzee_bonus_awarded = 0
            if bonus_pending > 0:
                card.yahtzee_bonus_count += 1
                yahtzee_bonus_awarded = bonus_pending
            upper_bonus_triggered = prev_upper_bonus == 0 and card.upper_bonus > 0

            self.move_count += 1
            scored_dice = list(self.dice)
            self.last_scored = {
                "actor": actor,
                "round": self.round_number,
                "category": category,
                "category_name": CATEGORY_NAME_MAP[category],
                "points": points,
                "yahtzee_bonus_awarded": yahtzee_bonus_awarded,
                "upper_bonus_triggered": upper_bonus_triggered,
                "joker_used": joker_active,
                "dice": scored_dice,
            }

            extras: list[str] = []
            if yahtzee_bonus_awarded:
                extras.append(f"额外快艇 +{yahtzee_bonus_awarded}")
            if upper_bonus_triggered:
                extras.append(f"上半区奖励 +{UPPER_BONUS_POINTS}")
            suffix = f"（{'，'.join(extras)}）" if extras else ""
            ev = self._push_event(
                actor,
                "score",
                f"{_actor_label(actor)}将 [{', '.join(map(str, scored_dice))}] 记入【{CATEGORY_NAME_MAP[category]}】得 {points} 分{suffix}。",
                category=category,
                points=points,
                yahtzee_bonus_awarded=yahtzee_bonus_awarded,
                upper_bonus_triggered=upper_bonus_triggered,
                dice=scored_dice,
            )

            # Clear turn dice state and advance turn / round / endgame
            self.dice = []
            self.held = [False] * DICE_COUNT
            self.rolls_used = 0

            if (
                self.scorecards["human"].filled_count == TOTAL_ROUNDS
                and self.scorecards["bot"].filled_count == TOTAL_ROUNDS
            ):
                h_tot = self.scorecards["human"].total_score
                b_tot = self.scorecards["bot"].total_score
                if h_tot > b_tot:
                    self._finish("human", f"13 回合结束，玩家以 {h_tot} : {b_tot} 胜出！")
                elif b_tot > h_tot:
                    self._finish("bot", f"13 回合结束，星灵以 {b_tot} : {h_tot} 胜出！")
                else:
                    self._finish("draw", f"13 回合战平，双方同获 {h_tot} 分！")
            else:
                next_actor = _opponent_of(actor)
                self.turn = next_actor
                self.phase = "rolling"
                if next_actor == self.first_actor:
                    self.round_number += 1
                self._refresh_status_text()

            return {
                "ok": True,
                "action": "score",
                "actor": actor,
                "category": category,
                "points": points,
                "yahtzee_bonus_awarded": yahtzee_bonus_awarded,
                "upper_bonus_triggered": upper_bonus_triggered,
                "total_score": card.total_score,
                "event": ev,
                "finished": self.finished,
                "winner": self.winner,
            }

        raise ValueError(
            f"无效行动：{action!r}（可选 roll / toggle_hold / set_hold / score / resign）"
        )

    # ------------------------------------------------------------------
    # Exact Multinomial Expected-Value AI (easy / normal / hard)
    # ------------------------------------------------------------------

    def _category_utility(
        self, card: YahtzeeScorecard, dice: tuple[int, ...] | list[int], cat: str, raw_pts: int, bonus_pending: int
    ) -> float:
        """Strategic utility of scoring ``cat`` for ``raw_pts`` (plus ``bonus_pending``).

        Balances immediate score, Upper Bonus (+35 at >=63) progress, and slot preservation cost.
        """
        val = float(raw_pts + bonus_pending)
        rem_slots = TOTAL_ROUNDS - card.filled_count

        if cat in UPPER_FACE_BY_CATEGORY:
            face = UPPER_FACE_BY_CATEGORY[cat]
            par = 3 * face
            if card.upper_bonus == 0:
                # Check if upper bonus is still reachable
                open_upper_max = sum(
                    5 * UPPER_FACE_BY_CATEGORY[c]
                    for c in UPPER_CATEGORIES
                    if card.scores[c] is None and c != cat
                )
                new_upper = card.upper_subtotal + raw_pts
                if new_upper >= UPPER_BONUS_THRESHOLD:
                    val += float(UPPER_BONUS_POINTS)
                elif new_upper + open_upper_max >= UPPER_BONUS_THRESHOLD:
                    # Value surplus/deficit relative to 3-of-a-kind par
                    val += (raw_pts - par) * 1.45
            # Slight discount for sacrificing a high upper box for 0 early
            if raw_pts == 0 and face >= 4:
                val -= face * 0.9
            return val

        # Lower Section opportunity-cost weights when taking 0 or low score
        if cat == "yahtzee":
            if raw_pts == YAHTZEE_POINTS:
                val += 14.0  # unlocks future +100 Yahtzee bonuses!
            else:
                val -= 10.5 if rem_slots > 4 else 4.0
        elif cat == "large_straight":
            if raw_pts == LARGE_STRAIGHT_POINTS:
                val += 3.0
            else:
                val -= 7.5 if rem_slots > 3 else 2.5
        elif cat == "small_straight":
            if raw_pts == 0:
                val -= 6.0 if rem_slots > 3 else 2.0
        elif cat == "full_house":
            if raw_pts == 0:
                val -= 5.5 if rem_slots > 3 else 2.0
        elif cat == "four_of_a_kind":
            if raw_pts == 0:
                val -= 5.0 if rem_slots > 3 else 1.5
        elif cat == "three_of_a_kind":
            if raw_pts == 0:
                val -= 4.0 if rem_slots > 3 else 1.2
        elif cat == "chance":
            # Keep Chance as a late-game safety valve unless high sum (22+)
            if raw_pts < 20 and rem_slots > 4:
                val -= (20 - raw_pts) * 0.55 + 3.0
            elif raw_pts < 23 and rem_slots > 6:
                val -= 2.5

        return val

    def _best_final_utility(
        self, card: YahtzeeScorecard, dice: tuple[int, ...] | list[int]
    ) -> tuple[float, str]:
        preview, legal, _joker, _forced, bonus_pending = card.evaluate_dice_context(dice)
        best_val = -1e9
        best_cat = legal[0]
        for cat in legal:
            u = self._category_utility(card, dice, cat, preview[cat], bonus_pending)
            if u > best_val:
                best_val = u
                best_cat = cat
        return best_val, best_cat

    def _choose_bot_hold_or_stop(self) -> tuple[bool, list[bool]]:
        """Decide whether Bot should stop & score now, or hold a subset and reroll.

        Returns ``(should_stop, hold_mask)``.
        """
        card = self.scorecards["bot"]
        dice = list(self.dice)
        rolls_left = MAX_ROLLS - self.rolls_used

        # Immediate Yahtzee: always stop and score!
        if is_yahtzee_dice(dice):
            return True, [True] * DICE_COUNT

        if self.difficulty == "easy":
            # Simple intuitive heuristic for easy difficulty
            counts = Counter(dice)
            top_face, top_cnt = counts.most_common(1)[0]
            if top_cnt >= 4 or (sorted(dice) in ([1, 2, 3, 4, 5], [2, 3, 4, 5, 6])):
                return True, [True] * DICE_COUNT
            if rolls_left == 1 and self._rng.random() < 0.25:
                return True, [True] * DICE_COUNT
            hold_mask = [d == top_face for d in dice]
            return False, hold_mask

        # Normal & Hard: exact multinomial EV over all distinct held multisets!
        stop_val, _ = self._best_final_utility(card, dice)

        # Deduplicate 32 masks by canonical sorted held dice tuple
        seen_kept: dict[tuple[int, ...], list[bool]] = {}
        for bits in range(1 << DICE_COUNT):
            mask = [bool((bits >> i) & 1) for i in range(DICE_COUNT)]
            kept = tuple(sorted(dice[i] for i in range(DICE_COUNT) if mask[i]))
            if kept not in seen_kept:
                seen_kept[kept] = mask

        best_ev = stop_val
        best_mask: list[bool] | None = None  # None means stop immediately!

        yahtzee_valuable = (
            card.scores["yahtzee"] is None or card.scores["yahtzee"] == YAHTZEE_POINTS
        )
        large_str_open = card.scores["large_straight"] is None

        for kept, mask in seen_kept.items():
            k = DICE_COUNT - len(kept)
            if k == 0:
                continue  # stopping already evaluated as stop_val

            ev = 0.0
            for rolled, prob in _ROLL_DISTRIBUTIONS[k]:
                combined = kept + rolled
                u, _ = self._best_final_utility(card, combined)
                ev += prob * u

            # When 2 rolls remain, reward high-upside partial draws (multi-roll option value)
            if rolls_left == 2 and self.difficulty == "hard":
                ev += 0.45 * k  # flexibility bonus for having an extra roll ahead
                if len(kept) >= 3 and len(set(kept)) == 1 and yahtzee_valuable:
                    ev += 3.2 if len(kept) == 4 else 1.4
                if large_str_open and len(kept) == 4 and len(set(kept)) == 4:
                    span = kept[-1] - kept[0]
                    if span == 3:  # open-ended 4-straight (e.g. 2,3,4,5)
                        ev += 2.6
                    elif span == 4:  # gutshot 4-straight
                        ev += 1.2

            if self.difficulty == "normal":
                ev += self._rng.uniform(-1.3, 1.3)

            if ev > best_ev + 0.05:
                best_ev = ev
                best_mask = mask

        if best_mask is None:
            return True, [True] * DICE_COUNT
        return False, best_mask

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None

        # Roll 1: always roll all 5 dice
        if self.rolls_used == 0:
            return self.apply_action("bot", {"action": "roll"})

        # Rolls 1 or 2 done: decide whether to hold & reroll or score now
        if self.rolls_used < MAX_ROLLS:
            should_stop, hold_mask = self._choose_bot_hold_or_stop()
            if not should_stop:
                return self.apply_action("bot", {"action": "roll", "hold": hold_mask})

        # Must score (or chose to stop early)
        card = self.scorecards["bot"]
        preview, legal, _joker, _forced, bonus_pending = card.evaluate_dice_context(self.dice)
        if self.difficulty == "easy" and len(legal) > 1:
            scored = [
                (preview[cat] + self._rng.uniform(-5.0, 5.0), cat) for cat in legal
            ]
            scored.sort(key=lambda x: x[0], reverse=True)
            chosen_cat = scored[0][1]
        elif self.difficulty == "normal" and len(legal) > 1:
            scored = [
                (
                    self._category_utility(card, self.dice, cat, preview[cat], bonus_pending)
                    + self._rng.uniform(-1.5, 1.5),
                    cat,
                )
                for cat in legal
            ]
            scored.sort(key=lambda x: x[0], reverse=True)
            chosen_cat = scored[0][1]
        else:
            _, chosen_cat = self._best_final_utility(card, self.dice)

        return self.apply_action("bot", {"action": "score", "category": chosen_cat})

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def get_result_summary(self) -> dict[str, Any]:
        h = self.scorecards["human"]
        b = self.scorecards["bot"]
        if self.finished:
            if self.winner == "human":
                text = f"玩家赢得快艇骰子（{h.total_score} : {b.total_score}）"
            elif self.winner == "bot":
                text = f"星灵赢得快艇骰子（{b.total_score} : {h.total_score}）"
            else:
                text = f"快艇骰子平局（双方各 {h.total_score} 分）"
        else:
            text = f"第 {self.round_number}/{TOTAL_ROUNDS} 回合进行中（玩家 {h.total_score} : 星灵 {b.total_score}）"

        return {
            "game_type": self.GAME_TYPE,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "reason": self.win_reason,
            "summary_text": text,
            "rounds_played": self.round_number,
            "move_count": self.move_count,
            "scores": {"human": h.total_score, "bot": b.total_score},
            "upper_bonus": {"human": h.upper_bonus, "bot": b.upper_bonus},
            "yahtzee_bonus": {"human": h.yahtzee_bonus, "bot": b.yahtzee_bonus},
        }

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        viewer = viewer_id if viewer_id in VALID_ACTORS else "spectator"
        active_card = self.scorecards[self.turn]
        if not self.finished and self.rolls_used >= 1 and len(self.dice) == DICE_COUNT:
            preview, legal, joker_active, forced_cat, bonus_pending = (
                active_card.evaluate_dice_context(self.dice)
            )
        else:
            preview, legal, joker_active, forced_cat, bonus_pending = {}, [], False, None, 0

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "viewer_id": viewer,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "win_reason": self.win_reason,
            "turn": self.turn,
            "is_bot_turn": self.is_bot_turn(),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "round_number": self.round_number,
            "total_rounds": self.total_rounds,
            "dice": list(self.dice),
            "held": list(self.held),
            "rolls_used": self.rolls_used,
            "rolls_left": max(0, MAX_ROLLS - self.rolls_used),
            "preview_scores": preview,
            "legal_categories": legal,
            "joker_active": joker_active,
            "joker_forced_category": forced_cat,
            "yahtzee_bonus_pending": bonus_pending,
            "categories_meta": [dict(m) for m in CATEGORY_META],
            "scorecards": {
                "human": self.scorecards["human"].as_dict(),
                "bot": self.scorecards["bot"].as_dict(),
            },
            "last_scored": dict(self.last_scored) if self.last_scored else None,
            "events": list(self.events),
            "result_summary": self.get_result_summary(),
        }
