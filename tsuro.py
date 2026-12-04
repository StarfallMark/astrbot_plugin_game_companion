from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

TsuroActor = Literal["human", "bot"]
TsuroPhase = Literal["playing", "finished"]
TsuroWinner = Literal["human", "bot", "draw", ""]
TilePair = tuple[int, int]
TilePairs = tuple[TilePair, TilePair, TilePair, TilePair]

BOARD_SIZE = 6
HAND_SIZE = 3
PORT_COUNT = 8
TOTAL_TILES = 35
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

# Clockwise edge ports on each square tile:
#   Top edge:    0 (top-left),    1 (top-right)
#   Right edge:  2 (right-top),   3 (right-bottom)
#   Bottom edge: 4 (bottom-right),5 (bottom-left)
#   Left edge:   6 (left-bottom), 7 (left-top)
#
# Cross-cell adjacency mapping: exit_port -> (dr, dc, next_entry_port).
# This mapping is a strict geometric involution: stepping forward and stepping
# back across the returned entry port always yields the original cell and port.
CROSS_CELL: dict[int, tuple[int, int, int]] = {
    0: (-1, 0, 5),
    1: (-1, 0, 4),
    2: (0, 1, 7),
    3: (0, 1, 6),
    4: (1, 0, 1),
    5: (1, 0, 0),
    6: (0, -1, 3),
    7: (0, -1, 2),
}

