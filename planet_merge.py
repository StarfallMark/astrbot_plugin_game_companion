from __future__ import annotations

import random
import secrets
from collections.abc import Mapping
from typing import Any, Literal

PlanetMode = Literal["duel", "solo"]
PlanetDifficulty = Literal["easy", "normal", "hard"]
PlanetTurn = Literal["human", "bot"]
PlanetWinner = Literal["human", "bot", "draw"] | None

VALID_MODES: frozenset[str] = frozenset({"duel", "solo"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

COLUMNS = 7
FROST_METEOR_TIER = -1
FROST_METEOR_TTL = 3
MAX_COLUMN_HEIGHT = 8.6
METEOR_TRIGGER_TIER = 4
MAX_PENDING_METEORS = 4
SOLO_WIN_SCORE = 1500
SOLO_WIN_TIER = 6

PLANET_TIERS: tuple[dict[str, Any], ...] = (
    {
        "tier": 0,
        "name": "微陨石",
        "radius": 16,
        "color": "#94a3b8",
        "glow": "#cbd5e1",
        "score": 2,
    },
    {
        "tier": 1,
        "name": "冰慧星",
        "radius": 22,
        "color": "#38bdf8",
        "glow": "#bae6fd",
        "score": 6,
    },
    {
        "tier": 2,
        "name": "月卫",
        "radius": 28,
        "color": "#e2e8f0",
        "glow": "#f8fafc",
        "score": 14,
    },
    {
        "tier": 3,
        "name": "火星",
        "radius": 35,
        "color": "#f97316",
        "glow": "#fdba74",
        "score": 30,
    },
    {
        "tier": 4,
        "name": "蓝星",
        "radius": 43,
        "color": "#3b82f6",
        "glow": "#93c5fd",
        "score": 64,
    },
    {
        "tier": 5,
        "name": "海王星",
        "radius": 52,
        "color": "#6366f1",
        "glow": "#a5b4fc",
        "score": 128,
    },
    {
        "tier": 6,
        "name": "土星",
        "radius": 62,
        "color": "#eab308",
        "glow": "#fef08a",
        "score": 256,
    },
    {
        "tier": 7,
        "name": "红巨星",
        "radius": 73,
        "color": "#ef4444",
        "glow": "#fca5a5",
        "score": 512,
    },
    {
        "tier": 8,
        "name": "蓝超巨星",
        "radius": 86,
        "color": "#06b6d4",
        "glow": "#67e8f9",
        "score": 1024,
    },
    {
        "tier": 9,
        "name": "超新星",
        "radius": 100,
        "color": "#f59e0b",
        "glow": "#fef9c3",
        "score": 2048,
    },
)

MAX_TIER = len(PLANET_TIERS) - 1
DROP_TIER_WEIGHTS: tuple[int, ...] = (32, 28, 22, 13, 5)
DROP_TIERS: tuple[int, ...] = (0, 1, 2, 3, 4)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _clamp_float(value: object, lo: float, hi: float, default: float) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        v = float(value)
        if v != v:  # NaN check
            return default
        return max(lo, min(hi, v))
    return default


def _clamp_int(value: object, lo: int, hi: int, default: int) -> int:
    if _is_strict_int(value):
        return max(lo, min(hi, int(value)))  # type: ignore[arg-type]
    return default


def _tier_height(tier: int) -> float:
    if tier == FROST_METEOR_TIER:
        return 0.95
    return 0.92 + max(0, min(MAX_TIER, tier)) * 0.14


def _column_height(col: list[dict[str, int]]) -> float:
    return sum(_tier_height(item["tier"]) for item in col)


def _clone_columns(cols: list[list[dict[str, int]]]) -> list[list[dict[str, int]]]:
    return [[dict(item) for item in col] for col in cols]


def _columns_max_tier(cols: list[list[dict[str, int]]]) -> int:
    best = 0
    for col in cols:
        for item in col:
            if item["tier"] > best:
                best = item["tier"]
    return best


def _columns_to_planets(cols: list[list[dict[str, int]]]) -> list[dict[str, Any]]:
    planets: list[dict[str, Any]] = []
    for c_idx, col in enumerate(cols):
        x = round((c_idx + 0.5) / COLUMNS, 4)
        h_acc = 0.0
        for item in col:
            h_piece = _tier_height(item["tier"])
            center_h = h_acc + h_piece * 0.5
            h_acc += h_piece
            y = round(max(0.06, min(0.95, 0.96 - (center_h / MAX_COLUMN_HEIGHT) * 0.84)), 4)
            entry: dict[str, Any] = {
                "tier": item["tier"],
                "x": x,
                "y": y,
            }
            if item["tier"] == FROST_METEOR_TIER:
                entry["is_frost"] = True
                entry["ttl"] = item.get("ttl", 1)
            planets.append(entry)
    return planets


def _tick_column_frost(cols: list[list[dict[str, int]]]) -> int:
    melted = 0
    for col in cols:
        kept: list[dict[str, int]] = []
        for item in col:
            if item["tier"] == FROST_METEOR_TIER:
                ttl = item.get("ttl", 1) - 1
                if ttl <= 0:
                    melted += 1
                    continue
                kept.append({"tier": FROST_METEOR_TIER, "ttl": ttl})
            else:
                kept.append(item)
        col[:] = kept
    return melted


def _shatter_adjacent_frost(
    cols: list[list[dict[str, int]]], col_idx: int, row_idx: int
) -> None:
    for nc in (col_idx - 1, col_idx, col_idx + 1):
        if not (0 <= nc < COLUMNS):
            continue
        col = cols[nc]
        for nr in range(len(col) - 1, -1, -1):
            if abs(nr - row_idx) <= 1 and col[nr]["tier"] == FROST_METEOR_TIER:
                col.pop(nr)


def _inject_frost_meteors(
    cols: list[list[dict[str, int]]], count: int, rng: random.Random
) -> int:
    injected = 0
    for _ in range(max(0, count)):
        # Prefer lower-height columns to stay fair and dynamic
        ranked = sorted(range(COLUMNS), key=lambda c: (_column_height(cols[c]), rng.random()))
        target_col = ranked[0]
        cols[target_col].append({"tier": FROST_METEOR_TIER, "ttl": FROST_METEOR_TTL})
        injected += 1
    return injected


def _simulate_column_drop(
    cols: list[list[dict[str, int]]],
    col_idx: int,
    drop_tier: int,
) -> tuple[list[list[dict[str, int]]], int, int, list[int], bool]:
    """Deterministically drop ``drop_tier`` into ``col_idx`` and resolve chain merges."""
    new_cols = _clone_columns(cols)
    new_cols[col_idx].append({"tier": drop_tier})

    score_gain = PLANET_TIERS[drop_tier]["score"]
    merges = 0
    merged_tiers: list[int] = []

    changed = True
    guard = 0
    while changed and guard < 48:
        changed = False
        guard += 1

        # 1. Vertical adjacent merges inside each column
        for c in range(COLUMNS):
            col = new_cols[c]
            r = 0
            while r + 1 < len(col):
                t0 = col[r]["tier"]
                t1 = col[r + 1]["tier"]
                if t0 >= 0 and t0 == t1:
                    if t0 >= MAX_TIER:
                        # Twin supernovas implode for massive bonus and clear room
                        del col[r : r + 2]
                        score_gain += 2500
                        merges += 1
                        merged_tiers.append(MAX_TIER)
                        _shatter_adjacent_frost(new_cols, c, r)
                    else:
                        next_t = t0 + 1
                        col[r] = {"tier": next_t}
                        del col[r + 1]
                        score_gain += PLANET_TIERS[next_t]["score"]
                        merges += 1
                        merged_tiers.append(next_t)
                        _shatter_adjacent_frost(new_cols, c, r)
                    changed = True
                    break
                r += 1
            if changed:
                break
        if changed:
            continue

        # 2. Horizontal neighbor merges at equal vertical slot index
        for c in range(COLUMNS - 1):
            left_col = new_cols[c]
            right_col = new_cols[c + 1]
            shared = min(len(left_col), len(right_col))
            for r in range(shared):
                t_left = left_col[r]["tier"]
                t_right = right_col[r]["tier"]
                if t_left >= 0 and t_left == t_right:
                    if t_left >= MAX_TIER:
                        left_col.pop(r)
                        right_col.pop(r)
                        score_gain += 2500
                        merges += 1
                        merged_tiers.append(MAX_TIER)
                        _shatter_adjacent_frost(new_cols, c, r)
                    else:
                        next_t = t_left + 1
                        # Merge into the shorter column
                        if _column_height(left_col) <= _column_height(right_col):
                            left_col[r] = {"tier": next_t}
                            right_col.pop(r)
                            _shatter_adjacent_frost(new_cols, c, r)
                        else:
                            right_col[r] = {"tier": next_t}
                            left_col.pop(r)
                            _shatter_adjacent_frost(new_cols, c + 1, r)
                        score_gain += PLANET_TIERS[next_t]["score"]
                        merges += 1
                        merged_tiers.append(next_t)
                    changed = True
                    break
            if changed:
                break

    _tick_column_frost(new_cols)
    overflow = any(_column_height(col) > MAX_COLUMN_HEIGHT for col in new_cols)
    return new_cols, score_gain, merges, merged_tiers, overflow


def _evaluate_columns(
    cols: list[list[dict[str, int]]],
    score_gain: int,
    merged_tiers: list[int],
    overflow: bool,
) -> float:
    if overflow:
        return -1_000_000.0
    heights = [_column_height(col) for col in cols]
    max_h = max(heights) if heights else 0.0
    sum_h = sum(heights)
    meteor_bonus = sum(180.0 for t in merged_tiers if t >= METEOR_TRIGGER_TIER)

    # Reward keeping larger planets toward the bottom and matching tiers adjacent
    order_bonus = 0.0
    adj_bonus = 0.0
    for c, col in enumerate(cols):
        for r in range(len(col) - 1):
            t_low = col[r]["tier"]
            t_high = col[r + 1]["tier"]
            if t_low >= 0 and t_high >= 0:
                if t_low >= t_high:
                    order_bonus += 18.0
                else:
                    order_bonus -= (t_high - t_low) * 26.0
        if c + 1 < COLUMNS:
            other = cols[c + 1]
            for r in range(min(len(col), len(other))):
                if col[r]["tier"] >= 0 and abs(col[r]["tier"] - other[r]["tier"]) == 1:
                    adj_bonus += 16.0

    height_penalty = max_h * max_h * 14.0 + sum_h * 4.5
    return score_gain * 2.8 + meteor_bonus + order_bonus + adj_bonus - height_penalty


class PlanetMergeGame:
    """行星大合成 (Starlight Planet Merge / Suika) Duel & Solo Engine."""

    game_type: str = "planet_merge"

    def __init__(
        self,
        mode: str = "duel",
        max_drops: int | None = None,
        difficulty: str = "normal",
        *,
        seed: int | None = None,
    ) -> None:
        norm_mode = mode.strip().lower() if isinstance(mode, str) else "duel"
        if norm_mode not in VALID_MODES:
            raise ValueError("模式必须是 duel 或 solo")
        norm_diff = difficulty.strip().lower() if isinstance(difficulty, str) else "normal"
        if norm_diff not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        self.mode: PlanetMode = "duel" if norm_mode == "duel" else "solo"
        self.difficulty: PlanetDifficulty = norm_diff  # type: ignore[assignment]

        if max_drops is None:
            self.max_drops: int = 36 if self.mode == "duel" else 999
        else:
            if not _is_strict_int(max_drops) or max_drops < 1 or max_drops > 9999:
                raise ValueError("最大投放次数必须是 1 到 9999 的整数")
            self.max_drops = max_drops

        self.seed: int = (
            int(seed) & 0x7FFFFFFF if _is_strict_int(seed) else secrets.randbits(31)
        )
        self._human_rng = random.Random(self.seed)
        self._bot_rng = random.Random(self.seed)
        self._ai_rng = random.Random(self.seed ^ 0x4C11DB7)

        self._human_cols: list[list[dict[str, int]]] = [[] for _ in range(COLUMNS)]
        self._bot_cols: list[list[dict[str, int]]] = [[] for _ in range(COLUMNS)]

        self.human_planets: list[dict[str, Any]] = []
        self.bot_planets: list[dict[str, Any]] = []

        self.drops_used: int = 0
        self.bot_drops_used: int = 0
        self.human_score: int = 0
        self.bot_score: int = 0
        self.human_max_tier: int = 0
        self.bot_max_tier: int = 0
        self.human_merges: int = 0
        self.bot_merges: int = 0
        self.human_overflow: bool = False
        self.bot_overflow: bool = False

        self.pending_meteors_for_human: int = 0
        self.pending_meteors_for_bot: int = 0

        self.human_next_tier: int = self._roll_drop_tier(self._human_rng, 0)
        self.human_hold_tier: int = self._roll_drop_tier(self._human_rng, 0)
        self.bot_next_tier: int = self._roll_drop_tier(self._bot_rng, 0)
        self.bot_hold_tier: int = self._roll_drop_tier(self._bot_rng, 0)

        self.turn: PlanetTurn = "human"
        self.finished: bool = False
        self.winner: PlanetWinner = None
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None

        if self.mode == "duel":
            self.status_text: str = (
                f"行星大合成 1v1 干扰对决开局（限 {self.max_drops} 次投放）："
                "合成蓝星（4阶）及以上星体将向对手投掷冰霜陨石！"
            )
        else:
            self.status_text = (
                "行星大合成单人模式开局：投放星体连续碰撞进化，冲击超新星！"
            )
        self._record_event(self.status_text)

    @property
    def summary(self) -> str:
        return self.status_text

    def summary_text(self) -> str:
        return self.status_text

    def _record_event(self, text: str) -> None:
        self.seq += 1
        self.events.append({"seq": self.seq, "text": text})
        if len(self.events) > 40:
            del self.events[:-40]

    def _roll_drop_tier(self, rng: random.Random, drops: int) -> int:
        if drops < 3:
            return rng.choices((0, 1, 2), weights=(45, 35, 20), k=1)[0]
        return rng.choices(DROP_TIERS, weights=DROP_TIER_WEIGHTS, k=1)[0]

    def _advance_human_queue(self) -> int:
        current = self.human_next_tier
        self.human_next_tier = self.human_hold_tier
        self.human_hold_tier = self._roll_drop_tier(self._human_rng, self.drops_used)
        return current

    def _advance_bot_queue(self) -> int:
        current = self.bot_next_tier
        self.bot_next_tier = self.bot_hold_tier
        self.bot_hold_tier = self._roll_drop_tier(self._bot_rng, self.bot_drops_used)
        return current

    def _finalize_duel(self, reason: str, *, forced_winner: PlanetWinner = None) -> None:
        self.finished = True
        if forced_winner is not None:
            self.winner = forced_winner
        elif self.human_score > self.bot_score:
            self.winner = "human"
        elif self.bot_score > self.human_score:
            self.winner = "bot"
        elif self.human_max_tier > self.bot_max_tier:
            self.winner = "human"
        elif self.bot_max_tier > self.human_max_tier:
            self.winner = "bot"
        else:
            self.winner = "draw"

        h_name = PLANET_TIERS[self.human_max_tier]["name"]
        b_name = PLANET_TIERS[self.bot_max_tier]["name"]
        if self.winner == "human":
            verdict = "你赢得行星大合成对决！"
        elif self.winner == "bot":
            verdict = "星穹对手赢得对决！"
        else:
            verdict = "双方势均力敌，平局！"

        self.status_text = (
            f"{reason} 结算：你 {self.human_score} 分（最高{h_name}）"
            f" vs 对手 {self.bot_score} 分（最高{b_name}），{verdict}"
        )
        self.last_fx = {
            "type": "duel_finish",
            "winner": self.winner,
            "human_score": self.human_score,
            "bot_score": self.bot_score,
            "human_max_tier": self.human_max_tier,
            "bot_max_tier": self.bot_max_tier,
        }
        self._record_event(self.status_text)

    def _finalize_solo(self, reason: str) -> None:
        self.finished = True
        reached_goal = (
            self.human_score >= SOLO_WIN_SCORE or self.human_max_tier >= SOLO_WIN_TIER
        )
        self.winner = "human" if reached_goal else "bot"
        h_name = PLANET_TIERS[self.human_max_tier]["name"]
        verdict = (
            f"达成星穹进化目标（最高{h_name}），挑战成功！"
            if reached_goal
            else f"最终得分 {self.human_score}（最高{h_name}），继续冲击土星或 1500 分吧！"
        )
        self.status_text = f"{reason} 共投放 {self.drops_used} 次，{verdict}"
        self.last_fx = {
            "type": "solo_finish",
            "winner": self.winner,
            "human_score": self.human_score,
            "human_max_tier": self.human_max_tier,
        }
        self._record_event(self.status_text)

    def _sanitize_planets(self, raw_planets: Any) -> list[dict[str, Any]]:
        if not isinstance(raw_planets, list):
            return list(self.human_planets)
        cleaned: list[dict[str, Any]] = []
        for item in raw_planets[:48]:
            if not isinstance(item, Mapping):
                continue
            tier = _clamp_int(item.get("tier"), FROST_METEOR_TIER, MAX_TIER, 0)
            x = round(_clamp_float(item.get("x"), 0.0, 1.0, 0.5), 4)
            y = round(_clamp_float(item.get("y"), 0.0, 1.0, 0.5), 4)
            entry: dict[str, Any] = {"tier": tier, "x": x, "y": y}
            if tier == FROST_METEOR_TIER or bool(item.get("is_frost")):
                entry["is_frost"] = True
            cleaned.append(entry)
        return cleaned

    def _apply_sync_drop(self, data: Mapping[str, Any]) -> dict[str, Any]:
        drop_x = _clamp_float(data.get("x", data.get("drop_x")), 0.0, 1.0, 0.5)
        dropped_tier = self._advance_human_queue()
        self.drops_used += 1
        self.move_count += 1

        # Consume any incoming frost meteors delivered to client on this drop
        consumed_meteors = self.pending_meteors_for_human
        self.pending_meteors_for_human = 0

        merges = _clamp_int(data.get("merges"), 0, 12, 0)
        prev_best = max(self.human_max_tier, dropped_tier)
        max_allowed_tier = min(MAX_TIER, prev_best + max(1, merges))
        raw_max_tier = _clamp_int(data.get("max_tier"), dropped_tier, MAX_TIER, prev_best)
        new_max_tier = max(prev_best, min(raw_max_tier, max_allowed_tier))

        # Bounded anti-tamper score gain validation
        if "score_gain" in data:
            raw_gain = _clamp_int(data.get("score_gain"), 0, 3500, 0)
        elif "score" in data and _is_strict_int(data.get("score")):
            raw_gain = max(0, int(data["score"]) - self.human_score)
        else:
            raw_gain = PLANET_TIERS[dropped_tier]["score"]

        max_reasonable_gain = (
            PLANET_TIERS[dropped_tier]["score"]
            + merges * 680
            + (2048 if new_max_tier == MAX_TIER and merges > 0 else 0)
        )
        score_gain = min(raw_gain, max(80, min(3500, max_reasonable_gain)))

        self.human_score += score_gain
        self.human_max_tier = new_max_tier
        self.human_merges += merges

        if "planets" in data:
            self.human_planets = self._sanitize_planets(data.get("planets"))
        elif "board_summary" in data:
            self.human_planets = self._sanitize_planets(data.get("board_summary"))

        overflow = bool(data.get("overflow", False))
        self.human_overflow = overflow

        sent_meteors = 0
        if self.mode == "duel" and not overflow:
            if "sent_meteors" in data:
                req_meteors = _clamp_int(data.get("sent_meteors"), 0, 3, 0)
                sent_meteors = min(req_meteors, merges) if merges > 0 else 0
            elif merges > 0 and (new_max_tier >= METEOR_TRIGGER_TIER and merges >= 2):
                sent_meteors = 1
            if sent_meteors > 0:
                self.pending_meteors_for_bot = min(
                    MAX_PENDING_METEORS, self.pending_meteors_for_bot + sent_meteors
                )

        return self._post_human_drop(
            action_name="sync_drop",
            drop_x=drop_x,
            dropped_tier=dropped_tier,
            score_gain=score_gain,
            merges=merges,
            sent_meteors=sent_meteors,
            consumed_meteors=consumed_meteors,
            overflow=overflow,
        )

    def _apply_server_drop(self, data: Mapping[str, Any]) -> dict[str, Any]:
        if "column" in data:
            col_val = data.get("column")
            if not _is_strict_int(col_val) or not (0 <= int(col_val) < COLUMNS):
                raise ValueError(f"投放列号必须是 0 到 {COLUMNS - 1} 的整数")
            col_idx = int(col_val)
            drop_x = round((col_idx + 0.5) / COLUMNS, 4)
        else:
            raw_x = data.get("x", data.get("drop_x", 0.5))
            if isinstance(raw_x, bool) or not isinstance(raw_x, (int, float)):
                raise ValueError("投放横向坐标 x 必须是 0.0 到 1.0 的数字")
            drop_x = _clamp_float(raw_x, 0.0, 1.0, 0.5)
            col_idx = min(COLUMNS - 1, max(0, int(drop_x * COLUMNS)))

        dropped_tier = self._advance_human_queue()
        self.drops_used += 1
        self.move_count += 1

        consumed_meteors = self.pending_meteors_for_human
        if consumed_meteors > 0:
            _inject_frost_meteors(self._human_cols, consumed_meteors, self._human_rng)
            self.pending_meteors_for_human = 0

        new_cols, score_gain, merges, merged_tiers, overflow = _simulate_column_drop(
            self._human_cols, col_idx, dropped_tier
        )
        self._human_cols = new_cols
        self.human_planets = _columns_to_planets(self._human_cols)
        self.human_score += score_gain
        self.human_merges += merges
        self.human_max_tier = max(
            self.human_max_tier, dropped_tier, _columns_max_tier(self._human_cols)
        )
        self.human_overflow = overflow

        sent_meteors = 0
        if self.mode == "duel" and not overflow:
            high_merges = sum(1 for t in merged_tiers if t >= METEOR_TRIGGER_TIER)
            sent_meteors = min(3, high_merges)
            if sent_meteors > 0:
                self.pending_meteors_for_bot = min(
                    MAX_PENDING_METEORS, self.pending_meteors_for_bot + sent_meteors
                )

        return self._post_human_drop(
            action_name="drop",
            drop_x=drop_x,
            dropped_tier=dropped_tier,
            score_gain=score_gain,
            merges=merges,
            sent_meteors=sent_meteors,
            consumed_meteors=consumed_meteors,
            overflow=overflow,
            column=col_idx,
        )

    def _post_human_drop(
        self,
        *,
        action_name: str,
        drop_x: float,
        dropped_tier: int,
        score_gain: int,
        merges: int,
        sent_meteors: int,
        consumed_meteors: int,
        overflow: bool,
        column: int | None = None,
    ) -> dict[str, Any]:
        tier_name = PLANET_TIERS[dropped_tier]["name"]
        if overflow:
            if self.mode == "solo":
                self._finalize_solo("星穹容器溢出！")
            else:
                self._finalize_duel("你的星穹容器溢出！", forced_winner="bot")
        elif self.mode == "solo":
            if self.drops_used >= self.max_drops:
                self._finalize_solo("已达到最大投放次数。")
            else:
                if merges > 0:
                    self.status_text = (
                        f"投放{tier_name}触发 {merges} 次星体合成（+{score_gain} 分，"
                        f"总计 {self.human_score} 分）。"
                    )
                else:
                    self.status_text = (
                        f"投放{tier_name}（+{score_gain} 分，当前 {self.human_score} 分）。"
                    )
                self.last_fx = {
                    "type": "merge" if merges > 0 else "drop",
                    "actor": "human",
                    "tier": dropped_tier,
                    "x": drop_x,
                    "score_gain": score_gain,
                    "merges": merges,
                }
                self._record_event(self.status_text)
        else:
            # Duel mode: pass turn to Bot for matching drop
            self.turn = "bot"
            if sent_meteors > 0:
                self.status_text = (
                    f"投放{tier_name}引发 {merges} 次合成（+{score_gain} 分），"
                    f"并向对手投掷 {sent_meteors} 颗冰霜陨石！"
                )
                fx_type = "meteor_attack"
            elif merges > 0:
                self.status_text = (
                    f"投放{tier_name}触发 {merges} 次合成（+{score_gain} 分，"
                    f"总计 {self.human_score} 分）。"
                )
                fx_type = "merge"
            else:
                self.status_text = (
                    f"投放{tier_name}（+{score_gain} 分，总计 {self.human_score} 分）。"
                )
                fx_type = "drop"
            self.last_fx = {
                "type": fx_type,
                "actor": "human",
                "tier": dropped_tier,
                "x": drop_x,
                "score_gain": score_gain,
                "merges": merges,
                "sent_meteors": sent_meteors,
                "consumed_meteors": consumed_meteors,
            }
            self._record_event(self.status_text)

        res: dict[str, Any] = {
            "ok": True,
            "action": action_name,
            "actor": "human",
            "dropped_tier": dropped_tier,
            "score_gain": score_gain,
            "merges": merges,
            "sent_meteors": sent_meteors,
            "overflow": overflow,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }
        if column is not None:
            res["column"] = column
        return res

    def apply_action(
        self, action: str, payload: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已经结束")
        data: Mapping[str, Any] = payload if isinstance(payload, Mapping) else {}
        act = str(action or "").strip().lower()

        if act == "resign":
            return self.resign("human")

        if act == "finish":
            if self.mode == "solo":
                if "score" in data and _is_strict_int(data.get("score")):
                    delta = max(0, min(500, int(data["score"]) - self.human_score))
                    self.human_score += delta
                if "max_tier" in data and _is_strict_int(data.get("max_tier")):
                    clamped_t = _clamp_int(data.get("max_tier"), 0, MAX_TIER, self.human_max_tier)
                    self.human_max_tier = max(
                        self.human_max_tier, min(clamped_t, self.human_max_tier + 1)
                    )
                reason = str(data.get("reason") or "主动结束单人挑战。").strip()
                self._finalize_solo(reason)
            else:
                reason = str(data.get("reason") or "").strip().lower()
                if reason == "overflow":
                    self.human_overflow = True
                    self._finalize_duel("你的星穹容器溢出！", forced_winner="bot")
                else:
                    self._finalize_duel("你提前结束对决。", forced_winner="bot")
            return {
                "ok": True,
                "action": "finish",
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        if self.turn != "human":
            raise ValueError("现在还没有轮到你投放星体")

        if act == "swap_hold":
            self.human_next_tier, self.human_hold_tier = (
                self.human_hold_tier,
                self.human_next_tier,
            )
            self.status_text = (
                f"切换星体队列：当前将投放{PLANET_TIERS[self.human_next_tier]['name']}。"
            )
            self._record_event(self.status_text)
            return {
                "ok": True,
                "action": "swap_hold",
                "human_next_tier": self.human_next_tier,
                "human_hold_tier": self.human_hold_tier,
                "seq": self.seq,
            }

        if act == "sync_drop":
            return self._apply_sync_drop(data)

        if act == "drop":
            has_physics_sync = any(
                k in data for k in ("score_gain", "score", "merges", "planets", "board_summary")
            )
            if has_physics_sync:
                return self._apply_sync_drop(data)
            return self._apply_server_drop(data)

        raise ValueError(f"不支持的行星大合成操作：{act}")

    def apply_human_action(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("无效的操作请求")
        return self.apply_action(str(payload.get("action", "")), payload)

    def _choose_bot_column(self, drop_tier: int, level: str) -> int:
        candidates: list[tuple[float, int]] = []
        for c in range(COLUMNS):
            nc, gain, _m, m_tiers, ov = _simulate_column_drop(self._bot_cols, c, drop_tier)
            score = _evaluate_columns(nc, gain, m_tiers, ov)
            # Slight jitter to keep Bot natural
            jitter = self._ai_rng.uniform(-12.0, 12.0) if level != "hard" else 0.0
            candidates.append((score + jitter, c))
        candidates.sort(key=lambda pair: pair[0], reverse=True)

        if level == "hard":
            return candidates[0][1]
        if level == "normal":
            top = candidates[: min(2, len(candidates))]
            return self._ai_rng.choices([c for _, c in top], weights=[72, 28][: len(top)], k=1)[0]
        # easy
        safe = [c for s, c in candidates if s > -500_000.0]
        if not safe:
            return candidates[0][1]
        pool = safe[: min(4, len(safe))]
        weights = [len(pool) - i for i in range(len(pool))]
        return self._ai_rng.choices(pool, weights=weights, k=1)[0]

    def step_bot(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if self.finished or self.mode != "duel" or self.turn != "bot":
            return None
        level = self.difficulty if difficulty is None else str(difficulty).strip().lower()
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        received_meteors = self.pending_meteors_for_bot
        if received_meteors > 0:
            _inject_frost_meteors(self._bot_cols, received_meteors, self._bot_rng)
            self.pending_meteors_for_bot = 0

        dropped_tier = self._advance_bot_queue()
        col_idx = self._choose_bot_column(dropped_tier, level)
        new_cols, score_gain, merges, merged_tiers, overflow = _simulate_column_drop(
            self._bot_cols, col_idx, dropped_tier
        )
        self._bot_cols = new_cols
        self.bot_planets = _columns_to_planets(self._bot_cols)
        self.bot_drops_used += 1
        self.move_count += 1
        self.bot_score += score_gain
        self.bot_merges += merges
        self.bot_max_tier = max(
            self.bot_max_tier, dropped_tier, _columns_max_tier(self._bot_cols)
        )
        self.bot_overflow = overflow

        sent_to_human = 0
        if not overflow:
            high_merges = sum(1 for t in merged_tiers if t >= METEOR_TRIGGER_TIER)
            sent_to_human = min(2, high_merges)
            if sent_to_human > 0:
                self.pending_meteors_for_human = min(
                    MAX_PENDING_METEORS, self.pending_meteors_for_human + sent_to_human
                )

        if overflow:
            self._finalize_duel("星穹对手的容器溢出！", forced_winner="human")
        elif self.drops_used >= self.max_drops and self.bot_drops_used >= self.max_drops:
            self._finalize_duel(f"双方已完成 {self.max_drops} 次投放对决。")
        else:
            self.turn = "human"
            tier_name = PLANET_TIERS[dropped_tier]["name"]
            if sent_to_human > 0:
                self.status_text = (
                    f"星穹对手投放{tier_name}触发 {merges} 次合成（+{score_gain} 分），"
                    f"向你投掷 {sent_to_human} 颗冰霜陨石！轮到你投放。"
                )
                fx_type = "bot_meteor_attack"
            elif merges > 0:
                self.status_text = (
                    f"星穹对手投放{tier_name}合成 {merges} 次（+{score_gain} 分，"
                    f"当前 {self.bot_score} 分），轮到你投放。"
                )
                fx_type = "bot_merge"
            else:
                self.status_text = (
                    f"星穹对手投放{tier_name}（+{score_gain} 分，当前 {self.bot_score} 分），"
                    "轮到你投放。"
                )
                fx_type = "bot_drop"
            self.last_fx = {
                "type": fx_type,
                "actor": "bot",
                "tier": dropped_tier,
                "column": col_idx,
                "score_gain": score_gain,
                "merges": merges,
                "sent_meteors": sent_to_human,
                "received_meteors": received_meteors,
            }
            self._record_event(self.status_text)

        return {
            "ok": True,
            "action": "drop",
            "actor": "bot",
            "column": col_idx,
            "dropped_tier": dropped_tier,
            "score_gain": score_gain,
            "merges": merges,
            "sent_meteors": sent_to_human,
            "overflow": overflow,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def resign(self, side: str = "human") -> dict[str, Any]:
        if self.finished:
            return {
                "ok": True,
                "action": "resign",
                "finished": True,
                "winner": self.winner,
                "seq": self.seq,
            }
        norm_side = str(side or "human").strip().lower()
        if norm_side not in ("human", "bot"):
            raise ValueError("认输方必须是 human 或 bot")
        if self.mode == "solo":
            self._finalize_solo("你选择提前结束单人挑战。")
        elif norm_side == "human":
            self.finished = True
            self.winner = "bot"
            self.status_text = "你选择认输，星穹对手赢得行星大合成对决。"
            self.last_fx = {"type": "resign", "actor": "human"}
            self._record_event(self.status_text)
        else:
            self.finished = True
            self.winner = "human"
            self.status_text = "星穹对手认输，你赢得行星大合成对决！"
            self.last_fx = {"type": "resign", "actor": "bot"}
            self._record_event(self.status_text)
        return {
            "ok": True,
            "action": "resign",
            "actor": norm_side,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def public_snapshot(
        self,
        viewer_role: str = "human",
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool | None = None,
    ) -> dict[str, Any]:
        del viewer_role, viewer_number, viewer_is_player
        return {
            "game_type": self.game_type,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "turn": self.turn,
            "finished": self.finished,
            "winner": self.winner,
            "move_count": self.move_count,
            "seq": self.seq,
            "status_text": self.status_text,
            "summary": self.status_text,
            "events": [dict(ev) for ev in self.events[-16:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "max_drops": self.max_drops,
            "drops_used": self.drops_used,
            "bot_drops_used": self.bot_drops_used,
            "human_score": self.human_score,
            "bot_score": self.bot_score,
            "human_max_tier": self.human_max_tier,
            "bot_max_tier": self.bot_max_tier,
            "human_merges": self.human_merges,
            "bot_merges": self.bot_merges,
            "human_overflow": self.human_overflow,
            "bot_overflow": self.bot_overflow,
            "pending_meteors_for_human": self.pending_meteors_for_human,
            "pending_meteors_for_bot": self.pending_meteors_for_bot,
            "human_next_tier": self.human_next_tier,
            "human_hold_tier": self.human_hold_tier,
            "human_planets": [dict(p) for p in self.human_planets],
            "bot_planets": [dict(p) for p in self.bot_planets],
            "tiers_meta": [dict(t) for t in PLANET_TIERS],
            "seed": self.seed,
        }
