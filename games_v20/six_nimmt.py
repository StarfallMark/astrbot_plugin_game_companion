"""《谁是牛头王》 (6 Nimmt! / Take 5) — v0.20.0 Multiplayer Card Game Engine.

Authentic rules:
- 104 numbered cards (1..104) with exact official bullhead penalties:
  * 55 -> 7 bullheads
  * Multiples of 11 (11, 22, 33, 44, 66, 77, 88, 99) -> 5 bullheads
  * Multiples of 10 (10, 20, ..., 100) -> 3 bullheads
  * Remaining multiples of 5 (5, 15, 25, ..., 95) -> 2 bullheads
  * All other cards -> 1 bullhead
- 4 table rows initialized with 1 card each (sorted ascending), 10 cards dealt per player.
- Simultaneous blind card selection (phase ``pick``): once every player locks in,
  all selected cards are revealed and resolved in ascending card order.
- Each card goes onto the row whose rightmost card is highest while still LOWER than
  the played card. Placing the 6th card onto a 5-card row forces that player to eat
  the 5 cards (gaining their bullheads) while the played card begins a fresh row.
- If a played card is lower than ALL 4 rows, resolution pauses in ``choose_row`` so
  that player chooses one row to eat and replace with their played card.
- Lowest total bullheads wins after 1 full 10-card round (or configurable
  multi-round / 66-bullhead threshold).
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar

from .base import clamp_int, is_strict_int, normalize_difficulty, push_event

DECK_MIN = 1
DECK_MAX = 104
ROW_COUNT = 4
MAX_ROW_CARDS = 5
HAND_SIZE = 10
DEFAULT_TARGET_BULLHEADS = 66
PUBLIC_EVENT_LIMIT = 24


def bullheads_for_card(number: int) -> int:
    """Return the exact official 6 Nimmt! bullhead value for card ``1..104``."""
    if not is_strict_int(number) or not (DECK_MIN <= number <= DECK_MAX):
        raise ValueError(f"无效的牛头牌编号：{number}")
    if number == 55:
        return 7
    if number % 11 == 0:
        return 5
    if number % 10 == 0:
        return 3
    if number % 5 == 0:
        return 2
    return 1


def card_dict(number: int) -> dict[str, int]:
    """Serialize one numbered card with its bullhead count."""
    return {"number": int(number), "bullheads": bullheads_for_card(int(number))}


@dataclass(slots=True)
class SixNimmtPlayer:
    """One player seated at the 6 Nimmt! table."""

    id: str
    name: str
    is_ai: bool = False
    visitor_number: int | None = None
    persona: str = ""
    hand: list[int] = field(default_factory=list)
    bullheads: int = 0
    round_bullheads: int = 0
    eaten_cards: list[int] = field(default_factory=list)
    last_played_card: int | None = None


def _parse_players(
    players: Sequence[Any],
    *,
    min_players: int,
    max_players: int,
    game_label: str,
) -> list[SixNimmtPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")  # noqa: TRY004
    if not (min_players <= len(players) <= max_players):
        raise ValueError(f"{game_label}需要 {min_players} 到 {max_players} 名玩家")

    parsed: list[SixNimmtPlayer] = []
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
            SixNimmtPlayer(
                id=pid,
                name=name,
                is_ai=is_ai,
                visitor_number=visitor_number,
                persona=persona,
            )
        )
    return parsed


class SixNimmtGame:
    """Server-authoritative 2–8 player 《谁是牛头王》 (6 Nimmt!) engine.

    Strict Zero-Leak Invariants:
    - ``to_dict(viewer_id)`` NEVER exposes any other player's remaining ``hand``.
    - During ``phase == "pick"``, unrevealed selections in ``_pending_picks`` are
      STRICTLY hidden from everyone except the submitting player (``my_picked_card``).
    - Once all players lock in, the turn's played cards become public for ascending
      resolution (including during ``choose_row``), while remaining hands stay private.
    """

    GAME_TYPE: ClassVar[str] = "six_nimmt"
    GAME_KIND: ClassVar[str] = "multi"
    TITLE_ZH: ClassVar[str] = "谁是牛头王"
    MIN_PLAYERS: ClassVar[int] = 2
    MAX_PLAYERS: ClassVar[int] = 8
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

        self.players: list[SixNimmtPlayer] = _parse_players(
            players,
            min_players=self.MIN_PLAYERS,
            max_players=self.MAX_PLAYERS,
            game_label=self.TITLE_ZH,
        )
        self._player_map: dict[str, SixNimmtPlayer] = {p.id: p for p in self.players}
        self._rng: random.Random = random.Random(seed)

        has_explicit_target = (
            "target_bullheads" in kwargs and kwargs.get("target_bullheads") is not None
        )
        has_explicit_rounds = (
            "max_rounds" in kwargs and kwargs.get("max_rounds") is not None
        )
        play_to_66 = bool(kwargs.get("play_to_66", False))

        self.target_bullheads: int = clamp_int(
            kwargs.get("target_bullheads"),
            10,
            200,
            default=DEFAULT_TARGET_BULLHEADS,
        )
        if has_explicit_rounds:
            self.max_rounds: int = clamp_int(
                kwargs.get("max_rounds"), 1, 20, default=1
            )
        elif has_explicit_target or play_to_66:
            self.max_rounds = 20
        else:
            self.max_rounds = 1

        self.round: int = 1
        self.turn_in_round: int = 1
        self.phase: str = "pick"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []

        self.rows: list[list[int]] = []
        self._seen_cards_round: set[int] = set()
        self._pending_picks: dict[str, int] = {}
        self._resolution_queue: list[tuple[int, str]] = []
        self._pending_row_choice: tuple[str, int] | None = None
        self.last_reveal: list[dict[str, Any]] = []
        self.last_turn_steps: list[dict[str, Any]] = []
        self.round_history: list[dict[str, Any]] = []

        self._start_round(1)

    # ------------------------------------------------------------------
    # Round Setup
    # ------------------------------------------------------------------

    def _start_round(self, round_num: int) -> None:
        self.round = round_num
        self.turn_in_round = 1
        self.phase = "pick"
        self._pending_picks.clear()
        self._resolution_queue.clear()
        self._pending_row_choice = None
        self._seen_cards_round.clear()

        deck = list(range(DECK_MIN, DECK_MAX + 1))
        self._rng.shuffle(deck)

        cursor = 0
        for p in self.players:
            hand = sorted(deck[cursor : cursor + HAND_SIZE])
            cursor += HAND_SIZE
            p.hand = hand
            p.round_bullheads = 0
            p.last_played_card = None

        starters = sorted(deck[cursor : cursor + ROW_COUNT])
        self.rows = [[c] for c in starters]
        self._seen_cards_round.update(starters)

        self.status_text = (
            f"第 {self.round} 轮 · 第 1/{HAND_SIZE} 手：全员同时暗选一张手牌出牌。"
        )
        push_event(
            self.events,
            "round_start",
            f"第 {self.round} 轮开牌！四列起始牌为：{', '.join(str(c) for c in starters)}。",
            round=self.round,
            starters=starters,
        )

    # ------------------------------------------------------------------
    # V20 Multi Contract Queries
    # ------------------------------------------------------------------

    def _get_player(self, pid: str) -> SixNimmtPlayer:
        player = self._player_map.get(str(pid or "").strip())
        if player is None:
            raise ValueError(f"未知的玩家编号：{pid}")
        return player

    def _resolve_viewer(self, viewer_id: str) -> SixNimmtPlayer | None:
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
        if self.phase == "choose_row" and self._pending_row_choice is not None:
            return self._pending_row_choice[0]
        return None

    def pending_player_ids(self) -> list[str]:
        if self.finished:
            return []
        if self.phase == "pick":
            return [p.id for p in self.players if p.id not in self._pending_picks]
        if self.phase == "choose_row" and self._pending_row_choice is not None:
            return [self._pending_row_choice[0]]
        return []

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        pending = self.pending_player_ids()
        return [pid for pid in pending if self._player_map[pid].is_ai]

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
    # Core Actions & Resolution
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
        action = str(payload.get("action") or "").strip().lower()

        if self.phase == "pick":
            if action in ("play_card", "pick", "select_card", "play"):
                return self._handle_pick(player, payload)
            raise ValueError(f"当前处于选牌阶段，不支持操作：{action}")

        if self.phase == "choose_row":
            if action in ("choose_row", "eat_row", "select_row"):
                return self._handle_choose_row(player, payload)
            raise ValueError(f"当前处于选列收牌阶段，不支持操作：{action}")

        raise ValueError(f"当前阶段无法执行操作：{self.phase}")

    def _handle_pick(
        self,
        player: SixNimmtPlayer,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if player.id in self._pending_picks:
            raise ValueError("本手已锁牌，请等待其他玩家选牌")

        raw_card = payload.get("card")
        if raw_card is None:
            raw_card = payload.get("card_number")
        if not is_strict_int(raw_card):
            raise ValueError("出牌编号必须是整数")
        card = int(raw_card)
        if card not in player.hand:
            raise ValueError(f"手牌中没有 {card} 号牌")

        self._pending_picks[player.id] = card
        self.move_count += 1

        remaining = len(self.players) - len(self._pending_picks)
        push_event(
            self.events,
            "lock_pick",
            f"{player.name} 已暗扣出牌（剩余 {remaining} 人未选）。",
            actor=player.id,
        )

        if remaining > 0:
            self.status_text = (
                f"第 {self.round} 轮 · 第 {self.turn_in_round}/{HAND_SIZE} 手："
                f"已锁定 {len(self._pending_picks)}/{len(self.players)} 人。"
            )
            return {
                "ok": True,
                "action": "play_card",
                "actor": player.id,
                "locked": True,
                "resolved": False,
                "phase": self.phase,
            }

        # All players have locked in -> reveal simultaneously and resolve ascending!
        picks_snapshot = dict(self._pending_picks)
        self._pending_picks.clear()
        for pid, c_num in picks_snapshot.items():
            p = self._player_map[pid]
            p.hand.remove(c_num)
            p.last_played_card = c_num
            self._seen_cards_round.add(c_num)

        ordered = sorted((c_num, pid) for pid, c_num in picks_snapshot.items())
        self.last_reveal = [
            {
                "player_id": pid,
                "player_name": self._player_map[pid].name,
                "card": card_dict(c_num),
            }
            for c_num, pid in ordered
        ]
        self.last_turn_steps = []
        self._resolution_queue = list(ordered)

        reveal_text = "、".join(
            f"{self._player_map[pid].name}[{c_num}]" for c_num, pid in ordered
        )
        push_event(
            self.events,
            "reveal",
            f"全员亮牌（升序）：{reveal_text}。",
            reveals=list(self.last_reveal),
        )

        self._resolve_queue()
        return {
            "ok": True,
            "action": "play_card",
            "actor": player.id,
            "locked": True,
            "resolved": True,
            "phase": self.phase,
            "reveals": list(self.last_reveal),
            "steps": list(self.last_turn_steps),
        }

    def _handle_choose_row(
        self,
        player: SixNimmtPlayer,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if self._pending_row_choice is None:
            raise ValueError("当前无需选择收牌行")
        chooser_id, card = self._pending_row_choice
        if player.id != chooser_id:
            raise ValueError("当前不是你的选列回合")

        raw_row = payload.get("row")
        if raw_row is None:
            raw_row = payload.get("row_index")
        if not is_strict_int(raw_row):
            raise ValueError("行编号必须是 0 到 3 之间的整数")
        row_idx = int(raw_row)
        if not (0 <= row_idx < ROW_COUNT):
            raise ValueError("行编号必须在 0 到 3 之间")

        self.move_count += 1
        self._pending_row_choice = None
        step = self._eat_row_and_replace(player, card, row_idx, reason="lowest_card")
        self.last_turn_steps.append(step)

        self._resolve_queue()
        return {
            "ok": True,
            "action": "choose_row",
            "actor": player.id,
            "row": row_idx,
            "card": card,
            "eaten_bullheads": step["bullheads_gained"],
            "phase": self.phase,
            "steps": list(self.last_turn_steps),
        }

    def _find_target_row(self, card: int) -> int | None:
        """Find row index with highest tail card still strictly lower than ``card``."""
        best_row: int | None = None
        best_tail = -1
        for idx, row in enumerate(self.rows):
            tail = row[-1]
            if tail < card and tail > best_tail:
                best_tail = tail
                best_row = idx
        return best_row

    def _eat_row_and_replace(
        self,
        player: SixNimmtPlayer,
        card: int,
        row_idx: int,
        *,
        reason: str,
    ) -> dict[str, Any]:
        eaten = list(self.rows[row_idx])
        penalty = sum(bullheads_for_card(c) for c in eaten)
        player.bullheads += penalty
        player.round_bullheads += penalty
        player.eaten_cards.extend(eaten)
        self.rows[row_idx] = [card]

        reason_zh = "牌面小于全部四列，自选收走" if reason == "lowest_card" else "踩中第 6 张爆列，被迫收走"
        push_event(
            self.events,
            "eat_row",
            (
                f"{player.name} 出牌 [{card}] {reason_zh}第 {row_idx + 1} 列 "
                f"({len(eaten)} 张，+{penalty} 牛头，总计 {player.bullheads} 牛头)！"
            ),
            actor=player.id,
            row=row_idx,
            card=card,
            eaten=eaten,
            bullheads_gained=penalty,
            reason=reason,
        )
        return {
            "player_id": player.id,
            "player_name": player.name,
            "card": card_dict(card),
            "row": row_idx,
            "ate_row": True,
            "reason": reason,
            "eaten_cards": [card_dict(c) for c in eaten],
            "bullheads_gained": penalty,
        }

    def _resolve_queue(self) -> None:
        while self._resolution_queue:
            card, pid = self._resolution_queue.pop(0)
            player = self._player_map[pid]
            target_row = self._find_target_row(card)

            if target_row is None:
                self._pending_row_choice = (pid, card)
                self.phase = "choose_row"
                self.status_text = (
                    f"{player.name} 亮出的 [{card}] 小于所有牌列尾牌！请选择要收走的牌列（1-4）。"
                )
                push_event(
                    self.events,
                    "need_row_choice",
                    f"{player.name} 的 [{card}] 小于四列尾牌，需选择收走其中一列。",
                    actor=pid,
                    card=card,
                )
                return

            if len(self.rows[target_row]) >= MAX_ROW_CARDS:
                step = self._eat_row_and_replace(
                    player, card, target_row, reason="sixth_card"
                )
                self.last_turn_steps.append(step)
            else:
                self.rows[target_row].append(card)
                step = {
                    "player_id": player.id,
                    "player_name": player.name,
                    "card": card_dict(card),
                    "row": target_row,
                    "ate_row": False,
                    "reason": "placed",
                    "eaten_cards": [],
                    "bullheads_gained": 0,
                }
                self.last_turn_steps.append(step)
                push_event(
                    self.events,
                    "place_card",
                    f"{player.name} 的 [{card}] 安全接入第 {target_row + 1} 列（现 {len(self.rows[target_row])} 张）。",
                    actor=player.id,
                    row=target_row,
                    card=card,
                )

        # Entire turn resolved! Check if the 10-card round is complete.
        if all(len(p.hand) == 0 for p in self.players):
            self._finish_round()
        else:
            self.turn_in_round += 1
            self.phase = "pick"
            self.status_text = (
                f"第 {self.round} 轮 · 第 {self.turn_in_round}/{HAND_SIZE} 手："
                "全员同时暗选一张手牌出牌。"
            )

    def _finish_round(self) -> None:
        round_scores = [
            {
                "player_id": p.id,
                "name": p.name,
                "round_bullheads": p.round_bullheads,
                "total_bullheads": p.bullheads,
            }
            for p in self.players
        ]
        self.round_history.append({"round": self.round, "scores": round_scores})

        hit_threshold = any(p.bullheads >= self.target_bullheads for p in self.players)
        if hit_threshold or self.round >= self.max_rounds:
            self._finish_game()
        else:
            push_event(
                self.events,
                "round_end",
                f"第 {self.round} 轮结算完成，准备进入第 {self.round + 1} 轮。",
                round=self.round,
                scores=round_scores,
            )
            self._start_round(self.round + 1)

    def _finish_game(self) -> None:
        self.finished = True
        self.phase = "finished"
        min_bullheads = min(p.bullheads for p in self.players)
        winners = [p for p in self.players if p.bullheads == min_bullheads]
        self.winner_ids = [p.id for p in winners]
        self.winner = self.winner_ids[0] if len(self.winner_ids) == 1 else "draw"

        if len(winners) == 1:
            w = winners[0]
            self.status_text = (
                f"对局结束！{w.name} 仅吃下 {w.bullheads} 个牛头，荣获牛头王避雷冠军！"
            )
        else:
            names = "、".join(w.name for w in winners)
            self.status_text = (
                f"对局结束！{names} 同以 {min_bullheads} 个牛头并列第一！"
            )
        push_event(
            self.events,
            "game_over",
            self.status_text,
            winner=self.winner,
            winner_ids=list(self.winner_ids),
            min_bullheads=min_bullheads,
        )

    # ------------------------------------------------------------------
    # Smart Row-Gap Risk AI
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
        if self.phase == "choose_row":
            row_idx = self._ai_choose_row(player)
            return self.apply_action(target, {"action": "choose_row", "row": row_idx})
        if self.phase == "pick":
            card = self._ai_choose_card(player)
            return self.apply_action(target, {"action": "play_card", "card": card})
        return None

    def _row_bullheads(self, row_idx: int) -> int:
        return sum(bullheads_for_card(c) for c in self.rows[row_idx])

    def _ai_choose_row(self, player: SixNimmtPlayer) -> int:
        if self.difficulty == "easy" and self._rng.random() < 0.25:
            return self._rng.randrange(ROW_COUNT)

        best_row = 0
        best_cost = float("inf")
        for idx in range(ROW_COUNT):
            bh = self._row_bullheads(idx)
            # On hard, tie-break by preferring to clear a dangerous 4-5 card row or lower tail
            tie_bonus = 0.0
            if self.difficulty == "hard":
                tie_bonus = -0.05 * len(self.rows[idx]) + 0.001 * self.rows[idx][-1]
            cost = bh + tie_bonus
            if cost < best_cost:
                best_cost = cost
                best_row = idx
        return best_row

    def _ai_choose_card(self, player: SixNimmtPlayer) -> int:
        opponents = len(self.players) - 1
        unseen_pool = max(
            1, DECK_MAX - len(self._seen_cards_round) - len(player.hand)
        )
        known_out = self._seen_cards_round | set(player.hand)
        min_row_bh = min(self._row_bullheads(i) for i in range(ROW_COUNT))

        jitter_scale = {"easy": 10.0, "normal": 2.8, "hard": 0.45}[self.difficulty]

        best_card = player.hand[0]
        best_risk = float("inf")

        for card in player.hand:
            target_row = self._find_target_row(card)
            if target_row is None:
                # Playing lower than all rows guarantees eating the cheapest row,
                # unless another opponent plays an even lower card and steals it first!
                lower_unseen = sum(
                    1 for x in range(1, card) if x not in known_out
                )
                prob_someone_lower = min(
                    0.85, (lower_unseen / unseen_pool) * opponents * 0.45
                )
                risk = min_row_bh * (1.0 - prob_someone_lower * 0.35) + 0.9
                if min_row_bh <= 2 and all(
                    len(r) >= 4 for r in self.rows
                ):
                    # Smart reset move when table is clogged with danger!
                    risk -= 1.2
            else:
                row = self.rows[target_row]
                row_len = len(row)
                row_bh = self._row_bullheads(target_row)
                tail = row[-1]

                if self.difficulty == "easy":
                    gap_unseen = card - tail - 1
                else:
                    gap_unseen = sum(
                        1 for x in range(tail + 1, card) if x not in known_out
                    )

                # Expected number of opponents landing in (tail, card)
                p_card_in_gap = gap_unseen / unseen_pool
                expected_in_gap = opponents * min(1.0, p_card_in_gap * 2.4)
                slots_before_sixth = MAX_ROW_CARDS - row_len  # 0 if already 5 cards

                if slots_before_sixth == 0:
                    # Row already has 5 cards! Very high chance we eat unless someone slips in before us.
                    p_saved_by_earlier = min(0.75, expected_in_gap * 0.65)
                    risk = (1.0 - p_saved_by_earlier) * (row_bh + 2.5) + 1.5
                else:
                    projected_pos = row_len + expected_in_gap
                    if projected_pos >= MAX_ROW_CARDS:
                        overshoot = min(1.0, (projected_pos - MAX_ROW_CARDS + 1.0) * 0.55)
                        risk = overshoot * (row_bh + 4.0) + 0.3 * gap_unseen
                    else:
                        # Prefer tight gaps onto shorter rows!
                        risk = (
                            0.18 * gap_unseen
                            + 0.45 * row_len
                            + (0.12 * row_bh if row_len >= 4 else 0.0)
                        )
                    # Slight bonus for shedding high-bullhead cards safely
                    if projected_pos < MAX_ROW_CARDS - 0.6:
                        risk -= 0.15 * bullheads_for_card(card)

            risk += self._rng.uniform(0.0, jitter_scale)
            if risk < best_risk:
                best_risk = risk
                best_card = card

        return best_card

    # ------------------------------------------------------------------
    # Serialization & Summary (Strict Zero-Leak)
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        viewer = self._resolve_viewer(viewer_id)
        vid = viewer.id if viewer is not None else ""
        pending = self.pending_player_ids()

        players_view: list[dict[str, Any]] = []
        for p in self.players:
            players_view.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "bullheads": p.bullheads,
                    "round_bullheads": p.round_bullheads,
                    "hand_count": len(p.hand),
                    "has_picked": (p.id in self._pending_picks)
                    if self.phase == "pick"
                    else True,
                    "eaten_count": len(p.eaten_cards),
                    "last_played_card": (
                        card_dict(p.last_played_card)
                        if p.last_played_card is not None
                        else None
                    ),
                }
            )

        rows_view = [
            {
                "row_index": idx,
                "cards": [card_dict(c) for c in row],
                "length": len(row),
                "tail": row[-1],
                "bullheads": self._row_bullheads(idx),
                "danger": len(row) >= MAX_ROW_CARDS,
            }
            for idx, row in enumerate(self.rows)
        ]

        my_hand = [card_dict(c) for c in viewer.hand] if viewer is not None else []
        my_picked = (
            card_dict(self._pending_picks[vid])
            if (viewer is not None and self.phase == "pick" and vid in self._pending_picks)
            else None
        )

        pending_row_choice_view: dict[str, Any] | None = None
        if self.phase == "choose_row" and self._pending_row_choice is not None:
            cid, cnum = self._pending_row_choice
            pending_row_choice_view = {
                "player_id": cid,
                "player_name": self._player_map[cid].name,
                "card": card_dict(cnum),
            }

        can_act = (not self.finished) and (vid in pending)
        valid_actions: list[str] = []
        if can_act:
            valid_actions = ["play_card"] if self.phase == "pick" else ["choose_row"]

        return {
            "game_type": self.game_type,
            "game_kind": self.game_kind,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "round": self.round,
            "max_rounds": self.max_rounds,
            "target_bullheads": self.target_bullheads,
            "turn_in_round": self.turn_in_round,
            "total_turns_in_round": HAND_SIZE,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "current_turn_player_id": self.current_turn_player_id(),
            "pending_player_ids": pending,
            "pending_ai_ids": self.pending_ai_ids(),
            "viewer_id": vid,
            "can_act": can_act,
            "valid_actions": valid_actions,
            "players": players_view,
            "rows": rows_view,
            "my_hand": my_hand,
            "my_picked_card": my_picked,
            "picked_count": len(self._pending_picks) if self.phase == "pick" else len(self.players),
            "pending_row_choice": pending_row_choice_view,
            "last_reveal": list(self.last_reveal),
            "last_turn_steps": list(self.last_turn_steps),
            "round_history": list(self.round_history),
            "status_text": self.status_text,
            "events": [dict(ev) for ev in self.events[-PUBLIC_EVENT_LIMIT:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        ordered = sorted(self.players, key=lambda p: (p.bullheads, p.id))
        rankings: list[dict[str, Any]] = []
        last_score: int | None = None
        current_rank = 0
        for idx, p in enumerate(ordered, start=1):
            if p.bullheads != last_score:
                current_rank = idx
                last_score = p.bullheads
            rankings.append(
                {
                    "rank": current_rank,
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "bullheads": p.bullheads,
                    "score": -p.bullheads,
                    "eaten_count": len(p.eaten_cards),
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
