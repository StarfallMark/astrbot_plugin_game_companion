from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Literal

ExplodingPhase = Literal["playing", "defuse_insert", "favor_give", "finished"]
ExplodingCardType = Literal[
    "bomb",
    "defuse",
    "skip",
    "attack",
    "see_future",
    "shuffle",
    "favor",
    "nope",
    "cat_nebula",
    "cat_comet",
    "cat_lunar",
    "cat_solar",
]

CAT_CARD_TYPES: frozenset[str] = frozenset(
    {"cat_nebula", "cat_comet", "cat_lunar", "cat_solar"}
)

CARD_META: dict[str, dict[str, str]] = {
    "bomb": {
        "name": "超新星炸弹",
        "desc": "抽到即刻引爆出局，除非手中有拆除卡！",
    },
    "defuse": {
        "name": "拆除卡",
        "desc": "抽到超新星炸弹时自动拆除，并将炸弹秘密插回牌堆任意位置。",
    },
    "skip": {
        "name": "跳过",
        "desc": "立即结束当前 1 次摸牌回合，无需摸牌。",
    },
    "attack": {
        "name": "甩锅攻击",
        "desc": "立即结束你的回合，并令下家叠加 +2 次摸牌回合。",
    },
    "see_future": {
        "name": "预知未来",
        "desc": "秘密偷看牌堆顶部的 3 张牌（仅自己可见）。",
    },
    "shuffle": {
        "name": "洗牌",
        "desc": "彻底打乱当前抽牌堆的顺序，并重置所有预知情报。",
    },
    "favor": {
        "name": "顺手牵羊",
        "desc": "指定一名对手，迫使其自选 1 张手牌交给你。",
    },
    "nope": {
        "name": "否决",
        "desc": "否决对方的攻击/顺手牵羊/偷牌/跳过，或展开 1 次否决护盾。",
    },
    "cat_nebula": {
        "name": "星云猫",
        "desc": "凑齐 2 张相同猫牌即可打出，随机偷走指定对手 1 张手牌。",
    },
    "cat_comet": {
        "name": "彗星猫",
        "desc": "凑齐 2 张相同猫牌即可打出，随机偷走指定对手 1 张手牌。",
    },
    "cat_lunar": {
        "name": "月影猫",
        "desc": "凑齐 2 张相同猫牌即可打出，随机偷走指定对手 1 张手牌。",
    },
    "cat_solar": {
        "name": "日冕猫",
        "desc": "凑齐 2 张相同猫牌即可打出，随机偷走指定对手 1 张手牌。",
    },
}

MIN_PLAYERS = 2
MAX_PLAYERS = 5
DEFAULT_TARGET_PLAYERS = 3
STARTING_NON_DEFUSE_CARDS = 5
MAX_EVENTS = 80


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class EKCard:
    """One immutable card in the Supernova Exploding Kittens deck."""

    id: str
    card_type: ExplodingCardType

    def as_dict(self) -> dict[str, Any]:
        meta = CARD_META[self.card_type]
        return {
            "id": self.id,
            "type": self.card_type,
            "name": meta["name"],
            "label": meta["name"],
            "desc": meta["desc"],
            "is_cat": self.card_type in CAT_CARD_TYPES,
        }

    @property
    def name_zh(self) -> str:
        return CARD_META[self.card_type]["name"]


@dataclass(slots=True)
class EKSeat:
    """One seated player (human or AI) in an Exploding Kittens match."""

    seat_id: str
    visitor_number: int | None
    name: str
    is_ai: bool
    persona: str = ""
    hand: list[EKCard] = field(default_factory=list)
    alive: bool = True
    defuse_used: int = 0
    nope_shield: bool = False
    last_action: str = ""


def _parse_seats(players: list[dict[str, Any]]) -> list[EKSeat]:
    if not isinstance(players, list) or not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        raise ValueError(f"超新星炸弹猫需要 {MIN_PLAYERS} 到 {MAX_PLAYERS} 名玩家")
    seats: list[EKSeat] = []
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
            EKSeat(
                seat_id=seat_id,
                visitor_number=visitor_number,
                name=name,
                is_ai=is_ai,
                persona=persona,
            )
        )
    return seats


