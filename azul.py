from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from typing import Any, Literal

from .gomoku import Difficulty

AzulActor = Literal["human", "bot"]
AzulWinner = Literal["human", "bot", "draw", ""]
DraftSource = Literal["factory", "center"]
TileColor = Literal["emerald", "amber", "sapphire", "ruby", "amethyst"]

COLORS: tuple[TileColor, ...] = (
    "emerald",
    "amber",
    "sapphire",
    "ruby",
    "amethyst",
)
COLOR_SET: frozenset[str] = frozenset(COLORS)
COLOR_INDEX: dict[TileColor, int] = {color: idx for idx, color in enumerate(COLORS)}

BOARD_SIZE = 5
NUM_FACTORIES = 5
FACTORY_SIZE = 4
TILES_PER_COLOR = 20
TOTAL_TILES = len(COLORS) * TILES_PER_COLOR  # 100
STARTER_TOKEN = "starter"

FLOOR_PENALTIES: tuple[int, ...] = (-1, -1, -2, -2, -2, -3, -3)
MAX_FLOOR = len(FLOOR_PENALTIES)

BONUS_FULL_ROW = 2
BONUS_FULL_COL = 7
BONUS_FULL_COLOR = 10

VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})

# Classic Latin-square 5x5 stained-glass cathedral wall pattern:
# WALL_PATTERN[r][c] = COLORS[(c - r) % 5]
WALL_PATTERN: tuple[tuple[TileColor, ...], ...] = tuple(
    tuple(COLORS[(c - r) % BOARD_SIZE] for c in range(BOARD_SIZE))
    for r in range(BOARD_SIZE)
)


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _opponent_of(actor: AzulActor) -> AzulActor:
    return "bot" if actor == "human" else "human"


def wall_col_for(row: int, color: TileColor) -> int:
    """Return the unique column ``0..4`` where ``color`` belongs on ``WALL_PATTERN[row]``."""
    return (row + COLOR_INDEX[color]) % BOARD_SIZE


def _shuffle_inplace(items: list[Any], rng: random.Random | None = None) -> None:
    if rng is not None:
        rng.shuffle(items)
        return
    for idx in range(len(items) - 1, 0, -1):
        swap = secrets.randbelow(idx + 1)
        items[idx], items[swap] = items[swap], items[idx]


def _sort_tiles(tiles: list[TileColor]) -> list[TileColor]:
    return sorted(tiles, key=lambda c: COLOR_INDEX[c])


@dataclass(slots=True)
class PatternLine:
    """One staging pattern line of capacity 1..5."""

    capacity: int
    color: TileColor | None = None
    count: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "color": self.color,
            "count": self.count,
            "capacity": self.capacity,
        }


