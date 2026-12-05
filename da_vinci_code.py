from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Literal

TileColor = Literal["black", "white"]
DaVinciPhase = Literal["draw", "guess", "continue_or_pass", "finished"]

TILE_COLORS: tuple[TileColor, ...] = ("black", "white")
TILE_COLOR_SET: frozenset[str] = frozenset(TILE_COLORS)
COLOR_LABELS_ZH: dict[str, str] = {"black": "黑", "white": "白"}

MIN_PLAYERS = 2
MAX_PLAYERS = 4
DEFAULT_TARGET_PLAYERS = 2
MIN_NUMBER = 0
MAX_NUMBER = 11
MAX_EVENTS = 80


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _tile_rank(color: TileColor, number: int) -> int:
    """Authentic Da Vinci Code ordering: ascending number, black < white."""
    return number * 2 + (0 if color == "black" else 1)


@dataclass(slots=True)
class DaVinciTile:
    """One physical numbered tile (Black 0..11 or White 0..11)."""

    id: str
    color: TileColor
    number: int
    revealed: bool = False
    is_new: bool = False

    @property
    def rank(self) -> int:
        return _tile_rank(self.color, self.number)

    def public_view(self, index: int) -> dict[str, Any]:
        """Public tile view: ALWAYS masks number as None while unrevealed."""
        return {
            "index": index,
            "color": self.color,
            "revealed": self.revealed,
            "number": self.number if self.revealed else None,
        }

    def private_view(self, index: int) -> dict[str, Any]:
        """Owner-only tile view exposing own hidden number and is_new flag."""
        return {
            "index": index,
            "color": self.color,
            "revealed": self.revealed,
            "number": self.number,
            "is_new": self.is_new,
        }

    def label_zh(self) -> str:
        return f"{COLOR_LABELS_ZH[self.color]}{self.number}"


def build_da_vinci_tiles() -> list[DaVinciTile]:
    """Build the authentic 24-tile Da Vinci Code set (Black 0..11, White 0..11)."""
    tiles: list[DaVinciTile] = []
    for color in TILE_COLORS:
        prefix = "b" if color == "black" else "w"
        for number in range(MIN_NUMBER, MAX_NUMBER + 1):
            tiles.append(
                DaVinciTile(
                    id=f"{prefix}_{number:02d}",
                    color=color,
                    number=number,
                )
            )
    return tiles