class ExplodingKittensGame:
    """Server-authoritative 2–5 player 《超新星炸弹猫》 engine.

    Privacy invariants:
    - Other players' hands are NEVER exposed in ``snapshot()``, ``events``, or ``last_fx``.
    - ``my_future_peek`` is strictly isolated to the caster of ``see_future`` and cleared
      immediately whenever the draw deck order or count changes.
    - Drawn safe cards, stolen/favored cards, and secret ``insert_bomb`` positions are
      NEVER leaked into public ``events``, ``summary``, or ``last_fx``.
    - Spectators (``viewer_number=None``) receive ``my_hand=[]`` and ``my_future_peek=None``.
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
        self.game_type: str = "exploding_kittens"
        self.seats: list[EKSeat] = _parse_seats(players)
        self._seat_map: dict[str, EKSeat] = {s.seat_id: s for s in self.seats}
        self._rng: random.Random = random.Random(seed)

        self.phase: ExplodingPhase = "playing"
        self.round: int = 1
        self.seq: int = 0
        self.finished: bool = False
        self.winner: str = ""
        self.winner_label: str = ""

        self._turn_steps: int = 0
        self.current_index: int = 0
        self.turns_remaining: int = 1

        # Draw deck: index 0 is the TOP of the deck (next card drawn).
        self.deck: list[EKCard] = []
        self.discard_pile: list[EKCard] = []

        # Pending interactive states
        self._pending_bomb: EKCard | None = None
        self._defuse_seat_id: str | None = None
        self.pending_favor_from: str | None = None
        self.pending_favor_to: str | None = None

        # Private per-seat top-3 peeks from See the Future (cleared on any deck mutation)
        self._future_peeks: dict[str, list[dict[str, Any]]] = {}

        # Most recent nopeable action (supports Nope & Yup counter-chains; cleared on draw)
        self._last_nopeable: dict[str, Any] | None = None

        self.events: list[dict[str, Any]] = []
        self.last_fx: dict[str, Any] | None = None
        self._fx_seq: int = 0

        self._setup_deck_and_deal()

        first_seat = self.seats[self.current_index]
        bomb_count = self._bombs_in_deck()
        self.summary: str = (
            f"超新星牌堆就绪（含 {bomb_count} 张炸弹，共 {len(self.deck)} 张牌），"
            f"轮到 {first_seat.name} 行动"
        )
        self._record_event(
            {
                "kind": "start",
                "current_seat_id": first_seat.seat_id,
                "deck_count": len(self.deck),
                "bomb_probability": self.bomb_probability,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _setup_deck_and_deal(self) -> None:
        player_count = len(self.seats)
        card_idx = 0

        def _make(card_type: ExplodingCardType) -> EKCard:
            nonlocal card_idx
            card_idx += 1
            return EKCard(id=f"ek_{card_idx:03d}", card_type=card_type)

        if player_count == 2:
            base_counts: list[tuple[ExplodingCardType, int]] = [
                ("skip", 3),
                ("attack", 3),
                ("see_future", 3),
                ("shuffle", 2),
                ("favor", 2),
                ("nope", 3),
                ("cat_nebula", 3),
                ("cat_comet", 3),
                ("cat_lunar", 3),
                ("cat_solar", 3),
            ]
            extra_defuses = 2
        else:
            base_counts = [
                ("skip", 4),
                ("attack", 4),
                ("see_future", 5),
                ("shuffle", 4),
                ("favor", 4),
                ("nope", 5),
                ("cat_nebula", 4),
                ("cat_comet", 4),
                ("cat_lunar", 4),
                ("cat_solar", 4),
            ]
            extra_defuses = 2 if player_count <= 4 else 1

        pool: list[EKCard] = []
        for card_type, count in base_counts:
            for _ in range(count):
                pool.append(_make(card_type))
        self._rng.shuffle(pool)

        # Deal 5 non-bomb cards + 1 guaranteed Defuse to every seated player
        for _ in range(STARTING_NON_DEFUSE_CARDS):
            for seat in self.seats:
                seat.hand.append(pool.pop(0))
        for seat in self.seats:
            seat.hand.append(_make("defuse"))
            self._sort_hand(seat)

        # Add extra Defuses and exactly (N - 1) Exploding Kittens into draw deck
        for _ in range(extra_defuses):
            pool.append(_make("defuse"))
        for _ in range(player_count - 1):
            pool.append(_make("bomb"))
        self._rng.shuffle(pool)
        self.deck = pool

    @staticmethod
    def _sort_hand(seat: EKSeat) -> None:
        order = {
            "defuse": 0,
            "nope": 1,
            "attack": 2,
            "skip": 3,
            "see_future": 4,
            "shuffle": 5,
            "favor": 6,
            "cat_nebula": 7,
            "cat_comet": 8,
            "cat_lunar": 9,
            "cat_solar": 10,
            "bomb": 11,
        }
        seat.hand.sort(key=lambda c: (order.get(c.card_type, 99), c.id))

    # ------------------------------------------------------------------
    # Properties & Contract Helpers
    # ------------------------------------------------------------------

    @property
    def current_seat_id(self) -> str | None:
        if self.finished:
            return None
        if self.phase == "defuse_insert":
            return self._defuse_seat_id
        if self.phase == "favor_give":
            return self.pending_favor_from
        return self.seats[self.current_index].seat_id

    @property
    def bomb_probability(self) -> float:
        if not self.deck:
            return 0.0
        bombs = self._bombs_in_deck()
        return round((bombs * 100.0) / len(self.deck), 1)

    def _bombs_in_deck(self) -> int:
        return sum(1 for c in self.deck if c.card_type == "bomb")

    def did_seat_win(self, seat_id: str) -> bool:
        return bool(self.finished and self.winner and self.winner == seat_id)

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

    def _get_seat(self, seat_id: str) -> EKSeat:
        seat = self._seat_map.get(seat_id)
        if seat is None:
            raise ValueError(f"未知的座位：{seat_id}")
        return seat

    def _resolve_viewer_seat(self, viewer_number: int | None) -> EKSeat | None:
        if viewer_number is None or not _is_strict_int(viewer_number):
            return None
        num = int(viewer_number)
        for seat in self.seats:
            if seat.visitor_number == num:
                return seat
        return None

    def _alive_seats(self) -> list[EKSeat]:
        return [s for s in self.seats if s.alive]

    def _seat_index(self, seat_id: str) -> int:
        for idx, s in enumerate(self.seats):
            if s.seat_id == seat_id:
                return idx
        raise ValueError(f"未知的座位：{seat_id}")

    def _next_alive_index(self, from_index: int) -> int:
        n = len(self.seats)
        for offset in range(1, n + 1):
            candidate = (from_index + offset) % n
            if self.seats[candidate].alive:
                return candidate
        return from_index

    def _advance_to_next_alive(self, turns: int = 1) -> EKSeat:
        self.current_index = self._next_alive_index(self.current_index)
        self.turns_remaining = max(1, turns)
        alive_count = max(1, len(self._alive_seats()))
        self._turn_steps += 1
        self.round = 1 + (self._turn_steps // alive_count)
        return self.seats[self.current_index]

    def _finish_turn_step(self) -> EKSeat:
        """Consume 1 remaining turn; advance seat if no turns remain."""
        self.turns_remaining -= 1
        if self.turns_remaining <= 0:
            return self._advance_to_next_alive(turns=1)
        return self.seats[self.current_index]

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

    def _invalidate_deck_peeks(self) -> None:
        self._future_peeks.clear()

    def _resolve_target_opponent(
        self,
        actor: EKSeat,
        target_seat_id: str | None,
        *,
        require_cards: bool = True,
    ) -> EKSeat:
        candidates = [
            s
            for s in self.seats
            if s.alive
            and s.seat_id != actor.seat_id
            and (not require_cards or len(s.hand) > 0)
        ]
        if not candidates:
            raise ValueError("当前没有可供指定的有效对手（对手均已出局或无手牌）")

        cleaned = str(target_seat_id or "").strip()
        if not cleaned:
            if len(candidates) == 1:
                return candidates[0]
            raise ValueError("请指定一名持有手牌的存活对手作为目标")

        target = self._get_seat(cleaned)
        if target.seat_id == actor.seat_id:
            raise ValueError("不能以自己作为目标")
        if not target.alive:
            raise ValueError(f"{target.name} 已经出局，无法作为目标")
        if require_cards and not target.hand:
            raise ValueError(f"{target.name} 当前没有手牌，无法作为目标")
        return target

    def _pop_card(self, seat: EKSeat, card_id: str) -> EKCard:
        for idx, card in enumerate(seat.hand):
            if card.id == card_id:
                return seat.hand.pop(idx)
        raise ValueError("你的手牌中不存在这张牌")

    def _check_sole_survivor(self) -> dict[str, Any] | None:
        alive = self._alive_seats()
        if len(alive) == 1:
            survivor = alive[0]
            self.finished = True
            self.phase = "finished"
            self.winner = survivor.seat_id
            self.winner_label = f"{survivor.name} 成为最后幸存者！"
            self.turns_remaining = 0
            self._pending_bomb = None
            self._defuse_seat_id = None
            self.pending_favor_from = None
            self.pending_favor_to = None
            self._future_peeks.clear()
            self._last_nopeable = None
            self.summary = self.winner_label
            self._emit_fx(
                "ek_win",
                seat_id=survivor.seat_id,
                name=survivor.name,
            )
            return self._record_event(
                {
                    "kind": "win",
                    "seat_id": survivor.seat_id,
                    "name": survivor.name,
                    "text": self.winner_label,
                }
            )
        return None

    # ------------------------------------------------------------------
    # Unified Action Dispatcher
    # ------------------------------------------------------------------

    def apply_seat_action(self, seat_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Execute one validated player action for ``seat_id``."""
        if self.finished:
            raise ValueError("本局超新星炸弹猫已经结束")
        if not isinstance(payload, dict):
            raise ValueError("操作参数必须是字典")
        action = str(payload.get("action") or "").strip()
        if not action:
            raise ValueError("缺少 action 字段")

        if action == "play":
            card_id = str(payload.get("card_id") or "").strip()
            if not card_id:
                raise ValueError("出牌必须指定 card_id")
            target_raw = payload.get("target_seat_id")
            target_id = str(target_raw).strip() if target_raw is not None else None
            return self._action_play(seat_id, card_id, target_id)

        if action == "play_pair":
            raw_ids = payload.get("card_ids")
            if not isinstance(raw_ids, list) or len(raw_ids) != 2:
                raise ValueError("猫牌连击必须选择 2 张相同猫牌")
            card_ids = [str(cid or "").strip() for cid in raw_ids]
            target_raw = payload.get("target_seat_id")
            target_id = str(target_raw).strip() if target_raw is not None else None
            return self._action_play_pair(seat_id, card_ids, target_id)

        if action == "draw":
            return self._action_draw(seat_id)

        if action == "insert_bomb":
            position = payload.get("position")
            if not _is_strict_int(position):
                raise ValueError("插回炸弹的 position 必须是整数")
            return self._action_insert_bomb(seat_id, int(position))

        if action == "give_favor":
            card_id = str(payload.get("card_id") or "").strip()
            if not card_id:
                raise ValueError("交牌必须指定 card_id")
            return self._action_give_favor(seat_id, card_id)

        raise ValueError(f"不支持的操作类型：{action}")

    # ------------------------------------------------------------------
    # Action Implementations
    # ------------------------------------------------------------------

    def _action_play(
        self,
        seat_id: str,
        card_id: str,
        target_seat_id: str | None,
    ) -> dict[str, Any]:
        seat = self._get_seat(seat_id)
        if not seat.alive:
            raise ValueError("你已经出局，无法行动")

        # Special reactive case: Nope during favor_give
        if self.phase == "favor_give":
            if seat.seat_id != self.pending_favor_from:
                raise ValueError("当前正等待目标玩家响应顺手牵羊")
            card = next((c for c in seat.hand if c.id == card_id), None)
            if card is None:
                raise ValueError("你的手牌中不存在这张牌")
            if card.card_type != "nope":
                raise ValueError("在顺手牵羊阶段只能交出 1 张手牌，或打出「否决」取消")
            return self._execute_nope_on_favor(seat, card)

        if self.phase != "playing":
            raise ValueError("当前阶段无法出牌，请先完成待处理操作")
        if seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你行动")

        card = next((c for c in seat.hand if c.id == card_id), None)
        if card is None:
            raise ValueError("你的手牌中不存在这张牌")

        if card.card_type == "bomb":
            raise ValueError("无法主动打出超新星炸弹")
        if card.card_type == "defuse":
            raise ValueError("拆除卡仅在抽到超新星炸弹时自动触发")
        if card.card_type in CAT_CARD_TYPES:
            raise ValueError("单张猫牌无法直接打出，请凑齐 2 张相同猫牌使用连击偷牌")

        if card.card_type == "skip":
            self._pop_card(seat, card.id)
            self.discard_pile.append(card)
            prev_turns = self.turns_remaining
            prev_index = self.current_index
            next_seat = self._finish_turn_step()
            self._last_nopeable = {
                "kind": "skip",
                "actor_id": seat.seat_id,
                "prev_index": prev_index,
                "prev_turns": prev_turns,
                "after_index": self.current_index,
                "after_turns": self.turns_remaining,
                "noped": False,
            }
            seat.last_action = "打出 跳过"
            if next_seat.seat_id == seat.seat_id:
                self.summary = (
                    f"{seat.name} 打出「跳过」，免除 1 次摸牌"
                    f"（仍需摸 {self.turns_remaining} 次）"
                )
            else:
                self.summary = f"{seat.name} 打出「跳过」安全脱身，轮到 {next_seat.name}"
            self._emit_fx(
                "ek_skip",
                seat_id=seat.seat_id,
                name=seat.name,
                next_seat_id=next_seat.seat_id,
            )
            return self._record_event(
                {
                    "kind": "play_skip",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "card": card.as_dict(),
                    "turns_remaining": self.turns_remaining,
                    "next_seat_id": next_seat.seat_id,
                    "text": self.summary,
                }
            )

        if card.card_type == "attack":
            self._pop_card(seat, card.id)
            self.discard_pile.append(card)
            prev_index = self.current_index
            prev_turns = self.turns_remaining
            next_idx = self._next_alive_index(self.current_index)
            target = self.seats[next_idx]

            # Check reactive Nope Shield on target
            if target.nope_shield:
                target.nope_shield = False
                seat.last_action = "甩锅攻击被护盾弹回"
                target.last_action = "否决护盾生效，抵挡了甩锅攻击！"
                self._last_nopeable = None
                self.summary = (
                    f"{seat.name} 打出「甩锅攻击」，但被 {target.name} 的否决护盾挡下！"
                    f"仍由 {seat.name} 继续回合"
                )
                self._emit_fx(
                    "ek_nope",
                    seat_id=target.seat_id,
                    name=target.name,
                    blocked_kind="attack",
                )
                return self._record_event(
                    {
                        "kind": "shield_block",
                        "seat_id": target.seat_id,
                        "attacker_seat_id": seat.seat_id,
                        "text": self.summary,
                    }
                )

            next_turns = 2 if prev_turns <= 1 else prev_turns + 2
            next_seat = self._advance_to_next_alive(turns=next_turns)
            self._last_nopeable = {
                "kind": "attack",
                "actor_id": seat.seat_id,
                "target_id": next_seat.seat_id,
                "prev_index": prev_index,
                "prev_turns": prev_turns,
                "after_index": self.current_index,
                "after_turns": self.turns_remaining,
                "noped": False,
            }
            seat.last_action = f"甩锅攻击 {next_seat.name}（+{next_turns} 回合）"
            self.summary = (
                f"{seat.name} 打出「甩锅攻击」！{next_seat.name} 必须连续承担 {next_turns} 个回合"
            )
            self._emit_fx(
                "ek_attack",
                seat_id=seat.seat_id,
                name=seat.name,
                target_seat_id=next_seat.seat_id,
                turns_remaining=next_turns,
            )
            return self._record_event(
                {
                    "kind": "play_attack",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "card": card.as_dict(),
                    "target_seat_id": next_seat.seat_id,
                    "turns_remaining": next_turns,
                    "text": self.summary,
                }
            )

        if card.card_type == "see_future":
            self._pop_card(seat, card.id)
            self.discard_pile.append(card)
            peek_cards = [c.as_dict() for c in self.deck[:3]]
            self._future_peeks[seat.seat_id] = peek_cards
            self._last_nopeable = {
                "kind": "see_future",
                "actor_id": seat.seat_id,
                "noped": False,
            }
            seat.last_action = f"预知未来（窥视顶 {len(peek_cards)} 张）"
            self.summary = f"{seat.name} 打出「预知未来」，秘密窥视了牌堆顶部 {len(peek_cards)} 张牌"
            self._emit_fx(
                "ek_see_future",
                seat_id=seat.seat_id,
                name=seat.name,
                count=len(peek_cards),
            )
            return self._record_event(
                {
                    "kind": "play_see_future",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "card": card.as_dict(),
                    "count": len(peek_cards),
                    "text": self.summary,
                }
            )

        if card.card_type == "shuffle":
            self._pop_card(seat, card.id)
            self.discard_pile.append(card)
            self._rng.shuffle(self.deck)
            self._invalidate_deck_peeks()
            self._last_nopeable = {
                "kind": "shuffle",
                "actor_id": seat.seat_id,
                "noped": False,
            }
            seat.last_action = "打出 洗牌"
            self.summary = f"{seat.name} 打出「洗牌」，彻底打乱了抽牌堆顺序！"
            self._emit_fx("ek_shuffle", seat_id=seat.seat_id, name=seat.name)
            return self._record_event(
                {
                    "kind": "play_shuffle",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "card": card.as_dict(),
                    "deck_count": len(self.deck),
                    "text": self.summary,
                }
            )

        if card.card_type == "favor":
            target = self._resolve_target_opponent(seat, target_seat_id, require_cards=True)
            self._pop_card(seat, card.id)
            self.discard_pile.append(card)

            if target.nope_shield:
                target.nope_shield = False
                seat.last_action = f"顺手牵羊 {target.name} 被护盾弹回"
                target.last_action = "否决护盾生效，抵挡了顺手牵羊！"
                self._last_nopeable = None
                self.summary = (
                    f"{seat.name} 对 {target.name} 使用「顺手牵羊」，"
                    f"但被对方的否决护盾无效化！"
                )
                self._emit_fx(
                    "ek_nope",
                    seat_id=target.seat_id,
                    name=target.name,
                    blocked_kind="favor",
                )
                return self._record_event(
                    {
                        "kind": "shield_block",
                        "seat_id": target.seat_id,
                        "attacker_seat_id": seat.seat_id,
                        "text": self.summary,
                    }
                )

            self.phase = "favor_give"
            self.pending_favor_from = target.seat_id
            self.pending_favor_to = seat.seat_id
            self._last_nopeable = {
                "kind": "favor",
                "actor_id": seat.seat_id,
                "target_id": target.seat_id,
                "noped": False,
            }
            seat.last_action = f"顺手牵羊 → {target.name}"
            self.summary = f"{seat.name} 对 {target.name} 打出「顺手牵羊」，等待 {target.name} 交出 1 张手牌"
            self._emit_fx(
                "ek_favor",
                seat_id=seat.seat_id,
                name=seat.name,
                target_seat_id=target.seat_id,
                target_name=target.name,
            )
            return self._record_event(
                {
                    "kind": "play_favor",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "card": card.as_dict(),
                    "target_seat_id": target.seat_id,
                    "target_name": target.name,
                    "text": self.summary,
                }
            )

        if card.card_type == "nope":
            return self._execute_nope_in_playing(seat, card)

        raise ValueError(f"无法打出的卡牌类型：{card.card_type}")

    def _execute_nope_on_favor(self, target: EKSeat, card: EKCard) -> dict[str, Any]:
        requester_id = self.pending_favor_to or ""
        requester = self._seat_map.get(requester_id)
        self._pop_card(target, card.id)
        self.discard_pile.append(card)

        self.phase = "playing"
        self.pending_favor_from = None
        self.pending_favor_to = None
        self._last_nopeable = {
            "kind": "favor",
            "actor_id": requester_id,
            "target_id": target.seat_id,
            "noped": True,
        }
        target.last_action = "打出 否决（取消顺手牵羊）"
        requester_name = requester.name if requester else requester_id
        self.summary = (
            f"{target.name} 打出「否决」！成功取消了 {requester_name} 的顺手牵羊，"
            f"继续由 {requester_name} 行动"
        )
        self._emit_fx(
            "ek_nope",
            seat_id=target.seat_id,
            name=target.name,
            blocked_kind="favor",
        )
        return self._record_event(
            {
                "kind": "play_nope",
                "seat_id": target.seat_id,
                "name": target.name,
                "card": card.as_dict(),
                "cancelled": "favor",
                "text": self.summary,
            }
        )

    def _execute_nope_in_playing(self, seat: EKSeat, card: EKCard) -> dict[str, Any]:
        self._pop_card(seat, card.id)
        self.discard_pile.append(card)
        last = self._last_nopeable

        # 1. Counter / Yup an Attack
        if last and last.get("kind") == "attack":
            actor = self._seat_map.get(str(last.get("actor_id", "")))
            target = self._seat_map.get(str(last.get("target_id", "")))
            if actor and target and actor.alive and target.alive:
                if not last.get("noped"):
                    # Nope the Attack -> bounce back to attacker
                    last["noped"] = True
                    self.current_index = self._seat_index(actor.seat_id)
                    self.turns_remaining = max(1, int(last.get("prev_turns", 1)))
                    seat.last_action = "打出 否决（弹回甩锅攻击）"
                    self.summary = (
                        f"{seat.name} 打出「否决」弹回了 {actor.name} 的甩锅攻击！"
                        f"回合退回给 {actor.name}"
                    )
                else:
                    # Yup! Re-apply the Attack back onto target
                    last["noped"] = False
                    self.current_index = self._seat_index(target.seat_id)
                    self.turns_remaining = max(2, int(last.get("after_turns", 2)))
                    seat.last_action = "打出 否决之否决（YUP！重启攻击）"
                    self.summary = (
                        f"{seat.name} 发动「否决之否决（YUP）」！甩锅攻击再度生效，"
                        f"{target.name} 需承担 {self.turns_remaining} 回合"
                    )
                self._emit_fx(
                    "ek_nope",
                    seat_id=seat.seat_id,
                    name=seat.name,
                    blocked_kind="attack",
                )
                return self._record_event(
                    {
                        "kind": "play_nope",
                        "seat_id": seat.seat_id,
                        "name": seat.name,
                        "card": card.as_dict(),
                        "cancelled": "attack",
                        "next_seat_id": self.current_seat_id,
                        "text": self.summary,
                    }
                )

        # 2. Yup a previously noped Favor -> reinstate favor_give
        if last and last.get("kind") == "favor" and last.get("noped"):
            target = self._seat_map.get(str(last.get("target_id", "")))
            if target and target.alive and target.hand and seat.seat_id == last.get("actor_id"):
                last["noped"] = False
                self.phase = "favor_give"
                self.pending_favor_from = target.seat_id
                self.pending_favor_to = seat.seat_id
                seat.last_action = "打出 否决之否决（YUP！重启顺手牵羊）"
                self.summary = (
                    f"{seat.name} 发动「否决之否决（YUP）」！顺手牵羊重新生效，"
                    f"等待 {target.name} 交牌"
                )
                self._emit_fx(
                    "ek_nope",
                    seat_id=seat.seat_id,
                    name=seat.name,
                    blocked_kind="favor_yup",
                )
                return self._record_event(
                    {
                        "kind": "play_nope",
                        "seat_id": seat.seat_id,
                        "name": seat.name,
                        "card": card.as_dict(),
                        "cancelled": "favor_nope",
                        "text": self.summary,
                    }
                )

        # 3. Counter a Skip -> bounce turn back to skipper
        if last and last.get("kind") == "skip" and not last.get("noped"):
            actor = self._seat_map.get(str(last.get("actor_id", "")))
            if actor and actor.alive and actor.seat_id != seat.seat_id:
                last["noped"] = True
                self.current_index = self._seat_index(actor.seat_id)
                self.turns_remaining = max(1, int(last.get("prev_turns", 1)))
                seat.last_action = "打出 否决（取消对方跳过）"
                self.summary = (
                    f"{seat.name} 打出「否决」取消了 {actor.name} 的跳过！"
                    f"回合退回给 {actor.name}"
                )
                self._emit_fx(
                    "ek_nope",
                    seat_id=seat.seat_id,
                    name=seat.name,
                    blocked_kind="skip",
                )
                return self._record_event(
                    {
                        "kind": "play_nope",
                        "seat_id": seat.seat_id,
                        "name": seat.name,
                        "card": card.as_dict(),
                        "cancelled": "skip",
                        "next_seat_id": self.current_seat_id,
                        "text": self.summary,
                    }
                )

        # 4. Counter a Cat-Pair Steal targeting this seat -> return stolen card
        if (
            last
            and last.get("kind") == "play_pair"
            and not last.get("noped")
            and last.get("target_id") == seat.seat_id
        ):
            thief = self._seat_map.get(str(last.get("actor_id", "")))
            stolen_id = str(last.get("stolen_card_id", ""))
            if thief and thief.alive and stolen_id:
                stolen_card = next((c for c in thief.hand if c.id == stolen_id), None)
                if stolen_card is not None:
                    thief.hand.remove(stolen_card)
                    seat.hand.append(stolen_card)
                    self._sort_hand(seat)
                    last["noped"] = True
                    seat.last_action = "打出 否决（夺回被偷手牌）"
                    self.summary = (
                        f"{seat.name} 打出「否决」取消了 {thief.name} 的双猫偷牌，"
                        f"成功夺回自己的手牌！"
                    )
                    self._emit_fx(
                        "ek_nope",
                        seat_id=seat.seat_id,
                        name=seat.name,
                        blocked_kind="play_pair",
                    )
                    return self._record_event(
                        {
                            "kind": "play_nope",
                            "seat_id": seat.seat_id,
                            "name": seat.name,
                            "card": card.as_dict(),
                            "cancelled": "play_pair",
                            "text": self.summary,
                        }
                    )

        # 5. Proactive Nope Shield + clear opponents' see_future peeks
        seat.nope_shield = True
        for sid in list(self._future_peeks.keys()):
            if sid != seat.seat_id:
                self._future_peeks.pop(sid, None)
        self._last_nopeable = None
        seat.last_action = "展开 否决护盾"
        self.summary = (
            f"{seat.name} 打出「否决」展开星穹否决护盾，可自动抵挡下一次攻击、顺手牵羊或偷牌！"
        )
        self._emit_fx(
            "ek_nope",
            seat_id=seat.seat_id,
            name=seat.name,
            blocked_kind="shield",
        )
        return self._record_event(
            {
                "kind": "play_nope_shield",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "card": card.as_dict(),
                "text": self.summary,
            }
        )

    def _action_play_pair(
        self,
        seat_id: str,
        card_ids: list[str],
        target_seat_id: str | None,
    ) -> dict[str, Any]:
        if self.phase != "playing":
            raise ValueError("当前阶段无法打出猫牌连击")
        seat = self._get_seat(seat_id)
        if not seat.alive or seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你行动")
        if len(card_ids) != 2 or card_ids[0] == card_ids[1]:
            raise ValueError("必须选择 2 张不同的手牌 ID")

        c1 = next((c for c in seat.hand if c.id == card_ids[0]), None)
        c2 = next((c for c in seat.hand if c.id == card_ids[1]), None)
        if c1 is None or c2 is None:
            raise ValueError("所选猫牌不在你的手牌中")
        if c1.card_type not in CAT_CARD_TYPES or c1.card_type != c2.card_type:
            raise ValueError("连击偷牌必须是 2 张相同类型的猫牌")

        target = self._resolve_target_opponent(seat, target_seat_id, require_cards=True)

        self._pop_card(seat, c1.id)
        self._pop_card(seat, c2.id)
        self.discard_pile.append(c1)
        self.discard_pile.append(c2)

        if target.nope_shield:
            target.nope_shield = False
            seat.last_action = f"双{c1.name_zh}偷牌被护盾抵挡"
            target.last_action = "否决护盾生效，保住了手牌！"
            self._last_nopeable = None
            self.summary = (
                f"{seat.name} 打出双「{c1.name_zh}」试图偷取 {target.name} 的手牌，"
                f"被对方的否决护盾挡下！"
            )
            self._emit_fx(
                "ek_nope",
                seat_id=target.seat_id,
                name=target.name,
                blocked_kind="play_pair",
            )
            return self._record_event(
                {
                    "kind": "shield_block",
                    "seat_id": target.seat_id,
                    "attacker_seat_id": seat.seat_id,
                    "text": self.summary,
                }
            )

        stolen = self._rng.choice(target.hand)
        target.hand.remove(stolen)
        seat.hand.append(stolen)
        self._sort_hand(seat)

        self._last_nopeable = {
            "kind": "play_pair",
            "actor_id": seat.seat_id,
            "target_id": target.seat_id,
            "stolen_card_id": stolen.id,
            "noped": False,
        }
        seat.last_action = f"双{c1.name_zh}偷走 {target.name} 1 张牌"
        self.summary = f"{seat.name} 打出双「{c1.name_zh}」，随机偷走了 {target.name} 的 1 张手牌！"
        self._emit_fx(
            "ek_steal",
            seat_id=seat.seat_id,
            name=seat.name,
            target_seat_id=target.seat_id,
            target_name=target.name,
            cat_type=c1.card_type,
        )
        return self._record_event(
            {
                "kind": "play_pair",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "card": c2.as_dict(),
                "target_seat_id": target.seat_id,
                "target_name": target.name,
                "text": self.summary,
            }
        )

    def _action_give_favor(self, seat_id: str, card_id: str) -> dict[str, Any]:
        if self.phase != "favor_give":
            raise ValueError("当前不在顺手牵羊交牌阶段")
        if seat_id != self.pending_favor_from:
            raise ValueError("当前不是由你交牌")
        giver = self._get_seat(seat_id)
        receiver = self._get_seat(self.pending_favor_to or "")

        given_card = self._pop_card(giver, card_id)
        receiver.hand.append(given_card)
        self._sort_hand(receiver)

        self.phase = "playing"
        self.pending_favor_from = None
        self.pending_favor_to = None
        self._last_nopeable = None

        giver.last_action = f"交出 1 张手牌给 {receiver.name}"
        self.summary = (
            f"{giver.name} 交出了 1 张手牌给 {receiver.name}，继续由 {receiver.name} 行动"
        )
        self._emit_fx(
            "ek_favor_done",
            from_seat_id=giver.seat_id,
            to_seat_id=receiver.seat_id,
        )
        return self._record_event(
            {
                "kind": "give_favor",
                "from_seat_id": giver.seat_id,
                "to_seat_id": receiver.seat_id,
                "text": self.summary,
            }
        )

    def _action_draw(self, seat_id: str) -> dict[str, Any]:
        if self.phase != "playing":
            raise ValueError("当前阶段无法摸牌")
        seat = self._get_seat(seat_id)
        if not seat.alive or seat.seat_id != self.current_seat_id:
            raise ValueError("当前尚未轮到你摸牌")

        self._last_nopeable = None
        self._invalidate_deck_peeks()

        if not self.deck:
            # Safety guard: should not happen with N-1 bombs in deck
            alive = self._alive_seats()
            winner = max(alive, key=lambda s: len(s.hand))
            self.finished = True
            self.phase = "finished"
            self.winner = winner.seat_id
            self.winner_label = f"牌堆耗尽，{winner.name} 凭借手牌优势获胜！"
            self.summary = self.winner_label
            return self._record_event(
                {
                    "kind": "win",
                    "seat_id": winner.seat_id,
                    "text": self.winner_label,
                }
            )

        drawn = self.deck.pop(0)

        # Safe card drawn (NEVER reveal drawn card type/id in public events!)
        if drawn.card_type != "bomb":
            seat.hand.append(drawn)
            self._sort_hand(seat)
            next_seat = self._finish_turn_step()
            seat.last_action = "摸了 1 张安全牌"
            if next_seat.seat_id == seat.seat_id:
                self.summary = (
                    f"{seat.name} 摸了 1 张安全牌（仍需继续摸 {self.turns_remaining} 次）"
                )
            else:
                self.summary = f"{seat.name} 摸了 1 张安全牌，轮到 {next_seat.name}"
            self._emit_fx(
                "ek_draw_safe",
                seat_id=seat.seat_id,
                name=seat.name,
                next_seat_id=next_seat.seat_id,
                deck_count=len(self.deck),
            )
            return self._record_event(
                {
                    "kind": "draw_safe",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "deck_count": len(self.deck),
                    "bomb_probability": self.bomb_probability,
                    "next_seat_id": next_seat.seat_id,
                    "text": self.summary,
                }
            )

        # Drawn a Supernova Bomb! Check for Defuse card in hand.
        defuse_card = next((c for c in seat.hand if c.card_type == "defuse"), None)
        if defuse_card is not None:
            seat.hand.remove(defuse_card)
            self.discard_pile.append(defuse_card)
            seat.defuse_used += 1
            self._pending_bomb = drawn
            self._defuse_seat_id = seat.seat_id
            self.phase = "defuse_insert"
            seat.last_action = "抽到炸弹！成功使用拆除卡"
            self.summary = (
                f"警报！{seat.name} 抽到了超新星炸弹，但迅速打出「拆除卡」化解危机！"
                f"请秘密选择将炸弹插回牌堆的位置（0~{len(self.deck)}）"
            )
            self._emit_fx(
                "ek_defuse",
                seat_id=seat.seat_id,
                name=seat.name,
                defuse_used=seat.defuse_used,
            )
            return self._record_event(
                {
                    "kind": "defuse",
                    "seat_id": seat.seat_id,
                    "name": seat.name,
                    "card": defuse_card.as_dict(),
                    "deck_count": len(self.deck),
                    "text": self.summary,
                }
            )

        # No Defuse -> BOOM! Eliminated!
        self.discard_pile.append(drawn)
        seat.alive = False
        seat.hand.clear()
        seat.nope_shield = False
        seat.last_action = "触发超新星爆发，壮烈出局！"

        self._emit_fx(
            "ek_explode",
            seat_id=seat.seat_id,
            name=seat.name,
            card=drawn.as_dict(),
        )
        explode_text = f"轰隆！{seat.name} 抽到超新星炸弹且无拆除卡，当场出局！"
        self.summary = explode_text
        explode_event = self._record_event(
            {
                "kind": "explode",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "card": drawn.as_dict(),
                "deck_count": len(self.deck),
                "bomb_probability": self.bomb_probability,
                "text": explode_text,
            }
        )

        win_event = self._check_sole_survivor()
        if win_event is not None:
            return win_event

        next_seat = self._advance_to_next_alive(turns=1)
        self.summary = f"{explode_text} 轮到 {next_seat.name}"
        return explode_event

    def _action_insert_bomb(self, seat_id: str, position: int) -> dict[str, Any]:
        if self.phase != "defuse_insert":
            raise ValueError("当前不在炸弹插回阶段")
        if seat_id != self._defuse_seat_id or self._pending_bomb is None:
            raise ValueError("当前不是由你插回炸弹")
        max_pos = len(self.deck)
        if not (0 <= position <= max_pos):
            raise ValueError(f"插回位置必须在 0 到 {max_pos} 之间")

        seat = self._get_seat(seat_id)
        bomb = self._pending_bomb
        self.deck.insert(position, bomb)
        self._pending_bomb = None
        self._defuse_seat_id = None
        self.phase = "playing"
        self._invalidate_deck_peeks()

        next_seat = self._finish_turn_step()
        seat.last_action = "拆除炸弹并秘密塞回牌堆"
        # NEVER reveal position in summary/events/last_fx!
        if next_seat.seat_id == seat.seat_id:
            self.summary = (
                f"{seat.name} 将超新星炸弹秘密塞回牌堆某处"
                f"（仍需继续摸 {self.turns_remaining} 次）"
            )
        else:
            self.summary = (
                f"{seat.name} 将超新星炸弹秘密塞回牌堆某处，轮到 {next_seat.name}"
            )
        self._emit_fx(
            "ek_bomb_inserted",
            seat_id=seat.seat_id,
            name=seat.name,
            next_seat_id=next_seat.seat_id,
            deck_count=len(self.deck),
        )
        return self._record_event(
            {
                "kind": "insert_bomb",
                "seat_id": seat.seat_id,
                "name": seat.name,
                "deck_count": len(self.deck),
                "bomb_probability": self.bomb_probability,
                "next_seat_id": next_seat.seat_id,
                "text": self.summary,
            }
        )

    # ------------------------------------------------------------------
    # Smart 0-Token Tactical AI
    # ------------------------------------------------------------------

    @staticmethod
    def _find_cat_pair(hand: list[EKCard]) -> tuple[EKCard, EKCard] | None:
        by_type: dict[str, list[EKCard]] = {}
        for card in hand:
            if card.card_type in CAT_CARD_TYPES:
                by_type.setdefault(card.card_type, []).append(card)
        for group in by_type.values():
            if len(group) >= 2:
                return group[0], group[1]
        return None

    def _pick_best_ai_target(self, actor: EKSeat) -> EKSeat | None:
        opponents = [
            s for s in self.seats if s.alive and s.seat_id != actor.seat_id and s.hand
        ]
        if not opponents:
            return None
        # Target opponent with the most cards (higher odds of Defuse/action cards)
        return max(opponents, key=lambda s: (len(s.hand), self._rng.random()))

    def _pick_least_valuable_card(self, seat: EKSeat) -> EKCard:
        cat_counts: dict[str, int] = {}
        for card in seat.hand:
            if card.card_type in CAT_CARD_TYPES:
                cat_counts[card.card_type] = cat_counts.get(card.card_type, 0) + 1

        def _value(card: EKCard) -> tuple[int, float]:
            if card.card_type in CAT_CARD_TYPES:
                # Single unpaired cat is cheapest to give away
                return (10 if cat_counts.get(card.card_type, 0) == 1 else 25, self._rng.random())
            ranks = {
                "shuffle": 30,
                "see_future": 40,
                "favor": 50,
                "skip": 65,
                "nope": 75,
                "attack": 85,
                "defuse": 100,
            }
            return (ranks.get(card.card_type, 50), self._rng.random())

        return min(seat.hand, key=_value)

    def step_ai_turn(self) -> dict[str, Any] | None:
        """Execute ONE smart 0-Token AI action if an AI seat can act, else None."""
        if self.finished:
            return None
        active_id = self.current_seat_id
        if not active_id:
            return None
        seat = self._seat_map.get(active_id)
        if seat is None or not seat.is_ai or not seat.alive:
            return None

        # Phase 1: Defuse insertion
        if self.phase == "defuse_insert":
            max_pos = len(self.deck)
            if max_pos == 0:
                pos = 0
            elif self.turns_remaining > 1:
                # Never blow yourself up on your remaining draws!
                pos = min(self.turns_remaining, max_pos)
            else:
                roll = self._rng.random()
                if roll < 0.65:
                    pos = 0  # Deadly trap right on top for next player!
                elif roll < 0.90:
                    pos = min(1, max_pos)
                else:
                    pos = self._rng.randint(0, max_pos)
            return self.apply_seat_action(
                seat.seat_id, {"action": "insert_bomb", "position": pos}
            )

        # Phase 2: Favor give (can Nope or give least valuable card)
        if self.phase == "favor_give":
            nope_card = next((c for c in seat.hand if c.card_type == "nope"), None)
            if nope_card is not None and (len(seat.hand) <= 4 or self._rng.random() < 0.6):
                return self.apply_seat_action(
                    seat.seat_id, {"action": "play", "card_id": nope_card.id}
                )
            give_card = self._pick_least_valuable_card(seat)
            return self.apply_seat_action(
                seat.seat_id, {"action": "give_favor", "card_id": give_card.id}
            )

        # Phase 3: Normal playing turn
        has_defuse = any(c.card_type == "defuse" for c in seat.hand)
        prob = self.bomb_probability
        peek = self._future_peeks.get(seat.seat_id)
        top_is_bomb = bool(peek and peek[0].get("type") == "bomb")
        top_is_known_safe = bool(peek and peek[0].get("type") != "bomb")

        def _card_of(card_type: str) -> EKCard | None:
            return next((c for c in seat.hand if c.card_type == card_type), None)

        # 3a. Under Attack -> counter with Nope, stack Attack, or Skip
        if self.turns_remaining >= 2:
            if (
                self._last_nopeable
                and self._last_nopeable.get("kind") == "attack"
                and not self._last_nopeable.get("noped")
            ):
                nope = _card_of("nope")
                if nope is not None:
                    return self.apply_seat_action(
                        seat.seat_id, {"action": "play", "card_id": nope.id}
                    )
            attack = _card_of("attack")
            if attack is not None:
                return self.apply_seat_action(
                    seat.seat_id, {"action": "play", "card_id": attack.id}
                )
            if top_is_bomb or prob >= 22.0 or not has_defuse:
                skip = _card_of("skip")
                if skip is not None:
                    return self.apply_seat_action(
                        seat.seat_id, {"action": "play", "card_id": skip.id}
                    )

        # 3b. Top card is KNOWN to be a Bomb -> avoid drawing!
        if top_is_bomb:
            for counter_type in ("attack", "skip", "shuffle"):
                card = _card_of(counter_type)
                if card is not None:
                    return self.apply_seat_action(
                        seat.seat_id, {"action": "play", "card_id": card.id}
                    )
            # Desperation steal if no Defuse
            if not has_defuse:
                target = self._pick_best_ai_target(seat)
                pair = self._find_cat_pair(seat.hand)
                if pair and target:
                    return self.apply_seat_action(
                        seat.seat_id,
                        {
                            "action": "play_pair",
                            "card_ids": [pair[0].id, pair[1].id],
                            "target_seat_id": target.seat_id,
                        },
                    )
                favor = _card_of("favor")
                if favor and target:
                    return self.apply_seat_action(
                        seat.seat_id,
                        {
                            "action": "play",
                            "card_id": favor.id,
                            "target_seat_id": target.seat_id,
                        },
                    )
            return self.apply_seat_action(seat.seat_id, {"action": "draw"})

        # 3c. Opportunistic cat-pair steal
        pair = self._find_cat_pair(seat.hand)
        target = self._pick_best_ai_target(seat)
        if pair and target and (not top_is_known_safe or self._rng.random() < 0.65):
            return self.apply_seat_action(
                seat.seat_id,
                {
                    "action": "play_pair",
                    "card_ids": [pair[0].id, pair[1].id],
                    "target_seat_id": target.seat_id,
                },
            )

        # 3d. If top is known safe, just draw cleanly!
        if top_is_known_safe:
            return self.apply_seat_action(seat.seat_id, {"action": "draw"})

        # 3e. Unknown top card: gather intel or use action cards when bomb risk rises
        see_future = _card_of("see_future")
        if see_future is not None and (prob >= 14.0 or self._rng.random() < 0.35):
            return self.apply_seat_action(
                seat.seat_id, {"action": "play", "card_id": see_future.id}
            )

        favor = _card_of("favor")
        if favor is not None and target is not None and (
            not has_defuse or len(seat.hand) <= 4 or self._rng.random() < 0.4
        ):
            return self.apply_seat_action(
                seat.seat_id,
                {
                    "action": "play",
                    "card_id": favor.id,
                    "target_seat_id": target.seat_id,
                },
            )

        if prob >= 28.0 or (not has_defuse and prob >= 18.0):
            attack = _card_of("attack")
            if attack is not None:
                return self.apply_seat_action(
                    seat.seat_id, {"action": "play", "card_id": attack.id}
                )
            skip = _card_of("skip")
            if skip is not None:
                return self.apply_seat_action(
                    seat.seat_id, {"action": "play", "card_id": skip.id}
                )

        # Default safe play: draw 1 card
        return self.apply_seat_action(seat.seat_id, {"action": "draw"})

    # ------------------------------------------------------------------
    # Zero-Leakage Per-Viewer Snapshot
    # ------------------------------------------------------------------

    def snapshot(
        self,
        *,
        viewer_number: int | None = None,
        viewer_is_player: bool = False,
    ) -> dict[str, Any]:
        """Return a per-viewer isolated snapshot with zero secret-hand or peek leakage."""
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
                    "hand_count": len(seat.hand),
                    "defuse_used": seat.defuse_used,
                    "nope_shield": seat.nope_shield,
                }
            )

        if viewer_seat is not None:
            my_hand = [card.as_dict() for card in viewer_seat.hand]
            raw_peek = self._future_peeks.get(viewer_seat.seat_id)
            my_future_peek = [dict(c) for c in raw_peek] if raw_peek is not None else None
            can_act = (
                not self.finished
                and viewer_seat.alive
                and viewer_seat.seat_id == active_seat_id
            )
        else:
            my_hand = []
            my_future_peek = None
            can_act = False

        can_draw = bool(can_act and self.phase == "playing")
        can_defuse_insert = bool(can_act and self.phase == "defuse_insert")
        max_insert_index = len(self.deck) if self.phase == "defuse_insert" else 0
        discard_top = self.discard_pile[-1].as_dict() if self.discard_pile else None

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
            "deck_count": len(self.deck),
            "turns_remaining": self.turns_remaining,
            "discard_top": discard_top,
            "bomb_probability": self.bomb_probability,
            "my_hand": my_hand,
            "my_future_peek": my_future_peek,
            "pending_favor_from": self.pending_favor_from,
            "pending_favor_to": self.pending_favor_to,
            "can_draw": can_draw,
            "can_defuse_insert": can_defuse_insert,
            "max_insert_index": max_insert_index,
        }
