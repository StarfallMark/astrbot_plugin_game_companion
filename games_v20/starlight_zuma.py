from __future__ import annotations

import math
import random
import secrets
from collections.abc import Mapping
from typing import Any, Literal

from .base import is_strict_int, normalize_difficulty

ActorId = Literal["human", "bot"]
WinnerId = Literal["human", "bot", "draw"] | None
Difficulty = Literal["easy", "normal", "hard"]
ZumaMode = Literal["duel", "solo"]

VALID_MODES: frozenset[str] = frozenset({"duel", "solo"})
VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})

ORB_COLORS_ALL: tuple[str, ...] = ("ruby", "sapphire", "emerald", "amber", "amethyst")
ORB_META: dict[str, dict[str, str]] = {
    "ruby": {"id": "ruby", "name": "红曜星珠", "color": "#ef4444", "glow": "#fca5a5"},
    "sapphire": {"id": "sapphire", "name": "蓝星曜珠", "color": "#38bdf8", "glow": "#bae6fd"},
    "emerald": {"id": "emerald", "name": "翠芒星珠", "color": "#10b981", "glow": "#6ee7b7"},
    "amber": {"id": "amber", "name": "金辉星珠", "color": "#f59e0b", "glow": "#fde68a"},
    "amethyst": {"id": "amethyst", "name": "紫晶星珠", "color": "#a855f7", "glow": "#d8b4fe"},
}

ORB_SPACING_T = 0.024
DUEL_INITIAL_ORBS = 20
SOLO_INITIAL_ORBS = 24
DUEL_MAX_SHOTS = 25
INITIAL_HEAD_T = 0.54
MIN_HEAD_T_FLOOR = 0.16
CLEAR_BONUS_SCORE = 500
MAX_PENDING_SURGE_T = 0.12

ADVANCE_PER_MISS_T: dict[Difficulty, float] = {
    "easy": 0.028,
    "normal": 0.036,
    "hard": 0.044,
}

SHOOTER_POS: tuple[float, float] = (0.50, 0.50)

# Multi-segment cubic Bézier spiral constellation track in normalized [0, 1] x [0, 1] space
# Spirals clockwise from outer entrance (0.06, 0.16) inward to the Black Hole Vortex (0.64, 0.48)
TRACK_BEZIER_SEGMENTS: tuple[tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]], ...] = (
    ((0.06, 0.16), (0.28, 0.04), (0.72, 0.04), (0.92, 0.20)),
    ((0.92, 0.20), (0.98, 0.40), (0.96, 0.72), (0.82, 0.88)),
    ((0.82, 0.88), (0.60, 0.98), (0.24, 0.96), (0.10, 0.78)),
    ((0.10, 0.78), (0.04, 0.56), (0.10, 0.30), (0.28, 0.20)),
    ((0.28, 0.20), (0.52, 0.14), (0.78, 0.22), (0.80, 0.48)),
    ((0.80, 0.48), (0.82, 0.70), (0.58, 0.82), (0.34, 0.74)),
    ((0.34, 0.74), (0.18, 0.64), (0.20, 0.36), (0.40, 0.30)),
    ((0.40, 0.30), (0.56, 0.26), (0.68, 0.36), (0.64, 0.48)),
)


def _eval_cubic_bezier(
    seg: tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]],
    u: float,
) -> tuple[float, float]:
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = seg
    omt = 1.0 - u
    b0 = omt * omt * omt
    b1 = 3.0 * omt * omt * u
    b2 = 3.0 * omt * u * u
    b3 = u * u * u
    return (
        b0 * x0 + b1 * x1 + b2 * x2 + b3 * x3,
        b0 * y0 + b1 * y1 + b2 * y2 + b3 * y3,
    )