@dataclass(slots=True)
class AzulPlayerBoard:
    """Individual mosaic board for one player (Human or Bot)."""

    score: int = 0
    pattern_lines: list[PatternLine] = field(
        default_factory=lambda: [PatternLine(capacity=r + 1) for r in range(BOARD_SIZE)]
    )
    wall: list[list[bool]] = field(
        default_factory=lambda: [
            [False for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)
        ]
    )
    floor: list[str] = field(default_factory=list)

    @property
    def completed_rows(self) -> int:
        return sum(1 for row in self.wall if all(row))

    @property
    def completed_cols(self) -> int:
        return sum(
            1 for c in range(BOARD_SIZE) if all(self.wall[r][c] for r in range(BOARD_SIZE))
        )

    @property
    def completed_colors(self) -> int:
        total = 0
        for color in COLORS:
            if all(self.wall[r][wall_col_for(r, color)] for r in range(BOARD_SIZE)):
                total += 1
        return total

    def has_color_on_wall_row(self, row: int, color: TileColor) -> bool:
        return self.wall[row][wall_col_for(row, color)]

    def can_place_on_line(self, row: int, color: TileColor) -> bool:
        if not (0 <= row < BOARD_SIZE):
            return False
        if self.has_color_on_wall_row(row, color):
            return False
        line = self.pattern_lines[row]
        if line.count >= line.capacity:
            return False
        return line.color is None or line.color == color

    def floor_penalty_total(self) -> int:
        return sum(FLOOR_PENALTIES[: min(len(self.floor), MAX_FLOOR)])

    def score_wall_placement(self, row: int, col: int) -> tuple[int, int, int]:
        """Compute authentic Azul contiguous chain score for placing at ``(row, col)``.

        Returns ``(points, h_chain, v_chain)`` assuming ``(row, col)`` is placed.
        """
        h_chain = 1
        c = col - 1
        while c >= 0 and self.wall[row][c]:
            h_chain += 1
            c -= 1
        c = col + 1
        while c < BOARD_SIZE and self.wall[row][c]:
            h_chain += 1
            c += 1

        v_chain = 1
        r = row - 1
        while r >= 0 and self.wall[r][col]:
            v_chain += 1
            r -= 1
        r = row + 1
        while r < BOARD_SIZE and self.wall[r][col]:
            v_chain += 1
            r += 1

        if h_chain == 1 and v_chain == 1:
            points = 1
        elif h_chain > 1 and v_chain > 1:
            points = h_chain + v_chain
        else:
            points = max(h_chain, v_chain)
        return points, h_chain, v_chain

    def as_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "pattern_lines": [line.as_dict() for line in self.pattern_lines],
            "wall": [row[:] for row in self.wall],
            "floor": list(self.floor),
            "floor_penalty": self.floor_penalty_total(),
            "completed_rows": self.completed_rows,
            "completed_cols": self.completed_cols,
            "completed_colors": self.completed_colors,
        }


