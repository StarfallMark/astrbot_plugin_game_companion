"""《骷髅玫瑰》 (Skull / Skull & Roses) — v0.20.0 Multiplayer Bluffing Game Engine.

Authentic Skull rules:
- Each player starts with 4 coasters: 3 Roses (玫瑰) and 1 Skull (骷髅).
- Round loop:
  1. ``initial_place`` (simultaneous): every alive player secretly places 1 coaster
     face-down onto their own stack.
  2. ``turn_action`` (sequential): the active player either places another coaster
     face-down onto their own stack OR starts bidding (``1 .. total_discs_on_table``).
     If hand is empty, the player MUST bid.
  3. ``bidding`` (sequential): players raise the bid or pass until one highest
     bidder remains (or someone bids ``total_discs_on_table``).
  4. ``flipping`` (sequential): the highest bidder MUST flip ALL of their own
     discs top-down FIRST, then choose opponents' top unflipped discs one by one!
     * Flipping ``highest_bid`` Roses -> +1 Point (2 Points wins the game!).
     * Flipping an opponent's Skull -> bidder permanently loses 1 random coaster
       (hidden from opponents!); the Skull's owner starts the next round.
     * Flipping their OWN Skull -> bidder enters ``choose_discard`` to choose
       which coaster to permanently lose (if only 1 left, immediately eliminated).
     * Losing all coasters eliminates the player; last survivor wins!
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar

from .base import clamp_int, is_strict_int, normalize_difficulty, push_event

DISC_ROSE = "rose"
DISC_SKULL = "skull"
VALID_DISCS: frozenset[str] = frozenset({DISC_ROSE, DISC_SKULL})
INITIAL_ROSES = 3
INITIAL_SKULLS = 1
DEFAULT_WIN_POINTS = 2
PUBLIC_EVENT_LIMIT = 24


@dataclass(slots=True)
class SkullPlayer:
    """One player seated around the Skull table."""

    id: str
    name: str
    is_ai: bool = False
    visitor_number: int | None = None
    persona: str = ""
    coasters: list[str] = field(
        default_factory=lambda: [DISC_ROSE] * INITIAL_ROSES + [DISC_SKULL] * INITIAL_SKULLS
    )
    hand: list[str] = field(default_factory=list)
    stack: list[str] = field(default_factory=list)  # bottom -> top
    revealed_count: int = 0  # count of discs flipped from top of stack
    points: int = 0
    lost_count: int = 0
    alive: bool = True
    last_action: str = ""

    @property
    def unflipped_count(self) -> int:
        return max(0, len(self.stack) - self.revealed_count)


def _parse_players(
    players: Sequence[Any],
    *,
    min_players: int,
    max_players: int,
    game_label: str,
) -> list[SkullPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")  # noqa: TRY004
    if not (min_players <= len(players) <= max_players):
        raise ValueError(f"{game_label}需要 {min_players} 到 {max_players} 名玩家")

    parsed: list[SkullPlayer] = []
    seen_ids: set[str] = set()
    ai_counter = 0

    for idx, raw in enumerate(players):
        if isinstance(raw, str):
            pid = raw.strip() or f"p_{idx + 1}"
            name = pid
            is_ai = False
            visitor_number = None
            persona = ""
        elif isinstance(raw, Mapping):
            is_ai = bool(raw.get("is_ai", False))
            vnum_raw = raw.get("visitor_number")
            if vnum_raw is None:
                visitor_number = None
            elif is_strict_int(vnum_raw):
                visitor_number = int(vnum_raw)
            else:
                raise ValueError(f"第 {idx + 1} 位玩家的 visitor_number 无效")

            explicit_id = str(
                raw.get("id") or raw.get("player_id") or raw.get("seat_id") or ""
            ).strip()
            if explicit_id:
                pid = explicit_id
            elif not is_ai and visitor_number is not None:
                pid = f"h_{visitor_number}"
            else:
                ai_counter += 1
                pid = f"ai_{ai_counter}"
            name = str(raw.get("name") or pid).strip() or pid
            persona = str(raw.get("persona") or "").strip()
        else:
            raise ValueError(f"第 {idx + 1} 位玩家数据无效")  # noqa: TRY004

        if pid in seen_ids:
            raise ValueError(f"重复的玩家编号：{pid}")
        seen_ids.add(pid)
        parsed.append(
            SkullPlayer(
                id=pid,
                name=name,
                is_ai=is_ai,
                visitor_number=visitor_number,
                persona=persona,
            )
        )
    return parsed


class SkullGame:
    """Server-authoritative 2–6 player 《骷髅玫瑰》 (Skull) engine.

    Strict Zero-Leak Invariants:
    - Unflipped discs on any OTHER player's stack are NEVER revealed in
      ``to_dict(viewer_id)`` (only ``stack_size`` and already-flipped top discs).
    - Other players' remaining coaster composition (how many roses vs whether
      they still hold a skull after a random discard) is NEVER exposed until
      ``finished == True``.
    - A viewer sees ONLY their own ``my_hand``, ``my_coasters``, and ``my_stack``.
    """

    GAME_TYPE: ClassVar[str] = "skull"
    GAME_KIND: ClassVar[str] = "multi"
    TITLE_ZH: ClassVar[str] = "骷髅玫瑰"
    MIN_PLAYERS: ClassVar[int] = 2
    MAX_PLAYERS: ClassVar[int] = 6
    DEFAULT_PLAYERS: ClassVar[int] = 4
    SUPPORTS_SOLO: ClassVar[bool] = False
    SUPPORTS_COOP: ClassVar[bool] = False

    def __init__(
        self,
        players: Sequence[Any],
        *,
        difficulty: str = "normal",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.game_type: str = self.GAME_TYPE
        self.game_kind: str = self.GAME_KIND
        self.difficulty: str = normalize_difficulty(difficulty)
        self.mode: str = "multi"

        self.players: list[SkullPlayer] = _parse_players(
            players,
            min_players=self.MIN_PLAYERS,
            max_players=self.MAX_PLAYERS,
            game_label=self.TITLE_ZH,
        )
        self._player_map: dict[str, SkullPlayer] = {p.id: p for p in self.players}
        self._player_index: dict[str, int] = {
            p.id: i for i, p in enumerate(self.players)
        }
        self._rng: random.Random = random.Random(seed)
        self.win_points: int = clamp_int(
            kwargs.get("win_points"), 1, 5, default=DEFAULT_WIN_POINTS
        )

        self.round: int = 1
        self.phase: str = "initial_place"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []

        self.round_starter_index: int = 0
        self.turn_index: int = 0
        self.highest_bid: int = 0
        self.highest_bidder_id: str | None = None
        self.passed_bidders: set[str] = set()
        self.bid_history: list[dict[str, Any]] = []
        self.revealed_roses: int = 0
        self.flip_log: list[dict[str, Any]] = []
        self.last_round_outcome: dict[str, Any] | None = None

        self._pending_discard_player_id: str | None = None
        self._next_round_starter_id: str | None = None

        self._start_round(1, starter_index=0)

    # ------------------------------------------------------------------
    # Round Setup & Helpers
    # ------------------------------------------------------------------

    def _alive_players(self) -> list[SkullPlayer]:
        return [p for p in self.players if p.alive]

    def _total_discs_on_table(self) -> int:
        return sum(len(p.stack) for p in self.players if p.alive)

    def _next_alive_index(self, from_index: int, *, exclude: set[str] | None = None) -> int:
        n = len(self.players)
        blocked = exclude or set()
        for step in range(1, n + 1):
            idx = (from_index + step) % n
            p = self.players[idx]
            if p.alive and p.id not in blocked:
                return idx
        return from_index

    def _start_round(self, round_num: int, *, starter_index: int) -> None:
        self.round = round_num
        if not self.players[starter_index].alive:
            starter_index = self._next_alive_index(starter_index)
        self.round_starter_index = starter_index
        self.turn_index = starter_index

        self.highest_bid = 0
        self.highest_bidder_id = None
        self.passed_bidders.clear()
        self.bid_history.clear()
        self.revealed_roses = 0
        self.flip_log.clear()
        self._pending_discard_player_id = None
        self._next_round_starter_id = None

        for p in self.players:
            p.stack.clear()
            p.revealed_count = 0
            p.last_action = ""
            if p.alive:
                p.hand = list(p.coasters)
            else:
                p.hand.clear()

        self.phase = "initial_place"
        starter = self.players[self.round_starter_index]
        self.status_text = (
            f"第 {self.round} 轮开始！全员同时暗放第 1 张垫片（由 {starter.name} 先手叫价或加牌）。"
        )
        push_event(
            self.events,
            "round_start",
            f"第 {self.round} 轮开始，{len(self._alive_players())} 名幸存玩家同时暗放首张垫片。",
            round=self.round,
            starter=starter.id,
        )

    # ------------------------------------------------------------------
    # V20 Multi Contract Queries
    # ------------------------------------------------------------------

    def _get_player(self, pid: str) -> SkullPlayer:
        player = self._player_map.get(str(pid or "").strip())
        if player is None:
            raise ValueError(f"未知的玩家编号：{pid}")
        return player

    def _resolve_viewer(self, viewer_id: str) -> SkullPlayer | None:
        key = str(viewer_id or "").strip()
        if not key:
            return None
        if key in self._player_map:
            return self._player_map[key]
        for p in self.players:
            if p.visitor_number is not None and (
                key == str(p.visitor_number) or key == f"h_{p.visitor_number}"
            ):
                return p
        return None

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        if self.phase == "initial_place":
            return None
        if self.phase in ("turn_action", "bidding"):
            return self.players[self.turn_index].id
        if self.phase == "flipping":
            return self.highest_bidder_id
        if self.phase == "choose_discard":
            return self._pending_discard_player_id
        return None

    def pending_player_ids(self) -> list[str]:
        if self.finished:
            return []
        if self.phase == "initial_place":
            return [p.id for p in self.players if p.alive and len(p.stack) == 0]
        cur = self.current_turn_player_id()
        return [cur] if cur is not None else []

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        return [
            pid
            for pid in self.pending_player_ids()
            if self._player_map[pid].is_ai
        ]

    def takeover_player_as_ai(self, player_id: str) -> bool:
        player = self._player_map.get(str(player_id or "").strip())
        if player is None:
            return False
        if not player.is_ai:
            player.is_ai = True
            push_event(
                self.events,
                "takeover",
                f"{player.name} 已由星灵 AI 接管。",
                actor=player.id,
            )
        return True

    # ------------------------------------------------------------------
    # Core Actions & State Transitions
    # ------------------------------------------------------------------

    def apply_action(
        self,
        actor_id: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已结束，无法继续操作")
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是 JSON 对象")  # noqa: TRY004

        player = self._get_player(actor_id)
        if not player.alive:
            raise ValueError("你已出局，无法执行操作")

        action = str(payload.get("action") or "").strip().lower()

        if self.phase == "initial_place":
            return self._handle_initial_place(player, action, payload)
        if self.phase == "turn_action":
            return self._handle_turn_action(player, action, payload)
        if self.phase == "bidding":
            return self._handle_bidding(player, action, payload)
        if self.phase == "flipping":
            return self._handle_flipping(player, action, payload)
        if self.phase == "choose_discard":
            return self._handle_choose_discard(player, action, payload)

        raise ValueError(f"当前阶段无法执行操作：{self.phase}")

    def _parse_disc(self, payload: Mapping[str, Any]) -> str:
        raw = str(payload.get("disc") or payload.get("coaster") or "").strip().lower()
        if raw in ("rose", "玫瑰"):
            return DISC_ROSE
        if raw in ("skull", "骷髅"):
            return DISC_SKULL
        raise ValueError("垫片类型必须是 rose 或 skull")

    def _handle_initial_place(
        self,
        player: SkullPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if action not in ("place", "place_disc", "play"):
            raise ValueError("首轮暗放阶段仅支持 place 操作")
        if len(player.stack) > 0:
            raise ValueError("本轮你已经暗放了初始垫片")

        disc = self._parse_disc(payload)
        if disc not in player.hand:
            raise ValueError(f"手中没有可放置的 {disc} 垫片")

        player.hand.remove(disc)
        player.stack.append(disc)
        player.last_action = "place"
        self.move_count += 1

        remaining = [p for p in self.players if p.alive and len(p.stack) == 0]
        push_event(
            self.events,
            "initial_place",
            f"{player.name} 暗放了首张垫片（剩余 {len(remaining)} 人未放）。",
            actor=player.id,
        )

        if not remaining:
            self.phase = "turn_action"
            self.turn_index = self.round_starter_index
            cur = self.players[self.turn_index]
            self.status_text = (
                f"首张垫片全部暗放完毕！轮到 {cur.name} 选择追加暗放或开启叫价。"
            )
            push_event(
                self.events,
                "phase_turn_action",
                f"全员首放完毕，桌面共有 {self._total_discs_on_table()} 张垫片，轮到 {cur.name} 行动。",
                actor=cur.id,
            )
        else:
            self.status_text = (
                f"第 {self.round} 轮首放阶段：等待其余 {len(remaining)} 名玩家暗放垫片。"
            )

        return {
            "ok": True,
            "action": "place",
            "actor": player.id,
            "phase": self.phase,
            "stack_size": len(player.stack),
        }

    def _handle_turn_action(
        self,
        player: SkullPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if player.id != self.players[self.turn_index].id:
            raise ValueError("当前不是你的行动回合")

        if action in ("place", "place_disc"):
            if not player.hand:
                raise ValueError("手中已无剩余垫片，必须开启叫价（bid）")
            disc = self._parse_disc(payload)
            if disc not in player.hand:
                raise ValueError(f"手中没有可放置的 {disc} 垫片")

            player.hand.remove(disc)
            player.stack.append(disc)
            player.last_action = "place"
            self.move_count += 1

            self.turn_index = self._next_alive_index(self.turn_index)
            nxt = self.players[self.turn_index]
            total = self._total_discs_on_table()
            self.status_text = (
                f"{player.name} 追加暗放了 1 张垫片（桌面共 {total} 张）。轮到 {nxt.name} 行动。"
            )
            push_event(
                self.events,
                "place",
                f"{player.name} 在自己牌堆顶追加暗放 1 张垫片（现 {len(player.stack)} 张）。",
                actor=player.id,
                stack_size=len(player.stack),
                total_discs=total,
            )
            return {
                "ok": True,
                "action": "place",
                "actor": player.id,
                "phase": self.phase,
                "stack_size": len(player.stack),
            }

        if action in ("bid", "start_bid"):
            return self._apply_bid(player, payload, is_opening=True)

        raise ValueError("行动阶段仅支持 place 或 bid")

    def _handle_bidding(
        self,
        player: SkullPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if player.id != self.players[self.turn_index].id:
            raise ValueError("当前不是你的叫价回合")

        if action in ("bid", "raise"):
            return self._apply_bid(player, payload, is_opening=False)

        if action == "pass":
            if player.id == self.highest_bidder_id:
                raise ValueError("当前最高叫价者不能放弃")
            self.passed_bidders.add(player.id)
            player.last_action = "pass"
            self.move_count += 1

            active_bidders = [
                p for p in self._alive_players() if p.id not in self.passed_bidders
            ]
            push_event(
                self.events,
                "pass_bid",
                f"{player.name} 放弃加价。",
                actor=player.id,
            )
            if len(active_bidders) <= 1:
                self._enter_flipping()
            else:
                self.turn_index = self._next_alive_index(
                    self.turn_index, exclude=self.passed_bidders
                )
                nxt = self.players[self.turn_index]
                self.status_text = (
                    f"当前最高叫价：{self._player_map[str(self.highest_bidder_id)].name} 叫 {self.highest_bid} 朵玫瑰。"
                    f"轮到 {nxt.name} 加价或放弃。"
                )
            return {
                "ok": True,
                "action": "pass",
                "actor": player.id,
                "phase": self.phase,
            }

        raise ValueError("叫价阶段仅支持 bid 或 pass")

    def _apply_bid(
        self,
        player: SkullPlayer,
        payload: Mapping[str, Any],
        *,
        is_opening: bool,
    ) -> dict[str, Any]:
        raw_amount = payload.get("amount")
        if raw_amount is None:
            raw_amount = payload.get("bid")
        if not is_strict_int(raw_amount):
            raise ValueError("叫价数量必须是整数")
        amount = int(raw_amount)
        total = self._total_discs_on_table()
        min_allowed = 1 if is_opening else self.highest_bid + 1
        if not (min_allowed <= amount <= total):
            raise ValueError(f"叫价必须在 {min_allowed} 到 {total} 之间")

        self.highest_bid = amount
        self.highest_bidder_id = player.id
        if is_opening:
            self.passed_bidders.clear()
        self.bid_history.append({"player_id": player.id, "amount": amount})
        player.last_action = f"bid:{amount}"
        self.move_count += 1

        verb = "开启叫价" if is_opening else "加价至"
        push_event(
            self.events,
            "bid",
            f"{player.name} {verb} {amount} 朵玫瑰（桌面共 {total} 张垫片）！",
            actor=player.id,
            amount=amount,
            total_discs=total,
        )

        # Maximum possible bid or only 1 active bidder -> immediately begin flipping!
        active_bidders = [
            p for p in self._alive_players() if p.id not in self.passed_bidders
        ]
        if amount >= total or len(active_bidders) <= 1:
            self._enter_flipping()
        else:
            self.phase = "bidding"
            self.turn_index = self._next_alive_index(
                self.turn_index, exclude=self.passed_bidders
            )
            nxt = self.players[self.turn_index]
            self.status_text = (
                f"{player.name} 叫价 {amount} 朵玫瑰！轮到 {nxt.name} 加价（{amount + 1}..{total}）或放弃。"
            )

        return {
            "ok": True,
            "action": "bid",
            "actor": player.id,
            "amount": amount,
            "phase": self.phase,
        }

    def _enter_flipping(self) -> None:
        self.phase = "flipping"
        self.revealed_roses = 0
        self.flip_log.clear()
        bidder = self._player_map[str(self.highest_bidder_id)]
        self.status_text = (
            f"{bidder.name} 以 {self.highest_bid} 朵玫瑰赢得翻牌权！"
            f"必须先从顶到底翻完自己的 {bidder.unflipped_count} 张垫片。"
        )
        push_event(
            self.events,
            "start_flip",
            f"{bidder.name} 赢得叫价（目标 {self.highest_bid} 朵玫瑰），开始逐张翻牌！",
            actor=bidder.id,
            target_roses=self.highest_bid,
        )

    def _handle_flipping(
        self,
        player: SkullPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if player.id != self.highest_bidder_id:
            raise ValueError("只有最高叫价者才能在翻牌阶段翻牌")
        if action not in ("flip", "reveal", "flip_disc"):
            raise ValueError("翻牌阶段仅支持 flip 操作")

        raw_target = str(
            payload.get("target_id") or payload.get("target") or ""
        ).strip()
        if not raw_target:
            if player.unflipped_count > 0:
                raw_target = player.id
            else:
                raise ValueError("必须指定要翻开哪位玩家的牌堆顶（target_id）")

        target = self._get_player(raw_target)
        if not target.alive or target.unflipped_count <= 0:
            raise ValueError("目标玩家牌堆已无可翻开的垫片")

        # Strict official Skull rule: MUST flip ALL own discs top-down first!
        if player.unflipped_count > 0 and target.id != player.id:
            raise ValueError("必须先翻完自己牌堆顶部的全部垫片，才能翻其他玩家的垫片")

        # Flip top unflipped disc (top is index len(stack) - 1 - revealed_count)
        flip_idx = len(target.stack) - 1 - target.revealed_count
        disc = target.stack[flip_idx]
        target.revealed_count += 1
        self.move_count += 1

        flip_entry = {
            "bidder_id": player.id,
            "target_id": target.id,
            "target_name": target.name,
            "disc": disc,
            "disc_zh": "玫瑰" if disc == DISC_ROSE else "骷髅",
        }
        self.flip_log.append(flip_entry)

        if disc == DISC_ROSE:
            self.revealed_roses += 1
            push_event(
                self.events,
                "flip_rose",
                (
                    f"{player.name} 翻开了 {target.name} 的一张【玫瑰】！"
                    f"（进度 {self.revealed_roses}/{self.highest_bid}）"
                ),
                actor=player.id,
                target=target.id,
                revealed_roses=self.revealed_roses,
                target_roses=self.highest_bid,
            )

            if self.revealed_roses >= self.highest_bid:
                player.points += 1
                self.last_round_outcome = {
                    "round": self.round,
                    "success": True,
                    "bidder_id": player.id,
                    "bidder_name": player.name,
                    "bid": self.highest_bid,
                    "flips": list(self.flip_log),
                }
                push_event(
                    self.events,
                    "bid_success",
                    f"{player.name} 成功翻出 {self.highest_bid} 朵玫瑰！获得 1 分（现有 {player.points}/{self.win_points} 分）！",
                    actor=player.id,
                    points=player.points,
                )
                if player.points >= self.win_points:
                    self._finish_game(
                        player,
                        f"胜利！{player.name} 率先集齐 {self.win_points} 分，荣膺骷髅玫瑰赌王！",
                    )
                else:
                    self._start_round(
                        self.round + 1,
                        starter_index=self._player_index[player.id],
                    )
            else:
                if player.unflipped_count > 0:
                    self.status_text = (
                        f"翻出玫瑰（{self.revealed_roses}/{self.highest_bid}）！"
                        f"{player.name} 仍需继续翻完自己剩余 {player.unflipped_count} 张垫片。"
                    )
                else:
                    self.status_text = (
                        f"翻出玫瑰（{self.revealed_roses}/{self.highest_bid}）！"
                        f"请 {player.name} 选择一位对手翻开其牌堆顶垫片。"
                    )
            return {
                "ok": True,
                "action": "flip",
                "actor": player.id,
                "target_id": target.id,
                "disc": DISC_ROSE,
                "revealed_roses": self.revealed_roses,
                "phase": self.phase,
            }

        # Flipped a SKULL!!
        hit_own_skull = target.id == player.id
        self.last_round_outcome = {
            "round": self.round,
            "success": False,
            "bidder_id": player.id,
            "bidder_name": player.name,
            "bid": self.highest_bid,
            "skull_owner_id": target.id,
            "skull_owner_name": target.name,
            "hit_own_skull": hit_own_skull,
            "flips": list(self.flip_log),
        }

        if hit_own_skull:
            push_event(
                self.events,
                "flip_skull",
                f"糟糕！{player.name} 翻到了自己的【骷髅】，挑战失败！",
                actor=player.id,
                target=target.id,
                hit_own_skull=True,
            )
            if len(player.coasters) <= 1:
                player.coasters.clear()
                player.hand.clear()
                player.stack.clear()
                player.lost_count += 1
                player.alive = False
                push_event(
                    self.events,
                    "eliminated",
                    f"{player.name} 失去最后 1 张垫片，遗憾出局！",
                    actor=player.id,
                )
                if not self._check_survivor_win():
                    next_idx = self._next_alive_index(self._player_index[player.id])
                    self._start_round(self.round + 1, starter_index=next_idx)
            else:
                # Official Skull rule: hitting own skull lets bidder choose which coaster to discard!
                self.phase = "choose_discard"
                self._pending_discard_player_id = player.id
                self._next_round_starter_id = player.id
                self.status_text = (
                    f"{player.name} 翻到自己的骷髅！请自行选择永久弃置 1 张垫片（玫瑰或骷髅）。"
                )
        else:
            # Hit opponent's skull -> lose 1 RANDOM coaster secretly!
            lost_idx = self._rng.randrange(len(player.coasters))
            player.coasters.pop(lost_idx)
            player.lost_count += 1
            push_event(
                self.events,
                "flip_skull",
                (
                    f"轰！{player.name} 踩中了 {target.name} 埋伏的【骷髅】！"
                    f"{player.name} 随机永久失去 1 张垫片（剩余 {len(player.coasters)} 张）。"
                ),
                actor=player.id,
                target=target.id,
                hit_own_skull=False,
                remaining_coasters=len(player.coasters),
            )
            if len(player.coasters) == 0:
                player.alive = False
                push_event(
                    self.events,
                    "eliminated",
                    f"{player.name} 的全部垫片均已损失，出局！",
                    actor=player.id,
                )
            if not self._check_survivor_win():
                self._start_round(
                    self.round + 1,
                    starter_index=self._player_index[target.id],
                )

        return {
            "ok": True,
            "action": "flip",
            "actor": player.id,
            "target_id": target.id,
            "disc": DISC_SKULL,
            "hit_own_skull": hit_own_skull,
            "phase": self.phase,
        }

    def _handle_choose_discard(
        self,
        player: SkullPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if player.id != self._pending_discard_player_id:
            raise ValueError("当前不是你的弃片选择回合")
        if action not in ("discard", "choose_discard", "lose_coaster"):
            raise ValueError("弃片阶段仅支持 discard 操作")

        disc = self._parse_disc(payload)
        if disc not in player.coasters:
            raise ValueError(f"你当前不持有 {disc} 垫片可供弃置")

        player.coasters.remove(disc)
        player.lost_count += 1
        self.move_count += 1
        self._pending_discard_player_id = None

        push_event(
            self.events,
            "discard_coaster",
            f"{player.name} 秘密永久弃置了 1 张垫片（剩余 {len(player.coasters)} 张）。",
            actor=player.id,
            remaining_coasters=len(player.coasters),
        )
        if len(player.coasters) == 0:
            player.alive = False
            push_event(
                self.events,
                "eliminated",
                f"{player.name} 已无剩余垫片，出局！",
                actor=player.id,
            )

        if not self._check_survivor_win():
            starter_idx = self._player_index.get(
                str(self._next_round_starter_id or player.id),
                self._player_index[player.id],
            )
            self._start_round(self.round + 1, starter_index=starter_idx)

        return {
            "ok": True,
            "action": "discard",
            "actor": player.id,
            "remaining_coasters": len(player.coasters),
            "phase": self.phase,
        }

    def _check_survivor_win(self) -> bool:
        survivors = self._alive_players()
        if len(survivors) <= 1:
            if len(survivors) == 1:
                w = survivors[0]
                self._finish_game(
                    w,
                    f"全员淘汰！{w.name} 成为最后幸存者，赢得骷髅玫瑰胜利！",
                )
            else:
                self.finished = True
                self.phase = "finished"
                self.winner = "draw"
                self.winner_ids = []
                self.status_text = "所有玩家同归于尽，平局收场。"
            return True
        return False

    def _finish_game(self, winner: SkullPlayer, text: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner.id
        self.winner_ids = [winner.id]
        self.status_text = text
        push_event(
            self.events,
            "game_over",
            text,
            winner=winner.id,
            winner_ids=[winner.id],
        )

    # ------------------------------------------------------------------
    # Smart Bluffing & Bidding AI
    # ------------------------------------------------------------------

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None:
        if self.finished:
            return None
        pending = self.pending_ai_ids()
        if not pending:
            return None
        if ai_id is not None:
            target = str(ai_id).strip()
            if target not in pending:
                return None
        else:
            target = pending[0]

        player = self._player_map[target]
        if self.phase == "initial_place":
            disc = self._ai_choose_place(player, initial=True)
            return self.apply_action(target, {"action": "place", "disc": disc})
        if self.phase == "turn_action":
            return self.apply_action(target, self._ai_choose_turn_action(player))
        if self.phase == "bidding":
            return self.apply_action(target, self._ai_choose_bid_response(player))
        if self.phase == "flipping":
            flip_target = self._ai_choose_flip_target(player)
            return self.apply_action(target, {"action": "flip", "target_id": flip_target})
        if self.phase == "choose_discard":
            disc = self._ai_choose_discard(player)
            return self.apply_action(target, {"action": "discard", "disc": disc})
        return None

    def _ai_choose_place(self, player: SkullPlayer, *, initial: bool) -> str:
        has_rose = DISC_ROSE in player.hand
        has_skull = DISC_SKULL in player.hand
        if has_rose and not has_skull:
            return DISC_ROSE
        if has_skull and not has_rose:
            return DISC_SKULL

        # Both rose and skull available
        opponents_near_win = any(
            p.alive and p.id != player.id and p.points >= self.win_points - 1
            for p in self.players
        )
        if initial:
            skull_prob = 0.36 if opponents_near_win else 0.28
            if self.difficulty == "easy":
                skull_prob = 0.25
            return DISC_SKULL if self._rng.random() < skull_prob else DISC_ROSE

        # Subsequent placement: laying a skull on top of a rose is a classic trap!
        skull_prob = 0.42 if opponents_near_win else 0.30
        if player.points >= self.win_points - 1:
            # If we're 1 point from winning, prefer stacking safe roses!
            skull_prob = 0.16
        return DISC_SKULL if self._rng.random() < skull_prob else DISC_ROSE

    def _ai_estimate_safe_roses(self, player: SkullPlayer) -> int:
        """Estimate comfortable bid ceiling assuming own stack has NO skull."""
        own_roses = len(player.stack)
        opp_stacks = [
            len(p.stack) for p in self._alive_players() if p.id != player.id
        ]
        # Roughly ~65% of opponent discs are safe when stacks are small, slightly more on deep stacks
        est_opp_safe = sum(
            max(0.0, s - (0.55 if s == 1 else 0.72)) for s in opp_stacks
        )
        aggression = {"easy": 0.85, "normal": 1.0, "hard": 1.08}[self.difficulty]
        return max(own_roses, round(own_roses + est_opp_safe * aggression))

    def _ai_choose_turn_action(self, player: SkullPlayer) -> dict[str, Any]:
        total = self._total_discs_on_table()
        own_has_skull = DISC_SKULL in player.stack

        if not player.hand:
            # Hand empty -> MUST bid!
            if own_has_skull:
                # Bid small to bait someone else into outbidding us!
                bait = min(total, max(1, total // 2))
                return {"action": "bid", "amount": bait}
            safe = min(total, max(1, self._ai_estimate_safe_roses(player)))
            bid = min(total, max(1, safe - (1 if safe > 2 else 0)))
            return {"action": "bid", "amount": bid}

        # Have discs in hand: decide whether to stack or start bidding
        if own_has_skull:
            # Classic Skull bluff: occasionally start a low bait bid even with own skull!
            bait_chance = {"easy": 0.12, "normal": 0.24, "hard": 0.30}[self.difficulty]
            if total >= len(self._alive_players()) + 1 and self._rng.random() < bait_chance:
                bait = max(1, min(total - 1, len(player.stack)))
                return {"action": "bid", "amount": bait}
            return {"action": "place", "disc": self._ai_choose_place(player, initial=False)}

        # Pure roses on own stack
        bid_chance = 0.28 + 0.16 * max(0, total - len(self._alive_players()))
        if player.points >= self.win_points - 1:
            bid_chance += 0.15
        if self._rng.random() < min(0.85, bid_chance):
            safe = self._ai_estimate_safe_roses(player)
            opening = max(1, min(total, max(len(player.stack), safe - 1)))
            return {"action": "bid", "amount": opening}
        return {"action": "place", "disc": self._ai_choose_place(player, initial=False)}

    def _ai_choose_bid_response(self, player: SkullPlayer) -> dict[str, Any]:
        total = self._total_discs_on_table()
        if self.highest_bid >= total:
            return {"action": "pass"}

        own_has_skull = DISC_SKULL in player.stack
        if own_has_skull:
            # Never want to actually win a bid with our own skull buried!
            # Only rare bluff-raise on hard when several bidders remain active.
            remaining_bidders = [
                p for p in self._alive_players()
                if p.id not in self.passed_bidders and p.id != player.id
            ]
            if (
                self.difficulty == "hard"
                and len(remaining_bidders) >= 2
                and self.highest_bid + 1 < total
                and self._rng.random() < 0.14
            ):
                return {"action": "bid", "amount": self.highest_bid + 1}
            return {"action": "pass"}

        safe_cap = self._ai_estimate_safe_roses(player)
        # Push slightly harder if current leader is about to win!
        leader = self._player_map.get(str(self.highest_bidder_id or ""))
        if leader is not None and leader.points >= self.win_points - 1:
            safe_cap = min(total, safe_cap + 1)

        next_bid = self.highest_bid + 1
        if next_bid <= safe_cap:
            if self.difficulty == "easy" and self._rng.random() < 0.22:
                return {"action": "pass"}
            # Jump by 1 (or occasionally 2 on hard)
            jump = (
                2
                if (
                    self.difficulty == "hard"
                    and next_bid + 1 <= safe_cap
                    and self._rng.random() < 0.25
                )
                else 1
            )
            return {"action": "bid", "amount": min(total, self.highest_bid + jump)}

        # Small gamble if next_bid == safe_cap + 1
        if (
            next_bid == safe_cap + 1
            and next_bid <= total
            and self._rng.random() < (0.12 if self.difficulty == "hard" else 0.08)
        ):
            return {"action": "bid", "amount": next_bid}
        return {"action": "pass"}

    def _ai_choose_flip_target(self, player: SkullPlayer) -> str:
        # Must flip own stack first!
        if player.unflipped_count > 0:
            return player.id

        candidates = [
            p
            for p in self._alive_players()
            if p.id != player.id and p.unflipped_count > 0
        ]
        if self.difficulty == "easy":
            return self._rng.choice(candidates).id

        # Genuine Skull deduction: opponents who bid high in this round almost
        # certainly did NOT put their own Skull in their stack!
        max_bid_by_player: dict[str, int] = {}
        for entry in self.bid_history:
            pid = str(entry["player_id"])
            amt = int(entry["amount"])
            if amt > max_bid_by_player.get(pid, 0):
                max_bid_by_player[pid] = amt

        def safety_score(opp: SkullPlayer) -> float:
            # Higher score = safer to flip
            bid_signal = max_bid_by_player.get(opp.id, 0) * 1.4
            # Players with fewer coasters lost & thicker stacks have lower skull probability per top disc
            stack_factor = opp.unflipped_count * 0.35
            # Already flipped roses on this opponent's stack increase chance their bottom disc is a skull!
            already_flipped_penalty = opp.revealed_count * 0.9
            jitter = self._rng.uniform(0.0, 0.35 if self.difficulty == "hard" else 1.2)
            return bid_signal + stack_factor - already_flipped_penalty + jitter

        best = max(candidates, key=safety_score)
        return best.id

    def _ai_choose_discard(self, player: SkullPlayer) -> str:
        # Only entered when player hit own skull and has >= 2 coasters
        roses = player.coasters.count(DISC_ROSE)
        skulls = player.coasters.count(DISC_SKULL)
        if skulls == 0:
            return DISC_ROSE
        if roses == 0:
            return DISC_SKULL
        # Keep the Skull for defensive deterrence while keeping at least 1 Rose!
        if roses >= 2:
            return DISC_ROSE
        # Down to 1 Rose + 1 Skull: keeping Rose helps win bids, keeping Skull bluffs
        return DISC_SKULL if self.difficulty == "hard" and player.points >= self.win_points - 1 else DISC_ROSE

    # ------------------------------------------------------------------
    # Serialization & Summary (Strict Zero-Leak)
    # ------------------------------------------------------------------

    def _valid_actions_for(self, viewer: SkullPlayer | None) -> list[str]:
        if self.finished or viewer is None or not viewer.alive:
            return []
        if viewer.id not in self.pending_player_ids():
            return []
        if self.phase == "initial_place":
            return ["place"]
        if self.phase == "turn_action":
            return ["place", "bid"] if viewer.hand else ["bid"]
        if self.phase == "bidding":
            return ["bid", "pass"] if self.highest_bid < self._total_discs_on_table() else ["pass"]
        if self.phase == "flipping":
            return ["flip"]
        if self.phase == "choose_discard":
            return ["discard"]
        return []

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        viewer = self._resolve_viewer(viewer_id)
        vid = viewer.id if viewer is not None else ""
        pending = self.pending_player_ids()
        total_discs = self._total_discs_on_table()

        players_view: list[dict[str, Any]] = []
        for p in self.players:
            show_private = self.finished or (p.id == vid)
            # Stack discs bottom -> top; top `revealed_count` are publicly revealed!
            stack_len = len(p.stack)
            reveal_threshold = stack_len - p.revealed_count
            stack_view: list[dict[str, Any]] = []
            for i, d in enumerate(p.stack):
                is_rev = i >= reveal_threshold
                if is_rev or show_private:
                    stack_view.append(
                        {
                            "revealed": is_rev,
                            "disc": d,
                            "disc_zh": "玫瑰" if d == DISC_ROSE else "骷髅",
                        }
                    )
                else:
                    stack_view.append(
                        {"revealed": False, "disc": None, "disc_zh": "暗置"}
                    )

            entry: dict[str, Any] = {
                "id": p.id,
                "name": p.name,
                "is_ai": p.is_ai,
                "alive": p.alive,
                "points": p.points,
                "total_coasters": len(p.coasters),
                "hand_count": len(p.hand),
                "stack_size": stack_len,
                "revealed_count": p.revealed_count,
                "unflipped_count": p.unflipped_count,
                "lost_count": p.lost_count,
                "has_initial_placed": len(p.stack) > 0,
                "has_passed_bid": p.id in self.passed_bidders,
                "stack": stack_view,
                "last_action": p.last_action,
                "is_pending": p.id in pending,
            }
            if show_private:
                entry["coasters"] = list(p.coasters)
            players_view.append(entry)

        my_hand = list(viewer.hand) if viewer is not None else []
        my_coasters = list(viewer.coasters) if viewer is not None else []
        my_stack = list(viewer.stack) if viewer is not None else []

        must_flip_self = bool(
            self.phase == "flipping"
            and self.highest_bidder_id is not None
            and self._player_map[self.highest_bidder_id].unflipped_count > 0
        )

        valid_actions = self._valid_actions_for(viewer)
        return {
            "game_type": self.game_type,
            "game_kind": self.game_kind,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "round": self.round,
            "win_points": self.win_points,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "current_turn_player_id": self.current_turn_player_id(),
            "pending_player_ids": pending,
            "pending_ai_ids": self.pending_ai_ids(),
            "viewer_id": vid,
            "can_act": bool(valid_actions),
            "valid_actions": valid_actions,
            "players": players_view,
            "my_hand": my_hand,
            "my_coasters": my_coasters,
            "my_stack": my_stack,
            "total_discs_on_table": total_discs,
            "highest_bid": self.highest_bid,
            "highest_bidder_id": self.highest_bidder_id,
            "passed_bidders": sorted(self.passed_bidders),
            "revealed_roses": self.revealed_roses,
            "must_flip_self": must_flip_self,
            "flip_log": list(self.flip_log),
            "last_round_outcome": (
                dict(self.last_round_outcome)
                if self.last_round_outcome is not None
                else None
            ),
            "status_text": self.status_text,
            "events": [dict(ev) for ev in self.events[-PUBLIC_EVENT_LIMIT:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        ordered = sorted(
            self.players,
            key=lambda p: (
                0 if p.id in self.winner_ids else 1,
                -p.points,
                0 if p.alive else 1,
                -len(p.coasters),
                p.id,
            ),
        )
        rankings: list[dict[str, Any]] = []
        for idx, p in enumerate(ordered, start=1):
            rankings.append(
                {
                    "rank": 1 if p.id in self.winner_ids else idx,
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "alive": p.alive,
                    "points": p.points,
                    "coasters_left": len(p.coasters),
                    "score": p.points * 10 + len(p.coasters),
                    "is_winner": p.id in self.winner_ids,
                }
            )
        return {
            "game_type": self.game_type,
            "title_zh": self.TITLE_ZH,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "rounds_played": self.round,
            "move_count": self.move_count,
            "status_text": self.status_text,
            "rankings": rankings,
        }
