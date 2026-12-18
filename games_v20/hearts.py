from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from .base import is_strict_int, normalize_difficulty, push_event

HeartsSuit = Literal["C", "D", "S", "H"]
HeartsPhase = Literal["passing", "playing", "finished"]
PassDirection = Literal["left", "right", "across", "hold"]

SUITS: tuple[HeartsSuit, ...] = ("C", "D", "S", "H")
SUIT_SYMBOLS: dict[str, str] = {
    "C": "♣",
    "D": "♦",
    "S": "♠",
    "H": "♥",
}
SUIT_SORT_ORDER: dict[str, int] = {
    "C": 0,
    "D": 1,
    "S": 2,
    "H": 3,
}
RANK_LABELS: dict[int, str] = {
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
    14: "A",
}

PASS_DIRECTIONS: tuple[PassDirection, ...] = ("left", "right", "across", "hold")
PASS_DIRECTION_LABELS: dict[PassDirection, str] = {
    "left": "向左传 3 张",
    "right": "向右传 3 张",
    "across": "向对家传 3 张",
    "hold": "本局不传牌",
}
PASS_OFFSETS: dict[PassDirection, int] = {
    "left": 1,
    "right": -1,
    "across": 2,
    "hold": 0,
}

OPENING_CARD_ID = "2C"
QUEEN_OF_SPADES_ID = "QS"
MOON_SCORE = 26
DEFAULT_TARGET_SCORE = 50
MIN_TARGET_SCORE = 26
MAX_TARGET_SCORE = 500
MAX_EVENTS = 120


@dataclass(frozen=True, slots=True)
class HeartsCard:
    """One immutable card in a standard 52-card Hearts deck."""

    id: str
    suit: HeartsSuit
    rank: int
    label: str
    points: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "suit": self.suit,
            "rank": self.rank,
            "label": self.label,
            "rank_label": RANK_LABELS[self.rank],
            "points": self.points,
            "color": "red" if self.suit in ("H", "D") else "black",
        }


def _card_sort_key(card: HeartsCard) -> tuple[int, int]:
    return (SUIT_SORT_ORDER[card.suit], card.rank)


def sort_hearts_hand(cards: Sequence[HeartsCard]) -> list[HeartsCard]:
    return sorted(cards, key=_card_sort_key)


def build_hearts_deck() -> list[HeartsCard]:
    """Build a fresh standard 52-card deck with Hearts=1pt and ♠Q=13pts."""
    deck: list[HeartsCard] = []
    for suit in SUITS:
        for rank in range(2, 15):
            rlabel = RANK_LABELS[rank]
            cid = f"{rlabel}{suit}"
            pts = 1 if suit == "H" else (13 if cid == QUEEN_OF_SPADES_ID else 0)
            deck.append(
                HeartsCard(
                    id=cid,
                    suit=suit,
                    rank=rank,
                    label=f"{SUIT_SYMBOLS[suit]}{rlabel}",
                    points=pts,
                )
            )
    return deck


@dataclass(slots=True)
class HeartsPlayer:
    """One seated player in a 4-player Hearts match."""

    id: str
    name: str
    is_ai: bool
    seat: int
    hand: list[HeartsCard] = field(default_factory=list)
    round_points: int = 0
    total_score: int = 0
    tricks_won: int = 0
    moons_shot: int = 0
    penalty_cards: list[HeartsCard] = field(default_factory=list)
    last_action: str = ""


def _parse_players(players: Sequence[Mapping[str, Any]]) -> list[HeartsPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("红心大战玩家列表无效")  # noqa: TRY004
    if len(players) != 4:
        raise ValueError("红心大战需要恰好 4 名玩家")
    parsed: list[tuple[int, int, HeartsPlayer]] = []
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
                HeartsPlayer(id=pid, name=name, is_ai=is_ai, seat=raw_seat),
            )
        )
    parsed.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in parsed]


