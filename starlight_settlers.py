from __future__ import annotations

import math
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

SettlersPhase = Literal["roll", "action", "trade_pending", "finished"]
ResourceType = Literal["ore", "crystal", "ether", "grain", "obsidian"]
HexTerrain = Literal["ore", "crystal", "ether", "grain", "obsidian", "void"]

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 4
DEFAULT_TARGET_VP = 8
MAX_ROUNDS_CAP = 40
BANK_TRADE_RATIO = 4
LONGEST_LANE_MIN = 4
LONGEST_LANE_BONUS = 2
MAX_TRADES_PER_TURN = 2
MAX_EVENT_HISTORY = 80
PUBLIC_EVENT_LIMIT = 12

RESOURCES: tuple[ResourceType, ...] = (
    "ore",
    "crystal",
    "ether",
    "grain",
    "obsidian",
)
RESOURCE_SET: frozenset[str] = frozenset(RESOURCES)

RESOURCE_META: dict[str, dict[str, str]] = {
    "ore": {"id": "ore", "name": "星铁", "color": "#94a3b8", "icon": "⛏"},
    "crystal": {"id": "crystal", "name": "晶核", "color": "#38bdf8", "icon": "💎"},
    "ether": {"id": "ether", "name": "以太", "color": "#a855f7", "icon": "✨"},
    "grain": {"id": "grain", "name": "星麦", "color": "#facc15", "icon": "🌾"},
    "obsidian": {"id": "obsidian", "name": "黑曜", "color": "#f43f5e", "icon": "🪨"},
    "void": {"id": "void", "name": "虚空星渊", "color": "#1e293b", "icon": "🕳"},
}

BUILD_COSTS: dict[str, dict[ResourceType, int]] = {
    "lane": {"ore": 1, "obsidian": 1},
    "outpost": {"ore": 1, "obsidian": 1, "grain": 1, "ether": 1},
    "city": {"crystal": 2, "grain": 2},
    "dev": {"crystal": 1, "ether": 1, "grain": 1},
}

SEAT_COLORS: tuple[str, ...] = ("#38bdf8", "#f43f5e", "#facc15", "#10b981")

# Standard 2d6 pip weights (out of 36) for AI heuristic evaluation
DICE_PIPS: dict[int, int] = {
    2: 1,
    3: 2,
    4: 3,
    5: 4,
    6: 5,
    8: 5,
    9: 4,
    10: 3,
    11: 2,
    12: 1,
}

# 16-card Starlight Tech (Development) Deck
DEV_CARD_SPECS: tuple[tuple[str, str, str, int], ...] = (
    ("vp", "星穹丰碑", "立即获得 +1 胜利点！", 5),
    ("plenty", "星际勘探", "立即从星域补给获得 2 份急需星矿。", 4),
    ("lane_boost", "双轨跃迁", "立即获得 1 份星铁与 1 份黑曜（可直接铺设航道）。", 4),
    ("star_grant", "星港贸易令", "立即获得星铁、晶核、星麦各 1 份。", 3),
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(slots=True)
class HexTile:
    hex_id: int
    q: int
    r: int
    x: float
    y: float
    resource: HexTerrain
    number: int | None  # 2..12 excluding 7, or None for void center

    def as_dict(self) -> dict[str, Any]:
        meta = RESOURCE_META[self.resource]
        return {
            "hex_id": self.hex_id,
            "q": self.q,
            "r": self.r,
            "x": round(self.x, 4),
            "y": round(self.y, 4),
            "resource": self.resource,
            "resource_name": meta["name"],
            "color": meta["color"],
            "number": self.number,
            "pips": DICE_PIPS.get(self.number or 0, 0),
        }


@dataclass(slots=True)
class BoardNode:
    node_id: int
    x: float
    y: float
    ring_kind: str  # "center" | "inner_shared" | "outer_tip"
    adj_hex_ids: list[int] = field(default_factory=list)
    adj_node_ids: list[int] = field(default_factory=list)
    adj_edge_ids: list[int] = field(default_factory=list)
    owner_seat_id: str | None = None
    level: int = 0  # 0=empty, 1=outpost (1 VP), 2=star city (2 VP)

    def as_dict(self, seat_names: Mapping[str, str]) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "x": round(self.x, 4),
            "y": round(self.y, 4),
            "adj_hex_ids": list(self.adj_hex_ids),
            "adj_node_ids": list(self.adj_node_ids),
            "adj_edge_ids": list(self.adj_edge_ids),
            "owner_seat_id": self.owner_seat_id,
            "owner_name": (
                seat_names.get(self.owner_seat_id) if self.owner_seat_id else None
            ),
            "level": self.level,
        }


@dataclass(slots=True)
class BoardEdge:
    edge_id: int
    node_a: int
    node_b: int
    owner_seat_id: str | None = None

    def as_dict(self, seat_names: Mapping[str, str]) -> dict[str, Any]:
        return {
            "edge_id": self.edge_id,
            "node_a": self.node_a,
            "node_b": self.node_b,
            "owner_seat_id": self.owner_seat_id,
            "owner_name": (
                seat_names.get(self.owner_seat_id) if self.owner_seat_id else None
            ),
        }


@dataclass(slots=True)
class PendingResourceTrade:
    proposer_seat_id: str
    target_seat_id: str
    give: dict[ResourceType, int]
    want: dict[ResourceType, int]

    def as_dict(self, seat_names: Mapping[str, str]) -> dict[str, Any]:
        return {
            "proposer_seat_id": self.proposer_seat_id,
            "proposer_name": seat_names.get(
                self.proposer_seat_id, self.proposer_seat_id
            ),
            "target_seat_id": self.target_seat_id,
            "target_name": seat_names.get(self.target_seat_id, self.target_seat_id),
            "give": {k: v for k, v in self.give.items() if v > 0},
            "want": {k: v for k, v in self.want.items() if v > 0},
        }


@dataclass(slots=True)
class SettlersSeat:
    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    color: str
    persona: str = ""
    resources: dict[ResourceType, int] = field(
        default_factory=lambda: {r: 0 for r in RESOURCES}
    )
    dev_cards: list[str] = field(default_factory=list)
    vp_bonus: int = 0
    last_action: str = ""

    @property
    def resource_total(self) -> int:
        return sum(self.resources.values())


