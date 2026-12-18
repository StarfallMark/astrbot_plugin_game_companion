"""花见小路（Hanamikoji — 星灵花魁）双人对决游戏引擎。

严格遵循花见小路官方核心规则：
- 7 位星灵花魁，魅力值与对应礼物牌张数均为 ``2, 2, 2, 3, 3, 4, 5``（合计 21 张）。
- 每轮洗牌后暗置移除 1 张，双方各发 6 张，牌堆剩 8 张；每次轮到自己行动前自动抽 1 张（共 4 回合使用 1+2+3+4=10 张）。
- 每轮 4 枚一次性行动标记：
  1. ``secret``（密藏）：暗置 1 张，本轮结束时翻开计入己方礼物（对局中严格不泄露）。
  2. ``discard``（弃二）：暗置 2 张移出本轮（不计分、不泄露）。
  3. ``gift``（赠一留二）：明置 3 张，对手先挑 1 张归己，己方获得余下 2 张。
  4. ``competition``（二选二分堆）：明置 4 张分为两组各 2 张，对手挑一组，己方获得另一组。
- 8 枚行动标记全部用尽后结算本轮：翻开密藏，逐位花魁比较礼物张数：
  - 严格多于对手则翻动好感标记归己；
  - 平局时**保留上一轮的好感归属**（首轮保持中立）。
- 胜利条件：单方获得 ≥4 位花魁 **或** ≥11 点魅力值立即获胜；若双方同轮各自达成不同条件，依官方规则 **≥11 魅力值优先获胜**；否则保留好感标记进入下一轮（最多 3 轮）。
"""

from __future__ import annotations

import itertools
import random
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

Actor = Literal["human", "bot"]
Difficulty = Literal["easy", "normal", "hard"]
TokenName = Literal["secret", "discard", "gift", "competition"]

VALID_ACTORS: frozenset[str] = frozenset({"human", "bot"})
VALID_DIFFICULTIES: frozenset[str] = frozenset({"easy", "normal", "hard"})
VALID_TOKENS: tuple[TokenName, ...] = ("secret", "discard", "gift", "competition")
TOKEN_CARD_COST: dict[TokenName, int] = {
    "secret": 1,
    "discard": 2,
    "gift": 3,
    "competition": 4,
}
TOKEN_LABELS: dict[TokenName, str] = {
    "secret": "密藏",
    "discard": "弃二",
    "gift": "赠一留二",
    "competition": "二选二分堆",
}

MAX_ROUNDS = 3
WIN_MUSE_COUNT = 4
WIN_CHARM_POINTS = 11
MAX_EVENTS = 80


@dataclass(frozen=True, slots=True)
class MuseSpec:
    muse_id: int
    key: str
    name: str
    title: str
    gift_name: str
    charm: int
    card_count: int
    color: str
    icon: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "muse_id": self.muse_id,
            "key": self.key,
            "name": self.name,
            "title": self.title,
            "gift_name": self.gift_name,
            "charm": self.charm,
            "card_count": self.card_count,
            "color": self.color,
            "icon": self.icon,
        }


MUSE_SPECS: tuple[MuseSpec, ...] = (
    MuseSpec(0, "tea", "星茗", "星茶花魁", "星露茗茶", 2, 2, "#c084fc", "🍵"),
    MuseSpec(1, "fan", "月扇", "银扇花魁", "银月团扇", 2, 2, "#fb7185", "🪭"),
    MuseSpec(2, "hairpin", "铃兰", "琉璃花魁", "琉璃铃簪", 2, 2, "#38bdf8", "🌺"),
    MuseSpec(3, "flute", "青笛", "玉笛花魁", "苍星玉笛", 3, 3, "#34d399", "🪈"),
    MuseSpec(4, "silk", "织绫", "星绫花魁", "流光星绫", 3, 3, "#f59e0b", "👘"),
    MuseSpec(5, "koto", "雅筝", "天琴花魁", "天琴星筝", 4, 4, "#a78bfa", "🎵"),
    MuseSpec(6, "parasol", "绯伞", "绯樱花魁", "绯樱星伞", 5, 5, "#f43f5e", "☂️"),
)
MUSE_COUNT = len(MUSE_SPECS)  # 7
TOTAL_DECK_SIZE = sum(m.card_count for m in MUSE_SPECS)  # 21


@dataclass(frozen=True, slots=True)
class GiftCard:
    card_id: str
    muse_id: int

    def as_dict(self) -> dict[str, Any]:
        spec = MUSE_SPECS[self.muse_id]
        return {
            "card_id": self.card_id,
            "muse_id": self.muse_id,
            "muse_name": spec.name,
            "gift_name": spec.gift_name,
            "charm": spec.charm,
            "color": spec.color,
            "icon": spec.icon,
        }


def _build_full_deck() -> list[GiftCard]:
    cards: list[GiftCard] = []
    for spec in MUSE_SPECS:
        for copy_idx in range(spec.card_count):
            cards.append(GiftCard(card_id=f"m{spec.muse_id}_{copy_idx}", muse_id=spec.muse_id))
    return cards


def _opponent_of(actor: Actor) -> Actor:
    return "bot" if actor == "human" else "human"


def _actor_label(actor: Actor) -> str:
    return "玩家" if actor == "human" else "星灵"


def _normalize_difficulty(value: Any) -> Difficulty:
    text = str(value or "normal").strip().lower()
    if text not in VALID_DIFFICULTIES:
        raise ValueError(f"无效的难度：{value!r}（仅支持 easy / normal / hard）")
    return text  # type: ignore[return-value]


