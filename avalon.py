from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

AvalonRole = Literal["merlin", "percival", "loyal", "morgana", "assassin", "minion"]
AvalonFaction = Literal["good", "evil"]
AvalonPhase = Literal["propose", "team_vote", "quest", "assassinate", "finished"]

MAX_REJECTS = 5
TOTAL_QUESTS = 5
WINS_REQUIRED = 3

ROLE_META: dict[AvalonRole, dict[str, str]] = {
    "merlin": {
        "label": "梅林",
        "faction": "good",
        "desc": "知晓全部暗影身份，须暗中引导圣杯远征，切忌暴露遭刺客狙杀。",
    },
    "percival": {
        "label": "派西维尔",
        "faction": "good",
        "desc": "可见梅林与莫甘娜的神秘光辉，须辨明真假先知并保护梅林。",
    },
    "loyal": {
        "label": "亚瑟忠臣",
        "faction": "good",
        "desc": "忠诚于圆桌骑士团，借投票与任务结果洞察暗影潜伏者。",
    },
    "morgana": {
        "label": "莫甘娜",
        "faction": "evil",
        "desc": "伪装成先知迷惑派西维尔，与暗影同伴联手破坏三次远征。",
    },
    "assassin": {
        "label": "刺客",
        "faction": "evil",
        "desc": "潜伏于圆桌之间；若正义先胜三局，仍可凭一剑狙杀梅林逆转胜局。",
    },
    "minion": {
        "label": "莫德雷德爪牙",
        "faction": "evil",
        "desc": "暗影阵营的忠实爪牙，协助莫甘娜与刺客瓦解圆桌信任。",
    },
}

AVALON_CONFIGS: dict[int, dict[str, Any]] = {
    5: {
        "roles": ("merlin", "percival", "loyal", "morgana", "assassin"),
        "quest_sizes": (2, 3, 2, 3, 3),
        "fails_required": (1, 1, 1, 1, 1),
    },
    6: {
        "roles": ("merlin", "percival", "loyal", "loyal", "morgana", "assassin"),
        "quest_sizes": (2, 3, 4, 3, 4),
        "fails_required": (1, 1, 1, 1, 1),
    },
    7: {
        "roles": (
            "merlin",
            "percival",
            "loyal",
            "loyal",
            "morgana",
            "assassin",
            "minion",
        ),
        "quest_sizes": (2, 3, 3, 4, 4),
        "fails_required": (1, 1, 1, 2, 1),
    },
    8: {
        "roles": (
            "merlin",
            "percival",
            "loyal",
            "loyal",
            "loyal",
            "morgana",
            "assassin",
            "minion",
        ),
        "quest_sizes": (3, 4, 4, 5, 5),
        "fails_required": (1, 1, 1, 2, 1),
    },
}