def _build_hex_board(
    rng: random.Random,
) -> tuple[list[HexTile], list[BoardNode], list[BoardEdge]]:
    """Build exact 19-hex Starlight sector with 24 buildable nodes and 30 star lanes.

    Geometry:
    - 19 pointy-top hexes: Ring 0 (center Void) + Ring 1 (6 hexes) + Ring 2 (12 hexes).
    - The union of the 7 inner hexes (Ring 0 + Ring 1) defines EXACTLY 24 vertices
      and 30 edges, where EVERY node touches 3 hexes and ALL 18 resource hexes touch
      2–6 buildable nodes!
    """
    sqrt3 = math.sqrt(3.0)

    def axial_xy(q: int, r: int) -> tuple[float, float]:
        return (sqrt3 * (q + r * 0.5), 1.5 * r)

    # Generate axial coords grouped by ring and sorted by angle
    ring0 = [(0, 0)]
    ring1: list[tuple[int, int]] = []
    ring2: list[tuple[int, int]] = []
    for q in range(-2, 3):
        for r in range(-2, 3):
            dist = max(abs(q), abs(r), abs(q + r))
            if dist == 1:
                ring1.append((q, r))
            elif dist == 2:
                ring2.append((q, r))

    ring1.sort(key=lambda qr: math.atan2(axial_xy(*qr)[1], axial_xy(*qr)[0]))
    ring2.sort(key=lambda qr: math.atan2(axial_xy(*qr)[1], axial_xy(*qr)[0]))
    all_qr = ring0 + ring1 + ring2  # 1 + 6 + 12 = 19 hexes

    # Balanced resource distribution: 4 crystal, 4 grain, 4 ore, 3 obsidian, 3 ether (18 hexes)
    ring1_resources: list[HexTerrain] = [
        "ore",
        "crystal",
        "ether",
        "grain",
        "obsidian",
        "crystal",
    ]
    ring2_resources: list[HexTerrain] = [
        "ore",
        "ore",
        "ore",
        "obsidian",
        "obsidian",
        "grain",
        "grain",
        "grain",
        "crystal",
        "crystal",
        "ether",
        "ether",
    ]
    rng.shuffle(ring1_resources)
    rng.shuffle(ring2_resources)

    # Number tokens (18 total, classic distribution without 7)
    # Give Ring 1 high-yield tokens so every opening position thrives!
    ring1_tokens = [4, 5, 6, 8, 9, 10]
    ring2_tokens = [2, 3, 3, 4, 5, 6, 8, 9, 10, 11, 11, 12]
    rng.shuffle(ring1_tokens)
    rng.shuffle(ring2_tokens)

    raw_hex_xy = [axial_xy(q, r) for q, r in all_qr]

    # Collect vertices & edges from the 7 inner hexes (indices 0..6)
    def hex_corners(cx: float, cy: float) -> list[tuple[float, float]]:
        pts: list[tuple[float, float]] = []
        for k in range(6):
            ang = math.radians(60 * k - 30)
            pts.append((cx + math.cos(ang), cy + math.sin(ang)))
        return pts

    def vkey(x: float, y: float) -> tuple[int, int]:
        return (int(round(x * 1000)), int(round(y * 1000)))

    node_key_to_id: dict[tuple[int, int], int] = {}
    raw_nodes: list[tuple[float, float]] = []
    edge_pairs_set: set[tuple[int, int]] = set()
    inner_hex_membership: dict[int, set[int]] = {}

    for hid in range(7):
        cx, cy = raw_hex_xy[hid]
        corners = hex_corners(cx, cy)
        corner_ids: list[int] = []
        for vx, vy in corners:
            key = vkey(vx, vy)
            nid = node_key_to_id.get(key)
            if nid is None:
                nid = len(raw_nodes)
                node_key_to_id[key] = nid
                raw_nodes.append((vx, vy))
                inner_hex_membership[nid] = set()
            inner_hex_membership[nid].add(hid)
            corner_ids.append(nid)
        for k in range(6):
            u, v = corner_ids[k], corner_ids[(k + 1) % 6]
            edge_pairs_set.add((min(u, v), max(u, v)))

    # Normalize ALL coordinates uniformly into [0.09, 0.91] preserving aspect ratio
    all_x = [p[0] for p in raw_hex_xy] + [p[0] for p in raw_nodes]
    all_y = [p[1] for p in raw_hex_xy] + [p[1] for p in raw_nodes]
    min_x, max_x = min(all_x) - 1.0, max(all_x) + 1.0
    min_y, max_y = min(all_y) - 1.0, max(all_y) + 1.0
    span = max(max_x - min_x, max_y - min_y)
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)

    def norm_xy(x: float, y: float) -> tuple[float, float]:
        return (
            0.5 + ((x - mid_x) / span) * 0.88,
            0.5 + ((y - mid_y) / span) * 0.88,
        )

    hexes: list[HexTile] = []
    for hid, (q, r) in enumerate(all_qr):
        nx, ny = norm_xy(*raw_hex_xy[hid])
        if hid == 0:
            res: HexTerrain = "void"
            num: int | None = None
        elif hid <= 6:
            res = ring1_resources[hid - 1]
            num = ring1_tokens[hid - 1]
        else:
            res = ring2_resources[hid - 7]
            num = ring2_tokens[hid - 7]
        hexes.append(
            HexTile(
                hex_id=hid,
                q=q,
                r=r,
                x=nx,
                y=ny,
                resource=res,
                number=num,
            )
        )

    # Build nodes with ring_kind classification
    nodes: list[BoardNode] = []
    for nid, (vx, vy) in enumerate(raw_nodes):
        nx, ny = norm_xy(vx, vy)
        in_hexes = inner_hex_membership[nid]
        if 0 in in_hexes:
            rkind = "center"
        elif len(in_hexes) == 2:
            rkind = "inner_shared"
        else:
            rkind = "outer_tip"
        nodes.append(BoardNode(node_id=nid, x=nx, y=ny, ring_kind=rkind))

    # Map every hex (0..18) to its adjacent buildable nodes
    for hid in range(len(all_qr)):
        cx, cy = raw_hex_xy[hid]
        for vx, vy in hex_corners(cx, cy):
            nid = node_key_to_id.get(vkey(vx, vy))
            if nid is not None and hid not in nodes[nid].adj_hex_ids:
                nodes[nid].adj_hex_ids.append(hid)

    # Build sorted edges (exactly 30)
    sorted_pairs = sorted(edge_pairs_set)
    edges: list[BoardEdge] = []
    for eid, (u, v) in enumerate(sorted_pairs):
        edges.append(BoardEdge(edge_id=eid, node_a=u, node_b=v))
        nodes[u].adj_node_ids.append(v)
        nodes[v].adj_node_ids.append(u)
        nodes[u].adj_edge_ids.append(eid)
        nodes[v].adj_edge_ids.append(eid)

    for node in nodes:
        node.adj_hex_ids.sort()
        node.adj_node_ids.sort()
        node.adj_edge_ids.sort()

    return hexes, nodes, edges


def _parse_seats(players: Sequence[Mapping[str, Any]]) -> list[SettlersSeat]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星海拓荒需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")

    seats: list[SettlersSeat] = []
    seen_ids: set[str] = set()
    ai_counter = 0

    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家数据无效")
        is_ai = bool(raw.get("is_ai", False))
        vnum_raw = raw.get("visitor_number")
        visitor_number: int | None
        if vnum_raw is None:
            visitor_number = None
        elif _is_strict_int(vnum_raw):
            visitor_number = int(vnum_raw)
        else:
            raise ValueError(f"第 {idx + 1} 位玩家的 visitor_number 无效")

        explicit_sid = str(raw.get("seat_id") or "").strip()
        if explicit_sid:
            seat_id = explicit_sid
        elif not is_ai and visitor_number is not None:
            seat_id = f"h_{visitor_number}"
        else:
            ai_counter += 1
            seat_id = f"ai_{ai_counter}"

        while seat_id in seen_ids:
            ai_counter += 1
            seat_id = f"ai_{ai_counter}"
        seen_ids.add(seat_id)

        name = str(raw.get("name") or seat_id).strip() or seat_id
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            SettlersSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                color=SEAT_COLORS[idx % len(SEAT_COLORS)],
                persona=persona,
            )
        )
    return seats


