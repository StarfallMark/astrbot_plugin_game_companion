from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

WerewolfRole = Literal["werewolf", "seer", "witch", "hunter", "villager"]
WerewolfFaction = Literal["wolves", "good"]
WerewolfPhase = Literal[
    "night_act",
    "night_witch",
    "hunter_shoot",
    "day_speak",
    "day_vote",
    "finished",
]
AiSpeechMode = Literal["llm", "rule"]

ROLE_META: dict[WerewolfRole, dict[str, str]] = {
    "werewolf": {
        "label": "狼人",
        "faction": "wolves",
        "desc": "夜晚潜伏狩猎，与狼同伴共谋击杀好人，白天伪装身份误导公投。",
    },
    "seer": {
        "label": "预言家",
        "faction": "good",
        "desc": "每夜可查验一名存活玩家的阵营（好人/狼人），引领好人找出暗影。",
    },
    "witch": {
        "label": "女巫",
        "faction": "good",
        "desc": "拥有解药与毒药各一瓶，每夜至多使用一瓶，守护生者或毒杀暗狼。",
    },
    "hunter": {
        "label": "猎人",
        "faction": "good",
        "desc": "被狼人袭击或白天放逐出局时可开枪带走一名存活玩家（被毒杀无法开枪）。",
    },
    "villager": {
        "label": "村民",
        "faction": "good",
        "desc": "虽无夜晚技能，却拥有敏锐推理与关键一票，守护月影村庄。",
    },
}

ROLE_ORDER: tuple[WerewolfRole, ...] = (
    "werewolf",
    "seer",
    "witch",
    "hunter",
    "villager",
)

AI_ARCHETYPES: tuple[str, ...] = ("逻辑派", "直觉派", "谨慎派", "活跃派", "观察派")

MAX_SPEECHES_PER_ROUND = 3
MAX_SPEECH_CHARS = 180
MAX_WOLF_CHAT_CHARS = 140