def _build_arc_length_lut(samples_per_seg: int = 24) -> list[tuple[float, float, float]]:
    """Build arc-length normalized lookup table [(t, x, y), ...] from 0.0 to 1.0."""
    raw: list[tuple[float, float]] = []
    for idx, seg in enumerate(TRACK_BEZIER_SEGMENTS):
        start_k = 0 if idx == 0 else 1
        for k in range(start_k, samples_per_seg + 1):
            raw.append(_eval_cubic_bezier(seg, k / samples_per_seg))

    cum: list[float] = [0.0]
    for i in range(1, len(raw)):
        dx = raw[i][0] - raw[i - 1][0]
        dy = raw[i][1] - raw[i - 1][1]
        cum.append(cum[-1] + math.hypot(dx, dy))

    total_len = cum[-1] or 1.0
    return [(cum[i] / total_len, raw[i][0], raw[i][1]) for i in range(len(raw))]


_TRACK_LUT: list[tuple[float, float, float]] = _build_arc_length_lut()


def track_point(t: float) -> tuple[float, float]:
    """Evaluate normalized position (x, y) along the Bézier spiral for t in [0.0, 1.0]."""
    ct = max(0.0, min(1.0, float(t)))
    lo = 0
    hi = len(_TRACK_LUT) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if _TRACK_LUT[mid][0] <= ct:
            lo = mid
        else:
            hi = mid
    t0, x0, y0 = _TRACK_LUT[lo]
    t1, x1, y1 = _TRACK_LUT[hi]
    if t1 <= t0:
        return round(x0, 5), round(y0, 5)
    alpha = (ct - t0) / (t1 - t0)
    return round(x0 + (x1 - x0) * alpha, 5), round(y0 + (y1 - y0) * alpha, 5)


VORTEX_POS: tuple[float, float] = track_point(1.0)


def _opponent(actor: ActorId) -> ActorId:
    return "bot" if actor == "human" else "human"


def _chain_orb_t(head_t: float, chain_len: int, index: int) -> float:
    return max(0.0, head_t - (chain_len - 1 - index) * ORB_SPACING_T)


def _generate_initial_chain(
    length: int,
    palette: tuple[str, ...],
    rng: random.Random,
    start_id: int = 1,
) -> tuple[list[dict[str, Any]], int]:
    """Generate a vibrant star-orb chain with natural 1-2 clusters and zero pre-existing 3-runs."""
    chain: list[dict[str, Any]] = []
    next_id = start_id
    for _ in range(length):
        if len(chain) >= 2 and chain[-1]["color"] == chain[-2]["color"]:
            choices = [c for c in palette if c != chain[-1]["color"]]
            color = rng.choice(choices)
        elif chain and rng.random() < 0.38:
            # 38% pair clustering creates juicy immediate combos and sandwich setups
            color = chain[-1]["color"]
        else:
            color = rng.choice(palette)
        chain.append({"id": next_id, "color": color})
        next_id += 1
    return chain, next_id


