from __future__ import annotations

import random
import secrets
import zlib
from collections.abc import Mapping
from typing import Any, Literal

RhythmMode = Literal["duel", "solo"]
RhythmDifficulty = Literal["easy", "normal", "hard"]
RhythmPhase = Literal["ready", "bot_turn", "finished"]
RhythmTurn = Literal["human", "bot"]
RhythmWinner = Literal["human", "bot", "draw"] | None

VALID_MODES: frozenset[str] = frozenset({"duel", "solo"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

JUDGMENT_WINDOWS_MS: dict[str, int] = {
    "perfect": 55,
    "great": 110,
    "good": 165,
}

LANE_KEYS: tuple[str, ...] = ("D", "F", "J", "K")

# Pentatonic + major scale frequencies (Hz) for crisp Web Audio synthesis
_SCALE_HZ: dict[str, float] = {
    "C4": 261.63,
    "D4": 293.66,
    "E4": 329.63,
    "F4": 349.23,
    "G4": 392.00,
    "A4": 440.00,
    "B4": 493.88,
    "C5": 523.25,
    "D5": 587.33,
    "E5": 659.25,
    "G5": 783.99,
}

TRACK_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "star_waltz",
        "title": "星穹圆舞曲",
        "subtitle": "优雅三拍星光华尔兹 · 适合热身与精准连击",
        "bpm": 108,
        "duration_ms": 18000,
        "lead_in_ms": 1500,
        "counts": {"easy": 24, "normal": 32, "hard": 38},
        "step_beats": (1.0, 1.0, 1.0, 0.5, 0.5, 1.0),
        "melody": (
            "C4", "E4", "G4", "C5", "A4", "G4",
            "D4", "G4", "B4", "D5", "B4", "G4",
            "E4", "G4", "C5", "E5", "D5", "C5",
            "A4", "G4", "E4", "D4", "E4", "C4",
        ),
        "lane_motif": (0, 1, 2, 3, 2, 1, 0, 2, 1, 3, 2, 0),
    },
    {
        "id": "nebula_pulse",
        "title": "星云脉冲",
        "subtitle": "迷幻合成器脉冲节拍 · 灵动切分交替轨道",
        "bpm": 124,
        "duration_ms": 20000,
        "lead_in_ms": 1400,
        "counts": {"easy": 28, "normal": 36, "hard": 44},
        "step_beats": (0.5, 0.5, 1.0, 0.5, 0.5, 1.0, 0.5, 0.5),
        "melody": (
            "E4", "G4", "A4", "C5", "A4", "G4", "E4", "D4",
            "G4", "A4", "C5", "D5", "E5", "D5", "C5", "A4",
            "C5", "D5", "E5", "G5", "E5", "D5", "C5", "G4",
        ),
        "lane_motif": (0, 2, 1, 3, 2, 0, 3, 1, 1, 2, 3, 0),
    },
    {
        "id": "nova_sprint",
        "title": "超新星疾走",
        "subtitle": "高速街机星轨冲刺 · 挑战全连与极限准度",
        "bpm": 140,
        "duration_ms": 22000,
        "lead_in_ms": 1300,
        "counts": {"easy": 32, "normal": 40, "hard": 48},
        "step_beats": (0.5, 0.5, 0.5, 0.5, 1.0, 0.5, 0.5),
        "melody": (
            "C5", "G4", "E4", "G4", "C5", "D5", "E5", "G5",
            "E5", "D5", "C5", "A4", "G4", "A4", "C5", "D5",
            "E5", "G5", "E5", "D5", "C5", "E5", "D5", "C5",
        ),
        "lane_motif": (0, 1, 2, 3, 3, 2, 1, 0, 0, 2, 1, 3, 2, 3, 1, 0),
    },
)

