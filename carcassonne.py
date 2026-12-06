from __future__ import annotations

import random
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

CarcassonnePhase = Literal["place_tile", "place_meeple", "finished"]
EdgeType = Literal["city", "road", "field"]
CenterType = Literal["city", "road", "cloister", "crossroad", "field"]
ZoneId = Literal["N", "E", "S", "W", "C"]

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 4
STARTING_MEEPLES = 7
MAX_EVENTS = 60

DIRS: tuple[Literal["N", "E", "S", "W"], ...] = ("N", "E", "S", "W")
DIR_INDEX: dict[str, int] = {"N": 0, "E": 1, "S": 2, "W": 3}
DIR_OFFSETS: dict[str, tuple[int, int]] = {
    "N": (0, -1),
    "E": (1, 0),
    "S": (0, 1),
    "W": (-1, 0),
}
OPPOSITE_DIR: dict[str, Literal["N", "E", "S", "W"]] = {
    "N": "S",
    "E": "W",
    "S": "N",
    "W": "E",
}
VALID_ZONES: frozenset[str] = frozenset({"N", "E", "S", "W", "C"})

SEAT_COLORS: tuple[str, ...] = ("cyan", "amber", "rose", "emerald")
SEAT_COLOR_LABELS_ZH: dict[str, str] = {
    "cyan": "星蓝",
    "amber": "流金",
    "rose": "绯樱",
    "emerald": "翠曜",
}


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class TileSpec:
    id: str
    kind: str
    name: str
    edges: tuple[EdgeType, EdgeType, EdgeType, EdgeType]  # [N, E, S, W]
    center: CenterType
    shield: bool = False
    city_connected: bool = True
    road_connected: bool = True

    def rotated_edges(self, rotation: int) -> tuple[EdgeType, EdgeType, EdgeType, EdgeType]:
        rot = rotation % 4
        if rot == 0:
            return self.edges
        return (
            self.edges[(0 - rot) % 4],
            self.edges[(1 - rot) % 4],
            self.edges[(2 - rot) % 4],
            self.edges[(3 - rot) % 4],
        )

    def as_dict(self, rotation: int = 0) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "name": self.name,
            "edges": list(self.rotated_edges(rotation)),
            "center": self.center,
            "shield": self.shield,
            "city_connected": self.city_connected,
            "road_connected": self.road_connected,
            "rotation": rotation % 4,
        }


def build_starlight_tiles() -> tuple[TileSpec, list[TileSpec]]:
    """Build the 36 balanced Starlight Carcassonne tiles (1 start tile + 35 deck tiles)."""
    start_tile = TileSpec(
        id="t_00_start",
        kind="city_road_straight",
        name="星门启程",
        edges=("city", "road", "field", "road"),
        center="road",
        shield=False,
        city_connected=True,
        road_connected=True,
    )

    specs: list[tuple[int, str, str, tuple[EdgeType, EdgeType, EdgeType, EdgeType], CenterType, bool, bool, bool]] = [
        # Cloisters (4)
        (2, "cloister", "孤星修院", ("field", "field", "field", "field"), "cloister", False, True, False),
        (2, "cloister_road", "星院通途", ("field", "field", "road", "field"), "cloister", False, True, False),
        # Large Cities (6)
        (1, "city_full_s", "全城星堡", ("city", "city", "city", "city"), "city", True, True, False),
        (1, "city_three_s", "星耀三城", ("city", "city", "field", "city"), "city", True, True, False),
        (1, "city_three", "三面星城", ("city", "city", "field", "city"), "city", False, True, False),
        (1, "city_three_road_s", "星城圣道", ("city", "city", "road", "city"), "city", True, True, False),
        (1, "city_three_road", "星城大道", ("city", "city", "road", "city"), "city", False, True, False),
        (1, "city_corridor_s", "星城长廊", ("field", "city", "field", "city"), "city", True, True, False),
        # Corner & Cap Cities (12)
        (1, "city_corner_s", "圣徽角城", ("city", "city", "field", "field"), "city", True, True, False),
        (2, "city_corner", "角隅星城", ("city", "city", "field", "field"), "city", False, True, False),
        (1, "city_corner_road_s", "圣徽城弯", ("city", "city", "road", "road"), "city", True, True, True),
        (2, "city_corner_road", "城角弯道", ("city", "city", "road", "road"), "city", False, True, True),
        (2, "city_twin_opp", "双峰星城", ("city", "field", "city", "field"), "field", False, False, False),
        (2, "city_cap", "星城关隘", ("city", "field", "field", "field"), "field", False, True, False),
        (2, "city_road_straight", "城下星道", ("city", "road", "field", "road"), "road", False, True, True),
        # City + Curves / Junction / Split Corner (5)
        (1, "city_road_right", "城东弯路", ("city", "road", "road", "field"), "road", False, True, True),
        (1, "city_road_left", "城西弯路", ("city", "field", "road", "road"), "road", False, True, True),
        (1, "city_t_road", "城门三岔", ("city", "road", "road", "road"), "crossroad", False, True, False),
        (2, "city_twin_adj", "双城分角", ("city", "city", "field", "field"), "field", False, False, False),
        # Pure Roads (8)
        (3, "road_straight", "直行星轨", ("road", "field", "road", "field"), "road", False, True, True),
        (3, "road_curve", "曲折星轨", ("field", "field", "road", "road"), "road", False, True, True),
        (1, "road_t", "星轨三岔", ("field", "road", "road", "road"), "crossroad", False, True, False),
        (1, "road_cross", "星穹十字", ("road", "road", "road", "road"), "crossroad", False, True, False),
    ]

    deck: list[TileSpec] = []
    idx = 1
    for count, kind, name, edges, center, shield, city_conn, road_conn in specs:
        for _ in range(count):
            deck.append(
                TileSpec(
                    id=f"t_{idx:02d}_{kind}",
                    kind=kind,
                    name=name,
                    edges=edges,
                    center=center,
                    shield=shield,
                    city_connected=city_conn,
                    road_connected=road_conn,
                )
            )
            idx += 1
    return start_tile, deck