def _parse_visitor_number(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _clean_text(value: Any, *, max_len: int) -> str:
    cleaned = " ".join(str(value or "").strip().split())
    return cleaned[:max_len]


def _roles_for_count(count: int) -> list[WerewolfRole]:
    if count == 6:
        return ["werewolf", "werewolf", "seer", "witch", "villager", "villager"]
    if count == 7:
        return [
            "werewolf",
            "werewolf",
            "seer",
            "witch",
            "villager",
            "villager",
            "villager",
        ]
    if count == 8:
        return [
            "werewolf",
            "werewolf",
            "seer",
            "witch",
            "hunter",
            "villager",
            "villager",
            "villager",
        ]
    if count == 9:
        return [
            "werewolf",
            "werewolf",
            "werewolf",
            "seer",
            "witch",
            "hunter",
            "villager",
            "villager",
            "villager",
        ]
    raise ValueError("月影狼人杀需要 6 至 9 名玩家")


@dataclass(slots=True)
class WerewolfSeat:
    seat_id: str
    seat_number: int
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str
    archetype: str
    role: WerewolfRole
    alive: bool = True
    death_round: int = 0
    death_cause: str = ""  # "wolf" | "poison" | "exile" | "hunter" | ""
    public_death_reason: str = ""  # "night" | "exile" | "hunter" | ""

    @property
    def faction(self) -> WerewolfFaction:
        return "wolves" if self.role == "werewolf" else "good"

    @property
    def role_label(self) -> str:
        return ROLE_META[self.role]["label"]


@dataclass(slots=True)
class WerewolfGame:
    """Authoritative 《月影狼人杀》 backend engine with strict per-viewer secret isolation."""

    players: list[dict[str, Any]]
    preset: str = "6p_fast"
    ai_speech_mode: AiSpeechMode = "llm"
    witch_night1_self_save: bool = True
    auto_step_ai: bool = True
    seed: int | None = None

    seats: list[WerewolfSeat] = field(default_factory=list, init=False)
    phase: WerewolfPhase = field(default="night_act", init=False)
    round: int = field(default=1, init=False)
    seq: int = field(default=0, init=False)
    finished: bool = field(default=False, init=False)
    winner: str = field(default="", init=False)
    winner_label: str = field(default="", init=False)
    summary: str = field(default="", init=False)

    events: list[dict[str, Any]] = field(default_factory=list, init=False)
    last_fx: dict[str, Any] | None = field(default=None, init=False)
    _fx_seq: int = field(default=0, init=False, repr=False)
    _rng: random.Random = field(init=False, repr=False)

    # Role & night private state (NEVER leaked in public snapshots!)
    _antidote_available: bool = field(default=True, init=False, repr=False)
    _poison_available: bool = field(default=True, init=False, repr=False)
    _wolf_votes: dict[str, str] = field(default_factory=dict, init=False, repr=False)
    _wolf_human_submitted: set[str] = field(default_factory=set, init=False, repr=False)
    _last_wolf_voter: str = field(default="", init=False, repr=False)
    _wolf_chat: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )
    _seer_checked_tonight: bool = field(default=False, init=False, repr=False)
    _seer_checks: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )
    _pending_wolf_target: str | None = field(default=None, init=False, repr=False)
    _pending_witch_saved: bool = field(default=False, init=False, repr=False)
    _pending_poison_target: str | None = field(default=None, init=False, repr=False)
    _witch_log: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )
    _witch_trusted: set[str] = field(default_factory=set, init=False, repr=False)
    _night_truth_log: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )

    # Hunter state
    _pending_hunter_seat_id: str | None = field(default=None, init=False, repr=False)
    _hunter_return_phase: Literal["day_speak", "night_act"] = field(
        default="day_speak", init=False, repr=False
    )

    # Day discussion & voting state
    _dawn_report: dict[str, Any] | None = field(default=None, init=False, repr=False)
    _speeches_this_round: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )
    _speech_history: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )
    _speech_counts: dict[str, int] = field(default_factory=dict, init=False, repr=False)
    _ai_spoken_this_round: set[str] = field(default_factory=set, init=False, repr=False)
    _ready_to_vote: set[str] = field(default_factory=set, init=False, repr=False)
    _day_votes: dict[str, str] = field(default_factory=dict, init=False, repr=False)
    _last_vote_tally: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )
    _last_vote_counts: dict[str, int] = field(
        default_factory=dict, init=False, repr=False
    )
    _vote_history: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )
    # Publicly claimed seer info (only populated when an AI seer or player speaks)
    _public_seer_suspects: dict[str, float] = field(
        default_factory=dict, init=False, repr=False
    )
    _public_seer_trusted: set[str] = field(default_factory=set, init=False, repr=False)
    _seat_suspicion: dict[str, float] = field(
        default_factory=dict, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.players, list) or not (6 <= len(self.players) <= 9):
            raise ValueError("月影狼人杀需要 6 至 9 名玩家")

        if self.ai_speech_mode not in {"llm", "rule"}:
            self.ai_speech_mode = "llm"

        seed_val = (
            int(self.seed) if self.seed is not None else secrets.randbits(64)
        )
        self._rng = random.Random(seed_val)

        roles = _roles_for_count(len(self.players))
        self._rng.shuffle(roles)

        seen_ids: set[str] = set()
        built: list[WerewolfSeat] = []
        for idx, raw in enumerate(self.players, start=1):
            if not isinstance(raw, dict):
                raise ValueError(f"第 {idx} 号玩家数据格式无效")
            seat_id = str(raw.get("seat_id") or "").strip()
            if not seat_id:
                raise ValueError(f"第 {idx} 号玩家缺少 seat_id")
            if seat_id in seen_ids:
                raise ValueError(f"存在重复的座位编号：{seat_id}")
            seen_ids.add(seat_id)
            name = _clean_text(raw.get("name") or seat_id, max_len=24) or seat_id
            is_ai = bool(raw.get("is_ai", False))
            visitor_num = (
                None if is_ai else _parse_visitor_number(raw.get("visitor_number"))
            )
            persona = _clean_text(raw.get("persona") or "", max_len=80)
            archetype = AI_ARCHETYPES[(idx - 1) % len(AI_ARCHETYPES)]
            built.append(
                WerewolfSeat(
                    seat_id=seat_id,
                    seat_number=idx,
                    visitor_number=visitor_num,
                    name=name,
                    is_ai=is_ai,
                    persona=persona,
                    archetype=archetype,
                    role=roles[idx - 1],
                )
            )
        self.seats = built

        if self.preset not in {"6p_fast", "9p_std"}:
            self.preset = "9p_std" if len(self.seats) >= 9 else "6p_fast"

        for seat in self.seats:
            self._seat_suspicion[seat.seat_id] = 0.0

        self._start_night(is_opening=True)
        if self.auto_step_ai and self._has_human_players():
            self._auto_advance_ai_phases()

    # ------------------------------------------------------------------
    # Shared contract helpers
    # ------------------------------------------------------------------

    def seat_id_for_visitor(self, visitor_number: int | None) -> str | None:
        seat = self._seat_by_visitor(visitor_number)
        return seat.seat_id if seat is not None else None

    def human_won(self, visitor_number: int | None = None) -> bool:
        if not self.finished or not self.winner:
            return False
        if visitor_number is not None:
            seat = self._seat_by_visitor(visitor_number)
            return seat is not None and seat.faction == self.winner
        return any(
            (not seat.is_ai) and seat.faction == self.winner for seat in self.seats
        )

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished or not self.winner:
            return []
        result: list[int] = []
        for seat in self.seats:
            if (
                not seat.is_ai
                and seat.visitor_number is not None
                and seat.faction == self.winner
                and seat.visitor_number not in result
            ):
                result.append(seat.visitor_number)
        return result

    # ------------------------------------------------------------------
    # Public game actions
    # ------------------------------------------------------------------

    def night_kill(self, seat_id: str, target_seat_id: str) -> dict[str, Any]:
        """Living werewolf submits tonight's hunting target."""
        self._require_active()
        if self.phase != "night_act":
            raise ValueError("当前不是狼人狩猎阶段")
        actor = self._require_living_seat(seat_id)
        if actor.role != "werewolf":
            raise ValueError("只有狼人可以在夜晚选择袭击目标")
        target = self._require_living_seat(target_seat_id)
        if target.role == "werewolf":
            raise ValueError("不能袭击自己的狼人同伴")

        self._wolf_votes[actor.seat_id] = target.seat_id
        self._last_wolf_voter = actor.seat_id
        if not actor.is_ai:
            self._wolf_human_submitted.add(actor.seat_id)
        self.seq += 1

        resolved = self._maybe_finish_night_act()
        return {
            "ok": True,
            "action": "night_kill",
            "seat_id": actor.seat_id,
            "target_seat_id": target.seat_id,
            "phase": self.phase,
            "night_act_resolved": resolved,
        }

    def wolf_chat(self, seat_id: str, text: str) -> dict[str, Any]:
        """Living werewolf sends a secret message visible ONLY to wolves."""
        self._require_active()
        if self.phase not in {"night_act", "night_witch"}:
            raise ValueError("仅可在夜晚阶段使用狼人密语")
        actor = self._require_living_seat(seat_id)
        if actor.role != "werewolf":
            raise ValueError("只有狼人可以使用狼人密语")
        cleaned = _clean_text(text, max_len=MAX_WOLF_CHAT_CHARS)
        if not cleaned:
            raise ValueError("密语内容不能为空")

        self.seq += 1
        msg = {
            "seq": self.seq,
            "round": self.round,
            "seat_id": actor.seat_id,
            "seat_number": actor.seat_number,
            "name": actor.name,
            "text": cleaned,
        }
        self._wolf_chat.append(msg)
        return dict(msg)

    def seer_check(self, seat_id: str, target_seat_id: str) -> dict[str, Any]:
        """Living seer inspects one living player's faction during night_act."""
        self._require_active()
        if self.phase != "night_act":
            raise ValueError("当前不是预言家查验阶段")
        actor = self._require_living_seat(seat_id)
        if actor.role != "seer":
            raise ValueError("只有预言家可以执行查验")
        if self._seer_checked_tonight:
            raise ValueError("你今晚已经完成查验")
        target = self._require_living_seat(target_seat_id)
        if target.seat_id == actor.seat_id:
            raise ValueError("预言家不能查验自己")

        result_faction: WerewolfFaction = target.faction
        result_label = "狼人" if result_faction == "wolves" else "好人"
        record = {
            "round": self.round,
            "target_seat_id": target.seat_id,
            "target_seat_number": target.seat_number,
            "target_name": target.name,
            "result": result_faction,
            "result_label": result_label,
        }
        self._seer_checks.append(record)
        self._seer_checked_tonight = True
        self.seq += 1

        resolved = self._maybe_finish_night_act()
        return {
            "ok": True,
            "action": "seer_check",
            "check": dict(record),
            "phase": self.phase,
            "night_act_resolved": resolved,
        }

    def witch_action(
        self,
        seat_id: str,
        action: Literal["save", "poison", "pass"],
        target_seat_id: str | None = None,
    ) -> dict[str, Any]:
        """Living witch uses antidote, poison, or passes during night_witch."""
        self._require_active()
        if self.phase != "night_witch":
            raise ValueError("当前不是女巫行动阶段")
        actor = self._require_living_seat(seat_id)
        if actor.role != "witch":
            raise ValueError("只有女巫可以调制药水")

        norm_action = str(action or "").strip().lower()
        if norm_action not in {"save", "poison", "pass"}:
            raise ValueError("女巫行动必须是 save、poison 或 pass")

        if norm_action == "save":
            if not self._antidote_available:
                raise ValueError("解药已经用尽")
            if self._pending_wolf_target is None:
                raise ValueError("今晚无人遇袭，无需使用解药")
            if self._pending_wolf_target == actor.seat_id and (
                self.round >= 2 or not self.witch_night1_self_save
            ):
                raise ValueError("第 2 夜起女巫无法使用解药自救")
            self._antidote_available = False
            self._pending_witch_saved = True
            self._witch_trusted.add(self._pending_wolf_target)
            victim = self._seat_by_id(self._pending_wolf_target)
            self._witch_log.append(
                {
                    "round": self.round,
                    "action": "save",
                    "target_seat_id": self._pending_wolf_target,
                    "target_name": victim.name if victim else self._pending_wolf_target,
                }
            )
        elif norm_action == "poison":
            if not self._poison_available:
                raise ValueError("毒药已经用尽")
            if not target_seat_id:
                raise ValueError("使用毒药必须指定一名存活目标")
            target = self._require_living_seat(target_seat_id)
            if target.seat_id == actor.seat_id:
                raise ValueError("女巫不能对自己使用毒药")
            self._poison_available = False
            self._pending_poison_target = target.seat_id
            self._witch_log.append(
                {
                    "round": self.round,
                    "action": "poison",
                    "target_seat_id": target.seat_id,
                    "target_name": target.name,
                }
            )
        else:
            self._witch_log.append(
                {
                    "round": self.round,
                    "action": "pass",
                    "target_seat_id": None,
                    "target_name": "",
                }
            )

        self.seq += 1
        self._resolve_dawn()
        return {
            "ok": True,
            "action": f"witch_{norm_action}",
            "phase": self.phase,
            "finished": self.finished,
        }

    def hunter_shoot(
        self, seat_id: str, target_seat_id: str | None = None
    ) -> dict[str, Any]:
        """Dying hunter fires a final shot at one living seat (or skips with None/'skip')."""
        self._require_active()
        if self.phase != "hunter_shoot":
            raise ValueError("当前不是猎人开枪阶段")
        if seat_id != self._pending_hunter_seat_id:
            raise ValueError("当前仅限出局的猎人决定开枪目标")
        hunter = self._require_seat(seat_id)

        norm_target = str(target_seat_id or "").strip()
        if not norm_target or norm_target.lower() in {"skip", "pass", "none"}:
            self._pending_hunter_seat_id = None
            self._emit_fx(
                "hunter_skip",
                hunter_seat_id=hunter.seat_id,
                hunter_name=hunter.name,
            )
            self._record_event(
                "hunter_skip",
                f"猎人「{hunter.name}」收起了猎枪，选择不带走任何人。",
                hunter_seat_id=hunter.seat_id,
            )
            self._after_hunter_resolved()
            return {
                "ok": True,
                "action": "hunter_skip",
                "phase": self.phase,
                "finished": self.finished,
            }

        target = self._require_living_seat(norm_target)
        target.alive = False
        target.death_round = self.round
        target.death_cause = "hunter"
        target.public_death_reason = "hunter"
        self._pending_hunter_seat_id = None

        self._emit_fx(
            "hunter_shoot",
            hunter_seat_id=hunter.seat_id,
            hunter_name=hunter.name,
            target_seat_id=target.seat_id,
            target_name=target.name,
        )
        self._record_event(
            "hunter_shoot",
            f"猎人「{hunter.name}」扣动扳机，临终带走了 {target.seat_number}号「{target.name}」！",
            hunter_seat_id=hunter.seat_id,
            target_seat_id=target.seat_id,
        )
        self._after_hunter_resolved()
        return {
            "ok": True,
            "action": "hunter_shoot",
            "target_seat_id": target.seat_id,
            "phase": self.phase,
            "finished": self.finished,
        }

    def speak(self, seat_id: str, text: str) -> dict[str, Any]:
        """Living player posts a daytime discussion speech."""
        self._require_active()
        if self.phase != "day_speak":
            raise ValueError("当前不是白天发言讨论阶段")
        actor = self._require_living_seat(seat_id)
        cleaned = _clean_text(text, max_len=MAX_SPEECH_CHARS)
        if not cleaned:
            raise ValueError("发言内容不能为空")
        count = self._speech_counts.get(actor.seat_id, 0)
        if not actor.is_ai and count >= MAX_SPEECHES_PER_ROUND:
            raise ValueError(f"本轮最多可发言 {MAX_SPEECHES_PER_ROUND} 次，请点击准备投票")

        entry = self._append_speech(actor, cleaned)
        self._observe_public_speech(actor, cleaned)
        self._emit_fx(
            "speech",
            seat_id=actor.seat_id,
            seat_number=actor.seat_number,
            name=actor.name,
        )
        return dict(entry)

    def ready_vote(self, seat_id: str) -> dict[str, Any]:
        """Living human signals readiness to enter voting."""
        self._require_active()
        if self.phase != "day_speak":
            raise ValueError("当前不在白天讨论阶段")
        actor = self._require_living_seat(seat_id)
        self._ready_to_vote.add(actor.seat_id)
        self.seq += 1

        living_humans = [s.seat_id for s in self.seats if s.alive and not s.is_ai]
        transitioned = False
        if not living_humans or all(sid in self._ready_to_vote for sid in living_humans):
            self._enter_day_vote()
            transitioned = True
        return {
            "ok": True,
            "action": "ready_vote",
            "seat_id": actor.seat_id,
            "transitioned": transitioned,
            "phase": self.phase,
        }

    end_speech = ready_vote

    def advance_to_vote(self, seat_id: str | None = None) -> dict[str, Any]:
        """Transition from day_speak into day_vote without deadlocking."""
        self._require_active()
        if self.phase != "day_speak":
            raise ValueError("当前不在白天讨论阶段")
        if seat_id is not None:
            seat = self._require_seat(seat_id)
            living_humans = [s for s in self.seats if s.alive and not s.is_ai]
            if living_humans and not seat.alive:
                raise ValueError("已出局玩家无法发起投票，请等待存活玩家操作")

        self._enter_day_vote()
        return {
            "ok": True,
            "action": "advance_to_vote",
            "phase": self.phase,
            "finished": self.finished,
        }

    start_vote = advance_to_vote

    def vote(self, seat_id: str, target_seat_id: str | None) -> dict[str, Any]:
        """Living player casts a daytime exile vote (or 'abstain' to 弃票)."""
        self._require_active()
        if self.phase != "day_vote":
            raise ValueError("当前不是白天放逐投票阶段")
        actor = self._require_living_seat(seat_id)
        if actor.seat_id in self._day_votes:
            raise ValueError("本轮投票你已经提交过了")

        raw_target = str(target_seat_id or "").strip()
        if not raw_target or raw_target.lower() in {"abstain", "skip", "pass", "none"}:
            normalized_target = "abstain"
        else:
            target = self._require_living_seat(raw_target)
            if target.seat_id == actor.seat_id:
                raise ValueError("不能投票放逐自己")
            normalized_target = target.seat_id

        self._day_votes[actor.seat_id] = normalized_target
        self.seq += 1

        resolved = self._maybe_resolve_day_vote()
        return {
            "ok": True,
            "action": "vote",
            "seat_id": actor.seat_id,
            "target_seat_id": normalized_target,
            "vote_resolved": resolved,
            "phase": self.phase,
            "finished": self.finished,
        }

    # ------------------------------------------------------------------
    # AI speech & step hooks (backend-only, NEVER leaked to snapshots)
    # ------------------------------------------------------------------

    def pending_ai_speeches(self) -> list[dict[str, Any]]:
        """Return context for living AI seats that have not spoken yet in day_speak."""
        if self.finished or self.phase != "day_speak":
            return []

        living_seats = [s for s in self.seats if s.alive]
        pending: list[dict[str, Any]] = []
        for seat in living_seats:
            if not seat.is_ai or seat.seat_id in self._ai_spoken_this_round:
                continue

            suspect = self._pick_ai_suspect(seat)
            item: dict[str, Any] = {
                "seat_id": seat.seat_id,
                "seat_number": seat.seat_number,
                "name": seat.name,
                "persona": seat.persona,
                "archetype": seat.archetype,
                "role": seat.role,
                "role_label": seat.role_label,
                "faction": seat.faction,
                "round": self.round,
                "dawn_report": dict(self._dawn_report) if self._dawn_report else None,
                "suggested_suspect_id": suspect.seat_id if suspect else None,
                "suggested_suspect_number": suspect.seat_number if suspect else None,
                "suggested_suspect_name": suspect.name if suspect else "",
                "known_allies": [],
                "seer_checks": [],
                "witch_saved_names": [],
                "witch_poisoned_names": [],
            }
            if seat.role == "werewolf":
                item["known_allies"] = [
                    {
                        "seat_id": s.seat_id,
                        "seat_number": s.seat_number,
                        "name": s.name,
                        "alive": s.alive,
                    }
                    for s in self.seats
                    if s.role == "werewolf" and s.seat_id != seat.seat_id
                ]
            elif seat.role == "seer":
                item["seer_checks"] = [dict(c) for c in self._seer_checks]
            elif seat.role == "witch":
                item["witch_saved_names"] = [
                    entry["target_name"]
                    for entry in self._witch_log
                    if entry["action"] == "save" and entry["target_name"]
                ]
                item["witch_poisoned_names"] = [
                    entry["target_name"]
                    for entry in self._witch_log
                    if entry["action"] == "poison" and entry["target_name"]
                ]
            pending.append(item)
        return pending

    def apply_ai_speeches(self, speeches: dict[str, str]) -> list[dict[str, Any]]:
        """Populate speeches for living AI seats during day_speak."""
        if self.finished or self.phase != "day_speak":
            return []
        added: list[dict[str, Any]] = []
        for seat in self.seats:
            if not seat.alive or not seat.is_ai:
                continue
            if seat.seat_id in self._ai_spoken_this_round:
                continue
            if seat.seat_id not in speeches:
                continue
            cleaned = _clean_text(speeches[seat.seat_id], max_len=MAX_SPEECH_CHARS)
            if not cleaned:
                continue
            entry = self._append_speech(seat, cleaned)
            self._ai_spoken_this_round.add(seat.seat_id)
            self._observe_public_speech(seat, cleaned)
            # If AI seer spoke, publish its latest check into AI public deduction memory
            if seat.role == "seer" and self._seer_checks:
                latest = self._seer_checks[-1]
                if latest["result"] == "wolves":
                    self._public_seer_suspects[latest["target_seat_id"]] = (
                        self._public_seer_suspects.get(latest["target_seat_id"], 0.0)
                        + 3.5
                    )
                else:
                    self._public_seer_trusted.add(latest["target_seat_id"])
            added.append(entry)

        if added:
            self._emit_fx(
                "ai_speeches",
                count=len(added),
                seat_ids=[item["seat_id"] for item in added],
            )
        return added

    def step_ai(self) -> list[dict[str, Any]]:
        """Advance any pending AI actions in the current phase (safe for all-AI simulations)."""
        if self.finished:
            return []
        events_before = len(self.events)

        if self.phase == "night_act":
            self._fill_ai_night_act()
            # If no living human needs to act in night_act, resolve it now.
            if self._all_night_act_humans_done():
                self._finish_night_act()
        elif self.phase == "night_witch":
            witch = self._living_role_seat("witch")
            if witch is None or witch.is_ai:
                self._resolve_ai_witch()
        elif self.phase == "hunter_shoot":
            hunter = (
                self._seat_by_id(self._pending_hunter_seat_id)
                if self._pending_hunter_seat_id
                else None
            )
            if hunter is not None and hunter.is_ai:
                self._resolve_ai_hunter(hunter)
        elif self.phase == "day_speak":
            living_humans = [s for s in self.seats if s.alive and not s.is_ai]
            if not living_humans:
                self._enter_day_vote()
        elif self.phase == "day_vote":
            if self._all_day_vote_humans_done():
                self._cast_ai_votes()
                self._resolve_day_vote()

        if self.auto_step_ai and self._has_human_players():
            self._auto_advance_ai_phases()

        return [dict(e) for e in self.events[events_before:]]

    # ------------------------------------------------------------------
    # Snapshot (STRICT ZERO-LEAKAGE!)
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        _ = viewer_is_player
        viewer = self._seat_by_visitor(viewer_number)
        viewer_seat_id = viewer.seat_id if viewer is not None else None
        viewer_is_wolf = viewer is not None and viewer.role == "werewolf"

        seats_out: list[dict[str, Any]] = []
        for seat in self.seats:
            reveal_role = (
                self.finished
                or (viewer is not None and seat.seat_id == viewer.seat_id)
                or (viewer_is_wolf and seat.role == "werewolf")
            )
            seats_out.append(
                {
                    "seat_id": seat.seat_id,
                    "seat_number": seat.seat_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "persona": seat.persona,
                    "alive": seat.alive,
                    "death_round": seat.death_round,
                    "death_reason": (
                        seat.death_cause
                        if self.finished
                        else seat.public_death_reason
                    ),
                    "role": seat.role if reveal_role else "hidden",
                    "role_label": seat.role_label if reveal_role else "未知",
                    "faction": seat.faction if reveal_role else "hidden",
                    "role_revealed": reveal_role,
                }
            )

        role_counts: dict[str, int] = {}
        for role_key in ROLE_ORDER:
            cnt = sum(1 for s in self.seats if s.role == role_key)
            if cnt:
                role_counts[role_key] = cnt

        living_ai_pending = (
            self.phase == "day_speak"
            and any(
                s.alive and s.is_ai and s.seat_id not in self._ai_spoken_this_round
                for s in self.seats
            )
        )

        my_intel = self._build_viewer_intel(viewer)

        out: dict[str, Any] = {
            "game_type": "werewolf",
            "preset": self.preset,
            "ai_speech_mode": self.ai_speech_mode,
            "phase": self.phase,
            "round": self.round,
            "seq": self.seq,
            "finished": self.finished,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "summary": self.summary,
            "viewer_seat_id": viewer_seat_id,
            "living_count": sum(1 for s in self.seats if s.alive),
            "total_count": len(self.seats),
            "role_counts": role_counts,
            "dawn_report": dict(self._dawn_report) if self._dawn_report else None,
            "speeches_this_round": [dict(s) for s in self._speeches_this_round],
            "speech_history": [dict(s) for s in self._speech_history[-40:]],
            "ready_vote_seat_ids": sorted(self._ready_to_vote),
            "ai_speeches_pending": living_ai_pending,
            "voted_seat_ids": sorted(self._day_votes.keys())
            if self.phase == "day_vote"
            else [],
            "last_vote_tally": [dict(v) for v in self._last_vote_tally],
            "last_vote_counts": dict(self._last_vote_counts),
            "pending_hunter_seat_id": (
                self._pending_hunter_seat_id
                if self.phase == "hunter_shoot"
                else None
            ),
            "seats": seats_out,
            "my_intel": my_intel,
            "events": [dict(e) for e in self.events[-50:]],
            "last_fx": dict(self.last_fx) if self.last_fx else None,
        }
        if self.finished:
            out["reveal_log"] = {
                "nights": [dict(n) for n in self._night_truth_log],
                "seer_checks": [dict(c) for c in self._seer_checks],
                "witch_log": [dict(w) for w in self._witch_log],
                "wolf_chat": [dict(m) for m in self._wolf_chat],
            }
        return out

    public_snapshot = snapshot

    # ------------------------------------------------------------------
    # Internal state transitions
    # ------------------------------------------------------------------

    def _build_viewer_intel(self, viewer: WerewolfSeat | None) -> dict[str, Any]:
        if viewer is None:
            return {}

        meta = ROLE_META[viewer.role]
        available_actions: list[str] = []
        valid_targets: list[str] = []

        if not self.finished:
            if self.phase == "night_act" and viewer.alive:
                if viewer.role == "werewolf":
                    available_actions.append("wolf_chat")
                    if viewer.seat_id not in self._wolf_human_submitted:
                        available_actions.append("night_kill")
                    valid_targets = [
                        s.seat_id
                        for s in self.seats
                        if s.alive and s.role != "werewolf"
                    ]
                elif viewer.role == "seer" and not self._seer_checked_tonight:
                    available_actions.append("seer_check")
                    valid_targets = [
                        s.seat_id
                        for s in self.seats
                        if s.alive and s.seat_id != viewer.seat_id
                    ]
            elif (
                self.phase == "night_witch"
                and viewer.alive
                and viewer.role == "witch"
            ):
                can_save = self._witch_can_save(viewer)
                can_poison = self._poison_available
                if can_save:
                    available_actions.append("witch_save")
                if can_poison:
                    available_actions.append("witch_poison")
                    valid_targets = [
                        s.seat_id
                        for s in self.seats
                        if s.alive and s.seat_id != viewer.seat_id
                    ]
                available_actions.append("witch_pass")
            elif (
                self.phase == "hunter_shoot"
                and self._pending_hunter_seat_id == viewer.seat_id
            ):
                available_actions.extend(["hunter_shoot", "hunter_skip"])
                valid_targets = [s.seat_id for s in self.seats if s.alive]
            elif self.phase == "day_speak" and viewer.alive:
                if self._speech_counts.get(viewer.seat_id, 0) < MAX_SPEECHES_PER_ROUND:
                    available_actions.append("speak")
                if viewer.seat_id not in self._ready_to_vote:
                    available_actions.append("ready_vote")
                available_actions.append("advance_to_vote")
            elif self.phase == "day_vote" and viewer.alive:
                if viewer.seat_id not in self._day_votes:
                    available_actions.append("vote")
                    valid_targets = [
                        s.seat_id
                        for s in self.seats
                        if s.alive and s.seat_id != viewer.seat_id
                    ]

        intel: dict[str, Any] = {
            "seat_id": viewer.seat_id,
            "role": viewer.role,
            "role_label": meta["label"],
            "faction": viewer.faction,
            "role_desc": meta["desc"],
            "alive": viewer.alive,
            "can_act": bool(available_actions),
            "available_actions": available_actions,
            "valid_targets": valid_targets,
        }

        if viewer.role == "werewolf":
            intel["wolf_teammates"] = [
                {
                    "seat_id": s.seat_id,
                    "seat_number": s.seat_number,
                    "name": s.name,
                    "alive": s.alive,
                }
                for s in self.seats
                if s.role == "werewolf"
            ]
            intel["wolf_chat"] = [dict(m) for m in self._wolf_chat[-30:]]
            if self.phase == "night_act":
                intel["wolf_votes"] = dict(self._wolf_votes)
                intel["my_night_submitted"] = (
                    viewer.seat_id in self._wolf_human_submitted
                )
        elif viewer.role == "seer":
            intel["seer_checks"] = [dict(c) for c in self._seer_checks]
            if self.phase == "night_act":
                intel["my_night_submitted"] = self._seer_checked_tonight
        elif viewer.role == "witch":
            intel["antidote_available"] = self._antidote_available
            intel["poison_available"] = self._poison_available
            intel["witch_log"] = [dict(w) for w in self._witch_log]
            if self.phase == "night_witch" and viewer.alive:
                show_victim = (
                    self._antidote_available and self._pending_wolf_target is not None
                )
                victim = (
                    self._seat_by_id(self._pending_wolf_target)
                    if show_victim and self._pending_wolf_target
                    else None
                )
                intel["tonight_victim_seat_id"] = victim.seat_id if victim else None
                intel["tonight_victim_name"] = victim.name if victim else None
                intel["can_save"] = self._witch_can_save(viewer)
                intel["can_poison"] = self._poison_available
        elif viewer.role == "hunter":
            intel["can_shoot_now"] = (
                self.phase == "hunter_shoot"
                and self._pending_hunter_seat_id == viewer.seat_id
            )

        if self.phase == "day_vote" and viewer.seat_id in self._day_votes:
            intel["my_vote"] = self._day_votes[viewer.seat_id]

        return intel

    def _start_night(self, *, is_opening: bool = False) -> None:
        self.phase = "night_act"
        self._wolf_votes = {}
        self._wolf_human_submitted = set()
        self._last_wolf_voter = ""
        self._seer_checked_tonight = False
        self._pending_wolf_target = None
        self._pending_witch_saved = False
        self._pending_poison_target = None

        # Pre-populate AI wolves' initial suggestion so human wolves can coordinate!
        self._fill_ai_wolf_votes()

        self._emit_fx("night_fall", round=self.round)
        msg = (
            f"月色笼罩村庄，第 {self.round} 夜降临。狼人与预言家请暗中行动。"
            if not is_opening
            else "月影狼人杀开局！第 1 夜降临，请查看你的秘密身份，狼人与预言家开始行动。"
        )
        self.summary = msg
        self._record_event("night_start", msg, round=self.round)

    def _auto_advance_ai_phases(self) -> None:
        """Advance AI-only night/hunter/dead-human phases until a human can act or match ends."""
        for _ in range(12):
            if self.finished:
                break
            if self.phase == "night_act":
                if self._all_night_act_humans_done():
                    self._fill_ai_night_act()
                    self._finish_night_act()
                    continue
                break
            if self.phase == "night_witch":
                witch = self._living_role_seat("witch")
                if witch is None or witch.is_ai:
                    self._resolve_ai_witch()
                    continue
                break
            if self.phase == "hunter_shoot":
                hunter = (
                    self._seat_by_id(self._pending_hunter_seat_id)
                    if self._pending_hunter_seat_id
                    else None
                )
                if hunter is not None and hunter.is_ai:
                    self._resolve_ai_hunter(hunter)
                    continue
                break
            if self.phase == "day_vote":
                living_humans = [s for s in self.seats if s.alive and not s.is_ai]
                if not living_humans:
                    self._cast_ai_votes()
                    self._resolve_day_vote()
                    continue
                break
            break

    def _all_night_act_humans_done(self) -> bool:
        living_human_wolves = [
            s for s in self.seats if s.alive and not s.is_ai and s.role == "werewolf"
        ]
        if any(s.seat_id not in self._wolf_human_submitted for s in living_human_wolves):
            return False
        seer = self._living_role_seat("seer")
        if seer is not None and not seer.is_ai and not self._seer_checked_tonight:
            return False
        return True

    def _maybe_finish_night_act(self) -> bool:
        if not self._all_night_act_humans_done():
            return False
        self._fill_ai_night_act()
        self._finish_night_act()
        if self.auto_step_ai and self._has_human_players():
            self._auto_advance_ai_phases()
        return True

    def _finish_night_act(self) -> None:
        # Resolve wolf consensus target
        living_wolves = [s for s in self.seats if s.alive and s.role == "werewolf"]
        vote_tally: dict[str, int] = {}
        for wolf in living_wolves:
            tid = self._wolf_votes.get(wolf.seat_id)
            if tid:
                t_seat = self._seat_by_id(tid)
                if t_seat and t_seat.alive and t_seat.role != "werewolf":
                    vote_tally[tid] = vote_tally.get(tid, 0) + 1

        if vote_tally:
            max_v = max(vote_tally.values())
            top = [tid for tid, cnt in vote_tally.items() if cnt == max_v]
            if (
                len(top) > 1
                and self._last_wolf_voter in self._wolf_votes
                and self._wolf_votes[self._last_wolf_voter] in top
            ):
                self._pending_wolf_target = self._wolf_votes[self._last_wolf_voter]
            else:
                self._pending_wolf_target = top[0]
        else:
            good_targets = [s for s in self.seats if s.alive and s.role != "werewolf"]
            self._pending_wolf_target = (
                self._rng.choice(good_targets).seat_id if good_targets else None
            )

        # Transition to night_witch if living witch has at least one potion left
        witch = self._living_role_seat("witch")
        if witch is not None and (self._antidote_available or self._poison_available):
            self.phase = "night_witch"
            self.summary = f"第 {self.round} 夜 · 女巫正在暗中斟酌药水。"
            if witch.is_ai and self.auto_step_ai and self._has_human_players():
                self._resolve_ai_witch()
            return

        self._resolve_dawn()

    def _resolve_dawn(self) -> None:
        deaths_map: dict[str, str] = {}
        if self._pending_wolf_target and not self._pending_witch_saved:
            deaths_map[self._pending_wolf_target] = "wolf"
        if self._pending_poison_target:
            # Poison overrides wolf cause so a double-hit Hunter cannot shoot
            deaths_map[self._pending_poison_target] = "poison"

        night_truth = {
            "round": self.round,
            "wolf_target": self._pending_wolf_target,
            "witch_saved": self._pending_witch_saved,
            "witch_poison_target": self._pending_poison_target,
            "deaths": sorted(deaths_map.keys()),
        }
        self._night_truth_log.append(night_truth)

        killed_seats: list[WerewolfSeat] = []
        hunter_triggered: WerewolfSeat | None = None
        for seat in self.seats:
            if seat.seat_id in deaths_map and seat.alive:
                cause = deaths_map[seat.seat_id]
                seat.alive = False
                seat.death_round = self.round
                seat.death_cause = cause
                seat.public_death_reason = "night"
                killed_seats.append(seat)
                if seat.role == "hunter" and cause == "wolf":
                    hunter_triggered = seat

        killed_seats.sort(key=lambda s: s.seat_number)
        death_ids = [s.seat_id for s in killed_seats]
        death_names = [f"{s.seat_number}号{s.name}" for s in killed_seats]

        self._dawn_report = {
            "round": self.round,
            "peaceful": len(killed_seats) == 0,
            "deaths": death_ids,
            "death_names": death_names,
        }

        if not killed_seats:
            msg = f"第 {self.round} 天黎明到来——昨夜是平安夜，无人倒牌！"
            self._emit_fx("dawn_peace", round=self.round)
        else:
            msg = f"第 {self.round} 天黎明到来——昨夜倒牌的是：{'、'.join(death_names)}。"
            self._emit_fx(
                "dawn_kill",
                round=self.round,
                seat_ids=death_ids,
                death_names=death_names,
            )
        self.summary = msg
        self._record_event(
            "dawn",
            msg,
            round=self.round,
            peaceful=len(killed_seats) == 0,
            deaths=death_ids,
        )

        # If all wolves were poisoned at night, good wins immediately!
        if self._living_wolf_count() == 0:
            self._finish("good", "月光驱散暗影 · 好人阵营获胜")
            return

        # Dying Hunter shoots before victory check if killed by wolf (not poison)
        if hunter_triggered is not None and any(s.alive for s in self.seats):
            self._enter_hunter_shoot(hunter_triggered, return_phase="day_speak")
            return

        if self._check_victory():
            return

        self._enter_day_speak()

    def _enter_hunter_shoot(
        self,
        hunter: WerewolfSeat,
        *,
        return_phase: Literal["day_speak", "night_act"],
    ) -> None:
        self.phase = "hunter_shoot"
        self._pending_hunter_seat_id = hunter.seat_id
        self._hunter_return_phase = return_phase
        self._emit_fx(
            "hunter_trigger",
            hunter_seat_id=hunter.seat_id,
            hunter_name=hunter.name,
        )
        msg = f"{hunter.seat_number}号「{hunter.name}」亮出猎人身份，正举枪锁定目标！"
        self.summary = msg
        self._record_event("hunter_trigger", msg, hunter_seat_id=hunter.seat_id)
        if hunter.is_ai and self.auto_step_ai and self._has_human_players():
            self._resolve_ai_hunter(hunter)

    def _after_hunter_resolved(self) -> None:
        if self._check_victory():
            return
        if self._hunter_return_phase == "day_speak":
            self._enter_day_speak()
        else:
            self.round += 1
            self._start_night()
            if self.auto_step_ai and self._has_human_players():
                self._auto_advance_ai_phases()

    def _enter_day_speak(self) -> None:
        self.phase = "day_speak"
        self._speeches_this_round = []
        self._speech_counts = {}
        self._ai_spoken_this_round = set()
        self._ready_to_vote = set()
        self.summary = f"第 {self.round} 天白天讨论开始，请依次发言推理并找出暗影狼人。"
        self.seq += 1

    def _enter_day_vote(self) -> None:
        self.phase = "day_vote"
        self._day_votes = {}
        self._emit_fx("vote_open", round=self.round)
        msg = f"第 {self.round} 天讨论结束，开启放逐公投！"
        self.summary = msg
        self._record_event("vote_open", msg, round=self.round)
        # If no living human exists, AI immediately casts & resolves vote
        living_humans = [s for s in self.seats if s.alive and not s.is_ai]
        if not living_humans and self.auto_step_ai:
            self._cast_ai_votes()
            self._resolve_day_vote()

    def _all_day_vote_humans_done(self) -> bool:
        living_humans = [s for s in self.seats if s.alive and not s.is_ai]
        return all(s.seat_id in self._day_votes for s in living_humans)

    def _maybe_resolve_day_vote(self) -> bool:
        if not self._all_day_vote_humans_done():
            return False
        self._cast_ai_votes()
        self._resolve_day_vote()
        return True

    def _resolve_day_vote(self) -> None:
        tally_list: list[dict[str, Any]] = []
        counts: dict[str, int] = {}
        for seat in self.seats:
            if not seat.alive:
                continue
            target_id = self._day_votes.get(seat.seat_id, "abstain")
            target_seat = (
                self._seat_by_id(target_id) if target_id != "abstain" else None
            )
            tally_list.append(
                {
                    "voter_seat_id": seat.seat_id,
                    "voter_seat_number": seat.seat_number,
                    "voter_name": seat.name,
                    "target_seat_id": target_id,
                    "target_seat_number": target_seat.seat_number if target_seat else None,
                    "target_name": target_seat.name if target_seat else "弃票",
                }
            )
            if target_seat is not None:
                counts[target_id] = counts.get(target_id, 0) + 1
                self._seat_suspicion[target_id] = (
                    self._seat_suspicion.get(target_id, 0.0) + 0.35
                )

        self._last_vote_tally = tally_list
        self._last_vote_counts = counts
        self._vote_history.append(
            {"round": self.round, "tally": tally_list, "counts": dict(counts)}
        )

        if counts:
            max_votes = max(counts.values())
            top_ids = [sid for sid, cnt in counts.items() if cnt == max_votes]
        else:
            max_votes = 0
            top_ids = []

        if len(top_ids) == 1:
            exiled = self._require_seat(top_ids[0])
            exiled.alive = False
            exiled.death_round = self.round
            exiled.death_cause = "exile"
            exiled.public_death_reason = "exile"
            self._emit_fx(
                "exile",
                round=self.round,
                target_seat_id=exiled.seat_id,
                target_seat_number=exiled.seat_number,
                target_name=exiled.name,
                votes=max_votes,
            )
            msg = (
                f"公投结算：{exiled.seat_number}号「{exiled.name}」以 {max_votes} 票被放逐出局。"
            )
            self.summary = msg
            self._record_event(
                "exile",
                msg,
                round=self.round,
                target_seat_id=exiled.seat_id,
                votes=max_votes,
            )
            if self._living_wolf_count() == 0:
                self._finish("good", "月光驱散暗影 · 好人阵营获胜")
                return
            if exiled.role == "hunter" and any(s.alive for s in self.seats):
                self._enter_hunter_shoot(exiled, return_phase="night_act")
                return
            if self._check_victory():
                return
        else:
            self._emit_fx("vote_tie", round=self.round, tied_seat_ids=top_ids)
            msg = f"第 {self.round} 天公投平票或全员弃票，平安日无人出局。"
            self.summary = msg
            self._record_event(
                "vote_tie", msg, round=self.round, tied_seat_ids=top_ids
            )

        self.round += 1
        self._start_night()
        if self.auto_step_ai and self._has_human_players():
            self._auto_advance_ai_phases()

    def _check_victory(self) -> bool:
        wolves = self._living_wolf_count()
        good = self._living_good_count()
        if wolves == 0:
            self._finish("good", "月光驱散暗影 · 好人阵营获胜")
            return True
        if wolves >= good:
            self._finish("wolves", "血月降临村庄 · 狼人阵营获胜")
            return True
        return False

    def _finish(self, winner: WerewolfFaction, label: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_label = label
        self.summary = f"对局结束！{label}。"
        self._emit_fx("game_over", winner=winner, winner_label=label)
        self._record_event("game_over", self.summary, winner=winner)

    # ------------------------------------------------------------------
    # Smart non-cheating AI heuristics
    # ------------------------------------------------------------------

    def _fill_ai_wolf_votes(self) -> None:
        living_wolves = [s for s in self.seats if s.alive and s.role == "werewolf"]
        good_targets = [s for s in self.seats if s.alive and s.role != "werewolf"]
        if not good_targets:
            return

        # Coordinate AI wolves on a shared priority target (e.g., outspoken or trusted good)
        scored: list[tuple[float, WerewolfSeat]] = []
        for target in good_targets:
            score = self._rng.uniform(0.0, 1.0)
            if target.seat_id in self._public_seer_trusted:
                score += 1.4
            # Prefer silencing vocal players from previous round
            score += min(1.2, self._speech_counts.get(target.seat_id, 0) * 0.4)
            scored.append((score, target))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        chosen = scored[0][1]

        for wolf in living_wolves:
            if wolf.is_ai and wolf.seat_id not in self._wolf_votes:
                self._wolf_votes[wolf.seat_id] = chosen.seat_id

    def _fill_ai_night_act(self) -> None:
        self._fill_ai_wolf_votes()
        seer = self._living_role_seat("seer")
        if seer is not None and seer.is_ai and not self._seer_checked_tonight:
            already_checked = {c["target_seat_id"] for c in self._seer_checks}
            candidates = [
                s
                for s in self.seats
                if s.alive
                and s.seat_id != seer.seat_id
                and s.seat_id not in already_checked
            ]
            if not candidates:
                candidates = [
                    s for s in self.seats if s.alive and s.seat_id != seer.seat_id
                ]
            if candidates:
                candidates.sort(
                    key=lambda s: (
                        self._seat_suspicion.get(s.seat_id, 0.0)
                        + self._rng.uniform(0.0, 0.8)
                    ),
                    reverse=True,
                )
                target = candidates[0]
                result_faction: WerewolfFaction = target.faction
                self._seer_checks.append(
                    {
                        "round": self.round,
                        "target_seat_id": target.seat_id,
                        "target_seat_number": target.seat_number,
                        "target_name": target.name,
                        "result": result_faction,
                        "result_label": "狼人" if result_faction == "wolves" else "好人",
                    }
                )
                self._seer_checked_tonight = True

    def _resolve_ai_witch(self) -> None:
        witch = self._living_role_seat("witch")
        if witch is None or not witch.is_ai:
            self._resolve_dawn()
            return

        # Save on night 1 (high value!) or later if antidote available and target looks good
        if self._witch_can_save(witch):
            should_save = self.round == 1 or self._rng.random() < 0.72
            if should_save and self._pending_wolf_target:
                self._antidote_available = False
                self._pending_witch_saved = True
                self._witch_trusted.add(self._pending_wolf_target)
                victim = self._seat_by_id(self._pending_wolf_target)
                self._witch_log.append(
                    {
                        "round": self.round,
                        "action": "save",
                        "target_seat_id": self._pending_wolf_target,
                        "target_name": victim.name if victim else "",
                    }
                )
                self._resolve_dawn()
                return

        # Consider poison on night >= 2 against a high-suspicion living seat
        if self._poison_available and self.round >= 2:
            suspect = self._pick_ai_suspect(witch)
            if suspect is not None:
                suspicion = self._score_suspicion_for(witch, suspect)
                if suspicion >= 2.2 or (self.round >= 3 and self._rng.random() < 0.55):
                    self._poison_available = False
                    self._pending_poison_target = suspect.seat_id
                    self._witch_log.append(
                        {
                            "round": self.round,
                            "action": "poison",
                            "target_seat_id": suspect.seat_id,
                            "target_name": suspect.name,
                        }
                    )
                    self._resolve_dawn()
                    return

        self._witch_log.append(
            {
                "round": self.round,
                "action": "pass",
                "target_seat_id": None,
                "target_name": "",
            }
        )
        self._resolve_dawn()

    def _resolve_ai_hunter(self, hunter: WerewolfSeat) -> None:
        suspect = self._pick_ai_suspect(hunter)
        if suspect is not None:
            self.hunter_shoot(hunter.seat_id, suspect.seat_id)
        else:
            self.hunter_shoot(hunter.seat_id, None)

    def _cast_ai_votes(self) -> None:
        living = [s for s in self.seats if s.alive]
        # Pre-pick a coordinated good target for wolves
        good_living = [s for s in living if s.role != "werewolf"]
        wolf_focus: str | None = None
        if good_living:
            good_living_sorted = sorted(
                good_living,
                key=lambda s: (
                    self._seat_suspicion.get(s.seat_id, 0.0)
                    + (1.2 if s.seat_id in self._public_seer_trusted else 0.0)
                    + self._rng.uniform(0.0, 0.7)
                ),
                reverse=True,
            )
            wolf_focus = good_living_sorted[0].seat_id

        for seat in living:
            if not seat.is_ai or seat.seat_id in self._day_votes:
                continue
            if seat.role == "werewolf" and wolf_focus is not None:
                self._day_votes[seat.seat_id] = wolf_focus
                continue
            suspect = self._pick_ai_suspect(seat)
            self._day_votes[seat.seat_id] = (
                suspect.seat_id if suspect is not None else "abstain"
            )

    def _score_suspicion_for(
        self, actor: WerewolfSeat, target: WerewolfSeat
    ) -> float:
        score = self._seat_suspicion.get(target.seat_id, 0.0)
        score += self._public_seer_suspects.get(target.seat_id, 0.0)
        if target.seat_id in self._public_seer_trusted:
            score -= 1.8

        if actor.role == "seer":
            for check in self._seer_checks:
                if check["target_seat_id"] == target.seat_id:
                    score += 8.0 if check["result"] == "wolves" else -6.0
        elif actor.role == "witch":
            if target.seat_id in self._witch_trusted:
                score -= 3.5
        elif actor.role == "werewolf":
            if target.role == "werewolf":
                score -= 9.0
        return score

    def _pick_ai_suspect(self, actor: WerewolfSeat) -> WerewolfSeat | None:
        candidates = [
            s for s in self.seats if s.alive and s.seat_id != actor.seat_id
        ]
        if actor.role == "werewolf":
            non_wolves = [s for s in candidates if s.role != "werewolf"]
            if non_wolves:
                candidates = non_wolves
        if not candidates:
            return None
        scored = [
            (
                self._score_suspicion_for(actor, cand) + self._rng.uniform(0.0, 0.9),
                cand,
            )
            for cand in candidates
        ]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored[0][1]

    def _observe_public_speech(self, speaker: WerewolfSeat, text: str) -> None:
        # Lightweight keyword cue tracking so AI villagers react to player accusations!
        is_accuse = any(
            kw in text
            for kw in ("怀疑", "狼", "查杀", "投", "可疑", "有问题", "出掉", "像狼")
        )
        is_vouch = any(kw in text for kw in ("金水", "好人", "可信", "保", "银水"))
        if not is_accuse and not is_vouch:
            return
        for seat in self.seats:
            if not seat.alive or seat.seat_id == speaker.seat_id:
                continue
            num_token = f"{seat.seat_number}号"
            if num_token in text or (seat.name and seat.name in text):
                if is_accuse:
                    self._seat_suspicion[seat.seat_id] = (
                        self._seat_suspicion.get(seat.seat_id, 0.0) + 0.9
                    )
                elif is_vouch:
                    self._seat_suspicion[seat.seat_id] = (
                        self._seat_suspicion.get(seat.seat_id, 0.0) - 0.6
                    )

    # ------------------------------------------------------------------
    # Small helpers
    # ------------------------------------------------------------------

    def _append_speech(self, seat: WerewolfSeat, text: str) -> dict[str, Any]:
        self.seq += 1
        self._speech_counts[seat.seat_id] = self._speech_counts.get(seat.seat_id, 0) + 1
        entry = {
            "seq": self.seq,
            "round": self.round,
            "seat_id": seat.seat_id,
            "seat_number": seat.seat_number,
            "name": seat.name,
            "is_ai": seat.is_ai,
            "text": text,
        }
        self._speeches_this_round.append(entry)
        self._speech_history.append(entry)
        return entry

    def _witch_can_save(self, witch: WerewolfSeat) -> bool:
        if not self._antidote_available or self._pending_wolf_target is None:
            return False
        if self._pending_wolf_target == witch.seat_id:
            return self.round == 1 and self.witch_night1_self_save
        return True

    def _has_human_players(self) -> bool:
        return any(not s.is_ai for s in self.seats)

    def _living_wolf_count(self) -> int:
        return sum(1 for s in self.seats if s.alive and s.role == "werewolf")

    def _living_good_count(self) -> int:
        return sum(1 for s in self.seats if s.alive and s.role != "werewolf")

    def _living_role_seat(self, role: WerewolfRole) -> WerewolfSeat | None:
        for seat in self.seats:
            if seat.alive and seat.role == role:
                return seat
        return None

    def _seat_by_id(self, seat_id: str | None) -> WerewolfSeat | None:
        if not seat_id:
            return None
        for seat in self.seats:
            if seat.seat_id == seat_id:
                return seat
        return None

    def _seat_by_visitor(self, visitor_number: int | None) -> WerewolfSeat | None:
        parsed = _parse_visitor_number(visitor_number)
        if parsed is None:
            return None
        for seat in self.seats:
            if not seat.is_ai and seat.visitor_number == parsed:
                return seat
        return None

    def _require_active(self) -> None:
        if self.finished:
            raise ValueError("本局月影狼人杀已经结束")

    def _require_seat(self, seat_id: str) -> WerewolfSeat:
        seat = self._seat_by_id(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未找到座位：{seat_id}")
        return seat

    def _require_living_seat(self, seat_id: str) -> WerewolfSeat:
        seat = self._require_seat(seat_id)
        if not seat.alive:
            raise ValueError(f"{seat.seat_number}号「{seat.name}」已经出局")
        return seat

    def _emit_fx(self, kind: str, **payload: Any) -> None:
        self._fx_seq += 1
        self.last_fx = {"id": self._fx_seq, "kind": kind, **payload}

    def _record_event(self, kind: str, text: str, **extra: Any) -> None:
        self.seq += 1
        event = {
            "seq": self.seq,
            "kind": kind,
            "round": self.round,
            "text": text,
            **extra,
        }
        self.events.append(event)
        if len(self.events) > 80:
            self.events = self.events[-80:]