TRACKS_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in TRACK_SPECS}
DEFAULT_TRACK_ID = "star_waltz"


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _tracks_catalog() -> list[dict[str, Any]]:
    return [
        {
            "id": spec["id"],
            "title": spec["title"],
            "subtitle": spec["subtitle"],
            "bpm": spec["bpm"],
            "duration_ms": spec["duration_ms"],
            "counts": dict(spec["counts"]),
        }
        for spec in TRACK_SPECS
    ]


def build_track_chart(
    track_id: str, difficulty: str, seed: int
) -> dict[str, Any]:
    """Deterministically generate a playable 4-lane millisecond beat chart."""
    spec = TRACKS_BY_ID[track_id]
    target_count = int(spec["counts"][difficulty])
    bpm = int(spec["bpm"])
    duration_ms = int(spec["duration_ms"])
    lead_in_ms = int(spec["lead_in_ms"])
    end_ms = duration_ms - 1100
    beat_ms = 60000.0 / bpm

    # Cross-process deterministic RNG from (seed, track_id, difficulty)
    salt = zlib.crc32(f"{track_id}:{difficulty}".encode("utf-8")) & 0xFFFFFFFF
    chart_rng = random.Random((seed * 1315423911 + salt) & 0x7FFFFFFF)
    lane_shift = chart_rng.randint(0, 3)

    melody = spec["melody"]
    motif = spec["lane_motif"]
    step_pattern = spec["step_beats"]

    # Build candidate musical half-beat grid timestamps in [lead_in_ms, end_ms]
    sub_ms = beat_ms * 0.5
    grid: list[int] = []
    t = float(lead_in_ms)
    while int(round(t)) <= end_ms:
        grid.append(int(round(t)))
        t += sub_ms

    # Pick exact target_count musical slots evenly distributed with rhythmic phrasing
    if target_count >= len(grid):
        chosen_times = grid[:target_count]
    else:
        chosen_indices: list[int] = []
        step_span = (len(grid) - 1) / max(1, target_count - 1)
        last_idx = -1
        for i in range(target_count):
            ideal = i * step_span
            # Gentle syncopation on half-beat motif accents when spacing allows
            nudge = 1 if (step_pattern[i % len(step_pattern)] <= 0.5 and i % 3 == 1) else 0
            idx = int(round(ideal)) + nudge
            idx = max(last_idx + 1, min(len(grid) - (target_count - i), idx))
            chosen_indices.append(idx)
            last_idx = idx
        chosen_times = [grid[idx] for idx in chosen_indices]

    notes: list[dict[str, Any]] = []
    prev_lane = -1
    prev_time = -9999
    for idx, time_ms in enumerate(chosen_times):
        base_lane = (motif[idx % len(motif)] + lane_shift) % 4
        # Avoid impossible ultra-fast jackhammer on the exact same lane
        if base_lane == prev_lane and (time_ms - prev_time) < 260:
            base_lane = (base_lane + 1) % 4
        pitch_name = melody[idx % len(melody)]
        notes.append(
            {
                "id": idx,
                "lane": base_lane,
                "time_ms": time_ms,
                "freq": _SCALE_HZ[pitch_name],
                "kind": "tap",
            }
        )
        prev_lane = base_lane
        prev_time = time_ms

    return {
        "id": spec["id"],
        "title": spec["title"],
        "subtitle": spec["subtitle"],
        "bpm": bpm,
        "duration_ms": duration_ms,
        "lead_in_ms": lead_in_ms,
        "note_count": len(notes),
        "notes": notes,
        "windows_ms": dict(JUDGMENT_WINDOWS_MS),
        "lane_keys": list(LANE_KEYS),
        "tracks_catalog": _tracks_catalog(),
    }


