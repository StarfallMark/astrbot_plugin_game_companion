from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from .base import is_strict_int, normalize_difficulty, push_event

SevensSuit = Literal["S", "H", "C", "D"]
SevensPhase = Literal["playing", "finished"]

SUITS: tuple[SevensSuit, ...] = ("S", "H", "C", "D")
SUIT_SYMBOLS: dict[str, str] = {
    "S": "♠",
    "H": "♥",
    "C": "♣",
    "D": "♦",
}
SUIT_SORT_ORDER: dict[str, int] = {
    "S": 0,
    "H": 1,
    "C": 2,
    "D": 3,
}
RANK_LABELS: dict[int, str] = {
    1: "A",
    2: "2",
    3: "3",
    4: "4",
    5: "5",
    6: "6",
    7: "7",
    8: "8",
    9: "9",
    10: "10",
    11: "J",
    12: "Q",
    13: "K",
}

OPENING_CARD_ID = "7S"
CLEAN_SWEEP_BONUS = 10
MAX_EVENTS = 120


@dataclass(frozen=True, slots=True)
class SevensCard:
    """One immutable card in a standard 52-card Sevens (憋七/排七) deck."""

    id: str
    suit: SevensSuit
    rank: int  # 1 (A) .. 13 (K), also equals pip penalty value
    label: str

    @property
    def pip_value(self) -> int:
        return self.rank

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "suit": self.suit,
            "rank": self.rank,
            "pip_value": self.pip_value,
            "label": self.label,
            "rank_label": RANK_LABELS[self.rank],
            "color": "red" if self.suit in ("H", "D") else "black",
        }


def _card_sort_key(card: SevensCard) -> tuple[int, int]:
    return (SUIT_SORT_ORDER[card.suit], card.rank)


def sort_sevens_hand(cards: Sequence[SevensCard]) -> list[SevensCard]:
    return sorted(cards, key=_card_sort_key)


def build_sevens_deck() -> list[SevensCard]:
    """Build a fresh 52-card deck with A=1..K=13 pip values."""
    deck: list[SevensCard] = []
    for suit in SUITS:
        for rank in range(1, 14):
            rlabel = RANK_LABELS[rank]
            deck.append(
                SevensCard(
                    id=f"{rlabel}{suit}",
                    suit=suit,
                    rank=rank,
                    label=f"{SUIT_SYMBOLS[suit]}{rlabel}",
                )
            )
    return deck


@dataclass(slots=True)
class SevensPlayer:
    """One seated player in a 3- or 4-player Sevens (憋七/排七) match."""

    id: str
    name: str
    is_ai: bool
    seat: int
    hand: list[SevensCard] = field(default_factory=list)
    covered_cards: list[SevensCard] = field(default_factory=list)
    penalty_score: int = 0
    played_count: int = 0
    clean_sweep: bool = False
    clean_sweep_bonus: int = 0
    last_action: str = ""


def _parse_players(players: Sequence[Mapping[str, Any]]) -> list[SevensPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("憋七玩家列表无效")  # noqa: TRY004
    if not (3 <= len(players) <= 4):
        raise ValueError("憋七需要 3 到 4 名玩家")
    parsed: list[tuple[int, int, SevensPlayer]] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(players):
        if not isinstance(raw, Mapping):
            raise ValueError(f"第 {idx + 1} 位玩家配置无效")  # noqa: TRY004
        pid = str(raw.get("id") or raw.get("seat_id") or "").strip()
        if not pid:
            raise ValueError(f"第 {idx + 1} 位玩家缺少有效的 id")
        if pid in seen_ids:
            raise ValueError(f"玩家 id 重复：{pid}")
        seen_ids.add(pid)
        raw_seat = raw.get("seat", idx)
        if not is_strict_int(raw_seat) or raw_seat < 0:
            raise ValueError(f"玩家 {pid} 的 seat 必须为非负整数")
        name = str(raw.get("name") or f"玩家{idx + 1}").strip() or f"玩家{idx + 1}"
        is_ai = bool(raw.get("is_ai", False))
        parsed.append(
            (
                raw_seat,
                idx,
                SevensPlayer(id=pid, name=name, is_ai=is_ai, seat=raw_seat),
            )
        )
    parsed.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in parsed]


