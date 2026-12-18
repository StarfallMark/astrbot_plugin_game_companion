"""《星窟探险》 (Diamant / Incan Gold) — v0.20.0 Multiplayer Push-Your-Luck Engine.

Authentic Diamant / Incan Gold rules:
- 5 expeditions into the Starlight Cavern.
- Deck composition:
  * 15 Treasure cards: (1, 2, 3, 4, 5, 5, 7, 7, 9, 11, 11, 13, 14, 15, 17) gems.
  * 15 Hazard cards: 5 hazard types × 3 copies each
    (坍塌 collapse, 毒雾 toxic_mist, 星虫 star_bug, 熔岩 lava, 暗雷 dark_mine).
  * 1 Relic card added into the deck at the start of each expedition:
    worth 5 pts for expeditions 1–3, and 10 pts for expeditions 4–5!
- Simultaneous push-your-luck step (phase ``decide``):
  * All explorers still inside the cave simultaneously choose ``continue`` or ``return``.
  * Returners evenly split all leftover floor gems on the path (remainder stays on floor)
    and bank their pocket + floor share safely into their chest.
  * SOLO RELIC RULE: if EXACTLY ONE player returns on a step, they claim ALL unclaimed
    Relics currently revealed on the path! If 2+ return together, Relics remain unclaimed.
  * Continuers flip the next card:
    - Treasure: evenly split into continuers' pockets; remainder stays on floor.
    - Relic: placed on path as unclaimed.
    - Hazard: first occurrence is a warning; a DUPLICATE hazard busts EVERY remaining
      explorer inside (losing their unbanked pocket), permanently removes 1 copy of
      that busting hazard from future expeditions, and ends the expedition!
- After 5 expeditions, the explorer with the highest total score (chest + relic points) wins!
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar

from .base import clamp_int, is_strict_int, normalize_difficulty, push_event

TREASURE_VALUES: tuple[int, ...] = (
    1,
    2,
    3,
    4,
    5,
    5,
    7,
    7,
    9,
    11,
    11,
    13,
    14,
    15,
    17,
)
HAZARD_TYPES: tuple[str, ...] = (
    "collapse",
    "toxic_mist",
    "star_bug",
    "lava",
    "dark_mine",
)
HAZARD_META: dict[str, dict[str, str]] = {
    "collapse": {"id": "collapse", "name": "坍塌", "icon": "🪨"},
    "toxic_mist": {"id": "toxic_mist", "name": "毒雾", "icon": "☠️"},
    "star_bug": {"id": "star_bug", "name": "星虫", "icon": "🕷️"},
    "lava": {"id": "lava", "name": "熔岩", "icon": "🌋"},
    "dark_mine": {"id": "dark_mine", "name": "暗雷", "icon": "💣"},
}
HAZARD_COPIES = 3
DEFAULT_TOTAL_EXPEDITIONS = 5
PUBLIC_EVENT_LIMIT = 24

RELIC_CATALOG: tuple[dict[str, Any], ...] = (
    {"id": "relic_1", "name": "星辉权杖", "points": 5, "expedition_added": 1},
    {"id": "relic_2", "name": "月影圣杯", "points": 5, "expedition_added": 2},
    {"id": "relic_3", "name": "星穹古印", "points": 5, "expedition_added": 3},
    {"id": "relic_4", "name": "虚空王冠", "points": 10, "expedition_added": 4},
    {"id": "relic_5", "name": "恒星之心", "points": 10, "expedition_added": 5},
)


@dataclass(slots=True)
class CaveCard:
    """One internal card in the Diamant cavern deck."""

    kind: str  # "treasure" | "hazard" | "relic"
    gems: int = 0
    hazard_type: str = ""
    relic_id: str = ""
    relic_name: str = ""
    relic_points: int = 0


@dataclass(slots=True)
class DiamantPlayer:
    """One explorer delving into the Starlight Cavern."""

    id: str
    name: str
    is_ai: bool = False
    visitor_number: int | None = None
    persona: str = ""
    chest: int = 0
    pocket: int = 0
    relic_points: int = 0
    claimed_relics: list[dict[str, Any]] = field(default_factory=list)
    in_cave: bool = True
    busts: int = 0
    last_decision: str = ""

    @property
    def total_score(self) -> int:
        return self.chest + self.relic_points


def _parse_players(
    players: Sequence[Any],
    *,
    min_players: int,
    max_players: int,
    game_label: str,
) -> list[DiamantPlayer]:
    if not isinstance(players, Sequence) or isinstance(players, (str, bytes)):
        raise ValueError("玩家列表格式无效")  # noqa: TRY004
    if not (min_players <= len(players) <= max_players):
        raise ValueError(f"{game_label}需要 {min_players} 到 {max_players} 名玩家")

    parsed: list[DiamantPlayer] = []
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
            DiamantPlayer(
                id=pid,
                name=name,
                is_ai=is_ai,
                visitor_number=visitor_number,
                persona=persona,
            )
        )
    return parsed


class DiamantGame:
    """Server-authoritative 2–6 player 《星窟探险》 (Diamant / Incan Gold) engine.

    Strict Zero-Leak Invariants:
    - During ``phase == "decide"``, unrevealed simultaneous choices in
      ``_pending_choices`` are STRICTLY hidden from everyone except the
      submitting explorer (via ``my_choice``).
    - The upcoming shuffled ``_expedition_deck`` is NEVER exposed in
      ``to_dict(viewer_id)`` (only ``deck_remaining: int``).
    """

    GAME_TYPE: ClassVar[str] = "diamant"
    GAME_KIND: ClassVar[str] = "multi"
    TITLE_ZH: ClassVar[str] = "星窟探险"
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

        self.players: list[DiamantPlayer] = _parse_players(
            players,
            min_players=self.MIN_PLAYERS,
            max_players=self.MAX_PLAYERS,
            game_label=self.TITLE_ZH,
        )
        self._player_map: dict[str, DiamantPlayer] = {p.id: p for p in self.players}
        self._rng: random.Random = random.Random(seed)
        self.total_expeditions: int = clamp_int(
            kwargs.get("total_expeditions"), 1, 5, default=DEFAULT_TOTAL_EXPEDITIONS
        )

        # Persistent hazard pool across expeditions (1 copy removed per bust!)
        self._hazard_pool: dict[str, int] = {h: HAZARD_COPIES for h in HAZARD_TYPES}
        self.removed_hazards: list[str] = []
        self._unrevealed_relics: list[CaveCard] = []

        self.expedition: int = 1
        self.step_in_expedition: int = 0
        self.phase: str = "decide"
        self.finished: bool = False
        self.winner: str | None = None
        self.winner_ids: list[str] = []
        self.move_count: int = 0
        self.status_text: str = ""
        self.events: list[dict[str, Any]] = []

        self._expedition_deck: list[CaveCard] = []
        self.path: list[dict[str, Any]] = []
        self.seen_hazards: list[str] = []
        self._pending_choices: dict[str, str] = {}
        self.last_step_summary: dict[str, Any] | None = None
        self.expedition_history: list[dict[str, Any]] = []

        self._start_expedition(1)

    # ------------------------------------------------------------------
    # Expedition Lifecycle
    # ------------------------------------------------------------------

    def _in_cave_players(self) -> list[DiamantPlayer]:
        return [p for p in self.players if p.in_cave]

    def _total_floor_gems(self) -> int:
        return sum(int(tile.get("floor_gems", 0)) for tile in self.path)

    def _unclaimed_relic_tiles(self) -> list[dict[str, Any]]:
        return [
            tile
            for tile in self.path
            if tile.get("kind") == "relic" and tile.get("claimed_by") is None
        ]

    def _build_expedition_deck(self, exp_num: int) -> list[CaveCard]:
        deck: list[CaveCard] = [
            CaveCard(kind="treasure", gems=val) for val in TREASURE_VALUES
        ]
        for h_type in HAZARD_TYPES:
            for _ in range(self._hazard_pool[h_type]):
                deck.append(CaveCard(kind="hazard", hazard_type=h_type))

        # Carry over any unrevealed relics from earlier expeditions + add this expedition's relic!
        deck.extend(self._unrevealed_relics)
        self._unrevealed_relics.clear()
        if 1 <= exp_num <= len(RELIC_CATALOG):
            spec = RELIC_CATALOG[exp_num - 1]
            deck.append(
                CaveCard(
                    kind="relic",
                    relic_id=str(spec["id"]),
                    relic_name=str(spec["name"]),
                    relic_points=int(spec["points"]),
                )
            )
        self._rng.shuffle(deck)
        return deck

    def _start_expedition(self, exp_num: int) -> None:
        self.expedition = exp_num
        self.step_in_expedition = 1
        self.path = []
        self.seen_hazards = []
        self._pending_choices.clear()

        for p in self.players:
            p.in_cave = True
            p.pocket = 0
            p.last_decision = ""

        self._expedition_deck = self._build_expedition_deck(exp_num)
        relic_spec = RELIC_CATALOG[exp_num - 1]
        push_event(
            self.events,
            "expedition_start",
            (
                f"第 {exp_num}/{self.total_expeditions} 次星窟探险启程！"
                f"本轮新混入圣物【{relic_spec['name']}】（{relic_spec['points']} 分）。"
            ),
            expedition=exp_num,
            relic_points=relic_spec["points"],
        )

        # Flip the opening cavern chamber automatically (cannot bust on card 1!)
        self._flip_next_card(self._in_cave_players())
        if not self.finished:
            self.phase = "decide"
            self.status_text = (
                f"第 {self.expedition}/{self.total_expeditions} 轮 · 第 {self.step_in_expedition} 步："
                "洞内探险者请同时秘密抉择继续深入（continue）或带宝撤离（return）。"
            )

    def _flip_next_card(self, explorers: list[DiamantPlayer]) -> bool:
        """Flip one card from ``_expedition_deck`` for ``explorers``.

        Returns ``True`` if the expedition busted (ended), ``False`` otherwise.
        """
        if not self._expedition_deck:
            # Safety guard: deck exhausted -> everyone banks safely!
            for p in explorers:
                p.chest += p.pocket
                p.pocket = 0
                p.in_cave = False
            self._end_expedition(busted=False, bust_hazard=None)
            return True

        card = self._expedition_deck.pop()
        n = len(explorers)

        if card.kind == "treasure":
            share = card.gems // n if n > 0 else 0
            rem = card.gems % n if n > 0 else card.gems
            for p in explorers:
                p.pocket += share
            tile = {
                "step": self.step_in_expedition,
                "kind": "treasure",
                "gems": card.gems,
                "split_each": share,
                "floor_gems": rem,
            }
            self.path.append(tile)
            push_event(
                self.events,
                "flip_treasure",
                f"翻出宝石堆【{card.gems} 颗】！洞内 {n} 人各得 {share} 颗（地上遗留 {rem} 颗）。",
                gems=card.gems,
                split_each=share,
                floor_gems=rem,
            )
            return False

        if card.kind == "relic":
            tile = {
                "step": self.step_in_expedition,
                "kind": "relic",
                "relic_id": card.relic_id,
                "relic_name": card.relic_name,
                "relic_points": card.relic_points,
                "claimed_by": None,
                "floor_gems": 0,
            }
            self.path.append(tile)
            push_event(
                self.events,
                "flip_relic",
                (
                    f"发现古代圣物【{card.relic_name}】（价值 {card.relic_points} 分）！"
                    "仅当单人独自撤离时方可独吞！"
                ),
                relic_id=card.relic_id,
                relic_name=card.relic_name,
                relic_points=card.relic_points,
            )
            return False

        # Hazard card!
        h_type = card.hazard_type
        h_name = HAZARD_META[h_type]["name"]
        is_dup = h_type in self.seen_hazards
        tile = {
            "step": self.step_in_expedition,
            "kind": "hazard",
            "hazard_type": h_type,
            "hazard_name": h_name,
            "is_bust": is_dup,
            "floor_gems": 0,
        }
        self.path.append(tile)

        if is_dup:
            busted_names: list[str] = []
            lost_gems_total = 0
            for p in explorers:
                lost_gems_total += p.pocket
                p.pocket = 0
                p.in_cave = False
                p.busts += 1
                busted_names.append(p.name)

            if self._hazard_pool[h_type] > 0:
                self._hazard_pool[h_type] -= 1
            self.removed_hazards.append(h_type)

            push_event(
                self.events,
                "hazard_bust",
                (
                    f"双重危机【{h_name}】爆发！！{'、'.join(busted_names)} 全部遇险空手而归"
                    f"（痛失口袋 {lost_gems_total} 颗宝石），1 张【{h_name}】永久移出后续牌堆！"
                ),
                hazard_type=h_type,
                hazard_name=h_name,
                busted_players=[p.id for p in explorers],
                lost_gems=lost_gems_total,
            )
            self._end_expedition(busted=True, bust_hazard=h_type)
            return True

        self.seen_hazards.append(h_type)
        push_event(
            self.events,
            "flip_hazard",
            f"遭遇初次危机【{h_name}】！再翻到同类陷阱将导致全员爆仓！",
            hazard_type=h_type,
            hazard_name=h_name,
        )
        return False

    def _end_expedition(self, *, busted: bool, bust_hazard: str | None) -> None:
        # Preserve any unrevealed relics still inside the deck for future expeditions
        for c in self._expedition_deck:
            if c.kind == "relic":
                self._unrevealed_relics.append(c)

        summary = {
            "expedition": self.expedition,
            "busted": busted,
            "bust_hazard": bust_hazard,
            "steps": len(self.path),
            "scores": [
                {
                    "player_id": p.id,
                    "name": p.name,
                    "chest": p.chest,
                    "relic_points": p.relic_points,
                    "total_score": p.total_score,
                }
                for p in self.players
            ],
        }
        self.expedition_history.append(summary)

        if self.expedition >= self.total_expeditions:
            self._finish_game()
        else:
            self._start_expedition(self.expedition + 1)

    def _finish_game(self) -> None:
        self.finished = True
        self.phase = "finished"
        self._pending_choices.clear()

        max_score = max(p.total_score for p in self.players)
        winners = [p for p in self.players if p.total_score == max_score]
        self.winner_ids = [p.id for p in winners]
        self.winner = self.winner_ids[0] if len(self.winner_ids) == 1 else "draw"

        if len(winners) == 1:
            w = winners[0]
            self.status_text = (
                f"五轮探险圆满落幕！{w.name} 以 {w.total_score} 分"
                f"（宝箱 {w.chest} + 圣物 {w.relic_points}）夺得星窟大富豪桂冠！"
            )
        else:
            names = "、".join(w.name for w in winners)
            self.status_text = f"五轮探险落幕！{names} 同以 {max_score} 分并列夺冠！"
        push_event(
            self.events,
            "game_over",
            self.status_text,
            winner=self.winner,
            winner_ids=list(self.winner_ids),
            max_score=max_score,
        )

    # ------------------------------------------------------------------
    # V20 Multi Contract Queries
    # ------------------------------------------------------------------

    def _get_player(self, pid: str) -> DiamantPlayer:
        player = self._player_map.get(str(pid or "").strip())
        if player is None:
            raise ValueError(f"未知的玩家编号：{pid}")
        return player

    def _resolve_viewer(self, viewer_id: str) -> DiamantPlayer | None:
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
        pending = self.pending_player_ids()
        if len(pending) == 1:
            return pending[0]
        return None

    def pending_player_ids(self) -> list[str]:
        if self.finished or self.phase != "decide":
            return []
        return [
            p.id
            for p in self.players
            if p.in_cave and p.id not in self._pending_choices
        ]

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
    # Core Actions & Simultaneous Resolution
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
        if self.phase != "decide":
            raise ValueError(f"当前阶段无法执行操作：{self.phase}")

        player = self._get_player(actor_id)
        if not player.in_cave:
            raise ValueError("你已撤回营地，请等待本轮探险结束")
        if player.id in self._pending_choices:
            raise ValueError("本步已提交抉择，请等待洞内其他探险者")

        action = str(payload.get("action") or "").strip().lower()
        choice: str
        if action in ("continue", "go", "stay"):
            choice = "continue"
        elif action in ("return", "leave", "camp", "bank"):
            choice = "return"
        elif action in ("decide", "choose", "move"):
            raw_choice = str(payload.get("choice") or "").strip().lower()
            if raw_choice in ("continue", "go", "stay", "继续"):
                choice = "continue"
            elif raw_choice in ("return", "leave", "camp", "bank", "撤离", "返回"):
                choice = "return"
            else:
                raise ValueError("choice 必须是 continue 或 return")
        else:
            raise ValueError("抉择阶段仅支持 decide (continue/return)")

        self._pending_choices[player.id] = choice
        self.move_count += 1

        in_cave = self._in_cave_players()
        remaining = len(in_cave) - len(self._pending_choices)
        if remaining > 0:
            push_event(
                self.events,
                "lock_decision",
                f"{player.name} 已秘密做出抉择（洞内剩余 {remaining} 人未决定）。",
                actor=player.id,
            )
            self.status_text = (
                f"第 {self.expedition}/{self.total_expeditions} 轮："
                f"已锁定 {len(self._pending_choices)}/{len(in_cave)} 位洞内探险者的抉择。"
            )
            return {
                "ok": True,
                "action": "decide",
                "actor": player.id,
                "locked": True,
                "resolved": False,
                "phase": self.phase,
            }

        # All in-cave players have decided -> reveal and resolve step!
        choices = dict(self._pending_choices)
        self._pending_choices.clear()
        returners: list[DiamantPlayer] = []
        continuers: list[DiamantPlayer] = []
        for p in in_cave:
            dec = choices[p.id]
            p.last_decision = dec
            if dec == "return":
                returners.append(p)
            else:
                continuers.append(p)

        floor_share = 0
        claimed_relics_step: list[dict[str, Any]] = []
        if returners:
            total_floor = self._total_floor_gems()
            floor_share = total_floor // len(returners)
            floor_rem = total_floor % len(returners)

            # Clear floor gems across path tiles, placing exact remainder on the last treasure tile
            last_treasure_idx: int | None = None
            for idx, tile in enumerate(self.path):
                if tile.get("kind") == "treasure":
                    last_treasure_idx = idx
                tile["floor_gems"] = 0
            if floor_rem > 0 and last_treasure_idx is not None:
                self.path[last_treasure_idx]["floor_gems"] = floor_rem

            # Solo returner claims ALL unclaimed relics currently on the path!
            if len(returners) == 1:
                solo = returners[0]
                for tile in self._unclaimed_relic_tiles():
                    tile["claimed_by"] = solo.id
                    relic_info = {
                        "relic_id": tile["relic_id"],
                        "relic_name": tile["relic_name"],
                        "points": int(tile["relic_points"]),
                    }
                    solo.claimed_relics.append(relic_info)
                    solo.relic_points += int(tile["relic_points"])
                    claimed_relics_step.append(relic_info)

            for r in returners:
                banked = r.pocket + floor_share
                r.chest += banked
                r.pocket = 0
                r.in_cave = False

            ret_names = "、".join(r.name for r in returners)
            relic_msg = ""
            if claimed_relics_step:
                r_pts = sum(int(x["points"]) for x in claimed_relics_step)
                r_names = "、".join(str(x["relic_name"]) for x in claimed_relics_step)
                relic_msg = f" 并独自夺得圣物【{r_names}】（+{r_pts} 分）！"
            push_event(
                self.events,
                "players_return",
                (
                    f"{ret_names} 选择撤离营地！平分沿途散落宝石各 +{floor_share} 颗"
                    f"（地上剩余 {floor_rem} 颗）{relic_msg}"
                ),
                returners=[r.id for r in returners],
                floor_share=floor_share,
                claimed_relics=claimed_relics_step,
            )

        self.last_step_summary = {
            "expedition": self.expedition,
            "step": self.step_in_expedition,
            "choices": choices,
            "returners": [r.id for r in returners],
            "continuers": [c.id for c in continuers],
            "floor_share": floor_share,
            "claimed_relics": claimed_relics_step,
        }

        if not continuers:
            push_event(
                self.events,
                "expedition_safe_end",
                f"第 {self.expedition} 轮探险结束：所有探险者均已安全撤离！",
                expedition=self.expedition,
            )
            self._end_expedition(busted=False, bust_hazard=None)
        else:
            self.step_in_expedition += 1
            busted = self._flip_next_card(continuers)
            if not busted and not self.finished:
                self.phase = "decide"
                self.status_text = (
                    f"第 {self.expedition}/{self.total_expeditions} 轮 · 第 {self.step_in_expedition} 步："
                    f"洞内剩余 {len(continuers)} 名探险者，请秘密抉择继续或撤离。"
                )

        return {
            "ok": True,
            "action": "decide",
            "actor": player.id,
            "locked": True,
            "resolved": True,
            "phase": self.phase,
            "summary": dict(self.last_step_summary),
        }

    # ------------------------------------------------------------------
    # Smart Risk-vs-Floor-Loot AI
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
        choice = self._ai_choose_decision(player)
        return self.apply_action(target, {"action": "decide", "choice": choice})

    def _ai_bust_probability(self) -> float:
        remaining_cards = len(self._expedition_deck)
        if remaining_cards <= 0 or not self.seen_hazards:
            return 0.0
        # Exact count of busting copies still in deck (1 copy of each seen hazard is already on path)
        dangerous = sum(
            max(0, self._hazard_pool[h] - 1) for h in self.seen_hazards
        )
        return min(1.0, dangerous / remaining_cards)

    def _ai_choose_decision(self, player: DiamantPlayer) -> str:
        p_bust = self._ai_bust_probability()
        in_cave = self._in_cave_players()
        n_inside = max(1, len(in_cave))
        floor_gems = self._total_floor_gems()
        unclaimed_relic_pts = sum(
            int(t["relic_points"]) for t in self._unclaimed_relic_tiles()
        )

        # Estimate remaining average treasure value from public path
        seen_treasures = [
            int(t["gems"]) for t in self.path if t.get("kind") == "treasure"
        ]
        remaining_treasure_sum = sum(TREASURE_VALUES) - sum(seen_treasures)
        remaining_treasure_cnt = max(0, len(TREASURE_VALUES) - len(seen_treasures))
        deck_rem = max(1, len(self._expedition_deck))
        exp_next_treasure_raw = (
            remaining_treasure_sum / deck_rem if remaining_treasure_cnt > 0 else 0.0
        )

        # Expected return loot (accounting for possibility others also leave)
        expected_co_returners = 1.0 + max(0, n_inside - 1) * min(
            0.55, p_bust * 1.4 + (0.25 if unclaimed_relic_pts > 0 else 0.0)
        )
        est_floor_share = floor_gems / expected_co_returners
        solo_chance = max(0.15, (1.0 - min(0.5, p_bust)) ** (n_inside - 1))
        est_relic_value = unclaimed_relic_pts * solo_chance

        # Zero bust risk (no hazard seen yet!)
        if p_bust <= 0.0:
            # Only return on 0-hazard step if huge solo relic/floor snipe!
            if (
                self.difficulty != "easy"
                and n_inside <= 3
                and (unclaimed_relic_pts >= 10 or (unclaimed_relic_pts >= 5 and floor_gems >= 4))
                and self._rng.random() < 0.65
            ):
                return "return"
            return "continue"

        # EV comparison: return safely vs push one more card
        safe_value = player.pocket + est_floor_share + est_relic_value
        est_continuers_next = max(1.0, n_inside * (1.0 - min(0.45, p_bust * 1.1)))
        expected_gain = exp_next_treasure_raw / est_continuers_next
        continue_value = (1.0 - p_bust) * (player.pocket + expected_gain)

        # Score-aware late-game adjustment on hard
        if self.difficulty == "hard" and self.expedition >= self.total_expeditions - 1:
            leader_score = max(p.total_score for p in self.players)
            my_projected = player.total_score + player.pocket
            if leader_score - my_projected >= 8:
                continue_value += 2.2  # Trailing late -> push harder!
            elif my_projected > leader_score + 6:
                safe_value += 1.6  # Leading comfortably -> bank safely!

        noise_scale = {"easy": 4.2, "normal": 1.6, "hard": 0.45}[self.difficulty]
        margin = (continue_value - safe_value) + self._rng.uniform(
            -noise_scale, noise_scale
        )
        return "continue" if margin >= 0.0 else "return"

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
                    "in_cave": p.in_cave,
                    "chest": p.chest,
                    "pocket": p.pocket,
                    "relic_points": p.relic_points,
                    "claimed_relics": [dict(r) for r in p.claimed_relics],
                    "total_score": p.total_score,
                    "busts": p.busts,
                    "has_decided": (
                        (not p.in_cave) or (p.id in self._pending_choices)
                    )
                    if self.phase == "decide"
                    else True,
                    "last_decision": p.last_decision,
                    "is_pending": p.id in pending,
                }
            )

        my_choice: str | None = None
        if viewer is not None and self.phase == "decide":
            my_choice = self._pending_choices.get(vid)

        can_act = (not self.finished) and (vid in pending)
        valid_actions = ["continue", "return"] if can_act else []

        return {
            "game_type": self.game_type,
            "game_kind": self.game_kind,
            "title_zh": self.TITLE_ZH,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "phase": self.phase,
            "expedition": self.expedition,
            "total_expeditions": self.total_expeditions,
            "step_in_expedition": self.step_in_expedition,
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
            "my_choice": my_choice,
            "players": players_view,
            "in_cave_count": len(self._in_cave_players()),
            "decided_count": len(self._pending_choices),
            "path": [dict(t) for t in self.path],
            "floor_gems": self._total_floor_gems(),
            "unclaimed_relics": [dict(t) for t in self._unclaimed_relic_tiles()],
            "seen_hazards": list(self.seen_hazards),
            "removed_hazards": list(self.removed_hazards),
            "deck_remaining": len(self._expedition_deck),
            "hazard_meta": {k: dict(v) for k, v in HAZARD_META.items()},
            "last_step_summary": (
                dict(self.last_step_summary)
                if self.last_step_summary is not None
                else None
            ),
            "expedition_history": list(self.expedition_history),
            "status_text": self.status_text,
            "events": [dict(ev) for ev in self.events[-PUBLIC_EVENT_LIMIT:]],
        }

    def get_result_summary(self) -> dict[str, Any]:
        ordered = sorted(
            self.players,
            key=lambda p: (-p.total_score, -p.relic_points, -p.chest, p.id),
        )
        rankings: list[dict[str, Any]] = []
        last_score: int | None = None
        current_rank = 0
        for idx, p in enumerate(ordered, start=1):
            if p.total_score != last_score:
                current_rank = idx
                last_score = p.total_score
            rankings.append(
                {
                    "rank": current_rank,
                    "id": p.id,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "chest": p.chest,
                    "relic_points": p.relic_points,
                    "total_score": p.total_score,
                    "score": p.total_score,
                    "busts": p.busts,
                    "is_winner": p.id in self.winner_ids,
                }
            )
        return {
            "game_type": self.game_type,
            "title_zh": self.TITLE_ZH,
            "finished": self.finished,
            "winner": self.winner,
            "winner_ids": list(self.winner_ids),
            "expeditions_played": self.expedition,
            "move_count": self.move_count,
            "status_text": self.status_text,
            "rankings": rankings,
        }