def score_rhythm_run(
    *,
    perfect: int,
    great: int,
    good: int,
    miss: int,
    max_combo: int,
    total_notes: int,
) -> dict[str, Any]:
    """Authoritative rhythm run validator & scorer."""
    for field_name, val in (
        ("perfect", perfect),
        ("great", great),
        ("good", good),
        ("miss", miss),
        ("max_combo", max_combo),
    ):
        if not _is_strict_int(val) or val < 0:
            raise ValueError(f"成绩字段 {field_name} 必须是非负整数")

    if perfect + great + good + miss != total_notes:
        raise ValueError(
            f"判定总数（{perfect + great + good + miss}）必须等于谱面音符数（{total_notes}）"
        )

    hit_notes = perfect + great + good
    if max_combo > hit_notes:
        raise ValueError(
            f"最大连击（{max_combo}）不能超过命中音符数（{hit_notes}）"
        )

    full_combo = miss == 0 and max_combo == total_notes and total_notes > 0
    all_perfect = perfect == total_notes and full_combo

    base_score = perfect * 300 + great * 200 + good * 100
    combo_bonus = max_combo * 25
    fc_bonus = 500 if full_combo else 0
    ap_bonus = 500 if all_perfect else 0
    total_score = base_score + combo_bonus + fc_bonus + ap_bonus

    if total_notes > 0:
        accuracy = round(
            ((perfect * 1.0 + great * 0.75 + good * 0.40) / total_notes) * 100.0, 2
        )
    else:
        accuracy = 0.0

    if accuracy >= 98.0 and miss == 0:
        grade = "S+"
    elif accuracy >= 93.0:
        grade = "S"
    elif accuracy >= 85.0:
        grade = "A"
    elif accuracy >= 72.0:
        grade = "B"
    else:
        grade = "C"

    return {
        "perfect": perfect,
        "great": great,
        "good": good,
        "miss": miss,
        "max_combo": max_combo,
        "total_notes": total_notes,
        "score": total_score,
        "accuracy": accuracy,
        "grade": grade,
        "full_combo": full_combo,
        "all_perfect": all_perfect,
    }


def _simulate_run_counts(
    total_notes: int, weights: tuple[float, float, float, float], rng: random.Random
) -> tuple[int, int, int, int, int]:
    perfect = 0
    great = 0
    good = 0
    miss = 0
    combo = 0
    max_combo = 0
    outcomes = ("perfect", "great", "good", "miss")
    for _ in range(total_notes):
        pick = rng.choices(outcomes, weights=weights, k=1)[0]
        if pick == "perfect":
            perfect += 1
            combo += 1
        elif pick == "great":
            great += 1
            combo += 1
        elif pick == "good":
            good += 1
            combo += 1
        else:
            miss += 1
            combo = 0
        if combo > max_combo:
            max_combo = combo
    return perfect, great, good, miss, max_combo