@dataclass(slots=True)
class AzulGame:
    """Authoritative 2-Player Stained-Glass Mosaic Drafting (琉璃花窗 · Azul) engine."""

    difficulty: Difficulty = "normal"
    first_actor: Literal["human", "bot", "random"] = "human"
    seed: int | None = None
    round_number: int = 1
    turn: AzulActor = "human"
    next_round_starter: AzulActor = "human"
    winner: AzulWinner = ""
    draw: bool = False
    win_reason: str = ""
    human: AzulPlayerBoard = field(default_factory=AzulPlayerBoard)
    bot: AzulPlayerBoard = field(default_factory=AzulPlayerBoard)
    factories: list[list[TileColor]] = field(default_factory=list)
    center: list[TileColor] = field(default_factory=list)
    center_has_starter: bool = True
    bag: list[TileColor] = field(default_factory=list)
    discard: list[TileColor] = field(default_factory=list)
    action_seq: int = 0
    move_count: int = 0
    last_tiling_events: list[dict[str, Any]] = field(default_factory=list)
    last_floor_penalty_events: list[dict[str, Any]] = field(default_factory=list)
    endgame_bonuses: dict[str, dict[str, int]] | None = None
    last_turn_events: list[dict[str, Any]] = field(default_factory=list)
    last_event: dict[str, Any] | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    _rng: random.Random | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.difficulty not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")
        if self.seed is not None:
            self._rng = random.Random(self.seed)

        if self.first_actor == "random":
            starter: AzulActor = (
                self._rng.choice(("human", "bot"))
                if self._rng is not None
                else secrets.choice(("human", "bot"))
            )
        elif self.first_actor in {"human", "bot"}:
            starter = self.first_actor
        else:
            raise ValueError("先手方必须是 human、bot 或 random")
        self.first_actor = starter
        self.turn = starter
        self.next_round_starter = starter

        if not self.bag and not self.factories and not self.center and not self.discard:
            self.bag = [color for color in COLORS for _ in range(TILES_PER_COLOR)]
            _shuffle_inplace(self.bag, self._rng)
            self._deal_factories()
        elif not self.factories:
            self.factories = [[] for _ in range(NUM_FACTORIES)]

    @property
    def finished(self) -> bool:
        return self.winner != ""

    @property
    def event_seq(self) -> int:
        return self.action_seq

    @property
    def human_completed_rows(self) -> int:
        return self.human.completed_rows

    @property
    def human_completed_cols(self) -> int:
        return self.human.completed_cols

    @property
    def human_completed_colors(self) -> int:
        return self.human.completed_colors

    @property
    def bot_completed_rows(self) -> int:
        return self.bot.completed_rows

    @property
    def bot_completed_cols(self) -> int:
        return self.bot.completed_cols

    @property
    def bot_completed_colors(self) -> int:
        return self.bot.completed_colors

    def board_of(self, actor: AzulActor) -> AzulPlayerBoard:
        return self.human if actor == "human" else self.bot

    def legal_targets(
        self,
        source: DraftSource,
        factory_index: int | None,
        color: TileColor,
        *,
        actor: AzulActor | None = None,
    ) -> list[int]:
        """Return legal ``target_row`` indices (``0..4`` and ``-1`` for floor) for a draft."""
        if self.finished:
            return []
        side: AzulActor = self.turn if actor is None else actor
        if side not in {"human", "bot"} or color not in COLOR_SET:
            return []
        if source == "factory":
            if not _is_strict_int(factory_index):
                return []
            assert factory_index is not None
            if not (0 <= factory_index < NUM_FACTORIES):
                return []
            if color not in self.factories[factory_index]:
                return []
        elif source == "center":
            if color not in self.center:
                return []
        else:
            return []

        board = self.board_of(side)
        targets = [r for r in range(BOARD_SIZE) if board.can_place_on_line(r, color)]
        targets.append(-1)
        return targets

    def all_legal_actions(self, actor: AzulActor | None = None) -> list[dict[str, Any]]:
        """Enumerate every legal draft action dict for ``actor``."""
        if self.finished:
            return []
        side: AzulActor = self.turn if actor is None else actor
        if side not in {"human", "bot"}:
            return []

        board = self.board_of(side)
        actions: list[dict[str, Any]] = []

        for idx, factory in enumerate(self.factories):
            if not factory:
                continue
            for color in COLORS:
                if color not in factory:
                    continue
                for row in range(BOARD_SIZE):
                    if board.can_place_on_line(row, color):
                        actions.append(
                            {
                                "source": "factory",
                                "factory_index": idx,
                                "color": color,
                                "target_row": row,
                            }
                        )
                actions.append(
                    {
                        "source": "factory",
                        "factory_index": idx,
                        "color": color,
                        "target_row": -1,
                    }
                )

        if self.center:
            for color in COLORS:
                if color not in self.center:
                    continue
                for row in range(BOARD_SIZE):
                    if board.can_place_on_line(row, color):
                        actions.append(
                            {
                                "source": "center",
                                "factory_index": None,
                                "color": color,
                                "target_row": row,
                            }
                        )
                actions.append(
                    {
                        "source": "center",
                        "factory_index": None,
                        "color": color,
                        "target_row": -1,
                    }
                )

        return actions

    def draft(
        self,
        actor: AzulActor,
        *,
        source: DraftSource,
        factory_index: int | None = None,
        color: TileColor,
        target_row: int,
    ) -> dict[str, Any]:
        """Draft all tiles of ``color`` from a factory or center and place onto ``target_row``."""
        if self.finished:
            raise ValueError("本局琉璃花窗已经结束")
        if actor not in {"human", "bot"} or actor != self.turn:
            raise ValueError("现在还没有轮到这一方选料")
        if source not in {"factory", "center"}:
            raise ValueError("选料来源必须是 factory 或 center")
        if color not in COLOR_SET:
            raise ValueError(f"未知琉璃颜色：{color}")
        if not _is_strict_int(target_row) or not (-1 <= target_row < BOARD_SIZE):
            raise ValueError("目标行必须是 0..4 或 -1（弃料区）")

        board = self.board_of(actor)
        if target_row >= 0:
            if board.has_color_on_wall_row(target_row, color):
                raise ValueError("该花窗行已经镶嵌过同色琉璃")
            line = board.pattern_lines[target_row]
            if line.count >= line.capacity:
                raise ValueError("该备料槽已满，请选择其他行或放入弃料区")
            if line.color is not None and line.color != color:
                raise ValueError("该备料槽已有其他颜色的琉璃")

        moved_to_center: list[TileColor] = []
        took_starter = False

        if source == "factory":
            if not _is_strict_int(factory_index):
                raise ValueError("工坊编号必须是 0..4 的整数")
            assert factory_index is not None
            if not (0 <= factory_index < NUM_FACTORIES):
                raise ValueError("工坊编号超出 0..4 范围")
            factory = self.factories[factory_index]
            if not factory or color not in factory:
                raise ValueError("该工坊中没有所选颜色的琉璃")
            taken = sum(1 for tile in factory if tile == color)
            moved_to_center = [tile for tile in factory if tile != color]
            self.factories[factory_index] = []
            if moved_to_center:
                self.center = _sort_tiles(self.center + moved_to_center)
        else:
            factory_index = None
            if not self.center or color not in self.center:
                raise ValueError("中央展台没有所选颜色的琉璃")
            taken = sum(1 for tile in self.center if tile == color)
            self.center = [tile for tile in self.center if tile != color]
            if self.center_has_starter:
                self.center_has_starter = False
                self.next_round_starter = actor
                took_starter = True
                if len(board.floor) < MAX_FLOOR:
                    board.floor.append(STARTER_TOKEN)

        placed = 0
        overflow = 0
        if target_row == -1:
            overflow = taken
            self._add_tiles_to_floor(board, color, taken)
        else:
            line = board.pattern_lines[target_row]
            line.color = color
            space = line.capacity - line.count
            placed = min(taken, space)
            overflow = taken - placed
            line.count += placed
            if overflow > 0:
                self._add_tiles_to_floor(board, color, overflow)

        self.move_count += 1
        round_ended = self._is_round_supply_empty()
        if not round_ended:
            self.turn = _opponent_of(actor)

        draft_event: dict[str, Any] = {
            "actor": actor,
            "action_kind": "draft",
            "round_number": self.round_number,
            "source": source,
            "factory_index": factory_index,
            "color": color,
            "taken": taken,
            "target_row": target_row,
            "placed": placed,
            "overflow": overflow,
            "moved_to_center": moved_to_center,
            "took_starter": took_starter,
            "round_ended": round_ended,
            "finished": self.finished,
            "winner": self.winner,
        }
        self._record_event(draft_event, reset_batch=(actor == "human"))

        result = dict(draft_event)
        if round_ended:
            tiling_event = self._resolve_round_end()
            result["tiling_events"] = list(tiling_event["tiling_events"])
            result["floor_penalty_events"] = list(tiling_event["floor_penalty_events"])
            result["endgame_bonuses"] = tiling_event["endgame_bonuses"]
            result["finished"] = self.finished
            result["winner"] = self.winner
            result["next_round_number"] = self.round_number
        else:
            result["tiling_events"] = []
            result["floor_penalty_events"] = []
            result["endgame_bonuses"] = None

        return result

    def resign(self, actor: AzulActor = "human") -> dict[str, Any]:
        """Forfeit the match cleanly for ``actor``."""
        if self.finished:
            raise ValueError("本局琉璃花窗已经结束")
        if actor not in {"human", "bot"}:
            raise ValueError("认输方必须是 human 或 bot")
        self.winner = _opponent_of(actor)
        self.win_reason = "resign"
        event: dict[str, Any] = {
            "actor": actor,
            "action_kind": "resign",
            "round_number": self.round_number,
            "finished": True,
            "winner": self.winner,
            "win_reason": self.win_reason,
        }
        self._record_event(event, reset_batch=(actor == "human"))
        return dict(event)

    def resign_human(self) -> dict[str, Any]:
        """Convenience alias for ``resign('human')``."""
        return self.resign("human")

    def choose_bot_action(
        self,
        difficulty: Difficulty | None = None,
        *,
        seed: int | None = None,
    ) -> dict[str, Any]:
        """Choose a fast tactical Azul draft action (< 20ms) with zero LLM tokens."""
        if self.finished or self.turn != "bot":
            raise ValueError("现在不是 Bot 的回合")
        level: Difficulty = self.difficulty if difficulty is None else difficulty
        if level not in VALID_DIFFICULTIES:
            raise ValueError("难度必须是 easy、normal 或 hard")

        actions = self.all_legal_actions("bot")
        if not actions:
            raise ValueError("Bot 当前没有合法选料动作")

        rng = (
            random.Random(seed)
            if seed is not None
            else random.Random(secrets.randbits(64))
        )
        supply_counts = self._remaining_supply_counts()

        scored: list[tuple[float, dict[str, Any]]] = []
        for act in actions:
            val = self._score_bot_draft(act, level=level, supply_counts=supply_counts)
            scored.append((val, act))

        scored.sort(key=lambda item: item[0], reverse=True)

        if level == "easy":
            pool = scored[: min(4, len(scored))]
            weights = [len(pool) - idx for idx in range(len(pool))]
            return dict(rng.choices([act for _s, act in pool], weights=weights, k=1)[0])

        if level == "normal":
            best = scored[0][0]
            near = [act for val, act in scored if val >= best - 3.5]
            return dict(rng.choice(near))

        # Hard: strictly optimal tactical choice
        return dict(scored[0][1])

    def snapshot(self) -> dict[str, Any]:
        """Return full public Azul state including legal targets & staged replay events."""
        legal_drafts: dict[str, dict[str, list[int]]] = {}
        if not self.finished:
            for idx, factory in enumerate(self.factories):
                if not factory:
                    continue
                color_map: dict[str, list[int]] = {}
                for color in COLORS:
                    if color in factory:
                        color_map[color] = self.legal_targets("factory", idx, color)
                if color_map:
                    legal_drafts[f"factory:{idx}"] = color_map
            if self.center:
                center_map: dict[str, list[int]] = {}
                for color in COLORS:
                    if color in self.center:
                        center_map[color] = self.legal_targets("center", None, color)
                if center_map:
                    legal_drafts["center"] = center_map

        return {
            "kind": "azul",
            "colors": list(COLORS),
            "wall_pattern": [list(row) for row in WALL_PATTERN],
            "floor_penalties": list(FLOOR_PENALTIES),
            "round_number": self.round_number,
            "turn": self.turn,
            "next_round_starter": self.next_round_starter,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "win_reason": self.win_reason,
            "difficulty": self.difficulty,
            "move_count": self.move_count,
            "action_seq": self.action_seq,
            "event_seq": self.action_seq,
            "factories": [list(f) for f in self.factories],
            "center": list(self.center),
            "center_has_starter": self.center_has_starter,
            "bag_count": len(self.bag),
            "discard_count": len(self.discard),
            "human": self.human.as_dict(),
            "bot": self.bot.as_dict(),
            "human_completed_rows": self.human_completed_rows,
            "human_completed_cols": self.human_completed_cols,
            "human_completed_colors": self.human_completed_colors,
            "bot_completed_rows": self.bot_completed_rows,
            "bot_completed_cols": self.bot_completed_cols,
            "bot_completed_colors": self.bot_completed_colors,
            "legal_drafts": legal_drafts,
            "last_tiling_events": [dict(ev) for ev in self.last_tiling_events],
            "last_floor_penalty_events": [
                dict(ev) for ev in self.last_floor_penalty_events
            ],
            "endgame_bonuses": (
                {side: dict(info) for side, info in self.endgame_bonuses.items()}
                if self.endgame_bonuses
                else None
            ),
            "last_turn_events": [dict(ev) for ev in self.last_turn_events],
            "last_event": dict(self.last_event) if self.last_event else None,
            "history": [dict(ev) for ev in self.history[-24:]],
        }

    def public_snapshot(self) -> dict[str, Any]:
        """Alias for ``snapshot()``."""
        return self.snapshot()

    def _is_round_supply_empty(self) -> bool:
        return not self.center and all(not f for f in self.factories)

    def _add_tiles_to_floor(
        self, board: AzulPlayerBoard, color: TileColor, count: int
    ) -> None:
        for _ in range(count):
            if len(board.floor) < MAX_FLOOR:
                board.floor.append(color)
            else:
                self.discard.append(color)

    def _draw_one_tile(self) -> TileColor | None:
        if not self.bag:
            if not self.discard:
                return None
            self.bag = list(self.discard)
            self.discard = []
            _shuffle_inplace(self.bag, self._rng)
        return self.bag.pop()

    def _deal_factories(self) -> None:
        self.factories = []
        for _ in range(NUM_FACTORIES):
            pile: list[TileColor] = []
            for _ in range(FACTORY_SIZE):
                tile = self._draw_one_tile()
                if tile is None:
                    break
                pile.append(tile)
            self.factories.append(_sort_tiles(pile))
        self.center = []
        self.center_has_starter = True

    def _resolve_round_end(self) -> dict[str, Any]:
        tiling_events: list[dict[str, Any]] = []
        floor_penalty_events: list[dict[str, Any]] = []
        resolved_round = self.round_number

        for side in ("human", "bot"):
            board = self.board_of(side)
            for row in range(BOARD_SIZE):
                line = board.pattern_lines[row]
                if line.color is None or line.count < line.capacity:
                    continue
                color = line.color
                col = wall_col_for(row, color)
                board.wall[row][col] = True
                points, h_chain, v_chain = board.score_wall_placement(row, col)
                board.score += points

                # 1 tile stays on wall; remaining (capacity - 1) tiles return to discard
                if line.capacity > 1:
                    self.discard.extend([color] * (line.capacity - 1))
                line.color = None
                line.count = 0

                completed_row = all(board.wall[row])
                completed_col = all(board.wall[r][col] for r in range(BOARD_SIZE))
                completed_color = all(
                    board.wall[r][wall_col_for(r, color)] for r in range(BOARD_SIZE)
                )
                tiling_events.append(
                    {
                        "actor": side,
                        "row": row,
                        "col": col,
                        "color": color,
                        "points": points,
                        "h_chain": h_chain,
                        "v_chain": v_chain,
                        "completed_row": completed_row,
                        "completed_col": completed_col,
                        "completed_color": completed_color,
                        "score_after": board.score,
                    }
                )

            # Resolve floor penalties for this side
            floor_items = list(board.floor)
            penalty = board.floor_penalty_total()
            score_before = board.score
            board.score = max(0, board.score + penalty)
            for item in floor_items:
                if item != STARTER_TOKEN and item in COLOR_SET:
                    self.discard.append(item)  # type: ignore[arg-type]
            board.floor = []
            floor_penalty_events.append(
                {
                    "actor": side,
                    "items": floor_items,
                    "penalty": penalty,
                    "score_before": score_before,
                    "score_after": board.score,
                }
            )

        game_ended = self.human.completed_rows > 0 or self.bot.completed_rows > 0
        bonuses: dict[str, dict[str, int]] | None = None

        if game_ended:
            bonuses = {}
            for side in ("human", "bot"):
                board = self.board_of(side)
                rows_done = board.completed_rows
                cols_done = board.completed_cols
                colors_done = board.completed_colors
                row_pts = rows_done * BONUS_FULL_ROW
                col_pts = cols_done * BONUS_FULL_COL
                color_pts = colors_done * BONUS_FULL_COLOR
                total_bonus = row_pts + col_pts + color_pts
                board.score += total_bonus
                bonuses[side] = {
                    "rows": rows_done,
                    "cols": cols_done,
                    "colors": colors_done,
                    "row_bonus": row_pts,
                    "col_bonus": col_pts,
                    "color_bonus": color_pts,
                    "total_bonus": total_bonus,
                    "final_score": board.score,
                }

            self.endgame_bonuses = bonuses
            if self.human.score > self.bot.score:
                self.winner = "human"
                self.win_reason = "higher_score"
            elif self.bot.score > self.human.score:
                self.winner = "bot"
                self.win_reason = "higher_score"
            elif self.human.completed_rows > self.bot.completed_rows:
                self.winner = "human"
                self.win_reason = "tiebreaker_rows"
            elif self.bot.completed_rows > self.human.completed_rows:
                self.winner = "bot"
                self.win_reason = "tiebreaker_rows"
            else:
                self.winner = "draw"
                self.draw = True
                self.win_reason = "tie"
        else:
            self.round_number += 1
            self.turn = self.next_round_starter
            self._deal_factories()

        self.last_tiling_events = tiling_events
        self.last_floor_penalty_events = floor_penalty_events

        tiling_event: dict[str, Any] = {
            "actor": "system",
            "action_kind": "round_tiling",
            "round_number": resolved_round,
            "next_round_number": self.round_number,
            "tiling_events": tiling_events,
            "floor_penalty_events": floor_penalty_events,
            "endgame_bonuses": bonuses,
            "game_ended": game_ended,
            "finished": self.finished,
            "winner": self.winner,
            "win_reason": self.win_reason,
            "next_turn": self.turn,
        }
        self._record_event(tiling_event, reset_batch=False)
        return tiling_event

    def _compact_state(self) -> dict[str, Any]:
        return {
            "round_number": self.round_number,
            "turn": self.turn,
            "next_round_starter": self.next_round_starter,
            "winner": self.winner,
            "draw": self.draw,
            "finished": self.finished,
            "factories": [list(f) for f in self.factories],
            "center": list(self.center),
            "center_has_starter": self.center_has_starter,
            "bag_count": len(self.bag),
            "discard_count": len(self.discard),
            "human": self.human.as_dict(),
            "bot": self.bot.as_dict(),
        }

    def _record_event(self, event: dict[str, Any], *, reset_batch: bool) -> None:
        self.action_seq += 1
        event["seq"] = self.action_seq
        event["state_after"] = self._compact_state()
        copied = dict(event)
        if reset_batch or not self.last_turn_events:
            self.last_turn_events = [copied]
        else:
            self.last_turn_events.append(copied)
        self.last_event = copied
        self.history.append(copied)
        del self.history[:-48]

    def _remaining_supply_counts(self) -> dict[TileColor, int]:
        counts: dict[TileColor, int] = {color: 0 for color in COLORS}
        for factory in self.factories:
            for tile in factory:
                counts[tile] += 1
        for tile in self.center:
            counts[tile] += 1
        return counts

    @staticmethod
    def _marginal_floor_penalty(current_len: int, added: int) -> int:
        if added <= 0:
            return 0
        before = sum(FLOOR_PENALTIES[: min(current_len, MAX_FLOOR)])
        after = sum(FLOOR_PENALTIES[: min(current_len + added, MAX_FLOOR)])
        return after - before  # <= 0

    def _score_bot_draft(
        self,
        act: dict[str, Any],
        *,
        level: Difficulty,
        supply_counts: dict[TileColor, int],
    ) -> float:
        source: DraftSource = act["source"]
        f_idx: int | None = act["factory_index"]
        color: TileColor = act["color"]
        target_row: int = act["target_row"]

        if source == "factory":
            assert f_idx is not None
            pile = self.factories[f_idx]
            taken = sum(1 for t in pile if t == color)
            leftovers = [t for t in pile if t != color]
            takes_starter = False
        else:
            taken = sum(1 for t in self.center if t == color)
            leftovers = []
            takes_starter = self.center_has_starter

        bot = self.bot
        human = self.human
        floor_added = 1 if takes_starter else 0
        score = 0.0

        if target_row == -1:
            floor_added += taken
            score -= 22.0 + taken * 3.0
        else:
            line = bot.pattern_lines[target_row]
            space = line.capacity - line.count
            placed = min(taken, space)
            overflow = taken - placed
            floor_added += overflow

            col = wall_col_for(target_row, color)
            wall_pts, _h, _v = bot.score_wall_placement(target_row, col)
            will_complete = (line.count + placed) == line.capacity

            # Progress value + wall adjacency preview
            score += placed * 7.5 + wall_pts * (13.0 if will_complete else 4.2)

            if will_complete:
                score += 20.0
                if overflow == 0:
                    score += 7.0
                # Check row / column / color completion bonuses
                row_filled = sum(1 for x in bot.wall[target_row] if x) + 1
                col_filled = sum(1 for r in range(BOARD_SIZE) if bot.wall[r][col]) + 1
                color_filled = (
                    sum(1 for r in range(BOARD_SIZE) if bot.wall[r][wall_col_for(r, color)])
                    + 1
                )
                score += col_filled * 4.5 + color_filled * 4.0 + row_filled * 2.2
                if col_filled == BOARD_SIZE:
                    score += BONUS_FULL_COL * 7.5
                if color_filled == BOARD_SIZE:
                    score += BONUS_FULL_COLOR * 7.5
                if row_filled == BOARD_SIZE:
                    # Triggering endgame is great when ahead or even, risky when far behind
                    projected_diff = (bot.score + wall_pts + BONUS_FULL_ROW) - human.score
                    if projected_diff >= -2:
                        score += 36.0
                    elif level == "hard":
                        score -= 18.0
            else:
                # Penalize starting a large line that cannot be finished this round
                still_needed = space - placed
                other_avail = supply_counts[color] - taken
                if still_needed > other_avail:
                    score -= 9.5 + still_needed * 3.0
                elif line.count > 0:
                    score += 6.0  # Good continuation of existing line

            # Mild preference for center wall columns (better future adjacency!)
            score += (2.0 - abs(col - 2)) * 1.6

        # Floor penalty cost
        floor_delta = self._marginal_floor_penalty(len(bot.floor), floor_added)
        score += floor_delta * 17.0

        # Starter token strategic tempo bonus
        if takes_starter and level != "easy":
            score += 6.5

        if level in {"normal", "hard"}:
            # Hate-drafting: bonus if Human badly needed this exact color on an open line
            hate_weight = 1.0 if level == "hard" else 0.45
            for r in range(BOARD_SIZE):
                h_line = human.pattern_lines[r]
                if h_line.color == color and h_line.count < h_line.capacity:
                    h_need = h_line.capacity - h_line.count
                    if taken >= h_need:
                        h_col = wall_col_for(r, color)
                        h_pts, _, _ = human.score_wall_placement(r, h_col)
                        score += (12.0 + h_pts * 5.0) * hate_weight

            # Hard: avoid dumping a huge tasty gift pile into the center for Human
            if level == "hard" and leftovers:
                center_after: dict[TileColor, int] = {}
                for t in self.center:
                    center_after[t] = center_after.get(t, 0) + 1
                for t in leftovers:
                    center_after[t] = center_after.get(t, 0) + 1
                worst_gift = 0.0
                for dumped_color in set(leftovers):
                    avail = center_after[dumped_color]
                    for r in range(BOARD_SIZE):
                        if not human.can_place_on_line(r, dumped_color):
                            continue
                        h_line = human.pattern_lines[r]
                        h_need = h_line.capacity - h_line.count
                        if avail == h_need:
                            h_col = wall_col_for(r, dumped_color)
                            h_pts, _, _ = human.score_wall_placement(r, h_col)
                            gift = 8.0 + h_pts * 4.5 + (6.0 if h_line.count > 0 else 0.0)
                            if gift > worst_gift:
                                worst_gift = gift
                score -= worst_gift * 0.65

        return score