def simulate_zuma_insert(
    chain: list[dict[str, Any]],
    head_t: float,
    color: str,
    insert_pos: int,
    *,
    orb_id: int = 0,
    advance_on_miss: float = 0.036,
    pending_surge_t: float = 0.0,
) -> dict[str, Any]:
    """Deterministically insert an orb and resolve 3+ matches + magnetic rollback combos."""
    new_chain = [dict(o) for o in chain]
    pos = max(0, min(len(new_chain), insert_pos))
    new_chain.insert(pos, {"id": orb_id, "color": color})

    # Inserting an orb stretches head slightly forward before match resolution
    cur_head_t = head_t + ORB_SPACING_T * 0.65

    combo_steps: list[dict[str, Any]] = []
    total_removed = 0
    total_score = 0
    total_rollback = 0.0
    max_combo = 0

    # 1. Check initial match around inserted orb
    left = pos
    right = pos
    while left > 0 and new_chain[left - 1]["color"] == color:
        left -= 1
    while right + 1 < len(new_chain) and new_chain[right + 1]["color"] == color:
        right += 1

    run_len = right - left + 1
    if run_len >= 3:
        combo = 1
        max_combo = 1
        removed_orbs = new_chain[left : right + 1]
        del new_chain[left : right + 1]

        step_score = run_len * 30 * combo
        rollback_t = round(run_len * ORB_SPACING_T * 0.72, 5)
        cur_head_t -= rollback_t
        total_removed += run_len
        total_score += step_score
        total_rollback += rollback_t

        combo_steps.append(
            {
                "combo": combo,
                "color": color,
                "removed_count": run_len,
                "removed_ids": [int(o["id"]) for o in removed_orbs],
                "score_gain": step_score,
                "rollback_t": rollback_t,
                "magnetic_pull": False,
            }
        )

        # 2. Magnetic rollback chain loop: if exposed ends share the same color, snap & pop!
        junction = left
        while 0 < junction < len(new_chain):
            back_color = new_chain[junction - 1]["color"]
            front_color = new_chain[junction]["color"]
            if back_color != front_color:
                break

            m_left = junction - 1
            m_right = junction
            while m_left > 0 and new_chain[m_left - 1]["color"] == back_color:
                m_left -= 1
            while m_right + 1 < len(new_chain) and new_chain[m_right + 1]["color"] == back_color:
                m_right += 1

            m_len = m_right - m_left + 1
            if m_len < 3:
                # Exposed ends kissed (2 matching orbs) but fewer than 3 — gap closes without popping
                break

            combo += 1
            max_combo = combo
            removed_orbs = new_chain[m_left : m_right + 1]
            del new_chain[m_left : m_right + 1]

            step_score = m_len * 30 * combo + (combo - 1) * 40
            rollback_t = round(m_len * ORB_SPACING_T * 0.85 + 0.024 * combo, 5)
            cur_head_t -= rollback_t
            total_removed += m_len
            total_score += step_score
            total_rollback += rollback_t

            combo_steps.append(
                {
                    "combo": combo,
                    "color": back_color,
                    "removed_count": m_len,
                    "removed_ids": [int(o["id"]) for o in removed_orbs],
                    "score_gain": step_score,
                    "rollback_t": rollback_t,
                    "magnetic_pull": True,
                }
            )
            junction = m_left

    # 3. Advance chain on miss or apply pending surge
    # Combo >= 2 completely neutralizes incoming surge; combo == 1 halves it
    surge_applied = 0.0
    if max_combo == 0:
        cur_head_t += advance_on_miss + pending_surge_t
        surge_applied = pending_surge_t
    elif pending_surge_t > 0.0 and max_combo == 1:
        half_surge = round(pending_surge_t * 0.5, 5)
        cur_head_t += half_surge
        surge_applied = half_surge

    cleared_all = len(new_chain) == 0
    if cleared_all:
        cur_head_t = 0.0
        total_score += CLEAR_BONUS_SCORE
    else:
        min_head = max(MIN_HEAD_T_FLOOR, len(new_chain) * ORB_SPACING_T * 0.65)
        cur_head_t = max(min_head, cur_head_t)

    cur_head_t = round(cur_head_t, 5)
    breached = (not cleared_all) and cur_head_t >= 1.0
    surge_sent = (
        round(min(0.09, 0.024 * (max_combo - 1)), 5) if max_combo >= 2 else 0.0
    )

    return {
        "chain": new_chain,
        "head_t": cur_head_t,
        "insert_pos": pos,
        "combo_steps": combo_steps,
        "max_combo": max_combo,
        "removed_count": total_removed,
        "score_gain": total_score,
        "total_rollback_t": round(total_rollback, 5),
        "surge_applied_t": round(surge_applied, 5),
        "surge_sent_t": surge_sent,
        "cleared_all": cleared_all,
        "breached": breached,
    }