def _parse_visitor_number(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _clean_text(value: Any, *, max_len: int) -> str:
    return " ".join(str(value or "").strip().split())[:max_len]


@dataclass(slots=True)
class AvalonSeat:
    seat_id: str
    seat_number: int
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str
    role: AvalonRole

    @property
    def faction(self) -> AvalonFaction:
        return "good" if self.role in {"merlin", "percival", "loyal"} else "evil"

    @property
    def role_label(self) -> str:
        return ROLE_META[self.role]["label"]


@dataclass(slots=True)
class AvalonGame:
    """Authoritative 《阿瓦隆 · 星辉圆桌》 backend engine with authentic vision & 0-token AI."""

    players: list[dict[str, Any]]
    auto_step_ai: bool = True
    seed: int | None = None

    seats: list[AvalonSeat] = field(default_factory=list, init=False)
    phase: AvalonPhase = field(default="propose", init=False)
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

    quest_sizes: tuple[int, ...] = field(default=(2, 3, 2, 3, 3), init=False)
    fails_required: tuple[int, ...] = field(default=(1, 1, 1, 1, 1), init=False)
    leader_index: int = field(default=0, init=False)
    reject_track: int = field(default=0, init=False)
    good_wins: int = field(default=0, init=False)
    evil_wins: int = field(default=0, init=False)

    proposed_team: list[str] = field(default_factory=list, init=False)
    _team_votes: dict[str, bool] = field(default_factory=dict, init=False, repr=False)
    _last_team_vote: dict[str, Any] | None = field(
        default=None, init=False, repr=False
    )
    _team_vote_history: list[dict[str, Any]] = field(
        default_factory=list, init=False, repr=False
    )

    _quest_votes: dict[str, bool] = field(default_factory=dict, init=False, repr=False)
    quest_history: list[dict[str, Any]] = field(default_factory=list, init=False)
    assassination: dict[str, Any] | None = field(default=None, init=False)

    # AI deduction state (strictly non-cheating per role)
    _suspicion: dict[str, float] = field(default_factory=dict, init=False, repr=False)
    _merlin_score: dict[str, float] = field(
        default_factory=dict, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.players, list) or len(self.players) not in AVALON_CONFIGS:
            raise ValueError("阿瓦隆需要 5 至 8 名玩家")

        seed_val = (
            int(self.seed) if self.seed is not None else secrets.randbits(64)
        )
        self._rng = random.Random(seed_val)

        cfg = AVALON_CONFIGS[len(self.players)]
        self.quest_sizes = tuple(cfg["quest_sizes"])
        self.fails_required = tuple(cfg["fails_required"])

        roles = list(cfg["roles"])
        self._rng.shuffle(roles)

        seen_ids: set[str] = set()
        built: list[AvalonSeat] = []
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
            built.append(
                AvalonSeat(
                    seat_id=seat_id,
                    seat_number=idx,
                    visitor_number=visitor_num,
                    name=name,
                    is_ai=is_ai,
                    persona=persona,
                    role=roles[idx - 1],
                )
            )
        self.seats = built

        for seat in self.seats:
            self._suspicion[seat.seat_id] = 0.0
            self._merlin_score[seat.seat_id] = 0.0

        self.leader_index = self._rng.randrange(len(self.seats))
        leader = self.seats[self.leader_index]
        self.phase = "propose"
        self._emit_fx(
            "game_start",
            leader_seat_id=leader.seat_id,
            leader_name=leader.name,
            quest_size=self.current_quest_size,
        )
        msg = (
            f"星辉圆桌启幕！第 1 次远征需派出 {self.current_quest_size} 名骑士，"
            f"请队长 {leader.seat_number}号「{leader.name}」提名队伍。"
        )
        self.summary = msg
        self._record_event("game_start", msg, leader_seat_id=leader.seat_id)

        if self.auto_step_ai and self._has_human_players():
            self._auto_advance_ai()

    # ------------------------------------------------------------------
    # Properties & shared contract
    # ------------------------------------------------------------------

    @property
    def leader_seat(self) -> AvalonSeat:
        return self.seats[self.leader_index]

    @property
    def leader_seat_id(self) -> str:
        return self.seats[self.leader_index].seat_id

    @property
    def current_quest_size(self) -> int:
        idx = max(0, min(self.round - 1, TOTAL_QUESTS - 1))
        return self.quest_sizes[idx]

    @property
    def current_required_fails(self) -> int:
        idx = max(0, min(self.round - 1, TOTAL_QUESTS - 1))
        return self.fails_required[idx]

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

    def propose_team(
        self, seat_id: str, team_seat_ids: list[str]
    ) -> dict[str, Any]:
        """Current leader nominates exact quest_size distinct seats."""
        self._require_active()
        if self.phase != "propose":
            raise ValueError("当前不是队长组队提名阶段")
        actor = self._require_seat(seat_id)
        if actor.seat_id != self.leader_seat_id:
            raise ValueError(
                f"当前队长是 {self.leader_seat.seat_number}号「{self.leader_seat.name}」，只有队长可以提名"
            )
        if not isinstance(team_seat_ids, list):
            raise ValueError("提名名单格式无效")

        cleaned_ids: list[str] = []
        for raw_id in team_seat_ids:
            sid = str(raw_id or "").strip()
            seat = self._require_seat(sid)
            if seat.seat_id not in cleaned_ids:
                cleaned_ids.append(seat.seat_id)

        required_size = self.current_quest_size
        if len(cleaned_ids) != required_size:
            raise ValueError(f"第 {self.round} 次远征必须提名恰好 {required_size} 名不同骑士")

        self.proposed_team = cleaned_ids
        self._team_votes = {}
        self.phase = "team_vote"

        # Update Merlin-deduction signal for Evil AI (proposals containing 0 evil look Merlin-like)
        evil_in_team = sum(
            1 for sid in cleaned_ids if self._require_seat(sid).faction == "evil"
        )
        if actor.faction == "good":
            if evil_in_team == 0:
                self._merlin_score[actor.seat_id] += 0.9
            else:
                self._merlin_score[actor.seat_id] -= 0.7 * evil_in_team

        names = [
            f"{self._require_seat(sid).seat_number}号{self._require_seat(sid).name}"
            for sid in cleaned_ids
        ]
        self._emit_fx(
            "team_proposed",
            round=self.round,
            leader_seat_id=actor.seat_id,
            team_seat_ids=list(cleaned_ids),
            team_names=names,
        )
        msg = (
            f"队长 {actor.seat_number}号「{actor.name}」提名远征小队：{'、'.join(names)}，"
            "请全体骑士投票表决！"
        )
        self.summary = msg
        self._record_event(
            "team_proposed",
            msg,
            leader_seat_id=actor.seat_id,
            team_seat_ids=list(cleaned_ids),
        )
        return {
            "ok": True,
            "action": "propose_team",
            "team_seat_ids": list(cleaned_ids),
            "phase": self.phase,
        }

    def vote_team(self, seat_id: str, approve: bool) -> dict[str, Any]:
        """Player votes approve (True) or reject (False) on the proposed quest team."""
        self._require_active()
        if self.phase != "team_vote":
            raise ValueError("当前不是圆桌组队投票阶段")
        actor = self._require_seat(seat_id)
        if actor.seat_id in self._team_votes:
            raise ValueError("本轮组队投票你已经表决过了")

        self._team_votes[actor.seat_id] = bool(approve)
        self.seq += 1

        resolved = False
        if self._all_team_vote_humans_done() and (
            self.auto_step_ai or len(self._team_votes) == len(self.seats)
        ):
            self._fill_ai_team_votes()
            self._resolve_team_vote()
            resolved = True
            if self.auto_step_ai and self._has_human_players():
                self._auto_advance_ai()

        return {
            "ok": True,
            "action": "vote_team",
            "seat_id": actor.seat_id,
            "approve": bool(approve),
            "vote_resolved": resolved,
            "phase": self.phase,
            "finished": self.finished,
        }

    def quest_vote(self, seat_id: str, success: bool) -> dict[str, Any]:
        """Nominated team member submits secret quest card (Good MUST submit True!)."""
        self._require_active()
        if self.phase != "quest":
            raise ValueError("当前不是远征任务执行阶段")
        actor = self._require_seat(seat_id)
        if actor.seat_id not in self.proposed_team:
            raise ValueError("你不在本次远征小队名单中，无法提交任务牌")
        if actor.seat_id in self._quest_votes:
            raise ValueError("你已经提交过本次远征任务牌了")
        if actor.faction == "good" and not bool(success):
            raise ValueError("正义阵营成员执行远征任务时只能投成功票")

        self._quest_votes[actor.seat_id] = bool(success)
        self.seq += 1

        resolved = False
        if self._all_quest_humans_done() and (
            self.auto_step_ai or len(self._quest_votes) == len(self.proposed_team)
        ):
            self._fill_ai_quest_votes()
            self._resolve_quest()
            resolved = True
            if self.auto_step_ai and self._has_human_players():
                self._auto_advance_ai()

        return {
            "ok": True,
            "action": "quest_vote",
            "seat_id": actor.seat_id,
            "quest_resolved": resolved,
            "phase": self.phase,
            "finished": self.finished,
        }

    def assassinate(self, seat_id: str, target_seat_id: str) -> dict[str, Any]:
        """Assassin snipes one Good seat after Good wins 3 quests."""
        self._require_active()
        if self.phase != "assassinate":
            raise ValueError("当前不是刺客狙杀梅林阶段")
        actor = self._require_seat(seat_id)
        if actor.role != "assassin":
            raise ValueError("只有刺客可以执行终局狙杀")
        target = self._require_seat(target_seat_id)
        if target.faction != "good":
            raise ValueError("刺客只能狙杀正义阵营的成员")

        hit = target.role == "merlin"
        self.assassination = {
            "assassin_seat_id": actor.seat_id,
            "assassin_seat_number": actor.seat_number,
            "assassin_name": actor.name,
            "target_seat_id": target.seat_id,
            "target_seat_number": target.seat_number,
            "target_name": target.name,
            "target_role": target.role,
            "target_role_label": target.role_label,
            "hit_merlin": hit,
        }

        if hit:
            self._finish(
                "evil",
                "刺客一剑封喉 · 梅林陨落",
                fx_kind="assassinate_hit",
                target_seat_id=target.seat_id,
                target_name=target.name,
            )
        else:
            self._finish(
                "good",
                "圣杯加冕 · 梅林安然无恙",
                fx_kind="assassinate_miss",
                target_seat_id=target.seat_id,
                target_name=target.name,
            )

        return {
            "ok": True,
            "action": "assassinate",
            "hit_merlin": hit,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "finished": self.finished,
        }

    def step_ai(self) -> list[dict[str, Any]]:
        """Execute pending AI decisions for the current phase (0-token)."""
        if self.finished:
            return []
        before = len(self.events)

        if self.phase == "propose":
            if self.leader_seat.is_ai:
                team = self._ai_choose_team(self.leader_seat)
                self.propose_team(self.leader_seat.seat_id, team)
        elif self.phase == "team_vote":
            self._fill_ai_team_votes()
            if len(self._team_votes) == len(self.seats):
                self._resolve_team_vote()
        elif self.phase == "quest":
            self._fill_ai_quest_votes()
            if len(self._quest_votes) == len(self.proposed_team):
                self._resolve_quest()
        elif self.phase == "assassinate":
            assassin = self._role_seat("assassin")
            if assassin is not None and assassin.is_ai:
                target = self._ai_choose_assassinate_target()
                self.assassinate(assassin.seat_id, target.seat_id)

        if self.auto_step_ai and self._has_human_players():
            self._auto_advance_ai()

        return [dict(e) for e in self.events[before:]]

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

        seats_out: list[dict[str, Any]] = []
        for idx, seat in enumerate(self.seats):
            reveal_self_or_done = self.finished or (
                viewer is not None and seat.seat_id == viewer.seat_id
            )
            seats_out.append(
                {
                    "seat_id": seat.seat_id,
                    "seat_number": seat.seat_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "persona": seat.persona,
                    "is_leader": idx == self.leader_index,
                    "on_proposed_team": seat.seat_id in self.proposed_team,
                    "role": seat.role if reveal_self_or_done else "hidden",
                    "role_label": seat.role_label if reveal_self_or_done else "未知",
                    "faction": seat.faction if reveal_self_or_done else "hidden",
                    "role_revealed": reveal_self_or_done,
                }
            )

        quests_board: list[dict[str, Any]] = []
        for q_idx in range(TOTAL_QUESTS):
            q_round = q_idx + 1
            if q_idx < len(self.quest_history):
                rec = self.quest_history[q_idx]
                quests_board.append(
                    {
                        "round": q_round,
                        "team_size": self.quest_sizes[q_idx],
                        "required_fails": self.fails_required[q_idx],
                        "status": rec["outcome"],
                        "success_count": rec["success_count"],
                        "fail_count": rec["fail_count"],
                        "team_seat_ids": list(rec["team_seat_ids"]),
                        "ballots": list(rec["ballots"]),
                    }
                )
            else:
                quests_board.append(
                    {
                        "round": q_round,
                        "team_size": self.quest_sizes[q_idx],
                        "required_fails": self.fails_required[q_idx],
                        "status": (
                            "active"
                            if (not self.finished and q_round == self.round)
                            else "pending"
                        ),
                        "success_count": 0,
                        "fail_count": 0,
                        "team_seat_ids": (
                            list(self.proposed_team)
                            if (not self.finished and q_round == self.round)
                            else []
                        ),
                        "ballots": [],
                    }
                )

        assassin_seat = self._role_seat("assassin")
        show_assassin = self.finished or self.phase == "assassinate"

        return {
            "game_type": "avalon",
            "phase": self.phase,
            "round": self.round,
            "quest_number": self.round,
            "seq": self.seq,
            "finished": self.finished,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "summary": self.summary,
            "viewer_seat_id": viewer_seat_id,
            "leader_seat_id": self.leader_seat_id,
            "current_quest_size": self.current_quest_size,
            "current_required_fails": self.current_required_fails,
            "reject_track": self.reject_track,
            "max_rejects": MAX_REJECTS,
            "good_wins": self.good_wins,
            "evil_wins": self.evil_wins,
            "proposed_team": list(self.proposed_team),
            "voted_seat_ids": (
                sorted(self._team_votes.keys()) if self.phase == "team_vote" else []
            ),
            "last_team_vote": (
                dict(self._last_team_vote) if self._last_team_vote else None
            ),
            "quest_submitted_seat_ids": (
                sorted(self._quest_votes.keys()) if self.phase == "quest" else []
            ),
            "quest_submitted_count": (
                len(self._quest_votes) if self.phase == "quest" else 0
            ),
            "quests": quests_board,
            "quest_history": [dict(q) for q in self.quest_history],
            "assassin_seat_id": (
                assassin_seat.seat_id if (show_assassin and assassin_seat) else None
            ),
            "assassination": (
                dict(self.assassination) if self.assassination else None
            ),
            "seats": seats_out,
            "my_intel": self._build_viewer_intel(viewer),
            "events": [dict(e) for e in self.events[-50:]],
            "last_fx": dict(self.last_fx) if self.last_fx else None,
        }

    public_snapshot = snapshot

    # ------------------------------------------------------------------
    # Internal state transitions
    # ------------------------------------------------------------------

    def _build_viewer_intel(self, viewer: AvalonSeat | None) -> dict[str, Any]:
        if viewer is None:
            return {}

        meta = ROLE_META[viewer.role]
        vision: list[dict[str, Any]] = []
        if viewer.role == "merlin":
            for s in self.seats:
                if s.faction == "evil":
                    vision.append(
                        {
                            "seat_id": s.seat_id,
                            "seat_number": s.seat_number,
                            "name": s.name,
                            "tag": "evil",
                            "tag_label": "暗影阵营",
                        }
                    )
        elif viewer.role == "percival":
            # Sorted strictly by seat_number so order NEVER leaks Merlin vs Morgana!
            for s in sorted(self.seats, key=lambda x: x.seat_number):
                if s.role in {"merlin", "morgana"}:
                    vision.append(
                        {
                            "seat_id": s.seat_id,
                            "seat_number": s.seat_number,
                            "name": s.name,
                            "tag": "mystic",
                            "tag_label": "神秘光辉",
                        }
                    )
        elif viewer.faction == "evil":
            for s in self.seats:
                if s.faction == "evil" and s.seat_id != viewer.seat_id:
                    vision.append(
                        {
                            "seat_id": s.seat_id,
                            "seat_number": s.seat_number,
                            "name": s.name,
                            "tag": "evil_ally",
                            "tag_label": "暗影同伴",
                        }
                    )

        available_actions: list[str] = []
        valid_targets: list[str] = []
        if not self.finished:
            if self.phase == "propose" and viewer.seat_id == self.leader_seat_id:
                available_actions.append("propose_team")
                valid_targets = [s.seat_id for s in self.seats]
            elif self.phase == "team_vote" and viewer.seat_id not in self._team_votes:
                available_actions.extend(["approve_team", "reject_team"])
            elif (
                self.phase == "quest"
                and viewer.seat_id in self.proposed_team
                and viewer.seat_id not in self._quest_votes
            ):
                available_actions.append("quest_success")
                if viewer.faction == "evil":
                    available_actions.append("quest_fail")
            elif self.phase == "assassinate" and viewer.role == "assassin":
                available_actions.append("assassinate")
                valid_targets = [
                    s.seat_id for s in self.seats if s.faction == "good"
                ]

        return {
            "seat_id": viewer.seat_id,
            "role": viewer.role,
            "role_label": meta["label"],
            "faction": viewer.faction,
            "role_desc": meta["desc"],
            "vision": vision,
            "can_act": bool(available_actions),
            "available_actions": available_actions,
            "valid_targets": valid_targets,
            "my_team_vote": (
                self._team_votes.get(viewer.seat_id)
                if self.phase == "team_vote"
                else None
            ),
            "my_quest_submitted": (
                viewer.seat_id in self._quest_votes
                if self.phase == "quest"
                else False
            ),
        }

    def _auto_advance_ai(self) -> None:
        """Advance AI-only phases until a human action is required or match ends."""
        for _ in range(25):
            if self.finished:
                break
            if self.phase == "propose":
                if self.leader_seat.is_ai:
                    team = self._ai_choose_team(self.leader_seat)
                    self.propose_team(self.leader_seat.seat_id, team)
                    continue
                break
            if self.phase == "team_vote":
                if self._all_team_vote_humans_done():
                    self._fill_ai_team_votes()
                    self._resolve_team_vote()
                    continue
                break
            if self.phase == "quest":
                if self._all_quest_humans_done():
                    self._fill_ai_quest_votes()
                    self._resolve_quest()
                    continue
                break
            if self.phase == "assassinate":
                assassin = self._role_seat("assassin")
                if assassin is not None and assassin.is_ai:
                    target = self._ai_choose_assassinate_target()
                    self.assassinate(assassin.seat_id, target.seat_id)
                    continue
                break
            break

    def _resolve_team_vote(self) -> None:
        votes_list: list[dict[str, Any]] = []
        approve_count = 0
        reject_count = 0
        evil_in_team = sum(
            1
            for sid in self.proposed_team
            if self._require_seat(sid).faction == "evil"
        )

        for seat in self.seats:
            choice = bool(self._team_votes.get(seat.seat_id, True))
            if choice:
                approve_count += 1
            else:
                reject_count += 1
            votes_list.append(
                {
                    "seat_id": seat.seat_id,
                    "seat_number": seat.seat_number,
                    "name": seat.name,
                    "approve": choice,
                }
            )
            # Merlin-signal tracking for AI Assassin
            if seat.faction == "good":
                if evil_in_team > 0 and not choice:
                    self._merlin_score[seat.seat_id] += 0.65
                elif evil_in_team > 0 and choice:
                    self._merlin_score[seat.seat_id] -= 0.35
                elif evil_in_team == 0 and choice:
                    self._merlin_score[seat.seat_id] += 0.25

        approved = approve_count > reject_count
        vote_record = {
            "round": self.round,
            "leader_seat_id": self.leader_seat_id,
            "team_seat_ids": list(self.proposed_team),
            "votes": votes_list,
            "approve_count": approve_count,
            "reject_count": reject_count,
            "approved": approved,
        }
        self._last_team_vote = vote_record
        self._team_vote_history.append(vote_record)

        if approved:
            self.reject_track = 0
            self.phase = "quest"
            self._quest_votes = {}
            self._emit_fx(
                "team_approved",
                round=self.round,
                approve_count=approve_count,
                reject_count=reject_count,
                team_seat_ids=list(self.proposed_team),
            )
            msg = (
                f"组队表决通过（赞成 {approve_count} : 反对 {reject_count}）！"
                f"第 {self.round} 次远征小队出发执行任务。"
            )
            self.summary = msg
            self._record_event(
                "team_approved",
                msg,
                approve_count=approve_count,
                reject_count=reject_count,
            )
            return

        self.reject_track += 1
        self._emit_fx(
            "team_rejected",
            round=self.round,
            approve_count=approve_count,
            reject_count=reject_count,
            reject_track=self.reject_track,
        )
        if self.reject_track >= MAX_REJECTS:
            self._finish(
                "evil",
                "五次组队流产 · 暗影夺权",
                fx_kind="evil_reject_win",
            )
            return

        self.leader_index = (self.leader_index + 1) % len(self.seats)
        self.proposed_team = []
        self._team_votes = {}
        self.phase = "propose"
        next_leader = self.leader_seat
        msg = (
            f"组队表决未通过（赞成 {approve_count} : 反对 {reject_count}，流产进度 {self.reject_track}/{MAX_REJECTS}）。"
            f"队长移交 {next_leader.seat_number}号「{next_leader.name}」。"
        )
        self.summary = msg
        self._record_event(
            "team_rejected",
            msg,
            approve_count=approve_count,
            reject_count=reject_count,
            reject_track=self.reject_track,
        )

    def _resolve_quest(self) -> None:
        # Collect & shuffle ballots strictly so authorship is hidden!
        ballots = [bool(self._quest_votes.get(sid, True)) for sid in self.proposed_team]
        self._rng.shuffle(ballots)
        success_count = sum(1 for b in ballots if b)
        fail_count = len(ballots) - success_count
        req_fails = self.current_required_fails
        failed = fail_count >= req_fails
        outcome: AvalonFaction = "evil" if failed else "good"

        team_ids = list(self.proposed_team)
        team_names = [
            f"{self._require_seat(sid).seat_number}号{self._require_seat(sid).name}"
            for sid in team_ids
        ]

        record = {
            "round": self.round,
            "team_seat_ids": team_ids,
            "team_names": team_names,
            "required_fails": req_fails,
            "success_count": success_count,
            "fail_count": fail_count,
            "outcome": outcome,
            "ballots": ballots,
        }
        self.quest_history.append(record)

        # Update public suspicion heuristics for Good AI
        if failed:
            self.evil_wins += 1
            delta = (fail_count / max(1, len(team_ids))) * 2.2
            for sid in team_ids:
                self._suspicion[sid] = self._suspicion.get(sid, 0.0) + delta
            if self._last_team_vote:
                for vote_item in self._last_team_vote.get("votes", []):
                    if vote_item["approve"]:
                        vid = vote_item["seat_id"]
                        self._suspicion[vid] = self._suspicion.get(vid, 0.0) + 0.25
        else:
            self.good_wins += 1
            for sid in team_ids:
                self._suspicion[sid] = max(
                    -1.0, self._suspicion.get(sid, 0.0) - 0.35
                )

        fx_kind = "quest_fail" if failed else "quest_pass"
        self._emit_fx(
            fx_kind,
            round=self.round,
            success_count=success_count,
            fail_count=fail_count,
            outcome=outcome,
            good_wins=self.good_wins,
            evil_wins=self.evil_wins,
        )
        if failed:
            msg = (
                f"第 {self.round} 次远征惨遭破坏！开票结果：{success_count} 成功 · {fail_count} 破坏"
                f"（需 {req_fails} 破坏）。当前比分 正义 {self.good_wins} : 暗影 {self.evil_wins}。"
            )
        else:
            msg = (
                f"第 {self.round} 次远征胜利凯旋！开票结果：{success_count} 成功 · {fail_count} 破坏。"
                f"当前比分 正义 {self.good_wins} : 暗影 {self.evil_wins}。"
            )
        self.summary = msg
        self._record_event(
            fx_kind,
            msg,
            round=self.round,
            success_count=success_count,
            fail_count=fail_count,
            outcome=outcome,
        )

        if self.evil_wins >= WINS_REQUIRED:
            self._finish(
                "evil",
                "三次远征沦陷 · 暗影主宰圆桌",
                fx_kind="evil_quest_win",
            )
            return

        if self.good_wins >= WINS_REQUIRED:
            self.phase = "assassinate"
            self.proposed_team = []
            assassin = self._role_seat("assassin")
            a_name = (
                f"{assassin.seat_number}号「{assassin.name}」"
                if assassin
                else "刺客"
            )
            self._emit_fx(
                "assassinate_start",
                assassin_seat_id=assassin.seat_id if assassin else None,
            )
            assassinate_msg = (
                f"正义阵营已赢下 3 次远征！暗影刺客 {a_name} 拔出利刃，准备狙杀梅林！"
            )
            self.summary = assassinate_msg
            self._record_event("assassinate_start", assassinate_msg)
            return

        self.round += 1
        self.leader_index = (self.leader_index + 1) % len(self.seats)
        self.proposed_team = []
        self._team_votes = {}
        self._quest_votes = {}
        self.phase = "propose"
        next_leader = self.leader_seat
        self.summary = (
            f"第 {self.round} 次远征开启（需 {self.current_quest_size} 名骑士），"
            f"请队长 {next_leader.seat_number}号「{next_leader.name}」提名队伍。"
        )

    def _finish(
        self,
        winner: AvalonFaction,
        label: str,
        *,
        fx_kind: str,
        **fx_extra: Any,
    ) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_label = label
        self.summary = f"对局结束！{label}。"
        self._emit_fx(fx_kind, winner=winner, winner_label=label, **fx_extra)
        self._record_event("game_over", self.summary, winner=winner)

    # ------------------------------------------------------------------
    # Smart 0-Token Avalon AI
    # ------------------------------------------------------------------

    def _ai_choose_team(self, leader: AvalonSeat) -> list[str]:
        size = self.current_quest_size
        chosen: list[str] = [leader.seat_id]
        others = [s for s in self.seats if s.seat_id != leader.seat_id]

        if leader.faction == "evil":
            # Include enough evil to fail (2 on 2-fail quest if available, else 1 total including self)
            req = self.current_required_fails
            evil_others = [s for s in others if s.faction == "evil"]
            good_others = [s for s in others if s.faction == "good"]
            if req >= 2 and evil_others and len(chosen) < size:
                chosen.append(self._rng.choice(evil_others).seat_id)
            good_others.sort(
                key=lambda s: self._suspicion.get(s.seat_id, 0.0)
                + self._rng.uniform(0.0, 0.5)
            )
            for g in good_others:
                if len(chosen) >= size:
                    break
                chosen.append(g.seat_id)
            for e in evil_others:
                if len(chosen) >= size:
                    break
                if e.seat_id not in chosen:
                    chosen.append(e.seat_id)
            return chosen[:size]

        # Good leader: prefer low suspicion; Merlin knows evil; Percival favors one mystic
        scored: list[tuple[float, AvalonSeat]] = []
        for s in others:
            risk = self._suspicion.get(s.seat_id, 0.0) + self._rng.uniform(0.0, 0.6)
            if leader.role == "merlin" and s.faction == "evil":
                risk += 6.0
            elif leader.role == "percival" and s.role in {"merlin", "morgana"}:
                risk -= 0.4
            scored.append((risk, s))
        scored.sort(key=lambda pair: pair[0])
        for _risk, seat in scored:
            if len(chosen) >= size:
                break
            chosen.append(seat.seat_id)
        return chosen[:size]

    def _fill_ai_team_votes(self) -> None:
        team_seats = [self._require_seat(sid) for sid in self.proposed_team]
        evil_on_team = sum(1 for s in team_seats if s.faction == "evil")

        for seat in self.seats:
            if not seat.is_ai or seat.seat_id in self._team_votes:
                continue

            # 5th attempt hammer rule!
            if self.reject_track >= MAX_REJECTS - 1:
                if seat.faction == "good":
                    self._team_votes[seat.seat_id] = True
                else:
                    self._team_votes[seat.seat_id] = evil_on_team > 0
                continue

            # Leader almost always approves own team
            if seat.seat_id == self.leader_seat_id:
                self._team_votes[seat.seat_id] = True
                continue

            if seat.faction == "evil":
                if evil_on_team >= self.current_required_fails:
                    approve = True
                elif self.round == 1 and self._rng.random() < 0.55:
                    approve = True
                else:
                    approve = self._rng.random() < 0.15
                self._team_votes[seat.seat_id] = approve
                continue

            # Good AI voting
            if seat.role == "merlin":
                if evil_on_team == 0:
                    approve = True
                else:
                    # Slight camouflage on round 1 so Assassin doesn't auto-lock Merlin
                    approve = self.round == 1 and self._rng.random() < 0.25
                self._team_votes[seat.seat_id] = approve
                continue

            if self.round == 1 and not self.quest_history:
                approve = (seat.seat_id in self.proposed_team) or (
                    self._rng.random() < 0.72
                )
            else:
                avg_susp = sum(
                    self._suspicion.get(s.seat_id, 0.0) for s in team_seats
                ) / max(1, len(team_seats))
                threshold = 0.75 if seat.seat_id in self.proposed_team else 0.45
                approve = (avg_susp + self._rng.uniform(-0.2, 0.25)) <= threshold
            self._team_votes[seat.seat_id] = approve

    def _fill_ai_quest_votes(self) -> None:
        evil_on_team = [
            sid
            for sid in self.proposed_team
            if self._require_seat(sid).faction == "evil"
        ]
        for sid in self.proposed_team:
            seat = self._require_seat(sid)
            if not seat.is_ai or sid in self._quest_votes:
                continue
            if seat.faction == "good":
                self._quest_votes[sid] = True
                continue
            # Evil AI decision
            if self.current_required_fails >= 2:
                # Need 2 fails: fail if 2+ evil on team, else occasionally bluff pass
                should_fail = len(evil_on_team) >= 2 or self._rng.random() < 0.35
            elif self.evil_wins >= WINS_REQUIRED - 1 or self.good_wins >= WINS_REQUIRED - 1:
                should_fail = True
            elif self.round == 1 and len(evil_on_team) == 1:
                should_fail = self._rng.random() < 0.72
            else:
                should_fail = True
            self._quest_votes[sid] = not should_fail

    def _ai_choose_assassinate_target(self) -> AvalonSeat:
        good_seats = [s for s in self.seats if s.faction == "good"]
        scored = [
            (
                self._merlin_score.get(s.seat_id, 0.0) + self._rng.uniform(0.0, 0.7),
                s,
            )
            for s in good_seats
        ]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored[0][1]

    # ------------------------------------------------------------------
    # Small helpers
    # ------------------------------------------------------------------

    def _all_team_vote_humans_done(self) -> bool:
        return all(
            s.seat_id in self._team_votes for s in self.seats if not s.is_ai
        )

    def _all_quest_humans_done(self) -> bool:
        return all(
            sid in self._quest_votes
            for sid in self.proposed_team
            if not self._require_seat(sid).is_ai
        )

    def _has_human_players(self) -> bool:
        return any(not s.is_ai for s in self.seats)

    def _role_seat(self, role: AvalonRole) -> AvalonSeat | None:
        for seat in self.seats:
            if seat.role == role:
                return seat
        return None

    def _seat_by_id(self, seat_id: str | None) -> AvalonSeat | None:
        if not seat_id:
            return None
        for seat in self.seats:
            if seat.seat_id == seat_id:
                return seat
        return None

    def _seat_by_visitor(self, visitor_number: int | None) -> AvalonSeat | None:
        parsed = _parse_visitor_number(visitor_number)
        if parsed is None:
            return None
        for seat in self.seats:
            if not seat.is_ai and seat.visitor_number == parsed:
                return seat
        return None

    def _require_active(self) -> None:
        if self.finished:
            raise ValueError("本局阿瓦隆已经结束")

    def _require_seat(self, seat_id: str) -> AvalonSeat:
        seat = self._seat_by_id(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未找到座位：{seat_id}")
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