class StarlightSettlersGame:
    """Server-authoritative 2–4 player 《星海拓荒》 (Catan-inspired) engine.

    Strict Zero-Cheat Privacy Invariants:
    - ``my_resources`` exposes ONLY the viewing seat's resource counts (spectators get ``{}``).
    - ``seats`` exposes ONLY ``resource_count`` (total cards) — NEVER individual counts!
    - ``legal_actions`` (buildable/tradeable hints) are computed ONLY for ``viewer_seat_id``.
    - Private resource steals (7-roll) and discards NEVER leak specific resource types
      to other players in ``event_log`` or ``status_text``.
    """

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        **options: Any,
    ) -> None:
        seed = options.get("seed")
        target_vp_raw = options.get("target_vp", DEFAULT_TARGET_VP)
        if not _is_strict_int(target_vp_raw) or not (5 <= int(target_vp_raw) <= 12):
            raise ValueError("胜利目标分数必须在 5 到 12 之间")

        self.game_type: str = "starlight_settlers"
        self.seats: list[SettlersSeat] = _parse_seats(players)
        self._seat_map: dict[str, SettlersSeat] = {s.seat_id: s for s in self.seats}
        self._seat_index: dict[str, int] = {
            s.seat_id: i for i, s in enumerate(self.seats)
        }
        self._rng: random.Random = random.Random(seed)
        self.target_vp: int = int(target_vp_raw)

        self.finished: bool = False
        self.winner: str | None = None
        self.winner_seat_ids: list[str] = []
        self.phase: SettlersPhase = "roll"
        self.round: int = 1
        self.seq: int = 0

        self.hexes, self.nodes, self.edges = _build_hex_board(self._rng)

        # Build 16-card Starlight Tech deck
        self._dev_deck: list[dict[str, str]] = []
        for kind, name, desc, count in DEV_CARD_SPECS:
            for i in range(count):
                self._dev_deck.append(
                    {"id": f"{kind}_{i + 1}", "kind": kind, "name": name, "desc": desc}
                )
        self._rng.shuffle(self._dev_deck)

        self.longest_lane_seat_id: str | None = None
        self.longest_lane_length: int = 0
        self.turn_index: int = 0
        self.current_seat_id: str | None = self.seats[0].seat_id
        self.last_dice: list[int] | None = None
        self.last_roll_sum: int | None = None
        self.pending_trade: PendingResourceTrade | None = None
        self._trades_this_turn: int = 0

        self.event_log: list[dict[str, Any]] = []
        self.status_text: str = ""

        self._place_initial_settlements()
        first = self.seats[0]
        self.status_text = (
            f"星海拓荒开局（先达 {self.target_vp} 分胜）！全员已建好初始前哨与航道，"
            f"请 {first.name} 掷骰丰收！"
        )
        self._record_event("start", self.status_text)

    def _place_initial_settlements(self) -> None:
        """Give each player 1 symmetric initial outpost + 1 lane + 3 starting resources."""
        shared_nodes = [n for n in self.nodes if n.ring_kind == "inner_shared"]
        shared_nodes.sort(key=lambda n: math.atan2(n.y - 0.5, n.x - 0.5))
        # Pick well-spaced indices from the 6 inner_shared vertices (all mutually distance >= 3)
        n_players = len(self.seats)
        if n_players == 2:
            pick_indices = [0, 3]
        elif n_players == 3:
            pick_indices = [0, 2, 4]
        else:
            pick_indices = [0, 1, 3, 4]

        for seat, pidx in zip(self.seats, pick_indices):
            node = shared_nodes[pidx % len(shared_nodes)]
            node.owner_seat_id = seat.seat_id
            node.level = 1
            # Pick a perimeter edge heading toward an outer_tip node
            chosen_eid = node.adj_edge_ids[0]
            for eid in node.adj_edge_ids:
                edge = self.edges[eid]
                other_nid = edge.node_b if edge.node_a == node.node_id else edge.node_a
                if self.nodes[other_nid].ring_kind == "outer_tip":
                    chosen_eid = eid
                    break
            self.edges[chosen_eid].owner_seat_id = seat.seat_id

            # Grant 1 starting resource from each adjacent non-void hex (3 cards!)
            for hid in node.adj_hex_ids:
                res = self.hexes[hid].resource
                if res != "void":
                    seat.resources[res] += 1

    # ------------------------------------------------------------------
    # Multiplayer Lobby Contract Helpers
    # ------------------------------------------------------------------

    def seat_for_visitor(self, visitor_number: int | None) -> SettlersSeat | None:
        if visitor_number is None or not _is_strict_int(visitor_number):
            return None
        vnum = int(visitor_number)
        for seat in self.seats:
            if seat.visitor_number == vnum:
                return seat
        return None

    def human_won(self, visitor_number: int | None = None) -> bool:
        if not self.finished:
            return False
        if visitor_number is not None:
            seat = self.seat_for_visitor(visitor_number)
            return seat is not None and seat.seat_id in self.winner_seat_ids
        return any(
            (not s.is_ai) and (s.seat_id in self.winner_seat_ids) for s in self.seats
        )

    def _get_seat(self, seat_id: str) -> SettlersSeat:
        seat = self._seat_map.get(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未知的座位编号：{seat_id}")
        return seat

    def _record_event(
        self, kind: str, text: str, extra: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        self.seq += 1
        entry: dict[str, Any] = {
            "seq": self.seq,
            "round": self.round,
            "kind": kind,
            "text": text,
        }
        if extra:
            entry.update(extra)
        self.event_log.append(entry)
        if len(self.event_log) > MAX_EVENT_HISTORY:
            del self.event_log[: len(self.event_log) - MAX_EVENT_HISTORY]
        return dict(entry)

    # ------------------------------------------------------------------
    # Rules, Scoring & Legality Helpers
    # ------------------------------------------------------------------

    def _can_afford(self, seat: SettlersSeat, cost: Mapping[ResourceType, int]) -> bool:
        return all(seat.resources[r] >= amt for r, amt in cost.items())

    def _pay_cost(self, seat: SettlersSeat, cost: Mapping[ResourceType, int]) -> None:
        for r, amt in cost.items():
            seat.resources[r] -= amt

    def _compute_longest_lane(self, seat_id: str) -> int:
        owned_edges = [e for e in self.edges if e.owner_seat_id == seat_id]
        if not owned_edges:
            return 0
        adj: dict[int, list[tuple[int, int]]] = {}
        for e in owned_edges:
            adj.setdefault(e.node_a, []).append((e.edge_id, e.node_b))
            adj.setdefault(e.node_b, []).append((e.edge_id, e.node_a))

        best = 0
        used: set[int] = set()

        def dfs(curr_node: int, length: int) -> None:
            nonlocal best
            if length > best:
                best = length
            # Cannot continue *through* an opponent's outpost/city after arriving
            if length > 0:
                occ = self.nodes[curr_node].owner_seat_id
                if occ is not None and occ != seat_id:
                    return
            for eid, nxt in adj.get(curr_node, ()):
                if eid in used:
                    continue
                used.add(eid)
                dfs(nxt, length + 1)
                used.remove(eid)

        for start_node in list(adj.keys()):
            dfs(start_node, 0)
        return best

    def _refresh_longest_lane(self) -> str | None:
        """Recompute longest star lane holder; returns announcement note if changed."""
        lengths = {s.seat_id: self._compute_longest_lane(s.seat_id) for s in self.seats}
        cur_holder = self.longest_lane_seat_id
        cur_len = lengths.get(cur_holder, 0) if cur_holder else 0

        if cur_holder is not None and cur_len < LONGEST_LANE_MIN:
            cur_holder = None
            cur_len = 0

        best_seat_id = cur_holder
        best_len = cur_len
        for sid, length in lengths.items():
            if length >= LONGEST_LANE_MIN and length > best_len:
                best_len = length
                best_seat_id = sid

        if best_seat_id != self.longest_lane_seat_id:
            self.longest_lane_seat_id = best_seat_id
            self.longest_lane_length = best_len
            if best_seat_id is not None:
                holder = self._get_seat(best_seat_id)
                return f"{holder.name} 以 {best_len} 段连续航道夺得【最长星路】(+{LONGEST_LANE_BONUS} 分)！"
        elif best_seat_id is not None:
            self.longest_lane_length = best_len
        return None

    def _seat_vp(self, seat: SettlersSeat) -> int:
        board_vp = sum(
            n.level for n in self.nodes if n.owner_seat_id == seat.seat_id
        )
        lane_vp = (
            LONGEST_LANE_BONUS
            if self.longest_lane_seat_id == seat.seat_id
            else 0
        )
        return board_vp + lane_vp + seat.vp_bonus

    def _legal_lane_edges(self, seat_id: str) -> list[int]:
        legal: list[int] = []
        for edge in self.edges:
            if edge.owner_seat_id is not None:
                continue
            connected = False
            for nid in (edge.node_a, edge.node_b):
                node = self.nodes[nid]
                if node.owner_seat_id == seat_id:
                    connected = True
                    break
                if node.owner_seat_id is None:
                    if any(
                        self.edges[aeid].owner_seat_id == seat_id
                        for aeid in node.adj_edge_ids
                    ):
                        connected = True
                        break
            if connected:
                legal.append(edge.edge_id)
        return legal

    def _legal_outpost_nodes(self, seat_id: str) -> list[int]:
        legal: list[int] = []
        for node in self.nodes:
            if node.owner_seat_id is not None:
                continue
            # Distance rule: no adjacent node may be occupied
            if any(
                self.nodes[anid].owner_seat_id is not None
                for anid in node.adj_node_ids
            ):
                continue
            # Must connect to at least one own star lane
            if any(
                self.edges[eid].owner_seat_id == seat_id
                for eid in node.adj_edge_ids
            ):
                legal.append(node.node_id)
        return legal

    def _legal_city_nodes(self, seat_id: str) -> list[int]:
        return [
            n.node_id
            for n in self.nodes
            if n.owner_seat_id == seat_id and n.level == 1
        ]

    def _check_victory(self, actor: SettlersSeat, prefix_text: str) -> dict[str, Any] | None:
        if self._seat_vp(actor) >= self.target_vp:
            return self._finish_game(
                reason=f"{actor.name} 率先达到 {self._seat_vp(actor)} 胜利点",
                prefix_text=prefix_text,
            )
        return None

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def apply_action(
        self,
        seat_id: str,
        action: str,
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("本局星海拓荒已结束")

        seat = self._get_seat(seat_id)
        act = str(action or "").strip().lower()
        data = dict(payload or {})

        if act == "roll":
            return self._handle_roll(seat)
        if act == "build_lane":
            return self._handle_build_lane(seat, data)
        if act == "build_outpost":
            return self._handle_build_outpost(seat, data)
        if act == "upgrade_city":
            return self._handle_upgrade_city(seat, data)
        if act == "buy_dev":
            return self._handle_buy_dev(seat)
        if act == "bank_trade":
            return self._handle_bank_trade(seat, data)
        if act == "offer_trade":
            return self._handle_offer_trade(seat, data)
        if act == "respond_trade":
            return self._handle_respond_trade(seat, data)
        if act == "end_turn":
            return self._handle_end_turn(seat)

        raise ValueError(f"不支持的星海拓荒操作：{action}")

    def _handle_roll(self, seat: SettlersSeat) -> dict[str, Any]:
        if self.phase != "roll" or seat.seat_id != self.current_seat_id:
            raise ValueError("当前不在你的掷骰阶段")

        d1 = self._rng.randint(1, 6)
        d2 = self._rng.randint(1, 6)
        roll_sum = d1 + d2
        self.last_dice = [d1, d2]
        self.last_roll_sum = roll_sum
        self.phase = "action"

        if roll_sum == 7:
            return self._resolve_star_storm(seat, d1, d2)

        # Distribute harvest from matching hexes
        gained_counts: dict[str, int] = {s.seat_id: 0 for s in self.seats}
        for h in self.hexes:
            if h.number != roll_sum or h.resource == "void":
                continue
            res: ResourceType = h.resource
            for node in self.nodes:
                if node.owner_seat_id is not None and h.hex_id in node.adj_hex_ids:
                    owner = self._seat_map[node.owner_seat_id]
                    owner.resources[res] += node.level
                    gained_counts[owner.seat_id] += node.level

        # Anti-dry-streak supply: if active player harvested 0 and holds < 6 cards, grant 1 from own adj hex
        bonus_note = ""
        if gained_counts[seat.seat_id] == 0 and seat.resource_total < 6:
            adj_res = self._seat_adjacent_resources(seat.seat_id)
            if adj_res:
                chosen = self._rng.choice(adj_res)
                seat.resources[chosen] += 1
                gained_counts[seat.seat_id] += 1
                bonus_note = "（触发星港采集补给 +1）"

        harvest_parts = [
            f"{s.name}+{gained_counts[s.seat_id]}"
            for s in self.seats
            if gained_counts[s.seat_id] > 0
        ]
        harvest_str = (
            f"丰收：{'、'.join(harvest_parts)}"
            if harvest_parts
            else "本轮无人触发星矿产出"
        )
        seat.last_action = f"掷出 {roll_sum}"
        self.status_text = (
            f"{seat.name} 掷出 {d1}+{d2}={roll_sum}！{harvest_str}{bonus_note}。"
            f"请 {seat.name} 建造、交易或结束回合。"
        )
        return self._record_event(
            "roll",
            self.status_text,
            {"seat_id": seat.seat_id, "dice": [d1, d2], "roll_sum": roll_sum},
        )

    def _resolve_star_storm(
        self, roller: SettlersSeat, d1: int, d2: int
    ) -> dict[str, Any]:
        """Resolve 7-roll Star Storm WITHOUT leaking specific stolen/discarded resource names."""
        notes: list[str] = [f"{roller.name} 掷出 {d1}+{d2}=7，星云风暴袭来"]

        # Any player with >= 8 cards discards floor(count / 2)
        for s in self.seats:
            if s.resource_total >= 8:
                drop_n = s.resource_total // 2
                for _ in range(drop_n):
                    # Drop from highest-stock resource first
                    max_r = max(RESOURCES, key=lambda r: s.resources[r])
                    s.resources[max_r] -= 1
                notes.append(f"{s.name} 弃置了 {drop_n} 份星矿")

        # Steal 1 random resource from highest-VP opponent who has >= 1 resource
        victims = [
            s
            for s in self.seats
            if s.seat_id != roller.seat_id and s.resource_total > 0
        ]
        if victims:
            victims.sort(key=lambda s: (self._seat_vp(s), s.resource_total), reverse=True)
            victim = victims[0]
            pool: list[ResourceType] = []
            for r in RESOURCES:
                pool.extend([r] * victim.resources[r])
            stolen = self._rng.choice(pool)
            victim.resources[stolen] -= 1
            roller.resources[stolen] += 1
            # STRICT PRIVACY: Do NOT name `stolen` in public event log!
            notes.append(f"{roller.name} 从 {victim.name} 处截获了 1 份星矿")
        else:
            adj_res = self._seat_adjacent_resources(roller.seat_id)
            salvage = self._rng.choice(adj_res) if adj_res else self._rng.choice(RESOURCES)
            roller.resources[salvage] += 1
            notes.append(f"{roller.name} 在星渊中打捞到 1 份补给星矿")

        roller.last_action = "触发 7 点星云风暴"
        self.status_text = "；".join(notes) + f"。请 {roller.name} 继续行动。"
        return self._record_event(
            "storm",
            self.status_text,
            {"seat_id": roller.seat_id, "dice": [d1, d2], "roll_sum": 7},
        )

    def _seat_adjacent_resources(self, seat_id: str) -> list[ResourceType]:
        found: list[ResourceType] = []
        for node in self.nodes:
            if node.owner_seat_id != seat_id:
                continue
            for hid in node.adj_hex_ids:
                res = self.hexes[hid].resource
                if res != "void":
                    found.append(res)
        return found

    def _handle_build_lane(
        self, seat: SettlersSeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "action" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的行动阶段铺设星际航道")

        raw_eid = data.get("edge_id")
        if not _is_strict_int(raw_eid) or not (0 <= int(raw_eid) < len(self.edges)):
            raise ValueError("无效的航道编号 edge_id")
        eid = int(raw_eid)

        if eid not in self._legal_lane_edges(seat.seat_id):
            raise ValueError("该航道已被占用或未与你的前哨/航道相连")
        if not self._can_afford(seat, BUILD_COSTS["lane"]):
            raise ValueError("资源不足，铺设星际航道需要 1 星铁 + 1 黑曜")

        self._pay_cost(seat, BUILD_COSTS["lane"])
        self.edges[eid].owner_seat_id = seat.seat_id
        seat.last_action = f"铺设航道 #{eid}"

        lane_note = self._refresh_longest_lane()
        text = f"{seat.name} 铺设了星际航道 #{eid}。"
        if lane_note:
            text += f" {lane_note}"
        self.status_text = text

        win_ev = self._check_victory(seat, text)
        if win_ev is not None:
            return win_ev
        return self._record_event(
            "build_lane", text, {"seat_id": seat.seat_id, "edge_id": eid}
        )

    def _handle_build_outpost(
        self, seat: SettlersSeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "action" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的行动阶段建造星海前哨")

        raw_nid = data.get("node_id")
        if not _is_strict_int(raw_nid) or not (0 <= int(raw_nid) < len(self.nodes)):
            raise ValueError("无效的节点编号 node_id")
        nid = int(raw_nid)

        if nid not in self._legal_outpost_nodes(seat.seat_id):
            raise ValueError("该节点不可建造前哨（需连接自家航道且与所有已有据点保持至少两步距离）")
        if not self._can_afford(seat, BUILD_COSTS["outpost"]):
            raise ValueError("资源不足，建造前哨需要 1 星铁 + 1 黑曜 + 1 星麦 + 1 以太")

        self._pay_cost(seat, BUILD_COSTS["outpost"])
        self.nodes[nid].owner_seat_id = seat.seat_id
        self.nodes[nid].level = 1
        seat.last_action = f"建造前哨 #{nid}"

        # Placing an outpost can split an opponent's longest lane!
        lane_note = self._refresh_longest_lane()
        text = f"{seat.name} 在星域节点 #{nid} 建成新前哨（+1 分，当前 {self._seat_vp(seat)} 分）！"
        if lane_note:
            text += f" {lane_note}"
        self.status_text = text

        win_ev = self._check_victory(seat, text)
        if win_ev is not None:
            return win_ev
        return self._record_event(
            "build_outpost", text, {"seat_id": seat.seat_id, "node_id": nid}
        )

    def _handle_upgrade_city(
        self, seat: SettlersSeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "action" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的行动阶段升级星穹巨城")

        raw_nid = data.get("node_id")
        if not _is_strict_int(raw_nid) or not (0 <= int(raw_nid) < len(self.nodes)):
            raise ValueError("无效的节点编号 node_id")
        nid = int(raw_nid)

        if nid not in self._legal_city_nodes(seat.seat_id):
            raise ValueError("该节点不是你可升级的星海前哨")
        if not self._can_afford(seat, BUILD_COSTS["city"]):
            raise ValueError("资源不足，升级星穹巨城需要 2 晶核 + 2 星麦")

        self._pay_cost(seat, BUILD_COSTS["city"])
        self.nodes[nid].level = 2
        seat.last_action = f"升级巨城 #{nid}"

        text = (
            f"{seat.name} 将节点 #{nid} 扩建为【星穹巨城】（双倍丰收，+1 分，"
            f"当前 {self._seat_vp(seat)} 分）！"
        )
        self.status_text = text

        win_ev = self._check_victory(seat, text)
        if win_ev is not None:
            return win_ev
        return self._record_event(
            "upgrade_city", text, {"seat_id": seat.seat_id, "node_id": nid}
        )

    def _handle_buy_dev(self, seat: SettlersSeat) -> dict[str, Any]:
        if self.phase != "action" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的行动阶段购买星穹科技卡")
        if not self._dev_deck:
            raise ValueError("星穹科技卡库已抽空")
        if not self._can_afford(seat, BUILD_COSTS["dev"]):
            raise ValueError("资源不足，购买科技卡需要 1 晶核 + 1 以太 + 1 星麦")

        self._pay_cost(seat, BUILD_COSTS["dev"])
        card = self._dev_deck.pop()
        seat.dev_cards.append(card["name"])

        if card["kind"] == "vp":
            seat.vp_bonus += 1
            effect_text = f"获得【{card['name']}】(+1 分，当前 {self._seat_vp(seat)} 分)！"
        elif card["kind"] == "plenty":
            # Give 2 resources that help reach nearest build (city/outpost)
            picks = self._pick_helpful_resources(seat, 2)
            for r in picks:
                seat.resources[r] += 1
            effect_text = f"启用【{card['name']}】，获得 2 份星矿补给！"
        elif card["kind"] == "lane_boost":
            seat.resources["ore"] += 1
            seat.resources["obsidian"] += 1
            effect_text = f"启用【{card['name']}】，获得 2 份航道建材补给！"
        else:  # star_grant
            seat.resources["ore"] += 1
            seat.resources["crystal"] += 1
            seat.resources["grain"] += 1
            effect_text = f"启用【{card['name']}】，获得 3 份星港贸易物资！"

        seat.last_action = f"购买科技【{card['name']}】"
        text = f"{seat.name} 研发星穹科技：{effect_text}"
        self.status_text = text

        win_ev = self._check_victory(seat, text)
        if win_ev is not None:
            return win_ev
        return self._record_event(
            "buy_dev",
            text,
            {"seat_id": seat.seat_id, "card_kind": card["kind"], "card_name": card["name"]},
        )

    def _pick_helpful_resources(
        self, seat: SettlersSeat, count: int
    ) -> list[ResourceType]:
        # Choose rarest/most-needed resources for city/outpost
        priority: list[ResourceType] = ["crystal", "grain", "ore", "obsidian", "ether"]
        picks: list[ResourceType] = []
        temp = dict(seat.resources)
        for _ in range(count):
            r = min(priority, key=lambda k: (temp[k], priority.index(k)))
            temp[r] += 1
            picks.append(r)
        return picks

    def _handle_bank_trade(
        self, seat: SettlersSeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "action" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的行动阶段进行银行 4:1 兑换")

        give = str(data.get("give") or "").strip().lower()
        receive = str(data.get("receive") or "").strip().lower()
        if give not in RESOURCE_SET or receive not in RESOURCE_SET:
            raise ValueError("无效的星矿资源类型")
        if give == receive:
            raise ValueError("兑换的付出与目标资源不能相同")
        give_r: ResourceType = give  # type: ignore[assignment]
        recv_r: ResourceType = receive  # type: ignore[assignment]

        if seat.resources[give_r] < BANK_TRADE_RATIO:
            raise ValueError(
                f"{RESOURCE_META[give_r]['name']}不足 {BANK_TRADE_RATIO} 份，无法向星际银行兑换"
            )

        seat.resources[give_r] -= BANK_TRADE_RATIO
        seat.resources[recv_r] += 1
        seat.last_action = (
            f"银行 4{RESOURCE_META[give_r]['name']}→1{RESOURCE_META[recv_r]['name']}"
        )
        self.status_text = (
            f"{seat.name} 向星际银行以 4 份{RESOURCE_META[give_r]['name']}"
            f"兑换了 1 份{RESOURCE_META[recv_r]['name']}。"
        )
        return self._record_event(
            "bank_trade",
            self.status_text,
            {"seat_id": seat.seat_id, "give": give_r, "receive": recv_r},
        )

    def _parse_resource_bundle(
        self, raw: Any, *, label: str
    ) -> dict[ResourceType, int]:
        if not isinstance(raw, Mapping):
            raise ValueError(f"{label}资源字典格式无效")
        bundle: dict[ResourceType, int] = {r: 0 for r in RESOURCES}
        total = 0
        for key, val in raw.items():
            rk = str(key).strip().lower()
            if rk not in RESOURCE_SET:
                raise ValueError(f"{label}包含未知资源类型：{key}")
            if not _is_strict_int(val) or int(val) < 0:
                raise ValueError(f"{label}资源数量必须为非负整数")
            amt = int(val)
            bundle[rk] = amt  # type: ignore[index]
            total += amt
        if total <= 0:
            raise ValueError(f"{label}资源总量必须大于 0")
        return bundle

    def _format_bundle(self, bundle: Mapping[ResourceType, int]) -> str:
        parts = [
            f"{RESOURCE_META[r]['name']}×{bundle[r]}"
            for r in RESOURCES
            if bundle.get(r, 0) > 0
        ]
        return "、".join(parts) if parts else "无"

    def _handle_offer_trade(
        self, seat: SettlersSeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "action" or seat.seat_id != self.current_seat_id:
            raise ValueError("只能在自己的行动阶段发起玩家交易")
        if self._trades_this_turn >= MAX_TRADES_PER_TURN:
            raise ValueError(f"每回合最多发起 {MAX_TRADES_PER_TURN} 次玩家交易")

        target_id = str(data.get("target_seat_id") or "").strip()
        if not target_id or target_id == seat.seat_id:
            raise ValueError("请选择另一位有效的交易对象")
        target = self._get_seat(target_id)

        give = self._parse_resource_bundle(data.get("give"), label="提供")
        want = self._parse_resource_bundle(data.get("want"), label="索取")

        for r, amt in give.items():
            if seat.resources[r] < amt:
                raise ValueError(
                    f"你持有的{RESOURCE_META[r]['name']}不足 {amt} 份，无法发起交易"
                )

        # Do NOT reveal whether target holds `want` at proposal time (zero-cheat!)
        self._trades_this_turn += 1
        self.pending_trade = PendingResourceTrade(
            proposer_seat_id=seat.seat_id,
            target_seat_id=target.seat_id,
            give=give,
            want=want,
        )
        self.phase = "trade_pending"
        self.current_seat_id = target.seat_id
        seat.last_action = f"向 {target.name} 发起矿产交易"

        self.status_text = (
            f"{seat.name} 向 {target.name} 提出交易：用【{self._format_bundle(give)}】"
            f"换取【{self._format_bundle(want)}】，请 {target.name} 决定接受或拒绝。"
        )
        return self._record_event(
            "trade_offer",
            self.status_text,
            {"proposer_seat_id": seat.seat_id, "target_seat_id": target.seat_id},
        )

    def _handle_respond_trade(
        self, seat: SettlersSeat, data: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "trade_pending" or self.pending_trade is None:
            raise ValueError("当前没有待回复的矿产交易")
        trade = self.pending_trade
        if seat.seat_id != trade.target_seat_id:
            raise ValueError("只有受邀交易对象才能回复该提案")

        accept = bool(data.get("accept", False))
        proposer = self._get_seat(trade.proposer_seat_id)

        if accept:
            for r, amt in trade.want.items():
                if seat.resources[r] < amt:
                    raise ValueError(
                        f"你的{RESOURCE_META[r]['name']}不足 {amt} 份，无法接受该交易"
                    )
            for r, amt in trade.give.items():
                if proposer.resources[r] < amt:
                    raise ValueError("发起方资源已不足，无法成交")

            for r in RESOURCES:
                proposer.resources[r] = (
                    proposer.resources[r] - trade.give[r] + trade.want[r]
                )
                seat.resources[r] = (
                    seat.resources[r] - trade.want[r] + trade.give[r]
                )
            self.pending_trade = None
            self.phase = "action"
            self.current_seat_id = proposer.seat_id
            seat.last_action = "达成矿产交易"
            proposer.last_action = "达成矿产交易"
            self.status_text = (
                f"成交！{proposer.name} 与 {seat.name} 完成星矿交换，"
                f"继续 {proposer.name} 的行动回合。"
            )
            return self._record_event(
                "trade_accept",
                self.status_text,
                {"proposer_seat_id": proposer.seat_id, "target_seat_id": seat.seat_id},
            )

        self.pending_trade = None
        self.phase = "action"
        self.current_seat_id = proposer.seat_id
        seat.last_action = "拒绝矿产交易"
        self.status_text = (
            f"{seat.name} 拒绝了 {proposer.name} 的矿产交易，继续 {proposer.name} 的回合。"
        )
        return self._record_event(
            "trade_reject",
            self.status_text,
            {"proposer_seat_id": proposer.seat_id, "target_seat_id": seat.seat_id},
        )

    def _handle_end_turn(self, seat: SettlersSeat) -> dict[str, Any]:
        if self.phase != "action" or seat.seat_id != self.current_seat_id:
            raise ValueError("当前不在你的行动结束阶段")

        next_idx = (self.turn_index + 1) % len(self.seats)
        if next_idx == 0:
            self.round += 1
            if self.round > MAX_ROUNDS_CAP:
                self.round = MAX_ROUNDS_CAP
                return self._finish_game(
                    reason=f"已达 {MAX_ROUNDS_CAP} 轮拓荒上限",
                    prefix_text=f"{seat.name} 结束回合。",
                )

        self.turn_index = next_idx
        self.phase = "roll"
        self._trades_this_turn = 0
        self.pending_trade = None
        next_seat = self.seats[next_idx]
        self.current_seat_id = next_seat.seat_id
        seat.last_action = seat.last_action or "结束回合"
        self.status_text = (
            f"{seat.name} 结束回合。第 {self.round} 轮，请 {next_seat.name} 掷骰丰收！"
        )
        return self._record_event(
            "next_turn",
            self.status_text,
            {"next_seat_id": next_seat.seat_id},
        )

    def _finish_game(self, *, reason: str, prefix_text: str) -> dict[str, Any]:
        self.finished = True
        self.phase = "finished"
        self.current_seat_id = None
        self.pending_trade = None

        scores = {s.seat_id: self._seat_vp(s) for s in self.seats}
        best_vp = max(scores.values())
        winners = [s for s in self.seats if scores[s.seat_id] == best_vp]
        self.winner_seat_ids = [s.seat_id for s in winners]
        self.winner = (
            self.winner_seat_ids[0] if len(self.winner_seat_ids) == 1 else "draw"
        )
        names = "、".join(s.name for s in winners)
        if len(winners) == 1:
            self.status_text = (
                f"{prefix_text} 拓荒终局（{reason}）：{names} 以 {best_vp} 胜利点加冕星海霸主！"
            )
        else:
            self.status_text = (
                f"{prefix_text} 拓荒终局（{reason}）：{names} 以 {best_vp} 胜利点并列夺魁！"
            )
        return self._record_event(
            "finish",
            self.status_text,
            {"winner": self.winner, "winner_seat_ids": list(self.winner_seat_ids)},
        )

    # ------------------------------------------------------------------
    # Deterministic 0-Token AI (Strictly Zero-Cheat!)
    # ------------------------------------------------------------------

    def _node_pip_score(self, node_id: int) -> float:
        node = self.nodes[node_id]
        score = 0.0
        seen_res: set[str] = set()
        for hid in node.adj_hex_ids:
            h = self.hexes[hid]
            if h.resource == "void":
                continue
            score += DICE_PIPS.get(h.number or 0, 0)
            seen_res.add(h.resource)
        return score + len(seen_res) * 1.2

    def _ai_deficit(
        self, seat: SettlersSeat, cost: Mapping[ResourceType, int]
    ) -> dict[ResourceType, int]:
        return {
            r: max(0, amt - seat.resources[r])
            for r, amt in cost.items()
            if amt > seat.resources[r]
        }

    def step_ai(self) -> dict[str, Any] | None:
        if self.finished or self.current_seat_id is None:
            return None
        seat = self._seat_map[self.current_seat_id]
        if not seat.is_ai:
            return None

        if self.phase == "roll":
            return self.apply_action(seat.seat_id, "roll")

        if self.phase == "trade_pending" and self.pending_trade is not None:
            trade = self.pending_trade
            can_pay = all(
                seat.resources[r] >= amt for r, amt in trade.want.items()
            )
            if not can_pay:
                return self.apply_action(
                    seat.seat_id, "respond_trade", {"accept": False}
                )
            # Accept if receive >= give AND helps reduce deficit for city or outpost
            recv_cnt = sum(trade.give.values())
            give_cnt = sum(trade.want.values())
            before_def = min(
                sum(self._ai_deficit(seat, BUILD_COSTS["city"]).values()),
                sum(self._ai_deficit(seat, BUILD_COSTS["outpost"]).values()),
            )
            sim_res = {
                r: seat.resources[r] - trade.want[r] + trade.give[r]
                for r in RESOURCES
            }
            after_def = min(
                sum(max(0, amt - sim_res[r]) for r, amt in BUILD_COSTS["city"].items()),
                sum(
                    max(0, amt - sim_res[r])
                    for r, amt in BUILD_COSTS["outpost"].items()
                ),
            )
            accept = (recv_cnt > give_cnt) or (
                recv_cnt >= give_cnt and after_def < before_def
            )
            return self.apply_action(
                seat.seat_id, "respond_trade", {"accept": accept}
            )

        if self.phase == "action":
            # 1. Upgrade city (highest pip outpost)
            city_nodes = self._legal_city_nodes(seat.seat_id)
            if city_nodes and self._can_afford(seat, BUILD_COSTS["city"]):
                best_nid = max(city_nodes, key=self._node_pip_score)
                return self.apply_action(
                    seat.seat_id, "upgrade_city", {"node_id": best_nid}
                )

            # 2. Build outpost (highest pip legal node)
            outpost_nodes = self._legal_outpost_nodes(seat.seat_id)
            if outpost_nodes and self._can_afford(seat, BUILD_COSTS["outpost"]):
                best_nid = max(outpost_nodes, key=self._node_pip_score)
                return self.apply_action(
                    seat.seat_id, "build_outpost", {"node_id": best_nid}
                )

            # 3. Build star lane if it unlocks an outpost spot or advances longest lane
            lane_edges = self._legal_lane_edges(seat.seat_id)
            cur_lanes = sum(
                1 for e in self.edges if e.owner_seat_id == seat.seat_id
            )
            want_lane = (not outpost_nodes) or (
                self.longest_lane_seat_id != seat.seat_id and cur_lanes < 6
            )
            if lane_edges and want_lane and self._can_afford(seat, BUILD_COSTS["lane"]):
                best_eid = self._ai_pick_best_lane(seat.seat_id, lane_edges)
                return self.apply_action(
                    seat.seat_id, "build_lane", {"edge_id": best_eid}
                )

            # 4. Buy Starlight Tech card when affordable
            if self._dev_deck and self._can_afford(seat, BUILD_COSTS["dev"]):
                # Prefer saving for city if only 1 crystal/grain away
                city_def = sum(self._ai_deficit(seat, BUILD_COSTS["city"]).values())
                if not (city_nodes and city_def <= 1):
                    return self.apply_action(seat.seat_id, "buy_dev")

            # 5. Bank 4:1 trade for needed resource (or avoid 7-roll overflow)
            bank_move = self._ai_choose_bank_trade(seat, city_nodes, outpost_nodes)
            if bank_move is not None:
                return self.apply_action(seat.seat_id, "bank_trade", bank_move)

            # 6. Offer a fair 1:1 trade to an opponent with >= 2 cards (zero-cheat!)
            if self._trades_this_turn == 0:
                trade_move = self._ai_choose_player_trade(
                    seat, city_nodes, outpost_nodes
                )
                if trade_move is not None:
                    return self.apply_action(seat.seat_id, "offer_trade", trade_move)

            return self.apply_action(seat.seat_id, "end_turn")

        return None

    def _ai_pick_best_lane(self, seat_id: str, legal_edges: list[int]) -> int:
        best_eid = legal_edges[0]
        best_val = -1e9
        for eid in legal_edges:
            e = self.edges[eid]
            score = 0.0
            for nid in (e.node_a, e.node_b):
                node = self.nodes[nid]
                if node.owner_seat_id is None and all(
                    self.nodes[an].owner_seat_id is None for an in node.adj_node_ids
                ):
                    score += self._node_pip_score(nid) + 6.0
            score += self._rng.uniform(0.0, 0.5)
            if score > best_val:
                best_val = score
                best_eid = eid
        return best_eid

    def _ai_choose_bank_trade(
        self,
        seat: SettlersSeat,
        city_nodes: list[int],
        outpost_nodes: list[int],
    ) -> dict[str, str] | None:
        goals: list[Mapping[ResourceType, int]] = []
        if city_nodes:
            goals.append(BUILD_COSTS["city"])
        if outpost_nodes:
            goals.append(BUILD_COSTS["outpost"])
        if self._dev_deck:
            goals.append(BUILD_COSTS["dev"])
        goals.append(BUILD_COSTS["lane"])

        for goal in goals:
            deficit = self._ai_deficit(seat, goal)
            if len(deficit) == 1:
                needed_r = next(iter(deficit.keys()))
                # Find a surplus resource with >= 4 left OVER what goal needs
                for r in RESOURCES:
                    if r == needed_r:
                        continue
                    spare = seat.resources[r] - goal.get(r, 0)
                    if spare >= BANK_TRADE_RATIO:
                        return {"give": r, "receive": needed_r}

        # Prevent 7-storm discard when holding >= 5 of one resource
        for r in RESOURCES:
            if seat.resources[r] >= 5:
                needed = min(
                    (k for k in RESOURCES if k != r),
                    key=lambda k: seat.resources[k],
                )
                return {"give": r, "receive": needed}
        return None

    def _ai_choose_player_trade(
        self,
        seat: SettlersSeat,
        city_nodes: list[int],
        outpost_nodes: list[int],
    ) -> dict[str, Any] | None:
        goal = (
            BUILD_COSTS["city"]
            if city_nodes
            else (BUILD_COSTS["outpost"] if outpost_nodes else BUILD_COSTS["lane"])
        )
        deficit = self._ai_deficit(seat, goal)
        if sum(deficit.values()) != 1:
            return None
        need_r = next(iter(deficit.keys()))
        spare_candidates = [
            r for r in RESOURCES if r != need_r and seat.resources[r] - goal.get(r, 0) >= 1
        ]
        if not spare_candidates:
            return None
        give_r = max(spare_candidates, key=lambda r: seat.resources[r])

        # Strictly use PUBLIC info (resource_total >= 2) to pick a trade partner
        partners = [
            s
            for s in self.seats
            if s.seat_id != seat.seat_id and s.resource_total >= 2
        ]
        if not partners:
            return None
        partner = max(partners, key=lambda s: s.resource_total)
        return {
            "target_seat_id": partner.seat_id,
            "give": {give_r: 1},
            "want": {need_r: 1},
        }

    # ------------------------------------------------------------------
    # Strict Zero-Cheat Public Snapshot
    # ------------------------------------------------------------------

    def public_snapshot(
        self, viewer_visitor_number: int | None = None
    ) -> dict[str, Any]:
        viewer_seat = self.seat_for_visitor(viewer_visitor_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        can_act = (
            not self.finished
            and viewer_seat_id is not None
            and viewer_seat_id == self.current_seat_id
        )

        seat_names = {s.seat_id: s.name for s in self.seats}
        seats_view: list[dict[str, Any]] = []
        for s in self.seats:
            outposts = sum(
                1 for n in self.nodes if n.owner_seat_id == s.seat_id and n.level == 1
            )
            cities = sum(
                1 for n in self.nodes if n.owner_seat_id == s.seat_id and n.level == 2
            )
            lanes = sum(1 for e in self.edges if e.owner_seat_id == s.seat_id)
            seats_view.append(
                {
                    "seat_id": s.seat_id,
                    "visitor_number": s.visitor_number,
                    "name": s.name,
                    "is_ai": s.is_ai,
                    "persona": s.persona,
                    "color": s.color,
                    "vp": self._seat_vp(s),
                    # STRICT ZERO-CHEAT: ONLY total count, NEVER per-resource breakdown!
                    "resource_count": s.resource_total,
                    "outposts_count": outposts,
                    "cities_count": cities,
                    "lanes_count": lanes,
                    "longest_lane_len": self._compute_longest_lane(s.seat_id),
                    "has_longest_lane": self.longest_lane_seat_id == s.seat_id,
                    "dev_cards_count": len(s.dev_cards),
                    "is_current": (not self.finished and s.seat_id == self.current_seat_id),
                    "last_action": s.last_action,
                }
            )

        # STRICT ZERO-CHEAT: `my_resources` & `legal_actions` ONLY for viewer!
        my_resources: dict[str, int] = (
            dict(viewer_seat.resources) if viewer_seat is not None else {}
        )
        my_dev_cards: list[str] = (
            list(viewer_seat.dev_cards) if viewer_seat is not None else []
        )

        legal_actions: dict[str, Any] = {
            "buildable_edges": [],
            "buildable_nodes": [],
            "upgradeable_nodes": [],
            "can_buy_dev": False,
            "bank_tradeable_resources": [],
        }
        if can_act and viewer_seat is not None and self.phase == "action":
            if self._can_afford(viewer_seat, BUILD_COSTS["lane"]):
                legal_actions["buildable_edges"] = self._legal_lane_edges(
                    viewer_seat.seat_id
                )
            if self._can_afford(viewer_seat, BUILD_COSTS["outpost"]):
                legal_actions["buildable_nodes"] = self._legal_outpost_nodes(
                    viewer_seat.seat_id
                )
            if self._can_afford(viewer_seat, BUILD_COSTS["city"]):
                legal_actions["upgradeable_nodes"] = self._legal_city_nodes(
                    viewer_seat.seat_id
                )
            legal_actions["can_buy_dev"] = bool(self._dev_deck) and self._can_afford(
                viewer_seat, BUILD_COSTS["dev"]
            )
            legal_actions["bank_tradeable_resources"] = [
                r for r in RESOURCES if viewer_seat.resources[r] >= BANK_TRADE_RATIO
            ]

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "target_vp": self.target_vp,
            "current_seat_id": self.current_seat_id,
            "viewer_seat_id": viewer_seat_id,
            "can_act": can_act,
            "seats": seats_view,
            "my_resources": my_resources,
            "my_dev_cards": my_dev_cards,
            "hexes": [h.as_dict() for h in self.hexes],
            "nodes": [n.as_dict(seat_names) for n in self.nodes],
            "edges": [e.as_dict(seat_names) for e in self.edges],
            "resources_meta": {k: dict(v) for k, v in RESOURCE_META.items()},
            "build_costs": {k: dict(v) for k, v in BUILD_COSTS.items()},
            "bank_trade_ratio": BANK_TRADE_RATIO,
            "dev_deck_remaining": len(self._dev_deck),
            "longest_lane_seat_id": self.longest_lane_seat_id,
            "longest_lane_length": self.longest_lane_length,
            "dice": list(self.last_dice) if self.last_dice is not None else None,
            "last_roll_sum": self.last_roll_sum,
            "pending_trade": (
                self.pending_trade.as_dict(seat_names)
                if self.pending_trade is not None
                else None
            ),
            "legal_actions": legal_actions,
            "finished": self.finished,
            "winner": self.winner,
            "winner_seat_ids": list(self.winner_seat_ids),
            "seq": self.seq,
            "status_text": self.status_text,
            "event_log": [dict(ev) for ev in self.event_log[-PUBLIC_EVENT_LIMIT:]],
        }
