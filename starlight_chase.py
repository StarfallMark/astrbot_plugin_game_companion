from __future__ import annotations

import random
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

ChaseRole = Literal["thief", "detective"]
ChasePhase = Literal["thief_turn", "detective_turn", "finished"]
TicketType = Literal["rail", "warp", "shadow"]

MIN_PLAYERS = 2
MAX_PLAYERS = 5
DEFAULT_TARGET_PLAYERS = 4
DEFAULT_MAX_ROUNDS = 12
REVEAL_ROUNDS: tuple[int, ...] = (3, 6, 9, 12)
REVEAL_ROUND_SET: frozenset[int] = frozenset(REVEAL_ROUNDS)
TICKET_TYPES: tuple[TicketType, ...] = ("rail", "warp", "shadow")
TICKET_SET: frozenset[str] = frozenset(TICKET_TYPES)
TICKET_LABELS_ZH: dict[str, str] = {
    "rail": "星轨",
    "warp": "跃迁",
    "shadow": "暗道",
}
MAX_EVENTS = 60


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class TransitNode:
    id: int
    name: str
    x: float
    y: float
    sector: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "x": self.x,
            "y": self.y,
            "sector": self.sector,
        }


TRANSIT_NODES: tuple[TransitNode, ...] = (
    # Row 0 — North Sector
    TransitNode(1, "北极星港", 0.12, 0.15, "北星域"),
    TransitNode(2, "霜星观测台", 0.28, 0.11, "北星域"),
    TransitNode(3, "苍穹枢纽", 0.44, 0.14, "北星域"),
    TransitNode(4, "银河流站", 0.60, 0.11, "北星域"),
    TransitNode(5, "彗尾码头", 0.76, 0.15, "北星域"),
    TransitNode(6, "极光灯塔", 0.90, 0.13, "北星域"),
    # Row 1 — Upper Core
    TransitNode(7, "弦月船坞", 0.10, 0.38, "西星域"),
    TransitNode(8, "星环市场", 0.25, 0.35, "中星域"),
    TransitNode(9, "光谱穹顶", 0.41, 0.38, "中星域"),
    TransitNode(10, "天枢中庭", 0.57, 0.35, "中星域"),
    TransitNode(11, "脉冲工坊", 0.73, 0.38, "东星域"),
    TransitNode(12, "日冕港湾", 0.89, 0.36, "东星域"),
    # Row 2 — Lower Core
    TransitNode(13, "暗影矿区", 0.12, 0.62, "西星域"),
    TransitNode(14, "琥珀星驿", 0.27, 0.60, "中星域"),
    TransitNode(15, "紫微星坛", 0.43, 0.63, "中星域"),
    TransitNode(16, "曜石大殿", 0.59, 0.60, "中星域"),
    TransitNode(17, "折射回廊", 0.75, 0.63, "东星域"),
    TransitNode(18, "赤星要塞", 0.90, 0.61, "东星域"),
    # Row 3 — South Sector
    TransitNode(19, "虚空锚点", 0.14, 0.86, "南星域"),
    TransitNode(20, "潮汐船闸", 0.30, 0.89, "南星域"),
    TransitNode(21, "蓝移广场", 0.46, 0.86, "南星域"),
    TransitNode(22, "星核库房", 0.62, 0.89, "南星域"),
    TransitNode(23, "陨光栈道", 0.78, 0.86, "南星域"),
    TransitNode(24, "终焉灯柱", 0.91, 0.87, "南星域"),
)

NODE_MAP: dict[int, TransitNode] = {n.id: n for n in TRANSIT_NODES}
ALL_NODE_IDS: tuple[int, ...] = tuple(n.id for n in TRANSIT_NODES)

# Undirected transit edges: (u, v, edge_type)
_RAIL_PAIRS: tuple[tuple[int, int], ...] = (
    # Horizontal rows
    (1, 2), (2, 3), (3, 4), (4, 5), (5, 6),
    (7, 8), (8, 9), (9, 10), (10, 11), (11, 12),
    (13, 14), (14, 15), (15, 16), (16, 17), (17, 18),
    (19, 20), (20, 21), (21, 22), (22, 23), (23, 24),
    # Vertical columns
    (1, 7), (2, 8), (3, 9), (4, 10), (5, 11), (6, 12),
    (7, 13), (8, 14), (9, 15), (10, 16), (11, 17), (12, 18),
    (13, 19), (14, 20), (15, 21), (16, 22), (17, 23), (18, 24),
    # Tactical diagonals
    (2, 9), (4, 11), (8, 15), (10, 17), (14, 21), (16, 23),
)