@dataclass(slots=True)
class _PlayerRoundState:
    hand: list[GiftCard] = field(default_factory=list)
    secret: GiftCard | None = None
    discarded: list[GiftCard] = field(default_factory=list)
    gifts: list[list[GiftCard]] = field(
        default_factory=lambda: [[] for _ in range(MUSE_COUNT)]
    )
    tokens_used: dict[TokenName, bool] = field(
        default_factory=lambda: {tok: False for tok in VALID_TOKENS}
    )

    def reset_for_round(self) -> None:
        self.hand.clear()
        self.secret = None
        self.discarded.clear()
        self.gifts = [[] for _ in range(MUSE_COUNT)]
        self.tokens_used = {tok: False for tok in VALID_TOKENS}

    def all_tokens_used(self) -> bool:
        return all(self.tokens_used.values())

    def available_tokens(self) -> list[TokenName]:
        return [tok for tok in VALID_TOKENS if not self.tokens_used[tok]]

    def sort_hand(self) -> None:
        self.hand.sort(key=lambda c: (c.muse_id, c.card_id))

    def gift_counts(self) -> list[int]:
        return [len(slot) for slot in self.gifts]


class HanamikojiGame:
    """花见小路（星灵花魁）双人对决引擎。"""

    GAME_TYPE: str = "hanamikoji"
    GAME_KIND: str = "duel"
    TITLE_ZH: str = "花见小路"
    MIN_PLAYERS: int = 1
    MAX_PLAYERS: int = 2
    DEFAULT_PLAYERS: int = 2
    SUPPORTS_SOLO: bool = False
    SUPPORTS_COOP: bool = False

    def __init__(
        self,
        *,
        difficulty: str = "normal",
        mode: str = "duel",
        seed: int | None = None,
        **kwargs: Any,
    ) -> None:
        self.difficulty: Difficulty = _normalize_difficulty(difficulty)
        mode_norm = str(mode or "duel").strip().lower()
        if mode_norm != "duel":
            raise ValueError(f"花见小路仅支持 duel 模式，收到：{mode!r}")
        self.mode: str = "duel"
        self.seed: int | None = seed
        self._rng: random.Random = (
            random.Random(seed) if seed is not None else random.Random(secrets.randbits(64))
        )

        first_raw = str(
            kwargs.get("first_actor") or kwargs.get("first_player") or "human"
        ).strip().lower()
        if first_raw == "random":
            starter: Actor = self._rng.choice(("human", "bot"))
        elif first_raw in VALID_ACTORS:
            starter = first_raw  # type: ignore[assignment]
        else:
            raise ValueError(f"无效的先手方：{first_raw!r}")

        self.round_number: int = 1
        self.max_rounds: int = MAX_ROUNDS
        self.round_starter: Actor = starter
        self.turn: Actor = starter
        self.phase: str = "choose_action"
        self.finished: bool = False
        self.winner: Literal["human", "bot", "draw"] | None = None
        self.winner_ids: list[str] = []
        self.win_reason: str = ""
        self.move_count: int = 0
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []
        self._event_seq: int = 0

        # Favor token per muse (0..6): None (neutral) | "human" | "bot"
        self.favor: list[Actor | None] = [None for _ in range(MUSE_COUNT)]
        self._players: dict[Actor, _PlayerRoundState] = {
            "human": _PlayerRoundState(),
            "bot": _PlayerRoundState(),
        }
        self._deck: list[GiftCard] = []
        self._removed_card: GiftCard | None = None
        self._pending_choice: dict[str, Any] | None = None
        self.round_history: list[dict[str, Any]] = []
        self.last_round_summary: dict[str, Any] | None = None

        self._start_round(round_num=1, starter=starter)

    # ------------------------------------------------------------------
    # Event & round lifecycle
    # ------------------------------------------------------------------

    def _push_event(
        self,
        actor: str,
        kind: str,
        text: str,
        **extra: Any,
    ) -> dict[str, Any]:
        self._event_seq += 1
        ev: dict[str, Any] = {
            "seq": self._event_seq,
            "round": self.round_number,
            "actor": actor,
            "kind": kind,
            "type": kind,
            "text": text,
        }
        ev.update(extra)
        self.events.append(ev)
        if len(self.events) > MAX_EVENTS:
            del self.events[:-MAX_EVENTS]
        return ev

    def _start_round(self, *, round_num: int, starter: Actor) -> None:
        self.round_number = round_num
        self.round_starter = starter
        self.turn = starter
        self.phase = "choose_action"
        self._pending_choice = None

        for state in self._players.values():
            state.reset_for_round()

        deck = _build_full_deck()
        self._rng.shuffle(deck)
        self._removed_card = deck.pop()  # 1 card removed face-down
        self._players["human"].hand = [deck.pop() for _ in range(6)]
        self._players["bot"].hand = [deck.pop() for _ in range(6)]
        self._deck = deck  # 8 cards remain

        # Auto-draw 1 card at start of first player's opening turn
        self._draw_for(starter)
        self._players["human"].sort_hand()
        self._players["bot"].sort_hand()

        self._push_event(
            "system",
            "round_start",
            f"第 {round_num} 轮花见对弈开始，{_actor_label(starter)}先手（已暗置移除 1 张礼物牌）。",
            starter=starter,
        )
        self._refresh_status_text()

    def _draw_for(self, actor: Actor) -> GiftCard | None:
        if not self._deck:
            return None
        card = self._deck.pop()
        self._players[actor].hand.append(card)
        self._players[actor].sort_hand()
        return card

    def _refresh_status_text(self) -> None:
        if self.finished:
            if self.winner == "human":
                self.status_text = f"玩家获胜！{self.win_reason}"
            elif self.winner == "bot":
                self.status_text = f"星灵获胜！{self.win_reason}"
            else:
                self.status_text = f"平局收官！{self.win_reason}"
            return

        if self._pending_choice is not None:
            chooser: Actor = self._pending_choice["chooser"]
            kind = self._pending_choice["kind"]
            if kind == "gift":
                self.status_text = f"第 {self.round_number} 轮 · 请{_actor_label(chooser)}从 3 张赠礼中挑选 1 张归己。"
            else:
                self.status_text = f"第 {self.round_number} 轮 · 请{_actor_label(chooser)}从两组礼物中挑选 1 组。"
            return

        rem = len(self._players[self.turn].available_tokens())
        self.status_text = (
            f"第 {self.round_number} 轮 · 轮到{_actor_label(self.turn)}行动"
            f"（剩余 {rem} 枚行动标记）。"
        )

    # ------------------------------------------------------------------
    # Scoring & victory checks
    # ------------------------------------------------------------------

    def _favor_totals(self) -> dict[Actor, tuple[int, int]]:
        """Return ``{actor: (muses_won, charm_points)}`` from current favor tokens."""
        h_muses = 0
        h_pts = 0
        b_muses = 0
        b_pts = 0
        for idx, owner in enumerate(self.favor):
            if owner == "human":
                h_muses += 1
                h_pts += MUSE_SPECS[idx].charm
            elif owner == "bot":
                b_muses += 1
                b_pts += MUSE_SPECS[idx].charm
        return {"human": (h_muses, h_pts), "bot": (b_muses, b_pts)}

    def _resolve_round_end(self) -> dict[str, Any]:
        """Reveal secrets, update favor tokens (ties keep previous favor!), check victory."""
        revealed_secrets: dict[str, dict[str, Any] | None] = {}
        for actor in ("human", "bot"):
            st = self._players[actor]
            if st.secret is not None:
                st.gifts[st.secret.muse_id].append(st.secret)
                revealed_secrets[actor] = st.secret.as_dict()
            else:
                revealed_secrets[actor] = None

        muse_results: list[dict[str, Any]] = []
        for idx, spec in enumerate(MUSE_SPECS):
            h_cnt = len(self._players["human"].gifts[idx])
            b_cnt = len(self._players["bot"].gifts[idx])
            prev_favor = self.favor[idx]
            if h_cnt > b_cnt:
                new_favor: Actor | None = "human"
            elif b_cnt > h_cnt:
                new_favor = "bot"
            else:
                # Official rule: exact tie preserves previous round's favor token!
                new_favor = prev_favor
            self.favor[idx] = new_favor
            muse_results.append(
                {
                    "muse_id": idx,
                    "muse_name": spec.name,
                    "charm": spec.charm,
                    "human_gifts": h_cnt,
                    "bot_gifts": b_cnt,
                    "prev_favor": prev_favor,
                    "favor": new_favor,
                }
            )

        totals = self._favor_totals()
        h_muses, h_pts = totals["human"]
        b_muses, b_pts = totals["bot"]

        summary: dict[str, Any] = {
            "round": self.round_number,
            "revealed_secrets": revealed_secrets,
            "discarded": {
                "human": [c.as_dict() for c in self._players["human"].discarded],
                "bot": [c.as_dict() for c in self._players["bot"].discarded],
            },
            "removed_card": self._removed_card.as_dict() if self._removed_card else None,
            "muse_results": muse_results,
            "standings": {
                "human": {"muses": h_muses, "charm": h_pts},
                "bot": {"muses": b_muses, "charm": b_pts},
            },
        }
        self.last_round_summary = summary
        self.round_history.append(summary)

        self._push_event(
            "system",
            "round_scored",
            (
                f"第 {self.round_number} 轮结算：玩家 {h_muses} 位花魁（{h_pts} 魅力）"
                f" vs 星灵 {b_muses} 位花魁（{b_pts} 魅力）。"
            ),
            round_summary=summary,
        )

        # Official victory check:
        # >= 11 charm points takes priority over >= 4 muses if both trigger simultaneously
        # (mathematically at most one side can have >= 11 since total charm is 21,
        #  and at most one side can have >= 4 muses since total muses is 7).
        if h_pts >= WIN_CHARM_POINTS:
            self._finish("human", f"以 {h_pts} 点魅力值（≥11）征服花见小路！")
        elif b_pts >= WIN_CHARM_POINTS:
            self._finish("bot", f"以 {b_pts} 点魅力值（≥11）征服花见小路！")
        elif h_muses >= WIN_MUSE_COUNT:
            self._finish("human", f"赢得 {h_muses} 位星灵花魁青睐（≥4 位）！")
        elif b_muses >= WIN_MUSE_COUNT:
            self._finish("bot", f"赢得 {b_muses} 位星灵花魁青睐（≥4 位）！")
        elif self.round_number >= self.max_rounds:
            # Round 3 tiebreak if still neither crossed threshold
            if h_pts > b_pts:
                self._finish(
                    "human", f"三轮战罢，以更高魅力值（{h_pts} : {b_pts}）获胜！"
                )
            elif b_pts > h_pts:
                self._finish(
                    "bot", f"三轮战罢，以更高魅力值（{b_pts} : {h_pts}）获胜！"
                )
            elif h_muses > b_muses:
                self._finish(
                    "human", f"三轮魅力持平，以更多花魁数（{h_muses} : {b_muses}）获胜！"
                )
            elif b_muses > h_muses:
                self._finish(
                    "bot", f"三轮魅力持平，以更多花魁数（{b_muses} : {h_muses}）获胜！"
                )
            else:
                self._finish(
                    "draw", f"三轮激战难分伯仲（均 {h_muses} 位花魁 / {h_pts} 魅力）！"
                )
        else:
            # Start next round keeping all favor tokens!
            next_starter = _opponent_of(self.round_starter)
            self._start_round(round_num=self.round_number + 1, starter=next_starter)

        return summary

    def _finish(self, winner: Literal["human", "bot", "draw"], reason: str) -> None:
        self.finished = True
        self.phase = "finished"
        self.winner = winner
        self.winner_ids = [] if winner == "draw" else [winner]
        self.win_reason = reason
        self._pending_choice = None
        self._push_event("system", "game_over", reason, winner=winner)
        self._refresh_status_text()

    def _advance_turn_after_action(self, next_actor: Actor) -> dict[str, Any] | None:
        """Advance to next player's turn (with auto-draw) or trigger round end."""
        if (
            self._players["human"].all_tokens_used()
            and self._players["bot"].all_tokens_used()
            and self._pending_choice is None
        ):
            return self._resolve_round_end()

        self.turn = next_actor
        self.phase = "choose_action"
        self._draw_for(next_actor)
        self._refresh_status_text()
        return None

    # ------------------------------------------------------------------
    # Public contract methods
    # ------------------------------------------------------------------

    def is_bot_turn(self) -> bool:
        return not self.finished and self.turn == "bot"

    def _take_cards_from_hand(
        self, actor: Actor, card_ids: list[str], expected_count: int
    ) -> list[GiftCard]:
        if len(card_ids) != expected_count:
            raise ValueError(f"该行动需要选择恰好 {expected_count} 张手牌")
        if len(set(card_ids)) != expected_count:
            raise ValueError("不能重复选择同一张手牌")

        st = self._players[actor]
        by_id = {c.card_id: c for c in st.hand}
        picked: list[GiftCard] = []
        for cid in card_ids:
            if not isinstance(cid, str) or cid not in by_id:
                raise ValueError(f"手牌中不存在卡牌：{cid!r}")
            picked.append(by_id[cid])

        picked_ids = set(card_ids)
        st.hand = [c for c in st.hand if c.card_id not in picked_ids]
        return picked

    def apply_action(
        self, actor_id: str, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        if actor_id not in VALID_ACTORS:
            raise ValueError(f"无效的行动方：{actor_id!r}")
        if not isinstance(payload, Mapping):
            raise ValueError("操作参数必须是字典对象")  # noqa: TRY004
        if self.finished:
            raise ValueError("对局已结束，无法继续操作")

        actor: Actor = actor_id  # type: ignore[assignment]
        action = str(payload.get("action") or payload.get("type") or "").strip().lower()

        if action == "resign":
            opp = _opponent_of(actor)
            self.move_count += 1
            self._finish(opp, f"{_actor_label(actor)}主动认输，{_actor_label(opp)}获胜。")
            return {
                "ok": True,
                "action": "resign",
                "actor": actor,
                "finished": True,
                "winner": self.winner,
            }

        if actor != self.turn:
            raise ValueError(f"当前轮到{_actor_label(self.turn)}行动，不能由{_actor_label(actor)}操作")

        # Handle pending opponent choice phases first
        if self._pending_choice is not None:
            kind = self._pending_choice["kind"]
            if kind == "gift":
                if action != "choose_gift":
                    raise ValueError("当前必须执行 choose_gift 从 3 张赠礼中选 1 张")
                return self._apply_choose_gift(actor, payload)
            if kind == "competition":
                if action != "choose_competition":
                    raise ValueError("当前必须执行 choose_competition 从两组礼物中选 1 组")
                return self._apply_choose_competition(actor, payload)

        if action not in VALID_TOKENS:
            raise ValueError(
                f"无效行动：{action!r}（可选 secret / discard / gift / competition / resign）"
            )

        tok: TokenName = action  # type: ignore[assignment]
        st = self._players[actor]
        if st.tokens_used[tok]:
            raise ValueError(f"本轮行动标记【{TOKEN_LABELS[tok]}】已使用")

        if tok == "secret":
            raw_cid = payload.get("card_id")
            if raw_cid is None and isinstance(payload.get("card_ids"), list):
                cids = list(payload["card_ids"])
            else:
                cids = [raw_cid] if isinstance(raw_cid, str) else []
            cards = self._take_cards_from_hand(actor, cids, 1)
            st.secret = cards[0]
            st.tokens_used["secret"] = True
            self.move_count += 1
            # Zero-leak: public event NEVER mentions which muse card was hidden!
            ev = self._push_event(
                actor,
                "secret",
                f"{_actor_label(actor)}使用【密藏】，秘密藏起 1 张礼物牌。",
            )
            round_summary = self._advance_turn_after_action(_opponent_of(actor))
            return {
                "ok": True,
                "action": "secret",
                "actor": actor,
                "event": ev,
                "round_summary": round_summary,
                "finished": self.finished,
                "winner": self.winner,
            }

        if tok == "discard":
            raw_ids = payload.get("card_ids")
            if not isinstance(raw_ids, list):
                raise ValueError("discard 需要提供包含 2 张卡牌 ID 的 card_ids 列表")
            cards = self._take_cards_from_hand(actor, raw_ids, 2)
            st.discarded = list(cards)
            st.tokens_used["discard"] = True
            self.move_count += 1
            # Zero-leak: public event NEVER reveals discarded cards!
            ev = self._push_event(
                actor,
                "discard",
                f"{_actor_label(actor)}使用【弃二】，暗置移出 2 张礼物牌。",
            )
            round_summary = self._advance_turn_after_action(_opponent_of(actor))
            return {
                "ok": True,
                "action": "discard",
                "actor": actor,
                "event": ev,
                "round_summary": round_summary,
                "finished": self.finished,
                "winner": self.winner,
            }

        if tok == "gift":
            raw_ids = payload.get("card_ids")
            if not isinstance(raw_ids, list):
                raise ValueError("gift 需要提供包含 3 张卡牌 ID 的 card_ids 列表")
            cards = self._take_cards_from_hand(actor, raw_ids, 3)
            st.tokens_used["gift"] = True
            self.move_count += 1
            opp = _opponent_of(actor)
            self._pending_choice = {
                "kind": "gift",
                "offerer": actor,
                "chooser": opp,
                "cards": cards,
            }
            self.phase = "choose_gift"
            self.turn = opp
            names = "、".join(MUSE_SPECS[c.muse_id].name for c in cards)
            ev = self._push_event(
                actor,
                "gift",
                f"{_actor_label(actor)}使用【赠一留二】，亮出 [{names}]，请{_actor_label(opp)}先选 1 张。",
                offered=[c.as_dict() for c in cards],
            )
            self._refresh_status_text()
            return {
                "ok": True,
                "action": "gift",
                "actor": actor,
                "event": ev,
                "pending_choice": self._serialize_pending_choice(),
                "finished": self.finished,
                "winner": self.winner,
            }

        # tok == "competition"
        raw_a = payload.get("pair_a")
        raw_b = payload.get("pair_b")
        if not isinstance(raw_a, list) or not isinstance(raw_b, list) or len(raw_a) != 2 or len(raw_b) != 2:
            raise ValueError("competition 需要提供 pair_a 与 pair_b 各 2 张卡牌 ID")
        all_four = self._take_cards_from_hand(actor, raw_a + raw_b, 4)
        pair_a = all_four[:2]
        pair_b = all_four[2:]
        st.tokens_used["competition"] = True
        self.move_count += 1
        opp = _opponent_of(actor)
        self._pending_choice = {
            "kind": "competition",
            "offerer": actor,
            "chooser": opp,
            "pair_a": pair_a,
            "pair_b": pair_b,
        }
        self.phase = "choose_competition"
        self.turn = opp
        names_a = "+".join(MUSE_SPECS[c.muse_id].name for c in pair_a)
        names_b = "+".join(MUSE_SPECS[c.muse_id].name for c in pair_b)
        ev = self._push_event(
            actor,
            "competition",
            f"{_actor_label(actor)}使用【二选二分堆】：A组[{names_a}] / B组[{names_b}]，请{_actor_label(opp)}挑选。",
            pair_a=[c.as_dict() for c in pair_a],
            pair_b=[c.as_dict() for c in pair_b],
        )
        self._refresh_status_text()
        return {
            "ok": True,
            "action": "competition",
            "actor": actor,
            "event": ev,
            "pending_choice": self._serialize_pending_choice(),
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_choose_gift(
        self, chooser: Actor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        assert self._pending_choice is not None
        offerer: Actor = self._pending_choice["offerer"]
        cards: list[GiftCard] = self._pending_choice["cards"]
        chosen_id = payload.get("card_id")
        if not isinstance(chosen_id, str) or not chosen_id:
            raise ValueError("choose_gift 需要提供所选卡牌的 card_id")

        chosen_card: GiftCard | None = None
        rest: list[GiftCard] = []
        for c in cards:
            if c.card_id == chosen_id and chosen_card is None:
                chosen_card = c
            else:
                rest.append(c)
        if chosen_card is None:
            raise ValueError(f"所选卡牌不在赠礼列表中：{chosen_id!r}")

        self._players[chooser].gifts[chosen_card.muse_id].append(chosen_card)
        for c in rest:
            self._players[offerer].gifts[c.muse_id].append(c)

        self._pending_choice = None
        self.move_count += 1
        rest_names = "、".join(MUSE_SPECS[c.muse_id].name for c in rest)
        ev = self._push_event(
            chooser,
            "choose_gift",
            (
                f"{_actor_label(chooser)}挑走【{MUSE_SPECS[chosen_card.muse_id].name}】，"
                f"{_actor_label(offerer)}收下 [{rest_names}]。"
            ),
            chosen=chosen_card.as_dict(),
            kept=[c.as_dict() for c in rest],
        )
        # After resolving offerer's gift, it is chooser's own turn (unless round just ended)
        round_summary = self._advance_turn_after_action(chooser)
        return {
            "ok": True,
            "action": "choose_gift",
            "actor": chooser,
            "chosen": chosen_card.as_dict(),
            "kept": [c.as_dict() for c in rest],
            "event": ev,
            "round_summary": round_summary,
            "finished": self.finished,
            "winner": self.winner,
        }

    def _apply_choose_competition(
        self, chooser: Actor, payload: Mapping[str, Any]
    ) -> dict[str, Any]:
        assert self._pending_choice is not None
        offerer: Actor = self._pending_choice["offerer"]
        pair_a: list[GiftCard] = self._pending_choice["pair_a"]
        pair_b: list[GiftCard] = self._pending_choice["pair_b"]

        choice_raw = str(payload.get("choice") or payload.get("pair") or "").strip().lower()
        if choice_raw in {"pair_a", "a", "0"}:
            picked_label = "pair_a"
            chosen_pair, kept_pair = pair_a, pair_b
        elif choice_raw in {"pair_b", "b", "1"}:
            picked_label = "pair_b"
            chosen_pair, kept_pair = pair_b, pair_a
        else:
            raise ValueError("choose_competition 的 choice 必须是 pair_a 或 pair_b")

        for c in chosen_pair:
            self._players[chooser].gifts[c.muse_id].append(c)
        for c in kept_pair:
            self._players[offerer].gifts[c.muse_id].append(c)

        self._pending_choice = None
        self.move_count += 1
        c_names = "+".join(MUSE_SPECS[c.muse_id].name for c in chosen_pair)
        k_names = "+".join(MUSE_SPECS[c.muse_id].name for c in kept_pair)
        ev = self._push_event(
            chooser,
            "choose_competition",
            (
                f"{_actor_label(chooser)}选走 {'A' if picked_label == 'pair_a' else 'B'}组 [{c_names}]，"
                f"{_actor_label(offerer)}获得 [{k_names}]。"
            ),
            choice=picked_label,
            chosen=[c.as_dict() for c in chosen_pair],
            kept=[c.as_dict() for c in kept_pair],
        )
        round_summary = self._advance_turn_after_action(chooser)
        return {
            "ok": True,
            "action": "choose_competition",
            "actor": chooser,
            "choice": picked_label,
            "chosen": [c.as_dict() for c in chosen_pair],
            "kept": [c.as_dict() for c in kept_pair],
            "event": ev,
            "round_summary": round_summary,
            "finished": self.finished,
            "winner": self.winner,
        }

    # ------------------------------------------------------------------
    # Game-theoretic Mind-Reading AI (ZERO CHEATING — public + bot hand only!)
    # ------------------------------------------------------------------

    def _bot_known_counts(self) -> tuple[list[int], list[int], list[int]]:
        """Return ``(bot_confirmed, human_visible, unknown_per_muse)`` using ONLY bot's legal info."""
        bot_st = self._players["bot"]
        hum_st = self._players["human"]

        bot_conf = bot_st.gift_counts()
        if bot_st.secret is not None:
            bot_conf[bot_st.secret.muse_id] += 1

        hum_vis = hum_st.gift_counts()

        bot_hand_cnt = [0] * MUSE_COUNT
        for c in bot_st.hand:
            bot_hand_cnt[c.muse_id] += 1

        bot_disc_cnt = [0] * MUSE_COUNT
        for c in bot_st.discarded:
            bot_disc_cnt[c.muse_id] += 1

        unknown = [0] * MUSE_COUNT
        for m in range(MUSE_COUNT):
            seen = bot_conf[m] + hum_vis[m] + bot_hand_cnt[m] + bot_disc_cnt[m]
            unknown[m] = max(0, MUSE_SPECS[m].card_count - seen)
        return bot_conf, hum_vis, unknown

    def _eval_board_state(
        self,
        bot_gifts: list[int],
        hum_gifts: list[int],
        unknown: list[int],
        extra_bot_hand: list[int],
    ) -> float:
        """Evaluate expected strategic value for Bot from hypothetical round gifts.

        Explicitly accounts for:
        - Exact tie-favor preservation from previous rounds
        - Locked wins / hopeless losses (diminishing returns to 0!)
        - Threshold pressure toward 4 muses and 11 charm points for both sides
        """
        hum_rem_tokens = sum(1 for used in self._players["human"].tokens_used.values() if not used)
        # Estimate fraction of unknown cards that actually end up on human's side
        # (account for removed card + human discard + cards not yet dealt)
        total_unknown = max(1, sum(unknown))
        hum_disc_pending = 0 if self._players["human"].tokens_used["discard"] else 2
        expected_hum_share = max(0.15, min(0.72, (total_unknown - 1 - hum_disc_pending) / total_unknown * 0.72))
        if hum_rem_tokens == 0 and self._players["human"].tokens_used["secret"]:
            # Only human's 1 secret card could still flip a muse!
            expected_hum_share = min(1.0 / total_unknown, 0.35)

        bot_exp_muses = 0.0
        hum_exp_muses = 0.0
        bot_exp_charm = 0.0
        hum_exp_charm = 0.0
        score = 0.0

        for m, spec in enumerate(MUSE_SPECS):
            b = bot_gifts[m]
            h = hum_gifts[m]
            u = unknown[m]
            bh = extra_bot_hand[m]
            prev = self.favor[m]

            # Max possible for opponent (excluding cards bot holds/confirmed)
            opp_max = h + u
            bot_max = b + bh

            # Probability bot wins this muse
            if b > opp_max or (b == opp_max and prev == "bot"):
                p_bot = 1.0
                p_hum = 0.0
            elif h > bot_max or (h == bot_max and prev == "human"):
                p_bot = 0.0
                p_hum = 1.0
            else:
                # Expected future additions
                exp_b = b + 0.55 * bh
                exp_h = h + expected_hum_share * u
                diff = exp_b - exp_h
                if prev == "bot":
                    diff += 0.45
                elif prev == "human":
                    diff -= 0.45
                # Smooth logistic-like win probability in [0, 1]
                scale = 1.0 + 0.35 * (u + bh)
                x = max(-4.0, min(4.0, diff / scale))
                p_bot = 0.5 + 0.48 * (x / (1.0 + abs(x) * 0.6))
                if prev is None and abs(diff) < 0.15 and u == 0 and bh == 0:
                    p_bot = 0.0
                    p_hum = 0.0
                else:
                    p_hum = 1.0 - p_bot

            bot_exp_muses += p_bot
            hum_exp_muses += p_hum
            bot_exp_charm += p_bot * spec.charm
            hum_exp_charm += p_hum * spec.charm

            # Base weighted charm + muse count value
            weight = spec.charm * 1.35 + 1.55
            score += (p_bot - p_hum) * weight

            # Small penalty for wasting extra cards on an already-locked muse
            if b > opp_max + 1:
                score -= 0.35 * (b - (opp_max + 1))

        # Non-linear bonus for crossing or approaching victory thresholds (11 charm / 4 muses)
        if bot_exp_charm >= 10.6:
            score += 18.0
        elif bot_exp_charm >= 8.5:
            score += (bot_exp_charm - 8.5) * 3.0
        if hum_exp_charm >= 10.6:
            score -= 20.0
        elif hum_exp_charm >= 8.5:
            score -= (hum_exp_charm - 8.5) * 3.2

        if bot_exp_muses >= 3.85:
            score += 14.0
        elif bot_exp_muses >= 3.0:
            score += (bot_exp_muses - 3.0) * 3.5
        if hum_exp_muses >= 3.85:
            score -= 15.0
        elif hum_exp_muses >= 3.0:
            score -= (hum_exp_muses - 3.0) * 3.8

        return score

    def _bot_choose_gift(self) -> dict[str, Any]:
        assert self._pending_choice is not None
        cards: list[GiftCard] = self._pending_choice["cards"]
        bot_conf, hum_vis, unknown = self._bot_known_counts()
        hand_cnt = [0] * MUSE_COUNT
        for c in self._players["bot"].hand:
            hand_cnt[c.muse_id] += 1

        # Remove offered cards from unknown pool since they are now public
        adj_unknown = unknown[:]
        for c in cards:
            if adj_unknown[c.muse_id] > 0:
                adj_unknown[c.muse_id] -= 1

        scored: list[tuple[float, GiftCard]] = []
        for idx, pick in enumerate(cards):
            b = bot_conf[:]
            h = hum_vis[:]
            b[pick.muse_id] += 1
            for j, other in enumerate(cards):
                if j != idx:
                    h[other.muse_id] += 1
            val = self._eval_board_state(b, h, adj_unknown, hand_cnt)
            if self.difficulty == "easy":
                val += self._rng.uniform(-4.0, 4.0)
            elif self.difficulty == "normal":
                val += self._rng.uniform(-0.8, 0.8)
            scored.append((val, pick))

        scored.sort(key=lambda item: item[0], reverse=True)
        best_card = scored[0][1]
        return self.apply_action("bot", {"action": "choose_gift", "card_id": best_card.card_id})

    def _bot_choose_competition(self) -> dict[str, Any]:
        assert self._pending_choice is not None
        pair_a: list[GiftCard] = self._pending_choice["pair_a"]
        pair_b: list[GiftCard] = self._pending_choice["pair_b"]
        bot_conf, hum_vis, unknown = self._bot_known_counts()
        hand_cnt = [0] * MUSE_COUNT
        for c in self._players["bot"].hand:
            hand_cnt[c.muse_id] += 1

        adj_unknown = unknown[:]
        for c in pair_a + pair_b:
            if adj_unknown[c.muse_id] > 0:
                adj_unknown[c.muse_id] -= 1

        b_a, h_a = bot_conf[:], hum_vis[:]
        for c in pair_a:
            b_a[c.muse_id] += 1
        for c in pair_b:
            h_a[c.muse_id] += 1
        val_a = self._eval_board_state(b_a, h_a, adj_unknown, hand_cnt)

        b_b, h_b = bot_conf[:], hum_vis[:]
        for c in pair_b:
            b_b[c.muse_id] += 1
        for c in pair_a:
            h_b[c.muse_id] += 1
        val_b = self._eval_board_state(b_b, h_b, adj_unknown, hand_cnt)

        if self.difficulty == "easy":
            val_a += self._rng.uniform(-4.5, 4.5)
            val_b += self._rng.uniform(-4.5, 4.5)
        elif self.difficulty == "normal":
            val_a += self._rng.uniform(-0.8, 0.8)
            val_b += self._rng.uniform(-0.8, 0.8)

        choice = "pair_a" if val_a >= val_b else "pair_b"
        return self.apply_action("bot", {"action": "choose_competition", "choice": choice})

    def _bot_choose_token_action(self) -> dict[str, Any]:
        st = self._players["bot"]
        hand = list(st.hand)
        avail = st.available_tokens()
        bot_conf, hum_vis, unknown = self._bot_known_counts()

        base_hand_cnt = [0] * MUSE_COUNT
        for c in hand:
            base_hand_cnt[c.muse_id] += 1

        # Deduplicate equivalent card choices by muse_id for speed
        candidates: list[tuple[float, dict[str, Any]]] = []
        n = len(hand)
        tokens_left = len(avail)

        # 1. Secret (1 card)
        if "secret" in avail:
            seen_muses: set[int] = set()
            for c in hand:
                if c.muse_id in seen_muses:
                    continue
                seen_muses.add(c.muse_id)
                b = bot_conf[:]
                b[c.muse_id] += 1
                rem_h = base_hand_cnt[:]
                rem_h[c.muse_id] -= 1
                val = self._eval_board_state(b, hum_vis, unknown, rem_h)
                # Subtle timing bonus: secret hides info well on contested high-value muses
                if tokens_left >= 2:
                    val += 0.35 + 0.12 * MUSE_SPECS[c.muse_id].charm
                candidates.append((val, {"action": "secret", "card_id": c.card_id}))

        # 2. Discard (2 cards)
        if "discard" in avail:
            seen_pairs: set[tuple[int, int]] = set()
            for i in range(n):
                for j in range(i + 1, n):
                    key = (hand[i].muse_id, hand[j].muse_id)
                    if key in seen_pairs:
                        continue
                    seen_pairs.add(key)
                    rem_h = base_hand_cnt[:]
                    rem_h[hand[i].muse_id] -= 1
                    rem_h[hand[j].muse_id] -= 1
                    val = self._eval_board_state(bot_conf, hum_vis, unknown, rem_h)
                    # Bonus for pruning low-value/already-decided cards cleanly
                    if tokens_left >= 2:
                        val += 0.25
                    candidates.append(
                        (val, {"action": "discard", "card_ids": [hand[i].card_id, hand[j].card_id]})
                    )

        # 3. Gift (3 cards) — minimax assuming human picks worst card for bot
        if "gift" in avail:
            seen_triples: set[tuple[int, int, int]] = set()
            for comb in itertools.combinations(range(n), 3):
                m_key = (hand[comb[0]].muse_id, hand[comb[1]].muse_id, hand[comb[2]].muse_id)
                if m_key in seen_triples:
                    continue
                seen_triples.add(m_key)
                triple = [hand[idx] for idx in comb]
                rem_h = base_hand_cnt[:]
                for c in triple:
                    rem_h[c.muse_id] -= 1
                worst_val = float("inf")
                for pick_idx in range(3):
                    b = bot_conf[:]
                    h = hum_vis[:]
                    h[triple[pick_idx].muse_id] += 1
                    for k_idx in range(3):
                        if k_idx != pick_idx:
                            b[triple[k_idx].muse_id] += 1
                    v = self._eval_board_state(b, h, unknown, rem_h)
                    worst_val = min(worst_val, v)
                candidates.append(
                    (worst_val, {"action": "gift", "card_ids": [c.card_id for c in triple]})
                )

        # 4. Competition (4 cards split into 2+2) — minimax over all 3 pair partitions
        if "competition" in avail:
            seen_splits: set[tuple[tuple[int, int], tuple[int, int]]] = set()
            for comb in itertools.combinations(range(n), 4):
                quad = [hand[idx] for idx in comb]
                rem_h = base_hand_cnt[:]
                for c in quad:
                    rem_h[c.muse_id] -= 1
                # 3 unique ways to partition 4 items into 2 unordered pairs
                splits = (
                    ((quad[0], quad[1]), (quad[2], quad[3])),
                    ((quad[0], quad[2]), (quad[1], quad[3])),
                    ((quad[0], quad[3]), (quad[1], quad[2])),
                )
                for p_a, p_b in splits:
                    ka = tuple(sorted((p_a[0].muse_id, p_a[1].muse_id)))
                    kb = tuple(sorted((p_b[0].muse_id, p_b[1].muse_id)))
                    s_key = (ka, kb) if ka <= kb else (kb, ka)
                    if s_key in seen_splits:
                        continue
                    seen_splits.add(s_key)

                    # Case 1: human takes pair_a, bot gets pair_b
                    b1, h1 = bot_conf[:], hum_vis[:]
                    for c in p_a:
                        h1[c.muse_id] += 1
                    for c in p_b:
                        b1[c.muse_id] += 1
                    v1 = self._eval_board_state(b1, h1, unknown, rem_h)

                    # Case 2: human takes pair_b, bot gets pair_a
                    b2, h2 = bot_conf[:], hum_vis[:]
                    for c in p_b:
                        h2[c.muse_id] += 1
                    for c in p_a:
                        b2[c.muse_id] += 1
                    v2 = self._eval_board_state(b2, h2, unknown, rem_h)

                    worst_val = min(v1, v2)
                    candidates.append(
                        (
                            worst_val,
                            {
                                "action": "competition",
                                "pair_a": [p_a[0].card_id, p_a[1].card_id],
                                "pair_b": [p_b[0].card_id, p_b[1].card_id],
                            },
                        )
                    )

        if not candidates:
            raise RuntimeError("Bot 没有可执行的合法花见小路动作")

        if self.difficulty == "easy":
            jittered = [(val + self._rng.uniform(-5.0, 5.0), act) for val, act in candidates]
            jittered.sort(key=lambda item: item[0], reverse=True)
            chosen_payload = jittered[0][1]
        elif self.difficulty == "normal":
            jittered = [(val + self._rng.uniform(-0.9, 0.9), act) for val, act in candidates]
            jittered.sort(key=lambda item: item[0], reverse=True)
            chosen_payload = jittered[0][1]
        else:
            candidates.sort(key=lambda item: item[0], reverse=True)
            top_val = candidates[0][0]
            near_best = [act for val, act in candidates if val >= top_val - 0.05]
            chosen_payload = self._rng.choice(near_best)

        return self.apply_action("bot", chosen_payload)

    def bot_step(self) -> dict[str, Any] | None:
        if not self.is_bot_turn():
            return None
        if self._pending_choice is not None:
            if self._pending_choice["kind"] == "gift":
                return self._bot_choose_gift()
            return self._bot_choose_competition()
        return self._bot_choose_token_action()

    # ------------------------------------------------------------------
    # Serialization (STRICT ZERO-LEAK!)
    # ------------------------------------------------------------------

    def _serialize_pending_choice(self) -> dict[str, Any] | None:
        if self._pending_choice is None:
            return None
        kind = self._pending_choice["kind"]
        if kind == "gift":
            return {
                "kind": "gift",
                "offerer": self._pending_choice["offerer"],
                "chooser": self._pending_choice["chooser"],
                "cards": [c.as_dict() for c in self._pending_choice["cards"]],
            }
        return {
            "kind": "competition",
            "offerer": self._pending_choice["offerer"],
            "chooser": self._pending_choice["chooser"],
            "pair_a": [c.as_dict() for c in self._pending_choice["pair_a"]],
            "pair_b": [c.as_dict() for c in self._pending_choice["pair_b"]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        totals = self._favor_totals()
        h_muses, h_pts = totals["human"]
        b_muses, b_pts = totals["bot"]
        if self.finished:
            if self.winner == "human":
                summary_text = f"玩家赢得花见小路（{h_muses} 花魁 / {h_pts} 魅力 vs {b_muses} 花魁 / {b_pts} 魅力）"
            elif self.winner == "bot":
                summary_text = f"星灵赢得花见小路（{b_muses} 花魁 / {b_pts} 魅力 vs {h_muses} 花魁 / {h_pts} 魅力）"
            else:
                summary_text = f"花见小路平局（双方各 {h_muses} 花魁 / {h_pts} 魅力）"
        else:
            summary_text = f"第 {self.round_number} 轮进行中（玩家 {h_pts} 魅力 vs 星灵 {b_pts} 魅力）"

        return {
            "game_type": self.GAME_TYPE,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "reason": self.win_reason,
            "summary_text": summary_text,
            "rounds_played": self.round_number,
            "move_count": self.move_count,
            "scores": {"human": h_pts, "bot": b_pts},
            "muses_won": {"human": h_muses, "bot": b_muses},
        }

    def to_dict(self, viewer_id: str = "human") -> dict[str, Any]:
        viewer = viewer_id if viewer_id in VALID_ACTORS else "spectator"
        totals = self._favor_totals()

        muses_payload: list[dict[str, Any]] = []
        for idx, spec in enumerate(MUSE_SPECS):
            muses_payload.append(
                {
                    **spec.as_dict(),
                    "favor": self.favor[idx],
                    "human_gifts": [c.as_dict() for c in self._players["human"].gifts[idx]],
                    "bot_gifts": [c.as_dict() for c in self._players["bot"].gifts[idx]],
                    "human_gift_count": len(self._players["human"].gifts[idx]),
                    "bot_gift_count": len(self._players["bot"].gifts[idx]),
                }
            )

        players_payload: dict[str, dict[str, Any]] = {}
        for actor in ("human", "bot"):
            st = self._players[actor]
            can_see_private = self.finished or viewer == actor
            muses_won, charm_pts = totals[actor]
            players_payload[actor] = {
                "actor_id": actor,
                "label": _actor_label(actor),
                "hand_count": len(st.hand),
                "hand": [c.as_dict() for c in st.hand] if can_see_private else None,
                "tokens": {tok: not st.tokens_used[tok] for tok in VALID_TOKENS},
                "tokens_used": dict(st.tokens_used),
                "has_secret": st.secret is not None,
                "secret": st.secret.as_dict() if (can_see_private and st.secret is not None) else None,
                "discard_count": len(st.discarded),
                "discarded": [c.as_dict() for c in st.discarded] if can_see_private else None,
                "muses_won": muses_won,
                "charm_points": charm_pts,
            }

        my_hand = players_payload[viewer]["hand"] if viewer in VALID_ACTORS else None

        return {
            "game_type": self.GAME_TYPE,
            "game_kind": self.GAME_KIND,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "viewer_id": viewer,
            "phase": self.phase,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "win_reason": self.win_reason,
            "turn": self.turn,
            "is_bot_turn": self.is_bot_turn(),
            "move_count": self.move_count,
            "status_text": self.status_text,
            "round_number": self.round_number,
            "max_rounds": self.max_rounds,
            "round_starter": self.round_starter,
            "deck_count": len(self._deck),
            "removed_card": (
                self._removed_card.as_dict()
                if (self.finished and self._removed_card is not None)
                else None
            ),
            "muses": muses_payload,
            "players": players_payload,
            "my_hand": my_hand,
            "pending_choice": self._serialize_pending_choice(),
            "last_round_summary": self.last_round_summary,
            "round_history": list(self.round_history),
            "events": list(self.events),
            "result_summary": self.get_result_summary(),
        }
