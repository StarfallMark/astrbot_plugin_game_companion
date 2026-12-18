"""霓虹空气曲棍球 (Neon Air Hockey) — v0.20.0 60fps Physics & Verified Goal Engine.

Supports:
- Standard normalized 600×900 neon ice-rink geometry (goal width 200, puck radius 22,
  mallet radius 36) exported directly to the 60fps HTML5 canvas frontend.
- Calibrated Bot AI profiles for ``easy``, ``normal``, and ``hard`` difficulties.
- Three Starlight power-up modifiers: 霓虹加速 (``neon_boost``), 冰冻门框
  (``frost_goal``), and 双倍球速 (``hyper_puck``).
- Strictly bounds-checked & rate-validated ``score_goal`` API for zero-latency 60fps
  client play without HTTP spam.
- Authentic deterministic 60Hz 2D rigid-body physics simulator (``simulate_rally``)
  with elastic puck-mallet collisions, wall & goal-post bounces, midfield power-up
  pickups, and difficulty-driven AI controllers for headless/accessible/test play.
"""

from __future__ import annotations

import math
import random
import secrets
from collections.abc import Mapping
from typing import Any, ClassVar, Literal

from .base import (
    Difficulty,
    is_strict_int,
    normalize_difficulty,
    push_event,
)

AirHockeyWinner = Literal["human", "bot", "draw"] | None
VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})

# Normalized rink geometry constants (origin top-left; bot defends y=0, human defends y=900)
RINK_WIDTH = 600.0
RINK_HEIGHT = 900.0
GOAL_WIDTH = 200.0
PUCK_RADIUS = 22.0
MALLET_RADIUS = 36.0
POWERUP_RADIUS = 24.0

DEFAULT_TARGET_GOALS = 7
MIN_TARGET_GOALS = 1
MAX_TARGET_GOALS = 15

# Physics & anti-cheat bounds
PHYSICS_DT = 1.0 / 60.0
BASE_MAX_PUCK_SPEED = 1650.0
HYPER_MAX_PUCK_SPEED = 2250.0
MAX_REPORTED_SPEED = 3200.0
MIN_GOAL_ELAPSED_MS = 200
MAX_GOAL_ELAPSED_MS = 300_000
MAX_RALLY_HITS = 500
PUCK_FRICTION_PER_FRAME = 0.9985
WALL_RESTITUTION = 0.94
MALLET_RESTITUTION = 1.04
FROST_GOAL_SCALE = 0.75  # 200px -> 150px narrowed goal

BOT_PROFILES: dict[Difficulty, dict[str, float]] = {
    "easy": {
        "reaction_ms": 170.0,
        "max_speed": 420.0,
        "prediction_accuracy": 0.52,
        "aggression": 0.45,
        "error_px": 36.0,
        "strike_boost": 0.92,
    },
    "normal": {
        "reaction_ms": 95.0,
        "max_speed": 650.0,
        "prediction_accuracy": 0.78,
        "aggression": 0.68,
        "error_px": 16.0,
        "strike_boost": 1.05,
    },
    "hard": {
        "reaction_ms": 35.0,
        "max_speed": 900.0,
        "prediction_accuracy": 0.95,
        "aggression": 0.88,
        "error_px": 5.0,
        "strike_boost": 1.18,
    },
}

POWERUP_SPECS: dict[str, dict[str, Any]] = {
    "neon_boost": {
        "id": "neon_boost",
        "name": "霓虹加速",
        "color": "#38bdf8",
        "desc": "击球瞬间爆发 +30% 霓虹脉冲推力",
        "strike_multiplier": 1.30,
    },
    "frost_goal": {
        "id": "frost_goal",
        "name": "冰冻门框",
        "color": "#a5f3fc",
        "desc": "冰封己方球门两侧，门框宽度临时缩窄 25%",
        "goal_width_scale": FROST_GOAL_SCALE,
    },
    "hyper_puck": {
        "id": "hyper_puck",
        "name": "双倍球速",
        "color": "#f43f5e",
        "desc": "星能冰球超频加速，碰撞反弹能量飙升",
        "speed_multiplier": 1.35,
        "wall_restitution": 1.03,
    },
}

POWERUP_IDS: tuple[str, ...] = tuple(POWERUP_SPECS.keys())


def _is_finite_number(value: object) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return math.isfinite(float(value))
    return False