class HeartsGame:
    """Authentic 4-player 52-card Hearts (红心大战) engine for V20 Multi Contract."""

    GAME_TYPE: str = "hearts"
    GAME_KIND: str = "multi"
    TITLE_ZH: str = "红心大战"
    MIN_PLAYERS: int = 4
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
        target_score: int = DEFAULT_TARGET_SCORE,
        **kwargs: Any,
    ) -> None:
        self.difficulty: str = normalize_difficulty(difficulty)
        raw_mode = str(kwargs.get("mode") or "multi").strip().lower()
        if raw_mode != "multi":
            raise ValueError(f"红心大战仅支持 multi 模式，不支持：{raw_mode}")
        self.mode: str = "multi"

        if not is_strict_int(target_score) or not (
            MIN_TARGET_SCORE <= target_score <= MAX_TARGET_SCORE
        ):
            raise ValueError(
                f"目标结束分 target_score 必须为 {MIN_TARGET_SCORE}..{MAX_TARGET_SCORE} 之间的整数"
            )
        self.target_score: int = int(target_score)
        self._rng = random.Random(seed)

        self.players: list[HeartsPlayer] = _parse_players(players)
        self._player_map: dict[str, HeartsPlayer] = {p.id: p for p in self.players}
        self._index_by_id: dict[str, int] = {
            p.id: idx for idx, p in enumerate(self.players)
        }

        self.phase: HeartsPhase = "passing"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.round_number: int = 0
        self.trick_number: int = 1
        self.pass_direction: PassDirection = "left"
        self.hearts_broken: bool = False
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []
        self.round_history: list[dict[str, Any]] = []

        self._current_index: int = 0
        self._current_trick: list[tuple[str, HeartsCard]] = []
        self._last_trick: dict[str, Any] | None = None
        self._played_card_ids: set[str] = set()
        self._pass_choices: dict[str, list[HeartsCard]] = {}
        self._received_card_ids: dict[str, list[str]] = {
            p.id: [] for p in self.players
        }

        self._start_new_round()

    # ------------------------------------------------------------------
    # Round Lifecycle
    # ------------------------------------------------------------------

    def _start_new_round(self) -> None:
        self.round_number += 1
        self.pass_direction = PASS_DIRECTIONS[(self.round_number - 1) % 4]
        self.trick_number = 1
        self.hearts_broken = False
        self._current_trick = []
        self._last_trick = None
        self._played_card_ids = set()
        self._pass_choices = {}
        self._received_card_ids = {p.id: [] for p in self.players}

        deck = build_hearts_deck()
        self._rng.shuffle(deck)
        for idx, player in enumerate(self.players):
            player.hand = sort_hearts_hand(deck[idx * 13 : (idx + 1) * 13])
            player.round_points = 0
            player.tricks_won = 0
            player.penalty_cards = []
            player.last_action = ""

        if self.pass_direction == "hold":
            self._enter_playing_phase()
            self.status_text = (
                f"第 {self.round_number} 局开始（本局不传牌），"
                f"由持有 ♣2 的 {self.players[self._current_index].name} 首攻！"
            )
            push_event(
                self.events,
                "round_start",
                self.status_text,
                limit=MAX_EVENTS,
                round_number=self.round_number,
                pass_direction=self.pass_direction,
            )
        else:
            self.phase = "passing"
            dir_label = PASS_DIRECTION_LABELS[self.pass_direction]
            self.status_text = (
                f"第 {self.round_number} 局传牌阶段（{dir_label}）："
                "请所有玩家同时选择 3 张牌传出"
            )
            push_event(
                self.events,
                "round_start",
                self.status_text,
                limit=MAX_EVENTS,
                round_number=self.round_number,
                pass_direction=self.pass_direction,
            )

    def _enter_playing_phase(self) -> None:
        self.phase = "playing"
        self.trick_number = 1
        self.hearts_broken = False
        self._current_trick = []
        for idx, player in enumerate(self.players):
            if any(c.id == OPENING_CARD_ID for c in player.hand):
                self._current_index = idx
                break

    # ------------------------------------------------------------------
    # V20 Multi Contract Queries & Takeover
    # ------------------------------------------------------------------

    def current_turn_player_id(self) -> str | None:
        if self.finished or self.phase != "playing":
            return None
        return self.players[self._current_index].id

    def pending_ai_ids(self) -> list[str]:
        if self.finished:
            return []
        if self.phase == "passing":
            return [
                p.id
                for p in self.players
                if p.is_ai and p.id not in self._pass_choices
            ]
        if self.phase == "playing":
            cur = self.players[self._current_index]
            return [cur.id] if cur.is_ai else []
        return []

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

    def legal_cards_for(self, player: HeartsPlayer) -> list[HeartsCard]:
        """Return all legally playable cards for ``player`` in the current state."""
        if self.finished or not player.hand:
            return []
        if self.phase == "passing":
            return [] if player.id in self._pass_choices else list(player.hand)
        if self.phase != "playing" or player.id != self.current_turn_player_id():
            return []

        hand = player.hand
        # Leading a trick
        if not self._current_trick:
            if self.trick_number == 1:
                club2 = [c for c in hand if c.id == OPENING_CARD_ID]
                if club2:
                    return club2
            if self.hearts_broken:
                return list(hand)
            non_hearts = [c for c in hand if c.suit != "H"]
            return non_hearts if non_hearts else list(hand)

        # Following a trick
        lead_suit = self._current_trick[0][1].suit
        same_suit = [c for c in hand if c.suit == lead_suit]
        if same_suit:
            return same_suit

        # Void in lead suit
        if self.trick_number == 1:
            non_penalty = [c for c in hand if c.points == 0]
            return non_penalty if non_penalty else list(hand)

        return list(hand)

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

        action = str(payload.get("action") or "").strip().lower()
        if self.phase == "passing":
            if action in {"pass_cards", "pass"}:
                return self._apply_pass_cards(player, payload)
            raise ValueError("当前处于传牌阶段，请使用 pass_cards 选择 3 张牌传出")

        if self.phase == "playing":
            if action in {"play", "play_card"}:
                return self._apply_play_card(player, payload)
            raise ValueError("当前处于出牌阶段，请使用 play 打出一张手牌")

        raise ValueError(f"红心大战不支持操作：{action or '空'}")

    def _apply_pass_cards(
        self, player: HeartsPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if player.id in self._pass_choices:
            raise ValueError("你已提交本局的 3 张传牌，请等待其他玩家")

        raw_ids = (
            payload.get("card_ids")
            if "card_ids" in payload
            else payload.get("cards")
        )
        if (
            not isinstance(raw_ids, Sequence)
            or isinstance(raw_ids, (str, bytes))
            or len(raw_ids) != 3
        ):
            raise ValueError("传牌阶段必须恰好选择 3 张手牌")

        seen: set[str] = set()
        chosen: list[HeartsCard] = []
        hand_by_id = {c.id: c for c in player.hand}
        for item in raw_ids:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("卡牌编号格式无效")
            cid = item.strip()
            if cid in seen:
                raise ValueError(f"重复选择了同一张牌：{cid}")
            seen.add(cid)
            card = hand_by_id.get(cid)
            if card is None:
                raise ValueError(f"手牌中不包含 {cid}")
            chosen.append(card)

        self._pass_choices[player.id] = chosen
        self.move_count += 1
        player.last_action = "已选定 3 张传牌"

        # Wait until all 4 players have submitted
        if len(self._pass_choices) < 4:
            waiting_names = [
                p.name for p in self.players if p.id not in self._pass_choices
            ]
            self.status_text = (
                f"{player.name} 已锁定传牌，等待 {'、'.join(waiting_names)} 选择"
            )
            ev = push_event(
                self.events,
                "pass_submitted",
                f"{player.name} 已选定 3 张传牌",
                actor=player.id,
                limit=MAX_EVENTS,
                player_id=player.id,
                submitted_count=len(self._pass_choices),
            )
            return {
                "ok": True,
                "action": "pass_cards",
                "player_id": player.id,
                "pass_completed": False,
                "submitted_count": len(self._pass_choices),
                "event": ev,
            }

        # Execute simultaneous 3-card exchange!
        offset = PASS_OFFSETS[self.pass_direction]
        incoming: dict[str, list[HeartsCard]] = {p.id: [] for p in self.players}
        for idx, sender in enumerate(self.players):
            recipient = self.players[(idx + offset) % 4]
            sent_cards = self._pass_choices[sender.id]
            sent_ids = {c.id for c in sent_cards}
            sender.hand = [c for c in sender.hand if c.id not in sent_ids]
            incoming[recipient.id] = list(sent_cards)

        for p in self.players:
            p.hand = sort_hearts_hand(p.hand + incoming[p.id])
            self._received_card_ids[p.id] = [c.id for c in incoming[p.id]]
            p.last_action = "完成传牌"

        self._pass_choices = {}
        self._enter_playing_phase()
        starter = self.players[self._current_index]
        dir_label = PASS_DIRECTION_LABELS[self.pass_direction]
        self.status_text = (
            f"传牌完成（{dir_label}）！持有 ♣2 的 {starter.name} 首攻第 1 墩"
        )
        ev = push_event(
            self.events,
            "pass_resolved",
            self.status_text,
            limit=MAX_EVENTS,
            round_number=self.round_number,
            pass_direction=self.pass_direction,
            starter_id=starter.id,
        )
        return {
            "ok": True,
            "action": "pass_cards",
            "player_id": player.id,
            "pass_completed": True,
            "next_player_id": starter.id,
            "event": ev,
        }

    def _apply_play_card(
        self, player: HeartsPlayer, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        cur_id = self.current_turn_player_id()
        if player.id != cur_id:
            cur_name = self._player_map[cur_id].name if cur_id else ""
            raise ValueError(f"当前未轮到你出牌（正在等待 {cur_name}）")

        raw_cid = payload.get("card_id")
        if raw_cid is None and isinstance(payload.get("card_ids"), Sequence):
            seq = payload["card_ids"]
            if not isinstance(seq, (str, bytes)) and len(seq) == 1:
                raw_cid = seq[0]
        if not isinstance(raw_cid, str) or not raw_cid.strip():
            raise ValueError("请指定要打出的卡牌编号 card_id")
        cid = raw_cid.strip()

        card = next((c for c in player.hand if c.id == cid), None)
        if card is None:
            raise ValueError(f"手牌中不包含 {cid}")

        legal = self.legal_cards_for(player)
        legal_ids = {c.id for c in legal}
        if cid not in legal_ids:
            if not self._current_trick:
                if self.trick_number == 1:
                    raise ValueError("第 1 墩首攻必须打出梅花2（♣2）")
                raise ValueError("红心尚未破冰，不能以红心领出（除非手中只剩红心）")
            lead_suit = self._current_trick[0][1].suit
            if any(c.suit == lead_suit for c in player.hand):
                raise ValueError(
                    f"必须跟出首攻花色 {SUIT_SYMBOLS[lead_suit]}"
                )
            raise ValueError("第 1 墩不能打出红心或黑桃Q（除非手中全是罚分牌）")

        # Commit card play
        player.hand = [c for c in player.hand if c.id != cid]
        self._current_trick.append((player.id, card))
        self._played_card_ids.add(card.id)
        self.move_count += 1
        player.last_action = f"打出 {card.label}"

        just_broke_hearts = False
        if card.suit == "H" and not self.hearts_broken:
            self.hearts_broken = True
            just_broke_hearts = True

        # Trick still in progress
        if len(self._current_trick) < 4:
            self._current_index = (self._current_index + 1) % 4
            upcoming = self.players[self._current_index]
            broken_note = "（红心破冰！）" if just_broke_hearts else ""
            self.status_text = (
                f"{player.name} 打出 {card.label}{broken_note}，轮到 {upcoming.name}"
            )
            ev = push_event(
                self.events,
                "play",
                self.status_text,
                actor=player.id,
                limit=MAX_EVENTS,
                player_id=player.id,
                card=card.as_dict(),
                trick_number=self.trick_number,
                hearts_broken=self.hearts_broken,
                next_player_id=upcoming.id,
            )
            return {
                "ok": True,
                "action": "play",
                "player_id": player.id,
                "card_id": card.id,
                "trick_completed": False,
                "hearts_broken": self.hearts_broken,
                "next_player_id": upcoming.id,
                "finished": False,
                "event": ev,
            }

        # Complete trick (4 cards played)
        lead_suit = self._current_trick[0][1].suit
        win_pid, win_card = max(
            (entry for entry in self._current_trick if entry[1].suit == lead_suit),
            key=lambda entry: entry[1].rank,
        )
        trick_winner = self._player_map[win_pid]
        trick_pts = sum(c.points for _, c in self._current_trick)
        penalty_in_trick = [c for _, c in self._current_trick if c.points > 0]
        trick_winner.round_points += trick_pts
        trick_winner.tricks_won += 1
        trick_winner.penalty_cards.extend(penalty_in_trick)

        self._last_trick = {
            "round_number": self.round_number,
            "trick_number": self.trick_number,
            "lead_suit": lead_suit,
            "winner_id": trick_winner.id,
            "winner_name": trick_winner.name,
            "winning_card": win_card.as_dict(),
            "points": trick_pts,
            "cards": [
                {
                    "player_id": pid,
                    "player_name": self._player_map[pid].name,
                    "card": c.as_dict(),
                }
                for pid, c in self._current_trick
            ],
        }
        self._current_trick = []
        completed_trick_no = self.trick_number

        pts_note = f"（收走 {trick_pts} 罚分）" if trick_pts > 0 else "（安全收墩）"
        trick_text = (
            f"第 {completed_trick_no} 墩结束：{trick_winner.name} 以 {win_card.label} 赢墩{pts_note}"
        )
        ev = push_event(
            self.events,
            "trick_won",
            trick_text,
            actor=trick_winner.id,
            limit=MAX_EVENTS,
            round_number=self.round_number,
            trick_number=completed_trick_no,
            winner_id=trick_winner.id,
            points=trick_pts,
            hearts_broken=self.hearts_broken,
        )

        round_summary: dict[str, Any] | None = None
        if self.trick_number < 13:
            self.trick_number += 1
            self._current_index = self._index_by_id[trick_winner.id]
            self.status_text = f"{trick_text}，由 {trick_winner.name} 领出第 {self.trick_number} 墩"
        else:
            round_summary = self._score_round()

        return {
            "ok": True,
            "action": "play",
            "player_id": player.id,
            "card_id": card.id,
            "trick_completed": True,
            "trick_winner_id": trick_winner.id,
            "trick_points": trick_pts,
            "round_completed": round_summary is not None,
            "round_summary": round_summary,
            "finished": self.finished,
            "winner": self.winner,
            "event": ev,
        }

    def _score_round(self) -> dict[str, Any]:
        shooter = next(
            (p for p in self.players if p.round_points == MOON_SCORE), None
        )
        round_deltas: dict[str, int] = {}
        if shooter is not None:
            shooter.moons_shot += 1
            for p in self.players:
                delta = 0 if p.id == shooter.id else MOON_SCORE
                p.total_score += delta
                round_deltas[p.id] = delta
            score_msg = (
                f"第 {self.round_number} 局结算：{shooter.name} 达成【全收 26 分（Shoot the Moon）】！"
                f"{shooter.name} 得 0 分，其余三人各罚 +26 分！"
            )
        else:
            for p in self.players:
                delta = p.round_points
                p.total_score += delta
                round_deltas[p.id] = delta
            parts = "、".join(
                f"{p.name} +{round_deltas[p.id]}（总 {p.total_score}）"
                for p in self.players
            )
            score_msg = f"第 {self.round_number} 局结算：{parts}"

        summary = {
            "round_number": self.round_number,
            "pass_direction": self.pass_direction,
            "moon_shooter_id": shooter.id if shooter is not None else None,
            "moon_shooter_name": shooter.name if shooter is not None else None,
            "round_deltas": round_deltas,
            "total_scores": {p.id: p.total_score for p in self.players},
        }
        self.round_history.append(summary)
        push_event(
            self.events,
            "round_score",
            score_msg,
            limit=MAX_EVENTS,
            **summary,
        )

        if any(p.total_score >= self.target_score for p in self.players):
            self.finished = True
            self.phase = "finished"
            min_score = min(p.total_score for p in self.players)
            winners = [p for p in self.players if p.total_score == min_score]
            self.winner_ids = [p.id for p in winners]
            self.winner = (
                self.winner_ids[0] if len(self.winner_ids) == 1 else "draw"
            )
            win_names = "、".join(p.name for p in winners)
            self.status_text = (
                f"红心大战结束！{win_names} 以最低分 {min_score} 分胜出！"
            )
            push_event(
                self.events,
                "game_over",
                self.status_text,
                limit=MAX_EVENTS,
                winner=self.winner,
                winner_ids=list(self.winner_ids),
                scores={p.id: p.total_score for p in self.players},
            )
            return summary

        self._start_new_round()
        return summary

    # ------------------------------------------------------------------
    # Smart 0-Token AI (Void Creation, Queen Dodging, Moon Defense)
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
        if self.phase == "passing":
            chosen = self._ai_choose_pass_cards(player)
            return self.apply_action(
                player.id,
                {"action": "pass_cards", "card_ids": [c.id for c in chosen]},
            )

        card = self._ai_choose_play_card(player)
        return self.apply_action(player.id, {"action": "play", "card_id": card.id})

    def _ai_choose_pass_cards(self, player: HeartsPlayer) -> list[HeartsCard]:
        hand = list(player.hand)
        if self.difficulty == "easy":
            ranked = sorted(
                hand,
                key=lambda c: (
                    c.points * 3 + c.rank + self._rng.uniform(-2.0, 2.0)
                ),
                reverse=True,
            )
            return ranked[:3]

        suit_counts: dict[str, int] = {s: 0 for s in SUITS}
        for c in hand:
            suit_counts[c.suit] += 1
        low_spades = sum(1 for c in hand if c.suit == "S" and c.rank < 12)

        def _danger(card: HeartsCard) -> float:
            score = float(card.rank)
            if card.id == QUEEN_OF_SPADES_ID:
                score += 60.0 if low_spades < 4 else 18.0
            elif card.suit == "S" and card.rank in (13, 14):
                score += 48.0 if low_spades < 3 else 24.0
            elif card.suit == "H":
                score += 18.0 + (card.rank - 2) * 2.2
            else:
                # Encourage voiding short non-heart suits (Clubs/Diamonds with <= 3 cards)
                cnt = suit_counts[card.suit]
                if cnt == 1:
                    score += 16.0 if card.id != OPENING_CARD_ID else 4.0
                elif cnt == 2:
                    score += 12.0
                elif cnt == 3 and card.rank >= 9:
                    score += 8.0
                if card.id == OPENING_CARD_ID:
                    score -= 6.0
            if self.difficulty == "normal":
                score += self._rng.uniform(-2.0, 2.0)
            return score

        # On hard difficulty, test voiding a 2- or 3-card minor suit explicitly
        if self.difficulty == "hard":
            ranked = sorted(hand, key=_danger, reverse=True)
            # Always dump ♠Q / ♠A / ♠K first if lightly guarded
            urgent = [
                c
                for c in ranked
                if (c.id == QUEEN_OF_SPADES_ID and low_spades < 4)
                or (c.suit == "S" and c.rank >= 13 and low_spades < 3)
            ]
            chosen: list[HeartsCard] = list(urgent[:3])
            # Try to complete a void in a short Club or Diamond suit
            rem_slots = 3 - len(chosen)
            if rem_slots > 0:
                short_suits = sorted(
                    (
                        s
                        for s in ("C", "D")
                        if 0 < suit_counts[s] <= rem_slots
                    ),
                    key=lambda s: (
                        suit_counts[s],
                        -sum(c.rank for c in hand if c.suit == s),
                    ),
                )
                for s in short_suits:
                    s_cards = [c for c in hand if c.suit == s and c not in chosen]
                    if len(s_cards) <= 3 - len(chosen):
                        chosen.extend(s_cards)
            for c in ranked:
                if len(chosen) >= 3:
                    break
                if c not in chosen:
                    chosen.append(c)
            return chosen[:3]

        ranked = sorted(hand, key=_danger, reverse=True)
        return ranked[:3]

    def _moon_threat_player_id(self, actor: HeartsPlayer) -> str | None:
        """Return an opponent ID who is dangerously close to Shooting the Moon."""
        scorers = [p for p in self.players if p.round_points > 0]
        if len(scorers) == 1 and scorers[0].id != actor.id and scorers[0].round_points >= 12:
            return scorers[0].id
        return None

    def _ai_choose_play_card(self, player: HeartsPlayer) -> HeartsCard:
        legal = self.legal_cards_for(player)
        if len(legal) == 1:
            return legal[0]

        if self.difficulty == "easy" and self._rng.random() < 0.25:
            return self._rng.choice(legal)

        qs_out = QUEEN_OF_SPADES_ID not in self._played_card_ids
        moon_threat = self._moon_threat_player_id(player)

        # 1. Leading a trick
        if not self._current_trick:
            if moon_threat is not None and self.difficulty != "easy":
                # Lead a high heart or high non-spade to disrupt moon shooter if possible
                hearts = [c for c in legal if c.suit == "H"]
                if hearts:
                    return max(hearts, key=lambda c: c.rank)

            def _lead_score(card: HeartsCard) -> float:
                # Higher score = better lead
                score = 20.0 - card.rank * 1.5
                if card.suit == "S":
                    if card.id == QUEEN_OF_SPADES_ID:
                        score -= 80.0
                    elif card.rank >= 13 and qs_out:
                        score -= 65.0
                    elif card.rank < 12 and qs_out:
                        # Low spade safely flushes out ♠Q!
                        score += 14.0
                elif card.suit == "H":
                    score -= 10.0 + card.rank * 0.8
                else:
                    # Prefer low cards in short suits to build voids
                    suit_len = sum(1 for c in player.hand if c.suit == card.suit)
                    if suit_len <= 2 and card.rank <= 8:
                        score += 6.0
                if self.difficulty == "normal":
                    score += self._rng.uniform(-1.5, 1.5)
                return score

            return max(legal, key=_lead_score)

        # 2. Following a trick
        lead_suit = self._current_trick[0][1].suit
        matching_in_trick = [
            c for _, c in self._current_trick if c.suit == lead_suit
        ]
        cur_high = max(c.rank for c in matching_in_trick)
        trick_pts = sum(c.points for _, c in self._current_trick)
        is_last = len(self._current_trick) == 3

        # 2a. Able to follow suit
        if all(c.suit == lead_suit for c in legal):
            # If spades led and ♠A or ♠K already played, dump ♠Q immediately!
            if lead_suit == "S" and cur_high > 12:
                qs = next((c for c in legal if c.id == QUEEN_OF_SPADES_ID), None)
                if qs is not None:
                    return qs

            # Moon defense: deliberately take a trick with points if moon threat is winning it
            if moon_threat is not None and trick_pts > 0:
                cur_winner_id = max(
                    (e for e in self._current_trick if e[1].suit == lead_suit),
                    key=lambda e: e[1].rank,
                )[0]
                if cur_winner_id == moon_threat:
                    beaters = [c for c in legal if c.rank > cur_high]
                    if beaters:
                        # Don't needlessly eat ♠Q if a non-QS beater exists
                        non_qs = [c for c in beaters if c.id != QUEEN_OF_SPADES_ID]
                        pool = non_qs if non_qs else beaters
                        return min(pool, key=lambda c: c.rank)

            # 4th seat and trick has zero points -> safe to dump highest card!
            if is_last and trick_pts == 0:
                safe = [c for c in legal if c.id != QUEEN_OF_SPADES_ID]
                if safe:
                    return max(safe, key=lambda c: c.rank)
                return legal[0]

            # Trick 1 (no points allowed) -> play highest Club safely
            if self.trick_number == 1 and lead_suit == "C":
                return max(legal, key=lambda c: c.rank)

            # Duck under cur_high with the highest safe card!
            under = [c for c in legal if c.rank < cur_high]
            if under:
                return max(under, key=lambda c: c.rank)

            # Forced to play over cur_high
            if is_last:
                # Winning anyway: dump highest card (avoid ♠Q if another spade exists)
                safe = [c for c in legal if c.id != QUEEN_OF_SPADES_ID]
                return max(safe if safe else legal, key=lambda c: c.rank)

            # Middle seat forced over cur_high: play lowest above cur_high
            if lead_suit == "S" and qs_out:
                non_qs = [c for c in legal if c.id != QUEEN_OF_SPADES_ID]
                if non_qs:
                    return min(non_qs, key=lambda c: c.rank)
            return min(legal, key=lambda c: c.rank)

        # 2b. Void in lead suit -> Slough / dump worst cards!
        if moon_threat is not None:
            # Don't hand free hearts/♠Q to a moon shooter who is winning this trick!
            cur_winner_id = max(
                (e for e in self._current_trick if e[1].suit == lead_suit),
                key=lambda e: e[1].rank,
            )[0]
            if cur_winner_id == moon_threat:
                non_pts = [c for c in legal if c.points == 0]
                if non_pts:
                    return max(non_pts, key=lambda c: c.rank)

        # Dump ♠Q first!
        qs = next((c for c in legal if c.id == QUEEN_OF_SPADES_ID), None)
        if qs is not None:
            return qs
        # Dump ♠A / ♠K while ♠Q is still unplayed
        if qs_out:
            high_spades = [c for c in legal if c.suit == "S" and c.rank >= 13]
            if high_spades:
                return max(high_spades, key=lambda c: c.rank)
        # Dump highest Heart
        hearts = [c for c in legal if c.suit == "H"]
        if hearts:
            return max(hearts, key=lambda c: c.rank)
        # Otherwise dump highest card (favoring shorter suits)
        suit_counts: dict[str, int] = {s: 0 for s in SUITS}
        for c in player.hand:
            suit_counts[c.suit] += 1
        return max(
            legal,
            key=lambda c: (c.rank, -suit_counts[c.suit]),
        )

    # ------------------------------------------------------------------
    # Zero-Leak Serialization & Summary
    # ------------------------------------------------------------------

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        viewer = self._player_map.get(str(viewer_id)) if viewer_id else None
        cur_id = self.current_turn_player_id()

        if self.finished or viewer is None:
            can_act = False
            legal_ids: list[str] = []
        elif self.phase == "passing":
            can_act = viewer.id not in self._pass_choices
            legal_ids = [c.id for c in viewer.hand] if can_act else []
        else:
            can_act = viewer.id == cur_id
            legal_ids = (
                [c.id for c in self.legal_cards_for(viewer)] if can_act else []
            )

        players_view: list[dict[str, Any]] = []
        for p in self.players:
            players_view.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "seat": p.seat,
                    "is_current": (
                        not self.finished
                        and self.phase == "playing"
                        and p.id == cur_id
                    ),
                    "hand_count": len(p.hand),
                    "round_points": p.round_points,
                    "total_score": p.total_score,
                    "tricks_won": p.tricks_won,
                    "moons_shot": p.moons_shot,
                    "has_submitted_pass": p.id in self._pass_choices,
                    "penalty_cards": [c.as_dict() for c in p.penalty_cards],
                    "last_action": p.last_action,
                }
            )

        current_trick_view = [
            {
                "player_id": pid,
                "player_name": self._player_map[pid].name,
                "card": card.as_dict(),
            }
            for pid, card in self._current_trick
        ]

        my_hand = [c.as_dict() for c in viewer.hand] if viewer is not None else []
        my_pass_selection = (
            [c.id for c in self._pass_choices.get(viewer.id, [])]
            if viewer is not None and self.phase == "passing"
            else []
        )
        my_received = (
            list(self._received_card_ids.get(viewer.id, []))
            if viewer is not None and self.phase == "playing"
            else []
        )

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
            "round": self.round_number,
            "trick_number": self.trick_number,
            "target_score": self.target_score,
            "pass_direction": self.pass_direction,
            "pass_direction_label": PASS_DIRECTION_LABELS[self.pass_direction],
            "hearts_broken": self.hearts_broken,
            "status_text": self.status_text,
            "viewer_id": viewer.id if viewer is not None else "",
            "current_turn_player_id": cur_id,
            "pending_ai_ids": self.pending_ai_ids(),
            "can_act": can_act,
            "players": players_view,
            "my_hand": my_hand,
            "legal_card_ids": legal_ids,
            "my_pass_selection": my_pass_selection,
            "my_received_card_ids": my_received,
            "current_trick": current_trick_view,
            "lead_suit": (
                self._current_trick[0][1].suit if self._current_trick else None
            ),
            "last_trick": (
                {
                    **self._last_trick,
                    "winning_card": dict(self._last_trick["winning_card"]),
                    "cards": [
                        {
                            "player_id": item["player_id"],
                            "player_name": item["player_name"],
                            "card": dict(item["card"]),
                        }
                        for item in self._last_trick["cards"]
                    ],
                }
                if self._last_trick
                else None
            ),
            "round_history": [
                {
                    **r,
                    "round_deltas": dict(r["round_deltas"]),
                    "total_scores": dict(r["total_scores"]),
                }
                for r in self.round_history
            ],
            "events": [dict(ev) for ev in self.events[-30:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        ranked = sorted(self.players, key=lambda p: p.total_score)
        scores = {p.id: p.total_score for p in self.players}
        score_text = " | ".join(
            f"{p.name}: {p.total_score}分" for p in ranked
        )
        highlights: list[str] = []
        if self.winner_ids:
            win_names = "、".join(
                self._player_map[wid].name for wid in self.winner_ids
            )
            highlights.append(
                f"最低分胜者：{win_names}（{ranked[0].total_score} 分）"
            )
        highlights.append(
            f"共进行 {len(self.round_history)} 局（目标分 {self.target_score}）"
        )
        moon_shooters = [p for p in self.players if p.moons_shot > 0]
        for ms in moon_shooters:
            highlights.append(f"{ms.name} 达成全收 26 分 ×{ms.moons_shot}")
        return {
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "score_text": score_text,
            "scores": scores,
            "highlights": highlights,
            "move_count": self.move_count,
            "rounds_played": len(self.round_history),
            "target_score": self.target_score,
        }
