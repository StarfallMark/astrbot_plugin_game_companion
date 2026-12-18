"""《政变》 (Coup) — v0.20.0 Multiplayer Bluffing & Deduction Game Engine.

Authentic Coup rules:
- 15-card Court Deck: 3 copies each of Duke (公爵), Assassin (刺客),
  Captain (船长), Ambassador (大使), and Contessa (伯爵夫人).
- Each player starts with 2 hidden influence cards and 2 coins
  (1 coin for the first player in a 2-player match).
- Actions:
  * Basic (unchallengeable):
    - ``income`` (+1 coin, unblockable)
    - ``foreign_aid`` (+2 coins, blockable by Duke)
    - ``coup`` (-7 coins, unblockable, mandatory when coins >= 10)
  * Character (challengeable by any alive opponent; players may bluff!):
    - ``tax`` (Duke: +3 coins)
    - ``assassinate`` (Assassin: -3 coins, target loses 1 influence, blockable by Contessa)
    - ``steal`` (Captain: take up to 2 coins from target, blockable by Captain/Ambassador)
    - ``exchange`` (Ambassador: draw 2 from Court Deck, keep original hand size, return 2)
- Full reaction state machine: ``action`` -> ``response_challenge`` ->
  ``response_block`` -> ``response_block_challenge`` -> ``lose_influence`` / ``exchange_pick``.
- Failed challenge costs challenger 1 influence and swaps proven card back into deck
  for a fresh draw; successful challenge costs bluffer 1 influence and cancels action/block.
- Last surviving player wins!
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar

from .base import is_strict_int, normalize_difficulty, push_event

ROLES: tuple[str, ...] = (
    "duke",
    "assassin",
    "captain",
    "ambassador",
    "contessa",
)
ROLE_SET: frozenset[str] = frozenset(ROLES)
COPIES_PER_ROLE = 3
STARTING_INFLUENCE = 2
STARTING_COINS = 2
COUP_COST = 7
MANDATORY_COUP_COINS = 10
ASSASSINATE_COST = 3
PUBLIC_EVENT_LIMIT = 28

ROLE_META: dict[str, dict[str, str]] = {
    "duke": {
        "id": "duke",
        "name": "公爵",
        "action": "tax",
        "action_desc": "征税：获得 3 枚星币",
        "block_desc": "可反制【外援】",
    },
    "assassin": {
        "id": "assassin",
        "name": "刺客",
        "action": "assassinate",
        "action_desc": "暗杀：支付 3 币令目标失去 1 张势力",
        "block_desc": "无反制能力",
    },
    "captain": {
        "id": "captain",
        "name": "船长",
        "action": "steal",
        "action_desc": "窃取：从目标夺取至多 2 枚星币",
        "block_desc": "可反制【窃取】",
    },
    "ambassador": {
        "id": "ambassador",
        "name": "大使",
        "action": "exchange",
        "action_desc": "换牌：从宫廷牌堆摸 2 张并放回 2 张",
        "block_desc": "可反制【窃取】",
    },
    "contessa": {
        "id": "contessa",
        "name": "伯爵夫人",
        "action": "",
        "action_desc": "无主动行动",
        "block_desc": "可反制【暗杀】",
    },
}

ACTION_META: dict[str, dict[str, Any]] = {
    "income": {
        "name": "收入",
        "claimed_role": None,
        "block_roles": (),
        "needs_target": False,
        "cost": 0,
    },
    "foreign_aid": {
        "name": "外援",
        "claimed_role": None,
        "block_roles": ("duke",),
        "needs_target": False,
        "cost": 0,
    },
    "coup": {
        "name": "政变",
        "claimed_role": None,
        "block_roles": (),
        "needs_target": True,
        "cost": COUP_COST,
    },
    "tax": {
        "name": "征税",
        "claimed_role": "duke",
        "block_roles": (),
        "needs_target": False,
        "cost": 0,
    },
    "assassinate": {
        "name": "暗杀",
        "claimed_role": "assassin",
        "block_roles": ("contessa",),
        "needs_target": True,
        "cost": ASSASSINATE_COST,
    },
    "steal": {
        "name": "窃取",
        "claimed_role": "captain",
        "block_roles": ("captain", "ambassador"),
        "needs_target": True,
        "cost": 0,
    },
    "exchange": {
        "name": "换牌",
        "claimed_role": "ambassador",
        "block_roles": (),
        "needs_target": False,
        "cost": 0,
    },
}


@dataclass(slots=True)
class CoupPlayer:
    """One noble seated at the Coup court."""

    id: str
    name: str
    is_ai: bool = False
    visitor_number: int | None = None
    persona: str = ""
    coins: int = STARTING_COINS
    alive_cards: list[str] = field(default_factory=list)
    revealed_cards: list[str] = field(default_factory=list)
    last_action: str = ""

    @property
    def alive(self) -> bool:
        return len(self.alive_cards) > 0


@dataclass(slots=True)
class PendingAction:
    """In-flight action awaiting challenges, blocks, or resolution."""

    actor_id: str
    action: str
    target_id: str | None = None
    claimed_role: str | None = None
    paid_coins: int = 0
    eligible_responders: list[str] = field(default_factory=list)
    passed_responders: set[str] = field(default_factory=set)
    blocker_id: str | None = None
    block_role: str | None = None


@dataclass(slots=True)
class PendingLose:
    """A player who must choose one of their 2 alive influence cards to lose."""

    player_id: str
    reason: str
    continuation: str


@dataclass(slots=True)
class PendingExchange:
    """Ambassador exchange state holding the player's temporary draw pool."""

    player_id: str
    pool: list[str]
    keep_count: int


def _parse_players(
    players: Sequence[Any],
    *,
    min_players: int,
    max_players: int,
    game_label: str,
) -> list[CoupPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")  # noqa: TRY004
    if not (min_players <= len(players) <= max_players):
        raise ValueError(f"{game_label}需要 {min_players} 到 {max_players} 名玩家")

    parsed: list[CoupPlayer] = []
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
            CoupPlayer(
                id=pid,
                name=name,
                is_ai=is_ai,
                visitor_number=visitor_number,
                persona=persona,
            )
        )
    return parsed