_WARP_PAIRS: tuple[tuple[int, int], ...] = (
    (1, 4), (1, 13), (2, 10), (3, 6), (3, 15), (4, 12),
    (5, 17), (6, 18), (7, 10), (7, 19), (8, 16), (9, 12),
    (9, 21), (10, 22), (11, 14), (12, 24), (13, 16), (14, 17),
    (15, 18), (15, 23), (19, 22), (20, 24), (13, 21), (16, 24),
)

_SHADOW_PAIRS: tuple[tuple[int, int], ...] = (
    (1, 6), (1, 19), (6, 24), (19, 24),
    (2, 14), (3, 16), (4, 15), (5, 18),
    (7, 15), (8, 20), (9, 17), (10, 21),
    (11, 23), (12, 16), (13, 22), (17, 24),
    (13, 20), (18, 22), (4, 8), (9, 14),
    (21, 23),
)

TRANSIT_EDGES: tuple[dict[str, Any], ...] = tuple(
    [{"from": u, "to": v, "type": "rail"} for u, v in _RAIL_PAIRS]
    + [{"from": u, "to": v, "type": "warp"} for u, v in _WARP_PAIRS]
    + [{"from": u, "to": v, "type": "shadow"} for u, v in _SHADOW_PAIRS]
)


def _build_adjacency() -> dict[TicketType, dict[int, tuple[int, ...]]]:
    adj_sets: dict[TicketType, dict[int, set[int]]] = {
        t: {nid: set() for nid in ALL_NODE_IDS} for t in TICKET_TYPES
    }
    for edge in TRANSIT_EDGES:
        u = int(edge["from"])
        v = int(edge["to"])
        etype: TicketType = edge["type"]
        adj_sets[etype][u].add(v)
        adj_sets[etype][v].add(u)
    return {
        t: {nid: tuple(sorted(nbrs)) for nid, nbrs in mapping.items()}
        for t, mapping in adj_sets.items()
    }


ADJACENCY: dict[TicketType, dict[int, tuple[int, ...]]] = _build_adjacency()


def _build_bfs_distances(allowed_types: tuple[TicketType, ...]) -> dict[int, dict[int, int]]:
    dists: dict[int, dict[int, int]] = {}
    for start in ALL_NODE_IDS:
        dist: dict[int, int] = {start: 0}
        q: deque[int] = deque([start])
        while q:
            cur = q.popleft()
            d = dist[cur]
            for t in allowed_types:
                for nxt in ADJACENCY[t][cur]:
                    if nxt not in dist:
                        dist[nxt] = d + 1
                        q.append(nxt)
        dists[start] = dist
    return dists


_DET_DISTANCES: dict[int, dict[int, int]] = _build_bfs_distances(("rail", "warp"))
_ALL_DISTANCES: dict[int, dict[int, int]] = _build_bfs_distances(("rail", "warp", "shadow"))


@dataclass(slots=True)
class ChaseSeat:
    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    role: ChaseRole
    persona: str = ""
    node: int = 1
    tickets: dict[TicketType, int] = field(default_factory=dict)
    double_move_left: int = 0
    last_action: str = ""


def _parse_seats(
    players: Sequence[Mapping[str, Any]],
    *,
    thief_seat_index: int = 0,
) -> list[ChaseSeat]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星海追凶需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    if not _is_strict_int(thief_seat_index) or not (0 <= int(thief_seat_index) < len(players)):
        raise ValueError("星盗座位索引无效")
    thief_idx = int(thief_seat_index)

    seats: list[ChaseSeat] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家数据无效")
        is_ai = bool(raw.get("is_ai", False))
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif _is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"第 {idx + 1} 位玩家的 visitor_number 无效")
        raw_seat_id = str(raw.get("seat_id") or "").strip()
        if raw_seat_id:
            seat_id = raw_seat_id
        elif not is_ai and visitor_number is not None:
            seat_id = f"h_{visitor_number}"
        else:
            seat_id = f"ai_{idx}"
        if seat_id in seen_ids:
            seat_id = f"{seat_id}_{idx}"
        seen_ids.add(seat_id)
        name = str(raw.get("name") or seat_id).strip() or seat_id
        persona = str(raw.get("persona") or "").strip()
        role: ChaseRole = "thief" if idx == thief_idx else "detective"
        if role == "thief":
            tickets: dict[TicketType, int] = {"rail": 16, "warp": 6, "shadow": 4}
            double_left = 1
        else:
            tickets = {"rail": 12, "warp": 5, "shadow": 0}
            double_left = 0
        seats.append(
            ChaseSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                role=role,
                persona=persona,
                tickets=tickets,
                double_move_left=double_left,
            )
        )
    return seats