@dataclass(slots=True)
class PlacedMeeple:
    seat_id: str
    seat_index: int
    color: str
    zone: ZoneId

    def as_dict(self) -> dict[str, Any]:
        return {
            "seat_id": self.seat_id,
            "seat_index": self.seat_index,
            "color": self.color,
            "zone": self.zone,
        }


@dataclass(slots=True)
class PlacedTile:
    x: int
    y: int
    spec: TileSpec
    rotation: int
    edges: tuple[EdgeType, EdgeType, EdgeType, EdgeType]
    meeple: PlacedMeeple | None = None

    def zone_feature_type(self, zone: ZoneId) -> Literal["city", "road", "cloister", "none"]:
        if zone == "C":
            if self.spec.center == "cloister":
                return "cloister"
            if self.spec.center == "city":
                return "city"
            if self.spec.center == "road":
                return "road"
            return "none"
        e = self.edges[DIR_INDEX[zone]]
        if e == "city":
            return "city"
        if e == "road":
            return "road"
        return "none"

    def internal_group(self, zone: ZoneId) -> tuple[ZoneId, ...]:
        """Return all zones on this tile belonging to the same feature segment as `zone`."""
        ftype = self.zone_feature_type(zone)
        if ftype == "none":
            return ()
        if ftype == "cloister":
            return ("C",)
        if ftype == "city":
            if self.spec.city_connected:
                group: list[ZoneId] = [d for d in DIRS if self.edges[DIR_INDEX[d]] == "city"]
                if self.spec.center == "city":
                    group.append("C")
                return tuple(group)
            return (zone,)
        # road
        if self.spec.road_connected:
            group = [d for d in DIRS if self.edges[DIR_INDEX[d]] == "road"]
            if self.spec.center == "road":
                group.append("C")
            return tuple(group)
        return (zone,)

    def as_dict(self) -> dict[str, Any]:
        return {
            "x": self.x,
            "y": self.y,
            "id": self.spec.id,
            "kind": self.spec.kind,
            "name": self.spec.name,
            "edges": list(self.edges),
            "center": self.spec.center,
            "shield": self.spec.shield,
            "city_connected": self.spec.city_connected,
            "road_connected": self.spec.road_connected,
            "rotation": self.rotation,
            "meeple": self.meeple.as_dict() if self.meeple is not None else None,
        }


@dataclass(slots=True)
class CarcassonneSeat:
    seat_id: str
    seat_index: int
    visitor_number: int | None
    name: str
    is_ai: bool
    color: str
    persona: str = ""
    score: int = 0
    meeples_left: int = STARTING_MEEPLES
    completed_roads: int = 0
    completed_cities: int = 0
    completed_cloisters: int = 0
    last_action: str = ""