class CoupGame:
    """Server-authoritative 2–6 player 《政变》 (Coup) engine.

    Strict Zero-Leak Invariants:
    - Unrevealed influence cards (``alive_cards``) of other players are NEVER
      exposed in ``to_dict(viewer_id)`` until revealed or ``finished == True``.
    - ``_court_deck`` contents are NEVER exposed (only ``court_deck_count``).
    - During ``exchange_pick``, ``exchange_options`` is visible ONLY to the
      acting Ambassador (``viewer_id == pending_exchange.player_id``).
    """

    GAME_TYPE: ClassVar[str] = "coup"
    GAME_KIND: ClassVar[str] = "multi"
    TITLE_ZH: ClassVar[str] = "政变"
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

        self.players: list[CoupPlayer] = _parse_players(
            players,
            min_players=self.MIN_PLAYERS,
            max_players=self.MAX_PLAYERS,
            game_label=self.TITLE_ZH,
        )
        self._player_map: dict[str, CoupPlayer] = {p.id: p for p in self.players}
        self._rng: random.Random = random.Random(seed)

        self._court_deck: list[str] = []
        for role in ROLES:
            self._court_deck.extend([role] * COPIES_PER_ROLE)
        self._rng.shuffle(self._court_deck)

        for idx, p in enumerate(self.players):
            p.alive_cards = [self._court_deck.pop(), self._court_deck.pop()]
            p.revealed_cards = []
            # Official 2-player Coup rule: first player starts with 1 coin
            if len(self.players) == 2 and idx == 0:
                p.coins = 1
            else:
                p.coins = STARTING_COINS

        self.turn_index: int = 0
        self.round: int = 1
        self.phase: str = "action"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []

        self._pending_action: PendingAction | None = None
        self._pending_lose: PendingLose | None = None
        self._pending_exchange: PendingExchange | None = None

        first = self.players[self.turn_index]
        self.status_text = (
            f"宫廷政变开幕！轮到 {first.name} 选择行动（持有 {first.coins} 枚星币）。"
        )
        push_event(
            self.events,
            "game_start",
            f"政变开局（{len(self.players)} 人局），每人获发 2 张暗置势力卡。请 {first.name} 先手行动。",
            first_player=first.id,
        )

    # ------------------------------------------------------------------
    # V20 Multi Contract Queries
    # ------------------------------------------------------------------

    def _get_player(self, pid: str) -> CoupPlayer:
        player = self._player_map.get(str(pid or "").strip())
        if player is None:
            raise ValueError(f"未知的玩家编号：{pid}")
        return player

    def _resolve_viewer(self, viewer_id: str) -> CoupPlayer | None:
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

    def _alive_players(self) -> list[CoupPlayer]:
        return [p for p in self.players if p.alive]

    def current_turn_player_id(self) -> str | None:
        if self.finished:
            return None
        if self.phase == "action":
            return self.players[self.turn_index].id
        if self.phase == "lose_influence" and self._pending_lose is not None:
            return self._pending_lose.player_id
        if self.phase == "exchange_pick" and self._pending_exchange is not None:
            return self._pending_exchange.player_id
        pending = self.pending_player_ids()
        if len(pending) == 1:
            return pending[0]
        return None

    def pending_player_ids(self) -> list[str]:
        if self.finished:
            return []
        if self.phase == "action":
            return [self.players[self.turn_index].id]
        if self.phase == "lose_influence" and self._pending_lose is not None:
            return [self._pending_lose.player_id]
        if self.phase == "exchange_pick" and self._pending_exchange is not None:
            return [self._pending_exchange.player_id]
        if (
            self.phase
            in ("response_challenge", "response_block", "response_block_challenge")
            and self._pending_action is not None
        ):
            pa = self._pending_action
            return [
                pid
                for pid in pa.eligible_responders
                if pid not in pa.passed_responders and self._player_map[pid].alive
            ]
        return []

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
    # Action Dispatch & State Machine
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

        if self.phase == "action":
            return self._handle_main_action(player, action, payload)
        if self.phase == "response_challenge":
            return self._handle_action_challenge_response(player, action)
        if self.phase == "response_block":
            return self._handle_block_response(player, action, payload)
        if self.phase == "response_block_challenge":
            return self._handle_block_challenge_response(player, action)
        if self.phase == "lose_influence":
            return self._handle_lose_influence(player, action, payload)
        if self.phase == "exchange_pick":
            return self._handle_exchange_pick(player, action, payload)

        raise ValueError(f"当前阶段无法执行操作：{self.phase}")

    def _handle_main_action(
        self,
        actor: CoupPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if actor.id != self.players[self.turn_index].id:
            raise ValueError("当前不是你的行动回合")
        if action not in ACTION_META:
            raise ValueError(f"不支持的主行动：{action}")

        if actor.coins >= MANDATORY_COUP_COINS and action != "coup":
            raise ValueError(
                f"持有 {MANDATORY_COUP_COINS} 枚及以上星币时必须发动政变（coup）"
            )

        meta = ACTION_META[action]
        cost = int(meta["cost"])
        if actor.coins < cost:
            raise ValueError(f"星币不足：{meta['name']}需要 {cost} 枚星币")

        target: CoupPlayer | None = None
        if meta["needs_target"]:
            raw_target = str(
                payload.get("target_id") or payload.get("target") or ""
            ).strip()
            if not raw_target:
                raise ValueError(f"{meta['name']}必须指定目标玩家（target_id）")
            target = self._get_player(raw_target)
            if target.id == actor.id:
                raise ValueError("不能以自己作为目标")
            if not target.alive:
                raise ValueError("目标玩家已经出局")

        self.move_count += 1
        actor.last_action = action

        if action == "income":
            actor.coins += 1
            push_event(
                self.events,
                "income",
                f"{actor.name} 领取【收入】+1 星币（现有 {actor.coins} 币）。",
                actor=actor.id,
            )
            self._advance_turn()
            return {"ok": True, "action": "income", "actor": actor.id, "phase": self.phase}

        if action == "coup":
            assert target is not None
            actor.coins -= COUP_COST
            push_event(
                self.events,
                "coup",
                f"{actor.name} 支付 7 币对 {target.name} 发动【政变】！不可反制与质疑！",
                actor=actor.id,
                target=target.id,
            )
            self._prompt_lose_influence(
                target,
                reason=f"遭到 {actor.name} 的【政变】打击",
                continuation="next_turn",
            )
            return {
                "ok": True,
                "action": "coup",
                "actor": actor.id,
                "target_id": target.id,
                "phase": self.phase,
            }

        if action == "foreign_aid":
            responders = [p.id for p in self._alive_players() if p.id != actor.id]
            self._pending_action = PendingAction(
                actor_id=actor.id,
                action="foreign_aid",
                eligible_responders=responders,
            )
            self.phase = "response_block"
            self.status_text = (
                f"{actor.name} 声明【外援】（+2 币），其他玩家可选择放行或宣称【公爵】反制。"
            )
            push_event(
                self.events,
                "declare_action",
                f"{actor.name} 声明【外援】（+2 星币），等待反制回应。",
                actor=actor.id,
                action_type="foreign_aid",
            )
            return {
                "ok": True,
                "action": "foreign_aid",
                "actor": actor.id,
                "phase": self.phase,
            }

        # Character actions: tax, assassinate, steal, exchange
        claimed_role = str(meta["claimed_role"])
        paid = 0
        if action == "assassinate":
            actor.coins -= ASSASSINATE_COST
            paid = ASSASSINATE_COST

        responders = [p.id for p in self._alive_players() if p.id != actor.id]
        self._pending_action = PendingAction(
            actor_id=actor.id,
            action=action,
            target_id=target.id if target is not None else None,
            claimed_role=claimed_role,
            paid_coins=paid,
            eligible_responders=responders,
        )
        self.phase = "response_challenge"
        role_zh = ROLE_META[claimed_role]["name"]
        target_str = f"对 {target.name} " if target is not None else ""
        self.status_text = (
            f"{actor.name} 宣称【{role_zh}】{target_str}发动【{meta['name']}】！"
            "其他玩家可放行或提出质疑。"
        )
        push_event(
            self.events,
            "declare_action",
            f"{actor.name} 宣称【{role_zh}】{target_str}发动【{meta['name']}】。",
            actor=actor.id,
            action_type=action,
            claimed_role=claimed_role,
            target=target.id if target is not None else None,
        )
        return {
            "ok": True,
            "action": action,
            "actor": actor.id,
            "target_id": target.id if target is not None else None,
            "claimed_role": claimed_role,
            "phase": self.phase,
        }

    def _handle_action_challenge_response(
        self,
        responder: CoupPlayer,
        action: str,
    ) -> dict[str, Any]:
        pa = self._pending_action
        if pa is None or responder.id not in pa.eligible_responders:
            raise ValueError("你当前不在回应名单中")
        if responder.id in pa.passed_responders:
            raise ValueError("你已经选择放行")
        if action not in ("pass", "allow", "challenge"):
            raise ValueError("质疑回应阶段仅支持 pass 或 challenge")

        self.move_count += 1
        if action in ("pass", "allow"):
            pa.passed_responders.add(responder.id)
            remaining = self.pending_player_ids()
            if not remaining:
                push_event(
                    self.events,
                    "challenge_passed",
                    f"全员放行了 {self._player_map[pa.actor_id].name} 的【{ACTION_META[pa.action]['name']}】。",
                    action_type=pa.action,
                )
                self._after_action_unchallenged()
            return {
                "ok": True,
                "action": "pass",
                "actor": responder.id,
                "phase": self.phase,
            }

        # Challenge!
        actor = self._player_map[pa.actor_id]
        claimed_role = str(pa.claimed_role)
        role_zh = ROLE_META[claimed_role]["name"]

        if claimed_role in actor.alive_cards:
            # Actor proves the role -> challenge FAILS!
            self._swap_proven_card(actor, claimed_role)
            push_event(
                self.events,
                "challenge_fail",
                (
                    f"{responder.name} 质疑失败！{actor.name} 亮出真正的【{role_zh}】"
                    f"并换回一张新卡，{responder.name} 必须失去 1 张势力！"
                ),
                actor=responder.id,
                target=actor.id,
                proven_role=claimed_role,
            )
            self._prompt_lose_influence(
                responder,
                reason=f"质疑 {actor.name} 的【{role_zh}】失败",
                continuation="after_action_challenge_fail",
            )
            return {
                "ok": True,
                "action": "challenge",
                "actor": responder.id,
                "challenge_succeeded": False,
                "phase": self.phase,
            }

        # Actor did NOT have the role -> challenge SUCCEEDS!
        if pa.paid_coins > 0:
            actor.coins += pa.paid_coins
            pa.paid_coins = 0
        push_event(
            self.events,
            "challenge_success",
            (
                f"{responder.name} 质疑成功！{actor.name} 根本没有【{role_zh}】，"
                f"行动取消且 {actor.name} 必须失去 1 张势力！"
            ),
            actor=responder.id,
            target=actor.id,
            claimed_role=claimed_role,
        )
        self._pending_action = None
        self._prompt_lose_influence(
            actor,
            reason=f"吹牛宣称【{role_zh}】被 {responder.name} 识破",
            continuation="next_turn",
        )
        return {
            "ok": True,
            "action": "challenge",
            "actor": responder.id,
            "challenge_succeeded": True,
            "phase": self.phase,
        }

    def _after_action_unchallenged(self) -> None:
        pa = self._pending_action
        if pa is None:
            self._advance_turn()
            return

        # If target already died (e.g. target challenged and lost their last card!)
        if pa.target_id is not None and not self._player_map[pa.target_id].alive:
            self._pending_action = None
            self._advance_turn()
            return

        block_roles = ACTION_META[pa.action]["block_roles"]
        if block_roles:
            # Assassinate & Steal can ONLY be blocked by their target!
            if pa.action in ("assassinate", "steal") and pa.target_id is not None:
                pa.eligible_responders = [pa.target_id]
            else:
                pa.eligible_responders = [
                    p.id for p in self._alive_players() if p.id != pa.actor_id
                ]
            pa.passed_responders.clear()
            self.phase = "response_block"
            allowed_zh = "/".join(ROLE_META[r]["name"] for r in block_roles)
            if pa.target_id is not None:
                tname = self._player_map[pa.target_id].name
                self.status_text = (
                    f"{tname} 可选择放行，或宣称【{allowed_zh}】反制【{ACTION_META[pa.action]['name']}】。"
                )
            else:
                self.status_text = (
                    f"可选择放行或宣称【{allowed_zh}】反制【{ACTION_META[pa.action]['name']}】。"
                )
            return

        self._execute_pending_action()

    def _handle_block_response(
        self,
        responder: CoupPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        pa = self._pending_action
        if pa is None or responder.id not in pa.eligible_responders:
            raise ValueError("你当前不在反制回应名单中")
        if responder.id in pa.passed_responders:
            raise ValueError("你已经选择放行")
        if action not in ("pass", "allow", "block"):
            raise ValueError("反制阶段仅支持 pass 或 block")

        self.move_count += 1
        if action in ("pass", "allow"):
            pa.passed_responders.add(responder.id)
            if not self.pending_player_ids():
                self._execute_pending_action()
            return {
                "ok": True,
                "action": "pass",
                "actor": responder.id,
                "phase": self.phase,
            }

        allowed_roles: tuple[str, ...] = ACTION_META[pa.action]["block_roles"]
        raw_role = str(payload.get("role") or "").strip().lower()
        if not raw_role:
            if len(allowed_roles) == 1:
                block_role = allowed_roles[0]
            else:
                raise ValueError(
                    f"反制【{ACTION_META[pa.action]['name']}】需指明角色：{' 或 '.join(allowed_roles)}"
                )
        else:
            if raw_role not in allowed_roles:
                raise ValueError(
                    f"角色 {raw_role} 无法反制【{ACTION_META[pa.action]['name']}】"
                )
            block_role = raw_role

        pa.blocker_id = responder.id
        pa.block_role = block_role
        pa.eligible_responders = [
            p.id for p in self._alive_players() if p.id != responder.id
        ]
        pa.passed_responders.clear()
        self.phase = "response_block_challenge"

        role_zh = ROLE_META[block_role]["name"]
        self.status_text = (
            f"{responder.name} 宣称【{role_zh}】反制了【{ACTION_META[pa.action]['name']}】！"
            "其他玩家可放行或质疑该反制。"
        )
        push_event(
            self.events,
            "declare_block",
            f"{responder.name} 宣称【{role_zh}】反制了 {self._player_map[pa.actor_id].name} 的【{ACTION_META[pa.action]['name']}】！",
            actor=responder.id,
            block_role=block_role,
            action_type=pa.action,
        )
        return {
            "ok": True,
            "action": "block",
            "actor": responder.id,
            "block_role": block_role,
            "phase": self.phase,
        }

    def _handle_block_challenge_response(
        self,
        responder: CoupPlayer,
        action: str,
    ) -> dict[str, Any]:
        pa = self._pending_action
        if pa is None or responder.id not in pa.eligible_responders:
            raise ValueError("你当前不在反制质疑名单中")
        if responder.id in pa.passed_responders:
            raise ValueError("你已经选择放行")
        if action not in ("pass", "allow", "challenge"):
            raise ValueError("反制质疑阶段仅支持 pass 或 challenge")

        self.move_count += 1
        blocker = self._player_map[str(pa.blocker_id)]
        block_role = str(pa.block_role)
        role_zh = ROLE_META[block_role]["name"]

        if action in ("pass", "allow"):
            pa.passed_responders.add(responder.id)
            if not self.pending_player_ids():
                push_event(
                    self.events,
                    "block_succeeded",
                    f"{blocker.name} 的【{role_zh}】反制生效，【{ACTION_META[pa.action]['name']}】被成功拦下！",
                    actor=blocker.id,
                    block_role=block_role,
                    action_type=pa.action,
                )
                self._pending_action = None
                self._advance_turn()
            return {
                "ok": True,
                "action": "pass",
                "actor": responder.id,
                "phase": self.phase,
            }

        # Challenge the block!
        if block_role in blocker.alive_cards:
            # Blocker proves role -> block succeeds & challenger loses influence!
            self._swap_proven_card(blocker, block_role)
            push_event(
                self.events,
                "block_challenge_fail",
                (
                    f"{responder.name} 质疑反制失败！{blocker.name} 亮出真正的【{role_zh}】"
                    f"并换新卡，反制生效且 {responder.name} 失去 1 张势力！"
                ),
                actor=responder.id,
                target=blocker.id,
                proven_role=block_role,
            )
            self._pending_action = None
            self._prompt_lose_influence(
                responder,
                reason=f"质疑 {blocker.name} 的【{role_zh}】反制失败",
                continuation="next_turn",
            )
            return {
                "ok": True,
                "action": "challenge",
                "actor": responder.id,
                "challenge_succeeded": False,
                "phase": self.phase,
            }

        # Fake block caught! Blocker loses 1 influence, then original action executes!
        push_event(
            self.events,
            "block_challenge_success",
            (
                f"{responder.name} 识破了 {blocker.name} 的虚假【{role_zh}】反制！"
                f"{blocker.name} 失去 1 张势力，原行动将继续生效！"
            ),
            actor=responder.id,
            target=blocker.id,
            block_role=block_role,
        )
        self._prompt_lose_influence(
            blocker,
            reason=f"虚假宣称【{role_zh}】反制被 {responder.name} 识破",
            continuation="execute_action_after_block_fail",
        )
        return {
            "ok": True,
            "action": "challenge",
            "actor": responder.id,
            "challenge_succeeded": True,
            "phase": self.phase,
        }

    def _execute_pending_action(self) -> None:
        pa = self._pending_action
        if pa is None:
            self._advance_turn()
            return

        actor = self._player_map[pa.actor_id]
        target = self._player_map[pa.target_id] if pa.target_id is not None else None
        act = pa.action
        self._pending_action = None

        if act == "foreign_aid":
            actor.coins += 2
            push_event(
                self.events,
                "foreign_aid",
                f"{actor.name} 的【外援】生效，+2 星币（现有 {actor.coins} 币）。",
                actor=actor.id,
            )
            self._advance_turn()
            return

        if act == "tax":
            actor.coins += 3
            push_event(
                self.events,
                "tax",
                f"{actor.name} 的【征税】生效，+3 星币（现有 {actor.coins} 币）。",
                actor=actor.id,
            )
            self._advance_turn()
            return

        if act == "steal":
            assert target is not None
            if not target.alive:
                self._advance_turn()
                return
            stolen = min(2, target.coins)
            target.coins -= stolen
            actor.coins += stolen
            push_event(
                self.events,
                "steal",
                f"{actor.name} 从 {target.name} 窃取了 {stolen} 枚星币！",
                actor=actor.id,
                target=target.id,
                amount=stolen,
            )
            self._advance_turn()
            return

        if act == "assassinate":
            assert target is not None
            if not target.alive:
                self._advance_turn()
                return
            push_event(
                self.events,
                "assassinate_hit",
                f"{actor.name} 的【暗杀】命中 {target.name}！",
                actor=actor.id,
                target=target.id,
            )
            self._prompt_lose_influence(
                target,
                reason=f"遭到 {actor.name} 的【暗杀】命中",
                continuation="next_turn",
            )
            return

        if act == "exchange":
            draw_count = min(2, len(self._court_deck))
            drawn = [self._court_deck.pop() for _ in range(draw_count)]
            pool = list(actor.alive_cards) + drawn
            self._pending_exchange = PendingExchange(
                player_id=actor.id,
                pool=pool,
                keep_count=len(actor.alive_cards),
            )
            self.phase = "exchange_pick"
            self.status_text = (
                f"{actor.name} 发动【大使换牌】，从 {len(pool)} 张候选势力卡中保留 {len(actor.alive_cards)} 张。"
            )
            push_event(
                self.events,
                "exchange_draw",
                f"{actor.name} 从宫廷牌堆摸取 {draw_count} 张牌进行换牌抉择。",
                actor=actor.id,
                draw_count=draw_count,
            )
            return

        self._advance_turn()

    def _swap_proven_card(self, player: CoupPlayer, role: str) -> None:
        player.alive_cards.remove(role)
        self._court_deck.append(role)
        self._rng.shuffle(self._court_deck)
        if self._court_deck:
            player.alive_cards.append(self._court_deck.pop())

    def _prompt_lose_influence(
        self,
        player: CoupPlayer,
        *,
        reason: str,
        continuation: str,
    ) -> None:
        if not player.alive:
            self._resume_continuation(continuation)
            return

        # If the player only has 1 alive card left, reveal it automatically (no choice exists)
        if len(player.alive_cards) == 1:
            lost = player.alive_cards.pop(0)
            player.revealed_cards.append(lost)
            role_zh = ROLE_META[lost]["name"]
            push_event(
                self.events,
                "lose_influence",
                f"{player.name} 因{reason}翻开最后一张势力【{role_zh}】，惨遭出局！",
                actor=player.id,
                role=lost,
                eliminated=True,
            )
            if self._check_winner():
                return
            self._resume_continuation(continuation)
            return

        self._pending_lose = PendingLose(
            player_id=player.id,
            reason=reason,
            continuation=continuation,
        )
        self.phase = "lose_influence"
        self.status_text = f"{player.name} 因{reason}，请选择要放弃亮出的 1 张势力卡。"

    def _handle_lose_influence(
        self,
        player: CoupPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        if self._pending_lose is None or player.id != self._pending_lose.player_id:
            raise ValueError("当前不是你的弃置势力回合")
        if action not in ("lose_influence", "lose", "discard", "reveal"):
            raise ValueError("当前阶段仅支持 lose_influence")

        raw_idx = payload.get("card_index")
        if raw_idx is None:
            raw_idx = payload.get("index")

        chosen_idx: int
        if raw_idx is not None:
            if not is_strict_int(raw_idx):
                raise ValueError("势力卡索引必须是整数")
            chosen_idx = int(raw_idx)
            if not (0 <= chosen_idx < len(player.alive_cards)):
                raise ValueError("势力卡索引超出范围")
        else:
            raw_role = str(payload.get("role") or "").strip().lower()
            if raw_role not in player.alive_cards:
                raise ValueError("请指定有效的 card_index 或已持有的 role")
            chosen_idx = player.alive_cards.index(raw_role)

        self.move_count += 1
        pending_lose = self._pending_lose
        self._pending_lose = None

        lost = player.alive_cards.pop(chosen_idx)
        player.revealed_cards.append(lost)
        role_zh = ROLE_META[lost]["name"]
        push_event(
            self.events,
            "lose_influence",
            f"{player.name} 放弃并亮出了【{role_zh}】（剩余 {len(player.alive_cards)} 张暗置势力）。",
            actor=player.id,
            role=lost,
            eliminated=not player.alive,
        )

        if not self._check_winner():
            self._resume_continuation(pending_lose.continuation)

        return {
            "ok": True,
            "action": "lose_influence",
            "actor": player.id,
            "lost_role": lost,
            "phase": self.phase,
        }

    def _resume_continuation(self, continuation: str) -> None:
        if self.finished:
            return
        if continuation == "after_action_challenge_fail":
            self._after_action_unchallenged()
            return
        if continuation == "execute_action_after_block_fail":
            self._execute_pending_action()
            return
        self._pending_action = None
        self._advance_turn()

    def _handle_exchange_pick(
        self,
        player: CoupPlayer,
        action: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        pe = self._pending_exchange
        if pe is None or player.id != pe.player_id:
            raise ValueError("当前不是你的大使换牌回合")
        if action not in ("exchange_pick", "keep", "choose_cards"):
            raise ValueError("当前阶段仅支持 exchange_pick")

        raw_indices = payload.get("keep_indices")
        indices: list[int]
        if raw_indices is not None:
            if not isinstance(raw_indices, Sequence) or isinstance(
                raw_indices, (str, bytes)
            ):
                raise ValueError("keep_indices 必须是索引列表")
            if len(raw_indices) != pe.keep_count:
                raise ValueError(f"必须恰好选择保留 {pe.keep_count} 张卡")
            indices = []
            for x in raw_indices:
                if not is_strict_int(x):
                    raise ValueError("keep_indices 元素必须是整数")
                ix = int(x)
                if not (0 <= ix < len(pe.pool)) or ix in indices:
                    raise ValueError("keep_indices 包含越界或重复索引")
                indices.append(ix)
        else:
            raw_roles = payload.get("keep_roles")
            if not isinstance(raw_roles, Sequence) or isinstance(
                raw_roles, (str, bytes)
            ):
                raise ValueError("请提供 keep_indices 或 keep_roles")
            if len(raw_roles) != pe.keep_count:
                raise ValueError(f"必须恰好选择保留 {pe.keep_count} 张卡")
            used: set[int] = set()
            indices = []
            for r in raw_roles:
                rn = str(r or "").strip().lower()
                found = -1
                for i, card in enumerate(pe.pool):
                    if i not in used and card == rn:
                        found = i
                        break
                if found < 0:
                    raise ValueError(f"候选池中不存在可保留的角色：{rn}")
                used.add(found)
                indices.append(found)

        self.move_count += 1
        keep_set = set(indices)
        kept = [pe.pool[i] for i in indices]
        returned = [c for i, c in enumerate(pe.pool) if i not in keep_set]

        player.alive_cards = kept
        self._court_deck.extend(returned)
        self._rng.shuffle(self._court_deck)
        self._pending_exchange = None

        push_event(
            self.events,
            "exchange_done",
            f"{player.name} 完成了【大使换牌】，将 {len(returned)} 张牌洗回宫廷牌堆。",
            actor=player.id,
            returned_count=len(returned),
        )
        self._advance_turn()
        return {
            "ok": True,
            "action": "exchange_pick",
            "actor": player.id,
            "kept_count": len(kept),
            "phase": self.phase,
        }

    def _check_winner(self) -> bool:
        survivors = self._alive_players()
        if len(survivors) <= 1:
            self.finished = True
            self.phase = "finished"
            self._pending_action = None
            self._pending_lose = None
            self._pending_exchange = None
            if len(survivors) == 1:
                w = survivors[0]
                self.winner = w.id
                self.winner_ids = [w.id]
                self.status_text = (
                    f"政变落幕！{w.name} 成为最后掌权者（剩余 {len(w.alive_cards)} 张势力，{w.coins} 星币）！"
                )
            else:
                self.winner = "draw"
                self.winner_ids = []
                self.status_text = "政变落幕！全员同归于尽。"
            push_event(
                self.events,
                "game_over",
                self.status_text,
                winner=self.winner,
                winner_ids=list(self.winner_ids),
            )
            return True
        return False

    def _advance_turn(self) -> None:
        if self._check_winner():
            return
        n = len(self.players)
        for step in range(1, n + 1):
            nxt = (self.turn_index + step) % n
            if self.players[nxt].alive:
                if nxt <= self.turn_index:
                    self.round += 1
                self.turn_index = nxt
                break
        self.phase = "action"
        cur = self.players[self.turn_index]
        must = "（≥10 币，必须发动政变！）" if cur.coins >= MANDATORY_COUP_COINS else ""
        self.status_text = f"第 {self.round} 轮：轮到 {cur.name} 行动（持有 {cur.coins} 星币）{must}。"

    # ------------------------------------------------------------------
    # Smart Bluffing & Probability-Tracking AI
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
        if self.phase == "action":
            return self.apply_action(target, self._ai_choose_main_action(player))
        if self.phase == "response_challenge":
            return self.apply_action(
                target, self._ai_choose_challenge_response(player, is_block=False)
            )
        if self.phase == "response_block":
            return self.apply_action(target, self._ai_choose_block_response(player))
        if self.phase == "response_block_challenge":
            return self.apply_action(
                target, self._ai_choose_challenge_response(player, is_block=True)
            )
        if self.phase == "lose_influence":
            idx = self._ai_choose_lose_index(player)
            return self.apply_action(
                target, {"action": "lose_influence", "card_index": idx}
            )
        if self.phase == "exchange_pick":
            keep = self._ai_choose_exchange_keep(player)
            return self.apply_action(
                target, {"action": "exchange_pick", "keep_indices": keep}
            )
        return None

    def _ai_seen_role_counts(self, viewer: CoupPlayer) -> dict[str, int]:
        counts = {r: 0 for r in ROLES}
        for p in self.players:
            for r in p.revealed_cards:
                counts[r] += 1
        for r in viewer.alive_cards:
            counts[r] += 1
        return counts

    def _ai_pick_threat_target(
        self,
        actor: CoupPlayer,
        *,
        prefer_rich: bool = False,
    ) -> CoupPlayer:
        opponents = [p for p in self._alive_players() if p.id != actor.id]
        if prefer_rich:
            rich = [p for p in opponents if p.coins > 0]
            if rich:
                opponents = rich
        if self.difficulty == "easy" and self._rng.random() < 0.35:
            return self._rng.choice(opponents)

        def threat_key(p: CoupPlayer) -> tuple[int, int, float]:
            if prefer_rich:
                return (min(2, p.coins), p.coins + len(p.alive_cards) * 2, self._rng.random())
            return (len(p.alive_cards) * 5 + p.coins, p.coins, self._rng.random())

        return max(opponents, key=threat_key)

    def _ai_role_value(self, role: str, player: CoupPlayer) -> float:
        alive_opps = [p for p in self._alive_players() if p.id != player.id]
        max_opp_coins = max((p.coins for p in alive_opps), default=0)
        rich_opps = sum(1 for p in alive_opps if p.coins >= 2)
        if role == "duke":
            return 4.6 if player.coins < 7 else 3.4
        if role == "assassin":
            return 4.2 if player.coins >= 3 else 3.3
        if role == "captain":
            return 4.3 if rich_opps > 0 else 2.6
        if role == "contessa":
            return 4.1 if max_opp_coins >= 3 else 2.2
        # ambassador
        return 3.1 if len(alive_opps) >= 2 else 2.7

    def _ai_choose_main_action(self, actor: CoupPlayer) -> dict[str, Any]:
        # Mandatory coup at >= 10 coins
        if actor.coins >= MANDATORY_COUP_COINS:
            target = self._ai_pick_threat_target(actor)
            return {"action": "coup", "target_id": target.id}

        # Strong coup at >= 7 coins
        if actor.coins >= COUP_COST:
            coup_prob = {"easy": 0.72, "normal": 0.90, "hard": 0.97}[self.difficulty]
            if self._rng.random() < coup_prob or len(self._alive_players()) == 2:
                target = self._ai_pick_threat_target(actor)
                return {"action": "coup", "target_id": target.id}

        seen = self._ai_seen_role_counts(actor)
        opponents = [p for p in self._alive_players() if p.id != actor.id]
        rich_opps = [p for p in opponents if p.coins >= 2]
        bluff_rate = {"easy": 0.14, "normal": 0.24, "hard": 0.30}[self.difficulty]

        # Honest strong moves first
        if (
            "assassin" in actor.alive_cards
            and actor.coins >= ASSASSINATE_COST
            and self._rng.random() < 0.80
        ):
            target = self._ai_pick_threat_target(actor)
            return {"action": "assassinate", "target_id": target.id}

        if "duke" in actor.alive_cards and self._rng.random() < 0.78:
            return {"action": "tax"}

        if "captain" in actor.alive_cards and rich_opps and self._rng.random() < 0.72:
            target = self._ai_pick_threat_target(actor, prefer_rich=True)
            return {"action": "steal", "target_id": target.id}

        # Avoid infinite exchange loops: only exchange if didn't just exchange and move_count reasonable
        if (
            "ambassador" in actor.alive_cards
            and actor.last_action != "exchange"
            and self.move_count < 100
            and len(self._court_deck) >= 2
            and self._rng.random() < 0.28
        ):
            return {"action": "exchange"}

        # Smart bluffs (only if all 3 copies of the role aren't already accounted for!)
        if self._rng.random() < bluff_rate:
            candidates: list[dict[str, Any]] = []
            if seen["duke"] < COPIES_PER_ROLE:
                candidates.append({"action": "tax"})
                candidates.append({"action": "tax"})
            if seen["captain"] < COPIES_PER_ROLE and rich_opps:
                target = self._ai_pick_threat_target(actor, prefer_rich=True)
                candidates.append({"action": "steal", "target_id": target.id})
            if (
                seen["assassin"] < COPIES_PER_ROLE
                and actor.coins >= ASSASSINATE_COST
                and self.difficulty != "easy"
            ):
                target = self._ai_pick_threat_target(actor)
                candidates.append({"action": "assassinate", "target_id": target.id})
            if candidates:
                return self._rng.choice(candidates)

        # Safe fallback: foreign_aid when few Dukes remain unseen, else income
        fa_prob = 0.75 if seen["duke"] >= 2 else 0.45
        if self._rng.random() < fa_prob:
            return {"action": "foreign_aid"}
        return {"action": "income"}

    def _ai_choose_challenge_response(
        self,
        responder: CoupPlayer,
        *,
        is_block: bool,
    ) -> dict[str, Any]:
        pa = self._pending_action
        if pa is None:
            return {"action": "pass"}
        claimed_role = str(pa.block_role if is_block else pa.claimed_role)
        seen = self._ai_seen_role_counts(responder)

        # 100% mathematical proof of bluff!
        if seen.get(claimed_role, 0) >= COPIES_PER_ROLE:
            catch_prob = 0.70 if self.difficulty == "easy" else 1.0
            if self._rng.random() < catch_prob:
                return {"action": "challenge"}
            return {"action": "pass"}

        # Base suspicion probability from seen copies
        base = {0: 0.06, 1: 0.14, 2: 0.34}.get(seen.get(claimed_role, 0), 0.10)
        if not is_block and pa.action == "assassinate" and pa.target_id == responder.id:
            if "contessa" not in responder.alive_cards:
                # If facing assassination with 1 life and no Contessa, consider challenging
                base += 0.28 if len(responder.alive_cards) == 1 else 0.14
        elif not is_block and pa.action == "steal" and pa.target_id == responder.id:
            base += 0.10
        elif is_block and pa.actor_id == responder.id:
            # Original actor is slightly more motivated to challenge a block on their own action
            base += 0.14 if pa.action == "assassinate" else 0.08

        if len(responder.alive_cards) == 1 and not (
            not is_block and pa.action == "assassinate" and pa.target_id == responder.id
        ):
            base *= 0.55

        if self.difficulty == "easy":
            base *= 0.7
        elif self.difficulty == "hard":
            base *= 1.15

        if self._rng.random() < min(0.75, base):
            return {"action": "challenge"}
        return {"action": "pass"}

    def _ai_choose_block_response(self, responder: CoupPlayer) -> dict[str, Any]:
        pa = self._pending_action
        if pa is None:
            return {"action": "pass"}
        allowed: tuple[str, ...] = ACTION_META[pa.action]["block_roles"]
        owned_blockers = [r for r in allowed if r in responder.alive_cards]

        if owned_blockers:
            if pa.action == "assassinate":
                return {"action": "block", "role": owned_blockers[0]}
            if pa.action == "steal":
                return {"action": "block", "role": owned_blockers[0]}
            # foreign_aid -> Duke usually blocks!
            if self._rng.random() < (0.65 if self.difficulty == "easy" else 0.90):
                return {"action": "block", "role": owned_blockers[0]}
            return {"action": "pass"}

        # Desperation Contessa bluff when assassinated on last life!
        seen = self._ai_seen_role_counts(responder)
        if (
            pa.action == "assassinate"
            and pa.target_id == responder.id
            and seen["contessa"] < COPIES_PER_ROLE
        ):
            if len(responder.alive_cards) == 1:
                bluff_p = {"easy": 0.45, "normal": 0.85, "hard": 0.95}[self.difficulty]
            else:
                bluff_p = {"easy": 0.10, "normal": 0.22, "hard": 0.30}[self.difficulty]
            if self._rng.random() < bluff_p:
                return {"action": "block", "role": "contessa"}

        if (
            pa.action == "steal"
            and pa.target_id == responder.id
            and responder.coins >= 2
            and self.difficulty != "easy"
        ):
            best_bluff = min(allowed, key=lambda r: seen[r])
            if seen[best_bluff] < COPIES_PER_ROLE and self._rng.random() < 0.22:
                return {"action": "block", "role": best_bluff}

        if (
            pa.action == "foreign_aid"
            and seen["duke"] < COPIES_PER_ROLE
            and self.difficulty == "hard"
            and self._rng.random() < 0.16
        ):
            return {"action": "block", "role": "duke"}

        return {"action": "pass"}

    def _ai_choose_lose_index(self, player: CoupPlayer) -> int:
        if len(player.alive_cards) <= 1:
            return 0
        if self.difficulty == "easy" and self._rng.random() < 0.30:
            return self._rng.randrange(len(player.alive_cards))
        # Sacrifice the lowest-value role
        scores = [self._ai_role_value(r, player) for r in player.alive_cards]
        return 0 if scores[0] <= scores[1] else 1

    def _ai_choose_exchange_keep(self, player: CoupPlayer) -> list[int]:
        pe = self._pending_exchange
        assert pe is not None
        indexed = list(enumerate(pe.pool))
        if self.difficulty == "easy":
            self._rng.shuffle(indexed)
            return sorted(i for i, _ in indexed[: pe.keep_count])

        # Greedy diverse high-value selection
        chosen: list[int] = []
        chosen_roles: set[str] = set()
        for _ in range(pe.keep_count):
            best_i = -1
            best_score = -1e9
            for i, role in indexed:
                if i in chosen:
                    continue
                val = self._ai_role_value(role, player)
                if role in chosen_roles:
                    val -= 0.85  # Prefer diverse capabilities
                if val > best_score:
                    best_score = val
                    best_i = i
            chosen.append(best_i)
            chosen_roles.add(pe.pool[best_i])
        return sorted(chosen)

    # ------------------------------------------------------------------
    # Serialization & Summary (Strict Zero-Leak)
    # ------------------------------------------------------------------

    def _valid_actions_for(self, viewer: CoupPlayer | None) -> list[str]:
        if self.finished or viewer is None or not viewer.alive:
            return []
        if viewer.id not in self.pending_player_ids():
            return []
        if self.phase == "action":
            if viewer.coins >= MANDATORY_COUP_COINS:
                return ["coup"]
            acts = ["income", "foreign_aid", "tax", "steal", "exchange"]
            if viewer.coins >= ASSASSINATE_COST:
                acts.append("assassinate")
            if viewer.coins >= COUP_COST:
                acts.append("coup")
            return acts
        if self.phase == "response_challenge":
            return ["pass", "challenge"]
        if self.phase == "response_block":
            return ["pass", "block"]
        if self.phase == "response_block_challenge":
            return ["pass", "challenge"]
        if self.phase == "lose_influence":
            return ["lose_influence"]
        if self.phase == "exchange_pick":
            return ["exchange_pick"]
        return []

    def to_dict(self, viewer_id: str = "") -> dict[str, Any]:
        viewer = self._resolve_viewer(viewer_id)
        vid = viewer.id if viewer is not None else ""
        pending = self.pending_player_ids()

        players_view: list[dict[str, Any]] = []
        for p in self.players:
            show_private = self.finished or (p.id == vid)
            cards_view: list[dict[str, Any]] = []
            for r in p.revealed_cards:
                cards_view.append(
                    {"revealed": True, "role": r, "role_zh": ROLE_META[r]["name"]}
                )
            for r in p.alive_cards:
                if show_private:
                    cards_view.append(
                        {"revealed": False, "role": r, "role_zh": ROLE_META[r]["name"]}
                    )
                else:
                    cards_view.append(
                        {"revealed": False, "role": None, "role_zh": "暗置势力"}
                    )
            players_view.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "alive": p.alive,
                    "coins": p.coins,
                    "influence_count": len(p.alive_cards),
                    "revealed_cards": list(p.revealed_cards),
                    "cards": cards_view,
                    "last_action": p.last_action,
                    "is_current": p.id == self.players[self.turn_index].id
                    and not self.finished,
                    "is_pending": p.id in pending,
                }
            )

        my_cards: list[dict[str, Any]] = []
        if viewer is not None:
            for idx, r in enumerate(viewer.alive_cards):
                my_cards.append(
                    {
                        "card_index": idx,
                        "role": r,
                        "role_zh": ROLE_META[r]["name"],
                        "revealed": False,
                    }
                )

        pending_action_view: dict[str, Any] | None = None
        if self._pending_action is not None:
            pa = self._pending_action
            pending_action_view = {
                "actor_id": pa.actor_id,
                "actor_name": self._player_map[pa.actor_id].name,
                "action": pa.action,
                "action_name": ACTION_META[pa.action]["name"],
                "target_id": pa.target_id,
                "target_name": (
                    self._player_map[pa.target_id].name
                    if pa.target_id is not None
                    else None
                ),
                "claimed_role": pa.claimed_role,
                "claimed_role_zh": (
                    ROLE_META[pa.claimed_role]["name"]
                    if pa.claimed_role is not None
                    else None
                ),
                "blocker_id": pa.blocker_id,
                "blocker_name": (
                    self._player_map[pa.blocker_id].name
                    if pa.blocker_id is not None
                    else None
                ),
                "block_role": pa.block_role,
                "block_role_zh": (
                    ROLE_META[pa.block_role]["name"]
                    if pa.block_role is not None
                    else None
                ),
                "allowed_block_roles": list(ACTION_META[pa.action]["block_roles"]),
                "eligible_responders": list(pa.eligible_responders),
                "passed_responders": sorted(pa.passed_responders),
            }

        pending_lose_view: dict[str, Any] | None = None
        if self._pending_lose is not None:
            pending_lose_view = {
                "player_id": self._pending_lose.player_id,
                "player_name": self._player_map[self._pending_lose.player_id].name,
                "reason": self._pending_lose.reason,
            }

        exchange_options: dict[str, Any] | None = None
        if (
            self.phase == "exchange_pick"
            and self._pending_exchange is not None
            and vid == self._pending_exchange.player_id
        ):
            pe = self._pending_exchange
            exchange_options = {
                "keep_count": pe.keep_count,
                "pool": [
                    {"index": i, "role": r, "role_zh": ROLE_META[r]["name"]}
                    for i, r in enumerate(pe.pool)
                ],
            }

        valid_actions = self._valid_actions_for(viewer)
        return {
            "game_type": self.game_type,
            "game_kind": self.game_kind,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "round": self.round,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "move_count": self.move_count,
            "current_turn_player_id": self.current_turn_player_id(),
            "active_turn_player_id": (
                self.players[self.turn_index].id if not self.finished else None
            ),
            "pending_player_ids": pending,
            "pending_ai_ids": self.pending_ai_ids(),
            "viewer_id": vid,
            "can_act": bool(valid_actions),
            "valid_actions": valid_actions,
            "players": players_view,
            "my_cards": my_cards,
            "court_deck_count": len(self._court_deck),
            "pending_action": pending_action_view,
            "pending_lose": pending_lose_view,
            "exchange_options": exchange_options,
            "role_meta": {k: dict(v) for k, v in ROLE_META.items()},
            "status_text": self.status_text,
            "events": [dict(ev) for ev in self.events[-PUBLIC_EVENT_LIMIT:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        ordered = sorted(
            self.players,
            key=lambda p: (
                0 if p.id in self.winner_ids else 1,
                -len(p.alive_cards),
                -p.coins,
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
                    "influence_left": len(p.alive_cards),
                    "coins": p.coins,
                    "score": len(p.alive_cards) * 10 + p.coins,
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