@dataclass(slots=True)
class DaVinciSeat:
    """One seated player (human or AI) in a Da Vinci Code match."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    alive: bool = True
    tiles: list[DaVinciTile] = field(default_factory=list)
    last_action: str = ""

    def sort_tiles(self) -> None:
        self.tiles.sort(key=lambda t: t.rank)

    @property
    def hidden_count(self) -> int:
        return sum(1 for t in self.tiles if not t.revealed)


def _parse_seats(players: list[dict[str, Any]]) -> list[DaVinciSeat]:
    if not isinstance(players, list) or not (
        MIN_PLAYERS <= len(players) <= MAX_PLAYERS
    ):
        raise ValueError(f"达芬奇密码需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[DaVinciSeat] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(players):
        if not isinstance(raw, dict) or not str(raw.get("seat_id") or "").strip():
            raise ValueError(f"第 {index + 1} 位玩家缺少有效的 seat_id")
        seat_id = str(raw.get("seat_id") or "").strip()
        if seat_id in seen_ids:
            raise ValueError(f"座位编号重复：{seat_id}")
        seen_ids.add(seat_id)
        visitor_raw = raw.get("visitor_number")
        visitor_number: int | None
        if visitor_raw is None:
            visitor_number = None
        elif _is_strict_int(visitor_raw):
            visitor_number = int(visitor_raw)
        else:
            raise ValueError(f"座位 {seat_id} 的 visitor_number 无效")
        name = str(raw.get("name") or seat_id).strip() or seat_id
        is_ai = bool(raw.get("is_ai", False))
        persona = str(raw.get("persona") or "").strip()
        seats.append(
            DaVinciSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class DaVinciCodeGame:
    """Server-authoritative 2–4 player 《达芬奇密码》 (Da Vinci Code) engine.

    Privacy invariants:
    - In ``seats[i]["tiles"]``, EVERY unrevealed tile ALWAYS has ``number=None``.
    - ``my_tiles`` exposes ONLY the viewing seat's own hidden numbers
      (spectators receive ``[]``).
    - ``events``, ``last_fx``, ``last_guess``, and ``summary`` NEVER expose any
      unrevealed tile's true number.
    """

    MIN_PLAYERS: int = MIN_PLAYERS
    MAX_PLAYERS: int = MAX_PLAYERS
    DEFAULT_TARGET_PLAYERS: int = DEFAULT_TARGET_PLAYERS

    def __init__(
        self,
        players: list[dict[str, Any]],
        *,
        seed: int | None = None,
        **options: Any,
    ) -> None:
        _ = options
        self.game_type: str = "da_vinci_code"
        self.seats: list[DaVinciSeat] = _parse_seats(players)
        self._seat_map: dict[str, DaVinciSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)

        self.phase: DaVinciPhase = "draw"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""
        self.current_index: int = 0
        self.chain_count: int = 0
        self.last_guess: dict[str, Any] | None = None
        self._drawn_tile_id: str | None = None
        # Publicly announced wrong guesses per physical tile ID (used by deduction AI)
        self._failed_guesses: dict[str, set[int]] = {}

        # Build & deal 24 tiles: 4 each for 2–3p, 3 each for 4p
        all_tiles = build_da_vinci_tiles()
        self._rng.shuffle(all_tiles)
        initial_count = 4 if len(self.seats) <= 3 else 3
        for _ in range(initial_count):
            for seat in self.seats:
                seat.tiles.append(all_tiles.pop())
        for seat in self.seats:
            seat.sort_tiles()

        # Split remaining tiles into black & white pools
        self._black_pool: list[DaVinciTile] = [
            t for t in all_tiles if t.color == "black"
        ]
        self._white_pool: list[DaVinciTile] = [
            t for t in all_tiles if t.color == "white"
        ]
        self._rng.shuffle(self._black_pool)
        self._rng.shuffle(self._white_pool)

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        first = self.seats[self.current_index]
        self.summary: str = (
            f"达芬奇密码开局，每人分得 {initial_count} 张密码牌，轮到 {first.name} 抽牌"
        )
        self._record_event(
            {
                "kind": "start",
                "initial_tiles": initial_count,
                "current_seat_id": first.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Properties & Shared Contract Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat(self) -> DaVinciSeat:
        return self.seats[self.current_index]

    @property
    def current_seat_id(self) -> str | None:
        return None if self.finished else self.seats[self.current_index].seat_id

    def did_seat_win(self, seat_id: str) -> bool:
        return self.finished and bool(self.winner) and seat_id == self.winner

    def winning_visitor_numbers(self) -> list[int]:
        if not self.finished or not self.winner:
            return []
        seat = self._seat_map.get(self.winner)
        if seat is None or seat.visitor_number is None:
            return []
        return [seat.visitor_number]

    def human_won(self, visitor_number: int | None = None) -> bool:
        winners = self.winning_visitor_numbers()
        if visitor_number is not None:
            if not _is_strict_int(visitor_number):
                return False
            return int(visitor_number) in winners
        return bool(winners)

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _get_seat(self, seat_id: str) -> DaVinciSeat:
        seat = self._seat_map.get(str(seat_id or "").strip())
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(self, viewer_number: int | None) -> DaVinciSeat | None:
        if viewer_number is None or not _is_strict_int(viewer_number):
            return None
        num = int(viewer_number)
        for seat in self.seats:
            if seat.visitor_number == num:
                return seat
        return None

    def _emit_fx(self, kind: str, **payload: Any) -> dict[str, Any]:
        self._fx_seq += 1
        fx: dict[str, Any] = {"id": self._fx_seq, "kind": kind, **payload}
        self.last_fx = fx
        return fx

    def _record_event(self, event: dict[str, Any]) -> dict[str, Any]:
        self.seq += 1
        entry = {"seq": self.seq, **event}
        self.events.append(entry)
        if len(self.events) > MAX_EVENTS:
            del self.events[: len(self.events) - MAX_EVENTS]
        return dict(entry)

    def _clear_new_flags(self) -> None:
        for seat in self.seats:
            for tile in seat.tiles:
                tile.is_new = False
        self._drawn_tile_id = None

    def _pool_has_tiles(self) -> bool:
        return bool(self._black_pool or self._white_pool)

    def _finish_with_winner(self, winner_seat: DaVinciSeat, detail: str) -> dict[str, Any]:
        self._clear_new_flags()
        self.finished = True
        self.phase = "finished"
        self.winner = winner_seat.seat_id
        self.winner_label = f"{winner_seat.name} 破译全场密码，赢得达芬奇密码胜利！"
        self.summary = f"{detail} {self.winner_label}"
        self._emit_fx(
            "dvc_win",
            winner=winner_seat.seat_id,
            winner_name=winner_seat.name,
        )
        return self._record_event(
            {
                "kind": "win",
                "winner": winner_seat.seat_id,
                "winner_name": winner_seat.name,
                "text": self.summary,
            }
        )

    def _advance_turn(self) -> DaVinciSeat:
        self._clear_new_flags()
        self.chain_count = 0
        prev_idx = self.current_index
        n = len(self.seats)
        for offset in range(1, n + 1):
            idx = (prev_idx + offset) % n
            if self.seats[idx].alive:
                if idx <= prev_idx:
                    self.round += 1
                self.current_index = idx
                self.phase = "draw" if self._pool_has_tiles() else "guess"
                return self.seats[idx]
        raise RuntimeError("未找到存活玩家推进回合")

    # ------------------------------------------------------------------
    # Player Actions
    # ------------------------------------------------------------------

    def apply_seat_action(
        self, seat_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Apply one authoritative Da Vinci Code action for ``seat_id``."""
        if self.finished:
            raise ValueError("本局达芬奇密码已经结束")
        if not isinstance(payload, dict) or not payload:
            raise ValueError("操作参数必须是非空字典")

        seat = self._get_seat(seat_id)
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你行动")

        action = str(payload.get("action") or "").strip()
        if action == "draw":
            return self._action_draw(seat, payload)
        if action == "guess":
            return self._action_guess(seat, payload)
        if action == "pass":
            return self._action_pass(seat)
        raise ValueError(f"不支持的达芬奇密码操作：{action}")

    def _action_draw(
        self, seat: DaVinciSeat, payload: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase != "draw":
            raise ValueError("当前阶段不需要抽牌")
        color_raw = str(payload.get("color") or "").strip().lower()
        if color_raw not in TILE_COLOR_SET:
            raise ValueError("抽牌颜色必须是 black 或 white")
        color: TileColor = color_raw  # type: ignore[assignment]
        pool = self._black_pool if color == "black" else self._white_pool
        if not pool:
            raise ValueError(f"{COLOR_LABELS_ZH[color]}牌池已空，请选择另一种颜色")

        self._clear_new_flags()
        drawn = pool.pop()
        drawn.is_new = True
        self._drawn_tile_id = drawn.id
        seat.tiles.append(drawn)
        seat.sort_tiles()
        self.phase = "guess"

        color_zh = COLOR_LABELS_ZH[color]
        seat.last_action = f"抽取 1 张{color_zh}牌"
        self.summary = f"{seat.name} 抽取了 1 张{color_zh}牌并插入牌架，请猜测对手暗牌"
        # STRICT PRIVACY: NEVER expose drawn.number!
        self._emit_fx(
            "dvc_draw",
            seat_id=seat.seat_id,
            color=color,
        )
        return self._record_event(
            {
                "kind": "draw",
                "seat_id": seat.seat_id,
                "color": color,
                "text": self.summary,
            }
        )

    def _action_guess(
        self, seat: DaVinciSeat, payload: dict[str, Any]
    ) -> dict[str, Any]:
        if self.phase not in ("guess", "continue_or_pass"):
            raise ValueError("当前阶段必须先抽取一张密码牌")

        target_id = str(payload.get("target_seat_id") or "").strip()
        if not target_id:
            raise ValueError("猜牌必须指定 target_seat_id")
        target = self._get_seat(target_id)
        if target.seat_id == seat.seat_id:
            raise ValueError("不能猜测自己的密码牌")
        if not target.alive:
            raise ValueError(f"{target.name} 已经出局")

        tile_index_raw = payload.get("tile_index")
        if not _is_strict_int(tile_index_raw):
            raise ValueError("tile_index 必须是有效整数")
        tile_index = int(tile_index_raw)
        if not (0 <= tile_index < len(target.tiles)):
            raise ValueError("指定的牌位索引越界")

        target_tile = target.tiles[tile_index]
        if target_tile.revealed:
            raise ValueError("该密码牌已经翻开，请选择一张未翻开的暗牌")

        number_raw = payload.get("number")
        if not _is_strict_int(number_raw):
            raise ValueError("猜测的数字必须是 0 到 11 的整数")
        guess_num = int(number_raw)
        if not (MIN_NUMBER <= guess_num <= MAX_NUMBER):
            raise ValueError("猜测的数字必须在 0 到 11 之间")

        color_zh = COLOR_LABELS_ZH[target_tile.color]
        if target_tile.number == guess_num:
            # CORRECT GUESS!
            target_tile.revealed = True
            self.chain_count += 1
            self.last_guess = {
                "seat_id": seat.seat_id,
                "seat_name": seat.name,
                "target_seat_id": target.seat_id,
                "target_name": target.name,
                "tile_index": tile_index,
                "color": target_tile.color,
                "number": guess_num,
                "correct": True,
            }

            elim_note = ""
            if target.hidden_count == 0:
                target.alive = False
                elim_note = f"，{target.name} 的全部密码已被破译出局！"

            detail = (
                f"{seat.name} 精准破译了 {target.name} 第 {tile_index + 1} 张"
                f"（{color_zh}{guess_num}）{elim_note}"
            )
            seat.last_action = f"破译 {target.name} 的 {color_zh}{guess_num}（连击×{self.chain_count}）"

            alive_seats = [s for s in self.seats if s.alive]
            if len(alive_seats) <= 1:
                self._record_event(
                    {
                        "kind": "guess_hit",
                        "seat_id": seat.seat_id,
                        "target_seat_id": target.seat_id,
                        "tile_index": tile_index,
                        "color": target_tile.color,
                        "number": guess_num,
                        "chain_count": self.chain_count,
                        "text": detail,
                    }
                )
                return self._finish_with_winner(seat, detail)

            self.phase = "continue_or_pass"
            self.summary = f"{detail} — 可继续连猜或安全结束回合"
            self._emit_fx(
                "dvc_hit",
                seat_id=seat.seat_id,
                target_seat_id=target.seat_id,
                tile_index=tile_index,
                color=target_tile.color,
                number=guess_num,
                chain_count=self.chain_count,
            )
            return self._record_event(
                {
                    "kind": "guess_hit",
                    "seat_id": seat.seat_id,
                    "target_seat_id": target.seat_id,
                    "tile_index": tile_index,
                    "color": target_tile.color,
                    "number": guess_num,
                    "chain_count": self.chain_count,
                    "text": self.summary,
                }
            )

        # WRONG GUESS! Record failed guess publicly (never leak actual target_tile.number!)
        self._failed_guesses.setdefault(target_tile.id, set()).add(guess_num)
        self.last_guess = {
            "seat_id": seat.seat_id,
            "seat_name": seat.name,
            "target_seat_id": target.seat_id,
            "target_name": target.name,
            "tile_index": tile_index,
            "color": target_tile.color,
            "number": guess_num,
            "correct": False,
        }

        # Penalty: reveal newly drawn tile (or fallback to first hidden tile if pool empty)
        penalty_tile: DaVinciTile | None = None
        if self._drawn_tile_id is not None:
            for t in seat.tiles:
                if t.id == self._drawn_tile_id and not t.revealed:
                    penalty_tile = t
                    break
        if penalty_tile is None:
            for t in seat.tiles:
                if not t.revealed:
                    penalty_tile = t
                    break
        if penalty_tile is not None:
            penalty_tile.revealed = True

        penalty_text = (
            f"被迫亮出自己的 {penalty_tile.label_zh()}"
            if penalty_tile is not None
            else ""
        )
        elim_note = ""
        if seat.hidden_count == 0:
            seat.alive = False
            elim_note = f"，{seat.name} 所有密码暴露出局！"

        detail = (
            f"{seat.name} 猜测 {target.name} 第 {tile_index + 1} 张为 "
            f"{color_zh}{guess_num} 失败，{penalty_text}{elim_note}"
        )
        seat.last_action = f"猜错并亮出 {penalty_tile.label_zh()}" if penalty_tile else "猜错"

        alive_seats = [s for s in self.seats if s.alive]
        if len(alive_seats) == 1:
            self._record_event(
                {
                    "kind": "guess_miss",
                    "seat_id": seat.seat_id,
                    "target_seat_id": target.seat_id,
                    "tile_index": tile_index,
                    "color": target_tile.color,
                    "number": guess_num,
                    "penalty_tile": (
                        penalty_tile.public_view(seat.tiles.index(penalty_tile))
                        if penalty_tile is not None
                        else None
                    ),
                    "text": detail,
                }
            )
            return self._finish_with_winner(alive_seats[0], detail)

        next_seat = self._advance_turn()
        next_verb = "抽牌" if self.phase == "draw" else "猜牌"
        self.summary = f"{detail}，轮到 {next_seat.name} {next_verb}"
        self._emit_fx(
            "dvc_miss",
            seat_id=seat.seat_id,
            target_seat_id=target.seat_id,
            tile_index=tile_index,
            guessed_number=guess_num,
            penalty_label=penalty_tile.label_zh() if penalty_tile else "",
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "guess_miss",
                "seat_id": seat.seat_id,
                "target_seat_id": target.seat_id,
                "tile_index": tile_index,
                "color": target_tile.color,
                "number": guess_num,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    def _action_pass(self, seat: DaVinciSeat) -> dict[str, Any]:
        if self.phase != "continue_or_pass" or self.chain_count < 1:
            raise ValueError("只有在至少猜对 1 张牌之后才能选择安全结束回合")

        chains = self.chain_count
        seat.last_action = f"见好就收（本回合连破 {chains} 张）"
        next_seat = self._advance_turn()
        next_verb = "抽牌" if self.phase == "draw" else "猜牌"
        self.summary = (
            f"{seat.name} 结束连猜保留暗牌（本回合破译 {chains} 张），"
            f"轮到 {next_seat.name} {next_verb}"
        )
        self._emit_fx(
            "dvc_pass",
            seat_id=seat.seat_id,
            chain_count=chains,
            next_seat_id=next_seat.seat_id,
        )
        return self._record_event(
            {
                "kind": "pass",
                "seat_id": seat.seat_id,
                "chain_count": chains,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Smart Constraint-Deduction 0-Token AI (Zero-Cheating)
    # ------------------------------------------------------------------

    def _ai_deduce_domains(
        self, me: DaVinciSeat
    ) -> dict[str, list[set[int]]]:
        """Propagate exact public ordering + failed-guess + own-rack constraints."""
        known_used: set[tuple[TileColor, int]] = set()
        for t in me.tiles:
            known_used.add((t.color, t.number))
        for s in self.seats:
            for t in s.tiles:
                if t.revealed:
                    known_used.add((t.color, t.number))

        opponents = [
            s for s in self.seats if s.alive and s.seat_id != me.seat_id
        ]
        domains: dict[str, list[set[int]]] = {}
        for opp in opponents:
            opp_doms: list[set[int]] = []
            for t in opp.tiles:
                if t.revealed:
                    opp_doms.append({t.number})
                else:
                    failed = self._failed_guesses.get(t.id, set())
                    cand = {
                        n
                        for n in range(MIN_NUMBER, MAX_NUMBER + 1)
                        if (t.color, n) not in known_used and n not in failed
                    }
                    opp_doms.append(cand)
            domains[opp.seat_id] = opp_doms

        # Iterate rack ordering + singleton exclusion to fixed point
        changed = True
        while changed:
            changed = False
            for opp in opponents:
                doms = domains[opp.seat_id]
                k = len(opp.tiles)
                # Forward pass: strictly increasing rank
                for j in range(1, k):
                    if not doms[j - 1] or opp.tiles[j].revealed:
                        continue
                    c_prev = opp.tiles[j - 1].color
                    c_cur = opp.tiles[j].color
                    min_prev = min(_tile_rank(c_prev, n) for n in doms[j - 1])
                    filtered = {
                        n for n in doms[j] if _tile_rank(c_cur, n) > min_prev
                    }
                    if filtered and len(filtered) < len(doms[j]):
                        doms[j] = filtered
                        changed = True
                # Backward pass: strictly increasing rank
                for j in range(k - 2, -1, -1):
                    if not doms[j + 1] or opp.tiles[j].revealed:
                        continue
                    c_next = opp.tiles[j + 1].color
                    c_cur = opp.tiles[j].color
                    max_next = max(_tile_rank(c_next, n) for n in doms[j + 1])
                    filtered = {
                        n for n in doms[j] if _tile_rank(c_cur, n) < max_next
                    }
                    if filtered and len(filtered) < len(doms[j]):
                        doms[j] = filtered
                        changed = True

            # Singleton elimination across all hidden slots
            deduced_singletons: list[tuple[str, int, TileColor, int]] = []
            for opp in opponents:
                doms = domains[opp.seat_id]
                for j, t in enumerate(opp.tiles):
                    if not t.revealed and len(doms[j]) == 1:
                        val = next(iter(doms[j]))
                        deduced_singletons.append((opp.seat_id, j, t.color, val))

            for src_sid, src_j, s_color, s_val in deduced_singletons:
                for opp in opponents:
                    doms = domains[opp.seat_id]
                    for j, t in enumerate(opp.tiles):
                        if opp.seat_id == src_sid and j == src_j:
                            continue
                        if (
                            not t.revealed
                            and t.color == s_color
                            and s_val in doms[j]
                            and len(doms[j]) > 1
                        ):
                            doms[j].discard(s_val)
                            changed = True

        return domains

    def _ai_best_guess(
        self, me: DaVinciSeat
    ) -> tuple[str, int, int, int]:
        """Return ``(target_seat_id, tile_index, guess_number, domain_size)``."""
        domains = self._ai_deduce_domains(me)
        best_choice: tuple[str, int, int, int] | None = None
        best_key: tuple[int, int, float] | None = None

        for opp in self.seats:
            if not opp.alive or opp.seat_id == me.seat_id:
                continue
            doms = domains.get(opp.seat_id, [])
            for j, tile in enumerate(opp.tiles):
                if tile.revealed:
                    continue
                cand_set = doms[j] if j < len(doms) and doms[j] else set(range(12))
                cands = sorted(cand_set)
                size = len(cands)
                # Prefer smallest domain (1 = 100% certainty!), then opponent closest to KO
                key = (size, opp.hidden_count, self._rng.random())
                if best_key is None or key < best_key:
                    best_key = key
                    # Pick middle candidate when uncertain to maximize info gain
                    pick = cands[len(cands) // 2] if size > 1 else cands[0]
                    best_choice = (opp.seat_id, j, pick, size)

        assert best_choice is not None
        return best_choice

    def step_ai_turn(self) -> dict[str, Any] | None:
        """Execute ONE smart AI move if the active seat is AI, else return None."""
        if self.finished:
            return None
        seat = self.current_seat
        if not seat.is_ai:
            return None

        if self.phase == "draw":
            if self._black_pool and self._white_pool:
                # Slight preference for larger pool to reduce opponent info
                if len(self._black_pool) > len(self._white_pool):
                    color = "black" if self._rng.random() < 0.7 else "white"
                elif len(self._white_pool) > len(self._black_pool):
                    color = "white" if self._rng.random() < 0.7 else "black"
                else:
                    color = self._rng.choice(["black", "white"])
            elif self._black_pool:
                color = "black"
            else:
                color = "white"
            return self.apply_seat_action(
                seat.seat_id, {"action": "draw", "color": color}
            )

        target_id, tile_index, guess_num, dom_size = self._ai_best_guess(seat)
        if self.phase == "continue_or_pass":
            target = self._seat_map[target_id]
            # Always press 100% deductions; press 50% shots selectively; otherwise pass safely
            should_continue = (
                dom_size == 1
                or (
                    dom_size == 2
                    and self.chain_count <= 1
                    and (target.hidden_count == 1 or seat.hidden_count >= 3)
                )
            )
            if not should_continue:
                return self.apply_seat_action(seat.seat_id, {"action": "pass"})

        return self.apply_seat_action(
            seat.seat_id,
            {
                "action": "guess",
                "target_seat_id": target_id,
                "tile_index": tile_index,
                "number": guess_num,
            },
        )

    # ------------------------------------------------------------------
    # Zero-Leakage Snapshot
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot where opponents' hidden numbers are ALWAYS None."""
        _ = viewer_is_player
        viewer_seat = self._resolve_viewer_seat(viewer_number)
        viewer_seat_id = viewer_seat.seat_id if viewer_seat is not None else None
        active_seat_id = self.current_seat_id

        seats_view: list[dict[str, Any]] = []
        for seat in self.seats:
            seats_view.append(
                {
                    "seat_id": seat.seat_id,
                    "visitor_number": seat.visitor_number,
                    "name": seat.name,
                    "is_ai": seat.is_ai,
                    "persona": seat.persona,
                    "is_current": (not self.finished and seat.seat_id == active_seat_id),
                    "last_action": seat.last_action,
                    "alive": seat.alive,
                    "tiles": [
                        t.public_view(idx) for idx, t in enumerate(seat.tiles)
                    ],
                    "hidden_count": seat.hidden_count,
                }
            )

        if viewer_seat is not None:
            my_tiles = [
                t.private_view(idx) for idx, t in enumerate(viewer_seat.tiles)
            ]
            can_act = (not self.finished) and (viewer_seat.seat_id == active_seat_id)
        else:
            my_tiles = []
            can_act = False

        return {
            "game_type": self.game_type,
            "phase": self.phase,
            "round": self.round,
            "seq": self.seq,
            "finished": self.finished,
            "winner": self.winner,
            "winner_label": self.winner_label,
            "summary": self.summary,
            "viewer_seat_id": viewer_seat_id,
            "current_seat_id": active_seat_id,
            "can_act": can_act,
            "seats": seats_view,
            "events": [dict(ev) for ev in self.events[-30:]],
            "last_fx": dict(self.last_fx) if self.last_fx is not None else None,
            "pool_counts": {
                "black": len(self._black_pool),
                "white": len(self._white_pool),
            },
            "my_tiles": my_tiles,
            "chain_count": self.chain_count,
            "last_guess": dict(self.last_guess) if self.last_guess is not None else None,
        }