def _parse_seats(players: Sequence[Mapping[str, Any]]) -> list[CarcassonneSeat]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")
    if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"星界卡卡颂需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[CarcassonneSeat] = []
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
        seats.append(
            CarcassonneSeat(
                seat_id=seat_id,
                seat_index=idx,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                color=SEAT_COLORS[idx % len(SEAT_COLORS)],
                persona=persona,
            )
        )
    return seats


class CarcassonneGame:
    """Server-authoritative 2-4 player 《星界卡卡颂》 (Carcassonne) engine."""

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        seed: int | None = None,
        **options: Any,
    ) -> None:
        _ = options
        self.game_type: str = "carcassonne"
        self.seats: list[CarcassonneSeat] = _parse_seats(players)
        self._seat_map: dict[str, CarcassonneSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)

        start_tile, deck = build_starlight_tiles()
        self.total_tiles: int = 1 + len(deck)
        self._rng.shuffle(deck)
        self._deck: list[TileSpec] = deck

        self.board: dict[tuple[int, int], PlacedTile] = {
            (0, 0): PlacedTile(
                x=0,
                y=0,
                spec=start_tile,
                rotation=0,
                edges=start_tile.edges,
            )
        }

        self.phase: CarcassonnePhase = "place_tile"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_seat_ids: list[str] = []
        self._current_index: int = 0
        self.current_tile: TileSpec | None = None
        self.legal_placements: list[dict[str, Any]] = []
        self.last_placed_pos: tuple[int, int] | None = None
        self.legal_meeple_zones: list[ZoneId] = []
        self.event_log: list[dict[str, Any]] = []
        self.status_text: str = ""

        self._draw_next_playable_tile()
        first = self.seats[0]
        tile_name = self.current_tile.name if self.current_tile else "无"
        self.status_text = (
            f"星界卡卡颂开局！起始瓦片已置于 (0, 0)，轮到 {first.name} 拼放【{tile_name}】。"
        )
        self._record_event("start", self.status_text, current_seat_id=first.seat_id)

    # ------------------------------------------------------------------
    # Shared Contract Properties & Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat(self) -> CarcassonneSeat:
        return self.seats[self._current_index]

    @property
    def current_seat_id(self) -> str | None:
        return None if self.finished else self.seats[self._current_index].seat_id

    def seat_for_visitor(self, visitor_number: int | None) -> CarcassonneSeat | None:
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
    # Placement Geometry & Feature Graph Inspection
    # ------------------------------------------------------------------

    def _get_seat(self, seat_id: str) -> CarcassonneSeat:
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

    def _fits_at(self, spec: TileSpec, x: int, y: int, rotation: int) -> bool:
        if (x, y) in self.board:
            return False
        edges = spec.rotated_edges(rotation)
        has_neighbor = False
        for d in DIRS:
            dx, dy = DIR_OFFSETS[d]
            nb = self.board.get((x + dx, y + dy))
            if nb is not None:
                has_neighbor = True
                opp = OPPOSITE_DIR[d]
                if edges[DIR_INDEX[d]] != nb.edges[DIR_INDEX[opp]]:
                    return False
        return has_neighbor

    def _compute_legal_placements(self, spec: TileSpec) -> list[dict[str, Any]]:
        frontier: set[tuple[int, int]] = set()
        for x, y in self.board:
            for dx, dy in DIR_OFFSETS.values():
                pos = (x + dx, y + dy)
                if pos not in self.board:
                    frontier.add(pos)

        placements: list[dict[str, Any]] = []
        for x, y in sorted(frontier, key=lambda p: (p[1], p[0])):
            valid_rots = [rot for rot in range(4) if self._fits_at(spec, x, y, rot)]
            if valid_rots:
                placements.append({"x": x, "y": y, "rotations": valid_rots})
        return placements

    def _draw_next_playable_tile(self) -> bool:
        """Draw from deck until a tile with >=1 legal placement is found; return False if deck empty."""
        while self._deck:
            candidate = self._deck.pop()
            placements = self._compute_legal_placements(candidate)
            if placements:
                self.current_tile = candidate
                self.legal_placements = placements
                return True
            self._record_event(
                "discard_unplayable",
                f"瓦片【{candidate.name}】在当前版图无合法拼位，已自动弃置并重抽。",
            )
        self.current_tile = None
        self.legal_placements = []
        return False

    def _inspect_feature(
        self, start_pos: tuple[int, int], start_zone: ZoneId
    ) -> dict[str, Any]:
        """BFS over a connected road/city/cloister feature starting from (start_pos, start_zone)."""
        start_tile = self.board[start_pos]
        ftype = start_tile.zone_feature_type(start_zone)
        if ftype == "none":
            return {
                "type": "none",
                "completed": False,
                "tiles": set(),
                "shields": 0,
                "meeples": [],
                "nodes": frozenset(),
            }

        if ftype == "cloister":
            cx, cy = start_pos
            neighbors_present = 0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    if (cx + dx, cy + dy) in self.board:
                        neighbors_present += 1
            meeples: list[tuple[tuple[int, int], PlacedMeeple]] = []
            if start_tile.meeple is not None and start_tile.meeple.zone == "C":
                meeples.append((start_pos, start_tile.meeple))
            return {
                "type": "cloister",
                "completed": neighbors_present == 8,
                "tiles": {start_pos},
                "neighbor_count": neighbors_present,
                "shields": 0,
                "meeples": meeples,
                "nodes": frozenset({(start_pos, "C")}),
            }

        # BFS for road or city
        visited: set[tuple[tuple[int, int], ZoneId]] = set()
        queue: deque[tuple[tuple[int, int], ZoneId]] = deque()
        for z in start_tile.internal_group(start_zone):
            node = (start_pos, z)
            visited.add(node)
            queue.append(node)

        tiles_seen: set[tuple[int, int]] = set()
        open_ends = 0
        meeples_found: list[tuple[tuple[int, int], PlacedMeeple]] = []
        meeple_tiles_recorded: set[tuple[int, int]] = set()

        while queue:
            pos, zone = queue.popleft()
            tile = self.board[pos]
            tiles_seen.add(pos)
            if (
                tile.meeple is not None
                and tile.meeple.zone == zone
                and pos not in meeple_tiles_recorded
            ):
                meeples_found.append((pos, tile.meeple))
                meeple_tiles_recorded.add(pos)

            if zone in DIR_OFFSETS:
                dx, dy = DIR_OFFSETS[zone]
                npos = (pos[0] + dx, pos[1] + dy)
                nb = self.board.get(npos)
                if nb is None:
                    open_ends += 1
                else:
                    opp = OPPOSITE_DIR[zone]
                    for nz in nb.internal_group(opp):
                        nnode = (npos, nz)
                        if nnode not in visited:
                            visited.add(nnode)
                            queue.append(nnode)

        shields = 0
        if ftype == "city":
            shields = sum(1 for p in tiles_seen if self.board[p].spec.shield)

        return {
            "type": ftype,
            "completed": open_ends == 0,
            "tiles": tiles_seen,
            "shields": shields,
            "meeples": meeples_found,
            "nodes": frozenset(visited),
        }

    def _compute_legal_meeple_zones(
        self, seat: CarcassonneSeat, pos: tuple[int, int]
    ) -> list[ZoneId]:
        if seat.meeples_left <= 0:
            return []
        tile = self.board[pos]
        zones: list[ZoneId] = []
        candidates: tuple[ZoneId, ...] = ("N", "E", "S", "W", "C")
        for z in candidates:
            ftype = tile.zone_feature_type(z)
            if ftype == "none":
                continue
            info = self._inspect_feature(pos, z)
            if not info["meeples"]:
                zones.append(z)
        return zones

    def _award_feature_points(
        self,
        info: dict[str, Any],
        *,
        is_endgame: bool,
        return_meeples: bool,
    ) -> list[dict[str, Any]]:
        """Award points to seat(s) with meeple majority and optionally return meeples."""
        meeples: list[tuple[tuple[int, int], PlacedMeeple]] = info["meeples"]
        if not meeples:
            return []

        ftype = str(info["type"])
        tile_cnt = len(info["tiles"])
        shields = int(info.get("shields", 0))
        if ftype == "road":
            points = tile_cnt
            label = "星路"
        elif ftype == "city":
            points = (tile_cnt + shields) if is_endgame else (tile_cnt * 2 + shields * 2)
            label = "星城"
        else:  # cloister
            nb_cnt = int(info.get("neighbor_count", 0))
            points = 1 + nb_cnt
            label = "星院"

        counts: dict[str, int] = {}
        for _, m in meeples:
            counts[m.seat_id] = counts.get(m.seat_id, 0) + 1
        max_cnt = max(counts.values())
        winners = [sid for sid, cnt in counts.items() if cnt == max_cnt]

        awards: list[dict[str, Any]] = []
        for sid in winners:
            seat = self._seat_map[sid]
            seat.score += points
            if not is_endgame:
                if ftype == "road":
                    seat.completed_roads += 1
                elif ftype == "city":
                    seat.completed_cities += 1
                else:
                    seat.completed_cloisters += 1
            awards.append(
                {
                    "seat_id": sid,
                    "seat_name": seat.name,
                    "feature": ftype,
                    "label": label,
                    "points": points,
                    "endgame": is_endgame,
                }
            )

        if return_meeples:
            for pos, m in meeples:
                tile = self.board[pos]
                if tile.meeple is m:
                    tile.meeple = None
                    self._seat_map[m.seat_id].meeples_left += 1

        return awards

    def _score_completed_around(self, pos: tuple[int, int]) -> list[dict[str, Any]]:
        """Score any roads/cities touching `pos` and any cloisters within 3x3 of `pos`."""
        awards: list[dict[str, Any]] = []
        scored_node_sets: set[frozenset[tuple[tuple[int, int], ZoneId]]] = set()

        # Check all road/city features on the newly placed tile
        for z in ("N", "E", "S", "W", "C"):
            tile = self.board[pos]
            ftype = tile.zone_feature_type(z)
            if ftype not in ("road", "city"):
                continue
            info = self._inspect_feature(pos, z)
            nodes_key = info["nodes"]
            if nodes_key in scored_node_sets:
                continue
            scored_node_sets.add(nodes_key)
            if info["completed"] and info["meeples"]:
                awards.extend(
                    self._award_feature_points(info, is_endgame=False, return_meeples=True)
                )

        # Check cloisters on pos and all 8 surrounding cells
        px, py = pos
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                cpos = (px + dx, py + dy)
                ctile = self.board.get(cpos)
                if ctile is None or ctile.spec.center != "cloister":
                    continue
                if ctile.meeple is None or ctile.meeple.zone != "C":
                    continue
                info = self._inspect_feature(cpos, "C")
                if info["completed"]:
                    awards.extend(
                        self._award_feature_points(info, is_endgame=False, return_meeples=True)
                    )
        return awards

    def _finish_game_endgame_scoring(self) -> dict[str, Any]:
        """Score all remaining incomplete features with meeples and declare winner."""
        endgame_awards: list[dict[str, Any]] = []
        scored_node_sets: set[frozenset[tuple[tuple[int, int], ZoneId]]] = set()

        for pos, tile in list(self.board.items()):
            if tile.meeple is None:
                continue
            zone = tile.meeple.zone
            info = self._inspect_feature(pos, zone)
            nodes_key = info["nodes"]
            if nodes_key in scored_node_sets:
                continue
            scored_node_sets.add(nodes_key)
            endgame_awards.extend(
                self._award_feature_points(info, is_endgame=True, return_meeples=False)
            )

        self.finished = True
        self.phase = "finished"
        self.current_tile = None
        self.legal_placements = []
        self.legal_meeple_zones = []

        ranked = sorted(
            self.seats,
            key=lambda s: (s.score, s.completed_cities, s.completed_cloisters, s.completed_roads),
            reverse=True,
        )
        top_score = ranked[0].score
        winners = [s for s in ranked if s.score == top_score]
        self.winner_seat_ids = [s.seat_id for s in winners]
        self.winner = self.winner_seat_ids[0] if len(self.winner_seat_ids) == 1 else "draw"
        names = "、".join(f"{s.name}({s.score}分)" for s in winners)
        self.status_text = f"星界卡卡颂 36 块星域拼图完毕！终局计分后胜者：{names}！"
        return self._record_event(
            "finish",
            self.status_text,
            winner=self.winner,
            winner_seat_ids=list(self.winner_seat_ids),
            endgame_awards=endgame_awards,
        )

    def _complete_turn_after_meeple_step(self, pos: tuple[int, int]) -> dict[str, Any]:
        awards = self._score_completed_around(pos)
        score_note = ""
        if awards:
            parts = [f"{a['seat_name']} 封闭{a['label']}+{a['points']}分" for a in awards]
            score_note = "；" + "，".join(parts)

        self.legal_meeple_zones = []
        self._current_index = (self._current_index + 1) % len(self.seats)
        if self._current_index == 0:
            self.round += 1

        if not self._draw_next_playable_tile():
            if score_note:
                self._record_event("score", f"结算完成{score_note}", awards=awards)
            return self._finish_game_endgame_scoring()

        self.phase = "place_tile"
        nxt = self.current_tile
        nxt_name = nxt.name if nxt is not None else ""
        self.status_text = (
            f"回合结算{score_note}。轮到 {self.current_seat.name} 拼放【{nxt_name}】。"
        )
        return self._record_event(
            "turn_complete",
            self.status_text,
            awards=awards,
            next_seat_id=self.current_seat.seat_id,
        )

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
            raise ValueError("星界卡卡颂对局已结束")
        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError(f"当前轮到 {self.current_seat.name} 行动")
        data: Mapping[str, Any] = payload if isinstance(payload, Mapping) else {}
        act = str(action or "").strip()

        if act == "place_tile":
            return self._action_place_tile(seat, data)
        if act == "place_meeple":
            return self._action_place_meeple(seat, data)
        if act == "skip_meeple":
            return self._action_skip_meeple(seat)
        raise ValueError(f"不支持的卡卡颂操作：{act}")

    def _action_place_tile(
        self, seat: CarcassonneSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "place_tile" or self.current_tile is None:
            raise ValueError("当前不在拼放瓦片阶段")
        x_raw = data.get("x")
        y_raw = data.get("y")
        rot_raw = data.get("rotation", 0)
        if not (_is_strict_int(x_raw) and _is_strict_int(y_raw) and _is_strict_int(rot_raw)):
            raise ValueError("坐标与旋转角度必须为整数")
        x, y, rot = int(x_raw), int(y_raw), int(rot_raw) % 4
        if not self._fits_at(self.current_tile, x, y, rot):
            raise ValueError(f"瓦片无法以旋转 {rot} 合法拼放在 ({x}, {y})")

        spec = self.current_tile
        placed = PlacedTile(
            x=x,
            y=y,
            spec=spec,
            rotation=rot,
            edges=spec.rotated_edges(rot),
        )
        self.board[(x, y)] = placed
        self.last_placed_pos = (x, y)
        self.current_tile = None
        self.legal_placements = []

        seat.last_action = f"在 ({x}, {y}) 拼放【{spec.name}】"
        zones = self._compute_legal_meeple_zones(seat, (x, y))
        if zones:
            self.phase = "place_meeple"
            self.legal_meeple_zones = zones
            self.status_text = (
                f"{seat.name} 在 ({x}, {y}) 拼放【{spec.name}】，可派遣星灵米宝或跳过。"
            )
            return self._record_event(
                "place_tile",
                self.status_text,
                seat_id=seat.seat_id,
                x=x,
                y=y,
                rotation=rot,
                tile_id=spec.id,
            )

        self._record_event(
            "place_tile",
            f"{seat.name} 在 ({x}, {y}) 拼放【{spec.name}】。",
            seat_id=seat.seat_id,
            x=x,
            y=y,
            rotation=rot,
            tile_id=spec.id,
        )
        return self._complete_turn_after_meeple_step((x, y))

    def _action_place_meeple(
        self, seat: CarcassonneSeat, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "place_meeple" or self.last_placed_pos is None:
            raise ValueError("当前不在派遣星灵米宝阶段")
        zone_raw = str(data.get("zone") or "").strip().upper()
        if zone_raw not in VALID_ZONES or zone_raw not in self.legal_meeple_zones:
            raise ValueError(f"不可在区域 {zone_raw} 派遣米宝（可能已被占领或无对应地形）")
        if seat.meeples_left <= 0:
            raise ValueError("已无可用星灵米宝")

        zone: ZoneId = zone_raw  # type: ignore[assignment]
        pos = self.last_placed_pos
        tile = self.board[pos]
        seat.meeples_left -= 1
        tile.meeple = PlacedMeeple(
            seat_id=seat.seat_id,
            seat_index=seat.seat_index,
            color=seat.color,
            zone=zone,
        )
        seat.last_action = f"派遣米宝至 ({pos[0]}, {pos[1]}) {zone}"
        self._record_event(
            "place_meeple",
            f"{seat.name} 在 ({pos[0]}, {pos[1]}) 的 {zone} 区域派遣了一名星灵米宝。",
            seat_id=seat.seat_id,
            x=pos[0],
            y=pos[1],
            zone=zone,
        )
        return self._complete_turn_after_meeple_step(pos)

    def _action_skip_meeple(self, seat: CarcassonneSeat) -> dict[str, Any]:
        if self.phase != "place_meeple" or self.last_placed_pos is None:
            raise ValueError("当前不在派遣星灵米宝阶段")
        seat.last_action = "跳过派遣米宝"
        self._record_event(
            "skip_meeple",
            f"{seat.name} 保留星灵米宝未派遣。",
            seat_id=seat.seat_id,
        )
        return self._complete_turn_after_meeple_step(self.last_placed_pos)

    # ------------------------------------------------------------------
    # Smart 0-Token Tactical AI
    # ------------------------------------------------------------------

    def _evaluate_tile_placement(
        self, seat: CarcassonneSeat, spec: TileSpec, x: int, y: int, rot: int
    ) -> float:
        """Temporarily place tile and evaluate immediate scoring/expansion heuristics."""
        pos = (x, y)
        temp = PlacedTile(x=x, y=y, spec=spec, rotation=rot, edges=spec.rotated_edges(rot))
        self.board[pos] = temp
        score = 0.0
        try:
            seen_nodes: set[frozenset[tuple[tuple[int, int], ZoneId]]] = set()
            for z in ("N", "E", "S", "W", "C"):
                ftype = temp.zone_feature_type(z)
                if ftype == "none":
                    continue
                info = self._inspect_feature(pos, z)
                nkey = info["nodes"]
                if nkey in seen_nodes:
                    continue
                seen_nodes.add(nkey)

                own_m = sum(1 for _, m in info["meeples"] if m.seat_id == seat.seat_id)
                opp_m = sum(1 for _, m in info["meeples"] if m.seat_id != seat.seat_id)
                t_cnt = len(info["tiles"])
                sh = int(info.get("shields", 0))

                if ftype == "cloister":
                    nb_cnt = int(info.get("neighbor_count", 0))
                    score += nb_cnt * 1.8 + (4.0 if seat.meeples_left > 0 else 0.0)
                elif info["completed"]:
                    pts = t_cnt if ftype == "road" else (t_cnt * 2 + sh * 2)
                    if own_m > 0 and own_m >= opp_m:
                        score += pts * 3.2 + 4.0
                    elif opp_m > 0 and own_m == 0:
                        score -= pts * 1.4
                    elif own_m == 0 and opp_m == 0 and seat.meeples_left > 0:
                        score += pts * 2.6  # Instant solo claim + free points!
                else:
                    if own_m > 0 and own_m >= opp_m:
                        score += (2.2 if ftype == "city" else 1.2) + sh * 1.5
                    elif opp_m > 0 and own_m == 0 and ftype == "city":
                        score -= 0.8
                    elif own_m == 0 and opp_m == 0 and seat.meeples_left >= 2:
                        score += 1.4 if ftype == "city" else 0.6

            # Bonus for surrounding our own existing cloisters
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nb = self.board.get((x + dx, y + dy))
                    if nb is not None and nb.spec.center == "cloister" and nb.meeple is not None:
                        if nb.meeple.seat_id == seat.seat_id:
                            score += 2.6
                        else:
                            score -= 1.0
        finally:
            del self.board[pos]
        return score + self._rng.uniform(0.0, 0.25)

    def _ai_choose_meeple_zone(self, seat: CarcassonneSeat) -> ZoneId | None:
        if self.last_placed_pos is None or not self.legal_meeple_zones:
            return None
        pos = self.last_placed_pos
        tile = self.board[pos]
        best_zone: ZoneId | None = None
        best_val = 0.0

        # Deduplicate equivalent internal zones so we score each distinct feature once
        seen_nodes: set[frozenset[tuple[tuple[int, int], ZoneId]]] = set()
        for z in self.legal_meeple_zones:
            info = self._inspect_feature(pos, z)
            nkey = info["nodes"]
            if nkey in seen_nodes:
                continue
            seen_nodes.add(nkey)

            ftype = tile.zone_feature_type(z)
            t_cnt = len(info["tiles"])
            sh = int(info.get("shields", 0))
            if info["completed"]:
                # Instant points + meeple returned immediately: ALWAYS take!
                val = 100.0 + (t_cnt if ftype == "road" else (t_cnt * 2 + sh * 2))
            elif ftype == "cloister":
                nb_cnt = int(info.get("neighbor_count", 0))
                val = 14.0 + nb_cnt * 1.2
            elif ftype == "city":
                val = 8.0 + t_cnt * 1.8 + sh * 3.0
                if seat.meeples_left <= 1 and len(self._deck) > 10:
                    val -= 4.5
            else:  # road
                val = 4.5 + t_cnt * 0.9
                if seat.meeples_left <= 2 and len(self._deck) > 10:
                    val -= 5.0
            if val > best_val:
                best_val = val
                best_zone = z

        return best_zone if best_val >= 3.0 else None

    def step_ai(self) -> dict[str, Any] | None:
        if self.finished:
            return None
        seat = self.current_seat
        if not seat.is_ai:
            return None

        if self.phase == "place_tile" and self.current_tile is not None:
            spec = self.current_tile
            best_choice: tuple[int, int, int] | None = None
            best_score = -1e9
            for slot in self.legal_placements:
                x, y = int(slot["x"]), int(slot["y"])
                for rot in slot["rotations"]:
                    sc = self._evaluate_tile_placement(seat, spec, x, y, int(rot))
                    if sc > best_score:
                        best_score = sc
                        best_choice = (x, y, int(rot))
            if best_choice is None:
                return None
            bx, by, brot = best_choice
            return self._action_place_tile(
                seat, {"x": bx, "y": by, "rotation": brot}
            )

        if self.phase == "place_meeple":
            pick = self._ai_choose_meeple_zone(seat)
            if pick is not None:
                return self._action_place_meeple(seat, {"zone": pick})
            return self._action_skip_meeple(seat)

        return None

    # ------------------------------------------------------------------
    # Public Snapshot
    # ------------------------------------------------------------------

    def public_snapshot(
        self, viewer_visitor_number: int | None = None
    ) -> dict[str, Any]:
        viewer_seat = self.seat_for_visitor(viewer_visitor_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        active_seat_id = self.current_seat_id

        xs = [p[0] for p in self.board]
        ys = [p[1] for p in self.board]
        bounds = {
            "min_x": min(xs) if xs else 0,
            "max_x": max(xs) if xs else 0,
            "min_y": min(ys) if ys else 0,
            "max_y": max(ys) if ys else 0,
        }

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "seat_index": seat.seat_index,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "color": seat.color,
                    "color_label": SEAT_COLOR_LABELS_ZH.get(seat.color, seat.color),
                    "score": seat.score,
                    "meeples_left": seat.meeples_left,
                    "max_meeples": STARTING_MEEPLES,
                    "completed_roads": seat.completed_roads,
                    "completed_cities": seat.completed_cities,
                    "completed_cloisters": seat.completed_cloisters,
                    "is_current": (not self.finished and seat.seat_id == active_seat_id),
                    "last_action": seat.last_action,
                }
            )

        tiles_list = [
            tile.as_dict()
            for _, tile in sorted(self.board.items(), key=lambda kv: (kv[0][1], kv[0][0]))
        ]
        can_act = (
            not self.finished
            and viewer_seat is not None
            and viewer_seat.seat_id == active_seat_id
        )

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "current_seat_id": active_seat_id,
            "viewer_seat_id": viewer_seat_id,
            "can_act": can_act,
            "deck_remaining": len(self._deck),
            "total_tiles": self.total_tiles,
            "placed_count": len(self.board),
            "bounds": bounds,
            "tiles": tiles_list,
            "current_tile": (
                self.current_tile.as_dict(0) if self.current_tile is not None else None
            ),
            "legal_placements": [
                {"x": p["x"], "y": p["y"], "rotations": list(p["rotations"])}
                for p in self.legal_placements
            ],
            "last_placed_pos": (
                [self.last_placed_pos[0], self.last_placed_pos[1]]
                if self.last_placed_pos is not None
                else None
            ),
            "legal_meeple_zones": list(self.legal_meeple_zones),
            "seats": seats_view,
            "finished": self.finished,
            "winner": self.winner,
            "winner_seat_ids": list(self.winner_seat_ids),
            "seq": self.seq,
            "status_text": self.status_text,
            "event_log": [dict(ev) for ev in self.event_log[-12:]],
        }