class StarlightChaseGame:
    """Server-authoritative 2-5 player 《星海追凶》 (Scotland Yard-style hidden movement).

    STRICT ZERO-CHEAT PRIVACY INVARIANTS:
    - When viewer is NOT the thief AND `not self.finished` AND thief has not just
      revealed on a reveal round (`round in {3, 6, 9, 12}` after thief acted):
        1. `thief_node` is strictly `None`.
        2. Thief's seat entry has `"node": None`.
        3. `thief_move_log` NEVER contains unrevealed node IDs.
        4. `event_log`, `status_text`, and `seat.last_action` NEVER mention unrevealed node IDs.
        5. `legal_moves` ONLY exposes moves for `viewer_seat_id` (empty for spectators).
    """

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        seed: int | None = None,
        thief_seat_index: int = 0,
        max_rounds: int = DEFAULT_MAX_ROUNDS,
        **options: Any,
    ) -> None:
        _ = options
        if not _is_strict_int(max_rounds) or not (4 <= int(max_rounds) <= 18):
            raise ValueError("最大追捕回合数必须在 4 到 18 之间")

        self.game_type: str = "starlight_chase"
        self.seats: list[ChaseSeat] = _parse_seats(
            players, thief_seat_index=thief_seat_index
        )
        self._seat_map: dict[str, ChaseSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)
        self.max_rounds: int = int(max_rounds)

        self._thief_seat: ChaseSeat = next(s for s in self.seats if s.role == "thief")
        self._detectives: list[ChaseSeat] = [s for s in self.seats if s.role == "detective"]
        # Turn order each round: thief first, then detectives in seat order
        self._turn_order: list[ChaseSeat] = [self._thief_seat, *self._detectives]
        self._turn_index: int = 0

        self.phase: ChasePhase = "thief_turn"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_seat_ids: list[str] = []
        self.status_text: str = ""
        self.event_log: list[dict[str, Any]] = []

        # Hidden thief tracking & public reveal state
        self._thief_acted_this_round: bool = False
        self._thief_secret_path: list[dict[str, Any]] = []
        self.thief_move_log: list[dict[str, Any]] = []
        self.last_revealed_node: int | None = None
        self.last_revealed_round: int | None = None

        # Assign distinct starting nodes: thief in central/mid stations, detectives at distance >= 2
        spawn_pool = list(ALL_NODE_IDS)
        self._rng.shuffle(spawn_pool)
        thief_candidates = [n for n in (8, 9, 10, 11, 14, 15, 16, 17) if n in NODE_MAP]
        thief_start = self._rng.choice(thief_candidates)
        self._thief_seat.node = thief_start

        far_nodes = [
            n
            for n in spawn_pool
            if n != thief_start and _DET_DISTANCES[thief_start][n] >= 2
        ]
        if len(far_nodes) < len(self._detectives):
            far_nodes = [n for n in spawn_pool if n != thief_start]
        for det, node_id in zip(self._detectives, far_nodes):
            det.node = node_id

        self._thief_secret_path.append(
            {"round": 0, "node": thief_start, "ticket": "spawn"}
        )

        self.status_text = (
            f"星海追凶开始！隐身星盗已潜入 24 站星海交通网，将在第 "
            f"{'/'.join(str(r) for r in REVEAL_ROUNDS)} 回合显形；轮到星盗先行潜行。"
        )
        self._record_event("start", self.status_text)

    # ------------------------------------------------------------------
    # Shared Contract Properties & Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat_id(self) -> str | None:
        if self.finished:
            return None
        return self._turn_order[self._turn_index].seat_id

    @property
    def current_seat(self) -> ChaseSeat:
        return self._turn_order[self._turn_index]

    def seat_for_visitor(self, visitor_number: int | None) -> ChaseSeat | None:
        if visitor_number is None or not _is_strict_int(visitor_number):
            return None
        target = int(visitor_number)
        for seat in self.seats:
            if seat.visitor_number == target:
                return seat
        return None

    def human_won(self, visitor_number: int | None = None) -> bool:
        if not self.finished or not self.winner_seat_ids:
            return False
        if visitor_number is not None:
            seat = self.seat_for_visitor(visitor_number)
            return seat is not None and seat.seat_id in self.winner_seat_ids
        return any(
            (not s.is_ai)
            and s.visitor_number is not None
            and s.seat_id in self.winner_seat_ids
            for s in self.seats
        )

    # ------------------------------------------------------------------
    # Internal Helpers & Rules
    # ------------------------------------------------------------------

    def _get_seat(self, seat_id: str) -> ChaseSeat:
        seat = self._seat_map.get(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未知座位：{seat_id}")
        return seat

    def _record_event(
        self, kind: str, text: str, **extra: Any
    ) -> dict[str, Any]:
        self.seq += 1
        entry: dict[str, Any] = {
            "seq": self.seq,
            "round": self.round,
            "kind": kind,
            "text": text,
            **extra,
        }
        self.event_log.append(entry)
        if len(self.event_log) > MAX_EVENTS:
            del self.event_log[: len(self.event_log) - MAX_EVENTS]
        return dict(entry)

    def _detective_nodes(self, *, exclude_seat_id: str | None = None) -> set[int]:
        return {
            d.node
            for d in self._detectives
            if exclude_seat_id is None or d.seat_id != exclude_seat_id
        }

    def legal_moves_for_seat(self, seat: ChaseSeat) -> list[dict[str, Any]]:
        """Compute exact legal single-step moves for `seat`."""
        if self.finished:
            return []
        moves: list[dict[str, Any]] = []
        if seat.role == "thief":
            blocked = self._detective_nodes()
            for t in TICKET_TYPES:
                if seat.tickets.get(t, 0) <= 0:
                    continue
                for nxt in ADJACENCY[t][seat.node]:
                    if nxt not in blocked:
                        moves.append({"to_node": nxt, "ticket": t})
        else:
            blocked = self._detective_nodes(exclude_seat_id=seat.seat_id)
            for t in ("rail", "warp"):
                if seat.tickets.get(t, 0) <= 0:
                    continue
                for nxt in ADJACENCY[t][seat.node]:
                    if nxt not in blocked:
                        moves.append({"to_node": nxt, "ticket": t})
        return moves

    def _finish_detectives_win(self, reason: str) -> dict[str, Any]:
        self.finished = True
        self.phase = "finished"
        self.winner = "detectives"
        self.winner_seat_ids = [d.seat_id for d in self._detectives]
        node_info = NODE_MAP[self._thief_seat.node]
        self.last_revealed_node = self._thief_seat.node
        self.last_revealed_round = self.round
        self.status_text = (
            f"{reason} 隐身星盗在 #{node_info.id} {node_info.name} 落网，星际侦探团获胜！"
        )
        return self._record_event(
            "finish",
            self.status_text,
            winner=self.winner,
            winner_seat_ids=list(self.winner_seat_ids),
            captured_node=self._thief_seat.node,
        )

    def _finish_thief_win(self) -> dict[str, Any]:
        self.finished = True
        self.phase = "finished"
        self.winner = "thief"
        self.winner_seat_ids = [self._thief_seat.seat_id]
        node_info = NODE_MAP[self._thief_seat.node]
        self.last_revealed_node = self._thief_seat.node
        self.last_revealed_round = self.round
        self.status_text = (
            f"隐身星盗成功逃过全部 {self.max_rounds} 回合追捕（终局坐标 #{node_info.id} {node_info.name}），星盗获胜！"
        )
        return self._record_event(
            "finish",
            self.status_text,
            winner=self.winner,
            winner_seat_ids=list(self.winner_seat_ids),
            final_node=self._thief_seat.node,
        )

    def _advance_turn(self) -> dict[str, Any] | None:
        """Advance to the next actor, handling round rollover & trapped-thief check."""
        if self.finished:
            return None
        self._turn_index += 1
        if self._turn_index >= len(self._turn_order):
            # End of round after all detectives moved
            if self.round >= self.max_rounds:
                return self._finish_thief_win()
            self.round += 1
            self._turn_index = 0
            self._thief_acted_this_round = False
            self.phase = "thief_turn"
            # Check if thief is completely trapped at start of new round
            if not self.legal_moves_for_seat(self._thief_seat):
                return self._finish_detectives_win("所有逃逸航道均被封锁，隐身星盗走投无路！")
        else:
            self.phase = "detective_turn"
        return None

    # ------------------------------------------------------------------
    # Public Actions
    # ------------------------------------------------------------------

    def apply_action(
        self,
        seat_id: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("追捕已结束，无法继续操作")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError(f"当前轮到 {self.current_seat.name} 行动")
        data: Mapping[str, Any] = payload if isinstance(payload, Mapping) else {}
        act = str(action or "").strip()

        if act == "move":
            return self._action_move(seat, data)
        if act == "double_move":
            return self._action_double_move(seat, data)
        if act == "pass":
            return self._action_pass(seat)
        raise ValueError(f"不支持的星海追凶操作：{act}")

    def _action_move(
        self, seat: ChaseSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        to_raw = data.get("to_node")
        ticket_raw = str(data.get("ticket") or "").strip()
        if not _is_strict_int(to_raw) or int(to_raw) not in NODE_MAP:
            raise ValueError("目标站点编号无效")
        if ticket_raw not in TICKET_SET:
            raise ValueError("无效的交通票类型")
        to_node = int(to_raw)
        ticket: TicketType = ticket_raw  # type: ignore[assignment]

        if seat.role == "detective" and ticket == "shadow":
            raise ValueError("侦探无法使用星盗专属暗道票")
        if seat.tickets.get(ticket, 0) <= 0:
            raise ValueError(f"{TICKET_LABELS_ZH[ticket]}票已耗尽")
        if to_node not in ADJACENCY[ticket][seat.node]:
            raise ValueError(f"当前位置无法通过{TICKET_LABELS_ZH[ticket]}直达 #{to_node}")

        if seat.role == "thief":
            if to_node in self._detective_nodes():
                raise ValueError("星盗不能主动移动到侦探所在的站点")
            seat.tickets[ticket] -= 1
            seat.node = to_node
            self._thief_acted_this_round = True
            self._thief_secret_path.append(
                {"round": self.round, "node": to_node, "ticket": ticket}
            )
            revealed = to_node if self.round in REVEAL_ROUND_SET else None
            if revealed is not None:
                self.last_revealed_node = revealed
                self.last_revealed_round = self.round
            self.thief_move_log.append(
                {
                    "round": self.round,
                    "ticket": ticket,
                    "double": False,
                    "revealed_node": revealed,
                }
            )
            t_label = TICKET_LABELS_ZH[ticket]
            if revealed is not None:
                node_name = NODE_MAP[revealed].name
                seat.last_action = f"使用【{t_label}】于 #{revealed} {node_name} 显形"
                text = (
                    f"警报！隐身星盗使用【{t_label}】票，在第 {self.round} 回合于 "
                    f"#{revealed} {node_name} 显露踪迹！"
                )
            else:
                seat.last_action = f"使用【{t_label}】潜行"
                text = f"隐身星盗使用【{t_label}】票潜入星海暗影，行踪未知。"
            self.status_text = text
            ev = self._record_event(
                "thief_move",
                text,
                seat_id=seat.seat_id,
                ticket=ticket,
                revealed_node=revealed,
            )
            fin = self._advance_turn()
            return fin if fin is not None else ev

        # Detective move
        if to_node in self._detective_nodes(exclude_seat_id=seat.seat_id):
            raise ValueError("该站点已被其他侦探驻守，无法重叠进入")
        seat.tickets[ticket] -= 1
        seat.node = to_node
        t_label = TICKET_LABELS_ZH[ticket]
        node_name = NODE_MAP[to_node].name
        seat.last_action = f"乘【{t_label}】抵达 #{to_node} {node_name}"

        if to_node == self._thief_seat.node:
            return self._finish_detectives_win(
                f"侦探 {seat.name} 乘【{t_label}】精准突袭 #{to_node} {node_name}！"
            )

        text = f"侦探 {seat.name} 使用【{t_label}】抵达 #{to_node} {node_name}。"
        self.status_text = text
        ev = self._record_event(
            "detective_move",
            text,
            seat_id=seat.seat_id,
            to_node=to_node,
            ticket=ticket,
        )
        fin = self._advance_turn()
        return fin if fin is not None else ev

    def _action_double_move(
        self, seat: ChaseSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        if seat.role != "thief":
            raise ValueError("只有隐身星盗可以使用连动潜行卡")
        if seat.double_move_left <= 0:
            raise ValueError("连动潜行卡已用尽")

        n1_raw = data.get("first_node")
        t1_raw = str(data.get("first_ticket") or "").strip()
        n2_raw = data.get("second_node")
        t2_raw = str(data.get("second_ticket") or "").strip()

        if not (_is_strict_int(n1_raw) and _is_strict_int(n2_raw)):
            raise ValueError("连动目标站点编号无效")
        n1, n2 = int(n1_raw), int(n2_raw)
        if n1 not in NODE_MAP or n2 not in NODE_MAP:
            raise ValueError("连动目标站点不存在")
        if t1_raw not in TICKET_SET or t2_raw not in TICKET_SET:
            raise ValueError("连动交通票类型无效")
        t1: TicketType = t1_raw  # type: ignore[assignment]
        t2: TicketType = t2_raw  # type: ignore[assignment]

        need: dict[TicketType, int] = {"rail": 0, "warp": 0, "shadow": 0}
        need[t1] += 1
        need[t2] += 1
        for t, cnt in need.items():
            if seat.tickets.get(t, 0) < cnt:
                raise ValueError(f"{TICKET_LABELS_ZH[t]}票不足，无法执行连动潜行")

        blocked = self._detective_nodes()
        if n1 not in ADJACENCY[t1][seat.node] or n1 in blocked:
            raise ValueError("连动第一步路线不合法或被侦探封锁")
        if n2 not in ADJACENCY[t2][n1] or n2 in blocked:
            raise ValueError("连动第二步路线不合法或被侦探封锁")

        seat.double_move_left -= 1
        seat.tickets[t1] -= 1
        seat.tickets[t2] -= 1
        seat.node = n2
        self._thief_acted_this_round = True
        self._thief_secret_path.append(
            {"round": self.round, "node": n1, "ticket": t1, "step": 1}
        )
        self._thief_secret_path.append(
            {"round": self.round, "node": n2, "ticket": t2, "step": 2}
        )

        revealed = n2 if self.round in REVEAL_ROUND_SET else None
        if revealed is not None:
            self.last_revealed_node = revealed
            self.last_revealed_round = self.round

        combo_ticket = f"{t1}+{t2}"
        self.thief_move_log.append(
            {
                "round": self.round,
                "ticket": combo_ticket,
                "double": True,
                "revealed_node": revealed,
            }
        )
        t1_zh, t2_zh = TICKET_LABELS_ZH[t1], TICKET_LABELS_ZH[t2]
        if revealed is not None:
            node_name = NODE_MAP[revealed].name
            seat.last_action = f"连动【{t1_zh}+{t2_zh}】于 #{revealed} 显形"
            text = (
                f"警报！隐身星盗发动连动卡【{t1_zh}+{t2_zh}】，在第 {self.round} 回合于 "
                f"#{revealed} {node_name} 现身！"
            )
        else:
            seat.last_action = f"连动【{t1_zh}+{t2_zh}】脱身"
            text = f"隐身星盗发动连动潜行卡，连续使用【{t1_zh}】与【{t2_zh}】甩开追踪！"
        self.status_text = text
        ev = self._record_event(
            "thief_double_move",
            text,
            seat_id=seat.seat_id,
            ticket=combo_ticket,
            revealed_node=revealed,
        )
        fin = self._advance_turn()
        return fin if fin is not None else ev

    def _action_pass(self, seat: ChaseSeat) -> dict[str, Any]:
        legal = self.legal_moves_for_seat(seat)
        if legal:
            raise ValueError("当前仍有合法移动路线，不可跳过")
        if seat.role == "thief":
            return self._finish_detectives_win("隐身星盗无路可逃，被迫投降！")
        seat.last_action = "受困原地待命"
        text = f"侦探 {seat.name} 暂无可用航道，留在 #{seat.node} 待命。"
        self.status_text = text
        ev = self._record_event("pass", text, seat_id=seat.seat_id)
        fin = self._advance_turn()
        return fin if fin is not None else ev

    # ------------------------------------------------------------------
    # Fair Zero-Cheat 0-Token AI
    # ------------------------------------------------------------------

    def _public_thief_candidates(self) -> set[int]:
        """Compute the exact set of possible thief nodes using ONLY public info."""
        if self.last_revealed_node is None or self.last_revealed_round is None:
            return set(ALL_NODE_IDS)
        candidates: set[int] = {self.last_revealed_node}
        for entry in self.thief_move_log:
            if int(entry["round"]) <= self.last_revealed_round:
                continue
            ticket_str = str(entry["ticket"])
            steps = ticket_str.split("+") if "+" in ticket_str else [ticket_str]
            for step_t in steps:
                if step_t not in TICKET_SET:
                    continue
                nxt_set: set[int] = set()
                for nid in candidates:
                    nxt_set.update(ADJACENCY[step_t][nid])  # type: ignore[index]
                if nxt_set:
                    candidates = nxt_set
        return candidates

    def _step_thief_ai(self, thief: ChaseSeat) -> dict[str, Any]:
        legal = self.legal_moves_for_seat(thief)
        if not legal:
            return self._action_pass(thief)
        det_nodes = [d.node for d in self._detectives]
        min_now = min(_DET_DISTANCES[thief.node][dn] for dn in det_nodes)

        # Consider double_move if a detective is adjacent (dist == 1) and double card available
        if thief.double_move_left > 0 and min_now <= 1:
            best_double: tuple[float, int, TicketType, int, TicketType] | None = None
            blocked = set(det_nodes)
            for m1 in legal:
                n1 = int(m1["to_node"])
                t1: TicketType = m1["ticket"]
                for t2 in TICKET_TYPES:
                    rem = thief.tickets[t2] - (1 if t2 == t1 else 0)
                    if rem <= 0:
                        continue
                    for n2 in ADJACENCY[t2][n1]:
                        if n2 in blocked:
                            continue
                        min_d = min(_DET_DISTANCES[n2][dn] for dn in det_nodes)
                        avg_d = sum(_DET_DISTANCES[n2][dn] for dn in det_nodes) / len(det_nodes)
                        deg = len(ADJACENCY["rail"][n2])
                        score = min_d * 5.0 + avg_d * 1.5 + deg * 0.4 + self._rng.uniform(0.0, 0.25)
                        if best_double is None or score > best_double[0]:
                            best_double = (score, n1, t1, n2, t2)
            if best_double is not None and best_double[0] >= 10.0:
                _, n1, t1, n2, t2 = best_double
                return self._action_double_move(
                    thief,
                    {
                        "first_node": n1,
                        "first_ticket": t1,
                        "second_node": n2,
                        "second_ticket": t2,
                    },
                )

        best_move = legal[0]
        best_score = -1e9
        for mv in legal:
            nxt = int(mv["to_node"])
            t: TicketType = mv["ticket"]
            min_d = min(_DET_DISTANCES[nxt][dn] for dn in det_nodes)
            avg_d = sum(_DET_DISTANCES[nxt][dn] for dn in det_nodes) / len(det_nodes)
            escape_deg = sum(1 for nb in ADJACENCY["rail"][nxt] if nb not in det_nodes)
            # Conserve rare tickets unless danger is close
            ticket_cost = 0.0 if t == "rail" else (1.1 if t == "warp" else 1.5)
            if min_now <= 1 and t == "shadow":
                ticket_cost = -0.6
            score = (
                min_d * 5.0
                + avg_d * 1.2
                + escape_deg * 0.5
                - ticket_cost
                + self._rng.uniform(0.0, 0.35)
            )
            if score > best_score:
                best_score = score
                best_move = mv
        return self._action_move(thief, best_move)

    def _step_detective_ai(self, det: ChaseSeat) -> dict[str, Any]:
        legal = self.legal_moves_for_seat(det)
        if not legal:
            return self._action_pass(det)
        candidates = self._public_thief_candidates()
        other_dets = [d.node for d in self._detectives if d.seat_id != det.seat_id]

        # If we have a small belief set (post-reveal), converge aggressively onto candidates!
        targets = (
            list(candidates)
            if self.last_revealed_node is not None and candidates
            else [8, 9, 10, 11, 14, 15, 16, 17]
        )

        best_move = legal[0]
        best_score = -1e9
        for mv in legal:
            nxt = int(mv["to_node"])
            t: TicketType = mv["ticket"]
            # Prefer landing directly on a belief candidate node
            direct_hit_bonus = 6.0 if (self.last_revealed_node is not None and nxt in candidates) else 0.0
            min_dist = min(_DET_DISTANCES[nxt][c] for c in targets)
            avg_dist = sum(_DET_DISTANCES[nxt][c] for c in targets) / len(targets)
            # Spread out slightly from fellow detectives to form a net
            spread_bonus = (
                min(_DET_DISTANCES[nxt][od] for od in other_dets) * 0.35
                if other_dets
                else 0.0
            )
            # Conserve warp tickets unless cutting real distance
            warp_penalty = 0.7 if t == "warp" else 0.0
            score = (
                direct_hit_bonus
                - min_dist * 4.0
                - avg_dist * 1.3
                + min(spread_bonus, 1.4)
                - warp_penalty
                + self._rng.uniform(0.0, 0.2)
            )
            if score > best_score:
                best_score = score
                best_move = mv
        return self._action_move(det, best_move)

    def step_ai(self) -> dict[str, Any] | None:
        if self.finished:
            return None
        seat = self.current_seat
        if not seat.is_ai:
            return None
        if seat.role == "thief":
            return self._step_thief_ai(seat)
        return self._step_detective_ai(seat)

    # ------------------------------------------------------------------
    # STRICT Zero-Cheat Public Snapshot
    # ------------------------------------------------------------------

    def public_snapshot(
        self, viewer_visitor_number: int | None = None
    ) -> dict[str, Any]:
        viewer_seat = self.seat_for_visitor(viewer_visitor_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        viewer_is_thief = viewer_seat is not None and viewer_seat.role == "thief"

        # Thief position visibility rule:
        # Visible ONLY to the thief, OR when game is finished, OR on a reveal round AFTER thief moved.
        is_reveal_visible = (
            self.round in REVEAL_ROUND_SET and self._thief_acted_this_round
        )
        can_see_thief = viewer_is_thief or self.finished or is_reveal_visible
        exposed_thief_node: int | None = (
            self._thief_seat.node if can_see_thief else None
        )

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            is_thief_seat = seat.role == "thief"
            visible_node: int | None = (
                exposed_thief_node if is_thief_seat else seat.node
            )
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "role": seat.role,
                    "role_label": "隐身星盗" if is_thief_seat else "星际侦探",
                    "node": visible_node,
                    "tickets": dict(seat.tickets),
                    "double_move_left": seat.double_move_left if is_thief_seat else 0,
                    "is_current": (not self.finished and seat.seat_id == self.current_seat_id),
                    "last_action": seat.last_action,
                }
            )

        # Strict viewer-only legal_moves
        legal_moves: list[dict[str, Any]] = []
        can_act = False
        can_double_move = False
        if (
            not self.finished
            and viewer_seat is not None
            and viewer_seat.seat_id == self.current_seat_id
        ):
            can_act = True
            legal_moves = self.legal_moves_for_seat(viewer_seat)
            can_double_move = (
                viewer_seat.role == "thief"
                and viewer_seat.double_move_left > 0
                and bool(legal_moves)
            )

        next_reveal_round = next(
            (r for r in REVEAL_ROUNDS if r > self.round or (r == self.round and not self._thief_acted_this_round)),
            None,
        )

        # Public-safe thief move log (NEVER leaks unrevealed nodes)
        safe_move_log = [
            {
                "round": int(entry["round"]),
                "ticket": str(entry["ticket"]),
                "double": bool(entry["double"]),
                "revealed_node": entry["revealed_node"],
            }
            for entry in self.thief_move_log
        ]

        snap: dict[str, Any] = {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "max_rounds": self.max_rounds,
            "reveal_rounds": list(REVEAL_ROUNDS),
            "next_reveal_round": next_reveal_round,
            "is_reveal_round": is_reveal_visible,
            "current_seat_id": self.current_seat_id,
            "viewer_seat_id": viewer_seat_id,
            "viewer_role": viewer_seat.role if viewer_seat is not None else "spectator",
            "can_act": can_act,
            "can_double_move": can_double_move,
            "thief_seat_id": self._thief_seat.seat_id,
            "thief_node": exposed_thief_node,
            "last_revealed_node": self.last_revealed_node,
            "last_revealed_round": self.last_revealed_round,
            "thief_move_log": safe_move_log,
            "legal_moves": legal_moves,
            "nodes": [n.as_dict() for n in TRANSIT_NODES],
            "edges": [dict(e) for e in TRANSIT_EDGES],
            "seats": seats_view,
            "finished": self.finished,
            "winner": self.winner,
            "winner_seat_ids": list(self.winner_seat_ids),
            "seq": self.seq,
            "status_text": self.status_text,
            "event_log": [dict(ev) for ev in self.event_log[-12:]],
        }
        if self.finished:
            snap["thief_full_path"] = [dict(p) for p in self._thief_secret_path]
        return snap
