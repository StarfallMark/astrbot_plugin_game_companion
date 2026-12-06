from __future__ import annotations

import random
import secrets
from collections.abc import Mapping
from typing import Any, Literal

EchoMode = Literal["duel", "coop"]
EchoDifficulty = Literal["easy", "normal", "hard"]
EchoTurn = Literal["human", "bot"]
EchoWinner = Literal["human", "bot", "draw"] | None

VALID_MODES: frozenset[str] = frozenset({"duel", "coop"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

NOTES_META: tuple[dict[str, Any], ...] = (
    {"index": 0, "pitch": "C4", "freq": 261.63, "label": "天枢", "color": "#f59e0b"},
    {"index": 1, "pitch": "D4", "freq": 293.66, "label": "天璇", "color": "#fb7185"},
    {"index": 2, "pitch": "E4", "freq": 329.63, "label": "天玑", "color": "#a78bfa"},
    {"index": 3, "pitch": "G4", "freq": 392.00, "label": "天权", "color": "#38bdf8"},
    {"index": 4, "pitch": "A4", "freq": 440.00, "label": "玉衡", "color": "#34d399"},
    {"index": 5, "pitch": "C5", "freq": 523.25, "label": "开阳", "color": "#facc15"},
    {"index": 6, "pitch": "D5", "freq": 587.33, "label": "摇光", "color": "#f472b6"},
    {"index": 7, "pitch": "E5", "freq": 659.25, "label": "北极", "color": "#60a5fa"},
)

NOTE_COUNT = len(NOTES_META)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _note_label(idx: int) -> str:
    if 0 <= idx < NOTE_COUNT:
        meta = NOTES_META[idx]
        return f"{meta['label']}({meta['pitch']})"
    return str(idx)


class StarlightEchoGame:
    """星盘回响 (Starlight Pentatonic Memory Echo) Duel & Co-op Engine."""

    game_type: str = "starlight_echo"

    def __init__(
        self,
        mode: str = "duel",
        difficulty: str = "normal",
        target_length: int = 10,
        *,
        seed: int | None = None,
    ) -> None:
        norm_mode = mode.strip().lower() if isinstance(mode, str) else "duel"
        if norm_mode not in VALID_MODES:
            raise ValueError("模式必须是 duel 或 coop")
        norm_diff = difficulty.strip().lower() if isinstance(difficulty, str) else "normal"
        if norm_diff not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if not _is_strict_int(target_length) or target_length < 4 or target_length > 32:
            raise ValueError("目标旋律长度必须是 4 到 32 的整数")

        self.mode: EchoMode = "duel" if norm_mode == "duel" else "coop"
        self.difficulty: EchoDifficulty = norm_diff  # type: ignore[assignment]
        self.target_length: int = int(target_length)
        self.max_duel_length: int = max(self.target_length + 6, 16)

        self.seed: int = (
            int(seed) & 0x7FFFFFFF if _is_strict_int(seed) else secrets.randbits(31)
        )
        self._rng = random.Random(self.seed)

        # Generate a pleasant 2-note pentatonic seed phrase
        first_note = self._rng.randint(0, NOTE_COUNT - 1)
        second_choices = [n for n in range(NOTE_COUNT) if n != first_note and abs(n - first_note) <= 3]
        second_note = self._rng.choice(second_choices)
        self.sequence: list[int] = [first_note, second_note]

        self.round: int = 1
        self.max_lives: int = 1 if self.mode == "duel" else 2
        self.lives_left: int = self.max_lives
        self.human_score: int = 0
        self.bot_score: int = 0
        self.last_actor: str = "bot"
        self.last_mistake: dict[str, Any] | None = None
        self.replay_nonce: int = 1

        self.turn: EchoTurn = "human"
        self.finished: bool = False
        self.winner: EchoWinner = None
        self.move_count: int = 0
        self.seq: int = 0
        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None

        seed_desc = " → ".join(_note_label(n) for n in self.sequence)
        if self.mode == "duel":
            self.status_text: str = (
                f"星盘回响 1v1 记忆对决开局！星盘奏响起始乐句【{seed_desc}】，"
                "请完整复现旋律（可额外追加 1 个新星音考验对手）！"
            )
        else:
            self.status_text = (
                f"星盘回响双星协奏开局（目标 {self.target_length} 音，共 {self.max_lives} 次容错）！"
                f"起始乐句【{seed_desc}】，请复现并延续星穹旋律！"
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

    def _pick_musical_note(self) -> int:
        if not self.sequence:
            return self._rng.randint(0, NOTE_COUNT - 1)
        last = self.sequence[-1]
        weights: list[float] = []
        for n in range(NOTE_COUNT):
            dist = abs(n - last)
            if dist == 0:
                weights.append(1.2)
            elif dist in (1, 2):
                weights.append(4.2)
            elif dist == 3:
                weights.append(2.8)
            else:
                weights.append(1.4)
        return self._rng.choices(range(NOTE_COUNT), weights=weights, k=1)[0]

    def _apply_play_sequence(self, notes: list[int]) -> dict[str, Any]:
        if self.turn != "human":
            raise ValueError("现在还没有轮到你演奏星盘")
        if not notes:
            raise ValueError("演奏音符序列不能为空")
        if len(notes) > len(self.sequence) + 1:
            raise ValueError(
                f"最多提交 {len(self.sequence) + 1} 个音符（复现原旋律 + 最多追加 1 音）"
            )

        for n in notes:
            if not _is_strict_int(n) or not (0 <= n < NOTE_COUNT):
                raise ValueError(f"音符编号必须是 0 到 {NOTE_COUNT - 1} 的整数")

        self.move_count += 1
        expected_len = len(self.sequence)
        mismatch_idx: int | None = None
        for idx in range(min(len(notes), expected_len)):
            if notes[idx] != self.sequence[idx]:
                mismatch_idx = idx
                break

        if mismatch_idx is None and len(notes) < expected_len:
            mismatch_idx = len(notes)

        if mismatch_idx is not None:
            expected_note = self.sequence[mismatch_idx]
            actual_note = notes[mismatch_idx] if mismatch_idx < len(notes) else None
            self.last_actor = "human"
            self.last_mistake = {
                "actor": "human",
                "index": mismatch_idx,
                "expected": expected_note,
                "actual": actual_note,
            }
            self.lives_left = max(0, self.lives_left - 1)
            if self.lives_left <= 0:
                self.finished = True
                self.winner = "bot"
                exp_lbl = _note_label(expected_note)
                act_lbl = _note_label(actual_note) if actual_note is not None else "漏弹"
                if self.mode == "duel":
                    self.status_text = (
                        f"第 {mismatch_idx + 1} 音出现偏差（应为{exp_lbl}，实为{act_lbl}），"
                        f"你在 {expected_len} 音旋律处失误，星穹对手获胜！"
                    )
                else:
                    self.status_text = (
                        f"第 {mismatch_idx + 1} 音失误（应为{exp_lbl}，实为{act_lbl}），"
                        f"协奏容错耗尽，最终达成 {expected_len}/{self.target_length} 音。"
                    )
                self.last_fx = {
                    "type": "mistake_finish",
                    "actor": "human",
                    "mistake": dict(self.last_mistake),
                }
            else:
                # Co-op still has a life left — keep sequence and let human retry!
                self.replay_nonce += 1
                self.status_text = (
                    f"第 {mismatch_idx + 1} 音稍有偏差（应为{_note_label(expected_note)}），"
                    f"剩余 {self.lives_left} 次容错，重新聆听后再试一次！"
                )
                self.last_fx = {
                    "type": "mistake_retry",
                    "actor": "human",
                    "mistake": dict(self.last_mistake),
                }
            self._record_event(self.status_text)
            return {
                "ok": True,
                "action": "play_sequence",
                "matched": False,
                "extended": False,
                "mistake": dict(self.last_mistake),
                "lives_left": self.lives_left,
                "sequence_length": len(self.sequence),
                "finished": self.finished,
                "winner": self.winner,
                "seq": self.seq,
            }

        # Exact prefix match!
        extended = len(notes) == expected_len + 1
        appended_note = notes[-1] if extended else None
        if appended_note is not None:
            self.sequence.append(appended_note)

        gain = expected_len * 15 + (25 if extended else 0)
        self.human_score += gain
        self.last_actor = "human"
        self.last_mistake = None

        if self.mode == "coop" and len(self.sequence) >= self.target_length:
            self.finished = True
            self.winner = "human"
            self.status_text = (
                f"完美奏响全部 {len(self.sequence)} 音星穹乐章（+{gain} 分），双星协奏通关！"
            )
            self.last_fx = {
                "type": "victory",
                "actor": "human",
                "sequence": list(self.sequence),
            }
            self._record_event(self.status_text)
        elif self.mode == "duel" and len(self.sequence) >= self.max_duel_length:
            self.finished = True
            if self.human_score > self.bot_score:
                self.winner = "human"
                verdict = "你以更高演奏分夺得星盘大师桂冠！"
            elif self.bot_score > self.human_score:
                self.winner = "bot"
                verdict = "星穹对手以更高演奏分险胜！"
            else:
                self.winner = "draw"
                verdict = "双方完成终极长乐章，平分秋色！"
            self.status_text = (
                f"乐章达到 {len(self.sequence)} 音巅峰（你 {self.human_score} 分 vs 对手 {self.bot_score} 分），{verdict}"
            )
            self.last_fx = {
                "type": "duel_cap_finish",
                "winner": self.winner,
                "sequence": list(self.sequence),
            }
            self._record_event(self.status_text)
        else:
            self.turn = "bot"
            self.round += 1
            if appended_note is not None:
                self.status_text = (
                    f"完美复现并追加【{_note_label(appended_note)}】（+{gain} 分，"
                    f"旋律达 {len(self.sequence)} 音），等待星盘回响……"
                )
            else:
                self.status_text = (
                    f"完美复现 {expected_len} 音旋律（+{gain} 分），轮到星盘接奏……"
                )
            self.last_fx = {
                "type": "human_echo",
                "actor": "human",
                "extended": extended,
                "appended_note": appended_note,
                "score_gain": gain,
            }
            self._record_event(self.status_text)

        return {
            "ok": True,
            "action": "play_sequence",
            "matched": True,
            "extended": extended,
            "appended_note": appended_note,
            "score_gain": gain,
            "sequence_length": len(self.sequence),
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

        if act in ("pass_preview", "replay_hint"):
            self.replay_nonce += 1
            self.status_text = f"重播当前 {len(self.sequence)} 音星穹旋律，仔细聆听星盘光芒！"
            self.last_fx = {
                "type": "replay_preview",
                "sequence": list(self.sequence),
                "replay_nonce": self.replay_nonce,
            }
            self._record_event(self.status_text)
            return {
                "ok": True,
                "action": act,
                "sequence": list(self.sequence),
                "replay_nonce": self.replay_nonce,
                "seq": self.seq,
            }

        if act == "append_note":
            raw_note = data.get("note")
            if not _is_strict_int(raw_note) or not (0 <= int(raw_note) < NOTE_COUNT):
                raise ValueError(f"追加音符必须是 0 到 {NOTE_COUNT - 1} 的整数")
            return self._apply_play_sequence(list(self.sequence) + [int(raw_note)])

        if act == "play_sequence":
            raw_notes = data.get("notes")
            if not isinstance(raw_notes, list):
                raise ValueError("notes 必须是音符编号列表")
            return self._apply_play_sequence(list(raw_notes))

        raise ValueError(f"不支持的星盘回响操作：{act}")

    def apply_human_action(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise ValueError("无效的操作请求")
        return self.apply_action(str(payload.get("action", "")), payload)

    def _bot_slip_probability(self, seq_len: int, level: str) -> float:
        if self.mode == "coop":
            return 0.0
        if level == "easy":
            if seq_len <= 5:
                return 0.0
            return min(0.85, 0.14 * (seq_len - 5))
        if level == "normal":
            if seq_len <= 8:
                return 0.0
            return min(0.80, 0.14 + 0.12 * (seq_len - 9))
        # hard
        if seq_len <= 10:
            return 0.0
        return min(0.65, 0.08 + 0.10 * (seq_len - 11))

    def step_bot(self, difficulty: str | None = None) -> dict[str, Any] | None:
        if self.finished or self.turn != "bot":
            return None
        level = self.difficulty if difficulty is None else str(difficulty).strip().lower()
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        prev_len = len(self.sequence)
        slip_prob = self._bot_slip_probability(prev_len, level)
        self.move_count += 1
        self.last_actor = "bot"

        if slip_prob > 0.0 and self._rng.random() < slip_prob:
            # Bot slips on a late note in Duel!
            mistake_idx = max(0, prev_len - self._rng.randint(1, min(3, prev_len)))
            expected = self.sequence[mistake_idx]
            wrong_choices = [n for n in range(NOTE_COUNT) if n != expected]
            actual = self._rng.choice(wrong_choices)
            self.last_mistake = {
                "actor": "bot",
                "index": mistake_idx,
                "expected": expected,
                "actual": actual,
            }
            self.finished = True
            self.winner = "human"
            self.status_text = (
                f"星穹对手在复现第 {mistake_idx + 1} 音时拨错弦"
                f"（应为{_note_label(expected)}，误弹{_note_label(actual)}），你赢得记忆对决！"
            )
            self.last_fx = {
                "type": "bot_mistake",
                "actor": "bot",
                "mistake": dict(self.last_mistake),
            }
            self._record_event(self.status_text)
            return {
                "ok": True,
                "action": "play_sequence",
                "actor": "bot",
                "matched": False,
                "mistake": dict(self.last_mistake),
                "finished": True,
                "winner": self.winner,
                "seq": self.seq,
            }

        new_note = self._pick_musical_note()
        self.sequence.append(new_note)
        gain = prev_len * 15 + 20
        self.bot_score += gain
        self.last_mistake = None
        self.replay_nonce += 1

        if self.mode == "coop" and len(self.sequence) >= self.target_length:
            self.finished = True
            self.winner = "human"
            self.status_text = (
                f"星穹搭档奏响收尾星音【{_note_label(new_note)}】，"
                f"共同完成 {len(self.sequence)} 音星穹协奏，挑战通关！"
            )
            self.last_fx = {
                "type": "victory",
                "actor": "bot",
                "appended_note": new_note,
                "sequence": list(self.sequence),
            }
        elif self.mode == "duel" and len(self.sequence) >= self.max_duel_length:
            self.finished = True
            if self.human_score > self.bot_score:
                self.winner = "human"
                verdict = "你以更高演奏分险胜！"
            elif self.bot_score > self.human_score:
                self.winner = "bot"
                verdict = "星穹对手以更高演奏分获胜！"
            else:
                self.winner = "draw"
                verdict = "双方势均力敌，平局！"
            self.status_text = (
                f"旋律已达极限长度 {len(self.sequence)} 音（你 {self.human_score} 分 vs "
                f"对手 {self.bot_score} 分），{verdict}"
            )
            self.last_fx = {
                "type": "duel_cap_finish",
                "winner": self.winner,
                "sequence": list(self.sequence),
            }
        else:
            self.turn = "human"
            self.round += 1
            actor_label = "星穹搭档" if self.mode == "coop" else "星穹对手"
            self.status_text = (
                f"{actor_label}准确复现并新添【{_note_label(new_note)}】"
                f"（当前共 {len(self.sequence)} 音），轮到你接力演奏！"
            )
            self.last_fx = {
                "type": "bot_echo",
                "actor": "bot",
                "appended_note": new_note,
                "sequence": list(self.sequence),
                "replay_nonce": self.replay_nonce,
            }

        self._record_event(self.status_text)
        return {
            "ok": True,
            "action": "play_sequence",
            "actor": "bot",
            "matched": True,
            "appended_note": new_note,
            "sequence_length": len(self.sequence),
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
        self.finished = True
        if norm_side == "human":
            self.winner = "bot"
            self.status_text = "你选择认输，本局星盘回响结束。"
        else:
            self.winner = "human"
            self.status_text = "星穹对手认输，你赢得星盘回响！"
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
            "notes_meta": [dict(n) for n in NOTES_META],
            "sequence": list(self.sequence),
            "round": self.round,
            "target_length": self.target_length,
            "max_duel_length": self.max_duel_length,
            "lives_left": self.lives_left,
            "max_lives": self.max_lives,
            "human_score": self.human_score,
            "bot_score": self.bot_score,
            "last_actor": self.last_actor,
            "last_mistake": dict(self.last_mistake) if self.last_mistake is not None else None,
            "replay_nonce": self.replay_nonce,
        }