def _clamp_float(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _goal_bounds(narrowed: bool = False) -> tuple[float, float]:
    width = GOAL_WIDTH * (FROST_GOAL_SCALE if narrowed else 1.0)
    left = (RINK_WIDTH - width) * 0.5
    return left, left + width


def _resolve_circle_collision(
    px: float,
    py: float,
    pvx: float,
    pvy: float,
    mx: float,
    my: float,
    mvx: float,
    mvy: float,
    *,
    strike_scale: float,
    max_speed: float,
) -> tuple[bool, float, float, float, float]:
    """Resolve elastic collision between puck and mallet; return ``(hit, px, py, pvx, pvy)``."""
    dx = px - mx
    dy = py - my
    dist_sq = dx * dx + dy * dy
    min_dist = PUCK_RADIUS + MALLET_RADIUS
    if dist_sq >= min_dist * min_dist:
        return False, px, py, pvx, pvy

    dist = math.sqrt(dist_sq)
    if dist < 1e-6:
        nx, ny = 0.0, 1.0 if py >= my else -1.0
    else:
        nx, ny = dx / dist, dy / dist

    # Separate overlapping circles cleanly
    overlap = min_dist - dist + 0.5
    px += nx * overlap
    py += ny * overlap

    # Relative velocity along collision normal
    rvx = pvx - mvx
    rvy = pvy - mvy
    vel_along_normal = rvx * nx + rvy * ny

    if vel_along_normal < 0.0:
        impulse = -(1.0 + MALLET_RESTITUTION) * vel_along_normal
        pvx += impulse * nx
        pvy += impulse * ny

    # Impart mallet strike momentum
    pvx += mvx * 0.55 * strike_scale
    pvy += mvy * 0.55 * strike_scale

    # Ensure crisp separation speed after mallet hit
    speed = math.hypot(pvx, pvy)
    min_post_hit = 360.0 * strike_scale
    if speed < min_post_hit:
        if speed < 1e-3:
            pvx, pvy = nx * min_post_hit, ny * min_post_hit
        else:
            scale = min_post_hit / speed
            pvx *= scale
            pvy *= scale
    elif speed > max_speed:
        scale = max_speed / speed
        pvx *= scale
        pvy *= scale

    return True, px, py, pvx, pvy


def _move_mallet_toward(
    x: float,
    y: float,
    target_x: float,
    target_y: float,
    max_speed: float,
    dt: float,
    *,
    y_min: float,
    y_max: float,
) -> tuple[float, float, float, float]:
    """Move a mallet smoothly toward ``(target_x, target_y)`` within its rink half."""
    tx = _clamp_float(target_x, MALLET_RADIUS, RINK_WIDTH - MALLET_RADIUS)
    ty = _clamp_float(target_y, y_min, y_max)
    dx = tx - x
    dy = ty - y
    dist = math.hypot(dx, dy)
    max_step = max_speed * dt
    if dist <= 1e-6:
        return x, y, 0.0, 0.0
    if dist <= max_step:
        nx, ny = tx, ty
    else:
        ratio = max_step / dist
        nx = x + dx * ratio
        ny = y + dy * ratio
    vx = (nx - x) / dt
    vy = (ny - y) / dt
    return nx, ny, vx, vy


class AirHockeyGame:
    """霓虹空气曲棍球 — 60fps Real-Time Physics Duel (First to 7 Goals)."""

    GAME_TYPE: ClassVar[str] = "air_hockey"
    GAME_KIND: ClassVar[str] = "duel"
    TITLE_ZH: ClassVar[str] = "霓虹空气曲棍球"
    MIN_PLAYERS: ClassVar[int] = 1
    MAX_PLAYERS: ClassVar[int] = 2
    DEFAULT_PLAYERS: ClassVar[int] = 2
    SUPPORTS_SOLO: ClassVar[bool] = False
    SUPPORTS_COOP: ClassVar[bool] = False
    game_type: str = "air_hockey"

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.difficulty: Difficulty = normalize_difficulty(difficulty)
        norm_mode = str(mode or "duel").strip().lower()
        if norm_mode != "duel":
            raise ValueError("霓虹空气曲棍球仅支持 duel 对战模式")
        self.mode: str = "duel"

        self.seed: int = (
            int(seed) & 0x7FFFFFFF if is_strict_int(seed) else secrets.randbits(31)
        )
        self._rng = random.Random(self.seed)

        raw_target = kwargs.get("target_goals", DEFAULT_TARGET_GOALS)
        if not is_strict_int(raw_target) or not (
            MIN_TARGET_GOALS <= int(raw_target) <= MAX_TARGET_GOALS
        ):
            raise ValueError(
                f"target_goals 必须是 {MIN_TARGET_GOALS} 到 {MAX_TARGET_GOALS} 的整数"
            )
        self.target_goals: int = int(raw_target)

        self.human_goals: int = 0
        self.bot_goals: int = 0
        self.rally_count: int = 0
        self.rally_record: int = 0
        self.total_rally_hits: int = 0
        self.max_shot_speed: float = 0.0
        self.total_elapsed_ms: int = 0
        self._last_client_ts_ms: int | None = None

        self.goal_timeline: list[dict[str, Any]] = []
        self.last_scorer: str | None = None
        self.serve_to: Literal["human", "bot"] = "human"

        # Active rink entities & power-up state
        self.puck: dict[str, float] = {}
        self.human_mallet: dict[str, float] = {}
        self.bot_mallet: dict[str, float] = {}
        self.active_powerup: dict[str, Any] | None = None
        self.field_powerup: dict[str, Any] | None = None
        self.powerups_triggered: int = 0
        self._reset_faceoff(serve_to="human")

        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: AirHockeyWinner = None
        self.winner_ids: list[str] = []
        self.turn: str = "human"
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None

        self.status_text: str = (
            f"霓虹空气曲棍球开赛（{self.target_goals} 球决胜 · 难度：{self.difficulty}）："
            "滑行击球争夺中场星能道具，率先攻入目标球数获胜！"
        )
        self._emit("start", self.status_text)

    @property
    def summary(self) -> str:
        return self.status_text

    def _emit(
        self,
        kind: str,
        text: str,
        *,
        actor: str = "",
        **fields: Any,
    ) -> None:
        self.seq += 1
        push_event(
            self.events,
            kind,
            text,
            actor=actor,
            seq=self.seq,
            **fields,
        )

    def _set_winner(self, winner: AirHockeyWinner) -> None:
        self.winner = winner
        self.winner_ids = [winner] if winner in ("human", "bot") else []

    def _spawn_field_powerup(self) -> dict[str, Any]:
        pid = self._rng.choice(POWERUP_IDS)
        spec = POWERUP_SPECS[pid]
        px = round(self._rng.uniform(140.0, RINK_WIDTH - 140.0), 1)
        py = round(self._rng.uniform(370.0, 530.0), 1)
        return {
            "id": pid,
            "name": spec["name"],
            "color": spec["color"],
            "x": px,
            "y": py,
            "radius": POWERUP_RADIUS,
        }

    def _reset_faceoff(self, *, serve_to: Literal["human", "bot"]) -> None:
        self.serve_to = serve_to
        puck_y = 540.0 if serve_to == "human" else 360.0
        self.puck = {"x": RINK_WIDTH * 0.5, "y": puck_y, "vx": 0.0, "vy": 0.0}
        self.human_mallet = {
            "x": RINK_WIDTH * 0.5,
            "y": RINK_HEIGHT - 120.0,
            "vx": 0.0,
            "vy": 0.0,
        }
        self.bot_mallet = {
            "x": RINK_WIDTH * 0.5,
            "y": 120.0,
            "vx": 0.0,
            "vy": 0.0,
        }
        self.active_powerup = None
        self.field_powerup = self._spawn_field_powerup()

    def _record_goal(
        self,
        *,
        scorer: Literal["human", "bot"],
        rally_hits: int,
        max_speed: float,
        elapsed_ms: int,
        powerup: str | None,
        source: Literal["realtime", "simulated"],
        keyframes: list[dict[str, float]] | None = None,
    ) -> dict[str, Any]:
        if scorer == "human":
            self.human_goals += 1
        else:
            self.bot_goals += 1

        self.rally_count += 1
        self.move_count += 1
        self.last_scorer = scorer
        self.total_rally_hits += rally_hits
        self.total_elapsed_ms += elapsed_ms
        self.rally_record = max(self.rally_record, rally_hits)
        rounded_speed = round(max_speed, 1)
        self.max_shot_speed = max(self.max_shot_speed, rounded_speed)

        entry: dict[str, Any] = {
            "goal_no": len(self.goal_timeline) + 1,
            "scorer": scorer,
            "human_goals": self.human_goals,
            "bot_goals": self.bot_goals,
            "rally_hits": rally_hits,
            "max_speed": rounded_speed,
            "elapsed_ms": elapsed_ms,
            "powerup": powerup,
            "source": source,
        }
        self.goal_timeline.append(entry)

        scorer_cn = "你" if scorer == "human" else "星穹对手"
        pw_note = ""
        if powerup and powerup in POWERUP_SPECS:
            pw_note = f"（触发【{POWERUP_SPECS[powerup]['name']}】）"

        if self.human_goals >= self.target_goals:
            self.finished = True
            self.phase = "finished"
            self._set_winner("human")
            self.status_text = (
                f"绝杀进球！你以 {self.human_goals}:{self.bot_goals} 赢得霓虹空气曲棍球"
                f"（最高球速 {self.max_shot_speed:.0f} px/s · 最长回合 {self.rally_record} 拍）！"
            )
            self.last_fx = {
                "type": "match_finish",
                "winner": "human",
                "goal": entry,
            }
            if keyframes is not None:
                self.last_fx["keyframes"] = keyframes
            self._emit("finish", self.status_text, actor="human", **entry)
        elif self.bot_goals >= self.target_goals:
            self.finished = True
            self.phase = "finished"
            self._set_winner("bot")
            self.status_text = (
                f"星穹对手攻入制胜球，以 {self.bot_goals}:{self.human_goals} 赢得霓虹空气曲棍球"
                f"（最高球速 {self.max_shot_speed:.0f} px/s）。"
            )
            self.last_fx = {
                "type": "match_finish",
                "winner": "bot",
                "goal": entry,
            }
            if keyframes is not None:
                self.last_fx["keyframes"] = keyframes
            self._emit("finish", self.status_text, actor="bot", **entry)
        else:
            conceded: Literal["human", "bot"] = "bot" if scorer == "human" else "human"
            self._reset_faceoff(serve_to=conceded)
            self.status_text = (
                f"{scorer_cn}破门得分{pw_note}！比分 {self.human_goals}:{self.bot_goals}"
                f"（本回合 {rally_hits} 拍 · 极速 {rounded_speed:.0f} px/s）。"
            )
            self.last_fx = {
                "type": "goal",
                "actor": scorer,
                "goal": entry,
            }
            if keyframes is not None:
                self.last_fx["keyframes"] = keyframes
            self._emit("goal", self.status_text, actor=scorer, **entry)

        res: dict[str, Any] = {
            "ok": True,
            "action": "score_goal" if source == "realtime" else "simulate_rally",
            "goal": entry,
            "human_goals": self.human_goals,
            "bot_goals": self.bot_goals,
            "rally_record": self.rally_record,
            "max_shot_speed": self.max_shot_speed,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }
        if keyframes is not None:
            res["keyframes"] = keyframes
        return res

    def _apply_score_goal(self, data: Mapping[str, Any]) -> dict[str, Any]:
        scorer_raw = str(data.get("scorer") or "").strip().lower()
        if scorer_raw not in ("human", "bot"):
            raise ValueError("scorer 必须是 human 或 bot")
        scorer: Literal["human", "bot"] = "human" if scorer_raw == "human" else "bot"

        rally_hits = data.get("rally_hits")
        if not is_strict_int(rally_hits) or not (0 <= int(rally_hits) <= MAX_RALLY_HITS):
            raise ValueError(f"rally_hits 必须是 0 到 {MAX_RALLY_HITS} 的整数")

        max_speed_raw = data.get("max_speed")
        if not _is_finite_number(max_speed_raw):
            raise ValueError("max_speed 必须是有限数值")
        max_speed = float(max_speed_raw)  # type: ignore[arg-type]
        if not (0.0 <= max_speed <= MAX_REPORTED_SPEED):
            raise ValueError(f"max_speed 必须在 0 到 {MAX_REPORTED_SPEED} 之间")

        elapsed_ms = data.get("elapsed_ms")
        if not is_strict_int(elapsed_ms) or not (
            MIN_GOAL_ELAPSED_MS <= int(elapsed_ms) <= MAX_GOAL_ELAPSED_MS
        ):
            raise ValueError(
                f"elapsed_ms 必须是 {MIN_GOAL_ELAPSED_MS} 到 {MAX_GOAL_ELAPSED_MS} 的整数"
            )

        # Optional monotonic client timestamp rate-check (validated before any state mutation)
        new_client_ts_ms: int | None = None
        if "client_ts_ms" in data and data["client_ts_ms"] is not None:
            ts = data["client_ts_ms"]
            if not is_strict_int(ts) or int(ts) < 0:
                raise ValueError("client_ts_ms 必须是非负整数")
            if (
                self._last_client_ts_ms is not None
                and int(ts) - self._last_client_ts_ms < MIN_GOAL_ELAPSED_MS
            ):
                raise ValueError("进球上报频率过快（低于最小物理间隔 200ms）")
            new_client_ts_ms = int(ts)

        raw_pw = data.get("powerup")
        powerup: str | None = None
        triggered_new_powerup = False
        if raw_pw is not None and str(raw_pw).strip() != "":
            pw_key = str(raw_pw).strip().lower()
            if pw_key not in POWERUP_SPECS:
                raise ValueError(f"不支持的道具类型：{pw_key}")
            powerup = pw_key
            triggered_new_powerup = True
        elif self.active_powerup is not None:
            powerup = str(self.active_powerup["id"])

        # All validations passed — commit timestamp & powerup stats atomically
        if new_client_ts_ms is not None:
            self._last_client_ts_ms = new_client_ts_ms
        if triggered_new_powerup:
            self.powerups_triggered += 1

        return self._record_goal(
            scorer=scorer,
            rally_hits=int(rally_hits),
            max_speed=max_speed,
            elapsed_ms=int(elapsed_ms),
            powerup=powerup,
            source="realtime",
        )

    def _simulate_physics_rally(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Run a deterministic 60Hz 2D rigid-body rally until a physical goal is scored."""
        bot_prof = BOT_PROFILES[self.difficulty]
        bot_max_speed = bot_prof["max_speed"]
        bot_error_px = bot_prof["error_px"]
        bot_aggression = bot_prof["aggression"]
        bot_pred = bot_prof["prediction_accuracy"]
        bot_strike = bot_prof["strike_boost"]
        bot_react_frames = max(1, round(bot_prof["reaction_ms"] / (PHYSICS_DT * 1000.0)))

        # Optional human simulation parameters (for accessible/keyboard/headless play)
        human_power = 1.0
        if "power" in data and _is_finite_number(data["power"]):
            human_power = _clamp_float(float(data["power"]), 0.6, 1.4)
        human_aim_bias = 0.0
        if "aim_x" in data and _is_finite_number(data["aim_x"]):
            raw_ax = float(data["aim_x"])
            if 0.0 <= raw_ax <= 1.0:
                raw_ax *= RINK_WIDTH
            human_aim_bias = _clamp_float(raw_ax - RINK_WIDTH * 0.5, -240.0, 240.0)

        # Initialize positions from current faceoff state
        px = float(self.puck["x"])
        py = float(self.puck["y"])
        # Give an initial angled faceoff nudge so rally engages immediately
        init_angle = self._rng.uniform(-0.75, 0.75)
        init_dir = -1.0 if self.serve_to == "human" else 1.0
        init_speed = self._rng.uniform(420.0, 560.0)
        pvx = math.sin(init_angle) * init_speed + human_aim_bias * 0.35
        pvy = math.cos(init_angle) * init_speed * init_dir

        hx = float(self.human_mallet["x"])
        hy = float(self.human_mallet["y"])
        hvx = 0.0
        hvy = 0.0

        bx = float(self.bot_mallet["x"])
        by = float(self.bot_mallet["y"])
        bvx = 0.0
        bvy = 0.0

        # Active power-up modifier state for this rally
        active_pw: dict[str, Any] | None = (
            dict(self.active_powerup) if self.active_powerup is not None else None
        )
        field_pw: dict[str, Any] | None = (
            dict(self.field_powerup) if self.field_powerup is not None else None
        )
        triggered_pw: str | None = str(active_pw["id"]) if active_pw is not None else None

        rally_hits = 0
        max_speed = math.hypot(pvx, pvy)
        last_hitter: Literal["human", "bot"] = self.serve_to
        scorer: Literal["human", "bot"] | None = None

        bot_target_x = bx
        bot_target_y = by
        keyframes: list[dict[str, float]] = [
            {
                "t_ms": 0.0,
                "puck_x": round(px, 1),
                "puck_y": round(py, 1),
                "human_x": round(hx, 1),
                "human_y": round(hy, 1),
                "bot_x": round(bx, 1),
                "bot_y": round(by, 1),
            }
        ]

        max_frames = 1200  # 20 simulated seconds max
        frame = 0
        for frame in range(1, max_frames + 1):
            pw_id = str(active_pw["id"]) if active_pw is not None else ""
            pw_owner = str(active_pw.get("owner", "")) if active_pw is not None else ""
            cur_max_speed = (
                HYPER_MAX_PUCK_SPEED if pw_id == "hyper_puck" else BASE_MAX_PUCK_SPEED
            )
            cur_wall_rest = (
                float(POWERUP_SPECS["hyper_puck"]["wall_restitution"])
                if pw_id == "hyper_puck"
                else WALL_RESTITUTION
            )
            human_strike_scale = (
                human_power * 1.30
                if (pw_id == "neon_boost" and pw_owner == "human")
                else human_power
            )
            bot_strike_scale = (
                bot_strike * 1.30
                if (pw_id == "neon_boost" and pw_owner == "bot")
                else bot_strike
            )

            # Bot AI controller (updates target every reaction window)
            if frame == 1 or frame % bot_react_frames == 0:
                if py < RINK_HEIGHT * 0.52 and (pvy < 60.0 or py < 300.0):
                    # Predict puck intersection & strike aggressively
                    lead_t = 0.08 * bot_pred
                    pred_x = px + pvx * lead_t + self._rng.uniform(-bot_error_px, bot_error_px)
                    pred_y = py + pvy * lead_t
                    bot_target_x = pred_x
                    bot_target_y = (
                        pred_y + 10.0 * bot_aggression
                        if py > 95.0
                        else max(MALLET_RADIUS + 18.0, py - 8.0)
                    )
                else:
                    # Retreat to defend goal mouth along puck line
                    pred_x = (
                        RINK_WIDTH * 0.5 * (1.0 - bot_pred)
                        + px * bot_pred
                        + self._rng.uniform(-bot_error_px, bot_error_px)
                    )
                    bot_target_x = _clamp_float(pred_x, 175.0, RINK_WIDTH - 175.0)
                    bot_target_y = 115.0

            bx, by, bvx, bvy = _move_mallet_toward(
                bx,
                by,
                bot_target_x,
                bot_target_y,
                bot_max_speed,
                PHYSICS_DT,
                y_min=MALLET_RADIUS,
                y_max=RINK_HEIGHT * 0.5 - MALLET_RADIUS,
            )

            # Simulated human paddle controller (balanced normal-plus arcade player)
            if py > RINK_HEIGHT * 0.48:
                h_tx = px + pvx * 0.06 + human_aim_bias * 0.12 + self._rng.uniform(-16.0, 16.0)
                h_ty = py - 8.0 if py < RINK_HEIGHT - 95.0 else py + 8.0
            else:
                h_tx = _clamp_float(
                    RINK_WIDTH * 0.5 + (px - RINK_WIDTH * 0.5) * 0.72 + human_aim_bias * 0.1,
                    175.0,
                    RINK_WIDTH - 175.0,
                )
                h_ty = RINK_HEIGHT - 115.0

            hx, hy, hvx, hvy = _move_mallet_toward(
                hx,
                hy,
                h_tx,
                h_ty,
                690.0 * human_power,
                PHYSICS_DT,
                y_min=RINK_HEIGHT * 0.5 + MALLET_RADIUS,
                y_max=RINK_HEIGHT - MALLET_RADIUS,
            )

            # Advance puck
            px += pvx * PHYSICS_DT
            py += pvy * PHYSICS_DT
            pvx *= PUCK_FRICTION_PER_FRAME
            pvy *= PUCK_FRICTION_PER_FRAME

            # Side wall bounces
            if px < PUCK_RADIUS:
                px = PUCK_RADIUS
                pvx = abs(pvx) * cur_wall_rest
            elif px > RINK_WIDTH - PUCK_RADIUS:
                px = RINK_WIDTH - PUCK_RADIUS
                pvx = -abs(pvx) * cur_wall_rest

            # Top goal / wall check (bot's goal -> human scores)
            top_narrow = pw_id == "frost_goal" and pw_owner == "bot"
            top_gl, top_gr = _goal_bounds(narrowed=top_narrow)
            if py < PUCK_RADIUS:
                if top_gl + PUCK_RADIUS * 0.35 <= px <= top_gr - PUCK_RADIUS * 0.35:
                    scorer = "human"
                    break
                py = PUCK_RADIUS
                pvy = abs(pvy) * cur_wall_rest

            # Bottom goal / wall check (human's goal -> bot scores)
            bot_narrow = pw_id == "frost_goal" and pw_owner == "human"
            bot_gl, bot_gr = _goal_bounds(narrowed=bot_narrow)
            if py > RINK_HEIGHT - PUCK_RADIUS:
                if bot_gl + PUCK_RADIUS * 0.35 <= px <= bot_gr - PUCK_RADIUS * 0.35:
                    scorer = "bot"
                    break
                py = RINK_HEIGHT - PUCK_RADIUS
                pvy = -abs(pvy) * cur_wall_rest

            # Puck vs human mallet collision
            hit_h, px, py, pvx, pvy = _resolve_circle_collision(
                px,
                py,
                pvx,
                pvy,
                hx,
                hy,
                hvx,
                hvy,
                strike_scale=human_strike_scale,
                max_speed=cur_max_speed,
            )
            if hit_h:
                rally_hits += 1
                last_hitter = "human"

            # Puck vs bot mallet collision
            hit_b, px, py, pvx, pvy = _resolve_circle_collision(
                px,
                py,
                pvx,
                pvy,
                bx,
                by,
                bvx,
                bvy,
                strike_scale=bot_strike_scale,
                max_speed=cur_max_speed,
            )
            if hit_b:
                rally_hits += 1
                last_hitter = "bot"

            # Midfield power-up pickup check
            if field_pw is not None:
                d_pw = math.hypot(px - float(field_pw["x"]), py - float(field_pw["y"]))
                if d_pw <= PUCK_RADIUS + POWERUP_RADIUS:
                    picked_id = str(field_pw["id"])
                    active_pw = {"id": picked_id, "owner": last_hitter}
                    triggered_pw = picked_id
                    self.powerups_triggered += 1
                    field_pw = None
                    if picked_id == "hyper_puck":
                        pvx *= 1.32
                        pvy *= 1.32

            # Clamp speed & prevent dead-puck stalling
            speed = math.hypot(pvx, pvy)
            if speed > cur_max_speed:
                scale = cur_max_speed / speed
                pvx *= scale
                pvy *= scale
                speed = cur_max_speed
            elif speed < 140.0:
                nudge_angle = self._rng.uniform(-0.8, 0.8)
                nudge_dir = -1.0 if py >= RINK_HEIGHT * 0.5 else 1.0
                pvx += math.sin(nudge_angle) * 260.0
                pvy += math.cos(nudge_angle) * 260.0 * nudge_dir
                speed = math.hypot(pvx, pvy)

            # Late-rally sudden-death velocity boost after 12s so every rally finishes decisively
            if frame > 720 and frame % 60 == 0:
                pvx *= 1.12
                pvy *= 1.15
                speed = min(cur_max_speed, math.hypot(pvx, pvy))

            max_speed = max(max_speed, speed)

            if frame % 18 == 0 and len(keyframes) < 40:
                keyframes.append(
                    {
                        "t_ms": round(frame * PHYSICS_DT * 1000.0, 1),
                        "puck_x": round(px, 1),
                        "puck_y": round(py, 1),
                        "human_x": round(hx, 1),
                        "human_y": round(hy, 1),
                        "bot_x": round(bx, 1),
                        "bot_y": round(by, 1),
                    }
                )

        # Fallback decisive shot if neither side scored within 20s of intense rallying
        if scorer is None:
            scorer = "human" if py < RINK_HEIGHT * 0.5 else "bot"

        elapsed_ms = max(MIN_GOAL_ELAPSED_MS, round(frame * PHYSICS_DT * 1000.0))
        keyframes.append(
            {
                "t_ms": float(elapsed_ms),
                "puck_x": round(px, 1),
                "puck_y": round(py, 1),
                "human_x": round(hx, 1),
                "human_y": round(hy, 1),
                "bot_x": round(bx, 1),
                "bot_y": round(by, 1),
            }
        )

        self.puck = {
            "x": round(px, 1),
            "y": round(py, 1),
            "vx": round(pvx, 1),
            "vy": round(pvy, 1),
        }
        self.human_mallet = {
            "x": round(hx, 1),
            "y": round(hy, 1),
            "vx": round(hvx, 1),
            "vy": round(hvy, 1),
        }
        self.bot_mallet = {
            "x": round(bx, 1),
            "y": round(by, 1),
            "vx": round(bvx, 1),
            "vy": round(bvy, 1),
        }

        return self._record_goal(
            scorer=scorer,
            rally_hits=min(rally_hits, MAX_RALLY_HITS),
            max_speed=min(max_speed, MAX_REPORTED_SPEED),
            elapsed_ms=min(elapsed_ms, MAX_GOAL_ELAPSED_MS),
            powerup=triggered_pw,
            source="simulated",
            keyframes=keyframes,
        )

    def is_bot_turn(self) -> bool:
        # Simultaneous real-time physics duel: bot reacts live during every rally.
        return False

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        del difficulty
        return None

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise TypeError("payload 必须是字典对象")
        actor = str(actor_id or "").strip().lower()
        if actor not in VALID_ACTORS:
            raise ValueError("actor_id 必须是 human 或 bot")
        if self.finished:
            raise ValueError("对局已经结束")

        action = str(payload.get("action") or "").strip().lower()

        if action in ("forfeit", "resign"):
            self.move_count += 1
            self.finished = True
            self.phase = "finished"
            if actor == "human":
                self._set_winner("bot")
                self.status_text = (
                    f"你选择弃权认输，星穹对手以 {self.bot_goals}:{self.human_goals} 赢得本局。"
                )
            else:
                self._set_winner("human")
                self.status_text = (
                    f"星穹对手弃权认输，你以 {self.human_goals}:{self.bot_goals} 赢得本局！"
                )
            self.last_fx = {"type": "forfeit", "actor": actor, "winner": self.winner}
            self._emit("forfeit", self.status_text, actor=actor, winner=self.winner)
            return {
                "ok": True,
                "action": action,
                "actor": actor,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        if actor != "human":
            raise ValueError("实时曲棍球对局由玩家客户端或 simulate_rally 驱动")

        if action == "score_goal":
            return self._apply_score_goal(payload)

        if action == "simulate_rally":
            return self._simulate_physics_rally(payload)

        if action == "activate_powerup":
            pw_key = str(payload.get("powerup") or "").strip().lower()
            if pw_key not in POWERUP_SPECS:
                raise ValueError(f"不支持的道具类型：{pw_key}")
            owner_raw = str(payload.get("owner") or "human").strip().lower()
            owner = "bot" if owner_raw == "bot" else "human"
            self.active_powerup = {"id": pw_key, "owner": owner, **POWERUP_SPECS[pw_key]}
            self.field_powerup = None
            self.powerups_triggered += 1
            self.status_text = (
                f"{'你' if owner == 'human' else '星穹对手'}拾取了【{POWERUP_SPECS[pw_key]['name']}】！"
            )
            self.last_fx = {
                "type": "powerup",
                "actor": owner,
                "powerup": pw_key,
            }
            self._emit("powerup", self.status_text, actor=owner, powerup=pw_key)
            return {
                "ok": True,
                "action": "activate_powerup",
                "powerup": pw_key,
                "owner": owner,
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        raise ValueError(f"不支持的空气曲棍球操作：{action}")

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id
        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "turn": self.turn,
            "move_count": self.move_count,
            "seq": self.seq,
            "seed": self.seed,
            "status_text": self.status_text,
            "summary": self.status_text,
            "events": [dict(ev) for ev in self.events[-20:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "target_goals": self.target_goals,
            "human_goals": self.human_goals,
            "bot_goals": self.bot_goals,
            "rally_count": self.rally_count,
            "rally_record": self.rally_record,
            "total_rally_hits": self.total_rally_hits,
            "max_shot_speed": self.max_shot_speed,
            "total_elapsed_ms": self.total_elapsed_ms,
            "serve_to": self.serve_to,
            "goal_timeline": [dict(item) for item in self.goal_timeline],
            "rink": {
                "width": RINK_WIDTH,
                "height": RINK_HEIGHT,
                "goal_width": GOAL_WIDTH,
                "puck_radius": PUCK_RADIUS,
                "mallet_radius": MALLET_RADIUS,
                "powerup_radius": POWERUP_RADIUS,
                "max_puck_speed": BASE_MAX_PUCK_SPEED,
                "hyper_max_puck_speed": HYPER_MAX_PUCK_SPEED,
                "wall_restitution": WALL_RESTITUTION,
            },
            "bot_params": dict(BOT_PROFILES[self.difficulty]),
            "difficulty_profiles": {k: dict(v) for k, v in BOT_PROFILES.items()},
            "powerups_catalog": {k: dict(v) for k, v in POWERUP_SPECS.items()},
            "active_powerup": (
                dict(self.active_powerup) if self.active_powerup is not None else None
            ),
            "field_powerup": (
                dict(self.field_powerup) if self.field_powerup is not None else None
            ),
            "powerups_triggered": self.powerups_triggered,
            "entities": {
                "puck": dict(self.puck),
                "human_mallet": dict(self.human_mallet),
                "bot_mallet": dict(self.bot_mallet),
            },
        }

    def get_result_summary(self) -> dict[str, Any]:
        return {
            "game_type": self.GAME_TYPE,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "summary": self.status_text,
            "target_goals": self.target_goals,
            "human_goals": self.human_goals,
            "bot_goals": self.bot_goals,
            "rally_record": self.rally_record,
            "max_shot_speed": self.max_shot_speed,
            "total_rally_hits": self.total_rally_hits,
            "total_elapsed_ms": self.total_elapsed_ms,
            "powerups_triggered": self.powerups_triggered,
            "goal_timeline": [dict(item) for item in self.goal_timeline],
        }


__all__ = [
    "BASE_MAX_PUCK_SPEED",
    "BOT_PROFILES",
    "DEFAULT_TARGET_GOALS",
    "GOAL_WIDTH",
    "MALLET_RADIUS",
    "MAX_GOAL_ELAPSED_MS",
    "MAX_RALLY_HITS",
    "MAX_REPORTED_SPEED",
    "MIN_GOAL_ELAPSED_MS",
    "POWERUP_IDS",
    "POWERUP_SPECS",
    "PUCK_RADIUS",
    "RINK_HEIGHT",
    "RINK_WIDTH",
    "AirHockeyGame",
]