# Curated 180-degree symmetric starting dock presets: ((human_r, human_c, human_port), (bot_r, bot_c, bot_port))
# Human docks on the bottom rim facing inward; Bot docks symmetrically on the top rim facing inward.
SYMMETRIC_START_PRESETS: tuple[
    tuple[tuple[int, int, int], tuple[int, int, int]], ...
] = (
    ((5, 2, 5), (0, 3, 1)),
    ((5, 3, 4), (0, 2, 0)),
    ((5, 1, 4), (0, 4, 0)),
    ((5, 4, 5), (0, 1, 1)),
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _normalize_pairs(pairs: tuple[tuple[int, int], ...] | list[list[int]]) -> TilePairs:
    normalized = sorted((min(int(a), int(b)), max(int(a), int(b))) for a, b in pairs)
    if len(normalized) != 4:
        raise ValueError("星轨板块必须包含 4 组端口连线")
    seen: set[int] = set()
    for a, b in normalized:
        if not (0 <= a < PORT_COUNT and 0 <= b < PORT_COUNT) or a == b:
            raise ValueError("端口编号必须在 0..7 之间且不能自连")
        seen.add(a)
        seen.add(b)
    if len(seen) != PORT_COUNT:
        raise ValueError("星轨板块必须恰好配对全部 8 个端口")
    return (normalized[0], normalized[1], normalized[2], normalized[3])


def rotate_tile(
    pairs: tuple[tuple[int, int], ...] | list[list[int]],
    rotation_steps: int,
) -> TilePairs:
    """Rotate an 8-port tile clockwise by ``rotation_steps * 90°`` (``+2 * k mod 8``)."""
    shift = (int(rotation_steps) % 4) * 2
    rotated = tuple(
        ((int(a) + shift) % PORT_COUNT, (int(b) + shift) % PORT_COUNT)
        for a, b in pairs
    )
    return _normalize_pairs(rotated)


def canonicalize_tile(
    pairs: tuple[tuple[int, int], ...] | list[list[int]],
) -> TilePairs:
    """Return the lexicographically minimal representative of a tile under C4 rotation."""
    return min(rotate_tile(pairs, k) for k in range(4))


def _generate_all_perfect_matchings(ports: tuple[int, ...]) -> list[tuple[TilePair, ...]]:
    if not ports:
        return [()]
    first = ports[0]
    rest = ports[1:]
    result: list[tuple[TilePair, ...]] = []
    for idx, partner in enumerate(rest):
        pair = (first, partner)
        remaining = rest[:idx] + rest[idx + 1 :]
        for tail in _generate_all_perfect_matchings(remaining):
            result.append((pair,) + tail)
    return result


def _build_canonical_tiles() -> tuple[TilePairs, ...]:
    all_matchings = _generate_all_perfect_matchings(tuple(range(PORT_COUNT)))
    unique = sorted({canonicalize_tile(matching) for matching in all_matchings})
    return tuple(unique)


CANONICAL_TILES: tuple[TilePairs, ...] = _build_canonical_tiles()


def port_exit(pairs: TilePairs, entry_port: int) -> int:
    """Given a tile's 4 port pairs and an entry port, return the paired exit port."""
    for a, b in pairs:
        if a == entry_port:
            return b
        if b == entry_port:
            return a
    raise ValueError(f"无效的入口端口：{entry_port}")


def step_across_port(r: int, c: int, exit_port: int) -> tuple[int, int, int]:
    """Step from cell ``(r, c)`` out through ``exit_port`` to ``(nr, nc, next_entry_port)``."""
    dr, dc, next_entry = CROSS_CELL[exit_port]
    return r + dr, c + dc, next_entry


def is_in_bounds(r: int, c: int) -> bool:
    return 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE


def _is_outer_rim_port(r: int, c: int, port: int) -> bool:
    """Check whether ``(r, c, port)`` lies on the outer boundary of the 6x6 board."""
    if not is_in_bounds(r, c) or not (0 <= port < PORT_COUNT):
        return False
    nr, nc, _ = step_across_port(r, c, port)
    return not is_in_bounds(nr, nc)


def _edge_danger_count(r: int, c: int) -> int:
    """Count how many of the 8 ports on ``(r, c)`` lead directly off the board."""
    count = 0
    if r == 0:
        count += 2
    if r == BOARD_SIZE - 1:
        count += 2
    if c == 0:
        count += 2
    if c == BOARD_SIZE - 1:
        count += 2
    return count


def _serialize_pairs(pairs: TilePairs) -> list[list[int]]:
    return [[a, b] for a, b in pairs]


@dataclass(slots=True)
class TsuroShip:
    """Mutable state of one starship gliding along the 6x6 Tsuro starlane board."""

    owner: TsuroActor
    r: int
    c: int
    port: int
    start_r: int
    start_c: int
    start_port: int
    alive: bool = True
    elim_reason: str = ""
    distance: int = 0

    def clone(self) -> TsuroShip:
        return TsuroShip(
            owner=self.owner,
            r=self.r,
            c=self.c,
            port=self.port,
            start_r=self.start_r,
            start_c=self.start_c,
            start_port=self.start_port,
            alive=self.alive,
            elim_reason=self.elim_reason,
            distance=self.distance,
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "owner": self.owner,
            "r": self.r,
            "c": self.c,
            "port": self.port,
            "waiting_cell": [self.r, self.c] if self.alive else None,
            "entry_port": self.port if self.alive else None,
            "alive": self.alive,
            "elim_reason": self.elim_reason,
            "distance": self.distance,
            "start": {
                "r": self.start_r,
                "c": self.start_c,
                "port": self.start_port,
            },
        }


def _advance_ships(
    board: list[list[TilePairs | None]],
    ships: dict[TsuroActor, TsuroShip],
) -> dict[TsuroActor, list[dict[str, Any]]]:
    """Advance both alive ships simultaneously along any chain of placed tiles.

    Handles:
    - Multi-tile chain glides along placed starlanes.
    - Board-edge exits (``elim_reason = "edge"``).
    - Head-on collisions inside the same tile curve (``a_in == b_out and a_out == b_in``).
    - Head-on collisions crossing the same shared cell border in opposite directions.
    - Collisions arriving onto the exact waiting cell & port of a stationary opponent.
    - Cycle guard ensuring guaranteed termination on any board configuration.
    """
    traces: dict[TsuroActor, list[dict[str, Any]]] = {"human": [], "bot": []}
    visited: dict[TsuroActor, set[tuple[int, int, int]]] = {"human": set(), "bot": set()}
    max_steps = BOARD_SIZE * BOARD_SIZE * PORT_COUNT

    for _ in range(max_steps):
        step_plan: dict[TsuroActor, tuple[int, int, int, int, int, int, int]] = {}
        for owner in ("human", "bot"):
            ship = ships[owner]
            if not ship.alive:
                continue
            if not is_in_bounds(ship.r, ship.c):
                continue
            tile_pairs = board[ship.r][ship.c]
            if tile_pairs is None:
                continue
            state_key = (ship.r, ship.c, ship.port)
            if state_key in visited[owner]:
                # Defensive cycle breaker (unreachable in normal legal play).
                ship.alive = False
                ship.elim_reason = "edge"
                continue
            visited[owner].add(state_key)
            in_port = ship.port
            out_port = port_exit(tile_pairs, in_port)
            nr, nc, next_entry = step_across_port(ship.r, ship.c, out_port)
            step_plan[owner] = (ship.r, ship.c, in_port, out_port, nr, nc, next_entry)

        if not step_plan:
            break

        # 1. Check simultaneous head-on collision inside the exact same tile curve
        if "human" in step_plan and "bot" in step_plan:
            hr, hc, h_in, h_out, h_nr, h_nc, h_np = step_plan["human"]
            br, bc, b_in, b_out, b_nr, b_nc, b_np = step_plan["bot"]

            same_curve_head_on = (
                hr == br and hc == bc and h_in == b_out and h_out == b_in
            )
            cross_edge_head_on = (
                h_nr == br and h_nc == bc and h_np == b_out
            )
            if same_curve_head_on:
                for owner, (r, c, p_in, p_out, _nr, _nc, _np) in step_plan.items():
                    ship = ships[owner]
                    ship.distance += 1
                    ship.r, ship.c, ship.port = r, c, p_out
                    ship.alive = False
                    ship.elim_reason = "collision"
                    traces[owner].append(
                        {
                            "r": r,
                            "c": c,
                            "in_port": p_in,
                            "out_port": p_out,
                            "collision": True,
                        }
                    )
                break

            if cross_edge_head_on:
                for owner, (r, c, p_in, p_out, _nr, _nc, _np) in step_plan.items():
                    ship = ships[owner]
                    ship.distance += 1
                    ship.r, ship.c, ship.port = r, c, p_out
                    ship.alive = False
                    ship.elim_reason = "collision"
                    traces[owner].append(
                        {
                            "r": r,
                            "c": c,
                            "in_port": p_in,
                            "out_port": p_out,
                            "collision": True,
                        }
                    )
                break

        # 2. Commit this step for each moving ship
        for owner, (r, c, p_in, p_out, nr, nc, next_entry) in step_plan.items():
            ship = ships[owner]
            ship.distance += 1
            seg: dict[str, Any] = {
                "r": r,
                "c": c,
                "in_port": p_in,
                "out_port": p_out,
            }
            if not is_in_bounds(nr, nc):
                ship.r, ship.c, ship.port = r, c, p_out
                ship.alive = False
                ship.elim_reason = "edge"
                seg["edge_exit"] = True
            else:
                ship.r, ship.c, ship.port = nr, nc, next_entry
            traces[owner].append(seg)

        # 3. Check if both alive ships now occupy the exact same (r, c, port)
        #    (e.g. a moving ship arrived head-on onto the stationary opponent's dock port)
        h_ship = ships["human"]
        b_ship = ships["bot"]
        if (
            h_ship.alive
            and b_ship.alive
            and h_ship.r == b_ship.r
            and h_ship.c == b_ship.c
            and h_ship.port == b_ship.port
        ):
            h_ship.alive = False
            b_ship.alive = False
            h_ship.elim_reason = "collision"
            b_ship.elim_reason = "collision"
            for owner in ("human", "bot"):
                if traces[owner]:
                    traces[owner][-1]["collision"] = True
            break

    return traces


def _resolve_outcome_from_ships(
    ships: dict[TsuroActor, TsuroShip],
    *,
    deck_and_hands_empty: bool = False,
) -> tuple[bool, TsuroWinner, bool, str]:
    """Return ``(finished, winner, draw, end_reason)`` from current ship states."""
    h_ship = ships["human"]
    b_ship = ships["bot"]
    if h_ship.alive and not b_ship.alive:
        return True, "human", False, f"bot_{b_ship.elim_reason or 'eliminated'}"
    if b_ship.alive and not h_ship.alive:
        return True, "bot", False, f"human_{h_ship.elim_reason or 'eliminated'}"
    if not h_ship.alive and not b_ship.alive:
        if h_ship.distance > b_ship.distance:
            return True, "human", False, "both_eliminated_distance"
        if b_ship.distance > h_ship.distance:
            return True, "bot", False, "both_eliminated_distance"
        return True, "draw", True, "both_eliminated_tie"
    if deck_and_hands_empty:
        if h_ship.distance > b_ship.distance:
            return True, "human", False, "deck_exhausted_distance"
        if b_ship.distance > h_ship.distance:
            return True, "bot", False, "deck_exhausted_distance"
        return True, "draw", True, "deck_exhausted_tie"
    return False, "", False, ""


@dataclass(slots=True)
class TsuroGame:
    """Authoritative 1v1 Starlight Tsuro (《星河航道》) 6×6 path-weaving engine.

    Privacy invariants:
    - ``bot_hand`` tiles are NEVER exposed in ``snapshot()`` while the match is active
      (only ``bot_hand_count`` is published).
    - ``human_hand`` tiles are exposed ONLY when ``viewer_is_player=True``.
    """

    difficulty: Difficulty = "normal"
    first_actor: Literal["human", "bot", "random"] = "human"
    seed: int | None = None
    start_preset: int | None = None
    human_start: tuple[int, int, int] | None = None
    bot_start: tuple[int, int, int] | None = None
    phase: TsuroPhase = "playing"
    turn: TsuroActor = "human"
    winner: TsuroWinner = ""
    draw: bool = False
    end_reason: str = ""
    move_count: int = 0
    action_seq: int = 0
    human_distance: int = 0
    bot_distance: int = 0
    last_event: dict[str, Any] | None = None
    last_turn_events: list[dict[str, Any]] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)
    _deck: list[int] = field(default_factory=list, repr=False)
    _human_hand: list[int] = field(default_factory=list, repr=False)
    _bot_hand: list[int] = field(default_factory=list, repr=False)
    _board: list[list[dict[str, Any] | None]] = field(default_factory=list, repr=False)
    _pairs_board: list[list[TilePairs | None]] = field(default_factory=list, repr=False)
    _ships: dict[TsuroActor, TsuroShip] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(self.seed)
            if self.seed is not None
            else random.Random(secrets.randbits(64))
        )

        if self.first_actor == "random":
            starter: TsuroActor = rng.choice(("human", "bot"))
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter

        # Initialize empty 6x6 board
        if not self._board:
            self._board = [[None for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        if not self._pairs_board:
            self._pairs_board = [
                [None for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)
            ]

        # Initialize symmetric outer-edge starting docks
        if self.human_start is not None and self.bot_start is not None:
            h_start = self.human_start
            b_start = self.bot_start
        else:
            if self.start_preset is not None:
                preset_idx = int(self.start_preset) % len(SYMMETRIC_START_PRESETS)
            else:
                preset_idx = rng.randrange(len(SYMMETRIC_START_PRESETS))
            h_start, b_start = SYMMETRIC_START_PRESETS[preset_idx]
            if self.human_start is not None:
                h_start = self.human_start
            if self.bot_start is not None:
                b_start = self.bot_start

        for label, start in (("human", h_start), ("bot", b_start)):
            sr, sc, sp = start
            if not _is_outer_rim_port(sr, sc, sp):
                raise ValueError(f"{label} 初始停泊位必须位于棋盘外缘朝内端口：{start}")
        if h_start == b_start:
            raise ValueError("双方飞船初始停泊端口不能重合")

        self._ships = {
            "human": TsuroShip(
                owner="human",
                r=h_start[0],
                c=h_start[1],
                port=h_start[2],
                start_r=h_start[0],
                start_c=h_start[1],
                start_port=h_start[2],
            ),
            "bot": TsuroShip(
                owner="bot",
                r=b_start[0],
                c=b_start[1],
                port=b_start[2],
                start_r=b_start[0],
                start_c=b_start[1],
                start_port=b_start[2],
            ),
        }

        # Build & shuffle 35-tile deck and deal 3 tiles to each player
        if not self._deck and not self._human_hand and not self._bot_hand:
            deck = list(range(TOTAL_TILES))
            rng.shuffle(deck)
            self._human_hand = [deck.pop() for _ in range(HAND_SIZE)]
            self._bot_hand = [deck.pop() for _ in range(HAND_SIZE)]
            self._deck = deck

    @property
    def finished(self) -> bool:
        return self.phase == "finished" or bool(self.winner) or self.draw

    @property
    def deck_remaining(self) -> int:
        return len(self._deck)

    @property
    def human_hand(self) -> list[int]:
        return list(self._human_hand)

    @property
    def bot_hand_count(self) -> int:
        return len(self._bot_hand)

    def legal_actions(self, actor: TsuroActor | None = None) -> list[dict[str, int]]:
        """Return all legal ``{hand_index, rotation}`` actions for ``actor``."""
        if self.finished:
            return []
        who: TsuroActor = self.turn if actor is None else actor
        hand = self._human_hand if who == "human" else self._bot_hand
        return [
            {"hand_index": idx, "rotation": rot}
            for idx in range(len(hand))
            for rot in range(4)
        ]

    def preview_placement(
        self,
        actor: TsuroActor,
        hand_index: int,
        rotation: int = 0,
    ) -> dict[str, Any]:
        """Pure read-only simulation of placing ``hand[hand_index]`` rotated by ``rotation``."""
        self._validate_placement_args(actor, hand_index, rotation, require_turn=False)
        hand = self._human_hand if actor == "human" else self._bot_hand
        ship = self._ships[actor]
        if not ship.alive:
            raise ValueError("该飞船已出局")
        tile_id = hand[hand_index]
        rotated = rotate_tile(CANONICAL_TILES[tile_id], rotation)

        board_copy = [row[:] for row in self._pairs_board]
        board_copy[ship.r][ship.c] = rotated
        ships_copy: dict[TsuroActor, TsuroShip] = {
            "human": self._ships["human"].clone(),
            "bot": self._ships["bot"].clone(),
        }
        traces = _advance_ships(board_copy, ships_copy)
        return {
            "actor": actor,
            "cell": [ship.r, ship.c],
            "tile_id": tile_id,
            "rotation": rotation % 4,
            "pairs": _serialize_pairs(rotated),
            "move_traces": traces,
            "self_alive": ships_copy[actor].alive,
            "opponent_alive": ships_copy["bot" if actor == "human" else "human"].alive,
            "ships_after": {
                "human": ships_copy["human"].as_dict(),
                "bot": ships_copy["bot"].as_dict(),
            },
        }

    def place_tile(
        self,
        actor: TsuroActor,
        hand_index: int,
        rotation: int = 0,
    ) -> dict[str, Any]:
        """Place one tile from ``actor``'s hand onto their waiting cell and glide both ships."""
        self._validate_placement_args(actor, hand_index, rotation, require_turn=True)
        hand = self._human_hand if actor == "human" else self._bot_hand
        opponent: TsuroActor = "bot" if actor == "human" else "human"
        opp_hand = self._bot_hand if actor == "human" else self._human_hand

        ship = self._ships[actor]
        target_r, target_c = ship.r, ship.c
        if self._pairs_board[target_r][target_c] is not None:
            raise ValueError("目标星域已有航道板块")

        tile_id = hand.pop(hand_index)
        rot = rotation % 4
        rotated = rotate_tile(CANONICAL_TILES[tile_id], rot)

        tile_record = {
            "tile_id": tile_id,
            "rotation": rot,
            "pairs": _serialize_pairs(rotated),
            "placed_by": actor,
        }
        self._board[target_r][target_c] = tile_record
        self._pairs_board[target_r][target_c] = rotated
        self.move_count += 1

        move_traces = _advance_ships(self._pairs_board, self._ships)

        # Refill active player's hand from the 35-tile deck
        drew_tile = False
        if self._deck and len(hand) < HAND_SIZE:
            hand.append(self._deck.pop())
            drew_tile = True

        self.human_distance = self._ships["human"].distance
        self.bot_distance = self._ships["bot"].distance

        deck_and_hands_empty = (
            not self._deck and not self._human_hand and not self._bot_hand
        )
        is_finished, winner, is_draw, reason = _resolve_outcome_from_ships(
            self._ships,
            deck_and_hands_empty=deck_and_hands_empty,
        )

        if is_finished:
            self.phase = "finished"
            self.winner = winner
            self.draw = is_draw
            self.end_reason = reason
        else:
            if opp_hand:
                self.turn = opponent
            elif hand:
                self.turn = actor
            else:
                # Defensive: neither player holds a tile
                _, w2, d2, r2 = _resolve_outcome_from_ships(
                    self._ships, deck_and_hands_empty=True
                )
                self.phase = "finished"
                self.winner = w2
                self.draw = d2
                self.end_reason = r2

        event: dict[str, Any] = {
            "action": "place_tile",
            "actor": actor,
            "placed": {
                "r": target_r,
                "c": target_c,
                "tile_id": tile_id,
                "rotation": rot,
                "pairs": _serialize_pairs(rotated),
            },
            "move_traces": {
                "human": [dict(seg) for seg in move_traces["human"]],
                "bot": [dict(seg) for seg in move_traces["bot"]],
            },
            "drew_tile": drew_tile,
            "ships_after": {
                "human": self._ships["human"].as_dict(),
                "bot": self._ships["bot"].as_dict(),
            },
            "finished": self.finished,
            "winner": self.winner,
            "draw": self.draw,
            "end_reason": self.end_reason,
            "next_turn": self.turn,
        }
        self._record_event(event)
        return dict(event)

    def choose_bot_action(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> dict[str, int]:
        """Choose Bot's next ``{hand_index, rotation}`` using zero-LLM tactical lookahead."""
        if self.finished or self.turn != "bot":
            raise ValueError("现在不是 Bot 的行动回合")
        if not self._bot_hand:
            raise ValueError("Bot 手牌为空，无法放置航道板块")

        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )

        candidates: list[tuple[float, bool, int, int]] = []
        bot_ship = self._ships["bot"]
        br, bc = bot_ship.r, bot_ship.c

        for hand_idx, tile_id in enumerate(self._bot_hand):
            remaining_hand = [
                tid for idx, tid in enumerate(self._bot_hand) if idx != hand_idx
            ]
            # Deduplicate rotationally identical orientations for speed while preserving indices
            seen_pairs: set[TilePairs] = set()
            for rot in range(4):
                rotated = rotate_tile(CANONICAL_TILES[tile_id], rot)
                if rotated in seen_pairs and level != "easy":
                    continue
                seen_pairs.add(rotated)
                score, bot_survives = self._evaluate_bot_candidate(
                    br, bc, rotated, remaining_hand, level
                )
                candidates.append((score, bot_survives, hand_idx, rot))

        if level == "easy":
            safe = [item for item in candidates if item[1]]
            pool = safe if safe else candidates
            pool.sort(key=lambda item: item[0], reverse=True)
            # Pick gently among safe moves (top 65%) so easy is approachable yet avoids clumsy suicide
            if len(pool) > 1 and rng.random() < 0.72:
                cutoff = max(1, (len(pool) * 2 + 2) // 3)
                chosen = rng.choice(pool[:cutoff])
            else:
                chosen = pool[0]
            return {"hand_index": chosen[2], "rotation": chosen[3]}

        best_score = max(item[0] for item in candidates)
        tol = 6.0 if level == "normal" else 0.05
        best_pool = [item for item in candidates if item[0] >= best_score - tol]
        chosen = rng.choice(best_pool)
        return {"hand_index": chosen[2], "rotation": chosen[3]}

    def resign(self, actor: TsuroActor = "human") -> dict[str, Any]:
        """Forfeit the match cleanly."""
        if self.finished:
            raise ValueError("本局星河航道已经结束")
        if actor not in {"human", "bot"}:
            raise ValueError("认输方必须是 human 或 bot")
        self.phase = "finished"
        self.winner = "bot" if actor == "human" else "human"
        self.draw = False
        self.end_reason = f"{actor}_resign"
        event: dict[str, Any] = {
            "action": "resign",
            "actor": actor,
            "finished": True,
            "winner": self.winner,
            "draw": False,
            "end_reason": self.end_reason,
            "next_turn": self.turn,
        }
        self._record_event(event)
        return dict(event)

    def resign_human(self) -> dict[str, Any]:
        """Alias matching other 1v1 engines."""
        return self.resign("human")

    def snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Return privacy-safe Starlight Tsuro state (NEVER leaks ``bot_hand`` while active)."""
        visible_human_hand = (
            [
                {
                    "hand_index": idx,
                    "tile_id": tid,
                    "pairs": _serialize_pairs(CANONICAL_TILES[tid]),
                }
                for idx, tid in enumerate(self._human_hand)
            ]
            if viewer_is_player
            else []
        )
        return {
            "kind": "tsuro",
            "board_size": BOARD_SIZE,
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "end_reason": self.end_reason,
            "difficulty": self.difficulty,
            "move_count": self.move_count,
            "deck_remaining": self.deck_remaining,
            "board": [
                [
                    (
                        {
                            "tile_id": cell["tile_id"],
                            "rotation": cell["rotation"],
                            "pairs": [list(p) for p in cell["pairs"]],
                            "placed_by": cell["placed_by"],
                        }
                        if cell is not None
                        else None
                    )
                    for cell in row
                ]
                for row in self._board
            ],
            "ships": {
                "human": self._ships["human"].as_dict(),
                "bot": self._ships["bot"].as_dict(),
            },
            "human_hand": visible_human_hand,
            "human_hand_count": len(self._human_hand),
            "bot_hand_count": len(self._bot_hand),
            "human_distance": self.human_distance,
            "bot_distance": self.bot_distance,
            "action_seq": self.action_seq,
            "last_event": dict(self.last_event) if self.last_event else None,
            "last_turn_events": [dict(ev) for ev in self.last_turn_events],
            "history": [dict(item) for item in self.history[-36:]],
        }

    def public_snapshot(self, *, viewer_is_player: bool = True) -> dict[str, Any]:
        """Alias for ``snapshot(viewer_is_player=...)``."""
        return self.snapshot(viewer_is_player=viewer_is_player)

    def _validate_placement_args(
        self,
        actor: TsuroActor,
        hand_index: int,
        rotation: int,
        *,
        require_turn: bool,
    ) -> None:
        if self.finished:
            raise ValueError("本局星河航道已经结束")
        if actor not in {"human", "bot"}:
            raise ValueError("行动方必须是 human 或 bot")
        if require_turn and actor != self.turn:
            raise ValueError("现在还没有轮到这一方放置航道板块")
        if not _is_strict_int(hand_index):
            raise ValueError("手牌索引必须是整数")
        hand = self._human_hand if actor == "human" else self._bot_hand
        if not (0 <= hand_index < len(hand)):
            raise ValueError("手牌索引超出范围")
        if not _is_strict_int(rotation) or not (0 <= rotation <= 3):
            raise ValueError("旋转角度必须是 0、1、2 或 3")

    def _evaluate_bot_candidate(
        self,
        br: int,
        bc: int,
        rotated: TilePairs,
        remaining_hand: list[int],
        level: Difficulty,
    ) -> tuple[float, bool]:
        board_copy = [row[:] for row in self._pairs_board]
        board_copy[br][bc] = rotated
        ships_copy: dict[TsuroActor, TsuroShip] = {
            "human": self._ships["human"].clone(),
            "bot": self._ships["bot"].clone(),
        }
        _advance_ships(board_copy, ships_copy)

        h_after = ships_copy["human"]
        b_after = ships_copy["bot"]
        deck_empty = (
            not self._deck and not self._human_hand and not remaining_hand
        )
        ended, winner, is_draw, _ = _resolve_outcome_from_ships(
            ships_copy, deck_and_hands_empty=deck_empty
        )

        if ended:
            if winner == "bot":
                return 100_000.0 + b_after.distance * 10.0, b_after.alive
            if is_draw:
                return -500.0 + b_after.distance * 2.0, b_after.alive
            # Losing outcome: still prefer maximizing distance / delaying death if forced
            return -100_000.0 + b_after.distance * 5.0, b_after.alive

        # Both survived: evaluate positional safety, mobility, and pressure on human!
        score = 0.0

        # 1. Center preference for Bot (farther from edges = vastly safer)
        bot_edge_dist = min(b_after.r, BOARD_SIZE - 1 - b_after.r) + min(
            b_after.c, BOARD_SIZE - 1 - b_after.c
        )
        human_edge_dist = min(h_after.r, BOARD_SIZE - 1 - h_after.r) + min(
            h_after.c, BOARD_SIZE - 1 - h_after.c
        )
        score += bot_edge_dist * 28.0
        score -= _edge_danger_count(b_after.r, b_after.c) * 18.0

        # 2. Reward pushing Human toward outer edges / corners!
        score -= human_edge_dist * 14.0
        score += _edge_danger_count(h_after.r, h_after.c) * 16.0

        # 3. Distance progress (slight tie-breaker & long-voyage reward)
        score += (b_after.distance - h_after.distance) * 3.5

        # 4. Critical Tsuro rule: if Bot lands on the SAME waiting cell as Human,
        #    Human controls the next tile placement for BOTH ships!
        same_waiting_cell = b_after.r == h_after.r and b_after.c == h_after.c
        if same_waiting_cell:
            score -= 65.0 if level == "hard" else 30.0

        # 5. 1-ply future safe-move lookahead for Bot using Bot's remaining hand
        if remaining_hand:
            safe_next = 0
            total_next = 0
            best_next_edge = -999.0
            for next_tid in remaining_hand:
                next_tile = CANONICAL_TILES[next_tid]
                for rot2 in range(4):
                    total_next += 1
                    rot_pairs2 = rotate_tile(next_tile, rot2)
                    b2 = [row[:] for row in board_copy]
                    b2[b_after.r][b_after.c] = rot_pairs2
                    s2 = {
                        "human": h_after.clone(),
                        "bot": b_after.clone(),
                    }
                    _advance_ships(b2, s2)
                    if s2["bot"].alive:
                        safe_next += 1
                        if level == "hard":
                            ed2 = min(
                                s2["bot"].r, BOARD_SIZE - 1 - s2["bot"].r
                            ) + min(s2["bot"].c, BOARD_SIZE - 1 - s2["bot"].c)
                            kill_bonus = 60.0 if not s2["human"].alive else 0.0
                            best_next_edge = max(
                                best_next_edge, ed2 * 10.0 + kill_bonus
                            )
            safe_ratio = safe_next / max(1, total_next)
            score += safe_ratio * (140.0 if level == "hard" else 90.0)
            if safe_next == 0:
                score -= 260.0
            if level == "hard" and best_next_edge > -900.0:
                score += best_next_edge * 0.45

        # 6. Hard 2-ply threat check: if both share waiting cell OR human is near edge,
        #    probe a representative sample of 6 canonical tiles at Human's waiting cell
        if level == "hard":
            human_safe_samples = 0
            human_can_kill_bot = 0
            sample_ids = (0, 5, 11, 17, 23, 30)
            sample_total = 0
            for tid in sample_ids:
                sample_pairs = CANONICAL_TILES[tid]
                for rot_h in range(4):
                    sample_total += 1
                    rot_p = rotate_tile(sample_pairs, rot_h)
                    bh = [row[:] for row in board_copy]
                    bh[h_after.r][h_after.c] = rot_p
                    sh = {
                        "human": h_after.clone(),
                        "bot": b_after.clone(),
                    }
                    _advance_ships(bh, sh)
                    if sh["human"].alive:
                        human_safe_samples += 1
                        if not sh["bot"].alive:
                            human_can_kill_bot += 1
            # Penalize exposing Bot to immediate human counter-kill; reward squeezing Human's survival
            score -= (human_can_kill_bot / max(1, sample_total)) * 220.0
            score += (1.0 - human_safe_samples / max(1, sample_total)) * 125.0

        return score, True

    def _public_state_after(self) -> dict[str, Any]:
        """Compact privacy-safe post-action frame for staged WebUI replay."""
        return {
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "end_reason": self.end_reason,
            "move_count": self.move_count,
            "deck_remaining": self.deck_remaining,
            "human_hand_count": len(self._human_hand),
            "bot_hand_count": len(self._bot_hand),
            "human_distance": self.human_distance,
            "bot_distance": self.bot_distance,
            "ships": {
                "human": self._ships["human"].as_dict(),
                "bot": self._ships["bot"].as_dict(),
            },
        }

    def _record_event(self, event: dict[str, Any]) -> None:
        self.action_seq += 1
        event["seq"] = self.action_seq
        event["state_after"] = self._public_state_after()
        stored = dict(event)
        self.last_event = stored
        if event.get("actor") == "human":
            self.last_turn_events = [stored]
        elif (
            self.last_turn_events
            and self.last_turn_events[0].get("actor") == "human"
        ):
            self.last_turn_events.append(stored)
        else:
            self.last_turn_events = [stored]
        self.history.append(stored)
        del self.history[:-48]