class StarlightRhythmGame:
    """星轨节拍 (Zero-Latency Client-Judged 4-Lane Rhythm) Duel & Solo Engine."""

    game_type: str = "starlight_rhythm"

    def __init__(
        self,
        mode: str = "duel",
        track_id: str | None = None,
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

        chosen_track = (
            DEFAULT_TRACK_ID if track_id is None else str(track_id).strip().lower()
        )
        if chosen_track not in TRACKS_BY_ID:
            raise ValueError(
                f"未知星轨曲目：{chosen_track}（可选：star_waltz、nebula_pulse、nova_sprint）"
            )

        self.mode: RhythmMode = "duel" if norm_mode == "duel" else "solo"
        self.difficulty: RhythmDifficulty = norm_diff  # type: ignore[assignment]
        self.seed: int = (
            int(seed) & 0x7FFFFFFF if _is_strict_int(seed) else secrets.randbits(31)
        )
        self._rng = random.Random(self.seed)
        self._bot_rng = random.Random(self.seed ^ 0x3D6A9C5B)

        self.track_id: str = chosen_track
        self.track: dict[str, Any] = build_track_chart(
            self.track_id, self.difficulty, self.seed
        )

        self.phase: RhythmPhase = "ready"
        self.human_result: dict[str, Any] | None = None
        self.bot_result: dict[str, Any] | None = None

        self.turn: RhythmTurn = "human"
        self.finished: bool = False
        self.winner: RhythmWinner = None
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None

        mode_cn = "1v1 同谱面竞速" if self.mode == "duel" else "单人打歌挑战"
        self.status_text: str = (
            f"星轨节拍 {mode_cn}就绪！当前曲目《{self.track['title']}》"
            f"（{self.track['bpm']} BPM · {self.track['note_count']} 音符），"
            "可切换曲目或直接开始演奏！"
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

    def _apply_select_track(self, data: Mapping[str, Any]) -> dict[str, Any]:
        if self.phase != "ready":
            raise ValueError("演奏已提交，无法再切换曲目")
        new_id = str(data.get("track_id") or "").strip().lower()
        if new_id not in TRACKS_BY_ID:
            raise ValueError(
                f"未知星轨曲目：{new_id}（可选：star_waltz、nebula_pulse、nova_sprint）"
            )
        self.track_id = new_id
        self.track = build_track_chart(self.track_id, self.difficulty, self.seed)
        self.status_text = (
            f"已切换曲目为《{self.track['title']}》"
            f"（{self.track['bpm']} BPM · {self.track['note_count']} 音符），准备就绪！"
        )
        self.last_fx = {"type": "select_track", "track_id": self.track_id}
        self._record_event(self.status_text)
        return {
            "ok": True,
            "action": "select_track",
            "track_id": self.track_id,
            "note_count": self.track["note_count"],
            "seq": self.seq,
        }

    def _finalize_human_run(
        self,
        *,
        action_name: str,
        perfect: int,
        great: int,
        good: int,
        miss: int,
        max_combo: int,
    ) -> dict[str, Any]:
        if self.phase != "ready" or self.turn != "human":
            raise ValueError("当前阶段无法提交演奏成绩")

        total_notes = int(self.track["note_count"])
        result = score_rhythm_run(
            perfect=perfect,
            great=great,
            good=good,
            miss=miss,
            max_combo=max_combo,
            total_notes=total_notes,
        )
        self.human_result = result
        self.move_count += 1

        fc_tag = " [ALL PERFECT!]" if result["all_perfect"] else (" [FULL COMBO!]" if result["full_combo"] else "")

        if self.mode == "solo":
            self.phase = "finished"
            self.finished = True
            passed = result["accuracy"] >= 72.0
            self.winner = "human" if passed else "bot"
            verdict = "星轨演艺通关！" if passed else "准度未达 B 级，再接再厉！"
            self.status_text = (
                f"《{self.track['title']}》演奏完成：{result['score']} 分 · "
                f"{result['accuracy']:.2f}% · 评级 {result['grade']}{fc_tag} —— {verdict}"
            )
            self.last_fx = {
                "type": "solo_finish",
                "result": dict(result),
                "winner": self.winner,
            }
        else:
            self.phase = "bot_turn"
            self.turn = "bot"
            self.status_text = (
                f"你完成了《{self.track['title']}》：{result['score']} 分 · "
                f"{result['accuracy']:.2f}% · 评级 {result['grade']}{fc_tag}，"
                "等待星穹对手挑战同一谱面……"
            )
            self.last_fx = {
                "type": "human_submit",
                "result": dict(result),
            }

        self._record_event(self.status_text)
        return {
            "ok": True,
            "action": action_name,
            "human_result": dict(result),
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "seq": self.seq,
        }

    def apply_action(
        self, action: str, payload: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已经结束")
        data: Mapping[str, Any] = payload if isinstance(payload, Mapping) else {}
        act = str(action or "").strip().lower()

        if act == "resign":
            return self.resign("human")

        if act == "select_track":
            return self._apply_select_track(data)

        if act == "submit_run":
            for key in ("perfect", "great", "good", "miss", "max_combo"):
                if key not in data:
                    raise ValueError(f"缺少演奏成绩字段：{key}")
            return self._finalize_human_run(
                action_name="submit_run",
                perfect=data["perfect"],  # type: ignore[arg-type]
                great=data["great"],  # type: ignore[arg-type]
                good=data["good"],  # type: ignore[arg-type]
                miss=data["miss"],  # type: ignore[arg-type]
                max_combo=data["max_combo"],  # type: ignore[arg-type]
            )

        if act == "auto_play":
            total_notes = int(self.track["note_count"])
            p, gr, gd, m, mc = _simulate_run_counts(
                total_notes, (0.70, 0.19, 0.08, 0.03), self._rng
            )
            return self._finalize_human_run(
                action_name="auto_play",
                perfect=p,
                great=gr,
                good=gd,
                miss=m,
                max_combo=mc,
            )

        raise ValueError(f"不支持的星轨节拍操作：{act}")

    def apply_human_action(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("无效的操作请求")
        return self.apply_action(str(payload.get("action", "")), payload)

    def step_bot(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if (
            self.finished
            or self.mode != "duel"
            or self.turn != "bot"
            or self.phase != "bot_turn"
        ):
            return None
        level = self.difficulty if difficulty is None else str(difficulty).strip().lower()
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        weights_map: dict[str, tuple[float, float, float, float]] = {
            "easy": (0.48, 0.30, 0.14, 0.08),
            "normal": (0.68, 0.21, 0.08, 0.03),
            "hard": (0.84, 0.12, 0.03, 0.01),
        }
        total_notes = int(self.track["note_count"])
        p, gr, gd, m, mc = _simulate_run_counts(
            total_notes, weights_map[level], self._bot_rng
        )
        bot_res = score_rhythm_run(
            perfect=p,
            great=gr,
            good=gd,
            miss=m,
            max_combo=mc,
            total_notes=total_notes,
        )
        self.bot_result = bot_res
        self.move_count += 1
        self.phase = "finished"
        self.finished = True

        h_res = self.human_result or {}
        h_score = int(h_res.get("score", 0))
        b_score = int(bot_res["score"])
        h_acc = float(h_res.get("accuracy", 0.0))
        b_acc = float(bot_res["accuracy"])
        h_perf = int(h_res.get("perfect", 0))
        b_perf = int(bot_res["perfect"])

        if (h_score, h_acc, h_perf) > (b_score, b_acc, b_perf):
            self.winner = "human"
            verdict = "你以更出色的音律掌控赢得星轨对决！"
        elif (b_score, b_acc, b_perf) > (h_score, h_acc, h_perf):
            self.winner = "bot"
            verdict = "星穹对手以更高分数赢得对决！"
        else:
            self.winner = "draw"
            verdict = "双方得分与准度完全一致，平局！"

        self.status_text = (
            f"同谱面结算完成！你 {h_score} 分（{h_res.get('grade', 'C')}）"
            f" vs 对手 {b_score} 分（{bot_res['grade']}，{b_acc:.2f}%），{verdict}"
        )
        self.last_fx = {
            "type": "duel_finish",
            "human_result": dict(h_res),
            "bot_result": dict(bot_res),
            "winner": self.winner,
        }
        self._record_event(self.status_text)
        return {
            "ok": True,
            "action": "bot_run",
            "actor": "bot",
            "bot_result": dict(bot_res),
            "finished": True,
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
        self.phase = "finished"
        self.finished = True
        if norm_side == "human":
            self.winner = "bot"
            self.status_text = "你选择退出本次星轨节拍演出。"
        else:
            self.winner = "human"
            self.status_text = "星穹对手弃演，你赢得本局星轨节拍！"
        self.last_fx = {"type": "resign", "actor": norm_side}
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
        track_copy = dict(self.track)
        track_copy["notes"] = [dict(n) for n in self.track["notes"]]
        track_copy["windows_ms"] = dict(self.track["windows_ms"])
        track_copy["lane_keys"] = list(self.track["lane_keys"])
        track_copy["tracks_catalog"] = [dict(c) for c in self.track["tracks_catalog"]]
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
            "phase": self.phase,
            "track": track_copy,
            "human_result": dict(self.human_result) if self.human_result is not None else None,
            "bot_result": dict(self.bot_result) if self.bot_result is not None else None,
            "seed": self.seed,
        }