class SevensGame:
    """Authentic 3-4 player Sevens / Fan Tan (憋七 / 排七) engine for V20 Multi Contract."""

    GAME_TYPE: str = "sevens"
    GAME_KIND: str = "multi"
    TITLE_ZH: str = "憋七"
    MIN_PLAYERS: int = 3
    MAX_PLAYERS: int = 4
    DEFAULT_PLAYERS: int = 4
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        players: Sequence[Mapping[str, Any]],
        *,
        difficulty: str = "normal",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.difficulty: str = normalize_difficulty(difficulty)
        raw_mode = str(kwargs.get("mode") or "multi").strip().lower()
        if raw_mode != "multi":
            raise ValueError(f"憋七仅支持 multi 模式，不支持：{raw_mode}")
        self.mode: str = "multi"
        self._rng = random.Random(seed)

        self.players: list[SevensPlayer] = _parse_players(players)
        self._player_map: dict[str, SevensPlayer] = {p.id: p for p in self.players}
        self._index_by_id: dict[str, int] = {
            p.id: idx for idx, p in enumerate(self.players)
        }

        self.phase: SevensPhase = "playing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.clean_sweep_ids: list[str] = []
        self.move_count: int = 0
        self.is_first_move: bool = True
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []

        self.suit_ranges: dict[SevensSuit, tuple[int, int] | None] = {
            s: None for s in SUITS
        }
        self.board_cards: dict[SevensSuit, list[SevensCard]] = {
            s: [] for s in SUITS
        }
        self._current_index: int = 0

        self._deal_deck()

    def _deal_deck(self) -> None:
        deck = build_sevens_deck()
        self._rng.shuffle(deck)
        n = len(self.players)
        dealt: list[list[SevensCard]] = [[] for _ in range(n)]
        for i, card in enumerate(deck):
            dealt[i % n].append(card)
        for idx, player in enumerate(self.players):
            player.hand = sort_sevens_hand(dealt[idx])
            if any(c.id == OPENING_CARD_ID for c in player.hand):
                self._current_index = idx

        starter = self.players[self._current_index]
        self.status_text = (
            f"憋七开局（{n} 人局）！持有 ♠7 的 {starter.name} 首手必须打出 ♠7"
        )
        push_event(
            self.events,
            "deal",
            self.status_text,
            limit=MAX_EVENTS,
            starter_id=starter.id,
            starter_name=starter.name,
            player_count=n,
        )

    # ------------------------------------------------------------------
    # V20 Multi Contract Queries & Takeover
    # ------------------------------------------------------------------

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        return self.players[self._current_index].id

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        cur = self.players[self._current_index]
        return [cur.id] if cur.is_ai else []

    def takeover_player_as_ai(self, pid: str) -> bool:
        player = self._player_map.get(str(pid))
        if player is None or player.is_ai:
            return False
        player.is_ai = True
        push_event(
            self.events,
            "takeover",
            f"{player.name} 已由 AI 接管",
            actor=player.id,
            limit=MAX_EVENTS,
            player_id=player.id,
        )
        return True

    # ------------------------------------------------------------------
    # Legal Card Computation
    # ------------------------------------------------------------------

    def is_card_playable(self, card: SevensCard) -> bool:
        """Return True if ``card`` can legally be placed onto the Sevens board."""
        if self.is_first_move:
            return card.id == OPENING_CARD_ID
        rng = self.suit_ranges[card.suit]
        if rng is None:
            return card.rank == 7
        lo, hi = rng
        return card.rank == lo - 1 or card.rank == hi + 1

    def playable_cards_for(self, player: SevensPlayer) -> list[SevensCard]:
        """Return all cards in ``player.hand`` that can be legally played on board."""
        if self.finished or not player.hand:
            return []
        if player.id != self.current_turn_player_id():
            return []
        return [c for c in player.hand if self.is_card_playable(c)]

    def must_cover_for(self, player: SevensPlayer) -> bool:
        if self.finished or player.id != self.current_turn_player_id():
            return False
        return len(player.hand) > 0 and len(self.playable_cards_for(player)) == 0

    # ------------------------------------------------------------------
    # Authoritative Action Application
    # ------------------------------------------------------------------

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if self.finished:
            raise ValueError("对局已结束，无法继续操作")
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是字典对象")  # noqa: TRY004
        player = self._player_map.get(str(actor_id))
        if player is None:
            raise ValueError(f"未知玩家：{actor_id}")
        cur_id = self.current_turn_player_id()
        if player.id != cur_id:
            cur_name = self._player_map[cur_id].name if cur_id else ""
            raise ValueError(f"当前未轮到你操作（正在等待 {cur_name}）")

        action = str(payload.get("action") or "").strip().lower()
        if action in {"play", "play_card"}:
            return self._apply_play(player, payload)
        if action in {"cover", "bury", "fold"}:
            return self._apply_cover(player, payload)
        raise ValueError(f"憋七不支持操作：{action or '空'}")

    def _extract_card(
        self, player: SevensPlayer, payload: Mapping[str, Any]
    ) -> SevensCard:
        raw_cid = payload.get("card_id")
        if raw_cid is None and isinstance(payload.get("card_ids"), Sequence):
            seq = payload["card_ids"]
            if not isinstance(seq, (str, bytes)) and len(seq) == 1:
                raw_cid = seq[0]
        if not isinstance(raw_cid, str) or not raw_cid.strip():
            raise ValueError("请指定卡牌编号 card_id")
        cid = raw_cid.strip()
        card = next((c for c in player.hand if c.id == cid), None)
        if card is None:
            raise ValueError(f"手牌中不包含 {cid}")
        return card

    def _apply_play(
        self, player: SevensPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        card = self._extract_card(player, payload)
        playable = self.playable_cards_for(player)
        if not playable:
            raise ValueError("当前无可接龙的手牌，必须选择一张手牌扣牌（cover）")
        if not self.is_card_playable(card):
            if self.is_first_move:
                raise ValueError("开局第一手必须打出黑桃7（♠7）")
            raise ValueError(
                f"{card.label} 当前无法接龙（只能出各花色 7 或紧邻已出牌面的上下点数）"
            )

        # Place card onto board
        player.hand = [c for c in player.hand if c.id != card.id]
        player.played_count += 1
        self.is_first_move = False
        self.move_count += 1

        rng = self.suit_ranges[card.suit]
        if rng is None:
            self.suit_ranges[card.suit] = (card.rank, card.rank)
        else:
            lo, hi = rng
            self.suit_ranges[card.suit] = (min(lo, card.rank), max(hi, card.rank))
        self.board_cards[card.suit].append(card)
        self.board_cards[card.suit].sort(key=lambda c: c.rank)
        player.last_action = f"接龙打出 {card.label}"

        swept_now = False
        if len(player.hand) == 0 and len(player.covered_cards) == 0:
            player.clean_sweep = True
            player.clean_sweep_bonus = CLEAN_SWEEP_BONUS
            if player.id not in self.clean_sweep_ids:
                self.clean_sweep_ids.append(player.id)
            swept_now = True

        self._advance_or_finish(
            last_actor=player,
            action_desc=f"{player.name} 接龙打出 {card.label}"
            + ("（零扣牌清手！）" if swept_now else ""),
        )
        ev = push_event(
            self.events,
            "play",
            self.status_text,
            actor=player.id,
            limit=MAX_EVENTS,
            player_id=player.id,
            card=card.as_dict(),
            clean_sweep=swept_now,
            finished=self.finished,
        )
        return {
            "ok": True,
            "action": "play",
            "player_id": player.id,
            "card_id": card.id,
            "clean_sweep": swept_now,
            "finished": self.finished,
            "winner": self.winner,
            "next_player_id": self.current_turn_player_id(),
            "event": ev,
        }

    def _apply_cover(
        self, player: SevensPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        playable = self.playable_cards_for(player)
        if playable:
            raise ValueError("手中有可接龙的合法牌，不能扣牌")

        card = self._extract_card(player, payload)
        player.hand = [c for c in player.hand if c.id != card.id]
        player.covered_cards.append(card)
        player.penalty_score += card.pip_value
        self.move_count += 1
        # Keep face-down identity secret in public text!
        player.last_action = f"暗扣 1 张牌（累计扣 {len(player.covered_cards)} 张）"

        self._advance_or_finish(
            last_actor=player,
            action_desc=f"{player.name} 无牌可接，暗扣 1 张手牌",
        )
        # ZERO-LEAK: Never include covered card ID or pip value in public event!
        ev = push_event(
            self.events,
            "cover",
            self.status_text,
            actor=player.id,
            limit=MAX_EVENTS,
            player_id=player.id,
            covered_count=len(player.covered_cards),
            finished=self.finished,
        )
        return {
            "ok": True,
            "action": "cover",
            "player_id": player.id,
            "covered_count": len(player.covered_cards),
            "finished": self.finished,
            "winner": self.winner,
            "next_player_id": self.current_turn_player_id(),
            "event": ev,
        }

    def _advance_or_finish(
        self, *, last_actor: SevensPlayer, action_desc: str
    ) -> None:
        if all(len(p.hand) == 0 for p in self.players):
            self._finish_match()
            return

        # Find next player with at least 1 card remaining (handles 3P 18/17/17 cleanly)
        n = len(self.players)
        for step in range(1, n + 1):
            nxt_idx = (self._current_index + step) % n
            if len(self.players[nxt_idx].hand) > 0:
                self._current_index = nxt_idx
                break

        upcoming = self.players[self._current_index]
        need_cov = self.must_cover_for(upcoming)
        hint = "（无牌可接，必须扣牌）" if need_cov else ""
        self.status_text = f"{action_desc}，轮到 {upcoming.name}{hint}"

    def _finish_match(self) -> None:
        self.finished = True
        self.phase = "finished"
        min_penalty = min(p.penalty_score for p in self.players)
        winners = [p for p in self.players if p.penalty_score == min_penalty]
        self.winner_ids = [p.id for p in winners]
        self.winner = self.winner_ids[0] if len(self.winner_ids) == 1 else "draw"

        win_names = "、".join(p.name for p in winners)
        sweep_note = (
            "（零扣牌完胜！）" if min_penalty == 0 else f"（罚分 {min_penalty}）"
        )
        self.status_text = f"憋七结束！{win_names} 以最低罚分胜出{sweep_note}"
        push_event(
            self.events,
            "game_over",
            self.status_text,
            limit=MAX_EVENTS,
            winner=self.winner,
            winner_ids=list(self.winner_ids),
            penalties={p.id: p.penalty_score for p in self.players},
            clean_sweep_ids=list(self.clean_sweep_ids),
        )

    # ------------------------------------------------------------------
    # Smart 0-Token AI (Strategic Holding / Blocking + Low-Pip Covering)
    # ------------------------------------------------------------------

    def ai_step(self, ai_id: str | None = None) -> dict[str, Any] | None:
        if self.finished:
            return None
        pending = self.pending_ai_ids()
        if not pending:
            return None
        target_id = pending[0] if ai_id is None else str(ai_id)
        if target_id not in pending:
            return None

        player = self._player_map[target_id]
        playable = self.playable_cards_for(player)
        if playable:
            chosen = self._ai_choose_play(player, playable)
            return self.apply_action(
                player.id, {"action": "play", "card_id": chosen.id}
            )
        chosen_cover = self._ai_choose_cover(player)
        return self.apply_action(
            player.id, {"action": "cover", "card_id": chosen_cover.id}
        )

    def _ai_choose_play(
        self, player: SevensPlayer, playable: list[SevensCard]
    ) -> SevensCard:
        if len(playable) == 1:
            return playable[0]
        if self.difficulty == "easy":
            # Mild heuristic: prefer higher pip cards with slight randomness
            return max(
                playable,
                key=lambda c: c.pip_value + self._rng.uniform(-4.0, 4.0),
            )

        def _play_value(card: SevensCard) -> float:
            same_suit = [c for c in player.hand if c.suit == card.suit and c.id != card.id]
            score = 0.0

            if card.rank == 7:
                # Opening a 7 unlocks BOTH sides for opponents; only rush if we hold
                # high/extreme cards in this suit that need unlocking!
                high_side = [c for c in same_suit if c.rank > 7]
                low_side = [c for c in same_suit if c.rank < 7]
                own_high_pips = sum(c.pip_value for c in high_side)
                own_low_pips = sum(c.pip_value for c in low_side)
                if not same_suit:
                    # Pure 7 stopper — hold it to choke opponents!
                    score -= 36.0
                else:
                    score += own_high_pips * 1.4 + own_low_pips * 0.5 - 12.0
                    # Having 6 or 8 keeps control even after playing 7
                    if any(c.rank == 8 for c in high_side):
                        score += 6.0
                    if any(c.rank == 6 for c in low_side):
                        score += 4.0
            elif card.rank > 7:
                # High branch (8..K): unlocking our own bigger cards (10, J, Q, K) is huge!
                beyond = [c for c in same_suit if c.rank > card.rank]
                if card.rank == 13:
                    # K is a dead end — unlocks nothing for opponents, shed high pip safely!
                    score += 34.0
                elif beyond:
                    max_beyond = max(c.rank for c in beyond)
                    score += (
                        sum(c.pip_value for c in beyond) * 1.35
                        + (max_beyond - card.rank) * 1.2
                        + card.pip_value * 0.6
                    )
                    if any(c.rank == card.rank + 1 for c in beyond):
                        score += 8.0
                else:
                    # Stopper! Holding 8/9/10 when we have NO higher cards blocks opponents' J/Q/K!
                    remaining_above = 13 - card.rank
                    score -= remaining_above * 5.5
                    # Slightly prefer shedding higher pip if forced to choose among stoppers
                    score += card.pip_value * 0.35
            else:
                # Low branch (A..6)
                beyond = [c for c in same_suit if c.rank < card.rank]
                if card.rank == 1:
                    # Ace is a dead end — unlocks nothing for opponents!
                    score += 24.0
                elif beyond:
                    score += sum(c.pip_value for c in beyond) * 0.9 + card.pip_value * 0.4
                    if any(c.rank == card.rank - 1 for c in beyond):
                        score += 6.0
                else:
                    # Stopper on low branch — hold 6/5/4 to choke opponents!
                    remaining_below = card.rank - 1
                    score -= remaining_below * 4.0

            if self.difficulty == "normal":
                score += self._rng.uniform(-2.5, 2.5)
            return score

        return max(playable, key=_play_value)

    def _ai_choose_cover(self, player: SevensPlayer) -> SevensCard:
        hand = player.hand
        if len(hand) == 1:
            return hand[0]
        if self.difficulty == "easy":
            ranked = sorted(
                hand,
                key=lambda c: c.pip_value + self._rng.uniform(0.0, 3.0),
            )
            return ranked[0]

        my_covered_by_suit: dict[SevensSuit, set[int]] = {s: set() for s in SUITS}
        for c in player.covered_cards:
            my_covered_by_suit[c.suit].add(c.rank)

        def _cover_cost(card: SevensCard) -> float:
            # Lower cost = better card to bury face-down
            cost = float(card.pip_value) * 2.0

            # Check if this card is ALREADY permanently dead because we already covered
            # a card strictly between 7 and this card in the same suit!
            already_dead = False
            cov_ranks = my_covered_by_suit[card.suit]
            if (
                card.rank > 7
                and any(7 <= r < card.rank for r in cov_ranks)
            ) or (
                card.rank < 7
                and any(card.rank < r <= 7 for r in cov_ranks)
            ):
                already_dead = True
            if already_dead:
                # Slightly prefer getting dead low/medium cards out of the way
                cost -= 3.5

            # Huge penalty if covering this card permanently strands OUR OWN cards beyond it!
            same_suit = [
                c for c in hand if c.suit == card.suit and c.id != card.id
            ]
            if card.rank == 7:
                stranded = same_suit
            elif card.rank > 7:
                stranded = [c for c in same_suit if c.rank > card.rank]
            else:
                stranded = [c for c in same_suit if c.rank < card.rank]
            cost += sum(c.pip_value for c in stranded) * 1.8

            # Small bonus if covering this card ALSO blocks many unplayed opponent cards
            rng = self.suit_ranges[card.suit]
            if card.rank > 7 and (rng is None or rng[1] < card.rank):
                opp_blocked = (13 - card.rank) - len(stranded)
                if opp_blocked > 0:
                    cost -= opp_blocked * 0.45
            elif card.rank < 7 and (rng is None or rng[0] > card.rank):
                opp_blocked = (card.rank - 1) - len(stranded)
                if opp_blocked > 0:
                    cost -= opp_blocked * 0.25

            if self.difficulty == "normal":
                cost += self._rng.uniform(-1.2, 1.2)
            return cost

        return min(hand, key=_cover_cost)

    # ------------------------------------------------------------------
    # Zero-Leak Serialization & Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        viewer = self._player_map.get(str(viewer_id)) if viewer_id else None
        cur_id = self.current_turn_player_id()
        can_act = bool(
            not self.finished and viewer is not None and viewer.id == cur_id
        )

        if can_act and viewer is not None:
            playable = self.playable_cards_for(viewer)
            legal_ids = [c.id for c in playable]
            must_cover = len(playable) == 0
            coverable_ids = [c.id for c in viewer.hand] if must_cover else []
        else:
            legal_ids = []
            must_cover = False
            coverable_ids = []

        players_view: list[dict[str, Any]] = []
        for p in self.players:
            reveal_private = self.finished or (
                viewer is not None and viewer.id == p.id
            )
            players_view.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "seat": p.seat,
                    "is_current": (not self.finished and p.id == cur_id),
                    "hand_count": len(p.hand),
                    "played_count": p.played_count,
                    "covered_count": len(p.covered_cards),
                    "penalty_score": p.penalty_score if reveal_private else None,
                    "covered_cards": (
                        [c.as_dict() for c in p.covered_cards]
                        if reveal_private
                        else []
                    ),
                    "clean_sweep": p.clean_sweep,
                    "clean_sweep_bonus": p.clean_sweep_bonus,
                    "last_action": p.last_action,
                }
            )

        board_view: dict[str, Any] = {}
        for suit in SUITS:
            rng = self.suit_ranges[suit]
            board_view[suit] = {
                "suit": suit,
                "symbol": SUIT_SYMBOLS[suit],
                "min_rank": rng[0] if rng is not None else None,
                "max_rank": rng[1] if rng is not None else None,
                "cards": [c.as_dict() for c in self.board_cards[suit]],
                "next_low": (
                    rng[0] - 1 if (rng is not None and rng[0] > 1) else None
                ),
                "next_high": (
                    rng[1] + 1 if (rng is not None and rng[1] < 13) else None
                ),
            }

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "title_zh": self.TITLE_ZH,
            "difficulty": self.difficulty,
            "mode": self.mode,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "is_first_move": self.is_first_move,
            "status_text": self.status_text,
            "viewer_id": viewer.id if viewer is not None else "",
            "current_turn_player_id": cur_id,
            "pending_ai_ids": self.pending_ai_ids(),
            "can_act": can_act,
            "must_cover": must_cover,
            "legal_card_ids": legal_ids,
            "coverable_card_ids": coverable_ids,
            "players": players_view,
            "board": board_view,
            "my_hand": (
                [c.as_dict() for c in viewer.hand] if viewer is not None else []
            ),
            "my_covered_cards": (
                [c.as_dict() for c in viewer.covered_cards]
                if viewer is not None
                else []
            ),
            "my_penalty_score": (
                viewer.penalty_score if viewer is not None else None
            ),
            "clean_sweep_ids": list(self.clean_sweep_ids),
            "events": [dict(ev) for ev in self.events[-30:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        ranked = sorted(self.players, key=lambda p: p.penalty_score)
        penalties = {p.id: p.penalty_score for p in self.players}
        score_text = " | ".join(
            f"{p.name}: 罚分{p.penalty_score}（扣{len(p.covered_cards)}张）"
            for p in ranked
        )
        highlights: list[str] = []
        if self.winner_ids:
            win_names = "、".join(
                self._player_map[wid].name for wid in self.winner_ids
            )
            highlights.append(
                f"胜者：{win_names}（最低罚分 {ranked[0].penalty_score}）"
            )
        if self.clean_sweep_ids:
            sweep_names = "、".join(
                self._player_map[pid].name for pid in self.clean_sweep_ids
            )
            highlights.append(
                f"零扣牌清手奖励（+{CLEAN_SWEEP_BONUS}）：{sweep_names}"
            )
        total_covered = sum(len(p.covered_cards) for p in self.players)
        total_played = sum(len(self.board_cards[s]) for s in SUITS)
        highlights.append(f"桌面接龙 {total_played} 张 · 全场暗扣 {total_covered} 张")
        return {
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "score_text": score_text,
            "scores": penalties,
            "clean_sweep_ids": list(self.clean_sweep_ids),
            "highlights": highlights,
            "move_count": self.move_count,
        }