class StarlightZumaGame:
    """星轨祖玛：参数化三次 Bézier 螺旋星轨、磁吸回退连消与双轨竞速对决。"""

    GAME_TYPE: str = "starlight_zuma"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "星轨祖玛"
    MIN_PLAYERS: int = 1
    MAX_PLAYERS: int = 2
    DEFAULT_PLAYERS: int = 2
    SUPPORTS_SOLO: bool = True
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        max_shots: int | None = None,
        **kwargs: Any,
    ) -> None:
        del kwargs
        self.difficulty: Difficulty = normalize_difficulty(difficulty)
        norm_mode = str(mode or "duel").strip().lower()
        if norm_mode not in VALID_MODES:
            raise ValueError("星轨祖玛模式必须是 duel 或 solo")
        self.mode: ZumaMode = norm_mode  # type: ignore[assignment]
        self.seed: int = (
            int(seed) if is_strict_int(seed) else secrets.randbelow(2_147_483_647)
        )
        self._rng = random.Random(self.seed)
        self._ai_rng = random.Random(self.seed ^ 0x61C88647)

        if max_shots is not None:
            if not is_strict_int(max_shots) or int(max_shots) < 1 or int(max_shots) > 100:
                raise ValueError("max_shots 必须是 1..100 的整数")
            self.max_shots: int = int(max_shots)
        else:
            self.max_shots = DUEL_MAX_SHOTS

        self.palette: tuple[str, ...] = (
            ORB_COLORS_ALL[:4] if self.difficulty == "easy" else ORB_COLORS_ALL
        )
        self.advance_per_miss: float = ADVANCE_PER_MISS_T[self.difficulty]

        self.game_type: str = self.GAME_TYPE
        self.phase: str = "playing"
        self.finished: bool = False
        self.winner: WinnerId = None
        self.winner_ids: list[str] = []
        self.turn: ActorId = "human"
        self.move_count: int = 0
        self.seq: int = 0
        self._next_orb_id: int = 1

        self.tracks: dict[ActorId, dict[str, Any]] = {
            "human": self._create_track(
                SOLO_INITIAL_ORBS if self.mode == "solo" else DUEL_INITIAL_ORBS
            ),
            "bot": (
                self._create_track(DUEL_INITIAL_ORBS)
                if self.mode == "duel"
                else self._create_empty_track()
            ),
        }

        self.last_shot: dict[str, Any] | None = None
        self.events: list[dict[str, Any]] = []
        self.status_text: str = (
            "星轨祖玛单人挑战开启！在星珠坠入黑洞漩涡前清除全部星轨。"
            if self.mode == "solo"
            else f"星轨祖玛双轨对决开启！率先清空星轨，或坚持 {self.max_shots} 发获得更高分！"
        )
        self._push_event(self.status_text, kind="start")

    def _create_empty_track(self) -> dict[str, Any]:
        return {
            "chain": [],
            "head_t": 0.0,
            "current_orb": self.palette[0],
            "next_orb": self.palette[1],
            "score": 0,
            "shots_used": 0,
            "orbs_popped": 0,
            "max_combo": 0,
            "pending_surge_t": 0.0,
            "cleared": False,
            "breached": False,
        }

    def _sample_active_color(self, chain: list[dict[str, Any]]) -> str:
        present = sorted({str(o["color"]) for o in chain})
        pool = present if present else list(self.palette)
        return self._rng.choice(pool)

    def _create_track(self, orb_count: int) -> dict[str, Any]:
        chain, next_id = _generate_initial_chain(
            orb_count, self.palette, self._rng, start_id=self._next_orb_id
        )
        self._next_orb_id = next_id
        cur = self._sample_active_color(chain)
        nxt = self._sample_active_color(chain)
        return {
            "chain": chain,
            "head_t": INITIAL_HEAD_T,
            "current_orb": cur,
            "next_orb": nxt,
            "score": 0,
            "shots_used": 0,
            "orbs_popped": 0,
            "max_combo": 0,
            "pending_surge_t": 0.0,
            "cleared": False,
            "breached": False,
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
        return not self.finished and self.mode == "duel" and self.turn == "bot"

    def _finalize(self, winner: WinnerId, reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [winner] if winner in ("human", "bot") else []
        self.status_text = reason
        self._push_event(reason, kind="finish", actor=winner if winner in ("human", "bot") else None)

    def _resolve_angle_to_insert(
        self,
        track: dict[str, Any],
        angle_rad: float,
    ) -> tuple[int, Literal["before", "after"]]:
        """Cast a ray from center SHOOTER_POS at angle_rad to find the closest intersected orb."""
        chain = track["chain"]
        if not chain:
            return 0, "before"

        sx, sy = SHOOTER_POS
        dx = math.cos(angle_rad)
        dy = math.sin(angle_rad)

        best_idx = 0
        best_metric = float("inf")
        best_side: Literal["before", "after"] = "after"

        n = len(chain)
        head_t = float(track["head_t"])

        for i in range(n):
            t_i = _chain_orb_t(head_t, n, i)
            ox, oy = track_point(t_i)
            vx, vy = ox - sx, oy - sy
            proj = vx * dx + vy * dy
            if proj <= 0.0:
                continue
            perp = abs(vx * dy - vy * dx)
            # Score balances tight perpendicular alignment with closer inner-loop hits
            metric = perp * 3.0 + proj * 0.08
            if metric < best_metric:
                best_metric = metric
                best_idx = i
                # Compare tangent direction to decide before vs after side
                t_prev = max(0.0, t_i - 0.005)
                t_next = min(1.0, t_i + 0.005)
                px, py = track_point(t_prev)
                nx, ny = track_point(t_next)
                tx, ty = nx - px, ny - py
                hit_x = sx + dx * proj
                hit_y = sy + dy * proj
                side_dot = (hit_x - ox) * tx + (hit_y - oy) * ty
                best_side = "after" if side_dot >= 0.0 else "before"

        if best_metric == float("inf"):
            # Fallback: nearest angular orb
            best_ang = float("inf")
            for i in range(n):
                t_i = _chain_orb_t(head_t, n, i)
                ox, oy = track_point(t_i)
                orb_ang = math.atan2(oy - sy, ox - sx)
                diff = abs((orb_ang - angle_rad + math.pi) % (2.0 * math.pi) - math.pi)
                if diff < best_ang:
                    best_ang = diff
                    best_idx = i
            best_side = "after"

        return best_idx, best_side

    def _apply_swap_orb(self, actor: ActorId) -> dict[str, Any]:
        track = self.tracks[actor]
        track["current_orb"], track["next_orb"] = track["next_orb"], track["current_orb"]
        return {
            "ok": True,
            "action": "swap_orb",
            "actor": actor,
            "current_orb": track["current_orb"],
            "next_orb": track["next_orb"],
            "turn": self.turn,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_shoot(self, actor: ActorId, data: Mapping[str, Any]) -> dict[str, Any]:
        track = self.tracks[actor]
        chain = track["chain"]

        if "target_index" in data and data["target_index"] is not None:
            raw_idx = data["target_index"]
            if not is_strict_int(raw_idx):
                raise ValueError("target_index 必须是整数")
            target_idx = int(raw_idx)  # type: ignore[arg-type]
            if chain and not (0 <= target_idx < len(chain)):
                raise ValueError(f"target_index 必须在 0..{len(chain) - 1} 范围内")
            raw_side = str(data.get("insert_side") or "after").strip().lower()
            if raw_side not in ("before", "after"):
                raise ValueError("insert_side 必须是 before 或 after")
            insert_side: Literal["before", "after"] = raw_side  # type: ignore[assignment]
            insert_pos = target_idx if insert_side == "before" else target_idx + 1
        elif "angle" in data and data["angle"] is not None:
            raw_angle = data["angle"]
            if isinstance(raw_angle, bool) or not isinstance(raw_angle, (int, float)):
                raise ValueError("angle 必须是数值")
            angle_val = float(raw_angle)
            if not math.isfinite(angle_val):
                raise ValueError("angle 必须是有限数值")
            if str(data.get("angle_unit") or "rad").strip().lower() == "deg":
                angle_val = math.radians(angle_val)
            target_idx, insert_side = self._resolve_angle_to_insert(track, angle_val)
            insert_pos = target_idx if insert_side == "before" else target_idx + 1
        else:
            raise ValueError("shoot 操作必须提供 target_index 或 angle")

        shot_color = str(track["current_orb"])
        orb_id = self._next_orb_id
        self._next_orb_id += 1

        pending_surge = float(track["pending_surge_t"])
        track["pending_surge_t"] = 0.0

        sim = simulate_zuma_insert(
            chain,
            float(track["head_t"]),
            shot_color,
            insert_pos,
            orb_id=orb_id,
            advance_on_miss=self.advance_per_miss,
            pending_surge_t=pending_surge,
        )

        track["chain"] = sim["chain"]
        track["head_t"] = sim["head_t"]
        track["score"] += sim["score_gain"]
        track["shots_used"] += 1
        track["orbs_popped"] += sim["removed_count"]
        track["max_combo"] = max(track["max_combo"], sim["max_combo"])
        track["cleared"] = sim["cleared_all"]
        track["breached"] = sim["breached"]
        self.move_count += 1

        # Refresh orb queue from remaining colors on track
        if track["chain"]:
            remaining_colors = {str(o["color"]) for o in track["chain"]}
            nxt = str(track["next_orb"])
            track["current_orb"] = (
                nxt if nxt in remaining_colors else self._sample_active_color(track["chain"])
            )
            track["next_orb"] = self._sample_active_color(track["chain"])

        # Send speed surge to opponent on magnetic rollback combo (duel mode)
        surge_sent = 0.0
        if self.mode == "duel" and sim["surge_sent_t"] > 0.0 and not sim["breached"]:
            opp = _opponent(actor)
            opp_track = self.tracks[opp]
            surge_sent = float(sim["surge_sent_t"])
            opp_track["pending_surge_t"] = round(
                min(MAX_PENDING_SURGE_T, float(opp_track["pending_surge_t"]) + surge_sent), 5
            )

        actor_label = "你" if actor == "human" else "星穹对手"
        if sim["cleared_all"]:
            if self.mode == "solo":
                self._finalize(
                    "human",
                    f"星轨全部清空！你共使用 {track['shots_used']} 发，最终得分 {track['score']}！",
                )
            else:
                self._finalize(
                    actor,
                    f"{actor_label}率先清空全部星轨（+{CLEAR_BONUS_SCORE} 清屏加分），赢得星轨祖玛对决！",
                )
        elif sim["breached"]:
            if self.mode == "solo":
                self._finalize(
                    "bot",
                    f"星珠坠入黑洞漩涡！本局得分 {track['score']}，剩余 {len(track['chain'])} 颗星珠。",
                )
            else:
                winner = _opponent(actor)
                self._finalize(
                    winner,
                    f"{actor_label}的星轨被黑洞吞噬！{'星穹对手' if winner == 'bot' else '你'}赢得胜利！",
                )
        elif (
            self.mode == "duel"
            and self.tracks["human"]["shots_used"] >= self.max_shots
            and self.tracks["bot"]["shots_used"] >= self.max_shots
        ):
            hs = self.tracks["human"]["score"]
            bs = self.tracks["bot"]["score"]
            if hs > bs:
                self._finalize("human", f"双方完成 {self.max_shots} 发对决，你以 {hs}:{bs} 高分胜出！")
            elif bs > hs:
                self._finalize("bot", f"双方完成 {self.max_shots} 发对决，星穹对手以 {bs}:{hs} 高分胜出。")
            elif len(self.tracks["human"]["chain"]) < len(self.tracks["bot"]["chain"]):
                self._finalize("human", f"同分 {hs}！你剩余星珠更少，惊险胜出！")
            elif len(self.tracks["bot"]["chain"]) < len(self.tracks["human"]["chain"]):
                self._finalize("bot", f"同分 {hs}！星穹对手剩余星珠更少，胜出。")
            else:
                self._finalize("draw", f"双方完成 {self.max_shots} 发对决且得分与剩余星珠完全相同，判为平局！")
        else:
            if self.mode == "duel":
                self.turn = _opponent(actor)
            if sim["max_combo"] >= 2:
                surge_msg = (
                    f"，并向对手发送 {int(surge_sent * 100)}% 加速冲击！"
                    if surge_sent > 0
                    else "！"
                )
                self.status_text = (
                    f"{actor_label}触发 {sim['max_combo']} 段磁吸回退连消"
                    f"（消除 {sim['removed_count']} 珠，+{sim['score_gain']} 分）{surge_msg}"
                )
            elif sim["max_combo"] == 1:
                self.status_text = (
                    f"{actor_label}命中三连消除（消除 {sim['removed_count']} 珠，+{sim['score_gain']} 分）。"
                )
            else:
                self.status_text = (
                    f"{actor_label}发射{ORB_META[shot_color]['name']}入轨，星轨推进至 "
                    f"{int(track['head_t'] * 100)}%。"
                )
            self._push_event(self.status_text, kind="shoot", actor=actor)

        self.last_shot = {
            "actor": actor,
            "color": shot_color,
            "target_index": target_idx,
            "insert_side": insert_side,
            "insert_pos": sim["insert_pos"],
            "combo_steps": sim["combo_steps"],
            "max_combo": sim["max_combo"],
            "removed_count": sim["removed_count"],
            "score_gain": sim["score_gain"],
            "total_rollback_t": sim["total_rollback_t"],
            "surge_applied_t": sim["surge_applied_t"],
            "surge_sent_t": surge_sent,
            "cleared_all": sim["cleared_all"],
            "breached": sim["breached"],
        }
        return {
            "ok": True,
            "action": "shoot",
            **self.last_shot,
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
                "你选择认输，星轨祖玛挑战结束。"
                if actor == "human"
                else "星穹对手认输，你赢得星轨祖玛对决！"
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
        if self.mode == "solo" and actor != "human":
            raise ValueError("单人模式仅支持 human 操作")
        if actor != self.turn:
            raise ValueError("当前不是你的回合")

        if act == "swap_orb":
            return self._apply_swap_orb(actor)  # type: ignore[arg-type]
        if act == "shoot":
            return self._apply_shoot(actor, payload)  # type: ignore[arg-type]

        raise ValueError(f"不支持的星轨祖玛操作：{act}")

    def _evaluate_bot_shot(
        self,
        track: dict[str, Any],
        color: str,
        insert_pos: int,
    ) -> float:
        sim = simulate_zuma_insert(
            track["chain"],
            float(track["head_t"]),
            color,
            insert_pos,
            advance_on_miss=self.advance_per_miss,
            pending_surge_t=float(track["pending_surge_t"]),
        )
        if sim["cleared_all"]:
            return 100_000.0
        if sim["breached"]:
            return -100_000.0

        score = 0.0
        if sim["max_combo"] >= 2:
            score += 600.0 * sim["max_combo"] + sim["score_gain"] * 2.5
            score += sim["total_rollback_t"] * 4000.0 + sim["surge_sent_t"] * 3000.0
        elif sim["max_combo"] == 1:
            score += 220.0 + sim["score_gain"] * 1.6 + sim["total_rollback_t"] * 2500.0
        else:
            # Reward placing adjacent to same color to build pairs & sandwich traps
            ch = sim["chain"]
            p = sim["insert_pos"]
            adj_same = 0
            if p > 0 and ch[p - 1]["color"] == color:
                adj_same += 1
            if p + 1 < len(ch) and ch[p + 1]["color"] == color:
                adj_same += 1
            score += adj_same * 42.0
            # Sandwich setup bonus: X - C - C - X
            if p >= 2 and p + 1 < len(ch) and ch[p - 2]["color"] == ch[p + 1]["color"]:
                score += 28.0
            if p >= 1 and p + 2 < len(ch) and ch[p - 1]["color"] == ch[p + 2]["color"]:
                score += 28.0

        # Penalize high danger head_t
        score -= sim["head_t"] * 180.0
        return score

    def bot_step(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        level = self.difficulty if difficulty is None else normalize_difficulty(difficulty)
        track = self.tracks["bot"]
        chain = track["chain"]
        if not chain:
            return None

        cur_color = str(track["current_orb"])
        nxt_color = str(track["next_orb"])
        colors_to_eval: list[tuple[bool, str]] = [(False, cur_color)]
        if nxt_color != cur_color and level in ("normal", "hard"):
            colors_to_eval.append((True, nxt_color))

        candidates: list[tuple[float, bool, int, Literal["before", "after"]]] = []
        n = len(chain)
        for do_swap, color in colors_to_eval:
            for pos in range(n + 1):
                val = self._evaluate_bot_shot(track, color, pos)
                if do_swap:
                    val -= 4.0  # slight preference for current orb on equal score
                if level == "normal":
                    val += self._ai_rng.uniform(-14.0, 14.0)
                elif level == "easy":
                    val += self._ai_rng.uniform(-55.0, 55.0)
                if pos < n:
                    t_idx, side = pos, "before"
                else:
                    t_idx, side = n - 1, "after"
                candidates.append((val, do_swap, t_idx, side))

        candidates.sort(key=lambda item: item[0], reverse=True)
        if level == "hard":
            _score, do_swap, target_idx, insert_side = candidates[0]
        elif level == "normal":
            top = candidates[: min(2, len(candidates))]
            _score, do_swap, target_idx, insert_side = self._ai_rng.choices(
                top, weights=[75, 25][: len(top)], k=1
            )[0]
        else:
            top = candidates[: min(5, len(candidates))]
            _score, do_swap, target_idx, insert_side = self._ai_rng.choice(top)

        if do_swap:
            self._apply_swap_orb("bot")
        res = self._apply_shoot(
            "bot",
            {"action": "shoot", "target_index": target_idx, "insert_side": insert_side},
        )
        res["bot_swapped_orb"] = do_swap
        return res

    def _serialize_track(self, track: dict[str, Any]) -> dict[str, Any]:
        chain = track["chain"]
        n = len(chain)
        head_t = float(track["head_t"])
        orbs: list[dict[str, Any]] = []
        for idx, orb in enumerate(chain):
            t_i = round(_chain_orb_t(head_t, n, idx), 5)
            x, y = track_point(t_i)
            orbs.append(
                {
                    "index": idx,
                    "id": int(orb["id"]),
                    "color": str(orb["color"]),
                    "t": t_i,
                    "x": x,
                    "y": y,
                }
            )
        return {
            "chain_length": n,
            "orbs": orbs,
            "head_t": round(head_t, 5),
            "danger_ratio": round(min(1.0, max(0.0, head_t)), 4),
            "current_orb": str(track["current_orb"]),
            "next_orb": str(track["next_orb"]),
            "score": int(track["score"]),
            "shots_used": int(track["shots_used"]),
            "shots_remaining": max(0, self.max_shots - int(track["shots_used"]))
            if self.mode == "duel"
            else None,
            "orbs_popped": int(track["orbs_popped"]),
            "max_combo": int(track["max_combo"]),
            "pending_surge_t": round(float(track["pending_surge_t"]), 5),
            "cleared": bool(track["cleared"]),
            "breached": bool(track["breached"]),
        }

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        del viewer_id
        # Downsample track curve to 65 points for compact smooth canvas rendering
        sample_count = 64
        track_samples = [
            {"t": round(i / sample_count, 4), "x": track_point(i / sample_count)[0], "y": track_point(i / sample_count)[1]}
            for i in range(sample_count + 1)
        ]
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
            "max_shots": self.max_shots if self.mode == "duel" else None,
            "shooter_pos": {"x": SHOOTER_POS[0], "y": SHOOTER_POS[1]},
            "vortex_pos": {"x": VORTEX_POS[0], "y": VORTEX_POS[1]},
            "track_bezier_segments": [
                [[p[0], p[1]] for p in seg] for seg in TRACK_BEZIER_SEGMENTS
            ],
            "track_samples": track_samples,
            "tracks": {
                "human": self._serialize_track(self.tracks["human"]),
                "bot": self._serialize_track(self.tracks["bot"]) if self.mode == "duel" else None,
            },
            "last_shot": dict(self.last_shot) if self.last_shot is not None else None,
            "orbs_meta": {k: dict(v) for k, v in ORB_META.items() if k in self.palette},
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
            "human_score": int(self.tracks["human"]["score"]),
            "bot_score": int(self.tracks["bot"]["score"]) if self.mode == "duel" else 0,
            "human_max_combo": int(self.tracks["human"]["max_combo"]),
            "bot_max_combo": int(self.tracks["bot"]["max_combo"]) if self.mode == "duel" else 0,
            "human_remaining_orbs": len(self.tracks["human"]["chain"]),
            "bot_remaining_orbs": len(self.tracks["bot"]["chain"]) if self.mode == "duel" else 0,
            "status_text": self.status_text,
        }
